---
description: Common errors and how to fix them.
---

# Troubleshooting

## Missing API token

```
pipedrive-checker: Missing required environment variable: PIPEDRIVE_API_TOKEN
```

**Fix:** Set the token via environment or `.env` file. See [configure-token.md](configure-token.md).

## Stages exceed available stages

```
pipedrive-checker: Requested late stages exceeds available stages for pipeline 1: requested 5, available 3
```

**Fix:** Use a `--stages` value ≤ the smallest number of stages in any pipeline.

```bash
pipedrive-checker deals-check --stages 2
```

## HTTP 401 Unauthorized

```
pipedrive-checker: Client error '401 Unauthorized' ...
```

**Fix:** Your API token is invalid or expired. Generate a new one in Pipedrive → Settings → Personal preferences → API.

## HTTP 429 Too Many Requests

```
pipedrive-checker: Client error '429 Too Many Requests' ...
```

**Fix:** You've hit Pipedrive's rate limit (80 requests / 2 seconds). Wait a few seconds and retry.

## Command not found

```
bash: pipedrive-checker: command not found
```

**Fix:** Either run `bash scripts/install.sh` or ensure `~/.local/bin` is in your `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## Logs directory

Check `~/.local/state/pipedrive-checker/pipedrive_checker.log` for detailed error context. See [logging.md](logging.md).
