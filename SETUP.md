# Setup Guide

Complete instructions for setting up the Custom Agent with Skills project for development and deployment.

## Prerequisites

- **Python 3.11+** - Check with `python --version`
- **Docker & Docker Compose** - For containerized development
- **Git** - For version control
- **AWS CLI** (optional) - For production AWS interactions

## Option 1: Docker Compose (Recommended for Development)

The fastest way to get everything running locally.

### Steps

1. **Clone and navigate to the project:**

```bash
cd custom-agent-with-skills
```

2. **Start all services:**

```bash
docker-compose up
```

This starts:
- FastAPI application on port 8000
- LocalStack (fake AWS) on port 4566
- S3 bucket and DynamoDB table initialization

3. **Verify it's working:**

```bash
curl http://localhost:8000/health
```

You should see:
```json
{
  "status": "healthy",
  "timestamp": "2026-02-01T..."
}
```

4. **Access the API docs:**

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Stopping Services

```bash
docker-compose down
```

To remove volumes (clears local data):
```bash
docker-compose down -v
```

---

## Option 2: Local Development Setup

For active development without Docker.

### 1. Create Virtual Environment

```bash
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -e .
```

This installs the package in editable mode with all dependencies from `pyproject.toml`.

For development dependencies (testing, linting):
```bash
pip install -e ".[dev]"
```

### 3. Start LocalStack

In a separate terminal:

```bash
docker run -p 4566:4566 \
  -e SERVICES=s3,dynamodb \
  localstack/localstack
```

Or using a prebuilt compose file:
```bash
docker-compose up localstack
```

### 4. Configure Environment

Create a `.env` file in the project root:

```env
# AWS/LocalStack
AWS_ENDPOINT_URL=http://localhost:4566
S3_BUCKET_NAME=skills
S3_REGION=us-east-1
DYNAMODB_TABLE_NAME=skills

# Application
LOG_LEVEL=INFO
HOST=0.0.0.0
PORT=8000
```

### 5. Run the Application

```bash
python -m app.main
```

Or with auto-reload (better for development):
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is now available at `http://localhost:8000`.

---

## Option 3: Production Deployment

For real AWS environments.

### Prerequisites

- AWS Account with appropriate permissions
- Credentials configured via AWS CLI or environment variables

### Steps

1. **Configure AWS credentials:**

```bash
aws configure
```

Or set environment variables:
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_DEFAULT_REGION=us-east-1
```

2. **Update environment variables:**

Create `.env.prod`:
```env
AWS_ENDPOINT_URL=  # Leave empty for real AWS
S3_BUCKET_NAME=your-production-bucket
DYNAMODB_TABLE_NAME=production-skills
LOG_LEVEL=WARNING
```

3. **Create S3 bucket and DynamoDB table:**

```bash
# S3
aws s3 mb s3://your-production-bucket --region us-east-1

# DynamoDB (create table manually in AWS Console or via AWS CLI)
aws dynamodb create-table \
  --table-name production-skills \
  --attribute-definitions AttributeName=skill_name,AttributeType=S \
  --key-schema AttributeName=skill_name,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

4. **Deploy application:**

Using a gunicorn WSGI server:
```bash
pip install gunicorn
gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker
```

Or containerize with Docker and deploy to ECS, Kubernetes, etc.

---

## Verification Checklist

After setup, verify everything works:

- [ ] API responds: `curl http://localhost:8000/health`
- [ ] S3 is accessible: `curl http://localhost:8000/health/s3`
- [ ] DynamoDB is accessible: `curl http://localhost:8000/health/dynamodb`
- [ ] Swagger docs load: Visit `/docs` in browser
- [ ] Can create a skill: `POST /skills` with test data
- [ ] Can list skills: `GET /skills`

---

## Running Tests

```bash
# All tests
pytest app/tests/

# With coverage
pytest app/tests/ --cov=app

# Specific test file
pytest app/tests/test_api.py

# Specific test
pytest app/tests/test_api.py::test_create_skill
```

Tests are configured in `pyproject.toml` under `[tool.pytest.ini_options]`.

---

## Troubleshooting

### Port Already in Use

If port 8000 or 4566 are already in use:

```bash
# Change port in docker-compose.yml or use:
docker-compose up -p 8001:8000

# Or for local dev:
uvicorn app.main:app --port 8001
```

### LocalStack Connection Issues

Make sure LocalStack is running and accessible:

```bash
docker logs localstack_container_name
curl http://localhost:4566/health
```

### AWS Credentials Not Found

Verify credentials are set:

```bash
echo $AWS_ACCESS_KEY_ID
aws sts get-caller-identity
```

### Database Issues

Clear and reinitialize:

```bash
docker-compose down -v
docker-compose up
```

This removes all data and starts fresh.

---

## Development Tools

### Code Quality

Format code:
```bash
ruff format app/
```

Lint code:
```bash
ruff check app/
```

Type checking:
```bash
mypy app/
```

### Database Inspection

View DynamoDB tables:
```bash
aws dynamodb list-tables --endpoint-url http://localhost:4566
aws dynamodb scan --table-name skills --endpoint-url http://localhost:4566
```

View S3 objects:
```bash
aws s3 ls s3://skills --endpoint-url http://localhost:4566
```

---

## Next Steps

- Read the main [README.md](README.md) for project overview
- Check `app/` directory structure for code organization
- Review `pyproject.toml` for dependencies and configuration
- Start creating and managing skills via the API

Happy coding!
