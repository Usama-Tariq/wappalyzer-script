"""
Country-based output writer with streaming and buffering.

Handles per-country output files with memory-bounded buffering,
incremental sorting, and final merge.
"""

import logging
from pathlib import Path

import pandas as pd

from .reader import OUTPUT_COLUMNS

logger = logging.getLogger(__name__)


class CountryWriter:
    """Streaming writer for per-country CSV outputs."""

    def __init__(
        self,
        output_dir: Path,
        countries: list[str],
        country_delimiter: str = ";",
        buffer_threshold: int = 100000,
        filename_prefix: str = "",
    ):
        """
        Initialize country writer.

        Args:
            output_dir: Output directory for CSV files
            countries: List of requested countries
            country_delimiter: Delimiter for multi-country values
            buffer_threshold: Max rows in buffer before flushing
            filename_prefix: Prefix for output filenames (e.g., input CSV basename)
        """
        self.output_dir = output_dir
        self.countries = countries
        self.country_delimiter = country_delimiter
        self.buffer_threshold = buffer_threshold
        self.filename_prefix = filename_prefix

        # Buffers for each country
        self.buffers: dict[str, list[pd.DataFrame]] = {
            country: [] for country in countries
        }
        self.buffer_sizes: dict[str, int] = dict.fromkeys(countries, 0)
        self.total_counts: dict[str, int] = dict.fromkeys(countries, 0)

    def add_chunk(self, chunk: pd.DataFrame):
        """
        Add chunk to appropriate country buffers.

        Rows with multi-country values (e.g., "DE ; IR") are added to
        ALL matching country buffers, preserving the original Country value.

        Args:
            chunk: DataFrame chunk to add
        """
        for country in self.countries:
            # Filter rows that match this country
            country_rows = self._filter_for_country(chunk, country)

            if len(country_rows) == 0:
                continue

            # Keep only output columns
            country_rows = country_rows[OUTPUT_COLUMNS].copy()

            # Add to buffer
            self.buffers[country].append(country_rows)
            self.buffer_sizes[country] += len(country_rows)
            self.total_counts[country] += len(country_rows)

            logger.debug(
                f"Added {len(country_rows)} rows to {country} buffer "
                f"(total: {self.buffer_sizes[country]})"
            )

            # Flush if buffer exceeds threshold
            if self.buffer_sizes[country] >= self.buffer_threshold:
                self._flush_buffer(country)

    def _filter_for_country(self, chunk: pd.DataFrame, country: str) -> pd.DataFrame:
        """
        Filter chunk for rows matching a specific country.

        Handles multi-country values (e.g., "DE ; IR").
        Preserves original Country value.

        Args:
            chunk: Input DataFrame
            country: Country code to match

        Returns:
            pd.DataFrame: Filtered rows
        """

        def matches_country(country_value):
            """Check if country value matches target country."""
            if pd.isna(country_value):
                return False
            country_str = str(country_value).strip()
            if not country_str or country_str.lower() == "nan":
                return False

            # Split by delimiter and check for match
            countries_list = [
                c.strip().upper() for c in country_str.split(self.country_delimiter)
            ]
            return country.upper() in countries_list

        mask = chunk["Country"].apply(matches_country)
        return chunk[mask]

    def _flush_buffer(self, country: str):
        """
        Flush buffer for a country to temp file.

        Sorts buffer and merges with existing temp file if present.

        Args:
            country: Country code
        """
        if self.buffer_sizes[country] == 0:
            return

        logger.info(f"Flushing {country} buffer ({self.buffer_sizes[country]} rows)...")

        # Combine buffer chunks
        buffer_df = pd.concat(self.buffers[country], ignore_index=True)

        # Sort buffer
        buffer_df = self._sort_dataframe(buffer_df)

        # Temp file path
        prefix = f"{self.filename_prefix}__" if self.filename_prefix else ""
        temp_file = self.output_dir / f".{prefix}{country}.tmp.csv"

        if temp_file.exists():
            # Merge with existing temp file
            logger.debug(f"Merging with existing temp file: {temp_file}")
            existing_df = pd.read_csv(temp_file)
            combined_df = pd.concat([existing_df, buffer_df], ignore_index=True)
            combined_df = self._sort_dataframe(combined_df)
            combined_df.to_csv(temp_file, index=False, encoding="utf-8")
        else:
            # Write new temp file
            buffer_df.to_csv(temp_file, index=False, encoding="utf-8")

        # Clear buffer
        self.buffers[country] = []
        self.buffer_sizes[country] = 0

        logger.debug(f"Buffer flushed for {country}")

    def _sort_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Sort DataFrame by specified columns.

        Sort order:
        1. Traffic rank DESC (highest first)
        2. Verified at DESC (newest first)
        3. On homepage (True first)
        4. Responsive (True first)

        Args:
            df: DataFrame to sort

        Returns:
            pd.DataFrame: Sorted DataFrame
        """
        return df.sort_values(
            by=["Traffic rank", "Verified at", "On homepage", "Responsive"],
            ascending=[False, False, False, False],  # All descending/True first
        ).reset_index(drop=True)

    def finalize(self):
        """
        Finalize all country outputs.

        Flushes remaining buffers, performs final sort, and writes output files.
        """
        logger.info("Finalizing country outputs...")

        for country in self.countries:
            # Flush remaining buffer
            self._flush_buffer(country)

            # Final merge and write
            self._write_final_output(country)

        logger.info("All country outputs finalized")

    def _write_final_output(self, country: str):
        """
        Write final output CSV for a country.

        Args:
            country: Country code
        """
        prefix = f"{self.filename_prefix}__" if self.filename_prefix else ""
        temp_file = self.output_dir / f".{prefix}{country}.tmp.csv"
        output_file = self.output_dir / f"{prefix}{country}.csv"

        if temp_file.exists():
            # Read temp file
            df = pd.read_csv(temp_file)

            # Final sort
            df = self._sort_dataframe(df)

            # Write final output
            df.to_csv(output_file, index=False, encoding="utf-8")

            # Delete temp file
            temp_file.unlink()

            logger.info(
                f"Wrote {country}.csv ({len(df)} rows, {self.total_counts[country]} total processed)"
            )
        elif self.total_counts[country] == 0:
            # No data for this country, write empty file
            logger.warning(f"No data for country: {country}, writing empty file")
            pd.DataFrame(columns=OUTPUT_COLUMNS).to_csv(
                output_file, index=False, encoding="utf-8"
            )
        else:
            logger.warning(f"No output for {country} (unexpected state)")

    def get_stats(self) -> dict:
        """
        Get writing statistics.

        Returns:
            dict: Statistics per country
        """
        return {
            "country_counts": self.total_counts.copy(),
            "total_rows_written": sum(self.total_counts.values()),
        }
