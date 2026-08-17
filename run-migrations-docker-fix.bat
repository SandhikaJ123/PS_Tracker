@echo off
echo Running migrations inside Docker container...
docker exec consumption_tracker_db psql -U consumption_user -d consumption_db -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"; CREATE EXTENSION IF NOT EXISTS \"pg_trgm\";" 2>nul
docker run --rm --network pstracker_consumption_network -v "%CD%\backend:/app" -w /app python:3.12-slim bash -c "pip install -q alembic sqlalchemy psycopg2-binary python-dotenv && POSTGRES_HOST=consumption_tracker_db DATABASE_URL=postgresql://consumption_user:consumption_pass@consumption_tracker_db:5432/consumption_db alembic upgrade head"
echo.
echo Migrations complete!
pause
