# Migration from Docker PostgreSQL to Windows PostgreSQL

## Steps to Complete Migration

### 1. Run Database Setup
Open **Command Prompt** or **PowerShell** and run:

```bash
cd "C:\Users\Deepa\OneDrive - TPF Software\Q2-AI Adoption\Projects\PSTracker"

# Create database and user (enter postgres password when prompted)
"C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -f setup-windows-postgres.sql

# Import data from Docker
"C:\Program Files\PostgreSQL\18\bin\psql.exe" -U consumption_user -d consumption_db -f backup_docker_db.sql
```

**Default postgres password is usually set during PostgreSQL installation.**

### 2. Verify Connection
Test the connection:

```bash
cd backend
venv\Scripts\activate
python -c "import psycopg2; conn = psycopg2.connect('postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db'); print('✓ SUCCESS'); conn.close()"
```

### 3. Start Backend
```bash
.\start-backend.bat
```

## What Changed
- ✅ `.env` updated to use `localhost` instead of `127.0.0.1`
- ✅ Database exported from Docker: `backup_docker_db.sql`
- ✅ Setup script created: `setup-windows-postgres.sql`
- ✅ Windows PostgreSQL 18 will be used instead of Docker

## Optional: Stop Docker PostgreSQL
If everything works, you can stop the Docker container:
```bash
docker-compose down postgres
```

## Troubleshooting
If you forgot your postgres password:
1. Open `C:\Program Files\PostgreSQL\18\data\pg_hba.conf`
2. Temporarily change `md5` to `trust` for local connections
3. Restart PostgreSQL service in Windows Services
4. Connect and reset password
5. Revert pg_hba.conf back to `md5`
