#!/usr/bin/env bash
# D-70. Run only by the Research Owner in a private, interactive Terminal.
# See CODEX_CUSTODY.md for prerequisites, verification and interruption recovery.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
exec /usr/bin/python3 "$here/custodian_transfer.py" "$@"
