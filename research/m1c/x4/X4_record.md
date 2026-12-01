# Experiment record — M1c X4: box-consistent shape fit (M) against the frozen box anchor (exploratory synthetic)

**Author:** Claude Code. **Date:** 2026-11-30. **Authority:** D-74. **Protocol:** [`X4_protocol.md`](X4_protocol.md).

**Status.**
- Stage 1: executed.
- Stage 2: evaluator corrected after the independent audit (below); rendering and Grounding DINO runs are held until the corrections are independently verified and compute is released.
- **Stage 2 executed (1 Dec 2026, D-75).** Seeds 1014, 1016, 1021 and 1023 were rendered, sealed, staged, detected and evaluated under the approved manifest `d6104bc7…0fe0`. Report: [`X4_stage2_report.md`](X4_stage2_report.md). Results: `stage2/held_out/`.

This is exploratory synthetic evidence. Nothing is validated and no criterion is applied. Codex audited Stage 1 at `b6a0f8c`; the Research Owner accepted its CONDITIONAL GO verdict on 30 Nov 2026. The corrections are recorded in the "Corrections after the independent Stage 1 audit" section below, and the statements in this record are amended where the audit found them overstated.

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

In this table, B-T24 is the X4 rectangular, motion-heading comparator (audit X4-01). P is an oracle-input diagnostic, not an automated or independent accuracy result (X4-06).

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

  Clearance coverage is higher for M (0.97 against 0.68), but **this coverage gain is not a position effect** (audit X4-01, measured in `x4_audit_disclosures.json`). B-T24 already had both positions on 0.974 of the ceiling pair frames. Its 0.68 comes from the X4 comparator's clearance rule, which needs a motion heading: 321 of 1,077 pair frames are lost to it. With the production S4 rule on the same B-T24 positions (yaw carried forward and backfilled, then the circumscribed disc), coverage is 0.974 with RMSE 1.53 m. M's gain is in error, not in coverage. Clearance bias is −0.01 m, against +1.46 m for B-T24, which understated hazards. Per-frame side agreement at 1.0 m and 3.0 m is 0.99 / 0.99, against 0.88 / 0.71. The tail stays: forklift p95 0.28 m, clearance p95 0.44 m. These come from occluded or truncated frames. P (oracle landmarks) is still about 4× better wherever it has coverage.
- **Eye level: negative.** M does not improve the worker and makes the forklift and clearance worse, with heavy tails (forklift p95 2.96 m). Occluded boxes at shallow incidence turn into depth error. The median (0.27 m) is better than B-T24's (0.58 m), but the tail dominates. Eye-level speed from M is worse in every class. **M should not replace B-T24 at eye level.**
- **Calibration error** (tilt +0.5°, height ×1.02). Ceiling M: forklift 0.167 m, worker 0.114 m, clearance 0.305 m. Eye-level results degrade for every arm, as X2 found.
- **Shape prior** (amendment c), ceiling:
  - SmartSpaces prior: forklift 0.171 m, clearance 0.265 m;
  - ×0.85 / ×1.15 dimensions: forklift 0.234 / 0.295 m, clearance 0.344 / 0.326 m;
  - person height 1.60 / 1.90 m: worker 0.107 / 0.078 m.

  **Corrected (audit X4-05).** Not every variant improves on B-T24 fivefold. The worst ceiling case is clearance with the ×0.85 prior: 0.344 m against 1.617 m, a 4.7-fold reduction on each arm's own support (5.8-fold on the 728 shared pair frames). ×1.15 gives 4.96-fold. Every other ceiling variant and quantity improves by more than 5-fold. At eye level, ×1.15 worsens the forklift to 2.11 m.

  What the check does and does not show:
  - Stage 1 is controlled, closely matched synthetic geometry, and M was designed and tuned on it (development-set tuning).
  - The analytic forklift generator is a cuboid that closely matches M's cuboid prior.
  - The worker generator and M's cylinder share nominal dimensions, but differ in shape representation.
  - The check varies dimensions within closely related shape families. Changing the prior also changes the estimated footprint used for clearance.
  - It is **not** evidence of generalisation to real forklift and worker designs.

## Development clip E1_1001 (rendered; already used in P0 and in M's design; not held-out)

Scored on the stride-2 paired frames with the existing P0 Grounding DINO output. No detector was run.
- **Oracle mask boxes, ceiling.** Worker M 0.157 m against B-T24 0.560 m. Forklift M 0.857 m against 1.590 m. The rendered forklift (mast, guard, forks) is not the declared cuboid. That is the matched-model gap Stage 1 cannot show.
- **Eye-level forklift.** M 1.96 m. B-T24 gives 0.81 m on only 9 of 50 frames, because the resolution gate removes the rest.
- **Grounding DINO boxes.** The pooled two-view wheel path W2 (P0) remains the best automated forklift estimate: 0.268 m, clearance 0.329 m, with M ceiling worker positions.
- **Method B on rendered clips is circular.** Simulator-projected wheel pixels through the same calibration give 0.000 m forklift error by construction. Only its coverage is informative. Method B with pixel noise is X1/X2.

## What this establishes and what it does not

- **Established (exploratory synthetic, controlled inputs, closely matched geometry, development-set tuning).** On parametric ceiling views, using all four box edges with a declared shape removes most of the box-anchor position error for both classes: about 88–93 % lower RMSE. The error reduction holds, at a smaller margin (at least 4.7-fold), for ±15 % dimension errors within the same shape families. The higher clearance coverage comes from the clearance yaw rule, not from position (X4-01). The anchor, not the detector, was the binding error there. At eye level the box carries too little depth information under occlusion, and M is worse than the frozen anchor.
- **Not established.**
  - Performance on held-out rendered scenes (Stage 2).
  - Performance with real detector boxes beyond one development clip.
  - Real-shape mismatch beyond E1_1001, where the ceiling forklift error rose to 0.86 m.
  - Any real-footage or population claim.
  - Any event-level effect (CR-038 open; no event metrics).

## Corrections after the independent Stage 1 audit (30 Nov 2026)

Codex audited Stage 1 at `b6a0f8c` and gave a CONDITIONAL GO, which the Research Owner accepted. Stage 1 results and artifacts are kept as executed. Method M is not redesigned, tuned or re-parameterised. The full correction evidence is in [`X4_stage2_preexecution_package.md`](X4_stage2_preexecution_package.md).

- **X4-01, comparator fidelity.** "B-T24" in X4 tables means the **X4 rectangular, motion-heading comparator**. It uses the frozen v2 positions, but its clearance needs a motion heading, which production S4 does not. Stage 2 adds a diagnostic `B-T24-S4` that uses the production yaw fill and circumscribed-disc fallback on the same positions (`SubstrateBuilder._kinematics`). The Stage 1 decomposition above shows that the clearance coverage gain is a heading-rule effect.
- **X4-02, X4-03, X4-04.** These are corrections to the Stage 2 evaluator and the input boundary; see the package.
  - X4-04 changes M's numbers near the image border through an input-boundary conversion; `model_fit.py` itself is unchanged.
  - Stage 1 ran without that conversion. On Stage 1 boxes near the border, about 63 forklift pass-1 fits per condition move by more than 1 mm, by up to 1.27 m. Person fits move by at most 0.01 m. These shifts are not reflected in the Stage 1 tables (`x4_audit_disclosures.json`).
- **X4-05.** The shape-prior statement is corrected above.
- **X4-06, measurand and oracle limits.**
  - The measurand is the nominal footprint clearance: the signed distance from a 0.30 m person disc to the declared 3.03 × 1.13 m rectangle. It is not the physical gap between a worker and every part of a real forklift. The rendered forklift's tines reach 1.20 m beyond the nominal footprint (`blender_build.py`, `fork_tine_*`). Zero nominal-footprint clearance error is therefore not zero physical clearance error.
  - The rendered worker's foot landmarks follow the swinging legs. On E1_1001 they sit up to 0.054 m above the floor (mean 0.027 m over 400 landmark rows), while the oracle foot arm projects them to the floor plane.
  - The oracle landmark arm P is an input and coverage diagnostic only. On rendered clips its forklift error is about 0 by construction: the landmark pixels are simulator projections inverted through the same calibration. This is not independent accuracy evidence.
- **X4-07.** The Stage 2 seeds are four seed-held-out development cases within shared generator and layout families. They share assets, trajectory templates and camera rigs with the development seeds. The scene is the experimental unit. The selection-rule text in `x4_stage2_seeds.json` misdescribes the allocation; it is kept byte-identical and corrected by an erratum in `x4_stage2_manifest.json`.
- **Temporal.** Stage 1 speed and motion heading use 5 samples at 10 Hz over 0.4 s. Stage 2 uses 3 samples at 5 Hz over 0.4 s. Production S4 uses a 0.5 s window that is shifted at run edges. The three are not temporally equivalent.

## Reproduce

```
PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage1.py
.venv/bin/python research/m1c/x4/x4_stage1_report.py
PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider tests/measure/test_model_fit.py tests/measure/test_x4_metrics.py
```

Stage 1 runtime is about 45–60 min on this 4-core CPU, single process.

**Determinism.** Two runs at `b6b0f16+uncommitted` gave the identical results digest `c1427e31…` and identical per-frame rows. A third run at committed code `bdee7e7` gave the same digest. The committed results file now records `code_commit: bdee7e7`, which fixes the `uncommitted` provenance for this build.
