# Task Manager — Python Backend Assessment

A lightweight REST API for managing tasks, built with Python and Flask.
Designed to demonstrate clean architecture, separation of concerns, and
correct backend fundamentals — not production complexity.

---

## Project Structure

```
task_manager/
├── app/
│   ├── __init__.py
│   ├── models.py      # Data models (Task, Priority, Status enums)
│   ├── storage.py     # In-memory store with optional JSON persistence
│   ├── service.py     # Business logic layer
│   └── api.py         # Flask REST API (application factory)
├── tests/
│   └── test_tasks.py  # Unit + integration tests (pytest)
├── main.py            # Entry point
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- pip

### 1. Clone / unzip the project

```bash
cd task_manager
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the server

```bash
python main.py
```

The API will be available at `http://localhost:5000`.

---

## API Reference

| Method | Endpoint           | Description                          |
|--------|--------------------|--------------------------------------|
| GET    | /health            | Health check                         |
| POST   | /tasks             | Create a new task                    |
| GET    | /tasks             | List tasks (supports query filters)  |
| GET    | /tasks/summary     | Count tasks by status and priority   |
| GET    | /tasks/`<id>`      | Retrieve a single task               |
| PATCH  | /tasks/`<id>`      | Update task fields                   |
| DELETE | /tasks/`<id>`      | Delete a task                        |

### Filters for `GET /tasks`

| Param     | Values                          |
|-----------|---------------------------------|
| status    | `todo`, `in_progress`, `done`   |
| priority  | `low`, `medium`, `high`         |
| assignee  | any string                      |

### Example requests

```bash
# Create a task
curl -X POST http://localhost:5000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Write documentation", "priority": "high", "assignee": "alice"}'

# List all high-priority tasks
curl http://localhost:5000/tasks?priority=high

# Mark a task as done
curl -X PATCH http://localhost:5000/tasks/<id> \
  -H "Content-Type: application/json" \
  -d '{"status": "done"}'

# Delete a task
curl -X DELETE http://localhost:5000/tasks/<id>

# Summary
curl http://localhost:5000/tasks/summary
```

### Response envelope

All responses follow a consistent shape:

```json
{ "success": true, "data": { ... } }
{ "success": false, "error": "human-readable message" }
```

---

## Assumptions

1. **No database required.** Tasks are stored in memory and optionally
   flushed to `tasks.json` for basic persistence between server restarts.
   The storage layer follows a repository pattern so swapping in
   SQLite/PostgreSQL later is a one-file change.

2. **No authentication.** The API is open. Auth middleware (JWT, API key)
   was intentionally excluded to keep the scope focused on core backend
   structure.

3. **Single-process only.** The in-memory store is not thread-safe under
   write-heavy concurrent load. For multi-worker deployments a proper DB
   would be used.

4. **IDs are UUIDs.** Generated server-side on task creation.
   Clients do not supply IDs.

5. **Timestamps are UTC.** `created_at` and `updated_at` are stored and
   returned as ISO 8601 UTC strings.

6. **Validation is minimal but correct.** The title must be non-empty.
   Invalid enum values (e.g. `priority: "urgent"`) return a `400` error.

---

## How to Test

### Run all tests

```bash
pytest tests/ -v
```

### Run a specific test class

```bash
pytest tests/test_tasks.py::TestAPI -v
```

### What is tested

| Layer      | Test class        | Coverage                                          |
|------------|-------------------|---------------------------------------------------|
| Model      | `TestTaskModel`   | Defaults, serialisation round-trip                |
| Storage    | `TestTaskStore`   | CRUD, duplicate guard, filtering                  |
| Service    | `TestTaskService` | Validation, mark-done, summary aggregation        |
| API (HTTP) | `TestAPI`         | All endpoints, status codes, filter params, errors|

Tests use an isolated in-memory store — no files are created on disk and
no server process is needed. The Flask test client handles HTTP simulation.

---

## Design Decisions

- **Application factory (`create_app`)** — Makes the app testable by
  accepting a store dependency. No global state.
- **Three-layer architecture** — `api → service → storage` keeps HTTP
  concerns, business rules, and data access clearly separated.
- **Dataclasses over dicts** — Type-safe, self-documenting, and easy to
  serialise without an ORM.
- **Enums for status/priority** — Prevents magic strings and makes invalid
  values obvious at the boundary.
