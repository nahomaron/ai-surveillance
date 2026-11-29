# Experiment record — M1c.1 X3: E2 occupancy-bound counterexamples and alternatives (exploratory synthetic)

**Author:** Claude Code. **Date:** 2026-11-28. **Status:** executed at the reference-input level. **Trigger:** the Research Owner's post-review direction, item 3. **No definition, bound or unknown-handling rule is adopted:** CR-044 governs the E2 measurand. **Entry point:** `PYTHONPATH=src .venv/bin/python research/m1c/x3_occupancy.py` → [`x3_results.json`](x3_results.json). **Tests:** `tests/measure/test_p0_x3.py` (four hand-built counterexamples).

## Question

X2 S6 proposed three quantities: an "observed lower bound", the X1 upper bound and a reachability-tightened upper bound. Codex showed with two hand-built cases that these are not bounds: a moved footprint, and an erroneous resolved-inside frame. X3 asks:
1. How often do they fail on the 12 development scenes?
2. Is each failure caused by a mathematical assumption, an implementation defect, missing observations or a measurement limitation?
3. Is there a justified alternative that keeps the true occupancy time inside its interval?

## Design

- The observations are the X2 S6 rows: E2 seeds 2001–2012, σ = 2 px, the X2 RNG seed, and the five arms box/pose × ceiling/eye plus two-view. They use the declared load placement and the two X2 S5 off-place loads (+0.15 m forward and +0.10 m lateral).
- The reference is the time the true worker position lies inside the true load rectangle. This is the X1/X2 reference, not an approved E2 definition.
- A bound fails on a scene when lower > reference or upper < reference.
- Each failing frame is attributed to one cause: false inside, false outside, ineligible skip, stale-pose exclusion or reachability exclusion. Definitions are in the script header.

**Alternatives.** Neither uses any reference-side input.
- **M (margin interval).** A resolved frame counts as certainly inside if the estimated signed boundary distance is d ≤ −m, certainly outside if d ≥ +m, and unknown otherwise. Every unresolved frame is unknown.
  - The margin m is the largest absolute boundary-distance error on resolved frames of the **other 11 scenes**, for the same arm and variant (leave-one-scene-out). A q95 version is reported alongside.
- **MR.** M, plus two exclusions for unknown frames that cannot be inside:
  - The worker is observed but lies farther than m + v_load·|Δt| from the nearest earlier or later load pose.
  - The worker is unobserved, and from both nearest observed positions could not reach the load rectangle enlarged by m + v_load·|Δt| at speed v_worker.
  - v_load = 2.0 m/s. v_worker is 1.5, 2.0 or 3.0 m/s. Both are assumed kinematic limits.

## Results

Each scene totals 10 s. Across the 12 scenes the reference sums to 5.4 s (5.2 s with the lateral offset), and 6 scenes have non-zero reference occupancy.

**Counterexamples found in the population.** Values are the number of scenes, of 12, where each bound fails.

| Variant | Arm | X2 lower fails | X1 upper fails | X2 reach fails | Failing frames by cause |
|---|---|---|---|---|---|
| declared | pose / eye | 1 | 0 | 0 | 2 false-inside, 2 false-outside |
| forward +0.15 m | pose / eye | 3 | 0 | 0 | 3 false-inside, 1 false-outside |
| lateral +0.10 m | box / eye | 0 | 1 | 1 | 1 false-inside, 2 false-outside |
| lateral +0.10 m | two-view | 0 | 1 | 2 | 1 false-inside, 4 false-outside |
| lateral +0.10 m | pose / eye | 1 | 0 | 0 | 1 false-inside |

Other arms have misclassified frames as well (for example box / ceiling, lateral: 4 false-outside frames) without a scene-level failure. Frame errors in opposite directions **cancel inside a time sum**, so passing a scene-level check is not evidence that individual frames were classified correctly.

**Causes**
1. **Mathematical assumption: error-free classification of resolved frames.** Every failure observed here comes from this. The "lower bound" assumes no false-inside frames. Every upper bound assumes no false-outside frames, because resolved frames classified outside are never added back. Boundary-distance errors of a few centimetres to decimetres near the rectangle edge make both happen.
2. **Mathematical assumption: a static load between poses.** The stale-pose tolerance of 0.15 m and the reachability test ignore load motion. Codex's moved-footprint counterexample is reproduced in the tests (upper bound 0 s against a reference of 0.1 s). In this population, however, the load pose is missing on stretches where the worker is also missing, so this exclusion caused no failure here.
3. **Implementation defect: reference-side eligibility.** Both X1/X2 upper bounds skip unresolved frames whose **simulator** load-eligibility flag is false. That flag is reference-side visibility and must not be an input to an estimator-side bound. It caused no failure in this population: no reference-occupied frame was load-ineligible (as in X2 S6). It is pinned by a test, and the alternatives do not use it.
4. **Missing observations** (the worker hidden under the load on the ceiling view, too few load corners on the eye view) **widen** the intervals but did not cause a failure, because both X1/X2 upper bounds counted those frames as possibly inside.

**Alternatives**

The sum of the reference falls inside the summed interval in every case, and coverage is reported per scene. All 12 scenes are covered in every arm and variant.

| Variant | Arm | M (max): lower – upper (s) | MR (max, v_w 2.0) | MR (max, v_w 1.5) | MR (q95, v_w 2.0) |
|---|---|---|---|---|---|
| declared | box / ceiling | 1.3 – 38.3 | 1.3 – 20.1 | 1.3 – 16.3 | 1.4 – 19.5 |
| declared | pose / ceiling | 0.6 – 67.8 | 0.6 – 49.1 | 0.6 – 46.3 | 1.0 – 47.2 |
| declared | box / eye | 0.0 – 75.3 | 0.0 – 68.4 | 0.0 – 66.8 | 0.4 – 65.5 |
| declared | pose / eye | 0.0 – 117.1 | 0.0 – 114.5 | 0.0 – 114.5 | 0.0 – 85.2 |
| declared | two-view | 1.5 – 87.5 | 1.5 – 81.0 | 1.5 – 80.6 | 1.6 – 80.4 |
| forward +0.15 m | box / ceiling | 0.8 – 41.5 | 0.8 – 23.8 | 0.8 – 20.3 | 1.1 – 22.1 |
| lateral +0.10 m | box / ceiling | 0.6 – 40.9 | 0.6 – 22.5 | 0.6 – 18.6 | 1.0 – 21.2 |

The full table is in `x3_results.json`.

- **Coverage holds, but the intervals are wide.** The best case is box/ceiling MR at about 16–20 s against a reference of 5.4 s in 120 s. The eye and two-view arms are near-vacuous, because the load pose is unknown on long stretches.
- **The guarantee is conditional.** M covers the reference only while the margin bounds the actual error. That is checked here only empirically, by leave-one-scene-out on 12 scenes. MR additionally depends on the assumed v_load and v_worker. The q95 margin gave the same coverage with a narrower interval on this population, but carries no guarantee.
- **The off-place load raises the error that the margin must absorb.** The box/ceiling lower bound falls from 1.3 to 0.6–0.8 s. The declared-placement assumption is therefore a measurement limitation that a margin can only absorb by widening.

## Interpretation

The X1/X2 quantities are not bounds. Their failures come from treating resolved-frame classification as exact (an assumption), plus one latent implementation defect (reference-side eligibility). Error-aware interval estimators avoid both and covered every scene here. They are honest about how little the current single-view and two-view observations determine: tight E2 occupancy needs the load pose and the worker position on the **same** frames. That is the complementary-view question, and it stays a candidate to test with object-level fusion, as Codex recommended, rather than a decision.

## Validity limits

- 12 scenes, reference-input observations with ideal identities, and declared load dimensions.
- The margin is estimated from the same small population (leave-one-scene-out).
- The kinematic limits are assumed.
- The reference uses the worker position and a declared horizontal rectangle, with no elevation or hazard predicate (Codex).
- Nothing here is an adopted E2 definition, bound or unknown rule (CR-044).
