import enum

from sqlalchemy import Column, String, Date, Numeric, Boolean, Enum, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class RateUnit(str, enum.Enum):
    HOUR = "HOUR"
    DAY = "DAY"
    MONTH = "MONTH"


class SOWLine(BaseModel):
    __tablename__ = "sow_lines"
    __table_args__ = (
        Index("ix_sow_lines_dates", "effective_from", "effective_to"),
        Index("ix_sow_lines_sow_role_delivery", "sow_id", "role_name", "delivery_type"),
    )

    sow_id = Column(UUID(as_uuid=True), ForeignKey("sows.id"), nullable=False, index=True)
    role_name = Column(String, nullable=False)
    person_name = Column(String, nullable=True)
    delivery_type = Column(Enum("ONSHORE", "OFFSHORE", "NEARSHORE", name="deliverytype", create_type=False), nullable=False)
    rate = Column(Numeric(12, 2), nullable=False)
    rate_unit = Column(Enum(RateUnit, name="rateunit", create_type=False), nullable=False)
    cap_hours = Column(Numeric(10, 2), nullable=True)
    cap_amount = Column(Numeric(14, 2), nullable=True)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    sow = relationship("SOW", back_populates="lines")
