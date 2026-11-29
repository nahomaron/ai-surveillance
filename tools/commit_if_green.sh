#!/usr/bin/env bash
# Codex revision. Test the staged tree twice, then commit locally.
# Usage: tools/commit_if_green.sh "<[AGENT] subject>" <message-file> <file> [<file> ...]
set -euo pipefail
subject="$1"; msgfile="$2"; shift 2
[ "$#" -gt 0 ] || { echo "Name the files to stage." >&2; exit 2; }
git diff --cached --quiet || { echo "Index already contains changes." >&2; exit 2; }
msgfile="$(cd "$(dirname "$msgfile")" && pwd -P)/$(basename "$msgfile")"
logdir="$(mktemp -d "${TMPDIR:-/tmp}/rq1-gate.XXXXXX")"
git add -- "$@"
tree="$(git write-tree)"
verify_tree() {
  [ "$(git write-tree)" = "$tree" ] && git diff --quiet &&
    [ -z "$(git ls-files --others --exclude-standard)" ] ||
    { echo "The checkout differs from the staged test tree." >&2; exit 2; }
}
verify_tree
printf 'Testing Git tree %s. Logs in %s\n' "$tree" "$logdir"
for run in 1 2; do
  if ! tools/offline_tests.sh .venv/bin/python -m pytest -q -p no:cacheprovider > "$logdir/run-$run.log" 2>&1; then
    tail -20 "$logdir/run-$run.log"
    echo "Suite run $run failed. Index left staged." >&2
    exit 1
  fi
  tail -1 "$logdir/run-$run.log"
  verify_tree
done
git commit -q -F <(printf '%s\n\n' "$subject"; cat "$msgfile")
git log --oneline -1
