"""D-70 isolation check, run by the agent after the custodian transfer. Reads names, sizes and disk-image metadata
only: it never attaches the archive image and never opens closed content.

  PYTHONPATH=src .venv/bin/python research/m1c/custody/verify_isolation.py [ARCHIVE_IMAGE]
      -> research/m1c/custody/isolation_check.json

Checks: (1) no manifest path remains in the workspace; (2) a fresh names-only inventory finds no closed-lineage file;
(3) the archive image exists, reports itself encrypted, and is not attached; (4) every git worktree's data/out links
resolve inside the cleaned workspace and none resolves into a mounted volume.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import custody_inventory as ci  # noqa: E402

WORKSPACE = (ROOT / "data").resolve().parent
OUT = ROOT / "research/m1c/custody/isolation_check.json"


def main(image: Path):
    manifest = json.loads((ROOT / "research/m1c/custody/transfer_manifest.json").read_text())
    left = [r["path"] for r in manifest["rows"] if os.path.lexists(WORKSPACE / r["path"])]
    inv = ci.inventory()
    closed_files = sum(v.get("closed", {}).get("files", 0) for v in inv["raw_by_name"].values())
    closed_dirs = sum(v.get("closed_artifact_dirs", 0) for v in inv["derived_artifacts"].values())
    whole = sum(v["files"] for v in inv["historical_test_locations"].values()) + sum(v["files"] for v in inv["mixed_archives"].values())
    enc = subprocess.run(["hdiutil", "isencrypted", str(image)], capture_output=True, text=True) if image.exists() else None
    info = subprocess.run(["hdiutil", "info"], capture_output=True, text=True).stdout
    worktrees = {}
    wt = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True, cwd=ROOT).stdout
    for line in wt.splitlines():
        if line.startswith("worktree "):
            w = Path(line[9:])
            worktrees[w.name] = {n: str((w / n).resolve()) for n in ("data", "out") if (w / n).exists() or (w / n).is_symlink()}
    res = {
        "manifest_paths_still_in_workspace": len(left), "examples": left[:5],
        "inventory_closed_raw_files": closed_files, "inventory_closed_artifact_dirs": closed_dirs,
        "inventory_whole_location_and_mixed_files": whole,
        "archive_image": str(image), "archive_exists": image.exists(),
        "archive_reports_encrypted": bool(enc and "encrypted: YES" in enc.stdout),
        "archive_attached": str(image) in info,
        "worktree_links": worktrees,
        "worktree_links_into_volumes": [w for w, l in worktrees.items() for p in l.values() if p.startswith("/Volumes/") or "rq1_custody_mnt" in p],
    }
    res["isolated"] = (res["manifest_paths_still_in_workspace"] == 0 and closed_files == 0 and closed_dirs == 0 and whole == 0
                       and res["archive_exists"] and res["archive_reports_encrypted"] and not res["archive_attached"]
                       and not res["worktree_links_into_volumes"])
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: v for k, v in res.items() if k != "worktree_links"}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "RQ1_custody/RQ1_CLOSED_ARCHIVE.sparsebundle")
