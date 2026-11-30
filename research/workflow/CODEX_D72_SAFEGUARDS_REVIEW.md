# D-72 independent engineering review

**Determination — BLOCKED. Claude Code remains at STEP 0.**

Review date 2026-11-29. Codex independently reviewed Claude Code's `9a4ac5edf26aa976c86ef59c01d8c2ba4c0b1b70` on `v02-review-ui-safeguards`, against `v02-review-ui` at `89aeba0b25c96aada864a5cc8e62765b5dfd2c96` and `m0-implementation` at `bcb8177cee57646263de7af841c5b2cb85607d36`. The review used an isolated source worktree with no `data/`, `out/`, live store registry or detector-environment links. The freeze and camera inventory were read as committed identifier metadata. All access probes used disposable synthetic stand-ins. No archival action, partition access, demonstration store generation or manager action on a demonstration store took place. The suite used synthetic clip fixtures and fixture-only workflow actions.

## Original port and verified behavior

- The single commit changes 18 files. Inspection covered the shared deny rule, historical download, qualification, registration and oracle entry points, test network controls and staged commit helper. The application trace covered the review and workflow CLI, `SdgFrame`, `SdgDemoSource`, the store registry and stores, evidence hashing, and both HTTP clip routes. The policy comparison used AR-76, AR-77 and the D-70/D-71.4 records on `m1c1-claude`.
- Committed metadata gives 48 closed runs and 480 distinct recordings. The original rule recognizes those runs and recordings, 951 committed S1 and S3 identifiers, and the known mixed tar filename. The port tests pin named-file and resolved-symlink denial, the rooted T17 annotation alias, the mixed-tar alias, several historical readers, the downloader's closed-name preflight and the frozen validation-run separation. Source inspection confirms that the S0 script hits its hard-coded mixed-archive refusal before its scan and that the historical annotation paths check archive member types before extraction where ported. v2 and packaged Colab coverage was unavailable on this branch.
- The original delta leaves the review and workflow application files, contract schema and dependency locks byte-identical to `89aeba0`. The suite exercised temporary T23 stores, area and safety manager scopes, report transitions including D-51 behavior, append history and tamper detection for the hash chains, indicators, owner regulator views and exports, V-02 UI and cross-store/reference isolation. Synthetic application tests also ran on the proposed corrections. Existing held-input UI and workflow tests skipped, so stored-source parity remains unverified.
- The macOS launcher and original network tests are byte-identical to the corresponding files at Claude Code's `2e98e5e` on `m1c1-claude`. That correction is already in `9a4ac5e`. Under the macOS policy, a subprocess accepted a numeric loopback TCP connection and was refused a TCP connection to a documentation IP. Codex's additional subprocess test confirmed permission denial for the system resolver's Unix socket and external UDP port 53 using a documentation IP, without sending a DNS query. The Python guard tests verified denial of nonnumeric names and nonloopback destinations. The review server tests exercised working loopback HTTP sessions.

## Material findings and Codex corrections

| Finding in the reviewed commit | Consequence and disposition |
| --- | --- |
| The review UI and T23 application never called the ported custody guard. The review frame parsed per-recording metadata before checking the recording. The demo source could read S0 session tables across the whole index and opened camera artifacts without validating the requested recording. | Closed content could reach artifact loading, stored clips, streaming or evidence hashing. Codex added custody and root checks at the artifact reads, rejection of unknown and non-validation camera/run requests, and rejection of S0 session artifacts shared with other populations before Parquet access. The mixed index issue below remains. |
| The shared guard only compared names and resolved paths. A hard link under an unrelated basename retained neither name, and a case alias could evade exact matching on a case-insensitive filesystem. | Codex added metadata-only hard-link refusal for multiply linked regular files and case-folded identifier matching. The rule deliberately denies ambiguous benign hard links too. It cannot identify independent copies, renamed objects whose final link count is one, or unknown derivative IDs. |
| Both clip routes relied on a session-bound token and passed the resulting path to the same unguarded streamer. The existing evidence hasher opened a stored path directly. Batch file lookup could follow an external directory alias. | Codex added checks at the common streamer and decoder, at episode intake and persisted target reads, and at store file lookups. Unknown clip tokens still return 404. Guarded clip inputs are refused before video reads. Batch and store file paths are confined to their registered location. |
| The loaders still default to the legacy `out/s0_sdg/index.json` whose registration is in D-70's mixed-source reconciliation. The check in `SdgDemoSource` can stop a mixed session-table read only after the index has been loaded. There is no reviewed authorized source manifest for these entry points. | D-70 requires isolation from the mixed registration. Demonstration inputs need a separately approved validation-only or synthetic source with trusted identities and approved artifact/clip paths. A pathname and a benign recording ID alone cannot authorize media. Root containment also refuses external `out/` aliases beneath a designated loader root. Real mounts and existing store layouts need independent testing with authorized fixtures. |
| Historical coverage remains partial. The isolated downloader checks the plan's claimed member basename but does not bind the requested ranges, shard, destination, existing file or temporary output to approved provenance. Some historical T17 inputs and cache leaf reads rely on unchecked paths. Cross-store registry scans also have direct local metadata reads. | Keep these entry points outside the demonstration boundary. A general propagation or custody sign-off requires manifest-bound inputs or retirement and tests of the remaining entry points. A later check on parsed identifiers does not deny opening a protected file. |
| Path checks and opens are separate operations. The macOS launcher's loopback allowance is broad, and the Linux launcher creates a fresh network namespace without raising its loopback interface. | Static aliases were tested. Concurrent path replacement and access via arbitrary loopback relays or inherited handles were outside the verified boundary. Run from a trusted isolated workspace without accessible sealed inputs or proxy services. Linux loopback and resolver isolation require a corrected launcher and platform-specific verification before Linux use. |

**Attribution.** Codex authored the proposed edits to `closed_lineage.py`, `review/{frame,server,store}.py`, `workflow/{clips,demo,store}.py`, the new `tests/custody/test_review_inputs.py`, the additional macOS DNS transport test, this review and the contribution entry. These changes are self-tested proposals for Claude Code's independent review. Claude Code's port and launcher correction retain their original commits and attribution. The correction does not change scientific definitions, populations or reservations, report semantics, state rules or hash computation.

## Executed tests

Commands were run from the isolated worktree on macOS with the parent checkout's existing Python 3.15.2 core environment. The worktree had no detector environment. The first launch attempt from the default tool sandbox returned 71 with zero tests collected because nested `sandbox-exec` was denied. Executions in the table used the repo's OS launcher outside that enclosing sandbox.

```sh
# Original commit, full source-only suite
tools/offline_tests.sh ../.venv/bin/python -m pytest -q -p no:cacheprovider -ra

# First eight Codex regression cases, before and after the initial corrections
tools/offline_tests.sh "$(dirname "$PWD")/.venv/bin/python" -m pytest -q -p no:cacheprovider tests/custody/test_review_inputs.py

# Corrected tree, focused run
tools/offline_tests.sh "$(dirname "$PWD")/.venv/bin/python" -m pytest -q -p no:cacheprovider tests/custody/test_network_guard.py tests/custody/test_review_inputs.py

# Corrected tree, run twice
tools/offline_tests.sh "$(dirname "$PWD")/.venv/bin/python" -m pytest -q -p no:cacheprovider -ra
```

| Tree and execution | Exit | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: | ---: |
| Original full suite | 0 | 2,786 | 0 | 24 |
| Original app with first eight Codex regressions | 1 | 0 | 8 | 0 |
| Initial corrections, first eight Codex regressions | 0 | 8 | 0 | 0 |
| Corrected focused run | 0 | 19 | 0 | 0 |
| Corrected full run 1 | 0 | 2,797 | 0 | 24 |
| Corrected full run 2 | 0 | 2,797 | 0 | 24 |

The eight original failures cover recording, run and artifact IDs at episode registration, denial before decoder open, both video routes, denial before parsing a closed review base and denial before reading a batch file aliased outside the store. The corrected focused run also covers an upper-case alias, mixed S0, unknown camera input and macOS DNS transports. Both video routes were checked by GET and HEAD, using session-bound synthetic tokens and temporary media markers.

The corrected suite returned the same pass, fail and skip counts and the same individual skip list on both runs. Elapsed time was 122.62 s and 121.53 s.

Full-suite skip reasons

| Count | Reason |
| ---: | --- |
| 2 | Held SDG run or shard deliberately unavailable |
| 2 | Packaged Colab module and v2 freeze record absent from this branch |
| 3 | Local SDG registration records deliberately unavailable |
| 2 | `.venv-det` deliberately unavailable in the isolated worktree |
| 11 | Ultralytics tests require the detector environment |
| 2 | Stored T-21 validation output deliberately unavailable |
| 1 | Live store registry deliberately unavailable |
| 1 | Stored SDG workflow source deliberately unavailable |

No empirical, actual-store or detector verification is claimed from skipped tests. macOS was the only executed platform. The suite runs its own determinism assertions. This review did not compare all generated fixture artifacts between runs byte-for-byte.

## Integration prerequisites and handoff

1. **`v02-review-ui` at `89aeba0`.** The port has this exact parent. Fast-forward ancestry is clean and the port changes no requirement or workflow schema file. The source and custody defects block integration as a demonstration prerequisite. Provide a reviewed, isolated source and explicit allowlist of authorized recordings, provenance and artifacts, including the legacy S0 replacement. Verify denial before opening across the remaining reachable entry points and a normal launch with authorized synthetic store and artifact layouts.
2. **`m0-implementation` at `bcb8177`.** Neither branch contains the other. The merge base is `2c12439e46681dcb2e848a35930da22674baab31`. A read-only merge simulation on disposable Git objects found conflicts in `DECISIONS_NEEDED.md`, `WORKPLAN.md`, `docs/CHANGE_REQUESTS.md`, `sdg_truth_check.py` and `t17_oracle.py`. Automatic merging of the schema also needs review because the scientific target lacks the V-02 T23 workflow table block, while `bcb8177` has v2 and packaged Colab entry points absent here. Preserve the scientific/operational boundary, the newer scientific runner retirement and provenance checks, and the T23 contract where it applies. Reconcile the Colab packaged deny inventory with all 480 recordings before any authorized propagation to that surface. The source comparison identified no lockfile conflict. No integration merge was performed.
3. **Independent review and custody.** Claude Code must independently review the Codex changes and verify the authorized source and store boundary before any step depends on them. Review concurrent replacement and native reader behavior under the actual execution boundary. Re-run the applicable offline tests on the exact proposed integration head. Leave D-70 archival transfer on hold and keep closed inputs unreachable from the demonstration environment. Linux remains outside the verified execution scope.

**STEP 1 may not proceed.** The review authorizes no demonstration implementation. The review branch carries the evidence and proposed corrections for Claude Code.

## Follow-up on 2026-11-30

After fetching `origin`, the published safeguards and M1c.1 branches still pointed to `9a4ac5e` and `a505a48`. The two corresponding local Claude Code worktrees had no tracked changes or untracked files in the inspected source, tests, docs, workflow and tools paths. No independent review of `dee2278` or approved isolated input handoff was visible in Git.

Codex exercised `SdgFrame.describe` and `SdgDemoSource.camera` against the same disposable synthetic JSON and Parquet artifacts. The loaders agreed on the episode, video path and clip end. Replacing the synthetic S1 frame table with a symlink to a synthetic protected-name file caused both loaders to return `ERR-LEAKAGE`. The temporary probe was run twice from the Codex checkout. Both runs exited 0 with both checks passing. The probe performed no decoding, store actions or dataset access.

```sh
PYTHONPATH="$PWD/src" tools/offline_tests.sh "$(dirname "$PWD")/.venv/bin/python" /tmp/d72-followup-loader-probe.py
```

A read-only merge simulation of the corrected head `dee2278` into `bcb8177` exited 1. It reproduced the five conflicts listed above and identified an additional add/add conflict in `docs/AGENT_CONTRIBUTIONS.md`. Preserve attribution entries from both branches if that integration is later authorized.

The synthetic probe is Codex self-verification. It leaves the independent review and isolated-input prerequisites open. STEP 1 remains blocked.
