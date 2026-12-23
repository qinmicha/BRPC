# v5.19 stage 1: a PlantSim emulator chosen from simulator rows only

**Outer check failed: RMS of d over 15-29 min.** v5.19 stops here; no emulator is frozen and the 400 held-out rows were not read.

## Outer check: the choosing procedure against the refitted network, on rows neither has seen, pooled over 5 x 5 outer folds

| requirement | procedure | refitted network | ratio | limit | holds |
| --- | --- | --- | --- | --- | --- |
| RMS of d over 15-29 min | 0.132 | 0.15 | 0.877 | 0.8 | NO |
| response RMSE, theta 1-7 | 0.241 | 0.259 | 0.929 | 1.05 | yes |
| response RMSE, theta 8-14 | 0.316 | 0.336 | 0.940 | 1.05 | yes |
| response RMSE, theta 15-30 | 0.0244 | 0.0273 | 0.893 | 1.05 | yes |
| response RMSE, physical box | 0.0967 | 0.105 | 0.925 | 1.05 | yes |
| RMS of d over 1-14 min | 0.779 | 0.824 | 0.945 | 1.05 | yes |

RMS of d in minutes; response RMSE in units of the standardised response (scale of the 1,600 rows). All must hold.

| in the 25 outer folds | candidate 1 | candidate 2 | candidate 3 | candidate 4 |
| --- | --- | --- | --- | --- |
| chosen | 18 | 6 | 0 | 1 |
| kept the safeguards | 25 | 7 | 0 | 3 |

## The same procedure on all 1,600 rows: the choice (5 four-fold cross-validations pooled)

| candidate | RMS of d over 15-29 min | response RMSE, theta 1-7, ratio | response RMSE, theta 8-14, ratio | response RMSE, theta 15-30, ratio | response RMSE, physical box, ratio | RMS of d over 1-14 min, ratio | keeps the safeguards |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 network recipe, refitted | 0.128 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | yes | chosen |
| 2 five networks, nine features | 0.0844 | 0.624 | 0.727 | 0.471 | 0.759 | 1.153 | NO |  |
| 3 Gaussian process, nine features | 0.174 | 2.525 | 1.237 | 2.109 | 2.275 | 1.651 | NO |  |
| 4 blend of 2 and 3 | 0.265 | 0.624 | 0.723 | 1.593 | 0.833 | 1.158 | NO |  |

Every ratio at most 1.05; of those that keep them all the smallest RMS of d over 15-29 min, ties by candidate order. Without a role: each of the 5 cross-validations alone would have chosen 1 1 1 1 1.

## Without a role: each seed's five outer folds alone

| seed | chosen | RMS of d over 15-29 min, ratio | response RMSE, theta 1-7, ratio | response RMSE, theta 8-14, ratio | response RMSE, theta 15-30, ratio | response RMSE, physical box, ratio | RMS of d over 1-14 min, ratio | all hold |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3600 | 2 2 1 1 1 | 0.995 | 0.959 | 0.934 | 0.856 | 0.885 | 0.906 | NO |
| 3601 | 1 1 1 1 2 | 1.045 | 0.949 | 0.996 | 0.929 | 0.993 | 1.066 | NO |
| 3602 | 2 1 1 4 1 | 0.850 | 0.917 | 0.841 | 0.825 | 0.895 | 0.790 | NO |
| 3603 | 1 1 1 1 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | NO |
| 3604 | 1 1 1 2 2 | 0.524 | 0.811 | 0.904 | 0.836 | 0.795 | 1.064 | NO |

## Without a role: every candidate on the rows outside the outer folds

| candidate | RMS of d over 15-29 min | response RMSE, theta 1-7, ratio | response RMSE, theta 8-14, ratio | response RMSE, theta 15-30, ratio | response RMSE, physical box, ratio | RMS of d over 1-14 min, ratio | keeps the safeguards |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 network recipe, refitted | 0.15 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | yes |  |
| 2 five networks, nine features | 0.0713 | 0.672 | 0.702 | 0.571 | 0.813 | 1.057 | NO |  |
| 3 Gaussian process, nine features | 0.2 | 2.873 | 1.368 | 2.470 | 2.522 | 1.640 | NO |  |
| 4 blend of 2 and 3 | 0.281 | 0.672 | 0.701 | 1.910 | 0.917 | 1.066 | NO |  |

## Signed residuals at 30 min, reported apart (d can only be 0 or negative there; the level has no part in the choice)

|  | rows | mean of y - prediction | sd over the rows | d, min |
| --- | --- | --- | --- | --- |
| procedure | 26 | -0.0032 | 0.0130 | -0.04 |
| network | 26 | -0.0031 | 0.0146 | -0.03 |
| candidate 1 | 26 | -0.0031 | 0.0146 | -0.03 |
| candidate 2 | 26 | -0.0045 | 0.0089 | +0.00 |
| candidate 3 | 26 | -0.0219 | 0.0319 | -0.20 |
| candidate 4 | 26 | -0.0219 | 0.0319 | -0.20 |

## Without a role: by theta level, outer folds, means over the seeds

| theta | rows | in the box | d network, min | d procedure, min | mean residual network | mean residual procedure |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 26 | 2 | +1.79 | +2.22 | +0.0551 | +0.0636 |
| 2 | 56 | 4 | +0.65 | +0.72 | +0.0532 | +0.0325 |
| 3 | 50 | 7 | -0.45 | -0.22 | -0.0057 | -0.0070 |
| 4 | 57 | 8 | -1.46 | -1.02 | -0.0131 | -0.0108 |
| 5 | 53 | 6 | -1.10 | -0.56 | -0.0617 | -0.0431 |
| 6 | 55 | 6 | -0.18 | -0.08 | -0.0123 | -0.0043 |
| 7 | 58 | 3 | -0.30 | -0.28 | -0.0298 | -0.0377 |
| 8 | 52 | 6 | -0.09 | -0.08 | -0.0116 | -0.0170 |
| 9 | 54 | 2 | +0.10 | +0.09 | +0.0064 | -0.0019 |
| 10 | 58 | 3 | -0.24 | -0.22 | -0.0496 | -0.0405 |
| 11 | 60 | 4 | +0.17 | +0.16 | +0.0026 | +0.0057 |
| 12 | 55 | 3 | -0.30 | -0.33 | -0.0550 | -0.0638 |
| 13 | 56 | 0 | +0.78 | +0.76 | +0.0474 | +0.0410 |
| 14 | 50 | 8 | +0.15 | +0.10 | +0.0083 | +0.0071 |
| 15 | 58 | 10 | -0.06 | -0.04 | +0.0072 | +0.0061 |
| 16 | 51 | 6 | +0.02 | +0.03 | +0.0036 | +0.0024 |
| 17 | 56 | 6 | -0.01 | -0.00 | +0.0032 | +0.0023 |
| 18 | 55 | 5 | +0.10 | +0.12 | -0.0067 | -0.0077 |
| 19 | 48 | 2 | +0.13 | +0.10 | -0.0076 | -0.0069 |
| 20 | 60 | 5 | -0.04 | -0.03 | +0.0013 | +0.0018 |
| 21 | 59 | 4 | -0.04 | -0.02 | +0.0041 | +0.0023 |
| 22 | 51 | 4 | +0.23 | +0.25 | -0.0064 | -0.0064 |
| 23 | 56 | 3 | +0.01 | +0.02 | -0.0006 | -0.0009 |
| 24 | 53 | 5 | -0.02 | +0.01 | +0.0030 | +0.0015 |
| 25 | 62 | 5 | -0.07 | -0.03 | +0.0017 | +0.0009 |
| 26 | 50 | 4 | -0.04 | +0.01 | +0.0010 | -0.0003 |
| 27 | 59 | 4 | +0.09 | +0.11 | -0.0042 | -0.0046 |
| 28 | 55 | 5 | -0.12 | -0.06 | +0.0032 | +0.0020 |
| 29 | 61 | 3 | +0.00 | +0.04 | -0.0018 | -0.0026 |
| 30 | 26 | 0 | -0.03 | -0.04 | -0.0031 | -0.0032 |

## The Gaussian processes' numerics

545 fits in the cross-validation; length_1 at its upper bound: 241; length_2 at its upper bound: 2; length_3 at its upper bound: 383; length_4 at its upper bound: 5; length_5 at its upper bound: 7; length_6 at its lower bound: 1; length_6 at its upper bound: 223; noise at its lower bound: 433; reciprocal condition number at least 1.0e-09, largest residual of K a = y 1.1e-10; 15 not converged. A noise variance at its lower bound is a numerical nugget, no estimate; the process's own variance is not used.

## What it rests on

- seeds: 3600, 3601, 3602, 3603, 3604
- budget: full
- commit: 2d5f89b9b7542965fb34dd7cffc085248be05fac
- versions: python 3.11.18, numpy 2.4.6, scipy 1.17.1, sklearn 1.9.1, torch 2.15.0
- specification: docs/notes/v519_spec.md, sha256 3739f5d87e18
- data: factory_aggregated.npz, sha256 fdd24789b001
- physical rows: none was read
