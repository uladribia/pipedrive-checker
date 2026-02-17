# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- New late-stage funnel metric: `% without activities with expected close date set in the future`.
- New CLI option `--stages` for `deals_check` to configure how many latest stages are included in late-stage metrics.

### Changed
- Late-stage computations now support configurable stage depth (default remains `2`).
- `deals_check` now exits with a clear error when `--stages` exceeds available stages in any pipeline.
- Table 1 ("Pipedrive Deals Check") is now scoped to the same late-stage population as Table 2: shows late-stage deal count and late-stage no-activity stats instead of global open-deal counts.
- Activities fetching eliminated: `activities_count`, `last_activity_date`, and `next_activity_date` are now read directly from the deal object returned by `GET /deals`, removing all per-deal activity API calls (~18s → <1s).
- `scripts/install.sh` now installs in editable mode (`--editable`) so the `pipedrive-checker` command always reflects the current source without a reinstall.

## [0.1.0a1] - 2026-02-15

### Added
- Typer CLI command `deals_check` with Rich table output.
- Open deals activity check (`% of open deals with no activities`).
- Funnel late-stage checks (last two stages by funnel):
  - `% without probability`
  - `% without expected close date`
  - `% with past expected close date`
- `--extended` option to list non-conforming late-stage deals by funnel.
- Rotating file logging with bounded storage policy (< 1MB total).
- Install script (`scripts/install.sh`) and validation script (`scripts/validate.sh`).

### Changed
- Packaging configured for terminal entrypoint `pipedrive-checker`.
- Release version set to `0.1.0a1` (first alpha).

### Quality
- Added mocked tests for service, CLI, and logging behavior.
- Validation pipeline enforced via `scripts/validate.sh`.
