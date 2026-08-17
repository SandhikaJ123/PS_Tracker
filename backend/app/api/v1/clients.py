from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.core.scoping import get_client_scope
from app.models.client import Client, ClientStatus
from app.models.project import Project
from app.models.user import User
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse
from app.services.audit import audit_create, audit_update, audit_deactivate

router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=List[ClientResponse])
def list_clients(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(Client)
    if client_scope is not None:
        query = query.filter(Client.id.in_(client_scope))
    if status_filter:
        query = query.filter(Client.status == status_filter)
    if search:
        query = query.filter(Client.name.ilike(f"%{search}%"))
    return query.order_by(Client.name).offset(offset).limit(limit).all()


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: UUID,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    if client_scope is not None and client_id not in client_scope:
        raise HTTPException(status_code=404, detail="Client not found")
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    body: ClientCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Client).filter(Client.name == body.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Client with this name already exists")

    client = Client(
        name=body.name,
        billing_currency=body.billing_currency,
        payment_terms_days=body.payment_terms_days,
        primary_contact_name=body.primary_contact_name,
        primary_contact_email=body.primary_contact_email,
    )
    db.add(client)
    db.flush()
    audit_create(db, "Client", client.id, current_user.id)
    db.commit()
    db.refresh(client)
    return client


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: UUID,
    body: ClientUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(client, field)
        if field == "status":
            value = ClientStatus(value)
        if str(old_value) != str(value):
            audit_update(db, "Client", client.id, current_user.id, field, old_value, value)
            setattr(client, field, value)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(
    client_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    has_projects = db.query(Project).filter(Project.client_id == client_id).first()
    if has_projects:
        raise HTTPException(status_code=409, detail="Cannot delete client with projects. Remove projects first.")

    db.delete(client)
    db.commit()
