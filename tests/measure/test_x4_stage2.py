"""X4 Stage 2 pre-execution corrections (Owner directive on the X4 Stage 1 audit, 30 Nov 2026): input gate (X4-02),
frame accounting and denominators (X4-02, X4-03), pixel convention (X4-04), S4 comparator fidelity (X4-01), population
declaration (X4-07), and independent reconstruction of reported metrics (X4-03).

Expected values are hand calculations recorded beside each test. Gate tests copy the authorised E1_1001 development
artifacts (git-ignored, under out/) into a temporary tree and corrupt one input each; they skip when the artifacts are
absent.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/m1c"))
sys.path.insert(0, str(ROOT / "research/m1c/x4"))
import x1_screen as x1  # noqa: E402
import x4_s2_core as core  # noqa: E402
import x4_s2_validate as val  # noqa: E402
import x4_stage2 as s2  # noqa: E402
import x4_stage2_recompute as rec  # noqa: E402

from rq1.measure import camera  # noqa: E402
from rq1.measure import model_fit as mf  # noqa: E402
from rq1.substrate import geometry  # noqa: E402

M, M_SHA = val.load_manifest()
E1_1001 = s2.default_paths("E1_1001")
HAVE_1001 = all(Path(p).exists() for p in E1_1001.values())
needs_1001 = pytest.mark.skipif(not HAVE_1001, reason="E1_1001 development artifacts (out/m1c) not present")
NADIR = camera.look_at([0.0, 0.0, 10.0], [0.0, 0.0, 0.0], 1000.0, 1920, 1080, "nadir")
QUAL = ROOT / "research/m1c/x4/stage2/qualification"


# ------------------------------------------------------------------------------------------------ X4-07 population

def test_population_matches_the_generator_and_the_erratum():
    """Held-out: 1014 A crossing, 1016 A braking, 1021 B turn, 1023 B stationary forklift (generator truth); E1_1001 is
    the only qualification clip and is never held-out."""
    held = {c["seed"]: (c["family"], c["kind"]) for c in M["population"]["clips"] if c["role"] == "held_out_development"}
    assert held == {1014: ("A", "crossing"), 1016: ("A", "braking"), 1021: ("B", "turn"), 1023: ("B", "stationary_forklift")}
    for seed, (fam, kind) in held.items():
        g = x1.scene("E1", seed)
        assert (g["family"], g["kind"]) == (fam, kind)
    qual = [c for c in M["population"]["clips"] if c["role"] == "development_qualification"]
    assert [c["clip"] for c in qual] == ["E1_1001"]
    assert "no family B crossing case" in M["population"]["erratum_selection_rule"]


def test_seed_declaration_is_byte_identical_to_the_freeze():
    """The pre-rendering declaration committed at bdee7e7 is preserved (sha256 recorded at the freeze)."""
    h = hashlib.sha256((ROOT / "research/m1c/x4/x4_stage2_seeds.json").read_bytes()).hexdigest()
    assert h == "90e346a585974d7f4f3b292c42a703f8e6503d451708f412e1cf2a16d5cc274f"


def test_undeclared_clip_is_rejected_before_any_input_is_read():
    for clip in ("E1_1002", "E1_1013", "E1_9001", "E2_2006"):
        with pytest.raises(val.X4InputError, match="undeclared clip"):
            val.validate_clip(M, clip, {"clip": "/nonexistent", "staged": "/nonexistent", "raw": "/nonexistent"})


def test_population_argument_accepts_roles_only():
    assert set(s2.POPULATIONS) == {"held_out", "qualification"}
    with pytest.raises(KeyError):
        s2.run("E1_1014")


def test_expected_frames_come_from_the_declared_timeline():
    """Every 2nd frame of 100 at 10 fps: 0, 2, ..., 98 (50 frames), t = k / 10, interval 0.2 s, 5 Hz."""
    f = val.expected_frames(M)
    assert f == list(range(0, 100, 2)) and len(f) == 50
    assert M["timeline"]["evaluated_interval_s"] == 0.2 and M["timeline"]["effective_rate_hz"] == 5


# ------------------------------------------------------------------------------------------------ code identity

def test_manifest_code_identity_matches_the_working_tree():
    got = val.check_code_identity(M)
    assert got[M["method_m"]["module"]] == "48da99bf0d31fe578fba034e24082a2bf5af39e79a0a42a67ae937c7838fe393"  # bdee7e7 blob


def test_code_identity_mismatch_is_a_controlled_failure():
    bad = json.loads(json.dumps(M))
    bad["evaluation_code_sha256"]["src/rq1/substrate/geometry.py"] = "0" * 64
    with pytest.raises(val.X4InputError, match="code identity mismatch"):
        val.check_code_identity(bad)
    bad = json.loads(json.dumps(M))
    bad["method_m"]["input_adapter"] = "clamp_to_m_domain"
    with pytest.raises(val.X4InputError, match="method M configuration mismatch"):
        val.check_code_identity(bad)


# ------------------------------------------------------------------------------------------------ detector records

def test_missing_empty_and_corrupt_detector_records_are_distinct():
    gd = {"detections": {"ceiling": {"0": [], "2": [{"class": "person", "score": 0.9, "box": [1, 2, 3, 4]}], "4": "x",
                                     "6": [{"class": "person", "score": 1.5, "box": [1, 2, 3, 4]}],
                                     "8": [{"class": "person", "score": 0.9, "box": [3, 2, 1, 4]}],
                                     "10": [{"class": "person", "score": float("nan"), "box": [1, 2, 3, 4]}]}}}
    assert core.detector_record(gd, "ceiling", 0) == ("ok", [])            # valid frame, no detection
    assert core.detector_record(gd, "ceiling", 2)[0] == "ok"
    assert core.detector_record(gd, "ceiling", 12) == ("record_missing", None)
    for k in (4, 6, 8, 10):
        assert core.detector_record(gd, "ceiling", k) == ("record_corrupt", None)


def test_box_status_uses_the_p0_iou_rule():
    """Reference (0, 0, 10, 10), area 100. Box (0, 0, 10, 5): IoU 50/100 = 0.5 -> matched (>= 0.5). Box (0, 0, 10, 4.9):
    IoU 0.49 -> wrong_detection."""
    ref = (0.0, 0.0, 10.0, 10.0)
    assert core.box_status("ok", (0, 0, 10, 5), ref) == ("matched", pytest.approx(0.5))
    assert core.box_status("ok", (0, 0, 10, 4.9), ref)[0] == "wrong_detection"
    assert core.box_status("ok", None, ref) == ("no_detection", None)
    assert core.box_status("ok", (0, 0, 1, 1), None) == ("detection_on_unobservable", None)
    assert core.box_status("ok", None, None) == ("no_object_no_detection", None)
    assert core.box_status("record_missing", None, ref) == ("record_missing", None)
    assert core.source_box("detector_matched", "wrong_detection", (0, 0, 1, 1), ref) is None
    assert core.source_box("detector_full", "wrong_detection", (0, 0, 1, 1), ref) == (0, 0, 1, 1)
    assert core.source_box("reference_box", "reference", None, ref) == ref


# ------------------------------------------------------------------------------------------------ X4-04 pixel convention

def test_mask_box_uses_exclusive_maxima():
    """Pixels in columns 3..7 and rows 2..4 cover [3, 8) x [2, 5): box (3, 2, 8, 5)."""
    m = np.zeros((10, 12), bool)
    m[2:5, 3:8] = True
    ys, xs = np.nonzero(m)
    assert core.mask_box(xs, ys) == (3.0, 2.0, 8.0, 5.0)


def test_m_input_adapter_gives_m_the_image_extent():
    """W = 960, H = 540. M reads width/height as a pixel count whose last edge is width - 1, so it receives 961 x 541 and
    clips to [0, 960] x [0, 540]: the image extent. Boxes are clamped to that extent: a mask box is unchanged, a detector
    coordinate -0.036 becomes 0. Intrinsics and pose are unchanged."""
    cal = {"width": 960, "height": 540, "intrinsics_K": [400.0, 0, 480.0, 0, 400.0, 270.0, 0, 0, 1]}
    cm, b = core.m_input(cal, (0.0, 0.0, 960.0, 540.0))
    assert (cm["width"], cm["height"]) == (961, 541) and cm["intrinsics_K"] == cal["intrinsics_K"] and b == (0.0, 0.0, 960.0, 540.0)
    assert core.m_input(cal, (-0.036, 0.125, 329.2, 44.1))[1] == (0.0, 0.125, 329.2, 44.1)
    assert core.m_input(cal, (10.0, 20.0, 961.4, 538.0))[1] == (10.0, 20.0, 960.0, 538.0)
    assert core.m_input(cal, None) == (cal, None)


@pytest.mark.parametrize("xy", [(8.5, 0.0), (0.0, 4.9), (8.0, -4.5)])
def test_truncated_person_box_round_trips_through_the_adapter(xy):
    """A person whose outline leaves the image (right, top or bottom-right border on the nadir camera). Its detector box
    is the outline clipped to the image extent [0, W] x [0, H]; through the adapter M recovers the position exactly."""
    pts = mf.person_points(xy[0], xy[1], mf.PersonShape())
    uv, _ = camera.project(NADIR, pts)
    poly = mf.clip_to_rect(mf.hull(uv), 0.0, 0.0, 1920.0, 1080.0)
    box = (poly[:, 0].min(), poly[:, 1].min(), poly[:, 0].max(), poly[:, 1].max())
    assert box[2] == pytest.approx(1920.0) or box[1] == pytest.approx(0.0) or box[3] == pytest.approx(1080.0)  # truncated
    fit = mf.fit_person(*core.m_input(NADIR, box))
    assert fit is not None and math.hypot(fit.x - xy[0], fit.y - xy[1]) < 1e-6


def test_identical_boxes_can_mean_materially_different_clearances():
    """Codex's audit point, reconstructed here (the original example is not in the repository). Nadir camera over the
    origin: the forklift cuboid at yaw +30 deg and -30 deg is mirror-symmetric, so both project to the same bounding box.
    Person at (2.0, 1.2), radius 0.30 m; half extents 1.515 x 0.565 m.
      yaw +30: local (2 cos30 + 1.2 sin30, -2 sin30 + 1.2 cos30) = (2.332051, 0.039230): distance 2.332051 - 1.515
               = 0.817051; clearance 0.517051 m.
      yaw -30: local (2 cos30 - 1.2 sin30, 2 sin30 + 1.2 cos30) = (1.132051, 2.039230): distance 2.039230 - 0.565
               = 1.474230; clearance 1.174230 m.
    A box-only method cannot separate them: 0.657 m of clearance is not identified by the box."""
    fs = mf.ForkliftShape()
    a = mf.clipped_box(NADIR, mf.forklift_points(0.0, 0.0, math.radians(30), fs))
    b = mf.clipped_box(NADIR, mf.forklift_points(0.0, 0.0, math.radians(-30), fs))
    assert np.allclose(a, b, atol=1e-9)
    ca = geometry.clearance((2.0, 1.2), 0.30, (0.0, 0.0), math.radians(30), 3.03, 1.13)
    cb = geometry.clearance((2.0, 1.2), 0.30, (0.0, 0.0), math.radians(-30), 3.03, 1.13)
    assert ca == pytest.approx(0.517051, abs=1e-6) and cb == pytest.approx(1.174230, abs=1e-6)


def test_m_wrappers_return_the_frozen_fit_unchanged():
    """m_person and m_forklift call model_fit on the adapted box and add diagnostics only."""
    box = (1135.0, 540 - 250 / 8.25, 960 + 2250 / 8.25, 540 + 250 / 8.25)  # test_model_fit PERSON_BOX
    xy, st, d = core.m_person(NADIR, box)
    f = mf.fit_person(*core.m_input(NADIR, box), core.PERSON)
    assert st == "estimated" and xy == (f.x, f.y) and d["rms_px"] == f.rms_px and d["border_edges"] == 0
    assert d["bound_ratio"] is not None and d["bound_ratio"] <= 1.0
    assert core.m_person(NADIR, None)[1] == "no_box"
    assert core.m_person(NADIR, (0.0, 0.0, 1920.0, 1080.0))[1] == "m_too_few_informative_edges"  # all four edges on the border


def test_m_forklift_two_pass_follows_the_frozen_rule():
    """Forklift moving +x at 1.5 m/s (frames 0, 2, 4 at t 0, 0.2, 0.4 s), yaw 0: middle frame refits at the motion heading;
    the end frames have no complete window and keep pass 1."""
    fs = mf.ForkliftShape()
    t = {0: 0.0, 2: 0.2, 4: 0.4}
    boxes = {k: tuple(mf.clipped_box(NADIR, mf.forklift_points(1.0 + 1.5 * t[k], 0.5, 0.0, fs))) for k in t}
    out = core.m_forklift(NADIR, boxes, [0, 2, 4], t)
    assert [out[k][3] for k in (0, 2, 4)] == ["pass1_joint", "pass2_motion_heading", "pass1_joint"]
    assert math.hypot(out[2][0][0] - 1.3, out[2][0][1] - 0.5) < 1e-6


# ------------------------------------------------------------------------------------------------ X4-01 S4 fidelity

def _track(xs):
    idx = list(range(0, 2 * len(xs), 2))
    t = {k: k / 10 for k in idx}
    return idx, t, {k: ((x, 0.0) if x is not None else None) for k, x in zip(idx, xs)}


def test_s4_yaw_is_carried_forward_after_the_forklift_stops():
    """Moves +x at 1 m/s for 5 samples (0.2 s apart), then stands still: production fill_yaw carries yaw 0 forward. The
    X4 rectangular comparator has no motion heading on the stationary frames."""
    idx, t, xy = _track([0.0, 0.2, 0.4, 0.6, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8])
    s4 = core.s4_kinematics(idx, t, xy, "forklift")
    assert s4[0]["speed_mps"] == pytest.approx(1.0) and s4[0]["yaw_source"] == "own_motion_heading"  # shifted window at the edge
    assert s4[18]["speed_mps"] == pytest.approx(0.0, abs=1e-12)
    assert s4[18]["yaw_rad"] == pytest.approx(0.0) and s4[18]["yaw_source"] == "carried_or_backfilled"
    assert core.win(t, xy, idx, 0) is None  # the X4 centred window has no sample before frame 0
    assert core.clearance_rect_motion((5.0, 0.0), xy[18], None, core.win(t, xy, idx, 9 - 1))[1] == "heading_unavailable"


def test_s4_yaw_is_backfilled_before_the_forklift_starts():
    idx, t, xy = _track([0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    s4 = core.s4_kinematics(idx, t, xy, "forklift")
    assert s4[0]["yaw_rad"] == pytest.approx(0.0) and s4[0]["yaw_source"] == "carried_or_backfilled"


def test_s4_disc_fallback_when_yaw_never_becomes_known():
    """Stationary throughout: yaw unknown -> circumscribed disc (T8.2). Radius sqrt(3.03^2 + 1.13^2) / 2 = 1.616926 m;
    person (5, 0), forklift (0, 0): clearance 5 - 1.616926 - 0.30 = 3.083074 m. The X4 rectangular comparator gives none."""
    idx, t, xy = _track([0.0] * 6)
    s4 = core.s4_kinematics(idx, t, xy, "forklift")
    assert all(s4[k]["yaw_rad"] is None and s4[k]["yaw_source"] == "none_disc" for k in idx)
    c, st = core.clearance_s4((5.0, 0.0), (0.0, 0.0), None)
    assert st == "available_disc" and c == pytest.approx(3.083074, abs=1e-6)
    assert core.clearance_rect_motion((5.0, 0.0), (0.0, 0.0), None, None) == (None, "heading_unavailable", None)


def test_s4_window_does_not_bridge_a_missing_observation():
    """Position missing at frame 10 of 0..18: production S4 splits the run, so frame 8 uses the shifted window 4, 6, 8
    (speed 1 m/s); the X4 centred window at frame 8 needs frame 10 and is unavailable."""
    idx, t, xy = _track([0.0, 0.2, 0.4, 0.6, 0.8, None, 1.2, 1.4, 1.6, 1.8])
    s4 = core.s4_kinematics(idx, t, xy, "forklift")
    assert s4[8]["speed_mps"] == pytest.approx(1.0) and s4[10]["speed_mps"] is None
    assert core.win(t, xy, idx, 4) is None


# ------------------------------------------------------------------------------------------------ X4-03 metrics

def _row(clip, method, k, pe, fe, perr, cerr, pst="estimated"):
    r = {f: None for f in s2.FIELDS}
    r.update(clip=clip, source="reference_box", method=method, view="ceiling", frame=k, person_eligible=pe, forklift_eligible=fe,
             person_pos_err_m=perr, person_pos_status=pst if perr is not None else "no_box", forklift_pos_err_m=0.0,
             forklift_pos_status="estimated", clearance_err_m=cerr, clearance_est_m=None if cerr is None else 2.0 + cerr,
             clearance_ref_m=2.0, clearance_status="available_rectangle" if cerr is not None else "heading_unavailable",
             forklift_segment="constant", person_speed_status="x", forklift_speed_status="x")
    return r


def test_denominator_is_the_eligible_population_and_pairing_uses_the_intersection():
    """4 eligible frames (0, 2, 4, 6) + 1 not eligible (8). A: errors 0.3, 0.4, -, 0.0 -> n 3, coverage 0.75,
    RMSE sqrt(0.25 / 3) = 0.288675. B: -, 0.2, 0.2, 0.1. Intersection: frames 2 and 6: A sqrt((0.16 + 0) / 2) = 0.282843,
    B sqrt((0.04 + 0.01) / 2) = 0.158114. A record-missing frame stays in the denominator with its status."""
    rows = [_row("c", "A", 0, True, True, 0.3, 0.1), _row("c", "A", 2, True, True, 0.4, -0.1), _row("c", "A", 4, True, True, None, None, "record_missing"),
            _row("c", "A", 6, True, True, 0.0, None), _row("c", "A", 8, False, False, 9.0, 9.0),
            _row("c", "B", 0, True, True, None, None), _row("c", "B", 2, True, True, 0.2, 0.2), _row("c", "B", 4, True, True, 0.2, 0.0),
            _row("c", "B", 6, True, True, 0.1, 0.0), _row("c", "B", 8, False, False, 9.0, 9.0)]
    rows[2]["person_pos_status"] = "record_missing"
    s = core.summarise(rows)
    a = s["reference_box|A|ceiling|person_pos"]
    assert (a["eligible"], a["n"], a["coverage"]) == (4, 3, 0.75) and a["rmse"] == pytest.approx(math.sqrt(0.25 / 3))
    assert a["status_counts"] == {"estimated": 3, "record_missing": 1} and a["bias"] is None
    c = s["reference_box|A|ceiling|clearance"]
    assert (c["eligible"], c["n"]) == (4, 2) and c["bias"] == pytest.approx(0.0) and c["rmse"] == pytest.approx(0.1)
    p = core.paired(rows, "A", "B")["reference_box|ceiling|person_pos"]
    assert p["n"] == 2 and p["rmse_a"] == pytest.approx(math.sqrt(0.08)) and p["rmse_b"] == pytest.approx(math.sqrt(0.025))
    assert rec.recompute(_as_csv(rows))["reference_box|A|ceiling|person_pos"]["rmse"] == pytest.approx(a["rmse"])


def _as_csv(rows):
    return [{f: s2.fmt(r.get(f)) for f in s2.FIELDS} for r in rows]


def test_recompute_percentiles_match_numpy_linear():
    v = [0.1, 0.5, 0.2, 0.9, 0.3, 0.7]
    assert rec._pct(v, 95) == pytest.approx(float(np.percentile(v, 95))) and rec._pct(v, 50) == pytest.approx(float(np.median(v)))


@pytest.mark.skipif(not (QUAL / "x4_stage2_results.json").exists(), reason="qualification results not yet committed")
def test_committed_qualification_metrics_are_independently_reconstructed():
    assert rec.main(QUAL) == 0


# ------------------------------------------------------------------------------------------------ X4-02 gate on E1_1001

def _copy(tmp: Path, clip_name: str = "E1_1001") -> dict:
    """Disposable copy: small JSON inputs copied (so they can be corrupted), large unchanged trees symlinked."""
    src = {k: Path(v) for k, v in E1_1001.items()}
    dst = {k: tmp / k / clip_name for k in src}
    for d in dst.values():
        d.mkdir(parents=True)
    (dst["clip"] / "sim").mkdir()
    (dst["clip"] / "provenance").mkdir()
    (dst["clip"] / "reference").mkdir()
    shutil.copy(src["clip"] / "sim/scene_spec.json", dst["clip"] / "sim/scene_spec.json")
    shutil.copy(src["clip"] / "provenance/render_cycles.json", dst["clip"] / "provenance/render_cycles.json")
    os.symlink(src["clip"] / "reference/landmarks.json", dst["clip"] / "reference/landmarks.json")
    (dst["clip"] / "reference/masks").mkdir()
    for v in ("ceiling", "eye"):
        os.symlink(src["clip"] / "reference/masks" / v, dst["clip"] / "reference/masks" / v)
        os.symlink(src["staged"] / v, dst["staged"] / v)
    for f in ("staged_manifest.json", "calibration.json"):
        shutil.copy(src["staged"] / f, dst["staged"] / f)
    shutil.copy(src["raw"] / "gd.json", dst["raw"] / "gd.json")
    os.symlink(src["raw"] / "s2.json", dst["raw"] / "s2.json")
    return dst


def _edit(p: Path, fn):
    d = json.loads(p.read_text())
    fn(d)
    p.write_text(json.dumps(d, sort_keys=True))


def _rehash_staged(staged: Path):
    """Simulate a consistently hashed but wrong input: re-hash calibration.json in the staged manifest and the digest."""
    sm = json.loads((staged / "staged_manifest.json").read_text())
    sm["files"]["calibration.json"] = hashlib.sha256((staged / "calibration.json").read_bytes()).hexdigest()
    sm["files_sha256"] = hashlib.sha256(json.dumps(sm["files"], sort_keys=True).encode()).hexdigest()
    (staged / "staged_manifest.json").write_text(json.dumps(sm, sort_keys=True, indent=1))
    return sm["files_sha256"]


@needs_1001
def test_gate_accepts_the_untouched_qualification_copy(tmp_path):
    rep = val.validate_clip(M, "E1_1001", _copy(tmp_path))
    assert rep["role"] == "development_qualification" and rep["detector_provenance"] == "legacy_p0_unrecorded"
    assert rep["detector_record_states"] == {"ceiling": {"ok": 50, "record_missing": 0, "record_corrupt": 0},
                                             "eye": {"ok": 50, "record_missing": 0, "record_corrupt": 0}}


@needs_1001
def test_a_renamed_clip_cannot_pass_as_a_held_out_seed(tmp_path):
    """E1_1001's files under the name E1_1014: the scene is seed 1001, family A straight approach."""
    with pytest.raises(val.X4InputError, match=r"\[E1_1014\]"):
        val.validate_clip(M, "E1_1014", _copy(tmp_path, "E1_1014"))


@needs_1001
def test_missing_detector_record_fails_and_an_empty_record_passes(tmp_path):
    p = _copy(tmp_path)
    _edit(p["raw"] / "gd.json", lambda d: d["detections"]["eye"].update({"10": []}))
    assert val.validate_clip(M, "E1_1001", p)["detector_record_states"]["eye"]["ok"] == 50
    _edit(p["raw"] / "gd.json", lambda d: d["detections"]["eye"].pop("10"))
    with pytest.raises(val.X4InputError, match="missing detector records"):
        val.validate_clip(M, "E1_1001", p)


@needs_1001
def test_corrupt_detector_record_fails(tmp_path):
    p = _copy(tmp_path)
    _edit(p["raw"] / "gd.json", lambda d: d["detections"]["ceiling"].update({"20": [{"class": "person", "score": 0.5, "box": [5, 5, 1, 1]}]}))
    with pytest.raises(val.X4InputError, match="corrupt detector records"):
        val.validate_clip(M, "E1_1001", p)


@needs_1001
def test_detector_keys_off_the_declared_stride_fail_for_a_stride_two_declaration(tmp_path):
    p = _copy(tmp_path)
    bad = json.loads(json.dumps(M))
    next(c for c in bad["population"]["clips"] if c["clip"] == "E1_1001")["detector_stride"] = 2
    with pytest.raises(val.X4InputError, match="detector frame stride"):
        val.validate_clip(bad, "E1_1001", p)


@needs_1001
def test_wrong_physical_timestamp_fails_even_when_hashes_are_consistent(tmp_path):
    p = _copy(tmp_path)
    _edit(p["staged"] / "calibration.json", lambda d: d["t_s"].update({"10": 1.05}))
    _rehash_staged(p["staged"])
    with pytest.raises(val.X4InputError, match="staged calibration: timestamp"):
        val.validate_clip(M, "E1_1001", p)


@needs_1001
def test_missing_expected_reference_frame_fails(tmp_path):
    p = _copy(tmp_path)
    masks = p["clip"] / "reference/masks/eye"
    os.unlink(masks)
    masks.mkdir()
    for f in (Path(E1_1001["clip"]) / "reference/masks/eye").glob("frame_*.png"):
        if f.name != "frame_0040.png":
            os.symlink(f, masks / f.name)
    with pytest.raises(val.X4InputError, match="reference mask missing"):
        val.validate_clip(M, "E1_1001", p)


@needs_1001
def test_artifact_and_manifest_hash_mismatches_fail(tmp_path):
    p = _copy(tmp_path)
    sm = json.loads((p["staged"] / "staged_manifest.json").read_text())
    sm["files"]["ceiling/frame_0002.png"] = "0" * 64
    sm["files_sha256"] = hashlib.sha256(json.dumps(sm["files"], sort_keys=True).encode()).hexdigest()
    (p["staged"] / "staged_manifest.json").write_text(json.dumps(sm, sort_keys=True))
    with pytest.raises(val.X4InputError, match="staged file hash mismatch"):
        val.validate_clip(M, "E1_1001", p)
    p = _copy(tmp_path / "b")
    _edit(p["staged"] / "staged_manifest.json", lambda d: d.update(files_sha256="0" * 64))
    with pytest.raises(val.X4InputError, match="staged files_sha256"):
        val.validate_clip(M, "E1_1001", p)
    p = _copy(tmp_path / "c")
    _edit(p["raw"] / "gd.json", lambda d: d.update(staged_manifest_sha256="0" * 64))
    with pytest.raises(val.X4InputError, match="detector staged-manifest digest"):
        val.validate_clip(M, "E1_1001", p)
    p = _copy(tmp_path / "d")
    _edit(p["clip"] / "provenance/render_cycles.json", lambda d: d.update(script_sha256="0" * 64))
    with pytest.raises(val.X4InputError, match="renderer script_sha256"):
        val.validate_clip(M, "E1_1001", p)


@needs_1001
def test_held_out_declaration_requires_recorded_detector_identity(tmp_path):
    """The legacy E1_1001 detector output records neither stride nor model identity; declared as 'recorded' it fails on
    the stride, and with the stride added, on the missing model identity."""
    p = _copy(tmp_path)
    bad = json.loads(json.dumps(M))
    next(c for c in bad["population"]["clips"] if c["clip"] == "E1_1001")["detector_provenance"] = "recorded"
    with pytest.raises(val.X4InputError, match="detector frame stride"):
        val.validate_clip(bad, "E1_1001", p)
    _edit(p["raw"] / "gd.json", lambda d: d.update(frame_stride=1))
    bad = json.loads(json.dumps(M))
    next(c for c in bad["population"]["clips"] if c["clip"] == "E1_1001")["detector_provenance"] = "recorded"
    with pytest.raises(val.X4InputError, match="detector model repo"):
        val.validate_clip(bad, "E1_1001", p)


@needs_1001
def test_core_reference_boxes_equal_p0_reference_boxes():
    import p0_evaluate as p0
    a = core.ref_boxes(E1_1001["clip"], ("ceiling", "eye"), val.expected_frames(M))
    b = p0.ref_boxes("E1_1001")
    assert all(a[key] == b[key] for key in a)


@needs_1001
def test_a_missing_record_stays_in_the_coverage_denominator(tmp_path):
    """With a tolerance of one missing record (test manifest only), eye frame 40 loses its detector record: it is still
    an eligible row with status record_missing, the eligible counts equal the committed qualification run, and the
    detector arms lose an estimate there."""
    p = _copy(tmp_path)
    _edit(p["raw"] / "gd.json", lambda d: d["detections"]["eye"].pop("40"))
    m = json.loads(json.dumps(M))
    m["detector"]["max_missing_records"] = 1
    mp = tmp_path / "manifest.json"
    mp.write_text(json.dumps(m))
    rows = s2.clip_rows(m, "E1_1001", p)[0]
    r = [x for x in rows if x["source"] == "detector_full" and x["method"] == "M" and x["view"] == "eye" and x["frame"] == 40][0]
    assert r["person_box_status"] == "record_missing" and r["person_eligible"] and r["person_pos_status"] == "no_box"
    s = core.summarise(rows)
    base = json.loads((QUAL / "x4_stage2_results.json").read_text())["metrics"] if (QUAL / "x4_stage2_results.json").exists() else None
    key = "detector_full|M|eye|person_pos"
    if base is not None:
        assert s[key]["eligible"] == base[key]["eligible"] and s[key]["n"] == base[key]["n"] - 1
    assert s[key]["status_counts"].get("no_box", 0) >= 1
