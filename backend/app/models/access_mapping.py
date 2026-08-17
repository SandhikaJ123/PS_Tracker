from sqlalchemy import Column, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class AccessMapping(BaseModel):
    __tablename__ = "access_mappings"
    __table_args__ = (
        UniqueConstraint("user_id", "client_id", name="uq_access_user_client"),
    )

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False, index=True)

    user = relationship("User")
    client = relationship("Client")
