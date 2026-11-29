# M1c.1 X2 sensitivity screen — generated tables

Exploratory synthetic evidence at the reference-input level. Nothing is validated and no criterion is applied. Code `5861623`, results digest `107a2dc5f792c720…`. Population: E1 seeds 1001–1012, E2 seeds 2001–2012 (allocation-v1 development), σ = 2 px unless stated. Record: [`X2_record.md`](X2_record.md).

## S1 — true wheel layout differs from the declared layout (estimators keep wheelbase 1.60 m, track 1.13 m)

| True layout | wheelbase / track (m) | P ceiling RMSE (cov.) | P eye RMSE (cov.) | V RMSE (cov.) | clearance RMSE P ceil / P eye / V | fit residual median / p95, V (m) |
|---|---|---|---|---|---|---|
| compact_model | 1.25 / 0.95 | 0.093 (0.27) | 0.109 (0.87) | 0.102 (0.87) | 0.089 / 0.109 / 0.102 | 0.207 / 0.351 |
| large_model | 2.00 / 1.25 | 0.076 (0.86) | 0.121 (0.88) | 0.082 (0.96) | 0.071 / 0.111 / 0.068 | 0.209 / 0.323 |
| nominal | 1.60 / 1.13 | 0.023 (0.82) | 0.091 (0.87) | 0.070 (0.95) | 0.042 / 0.104 / 0.074 | 0.056 / 0.212 |
| track_x0.9 | 1.60 / 1.02 | 0.061 (0.49) | 0.091 (0.87) | 0.076 (0.92) | 0.058 / 0.103 / 0.079 | 0.087 / 0.218 |
| track_x1.1 | 1.60 / 1.24 | 0.061 (0.84) | 0.089 (0.87) | 0.073 (0.96) | 0.063 / 0.100 / 0.067 | 0.077 / 0.205 |
| wheelbase_x0.8 | 1.28 / 1.13 | 0.024 (0.83) | 0.104 (0.86) | 0.081 (0.95) | 0.045 / 0.106 / 0.081 | 0.164 / 0.274 |
| wheelbase_x0.9 | 1.44 / 1.13 | 0.023 (0.83) | 0.095 (0.87) | 0.073 (0.95) | 0.044 / 0.109 / 0.079 | 0.095 / 0.220 |
| wheelbase_x1.1 | 1.76 / 1.13 | 0.023 (0.82) | 0.100 (0.88) | 0.074 (0.96) | 0.043 / 0.100 / 0.068 | 0.095 / 0.233 |
| wheelbase_x1.2 | 1.92 / 1.13 | 0.024 (0.81) | 0.111 (0.88) | 0.081 (0.96) | 0.042 / 0.107 / 0.069 | 0.163 / 0.274 |

## S2 — calibration errors applied one at a time (forklift / person position RMSE, m)

| Condition | B-T24 ceil | B-T24 eye | P ceil | P eye | L person ceil | L person eye | V forklift | V person |
|---|---|---|---|---|---|---|---|---|
| height_x1.01 | 2.013 | 0.556 | 0.048 | 0.156 | 0.062 | 0.166 | 0.104 | 0.090 |
| height_x1.02 | 2.035 | 0.507 | 0.087 | 0.266 | 0.097 | 0.272 | 0.167 | 0.139 |
| height_x1.05 | 2.103 | 0.474 | 0.211 | 0.625 | 0.226 | 0.636 | 0.380 | 0.313 |
| nominal | 1.993 | 0.617 | 0.023 | 0.091 | 0.047 | 0.113 | 0.070 | 0.065 |
| tilt_0.25 | 2.024 | 0.804 | 0.047 | 0.369 | 0.068 | 0.389 | 0.226 | 0.177 |
| tilt_0.5 | 2.056 | 1.022 | 0.084 | 0.705 | 0.103 | 0.729 | 0.426 | 0.328 |
| tilt_0.5_and_height_x1.02 | 2.097 | 0.846 | 0.080 | 0.485 | 0.095 | 0.505 | 0.300 | 0.237 |
| tilt_1.0 | 2.120 | 1.504 | 0.164 | 1.327 | 0.181 | 1.362 | 0.797 | 0.613 |

## S3/S4 — frame rate and speed reference (forklift speed RMSE, m/s; 0.5 s window)

| fps | arm | vs fitted ref: const / transition | vs analytic: const / transition | fitted ref − analytic: const / transition (bias transition) | min-clearance error RMSE (bias) | sampling miss of the minimum, mean / max |
|---|---|---|---|---|---|---|
| 5 | B-T24|ceiling | 0.839 / 0.884 (n 13) | 0.838 / 0.871 | 0.000 / 0.031 (-0.007) | 2.321 (1.790) | 0.567 / 3.106 |
| 5 | P|ceiling | 0.063 / 0.077 (n 13) | 0.063 / 0.080 | 0.000 / 0.031 (-0.007) | 0.591 (0.344) | 0.370 / 1.269 |
| 5 | P|eye | 0.223 / 0.108 (n 13) | 0.223 / 0.123 | 0.000 / 0.031 (-0.007) | 1.267 (0.436) | 0.475 / 4.254 |
| 5 | V|both | 0.174 / 0.121 (n 13) | 0.174 / 0.126 | 0.000 / 0.031 (-0.007) | 0.316 (0.103) | 0.139 / 0.895 |
| 10 | B-T24|ceiling | 0.846 / 0.854 (n 25) | 0.846 / 0.845 | 0.000 / 0.021 (-0.004) | 2.160 (1.681) | 0.504 / 2.876 |
| 10 | P|ceiling | 0.060 / 0.063 (n 25) | 0.060 / 0.068 | 0.000 / 0.021 (-0.004) | 0.561 (0.307) | 0.343 / 1.095 |
| 10 | P|eye | 0.243 / 0.128 (n 25) | 0.243 / 0.129 | 0.000 / 0.021 (-0.004) | 1.267 (0.392) | 0.455 / 4.254 |
| 10 | V|both | 0.189 / 0.110 (n 25) | 0.189 / 0.112 | 0.000 / 0.021 (-0.004) | 0.263 (0.064) | 0.109 / 0.789 |
| 30 | B-T24|ceiling | 0.840 / 0.842 (n 73) | 0.840 / 0.831 | 0.000 / 0.024 (-0.005) | 2.232 (1.707) | 0.489 / 2.914 |
| 30 | P|ceiling | 0.028 / 0.035 (n 73) | 0.028 / 0.050 | 0.000 / 0.024 (-0.005) | 0.531 (0.286) | 0.331 / 1.037 |
| 30 | P|eye | 0.107 / 0.075 (n 73) | 0.107 / 0.081 | 0.000 / 0.024 (-0.005) | 1.228 (0.319) | 0.426 / 4.061 |
| 30 | V|both | 0.079 / 0.051 (n 73) | 0.079 / 0.053 | 0.000 / 0.024 (-0.005) | 0.234 (-0.001) | 0.096 / 0.789 |

## S5 — E2 footprint when the load sits off its declared place (mean IoU)

| True placement | box|ceiling | box|eye | pose|ceiling | pose|eye | two_view|both |
|---|---|---|---|---|---|
| declared_placement | 0.921 (n 1163) | 0.794 (n 779) | 0.936 (n 751) | 0.555 (n 595) | 0.966 (n 387) |
| forward_+0.15m | 0.737 (n 1163) | 0.664 (n 779) | 0.931 (n 1006) | 0.520 (n 713) | 0.967 (n 589) |
| lateral_+0.10m | 0.804 (n 1163) | 0.744 (n 779) | 0.914 (n 1110) | 0.512 (n 696) | 0.963 (n 603) |

## S6 — E2 occupancy: causes on reference-occupied frames and bounds (s, 12 scenes)

| Arm | ref-occupied frames | load not eligible | load pose missing | person missing | resolved | reference | observed lower | X1 upper | reachability upper, vmax 1.5 / 2.0 / 3.0 m/s |
|---|---|---|---|---|---|---|---|---|---|
| box|ceiling | 54 | 0 | 0 | 35 | 19 | 5.4 | 1.8 | 37.7 | 11.1 / 15.1 / 20.4 |
| box|eye | 54 | 0 | 27 | 9 | 18 | 5.4 | 1.8 | 72.8 | 59.3 / 62.1 / 65.2 |
| pose|ceiling | 54 | 0 | 16 | 25 | 13 | 5.4 | 1.3 | 67.2 | 23.0 / 26.6 / 31.5 |
| pose|eye | 54 | 0 | 34 | 2 | 18 | 5.4 | 1.8 | 83.8 | 66.3 / 67.5 / 69.9 |
| two_view|both | 54 | 0 | 34 | 0 | 20 | 5.4 | 2.0 | 87.1 | 58.8 / 59.6 / 61.1 |
