"""D-77 (V-04): how the workflow pages show stored values to a manager. Display only.

Nothing here is stored, logged or exported. Times are stored in UTC; the pages show them in the site's time zone (a server
option, `--display-tz`). Distances are the T23.24 combined value, rounded for display only (an exact half rounds down,
toward the smaller distance: Owner, 1 Dec 2026). Labels map stored codes to the plain words of the approved inventory
`research/workflow/V-04_ui_text_inventory.md`; the posted and stored codes are unchanged.
"""
from __future__ import annotations

import html
import math
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from rq1.schema.errors import ContractError
from rq1.workflow import rules as R

DEFAULT_TZ = "America/New_York"  # D-77 O7

# --- time ----------------------------------------------------------------------------------------------------------------

def local_text(utc_text: str, tz: str) -> str:
    """A stored UTC time as the site reads it, for example "Tue 1 Dec, 9:42 PM"."""
    d = R.parse_utc(utc_text).astimezone(ZoneInfo(tz))
    hour = d.hour % 12 or 12
    return f"{d:%a} {d.day} {d:%b}, {hour}:{d:%M} {'AM' if d.hour < 12 else 'PM'}"


def local_input(utc_text: str, tz: str) -> str:
    """A stored UTC time as the value of a local date-and-time box (YYYY-MM-DDTHH:MM:SS, site time)."""
    return R.parse_utc(utc_text).astimezone(ZoneInfo(tz)).strftime("%Y-%m-%dT%H:%M:%S")


def local_to_utc(text: str, tz: str) -> str:
    """A site-local date and time typed in a form, as the UTC text the form posted at dad3eae (YYYY-MM-DDTHH:MM:SS).
    A time that happens twice (clocks go back) or never (clocks go forward) is refused, never guessed (D-77 R5)."""
    value = str(text or "").strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            naive = datetime.strptime(value, fmt)
            break
        except ValueError:
            continue
    else:
        raise ContractError("ERR-SPEC", "Enter the date and time as shown in the box, for example 2026-12-01 09:42.")
    zone = ZoneInfo(tz)
    first, second = naive.replace(tzinfo=zone, fold=0), naive.replace(tzinfo=zone, fold=1)
    if first.utcoffset() != second.utcoffset():
        if first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != naive:
            raise ContractError("ERR-SPEC", "That time doesn't exist because the clocks go forward. Check the time.")
        raise ContractError("ERR-SPEC", "That time happens twice when the clocks go back. Enter a time outside that hour, "
                                        "or use the hour before or after.")
    return first.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def waiting_text(seconds: float) -> str:
    """How long an item has waited in its current state (real time, CR-030.4)."""
    minutes = max(0, int(seconds // 60))
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    if hours < 48:
        return f"{hours} h"
    return f"{hours // 24} days"


# --- distance (T23.24 combined value; R5) ------------------------------------------------------------------------------------

def distance_text(value_m: float) -> str:
    """Nearest 0.5 m; an exact half rounds down (toward the smaller distance). Below 0.5 m: "under 0.5 m"."""
    if value_m < 0.5:
        return "under 0.5 m (estimate)"
    halves = math.floor(value_m * 2)
    if value_m * 2 - halves > 0.5 + 1e-9:
        halves += 1
    return f"about {halves / 2:g} m (estimate)"


def closest_distance(comb: dict[str, Any]) -> str:
    if comb["combined"] is not None:
        return distance_text(comb["combined"]["value_m"])
    if comb["text"] in (R.NOT_COMBINED, R.NOT_RECORDED):
        return "No single estimate"
    return "Not available"


def closest_reason(comb: dict[str, Any]) -> str:
    """The plain reason, for Technical details."""
    if comb["combined"] is not None:
        return "The smallest of the cameras' estimates, rounded for display."
    if comb["text"] == R.NOT_COMBINED:
        return "The cameras estimate distance in different ways, so their values are not combined."
    if comb["text"] == R.NOT_RECORDED:
        return "Not every camera recorded how it estimated distance, so the values are not combined."
    return "The cameras could not estimate the distance."


# --- labels ----------------------------------------------------------------------------------------------------------------

AI_TEXT = {"candidate near miss": ("Possible near miss", "nm"), "candidate contact": ("Possible contact", "ct"),
           "candidate, undetermined": ("Unclear – needs your review", "ud")}
UD_HINT = "The system could not decide, often because the cameras could not fully see the closest moment."
ROLE_TEXT = {"area_manager": "Area manager", "safety_manager": "Safety manager", "worker": "Worker", "oversight": "Oversight",
             "owner": "Owner", "c_layer_reviewer": "Reviewer", "adjudicator": "Adjudicator"}
STATE_TEXT = {"pending_am": "Waiting for area manager", "pending_sm": "Waiting for safety manager", "recorded": "Recorded",
              "closed_rejected": "Rejected", "closed_duplicate": "Duplicate", "closed_split": "Split into separate reports"}
KIND_TEXT = {"near_miss": "Near miss", "incident": "Incident"}
LABEL_TYPE = {"nm": "Near miss", "ct": "Incident (contact)"}
LABEL_CLOSE = {"not_hazardous": "Not a hazard", "ud": "Unclear", "unsure": "Unclear"}
REJECT_TEXT = {"not_hazardous": "Not a hazard", "no_person_or_no_forklift": "No person or no forklift in view",
               "cannot_tell_from_video": "Can't tell from the video", "other": "Other"}
CONFIDENCE_TEXT = {"3.0": "Very sure", "2.0": "Fairly sure", "1.0": "Not very sure"}
OBS_TEXT = {"": "Not set", "observable": "Yes", "not_observable": "No", "undetermined": "Not sure"}
GROUP_TEXT = {"one_interaction": "Yes, one event", "cannot_tell": "Can't tell"}
FACTOR_TEXT = {"speed": "Speed", "visibility": "Visibility", "blind corner": "Blind corner", "pedestrian route": "Pedestrian route",
               "load obstructing view": "Load blocking the view", "training": "Training", "procedure": "Procedure", "other": "Other"}
RECORDABLE_TEXT = {"yes": "Yes", "no": "No", "undetermined": "Not yet determined"}
CRITERIA_TEXT = {"death": "Death", "days_away": "Days away from work", "restricted_or_transfer": "Job restriction or transfer",
                 "medical_treatment_beyond_first_aid": "Medical treatment beyond first aid",
                 "loss_of_consciousness": "Loss of consciousness",
                 "significant_diagnosed": "Significant injury or illness diagnosed by a doctor"}
WITHDRAW_TEXT = {"classification_changed": "Classification changed", "entered_in_error": "Entered in error",
                 "event_not_work_related": "Not work-related", "other": "Other"}
YESNO_TEXT = {"": "Not given", "yes": "Yes", "no": "No"}
EVASIVE_TEXT = {"true": "seen by the system in at least one clip", "false": "not seen by the system", "unknown": "Couldn't tell"}


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def ai_chips(ai_label: str) -> str:
    """The AI label as chips. Each chip is two elements, "AI ·" and the phrase, so a whitelisted phrase is the whole text
    of its element (R4, Q2). A group with several labels shows one chip per label, in the stored order."""
    out = []
    for part in (ai_label or "").split(" and "):
        text, cls = AI_TEXT.get(part, (part, "other"))
        out.append(f'<span class="chip-ai chip-{cls}"><span class="chip-src">AI ·</span><span class="chip-text">{esc(text)}</span></span>')
    return '<span class="chips">' + "".join(out) + "</span>"


def human_chip() -> str:
    return '<span class="chip-human"><span class="chip-text">Reported by a person</span></span>'


def type_line(kind: str, text: str | None = None) -> str:
    """"Type:" and its value as separate elements (R4, Q2)."""
    return (f'<span class="type-line"><span class="type-k">Type:</span><span class="type-v">{esc(text or KIND_TEXT.get(kind, kind))}'
            '</span></span>')


def state_pill(state: str) -> str:
    return f'<span class="pill s-{esc(state)}">{esc(STATE_TEXT.get(state, state))}</span>'


def person(pseudonym: str, roles: list[str] | str | None) -> str:
    """"am_demo · Area manager"."""
    names = [ROLE_TEXT.get(r, r) for r in ([roles] if isinstance(roles, str) else roles or [])]
    return f"{pseudonym} · {', '.join(names)}" if names else pseudonym


# --- Activity (the report log in plain words) --------------------------------------------------------------------------------

def activity(e: dict[str, Any], who: str, tz: str) -> str:
    """One report-log entry as a timeline line. The raw rows stay in Technical details."""
    role = R.entry_role(e)
    actor = f"{who} ({ROLE_TEXT[role]})" if role in ROLE_TEXT else who
    a, label = e["action"], e.get("label")
    tail = ""
    if a == "create_ai":
        text = "The AI raised this alert"
    elif a == "create_human":
        text = f"{who} reported this"
    elif a in ("am_approve", "sm_overturn"):
        text = f"{actor} {'confirmed this report' if a == 'am_approve' else 'overturned the rejection'} ·"
        tail = type_line("", LABEL_TYPE.get(label, label or ""))
    elif a == "am_reject":
        text = f"{actor} rejected this alert · reason: {REJECT_TEXT.get(e.get('reason') or '', e.get('reason') or '')}"
    elif a == "am_duplicate":
        text = f"{actor} marked it as a duplicate"
    elif R.is_split(e):
        text = f"{actor} split it into separate reports"
    elif a == "sm_uphold":
        text = f"{actor} upheld the rejection"
    elif a == "sm_reclassify":
        text = f"{actor} closed it as {LABEL_CLOSE.get(label or '', label or '')}"
    elif a == "sm_reopen":
        text = f"{actor} reopened it"
    elif a == "sm_confirm_duplicate":
        text = f"{actor} confirmed it is a duplicate"
    elif a == "edit_fields":
        n = len(e["field_changes"])
        text = f"{who} edited details ({n} field{'s' if n != 1 else ''})"
    elif a == "set_recordability":
        import json
        rec = json.loads(e["field_changes"]["recordability"]["after"])
        text = f"{actor} set recordability: {RECORDABLE_TEXT.get(rec['recordable'], rec['recordable'])}"
    elif a == "withdraw_recordability":
        text = f"{actor} withdrew the recordability decision"
    elif a == "sm_note":
        text = f"{actor} added a note"
    else:
        text = f"{actor} {a.replace('_', ' ')}"
    when = local_text(e["created_utc"], tz)
    return f'<li><span class="when">{esc(when)}</span><span class="what"> — {esc(text)}</span>{tail}</li>'
