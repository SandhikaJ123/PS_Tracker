#!/bin/bash

# Consumption Tracker - Docker Commands Script
# Run these commands after Docker Desktop is started

echo "==================================================="
echo "   Consumption Tracker - Docker Setup Commands"
echo "==================================================="
echo ""

# Check if Docker is running
echo "Step 1: Checking Docker status..."
if ! docker info > /dev/null 2>&1; then
    echo "❌ ERROR: Docker is not running!"
    echo "Please start Docker Desktop and run this script again."
    exit 1
fi
echo "✓ Docker is running"
echo ""

# Start services
echo "Step 2: Starting all services (PostgreSQL + Backend + Frontend)..."
docker compose up -d
echo ""

# Wait for services to be ready
echo "Step 3: Waiting for services to start (15 seconds)..."
sleep 15
echo ""

# Check services status
echo "Step 4: Checking services status..."
docker compose ps
echo ""

# Generate migration from models
echo "Step 5: Generating initial database migration from models..."
docker compose exec backend alembic revision --autogenerate -m "initial schema"
echo ""

# Apply migration
echo "Step 6: Applying migration to database..."
docker compose exec backend alembic upgrade head
echo ""

# Verify tables created
echo "Step 7: Verifying tables were created..."
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
echo ""

# Show migration history
echo "Step 8: Showing migration history..."
docker compose exec backend alembic current
echo ""

echo "==================================================="
echo "   ✓ Setup Complete!"
echo "==================================================="
echo ""
echo "Services are now running:"
echo "  • Frontend:  http://localhost:5173"
echo "  • Backend:   http://localhost:8000"
echo "  • API Docs:  http://localhost:8000/docs"
echo ""
echo "Useful commands:"
echo "  docker compose logs -f          # View all logs"
echo "  docker compose logs -f backend  # View backend logs"
echo "  docker compose down             # Stop services"
echo "  docker compose restart          # Restart services"
echo ""
