# Local Development Setup (Windows - No Docker)

**Setup:** Everything runs locally - PostgreSQL, Backend, Frontend

## Prerequisites

- ✅ PostgreSQL installed locally
- ✅ Python 3.12+ installed
- ✅ Node.js 18+ installed
- ✅ Git Bash or Command Prompt

## Quick Start (3 Steps)

### Step 1: Setup Database

**Double-click:** `setup-local-postgres.bat`

This will:
- Create database: `consumption_db`
- Create user: `consumption_user`
- Install extensions (UUID, text search)
- Update backend `.env` file

**You'll need:** PostgreSQL superuser (`postgres`) password

### Step 2: Run Migrations

**Double-click:** `run-migrations-local.bat`

This will:
- Generate migration from your models
- Create all database tables
- Verify tables were created

### Step 3: Start Development Servers

**Open 2 separate Command Prompt windows:**

**Window 1 - Backend:**
```
Double-click: start-backend.bat
```
Backend will run at: http://localhost:8000

**Window 2 - Frontend:**
```
Double-click: start-frontend.bat
```
Frontend will run at: http://localhost:5173

## Access Your Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Alternative Docs:** http://localhost:8000/redoc

## Development Workflow

### Daily Routine:

1. **Start development:**
   - Run `start-backend.bat`
   - Run `start-frontend.bat`

2. **Make changes:**
   - Edit code in VS Code
   - Save files
   - Changes auto-reload!

3. **Stop development:**
   - Press `Ctrl+C` in both terminal windows

### When You Change Database Models:

1. Edit model in `backend/app/models/`
2. Generate migration:
   ```cmd
   cd backend
   venv\Scripts\activate
   alembic revision --autogenerate -m "describe your change"
   ```
3. Apply migration:
   ```cmd
   alembic upgrade head
   ```
4. Backend auto-reloads with new schema

## File Structure

```
PSTracker/
├── setup-local-postgres.bat    # Initial DB setup
├── run-migrations-local.bat    # Create tables
├── start-backend.bat           # Run backend
├── start-frontend.bat          # Run frontend
└── backend/
    └── venv/                   # Python environment
```

## Manual Commands (if you prefer terminal)

### Backend
```cmd
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload
```

### Frontend
```cmd
cd frontend
npm install
npm run dev
```

### Database Access
```cmd
psql -U consumption_user -d consumption_db
```

### Create Migration
```cmd
cd backend
venv\Scripts\activate
alembic revision --autogenerate -m "add new field"
alembic upgrade head
```

## Troubleshooting

### "psql: command not found"

**Solution:** Add PostgreSQL to your PATH

1. Find PostgreSQL bin folder (e.g., `C:\Program Files\PostgreSQL\16\bin`)
2. Add to System PATH:
   - Right-click "This PC" → Properties
   - Advanced system settings → Environment Variables
   - Edit "Path" → Add PostgreSQL bin folder
3. Restart Command Prompt

### "Database does not exist"

**Solution:** Run setup again
```cmd
setup-local-postgres.bat
```

### "Port 8000 already in use"

**Solution:** Kill the process
```cmd
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### "Port 5432 already in use"

**Check:** Is PostgreSQL service running?
```cmd
# Windows Services
services.msc
# Look for "postgresql-x64-16" service
```

### Backend won't start

**Solution:** Reinstall dependencies
```cmd
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend won't start

**Solution:** Reinstall node_modules
```cmd
cd frontend
rmdir /s /q node_modules
npm install
```

## Database Connection Details

```
Host:     localhost
Port:     5432
Database: consumption_db
User:     consumption_user
Password: consumption_pass
```

**Connection string:**
```
postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db
```

## VS Code Setup

### Select Python Interpreter

1. Open Command Palette (`Ctrl+Shift+P`)
2. Type: "Python: Select Interpreter"
3. Choose: `.\backend\venv\Scripts\python.exe`

### Debugging

**Backend:**
- Set breakpoints in Python files
- Press `F5` to start debugging
- VS Code attaches to uvicorn

**Frontend:**
- Set breakpoints in `.tsx` files
- Use browser DevTools (`F12`)

## Performance

**Local Development:**
- ⚡ Backend restart: < 1 second
- ⚡ Frontend HMR: instant
- ⚡ Database queries: fast
- ⚡ No Docker overhead

**Perfect for:**
- Active development
- Debugging
- Quick iterations

## What's Next?

After setup is complete, we'll build:

1. **Authentication layer** - Dev stub with user switching
2. **API endpoints** - CRUD operations
3. **Frontend components** - UI pages
4. **Seed data** - Sample users, clients, projects
5. **Tests** - Authorization and business logic

## Need Help?

- Check `README.md` for project overview
- See `LOCAL-DEV.md` for Docker+local hybrid setup
- Run `setup-local-postgres.bat` to reset database

Happy coding! 🚀
