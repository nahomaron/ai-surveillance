"""R0 landmark-feasibility summary for rendered clips (reference side only; never an inference input).

PYTHONPATH=src .venv/bin/python research/m1c/render/r0_feasibility.py out/m1c/render/clips/E1_1001 ... > research/m1c/render/r0_feasibility.json
For each clip, view and landmark group it counts frames where the landmark is
  in_image   : projects inside the frame;
  inferable  : in_image and no other asset lies on the camera ray (its own asset may cover the point, e.g. the tyre over
               its floor contact, so the point must be inferred from that asset's visible surface);
  direct     : inferable and not self-occluded (the exact point is visible).
Mask check: for every inferable landmark, whether the owner's mask colour lies within R px (mask resolution) of the
projected point. This checks that the reference masks and landmark export agree; it says nothing about detection.
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import cv2
import numpy as np

R = 6
GROUP = {"foot": "person foot contact", "whee": "forklift wheel contact", "load": "load corner"}
CLS = {"foot": "person", "whee": "forklift", "load": "load"}


def clip_summary(d):
    d = Path(d)
    lm = json.loads((d / "reference/landmarks.json").read_text())
    prov = json.loads((d / "provenance/render_cycles.json").read_text())
    ids = prov["mask_ids"]
    scale = prov["resolution_percentage"] / 100.0
    agg = defaultdict(lambda: {"frames": 0, "in_image": 0, "inferable": 0, "direct": 0, "mask_hit": 0})
    masks = {}
    for r in lm["rows"]:
        g = r["landmark"][:4]
        a = agg[(r["view"], GROUP[g])]
        a["frames"] += 1
        if not r["in_image"]:
            continue
        a["in_image"] += 1
        if not r["clear_of_other_assets"]:
            continue
        a["inferable"] += 1
        a["direct"] += int(not r["self_occluded"])
        key = (r["view"], r["frame"])
        if key not in masks:
            masks[key] = cv2.imread(str(d / f"reference/masks/{r['view']}/frame_{r['frame']:04d}.png"), cv2.IMREAD_COLOR)[:, :, ::-1]
        m = masks[key]
        u, v = (int(round(c * scale)) for c in r["pixel_blender"])
        win = m[max(0, v - R):v + R + 1, max(0, u - R):u + R + 1].astype(float) / 255.0
        target = np.array(ids[CLS[g]])
        a["mask_hit"] += int(np.any(np.all(np.abs(win - target) < 0.1, axis=-1)))
    return {f"{v}/{g}": a for (v, g), a in sorted(agg.items())}


if __name__ == "__main__":
    out = {"script": "research/m1c/render/r0_feasibility.py", "mask_radius_px": R,
           "clips": {Path(d).name: clip_summary(d) for d in sys.argv[1:]}}
    print(json.dumps(out, indent=1, sort_keys=True))
