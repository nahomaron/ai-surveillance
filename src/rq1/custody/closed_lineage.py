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
import stat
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


def _protected_identifier(value: str) -> bool:
    value = value.casefold()
    return (value in closed_artifacts() or value in closed_recordings() or value in closed_runs()
            or value == MIXED_ARCHIVE or run_of_name(value) in closed_runs())


def _resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise ContractError("ERR-LEAKAGE", "Cannot resolve input path") from exc


def is_closed_path(path: str | os.PathLike) -> bool:
    """Check both names and refuse regular files with ambiguous hard-link provenance."""
    path = Path(path)
    resolved = _resolve(path)
    if any(_protected_identifier(part) for candidate in (path, resolved) for part in candidate.parts):
        return True
    try:
        info = resolved.stat()
    except FileNotFoundError:
        return False
    except (OSError, ValueError) as exc:
        raise ContractError("ERR-LEAKAGE", "Cannot inspect input path") from exc
    return stat.S_ISREG(info.st_mode) and info.st_nlink > 1


def refuse_path(path: str | os.PathLike) -> None:
    if is_closed_path(path):
        raise ContractError("ERR-LEAKAGE", MESSAGE)


def checked_path(root: Path, path: Path) -> Path:
    """Check an application path against the caller's designated root before I/O."""
    refuse_path(path)
    resolved = _resolve(path)
    if not resolved.is_relative_to(_resolve(root)):
        raise ContractError("ERR-LEAKAGE", "Input path is outside its designated root")
    return resolved


def _regular_file(path: Path) -> Path:
    if not path.is_file():
        raise ContractError("ERR-SPEC", "Input must be an existing regular file")
    return path


def checked_file(root: Path, path: Path) -> Path:
    return _regular_file(checked_path(root, path))


def media_path(path: str | os.PathLike) -> Path:
    refuse_path(path)
    return _regular_file(_resolve(Path(path)))


def refuse_entry(entry: dict) -> None:
    for key in ("run", "rec_id", "recording_id", "s1", "s3", "s4", "s0", "s4_artifact_id", "s5_artifact_id"):
        value = entry.get(key)
        if value is not None and (not isinstance(value, str) or _protected_identifier(value)):
            raise ContractError("ERR-LEAKAGE", MESSAGE)
    for key in ("uri", "path", "prefix", "video"):
        if entry.get(key):
            if not isinstance(entry[key], (str, os.PathLike)):
                raise ContractError("ERR-SPEC", "Input path must be a string or path")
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
