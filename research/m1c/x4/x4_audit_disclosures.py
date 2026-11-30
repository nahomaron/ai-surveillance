"""Disclosures required by the X4 Stage 1 audit directive (30 Nov 2026). Exploratory synthetic; nothing validated.

  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_audit_disclosures.py   -> research/m1c/x4/x4_audit_disclosures.json

1. X4-04: the numerical effect of the M input adapter (M receives the image extent [0, W] x [0, H] as its clipping
   domain) on the E1_1001 development clip: M run with and without the adapter on identical boxes, every source and view.
2. X4-04: Stage 1 exposure. Stage 1 ran without the adapter and its results are kept as executed. For every Stage 1 box,
   the person fit and the forklift pass-1 fit with and without the adapter: how many change and by how much.
3. X4-01: decomposition of Stage 1's B-T24 clearance coverage on the X1 scenes (all three conditions, both views):
   pair frames lost to a missing position versus to an unavailable motion heading, and what the production S4 yaw
   fallback (fill_yaw carry-forward/backfill, then the circumscribed disc) would give on the same positions. This
   reproduces the Stage 1 B-T24 clearance cells exactly (checked) before decomposing them.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
sys.path.insert(0, str(ROOT / "research/m1c/x4"))
import x1_screen as x  # noqa: E402
import x4_s2_core as core  # noqa: E402
import x4_s2_validate as val  # noqa: E402
import x4_stage2 as s2  # noqa: E402
from rq1.measure import model_fit as mf  # noqa: E402
from rq1.substrate import geometry  # noqa: E402

OUT = ROOT / "research/m1c/x4/x4_audit_disclosures.json"


def adapter_effect() -> dict:
    m, _ = val.load_manifest()
    clip = "E1_1001"
    val.validate_clip(m, clip, s2.default_paths(clip))
    runs = {}
    for mode in ("none", "image_extent_to_m_domain"):
        core.M_INPUT_ADAPTER = mode
        runs[mode] = {(r["source"], r["view"], r["frame"]): r for r in s2.clip_rows(m, clip, s2.default_paths(clip))[0] if r["method"] == "M"}
    core.M_INPUT_ADAPTER = "image_extent_to_m_domain"
    out = {}
    for key in sorted(runs["none"]):
        a, b = runs["none"][key], runs["image_extent_to_m_domain"][key]
        cell = out.setdefault(f"{key[0]}|{key[1]}", {"frames": 0, "estimates_changed": Counter(), "status_changed": Counter(), "position_change_m": {}})
        cell["frames"] += 1
        for cls in ("person", "forklift"):
            if a[f"{cls}_pos_status"] != b[f"{cls}_pos_status"]:
                cell["status_changed"][f"{cls}: {a[cls + '_pos_status']} -> {b[cls + '_pos_status']}"] += 1
            if a[f"{cls}_est_x"] is not None and b[f"{cls}_est_x"] is not None:
                d = math.dist((a[f"{cls}_est_x"], a[f"{cls}_est_y"]), (b[f"{cls}_est_x"], b[f"{cls}_est_y"]))
                if d > 1e-6:
                    cell["estimates_changed"][cls] += 1
                    cell["position_change_m"].setdefault(cls, []).append(d)
    for c in out.values():
        c["estimates_changed"], c["status_changed"] = dict(c["estimates_changed"]), dict(c["status_changed"])
        c["position_change_m"] = {k: {"n": len(v), "median": float(np.median(v)), "max": max(v)} for k, v in c["position_change_m"].items()}
    out["metric_change"] = {}
    for mode in ("none", "image_extent_to_m_domain"):
        rows = list(runs[mode].values())
        for key, cell in core.summarise(rows).items():
            if key.split("|")[3] in ("person_pos", "forklift_pos", "clearance"):
                out["metric_change"].setdefault(key, {})[mode] = {"n": cell["n"], "rmse": cell.get("rmse")}
    return out


def stage1() -> dict:
    scenes = [x.scene("E1", s) for s in range(1001, 1013)]
    border, decomp = {}, {}
    for cond in ("s0", "s2", "s2_cal"):
        rng = np.random.default_rng(x.BOOT_SEED + sum(map(ord, cond)))  # X1 / Stage 1 stream: E1 scenes drawn in order
        b = border.setdefault(cond, {"boxes": 0, "person_fit_change_m": [], "forklift_pass1_change_m": [], "status_changed": 0})
        for sc in scenes:
            obs, cals, elig = x.observe(sc, cond, rng)
            e = x.estimate_e1(obs, cals, range(x.N_FRAMES))
            t = list(sc["t"])
            for (view, cls, k), o in obs.items():
                if o.box_px is None or cls == "load":
                    continue
                b["boxes"] += 1
                cal = cals[view]
                bx = tuple(float(a) for a in o.box_px)
                near = min(bx[0], bx[1], cal["width"] - bx[2], cal["height"] - bx[3]) < 2.0  # elsewhere the two paths are identical
                if not near:
                    continue
                if cls == "person":
                    f0, f1 = mf.fit_person(cal, bx, core.PERSON), mf.fit_person(*core.m_input(cal, bx), core.PERSON)
                    key = "person_fit_change_m"
                else:
                    f0, f1 = mf.fit_forklift(cal, bx, core.FORK), mf.fit_forklift(*core.m_input(cal, bx), core.FORK)
                    key = "forklift_pass1_change_m"
                if (f0 is None) != (f1 is None):
                    b["status_changed"] += 1
                elif f0 is not None:
                    b[key].append(math.hypot(f0.x - f1.x, f0.y - f1.y))
            for view in ("ceiling", "eye"):
                d = decomp.setdefault(f"{cond}|{view}", {"pair_frames": 0, "person_position_unavailable": 0, "forklift_position_unavailable": 0,
                                                          "heading_unavailable": 0, "rect_motion_available": 0, "rect_motion_err": [],
                                                          "s4_available_rectangle": 0, "s4_available_disc": 0, "s4_err": [], "s4_rect_err": [], "s4_disc_err": [],
                                                          "s4_err_on_heading_lost_frames": []})
                fxy = [e[("B-T24", view, "forklift", k)] for k in range(x.N_FRAMES)]
                pxy = [e[("B-T24", view, "person", k)] for k in range(x.N_FRAMES)]
                idx = list(range(x.N_FRAMES))
                tk = {k: t[k] for k in idx}
                rows = {k: fxy[k] for k in idx if obs[(view, "forklift", k)].box_px is not None}
                s4 = core.s4_kinematics(idx, tk, rows, "forklift", support_s=1.0 / x.FPS)
                el = [k for k in idx if elig[(view, "person", k)] and elig[(view, "forklift", k)]]
                for k in el:
                    d["pair_frames"] += 1
                    truth = geometry.clearance(tuple(sc["person"][k]), core.PERSON_R, tuple(sc["fork"][k][:2]), sc["fork"][k][2],
                                               x.DECL.fork_length_m, x.DECL.fork_width_m)
                    if pxy[k] is None:
                        d["person_position_unavailable"] += 1
                        continue
                    if fxy[k] is None:
                        d["forklift_position_unavailable"] += 1
                        continue
                    yaw = s4[k]["yaw_rad"] if k in s4 else None
                    c4, st4 = core.clearance_s4(pxy[k], fxy[k], yaw)
                    d["s4_" + st4] += 1
                    d["s4_err"].append(c4 - truth)
                    d["s4_rect_err" if st4 == "available_rectangle" else "s4_disc_err"].append(c4 - truth)
                    w = x.window_speed(t, fxy, k)
                    if w is None or w.speed < core.HEADING_GATE:
                        d["heading_unavailable"] += 1
                        d["s4_err_on_heading_lost_frames"].append(c4 - truth)
                        continue
                    d["rect_motion_available"] += 1
                    d["rect_motion_err"].append(geometry.clearance(tuple(pxy[k]), core.PERSON_R, tuple(fxy[k]), w.heading,
                                                                   x.DECL.fork_length_m, x.DECL.fork_width_m) - truth)

    def q(v):
        return {"n": len(v), "rmse": core.rmse(v), "bias": float(np.mean(v)) if v else None,
                "p95_abs": float(np.percentile(np.abs(v), 95)) if v else None}
    for b in border.values():
        for k in ("person_fit_change_m", "forklift_pass1_change_m"):
            v = b[k]
            b[k] = {"near_border_fits": len(v), "changed_over_1mm": sum(1 for a in v if a > 1e-3), "max": max(v) if v else None,
                    "median": float(np.median(v)) if v else None}
    s1 = json.loads((ROOT / "research/m1c/x4/x4_stage1_results.json").read_text())["conditions"]
    for key, d in decomp.items():
        cond, view = key.split("|")
        rep = s1[cond]["cells"][f"B-T24|{view}|clearance"]["clearance_m"]
        d["reproduces_stage1_b_t24"] = (d["rect_motion_available"] == rep["n"] and d["pair_frames"] == rep["eligible"]
                                        and abs(core.rmse(d["rect_motion_err"]) - rep["rmse"]) < 1e-9)
        d["stage1_m_coverage"] = s1[cond]["cells"][f"M|{view}|clearance"]["clearance_m"]["coverage"]
        for k in ("rect_motion_err", "s4_err", "s4_rect_err", "s4_disc_err", "s4_err_on_heading_lost_frames"):
            d[k] = q(d[k])
        d["coverage_rect_motion"] = d["rect_motion_available"] / d["pair_frames"]
        d["coverage_position_limit"] = (d["pair_frames"] - d["person_position_unavailable"] - d["forklift_position_unavailable"]) / d["pair_frames"]
    return {"border_boxes": border, "b_t24_clearance_decomposition": decomp}


def main():
    res = {"experiment": "X4 audit disclosures", "status": "exploratory synthetic; nothing validated",
           "m_input_adapter_effect_E1_1001": adapter_effect(), "stage1": stage1()}
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps({k: v for k, v in res["stage1"]["b_t24_clearance_decomposition"].items()}, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
