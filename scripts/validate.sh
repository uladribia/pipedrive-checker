#!/usr/bin/env bash
set -euo pipefail

printf "\n[validate] Running formatter check (ruff format --check)...\n"
uv run ruff format --check .

printf "\n[validate] Running linter (ruff check)...\n"
uv run ruff check .

printf "\n[validate] Running type checks (ty check)...\n"
uv run ty check

printf "\n[validate] Running tests (pytest)...\n"
uv run pytest

printf "\n[validate] ✅ All checks passed.\n"
