# Consumption Tracker - Project Status

**Last Updated**: Setup Phase Complete  
**Status**: ✅ Ready for Core Development

## 📊 Project Overview

Full-stack IT services consumption tracking application with:
- **Client & SOW Management** with rate lines
- **Employee Assignment** to SOW rate lines
- **Timesheet Entry** and approval workflow
- **Consumption Tracking** against SOW caps
- **Role-Based Access** (AM → VP → CEO hierarchy)
- **Client-Scoped Authorization**

## 🎯 Phase Status

### Phase 1: Initial Setup ✅ COMPLETE

**Infrastructure**
- [x] Project folder structure
- [x] Git repository initialization
- [x] Docker Compose orchestration
- [x] PostgreSQL 16 database container
- [x] Backend container (FastAPI + Python 3.12)
- [x] Frontend container (React 18 + TypeScript + Vite)

**Backend Foundation**
- [x] FastAPI application skeleton
- [x] SQLAlchemy 2.0 integration
- [x] Alembic migration framework
- [x] Configuration management (Pydantic Settings)
- [x] Database connection setup
- [x] CORS middleware
- [x] API router structure
- [x] Pytest test framework
- [x] Test fixtures and configuration

**Frontend Foundation**
- [x] React 18 + TypeScript setup
- [x] Vite build configuration
- [x] TailwindCSS styling framework
- [x] React Router integration
- [x] TanStack Query setup
- [x] Auth provider skeleton
- [x] Project structure (features, components, api)

**Development Tooling**
- [x] Makefile with common commands
- [x] Docker hot-reload for development
- [x] Environment configuration (.env files)
- [x] Verification script
- [x] Documentation (README, SETUP, QUICKSTART)

**File Structure Created**
```
PSTracker/
├── backend/                    ✅ Complete
│   ├── app/
│   │   ├── api/v1/            ✅ Router structure
│   │   ├── auth/              ✅ Directory ready
│   │   ├── core/              ✅ Config + DB
│   │   ├── models/            ✅ Directory ready
│   │   ├── schemas/           ✅ Directory ready
│   │   ├── services/          ✅ Directory ready
│   │   ├── repositories/      ✅ Directory ready
│   │   └── main.py            ✅ FastAPI app
│   ├── alembic/               ✅ Migration framework
│   ├── tests/                 ✅ Pytest setup
│   ├── storage/sows/          ✅ Upload directory
│   ├── requirements.txt       ✅ Dependencies
│   ├── Dockerfile            ✅ Container config
│   └── .env                  ✅ Environment vars
├── frontend/                  ✅ Complete
│   ├── src/
│   │   ├── api/              ✅ Directory ready
│   │   ├── auth/             ✅ Provider skeleton
│   │   ├── components/       ✅ Directory ready
│   │   ├── features/         ✅ Directory ready
│   │   ├── types/            ✅ Directory ready
│   │   ├── App.tsx           ✅ Root component
│   │   └── main.tsx          ✅ Entry point
│   ├── package.json          ✅ Dependencies
│   ├── vite.config.ts        ✅ Build config
│   ├── tailwind.config.js    ✅ Styling config
│   └── .env                  ✅ Environment vars
├── docker-compose.yml         ✅ Orchestration
├── Makefile                   ✅ Dev commands
├── README.md                  ✅ Documentation
├── SETUP.md                   ✅ Setup guide
└── QUICKSTART.md             ✅ Quick start
```

### Phase 2: Core Development 🔨 IN PROGRESS

**Priority 1: Database Models & Auth** (NEXT)
- [ ] Create User model (Entra-ready)
- [ ] Create Client model
- [ ] Create Project model
- [ ] Create SOW & SOWLine models
- [ ] Create Employee model
- [ ] Create Assignment model
- [ ] Create TimesheetEntry model
- [ ] Create ClientAccountManager model
- [ ] Generate initial Alembic migration
- [ ] Run migration to create tables
- [ ] Build auth provider interface
- [ ] Implement dev stub auth
- [ ] Create Entra skeleton (TODOs only)
- [ ] Implement `get_current_user()` dependency

**Priority 2: Schemas & Validation**
- [ ] Create Pydantic request/response schemas
- [ ] Add validation rules
- [ ] Create enum types
- [ ] Add field validators

**Priority 3: Repository Layer**
- [ ] Build scope resolver (`accessible_client_ids()`)
- [ ] Create base repository with scoping
- [ ] Implement repositories for each model
- [ ] Add query helpers (current vs as-of)

**Priority 4: Service Layer**
- [ ] Assignment validation (overlap, delivery type mismatch)
- [ ] Timesheet validation (date in assignment range)
- [ ] SOW line amendment logic
- [ ] Consumption calculation service
- [ ] AM reassignment service
- [ ] Approval workflow logic

**Priority 5: API Endpoints**
- [ ] Clients CRUD + AM history + reassign
- [ ] Projects CRUD
- [ ] SOWs CRUD + document upload + activate
- [ ] SOW Lines CRUD + amend
- [ ] Employees CRUD
- [ ] Assignments CRUD
- [ ] Timesheets week grid + submit + approve
- [ ] Users CRUD (admin)
- [ ] Dashboard (role-shaped)
- [ ] Admin endpoints (AM coverage gaps)

**Priority 6: Tests**
- [ ] Auth scope tests (AM, VP, CEO)
- [ ] Assignment validation tests
- [ ] Timesheet validation tests
- [ ] SOW line versioning tests
- [ ] Consumption calculation tests
- [ ] AM handover atomicity tests
- [ ] Authorization suite (404 not 403, search filtering)

**Priority 7: Seed Data**
- [ ] Create seed script
- [ ] Seed users (Alice, Carol, Victor, Sarah, Raj, Mark)
- [ ] Seed clients (Acme, Globex, Initech)
- [ ] Seed AM mappings with June handover
- [ ] Seed projects and SOWs
- [ ] Seed employees
- [ ] Seed assignments
- [ ] Seed timesheet history (~8 weeks)

**Priority 8: Frontend Development**
- [ ] Build API client with types
- [ ] Implement user switcher (dev auth)
- [ ] Create layout and navigation
- [ ] Build Dashboard (role-shaped views)
- [ ] Build Clients list + detail
- [ ] Build Project detail with tabs
- [ ] Build SOW create/edit with line management
- [ ] Build Employees list
- [ ] Build Staffing (assignments) interface
- [ ] Build Timesheet weekly grid
- [ ] Build Approvals queue
- [ ] Build SOW consumption view
- [ ] Build Admin users interface

### Phase 3: Polish & Deploy (FUTURE)
- [ ] Error handling refinement
- [ ] Loading states
- [ ] Form validation UX
- [ ] Toast notifications
- [ ] Deployment configuration
- [ ] CI/CD pipeline
- [ ] Production environment setup

### Phase 4: Entra Integration (FUTURE)
- [ ] Implement Entra JWT validation
- [ ] MSAL frontend integration
- [ ] User provisioning on first login
- [ ] Role claim mapping
- [ ] Production-ready auth

### Phase 5: Invoicing (FUTURE)
- [ ] Invoice models
- [ ] Invoice generation from approved hours
- [ ] Invoice PDF generation
- [ ] Invoice status tracking
- [ ] Payment tracking

## 🔧 Tech Stack

**Backend**
- Python 3.12
- FastAPI 0.109
- SQLAlchemy 2.0
- Alembic 1.13
- Pydantic v2
- PostgreSQL 16
- Pytest

**Frontend**
- React 18
- TypeScript 5
- Vite
- React Router
- TanStack Query
- react-hook-form + zod
- Tailwind CSS

**Infrastructure**
- Docker & Docker Compose
- PostgreSQL in container
- Hot reload for development

## 📁 Key Files Reference

**Backend Core**
- `backend/app/main.py` - FastAPI application
- `backend/app/core/config.py` - Configuration
- `backend/app/core/database.py` - Database connection
- `backend/alembic/env.py` - Alembic environment
- `backend/requirements.txt` - Python dependencies

**Frontend Core**
- `frontend/src/main.tsx` - Application entry
- `frontend/src/App.tsx` - Root component
- `frontend/src/auth/AuthProvider.tsx` - Auth context
- `frontend/vite.config.ts` - Vite configuration
- `frontend/package.json` - Node dependencies

**Configuration**
- `docker-compose.yml` - Container orchestration
- `backend/.env` - Backend environment
- `frontend/.env` - Frontend environment
- `Makefile` - Development commands

**Documentation**
- `README.md` - Project overview
- `SETUP.md` - Setup guide
- `QUICKSTART.md` - Quick start guide
- `PROJECT-STATUS.md` - This file

## 🚀 How to Start Development

### 1. Start Services
```bash
docker compose up -d
```

### 2. Next Immediate Task: Create Models
Start by creating SQLAlchemy models in `backend/app/models/`:
- `user.py`
- `client.py`
- `project.py`
- `sow.py`
- `employee.py`
- `assignment.py`
- `timesheet.py`
- `client_account_manager.py`

### 3. Generate Migration
```bash
docker compose exec backend alembic revision --autogenerate -m "initial schema"
```

### 4. Run Migration
```bash
docker compose exec backend alembic upgrade head
```

### 5. Verify Database
```bash
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
```

## 📝 Development Notes

### Authentication Design
- **Phase 1**: Dev stub using `X-Dev-User-Id` header
- **Single point of entry**: All auth through `get_current_user()` dependency
- **Entra-ready structure**: `users.entra_object_id` field exists from day one
- **Future swap**: Only the auth module changes for Entra, no refactoring

### Authorization Architecture
- **Client scoping**: All queries filtered through `accessible_client_ids()`
- **Role hierarchy**: AM → VP → CEO
- **Repository pattern**: No direct table access, everything through repositories
- **Out-of-scope**: Returns 404, not 403 (don't leak existence)

### Data Versioning
- **Time-bounded rows**: Assignments, SOW lines, AM mappings are never updated
- **History preservation**: End-date old + insert new = atomic handover
- **Two mapping queries**: `current_am_mapping()` for access, `am_mapping_as_of()` for attribution

### Key Validation Rules
- Assignment overlap: Same employee + same SOW line = error
- Delivery type mismatch: Warning, not block (confirm dialog)
- Timesheet date: Must fall in assignment validity range
- SOW line amendment: Blocked if already referenced, must use amend operation
- Rate line uniqueness: No duplicate (role + delivery type) in same SOW

### Testing Strategy
- **Auth suite**: AM can't see other AM's clients (404)
- **VP hierarchy**: Recursive reports_to query includes all downstream
- **Atomicity**: AM handover = end-date + insert in one transaction
- **Attribution**: As-of mapping joins on work_date for historical credit
- **Consumption math**: Known hours fixture → assert exact burn percentages

## 🎯 Success Criteria

### Phase 2 Complete When:
- [ ] All models created with proper relationships
- [ ] Initial migration successful
- [ ] Auth layer working with dev stub
- [ ] All CRUD endpoints functional with scoping
- [ ] Dashboard shows role-appropriate data
- [ ] Timesheet entry and approval workflow works
- [ ] Consumption tracking calculates correctly
- [ ] All authorization tests pass
- [ ] Seed data loads successfully
- [ ] Frontend connects to backend APIs

## 📞 Support & Resources

**Documentation**
- README.md for overview
- SETUP.md for detailed setup
- QUICKSTART.md for getting started
- Backend API docs at http://localhost:8000/docs

**Verification**
- Run `./verify-setup.sh` to check all files are present

**Troubleshooting**
- Check SETUP.md for common issues
- View logs: `docker compose logs -f`
- Restart services: `docker compose restart`

---

**Status**: ✅ Setup complete, ready for model development  
**Next Step**: Create database models in `backend/app/models/`
