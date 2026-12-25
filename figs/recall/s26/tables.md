# v5.26: a network that returns theta directly, beside the emulator

Exploratory and descriptive: nothing passes or fails, limits fixed before the run. The comparison is one of complete procedures: only FWD and A read their noise scale from the current batch; INV10 against FWD10 differs only in form. INV0 assumes that the plant is the simulator without noise, INV10 the noise 0.10, which is the old emulator's error on held-out simulator rows and not a noise measured at the plant. A historical exploratory evaluation with frozen models: no response of the plant trained a network, but the plant's inputs and levels were known to the designer and the pilots. Nobody is given a change point.

An inverse network's ratio is trained at whole minutes; between them it is an interpolation learned by the network. Dividing a batch's sum by T_N is empirical tempering: rho is no estimate of a correlation. The plant's levels are whole minutes too, the values at which every network here was trained. Possible stronger inverse models, named and not built: Deep Sets on resampled batches of simulator rows; a mixture density integrated over whole-minute bins.

D = RMSE of the second arm minus RMSE of the first, paired by training draw and run: above 0 the first arm has the smaller error. Clear: |mean D| >= 0.05 min and at least four of the five training draws of its sign; level: |mean D| <= 0.02 min; otherwise unclear. PAPER is one physical stream in its order (runs = particle seeds), R4 a redraw of the same rows (runs = streams). Where the particles of an arm miss its grid filter by more than 0.02 min (mean RMSE) in a training draw, the comparisons of that arm in that draw are read on the grid filter for both arms and carry the words "grid, not read with particles".

## The readings

### Reading 3: one batch alone with the inverse model against the forward model with the filter: can the filter be dispensed with?

- PAPER (decides): **One batch alone with the inverse model INV0 is better than the forward model with the filter: INV0 alone against FWD free. One batch alone with the inverse model INV10 against the forward model with the filter (INV10 alone against FWD free): level.** Over 10-25 min only: One batch alone with the inverse model INV0 against the forward model with the filter (INV0 alone against FWD free): level. The forward model with the filter is better than one batch alone with the inverse model INV10 (FWD free against INV10 alone), but not than both inverse models.
- R4 (printed, decides nothing): **One batch alone with the inverse model INV0 against the forward model with the filter (INV0 alone against FWD free): unclear. The forward model with the filter is better than one batch alone with the inverse model INV10 (FWD free against INV10 alone), but not than both inverse models.** Over 10-25 min only: The forward model with the filter is better than one batch alone with the inverse model: FWD free is clear against both INV0 alone and INV10 alone.
- One batch alone with NAIVE, one number per row and their mean, against the forward model with the filter (NAIVE alone against FWD free): PAPER clear (FWD free has the smaller error); R4 clear (FWD free has the smaller error).

| stream | batches | comparison | mean D, min | D_1 .. D_5 | SD over the training draws | SD over the runs (how many) | word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAPER | all batches | INV0 alone against FWD free | +0.168 | +0.112 +0.131 +0.642 +0.014 -0.058 | 0.276 | 0.004 (3) | clear: INV0 alone |
| PAPER | all batches | INV10 alone against FWD free | -0.017 | -0.006 -0.118 +0.477 -0.248 -0.188 | 0.290 | 0.004 (3) | level |
| PAPER | all batches | NAIVE alone against FWD free (beside) | -3.558 | -3.518 -3.735 -2.997 -3.696 -3.844 | 0.335 | 0.004 (3) | clear: FWD free |
| PAPER | 10-25 min | INV0 alone against FWD free | +0.015 | +0.016 +0.042 +0.027 +0.015 -0.022 | 0.024 | 0.001 (3) | level |
| PAPER | 10-25 min | INV10 alone against FWD free | -0.119 | -0.126 -0.102 -0.066 -0.137 -0.165 | 0.038 | 0.001 (3) | clear: FWD free |
| PAPER | 10-25 min | NAIVE alone against FWD free (beside) | -2.187 | -2.510 -1.993 -1.966 -2.239 -2.228 | 0.221 | 0.001 (3) | clear: FWD free |
| R4 | all batches | INV0 alone against FWD free | -0.046 | +0.081 -0.134 +0.139 -0.150 -0.165 | 0.144 | 0.049 (3) | unclear |
| R4 | all batches | INV10 alone against FWD free | -0.730 | -0.602 -0.758 -0.444 -0.981 -0.866 | 0.212 | 0.198 (3) | clear: FWD free |
| R4 | all batches | NAIVE alone against FWD free (beside) | -4.057 | -3.952 -4.135 -3.773 -4.191 -4.235 | 0.192 | 0.073 (3) | clear: FWD free |
| R4 | 10-25 min | INV0 alone against FWD free | -0.204 | -0.136 -0.169 -0.191 -0.237 -0.286 | 0.059 | 0.083 (3) | clear: FWD free |
| R4 | 10-25 min | INV10 alone against FWD free | -0.580 | -0.602 -0.521 -0.326 -0.737 -0.714 | 0.167 | 0.286 (3) | clear: FWD free |
| R4 | 10-25 min | NAIVE alone against FWD free (beside) | -2.580 | -2.864 -2.386 -2.413 -2.641 -2.598 | 0.194 | 0.045 (3) | clear: FWD free |

### Reading 1: inverse against forward, both in the filter

- PAPER (decides): **No clear difference against FWD free: INV0 free unclear, INV10 free level.** Over 10-25 min only: INV0 free against FWD free: level. FWD free is better than INV10 free, but not than both inverse models.
- R4 (printed, decides nothing): **The inverse model INV0 is better: INV0 free against FWD free. FWD free is better than INV10 free, but not than both inverse models.** Over 10-25 min only: INV0 free against FWD free: level. FWD free is better than INV10 free, but not than both inverse models.

| stream | batches | comparison | mean D, min | D_1 .. D_5 | SD over the training draws | SD over the runs (how many) | word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAPER | all batches | INV0 free against FWD free | +0.134 | +0.003 +0.180 +0.671 -0.091 -0.095 | 0.320 | 0.006 (3) | unclear |
| PAPER | all batches | INV10 free against FWD free | +0.013 | +0.013 -0.109 +0.538 -0.223 -0.153 | 0.306 | 0.005 (3) | level |
| PAPER | all batches | INV10 free against FWD10 free (beside) | +0.013 | +0.013 -0.109 +0.538 -0.223 -0.153 | 0.306 | 0.005 (3) | level |
| PAPER | 10-25 min | INV0 free against FWD free | +0.017 | +0.015 +0.040 +0.036 +0.015 -0.023 | 0.025 | 0.002 (3) | level |
| PAPER | 10-25 min | INV10 free against FWD free | -0.096 | -0.108 -0.085 -0.050 -0.105 -0.134 | 0.031 | 0.002 (3) | clear: FWD free |
| PAPER | 10-25 min | INV10 free against FWD10 free (beside) | -0.096 | -0.109 -0.085 -0.050 -0.105 -0.134 | 0.031 | 0.002 (3) | clear: FWD10 free |
| R4 | all batches | INV0 free against FWD free | +0.070 | +0.046 +0.094 +0.272 -0.086 +0.025 | 0.131 | 0.032 (3) | clear: INV0 free |
| R4 | all batches | INV10 free against FWD free | -0.377 | -0.225 -0.379 -0.218 -0.571 -0.494 | 0.158 | 0.410 (3) | clear: FWD free |
| R4 | all batches | INV10 free against FWD10 free (beside) | -0.377 | -0.225 -0.380 -0.215 -0.570 -0.494 | 0.158 | 0.409 (3) | clear: FWD10 free |
| R4 | 10-25 min | INV0 free against FWD free | -0.003 | -0.007 +0.031 -0.035 -0.049 +0.044 | 0.040 | 0.111 (3) | level |
| R4 | 10-25 min | INV10 free against FWD free | -0.527 | -0.406 -0.411 -0.559 -0.616 -0.642 | 0.112 | 0.514 (3) | clear: FWD free |
| R4 | 10-25 min | INV10 free against FWD10 free (beside) | -0.524 | -0.405 -0.409 -0.553 -0.614 -0.641 | 0.112 | 0.515 (3) | clear: FWD10 free |

### Reading 2: inverse against forward, each batch alone

- PAPER (decides): **The inverse model INV0 is better: INV0 alone against FWD alone. INV10 alone against FWD alone: level.** Over 10-25 min only: INV0 alone against FWD alone: unclear. FWD alone is better than INV10 alone, but not than both inverse models.
- R4 (printed, decides nothing): **The inverse model INV0 is better: INV0 alone against FWD alone. FWD alone is better than INV10 alone, but not than both inverse models.** Over 10-25 min only: The forward model is better: FWD alone is clear against both INV0 alone and INV10 alone.

| stream | batches | comparison | mean D, min | D_1 .. D_5 | SD over the training draws | SD over the runs (how many) | word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAPER | all batches | INV0 alone against FWD alone | +0.171 | +0.189 +0.194 +0.476 -0.032 +0.026 | 0.198 | - (1) | clear: INV0 alone |
| PAPER | all batches | INV10 alone against FWD alone | -0.014 | +0.071 -0.055 +0.311 -0.295 -0.104 | 0.224 | - (1) | level |
| PAPER | all batches | INV10 alone against FWD10 alone (beside) | -0.014 | +0.071 -0.054 +0.311 -0.295 -0.105 | 0.224 | - (1) | level |
| PAPER | 10-25 min | INV0 alone against FWD alone | +0.021 | +0.022 +0.045 +0.034 +0.021 -0.017 | 0.023 | - (1) | unclear |
| PAPER | 10-25 min | INV10 alone against FWD alone | -0.114 | -0.120 -0.099 -0.058 -0.131 -0.161 | 0.038 | - (1) | clear: FWD alone |
| PAPER | 10-25 min | INV10 alone against FWD10 alone (beside) | -0.114 | -0.120 -0.099 -0.059 -0.131 -0.161 | 0.038 | - (1) | clear: FWD10 alone |
| R4 | all batches | INV0 alone against FWD alone | +0.066 | +0.060 +0.036 +0.154 +0.070 +0.009 | 0.055 | 0.065 (3) | clear: INV0 alone |
| R4 | all batches | INV10 alone against FWD alone | -0.619 | -0.624 -0.587 -0.429 -0.762 -0.693 | 0.125 | 0.149 (3) | clear: FWD alone |
| R4 | all batches | INV10 alone against FWD10 alone (beside) | -0.648 | -0.626 -0.588 -0.443 -0.856 -0.730 | 0.155 | 0.189 (3) | clear: FWD10 alone |
| R4 | 10-25 min | INV0 alone against FWD alone | -0.112 | -0.136 -0.091 -0.122 -0.024 -0.188 | 0.061 | 0.130 (3) | clear: FWD alone |
| R4 | 10-25 min | INV10 alone against FWD alone | -0.488 | -0.601 -0.443 -0.257 -0.523 -0.617 | 0.147 | 0.158 (3) | clear: FWD alone |
| R4 | 10-25 min | INV10 alone against FWD10 alone (beside) | -0.557 | -0.611 -0.445 -0.301 -0.711 -0.719 | 0.181 | 0.270 (3) | clear: FWD10 alone |

### Reading 4: with against without the filter, inside each model

- PAPER (decides): **INV0: unclear; INV10: unclear; FWD: level; FWD10: level.** Over 10-25 min only: INV0: level; INV10: unclear; FWD: level; FWD10: level.
- R4 (printed, decides nothing): **the filter helps INV0; the filter helps INV10; the filter helps FWD; FWD10: unclear.** Over 10-25 min only: the filter helps INV0; the filter helps INV10; the filter helps FWD; FWD10: level.

| stream | batches | comparison | mean D, min | D_1 .. D_5 | SD over the training draws | SD over the runs (how many) | word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PAPER | all batches | INV0 free against INV0 alone | -0.035 | -0.109 +0.049 +0.028 -0.104 -0.037 | 0.073 | 0.004 (3) | unclear |
| PAPER | all batches | INV10 free against INV10 alone | +0.030 | +0.019 +0.009 +0.061 +0.025 +0.035 | 0.020 | 0.001 (3) | unclear |
| PAPER | all batches | FWD free against FWD alone | +0.002 | +0.077 +0.063 -0.166 -0.046 +0.084 | 0.108 | 0.004 (3) | level |
| PAPER | all batches | FWD10 free against FWD10 alone | +0.002 | +0.077 +0.065 -0.166 -0.046 +0.084 | 0.108 | 0.004 (3) | level |
| PAPER | 10-25 min | INV0 free against INV0 alone | +0.001 | -0.001 -0.002 +0.009 +0.000 -0.001 | 0.005 | 0.001 (3) | level |
| PAPER | 10-25 min | INV10 free against INV10 alone | +0.023 | +0.017 +0.017 +0.015 +0.032 +0.031 | 0.008 | 0.001 (3) | unclear |
| PAPER | 10-25 min | FWD free against FWD alone | +0.005 | +0.005 +0.003 +0.007 +0.007 +0.005 | 0.002 | 0.001 (3) | level |
| PAPER | 10-25 min | FWD10 free against FWD10 alone | +0.005 | +0.006 +0.003 +0.006 +0.006 +0.004 | 0.001 | 0.001 (3) | level |
| R4 | all batches | INV0 free against INV0 alone | +0.116 | -0.035 +0.228 +0.133 +0.064 +0.189 | 0.105 | 0.066 (3) | clear: INV0 free |
| R4 | all batches | INV10 free against INV10 alone | +0.353 | +0.377 +0.379 +0.226 +0.410 +0.372 | 0.072 | 0.583 (3) | clear: INV10 free |
| R4 | all batches | FWD free against FWD alone | +0.111 | -0.022 +0.170 +0.015 +0.220 +0.173 | 0.107 | 0.051 (3) | clear: FWD free |
| R4 | all batches | FWD10 free against FWD10 alone | +0.081 | -0.024 +0.171 -0.001 +0.124 +0.135 | 0.088 | 0.021 (3) | unclear |
| R4 | 10-25 min | INV0 free against INV0 alone | +0.201 | +0.130 +0.200 +0.156 +0.189 +0.330 | 0.077 | 0.176 (3) | clear: INV0 free |
| R4 | 10-25 min | INV10 free against INV10 alone | +0.053 | +0.195 +0.110 -0.233 +0.121 +0.072 | 0.166 | 0.693 (3) | clear: INV10 free |
| R4 | 10-25 min | FWD free against FWD alone | +0.092 | +0.001 +0.078 +0.070 +0.214 +0.097 | 0.077 | 0.129 (3) | clear: FWD free |
| R4 | 10-25 min | FWD10 free against FWD10 alone | +0.020 | -0.011 +0.074 +0.019 +0.024 -0.006 | 0.034 | 0.043 (3) | level |

## The arms

alone: each batch by itself. free: our particle filter, told no change point; on the grid: the same model on 1,201 points, beside it for the limit, no arm of a reading.

### PAPER: RMSE of theta, minutes

Mean over the runs, then over the training draws.

| arm | all batches | 5 min | 10-25 min | 30 min | batch 1 after a change | batch 2 after a change | batch 3 after a change | batch 4+ after a change |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INV0 (trained without noise), alone | 0.336 | 0.763 | 0.117 | 0.177 | 0.122 | 0.119 | 0.111 | 0.137 |
| INV0 (trained without noise), free | 0.370 | 0.847 | 0.116 | 0.177 | 0.121 | 0.118 | 0.115 | 0.136 |
| INV0 (trained without noise), free, on the grid | 0.367 | 0.837 | 0.116 | 0.175 | 0.119 | 0.118 | 0.114 | 0.136 |
| INV10 (trained with noise 0.10), alone | 0.521 | 0.891 | 0.252 | 0.737 | 0.397 | 0.334 | 0.380 | 0.413 |
| INV10 (trained with noise 0.10), free | 0.491 | 0.860 | 0.229 | 0.662 | 0.398 | 0.316 | 0.330 | 0.367 |
| INV10 (trained with noise 0.10), free, on the grid | 0.489 | 0.857 | 0.229 | 0.659 | 0.397 | 0.317 | 0.328 | 0.366 |
| FWD (forward, adaptive noise), alone | 0.506 | 1.109 | 0.138 | 0.449 | 0.244 | 0.223 | 0.247 | 0.235 |
| FWD (forward, adaptive noise), free | 0.504 | 1.125 | 0.133 | 0.389 | 0.248 | 0.196 | 0.217 | 0.206 |
| FWD (forward, adaptive noise), free, on the grid | 0.505 | 1.130 | 0.132 | 0.385 | 0.244 | 0.196 | 0.216 | 0.204 |
| FWD10 (forward, noise fixed at 0.10), alone | 0.506 | 1.110 | 0.138 | 0.449 | 0.244 | 0.222 | 0.247 | 0.235 |
| FWD10 (forward, noise fixed at 0.10), free | 0.504 | 1.125 | 0.133 | 0.389 | 0.248 | 0.197 | 0.217 | 0.206 |
| FWD10 (forward, noise fixed at 0.10), free, on the grid | 0.505 | 1.130 | 0.132 | 0.385 | 0.244 | 0.197 | 0.216 | 0.204 |
| A (the emulator in use), alone | 0.726 | 1.094 | 0.429 | 1.109 | 0.548 | 0.712 | 0.586 | 0.631 |
| A (the emulator in use), free | 0.695 | 1.042 | 0.421 | 1.049 | 0.548 | 0.625 | 0.587 | 0.608 |
| A (the emulator in use), free, on the grid | 0.695 | 1.045 | 0.423 | 1.043 | 0.548 | 0.631 | 0.591 | 0.604 |
| NAIVE (theta from one row, averaged), alone | 4.062 | 5.707 | 2.320 | 6.685 | 3.266 | 3.641 | 2.867 | 3.788 |

The paper's methods: v5.22's stage 1 has no records on this stream yet.

### R4: RMSE of theta, minutes

Mean over the runs, then over the training draws.

| arm | all batches | 5 min | 10-25 min | 30 min | batch 1 after a change | batch 2 after a change | batch 3 after a change | batch 4+ after a change |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INV0 (trained without noise), alone | 0.602 | 1.124 | 0.459 | 0.233 | 0.543 | 0.549 | 0.512 | 0.617 |
| INV0 (trained without noise), free | 0.486 | 1.011 | 0.258 | 0.221 | 0.830 | 0.438 | 0.413 | 0.424 |
| INV0 (trained without noise), free, on the grid | 0.486 | 1.013 | 0.256 | 0.221 | 0.824 | 0.438 | 0.417 | 0.424 |
| INV10 (trained with noise 0.10), alone | 1.287 | 2.173 | 0.835 | 1.451 | 0.802 | 1.027 | 0.989 | 1.299 |
| INV10 (trained with noise 0.10), free | 0.934 | 1.201 | 0.782 | 1.019 | 2.305 | 0.710 | 0.616 | 0.555 |
| INV10 (trained with noise 0.10), free, on the grid | 0.932 | 1.200 | 0.779 | 1.017 | 2.297 | 0.707 | 0.617 | 0.555 |
| FWD (forward, adaptive noise), alone | 0.668 | 1.031 | 0.347 | 1.027 | 0.692 | 0.621 | 0.639 | 0.675 |
| FWD (forward, adaptive noise), free | 0.557 | 0.967 | 0.255 | 0.777 | 0.932 | 0.572 | 0.532 | 0.493 |
| FWD (forward, adaptive noise), free, on the grid | 0.556 | 0.963 | 0.255 | 0.777 | 0.933 | 0.574 | 0.529 | 0.491 |
| FWD10 (forward, noise fixed at 0.10), alone | 0.639 | 1.032 | 0.278 | 1.027 | 0.691 | 0.621 | 0.639 | 0.636 |
| FWD10 (forward, noise fixed at 0.10), free | 0.558 | 0.966 | 0.258 | 0.777 | 0.932 | 0.573 | 0.532 | 0.494 |
| FWD10 (forward, noise fixed at 0.10), free, on the grid | 0.557 | 0.964 | 0.258 | 0.777 | 0.933 | 0.575 | 0.529 | 0.492 |
| A (the emulator in use), alone | 0.962 | 1.363 | 0.584 | 1.521 | 1.066 | 0.858 | 0.982 | 0.959 |
| A (the emulator in use), free | 0.752 | 0.976 | 0.473 | 1.236 | 1.190 | 0.737 | 0.682 | 0.692 |
| A (the emulator in use), free, on the grid | 0.753 | 0.980 | 0.475 | 1.233 | 1.192 | 0.730 | 0.683 | 0.694 |
| NAIVE (theta from one row, averaged), alone | 4.614 | 6.106 | 2.835 | 7.621 | 4.029 | 4.490 | 4.921 | 4.678 |

The paper's methods: v5.22's stage 1 has no records on this stream yet.

## Uncertainty

### PAPER: the central 90 % intervals

Share of the batches whose interval holds the truth. Judged at 5-25 min without the first batch after a change: honest between 0.85 and 0.95. At 30 min, the edge of the box, a central interval never holds the truth.

| arm | 5-25 min, not the first batch after a change | all batches | not the first batch after a change | 5 min | 10-25 min | 30 min | width, judged batches, min | width, all, min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INV0 alone | 0.987 too wide | 0.823 | 0.825 | 1.000 | 0.985 | 0.000 | 1.394 | 1.164 |
| INV0 free grid | 0.961 too wide | 0.803 | 0.804 | 0.900 | 0.980 | 0.000 | 0.994 | 0.856 |
| INV0 free (particles) | 0.951 too wide | 0.796 | 0.795 | 0.887 | 0.972 | 0.000 | 0.994 | 0.854 |
| INV10 alone | 0.887 honest | 0.747 | 0.742 | 0.660 | 0.955 | 0.000 | 1.478 | 1.454 |
| INV10 free grid | 0.817 too narrow | 0.693 | 0.684 | 0.380 | 0.945 | 0.000 | 1.169 | 1.177 |
| INV10 free (particles) | 0.819 too narrow | 0.694 | 0.685 | 0.380 | 0.947 | 0.000 | 1.167 | 1.175 |
| FWD alone | 0.878 honest | 0.727 | 0.735 | 0.800 | 0.890 | 0.000 | 1.491 | 1.394 |
| FWD free grid | 0.826 too narrow | 0.687 | 0.691 | 0.560 | 0.890 | 0.000 | 1.138 | 1.089 |
| FWD free (particles) | 0.830 too narrow | 0.688 | 0.695 | 0.580 | 0.887 | 0.000 | 1.139 | 1.087 |
| FWD10 alone | 0.870 honest | 0.720 | 0.727 | 0.800 | 0.880 | 0.000 | 1.480 | 1.385 |
| FWD10 free grid | 0.817 too narrow | 0.680 | 0.684 | 0.560 | 0.880 | 0.000 | 1.129 | 1.081 |
| FWD10 free (particles) | 0.819 too narrow | 0.679 | 0.685 | 0.573 | 0.875 | 0.000 | 1.129 | 1.080 |
| A alone | 0.804 too narrow | 0.683 | 0.673 | 0.700 | 0.850 | 0.000 | 1.356 | 1.399 |
| A free grid | 0.674 too narrow | 0.583 | 0.564 | 0.700 | 0.700 | 0.000 | 1.108 | 1.157 |
| A free (particles) | 0.667 too narrow | 0.578 | 0.558 | 0.700 | 0.692 | 0.000 | 1.106 | 1.153 |

PAPER, log score: mean (median) of the log density per minute at the truth, 1 % of it uniform; larger is better.

| arm | 5-25 min, not the first batch after a change | all batches | not the first batch after a change | 5 min | 10-25 min | 30 min |
| --- | --- | --- | --- | --- | --- | --- |
| INV0 alone | 0.171 (0.675) | 0.337 (0.777) | 0.302 (0.748) | -1.619 (-1.597) | 0.682 (0.889) | 0.912 (0.926) |
| INV0 free grid | 0.220 (0.713) | 0.370 (0.792) | 0.339 (0.770) | -1.541 (-1.512) | 0.719 (0.914) | 0.887 (0.899) |
| INV10 alone | -0.538 (-0.242) | -0.536 (-0.297) | -0.563 (-0.315) | -1.644 (-1.662) | -0.217 (-0.113) | -0.705 (-0.728) |
| INV10 free grid | -0.507 (-0.039) | -0.545 (-0.153) | -0.573 (-0.140) | -2.035 (-1.997) | -0.084 (0.070) | -0.903 (-0.890) |
| FWD alone | -0.640 (-0.087) | -0.487 (0.029) | -0.470 (0.027) | -2.106 (-1.733) | -0.302 (0.029) | 0.390 (0.387) |
| FWD free grid | -0.587 (0.097) | -0.445 (0.184) | -0.424 (0.190) | -2.395 (-2.107) | -0.168 (0.184) | 0.399 (0.399) |
| FWD10 alone | -0.673 (-0.144) | -0.513 (0.026) | -0.498 (0.023) | -2.108 (-1.733) | -0.339 (0.026) | 0.390 (0.387) |
| FWD10 free grid | -0.623 (0.056) | -0.472 (0.183) | -0.454 (0.188) | -2.398 (-2.107) | -0.209 (0.183) | 0.399 (0.399) |
| A alone | -0.924 (-0.605) | -1.046 (-0.902) | -1.109 (-0.914) | -1.684 (-1.584) | -0.653 (-0.355) | -1.984 (-1.885) |
| A free grid | -0.926 (-0.530) | -1.172 (-0.741) | -1.246 (-0.778) | -1.592 (-0.917) | -0.677 (-0.195) | -2.729 (-2.683) |

### R4: the central 90 % intervals

Share of the batches whose interval holds the truth. Judged at 5-25 min without the first batch after a change: honest between 0.85 and 0.95. At 30 min, the edge of the box, a central interval never holds the truth.

| arm | 5-25 min, not the first batch after a change | all batches | not the first batch after a change | 5 min | 10-25 min | 30 min | width, judged batches, min | width, all, min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INV0 alone | 0.984 too wide | 0.819 | 0.821 | 0.993 | 0.981 | 0.000 | 2.092 | 1.802 |
| INV0 free grid | 0.967 too wide | 0.806 | 0.806 | 0.904 | 0.983 | 0.000 | 1.214 | 1.177 |
| INV0 free (particles) | 0.965 too wide | 0.803 | 0.805 | 0.901 | 0.980 | 0.000 | 1.210 | 1.175 |
| INV10 alone | 0.981 too wide | 0.817 | 0.818 | 0.975 | 0.982 | 0.000 | 3.978 | 3.793 |
| INV10 free grid | 0.967 too wide | 0.805 | 0.807 | 0.882 | 0.987 | 0.000 | 2.166 | 2.280 |
| INV10 free (particles) | 0.968 too wide | 0.806 | 0.807 | 0.882 | 0.989 | 0.000 | 2.171 | 2.283 |
| FWD alone | 0.936 honest | 0.778 | 0.780 | 0.988 | 0.920 | 0.000 | 3.022 | 2.914 |
| FWD free grid | 0.932 honest | 0.775 | 0.777 | 0.940 | 0.927 | 0.000 | 2.045 | 2.030 |
| FWD free (particles) | 0.932 honest | 0.775 | 0.778 | 0.944 | 0.927 | 0.000 | 2.042 | 2.027 |
| FWD10 alone | 0.931 honest | 0.774 | 0.776 | 0.988 | 0.914 | 0.000 | 2.979 | 2.880 |
| FWD10 free grid | 0.924 honest | 0.769 | 0.771 | 0.940 | 0.918 | 0.000 | 2.035 | 2.022 |
| FWD10 free (particles) | 0.925 honest | 0.769 | 0.771 | 0.944 | 0.918 | 0.000 | 2.032 | 2.018 |
| A alone | 0.890 honest | 0.738 | 0.742 | 0.840 | 0.898 | 0.000 | 2.909 | 2.913 |
| A free grid | 0.905 honest | 0.751 | 0.755 | 0.882 | 0.906 | 0.000 | 1.866 | 1.975 |
| A free (particles) | 0.906 honest | 0.752 | 0.756 | 0.882 | 0.908 | 0.000 | 1.865 | 1.976 |

R4, log score: mean (median) of the log density per minute at the truth, 1 % of it uniform; larger is better.

| arm | 5-25 min, not the first batch after a change | all batches | not the first batch after a change | 5 min | 10-25 min | 30 min |
| --- | --- | --- | --- | --- | --- | --- |
| INV0 alone | -0.160 (0.309) | -0.006 (0.402) | 0.001 (0.412) | -1.917 (-1.842) | 0.276 (0.485) | 0.778 (0.818) |
| INV0 free grid | 0.013 (0.417) | 0.122 (0.466) | 0.141 (0.482) | -1.688 (-1.542) | 0.416 (0.558) | 0.753 (0.786) |
| INV10 alone | -1.129 (-1.005) | -1.080 (-0.956) | -1.081 (-0.956) | -1.857 (-1.698) | -0.941 (-0.879) | -0.860 (-0.819) |
| INV10 free grid | -0.698 (-0.523) | -0.776 (-0.601) | -0.733 (-0.571) | -1.552 (-1.434) | -0.537 (-0.458) | -0.953 (-0.879) |
| FWD alone | -1.035 (-0.822) | -0.952 (-0.761) | -0.941 (-0.761) | -1.876 (-1.757) | -0.842 (-0.760) | -0.470 (-0.472) |
| FWD free grid | -0.695 (-0.425) | -0.685 (-0.413) | -0.642 (-0.392) | -1.676 (-1.556) | -0.508 (-0.362) | -0.398 (-0.366) |
| FWD10 alone | -1.089 (-0.829) | -0.999 (-0.762) | -0.986 (-0.762) | -1.877 (-1.757) | -0.911 (-0.761) | -0.470 (-0.472) |
| FWD10 free grid | -0.755 (-0.436) | -0.735 (-0.416) | -0.692 (-0.394) | -1.678 (-1.558) | -0.584 (-0.363) | -0.398 (-0.366) |
| A alone | -1.238 (-1.049) | -1.258 (-1.104) | -1.248 (-1.109) | -1.961 (-1.704) | -1.075 (-0.827) | -1.290 (-1.298) |
| A free grid | -0.893 (-0.653) | -1.040 (-0.924) | -1.004 (-0.915) | -1.402 (-1.107) | -0.822 (-0.547) | -1.547 (-1.522) |

## The particles against the grid

| stream | arm, free | draw | RMSE - the grid's (limit 0.02) | the same, first batch after a change | RMS distance of the trajectories | read on |
| --- | --- | --- | --- | --- | --- | --- |
| PAPER | INV0 | 1 | +0.004 | +0.006 | 0.013 | particles |
| PAPER | INV0 | 2 | +0.004 | +0.002 | 0.012 | particles |
| PAPER | INV0 | 3 | +0.006 | -0.003 | 0.017 | particles |
| PAPER | INV0 | 4 | +0.003 | -0.001 | 0.012 | particles |
| PAPER | INV0 | 5 | +0.001 | +0.004 | 0.012 | particles |
| PAPER | INV10 | 1 | +0.001 | +0.002 | 0.011 | particles |
| PAPER | INV10 | 2 | +0.002 | +0.000 | 0.012 | particles |
| PAPER | INV10 | 3 | +0.002 | +0.001 | 0.012 | particles |
| PAPER | INV10 | 4 | +0.001 | -0.001 | 0.011 | particles |
| PAPER | INV10 | 5 | +0.002 | +0.003 | 0.012 | particles |
| PAPER | FWD | 1 | -0.004 | +0.006 | 0.023 | particles |
| PAPER | FWD | 2 | -0.008 | +0.004 | 0.023 | particles |
| PAPER | FWD | 3 | +0.001 | +0.004 | 0.022 | particles |
| PAPER | FWD | 4 | +0.003 | +0.004 | 0.013 | particles |
| PAPER | FWD | 5 | +0.002 | +0.003 | 0.012 | particles |
| PAPER | FWD10 | 1 | -0.004 | +0.006 | 0.023 | particles |
| PAPER | FWD10 | 2 | -0.009 | +0.004 | 0.024 | particles |
| PAPER | FWD10 | 3 | +0.001 | +0.004 | 0.022 | particles |
| PAPER | FWD10 | 4 | +0.003 | +0.004 | 0.013 | particles |
| PAPER | FWD10 | 5 | +0.002 | +0.003 | 0.012 | particles |
| PAPER | A | - | +0.000 | +0.000 | 0.013 | particles |
| R4 | INV0 | 1 | +0.001 | -0.002 | 0.017 | particles |
| R4 | INV0 | 2 | -0.002 | -0.001 | 0.018 | particles |
| R4 | INV0 | 3 | +0.006 | +0.018 | 0.022 | particles |
| R4 | INV0 | 4 | +0.001 | +0.009 | 0.018 | particles |
| R4 | INV0 | 5 | -0.000 | +0.004 | 0.019 | particles |
| R4 | INV10 | 1 | -0.003 | -0.005 | 0.030 | particles |
| R4 | INV10 | 2 | -0.001 | -0.003 | 0.024 | particles |
| R4 | INV10 | 3 | -0.000 | +0.002 | 0.029 | particles |
| R4 | INV10 | 4 | +0.008 | +0.030 | 0.030 | particles |
| R4 | INV10 | 5 | +0.005 | +0.018 | 0.027 | particles |
| R4 | FWD | 1 | +0.002 | -0.001 | 0.027 | particles |
| R4 | FWD | 2 | -0.001 | -0.009 | 0.035 | particles |
| R4 | FWD | 3 | +0.002 | +0.000 | 0.027 | particles |
| R4 | FWD | 4 | +0.002 | +0.004 | 0.031 | particles |
| R4 | FWD | 5 | -0.000 | -0.000 | 0.023 | particles |
| R4 | FWD10 | 1 | +0.001 | -0.001 | 0.027 | particles |
| R4 | FWD10 | 2 | -0.003 | -0.009 | 0.030 | particles |
| R4 | FWD10 | 3 | +0.002 | +0.001 | 0.027 | particles |
| R4 | FWD10 | 4 | +0.003 | +0.004 | 0.030 | particles |
| R4 | FWD10 | 5 | -0.000 | -0.000 | 0.023 | particles |
| R4 | A | - | -0.001 | -0.002 | 0.028 | particles |

## Reported without a role

The noise scale that FWD and A read from each batch: PAPER, FWD: mean s_t 0.103, at its floor of 0.10 in 91 % of the batches; PAPER, A: mean s_t 0.116, at its floor of 0.10 in 70 % of the batches; R4, FWD: mean s_t 0.102, at its floor of 0.10 in 96 % of the batches; R4, A: mean s_t 0.107, at its floor of 0.10 in 88 % of the batches.

How well the rows of a batch agree on one theta under an inverse network (a low value: on none):

| largest mean log ratio of a batch | batches | 1 % / 5 % / 50 % points |
| --- | --- | --- |
| INV0, PAPER | 300 | 0.461 / 0.550 / 2.983 |
| INV10, PAPER | 300 | 0.417 / 0.542 / 1.485 |
| INV0, R4 | 4320 | -0.015 / 0.529 / 3.060 |
| INV10, R4 | 4320 | 0.049 / 0.477 / 1.552 |
| INV0, simulator batches of 4 rows, out of fold | 6660 | 0.071 / 0.865 / 3.133 |
| INV10, simulator batches of 4 rows, out of fold | 6660 | 0.025 / 0.620 / 1.675 |
| INV0, simulator batches of 20 rows, out of fold | 0 | no fold has them |
| INV10, simulator batches of 20 rows, out of fold | 0 | no fold has them |

## Out of fold on the simulator's rows, made before any network met a stream

rho (INV0 0.15, INV10 0) and the noise 0.10 are constants of the pilot; this table changes neither.

Batches of 4 rows of one level, all from one fold (6660 batches over 20 partitions), each batch alone: RMSE in minutes.

| model | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | these six | 10-25 min | all 30 levels | coverage at 5-25 min | mean log score, the six |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INV0 (trained without noise) | 1.750 | 0.445 | 0.162 | 0.093 | 0.132 | 0.191 | 0.693 | 0.243 | 0.810 | 0.944 | 0.016 |
| INV10 (trained with noise 0.10) | 1.752 | 0.573 | 0.173 | 0.242 | 0.263 | 1.102 | 0.781 | 0.343 | 0.948 | 0.979 | -0.914 |
| FWD (forward, adaptive noise) | 1.213 | 0.551 | 0.170 | 0.197 | 0.126 | 1.004 | 0.592 | 0.303 | 0.779 | 0.853 | -1.307 |
| FWD10 (forward, noise fixed at 0.10) | 1.194 | 0.443 | 0.170 | 0.197 | 0.126 | 1.004 | 0.570 | 0.259 | 0.752 | 0.842 | -1.383 |
| NAIVE (theta from one row, averaged) | 5.107 | 1.384 | 1.858 | 1.807 | 1.377 | 4.101 | 2.633 | 1.621 | 3.017 | - | - |

Batches of 20 rows of one level from one fold: none exists.

## Seconds

| cross-fit | training | PAPER | R4 |
| --- | --- | --- | --- |
| 452 | 513 | 600 | 819 |

## Where this comes from

- commit: c3d0164dd9a48d649769c39358cc48513c1e4542
- manifest: 5e2d9d438c016acb0bd9c78433f28bd99050090f5a85a926acc8cb76cd592f2f
- specification: sha256 73446db01fe107e3d1d393d06164d50d0ae46914c999086db9cf06f7d9445931
- freeze record: sha256 fa1ebe5866a86a1ca25d26cb6a244c3993fd5997915ee36c22658d2d225a3d92, 100 networks
- code: 49 digests in manifest.json, all together 2aa134619611cbd2ef9b4131385544587ad5f3d6a101c761c094b6363a4ddb87
- streams: PAPER: PAPER, runs p0, p1, p2; R4: R4_s1080_k400, R4_s1081_k410, R4_s1082_k420, runs R4_s1080_k400, R4_s1081_k410, R4_s1082_k420
- epochs at most: 200
- v5.22's records: 0 files of figs/recall/s22/stage1; free with A is the same number for number on: none yet
