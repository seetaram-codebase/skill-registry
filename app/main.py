"""FastAPI application initialization."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.openapi.utils import get_openapi

from app.api import skills_api, health_api
from app.settings import load_settings

logger = logging.getLogger(__name__)


def configure_logging(log_level: str):
    """Configure application logging."""
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    logger.info("Starting Skill Management API...")
    try:
        settings = load_settings()
        from app.database.s3_client import S3Client
        from app.database.dynamodb_client import DynamoDBClient

        s3_client = S3Client(settings)
        await s3_client.ensure_bucket_exists()

        dynamodb_client = DynamoDBClient(settings)
        await dynamodb_client.ensure_table_exists()

        logger.info("✓ All services initialized successfully")
    except Exception as e:
        logger.error(f"✗ Startup failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down Skill Management API...")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = load_settings()

    # Configure logging
    configure_logging(settings.log_level)

    # Create app
    app = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        description="REST API for Skill CRUD operations",
        lifespan=lifespan,
    )

    # Add middleware
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(health_api.router)
    app.include_router(skills_api.router)

    # Custom OpenAPI schema
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title=settings.api_title,
            version=settings.api_version,
            description="REST API for Skill Management with CRUD operations",
            routes=app.routes,
        )

        openapi_schema["info"]["x-logo"] = {
            "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
        }

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi

    logger.info(f"FastAPI app created: {settings.api_title} v{settings.api_version}")

    return app


# Create app instance
app = create_app()


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Skill Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    settings = load_settings()
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development",
        log_level=settings.log_level.lower(),
    )
