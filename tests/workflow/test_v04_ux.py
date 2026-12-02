"""D-77 (V-04): the manager UX redesign, presentation only. R8 items 1-11.

Expected values come from D-77 and the approved inventory `research/workflow/V-04_ui_text_inventory.md` (Owner, 1 Dec
2026), from `fixtures/ui/v04_snapshot.json` (written from the dad3eae UI by `research/workflow/v04_snapshot.py`), or from
the hand calculations written beside each assertion.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import pytest

from rq1.export.report import lint as report_lint
from rq1.review.server import BANNER
from rq1.schema.errors import ContractError
from rq1.workflow import rules as R
from rq1.workflow.server import WF_BANNER, lint_json

import v04_support as S

ROOT = Path(__file__).resolve().parents[2]
SNAP = json.loads((ROOT / "fixtures" / "ui" / "v04_snapshot.json").read_text(encoding="utf-8"))
TZ = "America/New_York"
# D-77 STEP 2: each test marked PENDING fails on the dad3eae UI (strict: an unexpected pass is an error). The marker is
# removed in the step that implements the behaviour (STEPS 3-6).
PENDING = pytest.mark.xfail(strict=True, reason="D-77 STEP 2: fails before the V-04 UI change")
DEMO_EST = "Demo establishment: fictional demo entry; every incident field is fictional."


def display():
    from rq1.workflow import display as D  # new in V-04
    return D


# --- helpers ---------------------------------------------------------------------------------------------------------

def world(make_wf, fixture: str = "FX-14e"):  # site time America/New_York
    """FX-14e: one AI alert with three clips (not combined), plus a near-miss report filed by W-1."""
    app = make_wf(fixture, display_tz=TZ)
    [ra] = app.intake()[:1]
    rh = S.file_report(app.client("W-1"), {"kind": "near_miss", "area_id": app.area_id,
                                           "occurred_at": "2026-11-16T04:30:00", "description": "Forklift passed close to W-2."})
    return app, ra, rh


def manager_pages(app, ra: str, rh: str) -> dict[str, dict[str, str]]:
    """Every page in each role's navigation, an alert page and Add details (R8 item 1)."""
    am, sm, w = app.client("AM-1"), app.client("SM-1"), app.client("W-1")
    out = {"AM-1": {}, "SM-1": {}, "W-1": {}}
    for p in ("/wf/inbox", "/wf/file", "/wf", f"/wf/report/{ra}", f"/wf/report/{ra}?step=confirm", f"/wf/report/{ra}/details",
              f"/wf/report/{rh}"):
        out["AM-1"][p] = am.text(p)[1]
    S.post_action(am, ra, "am_reject", {"reason": "cannot_tell_from_video", "rationale": "Out of view."})
    for p in ("/wf/queue", "/wf/all", "/wf/file", f"/wf/report/{ra}", f"/wf/report/{ra}/details"):
        out["SM-1"][p] = sm.text(p)[1]
    for p in ("/wf/file", "/wf", f"/wf/report/{rh}"):
        out["W-1"][p] = w.text(p)[1]
    return out


BANNED = [re.compile(p) for p in (
    r"\bT2[2-5]\b", r"\bD-\d+", r"\bCR-\d+", r"\bAR-\d+", r"\bE-1\.2", r"\bV-0[234]\b", r"\(T\d+", r"\bBL-\d", r"\bEV-M",
    r"\bCM-03\b", r"\bGV-", r"\bSDG\b", r"\bv2\b", r"(?i)\bfrozen\b", r"(?i)\boracle\b", r"Grounding DINO", r"ByteTrack",
    r"(?i)\bstitching\b", r"\bS[1-8]\b", r"(?i)\bepisodes?\b", r"(?i)\bmembers?\b", r"\bep_id\b", r"minclr", r"geometry_method",
    r"(?i)\bcalibration tier\b", r"(?i)\bhash chain\b", r"(?i)\bstores?\b", r"(?i)\bseed\b", r"n_flag_min", r"(?i)\bnamespace\b",
    r"(?i)\breferences?\b", r"(?i)\badjudication\b", r"(?i)\bgrouping basis\b", r"\bIE\b", r"\b(?:nm|ct|ud)\b", r"\blbl_\w+",
    r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b", r"\bUTC\b")]


def jargon(page: str) -> list[str]:
    return [f"{p.pattern}: {line}" for line in S.visible(page) for p in BANNED if p.search(line)]


# --- R8 item 1: jargon scan --------------------------------------------------------------------------------------------

def test_r8_1_no_research_jargon_on_manager_pages(make_wf):
    app, ra, rh = world(make_wf)
    for who, pages in manager_pages(app, ra, rh).items():
        for path, page in pages.items():
            assert jargon(page) == [], (who, path, jargon(page)[:6])
            assert "Not sent" not in page and "Couldn" not in page, (who, path)


def test_r8_1_scan_reads_the_visible_text_only():
    page = ('<header><details class="about-panel"><summary>Prototype · demo data</summary><p>BL-6 frozen v2</p></details></header>'
            '<p>Plain words</p><details class="tech-details"><summary>Technical details</summary><code>ep_id</code></details>'
            '<textarea name="description">stored UTC text</textarea><blockquote class="user-entered">nm</blockquote>')
    assert jargon(page) == [] and jargon("<p>pending_am</p>") and jargon("<p>(T23.21 a)</p>") and jargon("<p>09:42 UTC</p>")


# --- R8 item 2: the Prototype badge and the About panel -----------------------------------------------------------------

def test_r8_2_every_manager_page_has_the_panel_with_every_caveat_verbatim(make_wf):
    app, ra, rh = world(make_wf)
    texts = [BANNER, WF_BANNER, R.DEMO_DATA_NOTE, R.PRIVACY_NOTICE, R.ZERO_COUNT, app.store.banner(), DEMO_EST]
    for who, pages in manager_pages(app, ra, rh).items():
        for path, page in pages.items():
            panel = S.section(page, "about-panel")
            assert panel.startswith("<details") and " open" not in panel.split(">", 1)[0], (who, path)
            assert "Prototype · demo data" in S.text_in(panel) and "About this prototype" in S.text_in(panel), (who, path)
            assert panel in page.split("</header>", 1)[0], (who, path)  # the badge is in the header
            rest = S.text_in(S.without(page, "about-panel"))
            for t in texts:
                assert t in S.text_in(panel), (who, path, t)
                assert t not in rest, (who, path, t)


def test_r8_2_render_store_banner_is_in_the_panel(make_wf, monkeypatch):
    from rq1.workflow.render_demo import banner as render_banner
    app, ra, rh = world(make_wf)
    monkeypatch.setattr(app.store, "demo_manifest", lambda: {"source_path": "r0_render_detector_gd"})
    page = app.client("AM-1").text(f"/wf/report/{ra}")[1]
    text = render_banner("r0_render_detector_gd")
    assert text in S.text_in(S.section(page, "about-panel")) and text not in S.text_in(S.without(page, "about-panel"))
    assert jargon(page) == []


def test_r8_2_forms_show_the_short_privacy_hint(make_wf):
    app, ra, rh = world(make_wf)
    for path in ("/wf/file", f"/wf/report/{ra}/details"):
        assert "Use pseudonyms only — no real names." in S.visible(app.client("AM-1").text(path)[1])


# --- R8 item 3: forms post what they posted at dad3eae -------------------------------------------------------------------

def _same(old: dict, new: dict, name: str) -> bool:
    if old == new:
        return True
    if name == "occurred_at" and new["kind"] == "text" and old["default"] and new["default"]:  # Q4: site time in the box
        utc = display().local_to_utc(new["default"], TZ)
        return {**old, "default": None} == {**new, "default": None} and old["default"][:19] == utc
    return old == new


def test_r8_3_every_action_form_posts_the_same_fields_values_and_requiredness(make_wf):
    with S.deterministic_ids():
        app = make_wf("FX-14e", display_tz=TZ)
        new = S.run_world(app, when_text=_when())
    assert set(new["forms"]) == set(SNAP["forms"])
    for key, olds in SNAP["forms"].items():
        old = olds[0]
        assert all(o == old for o in olds), key  # dad3eae: one form per action and page
        news = new["forms"][key]
        assert news, key
        full = [f for f in news if set(f) == set(old) and all(_same(old[n], f[n], n) for n in old)]
        assert full, (key, "no form posts exactly the dad3eae fields", [sorted(f) for f in news])
        for f in news:  # any other form for the action (Add details) is a part of the old one, field for field
            assert set(f) <= set(old), (key, sorted(set(f) - set(old)))
            assert all(_same(old[n], f[n], n) for n in f), (key, [n for n in f if not _same(old[n], f[n], n)])


def test_r8_3_snapshot_is_the_dad3eae_ui():
    assert SNAP["source"]["ui_commit"] == "dad3eae" and SNAP["source"]["fixture"] == "FX-14e"
    approve = SNAP["forms"]["1-ai-pending_am:AM-1:am_approve"][0]
    assert approve["label"]["values"] == ["ct", "nm"] and approve["label"]["required"]
    assert approve["confidence"] == {"kind": "select", "values": ["1.0", "2.0", "3.0"], "required": False, "default": "3.0"}
    assert approve["group_resolution"]["values"] == ["cannot_tell", "one_interaction"] and approve["rationale"]["required"]


# --- R8 item 4: store and export identity --------------------------------------------------------------------------------

def _local(utc_text: str) -> str:
    """Hand calculation: 16 Nov 2026 is standard time in New York (UTC-5)."""
    return {"2026-11-16T09:30:00": "2026-11-16T04:30:00", "2026-11-16T10:15:00": "2026-11-16T05:15:00",
            "2026-11-16T10:16:00": "2026-11-16T05:16:00"}[utc_text]


def _when():
    """What the filing form's "when" box takes: UTC on the dad3eae form (labelled "(UTC)"), site time on the V-04 form (Q4)."""
    try:
        display()
    except ImportError:
        return lambda utc_text: utc_text
    return _local


def test_r8_4_same_decisions_give_the_same_log_and_byte_identical_exports(make_wf):
    with S.deterministic_ids():
        app = make_wf("FX-14e", display_tz=TZ)
        new = S.run_world(app, when_text=_when())
    assert new["log"] == SNAP["log"]
    for name, text in SNAP["exports"].items():
        assert new["exports"][name] == text, name


# --- R8 item 5: the whitelist (R4, Q2) ---------------------------------------------------------------------------------

def test_r8_5_whitelist_is_exactly_three_phrases():
    assert R.UI_PHRASES == ("Possible near miss", "Near miss", "Confirm as near miss")


def test_r8_5_each_phrase_passes_only_as_the_whole_text_of_an_element():
    for p in R.UI_PHRASES:
        assert R.lint_workflow(f"<p><span>{p}</span></p>") == [], p
        assert R.lint_workflow(f"<p>{p}</p>", html_page=False), p  # an export never takes it
        assert lint_json({"x": p}), p
        assert report_lint(p), p
    for bad in ("Possible near miss detected", "This was a near miss", "near misses this week", "AI · Possible near miss",
                "Type: Near miss", "confirmed as near miss"):
        assert R.lint_workflow(f"<p>{bad}</p>"), bad


def test_r8_5_chip_and_type_lines_pass_as_rendered(make_wf):
    D = display()
    chip = D.ai_chips("candidate near miss")
    assert S.visible(chip) == ["AI ·", "Possible near miss"] and R.lint_workflow(chip) == []
    for kind, value in (("near_miss", "Near miss"), ("incident", "Incident")):
        line = D.type_line(kind)
        assert S.visible(line) == ["Type:", value] and R.lint_workflow(line) == []
    app, ra, rh = world(make_wf)
    S.post_action(app.client("AM-1"), rh, "am_approve", {"label": "nm"})
    page = app.client("AM-1").text(f"/wf/report/{rh}")[1]
    lines = S.visible(S.section(page, "activity"))
    k = next(i for i, x in enumerate(lines) if "confirmed this report" in x)
    assert lines[k].endswith("AM-1 (Area manager) confirmed this report ·") and lines[k + 1:k + 3] == ["Type:", "Near miss"]
    assert R.lint_workflow(page, exempt=(app.store.banner(),)) == []


# --- R8 item 6: time zone (R5) -------------------------------------------------------------------------------------------

def test_r8_6_local_display():
    D = display()
    assert D.DEFAULT_TZ == TZ
    # 2 Dec 2026 02:42 UTC = 1 Dec 21:42 EST (UTC-5); 1 Dec 2026 is a Tuesday (1 Jan 2026 Thursday + 334 days).
    assert D.local_text("2026-12-02T02:42:00.000000Z", TZ) == "Tue 1 Dec, 9:42 PM"
    # 15 Jul 2026 13:30 UTC = 09:30 EDT (UTC-4); a Wednesday.
    assert D.local_text("2026-07-15T13:30:00.000000Z", TZ) == "Wed 15 Jul, 9:30 AM"


def test_r8_6_local_input_to_stored_utc():
    D = display()
    assert D.local_to_utc("2026-01-15T09:30", TZ) == "2026-01-15T14:30:00"  # standard time, UTC-5
    assert D.local_to_utc("2026-07-15T09:30:00", TZ) == "2026-07-15T13:30:00"  # daylight saving, UTC-4
    with pytest.raises(ContractError, match="twice"):
        D.local_to_utc("2026-11-01T01:30", TZ)  # clocks go back at 02:00 EDT on Sun 1 Nov 2026: 01:30 happens twice
    with pytest.raises(ContractError, match="doesn't exist"):
        D.local_to_utc("2026-03-08T02:30", TZ)  # clocks go forward at 02:00 EST on Sun 8 Mar 2026
    with pytest.raises(ContractError):
        D.local_to_utc("yesterday", TZ)


def test_r8_6_filing_form_stores_the_unchanged_utc_format(make_wf):
    app = make_wf("FX-14e", display_tz=TZ)
    w = app.client("W-1")
    for typed, stored in (("2026-01-15T09:30", "2026-01-15T14:30:00.000000Z"), ("2026-07-15T09:30", "2026-07-15T13:30:00.000000Z")):
        rid = S.file_report(w, {"kind": "near_miss", "area_id": app.area_id, "occurred_at": typed, "description": "x"})
        assert app.store.report(rid).fields["occurred_at"] == stored
    n = len(app.store.report_log.entries())
    status, page = w.text("/wf/file")
    form = next(f for f in S.forms(page) if f["action"] == "/wf/file")
    status, _, raw = w.request("POST", "/wf/file", S._encode(S.body_of(form, {"area_id": app.area_id, "occurred_at": "2026-11-01T01:30",
                                                                               "description": "x"})))
    assert status == 400 and b"twice" in raw and len(app.store.report_log.entries()) == n


def test_r8_6_server_option_display_tz():
    from rq1.review.__main__ import build_parser
    args = build_parser().parse_args(["serve", "--store", "x"])
    assert args.display_tz == TZ
    assert build_parser().parse_args(["serve", "--store", "x", "--display-tz", "Europe/London"]).display_tz == "Europe/London"


# --- R8 item 7: distance (R5, Owner change to 5.1.15) --------------------------------------------------------------------

def test_r8_7_distance_rounding_halves_round_down():
    D = display()
    # Hand calculation: nearest 0.5 m; an exact half rounds toward the smaller distance.
    cases = {0.0: "under 0.5 m (estimate)", 0.49: "under 0.5 m (estimate)", 0.5: "about 0.5 m (estimate)",
             0.74: "about 0.5 m (estimate)", 0.75: "about 0.5 m (estimate)", 0.76: "about 1 m (estimate)",
             1.23: "about 1 m (estimate)", 1.25: "about 1 m (estimate)", 1.26: "about 1.5 m (estimate)",
             1.3: "about 1.5 m (estimate)", 2.75: "about 2.5 m (estimate)", 3.0: "about 3 m (estimate)"}
    for value, text in cases.items():
        assert D.distance_text(value) == text, value


def test_r8_7_not_combined_and_not_available():
    D = display()
    member = {"ep_id": "ep_a", "camera_id": "c", "minclr_m": 1.0, "minclr_m_null_reason": None, "geometry_method": "full_camera",
              "calibration_tier": "t1", "clearance_sigma_m": None, "sigma_status": None, "q_state": None, "q_reasons": [],
              "prov_class": None, "s4_artifact_id": None}
    assert D.closest_distance(R.combined([member])) == "about 1 m (estimate)"
    assert D.closest_distance(R.combined([member, {**member, "ep_id": "ep_b", "geometry_method": "homography"}])) == "No single estimate"
    assert D.closest_distance(R.combined([{**member, "calibration_tier": None}])) == "No single estimate"
    assert D.closest_distance(R.combined([{**member, "minclr_m": None, "minclr_m_null_reason": "not_observable"}])) == "Not available"


def test_r8_7_alert_pages_show_the_estimate_and_never_a_camera_angle_hint(make_wf):
    for fixture, text in (("FX-14q", "under 0.5 m (estimate)"), ("FX-14e", "No single estimate")):
        app = make_wf(fixture, display_tz=TZ)
        rid = app.intake()[0]
        page = app.client("AM-1").text(f"/wf/report/{rid}")[1]
        facts = S.visible(S.section(page, "decision-panel"))
        assert "Closest distance" in facts and text in facts, (fixture, facts)
        assert "camera angle" not in page  # the store records no viewpoint: no hint (Owner, D-77 STEP 1)
        tech = S.text_in(S.section(page, "tech-details"))
        assert "0.40 m" in tech and (R.COMBINED_LABEL in tech or R.NOT_RECORDED in tech), fixture


# --- R8 item 8: navigation per role ----------------------------------------------------------------------------------------

NAV = {"AM-1": ["/wf/inbox", "/wf/file", "/wf"], "SM-1": ["/wf/queue", "/wf/all", "/wf/file"], "W-1": ["/wf/file", "/wf"],
       "OV-1": ["/wf", "/wf/file", "/wf/regulator"], "Owner": ["/home", "/wf/all", "/wf/file"]}
NAV_TEXT = {"AM-1": ["Alerts to review", "Report something", "My reports"],
            "SM-1": ["Rejected alerts to check", "All reports", "Report something"], "W-1": ["Report something", "My reports"],
            "OV-1": ["Home", "Report something", "Simulated regulator view"], "Owner": ["Admin", "All reports", "Report something"]}


def _nav(page: str) -> tuple[list[str], list[str]]:
    m = re.search(r'<nav class="nav">(.*?)</nav>', page, re.S)
    assert m, "app bar navigation missing"
    return re.findall(r'href="([^"]+)"', m.group(1)), S.visible(m.group(1))


def test_r8_8_routes_answer_as_before_for_every_role(make_wf):
    app, ra, rh = world(make_wf)
    for who in NAV:
        c = app.client(who)
        for route, status in SNAP["routes"][who].items():
            assert c.get(route)[0] == status, (who, route)


def test_r8_8_navigation_per_role(make_wf):
    app, ra, rh = world(make_wf)
    for who in NAV:
        hrefs, text = _nav(app.client(who).text("/wf/file")[1])
        assert hrefs == NAV[who] and text == NAV_TEXT[who], (who, hrefs, text)


def test_r8_8_alert_page_marks_the_persons_list_in_the_menu(make_wf):
    """An alert page belongs to the person's list (Alerts to review / Rejected alerts to check), not to "My reports"."""
    app = make_wf("FX-14e", display_tz=TZ)
    [rid] = app.intake()
    page = app.client("AM-1").text(f"/wf/report/{rid}")[1]
    nav = page[page.index('<nav class="nav">'):page.index("</nav>")]
    assert re.findall(r'<a href="([^"]+)" class="active"', nav) == ["/wf/inbox"]


def test_r8_8_sign_in_lands_on_the_role_page(make_wf):
    app, ra, rh = world(make_wf)
    for who, landing in (("AM-1", "/wf/inbox"), ("SM-1", "/wf/queue"), ("W-1", "/wf/file"), ("OV-1", "/wf")):
        status, headers, _ = app.client(who).get("/home")
        assert status == 303 and headers["Location"] == landing, who
    status, page = app.client("Owner").text("/home")
    assert status == 200 and "<h1>Admin</h1>" in page
    for href in ("/setup", "/batches", "/audit", "/statuslog", "/wf/setup", "/wf/indicators", "/wf/regulator"):
        assert f'href="{href}"' in page, href
    signin = app.client().text("/")[1]
    assert "Site Safety Review" in signin and "Prototype · demo data" in signin and "AM-1 · Area manager" in signin


def test_r8_8_header_names_the_person_and_role(make_wf):
    app, ra, rh = world(make_wf)
    head = app.client("SM-1").text("/wf/queue")[1].split("</header>", 1)[0]
    assert "SM-1" in S.visible(head) and "Safety manager" in S.visible(head) and "workflow:" not in head
    assert "Site Safety Review" in head and "RQ1 review" not in app.client("SM-1").text("/wf/queue")[1]


# --- R8 item 9: the flow ------------------------------------------------------------------------------------------------

def _loc(resp) -> str:
    status, headers, raw = resp
    assert status == 303, raw[:300]
    return headers["Location"]


def test_r8_9_confirm_add_details_next_reject_empty(make_wf):
    app, ra, rh = world(make_wf)
    am = app.client("AM-1")
    inbox = am.text("/wf/inbox")[1]
    assert "<h1>Alerts to review (2)</h1>" in inbox and inbox.index(f"/wf/report/{ra}") < inbox.index(f"/wf/report/{rh}")
    page = am.text(f"/wf/report/{ra}")[1]
    panel = S.section(page, "decision-panel")
    assert f'href="/wf/report/{ra}/details?then=confirm"' in panel  # Confirm opens step 1
    n = len(app.store.report_log.entries())
    nxt = re.search(r'<a [^>]*class="[^"]*next-alert[^"]*"[^>]*href="([^"]+)"|<a [^>]*href="([^"]+)"[^>]*class="[^"]*next-alert', page)
    assert nxt and (nxt.group(1) or nxt.group(2)) == f"/wf/report/{rh}"
    assert am.get(f"/wf/report/{rh}")[0] == 200 and len(app.store.report_log.entries()) == n  # Next alert decides nothing

    step1 = am.text(f"/wf/report/{ra}/details?then=confirm")[1]
    assert "Step 1 of 2" in S.text_in(step1) and "optional" in S.text_in(step1).lower()
    assert f'href="/wf/report/{ra}?step=confirm#confirm"' in step1 and "Skip for now" in S.visible(step1)
    [save] = S.action_forms([step1])["edit_fields"]
    loc = _loc(am.request("POST", save["action"], S._encode(S.body_of(save, {"action": "edit_fields", "notes": "AM note."}))))
    assert loc == f"/wf/report/{ra}?step=confirm#confirm" and app.store.report(ra).state == "pending_am"

    step2 = am.text(f"/wf/report/{ra}?step=confirm")[1]
    assert "Step 2 of 2" in S.text_in(step2)
    loc = _loc(S.post_action(am, ra, "am_approve", {"label": "nm", "group_resolution": "one_interaction", "rationale": "Seen."}))
    assert loc == f"/wf/report/{rh}" and app.store.report(ra).state == "recorded"

    loc = _loc(S.post_action(am, rh, "am_reject", {"reason": "cannot_tell_from_video"}))
    assert loc == "/wf/inbox"
    assert "No alerts waiting. You're all caught up." in S.visible(am.text("/wf/inbox")[1])

    sm = app.client("SM-1")
    assert "<h1>Rejected alerts to check (1)</h1>" in sm.text("/wf/queue")[1]
    assert "Rejected by AM-1: Can't tell from the video" in S.text_in(sm.text(f"/wf/report/{rh}")[1])
    loc = _loc(S.post_action(sm, rh, "sm_overturn", {"label": "nm", "note": "Seen on camera 1."}))
    assert loc == f"/wf/report/{rh}/details?then=next"
    [save] = S.action_forms([sm.text(loc)[1]])["edit_fields"]
    assert _loc(sm.request("POST", save["action"], S._encode(S.body_of(save, {"action": "edit_fields"})))) == "/wf/queue"
    assert "No rejected alerts to check. You're all caught up." in S.visible(sm.text("/wf/queue")[1])


def test_r8_9_uphold_goes_to_the_next_rejected_alert(make_wf):
    app, ra, rh = world(make_wf)
    am, sm = app.client("AM-1"), app.client("SM-1")
    for rid in (ra, rh):
        S.post_action(am, rid, "am_reject", {"reason": "not_hazardous"} | ({"rationale": "x"} if rid == ra else {}))
    assert _loc(S.post_action(sm, ra, "sm_uphold", {"note": "Agree."})) == f"/wf/report/{rh}"
    assert _loc(S.post_action(sm, rh, "sm_uphold", {"note": "Agree."})) == "/wf/queue"


# --- R8 item 10: video first ---------------------------------------------------------------------------------------------

def test_r8_10_video_first_one_player_three_clips_panel_beside(make_wf):
    app, ra, rh = world(make_wf)
    page = app.client("AM-1").text(f"/wf/report/{ra}")[1]
    main = page.split("</header>", 1)[1]
    assert main.count("<video") == 1
    before = main[:main.index("<video")]
    assert not re.search(r"<(form|table|details|blockquote)\b|notice", before), re.findall(r"<(form|table|details|blockquote)\b", before)
    assert len(S.visible(before)) <= 6, S.visible(before)  # the one-line title only: area · time · AI chip
    left, panel = S.section(page, "alert-left"), S.section(page, "decision-panel")
    assert "<video" in left and "decision-panel" not in left and panel and page.index(left) < page.index(panel)
    assert left.index("<video") < left.index("clip-switcher")
    switcher = S.section(left, "clip-switcher")
    assert len(re.findall(r'class="clip-tab\b', switcher)) == 3 and "Clip 1 · Camera" in S.text_in(switcher)
    assert "Confirm" in S.visible(panel) and "Reject" in S.visible(panel)
    head = S.visible(panel)
    assert head.index("Closest distance") < head.index("Confirm")  # facts, then the main decisions
    for cls in ("more-actions", "tech-details"):
        block = S.section(page, cls)
        assert block.startswith("<details") and " open" not in block.split(">", 1)[0], cls
    stripped, inner = panel, re.compile(r"<details\b(?:(?!<details\b).)*?</details>", re.S)
    while inner.search(stripped):
        stripped = inner.sub("", stripped)
    assert "<form" not in stripped and "<input" not in stripped  # every input of the panel is in a closed <details>


# --- R8 item 11: offline -----------------------------------------------------------------------------------------------

def test_r8_11_no_network_url_on_any_page(make_wf):
    from rq1.review import ui
    app, ra, rh = world(make_wf)
    pages = [p for d in manager_pages(app, ra, rh).values() for p in d.values()]
    pages += [app.client("Owner").text(p)[1] for p in ("/home", "/wf/all", "/wf/setup", "/wf/indicators", "/wf/regulator")]
    pages.append(app.client().text("/")[1])
    for page in pages + [ui.CSS]:
        assert "://" not in page and "@import" not in page and not re.search(r'(?:src|href|action)="//', page)
