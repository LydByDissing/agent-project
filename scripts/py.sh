#!/usr/bin/env bash
# [origin ref=run-956e3267 req=REQ-NEW-PROJECTS-005 c4=sdd_skills/sdd_orchestrator]
#   [intent]Finds a usable Python on Linux, macOS and Windows (Git Bash) and runs it with the given arguments.[/intent]
#   [inv]The search never reads stdin, because hooks and MCP servers pass their input to the script that is started.[/inv]
# [/origin]
#
# Usage: bash py.sh <script.py> [args...]   (any Python arguments work)
# SDD_PYTHON names the interpreter to try first.

export PYTHONUTF8=1

try() {  # runs the candidate, so aliases that only open a store page are skipped
  "$@" -c 'import sys; sys.exit(sys.version_info < (3, 11))' </dev/null >/dev/null 2>&1
}

if [ -n "${SDD_PYTHON:-}" ] && try "$SDD_PYTHON"; then exec "$SDD_PYTHON" "$@"; fi
for c in python3 python python3.15 python3.14 python3.13 python3.12 python3.11; do
  if command -v "$c" >/dev/null 2>&1 && try "$c"; then exec "$c" "$@"; fi
done
if command -v py >/dev/null 2>&1 && try py -3; then exec py -3 "$@"; fi

echo "agent-project: no Python 3.11 or newer found (tried python3, python, py). Install it, or set SDD_PYTHON to its path." >&2
exit 127
