from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin_or_am
from app.core.scoping import get_client_scope
from app.models.assignment import Assignment
from app.models.project import Project, ProjectStatus
from app.models.sow import SOW, SOWStatus
from app.models.sow_line import SOWLine, RateUnit
from app.models.timesheet_entry import TimesheetEntry, TimesheetStatus
from app.models.user import User
from app.schemas.sow import (
    SOWCreate, SOWUpdate, SOWResponse, SOWWithLinesResponse,
    SOWLineCreate, SOWLineUpdate, SOWLineResponse,
)
from app.services.audit import audit_create, audit_update, write_audit

router = APIRouter(prefix="/sows", tags=["sows"])


def _has_committed_timesheets(db: Session, sow_line_id: UUID) -> bool:
    """Check if any committed timesheet entries exist for a SOW line item."""
    return db.query(TimesheetEntry.id).join(
        Assignment, Assignment.id == TimesheetEntry.assignment_id
    ).filter(
        Assignment.sow_line_id == sow_line_id,
        TimesheetEntry.status == TimesheetStatus.SUBMITTED,
    ).first() is not None


@router.get("", response_model=List[SOWResponse])
def list_sows(
    project_id: Optional[UUID] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(SOW).join(Project, Project.id == SOW.project_id)
    if client_scope is not None:
        query = query.filter(Project.client_id.in_(client_scope))
    if project_id:
        query = query.filter(SOW.project_id == project_id)
    if status_filter:
        query = query.filter(SOW.status == status_filter)
    return query.order_by(SOW.created_at.desc()).all()


@router.get("/{sow_id}", response_model=SOWWithLinesResponse)
def get_sow(
    sow_id: UUID,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if client_scope is not None:
        project = db.query(Project).filter(Project.id == sow.project_id).first()
        if project and project.client_id not in client_scope:
            raise HTTPException(status_code=404, detail="SOW not found")
    lines = db.query(SOWLine).filter(SOWLine.sow_id == sow_id).order_by(SOWLine.created_at).all()
    return SOWWithLinesResponse(
        **{c.key: getattr(sow, c.key) for c in SOW.__table__.columns},
        lines=[SOWLineResponse.model_validate(l) for l in lines],
    )


@router.post("", response_model=SOWResponse, status_code=status.HTTP_201_CREATED)
def create_sow(
    body: SOWCreate,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == body.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Auto-generate SOW number if not provided
    sow_number = body.sow_number
    if not sow_number or sow_number.strip() == "":
        # Count existing SOWs for this project
        count = db.query(SOW).filter(SOW.project_id == body.project_id).count()
        sequence = count + 1
        # Format: SOW-{PROJECT_NAME}-{SEQUENCE}
        project_code = project.name.upper().replace(" ", "-")[:20]  # Limit to 20 chars
        sow_number = f"SOW-{project_code}-{sequence:03d}"

        # If generated number exists (race condition), increment
        while db.query(SOW).filter(SOW.sow_number == sow_number).first():
            sequence += 1
            sow_number = f"SOW-{project_code}-{sequence:03d}"

    # Check for duplicate
    existing = db.query(SOW).filter(SOW.sow_number == sow_number).first()
    if existing:
        raise HTTPException(status_code=409, detail="SOW number already exists")

    sow = SOW(
        project_id=body.project_id,
        sow_number=sow_number,
        effective_from=body.effective_from,
        effective_to=body.effective_to,
        total_budget_amount=body.total_budget_amount,
        currency=body.currency,
        status=SOWStatus.DRAFT,
    )
    db.add(sow)
    db.flush()
    audit_create(db, "SOW", sow.id, current_user.id)
    db.commit()
    db.refresh(sow)
    return sow


@router.put("/{sow_id}", response_model=SOWResponse)
def update_sow(
    sow_id: UUID,
    body: SOWUpdate,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status not in (SOWStatus.DRAFT, SOWStatus.ACTIVE):
        raise HTTPException(status_code=400, detail="Only DRAFT or ACTIVE SOWs can be edited")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(sow, field)
        if str(old_value) != str(value):
            audit_update(db, "SOW", sow.id, current_user.id, field, old_value, value)
            setattr(sow, field, value)

    db.commit()
    db.refresh(sow)
    return sow


@router.delete("/{sow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sow(
    sow_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status != SOWStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only DRAFT SOWs can be deleted")

    # Delete all line items first
    db.query(SOWLine).filter(SOWLine.sow_id == sow_id).delete()

    # Delete uploaded document file if exists
    if sow.document_path:
        import os
        if os.path.exists(sow.document_path):
            try:
                os.remove(sow.document_path)
            except Exception:
                pass  # Continue even if file deletion fails

    # Write audit before deletion
    write_audit(db, "SOW", sow.id, "Delete", current_user.id)

    # Delete the SOW
    db.delete(sow)
    db.commit()


@router.post("/{sow_id}/activate", response_model=SOWResponse)
def activate_sow(
    sow_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status != SOWStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Only DRAFT SOWs can be activated")

    lines = db.query(SOWLine).filter(SOWLine.sow_id == sow_id).all()
    if not lines:
        raise HTTPException(status_code=400, detail="SOW must have at least one line item before activation")

    for line in lines:
        if not line.rate or not line.role_name or not line.rate_unit:
            raise HTTPException(
                status_code=400,
                detail=f"Line item '{line.role_name or 'unnamed'}' is missing required fields"
            )

    sow.status = SOWStatus.ACTIVE
    write_audit(db, "SOW", sow.id, "Activate", current_user.id, "status", "DRAFT", "ACTIVE")

    # Auto-activate parent project
    project = db.query(Project).filter(Project.id == sow.project_id).first()
    if project and project.status != ProjectStatus.ACTIVE:
        old_status = project.status.value
        project.status = ProjectStatus.ACTIVE
        write_audit(db, "Project", project.id, "AutoActivate", current_user.id, "status", old_status, "ACTIVE")

    db.commit()
    db.refresh(sow)
    return sow


@router.post("/{sow_id}/close", response_model=SOWResponse)
def close_sow(
    sow_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status != SOWStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Only ACTIVE SOWs can be closed")

    sow.status = SOWStatus.CLOSED
    write_audit(db, "SOW", sow.id, "Close", current_user.id, "status", "ACTIVE", "CLOSED")
    db.flush()

    _check_auto_close_project(db, sow.project_id, current_user.id)

    db.commit()
    db.refresh(sow)
    return sow


def _check_auto_close_project(db: Session, project_id, user_id):
    """Auto-close project if all its SOWs are CLOSED (no DRAFT or ACTIVE remain)."""
    remaining = db.query(SOW).filter(
        SOW.project_id == project_id,
        SOW.status.in_([SOWStatus.DRAFT, SOWStatus.ACTIVE]),
    ).count()
    if remaining == 0:
        project = db.query(Project).filter(Project.id == project_id).first()
        if project and project.status != ProjectStatus.CLOSED:
            old_status = project.status.value
            project.status = ProjectStatus.CLOSED
            write_audit(db, "Project", project.id, "AutoClose", user_id, "status", old_status, "CLOSED")


@router.post("/{sow_id}/amend", response_model=SOWResponse, status_code=status.HTTP_201_CREATED)
def amend_sow(
    sow_id: UUID,
    body: SOWCreate,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    old_sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not old_sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if old_sow.status != SOWStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Only ACTIVE SOWs can be amended")

    existing = db.query(SOW).filter(SOW.sow_number == body.sow_number).first()
    if existing:
        raise HTTPException(status_code=409, detail="SOW number already exists")

    new_sow = SOW(
        project_id=old_sow.project_id,
        sow_number=body.sow_number,
        effective_from=body.effective_from,
        effective_to=body.effective_to,
        total_budget_amount=body.total_budget_amount,
        currency=body.currency,
        status=SOWStatus.DRAFT,
        supersedes_sow_id=old_sow.id,
    )
    db.add(new_sow)
    db.flush()

    # Copy line items from old SOW as a starting point
    old_lines = db.query(SOWLine).filter(SOWLine.sow_id == old_sow.id).all()
    for old_line in old_lines:
        new_line = SOWLine(
            sow_id=new_sow.id,
            role_name=old_line.role_name,
            delivery_type=old_line.delivery_type,
            rate=old_line.rate,
            rate_unit=old_line.rate_unit,
            cap_hours=old_line.cap_hours,
            cap_amount=old_line.cap_amount,
            effective_from=old_line.effective_from,
            effective_to=old_line.effective_to,
            is_active=old_line.is_active,
        )
        db.add(new_line)

    # Close the old SOW
    old_sow.status = SOWStatus.CLOSED
    write_audit(db, "SOW", old_sow.id, "Supersede", current_user.id, "status", "ACTIVE", "CLOSED")
    audit_create(db, "SOW", new_sow.id, current_user.id)
    db.commit()
    db.refresh(new_sow)
    return new_sow


@router.post("/{sow_id}/upload-document", response_model=SOWResponse)
async def upload_sow_document(
    sow_id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")

    import os
    from datetime import datetime

    upload_dir = os.path.join("uploads", "sow_documents")
    os.makedirs(upload_dir, exist_ok=True)

    safe_filename = f"{sow_id}_{file.filename}"
    file_path = os.path.join(upload_dir, safe_filename)

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    sow.document_filename = file.filename
    sow.document_path = file_path
    sow.document_uploaded_at = datetime.utcnow()

    write_audit(db, "SOW", sow.id, "Update", current_user.id, "document_filename", None, file.filename)
    db.commit()
    db.refresh(sow)
    return sow


@router.post("/{sow_id}/extract", response_model=List[SOWLineResponse])
def extract_sow_lines(
    sow_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    from app.core.config import settings as app_settings
    if not app_settings.ENABLE_AI_EXTRACTION:
        raise HTTPException(status_code=400, detail="AI extraction is disabled")

    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status != SOWStatus.DRAFT:
        raise HTTPException(status_code=400, detail="Can only extract lines for DRAFT SOWs")
    if not sow.document_path:
        raise HTTPException(status_code=400, detail="No document uploaded for this SOW")

    from app.services.sow_extractor import extract_line_items_from_file
    try:
        extracted_data = extract_line_items_from_file(sow.document_path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")

    extracted_lines = extracted_data.get("lines", [])
    extracted_currency = extracted_data.get("currency", "USD")

    if not extracted_lines:
        raise HTTPException(status_code=400, detail="No line items could be extracted from the document")

    # Update SOW currency if extracted
    if extracted_currency and extracted_currency in ("USD", "EUR", "GBP", "INR"):
        sow.currency = extracted_currency
        write_audit(db, "SOW", sow.id, "Update", current_user.id, "currency", sow.currency, extracted_currency)

    created_lines = []
    for item in extracted_lines:
        line = SOWLine(
            sow_id=sow_id,
            role_name=item["role_name"],
            person_name=item.get("person_name"),
            delivery_type=item["delivery_type"],
            rate=item["rate"],
            rate_unit=RateUnit(item["rate_unit"]),
            cap_hours=item.get("cap_hours"),
            cap_amount=item.get("cap_amount"),
            effective_from=item.get("effective_from"),
            effective_to=item.get("effective_to"),
        )
        db.add(line)
        db.flush()
        audit_create(db, "SOWLineItem", line.id, current_user.id)
        created_lines.append(line)

    db.commit()
    for line in created_lines:
        db.refresh(line)
    return created_lines


# --- SOW Line Item endpoints ---

@router.get("/{sow_id}/lines", response_model=List[SOWLineResponse])
def list_sow_lines(
    sow_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    return db.query(SOWLine).filter(SOWLine.sow_id == sow_id).order_by(SOWLine.created_at).all()


@router.post("/{sow_id}/lines", response_model=SOWLineResponse, status_code=status.HTTP_201_CREATED)
def create_sow_line(
    sow_id: UUID,
    body: SOWLineCreate,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")
    if sow.status not in (SOWStatus.DRAFT, SOWStatus.ACTIVE):
        raise HTTPException(status_code=400, detail="Line items can only be added to DRAFT or ACTIVE SOWs")

    line = SOWLine(
        sow_id=sow_id,
        role_name=body.role_name,
        person_name=body.person_name,
        delivery_type=body.delivery_type,
        rate=body.rate,
        rate_unit=RateUnit(body.rate_unit),
        cap_hours=body.cap_hours,
        cap_amount=body.cap_amount,
        effective_from=body.effective_from,
        effective_to=body.effective_to,
    )
    db.add(line)
    db.flush()
    audit_create(db, "SOWLineItem", line.id, current_user.id)
    db.commit()
    db.refresh(line)
    return line


@router.put("/{sow_id}/lines/{line_id}", response_model=SOWLineResponse)
def update_sow_line(
    sow_id: UUID,
    line_id: UUID,
    body: SOWLineUpdate,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    line = db.query(SOWLine).filter(SOWLine.id == line_id, SOWLine.sow_id == sow_id).first()
    if not line:
        raise HTTPException(status_code=404, detail="SOW Line Item not found")

    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if sow.status not in (SOWStatus.DRAFT, SOWStatus.ACTIVE):
        raise HTTPException(status_code=400, detail="Line items can only be edited on DRAFT or ACTIVE SOWs")

    update_data = body.model_dump(exclude_unset=True)

    if sow.status == SOWStatus.ACTIVE and _has_committed_timesheets(db, line_id):
        changed_protected = []
        if "rate" in update_data and str(update_data["rate"]) != str(line.rate):
            changed_protected.append("rate")
        if "rate_unit" in update_data and update_data["rate_unit"] != line.rate_unit.value:
            changed_protected.append("rate_unit")
        if changed_protected:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot change {', '.join(changed_protected)} — committed timesheets exist for this line item",
            )

    for field, value in update_data.items():
        old_value = getattr(line, field)
        if field == "rate_unit" and value:
            value = RateUnit(value)
        if str(old_value) != str(value):
            audit_update(db, "SOWLineItem", line.id, current_user.id, field, old_value, value)
            setattr(line, field, value)

    db.commit()
    db.refresh(line)
    return line


@router.delete("/{sow_id}/lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sow_line(
    sow_id: UUID,
    line_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    line = db.query(SOWLine).filter(SOWLine.id == line_id, SOWLine.sow_id == sow_id).first()
    if not line:
        raise HTTPException(status_code=404, detail="SOW Line Item not found")

    sow = db.query(SOW).filter(SOW.id == sow_id).first()
    if sow.status not in (SOWStatus.DRAFT, SOWStatus.ACTIVE):
        raise HTTPException(status_code=400, detail="Line items can only be deleted from DRAFT or ACTIVE SOWs")

    if _has_committed_timesheets(db, line_id):
        raise HTTPException(
            status_code=400,
            detail="Cannot delete line item — committed timesheets exist against it",
        )

    write_audit(db, "SOWLineItem", line.id, "Delete", current_user.id)
    db.delete(line)
    db.commit()
