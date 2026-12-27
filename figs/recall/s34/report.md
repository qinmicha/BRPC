# v5.34: is the mixed prior (`both`) better than the present one (`ours`)?

Specification: docs/notes/v534_spec.md.  Commit 92e1783b03e2, key 04a29cad1718.  224 different streams, 18.7 processor hours.

**RECOMMENDED: switch to the mixed prior.** As geometric means over streams, `both` has a smaller error than `ours` over all batches where nothing returns and the levels are clustered (N), and one at most 5 % larger in the first two batches of exact returns, in C and in K.  This says nothing about keeping the gain over `pooled`, which is printed below.  Which law becomes the main method is the owner's decision.

| part | `both` / `ours` | limit of the upper end | ordinary runs, 95 % | median; below 1 | large runs, 95 % | word |
| --- | --- | --- | --- | --- | --- | --- |
| a | ALL in N | below 1 | 0.885 [0.858, 0.913] | 0.904; 35 of 36 | 0.876 [0.849, 0.904] | HELD |
| b | RET in C | at most 1.05 | 0.965 [0.931, 1.000] | 0.967; 31 of 48 | 0.952 [0.919, 0.986] | HELD |
| b | RET in K | at most 1.05 | 0.953 [0.921, 0.987] | 0.992; 81 of 140 | 0.973 [0.943, 1.003] | HELD |

HELD: ordinary and large runs both keep the limit.  WITHHELD: only one of them does; that counts as not held.  All parts are needed, so nothing is adjusted.  Holding (b) means "at most 5 % worse", not "as good".

## Theta, mean RMSE over the streams, box units (0 to 3)

| cell | arm | RET, ordinary | RET, large | FIRST, ordinary | FIRST, large | ALL, ordinary | ALL, large |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C | `ours` | 0.119 | 0.118 | 0.308 | 0.306 | 0.137 | 0.136 |
| C | `both` | 0.112 | 0.110 | 0.311 | 0.310 | 0.134 | 0.133 |
| C | `pooled` | 0.249 | - | 0.312 | - | 0.168 | - |
| C | `reset` | 0.314 | - | 0.308 | - | 0.186 | - |
| K | `ours` | 0.108 | 0.105 | 0.232 | 0.232 | 0.120 | 0.120 |
| K | `both` | 0.101 | 0.100 | 0.198 | 0.196 | 0.113 | 0.112 |
| K | `pooled` | 0.168 | - | 0.197 | - | 0.132 | - |
| K | `reset` | 0.254 | - | 0.235 | - | 0.160 | - |
| N | `ours` | - | - | 0.251 | 0.247 | 0.161 | 0.160 |
| N | `both` | - | - | 0.208 | 0.201 | 0.143 | 0.141 |
| N | `pooled` | - | - | 0.202 | - | 0.144 | - |
| N | `reset` | - | - | 0.265 | - | 0.169 | - |

RET: the first two batches of returns.  FIRST: of first visits, without the opening regime.  ALL: all batches.

## Beside it, no word

Ordinary runs:

| cell | ratio | RET | FIRST | ALL |
| --- | --- | --- | --- | --- |
| C | `both` / `ours` | 0.965 [0.931, 1.000], median 0.967, 31 of 48 below 1 | 1.018 [0.977, 1.060], median 0.999, 26 of 48 below 1 | 0.983 [0.969, 0.997], median 0.979, 30 of 48 below 1 |
| C | `both` / `pooled` | 0.417 [0.368, 0.473], median 0.421, 47 of 48 below 1 | 1.002 [0.986, 1.019], median 1.006, 18 of 48 below 1 | 0.792 [0.759, 0.827], median 0.813, 46 of 48 below 1 |
| C | `both` / `reset` | 0.319 [0.279, 0.364], median 0.315, 48 of 48 below 1 | 1.018 [0.976, 1.062], median 1.013, 20 of 48 below 1 | 0.714 [0.679, 0.750], median 0.712, 47 of 48 below 1 |
| C | `ours` / `pooled` | 0.433 [0.381, 0.492], median 0.438, 47 of 48 below 1 | 0.985 [0.940, 1.031], median 1.001, 24 of 48 below 1 | 0.806 [0.769, 0.844], median 0.831, 45 of 48 below 1 |
| C | `ours` / `reset` | 0.330 [0.286, 0.381], median 0.324, 48 of 48 below 1 | 1.000 [0.982, 1.019], median 1.004, 18 of 48 below 1 | 0.726 [0.690, 0.764], median 0.739, 46 of 48 below 1 |
| K | `both` / `ours` | 0.953 [0.921, 0.987], median 0.992, 81 of 140 below 1 | 0.845 [0.819, 0.872], median 0.882, 133 of 140 below 1 | 0.940 [0.929, 0.951], median 0.954, 119 of 140 below 1 |
| K | `both` / `pooled` | 0.560 [0.528, 0.594], median 0.586, 139 of 140 below 1 | 1.007 [0.999, 1.016], median 1.003, 60 of 140 below 1 | 0.846 [0.830, 0.862], median 0.864, 139 of 140 below 1 |
| K | `both` / `reset` | 0.367 [0.340, 0.396], median 0.370, 139 of 140 below 1 | 0.838 [0.808, 0.868], median 0.887, 124 of 140 below 1 | 0.695 [0.673, 0.718], median 0.709, 139 of 140 below 1 |
| K | `ours` / `pooled` | 0.587 [0.549, 0.629], median 0.622, 132 of 140 below 1 | 1.192 [1.155, 1.230], median 1.124, 11 of 140 below 1 | 0.900 [0.882, 0.919], median 0.905, 117 of 140 below 1 |
| K | `ours` / `reset` | 0.385 [0.355, 0.417], median 0.395, 138 of 140 below 1 | 0.991 [0.971, 1.012], median 0.997, 74 of 140 below 1 | 0.740 [0.717, 0.763], median 0.766, 137 of 140 below 1 |
| N | `both` / `ours` | - | 0.819 [0.786, 0.855], median 0.851, 36 of 36 below 1 | 0.885 [0.858, 0.913], median 0.904, 35 of 36 below 1 |
| N | `both` / `pooled` | - | 1.027 [1.006, 1.048], median 1.027, 8 of 36 below 1 | 0.989 [0.974, 1.005], median 1.001, 18 of 36 below 1 |
| N | `both` / `reset` | - | 0.780 [0.735, 0.828], median 0.814, 34 of 36 below 1 | 0.844 [0.810, 0.878], median 0.864, 36 of 36 below 1 |
| N | `ours` / `pooled` | - | 1.253 [1.194, 1.315], median 1.188, 1 of 36 below 1 | 1.118 [1.080, 1.156], median 1.090, 1 of 36 below 1 |
| N | `ours` / `reset` | - | 0.952 [0.918, 0.987], median 0.973, 27 of 36 below 1 | 0.953 [0.933, 0.974], median 0.966, 30 of 36 below 1 |

Large runs:

| cell | ratio | RET | FIRST | ALL |
| --- | --- | --- | --- | --- |
| C | `both` / `ours` | 0.952 [0.919, 0.986], median 0.960, 33 of 48 below 1 | 1.019 [0.975, 1.064], median 0.999, 25 of 48 below 1 | 0.981 [0.967, 0.995], median 0.970, 33 of 48 below 1 |
| K | `both` / `ours` | 0.973 [0.943, 1.003], median 1.011, 65 of 140 below 1 | 0.835 [0.807, 0.864], median 0.882, 128 of 140 below 1 | 0.938 [0.926, 0.949], median 0.954, 115 of 140 below 1 |
| N | `both` / `ours` | - | 0.806 [0.772, 0.841], median 0.824, 36 of 36 below 1 | 0.876 [0.849, 0.904], median 0.909, 36 of 36 below 1 |

## Probabilities, ordinary runs

| cell | arm | Brier, change or same, per true change | Brier, which regime, per true change | false return by label, first visits | false return by estimate, first visits | wrong level by estimate, returns |
| --- | --- | --- | --- | --- | --- | --- |
| C | `ours` | 0.155 | 0.363 | 0.0 % (0 of 384) | 0.0 % (0 of 384) | 0.0 % (0 of 960) |
| C | `both` | 0.160 | 0.379 | 0.0 % (0 of 384) | 0.0 % (0 of 384) | 0.0 % (0 of 960) |
| C | `pooled` | 0.141 | does not say | does not say | 0.0 % (0 of 384) | 0.0 % (0 of 960) |
| C | `reset` | 0.149 | does not say | does not say | 0.0 % (0 of 384) | 0.0 % (0 of 960) |
| K | `ours` | 0.251 | 0.642 | 5.4 % (61 of 1120) | 2.2 % (25 of 1120) | 1.2 % (33 of 2800) |
| K | `both` | 0.263 | 0.658 | 3.2 % (36 of 1120) | 1.9 % (21 of 1120) | 1.0 % (27 of 2800) |
| K | `pooled` | 0.245 | does not say | does not say | 1.4 % (16 of 1120) | 0.9 % (26 of 2800) |
| K | `reset` | 0.251 | does not say | does not say | 1.4 % (16 of 1120) | 0.9 % (26 of 2800) |
| N | `ours` | 0.271 | 0.912 | 18.9 % (191 of 1008) | 6.0 % (60 of 1008) | - |
| N | `both` | 0.261 | 0.704 | 10.5 % (106 of 1008) | 4.7 % (47 of 1008) | - |
| N | `pooled` | 0.267 | does not say | does not say | 2.1 % (21 of 1008) | - |
| N | `reset` | 0.271 | does not say | does not say | 2.4 % (24 of 1008) | - |

Observed share (entries) in ten bins of the forecast h_t, before the batch:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `ours` | 0.10 (7131) | 0.09 (7173) | - | - | - | - | - | - | - | - |
| C | `both` | 0.10 (6837) | 0.09 (7467) | - | - | - | - | - | - | - | - |
| C | `pooled` | 0.10 (8687) | 0.09 (5617) | - | - | - | - | - | - | - | - |
| C | `reset` | 0.10 (8424) | 0.09 (5880) | - | - | - | - | - | - | - | - |
| K | `ours` | 0.10 (21338) | 0.09 (20242) | 0.09 (140) | - | - | - | - | - | - | - |
| K | `both` | 0.10 (20179) | 0.09 (21341) | 0.09 (200) | - | - | - | - | - | - | - |
| K | `pooled` | 0.10 (23234) | 0.09 (18460) | 0.04 (26) | - | - | - | - | - | - | - |
| K | `reset` | 0.10 (28653) | 0.09 (13058) | 0.11 (9) | - | - | - | - | - | - | - |
| N | `ours` | 0.09 (6684) | 0.09 (4044) | - | - | - | - | - | - | - | - |
| N | `both` | 0.09 (5701) | 0.09 (5027) | - | - | - | - | - | - | - | - |
| N | `pooled` | 0.09 (6045) | 0.09 (4683) | - | - | - | - | - | - | - | - |
| N | `reset` | 0.09 (7313) | 0.09 (3415) | - | - | - | - | - | - | - | - |

Observed share (entries) in ten bins of the probability of a change, after the batch:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `ours` | 0.00 (12089) | 0.00 (347) | 0.03 (135) | 0.02 (88) | 0.04 (70) | 0.00 (46) | 0.03 (35) | 0.02 (43) | 0.10 (39) | 0.94 (1412) |
| C | `both` | 0.00 (12039) | 0.01 (369) | 0.01 (157) | 0.03 (102) | 0.00 (57) | 0.05 (42) | 0.00 (40) | 0.03 (35) | 0.12 (51) | 0.94 (1412) |
| C | `pooled` | 0.00 (12501) | 0.05 (126) | 0.04 (47) | 0.06 (49) | 0.05 (40) | 0.11 (27) | 0.06 (32) | 0.00 (32) | 0.12 (32) | 0.93 (1418) |
| C | `reset` | 0.00 (12531) | 0.03 (116) | 0.04 (45) | 0.05 (37) | 0.07 (27) | 0.05 (22) | 0.14 (21) | 0.03 (36) | 0.10 (48) | 0.92 (1421) |
| K | `ours` | 0.01 (35067) | 0.04 (1225) | 0.07 (497) | 0.10 (305) | 0.12 (220) | 0.16 (218) | 0.23 (157) | 0.30 (165) | 0.50 (183) | 0.91 (3683) |
| K | `both` | 0.00 (34442) | 0.03 (1445) | 0.05 (569) | 0.07 (363) | 0.11 (258) | 0.15 (201) | 0.17 (201) | 0.26 (205) | 0.36 (192) | 0.90 (3844) |
| K | `pooled` | 0.01 (35973) | 0.08 (642) | 0.12 (330) | 0.16 (218) | 0.17 (180) | 0.23 (151) | 0.25 (152) | 0.35 (159) | 0.37 (199) | 0.90 (3716) |
| K | `reset` | 0.01 (37083) | 0.22 (322) | 0.23 (197) | 0.26 (148) | 0.42 (117) | 0.39 (119) | 0.37 (116) | 0.54 (121) | 0.57 (185) | 0.92 (3312) |
| N | `ours` | 0.01 (9396) | 0.09 (125) | 0.15 (59) | 0.16 (50) | 0.22 (51) | 0.28 (39) | 0.46 (48) | 0.54 (46) | 0.51 (67) | 0.91 (847) |
| N | `both` | 0.01 (9229) | 0.05 (168) | 0.14 (83) | 0.09 (55) | 0.13 (63) | 0.22 (41) | 0.28 (46) | 0.35 (43) | 0.48 (58) | 0.90 (942) |
| N | `pooled` | 0.01 (9219) | 0.05 (164) | 0.13 (92) | 0.08 (59) | 0.24 (50) | 0.14 (35) | 0.34 (44) | 0.23 (40) | 0.35 (60) | 0.89 (965) |
| N | `reset` | 0.01 (9488) | 0.18 (88) | 0.20 (44) | 0.24 (50) | 0.27 (45) | 0.39 (36) | 0.46 (35) | 0.44 (43) | 0.48 (60) | 0.92 (839) |

Observed share (entries) in ten bins of the probability of a return to state k, after the batch, one entry per state in the archive:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C | `ours` | 0.00 (62065) | 0.06 (308) | 0.17 (138) | 0.28 (89) | 0.44 (59) | 0.49 (43) | 0.64 (44) | 0.62 (50) | 0.74 (39) | 0.98 (817) |
| C | `both` | 0.00 (62108) | 0.09 (327) | 0.19 (124) | 0.29 (93) | 0.33 (52) | 0.55 (53) | 0.58 (59) | 0.74 (34) | 0.69 (51) | 0.97 (807) |
| C | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| C | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| K | `ours` | 0.00 (178369) | 0.07 (1132) | 0.17 (509) | 0.23 (308) | 0.31 (238) | 0.36 (233) | 0.42 (164) | 0.59 (179) | 0.64 (217) | 0.91 (2232) |
| K | `both` | 0.00 (179336) | 0.09 (1245) | 0.18 (531) | 0.27 (329) | 0.35 (298) | 0.47 (242) | 0.53 (198) | 0.60 (176) | 0.72 (272) | 0.93 (1970) |
| K | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| K | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| N | `ours` | 0.00 (69471) | 0.00 (110) | 0.00 (54) | 0.00 (62) | 0.00 (28) | 0.00 (34) | 0.00 (33) | 0.00 (34) | 0.00 (47) | 0.00 (115) |
| N | `both` | 0.00 (73123) | 0.00 (114) | 0.00 (55) | 0.00 (45) | 0.00 (32) | 0.00 (36) | 0.00 (30) | 0.00 (18) | 0.00 (32) | 0.00 (52) |
| N | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| N | `reset` | does not say | - | - | - | - | - | - | - | - | - |

## What stays untested

Masked regimes (v5.33), approximate returns, plants, responses, other numbers of rows or parameters, other weights than 1/4, 1/4, 1/2.  Not that recognition or mixing is new.
