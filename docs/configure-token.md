---
description: How to configure the Pipedrive API token.
---

# Configure the API token

## TL;DR

```bash
export PIPEDRIVE_API_TOKEN="your_token_here"
```

## Resolution order

The CLI resolves the token in this order (first match wins):

1. `PIPEDRIVE_API_TOKEN` environment variable
2. `.env` file in the current directory
3. `.env` files in parent directories (walking up to `/`)
4. `.env` in the project repository root
5. `~/.config/pipedrive-checker/.env`
6. `~/.pipedrive-checker.env`

## .env file format

```
PIPEDRIVE_API_TOKEN=your_token_here
```

Quoted values are supported:

```
PIPEDRIVE_API_TOKEN="your_token_here"
```

Lines starting with `#` are ignored.

## Where to get a token

1. Open Pipedrive → Settings → Personal preferences → API
2. Copy your personal API token
