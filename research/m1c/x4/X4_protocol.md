# M1c X4 — protocol: box-consistent shape fit (method M) against the frozen box anchor

**Author:** Claude Code. **Date:** 2026-11-30. **Authority:** D-74 (bounded exception to the D-72 §2 workstream A pause), with Owner amendments (a)–(f). **Status:** exploratory synthetic. Nothing here is validated, and no criterion is applied. **Scope:** E1 only (no E2 work under D-74).

## 1. Question

P0 found the box anchor to be the dominant E1 position error even with a perfect detector: oracle mask box with B-T24 gave 1.59 m forklift RMSE and 0.56 m person RMSE from the ceiling. The anchor uses one point of the box, the bottom-centre, and discards the other three edges. Wheel landmarks (P, W) fix the forklift, but only when two or more wheel contacts are detected. Worker ground contact from the ceiling has no fix: feet are never visible from overhead (R0), and boot detection failed (P0).

**Question.** Does fitting the declared 3D shape to the *whole* box, using the calibration, reduce position and clearance error against B-T24? Report at what coverage, with which tail, in which view, and how sensitive the result is to a wrong declared shape.

## 2. Methods (same pixels, timing, eligibility and reference within each stage)

| Arm | What it is | Input class |
|---|---|---|
| A: B-T24 | Frozen v2 geometry (T24.1 (c) forklift shift, T24.2 gate 0.1 m/px), `estimators.box_t24` unchanged | Box |
| A′: B-raw | v1 bottom-centre anchor, context only | Box |
| B: P, V | Simulator-projected wheel/foot landmarks with identities, rigid layout fit (X1), single view or two-view. **Oracle input.** Never presented as automated performance. | Oracle landmark pixels |
| M (new) | `rq1.measure.model_fit`: a vertical cylinder for the person (r 0.25 m, h 1.75 m) and an upright cuboid for the forklift (3.03 × 1.13 × 2.10 m). It solves the floor pose whose projected outline, clipped to the image, has a bounding box matching the detected box (least squares, pixels). Forklift: two passes, (1) a joint (x, y, yaw) fit, (2) a refit at the motion heading computed from M's own pass-1 positions where speed ≥ 0.3 m/s. A physical consistency bound rejects fits that contradict their own box bottom row. | Box (same as A) |
| C (Stage 2) | M, B-T24 and the P0 wheel path W on **Grounding DINO** boxes: the shared automated detector. The registered S2 is run only to quantify its limitation (P0: no forklift track on these assets). | Automated |

The estimators receive the calibration, the box (or landmark pixels) and declared class dimensions only. A signature test pins the M inputs.

## 3. Stages

**Stage 1 — controlled perception inputs (amendment a: may start now).** The X1 population, unchanged: E1 seeds 1001–1012, families A/B, ceiling and eye views, 100 frames at 10 fps, conditions σ = 0 px, σ = 2 px, and σ = 2 px with calibration error (tilt +0.5°, height ×1.02). The X1 RNG stream is reused, so the baseline arms must reproduce `x1_results.json` (checked at run time). **Shape-prior check (amendment c), at σ = 2 px:**
- forklift declared as SDG 3.03 × 1.13 (equal to the generator truth), SmartSpaces 2.68 × 1.16 (D-34 B.5), or ×0.85 / ×1.15 on all three dimensions;
- person height declared as 1.60 / 1.75 / 1.90 m (truth 1.75).

Stage 1 is also M's **design stage**. Every design change made while looking at Stage 1 outputs is listed in the X4 record.

**Method freeze.** M is frozen at the commit that adds `x4_stage2_seeds.json`. Stage 2 runs it unchanged.

**Stage 2 — held-out rendered scenes (amendments b, e).** Four new E1 seeds (1014, 1016, 1021, 1023), declared in `x4_stage2_seeds.json` before rendering, rendered exactly as R0. Two box sources on identical frames:
- oracle mask boxes, so perception is controlled;
- Grounding DINO boxes on every 2nd frame, the automated path.

Starts only after the D-72 deliverables are reported complete and verified.

**Stage 3 — speed.** The S4 window estimator (`kinematics.fit_velocity`, centred 0.5 s, no gap bridging), unchanged and applied identically to reference and estimate.

## 4. Reference

Stage 1 uses the analytic generator state. Stage 2 uses `sim/scene_spec.json` (positions and yaw) and the render masks (visible boxes). The reference is read by evaluation code only. Shared assumptions that could make agreement circular:
- In Stage 1 the box is generated from the same cuboid/cylinder solids that M declares. Stage 1 M with the nominal prior is therefore a **matched-model upper bound**. The prior check and Stage 2 (rendered forklift with mast, guard and forks; articulated-looking person) measure the mismatch.
- The calibration is shared between renderer and estimator, apart from the s2_cal condition.

## 5. Metrics

Reported per view, per class and per arm:
- position RMSE, median and p95 absolute error over all reference-eligible frames, with coverage = estimates / eligible;
- the same on **common frames** (B-T24, P and M all estimate), so that no arm gains by dropping hard frames;
- clearance RMSE, MAE and signed bias, by reference band (< 1 m, 1–3 m, ≥ 3 m);
- per-frame **threshold-side agreement** at the v2 d_pc 1.0 m and d_p 3.0 m (a measurement check; no event metric while CR-038 is open, amendment d);
- speed RMSE by segment (static, constant, transition), and agreement on the 0.3 m/s moving gate.

Paired comparison M vs B-T24 on frames both estimate, with a scene-cluster bootstrap (descriptive; 12 groups in Stage 1 and 4 in Stage 2, where only per-scene values are shown).

## 6. Decision rules (descriptive)

- The 0.25 m position and 0.15 m/s speed figures are historical feasibility benchmarks, shown for orientation only.
- A 30 % RMSE reduction against B-T24 is the provisional engineering objective. It is not a scientific acceptance criterion.
- No superiority claim from mean error alone: coverage, the p95 tail, view, prior sensitivity and occlusion are read alongside it. Negative findings are reported as found.

## 7. Known limitations (before execution)

- Occlusion is not observable from a box. M assumes the box is the whole object.
- Parametric solids in Stage 1. The rendered assets in Stage 2 are procedural and recognised poorly by S2 (D-73 open).
- Four held-out rendered scenes support case-level, not population, statements.
- Simulator reference only. No physical reference and no manual landmarks: these are deferred, with two annotators (amendment f).

## 8. Stage 2 as corrected after the independent Stage 1 audit (30 Nov 2026)

Codex audited Stage 1 at `b6a0f8c` (CONDITIONAL GO, accepted by the Research Owner). The corrections below concern experimental validity, input conventions, comparator fidelity, provenance and reporting. Sections 1–7 stand except where amended here. Method M, its priors and its parameters are unchanged. The execution configuration is the frozen manifest [`x4_stage2_manifest.json`](x4_stage2_manifest.json). The evidence is in [`X4_stage2_preexecution_package.md`](X4_stage2_preexecution_package.md).

**Population (X4-07).**
- Four seed-held-out development cases within the shared generator and layout families: 1014 A crossing, 1016 A braking, 1021 B turn, 1023 B stationary forklift.
- They are not independent of the simulation distribution, the asset set or the trajectory templates.
- The scene is the experimental unit. Two views and 50 frames per view do not make four scenes a large sample.
- E1_1001 is the development and qualification clip. It is reported separately and never pooled with the held-out cases.

**Input gate (X4-02).** `x4_s2_validate.py` enforces the manifest before any estimate. Any undeclared, missing or inconsistent input stops the run. It checks:
- declared clip identities, and the scene against the generator for the declared seed;
- seed, family and scenario type;
- views, expected frames, physical timestamps (t = k / 10 s) and the 0.2 s evaluated interval (5 Hz);
- renderer settings and script hash;
- every staged-file hash and the staged digest;
- calibration consistency;
- detector arm, vocabulary, score floor, stride, model revision and weight hashes (recorded by the corrected `p0_detect.py`), with zero missing and zero corrupt records;
- Method M module hash and parameters, and the hash of every evaluation code file.

The eligible population is the declared timeline, not the detector's output keys.

**Frame accounting (X4-02).** Each frame row separates these outcomes:
- the object is unobservable (not eligible);
- a valid detector record with no detection;
- a P0-unmatched (wrong) detection;
- a missing or corrupt detector record, which stays in the denominator;
- an estimator rejection, with its reason:
  - no floor intersection;
  - resolution gate;
  - M without an initial ray;
  - M with too few informative edges;
  - M solver failure or behind the camera;
  - M physical-bound rejection.

**Sources (X4-03).**
- `reference_box`: the render-mask box. It is not an independent physical accuracy measurement: it carries shape mismatch, occlusion and truncation.
- `detector_matched`: the top Grounding DINO box, only where it is P0-matched (IoU ≥ 0.5).
- `detector_full`: the top box whatever its match. This is the full automated path, including misses and wrong detections.

The difference between the reference and detector arms is not attributed only to detector localisation.

**Comparators (X4-01).**
- `B-T24`: the registered comparator, kept for continuity and named the X4 rectangular, motion-heading comparator.
- `B-T24-S4` (diagnostic): the same positions, with the production `SubstrateBuilder._kinematics` yaw fill (carry-forward, backfill) and the circumscribed-disc fallback.
- `B-raw` (diagnostic).
- `W` and `W2`: the automated wheel path, Grounding DINO only.
- `P`: oracle landmark input, a coverage diagnostic only.

The remaining differences between `B-T24-S4` and full production S4 are listed in the results (`s4_diagnostic_differences`). Clearance availability is decomposed into position losses, heading losses and resolution-gate losses.

**Pixel convention (X4-04).**
- Boxes use continuous pixel-edge coordinates with image extent [0, W] × [0, H]; mask maxima are exclusive.
- At the input boundary, M receives the image extent as its clipping domain: calibration width + 1 and height + 1, with intrinsics unchanged, and the box clamped to the extent.
- `model_fit.py` is byte-identical to the freeze. This changes M's numbers near the border relative to the pre-audit path. The effect is disclosed, and this configuration becomes the execution freeze only after independent verification.
- M fit diagnostics are reported descriptively: residual, informative and border edges, physical-bound ratio, pass, failure reasons by motion segment, and yaw error. No residual threshold, solver acceptance rule, occlusion correction or orientation estimator is added.

**Metrics (X4-03).** For position, clearance and speed, reported per view and per scene, with motion segments for the forklift and for clearance:
- RMSE, median, p95 and signed bias (bias for clearance and speed) on each method's own support;
- the same on the intersection of each method pair's support;
- coverage over the complete eligible population.

Scene-cluster bootstrap intervals are descriptive: with four clusters they are unreliable. Every metric is computed from the frame-keyed CSV, and `x4_stage2_recompute.py` recomputes it independently.

**Temporal controls.**
- Stage 2 inference runs on every 2nd frame of the 10 fps recording, so the effective rate is 5 Hz. The speed window is 3 centred samples over 0.4 s.
- Windows never bridge a missing expected observation, and no interpolation is used.
- Stage 1 used 5 samples at 10 Hz. Production S4 uses a 0.5 s window that is shifted at run edges, which `B-T24-S4` reproduces.
- No temporal equivalence is claimed between these implementations.
