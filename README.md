# Skill Registry

A framework-agnostic skill system for AI agents. Dynamically load, manage, and orchestrate agent skills with support for versioning and progressive disclosure.

## What is this?

This project provides a way to organize and manage agent capabilities as discrete "skills" - think of them like plugins or modules that an AI agent can learn about and use on-demand. Instead of hardcoding all agent capabilities upfront, skills are discovered and loaded progressively based on context and need.

## Core Features

- **Skill Management** - Create, update, delete, and version skills through a REST API
- **Progressive Disclosure** - Skills are revealed to agents gradually as needed
- **Cloud Storage** - Skills stored in S3 with metadata tracked in DynamoDB
- **Local Development** - Full setup with LocalStack for offline work
- **Versioning** - Track multiple versions of skills with full history
- **Easy Upload/Download** - ZIP-based skill packages for simple distribution

## Getting Started

**For detailed setup instructions, see [SETUP.md](SETUP.md).**

### Quick Start with Docker

```bash
docker-compose up
```

The API will be running at `http://localhost:8000`. Docs are available at `/docs` (Swagger) and `/redoc`.

### Local Development

```bash
# Install dependencies
pip install -e .

# Start LocalStack in background
docker run -p 4566:4566 -e SERVICES=s3,dynamodb localstack/localstack &

# Run the API
python -m app.main
```

**Dependencies:**
- Python 3.11+
- FastAPI & Uvicorn
- Pydantic for validation
- Boto3 for AWS integration

See [SETUP.md](SETUP.md) for comprehensive setup options including Docker Compose, local development, and production deployment.

## Project Structure

```
app/
├── api/              # REST endpoints (skills, health checks)
├── database/         # S3 and DynamoDB clients
├── models/           # Pydantic models for skills
├── services/         # Business logic (skill_manager)
├── utils/            # Validators, exceptions
├── settings.py       # Configuration
└── main.py          # FastAPI app setup
```

## API Overview

### Skill Operations

- `POST /skills` - Create a new skill
- `GET /skills` - List all skills
- `GET /skills/{skill_name}` - Get skill details
- `PUT /skills/{skill_name}` - Update skill
- `DELETE /skills/{skill_name}` - Delete skill
- `POST /skills/{skill_name}/upload` - Upload skill ZIP
- `GET /skills/{skill_name}/download` - Download skill ZIP

### Health Checks

- `GET /health` - Check API status
- `GET /health/s3` - Check S3 connectivity
- `GET /health/dynamodb` - Check DynamoDB connectivity

## Skill Structure

A skill is defined by:
- **Name** - Unique identifier
- **Description** - What the skill does
- **Version** - Semantic version
- **Code/Files** - Implementation files in a ZIP package
- **Metadata** - Tags, dependencies, parameters

Skills are uploaded as ZIP files and extracted into S3 for retrieval.

## Configuration

Settings are loaded from environment variables (with defaults):

```
S3_BUCKET_NAME=skills
S3_REGION=us-east-1
DYNAMODB_TABLE_NAME=skills
AWS_ENDPOINT_URL=http://localhost:4566  # LocalStack
LOG_LEVEL=INFO
```

See `app/settings.py` for all available options.

## Testing

```bash
pytest app/tests/
```

Tests include API endpoints, database operations, and skill validation logic.

## Why Progressive Disclosure?

AI agents don't need to know about every available skill upfront. By progressively disclosing skills based on:
- Current task context
- Agent capabilities
- User preferences
- Performance considerations

...we create more efficient, focused agents that can scale to hundreds of skills without cognitive overload.

## License

MIT
