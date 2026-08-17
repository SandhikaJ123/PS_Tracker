from typing import Optional, Set
from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.access_mapping import AccessMapping
from app.models.user import User


def get_client_scope(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Optional[Set[UUID]]:
    """Return the set of client IDs this user can access, or None if unrestricted (Admin/CEO)."""
    if current_user.role.value in ("ADMIN", "CEO"):
        return None

    rows = db.query(AccessMapping.client_id).filter(
        AccessMapping.user_id == current_user.id
    ).all()
    return {row.client_id for row in rows}
