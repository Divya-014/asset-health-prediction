from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WorkOrderCreate(BaseModel):
    asset_id: str
    alert_id: Optional[str] = None
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=4000)
    priority: str = "medium"

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"low", "medium", "high", "critical"}:
            raise ValueError("Priority must be low, medium, high, or critical.")
        return value


class WorkOrderAssign(BaseModel):
    technician_id: str


class WorkOrderComplete(BaseModel):
    work_done: str = Field(min_length=2, max_length=4000)
    notes: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("work_done")
    @classmethod
    def validate_work_done(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Work done cannot be empty.")
        return value


class WorkOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    alert_id: Optional[str]
    technician_id: Optional[str]
    title: str
    description: Optional[str]
    work_done: Optional[str]
    status: str
    priority: str
    created_at: datetime
    completed_at: Optional[datetime]
