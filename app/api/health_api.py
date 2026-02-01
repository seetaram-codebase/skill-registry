"""Health check and status endpoints."""

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.models.skill_models import HealthCheckResponse
from app.database.s3_client import S3Client
from app.database.dynamodb_client import DynamoDBClient
from app.settings import load_settings
from app.utils.exceptions import S3Error, DynamoDBError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Check API and service health."""
    try:
        settings = load_settings()

        # Check S3
        s3_status = "unknown"
        try:
            s3_client = S3Client(settings)
            await s3_client.ensure_bucket_exists()
            s3_status = "healthy"
        except S3Error as e:
            logger.warning(f"S3 health check failed: {e}")
            s3_status = "unhealthy"
        except Exception as e:
            logger.warning(f"S3 health check error: {e}")
            s3_status = "error"

        # Check DynamoDB
        dynamodb_status = "unknown"
        try:
            dynamodb_client = DynamoDBClient(settings)
            await dynamodb_client.ensure_table_exists()
            dynamodb_status = "healthy"
        except DynamoDBError as e:
            logger.warning(f"DynamoDB health check failed: {e}")
            dynamodb_status = "unhealthy"
        except Exception as e:
            logger.warning(f"DynamoDB health check error: {e}")
            dynamodb_status = "error"

        # Overall status
        overall_status = "healthy"
        if s3_status == "unhealthy" or dynamodb_status == "unhealthy":
            overall_status = "degraded"
        elif s3_status == "error" or dynamodb_status == "error":
            overall_status = "unhealthy"

        return HealthCheckResponse(
            status=overall_status,
            timestamp=datetime.utcnow(),
            version="1.0.0",
            services={
                "s3": s3_status,
                "dynamodb": dynamodb_status,
            },
        )

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")
