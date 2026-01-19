"""
Filter engine for applying JSON-based filters to DataFrames.

Supports operators: eq, ne, contains, in, lt, lte, gt, gte, is_empty, not_empty
Supports negation via "negate": true
"""

import logging
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


class FilterEngine:
    """JSON-based filter engine for DataFrame filtering."""

    def __init__(self, filters: dict[str, Any]):
        """
        Initialize filter engine.

        Args:
            filters: Dictionary of column -> filter conditions
                     Example: {"Country": {"in": ["US", "CA"], "not_empty": true}}
        """
        self.filters = filters
        self.total_rows_filtered = 0

    def apply(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply all filters to DataFrame.

        Args:
            df: Input DataFrame

        Returns:
            pd.DataFrame: Filtered DataFrame
        """
        if not self.filters:
            return df

        rows_before = len(df)
        mask = pd.Series([True] * len(df), index=df.index)

        for column, conditions in self.filters.items():
            if column not in df.columns:
                logger.warning(f"Filter column '{column}' not in DataFrame, skipping")
                continue

            column_mask = self._apply_column_filter(df, column, conditions)
            mask &= column_mask

        result = df[mask]
        rows_after = len(result)
        rows_filtered = rows_before - rows_after

        if rows_filtered > 0:
            logger.debug(f"Filtered out {rows_filtered} rows")
            self.total_rows_filtered += rows_filtered

        return result

    def _apply_column_filter(
        self, df: pd.DataFrame, column: str, conditions: dict
    ) -> pd.Series:
        """
        Apply filter conditions to a single column.

        Args:
            df: Input DataFrame
            column: Column name
            conditions: Filter conditions dict

        Returns:
            pd.Series: Boolean mask
        """
        series = df[column]
        mask = pd.Series([True] * len(df), index=df.index)
        negate = conditions.get("negate", False)

        for operator, value in conditions.items():
            if operator == "negate":
                continue

            if operator == "eq":
                if series.dtype == "object":  # String comparison case-insensitive
                    op_mask = series.astype(str).str.lower() == str(value).lower()
                else:
                    op_mask = series == value

            elif operator == "ne":
                if series.dtype == "object":
                    op_mask = series.astype(str).str.lower() != str(value).lower()
                else:
                    op_mask = series != value

            elif operator == "contains":
                # Case-insensitive substring match
                op_mask = (
                    series.astype(str).str.lower().str.contains(str(value).lower())
                )

            elif operator == "in":
                if series.dtype == "object":
                    # Case-insensitive list match
                    value_lower = [str(v).lower() for v in value]
                    op_mask = series.astype(str).str.lower().isin(value_lower)
                else:
                    op_mask = series.isin(value)

            elif operator == "lt":
                op_mask = series < self._convert_value(series, value)

            elif operator == "lte":
                op_mask = series <= self._convert_value(series, value)

            elif operator == "gt":
                op_mask = series > self._convert_value(series, value)

            elif operator == "gte":
                op_mask = series >= self._convert_value(series, value)

            elif operator == "is_empty":
                if value:
                    # Check for NaN, None, or empty string
                    op_mask = series.isna() | (series.astype(str).str.strip() == "")
                else:
                    op_mask = ~(series.isna() | (series.astype(str).str.strip() == ""))

            elif operator == "not_empty":
                if value:
                    # Has value (not NaN, not empty)
                    op_mask = ~(series.isna() | (series.astype(str).str.strip() == ""))
                else:
                    op_mask = series.isna() | (series.astype(str).str.strip() == "")

            else:
                logger.warning(f"Unknown operator '{operator}', skipping")
                continue

            # Handle NaN in mask (treat as False)
            op_mask = op_mask.fillna(False)

            mask &= op_mask

        # Apply negation if specified
        if negate:
            mask = ~mask

        return mask

    def _convert_value(self, series: pd.Series, value: Any) -> Any:
        """
        Convert filter value to match series dtype.

        Args:
            series: Pandas Series
            value: Filter value

        Returns:
            Converted value
        """
        # Handle datetime conversion
        if pd.api.types.is_datetime64_any_dtype(series) and isinstance(value, str):
            try:
                return pd.to_datetime(value)
            except Exception:
                logger.warning(f"Could not convert '{value}' to datetime")
                return value

        # Handle numeric conversion
        if pd.api.types.is_numeric_dtype(series):
            try:
                return float(value) if "." in str(value) else int(value)
            except (ValueError, TypeError):
                logger.warning(f"Could not convert '{value}' to number")
                return value

        return value

    def get_stats(self) -> dict:
        """
        Get filtering statistics.

        Returns:
            dict: Statistics about filtered rows
        """
        return {"total_rows_filtered": self.total_rows_filtered}
