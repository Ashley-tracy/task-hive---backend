from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.utils.security import get_current_user
from app.models.user import User
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate, TaskOut, TaskStats

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post(
    "",
    response_model=TaskOut,
    status_code=201,
    summary="Create a task",
    description="Creates a new task owned by the authenticated user. Defaults to status='active' and priority='medium'.",
    responses={
        201: {"description": "Task created"},
        401: {"description": "Missing or invalid token"},
        403: {"description": "Not authorized"},
        422: {"description": "Validation error (missing title, invalid status/priority, etc.)"},
    },
)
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


@router.get(
    "",
    response_model=list[TaskOut],
    summary="List tasks",
    description="Returns the authenticated user's tasks, newest first. Supports filtering by status and priority, and full-text search on title and description.",
    responses={
        200: {"description": "List of tasks"},
        401: {"description": "Missing or invalid token"},
    },
)
def list_tasks(
    status: str | None = Query(None, description="Filter by status: 'active' or 'completed'"),
    search: str | None = Query(None, description="Search term matched against title and description"),
    priority: str | None = Query(None, description="Filter by priority: 'low' | 'medium' | 'high' | 'urgent'"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Task).filter(Task.created_by == current_user.id)
    if status:
        q = q.filter(Task.status == status)
    if priority:
        q = q.filter(Task.priority == priority)
    if search:
        pattern = f"%{search}%"
        q = q.filter(Task.title.ilike(pattern) | Task.description.ilike(pattern))
    return q.order_by(Task.created_at.desc(), Task.id.desc()).all()


@router.get(
    "/stats",
    response_model=TaskStats,
    summary="Task statistics",
    description="Returns counts of the authenticated user's tasks: total, active, and completed.",
    responses={
        200: {"description": "Statistics object"},
        401: {"description": "Missing or invalid token"},
    },
)
def task_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = db.query(Task).filter(Task.created_by == current_user.id).count()
    active = (
        db.query(Task)
        .filter(Task.created_by == current_user.id, Task.status == "active")
        .count()
    )
    completed = (
        db.query(Task)
        .filter(Task.created_by == current_user.id, Task.status == "completed")
        .count()
    )
    return TaskStats(total=total, active=active, completed=completed)


@router.get(
    "/{task_id}",
    response_model=TaskOut,
    summary="Get a task by ID",
    description="Returns a single task by ID. Only the task's owner can view it.",
    responses={
        200: {"description": "Task found"},
        401: {"description": "Missing or invalid token"},
        403: {"description": "You are not the owner of this task"},
        404: {"description": "Task not found"},
    },
)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.created_by != current_user.id:
        raise HTTPException(403, "Not your task")
    return task


@router.put(
    "/{task_id}",
    response_model=TaskOut,
    summary="Replace a task",
    description="Full replacement update. All fields in the request body replace the existing task's fields. Owner only.",
    responses={
        200: {"description": "Task updated"},
        401: {"description": "Missing or invalid token"},
        403: {"description": "You are not the owner of this task"},
        404: {"description": "Task not found"},
        422: {"description": "Validation error"},
    },
)
def replace_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.created_by != current_user.id:
        raise HTTPException(403, "Not your task")
    task.title = payload.title
    task.description = payload.description
    task.status = payload.status
    task.priority = payload.priority
    task.due_date = payload.due_date
    db.commit()
    db.refresh(task)
    return task


@router.delete(
    "/{task_id}",
    status_code=204,
    summary="Delete a task",
    description="Permanently delete a task. Owner only. Returns 204 on success with no body.",
    responses={
        204: {"description": "Task deleted successfully"},
        401: {"description": "Missing or invalid token"},
        403: {"description": "You are not the owner of this task"},
        404: {"description": "Task not found"},
    },
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.created_by != current_user.id:
        raise HTTPException(403, "Not your task")
    db.delete(task)
    db.commit()
    return None
