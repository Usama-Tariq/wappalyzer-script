"""
Configuration module for loading and validating environment variables.

This module uses python-dotenv to load configuration from .env files
and provides validation for required settings.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class Config:
    """Configuration container for analytics pipeline."""

    def __init__(self):
        """Initialize configuration from environment variables."""
        # Load .env file from project root
        load_dotenv()

        # Determine project root (for relative path resolution)
        self.project_root = Path(__file__).parent.parent.parent

        # Required settings
        self.input_csv: Path = self._get_path("ANALYTICS_INPUT_CSV", required=True)
        self.output_dir: Path = self._get_path("ANALYTICS_OUTPUT_DIR", required=True)
        self.countries: list[str] = self._get_list("ANALYTICS_COUNTRIES", required=True)

        # Processing settings
        self.chunk_size: int = self._get_int("ANALYTICS_CHUNK_SIZE", default=50000)
        self.sample_rows: int = self._get_int("ANALYTICS_SAMPLE_ROWS", default=0)
        self.country_delimiter: str = os.getenv("ANALYTICS_COUNTRY_DELIMITER", ";")

        # Filters (JSON)
        self.filters: dict[str, Any] = self._get_json(
            "ANALYTICS_FILTERS_JSON", default={}
        )

        # Output settings
        self.output_encoding: str = os.getenv("ANALYTICS_OUTPUT_ENCODING", "utf-8")
        self.output_quoting: str = os.getenv("ANALYTICS_OUTPUT_QUOTING", "minimal")

        # Logging
        self.log_level: str = os.getenv("ANALYTICS_LOG_LEVEL", "INFO").upper()

        # Validate configuration
        self._validate()

    def _get_path(self, key: str, required: bool = False) -> Path:
        """
        Get path from environment variable.
        
        Supports:
        - Relative paths starting with /: resolved from project root
          Example: /data/file.csv -> project_root/data/file.csv
        - Absolute paths: used as-is
          Example: /Users/usama/file.csv -> /Users/usama/file.csv
        
        Args:
            key: Environment variable name
            required: Whether this setting is required
            
        Returns:
            Path object
        """
        value = os.getenv(key)
        if required and not value:
            raise ValueError(f"Required environment variable '{key}' is not set")
        if not value:
            return None
            
        path = Path(value)
        
        # If path looks relative (single leading /), resolve from project root
        # Check if it's a relative-style path by seeing if it has only one leading component
        if value.startswith("/") and not value.startswith("//"):
            # Count path separators to determine if it's likely a relative path
            # Heuristic: if fewer than 3 separators, treat as relative from project root
            # Examples: /data/file.csv (relative), /Users/usama/file.csv (absolute)
            parts = value.strip("/").split("/")
            if len(parts) <= 3:  # Likely relative: /data/..., /output/...
                path = self.project_root / value.lstrip("/")
                logger.debug(f"Resolved relative path for '{key}': {value} -> {path}")
        
        return path

    def _get_int(self, key: str, default: int = 0) -> int:
        """Get integer from environment variable."""
        value = os.getenv(key)
        if not value:
            return default
        try:
            return int(value)
        except ValueError:
            logger.warning(
                f"Invalid integer for '{key}': {value}. Using default: {default}"
            )
            return default

    def _get_list(self, key: str, required: bool = False) -> list[str]:
        """Get comma-separated list from environment variable."""
        value = os.getenv(key)
        if required and not value:
            raise ValueError(f"Required environment variable '{key}' is not set")
        if not value:
            return []
        return [item.strip() for item in value.split(",") if item.strip()]

    def _get_json(self, key: str, default: dict) -> dict:
        """Get JSON object from environment variable."""
        value = os.getenv(key)
        if not value:
            return default
        try:
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON for '{key}': {e}. Using default: {default}")
            return default

    def _validate(self):
        """Validate configuration settings."""
        # Check input file exists
        if not self.input_csv.exists():
            raise FileNotFoundError(f"Input CSV not found: {self.input_csv}")

        # Create output directory if needed
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Validate chunk size
        if self.chunk_size <= 0:
            raise ValueError(f"Chunk size must be positive: {self.chunk_size}")

        # Validate countries list
        if not self.countries:
            raise ValueError("At least one country must be specified")

        logger.debug("Configuration loaded successfully")
        logger.debug(f"Input: {self.input_csv}")
        logger.debug(f"Output: {self.output_dir}")
        logger.debug(f"Countries: {self.countries}")
        logger.debug(f"Chunk size: {self.chunk_size}")


def load_config() -> Config:
    """
    Load and validate configuration from environment variables.

    Returns:
        Config: Validated configuration object

    Raises:
        ValueError: If required settings are missing or invalid
        FileNotFoundError: If input CSV does not exist
    """
    return Config()
