from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.audit_log import AuditLog
from app.models.user import User

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: UUID
    entity_type: str
    entity_id: UUID
    action: str
    field_name: Optional[str]
    old_value: Optional[str]
    new_value: Optional[str]
    changed_by: UUID
    changed_by_name: Optional[str] = None
    changed_at: str

    class Config:
        from_attributes = True


router = APIRouter(prefix="/audit-log", tags=["audit"])


@router.get("", response_model=List[AuditLogResponse])
def list_audit_log(
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[UUID] = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.filter(AuditLog.entity_id == entity_id)
    rows = query.order_by(AuditLog.changed_at.desc()).offset(offset).limit(limit).all()

    user_ids = {row.changed_by for row in rows}
    users_map = {}
    if user_ids:
        users = db.query(User).filter(User.id.in_(user_ids)).all()
        users_map = {u.id: u.name for u in users}

    results = []
    for row in rows:
        results.append(AuditLogResponse(
            id=row.id,
            entity_type=row.entity_type,
            entity_id=row.entity_id,
            action=row.action,
            field_name=row.field_name,
            old_value=row.old_value,
            new_value=row.new_value,
            changed_by=row.changed_by,
            changed_by_name=users_map.get(row.changed_by),
            changed_at=str(row.changed_at),
        ))
    return results
