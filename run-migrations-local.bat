@echo off
REM Run migrations on local PostgreSQL

cd backend

echo ===================================================
echo    Running Database Migrations (Local PostgreSQL)
echo ===================================================
echo.

REM Activate venv and run migrations
echo Step 1: Generating migration from models...
call venv\Scripts\activate.bat && alembic revision --autogenerate -m "initial schema"
echo.

echo Step 2: Applying migration to database...
call venv\Scripts\activate.bat && alembic upgrade head
echo.

echo Step 3: Verifying tables created...
call venv\Scripts\activate.bat && python -c "from sqlalchemy import create_engine, text; engine = create_engine('postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db'); with engine.connect() as conn: result = conn.execute(text('SELECT tablename FROM pg_tables WHERE schemaname = \'public\'')); print('\nTables created:'); [print(f'  - {row[0]}') for row in result]"
echo.

echo ===================================================
echo Migration complete!
echo ===================================================
echo.
pause
