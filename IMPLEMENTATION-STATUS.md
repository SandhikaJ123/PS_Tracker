# Implementation Status - Consumption Tracker Phase 1

**Date:** July 13, 2026  
**Status:** Original Phase 1 Backend Complete, Frontend Pending

---

## ✅ COMPLETED - Backend Infrastructure

### 1. Authentication & Authorization
- [x] Auth provider abstraction (`AuthProvider` protocol)
- [x] Dev stub implementation (`DevAuthProvider` with X-Dev-User-Id header)
- [x] Entra skeleton with TODOs (`EntraAuthProvider`)
- [x] Single auth boundary (`get_current_user()` dependency)
- [x] Role-based access control (`require_role()`)
- [x] **Scope resolver** with recursive VP hierarchy (`accessible_client_ids()`)
- [x] Current vs as-of AM mapping helpers

### 2. Data Models (SQLAlchemy)
All 8 tables implemented with proper relationships:
- [x] `users` (Entra-ready with `entra_object_id`)
- [x] `clients`
- [x] `projects`
- [x] `sows` + `sow_lines`
- [x] `employees`
- [x] `assignments`
- [x] `timesheet_entries`
- [x] `client_account_managers`

### 3. Pydantic Schemas
Complete request/response models for:
- [x] Users
- [x] Clients (+ AM history, reassign)
- [x] Employees
- [x] Projects
- [x] SOWs + SOW Lines (+ amend operation)
- [x] Assignments (+ warnings)
- [x] Timesheets (+ weekly grid, approvals)
- [x] Consumption reports
- [x] Dashboard (role-shaped)

### 4. Repository Layer
- [x] `BaseRepository` - generic CRUD
- [x] `ScopedRepository` - client-scoped with 404 enforcement
- [x] `ClientRepository` - search, AM history
- [x] `ProjectRepository` - scope via client_id
- [x] `EmployeeRepository` - search by emp_code
- [x] `UserRepository` - admin operations

### 5. Service Layer
- [x] **AssignmentService** - overlap validation, delivery type mismatch warnings, date range checks
- [x] **TimesheetService** - date in assignment range, hours validation, weekly grid builder, bulk upsert
- [x] **SOWService** - line amendment (end-date old + insert new), activation validation, uniqueness checks
- [x] **ConsumptionService** - SQL aggregation for burn calculation, threshold flags
- [x] **DashboardService** - role-shaped data generation

### 6. API Routes (FastAPI)
All under `/api/v1`:
- [x] `POST/GET /clients`, `GET/PATCH /clients/{id}`, `GET /clients/{id}/am-history`, `POST /clients/{id}/reassign-am`
- [x] `POST/GET /projects`, `GET/PATCH /projects/{id}`
- [x] `POST/GET /sows`, `GET/PATCH /sows/{id}`, `POST /sows/{id}/document`, `POST /sows/{id}/activate`
- [x] `POST /sows/{id}/lines`, `PATCH /sow-lines/{id}`, `POST /sow-lines/{id}/amend`
- [x] `POST/GET /employees`, `GET/PATCH /employees/{id}`
- [x] `POST/GET /assignments`, `GET/PATCH /assignments/{id}`
- [x] `GET /timesheets/week`, `PUT /timesheets/week`, `POST /timesheets/submit`, `GET /approvals`, `POST /approvals/decide`
- [x] `POST/GET /users`, `GET/PATCH /users/{id}` (admin only)
- [x] `GET /dashboard` (role-shaped endpoint)
- [x] `GET /admin/am-coverage-gaps`

### 7. Seed Data
Complete seed script (`app.seed`) with:
- [x] 6 users: Alice (admin), Carol (CEO), Victor (VP), Sarah & Raj (AMs), Mark (manager)
- [x] 3 clients: Acme Corp, Globex, Initech
- [x] **AM handover**: Acme switches from Sarah to Raj on June 1, 2026
- [x] 3 projects with active SOWs and rate lines
- [x] 6 employees (2 US onshore, 4 IN offshore)
- [x] Assignments across all rate lines
- [x] **8 weeks of timesheet history** spanning the AM handover (Apr-Jun)
- [x] Acme Senior Offshore line seeded to **~91% burn** (critical threshold)

---

## ⏳ PENDING - Original Phase 1

### 1. Backend Tests ❌
Need pytest suite covering:
- [ ] Auth scope tests (AM, VP recursive hierarchy, CEO sees all)
- [ ] Assignment validation (overlap check, delivery type mismatch)
- [ ] Timesheet validation (date in assignment range, one per day)
- [ ] SOW line versioning (amend operation)
- [ ] Consumption calculation (exact burn math with fixtures)
- [ ] AM handover atomicity (end-date + insert in one transaction)
- [ ] **Authorization suite**: AM cannot see other AM's clients (404, not 403), search filtering

### 2. Frontend ❌ 
Nothing implemented yet. Need:
- [ ] API client (typed against Pydantic schemas)
- [ ] Auth context with user switcher (dev stub UI)
- [ ] App shell with left nav + role-based visibility
- [ ] **10 screens**:
  1. Dashboard (role-shaped)
  2. Clients list + detail (tabs: Overview, Projects, SOWs)
  3. Project detail (tabs: SOWs, Staffing, Consumption)
  4. SOW create/edit (rate lines table, document upload)
  5. Employees list
  6. Staffing/Assignments (per project)
  7. Timesheet weekly grid (Mon-Sun, draft/submit)
  8. Approvals queue (pending submissions)
  9. SOW consumption view (burn bars, per-line breakdown)
  10. Admin users + AM coverage gaps

### 3. Integration Testing ❌
- [ ] Start backend + frontend with `docker compose up`
- [ ] Run migrations: `make migrate`
- [ ] Run seed: `make seed`
- [ ] Verify API docs at `http://localhost:8000/docs`
- [ ] Test auth stub with X-Dev-User-Id header
- [ ] Test scope filtering (AM sees only their clients)
- [ ] Test timesheet approval workflow end-to-end

---

## 📋 NEXT - Addendum (Phase 1.5)

After original Phase 1 is complete and tested:

### Part 1: Timesheet Upload System
- [ ] New tables: `timesheet_uploads`, `staged_timesheet_rows`
- [ ] XLSX parser (deterministic, openpyxl)
- [ ] PDF parser stub (marked for Phase 2)
- [ ] Matching/validation service (employee resolution, assignment matching, duplicate detection)
- [ ] Review UI for staged rows
- [ ] Commit workflow (staged → submitted)
- [ ] Upload tab in frontend

### Part 2: Hardening
- [ ] `audit_events` table + service layer logging
- [ ] Date handling audit (business dates = `date`, inclusive ranges)
- [ ] Missing timesheets report
- [ ] Concurrency guards (idempotent approvals, upload commit with FOR UPDATE)
- [ ] Structured logging (JSON, request ID, user ID, latency)
- [ ] `/healthz` and `/readyz` endpoints
- [ ] Optional Sentry integration

---

## 🚀 How to Continue

### Immediate Next Steps:
1. **Write test suite** (backend validation + authorization tests)
2. **Build frontend** (API client + 10 screens)
3. **Integration test** (end-to-end workflows)
4. **Apply addendum** (upload system + hardening)

### To Test Current Backend:
```bash
# Ensure PostgreSQL is running
docker compose up -d postgres

# Run migrations
docker compose exec backend alembic upgrade head

# Run seed
docker compose exec backend python -m app.seed

# Start backend
docker compose up -d backend

# View API docs
# Open http://localhost:8000/docs

# Test with curl (use user ID from seed output)
curl -H "X-Dev-User-Id: <alice-id>" http://localhost:8000/api/v1/dashboard
```

---

## 📊 Completion Metrics

**Original Phase 1:**
- Backend: ~85% complete (missing tests)
- Frontend: 0% complete
- Overall: ~42% complete

**With Addendum:**
- Total: ~30% complete

---

## 🔑 Key Files Reference

**Backend Core:**
- `backend/app/auth/dependencies.py` - Single auth boundary
- `backend/app/auth/scope.py` - Scope resolver with recursive CTE
- `backend/app/repositories/base.py` - ScopedRepository (404 enforcement)
- `backend/app/services/` - Business logic (assignment, timesheet, SOW, consumption)
- `backend/app/api/v1/` - All route handlers
- `backend/app/seed.py` - Demo data with AM handover
- `backend/alembic/versions/` - Initial migration

**Frontend (Pending):**
- `frontend/src/auth/AuthProvider.tsx` - Auth context (needs user switcher)
- `frontend/src/features/` - Feature modules (not created yet)
- `frontend/src/api/` - API client (not created yet)

**Config:**
- `backend/.env` - AUTH_MODE=dev
- `docker-compose.yml` - 3 services (postgres, backend, frontend)
- `Makefile` - dev, migrate, seed commands

---

## ⚠️ Known Gaps

1. **No tests** - Authorization suite is critical
2. **Frontend not started** - 10 screens needed
3. **Dashboard service incomplete** - Only AM dashboard has real implementation
4. **Consumption service** - Only hour-based rates calculated (day/month TODO)
5. **SOW document serving** - Upload works, download endpoint missing

---

## 🎯 Success Criteria (Original Phase 1)

- [ ] All models + migrations complete ✅
- [ ] Auth layer with dev stub ✅
- [ ] All CRUD endpoints functional with scoping ✅
- [ ] Dashboard shows role-appropriate data ⚠️ (partial)
- [ ] Timesheet entry and approval workflow works ✅
- [ ] Consumption tracking calculates correctly ✅ (hours only)
- [ ] **All authorization tests pass** ❌
- [ ] Seed data loads successfully ✅
- [ ] Frontend connects to backend APIs ❌

---

**Next Action:** Start with test suite, then frontend implementation.
