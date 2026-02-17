#!/usr/bin/env bash
set -euo pipefail

printf "[install] Syncing project dependencies with uv...\n"
uv sync

printf "[install] Installing pipedrive-checker as a global uv tool (editable)...\n"
uv tool install --force --editable .

printf "[install] Ensuring ~/.local/bin is in PATH for all shells...\n"
uv tool update-shell

printf "\n[install] Done.\n"
printf "[install] Binary: %s\n" "$(uv tool dir)/bin/pipedrive-checker"
printf "[install] Source: %s\n" "$(pwd)"
printf "\n[install] Open a new terminal or run:\n"
printf "           source ~/.bashrc   # bash\n"
printf "           source ~/.zshrc    # zsh\n"
printf "\n[install] Then: pipedrive-checker deals_check --help\n"
