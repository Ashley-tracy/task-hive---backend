
from datetime import datetime

import pytest

from app.models.task import Task


def create_task(client, headers, **overrides):
    payload = {"title": "Test task"}
    payload.update(overrides)
    response = client.post("/tasks", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_tasks_require_authentication(client):
    response = client.get("/tasks")
    assert response.status_code in (401, 403)


def test_tasks_reject_invalid_token(client):
    response = client.get(
        "/tasks",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


def test_create_task_minimal_defaults(client, auth_headers):
    response = client.post(
        "/tasks",
        json={"title": "First task"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "First task"
    assert data["description"] is None
    assert data["status"] == "active"
    assert data["priority"] == "medium"
    assert data["assignee_id"] is None
    assert data["created_by"] > 0


def test_create_task_full(client, auth_headers):
    payload = {
        "title": "Full task",
        "description": "Some description",
        "status": "completed",
        "priority": "high",
        "due_date": "2030-01-01T10:00:00Z",
    }
    response = client.post("/tasks", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["description"] == "Some description"
    assert data["status"] == "completed"
    assert data["priority"] == "high"
    assert data["due_date"] is not None


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "x" * 201},
        {"title": "Valid", "status": "done"},
        {"title": "Valid", "priority": "extreme"},
    ],
)
def test_create_task_validation(client, auth_headers, payload):
    response = client.post("/tasks", json=payload, headers=auth_headers)
    assert response.status_code == 422


def test_list_tasks_empty(client, auth_headers):
    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_list_tasks_and_filters(client, auth_headers):
    create_task(
        client, auth_headers,
        title="Alpha", description="first thing",
        status="active", priority="low",
    )
    create_task(
        client, auth_headers,
        title="Beta", description="second thing",
        status="completed", priority="high",
    )
    create_task(
        client, auth_headers,
        title="Gamma", description="third thing",
        status="active", priority="high",
    )

    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) == 3

    response = client.get(
        "/tasks", params={"status": "active"}, headers=auth_headers
    )
    assert {task["title"] for task in response.json()} == {"Alpha", "Gamma"}

    response = client.get(
        "/tasks", params={"priority": "high"}, headers=auth_headers
    )
    assert {task["title"] for task in response.json()} == {"Beta", "Gamma"}

    response = client.get(
        "/tasks", params={"search": "second"}, headers=auth_headers
    )
    assert [task["title"] for task in response.json()] == ["Beta"]

    response = client.get(
        "/tasks", params={"search": "alpha"}, headers=auth_headers
    )
    assert [task["title"] for task in response.json()] == ["Alpha"]

    response = client.get(
        "/tasks",
        params={"status": "active", "priority": "high"},
        headers=auth_headers,
    )
    assert [task["title"] for task in response.json()] == ["Gamma"]

    response = client.get(
        "/tasks", params={"search": "does-not-exist"}, headers=auth_headers
    )
    assert response.json() == []


def test_task_stats(client, auth_headers):
    create_task(client, auth_headers, title="Active 1", status="active")
    create_task(client, auth_headers, title="Done 1", status="completed")
    create_task(client, auth_headers, title="Done 2", status="completed")

    response = client.get("/tasks/stats", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"total": 3, "active": 1, "completed": 2}


def test_list_tasks_order_is_stable_for_same_second(client, auth_headers, db):
    create_task(client, auth_headers, title="First")
    create_task(client, auth_headers, title="Second")
    create_task(client, auth_headers, title="Third")

    # Put all tasks in the same second to test the id tie-breaker.
    same_time = datetime(2026, 1, 1, 12, 0, 0)
    db.query(Task).update({"created_at": same_time})
    db.commit()

    response = client.get("/tasks", headers=auth_headers)
    assert response.status_code == 200
    titles = [task["title"] for task in response.json()]
    assert titles == ["Third", "Second", "First"]


def test_get_task_success(client, auth_headers):
    task = create_task(client, auth_headers, title="Find me")
    response = client.get(f"/tasks/{task['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Find me"


def test_get_task_not_found(client, auth_headers):
    response = client.get("/tasks/999999", headers=auth_headers)
    assert response.status_code == 404


def test_get_task_forbidden_for_other_user(client, auth_headers, make_user):
    task = create_task(client, auth_headers, title="Mine")
    other_token = make_user(email="other-get@example.com")
    response = client.get(
        f"/tasks/{task['id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


def test_update_task_success(client, auth_headers):
    task = create_task(
        client, auth_headers,
        title="Old title",
        description="old description",
        status="active",
        priority="low",
    )
    payload = {
        "title": "New title",
        "description": "new description",
        "status": "completed",
        "priority": "urgent",
        "due_date": "2031-02-03T09:00:00Z",
    }
    response = client.put(
        f"/tasks/{task['id']}", json=payload, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "New title"
    assert data["description"] == "new description"
    assert data["status"] == "completed"
    assert data["priority"] == "urgent"
    assert data["due_date"] is not None


def test_update_task_not_found(client, auth_headers):
    response = client.put(
        "/tasks/999999", json={"title": "Nope"}, headers=auth_headers
    )
    assert response.status_code == 404


def test_update_task_forbidden_for_other_user(client, auth_headers, make_user):
    task = create_task(client, auth_headers, title="Mine")
    other_token = make_user(email="other-update@example.com")
    response = client.put(
        f"/tasks/{task['id']}",
        json={"title": "Hijacked"},
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


def test_update_task_validation(client, auth_headers):
    task = create_task(client, auth_headers, title="Valid")
    response = client.put(
        f"/tasks/{task['id']}", json={"title": ""}, headers=auth_headers
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"title": None},
        {"title": "Valid", "status": None},
        {"title": "Valid", "priority": None},
    ],
)
def test_update_task_rejects_null_values(client, auth_headers, payload):
    task = create_task(client, auth_headers, title="Valid")
    response = client.put(
        f"/tasks/{task['id']}", json=payload, headers=auth_headers
    )
    assert response.status_code == 422


def test_delete_task_success(client, auth_headers):
    task = create_task(client, auth_headers, title="Delete me")
    response = client.delete(f"/tasks/{task['id']}", headers=auth_headers)
    assert response.status_code == 204
    response = client.get(f"/tasks/{task['id']}", headers=auth_headers)
    assert response.status_code == 404


def test_delete_task_not_found(client, auth_headers):
    response = client.delete("/tasks/999999", headers=auth_headers)
    assert response.status_code == 404


def test_delete_task_forbidden_for_other_user(client, auth_headers, make_user):
    task = create_task(client, auth_headers, title="Mine")
    other_token = make_user(email="other-delete@example.com")
    response = client.delete(
        f"/tasks/{task['id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403
