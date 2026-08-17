from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.core.scoping import get_client_scope
from app.models.employee import Employee, DeliveryType, EmployeeStatus
from app.models.assignment import Assignment
from app.models.project import Project
from app.models.user import User
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeResponse
from app.services.audit import audit_create, audit_update

router = APIRouter(prefix="/employees", tags=["employees"])


def _get_scoped_employee_ids(db: Session, client_scope: Set[UUID]) -> Set[UUID]:
    """AM/VP see only employees mapped to a SOW line on a project belonging to a client in their scope."""
    rows = (
        db.query(Assignment.employee_id)
        .join(Project, Project.id == Assignment.project_id)
        .filter(Project.client_id.in_(client_scope))
        .distinct()
        .all()
    )
    return {r.employee_id for r in rows}


@router.get("", response_model=List[EmployeeResponse])
def list_employees(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(Employee)
    if client_scope is not None:
        allowed_ids = _get_scoped_employee_ids(db, client_scope)
        query = query.filter(Employee.id.in_(allowed_ids))
    if status_filter:
        query = query.filter(Employee.status == status_filter)
    if search:
        query = query.filter(
            (Employee.name.ilike(f"%{search}%")) | (Employee.emp_code.ilike(f"%{search}%"))
        )
    return query.order_by(Employee.name).offset(offset).limit(limit).all()


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: UUID,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    if client_scope is not None:
        allowed_ids = _get_scoped_employee_ids(db, client_scope)
        if employee_id not in allowed_ids:
            raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    body: EmployeeCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Employee).filter(Employee.emp_code == body.emp_code).first()
    if existing:
        raise HTTPException(status_code=409, detail="Employee code already exists")

    employee = Employee(
        name=body.name,
        emp_code=body.emp_code,
        email=body.email,
        location_country=body.location_country,
        delivery_type=DeliveryType(body.delivery_type),
    )
    db.add(employee)
    db.flush()
    audit_create(db, "Employee", employee.id, current_user.id)
    db.commit()
    db.refresh(employee)
    return employee


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: UUID,
    body: EmployeeUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(employee, field)
        if field == "status":
            value = EmployeeStatus(value)
        elif field == "delivery_type":
            value = DeliveryType(value)
        if str(old_value) != str(value):
            audit_update(db, "Employee", employee.id, current_user.id, field, old_value, value)
            setattr(employee, field, value)

    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    has_assignments = db.query(Assignment).filter(Assignment.employee_id == employee_id).first()
    if has_assignments:
        raise HTTPException(status_code=409, detail="Cannot delete employee with assignments. Use deactivate instead.")

    db.delete(employee)
    db.commit()
