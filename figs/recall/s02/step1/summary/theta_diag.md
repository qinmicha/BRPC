# Theta-error diagnosis for `figs/recall/s02/step1`

A forecast is *low* when theta_hat < 0.9 (theta* is at least 1.24 here). Cells with brackets are means over seeds with a 95% t-interval; other cells are means over forecasts.

## The simulator-only fit has a second mode

Over 300 regimes (phase 0, full interval): in 45% of them the best negative theta (median location -1.02) has a lower misfit than theta*, which is searched over [0, 3] only; the median ratio of the two RMS misfits is 1.02.

### batches whose own least-squares theta is far from theta*

Share of batches whose least-squares theta within [0, 3] (simulator alone, that batch only) is more than 0.5 from theta*.

| batch design | batches | share_far |
|---|---|---|
| full | 33634 | 0.036 |
| half [0.00, 0.50] | 11148 | 0.597 |
| half [0.25, 0.75] | 11071 | 0.001 |
| half [0.50, 1.00] | 11333 | 0.015 |

## Where the difference in theta error comes from

SR is the default head (W0, M0); PS is the same learner and detector with recall off.

### decomposition of SR - PS

The three parts add up to SR - PS.

| tau_source | phase | theta_err PS | theta_err SR | SR - PS | part: only SR low | part: only PS low | part: same state |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.238 | 0.323 | +0.086 [+0.041, +0.130] | +0.179 [+0.132, +0.226] | -0.097 [-0.119, -0.075] | +0.004 [+0.002, +0.005] |
| oracle | reset | 0.232 | 0.342 | +0.109 [+0.076, +0.143] | +0.198 [+0.158, +0.237] | -0.091 [-0.106, -0.077] | +0.003 [+0.001, +0.005] |
| wcusum | random | 0.22 | 0.343 | +0.124 [+0.082, +0.167] | +0.194 [+0.150, +0.238] | -0.071 [-0.084, -0.058] | +0.002 [-0.001, +0.005] |
| wcusum | reset | 0.229 | 0.337 | +0.108 [+0.072, +0.145] | +0.185 [+0.142, +0.229] | -0.082 [-0.097, -0.066] | +0.005 [+0.002, +0.007] |
| bocpd | random | 0.164 | 0.204 | +0.039 [+0.013, +0.066] | +0.071 [+0.043, +0.099] | -0.039 [-0.044, -0.034] | +0.007 [+0.006, +0.008] |
| bocpd | reset | 0.169 | 0.232 | +0.063 [+0.027, +0.099] | +0.097 [+0.060, +0.133] | -0.040 [-0.049, -0.031] | +0.007 [+0.006, +0.007] |

### shares of low forecasts

| tau_source | phase | low PS | low SR | theta_hat<0 PS | theta_hat<0 SR | neither low: share | neither low: theta_err PS | neither low: theta_err SR | neither low: SR - PS |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.07 | 0.114 | 0.034 | 0.09 | 0.834 | 0.101 | 0.105 | +0.0035 [+0.0019, +0.0051] |
| oracle | reset | 0.068 | 0.122 | 0.031 | 0.093 | 0.828 | 0.099 | 0.102 | +0.0027 [+0.0003, +0.0051] |
| wcusum | random | 0.058 | 0.126 | 0.025 | 0.107 | 0.834 | 0.1 | 0.101 | +0.0003 [-0.0031, +0.0038] |
| wcusum | reset | 0.065 | 0.122 | 0.029 | 0.104 | 0.833 | 0.097 | 0.1 | +0.0027 [+0.0007, +0.0046] |
| bocpd | random | 0.032 | 0.051 | 0.013 | 0.042 | 0.926 | 0.104 | 0.111 | +0.0068 [+0.0058, +0.0077] |
| bocpd | reset | 0.036 | 0.068 | 0.013 | 0.052 | 0.907 | 0.101 | 0.107 | +0.0062 [+0.0053, +0.0071] |

### level of the theta error and the part carried by low forecasts

| tau_source | phase | median PS | median SR | mean PS | of which from low forecasts PS | mean SR | of which from low forecasts SR |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.045 | 0.046 | 0.238 | 0.137 | 0.323 | 0.23 |
| oracle | reset | 0.043 | 0.045 | 0.232 | 0.132 | 0.342 | 0.252 |
| wcusum | random | 0.044 | 0.043 | 0.22 | 0.112 | 0.343 | 0.255 |
| wcusum | reset | 0.043 | 0.041 | 0.229 | 0.126 | 0.337 | 0.249 |
| bocpd | random | 0.04 | 0.04 | 0.164 | 0.059 | 0.204 | 0.097 |
| bocpd | reset | 0.04 | 0.04 | 0.169 | 0.066 | 0.232 | 0.13 |

### share of low forecasts, other heads

| tau_source | phase | low PS | low SR (eps=1.5) | low e0.45 | low M1 |
|---|---|---|---|---|---|
| oracle | random | 0.07 | 0.114 | 0.087 | 0.082 |
| oracle | reset | 0.068 | 0.122 | 0.092 | 0.087 |
| wcusum | random | 0.058 | 0.126 | 0.067 | 0.099 |
| wcusum | reset | 0.065 | 0.122 | 0.08 | 0.099 |
| bocpd | random | 0.032 | 0.051 | 0.036 | 0.042 |
| bocpd | reset | 0.036 | 0.068 | 0.046 | 0.052 |

## Oracle tau: which batch decides the state for the rest of the segment

PS restart: a learner that is low at forecast position 2 is still low at position 8 in 0.809 of the segments; one that is not low at position 2 is low at position 8 in 0.011.

### late forecasts by the design of one earlier batch

Share of low forecasts at positions 8 and later.

| conditioning batch | its design | forecasts | low_PS | low_SR |
|---|---|---|---|---|
| first batch of the segment | full | 16426 | 0.026 | 0.1 |
| first batch of the segment | half [0.00, 0.50] | 5692 | 0.301 | 0.123 |
| first batch of the segment | half [0.25, 0.75] | 5591 | 0.002 | 0.107 |
| first batch of the segment | half [0.50, 1.00] | 5443 | 0.01 | 0.116 |
| batch 6 of the segment (last rebuild) | full | 16434 | 0.066 | 0.047 |
| batch 6 of the segment (last rebuild) | half [0.00, 0.50] | 5726 | 0.06 | 0.386 |
| batch 6 of the segment (last rebuild) | half [0.25, 0.75] | 5874 | 0.061 | 0.089 |
| batch 6 of the segment (last rebuild) | half [0.50, 1.00] | 5552 | 0.08 | 0.017 |

### by position and the design of the batch just assimilated

| forecast position | low_PS after another design | low_PS after half [0.00, 0.50] | low_SR after another design | low_SR after half [0.00, 0.50] |
|---|---|---|---|---|
| 2 | 0.022 | 0.33 | 0.056 | 0.638 |
| 3 | 0.063 | 0.11 | 0.053 | 0.527 |
| 4 | 0.069 | 0.076 | 0.065 | 0.505 |
| 5 | 0.073 | 0.058 | 0.058 | 0.476 |
| 6 | 0.071 | 0.067 | 0.061 | 0.45 |
| 7 | 0.072 | 0.065 | 0.057 | 0.412 |
| 8 | 0.07 | 0.075 | 0.105 | 0.137 |
| 9 | 0.07 | 0.059 | 0.109 | 0.108 |

### revisits by retrieval weight on the true regime

Forecasts at positions 8 and later of revisited segments.

| weight on the true regime at the last search step | forecasts | low_PS | low_SR | theta_err_PS_neither_low | theta_err_SR_neither_low |
|---|---|---|---|---|---|
| (-0.01, 0.1] | 4209 | 0.067 | 0.116 | 0.099 | 0.097 |
| (0.1, 0.5] | 24259 | 0.069 | 0.11 | 0.089 | 0.089 |
| (0.5, 0.9] | 760 | 0.017 | 0.138 | 0.082 | 0.082 |
| (0.9, 1.0] | 52 | 0 | 0 | 0.054 | 0.055 |

## Detected tau: share of low forecasts by detection state

| tau_source | phase | detection state | share of forecasts | low PS | low SR |
|---|---|---|---|---|---|
| wcusum | random | after a false alarm | 0.398 | 0.062 | 0.127 |
| wcusum | random | after a true change | 0.322 | 0.054 | 0.123 |
| wcusum | random | before detection | 0.28 | 0.058 | 0.13 |
| wcusum | reset | after a false alarm | 0.395 | 0.073 | 0.125 |
| wcusum | reset | after a true change | 0.318 | 0.046 | 0.118 |
| wcusum | reset | before detection | 0.288 | 0.076 | 0.122 |
| bocpd | random | after a false alarm | 0.362 | 0.046 | 0.062 |
| bocpd | random | after a true change | 0.458 | 0.025 | 0.046 |
| bocpd | random | before detection | 0.18 | 0.023 | 0.043 |
| bocpd | reset | after a false alarm | 0.369 | 0.055 | 0.077 |
| bocpd | reset | after a true change | 0.447 | 0.022 | 0.061 |
| bocpd | reset | before detection | 0.184 | 0.03 | 0.069 |

## Forecast quality by theta state

Forecast positions 2 and later.

| tau_source | phase | state | share | rmse_f PS | rmse_f SR | rmse_f SR - PS | ls_joint_clip PS | ls_joint_clip SR |
|---|---|---|---|---|---|---|---|---|
| oracle | random | neither low | 0.834 | 0.282 | 0.284 | +0.0020 [-0.0042, +0.0081] | -0.48 | -0.19 |
| oracle | random | only SR low | 0.097 | 0.36 | 0.546 | +0.1877 [+0.1503, +0.2250] | -0.6 | -0.98 |
| oracle | random | only PS low | 0.051 | 0.452 | 0.259 | -0.1973 [-0.2319, -0.1628] | -0.97 | -0.1 |
| oracle | random | both low | 0.018 | 0.48 | 0.488 | +0.0288 [-0.0009, +0.0584] | -0.65 | -0.61 |
| oracle | reset | neither low | 0.827 | 0.281 | 0.283 | +0.0011 [-0.0052, +0.0075] | -0.45 | -0.2 |
| oracle | reset | only SR low | 0.105 | 0.359 | 0.576 | +0.2187 [+0.1730, +0.2644] | -0.55 | -1.1 |
| oracle | reset | only PS low | 0.05 | 0.416 | 0.277 | -0.1451 [-0.1937, -0.0966] | -0.78 | -0.22 |
| oracle | reset | both low | 0.018 | 0.453 | 0.498 | +0.0706 [+0.0199, +0.1213] | -0.53 | -0.61 |
| wcusum | random | neither low | 0.835 | 0.291 | 0.286 | -0.0051 [-0.0151, +0.0050] | -0.61 | -0.17 |
| wcusum | random | only SR low | 0.107 | 0.416 | 0.636 | +0.2124 [+0.1828, +0.2420] | -0.85 | -1.04 |
| wcusum | random | only PS low | 0.039 | 0.438 | 0.282 | -0.1587 [-0.1886, -0.1288] | -0.77 | -0.15 |
| wcusum | random | both low | 0.019 | 0.545 | 0.599 | +0.0513 [+0.0047, +0.0978] | -0.81 | -0.88 |
| wcusum | reset | neither low | 0.834 | 0.289 | 0.288 | -0.0011 [-0.0079, +0.0058] | -0.56 | -0.2 |
| wcusum | reset | only SR low | 0.101 | 0.396 | 0.631 | +0.2269 [+0.1950, +0.2589] | -0.73 | -1.07 |
| wcusum | reset | only PS low | 0.044 | 0.452 | 0.284 | -0.1721 [-0.1990, -0.1453] | -0.77 | -0.21 |
| wcusum | reset | both low | 0.02 | 0.527 | 0.569 | +0.0543 [+0.0143, +0.0943] | -0.75 | -0.7 |
| bocpd | random | neither low | 0.925 | 0.241 | 0.237 | -0.0039 [-0.0102, +0.0023] | -0.16 | -0.06 |
| bocpd | random | only SR low | 0.042 | 0.341 | 0.517 | +0.1473 [+0.0961, +0.1986] | -0.28 | -0.47 |
| bocpd | random | only PS low | 0.024 | 0.428 | 0.296 | -0.1453 [-0.1788, -0.1119] | -0.43 | -0.15 |
| bocpd | random | both low | 0.009 | 0.543 | 0.552 | +0.0239 [-0.0439, +0.0918] | -0.48 | -0.63 |
| bocpd | reset | neither low | 0.908 | 0.235 | 0.229 | -0.0063 [-0.0119, -0.0008] | -0.14 | -0.05 |
| bocpd | reset | only SR low | 0.056 | 0.331 | 0.54 | +0.1894 [+0.1471, +0.2317] | -0.25 | -0.47 |
| bocpd | reset | only PS low | 0.024 | 0.419 | 0.272 | -0.1591 [-0.1960, -0.1222] | -0.32 | -0.08 |
| bocpd | reset | both low | 0.012 | 0.475 | 0.475 | -0.0001 [-0.0424, +0.0421] | -0.49 | -0.46 |
