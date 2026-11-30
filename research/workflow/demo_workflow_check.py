"""D-72: drive the manager workflow end to end over HTTP on a TRIAL render store (never a rehearsal or live store).

Area manager approves the first report (nm) and rejects the second (cannot_tell_from_video); the safety manager
upholds the rejection. Then both hash chains must verify.

  PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/demo_workflow_check.py <trial store> <am pw> <sm pw>
"""
from __future__ import annotations

import json
import re
import sys
import threading
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from demo_smoke import Client  # noqa: E402
from rq1.workflow.server import make_server  # noqa: E402
from rq1.workflow.store import WorkflowStore  # noqa: E402


def main(store_dir, am_pw, sm_pw):
    if any(k in Path(store_dir).name for k in ("rehearsal", "live")):
        raise SystemExit("refused: this check acts on reports; use a trial store")
    store = WorkflowStore(Path(store_dir))
    srv = make_server(store, {}, port=0, demo_source=None)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def client(name, pw):
        c = Client(srv.server_address[1])
        pid = next(p["profile_id"] for p in store.profiles() if p["pseudonym"] == name)
        c.req("POST", "/login", urlencode({"profile": pid, "passphrase": pw}))
        return c

    am = client("am_demo", am_pw)
    ids = sorted(set(re.findall(r"/wf/report/(rpt_[0-9a-f-]+)", am.req("GET", "/wf/inbox")[2].decode())))
    first, second = ids[0], ids[1]
    multi = len(store.report(first).members) > 1
    form = {"action": "am_approve", "label": "nm", "confidence": "2.0", "rationale": "Role-play check: forklift passes close to the person."}
    if multi:
        form["group_resolution"] = "one_interaction"
    st1 = am.req("POST", f"/wf/report/{first}/act", urlencode(form))[0]
    st2 = am.req("POST", f"/wf/report/{second}/act", urlencode({"action": "am_reject", "reason": "cannot_tell_from_video",
                                                                 "rationale": "Role-play check: the closest moment is hidden."}))[0]
    sm = client("sm_demo", sm_pw)
    queue = sm.req("GET", "/wf/queue")[2].decode()
    st3 = sm.req("POST", f"/wf/report/{second}/act", urlencode({"action": "sm_uphold", "note": "Role-play check: agree."}))[0]
    out = {"approve_status": st1, "reject_status": st2, "rejected_in_sm_queue": second in queue, "uphold_status": st3,
           "states": {first[-12:]: store.report(first).state, second[-12:]: store.report(second).state},
           "verification": store.verify()}
    srv.shutdown()
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
