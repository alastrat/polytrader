.PHONY: help install dev test lint format clean docker-up docker-down migrate shell

# Default target
help:
	@echo "Polymarket Trading Bot - Available commands:"
	@echo ""
	@echo "  Development:"
	@echo "    make install     - Install dependencies"
	@echo "    make dev         - Start development server"
	@echo "    make test        - Run tests"
	@echo "    make lint        - Run linters"
	@echo "    make format      - Format code"
	@echo ""
	@echo "  Docker:"
	@echo "    make docker-up   - Start all services"
	@echo "    make docker-down - Stop all services"
	@echo "    make docker-logs - View logs"
	@echo ""
	@echo "  Database:"
	@echo "    make migrate     - Run migrations"
	@echo "    make shell       - Open database shell"
	@echo ""
	@echo "  Celery:"
	@echo "    make worker      - Start Celery worker"
	@echo "    make beat        - Start Celery beat"
	@echo ""

# Install dependencies
install:
	poetry install

# Development server
dev:
	poetry run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
test:
	poetry run pytest tests/ -v --cov=src --cov-report=term-missing

# Run linters
lint:
	poetry run ruff check src/ tasks/
	poetry run mypy src/ --ignore-missing-imports

# Format code
format:
	poetry run black src/ tasks/ tests/
	poetry run ruff check --fix src/ tasks/

# Clean up
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Docker commands
docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-build:
	docker-compose build

docker-restart:
	docker-compose restart

# Database commands
migrate:
	poetry run alembic upgrade head

migrate-create:
	@read -p "Migration message: " msg; \
	poetry run alembic revision --autogenerate -m "$$msg"

shell:
	docker-compose exec db psql -U postgres -d polymarket_bot

# Celery commands
worker:
	poetry run celery -A tasks.celery_app worker --loglevel=info

beat:
	poetry run celery -A tasks.celery_app beat --loglevel=info

flower:
	poetry run celery -A tasks.celery_app flower --port=5555

# Redis CLI
redis-cli:
	docker-compose exec redis redis-cli

# Initialize everything
init: install docker-up migrate
	@echo "Initialization complete!"

# Full cleanup and restart
reset: docker-down clean docker-up migrate
	@echo "Reset complete!"
