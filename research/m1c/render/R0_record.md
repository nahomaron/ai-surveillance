# Experiment record — M1c.1 R0: local renderer, benchmark and landmark feasibility (exploratory synthetic)

**Author:** Claude Code. **Date:** 2026-11-28. **Status:** implemented and executed on two clips. Exploratory synthetic evidence only. Nothing here is validated, no criterion is applied, and the record says nothing about automated computer-vision accuracy. **Authority:** D-71.1 option A (WORKPLAN §0 row D-71.1). **Owner review item:** 2 (landmark identification feasibility).

## Renderer

- **Blender 4.5.17 LTS** (build `2f5ec98689b8`). This is the last LTS line that supports Intel macOS. It was installed from the official dmg at `../tools/Blender-4.5.17.app`.
  - SHA-256 `52aacbe2…cbba`, identical on three official mirrors. blender.org returned 403, so the OCF Berkeley mirror was used.
  - Notarized Developer ID: Stichting Blender Foundation (68UA947AUU).
  - Download: 339,778,015 bytes, counted toward the 60 GB cap. No other software was installed.
- **GPU limitation.** On this machine (Intel HD Graphics 6000, macOS 12.7.6), EEVEE and Workbench abort at GPU context creation, both headless and windowed. **Cycles on the CPU is the only usable engine.** Masks are also rendered with Cycles, using emission-only class materials, 1 sample, filter width 0.01, the Standard transform and no dither. The class colours are exact: person (1,0,0), forklift (0,1,0), load (0,0,1) and rack (1,1,0).
- **Assets:** all geometry and materials are procedural and authored in `blender_build.py`. There are no external assets, textures, HDRIs or paid content. Licensing is therefore project-owned.
- **Scene source:** `export_spec.py` builds the spec from the X1 generator (`rq1-m1c-parametric-v1`, allocation-checked, families A and B only). Spec version: `rq1-m1c-render-spec-v1`.
- **Camera conversion:** OpenCV intrinsics and extrinsics are converted to a Blender camera (`world_from_blcam = Rᵀ·diag(1,−1,−1)`, `lens = fx·36/W`, horizontal sensor fit). Agreement with `camera.project` is within 1e-3 px.

## Inference / reference separation

Each clip directory has four parts:
- `inference/`: frames and `calibration.json` (fps, timestamps, cameras).
- `reference/`: `landmarks.json` and masks.
- `sim/`: `scene_spec.json`.
- `provenance/`: versions, spec and script SHA-256, per-frame timings, and the asset statement.

`src/rq1/measure/render_io.py` loads only `inference/`. It refuses any path through `reference/` or `sim/` (`PrivilegedPath`; 5 tests).

## Benchmark (`bench.py` → `bench_results.json`)

Frames 20 and 60 in both views. The timings were taken while X2 ran in parallel, so they are upper bounds. Machine: 4-core Intel x86_64, 8 GB RAM.

| Resolution | Samples | Time per frame | Peak memory |
|---|---|---|---|
| 100 % | 16 | 80–88 s | 2.06 GB |
| 100 % | 8 | 54–68 s | 2.0 GB |
| 50 % | 16 | 18–25 s | 0.7 GB |
| 50 % (chosen) | 8 | 14.6–16.1 s | 0.7 GB |

Masks take about 0.2 s per frame. 50 %/8 differs from a downscaled 100 %/16 render by a mean of 0.41 grey levels, so 50 %/8 was chosen.

**Production run.** The two clips below were rendered at 50 %/8. Mean time was 12.5 s per frame for E1_1001 and 11.5 s for E2_2006, about 45 min of CPU time per 100-frame two-view clip. Each clip takes 44–48 MB. A 50-clip set would take about 38 h of CPU time and about 2.3 GB.

## Clips rendered (`out/m1c/render/clips/`, git-ignored)

| Clip | Objective | Family | Kind | Frames | Views |
|---|---|---|---|---|---|
| E1_1001 | E1 | A | straight_approach | 100 at 10 fps | ceiling, eye |
| E2_2006 | E2 | A | worker_under (hazardous) | 100 at 10 fps | ceiling, eye |

## Landmark feasibility (`r0_feasibility.py` → `r0_feasibility.json`)

For each landmark-frame, the reference exporter casts a ray from the camera to the landmark.
- `clear_of_other_assets` is true when no other asset lies on that ray.
- `self_occluded` is true when the landmark's own asset covers the exact point, as with the tyre over its floor contact or the boot over the foot contact.

A diagnostic ray-cast pass (5-frame stride) confirmed which objects block the rays: rack uprights and stored goods, the person's leg, the fork backrest over the rear load corner, and in E2 the target rack's goods over all eye-view load corners.

The levels used below:
- **in image:** the landmark projects inside the frame.
- **inferable:** in image and clear of other assets. The point may be covered by its own asset, so it has to be inferred from that asset's visible surface.
- **direct:** inferable and not self-occluded.

| Clip | View | Landmark group | Landmark-frames | In image | Inferable | Direct |
|---|---|---|---|---|---|---|
| E1_1001 | ceiling | wheel contact | 400 | 323 | 320 | 0 |
| E1_1001 | ceiling | foot contact | 200 | 122 | 103 | 0 |
| E1_1001 | eye | wheel contact | 400 | 360 | 267 | 0 |
| E1_1001 | eye | foot contact | 200 | 134 | 131 | 122 |
| E2_2006 | ceiling | wheel contact | 400 | 400 | 400 | 0 |
| E2_2006 | ceiling | load corner | 400 | 400 | 300 | 200 |
| E2_2006 | ceiling | foot contact | 200 | 179 | 148 | 0 |
| E2_2006 | eye | wheel contact | 400 | 400 | 294 | 195 |
| E2_2006 | eye | load corner | 400 | 400 | **0** | 0 |
| E2_2006 | eye | foot contact | 200 | 200 | 91 | 84 |

**Mask–landmark consistency.** For every inferable landmark-frame (2,154 in total), the owner's mask colour lies within 6 px of the projected point at mask resolution. This checks that the reference masks and the landmark export agree. It is not a detection result.

### Findings (Owner item 2)

1. **From the ceiling, floor contacts are never directly visible.** The tyre covers its contact and the boot covers the foot contact (direct = 0 in both clips). X1 and X2 assumed these points with ideal identities. A rendered pipeline has to infer them from the visible tyre or boot outline, for example the tyre's footprint centre or the boot sole projected to the floor. That inference adds an error X1/X2 did not model. Its size is the first thing the annotation stage (D-71.2) should measure.
2. **In the eye view, foot contacts are often directly visible** (122 of 134 in-image frames in E1). Wheel contacts are directly visible only for the wheels facing the camera (E2: 195 of 400).
3. **Load corners in E2 are ceiling-only in this scene.** In the eye view, all 400 corner-frames are behind the target rack's stored goods while the load is being placed. From the ceiling, 300 of 400 are inferable, and the rear corner is hidden by the fork backrest. This agrees with X2 S6, where the eye view lacked the load pose, and supports the cross-view candidate (load from the ceiling, worker from the eye view).
4. In this E2 scene the worker's feet are inferable in 148 of 179 in-image ceiling frames, but never directly visible. X2 S6 found the worker to be the missing quantity on the ceiling view. Inference from the boot outline is the open question.
5. The eye camera is far from the action in E2_2006 (the forklift and rack fill a small part of the frame). The challenging-camera set should add closer and steeper eye placements.

These counts come from two clips. They describe the geometry of these scenes and are not population rates.

## Validity limits

- Procedural, untextured assets with simple materials. There is no motion blur, sensor noise, compression or lighting variation yet; those belong to the challenging-camera set.
- One scene per objective. The person and forklift models are fixed, and the walking gait is a simple swing.
- The landmark positions come from the simulator, so they are privileged reference data. Inference code receives only `inference/`.
- The benchmark timings were measured while another process was running.

## Reproduce

```
research/m1c/render/render_batch.sh E1:1001 E2:2006
PYTHONPATH=src .venv/bin/python research/m1c/render/r0_feasibility.py out/m1c/render/clips/E1_1001 out/m1c/render/clips/E2_2006 > research/m1c/render/r0_feasibility.json
```

Spec digests are in each clip's `provenance/render_cycles.json` (`spec_sha256`, `script_sha256`).
