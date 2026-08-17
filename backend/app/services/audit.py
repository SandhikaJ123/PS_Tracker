import uuid
from typing import Optional

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def write_audit(
    db: Session,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    changed_by: uuid.UUID,
    field_name: Optional[str] = None,
    old_value: Optional[str] = None,
    new_value: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        field_name=field_name,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
        changed_by=changed_by,
    )
    db.add(entry)
    return entry


def audit_create(db: Session, entity_type: str, entity_id: uuid.UUID, changed_by: uuid.UUID) -> AuditLog:
    return write_audit(db, entity_type, entity_id, "Create", changed_by)


def audit_update(
    db: Session,
    entity_type: str,
    entity_id: uuid.UUID,
    changed_by: uuid.UUID,
    field_name: str,
    old_value,
    new_value,
) -> AuditLog:
    return write_audit(db, entity_type, entity_id, "Update", changed_by, field_name, old_value, new_value)


def audit_deactivate(db: Session, entity_type: str, entity_id: uuid.UUID, changed_by: uuid.UUID) -> AuditLog:
    return write_audit(db, entity_type, entity_id, "Deactivate", changed_by)
