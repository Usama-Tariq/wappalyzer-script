.PHONY: help lint format check test run clean
help:
	@echo "Available commands:"
	@echo "  make lint      - Run ruff linter"
	@echo "  make format    - Run black formatter"
	@echo "  make check     - Run lint + format check (no changes)"
	@echo "  make run       - Run analytics script"
	@echo "  make clean     - Clean temporary files"
lint:
	ruff check src/ scripts/
format:
	black src/ scripts/
check:
	ruff check src/ scripts/
	black --check src/ scripts/
run:
	python scripts/run_analytics.py
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	rm -rf .ruff_cache
	