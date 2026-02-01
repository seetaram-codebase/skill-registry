"""Validation utilities for Skill Management API."""

import re
import zipfile
from pathlib import Path
from typing import Tuple
import yaml
import logging

from app.utils.exceptions import InvalidSkillStructureError

logger = logging.getLogger(__name__)


def validate_skill_name(skill_name: str) -> bool:
    """
    Validate skill name format.

    Args:
        skill_name: Skill name to validate

    Returns:
        True if valid, raises exception otherwise

    Raises:
        InvalidSkillStructureError: If name is invalid
    """
    if not skill_name:
        raise InvalidSkillStructureError("Skill name cannot be empty")

    if not re.match(r"^[a-z0-9_]+$", skill_name):
        raise InvalidSkillStructureError(
            "Skill name must contain only lowercase letters, numbers, and underscores"
        )

    if len(skill_name) > 50:
        raise InvalidSkillStructureError("Skill name must be less than 50 characters")

    return True


def validate_skill_version(version: str) -> bool:
    """
    Validate semantic version format.

    Args:
        version: Version string to validate

    Returns:
        True if valid, raises exception otherwise

    Raises:
        InvalidSkillStructureError: If version is invalid
    """
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        raise InvalidSkillStructureError(
            "Version must follow semantic versioning (e.g., 1.0.0)"
        )
    return True


def validate_skill_zip(
    zip_path: Path,
    max_file_size_bytes: int = 50 * 1024 * 1024,  # 50MB default
) -> Tuple[bool, dict]:
    """
    Validate skill ZIP file structure and size.

    Required structure:
    - SKILL.md (with frontmatter)
    - manifest.json (optional)
    - references/ (optional)

    Args:
        zip_path: Path to ZIP file
        max_file_size_bytes: Maximum allowed file size (default 50MB)

    Returns:
        Tuple of (is_valid, metadata)

    Raises:
        InvalidSkillStructureError: If structure is invalid or file too large
    """
    try:
        # Check file size
        file_size = zip_path.stat().st_size
        max_size_mb = max_file_size_bytes / (1024 * 1024)

        if file_size > max_file_size_bytes:
            raise InvalidSkillStructureError(
                f"Skill ZIP file size ({file_size / (1024 * 1024):.2f}MB) exceeds "
                f"maximum allowed size ({max_size_mb:.2f}MB)"
            )

        logger.debug(f"ZIP file size check passed: {file_size / 1024:.2f}KB")

        with zipfile.ZipFile(zip_path, "r") as zip_file:
            file_list = zip_file.namelist()

            # Check for SKILL.md
            skill_md_files = [f for f in file_list if f.endswith("SKILL.md")]
            if not skill_md_files:
                raise InvalidSkillStructureError("SKILL.md not found in ZIP")

            # Read and parse SKILL.md frontmatter
            skill_md_content = zip_file.read(skill_md_files[0]).decode("utf-8")
            metadata = parse_skill_frontmatter(skill_md_content)

            # Log validation success
            logger.info(
                f"ZIP validation successful: {metadata.get('name')}@{metadata.get('version')} "
                f"(size: {file_size / 1024:.2f}KB)"
            )

            return True, metadata

    except zipfile.BadZipFile as e:
        raise InvalidSkillStructureError(f"Invalid ZIP file: {e}")
    except InvalidSkillStructureError:
        raise
    except Exception as e:
        raise InvalidSkillStructureError(f"ZIP validation failed: {e}")


def parse_skill_frontmatter(content: str) -> dict:
    """
    Parse YAML frontmatter from SKILL.md.

    Expected format:
    ---
    name: skill_name
    description: Brief description
    version: 1.0.0
    author: Author Name
    ---

    Args:
        content: File content with YAML frontmatter

    Returns:
        Dictionary of frontmatter fields

    Raises:
        InvalidSkillStructureError: If frontmatter is missing or invalid
    """
    if not content.startswith("---"):
        raise InvalidSkillStructureError("SKILL.md must start with YAML frontmatter (---)")

    # Find the closing ---
    closing_marker_idx = content.find("---", 3)
    if closing_marker_idx == -1:
        raise InvalidSkillStructureError("SKILL.md frontmatter not properly closed")

    frontmatter_str = content[3:closing_marker_idx].strip()

    try:
        frontmatter = yaml.safe_load(frontmatter_str)

        if not isinstance(frontmatter, dict):
            raise InvalidSkillStructureError("SKILL.md frontmatter is not valid YAML")

        # Required fields
        required_fields = ["name", "description", "version", "author"]
        missing = [f for f in required_fields if f not in frontmatter]

        if missing:
            raise InvalidSkillStructureError(
                f"Missing required frontmatter fields: {', '.join(missing)}"
            )

        # Validate individual fields
        validate_skill_name(frontmatter["name"])
        validate_skill_version(frontmatter["version"])

        return frontmatter

    except yaml.YAMLError as e:
        raise InvalidSkillStructureError(f"Invalid YAML in frontmatter: {e}")


def validate_manifest(manifest: dict) -> bool:
    """
    Validate manifest structure.

    Args:
        manifest: Manifest dictionary

    Returns:
        True if valid, raises exception otherwise

    Raises:
        InvalidSkillStructureError: If manifest is invalid
    """
    required_fields = ["name", "description", "version", "author"]
    missing = [f for f in required_fields if f not in manifest]

    if missing:
        raise InvalidSkillStructureError(
            f"Missing required manifest fields: {', '.join(missing)}"
        )

    validate_skill_name(manifest["name"])
    validate_skill_version(manifest["version"])

    return True
