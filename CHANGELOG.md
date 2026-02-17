# Changelog

All notable changes to this project will be documented in this file.

## [0.2.0a1] - 2026-02-17

### Added
- New late-stage funnel metric: `% without activities with expected close date set in the future`.
- New CLI option `--stages` to configure how many latest stages are included in late-stage metrics (default: `2`). Raises an error if requested stages exceed available stages in any pipeline.
- New CLI flag `--version` to print the installed version and exit.
- `last_activity_date` and `next_activity_date` captured from the deal object (available for future checks).

### Changed
- Summary table ("Pipedrive Deals Check") is now scoped to the same late-stage population as the funnel table — stats update when `--stages` changes.
- Extended table (`--extended`) now sorted by funnel → stage order → owner. Stage name shown as a column.
- Activities data is now read directly from the deal object (`activities_count` field on `GET /deals`), eliminating all per-deal API calls. ~50× speedup (~1s vs ~54s).
- `scripts/install.sh` uses `uv tool update-shell` for reliable PATH setup across all shells, and installs in editable mode so changes are reflected without reinstalling.

### Fixed
- Summary table was showing global open-deal stats regardless of `--stages`, inconsistent with the funnel table scope.

### Breaking
- `DealsCheckResult.open_deals_without_activities_count` removed; replaced by `late_stage_deals_count` and `late_stage_deals_without_activities_count`.
- `FunnelLateStageStats.open_deals_in_last_two_stages_count` renamed to `open_deals_in_late_stages_count`.
- `NonConformingDeal` now requires `stage_name`.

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
