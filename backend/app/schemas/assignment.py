from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AssignmentCreate(BaseModel):
    employee_id: UUID
    sow_line_id: UUID
    valid_from: date
    valid_to: Optional[date] = None
    allocation_pct: Decimal = Decimal("100.00")


class AssignmentUpdate(BaseModel):
    valid_to: Optional[date] = None
    allocation_pct: Optional[Decimal] = None
    status: Optional[str] = None


class AssignmentResponse(BaseModel):
    id: UUID
    employee_id: UUID
    project_id: UUID
    sow_line_id: UUID
    valid_from: date
    valid_to: Optional[date]
    allocation_pct: Decimal
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AssignmentDetailResponse(AssignmentResponse):
    employee_name: Optional[str] = None
    employee_code: Optional[str] = None
    role_name: Optional[str] = None
