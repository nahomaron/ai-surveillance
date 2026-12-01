"""M1c X4 Stage 2 core: per-frame measurement records and metrics (X4 audit corrections X4-01 to X4-04, 30 Nov 2026).

Exploratory synthetic evidence (D-74). Nothing here is validated; no criterion is applied; no measurand, threshold or
hazard construct is defined or changed. The frame-keyed row produced by `frame_rows` is the unit of evidence: every
reported metric is computed from these rows only (`summarise`), and `x4_stage2_recompute.py` recomputes the headline
metrics from the written CSV by separate code.

Pixel-box convention (X4-04), one definition at the input boundary
------------------------------------------------------------------
Continuous image coordinates with the origin at the top-left corner of the top-left pixel; pixel (i, j) covers
[i, i+1) x [j, j+1); the image extent is [0, W] x [0, H]. A box is (x0, y0, x1, y1) with x1 and y1 exclusive pixel edges.
- Render mask boxes are (min column, min row, max column + 1, max row + 1) (`p0_evaluate.ref_boxes`, `mask_box`).
- Detector boxes are the normalised centre-size output times (W, H) (`p0_detect.grounding_dino`), the same frame.
- The calibration uses the same frame: principal point (W/2, H/2), and `render_io` scales K by W'/W, which is only
  correct in this frame.
- Method M (frozen, `rq1.measure.model_fit`, unchanged) reads the calibration's `width`/`height` as a pixel count whose
  last pixel edge is width - 1: it clips its predicted outline to [0, width - 1] x [0, height - 1] and treats an edge
  within 1 px of those lines as a border edge. `m_input` converts at the input boundary: M receives the same
  intrinsics and pose with width_M = W + 1 and height_M = H + 1, so its clipping lines are the image extent
  [0, W] x [0, H] of the declared convention, and the box clamped to that extent (a no-op for mask boxes; it trims
  detector coordinates that overshoot the image by rounding). This is exact: a truncated silhouette's box equals M's
  clipped prediction at the true pose (test). Clamping the box to [0, W-1] instead (considered first) is not exact,
  because the other two extents of a truncated outline depend on where the clip line is.
  B-T24, B-raw and the S4 diagnostic consume the box unchanged, as production S4 consumes `bbox_xyxy_px`.

Comparators (X4-01)
-------------------
- "B-T24": the registered X4 comparator, renamed in reports as the X4 rectangular, motion-heading comparator. Position
  `estimators.box_t24` (frozen v2 T24.1 (c) shift and T24.2 gate); clearance with the declared rectangle at the motion
  heading of a centred 3-sample window (+/-1 evaluated frame, 0.4 s), unavailable when the heading is not available.
- "B-T24-S4": diagnostic. Same positions; speed, heading and yaw from the production code
  `rq1.substrate.builder.SubstrateBuilder._kinematics` (T9.1 shifted window w_v = 0.5 s, >= 3 samples spanning
  >= w_v/2, heading at speed >= v_min 0.3 m/s, `kinematics.fill_yaw` carry-forward then backfill); clearance with the
  circumscribed disc when yaw stays unknown (T8.2), else the rectangle, as `SubstrateBuilder._pair`. Differences from the
  full production S4 path are listed in `S4_DIAGNOSTIC_DIFFERENCES`.
- "B-raw": diagnostic, historical v1 anchor, position and rectangle/motion-heading clearance.
- "M": `model_fit` frozen at bdee7e7, two-pass forklift exactly as the Stage 2 code at the freeze.
- "W", "W2": automated wheel path (Grounding DINO full path only), as P0.
- "P": oracle landmark input (reference source only). An input and coverage diagnostic, never accuracy evidence: on
  rendered clips the landmark pixels are projected through the same calibration, so its error is ~0 by construction.
"""
from __future__ import annotations

import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import p0_evaluate as p0  # noqa: E402
from rq1.measure import estimators as est  # noqa: E402
from rq1.measure import model_fit as mf  # noqa: E402
from rq1.substrate import builder, geometry, kinematics  # noqa: E402

# Frozen at the method freeze (bdee7e7) or by the X4 protocol; recorded in the execution manifest and checked there.
HEADING_GATE = 0.3            # m/s, X1/X4 motion-heading gate (= frozen v2 v_min)
PERSON_R = 0.30               # m, clearance person radius (frozen v2 S4 prior)
FORK = mf.ForkliftShape()     # 3.03 x 1.13 x 2.10 m
PERSON = mf.PersonShape()     # r 0.25 m, h 1.75 m
DECL = p0.DECL
S4_W_V = 0.5                  # s, frozen v2 S4 w_v
S4_V_MIN = 0.3                # m/s, frozen v2 S4 v_min
IOU_MATCH = p0.IOU_MATCH      # 0.5, P0 matching rule
D_THRESH = (1.0, 3.0)         # v2 d_pc and d_p, side agreement only (measurement check, not an event metric)
SOURCES = ("reference_box", "detector_matched", "detector_full")
QUANTITIES = ("person_pos", "forklift_pos", "clearance", "person_speed", "forklift_speed")

S4_DIAGNOSTIC_DIFFERENCES = (
    "No tracker: one object per class, the top-score box of each frame; production S4 uses ByteTrack points, including "
    "Kalman-predicted ('predicted') states that also carry a foot point.",
    "No POW construction, gap bridging (g_max) or coverage breaks: the evaluated frames form one contiguous run.",
    "The evaluated frames are every 2nd frame of the 10 fps clip (5 Hz); production S4 runs on every decoded frame.",
    "No evidence-state, q-state, predicted-clearance, TTC or closing-rate fields; clearance value and its footprint only.",
    "Yaw is never supplied (no simulator yaw); it comes from motion heading via fill_yaw, as on detector input.",
)


# ------------------------------------------------------------------------------------------------ pixel convention

def mask_box(cols, rows) -> tuple:
    """Box of mask pixels in the declared convention: exclusive maxima."""
    return (float(np.min(cols)), float(np.min(rows)), float(np.max(cols)) + 1.0, float(np.max(rows)) + 1.0)


def box_problem(box) -> str | None:
    """None for a usable box, else why not: 4 finite numbers with x1 > x0 and y1 > y0."""
    try:
        v = [float(a) for a in box]
    except (TypeError, ValueError):
        return "not_numeric"
    if len(v) != 4 or not all(math.isfinite(a) for a in v):
        return "not_four_finite_numbers"
    if v[2] <= v[0] or v[3] <= v[1]:
        return "non_positive_extent"
    return None


M_INPUT_ADAPTER = "image_extent_to_m_domain"  # execution setting; "none" reproduces the pre-audit input path (disclosure only)


def to_m_box(box, width: int, height: int):
    """Input box clamped to the image extent [0, W] x [0, H] of the declared convention."""
    if box is None:
        return None
    x0, y0, x1, y1 = (float(a) for a in box)
    return (min(max(x0, 0.0), width), min(max(y0, 0.0), height), min(max(x1, 0.0), width), min(max(y1, 0.0), height))


def m_input(cal: dict, box):
    """(calibration, box) as method M receives them (see the convention above)."""
    if box is None:
        return cal, None
    if M_INPUT_ADAPTER == "none":
        return cal, tuple(float(a) for a in box)
    if M_INPUT_ADAPTER != "image_extent_to_m_domain":
        raise ValueError(M_INPUT_ADAPTER)
    return {**cal, "width": cal["width"] + 1, "height": cal["height"] + 1}, to_m_box(box, cal["width"], cal["height"])


# ------------------------------------------------------------------------------------------------ detector records

def detector_record(gd: dict, view: str, k: int):
    """('ok', rows) for a valid record, ('record_missing', None) when the frame has no record, ('record_corrupt', None)
    when the record is not a list of {class, score, box} with a usable box and a finite score in [0, 1]. An empty list is
    a valid record of a frame with no detection."""
    rec = gd["detections"].get(view, {}).get(str(k))
    if rec is None:
        return "record_missing", None
    if not isinstance(rec, list):
        return "record_corrupt", None
    for d in rec:
        if not isinstance(d, dict) or not isinstance(d.get("class"), str) or box_problem(d.get("box")) is not None:
            return "record_corrupt", None
        s = d.get("score")
        if not isinstance(s, (int, float)) or not math.isfinite(s) or not 0.0 <= s <= 1.0:
            return "record_corrupt", None
    return "ok", rec


def top_box(rows: list, cal: dict, view: str, k: int, cls: str):
    """P0 rule: the top-score box of the class among the thresholded detections (p0_evaluate.dets / best_box)."""
    res = {"detections": {view: {str(k): rows}}, "_cal": {view: cal}}
    return p0.best_box(p0.dets(res, "gd", view, k), cls)


def box_status(record_state: str, box, ref_box) -> tuple[str, float | None]:
    """Detector box status against the reference visible box (P0 IoU >= 0.5 rule) and the IoU."""
    if record_state != "ok":
        return record_state, None
    if ref_box is None:
        return ("detection_on_unobservable" if box is not None else "no_object_no_detection"), None
    if box is None:
        return "no_detection", None
    v = p0.iou(box, ref_box)
    return ("matched" if v >= IOU_MATCH else "wrong_detection"), v


def source_box(source: str, status: str, box, ref_box):
    """The box a source passes to the estimators: the reference box; the detector box only when matched; or the top
    detector box whatever its match (full automated path)."""
    if source == "reference_box":
        return ref_box
    if source == "detector_matched":
        return box if status == "matched" else None
    return box


# ------------------------------------------------------------------------------------------------ position estimators

def b_t24(cal: dict, box, cls: str, view: str, k: int, t: float):
    """(xy, status) from `estimators.box_t24` (authoritative), with the reason when it gives none."""
    if box is None:
        return None, "no_box"
    xy = est.box_t24(cal, est.Observation(view, k, t, cls, tuple(box), {}), DECL)
    if xy is not None:
        return tuple(xy), "estimated"
    if geometry.full_camera_to_floor(cal, est.bottom_centre(box)) is None:
        return None, "no_floor_intersection"
    return None, "resolution_gate"


def b_raw(cal: dict, box, cls: str, view: str, k: int, t: float):
    if box is None:
        return None, "no_box"
    xy = est.box_raw(cal, est.Observation(view, k, t, cls, tuple(box), {}))
    return (tuple(xy), "estimated") if xy is not None else (None, "no_floor_intersection")


def _m_reason(cal, box, points_of, starts, n_unknown, z_mid) -> str:
    """Why a frozen-M fit returned None, from M's own steps in the order fit_person / fit_forklift take them."""
    if mf._init_xy(cal, box, z_mid) is None:
        return "m_no_initial_ray"
    if mf.usable_edges(cal, np.asarray(box, float)).sum() < n_unknown:
        return "m_too_few_informative_edges"
    if mf._solve(cal, box, points_of, starts, n_unknown, 1.0) is None:
        return "m_solver_failed_or_behind_camera"
    return "m_physical_bound_rejected"


def m_diag(cal: dict, box_m, fit, half_diag: float, height: float) -> dict:
    """Fit diagnostics that do not change the fit: residual, informative and border edges, and the physical-bound
    distance ratio (fit distance from the bottom-centre anchor / bound; > 1 means rejected)."""
    out = {"rms_px": None, "edges_used": None, "border_edges": None, "bound_ratio": None}
    if box_m is None:
        return out
    out["border_edges"] = int(4 - mf.usable_edges(cal, np.asarray(box_m, float)).sum())
    if fit is not None:
        out["rms_px"], out["edges_used"] = float(fit.rms_px), int(fit.edges_used)
        ab = mf.anchor_bound(cal, box_m, half_diag, height)
        if ab is not None and ab[1] > 0:
            out["bound_ratio"] = math.hypot(fit.x - ab[0][0], fit.y - ab[0][1]) / ab[1]
    return out


def m_person(cal: dict, box):
    if box is None:
        return None, "no_box", m_diag(cal, None, None, 0, 0)
    cal, b = m_input(cal, box)
    fit = mf.fit_person(cal, b, PERSON)
    d = m_diag(cal, b, fit, PERSON.radius_m, PERSON.height_m)
    if fit is not None:
        return (fit.x, fit.y), "estimated", d
    pts = lambda p: mf.person_points(p[0], p[1], PERSON)  # noqa: E731
    xy0 = mf._init_xy(cal, b, PERSON.height_m / 2)
    return None, _m_reason(cal, b, pts, [xy0] if xy0 is not None else [], 2, PERSON.height_m / 2), d


def win(t, xy, idx, i, half=1):
    """S4 velocity fit on evaluated frames idx[i-half .. i+half]; None if any is missing (no bridging)."""
    js = range(i - half, i + half + 1)
    if any(j < 0 or j >= len(idx) or xy.get(idx[j]) is None for j in js):
        return None
    ks = [idx[j] for j in js]
    return kinematics.fit_velocity([t[k] for k in ks], [xy[k][0] for k in ks], [xy[k][1] for k in ks])


def m_forklift(cal: dict, boxes: dict, idx: list, t) -> dict:
    """Frozen two-pass M forklift (as x4_stage2.m_positions at bdee7e7): pass 1 joint (x, y, yaw); pass 2 refit at the
    motion heading of pass-1 positions (+/-1 evaluated frame) where speed >= 0.3 m/s, falling back to pass 1 when the
    refit fails. Returns per frame (xy, yaw, status, pass, diag)."""
    cal_m = m_input(cal, (0.0, 0.0, 1.0, 1.0))[0]
    bm = {k: m_input(cal, boxes[k])[1] for k in idx}
    cal = cal_m
    p1 = {k: mf.fit_forklift(cal, bm[k], FORK) if bm[k] is not None else None for k in idx}
    xy1 = {k: (f.x, f.y) if f else None for k, f in p1.items()}
    out = {}
    for i, k in enumerate(idx):
        fit, used = p1[k], "pass1_joint"
        w = win(t, xy1, idx, i)
        if fit is not None and w is not None and w.speed >= HEADING_GATE:
            refit = mf.fit_forklift(cal, bm[k], FORK, yaw=w.heading)
            fit, used = (refit, "pass2_motion_heading") if refit is not None else (fit, "pass2_failed_kept_pass1")
        d = m_diag(cal, bm[k], fit, 0.5 * math.hypot(FORK.length_m, FORK.width_m), FORK.height_m)
        if fit is not None:
            out[k] = ((fit.x, fit.y), fit.yaw, "estimated", used, d)
        elif bm[k] is None:
            out[k] = (None, None, "no_box", None, d)
        else:
            xy0 = mf._init_xy(cal, bm[k], FORK.height_m / 2)
            starts = [(xy0[0], xy0[1], math.pi * j / 6) for j in range(6)] if xy0 is not None else []
            pts = lambda p: mf.forklift_points(p[0], p[1], p[2], FORK)  # noqa: E731
            out[k] = (None, None, _m_reason(cal, bm[k], pts, starts, 3, FORK.height_m / 2), None, d)
    return out


# ------------------------------------------------------------------------------------------------ S4 diagnostic

def s4_kinematics(idx: list, t, xy: dict, cls: str, support_s: float = 0.2) -> dict:
    """Production `SubstrateBuilder._kinematics` on one object: rows exist where the object has a box (xy key present,
    value None when the position is unavailable, as a gated S4 point). Returns frame -> row with speed_mps, heading_rad
    and (forklift) yaw_rad, plus the yaw provenance."""
    frames = {k: {"t_resolved_s": t[k], "support_start_tl_s": t[k], "support_s": support_s} for k in idx}
    rows = []
    for k in idx:
        if k not in xy:
            continue
        p = xy[k]
        rows.append({"frame_index": k, "x_m": None if p is None else float(p[0]), "y_m": None if p is None else float(p[1]),
                     "evidence_class": "detected", "geometry_method": "full_camera"})
    cfg = builder.SubstrateConfig(g_max=45, v_min=S4_V_MIN, w_v=S4_W_V, horizon_s=2.0, pair_classes={"forklift"}, priors={},
                                  prior_ids={}, band_schemes={}, v_part=0.5)
    builder.SubstrateBuilder()._kinematics(rows, frames, [], cfg, cls, {})
    out = {}
    for r in rows:
        src = None
        if cls == "forklift":
            own = r["heading_rad"] is not None and r["speed_mps"] is not None and r["speed_mps"] >= S4_V_MIN
            src = "none_disc" if r["yaw_rad"] is None else ("own_motion_heading" if own else "carried_or_backfilled")
        out[r["frame_index"]] = {**r, "yaw_source": src}
    return out


# ------------------------------------------------------------------------------------------------ clearance and speed

def ref_clearance(spec: dict, k: int) -> float:
    f = spec["forklift"][k]
    return geometry.clearance(tuple(spec["person"][k]), PERSON_R, tuple(f[:2]), f[2], DECL.fork_length_m, DECL.fork_width_m)


def clearance_rect_motion(pxy, fxy, yaw, motion):
    """X4 rule: method yaw if it has one, else the motion heading at speed >= 0.3 m/s, else unavailable."""
    if pxy is None:
        return None, "person_position_unavailable", None
    if fxy is None:
        return None, "forklift_position_unavailable", None
    src = "method_yaw"
    if yaw is None:
        yaw, src = (motion.heading, "motion_heading") if motion is not None and motion.speed >= HEADING_GATE else (None, None)
    if yaw is None:
        return None, "heading_unavailable", None
    return geometry.clearance(tuple(pxy), PERSON_R, tuple(fxy), yaw, DECL.fork_length_m, DECL.fork_width_m), "available_rectangle", src


def clearance_s4(pxy, fxy, yaw):
    """SubstrateBuilder._pair: circumscribed disc when yaw is unknown (T8.2), else the rectangle."""
    if pxy is None:
        return None, "person_position_unavailable"
    if fxy is None:
        return None, "forklift_position_unavailable"
    if yaw is None:
        return geometry.disc_clearance(tuple(pxy), PERSON_R, tuple(fxy), geometry.circumscribed_radius(DECL.fork_length_m, DECL.fork_width_m)), "available_disc"
    return geometry.clearance(tuple(pxy), PERSON_R, tuple(fxy), yaw, DECL.fork_length_m, DECL.fork_width_m), "available_rectangle"


def yaw_error_deg(a, b):
    """Undirected yaw error in degrees, in [0, 90] (the rectangle is symmetric under a half turn)."""
    if a is None or b is None:
        return None
    d = (a - b) % math.pi
    return math.degrees(min(d, math.pi - d))


def segment(fork_speed: list, k: int) -> str:
    """X1 forklift motion segment (x1_screen.segment) on the generator's reference speed."""
    if fork_speed[k] < 0.05:
        return "static"
    lo, hi = max(0, k - 3), min(len(fork_speed) - 1, k + 3)
    return "transition" if abs(fork_speed[hi] - fork_speed[lo]) > 0.1 else "constant"


# ------------------------------------------------------------------------------------------------ metrics

def rmse(v):
    return math.sqrt(sum(a * a for a in v) / len(v)) if v else None


def describe(vals: list, eligible: int | None, signed: bool) -> dict:
    out = {"eligible": eligible, "n": len(vals), "coverage": (len(vals) / eligible) if eligible else None}
    if not vals:
        return out
    a = np.abs(np.asarray(vals, float))
    out.update({"rmse": rmse(vals), "median_abs": float(np.median(a)), "p95_abs": float(np.percentile(a, 95)), "mae": float(a.mean())})
    out["bias"] = float(np.mean(vals)) if signed else None
    return out


def boot(groups: list, stat, n: int = 2000, seed: int = 20261130):
    """Scene-cluster bootstrap percentile interval (descriptive; few clusters make it unreliable)."""
    groups = [g for g in groups if g]
    if len(groups) < 2:
        return None
    rng = np.random.default_rng(seed)
    vals = [stat([v for i in rng.integers(0, len(groups), len(groups)) for v in groups[i]]) for _ in range(n)]
    vals = [v for v in vals if v is not None]
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else None


def q_err(row: dict, q: str):
    """Error of quantity q in a frame row: distance for positions, signed estimate - reference for the others."""
    if q.endswith("_pos"):
        return row[f"{q}_err_m"]
    if q == "clearance":
        return row["clearance_err_m"]
    return row[f"{q}_err_mps"]


def q_eligible(row: dict, q: str) -> bool:
    if q == "clearance":
        return bool(row["person_eligible"] and row["forklift_eligible"])
    return bool(row[f"{q.split('_')[0]}_eligible"])


def _cell(rows: list, q: str) -> dict:
    el = [r for r in rows if q_eligible(r, q)]
    vals = [q_err(r, q) for r in el if q_err(r, q) is not None]
    signed = not q.endswith("_pos")
    out = describe(vals, len(el), signed)
    out["status_counts"] = dict(sorted(Counter(r[f"{q}_status"] for r in el).items()))
    return out


def summarise(rows: list) -> dict:
    """Metrics from frame rows only. Keys: source|method|view|quantity."""
    by = {}
    for r in rows:
        by.setdefault((r["source"], r["method"], r["view"]), []).append(r)
    out = {}
    for (source, method, view), rs in sorted(by.items()):
        for q in QUANTITIES:
            if not any(q_eligible(r, q) for r in rs):
                continue
            cell = _cell(rs, q)
            cell["per_clip"] = {c: _cell([r for r in rs if r["clip"] == c], q) for c in sorted({r["clip"] for r in rs})}
            if q != "person_pos" and q != "person_speed":
                cell["per_segment"] = {s: _cell([r for r in rs if r["forklift_segment"] == s], q) for s in ("static", "constant", "transition")}
            if q == "clearance":
                pr = [(r["clearance_est_m"] < th, r["clearance_ref_m"] < th, th) for r in rs if r["clearance_est_m"] is not None and q_eligible(r, q)
                      for th in D_THRESH]
                cell["threshold_side_agreement"] = {str(th): (sum(1 for a, b, x in pr if x == th and a == b) / n if (n := sum(1 for *_, x in pr if x == th)) else None)
                                                    for th in D_THRESH}
            out[f"{source}|{method}|{view}|{q}"] = cell
    return out


def paired(rows: list, method_a: str, method_b: str) -> dict:
    """Intersection support: frames where both methods have the quantity, per source, view and quantity. RMSE of each
    arm on the shared frames, the difference b - a, per-clip values and a descriptive scene-cluster interval."""
    idx = {(r["clip"], r["source"], r["method"], r["view"], r["frame"]): r for r in rows}
    out = {}
    keys = sorted({(r["source"], r["view"]) for r in rows if r["method"] == method_a})
    for source, view in keys:
        for q in QUANTITIES:
            groups, eligible = {}, 0
            for (clip, s, m, v, k), ra in idx.items():
                if (s, m, v) != (source, method_a, view) or not q_eligible(ra, q):
                    continue
                rb = idx.get((clip, source, method_b, view, k))
                if rb is None:
                    continue
                eligible += 1
                ea, eb = q_err(ra, q), q_err(rb, q)
                if ea is not None and eb is not None:
                    groups.setdefault(clip, []).append((ea, eb))
            flat = [p for g in groups.values() for p in g]
            if not eligible:
                continue
            if not flat:  # eligible frames, but no frame where both methods have the quantity: shown, never dropped
                out[f"{source}|{view}|{q}"] = {"n": 0, "clips": 0, "eligible": eligible, "rmse_a": None, "rmse_b": None,
                                               "rmse_status": "unavailable_no_common_support", "diff_b_minus_a": None,
                                               "rel_change": None, "per_clip": {}, "ci95_diff_scene_bootstrap_descriptive": None}
                continue
            ra_, rb_ = rmse([p[0] for p in flat]), rmse([p[1] for p in flat])

            def stat(ps):
                a = rmse([p[0] for p in ps])
                return None if a is None else rmse([p[1] for p in ps]) - a
            out[f"{source}|{view}|{q}"] = {
                "n": len(flat), "clips": len(groups), "eligible": eligible, "rmse_a": ra_, "rmse_b": rb_, "rmse_status": "available",
                "diff_b_minus_a": rb_ - ra_,
                "rel_change": (rb_ - ra_) / ra_ if ra_ else None,
                "per_clip": {c: {"n": len(g), "rmse_a": rmse([p[0] for p in g]), "rmse_b": rmse([p[1] for p in g])} for c, g in sorted(groups.items())},
                "ci95_diff_scene_bootstrap_descriptive": boot(list(groups.values()), stat)}
    return out


# ------------------------------------------------------------------------------------------------ reference boxes

def ref_boxes(clip_dir: Path, views, frames) -> dict:
    """(view, frame) -> {class: (box, pixels)} from the render masks, as p0_evaluate.ref_boxes (exact class colours,
    forklift = forklift | load pixels, present at >= 30 pixels), on the declared frames, in the declared convention."""
    import cv2
    import json
    prov = json.loads((Path(clip_dir) / "provenance/render_cycles.json").read_text())
    ids = {k: np.array(v) for k, v in prov["mask_ids"].items()}
    out = {}
    for view in views:
        for k in frames:
            p = Path(clip_dir) / "reference/masks" / view / f"frame_{k:04d}.png"
            img = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if img is None:
                raise FileNotFoundError(p)
            m = img[:, :, ::-1].astype(float) / 255.0
            px = {c: np.all(np.abs(m - ids[c]) < p0.MASK_TOL, axis=-1) for c in ("person", "forklift", "load")}
            px["forklift"] = px["forklift"] | px["load"]
            row = {}
            for c in ("person", "forklift"):
                ys, xs = np.nonzero(px[c])
                if len(xs) >= p0.MIN_PIXELS:
                    row[c] = (mask_box(xs, ys), int(len(xs)))
            out[(view, k)] = row
    return out
