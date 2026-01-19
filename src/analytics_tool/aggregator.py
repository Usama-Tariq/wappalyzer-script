"""
Summary aggregator for group-by statistics.

Generates summary CSV files with counts by Country and Industry.
"""

import logging
from collections import defaultdict
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class SummaryAggregator:
    """Incremental aggregator for summary statistics."""

    def __init__(self, output_dir: Path, countries: list[str], filename_prefix: str = ""):
        """
        Initialize summary aggregator.

        Args:
            output_dir: Output directory for summary files
            countries: List of countries
            filename_prefix: Prefix for output filenames (e.g., input CSV basename)
        """
        self.output_dir = output_dir
        self.countries = countries
        self.filename_prefix = filename_prefix

        # Aggregation dictionaries per country
        # Structure: {country: {industry: count}}
        self.country_industry_counts: dict[str, dict[str, int]] = {
            country: defaultdict(int) for country in countries
        }
        self.country_totals: dict[str, int] = dict.fromkeys(countries, 0)

    def add_chunk(self, chunk: pd.DataFrame, country: str):
        """
        Add chunk data to aggregations for a specific country.

        Args:
            chunk: DataFrame chunk (already filtered for country)
            country: Country code
        """
        if country not in self.countries:
            return

        # Count rows
        self.country_totals[country] += len(chunk)

        # Aggregate by Industry
        industry_counts = chunk["Industry"].value_counts()
        for industry, count in industry_counts.items():
            self.country_industry_counts[country][industry] += count

    def write_summaries(self):
        """Write summary CSV files for all countries."""
        logger.info("Writing summary files...")

        for country in self.countries:
            self._write_country_summary(country)

        logger.info("All summary files written")

    def _write_country_summary(self, country: str):
        """
        Write summary CSV for a country.

        Args:
            country: Country code
        """
        prefix = f"{self.filename_prefix}__" if self.filename_prefix else ""
        output_file = self.output_dir / f"{prefix}{country}__summary.csv"

        # Build summary data
        summary_rows = []

        # Overall total
        summary_rows.append(
            {"Metric": "Total Records", "Value": self.country_totals[country]}
        )
        summary_rows.append({"Metric": "Country", "Value": country})

        # Create DataFrame for overview
        overview_df = pd.DataFrame(summary_rows)

        # Industry breakdown
        industry_data = []
        for industry, count in sorted(
            self.country_industry_counts[country].items(), key=lambda x: -x[1]
        ):
            industry_data.append({"Industry": industry, "Count": count})

        industry_df = pd.DataFrame(industry_data)

        # Write both sections to CSV
        # We'll write them as two separate "tables" with a blank line
        with output_file.open("w", encoding="utf-8") as f:
            # Write overview
            overview_df.to_csv(f, index=False)

            # Blank line
            f.write("\n")

            # Write industry breakdown
            if not industry_df.empty:
                industry_df.to_csv(f, index=False)

        logger.info(
            f"Wrote {country}__summary.csv "
            f"({self.country_totals[country]} total, "
            f"{len(industry_data)} industries)"
        )

    def get_stats(self) -> dict:
        """
        Get aggregation statistics.

        Returns:
            dict: Summary statistics
        """
        return {
            "country_totals": self.country_totals.copy(),
            "total_industries": sum(
                len(industries) for industries in self.country_industry_counts.values()
            ),
        }
