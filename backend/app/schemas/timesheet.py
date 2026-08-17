from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel


class TimesheetBatchRowResponse(BaseModel):
    id: UUID
    row_number: int
    emp_code: str
    emp_name: Optional[str] = None
    week_ending: date
    project_code: str
    hours: Decimal
    task_description: Optional[str]
    status: str
    flag_reason: Optional[str]
    resolved_employee_id: Optional[UUID]
    resolved_assignment_id: Optional[UUID]

    class Config:
        from_attributes = True


class TimesheetBatchResponse(BaseModel):
    id: UUID
    uploaded_by: UUID
    filename: str
    status: str
    supersedes_batch_id: Optional[UUID]
    total_rows: int
    valid_rows: int
    flagged_rows: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TimesheetBatchDetailResponse(TimesheetBatchResponse):
    valid_row_list: List[TimesheetBatchRowResponse] = []
    flagged_row_list: List[TimesheetBatchRowResponse] = []
