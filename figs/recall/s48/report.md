**ALL 3 CLAIMS HOLD, on the mean over the three families: (1) where nothing returns, births from the population law help in each of the three transition models; (2) with ten returns POP is better than change-point detection with the same births, by an estimated 5 % or more, and without returns a loss above 3 % against it is excluded (the gain of 5 % itself is shown: 0.896 [0.880, 0.911]); (3) a loss above 3 % against the CRP with the same births is excluded, with and without returns.**

**KILL RULES.  K1, population births not shown to help in every transition model: no.  K2, not shown that reuse adds to population births and costs at most 3 % without returns: no.  K3, a loss above 3 % against the CRP with the same births not excluded: no.**

**TRANSITIONS, POP / CRP + T, on the mean over the three families.  With ten returns: UNDECIDED, inside 0.97 to 1.03, 0.997 [0.993, 1.001].  With no returns: UNDECIDED, inside 0.97 to 1.03, 1.006 [1.000, 1.013].  No single cell lies wholly outside that range.  So the choice among reusable transition models does not matter here, within 3 %, and no claim of a gain rests on SW's own transitions.**

**HARM on ALL: POP IS WORSE at 1 of 30 places: Dc0 / change-point + T 1.02.  Single intervals, not adjusted for their number.**

# v5.48: published transition models times birth laws

Specification: docs/notes/v548_spec.md.  Commit 2db3ffe9b7a0, key 97a0d6f78bd7.  16.9 processor hours of test jobs.  One filter, one likelihood, one budget; `+ T`: births from the population law too; POP is SW + T.  Ratios below 1 favour the first arm.

## RMSE of theta on ALL

The families have the same weight.  The first lines of each group are those that the claims ask for.

| compared | mean of Ac0, Bc0, Dc0 | mean of Ac10, Bc10, Dc10 |
| --- | --- | --- |
| `change-point + T` / `change-point` | 0.769 [0.751, 0.787] BETTER | 0.785 [0.765, 0.805] BETTER |
| `CRP + T` / `CRP` | 0.829 [0.812, 0.846] BETTER | 0.899 [0.880, 0.918] BETTER |
| `POP` / `SW` | 0.837 [0.819, 0.855] BETTER | 0.904 [0.886, 0.922] BETTER |
| `POP` / `change-point + T` | 1.009 [1.000, 1.018] WORSE | 0.896 [0.880, 0.911] BETTER |
| `POP` / `CRP + T` | 1.006 [1.000, 1.013] UNDECIDED | 0.997 [0.993, 1.001] UNDECIDED |
| `CRP + T` / `change-point + T` | 1.003 [0.996, 1.011] UNDECIDED | 0.898 [0.883, 0.914] BETTER |
| `SW` / `change-point` | 0.927 [0.913, 0.941] BETTER | 0.778 [0.755, 0.802] BETTER |
| `CRP` / `change-point` | 0.931 [0.917, 0.945] BETTER | 0.784 [0.761, 0.809] BETTER |
| `SW` / `CRP` | 0.996 [0.989, 1.002] UNDECIDED | 0.992 [0.986, 0.998] BETTER |

| cell | `change-point + T` / `change-point` | `CRP + T` / `CRP` | `POP` / `SW` | `POP` / `change-point + T` | `POP` / `CRP + T` | `CRP + T` / `change-point + T` | `SW` / `change-point` | `CRP` / `change-point` | `SW` / `CRP` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | 0.865 [0.833, 0.897] BETTER | 0.889 [0.855, 0.923] BETTER | 0.907 [0.870, 0.946] BETTER | 1.006 [0.983, 1.030] UNDECIDED | 1.015 [0.996, 1.034] UNDECIDED | 0.991 [0.973, 1.010] UNDECIDED | 0.959 [0.934, 0.984] BETTER | 0.965 [0.939, 0.991] BETTER | 0.994 [0.976, 1.013] UNDECIDED |
| Bc0 | 0.759 [0.735, 0.784] BETTER | 0.852 [0.834, 0.871] BETTER | 0.861 [0.843, 0.880] BETTER | 0.999 [0.990, 1.008] UNDECIDED | 1.003 [1.000, 1.007] UNDECIDED | 0.996 [0.987, 1.005] UNDECIDED | 0.881 [0.862, 0.900] BETTER | 0.887 [0.869, 0.906] BETTER | 0.993 [0.987, 0.999] BETTER |
| Dc0 | 0.692 [0.656, 0.730] BETTER | 0.751 [0.717, 0.786] BETTER | 0.751 [0.717, 0.786] BETTER | 1.023 [1.012, 1.034] WORSE | 1.000 [0.998, 1.002] UNDECIDED | 1.023 [1.013, 1.033] WORSE | 0.943 [0.913, 0.974] BETTER | 0.942 [0.913, 0.972] BETTER | 1.001 [0.998, 1.003] UNDECIDED |
| Ac10 | 0.881 [0.850, 0.914] BETTER | 0.926 [0.896, 0.957] BETTER | 0.924 [0.903, 0.946] BETTER | 0.961 [0.932, 0.991] BETTER | 0.997 [0.987, 1.007] UNDECIDED | 0.964 [0.934, 0.995] BETTER | 0.917 [0.881, 0.954] BETTER | 0.918 [0.882, 0.955] BETTER | 0.999 [0.984, 1.015] UNDECIDED |
| Bc10 | 0.796 [0.760, 0.835] BETTER | 0.903 [0.885, 0.922] BETTER | 0.916 [0.899, 0.933] BETTER | 0.891 [0.872, 0.909] BETTER | 0.996 [0.992, 1.001] UNDECIDED | 0.894 [0.876, 0.912] BETTER | 0.774 [0.740, 0.810] BETTER | 0.788 [0.753, 0.825] BETTER | 0.982 [0.975, 0.989] BETTER |
| Dc10 | 0.689 [0.655, 0.725] BETTER | 0.868 [0.825, 0.914] BETTER | 0.873 [0.828, 0.920] BETTER | 0.840 [0.809, 0.872] BETTER | 0.999 [0.993, 1.005] UNDECIDED | 0.841 [0.810, 0.873] BETTER | 0.663 [0.618, 0.711] BETTER | 0.667 [0.622, 0.716] BETTER | 0.993 [0.986, 1.000] UNDECIDED |

| cell | streams | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | 40 | 0.244 | 0.212 | 0.239 | 0.213 | 0.237 | 0.216 |
| Bc0 | 40 | 0.190 | 0.145 | 0.169 | 0.144 | 0.168 | 0.145 |
| Dc0 | 40 | 0.083 | 0.057 | 0.077 | 0.058 | 0.077 | 0.058 |
| Ac10 | 40 | 0.238 | 0.209 | 0.221 | 0.207 | 0.221 | 0.205 |
| Bc10 | 40 | 0.178 | 0.141 | 0.140 | 0.127 | 0.138 | 0.126 |
| Dc10 | 40 | 0.081 | 0.056 | 0.055 | 0.047 | 0.054 | 0.047 |

## The other scores, and the physical theta of the queue

RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  Mean RMSE, no claim.

| cell | score | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | FIRST | 0.254 | 0.224 | 0.246 | 0.222 | 0.244 | 0.225 |
| Bc0 | FIRST | 0.261 | 0.178 | 0.212 | 0.173 | 0.210 | 0.174 |
| Dc0 | FIRST | 0.155 | 0.098 | 0.140 | 0.099 | 0.140 | 0.099 |
| Dc0 | physical, ALL | 0.168 | 0.157 | 0.166 | 0.158 | 0.166 | 0.158 |
| Ac10 | RET | 0.215 | 0.195 | 0.193 | 0.186 | 0.190 | 0.182 |
| Ac10 | LATE | 0.185 | 0.145 | 0.157 | 0.146 | 0.156 | 0.141 |
| Ac10 | FIRST | 0.289 | 0.269 | 0.281 | 0.265 | 0.284 | 0.261 |
| Bc10 | RET | 0.230 | 0.160 | 0.134 | 0.127 | 0.129 | 0.124 |
| Bc10 | LATE | 0.135 | 0.109 | 0.090 | 0.084 | 0.087 | 0.083 |
| Bc10 | FIRST | 0.259 | 0.193 | 0.236 | 0.191 | 0.233 | 0.191 |
| Dc10 | RET | 0.142 | 0.085 | 0.056 | 0.055 | 0.055 | 0.055 |
| Dc10 | LATE | 0.035 | 0.029 | 0.023 | 0.022 | 0.023 | 0.022 |
| Dc10 | FIRST | 0.154 | 0.108 | 0.141 | 0.109 | 0.141 | 0.109 |
| Dc10 | physical, ALL | 0.169 | 0.157 | 0.158 | 0.155 | 0.158 | 0.155 |

## Evidence and labels, no claim

Log density of the whole stream, in nats, above `change-point`.  `merged`: new products that got the label of another one; `found`: returns that found theirs; by the heaviest history at the end.  `CRP` can jump to the label it has: that is a change of its model without a change of theta.

| cell | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- |
| Ac0 | 0.0 | 13.5 | 5.7 | 17.4 | 8.1 | 18.4 |
| Bc0 | 0.0 | 46.5 | 16.0 | 48.2 | 18.0 | 48.2 |
| Dc0 | 0.0 | 40.4 | -1.5 | 38.4 | -1.4 | 38.5 |
| Ac10 | 0.0 | 9.8 | 15.2 | 24.1 | 19.2 | 26.6 |
| Bc10 | 0.0 | 40.2 | 56.4 | 70.7 | 60.0 | 72.5 |
| Dc10 | 0.0 | 44.2 | 80.8 | 90.9 | 82.7 | 91.9 |

| cell | what | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | merged | 0.92 | 0.72 | 0.93 | 0.81 | 0.93 | 0.80 |
| Ac0 | found | - | - | - | - | - | - |
| Ac0 | labels | 3.25 | 8.53 | 3.11 | 6.15 | 3.18 | 6.09 |
| Bc0 | merged | 0.49 | 0.35 | 0.69 | 0.47 | 0.70 | 0.50 |
| Bc0 | found | - | - | - | - | - | - |
| Bc0 | labels | 9.68 | 14.14 | 6.25 | 11.13 | 6.31 | 10.88 |
| Dc0 | merged | 0.03 | 0.02 | 0.05 | 0.03 | 0.05 | 0.02 |
| Dc0 | found | - | - | - | - | - | - |
| Dc0 | labels | 15.15 | 15.80 | 14.85 | 15.63 | 14.85 | 15.67 |
| Ac10 | merged | 0.93 | 0.80 | 0.82 | 0.72 | 0.78 | 0.72 |
| Ac10 | found | 0.75 | 0.40 | 0.85 | 0.74 | 0.84 | 0.76 |
| Ac10 | labels | 2.57 | 6.90 | 2.62 | 3.80 | 2.60 | 3.55 |
| Bc10 | merged | 0.55 | 0.38 | 0.46 | 0.40 | 0.49 | 0.40 |
| Bc10 | found | 0.26 | 0.11 | 0.91 | 0.89 | 0.91 | 0.89 |
| Bc10 | labels | 7.88 | 13.04 | 3.71 | 4.52 | 3.70 | 4.41 |
| Dc10 | merged | 0.04 | 0.02 | 0.04 | 0.04 | 0.03 | 0.02 |
| Dc10 | found | 0.01 | 0.00 | 0.98 | 0.97 | 0.98 | 0.97 |
| Dc10 | labels | 14.83 | 15.66 | 5.19 | 5.53 | 5.19 | 5.45 |

## Budget

The same particles for all: histories, points of a cloud, places for a new label.  Effective number of histories, mean; processor seconds of a run.

| cell | what | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | histories | 6 | 27 | 16 | 25 | 19 | 25 |
| Ac0 | seconds | 14 | 15 | 15 | 19 | 40 | 33 |
| Bc0 | histories | 14 | 44 | 21 | 35 | 19 | 33 |
| Bc0 | seconds | 9 | 10 | 14 | 15 | 31 | 23 |
| Dc0 | histories | 4 | 9 | 5 | 10 | 5 | 9 |
| Dc0 | seconds | 17 | 18 | 14 | 16 | 37 | 27 |
| Ac10 | histories | 5 | 20 | 21 | 27 | 25 | 27 |
| Ac10 | seconds | 15 | 15 | 13 | 17 | 38 | 35 |
| Bc10 | histories | 10 | 37 | 36 | 42 | 35 | 40 |
| Bc10 | seconds | 10 | 10 | 12 | 15 | 31 | 29 |
| Dc10 | histories | 4 | 9 | 24 | 27 | 13 | 17 |
| Dc10 | seconds | 17 | 18 | 11 | 14 | 40 | 35 |

## The cap, and what theta is

The thetas are screened: one (in D a product) outside 0.2 to 2.8, within 0.15 of another in every coordinate, or not identified is drawn again, so they are not quite normal.  In D the law draws the PRODUCT, and theta is its projection, where the simulator fits it best.

**The cap of 48 labels.** A history that has them can open no other, and `change-point` loses the mass of its change there.  The most labels of any history; runs in which a history had 48 before some batch; batches, over all runs, before which such histories weighed 1 % or more.

| cell | what | `change-point` | `change-point + T` | `CRP` | `CRP + T` | `SW` | `POP` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ac0 | most | 14 | 26 | 10 | 21 | 9 | 20 |
| Ac0 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Ac0 | batches | 0 | 0 | 0 | 0 | 0 | 0 |
| Bc0 | most | 19 | 26 | 12 | 20 | 13 | 21 |
| Bc0 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Bc0 | batches | 0 | 0 | 0 | 0 | 0 | 0 |
| Dc0 | most | 20 | 26 | 19 | 23 | 19 | 24 |
| Dc0 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Dc0 | batches | 0 | 0 | 0 | 0 | 0 | 0 |
| Ac10 | most | 18 | 23 | 10 | 13 | 10 | 12 |
| Ac10 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Ac10 | batches | 0 | 0 | 0 | 0 | 0 | 0 |
| Bc10 | most | 19 | 28 | 8 | 15 | 8 | 13 |
| Bc10 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Bc10 | batches | 0 | 0 | 0 | 0 | 0 | 0 |
| Dc10 | most | 19 | 23 | 9 | 12 | 9 | 12 |
| Dc10 | runs at the cap | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| Dc10 | batches | 0 | 0 | 0 | 0 | 0 | 0 |

## What may not be said

That these are the authors' programs: both models were put into our filter, with our likelihood, variance and births; the specification lists every change.  That the births from the population law are part of the published models.  That products are alike in real plants: every cell here has products alike.  The two cells of a family share inputs, noise and the simulator's error.  Two of three families are ours.  Not that two arms are equal where neither is better, unless the interval lies within 3 %.  A claim after the one where the order ends is not made.
