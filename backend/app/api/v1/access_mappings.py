from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.access_mapping import AccessMapping
from app.models.client import Client
from app.models.user import User, UserStatus
from app.schemas.access_mapping import (
    AccessMappingCreate, AccessMappingBulkCreate, AccessMappingResponse,
    UserAccessView, CopyAccessRequest, OffboardResponse,
)
from app.services.audit import write_audit, audit_create

router = APIRouter(prefix="/access-mappings", tags=["access-mappings"])


@router.get("", response_model=List[AccessMappingResponse])
def list_access_mappings(
    user_id: UUID = Query(None),
    client_id: UUID = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AccessMapping)
    if user_id:
        query = query.filter(AccessMapping.user_id == user_id)
    if client_id:
        query = query.filter(AccessMapping.client_id == client_id)

    mappings = query.offset(offset).limit(limit).all()
    results = []
    for m in mappings:
        user = db.query(User).filter(User.id == m.user_id).first()
        client = db.query(Client).filter(Client.id == m.client_id).first()
        results.append(AccessMappingResponse(
            id=m.id,
            user_id=m.user_id,
            client_id=m.client_id,
            user_name=user.name if user else None,
            client_name=client.name if client else None,
        ))
    return results


@router.get("/by-user/{user_id}", response_model=UserAccessView)
def get_user_access(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    mappings = db.query(AccessMapping).filter(AccessMapping.user_id == user_id).all()
    mapping_responses = []
    for m in mappings:
        client = db.query(Client).filter(Client.id == m.client_id).first()
        mapping_responses.append(AccessMappingResponse(
            id=m.id,
            user_id=m.user_id,
            client_id=m.client_id,
            user_name=user.name,
            client_name=client.name if client else None,
        ))

    return UserAccessView(
        user_id=user.id,
        user_name=user.name,
        user_role=user.role.value,
        clients=mapping_responses,
    )


@router.post("", response_model=AccessMappingResponse, status_code=status.HTTP_201_CREATED)
def create_access_mapping(
    body: AccessMappingCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == body.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    client = db.query(Client).filter(Client.id == body.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    existing = db.query(AccessMapping).filter(
        AccessMapping.user_id == body.user_id,
        AccessMapping.client_id == body.client_id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Access mapping already exists")

    mapping = AccessMapping(user_id=body.user_id, client_id=body.client_id)
    db.add(mapping)
    db.flush()
    audit_create(db, "AccessMapping", mapping.id, current_user.id)
    db.commit()
    db.refresh(mapping)

    return AccessMappingResponse(
        id=mapping.id,
        user_id=mapping.user_id,
        client_id=mapping.client_id,
        user_name=user.name,
        client_name=client.name,
    )


@router.post("/bulk", response_model=List[AccessMappingResponse], status_code=status.HTTP_201_CREATED)
def create_bulk_access_mappings(
    body: AccessMappingBulkCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == body.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    results = []
    for client_id in body.client_ids:
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            continue

        existing = db.query(AccessMapping).filter(
            AccessMapping.user_id == body.user_id,
            AccessMapping.client_id == client_id,
        ).first()
        if existing:
            continue

        mapping = AccessMapping(user_id=body.user_id, client_id=client_id)
        db.add(mapping)
        db.flush()
        audit_create(db, "AccessMapping", mapping.id, current_user.id)
        results.append(AccessMappingResponse(
            id=mapping.id,
            user_id=mapping.user_id,
            client_id=mapping.client_id,
            user_name=user.name,
            client_name=client.name,
        ))

    db.commit()
    return results


@router.delete("/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_access_mapping(
    mapping_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    mapping = db.query(AccessMapping).filter(AccessMapping.id == mapping_id).first()
    if not mapping:
        raise HTTPException(status_code=404, detail="Access mapping not found")

    write_audit(db, "AccessMapping", mapping.id, "Delete", current_user.id)
    db.delete(mapping)
    db.commit()


@router.post("/users/{user_id}/copy-access-from", response_model=List[AccessMappingResponse])
def copy_access_from(
    user_id: UUID,
    body: CopyAccessRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found")
    source_user = db.query(User).filter(User.id == body.source_user_id).first()
    if not source_user:
        raise HTTPException(status_code=404, detail="Source user not found")

    source_mappings = db.query(AccessMapping).filter(
        AccessMapping.user_id == body.source_user_id
    ).all()

    results = []
    for sm in source_mappings:
        existing = db.query(AccessMapping).filter(
            AccessMapping.user_id == user_id,
            AccessMapping.client_id == sm.client_id,
        ).first()
        if existing:
            continue

        mapping = AccessMapping(user_id=user_id, client_id=sm.client_id)
        db.add(mapping)
        db.flush()
        audit_create(db, "AccessMapping", mapping.id, current_user.id)
        client = db.query(Client).filter(Client.id == sm.client_id).first()
        results.append(AccessMappingResponse(
            id=mapping.id,
            user_id=mapping.user_id,
            client_id=mapping.client_id,
            user_name=target_user.name,
            client_name=client.name if client else None,
        ))

    db.commit()
    return results


@router.post("/users/{user_id}/offboard", response_model=OffboardResponse)
def offboard_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    mappings = db.query(AccessMapping).filter(AccessMapping.user_id == user_id).all()
    count = len(mappings)

    for m in mappings:
        db.delete(m)

    user.status = UserStatus.INACTIVE
    write_audit(db, "User", user.id, "Offboard", current_user.id, "status", "ACTIVE", "INACTIVE")
    write_audit(db, "User", user.id, "Offboard", current_user.id, "access_mappings_revoked", "0", str(count))
    db.commit()

    return OffboardResponse(user_id=user.id, mappings_revoked=count, status="INACTIVE")
