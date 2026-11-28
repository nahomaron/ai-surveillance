"""M1c E1/E2 geometry estimators on observations only (pixels, timestamps, calibration, declared class dimensions).

No function here receives a world position, a visibility truth flag or a simulator field. The screen driver passes
`Observation` records, whose fields are listed in `OBSERVATION_FIELDS`, and a test pins that list.
Exploratory engineering methods for the M1c.1 comparison. None of them is a contract method except `box_raw` and
`box_t24`, which call the existing S4 functions unchanged (T24.1-T24.3 with the frozen v2 values).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from rq1.measure import camera
from rq1.substrate import geometry

OBSERVATION_FIELDS = ("view", "frame", "t_s", "cls", "box_px", "landmarks_px")


@dataclass(frozen=True)
class Observation:
    view: str
    frame: int
    t_s: float
    cls: str                       # "person" | "forklift" | "load"
    box_px: tuple | None           # (x0, y0, x1, y1) visible box, None when not detected
    landmarks_px: dict             # landmark name -> (u, v), visible landmarks only


@dataclass(frozen=True)
class Declared:
    """Deployment-equivalent class knowledge: dimensions and landmark layout in the object frame (x forward, y left)."""
    fork_length_m: float = 3.03
    fork_width_m: float = 1.13
    wheels: tuple = (("wheel_fl", 0.80, 0.565), ("wheel_fr", 0.80, -0.565), ("wheel_rl", -0.80, 0.565), ("wheel_rr", -0.80, -0.565))
    load_length_m: float = 1.2
    load_width_m: float = 1.0
    load_offset_m: float = 2.115      # load centre ahead of the forklift centre: L/2 + 0.6
    t24_offset_m: float = 1.00        # frozen v2 T24 values (research/preregistration/v2_values.py)
    t24_taper_m: float = 2.0
    s_max_m_per_px: float = 0.1


def bottom_centre(box) -> tuple[float, float]:
    return ((box[0] + box[2]) / 2.0, box[3])


def box_raw(cal: dict, obs: Observation):
    """Historical v1 box anchor: bottom-centre of the box to the floor (geometry.full_camera_to_floor)."""
    if obs.box_px is None:
        return None
    return geometry.full_camera_to_floor(cal, bottom_centre(obs.box_px))


def box_t24(cal: dict, obs: Observation, d: Declared = Declared()):
    """Frozen v2 path: the T24.2 resolution gate on every class, and the T24.1 (c) anchor shift on the forklift only."""
    if obs.box_px is None:
        return None
    foot = bottom_centre(obs.box_px)
    xy = geometry.full_camera_to_floor(cal, foot)
    if xy is None:
        return None
    if geometry.resolution_gated(geometry.floor_resolution(cal, foot), d.s_max_m_per_px):
        return None
    if obs.cls == "forklift":
        xy = geometry.anchor_centre(xy, geometry.camera_floor_centre(cal), d.t24_offset_m, d.t24_taper_m)
    return xy


def floor_points(cal: dict, obs: Observation) -> dict:
    out = {}
    for name, px in obs.landmarks_px.items():
        hit = camera.to_plane(cal, px, 0.0)
        if hit is not None:
            out[name] = hit[:2]
    return out


def landmark_mean(points: dict):
    """Mean of the visible floor landmarks (feet or wheel contacts)."""
    if not points:
        return None
    a = np.array(list(points.values()))
    return tuple(a.mean(axis=0))


def rigid_floor_pose(points: dict, model: dict):
    """(x, y, yaw) of a rigid layout with known landmark identities from >= 2 floor points (2D Kabsch)."""
    names = sorted(set(points) & set(model))
    if len(names) < 2:
        return None
    p = np.array([model[n] for n in names], float)
    q = np.array([points[n] for n in names], float)
    pc, qc = p.mean(0), q.mean(0)
    h = (p - pc).T @ (q - qc)
    yaw = math.atan2(h[0, 1] - h[1, 0], h[0, 0] + h[1, 1])
    r = np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])
    t = qc - r @ pc
    return float(t[0]), float(t[1]), yaw


def wheel_model(d: Declared = Declared()) -> dict:
    return {n: (x, y) for n, x, y in d.wheels}


def fused_floor_points(cals: dict, obs_by_view: dict) -> dict:
    """Two-view landmark positions: DLT triangulation where both views see a landmark, else the single-view floor point."""
    names = set().union(*(o.landmarks_px for o in obs_by_view.values())) if obs_by_view else set()
    out = {}
    for n in sorted(names):
        seen = [(v, o.landmarks_px[n]) for v, o in obs_by_view.items() if n in o.landmarks_px]
        if len(seen) >= 2:
            x = camera.triangulate([cals[v] for v, _ in seen], [p for _, p in seen])
            out[n] = x[:2]
        elif seen:
            hit = camera.to_plane(cals[seen[0][0]], seen[0][1], 0.0)
            if hit is not None:
                out[n] = hit[:2]
    return out


# ------------------------------------------------------------------------------------------------ E2 load geometry

LOAD_CORNERS = (("load_fl", 1, 1), ("load_fr", 1, -1), ("load_rl", -1, 1), ("load_rr", -1, -1))


def load_corner_model(d: Declared = Declared()) -> dict:
    return {n: (sx * d.load_length_m / 2, sy * d.load_width_m / 2) for n, sx, sy in LOAD_CORNERS}


def load_from_forklift(pose, d: Declared = Declared()):
    x, y, yaw = pose
    return x + d.load_offset_m * math.cos(yaw), y + d.load_offset_m * math.sin(yaw), yaw


def load_height_box(cal: dict, obs: Observation, load_xy):
    """Single-view box baseline: the height along the vertical through the expected load centre that projects onto the
    bottom-centre of the load box."""
    if obs.box_px is None or load_xy is None:
        return None
    return camera.height_on_vertical(cal, bottom_centre(obs.box_px), load_xy)


def load_pose_single_view(cal: dict, obs: Observation, init, d: Declared = Declared()):
    """(x, y, yaw, h) of the load underside rectangle from >= 2 visible corners by reprojection least squares."""
    from scipy.optimize import least_squares
    model = load_corner_model(d)
    names = sorted(set(obs.landmarks_px) & set(model))
    if len(names) < 2 or init is None:
        return None
    m = np.array([model[n] for n in names])
    px = np.array([obs.landmarks_px[n] for n in names], float)

    def residual(q):
        x, y, yaw, h = q
        c, s = math.cos(yaw), math.sin(yaw)
        world = np.column_stack([x + c * m[:, 0] - s * m[:, 1], y + s * m[:, 0] + c * m[:, 1], np.full(len(m), h)])
        uv, depth = camera.project(cal, world)
        return (uv - px).ravel() if (depth > 0).all() else np.full(px.size, 1e4)

    fit = least_squares(residual, np.asarray(init, float), method="lm" if px.size >= 4 else "trf")
    return tuple(float(v) for v in fit.x)


def load_pose_two_view(cals: dict, obs_by_view: dict, d: Declared = Declared()):
    """Triangulated corners seen in both views: height = mean z, rectangle pose by Kabsch with the declared size (>= 2)."""
    model = load_corner_model(d)
    pts = {}
    for n in model:
        seen = [(v, o.landmarks_px[n]) for v, o in obs_by_view.items() if n in o.landmarks_px]
        if len(seen) >= 2:
            pts[n] = camera.triangulate([cals[v] for v, _ in seen], [p for _, p in seen])
    if len(pts) < 2:
        return None
    pose = rigid_floor_pose({n: p[:2] for n, p in pts.items()}, model)
    return (*pose, float(np.mean([p[2] for p in pts.values()])))


def rectangle(x, y, yaw, length, width) -> np.ndarray:
    c, s = math.cos(yaw), math.sin(yaw)
    local = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]) * [length / 2, width / 2]
    return np.column_stack([x + c * local[:, 0] - s * local[:, 1], y + s * local[:, 0] + c * local[:, 1]])


def _clip(subject: np.ndarray, clip: np.ndarray) -> np.ndarray:
    """Sutherland-Hodgman clipping of a convex polygon by a convex counter-clockwise polygon."""
    out = subject
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp, out = out, []
        if len(inp) == 0:
            break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])  # noqa: E731
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                out.append(p + (q - p) * (sp / (sp - sq)))
        out = np.array(out)
    return np.array(out)


def area(poly: np.ndarray) -> float:
    if len(poly) < 3:
        return 0.0
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = area(_clip(a, b))
    union = area(a) + area(b) - inter
    return inter / union if union > 0 else 0.0


def signed_boundary_distance(point, x, y, yaw, length, width) -> float:
    """Signed distance from a point to the rectangle boundary, negative inside (geometry._signed_distance)."""
    return geometry._signed_distance(tuple(point), (x, y), yaw, length, width)
