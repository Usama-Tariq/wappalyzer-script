# Filename Prefix Feature

## Overview

Output files now include the input CSV filename as a prefix for clarity when processing multiple datasets.

## Pattern

**Old format:**
- `GB.csv`
- `GB__summary.csv`

**New format:**
- `wordpress__GB.csv`
- `wordpress__GB__summary.csv`

## Implementation

The input CSV basename is automatically extracted and used as a prefix:

```python
# From: /data/wordpress.csv
# Basename: "wordpress"
# Outputs: wordpress__GB.csv, wordpress__IR.csv, etc.
```

## Benefits

1. **Multi-dataset clarity**: Easy to identify which input file generated which outputs
2. **Batch processing**: Process multiple CSV files to same output directory without conflicts
3. **Organized outputs**: Clear provenance of each output file

## Example

```bash
# Input
ANALYTICS_INPUT_CSV=/data/wordpress.csv
ANALYTICS_COUNTRIES=GB,US,DE

# Outputs created:
data/output/wordpress__GB.csv
data/output/wordpress__GB__summary.csv
data/output/wordpress__US.csv
data/output/wordpress__US__summary.csv
data/output/wordpress__DE.csv
data/output/wordpress__DE__summary.csv
```

## Temp Files

Temporary files also use the prefix pattern (hidden):
- `.wordpress__GB.tmp.csv`
- `.wordpress__US.tmp.csv`

These are automatically cleaned up after finalization.
