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

## Checks (every stream; count of rows or search steps that differ; 0 expected)

| check | pair | cell or family | rows or steps | streams | max |
|---|---|---|---|---|---|
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | H | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | H | 41272 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | H | 41272 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | H | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | H | 41272 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | H | 41272 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | H | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | H | 8025 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | H | 8025 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | H | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | H | 41272 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | H | 41272 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | H | 41272 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | H | 41272 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | H | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | Hg | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | Hg | 39257 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | Hg | 39257 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | Hg | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | Hg | 39257 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | Hg | 39257 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | Hg | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | Hg | 7372 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | Hg | 7372 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | Hg | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | Hg | 39257 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | Hg | 39257 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | Hg | 39257 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | Hg | 39257 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | Hg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | Hk | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | Hk | 39419 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | Hk | 39419 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | Hk | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | Hk | 39419 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | Hk | 39419 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | Hk | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | Hk | 7548 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | Hk | 7548 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | Hk | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | Hk | 39419 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | Hk | 39419 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | Hk | 39419 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | Hk | 39419 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | Hk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | P | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | P | 45135 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | P | 45135 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | P | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | P | 45135 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | P | 45135 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | P | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | P | 9313 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | P | 9313 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | P | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | P | 45135 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | P | 45135 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | P | 45135 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | P | 45135 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | P | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | Pg | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | Pg | 42648 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | Pg | 42648 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | Pg | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | Pg | 42648 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | Pg | 42648 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | Pg | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | Pg | 8215 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | Pg | 8215 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | Pg | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | Pg | 42648 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | Pg | 42648 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | Pg | 42648 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | Pg | 42648 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | Pg | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@k4 vs flat@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | flat@kinf vs flat@k0 | Pk | 67242 | 60 | 0 |
| the same search steps at every gate setting | flat@k4 vs flat@k0 | Pk | 43305 | 60 | 0 |
| the same search steps at every gate setting | flat@kinf vs flat@k0 | Pk | 43305 | 60 | 0 |
| recall on the same rows at every gate setting | hall@k4 vs hall@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | hall@kinf vs hall@k0 | Pk | 67242 | 60 | 0 |
| the same search steps at every gate setting | hall@k4 vs hall@k0 | Pk | 43305 | 60 | 0 |
| the same search steps at every gate setting | hall@kinf vs hall@k0 | Pk | 43305 | 60 | 0 |
| recall on the same rows at every gate setting | loc@k4 vs loc@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | loc@kinf vs loc@k0 | Pk | 67242 | 60 | 0 |
| the same search steps at every gate setting | loc@k4 vs loc@k0 | Pk | 8650 | 60 | 0 |
| the same search steps at every gate setting | loc@kinf vs loc@k0 | Pk | 8650 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k2 vs ref@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k4 vs ref@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@k8 vs ref@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref@kinf vs ref@k0 | Pk | 67242 | 60 | 0 |
| the same search steps at every gate setting | ref@k2 vs ref@k0 | Pk | 43305 | 60 | 0 |
| the same search steps at every gate setting | ref@k4 vs ref@k0 | Pk | 43305 | 60 | 0 |
| the same search steps at every gate setting | ref@k8 vs ref@k0 | Pk | 43305 | 60 | 0 |
| the same search steps at every gate setting | ref@kinf vs ref@k0 | Pk | 43305 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k2 vs ref:M1@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k4 vs ref:M1@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@k8 vs ref:M1@k0 | Pk | 67242 | 60 | 0 |
| recall on the same rows at every gate setting | ref:M1@kinf vs ref:M1@k0 | Pk | 67242 | 60 | 0 |
| the same data stream in every cell of the family (settings and truth; checked before the tables) | Hk vs H | H: method level | 67242 | 60 | 0 |
| the same data stream in every cell of the family (settings and truth; checked before the tables) | Hg vs H | H: method level | 67242 | 60 | 0 |
| the same data stream in every cell of the family (settings and truth; checked before the tables) | Pk vs P | P: method level | 67242 | 60 | 0 |
| the same data stream in every cell of the family (settings and truth; checked before the tables) | Pg vs P | P: method level | 67242 | 60 | 0 |

All checks: 0.

## Lines without any defined value (no defined value, n seeds 0; for example an empty subset): 0

## Lines with a value but without every seed of their group (flagged !seeds): 0

## Lines with unmatched rows (a value of one side only; counted in rows dropped): 0
