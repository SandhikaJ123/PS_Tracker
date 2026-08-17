#!/bin/bash

# Consumption Tracker - Setup Verification Script

echo "🔍 Verifying Consumption Tracker Setup..."
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Track issues
issues=0

# Function to check file exists
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} Found: $1"
    else
        echo -e "${RED}✗${NC} Missing: $1"
        ((issues++))
    fi
}

# Function to check directory exists
check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✓${NC} Found: $1/"
    else
        echo -e "${RED}✗${NC} Missing: $1/"
        ((issues++))
    fi
}

echo "📦 Checking Project Structure..."
echo ""

# Root files
check_file "README.md"
check_file "SETUP.md"
check_file "docker-compose.yml"
check_file "Makefile"
check_file ".gitignore"

echo ""
echo "🐍 Checking Backend Structure..."
echo ""

# Backend directories
check_dir "backend"
check_dir "backend/app"
check_dir "backend/app/core"
check_dir "backend/app/models"
check_dir "backend/app/schemas"
check_dir "backend/app/services"
check_dir "backend/app/repositories"
check_dir "backend/app/api"
check_dir "backend/app/api/v1"
check_dir "backend/app/auth"
check_dir "backend/alembic"
check_dir "backend/alembic/versions"
check_dir "backend/tests"
check_dir "backend/storage/sows"

# Backend files
check_file "backend/requirements.txt"
check_file "backend/Dockerfile"
check_file "backend/.env"
check_file "backend/.env.example"
check_file "backend/alembic.ini"
check_file "backend/pytest.ini"
check_file "backend/app/main.py"
check_file "backend/app/core/config.py"
check_file "backend/app/core/database.py"
check_file "backend/alembic/env.py"
check_file "backend/tests/conftest.py"

echo ""
echo "⚛️  Checking Frontend Structure..."
echo ""

# Frontend directories
check_dir "frontend"
check_dir "frontend/src"
check_dir "frontend/src/auth"
check_dir "frontend/src/api"
check_dir "frontend/src/components"
check_dir "frontend/src/features"
check_dir "frontend/src/types"

# Frontend files
check_file "frontend/package.json"
check_file "frontend/tsconfig.json"
check_file "frontend/vite.config.ts"
check_file "frontend/tailwind.config.js"
check_file "frontend/Dockerfile.dev"
check_file "frontend/.env"
check_file "frontend/.env.example"
check_file "frontend/index.html"
check_file "frontend/src/main.tsx"
check_file "frontend/src/App.tsx"
check_file "frontend/src/index.css"
check_file "frontend/src/auth/AuthProvider.tsx"

echo ""
echo "🐳 Checking Docker & Prerequisites..."
echo ""

# Check Docker
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✓${NC} Docker is installed: $(docker --version)"
else
    echo -e "${RED}✗${NC} Docker is not installed"
    ((issues++))
fi

# Check Docker Compose
if command -v docker compose &> /dev/null; then
    echo -e "${GREEN}✓${NC} Docker Compose is available"
elif command -v docker-compose &> /dev/null; then
    echo -e "${YELLOW}⚠${NC} Using legacy docker-compose command"
else
    echo -e "${RED}✗${NC} Docker Compose is not available"
    ((issues++))
fi

# Check Node.js (optional for local dev)
if command -v node &> /dev/null; then
    echo -e "${GREEN}✓${NC} Node.js is installed: $(node --version)"
else
    echo -e "${YELLOW}⚠${NC} Node.js not found (optional, Docker will handle it)"
fi

# Check Python (optional for local dev)
if command -v python3 &> /dev/null; then
    echo -e "${GREEN}✓${NC} Python is installed: $(python3 --version)"
else
    echo -e "${YELLOW}⚠${NC} Python not found (optional, Docker will handle it)"
fi

# Check Make
if command -v make &> /dev/null; then
    echo -e "${GREEN}✓${NC} Make is installed"
else
    echo -e "${YELLOW}⚠${NC} Make not found (you can use docker compose commands directly)"
fi

echo ""
echo "📊 Verification Summary"
echo ""

if [ $issues -eq 0 ]; then
    echo -e "${GREEN}✓ Setup verification passed! All files and directories are in place.${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Start services: make dev (or docker compose up -d)"
    echo "  2. Once models are created: make migrate"
    echo "  3. Once seed script is ready: make seed"
    echo "  4. Access frontend: http://localhost:5173"
    echo "  5. Access backend API: http://localhost:8000/docs"
else
    echo -e "${RED}✗ Found $issues issue(s). Please review the output above.${NC}"
    exit 1
fi
