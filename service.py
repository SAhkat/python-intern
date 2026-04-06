"""
service.py - Business logic layer for the Task Manager.

Keeps the service decoupled from both the HTTP layer (api.py) and the storage
layer (storage.py). All validation and domain rules live here.
"""

from typing import List, Optional

from app.models import Priority, Status, Task
from app.storage import TaskStore


class TaskService:
    def __init__(self, store: TaskStore):
        self._store = store

    def create_task(
        self,
        title: str,
        description: str = "",
        priority: str = Priority.MEDIUM.value,
        assignee: Optional[str] = None,
    ) -> Task:
        if not title or not title.strip():
            raise ValueError("Task title must not be empty.")
        task = Task(
            title=title.strip(),
            description=description.strip(),
            priority=Priority(priority),
            assignee=assignee,
        )
        return self._store.add(task)

    def get_task(self, task_id: str) -> Task:
        task = self._store.get(task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")
        return task

    def list_tasks(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assignee: Optional[str] = None,
    ) -> List[Task]:
        return self._store.list(
            status=Status(status) if status else None,
            priority=Priority(priority) if priority else None,
            assignee=assignee,
        )

    def update_task(self, task_id: str, **fields) -> Task:
        # Ensure the task exists first (raises KeyError if not)
        self._store.get(task_id) or (_ for _ in ()).throw(KeyError(task_id))
        return self._store.update(task_id, **fields)

    def mark_done(self, task_id: str) -> Task:
        return self._store.update(task_id, status=Status.DONE.value)

    def delete_task(self, task_id: str) -> bool:
        if not self._store.get(task_id):
            raise KeyError(f"Task '{task_id}' not found.")
        return self._store.delete(task_id)

    def summary(self) -> dict:
        all_tasks = self._store.list()
        return {
            "total": len(all_tasks),
            "by_status": {
                s.value: sum(1 for t in all_tasks if t.status == s)
                for s in Status
            },
            "by_priority": {
                p.value: sum(1 for t in all_tasks if t.priority == p)
                for p in Priority
            },
        }
