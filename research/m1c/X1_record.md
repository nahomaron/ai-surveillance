# Experiment record — M1c.1 X1 paired geometry screen (exploratory synthetic)

**Author:** Claude Code (D-67 D10). **Date:** 2026-11-28. **Status:** executed. Exploratory synthetic evidence at the reference-input level. Nothing is validated and no criterion is applied. **Entry point:** `PYTHONPATH=src .venv/bin/python research/m1c/x1_screen.py`. **Outputs:** [`x1_results.json`](x1_results.json) (digest in file) and [`x1_report.md`](x1_report.md). **Code:** `src/rq1/measure/{camera,estimators}.py` and `research/m1c/x1_screen.py`. **Tests:** `tests/measure/test_measure.py` (hand calculations, determinism and allocation refusal).

## Question and hypotheses (plan §3, priorities 1–3)

The screen asks how much of the geometric error comes from the box anchor itself, as opposed to pixel noise, and whether physically defined landmarks, rigid pose from declared dimensions, or a second view reduce E1 position, speed and clearance error and E2 load-height, footprint and occupancy error. It reports coverage alongside every error.

- H1. Observable landmarks reduce clearance and speed error at comparable coverage.
- H2. Pose or a second view reduces E2 elevation and occupancy error where a single view is ambiguous.

## Population and lineage

The population is the allocation-v1 development seeds of generator `rq1-m1c-parametric-v1`: E1 seeds 1001–1012 and E2 seeds 2001–2012, in layout families A (one rack) and B (two-rack aisle). Each scene is one independent group, so there are 12 per objective, and each motion type appears once per family. Each scene has one ceiling camera (6–9 m, looking at the scene centre, f = 800 px) and one eye-level camera (1.6–2.4 m, 10–14 m away, f = 1100 px), both 1920 × 1080. Clips are 10 s at 10 fps (100 frames). That is a deliberate decimation from the plan's 30 fps, made for compute. The E1 motion types are straight approach, crossing, turn, braking, stationary forklift and benign pass. The E2 types are raise, lower, stationary elevated, translating elevated, yaw in place and worker passing under. The reserved seeds (9001–9048, 9101–9148) and layout family C are refused by the generator (test-pinned). No SDG, SmartSpaces or closed-lineage data is used.

## Reference

The reference is the analytic world state from the generator: worker ground position, forklift centre and yaw from integrated speed and yaw-rate profiles, load underside height and footprint rectangle from the declared mast offset, and timestamps. It is computed separately from the estimators. Estimators receive only `Observation` records (view, frame, time, class, visible box and visible landmark pixels) plus calibration and declared class dimensions. Eligibility is fixed from the reference before any method runs: the object is in front of the camera and at least 10 % of its surface samples fall inside the image, ignoring occlusion.

## Methods compared (same pixels, timing, eligibility and reference)

| Arm | E1 | E2 |
|---|---|---|
| B-raw | v1 box bottom-centre to the floor (`geometry.full_camera_to_floor`) | — |
| B-T24 | frozen v2 geometry: T24.2 resolution gate (0.1 m/px), forklift T24.1 (c) shift d = 1.0 m, taper 2.0 m | box: height on the vertical through the expected load centre that projects onto the bottom-centre of the load box |
| L | mean of visible floor landmarks (feet, wheel contacts) | — |
| P | forklift: 2D rigid fit of the declared wheel layout to at least 2 visible contacts. Person: as L | pose: underside rectangle (x, y, yaw, h) from at least 2 visible corners by reprojection least squares |
| V | two views: DLT triangulation of landmarks seen in both, else single-view floor point, then P/L | two_view: triangulated corners seen in both views, with height = mean z and a Kabsch rectangle |

Conditions, applied one at a time: σ = 0 px (geometric ceiling), σ = 2 px Gaussian noise on box edges and landmarks, and σ = 2 px with calibration error (tilt +0.5°, camera height ×1.02). Speed uses the S4 least-squares estimator on a centred 0.5 s window, identically on reference and estimate, with no bridging across missing frames. Clearance uses `geometry.clearance` (person radius 0.30 m, forklift 3.03 × 1.13 m). Yaw comes from P/V where available, otherwise from the fitted heading when speed is at least 0.3 m/s, otherwise it is unavailable. Intervals are a seeded cluster bootstrap over the 12 groups and are descriptive only.

## Results (σ = 2 px, nominal calibration unless stated; full tables in [`x1_report.md`](x1_report.md))

| Quantity | Baseline B-T24 (coverage) | Best single view (coverage) | Two-view V (coverage) |
|---|---|---|---|
| E1 forklift position RMSE, ceiling | 1.994 m (1.00) | P 0.023 m (0.82) | 0.066 m (0.96) |
| E1 forklift position RMSE, eye | 0.614 m (0.83) | P 0.089 m (0.87) | same as above |
| E1 person position RMSE, ceiling / eye | 0.598 m (0.98) / 0.347 m (0.68) | L 0.046 m (0.83) / 0.119 m (0.78) | 0.061 m (0.95) |
| E1 forklift speed RMSE, ceiling / eye | 0.725 / 0.411 m/s | P 0.061 / 0.237 m/s | 0.168 m/s |
| E1 clearance RMSE, ceiling / eye (pair-frame coverage) | 1.617 m (0.68) / 0.410 m (0.45) | P 0.042 m (0.66) / 0.098 m (0.71) | 0.068 m (0.91) |
| E2 load-height RMSE, ceiling / eye | box 3.080 m (0.97) / 0.129 m (0.65) | pose 0.086 m (0.63) / 0.072 m (0.50) | 0.015 m (0.32) |
| E2 footprint IoU (mean), ceiling / eye | box 0.921 / 0.795 | pose 0.933 / 0.575 | 0.965 |
| E2 occupancy: reference / observed lower bound / upper bound | 5.4 s / 1.7–1.8 s / 37.7–72.7 s | 5.4 s / 1.3–1.8 s / 67.2–83.8 s | 5.4 s / 1.9 s / 87.0 s |

Calibration error (tilt +0.5°, height ×1.02) degrades the eye view much more than the ceiling. Forklift P eye goes from 0.089 to 0.491 m and person L eye from 0.119 to 0.500 m, while forklift P ceiling goes only from 0.023 to 0.079 m.

## Findings

1. **The box anchor is the dominant E1 error source in this screen, not pixel noise.** B-raw and B-T24 errors are the same at σ = 0 and σ = 2 px to within 0.02 m. A box bottom edge is not a physical floor contact. The frozen T24 forklift shift corrects much of the bias in the eye view (1.49 → 0.61 m) but increases it under these ceiling geometries (1.64 → 1.99 m). T24 was derived on SDG camera geometry, so its effect depends on the viewpoint. This is a scene-dependence finding and is not comparable with the historical B RMSEs, which come from a different population.
2. **H1 is supported at the reference-input level, with a coverage cost in single views.** Rigid pose from declared wheel layout cuts forklift position, speed and clearance error by more than an order of magnitude. Coverage falls from 1.00 to 0.82 on the ceiling, because at least 2 wheel contacts must be visible. Averaging visible wheels without the layout (L) leaves a 0.4–0.6 m bias. The person feet landmark loses coverage on the ceiling (0.98 → 0.83) because the torso hides the feet from overhead. Two views restore coverage to 0.95–0.96 with errors of 0.06–0.07 m.
3. **Single-view box elevation from the ceiling is unobservable** (3.08 m RMSE). Eye-level box height is usable (0.13 m) only because the eye camera sees the load underside edge. Two-view triangulated corners give 0.015 m but only 0.32 coverage. Single-view corner pose gives 0.07–0.09 m at 0.50–0.63 coverage. **H2 is supported for height. Footprint IoU in the box and pose arms is dominated by the forklift pose** (declared mast offset), so it does not test the load geometry independently.
4. **E2 occupancy duration is observability-limited.** Every method observes about 1.3–2.0 s of 5.4 s of reference occupancy. The unresolved bound is wide (upper 37–87 s) because the worker's feet are hidden under or behind the load. Better geometry does not resolve this. It needs another view of the worker's feet, a body-landmark alternative, or a defined unknown-handling rule (CR-044).
5. **Eye-level geometry is sensitive to calibration error.** At shallow incidence, a 0.5° tilt moves floor points by decimetres. A tested operating restriction for eye-level views would need calibration-error evidence.

## Failed or weak approaches (kept for the record)

- **L forklift (mean of visible wheels):** biased by 0.4–0.6 m because the visible subset is one-sided. It was rejected in favour of P.
- **E2 single-view pose, eye view:** one group (seed 2005, yaw in place) diverged, with a worker-boundary RMSE of 7.0 m against a 0.09 m median overall. The 4-DOF fit from exactly 2 corners is ill-conditioned. It needs at least 3 corners, a prior from the forklift pose, or a residual gate.
- **B-T24 on the ceiling geometry:** worse than B-raw (finding 1).

## Validity limits

- Pixels are simulator-projected with ideal landmark identities and Gaussian noise. These are bounds on geometric error with privileged pixel inputs. They say nothing about detector box quality, landmark detector or annotator error (the plan's blinded manual subset is not yet done), tracking or identity loss.
- The scenes are parametric boxes and cylinders, not rendered footage. Occlusion uses solid ray tests. The person is modelled with a torso box and two foot points. Speeds and dimensions are declared, not sampled from a real fleet.
- 12 groups per objective, so intervals are descriptive. Transition-segment speed support is small (n = 25 windows).
- E2 occupancy and footprint are the plan's proposed quantities, not adopted definitions (CR-044).

## Selection rationale (provisional, for the T-32 architecture rationale)

For the E1 prototype, prioritise a forklift floor-landmark detector (wheel–floor contacts) with rigid layout fitting, and person foot contacts, with the box anchor kept as a fallback and coverage reported separately. Prefer two-view fusion where two calibrated views exist. For E2, triangulate load corners when two views see them. Otherwise fit the single-view corner pose with at least 3 corners or a forklift-pose prior. Report occupancy only with explicit observed and unresolved bounds. The next arms must test these choices with realistic pixel error: blinded manual landmarks on rendered frames and a trained or zero-shot landmark detector. A choice may still end with the baseline retained or the configuration declared inconclusive.
