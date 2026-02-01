"""Tests for FastAPI Skill Management API."""

import pytest
import tempfile
import zipfile
import json
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.main import app
from app.models.skill_models import SkillMetadataRequest
from app.utils.exceptions import (
    SkillNotFoundError,
    SkillAlreadyExistsError,
    InvalidSkillStructureError,
)


@pytest.fixture
def client():
    """Fixture for FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def mock_skill_manager():
    """Fixture for mocking SkillManager."""
    with patch("app.api.skills_api.get_skill_manager") as mock:
        manager = AsyncMock()
        mock.return_value = manager
        yield manager


@pytest.fixture
def sample_skill_data():
    """Sample skill data for testing."""
    return {
        "name": "test_skill",
        "description": "Test skill",
        "version": "1.0.0",
        "author": "Test Author",
        "status": "active",
    }


@pytest.fixture
def sample_skill_zip():
    """Create a sample skill ZIP file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        with zipfile.ZipFile(tmp.name, "w") as zf:
            skill_md = """---
name: test_skill
description: Test skill
version: 1.0.0
author: Test Author
---

# Test Skill

This is a test skill.
"""
            zf.writestr("SKILL.md", skill_md)
            zf.writestr("references/guide.md", "# Guide\n\nTest guide")

        tmp_path = Path(tmp.name)
        yield tmp_path
        tmp_path.unlink()


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_check_success(self, client):
        """Test successful health check."""
        with patch(
            "app.api.health_api.S3Client"
        ) as mock_s3, patch(
            "app.api.health_api.DynamoDBClient"
        ) as mock_db:
            # Mock successful initialization
            mock_s3_instance = AsyncMock()
            mock_s3_instance.ensure_bucket_exists = AsyncMock()
            mock_s3.return_value = mock_s3_instance

            mock_db_instance = AsyncMock()
            mock_db_instance.ensure_table_exists = AsyncMock()
            mock_db.return_value = mock_db_instance

            response = client.get("/health")

            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "timestamp" in data
            assert "version" in data
            assert "services" in data


class TestCreateSkill:
    """Test create skill endpoint."""

    def test_create_skill_success(self, client, sample_skill_data, mock_skill_manager):
        """Test successful skill creation."""
        mock_skill_manager.create_skill.return_value = {
            "skill_name": "test_skill",
            "version": "1.0.0",
            "s3_path": "skills/test_skill/v1.0.0/",
            "message": "Skill created successfully",
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.post("/api/skills/create", json=sample_skill_data)

        assert response.status_code == 201
        data = response.json()
        assert data["skill_name"] == "test_skill"
        assert data["version"] == "1.0.0"

    def test_create_skill_already_exists(self, client, sample_skill_data, mock_skill_manager):
        """Test creating a skill that already exists."""
        mock_skill_manager.create_skill.side_effect = SkillAlreadyExistsError(
            "Skill already exists"
        )

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.post("/api/skills/create", json=sample_skill_data)

        assert response.status_code == 409

    def test_create_skill_invalid_name(self, client, mock_skill_manager):
        """Test creating a skill with invalid name."""
        invalid_data = {
            "name": "Invalid Skill",
            "description": "Test",
            "author": "Test",
            "version": "1.0.0",
        }
        mock_skill_manager.create_skill.side_effect = InvalidSkillStructureError(
            "Invalid skill name"
        )

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.post("/api/skills/create", json=invalid_data)

        assert response.status_code == 400


class TestUploadSkill:
    """Test upload skill endpoint."""

    def test_upload_skill_success(self, client, sample_skill_zip, mock_skill_manager):
        """Test successful skill upload."""
        mock_skill_manager.upload_skill.return_value = {
            "skill_name": "test_skill",
            "version": "1.0.0",
            "s3_path": "skills/test_skill/v1.0.0/",
            "file_size_bytes": 1024,
            "message": "Skill uploaded successfully",
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            with open(sample_skill_zip, "rb") as f:
                response = client.post(
                    "/api/skills/upload",
                    files={"file": ("test_skill.zip", f, "application/zip")},
                )

        assert response.status_code == 201
        data = response.json()
        assert data["skill_name"] == "test_skill"

    def test_upload_skill_invalid_zip(self, client, mock_skill_manager):
        """Test uploading invalid ZIP file."""
        mock_skill_manager.upload_skill.side_effect = InvalidSkillStructureError(
            "Invalid ZIP"
        )

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.post(
                "/api/skills/upload",
                files={"file": ("invalid.zip", b"not a zip", "application/zip")},
            )

        assert response.status_code == 400


class TestListSkills:
    """Test list skills endpoint."""

    def test_list_skills_success(self, client, mock_skill_manager):
        """Test successful skill listing."""
        mock_skill_manager.list_skills.return_value = {
            "skills": [
                {
                    "skill_name": "test_skill",
                    "version": "1.0.0",
                    "description": "Test skill",
                    "author": "Test",
                    "status": "active",
                    "created_at": "2025-01-15T10:00:00",
                    "updated_at": "2025-01-15T10:00:00",
                    "s3_path": "skills/test_skill/v1.0.0/",
                    "file_size_bytes": 1024,
                    "usage_count": 0,
                    "dependencies": [],
                    "permissions": [],
                    "tags": [],
                }
            ],
            "total_count": 1,
            "page": 1,
            "page_size": 50,
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/list")

        assert response.status_code == 200
        data = response.json()
        assert len(data["skills"]) == 1
        assert data["total_count"] == 1

    def test_list_skills_with_pagination(self, client, mock_skill_manager):
        """Test skill listing with pagination."""
        mock_skill_manager.list_skills.return_value = {
            "skills": [],
            "total_count": 0,
            "page": 2,
            "page_size": 10,
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/list?page=2&page_size=10")

        assert response.status_code == 200


class TestGetSkill:
    """Test get skill endpoint."""

    def test_get_skill_success(self, client, mock_skill_manager):
        """Test successful skill retrieval."""
        mock_skill_manager.get_skill.return_value = {
            "skill_name": "test_skill",
            "version": "1.0.0",
            "description": "Test skill",
            "author": "Test",
            "status": "active",
            "created_at": "2025-01-15T10:00:00",
            "updated_at": "2025-01-15T10:00:00",
            "s3_path": "skills/test_skill/v1.0.0/",
            "file_size_bytes": 1024,
            "usage_count": 0,
            "dependencies": [],
            "permissions": [],
            "tags": [],
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/test_skill")

        assert response.status_code == 200

    def test_get_skill_not_found(self, client, mock_skill_manager):
        """Test getting non-existent skill."""
        mock_skill_manager.get_skill.side_effect = SkillNotFoundError("Skill not found")

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/nonexistent")

        assert response.status_code == 404


class TestGetSkillVersions:
    """Test get skill versions endpoint."""

    def test_get_skill_versions_success(self, client, mock_skill_manager):
        """Test successful retrieval of skill versions."""
        mock_skill_manager.get_skill_versions.return_value = [
            {
                "version": "1.0.1",
                "created_at": "2025-01-15T11:00:00",
                "updated_at": "2025-01-15T11:00:00",
                "author": "Test",
                "status": "active",
                "file_size_bytes": 1024,
            },
            {
                "version": "1.0.0",
                "created_at": "2025-01-15T10:00:00",
                "updated_at": "2025-01-15T10:00:00",
                "author": "Test",
                "status": "active",
                "file_size_bytes": 1000,
            },
        ]

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/test_skill/versions")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2


class TestUpdateSkill:
    """Test update skill endpoint."""

    def test_update_skill_success(self, client, mock_skill_manager):
        """Test successful skill update."""
        update_data = {
            "description": "Updated description",
            "status": "beta",
        }

        mock_skill_manager.update_skill.return_value = {
            "skill_name": "test_skill",
            "version": "1.0.0",
            "message": "Skill updated successfully",
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.put(
                "/api/skills/test_skill?version=1.0.0",
                json=update_data,
            )

        assert response.status_code == 200

    def test_update_skill_not_found(self, client, mock_skill_manager):
        """Test updating non-existent skill."""
        mock_skill_manager.update_skill.side_effect = SkillNotFoundError("Skill not found")

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.put(
                "/api/skills/nonexistent?version=1.0.0",
                json={"description": "Updated"},
            )

        assert response.status_code == 404


class TestDeleteSkill:
    """Test delete skill endpoint."""

    def test_delete_skill_success(self, client, mock_skill_manager):
        """Test successful skill deletion."""
        mock_skill_manager.delete_skill.return_value = {
            "skill_name": "test_skill",
            "message": "Skill deleted successfully",
        }

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.delete("/api/skills/test_skill")

        assert response.status_code == 200

    def test_delete_skill_not_found(self, client, mock_skill_manager):
        """Test deleting non-existent skill."""
        mock_skill_manager.delete_skill.side_effect = SkillNotFoundError("Skill not found")

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.delete("/api/skills/nonexistent")

        assert response.status_code == 404


class TestDownloadSkill:
    """Test download skill endpoint."""

    def test_download_skill_success(self, client, mock_skill_manager):
        """Test successful skill download."""
        # Create a temporary ZIP file to return
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
            with zipfile.ZipFile(tmp.name, "w") as zf:
                zf.writestr("SKILL.md", "# Test Skill")

            tmp_path = Path(tmp.name)

            mock_skill_manager.download_skill.return_value = tmp_path

            with patch(
                "app.api.skills_api.get_skill_manager", return_value=mock_skill_manager
            ):
                response = client.get("/api/skills/test_skill/download")

            assert response.status_code == 200
            assert response.headers["content-type"] == "application/zip"

            tmp_path.unlink()

    def test_download_skill_not_found(self, client, mock_skill_manager):
        """Test downloading non-existent skill."""
        mock_skill_manager.download_skill.side_effect = SkillNotFoundError(
            "Skill not found"
        )

        with patch("app.api.skills_api.get_skill_manager", return_value=mock_skill_manager):
            response = client.get("/api/skills/nonexistent/download")

        assert response.status_code == 404


class TestRootEndpoint:
    """Test root endpoint."""

    def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "docs" in data
