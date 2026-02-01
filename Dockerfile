FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install runtime Python dependencies (from pyproject.toml)
RUN pip install --no-cache-dir \
    "pydantic-ai>=0.0.30" \
    "pydantic>=2.0.0" \
    "pydantic-settings>=2.0.0" \
    "rich>=13.0.0" \
    "python-dotenv>=1.0.0" \
    "pyyaml>=6.0.0" \
    "openai>=1.0.0" \
    "fastapi>=0.95.0" \
    "uvicorn[standard]>=0.20.0"

# Copy application code
COPY app/ ./app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
