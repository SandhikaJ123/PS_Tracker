import csv
import io
from decimal import Decimal, InvalidOperation
from typing import List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func as sa_func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin_or_am
from app.core.scoping import get_client_scope
from app.models.assignment import Assignment, AssignmentStatus
from app.models.client import Client
from app.models.employee import Employee
from app.models.project import Project
from app.models.timesheet_batch import TimesheetUploadBatch, TimesheetBatchRow, BatchStatus, RowStatus
from app.models.timesheet_entry import TimesheetEntry, TimesheetStatus
from app.models.user import User
from app.schemas.timesheet import TimesheetBatchResponse, TimesheetBatchDetailResponse, TimesheetBatchRowResponse
from app.services.audit import audit_create, write_audit
from app.services.timesheet_parser import parse_timesheet_file

router = APIRouter(prefix="/timesheets", tags=["timesheets"])

TEMPLATE_COLUMNS = ["EmployeeCode", "MonthEnding", "ProjectCode", "Hours", "TaskDescription"]


@router.get("/template")
def download_template():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(TEMPLATE_COLUMNS)
    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=timesheet_template.csv"},
    )


@router.get("/batches", response_model=List[TimesheetBatchResponse])
def list_batches(
    status_filter: Optional[str] = Query(None, alias="status"),
    client_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(TimesheetUploadBatch)
    if status_filter:
        query = query.filter(TimesheetUploadBatch.status == status_filter)

    # Determine effective client filter: explicit param or user's scope
    effective_client_ids = None
    if client_id:
        effective_client_ids = [client_id]
    elif client_scope is not None:
        effective_client_ids = list(client_scope)

    if effective_client_ids:
        project_codes = [p.name for p in db.query(Project.name).filter(Project.client_id.in_(effective_client_ids)).all()]
        if project_codes:
            batch_ids = db.query(TimesheetBatchRow.batch_id).filter(
                TimesheetBatchRow.project_code.in_(project_codes)
            ).distinct().subquery()
            query = query.filter(TimesheetUploadBatch.id.in_(batch_ids))
        else:
            return []
    return query.order_by(TimesheetUploadBatch.created_at.desc()).all()


@router.get("/batches/{batch_id}", response_model=TimesheetBatchDetailResponse)
def get_batch(
    batch_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    batch = db.query(TimesheetUploadBatch).filter(TimesheetUploadBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    valid_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status.in_([RowStatus.VALID, RowStatus.COMMITTED]),
    ).order_by(TimesheetBatchRow.row_number).all()

    flagged_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.FLAGGED,
    ).order_by(TimesheetBatchRow.row_number).all()

    return TimesheetBatchDetailResponse(
        id=batch.id,
        uploaded_by=batch.uploaded_by,
        filename=batch.filename,
        status=batch.status.value,
        supersedes_batch_id=batch.supersedes_batch_id,
        total_rows=batch.total_rows,
        valid_rows=batch.valid_rows,
        flagged_rows=batch.flagged_rows,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        valid_row_list=[_row_to_response(r, db) for r in valid_rows],
        flagged_row_list=[_row_to_response(r, db) for r in flagged_rows],
    )


@router.post("/upload", response_model=TimesheetBatchDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_timesheet(
    file: UploadFile = File(...),
    supersedes_batch_id: Optional[UUID] = Query(None),
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    """Upload and parse a timesheet file. Does NOT run business validation."""
    if supersedes_batch_id:
        target_batch = db.query(TimesheetUploadBatch).filter(
            TimesheetUploadBatch.id == supersedes_batch_id
        ).first()
        if not target_batch:
            raise HTTPException(status_code=404, detail="Target batch to supersede not found")
        if target_batch.status != BatchStatus.COMMITTED:
            raise HTTPException(status_code=400, detail="Can only supersede COMMITTED batches")

    content = await file.read()
    try:
        parsed_rows = parse_timesheet_file(content, file.filename or "upload.csv")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    batch = TimesheetUploadBatch(
        uploaded_by=current_user.id,
        filename=file.filename or "upload.csv",
        status=BatchStatus.PENDING_VALIDATION,
        supersedes_batch_id=supersedes_batch_id,
    )
    db.add(batch)
    db.flush()

    from datetime import date as date_type
    valid_count = 0
    flagged_count = 0
    batch_rows = []

    for idx, row in enumerate(parsed_rows, start=1):
        emp_code = (row.get("EmployeeCode") or "").strip()
        week_ending_str = (row.get("MonthEnding") or row.get("WeekEnding") or row.get("month_ending") or "").strip()
        project_code = (row.get("ProjectCode") or "").strip()
        hours_str = (row.get("Hours") or "").strip()
        task_desc = (row.get("TaskDescription") or "").strip() or None

        if not emp_code or not week_ending_str or not project_code or not hours_str:
            batch_rows.append(TimesheetBatchRow(
                batch_id=batch.id, row_number=idx, emp_code=emp_code or "",
                week_ending=date_type(1900, 1, 1), project_code=project_code or "",
                hours=Decimal("0"), task_description=task_desc,
                status=RowStatus.FLAGGED, flag_reason="Missing required fields",
            ))
            flagged_count += 1
            continue

        try:
            parts = week_ending_str.replace("/", "-").split("-")
            if len(parts[0]) == 4:
                week_ending = date_type(int(parts[0]), int(parts[1]), int(parts[2]))
            elif int(parts[0]) > 12:
                # DD-MM-YYYY format
                week_ending = date_type(int(parts[2]), int(parts[1]), int(parts[0]))
            else:
                # MM-DD-YYYY format
                week_ending = date_type(int(parts[2]), int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            batch_rows.append(TimesheetBatchRow(
                batch_id=batch.id, row_number=idx, emp_code=emp_code,
                week_ending=date_type(1900, 1, 1), project_code=project_code,
                hours=Decimal("0"), task_description=task_desc,
                status=RowStatus.FLAGGED, flag_reason=f"Invalid date: {week_ending_str}",
            ))
            flagged_count += 1
            continue

        try:
            hours = Decimal(hours_str)
        except InvalidOperation:
            batch_rows.append(TimesheetBatchRow(
                batch_id=batch.id, row_number=idx, emp_code=emp_code,
                week_ending=week_ending, project_code=project_code,
                hours=Decimal("0"), task_description=task_desc,
                status=RowStatus.FLAGGED, flag_reason=f"Invalid hours: {hours_str}",
            ))
            flagged_count += 1
            continue

        batch_rows.append(TimesheetBatchRow(
            batch_id=batch.id, row_number=idx, emp_code=emp_code,
            week_ending=week_ending, project_code=project_code,
            hours=hours, task_description=task_desc,
            status=RowStatus.VALID,
        ))
        valid_count += 1

    db.add_all(batch_rows)
    batch.total_rows = valid_count + flagged_count
    batch.valid_rows = valid_count
    batch.flagged_rows = flagged_count

    audit_create(db, "TimesheetBatch", batch.id, current_user.id)
    db.commit()
    db.refresh(batch)

    valid_rows_list = [r for r in batch_rows if r.status == RowStatus.VALID]
    flagged_rows_list = [r for r in batch_rows if r.status == RowStatus.FLAGGED]

    return TimesheetBatchDetailResponse(
        id=batch.id,
        uploaded_by=batch.uploaded_by,
        filename=batch.filename,
        status=batch.status.value,
        supersedes_batch_id=batch.supersedes_batch_id,
        total_rows=batch.total_rows,
        valid_rows=batch.valid_rows,
        flagged_rows=batch.flagged_rows,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        valid_row_list=[_row_to_response(r, db) for r in valid_rows_list],
        flagged_row_list=[_row_to_response(r, db) for r in flagged_rows_list],
    )


@router.post("/batches/{batch_id}/validate", response_model=TimesheetBatchDetailResponse)
def validate_batch(
    batch_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    """Run business validation on a PENDING_VALIDATION batch."""
    batch = db.query(TimesheetUploadBatch).filter(TimesheetUploadBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if batch.status not in (BatchStatus.PENDING_VALIDATION, BatchStatus.VALIDATED):
        raise HTTPException(status_code=400, detail="Only PENDING_VALIDATION or VALIDATED batches can be validated")

    # Reset all non-parse-error flagged rows back to VALID for revalidation
    db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.FLAGGED,
        ~TimesheetBatchRow.flag_reason.in_(["Missing required fields"]),
        ~TimesheetBatchRow.flag_reason.like("Invalid date:%"),
        ~TimesheetBatchRow.flag_reason.like("Invalid hours:%"),
    ).update({
        TimesheetBatchRow.status: RowStatus.VALID,
        TimesheetBatchRow.flag_reason: None,
    }, synchronize_session="fetch")

    rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.VALID,
    ).all()

    # Count parse-error rows that remain flagged
    parse_error_count = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.FLAGGED,
    ).count()

    valid_count = 0
    flagged_count = parse_error_count

    for row in rows:
        flag_reason = _validate_row(db, row.emp_code, row.week_ending, row.project_code, row.hours, batch_id)
        if flag_reason:
            row.status = RowStatus.FLAGGED
            row.flag_reason = flag_reason
            flagged_count += 1
        else:
            employee = db.query(Employee).filter(Employee.emp_code == row.emp_code).first()
            project = _find_project_by_name(db, row.project_code)
            assignment = _find_assignment(db, employee.id, project.id, row.week_ending) if employee and project else None
            row.resolved_employee_id = employee.id if employee else None
            row.resolved_assignment_id = assignment.id if assignment else None
            valid_count += 1

    batch.valid_rows = valid_count
    batch.flagged_rows = flagged_count
    batch.status = BatchStatus.VALIDATED

    write_audit(db, "TimesheetBatch", batch.id, "Validate", current_user.id, "status", "PENDING_VALIDATION", "VALIDATED")
    db.commit()
    db.refresh(batch)

    valid_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status.in_([RowStatus.VALID, RowStatus.COMMITTED]),
    ).order_by(TimesheetBatchRow.row_number).all()

    flagged_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.FLAGGED,
    ).order_by(TimesheetBatchRow.row_number).all()

    return TimesheetBatchDetailResponse(
        id=batch.id,
        uploaded_by=batch.uploaded_by,
        filename=batch.filename,
        status=batch.status.value,
        supersedes_batch_id=batch.supersedes_batch_id,
        total_rows=batch.total_rows,
        valid_rows=batch.valid_rows,
        flagged_rows=batch.flagged_rows,
        created_at=batch.created_at,
        updated_at=batch.updated_at,
        valid_row_list=[_row_to_response(r, db) for r in valid_rows],
        flagged_row_list=[_row_to_response(r, db) for r in flagged_rows],
    )


@router.delete("/batches/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_batch(
    batch_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    batch = db.query(TimesheetUploadBatch).filter(TimesheetUploadBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if batch.status not in (BatchStatus.PENDING_VALIDATION, BatchStatus.VALIDATED):
        raise HTTPException(status_code=400, detail="Only PENDING_VALIDATION or VALIDATED batches can be deleted")

    db.query(TimesheetBatchRow).filter(TimesheetBatchRow.batch_id == batch_id).delete()
    db.delete(batch)
    db.commit()
    return None


@router.post("/batches/{batch_id}/commit", response_model=TimesheetBatchResponse)
def commit_batch(
    batch_id: UUID,
    current_user: User = Depends(require_admin_or_am),
    db: Session = Depends(get_db),
):
    batch = db.query(TimesheetUploadBatch).filter(TimesheetUploadBatch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    if batch.status != BatchStatus.VALIDATED:
        raise HTTPException(status_code=400, detail="Only VALIDATED batches can be committed")

    valid_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.VALID,
    ).all()

    if not valid_rows:
        raise HTTPException(status_code=400, detail="No valid rows to commit")

    # If this batch supersedes another, mark old batch's committed rows as superseded
    if batch.supersedes_batch_id:
        old_committed_rows = db.query(TimesheetBatchRow).filter(
            TimesheetBatchRow.batch_id == batch.supersedes_batch_id,
            TimesheetBatchRow.status == RowStatus.COMMITTED,
        ).all()
        for old_row in old_committed_rows:
            old_row.status = RowStatus.SUPERSEDED
            if old_row.committed_timesheet_id:
                ts = db.query(TimesheetEntry).filter(TimesheetEntry.id == old_row.committed_timesheet_id).first()
                if ts:
                    ts.status = TimesheetStatus.REJECTED
                    ts.rejected_reason = "Superseded by batch upload"

        old_batch = db.query(TimesheetUploadBatch).filter(
            TimesheetUploadBatch.id == batch.supersedes_batch_id
        ).first()
        if old_batch:
            old_batch.status = BatchStatus.SUPERSEDED

        write_audit(
            db, "TimesheetBatch", batch.supersedes_batch_id, "Supersede",
            current_user.id, "status", "COMMITTED", "SUPERSEDED"
        )

    for row in valid_rows:
        if row.resolved_assignment_id:
            timesheet = TimesheetEntry(
                assignment_id=row.resolved_assignment_id,
                work_date=row.week_ending,
                hours=row.hours,
                note=row.task_description,
                status=TimesheetStatus.SUBMITTED,
            )
            db.add(timesheet)
            db.flush()
            row.committed_timesheet_id = timesheet.id
        row.status = RowStatus.COMMITTED

    batch.status = BatchStatus.COMMITTED
    write_audit(db, "TimesheetBatch", batch.id, "Commit", current_user.id, "status", "VALIDATED", "COMMITTED")
    db.commit()
    db.refresh(batch)

    # Auto-recompute consumption for the date range covered by this batch
    from app.services.consumption import recompute_all
    committed_rows = db.query(TimesheetBatchRow).filter(
        TimesheetBatchRow.batch_id == batch_id,
        TimesheetBatchRow.status == RowStatus.COMMITTED,
    ).all()
    if committed_rows:
        dates = [r.week_ending for r in committed_rows]
        recompute_all(db, min(dates), max(dates))

    return batch


def _row_to_response(row: TimesheetBatchRow, db: Session = None) -> TimesheetBatchRowResponse:
    resp = TimesheetBatchRowResponse.model_validate(row)
    if row.resolved_employee:
        resp.emp_name = row.resolved_employee.name
    elif db and row.emp_code:
        emp = db.query(Employee).filter(Employee.emp_code == row.emp_code).first()
        if emp:
            resp.emp_name = emp.name
    return resp


def _find_project_by_name(db: Session, project_code: str) -> Optional[Project]:
    """Find project by name with flexible matching: exact, case-insensitive, then stripped spaces."""
    project = db.query(Project).filter(Project.name == project_code).first()
    if project:
        return project
    project = db.query(Project).filter(sa_func.lower(Project.name) == project_code.lower()).first()
    if project:
        return project
    normalized = project_code.replace(" ", "")
    all_projects = db.query(Project).all()
    for p in all_projects:
        if p.name.replace(" ", "").lower() == normalized.lower():
            return p
    return None


def _validate_row(db: Session, emp_code: str, week_ending, project_code: str, hours: Decimal, batch_id) -> Optional[str]:
    if hours <= 0:
        return "Hours must be positive"
    if hours > 200:
        return f"Hours ({hours}) exceeds 200 in a month"

    employee = db.query(Employee).filter(Employee.emp_code == emp_code).first()
    if not employee:
        return f"Employee code '{emp_code}' not found"

    project = _find_project_by_name(db, project_code)
    if not project:
        return f"Project '{project_code}' not found"

    assignment = _find_assignment(db, employee.id, project.id, week_ending)
    if not assignment:
        return f"No active assignment for employee '{emp_code}' on project '{project_code}' covering {week_ending}"

    # Get superseded batch IDs if this batch supersedes another
    batch = db.query(TimesheetUploadBatch).filter(TimesheetUploadBatch.id == batch_id).first()
    superseded_timesheet_ids = []
    if batch and batch.supersedes_batch_id:
        superseded_rows = db.query(TimesheetBatchRow).filter(
            TimesheetBatchRow.batch_id == batch.supersedes_batch_id,
            TimesheetBatchRow.committed_timesheet_id.isnot(None),
        ).all()
        superseded_timesheet_ids = [row.committed_timesheet_id for row in superseded_rows]

    # Check for duplicate timesheets, excluding those from the superseded batch
    existing_query = db.query(TimesheetEntry).filter(
        TimesheetEntry.assignment_id == assignment.id,
        TimesheetEntry.work_date == week_ending,
        TimesheetEntry.status != TimesheetStatus.REJECTED,
    )
    if superseded_timesheet_ids:
        existing_query = existing_query.filter(~TimesheetEntry.id.in_(superseded_timesheet_ids))

    existing = existing_query.first()
    if existing:
        return f"Duplicate: timesheet already exists for {emp_code} on {week_ending}"

    return None


def _find_assignment(db: Session, employee_id, project_id, work_date) -> Optional[Assignment]:
    return db.query(Assignment).filter(
        Assignment.employee_id == employee_id,
        Assignment.project_id == project_id,
        Assignment.status == AssignmentStatus.ACTIVE,
        Assignment.valid_from <= work_date,
        (Assignment.valid_to.is_(None)) | (Assignment.valid_to >= work_date),
    ).first()
