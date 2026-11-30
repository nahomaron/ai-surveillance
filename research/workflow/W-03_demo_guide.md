# W-03 demonstration guide (D-72, 1 December 2026)

**What this is.** A locally run reporting prototype. The candidate alerts come from the implemented computer-vision pipeline run on two synthetic Blender scenes (M1c.1 R0 renders E1_1001 and E2_2006, 10 s each, ceiling and eye-level views). A manager reviews each candidate on its video, with the boxes the pipeline tracked, and approves or rejects it. Every decision goes into a hash-chained report log.

**Not evidence** of AI accuracy or of real-world warehouse performance. No SDG dataset store, reserved partition or sealed material is used.

## 1. The stores

All stores are in the worktree `ai-surveillance--v02-demo` under `out/review/`. They are git-ignored and listed in `out/review/registry.json`. The rehearsal and live stores of one mode are built from the same pipeline output with the same seed.

| Store | Execution mode (banner) | Use |
|---|---|---|
| `demo_r0_detector_rehearsal_20261201` | Detector-based synthetic prototype demonstration | Rehearse and record the backup video here |
| `demo_r0_detector_live_20261201` | Detector-based synthetic prototype demonstration | The live demonstration |
| `demo_r0_oracle_rehearsal_20261201` | Oracle-perception synthetic prototype demonstration | Alternative: rehearsal |
| `demo_r0_oracle_live_20261201` | Oracle-perception synthetic prototype demonstration | Alternative: live |

- **Detector mode.** Boxes come from Grounding DINO tiny, an exploratory open-vocabulary detector, not the registered v2 detector. The registered YOLO-World detector was also run through the same pipeline. On these renders it produced only episodes that create no report (`H`, `PC`; T23.2), so there is nothing to review in that mode.
- **Oracle mode.** Boxes come from the renderer's class masks. Say so whenever you show it.

**What each store holds.** Each store has 1 simulated establishment with 2 areas (one per scene) and **2 pending candidate reports**. Both stores of one mode were built from one pipeline output with seed 2026112901.

| Mode | Area 1: E1_1001 (forklift approaches a person) | Area 2: E2_2006 (worker under an elevated load) |
|---|---|---|
| Detector | 1 report, "candidate, undetermined", 3 members (both views) | 1 report, "candidate, undetermined", 1 member (ceiling) |
| Oracle | 1 report, "candidate near miss", 2 members (both views) | 1 report, "candidate, undetermined", 1 member (ceiling) |

With two reports, the walkthrough approves one and rejects the other; the safety manager then upholds or overturns that rejection. There is no third report for a second rejection.

Nothing is ever deleted from a store. Rehearse only in a rehearsal store.

## 2. PyCharm set-up (once)

1. **Open the folder.** *File → Open…* → `Desktop/Sari Project/ai-surveillance--v02-demo`.
2. **Interpreter.** *Settings → Project → Python Interpreter → Add → Existing* → `ai-surveillance--v02-demo/.venv/bin/python`. This is a link to the main project `.venv`.
3. **Passphrases.** Set them once per store, in PyCharm's *Terminal* tab, with the working directory being the project folder. Each command asks for the passphrases; nothing is saved in Git.

   ```sh
   export STORE=out/review/demo_r0_detector_live_20261201
   PYTHONPATH=src .venv/bin/python -m rq1.review init --store $STORE --owner owner_demo
   PYTHONPATH=src .venv/bin/python -m rq1.review demo-users --store $STORE
   ```

   `demo-users` creates `am_demo` (area manager of every demo area) and `sm_demo` (safety manager of the demo establishment). These are role-play accounts; one person may play several roles in this demo. Repeat the commands for every store you will open (`init` refuses a second Owner, which is expected).
4. **Server run configuration.** *Run → Edit Configurations → + → Python*:
   - **Module name:** `rq1.review`
   - **Parameters:** `serve --store out/review/demo_r0_detector_live_20261201 --port 8765`
   - **Working directory:** the `ai-surveillance--v02-demo` folder
   - **Environment variables:** `PYTHONPATH=src`

   Duplicate the configuration once per store and change only `--store`. That is how you switch between rehearsal and live.

   The server binds to 127.0.0.1 only. To also block all outbound network access, run it from the Terminal under the offline launcher instead:

   ```sh
   PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.review serve --store $STORE --port 8765
   ```

5. **Open** `http://127.0.0.1:8765` in Chrome. **Stop** the server with the red square in PyCharm, or with Ctrl-C in the Terminal.

### Troubleshooting

| Symptom | Fix |
|---|---|
| `Address already in use` | Another server is running. Stop it, or use `--port 8766`. |
| Wrong data or wrong banner | Check `--store` in the run configuration. The banner names the execution mode on every page. |
| "Profile or passphrase not recognised" | Passphrases are per store. Run step 3 for that store. |
| Video does not play | Use Chrome. Reload the page, because clip links are per session. Check that `out/demo_render/<mode>/media/` exists. |
| "overlay timing approximate" is shown | The browser lacks `requestVideoFrameCallback`, so boxes follow `currentTime` and may lag by up to a frame. Use current Chrome. |
| A page says "Not sent (Wording rule)" | The wording linter refused a page. Note the page and report it. |

## 3. Walkthrough (about 12 minutes)

1. **Purpose (1 min).** The system turns video into *candidate* alerts. A manager confirms or rejects each one. Nothing automated is called a near miss until a person records it.
2. **Sign in as `am_demo` (1 min).** Open the *Area manager inbox* and point at the banner. Each row is one candidate report; a report may group both camera views of one scene.
3. **The evidence (2 min).** Open a report and play the clip.
   - **Coloured boxes:** the person and the forklift the pipeline tracked, labelled "(AI)", or "(oracle box)" in oracle mode. *Show AI boxes* toggles them.
   - **Member clearances:** the estimated closest distance from camera geometry. It is a rough estimate, not a verified measurement; eye-level estimates are the least reliable.
   - **Candidate label:** "candidate near miss", or "candidate, undetermined" when the rules could not decide.
4. **Approve one (2 min).** Under *Approve*:
   - choose the label (nm or ct);
   - for a two-member report, answer "How many interactions do the members show";
   - add a confidence and a short rationale.

   The report becomes *recorded*. Optionally edit a field first with *Edit fields*.
5. **Reject one (1 min).** Under *Reject* choose "cannot_tell_from_video" or "not_hazardous" and add a rationale. It goes to the safety manager.
6. **Sign out; sign in as `sm_demo` (2 min).** Open the *Safety manager queue*, open the rejected report, then uphold the rejection or overturn it with a note.
7. **History and integrity (1 min).** On any report page, show "Report log hash chain: intact" and the entry history.
8. **Where this leads (1 min).** Reviewed observations could later support safety indicators, reporting and benchmarking. Show *Indicators* or the *Simulated regulator view* briefly if asked. This is future research (RQ2/RQ3), not a result.
9. **Close on the limits (1 min).** Read the banner, then use the evidence brief.

**Limits to state:**
- role-play users and synthetic video;
- only two 10-second scenes;
- in detector mode, the detector is exploratory and not the registered one;
- distances are rough camera estimates, and eye-level ones are the least reliable;
- "time pending" runs on real time (CR-030.4).

## 4. Backup recording

In the **rehearsal** store, run the walkthrough once and record it with macOS *Screenshot → Record Entire Screen* (Shift-Cmd-5). Keep the file outside the repository. If the live run fails, play the recording.

## 5. How the stores were built (for questions)

```sh
# pipeline on the renders (no SDG store reachable; an audit hook refuses those paths before open)
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/demo_render_build.py --perception detector_gd \
    --renders ../ai-surveillance/out/m1c/render/clips --p0 out/demo_render/gd_raw --out out/demo_render/detector_gd
# store: every clip, seed 2026112901
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python -m rq1.workflow demo --source render \
    --root out/demo_render/detector_gd --store out/review/demo_r0_detector_live_20261201 --seed 2026112901
```

Stages:
- **video:** rendered frames encoded to H.264;
- **S0:** registration;
- **S1:** decode;
- **S2:** detections (stored P0 Grounding DINO output; the E2 frames that P0 skipped were completed by `demo_gd_fill.py` after a reproduction check);
- **S3:** ByteTrack with T25 stitching;
- **S4:** T24 geometry;
- **S5:** BL-6 rules at the frozen v2 values;
- **T23 intake.**

`research/workflow/demo_smoke.py` checks a built store over HTTP.
