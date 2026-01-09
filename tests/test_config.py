"""Tests for configuration module."""

import pytest
from pathlib import Path
from court_aggregator.utils.config import Config


def test_config_initialization():
    """Test that Config initializes properly."""
    config = Config()
    assert config.base_dir.exists()
    assert config.downloads_dir.exists()


def test_config_validation():
    """Test configuration validation methods."""
    config = Config()
    # These will return False without actual API keys in .env
    assert isinstance(config.validate_courtlistener(), bool)
    assert isinstance(config.validate_docketalarm(), bool)
    assert isinstance(config.validate_lexis(), bool)
    assert isinstance(config.validate_notebooklm(), bool)


def test_get_download_path():
    """Test download path generation."""
    config = Config()
    path = config.get_download_path("test.pdf")
    assert isinstance(path, Path)
    assert path.name == "test.pdf"
