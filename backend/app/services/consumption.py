from datetime import date, timedelta
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import func, and_
from sqlalchemy.orm import Session

from app.models.assignment import Assignment, AssignmentStatus
from app.models.client import Client
from app.models.consumption_summary import ConsumptionSummary, ConsumptionType
from app.models.milestone import Milestone
from app.models.project import Project, ProjectType
from app.models.sow import SOW, SOWStatus
from app.models.sow_line import SOWLine, RateUnit
from app.models.timesheet_entry import TimesheetEntry, TimesheetStatus


def compute_tm_consumption(
    db: Session,
    period_start: date,
    period_end: date,
    project_id: Optional[UUID] = None,
) -> int:
    """Aggregate T&M consumption: sum(hours * rate) per SOW line for the period."""
    query = (
        db.query(
            SOWLine.id.label("sow_line_id"),
            SOWLine.sow_id,
            SOWLine.rate,
            SOWLine.rate_unit,
            Project.id.label("project_id"),
            Project.client_id,
            SOW.currency,
            func.sum(TimesheetEntry.hours).label("total_hours"),
        )
        .join(Assignment, Assignment.sow_line_id == SOWLine.id)
        .join(TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id)
        .join(SOW, SOW.id == SOWLine.sow_id)
        .join(Project, Project.id == SOW.project_id)
        .filter(
            TimesheetEntry.work_date >= period_start,
            TimesheetEntry.work_date <= period_end,
            TimesheetEntry.status != TimesheetStatus.REJECTED,
            SOW.status == SOWStatus.ACTIVE,
            Project.type == ProjectType.TM,
            Assignment.status == AssignmentStatus.ACTIVE,
        )
    )
    if project_id:
        query = query.filter(Project.id == project_id)

    query = query.group_by(
        SOWLine.id, SOWLine.sow_id, SOWLine.rate, SOWLine.rate_unit,
        Project.id, Project.client_id, SOW.currency,
    )

    count = 0
    for row in query.all():
        hours = Decimal(str(row.total_hours))
        rate = Decimal(str(row.rate))
        if row.rate_unit == RateUnit.DAY:
            amount = (hours / Decimal("8")) * rate
        elif row.rate_unit == RateUnit.MONTH:
            amount = (hours / Decimal("160")) * rate
        else:
            amount = hours * rate
        existing = db.query(ConsumptionSummary).filter(
            ConsumptionSummary.sow_line_id == row.sow_line_id,
            ConsumptionSummary.period_start == period_start,
            ConsumptionSummary.period_end == period_end,
        ).first()

        if existing:
            existing.total_hours = row.total_hours
            existing.rate = row.rate
            existing.amount = amount
        else:
            db.add(ConsumptionSummary(
                client_id=row.client_id,
                project_id=row.project_id,
                sow_id=row.sow_id,
                sow_line_id=row.sow_line_id,
                consumption_type=ConsumptionType.TM,
                period_start=period_start,
                period_end=period_end,
                total_hours=row.total_hours,
                rate=row.rate,
                amount=amount,
                currency=row.currency,
            ))
        count += 1

    db.commit()
    return count


def compute_fixed_consumption(
    db: Session,
    period_start: date,
    period_end: date,
    project_id: Optional[UUID] = None,
) -> int:
    """Aggregate Fixed-price consumption: sum(milestone.amount * milestone.percent_complete/100)."""
    query = (
        db.query(Milestone)
        .join(Project, Project.id == Milestone.project_id)
        .join(SOW, SOW.id == Milestone.sow_id)
        .filter(
            SOW.status == SOWStatus.ACTIVE,
            Project.type == ProjectType.PERIOD,
        )
    )
    if project_id:
        query = query.filter(Milestone.project_id == project_id)

    count = 0
    for ms in query.all():
        amount = Decimal(str(ms.amount)) * Decimal(str(ms.percent_complete)) / Decimal("100")

        existing = db.query(ConsumptionSummary).filter(
            ConsumptionSummary.milestone_id == ms.id,
            ConsumptionSummary.period_start == period_start,
            ConsumptionSummary.period_end == period_end,
        ).first()

        sow = db.query(SOW).filter(SOW.id == ms.sow_id).first()
        project = db.query(Project).filter(Project.id == ms.project_id).first()

        if existing:
            existing.amount = amount
        else:
            db.add(ConsumptionSummary(
                client_id=project.client_id,
                project_id=ms.project_id,
                sow_id=ms.sow_id,
                milestone_id=ms.id,
                consumption_type=ConsumptionType.FIXED,
                period_start=period_start,
                period_end=period_end,
                amount=amount,
                currency=sow.currency if sow else "USD",
            ))
        count += 1

    db.commit()
    return count


def compute_fixed_retainer(
    db: Session,
    period_start: date,
    period_end: date,
    project_id: Optional[UUID] = None,
) -> int:
    """Aggregate Fixed/retainer consumption: sum(hours * rate) per SOW line for PERIOD projects."""
    query = (
        db.query(
            SOWLine.id.label("sow_line_id"),
            SOWLine.sow_id,
            SOWLine.rate,
            SOWLine.rate_unit,
            Project.id.label("project_id"),
            Project.client_id,
            SOW.currency,
            func.sum(TimesheetEntry.hours).label("total_hours"),
        )
        .join(Assignment, Assignment.sow_line_id == SOWLine.id)
        .join(TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id)
        .join(SOW, SOW.id == SOWLine.sow_id)
        .join(Project, Project.id == SOW.project_id)
        .filter(
            TimesheetEntry.work_date >= period_start,
            TimesheetEntry.work_date <= period_end,
            TimesheetEntry.status != TimesheetStatus.REJECTED,
            SOW.status == SOWStatus.ACTIVE,
            Project.type == ProjectType.PERIOD,
            Assignment.status == AssignmentStatus.ACTIVE,
        )
    )
    if project_id:
        query = query.filter(Project.id == project_id)

    query = query.group_by(
        SOWLine.id, SOWLine.sow_id, SOWLine.rate, SOWLine.rate_unit,
        Project.id, Project.client_id, SOW.currency,
    )

    count = 0
    for row in query.all():
        hours = Decimal(str(row.total_hours))
        rate = Decimal(str(row.rate))
        if row.rate_unit == RateUnit.DAY:
            amount = (hours / Decimal("8")) * rate
        elif row.rate_unit == RateUnit.MONTH:
            amount = (hours / Decimal("160")) * rate
        else:
            amount = hours * rate

        existing = db.query(ConsumptionSummary).filter(
            ConsumptionSummary.sow_line_id == row.sow_line_id,
            ConsumptionSummary.period_start == period_start,
            ConsumptionSummary.period_end == period_end,
            ConsumptionSummary.consumption_type == ConsumptionType.FIXED,
        ).first()

        if existing:
            existing.total_hours = row.total_hours
            existing.rate = row.rate
            existing.amount = amount
        else:
            db.add(ConsumptionSummary(
                client_id=row.client_id,
                project_id=row.project_id,
                sow_id=row.sow_id,
                sow_line_id=row.sow_line_id,
                consumption_type=ConsumptionType.FIXED,
                period_start=period_start,
                period_end=period_end,
                total_hours=row.total_hours,
                rate=row.rate,
                amount=amount,
                currency=row.currency,
            ))
        count += 1

    db.commit()
    return count


def recompute_all(db: Session, period_start: date, period_end: date) -> dict:
    """Run both T&M and Fixed aggregation, month by month."""
    from calendar import monthrange

    tm_count = 0
    fixed_count = 0

    current = period_start.replace(day=1)
    while current <= period_end:
        month_end = current.replace(day=monthrange(current.year, current.month)[1])
        tm_count += compute_tm_consumption(db, current, month_end)
        fixed_count += compute_fixed_consumption(db, current, month_end)
        fixed_count += compute_fixed_retainer(db, current, month_end)
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)

    return {"tm_records": tm_count, "fixed_records": fixed_count}
