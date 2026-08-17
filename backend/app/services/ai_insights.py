import json
from decimal import Decimal
from datetime import date
from typing import List, Dict, Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.assignment import Assignment, AssignmentStatus
from app.models.client import Client
from app.models.consumption_summary import ConsumptionSummary
from app.models.employee import Employee
from app.models.project import Project, ProjectStatus, ProjectType
from app.models.sow import SOW, SOWStatus
from app.models.sow_line import SOWLine
from app.models.timesheet_entry import TimesheetEntry, TimesheetStatus


def detect_anomalies(db: Session, project_id: Optional[UUID] = None, client_scope=None) -> List[Dict]:
    """Detect anomalies in recent timesheet data using rule-based heuristics."""
    from dateutil.relativedelta import relativedelta

    # Build set of project IDs in scope
    scoped_project_ids = None
    if client_scope is not None:
        scoped_projects = db.query(Project).filter(Project.client_id.in_(list(client_scope))).all()
        scoped_project_ids = {p.id for p in scoped_projects}

    anomalies = []
    today = date.today()
    current_month_start = today.replace(day=1)

    # 1. Hour spikes: employees logging >50% more than their 3-month average
    entries_query = db.query(
        TimesheetEntry.assignment_id,
        func.sum(TimesheetEntry.hours).label("month_hours"),
    ).filter(
        TimesheetEntry.work_date >= current_month_start,
        TimesheetEntry.status != TimesheetStatus.REJECTED,
    ).group_by(TimesheetEntry.assignment_id)

    for row in entries_query.all():
        assignment = db.query(Assignment).filter(Assignment.id == row.assignment_id).first()
        if not assignment or assignment.status != AssignmentStatus.ACTIVE:
            continue
        if project_id and assignment.project_id != project_id:
            continue
        if scoped_project_ids is not None and assignment.project_id not in scoped_project_ids:
            continue

        three_months_ago = current_month_start - relativedelta(months=3)
        prev_total = db.query(func.sum(TimesheetEntry.hours)).filter(
            TimesheetEntry.assignment_id == row.assignment_id,
            TimesheetEntry.work_date >= three_months_ago,
            TimesheetEntry.work_date < current_month_start,
            TimesheetEntry.status != TimesheetStatus.REJECTED,
        ).scalar()

        if prev_total and float(prev_total) > 0:
            avg_hours = float(prev_total) / 3.0
            current_hours = float(row.month_hours)

            # Check for hour spike (>150% of average)
            if current_hours > avg_hours * 1.5:
                spike_pct = int(((current_hours - avg_hours) / avg_hours) * 100)
                employee = db.query(Employee).filter(Employee.id == assignment.employee_id).first()
                project = db.query(Project).filter(Project.id == assignment.project_id).first()
                client = db.query(Client).filter(Client.id == project.client_id).first() if project else None
                client_name = client.name if client else "Unknown"
                anomalies.append({
                    "type": "HOUR_SPIKE",
                    "severity": "warning",
                    "message": f"{employee.name} logged {current_hours:.0f}h this month on {project.name} ({client_name}) — {spike_pct}% above their {avg_hours:.0f}h/month avg (last 3 months)",
                    "employee_name": employee.name if employee else "Unknown",
                    "project_name": project.name if project else "Unknown",
                })

            # Check for underutilization (<50% of average)
            elif current_hours < avg_hours * 0.5:
                drop_pct = int(((avg_hours - current_hours) / avg_hours) * 100)
                employee = db.query(Employee).filter(Employee.id == assignment.employee_id).first()
                project = db.query(Project).filter(Project.id == assignment.project_id).first()
                client = db.query(Client).filter(Client.id == project.client_id).first() if project else None
                client_name = client.name if client else "Unknown"
                anomalies.append({
                    "type": "UNDERUTILIZED",
                    "severity": "warning",
                    "message": f"{employee.name} logged only {current_hours:.0f}h this month on {project.name} ({client_name}) — {drop_pct}% below their {avg_hours:.0f}h/month avg (last 3 months)",
                    "employee_name": employee.name if employee else "Unknown",
                    "project_name": project.name if project else "Unknown",
                })

    # 2. Entries on closed/expired SOWs
    closed_sow_entries = db.query(TimesheetEntry).join(
        Assignment, TimesheetEntry.assignment_id == Assignment.id
    ).join(
        SOWLine, Assignment.sow_line_id == SOWLine.id
    ).join(
        SOW, SOWLine.sow_id == SOW.id
    ).filter(
        SOW.status == SOWStatus.CLOSED,
        TimesheetEntry.work_date >= current_month_start,
        TimesheetEntry.status != TimesheetStatus.REJECTED,
    ).all()

    seen_closed = set()
    for entry in closed_sow_entries:
        assignment = db.query(Assignment).filter(Assignment.id == entry.assignment_id).first()
        if project_id and assignment.project_id != project_id:
            continue
        if scoped_project_ids is not None and assignment.project_id not in scoped_project_ids:
            continue
        key = (entry.assignment_id, str(entry.work_date))
        if key in seen_closed:
            continue
        seen_closed.add(key)
        employee = db.query(Employee).filter(Employee.id == assignment.employee_id).first()
        project = db.query(Project).filter(Project.id == assignment.project_id).first()
        client = db.query(Client).filter(Client.id == project.client_id).first() if project else None
        client_name = client.name if client else "Unknown"
        anomalies.append({
            "type": "CLOSED_SOW_ENTRY",
            "severity": "critical",
            "message": f"{employee.name} has hours logged on {project.name} ({client_name}) against a closed SOW",
            "employee_name": employee.name if employee else "Unknown",
            "project_name": project.name if project else "Unknown",
        })

    # 3. Employees exceeding SOW line cap hours
    active_assignments = db.query(Assignment).filter(
        Assignment.status == AssignmentStatus.ACTIVE
    )
    if project_id:
        active_assignments = active_assignments.filter(Assignment.project_id == project_id)
    if scoped_project_ids is not None:
        active_assignments = active_assignments.filter(Assignment.project_id.in_(list(scoped_project_ids)))

    for assignment in active_assignments.all():
        if not assignment.sow_line_id:
            continue
        sow_line = db.query(SOWLine).filter(SOWLine.id == assignment.sow_line_id).first()
        if not sow_line or not sow_line.cap_hours:
            continue

        total_hours = db.query(func.sum(TimesheetEntry.hours)).filter(
            TimesheetEntry.assignment_id == assignment.id,
            TimesheetEntry.status != TimesheetStatus.REJECTED,
        ).scalar() or Decimal("0")

        cap = float(sow_line.cap_hours)
        logged = float(total_hours)
        if logged > cap * 0.9:
            employee = db.query(Employee).filter(Employee.id == assignment.employee_id).first()
            project = db.query(Project).filter(Project.id == assignment.project_id).first()
            client = db.query(Client).filter(Client.id == project.client_id).first() if project else None
            client_name = client.name if client else "Unknown"
            pct = (logged / cap) * 100
            severity = "critical" if logged >= cap else "warning"
            anomalies.append({
                "type": "CAP_BREACH",
                "severity": severity,
                "message": f"{employee.name} on {project.name} ({client_name}) — {logged:.0f}h of {cap:.0f}h cap ({pct:.0f}%)",
                "employee_name": employee.name if employee else "Unknown",
                "project_name": project.name if project else "Unknown",
            })

    return anomalies


def forecast_budget(db: Session, question: str, client_scope=None) -> str:
    """Use AI to answer natural language budget/forecast questions."""
    if not settings.OPENAI_API_KEY and not settings.ANTHROPIC_API_KEY:
        return "No AI API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env"

    from dateutil.relativedelta import relativedelta

    # Gather context data
    projects = db.query(Project).filter(Project.status == ProjectStatus.ACTIVE).all()
    if client_scope is not None:
        projects = [p for p in projects if p.client_id in client_scope]

    today = date.today()
    current_month_start = today.replace(day=1)

    # Project-level data
    project_lines = []
    for project in projects:
        client = db.query(Client).filter(Client.id == project.client_id).first()
        client_name = client.name if client else "Unknown"

        consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == project.id
        ).scalar() or Decimal("0")

        budget = db.query(func.sum(SOW.total_budget_amount)).filter(
            SOW.project_id == project.id,
            SOW.status == SOWStatus.ACTIVE,
        ).scalar()

        sow = db.query(SOW).filter(
            SOW.project_id == project.id,
            SOW.status == SOWStatus.ACTIVE,
        ).order_by(SOW.effective_to.desc()).first()

        sow_end = sow.effective_to if sow else None

        monthly_burn = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == project.id,
            ConsumptionSummary.period_start >= current_month_start - relativedelta(months=1),
        ).scalar() or Decimal("0")

        project_lines.append(
            f"- {project.name} (client: {client_name}): consumed={consumed}, budget={budget or 'N/A'}, "
            f"monthly_burn={monthly_burn}, sow_ends={sow_end}"
        )

    # Employee monthly hours breakdown
    from sqlalchemy import extract
    employee_lines = []
    emp_query = db.query(
        Employee.name.label("emp_name"),
        Employee.emp_code,
        Project.name.label("project_name"),
        extract('year', TimesheetEntry.work_date).label("yr"),
        extract('month', TimesheetEntry.work_date).label("mo"),
        func.sum(TimesheetEntry.hours).label("hours"),
    ).join(
        Assignment, Assignment.employee_id == Employee.id
    ).join(
        TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id
    ).join(
        Project, Assignment.project_id == Project.id
    ).join(
        Client, Project.client_id == Client.id
    ).filter(
        TimesheetEntry.status != TimesheetStatus.REJECTED,
    )
    if client_scope is not None:
        emp_query = emp_query.filter(Client.id.in_(list(client_scope)))
    emp_monthly = emp_query.group_by(
        Employee.name, Employee.emp_code, Project.name,
        extract('year', TimesheetEntry.work_date),
        extract('month', TimesheetEntry.work_date),
    ).order_by(Employee.name, extract('year', TimesheetEntry.work_date), extract('month', TimesheetEntry.work_date)).all()

    for row in emp_monthly:
        month_name = date(int(row.yr), int(row.mo), 1).strftime("%b %Y")
        employee_lines.append(
            f"- {row.emp_name} ({row.emp_code}) on {row.project_name}: {float(row.hours):.1f}h in {month_name}"
        )

    # SOW line caps per employee
    cap_lines = []
    if client_scope is not None:
        all_scoped_projects = db.query(Project).filter(Project.client_id.in_(list(client_scope))).all()
        scoped_project_ids = [p.id for p in all_scoped_projects]
        active_assignments = db.query(Assignment).filter(
            Assignment.status == AssignmentStatus.ACTIVE,
            Assignment.project_id.in_(scoped_project_ids),
        ).all()
    else:
        active_assignments = db.query(Assignment).filter(Assignment.status == AssignmentStatus.ACTIVE).all()
    for assignment in active_assignments:
        if not assignment.sow_line_id:
            continue
        sow_line = db.query(SOWLine).filter(SOWLine.id == assignment.sow_line_id).first()
        if not sow_line or not sow_line.cap_hours:
            continue
        employee = db.query(Employee).filter(Employee.id == assignment.employee_id).first()
        project = db.query(Project).filter(Project.id == assignment.project_id).first()
        total_hours = db.query(func.sum(TimesheetEntry.hours)).filter(
            TimesheetEntry.assignment_id == assignment.id,
            TimesheetEntry.status != TimesheetStatus.REJECTED,
        ).scalar() or Decimal("0")
        cap_lines.append(
            f"- {employee.name} on {project.name}: {float(total_hours):.0f}h used of {float(sow_line.cap_hours):.0f}h cap"
        )

    context_parts = [f"Today: {today}\n"]
    if project_lines:
        context_parts.append("PROJECT BUDGETS:\n" + "\n".join(project_lines))
    if employee_lines:
        context_parts.append("EMPLOYEE HOURS (monthly breakdown):\n" + "\n".join(employee_lines))
    if cap_lines:
        context_parts.append("SOW LINE CAPS:\n" + "\n".join(cap_lines))

    context = "\n\n".join(context_parts)

    system_prompt = (
        "You are a budget and resource forecast assistant for a professional services tracker. "
        "Answer the user's question concisely (2-4 sentences max) based on the data below. "
        "You can answer about: project budgets, employee hours, utilization, burn rates, "
        "SOW cap usage, projections, and comparisons. "
        "Always mention the client name alongside the project name exactly as provided in the data — do NOT invent or guess names. "
        "If a projection requires assumptions, state them briefly. Use currency symbols for money and 'h' for hours.\n\n"
        + context
    )

    if settings.OPENAI_API_KEY:
        return _ask_openai(system_prompt, question)
    else:
        return _ask_anthropic(system_prompt, question)


def suggest_matches(db: Session, emp_code: str, project_code: str) -> List[Dict]:
    """Suggest likely employee/project matches for unmatched timesheet rows."""
    suggestions = []

    # Find similar employee codes
    if emp_code:
        employees = db.query(Employee).all()
        for emp in employees:
            if emp.emp_code.lower().startswith(emp_code[:3].lower()) or emp_code.lower() in emp.name.lower():
                suggestions.append({
                    "type": "employee",
                    "match": emp.emp_code,
                    "name": emp.name,
                    "confidence": "high" if emp.emp_code.lower() == emp_code.lower() else "medium",
                })
        if not suggestions:
            # Fuzzy: check if code is close (off by 1 char)
            for emp in employees:
                if len(emp.emp_code) == len(emp_code) and sum(a != b for a, b in zip(emp.emp_code.lower(), emp_code.lower())) <= 1:
                    suggestions.append({
                        "type": "employee",
                        "match": emp.emp_code,
                        "name": emp.name,
                        "confidence": "low",
                    })

    # Find similar project codes
    if project_code:
        projects = db.query(Project).filter(Project.status == ProjectStatus.ACTIVE).all()
        for proj in projects:
            if proj.name.lower().startswith(project_code[:3].lower()) or project_code.lower() in proj.name.lower():
                suggestions.append({
                    "type": "project",
                    "match": proj.name,
                    "name": proj.name,
                    "confidence": "high" if proj.name.lower() == project_code.lower() else "medium",
                })
        if not [s for s in suggestions if s["type"] == "project"]:
            for proj in projects:
                if len(proj.name) == len(project_code) and sum(a != b for a, b in zip(proj.name.lower(), project_code.lower())) <= 2:
                    suggestions.append({
                        "type": "project",
                        "match": proj.name,
                        "name": proj.name,
                        "confidence": "low",
                    })

    return suggestions


def compute_risk_scores(db: Session, client_scope=None) -> List[Dict]:
    """Compute a 1-10 risk score for each active project."""
    from dateutil.relativedelta import relativedelta

    projects = db.query(Project).filter(Project.status == ProjectStatus.ACTIVE).all()
    if client_scope is not None:
        projects = [p for p in projects if p.client_id in client_scope]

    today = date.today()
    results = []

    for project in projects:
        consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == project.id
        ).scalar() or Decimal("0")

        sow = db.query(SOW).filter(
            SOW.project_id == project.id, SOW.status == SOWStatus.ACTIVE
        ).order_by(SOW.effective_to.desc()).first()

        budget = sow.total_budget_amount if sow else None
        sow_end = sow.effective_to if sow else None

        # Monthly burn (last 2 months avg)
        two_months_ago = today - relativedelta(months=2)
        recent_burn = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == project.id,
            ConsumptionSummary.period_start >= two_months_ago,
        ).scalar() or Decimal("0")
        monthly_burn = float(recent_burn) / 2 if recent_burn else 0

        score = 1
        reasons = []

        if budget and float(budget) > 0:
            pct_consumed = float(consumed) / float(budget) * 100
            if pct_consumed > 95:
                score = max(score, 10)
                reasons.append(f"{pct_consumed:.0f}% budget consumed")
            elif pct_consumed > 85:
                score = max(score, 8)
                reasons.append(f"{pct_consumed:.0f}% budget consumed")
            elif pct_consumed > 70:
                score = max(score, 5)
                reasons.append(f"{pct_consumed:.0f}% budget consumed")

            # Projected exhaustion
            remaining = float(budget) - float(consumed)
            if monthly_burn > 0 and remaining > 0:
                months_left = remaining / monthly_burn
                if sow_end:
                    sow_months_left = (sow_end - today).days / 30
                    if months_left < sow_months_left * 0.5:
                        score = max(score, 9)
                        reasons.append(f"Budget exhausts in ~{months_left:.0f}mo, SOW ends in {sow_months_left:.0f}mo")
                    elif months_left < sow_months_left * 0.75:
                        score = max(score, 7)
                        reasons.append(f"Burning faster than plan")

        if sow_end:
            days_to_end = (sow_end - today).days
            if days_to_end < 0:
                score = max(score, 10)
                reasons.append("SOW expired")
            elif days_to_end <= 14:
                score = max(score, 8)
                reasons.append(f"SOW expires in {days_to_end} days")
            elif days_to_end <= 30:
                score = max(score, 6)
                reasons.append(f"SOW expires in {days_to_end} days")

        if not budget and project.type != ProjectType.TM:
            score = max(score, 3)
            reasons.append("No budget defined")

        client = db.query(Client).filter(Client.id == project.client_id).first()
        results.append({
            "project_id": str(project.id),
            "project_name": project.name,
            "client_id": str(project.client_id),
            "client_name": client.name if client else "Unknown",
            "currency": sow.currency if sow else "USD",
            "risk_score": score,
            "reasons": reasons,
            "budget": float(budget) if budget else None,
            "consumed": float(consumed),
            "monthly_burn": monthly_burn,
            "sow_end_date": str(sow_end) if sow_end else None,
        })

    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return results


def suggest_rebalance(db: Session, client_scope=None) -> List[Dict]:
    """Identify over/under-utilized employees and suggest reallocation."""
    from dateutil.relativedelta import relativedelta
    from sqlalchemy import extract

    today = date.today()
    month_start = today.replace(day=1)
    prev_month_start = month_start - relativedelta(months=1)

    # Get hours per employee in last 2 months
    emp_hours = db.query(
        Employee.id.label("emp_id"),
        Employee.name.label("emp_name"),
        Employee.emp_code,
        Project.id.label("project_id"),
        Project.name.label("project_name"),
        func.sum(TimesheetEntry.hours).label("hours"),
    ).join(
        Assignment, Assignment.employee_id == Employee.id
    ).join(
        TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id
    ).join(
        Project, Assignment.project_id == Project.id
    ).filter(
        TimesheetEntry.work_date >= prev_month_start,
        TimesheetEntry.status != TimesheetStatus.REJECTED,
        Project.status == ProjectStatus.ACTIVE,
    )

    if client_scope is not None:
        emp_hours = emp_hours.filter(Project.client_id.in_(client_scope))

    emp_hours = emp_hours.group_by(
        Employee.id, Employee.name, Employee.emp_code,
        Project.id, Project.name,
    ).all()

    # Expected hours = ~160h/month, so 2 months = 320h
    expected_2mo = 320
    emp_totals: Dict[str, Dict] = {}
    for row in emp_hours:
        key = str(row.emp_id)
        if key not in emp_totals:
            emp_totals[key] = {
                "emp_id": key,
                "emp_name": row.emp_name,
                "emp_code": row.emp_code,
                "total_hours": 0,
                "projects": [],
            }
        emp_totals[key]["total_hours"] += float(row.hours)
        emp_totals[key]["projects"].append({
            "project_id": str(row.project_id),
            "project_name": row.project_name,
            "hours": float(row.hours),
        })

    suggestions = []
    over_utilized = []
    under_utilized = []

    for emp in emp_totals.values():
        util_pct = (emp["total_hours"] / expected_2mo) * 100
        if util_pct > 110:
            over_utilized.append({**emp, "util_pct": util_pct})
        elif util_pct < 50:
            under_utilized.append({**emp, "util_pct": util_pct})

    for over in over_utilized:
        for under in under_utilized:
            # Find shared projects or suggest transfer
            over_projects = [p["project_name"] for p in over["projects"]]
            suggestions.append({
                "type": "rebalance",
                "message": f"{over['emp_name']} is at {over['util_pct']:.0f}% utilization on {', '.join(over_projects)}. "
                           f"{under['emp_name']} is at {under['util_pct']:.0f}% — consider redistributing workload.",
                "from_employee": over["emp_name"],
                "from_util_pct": round(over["util_pct"], 1),
                "to_employee": under["emp_name"],
                "to_util_pct": round(under["util_pct"], 1),
            })

    return suggestions


def predict_sow_renewals(db: Session, client_scope=None) -> List[Dict]:
    """Predict which SOWs will need renewal based on consumption patterns."""
    from dateutil.relativedelta import relativedelta

    today = date.today()
    active_sows = db.query(SOW).filter(SOW.status == SOWStatus.ACTIVE).all()

    if client_scope is not None:
        active_sows = [s for s in active_sows if s.project.client_id in client_scope]

    predictions = []

    for sow in active_sows:
        if not sow.effective_to:
            continue

        days_remaining = (sow.effective_to - today).days
        if days_remaining < 0:
            continue

        consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.sow_id == sow.id
        ).scalar() or Decimal("0")

        budget = sow.total_budget_amount or Decimal("0")

        # Monthly burn rate (last 3 months)
        three_months_ago = today - relativedelta(months=3)
        recent_burn = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.sow_id == sow.id,
            ConsumptionSummary.period_start >= three_months_ago,
        ).scalar() or Decimal("0")
        monthly_burn = float(recent_burn) / 3 if recent_burn else 0

        # Check budget exhaustion if budget exists
        budget_exhaustion_date = None
        if float(budget) > 0 and monthly_burn > 0:
            remaining_budget = float(budget) - float(consumed)
            months_until_exhausted = remaining_budget / monthly_burn if monthly_burn > 0 else 999
            if months_until_exhausted < 999:
                budget_exhaustion_date = today + relativedelta(months=int(months_until_exhausted))

        # Determine if renewal is needed based on end date or budget exhaustion
        needs_renewal = (
            days_remaining <= 90 or
            (budget_exhaustion_date and (budget_exhaustion_date - today).days <= 60)
        )

        if needs_renewal:
            reason = ""
            urgency = "low"
            if days_remaining <= 30:
                reason = f"Expires in {days_remaining} days"
                urgency = "high"
            elif days_remaining <= 60:
                reason = f"Expires in {days_remaining} days"
                urgency = "medium"
            elif days_remaining <= 90:
                reason = f"Expires in {days_remaining} days"
                urgency = "low"
            elif budget_exhaustion_date:
                budget_days = (budget_exhaustion_date - today).days
                reason = f"Budget will exhaust in ~{budget_days} days at current burn rate"
                urgency = "high" if budget_days <= 30 else "medium"

            project = db.query(Project).filter(Project.id == sow.project_id).first()
            client = db.query(Client).filter(Client.id == project.client_id).first() if project else None
            predictions.append({
                "sow_id": str(sow.id),
                "sow_number": sow.sow_number,
                "project_name": project.name if project else "Unknown",
                "client_name": client.name if client else "Unknown",
                "client_id": str(project.client_id) if project else None,
                "sow_end_date": str(sow.effective_to),
                "days_remaining": days_remaining,
                "budget": float(budget),
                "consumed": float(consumed),
                "monthly_burn": monthly_burn,
                "reason": reason,
                "urgency": urgency,
            })

    predictions.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["urgency"]])
    return predictions


def generate_client_report(db: Session, client_name: str, client_scope=None) -> str:
    """Generate a natural language client report using AI."""
    if not settings.OPENAI_API_KEY and not settings.ANTHROPIC_API_KEY:
        return "No AI API key configured."

    from dateutil.relativedelta import relativedelta
    from sqlalchemy import extract

    # Find client
    client = db.query(Client).filter(Client.name.ilike(f"%{client_name}%")).first()
    if not client:
        return f"Client '{client_name}' not found."

    if client_scope is not None and client.id not in client_scope:
        return "Access denied for this client."

    today = date.today()
    three_months_ago = today - relativedelta(months=3)

    # Projects
    projects = db.query(Project).filter(Project.client_id == client.id, Project.status == ProjectStatus.ACTIVE).all()

    # If no projects, return early - prevents AI from hallucinating fake project data
    if not projects:
        return f"No active projects found for client '{client.name}'. Cannot generate report without project data."

    project_data = []
    for p in projects:
        consumed = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == p.id
        ).scalar() or Decimal("0")
        recent = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == p.id,
            ConsumptionSummary.period_start >= three_months_ago,
        ).scalar() or Decimal("0")
        sow = db.query(SOW).filter(SOW.project_id == p.id, SOW.status == SOWStatus.ACTIVE).order_by(SOW.effective_to.desc()).first()
        budget = sow.total_budget_amount if sow else None
        sow_end = sow.effective_to if sow else None
        currency = sow.currency if sow else "USD"
        project_data.append(f"- {p.name}: consumed={currency} {consumed}, budget={currency} {budget or 'N/A'}, last_3mo_burn={currency} {recent}, sow_ends={sow_end}, currency={currency}")

    # Employee hours
    emp_data = db.query(
        Employee.name, Employee.emp_code,
        Project.name.label("project_name"),
        func.sum(TimesheetEntry.hours).label("hours"),
    ).join(
        Assignment, Assignment.employee_id == Employee.id
    ).join(
        TimesheetEntry, TimesheetEntry.assignment_id == Assignment.id
    ).join(
        Project, Assignment.project_id == Project.id
    ).filter(
        Project.client_id == client.id,
        TimesheetEntry.work_date >= three_months_ago,
        TimesheetEntry.status != TimesheetStatus.REJECTED,
    ).group_by(Employee.name, Employee.emp_code, Project.name).all()

    emp_lines = [f"- {r.name} ({r.emp_code}) on {r.project_name}: {float(r.hours):.0f}h (last 3 months)" for r in emp_data]

    context = f"Client: {client.name}\nDate: {today}\n\n"
    context += "PROJECTS:\n" + "\n".join(project_data) + "\n\n"
    context += "TEAM HOURS (last 3 months):\n" + "\n".join(emp_lines)

    system_prompt = (
        "You are generating a concise executive report for a professional services client. "
        "Write a 5-8 sentence summary covering: overall status, budget health, burn rate trends, "
        "key risks, and recommendations. Use bullet points for clarity. Include specific numbers. "
        "Always use the currency symbol provided for each project when mentioning monetary values (e.g. $, ₹, £, €). "
        "Always mention the client name alongside the project name exactly as provided — do NOT invent or guess names."
    )

    if settings.OPENAI_API_KEY:
        return _ask_openai_long(system_prompt, context)
    return _ask_anthropic_long(system_prompt, context)


def generate_monthly_digest(db: Session, client_scope=None) -> Dict:
    """Generate a monthly digest with AI-powered summary."""
    from dateutil.relativedelta import relativedelta

    today = date.today()
    month_start = today.replace(day=1)
    prev_month_start = month_start - relativedelta(months=1)

    # Gather data
    risk_scores = compute_risk_scores(db, client_scope)
    renewals = predict_sow_renewals(db, client_scope)
    anomalies = detect_anomalies(db, None, client_scope)
    rebalance = suggest_rebalance(db, client_scope)

    # Top metrics
    active_projects = db.query(Project).filter(Project.status == ProjectStatus.ACTIVE)
    if client_scope:
        active_projects = active_projects.filter(Project.client_id.in_(client_scope))
    total_active = active_projects.count()

    # Determine primary currency from most recent consumption
    primary_currency = db.query(ConsumptionSummary.currency).order_by(
        ConsumptionSummary.period_start.desc()
    ).limit(1).scalar() or "USD"

    this_month_consumption = db.query(func.sum(ConsumptionSummary.amount)).filter(
        ConsumptionSummary.period_start >= month_start,
    ).scalar() or Decimal("0")

    prev_month_consumption = db.query(func.sum(ConsumptionSummary.amount)).filter(
        ConsumptionSummary.period_start >= prev_month_start,
        ConsumptionSummary.period_start < month_start,
    ).scalar() or Decimal("0")

    high_risk = [r for r in risk_scores if r["risk_score"] >= 7]
    upcoming_renewals = [r for r in renewals if r["urgency"] in ("high", "medium")]

    # Per-project consumption breakdown for AI context
    project_consumption_lines = []
    scope_filter = active_projects.all()
    for proj in scope_filter:
        client_obj = db.query(Client).filter(Client.id == proj.client_id).first()
        proj_this = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == proj.id,
            ConsumptionSummary.period_start >= month_start,
        ).scalar() or Decimal("0")
        proj_prev = db.query(func.sum(ConsumptionSummary.amount)).filter(
            ConsumptionSummary.project_id == proj.id,
            ConsumptionSummary.period_start >= prev_month_start,
            ConsumptionSummary.period_start < month_start,
        ).scalar() or Decimal("0")
        if float(proj_this) > 0 or float(proj_prev) > 0:
            sow = db.query(SOW).filter(SOW.project_id == proj.id, SOW.status == SOWStatus.ACTIVE).first()
            cur = sow.currency if sow else primary_currency
            sym = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹"}.get(cur, cur)
            client_name = client_obj.name if client_obj else "Unknown"
            project_consumption_lines.append(
                f"  - {proj.name} ({client_name}): this_month={sym}{float(proj_this):,.0f}, last_month={sym}{float(proj_prev):,.0f}, currency={cur}"
            )

    # AI summary
    summary_text = ""
    if settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY:
        high_risk_names = ', '.join(
            f"{r['project_name']} ({r.get('client_name', 'Unknown')})" for r in high_risk[:5]
        )
        currency_sym = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹"}.get(primary_currency, primary_currency)
        consumption_breakdown = "\n".join(project_consumption_lines) if project_consumption_lines else "  No consumption data"
        context = (
            f"Date: {today}\n"
            f"Currency: {primary_currency} ({currency_sym})\n"
            f"Active projects: {total_active}\n"
            f"This month total consumption: {currency_sym}{float(this_month_consumption):,.0f}\n"
            f"Last month total consumption: {currency_sym}{float(prev_month_consumption):,.0f}\n"
            f"Per-project consumption:\n{consumption_breakdown}\n"
            f"High-risk projects ({len(high_risk)}): {high_risk_names}\n"
            f"Anomalies detected: {len(anomalies)}\n"
            f"SOWs needing renewal: {len(upcoming_renewals)}\n"
            f"Rebalance suggestions: {len(rebalance)}\n"
        )
        system_prompt = (
            "You are generating a monthly digest summary for a professional services tracker. "
            "Write 3-4 bullet points highlighting the most important things the team should know. "
            "CRITICAL RULES:\n"
            "1. NEVER mention monetary amounts without naming the specific project and client. "
            "Instead of 'consumption decreased by €10,200', say 'PRJ (ClientName) consumption decreased from €X to €Y'.\n"
            "2. Always use the per-project currency symbol from the data (e.g. €, $, ₹).\n"
            "3. Do NOT give generic statements — always attribute changes to specific projects listed in the per-project breakdown.\n"
            "4. Do NOT invent or guess client/project names — only use names from the context below.\n"
            "Be specific, actionable, and concise."
        )
        if settings.OPENAI_API_KEY:
            summary_text = _ask_openai(system_prompt, context)
        else:
            summary_text = _ask_anthropic(system_prompt, context)

    return {
        "month": today.strftime("%B %Y"),
        "generated_at": today.isoformat(),
        "summary": summary_text,
        "currency": primary_currency,
        "metrics": {
            "active_projects": total_active,
            "this_month_consumption": float(this_month_consumption),
            "prev_month_consumption": float(prev_month_consumption),
            "consumption_change_pct": round(
                ((float(this_month_consumption) - float(prev_month_consumption)) / float(prev_month_consumption) * 100)
                if float(prev_month_consumption) > 0 else 0, 1
            ),
        },
        "high_risk_projects": high_risk[:5],
        "upcoming_renewals": upcoming_renewals[:5],
        "anomalies_count": len(anomalies),
        "rebalance_suggestions": rebalance[:3],
    }


def _ask_openai_long(system_prompt: str, question: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.AI_MODEL or "gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        max_tokens=800,
    )
    return response.choices[0].message.content.strip()


def _ask_anthropic_long(system_prompt: str, question: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=settings.AI_MODEL or "claude-sonnet-4-20250514",
        max_tokens=2048,
        system=system_prompt,
        messages=[{"role": "user", "content": question}],
    )
    # Handle ThinkingBlock and TextBlock
    for block in response.content:
        if hasattr(block, 'text'):
            return block.text.strip()
    return ""


def _ask_openai(system_prompt: str, question: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.AI_MODEL or "gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        max_tokens=300,
    )
    return response.choices[0].message.content.strip()


def _ask_anthropic(system_prompt: str, question: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=settings.AI_MODEL or "claude-sonnet-4-20250514",
        max_tokens=300,
        system=system_prompt,
        messages=[{"role": "user", "content": question}],
    )
    # Handle ThinkingBlock and TextBlock
    for block in response.content:
        if hasattr(block, 'text'):
            return block.text.strip()
    return ""
