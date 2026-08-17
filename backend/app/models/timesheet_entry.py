import enum

from sqlalchemy import Column, String, Date, Numeric, DateTime, Enum, ForeignKey, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class TimesheetStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class TimesheetEntry(BaseModel):
    __tablename__ = "timesheet_entries"
    __table_args__ = (
        UniqueConstraint("assignment_id", "work_date", name="uq_timesheet_assignment_date"),
        Index("ix_timesheet_status_date", "status", "work_date"),
    )

    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False, index=True)
    work_date = Column(Date, nullable=False, index=True)
    hours = Column(Numeric(5, 2), nullable=False)
    note = Column(String, nullable=True)
    status = Column(Enum(TimesheetStatus, name="timesheetstatus", create_type=False), nullable=False, default=TimesheetStatus.DRAFT)
    rejected_reason = Column(String, nullable=True)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    assignment = relationship("Assignment")
