# Version v4.2 full (the coverage gate set per head and in the local learner: no gate k0, tempered k4, binary gate kinf)

Runs: H: figs\recall\s02\v4.2\full\H (profile p42H, family H, local gate k0, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share design H); Hg: figs\recall\s02\v4.2\full\Hg (profile p42Hg, family H, local gate kinf, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share design H); Hk: figs\recall\s02\v4.2\full\Hk (profile p42Hk, family H, local gate k4, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share design H); P: figs\recall\s02\v4.2\full\P (profile p42P, family P, local gate k0, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share 1.0); Pg: figs\recall\s02\v4.2\full\Pg (profile p42Pg, family P, local gate kinf, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share 1.0); Pk: figs\recall\s02\v4.2\full\Pk (profile p42Pk, family P, local gate k4, version v4.2 full, code 75ccc4e, 18 of 18 jobs, partial_share 1.0).
Seeds: 10, 11, 12 (mean [95% t interval over the seeds]).
Families (never pooled with each other): H: H (local k0), Hk (local k4), Hg (local kinf); P: P (local k0), Pk (local k4), Pg (local kinf).

Checked before the tables (a difference stops the script): the stream settings (72 stream(s) compared across cells) and the truth of every stream in every cell of its family, the truth of every method of a job.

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
| PS (local learner k0) | +0.221 [+0.145, +0.297] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.149 [+0.104, +0.193] | +0.098 [+0.059, +0.137] | +0.076 [+0.058, +0.093] | +0.074 [+0.058, +0.090] | +0.075 [+0.059, +0.090] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.169 [+0.117, +0.220] | +0.123 [+0.086, +0.160] | +0.100 [+0.072, +0.127] | +0.098 [+0.073, +0.123] | +0.098 [+0.073, +0.123] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.172 [+0.124, +0.221] |  | +0.132 [+0.077, +0.187] |  | +0.166 [+0.096, +0.236] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.153 [+0.106, +0.200] |  | +0.089 [+0.068, +0.109] |  | +0.111 [+0.078, +0.143] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.169 [+0.117, +0.220] |  | +0.124 [+0.083, +0.166] |  | +0.164 [+0.101, +0.227] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.194 [+0.155, +0.233] |  |  |  |  | 3, -, -, -, - | 18, -, -, -, - | 0, -, -, -, - |
| ref | +0.133 [+0.108, +0.159] | +0.084 [+0.056, +0.113] | +0.059 [+0.048, +0.071] | +0.056 [+0.044, +0.068] | +0.057 [+0.045, +0.069] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.142 [+0.120, +0.164] | +0.106 [+0.088, +0.124] | +0.086 [+0.077, +0.094] | +0.083 [+0.076, +0.090] | +0.083 [+0.076, +0.090] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.140 [+0.116, +0.164] |  | +0.082 [+0.058, +0.106] |  | +0.098 [+0.060, +0.135] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.135 [+0.108, +0.161] |  | +0.065 [+0.053, +0.077] |  | +0.073 [+0.059, +0.087] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.131 [+0.096, +0.166] |  | +0.061 [+0.041, +0.081] |  | +0.081 [+0.043, +0.120] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.373 [+0.317, +0.428] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.314 [+0.285, +0.343] | +0.296 [+0.266, +0.327] | +0.293 [+0.260, +0.327] | +0.297 [+0.259, +0.335] | +0.297 [+0.259, +0.336] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.308 [+0.282, +0.333] | +0.293 [+0.265, +0.321] | +0.289 [+0.263, +0.316] | +0.291 [+0.261, +0.321] | +0.291 [+0.262, +0.321] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.324 [+0.296, +0.351] |  | +0.322 [+0.283, +0.361] |  | +0.359 [+0.321, +0.396] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.316 [+0.286, +0.347] |  | +0.306 [+0.267, +0.346] |  | +0.330 [+0.285, +0.376] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.362 [+0.310, +0.413] |  | +0.348 [+0.294, +0.402] |  | +0.369 [+0.319, +0.419] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.340 [+0.282, +0.398] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.310 [+0.276, +0.345] | +0.286 [+0.247, +0.326] | +0.279 [+0.240, +0.319] | +0.281 [+0.240, +0.323] | +0.282 [+0.240, +0.325] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.292 [+0.258, +0.326] | +0.276 [+0.238, +0.314] | +0.270 [+0.232, +0.309] | +0.271 [+0.231, +0.310] | +0.271 [+0.231, +0.311] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.314 [+0.280, +0.347] |  | +0.290 [+0.248, +0.331] |  | +0.308 [+0.264, +0.352] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.311 [+0.277, +0.346] |  | +0.284 [+0.242, +0.325] |  | +0.295 [+0.249, +0.342] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.330 [+0.283, +0.378] |  | +0.282 [+0.232, +0.332] |  | +0.289 [+0.239, +0.339] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.747 [+0.695, +0.800] |  |  |  |  | 3, -, -, -, - | 18, -, -, -, - | 0, -, -, -, - |
| ref | +0.725 [+0.669, +0.782] | +0.870 [+0.816, +0.924] | +0.930 [+0.921, +0.939] | +0.938 [+0.935, +0.942] | +0.939 [+0.937, +0.941] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.767 [+0.711, +0.823] | +0.864 [+0.822, +0.906] | +0.917 [+0.912, +0.923] | +0.927 [+0.924, +0.930] | +0.928 [+0.926, +0.929] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.722 [+0.672, +0.771] |  | +0.935 [+0.924, +0.945] |  | +0.942 [+0.941, +0.944] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.725 [+0.670, +0.780] |  | +0.932 [+0.922, +0.941] |  | +0.939 [+0.932, +0.946] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.718 [+0.659, +0.776] |  | +0.973 [+0.967, +0.980] |  | +0.980 [+0.972, +0.989] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### H (fuser gate only, local learner: k0): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.791 [+0.748, +0.835] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.845 [+0.821, +0.869] | +0.864 [+0.836, +0.892] | +0.869 [+0.845, +0.894] | +0.872 [+0.847, +0.896] | +0.872 [+0.847, +0.898] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.867 [+0.849, +0.884] | +0.878 [+0.856, +0.899] | +0.882 [+0.860, +0.903] | +0.884 [+0.861, +0.906] | +0.884 [+0.862, +0.906] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.846 [+0.822, +0.870] |  | +0.873 [+0.849, +0.896] |  | +0.875 [+0.853, +0.898] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.845 [+0.821, +0.870] |  | +0.870 [+0.845, +0.896] |  | +0.873 [+0.846, +0.900] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.796 [+0.750, +0.843] |  | +0.841 [+0.798, +0.885] |  | +0.850 [+0.808, +0.892] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.153 [+0.085, +0.221] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.144 [+0.099, +0.188] | +0.091 [+0.046, +0.136] | +0.067 [+0.051, +0.083] | +0.065 [+0.052, +0.078] | +0.066 [+0.052, +0.079] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.131 [+0.093, +0.170] | +0.097 [+0.061, +0.134] | +0.082 [+0.066, +0.098] | +0.085 [+0.066, +0.103] | +0.086 [+0.066, +0.106] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.174 [+0.115, +0.233] |  | +0.127 [+0.079, +0.176] |  | +0.160 [+0.089, +0.231] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.147 [+0.106, +0.189] |  | +0.080 [+0.067, +0.094] |  | +0.103 [+0.082, +0.123] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.166 [+0.114, +0.218] |  | +0.120 [+0.080, +0.160] |  | +0.158 [+0.088, +0.228] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.088 [+0.042, +0.133] | -, -, -, -, 3 | -, -, -, -, 18 | -, -, -, -, 0 |
| ref | +0.119 [+0.085, +0.153] | +0.070 [+0.037, +0.103] | +0.044 [+0.028, +0.060] | +0.041 [+0.025, +0.056] | +0.042 [+0.026, +0.058] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.087 [+0.054, +0.120] | +0.064 [+0.036, +0.093] | +0.051 [+0.032, +0.069] | +0.051 [+0.032, +0.070] | +0.051 [+0.031, +0.071] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.128 [+0.086, +0.169] |  | +0.066 [+0.039, +0.093] |  | +0.081 [+0.036, +0.126] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.121 [+0.086, +0.155] |  | +0.049 [+0.033, +0.066] |  | +0.058 [+0.035, +0.081] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.130 [+0.098, +0.161] |  | +0.057 [+0.037, +0.076] |  | +0.077 [+0.035, +0.118] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.328 [+0.256, +0.400] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.289 [+0.258, +0.320] | +0.268 [+0.231, +0.306] | +0.260 [+0.225, +0.294] | +0.259 [+0.222, +0.296] | +0.259 [+0.222, +0.297] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.277 [+0.245, +0.309] | +0.263 [+0.225, +0.302] | +0.257 [+0.219, +0.294] | +0.257 [+0.218, +0.296] | +0.257 [+0.217, +0.296] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.298 [+0.267, +0.330] |  | +0.291 [+0.248, +0.334] |  | +0.321 [+0.268, +0.374] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.290 [+0.256, +0.325] |  | +0.271 [+0.228, +0.315] |  | +0.289 [+0.236, +0.341] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.335 [+0.273, +0.396] |  | +0.312 [+0.249, +0.375] |  | +0.322 [+0.251, +0.392] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.260 [+0.210, +0.310] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.280 [+0.255, +0.306] | +0.252 [+0.221, +0.282] | +0.240 [+0.210, +0.269] | +0.238 [+0.208, +0.269] | +0.239 [+0.209, +0.269] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.242 [+0.216, +0.267] | +0.229 [+0.201, +0.258] | +0.223 [+0.194, +0.253] | +0.223 [+0.193, +0.252] | +0.223 [+0.193, +0.253] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.283 [+0.256, +0.311] |  | +0.250 [+0.218, +0.283] |  | +0.263 [+0.230, +0.296] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.281 [+0.255, +0.307] |  | +0.244 [+0.212, +0.276] |  | +0.250 [+0.217, +0.284] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.307 [+0.259, +0.354] |  | +0.254 [+0.203, +0.305] |  | +0.255 [+0.205, +0.306] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.969 [+0.962, +0.977] | -, -, -, -, 3 | -, -, -, -, 18 | -, -, -, -, 0 |
| ref | +0.759 [+0.718, +0.801] | +0.907 [+0.860, +0.954] | +0.968 [+0.960, +0.975] | +0.975 [+0.967, +0.983] | +0.976 [+0.969, +0.982] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.934 [+0.920, +0.949] | +0.964 [+0.950, +0.978] | +0.978 [+0.974, +0.982] | +0.978 [+0.973, +0.983] | +0.978 [+0.974, +0.983] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.759 [+0.716, +0.802] |  | +0.971 [+0.964, +0.978] |  | +0.978 [+0.973, +0.984] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.762 [+0.723, +0.801] |  | +0.969 [+0.963, +0.974] |  | +0.975 [+0.973, +0.977] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.722 [+0.674, +0.770] |  | +0.976 [+0.970, +0.981] |  | +0.982 [+0.973, +0.991] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Hg (fuser gate only, local learner: kinf): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.855 [+0.824, +0.886] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.862 [+0.845, +0.878] | +0.882 [+0.864, +0.900] | +0.889 [+0.875, +0.904] | +0.892 [+0.878, +0.907] | +0.893 [+0.878, +0.908] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.894 [+0.885, +0.903] | +0.897 [+0.887, +0.908] | +0.899 [+0.888, +0.910] | +0.900 [+0.889, +0.911] | +0.901 [+0.889, +0.912] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.862 [+0.848, +0.877] |  | +0.891 [+0.876, +0.906] |  | +0.895 [+0.881, +0.909] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.862 [+0.846, +0.877] |  | +0.889 [+0.874, +0.905] |  | +0.893 [+0.878, +0.908] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.826 [+0.790, +0.862] |  | +0.872 [+0.836, +0.907] |  | +0.878 [+0.845, +0.912] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.134 [+0.066, +0.201] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.141 [+0.082, +0.200] | +0.093 [+0.041, +0.146] | +0.070 [+0.044, +0.097] | +0.068 [+0.045, +0.091] | +0.069 [+0.046, +0.092] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.133 [+0.081, +0.186] | +0.100 [+0.056, +0.144] | +0.079 [+0.057, +0.102] | +0.076 [+0.058, +0.094] | +0.076 [+0.059, +0.094] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.171 [+0.096, +0.247] |  | +0.129 [+0.066, +0.192] |  | +0.160 [+0.086, +0.234] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.145 [+0.084, +0.206] |  | +0.084 [+0.054, +0.114] |  | +0.105 [+0.070, +0.140] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.163 [+0.105, +0.221] |  | +0.120 [+0.081, +0.159] |  | +0.158 [+0.099, +0.217] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.094 [+0.048, +0.140] |  |  | -, -, 3, -, - | -, -, 18, -, - | -, -, 0, -, - |
| ref | +0.115 [+0.080, +0.151] | +0.068 [+0.030, +0.107] | +0.043 [+0.024, +0.062] | +0.039 [+0.022, +0.056] | +0.040 [+0.023, +0.058] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.095 [+0.062, +0.128] | +0.069 [+0.038, +0.099] | +0.051 [+0.032, +0.070] | +0.048 [+0.031, +0.065] | +0.048 [+0.030, +0.065] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.126 [+0.080, +0.171] |  | +0.065 [+0.032, +0.097] |  | +0.080 [+0.032, +0.127] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.118 [+0.079, +0.156] |  | +0.048 [+0.026, +0.070] |  | +0.056 [+0.028, +0.083] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.130 [+0.097, +0.163] |  | +0.057 [+0.037, +0.077] |  | +0.077 [+0.039, +0.115] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.348 [+0.281, +0.416] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.307 [+0.265, +0.348] | +0.287 [+0.244, +0.329] | +0.279 [+0.237, +0.322] | +0.280 [+0.237, +0.324] | +0.281 [+0.237, +0.325] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.296 [+0.259, +0.334] | +0.283 [+0.244, +0.322] | +0.277 [+0.236, +0.318] | +0.277 [+0.235, +0.318] | +0.277 [+0.236, +0.318] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.317 [+0.272, +0.361] |  | +0.310 [+0.264, +0.356] |  | +0.345 [+0.300, +0.389] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.309 [+0.265, +0.352] |  | +0.292 [+0.248, +0.336] |  | +0.314 [+0.264, +0.364] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.359 [+0.302, +0.417] |  | +0.342 [+0.282, +0.403] |  | +0.361 [+0.311, +0.411] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.292 [+0.244, +0.340] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.297 [+0.268, +0.326] | +0.269 [+0.235, +0.304] | +0.258 [+0.226, +0.291] | +0.258 [+0.226, +0.291] | +0.259 [+0.226, +0.292] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.264 [+0.237, +0.292] | +0.250 [+0.220, +0.280] | +0.243 [+0.213, +0.273] | +0.243 [+0.213, +0.273] | +0.243 [+0.213, +0.273] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.301 [+0.270, +0.332] |  | +0.269 [+0.234, +0.304] |  | +0.285 [+0.248, +0.322] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.298 [+0.268, +0.327] |  | +0.262 [+0.229, +0.296] |  | +0.272 [+0.235, +0.309] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.326 [+0.284, +0.369] |  | +0.277 [+0.234, +0.321] |  | +0.284 [+0.245, +0.323] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.927 [+0.881, +0.973] |  |  | -, -, 3, -, - | -, -, 18, -, - | -, -, 0, -, - |
| ref | +0.754 [+0.710, +0.798] | +0.903 [+0.854, +0.952] | +0.963 [+0.954, +0.971] | +0.970 [+0.966, +0.974] | +0.971 [+0.967, +0.975] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.867 [+0.814, +0.921] | +0.928 [+0.889, +0.966] | +0.964 [+0.951, +0.976] | +0.970 [+0.962, +0.977] | +0.971 [+0.964, +0.977] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.753 [+0.702, +0.804] |  | +0.967 [+0.955, +0.978] |  | +0.975 [+0.971, +0.978] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.756 [+0.709, +0.803] |  | +0.964 [+0.957, +0.972] |  | +0.971 [+0.970, +0.972] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.717 [+0.670, +0.763] |  | +0.973 [+0.965, +0.980] |  | +0.979 [+0.969, +0.989] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Hk (fuser gate only, local learner: k4): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.819 [+0.789, +0.848] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.846 [+0.830, +0.863] | +0.867 [+0.848, +0.887] | +0.875 [+0.858, +0.891] | +0.877 [+0.859, +0.896] | +0.878 [+0.860, +0.896] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.874 [+0.865, +0.884] | +0.881 [+0.871, +0.891] | +0.885 [+0.874, +0.896] | +0.887 [+0.875, +0.898] | +0.887 [+0.876, +0.898] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.845 [+0.827, +0.864] |  | +0.877 [+0.860, +0.893] |  | +0.880 [+0.863, +0.897] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.846 [+0.829, +0.864] |  | +0.875 [+0.858, +0.892] |  | +0.878 [+0.860, +0.896] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.798 [+0.763, +0.832] |  | +0.843 [+0.810, +0.876] |  | +0.853 [+0.822, +0.883] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.440 [+0.222, +0.657] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.290 [+0.190, +0.391] | +0.211 [+0.123, +0.300] | +0.167 [+0.118, +0.215] | +0.197 [+0.128, +0.266] | +0.367 [+0.226, +0.507] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.331 [+0.168, +0.494] | +0.271 [+0.123, +0.419] | +0.230 [+0.114, +0.346] | +0.248 [+0.148, +0.347] | +0.358 [+0.220, +0.496] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.301 [+0.204, +0.398] |  | +0.247 [+0.144, +0.350] |  | +0.366 [+0.226, +0.507] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.292 [+0.189, +0.396] |  | +0.187 [+0.150, +0.223] |  | +0.367 [+0.230, +0.505] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.282 [+0.207, +0.357] |  | +0.230 [+0.124, +0.336] |  | +0.363 [+0.215, +0.512] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.422 [+0.312, +0.531] |  |  |  |  | 3, -, -, -, - | 18, -, -, -, - | 0, -, -, -, - |
| ref | +0.260 [+0.213, +0.308] | +0.194 [+0.121, +0.266] | +0.154 [+0.109, +0.198] | +0.181 [+0.119, +0.242] | +0.352 [+0.222, +0.483] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.325 [+0.247, +0.403] | +0.276 [+0.176, +0.376] | +0.242 [+0.162, +0.322] | +0.257 [+0.188, +0.327] | +0.355 [+0.257, +0.452] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.266 [+0.219, +0.313] |  | +0.198 [+0.127, +0.269] |  | +0.352 [+0.221, +0.483] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.262 [+0.211, +0.312] |  | +0.165 [+0.127, +0.203] |  | +0.353 [+0.224, +0.482] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.233 [+0.193, +0.273] |  | +0.156 [+0.100, +0.212] |  | +0.357 [+0.210, +0.504] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.466 [+0.432, +0.500] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.421 [+0.393, +0.450] | +0.399 [+0.358, +0.439] | +0.394 [+0.359, +0.429] | +0.431 [+0.415, +0.446] | +0.584 [+0.545, +0.623] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.409 [+0.392, +0.427] | +0.393 [+0.370, +0.416] | +0.389 [+0.367, +0.412] | +0.412 [+0.389, +0.435] | +0.495 [+0.458, +0.532] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.429 [+0.408, +0.449] |  | +0.434 [+0.421, +0.448] |  | +0.584 [+0.546, +0.622] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.424 [+0.399, +0.448] |  | +0.419 [+0.397, +0.440] |  | +0.584 [+0.544, +0.624] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.452 [+0.428, +0.475] |  | +0.434 [+0.399, +0.468] |  | +0.502 [+0.439, +0.566] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.438 [+0.426, +0.451] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.419 [+0.400, +0.438] | +0.390 [+0.354, +0.427] | +0.381 [+0.347, +0.415] | +0.412 [+0.400, +0.424] | +0.557 [+0.546, +0.569] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.396 [+0.387, +0.406] | +0.378 [+0.356, +0.401] | +0.372 [+0.350, +0.394] | +0.390 [+0.383, +0.398] | +0.455 [+0.449, +0.461] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.422 [+0.404, +0.440] |  | +0.399 [+0.369, +0.429] |  | +0.557 [+0.546, +0.568] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.420 [+0.401, +0.439] |  | +0.392 [+0.361, +0.424] |  | +0.557 [+0.545, +0.570] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.433 [+0.417, +0.448] |  | +0.372 [+0.355, +0.388] |  | +0.436 [+0.405, +0.467] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.478 [+0.374, +0.583] |  |  |  |  | 3, -, -, -, - | 18, -, -, -, - | 0, -, -, -, - |
| ref | +0.438 [+0.340, +0.536] | +0.620 [+0.485, +0.755] | +0.789 [+0.736, +0.843] | +0.913 [+0.887, +0.938] | +0.913 [+0.889, +0.938] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.507 [+0.401, +0.612] | +0.619 [+0.488, +0.750] | +0.741 [+0.642, +0.840] | +0.837 [+0.780, +0.894] | +0.805 [+0.749, +0.860] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.439 [+0.353, +0.526] |  | +0.832 [+0.784, +0.879] |  | +0.913 [+0.889, +0.938] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.443 [+0.354, +0.532] |  | +0.801 [+0.753, +0.849] |  | +0.913 [+0.889, +0.938] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.431 [+0.332, +0.530] |  | +0.902 [+0.877, +0.926] |  | +1.000 [+1.000, +1.000] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### P (fuser gate only, local learner: k0): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k0) | +0.751 [+0.733, +0.769] |  |  |  |  | 3, -, -, -, - | 0, -, -, -, - | 0, -, -, -, - |
| ref | +0.807 [+0.782, +0.832] | +0.836 [+0.798, +0.874] | +0.855 [+0.826, +0.884] | +0.896 [+0.880, +0.911] | +0.888 [+0.880, +0.896] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.842 [+0.827, +0.857] | +0.859 [+0.836, +0.882] | +0.870 [+0.849, +0.891] | +0.893 [+0.879, +0.907] | +0.888 [+0.882, +0.894] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.806 [+0.784, +0.829] |  | +0.865 [+0.840, +0.889] |  | +0.888 [+0.880, +0.896] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.807 [+0.781, +0.832] |  | +0.858 [+0.831, +0.886] |  | +0.888 [+0.880, +0.896] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.753 [+0.730, +0.776] |  | +0.844 [+0.825, +0.863] |  | +0.886 [+0.878, +0.893] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.366 [+0.217, +0.516] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.283 [+0.183, +0.384] [local learner prior-only] | +0.200 [+0.118, +0.282] [local learner prior-only] | +0.146 [+0.101, +0.191] [local learner prior-only] | +0.175 [+0.115, +0.235] [local learner prior-only] | +0.364 [+0.214, +0.515] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.255 [+0.146, +0.364] [local learner prior-only] | +0.191 [+0.100, +0.281] [local learner prior-only] | +0.151 [+0.089, +0.213] [local learner prior-only] | +0.211 [+0.136, +0.286] [local learner prior-only] | +0.365 [+0.215, +0.514] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.290 [+0.184, +0.396] [local learner prior-only] |  | +0.233 [+0.130, +0.336] [local learner prior-only] |  | +0.364 [+0.212, +0.515] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.285 [+0.171, +0.399] [local learner prior-only] |  | +0.168 [+0.125, +0.211] [local learner prior-only] |  | +0.365 [+0.213, +0.517] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.277 [+0.176, +0.377] [local learner prior-only] |  | +0.220 [+0.122, +0.318] [local learner prior-only] |  | +0.364 [+0.212, +0.515] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.362 [+0.214, +0.510] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 18 | -, -, -, -, 0 |
| ref | +0.261 [+0.204, +0.318] [local learner prior-only] | +0.194 [+0.118, +0.270] [local learner prior-only] | +0.151 [+0.098, +0.204] [local learner prior-only] | +0.172 [+0.106, +0.238] [local learner prior-only] | +0.361 [+0.214, +0.508] [prior-only floor] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.267 [+0.186, +0.348] [local learner prior-only] | +0.224 [+0.135, +0.313] [local learner prior-only] | +0.196 [+0.119, +0.273] [local learner prior-only] | +0.239 [+0.147, +0.330] [local learner prior-only] | +0.361 [+0.214, +0.509] [prior-only floor] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.265 [+0.205, +0.324] [local learner prior-only] |  | +0.190 [+0.113, +0.267] [local learner prior-only] |  | +0.360 [+0.213, +0.508] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.263 [+0.199, +0.327] [local learner prior-only] |  | +0.161 [+0.112, +0.211] [local learner prior-only] |  | +0.362 [+0.213, +0.511] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.226 [+0.184, +0.267] [local learner prior-only] |  | +0.144 [+0.096, +0.191] [local learner prior-only] |  | +0.360 [+0.212, +0.508] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.401 [+0.384, +0.418] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.310 [+0.284, +0.337] [local learner prior-only] | +0.302 [+0.278, +0.325] [local learner prior-only] | +0.299 [+0.278, +0.320] [local learner prior-only] | +0.299 [+0.279, +0.319] [local learner prior-only] | +0.312 [+0.284, +0.341] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.308 [+0.287, +0.329] [local learner prior-only] | +0.302 [+0.284, +0.320] [local learner prior-only] | +0.299 [+0.282, +0.317] [local learner prior-only] | +0.302 [+0.281, +0.324] [local learner prior-only] | +0.313 [+0.284, +0.343] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.312 [+0.287, +0.338] [local learner prior-only] |  | +0.304 [+0.279, +0.328] [local learner prior-only] |  | +0.312 [+0.284, +0.341] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.310 [+0.283, +0.337] [local learner prior-only] |  | +0.304 [+0.277, +0.330] [local learner prior-only] |  | +0.312 [+0.284, +0.341] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.416 [+0.398, +0.434] [local learner prior-only] |  | +0.376 [+0.367, +0.386] [local learner prior-only] |  | +0.401 [+0.385, +0.417] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.339 [+0.298, +0.381] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.323 [+0.288, +0.359] [local learner prior-only] | +0.298 [+0.256, +0.340] [local learner prior-only] | +0.289 [+0.252, +0.326] [local learner prior-only] | +0.290 [+0.255, +0.324] [local learner prior-only] | +0.303 [+0.262, +0.343] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.291 [+0.252, +0.330] [local learner prior-only] | +0.281 [+0.242, +0.320] [local learner prior-only] | +0.277 [+0.239, +0.314] [local learner prior-only] | +0.280 [+0.243, +0.317] [local learner prior-only] | +0.289 [+0.249, +0.328] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.323 [+0.289, +0.356] [local learner prior-only] |  | +0.292 [+0.254, +0.330] [local learner prior-only] |  | +0.303 [+0.262, +0.343] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.323 [+0.290, +0.357] [local learner prior-only] |  | +0.291 [+0.254, +0.328] [local learner prior-only] |  | +0.303 [+0.262, +0.343] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.397 [+0.364, +0.430] [local learner prior-only] |  | +0.318 [+0.280, +0.357] [local learner prior-only] |  | +0.340 [+0.299, +0.381] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +1.000 [+1.000, +1.000] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 18 | -, -, -, -, 0 |
| ref | +0.521 [+0.457, +0.584] [local learner prior-only] | +0.707 [+0.601, +0.814] [local learner prior-only] | +0.881 [+0.853, +0.910] [local learner prior-only] | +1.000 [+0.999, +1.000] [local learner prior-only] | +1.000 [+1.000, +1.000] [prior-only floor] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.892 [+0.871, +0.913] [local learner prior-only] | +0.939 [+0.906, +0.971] [local learner prior-only] | +0.978 [+0.969, +0.986] [local learner prior-only] | +1.000 [+0.999, +1.000] [local learner prior-only] | +1.000 [+1.000, +1.000] [prior-only floor] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.524 [+0.459, +0.589] [local learner prior-only] |  | +0.922 [+0.902, +0.941] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.527 [+0.461, +0.593] [local learner prior-only] |  | +0.894 [+0.877, +0.911] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.445 [+0.361, +0.529] [local learner prior-only] |  | +0.912 [+0.896, +0.928] [local learner prior-only] |  | +1.000 [+1.000, +1.000] [prior-only floor] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Pg (fuser gate only, local learner: kinf): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner kinf) |  |  |  |  | +0.871 [+0.865, +0.878] [local learner prior-only] | -, -, -, -, 3 | -, -, -, -, 0 | -, -, -, -, 0 |
| ref | +0.868 [+0.857, +0.879] [local learner prior-only] | +0.889 [+0.870, +0.907] [local learner prior-only] | +0.897 [+0.885, +0.910] [local learner prior-only] | +0.915 [+0.901, +0.928] [local learner prior-only] | +0.919 [+0.905, +0.933] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.905 [+0.898, +0.912] [local learner prior-only] | +0.908 [+0.901, +0.915] [local learner prior-only] | +0.910 [+0.904, +0.917] [local learner prior-only] | +0.918 [+0.910, +0.925] [local learner prior-only] | +0.920 [+0.912, +0.929] [prior-only floor] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.870 [+0.857, +0.883] [local learner prior-only] |  | +0.902 [+0.889, +0.914] [local learner prior-only] |  | +0.919 [+0.905, +0.933] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.868 [+0.856, +0.879] [local learner prior-only] |  | +0.899 [+0.887, +0.912] [local learner prior-only] |  | +0.919 [+0.905, +0.933] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.801 [+0.789, +0.813] [local learner prior-only] |  | +0.893 [+0.880, +0.906] [local learner prior-only] |  | +0.922 [+0.911, +0.933] [prior-only floor] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): theta_err, subset rev3

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.265 [+0.183, +0.347] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.275 [+0.171, +0.378] | +0.194 [+0.117, +0.271] | +0.148 [+0.093, +0.203] | +0.178 [+0.106, +0.250] | +0.354 [+0.205, +0.502] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.270 [+0.162, +0.379] | +0.208 [+0.130, +0.287] | +0.161 [+0.106, +0.217] | +0.176 [+0.117, +0.235] | +0.285 [+0.180, +0.390] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.282 [+0.181, +0.383] |  | +0.231 [+0.122, +0.340] |  | +0.354 [+0.201, +0.507] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.278 [+0.157, +0.399] |  | +0.168 [+0.119, +0.216] |  | +0.354 [+0.202, +0.506] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.277 [+0.178, +0.375] |  | +0.225 [+0.124, +0.325] |  | +0.361 [+0.210, +0.513] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): theta_err, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.224 [+0.177, +0.271] |  |  | -, -, 3, -, - | -, -, 18, -, - | -, -, 0, -, - |
| ref | +0.223 [+0.177, +0.269] | +0.155 [+0.097, +0.213] | +0.117 [+0.075, +0.159] | +0.144 [+0.091, +0.197] | +0.318 [+0.185, +0.450] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.219 [+0.165, +0.273] | +0.172 [+0.111, +0.232] | +0.138 [+0.090, +0.186] | +0.151 [+0.102, +0.200] | +0.233 [+0.146, +0.319] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.230 [+0.178, +0.282] |  | +0.158 [+0.094, +0.222] |  | +0.318 [+0.181, +0.454] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.224 [+0.174, +0.274] |  | +0.128 [+0.091, +0.165] |  | +0.318 [+0.184, +0.452] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.231 [+0.192, +0.270] |  | +0.149 [+0.097, +0.201] |  | +0.357 [+0.211, +0.502] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): rmse_f, subset rev3 (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.430 [+0.415, +0.445] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.384 [+0.361, +0.406] | +0.361 [+0.331, +0.390] | +0.353 [+0.332, +0.374] | +0.395 [+0.386, +0.405] | +0.549 [+0.535, +0.564] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.376 [+0.367, +0.385] | +0.360 [+0.345, +0.376] | +0.354 [+0.345, +0.363] | +0.379 [+0.378, +0.380] | +0.466 [+0.452, +0.480] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.390 [+0.370, +0.410] |  | +0.398 [+0.377, +0.419] |  | +0.549 [+0.534, +0.564] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.386 [+0.364, +0.408] |  | +0.374 [+0.359, +0.389] |  | +0.549 [+0.535, +0.563] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.451 [+0.440, +0.462] |  | +0.426 [+0.408, +0.444] |  | +0.490 [+0.466, +0.514] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): rmse_f, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.374 [+0.360, +0.388] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.378 [+0.360, +0.396] | +0.347 [+0.316, +0.378] | +0.334 [+0.306, +0.363] | +0.373 [+0.350, +0.395] | +0.521 [+0.506, +0.536] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.349 [+0.338, +0.360] | +0.333 [+0.314, +0.351] | +0.325 [+0.307, +0.343] | +0.343 [+0.330, +0.357] | +0.405 [+0.389, +0.420] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.381 [+0.362, +0.400] |  | +0.355 [+0.328, +0.383] |  | +0.521 [+0.507, +0.536] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.379 [+0.360, +0.397] |  | +0.344 [+0.317, +0.371] |  | +0.521 [+0.507, +0.536] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.431 [+0.415, +0.446] |  | +0.365 [+0.352, +0.378] |  | +0.428 [+0.400, +0.455] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): th_cov90, subset all

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.742 [+0.653, +0.832] |  |  | -, -, 3, -, - | -, -, 18, -, - | -, -, 0, -, - |
| ref | +0.473 [+0.390, +0.556] | +0.659 [+0.538, +0.779] | +0.834 [+0.780, +0.888] | +0.954 [+0.932, +0.975] | +0.954 [+0.932, +0.976] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.625 [+0.517, +0.733] | +0.711 [+0.603, +0.819] | +0.826 [+0.741, +0.911] | +0.913 [+0.867, +0.958] | +0.897 [+0.847, +0.947] [fuser prior-only] | 3, 3, 3, 3, 3 | 18, 18, 18, 18, 18 | 0, 0, 0, 0, 0 |
| flat | +0.480 [+0.396, +0.564] |  | +0.873 [+0.824, +0.921] |  | +0.954 [+0.932, +0.976] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| hall | +0.481 [+0.400, +0.562] |  | +0.844 [+0.787, +0.900] |  | +0.954 [+0.932, +0.976] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |
| loc | +0.427 [+0.336, +0.518] |  | +0.904 [+0.885, +0.923] |  | +1.000 [+1.000, +1.000] [fuser prior-only] | 3, -, 3, -, 3 | 18, -, 18, -, 18 | 0, -, 0, -, 0 |

### Pk (fuser gate only, local learner: k4): cov90, subset all (not method-level)

| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |
|---|---|---|---|---|---|---|---|---|
| PS (local learner k4) |  |  | +0.798 [+0.787, +0.808] |  |  | -, -, 3, -, - | -, -, 0, -, - | -, -, 0, -, - |
| ref | +0.825 [+0.800, +0.850] | +0.855 [+0.825, +0.884] | +0.871 [+0.849, +0.893] | +0.902 [+0.888, +0.915] | +0.893 [+0.879, +0.907] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| ref:M1 (not method-level) | +0.858 [+0.847, +0.870] | +0.870 [+0.855, +0.884] | +0.880 [+0.866, +0.893] | +0.899 [+0.890, +0.908] | +0.899 [+0.893, +0.905] [fuser prior-only] | 3, 3, 3, 3, 3 | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |
| flat | +0.825 [+0.801, +0.848] |  | +0.877 [+0.856, +0.898] |  | +0.893 [+0.879, +0.906] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| hall | +0.826 [+0.802, +0.849] |  | +0.872 [+0.851, +0.894] |  | +0.893 [+0.879, +0.906] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
| loc | +0.751 [+0.732, +0.770] |  | +0.847 [+0.832, +0.861] |  | +0.892 [+0.888, +0.896] [fuser prior-only] | 3, -, 3, -, 3 | 0, -, 0, -, 0 | 0, -, 0, -, 0 |
