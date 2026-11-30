"""Metric helpers of M1c X4 (research/m1c/x4): hand-calculated values, denominators and pairing."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/m1c/x4"))
sys.path.insert(0, str(ROOT / "research/m1c"))
import x4_stage1 as s1  # noqa: E402
import x4_stage2 as s2  # noqa: E402


def test_describe_keeps_the_eligible_denominator():
    """Errors 0.3 and 0.4 m from 4 eligible frames: RMSE sqrt((0.09 + 0.16) / 2) = 0.353553, coverage 2/4."""
    d = s1.describe([[0.3], [0.4]], 4)
    assert d["rmse"] == pytest.approx(math.sqrt(0.125)) and d["coverage"] == 0.5 and d["n"] == 2
    assert d["median_abs"] == pytest.approx(0.35) and d["bias"] == pytest.approx(0.35)
    none = s1.describe([[], []], 3)
    assert none["n"] == 0 and none["coverage"] == 0.0 and none["missing_reason"] == "no estimate"


def test_paired_uses_only_frames_both_arms_estimate():
    """Arm A has frames 0, 1, 2; arm B has 1, 2, 3. Pairing keeps 1 and 2: A errors 1.0, 1.0 (RMSE 1.0), B errors 0.5,
    0.5 (RMSE 0.5): difference -0.5, relative change -50 %."""
    scenes = [{"A|v|c": {"pos": {0: 9.0, 1: 1.0, 2: 1.0}}, "B|v|c": {"pos": {1: 0.5, 2: 0.5, 3: 0.0}}}]
    p = s1.paired(scenes, "A|v|c", "B|v|c", "pos")
    assert p["n"] == 2 and p["rmse_a"] == pytest.approx(1.0) and p["rmse_b"] == pytest.approx(0.5)
    assert p["rel_change"] == pytest.approx(-0.5) and p["ci95_diff"] is None  # one group: no interval


def test_paired_clearance_is_signed_error_of_each_arm():
    scenes = [{"A|v|clearance": {"clear": {0: (2.0, 1.0)}}, "B|v|clearance": {"clear": {0: (1.0, 1.0)}}},
              {"A|v|clearance": {"clear": {5: (0.0, 1.0)}}, "B|v|clearance": {"clear": {5: (1.5, 1.0)}}}]
    p = s1.paired(scenes, "A|v|clearance", "B|v|clearance", "clear")
    assert p["rmse_a"] == pytest.approx(1.0) and p["rmse_b"] == pytest.approx(math.sqrt(0.125)) and p["groups"] == 2


def test_reference_bands_are_half_open_at_the_v2_thresholds():
    assert [s1.band(c) for c in (-0.2, 0.99, 1.0, 2.99, 3.0, 7.0)] == [0, 0, 1, 1, 2, 2]


def test_windowed_speed_on_paired_frames_hand_calculation():
    """Paired frames 0, 2, 4 at 10 fps (t = 0, 0.2, 0.4 s), x = 0, 0.3, 0.6 m: speed 1.5 m/s, heading 0. A missing paired
    frame makes the window unavailable (no bridging)."""
    t = [k / 10 for k in range(6)]
    xy = {0: (0.0, 0.0), 2: (0.3, 0.0), 4: (0.6, 0.0)}
    w = s2.win(t, xy, [0, 2, 4], 1)
    assert w.speed == pytest.approx(1.5) and w.heading == pytest.approx(0.0, abs=1e-12)
    assert s2.win(t, {0: (0.0, 0.0), 2: None, 4: (0.6, 0.0)}, [0, 2, 4], 1) is None
    assert s2.win(t, xy, [0, 2, 4], 0) is None  # window would start before the first paired frame
