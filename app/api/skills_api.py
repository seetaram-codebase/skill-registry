"""Skill management REST API endpoints."""

import json
import logging
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Query, Depends, Body, Form
from fastapi.responses import FileResponse

from app.services.skill_manager import SkillManager
from app.models.skill_models import (
    SkillMetadataRequest,
    SkillMetadataResponse,
    SkillVersionResponse,
    SkillListResponse,
    CreateSkillResponse,
    UpdateSkillResponse,
    DeleteSkillResponse,
    ErrorResponse,
)
from app.utils.exceptions import (
    SkillError,
    SkillNotFoundError,
    SkillAlreadyExistsError,
    InvalidSkillStructureError,
    SkillUploadError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/skills", tags=["skills"])


def get_skill_manager() -> SkillManager:
    """Dependency injection for SkillManager."""
    from app.database.s3_client import S3Client
    from app.database.dynamodb_client import DynamoDBClient
    from app.settings import load_settings

    settings = load_settings()
    s3_client = S3Client(settings)
    dynamodb_client = DynamoDBClient(settings)

    return SkillManager(
        s3_client,
        dynamodb_client,
        max_file_size_bytes=settings.max_skill_file_size,
    )


@router.post(
    "/create",
    response_model=CreateSkillResponse,
    status_code=201,
    responses={400: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def create_skill(
    request: Optional[str] = Form(None),
    file: UploadFile = File(None),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """
    Create a new skill.

    Can accept either:
    1. JSON metadata (multipart/form-data with 'request' field)
    2. ZIP file with SKILL.md (multipart/form-data with 'file' field)
    3. Both JSON + ZIP (multipart/form-data, JSON takes precedence for metadata)
    """
    try:
        # Parse request JSON string if provided
        request_data = None
        if request is not None:
            try:
                request_dict = json.loads(request)
                request_data = SkillMetadataRequest(**request_dict)
            except json.JSONDecodeError as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid JSON in request field: {str(e)}"
                )
            except ValueError as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid request data: {str(e)}"
                )

        # If ZIP file is provided, upload it instead
        if file is not None:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
                content = await file.read()
                tmp.write(content)
                tmp_path = Path(tmp.name)

            try:
                result = await skill_manager.upload_skill(tmp_path)
                return result
            finally:
                tmp_path.unlink()

        # Otherwise, create from JSON metadata
        if request_data is None:
            raise HTTPException(
                status_code=400,
                detail="Either JSON metadata or ZIP file is required"
            )

        result = await skill_manager.create_skill(request_data.model_dump())
        return result

    except SkillAlreadyExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except InvalidSkillStructureError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except SkillUploadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post(
    "/upload",
    response_model=CreateSkillResponse,
    status_code=201,
    responses={400: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def upload_skill(
    file: UploadFile = File(...),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Upload skill from ZIP file."""
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = Path(tmp.name)

        try:
            result = await skill_manager.upload_skill(tmp_path)
            return result

        finally:
            # Clean up temp file
            tmp_path.unlink()

    except InvalidSkillStructureError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except SkillAlreadyExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except SkillUploadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error uploading skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/list",
    response_model=SkillListResponse,
    responses={500: {"model": ErrorResponse}},
)
async def list_skills(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: str = Query("active"),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """List all skills with pagination."""
    try:
        result = await skill_manager.list_skills(page, page_size, status)
        return SkillListResponse(**result)

    except Exception as e:
        logger.error(f"Error listing skills: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{skill_name}",
    response_model=SkillMetadataResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_skill(
    skill_name: str,
    version: Optional[str] = Query(None),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Get skill metadata."""
    try:
        skill = await skill_manager.get_skill(skill_name, version)
        return SkillMetadataResponse(**skill)

    except SkillNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{skill_name}/versions",
    response_model=list,
    responses={404: {"model": ErrorResponse}},
)
async def get_skill_versions(
    skill_name: str,
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Get all versions of a skill."""
    try:
        versions = await skill_manager.get_skill_versions(skill_name)
        return [SkillVersionResponse(**v) for v in versions]

    except SkillNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting skill versions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.put(
    "/{skill_name}",
    response_model=UpdateSkillResponse,
    responses={404: {"model": ErrorResponse}, 400: {"model": ErrorResponse}},
)
async def update_skill(
    skill_name: str,
    version: str = Query(...),
    request: SkillMetadataRequest = None,
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Update skill metadata."""
    try:
        updates = request.model_dump(exclude_none=True) if request else {}
        result = await skill_manager.update_skill(skill_name, version, updates)
        return result

    except SkillNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidSkillStructureError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete(
    "/{skill_name}",
    response_model=DeleteSkillResponse,
    responses={404: {"model": ErrorResponse}},
)
async def delete_skill(
    skill_name: str,
    version: Optional[str] = Query(None),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Delete skill or skill version."""
    try:
        result = await skill_manager.delete_skill(skill_name, version)
        return result

    except SkillNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{skill_name}/download",
    responses={404: {"model": ErrorResponse}},
)
async def download_skill(
    skill_name: str,
    version: Optional[str] = Query(None),
    skill_manager: SkillManager = Depends(get_skill_manager),
):
    """Download skill as ZIP file."""
    try:
        zip_path = await skill_manager.download_skill(skill_name, version)

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"{skill_name}.zip",
        )

    except SkillNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error downloading skill: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
