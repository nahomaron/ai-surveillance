# X4 Stage 2 — pre-execution package for targeted Codex verification

**Author:** Claude Code. **Date:** 2026-11-30. **Authority:** the Owner directive on the independent X4 Stage 1 audit (Codex, `b6a0f8c`, CONDITIONAL GO accepted), and D-74.

**Superseded in part (30 Nov 2026):** the execution-gate corrections A to C, the re-frozen manifest (`0fccca79…edd4`) and the re-run qualification are in [`X4_execution_gate_corrections.md`](X4_execution_gate_corrections.md). The manifest digest and qualification figures below are those of `0bdcf4c`.

**Status.** STOP before rendering and detector inference. Exploratory synthetic. Nothing here is validated and no criterion is applied. No Stage 2 seed has been rendered, staged or run through a detector.

## 1. Commit identity

- Branch: `m1c2-claude`, worktree `ai-surveillance--m1c2-claude`.
- Code, manifest and tests: `f815c45`. The provenance fix and the re-frozen manifest: `ba54b44`. The qualification run was made at `ba54b44` from a clean tree (recorded in the results).
- Qualification results, this package and the decision and contribution records: the commit that adds this file, the child of `ba54b44`.
- Method M (`src/rq1/measure/model_fit.py`) is byte-identical to the freeze commit `bdee7e7`: SHA-256 `48da99bf…e393`.

## 2. Files changed

| File | Change |
|---|---|
| `research/m1c/x4/x4_stage2.py` | Evaluator rewritten. The population comes from the manifest by role only. Every input is gated before any estimate. Writes one row per clip, source, method, view and frame. Writes frame accounting, the availability decomposition, M diagnostics, metrics and paired metrics. |
| `research/m1c/x4/x4_s2_core.py` (new) | The pixel convention and the M input adapter. Detector-record states, the P0 matching rule, and estimators that return reasons. M diagnostics. The S4-fidelity diagnostic, which calls the production `SubstrateBuilder._kinematics`. The clearance rules, own-support, intersection and coverage metrics, and the reference-box reader. |
| `research/m1c/x4/x4_s2_validate.py` (new) | The input gate (X4-02). |
| `research/m1c/x4/x4_stage2_manifest.json` (new) | Frozen execution manifest. |
| `research/m1c/x4/x4_stage2_recompute.py` (new) | Independent reconstruction of the reported metrics from the frame CSV, using the standard library only. |
| `research/m1c/x4/x4_audit_disclosures.py`, `.json` (new) | The X4-04 adapter effect on E1_1001 and on Stage 1 boxes. The X4-01 decomposition of Stage 1 B-T24 clearance coverage. |
| `research/m1c/p0_detect.py` | Records the detector identity in each raw output: repository, revision, weight SHA-256, library versions. Detection is unchanged. |
| `tests/measure/test_x4_stage2.py` (new) | 35 tests (section 4). |
| `research/m1c/x4/X4_record.md`, `X4_protocol.md` | Stage 1 claims corrected (X4-01, X4-05, X4-06, X4-07, temporal). Protocol §8 added. |
| `research/m1c/x4/stage2/qualification/` (new) | E1_1001 qualification run: results JSON and frame CSV (gzip). |

`x4_stage2_seeds.json` is kept byte-identical as the pre-rendering declaration (SHA-256 `90e346a5…274f`). Stage 1 results are unchanged.

## 3. Finding-by-finding correction evidence

### X4-01 — Baseline comparison fidelity

**Comparators.**
- `B-T24` keeps its Stage 1 meaning. It is labelled throughout as the **X4 rectangular, motion-heading comparator**.
- `B-T24-S4` is a new diagnostic. It uses the same `box_t24` positions (T24.1 (c) shift and taper, T24.2 resolution gate). Speed, heading and yaw come from the production `SubstrateBuilder._kinematics`: the shifted 0.5 s window, `fill_yaw` carry-forward and backfill, and v_min 0.3 m/s. Clearance uses the circumscribed disc when yaw stays unknown, as in `SubstrateBuilder._pair`.
- `B-raw` is reported as a diagnostic.

**What still differs from the full production S4 path** (recorded in every results file):
- there is no tracker and no Kalman-predicted states;
- there is no POW, gap bridging or coverage breaks;
- the evaluated frames are at 5 Hz, not every decoded frame;
- only clearance is evaluated, with no q-state, TTC or closing rate;
- yaw is never supplied.

**Availability decomposition.** For each source, method and view, the results report:
- clearance outcome: rectangle, disc, person position missing, forklift position missing, or heading unavailable;
- the yaw source behind each available clearance: M pass, motion heading, own or carried heading, disc;
- position outcomes, including resolution-gate and floor-intersection losses.

**Stage 1, measured on the same RNG stream** (`x4_audit_disclosures.json`; the B-T24 clearance cells are reproduced exactly before decomposition):

| Ceiling, condition | Pair frames | Position losses | Heading losses | B-T24 coverage | Position-limited coverage | S4 fallback: coverage, RMSE (disc frames) | M coverage |
|---|---|---|---|---|---|---|---|
| σ 0 | 1,077 | 28 | 323 | 0.674 | 0.974 | 0.974, 1.526 m (191) | 0.974 |
| σ 2 px | 1,077 | 28 | 321 | 0.676 | 0.974 | 0.974, 1.530 m (191) | 0.974 |
| σ 2 px + cal. error | 1,077 | 28 | 323 | 0.674 | 0.974 | 0.974, 1.633 m (191) | 0.974 |

- **Ceiling.** The whole clearance coverage gain from 0.68 to 0.97 is a heading-rule effect. The production S4 rule reaches the same coverage from the same B-T24 positions. M's advantage at the ceiling is the error: 0.187 m against 1.53 m with S4 fallback, or 1.62 m with the rectangular rule. That coverage gain is not attributed to position.
- **Eye level.** Position losses dominate: 476 of 1,150 pair frames at σ = 2 px. Heading losses are 162.

### X4-02 — Freeze enforcement and complete frame accounting

**Gate.** `x4_s2_validate.validate_clip` raises `X4InputError` on any mismatch, and it runs for every clip before any estimate is made. It checks:
- the clip is declared, and its scene_spec seed, family and scenario type match the declaration;
- the scene_spec positions and yaw equal the generator's output for the declared seed (within 1e-9). So a renamed clip fails; it cannot be called held-out;
- fps, frame count and views;
- t_k = k / 10 s for every frame, in both the scene spec and the staged calibration (tolerance 1e-9 s), and the evaluated interval of 0.2 s;
- renderer version, engine, samples, resolution, frames, views, renderer script SHA-256 and scene-spec SHA-256;
- a reference mask for each expected frame and view;
- each staged file re-hashed, the staged digest recomputed, and the staged file set exactly as declared;
- staged intrinsics equal to the scene's scaled by the render resolution, with R and t unchanged;
- detector arm, vocabulary, score floor, stride, staged digest, view set, and keys on the declared stride;
- for held-out clips, the detector repository, revision and eight weight hashes, and the S2 weight hashes;
- zero missing and zero corrupt detector records.

`check_code_identity` checks the hash of `model_fit.py`, M's parameters and adapter, and 17 evaluation, detector, staging and renderer files.

**Population.**
- The CLI accepts only `held_out` or `qualification`, and the clips come from the manifest by role.
- The eligible frames are the declared timeline (0, 2, …, 98; 50 per view), never the detector's output keys.
- E1_1001 is the only `development_qualification` clip. Its detector output predates identity recording, so it is gated as `legacy_p0_unrecorded` with stride 1. Held-out clips must be `recorded` with stride 2.

**Frame states.** Each row keeps these apart: `unobservable` / `no_object_no_detection` (not eligible); a valid empty record (`no_detection`); `wrong_detection` (P0 IoU < 0.5); `record_missing` / `record_corrupt` (eligible, in the denominator); and estimator rejections with their reasons.

### X4-03 — Complete paired measurement evaluation

**Frame CSV.** One row per (clip, source, method, view, frame); 58 fields. Each row holds:
- scene and camera identifiers, the frame and its timestamp, and the object identities;
- eligibility, the box status, IoU and the box itself;
- estimated and reference positions, yaw (with its source) and yaw error;
- signed clearance (estimated and reference) and its status;
- estimated and reference speeds with their statuses;
- the motion segment;
- M's residual, informative and border edges, bound ratio and pass.

**Metrics.** Per source, method, view and quantity:
- eligible count, available count and coverage over the complete eligible population;
- RMSE, median and p95 absolute error, MAE, and signed bias for clearance and speed;
- per clip and per motion segment;
- threshold-side agreement (a measurement check only).

**Paired metrics.** On the intersection support: B-T24 vs M, B-T24 vs B-T24-S4, B-T24-S4 vs M, and B-T24 vs B-raw. Each comes with per-clip values and a descriptive scene-cluster bootstrap.

**Sources.**
- `reference_box`: the mask box. It carries shape mismatch, occlusion and truncation; it is not an independent physical accuracy measurement.
- `detector_matched`: the P0-matched top box.
- `detector_full`: every top box, wrong ones included.

**Reconstruction.** `x4_stage2_recompute.py` uses the standard library only. On the committed qualification run it recomputes 1,687 reported values from the CSV with 0 mismatches.

### X4-04 — Pixel conventions and fit ambiguity

**Convention.** Continuous pixel-edge coordinates; pixel (i, j) covers [i, i+1) × [j, j+1); the image extent is [0, W] × [0, H].
- Mask boxes have exclusive maxima.
- Grounding DINO boxes are the normalised output × (W, H).
- K has its principal point at (W/2, H/2), and `render_io` scales K by W′/W. Both are only correct in this frame.

**The discrepancy.** Frozen M reads `width`/`height` as a pixel count whose last edge is width − 1, so it clipped predictions to [0, W−1] × [0, H−1].

**Resolution, at the input boundary.** M receives the same intrinsics and pose with width W + 1 and height H + 1, so it clips to [0, W] × [0, H]. The box is clamped to [0, W] × [0, H]: a no-op for mask boxes; it trims detector rounding overshoot. `model_fit.py` is unchanged.

The first option considered was clamping boxes to [0, W−1]. It was rejected because it is not exact: a truncated outline's other two extents depend on where the clip line is. Three fixtures (right, top and bottom-right truncation) recover the true position to better than 1e-6 m through the adapter.

**Does this change M's numerical behaviour? Yes, near the image border.** Disclosed in `x4_audit_disclosures.json`:

| E1_1001, M | Frames with a changed estimate (> 1e-6 m) | Largest change | Aggregate RMSE (pre-audit path → adapter) |
|---|---|---|---|
| reference box, ceiling | person 1 | 0.012 m | person 0.1573 → 0.1574 m; clearance 0.7791 → 0.7790 m |
| reference box, eye | forklift 12 | 0.459 m (median 0.092 m) | forklift 1.9605 → 1.9657 m |
| detector, ceiling (matched and full) | forklift 3 | 0.0045 m | forklift 0.81544 → 0.81545 m |
| detector full, eye | forklift 13 | 1.303 m (median 0.022 m) | forklift 4.797 → 4.765 m |

No availability status changed. In Stage 1, which ran without the adapter and is not re-run, the near-border fits move as follows (per condition):
- 194–203 forklift pass-1 fits are near the border; 61–68 of them move by more than 1 mm, by up to 1.27 m;
- person fits move by at most 0.009 m.

Most large single-frame shifts are on truncated forklift boxes: a sub-pixel change in the clipping line moves the fit there. That is evidence of ill-conditioning (fit ambiguity) on truncated boxes, not of an adapter error.

**Correction (execution-gate package, 30 Nov 2026).** The largest change, 1.303 m (detector full, eye, frame 32), is *not* on a truncated box, and the adapter did not touch that frame's input:
- frame 32's box (0.181, 244.682, 37.525, 341.551) is inside both clipping domains; its pass-1 fit is identical under both paths (change 0.0 m);
- its neighbour, frame 30, has a box truncated at the right border (x1 = 959.281); its pass-1 position moved 0.029 m;
- pass 2 refits frame 32 at the motion heading of the pass-1 positions over ±1 evaluated frame, so the heading changed from 1.504 to 1.332 rad (≈ 9.8°);
- the refit at the new heading moved frame 32 by 1.303 m.

So a border correction can **propagate into neighbouring estimates through the second (temporal heading) fitting pass**. This is a property of the frozen two-pass rule, not of the adapter, and it is disclosed, not corrected.

**Reversal.** To reverse, set `method_m.input_adapter` to `none`, which reproduces the pre-audit path, and re-freeze the manifest. **This configuration becomes the execution freeze only after Codex verifies it.**

**Fit diagnostics** (`m_diagnostics` in the results; descriptive only):
- residual distribution (`rms_px`);
- informative and border edges (image-edge truncation) and error by border-edge count;
- physical-bound ratio, with rejections counted as `m_physical_bound_rejected`;
- solver failure (`m_solver_failed_or_behind_camera`; frozen M does not expose the least-squares status code, so this is the finest available);
- pass 1 versus pass 2 (stationary objects never reach pass 2);
- forklift status by motion segment (static, constant, transition), with scenario type in the per-clip results;
- undirected yaw error, with the count above 45° as the ambiguous-or-wrong orientation indicator. This indicator does not separate a true ambiguity from a wrong fit.

**The identical-box example.** `test_identical_boxes_can_mean_materially_different_clearances` reconstructs it; the original example is not in the repository. A forklift at yaw +30° and −30° under a nadir camera gives identical boxes. The clearances to a person at (2.0, 1.2) are 0.517 and 1.174 m (hand calculation).

No residual threshold, solver acceptance rule, occlusion correction or orientation estimator was added.

### X4-05 — Shape-prior claims

The record is corrected. The worst ceiling case is ×0.85 clearance: 0.344 m against 1.617 m, a 4.7-fold reduction on own support (5.8-fold paired). ×1.15 gives 4.96-fold.

The record now also states:
- Stage 1 is controlled, closely matched synthetic geometry with development-set tuning;
- the forklift generator matches M's cuboid prior;
- the worker generator and M share nominal dimensions but not shape representation;
- the check varies dimensions within closely related families, and a changed prior changes the estimated footprint;
- it is no evidence of generalisation to real designs.

### X4-06 — Physical measurand and oracle limits

The record states the following:
- The measurand is the nominal footprint clearance. The rendered tines extend 1.20 m beyond it (`blender_build.py`, `fork_tine_*`).
- Rendered foot landmarks follow the swinging legs: up to 0.054 m above the floor (mean 0.027 m) on E1_1001.
- Zero nominal-footprint error is not zero physical error.
- P is an input and coverage diagnostic only. Its rendered-clip forklift error is about 0 by construction (circular projection and inverse projection).

The hazard construct and the footprint are not changed.

### X4-07 — Stage 2 population declaration

The manifest describes four seed-held-out development cases within shared generator and layout families, with the scene as the unit. The erratum corrects the selection-rule text:
- the actual cases are A crossing, A braking, B turn and B stationary forklift;
- there is no B crossing and no A turn;
- each (family, type) has one expansion seed.

Prior access:
- no Stage 2 seed has been rendered, staged or detected in the repository or in `out/`;
- untracked previews outside the repository cannot be excluded, and the analytic scenes can be generated in memory without a log.

A test pins the seeds file hash and checks the generator's families and types.

### Temporal controls (§10)

- Physical timestamps and the 0.2 s interval are enforced by the gate.
- Every expected observation is required for a speed window. A missing one makes the window unavailable (`window_incomplete` / `position_unavailable`). There is no bridging and no interpolation.
- Speed coverage and paired speed comparisons are reported per scene.
- `test_s4_window_does_not_bridge_a_missing_observation` shows the production S4 behaviour (shifted window inside the run) beside the X4 centred window.
- Stage 1 (5 samples at 10 Hz) and production S4 (0.5 s shifted window) are documented as different. No temporal equivalence is claimed.

## 4. Tests and results

Command: `PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider tests`.

| Directive evidence item | Tests in `tests/measure/test_x4_stage2.py` |
|---|---|
| Rejection of undeclared clips | `test_undeclared_clip_is_rejected_before_any_input_is_read`, `test_a_renamed_clip_cannot_pass_as_a_held_out_seed`, `test_population_argument_accepts_roles_only` |
| Missing versus empty detector records | `test_missing_empty_and_corrupt_detector_records_are_distinct`, `test_missing_detector_record_fails_and_an_empty_record_passes`, `test_corrupt_detector_record_fails`, `test_a_missing_record_stays_in_the_coverage_denominator` |
| Incorrect timestamps; missing expected frames | `test_wrong_physical_timestamp_fails_even_when_hashes_are_consistent` (with consistent re-hashing), `test_missing_expected_reference_frame_fails`, `test_expected_frames_come_from_the_declared_timeline`, `test_detector_keys_off_the_declared_stride_fail_for_a_stride_two_declaration` |
| Artifact and manifest hash mismatches | `test_artifact_and_manifest_hash_mismatches_fail` (staged file, staged digest, detector digest, renderer script), `test_code_identity_mismatch_is_a_controlled_failure`, `test_manifest_code_identity_matches_the_working_tree`, `test_held_out_declaration_requires_recorded_detector_identity`, `test_seed_declaration_is_byte_identical_to_the_freeze` |
| Pixel-box convention | `test_mask_box_uses_exclusive_maxima`, `test_m_input_adapter_gives_m_the_image_extent`, `test_truncated_person_box_round_trips_through_the_adapter` (×3: right, top, bottom-right), `test_core_reference_boxes_equal_p0_reference_boxes`, `test_m_wrappers_return_the_frozen_fit_unchanged`, `test_m_forklift_two_pass_follows_the_frozen_rule` |
| Baseline fallback fidelity | `test_s4_yaw_is_carried_forward_after_the_forklift_stops`, `test_s4_yaw_is_backfilled_before_the_forklift_starts`, `test_s4_disc_fallback_when_yaw_never_becomes_known` (hand calculation 3.083074 m), `test_s4_window_does_not_bridge_a_missing_observation` |
| Paired metrics and denominators | `test_denominator_is_the_eligible_population_and_pairing_uses_the_intersection` (hand calculation), `test_box_status_uses_the_p0_iou_rule` |
| Independent reconstruction | `test_committed_qualification_metrics_are_independently_reconstructed` (1,687 values, 0 mismatches), `test_recompute_percentiles_match_numpy_linear` |
| Fit ambiguity (identical boxes) | `test_identical_boxes_can_mean_materially_different_clearances` |
| Population (X4-07) | `test_population_matches_the_generator_and_the_erratum` |

**Results.**
- X4 tests: 35 in `test_x4_stage2.py`, 5 in `test_x4_metrics.py` and 15 in `test_model_fit.py`; all pass. The existing Stage 1 tests are unchanged.
- Full suite at `f815c45` (before the qualification results existed): 2,938 passed, 19 skipped. The skips are the Ultralytics and `.venv-det` tests, Colab and v2-only tests, and the then-uncommitted reconstruction test.
- Full suite with the qualification results present, run twice: 2,939 passed, 18 skipped, both runs.
- Qualification run, twice at `ba54b44`: byte-identical results JSON and frame CSV. Results digest `1301b53d…3c17`; frame CSV 1,450 rows.

**E1_1001 qualification run** (development clip; reference box unless stated; RMSE in metres, then estimates / eligible):

| View | Quantity | B-T24 (X4 rect.) | B-T24-S4 (diagnostic) | M |
|---|---|---|---|---|
| ceiling | worker position | 0.560 (32/32) | 0.560 (32/32) | 0.157 (32/32) |
| ceiling | forklift position | 1.590 (46/46) | 1.590 (46/46) | 0.857 (44/46) |
| ceiling | clearance | 1.274 (31/32) | 1.320 (32/32) | 0.779 (30/32) |
| ceiling, detector full | clearance | 1.507 (16/32) | 1.554 (17/32) | 0.702 (17/32) |
| eye | forklift position | 0.805 (9/50; 41 lost to the resolution gate) | same | 1.966 (50/50) |
| eye | clearance | 0.930 (1/35) | 0.713 (2/35) | 1.501 (35/35) |

These reproduce the pre-audit development figures for B-T24 and M at the ceiling exactly: worker 0.560 / 0.157 m, forklift 1.590 / 0.857 m. The only differences are the disclosed X4-04 shifts at eye level.

Detector frame accounting, ceiling worker: 16 matched, 15 no detection and 1 wrong detection on 32 eligible frames. Missing frames stay in the denominator: coverage is 0.53 on the full automated path.

Registered S2 (YOLO-World): the top box is matched on 10/46 ceiling forklift, 7/32 ceiling worker, 25/50 eye forklift and 12/35 eye worker frames. These counts only show its limitation; S2 is not the measured detector.

## 5. Does any correction change Method M's numerical behaviour?

**Yes: X4-04, near the image border only.**
- The code of `model_fit.py` is unchanged: byte-identical to `bdee7e7`.
- The change is in what M receives: the image extent as its clipping domain, and the clamped box.
- The effect is disclosed in section 3 (X4-04).
- No other correction touches M's inputs, parameters, priors or passes.

**Stage 1 results stand as executed**, under the pre-audit input path.

## 6. Frozen execution manifest

- File: `research/m1c/x4/x4_stage2_manifest.json`.
- SHA-256: `1e46f3cbbe9f29c8365174a477ae7a0d1597ca4cc5e245a7b86a004fe0c2eb66`.

It fixes:
- the population (roles, seeds, families, types, detector strides and provenance class);
- the timeline;
- renderer settings and script hash;
- staging size;
- detector vocabulary, thresholds, stride, revision and weight hashes, and tolerances (0 missing, 0 corrupt);
- the S2 weights;
- Method M's module hash, parameters, two-pass rule and input adapter;
- the comparators;
- the SHA-256 of 17 evaluation, detector, staging and renderer files;
- the run commands.

## 7. Remaining limitations

- **Population.** Four scenes from shared generator and layout families. Case-level statements only; the bootstrap intervals are descriptive.
- **Comparator.** `B-T24-S4` is still not the full production S4 path: no tracker, no POW or bridging, 5 Hz, clearance only.
- **E1_1001 qualification evidence.**
  - E1_1001 is development data (used in P0 and in M's design).
  - Its detector identity is not recorded in the legacy output.
  - Its detector stride is 1 and it is evaluated on even frames.
- **M diagnostics.** No least-squares status code is available from frozen M. Yaw error does not separate ambiguity from a wrong fit. Truncated forklift boxes are ill-conditioned.
- **Measurand.** Nominal footprint only. Tines, off-floor feet and articulation are outside it.
- **Reference-box arm.** It is not physical ground truth; detector-arm differences are not only localisation error.
- **Untracked previews.** These cannot be excluded.
- **Grounding DINO** is an exploratory shared detector, not the registered S2. S2 is reported as matched-frame counts only.
- **Real-world performance** is unvalidated.

## 8. Expected computational requirements

These are measured on E1_1001 on this 4-core CPU:

| Step | Per clip | Four clips |
|---|---|---|
| Rendering (Cycles CPU, 8 samples, 50 %, 2 views × 100 frames) | ≈ 41 min (≈ 14.5 s ceiling + 10.7 s eye per frame) | ≈ 2.7 h |
| Staging | < 1 min | < 5 min |
| Grounding DINO, stride 2 (≈ 21.5 s ceiling, ≈ 18.0 s eye per frame) | ≈ 33 min | ≈ 2.2 h |
| Registered S2 (YOLO-World, all frames, ≈ 0.45 s per frame) | ≈ 2 min | ≈ 8 min |
| Evaluation (gate + all arms) | ≈ 40 s | ≈ 3 min |

Total ≈ 5 h of local CPU. No download, paid service or install is needed: the weights are local and hashed. Disk use is about 0.5 GB per rendered clip, in `out/` (git-ignored).

Run order once released:
1. `render_batch.sh E1:1014 E1:1016 E1:1021 E1:1023` (writes each clip's reference seal at render time)
1b. `x4_reference_seal.py record` on the four clips, then commit `x4_reference_seals.json` (execution-gate correction C; see `X4_execution_gate_corrections.md`)
2. `p0_stage.py` on the four clips
3. `P0_GD_STRIDE=2 p0_detect.py <staged clip> gd s2` for each clip
4. `x4_stage2.py held_out`
5. `x4_stage2_recompute.py research/m1c/x4/stage2/held_out`
