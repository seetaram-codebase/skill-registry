"""S3 client for skill file storage."""

import logging
from decimal import Decimal
from pathlib import Path
from typing import BinaryIO, Optional

import boto3

from app.settings import Settings
from app.utils.exceptions import S3Error

logger = logging.getLogger(__name__)


class S3Client:
    """S3 client for managing skill files."""

    def __init__(self, settings: Settings):
        """
        Initialize S3 client.

        Args:
            settings: Application settings

        Raises:
            S3Error: If client initialization fails
        """
        try:
            self.settings = settings
            self.bucket = settings.s3_bucket

            # Create S3 client based on provider
            if settings.s3_provider == "localstack":
                self.client = boto3.client(
                    "s3",
                    endpoint_url=settings.s3_endpoint_url,
                    aws_access_key_id=settings.s3_access_key,
                    aws_secret_access_key=settings.s3_secret_key,
                    region_name=settings.s3_region,
                )
            else:  # aws
                self.client = boto3.client(
                    "s3",
                    region_name=settings.s3_region,
                )

            logger.info(f"S3 client initialized: provider={settings.s3_provider}")

        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            raise S3Error(f"S3 initialization failed: {e}")

    async def upload_file(
        self,
        file_path: Path,
        s3_key: str,
        content_type: Optional[str] = None,
    ) -> None:
        """
        Upload file to S3.

        Args:
            file_path: Local file path
            s3_key: S3 object key
            content_type: MIME type

        Raises:
            S3Error: If upload fails
        """
        try:
            extra_args = {}
            if content_type:
                extra_args["ContentType"] = content_type

            self.client.upload_file(
                str(file_path),
                self.bucket,
                s3_key,
                ExtraArgs=extra_args,
            )

            logger.info(f"Uploaded file to S3: s3://{self.bucket}/{s3_key}")

        except Exception as e:
            logger.error(f"S3 upload failed: {e}")
            raise S3Error(f"Failed to upload file to S3: {e}")

    async def upload_directory(
        self,
        directory_path: Path,
        s3_prefix: str,
    ) -> int:
        """
        Upload entire directory to S3.

        Args:
            directory_path: Local directory path
            s3_prefix: S3 prefix for all files

        Returns:
            Number of files uploaded

        Raises:
            S3Error: If upload fails
        """
        try:
            file_count = 0

            for file_path in directory_path.rglob("*"):
                if file_path.is_file():
                    relative_path = file_path.relative_to(directory_path)
                    s3_key = f"{s3_prefix}{relative_path}".replace("\\", "/")

                    await self.upload_file(file_path, s3_key)
                    file_count += 1

            logger.info(f"Uploaded {file_count} files to S3: s3://{self.bucket}/{s3_prefix}")
            return file_count

        except Exception as e:
            logger.error(f"S3 directory upload failed: {e}")
            raise S3Error(f"Failed to upload directory to S3: {e}")

    async def download_file(
        self,
        s3_key: str,
        local_path: Path,
    ) -> None:
        """
        Download file from S3.

        Args:
            s3_key: S3 object key
            local_path: Local file path to save

        Raises:
            S3Error: If download fails
        """
        try:
            local_path.parent.mkdir(parents=True, exist_ok=True)

            self.client.download_file(
                self.bucket,
                s3_key,
                str(local_path),
            )

            logger.info(f"Downloaded file from S3: s3://{self.bucket}/{s3_key}")

        except Exception as e:
            logger.error(f"S3 download failed: {e}")
            raise S3Error(f"Failed to download file from S3: {e}")

    async def download_directory(
        self,
        s3_prefix: str,
        local_directory: Path,
    ) -> int:
        """
        Download entire directory from S3.

        Args:
            s3_prefix: S3 prefix
            local_directory: Local directory path

        Returns:
            Number of files downloaded

        Raises:
            S3Error: If download fails
        """
        try:
            file_count = 0
            paginator = self.client.get_paginator("list_objects_v2")
            pages = paginator.paginate(Bucket=self.bucket, Prefix=s3_prefix)

            for page in pages:
                if "Contents" not in page:
                    continue

                for obj in page["Contents"]:
                    key = obj["Key"]

                    # Skip directory markers
                    if key.endswith("/"):
                        continue

                    local_file_path = local_directory / key.replace(s3_prefix, "")
                    await self.download_file(key, local_file_path)
                    file_count += 1

            logger.info(f"Downloaded {file_count} files from S3: s3://{self.bucket}/{s3_prefix}")
            return file_count

        except Exception as e:
            logger.error(f"S3 directory download failed: {e}")
            raise S3Error(f"Failed to download directory from S3: {e}")

    async def delete_file(self, s3_key: str) -> None:
        """
        Delete file from S3.

        Args:
            s3_key: S3 object key

        Raises:
            S3Error: If deletion fails
        """
        try:
            self.client.delete_object(Bucket=self.bucket, Key=s3_key)
            logger.info(f"Deleted file from S3: s3://{self.bucket}/{s3_key}")

        except Exception as e:
            logger.error(f"S3 deletion failed: {e}")
            raise S3Error(f"Failed to delete file from S3: {e}")

    async def delete_directory(self, s3_prefix: str) -> int:
        """
        Delete entire directory from S3.

        Args:
            s3_prefix: S3 prefix

        Returns:
            Number of files deleted

        Raises:
            S3Error: If deletion fails
        """
        try:
            file_count = 0
            paginator = self.client.get_paginator("list_objects_v2")
            pages = paginator.paginate(Bucket=self.bucket, Prefix=s3_prefix)

            for page in pages:
                if "Contents" not in page:
                    continue

                for obj in page["Contents"]:
                    key = obj["Key"]
                    await self.delete_file(key)
                    file_count += 1

            logger.info(f"Deleted {file_count} files from S3: s3://{self.bucket}/{s3_prefix}")
            return file_count

        except Exception as e:
            logger.error(f"S3 directory deletion failed: {e}")
            raise S3Error(f"Failed to delete directory from S3: {e}")

    async def list_files(self, s3_prefix: str) -> list:
        """
        List files in S3 directory.

        Args:
            s3_prefix: S3 prefix

        Returns:
            List of file keys

        Raises:
            S3Error: If listing fails
        """
        try:
            files = []
            paginator = self.client.get_paginator("list_objects_v2")
            pages = paginator.paginate(Bucket=self.bucket, Prefix=s3_prefix)

            for page in pages:
                if "Contents" not in page:
                    continue

                for obj in page["Contents"]:
                    key = obj["Key"]

                    # Skip directory markers
                    if not key.endswith("/"):
                        files.append(key)

            return files

        except Exception as e:
            logger.error(f"S3 listing failed: {e}")
            raise S3Error(f"Failed to list files from S3: {e}")

    async def get_file_size(self, s3_key: str) -> int:
        """
        Get file size from S3.

        Args:
            s3_key: S3 object key

        Returns:
            File size in bytes

        Raises:
            S3Error: If operation fails
        """
        try:
            response = self.client.head_object(Bucket=self.bucket, Key=s3_key)
            return response["ContentLength"]

        except Exception as e:
            logger.error(f"Failed to get file size from S3: {e}")
            raise S3Error(f"Failed to get file size from S3: {e}")

    async def ensure_bucket_exists(self) -> None:
        """
        Ensure S3 bucket exists (create if not).

        Raises:
            S3Error: If operation fails
        """
        try:
            self.client.head_bucket(Bucket=self.bucket)
            logger.info(f"S3 bucket exists: {self.bucket}")

        except self.client.exceptions.NoSuchBucket:
            logger.info(f"Creating S3 bucket: {self.bucket}")
            try:
                self.client.create_bucket(Bucket=self.bucket)
                logger.info(f"S3 bucket created successfully: {self.bucket}")
            except Exception as e:
                logger.error(f"Failed to create S3 bucket: {e}")
                raise S3Error(f"Failed to create S3 bucket: {e}")

        except Exception as e:
            # Handle ClientError with 404 (NoSuchBucket from LocalStack)
            if hasattr(e, 'response') and e.response.get('Error', {}).get('Code') == '404':
                logger.info(f"Creating S3 bucket (404 error): {self.bucket}")
                try:
                    self.client.create_bucket(Bucket=self.bucket)
                    logger.info(f"S3 bucket created successfully: {self.bucket}")
                except Exception as create_error:
                    logger.error(f"Failed to create S3 bucket: {create_error}")
                    raise S3Error(f"Failed to create S3 bucket: {create_error}")
            else:
                logger.error(f"Failed to check S3 bucket: {e}")
                raise S3Error(f"Failed to check S3 bucket: {e}")
