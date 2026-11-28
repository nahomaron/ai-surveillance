#!/usr/bin/env bash
# Commit gate (CLAUDE.md work loop step 7; review item 8, 2026-11-28).
# Runs the full suite twice; commits and pushes only if both runs exit 0. Stages only the named files.
# Usage: tools/commit_if_green.sh "<[CLAUDE] subject>" <message-file> <file> [<file> ...]
set -euo pipefail
subject="$1"; msgfile="$2"; shift 2
[ "$#" -gt 0 ] || { echo "name the files to stage" >&2; exit 2; }
for run in 1 2; do
  if ! PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider > "/tmp/rq1_gate_run$run.log" 2>&1; then
    tail -20 "/tmp/rq1_gate_run$run.log"; echo "suite run $run failed: nothing committed" >&2; exit 1
  fi
  tail -1 "/tmp/rq1_gate_run$run.log"
done
git add -- "$@"
git commit -q -F <(printf '%s\n\n' "$subject"; cat "$msgfile")
git push -q origin "$(git rev-parse --abbrev-ref HEAD)"
git log --oneline -1
