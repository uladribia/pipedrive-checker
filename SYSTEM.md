# SYSTEM.md

## Tooling
- Use `uv` for env/dependencies.
- Use `ruff` for format/lint.
- Use `ty` for type checks.
- Use `pytest` for tests.
- Do **not** use `pip`, `poetry`, `pipenv`, or `pip-tools` unless explicitly requested.
- Run Python commands with `uv run ...`.

## Coding Standards
- Keep code small, readable, and explicit.
- Follow PEP 8 naming.
- All functions must have type annotations.
- Use Pydantic for structured validation/contracts.
- Python CLIs must use Typer.

## Testing Standards
- Add/update tests for every behavior change.
- Keep tests deterministic and isolated.
- Mock external APIs/services and other side effects.

## Documentation
- Update `README.md` whenever setup, behavior, or usage changes.
- Keep module and public API docstrings meaningful.

## Validation / CI Expectations
Local checks must pass (via checker script):
- format
- lint
- type checks
- tests

Canonical command:
- `scripts/validate.sh`
