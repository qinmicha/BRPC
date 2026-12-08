# Theta-error diagnosis for `figs/recall/p1`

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
| oracle | random | 0.285 | 0.385 | +0.100 [+0.050, +0.150] | +0.220 [+0.166, +0.273] | -0.121 [-0.145, -0.098] | +0.002 [-0.001, +0.005] |
| oracle | reset | 0.262 | 0.38 | +0.118 [+0.077, +0.159] | +0.219 [+0.180, +0.258] | -0.102 [-0.118, -0.085] | +0.001 [-0.001, +0.003] |
| wcusum | random | 0.245 | 0.333 | +0.088 [+0.054, +0.122] | +0.165 [+0.128, +0.203] | -0.081 [-0.093, -0.068] | +0.004 [+0.001, +0.006] |
| wcusum | reset | 0.248 | 0.354 | +0.107 [+0.068, +0.146] | +0.182 [+0.142, +0.223] | -0.080 [-0.091, -0.068] | +0.004 [+0.003, +0.006] |
| bocpd | random | 0.288 | 0.421 | +0.134 [+0.089, +0.178] | +0.220 [+0.180, +0.260] | -0.091 [-0.106, -0.076] | +0.005 [+0.003, +0.006] |
| bocpd | reset | 0.284 | 0.359 | +0.076 [+0.037, +0.115] | +0.161 [+0.122, +0.200] | -0.090 [-0.103, -0.077] | +0.005 [+0.004, +0.006] |

### shares of low forecasts

| tau_source | phase | low PS | low SR | theta_hat<0 PS | theta_hat<0 SR | neither low: share | neither low: theta_err PS | neither low: theta_err SR | neither low: SR - PS |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.088 | 0.141 | 0.04 | 0.11 | 0.794 | 0.112 | 0.111 | -0.0005 [-0.0032, +0.0023] |
| oracle | reset | 0.079 | 0.138 | 0.035 | 0.104 | 0.806 | 0.108 | 0.108 | -0.0005 [-0.0033, +0.0024] |
| wcusum | random | 0.068 | 0.115 | 0.028 | 0.097 | 0.841 | 0.112 | 0.114 | +0.0020 [-0.0013, +0.0053] |
| wcusum | reset | 0.069 | 0.123 | 0.029 | 0.105 | 0.833 | 0.107 | 0.109 | +0.0019 [+0.0002, +0.0036] |
| bocpd | random | 0.095 | 0.167 | 0.039 | 0.143 | 0.782 | 0.102 | 0.102 | +0.0005 [-0.0007, +0.0016] |
| bocpd | reset | 0.093 | 0.132 | 0.036 | 0.109 | 0.817 | 0.104 | 0.105 | +0.0013 [+0.0001, +0.0024] |

### level of the theta error and the part carried by low forecasts

| tau_source | phase | median PS | median SR | mean PS | of which from low forecasts PS | mean SR | of which from low forecasts SR |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.052 | 0.052 | 0.285 | 0.174 | 0.385 | 0.289 |
| oracle | reset | 0.049 | 0.049 | 0.262 | 0.153 | 0.38 | 0.287 |
| wcusum | random | 0.049 | 0.043 | 0.245 | 0.129 | 0.333 | 0.233 |
| wcusum | reset | 0.047 | 0.043 | 0.248 | 0.135 | 0.354 | 0.259 |
| bocpd | random | 0.05 | 0.048 | 0.288 | 0.18 | 0.421 | 0.336 |
| bocpd | reset | 0.048 | 0.044 | 0.284 | 0.177 | 0.359 | 0.267 |

### share of low forecasts, other heads

| tau_source | phase | low PS | low SR (eps=0.6) | low e0.45 | low e0.3 | low M1 |
|---|---|---|---|---|---|---|
| oracle | random | 0.088 | 0.141 | 0.127 | 0.098 | 0.127 |
| oracle | reset | 0.079 | 0.138 | 0.123 | 0.088 | 0.126 |
| wcusum | random | 0.068 | 0.115 | 0.112 | 0.083 | 0.109 |
| wcusum | reset | 0.069 | 0.123 | 0.123 | 0.084 | 0.116 |
| bocpd | random | 0.095 | 0.167 | 0.156 | 0.132 | 0.155 |
| bocpd | reset | 0.093 | 0.132 | 0.139 | 0.124 | 0.13 |

## Oracle tau: which batch decides the state for the rest of the segment

PS restart: a learner that is low at forecast position 2 is still low at position 8 in 0.993 of the segments; one that is not low at position 2 is low at position 8 in 0.001.

### late forecasts by the design of one earlier batch

Share of low forecasts at positions 8 and later.

| conditioning batch | its design | forecasts | low_PS | low_SR |
|---|---|---|---|---|
| first batch of the segment | full | 16426 | 0.032 | 0.129 |
| first batch of the segment | half [0.00, 0.50] | 5692 | 0.368 | 0.141 |
| first batch of the segment | half [0.25, 0.75] | 5591 | 0.004 | 0.138 |
| first batch of the segment | half [0.50, 1.00] | 5443 | 0.014 | 0.127 |
| batch 6 of the segment (last rebuild) | full | 16434 | 0.082 | 0.068 |
| batch 6 of the segment (last rebuild) | half [0.00, 0.50] | 5726 | 0.081 | 0.435 |
| batch 6 of the segment (last rebuild) | half [0.25, 0.75] | 5874 | 0.082 | 0.117 |
| batch 6 of the segment (last rebuild) | half [0.50, 1.00] | 5552 | 0.085 | 0.023 |

### by position and the design of the batch just assimilated

| forecast position | low_PS after another design | low_PS after half [0.00, 0.50] | low_SR after another design | low_SR after half [0.00, 0.50] |
|---|---|---|---|---|
| 2 | 0.023 | 0.387 | 0.069 | 0.679 |
| 3 | 0.084 | 0.089 | 0.064 | 0.574 |
| 4 | 0.085 | 0.084 | 0.08 | 0.554 |
| 5 | 0.088 | 0.069 | 0.073 | 0.499 |
| 6 | 0.086 | 0.078 | 0.077 | 0.506 |
| 7 | 0.084 | 0.087 | 0.068 | 0.446 |
| 8 | 0.086 | 0.081 | 0.132 | 0.134 |
| 9 | 0.084 | 0.076 | 0.132 | 0.143 |

### revisits by retrieval weight on the true regime

Forecasts at positions 8 and later of revisited segments.

| weight on the true regime at the last search step | forecasts | low_PS | low_SR | theta_err_PS_neither_low | theta_err_SR_neither_low |
|---|---|---|---|---|---|
| (-0.01, 0.1] | 1753 | 0.078 | 0.137 | 0.105 | 0.106 |
| (0.1, 0.5] | 9049 | 0.085 | 0.164 | 0.106 | 0.105 |
| (0.5, 0.9] | 12875 | 0.08 | 0.124 | 0.102 | 0.101 |
| (0.9, 1.0] | 5302 | 0.091 | 0.114 | 0.106 | 0.1 |

## Detected tau: share of low forecasts by detection state

| tau_source | phase | detection state | share of forecasts | low PS | low SR |
|---|---|---|---|---|---|
| wcusum | random | after a false alarm | 0.449 | 0.067 | 0.123 |
| wcusum | random | after a true change | 0.261 | 0.069 | 0.126 |
| wcusum | random | before detection | 0.289 | 0.067 | 0.093 |
| wcusum | reset | after a false alarm | 0.447 | 0.072 | 0.134 |
| wcusum | reset | after a true change | 0.27 | 0.066 | 0.118 |
| wcusum | reset | before detection | 0.283 | 0.07 | 0.112 |
| bocpd | random | after a false alarm | 0.595 | 0.089 | 0.172 |
| bocpd | random | after a true change | 0.254 | 0.091 | 0.156 |
| bocpd | random | before detection | 0.151 | 0.12 | 0.169 |
| bocpd | reset | after a false alarm | 0.598 | 0.09 | 0.134 |
| bocpd | reset | after a true change | 0.253 | 0.087 | 0.125 |
| bocpd | reset | before detection | 0.149 | 0.115 | 0.137 |

## Forecast quality by theta state

Forecast positions 2 and later.

| tau_source | phase | state | share | rmse_f PS | rmse_f SR | rmse_f SR - PS | ls_joint_clip PS | ls_joint_clip SR |
|---|---|---|---|---|---|---|---|---|
| oracle | random | neither low | 0.794 | 0.288 | 0.278 | -0.0102 [-0.0172, -0.0033] | -8.89 | -6.92 |
| oracle | random | only SR low | 0.118 | 0.354 | 0.544 | +0.1841 [+0.1482, +0.2199] | -9.57 | -9.25 |
| oracle | random | only PS low | 0.065 | 0.46 | 0.267 | -0.2033 [-0.2438, -0.1627] | -7.5 | -7.19 |
| oracle | random | both low | 0.024 | 0.499 | 0.504 | +0.0308 [-0.0076, +0.0693] | -7 | -7.17 |
| oracle | reset | neither low | 0.806 | 0.288 | 0.272 | -0.0159 [-0.0228, -0.0091] | -8.66 | -6.77 |
| oracle | reset | only SR low | 0.115 | 0.356 | 0.551 | +0.2007 [+0.1558, +0.2456] | -9.9 | -8.53 |
| oracle | reset | only PS low | 0.055 | 0.441 | 0.261 | -0.1821 [-0.2227, -0.1415] | -6.94 | -6.6 |
| oracle | reset | both low | 0.023 | 0.473 | 0.514 | +0.0555 [-0.0107, +0.1217] | -6.76 | -7.12 |
| wcusum | random | neither low | 0.842 | 0.309 | 0.302 | -0.0090 [-0.0188, +0.0008] | -9.47 | -7.23 |
| wcusum | random | only SR low | 0.091 | 0.422 | 0.664 | +0.2365 [+0.1952, +0.2777] | -9.87 | -9.52 |
| wcusum | random | only PS low | 0.044 | 0.464 | 0.284 | -0.1671 [-0.2005, -0.1338] | -7.26 | -6.65 |
| wcusum | random | both low | 0.023 | 0.559 | 0.603 | +0.0546 [+0.0257, +0.0835] | -7.91 | -8.06 |
| wcusum | reset | neither low | 0.834 | 0.306 | 0.293 | -0.0125 [-0.0200, -0.0050] | -9.25 | -7.15 |
| wcusum | reset | only SR low | 0.097 | 0.42 | 0.619 | +0.1980 [+0.1304, +0.2657] | -10.22 | -8.97 |
| wcusum | reset | only PS low | 0.044 | 0.458 | 0.291 | -0.1716 [-0.1970, -0.1462] | -7.24 | -6.79 |
| wcusum | reset | both low | 0.025 | 0.524 | 0.573 | +0.0313 [-0.0062, +0.0688] | -7.27 | -7.86 |
| bocpd | random | neither low | 0.783 | 0.305 | 0.306 | +0.0015 [-0.0114, +0.0145] | -6.27 | -4.6 |
| bocpd | random | only SR low | 0.123 | 0.44 | 0.64 | +0.2005 [+0.1672, +0.2339] | -7.28 | -5.69 |
| bocpd | random | only PS low | 0.051 | 0.452 | 0.292 | -0.1791 [-0.2128, -0.1453] | -5.21 | -4.39 |
| bocpd | random | both low | 0.044 | 0.55 | 0.586 | +0.0369 [+0.0146, +0.0592] | -6.09 | -5.51 |
| bocpd | reset | neither low | 0.818 | 0.305 | 0.313 | +0.0066 [-0.0052, +0.0183] | -6.24 | -4.63 |
| bocpd | reset | only SR low | 0.09 | 0.462 | 0.649 | +0.2001 [+0.1646, +0.2356] | -7.32 | -5.52 |
| bocpd | reset | only PS low | 0.051 | 0.459 | 0.313 | -0.1448 [-0.1748, -0.1148] | -5.33 | -4.46 |
| bocpd | reset | both low | 0.042 | 0.532 | 0.588 | +0.0607 [+0.0401, +0.0813] | -6.43 | -5.32 |

## Particle sets in a rerun with logging

6 streams (seeds [0, 1, 2], both phase modes), oracle tau, default head; largest difference between the rerun and the stored theta_hat: 4.4e-16. 2758 rebuilds, median 32 entrances pooled; 0.411 of the rebuilds hold at least one entrance whose checkpoint is low; on average 0.095 of the pooled particles are below 0.9 and 0.046 are negative. Of the local learner's checkpoints 0.084 are low.

### state of the rebuilt learner after it assimilates the batch

| design of the assimilated batch | pool | rebuilds | share_low_after_the_step | pooled_particles_low | median_ESS |
|---|---|---|---|---|---|
| full | holds a low entrance | 532 | 0.197 | 0.246 | 40.955 |
| full | no low entrance | 812 | 0 | 0 | 53.772 |
| half [0.00, 0.50] | holds a low entrance | 243 | 0.947 | 0.203 | 5.146 |
| half [0.00, 0.50] | no low entrance | 238 | 0 | 0 | 74.34 |
| half [0.25, 0.75] | holds a low entrance | 180 | 0.244 | 0.242 | 33.496 |
| half [0.25, 0.75] | no low entrance | 284 | 0 | 0 | 49.992 |
| half [0.50, 1.00] | holds a low entrance | 179 | 0.145 | 0.216 | 31.33 |
| half [0.50, 1.00] | no low entrance | 290 | 0 | 0 | 40.793 |

### ESS before resampling and spread of theta after the step

| stage | steps | ESS_recalled | ESS_local | theta_sd_recalled | theta_sd_local |
|---|---|---|---|---|---|
| after the search phase | 3724 | 38.215 | 37.514 | 0.1 | 0.1 |
| search phase (rebuilt each step) | 2758 | 43.94 | 27.413 | 0.1 | 0.1 |

### local learner checkpoints by state, with the range of the discrepancy support

| state | checkpoints | median_theta_mean | min_theta_mean | support_min | support_max |
|---|---|---|---|---|---|
| low | 569 | 0.01 | -1.07 | 0.02 | 0.49 |
| not low | 6203 | 2 | 1.23 | 0.07 | 0.95 |
