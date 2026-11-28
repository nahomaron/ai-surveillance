"""D-70 option A: the names-only transfer manifest for the custodian (Research Owner). No closed content is opened:
paths come from file names (`rq1.custody.closed_lineage`), registered artifact IDs and the committed historical test
locations, exactly as in `research/m1c/custody_inventory.py`. Sizes come from `lstat`.

  PYTHONPATH=src .venv/bin/python research/m1c/custody/transfer_manifest.py  -> research/m1c/custody/transfer_manifest.json

The paths are relative to the main workspace (`ai-surveillance/`), where `data/` and `out/` physically live.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import custody_inventory as ci  # noqa: E402
from rq1.custody import closed_lineage as cl  # noqa: E402

WORKSPACE = (ROOT / "data").resolve().parent  # the folder that physically holds data/ and out/
OUT = ROOT / "research/m1c/custody/transfer_manifest.json"


def entries() -> list[dict]:
    rows = []
    for base in ("data/raw/sdg/members", "data/derived/sdg_rgb_sample"):
        for dirpath, _, names in os.walk(WORKSPACE / base, followlinks=False):
            for n in sorted(names):
                if cl.run_of_name(n) in cl.closed_runs():
                    p = Path(dirpath, n)
                    rows.append({"path": str(p.relative_to(WORKSPACE)), "kind": "closed_by_name", "files": 1, "bytes": p.lstat().st_size})
    for m in ci.MIXED:
        f, b = ci.tree_size(WORKSPACE / m)
        if f:
            rows.append({"path": m, "kind": "mixed_archive_whole", "files": f, "bytes": b})
    cams = json.loads((ROOT / "research/datasets/part3/t17_counts_sdg.json").read_text())["cameras"]
    closed = [c for c in cams if c["run"] in cl.closed_runs()]
    ids = {c[k] for c in closed for k in ("s1", "s3") if c.get(k)}
    for d in ("out/t17_sdg", "out/t18_sdg", "out/t19_sdg", "out/t20_sdg"):
        root = WORKSPACE / d
        if root.exists():
            for n in sorted(set(os.listdir(root)) & ids):
                f, b = ci.tree_size(root / n)
                rows.append({"path": f"{d}/{n}", "kind": "closed_derived_artifact", "files": f, "bytes": b})
    for w in ci.WHOLE:
        f, b = ci.tree_size(WORKSPACE / w)
        if f:
            rows.append({"path": w, "kind": "historical_test_location", "files": f, "bytes": b})
    return sorted(rows, key=lambda r: r["path"])


def main():
    rows = entries()
    body = json.dumps(rows, sort_keys=True)
    res = {"status": "names-only transfer manifest for the D-70 custodian; no closed content opened",
           "workspace": "ai-surveillance (main folder holding data/ and out/)", "entries": len(rows),
           "files": sum(r["files"] for r in rows), "bytes": sum(r["bytes"] for r in rows),
           "rows_sha256": hashlib.sha256(body.encode()).hexdigest(), "rows": rows}
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    print(res["entries"], res["files"], round(res["bytes"] / 1e9, 2), "GB", res["rows_sha256"][:16])


if __name__ == "__main__":
    main()
