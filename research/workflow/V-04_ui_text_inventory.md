# V-04 UI text inventory (D-77 STEP 1, 1 Dec 2026)

**Status: APPROVED by the Owner on 1 Dec 2026, with the answers and changes below.** Branch `v03`; inventory drafted at `dad3eae`.

**Owner rulings (1 Dec 2026):**
- **Q1: option A.** Confirm opens two steps. *Step 1 of 2, Add details (optional):* Save posts `edit_fields` while the alert is still `pending_am`; Skip for now moves on without saving. *Step 2 of 2, Confirm decision:* the same inputs as today, posting `am_approve`, then the next alert. The step labels say plainly that step 1 is optional. For the safety manager, Overturn → Add details is approved.
- **Q2: approved.** A whitelisted phrase passes only when it is the whole text of its on-screen element. The chip is two elements, `AI ·` and `Possible near miss`. "Type:" and its value are separate elements wherever "Near miss" is shown: Activity, the type of reports by a person, and form options. R8 test 5 also proves that "Possible near miss detected" fails, and that the chip and the "Type: Near miss" lines pass as rendered.
- **Q3: approved as recommended:** "am_demo (Area manager) confirmed this report · Type: Near miss". No fourth whitelisted phrase.
- **5.1.15 changed:** round to the nearest 0.5 m, but an exact half rounds **down**, toward the smaller distance: 0.75 → "about 0.5 m", 1.25 → "about 1 m". Reason: the screen should never make a person look farther from the forklift than the estimate says. "under 0.5 m (estimate)" stays for values below 0.5.
- **Camera-angle hint: not built.** The store records no eye-level cameras, so it could never show. This is a known gap for the STEP 8 entry.
- **Q4 to Q6:** approved as proposed. **All other ⚑ items:** approved as written.
- **Register gap:** D-75 and D-76 are missing from the register. This is reported as a finding in the STEP 8 entry, not fixed in this task (D-76's records belong on its own branch).

Workstream B, presentation only. Every stored value, log entry, state name, action name, posted field name, posted value and export stays as it is (R0). This file lists every visible string on the pages managers see, by page and role. For each string it gives:

- **Src**: the source, as `file:line` at `dad3eae`. `S` = `src/rq1/workflow/server.py`, `R` = `src/rq1/workflow/rules.py`, `RS` = `src/rq1/review/server.py`, `UI` = `src/rq1/review/ui.py`, `RD` = `src/rq1/workflow/render_demo.py`, `ST` = `src/rq1/workflow/store.py`.
- **Cat**: what happens to it. `plain` = kept as is; `panel` = moved into the "About this prototype" panel, word for word; `tech` = moved into "Technical details"; `remove` = no longer shown; `reword` = new visible text.
- **Owner?**: ⚑ marks a string that needs Owner approval under R3, because it touches a near miss, a contact, a distance, a count or recordability.

Section 0 lists the questions the Owner must answer first. Three of them block the work.

---

## 0. Questions for the Owner (findings from STEP 0 and STEP 1)

### Q1 (blocking): Confirm → Add details cannot run in the order D-77 gives

R6 says that **Confirm** posts `am_approve` and then opens **Add details**, which uses `edit_fields`. But once `am_approve` has run, the report is `recorded`. In `recorded`, the contract lets **only the safety manager** use `edit_fields`: `ST:516-522`, T23.4 with T23.1 (b). An area manager who opens Add details after confirming would be refused ("in pending_sm and recorded, fields are edited by the safety manager"). R0 forbids changing that permission.

| Option | Flow | Store effect |
|---|---|---|
| **A (recommended)** | **Confirm** opens a two-step flow. **Step 1, Add details (optional):** *Save* posts `edit_fields` while the alert is still `pending_am` (allowed), or *Skip for now*. **Step 2, Confirm decision:** the same inputs as today, posting `am_approve`, then **next alert**. | Only existing actions, in the order the contract allows. A details edit made before the decision is not "revised after first decision" (`R:355-361`), as today. |
| B | **Add details** is a separate button in the decision panel, usable at any time before deciding. **Confirm** posts `am_approve` and goes straight to the next alert. | The same as A. Fewer steps, but nothing prompts the manager to add details. |
| C | Keep the D-77 order and show the area manager a read-only "Add details" page after confirming. | No store effect, but the page is useless to the area manager. Not recommended. |

The safety manager's **Overturn** leaves the report `recorded`, and the safety manager may then use `edit_fields`. So **Overturn → Add details** works as D-77 writes it. I propose it for the safety-manager page as well. Say no if you don't want it.

### Q2 (blocking, scientific wording, R4): how the whitelist matches

R4 says the three phrases are removed "exactly as `FIXED_TEXTS`", which is a **substring** removal (`R:748-749`). R8 test 5 then asks that "Possible near miss detected" **still fail**, because "W3 already covers 'detected'". It does not. W3 matches only "contact detected / occurred / happened" and "observed / confirmed / actual contact" (`src/rq1/export/report.py:30`, `src/rq1/schema/vr_rules.py:21`). With substring removal, "Possible near miss detected" becomes " detected", which **passes** every rule. I checked this against the current code.

| Option | Rule | Effect |
|---|---|---|
| **A (recommended)** | **Whole-element match.** A phrase is accepted only when it is the **entire** text of its HTML element (one line of `visible_text`), after trimming. The UI prints each phrase in its own element (`<span class="chip-text">Possible near miss</span>`, `<dd>Near miss</dd>`, `<button>Confirm as near miss</button>`). | "Possible near miss detected", "This was a near miss" and "near misses this week" all fail W2. Stricter than substring removal, and it matches the intent of R8 test 5. |
| B | Substring, as written. | "Possible near miss detected" passes. That contradicts R8 test 5, so the test would be written to expect a pass, or a new "detected" rule would be added. A new rule is a wording-rule change, which R4 forbids. |

### Q3 (blocking, scientific wording): the Activity line "confirmed as near miss"

The R3 example "am_demo (Area manager) confirmed as near miss" fails W2: it contains "near miss" without being one of the three whitelisted phrases. I checked this with `lint_workflow`. Proposal: write the Activity line as **"am_demo (Area manager) confirmed this report · Type: `Near miss`"**, with `Near miss` in its own element (Q2 A). The alternative is to add a fourth phrase, which is an Owner decision under R4.

### Q4: local time on forms posts a different value under the same field name

The browser cannot convert to UTC without JavaScript. So the **Report something** form posts `occurred_at` as **site-local** `YYYY-MM-DDTHH:MM[:SS]`. The handler (`wf_file_post`) converts it to UTC, then calls `create_human` with the **same** UTC string format as today. The stored value and its format are unchanged, and the field name is unchanged. Only the meaning of the posted text changes (local, not UTC). The R8 test 3 snapshot will record this one difference explicitly. The same applies to `occurred_at` in the full **Edit all fields** form (More actions). **Recommendation: accept.** The alternative is a new field name (`occurred_local`), which R0 forbids.

### Q5: navigation for the Owner and the safety manager's other lists

- **Owner.** The Owner holds only the role `owner` (`ST:257-258`). The pages *Alerts to review* and *Rejected alerts to check* refuse the Owner today (403), and R0 keeps them that way. Proposed Owner navigation: **Admin · All reports · Report something**.
- **Safety manager.** Today `/wf/queue` holds five lists (`S:215-219`). Proposal:
  - **Rejected alerts to check** = `pending_sm` only.
  - A new page, **All reports** (`/wf/all`, a new GET route; no route is removed), holds four sections, in this order:
    1. "Incidents waiting for a recordability decision" ⚑
    2. "Recorded"
    3. "Closed"
    4. "Waiting for area manager"

  A new route uses the same visibility rule as today (`_visible`, `S:283-290`).

### Q6: decisions that need no answer unless you object

- **Error pages.** Refused actions show a store message such as "ERR-SPEC: … (T23.1 b)" on the "Not done" page (`RS:165`). Proposal: a plain line, "This couldn't be done. The alert may have changed since you opened it.", with the raw message in **Technical details**. Existing tests check `b"T23.1 b" in body`, so they still pass.
- **Where "next alert" is carried.** It goes in the **query string of the form action** (`/wf/report/<id>/act?then=next`), not in a hidden field. The posted body is unchanged (R0, R8 test 3).
- **Stored text with research words.** The system pre-fills `description` (`R:283-284`) with text like "…at 2026-… UTC (simulated calendar). Smallest estimated separation 1.23 m (full_camera, …)". This stored text appears:
  - in the main view, as "Description (filled in by the system)", collapsed under Technical details;
  - in **Add details**, inside the `description` textarea, **verbatim**. Emptying it would make *Save* post a change.

  The jargon scan (R8 test 1) therefore skips textarea contents and "entered by" blocks, as `lint_workflow` already does (`R:716-717`): they hold stored or user text, not UI wording.
- **Camera viewpoint (R5).** The workflow store records **no** camera viewpoint. `wf_episode.jsonl` has only opaque camera IDs. The render source registers every camera as `viewpoint_class: "other"` (`research/workflow/demo_render_build.py:133`). So the hint "less reliable from this camera angle" is **never shown** (R5: "do not guess"). The About panel keeps the source banner's "Distances are rough camera estimates."
- **Camera letters.** "Camera A, B, …" follow the order of the area's `camera_ids` as stored. This is a display-only mapping; the camera IDs are in Technical details.
- **Oversight role.** Its pages are Workflow home, Report something and Simulated regulator view. They get only the new shell and wording (deferred, as D-77 allows). Admin pages keep their banners and wording.

### STEP 0 record

- **Worktree.** `ai-surveillance--v03`, branch `v03`, HEAD `dad3eae`, status clean.
- **Other agents.** The Owner confirmed on 1 Dec 2026 that no other agent is running. One leftover screenshot job from a `v02-demo` session (headless Chrome, port 9101, running for 11 h) was left alone.
- **D-77.** Free: no branch mentions D-75 to D-79 in any `.md` file. **Note:** D-75 and D-76 are not recorded in the repository either.
- **Suite, offline.**
  - Runs 1 and 2 were identical: **3,125 passed, 34 skipped**, exit status 0 both times.
  - The V-03 commit reported 3,123 passed and 36 skipped. Both forms of the command (with and without `tests`) collect the same 3,159 tests. The difference is two tests that skip when local files are missing: they ran and passed in this worktree.
- **Headless browser.** Google Chrome is installed and can run headless. R8 test 10's 1366×768 viewport check and the STEP 7 screenshots can run without installing anything.

---

## 1. Shell (every page, every role)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 1.1 | "RQ1 review" (brand and `<title>` suffix) | UI:302, 306, 310 | reword | **Site Safety Review**, from one constant `APP_NAME` (O10) | |
| 1.2 | `BANNER` "Research review tool. Synthetic data. Labels are review records, not safety findings." (top strip) | RS:29, UI:310 | panel | word for word in the About panel; no strip on manager pages (admin and reviewer pages keep the strip) | |
| 1.3 | — (new) | — | new | header badge **"Prototype · demo data"**, a `<details>` titled **"About this prototype"** (no JavaScript) | |
| 1.4 | "pseudonym" over "workflow: area_manager" (header) | UI:298-299, ST:252 | reword | **am_demo · Area manager** (roles: Area manager, Safety manager, Worker, Oversight, Owner) | |
| 1.5 | "Sign out" | UI:299 | plain | Sign out | |
| 1.6 | Nav: Home, Workflow, Inbox, Queue, File a report, Indicators, Simulated regulator view, Workflow setup | S:83-104 | reword | per role, see 1.7 | |
| 1.7 | — | — | new | Area manager: **Alerts to review · Report something · My reports**. Safety manager: **Rejected alerts to check · All reports · Report something**. Worker: **Report something · My reports**. Owner: **Admin · All reports · Report something** (Q5). Oversight: **Home · Report something · Simulated regulator view** (deferred) | |
| 1.8 | `WF_BANNER` "Reporting workflow (research prototype). Manager decisions are records of what managers decided, not references." + link "Workflow home" | S:29, S:111 | panel | word for word in the panel; the link is removed | |
| 1.9 | `R.DEMO_DATA_NOTE` "Simulated demo data. Descriptive workflow measure, not a validated safety-performance measure." | R:111, S:112 | panel | word for word in the panel | |
| 1.10 | render mode banner (`render_demo.banner`), for example "Detector-based synthetic prototype demonstration. Detections: Grounding DINO tiny … BL-6 rules at the frozen v2 values). Two synthetic Blender scenes … Distances are rough camera estimates." | RD:30-55, S:107-110 | panel | word for word in the panel (inside `<div class="source-banner">`, which `lint_workflow` already exempts) | |
| 1.11 | `store.banner_block()` T23.26 source banner ("AI alerts in this demo come from configuration BL-6 (…); accuracy of the alert source: not reported. Workflow measures describe the workflow, not the system's accuracy.") | ST:327-332, S:114 | panel | word for word in the panel, on **every** manager page (today: alert pages only) | |
| 1.12 | `R.PRIVACY_NOTICE` "Privacy (T23.13): pseudonyms only. …" | R:127 | panel | word for word in the panel; on forms, the hint **"Use pseudonyms only — no real names."** | |
| 1.13 | `R.ZERO_COUNT` "Absence of an alert is not absence of an event." | R:124 | panel | word for word in the panel (today printed only on Indicators, an admin page, where it stays) | |
| 1.14 | "Demo establishment: fictional demo entry; every incident field is fictional." | S:381 | panel | word for word in the panel | |
| 1.15 | `BANNER` on the sign-in page | UI:310 | panel | in the panel; the sign-in page shows the app name, the badge and the panel | |
| 1.16 | "Sign-in separates the sessions of people who share this computer. It is not a security boundary." | RS:231 | plain | kept (plain, and a test pins it, `tests/review/test_v02_acceptance.py:480`) | |
| 1.17 | Sign-in profile list "am_demo (workflow: area_manager)" | RS:228, ST:241 | reword | **am_demo · Area manager** (option values unchanged) | |
| 1.18 | "Profile" / "Passphrase" / "Sign in" | RS:229-230 | plain | Name / Passphrase / Sign in | |
| 1.19 | Error page "Not done" + "ERR-SPEC: … (T23.x)" | RS:165, 193 | reword + tech | title **"Couldn't do that"**; "This couldn't be done. The alert may have changed since you opened it." Raw message in Technical details (Q6) | |
| 1.20 | 403 text "This page is not available to this profile." | S:144, RS:215 | reword | "This page isn't available to your account." | |

**About this prototype panel, contents (every manager page), in this order:**

1. `review.server.BANNER`
2. `WF_BANNER`
3. the render mode banner, if this is a render store
4. the T23.26 source banner (`store.banner_block()`)
5. `R.DEMO_DATA_NOTE`
6. `R.ZERO_COUNT`
7. `R.PRIVACY_NOTICE`
8. "Demo establishment: fictional demo entry; every incident field is fictional."
9. "Time waiting is counted in real time."

Item 9 is the plain form of "time pending runs on real time", CR-030.4.

---

## 2. Alerts to review (area manager), was "Area manager inbox", `/wf/inbox`

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 2.1 | title "Area manager inbox" | S:207 | reword | **Alerts to review (n)** | ⚑ count |
| 2.2 | "n pending report(s) in your areas." | S:207 | reword | removed (the count is in the title) | |
| 2.3 | table header Report / Establishment / Area / Occurred (UTC) / Kind / Origin / AI label / State | S:198 | reword | **Area · When · What · Video · Waiting · Status** | |
| 2.4 | report link `…a1b2c3d4e5f6` (last 12 characters of the ID) | S:195 | remove | the whole row links to the alert | |
| 2.5 | `2026-11-24T09:42:05.000000Z` | S:196 | reword | **Mon 24 Nov, 4:42 AM** (site time) | |
| 2.6 | kind `near_miss` / `incident` | S:196 | reword | not a column (the AI chip says it). Human-started rows: **Reported by a person · Type: Near miss** | ⚑ near miss |
| 2.7 | pill "candidate near miss" | S:194, R:72 | reword | chip **AI · Possible near miss** | ⚑ near miss |
| 2.8 | pill "candidate contact" | R:72 | reword | chip **AI · Possible contact** | ⚑ contact |
| 2.9 | pill "candidate, undetermined" | R:72 | reword | chip **AI · Unclear – needs your review** | |
| 2.10 | pill "candidate contact and candidate near miss" (mixed group) | R:211-215 | reword | two chips, in the stored order: **AI · Possible contact**, **AI · Possible near miss** | ⚑ |
| 2.11 | pill "human-started" | S:194 | reword | chip **Reported by a person** | |
| 2.12 | — | — | new | **Video: n views** (AI alerts; "—" for reports by a person) | ⚑ count |
| 2.13 | — | — | new | **Waiting 2 days** / **Waiting 3 h** (since it entered its current state; real time) | |
| 2.14 | state pill `pending_am` | S:197 | reword | **Waiting for area manager** | |
| 2.15 | empty: an empty table | S:207 | reword | **"No alerts waiting. You're all caught up."** | |

## 3. Rejected alerts to check (safety manager), was "Safety manager queue", `/wf/queue`

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 3.1 | title "Safety manager queue" | S:222 | reword | **Rejected alerts to check (n)** | ⚑ count |
| 3.2 | "Rejected by the area manager: uphold or overturn (pending_sm)" | S:215 | reword | the page itself: rows in `pending_sm`, columns as 2.3, plus **Rejected by** ("am_demo: Can't tell from the video") | |
| 3.3 | "Incidents waiting for recordability" | S:216 | reword | moves to **All reports**: "Incidents waiting for a recordability decision" (Q5) | ⚑ recordability |
| 3.4 | "Recorded reports (review, reclassify)" | S:217 | reword | **All reports → Recorded** | |
| 3.5 | "Closed reports (reopen)" | S:218 | reword | **All reports → Closed** | |
| 3.6 | "Pending with the area manager" | S:219 | reword | **All reports → Waiting for area manager** | |
| 3.7 | "None." | S:220 | reword | empty: **"No rejected alerts to check. You're all caught up."** (All reports sections: "None.") | |
| 3.8 | state pills `pending_sm`, `recorded`, `closed_rejected`, `closed_duplicate`, `closed_split` | S:197 | reword | **Waiting for safety manager · Recorded · Rejected · Duplicate · Split into separate reports** | |

## 4. My reports, was "Workflow" home, `/wf`

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 4.1 | title "Workflow" | S:187 | reword | **My reports** | |
| 4.2 | tiles File a report / Area manager inbox / Safety manager queue / Indicators and flags / Simulated regulator view / Workflow setup | S:173-183 | remove | removed (navigation covers it; the routes stay) | |
| 4.3 | "Reports you filed" + table (2.3) | S:186 | reword | **Reports you filed**, columns as 2.3 | |
| 4.4 | "None." | S:186 | reword | **"You haven't reported anything yet."** + button **Report something** | |

## 5. Alert page (area manager), `/wf/report/<id>`. Layout in §9.

### 5.1 Title line and key facts (decision panel)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 5.1.1 | page title "Report" | S:445 | reword | **Alert** (AI-origin, waiting); otherwise **Report** | |
| 5.1.2 | "Report log hash chain: intact. Status log hash chain: intact." | S:364-365 | reword + tech | Activity header: **History is tamper-evident ✓** / **⚠ History check failed**; full text in Technical details | |
| 5.1.3 | `r.wording()` "AI-started report (kind near_miss), pending_am" | R:363-370 | reword + tech | title line: **Area 1 · Mon 24 Nov, 4:42 AM · [AI chip]**; the wording text goes to Technical details | |
| 5.1.4 | `r.wording()` "recorded near miss (manager-approved)" / "(safety-manager overturn)" | R:133 | plain | **kept as it is** (fixed T23.12 text, R3) as the status line of a recorded near-miss report | |
| 5.1.5 | establishment name, area name | S:377 | plain | fact rows **Site** / **Area** | |
| 5.1.6 | "AI label: candidate near miss (an automated output; the manager decides)." | S:378 | reword | fact **What the AI saw: [chip]**, with the hint **"Suggested by the AI. You decide."** | ⚑ near miss |
| 5.1.7 | ud hint | R3 | new | under the Unclear chip: **"The system could not decide, often because the cameras could not fully see the closest moment."** | |
| 5.1.8 | "Alert grouping: grouped per camera: no common clock. A group is a review convenience, not a claim that the members show one interaction (T23.21 a)." | S:379 | tech | Technical details: "Grouping basis: …" and **"Putting several clips into one alert is a convenience for review. It does not mean the clips show one event."** | |
| 5.1.9 | occurred_at (UTC) | S:389 | reword | fact **When: Mon 24 Nov, 4:42 AM** (UTC in Technical details) | |
| 5.1.10 | combined head "smallest estimated separation among members (estimate from camera geometry, not a verified measurement): 1.23 m (full_camera, …); source episode …" | S:337-344 | reword + tech | fact **Closest distance: about 1 m (estimate)**; full text in Technical details | ⚑ distance |
| 5.1.11 | not combined: "not combined: members use different geometry methods" | R:120 | reword + tech | **Closest distance: No single estimate**; Technical details: "The cameras estimate distance in different ways, so their values are not combined." + the raw text | ⚑ distance |
| 5.1.12 | not combined: "not combined: the geometry method or calibration tier is not recorded for every member" | R:121 | reword + tech | **No single estimate**; Technical details: "Not every camera recorded how it estimated distance, so the values are not combined." + raw | ⚑ distance |
| 5.1.13 | "not available (not_observable)" | R:259-260 | reword + tech | **Closest distance: Not available**; Technical details: "The cameras could not estimate the distance." + raw | ⚑ distance |
| 5.1.14 | combined value under 0.5 m | R5 | new | **Closest distance: under 0.5 m (estimate)** | ⚑ distance |
| 5.1.15 | rounding | R5 | new | nearest 0.5 m, **an exact half rounds down** (0.75 → 0.5, 1.25 → 1; Owner, 1 Dec); printed "about 1 m", "about 1.5 m" | ⚑ distance (approved) |
| 5.1.16 | `evasive_action_observed` "observed by the system in at least one member" (`R.EVASIVE_TRUE`) | R:122, S:321-322 | reword + tech | **Evasive action: seen by the system in at least one clip**; "false" → **not seen by the system**; "unknown" → **Couldn't tell**. EVASIVE_TRUE stays in Technical details | |
| 5.1.17 | state pill | S:376 | reword | fact **Status:** per 3.8 | |
| 5.1.18 | "duplicates: n …" / "duplicate_of …" / "Split into n reports" / "Split from …" | S:367-373 | reword | **Duplicates of this report: [links]** / **Duplicate of: [link]** / **Split into n reports: [links]** / **Split from: [link]**, links labelled "Area · time" | ⚑ count |
| 5.1.19 | AM decision shown on a pending_sm item | — | new | **Rejected by am_demo: Can't tell from the video** (+ their "What did you see?" text, in its entered-by block) | |

### 5.2 Video (left column, one player)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 5.2.1 | "Evidence clips (3)" | S:419 | reword | **Video (3 camera views)** | ⚑ count |
| 5.2.2 | "Member 1: episode ep_…, camera cam_…, AI label candidate, undetermined, evidence clip evc_…" | S:415-416 | tech | switcher tab **Clip 1 · Camera A** + that clip's AI chip; the full line in Technical details | |
| 5.2.3 | "Showing member 1." + "member 1 / member 2 …" links | S:420-421 | reword | the clip switcher (JavaScript swaps the clip in place; without JavaScript, `?member=k` links as today) | |
| 5.2.4 | player buttons "Play / pause", "Restart", "◀ frame", "frame ▶", speeds | RS:423-426 | plain | **Play / Pause · Restart · ◀ Frame · Frame ▶ · 0.25× 0.5× 1×** | |
| 5.2.5 | "Show AI boxes", "overlay timing approximate" | RS:427-428 | plain | **Show AI boxes**; "Box timing is approximate in this browser." | |
| 5.2.6 | canvas labels "person (AI)", "forklift (AI)", "(oracle box)" | RD:165, S:305-308 | reword | **Person (AI)** / **Forklift (AI)**; oracle stores: **Person (oracle box)** / **Forklift (oracle box)** | |

### 5.3 Main actions (decision panel)

| # | Current text | Src | Cat | Proposed text (posted values unchanged) | Owner? |
|---|---|---|---|---|---|
| 5.3.1 | "Approve (record the report)" | S:482 | reword | button **Confirm** | |
| 5.3.2 | "Label: nm / ct" | S:480-481 | reword | **Confirm as near miss** (`nm`) / **Confirm as incident (contact)** (`ct`); radios, required | ⚑ near miss, contact |
| 5.3.3 | "How many interactions do the members show (T23.21 d)? one interaction / cannot tell" | S:471-473 | reword | **Do all clips show the same event?** Yes, one event (`one_interaction`) / Can't tell (`cannot_tell`); shown only with 2+ clips, as today | ⚑ count |
| 5.3.4 | "If they show several interactions, split the report first." | S:473 | reword | **"If the clips show different events, split the alert first (More actions)."** | |
| 5.3.5 | "Confidence high (3.0) / medium (2.0) / low (1.0)" | S:468-469 | reword | **How sure are you?** Very sure (`3.0`, default, as today) / Fairly sure (`2.0`) / Not very sure (`1.0`) | |
| 5.3.6 | "What you saw in the clip (rationale)" | S:467 | reword | **What did you see in the video?** (required, as today) | |
| 5.3.7 | `PRIVACY_NOTICE` above each text box | S:456 | reword | hint **"Use pseudonyms only — no real names."** (full text in the panel) | |
| 5.3.8 | human-started: "Camera observability of the event (T23.23 c) [not set / observable / not_observable / undetermined]", "Cameras checked: cam_…" | S:476-479 | reword | **Could the cameras see it?** Not set / Yes / No / Not sure; **Cameras checked:** Camera A, Camera B (values unchanged) | |
| 5.3.9 | "Reject (goes to the safety manager)" | S:483 | reword | button **Reject**, hint **"A safety manager will check this."** | |
| 5.3.10 | Reject reason `not_hazardous` / `no_person_or_no_forklift` / `cannot_tell_from_video` / `other` | S:483-484, R:54-55 | reword | **Not a hazard / No person or no forklift in view / Can't tell from the video / Other** (values unchanged) | |
| 5.3.11 | — | — | new | link **Next alert →** (no action; does not post) | |
| 5.3.12 | "No action is open to you on this report now." | S:517 | reword | **"Nothing for you to do on this report right now."** | |

### 5.4 More actions (collapsed; only the actions the role has today; each with a "This is permanent." checkbox, `required`, client-side only and not posted)

The confirmation checkbox has **no `name`**, so it adds no posted field (R0, R8 test 3).

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 5.4.1 | "Split into separate reports (T23.20 e, T23.28 a)" + "Member ep_…: part [1..n]" | S:486-488 | reword | **Split into separate reports**: "Clip 1 · Camera A → report [1..n]" | ⚑ count |
| 5.4.2 | "Mark duplicate" + "Duplicate of [rid12]" | S:491-492 | reword | **Mark as duplicate**: "Same event as: [Area · time · chip]" (value = report ID, unchanged) | |
| 5.4.3 | "Edit fields" / "Save changes" (all editable fields) | S:507-516 | reword | **Edit all fields** / **Save changes** (labels per §7; kind `near_miss` / `incident` → **Near miss / Incident**; occurred_at in site time, Q4) | ⚑ near miss |
| 5.4.4 | "(pre-filled by the system)" (`PREFILL_NOTE`) | R:130, S:388 | reword | hint **"filled in by the system"** (Technical details keep `PREFILL_NOTE`) | |
| 5.4.5 | — | — | new | **Download incident record (CSV)** / **(JSON)**: the same URLs `/301.csv` and `/301.json`, kind incident only, as today | |

### 5.5 Below the video: Activity, Technical details

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 5.5.1 | "History (report log, append-only)" + table seq / UTC / Who / Action / State / Label / Reason / Note / Changes / Linked records | S:442-443 | reword + tech | **Activity**: one line per entry, newest last, for example **"Mon 24 Nov, 9:42 PM — am_demo (Area manager) confirmed this report · Type: Near miss"** (Q3); the table moves to Technical details unchanged | ⚑ near miss |
| 5.5.2 | action names in Activity | — | new | `create_ai` "The AI raised this alert"; `create_human` "reported this"; `am_approve` "confirmed this report"; `am_reject` "rejected this alert · reason: …"; `am_duplicate` "marked it as a duplicate"; `split` "split it into separate reports"; `sm_uphold` "upheld the rejection"; `sm_overturn` "overturned the rejection"; `sm_reclassify` "closed it as not a hazard or unclear"; `sm_reopen` "reopened it"; `edit_fields` "edited details (n fields)"; `set_recordability` "set recordability: Yes / No / Not yet determined"; `withdraw_recordability` "withdrew the recordability decision"; `sm_note` "added a note"; `sm_confirm_duplicate` "confirmed it is a duplicate" | ⚑ recordability |
| 5.5.3 | label in Activity `nm` / `ct` / `not_hazardous` / `ud` | — | reword | **Type: Near miss** / **Type: Incident (contact)** / **Not a hazard** / **Unclear** | ⚑ |
| 5.5.4 | "(safety-manager decision)" on linked records | S:434 | tech | Technical details only | |
| 5.5.5 | — | — | new | collapsed **Technical details** (R7): full report ID; `r.wording()`; establishment and area IDs; camera IDs; members table (episode, camera, clip ID, AI label); "Member clearances" block with `COMBINED_LABEL`, every member to 2 decimals, geometry method, calibration tier, sigma, q_state, prov_class, S4 artifact; grouping basis + the 5.1.8 text; "duration_s (span of member episodes)"; the raw **Current fields** table; UTC times; both hash-chain lines; the raw history table | |
| 5.5.6 | "A review aid: never stored as a measurement (T23.24 d)." | S:344 | tech | Technical details: **"This distance is worked out when the page is shown. It is never saved as a measurement."** | ⚑ distance |
| 5.5.7 | "grouping basis not recorded (report created before E-1.2.23)" | S:374 | tech | Technical details: "Grouping basis: not recorded (this alert was created by an older version)." | |

### 5.6 Recordability (incident reports, decision panel facts)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 5.6.1 | "recordability pending (not_set)" | S:393 | reword | **Recordability: Not set yet** | ⚑ |
| 5.6.2 | "withdrawn (the earlier determination stays in the history)" | S:395 | reword | **Recordability: Withdrawn** (the earlier decision stays in Activity) | ⚑ |
| 5.6.3 | `RECORDABLE_BADGE` "Recordable" (set by safety manager x): criteria, days; note | S:397-399 | reword | badge **Recordable** (the only place the word is printed, as today) + "set by sm_demo · Days away from work (5 days)"; note in its entered-by block | ⚑ |
| 5.6.4 | `no` / `undetermined` (set by …) | S:401 | reword | **Recordability: No** / **Not yet determined** · set by sm_demo | ⚑ |

## 6. Safety-manager alert page (same layout as §5)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 6.1 | "Uphold the rejection" + Note (required) | S:493 | reword | main button **Uphold the rejection**, **Note (required)** | |
| 6.2 | "Overturn (record the report)" + Label nm/ct + group + Note | S:494 | reword | main button **Overturn**: **Confirm as near miss / Confirm as incident (contact)**, "Do all clips show the same event?", **Note (required)**; then **Add details** (Q1) | ⚑ near miss, contact |
| 6.3 | "Confirm the duplicate" | S:495 | reword | More actions: **Confirm it is a duplicate** (only after a reopened duplicate, as today) | |
| 6.4 | "Reclassify (close as rejected)" + Reason + Label not_hazardous / ud | S:496-497 | reword | More actions: **Close as not a hazard or unclear**: Reason; **Not a hazard** (`not_hazardous`) / **Unclear** (`ud`); Note | |
| 6.5 | "Reopen" | S:498 | reword | More actions: **Reopen** | |
| 6.6 | "Set recordability" + undetermined / yes / no + "Criteria (when yes; 29 CFR 1904.7)" + criteria codes + days | S:500-503, R:69-70 | reword | More actions: **Set recordability**: **Not yet determined / Yes / No**; **Criteria (if Yes; 29 CFR 1904.7)**: Death / Days away from work / Job restriction or transfer / Medical treatment beyond first aid / Loss of consciousness / Significant injury or illness diagnosed by a doctor; **Days away from work** / **Days on restricted work or transfer** | ⚑ recordability |
| 6.7 | "Withdraw the recordability determination (T23.19 c)" + reasons | S:504-505, R:64 | reword | More actions: **Withdraw recordability**: Classification changed / Entered in error / Not work-related / Other | ⚑ recordability |
| 6.8 | "Add a note" | S:506 | reword | More actions: **Add a note** | |
| 6.9 | "Note" label | S:470 | reword | **Note** | |

## 7. Add details (new page, `GET /wf/report/<id>/details`, posts `edit_fields` to the existing `/act`)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 7.1 | — | — | new | title **Add details**, subtitle "Area 1 · Mon 24 Nov, 4:42 AM" | |
| 7.2 | "Description" | S:244 | reword | **What happened** (the stored text, verbatim, in the textarea) | |
| 7.3 | "People involved (pseudonyms, comma separated)" | S:245 | reword | **People involved** (hint: "Pseudonyms, separated by commas") | |
| 7.4 | "Contributing factors" + speed / visibility / blind corner / pedestrian route / load obstructing view / training / procedure / other | S:246, R:60-61 | reword | **What contributed?** Speed / Visibility / Blind corner / Pedestrian route / Load blocking the view / Training / Procedure / Other (values unchanged) | |
| 7.5 | "Immediate action" | S:247 | reword | **What was done straight away?** | |
| 7.6 | "Corrective action" | S:248 | reword | **What will stop it happening again?** | |
| 7.7 | "Notes" | S:249 | plain | **Notes** | |
| 7.8 | — | — | new | buttons **Save** (posts `edit_fields`) and **Skip for now** (a link, posts nothing) | |

## 8. Report something (was "File a report", `/wf/file`)

| # | Current text | Src | Cat | Proposed text | Owner? |
|---|---|---|---|---|---|
| 8.1 | title "File a report" | S:266 | reword | **Report something** | |
| 8.2 | "Anyone signed in can file a report. A report never needs an AI alert (T23.6). Use pseudonyms only. In a demo establishment every entry is fictional." | S:259-260 | reword + panel | **"Anyone can report something they saw. You don't need an AI alert."** + the privacy hint; the fictional-entry note is in the panel | |
| 8.3 | "Kind [near_miss / incident]" | S:261 | reword | **Type:** Near miss / Incident (values unchanged) | ⚑ near miss |
| 8.4 | "Area" options "Est: Area" | S:257 | plain | **Area**: "Site name: Area name" | |
| 8.5 | "Occurred at (UTC)" | S:263 | reword | **When** (site time, America/New_York) (Q4) | |
| 8.6 | "Incident fields (kind incident only)" | S:264 | reword | heading **If incident**; a small script hides the section unless Type = Incident; without JavaScript it shows | |
| 8.7 | incident labels (`R.INCIDENT_FIELDS`), "(not given)" | R:78-91, S:232 | plain | kept (already plain); "(not given)" → **Not given** | |
| 8.8 | "File the report" | S:265 | reword | **Send report** | |
| 8.9 | DST: ambiguous local hour | R5 | new | refusal: **"That time happens twice when the clocks go back. Enter a time outside 1:00–2:00 AM, or use the hour before or after."**; non-existent hour (spring gap): **"That time doesn't exist because the clocks go forward. Check the time."** | |

## 9. Wireframes

### 9.1 Alerts to review (queue)

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ ⬡ Site Safety Review   Alerts to review · Report something · My reports  [Prototype·demo data]  am_demo · Area manager [Sign out] │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ Alerts to review (2)                                                                     │
│ ┌──────────┬─────────────────────┬──────────────────────────────┬─────────┬──────────┬──────────────────────────┐ │
│ │ Area     │ When                │ What                         │ Video   │ Waiting  │ Status                   │ │
│ ├──────────┼─────────────────────┼──────────────────────────────┼─────────┼──────────┼──────────────────────────┤ │
│ │ Area 1   │ Mon 24 Nov, 4:42 AM │ [AI · Possible near miss]    │ 2 views │ 7 days   │ Waiting for area manager │ │
│ │ Area 2   │ Mon 24 Nov, 4:43 AM │ [AI · Unclear – needs your…] │ 1 view  │ 7 days   │ Waiting for area manager │ │
│ └──────────┴─────────────────────┴──────────────────────────────┴─────────┴──────────┴──────────────────────────┘ │
│ (empty:  "No alerts waiting. You're all caught up.")                                     │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

### 9.2 Alert page at 1366×768 (browser viewport ≈ 1366×650 after the browser's own bars)

```
y=0   ┌ app bar 56 px ─────────────────────────────────────────────────────────────────────────────────────┐
y=56  │ Area 1 · Mon 24 Nov, 4:42 AM · [AI · Possible near miss]                      Next alert →  (≈40 px) │
y=96  ├──────────────────────────────────────────────────────────┬─────────────────────────────────────────────┤
      │ ┌──────────────────────────────────────────────────────┐ │ Site      Demo site 1                       │
      │ │                                                      │ │ Area      Area 1                            │
      │ │                 VIDEO  (16:9, height capped at       │ │ When      Mon 24 Nov, 4:42 AM               │
      │ │                 100vh − 210 px ≈ 440 px → ≈ 780 px   │ │ AI saw    [AI · Possible near miss]         │
      │ │                 wide; AI boxes drawn on top)         │ │           Suggested by the AI. You decide.  │
      │ │                                                      │ │ Closest   about 1 m (estimate)              │
      │ │                                                      │ │ Evasive   seen by the system in ≥1 clip     │
      │ └──────────────────────────────────────────────────────┘ │ Status    Waiting for area manager          │
y≈540 │ [▶ Play] [Restart] [◀ Frame] [Frame ▶] ───●──── 0.4 s ☑ Show AI boxes │ ┌──────────┐ ┌──────────┐      │
y≈585 │ [Clip 1 · Camera A ●] [Clip 2 · Camera B] [Clip 3 · Camera A]          │ │ Confirm  │ │  Reject  │      │
y≈620 │  ── first screen ends here (≈650 px): video + controls fully visible ──│ └──────────┘ └──────────┘      │
      │ Activity                         History is tamper-evident ✓ │ ▸ More actions (closed)         │
      │  Mon 24 Nov, 4:42 AM — The AI raised this alert             │                                  │
      │ ▸ Technical details (closed)                                 │                                  │
      └──────────────────────────────────────────────────────────┴─────────────────────────────────────────────┘
  left column: minmax(0,1fr) ≈ 900 px · right column: 380 px, starts level with the video's top edge
  below 900 px wide: one column, video first, then the decision panel
```

Clicking **Confirm** opens it in place (a `<details>`, works without JavaScript):

```
│ ▾ Confirm                                          │
│   ( ) Confirm as near miss                         │
│   ( ) Confirm as incident (contact)                │
│   Do all clips show the same event?  (2+ clips)    │
│   ( ) Yes, one event   ( ) Can't tell              │
│   If the clips show different events, split the    │
│   alert first (More actions).                      │
│   How sure are you? [Very sure ▾]                  │
│   What did you see in the video?                   │
│   [________________________________]               │
│   Use pseudonyms only — no real names.             │
│   [ Confirm ]                                      │
```

With Q1 option A, **Confirm** first leads to **Add details (step 1 of 2)**, then back to this form (step 2) with the decision.

### 9.3 Add details

```
┌ app bar ────────────────────────────────────────────────────────────────────┐
│ Add details  ·  Area 1 · Mon 24 Nov, 4:42 AM            (step 1 of 2 — Q1 A) │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ What happened            [stored description, verbatim ……………………]     │ │
│ │ People involved          [__________]  Pseudonyms, separated by commas  │ │
│ │ What contributed?        ☐ Speed ☐ Visibility ☐ Blind corner ☐ Pedestrian route │
│ │                          ☐ Load blocking the view ☐ Training ☐ Procedure ☐ Other │
│ │ What was done straight away?           [__________________________]     │ │
│ │ What will stop it happening again?     [__________________________]     │ │
│ │ Notes                                  [__________________________]     │ │
│ │ Use pseudonyms only — no real names.                                    │ │
│ │ [ Save ]   Skip for now                                                 │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 10. Existing tests expected to change (wording or position only, R8 item 12)

These are the expectations so far. The STEP 7 report lists the actual changes. Most current text checks keep passing, because the text moves into the About panel or Technical details and stays in the HTML.

| Test | Today | Likely change | R |
|---|---|---|---|
| `tests/workflow/test_v03_ui.py:39` | `'class="report-side"' in page` | kept: the decision panel keeps that class | — |
| `tests/workflow/test_t23_e1223.py:477` | the order of blocks on the report page | the order is now video → panel → Activity → Technical details; to be confirmed at STEP 5 | R6 |
| `tests/workflow/test_t23_acceptance.py:273` (page crawl) | walks the `/wf` links on each page | new pages (`/wf/all`, `/details`) join the crawl; no assertion changes expected | R6 |

**Approval.** Given by the Owner on 1 Dec 2026 (see the top of this file).
