#!/usr/bin/env bash
# Before Claude ends its turn: if Python files changed, run lint + tests. On failure Claude keeps working (exit 2).
# Skipped when nothing Python changed, when uv/.venv is missing, or on the second attempt (no endless loop).
set -uo pipefail
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
command -v uv >/dev/null 2>&1 && [ -d .venv ] || exit 0

input=$(cat)
case "$input" in
  *'"stop_hook_active":true'*|*'"stop_hook_active": true'*) exit 0 ;;
esac

changed=$( { git diff --name-only HEAD; git ls-files --others --exclude-standard; } 2>/dev/null | grep -E '\.py$' | grep -v '^vendor/' )
[ -n "$changed" ] || exit 0

if ! out=$(uv run --no-sync ruff check --output-format concise . 2>&1); then
  printf 'Lint failed (just lint):\n%s\n' "$out" >&2
  exit 2
fi
if ! out=$(uv run --no-sync pytest -q -x 2>&1); then
  printf 'Tests failed (just test):\n%s\n' "$(printf '%s' "$out" | tail -40)" >&2
  exit 2
fi
exit 0
