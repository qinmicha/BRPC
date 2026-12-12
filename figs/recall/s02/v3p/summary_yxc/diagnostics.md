# Diagnostics of the particle posterior against the grid posterior (same batches, same decisions)

Values: mean / median / 99th percentile / max over the rows.  ess = effective sample size of the weights before the resampling divided by M, the particle count of the row's fuser (HeadSpec.tf_M; 0 = the learner's 1024) (search: at the last batch of the filter; ess_min: smallest over the filter run); jump_frac = share of the particles that came from the uniform jump of the last move; jump_w = posterior weight of those particles; W1 = Wasserstein-1 distance to the grid posterior; |dmean| = |mean_p - mean_g|; sd_p / sd_g = ratio of the standard deviations; err_p - err_g = |mean_p - theta*_t| - |mean_g - theta*_t|.

| cell | head | kind | rows | ess / M | ess_min / M | jump_frac | jump_w | W1 | abs dmean | sd_p / sd_g | err_p - err_g |
|---|---|---|---|---|---|---|---|---|---|---|---|
| yxc | history | smooth | 13812 | 0.6337 / 0.7446 / 0.9043 / 0.9368 | n/a | n/a | n/a | 0.004372 / 0.001918 / 0.06691 / 0.887 | 0.003081 / 0.001124 / 0.04639 / 0.8238 | 1 / 0.9989 / 1.115 / 4.461 | +0.00128 |
| yxc | tfp | search | 7979 | 0.8945 / 0.8989 / 0.9555 / 0.9627 | 0.8856 / 0.8952 / 0.9555 / 0.9627 | 0.01997 / 0.01992 / 0.02832 / 0.0332 | n/a | 0.002776 / 0.001978 / 0.0175 / 0.2658 | 0.001798 / 0.001064 / 0.01482 / 0.2414 | 1.001 / 0.9994 / 1.086 / 4.381 | +0.00047 |
| yxc | tfpflat | search | 7979 | 0.7139 / 0.866 / 0.9076 / 0.9243 | 0.1109 / 0.1098 / 0.1418 / 0.1562 | 0.01985 / 0.01953 / 0.02832 / 0.03613 | n/a | 0.002611 / 0.00196 / 0.006003 / 0.9198 | 0.001488 / 0.0007853 / 0.005459 / 0.9197 | 0.9998 / 0.9995 / 1.047 / 4.214 | +0.00048 |
| yxc | tfp | step | 2250 | 0.8494 / 0.8888 / 0.9133 / 0.921 | n/a | 0.01974 / 0.01953 / 0.03027 / 0.03711 | 0.02028 / 0.002055 / 0.9252 / 0.9999 | 0.005044 / 0.002188 / 0.07448 / 0.7011 | 0.003578 / 0.001175 / 0.05488 / 0.6987 | 1 / 0.9985 / 1.108 / 3.92 | +0.00155 |
| yxc | tfpflat | step | 2250 | 0.8487 / 0.8877 / 0.9137 / 0.9229 | n/a | 0.01991 / 0.01953 / 0.03223 / 0.03418 | 0.01948 / 0.002013 / 0.9063 / 0.9996 | 0.005631 / 0.002173 / 0.08591 / 0.4409 | 0.004056 / 0.001268 / 0.066 / 0.4409 | 1.003 / 0.9989 / 1.116 / 5.649 | +0.00230 |

## Tails: share of the rows with a large particle-vs-grid difference, and their part of the mean err_p - err_g

big = |mean_p - mean_g| > 0.05.  part = (sum of err_p - err_g over the big rows) / (all rows): the mean err_p - err_g is part + the rest.  low ess = ess / M < 0.05 before the resampling; jump-led = jump_w > 0.5 (most posterior weight on particles that came from the uniform jump of the last move); wide = sd_g > 0.1 (the grid posterior itself is wide or multimodal); closer = share of the big rows in which the particle mean is closer to theta*_t than the grid mean.

| cell | head | kind | rows | abs dmean > 0.01 | > 0.05 | > 0.1 | low ess | jump-led | mean err_p - err_g | part from big rows | big rows with low ess or jump-led | big rows wide | big rows: particle closer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yxc | history | smooth | 13812 | 0.0358 | 0.0092 | 0.0035 | 0.0187 | 0.0000 | +0.00128 | +0.00084 | 91 of 127 | 77 of 127 | 0.14 |
| yxc | tfp | search | 7979 | 0.0163 | 0.0023 | 0.0005 | 0.0038 | 0.0000 | +0.00047 | +0.00018 | 10 of 18 | 8 of 18 | 0.06 |
| yxc | tfpflat | search | 7979 | 0.0073 | 0.0024 | 0.0013 | 0.0036 | 0.0000 | +0.00048 | +0.00030 | 12 of 19 | 8 of 19 | 0.05 |
| yxc | tfp | step | 2250 | 0.0342 | 0.0116 | 0.0067 | 0.0253 | 0.0173 | +0.00155 | +0.00112 | 23 of 26 | 23 of 26 | 0.19 |
| yxc | tfpflat | step | 2250 | 0.0436 | 0.0142 | 0.0067 | 0.0244 | 0.0160 | +0.00230 | +0.00162 | 24 of 32 | 25 of 32 | 0.09 |

## err_p - err_g, mean over rows per stream, then per seed (mean over streams), mean [95% t-CI] over seeds

| head | kind | yxc | pooled |
|---|---|---|---|
| tfp | search | +0.001 [+0.0004, +0.001] | +0.001 [+0.0004, +0.001] |
| tfp | step | +0.007 [+0.004, +0.011] | +0.007 [+0.004, +0.011] |
| tfpflat | search | +0.001 [+0.0002, +0.001] | +0.001 [+0.0002, +0.001] |
| tfpflat | step | +0.006 [-0.001, +0.013] | +0.006 [-0.001, +0.013] |
