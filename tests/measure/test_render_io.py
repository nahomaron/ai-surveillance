"""D-71.1 separation: the inference reader refuses simulator-derived paths."""
import json

import pytest

from rq1.measure import render_io


def _clip(tmp_path):
    (tmp_path / "inference/ceiling").mkdir(parents=True)
    (tmp_path / "inference/ceiling/frame_0000.png").write_bytes(b"")
    (tmp_path / "inference/calibration.json").write_text(json.dumps({"fps": 10, "t_s": {"0": 0.0}, "cameras": {"ceiling": {}}}))
    (tmp_path / "reference").mkdir()
    (tmp_path / "reference/landmarks.json").write_text(json.dumps({"rows": []}))
    return tmp_path


def test_inference_reader_returns_inference_material_only(tmp_path):
    got = render_io.load_inference(_clip(tmp_path))
    assert got["fps"] == 10 and got["t_s"] == {0: 0.0}
    assert all("/inference/" in p for p in got["frames"]["ceiling"])
    assert set(got) == {"fps", "t_s", "cameras", "frames"}


@pytest.mark.parametrize("sub", ["reference/landmarks.json", "sim/scene_spec.json", "reference/masks/ceiling"])
def test_inference_guard_refuses_privileged_paths(tmp_path, sub):
    with pytest.raises(render_io.PrivilegedPath):
        render_io.guard_inference_path(tmp_path / sub)


def test_a_clip_nested_under_a_privileged_folder_is_refused(tmp_path):
    with pytest.raises(render_io.PrivilegedPath):
        render_io.load_inference(_clip(tmp_path / "reference" / "clip"))
