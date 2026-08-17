from typing import Any, Dict, List, Optional, Set
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.scoping import get_client_scope
from app.models.user import User
from app.services.ai_insights import (
    detect_anomalies,
    forecast_budget,
    suggest_matches,
    compute_risk_scores,
    suggest_rebalance,
    predict_sow_renewals,
    generate_client_report,
    generate_monthly_digest,
)

router = APIRouter(prefix="/insights", tags=["insights"])


class Anomaly(BaseModel):
    type: str
    severity: str
    message: str
    employee_name: str
    project_name: str


class ForecastRequest(BaseModel):
    question: str


class ForecastResponse(BaseModel):
    answer: str


class MatchSuggestion(BaseModel):
    type: str
    match: str
    name: str
    confidence: str


class ClientReportRequest(BaseModel):
    client_name: str


@router.get("/anomalies", response_model=List[Anomaly])
def get_anomalies(
    project_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    return detect_anomalies(db, project_id, client_scope)


@router.post("/forecast", response_model=ForecastResponse)
def ask_forecast(
    body: ForecastRequest,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    answer = forecast_budget(db, body.question, client_scope)
    return ForecastResponse(answer=answer)


@router.get("/suggest-match", response_model=List[MatchSuggestion])
def get_match_suggestions(
    emp_code: str = Query(""),
    project_code: str = Query(""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return suggest_matches(db, emp_code, project_code)


@router.get("/risk-scores")
def get_risk_scores(
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    return compute_risk_scores(db, client_scope)


@router.get("/rebalance")
def get_rebalance_suggestions(
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    return suggest_rebalance(db, client_scope)


@router.get("/renewal-predictions")
def get_renewal_predictions(
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    return predict_sow_renewals(db, client_scope)


@router.post("/client-report")
def get_client_report(
    body: ClientReportRequest,
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    report = generate_client_report(db, body.client_name, client_scope)
    return {"report": report}


@router.get("/monthly-digest")
def get_monthly_digest(
    current_user: User = Depends(get_current_user),
    client_scope: Optional[Set[UUID]] = Depends(get_client_scope),
    db: Session = Depends(get_db),
):
    return generate_monthly_digest(db, client_scope)
