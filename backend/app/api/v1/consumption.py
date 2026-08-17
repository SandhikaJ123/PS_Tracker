from datetime import date, timedelta
from decimal import Decimal
from typing import List, Optional, Set
from uuid import UUID

from dateutil.relativedelta import relativedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin
from app.core.scoping import get_client_scope
from app.models.client import Client
from app.models.consumption_summary import ConsumptionSummary
from app.models.milestone import Milestone, MilestoneStatus
from app.models.project import Project, ProjectStatus, ProjectType
from app.models.sow import SOW, SOWStatus
from app.models.sow_line import SOWLine
from app.models.employee import Employee
from app.models.assignment import Assignment, AssignmentStatus
from app.models.timesheet_entry import TimesheetEntry, TimesheetStatus
from app.models.user import User
from app.schemas.consumption import (
    ConsumptionSummaryResponse, ConsumptionByProject, ConsumptionByClient,
    DashboardSummary, SOWAlert, EmployeeUtilization, UtilizationResponse,
    ProjectStatusChange,
)
from app.schemas.milestone import MilestoneCreate, MilestoneUpdate, MilestoneResponse
from app.services.audit import audit_create, audit_update, write_audit
from app.services.consumption import recompute_all

router = APIRouter(prefix="/consumption", tags=["consumption"])


@router.get("", response_model=List[ConsumptionSummaryResponse])
def list_consumption(
    client_id: Optional[UUID] = Query(None),
    project_id: Optional[UUID] = Query(None),
    period_start: Optional[date] = Query(None),
    period_end: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(ConsumptionSummary)
    if client_scope is not None:
        query = query.filter(ConsumptionSummary.client_id.in_(client_scope))
    if client_id:
        query = query.filter(ConsumptionSummary.client_id == client_id)
    if project_id:
        query = query.filter(ConsumptionSummary.project_id == project_id)
    if period_start:
        query = query.filter(ConsumptionSummary.period_start >= period_start)
    if period_end:
        query = query.filter(ConsumptionSummary.period_end <= period_end)
    return query.order_by(ConsumptionSummary.period_start.desc()).limit(500).all()


def _sync_project_statuses(db: Session, user_id):
    """Auto-close expired SOWs and ensure project statuses match their SOWs.
    Returns list of dicts describing status changes that happened."""
    today = date.today()
    changed = False
    status_changes = []

    # Auto-close expired SOWs
    expired_sows = db.query(SOW).filter(
        SOW.status == SOWStatus.ACTIVE,
        SOW.effective_to < today,
    ).all()

    affected_project_ids = set()
    for sow in expired_sows:
        sow.status = SOWStatus.CLOSED
        write_audit(db, "SOW", sow.id, "AutoExpire", user_id, "status", "ACTIVE", "CLOSED")
        affected_project_ids.add(sow.project_id)
        changed = True

    if affected_project_ids:
        db.flush()

    # Auto-close projects where all SOWs are closed (sweep all non-closed projects)
    non_closed_projects = db.query(Project).filter(
        Project.status != ProjectStatus.CLOSED
    ).all()
    for project in non_closed_projects:
        sow_count = db.query(SOW).filter(SOW.project_id == project.id).count()
        if sow_count == 0:
            continue
        remaining = db.query(SOW).filter(
            SOW.project_id == project.id,
            SOW.status.in_([SOWStatus.DRAFT, SOWStatus.ACTIVE]),
        ).count()
        if remaining == 0:
            old_status = project.status.value
            project.status = ProjectStatus.CLOSED
            write_audit(db, "Project", project.id, "AutoClose", user_id, "status", old_status, "CLOSED")
            status_changes.append({"project_name": project.name, "from_status": old_status, "to_status": "CLOSED", "action": "AutoClose"})
            changed = True

    # Auto-activate projects that have active SOWs but are still DRAFT
    draft_projects_with_active_sow = (
        db.query(Project)
        .filter(Project.status == ProjectStatus.DRAFT)
        .join(SOW, SOW.project_id == Project.id)
        .filter(SOW.status == SOWStatus.ACTIVE)
        .all()
    )
    for project in draft_projects_with_active_sow:
        old_status = project.status.value
        project.status = ProjectStatus.ACTIVE
        write_audit(db, "Project", project.id, "AutoActivate", user_id, "status", "DRAFT", "ACTIVE")
        status_changes.append({"project_name": project.name, "from_status": old_status, "to_status": "ACTIVE", "action": "AutoActivate"})
        changed = True

    if changed:
        db.commit()

    return status_changes


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    status_changes = _sync_project_statuses(db, current_user.id)

    client_query = db.query(Client)
    if client_scope is not None:
        client_query = client_query.filter(Client.id.in_(client_scope))
    clients = client_query.all()

    sow_query = db.query(SOW).join(Project).filter(SOW.status == SOWStatus.ACTIVE)
    if client_scope is not None:
        sow_query = sow_query.filter(Project.client_id.in_(client_scope))
    active_sow_count = sow_query.count()

    today = date.today()
    current_month_start = today.replace(day=1)
    prev_month_start = current_month_start - relativedelta(months=1)
    prev_month_end = current_month_start - timedelta(days=1)

    client_results = []
    grand_total_consumed = Decimal("0")
    grand_total_budget = Decimal("0")
    grand_tm_consumed = Decimal("0")
    grand_fixed_consumed = Decimal("0")
    grand_fixed_budget = Decimal("0")

    from collections import defaultdict
    tm_currency_consumed = defaultdict(Decimal)
    fixed_currency_consumed = defaultdict(Decimal)
    fixed_currency_budget = defaultdict(Decimal)

    for client in clients:
        projects = db.query(Project).filter(
            Project.client_id == client.id,
            Project.status == ProjectStatus.ACTIVE,
        ).all()
        project_results = []

        client_consumed = Decimal("0")
        client_budget = Decimal("0")

        for project in projects:
            consumed_row = db.query(func.sum(ConsumptionSummary.amount)).filter(
                ConsumptionSummary.project_id == project.id
            ).scalar() or Decimal("0")

            budget_row = db.query(func.sum(SOW.total_budget_amount)).filter(
                SOW.project_id == project.id,
                SOW.status == SOWStatus.ACTIVE,
            ).scalar()

            project_currency = db.query(SOW.currency).filter(
                SOW.project_id == project.id,
                SOW.status == SOWStatus.ACTIVE,
            ).first()
            project_currency = project_currency[0] if project_currency else "USD"

            pct = None
            if budget_row and budget_row > 0:
                pct = (consumed_row / budget_row * 100).quantize(Decimal("0.01"))

            # --- New metrics computation ---
            # Monthly burn rate (current month)
            current_month_consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
                ConsumptionSummary.project_id == project.id,
                ConsumptionSummary.period_start >= current_month_start,
            ).scalar() or Decimal("0")

            # Previous month burn rate
            prev_month_consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
                ConsumptionSummary.project_id == project.id,
                ConsumptionSummary.period_start >= prev_month_start,
                ConsumptionSummary.period_start <= prev_month_end,
            ).scalar() or Decimal("0")

            # Burn rate trend
            burn_rate_trend = None
            if current_month_consumed > 0 or prev_month_consumed > 0:
                if current_month_consumed > prev_month_consumed:
                    burn_rate_trend = "UP"
                elif current_month_consumed < prev_month_consumed:
                    burn_rate_trend = "DOWN"
                else:
                    burn_rate_trend = "FLAT"

            # Projected overrun date and run rate status
            projected_overrun_date = None
            run_rate_status = None

            # Get the latest active SOW effective_to for this project
            latest_sow = db.query(SOW).filter(
                SOW.project_id == project.id,
                SOW.status == SOWStatus.ACTIVE,
            ).order_by(SOW.effective_to.desc()).first()

            if budget_row and budget_row > 0:
                remaining_budget = budget_row - consumed_row

                # Projected overrun date based on current monthly burn rate (fall back to prev month)
                effective_burn = current_month_consumed if current_month_consumed > 0 else (prev_month_consumed or Decimal("0"))
                if effective_burn > 0 and remaining_budget > 0:
                    months_remaining = remaining_budget / effective_burn
                    projected_overrun_date = today + relativedelta(months=int(months_remaining),
                                                                   days=int((months_remaining % 1) * 30))

                # Run rate status: compare actual burn vs ideal pace
                if latest_sow and latest_sow.effective_to and latest_sow.effective_to > today:
                    remaining_days = (latest_sow.effective_to - today).days
                    remaining_months_in_sow = Decimal(str(remaining_days)) / Decimal("30")

                    if remaining_months_in_sow > 0 and remaining_budget > 0:
                        ideal_monthly_pace = remaining_budget / remaining_months_in_sow

                        if current_month_consumed > ideal_monthly_pace * Decimal("1.2"):
                            run_rate_status = "WILL_EXHAUST_EARLY"
                        elif current_month_consumed < ideal_monthly_pace * Decimal("0.6"):
                            run_rate_status = "UNDER_UTILIZING"
                        else:
                            run_rate_status = "ON_TRACK"
                    elif remaining_budget <= 0:
                        run_rate_status = "WILL_EXHAUST_EARLY"
                    else:
                        run_rate_status = "ON_TRACK"
                elif latest_sow and latest_sow.effective_to and latest_sow.effective_to <= today:
                    # SOW already expired
                    if remaining_budget > 0:
                        run_rate_status = "UNDER_UTILIZING"
                    else:
                        run_rate_status = "ON_TRACK"

            # Budget utilization percentage (always present when budget exists)
            budget_utilization_pct = None
            if budget_row and budget_row > 0:
                budget_utilization_pct = (consumed_row / budget_row * 100).quantize(Decimal("0.01"))

            project_results.append(ConsumptionByProject(
                project_id=project.id,
                project_name=project.name,
                project_type=project.type.value,
                total_budget=budget_row,
                total_consumed=consumed_row,
                percent_consumed=pct,
                currency=project_currency,
                monthly_burn_rate=current_month_consumed if current_month_consumed > 0 else None,
                prev_month_burn_rate=prev_month_consumed if prev_month_consumed > 0 else None,
                burn_rate_trend=burn_rate_trend,
                projected_overrun_date=projected_overrun_date,
                run_rate_status=run_rate_status,
                budget_utilization_pct=budget_utilization_pct,
                sow_end_date=latest_sow.effective_to if latest_sow else None,
            ))

            client_consumed += consumed_row
            if budget_row:
                client_budget += budget_row

            # Track T&M vs Fixed separately (with currency breakdown)
            if project.type == ProjectType.TM:
                grand_tm_consumed += consumed_row
                tm_currency_consumed[project_currency] += consumed_row
            else:  # PERIOD (Fixed)
                grand_fixed_consumed += consumed_row
                fixed_currency_consumed[project_currency] += consumed_row
                if budget_row:
                    grand_fixed_budget += budget_row
                    fixed_currency_budget[project_currency] += budget_row

        if not project_results:
            continue

        client_currency = project_results[0].currency if project_results else "USD"
        client_results.append(ConsumptionByClient(
            client_id=client.id,
            client_name=client.name,
            projects=project_results,
            total_budget=client_budget if client_budget > 0 else None,
            total_consumed=client_consumed,
            currency=client_currency,
        ))

        grand_total_consumed += client_consumed
        grand_total_budget += client_budget

    # Month-over-month totals for trend
    grand_current_month = db.query(func.sum(ConsumptionSummary.amount)).filter(
        ConsumptionSummary.period_start >= current_month_start,
    )
    grand_prev_month = db.query(func.sum(ConsumptionSummary.amount)).filter(
        ConsumptionSummary.period_start >= prev_month_start,
        ConsumptionSummary.period_end <= prev_month_end,
    )
    if client_scope is not None:
        grand_current_month = grand_current_month.filter(ConsumptionSummary.client_id.in_(client_scope))
        grand_prev_month = grand_prev_month.filter(ConsumptionSummary.client_id.in_(client_scope))
    grand_current_month_total = grand_current_month.scalar() or Decimal("0")

    # Current month consumption by currency
    current_month_by_currency = defaultdict(Decimal)
    for cr in client_results:
        for project in cr.projects:
            # Get current month consumption for this project
            project_current = db.query(func.sum(ConsumptionSummary.amount)).filter(
                ConsumptionSummary.project_id == project.project_id,
                ConsumptionSummary.period_start >= current_month_start,
            ).scalar() or Decimal("0")
            current_month_by_currency[project.currency] += project_current
    grand_prev_month_total = grand_prev_month.scalar() or Decimal("0")

    # Build per-currency totals
    from collections import defaultdict
    currency_consumed = defaultdict(Decimal)
    currency_budget = defaultdict(Decimal)
    for cr in client_results:
        currency_consumed[cr.currency] += cr.total_consumed
        if cr.total_budget:
            currency_budget[cr.currency] += cr.total_budget

    from app.schemas.consumption import CurrencyTotal
    currency_totals = [
        CurrencyTotal(
            currency=cur,
            total_consumed=currency_consumed[cur],
            total_budget=currency_budget[cur] if currency_budget[cur] > 0 else None,
        )
        for cur in sorted(currency_consumed.keys())
    ]

    tm_currency_list = [
        CurrencyTotal(
            currency=cur,
            total_consumed=tm_currency_consumed[cur],
            total_budget=None,
        )
        for cur in sorted(tm_currency_consumed.keys())
    ]

    fixed_currency_list = [
        CurrencyTotal(
            currency=cur,
            total_consumed=fixed_currency_consumed[cur],
            total_budget=fixed_currency_budget[cur] if fixed_currency_budget[cur] > 0 else None,
        )
        for cur in sorted(fixed_currency_consumed.keys())
    ]

    current_month_currency_list = [
        CurrencyTotal(
            currency=cur,
            total_consumed=current_month_by_currency[cur],
            total_budget=None,
        )
        for cur in sorted(current_month_by_currency.keys())
    ]

    return DashboardSummary(
        total_clients=len(clients),
        total_active_sows=active_sow_count,
        total_consumed=grand_total_consumed,
        total_budget=grand_total_budget if grand_total_budget > 0 else None,
        tm_consumed=grand_tm_consumed,
        fixed_consumed=grand_fixed_consumed,
        fixed_budget=grand_fixed_budget if grand_fixed_budget > 0 else None,
        current_month_consumed=grand_current_month_total,
        prev_month_consumed=grand_prev_month_total,
        currency_totals=currency_totals,
        tm_currency_totals=tm_currency_list,
        fixed_currency_totals=fixed_currency_list,
        current_month_currency_totals=current_month_currency_list,
        clients=client_results,
        status_changes=[ProjectStatusChange(**sc) for sc in status_changes],
    )


@router.get("/alerts", response_model=List[SOWAlert])
def get_alerts(
    threshold_pct: int = Query(None, ge=1, le=100),
    days_warning: int = Query(None, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    threshold = threshold_pct if threshold_pct is not None else settings.ALERT_BUDGET_THRESHOLD_PCT
    expiry_days = days_warning if days_warning is not None else settings.ALERT_EXPIRY_DAYS_WARNING

    sow_query = db.query(SOW).join(Project).filter(SOW.status == SOWStatus.ACTIVE)
    if client_scope is not None:
        sow_query = sow_query.filter(Project.client_id.in_(client_scope))

    alerts = []
    today = date.today()

    for sow in sow_query.all():
        project = db.query(Project).filter(Project.id == sow.project_id).first()
        client = db.query(Client).filter(Client.id == project.client_id).first()

        if sow.total_budget_amount and sow.total_budget_amount > 0:
            consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
                ConsumptionSummary.sow_id == sow.id
            ).scalar() or Decimal("0")

            pct = (consumed / sow.total_budget_amount * 100)
            if pct >= threshold:
                alerts.append(SOWAlert(
                    sow_id=sow.id,
                    sow_number=sow.sow_number,
                    project_name=project.name,
                    client_name=client.name,
                    alert_type="BUDGET_THRESHOLD",
                    message=f"SOW #{sow.sow_number} is at {pct:.0f}% of budget",
                    percent_consumed=pct.quantize(Decimal("0.01")),
                    sow_end_date=sow.effective_to,
                ))

        lines = db.query(SOWLine).filter(SOWLine.sow_id == sow.id, SOWLine.is_active.is_(True)).all()
        for line in lines:
            cap = line.cap_amount or (line.cap_hours * line.rate if line.cap_hours else None)
            if cap and cap > 0:
                line_consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
                    ConsumptionSummary.sow_line_id == line.id
                ).scalar() or Decimal("0")

                line_pct = (line_consumed / cap * 100)
                if line_pct >= threshold:
                    alerts.append(SOWAlert(
                        sow_id=sow.id,
                        sow_number=sow.sow_number,
                        project_name=project.name,
                        client_name=client.name,
                        alert_type="LINE_BUDGET_THRESHOLD",
                        message=f"Line '{line.role_name}' ({line.delivery_type}) on SOW #{sow.sow_number} is at {line_pct:.0f}% of cap",
                        percent_consumed=line_pct.quantize(Decimal("0.01")),
                        sow_end_date=sow.effective_to,
                    ))

        if sow.effective_to:
            days_remaining = (sow.effective_to - today).days
            if 0 < days_remaining <= expiry_days:
                alerts.append(SOWAlert(
                    sow_id=sow.id,
                    sow_number=sow.sow_number,
                    project_name=project.name,
                    client_name=client.name,
                    alert_type="EXPIRY_WARNING",
                    message=f"SOW #{sow.sow_number} expires in {days_remaining} days",
                    days_remaining=days_remaining,
                    sow_end_date=sow.effective_to,
                ))

    alerts.sort(key=lambda a: (
        0 if a.alert_type == "LINE_BUDGET_THRESHOLD" else 1 if a.alert_type == "BUDGET_THRESHOLD" else 2,
        -(a.percent_consumed or Decimal("0")),
        a.days_remaining or 999,
    ))
    return alerts


@router.post("/recompute", status_code=status.HTTP_200_OK)
def trigger_recompute(
    period_start: date = Query(...),
    period_end: date = Query(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    result = recompute_all(db, period_start, period_end)
    return {"status": "ok", **result}


@router.get("/utilization", response_model=UtilizationResponse)
def get_utilization(
    period_start: date = Query(...),
    period_end: date = Query(...),
    all_time: bool = Query(False),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = (
        db.query(
            Employee.id,
            Employee.name,
            Employee.emp_code,
            Project.name.label("project_name"),
            Client.name.label("client_name"),
            func.sum(TimesheetEntry.hours).label("total_hours"),
        )
        .join(Assignment, Assignment.employee_id == Employee.id)
        .join(TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id)
        .join(SOWLine, SOWLine.id == Assignment.sow_line_id)
        .join(SOW, SOW.id == SOWLine.sow_id)
        .join(Project, Project.id == SOW.project_id)
        .join(Client, Client.id == Project.client_id)
        .filter(
            TimesheetEntry.status != TimesheetStatus.REJECTED,
        )
    )

    if client_scope is not None:
        query = query.filter(Project.client_id.in_(client_scope))

    if not all_time:
        query = query.filter(
            TimesheetEntry.work_date >= period_start,
            TimesheetEntry.work_date <= period_end,
        )
    else:
        query = query.filter(
            TimesheetEntry.work_date <= period_end,
        )

    results = query.group_by(Employee.id, Employee.name, Employee.emp_code, Project.name, Client.name).all()

    employees = []
    for emp_id, emp_name, emp_code, project_name, client_name, total_hours in results:
        if all_time:
            first_entry_date = db.query(func.min(TimesheetEntry.work_date)).join(
                Assignment, Assignment.id == TimesheetEntry.assignment_id
            ).filter(
                Assignment.employee_id == emp_id,
                TimesheetEntry.status != TimesheetStatus.REJECTED,
            ).scalar()
            eff_start = first_entry_date.replace(day=1) if first_entry_date else period_start
            eff_end = min(period_end, date.today())
        else:
            eff_start = period_start
            eff_end = period_end

        # Calculate working days in effective period (Mon-Fri)
        total_days = (eff_end - eff_start).days + 1
        working_days = 0
        for i in range(total_days):
            d = eff_start + timedelta(days=i)
            if d.weekday() < 5:
                working_days += 1

        alloc = db.query(func.max(Assignment.allocation_pct)).filter(
            Assignment.employee_id == emp_id,
            Assignment.status == AssignmentStatus.ACTIVE,
            Assignment.valid_from <= eff_end,
            (Assignment.valid_to.is_(None)) | (Assignment.valid_to >= eff_start),
        ).scalar() or Decimal("100")

        expected = Decimal(str(working_days)) * Decimal("8") * alloc / Decimal("100")
        util_pct = (total_hours / expected * 100).quantize(Decimal("0.01")) if expected > 0 else Decimal("0")

        employees.append(EmployeeUtilization(
            employee_id=emp_id,
            employee_name=emp_name,
            emp_code=emp_code,
            project_name=project_name,
            client_name=client_name,
            hours_logged=total_hours,
            expected_hours=expected.quantize(Decimal("0.01")),
            utilization_pct=util_pct,
        ))

    employees.sort(key=lambda e: e.utilization_pct, reverse=True)

    return UtilizationResponse(
        period_start=period_start,
        period_end=period_end,
        employees=employees,
    )


# --- Milestone endpoints ---

@router.get("/milestones", response_model=List[MilestoneResponse])
def list_milestones(
    project_id: Optional[UUID] = Query(None),
    sow_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    query = db.query(Milestone).join(Project, Project.id == Milestone.project_id)
    if client_scope is not None:
        query = query.filter(Project.client_id.in_(client_scope))
    if project_id:
        query = query.filter(Milestone.project_id == project_id)
    if sow_id:
        query = query.filter(Milestone.sow_id == sow_id)
    return query.order_by(Milestone.due_date).all()


@router.post("/milestones", response_model=MilestoneResponse, status_code=status.HTTP_201_CREATED)
def create_milestone(
    body: MilestoneCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == body.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    sow = db.query(SOW).filter(SOW.id == body.sow_id).first()
    if not sow:
        raise HTTPException(status_code=404, detail="SOW not found")

    milestone = Milestone(
        project_id=body.project_id,
        sow_id=body.sow_id,
        name=body.name,
        amount=body.amount,
        percent_complete=body.percent_complete,
        due_date=body.due_date,
        status=MilestoneStatus(body.status),
    )
    db.add(milestone)
    db.flush()
    audit_create(db, "Milestone", milestone.id, current_user.id)
    db.commit()
    db.refresh(milestone)
    return milestone


@router.put("/milestones/{milestone_id}", response_model=MilestoneResponse)
def update_milestone(
    milestone_id: UUID,
    body: MilestoneUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    milestone = db.query(Milestone).filter(Milestone.id == milestone_id).first()
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        old_value = getattr(milestone, field)
        if field == "status" and value:
            value = MilestoneStatus(value)
        if str(old_value) != str(value):
            audit_update(db, "Milestone", milestone.id, current_user.id, field, old_value, value)
            setattr(milestone, field, value)

    db.commit()
    db.refresh(milestone)
    return milestone
