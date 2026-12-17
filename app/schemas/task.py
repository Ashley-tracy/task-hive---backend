from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

Status = Literal["active", "completed"]
Priority = Literal["low", "medium", "high", "urgent"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Buy groceries"])
    description: str | None = Field(default=None, examples=["Milk, eggs, bread"])
    status: Status = "active"
    priority: Priority = "medium"
    due_date: datetime | None = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "Buy groceries",
                    "description": "Milk, eggs, bread",
                    "status": "active",
                    "priority": "high",
                }
            ]
        }
    }


class TaskUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Buy groceries"])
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

    model_config = {
        "json_schema_extra": {
            "examples": [{"total": 10, "active": 7, "completed": 3}]
        }
    }
