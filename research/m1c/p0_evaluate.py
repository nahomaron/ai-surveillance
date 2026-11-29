"""P0 step 3 (main .venv): score footage-only detector, tracker and geometry outputs against the independent simulator
reference of the two R0 clips. Exploratory synthetic evidence; no criterion is applied.

  PYTHONPATH=src .venv/bin/python research/m1c/p0_evaluate.py E1_1001 E2_2006
  -> research/m1c/p0_results.json, research/m1c/p0_report.md

Inputs: detector output from out/m1c/p0/raw/<clip>/ (made from the staged RGB-only tree), the staged calibration, and,
for scoring only, out/m1c/render/clips/<clip>/{reference,sim}.

Reference objects (evaluation only)
- Visible box per class and frame: the bounding box of the class's mask pixels (render masks, exact class colours).
  "forklift" is the vehicle including anything it carries (forklift ∪ load pixels), because a detector's forklift box
  covers the carried load; "load" is the load mask alone. A reference object is present when it has >= MIN_PIXELS pixels.
- Ground positions: the simulator person position and forklift centre, yaw and load underside height (sim/scene_spec.json).

Arms
- s2  registered S2 path (YOLO-World v2-s, person/forklift, thresholds 0.20/0.05) and ByteTrack C'.
- ywx YOLO-World v2-s with an exploratory vocabulary (pallet, cardboard box -> load; wheel; boot). Threshold 0.20 for
  added classes (exploratory, not tuned) and the S2 thresholds for person/forklift.
- gd  Grounding DINO tiny with the same vocabulary, threshold 0.30 for every class (exploratory, not tuned).
- oracle  the reference visible box itself, through the same geometry (a diagnostic comparator: geometry error with a
  perfect detector, not an automated result).

Geometry: the existing box estimators `box_raw` (v1 anchor) and `box_t24` (frozen v2 anchor and resolution gate) on
the RGB-scaled calibration; heading for clearance from a 5-frame window fit (speed >= 0.3 m/s), as in X1.
Clearance: rq1.substrate.geometry.clearance with person radius 0.30 m and the declared forklift rectangle.
Proximity count: frames with clearance below 3.0 m (the BL-6 d_p value), a descriptive count only, not an event output.
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

from rq1.measure import camera
from rq1.measure import estimators as est
from rq1.perception import s2 as s2mod
from rq1.substrate import geometry, kinematics

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "out/m1c/p0/raw"
STAGED = ROOT / "out/m1c/p0/staged"
CLIPS = ROOT / "out/m1c/render/clips"
OUT_JSON = ROOT / "research/m1c/p0_results.json"
OUT_MD = ROOT / "research/m1c/p0_report.md"
MIN_PIXELS = 30
IOU_MATCH = 0.5
D_P = 3.0
PERSON_R = 0.30
DECL = est.Declared()
CLASS_MAP = {"person": "person", "forklift": "forklift", "pallet": "load", "cardboard box": "load", "wheel": "wheel", "boot": "boot",
             "truck": "forklift", "object": "object"}
SIZE_SPLIT_M = 1.0  # bgs size rule: floor extent below 1.0 m -> person, else forklift (declared class sizes)
THR = {"s2": dict(s2mod.THRESHOLDS),
       "ywx": {**s2mod.THRESHOLDS, "load": 0.20, "wheel": 0.20, "boot": 0.20},
       "gd": {"person": 0.30, "forklift": 0.30, "load": 0.30, "wheel": 0.30, "boot": 0.30},
       "frcnn": {"person": 0.30, "forklift": 0.30},
       "bgs": {"person": 0.5, "forklift": 0.5}}
MASK_TOL = 0.1


def iou(a, b) -> float:
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def ref_boxes(clip: str) -> dict:
    """(view, frame) -> {class: (box, pixels)} from the reference masks."""
    d = CLIPS / clip
    prov = json.loads((d / "provenance/render_cycles.json").read_text())
    ids = {k: np.array(v) for k, v in prov["mask_ids"].items()}
    out = {}
    for view in ("ceiling", "eye"):
        for p in sorted((d / "reference/masks" / view).glob("frame_*.png")):
            k = int(p.stem.split("_")[1])
            m = cv2.imread(str(p), cv2.IMREAD_COLOR)[:, :, ::-1].astype(float) / 255.0
            cls_px = {c: np.all(np.abs(m - ids[c]) < MASK_TOL, axis=-1) for c in ("person", "forklift", "load")}
            cls_px["forklift"] = cls_px["forklift"] | cls_px["load"]
            row = {}
            for c, msk in cls_px.items():
                ys, xs = np.nonzero(msk)
                if len(xs) >= MIN_PIXELS:
                    row[c] = ((float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)), int(len(xs)))
            out[(view, k)] = row
    return out


def bgs_class(cal, view, box):
    """Class of a class-free foreground box from its floor extent (declared sizes; no reference input). Eye view: the
    floor distance between the bottom corners; ceiling view: the floor diagonal of the box."""
    a, b = ((box[0], box[3]), (box[2], box[3])) if view == "eye" else ((box[0], box[1]), (box[2], box[3]))
    pa, pb = geometry.full_camera_to_floor(cal, a), geometry.full_camera_to_floor(cal, b)
    if pa is None or pb is None:
        return "forklift"
    return "person" if math.dist(pa, pb) < SIZE_SPLIT_M else "forklift"


def dets(arm_res: dict, arm: str, view: str, k: int) -> list:
    """Thresholded detections of one frame with mapped classes."""
    rows = []
    for d in arm_res["detections"][view].get(str(k), []):
        c = CLASS_MAP.get(d["class"])
        if c is None:
            continue
        if c == "object":
            c = bgs_class(arm_res["_cal"][view], view, d["box"])
        if c not in THR[arm]:
            continue
        if d["score"] >= THR[arm][c]:
            rows.append({"cls": c, "box": d["box"], "score": d["score"]})
    return rows


def best_box(rows, cls):
    c = [r for r in rows if r["cls"] == cls]
    return max(c, key=lambda r: r["score"])["box"] if c else None


def detection_scores(arm, res, refs, n_frames):
    out = {}
    for view in ("ceiling", "eye"):
        for cls in ("person", "forklift", "load"):
            present = tp = top_ok = any_hit = 0
            confused, fp, px_hit, px_miss = {}, 0, [], []
            for k in range(n_frames):
                if str(k) not in res["detections"][view]:  # frame not processed (recorded stride)
                    continue
                rows = dets(res, arm, view, k)
                ref = refs[(view, k)].get(cls)
                same = [r for r in rows if r["cls"] == cls]
                if ref is None:
                    fp += len(same)
                    continue
                present += 1
                ious = [iou(r["box"], ref[0]) for r in same]
                hit = any(v >= IOU_MATCH for v in ious)
                tp += hit
                any_hit += any(iou(r["box"], ref[0]) >= IOU_MATCH for r in rows)
                top = best_box(rows, cls)
                top_ok += top is not None and iou(top, ref[0]) >= IOU_MATCH
                fp += sum(v < 0.1 for v in ious)
                (px_hit if hit else px_miss).append(ref[1])
                if not hit:
                    other = [r for r in rows if r["cls"] != cls and iou(r["box"], ref[0]) >= IOU_MATCH]
                    for r in other:
                        confused[r["cls"]] = confused.get(r["cls"], 0) + 1
            if arm in ("s2", "frcnn", "bgs") and cls == "load":
                continue
            out[f"{view}|{cls}"] = {"present": present, "recall": tp / present if present else None, "top_box_correct": top_ok,
                                    "any_class_recall": any_hit / present if present else None,
                                    "false_boxes": fp, "confused_as": confused,
                                    "median_px_detected": float(np.median(px_hit)) if px_hit else None,
                                    "median_px_missed": float(np.median(px_miss)) if px_miss else None}
    return out


def tracking_scores(logs, refs, n_frames):
    out = {}
    for view, per_cls in logs.items():
        for cls, log in per_cls.items():
            ids, prev, switches, matched, present = [], None, 0, 0, 0
            for entry in log:
                k = entry["frame_index"]
                ref = refs[(view, k)].get(cls)
                if ref is None:
                    continue
                present += 1
                cand = [(iou(b, ref[0]), tid) for tid, _, b in entry["tracked"]]
                cand = [c for c in cand if c[0] >= IOU_MATCH]
                if not cand:
                    continue
                tid = max(cand)[1]
                matched += 1
                ids.append(tid)
                if prev is not None and tid != prev:
                    switches += 1
                prev = tid
            out[f"{view}|{cls}"] = {"present": present, "tracked_and_matched": matched, "distinct_ids": len(set(ids)), "id_switches": switches}
    return out


MAX_WHEELS, DEDUP_M, MAX_RESID_M = 4, 0.3, 0.5


def wheel_floor_points(arm, res, view, k):
    """Automated wheel-contact candidates: thresholded "wheel" boxes whose centre lies in the (10 % enlarged) best
    forklift box; anchor = bottom-centre (eye) or centre (ceiling, contact under the tyre); projected to the floor."""
    rows = dets(res, arm, view, k)
    fb = best_box(rows, "forklift")
    if fb is None:
        return []
    w, h = fb[2] - fb[0], fb[3] - fb[1]
    lo, hi = (fb[0] - 0.1 * w, fb[1] - 0.1 * h), (fb[2] + 0.1 * w, fb[3] + 0.1 * h)
    cal = res["_cal"][view]
    pts = []
    for r in sorted((r for r in rows if r["cls"] == "wheel"), key=lambda r: -r["score"]):
        b = r["box"]
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if not (lo[0] <= cx <= hi[0] and lo[1] <= cy <= hi[1]):
            continue
        xy = geometry.full_camera_to_floor(cal, (cx, b[3]) if view == "eye" else (cx, cy))
        if xy is not None and all(math.dist(xy, q) > DEDUP_M for q in pts):
            pts.append(tuple(xy))
        if len(pts) == MAX_WHEELS:
            break
    return pts


def wheel_pose(pts):
    """Rigid declared wheel layout fitted to unlabelled floor points: every assignment of points to wheels is tried and
    the smallest mean residual kept (identities are not observed). Returns (x, y, yaw, residual) or None."""
    if len(pts) < 2:
        return None
    model = est.wheel_model(DECL)
    names = sorted(model)
    best = None
    for perm in itertools.permutations(names, len(pts)):
        pose = est.rigid_floor_pose(dict(zip(perm, pts)), model)
        if pose is None:
            continue
        c, s_ = math.cos(pose[2]), math.sin(pose[2])
        res_ = np.mean([math.dist((pose[0] + c * model[n][0] - s_ * model[n][1], pose[1] + s_ * model[n][0] + c * model[n][1]), q)
                        for n, q in zip(perm, pts)])
        if best is None or res_ < best[3]:
            best = (pose[0], pose[1], pose[2], float(res_))
    return best if best is not None and best[3] <= MAX_RESID_M else None


def load_cue(arm, res, k):
    """Camera ray through the ceiling-view load detection centre (top score among load boxes not overlapping the
    forklift box and centred within one forklift-box size of it), or None. Used only to choose between the two fork ends of a wheel-layout pose."""
    if str(k) not in res["detections"]["ceiling"]:
        return None
    rows = dets(res, arm, "ceiling", k)
    fb = best_box(rows, "forklift")
    if fb is None:
        return None
    w, h = fb[2] - fb[0], fb[3] - fb[1]
    # the carried load lies beyond the forklift box (one box size at most); a load box that is the forklift box itself
    # (IoU >= 0.5) carries no end information and is excluded
    cands = [r for r in rows if r["cls"] == "load" and iou(r["box"], fb) < 0.5
             and fb[0] - w <= (r["box"][0] + r["box"][2]) / 2 <= fb[2] + w and fb[1] - h <= (r["box"][1] + r["box"][3]) / 2 <= fb[3] + h]
    if not cands:
        return None
    b = max(cands, key=lambda r: r["score"])["box"]
    return camera.ray(res["_cal"]["ceiling"], ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))


def ray_to_vertical(ray, xy) -> float:
    """Horizontal distance between a camera ray (origin, direction; forward part only) and the vertical line through xy:
    independent of the unknown load height."""
    o, d = np.asarray(ray[0], float), np.asarray(ray[1], float)
    dh = d[:2]
    tt = max(0.0, float(np.dot(np.asarray(xy, float) - o[:2], dh) / max(float(np.dot(dh, dh)), 1e-12)))
    return float(np.linalg.norm(o[:2] + tt * dh - np.asarray(xy, float)))


def wheel_measurement(arm, res, spec, cal, t, est_xy):
    """W: forklift pose from automated wheel candidates (per view, and pooled over both views: W2); person from B-T24.
    Clearance uses the fitted yaw (the declared rectangle is symmetric, so the front/back ambiguity does not matter)."""
    n = spec["n_frames"]
    truth_f = spec["forklift"]
    out = {}
    poses = {}
    for view in ("ceiling", "eye"):
        poses[view] = [wheel_pose(wheel_floor_points(arm, res, view, k)) if str(k) in res["detections"][view] else None for k in range(n)]
    pooled = []
    for k in range(n):
        pts = []
        for view in ("ceiling", "eye"):
            if str(k) in res["detections"][view]:
                for q in wheel_floor_points(arm, res, view, k):
                    if all(math.dist(q, r) > DEDUP_M for r in pts):
                        pts.append(q)
        pooled.append(wheel_pose(pts[:MAX_WHEELS]))  # ceiling candidates first, then eye; at most 4 distinct points
    poses["both"] = pooled
    for view, ps in poses.items():
        errs = [math.dist(ps[k][:2], truth_f[k][:2]) for k in range(n) if ps[k] is not None]
        out[f"{view}|W|forklift"] = {"estimated": len(errs), "rmse_m": float(np.sqrt(np.mean(np.square(errs)))) if errs else None,
                                     "median_m": float(np.median(errs)) if errs else None,
                                     "median_fit_residual_m": float(np.median([p[3] for p in ps if p])) if errs else None}
        if spec["objective"] == "E2":
            # load rectangle placed from the automated forklift pose and the declared fork offset (X2 S5: this measures
            # forklift pose + declared placement, not the load itself), scored against the true rectangle
            ious, ious_known_end, ious_cue, occ = [], [], [], {"ref_in": 0, "est_in": 0, "est_out": 0, "unknown": 0, "false_in": 0}
            for k in range(n):
                tl = est.load_from_forklift(tuple(truth_f[k]), DECL)
                truth_rect = est.rectangle(*tl, DECL.load_length_m, DECL.load_width_m)
                ref_in = est.signed_boundary_distance(spec["person"][k], *tl, DECL.load_length_m, DECL.load_width_m) <= 0
                occ["ref_in"] += ref_in
                if ps[k] is None:
                    occ["unknown"] += ref_in
                    continue
                el = est.load_from_forklift(ps[k][:3], DECL)
                ious.append(est.iou(est.rectangle(*el, DECL.load_length_m, DECL.load_width_m), truth_rect))
                flip = est.load_from_forklift((ps[k][0], ps[k][1], ps[k][2] + math.pi), DECL)
                ious_known_end.append(max(ious[-1], est.iou(est.rectangle(*flip, DECL.load_length_m, DECL.load_width_m), truth_rect)))
                # automated fork-end cue: the ray through the ceiling "load" detection; keep the end whose predicted load
                # centre's vertical line passes nearer that ray (no load height needed)
                cue = load_cue(arm, res, k)
                if cue is not None:
                    pick = el if ray_to_vertical(cue, el[:2]) <= ray_to_vertical(cue, flip[:2]) else flip
                    ious_cue.append(est.iou(est.rectangle(*pick, DECL.load_length_m, DECL.load_width_m), truth_rect))
                views = ("ceiling", "eye") if view == "both" else (view,)
                pxy = next((est_xy[(v, "B-raw", "person")][k] for v in views if est_xy[(v, "B-raw", "person")][k] is not None), None)
                if pxy is None:
                    occ["unknown"] += ref_in
                    continue
                e_in = est.signed_boundary_distance(pxy, *el, DECL.load_length_m, DECL.load_width_m) <= 0
                if ref_in:
                    occ["est_in" if e_in else "est_out"] += 1
                else:
                    occ["false_in"] += e_in
            out[f"{view}|W|load_rect"] = {"estimated": len(ious), "mean_iou": float(np.mean(ious)) if ious else None,
                                          "mean_iou_if_fork_end_known (diagnostic, reference-chosen)": float(np.mean(ious_known_end)) if ious else None,
                                          "frames_fork_end_wrong": int(sum(a < b for a, b in zip(ious, ious_known_end))),
                                          "with_ceiling_load_cue": {"frames": len(ious_cue), "mean_iou": float(np.mean(ious_cue)) if ious_cue else None},
                                          "occupancy_frames_automated_worker_B-raw": occ}
            continue
        ce, below = [], {"ref": 0, "est": 0, "both": 0, "est_unknown_when_ref_below": 0}
        for k in range(n):
            f = truth_f[k]
            c_ref = geometry.clearance(tuple(spec["person"][k]), PERSON_R, tuple(f[:2]), f[2], DECL.fork_length_m, DECL.fork_width_m)
            views = ("ceiling", "eye") if view == "both" else (view,)
            pxy = next((est_xy[(v, "B-T24", "person")][k] for v in views if est_xy[(v, "B-T24", "person")][k] is not None), None)
            if ps[k] is None or pxy is None:
                below["ref"] += c_ref < D_P
                below["est_unknown_when_ref_below"] += c_ref < D_P
                continue
            c = geometry.clearance(pxy, PERSON_R, ps[k][:2], ps[k][2], DECL.fork_length_m, DECL.fork_width_m)
            ce.append(c - c_ref)
            below["ref"] += c_ref < D_P
            below["est"] += c < D_P
            below["both"] += (c_ref < D_P) and (c < D_P)
        out[f"{view}|W|clearance"] = {"pair_frames": len(ce), "rmse_m": float(np.sqrt(np.mean(np.square(ce)))) if ce else None,
                                      "bias_m": float(np.mean(ce)) if ce else None, "below_d_p_frames": below}
    return out


def window_heading(t, xy, k, half=2):
    idx = range(k - half, k + half + 1)
    if any(i < 0 or i >= len(xy) or xy[i] is None for i in idx):
        return None
    f = kinematics.fit_velocity([t[i] for i in idx], [xy[i][0] for i in idx], [xy[i][1] for i in idx])
    return f.heading if f.speed >= 0.3 else None


def boxes_for(arm, res, refs, view, cls, n):
    if arm == "oracle":
        return [refs[(view, k)].get(cls, (None,))[0] for k in range(n)]
    return [best_box(dets(res, arm, view, k), cls) for k in range(n)]


def positions(cal, boxes, cls, t, method):
    fn = est.box_raw if method == "B-raw" else est.box_t24
    out = []
    for k, b in enumerate(boxes):
        o = est.Observation("v", k, t[k], cls, tuple(b) if b is not None else None, {})
        xy = fn(cal, o) if method == "B-raw" else fn(cal, o, DECL)
        out.append(tuple(xy) if xy is not None else None)
    return out


def measurement(arm, res, refs, spec, cal, t):
    n = spec["n_frames"]
    truth = {"person": [tuple(p) for p in spec["person"]], "forklift": [tuple(f[:2]) for f in spec["forklift"]]}
    out = {}
    est_xy = {}
    for view in ("ceiling", "eye"):
        for method in ("B-raw", "B-T24"):
            for cls in ("person", "forklift"):
                xy = positions(cal["cameras"][view], boxes_for(arm, res, refs, view, cls, n), cls, t, method)
                est_xy[(view, method, cls)] = xy
                done = range(n) if res is None else [k for k in range(n) if str(k) in res["detections"][view]]
                errs = [math.dist(xy[k], truth[cls][k]) for k in done if xy[k] is not None and refs[(view, k)].get(cls)]
                present = sum(1 for k in done if refs[(view, k)].get(cls))
                out[f"{view}|{method}|{cls}"] = {"present": present, "estimated": len(errs),
                                                 "rmse_m": float(np.sqrt(np.mean(np.square(errs)))) if errs else None,
                                                 "median_m": float(np.median(errs)) if errs else None}
            # clearance
            pxy, fxy = est_xy[(view, method, "person")], est_xy[(view, method, "forklift")]
            ce, pairs, below = [], 0, {"ref": 0, "est": 0, "both": 0, "est_unknown_when_ref_below": 0}
            ref_min, est_min = math.inf, math.inf
            for k in range(n):
                f = spec["forklift"][k]
                c_ref = geometry.clearance(truth["person"][k], PERSON_R, tuple(f[:2]), f[2], DECL.fork_length_m, DECL.fork_width_m)
                ref_min = min(ref_min, c_ref)
                yaw = window_heading(t, fxy, k)
                if pxy[k] is None or fxy[k] is None or yaw is None:
                    if c_ref < D_P:
                        below["ref"] += 1
                        below["est_unknown_when_ref_below"] += 1
                    continue
                pairs += 1
                c = geometry.clearance(pxy[k], PERSON_R, fxy[k], yaw, DECL.fork_length_m, DECL.fork_width_m)
                est_min = min(est_min, c)
                ce.append(c - c_ref)
                below["ref"] += c_ref < D_P
                below["est"] += c < D_P
                below["both"] += (c_ref < D_P) and (c < D_P)
            out[f"{view}|{method}|clearance"] = {"pair_frames": pairs, "rmse_m": float(np.sqrt(np.mean(np.square(ce)))) if ce else None,
                                                 "bias_m": float(np.mean(ce)) if ce else None, "ref_min_m": ref_min,
                                                 "est_min_m": est_min if ce else None, "below_d_p_frames": below}
    # complementary views: person/forklift estimated in at least one view (B-T24)
    for cls in ("person", "forklift"):
        a, b = est_xy[("ceiling", "B-T24", cls)], est_xy[("eye", "B-T24", cls)]
        out[f"either|B-T24|{cls}"] = {"frames": n, "ceiling": sum(x is not None for x in a), "eye": sum(x is not None for x in b),
                                      "either": sum(x is not None or y is not None for x, y in zip(a, b)),
                                      "both": sum(x is not None and y is not None for x, y in zip(a, b))}
    return out, est_xy


def landmark_scores(arm, res, clip, n):
    """Automated landmark candidates: does a thresholded wheel/boot box contain each reference landmark pixel?"""
    ref = json.loads((CLIPS / clip / "reference/landmarks.json").read_text())
    scale = json.loads((CLIPS / clip / "provenance/render_cycles.json").read_text())["resolution_percentage"] / 100
    out = {}
    for group, cls, prefix in (("wheel contact", "wheel", "wheel"), ("foot contact", "boot", "foot")):
        for view in ("ceiling", "eye"):
            tot = inside = 0
            dist_ = []
            for r in ref["rows"]:
                if r["view"] != view or not r["landmark"].startswith(prefix) or not (r["in_image"] and r["clear_of_other_assets"]):
                    continue
                if str(r["frame"]) not in res["detections"][view]:
                    continue
                tot += 1
                u, v = (c * scale for c in r["pixel_blender"])
                boxes = [d["box"] for d in dets(res, arm, view, r["frame"]) if d["cls"] == cls]
                pad = 3
                hit = [b for b in boxes if b[0] - pad <= u <= b[2] + pad and b[1] - pad <= v <= b[3] + pad]
                inside += bool(hit)
                if hit:
                    b = min(hit, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
                    dist_.append(math.dist(((b[0] + b[2]) / 2, b[3] if view == "eye" else (b[1] + b[3]) / 2), (u, v)))
            out[f"{view}|{group}"] = {"inferable_landmark_frames": tot, "covered_by_box": inside,
                                      "median_px_anchor_to_landmark": float(np.median(dist_)) if dist_ else None}
    return out


def e2_scores(arm, res, refs, spec, cal, t, est_xy):
    """Load detection, load height (eye box top/bottom with reference-placed load xy: diagnostic), and worker-under-load
    occupancy with the automated worker position against the reference load rectangle."""
    n = spec["n_frames"]
    out = {}
    lx = [est.load_from_forklift(tuple(f), DECL) for f in spec["forklift"]]
    h_ref = spec["load_underside_m"]
    for view in ("ceiling", "eye"):
        if arm in ("ywx", "gd", "oracle"):
            boxes = boxes_for(arm, res, refs, view, "load", n)
            herr = []
            for k, b in enumerate(boxes):
                if b is None or not refs[(view, k)].get("load"):
                    continue
                o = est.Observation(view, k, t[k], "load", tuple(b), {})
                h = est.load_height_box(cal["cameras"][view], o, lx[k][:2])
                if h is not None:
                    herr.append(h - h_ref[k])
            out[f"{view}|load_height_ref_xy"] = {"estimated": len(herr), "rmse_m": float(np.sqrt(np.mean(np.square(herr)))) if herr else None,
                                                 "bias_m": float(np.mean(herr)) if herr else None}
        for method in ("B-raw", "B-T24"):
            pxy = est_xy[(view, method, "person")]
            cm = {"ref_in": 0, "ref_in_est_in": 0, "ref_in_est_out": 0, "ref_in_unknown": 0, "ref_out_est_in": 0, "ref_out": 0}
            for k in range(n):
                ref_in = est.signed_boundary_distance(spec["person"][k], *lx[k], DECL.load_length_m, DECL.load_width_m) <= 0
                cm["ref_in" if ref_in else "ref_out"] += 1
                if pxy[k] is None:
                    if ref_in:
                        cm["ref_in_unknown"] += 1
                    continue
                e_in = est.signed_boundary_distance(pxy[k], *lx[k], DECL.load_length_m, DECL.load_width_m) <= 0
                if ref_in:
                    cm["ref_in_est_in" if e_in else "ref_in_est_out"] += 1
                elif e_in:
                    cm["ref_out_est_in"] += 1
            out[f"{view}|{method}|worker_in_ref_load_rect"] = cm
    # fully automated load placement needs forklift yaw; record its availability (box path: heading from motion)
    for view in ("ceiling", "eye"):
        fxy = est_xy[(view, "B-T24", "forklift")]
        out[f"{view}|forklift_yaw_available_frames"] = sum(window_heading(t, fxy, k) is not None for k in range(n))
    return out


def timing(res):
    v = [x for xs in res["frame_s"].values() for x in xs]
    return {"mean_frame_s": float(np.mean(v)), "model_load_s": res["model_load_s"]}


def main(clips):
    results = {"script": "research/m1c/p0_evaluate.py", "thresholds": THR, "iou_match": IOU_MATCH, "min_pixels": MIN_PIXELS,
               "d_p_m": D_P, "clips": {}}
    for clip in clips:
        spec = json.loads((CLIPS / clip / "sim/scene_spec.json").read_text())
        cal = json.loads((STAGED / clip / "calibration.json").read_text())
        t = [cal["t_s"][str(k)] for k in range(spec["n_frames"])]
        refs = ref_boxes(clip)
        n = spec["n_frames"]
        c = {"objective": spec["objective"], "kind": spec["kind"], "staged_files_sha256":
             json.loads((STAGED / clip / "staged_manifest.json").read_text())["files_sha256"], "arms": {}}
        for arm in ("s2", "ywx", "gd", "frcnn", "bgs", "oracle"):
            if arm != "oracle" and not (RAW / clip / f"{arm}.json").exists():
                c["arms"][arm] = {"status": "not run"}
                continue
            res = json.loads((RAW / clip / f"{arm}.json").read_text()) if arm != "oracle" else None
            if res is not None:
                res["_cal"] = cal["cameras"]
            a = {}
            if res is not None:
                a["timing"] = timing(res)
                a["frame_stride"] = res.get("frame_stride", 1)
                a["detection"] = detection_scores(arm, res, refs, n)
            if arm == "s2":
                a["tracking"] = {"cprime_registered (in-run)": tracking_scores(res["tracking"]["logs"], refs, n)}
                diag = RAW / clip / "s2_tracking.json"
                if diag.exists():  # p0_track.py: registered re-run and the fuse_score-off diagnostic
                    for name, v in json.loads(diag.read_text()).items():
                        a["tracking"][name] = tracking_scores(v["logs"], refs, n)
            a["measurement"], est_xy = measurement(arm, res, refs, spec, cal, t)
            if arm in ("ywx", "gd"):
                a["landmarks"] = landmark_scores(arm, res, clip, n)
                a["wheel_pose"] = wheel_measurement(arm, res, spec, cal, t, est_xy)
            if spec["objective"] == "E2":
                a["e2"] = e2_scores(arm, res, refs, spec, cal, t, est_xy)
            c["arms"][arm] = a
        results["clips"][clip] = c
    OUT_JSON.write_text(json.dumps(results, indent=1, sort_keys=True, default=lambda x: None if x == math.inf else x))
    print(f"wrote {OUT_JSON}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["E1_1001", "E2_2006"])
