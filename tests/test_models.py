from app.models.user import User
from app.models.task import Task


def test_create_user_model(db):
    user = User(name="Test", email="test@example.com", password_hash="hashed")
    db.add(user)
    db.commit()
    db.refresh(user)
    assert user.id is not None
    assert user.email == "test@example.com"


def test_create_task_model(db):
    user = User(name="Creator", email="c@example.com", password_hash="hashed")
    db.add(user)
    db.commit()
    db.refresh(user)

    task = Task(title="Write tests", created_by=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)

    assert task.id is not None
    assert task.status == "active"
    assert task.priority == "medium"    