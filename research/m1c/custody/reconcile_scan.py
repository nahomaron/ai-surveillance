"""D-70 reconciliation scan (Claude Code, names only): every file and directory name under the physical workspace
`data/` and `out/`, classified against the closed SDG lineage, to support the Owner's final manifest.

  PYTHONPATH=src .venv/bin/python research/m1c/custody/reconcile_scan.py -> research/m1c/custody/reconcile_scan.json

Nothing is opened: the scan uses os.scandir names and lstat (size, inode, link count, type). It never follows links.
Per file the name is matched in three ways: an SDG member/render name of a closed run (`closed_lineage.run_of_name`),
a registered closed recording ID or S1/S3 artifact ID appearing as a path component, or the known mixed archive name.
Per directory (aggregated at depth <= 3 below data/ and out/) it reports files, logical bytes, unique physical bytes
(by inode), hard-linked files, symlinks, closed-by-name files, other-SDG-run-by-name files and files with no run name.
A directory holding closed-by-name files together with other files is "mixed by name". A directory with no run names can
still contain closed content inside files (indexes, logs, caches): those locations come from the tracked history and
are listed in KNOWN_CONTENT_MIXED for the Owner to reconcile; the scan cannot clear them.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from collections import defaultdict
from pathlib import Path

from rq1.custody import closed_lineage as cl

ROOT = Path(__file__).resolve().parents[3]
WORKSPACE = (ROOT / "data").resolve().parent
OUT = ROOT / "research/m1c/custody/reconcile_scan.json"
DEPTH = 3
# Locations whose files may hold closed-lineage content without closed names (tracked history; Codex review 2026-11-28).
KNOWN_CONTENT_MIXED = {
    "out/s0_sdg": "T-18: mixed S0 registration and index, 720 recordings and 708 calibrations including the closed runs",
    "out/colab/reporting_test": "D-63: combined reporting/test Colab output",
    "out/colab_upload_test": "D-63: test-staging upload set",
    "out/colab/test": "historical test location",
    "out/v2/run/test": "historical test location (v2 test run)",
    "out/v2/references/test": "historical test location (v2 test references)",
    "out/m1a/run1/sdg": "T-21 SDG run: check whether it spans the closed runs",
    "out/m1b/pilot": "pilot outputs: check recording coverage",
    "out/review": "review UI store: check recording coverage",
    "out/viewer": "truth viewer store: check recording coverage",
}


def classify(rel: str) -> str:
    parts = rel.split("/")
    name = parts[-1]
    if name == cl.MIXED_ARCHIVE:
        return "mixed_archive"
    run = cl.run_of_name(name)
    if run is not None:
        return "closed_by_name" if run in cl.closed_runs() else "other_sdg_run_by_name"
    ids = cl.closed_recordings() | cl.closed_artifacts()
    if any(p.split(".")[0] in ids for p in parts):
        return "closed_by_id"
    return "no_run_name"


def walk(base: Path):
    stack = [base]
    while stack:
        d = stack.pop()
        try:
            it = list(os.scandir(d))
        except OSError:
            continue
        for e in it:
            st = e.stat(follow_symlinks=False)
            if stat.S_ISDIR(st.st_mode):
                stack.append(Path(e.path))
            else:
                yield Path(e.path), st


MANIFEST = ROOT / "research/m1c/custody/transfer_manifest.json"


def covered(rel: str, prefixes: list[str]) -> bool:
    return any(rel == q or rel.startswith(q + "/") for q in prefixes)


def main():
    prefixes = [r["path"] for r in json.loads(MANIFEST.read_text())["rows"]]
    uncovered = defaultdict(lambda: defaultdict(int))
    closed_inodes, closed_phys = set(), 0
    agg = defaultdict(lambda: defaultdict(int))
    inodes = defaultdict(set)
    hard = defaultdict(int)
    for top in ("data", "out"):
        for p, st in walk(WORKSPACE / top):
            rel = str(p.relative_to(WORKSPACE))
            key = "/".join(rel.split("/")[:-1][:DEPTH])
            c = classify(rel)
            if c in ("closed_by_name", "closed_by_id", "mixed_archive"):
                if (st.st_dev, st.st_ino) not in closed_inodes:
                    closed_inodes.add((st.st_dev, st.st_ino))
                    closed_phys += st.st_size
                if not covered(rel, prefixes):
                    u = uncovered["/".join(rel.split("/")[:-1][:DEPTH])]
                    u["files"] += 1
                    u["logical_bytes"] += st.st_size
                    u[c] += 1
            for k in {key, top}:
                a = agg[k]
                a["files"] += 1
                a["logical_bytes"] += st.st_size
                a[c] += 1
                if stat.S_ISLNK(st.st_mode):
                    a["symlinks"] += 1
                if stat.S_ISREG(st.st_mode) and st.st_nlink > 1:
                    a["hardlinked_files"] += 1
                if (st.st_dev, st.st_ino) not in inodes[k]:
                    inodes[k].add((st.st_dev, st.st_ino))
                    a["physical_bytes"] += st.st_size
    rows = []
    for k in sorted(agg):
        a = dict(agg[k])
        closed = a.get("closed_by_name", 0) + a.get("closed_by_id", 0) + a.get("mixed_archive", 0)
        status = ("closed_only" if closed == a["files"] else "mixed_by_name") if closed else "no_closed_names"
        known = next((v for p, v in KNOWN_CONTENT_MIXED.items() if k == p or k.startswith(p + "/") or p.startswith(k + "/")), None)
        rows.append({"location": k, "status": status, "known_content_mixed": known, **a})
    body = json.dumps(rows, sort_keys=True)
    res = {"author": "Claude Code", "status": "names-only reconciliation scan; no file opened", "depth": DEPTH,
           "closed_runs": len(cl.closed_runs()), "closed_recordings": len(cl.closed_recordings()),
           "known_content_mixed": KNOWN_CONTENT_MIXED,
           "closed_named_unique_physical_bytes": closed_phys,
           "closed_named_not_in_first_manifest": {k: dict(v) for k, v in sorted(uncovered.items())}, "rows_sha256": hashlib.sha256(body.encode()).hexdigest(), "rows": rows}
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    print(OUT, len(rows))


if __name__ == "__main__":
    main()
