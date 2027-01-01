**3 OF 3 CLAIMS SHOWN, CRP + T / CRP, on the mean over the three families.  (1) SHOWN: where the products are most alike (rho 0.97), births from the population law lower the error by more than 5 %, though every product alone (in D the physical one) follows the uniform law: 0.866 [0.847, 0.886].  (2) SHOWN: where the products have nothing to do with each other (rho 0), a loss above 3 % is excluded, for the mean and not for every cell: 1.005 [1.001, 1.010].  (3) SHOWN: the gain is larger at rho 0.97 than at rho 0: 0.862 [0.843, 0.881].**

**KILL RULES.  K1, claim 1 not shown: no.  K2, claim 2 not shown: no.  K3, claim 3 not shown: no.  Not shown is not shown to be absent.**

**SHAPE, CRP + T / CRP, on the mean over the three families, paired by stream: rho 0.85 over rho 0.97 0.938 [0.915, 0.963]; rho 0.85 over rho 0.5 0.879 [0.858, 0.900].  The gain is largest in between.  No optimum is located and no cause is shown.**

**HARM on ALL: CRP + T IS WORSE at 2 of 24 places: 3r0 / CRP 1.01; 5r0 / CRP 1.01.  Single intervals, not adjusted for their number.**

# v5.49: where the gain of the population births ends

Specification: docs/notes/v549_spec.md.  Commit 194da6b3c3d0, key 64d8a150f044.  14.3 processor hours of test jobs.  Every product alone is uniform on the box (D: the physical product, not its projection); rho is how alike the products of a stream are.  `CRP`: births from the uniform law; `+ T`: from the population law too, with a learned share, or `half` the births.  Families 3 and 5: the additive simulator with that many parameters; D: the queue.  Ratios below 1 favour the first arm.

## The map: RMSE of theta on ALL, mean over the three families

The middle values of rho describe; no claim rests on them, nor on `half`.

| compared | rho 0 | rho 0.5 | rho 0.85 | rho 0.97 | rho 0.97 over rho 0 |
| --- | --- | --- | --- | --- | --- |
| `CRP + T` / `CRP` | 1.005 [1.001, 1.010] WORSE | 0.925 [0.908, 0.941] BETTER | 0.813 [0.792, 0.834] BETTER | 0.866 [0.847, 0.886] BETTER | 0.862 [0.843, 0.881] BETTER |
| `CRP + T half` / `CRP` | 1.008 [1.002, 1.014] WORSE | 0.931 [0.918, 0.945] BETTER | 0.855 [0.838, 0.872] BETTER | 0.885 [0.868, 0.902] BETTER | 0.878 [0.860, 0.896] BETTER |
| `CRP + T` / `CRP + T half` | 0.997 [0.994, 1.000] UNDECIDED | 0.993 [0.987, 0.999] BETTER | 0.951 [0.942, 0.959] BETTER | 0.979 [0.972, 0.985] BETTER | 0.982 [0.975, 0.989] BETTER |

### The additive simulator and the queue apart

`CRP + T` / `CRP`.  In 3 and 5 theta itself has the uniform law that the plain filter assumes; in D its projection does not.

| families | rho 0 | rho 0.5 | rho 0.85 | rho 0.97 |
| --- | --- | --- | --- | --- |
| 3 and 5 | 1.010 [1.007, 1.013] WORSE | 0.936 [0.923, 0.948] BETTER | 0.830 [0.813, 0.847] BETTER | 0.912 [0.892, 0.932] BETTER |
| D | 0.996 [0.985, 1.008] UNDECIDED | 0.903 [0.861, 0.947] BETTER | 0.779 [0.727, 0.834] BETTER | 0.782 [0.742, 0.824] BETTER |

### Shape: the gain at one rho over the gain at another

`CRP + T` / `CRP`, paired by stream; below 1: the gain at the first is larger.

| compared | mean | 3 | 5 | D |
| --- | --- | --- | --- | --- |
| rho 0.85 over rho 0.97 | 0.938 [0.915, 0.963] | 0.924 [0.893, 0.955] | 0.898 [0.875, 0.921] | 0.996 [0.933, 1.064] |
| rho 0.85 over rho 0.5 | 0.879 [0.858, 0.900] | 0.905 [0.874, 0.937] | 0.869 [0.834, 0.906] | 0.863 [0.821, 0.906] |

### By family

| family | compared | rho 0 | rho 0.5 | rho 0.85 | rho 0.97 |
| --- | --- | --- | --- | --- | --- |
| 3 | `CRP + T` / `CRP` | 1.012 [1.008, 1.017] WORSE | 0.923 [0.903, 0.944] BETTER | 0.835 [0.816, 0.855] BETTER | 0.904 [0.872, 0.938] BETTER |
| 3 | `CRP + T half` / `CRP` | 1.024 [1.017, 1.031] WORSE | 0.934 [0.920, 0.948] BETTER | 0.883 [0.869, 0.897] BETTER | 0.921 [0.894, 0.949] BETTER |
| 3 | `CRP + T` / `CRP + T half` | 0.989 [0.985, 0.993] BETTER | 0.988 [0.978, 0.998] BETTER | 0.946 [0.934, 0.957] BETTER | 0.982 [0.971, 0.992] BETTER |
| 5 | `CRP + T` / `CRP` | 1.007 [1.003, 1.011] WORSE | 0.949 [0.934, 0.964] BETTER | 0.825 [0.797, 0.854] BETTER | 0.919 [0.895, 0.943] BETTER |
| 5 | `CRP + T half` / `CRP` | 1.011 [1.004, 1.018] WORSE | 0.948 [0.935, 0.961] BETTER | 0.864 [0.841, 0.888] BETTER | 0.930 [0.913, 0.948] BETTER |
| 5 | `CRP + T` / `CRP + T half` | 0.996 [0.991, 1.002] UNDECIDED | 1.001 [0.993, 1.009] UNDECIDED | 0.954 [0.943, 0.966] BETTER | 0.988 [0.975, 1.001] UNDECIDED |
| D | `CRP + T` / `CRP` | 0.996 [0.985, 1.008] UNDECIDED | 0.903 [0.861, 0.947] BETTER | 0.779 [0.727, 0.834] BETTER | 0.782 [0.742, 0.824] BETTER |
| D | `CRP + T half` / `CRP` | 0.991 [0.976, 1.006] UNDECIDED | 0.913 [0.878, 0.949] BETTER | 0.818 [0.777, 0.862] BETTER | 0.809 [0.771, 0.848] BETTER |
| D | `CRP + T` / `CRP + T half` | 1.006 [0.999, 1.013] UNDECIDED | 0.990 [0.978, 1.001] UNDECIDED | 0.952 [0.932, 0.973] BETTER | 0.967 [0.955, 0.978] BETTER |

### By the number of regimes before

The errors in the batches of regimes with so many before them.  No claim.

| regimes before | compared | rho 0 | rho 0.5 | rho 0.85 | rho 0.97 |
| --- | --- | --- | --- | --- | --- |
| 1-3 | `CRP + T` / `CRP` | 1.011 [0.999, 1.022] UNDECIDED | 0.966 [0.943, 0.989] BETTER | 0.867 [0.840, 0.895] BETTER | 0.878 [0.850, 0.906] BETTER |
| 1-3 | `CRP + T half` / `CRP` | 1.013 [1.000, 1.027] UNDECIDED | 0.964 [0.942, 0.986] BETTER | 0.883 [0.858, 0.908] BETTER | 0.884 [0.859, 0.911] BETTER |
| 1-3 | `CRP + T` / `CRP + T half` | 0.998 [0.992, 1.003] UNDECIDED | 1.002 [0.998, 1.007] UNDECIDED | 0.982 [0.974, 0.989] BETTER | 0.992 [0.986, 0.999] BETTER |
| 4-7 | `CRP + T` / `CRP` | 1.004 [0.991, 1.016] UNDECIDED | 0.930 [0.906, 0.954] BETTER | 0.816 [0.786, 0.847] BETTER | 0.878 [0.851, 0.906] BETTER |
| 4-7 | `CRP + T half` / `CRP` | 1.016 [1.003, 1.030] WORSE | 0.931 [0.910, 0.954] BETTER | 0.855 [0.830, 0.880] BETTER | 0.899 [0.875, 0.923] BETTER |
| 4-7 | `CRP + T` / `CRP + T half` | 0.987 [0.980, 0.995] BETTER | 0.998 [0.991, 1.005] UNDECIDED | 0.955 [0.943, 0.968] BETTER | 0.977 [0.967, 0.987] BETTER |
| 8-14 | `CRP + T` / `CRP` | 1.004 [0.998, 1.010] UNDECIDED | 0.899 [0.875, 0.924] BETTER | 0.749 [0.722, 0.777] BETTER | 0.825 [0.795, 0.857] BETTER |
| 8-14 | `CRP + T half` / `CRP` | 1.005 [0.996, 1.014] UNDECIDED | 0.912 [0.894, 0.931] BETTER | 0.818 [0.797, 0.840] BETTER | 0.856 [0.828, 0.884] BETTER |
| 8-14 | `CRP + T` / `CRP + T half` | 0.999 [0.993, 1.005] UNDECIDED | 0.986 [0.975, 0.997] BETTER | 0.915 [0.901, 0.929] BETTER | 0.964 [0.952, 0.977] BETTER |

### Mean RMSE

| cell | streams | `CRP`, ALL | `CRP + T half`, ALL | `CRP + T`, ALL | `CRP`, 1-3 | `CRP + T half`, 1-3 | `CRP + T`, 1-3 | `CRP`, 4-7 | `CRP + T half`, 4-7 | `CRP + T`, 4-7 | `CRP`, 8-14 | `CRP + T half`, 8-14 | `CRP + T`, 8-14 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3r0 | 32 | 0.465 | 0.476 | 0.470 | 0.438 | 0.450 | 0.448 | 0.444 | 0.457 | 0.449 | 0.486 | 0.496 | 0.490 |
| 5r0 | 32 | 0.616 | 0.623 | 0.620 | 0.614 | 0.631 | 0.631 | 0.596 | 0.602 | 0.597 | 0.624 | 0.628 | 0.625 |
| Dr0 | 32 | 0.133 | 0.132 | 0.132 | 0.135 | 0.132 | 0.133 | 0.101 | 0.101 | 0.100 | 0.133 | 0.131 | 0.133 |
| 3r50 | 32 | 0.428 | 0.400 | 0.395 | 0.393 | 0.376 | 0.376 | 0.401 | 0.372 | 0.370 | 0.445 | 0.407 | 0.399 |
| 5r50 | 32 | 0.568 | 0.537 | 0.538 | 0.580 | 0.566 | 0.569 | 0.557 | 0.520 | 0.524 | 0.554 | 0.514 | 0.513 |
| Dr50 | 32 | 0.125 | 0.114 | 0.114 | 0.109 | 0.103 | 0.103 | 0.098 | 0.092 | 0.091 | 0.124 | 0.110 | 0.109 |
| 3r85 | 32 | 0.311 | 0.275 | 0.261 | 0.305 | 0.270 | 0.265 | 0.293 | 0.250 | 0.239 | 0.283 | 0.243 | 0.217 |
| 5r85 | 32 | 0.440 | 0.381 | 0.365 | 0.472 | 0.418 | 0.409 | 0.408 | 0.345 | 0.328 | 0.401 | 0.330 | 0.307 |
| Dr85 | 32 | 0.115 | 0.095 | 0.090 | 0.105 | 0.090 | 0.088 | 0.101 | 0.085 | 0.082 | 0.108 | 0.083 | 0.076 |
| 3r97 | 32 | 0.206 | 0.190 | 0.187 | 0.196 | 0.173 | 0.171 | 0.164 | 0.153 | 0.149 | 0.151 | 0.132 | 0.128 |
| 5r97 | 32 | 0.263 | 0.246 | 0.244 | 0.263 | 0.237 | 0.238 | 0.202 | 0.183 | 0.183 | 0.182 | 0.162 | 0.155 |
| Dr97 | 32 | 0.089 | 0.072 | 0.070 | 0.084 | 0.069 | 0.068 | 0.078 | 0.065 | 0.062 | 0.080 | 0.062 | 0.060 |

## What the streams are

Spread: sd of the products of a stream, mean over the coordinates: of theta, and of what the law drew (the same but for D).  Moved: RMS distance of theta from what was drawn.  Edge: share of products with a coordinate of theta within 0.01 of the box's side.  Told: the residual variance about f at theta.

| cell | spread of theta | spread drawn | moved | edge | told |
| --- | --- | --- | --- | --- | --- |
| 3r0 | 0.855 | 0.855 | 0.000 | 0.019 | 0.139 |
| 5r0 | 0.865 | 0.865 | 0.000 | 0.035 | 0.139 |
| Dr0 | 0.851 | 0.860 | 0.132 | 0.077 | 0.093 |
| 3r50 | 0.587 | 0.587 | 0.000 | 0.031 | 0.139 |
| 5r50 | 0.609 | 0.609 | 0.000 | 0.029 | 0.138 |
| Dr50 | 0.607 | 0.613 | 0.134 | 0.065 | 0.084 |
| 3r85 | 0.307 | 0.307 | 0.000 | 0.006 | 0.138 |
| 5r85 | 0.323 | 0.323 | 0.000 | 0.035 | 0.137 |
| Dr85 | 0.332 | 0.335 | 0.136 | 0.069 | 0.078 |
| 3r97 | 0.134 | 0.134 | 0.000 | 0.002 | 0.138 |
| 5r97 | 0.142 | 0.142 | 0.000 | 0.033 | 0.136 |
| Dr97 | 0.149 | 0.150 | 0.137 | 0.069 | 0.076 |

## Labels and the share, no claim

`merged`: new products whose most frequent label, in the heaviest history at the end, was that of an earlier one.  There are 15 products.  Share: the chance that the next new label comes from T, at the end.

| cell | `CRP`, merged | `CRP + T half`, merged | `CRP + T`, merged | `CRP`, labels | `CRP + T half`, labels | `CRP + T`, labels | learned share |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3r0 | 0.16 | 0.17 | 0.16 | 16.36 | 16.52 | 16.27 | 0.24 |
| 5r0 | 0.15 | 0.16 | 0.17 | 18.10 | 18.23 | 18.14 | 0.20 |
| Dr0 | 0.01 | 0.01 | 0.01 | 16.06 | 16.07 | 16.05 | 0.22 |
| 3r50 | 0.24 | 0.25 | 0.22 | 14.99 | 15.66 | 15.82 | 0.65 |
| 5r50 | 0.25 | 0.20 | 0.21 | 16.59 | 17.05 | 17.28 | 0.54 |
| Dr50 | 0.02 | 0.03 | 0.02 | 15.97 | 16.16 | 16.17 | 0.62 |
| 3r85 | 0.58 | 0.50 | 0.44 | 9.30 | 11.49 | 12.41 | 0.86 |
| 5r85 | 0.54 | 0.41 | 0.39 | 10.80 | 13.05 | 14.19 | 0.87 |
| Dr85 | 0.10 | 0.09 | 0.08 | 14.56 | 15.11 | 15.40 | 0.90 |
| 3r97 | 0.89 | 0.84 | 0.83 | 3.67 | 4.70 | 5.18 | 0.74 |
| 5r97 | 0.92 | 0.85 | 0.85 | 3.01 | 4.38 | 4.88 | 0.74 |
| Dr97 | 0.41 | 0.32 | 0.31 | 10.33 | 12.07 | 12.68 | 0.91 |

## Missed changes

The chance that the filter gives to NO change, after the first batch of a new regime has been seen, mean over the 14 true changes and the runs; beside it the merged share.  A change that the CRP makes back to its own label counts as a change here; its odds against no change are at most those of the hazard.  `told` knows the changes.

| cell | `CRP`, no change | `CRP + T half`, no change | `CRP + T`, no change | `change-point`, no change | `change-point + T`, no change | `CRP`, merged | `CRP + T half`, merged | `CRP + T`, merged | `change-point`, merged | `change-point + T`, merged |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3r0 | 0.46 | 0.46 | 0.46 | - | - | 0.16 | 0.17 | 0.16 | - | - |
| 5r0 | 0.54 | 0.54 | 0.54 | - | - | 0.15 | 0.16 | 0.17 | - | - |
| Dr0 | 0.03 | 0.03 | 0.03 | - | - | 0.01 | 0.01 | 0.01 | - | - |
| 3r50 | 0.51 | 0.51 | 0.51 | - | - | 0.24 | 0.25 | 0.22 | - | - |
| 5r50 | 0.57 | 0.57 | 0.57 | - | - | 0.25 | 0.20 | 0.21 | - | - |
| Dr50 | 0.04 | 0.04 | 0.04 | - | - | 0.02 | 0.03 | 0.02 | - | - |
| 3r85 | 0.66 | 0.65 | 0.65 | 0.68 | 0.66 | 0.58 | 0.50 | 0.44 | 0.39 | 0.34 |
| 5r85 | 0.69 | 0.67 | 0.67 | 0.71 | 0.67 | 0.54 | 0.41 | 0.39 | 0.41 | 0.32 |
| Dr85 | 0.15 | 0.13 | 0.13 | 0.18 | 0.14 | 0.10 | 0.09 | 0.08 | 0.04 | 0.04 |
| 3r97 | 0.87 | 0.87 | 0.86 | 0.92 | 0.89 | 0.89 | 0.84 | 0.83 | 0.81 | 0.71 |
| 5r97 | 0.91 | 0.90 | 0.89 | 0.95 | 0.92 | 0.92 | 0.85 | 0.85 | 0.89 | 0.80 |
| Dr97 | 0.44 | 0.41 | 0.40 | 0.52 | 0.43 | 0.41 | 0.32 | 0.31 | 0.22 | 0.19 |

## Controls at two rho, no claim

`CRP` can learn from an earlier product by merging with it or by missing the change.  `change-point` can only miss changes; `told` is given the true changes and opens a new label at each, so that only the law T carries anything over (and the variance, as in all arms).

| compared | rho 0.85, mean | rho 0.85, 3 | rho 0.85, 5 | rho 0.85, D | rho 0.97, mean | rho 0.97, 3 | rho 0.97, 5 | rho 0.97, D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `CRP + T` / `CRP` | 0.813 [0.792, 0.834] BETTER | 0.835 [0.816, 0.855] BETTER | 0.825 [0.797, 0.854] BETTER | 0.779 [0.727, 0.834] BETTER | 0.866 [0.847, 0.886] BETTER | 0.904 [0.872, 0.938] BETTER | 0.919 [0.895, 0.943] BETTER | 0.782 [0.742, 0.824] BETTER |
| `change-point + T` / `change-point` | 0.740 [0.718, 0.762] BETTER | 0.738 [0.715, 0.761] BETTER | 0.754 [0.723, 0.786] BETTER | 0.727 [0.674, 0.784] BETTER | 0.786 [0.759, 0.813] BETTER | 0.821 [0.780, 0.865] BETTER | 0.872 [0.834, 0.912] BETTER | 0.677 [0.625, 0.733] BETTER |
| `told + T` / `told` | 0.641 [0.615, 0.668] BETTER | 0.596 [0.558, 0.635] BETTER | 0.640 [0.608, 0.674] BETTER | 0.691 [0.628, 0.759] BETTER | 0.514 [0.492, 0.536] BETTER | 0.481 [0.455, 0.509] BETTER | 0.496 [0.464, 0.530] BETTER | 0.567 [0.515, 0.625] BETTER |
| `told` / `CRP` | 1.227 [1.176, 1.280] WORSE | 1.384 [1.274, 1.504] WORSE | 1.306 [1.207, 1.413] WORSE | 1.022 [0.962, 1.086] UNDECIDED | 1.801 [1.711, 1.895] WORSE | 2.130 [1.947, 2.329] WORSE | 2.236 [2.070, 2.415] WORSE | 1.226 [1.105, 1.360] WORSE |
| `told + T` / `CRP + T` | 0.968 [0.945, 0.991] BETTER | 0.987 [0.950, 1.026] UNDECIDED | 1.013 [0.973, 1.055] UNDECIDED | 0.906 [0.864, 0.951] BETTER | 1.068 [1.033, 1.103] WORSE | 1.134 [1.075, 1.196] WORSE | 1.207 [1.126, 1.295] WORSE | 0.889 [0.846, 0.935] BETTER |

The gain from T with the CRP's transitions over the gain from T in a control, paired by stream; above 1: T gains less with the CRP.

| control | rho 0.85 | rho 0.97 |
| --- | --- | --- |
| `change-point` | 1.099 [1.081, 1.117] | 1.102 [1.075, 1.130] |
| `told` | 1.268 [1.229, 1.308] | 1.686 [1.622, 1.753] |

The gain at rho 0.85 over the gain at rho 0.97, paired by stream.

| transitions | mean | 3 | 5 | D |
| --- | --- | --- | --- | --- |
| `CRP` | 0.938 [0.915, 0.963] | 0.924 [0.893, 0.955] | 0.898 [0.875, 0.921] | 0.996 [0.933, 1.064] |
| `change-point` | 0.941 [0.912, 0.972] | 0.898 [0.852, 0.946] | 0.864 [0.821, 0.910] | 1.074 [1.007, 1.146] |
| `told` | 1.248 [1.216, 1.280] | 1.237 [1.188, 1.288] | 1.290 [1.226, 1.357] | 1.218 [1.165, 1.274] |

| cell, mean RMSE | `CRP` | `CRP + T half` | `CRP + T` | `change-point` | `change-point + T` | `told` | `told + T` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3r85 | 0.311 | 0.275 | 0.261 | 0.366 | 0.270 | 0.441 | 0.259 |
| 5r85 | 0.440 | 0.381 | 0.365 | 0.491 | 0.373 | 0.579 | 0.372 |
| Dr85 | 0.115 | 0.095 | 0.090 | 0.124 | 0.090 | 0.118 | 0.081 |
| 3r97 | 0.206 | 0.190 | 0.187 | 0.243 | 0.199 | 0.448 | 0.216 |
| 5r97 | 0.263 | 0.246 | 0.244 | 0.289 | 0.253 | 0.592 | 0.305 |
| Dr97 | 0.089 | 0.072 | 0.070 | 0.102 | 0.069 | 0.111 | 0.062 |

## The queue against the physical products, no claim

| cell | `CRP` | `CRP + T half` | `CRP + T` | `CRP + T` / `CRP` |
| --- | --- | --- | --- | --- |
| Dr0 | 0.188 | 0.187 | 0.188 | 0.998 [0.993, 1.004] UNDECIDED |
| Dr50 | 0.185 | 0.178 | 0.178 | 0.963 [0.949, 0.978] BETTER |
| Dr85 | 0.181 | 0.169 | 0.166 | 0.920 [0.896, 0.945] BETTER |
| Dr97 | 0.165 | 0.156 | 0.155 | 0.940 [0.923, 0.957] BETTER |

## Evidence, budget

Log density of the stream above `CRP`, in nats; effective histories; processor seconds of a run; the most labels of any history, of 48 at most, and the batches, over all runs, before which histories at that cap weighed 1 % or more.

| cell | `CRP`, evidence | `CRP + T half`, evidence | `CRP + T`, evidence | `CRP`, histories | `CRP + T half`, histories | `CRP + T`, histories | `CRP`, seconds | `CRP + T half`, seconds | `CRP + T`, seconds | `CRP`, most labels | `CRP + T half`, most labels | `CRP + T`, most labels | `CRP`, batches at the cap | `CRP + T half`, batches at the cap | `CRP + T`, batches at the cap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3r0 | 0.0 | -1.7 | -0.9 | 31 | 48 | 43 | 10 | 10 | 10 | 25 | 26 | 27 | 0 | 0 | 0 |
| 5r0 | 0.0 | -1.9 | -1.0 | 43 | 48 | 45 | 13 | 14 | 14 | 32 | 32 | 30 | 0 | 0 | 0 |
| Dr0 | 0.0 | -1.6 | -0.9 | 3 | 56 | 24 | 11 | 10 | 10 | 21 | 20 | 22 | 0 | 0 | 0 |
| 3r50 | 0.0 | 4.5 | 4.6 | 30 | 47 | 46 | 11 | 11 | 11 | 26 | 27 | 28 | 0 | 0 | 0 |
| 5r50 | 0.0 | 4.8 | 4.5 | 34 | 45 | 44 | 14 | 15 | 15 | 27 | 28 | 33 | 0 | 0 | 0 |
| Dr50 | 0.0 | 5.1 | 5.3 | 4 | 56 | 41 | 11 | 10 | 10 | 23 | 24 | 24 | 0 | 0 | 0 |
| 3r85 | 0.0 | 8.7 | 10.9 | 27 | 38 | 39 | 12 | 13 | 12 | 21 | 25 | 25 | 0 | 0 | 0 |
| 5r85 | 0.0 | 15.3 | 17.9 | 25 | 37 | 39 | 16 | 16 | 16 | 24 | 28 | 30 | 0 | 0 | 0 |
| Dr85 | 0.0 | 17.5 | 21.8 | 5 | 36 | 14 | 14 | 13 | 14 | 21 | 22 | 25 | 0 | 0 | 0 |
| 3r97 | 0.0 | 4.6 | 5.7 | 25 | 28 | 29 | 13 | 14 | 14 | 12 | 19 | 19 | 0 | 0 | 0 |
| 5r97 | 0.0 | 6.5 | 8.0 | 16 | 20 | 20 | 16 | 18 | 18 | 10 | 16 | 18 | 0 | 0 | 0 |
| Dr97 | 0.0 | 23.8 | 28.4 | 13 | 23 | 19 | 25 | 24 | 24 | 18 | 22 | 24 | 0 | 0 | 0 |

## What may not be said

That a single product's law matters here: it is the same in every cell.  That rho is known in a plant.  That T is the right law: the products are not Student's t, and near a side of the box they lie closer together than T can learn.  Anything of products that return: none does.  That dimension alone makes the difference between families 3 and 5: the additive simulator with more parameters is another problem.  Two of the three families are one simulator.  That something is absent because it is not shown.  Where the gain has its optimum, or why: the controls describe.
