.PHONY: all install run debug lint lint-strict clean build

MAP ?= 

# Default target
all: run


# Install project dependencies
install:
	@echo "--- 1. Creating/Updating Virtual Environment ---"
	@uv venv
	@uv sync
	@echo "--- Setup Complete! ---"
# Run the project
run:
ifndef MAP
	$(error Usage: make run MAP=<path/to/map.txt>)
endif
	@uv run main.py $(MAP)

# Debug mode
debug:
	@python3 -m pdb main.py

# Lint code
lint:
	@python3 -m flake8 .
	@python3 -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	@python3 -m flake8 .
	@python3 -m mypy . --strict

# Clean python cache files
clean:
	@find . -type d -name "__pycache__" -exec rm -r {} +
	@find . -type d -name ".mypy_cache" -exec rm -r {} +
	@rm -rf .idea
