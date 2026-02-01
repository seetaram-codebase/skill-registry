"""Skill management service for CRUD operations."""

import json
import logging
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.database.dynamodb_client import DynamoDBClient
from app.database.s3_client import S3Client
from app.utils.exceptions import (
    InvalidSkillStructureError,
    SkillAlreadyExistsError,
    SkillNotFoundError,
    SkillUploadError,
)
from app.utils.validators import (
    parse_skill_frontmatter,
    validate_skill_name,
    validate_skill_version,
    validate_skill_zip,
)

logger = logging.getLogger(__name__)


class SkillManager:
    """Service for managing skill CRUD operations."""

    def __init__(
        self,
        s3_client: S3Client,
        dynamodb_client: DynamoDBClient,
        max_file_size_bytes: Optional[int] = None,
    ):
        """
        Initialize skill manager.

        Args:
            s3_client: S3 client instance
            dynamodb_client: DynamoDB client instance
            max_file_size_bytes: Maximum file size for uploads (default: 50MB)
        """
        self.s3 = s3_client
        self.db = dynamodb_client
        self.max_file_size_bytes = max_file_size_bytes or (50 * 1024 * 1024)  # 50MB default

    async def create_skill(self, skill_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new skill.

        Args:
            skill_data: Skill metadata and content

        Returns:
            Created skill information

        Raises:
            SkillAlreadyExistsError: If skill already exists
            InvalidSkillStructureError: If data is invalid
        """
        try:
            skill_name = skill_data.get("name")
            version = skill_data.get("version", "1.0.0")
            skill_id = skill_data.get("skill_id") or str(uuid.uuid4())

            # Validate
            validate_skill_name(skill_name)
            validate_skill_version(version)

            # Check if skill already exists (by name and version)
            existing = await self.db.get_skill(skill_name, version)
            if existing:
                raise SkillAlreadyExistsError(
                    f"Skill {skill_name}@{version} already exists"
                )

            # Create S3 path using skill_id for unique organization
            s3_path = f"skills/{skill_id}/v{version}/"

            # Create metadata
            metadata = {
                "name": skill_name,
                "version": version,
                "skill_id": skill_id,
                "description": skill_data.get("description", ""),
                "author": skill_data.get("author", "unknown"),
                "s3_path": s3_path,
                "status": skill_data.get("status", "active"),
                "created_at": datetime.utcnow().isoformat(),
                "file_size_bytes": 0,
                "usage_count": 0,
                "dependencies": skill_data.get("dependencies", []),
                "permissions": skill_data.get("permissions", []),
                "tags": skill_data.get("tags", []),
            }

            # Save to DynamoDB
            await self.db.put_skill(metadata)

            logger.info(f"Created skill: {skill_name}@{version} (ID: {skill_id})")

            return {
                "skill_id": skill_id,
                "skill_name": skill_name,
                "version": version,
                "s3_path": s3_path,
                "message": f"Skill {skill_name}@{version} created successfully",
            }

        except (SkillAlreadyExistsError, InvalidSkillStructureError):
            raise
        except Exception as e:
            logger.error(f"Error creating skill: {e}")
            raise SkillUploadError(f"Failed to create skill: {e}")

    async def upload_skill(self, zip_file_path: Path) -> Dict[str, Any]:
        """
        Upload skill from ZIP file.

        Args:
            zip_file_path: Path to skill ZIP file

        Returns:
            Uploaded skill information

        Raises:
            InvalidSkillStructureError: If ZIP structure is invalid
            SkillAlreadyExistsError: If skill already exists
            SkillUploadError: If upload fails
        """
        try:
            # Validate ZIP structure and size
            is_valid, metadata = validate_skill_zip(
                zip_file_path,
                max_file_size_bytes=self.max_file_size_bytes,
            )

            if not is_valid:
                raise InvalidSkillStructureError("ZIP structure validation failed")

            skill_name = metadata.get("name")
            version = metadata.get("version", "1.0.0")
            skill_id = metadata.get("skill_id") or str(uuid.uuid4())

            validate_skill_name(skill_name)
            validate_skill_version(version)

            # Check if skill already exists
            existing = await self.db.get_skill(skill_name, version)
            if existing:
                raise SkillAlreadyExistsError(
                    f"Skill {skill_name}@{version} already exists"
                )

            # Extract and upload to S3
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)

                # Extract ZIP
                with zipfile.ZipFile(zip_file_path, "r") as zip_ref:
                    zip_ref.extractall(temp_path)

                # Calculate size
                total_size = sum(f.stat().st_size for f in temp_path.rglob("*") if f.is_file())

                # Upload to S3 using skill_id for unique organization
                s3_path = f"skills/{skill_id}/v{version}/"
                await self.s3.upload_directory(temp_path, s3_path)

                # Save metadata to DynamoDB
                skill_metadata = {
                    "name": skill_name,
                    "version": version,
                    "skill_id": skill_id,
                    "description": metadata.get("description", ""),
                    "author": metadata.get("author", "unknown"),
                    "s3_path": s3_path,
                    "status": "active",
                    "created_at": datetime.utcnow().isoformat(),
                    "file_size_bytes": total_size,
                    "usage_count": 0,
                    "dependencies": metadata.get("dependencies", []),
                    "permissions": metadata.get("permissions", []),
                    "tags": metadata.get("tags", []),
                }

                await self.db.put_skill(skill_metadata)

            logger.info(f"Uploaded skill: {skill_name}@{version} (ID: {skill_id}), size: {total_size} bytes")

            return {
                "skill_id": skill_id,
                "skill_name": skill_name,
                "version": version,
                "s3_path": s3_path,
                "file_size_bytes": total_size,
                "message": f"Skill {skill_name}@{version} uploaded successfully",
            }

        except (InvalidSkillStructureError, SkillAlreadyExistsError):
            raise
        except Exception as e:
            logger.error(f"Error uploading skill: {e}")
            raise SkillUploadError(f"Failed to upload skill: {e}")

    async def get_skill(self, skill_name: str, version: Optional[str] = None) -> Dict[str, Any]:
        """
        Get skill metadata.

        Args:
            skill_name: Skill name
            version: Specific version (optional)

        Returns:
            Skill metadata

        Raises:
            SkillNotFoundError: If skill not found
        """
        try:
            validate_skill_name(skill_name)

            skill = await self.db.get_skill(skill_name, version)

            if not skill:
                raise SkillNotFoundError(
                    f"Skill {skill_name}" + (f"@{version}" if version else "") + " not found"
                )

            return skill

        except SkillNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error getting skill: {e}")
            raise

    async def list_skills(
        self,
        page: int = 1,
        page_size: int = 50,
        status: str = "active",
    ) -> Dict[str, Any]:
        """
        List skills with pagination.

        Args:
            page: Page number
            page_size: Items per page
            status: Filter by status

        Returns:
            List of skills with pagination info
        """
        try:
            result = await self.db.list_skills(page, page_size, status)
            return result

        except Exception as e:
            logger.error(f"Error listing skills: {e}")
            raise

    async def get_skill_versions(self, skill_name: str) -> List[Dict[str, Any]]:
        """
        Get all versions of a skill.

        Args:
            skill_name: Skill name

        Returns:
            List of skill versions

        Raises:
            SkillNotFoundError: If skill not found
        """
        try:
            validate_skill_name(skill_name)

            versions = await self.db.get_skill_versions(skill_name)

            if not versions:
                raise SkillNotFoundError(f"Skill {skill_name} not found")

            return versions

        except SkillNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error getting skill versions: {e}")
            raise

    async def update_skill(
        self,
        skill_name: str,
        version: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Update skill metadata.

        Args:
            skill_name: Skill name
            version: Skill version
            updates: Fields to update

        Returns:
            Updated skill information

        Raises:
            SkillNotFoundError: If skill not found
        """
        try:
            validate_skill_name(skill_name)
            validate_skill_version(version)

            # Check if skill exists
            existing = await self.db.get_skill(skill_name, version)
            if not existing:
                raise SkillNotFoundError(f"Skill {skill_name}@{version} not found")

            # Update in DynamoDB
            await self.db.update_skill(skill_name, version, updates)

            logger.info(f"Updated skill: {skill_name}@{version}")

            return {
                "skill_name": skill_name,
                "version": version,
                "message": f"Skill {skill_name}@{version} updated successfully",
            }

        except SkillNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error updating skill: {e}")
            raise

    async def delete_skill(self, skill_name: str, version: Optional[str] = None) -> Dict[str, Any]:
        """
        Delete skill or skill version.

        Args:
            skill_name: Skill name
            version: Specific version (optional)

        Returns:
            Deletion confirmation

        Raises:
            SkillNotFoundError: If skill not found
        """
        try:
            validate_skill_name(skill_name)

            if version:
                validate_skill_version(version)
                # Check if version exists
                skill = await self.db.get_skill(skill_name, version)
                if not skill:
                    raise SkillNotFoundError(f"Skill {skill_name}@{version} not found")

                # Delete from S3
                s3_path = skill.get("s3_path")
                if s3_path:
                    await self.s3.delete_directory(s3_path)

                # Delete from DynamoDB
                await self.db.delete_skill(skill_name, version)

                logger.info(f"Deleted skill version: {skill_name}@{version}")

            else:
                # Get all versions
                versions = await self.db.get_skill_versions(skill_name)
                if not versions:
                    raise SkillNotFoundError(f"Skill {skill_name} not found")

                # Delete all versions from S3 and DynamoDB
                for v in versions:
                    s3_path = v.get("s3_path")
                    if s3_path:
                        await self.s3.delete_directory(s3_path)

                await self.db.delete_skill(skill_name)

                logger.info(f"Deleted all versions of skill: {skill_name}")

            return {
                "skill_name": skill_name,
                "message": f"Skill {skill_name}" + (f"@{version}" if version else "") + " deleted successfully",
            }

        except SkillNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error deleting skill: {e}")
            raise

    async def download_skill(
        self,
        skill_name: str,
        version: Optional[str] = None,
    ) -> Path:
        """
        Download skill as ZIP file.

        Args:
            skill_name: Skill name
            version: Specific version (optional)

        Returns:
            Path to downloaded ZIP file

        Raises:
            SkillNotFoundError: If skill not found
        """
        try:
            validate_skill_name(skill_name)

            # Get metadata
            skill = await self.db.get_skill(skill_name, version)
            if not skill:
                raise SkillNotFoundError(
                    f"Skill {skill_name}" + (f"@{version}" if version else "") + " not found"
                )

            s3_path = skill.get("s3_path")
            if not s3_path:
                raise SkillNotFoundError(f"Skill {skill_name} has no S3 path")

            # Download to temp directory
            temp_dir = Path(tempfile.mkdtemp())
            await self.s3.download_directory(s3_path, temp_dir)

            # Create ZIP file
            zip_path = temp_dir.parent / f"{skill_name}_v{skill['version']}.zip"

            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zip_file:
                for file_path in temp_dir.rglob("*"):
                    if file_path.is_file():
                        arcname = file_path.relative_to(temp_dir)
                        zip_file.write(file_path, arcname)

            logger.info(f"Downloaded skill: {skill_name}@{skill['version']}")

            return zip_path

        except SkillNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error downloading skill: {e}")
            raise
