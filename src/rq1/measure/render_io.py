"""Inference-side reader for rendered M1c clips (D-71.1: ordinary inference strictly separate from simulator-derived
reference measurements).

A rendered clip directory holds inference/ (frames, timestamps, calibration), reference/ (landmarks, masks), sim/
(the scene specification) and provenance/. Ordinary inference may read inference/ only. Evaluation code reads
reference/ through `load_reference`, which names that purpose explicitly.
"""
from __future__ import annotations

import json
from pathlib import Path

PRIVILEGED = ("reference", "sim")


class PrivilegedPath(PermissionError):
    pass


def guard_inference_path(path) -> Path:
    p = Path(path).resolve()
    if any(part in PRIVILEGED for part in p.parts):
        raise PrivilegedPath(f"inference may not read simulator-derived material: {path}")
    return p


def load_inference(clip_dir) -> dict:
    """Calibration, timestamps and frame paths per view, from <clip>/inference only."""
    root = guard_inference_path(Path(clip_dir) / "inference")
    cal = json.loads((root / "calibration.json").read_text())
    frames = {v: sorted(str(p) for p in (root / v).glob("frame_*.png")) for v in cal["cameras"]}
    return {"fps": cal["fps"], "t_s": {int(k): v for k, v in cal["t_s"].items()}, "cameras": cal["cameras"], "frames": frames}


def load_reference(clip_dir) -> dict:
    """Evaluation only: the simulator-derived landmark reference."""
    return json.loads((Path(clip_dir) / "reference/landmarks.json").read_text())
