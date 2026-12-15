from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

Status = Literal["active", "completed"]
Priority = Literal["low", "medium", "high", "urgent"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Status = "active"
    priority: Priority = "medium"
    due_date: datetime | None = None


class TaskUpdate(BaseModel):
    """Full replacement body for PUT /tasks/{id}."""
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Status = "active"
    priority: Priority = "medium"
    due_date: datetime | None = None


class TaskOut(BaseModel):
    id: int
    title: str
    description: str | None
    status: Status
    priority: Priority
    assignee_id: int | None
    created_by: int
    due_date: datetime | None
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class TaskStats(BaseModel):
    total: int
    active: int
    completed: int
