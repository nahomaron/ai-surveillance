"""D-72 (Owner final direction, 30 Nov 2026): the R0 render demonstration source, its store, banner and overlay.

Expected values are recorded hand calculations: frame k of a 10 fps file starts at k / 10 s; a marker drawn at
x = 40 k px in frame k is found there after encoding and decoding; banner headings are the Owner's wording verbatim.
"""
from __future__ import annotations

import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import pytest

from conftest import ROOT, Clock
from test_t23_demo import FakeSource
from rq1.review.registry import StoreRegistry
from rq1.schema.errors import ContractError
from rq1.workflow import rules as R
from rq1.workflow import render_demo as RD
from rq1.workflow.demo import RUNS_PER_FAMILY, draw_demo
from rq1.workflow.store import WorkflowStore

BUILD = ROOT / "research/workflow/demo_render_build.py"


def _store(tmp_path, name="s"):
    reg = StoreRegistry(tmp_path / f"{name}-registry.json")
    reg.register(tmp_path / name)
    return WorkflowStore(tmp_path / name, clock=Clock(), kdf_iterations=1000, registry=reg)


# --- AR-78, AR-79: the store records the render source; a small source takes every run -------------------------------

@pytest.mark.parametrize("path", ["r0_render_oracle", "r0_render_detector_gd", "r0_render_detector_s2"])
def test_render_source_manifest_takes_every_run(tmp_path, video, path):
    class Source(FakeSource):
        pass
    Source.path = path
    s = _store(tmp_path)
    m = draw_demo(s, Source(video), 2026112901, runs_per_family=None)
    assert s._check("demo_manifest", m) is None and m["source_path"] == path
    assert [r["run"] for r in m["runs"]] == [f"run{f}{k}" for f in "ab" for k in range(1, 5)]  # all 8, sorted, none drawn out
    assert len(s.reports()) == 8


def test_default_draw_still_draws_three_per_family(tmp_path, video):
    m = draw_demo(_store(tmp_path), FakeSource(video), 2026112901)
    assert len(m["runs"]) == 2 * RUNS_PER_FAMILY


def test_unknown_source_path_is_refused_by_the_schema(tmp_path, video):
    class Source(FakeSource):
        pass
    Source.path = "made_up_source"
    with pytest.raises(ContractError):
        draw_demo(_store(tmp_path), Source(video), 1, runs_per_family=None)


# --- section 3 banners ---------------------------------------------------------------------------------------------

def test_banner_wording_per_execution_mode():
    assert RD.banner("r0_render_detector_gd").startswith("Detector-based synthetic prototype demonstration. ")
    assert RD.banner("r0_render_detector_s2").startswith("Detector-based synthetic prototype demonstration. ")
    assert RD.banner("r0_render_oracle").startswith("Oracle-perception synthetic prototype demonstration. ")
    assert "not from a detector" in RD.banner("r0_render_oracle")
    assert "not the registered" in RD.banner("r0_render_detector_gd")
    for b in map(RD.banner, ("r0_render_oracle", "r0_render_detector_gd")):
        assert "Not evidence of AI accuracy" in b and "rough camera estimates" in b
    assert RD.banner("t21_oracle") is None and RD.banner(None) is None and RD.banner("r0_render_other") is None


def test_banner_passes_the_wording_linter_inside_its_exempt_block():
    for mode in ("r0_render_oracle", "r0_render_detector_gd"):
        html = f'<div class="card"><div class="source-banner"><strong>{RD.banner(mode)}</strong></div></div>'
        assert R.lint_workflow(html) == []


# --- overlay timing (D-72 R7) ----------------------------------------------------------------------------------------

def _marker_video(path: Path, n: int = 12, fps: int = 10) -> None:
    """Frame k: black, with a white 20 x 20 square at x = 40 k (hand-placed marker)."""
    sys.path.insert(0, str(ROOT / "research/workflow"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("demo_render_build_t", BUILD)
    frames = []
    for k in range(n):
        img = np.zeros((120, 640, 3), np.uint8)
        img[50:70, 40 * k:40 * k + 20] = 255
        p = path.parent / f"m{k:02d}.png"
        import cv2
        cv2.imwrite(str(p), img)
        frames.append(str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.encode(frames, fps, path)


def test_encoded_frame_k_starts_at_k_over_fps_and_shows_marker_k(tmp_path):
    video = tmp_path / "marker.mp4"
    _marker_video(video)
    with av.open(str(video)) as c:
        s = c.streams.video[0]
        got = []
        for k, frame in enumerate(c.decode(video=0)):
            x = int(np.argmax(frame.to_ndarray(format="gray")[60] > 128))
            got.append((k, float(frame.pts * s.time_base), x))
    assert len(got) == 12
    for k, t, x in got:
        assert abs(t - k / 10) < 1e-9  # frame k at k / fps exactly
        assert abs(x - 40 * k) <= 2  # marker of frame k, not k +- 1 (40 px apart)


def test_outline_of_frame_k_is_drawn_at_frame_k_time_only():
    overlay = {"frame_t_tl_s": {str(k): k / 10 for k in range(12)},
               "boxes": {str(k): [{"stitch_id": "sti_a", "class": "person", "box": [40.0 * k, 50.0, 40.0 * k + 20, 70.0]}] for k in range(12)}}
    [o] = RD.outlines(overlay, 0.3, 0.8)
    assert o["label"] == "person (AI)" and o["colour"] == RD.OVERLAY_COLOURS["person"]
    assert [b[0] for b in o["boxes"]] == [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
    for t, x1, *_ in o["boxes"]:
        assert x1 == round(400 * t, 1)  # the box of frame k = t * 10 is the marker of frame k
    # the player picks the box whose time is nearest the displayed frame's media time, within half a frame
    half = 0.5 / 10
    for k in range(3, 9):
        near = [b for b in o["boxes"] if abs(b[0] - k / 10) <= half]
        assert len(near) == 1 and near[0][1] == 40.0 * k


# --- the source fails closed ---------------------------------------------------------------------------------------

def _source_dir(tmp_path: Path) -> Path:
    root = tmp_path / "src"
    (root / "media").mkdir(parents=True)
    video = root / "media" / "c.v.mp4"
    video.write_bytes(b"synthetic video bytes")
    import hashlib
    cam = {"clip": "C1", "family": "A", "rec_id": "rec_x", "camera_id": "cam_x", "video": "media/c.v.mp4",
           "video_sha256": hashlib.sha256(video.read_bytes()).hexdigest(), "video_size": video.stat().st_size,
           **{k: f"art_{k}" for k in ("s0", "s1", "s2", "s3", "s3_stitched", "s4", "s5")}}
    for k in ("s0", "s1", "s2", "s3", "s3_stitched", "s4", "s5"):
        (root / "artifacts" / f"art_{k}").mkdir(parents=True)
    (root / "render_demo_manifest.json").write_text(json.dumps({"perception": "oracle", "configuration": "BL-6", "cameras": [cam]}))
    return root


def test_source_accepts_verified_artifacts_and_matching_video(tmp_path, monkeypatch):
    root = _source_dir(tmp_path)
    monkeypatch.setattr(RD.artifacts, "verify", lambda folder: Path(folder).name)
    src = RD.RenderDemoSource(root)
    assert src.path == "r0_render_oracle" and src.runs_by_family() == {"A": ["C1"]} and src.recordings("C1") == ["rec_x"]


def test_source_refuses_an_artifact_that_does_not_verify(tmp_path, monkeypatch):
    root = _source_dir(tmp_path)
    monkeypatch.setattr(RD.artifacts, "verify", lambda folder: "art_other")
    with pytest.raises(ContractError):
        RD.RenderDemoSource(root)


def test_source_refuses_a_changed_video(tmp_path, monkeypatch):
    root = _source_dir(tmp_path)
    monkeypatch.setattr(RD.artifacts, "verify", lambda folder: Path(folder).name)
    (root / "media" / "c.v.mp4").write_bytes(b"synthetic video bytes, changed")
    with pytest.raises(ContractError):
        RD.RenderDemoSource(root)


def test_source_refuses_a_video_outside_its_root(tmp_path, monkeypatch):
    root = _source_dir(tmp_path)
    m = json.loads((root / "render_demo_manifest.json").read_text())
    (tmp_path / "outside.mp4").write_bytes(b"synthetic video bytes")
    m["cameras"][0]["video"] = "../outside.mp4"
    (root / "render_demo_manifest.json").write_text(json.dumps(m))
    monkeypatch.setattr(RD.artifacts, "verify", lambda folder: Path(folder).name)
    with pytest.raises(ContractError):
        RD.RenderDemoSource(root)


# --- the builder never reaches an SDG store ------------------------------------------------------------------------

@pytest.mark.parametrize("target", ["out/s0_sdg/index.json", "out/t17_sdg/x/frame.parquet", "out/v2/dev/x.json", "data/raw/sdg/members/a"])
def test_builder_refuses_sdg_locations_before_open(target):
    code = (f"import importlib.util as u; s=u.spec_from_file_location('b', {str(BUILD)!r}); m=u.module_from_spec(s); s.loader.exec_module(m)\n"
            f"try:\n    open({str(ROOT / target)!r})\nexcept PermissionError as e:\n    print('REFUSED')\nexcept FileNotFoundError:\n    print('OPENED')")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, env={"PYTHONPATH": str(ROOT / "src")})
    assert out.stdout.strip() == "REFUSED", out.stderr


def test_serve_on_a_render_store_builds_no_sdg_frame(tmp_path, monkeypatch, video):
    from rq1.review import __main__ as cli

    class Source(FakeSource):
        pass
    Source.path = "r0_render_oracle"
    s = _store(tmp_path)
    draw_demo(s, Source(video), 1, runs_per_family=None)
    monkeypatch.setattr(cli, "WorkflowStore", lambda p: s)
    monkeypatch.setattr(cli, "SdgFrame", lambda *a, **k: pytest.fail("SdgFrame built for a render store"))
    seen = {}

    class Server:
        server_address = ("127.0.0.1", 1)

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            pass

    def fake_make(store, frames, port, demo_source):
        seen.update(frames=frames, demo_source=demo_source)
        return Server()
    monkeypatch.setattr(cli, "make_server", fake_make)
    cli.main(["serve", "--store", str(s.root)])
    assert seen == {"frames": {}, "demo_source": None}


def test_demo_users_create_role_play_accounts(tmp_path, video):
    from rq1.review.__main__ import demo_users
    s = _store(tmp_path)
    s.create_owner("owner_demo", "pw")
    draw_demo(s, FakeSource(video), 2026112901)
    demo_users(s, lambda who: f"pw-{who}")
    users = {u["pseudonym"]: u for u in s.users().values()}
    assert users["am_demo"]["roles"] == ["area_manager"] and sorted(users["am_demo"]["area_ids"]) == sorted(s.areas())
    sms = sorted(k for k in users if k.startswith("sm_demo"))
    assert sms == ["sm_demo", "sm_demo2"] and {users[k]["est_id"] for k in sms} == set(s.establishments())
