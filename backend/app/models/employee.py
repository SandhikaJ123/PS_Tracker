import enum

from sqlalchemy import Column, String, Enum

from app.models.base import BaseModel


class DeliveryType(str, enum.Enum):
    ONSHORE = "ONSHORE"
    OFFSHORE = "OFFSHORE"
    NEARSHORE = "NEARSHORE"


class EmployeeStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class Employee(BaseModel):
    __tablename__ = "employees"

    name = Column(String, nullable=False)
    emp_code = Column(String, nullable=False, unique=True, index=True)
    email = Column(String, nullable=True)
    location_country = Column(String(2), nullable=False)
    delivery_type = Column(Enum(DeliveryType, name="deliverytype", create_type=False), nullable=False)
    status = Column(Enum(EmployeeStatus, name="employeestatus"), nullable=False, default=EmployeeStatus.ACTIVE)
