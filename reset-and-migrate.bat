@echo off
REM Reset database and run fresh migration

echo ===================================================
echo    Resetting Database and Creating Fresh Migration
echo ===================================================
echo.

echo Step 1: Stopping and removing containers...
docker compose down -v
echo.

echo Step 2: Starting PostgreSQL...
docker compose up -d postgres
echo.

echo Step 3: Waiting for PostgreSQL to initialize (20 seconds)...
timeout /t 20 /nobreak
echo.

echo Step 4: Generating fresh migration...
docker compose run --rm -e DATABASE_URL=postgresql://consumption_user:consumption_pass@postgres:5432/consumption_db backend alembic revision --autogenerate -m "initial schema"
echo.

echo Step 5: Applying migration...
docker compose run --rm -e DATABASE_URL=postgresql://consumption_user:consumption_pass@postgres:5432/consumption_db backend alembic upgrade head
echo.

echo Step 6: Verifying tables created...
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
echo.

echo ===================================================
echo Database setup complete!
echo ===================================================
echo.
pause
