from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.core.scoping import get_client_scope
from app.models.project import Project, ProjectType, ProjectStatus
from app.models.sow import SOW
from app.models.client import Client
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.services.audit import audit_create, audit_update

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    client_id: Optional[UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(Project)
    if client_scope is not None:
        query = query.filter(Project.client_id.in_(client_scope))
    if client_id:
        query = query.filter(Project.client_id == client_id)
    if status_filter:
        query = query.filter(Project.status == status_filter)
    return query.order_by(Project.name).all()


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if client_scope is not None and project.client_id not in client_scope:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    body: ProjectCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client = db.query(Client).filter(Client.id == body.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    project = Project(
        client_id=body.client_id,
        name=body.name,
        type=ProjectType(body.type),
        start_date=body.start_date,
        end_date=body.end_date,
        delivery_manager=body.delivery_manager,
    )
    db.add(project)
    db.flush()
    audit_create(db, "Project", project.id, current_user.id)
    db.commit()
    db.refresh(project)
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    body: ProjectUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(project, field)
        if field == "status":
            value = ProjectStatus(value)
        elif field == "type":
            value = ProjectType(value)
        if str(old_value) != str(value):
            audit_update(db, "Project", project.id, current_user.id, field, old_value, value)
            setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.status != ProjectStatus.DRAFT:
        raise HTTPException(status_code=409, detail="Only DRAFT projects can be deleted")

    has_sows = db.query(SOW).filter(SOW.project_id == project_id).first()
    if has_sows:
        raise HTTPException(status_code=409, detail="Cannot delete project with SOWs. Remove SOWs first.")

    db.delete(project)
    db.commit()
