"""CR-043 archive custody: inventory of closed-lineage material held on this computer, from names, sizes and committed
registry records only. No data file, archive member or derived artifact of the closed lineage is opened.

  PYTHONPATH=src .venv/bin/python research/m1c/custody_inventory.py  -> research/m1c/custody_inventory.json

Classification by name: SDG member and render files by run ID (`rq1.custody.closed_lineage`); S1/S3 artifact
directories by the registered artifact IDs of closed recordings (`t17_counts_sdg.json`); historical test locations by
their committed path. Sizes come from `lstat`, and directories are summed without following links.
"""
from __future__ import annotations

import json
import os
import sys
import stat
from collections import Counter
from pathlib import Path

from rq1.custody import closed_lineage as cl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/m1c/custody_inventory.json"

# Locations whose whole content belongs to the closed lineage by construction (committed D-61..D-66 record paths).
WHOLE = ("out/v2/run/test", "out/v2/references/test", "out/colab/test", "out/colab_upload_test", "out/v2/test_results_1.json",
         "out/v2/test_run.log", "out/v2/test_repeat.log")
# A mixed archive: one held tar whose members span runs. Listing it would read the archive, so it is recorded whole.
MIXED = ("data/raw/sdg/artifacts/forklift_human_nearmiss/nearmiss-artifacts-00538.tar",)


def walk_error(error):
    raise error


def tree_size(path: Path) -> tuple[int, int]:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return 0, 0
    if not stat.S_ISDIR(info.st_mode):
        return 1, info.st_size
    files = size = 0
    for dirpath, dirs, names in os.walk(path, followlinks=False, onerror=walk_error):
        for n in names + [d for d in dirs if Path(dirpath, d).is_symlink()]:
            files += 1
            size += os.lstat(os.path.join(dirpath, n)).st_size
    return files, size


def by_name(root: Path) -> dict:
    counts, sizes = Counter(), Counter()
    try:
        info = root.lstat()
    except FileNotFoundError:
        return {}
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"Unexpected inventory root: {root}")
    for dirpath, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
        for n in names + [d for d in dirs if Path(dirpath, d).is_symlink()]:
            run = cl.run_of_name(n)
            kind = "closed" if run in cl.closed_runs() else "other_sdg" if run else "not_sdg_named"
            counts[kind] += 1
            sizes[kind] += os.lstat(os.path.join(dirpath, n)).st_size
    return {k: {"files": counts[k], "bytes": sizes[k]} for k in sorted(counts)}


def artifact_dirs(root: Path, closed_ids: set[str]) -> dict:
    try:
        info = root.lstat()
    except FileNotFoundError:
        return {"present": False}
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"Unexpected artifact inventory root: {root}")
    names = set(os.listdir(root))
    hit = sorted(names & closed_ids)
    files = size = 0
    for n in hit:
        f, s = tree_size(root / n)
        files, size = files + f, size + s
    return {"closed_artifact_dirs": len(hit), "files": files, "bytes": size, "entries_in_directory": len(names)}


def inventory(workspace=ROOT, include_aliases=True) -> dict:
    cams = json.loads((ROOT / "research/datasets/part3/t17_counts_sdg.json").read_text())["cameras"]
    closed = [c for c in cams if c["run"] in cl.closed_runs()]
    s1 = {c["s1"] for c in closed if c.get("s1")}
    s3 = {c["s3"] for c in closed if c.get("s3")}
    res = {
        "status": "custody inventory from names and registry records only; no closed content opened",
        "closed_runs": len(cl.closed_runs()), "closed_recordings": len(cl.closed_recordings()),
        "raw_by_name": {p: by_name(workspace / p) for p in ("data/raw/sdg/members", "data/derived/sdg_rgb_sample")},
        "mixed_archives": {p: dict(zip(("files", "bytes"), tree_size(workspace / p))) for p in MIXED},
        "derived_artifacts": {"out/t17_sdg (S1 of closed recordings)": artifact_dirs(workspace / "out/t17_sdg", s1),
                              **{f"{d} (oracle S3 of closed recordings)": artifact_dirs(workspace / d, s3)
                                 for d in ("out/t17_sdg", "out/t18_sdg", "out/t19_sdg", "out/t20_sdg")}},
        "historical_test_locations": {p: dict(zip(("files", "bytes"), tree_size(workspace / p))) for p in WHOLE},
        "workspace_aliases": {},
    }
    siblings = sorted(workspace.parent.iterdir()) if include_aliases else ()
    for w in siblings:
        if w.is_dir() and w.resolve() != workspace.resolve() and (w / ".git").exists():
            links = {n: os.readlink(w / n) for n in ("data", "out") if (w / n).is_symlink()}
            if links:
                res["workspace_aliases"][w.name] = links
    total = sum(v["closed"]["bytes"] for v in res["raw_by_name"].values() if "closed" in v)
    res["closed_raw_bytes_by_name"] = total
    return res


if __name__ == "__main__":
    json.dump(inventory(), sys.stdout if "--stdout" in sys.argv else OUT.open("w"), indent=1, sort_keys=True)
