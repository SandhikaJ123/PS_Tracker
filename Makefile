.PHONY: help dev stop clean migrate seed test test-backend test-frontend logs

help:
	@echo "Consumption Tracker - Development Commands"
	@echo ""
	@echo "  make dev              Start all services in development mode"
	@echo "  make stop             Stop all services"
	@echo "  make clean            Stop services and remove volumes"
	@echo "  make migrate          Run database migrations"
	@echo "  make seed             Seed the database with sample data"
	@echo "  make test             Run all tests"
	@echo "  make test-backend     Run backend tests only"
	@echo "  make test-frontend    Run frontend tests only"
	@echo "  make logs             Tail logs from all services"
	@echo "  make logs-backend     Tail backend logs"
	@echo "  make logs-frontend    Tail frontend logs"

dev:
	docker compose up -d
	@echo ""
	@echo "Services started!"
	@echo "  Frontend: http://localhost:5173"
	@echo "  Backend:  http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"
	@echo ""
	@echo "Run 'make migrate' if this is your first time."

stop:
	docker compose down

clean:
	docker compose down -v
	@echo "All services stopped and volumes removed."

migrate:
	docker compose exec backend alembic upgrade head
	@echo "Database migrations complete."

seed:
	docker compose exec backend python -m app.seed
	@echo "Database seeded with sample data."

test:
	@echo "Running backend tests..."
	docker compose exec backend pytest
	@echo ""
	@echo "Running frontend tests..."
	docker compose exec frontend npm test

test-backend:
	docker compose exec backend pytest -v

test-frontend:
	docker compose exec frontend npm test

logs:
	docker compose logs -f

logs-backend:
	docker compose logs -f backend

logs-frontend:
	docker compose logs -f frontend

# Development helpers
shell-backend:
	docker compose exec backend bash

shell-frontend:
	docker compose exec frontend sh

shell-db:
	docker compose exec postgres psql -U consumption_user -d consumption_db

# Database helpers
db-reset: clean dev migrate seed
	@echo "Database reset complete."

migration-create:
	@read -p "Enter migration message: " msg; \
	docker compose exec backend alembic revision --autogenerate -m "$$msg"
