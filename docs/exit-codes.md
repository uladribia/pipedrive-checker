---
description: Exit codes and error message format.
---

# Exit codes

## TL;DR

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Runtime error (HTTP failure, unexpected error) |
| 2 | Usage error (missing token, invalid `--stages`) |

## Error format

Errors print to stderr in this format:

```
pipedrive-checker: <error message>
Try 'pipedrive-checker deals-check --help'
```

## Examples

```bash
# Missing token → exit 2
$ pipedrive-checker deals-check
pipedrive-checker: Missing required environment variable: PIPEDRIVE_API_TOKEN
Try 'pipedrive-checker deals-check --help'

# Stages exceed available → exit 2
$ pipedrive-checker deals-check --stages 10
pipedrive-checker: Requested late stages exceeds available stages for pipeline 1: ...
Try 'pipedrive-checker deals-check --help'

# HTTP error → exit 1
$ pipedrive-checker deals-check
pipedrive-checker: Server Error 500 Internal Server Error ...
Try 'pipedrive-checker deals-check --help'
```

## Scripting

```bash
pipedrive-checker deals-check --json > result.json
status=$?
if [ $status -eq 2 ]; then
    echo "Configuration error" >&2
elif [ $status -eq 1 ]; then
    echo "Runtime error" >&2
fi
```
