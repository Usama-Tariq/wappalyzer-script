#!/usr/bin/env python3
"""
Priority-based sorting script for CSV analytics output.

Takes the output from run_analytics.py and applies priority-based
sorting based on data completeness tiers defined in priority_rules.json.

Usage:
    # Using environment variables (.env)
    python scripts/priority_sort.py
    
    # Override with command-line arguments
    python scripts/priority_sort.py --input data/output/GB.csv --output data/output/GB_prioritized.csv
    
    # Dry run (show stats without writing)
    python scripts/priority_sort.py --dry-run
"""

import argparse
import logging
import sys
from pathlib import Path

# Add src to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from analytics_tool.config import load_config
from analytics_tool.priority import PriorityEngine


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


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Apply priority-based sorting to CSV analytics output"
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Input CSV file (overrides PRIORITY_INPUT_CSV env variable)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output CSV file (overrides PRIORITY_OUTPUT_CSV env variable)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Priority rules JSON file (overrides PRIORITY_RULES_FILE env variable)",
    )
    parser.add_argument(
        "--keep-priority",
        action="store_true",
        help="Keep _priority column in output (overrides PRIORITY_KEEP_DEBUG_COLUMN)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show statistics without writing output"
    )
    return parser.parse_args()


def get_config_from_env():
    """
    Get priority sorting configuration from environment variables.

    Returns:
        dict: Configuration dictionary
    """
    import os
    from dotenv import load_dotenv

    load_dotenv()

    # Determine project root
    config_root = Path(__file__).parent.parent

    # Get configuration
    enabled = os.getenv("PRIORITY_ENABLED", "false").lower() == "true"
    
    rules_file = os.getenv("PRIORITY_RULES_FILE")
    if rules_file:
        rules_file = Path(rules_file)
        # Check if it's a project-relative path (e.g., /config/...)
        if str(rules_file).startswith("/") and not rules_file.exists():
            # Try resolving from project root
            rules_file = config_root / str(rules_file).lstrip("/")
    else:
        # Default to config/priority_rules.json
        rules_file = config_root / "config" / "priority_rules.json"

    input_csv = os.getenv("PRIORITY_INPUT_CSV")
    if input_csv:
        input_csv = Path(input_csv)
        # Check if it's a project-relative path (e.g., /data/..., /config/...)
        # These look absolute but should be relative to project root
        if str(input_csv).startswith("/") and not input_csv.exists():
            # Try resolving from project root
            input_csv = config_root / str(input_csv).lstrip("/")

    output_csv = os.getenv("PRIORITY_OUTPUT_CSV")
    if output_csv:
        output_csv = Path(output_csv)
        # Check if it's a project-relative path
        if str(output_csv).startswith("/") and not Path(output_csv).parent.exists():
            # Try resolving from project root
            output_csv = config_root / str(output_csv).lstrip("/")

    keep_column = os.getenv("PRIORITY_KEEP_DEBUG_COLUMN", "true").lower() == "true"
    log_level = os.getenv("ANALYTICS_LOG_LEVEL", "INFO").upper()

    return {
        "enabled": enabled,
        "rules_file": rules_file,
        "input_csv": input_csv,
        "output_csv": output_csv,
        "keep_priority_column": keep_column,
        "log_level": log_level,
    }


def auto_generate_output_path(input_csv: Path) -> Path:
    """
    Auto-generate output CSV path from input path.
    
    Format: {input_stem}_prioritized.csv
    Example: wordpress__GB.csv -> wordpress__GB_prioritized.csv

    Args:
        input_csv: Input CSV path

    Returns:
        Path: Auto-generated output path
    """
    parent = input_csv.parent
    stem = input_csv.stem
    return parent / f"{stem}_prioritized.csv"


def main():
    """Main priority sorting execution."""
    print("=" * 80)
    print("Priority Sorting Script - Data Completeness Based Sorting")
    print("=" * 80)
    print()

    # Parse arguments
    args = parse_args()

    # Load configuration from environment
    env_config = get_config_from_env()
    setup_logging(env_config["log_level"])
    logger = logging.getLogger(__name__)

    # Override with command-line arguments
    rules_file = args.config or env_config["rules_file"]
    input_csv = args.input or env_config["input_csv"]
    output_csv = args.output or env_config["output_csv"]
    keep_priority_column = args.keep_priority or env_config["keep_priority_column"]

    # Validate input
    if not input_csv:
        logger.error("No input CSV specified. Set PRIORITY_INPUT_CSV or use --input")
        sys.exit(1)

    if not input_csv.exists():
        logger.error(f"Input CSV not found: {input_csv}")
        sys.exit(1)

    # Auto-generate output path if not specified
    if not output_csv:
        output_csv = auto_generate_output_path(input_csv)
        logger.info(f"Auto-generated output path: {output_csv}")

    # Validate rules file
    if not rules_file.exists():
        logger.error(f"Priority rules file not found: {rules_file}")
        logger.error("Create config/priority_rules.json or set PRIORITY_RULES_FILE")
        sys.exit(1)

    logger.info("Configuration loaded successfully")
    logger.info(f"Input:        {input_csv}")
    logger.info(f"Output:       {output_csv}")
    logger.info(f"Rules:        {rules_file}")
    logger.info(f"Keep column:  {keep_priority_column}")

    print()
    print("-" * 80)
    print("Loading data and priority rules...")
    print("-" * 80)
    print()

    # Load DataFrame
    try:
        import pandas as pd

        logger.info(f"Reading input CSV: {input_csv}")
        df = pd.read_csv(input_csv)
        logger.info(f"Loaded {len(df)} rows")
    except Exception as e:
        logger.error(f"Failed to read input CSV: {e}", exc_info=True)
        sys.exit(2)

    # Initialize PriorityEngine
    try:
        engine = PriorityEngine(rules_file)
    except Exception as e:
        logger.error(f"Failed to initialize PriorityEngine: {e}", exc_info=True)
        sys.exit(3)

    print()
    print("-" * 80)
    print("Assigning priorities...")
    print("-" * 80)
    print()

    # Assign priorities
    try:
        df = engine.assign_priorities(df)
    except Exception as e:
        logger.error(f"Failed to assign priorities: {e}", exc_info=True)
        sys.exit(4)

    print()
    print("-" * 80)
    print("Sorting by priority and traffic rank...")
    print("-" * 80)
    print()

    # Sort
    try:
        remove_priority = not keep_priority_column
        df = engine.sort_by_priority(df, remove_priority_col=remove_priority)
    except Exception as e:
        logger.error(f"Failed to sort DataFrame: {e}", exc_info=True)
        sys.exit(5)

    # Get statistics
    stats = engine.get_stats()

    print()
    print("=" * 80)
    print("PRIORITY SORTING COMPLETE - STATISTICS")
    print("=" * 80)
    print()

    print("Tier Distribution:")
    for tier, count in stats["tier_distribution"].items():
        percentage = (count / stats["total_rows"]) * 100 if stats["total_rows"] > 0 else 0
        tier_desc = f"Tier {tier}" if tier < 999 else "Unmatched"
        print(f"  {tier_desc:15} {count:7,} rows ({percentage:5.1f}%)")
    print()
    print(f"Total rows processed:  {stats['total_rows']:,}")
    print()

    # Write output (unless dry run)
    if args.dry_run:
        print("=" * 80)
        print("DRY RUN - No output written")
        print("=" * 80)
        logger.info("Dry run mode: skipping output")
    else:
        print("-" * 80)
        print("Writing output...")
        print("-" * 80)
        print()

        try:
            # Ensure output directory exists
            output_csv.parent.mkdir(parents=True, exist_ok=True)

            # Write CSV
            df.to_csv(output_csv, index=False)
            logger.info(f"Output written: {output_csv}")
            print(f"✓ Output: {output_csv}")
            print(f"  Rows: {len(df):,}")
            print(f"  Columns: {len(df.columns)}")
        except Exception as e:
            logger.error(f"Failed to write output: {e}", exc_info=True)
            sys.exit(6)

        print()
        print("=" * 80)
        print("SUCCESS - Priority sorting completed successfully")
        print("=" * 80)

    sys.exit(0)


if __name__ == "__main__":
    main()
