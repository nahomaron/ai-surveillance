#!/usr/bin/env bash
# Codex. The OS deny applies during pytest collection and is inherited by child processes.
set -euo pipefail
case "$(uname -s)" in
  # Claude Code (D-71.4 port): loopback only, so local test servers (v02 review UI) work; external and DNS stay denied.
  Darwin) RQ1_OFFLINE_LAUNCHER=1 exec /usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network*) (allow network-bind (local ip "localhost:*")) (allow network-inbound (local ip "localhost:*")) (allow network-outbound (remote ip "localhost:*"))' "$@" ;;
  Linux) RQ1_OFFLINE_LAUNCHER=1 exec unshare --user --map-root-user --net -- "$@" ;;
  *) echo 'Use an offline execution environment for this test suite.' >&2; exit 2 ;;
esac
