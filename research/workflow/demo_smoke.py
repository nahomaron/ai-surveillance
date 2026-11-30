"""D-72: end-to-end smoke check of a built render demo store over real HTTP on 127.0.0.1.

Signs in as the area manager, opens the inbox and each report page, checks the banner, the overlay data and that the
video streams, and that no page holds an external URL. Read-only: it takes no action on a report.

  PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/demo_smoke.py <store> <am pseudonym> <passphrase>
"""
from __future__ import annotations

import http.client
import json
import re
import sys
import threading
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from rq1.workflow.server import make_server  # noqa: E402
from rq1.workflow.store import WorkflowStore  # noqa: E402


class Client:
    def __init__(self, port):
        self.port, self.cookie = port, ""

    def req(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = dict(headers or {})
        if self.cookie:
            h["Cookie"] = self.cookie
        if body is not None:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        raw = r.read()
        if r.getheader("Set-Cookie"):
            self.cookie = r.getheader("Set-Cookie").split(";")[0]
        c.close()
        return r.status, dict(r.getheaders()), raw


def main(store_dir, pseudonym, passphrase):
    store = WorkflowStore(Path(store_dir))
    server = make_server(store, {}, port=0, demo_source=None)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    assert server.server_address[0] == "127.0.0.1"
    cl = Client(port)
    profile = next(p["profile_id"] for p in store.profiles() if p["pseudonym"] == pseudonym)
    st, _, _ = cl.req("POST", "/login", urlencode({"profile": profile, "passphrase": passphrase}))
    assert st in (302, 303), st
    st, _, inbox = cl.req("GET", "/wf/inbox")
    inbox = inbox.decode()
    assert st == 200, st
    ids = sorted(set(re.findall(r"/wf/report/(rpt_[0-9a-f-]+)", inbox)))
    out = {"reports_in_inbox": len(ids), "pages": []}
    for rid in ids:
        st, _, html = cl.req("GET", f"/wf/report/{rid}")
        html = html.decode()
        assert st == 200, (rid, st)
        assert re.search(r"https?://(?!127\.0\.0\.1)", html) is None, "external URL in page"
        outlines = json.loads(re.search(r'<script type="application/json" id="outlines">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
        clip = re.search(r'<video id="clip" src="([^"]+)"', html).group(1)
        st, hdr, raw = cl.req("GET", clip, headers={"Range": "bytes=0-1023"})
        out["pages"].append({"report": rid[-12:], "banner": "synthetic prototype demonstration" in html, "outline_tracks": len(outlines),
                             "outline_boxes": sum(len(o["boxes"]) for o in outlines), "labels": sorted({o.get("label") for o in outlines}),
                             "clip_status": st, "clip_type": hdr.get("Content-Type"), "clip_bytes": len(raw),
                             "candidate_wording": "Candidate" in html or "candidate" in html})
    server.shutdown()
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
