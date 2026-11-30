"""P0 step 2 (.venv-det, offline): detectors on a staged RGB-only clip, then ByteTrack on the registered S2 arm.

  tools/offline_tests.sh env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
      ../ai-surveillance/.venv-det/bin/python research/m1c/p0_detect.py out/m1c/p0/staged/E1_1001 [arm ...]
  -> out/m1c/p0/raw/<clip>/<arm>.json

Arms (all local weights; hashes recorded in research/m1b/zero_shot_weights.json):
  s2   YOLO-World v2-s, set_classes(["person", "forklift"]), conf 0.05, imgsz 640, CPU: the registered S2 path
       (zero_shot_probe.yolo_world). Thresholds person 0.20 / forklift 0.05 (rq1.perception.s2.THRESHOLDS) are applied
       before ByteTrack with the C' parameters (bytetrack.cprime_params), as in the pilot run.
  ywx  YOLO-World v2-s with an exploratory vocabulary for the load and landmarks:
       person, forklift, pallet, cardboard box, wheel, boot. Raw boxes >= 0.05; no tracker.
  gd   Grounding DINO tiny (pinned revision), same exploratory vocabulary. Raw boxes >= 0.05.
  frcnn torchvision Faster R-CNN R50-FPN v2 (COCO, local cache): person, and truck as a forklift proxy. Raw boxes >= 0.05.
The input is the staged tree only: a path containing a `reference` or `sim` component is refused.
"""
from __future__ import annotations

import json
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/m1b"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import zero_shot_probe as zp  # noqa: E402  (sets YOLO/HF environment to local folders)

import cv2  # noqa: E402
from p0_common import S2_THRESHOLDS, guard  # noqa: E402

EXT_CLASSES = ("person", "forklift", "pallet", "cardboard box", "wheel", "boot")
RAW = ROOT / "out/m1c/p0/raw"
# Frame stride per arm (P0_GD_STRIDE env): Grounding DINO costs several seconds per frame on this CPU; a stride is recorded.
STRIDE = {"gd": int(os.environ.get("P0_GD_STRIDE", "1"))}


def yolo_world(classes):
    zp.ultralytics_settings()
    from ultralytics import YOLOWorld
    model = YOLOWorld(str(zp.YW_FILE))
    model.set_classes(list(classes))
    names = model.names

    def one(img):
        r = model.predict(img[:, :, ::-1], conf=zp.SCORE_MIN, device="cpu", verbose=False)[0]
        b = r.boxes
        return [{"class": names[int(c)], "box": [round(float(v), 3) for v in xyxy], "score": round(float(s), 6)}
                for xyxy, s, c in zip(b.xyxy.tolist(), b.conf.tolist(), b.cls.tolist())]
    return one


def grounding_dino(classes):
    import torch
    from huggingface_hub import snapshot_download
    from PIL import Image
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
    path = snapshot_download(zp.GD_REPO, revision=zp.GD_REV, allow_patterns=list(zp.GD_FILES), local_files_only=True)
    processor = AutoProcessor.from_pretrained(path)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(path, use_safetensors=True).eval()
    text = ". ".join(classes) + "."
    spans, pos = {}, 1
    for c in classes:
        n = len(processor.tokenizer(c, add_special_tokens=False)["input_ids"])
        spans[c] = list(range(pos, pos + n))
        pos += n + 1

    def one(img):
        h, w = img.shape[:2]
        inputs = processor(images=Image.fromarray(img), text=text, return_tensors="pt")
        with torch.no_grad():
            out = model(**inputs)
        prob = out.logits[0].sigmoid()
        per = torch.stack([prob[:, spans[c]].max(1).values for c in classes], 1)
        score, cls = per.max(1)
        keep = (score >= zp.SCORE_MIN).nonzero().flatten().tolist()
        boxes = out.pred_boxes[0]
        dets = []
        for q in keep:
            cx, cy, bw, bh = boxes[q].tolist()
            dets.append({"class": classes[int(cls[q])], "box": [round((cx - bw / 2) * w, 3), round((cy - bh / 2) * h, 3),
                                                               round((cx + bw / 2) * w, 3), round((cy + bh / 2) * h, 3)],
                         "score": round(float(score[q]), 6)})
        return sorted(dets, key=lambda d: -d["score"])
    return one


def frcnn():
    """torchvision Faster R-CNN ResNet-50 FPN v2, COCO weights from the local cache (out/m1b/weights/torch; recorded by
    research/m1b/detector_probe.py). COCO has no forklift: "truck" is kept as an exploratory forklift proxy."""
    os.environ["TORCH_HOME"] = str(ROOT / "out/m1b/weights/torch")
    import torch
    from torchvision.models import detection as D
    w = D.FasterRCNN_ResNet50_FPN_V2_Weights.COCO_V1
    model = D.fasterrcnn_resnet50_fpn_v2(weights=w, box_score_thresh=zp.SCORE_MIN).eval()
    names = w.meta["categories"]
    torch.set_num_threads(4)

    def one(img):
        x = torch.from_numpy(img).permute(2, 0, 1).float() / 255.0
        with torch.no_grad():
            r = model([x])[0]
        return [{"class": names[int(c)], "box": [round(float(v), 3) for v in b], "score": round(float(s), 6)}
                for b, s, c in zip(r["boxes"].tolist(), r["scores"].tolist(), r["labels"].tolist())
                if names[int(c)] in ("person", "truck")]
    return one


def model_identity(arm):
    """Detector identity recorded in the raw output (X4-02): weight files and their SHA-256, model revision, library
    versions. Recording only; detection is unchanged."""
    import importlib.metadata as md
    libs = {}
    for name in ("torch", "transformers", "ultralytics"):
        try:
            libs[name] = md.version(name)
        except md.PackageNotFoundError:
            libs[name] = None
    if arm == "gd":
        snap = zp.WEIGHTS / "hf/hub" / ("models--" + zp.GD_REPO.replace("/", "--")) / "snapshots" / zp.GD_REV
        return {"repo": zp.GD_REPO, "revision": zp.GD_REV, "libraries": libs,
                "weights_sha256": {f: zp.sha256(snap / f) for f in sorted(zp.GD_FILES) if (snap / f).exists()}}
    if arm in ("s2", "ywx"):
        clip_te = zp.YW_FILE.parent / "clip/ViT-B-32.pt"
        w = {zp.YW_FILE.name: zp.sha256(zp.YW_FILE)}
        if clip_te.exists():
            w["clip/ViT-B-32.pt"] = zp.sha256(clip_te)
        return {"repo": "ultralytics yolov8s-worldv2", "revision": None, "libraries": libs, "weights_sha256": w}
    return {"repo": arm, "revision": None, "libraries": libs, "weights_sha256": None}


def track(dets_by_view):
    from rq1.tracking import bytetrack
    params = bytetrack.cprime_params(bytetrack.default_config()["params"], S2_THRESHOLDS)
    out = {}
    for view, per_frame in dets_by_view.items():
        frames = sorted(int(k) for k in per_frame)
        rows = []
        for k in frames:
            for i, d in enumerate(per_frame[str(k)]):
                if d["score"] >= S2_THRESHOLDS[d["class"]]:
                    rows.append({"frame_index": k, "det_index": i, "class": d["class"], "bbox_xyxy_px": d["box"], "score": d["score"]})
        out[view] = {c: bytetrack.run_class(frames, rows, c, params[c]) for c in bytetrack.CLASSES}
    return {"tracker": "ByteTrack C' (rq1.tracking.bytetrack.cprime_params, S2 thresholds)", "params": params, "logs": out}


def main():
    clip = guard(Path(sys.argv[1]))
    arms = sys.argv[2:] or ["s2", "ywx", "gd"]
    cal = json.loads(guard(clip / "calibration.json").read_text())
    (RAW / clip.name).mkdir(parents=True, exist_ok=True)
    for arm in arms:
        make = {"s2": lambda: yolo_world(zp.CLASSES), "ywx": lambda: yolo_world(EXT_CLASSES), "gd": lambda: grounding_dino(EXT_CLASSES),
                "frcnn": frcnn}[arm]
        t0 = time.perf_counter()
        one = make()
        load_s = time.perf_counter() - t0
        dets, times = {}, {}
        for view in sorted(cal["cameras"]):
            dets[view], times[view] = {}, []
            for p in sorted(guard(clip / view).glob("frame_*.png")):
                k = int(p.stem.split("_")[1])
                if k % STRIDE.get(arm, 1):
                    continue
                img = cv2.imread(str(guard(p)), cv2.IMREAD_COLOR)[:, :, ::-1].copy()
                t1 = time.perf_counter()
                dets[view][str(k)] = one(img)
                times[view].append(round(time.perf_counter() - t1, 4))
        res = {"arm": arm, "classes": list(zp.CLASSES if arm == "s2" else ("person", "truck") if arm == "frcnn" else EXT_CLASSES), "score_floor": zp.SCORE_MIN,
               "staged_manifest_sha256": json.loads((clip / "staged_manifest.json").read_text())["files_sha256"],
               "python": platform.python_version(), "frame_stride": STRIDE.get(arm, 1), "model": model_identity(arm), "model_load_s": round(load_s, 2), "frame_s": times, "detections": dets}
        (RAW / clip.name / f"{arm}.json").write_text(json.dumps(res, sort_keys=True))
        if arm == "s2":
            res["tracking"] = track(dets)
            (RAW / clip.name / f"{arm}.json").write_text(json.dumps(res, sort_keys=True))
        mean = sum(sum(v) for v in times.values()) / max(1, sum(len(v) for v in times.values()))
        print(json.dumps({"clip": clip.name, "arm": arm, "mean_frame_s": round(mean, 3)}), flush=True)


if __name__ == "__main__":
    main()
