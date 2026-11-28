#!/usr/bin/env bash
# D-70 option A — closed SDG lineage custody transfer. RUN BY THE RESEARCH OWNER (custodian), NOT BY AN AGENT.
#
#   bash research/m1c/custody/custodian_transfer.sh [ARCHIVE_DIR]
#
# Run it from this repository in your own Terminal window (it asks for a password; agents never see it).
# What it does, using research/m1c/custody/transfer_manifest.json (names and sizes only):
#   1. creates an AES-256 encrypted sparse disk image RQ1_CLOSED_ARCHIVE.sparsebundle in ARCHIVE_DIR
#      (default: ~/RQ1_custody). You choose the password. Do not save it in the keychain or give it to an agent.
#   2. copies every manifest path into the image, preserving paths, links and timestamps (rsync -a)
#   3. verifies every copy byte for byte (rsync --checksum dry run: no differences allowed)
#   4. asks you to type MOVE, then removes the workspace originals (the archive copy is the preserved record;
#      nothing is permanently deleted). Without MOVE, nothing is removed and the copy stays in the archive.
#   5. writes the archive-internal file list with SHA-256 (inside the encrypted image only) and detaches the image
#   6. writes research/m1c/custody/transfer_log.json (paths, sizes, status; no hashes or content) for the record
# Afterwards, keep the image detached. Optionally move the .sparsebundle to an external drive you keep disconnected.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
MANIFEST="$REPO/research/m1c/custody/transfer_manifest.json"
WS="$(cd "$REPO/data/.." 2>/dev/null && pwd -P)"   # folder that physically holds data/ and out/
ARCHIVE_DIR="${1:-$HOME/RQ1_custody}"
IMAGE="$ARCHIVE_DIR/RQ1_CLOSED_ARCHIVE.sparsebundle"
MNT="$(mktemp -d /tmp/rq1_custody_mnt.XXXXXX)"
LOG="$REPO/research/m1c/custody/transfer_log.json"
LIST="$(mktemp /tmp/rq1_custody_list.XXXXXX)"

[ -t 0 ] || { echo "Run this in your own interactive Terminal, not through an agent." >&2; exit 2; }
command -v rsync >/dev/null && command -v hdiutil >/dev/null
/usr/bin/python3 - "$MANIFEST" "$WS" "$LIST" <<'PY'
import json, os, sys
m = json.load(open(sys.argv[1])); ws = sys.argv[2]
missing = [r["path"] for r in m["rows"] if not os.path.lexists(os.path.join(ws, r["path"]))]
open(sys.argv[3], "w").write("\n".join(r["path"] for r in m["rows"] if r["path"] not in missing) + "\n")
print(f"manifest: {m['entries']} entries, {m['files']} files, {m['bytes']/1e9:.2f} GB; already absent: {len(missing)}")
PY
echo "Workspace: $WS"
echo "Archive image: $IMAGE"
FREE_GB=$(df -g "$ARCHIVE_DIR" 2>/dev/null | awk 'NR==2{print $4}' || df -g "$HOME" | awk 'NR==2{print $4}')
echo "Free space: ${FREE_GB} GB (about 23 GB is needed)"
read -r -p "Continue? [y/N] " ok; [ "$ok" = "y" ] || exit 1

mkdir -p "$ARCHIVE_DIR"
if [ ! -d "$IMAGE" ]; then
  echo "Choose the archive password (twice). Keep it yourself."
  hdiutil create -size 40g -type SPARSEBUNDLE -fs APFS -encryption AES-256 -volname RQ1_CLOSED_ARCHIVE "$IMAGE"
fi
hdiutil attach -nobrowse -noautoopen -mountpoint "$MNT" "$IMAGE"
trap 'hdiutil detach "$MNT" >/dev/null 2>&1 || true' EXIT
mkdir -p "$MNT/workspace"

echo "Copying..."
( cd "$WS" && rsync -a --relative --files-from="$LIST" -r ./ "$MNT/workspace/" )
echo "Verifying byte for byte..."
DIFF=$( cd "$WS" && rsync -a -n -c --relative --itemize-changes --files-from="$LIST" -r ./ "$MNT/workspace/" | grep -v '^\.d' || true )
if [ -n "$DIFF" ]; then echo "VERIFY FAILED; nothing removed:"; echo "$DIFF" | head; exit 1; fi
echo "Verified: every copied file matches."

( cd "$MNT/workspace" && find . -type f -print0 | sort -z | xargs -0 shasum -a 256 > "$MNT/archive_sha256.txt" )
cp "$MANIFEST" "$MNT/transfer_manifest.json"

read -r -p "Type MOVE to remove the verified workspace originals (anything else keeps them): " mv
REMOVED=0
if [ "$mv" = "MOVE" ]; then
  while IFS= read -r p; do [ -n "$p" ] && rm -rf -- "$WS/$p" && REMOVED=$((REMOVED+1)); done < "$LIST"
fi
hdiutil detach "$MNT"; trap - EXIT

/usr/bin/python3 - "$MANIFEST" "$WS" "$LOG" "$IMAGE" "$REMOVED" <<'PY'
import datetime, json, os, sys
m = json.load(open(sys.argv[1])); ws = sys.argv[2]
left = [r["path"] for r in m["rows"] if os.path.lexists(os.path.join(ws, r["path"]))]
log = {"decision": "D-70 option A", "custodian": "Research Owner", "manifest_rows_sha256": m["rows_sha256"],
       "archive_image": sys.argv[4], "encryption": "AES-256 sparse bundle, password held by the custodian only",
       "copied_and_verified_entries": m["entries"], "removed_from_workspace_entries": int(sys.argv[5]),
       "still_in_workspace": left, "date": datetime.date.today().isoformat(),
       "note": "archive-internal SHA-256 list is stored inside the encrypted image only"}
json.dump(log, open(sys.argv[3], "w"), indent=1)
print(f"log written: {sys.argv[3]}; still in workspace: {len(left)}")
PY
echo "Done. The image is detached. Tell Claude Code to run the isolation check."
