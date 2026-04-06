"""
api.py - Flask REST API for the Task Manager.

Endpoints:
  POST   /tasks              Create a new task
  GET    /tasks              List all tasks (with optional filters)
  GET    /tasks/<id>         Get a single task
  PATCH  /tasks/<id>         Update a task
  DELETE /tasks/<id>         Delete a task
  GET    /tasks/summary      Aggregated counts by status and priority
"""

from flask import Flask, jsonify, request

from app.service import TaskService
from app.storage import TaskStore


def create_app(store: TaskStore = None) -> Flask:
    """
    Application factory. Accepts an optional store so tests can inject
    an isolated in-memory store without touching the filesystem.
    """
    app = Flask(__name__)
    store = store or TaskStore(filepath="tasks.json")
    service = TaskService(store)

    # ------------------------------------------------------------------ #
    # Helper                                                               #
    # ------------------------------------------------------------------ #

    def ok(data, status=200):
        return jsonify({"success": True, "data": data}), status

    def err(message, status=400):
        return jsonify({"success": False, "error": message}), status

    # ------------------------------------------------------------------ #
    # Routes                                                               #
    # ------------------------------------------------------------------ #

    @app.get("/health")
    def health():
        return ok({"status": "ok"})

    @app.post("/tasks")
    def create_task():
        body = request.get_json(silent=True) or {}
        try:
            task = service.create_task(
                title=body.get("title", ""),
                description=body.get("description", ""),
                priority=body.get("priority", "medium"),
                assignee=body.get("assignee"),
            )
            return ok(task.to_dict(), status=201)
        except ValueError as e:
            return err(str(e))

    @app.get("/tasks/summary")
    def get_summary():
        return ok(service.summary())

    @app.get("/tasks")
    def list_tasks():
        status = request.args.get("status")
        priority = request.args.get("priority")
        assignee = request.args.get("assignee")
        try:
            tasks = service.list_tasks(status=status, priority=priority, assignee=assignee)
            return ok([t.to_dict() for t in tasks])
        except ValueError as e:
            return err(str(e))

    @app.get("/tasks/<task_id>")
    def get_task(task_id):
        try:
            return ok(service.get_task(task_id).to_dict())
        except KeyError as e:
            return err(str(e), 404)

    @app.patch("/tasks/<task_id>")
    def update_task(task_id):
        body = request.get_json(silent=True) or {}
        try:
            task = service.update_task(task_id, **body)
            return ok(task.to_dict())
        except KeyError as e:
            return err(str(e), 404)
        except (ValueError, TypeError) as e:
            return err(str(e))

    @app.delete("/tasks/<task_id>")
    def delete_task(task_id):
        try:
            service.delete_task(task_id)
            return ok({"deleted": task_id})
        except KeyError as e:
            return err(str(e), 404)

    return app
