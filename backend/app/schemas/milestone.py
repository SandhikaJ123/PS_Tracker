from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class MilestoneCreate(BaseModel):
    project_id: UUID
    sow_id: UUID
    name: str
    amount: Decimal = Field(gt=0)
    percent_complete: Decimal = Field(ge=0, le=100, default=Decimal("0"))
    due_date: Optional[date] = None
    status: str = "PLANNED"


class MilestoneUpdate(BaseModel):
    name: Optional[str] = None
    amount: Optional[Decimal] = Field(None, gt=0)
    percent_complete: Optional[Decimal] = Field(None, ge=0, le=100)
    due_date: Optional[date] = None
    completed_date: Optional[date] = None
    status: Optional[str] = None


class MilestoneResponse(BaseModel):
    id: UUID
    project_id: UUID
    sow_id: UUID
    name: str
    amount: Decimal
    percent_complete: Decimal
    due_date: Optional[date]
    completed_date: Optional[date]
    status: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True
