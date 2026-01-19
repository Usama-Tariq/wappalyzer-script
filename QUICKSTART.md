# Quick Start Guide

## Setup (One-Time)

```bash
# 1. Create virtual environment
python3 -m venv .venv

# 2. Activate environment
source .venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

## Configuration

```bash
# 1. Copy example .env
cp .env.example .env

# 2. Edit .env with your settings
# Minimum required:
#   ANALYTICS_INPUT_CSV=/data/wordpress.csv  # Relative to project root
#   ANALYTICS_OUTPUT_DIR=/data/output
#   ANALYTICS_COUNTRIES=DE,IR
```

## Run Analytics

```bash
# Activate environment (if not already active)
source .venv/bin/activate

# Run the pipeline
python scripts/run_analytics.py
```

## Development (Jupyter)

```bash
# Start Jupyter
jupyter notebook

# Open: notebooks/dev_exploration.ipynb
# This notebook has 16 cells for testing all modules
```

## Common Commands

```bash
make lint      # Check code quality
make format    # Auto-format code
make run       # Run analytics
make clean     # Clean temp files
make help      # Show all commands
```

## Directory Structure

```
wapplyzer-data/
├── src/analytics_tool/     # Core library
│   ├── config.py          # Configuration
│   ├── reader.py          # CSV reader  
│   ├── filters.py         # Filter engine
│   ├── writer.py          # Output writers
│   └── aggregator.py      # Summaries
├── scripts/
│   └── run_analytics.py   # Main script
├── notebooks/
│   └── dev_exploration.ipynb  # Development notebook
├── data/                  # Your data files
│   ├── wordpress.csv      # Input
│   └── output/            # Results
└── .env                   # Configuration
```

## Troubleshooting

**Import errors:**
```bash
# Make sure venv is activated
source .venv/bin/activate
```

**Path errors:**
```bash
# Use relative paths in .env:
ANALYTICS_INPUT_CSV=/data/wordpress.csv  # NOT full path
```

**No output:**
```bash
# Check filters - they might be too restrictive
# Set ANALYTICS_FILTERS_JSON={} to disable
```
