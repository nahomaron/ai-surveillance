"""Markdown tables from research/m1c/x2_results.json (M1c.1 X2). PYTHONPATH=src .venv/bin/python research/m1c/x2_report.py"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}"


def main():
    res = json.loads((ROOT / "research/m1c/x2_results.json").read_text())
    L = [f"# M1c.1 X2 sensitivity screen — generated tables", "",
         f"Exploratory synthetic evidence at the reference-input level. Nothing is validated and no criterion is applied. "
         f"Code `{res['code_commit']}`, results digest `{res['digest_sha256'][:16]}…`. Population: E1 seeds 1001–1012, E2 seeds 2001–2012 "
         f"(allocation-v1 development), σ = 2 px unless stated. Record: [`X2_record.md`](X2_record.md).", ""]
    L += ["## S1 — true wheel layout differs from the declared layout (estimators keep wheelbase 1.60 m, track 1.13 m)", "",
          "| True layout | wheelbase / track (m) | P ceiling RMSE (cov.) | P eye RMSE (cov.) | V RMSE (cov.) | clearance RMSE P ceil / P eye / V | fit residual median / p95, V (m) |",
          "|---|---|---|---|---|---|---|"]
    for name, row in res["S1_dimensions"].items():
        p = [row[k]["forklift_position"] for k in ("P|ceiling", "P|eye", "V|both")]
        L.append(f"| {name} | {f(row['true_wheelbase_m'],2)} / {f(row['true_track_m'],2)} | " + " | ".join(f"{f(x['rmse'])} ({f(x['coverage'],2)})" for x in p)
                 + f" | {' / '.join(f(row[k]['clearance_rmse_m']) for k in ('P|ceiling','P|eye','V|both'))} | {f(row['V|both']['fit_residual_median_m'])} / {f(row['V|both']['fit_residual_p95_m'])} |")
    L += ["", "## S2 — calibration errors applied one at a time (forklift / person position RMSE, m)", "",
          "| Condition | B-T24 ceil | B-T24 eye | P ceil | P eye | L person ceil | L person eye | V forklift | V person |", "|---|---|---|---|---|---|---|---|---|"]
    for name, row in res["S2_calibration"].items():
        L.append(f"| {name} | {f(row['B-T24|ceiling']['forklift']['rmse'])} | {f(row['B-T24|eye']['forklift']['rmse'])} | {f(row['P|ceiling']['forklift']['rmse'])} | "
                 f"{f(row['P|eye']['forklift']['rmse'])} | {f(row['L|ceiling']['person']['rmse'])} | {f(row['L|eye']['person']['rmse'])} | "
                 f"{f(row['V|both']['forklift']['rmse'])} | {f(row['V|both']['person']['rmse'])} |")
    s3 = res["S3_S4_frame_rate_and_speed_reference"]
    L += ["", "## S3/S4 — frame rate and speed reference (forklift speed RMSE, m/s; 0.5 s window)", "",
          "| fps | arm | vs fitted ref: const / transition | vs analytic: const / transition | fitted ref − analytic: const / transition (bias transition) | min-clearance error RMSE (bias) | sampling miss of the minimum, mean / max |",
          "|---|---|---|---|---|---|---|"]
    for fps in ("5fps", "10fps", "30fps"):
        for arm in ("B-T24|ceiling", "P|ceiling", "P|eye", "V|both"):
            a = s3[fps][arm]
            vf, va, rb = a["speed_rmse_vs_fitted_reference"], a["speed_rmse_vs_analytic"], a["fitted_reference_minus_analytic"]
            L.append(f"| {fps[:-3]} | {arm} | {f(vf['constant']['rmse'])} / {f(vf['transition']['rmse'])} (n {vf['transition']['n']}) | {f(va['constant']['rmse'])} / {f(va['transition']['rmse'])} | "
                     f"{f(rb['constant']['rmse'])} / {f(rb['transition']['rmse'])} ({f(rb['transition']['bias'])}) | {f(a['min_clearance_error_m']['rmse'])} ({f(a['min_clearance_error_m']['bias'])}) | "
                     f"{f(a['min_clearance_sampling_miss_m']['mean'])} / {f(a['min_clearance_sampling_miss_m']['max'])} |")
    L += ["", "## S5 — E2 footprint when the load sits off its declared place (mean IoU)", "", "| True placement | " + " | ".join(res["S5_footprint"]["declared_placement"]) + " |",
          "|---|" + "---|" * len(res["S5_footprint"]["declared_placement"])]
    for name, row in res["S5_footprint"].items():
        L.append(f"| {name} | " + " | ".join(f"{f(v['mean_iou'])} (n {v['n']})" for v in row.values()) + " |")
    L += ["", "## S6 — E2 occupancy: causes on reference-occupied frames and bounds (s, 12 scenes)", "",
          "| Arm | ref-occupied frames | load not eligible | load pose missing | person missing | resolved | reference | observed lower | X1 upper | reachability upper, vmax 1.5 / 2.0 / 3.0 m/s |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for key, row in res["S6_occupancy"].items():
        c, b = row["causes_on_reference_occupied_frames"], row["bounds"]
        L.append(f"| {key} | {c['ref_occupied_frames']} | {c['load_not_eligible']} | {c['load_pose_missing']} | {c['person_missing']} | {c['resolved']} | "
                 f"{f(b['vmax_2.0']['reference_s'],1)} | {f(b['vmax_2.0']['observed_lower_s'],1)} | {f(b['vmax_2.0']['x1_upper_s'],1)} | "
                 f"{' / '.join(f(b[k]['reachability_upper_s'],1) for k in ('vmax_1.5','vmax_2.0','vmax_3.0'))} |")
    (ROOT / "research/m1c/x2_report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
