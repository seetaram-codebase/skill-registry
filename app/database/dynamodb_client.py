"""DynamoDB client for skill metadata storage."""

import logging
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import boto3

from app.settings import Settings
from app.utils.exceptions import DynamoDBError

logger = logging.getLogger(__name__)


class DynamoDBClient:
    """DynamoDB client for managing skill metadata."""

    def __init__(self, settings: Settings):
        """
        Initialize DynamoDB client.

        Args:
            settings: Application settings

        Raises:
            DynamoDBError: If client initialization fails
        """
        try:
            self.settings = settings
            self.table_name = settings.dynamodb_table

            # Create DynamoDB resource based on provider
            if settings.dynamodb_provider == "localstack":
                dynamodb = boto3.resource(
                    "dynamodb",
                    endpoint_url=settings.dynamodb_endpoint_url,
                    region_name=settings.dynamodb_region,
                    aws_access_key_id="test",
                    aws_secret_access_key="test",
                )
            else:  # aws
                dynamodb = boto3.resource(
                    "dynamodb",
                    region_name=settings.dynamodb_region,
                )

            self.table = dynamodb.Table(settings.dynamodb_table)
            logger.info(f"DynamoDB client initialized: provider={settings.dynamodb_provider}")

        except Exception as e:
            logger.error(f"Failed to initialize DynamoDB client: {e}")
            raise DynamoDBError(f"DynamoDB initialization failed: {e}")

    async def put_skill(self, skill_metadata: Dict[str, Any]) -> None:
        """
        Save skill metadata to DynamoDB.

        Args:
            skill_metadata: Skill metadata dictionary

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            # Generate skill_id if not provided
            skill_id = skill_metadata.get("skill_id") or str(uuid.uuid4())

            item = {
                "skill_id": skill_id,  # UUID for S3 organization
                "skill_name": skill_metadata["name"],
                "version": skill_metadata["version"],
                "description": skill_metadata["description"],
                "author": skill_metadata["author"],
                "s3_path": skill_metadata.get("s3_path", ""),
                "status": skill_metadata.get("status", "active"),
                "created_at": skill_metadata.get("created_at", datetime.utcnow().isoformat()),
                "updated_at": datetime.utcnow().isoformat(),
                "file_size_bytes": Decimal(str(skill_metadata.get("file_size_bytes", 0))),
                "usage_count": Decimal(str(skill_metadata.get("usage_count", 0))),
                "dependencies": skill_metadata.get("dependencies", []),
                "permissions": skill_metadata.get("permissions", []),
                "tags": skill_metadata.get("tags", []),
            }

            self.table.put_item(Item=item)
            logger.info(f"Saved skill metadata: {skill_metadata['name']}@{skill_metadata['version']} (ID: {skill_id})")

        except Exception as e:
            logger.error(f"Failed to save skill metadata: {e}")
            raise DynamoDBError(f"Failed to save skill metadata: {e}")

    async def get_skill(self, skill_name: str, version: Optional[str] = None) -> Optional[Dict]:
        """
        Get skill metadata from DynamoDB.

        Args:
            skill_name: Skill name
            version: Specific version (optional, gets latest if not specified)

        Returns:
            Skill metadata dict or None if not found

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            if version:
                # Get specific version
                response = self.table.get_item(
                    Key={"skill_name": skill_name, "version": version}
                )
            else:
                # Get latest version
                response = self.table.query(
                    KeyConditionExpression="skill_name = :name",
                    ExpressionAttributeValues={":name": skill_name},
                    ScanIndexForward=False,  # Reverse sort (latest first)
                    Limit=1,
                )

                if not response.get("Items"):
                    return None

                return response["Items"][0]

            return response.get("Item")

        except Exception as e:
            logger.error(f"Failed to get skill metadata: {e}")
            raise DynamoDBError(f"Failed to get skill metadata: {e}")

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
            Dict with skills, total count, pagination info

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            # Scan all items with status filter
            response = self.table.scan(
                FilterExpression="contains(#status, :status)",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={":status": status},
                Limit=page_size * page,  # Get enough to paginate
            )

            items = response.get("Items", [])
            total_count = response.get("Count", 0)

            # Calculate pagination
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            paginated_items = items[start_idx:end_idx]

            return {
                "skills": paginated_items,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
            }

        except Exception as e:
            logger.error(f"Failed to list skills: {e}")
            raise DynamoDBError(f"Failed to list skills: {e}")

    async def get_skill_versions(self, skill_name: str) -> List[Dict]:
        """
        Get all versions of a skill.

        Args:
            skill_name: Skill name

        Returns:
            List of skill versions

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            response = self.table.query(
                KeyConditionExpression="skill_name = :name",
                ExpressionAttributeValues={":name": skill_name},
                ScanIndexForward=False,  # Latest first
            )

            return response.get("Items", [])

        except Exception as e:
            logger.error(f"Failed to get skill versions: {e}")
            raise DynamoDBError(f"Failed to get skill versions: {e}")

    async def update_skill(
        self,
        skill_name: str,
        version: str,
        updates: Dict[str, Any],
    ) -> None:
        """
        Update skill metadata.

        Args:
            skill_name: Skill name
            version: Skill version
            updates: Fields to update

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            update_expr = "SET updated_at = :now"
            expr_values = {":now": datetime.utcnow().isoformat()}
            expr_names = {}

            # Add each update
            for i, (key, value) in enumerate(updates.items()):
                if key not in ["skill_name", "version"]:  # Don't update keys
                    update_expr += f", #{key} = :{key}"
                    expr_names[f"#{key}"] = key
                    expr_values[f":{key}"] = value

            self.table.update_item(
                Key={"skill_name": skill_name, "version": version},
                UpdateExpression=update_expr,
                ExpressionAttributeNames=expr_names,
                ExpressionAttributeValues=expr_values,
            )

            logger.info(f"Updated skill metadata: {skill_name}@{version}")

        except Exception as e:
            logger.error(f"Failed to update skill metadata: {e}")
            raise DynamoDBError(f"Failed to update skill metadata: {e}")

    async def delete_skill(self, skill_name: str, version: Optional[str] = None) -> None:
        """
        Delete skill or skill version.

        Args:
            skill_name: Skill name
            version: Specific version (optional, deletes all if not specified)

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            if version:
                # Delete specific version
                self.table.delete_item(Key={"skill_name": skill_name, "version": version})
                logger.info(f"Deleted skill version: {skill_name}@{version}")
            else:
                # Delete all versions
                versions = await self.get_skill_versions(skill_name)
                for v in versions:
                    self.table.delete_item(
                        Key={"skill_name": skill_name, "version": v["version"]}
                    )
                logger.info(f"Deleted all versions of skill: {skill_name}")

        except Exception as e:
            logger.error(f"Failed to delete skill: {e}")
            raise DynamoDBError(f"Failed to delete skill: {e}")

    async def ensure_table_exists(self) -> None:
        """
        Ensure DynamoDB table exists (create if not).

        Raises:
            DynamoDBError: If operation fails
        """
        try:
            self.table.table_status

            logger.info(f"DynamoDB table exists: {self.table_name}")

        except self.table.meta.client.exceptions.ResourceNotFoundException:
            logger.info(f"Creating DynamoDB table: {self.table_name}")
            try:
                table = self.table.meta.client.create_table(
                    TableName=self.table_name,
                    KeySchema=[
                        {"AttributeName": "skill_name", "KeyType": "HASH"},
                        {"AttributeName": "version", "KeyType": "RANGE"},
                    ],
                    AttributeDefinitions=[
                        {"AttributeName": "skill_name", "AttributeType": "S"},
                        {"AttributeName": "version", "AttributeType": "S"},
                    ],
                    BillingMode="PAY_PER_REQUEST",
                )

                # Wait for table to be created
                table.wait_until_exists()
                logger.info(f"DynamoDB table created: {self.table_name}")

            except Exception as e:
                logger.error(f"Failed to create DynamoDB table: {e}")
                raise DynamoDBError(f"Failed to create DynamoDB table: {e}")

        except Exception as e:
            logger.error(f"Failed to check DynamoDB table: {e}")
            raise DynamoDBError(f"Failed to check DynamoDB table: {e}")
