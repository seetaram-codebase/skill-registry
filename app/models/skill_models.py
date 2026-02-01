"""Pydantic models for Skill Management API.

This module defines request and response schemas for the FastAPI skill
management endpoints, implementing Progressive Disclosure patterns.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ============================================================================
# Request Models
# ============================================================================


class SkillMetadataRequest(BaseModel):
    """Request model for creating or updating skill metadata."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Unique skill identifier (lowercase, alphanumeric + underscores)",
    )
    description: str = Field(
        ...,
        description="Brief description of the skill (1-2 sentences)",
    )
    version: str = Field(
        default="1.0.0",
        description="Semantic version (e.g., 1.0.0)",
    )
    author: str = Field(
        ...,
        description="Skill author name",
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Required packages/dependencies",
    )
    permissions: List[str] = Field(
        default_factory=list,
        description="Required permissions (e.g., file_read, api_access)",
    )
    status: str = Field(
        default="active",
        description="Skill status: active, beta, or deprecated",
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Tags for categorization (e.g., email, parsing, api)",
    )
    skill_id: Optional[str] = Field(
        None,
        description="Optional UUID (auto-generated if not provided)",
    )

    class Config:
        """Pydantic model configuration."""

        json_schema_extra = {
            "example": {
                "name": "email_parser",
                "description": "Extract emails from text documents",
                "version": "1.0.0",
                "author": "DevTeam",
                "dependencies": ["regex", "email-validator"],
                "permissions": ["file_read"],
                "tags": ["email", "parsing"],
                "status": "active",
            }
        }


# ============================================================================
# Response Models - Metadata
# ============================================================================


class SkillMetadataResponse(BaseModel):
    """Response model for skill metadata (Level 2: Full Details)."""

    skill_id: str = Field(
        ...,
        description="Unique UUID for skill organization",
    )
    skill_name: str = Field(
        ...,
        description="Skill name",
    )
    version: str = Field(
        ...,
        description="Semantic version",
    )
    description: str = Field(
        ...,
        description="Brief description",
    )
    author: str = Field(
        ...,
        description="Skill author",
    )
    status: str = Field(
        ...,
        description="Skill status (active, beta, deprecated)",
    )
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
    )
    updated_at: datetime = Field(
        ...,
        description="Last update timestamp",
    )
    s3_path: str = Field(
        ...,
        description="S3 path: skills/{skill_id}/v{version}/",
    )
    file_size_bytes: Optional[int] = Field(
        None,
        description="Total skill file size in bytes",
    )
    usage_count: int = Field(
        default=0,
        description="Number of times skill has been used",
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Required dependencies",
    )
    permissions: List[str] = Field(
        default_factory=list,
        description="Required permissions",
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Skill tags",
    )


class SkillVersionResponse(BaseModel):
    """Response model for skill version information."""

    skill_id: str = Field(
        ...,
        description="Unique UUID for skill",
    )
    version: str = Field(
        ...,
        description="Version number",
    )
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
    )
    updated_at: datetime = Field(
        ...,
        description="Last update timestamp",
    )
    author: str = Field(
        ...,
        description="Skill author",
    )
    status: str = Field(
        ...,
        description="Skill status",
    )
    file_size_bytes: Optional[int] = Field(
        None,
        description="File size in bytes",
    )


# ============================================================================
# Response Models - Collections
# ============================================================================


class SkillListResponse(BaseModel):
    """Response model for listing skills (Level 1: Quick Discovery)."""

    skills: List[SkillMetadataResponse] = Field(
        ...,
        description="List of skill metadata",
    )
    total_count: int = Field(
        ...,
        description="Total number of skills",
    )
    page: int = Field(
        ...,
        description="Current page number",
    )
    page_size: int = Field(
        ...,
        description="Items per page",
    )


# ============================================================================
# Response Models - Operations
# ============================================================================


class CreateSkillResponse(BaseModel):
    """Response model for creating a skill."""

    skill_id: str = Field(
        ...,
        description="Generated UUID for the skill",
    )
    skill_name: str = Field(
        ...,
        description="Skill name",
    )
    version: str = Field(
        ...,
        description="Skill version",
    )
    s3_path: str = Field(
        ...,
        description="S3 storage path",
    )
    message: str = Field(
        ...,
        description="Success message",
    )


class UpdateSkillResponse(BaseModel):
    """Response model for updating a skill."""

    skill_id: str = Field(
        ...,
        description="Skill UUID",
    )
    skill_name: str = Field(
        ...,
        description="Skill name",
    )
    version: str = Field(
        ...,
        description="Skill version",
    )
    message: str = Field(
        ...,
        description="Success message",
    )


class DeleteSkillResponse(BaseModel):
    """Response model for deleting a skill."""

    skill_id: str = Field(
        ...,
        description="Deleted skill UUID",
    )
    skill_name: str = Field(
        ...,
        description="Deleted skill name",
    )
    message: str = Field(
        ...,
        description="Success message",
    )


# ============================================================================
# Response Models - Errors
# ============================================================================


class ErrorResponse(BaseModel):
    """Response model for error responses."""

    error: str = Field(
        ...,
        description="Error type/code",
    )
    details: Optional[str] = Field(
        None,
        description="Detailed error message",
    )
    request_id: Optional[str] = Field(
        None,
        description="Request ID for tracking",
    )


# ============================================================================
# Response Models - System
# ============================================================================


class HealthCheckResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field(
        ...,
        description="Health status (healthy, degraded, unhealthy)",
    )
    timestamp: datetime = Field(
        ...,
        description="Check timestamp",
    )
    version: str = Field(
        ...,
        description="API version",
    )
    services: Dict[str, str] = Field(
        ...,
        description="Status of each service (S3, DynamoDB, etc.)",
    )
