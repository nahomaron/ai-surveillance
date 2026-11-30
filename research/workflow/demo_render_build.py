"""D-72 workstream B (Owner final direction, 30 Nov 2026): run the implemented S0-S5 pipeline on the M1c.1 R0 rendered
clips, for the demonstration store only. Not scientific evidence; nothing here feeds workstream A.

Source: the R0 Blender renders E1_1001 and E2_2006 (project-generated, outside every SDG partition and the closed
lineage; D-70 "does not block ... newly generated data"). No SDG store is reachable: an audit hook refuses any open
under the SDG, v2, Colab, pilot or T-21 locations before it happens (the legacy `out/s0_sdg/index.json` included).

Stages, each the implemented one (no new method):
  video   the rendered frames of each view encoded once to H.264 MP4 (PyAV, deterministic settings)
  S0      `Registrar.register` of the clip as one synthetic_rendered session, cameras = views, render calibration
  S1      `decode.stage.run_s1` with the T-17 decode configuration (rules rv2)
  S2      perception (`--perception`):
            oracle       the visible box of each object from the render's class masks (score 1.0). Oracle perception:
                         NOT a detector result.
            detector_s2  the registered YOLO-World v2-s output stored by P0 (`out/m1c/p0/raw/<clip>/s2.json`),
                         registered thresholds
            detector_gd  the exploratory Grounding DINO tiny output stored by P0 (`gd.json`), threshold 0.30 (P0);
                         every frame only on E1_1001
  S3      ByteTrack C' (person) and the D-56 forklift package, through `rq1.tracking.grid` in .venv-det, then T25 stitching
  S4      `SubstrateBuilder` with the frozen v2 T24 full_camera configuration and the render calibration
  S5      BL-6 at the frozen v2 values, T25.2 join, stitched membership (CR-042 reading 1)

Output (`--out`): artifacts/<id>/ for every stage, media/<clip>.<view>.mp4, overlay/<rec>.json (stitched S3 boxes and
the S1 PTS table, for the evidence overlay), and render_demo_manifest.json.

Usage (from the repository root):
  PYTHONPATH=src .venv/bin/python research/workflow/demo_render_build.py --perception oracle \
      --renders ../ai-surveillance/out/m1c/render/clips --p0 ../ai-surveillance/out/m1c/p0/raw --out out/demo_render/oracle
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
for p in ("research/datasets/part3", "research/preregistration", "research/m1a", "research/m1b"):
    sys.path.insert(0, str(ROOT / p))

DENY = ("out/s0_sdg", "out/t17_sdg", "out/t20_sdg", "out/v2/", "out/colab", "data/raw/sdg", "data/derived/sdg",
        "out/m1a/", "out/m1b/pilot", "nearmiss-artifacts-", "out/review/demo_2026")


def _audit(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        p = os.fsdecode(args[0])
        if any(d in p for d in DENY):
            raise PermissionError(f"D-72 demo builder: refused before open (SDG or historical store): {p}")


sys.addaudithook(_audit)

import av  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402

CLIPS = ("E1_1001", "E2_2006")
DATASET = "rq1-m1c1-r0-renders"
DATA_ORIGIN = "synthetic_rendered"
GD_THRESHOLD = 0.30  # P0 record: Grounding DINO arm threshold for every class (exploratory, not tuned)
MASK_TOL, MIN_PIXELS = 0.1, 30  # P0 `ref_boxes` (research/m1c/p0_evaluate.py on m1c1-claude)
LABEL = "preregistration-v2"
MODELS = {"oracle": {"model": "render class masks (oracle perception, not a detector)"},
          "detector_gd": {"model": "grounding-dino-tiny", "source": "P0 stored output (exploratory arm)"}}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def provenance() -> tuple[str, str]:
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "research/workflow"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return (commit if not dirty else "uncommitted"), hashlib.sha256((ROOT / "requirements.lock").read_bytes()).hexdigest()


# --- video ---------------------------------------------------------------------------------------------------------------

def encode(frames: list[str], fps: int, out: Path) -> None:
    """One H.264 frame per rendered PNG, pts = frame number, constant rate; single-threaded for a deterministic file."""
    out.parent.mkdir(parents=True, exist_ok=True)
    first = cv2.imread(frames[0], cv2.IMREAD_COLOR)
    h, w = first.shape[:2]
    with av.open(str(out), "w", format="mp4") as container:
        stream = container.add_stream("libx264", rate=Fraction(fps))
        stream.width, stream.height, stream.pix_fmt = w, h, "yuv420p"
        stream.codec_context.time_base = Fraction(1, fps)
        stream.options = {"preset": "veryfast", "crf": "18", "g": str(fps), "bf": "0", "threads": "1"}
        stream.thread_count = 1
        for k, png in enumerate(frames):
            img = cv2.imread(png, cv2.IMREAD_COLOR)[:, :, ::-1]
            frame = av.VideoFrame.from_ndarray(np.ascontiguousarray(img), format="rgb24")
            frame.pts = k
            frame.time_base = Fraction(1, fps)
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)


# --- S0 ------------------------------------------------------------------------------------------------------------------

def render_calibration(cal: dict) -> dict:
    """The R0 exporter's camera (already scaled to RGB pixels by `render_io`) in the registrar's full_camera form."""
    return {"calibration_tier": "full_camera", "method": "dataset_supplied", "intrinsics_K": [float(x) for x in cal["intrinsics_K"]],
            "R_cam_from_world": [float(x) for x in cal["R_cam_from_world"]], "t_cam_from_world_m": [float(x) for x in cal["t_cam_from_world_m"]],
            "distortion_model": "none", "distortion_coeffs": [], "homography_assumes_undistorted": False,
            "quality_state": "supplied_unvalidated", "image_size_px": [int(cal["width"]), int(cal["height"])]}


def metadata(clip: str, spec: dict, cams: dict, version: str, retrieved_utc) -> dict:
    from rq1.adapters import registration as reg
    key = [DATASET, version]
    lic = {"component": DATASET, "version": version, "component_type": "dataset", "license_label": "project-generated",
           "terms_location": "website", "obligations": ["internal research prototype; synthetic renders of procedural assets"],
           "license_status": "verified", "decision_ref": "D-72 Owner final direction (30 Nov 2026); research/m1c/render/R0_record.md"}
    world = ("synthetic_floor", "r0")
    lineage = {"ext_run_id": clip, "scene_id": clip, "generation_batch": f"M1c1_R0/{spec['family']}", "layout_id": clip,
               "seed": spec.get("seed"), "seed_null_reason": None if spec.get("seed") is not None else "not_supplied",
               "render_parent": None, "render_parent_null_reason": "not_applicable"}
    cameras, sources, recordings, calibrations = [], [], [], []
    for cam, (video, cal) in sorted(cams.items()):
        cameras.append({"camera_label": cam, "viewpoint_class": "other", "declared_overlap_camera_ids": []})
        sources.append(reg._source(video))
        recordings.append({"dataset": key, "site": clip, "session": clip, "camera": cam, "sha256": video.sha256,
                           "registration_label": f"{clip}.{cam}", "alignment": None})
        calibrations.append({**cal, "dataset": key, "site": clip, "camera": cam, "world_frame": list(world),
                             "version": version, "valid_from_us": 0, "height_reference_ids": []})
    return {"licenses": [lic],
            "datasets": [{"name": DATASET, "version": version, "data_origin": DATA_ORIGIN, "dataset_kind": "research",
                          "source_url": "local:research/m1c/render", "retrieved_utc": retrieved_utc, "license": key,
                          "annotation_levels": ["objects", "world_geometry"], "unit_status": "verified",
                          "notes_ref": "research/m1c/render/R0_record.md",
                          "sites": [{"site_label": clip, "data_origin": DATA_ORIGIN, "site_kind": "synthetic_scene",
                                     "independent_of_development": False, "cameras": cameras,
                                     "sessions": [{"session_label": clip, "scripted": True, "extent": None, "lineage": lineage}],
                                     "world_frames": [{"label": world[0], "version": world[1],
                                                       "origin_description": "R0 scene floor frame of calibration.json (z up, metres)",
                                                       "transform_from_dataset": [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0],
                                                       "unit_status": "verified", "prov_class": "dataset_supplied"}]}]}],
            "source_files": sources, "recordings": recordings, "calibrations": calibrations}


# --- S2 inputs -----------------------------------------------------------------------------------------------------------

def oracle_raw(clip_dir: Path, view: str, n: int) -> dict[int, list[dict]]:
    """P0 `ref_boxes`: per frame, the bounding box of each class's mask pixels (forklift = forklift + load). Oracle."""
    prov = json.loads((clip_dir / "provenance/render_cycles.json").read_text())
    ids = {k: np.array(v) for k, v in prov["mask_ids"].items()}
    out = {}
    for k in range(n):
        m = cv2.imread(str(clip_dir / "reference/masks" / view / f"frame_{k:04d}.png"), cv2.IMREAD_COLOR)[:, :, ::-1].astype(float) / 255.0
        px = {c: np.all(np.abs(m - ids[c]) < MASK_TOL, axis=-1) for c in ("person", "forklift", "load")}
        px["forklift"] = px["forklift"] | px["load"]
        rows = []
        for c in ("person", "forklift"):
            ys, xs = np.nonzero(px[c])
            if len(xs) >= MIN_PIXELS:
                rows.append({"class": c, "box": [float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)], "score": 1.0})
        out[k] = rows
    return out


def stored_raw(p0_dir: Path, arm: str, view: str, n: int) -> dict[int, list[dict]]:
    per = json.loads((p0_dir / f"{arm}.json").read_text())["detections"][view]
    missing = [k for k in range(n) if str(k) not in per]
    if missing:
        raise SystemExit(f"STOP: {p0_dir.name} {view}: {arm} has no output on {len(missing)} of {n} frames (not usable as S2)")
    return {k: [d for d in per[str(k)] if d["class"] in ("person", "forklift")] for k in range(n)}


# --- one clip ------------------------------------------------------------------------------------------------------------

def run_clip(clip: str, args, prov, out: Path) -> list[dict]:
    from datetime import datetime, timezone

    import d54_c_v2 as c
    import run_pilot as rp
    import t17_oracle as t17
    import v2_tracker_grid as grid
    import v2_values as v2
    from rq1.adapters import registration as reg
    from rq1.decode import quality, stage
    from rq1.decode.timestamps import DecodeConfig
    from rq1.events import providers, s5
    from rq1.ids import core
    from rq1.ids.artifact import Spec, write_artifact
    from rq1.measure import render_io
    from rq1.perception import s2
    from rq1.registry.registrar import Registrar
    from rq1.substrate import builder
    from rq1.tracking import bridging, stitching
    from rq1.tracking import s3_config as sc
    from rq1.tracking.s3 import DetectorTrackSource

    spec_ = lambda st, cfg, inputs: Spec(st, v2.CONTRACT, prov[0], prov[1], tuple(cfg), tuple(inputs), {})
    clip_dir = Path(args.renders) / clip
    inf = render_io.load_inference(clip_dir)
    scene = json.loads((clip_dir / "sim/scene_spec.json").read_text())  # family and seed only (lineage); no geometry read
    fps = int(inf["fps"])
    arts = out / "artifacts"

    def keep(a):
        if not (arts / a.artifact_id / "manifest.json").exists():
            write_artifact(a, str(arts / a.artifact_id), DATA_ORIGIN)
        return a.artifact_id

    cams = {}
    for view, frames in sorted(inf["frames"].items()):
        mp4 = out / "media" / f"{clip}.{view}.mp4"
        if not mp4.exists():
            encode(frames, fps, mp4)
        cams[view] = (reg.Video(str(mp4.relative_to(out)), sha256(mp4), mp4.stat().st_size, "mp4", "h264"),
                      render_calibration(inf["cameras"][view]))
    version = f"r0@{json.loads((clip_dir / 'provenance/render_cycles.json').read_text())['script_sha256'][:16]}"
    built = Registrar().register(metadata(clip, scene, cams, version, datetime(2026, 11, 28, tzinfo=timezone.utc)), spec_("S0", (), ()))
    s0_id = keep(built)
    t = built.tables
    tl = {x["tl_id"]: x for x in t["timeline"]}
    cal_rows = {r["camera_id"]: r for r in t.get("calibration", [])}

    record, base_cfg, _, _ = v2.substrate_config(SimpleNamespace(ds="sdg"), LABEL)
    t24_cfg, gcf_t24, _ = v2.t24_config(base_cfg, "sdg")
    sbc = s5.substrate_config_id(record)
    c5 = v2.s5_config(SimpleNamespace(ds="sdg"), "BL-6", LABEL, True)
    rcf = s5.config_id(c5)
    # Column C's base tracker configuration is stored in the pilot outputs, which this builder may not open. It is the
    # output of `run_pilot.tracker_config()` (ByteTrack defaults from .venv-det), so it is computed live here. `c.package()`
    # then has to find the D-56 package ID among the 73 configurations, so a wrong reconstruction stops the build.
    grid.column_c_base = rp.tracker_config
    column_c, pkg = c.package()
    if pkg["config_id"] != c.PACKAGE:
        raise SystemExit("STOP: tracker package differs from D-56")
    g = v2.S4_V2["g_max"]
    rows_out = []
    for r in sorted(t["recording"], key=lambda r: r["registration_label"]):
        view = r["registration_label"].split(".", 1)[1]
        rec, cam_id = r["rec_id"], r["camera_id"]
        video = out / cams[view][0].uri
        cfg = DecodeConfig(k_sup=t17.V["k_sup"], f_untimed=t17.V["f_untimed"], f_sub=t17.V["f_sub"], rules_version=quality.RV2, declared={})
        s1a = stage.run_s1(tl[r["timeline_id"]], [stage.S1Input(recording_id=rec, camera_id=cam_id, path=video)], cfg, spec_("S1", (t17.DCF,), (s0_id,)))
        keep(s1a)
        s1 = s1a.tables
        summ = s1["decode_summary"][0]
        n = len(inf["frames"][view])
        eligible = sorted(f["frame_index"] for f in s1["frame"] if f["eligible"])
        if eligible != list(range(n)):
            raise SystemExit(f"STOP: {clip}.{view}: S1 eligible frames {len(eligible)} differ from the {n} rendered frames")
        if args.perception == "oracle":
            raw, thresholds, model = oracle_raw(clip_dir, view, n), {"person": 0.5, "forklift": 0.5}, \
                s2.weights_component("render-class-masks (oracle)", "0" * 64, "local:research/m1c/render", "project-generated")
        elif args.perception == "detector_s2":
            raw, thresholds, model = stored_raw(Path(args.p0) / clip, "s2", view, n), s2.THRESHOLDS, rp.LICENSE
        else:
            raw, thresholds, model = stored_raw(Path(args.p0) / clip, "gd", view, n), {"person": GD_THRESHOLD, "forklift": GD_THRESHOLD}, \
                s2.weights_component("grounding-dino-tiny (P0 exploratory arm)", "1" * 64, "huggingface:IDEA-Research/grounding-dino-tiny", "Apache-2.0")
        s2a = s2.build(rec, raw, summ["width_px"], summ["height_px"], s2.component_id(model), spec_("S2", (core.make_id("mdl", MODELS[args.perception] if args.perception != "detector_s2" else rp.MODEL), core.make_id("inf", {"perception": args.perception, "thresholds": thresholds})), (s1a.artifact_id,)), thresholds=thresholds)
        keep(s2a)
        dets = s2a.tables["detection"]
        tout, _ = grid.run_tracker(rec, eligible, dets, c.jobs(column_c, pkg), out / "work" / rec)
        pts = {"person": bridging.points_from_log(tout["logs"]["person"], g), "forklift": bridging.points_from_log(tout["logs"][c.PACKAGE], g)}
        s3c, _ = DetectorTrackSource().tracks(rec, pts, dets, s1["frame"], spec_("S3", (sc.trc_id(pkg["run_config"], g),), (s2a.artifact_id,)))
        cal = cal_rows.get(cam_id)
        if cal is None:
            raise SystemExit(f"STOP: {clip}.{view}: no calibration row in S0")
        s4u = builder.SubstrateBuilder().build(s1, s3c, {}, cal, t24_cfg, spec_("S4", (sbc, gcf_t24), (s3c.artifact_id,)))
        floor = {(q["track_id"], q["frame_index"]): (q["x_m"], q["y_m"]) for q in s4u.tables["object_state"] if q["x_m"] is not None}
        params = v2.stitch_params()
        fr = {f["frame_index"]: f for f in s1["frame"] if f["eligible"]}
        accepted = stitching.links(stitching.tracks_of(s3c.tables), fr, s1["coverage_segment"], params, floor)
        sid = stitching.stitch_ids(stitching.chains([x["trk_id"] for x in s3c.tables["track"]], accepted), stitching.natural_keys(s3c.tables))
        s3s = stitching.apply(SimpleNamespace(tables=s3c.tables), sid, spec_("S3", (sc.trc_id(pkg["run_config"], g, stitch=params),), (s2a.artifact_id,)))
        s4c = builder.SubstrateBuilder().build(s1, s3s, {}, cal, t24_cfg, spec_("S4", (sbc, gcf_t24), (s3s.artifact_id,)))
        s5a = s5.build(s1, s4c, c5, spec_("S5", (rcf,), (s4c.artifact_id, s3s.artifact_id)), members=providers.stitch_members(s3s.tables))
        for a in (s3c, s3s, s4c, s5a):
            keep(a)
        # overlay: the stitched track boxes the rules used, and the S1 PTS of every frame (D-72 R7)
        cls = {x["track_local_id"]: x["class"] for x in s3s.tables["track"]}
        boxes = {}
        for p in s3s.tables["track_point"]:
            if p.get("bbox_xyxy_px") is not None:
                boxes.setdefault(str(p["frame_index"]), []).append({"stitch_id": p["stitch_id"], "class": cls[p["track_nk"][1]],
                                                                   "box": [float(v) for v in p["bbox_xyxy_px"]], "state": p.get("state")})
        pts_s = {str(f["frame_index"]): f["t_tl_s"] for f in s1["frame"] if f["eligible"]}
        (out / "overlay").mkdir(parents=True, exist_ok=True)
        (out / "overlay" / f"{rec}.json").write_text(json.dumps({"rec_id": rec, "s3_stitched": s3s.artifact_id, "frame_t_tl_s": pts_s, "boxes": boxes}, sort_keys=True))
        tracks = {x["class"]: 0 for x in s3s.tables["track"]}
        for x in s3s.tables["track"]:
            tracks[x["class"]] += 1
        rows_out.append({"clip": clip, "view": view, "kind": scene["kind"], "family": scene["family"], "rec_id": rec, "camera_id": cam_id,
                         "video": cams[view][0].uri, "video_sha256": cams[view][0].sha256, "video_size": cams[view][0].size_bytes,
                         "fps": fps, "frames": n, "width": summ["width_px"], "height": summ["height_px"],
                         "s0": s0_id, "s1": s1a.artifact_id, "s2": s2a.artifact_id, "s3": s3c.artifact_id, "s3_stitched": s3s.artifact_id,
                         "s4": s4c.artifact_id, "s5": s5a.artifact_id, "calibration_tier": cal["calibration_tier"],
                         "detections": {k: sum(1 for d in dets if d["class"] == k) for k in ("person", "forklift")}, "tracks": tracks,
                         "stitch_links": len(accepted), "episodes": len(s5a.tables["episode"]),
                         "episode_labels": sorted(e["summary_label"] for e in s5a.tables["episode"])})
        print(json.dumps({k: rows_out[-1][k] for k in ("clip", "view", "detections", "tracks", "episodes", "episode_labels")}), flush=True)
    return rows_out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--perception", choices=("oracle", "detector_s2", "detector_gd"), required=True)
    ap.add_argument("--renders", required=True)
    ap.add_argument("--p0", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--clips", nargs="*", default=list(CLIPS))
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    prov = provenance()
    cams = [row for clip in args.clips for row in run_clip(clip, args, prov, out)]
    manifest = {"source": DATASET, "data_origin": DATA_ORIGIN, "perception": args.perception, "configuration": "BL-6",
                "code_commit": prov[0], "environment_digest": prov[1], "clips": args.clips,
                "renders_root": os.path.relpath(Path(args.renders).resolve(), ROOT), "cameras": cams,
                "statement": "D-72 workstream B demonstration source; synthetic R0 renders; not scientific evidence"}
    (out / "render_demo_manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    print("manifest", out / "render_demo_manifest.json")


if __name__ == "__main__":
    main()
