---
description: Output format options — tables, JSON, quiet mode, and NO_COLOR.
---

# Output formats

## TL;DR

```bash
pipedrive-checker deals-check              # Rich tables to stdout
pipedrive-checker deals-check --json       # JSON to stdout
pipedrive-checker deals-check --quiet      # Tables, no progress
NO_COLOR=1 pipedrive-checker deals-check   # Tables without color
```

## Default (Rich tables)

Human-readable tables printed to stdout. Progress messages go to stderr.

Terminal width is auto-detected (capped at 160 columns).

## JSON (`--json`)

Prints the full `DealsCheckResult` as indented JSON to stdout. Implies `--quiet`.

```bash
pipedrive-checker deals-check --json | jq '.open_deals_count'
```

JSON schema matches the `DealsCheckResult` Pydantic model:

| Field | Type | Description |
|-------|------|-------------|
| `open_deals_count` | int | Total open deals |
| `late_stage_deals_count` | int | Deals in selected late stages |
| `late_stage_deals_without_activities_count` | int | Late-stage deals with no activities |
| `funnel_late_stage_stats` | array | Per-funnel metrics |
| `non_conforming_late_stage_deals` | array | Deals failing quality checks |

## Quiet (`--quiet`)

Suppresses the "Fetching data from Pipedrive…" progress message on stderr.

## NO_COLOR

Set the `NO_COLOR` environment variable to disable color and formatting:

```bash
NO_COLOR=1 pipedrive-checker deals-check
```

See [no-color.org](https://no-color.org/) for the convention.

## Stream separation

| Stream | Content |
|--------|---------|
| stdout | Data tables or JSON |
| stderr | Progress messages, errors |

This allows piping data output cleanly:

```bash
pipedrive-checker deals-check > report.txt
pipedrive-checker deals-check --json > data.json
```
