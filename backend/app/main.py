from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1 import auth, clients, projects, employees, users, sows, assignments, timesheets
from app.api.v1 import access_mappings, consumption, audit, insights, app_settings

app = FastAPI(title="Consumption Tracker API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(clients.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(employees.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(sows.router, prefix="/api")
app.include_router(assignments.router, prefix="/api")
app.include_router(timesheets.router, prefix="/api")
app.include_router(access_mappings.router, prefix="/api")
app.include_router(consumption.router, prefix="/api")
app.include_router(audit.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(app_settings.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/config")
def get_config():
    import json
    import os
    overrides_file = os.path.join(os.path.dirname(__file__), "..", ".env.overrides.json")
    overrides = {}
    if os.path.exists(overrides_file):
        with open(overrides_file, "r") as f:
            overrides = json.load(f)
    return {
        "auth_mode": settings.AUTH_MODE,
        "base_currency": overrides.get("base_currency", settings.BASE_CURRENCY),
        "exchange_rates": overrides.get("exchange_rates", json.loads(settings.EXCHANGE_RATES)),
    }
