**ALL 5 CLAIMS HOLD: (1) where products are alike and nothing returns POP's RMSE is at least 7 % below SW's, its interval below 1, in every cell; (2) where products are spread a loss above 3 % against SW is excluded on the mean; (3) where alike products return a loss above 2 % against SW is excluded on the mean, and POP is better on the mean than `mix learned`, which takes 2 to 5 times less processor time; (4) where products are alike and nothing returns a loss above 3 % against `mix learned`, which takes 2 to 5 times less processor time, is excluded on the mean; (5) where products form two groups a loss above 5 % against SW is excluded in every cell.**

**KILL RULES.  K2, claim 1 fails in both A and B: no.  K3, a loss above 3 % (spread products) or 5 % (two groups) against SW is not excluded on the mean, or is shown in a cell: no.**

**HARM on ALL: against SW and `mix learned` POP IS WORSE at 1 of 32 places: Bu0 / SW 1.01 (better at 18, undecided at 13); against BRPC and BRPC-pool NO HARM IS SHOWN at any of 25 places (better at 23, undecided at 2).  Single intervals, not adjusted for their number.**

# v5.46: does a population of thetas, learned on the way, help the switching filter with new products?

Specification: docs/notes/v546_spec.md.  Commit 7e6b10b84cee, key 957b87927b14.  15.4 processor hours of test jobs.  A, B: v5.43's families; D: v5.45's queue, theta its projection.  Below 1 favours POP.

## RMSE of theta on ALL

| cell | what | streams | POP / `SW` | POP / `mix learned` | POP / `BRPC` | POP / `BRPC-pool` |
| --- | --- | --- | --- | --- | --- | --- |
| Ac0 | products alike, 0/14 returns | 20 | 0.882 [0.847, 0.918] BETTER | 0.992 [0.962, 1.024] UNDECIDED | 0.954 [0.885, 1.028] UNDECIDED | 0.979 [0.928, 1.032] UNDECIDED |
| Bc0 | products alike, 0/14 returns | 20 | 0.888 [0.860, 0.918] BETTER | 0.980 [0.957, 1.004] UNDECIDED | 0.928 [0.893, 0.964] BETTER | 0.954 [0.923, 0.985] BETTER |
| Dc0 | products alike, 0/14 returns | 20 | 0.729 [0.684, 0.777] BETTER | 0.929 [0.893, 0.965] BETTER | 0.896 [0.851, 0.943] BETTER | 0.899 [0.856, 0.945] BETTER |
| Ac10 | products alike, 10/14 returns | 20 | 0.858 [0.807, 0.913] BETTER | 0.959 [0.924, 0.996] BETTER | 0.922 [0.861, 0.987] BETTER | 0.927 [0.864, 0.994] BETTER |
| Bc10 | products alike, 10/14 returns | 20 | 0.928 [0.891, 0.967] BETTER | 0.893 [0.858, 0.930] BETTER | 0.777 [0.731, 0.826] BETTER | 0.828 [0.794, 0.865] BETTER |
| Dc10 | products alike, 10/14 returns | 20 | 0.853 [0.788, 0.924] BETTER | 0.908 [0.879, 0.938] BETTER | 0.692 [0.625, 0.766] BETTER | 0.700 [0.632, 0.776] BETTER |
| Au0 | products anywhere, 0/14 returns | 20 | 1.003 [0.995, 1.011] UNDECIDED | 0.921 [0.906, 0.938] BETTER | 0.938 [0.916, 0.960] BETTER | 0.942 [0.914, 0.970] BETTER |
| Bu0 | products anywhere, 0/14 returns | 20 | 1.012 [1.004, 1.019] WORSE | 0.949 [0.936, 0.961] BETTER | 0.892 [0.863, 0.922] BETTER | 0.867 [0.844, 0.892] BETTER |
| Du0 | products anywhere, 0/14 returns | 20 | 1.008 [0.988, 1.027] UNDECIDED | 1.008 [0.955, 1.065] UNDECIDED | 0.668 [0.599, 0.746] BETTER | 0.636 [0.579, 0.700] BETTER |
| Au10 | products anywhere, 10/14 returns | 20 | 1.014 [0.991, 1.038] UNDECIDED | 0.901 [0.873, 0.930] BETTER | 0.701 [0.669, 0.736] BETTER | not run |
| Bu10 | products anywhere, 10/14 returns | 20 | 1.004 [0.983, 1.025] UNDECIDED | 0.924 [0.884, 0.966] BETTER | 0.557 [0.518, 0.599] BETTER | not run |
| Du10 | products anywhere, 10/14 returns | 20 | 0.990 [0.957, 1.025] UNDECIDED | 1.037 [0.931, 1.154] UNDECIDED | 0.316 [0.262, 0.381] BETTER | not run |
| Ah0 | two groups of products, 0/14 returns | 20 | 0.914 [0.882, 0.948] BETTER | 0.984 [0.939, 1.031] UNDECIDED | 0.604 [0.546, 0.669] BETTER | 0.671 [0.612, 0.736] BETTER |
| Bh0 | two groups of products, 0/14 returns | 20 | 0.900 [0.872, 0.929] BETTER | 0.974 [0.945, 1.004] UNDECIDED | 0.714 [0.675, 0.755] BETTER | 0.795 [0.757, 0.835] BETTER |
| Am0 | alike, but the group changes half way; no claim, 0/14 returns | 12 | 0.896 [0.849, 0.945] BETTER | 1.048 [0.956, 1.149] UNDECIDED | not run | not run |
| Bm0 | alike, but the group changes half way; no claim, 0/14 returns | 12 | 0.896 [0.866, 0.928] BETTER | 1.011 [0.967, 1.056] UNDECIDED | not run | not run |

| cell | `SW` | `POP` | `mix learned` | `BRPC` | `BRPC-pool` |
| --- | --- | --- | --- | --- | --- |
| Ac0 | 0.215 | 0.189 | 0.191 | 0.200 | 0.193 |
| Bc0 | 0.166 | 0.148 | 0.151 | 0.160 | 0.155 |
| Dc0 | 0.081 | 0.059 | 0.064 | 0.065 | 0.065 |
| Ac10 | 0.207 | 0.176 | 0.183 | 0.190 | 0.189 |
| Bc10 | 0.139 | 0.130 | 0.145 | 0.166 | 0.156 |
| Dc10 | 0.052 | 0.044 | 0.048 | 0.062 | 0.062 |
| Au0 | 0.499 | 0.500 | 0.543 | 0.533 | 0.530 |
| Bu0 | 0.289 | 0.292 | 0.308 | 0.327 | 0.336 |
| Du0 | 0.123 | 0.123 | 0.123 | 0.184 | 0.193 |
| Au10 | 0.381 | 0.387 | 0.431 | 0.546 | - |
| Bu10 | 0.170 | 0.171 | 0.185 | 0.304 | - |
| Du10 | 0.065 | 0.064 | 0.063 | 0.190 | - |
| Ah0 | 0.283 | 0.259 | 0.264 | 0.443 | 0.398 |
| Bh0 | 0.201 | 0.181 | 0.186 | 0.255 | 0.229 |
| Am0 | 0.285 | 0.252 | 0.243 | - | - |
| Bm0 | 0.189 | 0.169 | 0.168 | - | - |

The means that claims 2, 3, 4 and K3 ask for: families weighted equally, a stream's mean over the cells of its family as one value.  A mean can hide a loss in one cell; see the table above and the harm line.

| claim | cells | POP / rival |
| --- | --- | --- |
| 2 | Au0, Bu0, Du0, Au10, Bu10, Du10 | `SW` 1.005 [0.997, 1.013] UNDECIDED |
| 3 | Ac10, Bc10, Dc10 | `SW` 0.879 [0.849, 0.910] BETTER |
| 3 | Ac10, Bc10, Dc10 | `mix learned` 0.920 [0.901, 0.939] BETTER |
| 4 | Ac0, Bc0, Dc0 | `mix learned` 0.967 [0.950, 0.984] BETTER |
| 5 | Ah0, Bh0 | `SW` 0.907 [0.887, 0.928] BETTER |

## The other scores

RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  No claim.

| cell | score | POP / `SW` | POP / `mix learned` | POP / `BRPC` | POP / `BRPC-pool` |
| --- | --- | --- | --- | --- | --- |
| Ac0 | FIRST | 0.924 [0.876, 0.975] BETTER | 0.955 [0.923, 0.988] BETTER | 0.975 [0.901, 1.055] UNDECIDED | 0.986 [0.927, 1.049] UNDECIDED |
| Bc0 | FIRST | 0.885 [0.838, 0.934] BETTER | 0.953 [0.923, 0.985] BETTER | 0.932 [0.885, 0.981] BETTER | 0.959 [0.920, 1.000] UNDECIDED |
| Dc0 | FIRST | 0.696 [0.645, 0.751] BETTER | 0.931 [0.890, 0.974] BETTER | 1.025 [0.950, 1.106] UNDECIDED | 1.036 [0.961, 1.118] UNDECIDED |
| Ac10 | RET | 0.892 [0.825, 0.964] BETTER | 0.838 [0.790, 0.890] BETTER | 0.945 [0.875, 1.022] UNDECIDED | 0.952 [0.881, 1.028] UNDECIDED |
| Ac10 | LATE | 0.791 [0.695, 0.902] BETTER | 0.885 [0.826, 0.948] BETTER | 0.882 [0.775, 1.003] UNDECIDED | 0.886 [0.779, 1.008] UNDECIDED |
| Ac10 | FIRST | 0.875 [0.819, 0.936] BETTER | 1.017 [0.933, 1.108] UNDECIDED | 0.966 [0.872, 1.070] UNDECIDED | 0.964 [0.866, 1.073] UNDECIDED |
| Bc10 | RET | 0.982 [0.950, 1.014] UNDECIDED | 0.764 [0.703, 0.830] BETTER | 0.630 [0.566, 0.701] BETTER | 0.685 [0.636, 0.738] BETTER |
| Bc10 | LATE | 0.925 [0.884, 0.968] BETTER | 0.820 [0.766, 0.877] BETTER | 0.680 [0.614, 0.753] BETTER | 0.722 [0.660, 0.790] BETTER |
| Bc10 | FIRST | 0.866 [0.793, 0.945] BETTER | 0.963 [0.915, 1.014] UNDECIDED | 0.945 [0.886, 1.009] UNDECIDED | 0.981 [0.931, 1.034] UNDECIDED |
| Dc10 | RET | 0.989 [0.963, 1.016] UNDECIDED | 0.801 [0.747, 0.860] BETTER | 0.457 [0.380, 0.550] BETTER | 0.456 [0.378, 0.549] BETTER |
| Dc10 | LATE | 0.943 [0.834, 1.066] UNDECIDED | 0.825 [0.730, 0.932] BETTER | 0.479 [0.409, 0.561] BETTER | 0.496 [0.424, 0.580] BETTER |
| Dc10 | FIRST | 0.799 [0.731, 0.875] BETTER | 0.992 [0.931, 1.057] UNDECIDED | 1.110 [0.960, 1.283] UNDECIDED | 1.118 [0.968, 1.291] UNDECIDED |
| Au0 | FIRST | 1.006 [1.000, 1.012] WORSE | 0.962 [0.954, 0.971] BETTER | 0.960 [0.936, 0.985] BETTER | 0.973 [0.951, 0.996] BETTER |
| Bu0 | FIRST | 1.014 [1.004, 1.025] WORSE | 0.961 [0.947, 0.976] BETTER | 0.934 [0.903, 0.966] BETTER | 0.914 [0.890, 0.940] BETTER |
| Du0 | FIRST | 1.015 [0.989, 1.041] UNDECIDED | 1.010 [0.959, 1.064] UNDECIDED | 0.657 [0.581, 0.742] BETTER | 0.621 [0.557, 0.694] BETTER |
| Au10 | RET | 1.017 [0.987, 1.048] UNDECIDED | 0.876 [0.838, 0.916] BETTER | 0.660 [0.612, 0.712] BETTER | not run |
| Au10 | LATE | 1.077 [1.012, 1.146] WORSE | 0.770 [0.690, 0.858] BETTER | 0.370 [0.316, 0.432] BETTER | not run |
| Au10 | FIRST | 1.005 [0.985, 1.026] UNDECIDED | 0.990 [0.972, 1.008] UNDECIDED | 1.043 [1.005, 1.082] WORSE | not run |
| Bu10 | RET | 1.002 [0.976, 1.029] UNDECIDED | 0.764 [0.683, 0.853] BETTER | 0.226 [0.180, 0.284] BETTER | not run |
| Bu10 | LATE | 1.018 [0.989, 1.047] UNDECIDED | 0.864 [0.798, 0.935] BETTER | 0.396 [0.352, 0.445] BETTER | not run |
| Bu10 | FIRST | 0.996 [0.966, 1.026] UNDECIDED | 0.970 [0.938, 1.003] UNDECIDED | 0.906 [0.829, 0.990] BETTER | not run |
| Du10 | RET | 0.977 [0.941, 1.014] UNDECIDED | 0.833 [0.654, 1.062] UNDECIDED | 0.071 [0.053, 0.096] BETTER | not run |
| Du10 | LATE | 0.979 [0.946, 1.013] UNDECIDED | 0.891 [0.696, 1.140] UNDECIDED | 0.395 [0.283, 0.552] BETTER | not run |
| Du10 | FIRST | 1.042 [0.996, 1.090] UNDECIDED | 1.051 [0.982, 1.125] UNDECIDED | 0.551 [0.414, 0.734] BETTER | not run |
| Ah0 | FIRST | 0.953 [0.924, 0.982] BETTER | 0.977 [0.947, 1.007] UNDECIDED | 0.673 [0.619, 0.732] BETTER | 0.701 [0.645, 0.763] BETTER |
| Bh0 | FIRST | 0.898 [0.859, 0.940] BETTER | 0.978 [0.941, 1.016] UNDECIDED | 0.654 [0.610, 0.701] BETTER | 0.723 [0.679, 0.769] BETTER |
| Am0 | FIRST | 0.901 [0.838, 0.970] BETTER | 0.993 [0.938, 1.052] UNDECIDED | not run | not run |
| Bm0 | FIRST | 0.873 [0.824, 0.926] BETTER | 0.996 [0.961, 1.031] UNDECIDED | not run | not run |

## Does the learned share matter?

A reading without a claim: the first run of POP over the one run of `POP half`, POP with the chance of a population-born label fixed at 1/2, on ALL.

| cell | POP / `POP half` |
| --- | --- |
| Ac0 | 0.987 [0.967, 1.008] UNDECIDED |
| Bc0 | 0.987 [0.980, 0.995] BETTER |
| Dc0 | 0.945 [0.917, 0.974] BETTER |
| Au0 | 1.007 [0.999, 1.014] UNDECIDED |
| Bu0 | 0.991 [0.986, 0.996] BETTER |
| Du0 | 1.000 [0.990, 1.010] UNDECIDED |
| Ah0 | 0.974 [0.958, 0.991] BETTER |
| Bh0 | 0.984 [0.976, 0.993] BETTER |

## Where the gain comes from

Mean squared error of new products in each batch of a visit, POP / SW; how many of them got the label of another product; how many returns found theirs.  Evidence: log density of the whole stream, POP - SW, in nats.  log(1 + labels) is the most that exact filters let POP lose; both filters here are particle filters with clouds of their own, so it is a diagnostic, not a guarantee.

| cell | batch 1 to 8 of a visit | merged: SW, POP | found: SW, POP | labels: SW, POP | true | evidence, mean (least) | streams that lose more than log(1 + labels) | chance of a T-born label at the end | effective number of histories in POP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | 0.84 0.82 0.71 0.69 0.64 0.68 0.62 0.52 | 0.90, 0.75 | - | 3.38, 6.85 | 15 | 11.5 (3.8) | 0 | 0.83 | 25 |
| Bc0 | 0.80 0.75 0.78 0.77 0.75 0.72 0.75 0.73 | 0.72, 0.53 | - | 5.73, 10.07 | 15 | 27.3 (10.0) | 0 | 0.90 | 30 |
| Dc0 | 0.45 0.63 0.45 0.85 0.70 0.75 0.97 0.36 | 0.06, 0.04 | - | 15.07, 16.18 | 15 | 39.4 (32.9) | 0 | 0.94 | 12 |
| Ac10 | 0.80 0.71 0.60 0.61 0.58 0.73 0.60 0.52 | 0.75, 0.65 | 0.77, 0.75 | 2.98, 3.76 | 5 | 8.9 (2.0) | 0 | 0.75 | 32 |
| Bc10 | 0.71 0.68 0.78 0.86 0.81 0.82 0.85 0.81 | 0.62, 0.49 | 0.89, 0.83 | 3.26, 4.19 | 5 | 11.5 (1.9) | 0 | 0.80 | 33 |
| Dc10 | 0.52 0.78 0.69 0.96 0.95 0.68 0.95 1.00 | 0.09, 0.07 | 0.99, 0.96 | 5.27, 5.62 | 5 | 8.8 (6.6) | 0 | 0.83 | 16 |
| Au0 | 1.01 1.01 1.02 1.00 0.98 0.99 0.97 0.98 | 0.12, 0.14 | - | 17.02, 17.28 | 15 | 1.0 (-3.6) | 2 | 0.34 | 43 |
| Bu0 | 1.02 1.04 1.01 1.02 1.04 1.02 0.99 0.99 | 0.02, 0.03 | - | 15.30, 15.42 | 15 | -0.4 (-3.2) | 2 | 0.24 | 25 |
| Du0 | 1.01 1.00 1.00 1.11 0.84 1.05 1.07 0.89 | 0.00, 0.00 | - | 15.78, 15.84 | 15 | -0.1 (-1.8) | 0 | 0.32 | 38 |
| Au10 | 1.03 1.00 1.02 1.03 1.05 1.00 1.01 0.99 | 0.12, 0.07 | 0.98, 0.99 | 5.51, 5.56 | 5 | -1.0 (-6.1) | 7 | 0.37 | 23 |
| Bu10 | 1.00 0.99 1.06 1.02 1.08 1.07 1.07 1.10 | 0.01, 0.02 | 1.00, 1.00 | 5.04, 5.07 | 5 | -0.3 (-2.3) | 3 | 0.34 | 11 |
| Du10 | 1.04 0.93 1.01 0.96 0.29 1.28 1.09 1.12 | 0.00, 0.00 | 0.98, 0.97 | 5.70, 5.76 | 5 | -0.0 (-1.8) | 0 | 0.40 | 17 |
| Ah0 | 0.95 0.87 0.81 0.80 0.70 0.62 0.61 0.62 | 0.78, 0.64 | - | 5.23, 7.95 | 15 | 11.0 (2.9) | 0 | 0.84 | 23 |
| Bh0 | 0.80 0.78 0.77 0.78 0.83 0.84 0.77 0.77 | 0.48, 0.32 | - | 9.00, 12.48 | 15 | 27.9 (8.4) | 0 | 0.90 | 23 |
| Am0 | 0.80 0.77 0.80 0.74 0.77 0.73 0.56 0.54 | 0.81, 0.73 | - | 5.07, 7.26 | 15 | 9.5 (3.6) | 0 | 0.83 | 18 |
| Bm0 | 0.77 0.76 0.88 0.82 0.80 0.80 0.79 0.80 | 0.60, 0.46 | - | 7.49, 10.44 | 15 | 19.5 (9.0) | 0 | 0.85 | 27 |

## The streams, BRPC's configurations, the times

"Tuned" means tuned within the list.  BRPC-pool has BRPC's configuration.  Uniform thetas (u) are drawn on 0.2 to 2.8 of the box 0 to 3; in every cell a theta is drawn again if its largest coordinate distance to an earlier one is below 0.15, or, in A and B, if it is not identified.  So the spread that came out is not the nominal 0.15 of the c, h and m cells: the sd of a stream's products in a coordinate, within their group.

| cell | sd within a group, mean (smallest to largest) | of the queue's products themselves | products in the smaller group, by stream |
| --- | --- | --- | --- |
| Ac0 | 0.158 (0.142 to 0.176) | - | - |
| Bc0 | 0.158 (0.138 to 0.177) | - | - |
| Dc0 | 0.183 (0.163 to 0.209) | 0.184 | - |
| Ac10 | 0.151 (0.109 to 0.232) | - | - |
| Bc10 | 0.152 (0.117 to 0.199) | - | - |
| Dc10 | 0.161 (0.099 to 0.218) | 0.162 | - |
| Au0 | 0.721 (0.641 to 0.789) | - | - |
| Bu0 | 0.758 (0.664 to 0.818) | - | - |
| Du0 | 0.749 (0.645 to 0.868) | 0.750 | - |
| Au10 | 0.742 (0.512 to 0.920) | - | - |
| Bu10 | 0.742 (0.588 to 0.838) | - | - |
| Du10 | 0.752 (0.535 to 0.901) | 0.743 | - |
| Ah0 | 0.154 (0.140 to 0.177) | - | 7 5 7 5 3 0 7 4 7 4 4 5 0 5 5 6 6 7 4 4 |
| Bh0 | 0.159 (0.143 to 0.176) | - | 5 5 7 7 7 5 6 7 5 7 7 7 6 7 7 7 7 4 6 5 |
| Am0 | 0.154 (0.141 to 0.165) | - | 7 7 7 7 7 7 7 7 7 7 7 7 |
| Bm0 | 0.153 (0.136 to 0.170) | - | 7 7 7 7 7 7 7 7 7 7 7 7 |

| cell | residual variance, mean (smallest to largest); 0.04 is told | the simulator's share | BRPC's configuration | chosen | inside the list? | mass outside the box: BRPC, BRPC-pool | processor seconds: SW, POP, mix learned, BRPC, BRPC-pool | time of POP / `mix learned` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | 0.117 (0.081 to 0.176) | 0.65 | B-BRPC-F 16384 h 0.005 noise 0.5 motion 0.04, normalised and clipped | here | NOT INSIDE: hazard 0.005: the lower neighbour did not run; sigma 0.5: the lower neighbour did not run; sigma 0.5: the higher neighbour did not run; motion 0.04: the lower neighbour did not run; motion 0.04: the higher neighbour did not run | 0.010, 0.008 | 38, 31, 8, 18, 18 | 4.0 |
| Bc0 | 0.123 (0.080 to 0.256) | 0.65 | B-BRPC-F 16384 h 0.02 noise running, normalised and clipped | here | inside | 0.015, 0.012 | 36, 27, 7, 15, 15 | 4.2 |
| Dc0 | 0.047 (0.013 to 0.145) | 0.10 | B-BRPC-F 16384 h 0.01 noise 0.3 motion 0.16, normalised and clipped | here | NOT INSIDE: hazard 0.01: the lower neighbour did not run; sigma 0.3: the lower neighbour did not run; motion 0.16: the lower neighbour did not run; motion 0.16: the higher neighbour did not run | 0.019, 0.019 | 35, 26, 13, 18, 18 | 2.0 |
| Ac10 | 0.117 (0.081 to 0.176) | 0.65 | B-BRPC-F 16384 h 0.005 noise 0.7, normalised and clipped | here | NOT INSIDE: hazard 0.005: the lower neighbour did not run; sigma 0.7: the lower neighbour did not run; sigma 0.7: the higher neighbour did not run; motion 0.08: the lower neighbour did not run; motion 0.08: the higher neighbour did not run | 0.029, 0.028 | 35, 32, 8, 18, 19 | 4.1 |
| Bc10 | 0.124 (0.081 to 0.238) | 0.66 | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | here | inside | 0.015, 0.011 | 36, 33, 7, 15, 15 | 5.0 |
| Dc10 | 0.045 (0.014 to 0.117) | 0.10 | B-BRPC-F 16384 h 0.05 noise 0.5 motion 0.16, normalised and clipped | here | inside | 0.014, 0.013 | 38, 34, 11, 18, 18 | 3.0 |
| Au0 | 0.117 (0.065 to 0.188) | 0.65 | B-BRPC-F 16384 h 0.05 noise 0.35 motion 0.04, normalised and clipped | v5.43, A0, 10 batches a regime | inside | 0.058, 0.042 | 12, 13, 10, 15, 15 | 1.4 |
| Bu0 | 0.124 (0.071 to 0.371) | 0.65 | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | v5.42, S0, 10 batches a regime | inside | 0.070, 0.058 | 10, 9, 7, 11, 11 | 1.3 |
| Du0 | 0.059 (0.011 to 0.192) | 0.13 | B-BRPC-F 16384 h 0.01 noise 0.3 motion 0.16, normalised and clipped | Dc0, not tuned for this cell | NOT INSIDE: hazard 0.01: the lower neighbour did not run; sigma 0.3: the lower neighbour did not run; motion 0.16: the lower neighbour did not run; motion 0.16: the higher neighbour did not run | 0.061, 0.060 | 25, 14, 9, 16, 15 | 1.6 |
| Au10 | 0.117 (0.065 to 0.179) | 0.64 | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped | v5.43, A10, 10 batches a regime | inside | 0.113, - | 15, 16, 9, 15, - | 1.8 |
| Bu10 | 0.120 (0.072 to 0.298) | 0.64 | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | v5.42, S10, 10 batches a regime | inside | 0.059, - | 14, 11, 7, 11, - | 1.7 |
| Du10 | 0.059 (0.012 to 0.149) | 0.12 | B-BRPC-F 16384 h 0.05 noise 0.5 motion 0.16, normalised and clipped | Dc10, not tuned for this cell | inside | 0.063, - | 34, 23, 9, 16, - | 2.5 |
| Ah0 | 0.117 (0.077 to 0.178) | 0.65 | B-BRPC-F 16384 h 0.005 noise 0.5 motion 0.04, normalised and clipped | Ac0, not tuned for this cell | NOT INSIDE: hazard 0.005: the lower neighbour did not run; sigma 0.5: the lower neighbour did not run; sigma 0.5: the higher neighbour did not run; motion 0.04: the lower neighbour did not run; motion 0.04: the higher neighbour did not run | 0.059, 0.039 | 26, 23, 8, 16, 16 | 2.7 |
| Bh0 | 0.128 (0.069 to 0.452) | 0.64 | B-BRPC-F 16384 h 0.02 noise running, normalised and clipped | Bc0, not tuned for this cell | inside | 0.023, 0.012 | 21, 17, 7, 12, 13 | 2.3 |
| Am0 | 0.121 (0.078 to 0.192) | 0.66 | not run | - | - | - | 28, 25, 8, -, - | 3.3 |
| Bm0 | 0.121 (0.078 to 0.395) | 0.64 | not run | - | - | - | 22, 19, 6, -, - | 2.9 |

Numerical breakdowns of BRPC, theta held at its last valid value: none.

## What may not be said

A population that is a new model: it is a sticky infinite HMM whose base law is half learned.  That the thetas of real products are alike.  In A and B theta is where the wrong simulator fits best by construction.  BRPC in the cells where its configuration was not tuned (column `chosen`) may be better than here.  BRPC-pool is our addition to the paper's code, not the authors'; where it is no better than BRPC that does not show that pooling cannot help BRPC.  The cells of a family share the simulator's error, inputs and noise draws, so they are not independent.  That POP costs nothing: a loss of up to the limit can pass a claim.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed.
