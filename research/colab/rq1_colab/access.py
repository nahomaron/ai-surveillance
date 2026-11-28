"""Terminal D-66 controls for the packaged Colab runner and arrival verifier."""
from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

CLOSED_JOBS = frozenset({"test", "reporting_test"})


@lru_cache(maxsize=1)
def identifiers():
    rows = json.loads(files(__package__).joinpath("closed_sdg.json").read_text(encoding="utf-8"))
    uris, hashes = zip(*rows.values())
    lineage = json.loads(files(__package__).joinpath("closed_sdg_lineage.json").read_text(encoding="utf-8"))
    # The v2 test list (471) plus every other camera of the 48 closed runs (480 in all; AR-76).
    return (frozenset(rows) | frozenset(lineage["recordings"]), frozenset(Path(uri).name for uri in uris),
            frozenset(hashes), frozenset(lineage["runs"]))


def run_of_name(name: str) -> str | None:
    """RGB-tier run of an SDG file name `<20-character hash>_<run>.<view>.<kind>` (as rq1.adapters.registration)."""
    head, sep, rest = Path(name).name.split(".")[0].partition("_")
    return rest if sep and rest and len(head) == 20 else None


def refuse_job(job: str | None) -> None:
    if job in CLOSED_JOBS:
        raise ValueError("D-66 permanently closed the SDG final test")


def refuse_path(path: Path) -> None:
    names, runs = identifiers()[1], identifiers()[3]
    if any(p.name in names or run_of_name(p.name) in runs for p in (path, path.resolve())):
        raise ValueError("D-66 permanently closed the SDG final test")


def refuse_camera(camera: dict, data_root: Path | None = None) -> None:
    recs, _, hashes, _ = identifiers()
    uri = camera.get("uri")
    if camera.get("set") == "test" or camera["rec_id"] in recs or camera.get("sha256") in hashes:
        raise ValueError("D-66 permanently closed the SDG final test")
    if uri is not None:
        refuse_path((data_root or Path()) / uri)


def refuse_manifest(job: dict, data_root: Path | None = None) -> None:
    refuse_job(job.get("job"))
    for camera in job["cameras"]:
        refuse_camera(camera, data_root)
