"""M1c X4 Stage 2 input gate (X4 audit correction X4-02): enforce the frozen execution manifest before any metric.

Every check raises `X4InputError` (a controlled failure that names the clip, the input and the mismatch). Nothing is
skipped, defaulted or repaired. The evaluator calls `check_code_identity` once and `validate_clip` for each clip before
reading a single estimate. The eligible frame population comes from the declared timeline (`expected_frames`), never from
detector output keys.

Checked per clip:
- declared identity: clip in the manifest, role, seed, family and scenario type (scene_spec and the generator);
- the scene really is the declared seed: scene_spec positions and yaw equal the generator's output (`x1_screen.scene`);
- timeline: fps, frame count, declared views, physical timestamps t_k = k / fps for every expected frame in both the
  scene spec and the staged calibration, the evaluated sampling interval and effective rate;
- renderer: Blender version, engine, samples, resolution, frames, views, renderer script SHA-256, scene-spec SHA-256;
- reference: a mask for every expected frame and view, the landmark file;
- staged input: every listed file re-hashed, the manifest digest recomputed, the file set exactly the declared frames
  plus calibration, calibration intrinsics equal to the scene's scaled by the render resolution;
- detector (Grounding DINO): arm, vocabulary, score floor, stride, staged-manifest digest, model repository, revision
  and weight hashes (held-out clips; E1_1001 predates the recording and is labelled legacy), view set, frame keys on the
  declared stride, and every expected frame's record present and well formed (tolerance 0 missing, 0 corrupt);
- registered S2 output (YOLO-World): arm, vocabulary, staged digest, weight hash where recorded.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research/m1c"))
sys.path.insert(0, str(ROOT / "research/m1c/x4"))
import x4_s2_core as core  # noqa: E402

MANIFEST = ROOT / "research/m1c/x4/x4_stage2_manifest.json"


class X4InputError(RuntimeError):
    """A declared, missing or inconsistent scientific input: the run stops."""


def fail(clip: str, what: str, detail: str):
    raise X4InputError(f"[{clip}] {what}: {detail}")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def load_manifest(path: Path = MANIFEST) -> tuple[dict, str]:
    raw = Path(path).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def expected_frames(m: dict) -> list[int]:
    tl = m["timeline"]
    return list(range(0, tl["n_frames"], tl["evaluation_stride"]))


def check_code_identity(m: dict, root: Path = ROOT) -> dict:
    """Method M module, its parameters, and every evaluation code file must equal the manifest's hashes."""
    got = {}
    for rel, want in {m["method_m"]["module"]: m["method_m"]["module_sha256"], **m["evaluation_code_sha256"]}.items():
        p = root / rel
        if not p.exists():
            fail("code", "missing code file", rel)
        got[rel] = sha256_file(p)
        if got[rel] != want:
            fail("code", "code identity mismatch", f"{rel}: {got[rel]} != manifest {want}")
    mm = m["method_m"]
    actual = {"person": {"radius_m": core.PERSON.radius_m, "height_m": core.PERSON.height_m},
              "forklift": {"length_m": core.FORK.length_m, "width_m": core.FORK.width_m, "height_m": core.FORK.height_m},
              "heading_gate_mps": core.HEADING_GATE, "input_adapter": core.M_INPUT_ADAPTER}
    for k, v in actual.items():
        if mm[k] != v:
            fail("code", "method M configuration mismatch", f"{k}: {v} != manifest {mm[k]}")
    return got


def clip_entry(m: dict, clip: str) -> dict:
    for e in m["population"]["clips"]:
        if e["clip"] == clip:
            return e
    raise X4InputError(f"[{clip}] undeclared clip: not in the execution manifest; it cannot be evaluated or called held-out")


def _eq(clip, what, got, want):
    if got != want:
        fail(clip, what, f"{got!r} != declared {want!r}")


def _times(clip, what, t_of, frames, fps, tol):
    for k in frames:
        v = t_of(k)
        if v is None:
            fail(clip, f"{what}: missing timestamp", f"frame {k}")
        if not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v - k / fps) > tol:
            fail(clip, f"{what}: timestamp", f"frame {k}: {v!r} != {k / fps}")


def validate_clip(m: dict, clip: str, paths: dict) -> dict:
    """All checks for one clip. `paths` gives the clip render dir, staged dir and detector dir. Returns the verified
    identities (hashes and counts) for the results record."""
    e = clip_entry(m, clip)
    tl, rd, det = m["timeline"], m["renderer"], m["detector"]
    frames = expected_frames(m)
    all_frames = list(range(tl["n_frames"]))
    clip_dir, staged_dir, raw_dir = Path(paths["clip"]), Path(paths["staged"]), Path(paths["raw"])
    need = [clip_dir / "sim/scene_spec.json", clip_dir / "provenance/render_cycles.json", clip_dir / "reference/landmarks.json",
            staged_dir / "staged_manifest.json", staged_dir / "calibration.json", raw_dir / "gd.json"]
    if m["s2"]["required"]:
        need.append(raw_dir / "s2.json")
    for p in need:
        if not p.is_file():
            fail(clip, "required artifact missing", str(p))
    rep = {"clip": clip, "role": e["role"], "seed": e["seed"]}

    # declared identity and timeline (scene spec)
    spec_bytes = (clip_dir / "sim/scene_spec.json").read_bytes()
    spec = json.loads(spec_bytes)
    for k, want in (("seed", e["seed"]), ("family", e["family"]), ("kind", e["kind"]), ("objective", "E1"),
                    ("generator", rd["generator"]), ("spec_version", rd["spec_version"]), ("n_frames", tl["n_frames"]), ("fps", tl["fps"])):
        _eq(clip, f"scene_spec {k}", spec.get(k), want)
    _eq(clip, "scene_spec views", sorted(spec["cameras"]), sorted(tl["views"]))
    _times(clip, "scene_spec", lambda k: spec["t_s"][k] if k < len(spec["t_s"]) else None, all_frames, tl["fps"], tl["timestamp_tolerance_s"])
    import x1_screen as x1
    g = x1.scene("E1", e["seed"])
    if g["family"] != e["family"] or g["kind"] != e["kind"]:
        fail(clip, "generator identity", f"seed {e['seed']} is {g['family']}/{g['kind']}, declared {e['family']}/{e['kind']}")
    dev = max(max(abs(a - b) for a, b in zip(spec["person"][k], g["person"][k])) for k in all_frames)
    dev = max(dev, max(max(abs(a - b) for a, b in zip(spec["forklift"][k], g["fork"][k])) for k in all_frames))
    if dev > 1e-9:
        fail(clip, "scene is not the declared seed", f"scene_spec differs from the generator by {dev:.3g}")
    rep["scene_spec_sha256"] = hashlib.sha256(spec_bytes).hexdigest()

    # renderer
    rc = json.loads((clip_dir / "provenance/render_cycles.json").read_text())
    for k in ("blender_version", "engine", "samples", "resolution_percentage", "script_sha256"):
        _eq(clip, f"renderer {k}", rc.get(k), rd[k])
    _eq(clip, "renderer frames", rc.get("frames"), all_frames)
    _eq(clip, "renderer views", sorted(rc.get("views", [])), sorted(tl["views"]))
    _eq(clip, "renderer spec_sha256", rc.get("spec_sha256"), rep["scene_spec_sha256"])
    for view in tl["views"]:
        for k in frames:
            if not (clip_dir / "reference/masks" / view / f"frame_{k:04d}.png").is_file():
                fail(clip, "reference mask missing", f"{view} frame {k}")

    # staged input
    sm = json.loads((staged_dir / "staged_manifest.json").read_text())
    _eq(clip, "staged source_clip", sm.get("source_clip"), clip)
    files = sm.get("files", {})
    want_files = {"calibration.json"} | {f"{v}/frame_{k:04d}.png" for v in tl["views"] for k in all_frames}
    _eq(clip, "staged file set", sorted(files), sorted(want_files))
    for rel, h in sorted(files.items()):
        p = staged_dir / rel
        if not p.is_file():
            fail(clip, "staged file missing", rel)
        if sha256_file(p) != h:
            fail(clip, "staged file hash mismatch", rel)
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    _eq(clip, "staged files_sha256", sm.get("files_sha256"), digest)
    cal = json.loads((staged_dir / "calibration.json").read_text())
    _eq(clip, "staged fps", cal.get("fps"), tl["fps"])
    _times(clip, "staged calibration", lambda k: cal["t_s"].get(str(k)), all_frames, tl["fps"], tl["timestamp_tolerance_s"])
    dts = {round(cal["t_s"][str(b)] - cal["t_s"][str(a)], 9) for a, b in zip(frames, frames[1:])}
    _eq(clip, "evaluated sampling interval (s)", sorted(dts), [tl["evaluated_interval_s"]])
    scale = rd["resolution_percentage"] / 100
    for view in tl["views"]:
        c, s = cal["cameras"][view], spec["cameras"][view]
        _eq(clip, f"staged {view} size", (c["width"], c["height"]), (m["staging"]["width"], m["staging"]["height"]))
        want_k = [v * f for v, f in zip(s["intrinsics_K"], [scale] * 6 + [1] * 3)]
        if max(abs(a - b) for a, b in zip(c["intrinsics_K"], want_k)) > 1e-9:
            fail(clip, "staged calibration", f"{view} intrinsics are not the scene's scaled by {scale}")
        for key in ("R_cam_from_world", "t_cam_from_world_m"):
            if max(abs(a - b) for a, b in zip(c[key], s[key])) > 1e-12:
                fail(clip, "staged calibration", f"{view} {key} differs from the scene")
    rep["staged_files_sha256"] = digest

    # detector (Grounding DINO)
    gd = json.loads((raw_dir / "gd.json").read_text())
    _eq(clip, "detector arm", gd.get("arm"), det["arm"])
    _eq(clip, "detector vocabulary", gd.get("classes"), det["classes"])
    _eq(clip, "detector score floor", gd.get("score_floor"), det["score_floor"])
    _eq(clip, "detector staged-manifest digest", gd.get("staged_manifest_sha256"), digest)
    stride = gd.get("frame_stride", 1 if e["detector_provenance"] == "legacy_p0_unrecorded" else None)
    _eq(clip, "detector frame stride", stride, e["detector_stride"])
    if e["detector_provenance"] == "recorded":
        model = gd.get("model") or {}
        for k in ("repo", "revision", "weights_sha256"):
            _eq(clip, f"detector model {k}", model.get(k), det["model"][k])
    elif e["detector_provenance"] != "legacy_p0_unrecorded":
        fail(clip, "manifest", f"unknown detector_provenance {e['detector_provenance']!r}")
    _eq(clip, "detector views", sorted(gd.get("detections", {})), sorted(tl["views"]))
    acc = {}
    for view in tl["views"]:
        keys = gd["detections"][view]
        bad = sorted(k for k in keys if not k.isdigit() or int(k) not in all_frames or int(k) % stride)
        if bad:
            fail(clip, "detector frame keys off the declared timeline or stride", f"{view}: {bad[:5]}")
        states = [core.detector_record(gd, view, k)[0] for k in frames]
        acc[view] = {s: states.count(s) for s in ("ok", "record_missing", "record_corrupt")}
        if acc[view]["record_missing"] > det["max_missing_records"]:
            fail(clip, "missing detector records", f"{view}: {acc[view]['record_missing']} expected frames have no record")
        if acc[view]["record_corrupt"] > det["max_corrupt_records"]:
            fail(clip, "corrupt detector records", f"{view}: {acc[view]['record_corrupt']}")
    rep["detector_record_states"] = acc
    rep["detector_provenance"] = e["detector_provenance"]
    rep["gd_sha256"] = sha256_file(raw_dir / "gd.json")

    if m["s2"]["required"]:
        s2 = json.loads((raw_dir / "s2.json").read_text())
        _eq(clip, "S2 arm", s2.get("arm"), "s2")
        _eq(clip, "S2 vocabulary", s2.get("classes"), m["s2"]["classes"])
        _eq(clip, "S2 staged-manifest digest", s2.get("staged_manifest_sha256"), digest)
        if e["detector_provenance"] == "recorded":
            _eq(clip, "S2 weights", (s2.get("model") or {}).get("weights_sha256"), m["s2"]["weights_sha256"])
        rep["s2_sha256"] = sha256_file(raw_dir / "s2.json")
    return rep
