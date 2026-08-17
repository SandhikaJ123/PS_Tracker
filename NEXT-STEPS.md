# Next Steps - Ready to Start Services

## ✅ What's Complete

- [x] Project structure created
- [x] Docker configuration ready
- [x] Database models created (8 models)
- [x] Python virtual environment set up
- [x] All dependencies installed
- [x] Models imported in Alembic

## 🚀 How to Start

### Option 1: Automated Script (Recommended)

**Windows:**
1. Open Docker Desktop and wait for it to start
2. Double-click `docker-commands.bat`
3. The script will:
   - Check Docker is running
   - Start all services
   - Generate migration
   - Apply migration
   - Verify database tables

**Git Bash/Linux:**
1. Start Docker Desktop
2. Run:
   ```bash
   chmod +x docker-commands.sh
   ./docker-commands.sh
   ```

### Option 2: Manual Commands

1. **Start Docker Desktop** (wait for it to fully start)

2. **Start services:**
   ```bash
   docker compose up -d
   ```

3. **Wait 15 seconds** for services to initialize

4. **Generate migration:**
   ```bash
   docker compose exec backend alembic revision --autogenerate -m "initial schema"
   ```

5. **Apply migration:**
   ```bash
   docker compose exec backend alembic upgrade head
   ```

6. **Verify tables:**
   ```bash
   docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
   ```

## 📊 Expected Results

After running the commands, you should see:

### Tables Created (8 tables):
- `users` - Authentication and authorization
- `clients` - Customer organizations
- `projects` - Client engagements
- `sows` - Statements of work
- `sow_lines` - Rate lines within SOWs
- `employees` - Staff members
- `assignments` - Employee-to-SOW-line mappings
- `timesheet_entries` - Hours tracking
- `client_account_managers` - AM ownership history
- `alembic_version` - Migration tracking

### Access Points:
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs
- **Alternative Docs:** http://localhost:8000/redoc

## 🔍 Verify Everything Works

```bash
# Check services are running
docker compose ps

# View backend logs
docker compose logs backend

# View all logs
docker compose logs -f

# Check database connection
docker compose exec postgres psql -U consumption_user -d consumption_db -c "SELECT version();"

# See table structure
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\d users"
```

## 📝 After Setup Complete

Once the database is set up, the next phases are:

### Priority 2: Authentication Layer
- [ ] Create auth provider interface
- [ ] Implement dev stub (X-Dev-User-Id header)
- [ ] Create Entra skeleton (TODOs only)
- [ ] Build `get_current_user()` dependency
- [ ] Create scope resolver (`accessible_client_ids()`)

### Priority 3: Pydantic Schemas
- [ ] Request/Response schemas for all models
- [ ] Validation rules
- [ ] Enum types

### Priority 4: API Endpoints
- [ ] Clients CRUD + AM operations
- [ ] Projects CRUD
- [ ] SOWs CRUD + document upload
- [ ] Employees CRUD
- [ ] Assignments CRUD
- [ ] Timesheets weekly grid
- [ ] Users CRUD (admin)
- [ ] Dashboard (role-shaped)

### Priority 5: Seed Data
- [ ] Create seed script
- [ ] Sample users, clients, projects
- [ ] Historical data (~8 weeks)

## 🛠️ Troubleshooting

### Docker Not Running
```
Error: Cannot connect to Docker daemon
```
**Solution:** Start Docker Desktop application

### Port Already in Use
```
Error: port is already allocated
```
**Solution:** 
```bash
# Stop services
docker compose down

# Check what's using the port (Windows)
netstat -ano | findstr :8000
netstat -ano | findstr :5432

# Kill the process or change port in docker-compose.yml
```

### Migration Fails
```
Error: Target database is not up to date
```
**Solution:**
```bash
# Check current version
docker compose exec backend alembic current

# Downgrade if needed
docker compose exec backend alembic downgrade base

# Try again
docker compose exec backend alembic upgrade head
```

### Container Won't Start
```bash
# View error logs
docker compose logs backend

# Rebuild container
docker compose up -d --build backend

# Reset everything
docker compose down -v
docker compose up -d
```

## 📞 Need Help?

Check these files:
- `README.md` - Project overview
- `SETUP.md` - Detailed setup guide
- `QUICKSTART.md` - Quick start instructions
- `PROJECT-STATUS.md` - Current status

## 🎯 Current Status

**Phase:** Database Setup  
**Next Action:** Run `docker-commands.bat` (Windows) or `docker-commands.sh` (Linux/Mac)  
**Expected Time:** 2-3 minutes

Ready to go! 🚀
