from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, field_validator


class SOWLineCreate(BaseModel):
    role_name: str
    person_name: Optional[str] = None
    delivery_type: str
    rate: Decimal
    rate_unit: str
    cap_hours: Optional[Decimal] = None
    cap_amount: Optional[Decimal] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None


class SOWLineUpdate(BaseModel):
    role_name: Optional[str] = None
    person_name: Optional[str] = None
    delivery_type: Optional[str] = None
    rate: Optional[Decimal] = None
    rate_unit: Optional[str] = None
    cap_hours: Optional[Decimal] = None
    cap_amount: Optional[Decimal] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    is_active: Optional[bool] = None


class SOWLineResponse(BaseModel):
    id: UUID
    sow_id: UUID
    role_name: str
    person_name: Optional[str]
    delivery_type: str
    rate: Decimal
    rate_unit: str
    cap_hours: Optional[Decimal]
    cap_amount: Optional[Decimal]
    effective_from: Optional[date]
    effective_to: Optional[date]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SOWCreate(BaseModel):
    project_id: UUID
    sow_number: str
    effective_from: date
    effective_to: date
    total_budget_amount: Optional[Decimal] = None
    currency: str = "USD"

    @field_validator("effective_to")
    @classmethod
    def end_after_start(cls, v, info):
        if "effective_from" in info.data and info.data["effective_from"] and v < info.data["effective_from"]:
            raise ValueError("effective_to must be on or after effective_from")
        return v


class SOWUpdate(BaseModel):
    sow_number: Optional[str] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    total_budget_amount: Optional[Decimal] = None
    currency: Optional[str] = None


class SOWResponse(BaseModel):
    id: UUID
    project_id: UUID
    sow_number: str
    effective_from: date
    effective_to: date
    total_budget_amount: Optional[Decimal]
    currency: str
    status: str
    supersedes_sow_id: Optional[UUID]
    document_filename: Optional[str]
    document_path: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SOWWithLinesResponse(SOWResponse):
    lines: List[SOWLineResponse] = []
