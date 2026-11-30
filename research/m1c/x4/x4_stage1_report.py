"""Tables for M1c X4 Stage 1 from x4_stage1_results.json (generated; do not edit the .md by hand).

  .venv/bin/python research/m1c/x4/x4_stage1_report.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "x4_stage1_results.json").read_text())
ARMS = ("B-raw", "B-T24", "M", "P")


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}"


def ci(c):
    return "" if not c else f" [{c[0]:.3f}, {c[1]:.3f}]"


def pos_row(cells, key, field="position_m"):
    c = cells.get(key, {}).get(field)
    if not c:
        return "| — | — | — | — | — |"
    return f"| {f(c.get('rmse'))}{ci(c.get('ci95'))} | {f(c.get('median_abs'))} | {f(c.get('p95_abs'))} | {f(c.get('coverage'), 2)} | {c.get('n')} / {c.get('eligible')} |"


def main():
    L = ["# M1c X4 Stage 1 — generated tables", "",
         f"Generated from `x4_stage1_results.json` (digest `{R['digest_sha256'][:12]}…`, code `{R['code_commit']}`). "
         "Exploratory synthetic, reference-input level (controlled perception inputs). Nothing validated; no criterion applied. "
         "Intervals: scene-cluster bootstrap over 12 E1 scenes, descriptive. Errors in metres (speed m/s).", ""]
    L += ["Baseline reproduction against `x1_results.json` (B-raw, B-T24, P position RMSE, every view and class): " +
          ", ".join(f"{c} {'yes' if all(r['x1_baseline_reproduced'].values()) else 'NO'}" for c, r in R["conditions"].items()), ""]
    s2 = R["conditions"]["s2"]["cells"]
    for title, field in (("all reference-eligible frames", "position_m"), ("common frames (B-T24, P and M all estimate)", "position_common_m")):
        L += [f"## Position error, σ = 2 px, {title}", "", "| View | Class | Arm | RMSE [95 % CI] | Median | p95 | Coverage | n / eligible |",
              "|---|---|---|---|---|---|---|---|"]
        for view in ("ceiling", "eye"):
            for cls in ("person", "forklift"):
                for arm in ARMS:
                    L.append(f"| {view} | {cls} | {arm} " + pos_row(s2, f"{arm}|{view}|{cls}", field))
        L.append("")
    L += ["Two-view V (oracle landmarks, X1): " + "; ".join(
        f"{cls} {f(s2[f'V|both|{cls}']['position_m'].get('rmse'))} (coverage {f(s2[f'V|both|{cls}']['position_m'].get('coverage'), 2)})" for cls in ("person", "forklift")), ""]
    L += ["## Paired M vs B-T24 on frames both estimate (σ = 2 px)", "",
          "| View | Quantity | n (groups) | B-T24 RMSE | M RMSE | Change | 95 % CI of the difference (M − B-T24) |", "|---|---|---|---|---|---|---|"]
    for view in ("ceiling", "eye"):
        for q in ("person", "forklift", "clearance"):
            p = R["conditions"]["s2"]["paired"].get(f"M vs B-T24|{view}|{q}")
            if p:
                L.append(f"| {view} | {q} | {p['n']} ({p['groups']}) | {f(p['rmse_a'])} | {f(p['rmse_b'])} | {f(100 * p['rel_change'], 0)} % | {ci(p['ci95_diff']).strip() or '—'} |")
    L.append("")
    L += ["## Clearance, σ = 2 px", "", "| View | Arm | RMSE [95 % CI] | MAE | Bias | p95 | Coverage (pair-frames) | ref < 1 m RMSE (n) | 1–3 m | ≥ 3 m | Side agreement 1.0 m / 3.0 m |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for view in ("ceiling", "eye"):
        for arm in ARMS:
            c = s2.get(f"{arm}|{view}|clearance")
            if not c:
                continue
            a = c["clearance_m"]
            b = list(c["by_reference_band"].values())
            ag = c["threshold_side_agreement"]
            L.append(f"| {view} | {arm} | {f(a.get('rmse'))}{ci(a.get('ci95'))} | {f(a.get('mae'))} | {f(a.get('bias'))} | {f(a.get('p95_abs'))} | {f(a.get('coverage'), 2)} ({a.get('n')}/{a.get('eligible')}) | "
                     + " | ".join(f"{f(x.get('rmse'))} ({x.get('n')})" for x in b) + f" | {f(ag['1.0']['agree'], 2)} / {f(ag['3.0']['agree'], 2)} |")
    L.append("")
    L += ["## Conditions (position and clearance RMSE, coverage in brackets)", "", "| Quantity | View | Arm | σ 0 | σ 2 | σ 2 + calibration error |", "|---|---|---|---|---|---|"]
    for q in ("person", "forklift", "clearance"):
        for view in ("ceiling", "eye"):
            for arm in ("B-T24", "M", "P"):
                vals = []
                for cond in ("s0", "s2", "s2_cal"):
                    c = R["conditions"][cond]["cells"].get(f"{arm}|{view}|{q}")
                    c = c and (c["clearance_m"] if q == "clearance" else c["position_m"])
                    vals.append(f"{f(c.get('rmse'))} ({f(c.get('coverage'), 2)})" if c else "—")
                L.append(f"| {q} | {view} | {arm} | " + " | ".join(vals) + " |")
    L.append("")
    L += ["## Shape-prior check for M (amendment c), σ = 2 px", "",
          "Truth: forklift 3.03 × 1.13 × 2.10 m, person 1.75 m. Each row changes M's declared shape only (and its clearance footprint).", "",
          "| Declared shape | Ceiling person | Ceiling forklift | Ceiling clearance | Eye person | Eye forklift | Eye clearance |", "|---|---|---|---|---|---|---|"]
    variants = sorted({k.split("|")[0] for k in s2 if k.startswith("M")}, key=lambda s: (s != "M", s))
    for v in variants:
        cells = []
        for view in ("ceiling", "eye"):
            for q in ("person", "forklift", "clearance"):
                c = s2.get(f"{v}|{view}|{q}")
                c = c and (c["clearance_m"] if q == "clearance" else c["position_m"])
                cells.append(f"{f(c.get('rmse'))} ({f(c.get('coverage'), 2)})" if c else "—")
        label = "nominal (SDG 3.03 × 1.13, h 1.75)" if v == "M" else v
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    L.append("")
    L += ["## Speed, σ = 2 px (S4 window estimator, unchanged)", "", "| View | Class | Arm | All windows RMSE (n) | Static | Constant | Transition | Moving-gate agreement (0.3 m/s) |",
          "|---|---|---|---|---|---|---|---|"]
    for view in ("ceiling", "eye"):
        for cls in ("person", "forklift"):
            for arm in ("B-T24", "M", "P"):
                c = s2[f"{arm}|{view}|{cls}"]
                sp = c["speed_mps"]
                seg = [c["speed_by_segment"][s] for s in ("static", "constant", "transition")]
                L.append(f"| {view} | {cls} | {arm} | {f(sp.get('rmse'))} ({sp.get('n')}) | " + " | ".join(f"{f(s.get('rmse'))} ({s.get('n')})" for s in seg)
                         + f" | {f(c['moving_gate_agreement']['agree'], 2)} |")
    L.append("")
    (HERE / "x4_stage1_report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
