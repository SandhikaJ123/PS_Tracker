@echo off
REM Run migrations inside Docker container (workaround for Windows connection issues)

echo ===================================================
echo    Running Database Migrations (Inside Docker)
echo ===================================================
echo.

echo Step 1: Generating migration from models...
docker compose run --rm -e DATABASE_URL=postgresql://consumption_user:consumption_pass@postgres:5432/consumption_db backend alembic revision --autogenerate -m "initial schema"
echo.

echo Step 2: Applying migration to database...
docker compose run --rm -e DATABASE_URL=postgresql://consumption_user:consumption_pass@postgres:5432/consumption_db backend alembic upgrade head
echo.

echo Step 3: Verifying tables created...
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
echo.

echo ===================================================
echo Migration complete!
echo ===================================================
echo.
pause
