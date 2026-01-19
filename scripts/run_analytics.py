#!/usr/bin/env python3
"""
Main entry point for CSV Analytics Tool.

This script orchestrates the entire pipeline:
1. Load configuration from .env
2. Validate CSV schema
3. Read and process chunks
4. Apply filters
5. Route to country writers
6. Generate summaries
7. Report statistics

Usage:
    python scripts/run_analytics.py

Configuration is loaded from .env file in project root.
"""

import logging
import sys
from pathlib import Path

# Add src to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from analytics_tool.aggregator import SummaryAggregator
from analytics_tool.config import load_config
from analytics_tool.filters import FilterEngine
from analytics_tool.reader import CSVReader
from analytics_tool.writer import CountryWriter


def setup_logging(log_level: str):
    """
    Configure logging for the application.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="[%(asctime)s] %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def main():
    """Main pipeline execution."""
    print("=" * 80)
    print("CSV Analytics Tool - Production Grade Data Processing")
    print("=" * 80)
    print()

    # Load configuration
    try:
        config = load_config()
        setup_logging(config.log_level)
        logger = logging.getLogger(__name__)
        logger.info("Configuration loaded successfully")
    except Exception as e:
        print(f"ERROR: Configuration failed: {e}")
        sys.exit(1)

    # Initialize components
    logger.info("Initializing pipeline components...")

    try:
        # Extract input filename stem for output prefix
        filename_prefix = config.input_csv.stem  # e.g., "wordpress" from "wordpress.csv"

        reader = CSVReader(
            config.input_csv,
            chunk_size=config.chunk_size,
            sample_rows=config.sample_rows,
        )
        filter_engine = FilterEngine(config.filters)
        writer = CountryWriter(
            config.output_dir,
            countries=config.countries,
            country_delimiter=config.country_delimiter,
            filename_prefix=filename_prefix,
        )
        aggregator = SummaryAggregator(
            config.output_dir,
            countries=config.countries,
            filename_prefix=filename_prefix,
        )
    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        sys.exit(2)

    logger.info("Pipeline initialized successfully")
    logger.info(f"Input: {config.input_csv}")
    logger.info(f"Output: {config.output_dir}")
    logger.info(f"Countries: {config.countries}")
    logger.info(f"Chunk size: {config.chunk_size}")
    if config.sample_rows > 0:
        logger.info(f"Sample mode: {config.sample_rows} rows")
    if config.filters:
        logger.info(f"Filters: {len(config.filters)} column(s)")

    print()
    print("-" * 80)
    print("Processing chunks...")
    print("-" * 80)
    print()

    # Process chunks
    try:
        for chunk in reader.read_chunks():
            # Apply filters
            filtered_chunk = filter_engine.apply(chunk)

            if len(filtered_chunk) == 0:
                logger.debug("Chunk filtered out completely, skipping")
                continue

            # Add to country writers
            writer.add_chunk(filtered_chunk)

            # Update aggregations for each country
            for country in config.countries:
                country_chunk = writer._filter_for_country(filtered_chunk, country)
                if len(country_chunk) > 0:
                    aggregator.add_chunk(country_chunk, country)

    except Exception as e:
        logger.error(f"Processing failed: {e}", exc_info=True)
        sys.exit(3)

    # Finalize outputs
    print()
    print("-" * 80)
    print("Finalizing outputs...")
    print("-" * 80)
    print()

    try:
        writer.finalize()
        aggregator.write_summaries()
    except Exception as e:
        logger.error(f"Finalization failed: {e}", exc_info=True)
        sys.exit(4)

    # Report statistics
    print()
    print("=" * 80)
    print("PIPELINE COMPLETE - STATISTICS")
    print("=" * 80)
    print()

    reader_stats = reader.get_stats()
    filter_stats = filter_engine.get_stats()
    writer_stats = writer.get_stats()
    # aggregator_stats available if needed: aggregator.get_stats()

    print(f"Total rows read:               {reader_stats['total_rows_read']:,}")
    print(
        f"Dropped (invalid Traffic rank): {reader_stats['total_rows_dropped_traffic']:,}"
    )
    print(
        f"Dropped (invalid Verified at):  {reader_stats['total_rows_dropped_verified']:,}"
    )
    print(f"Filtered out (criteria):       {filter_stats['total_rows_filtered']:,}")
    print(f"Total rows kept:               {reader_stats['total_rows_kept']:,}")
    print()

    print("Per-country outputs:")
    for country in config.countries:
        count = writer_stats["country_counts"][country]
        print(f"  {country}.csv: {count:,} rows")
    print()

    print(f"Total rows written:            {writer_stats['total_rows_written']:,}")
    print()

    print("Output files:")
    filename_prefix = config.input_csv.stem
    for country in config.countries:
        prefix = f"{filename_prefix}__" if filename_prefix else ""
        main_file = config.output_dir / f"{prefix}{country}.csv"
        summary_file = config.output_dir / f"{prefix}{country}__summary.csv"
        if main_file.exists():
            print(f"  ✓ {main_file}")
        if summary_file.exists():
            print(f"  ✓ {summary_file}")
    print()

    print("=" * 80)
    print("SUCCESS - Pipeline completed successfully")
    print("=" * 80)

    sys.exit(0)


if __name__ == "__main__":
    main()
