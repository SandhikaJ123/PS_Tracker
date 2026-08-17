import enum

from sqlalchemy import Column, String, Date, Numeric, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class MilestoneStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Milestone(BaseModel):
    __tablename__ = "milestones"

    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    sow_id = Column(UUID(as_uuid=True), ForeignKey("sows.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    percent_complete = Column(Numeric(5, 2), nullable=False, default=0)
    due_date = Column(Date, nullable=True)
    completed_date = Column(Date, nullable=True)
    status = Column(Enum(MilestoneStatus, name="milestonestatus", create_type=False), nullable=False, default=MilestoneStatus.PLANNED)

    project = relationship("Project")
    sow = relationship("SOW")
