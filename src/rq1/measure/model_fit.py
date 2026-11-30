"""M1c X4 method M: box-consistent shape fit (exploratory engineering method, not a contract method).

The frozen box anchors (`estimators.box_raw`, `estimators.box_t24`) use one image point of a detected box, the
bottom-centre. M instead uses every usable edge of the box. It places a declared 3D shape on the floor and solves for the
floor pose whose projected bounding box best matches the detected box (least squares in pixels):

  * person: a vertical cylinder (radius r, height h) standing at (x, y): 2 unknowns;
  * forklift: an upright cuboid (length L, width W, height H) at (x, y, yaw): 3 unknowns, or 2 with yaw supplied
    (for example from motion heading computed on M's own positions).

Inputs are the detected box, the held calibration and the declared shape only: no world position, visibility flag or
simulator field. The predicted box is the bounding box of the shape's projected outline (convex hull) clipped to the
image, as a detector box of a truncated object is. An edge on the image border then constrains the fit one-sidedly,
because the clipped prediction cannot pass the border. Only edges more than `border_px` inside the image count as
informative for the minimum-edge rule. Occlusion is not observable from a box and is not corrected.

Returns None (unavailable, never a guess) when the box is missing, too few edges remain for the unknowns, the solver
fails, the solution puts the shape behind the camera, or the solution violates `anchor_bound` (it contradicts its own
box bottom row; added in Stage 1 after occluded eye-level boxes drove the depth 5-23 m off). Units: metres and radians, world z up, floor z = 0, the
OpenCV camera convention of `rq1.measure.camera`.
Nothing here defines a measurand, threshold or criterion.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from rq1.measure import camera

N_CIRCLE = 72  # samples per cylinder end circle; chord error <= r (1 - cos(2.5 deg)) ~ 0.1 % of the radius


@dataclass(frozen=True)
class PersonShape:
    radius_m: float = 0.25
    height_m: float = 1.75


@dataclass(frozen=True)
class ForkliftShape:
    length_m: float = 3.03
    width_m: float = 1.13
    height_m: float = 2.10


@dataclass(frozen=True)
class Fit:
    x: float
    y: float
    yaw: float | None          # forklift only; folded to [0, pi) because the cuboid is symmetric under a half turn
    rms_px: float              # RMS residual over the informative (non-border) edges
    edges_used: int            # informative edges


def person_points(x: float, y: float, s: PersonShape) -> np.ndarray:
    a = np.linspace(0.0, 2 * math.pi, N_CIRCLE, endpoint=False)
    ring = np.column_stack([x + s.radius_m * np.cos(a), y + s.radius_m * np.sin(a)])
    return np.vstack([np.column_stack([ring, np.zeros(N_CIRCLE)]), np.column_stack([ring, np.full(N_CIRCLE, s.height_m)])])


def forklift_points(x: float, y: float, yaw: float, s: ForkliftShape) -> np.ndarray:
    hl, hw = s.length_m / 2, s.width_m / 2
    c, sn = math.cos(yaw), math.sin(yaw)
    out = []
    for a, b in ((hl, hw), (hl, -hw), (-hl, -hw), (-hl, hw)):
        for z in (0.0, s.height_m):
            out.append((x + c * a - sn * b, y + sn * a + c * b, z))
    return np.array(out)


def projected_box(cal: dict, pts: np.ndarray):
    """Bounding box (x0, y0, x1, y1) of the projected points, unclipped, or None if any point is behind the camera."""
    uv, depth = camera.project(cal, pts)
    if (depth <= 1e-6).any():
        return None
    return np.array([uv[:, 0].min(), uv[:, 1].min(), uv[:, 0].max(), uv[:, 1].max()])


def hull(points: np.ndarray) -> np.ndarray:
    """Convex hull (counter-clockwise in image coordinates, monotone chain) of 2D points."""
    pts = sorted(map(tuple, np.asarray(points, float)))
    if len(pts) <= 2:
        return np.array(pts)

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return np.array(half(pts) + half(pts[::-1]))


def clip_to_rect(poly: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    """Sutherland-Hodgman clip of a convex polygon to the axis-aligned rectangle [x0, x1] x [y0, y1]."""
    out = [tuple(p) for p in poly]
    for axis, bound, keep_ge in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        src, out = out, []
        if not src:
            break
        for i, cur in enumerate(src):
            prev = src[i - 1]
            cin = cur[axis] >= bound if keep_ge else cur[axis] <= bound
            pin = prev[axis] >= bound if keep_ge else prev[axis] <= bound
            if cin != pin:
                s = (bound - prev[axis]) / (cur[axis] - prev[axis])
                out.append(tuple(prev[j] + s * (cur[j] - prev[j]) for j in range(2)))
            if cin:
                out.append(cur)
    return np.array(out)


def clipped_box(cal: dict, pts: np.ndarray):
    """Bounding box of the projected outline clipped to the image (pixel edges 0 and width - 1, height - 1), or None
    when a point is behind the camera or the outline misses the image."""
    uv, depth = camera.project(cal, pts)
    if (depth <= 1e-6).any():
        return None
    lo, hi = uv.min(axis=0), uv.max(axis=0)
    if lo[0] >= 0.0 and lo[1] >= 0.0 and hi[0] <= cal["width"] - 1.0 and hi[1] <= cal["height"] - 1.0:
        return np.array([lo[0], lo[1], hi[0], hi[1]])  # inside the image: clipping changes nothing (exact shortcut)
    poly = clip_to_rect(hull(uv), 0.0, 0.0, cal["width"] - 1.0, cal["height"] - 1.0)
    if len(poly) < 3:
        return None
    return np.array([poly[:, 0].min(), poly[:, 1].min(), poly[:, 0].max(), poly[:, 1].max()])


def usable_edges(cal: dict, box, border_px: float = 1.0) -> np.ndarray:
    """Mask of the box edges (x0, y0, x1, y1) that do not touch the image border, so are not truncated by it."""
    x0, y0, x1, y1 = box
    return np.array([x0 > border_px, y0 > border_px, x1 < cal["width"] - 1 - border_px, y1 < cal["height"] - 1 - border_px])


def _solve(cal, box, points_of, p0_list, n_unknown, border_px):
    box = np.asarray(box, float)
    mask = usable_edges(cal, box, border_px)
    if mask.sum() < n_unknown:
        return None

    def resid(p):
        pb = clipped_box(cal, points_of(p))
        if pb is None:
            return np.full(4, 1e6)
        return pb - box

    best = None
    for p0 in p0_list:
        try:
            r = least_squares(resid, np.asarray(p0, float), method="lm", xtol=1e-10, ftol=1e-10)
        except Exception:  # solver failure is reported as unavailable
            continue
        if not np.all(np.isfinite(r.x)):
            continue
        if clipped_box(cal, points_of(r.x)) is None:
            continue
        cost = float(np.sqrt(np.mean(r.fun[mask] ** 2)))  # RMS over the informative edges
        if best is None or cost < best[1] - 1e-9:
            best = (r.x, cost)
    if best is None or best[1] >= 1e5:
        return None
    return best[0], best[1], int(mask.sum())


def anchor_bound(cal: dict, box, half_diag_m: float, height_m: float):
    """Physical consistency bound (calibration and box only). The lowest visible silhouette point lies on the box's
    bottom row, on the shape, at a height z in [0, h], within `half_diag_m` of the shape centre; its ray meets the
    floor z * tan(theta) further out, where tan(theta) = horizontal distance / camera height. The bottom-centre pixel is
    at most half the bottom row's floor span from that point. Returns (bottom-centre floor point, bound in metres) or
    None when the bottom row does not reach the floor. A fit farther than the bound from the anchor contradicts its own
    box (in practice: an occluded edge or a wrong shape) and is reported as unavailable."""
    a = camera.to_plane(cal, ((box[0] + box[2]) / 2, box[3]), 0.0)
    l = camera.to_plane(cal, (box[0], box[3]), 0.0)
    r = camera.to_plane(cal, (box[2], box[3]), 0.0)
    if a is None or l is None or r is None:
        return None
    c = camera.centre(cal)
    tan_theta = math.hypot(a[0] - c[0], a[1] - c[1]) / c[2]
    return a[:2], half_diag_m + height_m * tan_theta + 0.5 * math.hypot(*(r[:2] - l[:2]))


def _consistent(cal, box, p, half_diag_m, height_m) -> bool:
    ab = anchor_bound(cal, box, half_diag_m, height_m)
    return ab is not None and math.hypot(p[0] - ab[0][0], p[1] - ab[0][1]) <= ab[1]


def _init_xy(cal, box, z_mid: float):
    """Starting floor point: the ray through the box centre meets the plane at the shape's mid height."""
    hit = camera.to_plane(cal, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), z_mid)
    return None if hit is None else hit[:2]


def fit_person(cal: dict, box, s: PersonShape = PersonShape(), border_px: float = 1.0) -> Fit | None:
    if box is None:
        return None
    xy0 = _init_xy(cal, box, s.height_m / 2)
    if xy0 is None:
        return None
    out = _solve(cal, box, lambda p: person_points(p[0], p[1], s), [xy0], 2, border_px)
    if out is None:
        return None
    p, rms, n = out
    if not _consistent(cal, box, p, s.radius_m, s.height_m):
        return None
    return Fit(float(p[0]), float(p[1]), None, rms, n)


def fit_forklift(cal: dict, box, s: ForkliftShape = ForkliftShape(), yaw: float | None = None,
                 border_px: float = 1.0, n_starts: int = 6) -> Fit | None:
    """Joint (x, y, yaw) fit with `n_starts` yaw starts over [0, pi) when yaw is None, else an (x, y) fit at that yaw."""
    if box is None:
        return None
    xy0 = _init_xy(cal, box, s.height_m / 2)
    if xy0 is None:
        return None
    if yaw is not None:
        out = _solve(cal, box, lambda p: forklift_points(p[0], p[1], yaw, s), [xy0], 2, border_px)
        if out is None:
            return None
        p, rms, n = out
        if not _consistent(cal, box, p, _half_diag(s), s.height_m):
            return None
        return Fit(float(p[0]), float(p[1]), float(yaw % math.pi), rms, n)
    starts = [(xy0[0], xy0[1], math.pi * i / n_starts) for i in range(n_starts)]
    out = _solve(cal, box, lambda p: forklift_points(p[0], p[1], p[2], s), starts, 3, border_px)
    if out is None:
        return None
    p, rms, n = out
    if not _consistent(cal, box, p, _half_diag(s), s.height_m):
        return None
    return Fit(float(p[0]), float(p[1]), float(p[2] % math.pi), rms, n)


def _half_diag(s: ForkliftShape) -> float:
    return 0.5 * math.hypot(s.length_m, s.width_m)
