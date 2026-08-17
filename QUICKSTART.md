# Consumption Tracker - Quick Start Guide

## ✅ Setup Complete!

Your project structure is fully configured and ready for development.

## 🚀 Getting Started

### Option 1: Using Docker (Recommended)

```bash
# Start all services (PostgreSQL + Backend + Frontend)
docker compose up -d

# View logs
docker compose logs -f

# Stop services
docker compose down
```

### Option 2: Using Makefile (if Make is available)

```bash
# Start all services
make dev

# View logs
make logs

# Stop services
make stop
```

## 📍 Access Points

Once services are running:

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **API Alternative Docs**: http://localhost:8000/redoc

## 🔄 Current Status

### ✅ Completed (Phase 1 - Initial Setup)

- [x] Project folder structure
- [x] Docker Compose configuration
- [x] PostgreSQL 16 database setup
- [x] FastAPI backend skeleton
- [x] React + TypeScript frontend skeleton
- [x] Alembic migration framework
- [x] Pytest test framework
- [x] TailwindCSS styling
- [x] Environment configuration
- [x] Development tooling (Makefile, scripts)

### 🔨 Next Phase - Core Development

**Backend (Priority Order):**

1. **Database Models** (`backend/app/models/`)
   - User model (with Entra-ready structure)
   - Client model
   - Project model
   - SOW and SOWLine models
   - Employee model
   - Assignment model
   - TimesheetEntry model
   - ClientAccountManager model

2. **Alembic Migration**
   - Create initial migration from models
   - Run: `docker compose exec backend alembic revision --autogenerate -m "initial schema"`

3. **Authentication Layer** (`backend/app/auth/`)
   - Auth provider interface
   - Dev stub implementation
   - Entra skeleton (not implemented yet)
   - `get_current_user()` dependency

4. **Pydantic Schemas** (`backend/app/schemas/`)
   - Request/Response schemas for each model
   - Validation rules

5. **Repository Layer** (`backend/app/repositories/`)
   - Scoped data access
   - Client scope resolver

6. **Service Layer** (`backend/app/services/`)
   - Business logic
   - Validation rules
   - Consumption calculations

7. **API Routes** (`backend/app/api/v1/`)
   - CRUD endpoints for all resources
   - Dashboard endpoint
   - Admin endpoints

8. **Tests** (`backend/tests/`)
   - Authorization tests
   - Validation tests
   - Business logic tests

9. **Seed Script** (`backend/app/seed.py`)
   - Sample data creation

**Frontend (After Backend APIs are ready):**

1. **API Client** (`frontend/src/api/`)
   - Axios configuration
   - Type-safe API calls

2. **Auth Context** (`frontend/src/auth/`)
   - User switcher (dev stub)
   - Auth hooks

3. **Feature Modules** (`frontend/src/features/`)
   - Dashboard
   - Clients
   - Projects
   - SOWs
   - Employees
   - Assignments
   - Timesheets
   - Approvals
   - Users (admin)

4. **Shared Components** (`frontend/src/components/`)
   - Layout
   - Navigation
   - Forms
   - Tables
   - Cards
   - Badges

## 📝 Development Workflow

### 1. Start Services

```bash
docker compose up -d
```

### 2. Create Database Models

Edit files in `backend/app/models/` to define your SQLAlchemy models.

### 3. Generate Migration

```bash
docker compose exec backend alembic revision --autogenerate -m "description"
```

### 4. Run Migration

```bash
docker compose exec backend alembic upgrade head
```

### 5. Create Seed Data

```bash
docker compose exec backend python -m app.seed
```

### 6. Develop Features

- Backend: Edit files in `backend/app/`
- Frontend: Edit files in `frontend/src/`
- Changes auto-reload via hot reload

### 7. Run Tests

```bash
# Backend
docker compose exec backend pytest

# Frontend (when ready)
docker compose exec frontend npm test
```

## 🛠️ Useful Commands

### Docker Compose Commands

```bash
# Start services
docker compose up -d

# Stop services
docker compose down

# View logs
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres

# Restart a service
docker compose restart backend

# Rebuild containers
docker compose up -d --build

# Remove volumes (reset database)
docker compose down -v
```

### Backend Commands

```bash
# Access backend shell
docker compose exec backend bash

# Run migrations
docker compose exec backend alembic upgrade head

# Create migration
docker compose exec backend alembic revision --autogenerate -m "message"

# Run tests
docker compose exec backend pytest

# Run tests with coverage
docker compose exec backend pytest --cov=app

# Install new Python package
docker compose exec backend pip install package-name
# Then update requirements.txt
```

### Frontend Commands

```bash
# Access frontend shell
docker compose exec frontend sh

# Install new package
docker compose exec frontend npm install package-name

# Run type check
docker compose exec frontend npm run build

# Lint code
docker compose exec frontend npm run lint
```

### Database Commands

```bash
# Access PostgreSQL shell
docker compose exec postgres psql -U consumption_user -d consumption_db

# Backup database
docker compose exec postgres pg_dump -U consumption_user consumption_db > backup.sql

# Restore database
cat backup.sql | docker compose exec -T postgres psql -U consumption_user -d consumption_db
```

## 🐛 Troubleshooting

### Services Won't Start

```bash
# Check if ports are in use
netstat -ano | findstr :5432
netstat -ano | findstr :8000
netstat -ano | findstr :5173

# Remove old containers and volumes
docker compose down -v
docker compose up -d
```

### Database Connection Errors

```bash
# Check PostgreSQL is running
docker compose ps postgres

# View PostgreSQL logs
docker compose logs postgres

# Verify database exists
docker compose exec postgres psql -U consumption_user -l
```

### Backend Won't Start

```bash
# View backend logs
docker compose logs backend

# Check Python syntax
docker compose exec backend python -m py_compile app/main.py

# Reinstall dependencies
docker compose exec backend pip install -r requirements.txt
```

### Frontend Won't Start

```bash
# View frontend logs
docker compose logs frontend

# Reinstall node_modules
docker compose exec frontend rm -rf node_modules
docker compose exec frontend npm install
```

## 📚 Documentation

- **README.md** - Project overview and documentation
- **SETUP.md** - Detailed setup and configuration guide
- **QUICKSTART.md** - This file
- **Backend API Docs** - http://localhost:8000/docs (when running)

## 🔐 Default Configuration

### Database
- **Host**: localhost:5432
- **Database**: consumption_db
- **User**: consumption_user
- **Password**: consumption_pass

### Authentication (Dev Mode)
- Uses `X-Dev-User-Id` header
- No passwords in dev mode
- User switcher in UI

### CORS
- Allows: http://localhost:5173, http://localhost:3000

## ⚠️ Important Notes

1. **Dev Mode Only**: Current auth is for development only
2. **No Entra Yet**: Microsoft Entra ID integration is Phase 2
3. **No Invoicing Yet**: Invoicing module is Phase 2
4. **Hot Reload**: Code changes auto-reload, but Docker restart may be needed for:
   - New dependencies
   - Configuration changes
   - Database schema changes

## 🎯 Next Immediate Steps

1. **Create database models** in `backend/app/models/`
2. **Generate initial migration**: 
   ```bash
   docker compose exec backend alembic revision --autogenerate -m "initial schema"
   ```
3. **Run migration**:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. **Verify database**:
   ```bash
   docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
   ```

Ready to build! 🚀
