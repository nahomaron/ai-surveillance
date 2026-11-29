# Experiment record — M1c.1 X2 sensitivity screen (exploratory synthetic)

**Author:** Claude Code (D-67 D10). **Date:** 2026-11-28. **Status:** executed. Exploratory synthetic evidence at the reference-input level. Nothing is validated, no criterion is applied, and X1 and X2 say nothing about automated computer-vision accuracy. **Trigger:** the Research Owner's review of M1c.0 (2026-11-28), items 1 and 3–7, treated as investigation priorities. **Entry point:** `PYTHONPATH=src .venv/bin/python research/m1c/x2_sensitivity.py`, then `x2_report.py`. **Outputs:** [`x2_results.json`](x2_results.json) and the generated tables in [`x2_report.md`](x2_report.md). **Code:** `research/m1c/x2_sensitivity.py`, which reuses the X1 generator, observer and estimators unchanged.

## Design

X2 uses the same population, cameras, observation model, eligibility and noise as X1: E1 seeds 1001–1012 and E2 seeds 2001–2012 (allocation-v1 development, families A and B), at σ = 2 px. Each sub-screen changes one factor against the X1 nominal. The truth side is patched in a context manager (`Truth`), so the estimators keep receiving only the X1 declared dimensions and observations.

| Sub-screen | Owner item | Factor changed |
|---|---|---|
| S1 | 1 | True wheel layout ≠ declared: wheelbase ×0.8–1.2, track ×0.9 and ×1.1, a compact model (1.25 / 0.95 m) and a large model (2.00 / 1.25 m). The body box stays nominal. |
| S2 | 3 | Held calibration: tilt only (0.25°, 0.5°, 1.0°), camera height only (×1.01, ×1.02, ×1.05), and both together (X1 `s2_cal`). |
| S3 | 6 | Frame rate: one 300 fps truth per scene, subsampled to 5, 10 and 30 fps. Speed uses a 0.5 s window. The minimum clearance per scene is compared with the 300 fps reference minimum. |
| S4 | 7 | Speed reference: the error against the fitted reference (the X1 shared estimator) and against the analytic generator speed, plus the fitted reference's own error. |
| S5 | 4 | The true load sits off its declared place on the forks: forward +0.15 m, or lateral +0.10 m. |
| S6 | 5 | Occupancy: the cause of every unresolved reference-occupied frame, and a reachability-tightened upper bound that assumes a worker speed limit of 1.5, 2.0 or 3.0 m/s. |

## Results (tables in [`x2_report.md`](x2_report.md))

1. **Rigid-pose sensitivity to wrong dimensions (item 1).** Single-view ceiling pose barely depends on wheelbase error: 0.023 m nominal against 0.024 m at ×0.8 and ×1.2. The visible wheel pairs are usually symmetric about the centre, so a wheelbase error shifts the fitted centroid little. A track error of ±10 % raises it to 0.061 m. The eye view goes from 0.091 to 0.111 m and two-view from 0.070 to 0.081 m. Other forklift models give 0.08–0.12 m across arms. Clearance RMSE stays at or below 0.111 m in every variant.
   - The compact model's ceiling coverage falls to 0.27 because its narrower wheels sit under the nominal body. This is a construction artifact of keeping the body box nominal, not a property of the method.
   - The rigid-fit residual flags mismatch: the two-view median rises from 0.056 m to 0.16–0.21 m for ±20 % or a different model. Its nominal p95 (0.21 m) overlaps the mismatched medians, so it is a per-clip diagnostic, not a per-frame gate.
   - Implication: declared dimensions need to be per model, but a ±10 % error costs centimetres, not decimetres, at this input level.
2. **Tilt and height errors act independently and differ in size (item 3).**
   - **Tilt dominates on the eye view.** Forklift P error goes from 0.091 to 0.369 m at 0.25° tilt, 0.705 m at 0.5° and 1.327 m at 1.0°. Height error ×1.02 gives 0.266 m and ×1.05 gives 0.625 m.
   - **The ceiling view is about 8× less sensitive.** P error goes to 0.164 m at 1.0° tilt and 0.211 m at ×1.05 height.
   - **Correction to X1 finding 5:** X1's combined condition (tilt 0.5° with height ×1.02) partly cancels, giving 0.485 m against 0.705 m for tilt alone. X1 therefore understated the eye-view tilt sensitivity.
   - B-T24 on the ceiling stays at about 2 m in every condition, because its error is anchor bias rather than calibration.
   - Implication: an eye-level deployment needs tilt known to better than about 0.1° for decimetre floor error. A tested restriction would need calibration-error evidence of that order.
3. **Frame rate (item 6).**
   - Speed RMSE for P ceiling is 0.063, 0.060 and 0.028 m/s at 5, 10 and 30 fps. Two-view gives 0.174, 0.189 and 0.079. The gain at 30 fps comes from more samples in the same 0.5 s window. 5 fps and 10 fps are similar.
   - **Missing the closest approach is a coverage effect, not a sampling effect.** The minimum clearance over estimated pair-frames misses the 300 fps reference minimum by a mean of 0.33–0.49 m in single views and 0.10–0.14 m in two-view, at every frame rate (30 fps: 0.43 m on the eye view). The minimum typically falls in frames where the worker is not estimated.
   - Estimated minimum-clearance error is biased high, which means hazards are understated: P ceiling bias is +0.29 to +0.34 m and P eye +0.32 to +0.44 m. Two-view is nearly unbiased (−0.001 to +0.10 m; RMSE 0.23–0.32 m).
4. **Shared speed estimator (item 7).** On constant segments the fitted reference equals the analytic speed (RMSE 0.000 m/s). On transition segments it differs by 0.021–0.031 m/s RMSE, with a bias of −0.004 to −0.007 m/s. Every estimate's error is within 0.015 m/s whether it is measured against the fitted or the analytic reference. The shared estimator therefore hides at most about 0.03 m/s in transitions, well below the estimate errors (0.035–0.87 m/s). Reports should still state both references for transitions.
5. **E2 footprint independence (item 4).** Mean IoU of the box arm falls when the true load is off its declared place: 0.921 → 0.737 (forward +0.15 m) and 0.804 (lateral +0.10 m) on the ceiling. The corner-based arms are unaffected: ceiling pose 0.936 → 0.931 and 0.914, two-view 0.966 → 0.967 and 0.963. **Confirmed: the box-arm footprint measures forklift pose plus the declared mast offset, not the load.** Only corner-based arms measure the load footprint, and the single-view eye pose arm is poor at 0.51–0.56.
6. **E2 occupancy bounds (item 5).** The 12 scenes hold 54 reference-occupied frames (5.4 s).
   - None is lost to load eligibility.
   - On the ceiling, the worker is the missing quantity: 35 of 54 frames for box and 25 for pose, because the feet are hidden under the load.
   - On the eye view and two-view, the load pose is missing: 27–34 frames, from too few corners.
   - The reachability bound narrows the ceiling-box upper bound from 37.7 s to 15.1 s (at 2.0 m/s), but barely moves the eye arms (72.8 → 62.1 s), whose load pose is unknown on long stretches.
   - Every observed lower bound stays at 1.3–2.0 s of 5.4 s.
   - Implication: what each view lacks is complementary. A cross-view combination, with the load from the ceiling and the worker from the eye view, plus a reachability bound is the next candidate to test. Occupancy reporting still needs the CR-044 unknown-handling rule.

## Validity limits

These are the X1 limits, all still in force: simulator-projected pixels with ideal landmark identities, parametric solids, 12 groups per objective, and descriptive intervals only. In addition:
- S1 keeps the body box nominal.
- S3 uses Euler-integrated truth at 300 fps; the subsampled trajectories are exact samples of it.
- The S6 reachability bound depends on an assumed worker speed limit and is an exploratory estimator, not an adopted definition.
- Landmark feasibility (item 2) cannot be addressed with privileged landmark identities. See the rendered-clip record [`render/R0_record.md`](render/R0_record.md).

## Determinism

The first run was at `c5098b9+uncommitted`. The re-run at committed code `5861623` (results digest `107a2dc5…`) gave an identical payload (`code_commit` and digest excluded).
