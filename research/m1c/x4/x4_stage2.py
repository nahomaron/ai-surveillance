"""M1c X4 Stage 2: B-T24, M, W and oracle-landmark P on rendered E1 clips, with oracle mask boxes and Grounding DINO
boxes on identical frames. Exploratory synthetic evidence (D-74). Nothing validated; no criterion applied.

  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py E1_1001 E1_1014 E1_1016 E1_1021 E1_1023
    -> research/m1c/x4/x4_stage2_results.json, x4_stage2_frames.csv

Prerequisites per clip (P0 tooling, unchanged): rendered clip in out/m1c/render/clips/<clip>; staged RGB-only tree
(p0_stage.py); Grounding DINO raw output out/m1c/p0/raw/<clip>/gd.json (p0_detect.py with P0_GD_STRIDE=2) and the
registered S2 output s2.json. E1_1001 is a development clip (used in P0 and in M's design), reported separately from
the held-out seeds declared in x4_stage2_seeds.json.

Frames: the frames Grounding DINO processed in a view (every 2nd frame) are the paired frame set for every box source
and method, so oracle and automated arms are scored on identical frames. Eligible = the reference object has a visible
mask (>= 30 px, P0 rule) on a paired frame. Speed and motion heading use the S4 estimator on +/-1 paired frame (0.4 s
span, X1's span at 10 fps). Clearance: person radius 0.30 m, declared rectangle 3.03 x 1.13 m, as P0.

Methods
- B-T24: frozen v2 box anchor (estimators.box_t24). Heading from motion.
- M: rq1.measure.model_fit, frozen at the commit adding x4_stage2_seeds.json (two-pass forklift, as Stage 1).
- W (Grounding DINO only): P0 wheel_pose on automated wheel candidates, per view and pooled over both views (W2).
- P (oracle input, Method B): rigid wheel layout from the reference wheel-contact pixels that are in the image and
  clear of other assets (P0's "inferable" rule: a contact under its own tyre or body counts), with identities. Person: mean of such foot pixels. Never an automated result.
Evaluation reads reference/ and sim/; estimators never do.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import p0_evaluate as p0  # noqa: E402
from rq1.measure import estimators as est  # noqa: E402
from rq1.measure import model_fit as mf  # noqa: E402
from rq1.substrate import geometry, kinematics  # noqa: E402

HERE = ROOT / "research/m1c/x4"
DEV_CLIPS = ("E1_1001",)
HEADING_GATE = 0.3
PAIR_STRIDE = 2  # paired frame set: every 2nd frame (E1_1001 was detected at every frame in P0; aligned here)
PERSON_R = 0.30
D_THRESH = (1.0, 3.0)
FORK = mf.ForkliftShape()
PERSON = mf.PersonShape()


def win(t, xy, idx, i, half=1):
    """S4 velocity fit on paired frames idx[i-half .. i+half]; None if any is missing."""
    js = range(i - half, i + half + 1)
    if any(j < 0 or j >= len(idx) or xy[idx[j]] is None for j in js):
        return None
    ks = [idx[j] for j in js]
    return kinematics.fit_velocity([t[k] for k in ks], [xy[k][0] for k in ks], [xy[k][1] for k in ks])


def m_positions(cal, boxes, idx, t):
    person = {k: mf.fit_person(cal, boxes["person"][k], PERSON) for k in idx}
    p1 = {k: mf.fit_forklift(cal, boxes["forklift"][k], FORK) for k in idx}
    xy1 = {k: (f.x, f.y) if f else None for k, f in p1.items()}
    fork, yaw = {}, {}
    for i, k in enumerate(idx):
        fit = p1[k]
        w = win(t, xy1, idx, i)
        if fit is not None and w is not None and w.speed >= HEADING_GATE:
            fit = mf.fit_forklift(cal, boxes["forklift"][k], FORK, yaw=w.heading) or fit
        fork[k] = (fit.x, fit.y) if fit else None
        yaw[k] = fit.yaw if fit else None
    return {k: (f.x, f.y) if f else None for k, f in person.items()}, fork, yaw


def oracle_landmarks(clip, scale):
    ref = json.loads((p0.CLIPS / clip / "reference/landmarks.json").read_text())
    out = {}
    for r in ref["rows"]:
        if r["in_image"] and r["clear_of_other_assets"]:  # P0's "inferable" rule (contacts under a tyre or body count)
            out.setdefault((r["view"], r["frame"]), {})[r["landmark"]] = tuple(c * scale for c in r["pixel_blender"])
    return out


def score(arms, truth, elig, idx, t, spec, view_label, rows_out, clip, source):
    """Position, speed and clearance cells for every arm in one view (or pooled)."""
    cells = {}
    common = {cls: [k for k in idx if elig[cls](k) and all(arms[a][cls][k] is not None for a in arms if a in ("B-T24", "M"))] for cls in ("person", "forklift")}
    for a, d in arms.items():
        for cls in ("person", "forklift"):
            el = [k for k in idx if elig[cls](k)]
            errs = {k: math.dist(d[cls][k], truth[cls][k]) for k in el if d[cls][k] is not None}
            sp = []
            for i, k in enumerate(idx):
                if not elig[cls](k):
                    continue
                e_, r_ = win(t, d[cls], idx, i), win(t, truth[cls], idx, i)
                if e_ is not None and r_ is not None:
                    sp.append(e_.speed - r_.speed)
            cells[f"{a}|{view_label}|{cls}"] = {"eligible": len(el), "pos": errs, "common": common[cls], "speed": sp}
            for k in el:
                v = d[cls][k]
                rows_out.append([clip, source, a, view_label, cls, k, *truth[cls][k], *(v if v is not None else ("", ""))])
        cl = {}
        el = [k for k in idx if elig["person"](k) and elig["forklift"](k)]
        for i, k in enumerate(idx):
            if k not in el or d["person"][k] is None or d["forklift"][k] is None:
                continue
            yw = d["yaw"].get(k)
            if yw is None:
                w = win(t, d["forklift"], idx, i)
                yw = w.heading if w is not None and w.speed >= HEADING_GATE else None
            if yw is None:
                continue
            f = spec["forklift"][k]
            c_ref = geometry.clearance(tuple(spec["person"][k]), PERSON_R, tuple(f[:2]), f[2], p0.DECL.fork_length_m, p0.DECL.fork_width_m)
            c = geometry.clearance(tuple(d["person"][k]), PERSON_R, tuple(d["forklift"][k]), yw, p0.DECL.fork_length_m, p0.DECL.fork_width_m)
            cl[k] = (c, c_ref)
        ref_all = []
        for k in el:
            f = spec["forklift"][k]
            ref_all.append(geometry.clearance(tuple(spec["person"][k]), PERSON_R, tuple(f[:2]), f[2], p0.DECL.fork_length_m, p0.DECL.fork_width_m))
        cells[f"{a}|{view_label}|clearance"] = {"eligible": len(el), "clear": cl, "ref_min_eligible": min(ref_all) if ref_all else None}
    return cells


def clip_results(clip, frames_rows):
    spec = json.loads((p0.CLIPS / clip / "sim/scene_spec.json").read_text())
    cal = json.loads((p0.STAGED / clip / "calibration.json").read_text())
    n = spec["n_frames"]
    t = [cal["t_s"][str(k)] for k in range(n)]
    refs = p0.ref_boxes(clip)
    scale = json.loads((p0.CLIPS / clip / "provenance/render_cycles.json").read_text())["resolution_percentage"] / 100
    gd = json.loads((p0.RAW / clip / "gd.json").read_text())
    gd["_cal"] = cal["cameras"]
    truth = {"person": [tuple(p) for p in spec["person"]], "forklift": [tuple(f[:2]) for f in spec["forklift"]]}
    olm = oracle_landmarks(clip, scale)
    out = {"kind": spec["kind"], "family": spec["family"], "held_out": clip not in DEV_CLIPS, "gd_stride": gd.get("frame_stride", 1), "cells": {}}
    pooled_inputs = {}
    for view in ("ceiling", "eye"):
        c = cal["cameras"][view]
        idx = sorted(int(k) for k in gd["detections"][view] if int(k) % PAIR_STRIDE == 0)
        elig = {cls: (lambda k, cls=cls, view=view: bool(refs[(view, k)].get(cls))) for cls in ("person", "forklift")}
        for source in ("oracle", "gd"):
            boxes = {cls: {k: (p0.boxes_for(source, gd if source == "gd" else None, refs, view, cls, n)[k]) for k in idx} for cls in ("person", "forklift")}
            arms = {}
            bt = {cls: {k: None for k in range(n)} for cls in ("person", "forklift")}
            for cls in ("person", "forklift"):
                for k in idx:
                    b = boxes[cls][k]
                    xy = est.box_t24(c, est.Observation(view, k, t[k], cls, tuple(b) if b is not None else None, {}), p0.DECL)
                    bt[cls][k] = tuple(xy) if xy is not None else None
            arms["B-T24"] = {**bt, "yaw": {}}
            mp, mfk, my = m_positions(c, boxes, idx, t)
            arms["M"] = {"person": {**{k: None for k in range(n)}, **mp}, "forklift": {**{k: None for k in range(n)}, **mfk}, "yaw": my}
            if source == "gd":
                wp = {k: p0.wheel_pose(p0.wheel_floor_points("gd", gd, view, k)) for k in idx}
                arms["W"] = {"person": arms["M"]["person"], "forklift": {**{k: None for k in range(n)}, **{k: (w[0], w[1]) if w else None for k, w in wp.items()}},
                             "yaw": {k: w[2] for k, w in wp.items() if w}}  # W forklift with M person (best automated pairing)
            else:
                pp, pf, py = {}, {}, {}
                for k in idx:
                    lm = olm.get((view, k), {})
                    o = est.Observation(view, k, t[k], "x", None, lm)
                    pts = est.floor_points(c, o)
                    wheels = {a: b for a, b in pts.items() if a.startswith("wheel")}
                    feet = {a: b for a, b in pts.items() if a.startswith("foot")}
                    pose = est.rigid_floor_pose(wheels, est.wheel_model(p0.DECL))
                    pf[k], py[k] = (pose[:2] if pose else None), (pose[2] if pose else None)
                    pp[k] = est.landmark_mean(feet)
                arms["P"] = {"person": {**{k: None for k in range(n)}, **pp}, "forklift": {**{k: None for k in range(n)}, **pf}, "yaw": {k: v for k, v in py.items() if v is not None}}
            pooled_inputs[(view, source)] = (arms, idx, elig)
            out["cells"][source] = out["cells"].get(source, {})
            out["cells"][source].update(score(arms, truth, elig, idx, t, spec, view, frames_rows, clip, source))
    # pooled-view W2 (GD only), as P0, with M person from either view (ceiling first)
    arms_c, idx_c, el_c = pooled_inputs[("ceiling", "gd")]
    arms_e, idx_e, el_e = pooled_inputs[("eye", "gd")]
    idx = sorted(set(idx_c) & set(idx_e))
    pts_pose = {}
    for k in idx:
        pts = []
        for view in ("ceiling", "eye"):
            for q in p0.wheel_floor_points("gd", gd, view, k):
                if all(math.dist(q, r) > p0.DEDUP_M for r in pts):
                    pts.append(q)
        pts_pose[k] = p0.wheel_pose(pts[:p0.MAX_WHEELS])
    person = {k: arms_c["M"]["person"][k] if arms_c["M"]["person"][k] is not None else arms_e["M"]["person"][k] for k in idx}
    w2 = {"W2": {"person": {**{k: None for k in range(n)}, **person}, "forklift": {**{k: None for k in range(n)}, **{k: (w[0], w[1]) if w else None for k, w in pts_pose.items()}},
                 "yaw": {k: w[2] for k, w in pts_pose.items() if w}}}
    elig = {cls: (lambda k, cls=cls: bool(refs[("ceiling", k)].get(cls)) or bool(refs[("eye", k)].get(cls))) for cls in ("person", "forklift")}
    out["cells"]["gd"].update(score(w2, truth, elig, idx, t, spec, "both", frames_rows, clip, "gd"))
    # registered S2 limitation (counts only)
    s2p = p0.RAW / clip / "s2.json"
    if s2p.exists():
        s2 = json.loads(s2p.read_text())
        s2["_cal"] = cal["cameras"]
        out["s2_detection_frames"] = {view: {cls: sum(1 for k in range(n) if p0.best_box(p0.dets(s2, "s2", view, k), cls) is not None and refs[(view, k)].get(cls))
                                             for cls in ("person", "forklift")} for view in ("ceiling", "eye")}
    return out


def rmse(v):
    return math.sqrt(sum(a * a for a in v) / len(v)) if v else None


def describe(vals, eligible):
    if not vals:
        return {"eligible": eligible, "n": 0, "coverage": 0.0 if eligible else None}
    a = np.abs(vals)
    return {"eligible": eligible, "n": len(vals), "coverage": len(vals) / eligible if eligible else None, "rmse": rmse(vals),
            "median_abs": float(np.median(a)), "p95_abs": float(np.percentile(a, 95)), "mae": float(a.mean()), "bias": float(np.mean(vals))}


def summarise(clips_out, held_out_only):
    agg = {}
    for clip, c in clips_out.items():
        if held_out_only and not c["held_out"]:
            continue
        for source, cells in c["cells"].items():
            for key, cell in cells.items():
                a = agg.setdefault(f"{source}|{key}", {"eligible": 0, "vals": [], "common": [], "speed": [], "per_clip": {}, "side": []})
                a["eligible"] += cell["eligible"]
                if key.endswith("clearance"):
                    vals = [g - r for g, r in cell["clear"].values()]
                    a["side"] += [(g < th, r < th, th) for g, r in cell["clear"].values() for th in D_THRESH]
                else:
                    vals = list(cell["pos"].values())
                    a["common"] += [cell["pos"][k] for k in cell["common"] if k in cell["pos"]]
                    a["speed"] += cell["speed"]
                a["vals"] += vals
                a["per_clip"][clip] = {"eligible": cell["eligible"], "n": len(vals), "rmse": rmse(vals)}
    out = {}
    for k, a in agg.items():
        out[k] = {"all": describe(a["vals"], a["eligible"]), "per_clip": a["per_clip"]}
        if a["common"]:
            out[k]["common"] = describe(a["common"], None)
        if a["speed"]:
            out[k]["speed"] = describe(a["speed"], None)
        if a["side"]:
            out[k]["side_agreement"] = {str(th): sum(1 for e, r, t_ in a["side"] if t_ == th and e == r) / sum(1 for *_, t_ in a["side"] if t_ == th) for th in D_THRESH}
    return out


def main(clips):
    rows = []
    res = {"experiment": "M1c X4 Stage 2", "authority": "D-74", "status": "exploratory synthetic; nothing validated",
           "code_commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "seeds_declaration_sha256": hashlib.sha256((HERE / "x4_stage2_seeds.json").read_bytes()).hexdigest(), "clips": {}}
    for clip in clips:
        res["clips"][clip] = clip_results(clip, rows)
        print("done", clip, flush=True)
    res["summary_held_out"] = summarise(res["clips"], True)
    res["summary_all"] = summarise(res["clips"], False)
    for c in res["clips"].values():
        for cells in c["cells"].values():
            for cell in cells.values():
                cell.pop("speed", None)
                if "pos" in cell:
                    cell["pos"] = {str(k): v for k, v in cell["pos"].items()}
                if "clear" in cell:
                    cell["clear"] = {str(k): v for k, v in cell["clear"].items()}
    with (HERE / "x4_stage2_frames.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["clip", "source", "arm", "view", "cls", "frame", "ref_x", "ref_y", "est_x", "est_y"])
        w.writerows([[f"{v:.6f}" if isinstance(v, float) else v for v in r] for r in rows])
    res["digest_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in res.items() if k != "code_commit"}, sort_keys=True, default=float).encode()).hexdigest()
    (HERE / "x4_stage2_results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    print("digest", res["digest_sha256"])


if __name__ == "__main__":
    main(sys.argv[1:] or ["E1_1001"])
