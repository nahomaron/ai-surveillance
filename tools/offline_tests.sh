#!/usr/bin/env bash
# Codex. The OS deny applies during pytest collection and is inherited by child processes.
set -euo pipefail
case "$(uname -s)" in
  Darwin) exec /usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network*)' "$@" ;;
  Linux) exec unshare --user --map-root-user --net -- "$@" ;;
  *) echo 'Use an offline execution environment for this test suite.' >&2; exit 2 ;;
esac
