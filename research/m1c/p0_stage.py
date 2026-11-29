"""P0 step 1 (main .venv): stage an RGB + calibration-only copy of each rendered clip for footage-only inference.

  PYTHONPATH=src .venv/bin/python research/m1c/p0_stage.py out/m1c/render/clips/E1_1001 ... -> out/m1c/p0/staged/<clip>/

Only what `rq1.measure.render_io.load_inference` returns is copied (it refuses reference/ and sim/ paths). The staged tree
holds `calibration.json` (already scaled to RGB pixel coordinates), `<view>/frame_*.png` and a SHA-256 manifest. The
detector step reads only this tree; the simulator reference stays in the render directory for evaluation.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from rq1.measure import render_io

ROOT = Path(__file__).resolve().parents[2]
STAGED = ROOT / "out/m1c/p0/staged"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage(clip_dir: Path) -> dict:
    inf = render_io.load_inference(clip_dir)
    dst = STAGED / clip_dir.name
    if dst.exists():
        shutil.rmtree(dst)
    files = {}
    for view, paths in inf["frames"].items():
        (dst / view).mkdir(parents=True)
        for p in paths:
            q = dst / view / Path(p).name
            shutil.copyfile(p, q)
            files[f"{view}/{q.name}"] = sha(q)
    cal = {"fps": inf["fps"], "t_s": {str(k): v for k, v in sorted(inf["t_s"].items())}, "cameras": inf["cameras"]}
    (dst / "calibration.json").write_text(json.dumps(cal, sort_keys=True, indent=1))
    files["calibration.json"] = sha(dst / "calibration.json")
    manifest = {"source_clip": clip_dir.name, "files": files,
                "files_sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()}
    (dst / "staged_manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=1))
    return {"clip": clip_dir.name, "n_files": len(files), "files_sha256": manifest["files_sha256"]}


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(json.dumps(stage(Path(a))))
