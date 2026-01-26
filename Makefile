.PHONY: help lint format check test run priority run-full clean
help:
	@echo "Available commands:"
	@echo "  make lint        - Run ruff linter"
	@echo "  make format      - Run black formatter"
	@echo "  make check       - Run lint + format check (no changes)"
	@echo "  make run         - Run analytics script"
	@echo "  make priority    - Run priority sorting script"
	@echo "  make run-full    - Run both analytics and priority sorting"
	@echo "  make clean       - Clean temporary files"
lint:
	ruff check src/ scripts/
format:
	black src/ scripts/
check:
	ruff check src/ scripts/
	black --check src/ scripts/
run:
	. .venv/bin/activate && python scripts/run_analytics.py
	deactivate
priority:
	. .venv/bin/activate && python scripts/priority_sort.py
	deactivate
run-full: 
	. .venv/bin/activate && python scripts/run_analytics.py
	. .venv/bin/activate && python scripts/priority_sort.py
	deactivate
	@echo ""
	@echo "================================================================================"
	@echo "Full pipeline complete! Both analytics and priority sorting finished."
	@echo "================================================================================"
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	rm -rf .ruff_cache
	