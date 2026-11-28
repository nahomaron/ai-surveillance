# M1c.1 X1 — paired geometry screen on parametric synthetic scenes (exploratory)

Generator `rq1-m1c-parametric-v1`, results digest `5ae6eaec35158a65`, code commit `ce19b5f`. Synthetic parametric scenes only (allocation-v1 development seeds). Exploratory evidence: nothing is validated, no criterion is applied, and the E2 quantities are the plan's proposed evaluation quantities pending CR-044. Pixels are simulator-projected: these are reference-input bounds and say nothing about detector or annotator error.

Coverage = estimated / eligible frames. Eligibility is computed from the reference before any method runs. Intervals: cluster bootstrap over the 12 scene groups (descriptive, 2000 resamples).

## E1 — sigma 0 px, nominal calibration (geometric ceiling)

| Method | View | Class | Eligible | Coverage | Position RMSE m | 95% CI | Speed RMSE m/s | 95% CI | Speed n |
|---|---|---|---|---|---|---|---|---|---|
| B-T24 | ceiling | forklift | 1124 | 1.000 | 1.992 | [1.637, 2.344] | 0.722 | [0.560, 0.856] | 1076 |
| B-T24 | ceiling | person | 1121 | 0.975 | 0.598 | [0.543, 0.652] | 0.280 | [0.208, 0.351] | 1025 |
| B-T24 | eye | forklift | 1180 | 0.830 | 0.607 | [0.528, 0.686] | 0.315 | [0.195, 0.450] | 927 |
| B-T24 | eye | person | 1169 | 0.684 | 0.333 | [0.320, 0.345] | 0.099 | [0.070, 0.125] | 732 |
| B-raw | ceiling | forklift | 1124 | 1.000 | 1.644 | [1.480, 1.820] | 0.506 | [0.372, 0.625] | 1076 |
| B-raw | ceiling | person | 1121 | 0.975 | 0.598 | [0.543, 0.652] | 0.280 | [0.208, 0.351] | 1025 |
| B-raw | eye | forklift | 1180 | 0.941 | 1.491 | [1.414, 1.551] | 0.359 | [0.241, 0.481] | 1054 |
| B-raw | eye | person | 1169 | 0.809 | 0.331 | [0.317, 0.344] | 0.095 | [0.065, 0.122] | 878 |
| L | ceiling | forklift | 1124 | 0.908 | 0.617 | [0.593, 0.645] | 0.404 | [0.306, 0.488] | 981 |
| L | ceiling | person | 1121 | 0.830 | 0.041 | [0.030, 0.050] | 0.007 | [0.004, 0.009] | 846 |
| L | eye | forklift | 1180 | 0.915 | 0.400 | [0.316, 0.470] | 0.382 | [0.295, 0.460] | 1024 |
| L | eye | person | 1169 | 0.777 | 0.017 | [0.008, 0.025] | 0.004 | [0.001, 0.006] | 844 |
| P | ceiling | forklift | 1124 | 0.821 | 0.000 | [0.000, 0.000] | 0.000 | [0.000, 0.000] | 867 |
| P | ceiling | person | 1121 | 0.830 | 0.041 | [0.030, 0.050] | 0.007 | [0.004, 0.009] | 846 |
| P | eye | forklift | 1180 | 0.869 | 0.000 | [0.000, 0.000] | 0.000 | [0.000, 0.000] | 974 |
| P | eye | person | 1169 | 0.777 | 0.017 | [0.008, 0.025] | 0.004 | [0.001, 0.006] | 844 |
| V | both | forklift | 1198 | 0.955 | 0.000 | [0.000, 0.000] | 0.000 | [0.000, 0.000] | 1096 |
| V | both | person | 1169 | 0.945 | 0.019 | [0.010, 0.027] | 0.004 | [0.002, 0.006] | 1036 |

| Method | View | Pair-frames eligible | Clearance coverage | Clearance RMSE m | 95% CI | Bias m |
|---|---|---|---|---|---|---|
| B-T24 | ceiling | 1077 | 0.674 | 1.616 | [1.454, 1.756] | 1.455 |
| B-T24 | eye | 1150 | 0.388 | 0.362 | [0.178, 0.533] | -0.017 |
| B-raw | ceiling | 1077 | 0.668 | 0.952 | [0.842, 1.034] | 0.679 |
| B-raw | eye | 1150 | 0.498 | 0.688 | [0.582, 0.771] | -0.160 |
| L | ceiling | 1077 | 0.472 | 0.459 | [0.366, 0.538] | -0.135 |
| L | eye | 1150 | 0.461 | 0.281 | [0.168, 0.389] | -0.015 |
| P | ceiling | 1077 | 0.662 | 0.034 | [0.006, 0.047] | -0.004 |
| P | eye | 1150 | 0.712 | 0.007 | [0.004, 0.009] | 0.000 |
| V | both | 1168 | 0.914 | 0.015 | [0.003, 0.025] | -0.002 |

## E2 — sigma 0 px, nominal calibration (geometric ceiling)

| Method | View | Eligible | Coverage | Height RMSE m | 95% CI | Footprint IoU (mean) | Worker–boundary RMSE m | Occupancy ref / observed / upper s |
|---|---|---|---|---|---|---|---|---|
| box | ceiling | 1199 | 0.970 | 3.051 | [1.772, 4.250] | 1.000 | 0.017 | 5.4 / 1.9 / 37.8 |
| box | eye | 1200 | 0.649 | 0.128 | [0.054, 0.193] | 1.000 | 0.010 | 5.4 / 1.8 / 72.8 |
| pose | ceiling | 1199 | 0.626 | 0.000 | [0.000, 0.000] | 1.000 | 0.015 | 5.4 / 1.3 / 67.2 |
| pose | eye | 1200 | 0.496 | 0.000 | [0.000, 0.000] | 1.000 | 0.007 | 5.4 / 1.8 / 83.8 |
| two_view | both | 1200 | 0.323 | 0.000 | [0.000, 0.000] | 1.000 | 0.000 | 5.4 / 2.0 / 87.1 |

## E1 — sigma 2 px, nominal calibration

| Method | View | Class | Eligible | Coverage | Position RMSE m | 95% CI | Speed RMSE m/s | 95% CI | Speed n |
|---|---|---|---|---|---|---|---|---|---|
| B-T24 | ceiling | forklift | 1124 | 1.000 | 1.994 | [1.639, 2.346] | 0.725 | [0.565, 0.857] | 1076 |
| B-T24 | ceiling | person | 1121 | 0.975 | 0.598 | [0.543, 0.653] | 0.284 | [0.214, 0.356] | 1025 |
| B-T24 | eye | forklift | 1180 | 0.825 | 0.614 | [0.534, 0.695] | 0.411 | [0.336, 0.496] | 921 |
| B-T24 | eye | person | 1169 | 0.681 | 0.347 | [0.331, 0.362] | 0.259 | [0.208, 0.314] | 726 |
| B-raw | ceiling | forklift | 1124 | 1.000 | 1.645 | [1.482, 1.821] | 0.509 | [0.378, 0.626] | 1076 |
| B-raw | ceiling | person | 1121 | 0.975 | 0.598 | [0.543, 0.653] | 0.284 | [0.214, 0.356] | 1025 |
| B-raw | eye | forklift | 1180 | 0.941 | 1.492 | [1.414, 1.554] | 0.515 | [0.424, 0.605] | 1054 |
| B-raw | eye | person | 1169 | 0.809 | 0.353 | [0.337, 0.367] | 0.365 | [0.238, 0.460] | 878 |
| L | ceiling | forklift | 1124 | 0.908 | 0.617 | [0.593, 0.645] | 0.403 | [0.308, 0.487] | 981 |
| L | ceiling | person | 1121 | 0.830 | 0.046 | [0.036, 0.054] | 0.054 | [0.048, 0.059] | 846 |
| L | eye | forklift | 1180 | 0.915 | 0.415 | [0.337, 0.483] | 0.459 | [0.391, 0.529] | 1024 |
| L | eye | person | 1169 | 0.777 | 0.119 | [0.099, 0.134] | 0.272 | [0.192, 0.330] | 844 |
| P | ceiling | forklift | 1124 | 0.821 | 0.023 | [0.021, 0.024] | 0.061 | [0.053, 0.070] | 867 |
| P | ceiling | person | 1121 | 0.830 | 0.046 | [0.036, 0.054] | 0.054 | [0.048, 0.059] | 846 |
| P | eye | forklift | 1180 | 0.869 | 0.089 | [0.074, 0.100] | 0.237 | [0.190, 0.270] | 974 |
| P | eye | person | 1169 | 0.777 | 0.119 | [0.099, 0.134] | 0.272 | [0.192, 0.330] | 844 |
| V | both | forklift | 1198 | 0.955 | 0.066 | [0.051, 0.080] | 0.168 | [0.130, 0.202] | 1096 |
| V | both | person | 1169 | 0.945 | 0.061 | [0.049, 0.073] | 0.137 | [0.087, 0.175] | 1036 |

| Method | View | Pair-frames eligible | Clearance coverage | Clearance RMSE m | 95% CI | Bias m |
|---|---|---|---|---|---|---|
| B-T24 | ceiling | 1077 | 0.676 | 1.617 | [1.455, 1.756] | 1.455 |
| B-T24 | eye | 1150 | 0.445 | 0.410 | [0.228, 0.621] | -0.036 |
| B-raw | ceiling | 1077 | 0.669 | 0.951 | [0.838, 1.034] | 0.678 |
| B-raw | eye | 1150 | 0.594 | 0.721 | [0.625, 0.801] | -0.099 |
| L | ceiling | 1077 | 0.472 | 0.464 | [0.371, 0.545] | -0.137 |
| L | eye | 1150 | 0.527 | 0.285 | [0.187, 0.380] | -0.003 |
| P | ceiling | 1077 | 0.662 | 0.042 | [0.028, 0.053] | -0.004 |
| P | eye | 1150 | 0.712 | 0.098 | [0.079, 0.113] | 0.001 |
| V | both | 1168 | 0.914 | 0.068 | [0.052, 0.081] | 0.001 |

## E2 — sigma 2 px, nominal calibration

| Method | View | Eligible | Coverage | Height RMSE m | 95% CI | Footprint IoU (mean) | Worker–boundary RMSE m | Occupancy ref / observed / upper s |
|---|---|---|---|---|---|---|---|---|
| box | ceiling | 1199 | 0.970 | 3.080 | [1.786, 4.327] | 0.921 | 0.045 | 5.4 / 1.8 / 37.7 |
| box | eye | 1200 | 0.649 | 0.129 | [0.058, 0.194] | 0.795 | 0.148 | 5.4 / 1.7 / 72.7 |
| pose | ceiling | 1199 | 0.626 | 0.086 | [0.070, 0.099] | 0.933 | 0.040 | 5.4 / 1.3 / 67.2 |
| pose | eye | 1200 | 0.496 | 0.072 | [0.021, 0.113] | 0.575 | 1.964 | 5.4 / 1.8 / 83.8 |
| two_view | both | 1200 | 0.323 | 0.015 | [0.013, 0.017] | 0.965 | 0.034 | 5.4 / 1.9 / 87.0 |

## E1 — sigma 2 px, calibration tilt +0.5 deg, height x1.02

| Method | View | Class | Eligible | Coverage | Position RMSE m | 95% CI | Speed RMSE m/s | 95% CI | Speed n |
|---|---|---|---|---|---|---|---|---|---|
| B-T24 | ceiling | forklift | 1124 | 1.000 | 2.096 | [1.734, 2.452] | 0.742 | [0.579, 0.875] | 1076 |
| B-T24 | ceiling | person | 1121 | 0.975 | 0.680 | [0.617, 0.742] | 0.296 | [0.230, 0.366] | 1025 |
| B-T24 | eye | forklift | 1180 | 0.861 | 0.862 | [0.791, 0.922] | 0.419 | [0.342, 0.511] | 959 |
| B-T24 | eye | person | 1169 | 0.714 | 0.679 | [0.633, 0.724] | 0.260 | [0.219, 0.297] | 759 |
| B-raw | ceiling | forklift | 1124 | 1.000 | 1.719 | [1.547, 1.902] | 0.516 | [0.384, 0.633] | 1076 |
| B-raw | ceiling | person | 1121 | 0.975 | 0.680 | [0.617, 0.742] | 0.296 | [0.230, 0.366] | 1025 |
| B-raw | eye | forklift | 1180 | 0.941 | 1.825 | [1.719, 1.917] | 0.471 | [0.394, 0.553] | 1054 |
| B-raw | eye | person | 1169 | 0.809 | 0.770 | [0.666, 0.854] | 0.335 | [0.251, 0.397] | 878 |
| L | ceiling | forklift | 1124 | 0.908 | 0.616 | [0.588, 0.644] | 0.410 | [0.310, 0.498] | 981 |
| L | ceiling | person | 1121 | 0.830 | 0.094 | [0.087, 0.100] | 0.057 | [0.053, 0.063] | 846 |
| L | eye | forklift | 1180 | 0.915 | 0.725 | [0.636, 0.811] | 0.435 | [0.368, 0.503] | 1024 |
| L | eye | person | 1169 | 0.777 | 0.500 | [0.380, 0.588] | 0.260 | [0.176, 0.319] | 844 |
| P | ceiling | forklift | 1124 | 0.821 | 0.079 | [0.063, 0.095] | 0.066 | [0.061, 0.072] | 867 |
| P | ceiling | person | 1121 | 0.830 | 0.094 | [0.087, 0.100] | 0.057 | [0.053, 0.063] | 846 |
| P | eye | forklift | 1180 | 0.869 | 0.491 | [0.387, 0.576] | 0.230 | [0.182, 0.270] | 974 |
| P | eye | person | 1169 | 0.777 | 0.500 | [0.380, 0.588] | 0.260 | [0.176, 0.319] | 844 |
| V | both | forklift | 1198 | 0.955 | 0.307 | [0.219, 0.393] | 0.212 | [0.166, 0.253] | 1096 |
| V | both | person | 1169 | 0.945 | 0.234 | [0.158, 0.306] | 0.291 | [0.170, 0.385] | 1036 |

| Method | View | Pair-frames eligible | Clearance coverage | Clearance RMSE m | 95% CI | Bias m |
|---|---|---|---|---|---|---|
| B-T24 | ceiling | 1077 | 0.674 | 1.737 | [1.562, 1.891] | 1.581 |
| B-T24 | eye | 1150 | 0.496 | 0.469 | [0.330, 0.614] | -0.199 |
| B-raw | ceiling | 1077 | 0.669 | 1.044 | [0.919, 1.143] | 0.796 |
| B-raw | eye | 1150 | 0.585 | 0.782 | [0.642, 0.911] | -0.342 |
| L | ceiling | 1077 | 0.473 | 0.445 | [0.348, 0.526] | -0.030 |
| L | eye | 1150 | 0.503 | 0.414 | [0.321, 0.495] | -0.236 |
| P | ceiling | 1077 | 0.662 | 0.106 | [0.088, 0.128] | 0.080 |
| P | eye | 1150 | 0.712 | 0.285 | [0.224, 0.337] | -0.210 |
| V | both | 1168 | 0.914 | 0.250 | [0.190, 0.303] | -0.055 |

## E2 — sigma 2 px, calibration tilt +0.5 deg, height x1.02

| Method | View | Eligible | Coverage | Height RMSE m | 95% CI | Footprint IoU (mean) | Worker–boundary RMSE m | Occupancy ref / observed / upper s |
|---|---|---|---|---|---|---|---|---|
| box | ceiling | 1199 | 0.970 | 3.385 | [1.772, 4.784] | 0.880 | 0.078 | 5.4 / 1.6 / 37.5 |
| box | eye | 1200 | 0.649 | 0.132 | [0.079, 0.187] | 0.488 | 0.313 | 5.4 / 1.9 / 72.9 |
| pose | ceiling | 1199 | 0.626 | 0.158 | [0.142, 0.175] | 0.881 | 0.074 | 5.4 / 1.2 / 67.1 |
| pose | eye | 1200 | 0.496 | 0.102 | [0.058, 0.149] | 0.582 | 1.163 | 5.4 / 1.3 / 83.3 |
| two_view | both | 1200 | 0.323 | 0.061 | [0.052, 0.069] | 0.934 | 0.110 | 5.4 / 1.8 / 86.9 |

## Speed by motion segment (sigma 2 px, nominal calibration)

| Method | View | Class | Static RMSE (n) | Constant RMSE (n) | Transition RMSE (n) |
|---|---|---|---|---|---|
| B-T24 | ceiling | forklift | 0.091 (287) | 0.844 (764) | 0.882 (25) |
| B-T24 | ceiling | person | — (0) | 0.284 (1025) | — (0) |
| B-T24 | eye | forklift | 0.366 (287) | 0.438 (609) | 0.162 (25) |
| B-T24 | eye | person | — (0) | 0.259 (726) | — (0) |
| B-raw | ceiling | forklift | 0.076 (287) | 0.601 (764) | 0.250 (25) |
| B-raw | ceiling | person | — (0) | 0.284 (1025) | — (0) |
| B-raw | eye | forklift | 0.366 (287) | 0.570 (742) | 0.166 (25) |
| B-raw | eye | person | — (0) | 0.365 (878) | — (0) |
| L | ceiling | forklift | 0.483 (287) | 0.371 (669) | 0.072 (25) |
| L | ceiling | person | — (0) | 0.054 (846) | — (0) |
| L | eye | forklift | 0.365 (287) | 0.499 (712) | 0.127 (25) |
| L | eye | person | — (0) | 0.272 (844) | — (0) |
| P | ceiling | forklift | 0.072 (270) | 0.054 (572) | 0.082 (25) |
| P | ceiling | person | — (0) | 0.054 (846) | — (0) |
| P | eye | forklift | 0.280 (287) | 0.219 (662) | 0.124 (25) |
| P | eye | person | — (0) | 0.272 (844) | — (0) |
| V | both | forklift | 0.166 (287) | 0.171 (784) | 0.107 (25) |
| V | both | person | — (0) | 0.137 (1036) | — (0) |

## Scenes

| Objective | Seed | Family | Kind | Ceiling height m | Eye height m | Eye distance m |
|---|---|---|---|---|---|---|
| E1 | 1001 | A | straight_approach | 6.603 | 1.706 | 10.721 |
| E1 | 1002 | A | crossing | 7.011 | 1.922 | 13.361 |
| E1 | 1003 | A | turn | 8.169 | 1.774 | 12.827 |
| E1 | 1004 | A | braking | 7.862 | 2.26 | 11.097 |
| E1 | 1005 | A | stationary_forklift | 8.504 | 1.872 | 12.867 |
| E1 | 1006 | A | benign_pass | 8.399 | 1.991 | 12.699 |
| E1 | 1007 | B | straight_approach | 8.686 | 2.253 | 10.172 |
| E1 | 1008 | B | crossing | 8.95 | 1.898 | 11.078 |
| E1 | 1009 | B | turn | 7.827 | 2.346 | 10.609 |
| E1 | 1010 | B | braking | 8.546 | 2.118 | 10.336 |
| E1 | 1011 | B | stationary_forklift | 6.308 | 2.013 | 13.947 |
| E1 | 1012 | B | benign_pass | 7.481 | 2.16 | 13.963 |
| E2 | 2001 | A | raise | 6.611 | 2.399 | 11.35 |
| E2 | 2002 | A | lower | 8.882 | 1.86 | 10.608 |
| E2 | 2003 | A | stationary_elevated | 8.643 | 1.763 | 10.568 |
| E2 | 2004 | A | translating_elevated | 6.873 | 2.064 | 10.211 |
| E2 | 2005 | A | yaw_in_place | 7.452 | 2.006 | 12.367 |
| E2 | 2006 | A | worker_under | 7.677 | 1.66 | 13.839 |
| E2 | 2007 | B | raise | 7.447 | 2.175 | 12.434 |
| E2 | 2008 | B | lower | 8.058 | 2.094 | 13.078 |
| E2 | 2009 | B | stationary_elevated | 7.804 | 2.143 | 10.731 |
| E2 | 2010 | B | translating_elevated | 7.753 | 2.201 | 11.993 |
| E2 | 2011 | B | yaw_in_place | 6.756 | 2.155 | 11.544 |
| E2 | 2012 | B | worker_under | 6.22 | 1.91 | 13.171 |

Report checklist: complete.
