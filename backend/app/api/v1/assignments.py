from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.core.scoping import get_client_scope
from app.models.assignment import Assignment, AssignmentStatus
from app.models.employee import Employee
from app.models.project import Project
from app.models.sow_line import SOWLine
from app.models.sow import SOW, SOWStatus
from app.models.user import User
from app.schemas.assignment import AssignmentCreate, AssignmentUpdate, AssignmentResponse, AssignmentDetailResponse
from app.services.audit import audit_create, audit_update, write_audit

router = APIRouter(prefix="/assignments", tags=["assignments"])


@router.get("", response_model=List[AssignmentDetailResponse])
def list_assignments(
    sow_line_id: Optional[UUID] = Query(None),
    project_id: Optional[UUID] = Query(None),
    employee_id: Optional[UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(Assignment)
    if client_scope is not None:
        query = query.join(Project, Project.id == Assignment.project_id).filter(
            Project.client_id.in_(client_scope)
        )
    if sow_line_id:
        query = query.filter(Assignment.sow_line_id == sow_line_id)
    if project_id:
        query = query.filter(Assignment.project_id == project_id)
    if employee_id:
        query = query.filter(Assignment.employee_id == employee_id)
    if status_filter:
        query = query.filter(Assignment.status == status_filter)

    assignments = query.order_by(Assignment.valid_from.desc()).all()

    results = []
    for a in assignments:
        emp = db.query(Employee).filter(Employee.id == a.employee_id).first()
        line = db.query(SOWLine).filter(SOWLine.id == a.sow_line_id).first()
        results.append(AssignmentDetailResponse(
            id=a.id,
            employee_id=a.employee_id,
            project_id=a.project_id,
            sow_line_id=a.sow_line_id,
            valid_from=a.valid_from,
            valid_to=a.valid_to,
            allocation_pct=a.allocation_pct,
            status=a.status.value,
            created_at=a.created_at,
            updated_at=a.updated_at,
            employee_name=emp.name if emp else None,
            employee_code=emp.emp_code if emp else None,
            role_name=line.role_name if line else None,
        ))
    return results


@router.get("/{assignment_id}", response_model=AssignmentDetailResponse)
def get_assignment(
    assignment_id: UUID,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    a = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if client_scope is not None:
        project = db.query(Project).filter(Project.id == a.project_id).first()
        if project and project.client_id not in client_scope:
            raise HTTPException(status_code=404, detail="Assignment not found")
    emp = db.query(Employee).filter(Employee.id == a.employee_id).first()
    line = db.query(SOWLine).filter(SOWLine.id == a.sow_line_id).first()
    return AssignmentDetailResponse(
        id=a.id,
        employee_id=a.employee_id,
        project_id=a.project_id,
        sow_line_id=a.sow_line_id,
        valid_from=a.valid_from,
        valid_to=a.valid_to,
        allocation_pct=a.allocation_pct,
        status=a.status.value,
        created_at=a.created_at,
        updated_at=a.updated_at,
        employee_name=emp.name if emp else None,
        employee_code=emp.emp_code if emp else None,
        role_name=line.role_name if line else None,
    )


@router.post("", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_assignment(
    body: AssignmentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(Employee.id == body.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    sow_line = db.query(SOWLine).filter(SOWLine.id == body.sow_line_id).first()
    if not sow_line:
        raise HTTPException(status_code=404, detail="SOW Line Item not found")

    sow = db.query(SOW).filter(SOW.id == sow_line.sow_id).first()
    if sow.status != SOWStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Assignments can only be created on ACTIVE SOWs")

    assignment = Assignment(
        employee_id=body.employee_id,
        project_id=sow.project_id,
        sow_line_id=body.sow_line_id,
        valid_from=body.valid_from,
        valid_to=body.valid_to,
        allocation_pct=body.allocation_pct,
        status=AssignmentStatus.ACTIVE,
    )
    db.add(assignment)
    db.flush()
    audit_create(db, "EmployeeLineMapping", assignment.id, current_user.id)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.put("/{assignment_id}", response_model=AssignmentResponse)
def update_assignment(
    assignment_id: UUID,
    body: AssignmentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(assignment, field)
        if field == "status" and value:
            value = AssignmentStatus(value)
        if str(old_value) != str(value):
            audit_update(db, "EmployeeLineMapping", assignment.id, current_user.id, field, old_value, value)
            setattr(assignment, field, value)

    db.commit()
    db.refresh(assignment)
    return assignment


@router.post("/{assignment_id}/end", response_model=AssignmentResponse)
def end_assignment(
    assignment_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if assignment.status == AssignmentStatus.ENDED:
        raise HTTPException(status_code=400, detail="Assignment is already ended")

    from datetime import date
    old_valid_to = assignment.valid_to
    assignment.valid_to = date.today()
    assignment.status = AssignmentStatus.ENDED

    # Audit both the date change and status change
    write_audit(db, "EmployeeLineMapping", assignment.id, "Update", current_user.id, "valid_to", old_valid_to, date.today())
    write_audit(db, "EmployeeLineMapping", assignment.id, "Update", current_user.id, "status", "ACTIVE", "ENDED")

    db.commit()
    db.refresh(assignment)
    return assignment
