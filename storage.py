"""
storage.py - In-memory task store with optional JSON file persistence.

Assumption: For this assessment, a database is not required. Tasks are stored
in memory (dict) and optionally flushed to a JSON file for basic persistence
between runs. This mirrors a repository pattern so swapping to SQLite/Postgres
later would only require replacing this module.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

from app.models import Priority, Status, Task


class TaskStore:
    """
    In-memory task repository. Optionally persists to a JSON file.

    Args:
        filepath: If provided, tasks are loaded on init and saved on every
                  write operation. Pass None to disable persistence (useful
                  for unit tests).
    """

    def __init__(self, filepath: Optional[str] = None):
        self._store: Dict[str, Task] = {}
        self._filepath = filepath
        if filepath:
            self._load()

    # ------------------------------------------------------------------ #
    # Public CRUD interface                                                #
    # ------------------------------------------------------------------ #

    def add(self, task: Task) -> Task:
        if task.id in self._store:
            raise ValueError(f"Task with id '{task.id}' already exists.")
        self._store[task.id] = task
        self._save()
        return task

    def get(self, task_id: str) -> Optional[Task]:
        return self._store.get(task_id)

    def list(
        self,
        status: Optional[Status] = None,
        priority: Optional[Priority] = None,
        assignee: Optional[str] = None,
    ) -> List[Task]:
        tasks = list(self._store.values())
        if status:
            tasks = [t for t in tasks if t.status == status]
        if priority:
            tasks = [t for t in tasks if t.priority == priority]
        if assignee:
            tasks = [t for t in tasks if t.assignee == assignee]
        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    def update(self, task_id: str, **fields) -> Task:
        task = self._store.get(task_id)
        if not task:
            raise KeyError(f"Task '{task_id}' not found.")

        allowed = {"title", "description", "priority", "status", "assignee"}
        for key, value in fields.items():
            if key not in allowed:
                raise ValueError(f"Cannot update field '{key}'.")
            # Coerce enum strings to enum instances
            if key == "priority":
                value = Priority(value)
            if key == "status":
                value = Status(value)
            setattr(task, key, value)

        task.updated_at = datetime.utcnow()
        self._save()
        return task

    def delete(self, task_id: str) -> bool:
        if task_id not in self._store:
            return False
        del self._store[task_id]
        self._save()
        return True

    def count(self) -> int:
        return len(self._store)

    # ------------------------------------------------------------------ #
    # Persistence helpers                                                  #
    # ------------------------------------------------------------------ #

    def _save(self):
        if not self._filepath:
            return
        data = [task.to_dict() for task in self._store.values()]
        with open(self._filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def _load(self):
        if not self._filepath or not os.path.exists(self._filepath):
            return
        with open(self._filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data:
            task = Task.from_dict(item)
            self._store[task.id] = task
