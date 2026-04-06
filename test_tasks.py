"""
tests/test_tasks.py - Unit and integration tests for the Task Manager.

Run with: pytest tests/ -v
"""

import pytest

from app.api import create_app
from app.models import Priority, Status, Task
from app.service import TaskService
from app.storage import TaskStore


# ------------------------------------------------------------------ #
# Fixtures                                                             #
# ------------------------------------------------------------------ #

@pytest.fixture
def store():
    """Fresh in-memory store (no file persistence) for every test."""
    return TaskStore()


@pytest.fixture
def service(store):
    return TaskService(store)


@pytest.fixture
def client():
    """Flask test client backed by a clean in-memory store."""
    app = create_app(store=TaskStore())
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


# ------------------------------------------------------------------ #
# Model tests                                                          #
# ------------------------------------------------------------------ #

class TestTaskModel:
    def test_defaults(self):
        task = Task(title="Write tests")
        assert task.status == Status.TODO
        assert task.priority == Priority.MEDIUM
        assert task.id is not None

    def test_to_dict_roundtrip(self):
        task = Task(title="Round trip", assignee="alice")
        restored = Task.from_dict(task.to_dict())
        assert restored.id == task.id
        assert restored.title == task.title
        assert restored.assignee == task.assignee


# ------------------------------------------------------------------ #
# Storage tests                                                         #
# ------------------------------------------------------------------ #

class TestTaskStore:
    def test_add_and_get(self, store):
        task = Task(title="Buy milk")
        store.add(task)
        fetched = store.get(task.id)
        assert fetched is task

    def test_duplicate_raises(self, store):
        task = Task(title="Dup")
        store.add(task)
        with pytest.raises(ValueError):
            store.add(task)

    def test_delete(self, store):
        task = Task(title="Temp")
        store.add(task)
        assert store.delete(task.id) is True
        assert store.get(task.id) is None

    def test_filter_by_status(self, store):
        t1 = Task(title="A", status=Status.TODO)
        t2 = Task(title="B", status=Status.DONE)
        store.add(t1)
        store.add(t2)
        results = store.list(status=Status.DONE)
        assert len(results) == 1
        assert results[0].title == "B"

    def test_filter_by_assignee(self, store):
        store.add(Task(title="X", assignee="alice"))
        store.add(Task(title="Y", assignee="bob"))
        assert len(store.list(assignee="alice")) == 1


# ------------------------------------------------------------------ #
# Service tests                                                         #
# ------------------------------------------------------------------ #

class TestTaskService:
    def test_create_valid(self, service):
        task = service.create_task("Implement API")
        assert task.title == "Implement API"
        assert task.status == Status.TODO

    def test_empty_title_raises(self, service):
        with pytest.raises(ValueError, match="title"):
            service.create_task("   ")

    def test_mark_done(self, service):
        task = service.create_task("Finish report")
        done = service.mark_done(task.id)
        assert done.status == Status.DONE

    def test_delete_missing_raises(self, service):
        with pytest.raises(KeyError):
            service.delete_task("nonexistent-id")

    def test_summary(self, service):
        service.create_task("Task 1")
        service.create_task("Task 2", priority="high")
        t = service.create_task("Task 3")
        service.mark_done(t.id)
        s = service.summary()
        assert s["total"] == 3
        assert s["by_status"]["done"] == 1
        assert s["by_priority"]["high"] == 1


# ------------------------------------------------------------------ #
# API integration tests                                                #
# ------------------------------------------------------------------ #

class TestAPI:
    def test_health(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_create_task(self, client):
        r = client.post("/tasks", json={"title": "API task", "priority": "high"})
        assert r.status_code == 201
        data = r.get_json()["data"]
        assert data["title"] == "API task"
        assert data["priority"] == "high"

    def test_create_task_missing_title(self, client):
        r = client.post("/tasks", json={"description": "no title"})
        assert r.status_code == 400
        assert r.get_json()["success"] is False

    def test_get_task(self, client):
        created = client.post("/tasks", json={"title": "Fetch me"}).get_json()["data"]
        r = client.get(f"/tasks/{created['id']}")
        assert r.status_code == 200
        assert r.get_json()["data"]["title"] == "Fetch me"

    def test_get_missing_task(self, client):
        r = client.get("/tasks/does-not-exist")
        assert r.status_code == 404

    def test_list_tasks(self, client):
        client.post("/tasks", json={"title": "T1"})
        client.post("/tasks", json={"title": "T2"})
        r = client.get("/tasks")
        assert r.status_code == 200
        assert len(r.get_json()["data"]) == 2

    def test_list_filter_by_status(self, client):
        resp = client.post("/tasks", json={"title": "Active"}).get_json()["data"]
        client.post("/tasks", json={"title": "Done"})
        client.patch(f"/tasks/{resp['id']}", json={"status": "done"})
        r = client.get("/tasks?status=done")
        assert len(r.get_json()["data"]) == 1

    def test_update_task(self, client):
        created = client.post("/tasks", json={"title": "Old title"}).get_json()["data"]
        r = client.patch(f"/tasks/{created['id']}", json={"title": "New title"})
        assert r.status_code == 200
        assert r.get_json()["data"]["title"] == "New title"

    def test_delete_task(self, client):
        created = client.post("/tasks", json={"title": "Delete me"}).get_json()["data"]
        r = client.delete(f"/tasks/{created['id']}")
        assert r.status_code == 200
        assert client.get(f"/tasks/{created['id']}").status_code == 404

    def test_summary_endpoint(self, client):
        client.post("/tasks", json={"title": "S1"})
        client.post("/tasks", json={"title": "S2"})
        r = client.get("/tasks/summary")
        assert r.status_code == 200
        assert r.get_json()["data"]["total"] == 2
