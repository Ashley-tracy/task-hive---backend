
# TaskHive Backend

FastAPI backend for Group 6's TaskHive — a personal task manager.

## Tech Stack
FastAPI · SQLAlchemy · PostgreSQL · JWT · Google OAuth

## Setup
1. Clone: `git clone https://github.com/Ashley-tracy/task-hive-backend.git`
2. `python -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Copy `.env.example` → `.env` and fill values
5. `uvicorn app.main:app --reload`
6. API docs: http://localhost:8000/docs

## ERD

**Interactive diagram:** [View on dbdiagram.io](https://dbdiagram.io/d/tasky-6b1fd01a3a52237d2bdaa235)

![Entity Relationship Diagram](./docs/erd.png)

### Relationships

- **User 1 — * Task** (`Task.created_by`) — every task belongs to exactly one creator.
- **User 1 — * Task** (`Task.assignee_id`, optional) — a task may optionally be assigned to a user.

### Constraints

- `users.email` — unique, not null
- `users.auth_provider` — `"local"` | `"google"`, default `"local"`
- `tasks.title` — not null, max 200 chars
- `tasks.status` — `"active"` | `"completed"`, default `"active"`
- `tasks.priority` — `"low"` | `"medium"` | `"high"` | `"urgent"`, default `"medium"`
- `tasks.created_by` — not null, FK to `users.id`
- `tasks.assignee_id` — nullable, FK to `users.id`

### Team

| Name | Role |
|---|---|
| Ashley Tracy | Scrum Master + Integration |
| Victor Wamalwa | Backend Lead |
| Waleed Abdi | DevOps + Auth + Testing |
| Morris Makau | Frontend Lead |
