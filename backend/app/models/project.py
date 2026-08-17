import enum

from sqlalchemy import Column, String, Date, Enum, ForeignKey, CheckConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ProjectType(str, enum.Enum):
    TM = "TM"
    PERIOD = "PERIOD"


class ProjectStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class Project(BaseModel):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="check_project_dates"),
    )

    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    type = Column(Enum(ProjectType, name="projecttype"), nullable=False)
    status = Column(Enum(ProjectStatus, name="projectstatus"), nullable=False, default=ProjectStatus.DRAFT)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    delivery_manager = Column(String, nullable=True)

    client = relationship("Client", back_populates="projects")
    sows = relationship("SOW", back_populates="project", lazy="dynamic")
