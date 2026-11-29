"""M1c.1 X3: E2 occupancy-bound counterexamples, their causes, and two alternative interval estimators
(Research Owner direction 2026-11-28, item 3). Exploratory synthetic evidence at the reference-input level.
No definition, unknown-handling rule or bound is adopted: CR-044 governs the measurand and its unknown handling.

  PYTHONPATH=src .venv/bin/python research/m1c/x3_occupancy.py -> research/m1c/x3_results.json

Population and observations: the X2 S6 rows (E2 seeds 2001-2012, sigma 2 px, X2 RNG seed), for the declared load placement
and for the two X2 S5 off-place loads (forward +0.15 m, lateral +0.10 m), which stress the declared-placement assumption.

Candidate bounds examined (time in seconds over each scene; reference = time the true worker position is inside the
true load rectangle, the X1/X2 reference used so far):
  X2-lower      resolved frames classified inside.
  X1-upper      X2-lower plus every unresolved frame that is load-eligible.
  X2-reach      X1-upper tightened by stale-pose and worker-reachability exclusions (vmax 2.0 m/s, 0.15 m tolerance).
A bound "fails" on a scene when lower > reference + 1e-9 or upper < reference - 1e-9.
Each failing frame is attributed to one cause:
  false_inside       resolved, estimated inside, truly outside (raises the lower bound above the reference)
  false_outside      resolved, estimated outside, truly inside (missing from every upper bound)
  ineligible_skip    truly inside, unresolved, and skipped because the simulator's load-eligibility flag was false
                     (that flag is reference-side visibility, so its use inside a bound is an implementation defect)
  stale_pose_excl    truly inside, person observed, excluded against an earlier load pose
  reach_excl         truly inside, person unobserved, excluded by the reachability test
Alternatives (no reference-side input; margins from the other scenes only):
  M   margin interval: a resolved frame is certainly inside if d <= -m, certainly outside if d >= +m, otherwise unknown;
      every unresolved frame is unknown. lower = certain-inside time, upper = certain-inside + unknown time.
      m = the largest |boundary-distance error| over resolved frames of the other 11 scenes for the same arm and variant
      (leave-one-scene-out); a q95 variant is reported for comparison.
  MR  M plus exclusions for unknown frames that cannot be inside: person observed and its distance to the nearest
      earlier or later load pose exceeds m + v_load*|dt|; or person unobserved and, from both nearest observed
      positions, the worker could not reach the load rectangle inflated by m + v_load*|dt| at v_worker.
      v_worker = 2.0 m/s and v_load = 2.0 m/s are assumed kinematic limits (exploratory, sensitivity at 1.5 and 3.0).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/m1c"))
import x1_screen as x  # noqa: E402
import x2_sensitivity as x2  # noqa: E402
from rq1.measure import estimators as est  # noqa: E402

OUT_JSON = ROOT / "research/m1c/x3_results.json"
NOM = est.Declared()
EPS = 1e-9
VARIANTS = {"declared_placement": (0.0, 0.0), "forward_+0.15m": (0.15, 0.0), "lateral_+0.10m": (0.0, 0.10)}


def code_commit():
    import subprocess
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "research/m1c/x1_screen.py", "research/m1c/x2_sensitivity.py",
                            "research/m1c/x3_occupancy.py"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return sha + ("+uncommitted" if dirty else "")


def sd(p, pose):
    return est.signed_boundary_distance(p, *pose[:3], NOM.load_length_m, NOM.load_width_m)


def x2_bounds_with_causes(frames, dt, vmax=2.0):
    """Recompute the X2 bounds frame by frame (same logic as x2_sensitivity.occupancy_bounds) and attribute failures."""
    ref, lower, x1u, reach = x2.occupancy_bounds(frames, dt, vmax)
    obs_idx = [i for i, f in enumerate(frames) if f["person"] is not None]
    causes = {"false_inside": 0, "false_outside": 0, "ineligible_skip": 0, "stale_pose_excl": 0, "reach_excl": 0}
    last_pose = None
    for i, f in enumerate(frames):
        if f["pose"] is not None:
            last_pose = f["pose"]
        resolved = f["pose"] is not None and f["person"] is not None
        if resolved:
            inside = sd(f["person"], f["pose"]) <= 0
            causes["false_inside"] += inside and not f["ref_in"]
            causes["false_outside"] += (not inside) and f["ref_in"]
            continue
        if not f["ref_in"]:
            continue
        if not f["load_eligible"]:
            causes["ineligible_skip"] += 1
            continue
        pose = f["pose"] or last_pose
        if pose is None:
            continue
        if f["person"] is not None:
            causes["stale_pose_excl"] += sd(f["person"], pose) > 0.15
            continue
        before = [j for j in obs_idx if j < i]
        after = [j for j in obs_idx if j > i]
        ok = all(sd(frames[j]["person"], pose) <= vmax * abs(i - j) * dt for j in ([before[-1]] if before else []) + ([after[0]] if after else []))
        causes["reach_excl"] += not ok
    return {"reference_s": ref, "x2_lower_s": lower, "x1_upper_s": x1u, "x2_reach_upper_s": reach}, causes


def boundary_errors(frames, place_true):
    """|d_est - d_true| on resolved frames (d_true from the true worker position and true load rectangle)."""
    out = []
    for f in frames:
        if f["pose"] is not None and f["person"] is not None:
            out.append(abs(sd(f["person"], f["pose"]) - sd(f["person_true"], place_true[f["k"]])))
    return out


def alt_bounds(frames, dt, m, v_worker, v_load, reach: bool):
    n = len(frames)
    poses = [i for i, f in enumerate(frames) if f["pose"] is not None]
    seen = [i for i, f in enumerate(frames) if f["person"] is not None]
    lower = upper = 0.0
    for i, f in enumerate(frames):
        if f["pose"] is not None and f["person"] is not None:
            d = sd(f["person"], f["pose"])
            if d <= -m:
                lower += dt
                upper += dt
            elif d < m:
                upper += dt
            continue
        if not reach:
            upper += dt
            continue
        near = [j for j in ([max([j for j in poses if j < i], default=None)] + [min([j for j in poses if j > i], default=None)]) if j is not None]
        if not near:
            upper += dt
            continue

        def can_be_inside(p, lag):
            # p is within reach of at least one nearby pose inflated by the margin and the load's possible motion
            return any(sd(p, frames[j]["pose"]) <= m + v_load * abs(i - j) * dt + lag for j in near)

        if f["person"] is not None:
            upper += dt * can_be_inside(f["person"], 0.0)
            continue
        refs = [j for j in ([max([j for j in seen if j < i], default=None)] + [min([j for j in seen if j > i], default=None)]) if j is not None]
        if not refs:
            upper += dt
            continue
        # every observed anchor must allow reaching the inflated rectangle within its own elapsed time
        upper += dt * all(can_be_inside(frames[j]["person"], v_worker * abs(i - j) * dt) for j in refs)
    return lower, upper


def scene_rows(scenes, variant):
    rng = np.random.default_rng(x2.RNG_SEED)
    truth = x2.Truth(NOM, VARIANTS[variant])
    rows = [x2.e2_rows(sc, rng, truth) for sc in scenes]
    places = [[truth.place(sc["fork"][k]) for k in range(len(sc["t"]))] for sc in scenes]
    return rows, places


def main():
    scenes = [x.scene("E2", s) for s in x2.E2_SEEDS]
    dt = 1.0 / x.FPS
    res = {"experiment": "M1c.1 X3 E2 occupancy counterexamples and alternatives", "code_commit": code_commit(),
           "status": "exploratory synthetic, reference-input level; no bound or unknown rule adopted (CR-044)",
           "population": list(x2.E2_SEEDS), "variants": {}}
    for variant in VARIANTS:
        rows, places = scene_rows(scenes, variant)
        arms = list(rows[0])
        vres = {}
        for arm in arms:
            per = []
            errs = [boundary_errors(r[arm]["frames"], pl) for r, pl in zip(rows, places)]
            for si, (r, pl) in enumerate(zip(rows, places)):
                frames = r[arm]["frames"]
                b, causes = x2_bounds_with_causes(frames, dt)
                others = [e for sj, es in enumerate(errs) if sj != si for e in es]
                m_max = max(others) if others else math.inf
                m_q95 = float(np.quantile(others, 0.95)) if others else math.inf
                alts = {"M_max": alt_bounds(frames, dt, m_max, 2.0, 2.0, False), "M_q95": alt_bounds(frames, dt, m_q95, 2.0, 2.0, False)}
                for vw in (1.5, 2.0, 3.0):
                    alts[f"MR_max_vw{vw}"] = alt_bounds(frames, dt, m_max, vw, 2.0, True)
                alts["MR_q95_vw2.0"] = alt_bounds(frames, dt, m_q95, 2.0, 2.0, True)
                per.append({"seed": scenes[si]["seed"], "kind": scenes[si]["kind"], **{k: round(v, 3) for k, v in b.items()},
                            "x2_lower_fails": bool(b["x2_lower_s"] > b["reference_s"] + EPS),
                            "x1_upper_fails": bool(b["x1_upper_s"] < b["reference_s"] - EPS),
                            "x2_reach_fails": bool(b["x2_reach_upper_s"] < b["reference_s"] - EPS), "failure_frames_by_cause": {c: int(v) for c, v in causes.items()},
                            "margin_max_m": round(m_max, 3), "margin_q95_m": round(m_q95, 3),
                            "alternatives": {k: {"lower_s": round(lo, 3), "upper_s": round(up, 3),
                                                 "covers": bool(lo <= b["reference_s"] + EPS and up >= b["reference_s"] - EPS)}
                                             for k, (lo, up) in alts.items()}})
            summary = {"scenes": len(per), "reference_s": round(sum(p["reference_s"] for p in per), 2),
                       "scenes_ref_positive": int(sum(p["reference_s"] > 0 for p in per))}
            for key in ("x2_lower_fails", "x1_upper_fails", "x2_reach_fails"):
                summary[key] = int(sum(p[key] for p in per))
            summary["failure_frames_by_cause"] = {c: sum(p["failure_frames_by_cause"][c] for p in per) for c in per[0]["failure_frames_by_cause"]}
            for k in per[0]["alternatives"]:
                summary[k] = {"covers_scenes": int(sum(p["alternatives"][k]["covers"] for p in per)),
                              "lower_s": round(sum(p["alternatives"][k]["lower_s"] for p in per), 2),
                              "upper_s": round(sum(p["alternatives"][k]["upper_s"] for p in per), 2)}
            vres[arm] = {"summary": summary, "scenes": per}
        res["variants"][variant] = vres
        print(variant, "done", flush=True)
    body = json.dumps(res, indent=1, sort_keys=True, default=float)
    res["digest_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True, default=float))
    print(OUT_JSON, res["digest_sha256"][:16])


if __name__ == "__main__":
    main()
