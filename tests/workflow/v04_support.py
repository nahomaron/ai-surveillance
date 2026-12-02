"""D-77 (V-04 manager UX) test support: an HTML form parser, the visible-text extractor of the jargon scan, and one scripted
world that drives the workflow through the forms the pages offer (the old pages at dad3eae or the new ones).

The scripted world is used twice: by `research/workflow/v04_snapshot.py`, run once on the dad3eae UI to write
`fixtures/ui/v04_snapshot.json` (form specs, route statuses, the resulting log and exports), and by
`tests/workflow/test_v04_ux.py`, which runs it on the current UI and compares (R8 items 3, 4 and 8).

Determinism: every record ID comes from `rq1.review.store.human_id`, which calls `uuid.uuid7()`; `deterministic_ids`
replaces it with a counter for the duration of a run. The workflow clock is the fixture `Clock` (1.5 s per call).
"""
from __future__ import annotations

import contextlib
import html
import json
import re
import uuid
from html.parser import HTMLParser
from typing import Any, Callable, Iterator
from urllib.parse import urlsplit

ROLES_BY_PSEUDONYM = {"AM-1": "area_manager", "SM-1": "safety_manager", "W-1": "worker", "OV-1": "oversight", "Owner": "owner"}
ROUTES = ["/home", "/wf", "/wf/inbox", "/wf/queue", "/wf/file", "/wf/indicators", "/wf/regulator", "/wf/setup",
          "/setup", "/batches", "/audit", "/statuslog"]
AS_OF = "2026-12-31T00:00:00.000000Z"


@contextlib.contextmanager
def deterministic_ids() -> Iterator[None]:
    """uuid.uuid7 replaced by a counter with valid version-7 bits (test-only; restored on exit)."""
    real, n = uuid.uuid7, [0]

    def fake() -> uuid.UUID:
        n[0] += 1
        return uuid.UUID(f"01900000-0000-7000-8000-{n[0]:012x}")

    uuid.uuid7 = fake
    try:
        yield
    finally:
        uuid.uuid7 = real


# --- forms -----------------------------------------------------------------------------------------------------------

class _Forms(HTMLParser):
    """Every <form>: its action URL, method and named controls (unnamed controls are never posted and are ignored)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[dict[str, Any]] = []
        self.form: dict[str, Any] | None = None
        self.select: dict[str, Any] | None = None
        self.option: dict[str, Any] | None = None
        self.textarea: dict[str, Any] | None = None

    def _field(self, name: str, kind: str) -> dict[str, Any]:
        f = self.form["fields"].setdefault(name, {"kind": kind, "values": [], "required": False, "default": None})
        return f

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v if v is not None else "") for k, v in attrs}
        if tag == "form":
            self.form = {"action": a.get("action", ""), "method": a.get("method", "get").lower(), "fields": {}}
            self.forms.append(self.form)
            return
        if self.form is None:
            return
        name = a.get("name")
        if tag == "input" and name:
            kind = a.get("type", "text").lower()
            if kind in ("radio", "checkbox"):
                f = self._field(name, kind)
                f["values"].append(a.get("value", "on"))
                f["required"] = f["required"] or "required" in a
                if "checked" in a:
                    f["default"] = (f["default"] or []) + [a.get("value", "on")]
            else:
                f = self._field(name, "hidden" if kind == "hidden" else "text")
                f["default"] = a.get("value", "")
                f["required"] = "required" in a
                if kind == "hidden":
                    f["values"] = [a.get("value", "")]
        elif tag == "select" and name:
            self.select = self._field(name, "select-multiple" if "multiple" in a else "select")
            self.select["required"] = "required" in a
            self.select["_first"] = None
        elif tag == "option" and self.select is not None:
            self.option = {"value": a.get("value"), "text": "", "selected": "selected" in a}
        elif tag == "textarea" and name:
            self.textarea = self._field(name, "textarea")
            self.textarea["required"] = "required" in a
            self.textarea["default"] = ""

    def handle_data(self, data: str) -> None:
        if self.option is not None:
            self.option["text"] += data
        elif self.textarea is not None:
            self.textarea["default"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "option" and self.option is not None and self.select is not None:
            value = self.option["value"] if self.option["value"] is not None else self.option["text"].strip()
            self.select["values"].append(value)
            if self.select["_first"] is None:
                self.select["_first"] = value
            if self.option["selected"]:
                self.select["default"] = value
            self.option = None
        elif tag == "select" and self.select is not None:
            if self.select["default"] is None and self.select["kind"] == "select":
                self.select["default"] = self.select["_first"]
            self.select.pop("_first", None)
            self.select = None
        elif tag == "textarea":
            self.textarea = None
        elif tag == "form":
            self.form = None


def forms(page: str) -> list[dict[str, Any]]:
    p = _Forms()
    p.feed(page)
    return p.forms


def spec(form: dict[str, Any]) -> dict[str, Any]:
    """A form as compared by R8 item 3: per field, its kind, the sorted allowed values, required-ness and default."""
    out = {}
    for name, f in sorted(form["fields"].items()):
        default = sorted(f["default"]) if isinstance(f["default"], list) else f["default"]
        out[name] = {"kind": f["kind"], "values": sorted(f["values"]), "required": f["required"], "default": default}
    return out


def action_forms(pages: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Workflow action forms (posting to /wf/report/<id>/act) on the given pages, by their hidden action value."""
    out: dict[str, list[dict[str, Any]]] = {}
    for page in pages:
        for f in forms(page):
            if f["method"] == "post" and urlsplit(f["action"]).path.endswith("/act") and "action" in f["fields"]:
                out.setdefault(f["fields"]["action"]["values"][0], []).append(f)
    return out


def body_of(form: dict[str, Any], values: dict[str, Any]) -> list[tuple[str, str]]:
    """What a browser posts: every control's default (unchecked boxes and radios send nothing), overridden by `values`."""
    body: list[tuple[str, str]] = []
    for name, f in form["fields"].items():
        if name in values:
            v = values[name]
            body += [(name, x) for x in v] if isinstance(v, list) else [(name, v)]
        elif f["kind"] in ("radio", "checkbox", "select-multiple"):
            body += [(name, x) for x in (f["default"] or [])]
        elif f["default"] is not None:
            body.append((name, f["default"]))
    missing = set(values) - set(form["fields"])
    assert not missing, f"the form has no field {sorted(missing)}"
    return body


# --- visible text (jargon scan, R8 item 1) ----------------------------------------------------------------------------

_SKIP_CLASSES = {"about-panel", "tech-details", "user-entered"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class _Visible(HTMLParser):
    """Text a person reads, one line per element, without scripts, styles, textareas (stored text), the About panel,
    the Technical details block and user-entered blocks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.parts: list[str] = []

    def _skipping(self) -> bool:
        return any(s for _, s in self.stack)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _VOID:
            self.parts.append("\n")
            return
        classes = set((dict(attrs).get("class") or "").split())
        skip = tag in ("script", "style", "textarea") or bool(classes & _SKIP_CLASSES)
        self.stack.append((tag, skip))
        self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        for k in range(len(self.stack) - 1, -1, -1):
            if self.stack[k][0] == tag:
                del self.stack[k:]
                break
        self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skipping():
            self.parts.append(data)


def visible(page: str) -> list[str]:
    p = _Visible()
    p.feed(page)
    return [line.strip() for line in "".join(p.parts).splitlines() if line.strip()]


def section(page: str, cls: str) -> str:
    """The outer HTML of the first element whose class list holds `cls` (balanced on its own tag name)."""
    m = re.search(r'<(\w+)[^>]*\bclass="[^"]*\b' + re.escape(cls) + r'\b[^"]*"', page)
    if not m:
        return ""
    tag, start, depth = m.group(1), m.start(), 0
    for t in re.finditer(rf"<(/?){tag}\b[^>]*>", page[start:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return page[start:start + t.end()]
    return page[start:]


def without(page: str, cls: str) -> str:
    s = section(page, cls)
    return page.replace(s, "") if s else page


def text_in(fragment: str) -> str:
    """Visible text of a fragment with entities decoded and whitespace collapsed (for verbatim checks)."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


# --- the scripted world (R8 items 3, 4, 8) ----------------------------------------------------------------------------

def report_pages(client, rid: str) -> list[str]:
    """Every page that may carry an action form for one report: the alert page first (it records the first display, as
    at dad3eae), then the confirm step and Add details (absent at dad3eae: 404 pages carry no form)."""
    pages = []
    for path in (f"/wf/report/{rid}", f"/wf/report/{rid}?step=confirm", f"/wf/report/{rid}/details"):
        status, page = client.text(path)
        if status == 200:
            pages.append(page)
    return pages


def post_action(client, rid: str, action: str, values: dict[str, Any]) -> tuple[int, dict, bytes]:
    """Post one action through a form the UI offers: the first form for the action that has every field in `values`."""
    found = action_forms(list(reversed(report_pages(client, rid)))).get(action, [])  # Add details and the confirm step first
    form = next((f for f in found if set(values) <= set(f["fields"])), None)
    assert form is not None, f"no {action} form with fields {sorted(values)}"
    return client.request("POST", form["action"], _encode(body_of(form, {"action": action, **values})))


def file_report(client, values: dict[str, Any]) -> str:
    status, page = client.text("/wf/file")
    assert status == 200
    form = next(f for f in forms(page) if f["action"] == "/wf/file")
    status, headers, raw = client.request("POST", "/wf/file", _encode(body_of(form, values)))
    assert status == 303, raw
    return headers["Location"].rsplit("/", 1)[1]


def _encode(body: list[tuple[str, str]]) -> str:
    from urllib.parse import urlencode
    return urlencode(body)


def run_world(app, when_text: Callable[[str], str]) -> dict[str, Any]:
    """The scripted decisions. `when_text(utc_seconds)` gives what the person types in the "when" box of the filing form:
    the UTC text itself on the dad3eae form, the site-local text on the V-04 form (Q4). Returns the form specs met on the
    way, the route statuses, the normalised report log and the four exports."""
    out: dict[str, Any] = {"forms": {}, "routes": {}}
    c = {p: app.client(p) for p in ("AM-1", "SM-1", "W-1", "OV-1", "Owner")}
    for p, cl in c.items():
        out["routes"][p] = {r: cl.get(r)[0] for r in ROUTES}

    def snap(tag: str, who: str, rid: str) -> None:  # the pages are always fetched, so every run reads the clock alike
        assert not any(k.startswith(f"{tag}:{who}:") for k in out["forms"]), tag
        for action, fs in sorted(action_forms(report_pages(c[who], rid)).items()):
            out["forms"][f"{tag}:{who}:{action}"] = [spec(f) for f in fs]

    def act(who: str, rid: str, action: str, **values: Any) -> None:
        status, _, raw = post_action(c[who], rid, action, values)
        assert status == 303, (action, raw[:400])

    [ra] = app.intake()  # one AI report, three members (FX-14e)
    base = app.calendar.strftime("%Y-%m-%dT")
    status, page = c["W-1"].text("/wf/file")
    out["forms"]["file:W-1"] = [spec(f) for f in forms(page) if f["action"] == "/wf/file"]
    rh = file_report(c["W-1"], {"kind": "near_miss", "area_id": app.area_id, "occurred_at": when_text(base + "09:30:00"),
                                "description": "Forklift passed close to W-2 at the rack end."})
    rc = file_report(c["W-1"], {"kind": "incident", "area_id": app.area_id, "occurred_at": when_text(base + "10:15:00"),
                                "description": "W-3 struck by a pallet edge.", "what_happened": "Pallet edge hit the shin."})
    rd = file_report(c["W-1"], {"kind": "incident", "area_id": app.area_id, "occurred_at": when_text(base + "10:16:00"),
                                "description": "Same pallet event, second report."})

    snap("1-ai-pending_am", "AM-1", ra)
    snap("1-human-pending_am", "AM-1", rh)
    act("AM-1", ra, "edit_fields", description="Edited by AM-1 before deciding.", people_involved="W-4, W-5",
        contributing_factors=["speed", "blind corner"], immediate_action="Stopped traffic.")
    act("AM-1", ra, "am_reject", reason="cannot_tell_from_video", rationale="The closest moment is out of view.")
    act("AM-1", rh, "am_reject", reason="not_hazardous",  # a person's report: no rationale box (dad3eae)
        camera_observability="observable", observability_cameras=[app.store.areas()[app.area_id]["camera_ids"][0]])
    act("AM-1", rc, "am_approve", label="ct")  # a person's report: no confidence box (dad3eae)
    act("AM-1", rd, "am_duplicate", duplicate_of=rc)

    snap("2-ai-pending_sm", "SM-1", ra)
    snap("2-human-pending_sm", "SM-1", rh)
    snap("2-incident-recorded", "SM-1", rc)
    act("SM-1", ra, "sm_overturn", label="nm", group_resolution="cannot_tell", note="All three views show the approach.")
    act("SM-1", ra, "edit_fields", corrective_action="Mirror at the rack end.", notes="Added by SM-1 after overturn.")
    act("SM-1", rh, "sm_uphold", note="Agree: not hazardous.")
    act("SM-1", rc, "set_recordability", recordable="yes", criteria=["days_away"], days_days_away="3", note="Three days away.")
    snap("3-incident-recordable", "SM-1", rc)
    snap("3-human-closed_rejected", "SM-1", rh)
    act("SM-1", rd, "sm_reopen", note="Check whether this is a separate event.")
    snap("3-dup-reopened", "SM-1", rd)
    act("SM-1", rd, "sm_confirm_duplicate", note="Same event as the first report.")
    act("SM-1", ra, "sm_reclassify", reason="Second look: unclear.", label="ud", note="Closed as unclear.")
    act("SM-1", rc, "sm_note", note="Follow-up booked.")
    status, _, raw = c["Owner"].post("/wf/setup/hours", {"est_id": app.est_id, "period": app.period, "hours_worked": "2000"})
    assert status == 303, raw

    out["log"] = [normalised(e) for e in app.store.report_log.entries()]
    q = f"?est={app.est_id}&period={app.period}&as_of={AS_OF}"
    exports = {"301.json": f"/wf/report/{rc}/301.json", "301.csv": f"/wf/report/{rc}/301.csv",
               "regulator.json": f"/wf/regulator.json{q}", "regulator.csv": f"/wf/regulator.csv{q}"}
    out["exports"] = {}
    for name, path in exports.items():
        status, _, raw = c["Owner"].get(path)
        assert status == 200, (name, raw[:300])
        out["exports"][name] = raw.decode("utf-8")
    out["reports"] = {"ra": ra, "rh": rh, "rc": rc, "rd": rd}
    return out


def normalised(entry: dict[str, Any]) -> dict[str, Any]:
    """A report-log entry without its entry ID, timestamps and hashes (R8 item 4)."""
    return {k: v for k, v in sorted(entry.items()) if k not in ("entry_id", "record_hash", "prev_hash") and not k.endswith("_utc")}


def dumps(value: Any) -> str:
    return json.dumps(value, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
