import enum

from sqlalchemy import Column, Date, Numeric, Enum, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class AssignmentStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"


class Assignment(BaseModel):
    __tablename__ = "assignments"
    __table_args__ = (
        Index("ix_assignments_employee_dates", "employee_id", "valid_from", "valid_to"),
        Index("ix_assignments_sow_line_dates", "sow_line_id", "valid_from", "valid_to"),
    )

    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    sow_line_id = Column(UUID(as_uuid=True), ForeignKey("sow_lines.id"), nullable=False, index=True)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=True)
    allocation_pct = Column(Numeric(5, 2), nullable=False)
    status = Column(Enum(AssignmentStatus, name="assignmentstatus", create_type=False), nullable=False, default=AssignmentStatus.ACTIVE)

    employee = relationship("Employee")
    project = relationship("Project")
    sow_line = relationship("SOWLine")
