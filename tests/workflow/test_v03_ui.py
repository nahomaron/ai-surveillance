"""V-03 presentation layer (rq1.review.ui): the app-bar links each profile sees open for that profile, the stylesheet and icons
carry no network URL, and the research banner and wording rules still hold on the restyled pages."""
from __future__ import annotations

import re

from rq1.review import ui
from rq1.review.server import BANNER
from rq1.workflow import rules as R


def _nav(page: str) -> list[str]:
    m = re.search(r'<nav class="nav">(.*?)</nav>', page, re.S)
    assert m, "app bar navigation missing"
    return re.findall(r'href="([^"]+)"', m.group(1))


def test_every_app_bar_link_opens_for_its_profile(make_wf):
    app = make_wf("FX-14c")
    app.intake()
    # D-77 R6 (O1): managers' pages only; Indicators, setup and the regulator view moved to the Owner's Admin page
    expected = {"AM-1": {"/wf/inbox", "/wf/file", "/wf"},
                "SM-1": {"/wf/queue", "/wf/all", "/wf/file"},
                "OV-1": {"/wf", "/wf/file", "/wf/regulator"},
                "W-1": {"/wf", "/wf/file"},
                "Owner": {"/home", "/wf/all", "/wf/file"}}
    for who, hrefs in expected.items():
        c = app.client(who)
        status, page = c.text("/wf")
        assert status == 200 and BANNER in page, who
        assert set(_nav(page)) == hrefs, (who, _nav(page))
        for href in hrefs:
            assert c.get(href)[0] in (200, 303), (who, href)


def test_restyled_pages_keep_banner_and_wording(make_wf):
    app = make_wf("FX-14c")
    [rid] = app.intake()
    page = app.client("AM-1").text(f"/wf/report/{rid}")[1]
    assert BANNER in page and 'class="report-side"' in page
    assert R.lint_workflow(page, exempt=(R.source_banner(app.store.source_quality()),)) == []
    assert "<form" not in page.split("</header>", 1)[0].split('<header', 1)[0]  # no form before the app bar


def test_stylesheet_and_icons_carry_no_network_url():
    assert "://" not in ui.CSS and "@import" not in ui.CSS and "url(" not in ui.CSS
    for name in ui._PATHS:
        assert "://" not in ui.icon(name)
