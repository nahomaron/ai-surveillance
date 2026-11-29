"""P0 input guard, thresholds and scoring helpers; X3 occupancy counterexamples (hand-built frames, values by hand)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../research/m1c"))
import p0_common  # noqa: E402
import p0_evaluate as pe  # noqa: E402
import x2_sensitivity as x2  # noqa: E402
import x3_occupancy as x3  # noqa: E402
from rq1.perception import s2  # noqa: E402

DT = 0.1


def test_p0_thresholds_equal_registered_s2():
    assert p0_common.S2_THRESHOLDS == s2.THRESHOLDS


def test_p0_guard_refuses_simulator_paths(tmp_path):
    for bad in ("reference", "sim"):
        (tmp_path / "clip" / bad).mkdir(parents=True)
        with pytest.raises(PermissionError):
            p0_common.guard(tmp_path / "clip" / bad / "landmarks.json")
    staged = tmp_path / "clip" / "ceiling"
    staged.mkdir()
    assert p0_common.guard(staged) == staged


def test_p0_guard_refuses_link_into_reference(tmp_path):
    (tmp_path / "clip/reference").mkdir(parents=True)
    (tmp_path / "staged").mkdir()
    os.symlink(tmp_path / "clip/reference", tmp_path / "staged/ceiling")
    with pytest.raises(PermissionError):
        p0_common.guard(tmp_path / "staged/ceiling")


def test_iou_by_hand():
    # 2x2 boxes overlapping in a 1x2 strip: inter 2, union 4 + 4 - 2 = 6
    assert pe.iou((0, 0, 2, 2), (1, 0, 3, 2)) == pytest.approx(2 / 6)
    assert pe.iou((0, 0, 1, 1), (2, 2, 3, 3)) == 0.0


def frame(k, ref_in, pose, person, person_true=None):
    return {"k": k, "ref_in": ref_in, "load_eligible": True, "pose": pose, "person": person,
            "person_true": person_true or person}


POSE0 = (0.0, 0.0, 0.0, 2.0)  # declared 1.2 x 1.0 m load rectangle at the origin, yaw 0


def test_counterexample_stale_pose_upper_below_reference():
    """The load moves off its last seen pose; the worker, observed 0.18 m outside that stale rectangle, is truly inside.
    X2 reachability upper excludes the frame (0.18 > 0.15 tolerance): upper 0 s < reference 0.1 s."""
    frames = [frame(0, False, POSE0, (5.0, 0.0)), frame(1, True, None, (0.78, 0.0))]
    ref, lower, x1u, reach = x2.occupancy_bounds(frames, DT, 2.0)
    assert ref == pytest.approx(0.1) and reach == 0.0 and lower == 0.0
    assert x1u == pytest.approx(0.1)  # X1 upper counts the unresolved frame
    _, causes = x3.x2_bounds_with_causes(frames, DT)
    assert causes["stale_pose_excl"] == 1
    # MR with a load-motion envelope (v_load 2 m/s over 0.1 s = 0.2 m >= 0.18 m) keeps the frame
    lo, up = x3.alt_bounds(frames, DT, 0.0, 2.0, 2.0, True)
    assert lo == 0.0 and up == pytest.approx(0.1)


def test_counterexample_false_inside_lower_above_reference():
    """A resolved frame estimated 0.1 m inside the load edge while the worker is truly outside:
    X2 lower 0.1 s > reference 0 s. A 0.2 m margin makes the frame unknown, so the M interval covers 0."""
    frames = [frame(0, False, POSE0, (0.5, 0.0), person_true=(0.7, 0.0))]
    ref, lower, _, _ = x2.occupancy_bounds(frames, DT, 2.0)
    assert ref == 0.0 and lower == pytest.approx(0.1)
    _, causes = x3.x2_bounds_with_causes(frames, DT)
    assert causes["false_inside"] == 1
    lo, up = x3.alt_bounds(frames, DT, 0.2, 2.0, 2.0, False)
    assert lo == 0.0 and up == pytest.approx(0.1)


def test_counterexample_false_outside_misses_every_upper():
    """Resolved, estimated 0.1 m outside, truly inside: every X1/X2 upper bound omits it (0 < 0.1 s)."""
    frames = [frame(0, True, POSE0, (0.7, 0.0), person_true=(0.5, 0.0))]
    ref, _, x1u, reach = x2.occupancy_bounds(frames, DT, 2.0)
    assert ref == pytest.approx(0.1) and x1u == 0.0 and reach == 0.0
    lo, up = x3.alt_bounds(frames, DT, 0.2, 2.0, 2.0, False)
    assert lo == 0.0 and up == pytest.approx(0.1)


def test_ineligible_skip_is_reference_side():
    """X1/X2 uppers skip unresolved frames whose (simulator) load-eligibility flag is false; the M interval does not."""
    f = frame(0, True, None, None)
    f["load_eligible"] = False
    ref, _, x1u, reach = x2.occupancy_bounds([f], DT, 2.0)
    assert ref == pytest.approx(0.1) and x1u == 0.0 and reach == 0.0
    assert x3.alt_bounds([f], DT, 0.0, 2.0, 2.0, False) == (0.0, pytest.approx(0.1))


def test_wheel_pose_recovers_unlabelled_layout_by_hand():
    """Declared layout (+-0.80, +-0.565) at centre (2, 1), yaw 0: wheel contacts (2.8, 1.565), (1.2, 0.435), (2.8, 0.435),
    given shuffled and unlabelled. The fit returns the centre with zero residual; yaw is 0 or pi (the symmetric layout)."""
    import math
    x, y, yaw, resid = pe.wheel_pose([(1.2, 0.435), (2.8, 1.565), (2.8, 0.435)])
    assert (x, y) == (pytest.approx(2.0), pytest.approx(1.0)) and resid == pytest.approx(0.0, abs=1e-9)
    assert min(abs(yaw), abs(abs(yaw) - math.pi)) == pytest.approx(0.0, abs=1e-9)
    assert pe.wheel_pose([(0.0, 0.0)]) is None  # one point cannot fix a pose
    assert pe.wheel_pose([(0.0, 0.0), (5.0, 0.0)]) is None  # 5 m apart: no assignment within the 0.5 m residual limit


def test_ray_to_vertical_is_height_independent_by_hand():
    """A vertical ray from (0, 0, 10) is 5 m from the vertical line through (3, 4). A slanted ray from (0, 0, 10) along
    (1, 0, -1) passes over (2, 0) at height 8 and over (5, 0) at height 5: distance 0 to both lines, whatever the height.
    Points behind the camera use the origin (t clipped at 0): (-3, 4) is 5 m away."""
    import numpy as np
    down = (np.array([0.0, 0.0, 10.0]), np.array([0.0, 0.0, -1.0]))
    assert pe.ray_to_vertical(down, (3.0, 4.0)) == pytest.approx(5.0)
    slant = (np.array([0.0, 0.0, 10.0]), np.array([1.0, 0.0, -1.0]) / np.sqrt(2))
    assert pe.ray_to_vertical(slant, (2.0, 0.0)) == pytest.approx(0.0, abs=1e-12)
    assert pe.ray_to_vertical(slant, (5.0, 0.0)) == pytest.approx(0.0, abs=1e-12)
    assert pe.ray_to_vertical(slant, (-3.0, 4.0)) == pytest.approx(5.0)
