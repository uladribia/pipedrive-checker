---
description: Log file location and rotation policy.
---

# Logging

## TL;DR

Logs are at `~/.local/state/pipedrive-checker/pipedrive_checker.log`.

## Location

The CLI writes logs to `$XDG_STATE_HOME/pipedrive-checker/`. If `XDG_STATE_HOME` is unset, this defaults to `~/.local/state/pipedrive-checker/`.

## Rotation policy

| Setting | Value |
|---------|-------|
| Max file size | 450 KB |
| Backup files | 1 |
| Total storage | < 1 MB |

The CLI uses Python's `RotatingFileHandler`. When the log reaches 450 KB, it rotates to a single backup file. Total disk usage stays under 1 MB.

## Log format

```
2026-02-19 23:00:00 | INFO | deals_check started | extended=False | stages=2
2026-02-19 23:00:01 | INFO | deals_check finished | stages=2 | open_deals=42 | ...
2026-02-19 23:00:05 | ERROR | HTTP error while computing deals check: ...
```

## Customizing

Override the log directory by setting `XDG_STATE_HOME`:

```bash
XDG_STATE_HOME=/tmp/mystate pipedrive-checker deals-check
```
