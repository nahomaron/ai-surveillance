"""Scene specification for the Blender renderer (M1c.1, D-71.1). Runs in the project venv.

  PYTHONPATH=src .venv/bin/python research/m1c/render/export_spec.py E1 1004 out/m1c/render/E1_1004

Writes <out>/sim/scene_spec.json: the generator world state of one allocation-v1 development scene (refused for
reserved seeds and layout family C by the X1 generator), the cameras, and the declared class dimensions. The spec is
simulator input. It sits under sim/, which the inference path never reads.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import x1_screen as x  # noqa: E402

SPEC_VERSION = "rq1-m1c-render-spec-v1"


def spec(objective: str, seed: int) -> dict:
    sc = x.scene(objective, seed)
    d = x.DECL
    return {
        "spec_version": SPEC_VERSION, "generator": sc["generator"], "objective": objective, "seed": seed,
        "family": sc["family"], "kind": sc["kind"], "fps": x.FPS, "n_frames": x.N_FRAMES, "width": x.W, "height": x.H,
        "t_s": [float(v) for v in sc["t"]],
        "forklift": [[float(a) for a in r] for r in sc["fork"]],
        "person": [[float(a) for a in r] for r in sc["person"]], "person_yaw": float(sc["person_yaw"]),
        "load_underside_m": None if sc["load_h"] is None else [float(v) for v in sc["load_h"]],
        "solids": [[lo.tolist(), hi.tolist()] for lo, hi in sc["solids"]],
        "cameras": sc["cams"],
        "declared": {"fork_length_m": d.fork_length_m, "fork_width_m": d.fork_width_m,
                     "wheels": [list(w) for w in d.wheels], "load_length_m": d.load_length_m,
                     "load_width_m": d.load_width_m, "load_offset_m": d.load_offset_m},
    }


def main(argv):
    objective, seed, out = argv[0], int(argv[1]), Path(argv[2])
    s = spec(objective, seed)
    (out / "sim").mkdir(parents=True, exist_ok=True)
    body = json.dumps(s, sort_keys=True, indent=1)
    (out / "sim/scene_spec.json").write_text(body)
    print(out / "sim/scene_spec.json", hashlib.sha256(body.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main(sys.argv[1:])
