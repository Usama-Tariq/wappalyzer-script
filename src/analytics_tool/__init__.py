"""
Analytics Tool Package.

Production-grade CSV analytics tool for processing large datasets with chunked reading,
filtering, per-country output streaming, and summary generation.
"""

__version__ = "1.0.0"
__author__ = "Usama Tariq"

from .aggregator import SummaryAggregator
from .config import load_config
from .filters import FilterEngine
from .reader import CSVReader
from .writer import CountryWriter

__all__ = [
    "load_config",
    "CSVReader",
    "FilterEngine",
    "CountryWriter",
    "SummaryAggregator",
]
