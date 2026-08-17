from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class UserCreate(BaseModel):
    name: str
    email: str
    password: Optional[str] = None
    role: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None


class UserResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserCreateResponse(UserResponse):
    temp_password: Optional[str] = None


class MeResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    status: str

    class Config:
        from_attributes = True
