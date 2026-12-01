# X4 Stage 2: execution-gate corrections A to C (verification package)

**Author:** Claude Code (Opus; no Fable). **Date:** 2026-11-30. **Authority:** Owner directive "X4 — Final Execution-Gate Corrections", issued on the independent Codex verification of `0bdcf4c`.

**Status.** STOP before rendering and detector inference; D-75 stays open. Exploratory synthetic evidence; nothing is validated. No Stage 2 seed has been rendered, staged or detected.

The directive accepted the following, and this package does not reopen them:
- the pixel adapter (`image_extent_to_m_domain`) is retained;
- X4-01 and X4-03 to X4-07 are closed within Codex's qualifications.

X4-02 was the only blocking finding. Three corrections address it: A (the manifest), B (the S2 records) and C (the reference artifacts).

## 1. Commit identity

| Item | Value |
|---|---|
| Branch / worktree | `m1c2-claude` / `ai-surveillance--m1c2-claude` |
| Code, manifest, tests, seal record, approval pin | `bf63cf5` |
| Qualification re-run (from a clean tree at `bf63cf5`), this package, records | the child of `bf63cf5` (commit "[CLAUDE] M1c X4 Stage 2 execution-gate package …") |
| Method M `src/rq1/measure/model_fit.py` | unchanged, SHA-256 `48da99bf…e393` (freeze `bdee7e7`) |
| Seeds declaration `x4_stage2_seeds.json` | unchanged, SHA-256 `90e346a5…274f` |

## 2. Approved manifest digest and its independent enforcement

- **Manifest:** `research/m1c/x4/x4_stage2_manifest.json`, version `x4-stage2-execution-v2`.
- **SHA-256:** `0fccca79d5c19e7e6d607f7a53f4a7bf72908c78b482842a6ce783b4af56edd4`.

The digest is pinned in two places, both outside the manifest:
- `research/m1c/x4/x4_stage2_approval.json`, a tracked file;
- the literal `APPROVED_MANIFEST_SHA256` in `tests/measure/test_x4_stage2.py`.

A manifest cannot pin itself: it lists the hashes of the code files, so a digest inside it would be circular.

`x4_stage2.run` applies these checks, in this order, before any clip is selected or any input is read:

1. **Manifest pin** (`check_manifest_pin`): the manifest's SHA-256 must equal the pinned digest.
2. **Clean source tree** (`check_clean_source`): `git status --porcelain --untracked-files=all` must be empty under `src/`, `research/` and `tools/`. The evaluator's own output folder is the only exclusion. So the pin, the manifest and the code are exactly the committed revision, and the pin can change only through a visible commit.
3. **Code identity** (`check_code_identity`). It covers:
   - 51 files hashed by the manifest;
   - the Method M configuration;
   - **declared-versus-runtime configuration** (`check_runtime_configuration`): the declared value must equal the value the code uses at run time for each of the following:
     - Grounding DINO thresholds (`p0_evaluate.THR['gd']`);
     - S2 thresholds (`THR['s2']`, from `rq1.perception.s2.THRESHOLDS`);
     - the IoU match rule (core and P0);
     - the mask minimum pixel count;
     - the mask colour tolerance.
4. **Loaded-module closure** (`check_loaded_modules`): every project module the process has imported must be in the frozen identity. It is checked at the start and again before results are written.

What changed in the identity relative to `0bdcf4c`:
- **16 imported modules were outside the old identity**, including `src/rq1/perception/s2.py`, the source of the S2 thresholds.
- These are now listed:
  - every module loaded by a real gate-plus-evaluation pass, including `allocation.py` and `custody/closed_lineage.py`, which are reached through the seed allowance;
  - the five JSON files that the seed allowance reads;
  - `research/m1b/zero_shot_probe.py` (detector configuration);
  - `x4_reference_seal.py`;
  - `x4_stage2_recompute.py`.
- `render_batch.sh` was already in the identity. Its hash is updated because it now writes the reference seal.

The manifest was re-frozen. Its scientific content is unchanged:
- The detector threshold map is declared in full. `load` and `boot` are added at their unchanged runtime value of 0.30; X4 does not use them.
- It now declares the S2 thresholds (0.20 / 0.05), score floor, stride, views and expected frames.
- It now declares the reference rules (min pixels 30, tolerance 0.1, the six landmarks, the seal) and each clip's reference provenance.
- Seeds, population, timeline, renderer, staging, detector vocabulary, stride, revision and weights, and Method M are unchanged.

## 3. Codex's three negative cases now fail

Each case is reproduced by a test on `bf63cf5`. All pass.

**A. Declared person threshold changed from 0.30 to 0.99** (previously accepted; runtime behaviour unchanged). Test: `test_codex_case_a_declared_person_threshold_099_is_rejected_before_population_selection`.
- **Modified manifest, original pin.** `x4_stage2.run` raises `[manifest] not the approved execution manifest: sha256 … != approved 0fccca79…`.
  - `paths_of` is a function that fails the test if it is ever called. The rejection therefore happens before any clip is selected, rendered, detected or evaluated.
  - No output folder is created.
- **Pin rewritten to match the modified manifest** (a second layer, for someone who edits both files). The run raises `declared configuration differs from the runtime configuration: detector thresholds: runtime {… 'person': 0.3 …} != manifest {… 'person': 0.99 …}`.
- Four more parametrised cases fail the same way: S2 thresholds, IoU match, mask minimum pixels and mask tolerance.
- `test_configuration_bearing_imports_are_in_the_frozen_identity` runs a clean evaluator subprocess. With `perception/s2.py` removed from the identity, the run fails with "imported module outside the frozen code identity".
- `test_a_dirty_or_untracked_source_tree_stops_the_run` covers both a modified tracked file and an untracked file.

**B. Both S2 view frame maps replaced with `{}`** (previously counted as zero detections). Test: `test_codex_case_b_empty_s2_view_maps_are_rejected`.
- The gate raises `S2 detector records missing: ceiling: 100 expected frames have no record`.
- `test_s2_valid_empty_records_pass_and_missing_or_malformed_records_fail` covers the rest:
  - a valid empty list `[]` passes and counts as `ok`: a frame with no detection;
  - each of the following fails:
    - one missing frame;
    - a score outside [0, 1];
    - a `null` record;
    - an off-timeline key;
    - a missing view;
    - a wrong score floor;
    - a wrong stride.
- `test_s2_recorded_provenance_requires_the_declared_weights` covers held-out clips, which must record the declared S2 stride and weights.
- **Behind the gate**, `x4_stage2.clip_rows` itself raises on a missing S2 record instead of the old `.get(str(k), [])` (`test_evaluator_never_reads_a_missing_s2_record_as_zero_detections`).
- The Grounding DINO frame accounting is unchanged: the qualification frame accounting is identical (section 5).

**C. A readable but substituted reference mask** (disposable copy only). Test: `test_codex_case_c_substituted_readable_reference_mask_is_rejected`.
- Eye frame 40's mask is replaced with frame 60's. The substitute is a valid PNG and `cv2` reads it. The gate raises `reference artifact hash mismatch: reference/masks/eye/frame_0040.png`.
- **Re-sealing the substitute does not help.** The gate then raises `reference seal differs from the committed digest`.
- **Further cases:**
  - `test_reference_seal_missing_unrecorded_or_mislabelled_fails` covers a missing seal, an unrecorded seal and the wrong provenance label.
  - `test_reference_completeness_is_enforced_even_when_consistently_sealed` shows that completeness does not rest on the seal: a missing landmark row is caught (`('ceiling', 51, 'wheel_rl')`), and so is a missing mask on an unevaluated odd frame.

How the reference binding works (`x4_reference_seal.py`):
- **At render time.** `render_batch.sh` writes `provenance/reference_seal.json` immediately after Blender finishes. It holds the SHA-256 of the scene spec, the renderer provenance, the landmark file and every mask (2 views × 100 frames).
- **Committed digest.** The SHA-256 of each seal is committed in `research/m1c/x4/x4_reference_seals.json` before detector inference. That file is tracked and falls under the clean-tree rule.
- **E1_1001.** It predates the seal step. It was sealed post hoc from the authorised artifacts and is labelled `post_hoc` in the manifest and the seal. Seal SHA-256: `08cf56d4…8494`.
- **The gate checks** (`check_reference`):
  - the seal equals the committed digest;
  - every sealed file is re-hashed;
  - the sealed and on-disk mask sets are exactly views × frames 0–99;
  - the landmark rows are exactly views × frames × the six declared landmarks, each well formed;
  - the renderer's `reference_rows` equals the row count;
  - the sealed scene spec equals the gated scene spec.
- **Unchanged:** reference eligibility, the measurement constructs and the visibility rules. The 30-pixel and colour-tolerance rules are only compared with their declared values.

## 4. Test results (actual)

- X4 test file, `tests/measure/test_x4_stage2.py`: 51 passed (the 35 earlier tests and 16 new ones, the parametrised cases counted once each), before the stale qualification results were removed.
  - At that point one test, the reconstruction of the committed qualification results, failed as expected. Those results predated the n = 0 paired cells. They were removed in `bf63cf5` and re-run.
- **Full suite at `bf63cf5`** (`PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider tests`): 2,954 passed, 19 skipped, exit 0.
  - The skips are the Ultralytics and `.venv-det` tests, the Colab and v2-only tests, and the qualification reconstruction test (no results at that commit).
- **Qualification re-run from a clean tree at `bf63cf5`, twice:**
  - results JSON and frame CSV byte-identical; results digest `4ee92a31…53a3`;
  - recompute: 1,450 rows, 1,711 values, 0 mismatches.
- **Full suite with the new qualification results:** see the Progress log and the commit message of the records commit; it is run twice.

## 5. Unchanged science

Compared with the `0bdcf4c` qualification run, which was already under the accepted adapter:
- The frame CSV is byte-identical: uncompressed SHA-256 `51ec82a8…e842` in both.
- `metrics`, `frame_accounting`, `availability`, `m_diagnostics` and `registered_s2` are identical.
- Every existing paired cell is identical.
- The only additions:
  - the new `eligible` and `rmse_status` fields;
  - eight paired cells that were previously dropped, now shown as **n = 0, RMSE unavailable** (`unavailable_no_common_support`): eye clearance on the `detector_matched` and `detector_full` sources, 35 eligible frames, for each of the four pairs;
  - the input-validation record (S2 record states, reference seal);
  - the manifest digest;
  - the loaded-module list.

Confirmed unchanged:
- Method M (module hash, parameters, two-pass rule, adapter);
- the detector settings (vocabulary, score floor 0.05, thresholds 0.30, stride 2, revision, weights);
- the S2 settings (0.20 / 0.05);
- the declared Stage 2 population (seeds 1014, 1016, 1021, 1023; the seeds file is byte-identical);
- the timeline.

The only change to M's inputs remains the pixel adapter, which the directive has already accepted.

## 6. Reporting corrections

- **Zero common support.** Each such case is now an explicit cell: `n = 0`, `rmse_a = rmse_b = null`, `rmse_status = unavailable_no_common_support`, with the eligible count. The independent recompute emits and checks the same cells. On E1_1001 this applies to eye-level clearance on both detector sources.
  - For B-T24, M and the other methods taken separately, the per-method cells already showed n = 0 where a method has no estimate, for example `detector_full|B-T24-S4|eye|clearance`: n = 0 of 35.
- **The largest adapter change (1.303 m) propagated through the temporal heading refit.** The case is detector full, eye view, frame 32. Frame 32's own box is inside both clipping domains and its pass-1 fit is identical (change 0.0 m). Its neighbour, frame 30, is truncated at the right border (x1 = 959.281) and its pass-1 position moved 0.029 m. Pass 2 refits at the motion heading of the pass-1 positions over ±1 evaluated frame, so frame 32's heading moved from 1.504 to 1.332 rad (≈ 9.8°), and the refit moved by 1.303 m. A border correction can therefore propagate into neighbouring estimates through the second fitting pass. The pre-execution package (X4-04) is corrected accordingly.
- **Stage 1 versus Stage 2 conventions (preserved).**
  - Stage 1 ran without the adapter: pre-audit clipping domain [0, W−1] × [0, H−1]. It used 5 samples at 10 Hz over 0.4 s.
  - Stage 2 uses the adapter: image extent [0, W] × [0, H]. It evaluates every second frame at 5 Hz, with a centred 3-sample window over 0.4 s and no bridging.
  - Production S4 differs from both: 0.5 s shifted window on every decoded frame.
  - Stage 1 results stand as executed and are not re-run.
- **Limitations.** All earlier limitations are retained (package §7). Two are added:
  - E1_1001's reference seal is post hoc, so it binds the artifacts as they stand on 30 Nov 2026, not at generation;
  - the clean-tree rule cannot prevent a committed change to the pin. It makes any such change visible in history, and the test literal must be changed with it.

## 7. Remaining blocker

No engineering blocker is known. D-75 remains open:
1. **Codex verifies corrections A to C independently.**
2. **The Owner releases the ≈ 5 h Stage 2 compute.** Once released, the run order gains one step: after rendering, record the four seal digests (`x4_reference_seal.py record …`) and commit them before staging and detector inference.

**STOP before rendering and detector inference.**

## 8. Final S2 artifact validation correction (30 Nov 2026)

**Authority.** Owner directive "X4 — Final S2 Artifact Validation Correction". Manifest integrity (A) and reference integrity (C) are accepted as closed. The only open item was the semantics of the S2 detection records.

**The existing contract, inspected in full.** The writer is `p0_detect.yolo_world`:
- it predicts with `conf = SCORE_MIN` (0.05) and the classes set to `zero_shot_probe.CLASSES` = (person, forklift);
- it writes exactly `{class, box, score}` per detection, with `box` as Ultralytics xyxy pixels clipped to the image.

The manifest's `s2` section declares the same vocabulary, score floor, views, stride and frames. The authorised E1_1001 S2 artifact conforms to all of it:
- 134 detections (66 person, 68 forklift), every one with exactly the three fields;
- float boxes, all inside [0, 960] × [0, 540];
- scores from 0.0509 to 0.857;
- 88 valid empty frames.

**Gaps at `0c1e3a7`.** The record check (`core.detector_record`) enforced the list structure, finite boxes with positive extent, and scores in [0, 1]. It did not enforce:
- the class vocabulary: an undeclared class passed the gate and `p0_evaluate.dets` then dropped it silently;
- the exact field set;
- the score floor;
- boolean values posing as numbers;
- the image extent of the box.

**Correction (`55d5aee`).** `x4_s2_validate.s2_detection_problem` and `s2_record` now enforce the contract, and the gate stops on the first violation with its frame and detection index:
- exactly the fields class, box, score;
- class a string in `s2.classes`, with no remapping;
- box: 4 finite non-bool numbers, x0 < x1, y0 < y1, inside the staged image extent [0, W] × [0, H];
- score: a finite non-bool number in [0.05, 1].

A valid empty list is still a frame with no detection. `x4_stage2.clip_rows` applies the same check behind the gate.

The contract is declared as `s2.record_contract` in the manifest. The Grounding DINO path is not touched: its six-class vocabulary, `CLASS_MAP` and the frame accounting already verified are unchanged. No requirement was added beyond what the writer and the manifest already fix.

**Verification.** 25 new tests on disposable E1_1001 copies, all passing:

| Required demonstration | Test | Result |
|---|---|---|
| Only unknown classes | `test_s2_artifact_with_only_unknown_classes_is_rejected` (all 134 detections relabelled `truck`) | rejected: `undeclared class 'truck'` |
| Valid and unknown classes together | `test_s2_record_with_valid_and_unknown_classes_is_rejected` (person, forklift, pallet) | rejected: `eye frame 10: detection 2: undeclared class 'pallet'` |
| Valid person / forklift / empty | `test_s2_valid_person_forklift_and_empty_records_are_accepted` (including a box on the full image extent with integer values) | accepted; 100 / 100 records ok per view |
| Other contract violations | `test_s2_detection_breaking_the_existing_record_contract_is_rejected`, 19 cases: extra field, missing field, non-string class, case-changed class, string box, 3-number box, NaN, bool coordinate, inverted extent, zero extent, negative x0, x1 > W, y1 > H, score below the floor, score > 1, infinite score, bool score, string score, non-object detection; plus `test_s2_frame_record_that_is_not_a_list_is_rejected` | each rejected with its reason |
| Rejection before scientific evaluation | `test_s2_unknown_class_stops_the_run_before_scientific_evaluation`: through `x4_stage2.run` with the approved manifest; `clip_rows` replaced by a function that fails the test | rejected by the gate; `clip_rows` never called; no output folder |
| Defence in depth | `test_evaluator_rejects_an_unknown_s2_class_even_behind_the_gate` | `clip_rows` raises instead of filtering |

**Test results.**
- X4 test file: 76 passed.
- Full suite at `55d5aee`: 2,980 passed, 18 skipped.
- Run twice with the records: see the commit message.

**Re-frozen manifest.** SHA-256 `d6104bc7197944d0b641c858fed16c474980abc571c06b131a3699a2e7080fe0`, pinned in `x4_stage2_approval.json` and the test literal. The manifest diff is the `s2.record_contract` text and the hashes of `x4_s2_validate.py` and `x4_stage2.py`. This supersedes the digest in section 2.

**Unchanged scientific outputs.** The E1_1001 qualification was re-run from a clean tree at `55d5aee`, twice:
- byte-identical; digest `35ac93e5…9c59`;
- recompute: 1,711 values, 0 mismatches;
- compared with the `0c1e3a7` results, `metrics`, `paired`, `frame_accounting`, `availability`, `m_diagnostics`, `registered_s2` and the frame CSV are identical;
- only provenance differs: commit, manifest digest, code hashes, digest.

Unchanged: Method M, the pixel adapter, detector thresholds and settings, scientific definitions, reference eligibility, the four declared seeds and the protected populations.

**Remaining.** D-75 stays open for the narrow Codex verification of this correction, then the Owner's compute release. STOP before rendering and detector inference.
