# Consumption Tracker - Setup Guide

## Project Structure Created

```
PSTracker/
├── backend/                    # Python FastAPI backend
│   ├── app/
│   │   ├── api/v1/            # API routes (v1)
│   │   ├── auth/              # Authentication layer
│   │   ├── core/              # Config, database
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   ├── repositories/      # Data access layer
│   │   └── main.py            # FastAPI app
│   ├── alembic/               # Database migrations
│   │   ├── versions/          # Migration files
│   │   └── env.py             # Alembic environment
│   ├── tests/                 # Backend tests
│   │   └── conftest.py        # Pytest configuration
│   ├── storage/sows/          # SOW document uploads
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile            # Backend container
│   ├── alembic.ini           # Alembic config
│   └── .env                  # Environment variables
├── frontend/                  # React TypeScript frontend
│   ├── src/
│   │   ├── api/              # API client
│   │   ├── auth/             # Auth context/provider
│   │   ├── components/       # Shared components
│   │   ├── features/         # Feature modules
│   │   ├── types/            # TypeScript types
│   │   ├── App.tsx           # Root component
│   │   ├── main.tsx          # Entry point
│   │   └── index.css         # Global styles
│   ├── package.json          # Node dependencies
│   ├── vite.config.ts        # Vite configuration
│   ├── tsconfig.json         # TypeScript config
│   ├── tailwind.config.js    # Tailwind CSS config
│   ├── Dockerfile.dev        # Frontend dev container
│   └── .env                  # Frontend env vars
├── docker-compose.yml         # Multi-container orchestration
├── Makefile                   # Development commands
├── README.md                  # Project documentation
└── .gitignore                # Git ignore rules
```

## Next Steps

### 1. Verify Docker Installation

```bash
docker --version
docker compose version
```

### 2. Start Services

```bash
# Start all services (PostgreSQL, Backend, Frontend)
make dev

# Or manually:
docker compose up -d
```

### 3. Check Services Status

```bash
# View logs
make logs

# Check specific service
docker compose logs backend
docker compose logs frontend
docker compose logs postgres
```

### 4. Access Applications

Once running:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5432

### 5. Database Setup

After services are running, set up the database:

```bash
# Run migrations (after models are created)
make migrate

# Seed database with sample data (after seed script is created)
make seed
```

## Current Status

✅ **Completed:**
- Project folder structure
- Docker compose configuration with PostgreSQL, Backend, Frontend
- Backend: FastAPI skeleton with config, database connection, main app
- Backend: Alembic setup for migrations
- Backend: Test framework with pytest
- Frontend: React + TypeScript + Vite setup
- Frontend: TailwindCSS configuration
- Frontend: Auth provider skeleton
- Makefile with development commands
- Environment configuration files

🔄 **Next Phase:**
1. Create database models (SQLAlchemy)
2. Create initial Alembic migration
3. Build authentication layer (dev stub + Entra skeleton)
4. Create Pydantic schemas
5. Implement repositories and services
6. Build API routes
7. Create frontend components and pages
8. Write tests
9. Create seed data script

## Troubleshooting

### Port Already in Use

If ports 5432, 8000, or 5173 are in use:

```bash
# Stop services
make stop

# Or manually:
docker compose down

# Check what's using the port (Windows)
netstat -ano | findstr :5432
netstat -ano | findstr :8000
netstat -ano | findstr :5173
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker compose ps

# Connect to database directly
make shell-db

# Or manually:
docker compose exec postgres psql -U consumption_user -d consumption_db
```

### Backend Issues

```bash
# View backend logs
make logs-backend

# Access backend shell
make shell-backend

# Check Python dependencies
docker compose exec backend pip list
```

### Frontend Issues

```bash
# View frontend logs
make logs-frontend

# Access frontend shell
make shell-frontend

# Reinstall node modules
docker compose exec frontend npm install
```

## Development Workflow

1. **Make code changes** in `backend/` or `frontend/` directories
2. **Changes auto-reload** via volume mounts (hot reload enabled)
3. **Run tests** with `make test` or `make test-backend`
4. **Create migrations** when models change:
   ```bash
   make migration-create
   # Then enter migration description
   ```
5. **Reset database** if needed:
   ```bash
   make db-reset
   ```

## Environment Variables

### Backend (.env)
- `DATABASE_URL`: PostgreSQL connection string
- `AUTH_MODE`: Authentication mode (dev/entra)
- `SECRET_KEY`: JWT secret key
- `CORS_ORIGINS`: Allowed CORS origins

### Frontend (.env)
- `VITE_API_BASE_URL`: Backend API URL

## Tech Stack Reference

### Backend
- Python 3.12
- FastAPI (web framework)
- SQLAlchemy 2.0 (ORM)
- Alembic (migrations)
- Pydantic v2 (validation)
- PostgreSQL 16
- pytest (testing)

### Frontend
- React 18
- TypeScript 5
- Vite (build tool)
- React Router (routing)
- TanStack Query (server state)
- react-hook-form + zod (forms)
- Tailwind CSS (styling)

## Quick Commands Reference

```bash
make help              # Show all available commands
make dev              # Start all services
make stop             # Stop all services
make clean            # Stop and remove volumes
make migrate          # Run database migrations
make seed             # Seed database
make test             # Run all tests
make logs             # View all logs
make shell-backend    # Access backend shell
make shell-frontend   # Access frontend shell
make shell-db         # Access PostgreSQL shell
```

## Support

For issues during setup, check:
1. Docker is running
2. Ports 5432, 8000, 5173 are available
3. .env files are present in backend/ and frontend/
4. No syntax errors in configuration files

Ready to proceed with Phase 2: Building the core application!
