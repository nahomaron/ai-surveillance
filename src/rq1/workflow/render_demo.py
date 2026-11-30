"""D-72 workstream B: the demonstration source built from the M1c.1 R0 rendered clips (Owner final direction, 30 Nov 2026).

`RenderDemoSource` has the interface of `demo.SdgDemoSource` (runs_by_family, recordings, camera), so `demo.draw_demo`,
T23.2 intake, grouping, the calendar and the whole T23 workflow run unchanged. It reads only the output of
`research/workflow/demo_render_build.py`: `render_demo_manifest.json`, the stage artifacts it lists, the encoded videos and
the overlay files. Nothing from an SDG store is read; the legacy S0 index is never opened.

Fail closed (D-72 safeguard review, D1/D2): every artifact directory must verify to its manifest ID
(`rq1.ids.artifact.verify`), every video must equal its manifest SHA-256 and size, and every path must sit under the
source root and pass the closed-lineage rule. Any mismatch refuses the whole source.

Execution modes (Owner final direction section 3) and their banners:
  detector_gd / detector_s2  "Detector-based synthetic prototype demonstration."
  oracle                     "Oracle-perception synthetic prototype demonstration."
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from rq1.custody import closed_lineage as custody
from rq1.ids import artifact as artifacts
from rq1.review import protocol as P
from rq1.schema.errors import ContractError

MODES = {
    "detector_gd": ("Detector-based synthetic prototype demonstration.",
                    "Detections: Grounding DINO tiny, an exploratory open-vocabulary detector run on these renders (not the registered "
                    "v2 detector). Tracking, distances and candidate events: the implemented pipeline (ByteTrack, T25 stitching, "
                    "T24 geometry, BL-6 rules at the frozen v2 values)."),
    "detector_s2": ("Detector-based synthetic prototype demonstration.",
                    "Detections: the registered v2 detector (YOLO-World v2-s). Tracking, distances and candidate events: the "
                    "implemented pipeline (ByteTrack, T25 stitching, T24 geometry, BL-6 rules at the frozen v2 values)."),
    "oracle": ("Oracle-perception synthetic prototype demonstration.",
               "Object boxes come from the renderer's class masks, not from a detector. Tracking, distances and candidate events: "
               "the implemented pipeline (ByteTrack, T25 stitching, T24 geometry, BL-6 rules at the frozen v2 values)."),
}
COMMON = ("Two synthetic Blender scenes (10 s each, two camera views) with procedural people and forklifts; role-play "
          "managers. Not evidence of AI accuracy or of real-world warehouse performance. Distances are rough camera estimates.")
# T23.21 (c): both views of one R0 clip are rendered from one scene frame clock (research/m1c/render/R0_record.md).
RENDER_TIMEBASE_REF = "research/m1c/render/R0_record.md: both views of a clip are rendered from one scene frame clock"
OVERLAY_COLOURS = {"person": "#ff8c00", "forklift": "#1e90ff"}


def banner(source_path: str | None) -> str | None:
    """The fixed banner text of a render store (None for any other store)."""
    mode = (source_path or "").removeprefix("r0_render_")
    if not (source_path or "").startswith("r0_render_") or mode not in MODES:
        return None
    head, how = MODES[mode]
    return f"{head} {how} {COMMON}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class RenderDemoSource:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.manifest = json.loads(self._file("render_demo_manifest.json").read_text())
        mode = self.manifest["perception"]
        if mode not in MODES:
            raise ContractError("ERR-SPEC", f"unknown perception mode {mode!r}")
        self.mode = mode
        self.configuration = self.manifest["configuration"]
        self.path = f"r0_render_{mode}"
        self.source_root = self.root.name
        self.timebase_evidence_ref = RENDER_TIMEBASE_REF
        self.source_quality = {"config": self.configuration, "path": self.path}  # no figure recorded for this source
        self.cameras = {c["rec_id"]: c for c in self.manifest["cameras"]}
        for cam in self.cameras.values():  # fail closed before anything is used
            for stage in ("s0", "s1", "s2", "s3", "s3_stitched", "s4", "s5"):
                folder = self._dir("artifacts", cam[stage])
                if artifacts.verify(str(folder)) != cam[stage]:
                    raise ContractError("ERR-LEAKAGE", f"artifact {cam[stage]} does not verify to its manifest ID")
            video = self._file(cam["video"])
            if video.stat().st_size != cam["video_size"] or _sha256(video) != cam["video_sha256"]:
                raise ContractError("ERR-LEAKAGE", f"video {cam['video']} differs from its manifest hash")

    def _dir(self, *parts: str) -> Path:
        path = custody.checked_path(self.root, self.root.joinpath(*parts))
        if not path.is_dir():
            raise ContractError("ERR-SPEC", f"missing source folder {'/'.join(parts)}")
        return path

    def _file(self, *parts: str) -> Path:
        return custody.checked_file(self.root, self.root.joinpath(*parts))

    def _table(self, art: str, name: str, **kw) -> list[dict[str, Any]]:
        return pq.read_table(self._file("artifacts", art, f"{name}.parquet"), **kw).to_pylist()

    def runs_by_family(self) -> dict[str, list[str]]:
        fam: dict[str, set[str]] = {}
        for c in self.cameras.values():
            fam.setdefault(c["family"], set()).add(c["clip"])
        return {k: sorted(v) for k, v in sorted(fam.items())}

    def recordings(self, run: str) -> list[str]:
        recs = sorted(r for r, c in self.cameras.items() if c["clip"] == run)
        if not recs:
            raise ContractError("ERR-SPEC", "Unknown demonstration run")
        return recs

    def overlay(self, rec: str) -> dict[str, Any]:
        return json.loads(self._file("overlay", f"{rec}.json").read_text())

    def camera(self, rec: str) -> dict[str, Any]:
        cam = self.cameras.get(rec)
        if cam is None:
            raise ContractError("ERR-SPEC", "Unknown demonstration recording")
        video = self._file(cam["video"])
        segments = [{k: s[k] for k in ("t_start_tl_s", "t_end_tl_s", "coverage_state")} for s in self._table(cam["s1"], "coverage_segment")]
        times = {f["frame_index"]: f["t_tl_s"] for f in self._table(cam["s1"], "frame", columns=["frame_index", "t_tl_s"])}
        summary = self._table(cam["s1"], "decode_summary")[0]
        manifest = json.loads(self._file("artifacts", cam["s5"], "manifest.json").read_text())
        config_id = manifest["spec"]["config_ids"][0]
        methods = {r["geometry_method"] for r in self._table(cam["s4"], "object_state", columns=["geometry_method"])}
        method = methods.pop() if len(methods) == 1 else None
        pows = {r["pow_id"]: json.dumps([r["person_track_id"], r["forklift_track_id"], r["start_frame"]], separators=(",", ":"))
                for r in self._table(cam["s4"], "pow", columns=["pow_id", "person_track_id", "forklift_track_id", "start_frame"])}
        pair = {(r["pow_nk"], r["frame_index"]): r for r in self._table(
            cam["s4"], "pair_series", columns=["pow_nk", "frame_index", "clearance_sigma_m", "sigma_status", "q_state", "q_reasons"])}
        rec_start, rec_end = summary["extent_start_tl_s"], summary["extent_end_tl_s"]
        out = {"rec_id": rec, "camera_id": cam["camera_id"], "s1": cam["s1"], "segments": segments, "episodes": [],
               "s5": cam["s5"], "has_source_output": True}
        for row in self._table(cam["s5"], "episode"):
            iplus_end = times.get(row["attr_end_frame_excl"], rec_end)
            start, end = P.clip_window(row["t_start_tl_s"], iplus_end, rec_start, rec_end, P.PARAMS["c_pad_s"])
            ps = pair.get((pows.get(row["pow_id"]), row["minclr_frame"])) or {}
            out["episodes"].append({
                "ep_id": row["ep_id"], "recording_id": rec, "camera_id": row["camera_id"], "config_id": config_id,
                "g2_label": P.g2_from_flags(lbl_NM=row["lbl_NM"], lbl_UD=row["lbl_UD"], lbl_CT=row["lbl_CT"]),
                "summary_label": row["summary_label"], "local_t_start_s": row["t_start_tl_s"], "local_t_end_s": row["t_end_tl_s"],
                "minclr_m": row["minclr_m"], "minclr_m_null_reason": row["minclr_m_null_reason"], "geometry_method": method,
                "E_ep": row["E_ep"], "video": str(video),
                "calibration_tier": cam["calibration_tier"], "clearance_sigma_m": ps.get("clearance_sigma_m"),
                "sigma_status": ps.get("sigma_status"), "q_state": ps.get("q_state"), "q_reasons": ps.get("q_reasons") or [],
                "prov_class": None, "s4_artifact_id": cam["s4"],
                "fps": 1.0 / summary["delta_nom_s"], "clip_start_s": start, "clip_end_s": end,
                "width": summary["width_px"], "height": summary["height_px"], "synthetic": True, "s5_artifact_id": cam["s5"]})
        return out


def outlines(overlay: dict[str, Any], start_s: float, end_s: float) -> list[dict[str, Any]]:
    """The existing review player's outline format: one entry per stitched track, boxes as [t, x1, y1, x2, y2] in
    video time. Video time of frame k = its S1 timeline time minus the first frame's (the encoded file starts at PTS 0)."""
    times = {int(k): v for k, v in overlay["frame_t_tl_s"].items()}
    t0 = min(times.values())
    tracks: dict[str, dict[str, Any]] = {}
    for k, boxes in sorted(overlay["boxes"].items(), key=lambda kv: int(kv[0])):
        t = times[int(k)] - t0
        if not (start_s - 1e-9 <= times[int(k)] <= end_s + 1e-9):
            continue
        for b in boxes:
            entry = tracks.setdefault(b["stitch_id"], {"colour": OVERLAY_COLOURS.get(b["class"], "#888888"),
                                                       "label": f"{b['class']} (AI)", "boxes": []})
            entry["boxes"].append([round(t, 4), *[round(v, 1) for v in b["box"]]])
    return [tracks[k] for k in sorted(tracks)]
