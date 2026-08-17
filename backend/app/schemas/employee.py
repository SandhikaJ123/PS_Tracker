from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class EmployeeCreate(BaseModel):
    name: str
    emp_code: str
    email: Optional[str] = None
    location_country: str
    delivery_type: str


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    location_country: Optional[str] = None
    delivery_type: Optional[str] = None
    status: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: UUID
    name: str
    emp_code: str
    email: Optional[str]
    location_country: str
    delivery_type: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
