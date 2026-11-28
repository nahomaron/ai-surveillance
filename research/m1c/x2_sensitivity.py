"""M1c.1 X2: sensitivity screen on the X1 parametric scenes (Owner review items 1, 3, 4, 5, 6 and 7, 2026-11-28).
Exploratory synthetic evidence at the reference-input level (D-67 D5). Nothing is validated, no criterion is applied,
and E2 occupancy and footprint remain the plan's proposed quantities (CR-044).

  PYTHONPATH=src .venv/bin/python research/m1c/x2_sensitivity.py  -> research/m1c/x2_results.json, x2_report.md

Population: the X1 allocation-v1 development seeds (E1 1001-1012, E2 2001-2012), sigma = 2 px unless stated.
Sub-screens, each changing one factor against the X1 nominal:
  S1 dimensions: the true wheel layout differs from the declared one (wheelbase x0.8 to x1.2, track x0.9 and x1.1, and
     two other forklift models); estimators keep the X1 declared layout. Reports position and clearance error and the
     rigid-fit residual as a mismatch detector.
  S2 calibration: tilt only (0.25, 0.5, 1.0 deg), camera height only (x1.01, x1.02, x1.05), and both (X1 s2_cal).
  S3 frame rate: one 300 fps truth per scene, subsampled to 5, 10 and 30 fps; speed on a 0.5 s window; minimum
     clearance per scene against the 300 fps reference minimum.
  S4 speed reference: the X1 speed error against the fitted reference (shared estimator) and against the analytic
     generator speed, and the fitted-reference error itself.
  S5 E2 footprint: the true load sits off its declared place on the forks (forward +0.15 m, lateral +0.10 m);
     estimators keep the declared offset.
  S6 E2 occupancy: why frames are unresolved, and a reachability-tightened upper bound (assumed worker speed limits).
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/m1c"))
import x1_screen as x  # noqa: E402
from rq1.measure import estimators as est  # noqa: E402
from rq1.substrate import geometry, kinematics  # noqa: E402

OUT_JSON = ROOT / "research/m1c/x2_results.json"
OUT_MD = ROOT / "research/m1c/x2_report.md"
NOMINAL = est.Declared()
E1_SEEDS, E2_SEEDS = range(1001, 1013), range(2001, 2013)
RNG_SEED = 20261129


def rmse(v):
    return None if not v else math.sqrt(sum(a * a for a in v) / len(v))


def r(v, d=3):
    return None if v is None else round(float(v), d)


# ------------------------------------------------------------------------------------------------ truth patching

class Truth:
    """Temporarily replace the X1 truth-side layout (x.DECL: wheel layout and body used by the observer) and the load
    placement on the forks, without touching what the estimators receive."""

    def __init__(self, decl=NOMINAL, load_shift=(0.0, 0.0)):
        self.decl, self.shift = decl, load_shift

    def place(self, state):
        lx, ly, lyaw = est.load_from_forklift(tuple(state), NOMINAL)
        c, s = math.cos(lyaw), math.sin(lyaw)
        return lx + c * self.shift[0] - s * self.shift[1], ly + s * self.shift[0] + c * self.shift[1], lyaw

    def __enter__(self):
        self.saved = (x.DECL, x.load_obb, x.landmarks_world)
        x.DECL = self.decl
        orig_lw = self.saved[2]
        place = self.place

        def load_obb(state, h):
            lx, ly, yaw = place(state)
            return (np.array([lx, ly]), yaw, np.array([-NOMINAL.load_length_m / 2, -NOMINAL.load_width_m / 2, h]),
                    np.array([NOMINAL.load_length_m / 2, NOMINAL.load_width_m / 2, h + x.LOAD_TOP]))

        def landmarks_world(sc, k):
            out = orig_lw(sc, k)
            if "load" in out:
                lx, ly, lyaw = place(sc["fork"][k])
                c, s = math.cos(lyaw), math.sin(lyaw)
                out["load"] = {n: np.array([lx + c * a - s * b, ly + s * a + c * b, sc["load_h"][k]])
                               for n, (a, b) in est.load_corner_model(NOMINAL).items()}
            return out

        x.load_obb, x.landmarks_world = load_obb, landmarks_world
        return self

    def __exit__(self, *a):
        x.DECL, x.load_obb, x.landmarks_world = self.saved


def scaled_wheels(base=NOMINAL, wheelbase=1.0, track=1.0):
    return replace(base, wheels=tuple((n, a * wheelbase, b * track) for n, a, b in base.wheels))


# ------------------------------------------------------------------------------------------------ E1 estimation

def fit_residual(points, pose, model):
    names = sorted(set(points) & set(model))
    px, py, yaw = pose
    c, s = math.cos(yaw), math.sin(yaw)
    d = [math.dist(points[n], (px + c * model[n][0] - s * model[n][1], py + s * model[n][0] + c * model[n][1])) for n in names]
    return rmse(d)


def estimate(obs, cals, frames, decl=NOMINAL):
    """X1 methods B-T24, L, P, V with an explicit declared layout. Returns positions, yaws and rigid-fit residuals."""
    model = est.wheel_model(decl)
    out = {}
    for k in frames:
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                o = obs[(view, cls, k)]
                out[("B-T24", view, cls, k)] = est.box_t24(cals[view], o, decl)
                pts = est.floor_points(cals[view], o)
                out[("L", view, cls, k)] = est.landmark_mean(pts)
                if cls == "forklift":
                    pose = est.rigid_floor_pose(pts, model)
                    out[("P", view, cls, k)] = pose[:2] if pose else None
                    out[("P-yaw", view, cls, k)] = pose[2] if pose else None
                    out[("P-res", view, cls, k)] = fit_residual(pts, pose, model) if pose and len(set(pts) & set(model)) >= 3 else None
                else:
                    out[("P", view, cls, k)] = out[("L", view, cls, k)]
        for cls in ("person", "forklift"):
            pts = est.fused_floor_points(cals, {v: obs[(v, cls, k)] for v in ("ceiling", "eye")})
            if cls == "forklift":
                pose = est.rigid_floor_pose(pts, model)
                out[("V", "both", cls, k)] = pose[:2] if pose else None
                out[("V-yaw", "both", cls, k)] = pose[2] if pose else None
                out[("V-res", "both", cls, k)] = fit_residual(pts, pose, model) if pose and len(set(pts) & set(model)) >= 3 else None
            else:
                out[("V", "both", cls, k)] = est.landmark_mean(pts)
    return out


ARMS = (("B-T24", "ceiling"), ("B-T24", "eye"), ("L", "ceiling"), ("L", "eye"), ("P", "ceiling"), ("P", "eye"), ("V", "both"))


def eligible(elig, view, cls, n):
    if view == "both":
        return [k for k in range(n) if elig[("ceiling", cls, k)] or elig[("eye", cls, k)]]
    return [k for k in range(n) if elig[(view, cls, k)]]


def clearance_errors(sc, e, elig, method, view, n, half):
    t = list(sc["t"])
    fxy = [e[(method, view, "forklift", k)] for k in range(n)]
    errs = []
    for k in sorted(set(eligible(elig, view, "person", n)) & set(eligible(elig, view, "forklift", n))):
        pxy = e[(method, view, "person", k)]
        if pxy is None or fxy[k] is None:
            continue
        yaw = e.get((f"{method}-yaw", view, "forklift", k)) if method in ("P", "V") else None
        if yaw is None:
            f = speed_fit(t, fxy, k, half)
            yaw = f.heading if f is not None and f.speed >= 0.3 else None
        if yaw is None:
            continue
        truth = geometry.clearance(tuple(sc["person"][k]), 0.30, tuple(sc["fork"][k][:2]), sc["fork"][k][2], NOMINAL.fork_length_m, NOMINAL.fork_width_m)
        got = geometry.clearance(tuple(pxy), 0.30, tuple(fxy[k]), yaw, NOMINAL.fork_length_m, NOMINAL.fork_width_m)
        errs.append((k, got, truth))
    return errs


def speed_fit(t, xy, k, half):
    idx = range(k - half, k + half + 1)
    if any(i < 0 or i >= len(xy) or xy[i] is None for i in idx):
        return None
    return kinematics.fit_velocity([t[i] for i in idx], [xy[i][0] for i in idx], [xy[i][1] for i in idx])


def e1_metrics(sc, condition, rng, decl=NOMINAL, truth=None, half=2):
    with (truth or Truth()):
        obs, cals, elig = x.observe(sc, condition, rng)
    n = len(sc["t"])
    e = estimate(obs, cals, range(n), decl)
    out = {}
    for method, view in ARMS:
        row = {}
        for cls in ("person", "forklift"):
            el = eligible(elig, view, cls, n)
            ref = sc["person"] if cls == "person" else sc["fork"][:, :2]
            errs = [math.dist(e[(method, view, cls, k)], ref[k]) for k in el if e[(method, view, cls, k)] is not None]
            row[cls] = {"eligible": len(el), "errs": errs}
        cl = clearance_errors(sc, e, elig, method, view, n, half)
        row["clearance"] = {"errs": [g - tr for _, g, tr in cl], "pairs": cl}
        if method in ("P", "V"):
            row["residual"] = [e[(f"{method}-res", view, "forklift", k)] for k in range(n) if e.get((f"{method}-res", view, "forklift", k)) is not None]
        out[f"{method}|{view}"] = row
    return out, e, elig


def pool(rows, key, cls):
    errs = [v for s in rows for v in s[key][cls]["errs"]]
    el = sum(s[key][cls].get("eligible", 0) for s in rows)
    return {"rmse": r(rmse(errs)), "n": len(errs), "coverage": r(len(errs) / el) if el else None}


# ------------------------------------------------------------------------------------------------ S1 dimensions

S1_VARIANTS = {"nominal": (1.0, 1.0), "wheelbase_x0.8": (0.8, 1.0), "wheelbase_x0.9": (0.9, 1.0), "wheelbase_x1.1": (1.1, 1.0),
               "wheelbase_x1.2": (1.2, 1.0), "track_x0.9": (1.0, 0.9), "track_x1.1": (1.0, 1.1),
               "compact_model": (1.25 / 1.6, 0.95 / 1.13), "large_model": (2.0 / 1.6, 1.25 / 1.13)}


def s1(scenes):
    res = {}
    for name, (wb, tr) in S1_VARIANTS.items():
        rng = np.random.default_rng(RNG_SEED)
        truth = Truth(scaled_wheels(NOMINAL, wb, tr))
        rows = [e1_metrics(sc, "s2", rng, NOMINAL, truth)[0] for sc in scenes]
        res[name] = {"true_wheelbase_m": r(1.6 * wb), "true_track_m": r(1.13 * tr)}
        for key in ("P|ceiling", "P|eye", "V|both"):
            res[name][key] = {"forklift_position": pool(rows, key, "forklift"),
                              "clearance_rmse_m": r(rmse([v for s in rows for v in s[key]["clearance"]["errs"]])),
                              "fit_residual_median_m": r(np.median([v for s in rows for v in s[key]["residual"]]) if any(s[key]["residual"] for s in rows) else None),
                              "fit_residual_p95_m": r(np.percentile([v for s in rows for v in s[key]["residual"]], 95) if any(s[key]["residual"] for s in rows) else None)}
    return res


# ------------------------------------------------------------------------------------------------ S2 calibration

S2_CONDITIONS = {"nominal": (2.0, 0.0, 1.0), "tilt_0.25": (2.0, 0.25, 1.0), "tilt_0.5": (2.0, 0.5, 1.0), "tilt_1.0": (2.0, 1.0, 1.0),
                 "height_x1.01": (2.0, 0.0, 1.01), "height_x1.02": (2.0, 0.0, 1.02), "height_x1.05": (2.0, 0.0, 1.05),
                 "tilt_0.5_and_height_x1.02": (2.0, 0.5, 1.02)}


def s2(scenes):
    res = {}
    for name, cond in S2_CONDITIONS.items():
        x.CONDITIONS[f"x2_{name}"] = cond
        rng = np.random.default_rng(RNG_SEED)
        rows = [e1_metrics(sc, f"x2_{name}", rng)[0] for sc in scenes]
        res[name] = {"tilt_deg": cond[1], "height_scale": cond[2]}
        for method, view in ARMS:
            key = f"{method}|{view}"
            res[name][key] = {"forklift": pool(rows, key, "forklift"), "person": pool(rows, key, "person"),
                              "clearance_rmse_m": r(rmse([v for s in rows for v in s[key]["clearance"]["errs"]]))}
    return res


# ------------------------------------------------------------------------------------------------ S3/S4 frame rate and speed reference

DENSE_FPS = 300


def subsample(dense, fps):
    step = DENSE_FPS // fps
    sc = dict(dense)
    for k in ("t", "fork", "fork_speed", "person", "person_speed"):
        sc[k] = dense[k][::step]
    return sc


def segment_t(sc, k, fps):
    v = sc["fork_speed"]
    if v[k] < 0.05:
        return "static"
    w = max(1, round(0.3 * fps))
    lo, hi = max(0, k - w), min(len(v) - 1, k + w)
    return "transition" if abs(v[hi] - v[lo]) > 0.1 else "constant"


def dense_scene(seed):
    saved = (x.FPS, x.N_FRAMES)
    x.FPS, x.N_FRAMES = DENSE_FPS, int(DENSE_FPS * x.DURATION_S)
    try:
        return x.scene("E1", seed)
    finally:
        x.FPS, x.N_FRAMES = saved


def min_clearance_dense(sc):
    vals = [geometry.clearance(tuple(sc["person"][k]), 0.30, tuple(sc["fork"][k][:2]), sc["fork"][k][2], NOMINAL.fork_length_m, NOMINAL.fork_width_m)
            for k in range(len(sc["t"]))]
    i = int(np.argmin(vals))
    return vals[i], float(sc["t"][i])


def s3_s4(seeds):
    dense = {s: dense_scene(s) for s in seeds}
    ref_min = {s: min_clearance_dense(dense[s]) for s in seeds}
    res = {"reference_min_clearance_m": {str(s): [r(v) for v in ref_min[s]] for s in seeds}}
    for fps in (5, 10, 30):
        half = max(1, round(0.25 * fps))
        saved = (x.FPS, x.N_FRAMES)
        x.FPS, x.N_FRAMES = fps, int(fps * x.DURATION_S)
        rng = np.random.default_rng(RNG_SEED)
        try:
            per = {}
            for s in seeds:
                sc = subsample(dense[s], fps)
                rows, e, elig = e1_metrics(sc, "s2", rng, half=half)
                per[s] = (sc, rows, e, elig)
        finally:
            x.FPS, x.N_FRAMES = saved
        out = {"window_frames": 2 * half + 1, "window_s": r((2 * half) / fps, 3)}
        for method, view in (("B-T24", "ceiling"), ("P", "ceiling"), ("P", "eye"), ("V", "both")):
            key = f"{method}|{view}"
            sp = {"vs_fitted_reference": {"static": [], "constant": [], "transition": []},
                  "vs_analytic": {"static": [], "constant": [], "transition": []}}
            ref_bias = {"static": [], "constant": [], "transition": []}
            min_err, sampled_miss = [], []
            for s, (sc, rows, e, elig) in per.items():
                t, n = list(sc["t"]), len(sc["t"])
                fxy = [e[(method, view, "forklift", k)] for k in range(n)]
                rxy = [tuple(p) for p in sc["fork"][:, :2]]
                for k in eligible(elig, view, "forklift", n):
                    fe, fr = speed_fit(t, fxy, k, half), speed_fit(t, rxy, k, half)
                    if fe is None or fr is None:
                        continue
                    seg = segment_t(sc, k, fps)
                    sp["vs_fitted_reference"][seg].append(fe.speed - fr.speed)
                    sp["vs_analytic"][seg].append(fe.speed - sc["fork_speed"][k])
                    ref_bias[seg].append(fr.speed - sc["fork_speed"][k])
                pairs = rows[key]["clearance"]["pairs"]
                if pairs:
                    min_err.append(min(g for _, g, _ in pairs) - ref_min[s][0])
                    sampled_miss.append(min(tr for _, _, tr in pairs) - ref_min[s][0])
            out[key] = {
                "speed_rmse_vs_fitted_reference": {g: {"rmse": r(rmse(v)), "n": len(v)} for g, v in sp["vs_fitted_reference"].items()},
                "speed_rmse_vs_analytic": {g: {"rmse": r(rmse(v)), "n": len(v)} for g, v in sp["vs_analytic"].items()},
                "fitted_reference_minus_analytic": {g: {"rmse": r(rmse(v)), "bias": r(np.mean(v)) if v else None, "n": len(v)} for g, v in ref_bias.items()},
                "min_clearance_error_m": {"rmse": r(rmse(min_err)), "bias": r(np.mean(min_err)) if min_err else None, "scenes": len(min_err)},
                "min_clearance_sampling_miss_m": {"mean": r(np.mean(sampled_miss)) if sampled_miss else None, "max": r(max(sampled_miss)) if sampled_miss else None},
            }
        res[f"{fps}fps"] = out
    return res


# ------------------------------------------------------------------------------------------------ S5/S6 E2

def e2_rows(sc, rng, truth):
    with truth:
        obs, cals, elig = x.observe(sc, "s2", rng)
    n = len(sc["t"])
    e1 = estimate(obs, cals, range(n))
    rows = {}
    for method in ("box", "pose", "two_view"):
        for view in (("both",) if method == "two_view" else ("ceiling", "eye")):
            el = set(eligible(elig, view, "load", n))
            ious, frames = [], []
            for k in range(n):
                lx, ly, lyaw = truth.place(sc["fork"][k])
                truth_rect = est.rectangle(lx, ly, lyaw, NOMINAL.load_length_m, NOMINAL.load_width_m)
                ref_in = est.signed_boundary_distance(sc["person"][k], lx, ly, lyaw, NOMINAL.load_length_m, NOMINAL.load_width_m) <= 0
                pose = None
                fpose = None
                if k in el:
                    fxy, fyaw = e1.get(("P", view if view != "both" else "ceiling", "forklift", k)), e1.get(("P-yaw", view if view != "both" else "ceiling", "forklift", k))
                    fpose = (fxy[0], fxy[1], fyaw) if fxy is not None and fyaw is not None else None
                    if method == "box" and fpose is not None:
                        c = est.load_from_forklift(fpose, NOMINAL)
                        hh = est.load_height_box(cals[view], obs[(view, "load", k)], c[:2])
                        pose = (*c, hh) if hh is not None else None
                    elif method == "pose":
                        init = (*est.load_from_forklift(fpose, NOMINAL), 1.0) if fpose is not None else None
                        pose = est.load_pose_single_view(cals[view], obs[(view, "load", k)], init, NOMINAL)
                    elif method == "two_view":
                        pose = est.load_pose_two_view(cals, {v: obs[(v, "load", k)] for v in ("ceiling", "eye")}, NOMINAL)
                    if pose is not None:
                        ious.append(est.iou(est.rectangle(pose[0], pose[1], pose[2], NOMINAL.load_length_m, NOMINAL.load_width_m), truth_rect))
                person = e1[("V" if view == "both" else "L", view, "person", k)]
                frames.append({"k": k, "ref_in": ref_in, "load_eligible": k in el, "pose": pose, "person": person,
                               "person_true": tuple(sc["person"][k])})
            rows[f"{method}|{view}"] = {"ious": ious, "frames": frames, "eligible": len(el)}
    return rows


def occupancy_bounds(frames, dt, vmax):
    """Observed lower bound and two upper bounds. X1 upper: every unresolved frame counts. Reachability upper: an
    unresolved frame counts only if the load rectangle is unknown, or the worker could have reached it from the nearest
    observed positions before and after at speed <= vmax (an assumed bound, reported at several values)."""
    obs_idx = [i for i, f in enumerate(frames) if f["person"] is not None]
    lower = x1_upper = reach_upper = 0.0
    last_pose = None
    for i, f in enumerate(frames):
        if f["pose"] is not None:
            last_pose = f["pose"]
        resolved = f["pose"] is not None and f["person"] is not None
        if resolved:
            inside = est.signed_boundary_distance(f["person"], *f["pose"][:3], NOMINAL.load_length_m, NOMINAL.load_width_m) <= 0
            lower += dt * inside
            x1_upper += dt * inside
            reach_upper += dt * inside
            continue
        if not f["load_eligible"]:
            continue
        x1_upper += dt
        pose = f["pose"] or last_pose
        if pose is None:
            reach_upper += dt
            continue
        before = [j for j in obs_idx if j < i]
        after = [j for j in obs_idx if j > i]
        if f["person"] is not None:  # person seen, load pose missing this frame: use the last load pose seen
            d = est.signed_boundary_distance(f["person"], *pose[:3], NOMINAL.load_length_m, NOMINAL.load_width_m)
            reach_upper += dt * (d <= 0.15)  # tolerance for the load moving since its last pose
            continue
        reachable = True
        for j in ([before[-1]] if before else []) + ([after[0]] if after else []):
            d = est.signed_boundary_distance(frames[j]["person"], *pose[:3], NOMINAL.load_length_m, NOMINAL.load_width_m)
            reachable &= d <= vmax * abs(i - j) * dt
        reach_upper += dt * reachable
    ref = sum(dt * f["ref_in"] for f in frames)
    return ref, lower, x1_upper, reach_upper


def s5_s6(scenes):
    res = {"S5_footprint": {}, "S6_occupancy": {}}
    variants = {"declared_placement": (0.0, 0.0), "forward_+0.15m": (0.15, 0.0), "lateral_+0.10m": (0.0, 0.10)}
    nominal_rows = None
    for name, shift in variants.items():
        rng = np.random.default_rng(RNG_SEED)
        rows = [e2_rows(sc, rng, Truth(NOMINAL, shift)) for sc in scenes]
        if name == "declared_placement":
            nominal_rows = rows
        res["S5_footprint"][name] = {k: {"mean_iou": r(np.mean([v for s in rows for v in s[k]["ious"]])), "n": sum(len(s[k]["ious"]) for s in rows)}
                                     for k in rows[0]}
    dt = 1.0 / x.FPS
    for key in nominal_rows[0]:
        causes = {"ref_occupied_frames": 0, "load_not_eligible": 0, "load_pose_missing": 0, "person_missing": 0, "resolved": 0}
        for s in nominal_rows:
            for f in s[key]["frames"]:
                if not f["ref_in"]:
                    continue
                causes["ref_occupied_frames"] += 1
                if not f["load_eligible"]:
                    causes["load_not_eligible"] += 1
                elif f["pose"] is None:
                    causes["load_pose_missing"] += 1
                elif f["person"] is None:
                    causes["person_missing"] += 1
                else:
                    causes["resolved"] += 1
        bounds = {}
        for vmax in (1.5, 2.0, 3.0):
            tot = np.sum([occupancy_bounds(s[key]["frames"], dt, vmax) for s in nominal_rows], axis=0)
            bounds[f"vmax_{vmax}"] = {"reference_s": r(tot[0], 2), "observed_lower_s": r(tot[1], 2), "x1_upper_s": r(tot[2], 2), "reachability_upper_s": r(tot[3], 2)}
        res["S6_occupancy"][key] = {"causes_on_reference_occupied_frames": causes, "bounds": bounds}
    return res


# ------------------------------------------------------------------------------------------------ main

def code_commit():
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "research/m1c/x1_screen.py", "research/m1c/x2_sensitivity.py"],
                           capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return sha + ("+uncommitted" if dirty else "")


def main():
    e1_scenes = [x.scene("E1", s) for s in E1_SEEDS]
    e2_scenes = [x.scene("E2", s) for s in E2_SEEDS]
    res = {"experiment": "M1c.1 X2 sensitivity screen", "status": "exploratory synthetic, reference-input level; nothing validated",
           "generator": x.GENERATOR, "population": {"E1": list(E1_SEEDS), "E2": list(E2_SEEDS)}, "code_commit": code_commit()}
    res["S1_dimensions"] = s1(e1_scenes)
    print("S1 done", flush=True)
    res["S2_calibration"] = s2(e1_scenes)
    print("S2 done", flush=True)
    res["S3_S4_frame_rate_and_speed_reference"] = s3_s4(list(E1_SEEDS))
    print("S3/S4 done", flush=True)
    res.update(s5_s6(e2_scenes))
    body = json.dumps(res, indent=1, sort_keys=True, default=float)
    res["digest_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True, default=float))
    print(OUT_JSON, res["digest_sha256"][:16])


if __name__ == "__main__":
    main()
