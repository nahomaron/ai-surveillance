"""M1c X4 Stage 2 evaluator (corrected after the independent X4 Stage 1 audit, 30 Nov 2026; corrections X4-01 to X4-04,
X4-07 and the temporal controls). Exploratory synthetic evidence (D-74). Nothing validated; no criterion applied.

  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py qualification   # E1_1001 only (development clip)
  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py held_out        # the four declared held-out seeds
    -> research/m1c/x4/stage2/<population>/{x4_stage2_results.json, x4_stage2_frames.csv.gz}

The population comes from the frozen execution manifest (`x4_stage2_manifest.json`) by role; no clip list is accepted
on the command line, so an arbitrary clip cannot be evaluated or labelled held-out. Before the population is selected
the manifest must be the approved one (digest pinned in `x4_stage2_approval.json`), the source tree must be clean, and
the code identity, the declared-versus-runtime configuration and the loaded-module closure must hold (execution-gate
correction A). The gate (`x4_s2_validate`) then runs on every clip before any estimate; an undeclared, missing or
inconsistent input stops the run (`X4InputError`).

Frame population: the declared evaluated frames (every 2nd frame, 0..98, 50 per view; t = k / 10 s; 5 Hz), whatever
the detector returned. Each (clip, source, method, view, frame) gives one row (`x4_s2_core` lists the fields' meaning):
- sources: reference_box (render-mask box), detector_matched (top Grounding DINO box only when P0-matched, IoU >= 0.5),
  detector_full (top box whatever its match: the full automated path, misses and wrong detections included);
- eligibility: the object has a visible mask (>= 30 px) in that view and frame (P0 rule); clearance needs both objects;
- availability and the reason when unavailable are recorded per quantity.
The reference-box arm is not an independent physical accuracy measurement: it carries shape mismatch, occlusion and
truncation; the difference between it and the detector arms is not only detector localisation error.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
sys.path.insert(0, str(ROOT / "research/m1c/x4"))
import p0_evaluate as p0  # noqa: E402
import x1_screen as x1  # noqa: E402
import x4_s2_core as core  # noqa: E402
import x4_s2_validate as val  # noqa: E402
from rq1.measure import estimators as est  # noqa: E402

HERE = ROOT / "research/m1c/x4"
win = core.win  # kept for tests/measure/test_x4_metrics.py
POPULATIONS = {"held_out": "held_out_development", "qualification": "development_qualification"}
PAIRS = (("B-T24", "M"), ("B-T24", "B-T24-S4"), ("B-T24-S4", "M"), ("B-T24", "B-raw"))

FIELDS = ["clip", "role", "seed", "family", "kind", "source", "method", "view", "frame", "t_s", "person_id", "forklift_id",
          "person_eligible", "forklift_eligible", "person_box_status", "forklift_box_status", "person_iou", "forklift_iou",
          "person_box", "forklift_box",
          "person_ref_x", "person_ref_y", "person_est_x", "person_est_y", "person_pos_status", "person_pos_err_m",
          "forklift_ref_x", "forklift_ref_y", "forklift_ref_yaw", "forklift_est_x", "forklift_est_y", "forklift_est_yaw",
          "forklift_yaw_source", "forklift_yaw_err_deg", "forklift_pos_status", "forklift_pos_err_m",
          "clearance_ref_m", "clearance_est_m", "clearance_status", "clearance_err_m",
          "person_ref_speed_mps", "person_est_speed_mps", "person_speed_status", "person_speed_err_mps",
          "forklift_ref_speed_mps", "forklift_est_speed_mps", "forklift_speed_status", "forklift_speed_err_mps",
          "forklift_segment",
          "m_person_rms_px", "m_person_edges_used", "m_person_border_edges", "m_person_bound_ratio",
          "m_forklift_rms_px", "m_forklift_edges_used", "m_forklift_border_edges", "m_forklift_bound_ratio", "m_forklift_pass"]


def default_paths(clip: str) -> dict:
    return {"clip": p0.CLIPS / clip, "staged": p0.STAGED / clip, "raw": p0.RAW / clip}


def _dist(a, b):
    return None if a is None or b is None else math.dist(a, b)


def _sub(a, b):
    return None if a is None or b is None else a - b


def _speed_cells(k, i, idx, t, est_xy, ref_xy):
    """X4 window (+/-1 evaluated frame, centred, no bridging) on the estimate and identically on the reference."""
    r = core.win(t, ref_xy, idx, i)
    if est_xy.get(k) is None:
        return None, (r.speed if r else None), "position_unavailable"
    e = core.win(t, est_xy, idx, i)
    if e is None:
        return None, (r.speed if r else None), "window_incomplete"
    return e.speed, r.speed, "available"


def _landmark_estimates(cal, view, idx, t, olm):
    pp, pf, pyaw = {}, {}, {}
    for k in idx:
        pts = est.floor_points(cal, est.Observation(view, k, t[k], "x", None, olm.get((view, k), {})))
        pose = est.rigid_floor_pose({a: b for a, b in pts.items() if a.startswith("wheel")}, est.wheel_model(p0.DECL))
        feet = est.landmark_mean({a: b for a, b in pts.items() if a.startswith("foot")})
        pp[k] = (tuple(feet), "estimated") if feet is not None else (None, "landmarks_unavailable")
        pf[k] = ((pose[0], pose[1]), "estimated") if pose else (None, "landmarks_unavailable")
        if pose:
            pyaw[k] = pose[2]
    return {"pos": {"person": pp, "forklift": pf}, "yaw": pyaw, "yaw_src": {k: "landmark_layout" for k in pyaw}, "m": {}}


def view_rows(clip, e, spec, cal, t, idx, refs, gd, seg, view, olm) -> tuple[list, dict]:
    """All rows of one clip and view, every source and method. Returns rows and the detector-full inputs for W2."""
    truth = {"person": {k: tuple(spec["person"][k]) for k in idx}, "forklift": {k: tuple(spec["forklift"][k][:2]) for k in idx}}
    ref_yaw = {k: spec["forklift"][k][2] for k in idx}
    ref_cl = {k: core.ref_clearance(spec, k) for k in idx}
    s4_ref = {cls: core.s4_kinematics(idx, t, truth[cls], cls) for cls in ("person", "forklift")}
    rec = {k: core.detector_record(gd, view, k) for k in idx}
    top = {cls: {k: core.top_box(rec[k][1], cal, view, k, cls) if rec[k][0] == "ok" else None for k in idx} for cls in ("person", "forklift")}
    rows, w_inputs = [], {}
    base = {"clip": clip, "role": e["role"], "seed": e["seed"], "family": e["family"], "kind": e["kind"], "view": view,
            "person_id": "person", "forklift_id": "forklift"}
    for source in core.SOURCES:
        boxes, bstat, biou = {}, {}, {}
        for cls in ("person", "forklift"):
            boxes[cls], bstat[cls], biou[cls] = {}, {}, {}
            for k in idx:
                ref = refs[(view, k)].get(cls)
                rb = ref[0] if ref else None
                if source == "reference_box":
                    st, v = ("reference" if rb is not None else "unobservable"), None
                else:
                    st, v = core.box_status(rec[k][0], top[cls][k], rb)
                bstat[cls][k], biou[cls][k] = st, v
                boxes[cls][k] = core.source_box(source, st, top[cls][k], rb)
        elig = {cls: {k: bool(refs[(view, k)].get(cls)) for k in idx} for cls in ("person", "forklift")}
        methods = {}
        for name, fn in (("B-T24", core.b_t24), ("B-raw", core.b_raw)):
            pos = {cls: {k: fn(cal, boxes[cls][k], cls, view, k, t[k]) for k in idx} for cls in ("person", "forklift")}
            methods[name] = {"pos": pos, "yaw": {}, "yaw_src": {}, "m": {}}
        bt = methods["B-T24"]["pos"]
        s4 = {cls: core.s4_kinematics(idx, t, {k: bt[cls][k][0] for k in idx if boxes[cls][k] is not None}, cls) for cls in ("person", "forklift")}
        methods["B-T24-S4"] = {"pos": bt, "yaw": {k: s4["forklift"][k]["yaw_rad"] for k in s4["forklift"]},
                               "yaw_src": {k: s4["forklift"][k]["yaw_source"] for k in s4["forklift"]}, "m": {}, "s4": s4}
        mp = {k: core.m_person(cal, boxes["person"][k]) for k in idx}
        mfk = core.m_forklift(cal, boxes["forklift"], idx, t)
        methods["M"] = {"pos": {"person": {k: mp[k][:2] for k in idx}, "forklift": {k: (mfk[k][0], mfk[k][2]) for k in idx}},
                        "yaw": {k: mfk[k][1] for k in idx}, "yaw_src": {k: ("m_" + mfk[k][3]) if mfk[k][3] else None for k in idx},
                        "m": {k: (mp[k][2], mfk[k][4], mfk[k][3]) for k in idx}}
        if source == "detector_full":
            wp = {k: p0.wheel_pose(p0.wheel_floor_points("gd", {"detections": {view: {str(k): rec[k][1]}}, "_cal": {view: cal}}, view, k))
                  if rec[k][0] == "ok" else None for k in idx}
            methods["W"] = {"pos": {"person": methods["M"]["pos"]["person"],
                                    "forklift": {k: ((wp[k][0], wp[k][1]), "estimated") if wp[k] else (None, "wheel_layout_unavailable") for k in idx}},
                            "yaw": {k: wp[k][2] for k in idx if wp[k]}, "yaw_src": {k: "wheel_layout" for k in idx if wp[k]}, "m": {}}
            w_inputs = {"rec": rec, "m_person": methods["M"]["pos"]["person"]}
        if source == "reference_box":
            methods["P"] = _landmark_estimates(cal, view, idx, t, olm)
        for name, d in methods.items():
            est_xy = {cls: {k: d["pos"][cls][k][0] for k in idx} for cls in ("person", "forklift")}
            for i, k in enumerate(idx):
                r = {f: None for f in FIELDS}
                r.update(base, source=source, method=name, frame=k, t_s=t[k], forklift_segment=seg[k], forklift_ref_yaw=ref_yaw[k])
                for cls in ("person", "forklift"):
                    xy, st = d["pos"][cls][k]
                    r[f"{cls}_eligible"] = elig[cls][k]
                    r[f"{cls}_box_status"], r[f"{cls}_iou"] = bstat[cls][k], biou[cls][k]
                    b = boxes[cls][k]
                    r[f"{cls}_box"] = None if b is None else " ".join(f"{v:.3f}" for v in b)
                    r[f"{cls}_ref_x"], r[f"{cls}_ref_y"] = truth[cls][k]
                    r[f"{cls}_est_x"], r[f"{cls}_est_y"] = (xy if xy is not None else (None, None))
                    r[f"{cls}_pos_status"], r[f"{cls}_pos_err_m"] = st, _dist(xy, truth[cls][k])
                    if name == "B-T24-S4":
                        srow, rs = d["s4"][cls].get(k), s4_ref[cls][k]["speed_mps"]
                        if xy is None:
                            sp, sst = None, "position_unavailable"
                        elif srow is None or srow["speed_mps"] is None:
                            sp, sst = None, "s4_window_insufficient"
                        else:
                            sp, sst = srow["speed_mps"], "available"
                    else:
                        sp, rs, sst = _speed_cells(k, i, idx, t, est_xy[cls], truth[cls])
                    r[f"{cls}_ref_speed_mps"], r[f"{cls}_est_speed_mps"], r[f"{cls}_speed_status"] = rs, sp, sst
                    r[f"{cls}_speed_err_mps"] = _sub(sp, rs)
                pxy, fxy = est_xy["person"][k], est_xy["forklift"][k]
                yaw = d["yaw"].get(k)
                if name == "B-T24-S4":
                    c, cst = core.clearance_s4(pxy, fxy, yaw)
                    ysrc = d["yaw_src"].get(k) if fxy is not None else None
                else:
                    motion = core.win(t, est_xy["forklift"], idx, i) if yaw is None else None
                    c, cst, ysrc = core.clearance_rect_motion(pxy, fxy, yaw, motion)
                    if ysrc == "method_yaw":
                        ysrc = d["yaw_src"].get(k)
                    elif ysrc == "motion_heading":
                        yaw = motion.heading
                r["forklift_est_yaw"] = yaw if (fxy is not None and ysrc is not None) else None
                r["forklift_yaw_source"] = ysrc
                r["forklift_yaw_err_deg"] = core.yaw_error_deg(r["forklift_est_yaw"], ref_yaw[k])
                r["clearance_ref_m"], r["clearance_est_m"], r["clearance_status"] = ref_cl[k], c, cst
                r["clearance_err_m"] = _sub(c, ref_cl[k])
                md = d["m"].get(k)
                for cls, j in (("person", 0), ("forklift", 1)):
                    dd = md[j] if md else {}
                    r[f"m_{cls}_rms_px"], r[f"m_{cls}_edges_used"] = dd.get("rms_px"), dd.get("edges_used")
                    r[f"m_{cls}_border_edges"], r[f"m_{cls}_bound_ratio"] = dd.get("border_edges"), dd.get("bound_ratio")
                r["m_forklift_pass"] = md[2] if md else None
                rows.append(r)
    return rows, w_inputs


def w2_rows(clip, e, spec, cals, t, idx, refs, seg, w_in) -> list:
    """W2: wheel candidates pooled over both views (ceiling first), detector_full source, with M person (ceiling first)."""
    truth = {"person": {k: tuple(spec["person"][k]) for k in idx}, "forklift": {k: tuple(spec["forklift"][k][:2]) for k in idx}}
    res = {"detections": {v: {str(k): w_in[v]["rec"][k][1] for k in idx if w_in[v]["rec"][k][0] == "ok"} for v in ("ceiling", "eye")},
           "_cal": cals}
    pose, person = {}, {}
    for k in idx:
        pts = []
        for view in ("ceiling", "eye"):
            if str(k) in res["detections"][view]:
                for q in p0.wheel_floor_points("gd", res, view, k):
                    if all(math.dist(q, r_) > p0.DEDUP_M for r_ in pts):
                        pts.append(q)
        pose[k] = p0.wheel_pose(pts[:p0.MAX_WHEELS])
        a, b = w_in["ceiling"]["m_person"][k], w_in["eye"]["m_person"][k]
        person[k] = a if a[0] is not None else b
    est_xy = {"person": {k: person[k][0] for k in idx}, "forklift": {k: (pose[k][0], pose[k][1]) if pose[k] else None for k in idx}}
    rows = []
    for i, k in enumerate(idx):
        r = {f: None for f in FIELDS}
        r.update(clip=clip, role=e["role"], seed=e["seed"], family=e["family"], kind=e["kind"], source="detector_full", method="W2",
                 view="both", frame=k, t_s=t[k], person_id="person", forklift_id="forklift", forklift_segment=seg[k],
                 forklift_ref_yaw=spec["forklift"][k][2])
        for cls in ("person", "forklift"):
            xy = est_xy[cls][k]
            st = person[k][1] if cls == "person" else ("estimated" if pose[k] else "wheel_layout_unavailable")
            r[f"{cls}_eligible"] = bool(refs[("ceiling", k)].get(cls)) or bool(refs[("eye", k)].get(cls))
            r[f"{cls}_ref_x"], r[f"{cls}_ref_y"] = truth[cls][k]
            r[f"{cls}_est_x"], r[f"{cls}_est_y"] = xy if xy is not None else (None, None)
            r[f"{cls}_pos_status"], r[f"{cls}_pos_err_m"] = st, _dist(xy, truth[cls][k])
            sp, rs, sst = _speed_cells(k, i, idx, t, est_xy[cls], truth[cls])
            r[f"{cls}_ref_speed_mps"], r[f"{cls}_est_speed_mps"], r[f"{cls}_speed_status"], r[f"{cls}_speed_err_mps"] = rs, sp, sst, _sub(sp, rs)
        yaw = pose[k][2] if pose[k] else None
        c, cst, _ = core.clearance_rect_motion(est_xy["person"][k], est_xy["forklift"][k], yaw, None)
        r["forklift_est_yaw"], r["forklift_yaw_source"] = yaw, ("wheel_layout" if yaw is not None else None)
        r["forklift_yaw_err_deg"] = core.yaw_error_deg(yaw, spec["forklift"][k][2])
        r["clearance_ref_m"], r["clearance_est_m"], r["clearance_status"] = core.ref_clearance(spec, k), c, cst
        r["clearance_err_m"] = _sub(c, r["clearance_ref_m"])
        rows.append(r)
    return rows


def oracle_landmarks(clip_dir: Path, scale: float) -> dict:
    ref = json.loads((Path(clip_dir) / "reference/landmarks.json").read_text())
    out = {}
    for r in ref["rows"]:
        if r["in_image"] and r["clear_of_other_assets"]:  # P0's "inferable" rule
            out.setdefault((r["view"], r["frame"]), {})[r["landmark"]] = tuple(c * scale for c in r["pixel_blender"])
    return out


def clip_rows(m: dict, clip: str, paths: dict) -> tuple[list, dict]:
    e = val.clip_entry(m, clip)
    idx = val.expected_frames(m)
    spec = json.loads((Path(paths["clip"]) / "sim/scene_spec.json").read_text())
    cal = json.loads((Path(paths["staged"]) / "calibration.json").read_text())
    t = {k: cal["t_s"][str(k)] for k in range(spec["n_frames"])}
    gd = json.loads((Path(paths["raw"]) / "gd.json").read_text())
    refs = core.ref_boxes(paths["clip"], m["timeline"]["views"], idx)
    gen = x1.scene("E1", e["seed"])
    seg = {k: core.segment(list(gen["fork_speed"]), k) for k in idx}
    olm = oracle_landmarks(paths["clip"], m["renderer"]["resolution_percentage"] / 100)
    rows, w_in = [], {}
    for view in m["timeline"]["views"]:
        r, w_in[view] = view_rows(clip, e, spec, cal["cameras"][view], t, idx, refs, gd, seg, view, olm)
        rows += r
    rows += w2_rows(clip, e, spec, cal["cameras"], t, idx, refs, seg, w_in)
    extra = {}
    s2p = Path(paths["raw"]) / "s2.json"
    if m["s2"]["required"]:  # registered YOLO-World S2 path, P0 thresholds: frames whose top box is P0-matched
        s2 = json.loads(s2p.read_text())
        extra["s2_matched_frames"] = {}
        for view in m["timeline"]["views"]:
            for cls in ("person", "forklift"):
                el = [k for k in idx if refs[(view, k)].get(cls)]
                hit = 0
                for k in el:
                    c = cal["cameras"][view]
                    st, recs = val.s2_record(s2, view, k, m["s2"], c["width"], c["height"])
                    if st != "ok":  # the gate has already required every record; never read a bad one as empty or filtered
                        raise val.X4InputError(f"[{clip}] S2 detector record {st}: {view} frame {k}: {recs}")
                    one = {"detections": {view: {str(k): recs}}, "_cal": cal["cameras"]}
                    b = p0.best_box(p0.dets(one, "s2", view, k), cls)
                    hit += b is not None and p0.iou(b, refs[(view, k)][cls][0]) >= core.IOU_MATCH
                extra["s2_matched_frames"][f"{view}|{cls}"] = {"eligible": len(el), "top_box_matched": hit}
    return rows, extra


def frame_accounting(rows: list) -> dict:
    """Per clip, source, view and class: box status over every declared frame (eligible or not), from the B-T24 rows."""
    out = {}
    for r in rows:
        if r["method"] != "B-T24":
            continue
        for cls in ("person", "forklift"):
            c = out.setdefault(f"{r['clip']}|{r['source']}|{r['view']}|{cls}", Counter())
            c[f"{'eligible' if r[cls + '_eligible'] else 'not_eligible'}:{r[cls + '_box_status']}"] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(out.items())}


def availability_decomposition(rows: list) -> dict:
    """X4-01: per source, method and view, the clearance outcome on eligible pair frames, the yaw used, and position losses."""
    out = {}
    for r in rows:
        d = out.setdefault(f"{r['source']}|{r['method']}|{r['view']}",
                           {"clearance": Counter(), "person_pos": Counter(), "forklift_pos": Counter(), "clearance_yaw_source": Counter()})
        if r["person_eligible"] and r["forklift_eligible"]:
            d["clearance"][r["clearance_status"]] += 1
            if str(r["clearance_status"]).startswith("available"):
                d["clearance_yaw_source"][str(r["forklift_yaw_source"])] += 1
        for cls in ("person", "forklift"):
            if r[f"{cls}_eligible"]:
                d[f"{cls}_pos"][r[f"{cls}_pos_status"]] += 1
    return {k: {q: dict(sorted(c.items())) for q, c in v.items()} for k, v in sorted(out.items())}


def m_diagnostics(rows: list) -> dict:
    """X4-04: method M residual, border truncation, physical bound, pass and failure status, by source, view and class;
    forklift status by motion segment, yaw error. Descriptive: no residual threshold or acceptance rule is applied."""
    import numpy as np

    def q(v):
        return None if not v else {"n": len(v), "median": float(np.median(v)), "p95": float(np.percentile(v, 95)), "max": float(np.max(v))}
    acc = {}
    for r in rows:
        if r["method"] != "M":
            continue
        for cls in ("person", "forklift"):
            if not r[f"{cls}_eligible"]:
                continue
            d = acc.setdefault(f"{r['source']}|{r['view']}|{cls}", {"status": Counter(), "border": Counter(), "rms": [], "bound": [], "pass": Counter(),
                                                                     "err_border": {}, "seg": {}, "yaw": []})
            d["status"][r[f"{cls}_pos_status"]] += 1
            if r[f"m_{cls}_border_edges"] is not None:
                d["border"][str(r[f"m_{cls}_border_edges"])] += 1
            if r[f"m_{cls}_rms_px"] is not None:
                d["rms"].append(r[f"m_{cls}_rms_px"])
            if r[f"m_{cls}_bound_ratio"] is not None:
                d["bound"].append(r[f"m_{cls}_bound_ratio"])
            if r[f"{cls}_pos_err_m"] is not None:
                d["err_border"].setdefault(str(r[f"m_{cls}_border_edges"]), []).append(r[f"{cls}_pos_err_m"])
            if cls == "forklift":
                d["pass"][str(r["m_forklift_pass"])] += 1
                d["seg"].setdefault(r["forklift_segment"], Counter())[r["forklift_pos_status"]] += 1
                if r["forklift_yaw_err_deg"] is not None:
                    d["yaw"].append(r["forklift_yaw_err_deg"])
    return {k: {"status": dict(sorted(d["status"].items())), "border_edges": dict(sorted(d["border"].items())), "rms_px": q(d["rms"]),
                "bound_ratio": q(d["bound"]), "pass": dict(sorted(d["pass"].items())),
                "pos_err_by_border_edges": {b: {"n": len(v), "rmse": core.rmse(v)} for b, v in sorted(d["err_border"].items())},
                "forklift_status_by_segment": {s: dict(sorted(c.items())) for s, c in sorted(d["seg"].items())},
                "yaw_err_deg": q(d["yaw"]), "yaw_err_over_45deg": sum(1 for v in d["yaw"] if v > 45) if d["yaw"] else None}
            for k, d in sorted(acc.items())}


def git_state() -> dict:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "research/m1c", ":(exclude)research/m1c/x4/stage2"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()  # the evaluator's own output folder is excluded
    return {"commit": head, "worktree_clean_for_src_and_research_m1c": not dirty}


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float):  # includes numpy float64
        return repr(float(v))
    return str(v)


def run(population: str, out_dir: Path | None = None, paths_of=default_paths, manifest_path: Path = val.MANIFEST,
        approval_path: Path = val.APPROVAL, require_clean: bool = True) -> dict:
    """`require_clean=False` exists for disposable-fixture tests only; the CLI always requires a clean tree."""
    role = POPULATIONS[population]
    m, msha = val.load_manifest(manifest_path)
    val.check_manifest_pin(msha, approval_path)  # before anything is selected, rendered, detected or evaluated
    if require_clean:
        val.check_clean_source()
    code = val.check_code_identity(m)
    val.check_loaded_modules(m)
    clips = [c["clip"] for c in m["population"]["clips"] if c["role"] == role]
    reports = {c: val.validate_clip(m, c, paths_of(c)) for c in clips}  # every clip is gated before any estimate
    rows, extra = [], {}
    for c in clips:
        r, extra[c] = clip_rows(m, c, paths_of(c))
        rows += r
        print("done", c, flush=True)
    res = {"experiment": "M1c X4 Stage 2", "authority": "D-74; Owner directive on the X4 Stage 1 audit (30 Nov 2026)",
           "status": "exploratory synthetic; nothing validated; no criterion applied", "population": population, "role": role,
           "clips": clips, "manifest_sha256": msha, "code_sha256": code, "git": git_state(), "input_validation": reports,
           "frame_accounting": frame_accounting(rows), "availability": availability_decomposition(rows),
           "m_diagnostics": m_diagnostics(rows), "metrics": core.summarise(rows),
           "paired": {f"{a} vs {b}": core.paired(rows, a, b) for a, b in PAIRS}, "registered_s2": extra,
           "s4_diagnostic_differences": list(core.S4_DIAGNOSTIC_DIFFERENCES)}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for r in sorted(rows, key=lambda r: (r["clip"], r["source"], r["method"], r["view"], r["frame"])):
        w.writerow([fmt(r.get(f)) for f in FIELDS])
    raw = buf.getvalue().encode()
    res["loaded_modules"] = val.check_loaded_modules(m)  # nothing outside the frozen identity was imported during the run
    res["frames_csv"] = {"file": "x4_stage2_frames.csv.gz", "rows": len(rows), "sha256_uncompressed": hashlib.sha256(raw).hexdigest()}
    res["digest_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in res.items() if k != "git"}, sort_keys=True, default=float).encode()).hexdigest()
    out_dir = Path(out_dir or HERE / "stage2" / population)
    out_dir.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(out_dir / "x4_stage2_frames.csv.gz", "wb", mtime=0) as g:
        g.write(raw)
    (out_dir / "x4_stage2_results.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    print("digest", res["digest_sha256"])
    return res


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in POPULATIONS:
        sys.exit(f"usage: x4_stage2.py {{{'|'.join(POPULATIONS)}}}  (clips come from the execution manifest only)")
    run(sys.argv[1])
