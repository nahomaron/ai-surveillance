"""Tests for M1c X4 method M (box-consistent shape fit), `rq1.measure.model_fit`.

Hand calculations use a nadir camera: centre (0, 0, 10) m, looking straight down, f = 1000 px, 1920 x 1080,
principal point (960, 540). With `camera.look_at` the rotation rows are x = (1, 0, 0), y = (0, -1, 0), z = (0, 0, -1), so
a world point (X, Y, Z) projects to u = 960 + 1000 X / (10 - Z), v = 540 - 1000 Y / (10 - Z).
"""
from __future__ import annotations

import inspect
import math

import numpy as np
import pytest

from rq1.measure import camera
from rq1.measure import model_fit as mf

NADIR = camera.look_at([0.0, 0.0, 10.0], [0.0, 0.0, 0.0], 1000.0, 1920, 1080, "nadir")

# Person at (2, 0), r = 0.25 m, h = 1.75 m.
#   head circle, depth 8.25 m: u max = 960 + 1000 * 2.25 / 8.25 = 1232.7273; v = 540 -/+ 1000 * 0.25 / 8.25 = 509.6970 / 570.3030
#   foot circle, depth 10 m:   u min = 960 + 100 * 1.75 = 1135.0;         v = 540 -/+ 25 (inside the head range)
PERSON_BOX = (1135.0, 540 - 250 / 8.25, 960 + 2250 / 8.25, 540 + 250 / 8.25)

# Forklift at (3, 1), yaw 0, L 3.03, W 1.13, H 2.10: x in [1.485, 4.515], y in [0.435, 1.565].
#   floor corners, depth 10:  u in [1108.5, 1411.5], v in [383.5, 496.5]
#   top corners, depth 7.9:   u in [960 + 1485 / 7.9, 960 + 4515 / 7.9] = [1147.975, 1531.519]
#                             v in [540 - 1565 / 7.9, 540 - 435 / 7.9] = [341.899, 484.937]
FORK_BOX = (1108.5, 540 - 1565 / 7.9, 960 + 4515 / 7.9, 496.5)


def test_hand_calculated_person_box_matches_projection():
    pb = mf.projected_box(NADIR, mf.person_points(2.0, 0.0, mf.PersonShape()))
    assert pb == pytest.approx(PERSON_BOX, abs=1e-6)


def test_hand_calculated_forklift_box_matches_projection():
    pb = mf.projected_box(NADIR, mf.forklift_points(3.0, 1.0, 0.0, mf.ForkliftShape()))
    assert pb == pytest.approx(FORK_BOX, abs=1e-6)


def test_person_fit_recovers_hand_calculated_position():
    f = mf.fit_person(NADIR, PERSON_BOX)
    assert (f.x, f.y) == pytest.approx((2.0, 0.0), abs=1e-4)
    assert f.edges_used == 4 and f.rms_px < 1e-3 and f.yaw is None


def test_forklift_fit_with_known_yaw_and_joint_yaw():
    f = mf.fit_forklift(NADIR, FORK_BOX, yaw=0.0)
    assert (f.x, f.y) == pytest.approx((3.0, 1.0), abs=1e-4)
    j = mf.fit_forklift(NADIR, FORK_BOX)
    assert (j.x, j.y) == pytest.approx((3.0, 1.0), abs=1e-3)
    assert min(j.yaw, math.pi - j.yaw) < 1e-3          # yaw is folded to [0, pi): 0 and pi are the same cuboid


def test_box_bottom_anchor_is_biased_where_m_is_not():
    """The bottom-centre anchor of the same hand-calculated box lands off the person: v1 = 570.30 px is the head circle's
    near edge, so the floor point is ((1135 + 1232.73) / 2 - 960) / 100 = 2.2386 m, -(570.30 - 540) / 100 = -0.303 m."""
    hit = camera.to_plane(NADIR, ((PERSON_BOX[0] + PERSON_BOX[2]) / 2, PERSON_BOX[3]), 0.0)
    assert hit[:2] == pytest.approx((2.23864, -0.30303), abs=1e-4)
    f = mf.fit_person(NADIR, PERSON_BOX)
    assert math.dist((f.x, f.y), (2.0, 0.0)) < 1e-4 < math.dist(hit[:2], (2.0, 0.0))


def test_missing_box_is_unavailable():
    assert mf.fit_person(NADIR, None) is None
    assert mf.fit_forklift(NADIR, None) is None


def test_truncated_edges_are_dropped_and_too_few_edges_is_unavailable():
    # left and top edges on the border: 2 edges remain, enough for the person (2 unknowns) but not a free-yaw forklift
    box = (0.0, 0.0, PERSON_BOX[2], PERSON_BOX[3])
    assert mf.usable_edges(NADIR, box).tolist() == [False, False, True, True]
    assert mf.fit_person(NADIR, box) is not None
    assert mf.fit_forklift(NADIR, box) is None
    assert mf.fit_forklift(NADIR, box, yaw=0.0) is not None
    # only one usable edge: unavailable for every model
    one = (0.0, 0.0, 1919.0, PERSON_BOX[3])
    assert mf.fit_person(NADIR, one) is None
    assert mf.fit_forklift(NADIR, one, yaw=0.0) is None


def test_points_behind_camera_give_no_box():
    assert mf.projected_box(NADIR, mf.person_points(0.0, 0.0, mf.PersonShape(height_m=12.0))) is None


def test_eye_level_round_trip_both_shapes():
    """Self-consistency on an oblique eye-level camera (not a hand calculation): a box generated from the declared shape
    is fitted back to its pose."""
    eye = camera.look_at([12.0, -3.0, 2.0], [0.0, 0.0, 1.0], 1100.0, 1920, 1080, "eye")
    pb = mf.projected_box(eye, mf.person_points(0.5, 1.0, mf.PersonShape()))
    f = mf.fit_person(eye, tuple(pb))
    assert (f.x, f.y) == pytest.approx((0.5, 1.0), abs=1e-3)
    fb = mf.projected_box(eye, mf.forklift_points(-1.0, 0.5, 0.7, mf.ForkliftShape()))
    g = mf.fit_forklift(eye, tuple(fb), yaw=0.7)
    assert (g.x, g.y) == pytest.approx((-1.0, 0.5), abs=1e-3)


def test_wrong_height_prior_moves_the_estimate_in_the_expected_direction():
    """Declaring a taller person for a box from a 1.75 m person: on a nadir view the head ring is larger and farther out,
    so the fitted foot point moves toward the nadir point (x < 2)."""
    f = mf.fit_person(NADIR, PERSON_BOX, mf.PersonShape(height_m=1.9))
    assert f.x < 2.0 and f.rms_px > 0.0


def test_estimator_inputs_exclude_reference_fields():
    """Leakage guard: M receives a calibration, a box, a declared shape and optional yaw only."""
    assert list(inspect.signature(mf.fit_person).parameters) == ["cal", "box", "s", "border_px"]
    assert list(inspect.signature(mf.fit_forklift).parameters) == ["cal", "box", "s", "yaw", "border_px", "n_starts"]


def test_clipped_box_hand_calculation_and_truncated_round_trip():
    """Person at (-9.4, 0) under the nadir camera: the foot ring spans u = 960 + 100 (-9.4 -/+ 0.25) = [-5, 45] and the
    head ring u = 960 + 1000 (-9.4 -/+ 0.25) / 8.25 = [-209.70, -149.09], so the detector-style (clipped) box runs from
    the border u = 0 to u = 45; the unclipped box would start at -209.70."""
    pts = mf.person_points(-9.4, 0.0, mf.PersonShape())
    cb = mf.clipped_box(NADIR, pts)
    assert cb[0] == pytest.approx(0.0, abs=1e-9) and cb[2] == pytest.approx(45.0, abs=1e-6)
    assert mf.projected_box(NADIR, pts)[0] == pytest.approx(960 - 9650 / 8.25, abs=1e-6)
    f = mf.fit_person(NADIR, tuple(cb))
    assert f.edges_used == 3 and (f.x, f.y) == pytest.approx((-9.4, 0.0), abs=1e-3)


def test_truncated_forklift_round_trip_uses_border_as_one_sided_constraint():
    """A forklift whose top-left corner leaves the image: the fit with the clipped model recovers the pose, whereas
    the box edges next to the truncated corner are not the unclipped projection."""
    pts = mf.forklift_points(-9.0, 4.0, 0.4, mf.ForkliftShape())
    cb = mf.clipped_box(NADIR, pts)
    assert cb[0] == 0.0 and mf.projected_box(NADIR, pts)[0] < 0.0      # truncated at the left border
    g = mf.fit_forklift(NADIR, tuple(cb), yaw=0.4)
    assert (g.x, g.y) == pytest.approx((-9.0, 4.0), abs=1e-3)


def test_shape_entirely_outside_image_has_no_box():
    assert mf.clipped_box(NADIR, mf.person_points(40.0, 0.0, mf.PersonShape())) is None


def test_anchor_bound_hand_calculation_and_rejection():
    """Nadir camera, person box from (2, 0): bottom-centre (1183.86, 570.30) meets the floor at (2.23864, -0.30303);
    tan(theta) = 2.25888 / 10; the bottom row spans u 1135-1232.73 = 0.97727 m on the floor, half 0.48864 m.
    Bound = 0.25 + 1.75 * 0.225888 + 0.48864 = 1.13394 m. The true position (2, 0) is 0.3849 m away: inside."""
    a, g = mf.anchor_bound(NADIR, PERSON_BOX, 0.25, 1.75)
    assert a == pytest.approx((2.23864, -0.30303), abs=1e-4)
    assert g == pytest.approx(0.25 + 1.75 * math.hypot(2.23864, 0.30303) / 10 + 0.977273 / 2, abs=1e-4)
    # an occluded eye-level box: right edge pulled 240 px in, so the free fit runs away in depth and is rejected
    eye = camera.look_at([12.0, -3.0, 2.0], [0.0, 0.0, 1.0], 1100.0, 1920, 1080, "eye")
    full = mf.clipped_box(eye, mf.forklift_points(-1.0, 0.5, 0.7, mf.ForkliftShape()))
    occl = (full[0], full[1], full[0] + 0.25 * (full[2] - full[0]), full[3])
    g = mf.fit_forklift(eye, occl, yaw=0.7)
    assert g is None or math.dist((g.x, g.y), mf.anchor_bound(eye, occl, mf._half_diag(mf.ForkliftShape()), 2.10)[0]) <= \
        mf.anchor_bound(eye, occl, mf._half_diag(mf.ForkliftShape()), 2.10)[1]
