import enum

from sqlalchemy import Column, String, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import BaseModel


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    EMPLOYEE = "EMPLOYEE"
    FINANCE = "FINANCE"
    ACCOUNT_MANAGER = "ACCOUNT_MANAGER"
    VP = "VP"
    CEO = "CEO"


class UserStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class User(BaseModel):
    __tablename__ = "users"

    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=True)
    role = Column(Enum(UserRole, name="userrole", create_type=False), nullable=False)
    status = Column(Enum(UserStatus, name="userstatus"), nullable=False, default=UserStatus.ACTIVE)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    entra_object_id = Column(String, nullable=True, unique=True, index=True)
    reports_to_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
