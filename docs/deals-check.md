---
description: How to run deal quality checks with the deals-check command.
---

# Run deal quality checks

## TL;DR

```bash
pipedrive-checker deals-check
pipedrive-checker deals-check --extended --stages 3
```

## Usage

```
pipedrive-checker deals-check [OPTIONS]

OPTIONS
    --stages INTEGER    Number of latest stages per funnel to check [default: 2]
    --extended          Show all non-conforming late-stage deals by funnel
    --json              Output results as JSON (implies --quiet)
    --quiet             Suppress progress messages
    --help              Show help and exit
```

## Output tables

### Summary table

| Metric | Description |
|--------|-------------|
| Open deals (total) | All open deals across all funnels |
| Open deals in last N stages | Deals in the selected late stages |
| Open deals in last N stages with no activities | Late-stage deals with zero activities |
| % of late-stage deals with no activities | Percentage of the above |

### Funnel table

Per-funnel metrics for deals in the selected late stages:

| Column | Description |
|--------|-------------|
| Open deals in last N stages | Count of deals in late stages |
| % without probability | Deals missing a probability value |
| % without expected close date | Deals missing an expected close date |
| % with past expected close date | Deals with close date in the past |
| % without activities with future expected close date | Deals with future close date but no activities |

### Extended table (--extended)

Lists each non-conforming deal with funnel, stage, organization, owner, probability, deal ID, title, and issues.

## Examples

```bash
# Default check (last 2 stages)
pipedrive-checker deals-check

# Check last 3 stages with full deal list
pipedrive-checker deals-check --stages 3 --extended

# JSON output for scripting
pipedrive-checker deals-check --json | jq '.funnel_late_stage_stats'

# Silent run (tables only, no progress)
pipedrive-checker deals-check --quiet
```
