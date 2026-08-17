import enum

from sqlalchemy import Column, String, Integer, Enum, Index
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ClientStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class Client(BaseModel):
    __tablename__ = "clients"

    name = Column(String, nullable=False, unique=True, index=True)
    status = Column(Enum(ClientStatus, name="clientstatus"), nullable=False, default=ClientStatus.ACTIVE)
    billing_currency = Column(String(3), nullable=False, default="USD")
    payment_terms_days = Column(Integer, nullable=False, default=30)
    primary_contact_name = Column(String, nullable=True)
    primary_contact_email = Column(String, nullable=True)

    projects = relationship("Project", back_populates="client", lazy="dynamic")
