"""Shared calibrated-camera interface for M1c E1 and E2 measurement (D-67 D6; plan section 3, architecture paragraph).

OpenCV CF-CAM convention as `rq1.substrate.geometry`: x_cam = R x_world + t, pixel = K x_cam / z. World z is up, floor z = 0.
The calibration dict uses the existing S4 field names so that `geometry.full_camera_to_floor` reads the same record.
Exploratory engineering code: nothing here defines a measurand, threshold or criterion.
"""
from __future__ import annotations

import math

import numpy as np


def look_at(position, target, f_px: float, width: int, height: int, cal_id: str = "synthetic") -> dict:
    """Pinhole camera at `position` looking at `target`, image x right and y down, no roll, no distortion."""
    c = np.asarray(position, float)
    z = np.asarray(target, float) - c
    z /= np.linalg.norm(z)
    x = np.cross(z, [0.0, 0.0, 1.0])
    if np.linalg.norm(x) < 1e-9:  # looking straight down: image x along world +x
        x = np.array([1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    r = np.vstack([x, y, z])
    t = -r @ c
    k = np.array([[f_px, 0, width / 2], [0, f_px, height / 2], [0, 0, 1.0]])
    return {"calibration_tier": "full_camera", "cal_id": cal_id, "world_frame_id": "synthetic_floor",
            "intrinsics_K": k.ravel().tolist(), "R_cam_from_world": r.ravel().tolist(), "t_cam_from_world_m": t.tolist(),
            "distortion_model": "none", "width": width, "height": height}


def matrices(cal: dict):
    return (np.array(cal["intrinsics_K"], float).reshape(3, 3), np.array(cal["R_cam_from_world"], float).reshape(3, 3),
            np.array(cal["t_cam_from_world_m"], float))


def centre(cal: dict) -> np.ndarray:
    _, r, t = matrices(cal)
    return -r.T @ t


def project(cal: dict, points) -> tuple[np.ndarray, np.ndarray]:
    """Pixels (n, 2) and depth (n,) of world points (n, 3). Points behind the camera get depth <= 0."""
    k, r, t = matrices(cal)
    pc = np.asarray(points, float) @ r.T + t
    depth = pc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        uv = (pc @ k.T)[:, :2] / depth[:, None]
    return uv, depth


def in_image(cal: dict, uv: np.ndarray, depth: np.ndarray) -> np.ndarray:
    return (depth > 0) & (uv[:, 0] >= 0) & (uv[:, 0] < cal["width"]) & (uv[:, 1] >= 0) & (uv[:, 1] < cal["height"])


def ray(cal: dict, pixel) -> tuple[np.ndarray, np.ndarray]:
    k, r, _ = matrices(cal)
    d = r.T @ np.linalg.solve(k, np.array([pixel[0], pixel[1], 1.0]))
    return centre(cal), d / np.linalg.norm(d)


def to_plane(cal: dict, pixel, z: float = 0.0):
    """Intersection of the pixel ray with the horizontal plane at height z, or None when parallel or behind."""
    c, d = ray(cal, pixel)
    if abs(d[2]) < 1e-12:
        return None
    s = (z - c[2]) / d[2]
    return None if s <= 0 else c + s * d


def height_on_vertical(cal: dict, pixel, floor_xy) -> float | None:
    """Height h minimising the image distance between `pixel` and the projection of (x, y, h) (closed form, linear in h).

    Projection of (x, y, h): u = (a + h b) / (c + h d) per image axis. The least-squares h over both axes is solved by
    Gauss-Newton from h = 0, which converges in a few steps because the residual is smooth and monotone in h."""
    h = 0.0
    for _ in range(20):
        p0 = np.array([[floor_xy[0], floor_xy[1], h], [floor_xy[0], floor_xy[1], h + 1e-4]])
        uv, depth = project(cal, p0)
        if (depth <= 0).any():
            return None
        jac = (uv[1] - uv[0]) / 1e-4
        res = uv[0] - np.asarray(pixel, float)
        step = -float(jac @ res) / float(jac @ jac)
        h += step
        if abs(step) < 1e-7:
            break
    return h


def triangulate(cals: list[dict], pixels: list) -> np.ndarray:
    """Linear (DLT) triangulation of one point from two or more calibrated views."""
    rows = []
    for cal, (u, v) in zip(cals, pixels):
        k, r, t = matrices(cal)
        p = k @ np.hstack([r, t[:, None]])
        rows += [u * p[2] - p[0], v * p[2] - p[1]]
    _, _, vt = np.linalg.svd(np.asarray(rows))
    x = vt[-1]
    return x[:3] / x[3]


def perturbed(cal: dict, tilt_deg: float = 0.0, height_scale: float = 1.0) -> dict:
    """The calibration an estimator would hold under a tilt error (about the camera x axis) and a camera height error."""
    k, r, t = matrices(cal)
    c = centre(cal)
    c = np.array([c[0], c[1], c[2] * height_scale])
    a = math.radians(tilt_deg)
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    r2 = rx @ r
    out = dict(cal)
    out["R_cam_from_world"] = r2.ravel().tolist()
    out["t_cam_from_world_m"] = (-r2 @ c).tolist()
    return out


def ray_box_hit(origin: np.ndarray, targets: np.ndarray, lo: np.ndarray, hi: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """For each target, whether the segment origin -> target passes through the axis-aligned box [lo, hi] (slab test),
    excluding the target's own end: used for occlusion of a landmark by another solid."""
    d = targets - origin
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (lo - origin) / d
        t2 = (hi - origin) / d
    tmin = np.nanmax(np.where(np.isnan(np.minimum(t1, t2)), -np.inf, np.minimum(t1, t2)), axis=1)
    tmax = np.nanmin(np.where(np.isnan(np.maximum(t1, t2)), np.inf, np.maximum(t1, t2)), axis=1)
    return (tmax >= np.maximum(tmin, 0.0)) & (tmin < 1.0 - eps)
