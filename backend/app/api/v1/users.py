from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models.access_mapping import AccessMapping
from app.models.audit_log import AuditLog
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserCreateResponse
from app.auth.password import hash_password
from app.services.audit import audit_create

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=List[UserResponse])
def list_users(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(User).order_by(User.name).all()


@router.post("", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="User with this email already exists")

    try:
        role = UserRole(body.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {body.role}")

    from app.core.config import settings
    import secrets

    temp_password = None
    if settings.AUTH_MODE == "dev":
        password = body.password or secrets.token_urlsafe(12)
        temp_password = password
        pw_hash = hash_password(password)
    else:
        pw_hash = None

    user = User(
        name=body.name,
        email=body.email,
        password_hash=pw_hash,
        role=role,
    )
    db.add(user)
    db.flush()
    audit_create(db, "User", user.id, current_user.id)
    db.commit()
    db.refresh(user)

    response = UserCreateResponse.model_validate(user)
    response.temp_password = temp_password
    return response


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    body: UserUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.name is not None:
        user.name = body.name
    if body.email is not None:
        existing = db.query(User).filter(User.email == body.email, User.id != user_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")
        user.email = body.email
    if body.role is not None:
        try:
            new_role = UserRole(body.role)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid role: {body.role}")

        user.role = new_role
    if body.status is not None:
        try:
            user.status = UserStatus(body.status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {body.status}")

    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    has_audit = db.query(AuditLog).filter(AuditLog.changed_by == user_id).first()
    if has_audit:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete user with audit history. Use Offboard instead.",
        )

    has_mappings = db.query(AccessMapping).filter(AccessMapping.user_id == user_id).first()
    if has_mappings:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete user with access mappings. Remove mappings first or use Offboard.",
        )

    db.delete(user)
    db.commit()
