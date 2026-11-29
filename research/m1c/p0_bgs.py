"""P0 appearance-independent challenger (main .venv): background subtraction on the staged RGB frames of a fixed camera.

  PYTHONPATH=src .venv/bin/python research/m1c/p0_bgs.py E1_1001 ... -> out/m1c/p0/raw/<clip>/bgs.json

OpenCV MOG2 (history 50, varThreshold 16, shadows detected and discarded), one pass per view in frame order, then a 3x3
open and a 7x7 close, and connected components with >= 50 px as class-free "object" boxes (score 1.0). Frames are read
only from the staged tree (p0_common.guard). Exploratory defaults, not tuned on the reference. The first frames are a
warm-up in which the model learns the background (reported, not removed).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p0_common import guard  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
STAGED = ROOT / "out/m1c/p0/staged"
RAW = ROOT / "out/m1c/p0/raw"
PARAMS = {"history": 50, "varThreshold": 16, "detectShadows": True, "open_px": 3, "close_px": 7, "min_area_px": 50}


def run(clip: str) -> dict:
    root = guard(STAGED / clip)
    dets, times = {}, {}
    for view in ("ceiling", "eye"):
        sub = cv2.createBackgroundSubtractorMOG2(history=PARAMS["history"], varThreshold=PARAMS["varThreshold"],
                                                 detectShadows=PARAMS["detectShadows"])
        dets[view], times[view] = {}, []
        for p in sorted(guard(root / view).glob("frame_*.png")):
            k = int(p.stem.split("_")[1])
            img = cv2.imread(str(guard(p)), cv2.IMREAD_COLOR)
            t0 = time.perf_counter()
            fg = sub.apply(img)
            fg = np.where(fg == 255, 255, 0).astype(np.uint8)  # 127 = shadow
            fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((PARAMS["open_px"],) * 2, np.uint8))
            fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((PARAMS["close_px"],) * 2, np.uint8))
            n, _, stats, _ = cv2.connectedComponentsWithStats(fg)
            dets[view][str(k)] = [{"class": "object", "score": 1.0,
                                   "box": [float(x), float(y), float(x + w), float(y + h)]}
                                  for x, y, w, h, a in stats[1:] if a >= PARAMS["min_area_px"]]
            times[view].append(round(time.perf_counter() - t0, 4))
    return {"arm": "bgs", "classes": ["object"], "params": PARAMS, "model_load_s": 0.0, "frame_s": times, "detections": dets,
            "staged_manifest_sha256": json.loads((root / "staged_manifest.json").read_text())["files_sha256"]}


if __name__ == "__main__":
    for c in sys.argv[1:]:
        (RAW / c).mkdir(parents=True, exist_ok=True)
        (RAW / c / "bgs.json").write_text(json.dumps(run(c), sort_keys=True))
        print(c, "bgs written")
