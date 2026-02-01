"""Tests for database clients."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
import tempfile
import zipfile

from app.database.s3_client import S3Client
from app.database.dynamodb_client import DynamoDBClient
from app.settings import Settings
from app.utils.exceptions import S3Error, DynamoDBError


@pytest.fixture
def mock_settings():
    """Fixture for mock settings."""
    settings = MagicMock(spec=Settings)
    settings.s3_provider = "localstack"
    settings.s3_bucket = "test-bucket"
    settings.s3_endpoint_url = "http://localhost:4566"
    settings.s3_region = "us-east-1"
    settings.s3_access_key = "test"
    settings.s3_secret_key = "test"
    settings.dynamodb_provider = "localstack"
    settings.dynamodb_table = "test-table"
    settings.dynamodb_endpoint_url = "http://localhost:4566"
    settings.dynamodb_region = "us-east-1"
    return settings


class TestS3Client:
    """Test S3Client class."""

    def test_s3_client_initialization_localstack(self, mock_settings):
        """Test S3Client initialization with LocalStack."""
        with patch("app.database.s3_client.boto3.client") as mock_boto3:
            client = S3Client(mock_settings)

            assert client.bucket == "test-bucket"
            mock_boto3.assert_called_once()

    def test_s3_client_initialization_aws(self, mock_settings):
        """Test S3Client initialization with AWS."""
        mock_settings.s3_provider = "aws"

        with patch("app.database.s3_client.boto3.client") as mock_boto3:
            client = S3Client(mock_settings)

            assert client.bucket == "test-bucket"
            mock_boto3.assert_called_once()

    def test_s3_client_initialization_failure(self, mock_settings):
        """Test S3Client initialization failure."""
        with patch("app.database.s3_client.boto3.client", side_effect=Exception("Connection failed")):
            with pytest.raises(S3Error):
                S3Client(mock_settings)

    @pytest.mark.asyncio
    async def test_s3_ensure_bucket_exists(self, mock_settings):
        """Test ensuring S3 bucket exists."""
        with patch("app.database.s3_client.boto3.client") as mock_boto3:
            mock_client = MagicMock()
            mock_boto3.return_value = mock_client
            mock_client.head_bucket = MagicMock()

            s3_client = S3Client(mock_settings)
            await s3_client.ensure_bucket_exists()

            mock_client.head_bucket.assert_called_once()


class TestDynamoDBClient:
    """Test DynamoDBClient class."""

    def test_dynamodb_client_initialization_localstack(self, mock_settings):
        """Test DynamoDBClient initialization with LocalStack."""
        with patch("app.database.dynamodb_client.boto3.resource") as mock_boto3:
            mock_resource = MagicMock()
            mock_boto3.return_value = mock_resource
            mock_table = MagicMock()
            mock_resource.Table.return_value = mock_table

            client = DynamoDBClient(mock_settings)

            assert client.table_name == "test-table"

    def test_dynamodb_client_initialization_aws(self, mock_settings):
        """Test DynamoDBClient initialization with AWS."""
        mock_settings.dynamodb_provider = "aws"

        with patch("app.database.dynamodb_client.boto3.resource") as mock_boto3:
            mock_resource = MagicMock()
            mock_boto3.return_value = mock_resource
            mock_table = MagicMock()
            mock_resource.Table.return_value = mock_table

            client = DynamoDBClient(mock_settings)

            assert client.table_name == "test-table"

    def test_dynamodb_client_initialization_failure(self, mock_settings):
        """Test DynamoDBClient initialization failure."""
        with patch("app.database.dynamodb_client.boto3.resource", side_effect=Exception("Connection failed")):
            with pytest.raises(DynamoDBError):
                DynamoDBClient(mock_settings)

    @pytest.mark.asyncio
    async def test_dynamodb_put_skill(self, mock_settings):
        """Test putting skill metadata to DynamoDB."""
        with patch("app.database.dynamodb_client.boto3.resource") as mock_boto3:
            mock_resource = MagicMock()
            mock_boto3.return_value = mock_resource
            mock_table = MagicMock()
            mock_resource.Table.return_value = mock_table

            db_client = DynamoDBClient(mock_settings)

            skill_data = {
                "name": "test_skill",
                "version": "1.0.0",
                "description": "Test",
                "author": "Test",
                "s3_path": "skills/test_skill/v1.0.0/",
                "status": "active",
            }

            await db_client.put_skill(skill_data)

            mock_table.put_item.assert_called_once()

    @pytest.mark.asyncio
    async def test_dynamodb_get_skill(self, mock_settings):
        """Test getting skill metadata from DynamoDB."""
        with patch("app.database.dynamodb_client.boto3.resource") as mock_boto3:
            mock_resource = MagicMock()
            mock_boto3.return_value = mock_resource
            mock_table = MagicMock()
            mock_resource.Table.return_value = mock_table
            mock_table.get_item.return_value = {
                "Item": {"skill_name": "test_skill", "version": "1.0.0"}
            }

            db_client = DynamoDBClient(mock_settings)
            result = await db_client.get_skill("test_skill", "1.0.0")

            assert result["skill_name"] == "test_skill"

    @pytest.mark.asyncio
    async def test_dynamodb_get_skill_not_found(self, mock_settings):
        """Test getting non-existent skill from DynamoDB."""
        with patch("app.database.dynamodb_client.boto3.resource") as mock_boto3:
            mock_resource = MagicMock()
            mock_boto3.return_value = mock_resource
            mock_table = MagicMock()
            mock_resource.Table.return_value = mock_table
            mock_table.get_item.return_value = {}

            db_client = DynamoDBClient(mock_settings)
            result = await db_client.get_skill("nonexistent", "1.0.0")

            assert result is None
