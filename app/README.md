# Skill Management FastAPI

REST API for Skill CRUD operations using FastAPI, S3, and DynamoDB.

## Features

- ✅ **Skill CRUD Operations** - Create, read, update, delete skills
- ✅ **Skill Versioning** - Track multiple versions of each skill
- ✅ **S3 Storage** - Store skill files in S3 with versioning
- ✅ **DynamoDB Metadata** - Fast metadata queries with DynamoDB
- ✅ **Skill Upload** - Upload skills as ZIP files
- ✅ **Skill Download** - Download skills as ZIP files
- ✅ **Health Checks** - Monitor S3 and DynamoDB availability
- ✅ **Local Development** - LocalStack for local S3/DynamoDB testing
- ✅ **API Documentation** - Swagger UI and ReDoc

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
# Start all services (FastAPI + LocalStack)
docker-compose up

# API will be available at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
# ReDoc at http://localhost:8000/redoc
```

### Option 2: Local Development

1. **Install dependencies:**

```bash
pip install -r app/requirements.txt
```

2. **Start LocalStack (in another terminal):**

```bash
docker run -p 4566:4566 -e SERVICES=s3,dynamodb localstack/localstack
```

3. **Run FastAPI:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### Skill Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/skills/create` | Create new skill |
| `POST` | `/api/skills/upload` | Upload skill ZIP |
| `GET` | `/api/skills/list` | List all skills |
| `GET` | `/api/skills/{name}` | Get skill metadata |
| `GET` | `/api/skills/{name}/versions` | Get all versions |
| `PUT` | `/api/skills/{name}` | Update skill |
| `DELETE` | `/api/skills/{name}` | Delete skill |
| `GET` | `/api/skills/{name}/download` | Download skill ZIP |

### Health & Info

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/` | API info |

## Usage Examples

### 1. Create a Skill

```bash
curl -X POST http://localhost:8000/api/skills/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "weather_skill",
    "description": "Get weather information",
    "author": "DevTeam",
    "version": "1.0.0",
    "status": "active"
  }'
```

### 2. Upload Skill from ZIP

```bash
curl -X POST http://localhost:8000/api/skills/upload \
  -F "file=@weather_skill.zip"
```

### 3. List All Skills

```bash
curl http://localhost:8000/api/skills/list?page=1&page_size=50
```

### 4. Get Skill Metadata

```bash
curl http://localhost:8000/api/skills/weather_skill
```

### 5. Get All Versions of a Skill

```bash
curl http://localhost:8000/api/skills/weather_skill/versions
```

### 6. Update Skill

```bash
curl -X PUT http://localhost:8000/api/skills/weather_skill?version=1.0.0 \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Updated description",
    "status": "active"
  }'
```

### 7. Download Skill

```bash
curl http://localhost:8000/api/skills/weather_skill/download \
  -o weather_skill.zip
```

### 8. Delete Skill

```bash
curl -X DELETE http://localhost:8000/api/skills/weather_skill
```

### 9. Health Check

```bash
curl http://localhost:8000/health
```

## Configuration

Configure via environment variables (see `.env` or `docker-compose.yml`):

### FastAPI Settings

```env
APP_ENV=development              # development or production
LOG_LEVEL=INFO                  # Logging level
API_TITLE=Skill Management API  # API title
API_VERSION=1.0.0               # API version
```

### S3 Configuration

```env
S3_PROVIDER=localstack          # aws or localstack
S3_BUCKET=enterprise-skills
S3_ENDPOINT_URL=http://localhost:4566  # Only for localstack
S3_REGION=us-east-1
S3_ACCESS_KEY=test              # Only for localstack
S3_SECRET_KEY=test              # Only for localstack
```

### DynamoDB Configuration

```env
DYNAMODB_PROVIDER=localstack    # aws or localstack
DYNAMODB_TABLE=skill-metadata
DYNAMODB_ENDPOINT_URL=http://localhost:4566  # Only for localstack
DYNAMODB_REGION=us-east-1
```

## Project Structure

```
app/
├── main.py                      # FastAPI app initialization
├── settings.py                  # Configuration
├── requirements.txt             # Dependencies
│
├── database/
│   ├── s3_client.py            # S3 operations
│   └── dynamodb_client.py       # DynamoDB operations
│
├── services/
│   └── skill_manager.py         # CRUD business logic
│
├── api/
│   ├── skills_api.py           # Skill endpoints
│   └── health_api.py           # Health check
│
├── models/
│   └── skill_models.py         # Pydantic schemas
│
└── utils/
    ├── exceptions.py           # Custom exceptions
    └── validators.py           # Validation logic
```

## Skill Structure

Skill ZIP files must contain:

```
skill-name.zip
├── SKILL.md (required)
│   ├── YAML frontmatter with metadata
│   └── Markdown documentation
├── references/ (optional)
│   ├── api_reference.md
│   ├── guide.md
│   └── ...
└── scripts/ (optional)
    ├── helper.py
    └── ...
```

### SKILL.md Format

```markdown
---
name: weather_skill
description: Get weather information for locations
version: 1.0.0
author: DevTeam
---

# Weather Skill

Detailed description...
```

Required frontmatter fields:
- `name` - Unique skill identifier (lowercase, numbers, underscores)
- `description` - Brief description
- `version` - Semantic version (X.Y.Z)
- `author` - Skill author

## Skill ZIP Template

Create a skill ZIP with this structure:

1. Create directory: `mkdir weather_skill`
2. Create SKILL.md with frontmatter
3. Add references (optional): `mkdir -p weather_skill/references`
4. Create ZIP: `zip -r weather_skill.zip weather_skill/`
5. Upload: `curl -X POST http://localhost:8000/api/skills/upload -F "file=@weather_skill.zip"`

## Development

### Running Tests

```bash
pytest app/ -v
```

### Code Quality

```bash
# Format
black app/

# Lint
ruff check app/

# Type check
mypy app/
```

## Troubleshooting

### LocalStack Connection Issues

Ensure LocalStack is running:

```bash
docker ps | grep localstack
```

If not running:

```bash
docker-compose up localstack
```

### DynamoDB Table Not Found

The table is created automatically on first run. Check logs:

```bash
docker-compose logs skill-api
```

### S3 Bucket Not Found

The bucket is created automatically on first run. Verify:

```bash
aws s3 ls --endpoint-url http://localhost:4566
```

## Production Deployment

For production, use AWS services:

1. Set environment variables:

```env
S3_PROVIDER=aws
DYNAMODB_PROVIDER=aws
```

2. Ensure AWS credentials are available (via IAM roles or .aws/credentials)

3. Deploy to ECS, Lambda, or EC2

## License

MIT

## Support

For issues, open an issue or contact the development team.
