# Creative Forge Makefile
# Use environment variables for port configuration
BACKEND_PORT ?= 57988
FRONTEND_PORT ?= 5174

.PHONY: help install install-dev setup setup-dev lint format test run run-dev frontend-dev dev dev-file build docker-build clean stop kill-ports poetry-install poetry-add quickstart

help: ## Show this help message
	@echo "Creative Forge Development Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies using Poetry
	cd server && poetry install

install-dev: ## Install development dependencies using Poetry
	cd server && poetry install
	cd server && poetry add --group dev pytest pytest-asyncio black isort flake8 mypy

setup: ## Setup the project (install dependencies and setup database)
	cd server && poetry install
	cd server && poetry run python main.py --setup

setup-dev: ## Setup development environment
	cd server && poetry install
	cd server && poetry add --group dev pytest pytest-asyncio black isort flake8 mypy
	cd server && poetry run python main.py --setup

lint: ## Run linting checks
	cd server && poetry run flake8 .
	cd server && poetry run black --check .
	cd server && poetry run isort --check-only .

format: ## Format code
	cd server && poetry run black .
	cd server && poetry run isort .

test: ## Run tests
	cd server && poetry run pytest

run: ## Run production server
	cd server && poetry run python main.py

run-dev: ## Run development server
	cd server && poetry run python main.py --port 57988

frontend-dev: ## Start frontend development server
	cd react && FRONTEND_PORT=$(FRONTEND_PORT) BACKEND_PORT=$(BACKEND_PORT) npm run dev

dev: ## Start both backend and frontend in development mode with logs in terminal
	@echo "🚀 Starting Creative Forge in development mode..."
	@echo "Backend will run on port $(BACKEND_PORT)"
	@echo "Frontend will run on port $(FRONTEND_PORT)"
	@echo "Press Ctrl+C to stop both servers"
	@echo ""
	@echo "🔪 Killing any existing processes on ports $(BACKEND_PORT) and $(FRONTEND_PORT)..."
	@lsof -ti :$(BACKEND_PORT) | xargs kill -9 2>/dev/null || true
	@lsof -ti :$(FRONTEND_PORT) | xargs kill -9 2>/dev/null || true
	@echo "✅ Ports cleared! Starting fresh..."
	@echo ""
	@echo "🔧 Starting backend server with logs..."
	@trap 'echo "Stopping servers..."; exit' INT; \
	(cd server && poetry run uvicorn main:socket_app --reload --port $(BACKEND_PORT)) & \
	sleep 3 && \
	echo "🎨 Starting frontend server..." && \
	cd react && FRONTEND_PORT=$(FRONTEND_PORT) BACKEND_PORT=$(BACKEND_PORT) npm run dev

dev-file: ## Start both servers with backend logs to file (cleaner terminal)
	@echo "🚀 Starting Creative Forge with backend logs to file..."
	@echo "Backend will run on port $(BACKEND_PORT)"
	@echo "Frontend will run on port $(FRONTEND_PORT)"
	@echo "Press Ctrl+C to stop both servers"
	@echo ""
	@echo "🔪 Killing any existing processes on ports $(BACKEND_PORT) and $(FRONTEND_PORT)..."
	@lsof -ti :$(BACKEND_PORT) | xargs kill -9 2>/dev/null || true
	@lsof -ti :$(FRONTEND_PORT) | xargs kill -9 2>/dev/null || true
	@rm -f /tmp/creative-forge-backend.pid /tmp/creative-forge-backend.log
	@echo "✅ Ports cleared! Starting fresh..."
	@echo ""
	@echo "Starting backend server in background..."
	@cd server && poetry run uvicorn main:socket_app --reload --port $(BACKEND_PORT) > /tmp/creative-forge-backend.log 2>&1 & echo $$! > /tmp/creative-forge-backend.pid
	@sleep 3
	@echo "Starting frontend server..."
	@echo "Backend logs: tail -f /tmp/creative-forge-backend.log"
	@echo ""
	@trap 'echo "Stopping servers..."; kill `cat /tmp/creative-forge-backend.pid 2>/dev/null` 2>/dev/null || true; rm -f /tmp/creative-forge-backend.pid; exit' INT; \
	cd react && FRONTEND_PORT=$(FRONTEND_PORT) BACKEND_PORT=$(BACKEND_PORT) npm run dev

quickstart: ## Quick start both servers (backend in background) using Poetry
	@echo "Starting Creative Forge..."
	@echo "Backend: http://localhost:$(BACKEND_PORT)"
	@echo "Frontend: http://localhost:$(FRONTEND_PORT)"
	@echo "Installing dependencies with Poetry..."
	cd server && poetry install
	@echo "Starting backend server..."
	cd server && poetry run python3 main.py --port 57988 &
	@sleep 3
	@echo "Starting frontend server..."
	cd react && FRONTEND_PORT=$(FRONTEND_PORT) BACKEND_PORT=$(BACKEND_PORT) npm run dev

build: ## Build frontend for production
	cd react && npm run build

build-backend: ## Build backend
	cd server && poetry run python -m pyinstaller main.py --onefile

docker-build: ## Build Docker image
	docker build -t creative-forge .

clean: ## Clean build artifacts and temporary files
	@echo "Cleaning up background processes..."
	@kill `cat /tmp/creative-forge-backend.pid 2>/dev/null` 2>/dev/null || true
	@rm -f /tmp/creative-forge-backend.pid /tmp/creative-forge-backend.log
	cd server && poetry env remove --all || true
	cd react && rm -rf node_modules dist
	rm -rf server/__pycache__ server/*.pyc
	rm -rf server/build server/dist
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

stop: ## Stop background development servers
	@echo "Stopping background servers..."
	@kill `cat /tmp/creative-forge-backend.pid 2>/dev/null` 2>/dev/null || true
	@rm -f /tmp/creative-forge-backend.pid /tmp/creative-forge-backend.log
	@echo "Servers stopped"

kill-ports: ## Kill all processes on backend and frontend ports (force kill)
	@echo "🔪 Killing all processes on ports $(BACKEND_PORT) and $(FRONTEND_PORT)..."
	@lsof -ti :$(BACKEND_PORT) | xargs kill -9 2>/dev/null || true
	@lsof -ti :$(FRONTEND_PORT) | xargs kill -9 2>/dev/null || true
	@rm -f /tmp/creative-forge-backend.pid /tmp/creative-forge-backend.log
	@echo "✅ All ports cleared! Ready for 'make dev'"

poetry-install: ## Install dependencies using Poetry
	cd server && poetry install

poetry-add: ## Add a new dependency using Poetry
	@read -p "Enter package name: " package; \
	cd server && poetry add $$package

db-migrate: ## Run database migrations
	cd server && poetry run python -m alembic upgrade head

db-rollback: ## Rollback last database migration
	cd server && poetry run python -m alembic downgrade -1

db-reset: ## Reset database (WARNING: This will delete all data)
	@echo "WARNING: This will delete all data in the database!"
	@read -p "Are you sure? Type 'yes' to confirm: " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		cd server && rm -f user_data/localmanus.db && echo "Database reset complete"; \
	else \
		echo "Database reset cancelled"; \
	fi