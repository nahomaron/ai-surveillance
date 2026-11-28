"""Rendering benchmark before scaling (D-71.1). Runs the Blender builder on one scene for a grid of resolution and
sample settings and records wall time, CPU time and peak memory per configuration.

  PYTHONPATH=src .venv/bin/python research/m1c/render/bench.py E1 1004 -> research/m1c/render/bench_results.json
"""
from __future__ import annotations

import json
import platform
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BLENDER = Path("/Users/m80007279/Desktop/Sari Project/tools/Blender-4.5.17.app/Contents/MacOS/Blender")
GRID = [(100, 16), (100, 8), (50, 16), (50, 8)]  # (resolution %, samples)
FRAMES = "20,60"


def run(spec, out, scale, samples, extra=()):
    cmd = ["/usr/bin/time", "-l", str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P",
           str(ROOT / "research/m1c/render/blender_build.py"), "--", "--spec", str(spec), "--out", str(out),
           "--engine", "CYCLES", "--samples", str(samples), "--scale", str(scale), "--frames", FRAMES, *extra]
    t0 = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True, text=True)
    wall = time.perf_counter() - t0
    if p.returncode != 0 or "RQ1_RENDER_DONE" not in p.stdout:
        raise SystemExit(p.stdout[-2000:] + p.stderr[-2000:])
    rss = int(re.search(r"(\d+)\s+maximum resident set size", p.stderr).group(1))
    user = float(re.search(r"([\d.]+) user", p.stderr).group(1))
    prov = json.loads((out / "provenance/render_cycles.json").read_text())
    return {"resolution_percentage": scale, "samples": samples, "wall_s": round(wall, 1), "cpu_user_s": user,
            "peak_rss_mb": round(rss / 1e6), "per_frame_s": prov["render_s"], "mask_per_frame_s": prov["mask_render_s"],
            "build_s": prov["build_s"]}


def main(objective, seed):
    base = ROOT / f"out/m1c/render/bench_{objective}_{seed}"
    spec = ROOT / f"out/m1c/render/{objective}_{seed}/sim/scene_spec.json"
    rows = []
    for scale, samples in GRID:
        out = base / f"r{scale}_s{samples}"
        rows.append(run(spec, out, scale, samples, ("--masks", "--reference") if (scale, samples) == GRID[-1] else ()))
        print(rows[-1], flush=True)
    res = {"machine": {"platform": platform.platform(), "cpu_count": 4, "ram_gb": 8, "gpu": "Intel HD Graphics 6000",
                       "note": "Blender 4.5 GPU engines (EEVEE, Workbench) crash at GPU context creation on this GPU; Cycles CPU only"},
           "blender": "4.5.17 LTS (2f5ec98689b8)", "scene": f"{objective} {seed}", "frames": FRAMES, "views": "ceiling,eye",
           "rows": rows}
    (ROOT / "research/m1c/render/bench_results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
