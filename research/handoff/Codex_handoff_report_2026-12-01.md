# PwP · RQ1 handoff to the incoming project partner
**1 December 2026 | Worker–forklift proximity (E1) and elevated-load exposure (E2)**

The project has three different entry points. For deterministic contract verification use main. For the scientific record use the instrument branches. For a live walkthrough use the preserved W-03 build. Checking out main alone gives you the M0 fixture instrument and a Colab notebook. It will not give you the December research or demo. This handoff adds documentation only.

| Purpose | Read this revision | First evidence to open |
|---|---|---|
| Main code baseline (subsequent documentation at `77d07bc`) | `fb2a1de`, after PR #1 at `5c39b51` | [M0 acceptance and artifact identities](https://github.com/nahomaron/ai-surveillance/blob/fb2a1de/reports/M0_report.md) |
| A · Historical E1 study and Codex integrity work | `m0-implementation` at `bcb8177` | [Frozen study results and defect disclosure](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/writeup_v2.md) |
| A · Measurement experiments through today | `m1c2-claude` at `c9b1c40` | [Four-scene X4 report and evidence package](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/X4_stage2_report.md) |
| B · Operational demonstration | `70d7b0c` on the v02 review lineage | [W-03 guide](https://github.com/nahomaron/ai-surveillance/blob/70d7b0c/research/workflow/W-03_demo_guide.md) |
| B · Later presentation changes | `v03` at `dad3eae` | [Contribution register](https://github.com/nahomaron/ai-surveillance/blob/dad3eae/docs/AGENT_CONTRIBUTIONS.md) |

**Evidence convention.** A path or hash is a checked repository file or Git record. Paths in a row inherit its revision, scope and status. Command evidence is identified separately. Decisions are attributed to the role named in the register. Agent names in Git alone do not establish ownership of a scientific decision. No claim below depends on session memory. First unrecorded conversation, exact historical shell arguments where absent, private approvals outside the repository, and actual delivery of the live presentation: **UNKNOWN**. Branch evidence above was checked with `git log --all`, `git worktree list`, `git ls-tree`, and the files linked in the table.

## Where the project stands

**E1.** The registered synthetic test measured candidate agreement with a simulator rule. It also measured position and speed error. Exact repeatability passed. The two position criteria and the speed criterion failed even with oracle boxes and identities (column B). Column C introduces detector, tracking and matching losses. Its geometry statistics use fewer object-frames. High candidate agreement in A does not establish physical accuracy. The December experiment improves some ceiling estimates on four scenes, with poor eye-level performance and no event evaluation. [v2 results](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/test_results.json) · [X4 conclusions](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/X4_stage2_report.md)

**E2.** Fixture exports, synthetic load geometry, reference-input occupancy experiments and a workflow example exist. P0 could not recover automated worker positions under the load or load height. X3's intervals depend on assumed motion limits and empirically estimated error margins. Neither the projected rectangle nor the report on scene E2_2006 establishes a validated elevated-load event. Automated E2 exposure accuracy, real-world performance, and independent human construct validity are **NOT RUN** in the cited evidence. [P0 record](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/P0_record.md) · [X3 record](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/X3_record.md) · [E2 scope and approvals](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/docs/plan/Measurement_Improvement_and_Scientific_Validation_Plan.md)

## Chronology and ownership

Dates below are recorded project dates. The rows through D-66 are inherited project history. Earliest attributable Codex work found in Git is 27 November.

| 2026 | Milestone and evidence |
|---|---|
| Nov 8–10 | E-1.2.1 frozen Nov 8. Initial Git commit Nov 9 (`076228e`). S-01/S-02 environment and skeleton, T-01 schema, T-02 identity, T-03/04 fixtures, T-05 registration, T-07 E2 feasibility. See `docs/contract/RQ1_Contract_Reference_E-1.2.1_FROZEN.md`, `reports/M0_report.md`, `db58389`, `168811f`. |
| Nov 11–12 | T-06 and T-08–16 supplied decode/time support, substrate, events, leakage groups and sampling, validation store, matching, estimators, fitness and export. M0 at `e6072ef`, Owner accepted D-19 at `155fd35`; main PR #1. See M0 report §§1–5. |
| Nov 12–17 | T-17/17b qualification, T-18 adapters, T-19 frame quality, T-20 v1 preregistration (`566fe76`), T-21 validation. D-38 limited sweeps and D-39 removed infeasible SmartSpaces event reference work. SDG 226 cameras; SmartSpaces 19 cameras in one group. AR-60 accelerated evaluation. `WORKPLAN.md` T-17–21, `reports/M1a_report.md`, `7812832`. |
| Nov 19–22 | D-42/43 zero-shot feasibility and licence, D-45 T-22/23/23s/25p detector and tracker pilot, D-47 C′ diagnostic, D-50 closeout. Separate review branch introduced T22 blind review and T23 manager workflow (D-44/46/48/49/51/52). See `533d2ff`, `29cf9f1`, `335930b`, `42957f2`, `748bafc`, `5b2f605`, `89aeba0`; November 21 main notebook `fb2a1de`. |
| Nov 23–26 | D-53–61 tuning diagnostics, tracker selection, T24 anchors and resolution gate, T25 stitching/continuity, D-59/60 SmartSpaces qualification and layout addendum (`dbe74a0`). v2 frozen at 2026-11-26T14:29:25Z, analysis `226ea7b`, freeze `309408d`. D-63 window lock / Colab staging, D-64 test-only manifest. `WORKPLAN.md` T-26 through T-29, `docs/preregistration/`. |
| Nov 27 | T-29 reporting run at `d20fb82` exposed stitched-ID lookup defect; D-65 authorized one rerun at `107f14b`. Test executed once at `f5e7d28`. D-66 closed the test; post hoc insufficient-evidence decomposition used tuning only. `research/v2/writeup_v2.md`, `DECISIONS_NEEDED.md` D-65/66. |
| Nov 27 | **Codex** T-30 roadmap and governance (`0392e82`); T-31 part 1 / WP-21 integrity implementation (`bcb8177`). D-67 mandate, D-69 clarifications, CR-043 corrections, CR-044 future definitions, AR-75. Planned T-32/WP-22 shared references, T-33/WP-23 E1 and WP-24 E2, T-34/WP-25 blind review, T-35/WP-26 evidence package and D-68 confirmatory gate. Planning those packages did not complete them. `docs/AGENT_CONTRIBUTIONS.md`, `WORKPLAN.md` T-30/31. |
| Nov 28 | **Codex** independently reviewed M1c.0/.1, T-31–33, allocation, X1/X2/R0 and D-70/71 custody. Code and review at `b7706a4`, archive binding at `09f4f56`. Claude integrated review, developed P0 and X3 at `2e98e5e`. See `research/m1c/CODEX_INDEPENDENT_REVIEW.md` and `custody/RECONCILIATION.md` under that directory. |
| Nov 29–30 | **Codex** reviewed D-71.4 safeguards port `9a4ac5e`, fixed loader/stream/store boundaries at `dee2278`, documented follow-up at `97de2cd`. Claude's independent review `0b35781` found residual defects. Owner D-72 approved isolated renders, Claude integrated at `739e7a5` and delivered W-03/W-04 at `1bed461`. Asset-realism decision previously called D-72 is D-73. See `research/workflow/` and v02 decision register. |
| Nov 30–Dec 1 | D-74 authorized bounded X4 on workstream A. Owner recorded Codex's conditional Stage 1 review and subsequent verification of manifest integrity, S2 semantics and reference seals. Claude implemented corrections (`f815c45`, `bf63cf5`, `55d5aee`). Owner accepted final verification at D-75 (`0d97870`); seals committed `4ee5fb7` before detection, results `c9b1c40`. Claude's V-03 UI restyle `dad3eae` is separate. See `DECISIONS_NEEDED.md` D-74/75 on the X4 branch and V-03 contribution register. |

## Decisions I made within the contract

| Codex implementation or review decision | Reason, alternative and observed outcome |
|---|---|
| Make D-66 closure terminal at active entry points. Verify digests of the references actually consumed, audit input availability by enabled rule, isolate caches and label development output. | The historical readiness mechanism could admit already-closed runs, compare an unrelated digest, or pass an M-only state check. Replaced two regressions that read closed content with independent fixtures. Applicable entry points include v2 runner/aggregate/report, legacy S0/T17 readers, pilot, Colab and the per-frame S5 hook. Stored study outputs preserved. `bcb8177:WORKPLAN.md` T-31, CR-043, AR-75; exact file list via `git show --name-only bcb8177`. |
| Require inventory, verified restore, detach and image-identity proof for custody. | A successful text filter after a failed copy/verification command could authorize removal. Codex required manifest coverage, independent restore, link checks, resumable removal and UUID-bound receipt. Tested on disposable synthetic data and native encrypted storage. Production transfer **UNKNOWN**; reconciled release evidence absent from the checked record. `09f4f56:research/m1c/custody/CODEX_CUSTODY.md`, `c9b1c40:research/m1c/custody/RECONCILIATION.md`. |
| Test the staged source tree offline and bind the R0 camera to the actual RGB dimensions. | A successful trailing command had masked a failed test; a Python fixture starts after collection and cannot contain every subprocess. Codex changed the test/commit scripts, constrained legacy loaders, refused linked inference members, and scaled 1920×1080 intrinsics to 960×540. All 400 PNG headers agreed; maximum recorded scaled reprojection discrepancy 0.00033 px. Camera-coordinate correction affects development estimates; it was never applied to historical v2 outputs. `b7706a4:research/m1c/CODEX_INDEPENDENT_REVIEW.md`. |
| Check review input provenance before opening artifacts and media. | Session tokens authorize a user operation but give no evidence about file ancestry. Added guards at review frame, stream, store, workflow demo/clip and evidence reads, rejecting ambiguous multiply linked inputs. Eight new cases failed before the patch and passed after. Independent review still found a check/open race and an unconfined media path. Mixed legacy S0 ancestry remains unresolved. `97de2cd:research/workflow/CODEX_D72_SAFEGUARDS_REVIEW.md`, `0b35781:research/workflow/D72_STEP0_INDEPENDENT_SAFEGUARD_AND_SOURCE_GATE_ASSESSMENT.md`. |
| Challenge E2 bounds and X4 evidence gates before accepting scientific interpretations. | Two hand-defined cases reversed the putative enclosure (0 s upper against 0.1 s true, and 0.1 s lower against zero true). I recommended retaining unknown worker/load support and testing error and motion assumptions. For X4, the Owner retained the pixel-domain adapter and required complete S2 frame accounting, pinned manifest and pre-detection seals. Claude authored the X3/X4 implementations. `c9b1c40:research/m1c/CODEX_INDEPENDENT_REVIEW.md`, `DECISIONS_NEEDED.md` D-75. |

## Contract changes and their effect on measurement

| Baseline and authority | What changed | Effect on units, denominator, population or interpretation |
|---|---|---|
| Package E → E.1 → errata → E-1.2.1, frozen Nov 8 | Consolidation §§0.1–0.2 replaces decode-order time and frame-count durations with presentation timelines and support. CN-9 restores signed gap divided by person box height. E2 episodes/labels superseded. Personal approver of each consolidation: UNKNOWN. | Timeline seconds and integer microsecond identity keys serve different purposes. CN-9 changes the normalization denominator from image height. E2 measures have no approved event taxonomy. See `docs/contract/RQ1_Contract_Reference_E-1.2.1_FROZEN.md`. |
| Appendix T and v1, Architect rulings and Owner decisions | Time support (D-4 onward), S4/S5 definitions, matching, paired estimands and real-data/validation restrictions were added through change control. D-35 froze leakage-group splits; D-38/39 bounded the computation. | Changes to definitions and reference support are versioned. SmartSpaces EV-M1–8, CM-02 and CM-06 **NOT RUN** in v1. One SmartSpaces validation group cannot support meaningful new-session uncertainty. See `docs/contract/RQ1_Contract_Appendix_T_E-1.2.3.md`, `docs/preregistration_FROZEN.md`, M1a report. |
| D-45 Owner with Architect pilot spec | Fixed YOLO-World v2-s person 0.20 / forklift 0.05; Grounding DINO tiny 0.45 on the frame check only. Default tracker, bridge limit 15 eligible frames. Probe choices accepted. | Excluded 20 threshold-probe cameras from the 206-camera validation pilot. No test access or new acceptance criterion. C matches only identity-associated object-frames; B has oracle identities. D-47 C′ diagnostic changed track intake, yielding different coverage. See D-45/47 and `reports/M1b_pilot_report.md`. |
| D-54/56/58/61 v2; D-63/64/65 execution | T24/T25 opt-in geometry, stitching and temporal continuity. T25 defines m_gap in seconds. New frozen configurations and rule references. D-60 added a distinct layout-holdout/reserve allocation. CR-042 corrected S5 lookup from stitched identity to member-track state on that member's frames. | Split, windows, thresholds, S4 geometry and criteria unchanged **by CR-042**. Detector rule inputs changed. The pooled BL-6 reporting EV-M1, EV-M2 and EV-M7 are identical in the two JSON files. The defective run remains labelled. Reporting had prior pilot exposure and is held out only from v2 tuning. D-66 permanently closed historical test. D-69 clarified EV-M7 wording (false + duplicate candidates per usable synthetic camera-hour). See `research/v2/writeup_v2.md`, `docs/preregistration/freeze_record_X0b-A1.json`, `docs/preregistration_v2_FROZEN.md`. |
| T22 blind review, D-44/46, CR-027/028; T23 workflow, D-48/49/51, CR-030/031 | Review added human timing and exposure exclusions. Workflow introduced manager decisions, cross-store registry, review namespace, as-of state and grouping/split rules. Scoped merge `5b2f605`; historical artifact read-back 7,473/7,473 (`0cbc5ee`). | T22 draws and EV-M12 consume reference adjudications only. T23 works in reports/cases. I7 uses monitored area-hours, I8 categorizes human reports, I9 uses cases × 200,000 / entered hours worked. Workflow counts do not enter E1 reference matching. See Appendix T §§T22–23.28 and `research/workflow/W-02_report.md`. |
| D-72 Owner demo exception, AR-78–80 | Temporarily allowed review UI work and exploratory detector, preserved original stores, authorized an isolated R0 source; deferred mixed-S0 custody. | Demo source, detector and grouping affect displayed report counts. No historical dataset split or instrument denominator changed. Demo provenance says `code_commit: uncommitted`; accepted for this build. CR-038 video-timebase fix remains requisite for formal event evaluation. See `70d7b0c:DECISIONS_NEEDED.md` D-72. |
| D-74/75 Owner research exception | X4 image-extent adapter fixes an edge convention; changes near-boundary Method M estimates. Pinned comparator, timeline and sealed references. | New development experiment, four scene units, metrics by view and source, paired changes only on common frames. No alteration of v2, demo or E2. See `c9b1c40:research/m1c/x4/X4_execution_gate_corrections.md` and D-75. |

## Results and denominators

**MEASURED** means a committed observed output, including retrospective diagnostics and test results. **ESTIMATED** denotes a projection. **NOT RUN** denotes an explicitly absent evaluation. An unknown historical invocation stays **UNKNOWN**. Values in the following tables are read from the JSON with decimal parsing. The linked machine tables retain every stratum, count, null, interval and recorded digit, including cells omitted from the printed study reports. The numerical evidence index at the end gives the producer or records an unknown invocation. No sealed camera was opened to assemble this report.

### A · E1 support before the v2 freeze

CM-03 measures matched worker–forklift **pair-time** over reference-visible pair-time. Losing the forklift loses the interaction even if the person is tracked. Values below are MEASURED. M1a uses v1 oracle perception. Pilot C uses the D-45 detector and default tracker, C′ the D-47 tracker diagnostic. Their common pilot has 206 validation cameras in 24 leakage groups. Source keys are `cm` and `cm[column]` in the files shown.

| Dataset / column and output | Evidence class | Numerator (s) | Denominator (s) | CM-03 | Target B |
|---|---|---|---|---|---|
| SDG validation, oracle · `research/m1a/results_sdg.json` | detected | 1963.2666666666619 | 1963.2666666666619 | 1.0 | [1.0, 1.0] |
| SDG validation, oracle · `research/m1a/results_sdg.json` | detected_plus_inferred | 1963.2666666666619 | 1963.2666666666619 | 1.0 | [1.0, 1.0] |
| SmartSpaces validation, oracle · `research/m1a/results_smartspaces.json` | detected | 104607.73333334387 | 184589.76666668436 | 0.5667038602537221 | [0.5667038602537221, 0.5667038602537221] |
| SmartSpaces validation, oracle · `research/m1a/results_smartspaces.json` | detected_plus_inferred | 104607.73333334387 | 184589.76666668436 | 0.5667038602537221 | [0.5667038602537221, 0.5667038602537221] |
| SDG pilot C · `research/m1b/pilot_results.json` | detected | 220.16666666666617 | 1784.633333333329 | 0.12336801210332658 | [0.09949680561774125, 0.1500447403382042] |
| SDG pilot C · `research/m1b/pilot_results.json` | detected_plus_inferred | 234.9333333333328 | 1784.633333333329 | 0.13164235417172532 | [0.10628300569050425, 0.15920658985793495] |
| SDG pilot C′ · `research/m1b/pilot_results_cprime.json` | detected | 158.86666666666633 | 1784.633333333329 | 0.08901921963428532 | [0.06926908535514226, 0.11226965247587306] |
| SDG pilot C′ · `research/m1b/pilot_results_cprime.json` | detected_plus_inferred | 209.3333333333329 | 1784.633333333329 | 0.11729767085675867 | [0.09286363142788498, 0.14385690482432076] |

### A · What changed across the oracle, pilot and tuning runs

MEASURED. These rows use the BL-6 rule reference and the population named in the first column. Comparisons across different populations are descriptive. Source keys are `ev` in the two M1a/pilot results and `tuning_116.all` in the D-54 result.

| Population | Path | EV-M1 | EV-M2 |
|---|---|---|---|
| v1 SDG validation, 226 cameras | Oracle | 0.9966996699669967 | 0.9467084639498433 |
| D-45/47 SDG pilot, 206 cameras | A | 0.9964539007092199 | 0.9493243243243243 |
| D-45/47 SDG pilot, 206 cameras | B | 0.7446808510638298 | 0.5497382198952879 |
| D-45/47 SDG pilot, 206 cameras | C | 0.1099290780141844 | 0.21830985915492956 |
| D-45/47 SDG pilot, 206 cameras | C' | 0.07446808510638298 | 0.14893617021276595 |
| D-54 SDG tuning, 116 cameras | A (stored) | 1.0 | 0.9440559440559441 |
| D-54 SDG tuning, 116 cameras | B-tune (stored B) | 0.7925925925925926 | 0.5047169811320755 |
| D-54 SDG tuning, 116 cameras | C-pkg | 0.5259259259259259 | 0.3333333333333333 |
| D-54 SDG tuning, 116 cameras | C-v2 | 0.5777777777777777 | 0.3291139240506329 |

Sources: `research/m1a/results_sdg.json`, `research/m1b/{pilot_results,pilot_results_cprime,d54_c_v2_tune}.json` at `bcb8177`.

### A · Frozen E1 study

MEASURED on synthetic SDG, E-1.2.26, preregistration v2, BL-6, temporal IoU 0.3. A uses simulated positions, B oracle boxes and calibrated geometry, C detected boxes and stitched tracks. EV-M1 divides matches by assessable reference events. EV-M2 divides matched system events by system candidates. EV-M7 divides false plus duplicate candidates by usable synthetic camera-hours. Target A describes sampled windows and Target B resamples leakage groups (2,000 draws, seed 2026111402, 95%). Source for each row is `research/v2/<partition>_results.json`, keys `decomposition` and `headline`. The first reporting run remains MEASURED with a known defect. Its C values must retain that label.

| Partition / source | Column | EV-M1 | EV-M2 | EV-M7 | False + duplicate | Camera-hours |
|---|---|---|---|---|---|---|
| reporting | A | 0.990909090909091 | 0.990909090909091 | 3.2776934749620716 | 1 | 0.30509259259259186 |
| reporting | B | 0.9818181818181818 | 0.972972972972973 | 9.833080424886214 | 3 | 0.30509259259259186 |
| reporting | C | 0.7363636363636363 | 0.5704225352112676 | 199.93930197268637 | 61 | 0.30509259259259186 |
| reporting_rerun | A | 0.990909090909091 | 0.990909090909091 | 3.2776934749620716 | 1 | 0.30509259259259186 |
| reporting_rerun | B | 0.9818181818181818 | 0.972972972972973 | 9.833080424886214 | 3 | 0.30509259259259186 |
| reporting_rerun | C | 0.7363636363636363 | 0.5704225352112676 | 199.93930197268637 | 61 | 0.30509259259259186 |
| test | A | 0.9893842887473461 | 0.9568788501026694 | 16.063460585027308 | 21 | 1.3073148148148115 |
| test | B | 0.9830148619957537 | 0.9353535353535354 | 24.47765422480352 | 32 | 1.3073148148148115 |
| test | C | 0.7515923566878981 | 0.6188811188811189 | 166.75401940647396 | 218 | 1.3073148148148115 |

**Registered decisions (MEASURED).** Only the final test qualifies for these accuracy decisions. Source: `bcb8177:research/v2/test_results.json`, array `criteria`. GV-04 uses a same-source prior and its pass is circular.

| Criterion | Unit | Target | Value | Target B interval | Decision |
|---|---|---|---|---|---|
| C1-MR-01 | fraction | 1.0 | 1.0 | — | met |
| C2-GV-01-ceiling | m | 0.25 | 0.4337582254159231 | [0.4072245331248718, 0.46296084521167613] | not_met |
| C2-GV-01-eye_level | m | 0.25 | 0.7748180747561119 | [0.6848791321380224, 0.8618394659543097] | not_met |
| C3-GV-07 | m/s | 0.15 | 0.9394719091805848 | [0.8259742239772184, 1.0413899947572582] | not_met |
| C4-GV-04 | m | 0.1 | 0.0003438567924869042 | [0.00032022642998220485, 0.0003682317689734145] | met |

Test C, by viewpoint, MEASURED. Same source, `headline.table`. CM-03 in frozen reporting/test: **NOT RUN** (no CM series in these outputs).

| View | Cameras | EV-M1 [Target B] | EV-M2 [Target B] | EV-M7 [Target B] |
|---|---|---|---|---|
| all | 471 | 0.7515923566878981 [0.6885431411808531, 0.8056155507559395] | 0.6188811188811189 [0.5771924183448977, 0.6603153534752579] | 166.75401940647396 [140.33946642040752, 192.80423511921657] |
| ceiling | 235 | 0.9319148936170213 [0.8638297872340426, 0.9829787234042553] | 0.7251655629139073 [0.6833778635157945, 0.7679180887372014] | 127.14893617021309 [101.1063829787237, 154.7234042553196] |
| eye_level | 236 | 0.5720338983050848 [0.49572649572649574, 0.641372490178961] | 0.5 [0.43164229485976435, 0.5673497732426304] | 206.25265242608623 [165.30615390555104, 247.54678659374747] |

### A · Generated scenes, X4 Stage 2

MEASURED on seeds 1014, 1016, 1021 and 1023 (development A/B). Each scene contributed two views and 50 evaluated frames at 5 Hz. Source: `c9b1c40:research/m1c/x4/stage2/held_out/x4_stage2_results.json`, key `metrics`. DINO is exploratory. B-T24-S4 is the clearance comparator with production kinematics and disc rule, without the full S4 tracking/bridging context. Each RMSE below uses its method's available frames. The file's `paired` table gives common-support comparisons. Eye-level tails and ceiling misses materially limit coverage.

| Input | View | Quantity | Method | Available / eligible | RMSE (m or m/s for speed) |
|---|---|---|---|---|---|
| detector_full | ceiling | clearance | B-T24-S4 | 115 / 177 | 1.7832904830858745 |
| detector_full | eye | clearance | B-T24-S4 | 0 / 141 | — |
| detector_full | ceiling | clearance | M | 115 / 177 | 0.7511617185676264 |
| detector_full | ceiling | forklift_pos | M | 200 / 200 | 1.6024705847539356 |
| detector_full | ceiling | forklift_speed | M | 192 / 200 | 3.0666081601090807 |
| detector_full | ceiling | person_pos | M | 115 / 177 | 0.10963874706875681 |
| detector_full | ceiling | person_speed | M | 87 / 177 | 0.16997518750781687 |
| detector_full | eye | clearance | M | 98 / 141 | 4.041223058370336 |
| detector_full | eye | forklift_pos | M | 198 / 200 | 3.529886222812563 |
| detector_full | eye | forklift_speed | M | 187 / 200 | 3.0802720829673715 |
| detector_full | eye | person_pos | M | 99 / 141 | 4.47026932129189 |
| detector_full | eye | person_speed | M | 71 / 141 | 7.130856444888663 |
| reference_box | ceiling | clearance | B-T24-S4 | 177 / 177 | 1.1589414078634481 |
| reference_box | eye | clearance | B-T24-S4 | 0 / 141 | — |
| reference_box | ceiling | clearance | M | 171 / 177 | 0.521418557481349 |
| reference_box | ceiling | forklift_pos | M | 194 / 200 | 0.6352248467916274 |
| reference_box | ceiling | forklift_speed | M | 186 / 200 | 0.7365254784061408 |
| reference_box | ceiling | person_pos | M | 177 / 177 | 0.1222533505536366 |
| reference_box | ceiling | person_speed | M | 165 / 177 | 0.17317525936516978 |
| reference_box | eye | clearance | M | 141 / 141 | 5.67114275233401 |
| reference_box | eye | forklift_pos | M | 200 / 200 | 1.8858550423988658 |
| reference_box | eye | forklift_speed | M | 192 / 200 | 3.7240608216743194 |
| reference_box | eye | person_pos | M | 141 / 141 | 5.059167001884023 |
| reference_box | eye | person_speed | M | 130 / 141 | 9.335599074918086 |

These four seed-held-out cases share the generator, assets and layout families. The independent unit is the scene. Registered S2 matched the top ceiling forklift in 4, 3, 0 and 0 of 50 frames per scene. The frozen Method M has no temporal event logic in X4. Candidate-event improvement **NOT RUN**. Recompute on 1 December from the committed 5,800-row CSV returned `values_checked: 2380, mismatches: 0, first: []`. Bootstrap CIs were outside that recompute. [Evaluator and recompute contract](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage2_recompute.py)

### B · Operational outputs

| Status | Population, config and command source | Output and interpretation |
|---|---|---|
| MEASURED | W-01, nine D-35 runs from the D-45 pilot, seed 2026111903, T23.11; build in `research/workflow/W-01_report.md` | `out/review/demo_20261119/demo_manifest.json`; 3 simulated establishments, 9 areas, 8 AI reports, 15 member episodes and 15 evidence clips. Published per-run counts in W-01. |
| MEASURED | W-02 historical read-back, execution at `0cbc5ee`; `research/workflow/w02_readback.py` | 7,473/7,473 artifact read-backs. Detailed rows in `research/workflow/w02_readback.jsonl`. This checks compatibility. |
| MEASURED | W-03 R0 detector and oracle, two 10 s synthetic scenes, seed 2026112901, exact commands below | Each store begins with 1 establishment, 2 areas and 2 pending reports. Detector E1/E2 reports have 3/1 members; oracle E1/E2 have 2/1. Registered detector produced only H/PC episodes and zero reviewable reports. W-03 guide and W-04 brief at `70d7b0c`. |
| ESTIMATED | W-03 clearance per member, T24 on camera boxes | Displayed camera estimates, particularly uncertain at eye level. Numeric values for a specific live store are UNKNOWN here. No new store was opened. |
| NOT RUN | Live establishment performance, incident frequency, hours worked, human-reviewed accuracy or prospectively validated E2 | No such result in W-03/W-04 or X4. Workflow indicators I1–I9 and synthetic user actions have no place in instrument performance tables. |

### Exact result and command register

Each linked file is the full result table at the stated commit. Rows sharing a family inherit the dataset/split/config below unless a file identifies a narrower slice. Open the JSON to inspect each metric with its recorded numerator, denominator, configuration, interval, eligibility or null reason where supplied. Many producers have a documented CLI but no retained shell transcript. In those cases the CLI is a reproduction interface and the exact command historically typed is **UNKNOWN**.

| Family | Dataset, config, runner and output scope |
|---|---|
| Qualification and M0 | Dataset and draw manifests under `research/datasets/part3/`, D-59 layout screen under `part5/`. M0 fixture results and twelve IDs in `reports/M0_report.md` §§2–4, command below. Fixture strength and status-board counts there are implementation checks. |
| M1a | v1 validation SDG / SmartSpaces, ORACLE-S3, BL-2..6. `run_m1a.py`, then `evaluate_m1a.py <dataset> run1 cameras 1` and `evaluate_m1a.py <dataset> run1 aggregate`. GV, CM, EV, MR, strata, sweeps, paired effects, error diagnosis, repeatability and optional measurements in the records below. SmartSpaces EV and sweeps excluded per D-38/39. See `reports/M1a_report.md` for metric-specific scope. |
| M1b | D-42 probe (100 SDG validation frames, seed 2026111901), D-45 206-camera pilot, D-47 C′. `run_pilot.py`, `evaluate_pilot.py cameras` then `aggregate`; `cameras-cprime` then `aggregate-cprime` for C′. Seed 2026111902 for held-out frame check. Tuning-only D1–D5, D-54/55/57/58/61 diagnostics use camera sets in `v2_camera_sets.json`; file-specific producer and grids below. |
| v2 | 116 tuning, 110 reporting in 11 groups, 471 test in 48. Archived `run_v2.py run reporting`, `run reporting_rerun` and `run test` followed by aggregate/report; optional parallelism does not enter the estimand. Development-only interface below. See `research/v2/reporting_plan.md` and `WORKPLAN.md` T-29. Keys cover all BLs, IoU thresholds, strata, paired deltas, IE, availability, geometry, repeatability and both interval targets. |
| M1c | X1 analytic reference-input, X2 sensitivity, X3 occupancy on synthetic scenes, R0 renders and P0 perception on E1_1001/E2_2006. X4 Stage 1 matched-model screen, Stage 2 qualification on E1_1001 and four-seed held-out evaluation kept separate. Use X1/X2/X3/P0 records and X4 protocol for exact arms and seeds. |

**ESTIMATED runtime**, separately from MEASURED pilot timings: `research/m1a/runtime_estimate.md` (one SDG camera extrapolated to the planned run) and `research/m1b/pilot_runtime_estimate.md` (one 300-frame camera; measured 0.378 s/frame median, P90 0.419 s, projected 6.7 h S2 for 61,749 frames). The M1c review projected 2.6–2.8 h plus overhead for four further two-view clips. These forecasts are separate from logged execution times.

**NOT RUN** in the cited scopes: v1 final test; M1a GV-05/MR-10/MR-11 without covariance; D-59 T-26q, T-26g and T-26e; formal human reference review T-34; physical or real-world accuracy. The status of actual D-71.2 human annotation outside the repository is **UNKNOWN**. See M1a report, D-60/62/71, P0 record and X4 report §4.


**Additional recorded exclusions.** SDG v1 GV-02 lacked held-out floor points; MR-02–07 were outside M1a. SmartSpaces MR-01 was **NOT RUN**. SDG v1 MR-01 was **MEASURED** at 1.0 across 904 unit records and 56,726 artifact IDs with 0 differences. D-45 pilot MR-01, at-scale Grounding DINO, fine-tuning, SmartSpaces and the forklift-turning stratum were **NOT RUN**. The original probe is detector feasibility and the M0 suite is contract verification. Neither is an end-to-end observation of warehouse performance. [M1a report](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/reports/M1a_report.md) · [Pilot report](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/reports/M1b_pilot_report.md)

**My engineering checks.** The D-69 tuning smoke had 10 s of usable support on one ceiling camera. B scored 600/600 object-frames and C scored 562/600 for both position and speed. C matched 1/1 references, emitted one candidate, and had zero false and duplicate candidates. These are **MEASURED** with cached S2. Exact original shell line and original per-camera output path are **UNKNOWN**. Seven CLI refusal checks, two 2,808-pass core runs (17 skips each) and 32 detector tests are recorded in T-31. The R0 review reproduced 2,054/2,054 neighbourhood mask checks and caught a narrative overcount of 100. The D-72 corrected focused run had 19 passed; both full runs had 2,797 passed and 24 skipped. [T-31 log](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/WORKPLAN.md) · [R0 review](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/CODEX_INDEPENDENT_REVIEW.md) · [D-72 commands and results](https://github.com/nahomaron/ai-surveillance/blob/97de2cd/research/workflow/CODEX_D72_SAFEGUARDS_REVIEW.md)

## Tests run for this handoff

**MEASURED** on 1 December in disposable source-only checkouts using the existing core interpreter. Git-ignored datasets, cached S2, local stores and weights were not copied. This exposes clean-checkout failures and explains many skips. Logs below are local temporary files; the exact summaries and failure/skip evidence are preserved here. The command was `"$CORE" -m pytest -q -p no:cacheprovider` with `CORE` set to the original checkout's `.venv/bin/python`. At the December revisions the command was prefixed with `tools/offline_tests.sh`. W-03 also used `--basetemp=/tmp/rq1-handoff.yi9gdl/tmp4`. The original nested macOS sandbox refused the launcher; the recorded executions used the project's offline sandbox.

| Tested revision | Log in `/tmp/rq1-handoff.yi9gdl/` | Exact last line |
|---|---|---|
| fb2a1de · main code | `suite0.log` | `1704 passed in 83.88s (0:01:23)` |
| bcb8177 · historical instrument | `suite3.log` | `4 failed, 2793 passed, 28 skipped in 148.67s (0:02:28)` |
| c9b1c40 · December instrument | `suite2.log` | `2927 passed, 72 skipped in 159.19s (0:02:39)` |
| 70d7b0c · W-03 | `suite4.log` | `3120 passed, 36 skipped in 132.10s (0:02:12)` |
| dad3eae · V-03 | `suite1.log` | `3123 passed, 36 skipped, 18 warnings in 223.05s (0:03:43)` |
| c9b1c40 · separate detector subset | `det.log` | `41 passed in 7.89s` |

The four failures on `bcb8177` all raised `FileNotFoundError` for `out/s0_sdg/index.json` during configuration checks. Codex's later review changed those tests to use their declared dataset argument. They pass in the descendant December research checkout. The V-03 warnings in this run came from pytest removing temporary directories. Rebuilding the mixed index merely to satisfy old tests would defeat the custody work. See `suite3.log`, `suite1.log`, and `09f4f56:research/m1c/CODEX_INDEPENDENT_REVIEW.md`.

Separate detector command (recorded subset in `c9b1c40:WORKPLAN.md`). The detector environment had no pytest. Pytest 8.4.2 and its dependencies were installed in a temporary directory for this command.

```sh
tools/offline_tests.sh env PYTHONPATH=/tmp/rq1-handoff.yi9gdl/pytest39:src \
  '/Users/m80007279/Desktop/Sari Project/ai-surveillance/.venv-det/bin/python' \
  -m pytest -q -p no:cacheprovider --noconftest tests/m1b/test_tracking_bytetrack.py \
  tests/m1b/test_tracking_botsort.py tests/m1b/test_tracking_bridging.py \
  tests/colab/test_arrival.py tests/colab/test_equivalence.py
```

<details><summary>Failing tests and exact skip lines by revision</summary>

**bcb8177**

```text
SKIPPED [1] tests/m1a/test_v2_references.py:24: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1a/test_v2_references.py:36: SmartSpaces S0 not present
SKIPPED [1] tests/m1a/test_v2_references.py:44: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1b/test_pilot_population.py:15: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:27: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:36: local dataset records not present
SKIPPED [1] tests/m1b/test_s3_config.py:64: stored pilot outputs absent
SKIPPED [1] tests/m1b/test_s3_detector_path.py:87: .venv-det not present
SKIPPED [1] tests/m1b/test_s3_detector_path.py:116: .venv-det not present
SKIPPED [1] tests/m1b/test_tracking_botsort.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:55: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:101: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:95: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:75: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:91: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:78: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:58: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:74: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:46: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:54: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:137: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:131: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:146: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_v2_tracker_grid.py:77: stored pilot outputs absent
SKIPPED [1] tests/splits/test_d60_addendum.py:88: local split artifacts not present
FAILED tests/m1b/test_d58_events.py::test_s5_configurations - FileNotFoundErr...
FAILED tests/m1b/test_d61_events.py::test_v2_s5_configuration - FileNotFoundE...
FAILED tests/m1b/test_d61_events.py::test_v1_defaults_unchanged - FileNotFoun...
FAILED tests/m1b/test_d61_events.py::test_t24_config_equals_d54_for_sdg_and_scales_smartspaces
```

**c9b1c40**

```text
SKIPPED [1] tests/m1a/test_v2_references.py:24: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1a/test_v2_references.py:36: SmartSpaces S0 not present
SKIPPED [1] tests/m1a/test_v2_references.py:44: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1b/test_d61_events.py:73: stored T-21 run not present
SKIPPED [1] tests/m1b/test_pilot_population.py:15: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:27: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:36: local dataset records not present
SKIPPED [1] tests/m1b/test_s3_config.py:64: stored pilot outputs absent
SKIPPED [1] tests/m1b/test_s3_detector_path.py:87: .venv-det not present
SKIPPED [1] tests/m1b/test_s3_detector_path.py:116: .venv-det not present
SKIPPED [1] tests/m1b/test_tracking_botsort.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:55: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:101: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:95: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:75: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:91: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:78: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:58: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:74: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:46: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:54: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:137: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:131: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:146: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_v2_tracker_grid.py:77: stored pilot outputs absent
SKIPPED [1] tests/measure/test_x4_stage2.py:352: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:363: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:370: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:380: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:388: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:397: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:406: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:419: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:442: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:458: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:466: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:583: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:592: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:611: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:624: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:662: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:679: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:699: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:743: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:757: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:765: E1_1001 development artifacts (out/m1c) not present
SKIPPED [19] tests/measure/test_x4_stage2.py:801: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:810: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:818: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/measure/test_x4_stage2.py:833: E1_1001 development artifacts (out/m1c) not present
SKIPPED [1] tests/splits/test_d60_addendum.py:88: local split artifacts not present
```

**70d7b0c**

```text
SKIPPED [1] tests/m1a/test_v2_references.py:24: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1a/test_v2_references.py:36: SmartSpaces S0 not present
SKIPPED [1] tests/m1a/test_v2_references.py:44: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1b/test_d58_events.py:29: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:58: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:72: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:118: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_pilot_population.py:15: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:27: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:36: local dataset records not present
SKIPPED [1] tests/m1b/test_s3_config.py:64: stored pilot outputs absent
SKIPPED [1] tests/m1b/test_s3_detector_path.py:87: .venv-det not present
SKIPPED [1] tests/m1b/test_s3_detector_path.py:116: .venv-det not present
SKIPPED [1] tests/m1b/test_tracking_botsort.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:55: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:101: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:95: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:75: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:91: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:78: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:58: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:74: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:46: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:54: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:137: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:131: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:146: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_v2_tracker_grid.py:77: stored pilot outputs absent
SKIPPED [1] tests/review/test_v02_acceptance.py:444: T-21 SDG validation outputs not present
SKIPPED [1] tests/review/test_v02_acceptance.py:459: T-21 SDG validation outputs not present
SKIPPED [1] tests/splits/test_d60_addendum.py:88: local split artifacts not present
SKIPPED [1] tests/workflow/test_t23_25_stores.py:133: no registry on this computer
SKIPPED [1] tests/workflow/test_t23_demo.py:113: SDG outputs not present on this computer
```

**dad3eae**

```text
SKIPPED [1] tests/m1a/test_v2_references.py:24: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1a/test_v2_references.py:36: SmartSpaces S0 not present
SKIPPED [1] tests/m1a/test_v2_references.py:44: SDG S0 and T17 counts not present
SKIPPED [1] tests/m1b/test_d58_events.py:29: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:58: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:72: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_d61_events.py:118: stored S0 index not present (isolated worktree)
SKIPPED [1] tests/m1b/test_pilot_population.py:15: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:27: local dataset records not present
SKIPPED [1] tests/m1b/test_pilot_population.py:36: local dataset records not present
SKIPPED [1] tests/m1b/test_s3_config.py:64: stored pilot outputs absent
SKIPPED [1] tests/m1b/test_s3_detector_path.py:87: .venv-det not present
SKIPPED [1] tests/m1b/test_s3_detector_path.py:116: .venv-det not present
SKIPPED [1] tests/m1b/test_tracking_botsort.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:55: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:101: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:95: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:75: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_botsort.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:91: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:78: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:58: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:74: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:68: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:46: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:54: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:81: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:137: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:131: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_tracking_bytetrack.py:146: Ultralytics runs in .venv-det only
SKIPPED [1] tests/m1b/test_v2_tracker_grid.py:77: stored pilot outputs absent
SKIPPED [1] tests/review/test_v02_acceptance.py:444: T-21 SDG validation outputs not present
SKIPPED [1] tests/review/test_v02_acceptance.py:459: T-21 SDG validation outputs not present
SKIPPED [1] tests/splits/test_d60_addendum.py:88: local split artifacts not present
SKIPPED [1] tests/workflow/test_t23_25_stores.py:133: no registry on this computer
SKIPPED [1] tests/workflow/test_t23_demo.py:113: SDG outputs not present on this computer
```

</details>

## Reproduce the instrument and the demonstration

Run commands from the root of the named revision. The checkout, media, derived artifacts and Python environments are distinct dependencies. A clean Git clone is sufficient for the fixture pipeline and the CSV recompute. The larger studies require specific local artifacts. The command interface alone does not confer access to them.

**Environment.** The original lock used Intel macOS 12.7.6, 8 GB RAM, CPython 3.15.2, PyAV 19.0.2 with bundled FFmpeg, and opencv-python-headless 4.10.0.84. Use the separate CPU detector environment on Python 3.9.6 (torch 2.2.2). The renderer for X4 was Blender 4.5.17. These are recorded versions, not new installations in this handoff. See `docs/ENVIRONMENT.md`, `requirements.lock`, `research/m1b/requirements_detector.txt`, and X4 Stage 2 report §1.

```sh
# Core, from docs/ENVIRONMENT.md
~/.local/bin/python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.lock
# Detector, on the recorded host and research branch
/usr/bin/python3 -m venv .venv-det
.venv-det/bin/python -m pip install -r research/m1b/requirements_detector.txt
```

**Fixture baseline, runnable from main.** S0 registration → S1 decode → oracle S3 → S4 → S5 → split and validation → S8 evaluation/fitness → S4-E2 fixture → S9 export. The module prints the artifact-ID table. Use a new output directory. Fixture manifests are `fixtures/manifest.json` and `fixtures/clips_manifest.json`; see `src/rq1/pipeline/m0.py` and M0 report §3 for the original run at `e6072ef`.

```sh
PYTHONPATH=src .venv/bin/python -m rq1.pipeline.m0 out/handoff_fixture
```

**Historical v2 pipeline, for provenance.** The D-69 development interface below requires approved tuning-only staged inputs and verified S2. The original shared S0 index has mixed ancestry; resolve D-70 before using a related store. Reproduce *published comparisons* from committed summaries. D-66 permanently closes the historical test; neither reporting nor test re-execution is an onboarding step. Inputs were selected with v1 split seed 2026111401, fixed v2 configurations, bootstrap seed 2026111402, D-63 window lock and weight hashes. Use `docs/preregistration/{freeze_record,freeze_record_X0b-A1,freeze_record_v2,window_lock_v2,test_readiness_v2,test_s2_arrival_v2}.json`, `research/m1b/v2_camera_sets.json` and `research/colab/*_manifest.json`. See `research/v2/{run_v2,aggregate_v2,report_v2}.py`.

```sh
PYTHONPATH=src .venv/bin/python research/v2/run_v2.py dev-all 3
PYTHONPATH=src .venv/bin/python research/v2/run_v2.py dev-repeat 3
PYTHONPATH=src .venv/bin/python research/v2/aggregate_v2.py dev
PYTHONPATH=src .venv/bin/python research/v2/report_v2.py dev
# Read the committed result without opening any recording
git show bcb8177:research/v2/test_results.json
```

**Generated-scene experiment (workstream A).** On `c9b1c40`, P0 and X4 stage RGB plus camera calibration separately from reference data. X4's frozen manifest pins the model, comparator, timeline and paths; the approval digest is `d6104bc7197944d0b641c858fed16c474980abc571c06b131a3699a2e7080fe0`. Use the CSV recompute for a fresh source-only numerical check. Historical full inference required the approved staging, matching code identity and reference seals. The report's reference to a `run_commands` field is imprecise: the checked JSON supplies commands in the renderer, staging and detector sections. Use the execution records for order. [Manifest](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage2_manifest.json) · [Execution logs](https://github.com/nahomaron/ai-surveillance/tree/c9b1c40/research/m1c/x4/stage2/logs)

```sh
# At the approved execution state with the staged files, as reported
PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py held_out
# Source-only verification on the results commit; run for this handoff
python3 research/m1c/x4/x4_stage2_recompute.py research/m1c/x4/stage2/held_out
```

**W-03 (workstream B).** Use the preserved `ai-surveillance--v02-demo` worktree at `70d7b0c`. On an existing rehearsal store launch only the server. Visit `http://127.0.0.1:8765`. The area manager opens a candidate and reviews the overlays, approves one and rejects the other; the safety manager then reviews the rejection. Each action appends to store history. Rehearse on the rehearsal store. Passphrases are local and **UNKNOWN** here. Sources: W-03 §§1–5 and W-04.

```sh
export STORE=out/review/demo_r0_detector_rehearsal_20261201
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.review serve --store "$STORE" --port 8765
```

From W-03 §5, this is the fresh-build sequence using local R0 renders and completed Grounding DINO raw outputs. The example uses a fresh destination to preserve the live and rehearsal stores. Choose the oracle store from W-03 §1 to demonstrate the mask-derived mode.

```sh
export STORE=out/review/demo_r0_detector_handoff
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/demo_render_build.py --perception detector_gd \
  --renders ../ai-surveillance/out/m1c/render/clips --p0 out/demo_render/gd_raw --out out/demo_render/detector_gd
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.workflow demo --source render \
  --root out/demo_render/detector_gd --store "$STORE" --seed 2026112901
PYTHONPATH=src .venv/bin/python -m rq1.review init --store "$STORE" --owner owner_demo
PYTHONPATH=src .venv/bin/python -m rq1.review demo-users --store "$STORE"
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.review serve --store "$STORE" --port 8765
```

## Limits, custody and next work in priority order

1. **Keep the historical test closed and establish what is physically isolated.** D-66 closed 471 scored cameras; the full 48-run lineage covers 480 recordings. D-70 also covers mixed S0, mixed archives, hard links, legacy worktrees and external Colab/Drive copies. The first manifest had 2,415 paths and 66,977 file entries; logical size includes aliases. Software path checks cannot attest absence of renamed copies. Production transfer, final external-copy inventory and Owner attestation: **UNKNOWN**. Recommendation: have the custodian reconcile the draft and evidence before using affected development inputs. D-72 deferred this work and approved a different source for the demo. See `research/m1c/custody/RECONCILIATION.md`, `research/m1c/CODEX_INDEPENDENT_REVIEW.md`, D-66/70/72.
2. **Fix timebase and support before another event study.** CR-038 requires duration thresholds against actual video time. Preserve absolute coverage alongside common-support errors. Pilot C forklift IDF1 was 0.24449317110222565, with 93 missed identities. Its CM-03 is in the table above; no frozen-test CM-03 exists. The X4 registered S2 ceiling counts show this remains a concern on the renders. Recommendation: test event timing on fixtures, then distinguish detector, identity, geometry and rule losses on approved development scenes. See `research/m1b/pilot_results.json`, D-72 closure, X4 report §§2–3.
3. **Take the next E1 method decision to the Owner.** Ceiling Method M offers lower error on the four X4 cases, while eye-level worker errors have a long tail and forklift speed worsened on the reference-box arm. Recommendation: preserve failures, investigate occlusion and view-dependent methods on new development scenes and report paired support and tail errors. Funding and selection remain open. See `research/m1c/x4/X4_stage2_report.md` Q5–6 and D-75.
4. **Define the E2 reference and test joint observability.** A worker inside a projected rectangle alone does not establish load elevation. P0 lacks automatic height and under-load worker localization. CR-044 leaves measurand, unknown handling and bounds for approval. Recommendation: use staged synthetic clear/degraded and moving/stationary load cases, score height, footprint, person position and duration on the same frames, and report unobservable time. See `research/e2/E2_feasibility_report.md`, X3/P0 records and WP-24.
5. **Preserve source rights and evidence scope.** SDG v1.0 has OpenMDW-1.1 terms; selected SmartSpaces data have CC BY 4.0 terms. Staged real Warehouse_026/027 and the selected Mendeley clips carry distinct restrictions/provenance. Presence under `data/raw/real/` is no accuracy study or redistribution grant. Pilot weights and code have separate licences: YOLO-World weights AGPL-3.0, CLIP MIT; CLIP's separate record preserves historical S2 IDs. Review source-specific terms and notices before any redistribution or external demo asset acquisition. D-73 asset realism is open. Sources: `research/datasets/qualification.md` §§1–3, `research/m1b/pilot_license_components.json`, `NOTICE.md`, D-43/73.
6. **Plan independent reference review and new confirmation.** T22 blind adjudication must exclude exposed reviewers and targets across stores. A workflow approval is an operational decision. Owner allocation keeps generated family C, SmartSpaces reserves and historical reporting out of tuning. Recommendation: document reviewer availability, independent scoring and missingness; route new acceptance rules, spending and any confirmatory evaluation through CR-044 and D-68. See `docs/plan/Measurement_Improvement_and_Scientific_Validation_Plan.md` §§4–8, D-69/71 and Appendix T22–23.
7. **Keep demo and research versions identifiable.** Preserve the accepted v02 rehearsal/live stores, use mode banners, and fix the recorded provenance stamp in the next research build. V-03 is a separate restyle. Before broadening source access, revisit the path race and media confinement. See D-72 approval, STEP 0 independent assessment and `dad3eae:docs/AGENT_CONTRIBUTIONS.md`.

## File map

| Path on its applicable branch | What the incoming partner uses it for |
|---|---|
| `WORKPLAN.md`, `DECISIONS_NEEDED.md`, `docs/CHANGE_REQUESTS.md`, `docs/AGENT_CONTRIBUTIONS.md` | Dated work log, authority, CR/AR disposition and attribution. Read at the relevant commit. Branch registers diverge. |
| `docs/contract/`, `docs/plan/`, `docs/methodology/` | Frozen E contract, versioned Appendix T and Package F implementation protocol, work packages and rationale. The Appendix filename retains E-1.2.3 while its contents record later versions. |
| `docs/preregistration*_FROZEN.md`, `docs/preregistration/`, `research/preregistration/` | Normative registrations, split/window/arrival manifests and code that built and locked them. |
| `src/rq1/{schema,ids,registry,decode,spatial,perception,tracking,substrate,events}/` | Validation and identities, S0–S5 registration, time support, calibrated reconstruction, boxes/tracks and candidate rules. |
| `src/rq1/{splits,sampling,validation,evaluation,fitness,export,pipeline}/` | Leakage allocation, reference and sampling rules, matching/statistics, fitness, exports and runnable M0 fixture integration. |
| `src/rq1/{custody,measure}/`, `research/m1c/` | Access guards, generated geometry, allocation, custody records, P0, X1–X4, experiment manifests, logs and scored outputs. |
| `src/rq1/{review,workflow}/`, `research/{review_ui,workflow}/` | Blind review and operational reporting, registry, stores, evidence and W-01–04. Present on the UI lineage. |
| `fixtures/`, `tests/`, `tools/offline_tests.sh` | Reproducible input manifests and per-module/acceptance regressions; OS-level offline launcher on later branches. |
| `research/{datasets,colab,m1a,m1b,v2,e2}/`, `reports/` | Qualification, packaged batch detector, oracle and detector studies, registered outputs, E2 feasibility and milestone reports. |
| `data/raw/`, `data/derived/`, `out/` | Git-ignored local data and artifacts. SDG members and SmartSpaces media, stage outputs, cached S2, weights, render/staging directories and review stores. A local pathname is insufficient to establish its lineage. |
| `requirements.in`, `requirements.lock`, `docs/ENVIRONMENT.md`, `research/m1b/requirements_detector.txt` | Core and detector environments. |

Map checked against `git ls-tree -r` on the revisions in the opening table, the package entry points and their cited records. The companion [Claude engineering handoff](CLAUDE_handoff_report_2026-12-01.md) landed on main at `77d07bc` during this audit; it documents the engineering lead's independent account.
## Numerical evidence index

These are permanent, revision-specific links to the complete machine tables. For example, the published v2 JSON includes every BL and IoU cell and the X4 JSON includes per-clip errors, status counts and matched-support comparisons. Values are **MEASURED** where populated; a null or a status field retains its recorded meaning. The runtime estimates described above are separate. The producer column cites the implementation or documented CLI. The source file and its companion report govern split, arms and restrictions. The index includes diagnostics, so post hoc outputs retain their development status.

For an exact textual copy of any table, use `git show REV:PATH` with the revision and path from its link. For a particular cell, for example, `git show bcb8177:research/v2/test_results.json | jq '.headline.table.all["EV-M1"]'`. Reading a committed aggregate does not require the closed recording store.

<details><summary>research/m1a · bcb8177</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1a/ev_by_label_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/ev_by_label_sdg.json) | `label`, `reading`, `cameras`, `by_config` | [research/m1a/ev_by_label.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/ev_by_label.py) |
| [research/m1a/gv_revised_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/gv_revised_sdg.json) | `label`, `ruling`, `cameras`, `GV-04_at_simulator_positions`, `GV-04_check`, `GV-08_against_simulator_truth` | [research/m1a/gv_revised.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/gv_revised.py) |
| [research/m1a/gv_revised_smartspaces.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/gv_revised_smartspaces.json) | `label`, `ruling`, `cameras`, `GV-04_at_simulator_positions`, `GV-04_check`, `GV-08_against_simulator_truth` | [research/m1a/gv_revised.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/gv_revised.py) |
| [research/m1a/mr01_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/mr01_sdg.json) | `runs`, `units_compared`, `artifact_ids_compared`, `differences`, `missing`, `value` | [research/m1a/mr01.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/mr01.py) |
| [research/m1a/position_diagnosis_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_diagnosis_sdg.json) | `label`, `cameras`, `cameras_without_full_camera`, `points`, `gv01_points`, `recomputed_vs_stored_mismatches`, `camera_height_m`, `all`, `by_state`, `by_class_viewpoint_state`, `by_bottom_edge_px_tracked`, `by_border`, `by_ray_angle_deg`, `by_true_distance_m`, `by_range_m`, `ray_outcomes`, `null_positions`, `gv01_share_from_beyond_50m`, `tracked_feet_visible_not_on_border`, `tracked_feet_hidden_or_on_border` | [research/m1a/position_diagnosis.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_diagnosis.py) |
| [research/m1a/position_diagnosis_smartspaces.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_diagnosis_smartspaces.json) | `label`, `cameras`, `cameras_without_full_camera`, `points`, `gv01_points`, `recomputed_vs_stored_mismatches`, `camera_height_m`, `all`, `by_state`, `by_class_viewpoint_state`, `by_bottom_edge_px_tracked`, `by_border`, `by_ray_angle_deg`, `by_true_distance_m`, `by_range_m`, `ray_outcomes`, `null_positions`, `gv01_share_from_beyond_50m`, `tracked_feet_visible_not_on_border`, `tracked_feet_hidden_or_on_border` | [research/m1a/position_diagnosis.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_diagnosis.py) |
| [research/m1a/position_sensitivity_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_sensitivity_sdg.json) | `label`, `gv01_points`, `sensitivity_m_per_px`, `error_by_sensitivity`, `error_by_sensitivity_tracked_bottom_le_2px`, `sensitivity_limits`, `height_consistency_persons` | [research/m1a/position_sensitivity.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_sensitivity.py) |
| [research/m1a/position_sensitivity_smartspaces.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_sensitivity_smartspaces.json) | `label`, `gv01_points`, `sensitivity_m_per_px`, `error_by_sensitivity`, `error_by_sensitivity_tracked_bottom_le_2px`, `sensitivity_limits`, `height_consistency_persons` | [research/m1a/position_sensitivity.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/position_sensitivity.py) |
| [research/m1a/r4_equivalence_summary.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/r4_equivalence_summary.json) | `accepted`, `beyond_tolerance`, `beyond_tolerance_count`, `cameras`, `field_sets`, `id_fields`, `id_fields_count`, `max_abs_diff`, `mismatch`, `mismatch_count`, `missing`, `n_diff`, `pair_frames`, `pair_frames_with_pet`, `pair_frames_with_ttc`, `r4_frames`, `row_count` | [research/m1a/r4_equivalence.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/r4_equivalence.py) |
| [research/m1a/results_sdg.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/results_sdg.json) | `cameras`, `cm`, `ev`, `gv`, `label`, `leakage_groups`, `paired`, `reference_class`, `references`, `strata`, `sweeps`, `windows` | [research/m1a/evaluate_m1a.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/evaluate_m1a.py) |
| [research/m1a/results_smartspaces.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/results_smartspaces.json) | `cameras`, `cm`, `gv`, `label`, `leakage_groups`, `not_run`, `note_intervals`, `scenario_counts`, `strata`, `windows` | [research/m1a/evaluate_m1a.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/evaluate_m1a.py) |
| [research/m1a/smartspaces_reference_pair_frames.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/smartspaces_reference_pair_frames.json) | `camera_used`, `frames`, `persons`, `forklifts`, `pairs_upper_bound`, `reference_pair_frames_per_camera`, `reference_pair_frames_all_19_cameras`, `max_persons_on_a_frame`, `max_forklifts_on_a_frame`, `seconds` | [research/m1a/smartspaces_reference_pair_frames.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1a/smartspaces_reference_pair_frames.py) |

</details>

<details><summary>research/m1b · bcb8177</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1b/cr007_evidence.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/cr007_evidence.json) | `cameras`, `decomposition`, `definitions`, `ev_split`, `identity_counts_not_one_pair`, `one_pair_per_camera` | [research/m1b/cr007_evidence.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/cr007_evidence.py) |
| [research/m1b/d1_anchor_angle.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d1_anchor_angle.json) | `along_abs_median_m_unrounded`, `along_by_theta`, `cameras`, `candidate_d_m`, `d3_share_r_lt_2m`, `definitions`, `forklift_object_frames`, `frames_without_simulator_yaw`, `residual_after_d`, `source` | [research/m1b/d1_anchor_angle.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d1_anchor_angle.py) |
| [research/m1b/d2_position_contribution.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d2_position_contribution.json) | `baseline`, `cameras`, `checks`, `decision`, `ev`, `label_group`, `matching`, `runs`, `yaw` | [research/m1b/d2_position_contribution.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d2_position_contribution.py) |
| [research/m1b/d4_detector_offset.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d4_detector_offset.json) | `cameras_missing_stored_s2`, `cameras_used`, `cameras_used_by_viewpoint`, `decision`, `definitions`, `detector`, `match_counts`, `missing_reason`, `missing_rec_ids`, `result` | [research/m1b/d4_detector_offset.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d4_detector_offset.py) |
| [research/m1b/d54_b_v2_tune.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d54_b_v2_tune.json) | `availability`, `availability_rows`, `baseline`, `cameras`, `checks`, `cr034_size`, `decision`, `ev`, `forklift_position_error`, `label_group`, `matching`, `position_error_definition`, `runs`, `t24_values` | [research/m1b/d57_mgap.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d57_mgap.py) |
| [research/m1b/d54_c_v2_tune.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d54_c_v2_tune.json) | `availability_t24`, `baseline`, `caveat_d56`, `checks`, `cm03`, `cr034_size_c_v2`, `decision`, `extent_definitions`, `label_group`, `pilot_96`, `position`, `runs`, `runtime_s`, `s2`, `t24_values_c_v2`, `tracker_package`, `tuning_116` | [research/m1b/d54_c_v2.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d54_c_v2.py) |
| [research/m1b/d54_person_position.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d54_person_position.json) | `a_person_error_column_b`, `b_half_depth`, `c_b_tune_unmatched_without_b_sim_p_counterpart`, `cameras`, `d_references_recovered_by_b_sim_p`, `decision`, `definitions`, `recommendation` | [research/m1b/d54_person_position.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d54_person_position.py) |
| [research/m1b/d57_mgap_sweep.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d57_mgap_sweep.json) | `baseline`, `cameras`, `checks`, `configurations`, `decision`, `grid_m_gap_frames`, `grid_seconds_at_30fps`, `label_group`, `references_sharing_an_episode`, `results`, `rule_configuration_ids`, `runtime_s`, `selection`, `selection_rule` | [research/m1b/d57_mgap.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d57_mgap.py) |
| [research/m1b/d57_split_diagnosis.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d57_split_diagnosis.json) | `baseline`, `cameras`, `checks`, `configs`, `d_p_m`, `d_pc_m`, `decision`, `definitions`, `label_group`, `source` | [research/m1b/d58_events.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d58_events.py) |
| [research/m1b/d58_events_tune.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d58_events_tune.json) | `baseline`, `checks`, `configurations`, `decision`, `definitions`, `label_group`, `matching`, `pair_readings`, `runtime_s`, `stitch_status`, `stitch_winner`, `stitching`, `superseded`, `tuning_116` | [research/m1b/d58_events.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d58_events.py) |
| [research/m1b/d58_stitch_grid.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d58_stitch_grid.json) | `caveat_d56`, `checks`, `decision`, `grid`, `measures`, `runtime_s`, `selection`, `tracker_package`, `tuning_116` | [research/m1b/d58_stitch.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d58_stitch.py) |
| [research/m1b/d5_sensitivity_split.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d5_sensitivity_split.json) | `check_all_226_reproduce_stored_sdg_table`, `columns`, `sdg`, `smartspaces`, `source` | [research/m1b/d5_sensitivity_split.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d5_sensitivity_split.py) |
| [research/m1b/d61_events_tune.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d61_events_tune.json) | `baseline`, `checks`, `decision`, `ie_share`, `label_group`, `matching`, `pair_readings`, `reference_set`, `runtime_s`, `selects`, `stitch_note`, `stitching_links_g_max_45`, `superseded`, `tuning_116`, `values` | [research/m1b/d61_events.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d61_events.py) |
| [research/m1b/d61_events_tune_cr042.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d61_events_tune_cr042.json) | `baseline`, `checks`, `decision`, `ie_share`, `label_group`, `matching`, `pair_readings`, `reference_set`, `runtime_s`, `selects`, `stitch_note`, `stitching_links_g_max_45`, `tuning_116`, `values` | [research/m1b/d61_events.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/d61_events.py) |
| [research/m1b/detector_probe.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/detector_probe.json) | `platform`, `frames`, `licences`, `models` | [research/m1b/detector_probe.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/detector_probe.py) |
| [research/m1b/pilot_extent.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_extent.json) | `columns` | [research/m1b/extent_check.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/extent_check.py) |
| [research/m1b/pilot_frame_check.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_frame_check.json) | `cameras`, `frames`, `matching`, `models`, `references`, `seed`, `thresholds` | [research/m1b/frame_check.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/frame_check.py) |
| [research/m1b/pilot_n9.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_n9.json) | `columns`, `rules` | [research/m1b/n9_pilot.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/n9_pilot.py) |
| [research/m1b/pilot_results.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_results.json) | `cameras`, `cm`, `detection`, `ev`, `labels`, `leakage_groups`, `position`, `references`, `runtime_s`, `score_bands`, `strata`, `tracking`, `viewpoints` | [research/m1b/evaluate_pilot.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/evaluate_pilot.py) |
| [research/m1b/pilot_results_cprime.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_results_cprime.json) | `cameras`, `cm`, `detection`, `ev`, `labels`, `leakage_groups`, `position`, `references`, `runtime_s`, `score_bands`, `strata`, `tracking`, `viewpoints` | [research/m1b/evaluate_pilot.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/evaluate_pilot.py) |
| [research/m1b/pilot_tracker_loss.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_tracker_loss.json) | `bands`, `bytetrack`, `cam_dir`, `cameras`, `matching`, `results`, `thresholds` | [research/m1b/tracker_loss.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/tracker_loss.py) |
| [research/m1b/pilot_tracker_loss_cprime.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/pilot_tracker_loss_cprime.json) | `bands`, `bytetrack`, `cam_dir`, `cameras`, `matching`, `results`, `thresholds` | [research/m1b/tracker_loss.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/tracker_loss.py) |
| [research/m1b/t24_regression.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/t24_regression.json) | `all_identical`, `cameras`, `decision`, `identical`, `n`, `per_camera`, `sample` | [research/m1b/t24_regression.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/t24_regression.py) |
| [research/m1b/t25_regression.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/t25_regression.json) | `all_identical`, `cameras`, `decision`, `identical`, `oracle_s3_equal`, `per_camera`, `sample` | [research/m1b/t25_regression.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/t25_regression.py) |
| [research/m1b/v2_tracker_fragmentation.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_fragmentation.json) | `column_c`, `column_c_id`, `package`, `package_id` | [research/m1b/v2_tracker_report.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_report.py) |
| [research/m1b/v2_tracker_grid.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_grid.json) | `by_viewpoint`, `cameras`, `column_c`, `column_c_reproduction`, `decision`, `definitions`, `library`, `person`, `rows` | [research/m1b/v2_tracker_grid.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_grid.py) |
| [research/m1b/v2_tracker_selection.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_selection.json) | `T1`, `T2`, `column_c`, `guards`, `inputs`, `package`, `package_configuration`, `rule`, `sensitivity_secondary_reading` | [research/m1b/v2_tracker_select.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/v2_tracker_select.py) |
| [research/m1b/zero_shot_probe.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/zero_shot_probe.json) | `selection`, `references`, `matching`, `models`, `platform` | [research/m1b/zero_shot_probe.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/m1b/zero_shot_probe.py) |

</details>

<details><summary>research/v2 · bcb8177</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/v2/ie_inputs_diag_tune.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/ie_inputs_diag_tune.json) | `cameras`, `results`, `source` | [research/v2/ie_inputs_diag.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/ie_inputs_diag.py) |
| [research/v2/reporting_rerun_results.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/reporting_rerun_results.json) | `MR-01`, `cameras`, `checks`, `criteria`, `decomposition`, `disclosure`, `ev`, `flags`, `gv`, `headline`, `ie`, `leakage_groups`, `paired`, `partition`, `references`, `runtime_s`, `viewpoints` | [research/v2/aggregate_v2.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/aggregate_v2.py) |
| [research/v2/reporting_results.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/reporting_results.json) | `MR-01`, `cameras`, `checks`, `criteria`, `decomposition`, `ev`, `flags`, `gv`, `headline`, `ie`, `leakage_groups`, `paired`, `partition`, `references`, `runtime_s`, `viewpoints` | [research/v2/aggregate_v2.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/aggregate_v2.py) |
| [research/v2/test_results.json](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/test_results.json) | `MR-01`, `cameras`, `checks`, `criteria`, `decomposition`, `ev`, `flags`, `gv`, `headline`, `ie`, `leakage_groups`, `paired`, `partition`, `references`, `runtime_s`, `viewpoints` | [research/v2/aggregate_v2.py](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/v2/aggregate_v2.py) |

</details>

<details><summary>research/m1c · c9b1c40</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1c/p0_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/p0_results.json) | `clips`, `d_p_m`, `iou_match`, `min_pixels`, `thresholds` | [research/m1c/p0_evaluate.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/p0_evaluate.py) |
| [research/m1c/x1_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x1_results.json) | `checklist_problems`, `conditions`, `duration_s`, `experiment`, `fps`, `generator`, `image` | [research/m1c/x1_screen.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x1_screen.py) |
| [research/m1c/x2_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x2_results.json) | `S1_dimensions`, `S2_calibration`, `S3_S4_frame_rate_and_speed_reference`, `S5_footprint`, `S6_occupancy`, `digest_sha256`, `experiment`, `generator`, `population` | [research/m1c/x2_sensitivity.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x2_sensitivity.py) |
| [research/m1c/x3_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x3_results.json) | `digest_sha256`, `experiment`, `population`, `variants` | [research/m1c/x3_occupancy.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x3_occupancy.py) |

</details>

<details><summary>research/m1c/render · c9b1c40</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1c/render/bench_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/render/bench_results.json) | `machine`, `blender`, `scene`, `frames`, `views`, `rows` | [research/m1c/render/bench.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/render/bench.py) |
| [research/m1c/render/r0_feasibility.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/render/r0_feasibility.json) | `clips`, `mask_radius_px` | [research/m1c/render/r0_feasibility.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/render/r0_feasibility.py) |

</details>

<details><summary>research/m1c/x4 · c9b1c40</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1c/x4/x4_audit_disclosures.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_audit_disclosures.json) | `experiment`, `m_input_adapter_effect_E1_1001`, `stage1` | [research/m1c/x4/x4_audit_disclosures.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_audit_disclosures.py) |
| [research/m1c/x4/x4_stage1_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage1_results.json) | `conditions`, `digest_sha256`, `experiment`, `fork_priors`, `frames_csv`, `generator`, `person_priors`, `seeds`, `thresholds_side_agreement_m` | [research/m1c/x4/x4_stage1.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage1.py) |

</details>

<details><summary>research/m1c/x4/stage2/qualification · c9b1c40</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1c/x4/stage2/qualification/x4_stage2_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/stage2/qualification/x4_stage2_results.json) | `availability`, `clips`, `code_sha256`, `digest_sha256`, `experiment`, `frame_accounting`, `frames_csv`, `input_validation`, `loaded_modules`, `m_diagnostics`, `manifest_sha256`, `metrics`, `paired`, `population`, `registered_s2`, `role`, `s4_diagnostic_differences` | [research/m1c/x4/x4_stage2.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage2.py) |

</details>

<details><summary>research/m1c/x4/stage2/held_out · c9b1c40</summary>

| Complete output | Metric groups or row keys | Producer / CLI source |
|---|---|---|
| [research/m1c/x4/stage2/held_out/x4_stage2_results.json](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/stage2/held_out/x4_stage2_results.json) | `availability`, `clips`, `code_sha256`, `digest_sha256`, `experiment`, `frame_accounting`, `frames_csv`, `input_validation`, `loaded_modules`, `m_diagnostics`, `manifest_sha256`, `metrics`, `paired`, `population`, `registered_s2`, `role`, `s4_diagnostic_differences` | [research/m1c/x4/x4_stage2.py](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage2.py) |

</details>

Additional evidence tables: the [qualification and S0/S1 measurements](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/datasets/qualification.md), [D-59 screen](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/research/datasets/part5/d59_report.md), [v1 truth tables](https://github.com/nahomaron/ai-surveillance/blob/bcb8177/docs/preregistration/validation_truth_tables.md), [stage-1 scene rows](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/x4_stage1_scenes.csv), [X4 frame-level observations](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/x4/stage2/held_out/x4_stage2_frames.csv.gz), [R0 renderer record](https://github.com/nahomaron/ai-surveillance/blob/c9b1c40/research/m1c/render/R0_record.md) and [D-72 W-04 evidence brief](https://github.com/nahomaron/ai-surveillance/blob/70d7b0c/research/workflow/W-04_demo_evidence_brief.md).

<details><summary>Producer CLI examples from the cited source docstrings</summary>

The forms below are transcribed command interfaces. Angle or square brackets denote the producer’s own argument placeholders. Historical, closed and superseded commands are included for identification only. Relative paths assume the producer’s checkout.

```text
python3 research/m1c/x4/x4_stage2_recompute.py research/m1c/x4/stage2/<population>

python research/m1a/ev_by_label.py run1

python research/m1a/gv_revised.py <ds> run1 cameras
python research/m1a/gv_revised.py <ds> run1 aggregate

python research/m1a/mr01.py <ds> <label_a> <label_b>

python research/m1a/position_diagnosis.py <ds> run1 cameras
python research/m1a/position_diagnosis.py <ds> run1 aggregate

python research/m1a/position_sensitivity.py <ds> run1 cameras
python research/m1a/position_sensitivity.py <ds> run1 aggregate

python research/m1a/r4_equivalence.py compare <out_dir> <label_old> <label_new> <summary.json>

python research/m1a/evaluate_m1a.py <ds> <label> cameras [workers]
python research/m1a/evaluate_m1a.py <ds> <label> aggregate

PYTHONPATH=src .venv/bin/python research/m1b/cr007_evidence.py

PYTHONPATH=src .venv/bin/python research/m1b/d1_anchor_angle.py

PYTHONPATH=src .venv/bin/python research/m1b/d2_position_contribution.py run [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d2_position_contribution.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/d4_detector_offset.py

PYTHONPATH=src .venv/bin/python research/m1b/d57_mgap.py estimate                  (2 cameras; STOP above 2 h)
PYTHONPATH=src .venv/bin/python research/m1b/d57_mgap.py run [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d57_mgap.py merged [workers]
PYTHONPATH=src .venv/bin/python research/m1b/d57_mgap.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/d54_c_v2.py estimate                     (2 cameras; STOP above 3 h)
PYTHONPATH=src .venv/bin/python research/m1b/d54_c_v2.py run [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d54_c_v2.py evaluate [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d54_c_v2.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/d54_person_position.py

PYTHONPATH=src .venv/bin/python research/m1b/d58_events.py estimate                (2 cameras; STOP above 3 h)
PYTHONPATH=src .venv/bin/python research/m1b/d58_events.py run [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d58_events.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/d58_stitch.py estimate              (2 cameras)
PYTHONPATH=src .venv/bin/python research/m1b/d58_stitch.py run [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d58_stitch.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/d5_sensitivity_split.py

PYTHONPATH=src .venv/bin/python research/m1b/d61_events.py estimate                (2 cameras; STOP above 3 h)
PYTHONPATH=src .venv/bin/python research/m1b/d61_events.py run [workers] [rec ...]
PYTHONPATH=src .venv/bin/python research/m1b/d61_events.py aggregate

.venv-det/bin/python research/m1b/detector_probe.py <frames_dir>

PYTHONPATH=src .venv/bin/python research/m1b/extent_check.py
PYTHONPATH=src .venv/bin/python research/m1b/extent_check.py --tables   (markdown for the report)

PYTHONPATH=src .venv/bin/python research/m1b/frame_check.py select
PYTHONPATH=src .venv/bin/python research/m1b/frame_check.py extract out/m1b/pilot/frame_check
PYTHONPATH=src .venv/bin/python research/m1b/frame_check.py evaluate out/m1b/pilot/frame_check

PYTHONPATH=src .venv/bin/python research/m1b/n9_pilot.py

PYTHONPATH=src .venv/bin/python research/m1b/evaluate_pilot.py cameras [workers]
PYTHONPATH=src .venv/bin/python research/m1b/evaluate_pilot.py aggregate
PYTHONPATH=src .venv/bin/python research/m1b/evaluate_pilot.py cameras-cprime [workers] / aggregate-cprime

PYTHONPATH=src .venv/bin/python research/m1b/tracker_loss.py
PYTHONPATH=src .venv/bin/python research/m1b/tracker_loss.py --cprime

PYTHONPATH=src .venv/bin/python research/m1b/t24_regression.py [n]

PYTHONPATH=src .venv/bin/python research/m1b/t25_regression.py [workers]

PYTHONPATH=src .venv/bin/python research/m1b/v2_tracker_report.py

PYTHONPATH=src .venv/bin/python research/m1b/v2_tracker_grid.py estimate     (step 3: 2 cameras x 3 configurations x 2 trackers)
PYTHONPATH=src .venv/bin/python research/m1b/v2_tracker_grid.py run [rec ...] (step 4: per camera, resumable)
PYTHONPATH=src .venv/bin/python research/m1b/v2_tracker_grid.py aggregate

PYTHONPATH=src .venv/bin/python research/m1b/v2_tracker_select.py

.venv-det/bin/python research/m1b/zero_shot_probe.py fetch
.venv-det/bin/python research/m1b/zero_shot_probe.py run yolo_world <frames_dir>
.venv-det/bin/python research/m1b/zero_shot_probe.py run grounding_dino <frames_dir>
.venv-det/bin/python research/m1b/zero_shot_probe.py evaluate <frames_dir>

PYTHONPATH=src .venv/bin/python research/v2/ie_inputs_diag.py run [workers]
PYTHONPATH=src .venv/bin/python research/v2/ie_inputs_diag.py aggregate

PYTHONPATH=src .venv/bin/python research/v2/aggregate_v2.py dev

PYTHONPATH=src .venv/bin/python research/m1c/p0_evaluate.py E1_1001 E2_2006

PYTHONPATH=src .venv/bin/python research/m1c/x1_screen.py

PYTHONPATH=src .venv/bin/python research/m1c/x2_sensitivity.py

PYTHONPATH=src .venv/bin/python research/m1c/x3_occupancy.py

PYTHONPATH=src .venv/bin/python research/m1c/render/bench.py E1 1004

PYTHONPATH=src .venv/bin/python research/m1c/render/r0_feasibility.py out/m1c/render/clips/E1_1001 ... > research/m1c/render/r0_feasibility.json

PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_audit_disclosures.py

PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage1.py

PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py qualification   # E1_1001 only (development clip)
PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_stage2.py held_out        # the four declared held-out seeds
```

</details>
