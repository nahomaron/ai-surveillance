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
- registered S2 output (YOLO-World): arm, vocabulary, score floor, staged digest, views, stride, the exact set of
  expected frame keys, every record well formed (an empty list is a valid record; a missing or malformed record stops
  the run), weight hashes where recorded (correction B); every detection meets the S2 record contract
  (`s2_detection_problem`: exactly class/box/score, class in the frozen vocabulary, finite in-image box with positive
  extent, finite score in [floor, 1]); an undeclared class stops the run, it is never ignored or remapped;
- reference artifacts (correction C): the clip's reference seal equals the digest committed in `x4_reference_seals.json`;
  every sealed file (scene spec, renderer provenance, landmarks, every mask) re-hashed; the mask set is exactly the
  declared views x all frames; the landmark rows are exactly the declared views x frames x landmarks, each well formed.

Checked once per run, before the population is selected (correction A):
- the manifest SHA-256 equals the approved digest pinned in `x4_stage2_approval.json` (a separate file: a manifest
  cannot pin itself);
- the source tree is clean (no modified or untracked file under src/, research/ or tools/, outside the evaluator's own
  output folder), so the approval pin, the manifest and the code are those of the committed revision;
- the code identity (`check_code_identity`): every hashed file, the method M configuration, and every configuration
  value the manifest declares equal to the value the code actually uses (detector and S2 thresholds, IoU match rule,
  mask rules);
- the loaded-module closure (`check_loaded_modules`): every project module imported by the run is in the frozen code
  identity (checked again before results are written).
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
import p0_evaluate as p0  # noqa: E402
import x4_reference_seal as seal  # noqa: E402
import x4_s2_core as core  # noqa: E402

MANIFEST = ROOT / "research/m1c/x4/x4_stage2_manifest.json"
APPROVAL = ROOT / "research/m1c/x4/x4_stage2_approval.json"
OUTPUT_DIR = "research/m1c/x4/stage2"  # the evaluator's own output folder (excluded from the clean-tree check)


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


def check_manifest_pin(manifest_sha256: str, approval: Path = APPROVAL) -> str:
    """Correction A: the manifest must be the approved one. The approved digest lives in a separate file."""
    if not Path(approval).is_file():
        fail("manifest", "approval pin missing", str(approval))
    want = json.loads(Path(approval).read_text()).get("approved_manifest_sha256")
    if not isinstance(want, str) or len(want) != 64:
        fail("manifest", "approval pin malformed", repr(want))
    if manifest_sha256 != want:
        fail("manifest", "not the approved execution manifest", f"sha256 {manifest_sha256} != approved {want}")
    return want


def check_clean_source(root: Path = ROOT) -> str:
    """Correction A: no modified, staged or untracked file under src/, research/ or tools/ (outside the evaluator's own
    output folder). Returns HEAD."""
    import subprocess
    r = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "src", "research", "tools",
                        f":(exclude){OUTPUT_DIR}"], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        fail("code", "source revision", f"git status failed: {r.stderr.strip()}")
    if r.stdout.strip():
        fail("code", "source tree not clean", "; ".join(r.stdout.strip().splitlines()[:5]))
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def check_loaded_modules(m: dict, root: Path = ROOT) -> list[str]:
    """Correction A: every project module the process has imported is in the frozen code identity."""
    ident = {m["method_m"]["module"], *m["evaluation_code_sha256"]}
    loaded, extra = set(), []
    rr = Path(root).resolve()
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        p = Path(f).resolve()
        if rr not in p.parents or ".venv" in p.parts:
            continue
        rel = str(p.relative_to(rr))
        if rel.startswith("tests/"):
            continue  # the test harness itself
        loaded.add(rel)
        if rel not in ident:
            extra.append(rel)
    if extra:
        fail("code", "imported module outside the frozen code identity", ", ".join(sorted(extra)))
    return sorted(loaded)


def check_runtime_configuration(m: dict) -> None:
    """Correction A: every configuration value the manifest declares equals the value the code uses at run time."""
    det, s2m, ref = m["detector"], m["s2"], m["reference"]
    pairs = (("detector thresholds", det["thresholds"], p0.THR[det["arm"]]),
             ("detector IoU match", det["iou_match"], core.IOU_MATCH),
             ("detector IoU match (P0)", det["iou_match"], p0.IOU_MATCH),
             ("S2 thresholds", s2m["thresholds"], p0.THR["s2"]),
             ("reference min pixels", ref["min_pixels"], p0.MIN_PIXELS),
             ("reference mask tolerance", ref["mask_tolerance"], p0.MASK_TOL))
    for what, declared, actual in pairs:
        if declared != actual:
            fail("code", "declared configuration differs from the runtime configuration", f"{what}: runtime {actual!r} != manifest {declared!r}")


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
    check_runtime_configuration(m)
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
    rep.update(check_reference(m, e, clip, clip_dir, rep["scene_spec_sha256"]))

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
        rep["s2_record_states"] = check_s2(m, e, clip, s2, digest, {v: (cal["cameras"][v]["width"], cal["cameras"][v]["height"]) for v in m["s2"]["views"]})
        rep["s2_sha256"] = sha256_file(raw_dir / "s2.json")
    return rep


S2_FIELDS = ("box", "class", "score")  # exactly what p0_detect.yolo_world writes per detection


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def s2_detection_problem(d, classes, score_floor: float, width: float, height: float) -> str | None:
    """None for a detection that meets the existing S2 record contract (p0_detect.yolo_world; manifest `s2`), else why
    not. The contract: exactly the fields class, box, score; class a string in the frozen S2 vocabulary (no remapping);
    box a list of 4 finite numbers, x0 < x1, y0 < y1, inside the image extent [0, W] x [0, H] of the declared pixel
    convention (Ultralytics clips its boxes to the image); score a finite number in [score floor, 1] (the writer
    predicts with conf = score floor). Nothing is repaired, dropped or remapped."""
    if not isinstance(d, dict):
        return "detection is not an object"
    if sorted(d) != sorted(S2_FIELDS):
        return f"fields {sorted(d)} != {sorted(S2_FIELDS)}"
    c, b, s = d["class"], d["box"], d["score"]
    if not isinstance(c, str):
        return f"class {c!r} is not a string"
    if c not in classes:
        return f"undeclared class {c!r} (declared {list(classes)})"
    if not isinstance(b, list) or len(b) != 4 or not all(_num(v) for v in b):
        return f"box {b!r} is not 4 finite numbers"
    if not (b[0] < b[2] and b[1] < b[3]):
        return f"box {b!r} has non-positive extent"
    if b[0] < 0 or b[1] < 0 or b[2] > width or b[3] > height:
        return f"box {b!r} outside the image extent [0, {width}] x [0, {height}]"
    if not _num(s):
        return f"score {s!r} is not a finite number"
    if not score_floor <= s <= 1.0:
        return f"score {s!r} outside [{score_floor}, 1]"
    return None


def s2_record(s2: dict, view: str, k: int, sd: dict, width: float, height: float):
    """('ok', rows) or (state, reason) for one S2 frame record: missing, not a list, or a detection that breaks the
    contract. A valid empty list is 'ok' (a frame with no detection)."""
    rec = s2.get("detections", {}).get(view, {}).get(str(k))
    if rec is None:
        return "record_missing", "no record"
    if not isinstance(rec, list):
        return "record_corrupt", f"record is {type(rec).__name__}, not a list"
    for i, d in enumerate(rec):
        why = s2_detection_problem(d, sd["classes"], sd["score_floor"], width, height)
        if why is not None:
            return "record_corrupt", f"detection {i}: {why}"
    return "ok", rec


def check_s2(m: dict, e: dict, clip: str, s2: dict, staged_digest: str, sizes: dict | None = None) -> dict:
    """Correction B: the registered S2 output is complete on its declared views, stride and frame keys, every record is
    well formed, and its provenance is the declared one. A valid empty list is a frame with no detection; a missing or
    malformed record stops the run (it never becomes zero detections)."""
    sd, tl = m["s2"], m["timeline"]
    _eq(clip, "S2 arm", s2.get("arm"), "s2")
    _eq(clip, "S2 vocabulary", s2.get("classes"), sd["classes"])
    _eq(clip, "S2 score floor", s2.get("score_floor"), sd["score_floor"])
    _eq(clip, "S2 staged-manifest digest", s2.get("staged_manifest_sha256"), staged_digest)
    legacy = e["detector_provenance"] == "legacy_p0_unrecorded"
    _eq(clip, "S2 frame stride", s2.get("frame_stride", 1 if legacy else None), sd["stride"])
    if e["detector_provenance"] == "recorded":
        _eq(clip, "S2 model weights", (s2.get("model") or {}).get("weights_sha256"), sd["weights_sha256"])
    if sizes is None:
        sizes = {v: (m["staging"]["width"], m["staging"]["height"]) for v in sd["views"]}
    det = s2.get("detections")
    if not isinstance(det, dict):
        fail(clip, "S2 detector records malformed", "no detections map")
    _eq(clip, "S2 views", sorted(det), sorted(sd["views"]))
    want = sorted(str(k) for k in range(tl["n_frames"]) if k % sd["stride"] == 0)
    acc = {}
    for view in sd["views"]:
        if not isinstance(det[view], dict):
            fail(clip, "S2 detector records malformed", f"{view}: not a frame map")
        keys = sorted(det[view])
        missing, extra = sorted(set(want) - set(keys), key=int), sorted(set(keys) - set(want))
        if missing:
            fail(clip, "S2 detector records missing", f"{view}: {len(missing)} expected frames have no record, e.g. {missing[:5]}")
        if extra:
            fail(clip, "S2 detector frame keys off the declared timeline or stride", f"{view}: {extra[:5]}")
        acc[view] = {"ok": 0, "record_missing": 0, "record_corrupt": 0}
        for k in want:
            st, why = s2_record(s2, view, int(k), sd, *sizes[view])
            acc[view][st] += 1
            if st != "ok":
                fail(clip, "S2 detector records malformed", f"{view} frame {k}: {why}")
    return acc


def check_reference(m: dict, e: dict, clip: str, clip_dir: Path, spec_sha256: str) -> dict:
    """Correction C: the reference artifacts are the sealed ones, the seal is the committed one, and the masks and the
    landmark rows are complete on the declared timeline. Eligibility and visibility rules are not touched."""
    ref, tl = m["reference"], m["timeline"]
    sp = clip_dir / seal.SEAL_FILE
    if not sp.is_file():
        fail(clip, "reference seal missing", str(sp))
    seal_sha = sha256_file(sp)
    rec_path = ROOT / ref["seal_record"]
    recorded = json.loads(rec_path.read_text())["seals"].get(clip) if rec_path.is_file() else None
    if recorded is None:
        fail(clip, "reference seal not recorded", f"no committed digest in {ref['seal_record']}")
    if seal_sha != recorded:
        fail(clip, "reference seal differs from the committed digest", f"{seal_sha} != {recorded}")
    sl = json.loads(sp.read_text())
    _eq(clip, "reference seal version", sl.get("seal_version"), seal.SEAL_VERSION)
    _eq(clip, "reference seal clip", sl.get("clip"), clip)
    _eq(clip, "reference seal provenance", sl.get("sealed"), e["reference_provenance"])
    files = sl.get("files") or {}
    _eq(clip, "reference seal files_sha256", sl.get("files_sha256"), seal.files_digest(files))
    want = set(seal.FIXED) | {f"reference/masks/{v}/frame_{k:04d}.png" for v in tl["views"] for k in range(tl["n_frames"])}
    _eq(clip, "reference sealed file set", sorted(files), sorted(want))
    _eq(clip, "reference file set on disk", sorted(seal.sealed_files(clip_dir)), sorted(want))
    for rel, h in sorted(files.items()):
        if sha256_file(clip_dir / rel) != h:
            fail(clip, "reference artifact hash mismatch", rel)
    _eq(clip, "reference seal scene spec", files["sim/scene_spec.json"], spec_sha256)
    lm = json.loads((clip_dir / "reference/landmarks.json").read_text())
    _eq(clip, "reference landmark frames", lm.get("frames"), list(range(tl["n_frames"])))
    rows = lm.get("rows")
    if not isinstance(rows, list):
        fail(clip, "reference landmarks malformed", "no rows")
    seen = set()
    for r in rows:
        key = (r.get("view"), r.get("frame"), r.get("landmark")) if isinstance(r, dict) else None
        px = r.get("pixel_blender") if isinstance(r, dict) else None
        ok = (key is not None and isinstance(px, list) and len(px) == 2 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in px)
              and isinstance(r.get("in_image"), bool) and isinstance(r.get("clear_of_other_assets"), bool))
        if not ok:
            fail(clip, "reference landmark row malformed", repr(r)[:120])
        if key in seen:
            fail(clip, "reference landmark row duplicated", repr(key))
        seen.add(key)
    want_rows = {(v, k, n) for v in tl["views"] for k in range(tl["n_frames"]) for n in ref["landmarks"]}
    if seen != want_rows:
        miss, extra = sorted(want_rows - seen), sorted(seen - want_rows, key=repr)
        fail(clip, "reference landmark rows incomplete", f"{len(miss)} missing (e.g. {miss[:3]}), {len(extra)} undeclared (e.g. {extra[:3]})")
    rc = json.loads((clip_dir / "provenance/render_cycles.json").read_text())
    _eq(clip, "renderer reference_rows", rc.get("reference_rows"), len(rows))
    return {"reference_seal_sha256": seal_sha, "reference_provenance": e["reference_provenance"], "reference_files": len(files)}
