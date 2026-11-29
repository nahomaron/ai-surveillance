"""Read deployment-equivalent render inputs. Run inference on an input-only staging tree."""
from __future__ import annotations

import json
from pathlib import Path

PRIVILEGED = ("reference", "sim")


class PrivilegedPath(PermissionError):
    pass


def guard_inference_path(path) -> Path:
    path = Path(path).absolute()
    resolved = path.resolve()
    if any(part in PRIVILEGED for candidate in (path, resolved) for part in candidate.parts):
        raise PrivilegedPath(f"inference may not read simulator-derived material: {path}")
    return resolved


def _within(root, path):
    resolved = guard_inference_path(path)
    if not resolved.is_relative_to(root):
        raise PrivilegedPath(f"inference path escapes its input directory: {path}")
    return resolved


def _frame_calibration(cal, percent):
    """Convert the R0 exporter’s full-resolution calibration to RGB pixel coordinates."""
    if percent == 100:
        return cal
    width, height = cal["width"], cal["height"]
    out_width, out_height = width * percent // 100, height * percent // 100
    intrinsics = cal["intrinsics_K"]
    return {**cal, "width": out_width, "height": out_height,
            "intrinsics_K": [v * factor for v, factor in zip(
                intrinsics, [out_width / width] * 3 + [out_height / height] * 3 + [1] * 3, strict=True)]}


def load_inference(clip_dir) -> dict:
    """Calibration, timestamps and contained RGB paths from <clip>/inference."""
    clip = guard_inference_path(clip_dir)
    root = _within(clip, clip / "inference")
    cal = json.loads(_within(root, root / "calibration.json").read_text())
    percent = cal.get("resolution_percentage", 100)
    if type(percent) is not int or not 1 <= percent <= 100:
        raise ValueError("Invalid render resolution percentage")
    cameras, frames = {}, {}
    for view, settings in cal["cameras"].items():
        if view in {"", ".", ".."} or Path(view).name != view:
            raise PrivilegedPath(f"Invalid camera directory: {view}")
        folder = _within(root, root / view)
        frames[view] = sorted(str(_within(root, p)) for p in folder.glob("frame_*.png"))
        cameras[view] = _frame_calibration(settings, percent)
    return {"fps": cal["fps"], "t_s": {int(k): v for k, v in cal["t_s"].items()}, "cameras": cameras, "frames": frames}


def load_reference(clip_dir) -> dict:
    """Evaluation only: the simulator-derived landmark reference."""
    return json.loads((Path(clip_dir) / "reference/landmarks.json").read_text())
