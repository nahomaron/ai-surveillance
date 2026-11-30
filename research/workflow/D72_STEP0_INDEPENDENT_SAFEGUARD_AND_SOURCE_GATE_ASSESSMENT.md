# D-72 STEP 0 — independent safeguard and source-gate assessment

**Author:** Claude Code (Principal Software Engineer), 2026-11-30. **Scope:** the Owner's conditional authorization of 30 Nov (read-only review, synthetic tests, disposable worktree). **Reviewed:** Codex `dee2278a434f3250a30bb30b52d92cd38acd6b04` (corrections) and `97de2cd` (follow-up record), on `codex/d72-safeguards-review`, against Claude Code's port `9a4ac5e` and the bases `89aeba0` (`v02-review-ui`) and `bcb8177` (`m0-implementation`).

**Recommendation: BLOCKED** for the v2 tuning-camera source as specified in D-72 R1. **CONDITIONAL GO** is available only for the Codex guard corrections themselves, as a defence-in-depth layer, once defects D1–D2 below are fixed and reviewed. Section 7 gives the fallback.

**Nothing in this assessment opened a data file.** No `data/` or `out/` location was listed, read or hashed. No store was built, nothing was merged and no branch other than the new assessment branch was written. Facts about stored locations come only from committed, names-only records (cited). The disposable worktree `../ai-surveillance--d72-review` is detached and has no `data/`, `out/` or detector-environment links.

Labels used throughout: **[V]** verified in this review by execution or by reading committed text; **[R]** taken from a committed record that I did not re-derive; **[A]** an assumption or inference that has not been verified.

---

## 1. Independent code review of the Codex corrections

Every changed line of the seven source files was read (`git diff 9a4ac5e dee2278`). `97de2cd` changes only the review record and the contribution register.

### 1.1 What the corrections do correctly [V]

| Area | Change | Assessment |
|---|---|---|
| `closed_lineage.is_closed_path` | Checks both the given and resolved path; case-folds each component; refuses regular files with `st_nlink > 1` | Sound. All 48 runs, 480 recordings and 951 S1/S3 IDs in the deny set are already lower-case [V: counted], so case-folding cannot cause a missed match. |
| `checked_path` / `checked_file` | Name check, then resolve, then `is_relative_to(root)`, then regular-file check | Sound for static aliases (symlink, directory symlink, `..`, case). |
| `refuse_entry` | Extends checked keys (`recording_id`, `s0`, `s1`, `s3`, `s4`, `s4_artifact_id`, `s5_artifact_id`, `video`); rejects non-string IDs | Sound as far as the deny set reaches (see D4). |
| `review/frame.py` | Guards every JSON and Parquet read and the video path; `describe` rejects unknown targets | Sound, apart from the legacy index (D3). |
| `review/server.py` | Unknown batch target returns 404; `_stream` goes through `media_path` | 404 handling sound; `media_path` has no root (D2). |
| `review/store.py` | `_path` pins every store file to its registered location and refuses symlinked store files; `_batch_path` rejects path-like batch IDs; `targets()` re-checks entries | Sound. Directory listing in `batches()` remains a metadata-only `iterdir`, which reads no content. |
| `workflow/clips.py` | `frame_hashes` opens through `media_path` | Same caveat as D2. |
| `workflow/demo.py` | Every read guarded; `recordings()`/`camera()` refuse unknown or non-validation runs and recordings; `_families` refuses an S0 shared with other populations before any Parquet read | Sound fail-closed behaviour, but still built on the legacy index (D3). |
| `workflow/store.py` | `register_episode`, `intake` and `episodes()` re-check entries; report log and demo manifest use `_path` | Sound. |
| `WorkflowHandler` | Inherits `Handler._stream`, so both clip routes reach `media_path` | Sound [V: `src/rq1/workflow/server.py:60`, `:268`]. |

### 1.2 Independent adversarial probes [V]

Script: synthetic files in a temporary directory only ([`d72_guard_probes.py`](d72_guard_probes.py); run with `PYTHONPATH=src tools/offline_tests.sh <python> research/workflow/d72_guard_probes.py`). Protected names were taken from the guard's own deny set; no real closed file exists under those temporary names. Run twice under `tools/offline_tests.sh` on `97de2cd`, identical output both times.

| # | Probe | Result |
|---|---|---|
| P1 | Benign file under its root admitted | PASS |
| P2 | Path naming a closed recording refused | PASS |
| P3 | Symlink alias to a closed path refused | PASS |
| P4 | Hard link to a closed file while both names exist (`nlink` 2) refused | PASS |
| P5 | Hard link kept after the closed name is removed (`nlink` 1; a rename) | **GAP** |
| P6 | Byte copy of closed content under a benign name | **GAP** |
| P7 | Check passes, then the path is swapped to a symlink before the read | **GAP**: the read returned the sealed bytes |
| P8 | `media_path` on a regular file outside any approved root | **GAP**: admitted |
| P9 | `refuse_entry` on a closed S5 artifact ID that is not in the deny set | **GAP**: admitted |
| P10 | Upper-case alias of a closed recording directory refused | PASS |
| P11 | Directory symlink alias in mid-path refused | PASS |
| P12 | `..` escape from the designated root refused | PASS |

### 1.3 Defects and residual limitations

| ID | Severity | Finding | Required correction |
|---|---|---|---|
| **D1** | Material | **Check/open race (P7).** `checked_path`, `checked_file` and `media_path` return a path; the caller later opens it by path (`read_text`, `pq.read_table`, `av.open`, `open` in `_stream`). Anything able to replace the path in between defeats the check. Codex recorded this as outside its verified boundary. | For demo inputs: open once with `O_NOFOLLOW`, `fstat` the descriptor, compare device, inode and size with the checked file, hash the bytes read and compare with the manifest SHA-256 (§3), then parse only from that descriptor or buffer. |
| **D2** | Material | **`media_path` has no root (P8).** Video streaming and frame hashing refuse closed names only. Any other regular file whose path reaches `targets.json` or `wf_episode.jsonl` is served. | Stream and decode only manifest-listed media under the approved media root, verified by SHA-256 (§3). |
| **D3** | Blocking for R1 | **Legacy index still loaded.** `SdgFrame.__init__` (`frame.py:54`) and `SdgDemoSource.__init__` (`demo.py:76`, `:99`) read `out/s0_sdg/index.json` and S0 session tables. The Owner's direction of 30 Nov forbids loading it, directly or indirectly. | The demo must use a new manifest-driven source that never constructs `SdgFrame` or `SdgDemoSource`. Both classes may stay for v02 review history, but the demo CLI must not reach them. |
| **D4** | Inherent limit | **Deny set covers names only (P5, P6, P9).** It knows the 48 runs, 480 recordings and 951 oracle-path S1/S3 IDs [R: `research/datasets/part3/t17_counts_sdg.json`; V: counts]. It does not know the closed recordings' S2, detector-path S3, S4 or S5 IDs, or any renamed or copied file. A closed derivative stored under `artifacts/<id>/` with no recording or run name in its path is admitted. | This is why the demo source must be an allowlist bound to content hashes and lineage, not a denylist. The denylist stays as a second layer. |
| **D5** | Operational risk [A] | **The hard-link rule may refuse legitimate demo videos.** The committed scan records 553 hard-linked files under `data/raw/sdg` and 112 other-SDG member files in `out/colab_upload/rq1_colab`, which share inodes with the member copies [R: `research/m1c/custody/reconcile_scan.json` on `m1c1-claude` `a505a48`]. Whether any tuning video is hard-linked is unknown. | Do not relax the rule. If an approved video is hard-linked, the custodian makes a single-link copy into the demo store, hash-verified against the manifest. |
| **D6** | Minor | Several readers parse `base.json` or `pipeline.json` before `refuse_entry` inspects the IDs inside. Directory names are `rec_<id>` for all 480 closed recordings [V], so the path check catches closed recordings first. | Acceptable for v02 review; superseded for the demo by the manifest source. |
| **D7** | Minor | `is_closed_path` treats a missing file as not closed. The subsequent open then fails, so nothing leaks. | None. |
| **D8** | Platform | macOS only. Codex found that the Linux launcher leaves loopback down; I did not test Linux. | Demo runs on macOS only. |

**Verdict on the corrections:** they are correct and an improvement over `9a4ac5e`, and I found no regression in them. They are **not sufficient** as the access boundary for D-72 because of D1–D4. I recommend accepting them as defence in depth, with D1 and D2 corrected in the manifest-driven demo source (§3) rather than in the general guard.

## 2. Test evidence

### 2.1 Full suite on `97de2cd` [V]

Command, from the detached review worktree, twice:

```sh
tools/offline_tests.sh "<repo>/.venv/bin/python" -W ignore::RuntimeWarning -m pytest -q -p no:cacheprovider -ra
```

| Run | Exit | Passed | Failed | Skipped | Time |
|---|---:|---:|---:|---:|---:|
| 1 | 0 | 2,797 | 0 | 24 | 117.2 s |
| 2 | 0 | 2,797 | 0 | 24 | 115.0 s |

The two skip lists are identical line for line. The counts equal Codex's reported counts for `dee2278`. Codex's eight new custody regressions and its macOS DNS-transport test are included and pass.

### 2.2 Skipped-test limitations

| Count | Reason | What is therefore unverified |
|---:|---|---|
| 11 | Ultralytics runs in `.venv-det` only | Detector and tracker behaviour |
| 2 | `.venv-det` not present | Detector-path S3 |
| 3 | Local dataset records not present (`test_pilot_population.py`) | Pilot population against stored records |
| 2 | T-21 SDG validation outputs not present (`test_v02_acceptance.py:444`, `:459`) | Review UI on stored SDG sources |
| 1 | SDG outputs not present (`test_t23_demo.py:113`) | **The T23 demo source on stored data**, the path D-72 would use |
| 1 | No registry on this computer (`test_t23_25_stores.py:133`) | Live store registry |
| 1 | Held SDG run not present (`test_t17_oracle_truth.py:303`) | Deny rule against a real held run |
| 1 | Held SDG shard 00538 not present (`test_t17_oracle_truth.py:352`) | Deny rule against the real mixed archive |
| 1 | v2 freeze record not on this branch (`test_closed_lineage.py:62`) | Deny-rule parity with the v2 freeze |
| 1 | Colab package not on this branch (`test_closed_lineage.py:55`) | Colab deny inventory (Codex: must be reconciled with all 480 recordings) |

Because no stored input is present in the review worktree, **nothing in this suite exercises a real store, a real tuning artifact, a real video or the detector environment.** Stored-source parity, real-media playback and hard-link status of real files are unverified.

### 2.3 Codex's own evidence [R]

`CODEX_D72_SAFEGUARDS_REVIEW.md`: 2,797 passed / 24 skipped, twice, on `dee2278`; 8 new regressions fail on `9a4ac5e` and pass on the corrections; the follow-up loader probe used synthetic Parquet only. I treated these as claims to be checked, not as evidence of sufficiency.

## 3. Unresolved access paths

| Path | Reaches | Status after `dee2278` | Status needed for the demo |
|---|---|---|---|
| `SdgFrame` (`review/frame.py`) | legacy index, S1, S3, S4, S5, video | Guarded by name and root; loads the legacy index | Not used by the demo |
| `SdgDemoSource` (`workflow/demo.py`), `python -m rq1.workflow demo` | legacy index, S0 session, S1, S4, S5, video | Guarded by name and root; loads the legacy index; refuses mixed S0 | Not used by the demo; the demo CLI uses the manifest source only |
| `Handler._stream` (both clip routes) | any path in `targets.json` or `wf_episode.jsonl` | Name check only (D2); race (D1) | Manifest-listed, hash-verified media only |
| `clips.frame_hashes` | any video path | Same as above | Same |
| `Store` / `WorkflowStore` files | store directory | Pinned to registered paths | Unchanged |
| `review/registry.py` (`registry.py:35`, `:72`, `:76`) | registry and store metadata | Unguarded reads; registry contents only | Acceptable: no dataset content |
| Historical scripts (`research/datasets/part3/*`, downloader, T17 oracle) | members, archives, S0 | Partly guarded [R: Codex] | Outside the demo boundary; must not be reachable from the demo CLI |
| Concurrent replacement, inherited descriptors, loopback relays | — | Not verified by Codex or by me | Run only from a trusted workspace with no sealed input reachable (D-70 still on hold, so this is **not yet true** of the main workspace) |

## 4. Source-gate findings for the v2 tuning cameras

### 4.1 What committed records establish

- **The tuning population** is fixed by `research/m1b/v2_camera_sets.json` (commit `a586133`, D-53): 13 runs, 116 cameras, each with `rec_id`, `run`, `camera`, `viewpoint`, disjoint from the 110 reporting cameras [R].
- **The frozen split** appears in `docs/preregistration/freeze_record_v2.json` only as split-manifest artifact IDs with payload SHA-256 (`split.X0b`, `split.X0b-A1`). The split-manifest payloads themselves are stored artifacts, not committed [V: key structure].
- **The tuning S5 artifacts** of the post-CR-042 run are in `out/v2/dev` (CR-042 / D-65 a, commit `107f14b`, Progress log entry of 2026-11-27) [R]. **No committed record lists their per-camera S5, S4, S3 or S2 artifact IDs or content hashes** [V: searched every tracked JSON on `m0-implementation`; only aggregates exist, for example `research/v2/ie_inputs_diag_tune.json`, `research/m1b/d61_events_tune_cr042.json`].
- **`out/v2/dev`** holds 14,154 files, none of them named by run or recording [R: `reconcile_scan.json`]. Names alone therefore cannot show its coverage.

### 4.2 Why the source is BLOCKED

1. **Every tuning recording's lineage passes through the mixed S0 registration.** The whole SDG S0 consists of two artifacts in `out/s0_sdg` covering 720 recordings and 708 calibrations, **including the closed runs** [R: `reconcile_scan.json`, `known_content_mixed`; D-70 reconciliation draft]. The S1 of every tuning camera, and so every S2–S5 above it, names one of those two S0 artifacts as an input [A: by the pipeline's input-spec design; not opened]. The Owner's rule (§3 of the 30 Nov direction) applies: an artifact whose ancestry cannot be resolved without the D-70-held index is ineligible until a separately authorized verification method is approved.
2. **Whether a mixed ancestor counts as "depending on prohibited closed-lineage content"** is a custody and scientific-independence decision. I do not decide it. The closed rows in a shared S0 do not plausibly flow into a tuning S1 [A], but the S0 artifact itself is closed-lineage material under D-70, and its digest covers closed rows.
3. **Per-camera artifact identities are not in Git.** To build the manifest from committed records alone, the IDs and hashes would have to come from opening `out/v2/dev` manifests, which this authorization does not permit.
4. **Member videos** are in `data/raw/sdg/members`, a location D-70 records as mixing closed and validation runs, with hard-linked copies elsewhere [R]. The video files of the 116 tuning recordings are individually named [A], but their presence, hard-link status and hashes are unverified.
5. **The shared workspace still holds sealed material** (D-70 on hold). D1 and the unverified concurrency boundary matter more while that is true.

### 4.3 What would close it (for Owner decision; not authorized here)

A **custodian-produced tuning-only extract**: the Owner, acting as custodian under D-70, runs a Codex-reviewed, names-and-hashes script that reads the mixed S0 index and `out/v2/dev` manifests and emits, for the 116 allowlisted tuning recordings only, the rows of §5. Agents never open the mixed index. Codex then verifies the extract independently. Only after that does Claude Code build the demo source from the extract.

## 5. Proposed source-manifest specification (proposal; not built)

**File:** `demo_source_manifest.json`, committed in Git, canonical JSON, with its own SHA-256 recorded in the D-72 STOP entry. **Immutable** per demonstration configuration: any change is a new manifest with a new digest and a new review.

**Header:** `manifest_version`; `demo_configuration` (`BL-6`, detector path, T24, T25, config IDs copied from `freeze_record_v2.json`); `population_source` (`research/m1b/v2_camera_sets.json` at commit, plus its blob SHA); `split_manifest` (`spm_id`, `artifact_id`, `payload_sha256` copied from `freeze_record_v2.json`); `producer` (who ran the extract, the script commit, date); `independent_verifier` (Codex review reference); `permitted_use` = `D-72 workstream B demonstration only; not scientific evidence; never feeds workstream A`.

**One entry per recording:**

| Field | Content | Source of truth |
|---|---|---|
| `rec_id`, `run`, `camera`, `viewpoint` | identity | must equal `v2_camera_sets.json` tuning entry |
| `partition` | `tuning` | `v2_camera_sets.json`; cross-checked against the split-manifest payload |
| `session` | S0 session reference and row digest | custodian extract |
| `video` | relative path under the approved media root, byte size, SHA-256, `nlink` at extraction | custodian extract |
| `lineage` | ordered list S0 → S1 → S2 → S3 (raw) → S3 (T25 stitched) → S4 → S5, each with `artifact_id`, payload SHA-256, `code_commit`, `config_id`, and declared input IDs | artifact manifests, verified with `rq1.ids.artifact.verify` |
| `post_cr042` | `true`, with the evidence (S5 spec lists the stitched S3 as input, AR-73) | artifact spec, not a date |
| `closed_lineage_check` | result of the deny rule on every ID and path in the entry | builder |
| `files` | for every file the demo will open: relative path, size, SHA-256 | custodian extract |

**Builder and verifier requirements:**

1. **Fail closed.** Any missing field, identity mismatch, hash mismatch, unresolved input ID, non-tuning partition, deny-rule hit or unknown file refuses the whole manifest, not just one entry. A missing expected artifact is a STOP (D-72 R1).
2. **Lineage closure.** Every declared input of every listed artifact is itself listed, up to S0 and the video. An input that cannot be resolved without the legacy index makes the entry ineligible (Owner §3).
3. **No self-authorization.** The builder's success is not authorization. The manifest is authorized only by (a) Codex's recorded verification of the manifest digest and (b) the Owner's GO.
4. **Open-time binding (D1, D2).** The demo source opens only files listed in `files`, by `O_NOFOLLOW` descriptor, checks `fstat` against the checked file, hashes the bytes and compares with the manifest before parsing. Media are copied once into the demo store as single-link files and served from there.
5. **No legacy index.** A test asserts that the demo CLI never opens `out/s0_sdg/**`, using an open-spy over `builtins.open`, `os.open`, `pathlib`, `pyarrow` and `av`.
6. **Deny rule kept** as a second layer on every path and ID.
7. **Separation from A.** The manifest is read only by the demo builder and server; no workstream A code imports it.

## 6. Lineage and partition verification requirements

1. **Partition:** each `rec_id` appears in the tuning list of `v2_camera_sets.json`, not in its reporting list, and not in `closed_recordings()`; its run is not in `closed_runs()`; and its split label agrees with the split-manifest payload whose SHA-256 equals the frozen value.
2. **Identity:** each artifact passes `rq1.ids.artifact.verify` and its ID equals the manifest entry.
3. **Post-CR-042:** proven from the S5 spec (stitched-S3 input), not from a timestamp or a folder name. Pre-CR-042 IDs from `out/v2/dev_defective_cr042` are listed as explicitly refused.
4. **Configuration:** S5 `config_ids` equal the frozen BL-6 detector-path IDs.
5. **Closure:** no artifact lists an input outside the entry's own chain, and no two tuning entries share an S0 with a non-tuning population unless the Owner rules that a shared mixed S0 is acceptable as an ancestor (**the open decision**).
6. **Media:** video SHA-256 matches the S1 record of its source, and frame count and PTS sequence match the S1 timeline before any overlay is drawn (D-72 R7).
7. **Independence:** the verifier is not the builder's author (Codex verifies Claude Code's builder; the Owner runs the custodian extract).

## 7. Fallback: synthetic-only demonstration source

If the tuning artifacts cannot be authorized in time:

| Option | What it is | Custody | Fits D-72 limits? | Ready by 1 Dec? |
|---|---|---|---|---|
| **F1 (recommended)** | A demo store built from the programmatically generated synthetic fixture video that the workflow tests already use (`tests/workflow/conftest.py:30`, `review_video.write`), committed fixture records (`fixtures/records`), and hand-authored, clearly fictional episode descriptions with recorded expected values. Visual realism would be low. | No SDG lineage at all | Yes: no pipeline run, no rendering, no detector run | Feasible [A] |
| F2 | M1c.1 R0 Blender renders (T-33, `m1c1-claude`) | Newly generated, outside the closed lineage (D-70: "does not block … newly generated data") | **No**: they have no BL-6 S5; producing one needs an S1–S5 run, forbidden by D-72 and by the workstream A pause | No |

F1 changes the R1–R3 source and the banner's applicability. The R8 banner speaks of "the alert source used here (v2 configuration …)". With F1 that attribution would be false, so the banner wording would need an **Owner wording decision**. I would not choose it.

## 8. Merge-conflict assessment [V]

- **Fast-forward:** `89aeba0` is an ancestor of `97de2cd`, so `v02-review-ui` can fast-forward to the Codex head (or to a later reviewed head) without rewriting.
- **`97de2cd` with `bcb8177`** (`git merge-tree --write-tree`, read-only; nothing written): exit 1, six conflicts, which agree with Codex's report:
  `DECISIONS_NEEDED.md`, `WORKPLAN.md`, `docs/AGENT_CONTRIBUTIONS.md` (add/add), `docs/CHANGE_REQUESTS.md`, `research/datasets/part3/sdg_truth_check.py`, `research/datasets/part3/t17_oracle.py`.
- **Additional finding:** `bcb8177` contains **no** `src/rq1/custody/` module. The closed-lineage rule exists on `m1c1-claude` and on the safeguards branch, and the Codex correction makes the two copies diverge by 56 insertions and 11 deletions. A later integration of `m1c1-claude` will need the two versions reconciled, keeping the stricter one.
- **Risk class:** the four record files need a both-sides union. The two research scripts are workstream A code; their resolution must keep `bcb8177`'s scientific behaviour byte-for-byte and add only the guard calls. Any resolution that changes a rule, count or expectation is a STOP (D-72 STEP 1).

## 9. Recommendation

| Item | Recommendation |
|---|---|
| Codex guard corrections (`dee2278`) | **CONDITIONAL GO** as defence in depth: no regression found; D1 and D2 must be closed in the demo source before any live store |
| v2 tuning source (D-72 R1) | **BLOCKED**: mixed S0 ancestry (§4.2) is an open Owner decision, and per-camera identities and hashes cannot be established from committed records without a custodian extract |
| STEP 1 integration | **BLOCKED** until an integration GO from the Owner after Codex reviews §5 and this assessment |
| Fallback | F1, subject to an Owner decision on the source and on the banner wording |

**Decisions for the Owner:**
1. Is a shared, mixed S0 registration artifact an acceptable ancestor for a tuning artifact used only in the demo, or does it make every SDG tuning camera ineligible until D-70 is executed?
2. If acceptable: authorize the custodian extract (§4.3) and name who runs it.
3. If not, or if time does not allow: authorize F1 and decide the banner wording for a fixture-based source.

**Timing [A].** The demonstration is tomorrow, 1 Dec. The path through §4.3 needs a custodian run, a Codex review, a builder, a second Codex review and the STEP 5 application work. I do not expect that to finish in time without skipping verification, which D-72 forbids. F1 has a realistic chance.
