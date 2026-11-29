# D-70 closed-lineage reconciliation: draft for Research Owner approval

**Author:** Claude Code, 2026-11-28. **Status:** DRAFT. The transfer hold stays in place. This draft authorizes nothing, and no file content was opened: every finding comes from file names, `lstat`, inode numbers and the tracked history. The Codex review ([CODEX_INDEPENDENT_REVIEW.md](../CODEX_INDEPENDENT_REVIEW.md), [CODEX_CUSTODY.md](CODEX_CUSTODY.md)) identified the mixed S0 registration and the external staging question. Codex should review this draft before the Owner decides.

## Method

- [`reconcile_scan.py`](reconcile_scan.py) walks every file under the physical `data/` and `out/` without following links. It classifies each file name as one of:
  - a closed-run member or render name (`closed_lineage.run_of_name`);
  - a registered closed recording or S1/S3 artifact ID appearing as a path component;
  - the known mixed archive;
  - another SDG run;
  - no run name.

  It records logical bytes, unique physical bytes (by inode), hard links and symlinks per location. Output: [`reconcile_scan.json`](reconcile_scan.json).
- [`transfer_manifest_v2_draft.py`](transfer_manifest_v2_draft.py) builds a draft manifest. It contains the first manifest's 2,415 rows, regenerated with the identical digest `d773e268…`, plus the rows below. The draft passes the schema, overlap, digest and total checks in Codex's `custodian_transfer.manifest_rows`. Output: [`transfer_manifest_v2_draft.json`](transfer_manifest_v2_draft.json).

## Findings

| Location | What the names show | First manifest | Proposed treatment |
|---|---|---|---|
| `out/colab_upload/rq1_colab/data/**` | 471 closed-run member files (7.70 GB, hard-linked), together with 112 files of other SDG runs and 48 unnamed files | **missing** | Transfer the 471 closed-named files individually. The other 160 stay. |
| `out/v2/references_verify/test` | 471 entries named by closed recording ID. This is the verification copy of `out/v2/references/test`. | **missing** | Transfer whole, as a historical test location. |
| `out/s0_sdg` | Mixed S0 registration and index (T-18: 720 recordings and 708 calibrations, including the closed runs). The names do not show this. | **missing** (Codex) | Transfer whole. Codex's transfer tool already refuses to run without it. |
| All first-manifest rows | 1,456 member files, 951 S1/S3 artifacts, 7 historical test locations, the 00538 tar | present | Unchanged |

**Draft totals:** 2,888 entries, 67,946 file entries, 29.86 GB logical (digest `9a98d8aa…`). The 473 added rows hold 969 files and 7.70 GB.

**Physical size.** Closed-named files occupy 13.94 GB of unique physical storage. The hard-linked member copies in `data/raw/sdg/members`, `data/derived/sdg_rgb_sample`, `out/colab_upload/rq1_colab` and `out/colab_upload_test` share inodes, so logical bytes overcount the disk. Codex's transfer stores hard links as separate copies, which means the archive needs the logical size. Its preflight needs about 2 × 29.86 GB + 2 GiB, roughly 62 GB. The workspace disk has **61 GB free**, so the transfer needs an external or other protected volume. That also meets Codex's access-boundary recommendation.

## Pending custodian review (content may hold closed material; names cannot settle it)

| Location | Why it is listed | Question for the custodian |
|---|---|---|
| `out/v2/references/artifacts`, `register.jsonl` and the same two in `out/v2/references_verify` | Content-addressed reference artifacts and a register spanning the tuning, reporting and test partitions (12,546 files) | Transfer the closed-partition artifacts listed by the register, or the whole folders? |
| `out/v2/run/reporting`, `reporting_rerun` | The scan counts 942 closed-ID files under `out/v2/run`, which matches the run's test outputs already in the manifest. | Confirm that no reporting folder holds test outputs. |
| `out/m1a/run1` (31,456 files) and the `out/m1a/*sdg*` logs | T-21 SDG run, with no run names on files | Did T-21 process the closed runs? If so, transfer whole. |
| `out/m1b/pilot`, `out/review`, `out/viewer` | Pilot, review UI and truth viewer stores | Confirm their recording coverage contains no closed recordings. |
| `out/v2/*.log` other than `test_run.log` and `test_repeat.log` | Run logs may name test recordings | Transfer any log that names test recordings. |
| Colab and Google Drive staging, any external drive or backup (Time Machine) | D-63 combined reporting/test material and Owner-controlled Drive staging | Only the Owner can inventory and attest these. |

## Authorized validation material (proposal)

The non-closed reserved partitions are the 110 v2 reporting recordings, SmartSpaces tiers 1 and 2 (118) and generated family C. They are **not** part of the closed lineage, so the proposal is to **keep them in the workspace under their existing reservations (allocation-v1)**, outside the transfer. Under this proposal they remain readable on disk, so the reservation relies on the application guards and on the agent rules. If the Owner wants those partitions physically protected too, a separate encrypted archive with its own manifest would keep them separate from the permanently sealed lineage.

## Destination and restorability

- **Protection.** Use an AES-256 encrypted sparse bundle with an Owner-held passphrase that is not saved in Keychain, on an external drive kept disconnected or under an account the development user cannot read (Codex's requirement). The internal disk is both too small and inside the development account.
- **Restorability.** Codex's tool restores a complete second tree inside the encrypted volume, compares it, and verifies again after a read-only remount (tested on synthetic fixtures with a native encrypted sparse bundle). Hard-link topology, ACLs, extended attributes and directory times are **not** preserved. The Owner should decide whether any of them belongs to the archival record. For the member videos, byte content and names are what the published aggregates depend on.

## Decisions requested from the Owner

1. Approve or amend the draft manifest (2,888 rows).
2. Resolve the "pending custodian review" rows, or ask Claude Code and Codex to propose a content-level rule that only the custodian applies.
3. Confirm the treatment of validation material (keep in place under reservation, or archive separately).
4. Name the destination volume and confirm its capacity (about 62 GB free is needed) and its access boundary.
5. Attest the external copies (Drive, Colab, backups).

After approval the Owner runs Codex's corrected transfer in their own Terminal. Claude Code then runs the isolation check against the Owner's receipt.

## Effect on regression tests after transfer

Twelve tests currently pass only because stored artifacts are present. Some of them read the mixed S0 registration and local dataset records (`tests/m1a/test_v2_references.py`, `tests/m1b/test_pilot_population.py`, `tests/m1b/test_d61_events.py::…stored T-21 run`). After the transfer these will skip, as they already do in Codex's source-only checkout. Replacing that verification needs a development-only S0 rebuilt from non-closed members by an approved workflow (AR-77 retires the historical full rebuild).
