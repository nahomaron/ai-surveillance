# W-05 demonstration guide: the manager pages (D-77, branch `v03`)

This guide is W-03 with the D-77 page names and steps. The system and the data are the same:
- a locally run reporting prototype;
- candidate alerts from the implemented pipeline run on two synthetic Blender scenes (E1_1001 and E2_2006);
- role-play managers;
- a hash-chained report log.

It is **not evidence** of AI accuracy or of real-world warehouse performance. D-77 changed presentation only. The stored values, the log, the exports and the research modules are the same as at `dad3eae`.

## 1. Where to run it

- **Code.** Use the worktree `ai-surveillance--v03`, branch `v03`.
- **The D-72 stores.** The stores `demo_r0_*_{rehearsal,live}_20261201` belong to the 1 December demo in `v02-demo`. Do not open them with this code.
- **Symlinks.** In `ai-surveillance--v03`, the folders `out/review` and `out/demo_render` are **symlinks into the `v02-demo` worktree**. Writing under `out/review/…`, including the registry that `rq1.workflow demo` writes to, therefore writes into `v02-demo`.
- **Where V-04 stores live.** Keep V-04 stores in `out/v04_ux/`, a real folder of this worktree. Run every command through `research/workflow/v04_local_registry.py`. It uses `out/v04_ux/registry_local.json` and stops if that folder is reached through a symlink.
- **Video.** The demo videos are read, never written, from `out/demo_render/detector_gd_final/media/`.

```sh
cd "…/ai-surveillance--v03"
export STORE=out/v04_ux/store_v03ux_rehearsal_<date>       # a NEW folder
W="research/workflow/v04_local_registry.py"
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python $W rq1.workflow demo --source render \
    --root out/demo_render/detector_gd_final --store $STORE --seed 2026112901
PYTHONPATH=src .venv/bin/python $W rq1.review init --store $STORE --owner owner_demo     # asks for passphrases
PYTHONPATH=src .venv/bin/python $W rq1.review demo-users --store $STORE                  # am_demo, sm_demo
PYTHONPATH=src tools/offline_tests.sh .venv/bin/python $W rq1.review serve --store $STORE --port 8765 \
    --display-tz America/New_York
```

**`--display-tz`** sets the time zone in which the pages show times and read typed times. The default is `America/New_York`. It is a display setting only: times are stored in UTC as before.
- A typed time that happens twice when the clocks go back is refused, with a plain message.
- So is a time that doesn't exist when the clocks go forward.
- An unknown zone name stops the server at start-up.

Open `http://127.0.0.1:8765` in Chrome. Stop the server with Ctrl-C.

**PyCharm.** As in W-03 §2, with these changes:
- **Script path:** `research/workflow/v04_local_registry.py`
- **Parameters:** `rq1.review serve --store out/v04_ux/<store> --port 8765 --display-tz America/New_York`
- **Working directory:** the `ai-surveillance--v03` folder
- **Environment variables:** `PYTHONPATH=src`

**What the store holds.** It is the same as the W-03 detector store: 2 alerts, both "Unclear – needs your review".
- **Area 1 (E1_1001):** 3 clips, from both camera views.
- **Area 2 (E2_2006):** 1 clip, from the ceiling camera.

## 2. What changed on screen

| Before (`dad3eae`) | Now |
|---|---|
| RQ1 review / workflow banners on every page | The app is called **Site Safety Review**. Every caveat is kept word for word under the **Prototype · demo data** badge, in *About this prototype* |
| Area manager inbox | **Alerts to review (n)**, the landing page for an area manager |
| Safety manager queue | **Rejected alerts to check (n)**, the landing page for a safety manager. **All reports** shows every report by status |
| File a report | **Report something**. The time is entered in site time, and the incident fields appear only for Type = Incident |
| "candidate near miss" / "candidate, undetermined" | Chips: **AI · Possible near miss** / **AI · Unclear – needs your review** |
| Approve / Reject / Edit fields | **Confirm** (step 1 *Add details*, optional; step 2 *Confirm decision*) / **Reject** / *More actions* |
| Uphold / Overturn | **Uphold the rejection** / **Overturn**, then *Add details* |
| Member clearances table | **Closest distance**, for example "under 0.5 m (estimate)" or "about 1 m (estimate)". The table, IDs, UTC times, the hash-chain lines and the raw history are under *Technical details* |
| Indicators, setup and the regulator view in the menu | For the Owner only, on the **Admin** page. The routes and access rules are unchanged |

## 3. Walkthrough (about 12 minutes)

1. **Purpose (1 min).** The system turns video into *possible* safety events. A manager confirms or rejects each one. Nothing automated is called a near miss until a person records it.
2. **Sign in as `am_demo` (1 min).** You land on **Alerts to review (2)**. Click the **Prototype · demo data** badge to show *About this prototype*: every research caveat, word for word.
3. **The evidence (2 min).** Open the Area 1 alert. The title line reads "Area 1 … · Sun 8 Nov, 2:19 PM" with the AI chip.
   - **Video:** one player. The clip tabs under it ("Clip 1 · Camera B" …) switch clips without reloading the page.
   - **Boxes:** coloured boxes labelled "Person (AI)" and "Forklift (AI)". *Show AI boxes* toggles them.
   - **Right-hand column:** Site, Area, When, *What the AI saw* (with "Suggested by the AI. You decide."), **Closest distance** and Status.
4. **Confirm Area 1 (2 min).** Press **Confirm**.
   - **Step 1 of 2 · Add details (optional).** Fill in *What was done straight away?* and tick *Blind corner*, then **Save**. *Skip for now* goes straight to step 2 without saving.
   - **Step 2 of 2 · Confirm decision.** Choose *Confirm as near miss*. For several clips, answer *Do all clips show the same event?* Then choose *How sure are you?*, write *What did you see in the video?*, and press **Confirm**.
   - The page moves to the **next alert** (Area 2).
5. **Reject Area 2 (1 min).** Under **Reject**, choose *Can't tell from the video*, write what you saw, and press **Reject**. You land on "No alerts waiting. You're all caught up."
6. **Sign out; sign in as `sm_demo` (2 min).** You land on **Rejected alerts to check (1)**. Open the alert; it shows "Rejected by am_demo: Can't tell from the video". Then either:
   - **Uphold the rejection** with a note, which moves to the next item or back to the list; or
   - **Overturn** with *Confirm as near miss* and a note. That opens **Add details** (Save or *Skip for now*), and then the list: "No rejected alerts to check. You're all caught up."
7. **History (1 min).** On the report page, show **Activity**, for example "am_demo (Area manager) confirmed this report · Type: Near miss", and "History is tamper-evident ✓". Open *Technical details* for the hash-chain lines, the IDs and the raw report log.
8. **Where this leads (1 min).** Sign in as the Owner and open **Admin**, then *Indicators and flags* or *Simulated regulator view*, only if asked. This is future research (RQ2/RQ3), not a result.
9. **Close on the limits (1 min).** Open *About this prototype*, then use the evidence brief (W-04).

**Limits to state.** These are as in W-03, plus:
- the distance is rounded for display; the estimate itself is unchanged;
- the site time comes from a server setting.

## 4. Known gaps (D-77)

- **No camera-angle hint.** The camera viewpoint is not recorded in the workflow store (render cameras are `viewpoint_class` "other"), so the pages cannot say which view is eye-level. The Owner ruled on 1 Dec 2026 not to build the hint.
- **The AI-written description shows raw wording.** On an AI alert, *What happened* in Add details is the system's stored description, for example "…a candidate, undetermined… 19:19:15 UTC… (full_camera, not_estimated)". It is stored text, and the box posts it back unchanged, so rewording it would change a stored value. Out of D-77's scope.
- **Oversight pages** keep the V-03 layout under the new shell (deferred).
- **Small screens.** On a 1366×768 screen the video, its controls and the Confirm and Reject buttons are visible without scrolling. With a browser viewport of about 500 px high, Reject sits below the fold. Step 2 of Confirm is a long form and scrolls.

## 5. Evidence of the 2 Dec rehearsal

- **Store:** `out/v04_ux/store_v03ux_rehearsal_20261202`. It is git-ignored and listed only in `out/v04_ux/registry_local.json`.
- **Walkthrough:** the steps of §3, scripted over HTTP. The log after the walkthrough reads:
  - create_ai ×2;
  - edit_fields (pending_am);
  - am_approve → recorded (nm);
  - am_reject → pending_sm;
  - sm_overturn → recorded (nm);
  - edit_fields.
  Both hash chains are intact.
- **Screenshots:** `out/v04_ux/screens/` at 1366×768 and 1440×900 (Chrome headless), plus `02-am-alert-area1@1366x650.png`. The saved pages are in `out/v04_ux/html/`. Their clip links point at the local video files, because the server's clip links work only in a signed-in session.
