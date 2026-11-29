"""P0 tracking diagnostic (.venv-det): re-run ByteTrack on the stored S2 detections of a clip with the registered C'
parameters and with one diagnostic change, fuse_score = False (association by IoU alone).

  PYTHONPATH=src ../ai-surveillance/.venv-det/bin/python research/m1c/p0_track.py E1_1001 -> out/m1c/p0/raw/<clip>/s2_tracking.json

Reason: with fuse_score the association similarity is IoU x score, so detections scoring about 0.1 (the forklift in
these renders) can never reach the match threshold (1 - 0.8 = 0.2) and no track is confirmed. The diagnostic arm
isolates that mechanism. It is not a proposed configuration.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from p0_common import S2_THRESHOLDS  # noqa: E402
from rq1.tracking import bytetrack  # noqa: E402

RAW = ROOT / "out/m1c/p0/raw"


def rows_of(per_frame):
    rows = []
    for k in sorted(int(x) for x in per_frame):
        for i, d in enumerate(per_frame[str(k)]):
            if d["score"] >= S2_THRESHOLDS[d["class"]]:
                rows.append({"frame_index": k, "det_index": i, "class": d["class"], "bbox_xyxy_px": d["box"], "score": d["score"]})
    return sorted(int(x) for x in per_frame), rows


def main(clip):
    res = json.loads((RAW / clip / "s2.json").read_text())
    base = bytetrack.cprime_params(bytetrack.default_config()["params"], S2_THRESHOLDS)
    variants = {"cprime_registered": base, "cprime_fuse_score_off": {c: {**p, "fuse_score": False} for c, p in base.items()}}
    out = {}
    for name, params in variants.items():
        out[name] = {"params": params, "logs": {}}
        for view, per_frame in res["detections"].items():
            frames, rows = rows_of(per_frame)
            out[name]["logs"][view] = {c: bytetrack.run_class(frames, rows, c, params[c]) for c in bytetrack.CLASSES}
    (RAW / clip / "s2_tracking.json").write_text(json.dumps(out, sort_keys=True))
    print(clip, "tracking variants written")


if __name__ == "__main__":
    for c in sys.argv[1:]:
        main(c)
