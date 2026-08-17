# Development Setup - PostgreSQL in Docker

**Best setup for Windows:** PostgreSQL in Docker + Backend & Frontend run locally

## Why This Setup?

✅ **No PostgreSQL installation needed** - Docker handles it  
✅ **Fast development** - Backend/frontend run locally (instant reload)  
✅ **Easy debugging** - Direct VS Code debugging  
✅ **Simple** - Just 4 scripts to run  

---

## Quick Start

### 1. Start Database (First Time)

**Double-click:** `start-dev.bat`

This will:
- Start Docker Desktop (if not running, will show error - start it manually)
- Create PostgreSQL container
- Initialize database with extensions
- Wait for PostgreSQL to be ready

### 2. Create Database Tables (First Time)

**Double-click:** `run-migrations.bat`

This will:
- Generate migration from your SQLAlchemy models
- Apply migration (create all tables)
- Show list of created tables

### 3. Start Development Servers

**Open 2 separate Command Prompt windows:**

**Window 1 - Backend:**
```
Double-click: start-backend.bat
```
Backend runs at: http://localhost:8000

**Window 2 - Frontend:**
```
Double-click: start-frontend.bat
```
Frontend runs at: http://localhost:5173

### 4. Access Your Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

---

## Daily Development Workflow

### Morning (Start Work):

1. **If PostgreSQL is not running:**
   ```
   start-dev.bat
   ```
   (Only takes 15 seconds)

2. **Start backend:**
   ```
   start-backend.bat
   ```

3. **Start frontend:**
   ```
   start-frontend.bat
   ```

4. **Code!** Changes auto-reload in both backend and frontend.

### Evening (End Work):

- Press `Ctrl+C` in backend window
- Press `Ctrl+C` in frontend window
- PostgreSQL keeps running (or stop with `stop-dev.bat`)

---

## Project Scripts

| Script | Purpose | When to Use |
|--------|---------|-------------|
| `start-dev.bat` | Start PostgreSQL | First time, or if stopped |
| `run-migrations.bat` | Create/update tables | First time, or after model changes |
| `start-backend.bat` | Start FastAPI | Every development session |
| `start-frontend.bat` | Start React | Every development session |
| `stop-dev.bat` | Stop PostgreSQL | When you're done (optional) |

---

## When You Change Database Models

1. **Edit model** in `backend/app/models/`

2. **Generate migration:**
   ```cmd
   cd backend
   venv\Scripts\activate
   alembic revision --autogenerate -m "describe your change"
   ```

3. **Apply migration:**
   ```cmd
   alembic upgrade head
   ```

4. **Backend auto-reloads** with new schema!

---

## Useful Commands

### Check PostgreSQL is Running
```cmd
docker compose ps
```

### View PostgreSQL Logs
```cmd
docker compose logs postgres
```

### Access PostgreSQL Database
```cmd
docker compose exec postgres psql -U consumption_user -d consumption_db
```

### Stop PostgreSQL
```cmd
stop-dev.bat
```
or
```cmd
docker compose down
```

### Reset Database (Delete All Data)
```cmd
docker compose down -v
start-dev.bat
run-migrations.bat
```

---

## Troubleshooting

### ❌ "Docker Desktop is not running"

**Solution:**
1. Open Docker Desktop app
2. Wait for it to fully start (green icon in taskbar)
3. Run `start-dev.bat` again

### ❌ "Port 5432 is already allocated"

**Solution:** Another PostgreSQL is using the port
```cmd
# Stop Docker PostgreSQL
docker compose down

# Check what's using port 5432
netstat -ano | findstr :5432

# Kill the process or stop other PostgreSQL service
```

### ❌ "Cannot connect to database"

**Solution:** PostgreSQL not running
```cmd
start-dev.bat
```

### ❌ "Port 8000 already in use"

**Solution:**
```cmd
# Find process
netstat -ano | findstr :8000

# Kill it (replace PID with actual number)
taskkill /PID <PID> /F
```

### ❌ Backend won't start

**Solution:** Reinstall dependencies
```cmd
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

### ❌ Frontend won't start

**Solution:** Reinstall node_modules
```cmd
cd frontend
rmdir /s /q node_modules
npm install
```

---

## Architecture

```
┌─────────────────┐
│  Your Browser   │
│ localhost:5173  │
└────────┬────────┘
         │
         ↓ HTTP requests
┌─────────────────┐
│   Frontend      │  React (runs locally)
│   (npm dev)     │  Port 5173
└────────┬────────┘
         │
         ↓ API calls
┌─────────────────┐
│   Backend       │  FastAPI (runs locally)
│   (uvicorn)     │  Port 8000
└────────┬────────┘
         │
         ↓ SQL queries
┌─────────────────┐
│  PostgreSQL     │  Database (Docker container)
│   (Docker)      │  Port 5432
└─────────────────┘
```

---

## Database Connection

```
Host:     localhost
Port:     5432
Database: consumption_db
User:     consumption_user
Password: consumption_pass

Connection String:
postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db
```

---

## VS Code Setup

### Select Python Interpreter

1. `Ctrl+Shift+P`
2. Type: "Python: Select Interpreter"
3. Choose: `.\backend\venv\Scripts\python.exe`

Now you'll have:
- ✅ Autocomplete
- ✅ Type checking
- ✅ Go to definition
- ✅ Debugging support

---

## Performance

**This Setup:**
- Backend restart: < 1 second ⚡
- Frontend HMR: instant ⚡
- Database queries: fast ⚡

**Full Docker:**
- Backend restart: 3-5 seconds 🐌
- Frontend HMR: slower 🐌
- Database queries: same ⚡

**Winner:** This setup! 🏆

---

## What's Next?

After setup is complete, we'll build:

1. ✅ **Database models** - Done!
2. 🔨 **Authentication layer** - Dev stub with user switching
3. 🔨 **API endpoints** - CRUD operations
4. 🔨 **Frontend components** - UI pages
5. 🔨 **Seed data** - Sample users, clients, projects
6. 🔨 **Tests** - Authorization and business logic

---

## Need Help?

- Read this file: `DEV-SETUP.md`
- Check logs: `docker compose logs postgres`
- View tables: `docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"`

Happy coding! 🚀
