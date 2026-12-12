# Particle fused theta: theta error

Seeds 0, 1, 2, 3, 4; cells yxc (figs/recall/s02/v3p/yxc); streams per seed and cell: yxc 18.  Code of the runs: yxc: version v3p (particle side experiment, before v4), code 49547fa.

Heads: PS = restart baseline of the cell; tf / tfflat = fused theta on the grid (history prior / flat prior); tfp / tfpflat = the same with M weighted particles; ":M1" = mixture with the local learner (else hard decision). Metrics and subsets as calib/recall/summarize_tf.py: theta_err = |E[theta | batches up to s] - theta*_s| (in the row of batch s + 1), rmse_f, ls_joint, cov90; subsets all | rev (true revisits) | rev3 (revisits, n_true 2-4).  Per seed the mean over its streams (2 phase modes x 3 tau sources); mean and 95% t interval over the seeds.  Pooled over cells: per seed the mean over the cells of the per-seed means, t interval over the seeds. Diagnostics (pfdiag/<job>.csv.gz, rows of the particle heads): "search" = search step with a match (particle posterior after the filter over tau..t from the prior mixture), "step" = later batch (the learner's particles reweighted by L_t, before the resampling), "smooth" = history (FFBSm marginal of a completed segment); every row holds the grid posterior of the same batches and decisions (mean_g, sd_g) and the W1 distance to it.  err_p - err_g = |mean_p - theta*_t| - |mean_g - theta*_t| on the same rows: the particle-vs-grid difference of the filtered error without the forecast.

### theta_err: levels, mean [95% t-CI] over seeds

| head | cell | all | rev | rev3 |
|---|---|---|---|---|
| PS | yxc | 0.038 [0.030, 0.047] | 0.044 [0.034, 0.055] | 0.062 [0.053, 0.070] |
| PS | pooled | 0.038 [0.030, 0.047] | 0.044 [0.034, 0.055] | 0.062 [0.053, 0.070] |
| tf | yxc | 0.027 [0.019, 0.034] | 0.030 [0.021, 0.039] | 0.049 [0.042, 0.056] |
| tf | pooled | 0.027 [0.019, 0.034] | 0.030 [0.021, 0.039] | 0.049 [0.042, 0.056] |
| tfflat | yxc | 0.029 [0.021, 0.037] | 0.033 [0.023, 0.043] | 0.055 [0.048, 0.062] |
| tfflat | pooled | 0.029 [0.021, 0.037] | 0.033 [0.023, 0.043] | 0.055 [0.048, 0.062] |
| tfp | yxc | 0.027 [0.020, 0.035] | 0.031 [0.022, 0.040] | 0.050 [0.043, 0.057] |
| tfp | pooled | 0.027 [0.020, 0.035] | 0.031 [0.022, 0.040] | 0.050 [0.043, 0.057] |
| tfpflat | yxc | 0.030 [0.022, 0.037] | 0.034 [0.024, 0.043] | 0.057 [0.049, 0.064] |
| tfpflat | pooled | 0.030 [0.022, 0.037] | 0.034 [0.024, 0.043] | 0.057 [0.049, 0.064] |
| tf:M1 | yxc | 0.027 [0.020, 0.034] | 0.031 [0.022, 0.039] | 0.049 [0.044, 0.055] |
| tf:M1 | pooled | 0.027 [0.020, 0.034] | 0.031 [0.022, 0.039] | 0.049 [0.044, 0.055] |
| tfflat:M1 | yxc | 0.029 [0.022, 0.036] | 0.033 [0.024, 0.042] | 0.054 [0.048, 0.060] |
| tfflat:M1 | pooled | 0.029 [0.022, 0.036] | 0.033 [0.024, 0.042] | 0.054 [0.048, 0.060] |
| tfp:M1 | yxc | 0.028 [0.021, 0.035] | 0.032 [0.023, 0.040] | 0.051 [0.045, 0.056] |
| tfp:M1 | pooled | 0.028 [0.021, 0.035] | 0.032 [0.023, 0.040] | 0.051 [0.045, 0.056] |
| tfpflat:M1 | yxc | 0.030 [0.024, 0.037] | 0.034 [0.026, 0.042] | 0.057 [0.051, 0.062] |
| tfpflat:M1 | pooled | 0.030 [0.024, 0.037] | 0.034 [0.026, 0.042] | 0.057 [0.051, 0.062] |

### theta_err, hard decision: paired differences, mean [95% t-CI] over seeds

| difference | cell | all | rev | rev3 |
|---|---|---|---|---|
| tfp - tf | yxc | +0.001 [+0.0004, +0.001] | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.002] |
| tfp - tf | pooled | +0.001 [+0.0004, +0.001] | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.002] |
| tfp - tfflat | yxc | -0.002 [-0.002, -0.001] | -0.002 [-0.003, -0.002] | -0.005 [-0.006, -0.004] |
| tfp - tfflat | pooled | -0.002 [-0.002, -0.001] | -0.002 [-0.003, -0.002] | -0.005 [-0.006, -0.004] |
| tfp - tfpflat | yxc | -0.002 [-0.003, -0.002] | -0.003 [-0.003, -0.002] | -0.006 [-0.007, -0.005] |
| tfp - tfpflat | pooled | -0.002 [-0.003, -0.002] | -0.003 [-0.003, -0.002] | -0.006 [-0.007, -0.005] |
| tfpflat - tfflat | yxc | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.001] | +0.002 [+0.001, +0.002] |
| tfpflat - tfflat | pooled | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.001] | +0.002 [+0.001, +0.002] |
| tfp - PS | yxc | -0.011 [-0.015, -0.007] | -0.014 [-0.019, -0.008] | -0.012 [-0.017, -0.006] |
| tfp - PS | pooled | -0.011 [-0.015, -0.007] | -0.014 [-0.019, -0.008] | -0.012 [-0.017, -0.006] |
| tf - PS | yxc | -0.012 [-0.016, -0.007] | -0.014 [-0.020, -0.009] | -0.013 [-0.018, -0.007] |
| tf - PS | pooled | -0.012 [-0.016, -0.007] | -0.014 [-0.020, -0.009] | -0.013 [-0.018, -0.007] |

### theta_err, M1 (mixture): paired differences, mean [95% t-CI] over seeds

| difference | cell | all | rev | rev3 |
|---|---|---|---|---|
| tfp:M1 - tf:M1 | yxc | +0.001 [+0.0004, +0.001] | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.002] |
| tfp:M1 - tf:M1 | pooled | +0.001 [+0.0004, +0.001] | +0.001 [+0.0005, +0.001] | +0.001 [+0.001, +0.002] |
| tfp:M1 - tfflat:M1 | yxc | -0.001 [-0.002, -0.001] | -0.001 [-0.002, -0.001] | -0.003 [-0.004, -0.002] |
| tfp:M1 - tfflat:M1 | pooled | -0.001 [-0.002, -0.001] | -0.001 [-0.002, -0.001] | -0.003 [-0.004, -0.002] |
| tfp:M1 - tfpflat:M1 | yxc | -0.002 [-0.003, -0.001] | -0.003 [-0.004, -0.002] | -0.006 [-0.007, -0.004] |
| tfp:M1 - tfpflat:M1 | pooled | -0.002 [-0.003, -0.001] | -0.003 [-0.004, -0.002] | -0.006 [-0.007, -0.004] |
| tfpflat:M1 - tfflat:M1 | yxc | +0.001 [-0.00002, +0.002] | +0.001 [-0.00002, +0.003] | +0.002 [+0.001, +0.004] |
| tfpflat:M1 - tfflat:M1 | pooled | +0.001 [-0.00002, +0.002] | +0.001 [-0.00002, +0.003] | +0.002 [+0.001, +0.004] |
| tfp:M1 - PS | yxc | -0.010 [-0.015, -0.006] | -0.013 [-0.019, -0.007] | -0.011 [-0.018, -0.004] |
| tfp:M1 - PS | pooled | -0.010 [-0.015, -0.006] | -0.013 [-0.019, -0.007] | -0.011 [-0.018, -0.004] |
| tf:M1 - PS | yxc | -0.011 [-0.016, -0.006] | -0.014 [-0.019, -0.008] | -0.012 [-0.019, -0.006] |
| tf:M1 - PS | pooled | -0.011 [-0.016, -0.006] | -0.014 [-0.019, -0.008] | -0.012 [-0.019, -0.006] |

### theta_err: per-seed values of the differences (mean over the streams of the seed)

| difference | cell | subset | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|---|
| tfp - tf | yxc | all | +0.0005 | +0.0008 | +0.0005 | +0.0004 | +0.0004 |
| tfp - tf | yxc | rev3 | +0.0013 | +0.0023 | +0.0011 | +0.0009 | +0.0009 |
| tfp - tf | pooled | all | +0.0005 | +0.0008 | +0.0005 | +0.0004 | +0.0004 |
| tfp - tf | pooled | rev3 | +0.0013 | +0.0023 | +0.0011 | +0.0009 | +0.0009 |
| tfp:M1 - tf:M1 | yxc | all | +0.0007 | +0.0008 | +0.0005 | +0.0006 | +0.0004 |
| tfp:M1 - tf:M1 | yxc | rev3 | +0.0017 | +0.0025 | +0.0010 | +0.0014 | +0.0008 |
| tfp:M1 - tf:M1 | pooled | all | +0.0007 | +0.0008 | +0.0005 | +0.0006 | +0.0004 |
| tfp:M1 - tf:M1 | pooled | rev3 | +0.0017 | +0.0025 | +0.0010 | +0.0014 | +0.0008 |
| tfpflat - tfflat | yxc | all | +0.0006 | +0.0006 | +0.0007 | +0.0006 | +0.0004 |
| tfpflat - tfflat | yxc | rev3 | +0.0016 | +0.0019 | +0.0021 | +0.0014 | +0.0012 |
| tfpflat - tfflat | pooled | all | +0.0006 | +0.0006 | +0.0007 | +0.0006 | +0.0004 |
| tfpflat - tfflat | pooled | rev3 | +0.0016 | +0.0019 | +0.0021 | +0.0014 | +0.0012 |
