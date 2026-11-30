"""D-72 workstream B: complete the stored P0 Grounding DINO output of a clip on every frame, for the demonstration store.

P0 ran Grounding DINO tiny on every 4th E2_2006 frame (cost). This runs the same P0 detector function
(`research/m1c/p0_detect.grounding_dino`, m1c1-claude) on the frames P0 skipped, after first re-running it on the first
stored frame of each view and checking that the output reproduces P0's stored output (same detections and classes; boxes within
0.05 px and scores within 0.001: CPU floating-point differences between runs are of order 0.006 px and 2e-4). The P0 file is never
changed; the merged result is written under the demo output.

  tools/offline_tests.sh env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=../ai-surveillance--m1c1-claude/src \
      .venv-det/bin/python research/workflow/demo_gd_fill.py <m1c1 worktree> <staged clip dir> <stored gd.json> <out gd.json>
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

m1c1, staged, stored, out = (Path(a) for a in sys.argv[1:5])
sys.path.insert(0, str(m1c1 / "research/m1b"))
sys.path.insert(0, str(m1c1 / "research/m1c"))
import cv2  # noqa: E402
import p0_detect as p0  # noqa: E402

clip = p0.guard(staged)
res = json.loads(stored.read_text())
one = p0.grounding_dino(p0.EXT_CLASSES)
dets = {view: dict(per) for view, per in res["detections"].items()}
check = {}
for view in sorted(dets):
    frames = sorted(p0.guard(clip / view).glob("frame_*.png"))
    first = min(dets[view], key=int)
    img = cv2.imread(str(p0.guard(clip / view / f"frame_{int(first):04d}.png")), cv2.IMREAD_COLOR)[:, :, ::-1].copy()
    new, old = (sorted(x, key=lambda d: (d["class"], d["box"])) for x in (one(img), dets[view][first]))
    check[view] = len(new) == len(old) and all(a["class"] == b["class"] and max(abs(u - v) for u, v in zip(a["box"], b["box"])) <= 0.05
                                               and abs(a["score"] - b["score"]) <= 1e-3 for a, b in zip(new, old))
    if not check[view]:
        raise SystemExit(f"STOP: {view} frame {first}: Grounding DINO does not reproduce the stored P0 output")
    for p in frames:
        k = str(int(p.stem.split("_")[1]))
        if k in dets[view]:
            continue
        t = time.perf_counter()
        img = cv2.imread(str(p0.guard(p)), cv2.IMREAD_COLOR)[:, :, ::-1].copy()
        dets[view][k] = one(img)
        print(view, k, round(time.perf_counter() - t, 1), "s", flush=True)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({**res, "frame_stride": 1, "detections": dets, "completed_by": "research/workflow/demo_gd_fill.py (D-72)",
                           "p0_frames_reproduced": check, "p0_stored_sha256": __import__("hashlib").sha256(stored.read_bytes()).hexdigest()},
                          sort_keys=True))
print("written", out)
