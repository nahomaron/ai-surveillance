"""M1c.1 X1: paired geometry screen for E1 and E2 on parametric synthetic scenes, ceiling and eye-level views.
Exploratory synthetic evidence only (D-67 D5). Nothing here is validated. No acceptance criterion is applied, and the
quantities in the E2 tables are the plan's proposed evaluation quantities, pending CR-044.

  PYTHONPATH=src .venv/bin/python research/m1c/x1_screen.py   -> research/m1c/x1_results.json, research/m1c/x1_report.md

Design (plan section 3, priorities 1-3, reference-input level):
  * Data: allocation-v1 development seeds (E1 1001-1012, E2 2001-2012), layout families A/B. Families C and the reserved
    seeds are refused by the generator. One scene = one independent group, seen by one ceiling and one eye-level camera.
  * Reference: analytic world state from the generator (positions, yaw, speed, load underside height and footprint). It
    is computed by a path separate from the estimators, which receive `Observation` records only.
  * Pixels: simulator-projected boxes (bounding box of the externally unoccluded surface samples, clipped to the
    image) and landmarks (visibility by ray tests against every solid). The noise conditions are sigma 0 px (geometric
    ceiling), sigma 2 px, and sigma 2 px with a perturbed calibration (tilt +0.5 deg, height x1.02), one at a time.
  * Methods: B-raw (v1 box bottom-centre), B-T24 (frozen v2 geometry), L (mean of visible floor landmarks), P (rigid
    wheel-layout pose, forklift; person as L), V (two-view: triangulated landmarks, then P/L). E2: box height on the
    vertical through the expected load centre, single-view load pose from corners, two-view triangulated corners.
  * Eligibility is computed from the reference timeline before any method runs: object centre in front of the camera
    and >= 10 % of its surface samples inside the image, ignoring occlusion. Coverage = estimates / eligible frames.
  * Speed: the S4 least-squares estimator (`kinematics.fit_velocity`) on a centred 0.5 s window, applied identically
    to reference and estimated positions. Windows with a missing frame are unavailable (no gap bridging).
  * Uncertainty: per-group values; pooled RMSE with a seeded cluster bootstrap over the 12 groups (descriptive).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np

from rq1.measure import camera
from rq1.measure import estimators as est
from rq1.substrate import geometry, kinematics

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "research/m1c/x1_results.json"
OUT_MD = ROOT / "research/m1c/x1_report.md"
GENERATOR = "rq1-m1c-parametric-v1"
FPS, DURATION_S = 10, 10.0
N_FRAMES = int(FPS * DURATION_S)
W, H = 1920, 1080
DECL = est.Declared()
PERSON_R, PERSON_H = 0.25, 1.75
FORK_BODY_Z = (0.30, 2.10)
LOAD_TOP = 1.0  # load solid height above its underside
BOOT_N, BOOT_SEED = 2000, 20261128
CONDITIONS = {"s0": (0.0, 0.0, 1.0), "s2": (2.0, 0.0, 1.0), "s2_cal": (2.0, 0.5, 1.02)}


def allowed_seed(objective: str, seed: int, family: str) -> None:
    sys.path.insert(0, str(ROOT / "research/m1c"))
    import allocation
    plan = allocation.GENERATED["development_generated"][objective]
    if family not in plan["layout_families"] or seed not in plan["seeds"] + plan["expansion_seeds"]:
        raise SystemExit(f"refused: {objective} seed {seed} family {family} is not an allocation-v1 development lineage")


# ------------------------------------------------------------------------------------------------ generator (truth)

E1_TYPES = ("straight_approach", "crossing", "turn", "braking", "stationary_forklift", "benign_pass")
E2_TYPES = ("raise", "lower", "stationary_elevated", "translating_elevated", "yaw_in_place", "worker_under")


def layout(family: str, rng) -> list[tuple[np.ndarray, np.ndarray]]:
    """Static solids (axis-aligned racks), as (lo, hi) corners. A: one rack. B: two racks forming an aisle."""
    if family == "A":
        x0 = rng.uniform(-6, -4)
        return [(np.array([x0, 2.5, 0.0]), np.array([x0 + 4.0, 3.5, 3.0]))]
    return [(np.array([-8.0, 3.0, 0.0]), np.array([-2.0, 4.0, 3.0])), (np.array([2.0, -4.5, 0.0]), np.array([8.0, -3.5, 3.0]))]


def speed_profile(kind: str, t: np.ndarray, v0: float):
    if kind == "braking":
        tb, dec = 4.0, 1.5
        v = np.where(t < tb, v0, np.maximum(v0 - dec * (t - tb), 0.0))
    elif kind == "stationary_forklift":
        v = np.zeros_like(t)
    else:
        v = np.full_like(t, v0)
    return v


def integrate(start, yaw0, v, yaw_rate, dt):
    xs, ys, yaws = [start[0]], [start[1]], [yaw0]
    for k in range(1, len(v)):
        yaw = yaws[-1] + yaw_rate[k - 1] * dt
        xs.append(xs[-1] + v[k - 1] * math.cos(yaws[-1]) * dt)
        ys.append(ys[-1] + v[k - 1] * math.sin(yaws[-1]) * dt)
        yaws.append(yaw)
    return np.array(xs), np.array(ys), np.array(yaws)


def scene(objective: str, seed: int) -> dict:
    """Truth of one scene: per-frame world state of worker, forklift and (E2) load, cameras and solids."""
    family = "A" if ((seed % 100 - 1) // 6) % 2 == 0 else "B"  # each motion type once per family
    allowed_seed(objective, seed, family)
    rng = np.random.default_rng(seed)
    t = np.arange(N_FRAMES) / FPS
    dt = 1.0 / FPS
    types = E1_TYPES if objective == "E1" else E2_TYPES
    kind = types[(seed % 100 - 1) % len(types)]
    # forklift
    if objective == "E1":
        v0 = rng.uniform(1.5, 2.5)
        v = speed_profile(kind, t, v0)
        yr = np.where((t > 3) & (t < 6), rng.choice([-1, 1]) * 0.35, 0.0) if kind == "turn" else np.zeros_like(t)
        yaw0 = rng.uniform(-0.3, 0.3)
        start = (-v0 * DURATION_S / 2 * math.cos(yaw0), -v0 * DURATION_S / 2 * math.sin(yaw0)) if v0 * (kind != "stationary_forklift") else (0.0, 0.0)
        fx, fy, fyaw = integrate(start, yaw0, v, yr, dt)
    else:
        v0 = 1.0 if kind == "translating_elevated" else 0.0
        v = np.full_like(t, v0)
        yr = np.full_like(t, 0.3) if kind == "yaw_in_place" else np.zeros_like(t)
        yaw0 = rng.uniform(-math.pi, math.pi)
        start = (-v0 * 5 * math.cos(yaw0), -v0 * 5 * math.sin(yaw0))
        fx, fy, fyaw = integrate(start, yaw0, v, yr, dt)
    # worker: a straight walk at 1.2 m/s chosen relative to the forklift path
    wv = 1.2
    if objective == "E1":
        if kind in ("crossing", "turn", "braking"):
            mid = len(t) // 2
            px0 = np.array([fx[mid], fy[mid]]) + rng.uniform(1.5, 3.0) * np.array([-math.sin(fyaw[mid]), math.cos(fyaw[mid])])
            wyaw = fyaw[mid] - math.pi / 2 + rng.uniform(-0.3, 0.3)
            p_start = px0 - wv * DURATION_S / 2 * np.array([math.cos(wyaw), math.sin(wyaw)])
        elif kind == "straight_approach":
            wyaw = yaw0 + math.pi + rng.uniform(-0.2, 0.2)
            p_start = np.array([fx[-1], fy[-1]]) + np.array([math.cos(yaw0), math.sin(yaw0)]) * 6 + rng.uniform(-1, 1, 2)
        else:  # stationary forklift, benign pass: parallel offset
            wyaw = yaw0 + rng.choice([0, math.pi])
            p_start = np.array([-6 * math.cos(wyaw), -6 * math.sin(wyaw)]) + rng.uniform(2.0, 3.5) * np.array([-math.sin(wyaw), math.cos(wyaw)])
    else:
        lx, ly, _ = est.load_from_forklift((fx[50], fy[50], fyaw[50]), DECL)
        through = kind in ("worker_under", "stationary_elevated", "raise")
        off = 0.0 if through else 1.6
        wyaw = fyaw[50] + math.pi / 2
        centre = np.array([lx, ly]) + off * np.array([math.cos(fyaw[50]), math.sin(fyaw[50])])
        p_start = centre - wv * DURATION_S / 2 * np.array([math.cos(wyaw), math.sin(wyaw)])
    px = p_start[0] + wv * t * math.cos(wyaw)
    py = p_start[1] + wv * t * math.sin(wyaw)
    # load underside height
    if objective == "E2":
        h = {"raise": np.clip(0.1 + 2.4 * (t - 2) / 4, 0.1, 2.5), "lower": np.clip(2.5 - 2.3 * (t - 2) / 4, 0.2, 2.5),
             "stationary_elevated": np.full_like(t, 1.8), "translating_elevated": np.full_like(t, 1.5),
             "yaw_in_place": np.full_like(t, 2.0), "worker_under": np.full_like(t, 2.2)}[kind]
    else:
        h = None
    # cameras: ceiling above the scene, eye level at the side
    centre_xy = np.array([np.mean(fx), np.mean(fy)]) * 0.5 + np.array([np.mean(px), np.mean(py)]) * 0.5
    cz = rng.uniform(6.0, 9.0)
    coff = rng.uniform(-3, 3, 2)
    ceiling = camera.look_at([centre_xy[0] + coff[0], centre_xy[1] + coff[1], cz], [centre_xy[0], centre_xy[1], 0.0], 800.0, W, H, "ceiling")
    ang = rng.uniform(0, 2 * math.pi)
    dist = rng.uniform(10.0, 14.0)
    ez = rng.uniform(1.6, 2.4)
    eye = camera.look_at([centre_xy[0] + dist * math.cos(ang), centre_xy[1] + dist * math.sin(ang), ez], [centre_xy[0], centre_xy[1], 1.0],
                         1100.0, W, H, "eye")
    return {"objective": objective, "seed": seed, "family": family, "kind": kind, "generator": GENERATOR, "t": t,
            "fork": np.column_stack([fx, fy, fyaw]), "fork_speed": v, "person": np.column_stack([px, py]), "person_yaw": wyaw,
            "person_speed": np.full_like(t, wv), "load_h": h, "cams": {"ceiling": ceiling, "eye": eye}, "solids": layout(family, rng),
            "camera_params": {"ceiling_height_m": cz, "eye_height_m": ez, "eye_distance_m": dist}}


# ------------------------------------------------------------------------------------------------ geometry of solids

def fork_obb(state):
    x, y, yaw = state
    return (np.array([x, y]), yaw, np.array([-DECL.fork_length_m / 2, -DECL.fork_width_m / 2, FORK_BODY_Z[0]]),
            np.array([DECL.fork_length_m / 2, DECL.fork_width_m / 2, FORK_BODY_Z[1]]))


def load_obb(state, h):
    lx, ly, yaw = est.load_from_forklift(tuple(state), DECL)
    return (np.array([lx, ly]), yaw, np.array([-DECL.load_length_m / 2, -DECL.load_width_m / 2, h]),
            np.array([DECL.load_length_m / 2, DECL.load_width_m / 2, h + LOAD_TOP]))


def person_obb(p, yaw):
    return (np.asarray(p), yaw, np.array([-PERSON_R, -PERSON_R, 0.0]), np.array([PERSON_R, PERSON_R, PERSON_H]))


def person_torso(p, yaw):
    return (np.asarray(p), yaw, np.array([-0.2, -0.2, 0.8]), np.array([0.2, 0.2, PERSON_H]))


def to_local(obb, pts):
    c, yaw, _, _ = obb
    d = pts.copy()
    d[:, :2] -= c
    cs, sn = math.cos(-yaw), math.sin(-yaw)
    return np.column_stack([cs * d[:, 0] - sn * d[:, 1], sn * d[:, 0] + cs * d[:, 1], d[:, 2]])


def occluded(cam_c, pts, obbs, aabbs, shrink=0.02):
    """Whether each point is hidden behind any solid. Oriented boxes are tested in their own frame, shrunk slightly so
    that a point on a face is not hidden by its own face."""
    hid = np.zeros(len(pts), bool)
    for obb in obbs:
        lo, hi = obb[2] + shrink, obb[3] - shrink
        o = to_local(obb, cam_c[None, :])[0]
        hid |= camera.ray_box_hit(o, to_local(obb, pts), lo, hi)
    for lo, hi in aabbs:
        hid |= camera.ray_box_hit(cam_c, pts, lo, hi)
    return hid


def surface(obb, n=6):
    """Sample points on the faces of an oriented box (world frame)."""
    c, yaw, lo, hi = obb
    g = np.linspace(0, 1, n)
    pts = []
    for axis in range(3):
        for side in (lo[axis], hi[axis]):
            a, b = [i for i in range(3) if i != axis]
            for u in g:
                for v in g:
                    p = np.empty(3)
                    p[axis], p[a], p[b] = side, lo[a] + u * (hi[a] - lo[a]), lo[b] + v * (hi[b] - lo[b])
                    pts.append(p)
    local = np.array(pts)
    cs, sn = math.cos(yaw), math.sin(yaw)
    return np.column_stack([c[0] + cs * local[:, 0] - sn * local[:, 1], c[1] + sn * local[:, 0] + cs * local[:, 1], local[:, 2]])


def landmarks_world(sc, k) -> dict:
    """Named landmark world points at frame k: feet, wheel contacts and load underside corners."""
    out = {}
    p, yaw = sc["person"][k], sc["person_yaw"]
    left = np.array([-math.sin(yaw), math.cos(yaw)]) * 0.1
    out["person"] = {"foot_l": np.array([*(p + left), 0.0]), "foot_r": np.array([*(p - left), 0.0])}
    x, y, fyaw = sc["fork"][k]
    cs, sn = math.cos(fyaw), math.sin(fyaw)
    out["forklift"] = {n: np.array([x + cs * a - sn * b, y + sn * a + cs * b, 0.0]) for n, a, b in DECL.wheels}
    if sc["load_h"] is not None:
        lx, ly, lyaw = est.load_from_forklift((x, y, fyaw), DECL)
        cs, sn = math.cos(lyaw), math.sin(lyaw)
        out["load"] = {n: np.array([lx + cs * a - sn * b, ly + sn * a + cs * b, sc["load_h"][k]])
                       for n, (a, b) in est.load_corner_model(DECL).items()}
    return out


# ------------------------------------------------------------------------------------------------ observation (pixels only)

def observe(sc, condition: str, rng) -> tuple[dict, dict, dict]:
    """Observations per (view, class, frame), the calibrations the estimators hold, and the reference eligibility."""
    sigma, tilt, hscale = CONDITIONS[condition]
    obs, eligible = {}, {}
    held = {v: camera.perturbed(c, tilt, hscale) if (tilt or hscale != 1.0) else c for v, c in sc["cams"].items()}
    classes = ("person", "forklift") + (("load",) if sc["load_h"] is not None else ())
    for view, cal in sc["cams"].items():
        cam_c = camera.centre(cal)
        for k in range(N_FRAMES):
            solids = {"person": person_obb(sc["person"][k], sc["person_yaw"]), "forklift": fork_obb(sc["fork"][k])}
            if sc["load_h"] is not None:
                solids["load"] = load_obb(sc["fork"][k], sc["load_h"][k])
            lms = landmarks_world(sc, k)
            for cls in classes:
                hull = solids[cls]
                if cls == "forklift":  # visual hull reaches the floor through the wheels; the chassis gap stays for occlusion
                    hull = (hull[0], hull[1], np.array([hull[2][0], hull[2][1], 0.0]), hull[3])
                pts = surface(hull)
                uv, depth = camera.project(cal, pts)
                inside = camera.in_image(cal, uv, depth)
                eligible[(view, cls, k)] = bool(inside.mean() >= 0.10)  # reference eligibility, occlusion ignored
                others = [o for n, o in solids.items() if n != cls]
                vis = inside & ~occluded(cam_c, pts, others, sc["solids"])
                box = None
                if vis.mean() >= 0.10:
                    u, v = uv[vis][:, 0], uv[vis][:, 1]
                    box = tuple(float(a) for a in (u.min(), v.min(), u.max(), v.max()) + rng.normal(0, sigma, 4)) if sigma else \
                        (float(u.min()), float(v.min()), float(u.max()), float(v.max()))
                names = list(lms[cls])
                lw = np.array([lms[cls][n] for n in names])
                luv, ldepth = camera.project(cal, lw)
                own = {"person": [person_torso(sc["person"][k], sc["person_yaw"])], "forklift": [solids["forklift"]],
                       "load": [solids["load"]] if "load" in solids else []}[cls]
                lvis = camera.in_image(cal, luv, ldepth) & ~occluded(cam_c, lw, others + own, sc["solids"])
                marks = {n: tuple(float(a) for a in (luv[i] + (rng.normal(0, sigma, 2) if sigma else 0)))
                         for i, n in enumerate(names) if lvis[i]}
                obs[(view, cls, k)] = est.Observation(view, k, float(sc["t"][k]), cls, box, marks)
    return obs, held, eligible


# ------------------------------------------------------------------------------------------------ estimation

def estimate_e1(obs, cals, frames) -> dict:
    """Floor positions (and forklift yaw where the method gives one) per method, view, class and frame."""
    out = {}
    for k in frames:
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                o = obs[(view, cls, k)]
                out[("B-raw", view, cls, k)] = est.box_raw(cals[view], o)
                out[("B-T24", view, cls, k)] = est.box_t24(cals[view], o, DECL)
                pts = est.floor_points(cals[view], o)
                out[("L", view, cls, k)] = est.landmark_mean(pts)
                if cls == "forklift":
                    pose = est.rigid_floor_pose(pts, est.wheel_model(DECL))
                    out[("P", view, cls, k)] = pose[:2] if pose else None
                    out[("P-yaw", view, cls, k)] = pose[2] if pose else None
                else:
                    out[("P", view, cls, k)] = out[("L", view, cls, k)]
        for cls in ("person", "forklift"):
            pts = est.fused_floor_points(cals, {v: obs[(v, cls, k)] for v in ("ceiling", "eye")})
            if cls == "forklift":
                pose = est.rigid_floor_pose(pts, est.wheel_model(DECL))
                out[("V", "both", cls, k)] = pose[:2] if pose else None
                out[("V-yaw", "both", cls, k)] = pose[2] if pose else None
            else:
                out[("V", "both", cls, k)] = est.landmark_mean(pts)
    return out


def eligible_frames(elig, view, cls) -> list[int]:
    """Reference eligibility: in the view, or (two-view methods) in either view."""
    if view == "both":
        return [k for k in range(N_FRAMES) if elig[("ceiling", cls, k)] or elig[("eye", cls, k)]]
    return [k for k in range(N_FRAMES) if elig[(view, cls, k)]]


def window_speed(t, xy, k, half=2):
    idx = range(k - half, k + half + 1)
    if any(i < 0 or i >= len(xy) or xy[i] is None for i in idx):
        return None
    fit = kinematics.fit_velocity([t[i] for i in idx], [xy[i][0] for i in idx], [xy[i][1] for i in idx])
    return fit


def e1_scene_metrics(sc, condition, rng) -> dict:
    obs, cals, elig = observe(sc, condition, rng)
    frames = range(N_FRAMES)
    e = estimate_e1(obs, cals, frames)
    t = list(sc["t"])
    ref = {"person": [tuple(p) for p in sc["person"]], "forklift": [tuple(f[:2]) for f in sc["fork"]]}
    ref_fit = {c: [window_speed(t, ref[c], k) for k in frames] for c in ref}
    rows = {}
    for method in ("B-raw", "B-T24", "L", "P", "V"):
        for view in (("both",) if method == "V" else ("ceiling", "eye")):
            for cls in ("person", "forklift"):
                el = eligible_frames(elig, view, cls)
                xy = [e[(method, view, cls, k)] for k in frames]
                errs = [math.dist(xy[k], ref[cls][k]) for k in el if xy[k] is not None]
                sp = []
                for k in el:
                    f = window_speed(t, xy, k)
                    if f is not None and ref_fit[cls][k] is not None:
                        sp.append((f.speed - ref_fit[cls][k].speed, segment(sc, cls, k)))
                rows[f"{method}|{view}|{cls}"] = {"eligible": len(el), "estimated": len(errs), "pos_sq": sum(x * x for x in errs),
                                                  "pos_errs": errs, "speed_errs": sp}
            # clearance: person from the same method/view, forklift pose from the same method/view
        for view in (("both",) if method == "V" else ("ceiling", "eye")):
            cl = []
            both_cls = set(eligible_frames(elig, view, "person")) & set(eligible_frames(elig, view, "forklift"))
            el = sorted(both_cls)
            fxy = [e[(method, view, "forklift", k)] for k in frames]
            for k in el:
                pxy = e[(method, view, "person", k)]
                if pxy is None or fxy[k] is None:
                    continue
                yaw = e.get((f"{method}-yaw" if method in ("P", "V") else "", view, "forklift", k))
                if yaw is None:
                    f = window_speed(t, fxy, k)
                    yaw = f.heading if f is not None and f.speed >= 0.3 else None
                if yaw is None:
                    continue
                truth = geometry.clearance(tuple(sc["person"][k]), 0.30, tuple(sc["fork"][k][:2]), sc["fork"][k][2], DECL.fork_length_m, DECL.fork_width_m)
                got = geometry.clearance(tuple(pxy), 0.30, tuple(fxy[k]), yaw, DECL.fork_length_m, DECL.fork_width_m)
                cl.append(got - truth)
            rows[f"{method}|{view}|clearance"] = {"eligible": len(el), "estimated": len(cl), "clear_errs": cl}
    return rows


def segment(sc, cls, k) -> str:
    if cls == "person":
        return "constant"
    v = sc["fork_speed"]
    if v[k] < 0.05:
        return "static"
    lo, hi = max(0, k - 3), min(len(v) - 1, k + 3)
    return "transition" if abs(v[hi] - v[lo]) > 0.1 else "constant"


def e2_scene_metrics(sc, condition, rng) -> dict:
    obs, cals, elig = observe(sc, condition, rng)
    frames = range(N_FRAMES)
    e1 = estimate_e1(obs, cals, frames)
    rows = {}
    dt = 1.0 / FPS
    for method in ("box", "pose", "two_view"):
        for view in (("both",) if method == "two_view" else ("ceiling", "eye")):
            el = set(eligible_frames(elig, view, "load"))
            herr, ious, berr = [], [], []
            occ = {"ref_s": 0.0, "observed_in_s": 0.0, "unresolved_s": 0.0}
            for k in frames:
                x, y, fyaw = sc["fork"][k]
                lx, ly, lyaw = est.load_from_forklift((x, y, fyaw), DECL)
                truth_rect = est.rectangle(lx, ly, lyaw, DECL.load_length_m, DECL.load_width_m)
                ref_in = est.signed_boundary_distance(sc["person"][k], lx, ly, lyaw, DECL.load_length_m, DECL.load_width_m) <= 0
                occ["ref_s"] += dt * ref_in
                if k not in el:
                    continue
                pose = None
                if method == "box":
                    fpose = e1_pose(e1, view, k)
                    if fpose is not None:
                        c = est.load_from_forklift(fpose, DECL)
                        hh = est.load_height_box(cals[view], obs[(view, "load", k)], c[:2])
                        pose = (*c, hh) if hh is not None else None
                elif method == "pose":
                    fpose = e1_pose(e1, view, k)
                    init = (*est.load_from_forklift(fpose, DECL), 1.0) if fpose is not None else None
                    pose = est.load_pose_single_view(cals[view], obs[(view, "load", k)], init, DECL)
                else:
                    pose = est.load_pose_two_view(cals, {v: obs[(v, "load", k)] for v in ("ceiling", "eye")}, DECL)
                person = e1[("V" if view == "both" else "L", view, "person", k)]
                if pose is None:
                    occ["unresolved_s"] += dt
                    continue
                ex, ey, eyaw, eh = pose
                herr.append(eh - sc["load_h"][k])
                ious.append(est.iou(est.rectangle(ex, ey, eyaw, DECL.load_length_m, DECL.load_width_m), truth_rect))
                if person is None:
                    occ["unresolved_s"] += dt
                    continue
                d_est = est.signed_boundary_distance(person, ex, ey, eyaw, DECL.load_length_m, DECL.load_width_m)
                d_ref = est.signed_boundary_distance(sc["person"][k], lx, ly, lyaw, DECL.load_length_m, DECL.load_width_m)
                berr.append(d_est - d_ref)
                occ["observed_in_s"] += dt * (d_est <= 0)
            rows[f"{method}|{view}"] = {"eligible": len(el), "estimated": len(herr), "height_errs": herr, "ious": ious,
                                        "boundary_errs": berr, "occupancy": occ}
    return rows


def e1_pose(e1, view, k):
    """Forklift (x, y, yaw) for E2 load placement: the rigid pose of the same view, else unavailable."""
    xy = e1.get(("P", view, "forklift", k))
    yaw = e1.get(("P-yaw", view, "forklift", k))
    return (xy[0], xy[1], yaw) if xy is not None and yaw is not None else None


# ------------------------------------------------------------------------------------------------ aggregation

def rmse(values):
    return math.sqrt(sum(v * v for v in values) / len(values)) if values else None


def pooled_ci(per_group: list[list[float]], stat=rmse):
    groups = [g for g in per_group if g]
    if len(groups) < 2:
        return None
    rng = np.random.default_rng(BOOT_SEED)
    vals = []
    for _ in range(BOOT_N):
        pick = rng.integers(0, len(groups), len(groups))
        vals.append(stat([v for i in pick for v in groups[i]]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def summarise(per_scene: list[dict], key: str, field: str, stat=rmse) -> dict:
    groups = [s[key][field] if field != "speed_errs" else [e for e, _ in s[key][field]] for s in per_scene]
    flat = [v for g in groups for v in g]
    elig = sum(s[key]["eligible"] for s in per_scene)
    n_est = len(flat)  # frames (or windows, pair-frames) that carry this quantity
    if not flat:
        return {"eligible": elig, "estimated": n_est, "n": 0, "value": None, "ci95": None,
                "missing_reason": "no estimate on any eligible frame" if elig else "no eligible frame"}
    return {"eligible": elig, "estimated": n_est, "coverage": n_est / elig if elig else None, "n": len(flat), "groups": sum(1 for g in groups if g),
            "value": stat(flat), "ci95": pooled_ci(groups, stat), "median_abs": float(np.median(np.abs(flat))), "p95_abs": float(np.percentile(np.abs(flat), 95)),
            "bias": float(np.mean(flat)), "per_group": [stat(g) if g else None for g in groups]}


def run(condition: str) -> dict:
    rng = np.random.default_rng(BOOT_SEED + sum(map(ord, condition)))
    e1_scenes = [scene("E1", s) for s in range(1001, 1013)]
    e2_scenes = [scene("E2", s) for s in range(2001, 2013)]
    e1 = [e1_scene_metrics(s, condition, rng) for s in e1_scenes]
    e2 = [e2_scene_metrics(s, condition, rng) for s in e2_scenes]
    res = {"E1": {}, "E2": {}}
    for key in e1[0]:
        if key.endswith("clearance"):
            res["E1"][key] = {"clearance_m": summarise(e1, key, "clear_errs")}
        else:
            speed_by = {}
            for seg in ("static", "constant", "transition"):
                groups = [[x for x, sg in s[key]["speed_errs"] if sg == seg] for s in e1]
                flat = [v for g in groups for v in g]
                speed_by[seg] = {"n": len(flat), "rmse_mps": rmse(flat), "ci95": pooled_ci(groups) if flat else None}
            res["E1"][key] = {"position_m": summarise(e1, key, "pos_errs"), "speed_mps": summarise(e1, key, "speed_errs"),
                              "speed_by_segment": speed_by}
    for key in e2[0]:
        occ = [s[key]["occupancy"] for s in e2]
        res["E2"][key] = {"height_m": summarise(e2, key, "height_errs"),
                          "footprint_iou": summarise(e2, key, "ious", stat=lambda v: float(np.mean(v)) if v else None),
                          "worker_boundary_m": summarise(e2, key, "boundary_errs"),
                          "occupancy_s": {"reference": round(sum(o["ref_s"] for o in occ), 2),
                                          "lower_bound_observed": round(sum(o["observed_in_s"] for o in occ), 2),
                                          "upper_bound_with_unresolved": round(sum(o["observed_in_s"] + o["unresolved_s"] for o in occ), 2),
                                          "per_group_abs_error_observed": [round(abs(o["observed_in_s"] - o["ref_s"]), 2) for o in occ]}}
    res["scenes"] = {"E1": [scene_meta(s) for s in e1_scenes], "E2": [scene_meta(s) for s in e2_scenes]}
    return res


def scene_meta(s):
    return {"seed": s["seed"], "family": s["family"], "kind": s["kind"], **{k: round(v, 3) for k, v in s["camera_params"].items()}}


# ------------------------------------------------------------------------------------------------ report

REQUIRED_E1 = ("position_m", "speed_mps", "speed_by_segment")


def checklist(res: dict) -> list[str]:
    """Every scored cell carries its denominator (eligible), estimates and either a value or a missing reason."""
    problems = []
    for cond, r in res["conditions"].items():
        for key, cell in r["E1"].items():
            for q, v in cell.items():
                if q == "speed_by_segment":
                    continue
                if "eligible" not in v or "estimated" not in v or (v.get("value") is None and "missing_reason" not in v):
                    problems.append(f"{cond} E1 {key} {q}")
        for key, cell in r["E2"].items():
            for q in ("height_m", "footprint_iou", "worker_boundary_m"):
                v = cell[q]
                if "eligible" not in v or (v.get("value") is None and "missing_reason" not in v):
                    problems.append(f"{cond} E2 {key} {q}")
    return problems


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}"


def ci(c, d=3):
    return "—" if not c else f"[{c[0]:.{d}f}, {c[1]:.{d}f}]"


def report(res: dict) -> str:
    L = ["# M1c.1 X1 — paired geometry screen on parametric synthetic scenes (exploratory)", "",
         f"Generator `{GENERATOR}`, results digest `{res['digest'][:16]}`, code commit `{res['code_commit']}`. "
         "Synthetic parametric scenes only (allocation-v1 development seeds). Exploratory evidence: nothing is validated, no "
         "criterion is applied, and the E2 quantities are the plan's proposed evaluation quantities pending CR-044. "
         "Pixels are simulator-projected: these are reference-input bounds and say nothing about detector or annotator error.", "",
         "Coverage = estimated / eligible frames. Eligibility is computed from the reference before any method runs. Intervals: "
         "cluster bootstrap over the 12 scene groups (descriptive, 2000 resamples).", ""]
    for cond, label in (("s0", "sigma 0 px, nominal calibration (geometric ceiling)"), ("s2", "sigma 2 px, nominal calibration"),
                        ("s2_cal", "sigma 2 px, calibration tilt +0.5 deg, height x1.02")):
        r = res["conditions"][cond]
        L += [f"## E1 — {label}", "", "| Method | View | Class | Eligible | Coverage | Position RMSE m | 95% CI | Speed RMSE m/s | 95% CI | Speed n |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for key, cell in r["E1"].items():
            if key.endswith("clearance"):
                continue
            m, v, c = key.split("|")
            p, s = cell["position_m"], cell["speed_mps"]
            L.append(f"| {m} | {v} | {c} | {p['eligible']} | {f(p.get('coverage'))} | {f(p['value'])} | {ci(p['ci95'])} | {f(s['value'])} | {ci(s['ci95'])} | {s['n']} |")
        L += ["", "| Method | View | Pair-frames eligible | Clearance coverage | Clearance RMSE m | 95% CI | Bias m |", "|---|---|---|---|---|---|---|"]
        for key, cell in r["E1"].items():
            if key.endswith("clearance"):
                m, v, _ = key.split("|")
                c = cell["clearance_m"]
                L.append(f"| {m} | {v} | {c['eligible']} | {f(c.get('coverage'))} | {f(c['value'])} | {ci(c['ci95'])} | {f(c.get('bias'))} |")
        L += ["", f"## E2 — {label}", "", "| Method | View | Eligible | Coverage | Height RMSE m | 95% CI | Footprint IoU (mean) | Worker–boundary RMSE m | Occupancy ref / observed / upper s |",
              "|---|---|---|---|---|---|---|---|---|"]
        for key, cell in r["E2"].items():
            m, v = key.split("|")
            hgt, io, b, o = cell["height_m"], cell["footprint_iou"], cell["worker_boundary_m"], cell["occupancy_s"]
            L.append(f"| {m} | {v} | {hgt['eligible']} | {f(hgt.get('coverage'))} | {f(hgt['value'])} | {ci(hgt['ci95'])} | {f(io['value'])} | {f(b['value'])} | "
                     f"{o['reference']} / {o['lower_bound_observed']} / {o['upper_bound_with_unresolved']} |")
        L.append("")
    L += ["## Speed by motion segment (sigma 2 px, nominal calibration)", "", "| Method | View | Class | Static RMSE (n) | Constant RMSE (n) | Transition RMSE (n) |", "|---|---|---|---|---|---|"]
    for key, cell in res["conditions"]["s2"]["E1"].items():
        if key.endswith("clearance"):
            continue
        m, v, c = key.split("|")
        sb = cell["speed_by_segment"]
        L.append(f"| {m} | {v} | {c} | " + " | ".join(f"{f(sb[s]['rmse_mps'])} ({sb[s]['n']})" for s in ("static", "constant", "transition")) + " |")
    L += ["", "## Scenes", "", "| Objective | Seed | Family | Kind | Ceiling height m | Eye height m | Eye distance m |", "|---|---|---|---|---|---|---|"]
    for obj in ("E1", "E2"):
        for s in res["conditions"]["s0"]["scenes"][obj]:
            L.append(f"| {obj} | {s['seed']} | {s['family']} | {s['kind']} | {s['ceiling_height_m']} | {s['eye_height_m']} | {s['eye_distance_m']} |")
    L += ["", f"Report checklist: {'complete' if not res['checklist_problems'] else res['checklist_problems']}."]
    return "\n".join(L) + "\n"


def strip(obj):
    """Drop per-frame error lists from the stored results; keep the summaries."""
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in obj.items()}
    if isinstance(obj, float):
        return round(obj, 6)
    if isinstance(obj, list):
        return [strip(v) for v in obj]
    return obj


def main():
    import subprocess
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "research/m1c"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    res = {"experiment": "M1c.1 X1 geometry screen", "generator": GENERATOR, "fps": FPS, "duration_s": DURATION_S, "image": [W, H],
           "declared": asdict(DECL), "conditions": {c: strip(run(c)) for c in CONDITIONS}}
    body = json.dumps(res, sort_keys=True, separators=(",", ":"))
    res["digest"] = hashlib.sha256(body.encode()).hexdigest()
    res["code_commit"] = commit + ("+uncommitted" if dirty else "")
    res["checklist_problems"] = checklist(res)
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True))
    OUT_MD.write_text(report(res))
    print(res["digest"], "checklist:", res["checklist_problems"] or "complete")
    if res["checklist_problems"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
