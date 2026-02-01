.PHONY: help install dev localstack run test lint format clean docs health

help:
	@echo "Skill Management FastAPI - Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install      Install dependencies"
	@echo "  make dev          Setup development environment"
	@echo ""
	@echo "Running:"
	@echo "  make localstack   Start LocalStack (S3 + DynamoDB)"
	@echo "  make run          Run FastAPI server"
	@echo "  make run-docker   Run with Docker Compose"
	@echo ""
	@echo "Development:"
	@echo "  make test         Run tests"
	@echo "  make lint         Run linting checks"
	@echo "  make format       Format code"
	@echo "  make docs         Open API documentation"
	@echo "  make health       Check API health"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean        Clean up temporary files"

install:
	@echo "Installing dependencies..."
	pip install -r app/requirements.txt

dev:
	@echo "Setting up development environment..."
	pip install -r app/requirements.txt
	pip install pytest pytest-asyncio black ruff mypy click
	@echo "✓ Development environment ready"

localstack:
	@echo "Starting LocalStack..."
	docker run -p 4566:4566 \
		-e SERVICES=s3,dynamodb \
		-e DEBUG=1 \
		localstack/localstack:latest

run:
	@echo "Starting FastAPI server..."
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-docker:
	@echo "Starting with Docker Compose..."
	docker-compose up

test:
	@echo "Running tests..."
	pytest app/tests -v

test-cov:
	@echo "Running tests with coverage..."
	pytest app/tests -v --cov=app --cov-report=html

lint:
	@echo "Running linting checks..."
	ruff check app/
	mypy app/

format:
	@echo "Formatting code..."
	black app/
	ruff check app/ --fix

docs:
	@echo "Opening API documentation..."
	python -c "import webbrowser; webbrowser.open('http://localhost:8000/docs')"

health:
	@echo "Checking API health..."
	curl -s http://localhost:8000/health | python -m json.tool

clean:
	@echo "Cleaning up..."
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -r {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	rm -rf htmlcov/ build/ dist/ *.egg-info
	@echo "✓ Cleanup complete"

.DEFAULT_GOAL := help
