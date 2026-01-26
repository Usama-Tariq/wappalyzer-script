# CSV Analytics Tool

Production-grade data analytics tool for processing large CSV files with Pandas chunked reading, JSON-based filtering, and per-country output generation.

## Features

- ✅ Memory-bounded chunked processing (never loads entire dataset)
- ✅ Schema validation with fail-fast error handling
- ✅ JSON-based flexible filtering (eq, ne, contains, in, ranges, empty checks)
- ✅ Multi-country support (rows appear in all matching country outputs)
- ✅ Streaming per-country CSV writers with incremental sorting
- ✅ Automatic summary generation (counts by Country and Industry)
- ✅ Comprehensive progress logging and statistics
- ✅ Strict PEP8 compliance with ruff and black
- ✅ Cross-platform (Mac/Linux/Windows)

## Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure

```bash
# Copy example .env
cp .env.example .env

# Edit .env with your settings
# At minimum, set:
#   ANALYTICS_INPUT_CSV=/path/to/your/input.csv
#   ANALYTICS_OUTPUT_DIR=/path/to/output
#   ANALYTICS_COUNTRIES=DE,IR
```

### 3. Run

```bash
# Run the analytics pipeline
python scripts/run_analytics.py

# Or use Makefile
make run
```

## Configuration

All configuration is via environment variables in `.env` file:

| Variable | Description | Example |
|----------|-------------|---------|
| `ANALYTICS_INPUT_CSV` | Path to input CSV | `/path/to/data.csv` |
| `ANALYTICS_OUTPUT_DIR` | Output directory | `/path/to/output` |
| `ANALYTICS_COUNTRIES` | Countries to process (comma-separated) | `DE,IR,US` |
| `ANALYTICS_COUNTRY_DELIMITER` | Delimiter for multi-country values | `;` |
| `ANALYTICS_CHUNK_SIZE` | Rows per chunk (default: 50000) | `50000` |
| `ANALYTICS_SAMPLE_ROWS` | Sample first N rows (0 = all) | `0` |
| `ANALYTICS_FILTERS_JSON` | JSON filter criteria | See below |
| `ANALYTICS_LOG_LEVEL` | Logging level | `INFO` |

### Filter Examples

```json
{
  "Traffic rank": {"gte": 1000, "lte": 100000},
  "Industry": {"contains": "software"},
  "Company size": {"in": ["51-200", "201-500"]},
  "Country": {"not_empty": true}
}
```

## Priority Sorting (Optional)

Apply priority-based sorting to output files based on contact data completeness.

### Configuration

Priority rules are defined in `config/priority_rules.json`. Enable in `.env`:

```bash
PRIORITY_ENABLED=true
PRIORITY_RULES_FILE=/config/priority_rules.json
PRIORITY_INPUT_CSV=/data/output/<input_file>.csv
```

### Usage

```bash
# Run analytics only
make run

# Run priority sorting only
make priority

# Run both (recommended)
make run-full
```

### Priority Tiers

Records are sorted by priority tier (1-7) based on contact field completeness, then by traffic rank (descending):

1. LinkedIn + Phone + All 3 Emails
2. LinkedIn + Phone + Verified Emails  
3. LinkedIn + Phone + Email
4. LinkedIn + Phone
5. LinkedIn + All 3 Emails
6. LinkedIn + Verified Emails
7. LinkedIn + Email

## Output Files

For each requested country:
- `{INPUT}__{COUNTRY}.csv` - Filtered and sorted data
- `{INPUT}__{COUNTRY}__summary.csv` - Summary statistics (totals, industry breakdown)
- `{INPUT}__{COUNTRY}_prioritized.csv` - Priority-sorted output (if enabled)

## Development

### Code Quality

```bash
# Lint code
make lint

# Format code
make format

# Check (no changes)
make check
```

### Jupyter Development

```bash
# Start Jupyter
jupyter notebook

# Open notebooks/dev_exploration.ipynb
# The notebook has examples for testing modules
```

## Project Structure

```
wapplyzer-data/
├── src/analytics_tool/     # Core library
│   ├── config.py          # Configuration loader
│   ├── reader.py          # Chunked CSV reader
│   ├── filters.py         # JSON filter engine
│   ├── writer.py          # Per-country writers
│   └── aggregator.py      # Summary generator
├── scripts/
│   └── run_analytics.py   # Main entry point
├── notebooks/             # Development/testing
├── .env.example           # Example configuration
├── requirements.txt       # Dependencies
├── Makefile              # Common commands
└── README.md             # This file
```

## Requirements

- Python 3.13+
- pandas >= 2.2.0
- python-dotenv >= 1.0.0

See `requirements.txt` for full list.

## License

Proprietary - Internal Use Only
