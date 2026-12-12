# Version v4o (retrieval diagnostics; oracle heads are DIAGNOSTIC ORACLES that read the true regime quantities)

Runs: S6: figs\recall\s02\v4o\S6 (profile p4oS6, version v4o, code 466af41, 30 of 30 jobs); S: figs\recall\s02\v4o\S (profile p4oS, version v4o, code 466af41, 30 of 30 jobs); H: figs\recall\s02\v4o\H (profile p4oH, version v4o, code 466af41, 30 of 30 jobs); Hn: figs\recall\s02\v4o\Hn (profile p4oHn, version v4o, code 466af41, 30 of 30 jobs).
Seeds: 10, 11, 12, 13, 14.  Version line: v4o (docs/notes/recall_versions.md).

Every job of every folder is finished, of version v4o, every job of a cell has the same heads, and every stream has the columns the tables read.

Heads in each cell: S6: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; S: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; H: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; Hn: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1.

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:   PS                the restart baseline of the cell (the local learner);  off  the disabled head (no recall);   ref               the particle fused head with the response (mean-curve) retrieval: theta prior and discrepancy from                     the entrances the response rule retains (":e0.45:tfp", the method; the reference of every pair);   flat              flat theta prior, discrepancy borrowed (":e0.45:tfpflat");   oracle-th         DIAGNOSTIC ORACLE: theta prior from the k_t entrances nearest in the true theta (ret_theta otheta);   oracle-dl         DIAGNOSTIC ORACLE: discrepancy from the k_t entrances nearest in the true discrepancy (odelta);   oracle-th+dl      both;  "-top1" (ret_sel top1): the single nearest entrance instead of k_t;   rnd               control: theta prior from k_t entrances drawn at random from all candidates (equal weights);   hall              control: theta prior from all candidate entrances (equal weights);   wend              control: window-end prior (the smoothed laws at the batches aligned with t, only batch t absorbed);   ":M1"             mixture with the local learner (else hard decision). Every oracle and control head searches as ref (the same Q_t, decisions, recall timing and M1 start weight) and uses its random positions (common random numbers).  The theta of a hard particle head never reads its discrepancy: oracle-dl and oracle-dl-top1 have ref's theta in every row (theta_filt, theta_hat, th_lo90 and th_hi90 compared directly; checks.md). Metrics (row of batch t = the state after batch t - 1, summarize_v4): theta_err, th_cov90, th_w90, rmse_f, ls_joint, cov90.  Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4: after 1 to 3 batches) | first (first visits of a regime, segments after the first: no earlier segment of the true regime; its own earlier batches can still be candidates when the detected boundaries differ from the true ones, e.g. after a spurious restart inside the visit; retrieval.md gives the share of such search steps). Levels and paired differences A - B (B = ref for the oracle and control heads, also rnd / hall / ref - flat and ref - PS; the same with ":M1"): rows of A and B of the same stream and batch with a value of both; per stream the mean, per seed the mean over its streams, then mean and 95% t interval over the seeds; pooled: per seed the mean over the cells (summarize_v4.aggregate).  Split of a difference by the retrieval at the governing search step (raw column o_same of the oracle / random head: the search step that built the recalled learner of the row): no recall (the head's row has recall_on != 1) | sets identical (recall, o_same 1: the entrances and weights of theta prior and discrepancy are the response rule's; for a hard head the row equals ref's) | different (recall, o_same 0); share of the rows and mean [CI] per state. Retrieval (retrieval.md; the oracle diagnostics columns of ref's retrieval rows, every search step with candidates, and of the oracle / random heads' rows at the same step): share of the steps with a candidate of the current true regime (retr column any_reg), disagreement of the response-nearest entrance with the true-theta- / true-discrepancy-nearest (entrance, regime), true distances d_theta (theta units) and d_delta (L2 on [0, 1]) of the response top 1, the best candidate, the q-weighted response set, the oracle set with the response weights, the random set (rnd's theta-prior entrances; its d_delta from the evaluation-only column o_th_ddl) and all candidates; subsets all | rev | rev3 (search steps at the batches n_true 1-3 of a revisit: they build the learners of the rev3 rows) | first, at all steps with candidates and at the matched ones. Decision (decision.md): oracle - ref for theta_err and rmse_f on rev3 (and all); ref - rnd ("response - random") and ref - hall ("response - all-history"); call by the interval only: "gain" (upper end < 0: the first-named head is better), "no gain" (lower end >= 0, or identical: 0 in every seed), "too wide" (contains 0).

## Paired differences A - B: mean [95% t-CI] over seeds; call = which side when the interval excludes 0, "too wide" when it contains 0

### theta_err, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.037 [-0.047, -0.026] | hall < flat | 32820 | 30 | 5 |
| hall - flat | S | -0.002 [-0.004, +0.00004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - flat | H | -0.025 [-0.035, -0.014] | hall < flat | 32820 | 30 | 5 |
| hall - flat | Hn | -0.007 [-0.010, -0.004] | hall < flat | 32820 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.018 [-0.023, -0.012] | hall < flat | 131280 | 120 | 5 |
| hall - ref | S6 | +0.005 [+0.003, +0.006] | hall > ref | 32820 | 30 | 5 |
| hall - ref | S | +0.0004 [+0.0002, +0.001] | hall > ref | 32820 | 30 | 5 |
| hall - ref | H | +0.014 [+0.010, +0.018] | hall > ref | 32820 | 30 | 5 |
| hall - ref | Hn | +0.001 [+0.0002, +0.002] | hall > ref | 32820 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.005 [+0.004, +0.006] | hall > ref | 131280 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.024 [-0.032, -0.016] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.002 [-0.003, -0.00005] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.020 [-0.027, -0.012] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.006 [-0.008, -0.004] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.013 [-0.016, -0.009] | hall:M1 < flat:M1 | 131280 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.003 [+0.002, +0.004] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0003 [+0.0002, +0.001] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.010 [+0.006, +0.014] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.002, +0.005] | hall:M1 > ref:M1 | 131280 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.006 [-0.001, +0.013] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.002 [+0.001, +0.003] | oracle-dl-top1:M1 > ref:M1 | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.011 [+0.008, +0.015] | oracle-dl-top1:M1 > ref:M1 | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.005 [+0.003, +0.007] | oracle-dl-top1:M1 > ref:M1 | 131280 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.0002 [-0.002, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.00001 [-0.00004, +0.0001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.001 [-0.001, -0.0003] | oracle-dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.00000 [-0.003, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.001, +0.0003] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-th - ref | S6 | -0.002 [-0.004, -0.001] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | H | -0.005 [-0.005, -0.004] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | Hn | -0.004 [-0.006, -0.002] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th < ref | 131280 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.002 [-0.004, -0.001] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | H | -0.005 [-0.005, -0.004] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.004 [-0.006, -0.002] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th+dl < ref | 131280 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0003 [-0.0004, -0.0001] | oracle-th+dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.003 [-0.004, -0.003] | oracle-th+dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.004 [-0.006, -0.002] | oracle-th+dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | oracle-th+dl:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.0004 [-0.001, -0.0003] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.004 [-0.005, -0.004] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.005 [-0.006, -0.003] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th-top1 < ref | 131280 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0003 [-0.0003, -0.0002] | oracle-th-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.002 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.005 [-0.006, -0.004] | oracle-th-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.002, -0.001] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0003 [-0.0004, -0.0001] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.003 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.004 [-0.005, -0.003] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 131280 | 120 | 5 |
| ref - PS | S6 | -0.090 [-0.123, -0.057] | ref < PS | 32820 | 30 | 5 |
| ref - PS | S | -0.012 [-0.033, +0.010] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref - PS | H | -0.046 [-0.058, -0.034] | ref < PS | 32820 | 30 | 5 |
| ref - PS | Hn | -0.065 [-0.075, -0.054] | ref < PS | 32820 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.053 [-0.068, -0.038] | ref < PS | 131280 | 120 | 5 |
| ref - flat | S6 | -0.041 [-0.052, -0.031] | ref < flat | 32820 | 30 | 5 |
| ref - flat | S | -0.002 [-0.004, -0.0004] | ref < flat | 32820 | 30 | 5 |
| ref - flat | H | -0.039 [-0.051, -0.027] | ref < flat | 32820 | 30 | 5 |
| ref - flat | Hn | -0.008 [-0.010, -0.006] | ref < flat | 32820 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.023 [-0.028, -0.017] | ref < flat | 131280 | 120 | 5 |
| ref:M1 - PS | S6 | -0.064 [-0.077, -0.052] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | S | -0.010 [-0.027, +0.007] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref:M1 - PS | H | -0.037 [-0.047, -0.027] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | Hn | -0.055 [-0.064, -0.047] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.042 [-0.050, -0.033] | ref:M1 < PS | 131280 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.027 [-0.036, -0.019] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.002 [-0.003, -0.0004] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.029 [-0.038, -0.020] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.007 [-0.009, -0.004] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.016 [-0.021, -0.012] | ref:M1 < flat:M1 | 131280 | 120 | 5 |
| rnd - flat | S6 | -0.036 [-0.047, -0.025] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd - flat | H | -0.022 [-0.032, -0.011] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | Hn | -0.010 [-0.013, -0.006] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.017 [-0.023, -0.012] | rnd < flat | 131280 | 120 | 5 |
| rnd - ref | S6 | +0.005 [+0.002, +0.009] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | S | +0.001 [+0.0004, +0.001] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | H | +0.018 [+0.014, +0.022] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | Hn | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.006 [+0.004, +0.007] | rnd > ref | 131280 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.024 [-0.033, -0.015] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.001 [-0.003, +0.0003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.018 [-0.025, -0.011] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.008 [-0.012, -0.005] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.013 [-0.017, -0.009] | rnd:M1 < flat:M1 | 131280 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.003 [+0.001, +0.005] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [+0.0003, +0.001] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.012 [+0.007, +0.016] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.002 [-0.003, -0.001] | rnd:M1 < ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.002, +0.005] | rnd:M1 > ref:M1 | 131280 | 120 | 5 |
| wend - ref | S6 | -0.001 [-0.003, +0.0004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend - ref | S | +0.001 [+0.001, +0.002] | wend > ref | 32820 | 30 | 5 |
| wend - ref | H | +0.002 [+0.001, +0.003] | wend > ref | 32820 | 30 | 5 |
| wend - ref | Hn | +0.005 [+0.002, +0.008] | wend > ref | 32820 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.002 [+0.001, +0.002] | wend > ref | 131280 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.002 [-0.003, -0.001] | wend:M1 < ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.0002 [-0.0001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.0002 [-0.0002, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.003 [+0.001, +0.006] | wend:M1 > ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.00001, +0.001] | too wide (CI contains 0) | 131280 | 120 | 5 |

### theta_err, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.039 [-0.050, -0.028] | hall < flat | 28752 | 30 | 5 |
| hall - flat | S | -0.002 [-0.004, -0.0002] | hall < flat | 28752 | 30 | 5 |
| hall - flat | H | -0.027 [-0.038, -0.016] | hall < flat | 28752 | 30 | 5 |
| hall - flat | Hn | -0.007 [-0.010, -0.005] | hall < flat | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.019 [-0.024, -0.013] | hall < flat | 115008 | 120 | 5 |
| hall - ref | S6 | +0.005 [+0.003, +0.007] | hall > ref | 28752 | 30 | 5 |
| hall - ref | S | +0.001 [+0.0003, +0.001] | hall > ref | 28752 | 30 | 5 |
| hall - ref | H | +0.016 [+0.011, +0.020] | hall > ref | 28752 | 30 | 5 |
| hall - ref | Hn | +0.001 [+0.0001, +0.002] | hall > ref | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.006 [+0.005, +0.007] | hall > ref | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.026 [-0.035, -0.017] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.002 [-0.003, -0.0001] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.021 [-0.029, -0.014] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.006 [-0.008, -0.004] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.014 [-0.018, -0.010] | hall:M1 < flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.004 [+0.003, +0.005] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0004 [+0.0002, +0.001] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.011 [+0.006, +0.016] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.001 [-0.0004, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | hall:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.007 [-0.001, +0.014] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.002 [+0.001, +0.004] | oracle-dl-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.013 [+0.009, +0.017] | oracle-dl-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.006 [+0.004, +0.008] | oracle-dl-top1:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.00001 [-0.00005, +0.0001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.001 [-0.001, -0.0004] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.001, +0.0004] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th - ref | S6 | -0.002 [-0.004, -0.001] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | S | -0.0004 [-0.0005, -0.0003] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | H | -0.005 [-0.005, -0.004] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | Hn | -0.004 [-0.007, -0.002] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th < ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.002 [-0.004, -0.001] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0004 [-0.0005, -0.0003] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | -0.005 [-0.005, -0.004] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.004 [-0.007, -0.002] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th+dl < ref | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0003 [-0.0004, -0.0001] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.004 [-0.004, -0.003] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.004 [-0.006, -0.003] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | oracle-th+dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.0004 [-0.0005, -0.0003] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.004 [-0.005, -0.004] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.005 [-0.007, -0.003] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | oracle-th-top1 < ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0003 [-0.0003, -0.0002] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.003 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.005 [-0.007, -0.004] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.002, -0.001] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0003 [-0.0004, -0.0002] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.003 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.005 [-0.006, -0.003] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | -0.097 [-0.135, -0.058] | ref < PS | 28752 | 30 | 5 |
| ref - PS | S | -0.013 [-0.037, +0.011] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - PS | H | -0.050 [-0.063, -0.037] | ref < PS | 28752 | 30 | 5 |
| ref - PS | Hn | -0.071 [-0.082, -0.061] | ref < PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.058 [-0.075, -0.041] | ref < PS | 115008 | 120 | 5 |
| ref - flat | S6 | -0.044 [-0.055, -0.034] | ref < flat | 28752 | 30 | 5 |
| ref - flat | S | -0.003 [-0.004, -0.001] | ref < flat | 28752 | 30 | 5 |
| ref - flat | H | -0.043 [-0.056, -0.029] | ref < flat | 28752 | 30 | 5 |
| ref - flat | Hn | -0.009 [-0.011, -0.007] | ref < flat | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.025 [-0.031, -0.018] | ref < flat | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | -0.069 [-0.083, -0.055] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | -0.011 [-0.030, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - PS | H | -0.041 [-0.051, -0.030] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | -0.061 [-0.071, -0.052] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.045 [-0.055, -0.036] | ref:M1 < PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.030 [-0.039, -0.021] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.002 [-0.004, -0.0005] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.032 [-0.042, -0.022] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.007 [-0.009, -0.005] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.018 [-0.022, -0.013] | ref:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | -0.039 [-0.050, -0.028] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | S | -0.002 [-0.004, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | H | -0.024 [-0.035, -0.013] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | Hn | -0.010 [-0.014, -0.007] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.019 [-0.024, -0.013] | rnd < flat | 115008 | 120 | 5 |
| rnd - ref | S6 | +0.005 [+0.002, +0.009] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | S | +0.001 [+0.0005, +0.001] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | H | +0.019 [+0.014, +0.024] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | Hn | -0.001 [-0.003, +0.0005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.006 [+0.004, +0.008] | rnd > ref | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.026 [-0.036, -0.017] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.019 [-0.027, -0.012] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.009 [-0.013, -0.006] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.014 [-0.018, -0.010] | rnd:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.004 [+0.001, +0.006] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [+0.0003, +0.001] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.013 [+0.008, +0.018] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.002 [-0.004, -0.001] | rnd:M1 < ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.002, +0.005] | rnd:M1 > ref:M1 | 115008 | 120 | 5 |
| wend - ref | S6 | -0.002 [-0.004, -0.0001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | S | +0.001 [+0.0003, +0.001] | wend > ref | 28752 | 30 | 5 |
| wend - ref | H | +0.002 [+0.001, +0.002] | wend > ref | 28752 | 30 | 5 |
| wend - ref | Hn | +0.005 [+0.002, +0.008] | wend > ref | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | wend > ref | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.003 [-0.004, -0.001] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.0001 [-0.0003, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.00002 [-0.0004, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.003 [+0.0004, +0.007] | wend:M1 > ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0003 [-0.0003, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |

### theta_err, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.081 [-0.112, -0.051] | hall < flat | 6300 | 30 | 5 |
| hall - flat | S | -0.006 [-0.012, +0.0002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | H | -0.060 [-0.080, -0.040] | hall < flat | 6300 | 30 | 5 |
| hall - flat | Hn | -0.020 [-0.022, -0.017] | hall < flat | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.042 [-0.054, -0.029] | hall < flat | 25200 | 120 | 5 |
| hall - ref | S6 | +0.011 [+0.009, +0.013] | hall > ref | 6300 | 30 | 5 |
| hall - ref | S | +0.001 [+0.001, +0.002] | hall > ref | 6300 | 30 | 5 |
| hall - ref | H | +0.034 [+0.028, +0.041] | hall > ref | 6300 | 30 | 5 |
| hall - ref | Hn | +0.004 [+0.001, +0.007] | hall > ref | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.013 [+0.011, +0.014] | hall > ref | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.056 [-0.078, -0.035] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.005 [-0.011, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.048 [-0.063, -0.034] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.016 [-0.020, -0.012] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.031 [-0.040, -0.023] | hall:M1 < flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.008 [+0.006, +0.009] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.001 [+0.0005, +0.002] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.024 [+0.016, +0.033] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.003 [+0.001, +0.005] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.009 [+0.007, +0.011] | hall:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.004 [-0.004, +0.012] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.005 [+0.002, +0.008] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.009 [+0.007, +0.011] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.005 [+0.002, +0.008] | oracle-dl-top1:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.0005, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.0001 [+0.00005, +0.0002] | oracle-dl:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.0004 [-0.005, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0005 [-0.001, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th - ref | S6 | -0.006 [-0.008, -0.003] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.002, -0.001] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | H | -0.010 [-0.012, -0.009] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | Hn | -0.007 [-0.009, -0.004] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | oracle-th < ref | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.006 [-0.008, -0.003] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.002, -0.001] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | -0.010 [-0.012, -0.009] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.007 [-0.009, -0.004] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | oracle-th+dl < ref | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.004, -0.0003] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.001] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.006 [-0.009, -0.002] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.007 [-0.011, -0.003] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | oracle-th+dl:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.003 [-0.006, -0.001] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.0004] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.009 [-0.011, -0.008] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.009 [-0.012, -0.006] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | oracle-th-top1 < ref | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.001, -0.0002] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.005 [-0.007, -0.004] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.010 [-0.016, -0.005] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.004 [-0.006, -0.003] | oracle-th-top1:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.003 [-0.004, -0.002] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.001 [-0.001, -0.001] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.006 [-0.008, -0.004] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.009 [-0.012, -0.006] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.004] | oracle-th:M1 < ref:M1 | 25200 | 120 | 5 |
| ref - PS | S6 | -0.093 [-0.146, -0.039] | ref < PS | 6300 | 30 | 5 |
| ref - PS | S | -0.010 [-0.035, +0.015] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - PS | H | -0.086 [-0.107, -0.066] | ref < PS | 6300 | 30 | 5 |
| ref - PS | Hn | -0.072 [-0.090, -0.055] | ref < PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.065 [-0.088, -0.043] | ref < PS | 25200 | 120 | 5 |
| ref - flat | S6 | -0.092 [-0.124, -0.061] | ref < flat | 6300 | 30 | 5 |
| ref - flat | S | -0.008 [-0.014, -0.001] | ref < flat | 6300 | 30 | 5 |
| ref - flat | H | -0.094 [-0.115, -0.073] | ref < flat | 6300 | 30 | 5 |
| ref - flat | Hn | -0.024 [-0.026, -0.022] | ref < flat | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.054 [-0.068, -0.041] | ref < flat | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | -0.069 [-0.102, -0.036] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | S | -0.010 [-0.032, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | H | -0.068 [-0.086, -0.051] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | -0.052 [-0.062, -0.042] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.050 [-0.067, -0.033] | ref:M1 < PS | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.064 [-0.087, -0.042] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.006 [-0.012, -0.0003] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.073 [-0.090, -0.056] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.019 [-0.024, -0.014] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.040 [-0.051, -0.030] | ref:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | -0.079 [-0.110, -0.049] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.005 [-0.012, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - flat | H | -0.054 [-0.075, -0.033] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | Hn | -0.023 [-0.028, -0.019] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.040 [-0.054, -0.026] | rnd < flat | 25200 | 120 | 5 |
| rnd - ref | S6 | +0.013 [+0.008, +0.017] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | S | +0.003 [+0.001, +0.004] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | H | +0.040 [+0.034, +0.047] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | Hn | +0.0003 [-0.003, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.014 [+0.011, +0.017] | rnd > ref | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.056 [-0.078, -0.034] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.004 [-0.010, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.045 [-0.060, -0.029] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.021 [-0.028, -0.013] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.031 [-0.042, -0.021] | rnd:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.008 [+0.006, +0.010] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.002 [+0.001, +0.003] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.028 [+0.020, +0.036] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.009 [+0.007, +0.011] | rnd:M1 > ref:M1 | 25200 | 120 | 5 |
| wend - ref | S6 | -0.005 [-0.011, +0.0001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | S | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | H | +0.001 [+0.0002, +0.002] | wend > ref | 6300 | 30 | 5 |
| wend - ref | Hn | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.005 [-0.009, -0.001] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0003 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.0004 [-0.001, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.002 [-0.003, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |

### theta_err, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.019 [-0.028, -0.010] | hall < flat | 3678 | 30 | 5 |
| hall - flat | S | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | H | -0.010 [-0.018, -0.002] | hall < flat | 3678 | 30 | 5 |
| hall - flat | Hn | -0.006 [-0.011, -0.001] | hall < flat | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.009 [-0.013, -0.005] | hall < flat | 14712 | 120 | 5 |
| hall - ref | S6 | +0.002 [+0.001, +0.003] | hall > ref | 3678 | 30 | 5 |
| hall - ref | S | -0.001 [-0.001, -0.0001] | hall < ref | 3678 | 30 | 5 |
| hall - ref | H | +0.005 [+0.002, +0.008] | hall > ref | 3678 | 30 | 5 |
| hall - ref | Hn | -0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | hall > ref | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.009 [-0.015, -0.004] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.008 [-0.014, -0.001] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.004 [-0.006, -0.002] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.008, -0.003] | hall:M1 < flat:M1 | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.00003 [-0.0002, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.002 [-0.0003, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0002, +0.001] | hall:M1 > ref:M1 | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.0002 [-0.001, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.001 [+0.0002, +0.002] | oracle-dl-top1:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.00000 [-0.0001, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.001, +0.0003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th - ref | S6 | -0.001 [-0.002, -0.0003] | oracle-th < ref | 3678 | 30 | 5 |
| oracle-th - ref | S | -0.0005 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | -0.004 [-0.006, -0.003] | oracle-th < ref | 3678 | 30 | 5 |
| oracle-th - ref | Hn | -0.004 [-0.008, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.001] | oracle-th < ref | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.001 [-0.002, -0.0003] | oracle-th+dl < ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0005 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | -0.004 [-0.006, -0.003] | oracle-th+dl < ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.004 [-0.008, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.001] | oracle-th+dl < ref | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0001 [-0.0004, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.001 [-0.002, +0.00005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.003 [-0.009, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.001, -0.0001] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.004 [-0.006, -0.003] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.003 [-0.009, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.0004] | oracle-th-top1 < ref | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.002, +0.00001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0004 [-0.001, -0.0001] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.001 [-0.002, +0.0005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.002 [-0.007, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.0005 [-0.001, -0.0003] | oracle-th:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0001 [-0.0004, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.002 [-0.007, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| ref - PS | S6 | -0.043 [-0.077, -0.010] | ref < PS | 3678 | 30 | 5 |
| ref - PS | S | -0.001 [-0.004, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | H | -0.016 [-0.021, -0.010] | ref < PS | 3678 | 30 | 5 |
| ref - PS | Hn | -0.020 [-0.035, -0.006] | ref < PS | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.020 [-0.031, -0.009] | ref < PS | 14712 | 120 | 5 |
| ref - flat | S6 | -0.020 [-0.029, -0.011] | ref < flat | 3678 | 30 | 5 |
| ref - flat | S | +0.00001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | H | -0.015 [-0.022, -0.008] | ref < flat | 3678 | 30 | 5 |
| ref - flat | Hn | -0.006 [-0.011, -0.001] | ref < flat | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.010 [-0.014, -0.007] | ref < flat | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | -0.029 [-0.054, -0.004] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | H | -0.012 [-0.017, -0.006] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | -0.015 [-0.028, -0.002] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.014 [-0.023, -0.005] | ref:M1 < PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.010 [-0.016, -0.004] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.010 [-0.016, -0.003] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.003 [-0.006, -0.0004] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.006 [-0.009, -0.003] | ref:M1 < flat:M1 | 14712 | 120 | 5 |
| rnd - flat | S6 | -0.015 [-0.026, -0.004] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | S | +0.0004 [-0.002, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | H | -0.006 [-0.015, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | Hn | -0.006 [-0.011, -0.001] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.007 [-0.011, -0.002] | rnd < flat | 14712 | 120 | 5 |
| rnd - ref | S6 | +0.005 [+0.002, +0.008] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | S | +0.0004 [-0.0002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | H | +0.009 [+0.004, +0.013] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | Hn | -0.0003 [-0.006, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.003 [+0.002, +0.005] | rnd > ref | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.008 [-0.015, -0.002] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.007 [-0.012, -0.001] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.003 [-0.007, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.008, -0.002] | rnd:M1 < flat:M1 | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.002 [+0.0002, +0.003] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0002 [-0.00005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.003 [+0.0001, +0.006] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.0001 [-0.004, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.00004, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| wend - ref | S6 | +0.005 [+0.002, +0.008] | wend > ref | 3678 | 30 | 5 |
| wend - ref | S | +0.006 [+0.005, +0.007] | wend > ref | 3678 | 30 | 5 |
| wend - ref | H | +0.005 [+0.002, +0.007] | wend > ref | 3678 | 30 | 5 |
| wend - ref | Hn | +0.005 [+0.0002, +0.010] | wend > ref | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.005 [+0.004, +0.006] | wend > ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.002 [+0.00001, +0.004] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.001 [+0.001, +0.001] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.001 [+0.001, +0.002] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.003 [-0.0004, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [+0.001, +0.003] | wend:M1 > ref:M1 | 14712 | 120 | 5 |

### th_cov90, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - flat | S | -0.001 [-0.002, +0.00003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - flat | H | -0.005 [-0.008, -0.001] | hall < flat | 32820 | 30 | 5 |
| hall - flat | Hn | +0.002 [-0.002, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 131280 | 120 | 5 |
| hall - ref | S6 | +0.0003 [-0.002, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - ref | S | +0.0004 [-0.0003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - ref | H | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - ref | Hn | +0.002 [-0.002, +0.005] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 131280 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.003 [+0.001, +0.006] | hall:M1 > flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.002, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.001 [+0.0002, +0.001] | hall:M1 > flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.001 [-0.001, +0.004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.00000, +0.003] | hall:M1 > flat:M1 | 131280 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.0001 [-0.001, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.00003 [-0.0005, +0.0004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.00000 [-0.0004, +0.0004] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.004 [-0.011, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.005 [-0.006, -0.004] | oracle-dl-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.0001] | oracle-dl-top1:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.0002 [-0.0003, -0.0001] | oracle-dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0002 [-0.0002, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.002 [-0.003, -0.001] | oracle-dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0001] | oracle-dl:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-th - ref | S6 | +0.003 [+0.001, +0.005] | oracle-th > ref | 32820 | 30 | 5 |
| oracle-th - ref | S | +0.0003 [-0.0001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th - ref | H | +0.002 [+0.0002, +0.004] | oracle-th > ref | 32820 | 30 | 5 |
| oracle-th - ref | Hn | +0.003 [-0.001, +0.008] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.002 [+0.0004, +0.004] | oracle-th > ref | 131280 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.003 [+0.001, +0.005] | oracle-th+dl > ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | S | +0.0003 [-0.0001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl - ref | H | +0.002 [+0.0002, +0.004] | oracle-th+dl > ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.003 [-0.001, +0.008] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.002 [+0.0004, +0.004] | oracle-th+dl > ref | 131280 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | +0.00000 [-0.0002, +0.0002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.001 [-0.0001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.0003] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.009 [-0.016, -0.001] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.002 [-0.005, +0.0003] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.00004 [-0.0005, +0.0004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [-0.0001, +0.005] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [-0.0005, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.003 [+0.002, +0.004] | oracle-th:M1 > ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.002] | oracle-th:M1 > ref:M1 | 131280 | 120 | 5 |
| ref - PS | S6 | +0.039 [+0.014, +0.063] | ref > PS | 32820 | 30 | 5 |
| ref - PS | S | -0.001 [-0.014, +0.012] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref - PS | H | +0.005 [-0.001, +0.010] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref - PS | Hn | -0.024 [-0.028, -0.020] | ref < PS | 32820 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.005 [-0.006, +0.015] | too wide (CI contains 0) | 131280 | 120 | 5 |
| ref - flat | S6 | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref - flat | S | -0.001 [-0.002, -0.001] | ref < flat | 32820 | 30 | 5 |
| ref - flat | H | -0.003 [-0.004, -0.002] | ref < flat | 32820 | 30 | 5 |
| ref - flat | Hn | +0.001 [-0.005, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 131280 | 120 | 5 |
| ref:M1 - PS | S6 | +0.039 [+0.025, +0.054] | ref:M1 > PS | 32820 | 30 | 5 |
| ref:M1 - PS | S | +0.002 [-0.010, +0.015] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref:M1 - PS | H | +0.009 [+0.005, +0.012] | ref:M1 > PS | 32820 | 30 | 5 |
| ref:M1 - PS | Hn | +0.018 [+0.014, +0.022] | ref:M1 > PS | 32820 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.017 [+0.010, +0.024] | ref:M1 > PS | 131280 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.003 [+0.001, +0.005] | ref:M1 > flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.001 [-0.002, +0.005] | too wide (CI contains 0) | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.00002, +0.003] | too wide (CI contains 0) | 131280 | 120 | 5 |
| rnd - flat | S6 | -0.005 [-0.011, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd - flat | S | -0.003 [-0.005, -0.002] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | H | -0.017 [-0.022, -0.012] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | Hn | -0.006 [-0.012, +0.0004] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.008 [-0.011, -0.004] | rnd < flat | 131280 | 120 | 5 |
| rnd - ref | S6 | -0.006 [-0.009, -0.003] | rnd < ref | 32820 | 30 | 5 |
| rnd - ref | S | -0.002 [-0.003, -0.001] | rnd < ref | 32820 | 30 | 5 |
| rnd - ref | H | -0.014 [-0.020, -0.009] | rnd < ref | 32820 | 30 | 5 |
| rnd - ref | Hn | -0.006 [-0.009, -0.004] | rnd < ref | 32820 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.007 [-0.009, -0.005] | rnd < ref | 131280 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.002 [-0.001, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | S | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.002 [-0.003, -0.001] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.002 [-0.0001, +0.005] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 131280 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.003 [-0.005, -0.001] | rnd:M1 < ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.001 [-0.0004, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0003] | too wide (CI contains 0) | 131280 | 120 | 5 |
| wend - ref | S6 | -0.006 [-0.007, -0.004] | wend < ref | 32820 | 30 | 5 |
| wend - ref | S | -0.008 [-0.011, -0.005] | wend < ref | 32820 | 30 | 5 |
| wend - ref | H | -0.006 [-0.010, -0.003] | wend < ref | 32820 | 30 | 5 |
| wend - ref | Hn | -0.004 [-0.010, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.006 [-0.008, -0.003] | wend < ref | 131280 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.002, -0.0001] | wend:M1 < ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.003, +0.0005] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.001 [-0.005, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 131280 | 120 | 5 |

### th_cov90, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.003 [-0.001, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | H | -0.004 [-0.008, -0.0004] | hall < flat | 28752 | 30 | 5 |
| hall - flat | Hn | +0.003 [+0.0002, +0.007] | hall > flat | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | +0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| hall - ref | S6 | -0.00001 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | S | -0.0002 [-0.001, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | H | -0.003 [-0.007, +0.0003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | Hn | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.004 [+0.002, +0.006] | hall:M1 > flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.001 [+0.0003, +0.002] | hall:M1 > flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [+0.0003, +0.003] | hall:M1 > flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.00002 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.0001 [-0.001, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.0003, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.005 [-0.012, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.0001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.006 [-0.007, -0.004] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.0001] | oracle-dl-top1:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.00004 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.0002 [-0.0003, -0.0001] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0003 [+0.0001, +0.0005] | oracle-dl:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.003 [-0.004, -0.001] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0001] | oracle-dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th - ref | S6 | +0.003 [+0.001, +0.006] | oracle-th > ref | 28752 | 30 | 5 |
| oracle-th - ref | S | +0.0001 [-0.0003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | H | +0.001 [-0.0005, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | Hn | +0.004 [-0.0004, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.002 [+0.0004, +0.004] | oracle-th > ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.003 [+0.001, +0.006] | oracle-th+dl > ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | +0.0001 [-0.0003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | +0.001 [-0.0005, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.004 [-0.0004, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.002 [+0.0004, +0.004] | oracle-th+dl > ref | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0001 [-0.0003, +0.0001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.001 [-0.0001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.0003, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.0004] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.0003 [-0.003, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.009 [-0.016, -0.002] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.00002] | oracle-th-top1 < ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.00004 [-0.001, +0.0005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [-0.0003, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.002 [-0.0005, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.003 [+0.002, +0.005] | oracle-th:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0004, +0.002] | oracle-th:M1 > ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | +0.043 [+0.015, +0.072] | ref > PS | 28752 | 30 | 5 |
| ref - PS | S | +0.00004 [-0.014, +0.014] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - PS | H | +0.008 [+0.003, +0.013] | ref > PS | 28752 | 30 | 5 |
| ref - PS | Hn | -0.024 [-0.027, -0.021] | ref < PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.007 [-0.005, +0.019] | too wide (CI contains 0) | 115008 | 120 | 5 |
| ref - flat | S6 | +0.003 [+0.0003, +0.005] | ref > flat | 28752 | 30 | 5 |
| ref - flat | S | -0.001 [-0.001, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | H | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | Hn | +0.001 [-0.004, +0.007] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | +0.043 [+0.026, +0.060] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | +0.003 [-0.011, +0.017] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - PS | H | +0.009 [+0.005, +0.014] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | +0.020 [+0.016, +0.023] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.019 [+0.010, +0.027] | ref:M1 > PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.004 [+0.002, +0.006] | ref:M1 > flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.001 [-0.002, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.003] | ref:M1 > flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | -0.003 [-0.008, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | S | -0.003 [-0.004, -0.001] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | H | -0.016 [-0.021, -0.010] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | Hn | -0.004 [-0.011, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.006 [-0.010, -0.003] | rnd < flat | 115008 | 120 | 5 |
| rnd - ref | S6 | -0.006 [-0.009, -0.002] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | S | -0.002 [-0.004, -0.001] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | H | -0.015 [-0.020, -0.009] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | Hn | -0.006 [-0.008, -0.003] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.007 [-0.009, -0.004] | rnd < ref | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.003 [-0.001, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.002 [-0.004, -0.001] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.003 [+0.0004, +0.006] | rnd:M1 > flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.003 [-0.005, -0.001] | rnd:M1 < ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.002 [-0.0004, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 115008 | 120 | 5 |
| wend - ref | S6 | -0.002 [-0.002, -0.002] | wend < ref | 28752 | 30 | 5 |
| wend - ref | S | -0.002 [-0.004, -0.001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | H | -0.004 [-0.006, -0.001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | Hn | -0.002 [-0.010, +0.007] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.001] | wend < ref | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.0004 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.002, -0.0001] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.001 [-0.005, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.002, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |

### th_cov90, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.001 [-0.006, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | S | -0.003 [-0.007, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | H | -0.009 [-0.018, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | Hn | +0.008 [-0.004, +0.020] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.001 [-0.005, +0.004] | too wide (CI contains 0) | 25200 | 120 | 5 |
| hall - ref | S6 | +0.002 [-0.005, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | S | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | H | -0.005 [-0.014, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | Hn | +0.004 [-0.002, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.007 [+0.004, +0.010] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.007, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.003 [+0.001, +0.004] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.006 [+0.001, +0.011] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.001, +0.006] | hall:M1 > flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [-0.005, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.0003 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.004 [+0.001, +0.006] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.001 [-0.006, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.002 [-0.007, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.003 [-0.0002, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.003 [-0.001, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.0005 [-0.006, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.002, +0.005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.0001] | oracle-dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.001 [+0.0001, +0.001] | oracle-dl:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.002 [-0.008, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th - ref | S6 | +0.009 [+0.002, +0.017] | oracle-th > ref | 6300 | 30 | 5 |
| oracle-th - ref | S | +0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | H | +0.003 [-0.004, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | Hn | +0.006 [-0.004, +0.017] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.005 [-0.0005, +0.010] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.009 [+0.002, +0.017] | oracle-th+dl > ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | +0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | +0.003 [-0.004, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.006 [-0.004, +0.017] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.005 [-0.0005, +0.010] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.004 [-0.003, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.004, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.002, +0.005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.002 [-0.006, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.004 [-0.006, -0.003] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.001 [-0.009, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.024 [-0.037, -0.011] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.007 [-0.013, -0.001] | oracle-th-top1 < ref | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.004 [-0.004, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.00000 [-0.002, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.00000 [-0.004, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [-0.005, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.003, +0.006] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.005 [-0.002, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [-0.006, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.002, +0.006] | too wide (CI contains 0) | 25200 | 120 | 5 |
| ref - PS | S6 | +0.010 [-0.035, +0.056] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - PS | S | -0.020 [-0.037, -0.002] | ref < PS | 6300 | 30 | 5 |
| ref - PS | H | -0.006 [-0.017, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - PS | Hn | -0.043 [-0.059, -0.027] | ref < PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.015 [-0.034, +0.005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| ref - flat | S6 | -0.001 [-0.005, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | S | -0.002 [-0.006, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | H | -0.003 [-0.009, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | Hn | +0.004 [-0.006, +0.014] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.0004 [-0.004, +0.003] | too wide (CI contains 0) | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | +0.032 [-0.001, +0.065] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | S | -0.007 [-0.024, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | H | +0.001 [-0.008, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | -0.005 [-0.024, +0.014] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.005 [-0.010, +0.021] | too wide (CI contains 0) | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.006 [+0.001, +0.011] | ref:M1 > flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0003 [-0.006, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.001 [-0.005, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.007 [+0.001, +0.012] | ref:M1 > flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.005] | ref:M1 > flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | -0.010 [-0.018, -0.002] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.007 [-0.013, -0.002] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | H | -0.033 [-0.045, -0.022] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | Hn | -0.005 [-0.015, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.014 [-0.020, -0.008] | rnd < flat | 25200 | 120 | 5 |
| rnd - ref | S6 | -0.009 [-0.017, -0.002] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | S | -0.006 [-0.010, -0.001] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | H | -0.030 [-0.041, -0.019] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | Hn | -0.009 [-0.014, -0.004] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.013 [-0.018, -0.009] | rnd < ref | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.005 [-0.001, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | +0.001 [-0.004, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.006 [-0.009, -0.003] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.010 [+0.004, +0.016] | rnd:M1 > flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.0002, +0.005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.001 [-0.007, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.005 [-0.009, -0.0002] | rnd:M1 < ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.003 [-0.002, +0.009] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.003, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend - ref | S6 | +0.0002 [-0.004, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | S | -0.007 [-0.013, -0.0005] | wend < ref | 6300 | 30 | 5 |
| wend - ref | H | -0.003 [-0.010, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | Hn | +0.004 [-0.015, +0.023] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.00000 [-0.007, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.004 [-0.008, +0.0003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.006, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.008 [-0.004, +0.020] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.003, +0.004] | too wide (CI contains 0) | 25200 | 120 | 5 |

### th_cov90, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.010 [-0.024, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | S | -0.003 [-0.006, +0.0005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | H | -0.010 [-0.018, -0.002] | hall < flat | 3678 | 30 | 5 |
| hall - flat | Hn | -0.007 [-0.017, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.008 [-0.011, -0.004] | hall < flat | 14712 | 120 | 5 |
| hall - ref | S6 | +0.003 [-0.002, +0.008] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | S | +0.005 [+0.00003, +0.010] | hall > ref | 3678 | 30 | 5 |
| hall - ref | H | +0.009 [+0.004, +0.015] | hall > ref | 3678 | 30 | 5 |
| hall - ref | Hn | -0.001 [-0.007, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.004 [+0.001, +0.008] | hall > ref | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.0001 [-0.006, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.001 [-0.002, -0.0002] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.003 [-0.008, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.0002] | hall:M1 < flat:M1 | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | -0.001 [-0.001, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.004 [-0.009, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0003 [-0.0005, -0.0001] | oracle-dl-top1:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.00003 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.00001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.00005 [-0.001, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th - ref | S6 | +0.002 [+0.0004, +0.003] | oracle-th > ref | 3678 | 30 | 5 |
| oracle-th - ref | S | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | +0.008 [+0.002, +0.014] | oracle-th > ref | 3678 | 30 | 5 |
| oracle-th - ref | Hn | +0.001 [-0.011, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.002 [+0.0004, +0.003] | oracle-th+dl > ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | +0.008 [+0.002, +0.014] | oracle-th+dl > ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.001 [-0.011, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | +0.001 [-0.0004, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.0003 [-0.0005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.002 [-0.004, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | +0.0005 [-0.003, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.007 [+0.001, +0.013] | oracle-th-top1 > ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.005 [-0.020, +0.011] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.0002 [-0.004, +0.005] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0003 [-0.0005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0005 [-0.001, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.0003 [-0.0005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0003 [-0.0005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [-0.004, +0.008] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| ref - PS | S6 | +0.003 [-0.014, +0.021] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | S | -0.010 [-0.016, -0.005] | ref < PS | 3678 | 30 | 5 |
| ref - PS | H | -0.017 [-0.027, -0.008] | ref < PS | 3678 | 30 | 5 |
| ref - PS | Hn | -0.027 [-0.047, -0.007] | ref < PS | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.013 [-0.020, -0.005] | ref < PS | 14712 | 120 | 5 |
| ref - flat | S6 | -0.013 [-0.023, -0.004] | ref < flat | 3678 | 30 | 5 |
| ref - flat | S | -0.008 [-0.013, -0.002] | ref < flat | 3678 | 30 | 5 |
| ref - flat | H | -0.019 [-0.027, -0.012] | ref < flat | 3678 | 30 | 5 |
| ref - flat | Hn | -0.006 [-0.020, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.012 [-0.015, -0.008] | ref < flat | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | +0.016 [-0.001, +0.034] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | S | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | H | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | +0.009 [-0.004, +0.023] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.006 [+0.0003, +0.012] | ref:M1 > PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.001 [-0.006, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.0004 [-0.002, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd - flat | S6 | -0.021 [-0.032, -0.010] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | S | -0.010 [-0.015, -0.006] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | H | -0.031 [-0.046, -0.016] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | Hn | -0.017 [-0.022, -0.012] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.020 [-0.025, -0.015] | rnd < flat | 14712 | 120 | 5 |
| rnd - ref | S6 | -0.008 [-0.014, -0.001] | rnd < ref | 3678 | 30 | 5 |
| rnd - ref | S | -0.002 [-0.006, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | H | -0.012 [-0.023, -0.001] | rnd < ref | 3678 | 30 | 5 |
| rnd - ref | Hn | -0.011 [-0.022, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.008 [-0.011, -0.005] | rnd < ref | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.001 [-0.007, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.002 [-0.006, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.001 [-0.007, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.002 [-0.007, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| wend - ref | S6 | -0.036 [-0.050, -0.022] | wend < ref | 3678 | 30 | 5 |
| wend - ref | S | -0.052 [-0.074, -0.030] | wend < ref | 3678 | 30 | 5 |
| wend - ref | H | -0.027 [-0.047, -0.007] | wend < ref | 3678 | 30 | 5 |
| wend - ref | Hn | -0.019 [-0.031, -0.007] | wend < ref | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.034 [-0.048, -0.019] | wend < ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.010 [-0.019, -0.0004] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.003 [-0.007, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.007 [-0.014, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.004 [-0.011, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.006 [-0.009, -0.003] | wend:M1 < ref:M1 | 14712 | 120 | 5 |

### th_w90, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.146 [-0.185, -0.106] | hall < flat | 32820 | 30 | 5 |
| hall - flat | S | -0.014 [-0.022, -0.007] | hall < flat | 32820 | 30 | 5 |
| hall - flat | H | -0.223 [-0.258, -0.188] | hall < flat | 32820 | 30 | 5 |
| hall - flat | Hn | -0.026 [-0.032, -0.021] | hall < flat | 32820 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.102 [-0.122, -0.083] | hall < flat | 131280 | 120 | 5 |
| hall - ref | S6 | +0.022 [+0.018, +0.026] | hall > ref | 32820 | 30 | 5 |
| hall - ref | S | +0.004 [+0.003, +0.006] | hall > ref | 32820 | 30 | 5 |
| hall - ref | H | +0.044 [+0.032, +0.057] | hall > ref | 32820 | 30 | 5 |
| hall - ref | Hn | +0.011 [+0.005, +0.016] | hall > ref | 32820 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.020 [+0.016, +0.024] | hall > ref | 131280 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.091 [-0.117, -0.066] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.010 [-0.015, -0.004] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.116 [-0.133, -0.098] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.019 [-0.028, -0.010] | hall:M1 < flat:M1 | 32820 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.059 [-0.071, -0.047] | hall:M1 < flat:M1 | 131280 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.014 [+0.011, +0.016] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.003 [+0.002, +0.004] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.020 [+0.014, +0.025] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.005 [+0.001, +0.008] | hall:M1 > ref:M1 | 32820 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.010 [+0.008, +0.013] | hall:M1 > ref:M1 | 131280 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 32820 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 131280 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.006 [-0.003, +0.016] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.011 [+0.005, +0.018] | oracle-dl-top1:M1 > ref:M1 | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.007 [+0.005, +0.008] | oracle-dl-top1:M1 > ref:M1 | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.003 [-0.0003, +0.006] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.007 [+0.003, +0.011] | oracle-dl-top1:M1 > ref:M1 | 131280 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.008 [-0.013, -0.004] | oracle-dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.002 [-0.007, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.001] | oracle-dl:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-th - ref | S6 | -0.003 [-0.004, -0.002] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | H | -0.013 [-0.016, -0.011] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | Hn | -0.005 [-0.008, -0.002] | oracle-th < ref | 32820 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.004] | oracle-th < ref | 131280 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.003 [-0.004, -0.002] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | H | -0.013 [-0.016, -0.011] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.005 [-0.008, -0.002] | oracle-th+dl < ref | 32820 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.004] | oracle-th+dl < ref | 131280 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, -0.0003] | oracle-th+dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.013 [-0.016, -0.010] | oracle-th+dl:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.003 [-0.007, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.003] | oracle-th+dl:M1 < ref:M1 | 131280 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.007 [-0.014, +0.0001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.001] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.015 [-0.019, -0.012] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.009 [-0.012, -0.005] | oracle-th-top1 < ref | 32820 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.008 [-0.011, -0.005] | oracle-th-top1 < ref | 131280 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.001, -0.0004] | oracle-th-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.005 [-0.007, -0.002] | oracle-th-top1:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.001 [-0.004, +0.003] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.004, +0.0001] | too wide (CI contains 0) | 131280 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.002, -0.0002] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0003 [-0.0005, -0.0001] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.005 [-0.006, -0.003] | oracle-th:M1 < ref:M1 | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 32820 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | oracle-th:M1 < ref:M1 | 131280 | 120 | 5 |
| ref - PS | S6 | -0.110 [-0.131, -0.089] | ref < PS | 32820 | 30 | 5 |
| ref - PS | S | -0.177 [-0.181, -0.173] | ref < PS | 32820 | 30 | 5 |
| ref - PS | H | -0.273 [-0.284, -0.262] | ref < PS | 32820 | 30 | 5 |
| ref - PS | Hn | -0.099 [-0.111, -0.086] | ref < PS | 32820 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.165 [-0.173, -0.157] | ref < PS | 131280 | 120 | 5 |
| ref - flat | S6 | -0.168 [-0.210, -0.125] | ref < flat | 32820 | 30 | 5 |
| ref - flat | S | -0.019 [-0.026, -0.011] | ref < flat | 32820 | 30 | 5 |
| ref - flat | H | -0.267 [-0.305, -0.230] | ref < flat | 32820 | 30 | 5 |
| ref - flat | Hn | -0.037 [-0.043, -0.031] | ref < flat | 32820 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.123 [-0.143, -0.102] | ref < flat | 131280 | 120 | 5 |
| ref:M1 - PS | S6 | -0.031 [-0.059, -0.004] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | S | -0.114 [-0.124, -0.104] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | H | -0.127 [-0.133, -0.122] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | Hn | -0.019 [-0.033, -0.004] | ref:M1 < PS | 32820 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.073 [-0.084, -0.062] | ref:M1 < PS | 131280 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.105 [-0.132, -0.078] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.013 [-0.018, -0.007] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.135 [-0.155, -0.116] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.024 [-0.034, -0.014] | ref:M1 < flat:M1 | 32820 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.069 [-0.082, -0.057] | ref:M1 < flat:M1 | 131280 | 120 | 5 |
| rnd - flat | S6 | -0.146 [-0.185, -0.106] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | S | -0.014 [-0.022, -0.007] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | H | -0.229 [-0.263, -0.194] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | Hn | -0.031 [-0.039, -0.023] | rnd < flat | 32820 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.105 [-0.125, -0.085] | rnd < flat | 131280 | 120 | 5 |
| rnd - ref | S6 | +0.022 [+0.017, +0.027] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | S | +0.004 [+0.003, +0.006] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | H | +0.039 [+0.027, +0.050] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | Hn | +0.006 [+0.003, +0.009] | rnd > ref | 32820 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.018 [+0.014, +0.021] | rnd > ref | 131280 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.091 [-0.117, -0.065] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.009 [-0.015, -0.004] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.115 [-0.132, -0.099] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.018 [-0.028, -0.007] | rnd:M1 < flat:M1 | 32820 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.058 [-0.070, -0.047] | rnd:M1 < flat:M1 | 131280 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.014 [+0.012, +0.016] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.003 [+0.002, +0.005] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.020 [+0.014, +0.026] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.006 [+0.004, +0.007] | rnd:M1 > ref:M1 | 32820 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.011 [+0.009, +0.013] | rnd:M1 > ref:M1 | 131280 | 120 | 5 |
| wend - ref | S6 | -0.015 [-0.021, -0.008] | wend < ref | 32820 | 30 | 5 |
| wend - ref | S | -0.011 [-0.012, -0.010] | wend < ref | 32820 | 30 | 5 |
| wend - ref | H | -0.020 [-0.023, -0.017] | wend < ref | 32820 | 30 | 5 |
| wend - ref | Hn | -0.007 [-0.015, -0.0001] | wend < ref | 32820 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.013 [-0.014, -0.013] | wend < ref | 131280 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.010 [-0.016, -0.004] | wend:M1 < ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.008 [-0.009, -0.007] | wend:M1 < ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.012 [-0.014, -0.009] | wend:M1 < ref:M1 | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.002 [-0.004, +0.008] | too wide (CI contains 0) | 32820 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.007 [-0.009, -0.005] | wend:M1 < ref:M1 | 131280 | 120 | 5 |

### th_w90, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.154 [-0.195, -0.113] | hall < flat | 28752 | 30 | 5 |
| hall - flat | S | -0.015 [-0.023, -0.007] | hall < flat | 28752 | 30 | 5 |
| hall - flat | H | -0.235 [-0.276, -0.194] | hall < flat | 28752 | 30 | 5 |
| hall - flat | Hn | -0.027 [-0.034, -0.020] | hall < flat | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.108 [-0.129, -0.086] | hall < flat | 115008 | 120 | 5 |
| hall - ref | S6 | +0.023 [+0.018, +0.028] | hall > ref | 28752 | 30 | 5 |
| hall - ref | S | +0.004 [+0.003, +0.006] | hall > ref | 28752 | 30 | 5 |
| hall - ref | H | +0.047 [+0.033, +0.061] | hall > ref | 28752 | 30 | 5 |
| hall - ref | Hn | +0.012 [+0.006, +0.017] | hall > ref | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.022 [+0.016, +0.027] | hall > ref | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.099 [-0.125, -0.072] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.010 [-0.016, -0.005] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.127 [-0.148, -0.106] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.020 [-0.030, -0.010] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.064 [-0.077, -0.051] | hall:M1 < flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.015 [+0.012, +0.018] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.003 [+0.002, +0.004] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.022 [+0.015, +0.028] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.005 [+0.001, +0.009] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.011 [+0.009, +0.014] | hall:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.007 [-0.003, +0.018] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.013 [+0.006, +0.020] | oracle-dl-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.008 [+0.006, +0.010] | oracle-dl-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.004 [+0.0003, +0.008] | oracle-dl-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.008 [+0.004, +0.013] | oracle-dl-top1:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.009 [-0.014, -0.004] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.002 [-0.007, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.006, -0.0004] | oracle-dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th - ref | S6 | -0.003 [-0.004, -0.002] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | H | -0.014 [-0.017, -0.012] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | Hn | -0.006 [-0.008, -0.003] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.004] | oracle-th < ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.003 [-0.004, -0.002] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | -0.014 [-0.017, -0.012] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.006 [-0.008, -0.003] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.004] | oracle-th+dl < ref | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, -0.0004] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.014 [-0.018, -0.010] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.003 [-0.007, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.003] | oracle-th+dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.007 [-0.015, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.001] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.016 [-0.020, -0.013] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.010 [-0.014, -0.006] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.009 [-0.012, -0.005] | oracle-th-top1 < ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.001, -0.0004] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.005 [-0.008, -0.002] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.001 [-0.006, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.005, +0.0003] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.002, -0.0003] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0003 [-0.001, -0.0001] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.005 [-0.007, -0.003] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.001 [-0.005, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.0004] | oracle-th:M1 < ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | -0.116 [-0.138, -0.095] | ref < PS | 28752 | 30 | 5 |
| ref - PS | S | -0.188 [-0.192, -0.184] | ref < PS | 28752 | 30 | 5 |
| ref - PS | H | -0.287 [-0.301, -0.273] | ref < PS | 28752 | 30 | 5 |
| ref - PS | Hn | -0.106 [-0.119, -0.094] | ref < PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.174 [-0.184, -0.165] | ref < PS | 115008 | 120 | 5 |
| ref - flat | S6 | -0.177 [-0.222, -0.132] | ref < flat | 28752 | 30 | 5 |
| ref - flat | S | -0.019 [-0.027, -0.012] | ref < flat | 28752 | 30 | 5 |
| ref - flat | H | -0.282 [-0.327, -0.238] | ref < flat | 28752 | 30 | 5 |
| ref - flat | Hn | -0.038 [-0.046, -0.031] | ref < flat | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.129 [-0.153, -0.106] | ref < flat | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | -0.035 [-0.065, -0.005] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | -0.126 [-0.136, -0.115] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | H | -0.140 [-0.146, -0.133] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | -0.022 [-0.037, -0.007] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.080 [-0.092, -0.069] | ref:M1 < PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.114 [-0.143, -0.085] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.014 [-0.019, -0.008] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.149 [-0.172, -0.125] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.025 [-0.037, -0.014] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.075 [-0.090, -0.061] | ref:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | -0.154 [-0.195, -0.113] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | S | -0.015 [-0.023, -0.008] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | H | -0.240 [-0.282, -0.199] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | Hn | -0.032 [-0.042, -0.023] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.110 [-0.133, -0.088] | rnd < flat | 115008 | 120 | 5 |
| rnd - ref | S6 | +0.023 [+0.017, +0.029] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | S | +0.004 [+0.003, +0.006] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | H | +0.042 [+0.030, +0.054] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | Hn | +0.006 [+0.003, +0.009] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.019 [+0.015, +0.023] | rnd > ref | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.098 [-0.125, -0.071] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.010 [-0.015, -0.005] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.127 [-0.147, -0.107] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.020 [-0.031, -0.008] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.064 [-0.077, -0.051] | rnd:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.016 [+0.013, +0.018] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.004 [+0.003, +0.005] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.022 [+0.015, +0.028] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.006 [+0.004, +0.008] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.012 [+0.010, +0.014] | rnd:M1 > ref:M1 | 115008 | 120 | 5 |
| wend - ref | S6 | -0.015 [-0.023, -0.008] | wend < ref | 28752 | 30 | 5 |
| wend - ref | S | -0.012 [-0.012, -0.011] | wend < ref | 28752 | 30 | 5 |
| wend - ref | H | -0.022 [-0.025, -0.018] | wend < ref | 28752 | 30 | 5 |
| wend - ref | Hn | -0.007 [-0.015, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.014 [-0.015, -0.013] | wend < ref | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.011 [-0.018, -0.004] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.009 [-0.010, -0.008] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.013 [-0.016, -0.010] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.003 [-0.004, +0.010] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.007 [-0.010, -0.005] | wend:M1 < ref:M1 | 115008 | 120 | 5 |

### th_w90, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.349 [-0.430, -0.268] | hall < flat | 6300 | 30 | 5 |
| hall - flat | S | -0.047 [-0.074, -0.020] | hall < flat | 6300 | 30 | 5 |
| hall - flat | H | -0.522 [-0.552, -0.492] | hall < flat | 6300 | 30 | 5 |
| hall - flat | Hn | -0.066 [-0.081, -0.050] | hall < flat | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.246 [-0.277, -0.215] | hall < flat | 25200 | 120 | 5 |
| hall - ref | S6 | +0.054 [+0.041, +0.067] | hall > ref | 6300 | 30 | 5 |
| hall - ref | S | +0.013 [+0.008, +0.019] | hall > ref | 6300 | 30 | 5 |
| hall - ref | H | +0.111 [+0.078, +0.145] | hall > ref | 6300 | 30 | 5 |
| hall - ref | Hn | +0.029 [+0.021, +0.037] | hall > ref | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.052 [+0.040, +0.064] | hall > ref | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.237 [-0.285, -0.189] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.033 [-0.056, -0.010] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.297 [-0.314, -0.280] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.050 [-0.065, -0.034] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.154 [-0.173, -0.135] | hall:M1 < flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.036 [+0.029, +0.043] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.011 [+0.007, +0.014] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.047 [+0.032, +0.062] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.013 [+0.007, +0.019] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.027 [+0.021, +0.032] | hall:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.011 [+0.002, +0.020] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.015 [+0.013, +0.017] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.025 [+0.011, +0.039] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.002 [-0.007, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.013 [+0.009, +0.017] | oracle-dl-top1:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.00002 [-0.0005, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.006 [-0.016, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.0003 [-0.010, +0.009] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.0005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th - ref | S6 | -0.006 [-0.009, -0.003] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.002, -0.0004] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | H | -0.031 [-0.039, -0.024] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | Hn | -0.012 [-0.023, -0.001] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.013 [-0.018, -0.008] | oracle-th < ref | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.006 [-0.009, -0.003] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.002, -0.0004] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | -0.031 [-0.039, -0.024] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.012 [-0.023, -0.001] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.013 [-0.018, -0.008] | oracle-th+dl < ref | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.001 [-0.006, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.015 [-0.023, -0.008] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.001 [-0.011, +0.009] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.002] | oracle-th+dl:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.014 [-0.025, -0.003] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.003 [-0.005, -0.001] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.029 [-0.037, -0.022] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.024 [-0.040, -0.008] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.018 [-0.026, -0.009] | oracle-th-top1 < ref | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.002 [-0.008, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.002 [-0.004, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.005 [-0.010, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.006 [-0.022, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.004 [-0.009, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.009 [-0.013, -0.005] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.002 [-0.014, +0.009] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.008, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| ref - PS | S6 | -0.122 [-0.158, -0.085] | ref < PS | 6300 | 30 | 5 |
| ref - PS | S | -0.189 [-0.191, -0.187] | ref < PS | 6300 | 30 | 5 |
| ref - PS | H | -0.582 [-0.616, -0.549] | ref < PS | 6300 | 30 | 5 |
| ref - PS | Hn | -0.102 [-0.124, -0.079] | ref < PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.249 [-0.269, -0.228] | ref < PS | 25200 | 120 | 5 |
| ref - flat | S6 | -0.403 [-0.494, -0.312] | ref < flat | 6300 | 30 | 5 |
| ref - flat | S | -0.060 [-0.087, -0.033] | ref < flat | 6300 | 30 | 5 |
| ref - flat | H | -0.633 [-0.669, -0.598] | ref < flat | 6300 | 30 | 5 |
| ref - flat | Hn | -0.094 [-0.115, -0.074] | ref < flat | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.298 [-0.335, -0.261] | ref < flat | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | -0.024 [-0.063, +0.016] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | S | -0.140 [-0.146, -0.135] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | H | -0.290 [-0.325, -0.255] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | -0.024 [-0.057, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.120 [-0.142, -0.097] | ref:M1 < PS | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.273 [-0.326, -0.220] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.044 [-0.066, -0.021] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.344 [-0.367, -0.321] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.063 [-0.083, -0.042] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.181 [-0.202, -0.160] | ref:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | -0.350 [-0.431, -0.268] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.047 [-0.073, -0.020] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | H | -0.533 [-0.559, -0.507] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | Hn | -0.076 [-0.101, -0.050] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.251 [-0.286, -0.217] | rnd < flat | 25200 | 120 | 5 |
| rnd - ref | S6 | +0.053 [+0.041, +0.066] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | S | +0.013 [+0.007, +0.019] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | H | +0.100 [+0.074, +0.126] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | Hn | +0.019 [+0.006, +0.031] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.046 [+0.037, +0.056] | rnd > ref | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.236 [-0.284, -0.188] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.032 [-0.054, -0.010] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.298 [-0.317, -0.280] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.046 [-0.065, -0.027] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.153 [-0.173, -0.132] | rnd:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.037 [+0.030, +0.044] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.012 [+0.007, +0.016] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.046 [+0.035, +0.057] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.017 [+0.006, +0.028] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.028 [+0.023, +0.032] | rnd:M1 > ref:M1 | 25200 | 120 | 5 |
| wend - ref | S6 | -0.027 [-0.036, -0.019] | wend < ref | 6300 | 30 | 5 |
| wend - ref | S | -0.015 [-0.018, -0.013] | wend < ref | 6300 | 30 | 5 |
| wend - ref | H | -0.017 [-0.021, -0.013] | wend < ref | 6300 | 30 | 5 |
| wend - ref | Hn | -0.007 [-0.017, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.017 [-0.020, -0.013] | wend < ref | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.019 [-0.023, -0.015] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.013 [-0.016, -0.010] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.017 [-0.020, -0.013] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.008 [-0.003, +0.018] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.010 [-0.013, -0.007] | wend:M1 < ref:M1 | 25200 | 120 | 5 |

### th_w90, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.091 [-0.130, -0.052] | hall < flat | 3678 | 30 | 5 |
| hall - flat | S | -0.011 [-0.021, -0.001] | hall < flat | 3678 | 30 | 5 |
| hall - flat | H | -0.146 [-0.173, -0.118] | hall < flat | 3678 | 30 | 5 |
| hall - flat | Hn | -0.026 [-0.035, -0.016] | hall < flat | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.068 [-0.079, -0.057] | hall < flat | 14712 | 120 | 5 |
| hall - ref | S6 | +0.013 [+0.006, +0.019] | hall > ref | 3678 | 30 | 5 |
| hall - ref | S | +0.003 [+0.002, +0.005] | hall > ref | 3678 | 30 | 5 |
| hall - ref | H | +0.026 [+0.011, +0.040] | hall > ref | 3678 | 30 | 5 |
| hall - ref | Hn | +0.004 [-0.00003, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.011 [+0.006, +0.017] | hall > ref | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.039 [-0.060, -0.019] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.006 [-0.015, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.038 [-0.054, -0.022] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.011 [-0.017, -0.004] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.023 [-0.029, -0.018] | hall:M1 < flat:M1 | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.004 [+0.002, +0.007] | hall:M1 > ref:M1 | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.001 [+0.001, +0.001] | hall:M1 > ref:M1 | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.006 [-0.001, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.004] | hall:M1 > ref:M1 | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | identical (0 in every seed) | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.0002 [-0.004, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.002 [-0.005, -0.00002] | oracle-dl-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.003 [-0.008, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.004 [-0.010, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.005, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.0004 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.0003 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.006 [-0.014, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.005 [-0.011, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.006, +0.0002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th - ref | S6 | -0.003 [-0.006, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | S | -0.0001 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | -0.008 [-0.016, -0.001] | oracle-th < ref | 3678 | 30 | 5 |
| oracle-th - ref | Hn | -0.004 [-0.011, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.004 [-0.006, -0.001] | oracle-th < ref | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.003 [-0.006, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0001 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | -0.008 [-0.016, -0.001] | oracle-th+dl < ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.004 [-0.011, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.004 [-0.006, -0.001] | oracle-th+dl < ref | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.0004 [-0.001, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.009 [-0.017, -0.002] | oracle-th+dl:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.003 [-0.009, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.006, -0.0003] | oracle-th+dl:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.005 [-0.010, -0.001] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.002 [-0.002, -0.001] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.008 [-0.013, -0.004] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.003 [-0.010, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.004] | oracle-th-top1 < ref | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.001, -0.0004] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.003 [-0.007, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [-0.003, +0.010] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.0003 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.00003 [-0.0002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.004 [-0.008, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [-0.001, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| ref - PS | S6 | -0.064 [-0.088, -0.040] | ref < PS | 3678 | 30 | 5 |
| ref - PS | S | -0.112 [-0.124, -0.100] | ref < PS | 3678 | 30 | 5 |
| ref - PS | H | -0.187 [-0.228, -0.147] | ref < PS | 3678 | 30 | 5 |
| ref - PS | Hn | -0.048 [-0.077, -0.020] | ref < PS | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.103 [-0.116, -0.090] | ref < PS | 14712 | 120 | 5 |
| ref - flat | S6 | -0.103 [-0.143, -0.064] | ref < flat | 3678 | 30 | 5 |
| ref - flat | S | -0.014 [-0.024, -0.004] | ref < flat | 3678 | 30 | 5 |
| ref - flat | H | -0.171 [-0.205, -0.138] | ref < flat | 3678 | 30 | 5 |
| ref - flat | Hn | -0.030 [-0.041, -0.019] | ref < flat | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.080 [-0.092, -0.067] | ref < flat | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | -0.009 [-0.031, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | S | -0.032 [-0.038, -0.026] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | H | -0.045 [-0.070, -0.019] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | +0.005 [-0.014, +0.023] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.020 [-0.030, -0.011] | ref:M1 < PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.044 [-0.064, -0.024] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.007 [-0.015, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.044 [-0.062, -0.026] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.011 [-0.017, -0.005] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.026 [-0.032, -0.021] | ref:M1 < flat:M1 | 14712 | 120 | 5 |
| rnd - flat | S6 | -0.089 [-0.128, -0.049] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | S | -0.011 [-0.021, -0.001] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | H | -0.155 [-0.188, -0.123] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | Hn | -0.025 [-0.032, -0.017] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.070 [-0.083, -0.057] | rnd < flat | 14712 | 120 | 5 |
| rnd - ref | S6 | +0.015 [+0.008, +0.022] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | S | +0.003 [+0.001, +0.005] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | H | +0.016 [+0.003, +0.029] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | Hn | +0.005 [-0.002, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.010 [+0.005, +0.014] | rnd > ref | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.038 [-0.058, -0.018] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.006 [-0.014, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.036 [-0.056, -0.016] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.006 [-0.015, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.022 [-0.027, -0.016] | rnd:M1 < flat:M1 | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.005 [+0.004, +0.007] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [+0.001, +0.002] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.008 [+0.0004, +0.015] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.005 [+0.001, +0.009] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.005 [+0.002, +0.007] | rnd:M1 > ref:M1 | 14712 | 120 | 5 |
| wend - ref | S6 | -0.010 [-0.011, -0.008] | wend < ref | 3678 | 30 | 5 |
| wend - ref | S | -0.006 [-0.009, -0.003] | wend < ref | 3678 | 30 | 5 |
| wend - ref | H | -0.012 [-0.016, -0.008] | wend < ref | 3678 | 30 | 5 |
| wend - ref | Hn | -0.008 [-0.017, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.009 [-0.012, -0.006] | wend < ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.003 [-0.004, -0.001] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.004 [-0.010, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.004 [-0.010, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.0004] | wend:M1 < ref:M1 | 14712 | 120 | 5 |

### rmse_f, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.005 [-0.006, -0.004] | hall < flat | 32850 | 30 | 5 |
| hall - flat | S | +0.00003 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - flat | H | -0.014 [-0.015, -0.012] | hall < flat | 32850 | 30 | 5 |
| hall - flat | Hn | -0.002 [-0.003, -0.002] | hall < flat | 32850 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.005] | hall < flat | 131400 | 120 | 5 |
| hall - ref | S6 | +0.002 [+0.002, +0.003] | hall > ref | 32850 | 30 | 5 |
| hall - ref | S | +0.0002 [-0.00000, +0.0005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | H | +0.010 [+0.007, +0.013] | hall > ref | 32850 | 30 | 5 |
| hall - ref | Hn | +0.001 [+0.001, +0.001] | hall > ref | 32850 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.003 [+0.003, +0.004] | hall > ref | 131400 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.003 [-0.004, -0.003] | hall:M1 < flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.001, +0.0002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.007 [-0.009, -0.006] | hall:M1 < flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.002 [-0.002, -0.001] | hall:M1 < flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.003] | hall:M1 < flat:M1 | 131400 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.002 [+0.001, +0.002] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0002 [+0.0001, +0.0002] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.006 [+0.004, +0.008] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.001 [+0.0004, +0.001] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [+0.002, +0.003] | hall:M1 > ref:M1 | 131400 | 120 | 5 |
| oracle-dl - ref | S6 | -0.005 [-0.007, -0.003] | oracle-dl < ref | 32850 | 30 | 5 |
| oracle-dl - ref | S | -0.001 [-0.002, -0.00004] | oracle-dl < ref | 32850 | 30 | 5 |
| oracle-dl - ref | H | -0.014 [-0.017, -0.011] | oracle-dl < ref | 32850 | 30 | 5 |
| oracle-dl - ref | Hn | -0.008 [-0.011, -0.004] | oracle-dl < ref | 32850 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.007 [-0.008, -0.006] | oracle-dl < ref | 131400 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.021 [+0.017, +0.025] | oracle-dl-top1 > ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.003 [-0.001, +0.008] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.014 [+0.008, +0.020] | oracle-dl-top1 > ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.010 [+0.007, +0.013] | oracle-dl-top1 > ref | 131400 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.002 [-0.001, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.001 [-0.003, +0.004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.003 [-0.004, -0.001] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0003 [-0.002, +0.003] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.003 [-0.005, -0.002] | oracle-dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.0004] | oracle-dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.008 [-0.010, -0.006] | oracle-dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.007 [-0.009, -0.004] | oracle-dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.004] | oracle-dl:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-th - ref | S6 | -0.001 [-0.002, -0.001] | oracle-th < ref | 32850 | 30 | 5 |
| oracle-th - ref | S | -0.0002 [-0.001, +0.00003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | H | -0.004 [-0.004, -0.003] | oracle-th < ref | 32850 | 30 | 5 |
| oracle-th - ref | Hn | -0.002 [-0.002, -0.001] | oracle-th < ref | 32850 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | oracle-th < ref | 131400 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.006 [-0.008, -0.004] | oracle-th+dl < ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.002, -0.0004] | oracle-th+dl < ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | H | -0.017 [-0.020, -0.014] | oracle-th+dl < ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.010 [-0.013, -0.006] | oracle-th+dl < ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.008 [-0.010, -0.007] | oracle-th+dl < ref | 131400 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.004 [-0.006, -0.003] | oracle-th+dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.001] | oracle-th+dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.010 [-0.012, -0.009] | oracle-th+dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.008 [-0.011, -0.005] | oracle-th+dl:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | oracle-th+dl:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.001 [-0.002, -0.001] | oracle-th-top1 < ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.0004 [-0.001, -0.0002] | oracle-th-top1 < ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.004 [-0.004, -0.003] | oracle-th-top1 < ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.002 [-0.003, -0.001] | oracle-th-top1 < ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | oracle-th-top1 < ref | 131400 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0003] | oracle-th-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0002 [-0.0004, -0.00003] | oracle-th-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.002 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.002 [-0.002, -0.001] | oracle-th-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | oracle-th-top1:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0005] | oracle-th:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0001 [-0.0002, -0.00003] | oracle-th:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.002 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.001] | oracle-th:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | oracle-th:M1 < ref:M1 | 131400 | 120 | 5 |
| ref - PS | S6 | -0.032 [-0.038, -0.025] | ref < PS | 32850 | 30 | 5 |
| ref - PS | S | -0.004 [-0.013, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - PS | H | -0.021 [-0.029, -0.013] | ref < PS | 32850 | 30 | 5 |
| ref - PS | Hn | -0.030 [-0.042, -0.018] | ref < PS | 32850 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.022 [-0.029, -0.014] | ref < PS | 131400 | 120 | 5 |
| ref - flat | S6 | -0.007 [-0.008, -0.006] | ref < flat | 32850 | 30 | 5 |
| ref - flat | S | -0.0002 [-0.001, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - flat | H | -0.023 [-0.026, -0.021] | ref < flat | 32850 | 30 | 5 |
| ref - flat | Hn | -0.003 [-0.004, -0.003] | ref < flat | 32850 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.009 [-0.009, -0.008] | ref < flat | 131400 | 120 | 5 |
| ref:M1 - PS | S6 | -0.047 [-0.053, -0.041] | ref:M1 < PS | 32850 | 30 | 5 |
| ref:M1 - PS | S | -0.016 [-0.025, -0.007] | ref:M1 < PS | 32850 | 30 | 5 |
| ref:M1 - PS | H | -0.036 [-0.044, -0.029] | ref:M1 < PS | 32850 | 30 | 5 |
| ref:M1 - PS | Hn | -0.048 [-0.058, -0.038] | ref:M1 < PS | 32850 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.037 [-0.045, -0.029] | ref:M1 < PS | 131400 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.005 [-0.005, -0.004] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0004 [-0.001, +0.00004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.014 [-0.014, -0.013] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.002 [-0.003, -0.002] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.005] | ref:M1 < flat:M1 | 131400 | 120 | 5 |
| rnd - flat | S6 | -0.004 [-0.005, -0.003] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | S | +0.0002 [-0.0004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - flat | H | -0.012 [-0.014, -0.011] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | Hn | -0.002 [-0.003, -0.001] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.004] | rnd < flat | 131400 | 120 | 5 |
| rnd - ref | S6 | +0.003 [+0.003, +0.004] | rnd > ref | 32850 | 30 | 5 |
| rnd - ref | S | +0.0004 [+0.0002, +0.001] | rnd > ref | 32850 | 30 | 5 |
| rnd - ref | H | +0.011 [+0.008, +0.014] | rnd > ref | 32850 | 30 | 5 |
| rnd - ref | Hn | +0.001 [+0.001, +0.002] | rnd > ref | 32850 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | rnd > ref | 131400 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.003 [-0.003, -0.002] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0001 [-0.001, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.007 [-0.008, -0.005] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.001 [-0.002, -0.001] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | rnd:M1 < flat:M1 | 131400 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.002 [+0.001, +0.002] | rnd:M1 > ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0003 [+0.0002, +0.0004] | rnd:M1 > ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.007 [+0.005, +0.009] | rnd:M1 > ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.001 [+0.0005, +0.002] | rnd:M1 > ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.002, +0.003] | rnd:M1 > ref:M1 | 131400 | 120 | 5 |
| wend - ref | S6 | -0.0005 [-0.001, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | S | +0.001 [+0.0002, +0.001] | wend > ref | 32850 | 30 | 5 |
| wend - ref | H | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | Hn | +0.002 [+0.001, +0.003] | wend > ref | 32850 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0001, +0.001] | wend > ref | 131400 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0002] | wend:M1 < ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0002 [-0.001, +0.0001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.0002 [-0.001, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.002 [+0.001, +0.003] | wend:M1 > ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [-0.0001, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |

### rmse_f, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.005 [-0.006, -0.005] | hall < flat | 28752 | 30 | 5 |
| hall - flat | S | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | H | -0.015 [-0.016, -0.013] | hall < flat | 28752 | 30 | 5 |
| hall - flat | Hn | -0.003 [-0.003, -0.002] | hall < flat | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.006 [-0.006, -0.005] | hall < flat | 115008 | 120 | 5 |
| hall - ref | S6 | +0.003 [+0.002, +0.004] | hall > ref | 28752 | 30 | 5 |
| hall - ref | S | +0.0003 [+0.0001, +0.001] | hall > ref | 28752 | 30 | 5 |
| hall - ref | H | +0.011 [+0.007, +0.014] | hall > ref | 28752 | 30 | 5 |
| hall - ref | Hn | +0.001 [+0.001, +0.002] | hall > ref | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | hall > ref | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.003 [-0.004, -0.003] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.001, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.008 [-0.010, -0.006] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.002 [-0.002, -0.001] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.003] | hall:M1 < flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.002 [+0.001, +0.002] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0002 [+0.0001, +0.0003] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.007 [+0.005, +0.009] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.001 [+0.001, +0.001] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.002 [+0.002, +0.003] | hall:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | -0.005 [-0.008, -0.003] | oracle-dl < ref | 28752 | 30 | 5 |
| oracle-dl - ref | S | -0.001 [-0.002, -0.0003] | oracle-dl < ref | 28752 | 30 | 5 |
| oracle-dl - ref | H | -0.015 [-0.019, -0.012] | oracle-dl < ref | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | -0.008 [-0.013, -0.004] | oracle-dl < ref | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.008 [-0.009, -0.006] | oracle-dl < ref | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.023 [+0.018, +0.028] | oracle-dl-top1 > ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.004 [-0.001, +0.009] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.002 [-0.003, +0.007] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.016 [+0.009, +0.023] | oracle-dl-top1 > ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.011 [+0.007, +0.015] | oracle-dl-top1 > ref | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.003 [-0.004, -0.001] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.004 [-0.006, -0.002] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.0005] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.009 [-0.011, -0.007] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.007 [-0.010, -0.004] | oracle-dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.004] | oracle-dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th - ref | S6 | -0.001 [-0.002, -0.001] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | S | -0.0002 [-0.0004, -0.00003] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | H | -0.004 [-0.004, -0.003] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | Hn | -0.002 [-0.002, -0.001] | oracle-th < ref | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.002] | oracle-th < ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.007 [-0.010, -0.003] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.002, -0.001] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | -0.018 [-0.021, -0.015] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.011 [-0.015, -0.006] | oracle-th+dl < ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.009 [-0.011, -0.007] | oracle-th+dl < ref | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.005 [-0.007, -0.003] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.001, -0.001] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.011 [-0.013, -0.009] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.009 [-0.012, -0.006] | oracle-th+dl:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | oracle-th+dl:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.001 [-0.002, -0.001] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.0004 [-0.001, -0.0001] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.004 [-0.004, -0.003] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.002 [-0.003, -0.001] | oracle-th-top1 < ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | oracle-th-top1 < ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0003] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0002 [-0.0004, -0.00001] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.002 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.002 [-0.002, -0.001] | oracle-th-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | oracle-th-top1:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0005] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0001 [-0.0002, -0.00005] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.002 [-0.003, -0.002] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.001] | oracle-th:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | oracle-th:M1 < ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | -0.038 [-0.045, -0.032] | ref < PS | 28752 | 30 | 5 |
| ref - PS | S | -0.009 [-0.018, -0.0001] | ref < PS | 28752 | 30 | 5 |
| ref - PS | H | -0.025 [-0.034, -0.016] | ref < PS | 28752 | 30 | 5 |
| ref - PS | Hn | -0.035 [-0.048, -0.023] | ref < PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.027 [-0.035, -0.019] | ref < PS | 115008 | 120 | 5 |
| ref - flat | S6 | -0.008 [-0.009, -0.007] | ref < flat | 28752 | 30 | 5 |
| ref - flat | S | -0.0004 [-0.001, +0.0001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | H | -0.025 [-0.028, -0.023] | ref < flat | 28752 | 30 | 5 |
| ref - flat | Hn | -0.004 [-0.005, -0.003] | ref < flat | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.009 [-0.010, -0.009] | ref < flat | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | -0.052 [-0.060, -0.044] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | -0.018 [-0.028, -0.007] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | H | -0.040 [-0.049, -0.031] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | -0.053 [-0.064, -0.042] | ref:M1 < PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.041 [-0.050, -0.032] | ref:M1 < PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.005 [-0.006, -0.005] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0004 [-0.001, +0.00002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.015 [-0.016, -0.014] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.003 [-0.003, -0.002] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.006 [-0.006, -0.006] | ref:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | -0.005 [-0.006, -0.004] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | S | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | H | -0.013 [-0.015, -0.011] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | Hn | -0.002 [-0.004, -0.001] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.004] | rnd < flat | 115008 | 120 | 5 |
| rnd - ref | S6 | +0.003 [+0.003, +0.004] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | S | +0.001 [+0.0003, +0.001] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | H | +0.012 [+0.009, +0.016] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | Hn | +0.001 [+0.001, +0.002] | rnd > ref | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | rnd > ref | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.003 [-0.004, -0.003] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0001 [-0.001, +0.0005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.007 [-0.009, -0.005] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.001 [-0.002, -0.001] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | rnd:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.002 [+0.002, +0.002] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0003 [+0.0002, +0.0005] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.008 [+0.005, +0.010] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.001 [+0.0005, +0.002] | rnd:M1 > ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.002, +0.004] | rnd:M1 > ref:M1 | 115008 | 120 | 5 |
| wend - ref | S6 | -0.001 [-0.002, -0.0001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | S | +0.0001 [-0.0004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | H | +0.00002 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | Hn | +0.002 [+0.001, +0.004] | wend > ref | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.0003 [-0.0004, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.001 [-0.002, -0.0004] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0004 [-0.001, -0.0001] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.0003 [-0.001, +0.0003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.002 [+0.001, +0.003] | wend:M1 > ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.0003, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |

### rmse_f, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.012 [-0.014, -0.010] | hall < flat | 6300 | 30 | 5 |
| hall - flat | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | H | -0.035 [-0.040, -0.030] | hall < flat | 6300 | 30 | 5 |
| hall - flat | Hn | -0.007 [-0.009, -0.005] | hall < flat | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.014 [-0.015, -0.012] | hall < flat | 25200 | 120 | 5 |
| hall - ref | S6 | +0.006 [+0.005, +0.007] | hall > ref | 6300 | 30 | 5 |
| hall - ref | S | +0.001 [+0.001, +0.001] | hall > ref | 6300 | 30 | 5 |
| hall - ref | H | +0.025 [+0.017, +0.034] | hall > ref | 6300 | 30 | 5 |
| hall - ref | Hn | +0.002 [+0.001, +0.003] | hall > ref | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.009 [+0.007, +0.011] | hall > ref | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.008 [-0.010, -0.006] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.021 [-0.026, -0.016] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.004 [-0.005, -0.003] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.008 [-0.010, -0.007] | hall:M1 < flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.004 [+0.004, +0.005] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.001 [+0.001, +0.001] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.018 [+0.012, +0.024] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.002 [+0.001, +0.003] | hall:M1 > ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.006 [+0.004, +0.008] | hall:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | -0.008 [-0.012, -0.004] | oracle-dl < ref | 6300 | 30 | 5 |
| oracle-dl - ref | S | -0.002 [-0.003, -0.0005] | oracle-dl < ref | 6300 | 30 | 5 |
| oracle-dl - ref | H | -0.021 [-0.025, -0.017] | oracle-dl < ref | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | -0.012 [-0.014, -0.011] | oracle-dl < ref | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.011 [-0.012, -0.010] | oracle-dl < ref | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.027 [+0.017, +0.037] | oracle-dl-top1 > ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | +0.011 [+0.003, +0.018] | oracle-dl-top1 > ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | +0.005 [-0.003, +0.013] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.020 [+0.014, +0.026] | oracle-dl-top1 > ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.016 [+0.011, +0.021] | oracle-dl-top1 > ref | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | +0.009 [+0.003, +0.015] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | +0.006 [+0.00003, +0.011] | oracle-dl-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | +0.001 [-0.004, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | +0.006 [-0.0001, +0.012] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.005 [+0.001, +0.010] | oracle-dl-top1:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.006 [-0.009, -0.003] | oracle-dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.003, -0.0004] | oracle-dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.014 [-0.018, -0.010] | oracle-dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.011 [-0.012, -0.010] | oracle-dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.008 [-0.009, -0.007] | oracle-dl:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th - ref | S6 | -0.004 [-0.005, -0.002] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.001, -0.0003] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | H | -0.009 [-0.010, -0.008] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | Hn | -0.004 [-0.006, -0.003] | oracle-th < ref | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.004] | oracle-th < ref | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.011 [-0.017, -0.005] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | -0.003 [-0.004, -0.001] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | -0.028 [-0.032, -0.024] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.017 [-0.019, -0.014] | oracle-th+dl < ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.015 [-0.017, -0.013] | oracle-th+dl < ref | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.008 [-0.011, -0.005] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.002 [-0.003, -0.001] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.019 [-0.023, -0.016] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.014 [-0.016, -0.013] | oracle-th+dl:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.011 [-0.012, -0.009] | oracle-th+dl:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.003 [-0.005, -0.001] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, -0.0004] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.008 [-0.010, -0.007] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.004 [-0.006, -0.002] | oracle-th-top1 < ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | oracle-th-top1 < ref | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.002 [-0.003, -0.0001] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.001, -0.00003] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.006 [-0.007, -0.005] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.003 [-0.005, -0.002] | oracle-th-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | oracle-th-top1:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.002 [-0.003, -0.001] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.001 [-0.001, -0.0002] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.006 [-0.007, -0.005] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.003 [-0.004, -0.002] | oracle-th:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.003] | oracle-th:M1 < ref:M1 | 25200 | 120 | 5 |
| ref - PS | S6 | -0.052 [-0.062, -0.041] | ref < PS | 6300 | 30 | 5 |
| ref - PS | S | -0.024 [-0.035, -0.013] | ref < PS | 6300 | 30 | 5 |
| ref - PS | H | -0.067 [-0.081, -0.054] | ref < PS | 6300 | 30 | 5 |
| ref - PS | Hn | -0.057 [-0.069, -0.044] | ref < PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.050 [-0.061, -0.039] | ref < PS | 25200 | 120 | 5 |
| ref - flat | S6 | -0.018 [-0.019, -0.017] | ref < flat | 6300 | 30 | 5 |
| ref - flat | S | -0.002 [-0.004, +0.0001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | H | -0.060 [-0.067, -0.054] | ref < flat | 6300 | 30 | 5 |
| ref - flat | Hn | -0.010 [-0.012, -0.007] | ref < flat | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.022 [-0.024, -0.020] | ref < flat | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | -0.058 [-0.066, -0.050] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | S | -0.030 [-0.041, -0.019] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | H | -0.070 [-0.082, -0.057] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | -0.064 [-0.076, -0.053] | ref:M1 < PS | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.056 [-0.066, -0.046] | ref:M1 < PS | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.012 [-0.014, -0.011] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.002 [-0.003, -0.00001] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.039 [-0.043, -0.034] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.006 [-0.007, -0.005] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.015 [-0.016, -0.013] | ref:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | -0.010 [-0.012, -0.008] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.00001 [-0.002, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - flat | H | -0.032 [-0.037, -0.028] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | Hn | -0.006 [-0.008, -0.004] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.012 [-0.014, -0.011] | rnd < flat | 25200 | 120 | 5 |
| rnd - ref | S6 | +0.008 [+0.007, +0.009] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | S | +0.002 [+0.001, +0.002] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | H | +0.028 [+0.019, +0.037] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | Hn | +0.003 [+0.002, +0.005] | rnd > ref | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.010 [+0.008, +0.013] | rnd > ref | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.007 [-0.009, -0.005] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.019 [-0.025, -0.014] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.004 [-0.005, -0.002] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.008 [-0.009, -0.006] | rnd:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.005 [+0.004, +0.006] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [+0.001, +0.001] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.019 [+0.013, +0.026] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.002 [+0.001, +0.003] | rnd:M1 > ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.007 [+0.005, +0.009] | rnd:M1 > ref:M1 | 25200 | 120 | 5 |
| wend - ref | S6 | -0.003 [-0.006, -0.0004] | wend < ref | 6300 | 30 | 5 |
| wend - ref | S | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | H | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | Hn | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.002 [-0.004, -0.001] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0005 [-0.001, +0.0002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 25200 | 120 | 5 |

### rmse_f, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.0002 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | S | +0.001 [-0.0005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | H | -0.007 [-0.011, -0.004] | hall < flat | 3678 | 30 | 5 |
| hall - flat | Hn | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.0001] | hall < flat | 14712 | 120 | 5 |
| hall - ref | S6 | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | S | -0.001 [-0.002, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | H | +0.004 [+0.003, +0.005] | hall > ref | 3678 | 30 | 5 |
| hall - ref | Hn | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | hall > ref | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.001 [-0.002, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.00001 [-0.0004, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.003 [-0.007, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, -0.00001] | hall:M1 < flat:M1 | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [-0.0002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.00004 [-0.0001, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.002 [+0.001, +0.003] | hall:M1 > ref:M1 | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.0002 [-0.0002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0002, +0.001] | hall:M1 > ref:M1 | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | -0.001 [-0.005, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | S | -0.001 [-0.004, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | H | -0.005 [-0.011, -0.0003] | oracle-dl < ref | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | oracle-dl < ref | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | +0.007 [-0.005, +0.019] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.003 [-0.009, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.003 [-0.009, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | +0.001 [-0.007, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [-0.005, +0.006] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.003 [-0.005, -0.001] | oracle-dl-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.003 [-0.008, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.004, +0.0002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | -0.003 [-0.005, -0.001] | oracle-dl:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.003 [-0.005, -0.001] | oracle-dl:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | oracle-dl:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-th - ref | S6 | -0.002 [-0.002, -0.001] | oracle-th < ref | 3678 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | -0.005 [-0.007, -0.003] | oracle-th < ref | 3678 | 30 | 5 |
| oracle-th - ref | Hn | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | oracle-th < ref | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.002 [-0.006, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | -0.008 [-0.013, -0.003] | oracle-th+dl < ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.003 [-0.007, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.002] | oracle-th+dl < ref | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | -0.004 [-0.006, -0.003] | oracle-th+dl:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.004 [-0.006, -0.003] | oracle-th+dl:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | oracle-th+dl:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | -0.002 [-0.003, -0.001] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.005 [-0.006, -0.004] | oracle-th-top1 < ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | -0.002 [-0.005, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.001] | oracle-th-top1 < ref | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.001 [-0.001, -0.0002] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0002 [-0.0003, -0.00003] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | -0.002 [-0.003, -0.001] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | -0.001 [-0.003, -0.0002] | oracle-th-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.001] | oracle-th-top1:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.0005 [-0.001, -0.0001] | oracle-th:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.00003 [-0.0002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.002 [-0.004, -0.001] | oracle-th:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.0003] | oracle-th:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.0004] | oracle-th:M1 < ref:M1 | 14712 | 120 | 5 |
| ref - PS | S6 | +0.018 [-0.004, +0.040] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | S | +0.037 [+0.023, +0.050] | ref > PS | 3678 | 30 | 5 |
| ref - PS | H | +0.009 [-0.005, +0.022] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | Hn | +0.007 [-0.005, +0.020] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.018 [+0.009, +0.026] | ref > PS | 14712 | 120 | 5 |
| ref - flat | S6 | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | S | +0.001 [+0.0002, +0.002] | ref > flat | 3678 | 30 | 5 |
| ref - flat | H | -0.011 [-0.016, -0.006] | ref < flat | 3678 | 30 | 5 |
| ref - flat | Hn | -0.001 [-0.002, -0.0002] | ref < flat | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.001] | ref < flat | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | -0.014 [-0.026, -0.003] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | S | -0.003 [-0.005, -0.001] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | H | -0.011 [-0.018, -0.004] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | -0.012 [-0.017, -0.007] | ref:M1 < PS | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | -0.010 [-0.015, -0.006] | ref:M1 < PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.002 [-0.003, -0.0001] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.00005 [-0.0003, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.005 [-0.009, -0.001] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | ref:M1 < flat:M1 | 14712 | 120 | 5 |
| rnd - flat | S6 | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | S | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | H | -0.006 [-0.009, -0.003] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | Hn | -0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd - ref | S6 | +0.002 [+0.0004, +0.003] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | S | -0.001 [-0.001, +0.00003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | H | +0.006 [+0.003, +0.008] | rnd > ref | 3678 | 30 | 5 |
| rnd - ref | Hn | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.002 [+0.001, +0.002] | rnd > ref | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0001 [-0.0004, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.003 [-0.006, -0.0002] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | -0.0001 [-0.0002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.002 [+0.0002, +0.003] | rnd:M1 > ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.001 [-0.0001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0001, +0.001] | rnd:M1 > ref:M1 | 14712 | 120 | 5 |
| wend - ref | S6 | +0.004 [+0.002, +0.006] | wend > ref | 3678 | 30 | 5 |
| wend - ref | S | +0.005 [+0.004, +0.007] | wend > ref | 3678 | 30 | 5 |
| wend - ref | H | +0.003 [+0.002, +0.004] | wend > ref | 3678 | 30 | 5 |
| wend - ref | Hn | +0.004 [+0.002, +0.007] | wend > ref | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | wend > ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.001 [+0.0004, +0.002] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.001 [+0.0005, +0.001] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.001 [-0.0001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | +0.002 [+0.001, +0.003] | wend:M1 > ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | wend:M1 > ref:M1 | 14712 | 120 | 5 |

### ls_joint, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.006 [-0.001, +0.013] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - flat | S | -0.002 [-0.011, +0.007] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - flat | H | +0.008 [+0.003, +0.013] | hall > flat | 32850 | 30 | 5 |
| hall - flat | Hn | +0.001 [-0.004, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | +0.003 [-0.0004, +0.007] | too wide (CI contains 0) | 131400 | 120 | 5 |
| hall - ref | S6 | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | S | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | H | -0.003 [-0.004, -0.003] | hall < ref | 32850 | 30 | 5 |
| hall - ref | Hn | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.001] | hall < ref | 131400 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.005 [+0.0005, +0.010] | hall:M1 > flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.008, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.006 [+0.002, +0.010] | hall:M1 > flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.005] | hall:M1 > flat:M1 | 131400 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | H | -0.003 [-0.004, -0.002] | hall:M1 < ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.0002 [-0.001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.0004] | hall:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-dl - ref | S6 | -0.007 [-0.015, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | S | -0.004 [-0.012, +0.004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | H | +0.011 [-0.0005, +0.022] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | Hn | +0.005 [-0.015, +0.025] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.001 [-0.007, +0.010] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.390 [-0.522, -0.259] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.123 [-0.328, +0.082] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.087 [-0.144, -0.031] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.191 [-0.236, -0.146] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.198 [-0.305, -0.091] | oracle-dl-top1 < ref | 131400 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.158 [-0.280, -0.035] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.072 [-0.217, +0.073] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.040 [-0.068, -0.011] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.069 [-0.108, -0.030] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.085 [-0.167, -0.002] | oracle-dl-top1:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.004 [-0.013, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.003 [-0.004, +0.010] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.003 [-0.010, +0.015] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.00003 [-0.007, +0.007] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | H | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | Hn | +0.002 [-0.0003, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.002] | oracle-th > ref | 131400 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.007 [-0.015, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | S | -0.005 [-0.014, +0.004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | H | +0.011 [+0.002, +0.021] | oracle-th+dl > ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.007 [-0.013, +0.027] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.002 [-0.008, +0.011] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.001 [-0.005, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.005 [-0.014, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.004 [-0.002, +0.009] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.004 [-0.010, +0.018] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.007, +0.008] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.004 [+0.001, +0.007] | oracle-th-top1 > ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0005, +0.002] | oracle-th-top1 > ref | 131400 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.001 [-0.0001, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [+0.0004, +0.005] | oracle-th-top1:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.0004, +0.002] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.002 [-0.0004, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [+0.0002, +0.004] | oracle-th:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0005, +0.002] | oracle-th:M1 > ref:M1 | 131400 | 120 | 5 |
| ref - PS | S6 | +0.615 [+0.347, +0.883] | ref > PS | 32850 | 30 | 5 |
| ref - PS | S | +0.261 [-0.035, +0.558] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - PS | H | +0.255 [+0.139, +0.372] | ref > PS | 32850 | 30 | 5 |
| ref - PS | Hn | +0.358 [+0.234, +0.482] | ref > PS | 32850 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.372 [+0.173, +0.572] | ref > PS | 131400 | 120 | 5 |
| ref - flat | S6 | +0.007 [+0.002, +0.013] | ref > flat | 32850 | 30 | 5 |
| ref - flat | S | -0.001 [-0.011, +0.008] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - flat | H | +0.011 [+0.006, +0.016] | ref > flat | 32850 | 30 | 5 |
| ref - flat | Hn | +0.0005 [-0.006, +0.007] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | +0.004 [+0.001, +0.008] | ref > flat | 131400 | 120 | 5 |
| ref:M1 - PS | S6 | +0.668 [+0.386, +0.949] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | S | +0.285 [-0.028, +0.598] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - PS | H | +0.295 [+0.163, +0.428] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | Hn | +0.425 [+0.291, +0.559] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.418 [+0.205, +0.632] | ref:M1 > PS | 131400 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.007 [+0.003, +0.010] | ref:M1 > flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.001 [-0.008, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.009 [+0.004, +0.013] | ref:M1 > flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.002 [-0.002, +0.005] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | ref:M1 > flat:M1 | 131400 | 120 | 5 |
| rnd - flat | S6 | +0.004 [-0.001, +0.010] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - flat | S | -0.002 [-0.013, +0.008] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - flat | H | +0.005 [+0.001, +0.009] | rnd > flat | 32850 | 30 | 5 |
| rnd - flat | Hn | +0.001 [-0.005, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | +0.002 [-0.002, +0.006] | too wide (CI contains 0) | 131400 | 120 | 5 |
| rnd - ref | S6 | -0.003 [-0.005, -0.001] | rnd < ref | 32850 | 30 | 5 |
| rnd - ref | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - ref | H | -0.006 [-0.008, -0.004] | rnd < ref | 32850 | 30 | 5 |
| rnd - ref | Hn | +0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.001] | rnd < ref | 131400 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.004 [+0.001, +0.008] | rnd:M1 > flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.002 [-0.009, +0.006] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | H | +0.004 [+0.001, +0.007] | rnd:M1 > flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 131400 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.002 [-0.005, -0.0001] | rnd:M1 < ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | S | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.004 [-0.006, -0.003] | rnd:M1 < ref:M1 | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | rnd:M1 < ref:M1 | 131400 | 120 | 5 |
| wend - ref | S6 | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | S | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | H | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | Hn | -0.002 [-0.006, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0005] | too wide (CI contains 0) | 131400 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.0005] | wend:M1 < ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |

### ls_joint, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.007 [-0.002, +0.016] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | S | -0.003 [-0.013, +0.007] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | H | +0.008 [+0.002, +0.014] | hall > flat | 28752 | 30 | 5 |
| hall - flat | Hn | +0.001 [-0.004, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | +0.003 [-0.0002, +0.007] | too wide (CI contains 0) | 115008 | 120 | 5 |
| hall - ref | S6 | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | S | -0.001 [-0.002, +0.0003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | H | -0.004 [-0.005, -0.003] | hall < ref | 28752 | 30 | 5 |
| hall - ref | Hn | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.0003] | hall < ref | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.006 [-0.002, +0.013] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.002 [-0.009, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.006 [+0.002, +0.011] | hall:M1 > flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.005] | hall:M1 > flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | -0.003 [-0.004, -0.002] | hall:M1 < ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.0002] | hall:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | -0.005 [-0.012, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | S | -0.004 [-0.014, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | H | +0.012 [-0.001, +0.024] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | +0.007 [-0.014, +0.028] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.002 [-0.009, +0.013] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.427 [-0.573, -0.281] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.138 [-0.373, +0.096] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.099 [-0.161, -0.036] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.210 [-0.262, -0.158] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.219 [-0.341, -0.096] | oracle-dl-top1 < ref | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.178 [-0.319, -0.037] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.082 [-0.248, +0.084] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.045 [-0.077, -0.013] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.077 [-0.123, -0.032] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.096 [-0.191, -0.0005] | oracle-dl-top1:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | -0.002 [-0.007, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.005 [-0.015, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.003 [-0.005, +0.011] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.004 [-0.011, +0.018] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.00002 [-0.008, +0.008] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | H | +0.002 [-0.0001, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | Hn | +0.002 [-0.001, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0002, +0.002] | oracle-th > ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.004 [-0.013, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | -0.006 [-0.016, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | +0.012 [+0.001, +0.023] | oracle-th+dl > ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.009 [-0.014, +0.031] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.003 [-0.009, +0.014] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | -0.002 [-0.006, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.005 [-0.016, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.004 [-0.002, +0.010] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.004 [-0.012, +0.021] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0003 [-0.009, +0.009] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.0005 [-0.002, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.001 [+0.0005, +0.002] | oracle-th-top1 > ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.004 [+0.001, +0.007] | oracle-th-top1 > ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | oracle-th-top1 > ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | -0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.001 [+0.0001, +0.003] | oracle-th-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.003 [-0.00004, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.002 [-0.0004, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [-0.0002, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.002] | oracle-th:M1 > ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | +0.685 [+0.374, +0.996] | ref > PS | 28752 | 30 | 5 |
| ref - PS | S | +0.295 [-0.041, +0.631] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - PS | H | +0.285 [+0.153, +0.417] | ref > PS | 28752 | 30 | 5 |
| ref - PS | Hn | +0.396 [+0.253, +0.538] | ref > PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.415 [+0.187, +0.644] | ref > PS | 115008 | 120 | 5 |
| ref - flat | S6 | +0.008 [+0.001, +0.015] | ref > flat | 28752 | 30 | 5 |
| ref - flat | S | -0.002 [-0.012, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | H | +0.012 [+0.006, +0.018] | ref > flat | 28752 | 30 | 5 |
| ref - flat | Hn | +0.0003 [-0.006, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | +0.005 [+0.002, +0.008] | ref > flat | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | +0.728 [+0.405, +1.051] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | +0.312 [-0.044, +0.667] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - PS | H | +0.322 [+0.172, +0.473] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | +0.462 [+0.306, +0.617] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.456 [+0.212, +0.700] | ref:M1 > PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.007 [+0.002, +0.012] | ref:M1 > flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.001 [-0.009, +0.006] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.009 [+0.004, +0.014] | ref:M1 > flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.002 [-0.002, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.004 [+0.003, +0.005] | ref:M1 > flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | +0.005 [-0.002, +0.012] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | S | -0.003 [-0.014, +0.008] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | H | +0.006 [+0.001, +0.010] | rnd > flat | 28752 | 30 | 5 |
| rnd - flat | Hn | +0.0004 [-0.004, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | +0.002 [-0.002, +0.006] | too wide (CI contains 0) | 115008 | 120 | 5 |
| rnd - ref | S6 | -0.003 [-0.005, -0.001] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | S | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | H | -0.006 [-0.008, -0.004] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | Hn | +0.0001 [-0.003, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.001] | rnd < ref | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.004 [-0.001, +0.009] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.002 [-0.010, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | +0.005 [+0.001, +0.009] | rnd:M1 > flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.0004, +0.004] | too wide (CI contains 0) | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.003 [-0.006, -0.0002] | rnd:M1 < ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.005 [-0.006, -0.003] | rnd:M1 < ref:M1 | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.001] | rnd:M1 < ref:M1 | 115008 | 120 | 5 |
| wend - ref | S6 | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | S | -0.002 [-0.004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | H | +0.002 [-0.0001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | Hn | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.002 [+0.0002, +0.003] | wend:M1 > ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.0002] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |

### ls_joint, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.014 [+0.008, +0.021] | hall > flat | 6300 | 30 | 5 |
| hall - flat | S | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | H | +0.017 [+0.012, +0.022] | hall > flat | 6300 | 30 | 5 |
| hall - flat | Hn | +0.010 [+0.002, +0.018] | hall > flat | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | +0.010 [+0.007, +0.014] | hall > flat | 25200 | 120 | 5 |
| hall - ref | S6 | -0.008 [-0.009, -0.007] | hall < ref | 6300 | 30 | 5 |
| hall - ref | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | H | -0.011 [-0.015, -0.007] | hall < ref | 6300 | 30 | 5 |
| hall - ref | Hn | -0.0002 [-0.004, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.003] | hall < ref | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.012 [+0.006, +0.018] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | +0.00002 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.014 [+0.010, +0.018] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.007 [+0.001, +0.013] | hall:M1 > flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.008 [+0.006, +0.011] | hall:M1 > flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | -0.007 [-0.008, -0.006] | hall:M1 < ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | -0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | -0.008 [-0.010, -0.006] | hall:M1 < ref:M1 | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.0003 [-0.004, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | hall:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | +0.0001 [-0.013, +0.013] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | S | +0.0001 [-0.005, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | H | +0.022 [+0.012, +0.031] | oracle-dl > ref | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | +0.014 [-0.015, +0.043] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | +0.009 [+0.002, +0.016] | oracle-dl > ref | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.422 [-0.554, -0.289] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.144 [-0.360, +0.073] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.109 [-0.193, -0.025] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.241 [-0.330, -0.152] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.229 [-0.354, -0.104] | oracle-dl-top1 < ref | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.187 [-0.300, -0.074] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.081 [-0.246, +0.084] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.037 [-0.070, -0.004] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.077 [-0.139, -0.015] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.095 [-0.186, -0.005] | oracle-dl-top1:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.005 [-0.004, +0.013] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.005, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.014 [+0.007, +0.020] | oracle-dl:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.013 [-0.006, +0.031] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.008 [+0.003, +0.013] | oracle-dl:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-th - ref | S6 | +0.004 [+0.003, +0.005] | oracle-th > ref | 6300 | 30 | 5 |
| oracle-th - ref | S | +0.0003 [-0.0001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | H | +0.003 [+0.0003, +0.006] | oracle-th > ref | 6300 | 30 | 5 |
| oracle-th - ref | Hn | +0.004 [-0.002, +0.010] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.005] | oracle-th > ref | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.004 [-0.009, +0.017] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0002 [-0.006, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | +0.025 [+0.015, +0.035] | oracle-th+dl > ref | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | +0.017 [-0.012, +0.047] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.011 [+0.004, +0.019] | oracle-th+dl > ref | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.008 [-0.0004, +0.016] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.006, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.017 [+0.010, +0.024] | oracle-th+dl:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.016 [-0.003, +0.035] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.010 [+0.004, +0.016] | oracle-th+dl:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.002 [+0.0003, +0.004] | oracle-th-top1 > ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | +0.0003 [-0.0005, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.003 [+0.002, +0.004] | oracle-th-top1 > ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.006 [-0.002, +0.014] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.005] | oracle-th-top1 > ref | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.002 [-0.0003, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | +0.0004 [-0.0003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.003 [+0.003, +0.004] | oracle-th-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.005 [-0.001, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.001, +0.004] | oracle-th-top1:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.003 [+0.002, +0.005] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.0003 [-0.00005, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.003 [+0.001, +0.004] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.004 [+0.002, +0.006] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.003 [+0.002, +0.003] | oracle-th:M1 > ref:M1 | 25200 | 120 | 5 |
| ref - PS | S6 | +0.635 [+0.345, +0.925] | ref > PS | 6300 | 30 | 5 |
| ref - PS | S | +0.171 [-0.134, +0.476] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - PS | H | +0.248 [+0.134, +0.361] | ref > PS | 6300 | 30 | 5 |
| ref - PS | Hn | +0.390 [+0.247, +0.532] | ref > PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.361 [+0.152, +0.569] | ref > PS | 25200 | 120 | 5 |
| ref - flat | S6 | +0.022 [+0.015, +0.029] | ref > flat | 6300 | 30 | 5 |
| ref - flat | S | +0.0001 [-0.002, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | H | +0.028 [+0.021, +0.035] | ref > flat | 6300 | 30 | 5 |
| ref - flat | Hn | +0.010 [-0.002, +0.022] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | +0.015 [+0.010, +0.020] | ref > flat | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | +0.670 [+0.378, +0.962] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | S | +0.184 [-0.138, +0.506] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - PS | H | +0.275 [+0.138, +0.411] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | +0.445 [+0.288, +0.603] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.393 [+0.170, +0.616] | ref:M1 > PS | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.019 [+0.013, +0.025] | ref:M1 > flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | +0.0005 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.022 [+0.018, +0.027] | ref:M1 > flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.007 [-0.003, +0.017] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.012 [+0.009, +0.016] | ref:M1 > flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | +0.012 [+0.006, +0.017] | rnd > flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - flat | H | +0.014 [+0.009, +0.019] | rnd > flat | 6300 | 30 | 5 |
| rnd - flat | Hn | +0.008 [+0.002, +0.015] | rnd > flat | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | +0.008 [+0.006, +0.011] | rnd > flat | 25200 | 120 | 5 |
| rnd - ref | S6 | -0.010 [-0.012, -0.008] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | H | -0.013 [-0.019, -0.008] | rnd < ref | 6300 | 30 | 5 |
| rnd - ref | Hn | -0.002 [-0.010, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.007 [-0.010, -0.003] | rnd < ref | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.011 [+0.005, +0.016] | rnd:M1 > flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.00004 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | +0.013 [+0.009, +0.017] | rnd:M1 > flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.006 [+0.0001, +0.013] | rnd:M1 > flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.007 [+0.005, +0.010] | rnd:M1 > flat:M1 | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | -0.008 [-0.010, -0.006] | rnd:M1 < ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | -0.0005 [-0.001, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.010 [-0.013, -0.006] | rnd:M1 < ref:M1 | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.001 [-0.005, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.005 [-0.007, -0.003] | rnd:M1 < ref:M1 | 25200 | 120 | 5 |
| wend - ref | S6 | +0.004 [-0.003, +0.011] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | S | +0.001 [-0.0003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | H | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | Hn | -0.001 [-0.008, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | +0.001 [-0.002, +0.005] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | +0.003 [-0.002, +0.008] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.00005 [-0.006, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.004] | too wide (CI contains 0) | 25200 | 120 | 5 |

### ls_joint, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | +0.001 [-0.011, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | S | +0.005 [-0.006, +0.015] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | H | +0.005 [-0.003, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | Hn | +0.001 [-0.014, +0.015] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | +0.003 [-0.004, +0.010] | too wide (CI contains 0) | 14712 | 120 | 5 |
| hall - ref | S6 | -0.001 [-0.005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | S | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | H | -0.001 [-0.003, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | Hn | -0.0002 [-0.007, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | +0.003 [-0.012, +0.018] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | +0.003 [-0.006, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | +0.003 [-0.005, +0.010] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.0001 [-0.012, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.003, +0.007] | too wide (CI contains 0) | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.001 [-0.005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | -0.027 [-0.135, +0.082] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | S | -0.002 [-0.013, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | H | +0.007 [-0.015, +0.029] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | -0.010 [-0.051, +0.032] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.008 [-0.033, +0.017] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.149 [-0.329, +0.031] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.019 [-0.039, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.009 [-0.037, +0.018] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.063 [-0.152, +0.026] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.060 [-0.111, -0.010] | oracle-dl-top1 < ref | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.017 [-0.034, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.003 [-0.009, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.001 [-0.006, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.015 [-0.043, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.009 [-0.019, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.002 [-0.003, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.003 [-0.018, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [-0.005, +0.005] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th - ref | S6 | -0.0003 [-0.004, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | S | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | -0.001 [-0.008, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | Hn | +0.002 [-0.004, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.0003 [-0.002, +0.003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.027 [-0.135, +0.081] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.012, +0.011] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | +0.007 [-0.016, +0.030] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.006 [-0.051, +0.039] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.007 [-0.031, +0.018] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.001 [-0.005, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.001 [-0.016, +0.014] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.004, +0.005] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | -0.001 [-0.008, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.003 [-0.003, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.002 [-0.001, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.0003 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.001 [+0.0001, +0.002] | oracle-th:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | -0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| ref - PS | S6 | +0.133 [+0.020, +0.246] | ref > PS | 3678 | 30 | 5 |
| ref - PS | S | +0.024 [-0.024, +0.072] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | H | +0.050 [+0.009, +0.092] | ref > PS | 3678 | 30 | 5 |
| ref - PS | Hn | +0.101 [+0.046, +0.155] | ref > PS | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.077 [+0.050, +0.104] | ref > PS | 14712 | 120 | 5 |
| ref - flat | S6 | +0.002 [-0.008, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | S | +0.004 [-0.007, +0.015] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | H | +0.006 [-0.003, +0.016] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | Hn | +0.001 [-0.017, +0.019] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | +0.003 [-0.005, +0.011] | too wide (CI contains 0) | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | +0.268 [+0.156, +0.379] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | S | +0.106 [+0.055, +0.158] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | H | +0.119 [+0.051, +0.187] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | +0.186 [+0.128, +0.244] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.170 [+0.141, +0.198] | ref:M1 > PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | +0.004 [-0.010, +0.019] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | +0.003 [-0.006, +0.012] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | +0.004 [-0.005, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.001 [-0.012, +0.015] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.003 [-0.003, +0.009] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd - flat | S6 | +0.0001 [-0.010, +0.010] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | S | +0.006 [-0.008, +0.020] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | H | -0.001 [-0.010, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | Hn | +0.002 [-0.013, +0.016] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | +0.002 [-0.006, +0.009] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd - ref | S6 | -0.002 [-0.003, -0.001] | rnd < ref | 3678 | 30 | 5 |
| rnd - ref | S | +0.001 [-0.002, +0.005] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | H | -0.007 [-0.010, -0.004] | rnd < ref | 3678 | 30 | 5 |
| rnd - ref | Hn | +0.001 [-0.006, +0.008] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.002 [-0.004, +0.0003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | +0.005 [-0.009, +0.019] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | +0.004 [-0.007, +0.015] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | +0.0001 [-0.009, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.001 [-0.012, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | +0.002 [-0.003, +0.008] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.004 [-0.005, -0.003] | rnd:M1 < ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| wend - ref | S6 | -0.007 [-0.011, -0.002] | wend < ref | 3678 | 30 | 5 |
| wend - ref | S | -0.005 [-0.010, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend - ref | H | -0.005 [-0.006, -0.003] | wend < ref | 3678 | 30 | 5 |
| wend - ref | Hn | -0.007 [-0.013, -0.0004] | wend < ref | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.006 [-0.009, -0.003] | wend < ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.003 [-0.005, -0.0005] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.002 [-0.004, -0.001] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.002 [-0.004, -0.001] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | wend:M1 < ref:M1 | 14712 | 120 | 5 |

### cov90, subset all

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.003 [-0.005, -0.001] | hall < flat | 32850 | 30 | 5 |
| hall - flat | S | -0.0004 [-0.001, -0.0002] | hall < flat | 32850 | 30 | 5 |
| hall - flat | H | -0.002 [-0.003, -0.002] | hall < flat | 32850 | 30 | 5 |
| hall - flat | Hn | +0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.001] | hall < flat | 131400 | 120 | 5 |
| hall - ref | S6 | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | S | +0.0002 [+0.0002, +0.0002] | hall > ref | 32850 | 30 | 5 |
| hall - ref | H | +0.0001 [-0.0003, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | Hn | +0.0003 [-0.0002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.001 [-0.003, -0.0002] | hall:M1 < flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.0004, +0.00001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.001 [-0.002, -0.001] | hall:M1 < flat:M1 | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.0004 [-0.00001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0002] | hall:M1 < flat:M1 | 131400 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.0004 [+0.00002, +0.001] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0003 [+0.0002, +0.0004] | hall:M1 > ref:M1 | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.00003 [-0.0004, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [+0.0001, +0.0003] | hall:M1 > ref:M1 | 131400 | 120 | 5 |
| oracle-dl - ref | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | S | -0.0003 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | H | +0.002 [+0.0003, +0.005] | oracle-dl > ref | 32850 | 30 | 5 |
| oracle-dl - ref | Hn | -0.002 [-0.005, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.0001 [-0.002, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.075 [-0.084, -0.066] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.022 [-0.039, -0.004] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.024 [-0.030, -0.018] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.053 [-0.056, -0.049] | oracle-dl-top1 < ref | 32850 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.043 [-0.051, -0.036] | oracle-dl-top1 < ref | 131400 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.028 [-0.035, -0.022] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.011 [-0.023, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.011 [-0.014, -0.009] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.021 [-0.024, -0.019] | oracle-dl-top1:M1 < ref:M1 | 32850 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.018 [-0.023, -0.012] | oracle-dl-top1:M1 < ref:M1 | 131400 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [+0.0002, +0.001] | oracle-th > ref | 32850 | 30 | 5 |
| oracle-th - ref | S | -0.0001 [-0.0003, +0.0002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th - ref | H | +0.001 [+0.001, +0.001] | oracle-th > ref | 32850 | 30 | 5 |
| oracle-th - ref | Hn | +0.001 [+0.0004, +0.002] | oracle-th > ref | 32850 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.001] | oracle-th > ref | 131400 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0004 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | H | +0.003 [+0.0005, +0.005] | oracle-th+dl > ref | 32850 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.0002 [-0.001, +0.002] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.0005 [-0.00001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 131400 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1 - ref | S | +0.0001 [-0.0002, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.001 [+0.0005, +0.001] | oracle-th-top1 > ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.001 [+0.001, +0.002] | oracle-th-top1 > ref | 32850 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0004, +0.001] | oracle-th-top1 > ref | 131400 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [+0.0001, +0.001] | oracle-th-top1:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0003 [+0.0002, +0.0004] | oracle-th-top1:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.001 [+0.0004, +0.001] | oracle-th-top1:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0005 [+0.0002, +0.001] | oracle-th-top1:M1 > ref:M1 | 131400 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [+0.0001, +0.001] | oracle-th:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.00004 [-0.0002, +0.0001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0003 [+0.0001, +0.0005] | oracle-th:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.001 [+0.0002, +0.001] | oracle-th:M1 > ref:M1 | 32850 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [+0.0002, +0.001] | oracle-th:M1 > ref:M1 | 131400 | 120 | 5 |
| ref - PS | S6 | +0.072 [+0.061, +0.083] | ref > PS | 32850 | 30 | 5 |
| ref - PS | S | +0.014 [-0.009, +0.037] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - PS | H | +0.035 [+0.027, +0.043] | ref > PS | 32850 | 30 | 5 |
| ref - PS | Hn | +0.051 [+0.043, +0.059] | ref > PS | 32850 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.043 [+0.031, +0.055] | ref > PS | 131400 | 120 | 5 |
| ref - flat | S6 | -0.004 [-0.006, -0.003] | ref < flat | 32850 | 30 | 5 |
| ref - flat | S | -0.001 [-0.001, -0.0004] | ref < flat | 32850 | 30 | 5 |
| ref - flat | H | -0.002 [-0.003, -0.002] | ref < flat | 32850 | 30 | 5 |
| ref - flat | Hn | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | ref < flat | 131400 | 120 | 5 |
| ref:M1 - PS | S6 | +0.085 [+0.071, +0.099] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | S | +0.022 [-0.001, +0.046] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - PS | H | +0.042 [+0.033, +0.051] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | Hn | +0.072 [+0.061, +0.083] | ref:M1 > PS | 32850 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.055 [+0.041, +0.069] | ref:M1 > PS | 131400 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.002 [-0.003, -0.0005] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0003 [-0.001, -0.0001] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.002 [-0.002, -0.001] | ref:M1 < flat:M1 | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0004] | ref:M1 < flat:M1 | 131400 | 120 | 5 |
| rnd - flat | S6 | -0.004 [-0.006, -0.002] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | S | -0.0005 [-0.001, -0.0003] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | H | -0.004 [-0.005, -0.003] | rnd < flat | 32850 | 30 | 5 |
| rnd - flat | Hn | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | rnd < flat | 131400 | 120 | 5 |
| rnd - ref | S6 | +0.0004 [-0.0002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - ref | S | +0.0002 [-0.00001, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - ref | H | -0.001 [-0.002, -0.0005] | rnd < ref | 32850 | 30 | 5 |
| rnd - ref | Hn | +0.0003 [-0.0003, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.0001 [-0.001, +0.0004] | too wide (CI contains 0) | 131400 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.001 [-0.002, -0.001] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0002 [-0.0003, -0.00005] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.002 [-0.003, -0.001] | rnd:M1 < flat:M1 | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.0004 [-0.0002, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0003] | rnd:M1 < flat:M1 | 131400 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.0004 [-0.0004, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0001 [-0.0001, +0.0003] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.00001 [-0.0003, +0.0004] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.00001 [-0.001, +0.001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 131400 | 120 | 5 |
| wend - ref | S6 | -0.002 [-0.003, -0.001] | wend < ref | 32850 | 30 | 5 |
| wend - ref | S | -0.001 [-0.002, -0.001] | wend < ref | 32850 | 30 | 5 |
| wend - ref | H | -0.002 [-0.002, -0.001] | wend < ref | 32850 | 30 | 5 |
| wend - ref | Hn | -0.003 [-0.004, -0.002] | wend < ref | 32850 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.002] | wend < ref | 131400 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.0004 [-0.001, +0.0001] | too wide (CI contains 0) | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0003 [-0.001, -0.0001] | wend:M1 < ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.001, -0.0001] | wend:M1 < ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.002 [-0.003, -0.001] | wend:M1 < ref:M1 | 32850 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | wend:M1 < ref:M1 | 131400 | 120 | 5 |

### cov90, subset rev

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.003 [-0.005, -0.001] | hall < flat | 28752 | 30 | 5 |
| hall - flat | S | -0.0004 [-0.001, -0.0002] | hall < flat | 28752 | 30 | 5 |
| hall - flat | H | -0.002 [-0.003, -0.002] | hall < flat | 28752 | 30 | 5 |
| hall - flat | Hn | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.001] | hall < flat | 115008 | 120 | 5 |
| hall - ref | S6 | +0.001 [-0.0001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | S | +0.0001 [-0.00004, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | H | -0.00004 [-0.0005, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | Hn | +0.0003 [-0.0003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.0003 [-0.0002, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.002 [-0.003, -0.0003] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.0004, +0.00002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.002 [-0.002, -0.001] | hall:M1 < flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.0004 [+0.0001, +0.001] | hall:M1 > flat:M1 | 28752 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0002] | hall:M1 < flat:M1 | 115008 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0003 [+0.0001, +0.0004] | hall:M1 > ref:M1 | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.00003 [-0.0003, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [+0.0001, +0.0003] | hall:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-dl - ref | S6 | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | S | -0.001 [-0.001, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | H | +0.003 [+0.0003, +0.005] | oracle-dl > ref | 28752 | 30 | 5 |
| oracle-dl - ref | Hn | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.00002 [-0.002, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.082 [-0.091, -0.073] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.024 [-0.044, -0.004] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.026 [-0.033, -0.020] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.058 [-0.063, -0.053] | oracle-dl-top1 < ref | 28752 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.048 [-0.056, -0.039] | oracle-dl-top1 < ref | 115008 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.031 [-0.039, -0.024] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.012 [-0.026, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.013 [-0.015, -0.010] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.023 [-0.026, -0.021] | oracle-dl-top1:M1 < ref:M1 | 28752 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.020 [-0.027, -0.013] | oracle-dl-top1:M1 < ref:M1 | 115008 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [+0.0001, +0.001] | oracle-th > ref | 28752 | 30 | 5 |
| oracle-th - ref | S | -0.0002 [-0.0003, +0.00001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th - ref | H | +0.001 [+0.001, +0.001] | oracle-th > ref | 28752 | 30 | 5 |
| oracle-th - ref | Hn | +0.001 [+0.0002, +0.002] | oracle-th > ref | 28752 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0004, +0.001] | oracle-th > ref | 115008 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.0005 [-0.003, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | H | +0.003 [+0.0004, +0.005] | oracle-th+dl > ref | 28752 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.0003 [-0.003, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.0004, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 115008 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.0004 [-0.0004, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.00001 [-0.0003, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.001 [+0.0003, +0.001] | oracle-th-top1 > ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.001 [+0.001, +0.001] | oracle-th-top1 > ref | 28752 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.001] | oracle-th-top1 > ref | 115008 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [+0.0001, +0.001] | oracle-th-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.0003 [+0.0001, +0.0005] | oracle-th-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.001 [+0.0003, +0.001] | oracle-th-top1:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0005 [+0.0002, +0.001] | oracle-th-top1:M1 > ref:M1 | 115008 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [+0.00003, +0.001] | oracle-th:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.00004 [-0.0002, +0.0001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0003 [+0.00001, +0.0005] | oracle-th:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.001 [+0.0001, +0.001] | oracle-th:M1 > ref:M1 | 28752 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [+0.0002, +0.001] | oracle-th:M1 > ref:M1 | 115008 | 120 | 5 |
| ref - PS | S6 | +0.082 [+0.069, +0.096] | ref > PS | 28752 | 30 | 5 |
| ref - PS | S | +0.019 [-0.007, +0.044] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - PS | H | +0.041 [+0.032, +0.050] | ref > PS | 28752 | 30 | 5 |
| ref - PS | Hn | +0.059 [+0.050, +0.067] | ref > PS | 28752 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.050 [+0.037, +0.064] | ref > PS | 115008 | 120 | 5 |
| ref - flat | S6 | -0.004 [-0.005, -0.003] | ref < flat | 28752 | 30 | 5 |
| ref - flat | S | -0.0005 [-0.001, -0.0003] | ref < flat | 28752 | 30 | 5 |
| ref - flat | H | -0.002 [-0.003, -0.002] | ref < flat | 28752 | 30 | 5 |
| ref - flat | Hn | +0.0001 [-0.001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | ref < flat | 115008 | 120 | 5 |
| ref:M1 - PS | S6 | +0.093 [+0.076, +0.109] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | S | +0.025 [-0.002, +0.052] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - PS | H | +0.047 [+0.036, +0.057] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | Hn | +0.079 [+0.066, +0.091] | ref:M1 > PS | 28752 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.061 [+0.044, +0.077] | ref:M1 > PS | 115008 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.002 [-0.003, -0.0005] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0003 [-0.001, -0.0001] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.002 [-0.002, -0.001] | ref:M1 < flat:M1 | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.0004 [-0.00003, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0004] | ref:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd - flat | S6 | -0.003 [-0.005, -0.002] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | S | -0.0004 [-0.001, -0.0003] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | H | -0.003 [-0.004, -0.002] | rnd < flat | 28752 | 30 | 5 |
| rnd - flat | Hn | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | rnd < flat | 115008 | 120 | 5 |
| rnd - ref | S6 | +0.0004 [-0.0002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | S | +0.0001 [-0.0001, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | H | -0.001 [-0.002, -0.0004] | rnd < ref | 28752 | 30 | 5 |
| rnd - ref | Hn | +0.0003 [-0.0002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.0001 [-0.001, +0.0003] | too wide (CI contains 0) | 115008 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.002 [-0.002, -0.001] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0002 [-0.0004, -0.00003] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.002 [-0.003, -0.001] | rnd:M1 < flat:M1 | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.0005 [-0.0002, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0003] | rnd:M1 < flat:M1 | 115008 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0001 [-0.0001, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.00001 [-0.0004, +0.0004] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 28752 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.0002, +0.0005] | too wide (CI contains 0) | 115008 | 120 | 5 |
| wend - ref | S6 | -0.001 [-0.002, +0.00005] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend - ref | S | -0.001 [-0.002, -0.001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | H | -0.002 [-0.002, -0.001] | wend < ref | 28752 | 30 | 5 |
| wend - ref | Hn | -0.003 [-0.004, -0.002] | wend < ref | 28752 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | wend < ref | 115008 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.0005 [-0.001, +0.0002] | too wide (CI contains 0) | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0003 [-0.001, -0.0001] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.001 [-0.001, -0.0002] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.002 [-0.003, -0.002] | wend:M1 < ref:M1 | 28752 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | wend:M1 < ref:M1 | 115008 | 120 | 5 |

### cov90, subset rev3

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.006 [-0.010, -0.002] | hall < flat | 6300 | 30 | 5 |
| hall - flat | S | -0.002 [-0.003, -0.001] | hall < flat | 6300 | 30 | 5 |
| hall - flat | H | -0.004 [-0.006, -0.002] | hall < flat | 6300 | 30 | 5 |
| hall - flat | Hn | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.001] | hall < flat | 25200 | 120 | 5 |
| hall - ref | S6 | +0.003 [+0.001, +0.005] | hall > ref | 6300 | 30 | 5 |
| hall - ref | S | +0.0004 [-0.0001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | H | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | Hn | +0.0005 [-0.0002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.001 [+0.00002, +0.002] | hall > ref | 25200 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.004 [-0.008, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.003 [-0.005, -0.002] | hall:M1 < flat:M1 | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.0004] | hall:M1 < flat:M1 | 25200 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.0002 [-0.00002, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0002 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | +0.0005 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.0003, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-dl - ref | S6 | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | S | -0.0003 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | H | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl - ref | Hn | -0.004 [-0.009, -0.0004] | oracle-dl < ref | 6300 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.088 [-0.099, -0.077] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.031 [-0.046, -0.015] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.037 [-0.047, -0.026] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.076 [-0.084, -0.067] | oracle-dl-top1 < ref | 6300 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.058 [-0.067, -0.048] | oracle-dl-top1 < ref | 25200 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.041 [-0.047, -0.035] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.017 [-0.030, -0.004] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.018 [-0.025, -0.012] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.035 [-0.042, -0.028] | oracle-dl-top1:M1 < ref:M1 | 6300 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.028 [-0.035, -0.021] | oracle-dl-top1:M1 < ref:M1 | 25200 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.003, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.001 [-0.003, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | S | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th - ref | H | +0.002 [+0.001, +0.003] | oracle-th > ref | 6300 | 30 | 5 |
| oracle-th - ref | Hn | +0.002 [+0.0005, +0.003] | oracle-th > ref | 6300 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0005, +0.002] | oracle-th > ref | 25200 | 120 | 5 |
| oracle-th+dl - ref | S6 | +0.0001 [-0.004, +0.005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | S | -0.0003 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | H | +0.003 [-0.001, +0.007] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.002 [-0.007, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | +0.0001 [-0.003, +0.003] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.003, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | -0.001 [-0.003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.002 [-0.002, +0.006] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [-0.002, +0.003] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | S | -0.0001 [-0.001, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.002 [+0.001, +0.002] | oracle-th-top1 > ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.002 [+0.0003, +0.003] | oracle-th-top1 > ref | 6300 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [-0.00000, +0.002] | too wide (CI contains 0) | 25200 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | +0.00000 [-0.0004, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.001 [+0.0004, +0.001] | oracle-th-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.002 [+0.0001, +0.003] | oracle-th-top1:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0002, +0.002] | oracle-th-top1:M1 > ref:M1 | 25200 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [+0.0002, +0.002] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | +0.00002 [-0.0005, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.001 [+0.0005, +0.001] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.002 [+0.0001, +0.003] | oracle-th:M1 > ref:M1 | 6300 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0005, +0.001] | oracle-th:M1 > ref:M1 | 25200 | 120 | 5 |
| ref - PS | S6 | +0.097 [+0.089, +0.105] | ref > PS | 6300 | 30 | 5 |
| ref - PS | S | +0.035 [+0.011, +0.060] | ref > PS | 6300 | 30 | 5 |
| ref - PS | H | +0.058 [+0.047, +0.068] | ref > PS | 6300 | 30 | 5 |
| ref - PS | Hn | +0.083 [+0.072, +0.093] | ref > PS | 6300 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | +0.068 [+0.056, +0.080] | ref > PS | 25200 | 120 | 5 |
| ref - flat | S6 | -0.009 [-0.011, -0.006] | ref < flat | 6300 | 30 | 5 |
| ref - flat | S | -0.002 [-0.003, -0.001] | ref < flat | 6300 | 30 | 5 |
| ref - flat | H | -0.004 [-0.006, -0.002] | ref < flat | 6300 | 30 | 5 |
| ref - flat | Hn | +0.001 [-0.003, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.001] | ref < flat | 25200 | 120 | 5 |
| ref:M1 - PS | S6 | +0.107 [+0.097, +0.118] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | S | +0.041 [+0.015, +0.067] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | H | +0.065 [+0.053, +0.077] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | Hn | +0.099 [+0.085, +0.112] | ref:M1 > PS | 6300 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.078 [+0.063, +0.093] | ref:M1 > PS | 25200 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.004 [-0.009, +0.0003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.004 [-0.005, -0.002] | ref:M1 < flat:M1 | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | ref:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd - flat | S6 | -0.008 [-0.010, -0.005] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | S | -0.002 [-0.003, -0.001] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | H | -0.007 [-0.010, -0.004] | rnd < flat | 6300 | 30 | 5 |
| rnd - flat | Hn | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.004 [-0.006, -0.002] | rnd < flat | 25200 | 120 | 5 |
| rnd - ref | S6 | +0.001 [-0.0003, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | S | +0.0002 [-0.0005, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | H | -0.003 [-0.006, +0.00005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | Hn | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | -0.0004 [-0.002, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.004 [-0.007, -0.002] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.004 [-0.006, -0.003] | rnd:M1 < flat:M1 | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | +0.001 [-0.001, +0.004] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.001] | rnd:M1 < flat:M1 | 25200 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.0002 [-0.002, +0.003] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0002 [-0.0001, +0.0005] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | H | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | +0.001 [-0.001, +0.002] | too wide (CI contains 0) | 6300 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 25200 | 120 | 5 |
| wend - ref | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | S | -0.001 [-0.002, -0.001] | wend < ref | 6300 | 30 | 5 |
| wend - ref | H | -0.001 [-0.002, +0.00001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend - ref | Hn | -0.002 [-0.004, -0.0003] | wend < ref | 6300 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.001 [-0.002, -0.001] | wend < ref | 25200 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.001 [-0.003, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.001 [-0.001, -0.00003] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.001 [-0.002, -0.00002] | wend:M1 < ref:M1 | 6300 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0004] | wend:M1 < ref:M1 | 25200 | 120 | 5 |

### cov90, subset first

| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |
|---|---|---|---|---|---|---|
| hall - flat | S6 | -0.005 [-0.010, -0.001] | hall < flat | 3678 | 30 | 5 |
| hall - flat | S | -0.001 [-0.002, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | H | -0.003 [-0.005, -0.001] | hall < flat | 3678 | 30 | 5 |
| hall - flat | Hn | -0.001 [-0.001, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - flat | pooled(S6+S+H+Hn) | -0.002 [-0.004, -0.001] | hall < flat | 14712 | 120 | 5 |
| hall - ref | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | S | +0.001 [+0.0002, +0.002] | hall > ref | 3678 | 30 | 5 |
| hall - ref | H | +0.002 [+0.0001, +0.003] | hall > ref | 3678 | 30 | 5 |
| hall - ref | Hn | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall - ref | pooled(S6+S+H+Hn) | +0.001 [+0.0003, +0.002] | hall > ref | 14712 | 120 | 5 |
| hall:M1 - flat:M1 | S6 | -0.0005 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | S | -0.0002 [-0.001, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | H | -0.001 [-0.002, -0.0002] | hall:M1 < flat:M1 | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | Hn | +0.0003 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.0004 [-0.001, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| hall:M1 - ref:M1 | S6 | +0.001 [+0.0002, +0.001] | hall:M1 > ref:M1 | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | S | +0.00001 [-0.0004, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | H | +0.0003 [-0.0001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | Hn | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0002 [-0.0002, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl - ref | S6 | -0.003 [-0.012, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | S | +0.001 [-0.002, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | H | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | Hn | -0.003 [-0.009, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | -0.001 [-0.004, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-dl-top1 - ref | S6 | -0.030 [-0.046, -0.014] | oracle-dl-top1 < ref | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | S | -0.005 [-0.009, -0.001] | oracle-dl-top1 < ref | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | H | -0.006 [-0.011, -0.00004] | oracle-dl-top1 < ref | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | Hn | -0.015 [-0.022, -0.009] | oracle-dl-top1 < ref | 3678 | 30 | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | -0.014 [-0.018, -0.010] | oracle-dl-top1 < ref | 14712 | 120 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | -0.005 [-0.008, -0.001] | oracle-dl-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | -0.002 [-0.002, -0.001] | oracle-dl-top1:M1 < ref:M1 | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | -0.002 [-0.005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | -0.004 [-0.009, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.001] | oracle-dl-top1:M1 < ref:M1 | 14712 | 120 | 5 |
| oracle-dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | S | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | H | +0.001 [-0.0004, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | Hn | -0.0004 [-0.004, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th - ref | S6 | +0.001 [-0.0003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | S | +0.001 [-0.0005, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | H | +0.003 [+0.002, +0.003] | oracle-th > ref | 3678 | 30 | 5 |
| oracle-th - ref | Hn | +0.002 [-0.0002, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | oracle-th > ref | 14712 | 120 | 5 |
| oracle-th+dl - ref | S6 | -0.002 [-0.011, +0.007] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | S | +0.002 [-0.0003, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | H | +0.002 [+0.001, +0.003] | oracle-th+dl > ref | 3678 | 30 | 5 |
| oracle-th+dl - ref | Hn | -0.002 [-0.009, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | -0.0002 [-0.003, +0.003] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | S | +0.0003 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | H | +0.001 [+0.00004, +0.001] | oracle-th+dl:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | -0.00002 [-0.003, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 14712 | 120 | 5 |
| oracle-th-top1 - ref | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | S | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | H | +0.002 [+0.002, +0.003] | oracle-th-top1 > ref | 3678 | 30 | 5 |
| oracle-th-top1 - ref | Hn | +0.002 [-0.001, +0.004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | +0.001 [+0.001, +0.002] | oracle-th-top1 > ref | 14712 | 120 | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | +0.001 [+0.0001, +0.001] | oracle-th-top1:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | S | -0.00003 [-0.0004, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | H | +0.001 [+0.0002, +0.001] | oracle-th-top1:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0002, +0.001] | oracle-th-top1:M1 > ref:M1 | 14712 | 120 | 5 |
| oracle-th:M1 - ref:M1 | S6 | +0.001 [-0.00005, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | S | -0.00005 [-0.0004, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | H | +0.0005 [-0.0001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | Hn | +0.001 [+0.00004, +0.002] | oracle-th:M1 > ref:M1 | 3678 | 30 | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.001 [+0.0001, +0.001] | oracle-th:M1 > ref:M1 | 14712 | 120 | 5 |
| ref - PS | S6 | +0.002 [-0.009, +0.013] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | S | -0.023 [-0.035, -0.010] | ref < PS | 3678 | 30 | 5 |
| ref - PS | H | -0.008 [-0.014, -0.002] | ref < PS | 3678 | 30 | 5 |
| ref - PS | Hn | -0.002 [-0.013, +0.009] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref - PS | pooled(S6+S+H+Hn) | -0.008 [-0.012, -0.003] | ref < PS | 14712 | 120 | 5 |
| ref - flat | S6 | -0.007 [-0.011, -0.003] | ref < flat | 3678 | 30 | 5 |
| ref - flat | S | -0.002 [-0.003, -0.0002] | ref < flat | 3678 | 30 | 5 |
| ref - flat | H | -0.005 [-0.007, -0.002] | ref < flat | 3678 | 30 | 5 |
| ref - flat | Hn | -0.002 [-0.002, -0.001] | ref < flat | 3678 | 30 | 5 |
| ref - flat | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.002] | ref < flat | 14712 | 120 | 5 |
| ref:M1 - PS | S6 | +0.032 [+0.019, +0.045] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | S | +0.008 [+0.005, +0.010] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | H | +0.010 [+0.005, +0.016] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | Hn | +0.024 [+0.019, +0.029] | ref:M1 > PS | 3678 | 30 | 5 |
| ref:M1 - PS | pooled(S6+S+H+Hn) | +0.019 [+0.015, +0.022] | ref:M1 > PS | 14712 | 120 | 5 |
| ref:M1 - flat:M1 | S6 | -0.001 [-0.003, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | S | -0.0002 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | H | -0.001 [-0.002, -0.0005] | ref:M1 < flat:M1 | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | Hn | +0.0004 [-0.001, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| ref:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.002, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd - flat | S6 | -0.006 [-0.010, -0.002] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | S | -0.001 [-0.002, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | H | -0.006 [-0.009, -0.003] | rnd < flat | 3678 | 30 | 5 |
| rnd - flat | Hn | -0.001 [-0.003, +0.0001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - flat | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.002] | rnd < flat | 14712 | 120 | 5 |
| rnd - ref | S6 | +0.001 [-0.001, +0.003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | S | +0.001 [-0.0002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | H | -0.001 [-0.003, -0.0001] | rnd < ref | 3678 | 30 | 5 |
| rnd - ref | Hn | +0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | +0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - flat:M1 | S6 | -0.001 [-0.002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | S | -0.0001 [-0.001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | H | -0.001 [-0.002, -0.0003] | rnd:M1 < flat:M1 | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | Hn | -0.0001 [-0.002, +0.002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - flat:M1 | pooled(S6+S+H+Hn) | -0.0005 [-0.001, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| rnd:M1 - ref:M1 | S6 | +0.001 [-0.0002, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | S | +0.0001 [-0.0001, +0.0003] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | H | +0.0002 [-0.0003, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | Hn | -0.0005 [-0.001, -0.00003] | rnd:M1 < ref:M1 | 3678 | 30 | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | +0.0001 [-0.0002, +0.0004] | too wide (CI contains 0) | 14712 | 120 | 5 |
| wend - ref | S6 | -0.005 [-0.007, -0.002] | wend < ref | 3678 | 30 | 5 |
| wend - ref | S | -0.004 [-0.006, -0.002] | wend < ref | 3678 | 30 | 5 |
| wend - ref | H | -0.004 [-0.006, -0.002] | wend < ref | 3678 | 30 | 5 |
| wend - ref | Hn | -0.005 [-0.005, -0.004] | wend < ref | 3678 | 30 | 5 |
| wend - ref | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.004] | wend < ref | 14712 | 120 | 5 |
| wend:M1 - ref:M1 | S6 | -0.0005 [-0.001, +0.0004] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | S | -0.0002 [-0.001, +0.0002] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | H | -0.0001 [-0.001, +0.001] | too wide (CI contains 0) | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | Hn | -0.001 [-0.003, -0.0001] | wend:M1 < ref:M1 | 3678 | 30 | 5 |
| wend:M1 - ref:M1 | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.0001] | wend:M1 < ref:M1 | 14712 | 120 | 5 |

## The same differences split by the retrieval at the governing search step (raw column o_same of the oracle / random head): share of the rows; mean [95% t-CI] over the seeds with rows in the state; = identical (0 in every seed), < / > the interval excludes 0, ~ too wide.  No recall: the head's row has recall_on != 1; else sets identical (o_same 1): theta-prior and discrepancy entrances and weights equal the response rule's (a hard head's row then equals ref's; an M1 head's mixture weight carries the earlier batches of the segment), or different (o_same 0).

### theta_err, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.005 [+0.003, +0.007] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; +0.0004 [+0.0002, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.017 [+0.013, +0.022] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [+0.0003, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.006 [+0.005, +0.007] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.004 [+0.003, +0.005] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; +0.0004 [+0.0002, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.012 [+0.007, +0.017] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [-0.0003, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.004 [+0.003, +0.006] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.001 [-0.003, +0.004] ~ | share 0.89; +0.007 [-0.001, +0.014] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.001 [-0.002, +0.005] ~ | share 0.90; +0.001 [-0.001, +0.003] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.0002 [-0.002, +0.003] ~ | share 0.81; +0.003 [+0.001, +0.004] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.003, +0.005] ~ | share 0.81; +0.014 [+0.010, +0.019] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.0004, +0.002] ~ | share 0.86; +0.006 [+0.004, +0.008] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.002 [-0.003, +0.007] ~ | share 0.88; -0.0003 [-0.002, +0.002] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.0003 [-0.0005, +0.001] ~ | share 0.89; +0.00001 [-0.0001, +0.0001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; +0.0002 [-0.001, +0.001] ~ | share 0.81; -0.001 [-0.001, -0.0004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; +0.0002 [-0.003, +0.003] ~ | share 0.81; +0.00004 [-0.004, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.85; -0.0003 [-0.001, +0.001] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.003 [-0.004, -0.001] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.0004 [-0.001, -0.0003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.006 [-0.006, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.005 [-0.008, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.004 [-0.004, -0.003] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.002 [-0.004, -0.001] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.0004 [-0.001, -0.0003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.006 [-0.006, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.005 [-0.008, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.004 [-0.004, -0.003] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.002 [-0.004, +0.007] ~ | share 0.89; -0.002 [-0.005, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00002] ~ | share 0.89; -0.0003 [-0.0004, -0.0001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; -0.0001 [-0.001, +0.001] ~ | share 0.81; -0.004 [-0.005, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.00005 [-0.004, +0.004] ~ | share 0.81; -0.005 [-0.008, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0004 [-0.001, +0.002] ~ | share 0.85; -0.003 [-0.004, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.002 [-0.005, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.0005 [-0.001, -0.0004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; -0.005 [-0.006, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; -0.006 [-0.008, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.003 [-0.005, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.00003 [-0.0001, +0.0001] ~ | share 0.89; -0.001 [-0.003, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; -0.00000 [-0.00001, +0.00001] ~ | share 0.90; -0.0003 [-0.0004, -0.0002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; -0.00003 [-0.0001, +0.0001] ~ | share 0.82; -0.003 [-0.004, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0003, +0.0001] ~ | share 0.82; -0.006 [-0.008, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.00002 [-0.0001, +0.0001] ~ | share 0.86; -0.003 [-0.003, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.0001 [-0.0003, +0.0001] ~ | share 0.88; -0.001 [-0.002, -0.001] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; +0.00001 [-0.00000, +0.00002] ~ | share 0.89; -0.0003 [-0.0004, -0.0001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; -0.00001 [-0.00003, +0.00001] ~ | share 0.81; -0.003 [-0.004, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0003, +0.00005] ~ | share 0.81; -0.005 [-0.007, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.00005 [-0.0001, +0.00001] ~ | share 0.85; -0.003 [-0.003, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.006 [+0.002, +0.010] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [+0.0005, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.022 [+0.017, +0.026] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.002 [-0.004, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.007 [+0.005, +0.008] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.012 [-0.027, +0.052] ~ | share 0.90; +0.004 [+0.001, +0.006] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.00005 [-0.001, +0.001] ~ | share 0.92; +0.001 [+0.0003, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.001 [-0.002, +0.005] ~ | share 0.83; +0.014 [+0.009, +0.020] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.004 [-0.006, +0.014] ~ | share 0.83; -0.002 [-0.004, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.005 [-0.007, +0.017] ~ | share 0.87; +0.004 [+0.003, +0.006] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### theta_err, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; +0.005 [+0.003, +0.008] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; +0.001 [+0.0003, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; +0.018 [+0.013, +0.023] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.001 [+0.0001, +0.003] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.006 [+0.005, +0.008] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; +0.004 [+0.003, +0.005] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; +0.0004 [+0.0002, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; +0.012 [+0.007, +0.018] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.001 [-0.0004, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.004 [+0.003, +0.006] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.002 [-0.004, +0.007] ~ | share 0.95; +0.007 [-0.001, +0.015] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.008 [-0.014, +0.030] ~ | share 0.96; +0.001 [-0.001, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.0002 [-0.003, +0.003] ~ | share 0.88; +0.003 [+0.001, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.005, +0.007] ~ | share 0.88; +0.015 [+0.010, +0.020] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.003 [-0.002, +0.007] ~ | share 0.92; +0.006 [+0.005, +0.008] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.002 [-0.005, +0.009] ~ | share 0.95; -0.0003 [-0.002, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.004 [-0.007, +0.015] ~ | share 0.95; +0.00001 [-0.0001, +0.0001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.0003 [-0.001, +0.002] ~ | share 0.88; -0.001 [-0.002, -0.0005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.006, +0.005] ~ | share 0.88; +0.0002 [-0.004, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [+0.0001, +0.003] > | share 0.91; -0.0003 [-0.001, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.003 [-0.004, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0004 [-0.001, -0.0003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.006, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.008, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.003 [-0.004, -0.003] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.003 [-0.004, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0004 [-0.001, -0.0003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.006, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.008, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.003 [-0.004, -0.003] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.002 [-0.005, +0.009] ~ | share 0.95; -0.002 [-0.005, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00000 [-0.00002, +0.00001] ~ | share 0.95; -0.0003 [-0.0004, -0.0001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; -0.0001 [-0.001, +0.001] ~ | share 0.88; -0.004 [-0.005, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.008, +0.006] ~ | share 0.88; -0.005 [-0.007, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0001 [-0.003, +0.003] ~ | share 0.92; -0.003 [-0.004, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.002 [-0.005, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.0004 [-0.0005, -0.0003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.006, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.006 [-0.008, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.003 [-0.004, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; -0.00001 [-0.00003, +0.00002] ~ | share 0.96; -0.001 [-0.003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; -0.00000 [-0.00002, +0.00002] ~ | share 0.96; -0.0003 [-0.0003, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; -0.00003 [-0.0002, +0.0001] ~ | share 0.88; -0.003 [-0.004, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0004, +0.0002] ~ | share 0.88; -0.006 [-0.008, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.00003 [-0.0001, +0.0001] ~ | share 0.92; -0.003 [-0.003, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.0001 [-0.001, +0.001] ~ | share 0.95; -0.002 [-0.002, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.00001 [-0.00001, +0.00002] ~ | share 0.95; -0.0003 [-0.0004, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; -0.00002 [-0.00005, +0.00002] ~ | share 0.88; -0.003 [-0.004, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0002, +0.00003] ~ | share 0.88; -0.005 [-0.007, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00001 [-0.0002, +0.0002] ~ | share 0.91; -0.003 [-0.003, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.006 [+0.002, +0.010] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.001 [+0.0005, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.022 [+0.016, +0.027] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.002 [-0.004, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; +0.007 [+0.005, +0.008] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.00000 [-0.00000, +0.00000] ~ | share 0.97; +0.004 [+0.001, +0.006] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.00005 [-0.001, +0.001] ~ | share 0.97; +0.001 [+0.0003, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.002 [-0.003, +0.007] ~ | share 0.89; +0.015 [+0.009, +0.021] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; -0.0001 [-0.0003, +0.0002] ~ | share 0.89; -0.002 [-0.004, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.001 [-0.001, +0.002] ~ | share 0.93; +0.004 [+0.003, +0.006] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### theta_err, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; +0.012 [+0.009, +0.014] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; +0.002 [+0.001, +0.002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; +0.038 [+0.031, +0.045] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.005 [+0.002, +0.008] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.014 [+0.012, +0.016] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; +0.008 [+0.007, +0.010] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; +0.001 [+0.001, +0.002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; +0.027 [+0.018, +0.035] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.003 [+0.001, +0.005] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.010 [+0.007, +0.012] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.005 [-0.018, +0.029] ~ | share 0.92; +0.005 [-0.005, +0.014] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.008 [-0.015, +0.030] ~ | share 0.94; +0.001 [-0.002, +0.003] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; -0.0002 [-0.015, +0.015] ~ | share 0.89; +0.005 [+0.002, +0.009] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.002 [-0.002, +0.007] ~ | share 0.88; +0.011 [+0.008, +0.014] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.004 [-0.001, +0.008] ~ | share 0.91; +0.005 [+0.002, +0.009] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.006 [-0.021, +0.033] ~ | share 0.91; +0.001 [-0.001, +0.003] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.004 [-0.007, +0.015] ~ | share 0.93; +0.0001 [+0.00002, +0.0002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; -0.001 [-0.008, +0.006] ~ | share 0.89; +0.001 [-0.002, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; +0.002 [-0.003, +0.006] ~ | share 0.88; +0.0004 [-0.006, +0.007] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.003 [-0.003, +0.009] ~ | share 0.90; +0.0005 [-0.001, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.006 [-0.008, -0.004] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.002, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.011 [-0.013, -0.010] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.008 [-0.010, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; -0.007 [-0.007, -0.006] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.006 [-0.008, -0.004] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.002, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.011 [-0.013, -0.010] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.008 [-0.010, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.007 [-0.007, -0.006] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.007 [-0.018, +0.032] ~ | share 0.92; -0.003 [-0.005, -0.00001] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.00000 [-0.00000, +0.00001] ~ | share 0.93; -0.001 [-0.001, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; -0.004 [-0.010, +0.003] ~ | share 0.89; -0.006 [-0.010, -0.002] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.0001 [-0.0001, +0.0003] ~ | share 0.88; -0.008 [-0.013, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.004, +0.006] ~ | share 0.91; -0.004 [-0.006, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.003 [-0.006, -0.0004] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.001 [-0.002, -0.0003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.010 [-0.012, -0.008] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.010 [-0.013, -0.007] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.006 [-0.008, -0.005] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; -0.0001 [-0.0002, +0.00004] ~ | share 0.92; -0.001 [-0.004, +0.001] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.00002 [-0.00004, +0.0001] ~ | share 0.94; -0.001 [-0.001, -0.0002] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; -0.001 [-0.003, +0.002] ~ | share 0.89; -0.006 [-0.008, -0.004] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.004, +0.002] ~ | share 0.88; -0.012 [-0.018, -0.006] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0004 [-0.002, +0.001] ~ | share 0.91; -0.005 [-0.007, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.0003 [-0.002, +0.001] ~ | share 0.91; -0.003 [-0.004, -0.002] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.00004 [-0.00005, +0.0001] ~ | share 0.93; -0.001 [-0.001, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; -0.001 [-0.002, +0.001] ~ | share 0.89; -0.006 [-0.008, -0.004] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0004 [-0.002, +0.001] ~ | share 0.88; -0.010 [-0.013, -0.007] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0003 [-0.001, +0.0004] ~ | share 0.90; -0.005 [-0.006, -0.004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.014 [+0.008, +0.019] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.003 [+0.001, +0.004] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.044 [+0.037, +0.051] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [-0.003, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.015 [+0.012, +0.018] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.00000 [n/a, n/a] n/a | share 0.94; +0.009 [+0.007, +0.011] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.002 [+0.001, +0.003] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.005 [-0.013, +0.023] ~ | share 0.90; +0.031 [+0.022, +0.039] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; -0.0001 [-0.002, +0.002] ~ | share 0.89; -0.002 [-0.006, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.003 [-0.005, +0.010] ~ | share 0.92; +0.010 [+0.008, +0.012] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### theta_err, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; +0.003 [+0.002, +0.005] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; -0.001 [-0.002, -0.0001] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.013 [+0.003, +0.024] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.001 [-0.007, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.004 [+0.002, +0.005] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; +0.002 [-0.00001, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; -0.0001 [-0.0004, +0.0003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.006 [-0.002, +0.014] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.001 [-0.008, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.001 [+0.0004, +0.003] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; -0.003 [-0.009, +0.004] ~ | share 0.48; +0.007 [-0.005, +0.020] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; +0.00001 [-0.0001, +0.0001] ~ | share 0.56; -0.0004 [-0.001, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; -0.001 [-0.002, +0.001] ~ | share 0.38; +0.001 [-0.002, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; -0.001 [-0.006, +0.004] ~ | share 0.38; +0.002 [+0.00000, +0.004] > | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.001 [-0.003, +0.001] ~ | share 0.45; +0.002 [-0.001, +0.006] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; +0.00003 [-0.0001, +0.0002] ~ | share 0.46; -0.0002 [-0.002, +0.002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; -0.00001 [-0.00002, +0.00001] ~ | share 0.52; -0.00000 [-0.0002, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; -0.0001 [-0.001, +0.001] ~ | share 0.37; +0.001 [-0.003, +0.005] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; +0.00002 [-0.003, +0.003] ~ | share 0.37; -0.002 [-0.006, +0.003] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.00001 [-0.001, +0.001] ~ | share 0.43; -0.0002 [-0.001, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.002 [-0.004, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.001 [-0.002, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.012 [-0.015, -0.009] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.011 [-0.024, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.007 [-0.010, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; -0.002 [-0.004, -0.0005] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; -0.001 [-0.002, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.012 [-0.015, -0.009] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.011 [-0.024, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; -0.006 [-0.010, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; -0.00005 [-0.0002, +0.0001] ~ | share 0.47; -0.001 [-0.003, +0.001] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; -0.00001 [-0.0001, +0.00003] ~ | share 0.53; -0.0003 [-0.001, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; -0.001 [-0.003, +0.002] ~ | share 0.37; -0.002 [-0.005, +0.0004] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; +0.001 [-0.002, +0.003] ~ | share 0.38; -0.009 [-0.024, +0.006] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; -0.0001 [-0.001, +0.001] ~ | share 0.44; -0.003 [-0.007, +0.0005] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.003 [-0.006, +0.0002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.001 [-0.003, -0.0001] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.012 [-0.016, -0.008] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.010 [-0.027, +0.007] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; -0.007 [-0.012, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.0005 [-0.001, +0.002] ~ | share 0.48; -0.002 [-0.004, +0.00004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.00000 [-0.00000, +0.00000] ~ | share 0.56; -0.001 [-0.001, -0.0001] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; -0.00000 [-0.00005, +0.00004] ~ | share 0.38; -0.003 [-0.007, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; +0.00004 [-0.0001, +0.0002] ~ | share 0.38; -0.006 [-0.019, +0.007] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0001 [-0.0002, +0.0005] ~ | share 0.45; -0.003 [-0.007, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; -0.00002 [-0.0001, +0.00002] ~ | share 0.46; -0.001 [-0.001, -0.0004] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; +0.00000 [-0.00000, +0.00000] ~ | share 0.52; -0.0003 [-0.001, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; +0.00001 [-0.00004, +0.0001] ~ | share 0.37; -0.002 [-0.006, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; -0.0001 [-0.001, +0.0004] ~ | share 0.38; -0.007 [-0.020, +0.006] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.00003 [-0.0002, +0.0001] ~ | share 0.43; -0.003 [-0.007, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; +0.010 [+0.005, +0.015] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; +0.001 [-0.0003, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; +0.024 [+0.007, +0.041] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; -0.001 [-0.017, +0.015] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.008 [+0.005, +0.011] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.025 [-0.288, +0.338] ~ | share 0.50; +0.003 [+0.001, +0.005] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.0004 [-0.0001, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; -0.00002 [-0.0001, +0.0001] ~ | share 0.40; +0.008 [-0.001, +0.017] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; +0.006 [-0.011, +0.022] ~ | share 0.41; +0.0002 [-0.012, +0.013] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.005 [-0.010, +0.020] ~ | share 0.47; +0.003 [+0.0002, +0.006] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |

### th_cov90, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.0003 [-0.002, +0.003] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; +0.0004 [-0.0004, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.002 [-0.006, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.002 [-0.002, +0.006] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.0001 [-0.001, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.0001 [-0.002, +0.002] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; -0.00003 [-0.001, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.0003 [-0.001, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.0004 [-0.003, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.00001 [-0.0004, +0.0004] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.003 [-0.005, +0.010] ~ | share 0.89; -0.005 [-0.012, +0.003] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.011 [-0.042, +0.020] ~ | share 0.90; +0.0001 [-0.002, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.003 [-0.006, +0.012] ~ | share 0.81; -0.0002 [-0.002, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.023 [-0.084, +0.037] ~ | share 0.81; -0.006 [-0.007, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.007 [-0.024, +0.010] ~ | share 0.86; -0.003 [-0.005, -0.0003] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.0001 [-0.006, +0.006] ~ | share 0.88; +0.0001 [-0.001, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.002 [-0.009, +0.004] ~ | share 0.89; -0.0002 [-0.0004, -0.00001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; +0.002 [-0.003, +0.007] ~ | share 0.81; +0.0002 [-0.0002, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; -0.022 [-0.084, +0.039] ~ | share 0.81; -0.003 [-0.004, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.006 [-0.021, +0.010] ~ | share 0.85; -0.001 [-0.001, -0.0001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [+0.001, +0.006] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; +0.0003 [-0.0001, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.003 [+0.0002, +0.005] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.004 [-0.002, +0.010] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.003 [+0.0004, +0.005] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [+0.001, +0.006] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; +0.0003 [-0.0001, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.003 [+0.0002, +0.005] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.004 [-0.002, +0.010] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.003 [+0.0004, +0.005] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.0001 [-0.006, +0.006] ~ | share 0.89; +0.002 [-0.001, +0.005] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.00002 [-0.0003, +0.0002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.002 [-0.003, +0.007] ~ | share 0.81; +0.001 [-0.0003, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.006 [-0.021, +0.010] ~ | share 0.81; +0.002 [-0.0004, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.001 [-0.005, +0.003] ~ | share 0.85; +0.001 [-0.0003, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.003, +0.002] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.001 [-0.002, -0.0003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; +0.001 [-0.002, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; -0.011 [-0.019, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.003 [-0.006, +0.0003] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [-0.001, +0.004] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.0001 [-0.001, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.002 [-0.004, +0.009] ~ | share 0.82; +0.0001 [-0.001, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; +0.003 [-0.0002, +0.007] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.001, +0.002] ~ | share 0.86; +0.001 [-0.0004, +0.003] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.002, +0.004] ~ | share 0.88; +0.002 [-0.001, +0.004] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; +0.0001 [-0.0002, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.002 [-0.003, +0.007] ~ | share 0.81; +0.0005 [-0.001, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.004 [+0.002, +0.005] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.85; +0.001 [+0.0003, +0.003] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.006 [-0.010, -0.003] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.002 [-0.004, -0.001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.018 [-0.024, -0.011] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.008 [-0.011, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; -0.008 [-0.011, -0.006] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.125 [-0.523, +0.273] ~ | share 0.90; -0.001 [-0.003, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.0003 [-0.001, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.003 [-0.006, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [-0.001, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.033 [-0.126, +0.059] ~ | share 0.87; -0.001 [-0.002, +0.0003] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### th_cov90, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; -0.00004 [-0.002, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; -0.0002 [-0.001, +0.0004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; -0.003 [-0.007, +0.0003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.002 [-0.002, +0.006] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; -0.0004 [-0.002, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; -0.00001 [-0.002, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; -0.0001 [-0.001, +0.0004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; +0.0004 [-0.001, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.0002 [-0.002, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.0001 [-0.0003, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.005 [-0.010, +0.020] ~ | share 0.95; -0.005 [-0.013, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.067 [-0.252, +0.118] ~ | share 0.96; +0.0001 [-0.002, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.004 [-0.007, +0.014] ~ | share 0.88; -0.0001 [-0.002, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.005, +0.002] ~ | share 0.88; -0.007 [-0.008, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.015 [-0.063, +0.033] ~ | share 0.92; -0.003 [-0.006, -0.0002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.00001 [-0.008, +0.008] ~ | share 0.95; +0.0001 [-0.001, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.033 [-0.126, +0.059] ~ | share 0.95; -0.0002 [-0.0002, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.003 [-0.005, +0.010] ~ | share 0.88; +0.0003 [+0.0001, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.003 [-0.004, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.008 [-0.031, +0.016] ~ | share 0.91; -0.001 [-0.001, -0.0001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.003 [+0.001, +0.006] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.0001 [-0.0003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [-0.001, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [-0.001, +0.009] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.002 [+0.0004, +0.004] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.003 [+0.001, +0.006] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.0001 [-0.0003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [-0.001, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [-0.001, +0.009] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.002 [+0.0004, +0.004] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.00003 [-0.008, +0.008] ~ | share 0.95; +0.002 [-0.001, +0.005] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0001 [-0.0003, +0.0001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.003 [-0.006, +0.013] ~ | share 0.88; +0.001 [-0.0003, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [-0.0002, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.001, +0.002] ~ | share 0.92; +0.001 [-0.0002, +0.002] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.0003 [-0.003, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.001 [-0.002, -0.0005] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.0004 [-0.003, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.010 [-0.018, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.003 [-0.006, -0.0001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.001 [-0.001, +0.004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.0001 [-0.001, +0.0005] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.004 [-0.006, +0.013] ~ | share 0.88; +0.00003 [-0.001, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.003 [-0.0004, +0.007] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.002, +0.003] ~ | share 0.92; +0.001 [-0.0004, +0.003] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.002, +0.004] ~ | share 0.95; +0.002 [-0.001, +0.004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.00005 [-0.0002, +0.0003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.003 [-0.006, +0.013] ~ | share 0.88; +0.0005 [-0.001, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [+0.002, +0.005] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.001, +0.003] ~ | share 0.91; +0.001 [+0.0004, +0.002] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; -0.006 [-0.010, -0.002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; -0.002 [-0.004, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.017 [-0.023, -0.011] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.007 [-0.010, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; -0.008 [-0.011, -0.005] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; -0.001 [-0.004, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.0002 [-0.001, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.003 [-0.006, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.002 [-0.001, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.002, +0.0005] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### th_cov90, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; +0.002 [-0.006, +0.009] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; -0.001 [-0.003, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; -0.005 [-0.016, +0.005] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.004 [-0.002, +0.011] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; -0.0001 [-0.002, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; +0.001 [-0.006, +0.009] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; -0.0003 [-0.003, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; +0.004 [+0.001, +0.007] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; -0.001 [-0.007, +0.005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.001 [-0.0003, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.020 [-0.036, +0.076] ~ | share 0.92; +0.002 [-0.009, +0.013] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.067 [-0.252, +0.118] ~ | share 0.94; +0.003 [-0.0004, +0.007] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.040 [-0.058, +0.139] ~ | share 0.89; +0.004 [-0.001, +0.009] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.0004 [-0.007, +0.006] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.002 [-0.069, +0.066] ~ | share 0.91; +0.002 [-0.002, +0.006] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.000 [-0.027, +0.027] ~ | share 0.91; -0.002 [-0.005, +0.001] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.033 [-0.126, +0.059] ~ | share 0.93; -0.001 [-0.001, -0.0002] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.022 [-0.039, +0.084] ~ | share 0.89; +0.001 [-0.0003, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.002 [-0.008, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.003 [-0.032, +0.026] ~ | share 0.90; -0.001 [-0.003, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.010 [+0.002, +0.017] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.0001 [-0.002, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [-0.005, +0.012] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.007 [-0.005, +0.020] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.005 [-0.001, +0.012] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.010 [+0.002, +0.017] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.0001 [-0.002, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [-0.005, +0.012] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.007 [-0.005, +0.020] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.005 [-0.001, +0.011] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.003 [-0.031, +0.037] ~ | share 0.92; +0.004 [-0.004, +0.012] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.0005 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.033 [-0.059, +0.126] ~ | share 0.89; +0.002 [-0.001, +0.006] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [-0.005, +0.008] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.009 [-0.009, +0.027] ~ | share 0.91; +0.002 [-0.002, +0.006] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [-0.007, +0.009] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.005 [-0.008, -0.003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.011, +0.009] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.027 [-0.044, -0.011] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.008 [-0.016, -0.001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.003 [-0.005, +0.012] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.0002 [-0.003, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.050 [-0.089, +0.189] ~ | share 0.89; -0.0002 [-0.005, +0.004] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [-0.006, +0.013] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.013 [-0.022, +0.047] ~ | share 0.91; +0.002 [-0.003, +0.007] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.007 [-0.012, +0.025] ~ | share 0.91; +0.004 [-0.003, +0.012] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.0002 [-0.001, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.033 [-0.059, +0.126] ~ | share 0.89; +0.002 [-0.003, +0.006] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [-0.007, +0.011] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.010 [-0.012, +0.032] ~ | share 0.90; +0.002 [-0.002, +0.007] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; -0.010 [-0.018, -0.001] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; -0.006 [-0.011, -0.002] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.034 [-0.046, -0.021] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.011 [-0.016, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.015 [-0.020, -0.010] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; -0.001 [-0.008, +0.007] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.001 [-0.003, +0.005] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.005 [-0.011, +0.0004] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.003 [-0.003, +0.010] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.0003 [-0.003, +0.003] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### th_cov90, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; +0.007 [-0.003, +0.018] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; +0.009 [-0.0003, +0.019] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.024 [+0.009, +0.040] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.002 [-0.016, +0.013] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.010 [+0.002, +0.018] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; +0.001 [-0.003, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.001 [-0.001, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; -0.002 [-0.003, +0.0004] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.010 [-0.026, +0.006] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.002 [-0.006, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.003 [-0.009, +0.002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.0005 [-0.001, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.0003 [-0.005, +0.004] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; -0.033 [-0.126, +0.059] ~ | share 0.38; +0.003 [-0.006, +0.012] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.008 [-0.031, +0.015] ~ | share 0.45; -0.00005 [-0.002, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.001 [-0.003, +0.005] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.00004 [-0.002, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.002 [-0.006, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; -0.033 [-0.126, +0.059] ~ | share 0.37; +0.002 [-0.007, +0.011] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.008 [-0.031, +0.015] ~ | share 0.43; +0.0004 [-0.002, +0.003] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.004 [+0.001, +0.008] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.004 [-0.003, +0.011] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.020 [+0.009, +0.032] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.0004 [-0.035, +0.036] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.007 [-0.004, +0.019] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; +0.004 [+0.001, +0.008] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; +0.004 [-0.002, +0.011] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.020 [+0.009, +0.032] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.0003 [-0.035, +0.036] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; +0.007 [-0.005, +0.019] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; +0.002 [-0.003, +0.007] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; +0.001 [-0.001, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.001 [-0.001, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; -0.013 [-0.050, +0.024] ~ | share 0.38; +0.008 [-0.008, +0.025] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; -0.003 [-0.013, +0.006] ~ | share 0.44; +0.003 [-0.002, +0.008] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.005 [-0.012, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.001 [-0.004, +0.006] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.018 [+0.008, +0.029] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.011 [-0.054, +0.031] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.001 [-0.011, +0.013] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.002 [-0.003, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.0002 [-0.0003, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.001 [-0.001, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.004 [-0.006, +0.013] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.002 [-0.001, +0.005] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.001 [-0.002, +0.004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.001 [-0.001, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.001 [-0.001, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.007 [-0.010, +0.023] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.002 [-0.003, +0.007] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; -0.015 [-0.029, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; -0.004 [-0.009, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; -0.033 [-0.064, -0.002] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; -0.026 [-0.054, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.019 [-0.025, -0.014] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.250 [-3.427, +2.927] ~ | share 0.50; +0.001 [-0.002, +0.004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.001 [-0.002, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; -0.004 [-0.012, +0.004] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; -0.006 [-0.016, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.033 [-0.126, +0.059] ~ | share 0.47; -0.002 [-0.007, +0.003] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |

### th_w90, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.024 [+0.019, +0.029] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; +0.005 [+0.003, +0.006] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.054 [+0.040, +0.068] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.013 [+0.007, +0.019] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.024 [+0.019, +0.029] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.91; +0.015 [+0.012, +0.018] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; +0.003 [+0.003, +0.004] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.024 [+0.017, +0.030] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.006 [+0.001, +0.010] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.012 [+0.009, +0.015] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.000 [+0.000, +0.000] = | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.000 [+0.000, +0.000] = | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.001 [-0.001, +0.003] ~ | share 0.89; +0.007 [-0.003, +0.018] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.002 [-0.006, +0.002] ~ | share 0.90; +0.013 [+0.006, +0.020] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.005 [-0.010, +0.021] ~ | share 0.81; +0.008 [+0.006, +0.010] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.014 [-0.051, +0.023] ~ | share 0.81; +0.004 [-0.0003, +0.008] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.002 [-0.013, +0.008] ~ | share 0.86; +0.008 [+0.003, +0.013] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.002 [-0.007, +0.004] ~ | share 0.88; -0.001 [-0.003, +0.002] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.001 [-0.002, +0.001] ~ | share 0.89; -0.001 [-0.002, +0.0001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; +0.004 [-0.006, +0.014] ~ | share 0.81; -0.010 [-0.015, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; -0.013 [-0.051, +0.026] ~ | share 0.81; -0.003 [-0.008, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.003 [-0.012, +0.007] ~ | share 0.85; -0.004 [-0.006, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.003 [-0.005, -0.002] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.0004 [-0.001, -0.0002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.017 [-0.021, -0.013] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.007 [-0.011, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.007 [-0.008, -0.005] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.003 [-0.005, -0.002] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.0004 [-0.001, -0.0002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.017 [-0.021, -0.013] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.007 [-0.010, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.007 [-0.008, -0.005] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.002 [-0.007, +0.003] ~ | share 0.89; -0.002 [-0.006, +0.002] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.0002 [-0.0005, +0.0001] ~ | share 0.89; -0.001 [-0.002, -0.0004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.002 [-0.009, +0.012] ~ | share 0.81; -0.016 [-0.019, -0.013] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.012 [-0.051, +0.026] ~ | share 0.81; -0.003 [-0.008, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.003 [-0.013, +0.007] ~ | share 0.85; -0.006 [-0.008, -0.003] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.008 [-0.016, -0.00001] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.002 [-0.002, -0.001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; -0.019 [-0.024, -0.014] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.82; -0.011 [-0.015, -0.007] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.010 [-0.014, -0.006] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.0001 [-0.0001, +0.0002] ~ | share 0.89; -0.002 [-0.005, +0.001] ~ | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0003 [-0.0005, +0.001] ~ | share 0.90; -0.001 [-0.001, -0.0005] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.003 [-0.005, +0.010] ~ | share 0.82; -0.006 [-0.009, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.001, +0.001] ~ | share 0.82; -0.001 [-0.005, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.001, +0.003] ~ | share 0.86; -0.002 [-0.005, +0.0001] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.0002 [-0.0002, +0.001] ~ | share 0.88; -0.001 [-0.002, -0.0002] < | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; -0.00000 [-0.0001, +0.0001] ~ | share 0.89; -0.0003 [-0.001, -0.0001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.002 [-0.004, +0.007] ~ | share 0.81; -0.006 [-0.008, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0002 [-0.0005, +0.0001] ~ | share 0.81; -0.001 [-0.005, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0004 [-0.001, +0.002] ~ | share 0.85; -0.002 [-0.004, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.024 [+0.018, +0.030] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.004 [+0.003, +0.006] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.047 [+0.034, +0.060] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.007 [+0.003, +0.011] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.021 [+0.017, +0.025] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.020 [-0.083, +0.044] ~ | share 0.90; +0.016 [+0.014, +0.018] > | share 0.09; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.003 [-0.030, +0.035] ~ | share 0.92; +0.004 [+0.003, +0.005] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.001 [-0.001, +0.004] ~ | share 0.83; +0.024 [+0.018, +0.031] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.001 [-0.002, +0.005] ~ | share 0.83; +0.007 [+0.005, +0.009] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.004 [-0.020, +0.011] ~ | share 0.87; +0.013 [+0.011, +0.015] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### th_w90, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; +0.024 [+0.018, +0.030] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; +0.004 [+0.003, +0.006] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; +0.054 [+0.039, +0.068] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.013 [+0.006, +0.020] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.024 [+0.018, +0.029] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; +0.016 [+0.012, +0.019] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; +0.004 [+0.003, +0.004] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; +0.024 [+0.017, +0.032] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.006 [+0.002, +0.010] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.012 [+0.009, +0.015] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.000 [+0.000, +0.000] = | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.002 [-0.001, +0.005] ~ | share 0.95; +0.008 [-0.003, +0.018] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.013 [-0.044, +0.019] ~ | share 0.96; +0.014 [+0.007, +0.021] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.008 [-0.010, +0.026] ~ | share 0.88; +0.009 [+0.007, +0.012] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.003 [-0.005, +0.012] ~ | share 0.88; +0.004 [+0.00002, +0.008] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0001 [-0.012, +0.013] ~ | share 0.92; +0.009 [+0.004, +0.014] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.002 [-0.010, +0.006] ~ | share 0.95; -0.001 [-0.003, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.006 [-0.022, +0.010] ~ | share 0.95; -0.001 [-0.002, +0.0001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.007 [-0.007, +0.021] ~ | share 0.88; -0.010 [-0.015, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.002 [-0.012, +0.008] ~ | share 0.88; -0.002 [-0.008, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.001 [-0.008, +0.007] ~ | share 0.91; -0.003 [-0.006, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.003 [-0.004, -0.002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0005 [-0.001, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.016 [-0.020, -0.013] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.006 [-0.010, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.007 [-0.008, -0.005] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.003 [-0.004, -0.002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0005 [-0.001, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.016 [-0.020, -0.013] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.006 [-0.010, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.007 [-0.008, -0.005] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.003 [-0.010, +0.005] ~ | share 0.95; -0.002 [-0.006, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0004, +0.0001] ~ | share 0.95; -0.001 [-0.002, -0.0004] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.006 [-0.011, +0.023] ~ | share 0.88; -0.016 [-0.020, -0.012] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.009, +0.007] ~ | share 0.88; -0.003 [-0.008, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0005 [-0.004, +0.005] ~ | share 0.92; -0.006 [-0.008, -0.003] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.008 [-0.016, +0.0003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.001 [-0.002, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.019 [-0.024, -0.014] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.011 [-0.016, -0.007] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.010 [-0.014, -0.006] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.0001 [-0.0001, +0.0003] ~ | share 0.96; -0.002 [-0.005, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0005 [-0.001, +0.002] ~ | share 0.96; -0.001 [-0.001, -0.0004] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.004 [-0.008, +0.016] ~ | share 0.88; -0.006 [-0.009, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0003 [-0.002, +0.001] ~ | share 0.88; -0.001 [-0.007, +0.005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.002, +0.004] ~ | share 0.92; -0.002 [-0.005, +0.0004] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.0003 [-0.0001, +0.001] ~ | share 0.95; -0.001 [-0.002, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0001, -0.00001] < | share 0.95; -0.0004 [-0.001, -0.0001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.003 [-0.006, +0.012] ~ | share 0.88; -0.006 [-0.008, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0003 [-0.001, +0.0002] ~ | share 0.88; -0.001 [-0.005, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.002, +0.003] ~ | share 0.91; -0.002 [-0.004, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.024 [+0.017, +0.031] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.004 [+0.003, +0.006] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.048 [+0.034, +0.061] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.007 [+0.004, +0.010] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; +0.021 [+0.016, +0.025] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.016 [+0.014, +0.019] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.003 [-0.030, +0.035] ~ | share 0.97; +0.004 [+0.003, +0.005] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.002 [-0.002, +0.006] ~ | share 0.89; +0.025 [+0.017, +0.032] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.0004 [-0.003, +0.004] ~ | share 0.89; +0.007 [+0.005, +0.009] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.001 [-0.001, +0.003] ~ | share 0.93; +0.013 [+0.010, +0.015] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### th_w90, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; +0.057 [+0.042, +0.072] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; +0.014 [+0.008, +0.020] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; +0.122 [+0.086, +0.158] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.032 [+0.022, +0.041] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.056 [+0.043, +0.069] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; +0.038 [+0.030, +0.047] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; +0.011 [+0.008, +0.015] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; +0.052 [+0.035, +0.068] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.014 [+0.007, +0.021] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.029 [+0.022, +0.035] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.000 [+0.000, +0.000] = | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; +0.000 [+0.000, +0.000] = | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.000 [+0.000, +0.000] = | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.000 [+0.000, +0.000] = | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.000 [+0.000, +0.000] = | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.004 [-0.010, +0.019] ~ | share 0.92; +0.011 [+0.001, +0.021] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.013 [-0.046, +0.021] ~ | share 0.94; +0.016 [+0.014, +0.018] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.078 [-0.115, +0.272] ~ | share 0.89; +0.029 [+0.012, +0.045] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.008 [-0.005, +0.022] ~ | share 0.88; +0.002 [-0.008, +0.012] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.020 [-0.033, +0.072] ~ | share 0.91; +0.015 [+0.010, +0.019] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.009 [-0.033, +0.016] ~ | share 0.91; +0.001 [+0.0001, +0.003] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.006 [-0.022, +0.010] ~ | share 0.93; -0.00001 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.052 [-0.074, +0.178] ~ | share 0.89; -0.006 [-0.018, +0.006] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.005 [-0.024, +0.013] ~ | share 0.88; -0.001 [-0.012, +0.010] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.008 [-0.023, +0.039] ~ | share 0.90; -0.001 [-0.003, +0.0005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.007 [-0.010, -0.003] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.003, -0.0003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.034 [-0.044, -0.025] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.014 [-0.026, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; -0.014 [-0.020, -0.009] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.007 [-0.010, -0.003] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.003, -0.0003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.034 [-0.044, -0.025] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.014 [-0.026, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.014 [-0.020, -0.009] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.009 [-0.032, +0.013] ~ | share 0.92; -0.001 [-0.006, +0.003] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00005] ~ | share 0.93; -0.001 [-0.002, +0.0002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.067 [-0.127, +0.261] ~ | share 0.89; -0.016 [-0.025, -0.007] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.002, +0.004] ~ | share 0.88; -0.002 [-0.014, +0.009] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.015 [-0.029, +0.059] ~ | share 0.91; -0.005 [-0.008, -0.002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.016 [-0.028, -0.003] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.004 [-0.006, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.033 [-0.043, -0.024] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.027 [-0.045, -0.010] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.020 [-0.029, -0.011] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.00005 [-0.0002, +0.0003] ~ | share 0.92; -0.002 [-0.009, +0.004] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0002, +0.0001] ~ | share 0.94; -0.002 [-0.005, +0.0005] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.061 [-0.108, +0.229] ~ | share 0.89; -0.005 [-0.012, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.003 [-0.005, +0.011] ~ | share 0.88; -0.007 [-0.025, +0.010] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.016 [-0.028, +0.060] ~ | share 0.91; -0.004 [-0.011, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.002, +0.004] ~ | share 0.91; -0.002 [-0.006, +0.002] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0004, +0.0002] ~ | share 0.93; -0.001 [-0.002, +0.0001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.036 [-0.064, +0.136] ~ | share 0.89; -0.010 [-0.015, -0.005] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.002 [-0.003, +0.006] ~ | share 0.88; -0.003 [-0.016, +0.009] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.010 [-0.016, +0.035] ~ | share 0.90; -0.004 [-0.009, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.057 [+0.042, +0.071] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.014 [+0.008, +0.020] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.109 [+0.082, +0.137] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.020 [+0.006, +0.034] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.050 [+0.040, +0.060] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.039 [+0.030, +0.047] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.012 [+0.008, +0.017] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.005 [-0.007, +0.017] ~ | share 0.90; +0.050 [+0.038, +0.062] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; -0.001 [-0.018, +0.015] ~ | share 0.89; +0.018 [+0.006, +0.030] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.002 [-0.003, +0.008] ~ | share 0.92; +0.030 [+0.025, +0.035] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### th_w90, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; +0.026 [+0.015, +0.037] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; +0.006 [+0.002, +0.009] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.068 [+0.020, +0.116] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; +0.010 [-0.0001, +0.020] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.027 [+0.013, +0.042] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; +0.009 [+0.005, +0.014] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.001 [+0.001, +0.002] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.017 [-0.005, +0.038] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; +0.002 [-0.008, +0.011] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.007 [+0.003, +0.011] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.000 [+0.000, +0.000] = | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.000 [+0.000, +0.000] = | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.000 [+0.000, +0.000] = | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.000 [+0.000, +0.000] = | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.003 [-0.006, +0.013] ~ | share 0.48; +0.001 [-0.008, +0.009] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; +0.001 [-0.001, +0.003] ~ | share 0.56; -0.004 [-0.008, -0.0003] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; -0.002 [-0.008, +0.004] ~ | share 0.38; -0.007 [-0.021, +0.006] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; -0.051 [-0.149, +0.047] ~ | share 0.38; -0.006 [-0.018, +0.006] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.012 [-0.038, +0.013] ~ | share 0.45; -0.004 [-0.009, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; -0.001 [-0.002, +0.0001] ~ | share 0.46; -0.001 [-0.002, +0.001] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; -0.00003 [-0.0001, +0.0001] ~ | share 0.52; -0.001 [-0.002, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; -0.001 [-0.005, +0.002] ~ | share 0.37; -0.016 [-0.032, +0.0005] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; -0.029 [-0.115, +0.057] ~ | share 0.37; -0.010 [-0.021, +0.001] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.008 [-0.029, +0.014] ~ | share 0.43; -0.007 [-0.013, -0.0004] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.006 [-0.013, +0.001] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.0002 [-0.001, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.023 [-0.047, +0.00003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.010 [-0.029, +0.009] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.010 [-0.016, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; -0.006 [-0.013, +0.001] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; -0.0002 [-0.001, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.023 [-0.046, -0.0001] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.010 [-0.029, +0.009] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; -0.010 [-0.016, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; -0.001 [-0.002, +0.0003] ~ | share 0.47; +0.0003 [-0.004, +0.004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; -0.00001 [-0.0003, +0.0002] ~ | share 0.53; -0.001 [-0.001, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; -0.004 [-0.013, +0.006] ~ | share 0.37; -0.024 [-0.044, -0.004] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; -0.029 [-0.114, +0.055] ~ | share 0.38; -0.005 [-0.018, +0.009] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; -0.008 [-0.030, +0.013] ~ | share 0.44; -0.007 [-0.014, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.012 [-0.022, -0.003] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.003 [-0.004, -0.002] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.023 [-0.038, -0.008] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.006 [-0.029, +0.016] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; -0.011 [-0.014, -0.008] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; -0.0002 [-0.001, +0.001] ~ | share 0.48; -0.0004 [-0.003, +0.002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.00001 [-0.00003, +0.0001] ~ | share 0.56; -0.001 [-0.002, -0.001] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; -0.00001 [-0.0001, +0.00005] ~ | share 0.38; -0.009 [-0.019, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; -0.0001 [-0.0003, +0.0001] ~ | share 0.38; +0.011 [-0.009, +0.032] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0001 [-0.0003, +0.0001] ~ | share 0.45; +0.0002 [-0.006, +0.006] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; -0.00002 [-0.0001, +0.0001] ~ | share 0.46; -0.0004 [-0.004, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; +0.0001 [-0.00001, +0.0002] ~ | share 0.52; -0.0001 [-0.0003, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; -0.00002 [-0.0004, +0.0003] ~ | share 0.37; -0.011 [-0.024, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; -0.0001 [-0.0003, +0.0001] ~ | share 0.38; +0.007 [-0.003, +0.017] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.00002 [-0.0001, +0.0001] ~ | share 0.43; -0.001 [-0.004, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; +0.030 [+0.020, +0.041] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; +0.005 [+0.002, +0.008] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; +0.041 [+0.001, +0.081] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; +0.013 [-0.003, +0.030] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.022 [+0.011, +0.033] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.040 [-0.547, +0.467] ~ | share 0.50; +0.011 [+0.008, +0.014] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.002 [+0.001, +0.004] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.0002 [-0.001, +0.001] ~ | share 0.40; +0.021 [-0.001, +0.043] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; +0.007 [-0.010, +0.023] ~ | share 0.41; +0.012 [+0.003, +0.021] > | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.003 [-0.020, +0.015] ~ | share 0.47; +0.012 [+0.005, +0.019] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |

### rmse_f, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; +0.003 [+0.002, +0.004] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; +0.0003 [+0.00000, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.012 [+0.009, +0.015] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [+0.001, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.004 [+0.003, +0.005] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; +0.002 [+0.001, +0.002] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; +0.0002 [+0.0001, +0.0003] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.008 [+0.005, +0.010] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [+0.001, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.003 [+0.002, +0.003] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.008, -0.003] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.003, -0.0001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; -0.018 [-0.021, -0.014] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; -0.009 [-0.014, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.008 [-0.010, -0.007] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.023 [+0.018, +0.028] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; +0.004 [-0.001, +0.009] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.002 [-0.003, +0.007] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.017 [+0.010, +0.024] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.011 [+0.008, +0.015] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; -0.0001 [-0.001, +0.0004] ~ | share 0.89; +0.002 [-0.001, +0.006] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.0003 [-0.0004, +0.001] ~ | share 0.90; +0.001 [-0.003, +0.005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; -0.0001 [-0.002, +0.002] ~ | share 0.81; -0.003 [-0.005, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.004, +0.003] ~ | share 0.81; +0.001 [-0.004, +0.006] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0001 [-0.001, +0.001] ~ | share 0.86; +0.0002 [-0.003, +0.003] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.0004 [-0.002, +0.001] ~ | share 0.88; -0.004 [-0.006, -0.002] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00000 [-0.0001, +0.0001] ~ | share 0.89; -0.001 [-0.001, -0.0005] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; +0.0002 [-0.002, +0.002] ~ | share 0.81; -0.010 [-0.013, -0.008] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; -0.001 [-0.003, +0.002] ~ | share 0.81; -0.008 [-0.012, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0002 [-0.001, +0.001] ~ | share 0.85; -0.006 [-0.007, -0.005] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.002 [-0.002, -0.001] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.0003 [-0.001, +0.00002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.005 [-0.005, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.002 [-0.003, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.002 [-0.003, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.007 [-0.009, -0.004] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.002 [-0.003, -0.001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.021 [-0.024, -0.018] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.012 [-0.017, -0.007] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.010 [-0.012, -0.008] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.003, +0.001] ~ | share 0.89; -0.005 [-0.007, -0.003] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0003, +0.0002] ~ | share 0.89; -0.001 [-0.001, -0.001] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.002, +0.003] ~ | share 0.81; -0.013 [-0.015, -0.011] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.004, +0.002] ~ | share 0.81; -0.010 [-0.013, -0.007] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0003 [-0.001, +0.001] ~ | share 0.85; -0.007 [-0.008, -0.006] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.002, -0.001] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.0005 [-0.001, -0.0002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.005 [-0.005, -0.004] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.003 [-0.004, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.002 [-0.003, -0.002] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.00003 [-0.0001, +0.0002] ~ | share 0.89; -0.001 [-0.001, -0.0003] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0001 [-0.0001, +0.0002] ~ | share 0.90; -0.0002 [-0.0005, -0.00002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.00004 [-0.0001, +0.0002] ~ | share 0.81; -0.003 [-0.003, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0002 [-0.0004, -0.00001] < | share 0.81; -0.002 [-0.003, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.00002 [-0.0001, +0.00002] ~ | share 0.86; -0.002 [-0.002, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.00004 [-0.0001, +0.0001] ~ | share 0.88; -0.001 [-0.001, -0.001] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; +0.00000 [-0.00004, +0.00004] ~ | share 0.89; -0.0001 [-0.0003, -0.00004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0002 [-0.0003, +0.001] ~ | share 0.81; -0.003 [-0.004, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0002, +0.0001] ~ | share 0.81; -0.002 [-0.002, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00003 [-0.0001, +0.0001] ~ | share 0.85; -0.001 [-0.002, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.003 [+0.003, +0.004] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.0005 [+0.0002, +0.001] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; +0.014 [+0.010, +0.017] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; +0.002 [+0.001, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.005 [+0.004, +0.006] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.007 [-0.015, +0.029] ~ | share 0.90; +0.002 [+0.002, +0.003] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; -0.0001 [-0.002, +0.002] ~ | share 0.92; +0.0003 [+0.0002, +0.0004] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.001 [-0.002, +0.005] ~ | share 0.82; +0.009 [+0.006, +0.011] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.0002 [-0.003, +0.003] ~ | share 0.82; +0.001 [+0.001, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.002 [-0.004, +0.008] ~ | share 0.87; +0.003 [+0.002, +0.004] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### rmse_f, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; +0.003 [+0.002, +0.004] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; +0.0004 [+0.0001, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; +0.012 [+0.008, +0.016] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.001 [+0.001, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.004 [+0.003, +0.005] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; +0.002 [+0.001, +0.002] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; +0.0002 [+0.0001, +0.0003] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; +0.008 [+0.005, +0.010] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.001 [+0.001, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.003 [+0.002, +0.003] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.006 [-0.008, -0.003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.002, -0.0004] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.018 [-0.021, -0.014] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.010 [-0.014, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.009 [-0.010, -0.007] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; +0.024 [+0.018, +0.030] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.005 [-0.001, +0.010] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.003 [-0.003, +0.008] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.018 [+0.010, +0.026] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.012 [+0.008, +0.016] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; -0.001 [-0.006, +0.003] ~ | share 0.95; +0.003 [-0.001, +0.007] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.0002 [-0.001, +0.001] ~ | share 0.96; +0.001 [-0.004, +0.005] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; -0.001 [-0.004, +0.002] ~ | share 0.88; -0.003 [-0.005, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.005, +0.004] ~ | share 0.88; +0.002 [-0.004, +0.007] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.001 [-0.003, +0.001] ~ | share 0.92; +0.001 [-0.002, +0.003] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.003, +0.00001] ~ | share 0.95; -0.004 [-0.006, -0.002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0002, +0.0001] ~ | share 0.95; -0.001 [-0.001, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; -0.0002 [-0.003, +0.003] ~ | share 0.88; -0.010 [-0.013, -0.008] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.006, +0.004] ~ | share 0.88; -0.008 [-0.012, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.001 [-0.002, +0.0005] ~ | share 0.91; -0.006 [-0.007, -0.005] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.002, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0002 [-0.0004, -0.00004] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.004 [-0.005, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.002 [-0.002, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.002 [-0.002, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.007 [-0.010, -0.003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.002, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.021 [-0.024, -0.018] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.012 [-0.017, -0.007] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.010 [-0.012, -0.008] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.002 [-0.006, +0.002] ~ | share 0.95; -0.005 [-0.007, -0.003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.00004 [-0.0001, +0.0001] ~ | share 0.95; -0.001 [-0.001, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.003, +0.004] ~ | share 0.88; -0.013 [-0.015, -0.011] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.002 [-0.006, +0.002] ~ | share 0.88; -0.010 [-0.013, -0.006] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.001 [-0.002, +0.001] ~ | share 0.92; -0.007 [-0.008, -0.006] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.001 [-0.002, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.0004 [-0.001, -0.0001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.004 [-0.005, -0.004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.002 [-0.004, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.002 [-0.003, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; -0.00003 [-0.0001, +0.0001] ~ | share 0.96; -0.001 [-0.001, -0.0003] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0001 [-0.0002, +0.0004] ~ | share 0.96; -0.0002 [-0.0005, -0.00000] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.00002 [-0.0002, +0.0002] ~ | share 0.88; -0.003 [-0.003, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.0003 [-0.001, +0.0001] ~ | share 0.88; -0.002 [-0.003, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0001 [-0.0001, +0.00000] ~ | share 0.92; -0.001 [-0.002, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.0001 [-0.0004, +0.001] ~ | share 0.95; -0.001 [-0.001, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.00002 [-0.00001, +0.00005] ~ | share 0.95; -0.0002 [-0.0003, -0.0001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0003 [-0.0004, +0.001] ~ | share 0.88; -0.003 [-0.003, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.00005 [-0.0003, +0.0002] ~ | share 0.88; -0.002 [-0.002, -0.001] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0001 [-0.0001, +0.0003] ~ | share 0.91; -0.001 [-0.002, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.003 [+0.003, +0.004] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.001 [+0.0003, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.014 [+0.010, +0.018] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.002 [+0.001, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; +0.005 [+0.004, +0.006] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.00000 [-0.00000, +0.00000] ~ | share 0.97; +0.002 [+0.002, +0.003] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; -0.0001 [-0.002, +0.002] ~ | share 0.97; +0.0004 [+0.0002, +0.0005] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.002 [-0.003, +0.006] ~ | share 0.89; +0.009 [+0.006, +0.012] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; -0.0002 [-0.001, +0.001] ~ | share 0.89; +0.001 [+0.001, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.0005 [-0.001, +0.002] ~ | share 0.93; +0.003 [+0.002, +0.004] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### rmse_f, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; +0.007 [+0.006, +0.008] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; +0.001 [+0.001, +0.002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; +0.028 [+0.018, +0.037] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.003 [+0.002, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.010 [+0.007, +0.012] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; +0.005 [+0.004, +0.006] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; +0.001 [+0.001, +0.001] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; +0.020 [+0.013, +0.026] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.002 [+0.001, +0.003] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.007 [+0.005, +0.009] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.008 [-0.014, -0.003] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.002 [-0.004, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.024 [-0.029, -0.019] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.014 [-0.016, -0.012] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; -0.012 [-0.014, -0.010] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.029 [+0.018, +0.041] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; +0.012 [+0.004, +0.020] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.006 [-0.003, +0.015] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.023 [+0.017, +0.029] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.018 [+0.012, +0.023] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.0001 [-0.003, +0.003] ~ | share 0.92; +0.010 [+0.002, +0.017] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.002 [-0.005, +0.009] ~ | share 0.94; +0.006 [-0.00003, +0.012] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; -0.001 [-0.011, +0.009] ~ | share 0.89; +0.001 [-0.005, +0.007] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.003 [-0.009, +0.003] ~ | share 0.88; +0.007 [-0.0001, +0.015] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0004 [-0.003, +0.002] ~ | share 0.91; +0.006 [+0.001, +0.011] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.003, +0.0003] ~ | share 0.91; -0.006 [-0.009, -0.003] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00005 [-0.0002, +0.0001] ~ | share 0.93; -0.002 [-0.003, -0.0004] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.002 [-0.006, +0.009] ~ | share 0.89; -0.015 [-0.020, -0.010] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; +0.005 [-0.011, +0.020] ~ | share 0.88; -0.012 [-0.014, -0.011] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.001, +0.004] ~ | share 0.90; -0.009 [-0.010, -0.007] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.004 [-0.006, -0.002] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.001, -0.0003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.010 [-0.011, -0.008] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.006, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; -0.005 [-0.006, -0.004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.012 [-0.018, -0.005] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.003 [-0.004, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.032 [-0.037, -0.026] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.018 [-0.021, -0.016] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.016 [-0.019, -0.013] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.007, +0.005] ~ | share 0.92; -0.008 [-0.012, -0.005] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00005 [-0.0002, +0.0001] ~ | share 0.93; -0.002 [-0.003, -0.001] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.009, +0.010] ~ | share 0.89; -0.021 [-0.026, -0.017] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.003, +0.001] ~ | share 0.88; -0.016 [-0.017, -0.014] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0004 [-0.003, +0.002] ~ | share 0.91; -0.012 [-0.014, -0.010] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.003 [-0.005, -0.0004] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.001 [-0.002, -0.0003] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.009 [-0.012, -0.007] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.004 [-0.007, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.004 [-0.005, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; -0.00000 [-0.0001, +0.0001] ~ | share 0.92; -0.002 [-0.003, +0.00004] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.00004 [-0.0001, +0.0002] ~ | share 0.94; -0.001 [-0.001, +0.00002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; -0.0005 [-0.004, +0.003] ~ | share 0.89; -0.007 [-0.008, -0.005] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.004, +0.002] ~ | share 0.88; -0.004 [-0.006, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0004 [-0.001, +0.0002] ~ | share 0.91; -0.003 [-0.004, -0.002] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.0001 [-0.001, +0.001] ~ | share 0.91; -0.002 [-0.003, -0.001] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.00002 [-0.0002, +0.0002] ~ | share 0.93; -0.001 [-0.001, -0.0002] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0003 [-0.001, +0.001] ~ | share 0.89; -0.007 [-0.008, -0.006] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0003 [-0.001, +0.001] ~ | share 0.88; -0.004 [-0.005, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00000 [-0.0002, +0.0003] ~ | share 0.90; -0.003 [-0.004, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.009 [+0.007, +0.010] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.002 [+0.001, +0.002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.031 [+0.021, +0.040] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [+0.002, +0.005] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.011 [+0.008, +0.014] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.00000 [n/a, n/a] n/a | share 0.94; +0.005 [+0.004, +0.007] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.001 [+0.001, +0.002] > | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.004 [-0.014, +0.022] ~ | share 0.90; +0.021 [+0.014, +0.028] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.0003 [-0.005, +0.005] ~ | share 0.89; +0.002 [+0.001, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.003 [-0.005, +0.010] ~ | share 0.92; +0.008 [+0.005, +0.010] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### rmse_f, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; +0.001 [-0.0003, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; -0.001 [-0.003, +0.0004] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.011 [+0.005, +0.017] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; +0.001 [-0.002, +0.004] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.003 [+0.002, +0.004] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; +0.001 [-0.0001, +0.002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.0001 [-0.0002, +0.0003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.005 [+0.001, +0.008] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; +0.001 [-0.0005, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.002 [+0.001, +0.002] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.002 [-0.013, +0.008] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.001 [-0.008, +0.005] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.018 [-0.036, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; -0.006 [-0.017, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.007 [-0.012, -0.002] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.016 [-0.014, +0.046] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.005 [-0.015, +0.005] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.011 [-0.030, +0.007] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.001 [-0.019, +0.021] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.0001 [-0.014, +0.014] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; -0.002 [-0.009, +0.005] ~ | share 0.48; -0.002 [-0.006, +0.002] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; +0.0001 [-0.0002, +0.0004] ~ | share 0.56; -0.003 [-0.008, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; +0.0002 [-0.003, +0.003] ~ | share 0.38; -0.009 [-0.012, -0.006] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; -0.001 [-0.003, +0.002] ~ | share 0.38; -0.008 [-0.020, +0.003] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.001 [-0.003, +0.002] ~ | share 0.45; -0.005 [-0.009, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; +0.001 [-0.001, +0.002] ~ | share 0.46; -0.002 [-0.006, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; -0.00003 [-0.0001, +0.00004] ~ | share 0.52; -0.001 [-0.003, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; +0.001 [-0.00002, +0.002] ~ | share 0.37; -0.009 [-0.013, -0.005] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; -0.0003 [-0.001, +0.001] ~ | share 0.37; -0.008 [-0.015, -0.002] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.0003 [-0.0003, +0.001] ~ | share 0.43; -0.005 [-0.007, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.003 [-0.006, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.001 [-0.003, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.014 [-0.020, -0.008] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.004 [-0.011, +0.003] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.006 [-0.009, -0.002] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; -0.004 [-0.016, +0.007] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; -0.002 [-0.008, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.024 [-0.043, -0.005] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.010 [-0.021, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; -0.010 [-0.016, -0.004] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; -0.0001 [-0.0003, +0.0001] ~ | share 0.47; -0.002 [-0.008, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; -0.0001 [-0.0003, +0.0001] ~ | share 0.53; -0.001 [-0.003, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; +0.001 [-0.00001, +0.002] ~ | share 0.37; -0.013 [-0.019, -0.008] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; -0.0004 [-0.001, +0.001] ~ | share 0.38; -0.012 [-0.017, -0.006] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; +0.0001 [-0.0003, +0.001] ~ | share 0.44; -0.007 [-0.010, -0.005] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.004 [-0.007, -0.002] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.002 [-0.004, +0.0003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.014 [-0.019, -0.009] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.006 [-0.013, +0.001] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; -0.007 [-0.010, -0.003] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.48; -0.002 [-0.003, -0.0004] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; -0.00000 [-0.00001, +0.00000] ~ | share 0.56; -0.0003 [-0.001, +0.00002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; +0.00000 [-0.0001, +0.0001] ~ | share 0.38; -0.006 [-0.010, -0.002] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; -0.0001 [-0.001, +0.0004] ~ | share 0.38; -0.004 [-0.008, -0.0003] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0002 [-0.0003, +0.001] ~ | share 0.45; -0.003 [-0.005, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; -0.00001 [-0.0001, +0.0001] ~ | share 0.46; -0.001 [-0.002, -0.0001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; -0.00001 [-0.00004, +0.00002] ~ | share 0.52; -0.0001 [-0.0003, +0.0002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; +0.00004 [-0.0001, +0.0002] ~ | share 0.37; -0.006 [-0.011, -0.002] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; -0.0003 [-0.001, +0.0003] ~ | share 0.38; -0.003 [-0.006, -0.001] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; -0.0001 [-0.0002, +0.0001] ~ | share 0.43; -0.003 [-0.005, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; +0.003 [+0.001, +0.005] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; -0.001 [-0.002, +0.00003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; +0.016 [+0.007, +0.025] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; +0.002 [-0.001, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.005 [+0.004, +0.006] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.014 [-0.163, +0.191] ~ | share 0.50; +0.001 [-0.0001, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; -0.0001 [-0.001, +0.0003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.0003 [-0.001, +0.001] ~ | share 0.40; +0.005 [+0.001, +0.010] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; -0.002 [-0.012, +0.008] ~ | share 0.41; +0.002 [+0.00004, +0.003] > | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.001 [-0.007, +0.009] ~ | share 0.47; +0.002 [+0.0004, +0.004] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |

### ls_joint, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; -0.002 [-0.004, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; -0.001 [-0.002, +0.0005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.004 [-0.005, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.001 [-0.002, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; -0.001 [-0.002, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; -0.002 [-0.004, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; -0.0004 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.003 [-0.004, -0.002] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.0003 [-0.002, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; -0.001 [-0.002, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.008 [-0.018, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.005 [-0.015, +0.005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.014 [-0.001, +0.028] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.006 [-0.018, +0.030] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.002 [-0.009, +0.012] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.448 [-0.602, -0.295] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.141 [-0.374, +0.091] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.109 [-0.178, -0.040] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.239 [-0.293, -0.184] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.234 [-0.359, -0.110] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.001 [-0.001, +0.003] ~ | share 0.89; -0.180 [-0.320, -0.040] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.0003 [-0.001, +0.001] ~ | share 0.90; -0.081 [-0.244, +0.082] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.002 [-0.002, +0.005] ~ | share 0.81; -0.050 [-0.084, -0.015] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.002, +0.005] ~ | share 0.81; -0.086 [-0.136, -0.036] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [+0.00001, +0.002] > | share 0.86; -0.099 [-0.195, -0.003] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.001, +0.003] ~ | share 0.88; -0.002 [-0.007, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00000 [-0.0002, +0.0002] ~ | share 0.89; -0.005 [-0.016, +0.006] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; +0.0005 [-0.001, +0.002] ~ | share 0.81; +0.004 [-0.004, +0.012] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; +0.001 [-0.002, +0.005] ~ | share 0.81; +0.003 [-0.012, +0.019] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.0003, +0.002] ~ | share 0.85; +0.00000 [-0.009, +0.009] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [-0.0004, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.003, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.002 [-0.001, +0.005] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.003 [+0.00003, +0.005] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.001 [+0.0005, +0.002] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.008 [-0.017, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.006 [-0.017, +0.005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.014 [+0.002, +0.026] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.008 [-0.016, +0.033] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.002 [-0.009, +0.013] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.0003 [-0.001, +0.002] ~ | share 0.89; -0.002 [-0.006, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00005 [-0.0002, +0.0001] ~ | share 0.89; -0.006 [-0.018, +0.007] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.002, +0.004] ~ | share 0.81; +0.004 [-0.002, +0.011] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.002 [-0.002, +0.005] ~ | share 0.81; +0.004 [-0.013, +0.022] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.85; +0.0004 [-0.009, +0.010] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [-0.002, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.001 [-0.003, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.001 [-0.0001, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.005 [+0.002, +0.008] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.002 [+0.001, +0.003] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.00003 [-0.0001, +0.0002] ~ | share 0.89; +0.0001 [-0.004, +0.004] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; -0.0001 [-0.001, +0.0002] ~ | share 0.90; -0.001 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.0001 [-0.0001, +0.0004] ~ | share 0.81; +0.002 [-0.0001, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.0001 [-0.00000, +0.0002] ~ | share 0.81; +0.003 [+0.001, +0.006] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.00003 [-0.00003, +0.0001] ~ | share 0.86; +0.001 [-0.0004, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.00003 [-0.0004, +0.0003] ~ | share 0.88; +0.001 [-0.001, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; +0.00000 [-0.00004, +0.00005] ~ | share 0.89; -0.001 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0002 [-0.0002, +0.001] ~ | share 0.81; +0.002 [-0.001, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.0001 [-0.0002, +0.0004] ~ | share 0.81; +0.002 [+0.0004, +0.004] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0001 [-0.0001, +0.0002] ~ | share 0.85; +0.001 [+0.001, +0.002] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.003 [-0.005, -0.002] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.001 [-0.003, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; -0.007 [-0.010, -0.005] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; +0.0001 [-0.004, +0.004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; -0.003 [-0.005, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.021 [-0.087, +0.045] ~ | share 0.90; -0.003 [-0.005, -0.0001] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; -0.00001 [-0.0001, +0.0001] ~ | share 0.92; -0.001 [-0.002, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; -0.001 [-0.002, +0.0004] ~ | share 0.82; -0.005 [-0.007, -0.003] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.001 [-0.002, +0.005] ~ | share 0.82; -0.001 [-0.003, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.005 [-0.022, +0.011] ~ | share 0.87; -0.002 [-0.004, -0.001] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### ls_joint, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; -0.002 [-0.005, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; -0.001 [-0.002, +0.0003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; -0.004 [-0.005, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.001 [-0.002, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; -0.001 [-0.003, -0.0004] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; -0.002 [-0.004, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; -0.0004 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; -0.003 [-0.004, -0.002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.0004 [-0.002, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; -0.001 [-0.002, -0.0003] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.006 [-0.014, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.005 [-0.016, +0.006] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.013 [-0.002, +0.028] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.008 [-0.016, +0.032] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.003 [-0.010, +0.015] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; -0.458 [-0.617, -0.298] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.150 [-0.402, +0.102] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.114 [-0.185, -0.044] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.243 [-0.300, -0.185] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.241 [-0.374, -0.108] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.002 [-0.001, +0.004] ~ | share 0.95; -0.190 [-0.340, -0.039] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.001 [-0.002, +0.005] ~ | share 0.96; -0.087 [-0.264, +0.089] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.001 [-0.002, +0.004] ~ | share 0.88; -0.052 [-0.088, -0.016] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.0001 [-0.003, +0.003] ~ | share 0.88; -0.089 [-0.141, -0.036] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [+0.0002, +0.002] > | share 0.92; -0.104 [-0.207, -0.002] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.002 [-0.001, +0.005] ~ | share 0.95; -0.003 [-0.008, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.95; -0.005 [-0.017, +0.007] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.0001 [-0.002, +0.002] ~ | share 0.88; +0.004 [-0.005, +0.012] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.00000 [-0.003, +0.003] ~ | share 0.88; +0.004 [-0.012, +0.021] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.0004, +0.002] ~ | share 0.91; -0.0001 [-0.010, +0.010] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.001 [-0.001, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [-0.0002, +0.005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.003 [-0.001, +0.006] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.001 [+0.0003, +0.002] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.005 [-0.015, +0.005] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.006 [-0.019, +0.006] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.014 [+0.001, +0.026] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.010 [-0.016, +0.035] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.003 [-0.010, +0.016] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.001, +0.003] ~ | share 0.95; -0.002 [-0.007, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.0002, +0.0001] ~ | share 0.95; -0.006 [-0.019, +0.007] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.001, +0.003] ~ | share 0.88; +0.005 [-0.002, +0.011] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.001, +0.003] ~ | share 0.88; +0.005 [-0.014, +0.024] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.001 [-0.0004, +0.001] ~ | share 0.92; +0.0003 [-0.010, +0.011] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.0004 [-0.002, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.001 [-0.003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [+0.001, +0.003] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.005 [+0.001, +0.008] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [+0.001, +0.002] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.0001 [-0.0001, +0.0002] ~ | share 0.96; -0.0002 [-0.004, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; -0.0002 [-0.001, +0.0004] ~ | share 0.96; -0.001 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.0001 [-0.0001, +0.0002] ~ | share 0.88; +0.002 [+0.0001, +0.003] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.0002 [-0.0002, +0.001] ~ | share 0.88; +0.003 [+0.0001, +0.006] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.00002 [-0.00003, +0.0001] ~ | share 0.92; +0.001 [-0.0005, +0.002] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; +0.00001 [-0.0003, +0.0003] ~ | share 0.95; +0.001 [-0.001, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; -0.00001 [-0.00003, +0.00001] ~ | share 0.95; -0.001 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0001 [-0.0004, +0.001] ~ | share 0.88; +0.002 [-0.0005, +0.005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; +0.00002 [-0.0002, +0.0002] ~ | share 0.88; +0.002 [-0.0001, +0.005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00004 [-0.0001, +0.0002] ~ | share 0.91; +0.001 [+0.001, +0.002] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; -0.003 [-0.005, -0.001] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; -0.001 [-0.003, +0.0002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.007 [-0.009, -0.005] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.0001 [-0.004, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; -0.003 [-0.004, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.00000 [-0.00000, +0.00000] ~ | share 0.97; -0.003 [-0.006, -0.0002] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; -0.00001 [-0.0001, +0.0001] ~ | share 0.97; -0.001 [-0.002, +0.0002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; -0.0005 [-0.001, +0.0005] ~ | share 0.89; -0.005 [-0.007, -0.003] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.0005 [-0.0002, +0.001] ~ | share 0.89; -0.001 [-0.003, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.00001 [-0.0003, +0.0003] ~ | share 0.93; -0.003 [-0.004, -0.001] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### ls_joint, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; -0.008 [-0.010, -0.007] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; -0.001 [-0.002, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; -0.012 [-0.016, -0.007] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; -0.0002 [-0.005, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; -0.005 [-0.007, -0.004] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; -0.007 [-0.009, -0.006] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; -0.0004 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; -0.009 [-0.011, -0.006] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; -0.0003 [-0.005, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; -0.004 [-0.005, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.001 [-0.015, +0.013] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.00001 [-0.006, +0.006] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.025 [+0.011, +0.039] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.016 [-0.018, +0.051] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.010 [+0.001, +0.019] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.471 [-0.620, -0.322] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; -0.161 [-0.398, +0.077] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.128 [-0.220, -0.036] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.277 [-0.380, -0.174] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.259 [-0.397, -0.121] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.0003 [-0.008, +0.009] ~ | share 0.92; -0.204 [-0.325, -0.084] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; +0.0004 [-0.006, +0.007] ~ | share 0.94; -0.088 [-0.267, +0.091] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; -0.005 [-0.024, +0.015] ~ | share 0.89; -0.043 [-0.079, -0.007] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.002 [-0.006, +0.010] ~ | share 0.88; -0.089 [-0.162, -0.015] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0005 [-0.008, +0.007] ~ | share 0.91; -0.106 [-0.205, -0.007] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.003 [-0.008, +0.014] ~ | share 0.91; +0.005 [-0.005, +0.015] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.93; -0.001 [-0.007, +0.005] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; -0.005 [-0.020, +0.010] ~ | share 0.89; +0.016 [+0.006, +0.025] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.001, +0.002] ~ | share 0.88; +0.015 [-0.008, +0.037] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0003 [-0.006, +0.006] ~ | share 0.90; +0.009 [+0.002, +0.015] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.004 [+0.003, +0.005] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; +0.0003 [-0.0001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.003 [-0.0001, +0.006] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.004 [-0.003, +0.012] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.003 [+0.001, +0.005] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.003 [-0.011, +0.017] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.0003 [-0.007, +0.007] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.028 [+0.014, +0.043] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.020 [-0.015, +0.055] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.013 [+0.004, +0.022] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.011, +0.009] ~ | share 0.92; +0.008 [-0.001, +0.017] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.0001 [-0.0001, +0.0003] ~ | share 0.93; -0.001 [-0.008, +0.006] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; -0.001 [-0.015, +0.013] ~ | share 0.89; +0.019 [+0.009, +0.029] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.001 [-0.001, +0.002] ~ | share 0.88; +0.018 [-0.005, +0.041] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.0003 [-0.006, +0.005] ~ | share 0.91; +0.011 [+0.004, +0.018] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.002 [-0.00003, +0.005] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; +0.0003 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [+0.003, +0.004] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.007 [-0.002, +0.016] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.003 [+0.001, +0.006] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.00001 [-0.0003, +0.0003] ~ | share 0.92; +0.002 [-0.001, +0.005] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00005] ~ | share 0.94; +0.0004 [-0.0005, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; -0.0002 [-0.002, +0.002] ~ | share 0.89; +0.004 [+0.003, +0.004] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.0001 [-0.0003, +0.001] ~ | share 0.88; +0.006 [-0.001, +0.013] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; -0.00002 [-0.0004, +0.0004] ~ | share 0.91; +0.003 [+0.001, +0.005] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.002, +0.001] ~ | share 0.91; +0.003 [+0.002, +0.005] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.00002 [-0.0002, +0.0002] ~ | share 0.93; +0.0003 [-0.0001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; -0.0004 [-0.001, +0.0004] ~ | share 0.89; +0.003 [+0.001, +0.005] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0002, +0.0001] ~ | share 0.88; +0.004 [+0.002, +0.007] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0003 [-0.001, +0.0001] ~ | share 0.90; +0.003 [+0.002, +0.004] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; -0.011 [-0.014, -0.009] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; -0.001 [-0.002, +0.0003] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.015 [-0.021, -0.009] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.002 [-0.012, +0.007] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.007 [-0.011, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.00000 [n/a, n/a] n/a | share 0.94; -0.009 [-0.011, -0.006] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; -0.0005 [-0.002, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; -0.001 [-0.004, +0.002] ~ | share 0.90; -0.010 [-0.014, -0.007] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.0001 [-0.001, +0.001] ~ | share 0.89; -0.001 [-0.006, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.001 [-0.002, +0.001] ~ | share 0.92; -0.005 [-0.007, -0.003] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### ls_joint, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; -0.002 [-0.008, +0.004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; +0.001 [-0.002, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; -0.003 [-0.009, +0.002] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.0001 [-0.013, +0.013] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.001 [-0.006, +0.003] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; -0.002 [-0.007, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.001 [-0.002, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; -0.003 [-0.009, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.002 [-0.009, +0.004] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.002 [-0.005, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.051 [-0.305, +0.202] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.004 [-0.024, +0.016] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.023 [-0.035, +0.081] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; -0.015 [-0.119, +0.089] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.012 [-0.072, +0.049] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.320 [-0.713, +0.072] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.035 [-0.071, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.020 [-0.085, +0.046] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.146 [-0.354, +0.062] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; -0.130 [-0.245, -0.015] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.004 [-0.011, +0.020] ~ | share 0.48; -0.035 [-0.069, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; -0.0001 [-0.001, +0.001] ~ | share 0.56; -0.005 [-0.016, +0.006] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; +0.003 [-0.004, +0.010] ~ | share 0.38; -0.004 [-0.017, +0.010] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; +0.005 [-0.002, +0.012] ~ | share 0.38; -0.040 [-0.109, +0.028] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.003 [-0.001, +0.007] ~ | share 0.45; -0.021 [-0.044, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; -0.0002 [-0.002, +0.001] ~ | share 0.46; +0.005 [-0.006, +0.016] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; -0.00000 [-0.00002, +0.00002] ~ | share 0.52; +0.002 [-0.004, +0.007] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; +0.001 [-0.003, +0.005] ~ | share 0.37; +0.004 [-0.012, +0.019] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; +0.003 [-0.003, +0.010] ~ | share 0.37; -0.008 [-0.050, +0.035] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.001 [-0.001, +0.003] ~ | share 0.43; +0.001 [-0.013, +0.014] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.0003 [-0.008, +0.007] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.002 [-0.001, +0.005] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; -0.002 [-0.023, +0.018] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.004 [-0.009, +0.017] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.001 [-0.007, +0.008] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; -0.052 [-0.301, +0.198] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; -0.002 [-0.022, +0.019] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.023 [-0.038, +0.084] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.005 [-0.114, +0.104] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; -0.009 [-0.067, +0.050] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; +0.0002 [-0.001, +0.001] ~ | share 0.47; +0.004 [-0.006, +0.013] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; -0.00001 [-0.0001, +0.0001] ~ | share 0.53; +0.004 [-0.001, +0.009] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; +0.003 [-0.007, +0.013] ~ | share 0.37; +0.002 [-0.014, +0.018] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; +0.003 [-0.004, +0.010] ~ | share 0.38; -0.002 [-0.043, +0.039] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; +0.002 [-0.001, +0.004] ~ | share 0.44; +0.002 [-0.011, +0.014] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.006 [-0.001, +0.013] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.0003 [-0.003, +0.004] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.002 [-0.020, +0.015] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.008 [-0.007, +0.022] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.003 [-0.004, +0.010] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; -0.0001 [-0.0004, +0.0001] ~ | share 0.48; +0.004 [-0.001, +0.009] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.00001 [-0.00001, +0.00003] ~ | share 0.56; -0.0004 [-0.003, +0.002] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; +0.0002 [-0.0003, +0.001] ~ | share 0.38; +0.001 [-0.004, +0.006] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; -0.00000 [-0.0002, +0.0002] ~ | share 0.38; +0.004 [-0.006, +0.014] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00001 [-0.0001, +0.0001] ~ | share 0.45; +0.002 [-0.001, +0.005] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; -0.0001 [-0.0002, +0.00005] ~ | share 0.46; -0.001 [-0.007, +0.005] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; +0.00000 [-0.00003, +0.00004] ~ | share 0.52; +0.002 [+0.001, +0.004] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; +0.0002 [-0.0001, +0.001] ~ | share 0.37; -0.0001 [-0.005, +0.005] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; +0.0002 [-0.0002, +0.001] ~ | share 0.38; +0.003 [-0.004, +0.010] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.0001 [-0.00002, +0.0002] ~ | share 0.43; +0.001 [-0.002, +0.004] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; -0.003 [-0.006, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; +0.002 [-0.003, +0.008] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; -0.019 [-0.029, -0.009] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; +0.002 [-0.016, +0.019] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.005 [-0.009, -0.001] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.042 [-0.569, +0.486] ~ | share 0.50; +0.001 [-0.001, +0.004] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.002 [-0.003, +0.006] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; -0.001 [-0.005, +0.003] ~ | share 0.40; -0.009 [-0.013, -0.006] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; +0.007 [-0.016, +0.030] ~ | share 0.41; -0.002 [-0.007, +0.004] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.003 [-0.023, +0.017] ~ | share 0.47; -0.002 [-0.004, -0.0002] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |

### cov90, subset all

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; +0.001 [-0.0001, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.92; +0.0002 [+0.0002, +0.0003] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.0002 [-0.0003, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.0004 [-0.0002, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.0004 [-0.0001, +0.001] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.90; +0.0004 [+0.00002, +0.001] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.92; +0.0001 [-0.0002, +0.0005] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; +0.0004 [+0.0002, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.83; -0.00004 [-0.0004, +0.0004] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; +0.0002 [+0.0001, +0.0003] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; -0.001 [-0.004, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.0004 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; +0.003 [+0.0003, +0.006] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.02; +0.000 [+0.000, +0.000] = | share 0.81; -0.002 [-0.006, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; -0.0002 [-0.002, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.086 [-0.097, -0.075] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; -0.025 [-0.045, -0.005] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.029 [-0.037, -0.022] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.065 [-0.069, -0.062] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; -0.051 [-0.060, -0.043] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.001 [-0.002, +0.005] ~ | share 0.89; -0.032 [-0.040, -0.024] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.0002 [-0.001, +0.0003] ~ | share 0.90; -0.012 [-0.026, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.0005 [-0.004, +0.005] ~ | share 0.81; -0.014 [-0.017, -0.012] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.00005 [-0.003, +0.003] ~ | share 0.81; -0.026 [-0.029, -0.023] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0004 [-0.001, +0.002] ~ | share 0.86; -0.021 [-0.027, -0.015] < | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.0002 [-0.004, +0.005] ~ | share 0.88; +0.001 [-0.001, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00003] ~ | share 0.89; -0.001 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.02; -0.0001 [-0.003, +0.002] ~ | share 0.81; +0.0003 [-0.001, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.02; -0.0001 [-0.003, +0.002] ~ | share 0.81; +0.0003 [-0.001, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00001 [-0.001, +0.002] ~ | share 0.85; +0.0002 [-0.001, +0.001] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [+0.0002, +0.001] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.0001 [-0.0004, +0.0002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.001 [+0.001, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.001 [+0.001, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.001 [+0.001, +0.001] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.004, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.89; -0.0005 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.003 [+0.0004, +0.006] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; -0.001 [-0.004, +0.002] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.85; +0.0003 [-0.001, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.0005 [-0.001, +0.001] ~ | share 0.89; +0.001 [-0.001, +0.003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00004] ~ | share 0.89; -0.001 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.001, +0.002] ~ | share 0.81; +0.001 [+0.00000, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.0002 [-0.003, +0.002] ~ | share 0.81; +0.001 [-0.001, +0.003] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.0002 [-0.001, +0.001] ~ | share 0.85; +0.0005 [-0.001, +0.002] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.0005 [-0.0001, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.90; +0.0001 [-0.0002, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.001 [+0.001, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.81; +0.001 [+0.001, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.86; +0.001 [+0.0004, +0.001] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [+0.0001, +0.001] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0001 [-0.0001, +0.0003] ~ | share 0.90; +0.0001 [-0.0002, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.0003 [-0.0003, +0.001] ~ | share 0.81; +0.0004 [+0.0002, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.0004 [-0.0004, +0.001] ~ | share 0.81; +0.001 [+0.001, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0002 [-0.0001, +0.001] ~ | share 0.86; +0.001 [+0.0003, +0.001] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.0002 [-0.001, +0.0003] ~ | share 0.88; +0.001 [+0.0001, +0.001] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.03; +0.000 [+0.000, +0.000] = | share 0.89; -0.00005 [-0.0002, +0.0001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0002 [-0.0003, +0.001] ~ | share 0.81; +0.0003 [+0.0001, +0.001] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0004, +0.0003] ~ | share 0.81; +0.001 [+0.0003, +0.002] > | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.00001 [-0.0001, +0.0001] ~ | share 0.85; +0.0004 [+0.0002, +0.001] > | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; +0.0005 [-0.0002, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.0002 [-0.00001, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; -0.001 [-0.002, -0.001] < | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; +0.0003 [-0.0004, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.87; -0.0001 [-0.001, +0.0005] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.021 [-0.087, +0.045] ~ | share 0.90; +0.0005 [-0.0004, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.0001 [-0.0001, +0.0004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.82; +0.00003 [-0.0004, +0.0005] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.001 [-0.001, +0.003] ~ | share 0.82; -0.00000 [-0.001, +0.001] ~ | share 0.17; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.005 [-0.021, +0.010] ~ | share 0.87; +0.0002 [-0.0002, +0.0005] ~ | share 0.13; +0.000 [+0.000, +0.000] = | 5 |

### cov90, subset rev

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.97; +0.001 [-0.0001, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.97; +0.0001 [-0.00005, +0.0003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.89; -0.00002 [-0.001, +0.0005] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.0003 [-0.0003, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.0003 [-0.0002, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.97; +0.0004 [-0.0001, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.97; +0.0001 [-0.0002, +0.0005] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.89; +0.0003 [+0.0002, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; -0.00002 [-0.0003, +0.0003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.93; +0.0002 [+0.0001, +0.0003] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.004, +0.002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.003 [+0.0003, +0.006] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.002 [-0.005, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.00004 [-0.002, +0.002] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.95; -0.087 [-0.097, -0.077] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.026 [-0.047, -0.005] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.030 [-0.038, -0.023] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.067 [-0.071, -0.062] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; -0.053 [-0.061, -0.044] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.01; +0.002 [-0.003, +0.006] ~ | share 0.95; -0.033 [-0.042, -0.025] < | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.0003 [-0.001, +0.0005] ~ | share 0.96; -0.013 [-0.027, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.001 [-0.004, +0.006] ~ | share 0.88; -0.015 [-0.017, -0.012] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; -0.0003 [-0.005, +0.004] ~ | share 0.88; -0.027 [-0.030, -0.023] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0005 [-0.001, +0.002] ~ | share 0.92; -0.022 [-0.029, -0.015] < | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.0003 [-0.006, +0.006] ~ | share 0.95; +0.001 [-0.001, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00003] ~ | share 0.95; -0.001 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.0001 [-0.004, +0.004] ~ | share 0.88; +0.0002 [-0.001, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.005, +0.002] ~ | share 0.88; +0.0003 [-0.001, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0002 [-0.002, +0.002] ~ | share 0.91; +0.0002 [-0.001, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; +0.001 [+0.00003, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.0002 [-0.0003, +0.00000] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [+0.001, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [+0.0003, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.001 [+0.0005, +0.001] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.004, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.001 [-0.002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.003 [+0.0003, +0.006] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.001 [-0.003, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.0003 [-0.001, +0.002] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.001, +0.002] ~ | share 0.95; +0.001 [-0.001, +0.003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; -0.00002 [-0.0001, +0.00004] ~ | share 0.95; -0.001 [-0.003, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.001 [-0.002, +0.004] ~ | share 0.88; +0.001 [-0.0001, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; -0.001 [-0.005, +0.003] ~ | share 0.88; +0.001 [-0.0004, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0003 [-0.001, +0.002] ~ | share 0.92; +0.0004 [-0.001, +0.002] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.0004 [-0.0004, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; -0.00001 [-0.0003, +0.0003] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [+0.0003, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [+0.001, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [+0.0003, +0.001] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.01; +0.000 [+0.000, +0.000] = | share 0.96; +0.001 [+0.0001, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.01; +0.0001 [-0.0002, +0.001] ~ | share 0.96; +0.0001 [-0.0002, +0.0004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.0005 [-0.0005, +0.001] ~ | share 0.88; +0.0003 [+0.0001, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.0004 [-0.0005, +0.001] ~ | share 0.88; +0.001 [+0.0003, +0.002] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.0003 [-0.0002, +0.001] ~ | share 0.92; +0.0005 [+0.0002, +0.001] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.0002 [-0.001, +0.0003] ~ | share 0.95; +0.001 [+0.00002, +0.001] > | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.95; -0.00005 [-0.0002, +0.0001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.0003 [-0.001, +0.001] ~ | share 0.88; +0.0003 [+0.00002, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0001 [-0.0005, +0.0004] ~ | share 0.88; +0.001 [+0.0001, +0.001] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.00003 [-0.0001, +0.0002] ~ | share 0.91; +0.0004 [+0.0002, +0.001] > | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.0004 [-0.0002, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.0001 [-0.0001, +0.0002] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; -0.001 [-0.002, -0.0004] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.0003 [-0.0002, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.93; -0.0001 [-0.001, +0.0003] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.0004 [-0.001, +0.001] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [+0.000, +0.000] = | share 0.97; +0.0001 [-0.0001, +0.0004] ~ | share 0.03; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.00001 [-0.0004, +0.0004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.001 [-0.001, +0.002] ~ | share 0.89; +0.0001 [-0.001, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.0002 [-0.0003, +0.001] ~ | share 0.93; +0.0002 [-0.0002, +0.001] ~ | share 0.07; +0.000 [+0.000, +0.000] = | 5 |

### cov90, subset rev3

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.94; +0.003 [+0.001, +0.005] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.95; +0.0004 [-0.0001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00 | share 0.90; -0.001 [-0.003, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00 | share 0.89; +0.0005 [-0.0003, +0.001] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.001 [+0.00003, +0.002] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.94; +0.001 [-0.0003, +0.002] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.95; +0.0002 [-0.00003, +0.0004] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00 | share 0.90; +0.0003 [-0.001, +0.002] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00 | share 0.89; +0.001 [-0.001, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00 | share 0.92; +0.0004 [-0.0004, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; -0.001 [-0.004, +0.002] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.0003 [-0.002, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [-0.002, +0.009] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.005 [-0.010, -0.0002] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; -0.001 [-0.004, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; -0.097 [-0.110, -0.084] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.01; +0.000 [+0.000, +0.000] = | share 0.94; -0.034 [-0.051, -0.017] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; -0.042 [-0.053, -0.031] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.087 [-0.095, -0.078] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; -0.065 [-0.075, -0.054] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.012 [-0.023, +0.047] ~ | share 0.92; -0.045 [-0.051, -0.038] < | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.01; -0.002 [-0.007, +0.003] ~ | share 0.94; -0.019 [-0.033, -0.005] < | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.01; +0.012 [-0.023, +0.046] ~ | share 0.89; -0.021 [-0.028, -0.014] < | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.01; +0.003 [-0.005, +0.010] ~ | share 0.88; -0.040 [-0.048, -0.032] < | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.006 [-0.004, +0.017] ~ | share 0.91; -0.031 [-0.039, -0.023] < | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.02; +0.009 [-0.029, +0.046] ~ | share 0.91; +0.001 [-0.003, +0.005] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.003, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.01; +0.008 [-0.016, +0.031] ~ | share 0.89; +0.001 [-0.004, +0.007] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.01; -0.005 [-0.019, +0.009] ~ | share 0.88; -0.001 [-0.003, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.003 [-0.009, +0.015] ~ | share 0.90; +0.0002 [-0.002, +0.003] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.91; +0.001 [-0.002, +0.004] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.00005 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.002 [+0.001, +0.003] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [+0.0005, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.90; +0.001 [+0.0004, +0.002] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.0002 [-0.005, +0.005] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.0003 [-0.002, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.004 [-0.001, +0.009] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; -0.003 [-0.009, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.0002 [-0.003, +0.004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.02; +0.001 [-0.004, +0.007] ~ | share 0.92; +0.001 [-0.003, +0.006] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.001 [-0.004, +0.002] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.01; +0.014 [-0.017, +0.045] ~ | share 0.89; +0.002 [-0.003, +0.007] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.001 [-0.002, +0.004] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.004 [-0.004, +0.011] ~ | share 0.91; +0.001 [-0.002, +0.004] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [-0.002, +0.004] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.0001 [-0.001, +0.0004] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.002 [+0.001, +0.003] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.88; +0.002 [+0.0002, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.01; +0.000 [+0.000, +0.000] = | share 0.91; +0.001 [-0.0001, +0.002] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.92; +0.001 [-0.001, +0.003] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.94; -0.00002 [-0.0005, +0.0004] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.01; +0.005 [-0.009, +0.019] ~ | share 0.89; +0.001 [+0.0004, +0.002] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.01; +0.004 [-0.007, +0.016] ~ | share 0.88; +0.002 [+0.0001, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.01; +0.002 [-0.004, +0.009] ~ | share 0.91; +0.001 [+0.0002, +0.002] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.02; -0.001 [-0.004, +0.002] ~ | share 0.91; +0.001 [+0.0002, +0.003] > | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.93; -0.00002 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.01; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [+0.0004, +0.001] > | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.01; -0.0004 [-0.002, +0.001] ~ | share 0.88; +0.002 [+0.0002, +0.004] > | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; -0.0004 [-0.001, +0.0004] ~ | share 0.90; +0.001 [+0.001, +0.002] > | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.001 [-0.0004, +0.002] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.0002 [-0.001, +0.001] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.004 [-0.007, +0.00003] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.0004 [-0.001, +0.002] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; -0.0005 [-0.002, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; +0.000 [n/a, n/a] n/a | share 0.94; +0.0002 [-0.003, +0.003] ~ | share 0.06; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00; +0.000 [n/a, n/a] n/a | share 0.95; +0.0002 [-0.0001, +0.0005] ~ | share 0.05; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.90; -0.001 [-0.002, +0.001] ~ | share 0.10; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.89; +0.001 [-0.001, +0.003] ~ | share 0.11; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.92; +0.0001 [-0.001, +0.001] ~ | share 0.08; +0.000 [+0.000, +0.000] = | 5 |

### cov90, subset first

| A - B | cell | sets identical | sets different | no recall | n seeds |
|---|---|---|---|---|---|
| hall - ref | S6 | share 0.00 | share 0.50; +0.002 [-0.001, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | S | share 0.00 | share 0.58; +0.002 [+0.0001, +0.004] > | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.004 [+0.001, +0.007] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; +0.002 [-0.0003, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.002 [+0.001, +0.004] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S6 | share 0.00 | share 0.50; +0.001 [+0.001, +0.002] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.00004 [-0.001, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | H | share 0.00; +0.000 [n/a, n/a] n/a | share 0.40; +0.001 [-0.0003, +0.002] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | Hn | share 0.00; +0.000 [+0.000, +0.000] = | share 0.41; -0.001 [-0.003, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| hall:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; +0.0004 [-0.001, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; -0.006 [-0.027, +0.016] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.002 [-0.003, +0.007] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.004 [-0.0004, +0.009] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.37; -0.009 [-0.023, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; -0.002 [-0.009, +0.004] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; -0.066 [-0.108, -0.024] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.009 [-0.015, -0.002] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; -0.012 [-0.022, -0.003] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; -0.039 [-0.057, -0.022] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; -0.032 [-0.044, -0.019] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S6 | share 0.02; +0.003 [-0.009, +0.014] ~ | share 0.48; -0.010 [-0.019, -0.001] < | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.003 [-0.004, -0.001] < | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | H | share 0.02; -0.0001 [-0.0004, +0.0002] ~ | share 0.38; -0.004 [-0.009, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | Hn | share 0.03; +0.002 [-0.003, +0.008] ~ | share 0.38; -0.012 [-0.026, +0.002] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.001 [-0.003, +0.005] ~ | share 0.45; -0.007 [-0.012, -0.002] < | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S6 | share 0.03; -0.00000 [-0.00000, +0.00000] ~ | share 0.46; +0.002 [-0.002, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.0004 [-0.002, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | H | share 0.03; -0.0004 [-0.001, +0.001] ~ | share 0.37; +0.002 [-0.001, +0.004] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | Hn | share 0.04; +0.001 [-0.002, +0.004] ~ | share 0.37; -0.002 [-0.011, +0.007] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.0002 [-0.001, +0.001] ~ | share 0.43; +0.001 [-0.002, +0.003] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.001 [-0.001, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; +0.001 [-0.001, +0.004] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.007 [+0.005, +0.008] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.004 [-0.001, +0.009] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th - ref | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.003 [+0.002, +0.005] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.47; -0.004 [-0.025, +0.016] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; +0.003 [-0.0002, +0.007] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.006 [+0.001, +0.010] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; -0.006 [-0.021, +0.008] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl - ref | pooled(S6+S+H+Hn) | share 0.03; +0.000 [+0.000, +0.000] = | share 0.44; -0.0004 [-0.007, +0.006] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S6 | share 0.03; -0.00000 [-0.00000, +0.00000] ~ | share 0.47; +0.002 [-0.002, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | S | share 0.05; +0.000 [+0.000, +0.000] = | share 0.53; +0.0005 [-0.002, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | H | share 0.03; -0.0001 [-0.0003, +0.0001] ~ | share 0.37; +0.002 [+0.0002, +0.004] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | Hn | share 0.04; -0.0003 [-0.001, +0.001] ~ | share 0.38; -0.001 [-0.011, +0.009] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th+dl:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.03; -0.0001 [-0.0004, +0.0002] ~ | share 0.44; +0.001 [-0.002, +0.004] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.002 [-0.002, +0.006] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; +0.001 [-0.0004, +0.003] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.007 [+0.005, +0.008] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.005 [-0.002, +0.012] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1 - ref | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.004 [+0.002, +0.005] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S6 | share 0.02; +0.000 [+0.000, +0.000] = | share 0.48; +0.001 [+0.0001, +0.002] > | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | S | share 0.02; +0.000 [+0.000, +0.000] = | share 0.56; -0.0001 [-0.001, +0.001] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | H | share 0.02; +0.000 [+0.000, +0.000] = | share 0.38; +0.001 [+0.0005, +0.002] > | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | Hn | share 0.03; +0.000 [+0.000, +0.000] = | share 0.38; +0.003 [-0.002, +0.008] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th-top1:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.02; +0.000 [+0.000, +0.000] = | share 0.45; +0.001 [+0.0003, +0.002] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S6 | share 0.03; +0.000 [+0.000, +0.000] = | share 0.46; +0.001 [-0.0002, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | S | share 0.06; +0.000 [+0.000, +0.000] = | share 0.52; -0.0001 [-0.001, +0.0005] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | H | share 0.03; +0.000 [+0.000, +0.000] = | share 0.37; +0.001 [-0.0003, +0.003] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | Hn | share 0.04; +0.000 [+0.000, +0.000] = | share 0.38; +0.003 [-0.0002, +0.006] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| oracle-th:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.04; +0.000 [+0.000, +0.000] = | share 0.43; +0.001 [+0.0002, +0.002] > | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S6 | share 0.00; +0.000 [+0.000, +0.000] = | share 0.50; +0.002 [-0.001, +0.005] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | S | share 0.00 | share 0.58; +0.002 [-0.0004, +0.004] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; -0.004 [-0.008, -0.0002] < | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | Hn | share 0.01; +0.000 [+0.000, +0.000] = | share 0.41; +0.0003 [-0.004, +0.005] ~ | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd - ref | pooled(S6+S+H+Hn) | share 0.00; +0.000 [+0.000, +0.000] = | share 0.47; -0.0001 [-0.002, +0.002] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S6 | share 0.00; -0.042 [-0.571, +0.488] ~ | share 0.50; +0.001 [-0.0003, +0.003] ~ | share 0.50; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | S | share 0.00 | share 0.58; +0.0001 [-0.0002, +0.0005] ~ | share 0.42; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | H | share 0.00; +0.000 [+0.000, +0.000] = | share 0.40; +0.0003 [-0.001, +0.001] ~ | share 0.60; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | Hn | share 0.01; +0.004 [-0.007, +0.014] ~ | share 0.41; -0.002 [-0.003, -0.0004] < | share 0.59; +0.000 [+0.000, +0.000] = | 5 |
| rnd:M1 - ref:M1 | pooled(S6+S+H+Hn) | share 0.00; -0.002 [-0.022, +0.019] ~ | share 0.47; +0.00002 [-0.001, +0.001] ~ | share 0.53; +0.000 [+0.000, +0.000] = | 5 |
