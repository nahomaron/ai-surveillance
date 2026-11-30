# Experiment record — M1c X4: box-consistent shape fit (M) against the frozen box anchor (exploratory synthetic)

**Author:** Claude Code. **Date:** 2026-11-30. **Authority:** D-74. **Protocol:** [`X4_protocol.md`](X4_protocol.md).

**Status.**
- Stage 1: executed.
- Stage 2: code ready; rendering and Grounding DINO runs are held under D-74 (b).

This is exploratory synthetic evidence. Nothing is validated and no criterion is applied. It is self-verification only, with no independent review yet.

**Tables:** [`x4_stage1_report.md`](x4_stage1_report.md), generated from [`x4_stage1_results.json`](x4_stage1_results.json). Per-scene CSV: [`x4_stage1_scenes.csv`](x4_stage1_scenes.csv). Per-frame rows: `out/m1c/x4/stage1_frames.csv.gz` (git-ignored; SHA-256 of the uncompressed rows in the results).

## What was implemented

`src/rq1/measure/model_fit.py` places a declared 3D shape on the floor and solves, by least squares in pixels, for the pose whose projected outline, clipped to the image, has the bounding box of the detected box:
- person: a vertical cylinder, r 0.25 m, h 1.75 m; unknowns x, y;
- forklift: an upright cuboid, 3.03 × 1.13 × 2.10 m; unknowns x, y, yaw, then a refit at the motion heading computed from M's own positions.

**Inputs:** calibration, box and declared shape only. A test pins the signature.

**Unavailable rather than guessed** when:
- there is no box;
- too few informative (non-border) edges remain;
- the solver fails;
- the shape would sit behind the camera;
- the fit violates a physical bound derived from the box's own bottom row.

**Tests:**
- `tests/measure/test_model_fit.py` (15): hand-calculated nadir-camera boxes for the cylinder and cuboid, the clipped-box hand case, truncated round trips, missing and too-few-edge boxes, behind-camera, the anchor-bound hand calculation, and prior direction.
- `tests/measure/test_x4_metrics.py` (5): denominators, pairing, bands and windowed speed.

## Design changes made while looking at Stage 1 / E1_1001 outputs (development, before the method freeze)

1. **Clipped-outline model.** The first version compared the box with the *unclipped* projected box. On X1 seed 1001 the ceiling forklift then had 1.05 m RMSE even at σ = 0. The error came from frames where a corner leaves the image and the neighbouring box edge moves inward by up to about 90 px. A detector box of a truncated object is the clipped silhouette, so M now models exactly that. Edges on the border become one-sided constraints.
2. **Physical consistency bound** (`anchor_bound`). It was added to stop eye-level occlusion runaways (fits 5–23 m off). It is correct, but at eye level it is too loose to bite (tan θ ≈ 6). It mostly matters as a safety bound.
3. **Exact in-image shortcut** in `clipped_box` (speed only; identical outputs).
4. **Screened, not adopted:** robust losses (soft-L1, Cauchy, f_scale 5 px). They shortened the eye-forklift tail (RMSE 3.4 → 0.6 m on a 4-scene probe) but worsened the ceiling person (0.10 → 0.22 m). Choosing a loss per view on development data would be tuning, so M stays plain least squares.

## Stage 1 results (σ = 2 px, 12 scenes, controlled perception inputs; full tables in the report)

**Baseline check.** The baseline arms (B-raw, B-T24, P) reproduce `x1_results.json` in all three conditions.

| Quantity, view | B-T24 | M | P (oracle landmarks) | M vs B-T24 (paired) |
|---|---|---|---|---|
| Worker position, ceiling | 0.598 m (cov. 0.98) | **0.075 m** (0.98) | 0.046 m (0.83) | −88 %, CI of difference [−0.58, −0.47] |
| Forklift position, ceiling | 1.994 m (1.00) | **0.154 m** (1.00) | 0.023 m (0.82) | −92 %, [−2.21, −1.49] |
| Clearance, ceiling | 1.617 m (0.68) | **0.187 m** (0.97) | 0.042 m (0.66) | −93 % on 728 shared pair-frames, [−1.66, −1.34] |
| Worker position, eye | 0.347 m (0.68) | 0.341 m (0.81) | 0.119 m (0.78) | 0 %, [−0.11, +0.10] |
| Forklift position, eye | 0.614 m (0.83) | 1.345 m (0.94) | 0.089 m (0.87) | +68 %, [−0.05, +0.87] |
| Clearance, eye | 0.410 m (0.45) | 1.127 m (0.78) | 0.098 m (0.71) | +110 %, [−0.01, +0.98] |

- **Ceiling.** M meets the provisional 30 % objective by a wide margin on position, clearance and speed:
  - forklift speed 0.725 → 0.240 m/s;
  - worker speed 0.284 → 0.098 m/s.

  It also *raises* coverage: clearance pair-frames go from 0.68 to 0.97, because M needs neither visible wheels nor motion heading. Clearance bias is −0.01 m, against +1.46 m for B-T24, which understated hazards. Per-frame side agreement at 1.0 m and 3.0 m is 0.99 / 0.99, against 0.88 / 0.71. The tail stays: forklift p95 0.28 m, clearance p95 0.44 m. These come from occluded or truncated frames. P (oracle landmarks) is still about 4× better wherever it has coverage.
- **Eye level: negative.** M does not improve the worker and makes the forklift and clearance worse, with heavy tails (forklift p95 2.96 m). Occluded boxes at shallow incidence turn into depth error. The median (0.27 m) is better than B-T24's (0.58 m), but the tail dominates. Eye-level speed from M is worse in every class. **M should not replace B-T24 at eye level.**
- **Calibration error** (tilt +0.5°, height ×1.02). Ceiling M: forklift 0.167 m, worker 0.114 m, clearance 0.305 m. Eye-level results degrade for every arm, as X2 found.
- **Shape prior** (amendment c), ceiling:
  - SmartSpaces prior: forklift 0.171 m, clearance 0.265 m;
  - ×0.85 / ×1.15 dimensions: forklift 0.234 / 0.295 m, clearance 0.344 / 0.326 m;
  - person height 1.60 / 1.90 m: worker 0.107 / 0.078 m.

  Every variant stays below B-T24 by a factor of 5 or more on the ceiling. At eye level, ×1.15 worsens the forklift to 2.11 m.

## Development clip E1_1001 (rendered; already used in P0 and in M's design; not held-out)

Scored on the stride-2 paired frames with the existing P0 Grounding DINO output. No detector was run.
- **Oracle mask boxes, ceiling.** Worker M 0.157 m against B-T24 0.560 m. Forklift M 0.857 m against 1.590 m. The rendered forklift (mast, guard, forks) is not the declared cuboid. That is the matched-model gap Stage 1 cannot show.
- **Eye-level forklift.** M 1.96 m. B-T24 gives 0.81 m on only 9 of 50 frames, because the resolution gate removes the rest.
- **Grounding DINO boxes.** The pooled two-view wheel path W2 (P0) remains the best automated forklift estimate: 0.268 m, clearance 0.329 m, with M ceiling worker positions.
- **Method B on rendered clips is circular.** Simulator-projected wheel pixels through the same calibration give 0.000 m forklift error by construction. Only its coverage is informative. Method B with pixel noise is X1/X2.

## What this establishes and what it does not

- **Established (exploratory synthetic, controlled inputs).** On parametric ceiling views, using all four box edges with a declared shape removes most of the box-anchor error for both classes: about 88–93 % lower RMSE, higher coverage, and robustness to ±15 % shape error. The anchor, not the detector, was the binding error there. At eye level the box carries too little depth information under occlusion, and M is worse than the frozen anchor.
- **Not established.**
  - Performance on held-out rendered scenes (Stage 2).
  - Performance with real detector boxes beyond one development clip.
  - Real-shape mismatch beyond E1_1001, where the ceiling forklift error rose to 0.86 m.
  - Any real-footage or population claim.
  - Any event-level effect (CR-038 open; no event metrics).

## Reproduce

```
PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage1.py
.venv/bin/python research/m1c/x4/x4_stage1_report.py
PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider tests/measure/test_model_fit.py tests/measure/test_x4_metrics.py
```

Stage 1 runtime is about 45–60 min on this 4-core CPU, single process.

**Determinism.** Two runs at `b6b0f16+uncommitted` gave the identical results digest `c1427e31…` and identical per-frame rows. A third run at committed code `bdee7e7` gave the same digest. The committed results file now records `code_commit: bdee7e7`, which fixes the `uncommitted` provenance for this build.
