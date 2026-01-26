"""
Priority Engine for assigning priority tiers based on data completeness.

This module provides the PriorityEngine class which reads priority rules
from a JSON configuration and assigns priority tiers to DataFrame rows
based on contact field completeness.
"""

import json
import logging
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


class PriorityEngine:
    """Assigns priority tiers based on data completeness rules."""

    def __init__(self, rules_file: Path):
        """
        Initialize priority engine with rules from JSON file.

        Args:
            rules_file: Path to priority_rules.json configuration file

        Raises:
            FileNotFoundError: If rules file doesn't exist
            ValueError: If rules file is invalid
        """
        self.rules_file = rules_file
        self.rules = self._load_rules()
        self.tier_stats = defaultdict(int)

    def _load_rules(self) -> dict[str, Any]:
        """
        Load and validate priority rules from JSON file.

        Returns:
            dict: Validated priority rules

        Raises:
            FileNotFoundError: If rules file doesn't exist
            ValueError: If JSON is invalid or missing required fields
        """
        if not self.rules_file.exists():
            raise FileNotFoundError(f"Priority rules file not found: {self.rules_file}")

        try:
            with open(self.rules_file, "r", encoding="utf-8") as f:
                rules = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in rules file: {e}")

        # Validate required fields
        if "tiers" not in rules:
            raise ValueError("Priority rules must contain 'tiers' field")

        if not isinstance(rules["tiers"], list) or len(rules["tiers"]) == 0:
            raise ValueError("'tiers' must be a non-empty list")

        # Validate each tier
        tier_numbers = set()
        for tier_config in rules["tiers"]:
            if "tier" not in tier_config or "conditions" not in tier_config:
                raise ValueError("Each tier must have 'tier' and 'conditions' fields")

            tier_num = tier_config["tier"]
            if tier_num in tier_numbers:
                raise ValueError(f"Duplicate tier number: {tier_num}")
            tier_numbers.add(tier_num)

        logger.info(f"Loaded {len(rules['tiers'])} priority tiers from {self.rules_file}")
        return rules

    def assign_priorities(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add _priority column to DataFrame based on tier matching.

        For each row, checks tiers in order and assigns the first matching tier.
        If no tier matches, assigns unmatchedTier (default: 999).

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with _priority column added
        """
        logger.info(f"Assigning priorities to {len(df)} rows...")

        # Reset stats
        self.tier_stats.clear()

        # Get unmatched tier value
        unmatched_tier = self.rules.get("unmatchedTier", 999)

        # Initialize priority column
        priorities = []

        # Process each row
        for idx, row in df.iterrows():
            assigned_tier = None

            # Check each tier in order
            for tier_config in self.rules["tiers"]:
                if self._check_tier_match(row, tier_config["conditions"]):
                    assigned_tier = tier_config["tier"]
                    break

            # If no match, use unmatched tier
            if assigned_tier is None:
                assigned_tier = unmatched_tier

            priorities.append(assigned_tier)
            self.tier_stats[assigned_tier] += 1

        # Add priority column
        df["_priority"] = priorities

        logger.info(f"Priority assignment complete. Distribution: {dict(self.tier_stats)}")
        return df

    def _check_tier_match(self, row: pd.Series, conditions: dict) -> bool:
        """
        Check if a row matches all conditions for a tier.

        Args:
            row: DataFrame row
            conditions: Dict of column -> condition mappings

        Returns:
            bool: True if all conditions match, False otherwise
        """
        for column, condition_spec in conditions.items():
            # Check if column exists
            if column not in row.index:
                logger.warning(f"Column '{column}' not found in DataFrame, treating as False")
                return False

            # Get the value
            value = row[column]

            # Check the condition
            if not self._check_condition(value, condition_spec):
                return False

        # All conditions matched
        return True

    def _check_condition(self, value: Any, condition_spec: dict) -> bool:
        """
        Check if a value matches a condition specification.

        Currently supports:
        - not_empty: checks if value is not NaN/None/empty string

        Args:
            value: Value to check
            condition_spec: Condition specification dict

        Returns:
            bool: True if condition matches
        """
        # Handle not_empty condition
        if "not_empty" in condition_spec:
            should_not_be_empty = condition_spec["not_empty"]
            is_empty = pd.isna(value) or (isinstance(value, str) and value.strip() == "")

            if should_not_be_empty:
                return not is_empty
            else:
                return is_empty

        # If no recognized condition, default to True
        logger.warning(f"Unknown condition spec: {condition_spec}, defaulting to True")
        return True

    def sort_by_priority(
        self, df: pd.DataFrame, remove_priority_col: bool = False
    ) -> pd.DataFrame:
        """
        Sort DataFrame by priority and traffic rank.

        Args:
            df: DataFrame with _priority column
            remove_priority_col: If True, remove _priority column after sorting

        Returns:
            Sorted DataFrame
        """
        if "_priority" not in df.columns:
            raise ValueError("DataFrame must have _priority column")

        # Get sort configuration
        sort_columns = self.rules.get("sort_columns", ["_priority", "Traffic rank"])
        sort_order = self.rules.get("sort_order", ["asc", "desc"])

        # Convert sort order to boolean ascending list
        ascending = [order == "asc" for order in sort_order]

        logger.info(f"Sorting by {sort_columns} with order {sort_order}")

        # Sort
        sorted_df = df.sort_values(by=sort_columns, ascending=ascending)

        # Remove priority column if requested
        if remove_priority_col:
            sorted_df = sorted_df.drop(columns=["_priority"])
            logger.info("Removed _priority column from output")

        return sorted_df

    def get_stats(self) -> dict:
        """
        Get priority assignment statistics.

        Returns:
            dict: Statistics about tier distribution
        """
        total_rows = sum(self.tier_stats.values())
        return {
            "tier_distribution": dict(sorted(self.tier_stats.items())),
            "total_rows": total_rows,
        }
