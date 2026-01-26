"""
CSV Reader module for chunked data processing.

This module handles reading large CSV files in chunks, validating schema,
and performing initial data type conversions.
"""

import logging
from collections.abc import Iterator
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

# Required columns in the input CSV
REQUIRED_COLUMNS = [
    "URL",
    "Versions",
    "Traffic rank",
    "On homepage",
    "Verified at",
    "Country",
    "Region",
    "Language",
    "Email address",
    "Email address (verified)",
    "Email address (safe)",
    "Phone number",
    "Skype",
    "WhatsApp",
    "Twitter",
    "Facebook",
    "Instagram",
    "GitHub",
    "TikTok",
    "YouTube",
    "Pinterest",
    "LinkedIn",
    "Owler",
    "Title",
    "Description",
    "Copyright",
    "Copyright year",
    "Responsive",
    "schema.org types",
    "Cert organisation",
    "Cert country",
    "Cert state",
    "Cert locality",
    "Cert issuer",
    "Cert protocol",
    "Cert expiry",
    "SPF record",
    "DMARC record",
    "SSL/TLS enabled",
    "Google Analytics ID",
    "Google AdSense ID",
    "Medianet ID",
    "Meta ID",
    "Optimizely ID",
    "Company name",
    "Inferred company name",
    "Stock symbol",
    "Industry",
    "About",
    "Locations",
    "Company size",
    "Company type",
    "Company founded",
    "Funding total",
    "Funding rounds",
    "People",
]

# Output columns in the specified order
OUTPUT_COLUMNS = [
    "Company name",
    "Inferred company name",
    "Traffic rank",
    "Verified at",
    "Country",
    "Industry",
    "URL",
    "On homepage",
    "Responsive",
    "Title",
    "About",
    "Description",
    "Email address",
    "Email address (verified)",
    "Email address (safe)",
    "Phone number",
    "WhatsApp",
    "LinkedIn",
    "People",
    "Copyright",
    "Copyright year",
    "Locations",
    "Company size",
    "Company type",
    "Company founded",
    "Twitter",
    "Facebook",
    "Instagram",
    "GitHub",
    "Skype",
    "TikTok",
    "YouTube",
    "Pinterest",
]


class CSVReader:
    """Chunked CSV reader with schema validation and type conversion."""

    @staticmethod
    def normalize_boolean_column(series: pd.Series, true_values: list[str]) -> pd.Series:
        """
        Normalize boolean column to Python boolean values.

        Args:
            series: Input pandas Series
            true_values: List of values that should map to True (case-insensitive)

        Returns:
            Series with Python boolean (True/False) values
        """
        normalized = series.astype(str).str.strip().str.lower()
        return normalized.isin(true_values)

    def __init__(self, file_path: Path, chunk_size: int = 50000, sample_rows: int = 0):
        """
        Initialize CSV reader.

        Args:
            file_path: Path to input CSV file
            chunk_size: Number of rows per chunk
            sample_rows: If > 0, only read first N rows total
        """
        self.file_path = file_path
        self.chunk_size = chunk_size
        self.sample_rows = sample_rows
        self.total_rows_read = 0
        self.total_rows_dropped_traffic = 0
        self.total_rows_dropped_verified = 0

        # Validate schema
        self._validate_schema()

    def _validate_schema(self):
        """Validate that all required columns exist in the CSV."""
        logger.info(f"Validating schema for: {self.file_path}")

        # Read only headers
        sample_df = pd.read_csv(self.file_path, nrows=0)
        actual_columns = set(sample_df.columns)
        required_columns = set(REQUIRED_COLUMNS)

        missing_columns = required_columns - actual_columns
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {sorted(missing_columns)}\n"
                f"Found {len(actual_columns)} columns, expected {len(required_columns)}"
            )

        logger.info(f"Schema validated: {len(actual_columns)} columns found")

    def read_chunks(self) -> Iterator[pd.DataFrame]:
        """
        Read CSV in chunks with type conversions and validation.

        Yields:
            pd.DataFrame: Processed chunk with cleaned data

        The yielded DataFrame will have:
        - Traffic rank converted to int64 (invalid rows dropped)
        - Verified at converted to datetime64 (invalid rows dropped)
        - On homepage and Responsive converted to bool
        - Country stripped of whitespace
        """
        logger.info(f"Starting chunked read: {self.file_path}")
        logger.info(f"Chunk size: {self.chunk_size}")
        if self.sample_rows > 0:
            logger.info(f"Sample mode: Reading first {self.sample_rows} rows")

        # Determine nrows parameter
        nrows = self.sample_rows if self.sample_rows > 0 else None

        chunk_iterator = pd.read_csv(
            self.file_path,
            chunksize=self.chunk_size,
            nrows=nrows,
            low_memory=False,
        )

        for chunk_num, chunk in enumerate(chunk_iterator, start=1):
            rows_before = len(chunk)
            self.total_rows_read += rows_before

            logger.info(f"Processing chunk {chunk_num} ({rows_before} rows)")

            # Convert Traffic rank to numeric
            chunk["Traffic rank"] = pd.to_numeric(
                chunk["Traffic rank"], errors="coerce"
            )
            invalid_traffic = chunk["Traffic rank"].isna()
            dropped_traffic = invalid_traffic.sum()
            if dropped_traffic > 0:
                logger.warning(
                    f"Chunk {chunk_num}: Dropping {dropped_traffic} rows with invalid Traffic rank"
                )
                self.total_rows_dropped_traffic += dropped_traffic
                chunk = chunk[~invalid_traffic]

            # Convert Verified at to datetime
            chunk["Verified at"] = pd.to_datetime(chunk["Verified at"], errors="coerce")
            invalid_verified = chunk["Verified at"].isna()
            dropped_verified = invalid_verified.sum()
            if dropped_verified > 0:
                logger.warning(
                    f"Chunk {chunk_num}: Dropping {dropped_verified} rows with invalid Verified at"
                )
                self.total_rows_dropped_verified += dropped_verified
                chunk = chunk[~invalid_verified]

            # Convert boolean fields - normalize to Python booleans
            # Accept "yes", "true", "1" (case-insensitive) as True, all other values as False
            chunk["On homepage"] = self.normalize_boolean_column(
                chunk["On homepage"], ["yes", "true", "1"]
            )
            chunk["Responsive"] = self.normalize_boolean_column(
                chunk["Responsive"], ["yes", "true", "1"]
            )

            # Clean Country field (strip whitespace)
            chunk["Country"] = chunk["Country"].astype(str).str.strip()

            # Clean Industry and Company size
            chunk["Industry"] = chunk["Industry"].astype(str).str.strip()
            chunk["Company size"] = chunk["Company size"].astype(str).str.strip()

            rows_after = len(chunk)
            logger.info(f"Chunk {chunk_num} cleaned: {rows_after} rows kept")

            if rows_after > 0:
                yield chunk

        logger.info(f"Total rows read: {self.total_rows_read}")
        logger.info(
            f"Total rows dropped (invalid Traffic rank): {self.total_rows_dropped_traffic}"
        )
        logger.info(
            f"Total rows dropped (invalid Verified at): {self.total_rows_dropped_verified}"
        )

    def get_stats(self) -> dict:
        """
        Get reading statistics.

        Returns:
            dict: Statistics about rows read and dropped
        """
        return {
            "total_rows_read": self.total_rows_read,
            "total_rows_dropped_traffic": self.total_rows_dropped_traffic,
            "total_rows_dropped_verified": self.total_rows_dropped_verified,
            "total_rows_kept": self.total_rows_read
            - self.total_rows_dropped_traffic
            - self.total_rows_dropped_verified,
        }
