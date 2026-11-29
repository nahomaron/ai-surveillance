"""M1c shared camera interface and geometry estimators. Expected values are hand calculations recorded in each test."""
import dataclasses
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from rq1.measure import camera
from rq1.measure import estimators as est
from rq1.substrate import geometry, kinematics

ROOT = Path(__file__).resolve().parents[2]

# Camera 5 m above the origin looking straight down, f = 1000 px, 1920 x 1080, principal point (960, 540).
# By construction image +x = world +x and image +y (down) = world -y.
DOWN = camera.look_at([0, 0, 5], [0, 0, 0], 1000.0, 1920, 1080)


def test_straight_down_back_projection_by_hand():
    # pixel (1060, 540): ray (0.1, 0, 1) in the camera -> world (0.1, 0, -1) -> floor at 5 * (0.1, 0) = (0.5, 0)
    assert camera.to_plane(DOWN, (1060, 540))[:2] == pytest.approx([0.5, 0.0])
    # pixel (960, 640): ray (0, 0.1, 1) -> world (0, -0.1, -1) -> floor (0, -0.5)
    assert camera.to_plane(DOWN, (960, 640))[:2] == pytest.approx([0.0, -0.5])
    # the existing S4 function reads the same record and agrees
    assert geometry.full_camera_to_floor(DOWN, (1060, 540)) == pytest.approx((0.5, 0.0))
    # a plane at z = 1 is 4 m from the camera: (1060, 540) -> (0.4, 0, 1)
    assert camera.to_plane(DOWN, (1060, 540), 1.0) == pytest.approx([0.4, 0.0, 1.0])


def test_projection_round_trip_and_depth():
    uv, depth = camera.project(DOWN, [[0.5, 0.0, 0.0], [0.0, -0.5, 0.0]])
    assert uv == pytest.approx(np.array([[1060, 540], [960, 640]]))
    assert depth == pytest.approx([5.0, 5.0])


def test_triangulation_exact_without_noise():
    a = camera.look_at([8, 0, 3], [0, 0, 1], 1100, 1920, 1080)
    b = camera.look_at([0, 9, 6], [0, 0, 0], 900, 1920, 1080)
    x = np.array([1.0, 2.0, 1.5])
    pa, pb = camera.project(a, [x])[0][0], camera.project(b, [x])[0][0]
    assert camera.triangulate([a, b], [pa, pb]) == pytest.approx(x, abs=1e-9)


def test_height_on_vertical_recovers_the_projected_height():
    cal = camera.look_at([10, -4, 2.0], [0, 0, 1], 1100, 1920, 1080)
    px = camera.project(cal, [[2.0, 1.0, 1.7]])[0][0]
    assert camera.height_on_vertical(cal, px, (2.0, 1.0)) == pytest.approx(1.7, abs=1e-6)


def test_rigid_floor_pose_recovers_a_known_transform():
    model = est.wheel_model()
    x0, y0, yaw = 3.0, -1.0, 0.4
    pts = {n: (x0 + math.cos(yaw) * a - math.sin(yaw) * b, y0 + math.sin(yaw) * a + math.cos(yaw) * b) for n, (a, b) in model.items()}
    two = {k: pts[k] for k in ("wheel_fl", "wheel_rr")}
    assert est.rigid_floor_pose(two, model) == pytest.approx((x0, y0, yaw))
    assert est.rigid_floor_pose({"wheel_fl": pts["wheel_fl"]}, model) is None  # one point: pose undetermined


def test_polygon_iou_by_hand():
    a = est.rectangle(0.0, 0.0, 0.0, 1.0, 1.0)
    b = est.rectangle(0.5, 0.0, 0.0, 1.0, 1.0)
    # intersection 0.5 x 1 = 0.5; union 1 + 1 - 0.5 = 1.5; IoU = 1/3
    assert est.iou(a, b) == pytest.approx(1 / 3)
    assert est.iou(a, a) == pytest.approx(1.0)
    assert est.iou(a, est.rectangle(3.0, 0.0, 0.0, 1.0, 1.0)) == 0.0
    # rotation by 90 degrees of a 2 x 1 rectangle about its centre: overlap 1 x 1 = 1, union 2 + 2 - 1 = 3
    assert est.iou(est.rectangle(0, 0, 0, 2, 1), est.rectangle(0, 0, math.pi / 2, 2, 1)) == pytest.approx(1 / 3)


def test_signed_boundary_distance_by_hand():
    # 1.2 x 1.0 rectangle at the origin: centre is 0.5 m inside the nearest (long) side; 1 m beyond the front edge is +1
    assert est.signed_boundary_distance((0, 0), 0, 0, 0, 1.2, 1.0) == pytest.approx(-0.5)
    assert est.signed_boundary_distance((1.6, 0), 0, 0, 0, 1.2, 1.0) == pytest.approx(1.0)


def test_box_methods_use_the_frozen_s4_functions():
    # box bottom-centre at pixel (1560, 540): floor (3, 0); r = 3 m from the camera floor centre (0, 0) >= taper 2 m,
    # so T24.1 (c) shifts by d = 1.0 m away from the camera: (4, 0). The person is not shifted.
    box = (1500.0, 400.0, 1620.0, 540.0)
    fork = est.Observation("ceiling", 0, 0.0, "forklift", box, {})
    person = est.Observation("ceiling", 0, 0.0, "person", box, {})
    assert est.box_raw(DOWN, fork) == pytest.approx((3.0, 0.0))
    assert est.box_t24(DOWN, fork) == pytest.approx((4.0, 0.0))
    assert est.box_t24(DOWN, person) == pytest.approx((3.0, 0.0))
    assert est.box_raw(DOWN, est.Observation("ceiling", 0, 0.0, "person", None, {})) is None


def test_observation_carries_no_world_state():
    names = tuple(f.name for f in dataclasses.fields(est.Observation))
    assert names == est.OBSERVATION_FIELDS == ("view", "frame", "t_s", "cls", "box_px", "landmarks_px")


def test_least_squares_speed_on_a_constant_velocity_window():
    t = [0.0, 0.1, 0.2, 0.3, 0.4]
    fit = kinematics.fit_velocity(t, [1.5 * v for v in t], [0.0] * 5)
    assert fit.speed == pytest.approx(1.5)


def test_ray_box_hit_by_hand():
    lo, hi = np.array([-1.0, -1.0, 1.0]), np.array([1.0, 1.0, 2.0])
    origin = np.array([0.0, 0.0, 10.0])
    targets = np.array([[0.0, 0.0, 0.0], [5.0, 0.0, 0.0], [0.0, 0.0, 1.5]])
    # through the box; beside it (the segment at z in [1, 2] is at x >= 4); ending inside the box counts as hidden
    assert camera.ray_box_hit(origin, targets, lo, hi).tolist() == [True, False, True]


def test_screen_refuses_reserved_lineages_and_is_deterministic():
    sys.path.insert(0, str(ROOT / "research/m1c"))
    import x1_screen as x
    with pytest.raises(SystemExit):
        x.scene("E1", 9001)  # reserved_generated seed
    with pytest.raises(SystemExit):
        x.allowed_seed("E1", 1001, "C")  # reserved layout family
    a = x.e1_scene_metrics(x.scene("E1", 1004), "s2", np.random.default_rng(7))
    b = x.e1_scene_metrics(x.scene("E1", 1004), "s2", np.random.default_rng(7))
    assert a == b


def test_allocation_has_no_cross_role_conflict_and_detects_one():
    sys.path.insert(0, str(ROOT / "research/m1c"))
    import allocation as al
    res = al.allocation()
    assert res["cross_role_conflicts"] == []
    assert res["summary"]["sdg"]["closed"] == 480 and res["summary"]["sdg"]["reserved_historical"] == 110
    assert res["summary"]["smartspaces"]["reserved_historical"] == 118
    rows = res["rows"] + [{"source": "generated", "lineage": "gen_seed:9001", "layout_lineage": "gen_layout:C", "role": "development_generated"}]
    assert {c["lineage"] for c in al.conflicts(rows)} == {"gen_seed:9001", "gen_layout:C"}


def test_height_on_vertical_returns_unknown_on_optical_axis():
    cal = camera.look_at((0, 0, 8), (0, 0, 0), 800, 1920, 1080)
    assert camera.height_on_vertical(cal, (960, 540), (0, 0)) is None
