"""FastAPI Skill Management Settings."""

from pathlib import Path
from typing import Literal, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings for FastAPI Skill API."""

    model_config = ConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    # Application Configuration
    app_env: str = Field(default="development", description="Application environment")
    log_level: str = Field(default="INFO", description="Logging level")
    api_title: str = Field(default="Skill Management API", description="API title")
    api_version: str = Field(default="1.0.0", description="API version")

    # Database - S3 Configuration
    s3_provider: Literal["aws", "localstack"] = Field(
        default="localstack",
        description="S3 provider (aws or localstack for local development)"
    )
    s3_bucket: str = Field(
        default="enterprise-skills",
        description="S3 bucket name for skill storage"
    )
    s3_endpoint_url: Optional[str] = Field(
        default="http://localhost:4566",
        description="S3 endpoint URL (for LocalStack)"
    )
    s3_region: str = Field(default="us-east-1", description="AWS region")
    s3_access_key: Optional[str] = Field(
        default="test",
        description="S3 access key (for LocalStack)"
    )
    s3_secret_key: Optional[str] = Field(
        default="test",
        description="S3 secret key (for LocalStack)"
    )

    # Database - DynamoDB Configuration
    dynamodb_provider: Literal["aws", "localstack"] = Field(
        default="localstack",
        description="DynamoDB provider (aws or localstack for local development)"
    )
    dynamodb_table: str = Field(
        default="skill-metadata",
        description="DynamoDB table name for skill metadata"
    )
    dynamodb_endpoint_url: Optional[str] = Field(
        default="http://localhost:4566",
        description="DynamoDB endpoint URL (for LocalStack)"
    )
    dynamodb_region: str = Field(default="us-east-1", description="AWS region")

    # Skills Configuration
    skills_dir: Path = Field(
        default=Path("skills"),
        description="Directory containing skill definitions"
    )

    # File Upload Configuration
    max_skill_file_size: int = Field(
        default=50 * 1024 * 1024,  # 50MB
        description="Maximum file size for skill uploads"
    )


def load_settings() -> Settings:
    """Load settings with proper error handling."""
    try:
        return Settings()
    except Exception as e:
        error_msg = f"Failed to load settings: {e}"
        raise ValueError(error_msg) from e
