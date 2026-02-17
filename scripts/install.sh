#!/usr/bin/env bash
set -euo pipefail

append_path_to_shell_rc() {
  local shell_name rc_file path_line
  shell_name="$(basename "${SHELL:-}")"
  path_line='export PATH="$HOME/.local/bin:$PATH"'

  case "$shell_name" in
    zsh)
      rc_file="$HOME/.zshrc"
      ;;
    bash)
      rc_file="$HOME/.bashrc"
      ;;
    *)
      printf "[install] Unsupported shell '%s'. Please add ~/.local/bin to PATH manually.\n" "$shell_name"
      return 1
      ;;
  esac

  if [ -f "$rc_file" ] && grep -Fq "$path_line" "$rc_file"; then
    printf "[install] PATH already configured in %s\n" "$rc_file"
    return 0
  fi

  printf "\n%s\n" "$path_line" >> "$rc_file"
  printf "[install] Added ~/.local/bin to PATH in %s\n" "$rc_file"
  printf "[install] Restart your shell or run: source %s\n" "$rc_file"
}

printf "[install] Syncing project dependencies with uv...\n"
uv sync

printf "[install] Installing pipedrive-checker as a global uv tool (editable)...\n"
uv tool install --force --editable .

printf "[install] Done. You can now run: pipedrive-checker --help\n"

if command -v pipedrive-checker >/dev/null 2>&1; then
  printf "[install] Command is available in your current PATH.\n"
  exit 0
fi

printf "[install] pipedrive-checker is not in PATH (usually ~/.local/bin is missing).\n"

if [ -t 0 ]; then
  read -r -p "Do you want me to update your shell PATH now? [y/N] " reply
  if [[ "$reply" =~ ^[Yy]$ ]]; then
    append_path_to_shell_rc || true
  else
    printf "[install] Skipped PATH update. Add ~/.local/bin to PATH manually.\n"
  fi
else
  printf "[install] Non-interactive shell: skipping PATH prompt.\n"
  printf "[install] Add ~/.local/bin to your PATH manually if needed.\n"
fi
