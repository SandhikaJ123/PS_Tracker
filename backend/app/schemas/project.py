from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ProjectCreate(BaseModel):
    client_id: UUID
    name: str
    type: str
    start_date: date
    end_date: Optional[date] = None
    delivery_manager: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    delivery_manager: Optional[str] = None


class ProjectResponse(BaseModel):
    id: UUID
    client_id: UUID
    name: str
    type: str
    status: str
    start_date: date
    end_date: Optional[date]
    delivery_manager: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
