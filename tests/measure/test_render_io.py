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


@pytest.mark.parametrize("asset", ["calibration", "view", "frame"])
def test_inference_checks_each_path(tmp_path, asset):
    root = _clip(tmp_path)
    if asset == "calibration":
        path = root / "inference/calibration.json"
        path.unlink()
    elif asset == "view":
        path = root / "inference/ceiling"
        (path / "frame_0000.png").unlink()
        path.rmdir()
    else:
        path = root / "inference/ceiling/frame_0000.png"
        path.unlink()
    path.symlink_to(root / "reference/landmarks.json")
    with pytest.raises(render_io.PrivilegedPath):
        render_io.load_inference(root)


def test_scaled_calibration_uses_rgb_pixel_coordinates(tmp_path):
    root = _clip(tmp_path)
    path = root / "inference/calibration.json"
    data = json.loads(path.read_text())
    data["resolution_percentage"] = 50
    data["cameras"]["ceiling"] = {"width": 1920, "height": 1080,
                                   "intrinsics_K": [1200, 0, 960, 0, 1200, 540, 0, 0, 1]}
    path.write_text(json.dumps(data))
    cam = render_io.load_inference(root)["cameras"]["ceiling"]
    assert (cam["width"], cam["height"]) == (960, 540)
    assert cam["intrinsics_K"] == [600, 0, 480, 0, 600, 270, 0, 0, 1]
