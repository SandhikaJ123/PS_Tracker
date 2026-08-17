@echo off
echo Creating temporary container to run migrations...
echo.

docker run --rm ^
  --network pstracker_consumption_network ^
  -v "%CD%\backend:/workspace" ^
  -w /workspace ^
  -e DATABASE_URL=postgresql://consumption_user:consumption_pass@consumption_tracker_db:5432/consumption_db ^
  python:3.12-slim ^
  bash -c "pip install --quiet -r requirements.txt && alembic upgrade head"

echo.
echo Migrations complete!
