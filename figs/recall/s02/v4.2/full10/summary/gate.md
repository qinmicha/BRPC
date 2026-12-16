# Version v4.2 full (the coverage gate set per head and in the local learner: no gate k0, tempered k4, binary gate kinf)

Runs: H: figs\recall\s02\v4.2\full10\H (profile p42H, family H, local gate k0, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share design H); Hg: figs\recall\s02\v4.2\full10\Hg (profile p42Hg, family H, local gate kinf, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share design H); Hk: figs\recall\s02\v4.2\full10\Hk (profile p42Hk, family H, local gate k4, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share design H); P: figs\recall\s02\v4.2\full10\P (profile p42P, family P, local gate k0, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share 1.0); Pg: figs\recall\s02\v4.2\full10\Pg (profile p42Pg, family P, local gate kinf, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share 1.0); Pk: figs\recall\s02\v4.2\full10\Pk (profile p42Pk, family P, local gate k4, version v4.2 full, code c9ded41, 60 of 60 jobs, partial_share 1.0).
Seeds: 30, 31, 32, 33, 34, 35, 36, 37, 38, 39 (mean [95% t interval over the seeds]).
Families (never pooled with each other): H: H (local k0), Hk (local k4), Hg (local kinf); P: P (local k0), Pk (local k4), Pg (local kinf).

Checked before the tables (a difference stops the script): the stream settings (240 stream(s) compared across cells) and the truth of every stream in every cell of its family, the truth of every method of a job.

Prior-only lines (every batch partial, family P; tagged in every table and answer, column note of the CSV files): "prior-only floor": the binary gate in the head's fuser and in the local learner (the kinf heads of cell Pg, hence method kinf of family P): theta never updates, the line is the prior, not a method; "fuser prior-only": the binary gate in the head's fuser only (the kinf heads of cells P and Pk): the fuser never updates theta (recall rows: the history prior), but the local learner updates theta on the rows without recall and the M1 twin mixes it; "local learner prior-only": the binary gate in the local learner only (cell Pg: PS and its change detection, and every head's rows without recall, M1 mixture and archive; the heads' fusers with k0 to k8 update theta).

Every job of every folder is finished, of version v4.2 full, every job of a cell has the same heads and the same local gate, its raw rows cover every head and the local learner at every batch, and every cell of a family has the same streams.

Lines with a value but without every seed of their group (flagged !seeds; listed in checks.md): 0.  Lines with unmatched rows (a value of one side only; counted in "rows dropped"): 0.  Lines without any defined value: 0.

Heads in each cell: H: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf; Hg: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf; Hk: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf; P: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf; Pg: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf; Pk: PS, ref@k0, ref@k2, ref@k4, ref@k8, ref@kinf, ref:M1@k0, ref:M1@k2, ref:M1@k4, ref:M1@k8, ref:M1@kinf, flat@k0, flat@k4, flat@kinf, hall@k0, hall@k4, hall@kinf, loc@k0, loc@k4, loc@kinf.

Heads are named from their HeadSpec fields in the meta files, never from their names: <type>@<gate>, with type ref particle fused head, theta prior and discrepancy from the response retrieval (":e0.45:tfp", the method); ref:M1 its M1 twin (mixture with the local learner); flat flat theta prior, discrepancy from the response retrieval (":e0.45:tfpflat"); hall theta prior from all candidates, discrepancy from the response set (":e0.45:tfp:hall"; all-history control); loc improved local (":tfploc": flat theta prior, fresh discrepancy, at every batch; nothing from history); and gate the head's tf_kappa (theta_fuse_pf.kappa_tag): k0 no gate, k4 tempered (alpha_t = (q_t / 4) ** 4), kinf the binary gate; k2 and k8 for ref and ref:M1 only. PS: the restart baseline (the cell's local learner).

Two comparisons: 1. Method level (the question: no gate, the tempered gate kappa = 4 or the binary gate, everywhere). Method <type>@K = head <type>@K of the cell of the family whose local learner has the gate K (family H: k0 p42H, k4 p42Hk, kinf p42Hg; family P: k0 p42P, k4 p42Pk, kinf p42Pg); PS@K = that cell's local learner. A difference A - B of methods from two cells pairs the rows of the same data stream (seed, phase, tau source; checked before the tables: the same stream settings and truth in every cell) and batch: the learners of the two cells draw different random numbers (no common random numbers) and, under wcusum and bocpd, the local learners detect different change points; the difference is that of the whole method. ref - loc / flat / hall at one gate K: both heads of the cell with the local gate K. Change-point detection of the local learners (as summarize_s2.run_rows): detected change points per stream (n_detected), share of the true change points before the last batch detected within 2 batches (det_within2), share of the detections more than 2 batches from every true change point (false_alarm); tau sources wcusum and bocpd (oracle: the true change points). 2. Fuser gate only (one cell, local learner <g>): head <type>@K - <type>@K' of the same pass: the same stream, local learner, change points, archive and random numbers; only the head's theta likelihood differs (checked per stream: the same search steps and recall rows at every K). Rows without recall and the M1 mixtures carry the cell's local learner and the borrowed discrepancy its archive, so such a line says what the fuser's gate does with all else fixed, not what the method does under that gate: its rmse_f, ls_joint, cov90 and M1 lines are marked "not method-level".

Metrics (row of batch t = the state after batch t - 1; summarize_v4): theta_err = |E[theta | batches up to t - 1] - theta*_{t-1}| (the theta MAE), th_cov90 and th_w90 (coverage and width of the central 90% theta interval), rmse_f (forecast), ls_joint (joint log score), cov90 (coverage of the 90% predictive interval). No discrepancy error: neither the raw rows nor any earlier summary has one. Subsets all | rev | rev3 (revisits, n_true 2-4) | first (summarize_v4.masks of the truth). Every table per tau source (oracle, wcusum, bocpd: the streams of that source) and pooled over the tau sources (tau "all": per seed the mean over all its streams); each cell and each family on its own.

Rows, streams and seeds. A level of label L uses the rows of the subset where L has a finite value, a difference A - B the rows where A and B both have a finite value (a row with a value of one of the two only is "unmatched"); per stream the mean over those rows (a stream without such a row is dropped from the line), per seed the mean over its streams (a seed without such a stream is dropped), then the mean and a 95% t interval over the seeds (>= 2 seeds; one seed: the mean alone, marked "1 seed, no interval"). Detection: one value per stream (undefined: false_alarm without detections, det_within2 without true change points before T); a difference needs both values. Every line reports its rows (used; dropped = rows of the subset not used, of which unmatched), streams (used, dropped) and seeds (used, missing = seeds of its group without a value); a line with a value but without every seed of its group is flagged ("!seeds" in the tables, "SEEDS DIFFER" in the answers, listed in checks.md); a line without any value reads "no defined value" (n seeds 0; counted in checks.md).

## Fuser gate only: the gate settings of the heads within one cell (levels; tau sources pooled; mean [95% t interval over the seeds])

### H (fuser gate only, local learner: k0): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.204 [+0.170, +0.239] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.144 [+0.120, +0.167] | +0.085 [+0.073, +0.097] | +0.071 [+0.062, +0.081] | +0.074 [+0.063, +0.085] | +0.075 [+0.064, +0.086] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.156 [+0.129, +0.182] | +0.106 [+0.091, +0.121] | +0.092 [+0.079, +0.105] | +0.092 [+0.078, +0.106] | +0.092 [+0.078, +0.106] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.161 [+0.139, +0.183] |  | +0.128 [+0.116, +0.140] |  | +0.181 [+0.169, +0.194] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.144 [+0.121, +0.167] |  | +0.085 [+0.077, +0.094] |  | +0.111 [+0.101, +0.121] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.152 [+0.133, +0.170] |  | +0.117 [+0.109, +0.125] |  | +0.175 [+0.165, +0.185] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.197 [+0.167, +0.226] |  |  |  |  | 10, -, -, -, - | 60, -, -, -, - | 0, -, -, -, - |
| ref | +0.131 [+0.115, +0.147] | +0.072 [+0.065, +0.080] | +0.055 [+0.051, +0.059] | +0.055 [+0.050, +0.060] | +0.056 [+0.051, +0.061] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.141 [+0.123, +0.160] | +0.098 [+0.088, +0.109] | +0.085 [+0.077, +0.093] | +0.084 [+0.075, +0.093] | +0.084 [+0.075, +0.093] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.140 [+0.123, +0.157] |  | +0.080 [+0.074, +0.085] |  | +0.105 [+0.099, +0.112] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.131 [+0.115, +0.147] |  | +0.060 [+0.056, +0.065] |  | +0.072 [+0.067, +0.076] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.131 [+0.114, +0.148] |  | +0.061 [+0.057, +0.065] |  | +0.090 [+0.084, +0.096] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.373 [+0.361, +0.386] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.303 [+0.292, +0.315] | +0.286 [+0.274, +0.298] | +0.286 [+0.274, +0.298] | +0.291 [+0.278, +0.303] | +0.291 [+0.279, +0.303] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.300 [+0.288, +0.312] | +0.285 [+0.273, +0.298] | +0.284 [+0.272, +0.297] | +0.287 [+0.274, +0.300] | +0.287 [+0.274, +0.300] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.311 [+0.300, +0.322] |  | +0.313 [+0.301, +0.325] |  | +0.357 [+0.345, +0.368] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.306 [+0.295, +0.317] |  | +0.299 [+0.286, +0.311] |  | +0.326 [+0.313, +0.340] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.360 [+0.350, +0.370] |  | +0.348 [+0.336, +0.361] |  | +0.373 [+0.359, +0.386] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.335 [+0.326, +0.344] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.297 [+0.285, +0.308] | +0.272 [+0.261, +0.284] | +0.269 [+0.257, +0.280] | +0.272 [+0.260, +0.283] | +0.272 [+0.261, +0.284] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.282 [+0.272, +0.291] | +0.265 [+0.254, +0.275] | +0.261 [+0.251, +0.271] | +0.262 [+0.251, +0.272] | +0.262 [+0.252, +0.273] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.300 [+0.289, +0.311] |  | +0.279 [+0.267, +0.290] |  | +0.299 [+0.288, +0.311] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.297 [+0.286, +0.309] |  | +0.273 [+0.261, +0.285] |  | +0.286 [+0.273, +0.298] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.320 [+0.311, +0.328] |  | +0.277 [+0.268, +0.287] |  | +0.286 [+0.275, +0.296] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.765 [+0.752, +0.778] |  |  |  |  | 10, -, -, -, - | 60, -, -, -, - | 0, -, -, -, - |
| ref | +0.745 [+0.731, +0.759] | +0.889 [+0.880, +0.899] | +0.938 [+0.934, +0.943] | +0.942 [+0.938, +0.947] | +0.943 [+0.938, +0.947] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.784 [+0.772, +0.796] | +0.883 [+0.877, +0.890] | +0.925 [+0.922, +0.929] | +0.931 [+0.928, +0.935] | +0.932 [+0.928, +0.936] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.745 [+0.732, +0.757] |  | +0.943 [+0.938, +0.948] |  | +0.945 [+0.940, +0.950] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.747 [+0.734, +0.759] |  | +0.939 [+0.934, +0.945] |  | +0.941 [+0.937, +0.945] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.741 [+0.726, +0.755] |  | +0.978 [+0.976, +0.980] |  | +0.981 [+0.978, +0.983] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.797 [+0.790, +0.804] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.852 [+0.844, +0.860] | +0.870 [+0.863, +0.878] | +0.873 [+0.866, +0.881] | +0.876 [+0.868, +0.883] | +0.877 [+0.869, +0.884] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.871 [+0.865, +0.877] | +0.882 [+0.876, +0.888] | +0.885 [+0.879, +0.891] | +0.887 [+0.881, +0.893] | +0.888 [+0.881, +0.894] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.852 [+0.844, +0.860] |  | +0.877 [+0.869, +0.884] |  | +0.879 [+0.872, +0.887] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.852 [+0.844, +0.860] |  | +0.874 [+0.867, +0.881] |  | +0.877 [+0.869, +0.884] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.806 [+0.796, +0.815] |  | +0.847 [+0.839, +0.854] |  | +0.855 [+0.848, +0.862] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.175 [+0.162, +0.189] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.134 [+0.116, +0.152] | +0.077 [+0.068, +0.086] | +0.061 [+0.055, +0.066] | +0.062 [+0.055, +0.070] | +0.064 [+0.056, +0.071] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.126 [+0.109, +0.142] | +0.088 [+0.078, +0.097] | +0.079 [+0.072, +0.085] | +0.084 [+0.076, +0.092] | +0.085 [+0.077, +0.093] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.153 [+0.134, +0.173] |  | +0.121 [+0.110, +0.132] |  | +0.177 [+0.165, +0.190] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.135 [+0.117, +0.153] |  | +0.076 [+0.071, +0.081] |  | +0.103 [+0.096, +0.110] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.151 [+0.133, +0.168] |  | +0.115 [+0.107, +0.124] |  | +0.176 [+0.164, +0.188] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.098 [+0.084, +0.112] | -, -, -, -, 10 | -, -, -, -, 60 | -, -, -, -, 0 |
| ref | +0.117 [+0.101, +0.134] | +0.058 [+0.051, +0.065] | +0.040 [+0.036, +0.043] | +0.040 [+0.035, +0.045] | +0.041 [+0.036, +0.047] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.091 [+0.078, +0.104] | +0.060 [+0.052, +0.069] | +0.050 [+0.044, +0.056] | +0.052 [+0.045, +0.059] | +0.053 [+0.046, +0.061] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.125 [+0.107, +0.142] |  | +0.063 [+0.058, +0.068] |  | +0.090 [+0.082, +0.097] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.118 [+0.102, +0.135] |  | +0.045 [+0.042, +0.048] |  | +0.057 [+0.052, +0.062] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.130 [+0.114, +0.147] |  | +0.057 [+0.053, +0.062] |  | +0.088 [+0.080, +0.095] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.337 [+0.321, +0.353] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.278 [+0.267, +0.289] | +0.258 [+0.246, +0.270] | +0.254 [+0.241, +0.266] | +0.255 [+0.243, +0.267] | +0.255 [+0.243, +0.268] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.271 [+0.259, +0.284] | +0.258 [+0.245, +0.271] | +0.256 [+0.242, +0.269] | +0.257 [+0.244, +0.270] | +0.257 [+0.244, +0.271] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.287 [+0.276, +0.297] |  | +0.284 [+0.271, +0.296] |  | +0.322 [+0.311, +0.332] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.280 [+0.269, +0.291] |  | +0.266 [+0.253, +0.279] |  | +0.288 [+0.275, +0.301] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.338 [+0.328, +0.349] |  | +0.321 [+0.306, +0.336] |  | +0.332 [+0.316, +0.347] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.260 [+0.249, +0.271] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.267 [+0.257, +0.277] | +0.238 [+0.227, +0.249] | +0.231 [+0.219, +0.242] | +0.231 [+0.218, +0.243] | +0.231 [+0.219, +0.243] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.234 [+0.224, +0.245] | +0.220 [+0.209, +0.232] | +0.217 [+0.205, +0.228] | +0.217 [+0.205, +0.229] | +0.217 [+0.205, +0.229] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.269 [+0.259, +0.279] |  | +0.240 [+0.229, +0.252] |  | +0.256 [+0.245, +0.267] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.267 [+0.257, +0.277] |  | +0.234 [+0.222, +0.246] |  | +0.243 [+0.230, +0.255] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.300 [+0.291, +0.308] |  | +0.253 [+0.243, +0.263] |  | +0.256 [+0.246, +0.266] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.968 [+0.960, +0.976] | -, -, -, -, 10 | -, -, -, -, 60 | -, -, -, -, 0 |
| ref | +0.779 [+0.762, +0.795] | +0.923 [+0.913, +0.934] | +0.973 [+0.970, +0.976] | +0.977 [+0.974, +0.980] | +0.977 [+0.974, +0.980] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.937 [+0.929, +0.945] | +0.970 [+0.966, +0.975] | +0.980 [+0.976, +0.983] | +0.980 [+0.976, +0.983] | +0.980 [+0.976, +0.984] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.781 [+0.765, +0.797] |  | +0.977 [+0.973, +0.980] |  | +0.979 [+0.975, +0.982] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.779 [+0.764, +0.795] |  | +0.974 [+0.970, +0.977] |  | +0.975 [+0.972, +0.978] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.747 [+0.732, +0.761] |  | +0.979 [+0.977, +0.981] |  | +0.982 [+0.980, +0.984] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.857 [+0.851, +0.864] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.869 [+0.862, +0.876] | +0.888 [+0.882, +0.894] | +0.893 [+0.887, +0.899] | +0.896 [+0.889, +0.902] | +0.897 [+0.890, +0.903] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.896 [+0.891, +0.902] | +0.900 [+0.894, +0.906] | +0.901 [+0.896, +0.907] | +0.903 [+0.897, +0.908] | +0.903 [+0.897, +0.909] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.869 [+0.862, +0.876] |  | +0.895 [+0.889, +0.901] |  | +0.898 [+0.892, +0.905] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.869 [+0.862, +0.876] |  | +0.893 [+0.887, +0.899] |  | +0.896 [+0.890, +0.902] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.834 [+0.827, +0.840] |  | +0.873 [+0.867, +0.879] |  | +0.880 [+0.874, +0.886] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.117 [+0.101, +0.132] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.135 [+0.112, +0.158] | +0.077 [+0.067, +0.087] | +0.061 [+0.054, +0.068] | +0.063 [+0.055, +0.070] | +0.064 [+0.056, +0.072] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.127 [+0.106, +0.147] | +0.084 [+0.073, +0.094] | +0.070 [+0.062, +0.078] | +0.069 [+0.061, +0.078] | +0.070 [+0.061, +0.078] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.149 [+0.129, +0.170] |  | +0.117 [+0.106, +0.129] |  | +0.174 [+0.161, +0.186] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.136 [+0.113, +0.159] |  | +0.076 [+0.070, +0.082] |  | +0.102 [+0.093, +0.110] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.151 [+0.131, +0.171] |  | +0.114 [+0.105, +0.123] |  | +0.173 [+0.162, +0.185] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.086 [+0.074, +0.099] |  |  | -, -, 10, -, - | -, -, 60, -, - | -, -, 0, -, - |
| ref | +0.117 [+0.101, +0.134] | +0.057 [+0.051, +0.064] | +0.039 [+0.036, +0.042] | +0.039 [+0.035, +0.043] | +0.040 [+0.036, +0.045] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.097 [+0.084, +0.110] | +0.062 [+0.055, +0.069] | +0.049 [+0.044, +0.054] | +0.048 [+0.042, +0.053] | +0.048 [+0.042, +0.054] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.124 [+0.108, +0.140] |  | +0.063 [+0.058, +0.068] |  | +0.089 [+0.083, +0.095] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.118 [+0.101, +0.135] |  | +0.044 [+0.041, +0.047] |  | +0.056 [+0.051, +0.060] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.130 [+0.114, +0.147] |  | +0.058 [+0.054, +0.063] |  | +0.088 [+0.082, +0.094] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.353 [+0.342, +0.365] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.294 [+0.284, +0.305] | +0.274 [+0.262, +0.285] | +0.270 [+0.259, +0.282] | +0.273 [+0.261, +0.285] | +0.274 [+0.262, +0.286] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.289 [+0.277, +0.300] | +0.274 [+0.262, +0.286] | +0.271 [+0.259, +0.283] | +0.273 [+0.260, +0.285] | +0.273 [+0.261, +0.285] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.303 [+0.293, +0.314] |  | +0.301 [+0.290, +0.312] |  | +0.344 [+0.335, +0.354] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.297 [+0.286, +0.307] |  | +0.283 [+0.271, +0.295] |  | +0.309 [+0.296, +0.322] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.360 [+0.352, +0.369] |  | +0.348 [+0.337, +0.360] |  | +0.373 [+0.360, +0.386] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.287 [+0.278, +0.296] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.282 [+0.273, +0.292] | +0.254 [+0.244, +0.265] | +0.247 [+0.236, +0.258] | +0.248 [+0.237, +0.260] | +0.249 [+0.238, +0.261] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.254 [+0.245, +0.263] | +0.239 [+0.229, +0.249] | +0.234 [+0.224, +0.244] | +0.234 [+0.224, +0.244] | +0.234 [+0.224, +0.245] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.285 [+0.276, +0.295] |  | +0.258 [+0.247, +0.269] |  | +0.277 [+0.266, +0.288] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.283 [+0.273, +0.293] |  | +0.251 [+0.240, +0.263] |  | +0.262 [+0.250, +0.274] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.317 [+0.310, +0.325] |  | +0.274 [+0.266, +0.283] |  | +0.283 [+0.274, +0.292] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.939 [+0.932, +0.946] |  |  | -, -, 10, -, - | -, -, 60, -, - | -, -, 0, -, - |
| ref | +0.772 [+0.758, +0.787] | +0.918 [+0.909, +0.927] | +0.968 [+0.966, +0.971] | +0.972 [+0.970, +0.975] | +0.973 [+0.970, +0.975] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.875 [+0.865, +0.884] | +0.938 [+0.932, +0.943] | +0.969 [+0.966, +0.972] | +0.973 [+0.970, +0.976] | +0.974 [+0.970, +0.977] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.773 [+0.759, +0.787] |  | +0.973 [+0.970, +0.975] |  | +0.975 [+0.972, +0.978] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.774 [+0.761, +0.788] |  | +0.969 [+0.966, +0.972] |  | +0.970 [+0.968, +0.972] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.741 [+0.725, +0.756] |  | +0.978 [+0.976, +0.981] |  | +0.981 [+0.978, +0.984] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.821 [+0.815, +0.827] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.853 [+0.846, +0.859] | +0.874 [+0.868, +0.879] | +0.879 [+0.873, +0.884] | +0.881 [+0.876, +0.887] | +0.882 [+0.877, +0.888] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.878 [+0.873, +0.882] | +0.885 [+0.881, +0.890] | +0.888 [+0.884, +0.893] | +0.890 [+0.886, +0.895] | +0.891 [+0.886, +0.896] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.853 [+0.847, +0.859] |  | +0.881 [+0.875, +0.886] |  | +0.884 [+0.879, +0.890] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.853 [+0.846, +0.859] |  | +0.879 [+0.873, +0.885] |  | +0.882 [+0.876, +0.888] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.804 [+0.795, +0.812] |  | +0.845 [+0.839, +0.851] |  | +0.854 [+0.848, +0.859] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.370 [+0.335, +0.405] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.248 [+0.218, +0.278] | +0.168 [+0.151, +0.185] | +0.133 [+0.123, +0.143] | +0.200 [+0.189, +0.210] | +0.405 [+0.383, +0.426] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.282 [+0.248, +0.317] | +0.216 [+0.193, +0.240] | +0.185 [+0.174, +0.197] | +0.224 [+0.205, +0.243] | +0.356 [+0.341, +0.371] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.256 [+0.228, +0.283] |  | +0.220 [+0.205, +0.236] |  | +0.404 [+0.383, +0.426] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.248 [+0.218, +0.278] |  | +0.156 [+0.144, +0.167] |  | +0.405 [+0.383, +0.426] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.243 [+0.215, +0.271] |  | +0.208 [+0.196, +0.220] |  | +0.409 [+0.388, +0.429] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.388 [+0.341, +0.434] |  |  |  |  | 10, -, -, -, - | 60, -, -, -, - | 0, -, -, -, - |
| ref | +0.243 [+0.219, +0.267] | +0.162 [+0.148, +0.175] | +0.126 [+0.118, +0.134] | +0.188 [+0.179, +0.197] | +0.398 [+0.374, +0.422] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.301 [+0.264, +0.339] | +0.238 [+0.212, +0.265] | +0.213 [+0.194, +0.232] | +0.247 [+0.223, +0.271] | +0.364 [+0.337, +0.391] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.247 [+0.225, +0.269] |  | +0.174 [+0.167, +0.181] |  | +0.398 [+0.374, +0.423] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.243 [+0.219, +0.267] |  | +0.137 [+0.129, +0.146] |  | +0.398 [+0.374, +0.422] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.226 [+0.204, +0.247] |  | +0.143 [+0.136, +0.150] |  | +0.415 [+0.394, +0.435] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.481 [+0.465, +0.497] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.406 [+0.391, +0.421] | +0.383 [+0.368, +0.398] | +0.382 [+0.368, +0.396] | +0.427 [+0.412, +0.442] | +0.587 [+0.573, +0.601] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.404 [+0.388, +0.420] | +0.387 [+0.371, +0.402] | +0.385 [+0.370, +0.399] | +0.414 [+0.399, +0.429] | +0.508 [+0.494, +0.521] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.413 [+0.398, +0.428] |  | +0.424 [+0.408, +0.440] |  | +0.587 [+0.573, +0.601] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.408 [+0.393, +0.423] |  | +0.405 [+0.389, +0.422] |  | +0.587 [+0.573, +0.601] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.460 [+0.446, +0.475] |  | +0.454 [+0.431, +0.477] |  | +0.534 [+0.507, +0.562] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.443 [+0.435, +0.451] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.398 [+0.385, +0.411] | +0.369 [+0.357, +0.382] | +0.364 [+0.352, +0.376] | +0.402 [+0.389, +0.415] | +0.551 [+0.540, +0.561] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.387 [+0.376, +0.399] | +0.367 [+0.356, +0.379] | +0.363 [+0.351, +0.374] | +0.386 [+0.374, +0.398] | +0.457 [+0.448, +0.465] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.401 [+0.388, +0.414] |  | +0.383 [+0.371, +0.394] |  | +0.550 [+0.540, +0.561] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.399 [+0.386, +0.412] |  | +0.375 [+0.362, +0.387] |  | +0.550 [+0.540, +0.561] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.428 [+0.418, +0.437] |  | +0.374 [+0.365, +0.383] |  | +0.444 [+0.430, +0.458] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.544 [+0.526, +0.561] |  |  |  |  | 10, -, -, -, - | 60, -, -, -, - | 0, -, -, -, - |
| ref | +0.488 [+0.474, +0.502] | +0.690 [+0.664, +0.717] | +0.849 [+0.828, +0.870] | +0.925 [+0.915, +0.934] | +0.925 [+0.915, +0.934] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.556 [+0.538, +0.573] | +0.689 [+0.664, +0.714] | +0.806 [+0.786, +0.825] | +0.867 [+0.857, +0.878] | +0.840 [+0.829, +0.850] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.492 [+0.477, +0.506] |  | +0.879 [+0.863, +0.894] |  | +0.925 [+0.915, +0.934] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.494 [+0.480, +0.509] |  | +0.857 [+0.837, +0.877] |  | +0.925 [+0.915, +0.934] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.480 [+0.465, +0.494] |  | +0.938 [+0.924, +0.952] |  | +1.000 [+1.000, +1.000] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.749 [+0.740, +0.757] |  |  |  |  | 10, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.823 [+0.812, +0.834] | +0.852 [+0.843, +0.861] | +0.864 [+0.856, +0.872] | +0.901 [+0.893, +0.908] | +0.892 [+0.884, +0.901] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.848 [+0.840, +0.857] | +0.867 [+0.859, +0.875] | +0.875 [+0.868, +0.883] | +0.896 [+0.889, +0.903] | +0.890 [+0.883, +0.897] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.823 [+0.812, +0.834] |  | +0.874 [+0.867, +0.882] |  | +0.892 [+0.884, +0.901] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.823 [+0.812, +0.833] |  | +0.866 [+0.858, +0.874] |  | +0.892 [+0.884, +0.901] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.755 [+0.743, +0.767] |  | +0.842 [+0.835, +0.849] |  | +0.882 [+0.876, +0.887] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.410 [+0.390, +0.430] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.248 [+0.219, +0.278] [local learner prior-only] | +0.162 [+0.143, +0.181] [local learner prior-only] | +0.124 [+0.117, +0.132] [local learner prior-only] | +0.192 [+0.182, +0.202] [local learner prior-only] | +0.410 [+0.389, +0.431] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.243 [+0.216, +0.270] [local learner prior-only] | +0.174 [+0.155, +0.192] [local learner prior-only] | +0.144 [+0.137, +0.152] [local learner prior-only] | +0.234 [+0.227, +0.240] [local learner prior-only] | +0.410 [+0.389, +0.430] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.253 [+0.225, +0.280] [local learner prior-only] |  | +0.216 [+0.204, +0.227] [local learner prior-only] |  | +0.409 [+0.388, +0.430] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.247 [+0.217, +0.276] [local learner prior-only] |  | +0.151 [+0.138, +0.163] [local learner prior-only] |  | +0.409 [+0.388, +0.431] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.234 [+0.208, +0.259] [local learner prior-only] |  | +0.201 [+0.190, +0.213] [local learner prior-only] |  | +0.409 [+0.388, +0.430] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.418 [+0.397, +0.439] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 60 | -, -, -, -, 0 |
| ref | +0.255 [+0.229, +0.281] [local learner prior-only] | +0.173 [+0.155, +0.192] [local learner prior-only] | +0.139 [+0.128, +0.150] [local learner prior-only] | +0.198 [+0.183, +0.212] [local learner prior-only] | +0.419 [+0.397, +0.440] [prior-only floor] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.296 [+0.280, +0.312] [local learner prior-only] | +0.239 [+0.227, +0.251] [local learner prior-only] | +0.215 [+0.204, +0.225] [local learner prior-only] | +0.280 [+0.268, +0.291] [local learner prior-only] | +0.419 [+0.397, +0.440] [prior-only floor] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.257 [+0.233, +0.282] [local learner prior-only] |  | +0.181 [+0.171, +0.192] [local learner prior-only] |  | +0.418 [+0.397, +0.439] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.255 [+0.229, +0.281] [local learner prior-only] |  | +0.150 [+0.138, +0.163] [local learner prior-only] |  | +0.419 [+0.397, +0.440] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.218 [+0.197, +0.240] [local learner prior-only] |  | +0.133 [+0.126, +0.140] [local learner prior-only] |  | +0.418 [+0.396, +0.439] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.415 [+0.395, +0.435] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.322 [+0.310, +0.334] [local learner prior-only] | +0.312 [+0.300, +0.324] [local learner prior-only] | +0.309 [+0.297, +0.322] [local learner prior-only] | +0.314 [+0.299, +0.328] [local learner prior-only] | +0.329 [+0.313, +0.346] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.321 [+0.308, +0.335] [local learner prior-only] | +0.314 [+0.301, +0.327] [local learner prior-only] | +0.312 [+0.298, +0.326] [local learner prior-only] | +0.318 [+0.302, +0.333] [local learner prior-only] | +0.330 [+0.314, +0.347] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.325 [+0.313, +0.337] [local learner prior-only] |  | +0.318 [+0.304, +0.332] [local learner prior-only] |  | +0.329 [+0.313, +0.345] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.322 [+0.310, +0.334] [local learner prior-only] |  | +0.318 [+0.305, +0.331] [local learner prior-only] |  | +0.329 [+0.313, +0.345] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.422 [+0.413, +0.431] [local learner prior-only] |  | +0.392 [+0.376, +0.408] [local learner prior-only] |  | +0.415 [+0.395, +0.435] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.347 [+0.337, +0.358] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.324 [+0.312, +0.335] [local learner prior-only] | +0.299 [+0.288, +0.311] [local learner prior-only] | +0.293 [+0.281, +0.304] [local learner prior-only] | +0.295 [+0.282, +0.308] [local learner prior-only] | +0.308 [+0.296, +0.320] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.295 [+0.283, +0.306] [local learner prior-only] | +0.284 [+0.273, +0.296] [local learner prior-only] | +0.281 [+0.269, +0.293] [local learner prior-only] | +0.285 [+0.272, +0.298] [local learner prior-only] | +0.293 [+0.281, +0.305] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.325 [+0.313, +0.336] [local learner prior-only] |  | +0.297 [+0.285, +0.309] [local learner prior-only] |  | +0.308 [+0.296, +0.320] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.324 [+0.312, +0.335] [local learner prior-only] |  | +0.296 [+0.285, +0.308] [local learner prior-only] |  | +0.308 [+0.296, +0.320] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.393 [+0.385, +0.402] [local learner prior-only] |  | +0.325 [+0.316, +0.335] [local learner prior-only] |  | +0.347 [+0.337, +0.358] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +1.000 [+1.000, +1.000] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 60 | -, -, -, -, 0 |
| ref | +0.566 [+0.549, +0.583] [local learner prior-only] | +0.766 [+0.741, +0.792] [local learner prior-only] | +0.925 [+0.907, +0.943] [local learner prior-only] | +1.000 [+0.999, +1.000] [local learner prior-only] | +1.000 [+1.000, +1.000] [prior-only floor] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.897 [+0.889, +0.906] [local learner prior-only] | +0.952 [+0.946, +0.957] [local learner prior-only] | +0.985 [+0.982, +0.989] [local learner prior-only] | +1.000 [+1.000, +1.000] [local learner prior-only] | +1.000 [+1.000, +1.000] [prior-only floor] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.568 [+0.551, +0.586] [local learner prior-only] |  | +0.956 [+0.944, +0.967] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.571 [+0.553, +0.589] [local learner prior-only] |  | +0.933 [+0.916, +0.951] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.492 [+0.478, +0.506] [local learner prior-only] |  | +0.943 [+0.930, +0.957] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.866 [+0.861, +0.872] [local learner prior-only] | -, -, -, -, 10 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.872 [+0.865, +0.878] [local learner prior-only] | +0.891 [+0.885, +0.897] [local learner prior-only] | +0.897 [+0.891, +0.903] [local learner prior-only] | +0.915 [+0.908, +0.922] [local learner prior-only] | +0.919 [+0.911, +0.926] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.904 [+0.898, +0.909] [local learner prior-only] | +0.907 [+0.902, +0.913] [local learner prior-only] | +0.909 [+0.904, +0.915] [local learner prior-only] | +0.917 [+0.911, +0.923] [local learner prior-only] | +0.919 [+0.912, +0.925] [prior-only floor] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.872 [+0.865, +0.878] [local learner prior-only] |  | +0.901 [+0.895, +0.908] [local learner prior-only] |  | +0.919 [+0.911, +0.926] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.871 [+0.865, +0.878] [local learner prior-only] |  | +0.898 [+0.893, +0.904] [local learner prior-only] |  | +0.919 [+0.911, +0.926] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.808 [+0.801, +0.816] [local learner prior-only] |  | +0.890 [+0.886, +0.895] [local learner prior-only] |  | +0.919 [+0.914, +0.923] [prior-only floor] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.204 [+0.182, +0.227] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.234 [+0.207, +0.261] | +0.154 [+0.137, +0.172] | +0.117 [+0.110, +0.123] | +0.182 [+0.173, +0.192] | +0.391 [+0.368, +0.413] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.225 [+0.199, +0.251] | +0.162 [+0.143, +0.182] | +0.130 [+0.121, +0.139] | +0.171 [+0.158, +0.183] | +0.303 [+0.290, +0.316] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.242 [+0.216, +0.268] |  | +0.202 [+0.189, +0.215] |  | +0.390 [+0.367, +0.412] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.235 [+0.209, +0.261] |  | +0.140 [+0.129, +0.151] |  | +0.391 [+0.368, +0.413] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.239 [+0.213, +0.265] |  | +0.200 [+0.189, +0.211] |  | +0.406 [+0.386, +0.426] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.178 [+0.160, +0.196] |  |  | -, -, 10, -, - | -, -, 60, -, - | -, -, 0, -, - |
| ref | +0.217 [+0.195, +0.238] | +0.134 [+0.122, +0.146] | +0.096 [+0.090, +0.103] | +0.156 [+0.146, +0.166] | +0.369 [+0.344, +0.395] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.200 [+0.180, +0.220] | +0.144 [+0.130, +0.158] | +0.115 [+0.108, +0.122] | +0.145 [+0.135, +0.155] | +0.241 [+0.232, +0.250] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.220 [+0.199, +0.241] |  | +0.142 [+0.135, +0.149] |  | +0.369 [+0.343, +0.395] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.217 [+0.196, +0.238] |  | +0.107 [+0.100, +0.114] |  | +0.370 [+0.344, +0.395] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.224 [+0.202, +0.246] |  | +0.136 [+0.131, +0.142] |  | +0.413 [+0.392, +0.434] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.441 [+0.425, +0.456] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.380 [+0.368, +0.393] | +0.356 [+0.344, +0.368] | +0.353 [+0.342, +0.364] | +0.408 [+0.393, +0.423] | +0.571 [+0.556, +0.585] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.377 [+0.364, +0.390] | +0.359 [+0.346, +0.372] | +0.356 [+0.344, +0.369] | +0.391 [+0.377, +0.405] | +0.486 [+0.473, +0.499] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.388 [+0.375, +0.401] |  | +0.401 [+0.385, +0.417] |  | +0.570 [+0.556, +0.585] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.382 [+0.370, +0.395] |  | +0.376 [+0.361, +0.390] |  | +0.571 [+0.556, +0.585] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.457 [+0.445, +0.470] |  | +0.445 [+0.423, +0.466] |  | +0.527 [+0.502, +0.551] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.377 [+0.370, +0.384] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.367 [+0.359, +0.376] | +0.336 [+0.328, +0.343] | +0.328 [+0.321, +0.335] | +0.375 [+0.366, +0.385] | +0.530 [+0.523, +0.537] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.345 [+0.337, +0.353] | +0.327 [+0.320, +0.334] | +0.322 [+0.315, +0.329] | +0.346 [+0.338, +0.354] | +0.411 [+0.405, +0.417] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.371 [+0.362, +0.379] |  | +0.350 [+0.343, +0.358] |  | +0.530 [+0.523, +0.537] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.368 [+0.359, +0.376] |  | +0.338 [+0.330, +0.346] |  | +0.530 [+0.523, +0.537] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.427 [+0.418, +0.436] |  | +0.371 [+0.362, +0.380] |  | +0.443 [+0.430, +0.455] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.806 [+0.789, +0.824] |  |  | -, -, 10, -, - | -, -, 60, -, - | -, -, 0, -, - |
| ref | +0.527 [+0.511, +0.543] | +0.730 [+0.702, +0.757] | +0.890 [+0.871, +0.910] | +0.963 [+0.958, +0.969] | +0.964 [+0.958, +0.970] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.672 [+0.654, +0.690] | +0.772 [+0.749, +0.795] | +0.878 [+0.859, +0.897] | +0.936 [+0.928, +0.944] | +0.925 [+0.916, +0.933] [fuser prior-only] | 10, 10, 10, 10, 10 | 60, 60, 60, 60, 60 | 0, 0, 0, 0, 0 |
| flat | +0.530 [+0.515, +0.545] |  | +0.916 [+0.902, +0.931] |  | +0.964 [+0.958, +0.970] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| hall | +0.534 [+0.517, +0.550] |  | +0.896 [+0.877, +0.915] |  | +0.964 [+0.958, +0.970] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |
| loc | +0.479 [+0.463, +0.494] |  | +0.939 [+0.925, +0.953] |  | +1.000 [+1.000, +1.000] [fuser prior-only] | 10, -, 10, -, 10 | 60, -, 60, -, 60 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.794 [+0.787, +0.801] |  |  | -, -, 10, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.832 [+0.824, +0.840] | +0.861 [+0.855, +0.867] | +0.873 [+0.868, +0.878] | +0.903 [+0.898, +0.908] | +0.894 [+0.888, +0.899] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.861 [+0.855, +0.866] | +0.873 [+0.868, +0.879] | +0.881 [+0.876, +0.886] | +0.900 [+0.896, +0.905] | +0.899 [+0.895, +0.904] [fuser prior-only] | 10, 10, 10, 10, 10 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.832 [+0.824, +0.839] |  | +0.881 [+0.876, +0.886] |  | +0.894 [+0.888, +0.899] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.832 [+0.824, +0.840] |  | +0.875 [+0.870, +0.880] |  | +0.894 [+0.888, +0.899] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.752 [+0.740, +0.764] |  | +0.844 [+0.838, +0.850] |  | +0.886 [+0.880, +0.891] [fuser prior-only] | 10, -, 10, -, 10 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
