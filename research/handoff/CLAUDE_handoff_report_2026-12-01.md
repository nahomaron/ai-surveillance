# Handoff report: Claude Code work on PwP RQ1 (9 Nov to 1 Dec 2026)

**Project:** PwP RQ1, a computer-vision prototype for hazard observation. E1 is worker–forklift proximity exposure. E2 is elevated-load exposure.
**Written by:** Claude Code (Opus 5.5), 1 December 2026, for the project partner taking over.
**How it was written:** read-only. The sources were the Git history of all branches, `WORKPLAN.md`, `DECISIONS_NEEDED.md`, `docs/CHANGE_REQUESTS.md`, `docs/AGENT_CONTRIBUTIONS.md`, the result files and reports, and two fresh test-suite runs. This file is the only change. No code, configuration, data or history was modified.

## How to read the source tags

Each claim carries one of these tags:

| Tag | Meaning |
|---|---|
| **[F: path]** | Checked in that file today. Unless stated otherwise, the path is relative to the repository root on the branch named in the claim. |
| **[G]** | Checked in `git log`, `git branch` or `git show` today. |
| **[C]** | Checked in command output today. The command is given. |
| **[M]** | From Claude Code's persistent memory notes (`~/.claude/projects/.../memory/`, outside Git). Not verified in the repository. |
| **[I]** | Inference by the author of this report. |

**Continuity caveat.** The work was done in many separate Claude Code sessions. This session does not remember those sessions. Everything below "from the first session" is reconstructed from the records above, not recalled.

**Records live on several branches.** Each branch carries its own copy of the WORKPLAN, decision register and change-request register. Unless a claim names another branch, it was checked on `m1c2-claude` at `c9b1c40`, the most recent research branch [G].

---

## 0. Summary for the new owner

1. **M0 (deterministic contract verification) is done and accepted.** Decision D-19, 12 Nov 2026, tag `m0-verified` [F: `reports/M0_report.md`; G].
2. **M1a (oracle-perception run on synthetic SDG validation data) was accepted as experimental validation evidence** (D-40, 17 Nov). The v1 test part of T-21 was never run, and the planned tag `m1a-complete` does not exist [F: `WORKPLAN.md` row T-21 `[~]`; G: `git tag` lists only `m0-verified` and `prereg-v2-frozen`].
3. **M1b (detector path).** The work covered:
   - a zero-shot detector probe;
   - a detector-path pilot;
   - a tracker selection;
   - two contract amendments: T24 (position anchor) and T25 (stitching and gaps);
   - the pre-registration v2 freeze (26 Nov);
   - a reporting run (the first run was defective under CR-042 and was re-run);
   - **one run on the 471-camera SDG test partition (27 Nov), now permanently closed (D-66).**

   Headline (synthetic, experimental, candidate events): the detector path found EV-M1 0.752 of reference exposure events, at 166.8 false and duplicate candidates per usable synthetic camera-hour. **Three of the five registered criteria were not met:** GV-01 ceiling, GV-01 eye level and GV-07 [F: `research/v2/test_report.md`].
4. **M1c (measurement improvement, under D-67/D-69) is in progress.** Work so far:
   - integrity safeguards;
   - a development data allocation;
   - parametric geometry screens X1–X3;
   - a Blender renderer;
   - the P0 perception experiment;
   - the X4 "Method M" box-consistent shape fit. Its Stage 2 ran today on 4 held-out rendered scenes. Method M improves ceiling-view E1 position and clearance error. **The eye-level view fails** [F: `research/m1c/x4/X4_stage2_report.md`].
5. **Workstream B (demonstration).** A local review and reporting web app (T22 blind review, T23 reporting workflow) runs on Blender renders. The Owner approved it under D-72 on 30 Nov. It is demonstration only and **not evidence** [F: `DECISIONS_NEEDED.md` on `v02-review-ui`].
6. **E2 (elevated load)** has only parametric and rendered feasibility screens. There is no E2 measurement result, and E2 definitions are still open under CR-044 [F: `WORKPLAN.md`; `docs/CHANGE_REQUESTS.md`].
7. **Tests today:**
   - `m1c2-claude`: 2,982 passed and 17 skipped, 0 failed [C].
   - `v03`: 3,125 passed and 34 skipped, 0 failed [C]. Details in §6.4.

---

## 1. Scope of the work

### 1.1 Roles

- **9–26 Nov 2026:** single-agent mode. Claude Code was the only implementing agent. The Owner ruled at STOP points, the "Research Architect" gave rulings, and the Owner relayed them [F: `WORKPLAN.md` header, "Historical mode"].
- **From 27 Nov (D-67, D-69):** Claude Code leads engineering, architecture, integration and the data strategy. Codex audits and may implement assigned work. Contributions from 27 Nov onward are logged in `docs/AGENT_CONTRIBUTIONS.md` [F].
- **Codex commits are not Claude Code's work.** They are `0392e82`, `bcb8177`, `b7706a4`, `09f4f56`, `dee2278` and `97de2cd` [G: subjects begin `[CODEX]`].

**Commit metadata.** All commits are authored "Nahom Aron" [G]. The `[CLAUDE]` subject prefix starts on 27–28 Nov. Earlier Claude Code commits have task-ID subjects such as `T-16: …` and no prefix. Attribution before 27 Nov therefore comes from the WORKPLAN log, not from commit metadata [G; I].

### 1.2 Modules (`src/rq1/`)

Claude Code wrote these modules, according to the WORKPLAN rows and Progress log that cite them [F: `WORKPLAN.md`]. Where Codex added to a module later, that is noted.

| Module | Content | Task |
|---|---|---|
| `schema` | One schema source for 64+ tables, VR validators, JCS | T-01 |
| `ids` | Artifact, configuration and observation IDs; the 7-step builder | T-02 |
| `fixtures` | Appendix N record fixtures, clip fixtures, T22/T23 fixtures, oracle detections | T-03, T-04 |
| `registry` | S0 registration, anchors, calibrations, access log | T-05, T-18 |
| `decode` | S1 timestamps, eligibility, support, frame-quality rules `rv1` and `rv2` | T-06, G-FQ |
| `substrate` | S4 geometry, pair series, exposure, T24 anchor, stitched units | T-08, T-19, D-54, D-58 |
| `events` | S5 providers R1–R5, lifecycle, labels, T25 joins | T-09, T-19, D-58 |
| `splits`, `sampling` | Leakage groups, split freeze, audits, sampling plans | T-10, D-60 |
| `validation` | Reference store, status log, simulator-reference converter, reference accessor | T-11, W-02 |
| `evaluation` | Matching, EV-M, estimators, bootstrap, CM, attribution, GV | T-12 to T-14, T-21 |
| `fitness` | Scoped fitness engine and criterion decisions | T-14 |
| `export` | OBX export, wording linter, report templates | T-15, CR-040 |
| `pipeline` | M0 fixture pipeline; pre-registration v2 | T-16, D-61 |
| `adapters` | SDG and SmartSpaces readers | T-18 |
| `perception` | S2 detection rows | T-23s |
| `tracking` | ByteTrack and BoT-SORT adapters, bridging, grid runner, T25.1 stitching | T-23, D-55, D-58 |
| `measure` | Shared E1/E2 estimator interface, render I/O, Method M (`model_fit.py`) | T-32, T-33, X4 |
| `custody` | Deny rule for the closed lineage | AR-76; extended by Codex under AR-77 |
| `viewer` | Truth replay viewer (V-01) | V-01 |
| `review` | T22 blind review app (branch `v02-review-ui`) | V-02 |
| `workflow` | T23 reporting workflow (branch `v02-review-ui`) | W-01 to W-03, D-72 |

### 1.3 Tasks and work packages

**Implemented and closed:**
- **M0:** S-01, S-02, T-01 to T-16 (WP-00 to WP-11).
- **M1a:** T-17, T-17b, T-18, T-19, T-20.
- **M1b:** T-22, T-23, T-23s, T-25p, T-26d, T-26r, T-26s, T-26c, T-27, T-28r, T-28e, T-28f, T-28t, T-29r, T-29a, T-29l, T-29q, T-29m, T-29p, T-29h, T-29t, T-29u, T-29w.
- **Viewer and workflow:** V-01, V-02, W-01, W-02, W-03.

**Partly done:**
- T-21 (M1a): the v1 test part was not run.
- T-31 (WP-21), T-32 (WP-22) and T-33 (WP-23/24) in M1c.

**Blocked or not done:** T-24, T-25, T-26q, T-26g, T-26e, T-34 and T-35 [F: `WORKPLAN.md` §1–§3a].

### 1.4 Owner decisions recorded or implemented

D-1 to D-75. D-72 is recorded only on `v02-review-ui`. D-73 is still open, and so is D-68. D-49 exists only on the `v02-review-ui` lineage [F: `DECISIONS_NEEDED.md` headings on both branches].

**D-76 is not recorded in any branch.** It is described as approved but not to be started until after the demonstration, and the source for that is Claude Code's memory only [M]. `git grep D-76` on all main branches returns nothing [C].

### 1.5 Change requests and Agent Resolutions

**Change requests:** CR-001 to CR-044 (CR-028, CR-030 and CR-031 belong to the `v02-review-ui` lineage). Still open:

| CR | State |
|---|---|
| CR-029 | Open (N9 rules 4 and 5 on the detector path) |
| CR-037 | Open (contact state, IE and pair of a joined event) |
| CR-038 | Decided as reading (b); **implementation deferred** |
| CR-039 | Deferred (SmartSpaces v2 references) |
| CR-043 | Active |
| CR-044 | Open (prospective scientific amendments, including E2 definitions) |

[F: `docs/CHANGE_REQUESTS.md`]

**Agent Resolutions:** AR-1 to AR-80. Still PROPOSED (not reviewed): AR-68, AR-69, AR-70 and AR-72. AR-78 to AR-80 are accepted for the demonstration scope only [F: same file on both branches].

---

## 2. Chronology

All entries are [G] (commit dates and hashes) and [F: `WORKPLAN.md` Progress log], unless marked otherwise.

| Date (2026) | Milestone | Commit, PR or tag |
|---|---|---|
| 9 Nov | Initial commit; S-01 environment (Python 3.15.2); S-02 skeleton | `076228e`, `af2e6fc`, `3a5666d` |
| 9 Nov | T-01 schemas part A; T-07 E2 feasibility (documents only) | `b96a882`, `db58389` |
| 9–12 Nov | T-01 to T-15. Contract grew from E-1.2.3 to E-1.2.11 through Owner and Architect rulings D-1 to D-18 | e.g. `ecb0985`, `b36e61b`, `f9994ac`, `75b0705`, `c85ff84`, `d56e5e5`, `2ef1c5d` |
| 12 Nov | T-16 M0 pipeline (`e6072ef`); M0 report; G-M0 passed (D-19); tag `m0-verified` | `765d203`, tag on `bfc7943` |
| 12 Nov | PR #1 (`m0-implementation` → `main`) merged | `5c39b51` ([C] `gh pr list`) |
| 12–14 Nov | T-17 and T-17b dataset qualification and download; T-18 adapters; T-19 R4 and BL-1 to BL-6; G-FQ `rv2` | — |
| 14 Nov | Pre-registration v1 frozen (D-34, D-35); V-01 truth viewer (branch `v01-truth-viewer`) | `e76b45a` |
| 15–17 Nov | T-21 M1a validation run (SDG and SmartSpaces); D-40: M1a accepted | — |
| 16–19 Nov | V-02 T22 blind review application (branch `v02-review-ui`) | `e4388c4`, `335930b`, `8b319a9` |
| 19 Nov | T-22 zero-shot probe; T-23 tracker adapter; T-23s S2 stage; T-25p detector pilot (D-45, D-47, D-50); W-01 T23 workflow | `42957f2` (W-01) |
| 20–21 Nov | W-02 (E-1.2.23); W-03 (E-1.2.24, read-back 7,473/7,473, scoped merge) | `748bafc`, `6b949b5`, `13ea512`, `89aeba0` |
| 21 Nov | Owner commit "Created using Colab" on `main`; PR #2 (notebook organisation) opened and still open | `fb2a1de` ([C] `gh pr list`) |
| 23 Nov | D-53 diagnostics; D-55 tracker selection; T24 (E-1.2.25) implemented | `a586133` … `91992e2` |
| 24 Nov | D-57 split diagnosis and m_gap sweep; D-59 download (60 GB cap) | `fd2e3e8`, `699836e`, `0b98265` |
| 25 Nov | T25 (E-1.2.26) implemented; stitching selection; D-60 split addendum X0b-A1; Colab package | `2f4ad7e`, `66809cd`, `dbe74a0`, `74839be` |
| 26 Nov | D-61 diagnostic check; **pre-registration v2 frozen** (`frozen_utc` 2026-11-26T14:29:25Z); window lock; D-62 Colab equivalence PASS | `226ea7b`; tag `prereg-v2-frozen` on `309408d`; `a079afb`, `37052b6` |
| 27 Nov | Test S2 arrival verified; CR-040; first reporting run at `d20fb82` was defective (CR-042); fix; reporting re-run at `107f14b`; **test run once at `f5e7d28`**; D-66 closed the test; IE diagnostic and write-up | `40e4170`, `107f14b`, `f5e7d28`, `8ad6c61`, `5a89593` |
| 27 Nov | Codex: M1c plan (`0392e82`) and integrity controls (`bcb8177`; current tip of `m0-implementation`) | — |
| 28 Nov | M1c.0: AR-76, allocation-v1, X1 (branch `m1c0-claude`) | `8ca6d83`, `ce19b5f`, `a692b9c` |
| 28 Nov | M1c.1: D-70 and D-71 decisions, commit gate, Blender, X2, R0 renders, X3, P0 (branch `m1c1-claude`); D-71.4 safeguards port (`v02-review-ui-safeguards`) | `c5098b9`, `5861623`, `639a299`, `2e98e5e`, `a505a48`, `9a4ac5e` |
| 30 Nov | D-72 demonstration: STEP 0 review (BLOCKED), then the final direction; render demo built; D-72 closed and APPROVED | `0b35781`, `739e7a5`, `7ea7063`, `1bed461`, `e23b0ae`, `70d7b0c` |
| 30 Nov | X4 Stage 1 (D-74); audit corrections; S2 contract (branch `m1c2-claude`) | `bdee7e7`, `b6a0f8c`, `f815c45`, `bf63cf5`, `55d5aee`, `7067ea3` |
| 1 Dec | D-75 authorization; X4 Stage 2 executed | `0d97870`, `4ee5fb7`, `c9b1c40` |
| 1 Dec | V-03 UI restyle, presentation only (branch `v03`) | `dad3eae` |

### 2.1 Branch state today

[C] `git branch -a`, `git worktree list`, `git rev-list`:

| Branch | Tip | Role |
|---|---|---|
| `main` | `fb2a1de` | M0 only (PR #1) plus the Owner's Colab notebook. **Far behind all work** |
| `m0-implementation` | `bcb8177` | Contract and M0 to M1b line, plus Codex's M1c plan and integrity work. **M1c work is not merged here** |
| `m1c0-claude` → `m1c1-claude` → `m1c2-claude` | `c9b1c40` | Stacked M1c branches. `m1c2-claude` holds all of M1c, including X4 |
| `v02-review-ui` | `70d7b0c` | Review app, T23 workflow, D-72 demonstration |
| `v03` | `dad3eae` | `v02-review-ui` plus the UI restyle (1 commit) |
| `v02-review-ui-safeguards` | `9a4ac5e` | D-71.4 port for Codex review; superseded by the D-72 merge into `v02-review-ui` [I] |
| `claude/d72-step0-assessment` | `0b35781` | D-72 STEP 0 assessment |
| `codex/*` | — | Codex branches |
| `v01-truth-viewer`, `chore/notebook-organization` | — | Retired worktrees; the branches are kept |

**Worktrees:** the main folder stays on `m0-implementation`. There is one sibling folder per branch (`../ai-surveillance--<branch>`), each with symlinks `.venv`, `data` and `out` into the main folder [M; C `ls -la`]. `../rq1-v02` is an older `v02-review-ui` worktree at `89aeba0` [C].

---

## 3. Implementation decisions made by Claude Code (inside the contract)

**Where the decisions are.** All of them are written down as Agent Resolutions AR-1 to AR-80 in `docs/CHANGE_REQUESTS.md`. Each AR records the gap, the options considered, the choice, why measurement meaning is unchanged, the tests and how to reverse it [F]. The full list is too long to repeat here. The most consequential ARs follow, with their review status.

| AR | Decision | Alternatives rejected | Outcome or status |
|---|---|---|---|
| AR-1 to AR-23 | Schema representation: column types, ID prefixes, `_nk` storage, JCS form of timestamps, default camera groups | Several readings each | Accepted at G-M0 |
| AR-25 to AR-27 | Decode order = bitstream order; PyAV lacks FFmpeg's best-effort timestamp; frame-quality rules `rv1` | — | Accepted; `rv1` replaced by `rv2` (D-25) |
| AR-58, AR-60 | Speed-only indexes in R4, S5 and S8 (a SmartSpaces camera had run 34 h) | Leave slow | Accepted (D-40). Equivalence on 501 seeded cases and real cameras: repr-identical [F: `research/m1a/ar60_equivalence.jsonl`] |
| AR-62 | Fall back to Ultralytics' built-in ByteTrack because `trackers` needs numpy ≥ 2.0.2; IDF1 by a TrackEval port; no `lap` | Install `trackers` (would break torch 2.2.2) | Accepted (D-47) |
| AR-66 | Engineering choices of the D-55 tracker grid and selection | — | Accepted (D-56) |
| AR-67, AR-69 | `@absent_ok` schema fields, so T24 and T25 are opt-in and absent fields do not change old artifact IDs | Always-present fields (would change every stored ID) | AR-67 accepted; **AR-69 PROPOSED** |
| AR-68 | Representation of the D-57 sweep | — | **PROPOSED** |
| AR-70 | D-60 representation: `layout_id` = SHA-256 of `map.png`; one leakage group per layout | — | **PROPOSED**; includes an R-2 gate for `test_layout_holdout` that must be added before T-26e |
| AR-71 | v2 values, the window-lock definition (item 11) | — | Accepted (D-63) |
| AR-72 | Representation of the v2 window lock | — | **PROPOSED** |
| AR-73 | CR-042 fix: S5 reads the stitch membership from S3 | Reading 2 (not used) | Accepted (D-66) |
| AR-74 | Inference ID names the device (Colab T4) for the test S2 | Same ID as CPU | Accepted (D-66) |
| AR-76 | One closed-lineage deny rule keyed on run ID and resolved path; names-only custody inventory | Per-script lists (missed 9 of 480 recordings) | Recorded 28 Nov; reviewed by Codex (`research/m1c/CODEX_INDEPENDENT_REVIEW.md`) |
| AR-78 to AR-80 | Demonstration source: three new `demo_manifest.source_path` values; every render run used, not a draw; render pipeline representations | Reuse `t21_oracle` (misstates the source) | Accepted **for the demonstration scope only** (D-72) |

**Engineering choices outside the AR system** [F: `WORKPLAN.md` and the Progress log]:
- **`.venv-det` as a separate detector environment.** It uses the system Python 3.9.6, because Python 3.14 and 3.15 have no torch wheels. It was accepted under D-42.
- **Ultralytics settings inside the repository** (`YOLO_CONFIG_DIR`, `sync: false`).
- **`curl` instead of `urllib`.** `urllib` hung on Hub requests.
- **The commit gate `tools/commit_if_green.sh`.** It runs the suite twice, then commits named files only.
- **Codex's offline launcher, corrected to allow loopback.** The review-UI tests need it.

**Method choices in M1c** (exploratory, not ARs; the Owner authorised the experiments) [F: `research/m1c/x4/X4_record.md`, `X4_stage2_report.md`]:
- **Method M**, a box-consistent cylinder or cuboid fit. It was preferred over keeping the T24 box anchor, because X1 showed the box anchor is the dominant E1 error.
- **Grounding DINO at stride 2 for X4 Stage 2.** The registered YOLO-World S2 does not recognise the procedural assets (P0).
- **The X4-04 image-extent input adapter.** This is a disclosed numerical change to M's inputs: aggregate RMSE changes by ≤ 0.032 m, and single truncated fits move by up to 1.3 m.

---

## 4. Departures from specifications and contracts

**Context.** The normative contract is E-1.2.26 (E-1.2.1 FROZEN + F.1 Part A and Appendix N + Appendix T). Packages E, E.1, the E.1 Errata and the Clarification are **not** contract documents [F: `CLAUDE.md`]. Every Appendix T amendment, T7 to T26, was appended verbatim on an Owner or Architect ruling. None was written by the agent [F: `WORKPLAN.md` log entries for each].

The departures follow. "Meas." means "does it change a measurement, unit, denominator or split".

| # | Departure | Approved by | Meas.? |
|---|---|---|---|
| 1 | Contract amendments T7 to T25 (E-1.2.4 to E-1.2.26): definitions that were missing from E-1.2.1, raised as CRs | Owner and Architect (D-1 to D-61) | **Yes**, by design: they define previously undefined quantities |
| 2 | **T24** (E-1.2.25): footprint anchor shift and a foot-ray range gate on the camera path (supersedes CR-007 and CR-026) | Owner D-54 | **Yes:** camera-path positions. Forklift median error 1.06 → 0.40 m on tuning cameras [F: `research/m1b/d54_report.md`] |
| 3 | **T25** (E-1.2.26): track stitching, joins across POW breaks, m_gap in seconds | Owner D-58, D-61 | **Yes:** identities and episodes. T25.2 is inert under v2 (limitation 16) |
| 4 | **Pre-registration v2 changes against v1:** d_p 2.0 → **3.0 m**; m_gap 5 frames → **1.5 s**; g_max 15 → **45 frames**; tracker package `trc_7flfpx52…`; T24 and T25 values; clearance band edge at 3 m added | Owner D-61; frozen 26 Nov | **Yes:** definitions and instrument values [F: `docs/preregistration_v2_FROZEN.md` §4] |
| 5 | Detector scope: fine-tuning (T-24) replaced by zero-shot YOLO-World / Grounding DINO | Owner D-42 (a), D-45 | Changes the detector, not the definitions |
| 6 | `trackers` library replaced by the Ultralytics ByteTrack fallback | D-45 fallback; AR-62 (D-47) | Instrument only |
| 7 | SmartSpaces EV-M not run in v1 (references infeasible, about 200 h); SmartSpaces excluded from v2 | D-39 (a); CR-039 deferred (D-63) | Population: no SmartSpaces event results |
| 8 | **CR-042:** the first v2 reporting run (`d20fb82`) was defective on the detector path (S5 could not read stitched object states). Fixed (AR-73) and re-run (`107f14b`). The first run stays on record with a banner | Owner D-65 (a), D-66 | **Yes**, for column C S5: IE share 0.768 → 0.697; EV-M1 and EV-M2 unchanged [F: `WORKPLAN.md` 27 Nov] |
| 9 | **CR-040:** the VR-E-041 value scan skips the hash bodies of generated IDs | Architect ruling, Owner-approved 27 Nov | No (a rule-scope fix) |
| 10 | **CR-038:** g_max should mean 1.5 s (reading b). It is still implemented as 45 frames, which is correct only at 30 fps. **Implementation deferred** | Owner D-63 ruling 4; D-72 makes it mandatory before formal evaluation | No effect on v2, where every recording is 30 fps. **Yes** for non-30-fps data (Safe and Unsafe Behaviours, 21.5–25.3 fps) |
| 11 | D-64 (a): the reporting run used the CPU S2 stored from the pilot (computed before the freeze); the test S2 was run on Colab T4. Equivalence checked (D-62 PASS) | Owner D-64, D-62 | Device differs; boxes are equal within 1.43e-5 at P99 |
| 12 | T25.1 stitching was selected at g_max 15 but runs at g_max 45 in v2 | Disclosed; v2 limitation 12 | Instrument |
| 13 | D-60 STEP 3 split addendum frozen while the STEP 2 S1 decode was still running (order deviation) | Disclosed in the log; not separately approved | No (the freeze reads S0 only) |
| 14 | Codex's D-69 changes: the v2 runner is now tuning-only; reporting and test are refused; EV-M7 terminology corrected | Owner D-69 | No published number changed |
| 15 | D-72 demonstration: Grounding DINO (exploratory, not the registered detector) as the primary mode; render source; AR-78 to AR-80 | Owner D-72 closure | Demonstration only; **not** the evaluation methodology |
| 16 | D-74: one-day exception to the workstream A pause for X4 | Owner D-74 | Exploratory; no criterion |
| 17 | `code_commit: uncommitted` in the provenance of the demonstration detector stores | Accepted for the demonstration (D-72 item 5); fix in the next research build | No |
| 18 | **Pushes with a failing or unchecked suite:** <br>• `13ea512` (W-03 merge, 1 test failing because of a symlinked `out/`; fixed under D-52); <br>• `e23b0ae` (`pytest -x` hit the argv-dependent `rv2_check` import; the full suite passed); <br>• two commits chained after `pytest \| tail` | Recorded per the `CLAUDE.md` work loop | No |

**v1 pre-registration** (`docs/preregistration_FROZEN.md`, frozen 14 Nov). v1 was not run on test. Its test reservation (D-37) carried over into the v2 test run.

**T22 and T23** (review and workflow contract) are implemented on `v02-review-ui` only. On `m0-implementation`, only T23.16 (VR-E-056) and the reference accessor are present [F: `CLAUDE.md`]. No departure from T22 or T23 is recorded beyond CR-028, CR-030 and CR-031, which were closed by T22.14, T23.16–T23.27 and T23.28 [F: `docs/CHANGE_REQUESTS.md` on `v02-review-ui`].

**D-45 ("v2 freeze") and Packages E / E.1.** Departures are listed above where recorded. Beyond those: UNKNOWN.

---

## 5. Results actually measured

**Status keys.** Unless stated, every figure is **MEASURED** on **synthetic** data. These are exploratory or experimental results, not validated (per `CLAUDE.md` wording). Automated events are **candidate** events. **Workstream A** = instrument and scientific results. **Workstream B** = demonstration and operations.

Exact numbers are copied from the cited file or log entry. Where a value appears in several places, the result file wins.

### 5.1 M0: fixtures (workstream A, verification)

| Metric | Value | Source and command | Status |
|---|---|---|---|
| Full suite at M0 | 1,704 passed, run twice from a clean clone | `reports/M0_report.md` | MEASURED (12 Nov) |
| Determinism: 12 artifact IDs | Identical across 2 runs at `e6072ef` (S0 `art_ssuxduiqkuxa3oenikwtlvbcuw` …) | `python -m rq1.pipeline.m0 <dir>`; `reports/M0_report.md` §3 | MEASURED |

### 5.2 M1a: oracle perception, SDG validation, 226 cameras (workstream A)

Source: `research/m1a/results_sdg.json` and `reports/M1a_report.md`. Commands: `research/m1a/run_m1a.py`, `evaluate_m1a.py`, `aggregate_m1a.py` at `d800a5c` [F: `WORKPLAN.md` 15 Nov]. Validation partition, pre-registration v1. All MEASURED.

| Metric | Value |
|---|---|
| References | 306 T21 references (303 assessable) |
| EV-M1 / EV-M2 (G1), BL-2 | 0.541 / 0.467 |
| EV-M1 / EV-M2 (G1), BL-3 | 0.974 / 0.925 |
| EV-M1 / EV-M2 (G1), BL-4 = BL-6 | 0.997 / 0.947 |
| BL-2 − BL-3, EV-M1 | −0.432, Target B [−0.513, −0.335] |
| BL-3 − BL-6, EV-M1 | −0.023, Target A [−0.040, −0.007], Target B [−0.072, 0.000] |
| GV-01 full_camera, forklift RMSE | 1.07 m (P95 1.48 m) |
| GV-01 full_camera, person RMSE | ceiling 0.41 m; eye level 94 m (816 object-frames above 5 m) |
| MR-01 | 1.0 (904 unit records, 56,726 artifact IDs) [F: `research/m1a/mr01_sdg.json`] |
| GV-05, MR-10, MR-11 | NOT RUN (no covariance) |

### 5.3 M1a: SmartSpaces validation, 19 cameras (workstream A)

Source: `research/m1a/results_smartspaces.json`. Command: `evaluate_m1a.py smartspaces run1 cameras 1` then `aggregate`, at `7812832`. All MEASURED unless marked.

| Metric | Value |
|---|---|
| CM-01 | 1.000 |
| **CM-03** | **0.567** |
| CM-04 | 0.632 |
| CM-05 | 0.000 detected / 0.017 detected+inferred |
| CM-08 | 0.000 |
| CM-10 | 0.000 |
| GV-01 RMSE, forklift (full_camera) | 33,275 m (heavy tail; diagnosed as shallow foot rays, which led to CR-026 and then T24) |
| GV-01 RMSE, person | 53 m |
| EV-M, CM-02, CM-06 | NOT RUN (D-39) |

### 5.4 M1b: detector probe and pilot (workstream A, validation, v1 rules)

All MEASURED unless marked.

| Item | Value | Source |
|---|---|---|
| Zero-shot probe, 100 frames / 20 cameras, seed 2026111901, best F1 | Grounding DINO: person R 0.95 / P 1.00, forklift 0.89 / 0.96, 16.5 s per frame. YOLO-World: person 0.90 / 0.98, forklift 0.63 / 0.92, 0.35 s per frame | `research/m1b/zero_shot_probe.json`, `.md` |
| Pilot, 206 cameras, BL-3..BL-6 (columns A / B / C) | Recall: A 0.97–1.00, B 0.74, C 0.11. Precision: A 0.94–0.95, B 0.55, C 0.22 | `research/m1b/pilot_results.json`; `reports/M1b_pilot_report.md` |
| Forklift tracking (column C) | Tracks on 16 % of forklift-visible frames; IDF1 0.24; 81 % of forklift detections below the 0.25 track-start threshold | same |
| **CM-03 (column C)** | 0.12 [0.10, 0.15] detected; 0.13 detected+inferred. C′: 0.09 | `reports/M1b_pilot_report.md` lines 295–296, 527–528 |
| C′ BL-6 recall | 0.07 | `WORKPLAN.md` 19 Nov |
| Tracker selection (D-55), 116 tuning cameras | Forklift IDF1 0.250 → 0.774; coverage 0.160 → 0.593; person IDF1 0.846 | `research/m1b/v2_tracker_grid.json`, `v2_tracker_selection.json`, `v2_tracker_report.md` |
| D-54 tuning, EV-M1 / EV-M2 | B-tune 0.793 / 0.505 → B-both (T24) 0.926 / 0.571; C-v2 0.578 / 0.329; C-pkg CM-03 0.51 | `research/m1b/d54_*_tune.json`, `d54_report.md` |
| D-57 m_gap sweep | Values in the file | `research/m1b/d57_mgap_sweep.json` |
| D-58 stitching | Person IDF1 0.846 → 0.919 | `research/m1b/d58_stitch_grid.json` |

D-58 and D-61 event figures in `d58_events_tune.json` and `d61_events_tune.json` are **marked superseded (defective, CR-042)**. Use `research/m1b/d61_events_tune_cr042.json` [F: `WORKPLAN.md` 27 Nov].

### 5.5 Pre-registration v2: reporting set, 110 cameras (workstream A)

Source: `research/v2/reporting_rerun_results.json` and `reporting_rerun_report.md`. Command: `run_v2.py run reporting_rerun 3`, `repeat`, `aggregate_v2.py`, `report_v2.py`, at `107f14b`. These partition commands are now refused (Codex, D-69). The defective first run is kept in `reporting_results.json`.

| Metric | Value | Status |
|---|---|---|
| C\|BL-6, iou_m 0.3: EV-M1 | 0.736 [0.636, 0.827] | MEASURED |
| C\|BL-6, iou_m 0.3: EV-M2 | 0.570 [0.480, 0.672] | MEASURED |
| C\|BL-6 by view, EV-M1 | ceiling 0.964; eye level 0.509 | MEASURED |
| A (oracle path), EV-M1 / EV-M2 | 0.991 / 0.991 | MEASURED |
| B (oracle boxes, camera geometry), EV-M1 / EV-M2 | 0.982 / 0.973 | MEASURED |
| GV-01 (B) | ceiling 0.468 m; eye level 0.573 m | MEASURED |
| GV-07 (B) | 0.817 m/s | MEASURED |
| MR-01 | 1.0 | MEASURED |
| Registered criteria on this set | Not the registered decision (slice = test; CR-041) | — |

### 5.6 Pre-registration v2: TEST, 471 cameras, 48 leakage groups (workstream A, once only, now closed)

Source: `research/v2/test_results.json` and `test_report.md`. Run once at `f5e7d28` on 27 Nov through the D-63 gate. Aggregation run twice, byte-identical. All MEASURED.

**Event metrics, BL-6, iou_m 0.3:**

| Path | View | EV-M1 [Target B] | EV-M2 [Target B] | EV-M7 (false and duplicate candidates per usable synthetic camera-hour) |
|---|---|---|---|---|
| **C (detector)** | all | **0.752** [0.689, 0.806] | **0.619** [0.577, 0.660] | **166.8** |
| C | ceiling | 0.932 | 0.725 | 127.1 |
| C | eye level | 0.572 | 0.500 | 206.3 |
| A (oracle) | all | 0.989 | 0.957 | 16.1 |
| B (oracle boxes) | all | 0.983 | 0.935 | 24.5 |

C at iou_m 0.5 and 0.7: 0.571 / 0.470 and 0.414 / 0.341 [F: `DECISIONS_NEEDED.md` D-66].

**Registered criteria:**

| Criterion | Target | Value [Target B] | Decision |
|---|---|---|---|
| C1-MR-01 | 1.0 | 1.000 | met |
| C2-GV-01 ceiling | ≤ 0.25 m | 0.434 m [0.407, 0.463] | **not_met** |
| C2-GV-01 eye level | ≤ 0.25 m | 0.775 m [0.685, 0.862] | **not_met** |
| C3-GV-07 | ≤ 0.15 m/s | 0.939 m/s [0.826, 1.041] | **not_met** |
| C4-GV-04 | abs bias ≤ 0.10 m | 0.000 | met (circular, **never evidence**) |

**Detector-box GV-01, forklift (C):** all 0.544 m; ceiling 0.504 m; eye level 0.600 m [F: `test_report.md` line 82 ff.].

**CM-03 was not computed in the v2 runs:** no CM keys appear in `test_results.json` [C: `grep`]. NOT RUN.

**Post hoc IE diagnostic on tuning data** [F: `research/v2/ie_inputs_diag_tune.json`]:
- every A|BL-6 IE event (92) and 102 of 104 on C fail a coverage clause.

**Write-up:** `research/v2/writeup_v2.md`.

### 5.7 M1c: exploratory synthetic results (workstream A)

All MEASURED on parametric or Blender-rendered synthetic scenes. Every result is exploratory and supports no registered criterion.

| Item | Key values | Source |
|---|---|---|
| X1 geometry screen, 24 parametric scenes, both views | Box anchor is the dominant E1 error. Rigid wheel-layout pose: ceiling forklift clearance RMSE 1.6 → 0.04 m at 0.66 pair-frame coverage | `research/m1c/X1_record.md`, `x1_results.json`; run twice, digest `5ae6eaec…` |
| X2 sensitivity | Eye-view tilt 1° → 1.33 m; ±10 % wheel layout costs centimetres | `research/m1c/X2_record.md`, `x2_results.json` (digest `107a2dc5…`) |
| X3 E2 occupancy | X1/X2 "bounds" are not bounds; error-aware margins cover all 12 scenes but are wide | `research/m1c/X3_record.md`, `x3_results.json` |
| P0 perception on R0 renders (E1_1001, E2_2006) | Registered S2: person recall 0.20–0.37, forklift 0.00–0.48. Grounding DINO: forklift 0.96 (ceiling), person up to 0.86, about 20 s per frame. Wheel rigid fit: E1 forklift median 0.11 m (box anchor 1.3 m) | `research/m1c/P0_record.md`, `p0_results.json` (digest `d669be0c…`) |
| X4 Stage 1, 12 X1 E1 scenes | Ceiling, M vs B-T24: worker 0.60 → 0.075 m; forklift 1.99 → 0.15 m; clearance 1.62 → 0.11 m. The coverage gain was later shown to be a heading-rule effect (X4-01). Eye level: no gain | `research/m1c/x4/x4_stage1_results.json`, `X4_record.md` (digest `c1427e31…`) |
| **X4 Stage 2, 4 held-out rendered E1 scenes (seeds 1014, 1016, 1021, 1023)** | Ceiling, reference box: person 0.440 → **0.122** m; forklift 1.446 → **0.635** m; clearance (vs B-T24-S4) 1.159 → **0.521** m. Ceiling, full detector path: clearance 0.751 m (vs 1.783). Eye level: person (M) **5.059 m** RMSE (median 0.139); forklift M 1.886 vs B-T24 0.602 m (+115 %). Coverage with detection 0.97 → 0.65 | `research/m1c/x4/X4_stage2_report.md`; `stage2/held_out/`; digest `041dcd04…282b`; recompute 2,380 values, 0 mismatches |

### 5.8 Workstream B: demonstration and operations (not evidence)

| Item | Value | Status | Source |
|---|---|---|---|
| W-03 read-back of stored artifacts | 7,473 of 7,473 folders pass | MEASURED (operational check) | `research/workflow/w02_readback.jsonl`; `WORKPLAN.md` (`v02-review-ui`) 21 Nov |
| D-72 demonstration on E1_1001 / E2_2006 | Detector mode: 3 UD (E1), 1 UD + 2 O (E2), 1 + 1 reports. Oracle: 2 NM (E1), 1 UD (E2). Registered YOLO-World: H and PC episodes only, no reports | MEASURED (demonstration, **not evidence**) | `WORKPLAN.md` (`v02-review-ui`) 30 Nov |
| Demonstration HTTP smoke and workflow check | Pass on the trial stores | MEASURED | `research/workflow/demo_smoke.py`, `demo_workflow_check.py` |

### 5.9 Not run

- E2 measurement on any dataset: NOT RUN.
- T-26q (D-59 frame-quality statistics): NOT RUN.
- T-26g and T-26e (tier-1 D-59 scenes): NOT RUN; deferred.
- The v1 test partition: NOT RUN.
- T-34 blinded reviewer study: NOT RUN (no reviewers).
- The D-71.2 annotation pilot (about 50 frames): NOT RUN [F: `WORKPLAN.md`; I: no record of it found].

No figure in this report is ESTIMATED except the runtime estimates, which the log labels as such.

---

## 6. Current state

### 6.1 Works end to end

- **The M0 fixture pipeline:** clips → S0 … S9 → export, deterministic.
- **The v2 pipeline on SDG tuning cameras**, in development mode: S2 stored → ByteTrack package → T25 stitching → T24 geometry → S5 BL-6 → S8. The command is `research/v2/run_v2.py dev-all` (tuning-only since D-69).
- **The Blender render → reference seal → staging → Grounding DINO / S2 → Method M evaluation**, through the X4 gate.
- **The review and workflow app on `v02-review-ui` / `v03`**, with the four demonstration stores in `out/review/`.

[F: `WORKPLAN.md`; `research/workflow/W-03_demo_guide.md`]

### 6.2 Partial

- **T-31 (integrity):** D-70 custody transfer not executed. The Owner holds it; the reconciliation draft awaits approval.
- **T-32:** the rendered, manual-landmark and mask arms.
- **T-33:** the E2 prototype; eye-level E1.
- **The detector-challenger arm.** Grounding DINO is the only detector that recognises the renders, at about 15–20 s per frame on CPU.

### 6.3 Broken or known defects

- **CR-038 is not implemented.** g_max and m_gap are frame-based, so they are wrong off 30 fps. This is mandatory before formal evaluation.
- **`research/datasets/part3/rv2_check.py` reads `sys.argv[3]` at import.** `pytest` with fewer than 3 arguments therefore fails `test_rv2_scripts_refuse_closed_recordings_before_decode`. Use `pytest -q -p no:cacheprovider tests` [F: `WORKPLAN.md` (`v02-review-ui`) 30 Nov; M].
- **`code_commit: uncommitted`** in the demonstration detector-store provenance.
- **The registered S2 detector (YOLO-World) does not recognise the procedural render assets** (P0). D-73 (asset realism) is open.
- **Eye-level geometry fails** both under the v2 criteria and under Method M (X4).

### 6.4 Test suite: real output today (1 Dec 2026)

**`m1c2-claude` at `c9b1c40`, the latest research branch.** Command:

```
tools/offline_tests.sh env PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider -rs tests
```

Result: `2982 passed, 17 skipped in 377.27s (0:06:17)`, exit 0 [C].

The 17 skips are all `Ultralytics runs in .venv-det only`:
- `tests/m1b/test_tracking_botsort.py`: 6;
- `tests/m1b/test_tracking_bytetrack.py`: 11.

0 failed, 0 errors.

**`v03` at `dad3eae`, the latest demo and UI branch.** Same command. Result: `3125 passed, 34 skipped, 9 warnings in 155.27s (0:02:35)`, exit 0 [C]. 0 failed, 0 errors.

The 34 skips break down as follows. Each is a skip condition written into the test; a skip is not a pass.

| Count | Test file(s) | Skip reason (as printed) |
|---|---|---|
| 17 | `test_tracking_botsort.py` (6), `test_tracking_bytetrack.py` (11) | Runs in `.venv-det` only |
| 7 | `test_v2_references.py`, `test_d58_events.py`, `test_d61_events.py` | "SDG S0 and T17 counts not present", "SmartSpaces S0 not present", or "stored S0 index not present (isolated worktree)" |
| 5 | `test_pilot_population.py`, `test_s3_config.py`, `test_v2_tracker_grid.py` | Local dataset records or stored pilot outputs absent |
| 2 | `tests/review/test_v02_acceptance.py` | "T-21 SDG validation outputs not present" |
| 1 | `test_d60_addendum.py` | Local split artifacts absent |
| 1 | `test_t23_25_stores.py` | "the main and 19 Nov stores are not on this checkout" |
| 1 | `test_t23_demo.py` | "SDG outputs not present on this computer" |

These data-dependent skips are expected on this branch: the D-72 isolation keeps SDG paths unreachable from the demo lineage [I]. That reason is not checked line by line.

**Notes:**
- The detector tests run only in `.venv-det`. The command is recorded in `WORKPLAN.md`, 28 Nov:
  ```
  PYTHONPATH=<tmp-pytest>:src .venv-det/bin/python -m pytest -q -p no:cacheprovider --noconftest tests/m1b/test_tracking_*.py tests/colab/test_arrival.py tests/colab/test_equivalence.py
  ```
  It last passed 41/41 on 28 Nov. It was **not re-run today**.
- In a source-only checkout (no `data/`, `out/` or `.venv-det`), 12 more tests skip by design: 2,862 passed and 29 skipped at Codex's commit [F: `docs/AGENT_CONTRIBUTIONS.md`].

---

## 7. How to reproduce

### 7.1 Hardware and environment

[F: `docs/ENVIRONMENT.md`; `WORKPLAN.md` §0]

- **Machine:** Intel i7-5650U, 4 threads, 8 GB RAM, macOS 12.7.6 x86_64, no GPU.
- **Main environment:** `.venv`, CPython 3.15.2 (uv-managed), pinned by `requirements.lock`.
  ```
  ~/.local/bin/python3 -m venv .venv
  .venv/bin/python -m pip install --only-binary=:all: -r requirements.lock
  ```
  `rq1` is not installed; every command uses `PYTHONPATH=src`.
- **Detector environment:** `.venv-det` (git-ignored), from system Python 3.9.6, with torch 2.2.2 CPU, ultralytics 8.4.215, transformers 4.57.6 and opencv-python 4.10.0.84. The CLIP fork is pinned at `7ffa84b`. Pins are in `research/m1b/requirements_detector.txt`.
- **Weights** go in git-ignored `out/m1b/weights/`. Hashes are in `NOTICE.md`.
- **Ultralytics settings** live in `out/m1b/ultralytics_config` (`YOLO_CONFIG_DIR`, `sync: false`). Never import Ultralytics without it, or a settings file is created in the home folder.
- **Blender 4.5.17 LTS** is installed outside Git (D-71.1).
- **Colab** (D-60, D-63): the Owner runs `research/colab/s2_detect.ipynb` (see `research/colab/HOWTO.md`). The agent never uploads.
- **Offline tests:** `tools/offline_tests.sh` (macOS `sandbox-exec`; loopback allowed).
- **Commit gate:** `tools/commit_if_green.sh`.

### 7.2 Data

All data is outside Git and git-ignored [C: `du`, `ls`, names only].

| Location | Size | Content |
|---|---|---|
| `data/raw/sdg/` | 17 GB | SDG; **mixed with the closed lineage** |
| `data/raw/smartspaces/` | 24 GB | SmartSpaces, including the D-59 `MTMC_Tracking_2026` scenes |
| `data/raw/real/` | 5.6 GB | SmartSpaces real 026/027 and Safe and Unsafe Behaviours |
| `data/derived/` | — | Derived data |
| `out/` | 9.8 GB | Pipeline outputs; the main folder's `out/` is shared with all worktrees by symlink |

**Qualification, licences and hashes:** `research/datasets/qualification.md` (Parts 1–5) and `research/datasets/part5/`.

**Pinned revisions:**
- SDG: `d5b88d3…`, OpenMDW-1.1.
- SmartSpaces: `d38193b`, CC BY 4.0.

### 7.3 Seeds, manifests and freezes

[F: as cited]

**Seeds:**

| Seed | Use |
|---|---|
| 2026111901 | Probe frames |
| 2026111902 | Pilot frame check |
| 2026111402 | Bootstrap |
| 2026112459 | D-59 tier-2 draw |
| 2026111903 | W-01 demo draw |
| 2026112901 | D-72 stores |
| 1014, 1016, 1021, 1023 | X4 Stage 2 (`research/m1c/x4/x4_stage2_seeds.json`) |
| 9001–9148 | Generated family C, withheld (`research/m1c/allocation_v1.json`) |

**Freezes and records:**
- `docs/preregistration_FROZEN.md` (v1).
- `docs/preregistration_v2_FROZEN.md` and `docs/preregistration/freeze_record_v2.json` (SHA-256 `6f7ca439…`).
- `v2_addendum_record.json`, `window_lock_v2.json`, `test_readiness_v2.json`, `test_s2_arrival_v2.json`.
- `freeze_record_X0b-A1.json`.

**Camera sets:** `research/m1b/v2_camera_sets.json` (116 tuning, 110 reporting).

**Colab manifests:** `research/colab/*_manifest.json`.

**X4:** manifest `x4_stage2_manifest.json` (`d6104bc7…0fe0`); approval pin `x4_stage2_approval.json`; seals `x4_reference_seals.json`.

### 7.4 Commands

Run all commands from the repository root.

```sh
# Full suite (any branch)
tools/offline_tests.sh env PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider tests

# M0 fixture pipeline (deterministic)
PYTHONPATH=src .venv/bin/python -m rq1.pipeline.m0 <out_dir>

# v2 pipeline, development (tuning cameras only since D-69)
PYTHONPATH=src .venv/bin/python research/v2/run_v2.py dev-all 3
PYTHONPATH=src .venv/bin/python research/v2/run_v2.py dev-repeat 3     # MR-01
PYTHONPATH=src .venv/bin/python research/v2/aggregate_v2.py dev
PYTHONPATH=src .venv/bin/python research/v2/report_v2.py dev
```

The reporting and test runs (`run_v2.py run reporting_rerun|test 3`) ran at `107f14b` and `f5e7d28`. **They must not be run again:** D-66 closes the test, and the current code refuses both.

**X4 evaluation** (`m1c2-claude`): `research/m1c/x4/x4_stage2.py` and `x4_stage2_recompute.py`. The run order and gate are in `research/m1c/x4/X4_stage2_preexecution_package.md` and `X4_execution_gate_corrections.md`. The exact invocation was not checked for this report: UNKNOWN beyond these files.

**Demo (D-72, `v02-review-ui` or `v03`).** The guide is `research/workflow/W-03_demo_guide.md`. Naming note: in `WORKPLAN.md`, W-03 is the D-51 task; the demonstration guide reuses the name.

```sh
export STORE=out/review/demo_r0_detector_live_20261201
PYTHONPATH=src .venv/bin/python -m rq1.review init --store $STORE --owner owner_demo   # sets passphrases
PYTHONPATH=src .venv/bin/python -m rq1.review demo-users --store $STORE
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.review serve --store $STORE --port 8765
# open http://127.0.0.1:8765
```

Rebuilding the demonstration stores (from the guide, §5):

```sh
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/demo_render_build.py --perception detector_gd \
    --renders ../ai-surveillance/out/m1c/render/clips --p0 out/demo_render/gd_raw --out out/demo_render/detector_gd
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.workflow demo --source render \
    --root out/demo_render/detector_gd --store out/review/demo_r0_detector_live_20261201 --seed 2026112901
```

Stores present today [C: `ls out/review`]:
- `demo_r0_{detector,oracle}_{rehearsal,live}_20261201`;
- `trial_detector`, `trial_oracle`;
- `registry.json`.

**Demonstration date.** The D-72 records say 1 Dec. The Owner later said 2 Dec [M only].

---

## 8. Known limitations and risks

1. **CM-03 forklift coverage on the detector path is low.**
   - Pilot column C: CM-03 0.12. Forklift tracked on 16 % of visible frames.
   - After the D-55 package, forklift coverage is 0.593 and C-pkg CM-03 is 0.51 (tuning cameras).
   - **CM-03 was not computed in the v2 reporting or test runs.**
   - On SmartSpaces (oracle), CM-03 is 0.567.

   Consequence: missed exposure is dominated by forklift detection and tracking, mainly at eye level [F: §5.3–5.6 sources].
2. **Eye-level geometry fails.**
   - v2 test GV-01 eye level: 0.775 m (target ≤ 0.25 m).
   - X4 Stage 2: person RMSE 5.06 m with Method M; forklift is worse than the box anchor.
   - The likely cause is partial occlusion behind the forklift. This was not checked against the masks [F: `X4_stage2_report.md` Q3].
3. **E2 status.** No E2 measurement exists.
   - T-07 found no public dataset with a worker and an elevated load plus a height reference [F: `research/e2/E2_feasibility_report.md`].
   - Only parametric screens (X1–X3) and one render (E2_2006, P0) exist.
   - E2 definitions are open (CR-044).
   - D-74 forbade new E2 experiments.
   - E2 is measurement-only. There is no taxonomy, and no energy, fall-probability or severity quantity.
4. **Synthetic-only scope.** Every result is synthetic (D-67 D5). Real-world validity, readiness and natural alert frequencies are outside the claim scope.
   - Real footage is held under `data/raw/real/` (5.6 GB, D-21 "testing only").
   - It must not be used in the D-67 phase [F: `CLAUDE.md`].
5. **Test-partition integrity.**
   - The SDG test (480 closed recordings / 471 test cameras, 48 groups) was opened once (27 Nov) and is **permanently closed (D-66)**.
   - About 22 GB of closed-lineage material is still in the development workspace: `data/raw/sdg/members`, `out/t17_sdg`, `out/t20_sdg`, `out/v2/run/test`, `out/colab*`, the mixed `out/s0_sdg` and others.
   - The custody transfer (D-70 A) was **not executed**. It is deferred (D-72) and awaits Owner reconciliation [F: `DECISIONS_NEEDED.md` D-70; `research/m1c/custody/RECONCILIATION.md`].
   - The deny rules (`src/rq1/custody`) cover current entry points only.
   - **The D-72 STEP 0 review found two guard defects:** D1, a check/open race; and D2, an unconfined `media_path`. It also found three inherent gaps (rename, copy, unlisted derivative IDs) [F: `research/workflow/D72_STEP0_INDEPENDENT_SAFEGUARD_AND_SOURCE_GATE_ASSESSMENT.md`].
   - **External copies** (Owner Google Drive and Colab uploads under D-60 and D-63) are not attested. UNKNOWN.
6. **Reserved data.** The v2 reporting set (110), the SmartSpaces tiers (118) and generated family C are reserved (allocation-v1). The 116 tuning cameras are continuity-only.
7. **Data and licensing.**
   - Repository: AGPL-3.0 (D-43), because Ultralytics is AGPL.
   - YOLO-World and CLIP weights are third-party.
   - SDG is OpenMDW-1.1; SmartSpaces and Safe and Unsafe Behaviours are CC BY 4.0. No frames from Safe and Unsafe Behaviours are in the repository.
   - The CLIP licence row was missing from the pilot S2 artifact. It is recorded separately in `research/m1b/pilot_license_components.json`.
   - The repository was noted as **public** on 9 Nov [F: `WORKPLAN.md` S-01 entry]. Its current visibility was not checked: UNKNOWN.
8. **Render asset realism (D-73 open).** The rendered results partly measure an asset gap. Shape mismatch also limits Method M (Stage 1 forklift 0.154 m against Stage 2 0.635 m).
9. **Compute.** CPU-only laptop. Grounding DINO takes about 15–20 s per frame and Blender about 12 s per frame. Long runs have stopped on battery or sleep (19 Nov).
10. **Branch divergence.** The M1c work (`m1c2-claude`) and the demo work (`v02-review-ui` / `v03`) are not merged into `m0-implementation` or `main`. Each branch's records (WORKPLAN, DECISIONS, CRs) differ.
11. **Process.** Four ARs are still PROPOSED (AR-68, AR-69, AR-70, AR-72) and were never reviewed.

---

## 9. Open TODOs and recommended next steps (priority order)

The order follows the Owner's stated post-demonstration priorities [M; F: D-72 closure on `v02-review-ui`]. The recommendations are the author's [I].

1. **Decide the integration line.**
   - Merge `m1c2-claude` into `m0-implementation` (no rebase, no force).
   - Decide whether `v02-review-ui` / `v03` stay separate.
   - Bring `main` up to date by a PR.
   - Do this before new work, so that the records converge.
2. **Implement CR-038** (temporal thresholds on the real video timebase, reading (b)). Mandatory before any formal evaluation (D-72 item 4).
3. **Fix provenance:**
   - `code_commit: uncommitted`;
   - the import-time `sys.argv[3]` read in `rv2_check.py`.
4. **D-76** (X4 Stage 2 errata and the X5-A event-link diagnostic). Approved per memory only; it is not recorded in any branch. Confirm it with the Owner, record it, then start STEP 0 after the demonstration [M].
5. **Owner decision on the X4 view-dependent follow-up** (X4 Stage 2 report, Q5). Investigate eye-level occlusion against the masks; this is descriptive.
6. **D-73 asset realism.** Recommended option: (d), procedural first, then licensed downloads if approved, then a sparse-frame appearance screen. Needed before scaling renders or judging the registered detector on renders.
7. **The D-71.2 annotation pilot** (about 50 frames, 20 % double-marked), and recruitment of T-34 reviewers.
8. **Get the open ARs reviewed:** AR-68, AR-69, AR-70, AR-72. Also CR-029, CR-037 and CR-044 (E2 definitions; needed before any E2 measurement).
9. **D-70 custody.** The Owner approves the reconciled manifest and runs the custodian script. The agent then re-runs the inventory and isolation checks.
10. **Fix the D-72 STEP 0 guard defects D1 and D2** in `src/rq1/custody`.
11. **D-68:** prepare an independently reviewed amendment and pre-registration before any new confirmatory population (family C). **Never use the closed SDG test.**
12. **Later:**
    - T-26q;
    - T-26g and T-26e (tier-1 D-59 scenes, after a later Owner decision and the R-2 gate of AR-70 item 5);
    - SmartSpaces v2 references (CR-039).

---

## 10. File map

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Standing agent instructions, contract precedence, "Never" list |
| `WORKPLAN.md` | Task tables (§1–§3a), Owner pre-approvals (§0), Progress log (all sessions) |
| `DECISIONS_NEEDED.md` | Owner decisions D-1 to D-75 (D-72 on `v02-review-ui`) |
| `docs/CHANGE_REQUESTS.md` | CR-001 to CR-044 and AR-1 to AR-80 |
| `docs/AGENT_CONTRIBUTIONS.md` | Contribution register (from 27 Nov) |
| `docs/contract/` | Normative contract: E-1.2.1 FROZEN, F.1, Appendix T (T7–T26) |
| `docs/plan/` | M1c measurement plan; Package F handoff (§14 = new WPs) |
| `docs/methodology/` | Background only; **never implement from it** |
| `docs/preregistration*_FROZEN.md`, `docs/preregistration/` | v1 and v2 pre-registrations, freeze records, locks, arrival record |
| `docs/ENVIRONMENT.md`, `requirements.lock`, `requirements.in` | Main environment |
| `LICENSE`, `NOTICE.md` | AGPL-3.0; third-party data and weights with hashes |
| `src/rq1/` | Package (see §1.2) |
| `tests/` | Pytest suite by module; `tests/conftest.py` has the network guard |
| `fixtures/` | Committed fixtures and manifests |
| `tools/` | `offline_tests.sh`, `commit_if_green.sh` |
| `reports/` | `M0_report.md`, `M1a_report.md`, `M1b_pilot_report.md`, `T-01_vr_coverage.md` |
| `research/e2/` | E2 feasibility report (T-07) |
| `research/datasets/` | Qualification (Parts 1–5), frame-quality checks, D-59 report |
| `research/m1a/` | M1a run, evaluation and diagnosis scripts and results |
| `research/m1b/` | Detector probe, pilot, tracker selection, D-53 to D-61 diagnostics |
| `research/preregistration/` | v2 values, references, freeze and lock scripts |
| `research/colab/` | Colab S2 notebook, runner, manifests, equivalence and arrival checks |
| `research/v2/` | v2 runner, aggregation, reporting and test results and reports, write-up |
| `research/m1c/` | Allocation, custody kit, X1–X3, P0, render (`render/`), X4 (`x4/`), Codex review |
| `research/review_ui/`, `research/workflow/` (`v02-review-ui`) | V-02 and W-01 to W-03 reports, demonstration guide and evidence brief, demo build scripts |
| `research/notebooks/` | Notebooks; their organisation is on `chore/notebook-organization` (PR #2, open) |
| `data/` (git-ignored) | Raw and derived datasets |
| `out/` (git-ignored) | All generated artifacts, review stores, weights, logs |
