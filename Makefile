# Park Safe Lightning Detection System Makefile

.PHONY: help install dev test clean docker-up docker-down docker-build

help:  ## Show this help message
	@echo "Park Safe Lightning Detection System"
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	pip install -r requirements.txt

dev:  ## Install development dependencies
	pip install -r requirements.txt
	pip install -e .

test:  ## Run tests
	pytest tests/ -v

test-cov:  ## Run tests with coverage
	pytest tests/ --cov=src --cov-report=html

lint:  ## Run linting
	black src/ tests/ --check
	isort src/ tests/ --check-only
	mypy src/

format:  ## Format code
	black src/ tests/
	isort src/ tests/

clean:  ## Clean up temporary files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

docker-build:  ## Build Docker image
	docker build -t parksafe-lightning .

docker-up:  ## Start services with Docker Compose
	docker-compose up -d

docker-down:  ## Stop Docker Compose services
	docker-compose down

docker-logs:  ## View Docker Compose logs
	docker-compose logs -f

run:  ## Run the application locally
	python main.py

run-dev:  ## Run development setup
	python scripts/setup_dev.py

test-alert:  ## Run alert test
	python scripts/test_alert.py

setup-env:  ## Set up environment file
	cp env.example .env
	@echo "Please edit .env with your configuration"

# Database operations
db-migrate:  ## Run database migrations
	@echo "Database migrations not yet implemented"

db-seed:  ## Seed database with sample data
	python scripts/setup_dev.py

# Monitoring
prometheus:  ## Start Prometheus (requires docker-compose)
	docker-compose up -d prometheus

grafana:  ## Start Grafana (requires docker-compose)
	docker-compose up -d grafana

# Development helpers
watch:  ## Watch for file changes and run tests
	@echo "File watching not yet implemented"

docs:  ## Generate documentation
	@echo "Documentation generation not yet implemented"
