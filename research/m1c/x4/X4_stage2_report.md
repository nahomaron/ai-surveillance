# M1c X4 Stage 2 — research report: Method M on four held-out rendered E1 scenes

**Author:** Claude Code (Opus). **Date:** 2026-12-01. **Authority:** D-75, Owner directive "D-75 Stage 2 Execution Authorization" (1 Dec 2026).
**Status:** exploratory synthetic. Nothing here is validated and no acceptance criterion is applied. The status of every figure is *implemented and verified* (reproduced and independently recomputed), on rendered synthetic scenes only.

## 1. What was run

- **Identity.**
  - Verified commit `7067ea3`. Execution manifest SHA-256 `d6104bc7…0fe0`, equal to the approval pin.
  - Frozen Method M (`model_fit.py` byte-identical to `bdee7e7`) with the `image_extent_to_m_domain` input adapter.
  - The evaluator ran at `4ee5fb7`. That commit differs from `7067ea3` only by the D-75 authorization record and the four reference-seal digests (the approved step 3). The code-identity gate passed.
- **Population.**
  - Seeds 1014 (A crossing), 1016 (A braking), 1021 (B turn) and 1023 (B stationary forklift).
  - These are seed-held-out development cases within the shared generator and layout families. The scene is the unit.
  - Each scene has 2 views and 50 evaluated frames at 5 Hz (every second frame of 10 fps).
  - E1_1001 is not pooled.
- **Sequence (all as declared).**
  1. Render: Blender 4.5.17, Cycles 8 samples, 960 × 540, 100 frames × 2 views, 11.7–12.5 s per frame.
  2. Reference seals written at render time. Their digests were committed before staging (`4ee5fb7`).
  3. Staging: 201 files per clip.
  4. A pre-detection gate check: every scene, renderer, seal and staging check passed.
  5. Grounding DINO tiny at stride 2 (15.0–16.3 s per frame) and registered S2 (0.31 s per frame), network-denied.
  6. The gated frozen evaluation.
  7. Independent recompute.
- **Integrity.**
  - All four clips passed the input gate: 0 missing and 0 corrupt detector or S2 records, and reference seals equal to the committed digests.
  - The evaluation was run twice; both runs are byte-identical (results digest `041dcd04…282b`, frame CSV 5,800 rows).
  - `x4_stage2_recompute.py` re-derived 2,380 reported values from the CSV with **0 mismatches**.
  - No configuration, threshold, estimator, population or exclusion change was made. No frame or scene was dropped.

**Evidence levels used below.**
- **(i) Controlled synthetic feasibility:** Stage 1, analytic boxes from M's own solids.
- **(ii) Rendered synthetic performance:** Stage 2, `reference_box` = render-mask boxes. This is perception-controlled, but it carries rendered shape mismatch, occlusion and truncation.
- **(iii) Automated measurement performance on rendered scenes:** Stage 2 `detector_full` (the Grounding DINO top box, misses and wrong boxes included) and `detector_matched`.
- **(iv) Real-world performance:** not measured; **unvalidated**.

## 2. Results

Errors are in metres (speed in m/s). Each cell is RMSE (n / eligible). Paired figures are computed on the frames both methods estimate. The 95 % intervals are four-cluster scene bootstraps and are descriptive only.

**Table 1. Ceiling view.**

| Quantity | Source | B-T24 | B-T24-S4 (diag.) | M | Paired change, M vs B-T24-S4 [CI] |
|---|---|---|---|---|---|
| person position | reference box | 0.440 (177/177) | 0.440 | **0.122** (177/177) | −72 % [−0.38, −0.26] |
| person position | detector full | 0.367 (115/177) | 0.367 | **0.110** (115/177) | −70 % |
| forklift position | reference box | 1.446 (200/200) | 1.446 | **0.635** (194/200) | −54 % [−1.23, −0.23] |
| forklift position | detector matched | 1.149 (177/200) | 1.149 | **0.579** (177/200) | −50 % |
| forklift position | detector full | 2.480 (200/200) | 2.480 | **1.602** (200/200) | −35 % |
| clearance | reference box | 1.344 (99/177) | 1.159 (177/177) | **0.521** (171/177) | −50 % [−0.81, −0.23] |
| clearance | detector full | 2.348 (57/177) | 1.783 (115/177) | **0.751** (115/177) | −58 % [−1.77, −0.26] |
| person speed | reference box | 0.408 (165/177) | 0.443 | **0.173** (165/177) | −58 % vs B-T24 |
| forklift speed | reference box | 0.639* | 0.696 | 0.737 (186/200) | +15 % vs B-T24 [−0.30, 0.31] |

\* Forklift speed for B-T24 is shown on the paired support (186 frames); its own-support RMSE is 0.693 (192/200).

**Table 2. Eye view.**

| Quantity | Source | B-T24 | M | Notes |
|---|---|---|---|---|
| person position | reference box | — (0/141; resolution gate on all frames) | 5.059 (141/141); median 0.139, p95 14.4 | 23/141 frames with error > 1 m |
| person position | detector full | 0.178 (1/141) | 4.470 (99/141) | — |
| forklift position | reference box | **0.602** (118/200) | 1.886 (200/200) | paired: M +115 % [0.18, 1.05] |
| forklift position | detector full | 4.382 (129/200) | 3.530 (198/200) | W (wheel path): **0.676** (170/200) |
| clearance | reference box | — (0/141) | 5.671 (141/141); median 0.616 | B-T24-S4 also 0/141 |
| forklift speed | reference box | **0.208** (110/200) | 3.724 (192/200) | 1021: 7.41 |

**Per scene.**
- **Ceiling, reference box.** M is lower than both box comparators in every scene where the comparator has data, for person position, forklift position and clearance. B-T24 has no clearance in 1023.
  - Clearance, M against B-T24-S4, by scene:
    - 0.37 / 0.71 (1014), 0.25 / 0.54 (1016), 0.88 / 1.79 (1021), 0.33 / 0.52 (1023).
- **Eye, forklift position.** M is higher than B-T24 in all four scenes on the paired support.

**Detection.**
- **Grounding DINO accounting (ceiling).**
  - Person: 115 of 177 eligible frames matched; 62 frames had a valid record with no detection; there were 0 wrong boxes.
  - Forklift: matched in 177/200 frames. The 23 wrong boxes are all in E1_1021, where 23 of 50 top boxes have IoU < 0.5 with the reference.
- **Registered S2.** The top forklift box is matched in 4, 3, 0 and 0 of 50 ceiling frames (1014, 1016, 1021, 1023). The P0 limitation persists.

## 3. Answers to the six questions

### Q1. Does Method M keep its ceiling-camera advantage on rendered synthetic scenes?

**Yes, with a smaller margin** (evidence level ii, four scenes).
- M has the lowest error for person position, forklift position and clearance at the ceiling, in every scene. Clearance coverage is 0.97, against 0.56 for the rectangular comparator.
- **Person position:** −72 %.
- **Forklift position:** −54 %.
- **Clearance:** −50 % against the stronger diagnostic comparator B-T24-S4.
- **Threshold-side agreement improves:**
  - 1.0 m: 0.96 against 0.88 for B-T24-S4;
  - 3.0 m: 0.95 against 0.90 for B-T24-S4.

The margin is much smaller than Stage 1's matched-model result (level i):
- forklift RMSE 0.635 against 0.154 m;
- clearance 0.521 against 0.187 m;
- paired reductions of about 50 % here, against about 92 % in Stage 1.

This matches the stated limitation: on its own solids Stage 1 was an upper bound, and the rendered forklift (mast, guard, tines) and the articulated worker do not match M's cuboid and cylinder.

The weakest scene is the turn (1021): forklift 0.96 m and clearance 0.88 m, with 6 frames rejected for too few informative edges.

Forklift **speed** at the ceiling is not improved overall: +15 %, with an interval that spans zero. This is driven by 1021 (1.52 against 1.13 m/s). M is lower in 1014 and 1016. For the static forklift in 1023 both methods are exact.

### Q2. How much does imperfect detection degrade accuracy and coverage?

The effect is mainly on **coverage**, plus a **wrong-detection tail** (level iii).

- **Coverage.**
  - Ceiling person position falls from 1.00 to 0.65.
  - Ceiling clearance coverage for M falls from 0.97 to 0.65. Every lost frame is a missed person detection.
- **Accuracy on matched frames is not worse.**
  - Person 0.110 m.
  - Forklift 0.579 m.
  - Clearance 0.323 m on the 95 matched pair-frames.
- **Full automated path** (wrong boxes included):
  - forklift RMSE rises from 0.635 to 1.602 m;
  - clearance RMSE rises from 0.521 to 0.751 m (p95 2.01 m).
  - The tail is almost entirely E1_1021. Its 23 wrong forklift boxes give 3.08 m forklift RMSE and 6.1 m/s speed RMSE for M. The other three scenes stay at 0.37–0.61 m.
- **Relative ranking.** M still has the lowest error on the full path: clearance 0.751 against 1.783 m for B-T24-S4 on the same 115 frames, lower in all four scenes.
- No estimator rejects or flags a wrong box. One bad detection propagates directly into position, clearance and speed.

### Q3. Does the eye-level failure persist?

**Yes, and it is more severe on rendered scenes than in Stage 1** (levels ii and iii).

- **Forklift.** M is worse than B-T24 in every scene: 1.886 against 0.602 m, paired +115 %. Stage 1 showed +68 %.
- **Person.**
  - B-T24 has zero coverage: the 0.1 m/px resolution gate removes all 141 frames.
  - M covers every frame, but RMSE is 5.06 m (median 0.14 m, p95 14.4 m).
- **Inspection of the tail** (descriptive, post hoc, no change made):
  - In the 12 largest-error frames (12–19 m), the person box is only 9–27 px tall.
  - In 9 of them (1014, 1016, 1023) the person box lies horizontally within the forklift box. The other 3 (1021) lie outside it, and their cause was not identified.
  - Frames with error > 1 m have a median box height of 27 px, against 75 px for frames with error ≤ 0.5 m. Their box bottoms sit close to the horizon row (median 262 px; principal point 270 px).
  - This is consistent with the worker being partly hidden, mostly behind the forklift. M assumes the box is the whole object (protocol §7), so a raised bottom edge projects to a floor point far away. It has not been checked against the masks' occlusion state.
- **Clearance.** Eye-level clearance is available only from M, and it inherits these errors: RMSE 5.67 m, median 0.62 m.
- **Wheel landmarks.** The automated wheel-landmark path is the most accurate forklift position at eye level: W 0.676 m, coverage 0.85.

### Q4. How significant are orientation ambiguity and temporal instability?

**Orientation.**
- **Ceiling: minor.**
  - Reference box: median yaw error 3.9°, p95 11.2°, 2 of 171 frames above 45°.
  - Detector matched: median 4.8°.
- **Eye: severe.**
  - Reference box: median yaw error 7.7°, p95 54°, 32 of 141 frames above 45°.
  - Grounding DINO boxes: median 47–50°, and 45 of 83 (matched) or 49 of 98 (full) frames above 45°. On detector boxes, M's eye-level heading is effectively undetermined.
  - The indicator cannot separate a true box ambiguity from a wrong fit.

**Temporal instability.**
- Speed comes from a 3-sample, 0.4 s window at 5 Hz. It amplifies frame-to-frame position jumps, especially M's two-pass forklift fits.
  - Eye, reference box: M forklift speed RMSE 3.72 m/s (7.41 in 1021), against 0.21 for B-T24.
  - Eye, detector matched: 1.69 against 0.42 m/s (paired +302 %).
- At the ceiling, person speed improves with M (−58 %). Forklift speed does not (Q1).
- The static forklift (1023) is exact for every method.
- The turn scene (1021) is the worst case for both orientation and speed.

### Q5. Does Method M justify further investment in a viewpoint-dependent measurement architecture?

**Conditionally, for overhead views only.** This is a recommendation for the Owner, not a decision.

**For:**
- The ceiling advantage survives rendered assets and automated detection.
- It holds in every scene and against the stronger S4-style comparator.

**Against using M as a general estimator:**
- At eye level M is worse than existing estimators for the forklift and fails for the occluded worker.
- At eye level the wheel-landmark path and B-T24 are more accurate.

**What this supports:**
- A view-dependent design (M for overhead views; landmark or box-anchor paths at eye level) is worth a further pre-declared test.
- That test should use an asset family and layouts independent of this generator.

**What it does not support:**
- generalisation beyond this generator family;
- any real-world accuracy;
- robustness to occlusion or wrong detections.

Any added occlusion or detection-quality handling would be new method design under a new protocol, not tuning on these four scenes.

### Q6. What evidence supports improved candidate near-miss detection?

**None directly.** X4 evaluates no events: CR-038 is open (amendment d), and there is no temporal event logic and no human review.
- The only related evidence is per-frame measurement agreement on the side of the fixed 1.0 m and 3.0 m distances at the ceiling:
  - reference box: 0.96 / 0.95 for M against 0.88 / 0.90 for B-T24-S4;
  - full automated path: 0.94 / 0.91 against 0.86 / 0.87.
- This is a measurement check. It is not evidence of improved candidate-event detection and must not be reported as such.

## 4. Limitations

- **Population.** Four scenes from the development generator family. These are case-level statements only; the intervals are descriptive.
- **Reference.** The mask-box arm is not physical ground truth. The measurand is the nominal footprint (tines and off-floor feet are excluded).
- **Comparator.** B-T24-S4 is not the full production S4 path: no tracker, no POW or bridging, 5 Hz, clearance only.
- **Detector.** Grounding DINO is an exploratory shared detector, not the registered S2. S2 is counts only.
- **Diagnosis.** The occlusion reading of the eye-level tail is a post hoc inspection.
- **Real world.** No real footage was used. Real-world performance is unvalidated.

## 5. Reproducibility and evidence package

| Artifact | Location | SHA-256 / identity |
|---|---|---|
| Results JSON | `research/m1c/x4/stage2/held_out/x4_stage2_results.json` | file `309e6474…45e9`; results digest `041dcd04…282b` |
| Frame CSV (5,800 rows) | `research/m1c/x4/stage2/held_out/x4_stage2_frames.csv.gz` | `8172e3d7…d364` |
| Execution logs | `research/m1c/x4/stage2/logs/` (copies of `out/m1c/x4_stage2_logs/`) | render, seal, staging, gate pre-check, detection, two evaluation runs, recompute, full suite |
| Reference seals | `research/m1c/x4/x4_reference_seals.json` (`4ee5fb7`) | 1014 `0aa4d2b1…`, 1016 `5f17645e…`, 1021 `11c567ca…`, 1023 `13dee38a…` |
| Detector and S2 outputs, staged inputs, renders | `out/m1c/p0/raw`, `out/m1c/p0/staged`, `out/m1c/render/clips` (git-ignored, preserved) | hashed per clip in `input_validation` of the results |
| Pinning test | `test_committed_held_out_results_are_the_executed_run_and_independently_reconstructed` | manifest, digest, population, recompute |

**Reproduce.** Run the manifest's `run_commands` in order. Then:
- `PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py held_out` (requires a clean source tree);
- `research/m1c/x4/x4_stage2_recompute.py research/m1c/x4/stage2/held_out`.
