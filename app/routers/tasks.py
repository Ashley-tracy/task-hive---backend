# app/routers/tasks.py
# Task CRUD, search/filter, and stats. Every route needs a valid token.
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.utils.security import get_current_user
from app.models.user import User
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate, TaskOut, TaskStats

router = APIRouter(prefix="/tasks", tags=["tasks"])


def find_owned_task(task_id: int, user: User, db: Session) -> Task:
    """Load a task and check that the current user owns it."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.created_by != user.id:
        raise HTTPException(403, "Not your task")
    return task


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = Task(
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        due_date=payload.due_date,
        created_by=current_user.id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=list[TaskOut])
def list_tasks(
    # Query params filter the list. "search" matches the title, any case.
    status: str | None = Query(None),
    priority: str | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Task).filter(Task.created_by == current_user.id)
    if status:
        q = q.filter(Task.status == status)
    if priority:
        q = q.filter(Task.priority == priority)
    if search:
        q = q.filter(Task.title.ilike(f"%{search}%"))
    return q.order_by(Task.created_at.desc()).all()


@router.get("/stats", response_model=TaskStats)
def task_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base = db.query(Task).filter(Task.created_by == current_user.id)
    total = base.count()
    by_status = dict(
        db.query(Task.status, func.count(Task.id))
        .filter(Task.created_by == current_user.id)
        .group_by(Task.status)
        .all()
    )
    by_priority = dict(
        db.query(Task.priority, func.count(Task.id))
        .filter(Task.created_by == current_user.id)
        .group_by(Task.priority)
        .all()
    )
    return TaskStats(total=total, by_status=by_status, by_priority=by_priority)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return find_owned_task(task_id, current_user, db)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = find_owned_task(task_id, current_user, db)
    # Only change the fields the client sent.
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = find_owned_task(task_id, current_user, db)
    db.delete(task)
    db.commit()
    return None
