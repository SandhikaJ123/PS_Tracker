# Consumption Tracker

Full-stack web application for tracking client SOWs, employee assignments, timesheets, and consumption against SOW caps.

## Tech Stack

- **Frontend:** React 18 + TypeScript, Vite, React Router, TanStack Query, react-hook-form, Tailwind CSS
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2
- **Database:** PostgreSQL 16

## Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for local frontend development)
- Python 3.12+ (for local backend development)
- Make (optional, for convenience commands)

## Quick Start

1. **Clone and navigate to the project:**
   ```bash
   cd PSTracker
   ```

2. **Start all services:**
   ```bash
   docker compose up -d
   ```

3. **Run database migrations:**
   ```bash
   make migrate
   ```

4. **Seed the database:**
   ```bash
   make seed
   ```

5. **Access the application:**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Development Commands

### Using Make

- `make dev` - Start all services in development mode
- `make migrate` - Run database migrations
- `make seed` - Seed the database with sample data
- `make test` - Run all tests (backend + frontend)
- `make test-backend` - Run backend tests only
- `make test-frontend` - Run frontend tests only
- `make clean` - Stop all services and remove volumes

### Manual Commands

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

#### Database Migrations
```bash
cd backend
alembic upgrade head
alembic revision --autogenerate -m "description"
```

## Project Structure

```
PSTracker/
├── backend/
│   ├── app/
│   │   ├── auth/           # Authentication layer
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   ├── repositories/   # Data access layer
│   │   ├── api/            # API routes
│   │   ├── core/           # Config, dependencies
│   │   └── main.py
│   ├── alembic/            # Database migrations
│   ├── tests/
│   ├── storage/            # File uploads
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── auth/           # Auth context
│   │   ├── features/       # Feature modules
│   │   ├── components/     # Shared components
│   │   ├── api/            # API client
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── Makefile
└── README.md
```

## Authentication (Phase 1 - Development Stub)

Currently uses a development auth stub with user switching via `X-Dev-User-Id` header. The frontend provides an "acting as" user switcher.

**Future:** Microsoft Entra ID integration is architected but not yet implemented. The auth layer is designed for zero-refactor swap when ready.

## User Roles

- **admin** - Full system access
- **ceo** - All clients, company-wide dashboard
- **vp** - Clients of reporting account managers
- **account_manager** - Assigned clients only
- **manager** - Projects they manage
- **employee** - Own timesheets only
- **finance** - Financial reporting access

## Seed Users

| Name  | Role              | Email                  | Password (dev) |
|-------|-------------------|------------------------|----------------|
| Alice | Admin             | alice@company.com      | dev            |
| Carol | CEO               | carol@company.com      | dev            |
| Victor| VP                | victor@company.com     | dev            |
| Sarah | Account Manager   | sarah@company.com      | dev            |
| Raj   | Account Manager   | raj@company.com        | dev            |
| Mark  | Manager           | mark@company.com       | dev            |

## Environment Variables

Create `.env` files in backend and frontend directories (see `.env.example` in each).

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

## Testing

### Backend Tests
- Authorization and scoping rules
- Assignment validation logic
- Timesheet constraints
- SOW line versioning
- Consumption calculations
- AM handover atomicity

### Frontend Tests
- Component rendering
- Form validation
- API integration
- Role-based UI visibility

## Out of Scope (Phase 1)

- Microsoft Entra ID integration (架構已備妥)
- Invoicing module
- Multi-currency conversion
- AI-powered SOW extraction
- Email notifications
- CSV imports
- Period locking

## Support

For issues or questions, contact the development team.
