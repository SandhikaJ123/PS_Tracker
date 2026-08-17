import enum

from sqlalchemy import Column, String, Date, Numeric, Enum, ForeignKey, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ConsumptionType(str, enum.Enum):
    TM = "TM"
    FIXED = "FIXED"


class ConsumptionSummary(BaseModel):
    __tablename__ = "consumption_summaries"
    __table_args__ = (
        UniqueConstraint("sow_line_id", "period_start", "period_end", name="uq_consumption_line_period"),
        Index("ix_consumption_client_period", "client_id", "period_start"),
    )

    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    sow_id = Column(UUID(as_uuid=True), ForeignKey("sows.id"), nullable=False, index=True)
    sow_line_id = Column(UUID(as_uuid=True), ForeignKey("sow_lines.id"), nullable=True)
    milestone_id = Column(UUID(as_uuid=True), ForeignKey("milestones.id"), nullable=True)
    consumption_type = Column(Enum(ConsumptionType, name="consumptiontype", create_type=False), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    total_hours = Column(Numeric(10, 2), nullable=True)
    rate = Column(Numeric(12, 2), nullable=True)
    amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="USD")

    client = relationship("Client")
    project = relationship("Project")
    sow = relationship("SOW")
    sow_line = relationship("SOWLine")
    milestone = relationship("Milestone")
