"""Configuration management for court document aggregator."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration manager for API credentials and settings."""

    def __init__(self):
        """Initialize configuration from environment variables."""
        self.base_dir = Path(__file__).parent.parent.parent
        self.downloads_dir = self.base_dir / "downloads"

        # Ensure downloads directory exists
        self.downloads_dir.mkdir(exist_ok=True)

        # CourtListener API settings
        self.courtlistener_api_key = os.getenv("COURTLISTENER_API_KEY", "")
        self.courtlistener_base_url = "https://www.courtlistener.com/api/rest/v3"

        # DocketAlarm API settings
        self.docketalarm_api_key = os.getenv("DOCKETALARM_API_KEY", "")
        self.docketalarm_base_url = "https://www.docketalarm.com/api/v1"

        # Lexis API settings
        self.lexis_api_key = os.getenv("LEXIS_API_KEY", "")
        self.lexis_client_id = os.getenv("LEXIS_CLIENT_ID", "")
        self.lexis_client_secret = os.getenv("LEXIS_CLIENT_SECRET", "")
        self.lexis_base_url = os.getenv("LEXIS_BASE_URL", "")

        # Google/NotebookLM settings
        self.google_credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "")
        self.notebooklm_project_id = os.getenv("NOTEBOOKLM_PROJECT_ID", "")

        # General settings
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))
        self.request_timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))
        self.batch_size = int(os.getenv("BATCH_SIZE", "10"))

    def validate_courtlistener(self) -> bool:
        """Validate CourtListener API configuration."""
        return bool(self.courtlistener_api_key)

    def validate_docketalarm(self) -> bool:
        """Validate DocketAlarm API configuration."""
        return bool(self.docketalarm_api_key)

    def validate_lexis(self) -> bool:
        """Validate Lexis API configuration."""
        return bool(self.lexis_api_key or (self.lexis_client_id and self.lexis_client_secret))

    def validate_notebooklm(self) -> bool:
        """Validate NotebookLM configuration."""
        return bool(self.google_credentials_path and Path(self.google_credentials_path).exists())

    def get_download_path(self, filename: str) -> Path:
        """Get full path for a download file."""
        return self.downloads_dir / filename

    def __repr__(self) -> str:
        """Return string representation of configuration."""
        return (
            f"Config(courtlistener={'✓' if self.validate_courtlistener() else '✗'}, "
            f"docketalarm={'✓' if self.validate_docketalarm() else '✗'}, "
            f"lexis={'✓' if self.validate_lexis() else '✗'}, "
            f"notebooklm={'✓' if self.validate_notebooklm() else '✗'})"
        )


# Global config instance
config = Config()
