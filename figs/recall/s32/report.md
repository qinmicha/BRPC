# v5.32: does it help to recognise which regime returns, or is a prior learned from all of them enough?

Specification: docs/notes/v532_spec.md.  Commit 3e6c63699bfb, key 5b2b66db932c.  96 different streams, 15.8 processor hours.

All returns are exact, so every sentence here is about exact returns.  K is a clustered exact-return test against this one regularised pooled prior.  Ratios below 1 favour the arm named first; cells are never pooled.  What the rules give is what the result supports, forbids and what we recommend; which law becomes the main method is the owner's decision.

## The answers

| question | word | what the text says |
| --- | --- | --- |
| Q1 | SUPPORTED | Recognising the regime helps in the first two batches of exact returns, in both cells. |
| Q2 | SUPPORTED in C and K | Over all batches a gain over the pooled prior is shown in: C, K. |
| Q3 | HARM | The pooled prior is better in the first two batches of new regimes in K and over all batches in N, where nothing returns. |
| Q4 | WITHHELD | No gain of the learned weights that the rule counts (BETTER in C, WITHHELD in K, UNDECIDED in N): we recommend the simpler law, 1/(2C). This is about all batches, not about returns. |

|  | arms | score | ratio, 95 % | median; below 1 | with large runs | word | mean RMSE, large / ordinary runs | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q1 | `ours` / `pooled` | RET in C | 0.381 [0.302, 0.480] | 0.404; 23 of 24 | 0.398 [0.317, 0.500] | BETTER | `ours` 1.03, `pooled` 0.99 |  |
| Q1 | `ours` / `pooled` | RET in K | 0.573 [0.488, 0.673] | 0.584; 32 of 36 | 0.559 [0.474, 0.659] | BETTER | `ours` 0.98, `pooled` 0.99 |  |
| Q2 | `ours` / `pooled` | ALL in C | 0.779 [0.716, 0.846] | 0.845; 24 of 24 | 0.786 [0.729, 0.848] | BETTER | `ours` 1.01, `pooled` 1.01 |  |
| Q2 | `ours` / `pooled` | ALL in K | 0.869 [0.816, 0.925] | 0.892; 31 of 36 | 0.881 [0.829, 0.938] | BETTER | `ours` 1.00, `pooled` 0.99 |  |
| Q3 | `ours` / `pooled` | FIRST in K | 1.131 [1.050, 1.219] | 1.094; 5 of 36 | 1.177 [1.099, 1.260] | WORSE | `ours` 1.02, `pooled` 0.99 |  |
| Q3 | `ours` / `pooled` | ALL in N | 1.118 [1.083, 1.154] | 1.108; 3 of 24 | 1.102 [1.064, 1.141] | WORSE | `ours` 1.01, `pooled` 1.03 |  |
| Q4 | `ihmm` / `ours` | ALL in C | 0.986 [0.971, 1.000] | 0.987; 16 of 24 | 0.984 [0.971, 0.998] | BETTER | `ihmm` 1.01, `ours` 1.01 |  |
| Q4 | `ihmm` / `ours` | ALL in K | 0.994 [0.977, 1.012] | 0.988; 23 of 36 | 0.982 [0.968, 0.996] | WITHHELD | `ihmm` 0.99, `ours` 1.00 |  |
| Q4 | `ihmm` / `ours` | ALL in N | 1.006 [0.995, 1.017] | 1.002; 9 of 24 | 1.005 [0.990, 1.020] | UNDECIDED | `ihmm` 1.01, `ours` 1.01 |  |

A word stands only where the large runs give the same one, else WITHHELD.  "ALL is noisy": the mean RMSE over all batches of one of the two arms is more than 1.10 times as large with large runs as with ordinary ones, from single jumps into another basin.  Q1 needs all its parts, so nothing is adjusted; Q2 to Q4 are unadjusted.

## Theta, mean RMSE over the streams, box units (0 to 3)

| cell | arm | RET, ordinary | RET, large | FIRST, ordinary | FIRST, large | ALL, ordinary | ALL, large |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | `reset` | 0.337 | - | 0.307 | - | 0.194 | - |
| C | `pooled` | 0.272 | 0.269 | 0.305 | 0.306 | 0.174 | 0.175 |
| C | `last` | 0.300 | - | 0.312 | - | 0.182 | - |
| C | `ours` | 0.117 | 0.121 | 0.314 | 0.311 | 0.138 | 0.140 |
| C | `ihmm` | 0.111 | 0.114 | 0.314 | 0.309 | 0.136 | 0.138 |
| C | `oracle` | 0.097 | - | 0.309 | - | 0.136 | - |
| C | `both` | 0.113 | - | 0.312 | - | 0.134 | - |
| K | `reset` | 0.276 | - | 0.227 | - | 0.170 | - |
| K | `pooled` | 0.181 | 0.180 | 0.195 | 0.193 | 0.139 | 0.138 |
| K | `last` | 0.242 | - | 0.224 | - | 0.155 | - |
| K | `ours` | 0.117 | 0.114 | 0.222 | 0.225 | 0.125 | 0.126 |
| K | `ihmm` | 0.115 | 0.112 | 0.225 | 0.228 | 0.125 | 0.124 |
| K | `oracle` | 0.094 | - | 0.220 | - | 0.121 | - |
| K | `both` | 0.107 | - | 0.193 | - | 0.118 | - |
| N | `reset` | - | - | 0.251 | - | 0.159 | - |
| N | `pooled` | - | - | 0.195 | 0.199 | 0.133 | 0.137 |
| N | `last` | - | - | 0.238 | - | 0.152 | - |
| N | `ours` | - | - | 0.233 | 0.234 | 0.149 | 0.150 |
| N | `ihmm` | - | - | 0.235 | 0.236 | 0.150 | 0.151 |
| N | `oracle` | - | - | 0.242 | - | 0.151 | - |
| N | `both` | - | - | 0.198 | - | 0.136 | - |

RET: the first two batches of returns.  FIRST: of first visits, without the opening regime.  ALL: all batches.  `oracle`: its note comes at the true boundary, so it carries the time of the change as well as the level; a reference, not a bound.

## Beside them, no word

| cell | ratio | RET | FIRST | ALL |
| --- | --- | --- | --- | --- |
| C | `ours` / `reset` | 0.302 [0.239, 0.382], median 0.316, 24 of 24 below 1 | 1.019 [1.001, 1.037], median 1.011, 8 of 24 below 1 | 0.699 [0.638, 0.766], median 0.760, 24 of 24 below 1 |
| C | `ours` / `last` | 0.344 [0.272, 0.434], median 0.365, 24 of 24 below 1 | 1.003 [0.991, 1.015], median 1.002, 10 of 24 below 1 | 0.749 [0.696, 0.806], median 0.778, 24 of 24 below 1 |
| C | `both` / `pooled` | 0.375 [0.298, 0.471], median 0.430, 24 of 24 below 1 | 1.024 [1.004, 1.045], median 1.008, 6 of 24 below 1 | 0.763 [0.705, 0.827], median 0.812, 24 of 24 below 1 |
| C | `both` / `ours` | 0.985 [0.933, 1.039], median 0.999, 12 of 24 below 1 | 1.000 [0.953, 1.049], median 0.998, 14 of 24 below 1 | 0.980 [0.963, 0.998], median 0.986, 17 of 24 below 1 |
| C | `oracle` / `ours` | 0.808 [0.655, 0.998], median 0.891, 16 of 24 below 1 | 0.987 [0.975, 0.999], median 0.989, 18 of 24 below 1 | 0.978 [0.936, 1.022], median 0.985, 18 of 24 below 1 |
| K | `ours` / `reset` | 0.361 [0.298, 0.436], median 0.360, 35 of 36 below 1 | 0.975 [0.938, 1.014], median 0.998, 21 of 36 below 1 | 0.709 [0.657, 0.765], median 0.735, 34 of 36 below 1 |
| K | `ours` / `last` | 0.427 [0.344, 0.529], median 0.434, 34 of 36 below 1 | 0.985 [0.965, 1.005], median 0.999, 18 of 36 below 1 | 0.777 [0.720, 0.838], median 0.812, 32 of 36 below 1 |
| K | `both` / `pooled` | 0.543 [0.474, 0.623], median 0.564, 33 of 36 below 1 | 0.984 [0.954, 1.016], median 0.999, 18 of 36 below 1 | 0.823 [0.782, 0.866], median 0.838, 34 of 36 below 1 |
| K | `both` / `ours` | 0.947 [0.875, 1.026], median 0.964, 20 of 36 below 1 | 0.870 [0.809, 0.935], median 0.927, 32 of 36 below 1 | 0.947 [0.916, 0.980], median 0.964, 27 of 36 below 1 |
| K | `oracle` / `ours` | 0.809 [0.733, 0.892], median 0.880, 31 of 36 below 1 | 0.999 [0.973, 1.025], median 0.995, 19 of 36 below 1 | 0.958 [0.934, 0.983], median 0.977, 27 of 36 below 1 |
| N | `ours` / `reset` | - | 0.927 [0.888, 0.968], median 0.955, 20 of 24 below 1 | 0.938 [0.911, 0.965], median 0.963, 21 of 24 below 1 |
| N | `ours` / `last` | - | 0.979 [0.943, 1.018], median 0.991, 13 of 24 below 1 | 0.982 [0.956, 1.008], median 1.003, 11 of 24 below 1 |
| N | `both` / `pooled` | - | 1.016 [0.991, 1.040], median 1.011, 8 of 24 below 1 | 1.016 [0.989, 1.045], median 1.003, 9 of 24 below 1 |
| N | `both` / `ours` | - | 0.848 [0.806, 0.892], median 0.852, 23 of 24 below 1 | 0.909 [0.886, 0.933], median 0.919, 24 of 24 below 1 |
| N | `oracle` / `ours` | - | 1.045 [1.017, 1.073], median 1.034, 6 of 24 below 1 | 1.015 [0.999, 1.031], median 1.012, 9 of 24 below 1 |

## Probabilities, ordinary runs

| cell | arm | Brier, change or same, per true change | Brier, which regime, per true change | false return by label, first visits | false return by estimate, first visits | wrong level by estimate, returns |
| --- | --- | --- | --- | --- | --- | --- |
| C | `reset` | 0.110 | does not say | does not say | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `pooled` | 0.100 | does not say | does not say | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `last` | 0.101 | 1.285 | 0.0 % (0 of 192) | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `ours` | 0.121 | 0.315 | 0.0 % (0 of 192) | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `ihmm` | 0.073 | 0.211 | 0.0 % (0 of 192) | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `oracle` | 0.118 | 0.256 | 0.0 % (0 of 192) | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| C | `both` | 0.125 | 0.332 | 0.0 % (0 of 192) | 0.0 % (0 of 192) | 0.0 % (0 of 480) |
| K | `reset` | 0.298 | does not say | does not say | 1.7 % (5 of 288) | 0.3 % (2 of 720) |
| K | `pooled` | 0.286 | does not say | does not say | 1.0 % (3 of 288) | 0.1 % (1 of 720) |
| K | `last` | 0.303 | 1.505 | 2.8 % (8 of 288) | 2.1 % (6 of 288) | 0.4 % (3 of 720) |
| K | `ours` | 0.295 | 0.687 | 2.1 % (6 of 288) | 1.4 % (4 of 288) | 0.3 % (2 of 720) |
| K | `ihmm` | 0.243 | 0.600 | 2.4 % (7 of 288) | 1.0 % (3 of 288) | 0.6 % (4 of 720) |
| K | `oracle` | 0.276 | 0.584 | 0.7 % (2 of 288) | 1.0 % (3 of 288) | 0.1 % (1 of 720) |
| K | `both` | 0.318 | 0.730 | 1.7 % (5 of 288) | 0.7 % (2 of 288) | 0.1 % (1 of 720) |
| N | `reset` | 0.306 | does not say | does not say | 1.6 % (11 of 672) | - |
| N | `pooled` | 0.288 | does not say | does not say | 1.6 % (11 of 672) | - |
| N | `last` | 0.318 | 0.760 | 6.0 % (40 of 672) | 3.6 % (24 of 672) | - |
| N | `ours` | 0.305 | 0.936 | 18.3 % (123 of 672) | 6.0 % (40 of 672) | - |
| N | `ihmm` | 0.304 | 0.899 | 16.1 % (108 of 672) | 6.2 % (42 of 672) | - |
| N | `oracle` | 0.322 | 0.634 | 2.7 % (18 of 672) | 3.4 % (23 of 672) | - |
| N | `both` | 0.290 | 0.731 | 8.8 % (59 of 672) | 5.4 % (36 of 672) | - |

Observed share (entries) in ten bins of the forecast h_t, before the batch:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `reset` | 0.10 (4510) | 0.09 (2642) | - | - | - | - | - | - | - | - |
| C | `pooled` | 0.10 (5094) | 0.08 (2058) | - | - | - | - | - | - | - | - |
| C | `last` | 0.10 (5010) | 0.09 (2142) | - | - | - | - | - | - | - | - |
| C | `ours` | 0.09 (3191) | 0.09 (3961) | - | - | - | - | - | - | - | - |
| C | `ihmm` | 0.10 (5080) | 0.09 (2072) | - | - | - | - | - | - | - | - |
| C | `oracle` | 0.09 (3335) | 0.09 (3817) | - | - | - | - | - | - | - | - |
| C | `both` | 0.09 (3298) | 0.09 (3854) | - | - | - | - | - | - | - | - |
| K | `reset` | 0.10 (8026) | 0.09 (2702) | - | - | - | - | - | - | - | - |
| K | `pooled` | 0.10 (5564) | 0.09 (5164) | - | - | - | - | - | - | - | - |
| K | `last` | 0.09 (7995) | 0.09 (2732) | 0.00 (1) | - | - | - | - | - | - | - |
| K | `ours` | 0.09 (5950) | 0.09 (4773) | 0.00 (5) | - | - | - | - | - | - | - |
| K | `ihmm` | 0.10 (7736) | 0.09 (2992) | - | - | - | - | - | - | - | - |
| K | `oracle` | 0.09 (6113) | 0.09 (4613) | 0.00 (2) | - | - | - | - | - | - | - |
| K | `both` | 0.09 (5038) | 0.09 (5550) | 0.09 (140) | - | - | - | - | - | - | - |
| N | `reset` | 0.10 (5550) | 0.09 (1602) | - | - | - | - | - | - | - | - |
| N | `pooled` | 0.10 (4170) | 0.09 (2982) | - | - | - | - | - | - | - | - |
| N | `last` | 0.10 (5396) | 0.09 (1756) | - | - | - | - | - | - | - | - |
| N | `ours` | 0.10 (5657) | 0.08 (1495) | - | - | - | - | - | - | - | - |
| N | `ihmm` | 0.10 (5632) | 0.09 (1520) | - | - | - | - | - | - | - | - |
| N | `oracle` | 0.10 (5395) | 0.09 (1757) | - | - | - | - | - | - | - | - |
| N | `both` | 0.10 (4513) | 0.09 (2639) | - | - | - | - | - | - | - | - |

Observed share (entries) in ten bins of the probability of a change, after the batch:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `reset` | 0.00 (6278) | 0.00 (61) | 0.04 (28) | 0.05 (20) | 0.07 (14) | 0.08 (13) | 0.18 (11) | 0.33 (12) | 0.31 (16) | 0.94 (699) |
| C | `pooled` | 0.00 (6267) | 0.00 (68) | 0.03 (33) | 0.00 (24) | 0.00 (12) | 0.11 (18) | 0.30 (10) | 0.18 (11) | 0.14 (14) | 0.95 (695) |
| C | `last` | 0.00 (6281) | 0.02 (59) | 0.03 (33) | 0.04 (23) | 0.00 (12) | 0.40 (10) | 0.11 (18) | 0.20 (10) | 0.29 (14) | 0.95 (692) |
| C | `ours` | 0.00 (6052) | 0.00 (197) | 0.01 (81) | 0.00 (28) | 0.00 (26) | 0.00 (17) | 0.08 (13) | 0.10 (29) | 0.15 (20) | 0.96 (689) |
| C | `ihmm` | 0.00 (6293) | 0.00 (62) | 0.03 (33) | 0.00 (14) | 0.00 (11) | 0.00 (13) | 0.07 (15) | 0.07 (14) | 0.08 (13) | 0.98 (684) |
| C | `oracle` | 0.00 (6078) | 0.00 (182) | 0.00 (63) | 0.00 (37) | 0.04 (23) | 0.00 (17) | 0.00 (18) | 0.09 (23) | 0.10 (21) | 0.97 (690) |
| C | `both` | 0.00 (6038) | 0.00 (209) | 0.00 (69) | 0.03 (36) | 0.00 (28) | 0.00 (23) | 0.12 (17) | 0.11 (18) | 0.04 (23) | 0.96 (691) |
| K | `reset` | 0.01 (9510) | 0.27 (116) | 0.29 (62) | 0.20 (41) | 0.24 (33) | 0.40 (35) | 0.67 (33) | 0.53 (32) | 0.60 (52) | 0.89 (814) |
| K | `pooled` | 0.01 (9170) | 0.07 (179) | 0.22 (103) | 0.15 (85) | 0.13 (55) | 0.28 (54) | 0.26 (53) | 0.43 (42) | 0.50 (50) | 0.88 (937) |
| K | `last` | 0.01 (9488) | 0.16 (121) | 0.24 (70) | 0.24 (41) | 0.33 (39) | 0.44 (34) | 0.29 (34) | 0.50 (30) | 0.50 (60) | 0.91 (811) |
| K | `ours` | 0.01 (9036) | 0.05 (287) | 0.06 (130) | 0.06 (80) | 0.13 (69) | 0.24 (38) | 0.14 (49) | 0.31 (51) | 0.35 (63) | 0.91 (925) |
| K | `ihmm` | 0.01 (9389) | 0.11 (119) | 0.09 (68) | 0.11 (35) | 0.21 (43) | 0.31 (32) | 0.34 (32) | 0.30 (46) | 0.37 (38) | 0.91 (926) |
| K | `oracle` | 0.01 (9065) | 0.04 (275) | 0.08 (115) | 0.09 (75) | 0.09 (68) | 0.23 (52) | 0.11 (44) | 0.21 (39) | 0.28 (50) | 0.91 (945) |
| K | `both` | 0.01 (8845) | 0.03 (341) | 0.07 (148) | 0.08 (83) | 0.11 (84) | 0.11 (65) | 0.17 (52) | 0.17 (52) | 0.30 (79) | 0.89 (979) |
| N | `reset` | 0.02 (6397) | 0.18 (50) | 0.28 (25) | 0.52 (23) | 0.37 (27) | 0.53 (15) | 0.42 (24) | 0.39 (23) | 0.60 (35) | 0.90 (533) |
| N | `pooled` | 0.01 (6203) | 0.13 (104) | 0.22 (54) | 0.06 (36) | 0.24 (21) | 0.38 (26) | 0.33 (27) | 0.27 (30) | 0.49 (39) | 0.88 (612) |
| N | `last` | 0.02 (6365) | 0.22 (69) | 0.31 (45) | 0.53 (19) | 0.36 (28) | 0.37 (27) | 0.39 (23) | 0.43 (28) | 0.59 (37) | 0.91 (511) |
| N | `ours` | 0.01 (6334) | 0.16 (75) | 0.35 (48) | 0.32 (34) | 0.23 (26) | 0.38 (16) | 0.54 (24) | 0.42 (31) | 0.55 (29) | 0.91 (535) |
| N | `ihmm` | 0.01 (6348) | 0.21 (68) | 0.33 (30) | 0.21 (33) | 0.41 (29) | 0.37 (27) | 0.53 (17) | 0.50 (28) | 0.50 (40) | 0.91 (532) |
| N | `oracle` | 0.02 (6339) | 0.18 (77) | 0.10 (39) | 0.42 (31) | 0.35 (26) | 0.32 (25) | 0.32 (28) | 0.42 (26) | 0.68 (34) | 0.90 (527) |
| N | `both` | 0.01 (6210) | 0.15 (110) | 0.19 (47) | 0.23 (30) | 0.10 (29) | 0.21 (29) | 0.24 (33) | 0.47 (36) | 0.51 (41) | 0.90 (587) |

Observed share (entries) in ten bins of the probability of a return to state k, after the batch, one entry per state in the archive:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| C | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| C | `last` | 0.01 (32366) | 0.00 (16) | 0.00 (11) | 0.22 (9) | 0.00 (3) | 0.00 (1) | 0.14 (7) | 0.50 (4) | 0.67 (3) | 0.97 (107) |
| C | `ours` | 0.00 (32173) | 0.09 (175) | 0.12 (48) | 0.40 (30) | 0.52 (29) | 0.48 (27) | 0.53 (19) | 0.48 (21) | 0.80 (30) | 0.99 (395) |
| C | `ihmm` | 0.00 (31053) | 0.30 (40) | 0.53 (15) | 0.75 (16) | 0.75 (12) | 0.64 (11) | 0.69 (16) | 0.69 (13) | 0.90 (21) | 1.00 (409) |
| C | `oracle` | 0.00 (32845) | 0.00 (145) | 0.00 (39) | 0.04 (26) | 0.06 (16) | 0.08 (12) | 0.43 (7) | 0.08 (12) | 0.50 (12) | 0.99 (463) |
| C | `both` | 0.00 (32178) | 0.09 (184) | 0.16 (49) | 0.30 (27) | 0.60 (43) | 0.58 (26) | 0.50 (22) | 0.68 (22) | 0.74 (31) | 0.99 (381) |
| K | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| K | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| K | `last` | 0.01 (46294) | 0.02 (47) | 0.04 (27) | 0.12 (17) | 0.00 (10) | 0.11 (9) | 0.12 (8) | 0.00 (5) | 0.07 (15) | 0.68 (201) |
| K | `ours` | 0.00 (45514) | 0.06 (272) | 0.13 (112) | 0.27 (83) | 0.23 (52) | 0.50 (46) | 0.35 (54) | 0.36 (53) | 0.54 (39) | 0.95 (568) |
| K | `ihmm` | 0.00 (45263) | 0.25 (91) | 0.26 (66) | 0.31 (35) | 0.51 (45) | 0.35 (31) | 0.46 (35) | 0.49 (49) | 0.57 (37) | 0.94 (573) |
| K | `oracle` | 0.00 (45351) | 0.02 (230) | 0.01 (80) | 0.06 (52) | 0.00 (43) | 0.07 (30) | 0.04 (26) | 0.04 (24) | 0.32 (28) | 0.98 (663) |
| K | `both` | 0.00 (46107) | 0.10 (323) | 0.18 (130) | 0.23 (81) | 0.35 (60) | 0.33 (52) | 0.54 (50) | 0.57 (70) | 0.75 (63) | 0.96 (505) |
| N | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| N | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| N | `last` | 0.00 (44318) | 0.00 (41) | 0.00 (11) | 0.00 (9) | 0.00 (11) | 0.00 (6) | 0.00 (8) | 0.00 (10) | 0.00 (12) | 0.00 (44) |
| N | `ours` | 0.00 (44395) | 0.00 (88) | 0.00 (42) | 0.00 (34) | 0.00 (26) | 0.00 (19) | 0.00 (29) | 0.00 (15) | 0.00 (25) | 0.00 (70) |
| N | `ihmm` | 0.00 (44787) | 0.00 (58) | 0.00 (40) | 0.00 (34) | 0.00 (22) | 0.00 (27) | 0.00 (25) | 0.00 (17) | 0.00 (25) | 0.00 (55) |
| N | `oracle` | 0.00 (45219) | 0.00 (43) | 0.00 (20) | 0.00 (10) | 0.00 (13) | 0.00 (4) | 0.00 (7) | 0.00 (6) | 0.00 (8) | 0.00 (12) |
| N | `both` | 0.00 (46331) | 0.00 (80) | 0.00 (44) | 0.00 (33) | 0.00 (26) | 0.00 (28) | 0.00 (20) | 0.00 (14) | 0.00 (11) | 0.00 (27) |

## R4, exploratory

Everything on R4 is EXPLORATORY and never evidence for the paper's final claim: about fifteen earlier versions (v5.8, v5.15 to v5.23, v5.25, v5.26, v5.28 to v5.30) used its 1,200 rows, the form of the filter and of the jump law was developed on them, and E was chosen on them.

Mean RMSE in minutes; E: five ensembles, averaged; ratios of E: per redraw the geometric mean over the ensembles.

| cell | arm | RET, particles | RET, grid | FIRST, particles | FIRST, grid | ALL, particles | ALL, grid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R4 E (exploratory) | `reset` | 0.588 | 0.586 | 0.507 | 0.504 | 0.445 | 0.445 |
| R4 E (exploratory) | `pooled` | 0.578 | 0.577 | 0.502 | 0.498 | 0.441 | 0.438 |
| R4 E (exploratory) | `last` | 0.576 | 0.573 | 0.521 | 0.516 | 0.443 | 0.441 |
| R4 E (exploratory) | `ours` | 0.447 | 0.446 | 0.518 | 0.517 | 0.408 | 0.406 |
| R4 E (exploratory) | `ihmm` | 0.423 | 0.421 | 0.542 | 0.540 | 0.405 | 0.403 |
| R4 E (exploratory) | `oracle` | 0.390 | 0.388 | 0.506 | 0.504 | 0.391 | 0.390 |
| R4 E (exploratory) | `both` | 0.428 | 0.427 | 0.510 | 0.509 | 0.400 | 0.399 |
| R4 A (exploratory) | `reset` | 0.937 | 0.935 | 0.768 | 0.766 | 0.768 | 0.767 |
| R4 A (exploratory) | `pooled` | 0.949 | 0.948 | 0.768 | 0.771 | 0.770 | 0.768 |
| R4 A (exploratory) | `last` | 0.904 | 0.903 | 0.771 | 0.771 | 0.746 | 0.746 |
| R4 A (exploratory) | `ours` | 0.818 | 0.818 | 0.766 | 0.770 | 0.730 | 0.730 |
| R4 A (exploratory) | `ihmm` | 0.761 | 0.764 | 0.781 | 0.784 | 0.713 | 0.712 |
| R4 A (exploratory) | `oracle` | 0.682 | 0.681 | 0.766 | 0.765 | 0.693 | 0.693 |
| R4 A (exploratory) | `both` | 0.811 | 0.809 | 0.770 | 0.775 | 0.726 | 0.725 |

Particles against the grid (exploratory): all within 0.02 min.

| cell | ratio | RET | FIRST | ALL |
| --- | --- | --- | --- | --- |
| R4 E (exploratory) | `ours` / `pooled` | 0.768 [0.742, 0.794], median 0.761, 12 of 12 below 1 | 1.030 [0.969, 1.095], median 1.017, 4 of 12 below 1 | 0.914 [0.896, 0.933], median 0.917, 12 of 12 below 1 |
| R4 E (exploratory) | `ihmm` / `ours` | 0.938 [0.907, 0.970], median 0.952, 11 of 12 below 1 | 1.030 [0.968, 1.097], median 1.001, 4 of 12 below 1 | 0.988 [0.966, 1.011], median 0.987, 8 of 12 below 1 |
| R4 E (exploratory) | `ours` / `reset` | 0.755 [0.732, 0.779], median 0.749, 12 of 12 below 1 | 1.018 [0.975, 1.064], median 1.003, 6 of 12 below 1 | 0.905 [0.885, 0.925], median 0.903, 12 of 12 below 1 |
| R4 E (exploratory) | `ours` / `last` | 0.772 [0.741, 0.804], median 0.775, 12 of 12 below 1 | 0.996 [0.982, 1.011], median 1.002, 5 of 12 below 1 | 0.914 [0.893, 0.937], median 0.911, 12 of 12 below 1 |
| R4 E (exploratory) | `both` / `pooled` | 0.733 [0.706, 0.761], median 0.727, 12 of 12 below 1 | 1.015 [0.974, 1.058], median 1.002, 5 of 12 below 1 | 0.895 [0.875, 0.916], median 0.901, 12 of 12 below 1 |
| R4 E (exploratory) | `both` / `ours` | 0.955 [0.944, 0.966], median 0.951, 12 of 12 below 1 | 0.986 [0.960, 1.012], median 0.995, 6 of 12 below 1 | 0.979 [0.975, 0.984], median 0.981, 12 of 12 below 1 |
| R4 E (exploratory) | `oracle` / `ours` | 0.849 [0.805, 0.895], median 0.842, 11 of 12 below 1 | 0.980 [0.939, 1.023], median 0.993, 8 of 12 below 1 | 0.950 [0.926, 0.973], median 0.954, 11 of 12 below 1 |
| R4 A (exploratory) | `ours` / `pooled` | 0.859 [0.838, 0.880], median 0.858, 12 of 12 below 1 | 0.998 [0.976, 1.020], median 0.993, 7 of 12 below 1 | 0.948 [0.940, 0.956], median 0.951, 12 of 12 below 1 |
| R4 A (exploratory) | `ihmm` / `ours` | 0.930 [0.907, 0.954], median 0.938, 12 of 12 below 1 | 1.018 [0.981, 1.058], median 1.003, 2 of 12 below 1 | 0.977 [0.968, 0.986], median 0.979, 12 of 12 below 1 |
| R4 A (exploratory) | `ours` / `reset` | 0.871 [0.852, 0.891], median 0.872, 12 of 12 below 1 | 0.996 [0.978, 1.014], median 0.989, 8 of 12 below 1 | 0.951 [0.942, 0.959], median 0.953, 12 of 12 below 1 |
| R4 A (exploratory) | `ours` / `last` | 0.903 [0.865, 0.943], median 0.922, 11 of 12 below 1 | 0.993 [0.980, 1.006], median 0.996, 7 of 12 below 1 | 0.978 [0.957, 1.000], median 0.969, 10 of 12 below 1 |
| R4 A (exploratory) | `both` / `pooled` | 0.851 [0.833, 0.870], median 0.852, 12 of 12 below 1 | 1.001 [0.988, 1.015], median 0.997, 6 of 12 below 1 | 0.942 [0.932, 0.953], median 0.942, 12 of 12 below 1 |
| R4 A (exploratory) | `both` / `ours` | 0.991 [0.979, 1.003], median 0.992, 8 of 12 below 1 | 1.004 [0.989, 1.018], median 1.009, 5 of 12 below 1 | 0.994 [0.987, 1.001], median 0.991, 9 of 12 below 1 |
| R4 A (exploratory) | `oracle` / `ours` | 0.836 [0.806, 0.868], median 0.837, 12 of 12 below 1 | 1.001 [0.984, 1.018], median 1.008, 5 of 12 below 1 | 0.949 [0.929, 0.971], median 0.959, 12 of 12 below 1 |

| cell | arm | Brier, change or same, per true change | Brier, which regime, per true change | false return by label, first visits | false return by estimate, first visits | wrong level by estimate, returns |
| --- | --- | --- | --- | --- | --- | --- |
| R4 E (exploratory) | `reset` | 0.008 | does not say | does not say | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `pooled` | 0.009 | does not say | does not say | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `last` | 0.007 | 1.184 | 0.0 % (0 of 300) | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `ours` | 0.008 | 0.209 | 0.0 % (0 of 300) | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `ihmm` | 0.004 | 0.064 | 0.0 % (0 of 300) | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `oracle` | 0.007 | 0.012 | 0.0 % (0 of 300) | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 E (exploratory) | `both` | 0.008 | 0.202 | 0.0 % (0 of 300) | 0.0 % (0 of 300) | 0.0 % (0 of 1080) |
| R4 A (exploratory) | `reset` | 0.042 | does not say | does not say | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `pooled` | 0.039 | does not say | does not say | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `last` | 0.037 | 1.211 | 0.0 % (0 of 60) | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `ours` | 0.034 | 0.315 | 0.0 % (0 of 60) | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `ihmm` | 0.027 | 0.144 | 0.0 % (0 of 60) | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `oracle` | 0.027 | 0.052 | 0.0 % (0 of 60) | 0.0 % (0 of 60) | 0.0 % (0 of 216) |
| R4 A (exploratory) | `both` | 0.033 | 0.304 | 0.0 % (0 of 60) | 0.0 % (0 of 60) | 0.0 % (0 of 216) |

Observed share (entries) in ten bins of the forecast h_t, before the batch (exploratory):

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R4 E (exploratory) | `reset` | 0.08 (17220) | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `pooled` | 0.08 (17219) | 0.00 (1) | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `last` | 0.08 (17220) | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `ours` | 0.08 (17219) | 0.00 (1) | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `ihmm` | 0.08 (17220) | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `oracle` | 0.08 (17220) | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `both` | 0.08 (17220) | - | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `reset` | 0.08 (3426) | 0.00 (18) | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `pooled` | 0.08 (3444) | - | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `last` | 0.08 (3426) | 0.00 (18) | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `ours` | 0.08 (3435) | 0.00 (9) | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `ihmm` | 0.08 (3444) | - | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `oracle` | 0.08 (3443) | 0.00 (1) | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `both` | 0.08 (3443) | 0.00 (1) | - | - | - | - | - | - | - | - |

Observed share (entries) in ten bins of the probability of a change, after the batch (exploratory):

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R4 E (exploratory) | `reset` | 0.00 (15771) | 0.00 (34) | 0.00 (15) | 0.00 (9) | 0.00 (2) | 0.00 (4) | 0.00 (3) | 1.00 (22) | 0.97 (63) | 1.00 (1297) |
| R4 E (exploratory) | `pooled` | 0.00 (15771) | 0.00 (34) | 0.00 (13) | 0.00 (12) | 0.00 (2) | 0.00 (2) | 0.33 (3) | 0.89 (28) | 0.98 (63) | 1.00 (1292) |
| R4 E (exploratory) | `last` | 0.00 (15794) | 0.00 (23) | 0.00 (11) | 0.00 (3) | 0.00 (3) | 0.40 (5) | 1.00 (14) | 0.93 (29) | 0.97 (35) | 1.00 (1303) |
| R4 E (exploratory) | `ours` | 0.00 (15766) | 0.00 (37) | 0.00 (11) | 0.00 (14) | 0.00 (6) | 1.00 (2) | 0.60 (5) | 0.71 (7) | 0.94 (34) | 1.00 (1338) |
| R4 E (exploratory) | `ihmm` | 0.00 (15815) | 0.00 (15) | 0.00 (5) | 0.33 (6) | 1.00 (3) | - | - | 1.00 (8) | 0.97 (30) | 1.00 (1338) |
| R4 E (exploratory) | `oracle` | 0.00 (15767) | 0.00 (37) | 0.00 (13) | 0.00 (13) | 0.00 (4) | - | 0.00 (3) | 0.78 (9) | 0.75 (4) | 1.00 (1370) |
| R4 E (exploratory) | `both` | 0.00 (15766) | 0.00 (37) | 0.00 (12) | 0.00 (12) | 0.00 (7) | 1.00 (1) | 0.50 (6) | 0.75 (8) | 0.97 (34) | 1.00 (1337) |
| R4 A (exploratory) | `reset` | 0.00 (3120) | 0.00 (19) | 0.00 (13) | 1.00 (1) | 0.22 (9) | 0.29 (7) | 0.75 (4) | 0.78 (9) | 0.87 (15) | 1.00 (247) |
| R4 A (exploratory) | `pooled` | 0.00 (3125) | 0.00 (16) | 0.00 (10) | 0.50 (4) | 0.10 (10) | 0.50 (2) | 0.67 (6) | 0.73 (11) | 1.00 (11) | 1.00 (249) |
| R4 A (exploratory) | `last` | 0.00 (3131) | 0.12 (17) | 0.20 (10) | 0.12 (8) | 0.50 (4) | 0.33 (3) | 1.00 (7) | 0.75 (8) | 0.83 (6) | 1.00 (250) |
| R4 A (exploratory) | `ours` | 0.00 (3126) | 0.06 (18) | 0.00 (6) | 0.00 (6) | 0.17 (6) | 0.33 (6) | 0.71 (7) | 0.80 (5) | 0.92 (12) | 1.00 (252) |
| R4 A (exploratory) | `ihmm` | 0.00 (3145) | 0.00 (9) | 0.20 (5) | 0.00 (3) | 0.25 (4) | 0.57 (7) | 1.00 (5) | 0.67 (3) | 0.89 (9) | 1.00 (254) |
| R4 A (exploratory) | `oracle` | 0.00 (3127) | 0.00 (17) | 0.00 (4) | 0.10 (10) | 0.00 (3) | 0.25 (4) | 0.50 (4) | 0.50 (4) | 0.83 (6) | 1.00 (265) |
| R4 A (exploratory) | `both` | 0.00 (3127) | 0.06 (17) | 0.00 (3) | 0.00 (10) | 0.17 (6) | 0.20 (5) | 0.83 (6) | 0.80 (5) | 1.00 (10) | 1.00 (255) |

Observed share (entries) in ten bins of the probability of a return to state k, after the batch, one entry per state in the archive (exploratory):

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R4 E (exploratory) | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| R4 E (exploratory) | `last` | 0.01 (84408) | 0.00 (1) | - | 0.00 (1) | - | 0.00 (1) | - | 1.00 (4) | 1.00 (96) | 1.00 (157) |
| R4 E (exploratory) | `ours` | 0.00 (83487) | 0.08 (25) | 0.40 (15) | 0.78 (18) | 0.99 (92) | 1.00 (194) | 1.00 (362) | 1.00 (355) | 1.00 (60) | - |
| R4 E (exploratory) | `ihmm` | 0.00 (83557) | 0.00 (4) | 1.00 (5) | 1.00 (8) | 1.00 (20) | 1.00 (37) | 1.00 (74) | 1.00 (118) | 1.00 (334) | 1.00 (488) |
| R4 E (exploratory) | `oracle` | 0.00 (83507) | 0.00 (20) | 0.00 (11) | 0.00 (1) | 0.00 (3) | - | - | - | - | 1.00 (1080) |
| R4 E (exploratory) | `both` | 0.00 (83550) | 0.05 (20) | 0.31 (16) | 0.90 (10) | 0.94 (33) | 1.00 (250) | 1.00 (414) | 1.00 (301) | 1.00 (74) | - |
| R4 A (exploratory) | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| R4 A (exploratory) | `last` | 0.01 (17467) | 0.20 (5) | 0.00 (2) | 0.00 (2) | - | - | 1.00 (2) | 1.00 (3) | 1.00 (14) | 1.00 (32) |
| R4 A (exploratory) | `ours` | 0.00 (17194) | 0.00 (9) | 0.64 (11) | 0.80 (15) | 1.00 (16) | 1.00 (31) | 1.00 (99) | 1.00 (41) | 1.00 (7) | - |
| R4 A (exploratory) | `ihmm` | 0.00 (17189) | 0.29 (7) | 0.67 (3) | 0.75 (12) | 1.00 (6) | 1.00 (15) | 1.00 (10) | 1.00 (35) | 1.00 (62) | 1.00 (75) |
| R4 A (exploratory) | `oracle` | 0.00 (17014) | 0.00 (9) | 0.00 (1) | 0.33 (6) | - | - | 1.00 (1) | - | 1.00 (5) | 1.00 (208) |
| R4 A (exploratory) | `both` | 0.00 (17232) | 0.15 (13) | 0.62 (8) | 0.64 (11) | 1.00 (15) | 1.00 (38) | 1.00 (104) | 1.00 (37) | 1.00 (7) | - |

## The learned concentration of `ihmm`

Geometric mean of a (its prior reaches from 0.25 to 64), weighted by retrospective evidence on the sequence of closed states; a large value does not prove that the order teaches nothing: C 20.6, K 17.8, N 4.2, R4 A (exploratory) 28.1, R4 E (exploratory) 28.1.

## What may not be said

Not that recognition is new.  Nothing about approximate returns, responses, other numbers of rows or parameters, real plants, or the best possible pooled prior.  Not that `ihmm` is the published method: it is an HDP-inspired plug-in weighting inside our filter.  Not "calibrated" from a Brier score alone.  No R4 number as evidence.
