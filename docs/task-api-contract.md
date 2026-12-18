# Task API Contract

For frontend work on Tasky. This file describes the `/tasks` endpoints.

Base URL (local): `http://127.0.0.1:8000`

All `/tasks` endpoints need a Bearer token. Get a token from `/auth/register` or `/auth/login`.

```http
Authorization: Bearer <access_token>
```

## Common objects

### TaskOut

| Field | Type | Notes |
| --- | --- | --- |
| `id` | int | Task id |
| `title` | string | 1 to 200 characters |
| `description` | string or null | Free text |
| `status` | string | `active` or `completed` |
| `priority` | string | `low`, `medium`, `high` or `urgent` |
| `assignee_id` | int or null | Always `null` for now. No endpoint sets it. |
| `created_by` | int | User id of the owner |
| `due_date` | datetime string or null | ISO 8601, for example `2030-01-01T10:00:00Z` |
| `created_at` | datetime string | Set by the server |
| `updated_at` | datetime string or null | Set by the server on update |

### Error shape

Normal errors:

```json
{ "detail": "Task not found" }
```

Validation errors (422):

```json
{
  "detail": [
    {
      "loc": ["body", "title"],
      "msg": "String should have at least 1 character",
      "type": "string_too_short"
    }
  ]
}
```

### Status codes used by `/tasks`

| Code | Meaning |
| --- | --- |
| 200 | OK |
| 201 | Task created |
| 204 | Task deleted. No body. |
| 401 | Token is missing, invalid or expired, or the user does not exist |
| 403 | The task belongs to another user. Detail is `Not your task`. |
| 404 | No task with this id. Detail is `Task not found`. |
| 422 | Request body or path value is not valid |

---

## 1. Create a task

`POST /tasks`

Auth: yes.

Request body:

| Field | Type | Required | Default | Rules |
| --- | --- | --- | --- | --- |
| `title` | string | yes | - | 1 to 200 characters. Cannot be null. |
| `description` | string or null | no | `null` | Free text |
| `status` | string | no | `active` | `active` or `completed` |
| `priority` | string | no | `medium` | `low`, `medium`, `high` or `urgent` |
| `due_date` | datetime string or null | no | `null` | ISO 8601 |

Example:

```json
{
  "title": "Buy groceries",
  "description": "Milk, eggs, bread",
  "status": "active",
  "priority": "high",
  "due_date": "2030-01-01T10:00:00Z"
}
```

Response: `201` with a TaskOut object. `created_by` is the logged-in user.

Errors: `401`, `422`.

## 2. List tasks

`GET /tasks`

Auth: yes.

Query parameters (all optional):

| Name | Type | Notes |
| --- | --- | --- |
| `status` | string | `active` or `completed` |
| `priority` | string | `low`, `medium`, `high` or `urgent` |
| `search` | string | Case-insensitive text match on `title` and `description` |

Notes:

- The list only contains tasks owned by the logged-in user.
- Order is newest first: `created_at` descending, then `id` descending.
- If you send a `status` or `priority` value that is not valid, you get `200` with an empty list. You do not get `422`.
- Filters can be combined. For example, `?status=active&priority=high&search=report`.
- `search` matches part of the text. It is not full-word match.

Response: `200` with an array of TaskOut objects. Empty list if there are no tasks.

Errors: `401`.

## 3. Task statistics

`GET /tasks/stats`

Auth: yes.

Counts only the tasks owned by the logged-in user.

Response: `200`:

```json
{ "total": 10, "active": 7, "completed": 3 }
```

Errors: `401`.

## 4. Get one task

`GET /tasks/{task_id}`

Auth: yes.

Path parameter: `task_id` (int).

Response: `200` with a TaskOut object.

Errors: `401`, `403` (task belongs to another user), `404` (no such task), `422` (id is not an int).

## 5. Replace a task

`PUT /tasks/{task_id}`

Auth: yes. Owner only.

This is a full replacement. Fields you leave out go back to their default or to `null`.

Request body:

| Field | Type | Required | Default if omitted | Rules |
| --- | --- | --- | --- | --- |
| `title` | string | yes | - | 1 to 200 characters. Cannot be null. |
| `description` | string or null | no | `null` | Free text |
| `status` | string | no | `active` | `active` or `completed`. Cannot be null. |
| `priority` | string | no | `medium` | `low`, `medium`, `high` or `urgent`. Cannot be null. |
| `due_date` | datetime string or null | no | `null` | ISO 8601 |

Example:

```json
{
  "title": "Buy groceries",
  "description": "Milk, eggs, bread, tea",
  "status": "completed",
  "priority": "urgent",
  "due_date": "2030-01-02T09:00:00Z"
}
```

Response: `200` with the updated TaskOut object.

Errors: `401`, `403` (task belongs to another user), `404` (no such task), `422` (bad values, including `null` for `title`, `status` or `priority`).

## 6. Delete a task

`DELETE /tasks/{task_id}`

Auth: yes. Owner only.

Response: `204` with no body.

Errors: `401`, `403` (task belongs to another user), `404` (no such task), `422` (id is not an int).

---

## Example flow

1. Register or log in and get `access_token`.
2. `POST /tasks` with `{"title": "First task"}`. You get `201` with `id: 1`, `status: "active"`, `priority: "medium"`.
3. `GET /tasks` returns `[ { "id": 1, ... } ]`.
4. `GET /tasks/stats` returns `{"total": 1, "active": 1, "completed": 0}`.
5. `PUT /tasks/1` with `{"title": "First task", "status": "completed", "priority": "high"}`. You get `200`.
6. `DELETE /tasks/1` returns `204`.
7. `GET /tasks/1` now returns `404` with `{"detail": "Task not found"}`.

Other details:

- A user cannot see or change another user's task. Such calls return `403` with `{"detail": "Not your task"}`.
