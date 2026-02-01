"""Pytest configuration and fixtures."""

import pytest
from unittest.mock import MagicMock


@pytest.fixture(autouse=True)
def mock_boto3():
    """Auto-use fixture to mock boto3 for all tests."""
    with pytest.MonkeyPatch.context() as mp:
        yield mp
