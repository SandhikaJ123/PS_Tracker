from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ClientCreate(BaseModel):
    name: str
    billing_currency: str = "USD"
    payment_terms_days: int = 30
    primary_contact_name: Optional[str] = None
    primary_contact_email: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    billing_currency: Optional[str] = None
    payment_terms_days: Optional[int] = None
    primary_contact_name: Optional[str] = None
    primary_contact_email: Optional[str] = None


class ClientResponse(BaseModel):
    id: UUID
    name: str
    status: str
    billing_currency: str
    payment_terms_days: int
    primary_contact_name: Optional[str]
    primary_contact_email: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
