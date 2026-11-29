"""D-66 terminal closure of the SDG final-test lineage: one deny rule for SDG names, paths and registry entries.

The closed lineage is the 48 X0b test runs (`docs/preregistration/freeze_record.json`, split `sdg_test_runs`) and every
recording, render, annotation and derivative of those runs. The 471 v2 test recordings are a subset: the 9 other cameras
of those runs had no oracle tracks and never entered v2, but they belong to the same lineage (CR-043, AR-76).

Checks use names and committed registry records only. Nothing here opens a data file. Call `refuse_path` before any
open of an SDG member, render or annotation, and `admitted` to filter a directory listing before it is read.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from rq1.adapters.registration import rgb_run_id
from rq1.schema.errors import ContractError

ROOT = Path(__file__).resolve().parents[3]
FREEZE = ROOT / "docs/preregistration/freeze_record.json"
COUNTS = ROOT / "research/datasets/part3/t17_counts_sdg.json"
MIXED_ARCHIVE = "nearmiss-artifacts-00538.tar"
MESSAGE = "D-66 permanently closed the SDG final test lineage"


@lru_cache(maxsize=1)
def closed_runs() -> frozenset[str]:
    return frozenset(json.loads(FREEZE.read_text())["split"]["sdg_test_runs"])


@lru_cache(maxsize=1)
def closed_recordings() -> frozenset[str]:
    """Every registered SDG recording of a closed run (all cameras, not only the v2 test subset)."""
    cameras = json.loads(COUNTS.read_text())["cameras"]
    return frozenset(c["rec_id"] for c in cameras if c["run"] in closed_runs())


@lru_cache(maxsize=1)
def closed_artifacts() -> frozenset[str]:
    cameras = json.loads(COUNTS.read_text())["cameras"]
    return frozenset(c[k] for c in cameras if c["run"] in closed_runs() for k in ("s1", "s3") if c.get(k))


def run_of_name(name: str) -> str | None:
    """RGB-tier run ID of an SDG member or render file name (`<hash>_<run>.<view>.<kind>`), else None."""
    prefix = os.path.basename(str(name)).split(".")[0]
    try:
        return rgb_run_id(prefix)
    except ContractError:
        return None


def is_closed_path(path: str | os.PathLike) -> bool:
    """True when the path, or the file it resolves to through any alias, names a closed run. No file is opened."""
    candidates = {Path(path)}
    try:
        candidates.add(Path(path).resolve())
    except (OSError, RuntimeError) as exc:
        raise ContractError("ERR-LEAKAGE", "Cannot resolve SDG input path") from exc
    protected = closed_artifacts() | closed_recordings() | closed_runs() | {MIXED_ARCHIVE}
    return any(part in protected or run_of_name(part) in closed_runs()
               for p in candidates for part in p.parts)


def refuse_path(path: str | os.PathLike) -> None:
    if is_closed_path(path):
        raise ContractError("ERR-LEAKAGE", MESSAGE)


def refuse_entry(entry: dict) -> None:
    if entry.get("run") in closed_runs() or entry.get("rec_id") in closed_recordings():
        raise ContractError("ERR-LEAKAGE", MESSAGE)
    for key in ("uri", "path", "prefix"):
        if entry.get(key):
            refuse_path(entry[key])


def admitted(paths) -> tuple[list[str], int]:
    """Paths of a listing outside the closed lineage, and how many were excluded, decided from names only."""
    kept, excluded = [], 0
    for p in paths:
        if is_closed_path(p):
            excluded += 1
        else:
            kept.append(p)
    return kept, excluded
