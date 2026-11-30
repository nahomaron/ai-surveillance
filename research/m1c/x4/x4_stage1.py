"""M1c X4 Stage 1: method M (box-consistent shape fit) on the X1 parametric E1 scenes, controlled perception inputs.
Exploratory synthetic evidence at the reference-input level (D-74). Nothing here is validated; no criterion is applied.

  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage1.py
    -> research/m1c/x4/x4_stage1_results.json, x4_stage1_scenes.csv, x4_stage1_report.md
       out/m1c/x4/stage1_frames.csv.gz (per-frame raw rows; git-ignored, digest recorded in the results)

Design (protocol: research/m1c/x4/X4_protocol.md, Stage 1):
  * Population, cameras, pixels, eligibility and reference are X1's, unchanged and imported (E1 seeds 1001-1012, families
    A/B). The RNG stream is X1's, so the baseline arms reproduce x1_results.json exactly (checked at run time).
  * Arms: B-raw, B-T24 (frozen v2), P (simulator-projected wheel/foot landmarks with identities; oracle input, Method B),
    V (two-view P), and M (`rq1.measure.model_fit`) fed the same noisy visible box as B. M is the only new method.
  * M forklift is two-pass: (1) joint (x, y, yaw) fit per frame; (2) heading from M's own pass-1 positions with the S4
    window estimator, and where speed >= 0.3 m/s (X1's heading gate) a refit of (x, y) at that heading. Clearance
    uses M's yaw; B arms use the X1 rule (motion heading, else unavailable), unchanged.
  * Shape-prior check (Owner amendment c), condition s2: forklift declared as SDG nominal 3.03 x 1.13 (the generator's
    truth), SmartSpaces 2.68 x 1.16 (D-34 B.5), and x0.85 / x1.15 on all three dimensions; person height declared 1.60 /
    1.75 / 1.90 m (truth 1.75 m). Each variant changes only M's declared shape and its clearance footprint.
  * Metrics: position RMSE / median / p95 / coverage over the reference-eligible frames; the same on the frames where
    B-T24, P and M all estimate (common frames); clearance RMSE / MAE / signed bias by reference band; per-frame
    threshold-side agreement at the v2 d_pc 1.0 m and d_p 3.0 m (a measurement check, not an event metric; CR-038 open);
    S4 window speed RMSE by segment. Paired scene-cluster bootstrap for M vs B-T24 (descriptive; 12 groups).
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
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
import x1_screen as x  # noqa: E402
from rq1.measure import model_fit as mf  # noqa: E402
from rq1.substrate import geometry  # noqa: E402

HERE = ROOT / "research/m1c/x4"
OUT_JSON = HERE / "x4_stage1_results.json"
OUT_CSV = HERE / "x4_stage1_scenes.csv"
OUT_MD = HERE / "x4_stage1_report.md"
FRAMES_CSV = ROOT / "out/m1c/x4/stage1_frames.csv.gz"
SEEDS = list(range(1001, 1013))
HEADING_GATE = 0.3       # X1's motion-heading gate (m/s), unchanged
THRESHOLDS = (1.0, 3.0)  # v2 d_pc and d_p (research/preregistration/v2_values.py S5_V2), used for side agreement only
BANDS = ((-math.inf, 1.0), (1.0, 3.0), (3.0, math.inf))
PERSON_R_CLEAR = 0.30    # clearance person radius, as X1
BASE_ARMS = ("B-raw", "B-T24", "P")
FORK_PRIORS = {"sdg": (3.03, 1.13, 2.10), "smartspaces": (2.68, 1.16, 2.10), "x0.85": (3.03 * .85, 1.13 * .85, 2.10 * .85),
               "x1.15": (3.03 * 1.15, 1.13 * 1.15, 2.10 * 1.15)}
PERSON_PRIORS = {"h1.60": 1.60, "h1.75": 1.75, "h1.90": 1.90}
NOMINAL = ("sdg", "h1.75")


def variants(condition: str):
    if condition != "s2":
        return [NOMINAL]
    return [("sdg", "h1.75")] + [(f, "h1.75") for f in FORK_PRIORS if f != "sdg"] + [("sdg", p) for p in PERSON_PRIORS if p != "h1.75"]


def vname(v):
    return "M" if v == NOMINAL else f"M[{v[0]},{v[1]}]"


def m_estimates(obs, cals, t, fork_shape, person_shape) -> dict:
    """M positions and forklift yaw per (view, class, frame), from boxes and calibration only."""
    out = {}
    for view in ("ceiling", "eye"):
        cal = cals[view]
        for k in range(x.N_FRAMES):
            f = mf.fit_person(cal, obs[(view, "person", k)].box_px, person_shape)
            out[("person", view, k)] = (f.x, f.y) if f else None
        p1 = [mf.fit_forklift(cal, obs[(view, "forklift", k)].box_px, fork_shape) for k in range(x.N_FRAMES)]
        xy1 = [(f.x, f.y) if f else None for f in p1]
        for k in range(x.N_FRAMES):
            fit = p1[k]
            w = x.window_speed(t, xy1, k)
            if fit is not None and w is not None and w.speed >= HEADING_GATE:
                fit = mf.fit_forklift(cal, obs[(view, "forklift", k)].box_px, fork_shape, yaw=w.heading) or fit
            out[("forklift", view, k)] = (fit.x, fit.y) if fit else None
            out[("yaw", view, k)] = fit.yaw if fit else None
    return out


def band(c):
    return next(i for i, (lo, hi) in enumerate(BANDS) if lo <= c < hi)


def scene_rows(sc, condition, rng) -> tuple[dict, list]:
    obs, cals, elig = x.observe(sc, condition, rng)
    frames = range(x.N_FRAMES)
    t = list(sc["t"])
    e = x.estimate_e1(obs, cals, frames)
    ref = {"person": [tuple(p) for p in sc["person"]], "forklift": [tuple(f[:2]) for f in sc["fork"]]}
    ref_speed = {c: [x.window_speed(t, ref[c], k) for k in frames] for c in ref}
    pos, yaw, dims = {}, {}, {}
    for arm in BASE_ARMS:
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                pos[(arm, view, cls)] = [e[(arm, view, cls, k)] for k in frames]
            yaw[(arm, view)] = [e.get(("P-yaw", view, "forklift", k)) if arm == "P" else None for k in frames]
            dims[(arm, view)] = (x.DECL.fork_length_m, x.DECL.fork_width_m)
    for cls in ("person", "forklift"):
        pos[("V", "both", cls)] = [e[("V", "both", cls, k)] for k in frames]
    yaw[("V", "both")] = [e.get(("V-yaw", "both", "forklift", k)) for k in frames]
    dims[("V", "both")] = (x.DECL.fork_length_m, x.DECL.fork_width_m)
    for v in variants(condition):
        fs = mf.ForkliftShape(*FORK_PRIORS[v[0]])
        ps = mf.PersonShape(height_m=PERSON_PRIORS[v[1]])
        m = m_estimates(obs, cals, t, fs, ps)
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                pos[(vname(v), view, cls)] = [m[(cls, view, k)] for k in frames]
            yaw[(vname(v), view)] = [m[("yaw", view, k)] for k in frames]
            dims[(vname(v), view)] = (fs.length_m, fs.width_m)
    rows, frame_rows = {}, []
    arms = sorted({a for a, _, _ in pos})
    for (arm, view, cls), xy in pos.items():
        el = x.eligible_frames(elig, view, cls)
        common = [k for k in el if all(pos[(a, view, cls)][k] is not None for a in ("B-T24", "P", "M"))] if view != "both" else []
        errs = {k: math.dist(xy[k], ref[cls][k]) for k in el if xy[k] is not None}
        sp = []
        for k in el:
            f = x.window_speed(t, xy, k)
            if f is not None and ref_speed[cls][k] is not None:
                sp.append((f.speed - ref_speed[cls][k].speed, x.segment(sc, cls, k), f.speed >= HEADING_GATE, ref_speed[cls][k].speed >= HEADING_GATE))
        rows[f"{arm}|{view}|{cls}"] = {"eligible": len(el), "pos": errs, "common": common, "speed": sp}
        for k in el:
            frame_rows.append([sc["seed"], condition, arm, view, cls, k, ref[cls][k][0], ref[cls][k][1],
                               None if xy[k] is None else xy[k][0], None if xy[k] is None else xy[k][1]])
    for arm in arms:
        for view in (("both",) if arm == "V" else ("ceiling", "eye")):
            el = sorted(set(x.eligible_frames(elig, view, "person")) & set(x.eligible_frames(elig, view, "forklift")))
            fxy, pxy = pos[(arm, view, "forklift")], pos[(arm, view, "person")]
            cl = {}
            for k in el:
                if pxy[k] is None or fxy[k] is None:
                    continue
                yw = yaw[(arm, view)][k]
                if yw is None:
                    f = x.window_speed(t, fxy, k)
                    yw = f.heading if f is not None and f.speed >= HEADING_GATE else None
                if yw is None:
                    continue
                truth = geometry.clearance(tuple(sc["person"][k]), PERSON_R_CLEAR, tuple(sc["fork"][k][:2]), sc["fork"][k][2],
                                           x.DECL.fork_length_m, x.DECL.fork_width_m)
                got = geometry.clearance(tuple(pxy[k]), PERSON_R_CLEAR, tuple(fxy[k]), yw, *dims[(arm, view)])
                cl[k] = (got, truth)
            rows[f"{arm}|{view}|clearance"] = {"eligible": len(el), "clear": cl}
    return rows, frame_rows


# ------------------------------------------------------------------------------------------------ aggregation

def rmse(v):
    return math.sqrt(sum(a * a for a in v) / len(v)) if v else None


def boot(groups, stat, n=x.BOOT_N, seed=x.BOOT_SEED):
    groups = [g for g in groups if g]
    if len(groups) < 2:
        return None
    rng = np.random.default_rng(seed)
    vals = [stat([v for i in rng.integers(0, len(groups), len(groups)) for v in groups[i]]) for _ in range(n)]
    vals = [v for v in vals if v is not None]
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if vals else None


def describe(groups, eligible):
    flat = [v for g in groups for v in g]
    if not flat:
        return {"eligible": eligible, "n": 0, "coverage": 0.0 if eligible else None, "missing_reason": "no estimate" if eligible else "no eligible frame"}
    a = np.abs(flat)
    return {"eligible": eligible, "n": len(flat), "coverage": len(flat) / eligible if eligible else None, "groups": sum(1 for g in groups if g),
            "rmse": rmse(flat), "ci95": boot(groups, rmse), "median_abs": float(np.median(a)), "p95_abs": float(np.percentile(a, 95)),
            "mae": float(a.mean()), "bias": float(np.mean(flat))}


def paired(per_scene, key_a, key_b, field):
    """Pooled RMSE of arm B minus arm A on the frames both estimate, with a paired scene-cluster bootstrap."""
    pairs = []
    for s in per_scene:
        a, b = s[key_a][field], s[key_b][field]
        ks = sorted(set(a) & set(b))
        if field == "clear":
            pairs.append([(a[k][0] - a[k][1], b[k][0] - b[k][1]) for k in ks])
        else:
            pairs.append([(a[k], b[k]) for k in ks])
    flat = [p for g in pairs for p in g]
    if not flat:
        return None

    def stat(ps):
        ra, rb = rmse([p[0] for p in ps]), rmse([p[1] for p in ps])
        return None if ra is None else rb - ra

    ra, rb = rmse([p[0] for p in flat]), rmse([p[1] for p in flat])
    return {"n": len(flat), "groups": sum(1 for g in pairs if g), "rmse_a": ra, "rmse_b": rb, "diff_b_minus_a": rb - ra,
            "rel_change": (rb - ra) / ra if ra else None, "ci95_diff": boot(pairs, stat)}


def summarise(per_scene: list[dict], condition: str) -> dict:
    res = {}
    for key in per_scene[0]:
        arm, view, q = key.split("|")
        elig = sum(s[key]["eligible"] for s in per_scene)
        if q == "clearance":
            groups = [[g - t for g, t in s[key]["clear"].values()] for s in per_scene]
            cell = {"clearance_m": describe(groups, elig), "by_reference_band": {}, "threshold_side_agreement": {}}
            for i, (lo, hi) in enumerate(BANDS):
                bg = [[g - t for g, t in s[key]["clear"].values() if band(t) == i] for s in per_scene]
                cell["by_reference_band"][f"[{lo},{hi})"] = describe(bg, None)
            for th in THRESHOLDS:
                pr = [(g < th, t < th) for s in per_scene for g, t in s[key]["clear"].values()]
                ref_below = sum(1 for _, r in pr if r)
                cell["threshold_side_agreement"][str(th)] = {
                    "pair_frames": len(pr), "agree": sum(1 for a, r in pr if a == r) / len(pr) if pr else None,
                    "ref_below": ref_below, "ref_below_est_below": sum(1 for a, r in pr if a and r),
                    "ref_above_est_below": sum(1 for a, r in pr if a and not r)}
            res[key] = cell
        else:
            groups = [list(s[key]["pos"].values()) for s in per_scene]
            cell = {"position_m": describe(groups, elig)}
            if view != "both":
                cg = [[s[key]["pos"][k] for k in s[key]["common"]] for s in per_scene]
                cell["position_common_m"] = describe(cg, sum(len(s[key]["common"]) for s in per_scene))
            sp = {}
            for seg in ("static", "constant", "transition"):
                g = [[d for d, sg, _, _ in s[key]["speed"] if sg == seg] for s in per_scene]
                sp[seg] = describe(g, None)
            allsp = [[d for d, _, _, _ in s[key]["speed"]] for s in per_scene]
            mv = [(a, r) for s in per_scene for _, _, a, r in s[key]["speed"]]
            cell["speed_mps"] = describe(allsp, None)
            cell["speed_by_segment"] = sp
            cell["moving_gate_agreement"] = {"windows": len(mv), "agree": sum(1 for a, r in mv if a == r) / len(mv) if mv else None}
            res[key] = cell
    comp = {}
    names = sorted({k.split("|")[0] for k in per_scene[0]} - {"B-T24", "B-raw", "P", "V"})
    for m in names:
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                comp[f"{m} vs B-T24|{view}|{cls}"] = paired(per_scene, f"B-T24|{view}|{cls}", f"{m}|{view}|{cls}", "pos")
            comp[f"{m} vs B-T24|{view}|clearance"] = paired(per_scene, f"B-T24|{view}|clearance", f"{m}|{view}|clearance", "clear")
    return {"cells": res, "paired": comp}


def git_commit():
    try:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src/rq1/measure", "research/m1c"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return head + ("+uncommitted" if dirty else "")
    except OSError:
        return "unknown"


def x1_reproduction(cond_res, condition) -> dict:
    """Baseline arms must equal X1's published values on the same RNG stream (position RMSE; X1 stores 6 decimals)."""
    x1 = json.loads((ROOT / "research/m1c/x1_results.json").read_text())["conditions"][condition]["E1"]
    out = {}
    for arm in ("B-raw", "B-T24", "P"):
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                k = f"{arm}|{view}|{cls}"
                a, b = cond_res["cells"][k]["position_m"].get("rmse"), x1[k]["position_m"]["value"]
                out[k] = (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-6)
    return out


def main():
    results = {"experiment": "M1c X4 Stage 1", "authority": "D-74", "status": "exploratory synthetic, reference-input level; nothing validated",
               "generator": x.GENERATOR, "seeds": SEEDS, "code_commit": git_commit(), "fork_priors": FORK_PRIORS,
               "person_priors": PERSON_PRIORS, "thresholds_side_agreement_m": THRESHOLDS, "conditions": {}}
    frame_buf = io.StringIO()
    wr = csv.writer(frame_buf, lineterminator="\n")
    wr.writerow(["seed", "condition", "arm", "view", "cls", "frame", "ref_x", "ref_y", "est_x", "est_y"])
    scene_csv = [["condition", "seed", "kind", "family", "arm", "view", "quantity", "eligible", "n", "rmse_m"]]
    scenes = [x.scene("E1", s) for s in SEEDS]
    for condition in ("s0", "s2", "s2_cal"):
        rng = np.random.default_rng(x.BOOT_SEED + sum(map(ord, condition)))  # X1's stream: E1 scenes are drawn first
        per_scene = []
        for sc in scenes:
            rows, fr = scene_rows(sc, condition, rng)
            per_scene.append(rows)
            for r in fr:
                wr.writerow([f"{v:.6f}" if isinstance(v, float) else ("" if v is None else v) for v in r])
            for key, cell in rows.items():
                arm, view, q = key.split("|")
                vals = [g - t for g, t in cell["clear"].values()] if q == "clearance" else list(cell["pos"].values())
                scene_csv.append([condition, sc["seed"], sc["kind"], sc["family"], arm, view, q, cell["eligible"], len(vals),
                                  "" if not vals else f"{rmse(vals):.6f}"])
            print(condition, sc["seed"], flush=True)
        res = summarise(per_scene, condition)
        res["x1_baseline_reproduced"] = x1_reproduction(res, condition)
        results["conditions"][condition] = res
    FRAMES_CSV.parent.mkdir(parents=True, exist_ok=True)
    raw = frame_buf.getvalue().encode()
    with gzip.GzipFile(FRAMES_CSV, "wb", mtime=0) as g:
        g.write(raw)
    results["frames_csv"] = {"path": str(FRAMES_CSV.relative_to(ROOT)), "sha256_uncompressed": hashlib.sha256(raw).hexdigest(), "rows": raw.count(b"\n") - 1}
    with OUT_CSV.open("w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(scene_csv)
    results["digest_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in results.items() if k != "code_commit"}, sort_keys=True, default=float).encode()).hexdigest()
    OUT_JSON.write_text(json.dumps(results, indent=1, sort_keys=True, default=float) + "\n")
    print("digest", results["digest_sha256"], "baseline reproduced:",
          {c: all(r["x1_baseline_reproduced"].values()) for c, r in results["conditions"].items()})


if __name__ == "__main__":
    main()
