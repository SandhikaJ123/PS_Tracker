import enum

from sqlalchemy import Column, String, Integer, Date, Numeric, Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class BatchStatus(str, enum.Enum):
    PENDING_VALIDATION = "PENDING_VALIDATION"
    VALIDATED = "VALIDATED"
    COMMITTED = "COMMITTED"
    SUPERSEDED = "SUPERSEDED"


class RowStatus(str, enum.Enum):
    VALID = "VALID"
    FLAGGED = "FLAGGED"
    COMMITTED = "COMMITTED"
    SUPERSEDED = "SUPERSEDED"


class TimesheetUploadBatch(BaseModel):
    __tablename__ = "timesheet_upload_batches"

    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    status = Column(Enum(BatchStatus, name="batchstatus", create_type=False), nullable=False, default=BatchStatus.PENDING_VALIDATION)
    supersedes_batch_id = Column(UUID(as_uuid=True), ForeignKey("timesheet_upload_batches.id"), nullable=True)
    total_rows = Column(Integer, nullable=False, default=0)
    valid_rows = Column(Integer, nullable=False, default=0)
    flagged_rows = Column(Integer, nullable=False, default=0)

    rows = relationship("TimesheetBatchRow", back_populates="batch", lazy="dynamic")
    supersedes = relationship("TimesheetUploadBatch", remote_side="TimesheetUploadBatch.id", foreign_keys=[supersedes_batch_id])


class TimesheetBatchRow(BaseModel):
    __tablename__ = "timesheet_batch_rows"

    batch_id = Column(UUID(as_uuid=True), ForeignKey("timesheet_upload_batches.id"), nullable=False, index=True)
    row_number = Column(Integer, nullable=False)
    emp_code = Column(String, nullable=False)
    week_ending = Column(Date, nullable=False)
    project_code = Column(String, nullable=False)
    hours = Column(Numeric(5, 2), nullable=False)
    task_description = Column(Text, nullable=True)
    status = Column(Enum(RowStatus, name="rowstatus", create_type=False), nullable=False, default=RowStatus.VALID)
    flag_reason = Column(String, nullable=True)
    resolved_employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    resolved_assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=True)
    committed_timesheet_id = Column(UUID(as_uuid=True), ForeignKey("timesheet_entries.id"), nullable=True)

    batch = relationship("TimesheetUploadBatch", back_populates="rows")
    resolved_employee = relationship("Employee", foreign_keys=[resolved_employee_id], lazy="joined")
