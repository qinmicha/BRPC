**2 of 3 claims hold: SW better than BRPC at 12/15 returns; SW better than reset learned at 12/15 returns.  The order ends at "SW better than BRPC at 0 returns" (Dnew: not shown, which is no proof that there is none; Enew: not shown, which is no proof that there is none).**

**AGAINST THE PHYSICAL THETA, on ALL, no claim: SW is BETTER at 12 of 24 places (Dret / BRPC 0.85; Dret / reset learned 0.87; Dret / mix learned 0.98; Eret / BRPC 0.93; Eret / reset learned 0.95; Eret / mix learned 0.99; Dnew / BRPC 0.95; Dnew / reset learned 0.97; Enew / BRPC 0.97; Enew / reset learned 0.99; Dnear / BRPC 0.98; Enear / mix learned 0.99), WORSE: Dnew / mix learned 1.02; Dnew / SW pop 1.04; Enew / SW pop 1.01, UNDECIDED: Dret / SW pop 1.01; Eret / SW pop 1.00; Enew / mix learned 1.00; Dnear / reset learned 0.99; Dnear / mix learned 0.99; Dnear / SW pop 1.00; Enear / BRPC 1.00; Enear / reset learned 0.99; Enear / SW pop 1.00.**

**HARM: SW IS WORSE at 7 of 24 places on ALL: Dret / SW pop 1.03; Eret / SW pop 1.02; Dnew / mix learned 1.18; Dnew / SW pop 1.22; Enew / mix learned 1.09; Enew / SW pop 1.12; Enear / BRPC 1.11.  BETTER at 5, UNDECIDED at 11, WITHHELD: Dnew / reset learned 0.94.**  HARM: SW IS WORSE at 6 of 56 places on RET, LATE and FIRST: Dnew FIRST / mix learned 1.24; Dnew FIRST / SW pop 1.29; Enew FIRST / mix learned 1.06; Enew FIRST / SW pop 1.10; Enear RET / BRPC 1.06; Enear LATE / BRPC 1.13.  BETTER at 17, UNDECIDED at 31, WITHHELD: Dret FIRST / reset learned 1.04; Eret FIRST / BRPC 1.15.  Single intervals, not adjusted for their number.

**A LAW FOR NEW LABELS THAT IS LEARNED FROM THE OLD ONES HELPS here (it helps if SW pop / SW is BETTER in Dnew and Enew and WORSE in no cell): Dret 0.97 [0.94, 0.99], Eret 0.98 [0.97, 1.00], Dnew 0.82 [0.79, 0.85], Enew 0.90 [0.88, 0.92], Dnear 0.99 [0.97, 1.00], Enear 0.98 [0.96, 1.01].  A reading, no claim; ordinary runs alone.**

# v5.45: a queueing network and its published approximation, the first test bed that is not ours

Specification: docs/notes/v545_spec.md.  Commit 1a6d87b17854, key e4ed168520bc.  16.6 processor hours of test jobs.  Truth: event simulation; simulator: QNA; theta: three mean service times in box units, 0 to 3.  Claims, harm and scores are against the projection.

## SW over each rival on ALL

Below 1 is better for SW.  Cells of the claims: ordinary; large runs, both have to agree (`mix learned` and `SW pop`: ordinary alone).  No comparison is adjusted for the number of them.  The close products: ordinary runs alone, no claim.

| cell | what | streams | against | SW / `BRPC` | SW / `reset learned` | SW / `mix learned` | SW / `SW pop` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | four published products, 12/15 returns | 20 | projection | 0.561 [0.501, 0.628]; 0.560 [0.501, 0.626] BETTER | 0.619 [0.560, 0.684]; 0.620 [0.562, 0.685] BETTER | 0.992 [0.925, 1.064] UNDECIDED | 1.035 [1.006, 1.064] WORSE |
| Dret | four published products, 12/15 returns | 20 | physical | 0.854 [0.828, 0.882]; 0.852 [0.824, 0.880] BETTER | 0.874 [0.852, 0.897]; 0.875 [0.855, 0.896] BETTER | 0.979 [0.965, 0.993] BETTER | 1.005 [0.999, 1.011] UNDECIDED |
| Eret | four published products, 12/15 returns | 20 | projection | 0.715 [0.656, 0.779]; 0.718 [0.657, 0.785] BETTER | 0.775 [0.725, 0.829]; 0.779 [0.730, 0.831] BETTER | 0.978 [0.936, 1.022] UNDECIDED | 1.016 [1.003, 1.029] WORSE |
| Eret | four published products, 12/15 returns | 20 | physical | 0.933 [0.921, 0.945]; 0.934 [0.921, 0.946] BETTER | 0.947 [0.935, 0.959]; 0.947 [0.935, 0.959] BETTER | 0.987 [0.981, 0.994] BETTER | 1.000 [0.998, 1.002] UNDECIDED |
| Dnew | 16 different products, no returns | 20 | projection | 0.948 [0.882, 1.018]; 0.943 [0.880, 1.010] UNDECIDED | 0.944 [0.894, 0.996]; 0.952 [0.904, 1.002] WITHHELD | 1.175 [1.116, 1.237] WORSE | 1.216 [1.171, 1.262] WORSE |
| Dnew | 16 different products, no returns | 20 | physical | 0.947 [0.925, 0.970]; 0.947 [0.926, 0.969] BETTER | 0.975 [0.961, 0.990]; 0.978 [0.964, 0.992] BETTER | 1.024 [1.012, 1.037] WORSE | 1.039 [1.030, 1.049] WORSE |
| Enew | 16 different products, no returns | 20 | projection | 0.954 [0.898, 1.013]; 0.954 [0.898, 1.013] UNDECIDED | 0.992 [0.954, 1.031]; 0.992 [0.955, 1.030] UNDECIDED | 1.090 [1.056, 1.125] WORSE | 1.115 [1.088, 1.142] WORSE |
| Enew | 16 different products, no returns | 20 | physical | 0.971 [0.959, 0.982]; 0.971 [0.959, 0.983] BETTER | 0.986 [0.978, 0.995]; 0.986 [0.978, 0.994] BETTER | 0.998 [0.991, 1.006] UNDECIDED | 1.008 [1.004, 1.012] WORSE |
| Dnear | four products close together | 20 | projection | 0.838 [0.746, 0.942] BETTER | 0.977 [0.920, 1.039] UNDECIDED | 1.005 [0.957, 1.055] UNDECIDED | 1.012 [0.997, 1.027] UNDECIDED |
| Dnear | four products close together | 20 | physical | 0.975 [0.952, 0.999] BETTER | 0.987 [0.971, 1.003] UNDECIDED | 0.987 [0.972, 1.002] UNDECIDED | 0.998 [0.995, 1.002] UNDECIDED |
| Enear | four products close together | 20 | projection | 1.110 [1.047, 1.177] WORSE | 1.013 [0.974, 1.054] UNDECIDED | 1.013 [0.973, 1.054] UNDECIDED | 1.016 [0.987, 1.045] UNDECIDED |
| Enear | four products close together | 20 | physical | 1.005 [0.996, 1.014] UNDECIDED | 0.994 [0.987, 1.000] UNDECIDED | 0.992 [0.985, 0.999] BETTER | 1.000 [0.997, 1.003] UNDECIDED |

## RMSE of theta in box units, ordinary runs

Every method here estimates the projection from many rows.  The physical error therefore holds the distance between the two (last column, RMS), which comes from QNA.  It often brings the ratios nearer to 1 but need not: a method's own error can point towards the physical theta or away from it, and the order of two methods can turn round.

| cell | against | `SW` | `BRPC` | `reset learned` | `mix learned` | `SW pop` | projection - physical |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | projection | 0.085 | 0.151 | 0.136 | 0.086 | 0.082 |  |
| Dret | physical | 0.188 | 0.220 | 0.215 | 0.192 | 0.187 | 0.166 |
| Eret | projection | 0.120 | 0.166 | 0.154 | 0.122 | 0.118 |  |
| Eret | physical | 0.360 | 0.386 | 0.380 | 0.364 | 0.360 | 0.325 |
| Dnew | projection | 0.100 | 0.106 | 0.106 | 0.085 | 0.082 |  |
| Dnew | physical | 0.193 | 0.204 | 0.198 | 0.189 | 0.186 | 0.166 |
| Enew | projection | 0.121 | 0.128 | 0.123 | 0.112 | 0.109 |  |
| Enew | physical | 0.361 | 0.372 | 0.366 | 0.362 | 0.358 | 0.331 |
| Dnear | projection | 0.048 | 0.059 | 0.049 | 0.048 | 0.047 |  |
| Dnear | physical | 0.174 | 0.178 | 0.176 | 0.176 | 0.174 | 0.166 |
| Enear | projection | 0.062 | 0.056 | 0.062 | 0.062 | 0.062 |  |
| Enear | physical | 0.334 | 0.332 | 0.336 | 0.336 | 0.333 | 0.323 |

## The other scores, against the projection

RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  No claim.

| cell | score | SW / `BRPC` | SW / `reset learned` | SW / `mix learned` | SW / `SW pop` |
| --- | --- | --- | --- | --- | --- |
| Dret | RET | 0.309 [0.236, 0.404]; 0.304 [0.232, 0.400] BETTER | 0.328 [0.252, 0.428]; 0.325 [0.250, 0.424] BETTER | 0.904 [0.727, 1.124] UNDECIDED | 1.012 [0.960, 1.067] UNDECIDED |
| Dret | LATE | 0.517 [0.423, 0.631]; 0.507 [0.414, 0.622] BETTER | 0.700 [0.598, 0.819]; 0.687 [0.589, 0.802] BETTER | 0.827 [0.722, 0.947] BETTER | 0.963 [0.912, 1.016] UNDECIDED |
| Dret | FIRST | 0.901 [0.786, 1.033]; 0.966 [0.901, 1.035] UNDECIDED | 1.043 [0.992, 1.096]; 1.046 [1.002, 1.092] WITHHELD | 0.983 [0.868, 1.112] UNDECIDED | 1.062 [0.985, 1.146] UNDECIDED |
| Eret | RET | 0.543 [0.457, 0.644]; 0.540 [0.453, 0.644] BETTER | 0.591 [0.527, 0.664]; 0.589 [0.526, 0.660] BETTER | 0.894 [0.842, 0.949] BETTER | 1.009 [0.993, 1.025] UNDECIDED |
| Eret | LATE | 0.640 [0.537, 0.763]; 0.644 [0.539, 0.770] BETTER | 0.771 [0.650, 0.915]; 0.774 [0.651, 0.920] BETTER | 1.072 [0.936, 1.229] UNDECIDED | 0.996 [0.964, 1.029] UNDECIDED |
| Eret | FIRST | 1.154 [0.994, 1.340]; 1.192 [1.032, 1.377] WITHHELD | 1.087 [0.968, 1.220]; 1.101 [0.978, 1.240] UNDECIDED | 0.998 [0.953, 1.046] UNDECIDED | 1.015 [0.991, 1.040] UNDECIDED |
| Dnew | FIRST | 1.016 [0.922, 1.120]; 1.009 [0.914, 1.113] UNDECIDED | 0.923 [0.863, 0.987]; 0.928 [0.871, 0.989] BETTER | 1.237 [1.148, 1.333] WORSE | 1.285 [1.214, 1.360] WORSE |
| Enew | FIRST | 0.938 [0.875, 1.007]; 0.935 [0.872, 1.003] UNDECIDED | 0.929 [0.888, 0.972]; 0.928 [0.892, 0.965] BETTER | 1.063 [1.035, 1.091] WORSE | 1.105 [1.080, 1.130] WORSE |
| Dnear | RET | 0.752 [0.646, 0.876] BETTER | 0.876 [0.810, 0.947] BETTER | 0.892 [0.825, 0.965] BETTER | 1.006 [0.987, 1.024] UNDECIDED |
| Dnear | LATE | 0.937 [0.823, 1.066] UNDECIDED | 0.998 [0.914, 1.090] UNDECIDED | 1.032 [0.966, 1.101] UNDECIDED | 1.004 [0.984, 1.024] UNDECIDED |
| Dnear | FIRST | 1.033 [0.890, 1.199] UNDECIDED | 1.038 [0.938, 1.148] UNDECIDED | 1.071 [0.981, 1.170] UNDECIDED | 1.016 [0.975, 1.059] UNDECIDED |
| Enear | RET | 1.061 [1.013, 1.112] WORSE | 0.914 [0.861, 0.970] BETTER | 0.908 [0.857, 0.963] BETTER | 0.992 [0.966, 1.017] UNDECIDED |
| Enear | LATE | 1.129 [1.063, 1.200] WORSE | 1.036 [0.997, 1.076] UNDECIDED | 1.038 [0.999, 1.079] UNDECIDED | 1.011 [0.986, 1.036] UNDECIDED |
| Enear | FIRST | 1.003 [0.973, 1.034] UNDECIDED | 1.007 [0.969, 1.047] UNDECIDED | 1.011 [0.973, 1.050] UNDECIDED | 1.003 [0.994, 1.011] UNDECIDED |

## The test bed as it was

| cell | residual variance of a product, mean (smallest to largest); 0.04 is told | QNA's share of it | least cost of another minimum over the best | projections of two products apart, posterior sds of a visit: mean (least) | SW's labels at the end | true | extra labels a regime | P(change) inside a regime | at a change |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | 0.086 (0.065 to 0.114) | 0.23 (0.19 to 0.28) | no other found | 25.1 (16.6) | 5.5 | 4 | 0.222 | 0.031 | 0.913 |
| Eret | 0.065 (0.055 to 0.084) | 0.37 (0.29 to 0.51) | no other found | 15.7 (8.7) | 4.7 | 4 | 0.233 | 0.046 | 0.773 |
| Dnew | 0.070 (0.032 to 0.146) | 0.16 (0.05 to 0.32) | no other found | 14.8 (0.7) | 15.2 | 16 | 0.072 | 0.015 | 0.780 |
| Enew | 0.055 (0.028 to 0.098) | 0.36 (0.18 to 0.52) | no other found | 9.0 (0.4) | 11.9 | 16 | 0.169 | 0.029 | 0.526 |
| Dnear | 0.069 (0.040 to 0.111) | 0.17 (0.08 to 0.28) | no other found | 2.0 (1.7) | 2.2 | 4 | 0.505 | 0.095 | 0.120 |
| Enear | 0.059 (0.027 to 0.097) | 0.38 (0.16 to 0.57) | no other found | 1.8 (1.3) | 1.9 | 4 | 0.450 | 0.065 | 0.077 |

## BRPC's configurations and the times

"Tuned" means tuned within that list, on streams whose truth is known.  Mass outside: of its posterior, outside the box, where f is not the network's; ordinary runs.

| cell | chosen for ALL | inside the list? | tried | mass outside the box, mean over batches; largest | processor seconds of an ordinary run: SW, BRPC, reset learned, mix learned, SW pop |
| --- | --- | --- | --- | --- | --- |
| Dret | B-BRPC-F 16384 h 0.10 noise 0.35 motion 0.04, normalised and clipped | inside | 34 | 0.018; 0.397 | 35, 15, 9, 11, 36 |
| Eret | B-BRPC-F 16384 h 0.10 noise running motion 0.04, normalised and clipped | inside | 43 | 0.014; 0.548 | 41, 16, 9, 11, 42 |
| Dnew | B-BRPC-F 16384 h 0.02 noise 0.35 motion 0.16, normalised and clipped | inside | 42 | 0.036; 0.538 | 34, 18, 9, 13, 30 |
| Enew | B-BRPC-F 16384 h 0.10 noise 0.35 motion 0.16, normalised and clipped | inside | 27 | 0.024; 0.533 | 51, 18, 10, 13, 41 |
| Dnear | B-BRPC-F 16384 h 0.01 noise running motion 0.02, normalised and clipped | NOT INSIDE: hazard 0.01: the lower neighbour did not run; motion 0.02: the lower neighbour did not run | 48 | 0.000; 0.077 | 145, 21, 10, 10, 139 |
| Enear | B-BRPC-F 16384 h 0.02 noise 0.35 motion 0.02, normalised and clipped | inside | 49 | 0.000; 0.050 | 140, 19, 9, 10, 137 |

Numerical breakdowns of BRPC, theta held at its last valid value: none.

## What may not be said

One network and one approximation, published for other ends; the schedule, the arrival rates and the length of a run are ours.  In the `ret` cells the four products are the same in every stream: the intervals hold for these products, not for products in general.  Three of them differ from each other in one service time only, so SW over `reset learned` there also measures the keeping of what did not change.  "No returns" means new products out of a narrow range (3 % of the box), which can be learned.  The physical theta is not what any method here estimates.  Nothing about the forecast of the response, real plants, or other batch sizes.  SW against `reset learned` compares two filters, not memory alone.  The cells of a letter share arrival rates and seeds of runs, so they are not independent.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed.
