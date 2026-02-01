"""Custom exceptions for Skill Management API."""


class SkillError(Exception):
    """Base exception for skill-related errors."""

    pass


class SkillNotFoundError(SkillError):
    """Raised when a skill is not found."""

    pass


class SkillAlreadyExistsError(SkillError):
    """Raised when trying to create a skill that already exists."""

    pass


class InvalidSkillStructureError(SkillError):
    """Raised when skill structure is invalid."""

    pass


class SkillUploadError(SkillError):
    """Raised when skill upload fails."""

    pass


class StorageError(Exception):
    """Base exception for storage-related errors."""

    pass


class S3Error(StorageError):
    """Raised when S3 operation fails."""

    pass


class DynamoDBError(StorageError):
    """Raised when DynamoDB operation fails."""

    pass
