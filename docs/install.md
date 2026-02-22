---
description: How to install pipedrive-checker.
---

# Install pipedrive-checker

## TL;DR

```bash
bash scripts/install.sh
```

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)

## Global install (recommended)

```bash
bash scripts/install.sh
```

This installs `pipedrive-checker` in editable mode via `uv tool install`.
Source changes take effect immediately without reinstalling.

If `~/.local/bin` is not in `PATH`, the installer prompts to update your shell config.

## Run without installing

```bash
uv run pipedrive-checker deals-check
```

## Install from built wheel

```bash
uv build
uv tool install --force dist/pipedrive_checker-0.2.0a1-py3-none-any.whl
```
