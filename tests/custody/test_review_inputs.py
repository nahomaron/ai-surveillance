"""D-72 coverage with temporary stand-ins for protected files and IDs."""
import http.client
import json
import os
import threading

import pytest

from rq1.custody import closed_lineage as custody
from rq1.review.frame import SdgFrame
from rq1.review.registry import StoreRegistry
from rq1.review.store import Store
from rq1.schema.errors import ContractError
from rq1.workflow.clips import frame_hashes
from rq1.workflow.demo import SdgDemoSource
from rq1.workflow.server import make_server
from rq1.workflow.store import WorkflowStore


@pytest.mark.parametrize("field,ids", [
    ("recording_id", custody.closed_recordings),
    ("run", custody.closed_runs),
    ("s5_artifact_id", custody.closed_artifacts),
])
def test_store_rejects_every_registered_identifier(tmp_path, field, ids):
    registry = StoreRegistry(tmp_path / "registry.json")
    root = tmp_path / "store"
    registry.register(root)
    store = WorkflowStore(root, registry=registry)
    for protected in sorted(ids()):
        episode = {"ep_id": "fixture", "recording_id": "rec_fixture", field: protected}
        with pytest.raises(ContractError, match="ERR-LEAKAGE|D-66"):
            store.register_episode(episode)
    assert not (root / "wf_episode.jsonl").exists()


@pytest.fixture
def aliases(tmp_path):
    closed = tmp_path / sorted(custody.closed_recordings())[0]
    closed.write_bytes(b"synthetic marker")
    symlink = tmp_path / "symlink.mp4"
    symlink.symlink_to(closed)
    hardlink = tmp_path / "hardlink.mp4"
    os.link(closed, hardlink)
    step = tmp_path / "step"
    step.mkdir()
    return closed, symlink, hardlink, step / ".." / closed.name, tmp_path / closed.name.upper()


def test_decode_denies_aliases_before_open(aliases, monkeypatch):
    monkeypatch.setattr("rq1.workflow.clips.av.open", lambda *_: pytest.fail("decoder opened a protected file"))
    for path in aliases:
        with pytest.raises(ContractError, match="ERR-LEAKAGE|D-66"):
            frame_hashes(path, 0, 1)


@pytest.mark.parametrize("route", ["clip", "wf/clip"])
def test_video_requests_deny_aliases_and_unknown_tokens(tmp_path, aliases, route):
    registry = StoreRegistry(tmp_path / "registry.json")
    root = tmp_path / "store"
    registry.register(root)
    store = WorkflowStore(root, registry=registry, kdf_iterations=1)
    store.create_owner("Fixture owner", "fixture")
    server = make_server(store, {})
    worker = threading.Thread(target=server.serve_forever)
    worker.start()

    def request(method, path, cookie=None, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        try:
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
            if cookie:
                headers["Cookie"] = cookie
            conn.request(method, path, body, headers)
            response = conn.getresponse()
            return response.status, response.getheader("Set-Cookie"), response.read()
        finally:
            conn.close()

    try:
        _, cookie, _ = request("POST", "/login", body="profile=owner&passphrase=fixture")
        assert cookie
        assert request("GET", f"/{route}/unknown", cookie)[0] == 404
        for path in aliases:
            target = {"recording_id": "rec_fixture", "video": str(path)}
            if route == "wf/clip":
                server.wf_clips["synthetic"] = (str(path), "owner")
            else:
                folder = root / "batches" / "rvb_fixture"
                folder.mkdir(exist_ok=True)
                (folder / "targets.json").write_text(json.dumps({"ep": target}))
                server.clips["synthetic"] = ("rvb_fixture", "ep", "owner")
            for method in ("GET", "HEAD"):
                status, _, body = request(method, f"/{route}/synthetic", cookie)
                assert status == 400
                assert b"synthetic marker" not in body
    finally:
        server.shutdown()
        worker.join(timeout=5)
        server.server_close()


def test_frame_denies_closed_base_before_parsing(tmp_path, monkeypatch):
    freeze = tmp_path / "docs/preregistration/freeze_record.json"
    counts = tmp_path / "research/datasets/part3/t17_counts_sdg.json"
    index = tmp_path / "out/s0_sdg/index.json"
    for file, content in [(freeze, {"split": {"sdg_validation_runs": []}}),
                          (counts, {"cameras": []}), (index, [])]:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(content))
    base = tmp_path / "out/m1a/run1/sdg" / sorted(custody.closed_recordings())[0] / "base.json"
    base.parent.mkdir(parents=True)
    base.write_text("must be refused before parsing")
    original = type(base).read_text

    def read_text(path, *args, **kwargs):
        assert path != base, "closed base metadata was opened"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(type(base), "read_text", read_text)
    with pytest.raises(ContractError, match="ERR-LEAKAGE|D-66"):
        SdgFrame(tmp_path)


def test_store_does_not_read_external_batch_file(tmp_path):
    registry = StoreRegistry(tmp_path / "registry.json")
    root = tmp_path / "store"
    registry.register(root)
    store = Store(root, registry=registry)
    external = tmp_path / "external"
    external.mkdir()
    (external / "targets.json").write_text("{}")
    (root / "batches" / "alias").symlink_to(external, target_is_directory=True)
    with pytest.raises(ContractError, match="ERR-LEAKAGE"):
        store.targets("alias")


def test_demo_refuses_mixed_s0_before_parquet_read(monkeypatch):
    source = object.__new__(SdgDemoSource)
    source.validation_runs = ["fixture_validation"]
    source.index = {
        "rec_allowed": {"run": "fixture_validation", "dataset": "sdg", "s0": "art_mixed"},
        "rec_closed": {"run": sorted(custody.closed_runs())[0], "dataset": "sdg", "s0": "art_mixed"},
    }
    monkeypatch.setattr(source, "_table", lambda *args, **kwargs: pytest.fail("opened mixed S0"))
    with pytest.raises(ContractError, match="validation-only S0"):
        source._families()


def test_demo_refuses_closed_or_unknown_recording_before_artifact_read(monkeypatch):
    source = object.__new__(SdgDemoSource)
    source.validation_runs = []
    source.index = {}
    monkeypatch.setattr(source, "_table", lambda *args, **kwargs: pytest.fail("opened an unauthorized artifact"))
    for rec in (sorted(custody.closed_recordings())[0], "rec_unknown"):
        with pytest.raises(ContractError, match="ERR-LEAKAGE"):
            source.camera(rec)
