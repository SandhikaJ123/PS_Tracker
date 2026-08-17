from datetime import date
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel


class ConsumptionSummaryResponse(BaseModel):
    id: UUID
    client_id: UUID
    project_id: UUID
    sow_id: UUID
    sow_line_id: Optional[UUID]
    milestone_id: Optional[UUID]
    consumption_type: str
    period_start: date
    period_end: date
    total_hours: Optional[Decimal]
    rate: Optional[Decimal]
    amount: Decimal
    currency: str

    class Config:
        from_attributes = True


class ConsumptionByProject(BaseModel):
    project_id: UUID
    project_name: str
    project_type: str
    total_budget: Optional[Decimal]
    total_consumed: Decimal
    percent_consumed: Optional[Decimal]
    currency: str
    monthly_burn_rate: Optional[Decimal] = None
    prev_month_burn_rate: Optional[Decimal] = None
    burn_rate_trend: Optional[str] = None
    projected_overrun_date: Optional[date] = None
    run_rate_status: Optional[str] = None
    budget_utilization_pct: Optional[Decimal] = None
    sow_end_date: Optional[date] = None


class ConsumptionByClient(BaseModel):
    client_id: UUID
    client_name: str
    projects: List[ConsumptionByProject]
    total_budget: Optional[Decimal]
    total_consumed: Decimal
    currency: str


class CurrencyTotal(BaseModel):
    currency: str
    total_consumed: Decimal
    total_budget: Optional[Decimal]


class ProjectStatusChange(BaseModel):
    project_name: str
    from_status: str
    to_status: str
    action: str


class DashboardSummary(BaseModel):
    total_clients: int
    total_active_sows: int
    total_consumed: Decimal
    total_budget: Optional[Decimal]
    tm_consumed: Decimal = Decimal("0")
    fixed_consumed: Decimal = Decimal("0")
    fixed_budget: Optional[Decimal] = None
    current_month_consumed: Decimal = Decimal("0")
    prev_month_consumed: Decimal = Decimal("0")
    currency_totals: List[CurrencyTotal] = []
    tm_currency_totals: List[CurrencyTotal] = []
    fixed_currency_totals: List[CurrencyTotal] = []
    current_month_currency_totals: List[CurrencyTotal] = []
    clients: List[ConsumptionByClient]
    status_changes: List[ProjectStatusChange] = []


class SOWAlert(BaseModel):
    sow_id: UUID
    sow_number: str
    project_name: str
    client_name: str
    alert_type: str
    message: str
    percent_consumed: Optional[Decimal] = None
    days_remaining: Optional[int] = None
    sow_end_date: Optional[date] = None


class EmployeeUtilization(BaseModel):
    employee_id: UUID
    employee_name: str
    emp_code: str
    project_name: str
    client_name: str
    hours_logged: Decimal
    expected_hours: Decimal
    utilization_pct: Decimal


class UtilizationResponse(BaseModel):
    period_start: date
    period_end: date
    employees: List[EmployeeUtilization]
