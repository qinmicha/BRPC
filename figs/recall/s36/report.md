# v5.36: does learning the residual variance online repair the filter at few rows?

Specification: docs/notes/v536_spec.md.  Commit 1086cd9fa2d1, key afd17dc5ac4b.  100 streams, 29.1 processor hours.

## The answers

| question | `learned` | `running` |
| --- | --- | --- |
| Q1: smaller error than `rule` at 4 rows, all batches, all three priors? | YES in R4, V4*, C4* | YES in R4, V4*, C4* |
| Q2: is a loss above 10 % excluded at 20 rows, all batches, all three priors? | LOSS ABOVE 10 % EXCLUDED.  Which is smaller is another question: `reset` BETTER, `theta` BETTER, `mix` BETTER. | LOSS ABOVE 10 % EXCLUDED.  Which is smaller is another question: `reset` BETTER, `theta` BETTER, `mix` BETTER. |
| Q3: more than half of what `told` gains, R4? | YES* | YES* |
| Q4: does `theta` still beat `reset` in the first two batches of returns? | YES in R20, R4, C4*, V4* | YES in R20, R4, C4*, V4* |
| Q4: does `mix` still beat `reset` in the first two batches of returns? | YES in R20, R4, C4*, V4* | YES in R20, R4, C4*, V4* |
| HARM | HARM at the places listed.  `theta` R4 FIRST against `reset` 1.03; `mix` R4 FIRST against `reset` 1.05.  Nothing is said about: `reset` R4 RET against `rule` 1.04; `theta` R4 FIRST against `rule` 1.04. | HARM at the places listed.  `theta` R4 FIRST against `reset` 1.04; `mix` R4 FIRST against `reset` 1.05. |

**Q5 `learned` against `running`, all batches (BETTER favours `learned`):** R4 `reset` UNDECIDED, `theta` WITHHELD, `mix` UNDECIDED; R20 UNDECIDED; V4* BETTER; C4* UNDECIDED.  Read cell by cell and prior by prior: no simultaneous guarantee.

**Fixed rule: which noise law is recommended:** `learned`.  Both are eligible; `learned` is BETTER than `running` for all three priors in V4 and WORSE for no prior in any cell. It has 2 HARM places and 2 without a word, of 80. Whether it enters the main method is the owner's decision.

`*` ordinary runs alone: no large runs of both arms.  R4: 4 rows, 5 parameters; V4: 4 rows, 5 parameters, residual variance that differs between regimes; C4: 4 rows, 1 parameter; R20: 20 rows, 5 parameters.

HARM: 80 plain 95 % intervals for each noise law, unadjusted; with no difference anywhere about 2 would be called harm by chance on average, an expected count and no ceiling (fewer where large runs must agree).  Loss bounds are about geometric mean ratios.  Q4 gives a word for `learned` and `running`; the same ratios under `rule` and `told` are in the tables without one.  "Not shown" is not "none".

## Numbers

Mean RMSE of theta, box units (0 to 3), and paired ratios with 95 % intervals: ordinary runs; large runs where there are any.  LATE and FIRST as ratios are in report.json.  RET: the first two batches of returns; LATE: their other eight; FIRST: the first two of new regimes; ALL: all batches.

### R4: 4 rows, 5 parameters

| arm | RET | LATE | FIRST | ALL | recorded changes, 14 true |
| --- | --- | --- | --- | --- | --- |
| `reset rule` | 0.716; 0.721 | 0.499; 0.492 | 0.738; 0.738 | 0.551; 0.545 | 39.7 |
| `theta rule` | 0.602; 0.605 | 0.388; 0.385 | 0.751; 0.765 | 0.483; 0.478 | 40.5 |
| `mix rule` | 0.597; 0.601 | 0.381; 0.377 | 0.766; 0.762 | 0.480; 0.474 | 40.3 |
| `reset learned` | 0.745; 0.733 | 0.409; 0.395 | 0.753; 0.755 | 0.495; 0.484 | 20.6 |
| `theta learned` | 0.537; 0.530 | 0.209; 0.199 | 0.778; 0.776 | 0.391; 0.380 | 18.6 |
| `mix learned` | 0.530; 0.526 | 0.209; 0.201 | 0.791; 0.791 | 0.393; 0.383 | 18.9 |
| `reset running` | 0.729; 0.721 | 0.413; 0.401 | 0.740; 0.744 | 0.497; 0.489 | 24.1 |
| `theta running` | 0.538; 0.526 | 0.247; 0.224 | 0.769; 0.770 | 0.402; 0.391 | 23.4 |
| `mix running` | 0.522; 0.518 | 0.228; 0.223 | 0.780; 0.778 | 0.394; 0.389 | 22.9 |
| `reset told` | 0.730 | 0.401 | 0.744 | 0.487 | 21.0 |
| `theta told` | 0.536 | 0.222 | 0.773 | 0.394 | 18.7 |
| `mix told` | 0.527 | 0.218 | 0.780 | 0.391 | 18.0 |

| ratio | ALL, `reset` | ALL, `theta` | ALL, `mix` | RET, `reset` | RET, `theta` | RET, `mix` |
| --- | --- | --- | --- | --- | --- | --- |
| `learned` / `rule` | 0.901 [0.880, 0.922]; 0.887 [0.868, 0.907] | 0.801 [0.763, 0.841]; 0.788 [0.754, 0.823] | 0.814 [0.780, 0.849]; 0.803 [0.765, 0.842] | 1.040 [1.010, 1.071]; 1.016 [0.993, 1.040] | 0.885 [0.843, 0.929]; 0.866 [0.818, 0.917] | 0.883 [0.835, 0.933]; 0.866 [0.819, 0.916] |
| `running` / `rule` | 0.903 [0.884, 0.923]; 0.895 [0.874, 0.917] | 0.825 [0.794, 0.857]; 0.811 [0.782, 0.842] | 0.815 [0.786, 0.845]; 0.817 [0.789, 0.845] | 1.018 [0.997, 1.039]; 1.000 [0.983, 1.019] | 0.888 [0.854, 0.924]; 0.862 [0.823, 0.903] | 0.868 [0.829, 0.908]; 0.853 [0.811, 0.897] |
| `told` / `rule` | 0.885 [0.866, 0.903] | 0.808 [0.764, 0.854] | 0.809 [0.776, 0.844] | 1.018 [0.993, 1.045] | 0.881 [0.834, 0.930] | 0.870 [0.818, 0.926] |
| `learned` / `running` | 0.997 [0.982, 1.013]; 0.991 [0.972, 1.011] | 0.971 [0.945, 0.996]; 0.971 [0.935, 1.008] | 0.999 [0.969, 1.029]; 0.983 [0.942, 1.025] | 1.022 [1.004, 1.040]; 1.016 [1.002, 1.030] | 0.997 [0.965, 1.029]; 1.004 [0.967, 1.043] | 1.017 [0.984, 1.051]; 1.015 [0.974, 1.057] |

| ratio on RET | `rule` | `learned` | `running` | `told` |
| --- | --- | --- | --- | --- |
| `theta` / `reset` | 0.835 [0.801, 0.871]; 0.835 [0.807, 0.865] | 0.711 [0.667, 0.758]; 0.712 [0.667, 0.760] | 0.729 [0.684, 0.776]; 0.720 [0.675, 0.768] | 0.722 [0.675, 0.772] |
| `mix` / `reset` | 0.827 [0.792, 0.864]; 0.827 [0.794, 0.863] | 0.702 [0.657, 0.749]; 0.705 [0.659, 0.754] | 0.705 [0.663, 0.750]; 0.706 [0.658, 0.756] | 0.707 [0.657, 0.760] |

### R20: 20 rows, 5 parameters

| arm | RET | LATE | FIRST | ALL | recorded changes, 14 true |
| --- | --- | --- | --- | --- | --- |
| `reset rule` | 0.332; 0.333 | 0.139; 0.135 | 0.346; 0.343 | 0.207; 0.203 | 17.8 |
| `theta rule` | 0.139; 0.135 | 0.094; 0.094 | 0.340; 0.340 | 0.152; 0.151 | 20.5 |
| `mix rule` | 0.132; 0.134 | 0.093; 0.091 | 0.336; 0.336 | 0.150; 0.148 | 21.0 |
| `reset learned` | 0.312; 0.311 | 0.091; 0.091 | 0.325; 0.322 | 0.172; 0.169 | 14.5 |
| `theta learned` | 0.056; 0.053 | 0.042; 0.041 | 0.322; 0.319 | 0.109; 0.105 | 14.4 |
| `mix learned` | 0.051; 0.052 | 0.040; 0.040 | 0.322; 0.319 | 0.107; 0.105 | 14.4 |
| `reset running` | 0.310; 0.310 | 0.090; 0.090 | 0.323; 0.323 | 0.176; 0.174 | 14.8 |
| `theta running` | 0.061; 0.061 | 0.044; 0.044 | 0.321; 0.319 | 0.116; 0.115 | 14.8 |
| `mix running` | 0.064; 0.059 | 0.048; 0.045 | 0.318; 0.318 | 0.117; 0.115 | 14.8 |
| `reset told` | 0.310 | 0.089 | 0.315 | 0.167 | 14.3 |
| `theta told` | 0.047 | 0.041 | 0.310 | 0.103 | 14.4 |
| `mix told` | 0.046 | 0.040 | 0.308 | 0.102 | 14.4 |

| ratio | ALL, `reset` | ALL, `theta` | ALL, `mix` | RET, `reset` | RET, `theta` | RET, `mix` |
| --- | --- | --- | --- | --- | --- | --- |
| `learned` / `rule` | 0.827 [0.777, 0.881]; 0.829 [0.776, 0.885] | 0.711 [0.637, 0.793]; 0.699 [0.630, 0.776] | 0.710 [0.641, 0.787]; 0.705 [0.636, 0.780] | 0.947 [0.906, 0.990]; 0.945 [0.901, 0.991] | 0.450 [0.371, 0.546]; 0.438 [0.362, 0.531] | 0.444 [0.373, 0.529]; 0.434 [0.364, 0.519] |
| `running` / `rule` | 0.841 [0.786, 0.899]; 0.849 [0.795, 0.908] | 0.739 [0.658, 0.830]; 0.743 [0.661, 0.836] | 0.754 [0.675, 0.842]; 0.753 [0.675, 0.841] | 0.942 [0.901, 0.984]; 0.941 [0.898, 0.986] | 0.462 [0.360, 0.592]; 0.468 [0.369, 0.594] | 0.503 [0.397, 0.637]; 0.459 [0.367, 0.575] |
| `told` / `rule` | 0.806 [0.758, 0.858] | 0.679 [0.614, 0.751] | 0.680 [0.621, 0.745] | 0.943 [0.901, 0.986] | 0.396 [0.318, 0.493] | 0.411 [0.332, 0.510] |
| `learned` / `running` | 0.984 [0.954, 1.014]; 0.976 [0.943, 1.010] | 0.962 [0.902, 1.025]; 0.940 [0.880, 1.005] | 0.942 [0.880, 1.008]; 0.936 [0.872, 1.004] | 1.006 [0.992, 1.021]; 1.005 [0.993, 1.017] | 0.974 [0.816, 1.163]; 0.937 [0.827, 1.062] | 0.884 [0.736, 1.062]; 0.946 [0.849, 1.054] |

| ratio on RET | `rule` | `learned` | `running` | `told` |
| --- | --- | --- | --- | --- |
| `theta` / `reset` | 0.357 [0.279, 0.457]; 0.348 [0.272, 0.444] | 0.170 [0.143, 0.201]; 0.161 [0.137, 0.190] | 0.175 [0.141, 0.218]; 0.173 [0.139, 0.215] | 0.150 [0.126, 0.178] |
| `mix` / `reset` | 0.340 [0.261, 0.443]; 0.349 [0.273, 0.445] | 0.160 [0.136, 0.187]; 0.160 [0.135, 0.189] | 0.182 [0.144, 0.228]; 0.170 [0.137, 0.210] | 0.148 [0.124, 0.178] |

### V4: 4 rows, 5 parameters, residual variance that differs between regimes

| arm | RET | LATE | FIRST | ALL | recorded changes, 14 true |
| --- | --- | --- | --- | --- | --- |
| `reset rule` | 0.746 | 0.635 | 0.773 | 0.658 | 64.8 |
| `theta rule` | 0.695 | 0.583 | 0.785 | 0.623 | 62.6 |
| `mix rule` | 0.686 | 0.569 | 0.787 | 0.614 | 61.5 |
| `reset learned` | 0.754 | 0.499 | 0.790 | 0.563 | 25.2 |
| `theta learned` | 0.649 | 0.363 | 0.805 | 0.493 | 22.8 |
| `mix learned` | 0.648 | 0.375 | 0.810 | 0.497 | 23.7 |
| `reset running` | 0.745 | 0.525 | 0.764 | 0.581 | 34.2 |
| `theta running` | 0.644 | 0.420 | 0.778 | 0.518 | 32.6 |
| `mix running` | 0.643 | 0.420 | 0.779 | 0.518 | 32.7 |
| `reset told` | 0.754 | 0.491 | 0.768 | 0.557 | 23.5 |
| `theta told` | 0.633 | 0.365 | 0.782 | 0.485 | 21.2 |
| `mix told` | 0.629 | 0.361 | 0.792 | 0.483 | 21.0 |

| ratio | ALL, `reset` | ALL, `theta` | ALL, `mix` | RET, `reset` | RET, `theta` | RET, `mix` |
| --- | --- | --- | --- | --- | --- | --- |
| `learned` / `rule` | 0.854 [0.833, 0.876] | 0.788 [0.755, 0.823] | 0.805 [0.774, 0.838] | 1.011 [0.986, 1.036] | 0.934 [0.901, 0.968] | 0.942 [0.911, 0.975] |
| `running` / `rule` | 0.882 [0.863, 0.901] | 0.831 [0.804, 0.860] | 0.841 [0.810, 0.873] | 0.998 [0.971, 1.025] | 0.927 [0.898, 0.956] | 0.936 [0.910, 0.963] |
| `told` / `rule` | 0.845 [0.824, 0.866] | 0.775 [0.736, 0.815] | 0.781 [0.742, 0.823] | 1.010 [0.983, 1.037] | 0.908 [0.871, 0.948] | 0.914 [0.878, 0.952] |
| `learned` / `running` | 0.969 [0.953, 0.985] | 0.948 [0.913, 0.984] | 0.958 [0.922, 0.995] | 1.013 [0.998, 1.029] | 1.007 [0.985, 1.030] | 1.007 [0.983, 1.032] |

| ratio on RET | `rule` | `learned` | `running` | `told` |
| --- | --- | --- | --- | --- |
| `theta` / `reset` | 0.929 [0.905, 0.954] | 0.858 [0.831, 0.886] | 0.863 [0.841, 0.886] | 0.836 [0.809, 0.864] |
| `mix` / `reset` | 0.917 [0.893, 0.942] | 0.855 [0.823, 0.888] | 0.861 [0.836, 0.886] | 0.831 [0.807, 0.855] |

### C4: 4 rows, 1 parameter

| arm | RET | LATE | FIRST | ALL | recorded changes, 14 true |
| --- | --- | --- | --- | --- | --- |
| `reset rule` | 0.395 | 0.207 | 0.378 | 0.268 | 20.4 |
| `theta rule` | 0.362 | 0.191 | 0.392 | 0.253 | 20.2 |
| `mix rule` | 0.349 | 0.183 | 0.397 | 0.247 | 20.2 |
| `reset learned` | 0.380 | 0.087 | 0.398 | 0.194 | 14.8 |
| `theta learned` | 0.332 | 0.075 | 0.413 | 0.181 | 14.5 |
| `mix learned` | 0.318 | 0.073 | 0.420 | 0.178 | 14.7 |
| `reset running` | 0.375 | 0.088 | 0.388 | 0.193 | 15.0 |
| `theta running` | 0.331 | 0.080 | 0.402 | 0.182 | 14.9 |
| `mix running` | 0.319 | 0.077 | 0.408 | 0.180 | 14.7 |
| `reset told` | 0.374 | 0.083 | 0.402 | 0.191 | 14.9 |
| `theta told` | 0.329 | 0.076 | 0.421 | 0.180 | 15.1 |
| `mix told` | 0.316 | 0.073 | 0.424 | 0.177 | 14.8 |

| ratio | ALL, `reset` | ALL, `theta` | ALL, `mix` | RET, `reset` | RET, `theta` | RET, `mix` |
| --- | --- | --- | --- | --- | --- | --- |
| `learned` / `rule` | 0.731 [0.660, 0.809] | 0.719 [0.648, 0.799] | 0.725 [0.653, 0.804] | 0.994 [0.875, 1.130] | 0.936 [0.825, 1.063] | 0.923 [0.805, 1.059] |
| `running` / `rule` | 0.724 [0.653, 0.803] | 0.723 [0.652, 0.803] | 0.731 [0.658, 0.812] | 0.976 [0.853, 1.117] | 0.934 [0.815, 1.070] | 0.928 [0.802, 1.075] |
| `told` / `rule` | 0.717 [0.648, 0.793] | 0.718 [0.649, 0.793] | 0.723 [0.653, 0.800] | 0.979 [0.859, 1.116] | 0.931 [0.814, 1.065] | 0.918 [0.796, 1.059] |
| `learned` / `running` | 1.009 [0.989, 1.029] | 0.994 [0.972, 1.017] | 0.991 [0.969, 1.014] | 1.018 [0.990, 1.048] | 1.003 [0.969, 1.038] | 0.995 [0.956, 1.035] |

| ratio on RET | `rule` | `learned` | `running` | `told` |
| --- | --- | --- | --- | --- |
| `theta` / `reset` | 0.906 [0.863, 0.951] | 0.853 [0.817, 0.891] | 0.866 [0.830, 0.904] | 0.861 [0.825, 0.899] |
| `mix` / `reset` | 0.871 [0.817, 0.928] | 0.809 [0.756, 0.865] | 0.828 [0.774, 0.885] | 0.816 [0.761, 0.876] |

### Share of the told gain on ALL, on logarithms

`told` has here the residual variance of each regime's own level; v5.35's benchmark had one number for a stream.  They differ, and the shares are of the stronger one.  Where `told` / `rule` is near 1 a share means little.

| cell | prior | `told` / `rule` | `learned`: share; ratio to the half-way point | `running`: share; ratio to the half-way point |
| --- | --- | --- | --- | --- |
| R4 | reset | 0.885 | 0.86; 0.957 [0.941, 0.974] | 0.83; 0.960 [0.946, 0.974] |
| R4 | theta | 0.808 | 1.04; 0.891 [0.862, 0.921] | 0.90; 0.918 [0.886, 0.951] |
| R4 | mix | 0.809 | 0.97; 0.905 [0.878, 0.932] | 0.97; 0.906 [0.883, 0.929] |
| R20 | reset | 0.806 | 0.88; 0.921 [0.885, 0.958] | 0.81; 0.936 [0.895, 0.979] |
| R20 | theta | 0.679 | 0.88; 0.863 [0.809, 0.921] | 0.78; 0.897 [0.826, 0.974] |
| R20 | mix | 0.680 | 0.89; 0.861 [0.807, 0.919] | 0.73; 0.914 [0.843, 0.991] |
| V4 | reset | 0.845 | 0.93; 0.930 [0.914, 0.946] | 0.75; 0.959 [0.945, 0.973] |
| V4 | theta | 0.775 | 0.93; 0.895 [0.871, 0.920] | 0.72; 0.945 [0.916, 0.974] |
| V4 | mix | 0.781 | 0.88; 0.911 [0.889, 0.934] | 0.70; 0.951 [0.924, 0.980] |
| C4 | reset | 0.717 | 0.94; 0.863 [0.819, 0.909] | 0.97; 0.855 [0.810, 0.903] |
| C4 | theta | 0.718 | 0.99; 0.849 [0.803, 0.898] | 0.98; 0.854 [0.808, 0.902] |
| C4 | mix | 0.723 | 0.99; 0.852 [0.806, 0.901] | 0.97; 0.859 [0.812, 0.909] |

### The noise and the changes with the prior `theta`, ordinary runs, no word (the others are in report.json)

| cell | arm | s^2 / truth in batches 1-2 of a regime; `learned`: how often its 90 % interval has it | later batches | P(birth) at a true change | one batch later | elsewhere | P(birth) above 0.9: how many were true |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R4 | `theta rule` | 0.33 | 0.33 | 0.61 | 0.26 | 0.175 | 209 of 327 |
| R4 | `theta learned` | 1.03, 96 % | 0.98, 95 % | 0.56 | 0.12 | 0.049 | 171 of 177 |
| R4 | `theta running` | 0.72 | 0.73 | 0.60 | 0.16 | 0.077 | 217 of 238 |
| R4 | `theta told` | 1.00 | 1.00 | 0.58 | 0.12 | 0.048 | 207 of 214 |
| R20 | `theta rule` | 0.64 | 0.65 | 0.99 | 0.05 | 0.043 | 665 of 718 |
| R20 | `theta learned` | 0.98, 95 % | 0.99, 91 % | 0.99 | 0.01 | 0.009 | 658 of 661 |
| R20 | `theta running` | 0.99 | 1.00 | 0.99 | 0.02 | 0.011 | 660 of 664 |
| R20 | `theta told` | 1.00 | 1.00 | 0.99 | 0.01 | 0.009 | 661 of 662 |
| V4 | `theta rule` | 0.22 | 0.22 | 0.62 | 0.41 | 0.330 | 217 of 771 |
| V4 | `theta learned` | 1.15, 52 % | 1.07, 72 % | 0.43 | 0.15 | 0.076 | 107 of 116 |
| V4 | `theta running` | 0.77 | 0.78 | 0.50 | 0.22 | 0.140 | 128 of 185 |
| V4 | `theta told` | 1.00 | 1.00 | 0.42 | 0.13 | 0.067 | 89 of 93 |
| C4 | `theta rule` | 0.59 | 0.58 | 0.63 | 0.12 | 0.068 | 309 of 368 |
| C4 | `theta learned` | 1.02, 98 % | 0.98, 96 % | 0.61 | 0.08 | 0.030 | 271 of 271 |
| C4 | `theta running` | 0.97 | 0.97 | 0.63 | 0.09 | 0.032 | 294 of 295 |
| C4 | `theta told` | 1.00 | 1.00 | 0.63 | 0.09 | 0.031 | 288 of 290 |

## The old plant rows, 4 rows a batch: EXPLORATORY, no word

The 1,200 rows were used by many earlier versions and by their design; these numbers support no claim.  They cannot test the floor of `learned` either: it was added after redraw 1080 of these same rows had been seen.  Ratios are geometric means without intervals: redraws of the same rows are not independent.  One run an arm; E: per redraw the geometric mean over its ensembles.  Minutes.

| emulator | arm | RET | LATE | FIRST | ALL | recorded changes |
| --- | --- | --- | --- | --- | --- | --- |
| A | `reset rule` | 0.945 | 0.726 | 0.976 | 0.772 | 25.5 |
| A | `theta rule` | 0.812 | 0.685 | 0.991 | 0.725 | 25.8 |
| A | `mix rule` | 0.797 | 0.678 | 1.000 | 0.720 | 25.5 |
| A | `reset learned` | 1.013 | 0.728 | 0.982 | 0.787 | 26.5 |
| A | `theta learned` | 0.853 | 0.684 | 0.992 | 0.737 | 26.2 |
| A | `mix learned` | 0.832 | 0.675 | 1.019 | 0.727 | 26.0 |
| A | `reset running` | 0.933 | 0.739 | 1.024 | 0.796 | 26.0 |
| A | `theta running` | 0.815 | 0.708 | 1.032 | 0.758 | 26.2 |
| A | `mix running` | 0.808 | 0.705 | 1.057 | 0.755 | 25.5 |
| E | `reset rule` | 0.650 | 0.491 | 0.607 | 0.523 | 23.0 |
| E | `theta rule` | 0.522 | 0.478 | 0.608 | 0.496 | 23.2 |
| E | `mix rule` | 0.507 | 0.470 | 0.589 | 0.484 | 23.2 |
| E | `reset learned` | 0.727 | 0.498 | 0.619 | 0.540 | 23.2 |
| E | `theta learned` | 0.575 | 0.484 | 0.624 | 0.507 | 23.2 |
| E | `mix learned` | 0.554 | 0.474 | 0.608 | 0.497 | 23.5 |
| E | `reset running` | 0.651 | 0.496 | 0.606 | 0.525 | 23.2 |
| E | `theta running` | 0.525 | 0.479 | 0.603 | 0.496 | 23.5 |
| E | `mix running` | 0.507 | 0.472 | 0.597 | 0.488 | 23.5 |

| emulator | ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- | --- |
| A | `reset learned` / `reset rule` | 1.072 | 1.002 | 1.003 | 1.020 |
| A | `theta learned` / `theta rule` | 1.051 | 0.998 | 0.996 | 1.016 |
| A | `mix learned` / `mix rule` | 1.045 | 0.996 | 1.016 | 1.011 |
| A | `reset running` / `reset rule` | 0.988 | 1.018 | 1.046 | 1.031 |
| A | `theta running` / `theta rule` | 1.004 | 1.034 | 1.037 | 1.046 |
| A | `mix running` / `mix rule` | 1.014 | 1.039 | 1.055 | 1.050 |
| E | `reset learned` / `reset rule` | 1.117 | 1.015 | 1.023 | 1.033 |
| E | `theta learned` / `theta rule` | 1.099 | 1.013 | 1.030 | 1.024 |
| E | `mix learned` / `mix rule` | 1.091 | 1.009 | 1.036 | 1.026 |
| E | `reset running` / `reset rule` | 1.001 | 1.011 | 0.998 | 1.004 |
| E | `theta running` / `theta rule` | 1.006 | 1.004 | 0.994 | 1.001 |
| E | `mix running` / `mix rule` | 1.000 | 1.004 | 1.015 | 1.007 |

## The streams

| cell | `rule`'s s^2, mean | true residual variance, mean of the levels | largest / smallest level of a stream, mean | levels refused |
| --- | --- | --- | --- | --- |
| R4 | 0.041 | 0.124 | 1.49 | 92 of 212 |
| R20 | 0.086 | 0.124 | 1.49 | 92 of 212 |
| V4 | 0.050 | 0.252 | 4.39 | 92 of 212 |
| C4 | 0.097 | 0.137 | 1.18 | 3 of 160 |

## What may not be said

Nothing about drift, other numbers of rows, approximate returns, rows whose errors depend on each other, or a real plant.  Not that `told` is a bound: it is the filter with the true number, no optimum.  Not that the intervals of the variance are calibrated outside these cells.  Not that one noise law is as good as the other where Q5 says UNDECIDED.  Not that the plant rows confirm the floor of `learned`: they led to it.
