# W-04 evidence brief for the 1 December presentation (D-72 STEP 8)

Every number below is copied from a committed record, cited with its file and commit. Nothing new is computed.

**Claim levels:**
- **[H]** historical registered result (synthetic);
- **[X]** exploratory synthetic evidence;
- **[I]** verified implementation;
- **[N]** not yet assessed.

## 1. The original pipeline (S0–S8)

- **[I]** The stages:
  - registration (S0);
  - decode and timebase (S1);
  - detection (S2);
  - tracking with stitching (S3, T25);
  - ground-plane geometry and pair series (S4, T24);
  - rule-based candidate events (S5, baselines BL-2 to BL-6);
  - evaluation and reporting (S6–S8).

  Each stage writes a content-addressed artifact whose ID is verified before reuse (contract E-1.2.26).
- **[I]** The demonstration application runs S0–S5 of this pipeline unchanged on two new synthetic Blender scenes, then hands candidate events to the T23 reporting workflow (`research/workflow/demo_render_build.py`, `v02-review-ui`).

## 2. Historical v2 results

Source: `research/v2/writeup_v2.md` at `bcb8177`. Scope: synthetic SDG test, 471 cameras, scored against the simulator's rule reference.

- **[H]** Detector path, BL-6:
  - EV-M1 0.752 (interval 0.689–0.806);
  - EV-M2 0.619 (0.577–0.660);
  - EV-M7 166.8 false or duplicate candidate events per usable synthetic camera-hour (140.3–192.8).
- **[H]** Eye-level cameras are weaker: EV-M1 0.572, EV-M2 0.500, EV-M7 206.3.
- **[H]** Registered accuracy targets, all **not met**:

  | Target | Registered value | Result |
  |---|---|---|
  | Position RMSE, ceiling | 0.25 m | 0.434 m |
  | Position RMSE, eye level | 0.25 m | 0.775 m |
  | Speed RMSE | 0.15 m/s | 0.939 m/s |

  These are errors of single object positions, not measured errors of the worker–forklift distance.
- **[N]** Real-world performance and construct validity are not assessed.

## 3. X1 and X2: geometry screens

Sources: `research/m1c/X1_record.md` and `X2_record.md` at `a505a48` on `m1c1-claude`.

- **[X] X1.** The box anchor, not pixel noise, is the dominant E1 position error at the reference-input level. Rigid pose from the declared wheel layout cuts forklift position error from 1.994 m (box, ceiling) to 0.023 m, at coverage 0.82. Single-view box elevation from the ceiling is unobservable (3.08 m RMSE).
- **[X] X2.** A ±10 % error in declared dimensions costs centimetres, not decimetres (ceiling 0.023 → 0.061 m for track error), at the same input level.
- X1 and X2 are **exploratory** and **not part of the demonstration application**. They say nothing about automated computer-vision accuracy.

## 4. X3: E2 occupancy

Source: `research/m1c/X3_record.md` at `a505a48`.

- **[X]** The X2 occupancy "bounds" are not bounds: X3 found counterexamples in the development scenes. Its alternatives are exploratory.
- **CR-044 governs any E2 measurand.** No definition is adopted.

## 5. P0: the existing detectors on the rendered scenes

Source: `research/m1c/P0_record.md` at `a505a48`.

- **[X]** The registered detector (YOLO-World v2-s) detects the procedural assets weakly. Recall:

  | Clip | Person | Forklift |
  |---|---|---|
  | E1 | 0.20–0.37 | 0.20–0.48 |
  | E2 | 0.24–0.34 | 0.00 |

  The cause is appearance. The renders therefore do **not yet measure the registered pipeline fairly** (D-73, asset realism).
- **[X]** Grounding DINO tiny recognises these assets better on E1: forklift recall 0.96 on the ceiling. It costs about 20 s per frame on this CPU and is exploratory, not registered.
- **[X]** Pooled two-view wheel landmarks give a forklift position median of 0.11 m on E1 (development evidence on one scene).

## 6. E2 (elevated loads)

- **[X]** Measurement research only.
  - There is no approved hazard taxonomy.
  - There is **no automated E2 detection** in the application or the pipeline.
  - P0 found the occupancy not yet automated on the rendered E2 scene.

## 7. What the demonstration shows, and the path forward

- **[I]** On the two rendered scenes, the application runs the full chain:
  1. video;
  2. detection (exploratory detector) or oracle boxes;
  3. tracking;
  4. geometry;
  5. candidate events;
  6. evidence overlay;
  7. manager approval or rejection;
  8. a hash-chained report log.

  Two builds give identical artifacts (`v02-review-ui`).
- **[N]** How reviewed observations could later support safety indicators, reporting and benchmarking is future research (RQ2/RQ3), not a result.
