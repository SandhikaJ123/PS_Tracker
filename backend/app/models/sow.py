import enum

from sqlalchemy import Column, String, Date, Numeric, Enum, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class SOWStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"


class SOW(BaseModel):
    __tablename__ = "sows"

    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    sow_number = Column(String, nullable=False, unique=True, index=True)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=False)
    total_budget_amount = Column(Numeric(14, 2), nullable=True)
    currency = Column(String(3), nullable=False, default="USD")
    status = Column(Enum(SOWStatus, name="sowstatus", create_type=False), nullable=False, default=SOWStatus.DRAFT)
    supersedes_sow_id = Column(UUID(as_uuid=True), ForeignKey("sows.id"), nullable=True)
    document_filename = Column(String, nullable=True)
    document_path = Column(String, nullable=True)
    document_uploaded_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="sows")
    lines = relationship("SOWLine", back_populates="sow", lazy="dynamic")
    supersedes = relationship("SOW", remote_side="SOW.id", foreign_keys=[supersedes_sow_id])
