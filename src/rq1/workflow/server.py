"""T23 workflow pages (contract E-1.2.22; D-48, with T23.16-T23.27, E-1.2.23; D-49), served by the V-02 application: one
server, one sign-in. Every page carries the T23.27 (f) statement; pages that show AI alerts and the regulator view carry the
T23.26 source banner; user-entered text is shown in "entered by" blocks (T23.22).

D-77 (V-04, presentation only): manager pages show plain words; every research caveat above is kept word for word in the
header's "About this prototype" panel (R2), and internal names, IDs, UTC times and the raw log sit in a collapsed
"Technical details" block (R7). Every form posts the same field names, values and required-ness as at dad3eae; Confirm,
Add details and Next alert use only the existing actions (R0). Stored values, logs and exports are unchanged.

`WorkflowHandler` extends the V-02 `Handler` with the /wf pages. Every workflow page and export passes
`rules.lint_workflow` before it is sent (T23.12); a page that fails is not sent (HTTP 500). 127.0.0.1 only; no network URL.
"""
from __future__ import annotations

import csv
import io
import json
import re
import secrets
from datetime import datetime
from http import HTTPStatus
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

from rq1.review import ui
from rq1.review.server import BANNER, HOST, Handler, ReviewServer, esc
from rq1.schema.errors import ContractError
from rq1.workflow import display as D
from rq1.workflow import rules as R
from rq1.workflow.render_demo import banner as render_banner
from rq1.workflow.render_demo import outlines as render_outlines
from rq1.workflow.store import OWNER, SYSTEM, WorkflowStore

WF_BANNER = "Reporting workflow (research prototype). Manager decisions are records of what managers decided, not references."
RID = r"(rpt_[0-9a-f-]+)"
DEMO_EST_NOTE = f"Demo establishment: {R.DEMO_NOTE}; every incident field is fictional."
PRIVACY_HINT = "Use pseudonyms only — no real names."
WAITING_NOTE = "Time waiting is counted in real time."  # CR-030.4, in plain words

# D-77: the workflow player. One <video>; the clip switcher swaps the clip in place (no reload, no scroll jump). Each clip
# keeps its own AI boxes. Without JavaScript the switcher's links reload the page with ?member=k, as at dad3eae.
WF_PLAYER_JS = """
(function(){
const v=document.getElementById('clip'), c=document.getElementById('overlay');
const clips=JSON.parse(document.getElementById('clips').textContent);
const bar=document.getElementById('seek'), t=document.getElementById('t'), play=document.getElementById('play');
let s=0, e=0, fps=25, outlines=[];
function load(k, first){ const x=clips[k]; s=x.start_s; e=x.end_s; fps=x.fps; outlines=x.outlines;
  bar.min=0; bar.max=(e-s).toFixed(3); bar.step=(1/fps).toFixed(4);
  if(!first){ v.pause(); v.src=x.clip; }
  document.querySelectorAll('.clip-tab').forEach(a=>a.classList.toggle('active', +a.dataset.k===k)); }
load(+v.dataset.k, true);
function clamp(){ if(v.currentTime<s) v.currentTime=s; if(v.currentTime>=e){ v.pause(); v.currentTime=e; } }
v.addEventListener('loadedmetadata',()=>{ v.currentTime=s; c.width=v.videoWidth; c.height=v.videoHeight; });
v.addEventListener('timeupdate',()=>{ clamp(); bar.value=(v.currentTime-s).toFixed(3); t.textContent=(v.currentTime-s).toFixed(2)+' s / '+(e-s).toFixed(2)+' s'; });
v.addEventListener('seeking',clamp);
play.onclick=()=>{ if(v.paused){ if(v.currentTime>=e) v.currentTime=s; v.play(); } else v.pause(); };
document.getElementById('restart').onclick=()=>{ v.currentTime=s; };
document.getElementById('back').onclick=()=>{ v.pause(); v.currentTime=Math.max(s, v.currentTime-1/fps); };
document.getElementById('fwd').onclick=()=>{ v.pause(); v.currentTime=Math.min(e, v.currentTime+1/fps); };
bar.oninput=()=>{ v.currentTime=s+(+bar.value); };
document.getElementById('rate').onchange=(ev)=>{ v.playbackRate=+ev.target.value; };
document.querySelectorAll('.clip-tab').forEach(a=>a.addEventListener('click',ev=>{ ev.preventDefault();
  load(+a.dataset.k, false); history.replaceState(null,'','?member='+a.dataset.k); }));
let mt=null; const rvfc=('requestVideoFrameCallback' in HTMLVideoElement.prototype);
if(rvfc){ const cb=(now,meta)=>{ mt=meta.mediaTime; v.requestVideoFrameCallback(cb); }; v.requestVideoFrameCallback(cb); }
const tog=document.getElementById('showboxes'), note=document.getElementById('approx');
if(note && !rvfc) note.hidden=false;
function draw(){ const g=c.getContext('2d'); g.clearRect(0,0,c.width,c.height); g.lineWidth=4;
  const now=(mt===null||v.seeking)?v.currentTime:mt;
  if(!tog || tog.checked){ for(const o of outlines){ let best=null, d=0.5/fps;
    for(const b of o.boxes){ const x=Math.abs(b[0]-now); if(x<=d){ best=b; d=x; } }
    if(best){ g.strokeStyle=o.colour; g.strokeRect(best[1],best[2],best[3]-best[1],best[4]-best[2]);
      if(o.label){ g.font='bold 18px sans-serif'; g.fillStyle=o.colour; g.fillText(o.label,best[1],Math.max(18,best[2]-6)); } } } }
  requestAnimationFrame(draw); }
requestAnimationFrame(draw);
})();
"""

# D-77 R6: the "If incident" fields show only for Type = Incident; without JavaScript they stay visible.
INCIDENT_TOGGLE_JS = """
(function(){ const k=document.getElementById('kind'), box=document.getElementById('incident-fields');
if(!k||!box) return; const f=()=>{ box.hidden = k.value!=='incident'; }; k.addEventListener('change',f); f(); })();
"""


def _q(handler: Handler) -> dict[str, str]:
    return {k: v[-1] for k, v in parse_qs(urlsplit(handler.path).query).items()}


def _multi(body: str) -> dict[str, Any]:
    """A form with repeated keys kept as lists (checkboxes)."""
    out: dict[str, Any] = {}
    for k, v in parse_qs(body, keep_blank_values=True).items():
        out[k] = v if len(v) > 1 or k in ("roles", "area_ids", "contributing_factors", "criteria", "observability_cameras") else v[-1]
    return out


def _plain(error: ContractError) -> str:
    return str(error).split(": ", 1)[-1]


SKIP_KEYS = set(R.USER_TEXT) | {"note", "rationale"}  # T23.22: user-entered values are not linted


def lint_json(value: Any, exempt: tuple[str, ...] = ()) -> list[str]:
    """Wording check of an export: every string value except user-entered fields (keys are field names, not printed text)."""
    issues: list[str] = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in SKIP_KEYS:
                issues += lint_json(v, exempt)
    elif isinstance(value, list):
        for v in value:
            issues += lint_json(v, exempt)
    elif isinstance(value, str):
        issues += R.lint_workflow(value, html_page=False, exempt=exempt)
    return issues


def _p(label: str, control: str, hint: str = "") -> str:
    return f'<p><label class="lbl">{esc(label)}{control}</label>{f"<span class=hint>{esc(hint)}</span>" if hint else ""}</p>'


class WorkflowHandler(Handler):
    server: "WorkflowServer"

    ROUTES_GET = Handler.ROUTES_GET + [
        (r"/wf", "wf_home"), (r"/wf/inbox", "wf_inbox"), (r"/wf/queue", "wf_queue"), (r"/wf/all", "wf_all"), (r"/wf/file", "wf_file_form"),
        (rf"/wf/report/{RID}", "wf_report"), (rf"/wf/report/{RID}/details", "wf_details"), (rf"/wf/report/{RID}/301\.json", "wf_301_json"),
        (rf"/wf/report/{RID}/301\.csv", "wf_301_csv"), (r"/wf/indicators", "wf_indicators"),
        (r"/wf/regulator", "wf_regulator"), (r"/wf/regulator\.json", "wf_regulator_json"),
        (r"/wf/regulator\.csv", "wf_regulator_csv"), (r"/wf/setup", "wf_setup"), (r"/wf/clip/([A-Za-z0-9_-]+)", "wf_clip"),
    ]
    ROUTES_POST = Handler.ROUTES_POST + [
        (r"/wf/file", "wf_file_post"), (rf"/wf/report/{RID}/act", "wf_act"), (r"/wf/setup/([a-z]+)", "wf_setup_post"),
    ]

    @property
    def wstore(self) -> WorkflowStore:
        return self.server.store  # type: ignore[return-value]

    @property
    def tz(self) -> str:
        return self.server.display_tz

    # --- plumbing ----------------------------------------------------------------------------------------------------

    def _wf_roles(self, who: dict[str, Any] | None) -> set[str] | None:
        """The workflow roles of a signed-in profile; None for a V-02 review profile (reviewer, adjudicator)."""
        if who is None:
            return None
        if who["profile_id"] == OWNER:
            return {"owner"}
        u = self.wstore.users().get(who["profile_id"])
        return set(u["roles"]) if u else None

    def nav(self, who: dict[str, Any] | None) -> list[tuple[str, str, str]]:
        """D-77 R6: the pages each role uses. Pages that leave the navigation keep their routes and access rules."""
        roles = self._wf_roles(who)
        if roles is None:
            return super().nav(who)
        if "owner" in roles:
            return [("/home", "Admin", "settings"), ("/wf/all", "All reports", "queue"), ("/wf/file", "Report something", "file")]
        items: list[tuple[str, str, str]] = []
        if "area_manager" in roles:
            items.append(("/wf/inbox", "Alerts to review", "inbox"))
        if "safety_manager" in roles:
            items += [("/wf/queue", "Rejected alerts to check", "queue"), ("/wf/all", "All reports", "layers")]
        if "oversight" in roles and not roles & {"area_manager", "safety_manager", "worker"}:
            items.append(("/wf", "Home", "home"))
        items.append(("/wf/file", "Report something", "file"))
        if "oversight" in roles:
            items.append(("/wf/regulator", "Simulated regulator view", "eye"))
        if roles & {"area_manager", "worker"}:
            items.append(("/wf", "My reports", "audit"))
        return items

    def _about(self, who: dict[str, Any] | None) -> str | None:
        """D-77 R2: the About panel, every caveat word for word. Sign-in shows the review banner only (a reviewer may see
        it before signing in, T23.25 c); review profiles keep the V-03 banner strip and no panel."""
        if who is None:
            return ui.about_panel([f"<p>{esc(BANNER)}</p>"])
        if self._wf_roles(who) is None:
            return None
        store = self.wstore
        texts = [f"<p>{esc(BANNER)}</p>", f"<p>{esc(WF_BANNER)}</p>"]
        mode = render_banner((store.demo_manifest() or {}).get("source_path"))
        if mode:
            texts.append(f'<div class="source-banner"><p><strong>{esc(mode)}</strong></p></div>')
        texts += [store.banner_block(), f"<p>{esc(R.DEMO_DATA_NOTE)}</p>", f"<p>{esc(R.ZERO_COUNT)}</p>",
                  f"<p>{esc(R.PRIVACY_NOTICE)}</p>"]
        if any(e["demo"] for e in store.establishments().values()):
            texts.append(f"<p>{esc(DEMO_EST_NOTE)}</p>")
        texts.append(f"<p>{esc(WAITING_NOTE)}</p>")
        return ui.about_panel(texts)

    def _role_label(self, who: dict[str, Any] | None) -> str | None:
        roles = self._wf_roles(who)
        if who is None:
            return None
        if roles is None:
            return D.ROLE_TEXT.get(who["role"], who["role"])
        return ", ".join(D.ROLE_TEXT[r] for r in R.ROLES if r in roles)

    def page(self, title: str, body: str, who: dict[str, Any] | None = None, heading: str | None = None) -> str:
        nav, current = (self.nav(who) if who else None), urlsplit(self.path).path
        if nav and current.startswith("/wf/report/"):  # an alert page belongs to the person's list, not to "My reports"
            hrefs = [h for h, _, _ in nav]
            current = next((h for h in ("/wf/inbox", "/wf/queue", "/wf/all") if h in hrefs), "")
        return ui.shell(title, body, BANNER, who, nav, current,
                        about=self._about(who), role_label=self._role_label(who), heading=heading)

    def fail(self, status: int, message: str, who: dict[str, str] | None = None) -> None:
        """D-77 Q6: a plain message; a coded store message goes to Technical details as it is."""
        tech = ""
        if re.match(r"ERR-[A-Z-]+: ", message):
            tech = (f'<details class="tech-details"><summary>Technical details</summary><p><code>{esc(message)}</code></p></details>')
            message = "This couldn't be done. The alert may have changed since you opened it."
        elif message == "This page is not available to this profile.":
            message = "This page isn't available to your account."
        body = f'<div class="card err"><p>{esc(message)}</p><p><a href="javascript:history.back()">Back</a></p>{tech}</div>'
        self.send(self.page("Couldn't do that", body, who), status)

    def wsend(self, title: str, body: str, who: dict[str, Any], alerts: bool = True, heading: str | None = None,
              admin: bool = False) -> None:
        """Send a workflow page after the wording check. Admin pages (indicators, regulator view, setup) keep their V-03
        notices inline as well (D-77: admin pages may keep their banners); manager pages carry them in the About panel."""
        if admin:
            mode = render_banner(((self.wstore.demo_manifest() or {}).get("source_path")))
            top = '<div class="notices">'
            if mode:
                top += f'<div class="notice notice-source">{ui.icon("film")}<div class="source-banner"><strong>{esc(mode)}</strong></div></div>'
            top += (f'<div class="notice notice-workflow">{ui.icon("info")}<div><p><strong>{esc(WF_BANNER)}</strong></p>'
                    f'<p class="muted">{esc(R.DEMO_DATA_NOTE)}</p></div></div>')
            if alerts:
                top += f'<div class="notice notice-alerts">{ui.icon("alert")}{self.wstore.banner_block()}</div>'
            body = top + '</div>' + body
        html_text = self.page(title, body, who, heading)
        issues = R.lint_workflow(html_text)
        if issues:
            return self.send(self.page("Not sent", f'<div class="card err"><p>Wording rule (T23.12): {esc("; ".join(issues))}</p></div>', who),
                             HTTPStatus.INTERNAL_SERVER_ERROR)
        self.send(html_text)

    def wexport(self, data: Any, ctype: str, text: str | None = None, lint_text: str | None = None) -> None:
        exempt = (self.wstore.banner(),)
        issues = lint_json(data, exempt) if text is None else R.lint_workflow(lint_text if lint_text is not None else text,
                                                                           html_page=False, exempt=exempt)
        if issues:
            return self.send("wording rule (T23.12): " + "; ".join(issues), HTTPStatus.INTERNAL_SERVER_ERROR, "text/plain; charset=utf-8")
        body = text if text is not None else json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False)
        self.send(body, ctype=ctype)

    def wneed(self, *roles: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
        """Signed in as a workflow user (or the Owner) holding one of `roles` (any role if none given)."""
        who = self.who()
        if who is None:
            self.redirect("/")
            return None
        try:
            user = self.wstore.actor(who)
        except ContractError as error:
            self.fail(HTTPStatus.FORBIDDEN, str(error), who)
            return None
        if roles and not set(roles) & set(user["roles"]):
            self.fail(HTTPStatus.FORBIDDEN, "This page is not available to this profile.", who)
            return None
        return who, user

    def _people(self) -> dict[str, str]:
        out = {u["user_id"]: u["pseudonym"] for u in self.wstore.users().values()}
        out.update({OWNER: "Owner", SYSTEM: "system"})
        return out

    # --- sign-in and landing (D-77 R6) ----------------------------------------------------------------------------------

    def get_index(self) -> None:
        if self.who():
            return self.redirect("/home")
        profiles = self.wstore.profiles()
        if not profiles:
            return super().get_index()
        users = self.wstore.users()
        opts = "".join(f'<option value="{esc(p["profile_id"])}">'
                       f'{esc(D.person(p["pseudonym"], users[p["profile_id"]]["roles"] if p["profile_id"] in users else p["role"]))}</option>'
                       for p in profiles)
        body = (f'<form class="card" method="post" action="/login"><p><label>Name <select name="profile">{opts}</select></label></p>'
                f'<p><label>Passphrase <input type="password" name="passphrase" required autofocus></label></p><p><button>Sign in</button></p>'
                f'<p class="muted">Sign-in separates the sessions of people who share this computer. It is not a security boundary.</p></form>')
        self.send(self.page("Sign in", body))

    def get_home(self) -> None:
        who = self.who()
        roles = self._wf_roles(who)
        if roles is None:
            return super().get_home()
        if "owner" not in roles:
            for role, where in (("area_manager", "/wf/inbox"), ("safety_manager", "/wf/queue"), ("worker", "/wf/file")):
                if role in roles:
                    return self.redirect(where)
            return self.redirect("/wf")
        body = (f'<h2 class="section-title">{ui.icon("layers")}Reporting</h2>'
                + ui.tiles([("/wf/all", "All reports", "queue"), ("/wf/setup", "Workflow setup", "settings"),
                            ("/wf/indicators", "Indicators and flags", "chart"), ("/wf/regulator", "Simulated regulator view", "eye")])
                + f'<h2 class="section-title">{ui.icon("review")}Reference review</h2>'
                + ui.tiles([("/setup", "Annotators (setup)", "users"), ("/batches", "Batches", "batch"), ("/audit", "Audit trail", "audit"),
                            ("/statuslog", "Status log check", "chain")]))
        self.send(self.page("Admin", body, who))

    # --- lists (D-77 R6) ------------------------------------------------------------------------------------------------

    def _when(self, r: R.Report) -> str:
        at = r.fields.get("occurred_at")
        return D.local_text(at, self.tz) if at else "Time not given"

    def _what(self, r: R.Report) -> str:
        if r.origin == "ai":
            return D.ai_chips(r.fields.get("ai_label", ""))
        return D.human_chip() + " " + D.type_line(r.fields.get("kind", ""))

    def _rejected_by(self, r: R.Report, people: dict[str, str]) -> str:
        rej = [e for e in r.entries if e["action"] == "am_reject"]
        if not rej:
            return ""
        e = rej[-1]
        return f'Rejected by {people.get(e["actor_user_id"], e["actor_user_id"])}: {D.REJECT_TEXT.get(e["reason"] or "", e["reason"] or "")}'

    def _waiting_queue(self, user: dict[str, Any], level: str) -> list[R.Report]:
        """Items waiting for this person, oldest first: an area manager's pending_am items in their areas, or a safety
        manager's pending_sm items in their establishment (the same sets as the dad3eae inbox and queue)."""
        if level == "am":
            rs = [r for r in self.wstore.reports() if r.state == "pending_am" and r.fields.get("area_id") in user["area_ids"]]
        else:
            rs = [r for r in self.wstore.reports() if r.state == "pending_sm" and r.fields.get("est_id") == user.get("est_id")]
        return sorted(rs, key=lambda r: (r.fields.get("occurred_at", ""), r.report_id))

    def _level(self, user: dict[str, Any], r: R.Report) -> str | None:
        if r.state == "pending_am" and "area_manager" in user["roles"] and r.fields.get("area_id") in user["area_ids"]:
            return "am"
        if r.state == "pending_sm" and "safety_manager" in user["roles"] and r.fields.get("est_id") == user.get("est_id"):
            return "sm"
        return None

    def _next_url(self, user: dict[str, Any], level: str, current: str | None = None) -> str:
        """The next waiting item after `current` in the queue (wrapping round), or the queue page when none is left."""
        queue = [r.report_id for r in self._waiting_queue(user, level)]
        if current in queue:
            k = queue.index(current)
            queue = queue[k + 1:] + queue[:k]
        return f"/wf/report/{queue[0]}" if queue else ("/wf/inbox" if level == "am" else "/wf/queue")

    def _qtable(self, reports: list[R.Report], rejected: bool = False) -> str:
        areas, people = self.wstore.areas(), self._people()
        now = self.wstore.clock() if any(r.state in R.PENDING for r in reports) else None
        rows = []
        for r in reports:
            href = f"/wf/report/{r.report_id}"
            cell = lambda inner: f'<td><a class="row-a" href="{href}">{inner}</a></td>'
            video = (f'{len(r.members)} view{"s" if len(r.members) != 1 else ""}' if r.origin == "ai" else "—")
            waited = (D.waiting_text((now - R.parse_utc(r.entered_state_at())).total_seconds()) if now and r.state in R.PENDING else "—")
            rows.append("<tr>" + cell(esc(areas[r.fields["area_id"]]["name"])) + cell(esc(self._when(r))) + cell(self._what(r))
                        + cell(esc(video)) + cell(esc(waited)) + cell(D.state_pill(r.state))
                        + (cell(esc(self._rejected_by(r, people))) if rejected else "") + "</tr>")
        head = ("<tr><th>Area</th><th>When</th><th>What</th><th>Video</th><th>Waiting</th><th>Status</th>"
                + ("<th>Rejected by</th>" if rejected else "") + "</tr>")
        return f'<table class="queue">{head}{"".join(rows)}</table>'

    def _list(self, reports: list[R.Report], empty: str, rejected: bool = False) -> str:
        if not reports:
            return f'<div class="card"><p class="empty-state">{esc(empty)}</p></div>'
        return f'<div class="card">{self._qtable(reports, rejected)}</div>'

    def wf_home(self) -> None:
        got = self.wneed()
        if not got:
            return
        who, user = got
        mine = sorted((r for r in self.wstore.reports() if r.entries and r.entries[0]["actor_user_id"] == user["user_id"]),
                      key=lambda r: (r.fields.get("occurred_at", ""), r.report_id))
        body = (f'<h2 class="section-title">{ui.icon("file")}Reports you filed</h2>'
                + (self._list(mine, "") if mine else '<div class="card"><p class="empty-state">You haven\'t reported anything yet.</p>'
                   '<p style="text-align:center"><a class="btn" href="/wf/file">Report something</a></p></div>'))
        roles = set(user["roles"])
        self.wsend("Home" if "oversight" in roles and not roles & {"area_manager", "worker"} else "My reports", body, who)

    def wf_inbox(self) -> None:
        got = self.wneed("area_manager")
        if not got:
            return
        who, user = got
        pending = self._waiting_queue(user, "am")
        self.wsend(f"Alerts to review ({len(pending)})", self._list(pending, "No alerts waiting. You're all caught up."), who)

    def wf_queue(self) -> None:
        got = self.wneed("safety_manager")
        if not got:
            return
        who, user = got
        pending = self._waiting_queue(user, "sm")
        self.wsend(f"Rejected alerts to check ({len(pending)})",
                   self._list(pending, "No rejected alerts to check. You're all caught up.", rejected=True), who)

    def wf_all(self) -> None:
        """D-77 Q5: every report of the safety manager's establishment (all establishments for the Owner), by status."""
        got = self.wneed("safety_manager", "owner")
        if not got:
            return
        who, user = got
        mine = [r for r in self.wstore.reports() if "owner" in user["roles"] or r.fields.get("est_id") == user["est_id"]]
        mine.sort(key=lambda r: (r.fields.get("occurred_at", ""), r.report_id))
        groups = [("Incidents waiting for a recordability decision",
                   [r for r in mine if r.state == "recorded" and r.fields.get("kind") == "incident" and not r.recordability]),
                  ("Waiting for safety manager", [r for r in mine if r.state == "pending_sm"]),
                  ("Waiting for area manager", [r for r in mine if r.state == "pending_am"]),
                  ("Recorded", [r for r in mine if r.state == "recorded"]),
                  ("Closed", [r for r in mine if r.state in ("closed_rejected", "closed_duplicate", "closed_split")])]
        body = "".join(f'<h2 class="section-title">{esc(t)} <span class="pill">{len(rs)}</span></h2>{self._list(rs, "None.")}'
                       for t, rs in groups)
        self.wsend("All reports", body, who)

    # --- filing (T23.6) ------------------------------------------------------------------------------------------------

    def _incident_inputs(self, values: dict[str, Any] | None = None) -> str:
        values = values or {}
        out = []
        for f, label, kind in R.INCIDENT_FIELDS:
            v = values.get(f) or ""
            if kind == "yesno":
                opts = "".join(f'<option value="{o}"{" selected" if v == o else ""}>{D.YESNO_TEXT[o]}</option>' for o in ("", "yes", "no"))
                out.append(_p(label, f'<select name="{f}">{opts}</select>'))
            else:
                out.append(_p(label, f'<input name="{f}" size="50" value="{esc(v)}">'))
        return "".join(out)

    def _near_miss_inputs(self, values: dict[str, Any] | None = None) -> str:
        values = values or {}
        factors = "".join(f'<label class="opt inline"><input type="checkbox" name="contributing_factors" value="{esc(c)}"'
                          f'{" checked" if c in (values.get("contributing_factors") or []) else ""}> {esc(D.FACTOR_TEXT.get(c, c))}</label>'
                          for c in R.CONTRIBUTING)
        people = ", ".join(values.get("people_involved") or [])
        return (f'<p class="hint">{esc(PRIVACY_HINT)}</p>'
                + _p("What happened", f'<textarea name="description" required>{esc(values.get("description", ""))}</textarea>')
                + _p("People involved", f'<input name="people_involved" size="50" value="{esc(people)}">', "Pseudonyms, separated by commas")
                + f'<p><span class="eyebrow">What contributed?</span><br>{factors}</p>'
                + _p("What was done straight away?", f'<input name="immediate_action" size="60" value="{esc(values.get("immediate_action", ""))}">')
                + _p("What will stop it happening again?", f'<input name="corrective_action" size="60" value="{esc(values.get("corrective_action", ""))}">')
                + _p("Notes", f'<input name="notes" size="60" value="{esc(values.get("notes", ""))}">'))

    def _kind_select(self, current: str = "near_miss", element_id: str = "") -> str:
        opts = "".join(f'<option value="{k}"{" selected" if current == k else ""}>{D.KIND_TEXT[k]}</option>' for k in ("near_miss", "incident"))
        return f'<select name="kind"{f" id={element_id}" if element_id else ""}>{opts}</select>'

    def wf_file_form(self) -> None:
        got = self.wneed()
        if not got:
            return
        who, _ = got
        ests = self.wstore.establishments()
        opts = "".join(f'<option value="{a["area_id"]}">{esc(ests[a["est_id"]]["name"])}: {esc(a["name"])}</option>'
                       for e in ests for a in self.wstore.areas().values() if a["est_id"] == e)  # registration order (T23.27 e)
        body = ('<form class="card form-card" method="post" action="/wf/file">'
                '<p>Anyone can report something they saw. You don\'t need an AI alert.</p>'
                + _p("Type", self._kind_select(element_id="kind"))
                + _p("Area", f'<select name="area_id">{opts}</select>')
                + _p("When", '<input type="datetime-local" step="1" name="occurred_at" required>', f"Site time ({self.tz})")
                + self._near_miss_inputs()
                + f'<div id="incident-fields"><h2 style="margin-top:22px">If incident</h2>{self._incident_inputs()}</div>'
                + f'<button>Send report</button></form><script>{INCIDENT_TOGGLE_JS}</script>')
        self.wsend("Report something", body, who, alerts=False)

    def wf_file_post(self) -> None:
        got = self.wneed()
        if not got:
            return
        who, _ = got
        form = _multi(self._body)
        try:
            form["occurred_at"] = D.local_to_utc(form.get("occurred_at", ""), self.tz)  # D-77 Q4: site time in, UTC stored as before
        except ContractError as error:
            return self.fail(HTTPStatus.BAD_REQUEST, _plain(error), who)
        if form.get("kind") == "near_miss":
            for f, _, _ in R.INCIDENT_FIELDS:
                form.pop(f, None)
        form = {k: v for k, v in form.items() if v not in ("", [])}
        rid = self.wstore.create_human(who, form)
        self.redirect(f"/wf/report/{rid}")

    # --- report page -----------------------------------------------------------------------------------------------------

    def _visible(self, user: dict[str, Any], r: R.Report) -> bool:
        if "owner" in user["roles"]:
            return True
        if "area_manager" in user["roles"] and r.fields.get("area_id") in user["area_ids"]:
            return True
        if "safety_manager" in user["roles"] and r.fields.get("est_id") == user["est_id"]:
            return True
        return bool(r.entries) and r.entries[0]["actor_user_id"] == user["user_id"]

    def _wf_clip(self, who: dict[str, Any], ep: dict[str, Any]) -> dict[str, Any]:
        token = secrets.token_urlsafe(18)
        with self.server.lock:
            self.server.wf_clips[token] = (ep["video"], who["profile_id"])
        return {"clip": f"/wf/clip/{token}", "start_s": ep["clip_start_s"], "end_s": ep["clip_end_s"], "fps": ep["fps"],
                "outlines": self._overlay(ep)}

    def _overlay(self, ep: dict[str, Any]) -> list[dict[str, Any]]:
        """D-72 R7: the stitched track boxes the rules used, from the store's overlay file (render stores only). D-77: the
        class names start with a capital ("Person (AI)", "Forklift (AI)")."""
        path = self.wstore._path("overlay", f"{ep['recording_id']}.json")
        if not path.is_file():
            return []
        source = (self.wstore.demo_manifest() or {}).get("source_path") or ""
        suffix = "(oracle box)" if source.endswith("oracle") else "(AI)"
        out = render_outlines(json.loads(path.read_text(encoding="utf-8")), ep["clip_start_s"], ep["clip_end_s"])
        for o in out:
            o["label"] = o["label"].replace("(AI)", suffix)
            o["label"] = o["label"][:1].upper() + o["label"][1:]
        return out

    def wf_clip(self, token: str) -> None:
        who, entry = self.who(), self.server.wf_clips.get(token)
        if not who or not entry or entry[1] != who["profile_id"]:
            return self.send(b"", HTTPStatus.NOT_FOUND, "text/plain")
        self._stream(Path(entry[0]))

    def _value(self, r: R.Report, k: str, v: Any, people: dict[str, str]) -> str:
        """One field value: user-entered text in an "entered by" block (T23.22); system values escaped."""
        if k in R.USER_TEXT and k not in r.prefilled and v not in (None, "", []):
            return R.user_block(people.get(r.entered_by.get(k, ""), r.entered_by.get(k, "")), v)
        if k == "evasive_action_observed" and v == "true":
            return esc(R.EVASIVE_TRUE)  # T23.24 (e)
        text = ", ".join(map(str, v)) if isinstance(v, list) else ("" if v is None else str(v))
        return esc(text)

    def _combined_block(self, r: R.Report) -> str:
        """T23.24 (a)-(c): the combined value with its provenance, or "not combined", and every member's own values
        (Technical details)."""
        c = self.wstore.combined(r)
        rows = "".join(
            f'<tr><td><code>{esc(m["ep_id"])}</code></td><td><code>{esc(m["camera_id"])}</code></td>'
            f'<td>{esc(f"{m["minclr_m"]:.2f} m" if m["minclr_m"] is not None else "not available (" + str(m["minclr_m_null_reason"]) + ")")}</td>'
            f'<td>{esc(m["geometry_method"] or "not recorded")}</td><td>{esc(m["calibration_tier"] or "not recorded")}</td>'
            f'<td>{esc(m["clearance_sigma_m"] if m["clearance_sigma_m"] is not None else "none")} / {esc(m["sigma_status"] or "not recorded")}</td>'
            f'<td>{esc(m["q_state"] or "not recorded")} {esc(", ".join(m["q_reasons"] or []))}</td>'
            f'<td>{esc(m["prov_class"] or R.PROV_NOT_RECORDED)}</td><td><code>{esc(m["s4_artifact_id"] or "not recorded")}</code></td></tr>'
            for m in c["members"])
        if c["combined"] is not None:
            b = c["combined"]
            head = (f'<p><strong>{esc(R.COMBINED_LABEL)}</strong>: {esc(c["text"])}; source episode <code>{esc(b["ep_id"])}</code>, camera '
                    f'<code>{esc(b["camera_id"])}</code>, geometry_method {esc(b["geometry_method"])}, clearance_sigma_m '
                    f'{esc(b["clearance_sigma_m"] if b["clearance_sigma_m"] is not None else "none")}, sigma_status {esc(b["sigma_status"] or "not recorded")}, '
                    f'evidence sufficiency {esc(b["q_state"] or "not recorded")} {esc(", ".join(b["q_reasons"] or []))}, prov_class '
                    f'{esc(b["prov_class"] or R.PROV_NOT_RECORDED)}, S4 artifact <code>{esc(b["s4_artifact_id"] or "not recorded")}</code>. '
                    'This distance is worked out when the page is shown. It is never saved as a measurement.</p>')  # T23.24 (d)
        else:
            head = f'<p><strong>Smallest estimated separation</strong>: {esc(c["text"])}.</p>'
        return (f'<div class="card"><h2>Member clearances</h2><p>On screen: {esc(D.closest_distance(c))}. {esc(D.closest_reason(c))}</p>'
                f'{head}<table><tr><th>Episode</th><th>Camera</th><th>Clearance</th>'
                '<th>geometry_method</th><th>Calibration tier</th><th>clearance_sigma_m / sigma_status</th><th>q_state</th>'
                f'<th>prov_class</th><th>S4 artifact</th></tr>{rows}</table></div>')

    def _camera_letter(self, r: R.Report, camera_id: str) -> str:
        cams = self.wstore.areas()[r.fields["area_id"]]["camera_ids"]
        return chr(65 + cams.index(camera_id)) if camera_id in cams and len(cams) <= 26 else "?"

    def _video(self, who: dict[str, Any], r: R.Report) -> str:
        """One player and a clip switcher (D-77 R6). The first clip, or ?member=k, is loaded."""
        eps = self.wstore.episodes()
        sel = self._q_member(r)
        sel = sel if sel < len(r.members) else 0
        clips = [self._wf_clip(who, eps[m]) for m in r.members]
        first, ep0 = clips[sel], eps[r.members[sel]]
        tabs = "".join(f'<a class="clip-tab{" active" if k == sel else ""}" href="?member={k}" data-k="{k}">'
                       f'<span>Clip {k + 1} · Camera {self._camera_letter(r, eps[m]["camera_id"])}</span>'
                       f'{D.ai_chips(R.AI_LABEL.get(eps[m]["g2_label"], ""))}</a>' for k, m in enumerate(r.members))
        boxes = any(o.get("label") for c in clips for o in c["outlines"])
        data = json.dumps(clips).replace("</", "<\\/")
        w, h = ep0.get("width") or 16, ep0.get("height") or 9
        return (f'<div class="card player-card"><div class="player" style="--ar:{w}/{h};aspect-ratio:{w}/{h}">'
                f'<video id="clip" src="{first["clip"]}" preload="auto" playsinline muted data-k="{sel}"></video><canvas id="overlay"></canvas></div>'
                '<div class="controls"><button type="button" id="play">Play / Pause</button><button type="button" id="restart">Restart</button>'
                '<button type="button" id="back">◀ Frame</button><button type="button" id="fwd">Frame ▶</button>'
                '<input type="range" id="seek"><span id="t" class="muted"></span>'
                '<select id="rate"><option value="0.25">0.25×</option><option value="0.5">0.5×</option><option value="1" selected>1×</option></select>'
                + ('<label><input type="checkbox" id="showboxes" checked> Show AI boxes</label>'
                   '<span id="approx" class="muted" hidden> Box timing is approximate in this browser.</span>' if boxes else "")
                + f'</div><script type="application/json" id="clips">{data}</script><script>{WF_PLAYER_JS}</script></div>'
                f'<div class="clip-switcher">{tabs}</div>')

    def _details_card(self, r: R.Report, people: dict[str, str]) -> str:
        """What people entered (shown in "entered by" blocks); system pre-filled text stays in Technical details."""
        labels = {"description": "What happened", "people_involved": "People involved", "contributing_factors": "What contributed?",
                  "immediate_action": "What was done straight away?", "corrective_action": "What will stop it happening again?",
                  "notes": "Notes", **{f: label for f, label, _ in R.INCIDENT_FIELDS}}
        rows = []
        for k, label in labels.items():
            v = r.fields.get(k)
            if v in (None, "", []) or k in r.prefilled:
                continue
            if k == "contributing_factors":
                value = esc(", ".join(D.FACTOR_TEXT.get(c, c) for c in v))
            elif k in R.USER_TEXT:
                value = R.user_block(people.get(r.entered_by.get(k, ""), r.entered_by.get(k, "")), v)
            else:
                value = esc(D.YESNO_TEXT.get(v, v))
            rows.append(f"<tr><td>{esc(label)}</td><td>{value}</td></tr>")
        return f'<div class="card"><h2>{ui.icon("file")}Details</h2><table class="kv">{"".join(rows)}</table></div>' if rows else ""

    def _activity(self, r: R.Report, chain: dict[str, Any], people: dict[str, str]) -> str:
        ok = not chain["report_log"] and not chain["status_log"]
        badge = '<span class="ok">History is tamper-evident ✓</span>' if ok else '<span class="bad">⚠ History check failed</span>'
        items = []
        for e in r.entries:
            who = people.get(e["actor_user_id"], e["actor_user_id"])
            line = D.activity(e, who, self.tz)
            if e["note"]:
                line = line[:-5] + R.user_block(who, e["note"]) + "</li>"
            items.append(line)
        return f'<section class="card activity"><h2>Activity {badge}</h2><ol>{"".join(items)}</ol></section>'

    def _tech(self, r: R.Report, chain: dict[str, Any], people: dict[str, str]) -> str:
        """D-77 R7: every internal value the dad3eae page printed, in one closed block."""
        store, f = self.wstore, r.fields
        chain_txt = (f'Report log hash chain: <strong>{"intact" if not chain["report_log"] else "BROKEN: " + esc(chain["report_log"][0].message)}</strong>. '
                     f'Status log hash chain: <strong>{"intact" if not chain["status_log"] else "BROKEN: " + esc(chain["status_log"][0].message)}</strong>.')
        dups = store.duplicates_of(r.report_id)
        links = lambda ids: " ".join(f'<a href="/wf/report/{d}">{esc(d[-12:])}</a>' for d in ids)
        dup_txt = (f'<p>duplicates: {len(dups)} {links(dups)}</p>') if dups else ""
        parts = [x.report_id for x in store.reports() if x.fields.get("split_from") == r.report_id]
        split_txt = (f'<p>Split into {len(parts)} reports: {links(parts)}</p>') if parts else ""
        if f.get("split_from"):
            split_txt += f'<p>Split from <a href="/wf/report/{f["split_from"]}">{esc(f["split_from"][-12:])}</a>.</p>'
        if f.get("duplicate_of"):
            dup_txt += f'<p>duplicate_of <a href="/wf/report/{f["duplicate_of"]}">{esc(f["duplicate_of"][-12:])}</a></p>'
        basis = f.get("grouping_basis") or ("not recorded (this alert was created by an older version)" if r.origin == "ai" else "")
        head = (f'<p class="chain">{ui.icon("chain")}{chain_txt}</p><p>Report ID <code>{esc(r.report_id)}</code> · '
                f'{esc(r.wording())} · establishment <code>{esc(f.get("est_id"))}</code> · area <code>{esc(f.get("area_id"))}</code></p>'
                + (f'<p>AI label: <strong>{esc(f.get("ai_label"))}</strong> (an automated output; the manager decides). Grouping basis: '
                   f'{esc(basis)}. Putting several clips into one alert is a convenience for review. It does not mean the clips show '
                   'one event.</p>' if r.origin == "ai" else "") + dup_txt + split_txt)
        members = ""
        if r.origin == "ai":
            eps, clip_ids = store.episodes(), f.get("evidence_clip_ids", [])
            members = "".join(f'<p>Member {k}: episode <code>{esc(m)}</code>, camera <code>{esc(eps[m]["camera_id"])}</code>, '
                              f'AI label {esc(R.AI_LABEL.get(eps[m]["g2_label"], "none"))}, evidence clip '
                              f'<code>{esc(clip_ids[k - 1] if len(clip_ids) >= k else "")}</code></p>' for k, m in enumerate(r.members, 1))
            members = f'<div class="members">{members}</div>' + self._combined_block(r)
        rows = []
        labels = {"duration_s": f"duration_s ({R.DURATION_LABEL})"}
        for k in R.EDITABLE + ("grouping_basis", "group_resolution", "duplicate_of", "split_from") + R.OBS_FIELDS:
            if k not in f or k in ("duplicate_of", "split_from") and f[k] is None:
                continue
            mark = f' <span class="muted">({R.PREFILL_NOTE})</span>' if k in r.prefilled else ""
            rows.append(f'<tr><td>{esc(labels.get(k, k))}</td><td>{self._value(r, k, f[k], people)}{mark}</td></tr>')
        if f.get("kind") == "incident":
            rec = r.recordability
            if r.determination == "not_set":
                rows.append('<tr><td>recordability</td><td>recordability pending (not_set)</td></tr>')
            elif r.determination == "withdrawn":
                rows.append('<tr><td>recordability</td><td>withdrawn (the earlier determination stays in the history)</td></tr>')
            elif rec["recordable"] == "yes":
                rows.append(f'<tr><td>recordability</td><td>{R.RECORDABLE_BADGE} (set by safety manager {esc(people.get(rec["decided_by"], rec["decided_by"]))}): '
                            f'{esc(", ".join(rec["criteria"]))} {esc(json.dumps(rec["days"]) if rec["days"] else "")}; note: '
                            f'{R.user_block(people.get(rec["decided_by"], rec["decided_by"]), rec["note"])}</td></tr>')
            else:
                rows.append(f'<tr><td>recordability</td><td>{esc(rec["recordable"])} (set by safety manager {esc(people.get(rec["decided_by"], rec["decided_by"]))}); '
                            f'note: {R.user_block(people.get(rec["decided_by"], rec["decided_by"]), rec["note"])}</td></tr>')
        fields = f'<div class="card"><h2>Current fields</h2><table class="kv">{"".join(rows)}</table></div>'
        adjs = {e["row"]["adj_id"]: e["row"] for e in store.adjudications()}
        hist = []
        for e in r.entries:
            if e["action"] in ("create_ai", "create_human"):
                ch = f'{len(e["field_changes"])} fields set'
            elif e["action"] == "set_recordability":
                rec = json.loads(e["field_changes"]["recordability"]["after"])
                ch = f'recordability {rec["recordable"]}; criteria: {", ".join(rec["criteria"]) or "none"}; days: {rec["days"] or "none"}'
            else:
                ch = "; ".join(f'{k}: {json.loads(v["before"])!r} → {json.loads(v["after"])!r}' for k, v in e["field_changes"].items())
            linked = ", ".join(f'{x} (safety-manager decision)' if x in adjs and adjs[x]["namespace"] == "candidate_review" else x
                               for x in e["linked_record_ids"])  # T23.16 (c): never printed as a tier
            actor = people.get(e["actor_user_id"], e["actor_user_id"])
            reason = R.user_block(actor, e["reason"]) if e["reason"] and e["action"] == "sm_reclassify" else esc(e["reason"] or "")
            note = R.user_block(actor, e["note"]) if e["note"] else ""
            hist.append(f'<tr><td>{e["seq"]}</td><td>{esc(e["created_utc"])}</td><td>{esc(actor)}</td>'
                        f'<td>{esc(e["action"])}</td><td>{esc(e["state_before"] or "—")} → {esc(e["state_after"])}</td><td>{esc(e["label"] or "")}</td>'
                        f'<td>{reason}</td><td>{note}</td><td>{esc(ch)}</td><td>{esc(linked)}</td></tr>')
        history = (f'<div class="card"><h2>History (report log, append-only)</h2><table class="dense"><tr><th>seq</th><th>UTC</th><th>Who</th><th>Action</th><th>State</th>'
                   f'<th>Label</th><th>Reason</th><th>Note</th><th>Changes</th><th>Linked records</th></tr>{"".join(hist)}</table></div>')
        return (f'<details class="tech-details"><summary>Technical details</summary>{head}{members}{fields}{history}</details>')

    def _facts(self, user: dict[str, Any], r: R.Report, people: dict[str, str]) -> str:
        store, f = self.wstore, r.fields
        est, area = store.establishments()[f["est_id"]], store.areas()[f["area_id"]]
        rows = [("Site", esc(est["name"])), ("Area", esc(area["name"])), ("When", esc(self._when(r)))]
        if r.origin == "ai":
            labels = f.get("ai_label", "")
            hint = "Suggested by the AI. You decide." + (f" {D.UD_HINT}" if "undetermined" in labels else "")
            rows.append(("What the AI saw", D.ai_chips(labels) + f'<span class="hint">{esc(hint)}</span>'))
        else:
            first = r.entries[0]["actor_user_id"] if r.entries else ""
            rows.append(("Reported by", D.human_chip() + f' <span>{esc(people.get(first, first))}</span>'))
        if r.state == "recorded" and r.label in D.LABEL_TYPE:
            rows.append(("Type", esc(D.LABEL_TYPE[r.label])))
        elif r.origin != "ai":
            rows.append(("Type", esc(D.KIND_TEXT.get(f.get("kind", ""), f.get("kind", "")))))
        if r.origin == "ai":
            rows.append(("Closest distance", esc(D.closest_distance(store.combined(r)))))
            ev = f.get("evasive_action_observed")
            if ev in D.EVASIVE_TEXT:
                rows.append(("Evasive action", esc(D.EVASIVE_TEXT[ev])))
        status = r.wording() if r.wording() in R.RECORDED_NM.values() else D.STATE_TEXT.get(r.state, r.state)
        rows.append(("Status", f'<span class="pill s-{esc(r.state)}">{esc(status)}</span>'))
        if f.get("kind") == "incident" and r.state == "recorded":
            rows.append(("Recordability", self._recordability(r, people)))
        dups = store.duplicates_of(r.report_id)
        if dups:
            rows.append(("Duplicates of this", " ".join(self._ref(d) for d in dups)))
        if f.get("duplicate_of"):
            rows.append(("Duplicate of", self._ref(f["duplicate_of"])))
        parts = [x.report_id for x in store.reports() if x.fields.get("split_from") == r.report_id]
        if parts:
            rows.append((f"Split into {len(parts)} reports", " ".join(self._ref(d) for d in parts)))
        if f.get("split_from"):
            rows.append(("Split from", self._ref(f["split_from"])))
        dl = "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in rows)
        rej = self._rejected_by(r, people) if r.state in ("pending_sm", "closed_rejected") else ""
        return f'<dl class="facts">{dl}</dl>' + (f'<p class="rejected-by">{esc(rej)}</p>' if rej else "")

    def _ref(self, rid: str) -> str:
        try:
            x = self.wstore.report(rid)
        except ContractError:
            return esc(rid[-12:])
        return f'<a href="/wf/report/{rid}">{esc(self.wstore.areas()[x.fields["area_id"]]["name"])} · {esc(self._when(x))}</a>'

    def _recordability(self, r: R.Report, people: dict[str, str]) -> str:
        if r.determination == "not_set":
            return "Not set yet"
        if r.determination == "withdrawn":
            return "Withdrawn"
        rec = r.recordability
        by = esc(people.get(rec["decided_by"], rec["decided_by"]))
        if rec["recordable"] == "yes":
            days = "; ".join(f'{D.CRITERIA_TEXT.get(k, k)}: {n} days' for k, n in (rec["days"] or {}).items())
            crit = ", ".join(D.CRITERIA_TEXT.get(c, c) for c in rec["criteria"])
            return f'{R.RECORDABLE_BADGE} <span>set by {by} · {esc(crit)}{(" · " + esc(days)) if days else ""}</span>'
        return f'{esc(D.RECORDABLE_TEXT.get(rec["recordable"], rec["recordable"]))} · set by {by}'

    def wf_report(self, report_id: str) -> None:
        got = self.wneed()
        if not got:
            return
        who, user = got
        r = self.wstore.report(report_id)
        if not self._visible(user, r):
            return self.fail(HTTPStatus.FORBIDDEN, "This report is not in your areas or establishment.", who)
        self.wstore.note_display(report_id, user["user_id"])
        store, f = self.wstore, r.fields
        area = store.areas()[f["area_id"]]
        people = self._people()
        chain = store.verify()
        level = self._level(user, r)
        nxt = ""
        if level:
            target = self._next_url(user, level, r.report_id)
            nxt = (f'<a class="btn next-alert" href="{target}">Next alert →</a>' if target.startswith("/wf/report/")
                   else f'<a class="btn next-alert back" href="{target}">Back to the list</a>')
        chips = D.ai_chips(f.get("ai_label", "")) if r.origin == "ai" else D.human_chip()
        heading = f'<div class="alert-title"><h1>{esc(area["name"])} · {esc(self._when(r))}</h1>{chips}{nxt}</div>'
        video = self._video(who, r) if r.origin == "ai" else '<div class="card novideo">No video: this was reported by a person.</div>'
        left = (f'<div class="alert-left">{video}{self._details_card(r, people)}{self._activity(r, chain, people)}'
                f'{self._tech(r, chain, people)}</div>')
        side = (f'<aside class="report-side"><div class="card decision-panel">{self._facts(user, r, people)}'
                f'{self._decide(user, r)}</div></aside>')
        title = "Alert" if r.origin == "ai" and r.state == "pending_am" else "Report"
        self.wsend(title, f'<div class="alert-layout">{left}{side}</div>', who, heading=heading)

    def _q_member(self, r: R.Report) -> int:
        try:
            return max(0, int(_q(self).get("member", "0")))
        except ValueError:
            return 0

    # --- decisions (the dad3eae forms, in plain words; D-77 R0, R3, R6) ---------------------------------------------------

    def _label_radios(self) -> str:
        return ('<p><span class="eyebrow">Your decision</span><br>'
                '<label class="opt"><input type="radio" name="label" value="nm" required> <span>Confirm as near miss</span></label>'
                '<label class="opt"><input type="radio" name="label" value="ct"> <span>Confirm as incident (contact)</span></label></p>')

    def _group(self) -> str:
        return ('<p><span class="eyebrow">Do all clips show the same event?</span><br><label class="opt inline"><input type="radio" '
                'name="group_resolution" value="one_interaction" required> Yes, one event</label><label class="opt inline"><input '
                'type="radio" name="group_resolution" value="cannot_tell"> Can\'t tell</label>'
                '<span class="hint">If the clips show different events, split the alert first (More actions).</span></p>')

    def _obs(self, r: R.Report) -> str:
        cams = self.wstore.areas()[r.fields["area_id"]]["camera_ids"]
        boxes = "".join(f'<label class="opt inline"><input type="checkbox" name="observability_cameras" value="{esc(c)}"> '
                        f'Camera {self._camera_letter(r, c)}</label>' for c in cams)
        opts = "".join(f'<option value="{o}">{esc(D.OBS_TEXT[o])}</option>' for o in ("",) + R.OBSERVABILITY)
        return (_p("Could the cameras see it?", f'<select name="camera_observability">{opts}</select>')
                + f'<p><span class="eyebrow">Cameras checked</span><br>{boxes}</p>')

    def _note(self, label: str = "Note") -> str:
        return _p(label, '<textarea name="note" required></textarea>', PRIVACY_HINT)

    def _form(self, user: dict[str, Any], r: R.Report, action: str, inner: str, button: str, then: str = "",
              permanent: bool = False, cls: str = "") -> str:
        if self.wstore.permitted(user, r, action) is not None:
            return ""
        url = f'/wf/report/{r.report_id}/act' + (f"?then={then}" if then else "")
        sure = '<p><label class="opt inline"><input type="checkbox" required> This is permanent.</label></p>' if permanent else ""
        return (f'<form method="post" action="{url}"><input type="hidden" name="action" value="{action}">{inner}{sure}'
                f'<button class="{cls}">{esc(button)}</button></form>')

    def _decide(self, user: dict[str, Any], r: R.Report) -> str:
        """Main decisions first (Confirm / Reject, or Uphold / Overturn), then More actions, closed."""
        store, ai = self.wstore, r.origin == "ai"
        multi = ai and len(r.members) >= 2
        rationale = _p("What did you see in the video?", '<textarea name="rationale" required></textarea>', PRIVACY_HINT) if ai else ""
        conf = ('<p><label class="lbl">How sure are you?<select name="confidence"><option value="3.0">Very sure</option>'
                '<option value="2.0">Fairly sure</option><option value="1.0">Not very sure</option></select></label></p>' if ai else "")
        obs = "" if ai else self._obs(r)
        main = []
        step2 = _q(self).get("step") == "confirm"
        if store.permitted(user, r, "am_approve") is None:
            if step2:
                form = self._form(user, r, "am_approve", '<p class="step">Step 2 of 2 · Confirm decision</p>' + self._label_radios()
                                  + (self._group() if multi else "") + conf + rationale + obs
                                  + f'<p><a href="/wf/report/{r.report_id}/details?then=confirm">Back to step 1: Add details (optional)</a></p>',
                                  "Confirm", then="next")
                main.append(f'<details class="decide primary" id="confirm" open><summary>Confirm</summary>{form}</details>')
            else:
                main.append(f'<a class="btn-primary" href="/wf/report/{r.report_id}/details?then=confirm">Confirm</a>')
            reasons = "".join(f'<option value="{k}">{esc(D.REJECT_TEXT[k])}</option>' for k in R.REJECT_REASONS)
            form = self._form(user, r, "am_reject", '<p class="hint">A safety manager will check this.</p>'
                              + _p("Reason", f'<select name="reason">{reasons}</select>') + rationale + obs, "Reject", then="next", cls="danger")
            main.append(f'<details class="decide reject"><summary>Reject</summary>{form}</details>')
        uphold = self._form(user, r, "sm_uphold", self._note(), "Uphold the rejection", then="next")
        if uphold:
            main.append(f'<details class="decide primary"><summary>Uphold the rejection</summary>{uphold}</details>')
        overturn = self._form(user, r, "sm_overturn", self._label_radios() + (self._group() if multi else "") + self._note(),
                              "Overturn", then="details")
        if overturn:
            main.append(f'<details class="decide"><summary>Overturn</summary>{overturn}</details>')
        more = self._more(user, r)
        if not main and not more:
            return '<p class="muted">Nothing for you to do on this report right now.</p>'
        return (f'<div class="main-actions">{"".join(main)}</div>'
                + (f'<details class="more-actions"><summary>More actions</summary>{more}</details>' if more else ""))

    def _more(self, user: dict[str, Any], r: R.Report) -> str:
        store, out = self.wstore, []
        ai = r.origin == "ai"

        def one(title: str, form: str) -> None:
            if form:
                out.append(f'<details class="one-action"><summary>{esc(title)}</summary>{form}</details>')

        if ai and len(r.members) >= 2:
            eps = store.episodes()
            sel = "".join(_p(f'Clip {k + 1} · Camera {self._camera_letter(r, eps[m]["camera_id"])} → report',
                             f'<select name="part_{esc(m)}">' + "".join(f'<option>{n}</option>' for n in range(1, len(r.members) + 1)) + '</select>')
                          for k, m in enumerate(r.members))
            one("Split into separate reports", self._form(user, r, "split", sel + self._note(), "Split", permanent=True))
        others = [x for x in store.reports() if x.report_id != r.report_id and x.fields.get("est_id") == r.fields.get("est_id")
                  and x.state not in ("closed_duplicate", "closed_split")]
        areas = store.areas()
        dup_opts = "".join(f'<option value="{x.report_id}">{esc(areas[x.fields["area_id"]]["name"])} · {esc(self._when(x))}</option>' for x in others)
        one("Mark as duplicate", self._form(user, r, "am_duplicate", _p("Same event as", f'<select name="duplicate_of">{dup_opts}</select>')
                                            + f'<p class="hint">{esc(PRIVACY_HINT)}</p>', "Mark as duplicate", permanent=True))
        one("Confirm it is a duplicate", self._form(user, r, "sm_confirm_duplicate", self._note(), "Confirm it is a duplicate", permanent=True))
        closes = "".join(f'<option value="{k}">{esc(D.LABEL_CLOSE[k])}</option>' for k in R.RECLASSIFY_LABELS)
        one("Close as not a hazard or unclear", self._form(
            user, r, "sm_reclassify", _p("Reason", '<input name="reason" required size="50">', PRIVACY_HINT)
            + _p("Close as", f'<select name="label">{closes}</select>') + self._note(), "Close", permanent=True))
        one("Reopen", self._form(user, r, "sm_reopen", self._note(), "Reopen", permanent=True))
        crit = "".join(f'<label class="opt"><input type="checkbox" name="criteria" value="{c}"> {esc(D.CRITERIA_TEXT[c])}</label>' for c in R.CRITERIA)
        recs = "".join(f'<option value="{k}"{" selected" if k == "undetermined" else ""}>{esc(D.RECORDABLE_TEXT[k])}</option>'
                       for k in ("undetermined", "yes", "no"))
        one("Set recordability", self._form(
            user, r, "set_recordability", _p("Recordability", f'<select name="recordable">{recs}</select>')
            + f'<p><span class="eyebrow">Criteria (if Yes; 29 CFR 1904.7)</span><br>{crit}</p>'
            + _p("Days away from work (if that applies)", '<input name="days_days_away" size="5">')
            + _p("Days on restricted work or transfer (if that applies)", '<input name="days_restricted_or_transfer" size="5">')
            + self._note(), "Set recordability", permanent=True))
        withdraw = "".join(f'<option value="{w}">{esc(D.WITHDRAW_TEXT[w])}</option>' for w in R.WITHDRAW_REASONS)
        one("Withdraw recordability", self._form(user, r, "withdraw_recordability", _p("Reason", f'<select name="reason">{withdraw}</select>')
                                                 + self._note(), "Withdraw recordability", permanent=True))
        one("Add a note", self._form(user, r, "sm_note", self._note(), "Add a note"))
        one("Edit all fields", self._edit_all(user, r))
        if r.fields.get("kind") == "incident" and set(user["roles"]) & {"safety_manager", "owner", "area_manager"}:
            out.append(f'<p><a class="btn" href="/wf/report/{r.report_id}/301.csv">{ui.icon("file")}Download incident record (CSV)</a> '
                       f'<a class="btn" href="/wf/report/{r.report_id}/301.json">{ui.icon("file")}Download incident record (JSON)</a></p>')
        return "".join(out)

    def _edit_all(self, user: dict[str, Any], r: R.Report) -> str:
        """The dad3eae "Edit fields" form, every field, plain labels; the time in site time (Q4)."""
        if self.wstore.permitted(user, r, "edit_fields") is not None:
            return ""
        kind = _p("Type", self._kind_select(r.fields.get("kind", ""))) if r.state in R.PENDING else ""
        at = r.fields.get("occurred_at", "")
        inner = (kind + _p("When", f'<input name="occurred_at" value="{esc(D.local_input(at, self.tz) if at else "")}" size="30">',
                           f"Site time ({self.tz})")
                 + self._near_miss_inputs(r.fields) + (self._incident_inputs(r.fields) if r.fields.get("kind") == "incident" else "")
                 + (self._obs(r) if r.state == "pending_am" and r.origin != "ai" else ""))  # as at dad3eae: a person's report only
        return (f'<form method="post" action="/wf/report/{r.report_id}/act"><input type="hidden" name="action" value="edit_fields">'
                f'{inner}<button>Save changes</button></form>')

    def wf_details(self, report_id: str) -> None:
        """D-77 Add details (Q1 option A): the editable details of a report, posted with the existing edit_fields action.
        Before a Confirm (then=confirm) it is step 1 of 2 and optional; after an Overturn (then=next) it leads on."""
        got = self.wneed()
        if not got:
            return
        who, user = got
        r = self.wstore.report(report_id)
        if not self._visible(user, r):
            return self.fail(HTTPStatus.FORBIDDEN, "This report is not in your areas or establishment.", who)
        then = _q(self).get("then", "")
        then = then if then in ("confirm", "next") else ""
        level = "am" if r.state == "pending_am" or "safety_manager" not in user["roles"] else "sm"
        skip = {"confirm": f"/wf/report/{report_id}?step=confirm#confirm", "next": self._next_url(user, level, report_id)}.get(
            then, f"/wf/report/{report_id}")
        area = self.wstore.areas()[r.fields["area_id"]]
        step = '<p class="step">Step 1 of 2 · Add details (optional)</p>' if then == "confirm" else ""
        heading = f'<div class="page-head"><div>{step}<h1>Add details</h1><p class="muted">{esc(area["name"])} · {esc(self._when(r))}</p></div></div>'
        if self.wstore.permitted(user, r, "edit_fields") is None:
            url = f"/wf/report/{report_id}/act" + (f"?then={'confirm-step' if then == 'confirm' else 'next'}" if then else "")
            body = (f'<form class="card form-card" method="post" action="{url}"><input type="hidden" name="action" value="edit_fields">'
                    + ('<p>These details are optional. You can add them now or skip to your decision.</p>' if then == "confirm" else "")
                    + self._near_miss_inputs(r.fields)
                    + f'<p><button>Save</button> <a class="btn" href="{skip}">Skip for now</a></p></form>')
        else:
            body = f'<div class="card"><p>Nothing to add here right now.</p><p><a class="btn" href="{skip}">Continue</a></p></div>'
        self.wsend("Add details", body, who, heading=heading)

    def wf_act(self, report_id: str) -> None:
        got = self.wneed()
        if not got:
            return
        who, user = got
        form = _multi(self._body)
        action = form.pop("action", "")
        if action == "edit_fields":
            current = self.wstore.report(report_id).fields
            if "occurred_at" in form:  # D-77 Q4: the box holds site time; an unchanged time is not posted as a change
                try:
                    utc = D.local_to_utc(form["occurred_at"], self.tz)
                except ContractError as error:
                    return self.fail(HTTPStatus.BAD_REQUEST, _plain(error), who)
                if (current.get("occurred_at") or "")[:19] == utc:
                    form["occurred_at"] = current["occurred_at"]
                else:
                    form["occurred_at"] = utc
            form = {k: v for k, v in form.items() if k in R.EDITABLE or (k in R.OBS_FIELDS and v not in ("", []))}
            if "contributing_factors" not in form and "description" in form:
                form["contributing_factors"] = []
            form = {k: v for k, v in form.items() if not (v == "" and current.get(k) in (None, ""))}
            if isinstance(form.get("contributing_factors"), str):
                form["contributing_factors"] = [form["contributing_factors"]]
        if isinstance(form.get("criteria"), str):
            form["criteria"] = [form["criteria"]]
        self.wstore.act(who, report_id, action, form)
        then = _q(self).get("then", "")
        if then == "confirm-step":
            return self.redirect(f"/wf/report/{report_id}?step=confirm#confirm")
        if then == "details":
            return self.redirect(f"/wf/report/{report_id}/details?then=next")
        if then == "next":
            level = "am" if action in R.AM_DECISIONS or (action == "split" and "area_manager" in user["roles"]) else "sm"
            if action == "edit_fields":
                level = "sm" if "safety_manager" in user["roles"] else "am"
            return self.redirect(self._next_url(user, level))
        self.redirect(f"/wf/report/{report_id}")

    def wf_301_json(self, report_id: str) -> None:
        got = self.wneed("safety_manager", "owner", "area_manager")
        if not got:
            return
        who, user = got
        r = self.wstore.report(report_id)
        if not self._visible(user, r):
            return self.fail(HTTPStatus.FORBIDDEN, "Not your report.", who)
        self.wexport(self.wstore.export_301(r), "application/json; charset=utf-8")

    def wf_301_csv(self, report_id: str) -> None:
        got = self.wneed("safety_manager", "owner", "area_manager")
        if not got:
            return
        who, user = got
        r = self.wstore.report(report_id)
        if not self._visible(user, r):
            return self.fail(HTTPStatus.FORBIDDEN, "Not your report.", who)
        data = self.wstore.export_301(r)
        blank = {**data, "fields": {k: ("" if k in R.USER_TEXT else v) for k, v in data["fields"].items()},
                 "recordability": data["recordability"] if isinstance(data["recordability"], str) else {**data["recordability"], "note": ""}}
        self.wexport(data, "text/csv; charset=utf-8", self.wstore.export_301_csv(data), lint_text=self.wstore.export_301_csv(blank))

    # --- indicators (T23.8, T23.9) and the regulator view (T23.10) ------------------------------------------------------

    def _periods(self, est_id: str) -> list[str]:
        return sorted({R.iso_week(r.fields["occurred_at"]) for r in self.wstore.reports() if r.fields.get("est_id") == est_id})

    def compute(self, est_id: str, area_id: str | None, period: str, as_of: str | None = None) -> dict[str, Any]:
        """T23.18 (b): the view from the report log truncated at as_of (default: now)."""
        v = self.wstore.view(est_id, area_id, period, as_of=as_of)
        return {**v, "indicators": v["indicators"], "flags": v["flags"]}

    def _as_of(self) -> str | None:
        q = _q(self).get("as_of")
        if q:
            R.parse_utc(q)
        return q or None

    def _scope(self, user: dict[str, Any]) -> list[str]:
        ests = list(self.wstore.establishments())  # registration order; never sorted or ranked (T23.27 e)
        if "owner" in user["roles"] or "oversight" in user["roles"]:
            return ests
        return [e for e in ests if e == user.get("est_id") or any(self.wstore.areas()[a]["est_id"] == e for a in user["area_ids"])]

    @staticmethod
    def _fmt(v: Any) -> str:
        if isinstance(v, R.Share):
            return v.text()
        if isinstance(v, float):
            return f"{v:.4f}"
        if isinstance(v, dict) and "cases" in v:
            return f'{v["cases"]} case(s); by criterion: ' + ", ".join(f"{k} {n}" for k, n in v["by_criterion"].items())
        if isinstance(v, dict):
            return ", ".join(f"{k} {n:.4f}" if isinstance(n, float) else f"{k} {n}" for k, n in v.items())
        return "not available" if v is None else str(v)

    INDICATOR_LABELS = [
        ("I1", "I1 AI alert reports created (count; not an event or hazard frequency)"),
        ("I2", "I2 area-manager approval share (AI-started reports)"),
        ("I3", "I3 area-manager rejection share (AI-started reports; not a verified false alert)"),
        ("I4", "I4 safety-manager overturn share of rejections (AI-started reports, latest decision per report)"),
        ("I5", "I5 reclassification of AI-started reports ever recorded"),
        ("I6", "I6 reports pending longer than t_pending_days since entering their current state, by state"),
        ("I7_ai", "I7 recorded reports of kind near_miss: AI-started"),
        ("I7_human", "I7 recorded reports of kind near_miss: human-started (own line; feeds no flag)"),
        ("monitoring", "Usable, usable_degraded, processed and monitored area-hours; camera-hours (descriptive only); unprocessed cameras"),
        ("I7_ai_rate", "I7 AI-started, per monitored area-hour"),
        ("I8", "I8 human-started reports by observability category (I8 = category 5)"),
        ("area_monitoring_share", "Share of areas with any monitored time"),
        ("I9", "I9 definitive cases: recorded incidents with recordability yes (set by the safety manager)"),
        ("incidence_rate", "I9 incidence rate = cases × 200,000 / hours worked entered for the period (BLS formula; view time only)"),
    ]

    def _value_text(self, ind: dict[str, Any], k: str) -> str:
        c = ind[k]
        if k == "I7_ai_rate":
            if isinstance(c.value, str):
                return f'{c.value}; numerator {c.notes["numerator"]}, denominator 0.0000 monitored area-hours, unprocessed cameras {c.notes["unprocessed cameras"]}'
            if c.notes["numerator"] == 0:
                return (f'0 in {c.notes["denominator_h"]:.4f} monitored area-hours. {R.ZERO_COUNT} '
                        f'(numerator 0, denominator {c.notes["denominator_h"]:.4f} h, unprocessed cameras {c.notes["unprocessed cameras"]})')
            return c.text(self._fmt)
        if k == "incidence_rate":
            if c.value is None:
                return R.NO_HOURS
            return f'{c.value:.4f}' + (" (provisional: an incident report in the period is not_set or undetermined)" if c.notes["provisional"] else "")
        if k == "I8":
            return c.text(self._fmt)
        return c.text(self._fmt)

    def _ind_rows(self, c: dict[str, Any]) -> str:
        ind = c["indicators"]
        rows = [f'<tr><td>{esc(label)}</td><td>{esc(self._value_text(ind, k))}</td></tr>' for k, label in self.INDICATOR_LABELS if k in ind]
        rows.append(f'<tr><td>Hours worked (entered) for {esc(ind["period"])}</td><td>{esc(self._fmt(ind["hours_worked"]))}</td></tr>')
        return "".join(rows)

    def _flag_state(self, fl: R.Cell) -> str:
        if fl.value is None:
            return "not evaluated: insufficient n (" + fl.notes.get("insufficient n", "") + ")"
        return "raised" if fl.value else "not raised"

    def _flag_rows(self, c: dict[str, Any]) -> str:
        ind, out = c["indicators"], []
        basis = {"F1": "I3", "F2": "I4", "F3": "I6", "F4": "I8"}
        for k, fl in c["flags"].items():
            text = f'<br><em>{esc(R.FLAG_TEXT)}</em>' if fl.value else ""
            out.append(f'<tr><td>{k}</td><td>{esc(self._flag_state(fl))}; numbers: {esc(self._value_text(ind, basis[k]))}{text}</td></tr>')
        return "".join(out)

    def _params(self, c: dict[str, Any]) -> str:
        p = c["params"]
        return esc(", ".join(f"{k} = {p[k]}" for k in R.PARAMS) + f" (wf_config store_version {p['store_version']})")

    def _view_head(self, c: dict[str, Any]) -> str:
        return (f'Computed from the report log truncated at as_of {esc(c["as_of"])}: length {c["log_length"]}, head hash '
                f'<code>{esc(c["head_hash"])}</code>.')

    def wf_indicators(self) -> None:
        got = self.wneed("area_manager", "safety_manager", "owner")
        if not got:
            return
        who, user = got
        q, scope = _q(self), self._scope(user)
        est = q.get("est") or (scope[0] if scope else "")
        if est not in scope:
            return self.fail(HTTPStatus.FORBIDDEN, "Not your establishment.", who)
        area = q.get("area") or None
        periods = self._periods(est)
        period = q.get("period") or (periods[0] if periods else R.iso_week(R.utc(self.wstore.clock())))
        c = self.compute(est, area, period, self._as_of())
        ests, areas = self.wstore.establishments(), self.wstore.areas()
        nav = ui.chips("Periods", [(f'/wf/indicators?{urlencode({"est": est, "period": p})}', p, p == period) for p in periods])
        an = ui.chips("Areas", [(f'/wf/indicators?{urlencode({"est": est, "period": period, "area": a["area_id"]})}', a["name"], a["area_id"] == area)
                                for a in areas.values() if a["est_id"] == est]
                      + [(f'/wf/indicators?{urlencode({"est": est, "period": period})}', "all areas", area is None)])
        estnav = ui.chips("Establishments", [(f'/wf/indicators?{urlencode({"est": e})}', ests[e]["name"], e == est) for e in scope])
        i8 = c["indicators"]["I8"]
        cat5 = i8.notes["reports (category 5)"]
        miss = (f'<div class="card"><h2>Human-started reports without a matching alert on an observable camera (category 5)</h2>'
                f'<p>{len(cat5)}: ' + (" ".join(f'<a href="/wf/report/{x}">{esc(x[-12:])}</a>' for x in cat5) or "none")
                + f'</p><p><em>{esc(R.MISS_CAPTION)}</em></p></div>')
        body = (f'<div class="card"><div class="filters">{estnav}{nav}{an}</div></div><div class="card">'
                f'<p><strong>{esc(ests[est]["name"])}</strong>, {esc(areas[area]["name"]) if area else "all areas"}, period {esc(period)} (ISO week of occurred_at). '
                f'{self._view_head(c)}</p><p class="muted">Every value is a descriptive workflow measure about manager decisions or recorded reports.</p></div>'
                f'<div class="card"><h2>{ui.icon("chart")}Indicators (T23.8; D-49.1 section 5)</h2><table class="kv">{self._ind_rows(c)}</table></div>' + miss +
                f'<div class="card"><h2>{ui.icon("alert")}Disagreement flags (T23.9)</h2><table class="kv">{self._flag_rows(c)}</table><p class="muted">Flags change no report, state or record.</p></div>'
                f'<div class="card"><p class="muted">Parameters: {self._params(c)}</p></div>')
        self.wsend("Indicators and flags", body, who, admin=True)

    def regulator_data(self, est: str, period: str, as_of: str | None = None) -> dict[str, Any]:
        c = self.compute(est, None, period, as_of)
        ind, ver = c["indicators"], self.wstore.verify()
        out: dict[str, Any] = {"banner": R.REGULATOR_BANNER, "statement": R.DEMO_DATA_NOTE,
                               "source_banner": self.wstore.banner(),
                               "establishment": self.wstore.establishments()[est]["name"], "period": period,
                               "demo": self.wstore.establishments()[est]["demo"], "as_of": c["as_of"],
                               "report_log": {"length": c["log_length"], "head_hash": c["head_hash"], "verification": "intact" if not ver["report_log"] else "broken"},
                               "status_log": {"verification": "intact" if not ver["status_log"] else "broken"},
                               "parameters": {k: c["params"][k] for k in R.PARAMS}, "wf_config_store_version": c["params"]["store_version"],
                               "indicators": {}, "flags": {}}
        for k, label in self.INDICATOR_LABELS:
            if k in ind:
                out["indicators"][k] = {"label": label, "value": self._value_text(ind, k) if k in ("I7_ai_rate", "incidence_rate") else self._fmt(ind[k].value),
                                        "notes": {n: R._note(v) for n, v in ind[k].notes.items()}}
        out["indicators"]["hours_worked"] = {"label": "Hours worked (entered)", "value": self._fmt(ind["hours_worked"]), "notes": {}}
        for k, fl in c["flags"].items():
            out["flags"][k] = {"state": self._flag_state(fl), "text": R.FLAG_TEXT if fl.value else ""}
        return out

    def _reg_args(self, user: dict[str, Any]) -> tuple[str, str, str | None] | None:
        q, scope = _q(self), self._scope(user)
        est = q.get("est") or (scope[0] if scope else "")
        if est not in scope:
            return None
        periods = self._periods(est)
        return est, q.get("period") or (periods[0] if periods else R.iso_week(R.utc(self.wstore.clock()))), self._as_of()

    def wf_regulator(self) -> None:
        got = self.wneed("oversight", "owner")
        if not got:
            return
        who, user = got
        args = self._reg_args(user)
        if not args:
            return self.fail(HTTPStatus.NOT_FOUND, "No establishment.", who)
        est, period, as_of = args
        d = self.regulator_data(est, period, as_of)
        ests = self.wstore.establishments()
        estnav = ui.chips("Establishments (one at a time; never compared or ranked)",
                          [(f'/wf/regulator?{urlencode({"est": e})}', ests[e]["name"], e == est) for e in self._scope(user)])
        pnav = ui.chips("Periods", [(f'/wf/regulator?{urlencode({"est": est, "period": p})}', p, p == period) for p in self._periods(est)])
        rows = "".join(f'<tr><td>{esc(v["label"])}</td><td>{esc(v["value"])}{"; " + esc("; ".join(f"{n}: {x}" for n, x in v["notes"].items())) if v["notes"] else ""}</td></tr>'
                       for v in d["indicators"].values())
        frows = "".join(f'<tr><td>{k}</td><td>{esc(v["state"])}{"<br><em>" + esc(v["text"]) + "</em>" if v["text"] else ""}</td></tr>' for k, v in d["flags"].items())
        qq = urlencode({"est": est, "period": period, "as_of": d["as_of"]})
        body = (f'<div class="card callout-strong"><strong>{esc(R.REGULATOR_BANNER)}</strong></div>'
                f'<div class="card"><div class="filters">{estnav}{pnav}</div></div><div class="card"><p><strong>{esc(d["establishment"])}</strong>, period {esc(period)}'
                f'{" (" + esc(R.DEMO_NOTE) + "s; simulated establishment)" if d["demo"] else ""}. Read-only.</p>'
                f'<p>As of {esc(d["as_of"])}. Report log: {d["report_log"]["length"]} entries, head hash <code>{esc(d["report_log"]["head_hash"])}</code>, verification {d["report_log"]["verification"]}. '
                f'Status log verification: {d["status_log"]["verification"]}.</p>'
                f'<p><a class="btn" href="/wf/regulator.json?{qq}">{ui.icon("file")}Export JSON</a> <a class="btn" href="/wf/regulator.csv?{qq}">{ui.icon("file")}Export CSV</a></p></div>'
                f'<div class="card"><h2>{ui.icon("chart")}Indicators</h2><table class="kv">{rows}</table></div><div class="card"><h2>{ui.icon("alert")}Flags</h2><table class="kv">{frows}</table></div>'
                f'<div class="card"><p class="muted">Workflow parameters in force: {esc(json.dumps(d["parameters"]))} (store_version {d["wf_config_store_version"]}).</p></div>')
        self.wsend("Simulated regulator view", body, who, admin=True)

    def wf_regulator_json(self) -> None:
        got = self.wneed("oversight", "owner")
        if not got:
            return
        args = self._reg_args(got[1])
        if not args:
            return self.fail(HTTPStatus.NOT_FOUND, "No establishment.", got[0])
        self.wexport(self.regulator_data(*args), "application/json; charset=utf-8")

    def wf_regulator_csv(self) -> None:
        got = self.wneed("oversight", "owner")
        if not got:
            return
        args = self._reg_args(got[1])
        if not args:
            return self.fail(HTTPStatus.NOT_FOUND, "No establishment.", got[0])
        d = self.regulator_data(*args)
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow([d["banner"]])
        w.writerow([d["statement"]])
        w.writerow([d["source_banner"]])
        w.writerow(["section", "item", "value"])
        w.writerow(["scope", "establishment", d["establishment"]])
        w.writerow(["scope", "period", d["period"]])
        w.writerow(["scope", "as_of", d["as_of"]])
        w.writerow(["logs", "report_log", f'{d["report_log"]["length"]} entries, head {d["report_log"]["head_hash"]}, {d["report_log"]["verification"]}'])
        w.writerow(["logs", "status_log", d["status_log"]["verification"]])
        for k, v in d["indicators"].items():
            w.writerow(["indicator", v["label"], v["value"] + "".join(f"; {n}: {x}" for n, x in v["notes"].items())])
        for k, v in d["flags"].items():
            w.writerow(["flag", k, (v["state"] + (" " + v["text"] if v["text"] else ""))])
        for k, v in d["parameters"].items():
            w.writerow(["parameter", k, v])
        self.wexport(d, "text/csv; charset=utf-8", buf.getvalue())

    # --- Owner setup (T23.11, T23.14) ---------------------------------------------------------------------------------------

    def wf_setup(self) -> None:
        got = self.wneed("owner")
        if not got:
            return
        who, _ = got
        s = self.wstore
        ests, areas, users, cfg = s.establishments(), s.areas(), s.users(), s.config()
        est_opts = "".join(f'<option value="{e}">{esc(v["name"])}</option>' for e, v in ests.items())
        area_opts = "".join(f'<option value="{a}">{esc(ests[v["est_id"]]["name"])}: {esc(v["name"])}</option>' for a, v in areas.items())
        roles = "".join(f'<label class="opt inline"><input type="checkbox" name="roles" value="{r}"> {r}</label>' for r in R.ROLES)
        erows = "".join(f'<tr><td>{esc(v["name"])}</td><td>{"demo" if v["demo"] else ""}</td><td><code>{e}</code></td></tr>' for e, v in ests.items())
        arows = "".join(f'<tr><td>{esc(ests[v["est_id"]]["name"])}</td><td>{esc(v["name"])}</td><td>{len(v["camera_ids"])}</td></tr>' for v in areas.values())
        urows = "".join(f'<tr><td>{esc(u["pseudonym"])}</td><td>{esc(", ".join(u["roles"]))}</td><td>{esc(ests.get(u["est_id"], {}).get("name", ""))}</td>'
                        f'<td>{esc(", ".join(areas[a]["name"] for a in u["area_ids"]))}</td></tr>' for u in users.values())
        params = "".join(f'<label class="opt inline"><code>{k}</code>&nbsp;<input name="{k}" value="{esc(cfg[k])}" size="6"></label>' for k in R.PARAMS)
        demo = s.demo_manifest()
        demo_txt = (f'<p>Demo manifest: seed {demo["seed"]}, source {esc(demo["source_path"])}, {len(demo["runs"])} runs.</p>' if demo else
                    ('<form method="post" action="/wf/setup/demo"><p><label>Demo seed <input name="seed" required pattern="[0-9]+"></label> '
                     '<label>Demo n_flag_min <input name="n_flag_min" size="4"></label> <label>n_flag_min_sm <input name="n_flag_min_sm" size="4"></label></p>'
                     '<button>Run the demo draw (T23.11)</button></form>' if self.server.demo_source else '<p class="muted">No demo source configured for this server.</p>'))
        body = (f'<div class="card"><h2>Establishments</h2><table>{erows}</table><form class="row-form" method="post" action="/wf/setup/est"><input name="name" required placeholder="name"> '
                '<label><input type="checkbox" name="demo" value="yes" checked> demo (simulated)</label> <button>Add</button></form></div>'
                f'<div class="card"><h2>Areas</h2><table>{arows}</table><form class="row-form" method="post" action="/wf/setup/area"><select name="est_id">{est_opts}</select> '
                '<input name="name" required placeholder="area name"> <input name="camera_ids" size="60" placeholder="camera IDs, comma separated"> <button>Add</button></form></div>'
                f'<div class="card"><h2>Users (pseudonyms only)</h2><table>{urows}</table><form class="row-form" style="display:block" method="post" action="/wf/setup/user"><p><input name="pseudonym" required placeholder="pseudonym"></p>'
                f'<p>{roles}</p><p>Establishment (safety_manager) <select name="est_id"><option value="">none</option>{est_opts}</select></p>'
                f'<p>Areas (area_manager) <select name="area_ids" multiple size="4">{area_opts}</select></p>'
                '<p>Local passphrase <input type="password" name="passphrase" required></p><button>Add user</button></form></div>'
                f'<div class="card"><h2>Hours worked</h2><form class="row-form" method="post" action="/wf/setup/hours"><select name="est_id">{est_opts}</select> '
                '<input name="period" placeholder="2026-W47" required> <input name="hours_worked" placeholder="hours" required> <button>Enter</button></form></div>'
                f'<div class="card"><h2>Workflow parameters (T23.14)</h2><form class="row-form" method="post" action="/wf/setup/config">{params}<button>Save as a new store version</button></form></div>'
                f'<div class="card"><h2>Demo draw (T23.11)</h2>{demo_txt}</div>')
        self.wsend("Workflow setup", body, who, alerts=False, admin=True)

    def wf_setup_post(self, what: str) -> None:
        got = self.wneed("owner")
        if not got:
            return
        who, user = got
        f, s = _multi(self._body), self.wstore
        if what == "est":
            s.add_establishment(f.get("name", ""), f.get("demo") == "yes")
        elif what == "area":
            s.add_area(f.get("est_id", ""), f.get("name", ""), [c.strip() for c in f.get("camera_ids", "").split(",") if c.strip()])
        elif what == "user":
            roles = f.get("roles") or []
            areas = f.get("area_ids") or []
            s.add_user(f.get("pseudonym", ""), roles if isinstance(roles, list) else [roles], f.get("est_id") or None,
                       areas if isinstance(areas, list) else [areas], f.get("passphrase", ""))
        elif what == "hours":
            s.add_hours(f.get("est_id", ""), f.get("period", ""), f.get("hours_worked"), user["user_id"])
        elif what == "config":
            p = {}
            for k, v in R.PARAMS.items():
                if k in f:
                    p[k] = int(f[k]) if isinstance(v, int) else (f[k] if isinstance(v, str) else float(f[k]))
            s.set_config(p)
        elif what == "demo":
            from rq1.workflow.demo import draw_demo
            if not re.fullmatch(r"\d+", f.get("seed", "")):
                raise ContractError("ERR-SPEC", "the demo seed is a non-negative integer")
            mins = {k: int(f[k]) for k in ("n_flag_min", "n_flag_min_sm") if f.get(k)}
            draw_demo(s, self.server.demo_source(), int(f["seed"]), mins or None)
        else:
            raise ContractError("ERR-SPEC", "unknown setup form")
        self.redirect("/wf/setup")


class WorkflowServer(ReviewServer):
    def __init__(self, store: WorkflowStore, frames: dict[str, Any], port: int = 0, host: str = HOST, demo_source: Any = None,
                 display_tz: str = D.DEFAULT_TZ) -> None:
        super().__init__(store, frames, port=port, host=host, handler=WorkflowHandler)
        self.wf_clips: dict[str, tuple[str, str]] = {}
        self.demo_source = demo_source
        D.local_text("2026-01-01T00:00:00.000000Z", display_tz)  # an unknown zone fails here, at start-up
        self.display_tz = display_tz  # D-77 O7: a display setting only; never stored


def make_server(store: WorkflowStore, frames: dict[str, Any], port: int = 0, host: str = HOST, demo_source: Any = None,
                display_tz: str = D.DEFAULT_TZ) -> WorkflowServer:
    return WorkflowServer(store, frames, port=port, host=host, demo_source=demo_source, display_tz=display_tz)
