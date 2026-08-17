from sqlalchemy import Column, Date, Boolean, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ClientAccountManager(BaseModel):
    __tablename__ = "client_account_managers"
    __table_args__ = (
        Index("ix_cam_client_current", "client_id", "valid_to"),
        Index("ix_cam_user_current", "user_id", "valid_to"),
        Index("ix_cam_dates", "valid_from", "valid_to"),
    )

    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=True)
    is_primary = Column(Boolean, nullable=False, default=False)

    client = relationship("Client")
    user = relationship("User")
