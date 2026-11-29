# Experiment record — M1c.1 P0: existing computer-vision pipeline on the two rendered scenes (exploratory synthetic)

**Author:** Claude Code. **Date:** 2026-11-28. **Status:** executed on R0 clips E1_1001 and E2_2006. Exploratory synthetic evidence. Nothing is validated and no criterion is applied. These are automated footage-only outputs scored against an independent simulator reference. The oracle and reference-input arms are diagnostic comparators only. **Trigger:** the Research Owner's post-review direction, item 4. **Tables:** [`p0_report.md`](p0_report.md), generated from [`p0_results.json`](p0_results.json). The evaluation ran twice with byte-identical output (SHA-256 `d669be0c…`).

## Pipeline and isolation

1. **Staging** (`p0_stage.py`, main `.venv`). `render_io.load_inference` copies frames and the RGB-scaled calibration only, into `out/m1c/p0/staged/<clip>/`, with a SHA-256 manifest. Simulator `reference/` and `sim/` paths are refused, including through links (`p0_common.guard`, tests).
2. **Detection** (`p0_detect.py`, `.venv-det`). Every arm runs under `tools/offline_tests.sh` with `HF_HUB_OFFLINE`, using local weights only and reading the staged tree only.

   | Arm | Model | Classes | Score floor | Frames |
   |---|---|---|---|---|
   | `s2` | Registered S2: YOLO-World v2-s, imgsz 640 | person, forklift | 0.05 (thresholds person 0.20, forklift 0.05) | all |
   | `ywx` | The same model | adds pallet, cardboard box (both mapped to load), wheel, boot | 0.05 (exploratory threshold 0.20 for the added classes) | all |
   | `gd` | Grounding DINO tiny, pinned revision | same as `ywx` | 0.30 | E1 every frame; E2 every 4th (recorded stride; about 20 s per frame on this CPU) |
   | `frcnn` | torchvision Faster R-CNN R50-FPN v2, COCO | person; truck as a forklift proxy | 0.30 | all |

3. **Tracking.** ByteTrack C' is the registered S2 tracker, with thresholds aligned to S2. `p0_track.py` re-runs it, plus one diagnostic variant with `fuse_score` off.
4. **Appearance-independent challenger** (`p0_bgs.py`). OpenCV MOG2 background subtraction per fixed camera. It produces class-free foreground boxes, which are classed by floor extent from the declared class sizes, with no reference input.
5. **Geometry.** These are unchanged:
   - the box anchors `B-raw` and `B-T24` (frozen v2 anchor and resolution gate);
   - heading from motion;
   - `rq1.substrate.geometry.clearance`.

   New **automated landmark path W** (`p0_evaluate.wheel_pose`):
   - "wheel" boxes inside the detected forklift box are anchored at the bottom-centre (eye) or centre (ceiling) and projected to the floor;
   - the declared wheel layout is fitted with **unknown correspondences** (every assignment tried, smallest residual kept, rejected above 0.5 m);
   - this runs per view and pooled over both views.
6. **Scoring** (`p0_evaluate.py`), evaluation only:
   - reference visible boxes from the render masks;
   - positions, yaw and load height from `sim/scene_spec.json`;
   - matching at IoU ≥ 0.5.

## Results

### Detection and classification

**Registered S2 recall is low on these renders.**

| Clip | Class | Ceiling | Eye |
|---|---|---|---|
| E1 | person | 0.20 | 0.37 |
| E1 | forklift | 0.20 | 0.48 |
| E2 | person | 0.24 | 0.34 |
| E2 | forklift | 0.00 | 0.00 |

- There are almost no false boxes. The detector is not confused: it does not respond to these objects.
- Missed and detected people have similar visible sizes (median 1,400–2,200 px), so size is not the cause.
- Inspection of frames shows the cause is **appearance**. A clearly visible procedural person at eye level receives no box even at score 0.05, and the procedural forklift scores at most 0.19–0.25. The untextured, low-detail assets are outside the detector's learned appearance.
- **Faster R-CNN (COCO)** is worse still on people: person recall 0.00 / 0.07 in E1 and 0.01 / 0.11 in E2 (ceiling / eye), at 8.4–8.8 s per frame. Its "truck" proxy matches the E1 eye-view forklift in 0.49 of frames and the ceiling view in none.
- **Grounding DINO tiny** recognises these assets much better on E1, but costs about 20 s per frame on this CPU.

  | E1 class | Ceiling recall | Eye recall |
  |---|---|---|
  | forklift | 0.96 | 0.65 |
  | person | 0.56 | 0.86 |

  Its "cardboard box" and "pallet" boxes fire on stored rack goods (190–225 false load boxes in E1). Open-vocabulary load detection does not separate the carried load from stored goods.
- **Background subtraction** finds moving people regardless of appearance: class-agnostic recall 0.77–0.81 in both clips and views. It cannot see the stationary E2 forklift and load. My size rule misclasses ceiling-view people (the head projects far across the floor), and noise components produce many false boxes. It works as a proposal source, not as a classifier.

### Tracking and identity

- ByteTrack C' confirms **no forklift track in either clip**, although E1 has forklift detections in 49 eye-view frames, many of them consecutive.
- **Mechanism (verified).** With `fuse_score` the association similarity is IoU × score. Forklift scores of about 0.05–0.25 cannot reach the 0.2 similarity that `match_thresh` 0.8 requires, so new tracks are never confirmed.
- With `fuse_score` off (diagnostic only), the E1 eye-view forklift is tracked on 46 of 100 frames with one identity, and the ceiling view on 18. E2 has no forklift detections at all, so no variant can track it.
- Person tracks hold one identity with no switches wherever detections exist.
- A re-run of the registered tracker reproduces the in-run log exactly.

**Implication.** Under C' the class thresholds and score fusion are inconsistent for any class that scores below about 0.2. This is a pipeline-configuration finding for any later detector change. It is not a proposed setting.

### Landmarks and physical measurement

- **The box anchor is the dominant position error, even with a perfect detector.** With the oracle mask box, B-T24 gives:

  | Clip | Class | Ceiling | Eye |
  |---|---|---|---|
  | E1 | forklift | 1.59 m RMSE | — |
  | E1 | person | 0.56 m | 0.19 m |
  | E2 | forklift | 0.86 m | — |

  This matches X1, where the anchor was the main E1 error source.
- **Automated wheel landmarks work on E1 (Grounding DINO).**
  - Wheel boxes cover 188 of 267 inferable eye-view wheel contacts, with the bottom-centre anchor a median **1.1 px** from the true contact point.
  - On the ceiling they cover 142 of 320, at a median of 10 px.
  - The unlabelled rigid fit gives forklift position errors:

    | View | Frames | Median | RMSE | Median fit residual |
    |---|---|---|---|---|
    | eye | 61 | 0.10 m | 0.79 m | |
    | ceiling | 68 | 0.34 m | 0.70 m | |
    | both views pooled | 70 | **0.11 m** | **0.27 m** | 0.08 m |

    That compares with Grounding DINO B-T24 on the ceiling at 1.30 m median and 1.97 m RMSE.
  - The difference between median and RMSE comes from wrong assignments and two-point fits.
  - The extended YOLO-World vocabulary found no usable wheel boxes. Boot boxes almost never covered a foot contact (25 of 103 on the ceiling, 2 of 131 at eye level).
- **E1 clearance from automated outputs.**

  | Method | Pair frames | RMSE | Bias | Reference frames below 3 m: also flagged / unknown |
  |---|---|---|---|---|
  | W, pooled views (Grounding DINO) | 54 | 0.42 m | +0.24 m | 18 of 29 / 9 |
  | W, eye only | 39 | 0.10 m | | |
  | B-T24, ceiling (Grounding DINO) | 34 | 1.45 m | +0.94 m | 12 of 29 / 10 |
  | Registered S2 path | 0 | | | 0 of 29 / 29 |

  - The registered path gives **no clearance at all**: it has no forklift track or heading, and the eye-view positions are gated.
  - The reference minimum is −0.28 m, a footprint overlap in this generated approach. The ceiling box-path minima stay positive: Grounding DINO B-T24 0.66 m, B-raw 0.97 m, and the oracle box 0.58 m. The closest approach is therefore understated, as X2 S3 predicted. The eye B-raw path reaches −0.71 m, but with a bias of −0.57 m.
- **The resolution gate removes the far views.** Rendering at 50 % doubles m/px. The frozen T24.2 gate (0.1 m/px) rejects 82 of the 100 oracle eye-view forklift positions in E1 and every eye-view position in E2.

### Complementary views

- In E1 the two views complement each other mainly for the person. Grounding DINO B-T24 has a person position in 55 frames from either view, against 36 on the ceiling and 41 at eye level.
- The pooled wheel landmarks improve forklift pose: median 0.11 m against 0.34 m ceiling-only, and RMSE 0.27 m against 0.70–0.79 m single-view.

### E2 elevated load and projected occupancy

- The reference has 9 worker-under-load frames.
- **No automated arm detects the stationary E2 forklift.** Box-path forklift yaw is unavailable in every frame, because the forklift is stationary and heading from motion is undefined. The load placement therefore cannot be automated with the existing path.
- **Diagnostic** (automated worker against the *reference* load rectangle):
  - Even the oracle ceiling box classifies only 2 of the 9 frames inside, 4 outside and 3 unknown. The ceiling box anchor puts the worker beside the load when the feet are hidden under it.
  - The eye view gives no worker estimate during those frames.
- **Load height from a single ceiling box is unobservable**, as X1 found: the oracle box with the reference-placed xy gives an RMSE of 1.54 m (bias −1.54 m).
- The eye-view load is hidden by the rack (R0: 0 of 400 load corners inferable).
- Background subtraction gives a worker position on the ceiling in 5 of the 9 frames: 2 inside, 3 outside and 4 unknown, against the same reference rectangle.

**Grounding DINO on E2** (every 4th frame: 25 frames per view).
- **Detection.** The forklift on the ceiling: recall 0.96. The load on the ceiling: 1.00, with 48 false load boxes on rack goods. Person: 0.48 on the ceiling and 0.64 at eye level. The forklift at eye level: 0.00 (2,600 px, mostly hidden).
- **Wheel landmarks.** Boxes cover 44 of 100 inferable ceiling wheel contacts and 48 of 73 eye ones, at a median 1.1–1.7 px from the contact point.
- **Complementary views resolve the forklift pose.** Each single view sees only the two near-side wheels, and a two-point fit cannot tell which pair it is seeing: single-view median error is 1.12 m (ceiling) and 1.19 m (eye). Pooling both views' candidates gives **median 0.04 m and RMSE 0.05 m on 24 of 25 frames** (median fit residual 0.05 m).
- **Front/back ambiguity, and an automated cue.** The four-wheel layout is symmetric front-to-back, so the pose cannot say which end carries the forks. Placing the declared load from the pooled pose gives a mean IoU with the true load rectangle of only 0.44: the end is wrong in 13 of 24 frames. With the end known (a reference-chosen diagnostic), IoU is 0.95.
  - The automated cue keeps the end whose predicted load centre lies nearer the camera ray through the ceiling "load" detection. It is height-independent, and excludes the forklift box itself and anything beyond one box size. It gives **IoU 0.95 on all 24 frames**.
  - **Caveat.** I designed and debugged this cue while inspecting E2_2006. A floor-projected first version (0.21) and a candidate window that missed the carried load were corrected using this clip. This is development evidence on one scene, not an evaluation. The load is placed from the declared fork offset, which per X2 S5 measures forklift pose plus declared placement, not the load itself.
- **Occupancy is still not automated here.** None of the 9 reference worker-under-load frames has an automated worker position. Two fall on processed frames, and the worker's feet are hidden under the load on the ceiling view. A ceiling box gives a load height RMSE of 1.66 m, unobservable as before.

### Cost

On this 4-core CPU:

| Method | Time per frame |
|---|---|
| S2 YOLO-World | 0.33–0.45 s |
| Grounding DINO tiny | about 20 s |
| Faster R-CNN | about 8 s |
| Background subtraction | about 0.02 s |

## What this establishes and what it does not

- **Established on these two renders.** The registered S2 + ByteTrack + box geometry pipeline cannot recover the E1 clearance or the E2 occupancy. The failure is quantified stage by stage:
  - recognition of the procedural assets;
  - tracker confirmation of low-score classes;
  - the box-anchor error;
  - the resolution gate at 50 % resolution;
  - heading for stationary machinery;
  - single-view load height.

  An open-vocabulary detector with automated wheel landmarks and a rigid fit reduces the forklift pose error about tenfold on E1. Pooling both views resolves the E2 pose to about 4 cm, and fixes the load's end with a ceiling cue. That is the first automated evidence for the landmark route that X1 screened with ideal identities, and the first concrete case of object-level complementary-view fusion (Codex's recommendation).
- **Not established.**
  - Any performance on real footage. The appearance failure belongs to these assets.
  - Population rates: there are two scenes and one trajectory each.
  - Any comparison that selects an architecture.
  - The wheel and cue path on unseen scenes (the cue was developed on E2_2006).
  - Automated worker positions under the load, and therefore automated E2 occupancy.
  - Load height.
  - Any foot-contact automation.

## Next rendering requirements (Owner item 5)

1. **Asset realism is the binding constraint.** Pretrained detectors need people and forklifts that resemble real ones: articulated people with clothing and skin variation, and forklift models with realistic parts and materials. Options:
   - higher-fidelity procedural modelling (no approval needed, but slow);
   - freely licensed (CC0) human and vehicle assets, which **need Owner download approval** under §0;
   - fine-tuning detectors on renders (a training allocation, which needs approval).
2. **Resolution and camera placement.** Render eye views at 100 %, or move them closer: at 50 % the frozen gate removes them. Add closer and steeper eye placements, and an E2 eye view that is not blocked by the target rack.
3. **E2 needs moving and stationary forklifts, and visible load geometry.** A stationary forklift defeats heading from motion, and both detectors and background subtraction miss it. Load-pose evidence needs a view where the load and its corners are visible.
4. **Contiguous clips at 10 fps remain necessary** for tracking and speed. A short sparse-frame appearance screen can test new assets before committing about 45 CPU-min per clip.
5. **Annotation (D-71.2).** Wheel contacts are directly visible in the eye view, and Grounding DINO localises them at about 1 px. Ceiling foot and wheel contacts are never directly visible (R0). Sample the 50 frames to include both, plus frames with occluded feet under the load.

## Reproduce

```
PYTHONPATH=src .venv/bin/python research/m1c/p0_stage.py out/m1c/render/clips/E1_1001 out/m1c/render/clips/E2_2006
tools/offline_tests.sh env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src ../ai-surveillance/.venv-det/bin/python research/m1c/p0_detect.py out/m1c/p0/staged/E1_1001 s2 ywx gd frcnn
tools/offline_tests.sh env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 P0_GD_STRIDE=4 PYTHONPATH=src ../ai-surveillance/.venv-det/bin/python research/m1c/p0_detect.py out/m1c/p0/staged/E2_2006 s2 ywx frcnn gd
tools/offline_tests.sh env PYTHONPATH=src ../ai-surveillance/.venv-det/bin/python research/m1c/p0_track.py E1_1001 E2_2006
PYTHONPATH=src .venv/bin/python research/m1c/p0_bgs.py E1_1001 E2_2006
PYTHONPATH=src .venv/bin/python research/m1c/p0_evaluate.py && .venv/bin/python research/m1c/p0_report.py
```

Staged manifests: E1 `07b2faa1…`, E2 `51fa0223…`. Detector raw outputs are in `out/m1c/p0/raw/` (git-ignored). The weights are those recorded in `research/m1b/zero_shot_weights.json` and the torchvision cache.
