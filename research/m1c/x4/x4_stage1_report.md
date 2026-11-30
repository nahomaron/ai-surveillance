# M1c X4 Stage 1 — generated tables

Generated from `x4_stage1_results.json` (digest `c1427e314a2e…`, code `b6b0f16+uncommitted`). Exploratory synthetic, reference-input level (controlled perception inputs). Nothing validated; no criterion applied. Intervals: scene-cluster bootstrap over 12 E1 scenes, descriptive. Errors in metres (speed m/s).

Baseline reproduction against `x1_results.json` (B-raw, B-T24, P position RMSE, every view and class): s0 yes, s2 yes, s2_cal yes

## Position error, σ = 2 px, all reference-eligible frames

| View | Class | Arm | RMSE [95 % CI] | Median | p95 | Coverage | n / eligible |
|---|---|---|---|---|---|---|---|
| ceiling | person | B-raw | 0.598 [0.543, 0.653] | 0.479 | 1.029 | 0.98 | 1093 / 1121 |
| ceiling | person | B-T24 | 0.598 [0.543, 0.653] | 0.479 | 1.029 | 0.98 | 1093 / 1121 |
| ceiling | person | M | 0.075 [0.052, 0.104] | 0.034 | 0.124 | 0.98 | 1093 / 1121 |
| ceiling | person | P | 0.046 [0.036, 0.054] | 0.021 | 0.106 | 0.83 | 930 / 1121 |
| ceiling | forklift | B-raw | 1.645 [1.482, 1.821] | 1.576 | 2.293 | 1.00 | 1124 / 1124 |
| ceiling | forklift | B-T24 | 1.994 [1.638, 2.346] | 1.485 | 3.237 | 1.00 | 1124 / 1124 |
| ceiling | forklift | M | 0.154 [0.098, 0.202] | 0.023 | 0.282 | 1.00 | 1124 / 1124 |
| ceiling | forklift | P | 0.023 [0.021, 0.024] | 0.018 | 0.040 | 0.82 | 923 / 1124 |
| eye | person | B-raw | 0.353 [0.337, 0.367] | 0.324 | 0.548 | 0.81 | 946 / 1169 |
| eye | person | B-T24 | 0.347 [0.331, 0.362] | 0.328 | 0.507 | 0.68 | 796 / 1169 |
| eye | person | M | 0.341 [0.249, 0.439] | 0.188 | 0.535 | 0.81 | 946 / 1169 |
| eye | person | P | 0.119 [0.099, 0.134] | 0.066 | 0.250 | 0.78 | 908 / 1169 |
| eye | forklift | B-raw | 1.492 [1.414, 1.554] | 1.550 | 1.794 | 0.94 | 1110 / 1180 |
| eye | forklift | B-T24 | 0.614 [0.534, 0.695] | 0.578 | 0.896 | 0.83 | 974 / 1180 |
| eye | forklift | M | 1.345 [0.856, 1.792] | 0.268 | 2.955 | 0.94 | 1110 / 1180 |
| eye | forklift | P | 0.089 [0.074, 0.100] | 0.047 | 0.186 | 0.87 | 1026 / 1180 |

## Position error, σ = 2 px, common frames (B-T24, P and M all estimate)

| View | Class | Arm | RMSE [95 % CI] | Median | p95 | Coverage | n / eligible |
|---|---|---|---|---|---|---|---|
| ceiling | person | B-raw | 0.609 [0.546, 0.675] | 0.492 | 1.053 | 1.00 | 930 / 930 |
| ceiling | person | B-T24 | 0.609 [0.546, 0.675] | 0.492 | 1.053 | 1.00 | 930 / 930 |
| ceiling | person | M | 0.050 [0.041, 0.061] | 0.032 | 0.115 | 1.00 | 930 / 930 |
| ceiling | person | P | 0.046 [0.036, 0.054] | 0.021 | 0.106 | 1.00 | 930 / 930 |
| ceiling | forklift | B-raw | 1.684 [1.496, 1.875] | 1.572 | 2.303 | 1.00 | 923 / 923 |
| ceiling | forklift | B-T24 | 2.087 [1.665, 2.482] | 1.644 | 3.244 | 1.00 | 923 / 923 |
| ceiling | forklift | M | 0.092 [0.048, 0.140] | 0.021 | 0.159 | 1.00 | 923 / 923 |
| ceiling | forklift | P | 0.023 [0.021, 0.024] | 0.018 | 0.040 | 1.00 | 923 / 923 |
| eye | person | B-raw | 0.345 [0.328, 0.360] | 0.326 | 0.504 | 1.00 | 759 / 759 |
| eye | person | B-T24 | 0.345 [0.328, 0.360] | 0.326 | 0.504 | 1.00 | 759 / 759 |
| eye | person | M | 0.339 [0.211, 0.451] | 0.174 | 0.437 | 1.00 | 759 / 759 |
| eye | person | P | 0.096 [0.089, 0.102] | 0.056 | 0.199 | 1.00 | 759 / 759 |
| eye | forklift | B-raw | 1.496 [1.392, 1.569] | 1.554 | 1.757 | 1.00 | 927 / 927 |
| eye | forklift | B-T24 | 0.567 [0.501, 0.611] | 0.573 | 0.799 | 1.00 | 927 / 927 |
| eye | forklift | M | 0.833 [0.518, 1.188] | 0.232 | 1.789 | 1.00 | 927 / 927 |
| eye | forklift | P | 0.077 [0.065, 0.086] | 0.044 | 0.162 | 1.00 | 927 / 927 |

Two-view V (oracle landmarks, X1): person 0.061 (coverage 0.95); forklift 0.066 (coverage 0.95)

## Paired M vs B-T24 on frames both estimate (σ = 2 px)

| View | Quantity | n (groups) | B-T24 RMSE | M RMSE | Change | 95 % CI of the difference (M − B-T24) |
|---|---|---|---|---|---|---|
| ceiling | person | 1093 (12) | 0.598 | 0.075 | -88 % | [-0.581, -0.469] |
| ceiling | forklift | 1124 (12) | 1.994 | 0.154 | -92 % | [-2.206, -1.488] |
| ceiling | clearance | 728 (10) | 1.617 | 0.110 | -93 % | [-1.655, -1.336] |
| eye | person | 796 (12) | 0.347 | 0.345 | -0 % | [-0.114, 0.103] |
| eye | forklift | 974 (12) | 0.614 | 1.029 | 68 % | [-0.051, 0.871] |
| eye | clearance | 512 (12) | 0.410 | 0.861 | 110 % | [-0.013, 0.981] |

## Clearance, σ = 2 px

| View | Arm | RMSE [95 % CI] | MAE | Bias | p95 | Coverage (pair-frames) | ref < 1 m RMSE (n) | 1–3 m | ≥ 3 m | Side agreement 1.0 m / 3.0 m |
|---|---|---|---|---|---|---|---|---|---|---|
| ceiling | B-raw | 0.951 [0.838, 1.034] | 0.815 | 0.678 | 1.827 | 0.67 (720/1077) | 1.361 (90) | 0.793 (243) | 0.926 (387) | 0.90 / 0.90 |
| ceiling | B-T24 | 1.617 [1.455, 1.756] | 1.456 | 1.455 | 2.820 | 0.68 (728/1077) | 2.051 (91) | 1.458 (247) | 1.597 (390) | 0.88 / 0.71 |
| ceiling | M | 0.187 [0.126, 0.243] | 0.094 | -0.013 | 0.437 | 0.97 (1049/1077) | 0.246 (141) | 0.206 (430) | 0.142 (478) | 0.99 / 0.99 |
| ceiling | P | 0.042 [0.028, 0.053] | 0.030 | -0.004 | 0.102 | 0.66 (713/1077) | 0.029 (56) | 0.055 (318) | 0.027 (339) | 1.00 / 1.00 |
| eye | B-raw | 0.721 [0.625, 0.801] | 0.586 | -0.099 | 1.310 | 0.59 (683/1150) | 0.586 (93) | 0.673 (282) | 0.797 (308) | 0.95 / 0.91 |
| eye | B-T24 | 0.410 [0.228, 0.621] | 0.237 | -0.036 | 0.799 | 0.45 (512/1150) | 0.217 (93) | 0.240 (245) | 0.623 (174) | 0.98 / 0.98 |
| eye | M | 1.127 [0.440, 1.698] | 0.479 | 0.206 | 1.723 | 0.78 (896/1150) | 0.518 (134) | 0.389 (385) | 1.663 (377) | 0.96 / 0.97 |
| eye | P | 0.098 [0.079, 0.113] | 0.068 | 0.001 | 0.217 | 0.71 (819/1150) | 0.079 (127) | 0.079 (363) | 0.121 (329) | 1.00 / 0.99 |

## Conditions (position and clearance RMSE, coverage in brackets)

| Quantity | View | Arm | σ 0 | σ 2 | σ 2 + calibration error |
|---|---|---|---|---|---|
| person | ceiling | B-T24 | 0.598 (0.98) | 0.598 (0.98) | 0.680 (0.98) |
| person | ceiling | M | 0.072 (0.98) | 0.075 (0.98) | 0.114 (0.98) |
| person | ceiling | P | 0.041 (0.83) | 0.046 (0.83) | 0.094 (0.83) |
| person | eye | B-T24 | 0.333 (0.68) | 0.347 (0.68) | 0.679 (0.71) |
| person | eye | M | 0.320 (0.81) | 0.341 (0.81) | 0.711 (0.81) |
| person | eye | P | 0.017 (0.78) | 0.119 (0.78) | 0.500 (0.78) |
| forklift | ceiling | B-T24 | 1.992 (1.00) | 1.994 (1.00) | 2.096 (1.00) |
| forklift | ceiling | M | 0.144 (1.00) | 0.154 (1.00) | 0.167 (1.00) |
| forklift | ceiling | P | 0.000 (0.82) | 0.023 (0.82) | 0.079 (0.82) |
| forklift | eye | B-T24 | 0.607 (0.83) | 0.614 (0.83) | 0.862 (0.86) |
| forklift | eye | M | 1.092 (0.94) | 1.345 (0.94) | 1.086 (0.94) |
| forklift | eye | P | 0.000 (0.87) | 0.089 (0.87) | 0.491 (0.87) |
| clearance | ceiling | B-T24 | 1.616 (0.67) | 1.617 (0.68) | 1.737 (0.67) |
| clearance | ceiling | M | 0.099 (0.97) | 0.187 (0.97) | 0.305 (0.97) |
| clearance | ceiling | P | 0.034 (0.66) | 0.042 (0.66) | 0.106 (0.66) |
| clearance | eye | B-T24 | 0.362 (0.39) | 0.410 (0.45) | 0.469 (0.50) |
| clearance | eye | M | 0.909 (0.78) | 1.127 (0.78) | 0.966 (0.78) |
| clearance | eye | P | 0.007 (0.71) | 0.098 (0.71) | 0.285 (0.71) |

## Shape-prior check for M (amendment c), σ = 2 px

Truth: forklift 3.03 × 1.13 × 2.10 m, person 1.75 m. Each row changes M's declared shape only (and its clearance footprint).

| Declared shape | Ceiling person | Ceiling forklift | Ceiling clearance | Eye person | Eye forklift | Eye clearance |
|---|---|---|---|---|---|---|
| nominal (SDG 3.03 × 1.13, h 1.75) | 0.075 (0.98) | 0.154 (1.00) | 0.187 (0.97) | 0.341 (0.81) | 1.345 (0.94) | 1.127 (0.78) |
| M[sdg,h1.60] | 0.107 (0.98) | 0.154 (1.00) | 0.192 (0.97) | 0.345 (0.81) | 1.345 (0.94) | 1.116 (0.78) |
| M[sdg,h1.90] | 0.078 (0.98) | 0.154 (1.00) | 0.192 (0.97) | 0.336 (0.81) | 1.345 (0.94) | 1.127 (0.78) |
| M[smartspaces,h1.75] | 0.075 (0.98) | 0.171 (1.00) | 0.265 (0.97) | 0.341 (0.81) | 1.445 (0.94) | 1.333 (0.78) |
| M[x0.85,h1.75] | 0.075 (0.98) | 0.234 (1.00) | 0.344 (0.97) | 0.341 (0.81) | 1.160 (0.94) | 0.953 (0.78) |
| M[x1.15,h1.75] | 0.075 (0.98) | 0.295 (1.00) | 0.326 (0.97) | 0.341 (0.81) | 2.110 (0.94) | 1.576 (0.78) |

## Speed, σ = 2 px (S4 window estimator, unchanged)

| View | Class | Arm | All windows RMSE (n) | Static | Constant | Transition | Moving-gate agreement (0.3 m/s) |
|---|---|---|---|---|---|---|---|
| ceiling | person | B-T24 | 0.284 (1025) | — (0) | 0.284 (1025) | — (0) | 0.98 |
| ceiling | person | M | 0.098 (1025) | — (0) | 0.098 (1025) | — (0) | 1.00 |
| ceiling | person | P | 0.054 (846) | — (0) | 0.054 (846) | — (0) | 1.00 |
| ceiling | forklift | B-T24 | 0.725 (1076) | 0.091 (287) | 0.844 (764) | 0.882 (25) | 0.99 |
| ceiling | forklift | M | 0.240 (1076) | 0.132 (287) | 0.273 (764) | 0.078 (25) | 0.99 |
| ceiling | forklift | P | 0.061 (867) | 0.072 (270) | 0.054 (572) | 0.082 (25) | 1.00 |
| eye | person | B-T24 | 0.259 (726) | — (0) | 0.259 (726) | — (0) | 1.00 |
| eye | person | M | 0.504 (878) | — (0) | 0.504 (878) | — (0) | 1.00 |
| eye | person | P | 0.272 (844) | — (0) | 0.272 (844) | — (0) | 1.00 |
| eye | forklift | B-T24 | 0.411 (921) | 0.366 (287) | 0.438 (609) | 0.162 (25) | 0.87 |
| eye | forklift | M | 2.297 (1054) | 1.756 (287) | 2.489 (742) | 1.776 (25) | 0.78 |
| eye | forklift | P | 0.237 (974) | 0.280 (287) | 0.219 (662) | 0.124 (25) | 0.91 |

