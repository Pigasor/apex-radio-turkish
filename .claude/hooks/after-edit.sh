#!/usr/bin/env bash
# After Claude edits a Python file: format it, then lint it. Lint problems go back to Claude (exit 2).
# Does nothing when uv or the .venv is missing (e.g. a machine without the dev tools), so it never blocks work.
set -uo pipefail
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
command -v uv >/dev/null 2>&1 && [ -d .venv ] || exit 0

file=$(uv run --no-sync python -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)
case "$file" in
  *.py) ;;
  *) exit 0 ;;
esac
# only files of this project (Claude may edit files elsewhere, e.g. another repo)
proj=$(pwd -P)
case "$file" in
  "$proj"/*|"$PWD"/*) ;;
  *) exit 0 ;;
esac
case "$file" in
  */vendor/*|*/.venv/*) exit 0 ;;
esac
[ -f "$file" ] || exit 0

uv run --no-sync ruff format --quiet "$file" >/dev/null 2>&1
if ! out=$(uv run --no-sync ruff check --output-format concise "$file" 2>&1); then
  echo "ruff found problems in $file (fix them, or ignore if the next edit uses the new import):" >&2
  echo "$out" >&2
  exit 2
fi
exit 0
