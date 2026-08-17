import json
import os
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.config import settings
from app.core.dependencies import get_current_user, require_admin
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["settings"])

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), ".env.overrides.json")


def _load_overrides() -> dict:
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_overrides(data: dict):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=2)


class CurrencySettingsRequest(BaseModel):
    base_currency: str
    exchange_rates: Dict[str, float]


class CurrencySettingsResponse(BaseModel):
    base_currency: str
    exchange_rates: Dict[str, float]


@router.get("/currency", response_model=CurrencySettingsResponse)
def get_currency_settings(current_user: User = Depends(get_current_user)):
    overrides = _load_overrides()
    return CurrencySettingsResponse(
        base_currency=overrides.get("base_currency", settings.BASE_CURRENCY),
        exchange_rates=overrides.get("exchange_rates", json.loads(settings.EXCHANGE_RATES)),
    )


@router.put("/currency", response_model=CurrencySettingsResponse)
def update_currency_settings(
    body: CurrencySettingsRequest,
    current_user: User = Depends(get_current_user),
):
    if body.base_currency not in body.exchange_rates:
        raise HTTPException(status_code=400, detail="Base currency must be included in exchange rates")

    overrides = _load_overrides()
    overrides["base_currency"] = body.base_currency
    overrides["exchange_rates"] = body.exchange_rates
    _save_overrides(overrides)

    return CurrencySettingsResponse(
        base_currency=body.base_currency,
        exchange_rates=body.exchange_rates,
    )
