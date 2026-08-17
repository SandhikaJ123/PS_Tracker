# Local Development Mode (Windows)

**Setup:** PostgreSQL in Docker, Backend & Frontend run locally

## Why This Setup?

✅ **Faster:** Backend/frontend restart instantly (no Docker overhead)  
✅ **Easier:** Direct debugging in VS Code  
✅ **Simple:** PostgreSQL in Docker (no manual installation)

## Quick Start

### 1. First Time Setup

1. **Start Docker Desktop** (manually)

2. **Run initial setup:**
   ```
   Double-click: start-local-dev.bat
   ```
   This will:
   - Start PostgreSQL in Docker
   - Update backend .env for local connection

3. **Run migrations:**
   ```
   Double-click: run-migrations.bat
   ```
   This creates all database tables.

### 2. Daily Development

**Open 2 separate terminals (Command Prompt or PowerShell):**

**Terminal 1 - Backend:**
```
Double-click: start-backend.bat
```
Or manually:
```cmd
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload
```

**Terminal 2 - Frontend:**
```
Double-click: start-frontend.bat
```
Or manually:
```cmd
cd frontend
npm run dev
```

### 3. Access Your App

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

## File Structure

```
PSTracker/
├── start-local-dev.bat     # Initial setup
├── run-migrations.bat      # Create DB tables
├── start-backend.bat       # Run backend
├── start-frontend.bat      # Run frontend
└── stop-postgres.bat       # Stop database
```

## Common Tasks

### Check PostgreSQL is Running
```cmd
docker compose ps
```

### View Database
```cmd
docker compose exec postgres psql -U consumption_user -d consumption_db
```

### Create New Migration (after model changes)
```cmd
cd backend
venv\Scripts\activate
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Stop PostgreSQL
```cmd
docker compose down
```

### Restart Everything
```cmd
# Stop
Ctrl+C in both terminal windows
docker compose down

# Start
docker compose up -d postgres
start-backend.bat
start-frontend.bat
```

## Debugging in VS Code

### Backend
1. Open `backend/` folder
2. Set breakpoints in Python files
3. Press F5 or use "Run and Debug"
4. VS Code will attach to uvicorn

### Frontend
1. Open `frontend/` folder
2. Set breakpoints in .tsx files
3. Use browser DevTools (F12)
4. Chrome debugger extension

## Environment Variables

### Backend (.env)
```
DATABASE_URL=postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db
AUTH_MODE=dev
SECRET_KEY=dev-secret-key-change-in-production
```

### Frontend (.env)
```
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## Troubleshooting

### "Cannot connect to database"
**Solution:**
```cmd
# Check PostgreSQL is running
docker compose ps

# Restart PostgreSQL
docker compose restart postgres
```

### "Port 8000 already in use"
**Solution:**
```cmd
# Find process using port 8000
netstat -ano | findstr :8000

# Kill it (replace PID with actual process ID)
taskkill /PID <PID> /F
```

### "Port 5173 already in use"
**Solution:**
```cmd
# Find and kill process
netstat -ano | findstr :5173
taskkill /PID <PID> /F
```

### Backend won't start
**Solution:**
```cmd
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend won't start
**Solution:**
```cmd
cd frontend
rm -rf node_modules
npm install
```

### Database tables not created
**Solution:**
```cmd
# Check migration files exist
dir backend\alembic\versions

# If empty, generate migration
cd backend
venv\Scripts\activate
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## Switch Back to Full Docker

If you want to use Docker for everything later:

1. Stop local backend/frontend (Ctrl+C)
2. Stop PostgreSQL: `docker compose down`
3. Run: `docker-commands.bat`

## Development Workflow

### Typical Day:

1. **Morning:**
   - Start Docker Desktop
   - Run `start-backend.bat`
   - Run `start-frontend.bat`

2. **Development:**
   - Edit code in VS Code
   - Changes auto-reload
   - Test in browser

3. **Evening:**
   - Ctrl+C to stop backend/frontend
   - PostgreSQL keeps running (or stop with `docker compose down`)

### When Making DB Changes:

1. Edit model in `backend/app/models/`
2. Generate migration:
   ```cmd
   cd backend
   venv\Scripts\activate
   alembic revision --autogenerate -m "add new field"
   ```
3. Apply migration:
   ```cmd
   alembic upgrade head
   ```
4. Backend auto-reloads

## Performance

**Local Dev:**
- Backend restart: < 1 second
- Frontend HMR: instant
- Database queries: fast

**Docker Dev:**
- Backend restart: 3-5 seconds
- Frontend HMR: slower
- Database queries: same

**Recommendation:** Use local dev for active development, Docker for deployment testing.

## Next Steps

After setup is complete:
1. Build authentication layer
2. Create API endpoints
3. Build frontend components
4. Add seed data

Happy coding! 🚀
