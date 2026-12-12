# Version v4o (retrieval diagnostics; oracle heads are DIAGNOSTIC ORACLES that read the true regime quantities)

Runs: S6: figs\recall\s02\v4o\S6 (profile p4oS6, version v4o, code 466af41, 30 of 30 jobs); S: figs\recall\s02\v4o\S (profile p4oS, version v4o, code 466af41, 30 of 30 jobs); H: figs\recall\s02\v4o\H (profile p4oH, version v4o, code 466af41, 30 of 30 jobs); Hn: figs\recall\s02\v4o\Hn (profile p4oHn, version v4o, code 466af41, 30 of 30 jobs).
Seeds: 10, 11, 12, 13, 14.  Version line: v4o (docs/notes/recall_versions.md).

Every job of every folder is finished, of version v4o, every job of a cell has the same heads, and every stream has the columns the tables read.

Heads in each cell: S6: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; S: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; H: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; Hn: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1.

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:   PS                the restart baseline of the cell (the local learner);  off  the disabled head (no recall);   ref               the particle fused head with the response (mean-curve) retrieval: theta prior and discrepancy from                     the entrances the response rule retains (":e0.45:tfp", the method; the reference of every pair);   flat              flat theta prior, discrepancy borrowed (":e0.45:tfpflat");   oracle-th         DIAGNOSTIC ORACLE: theta prior from the k_t entrances nearest in the true theta (ret_theta otheta);   oracle-dl         DIAGNOSTIC ORACLE: discrepancy from the k_t entrances nearest in the true discrepancy (odelta);   oracle-th+dl      both;  "-top1" (ret_sel top1): the single nearest entrance instead of k_t;   rnd               control: theta prior from k_t entrances drawn at random from all candidates (equal weights);   hall              control: theta prior from all candidate entrances (equal weights);   wend              control: window-end prior (the smoothed laws at the batches aligned with t, only batch t absorbed);   ":M1"             mixture with the local learner (else hard decision). Every oracle and control head searches as ref (the same Q_t, decisions, recall timing and M1 start weight) and uses its random positions (common random numbers).  The theta of a hard particle head never reads its discrepancy: oracle-dl and oracle-dl-top1 have ref's theta in every row (theta_filt, theta_hat, th_lo90 and th_hi90 compared directly; checks.md). Metrics (row of batch t = the state after batch t - 1, summarize_v4): theta_err, th_cov90, th_w90, rmse_f, ls_joint, cov90.  Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4: after 1 to 3 batches) | first (first visits of a regime, segments after the first: no earlier segment of the true regime; its own earlier batches can still be candidates when the detected boundaries differ from the true ones, e.g. after a spurious restart inside the visit; retrieval.md gives the share of such search steps). Levels and paired differences A - B (B = ref for the oracle and control heads, also rnd / hall / ref - flat and ref - PS; the same with ":M1"): rows of A and B of the same stream and batch with a value of both; per stream the mean, per seed the mean over its streams, then mean and 95% t interval over the seeds; pooled: per seed the mean over the cells (summarize_v4.aggregate).  Split of a difference by the retrieval at the governing search step (raw column o_same of the oracle / random head: the search step that built the recalled learner of the row): no recall (the head's row has recall_on != 1) | sets identical (recall, o_same 1: the entrances and weights of theta prior and discrepancy are the response rule's; for a hard head the row equals ref's) | different (recall, o_same 0); share of the rows and mean [CI] per state. Retrieval (retrieval.md; the oracle diagnostics columns of ref's retrieval rows, every search step with candidates, and of the oracle / random heads' rows at the same step): share of the steps with a candidate of the current true regime (retr column any_reg), disagreement of the response-nearest entrance with the true-theta- / true-discrepancy-nearest (entrance, regime), true distances d_theta (theta units) and d_delta (L2 on [0, 1]) of the response top 1, the best candidate, the q-weighted response set, the oracle set with the response weights, the random set (rnd's theta-prior entrances; its d_delta from the evaluation-only column o_th_ddl) and all candidates; subsets all | rev | rev3 (search steps at the batches n_true 1-3 of a revisit: they build the learners of the rev3 rows) | first, at all steps with candidates and at the matched ones. Decision (decision.md): oracle - ref for theta_err and rmse_f on rev3 (and all); ref - rnd ("response - random") and ref - hall ("response - all-history"); call by the interval only: "gain" (upper end < 0: the first-named head is better), "no gain" (lower end >= 0, or identical: 0 in every seed), "too wide" (contains 0).

## Decision: mean [95% t-CI] over seeds; call by the interval only: gain (upper end < 0: the first-named head is better), no gain (lower end >= 0, or identical), too wide (contains 0).  Block 1: oracle - response (ref); block 2: response - random (ref - rnd) and response - all-history (ref - hall).

### oracle - response

| pair | metric | subset | cell | mean [95% CI] | call | n rows | n seeds |
|---|---|---|---|---|---|---|---|
| oracle-th - ref | theta_err | rev3 | S6 | -0.006 [-0.008, -0.003] | gain | 6300 | 5 |
| oracle-th - ref | theta_err | rev3 | S | -0.001 [-0.002, -0.001] | gain | 6300 | 5 |
| oracle-th - ref | theta_err | rev3 | H | -0.010 [-0.012, -0.009] | gain | 6300 | 5 |
| oracle-th - ref | theta_err | rev3 | Hn | -0.007 [-0.009, -0.004] | gain | 6300 | 5 |
| oracle-th - ref | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | gain | 25200 | 5 |
| oracle-th - ref | theta_err | all | S6 | -0.002 [-0.004, -0.001] | gain | 32820 | 5 |
| oracle-th - ref | theta_err | all | S | -0.0004 [-0.001, -0.0002] | gain | 32820 | 5 |
| oracle-th - ref | theta_err | all | H | -0.005 [-0.005, -0.004] | gain | 32820 | 5 |
| oracle-th - ref | theta_err | all | Hn | -0.004 [-0.006, -0.002] | gain | 32820 | 5 |
| oracle-th - ref | theta_err | all | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | gain | 131280 | 5 |
| oracle-th - ref | rmse_f | rev3 | S6 | -0.004 [-0.005, -0.002] | gain | 6300 | 5 |
| oracle-th - ref | rmse_f | rev3 | S | -0.001 [-0.001, -0.0003] | gain | 6300 | 5 |
| oracle-th - ref | rmse_f | rev3 | H | -0.009 [-0.010, -0.008] | gain | 6300 | 5 |
| oracle-th - ref | rmse_f | rev3 | Hn | -0.004 [-0.006, -0.003] | gain | 6300 | 5 |
| oracle-th - ref | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.004] | gain | 25200 | 5 |
| oracle-th - ref | rmse_f | all | S6 | -0.001 [-0.002, -0.001] | gain | 32850 | 5 |
| oracle-th - ref | rmse_f | all | S | -0.0002 [-0.001, +0.00003] | too wide | 32850 | 5 |
| oracle-th - ref | rmse_f | all | H | -0.004 [-0.004, -0.003] | gain | 32850 | 5 |
| oracle-th - ref | rmse_f | all | Hn | -0.002 [-0.002, -0.001] | gain | 32850 | 5 |
| oracle-th - ref | rmse_f | all | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | gain | 131400 | 5 |
| oracle-dl - ref | theta_err | rev3 | S6 | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl - ref | theta_err | rev3 | S | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl - ref | theta_err | rev3 | H | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl - ref | theta_err | rev3 | Hn | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl - ref | theta_err | rev3 | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 25200 | 5 |
| oracle-dl - ref | theta_err | all | S6 | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl - ref | theta_err | all | S | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl - ref | theta_err | all | H | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl - ref | theta_err | all | Hn | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl - ref | theta_err | all | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 131280 | 5 |
| oracle-dl - ref | rmse_f | rev3 | S6 | -0.008 [-0.012, -0.004] | gain | 6300 | 5 |
| oracle-dl - ref | rmse_f | rev3 | S | -0.002 [-0.003, -0.0005] | gain | 6300 | 5 |
| oracle-dl - ref | rmse_f | rev3 | H | -0.021 [-0.025, -0.017] | gain | 6300 | 5 |
| oracle-dl - ref | rmse_f | rev3 | Hn | -0.012 [-0.014, -0.011] | gain | 6300 | 5 |
| oracle-dl - ref | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.011 [-0.012, -0.010] | gain | 25200 | 5 |
| oracle-dl - ref | rmse_f | all | S6 | -0.005 [-0.007, -0.003] | gain | 32850 | 5 |
| oracle-dl - ref | rmse_f | all | S | -0.001 [-0.002, -0.00004] | gain | 32850 | 5 |
| oracle-dl - ref | rmse_f | all | H | -0.014 [-0.017, -0.011] | gain | 32850 | 5 |
| oracle-dl - ref | rmse_f | all | Hn | -0.008 [-0.011, -0.004] | gain | 32850 | 5 |
| oracle-dl - ref | rmse_f | all | pooled(S6+S+H+Hn) | -0.007 [-0.008, -0.006] | gain | 131400 | 5 |
| oracle-th+dl - ref | theta_err | rev3 | S6 | -0.006 [-0.008, -0.003] | gain | 6300 | 5 |
| oracle-th+dl - ref | theta_err | rev3 | S | -0.001 [-0.002, -0.001] | gain | 6300 | 5 |
| oracle-th+dl - ref | theta_err | rev3 | H | -0.010 [-0.012, -0.009] | gain | 6300 | 5 |
| oracle-th+dl - ref | theta_err | rev3 | Hn | -0.007 [-0.009, -0.004] | gain | 6300 | 5 |
| oracle-th+dl - ref | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | gain | 25200 | 5 |
| oracle-th+dl - ref | theta_err | all | S6 | -0.002 [-0.004, -0.001] | gain | 32820 | 5 |
| oracle-th+dl - ref | theta_err | all | S | -0.0004 [-0.001, -0.0002] | gain | 32820 | 5 |
| oracle-th+dl - ref | theta_err | all | H | -0.005 [-0.005, -0.004] | gain | 32820 | 5 |
| oracle-th+dl - ref | theta_err | all | Hn | -0.004 [-0.006, -0.002] | gain | 32820 | 5 |
| oracle-th+dl - ref | theta_err | all | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | gain | 131280 | 5 |
| oracle-th+dl - ref | rmse_f | rev3 | S6 | -0.011 [-0.017, -0.005] | gain | 6300 | 5 |
| oracle-th+dl - ref | rmse_f | rev3 | S | -0.003 [-0.004, -0.001] | gain | 6300 | 5 |
| oracle-th+dl - ref | rmse_f | rev3 | H | -0.028 [-0.032, -0.024] | gain | 6300 | 5 |
| oracle-th+dl - ref | rmse_f | rev3 | Hn | -0.017 [-0.019, -0.014] | gain | 6300 | 5 |
| oracle-th+dl - ref | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.015 [-0.017, -0.013] | gain | 25200 | 5 |
| oracle-th+dl - ref | rmse_f | all | S6 | -0.006 [-0.008, -0.004] | gain | 32850 | 5 |
| oracle-th+dl - ref | rmse_f | all | S | -0.001 [-0.002, -0.0004] | gain | 32850 | 5 |
| oracle-th+dl - ref | rmse_f | all | H | -0.017 [-0.020, -0.014] | gain | 32850 | 5 |
| oracle-th+dl - ref | rmse_f | all | Hn | -0.010 [-0.013, -0.006] | gain | 32850 | 5 |
| oracle-th+dl - ref | rmse_f | all | pooled(S6+S+H+Hn) | -0.008 [-0.010, -0.007] | gain | 131400 | 5 |
| oracle-th-top1 - ref | theta_err | rev3 | S6 | -0.003 [-0.006, -0.001] | gain | 6300 | 5 |
| oracle-th-top1 - ref | theta_err | rev3 | S | -0.001 [-0.002, -0.0004] | gain | 6300 | 5 |
| oracle-th-top1 - ref | theta_err | rev3 | H | -0.009 [-0.011, -0.008] | gain | 6300 | 5 |
| oracle-th-top1 - ref | theta_err | rev3 | Hn | -0.009 [-0.012, -0.006] | gain | 6300 | 5 |
| oracle-th-top1 - ref | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | gain | 25200 | 5 |
| oracle-th-top1 - ref | theta_err | all | S6 | -0.002 [-0.005, +0.001] | too wide | 32820 | 5 |
| oracle-th-top1 - ref | theta_err | all | S | -0.0004 [-0.001, -0.0003] | gain | 32820 | 5 |
| oracle-th-top1 - ref | theta_err | all | H | -0.004 [-0.005, -0.004] | gain | 32820 | 5 |
| oracle-th-top1 - ref | theta_err | all | Hn | -0.005 [-0.006, -0.003] | gain | 32820 | 5 |
| oracle-th-top1 - ref | theta_err | all | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.002] | gain | 131280 | 5 |
| oracle-th-top1 - ref | rmse_f | rev3 | S6 | -0.003 [-0.005, -0.001] | gain | 6300 | 5 |
| oracle-th-top1 - ref | rmse_f | rev3 | S | -0.001 [-0.002, -0.0004] | gain | 6300 | 5 |
| oracle-th-top1 - ref | rmse_f | rev3 | H | -0.008 [-0.010, -0.007] | gain | 6300 | 5 |
| oracle-th-top1 - ref | rmse_f | rev3 | Hn | -0.004 [-0.006, -0.002] | gain | 6300 | 5 |
| oracle-th-top1 - ref | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | gain | 25200 | 5 |
| oracle-th-top1 - ref | rmse_f | all | S6 | -0.001 [-0.002, -0.001] | gain | 32850 | 5 |
| oracle-th-top1 - ref | rmse_f | all | S | -0.0004 [-0.001, -0.0002] | gain | 32850 | 5 |
| oracle-th-top1 - ref | rmse_f | all | H | -0.004 [-0.004, -0.003] | gain | 32850 | 5 |
| oracle-th-top1 - ref | rmse_f | all | Hn | -0.002 [-0.003, -0.001] | gain | 32850 | 5 |
| oracle-th-top1 - ref | rmse_f | all | pooled(S6+S+H+Hn) | -0.002 [-0.002, -0.001] | gain | 131400 | 5 |
| oracle-dl-top1 - ref | theta_err | rev3 | S6 | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl-top1 - ref | theta_err | rev3 | S | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl-top1 - ref | theta_err | rev3 | H | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl-top1 - ref | theta_err | rev3 | Hn | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 6300 | 5 |
| oracle-dl-top1 - ref | theta_err | rev3 | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 25200 | 5 |
| oracle-dl-top1 - ref | theta_err | all | S6 | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl-top1 - ref | theta_err | all | S | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl-top1 - ref | theta_err | all | H | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl-top1 - ref | theta_err | all | Hn | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 32820 | 5 |
| oracle-dl-top1 - ref | theta_err | all | pooled(S6+S+H+Hn) | +0.000 [+0.000, +0.000] | no gain (identical: 0 in every seed) | 131280 | 5 |
| oracle-dl-top1 - ref | rmse_f | rev3 | S6 | +0.027 [+0.017, +0.037] | no gain | 6300 | 5 |
| oracle-dl-top1 - ref | rmse_f | rev3 | S | +0.011 [+0.003, +0.018] | no gain | 6300 | 5 |
| oracle-dl-top1 - ref | rmse_f | rev3 | H | +0.005 [-0.003, +0.013] | too wide | 6300 | 5 |
| oracle-dl-top1 - ref | rmse_f | rev3 | Hn | +0.020 [+0.014, +0.026] | no gain | 6300 | 5 |
| oracle-dl-top1 - ref | rmse_f | rev3 | pooled(S6+S+H+Hn) | +0.016 [+0.011, +0.021] | no gain | 25200 | 5 |
| oracle-dl-top1 - ref | rmse_f | all | S6 | +0.021 [+0.017, +0.025] | no gain | 32850 | 5 |
| oracle-dl-top1 - ref | rmse_f | all | S | +0.003 [-0.001, +0.008] | too wide | 32850 | 5 |
| oracle-dl-top1 - ref | rmse_f | all | H | +0.001 [-0.003, +0.006] | too wide | 32850 | 5 |
| oracle-dl-top1 - ref | rmse_f | all | Hn | +0.014 [+0.008, +0.020] | no gain | 32850 | 5 |
| oracle-dl-top1 - ref | rmse_f | all | pooled(S6+S+H+Hn) | +0.010 [+0.007, +0.013] | no gain | 131400 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | rev3 | S6 | -0.003 [-0.004, -0.002] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | rev3 | S | -0.001 [-0.001, -0.001] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | rev3 | H | -0.006 [-0.008, -0.004] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | rev3 | Hn | -0.009 [-0.012, -0.006] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.004] | gain | 25200 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | all | S6 | -0.001 [-0.002, -0.001] | gain | 32820 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | all | S | -0.0003 [-0.0004, -0.0001] | gain | 32820 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | all | H | -0.003 [-0.003, -0.002] | gain | 32820 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | all | Hn | -0.004 [-0.005, -0.003] | gain | 32820 | 5 |
| oracle-th:M1 - ref:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | gain | 131280 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | rev3 | S6 | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | rev3 | S | -0.001 [-0.001, -0.0002] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | rev3 | H | -0.006 [-0.007, -0.005] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | rev3 | Hn | -0.003 [-0.004, -0.002] | gain | 6300 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.003] | gain | 25200 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | all | S6 | -0.001 [-0.001, -0.0005] | gain | 32850 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | all | S | -0.0001 [-0.0002, -0.00003] | gain | 32850 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | all | H | -0.002 [-0.003, -0.002] | gain | 32850 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | all | Hn | -0.001 [-0.002, -0.001] | gain | 32850 | 5 |
| oracle-th:M1 - ref:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | gain | 131400 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | rev3 | S6 | +0.001 [-0.0005, +0.003] | too wide | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | rev3 | S | +0.0001 [+0.00005, +0.0002] | no gain | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | rev3 | H | +0.0003 [-0.001, +0.002] | too wide | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | rev3 | Hn | +0.0004 [-0.005, +0.006] | too wide | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | +0.0005 [-0.001, +0.002] | too wide | 25200 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | all | S6 | -0.0002 [-0.002, +0.001] | too wide | 32820 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | all | S | +0.00001 [-0.00004, +0.0001] | too wide | 32820 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | all | H | -0.001 [-0.001, -0.0003] | gain | 32820 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | all | Hn | -0.00000 [-0.003, +0.003] | too wide | 32820 | 5 |
| oracle-dl:M1 - ref:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.0002 [-0.001, +0.0003] | too wide | 131280 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | rev3 | S6 | -0.006 [-0.009, -0.003] | gain | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | rev3 | S | -0.001 [-0.003, -0.0004] | gain | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | rev3 | H | -0.014 [-0.018, -0.010] | gain | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | rev3 | Hn | -0.011 [-0.012, -0.010] | gain | 6300 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.008 [-0.009, -0.007] | gain | 25200 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | all | S6 | -0.003 [-0.005, -0.002] | gain | 32850 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | all | S | -0.001 [-0.001, -0.0004] | gain | 32850 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | all | H | -0.008 [-0.010, -0.006] | gain | 32850 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | all | Hn | -0.007 [-0.009, -0.004] | gain | 32850 | 5 |
| oracle-dl:M1 - ref:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.005 [-0.005, -0.004] | gain | 131400 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | rev3 | S6 | -0.002 [-0.004, -0.0003] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | rev3 | S | -0.001 [-0.001, -0.001] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | rev3 | H | -0.006 [-0.009, -0.002] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | rev3 | Hn | -0.007 [-0.011, -0.003] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | gain | 25200 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | all | S6 | -0.002 [-0.004, +0.001] | too wide | 32820 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | all | S | -0.0003 [-0.0004, -0.0001] | gain | 32820 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | all | H | -0.003 [-0.004, -0.003] | gain | 32820 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | all | Hn | -0.004 [-0.006, -0.002] | gain | 32820 | 5 |
| oracle-th+dl:M1 - ref:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | gain | 131280 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | rev3 | S6 | -0.008 [-0.011, -0.005] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | rev3 | S | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | rev3 | H | -0.019 [-0.023, -0.016] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | rev3 | Hn | -0.014 [-0.016, -0.013] | gain | 6300 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.011 [-0.012, -0.009] | gain | 25200 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | all | S6 | -0.004 [-0.006, -0.003] | gain | 32850 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | all | S | -0.001 [-0.001, -0.001] | gain | 32850 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | all | H | -0.010 [-0.012, -0.009] | gain | 32850 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | all | Hn | -0.008 [-0.011, -0.005] | gain | 32850 | 5 |
| oracle-th+dl:M1 - ref:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.005] | gain | 131400 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | rev3 | S6 | -0.001 [-0.003, +0.001] | too wide | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | rev3 | S | -0.001 [-0.001, -0.0002] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | rev3 | H | -0.005 [-0.007, -0.004] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | rev3 | Hn | -0.010 [-0.016, -0.005] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.004 [-0.006, -0.003] | gain | 25200 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | all | S6 | -0.001 [-0.003, +0.001] | too wide | 32820 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | all | S | -0.0003 [-0.0003, -0.0002] | gain | 32820 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | all | H | -0.002 [-0.003, -0.002] | gain | 32820 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | all | Hn | -0.005 [-0.006, -0.004] | gain | 32820 | 5 |
| oracle-th-top1:M1 - ref:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | gain | 131280 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | rev3 | S6 | -0.002 [-0.003, -0.0001] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | rev3 | S | -0.001 [-0.001, -0.00003] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | rev3 | H | -0.006 [-0.007, -0.005] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | rev3 | Hn | -0.003 [-0.005, -0.002] | gain | 6300 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | gain | 25200 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | all | S6 | -0.001 [-0.001, -0.0003] | gain | 32850 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | all | S | -0.0002 [-0.0004, -0.00003] | gain | 32850 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | all | H | -0.002 [-0.003, -0.002] | gain | 32850 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | all | Hn | -0.002 [-0.002, -0.001] | gain | 32850 | 5 |
| oracle-th-top1:M1 - ref:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.001 [-0.001, -0.001] | gain | 131400 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | rev3 | S6 | +0.004 [-0.004, +0.012] | too wide | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | rev3 | S | +0.001 [-0.001, +0.002] | too wide | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | rev3 | H | +0.005 [+0.002, +0.008] | no gain | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | rev3 | Hn | +0.009 [+0.007, +0.011] | no gain | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | +0.005 [+0.002, +0.008] | no gain | 25200 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | all | S6 | +0.006 [-0.001, +0.013] | too wide | 32820 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | all | S | +0.001 [-0.001, +0.003] | too wide | 32820 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | all | H | +0.002 [+0.001, +0.003] | no gain | 32820 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | all | Hn | +0.011 [+0.008, +0.015] | no gain | 32820 | 5 |
| oracle-dl-top1:M1 - ref:M1 | theta_err | all | pooled(S6+S+H+Hn) | +0.005 [+0.003, +0.007] | no gain | 131280 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | rev3 | S6 | +0.009 [+0.003, +0.015] | no gain | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | rev3 | S | +0.006 [+0.00003, +0.011] | no gain | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | rev3 | H | +0.001 [-0.004, +0.006] | too wide | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | rev3 | Hn | +0.006 [-0.0001, +0.012] | too wide | 6300 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | +0.005 [+0.001, +0.010] | no gain | 25200 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | all | S6 | +0.002 [-0.001, +0.006] | too wide | 32850 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | all | S | +0.001 [-0.003, +0.004] | too wide | 32850 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | all | H | -0.003 [-0.004, -0.001] | gain | 32850 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | all | Hn | +0.001 [-0.003, +0.005] | too wide | 32850 | 5 |
| oracle-dl-top1:M1 - ref:M1 | rmse_f | all | pooled(S6+S+H+Hn) | +0.0003 [-0.002, +0.003] | too wide | 131400 | 5 |

### response - random

| pair | metric | subset | cell | mean [95% CI] | call | n rows | n seeds |
|---|---|---|---|---|---|---|---|
| ref - rnd | theta_err | rev3 | S6 | -0.013 [-0.017, -0.008] | gain | 6300 | 5 |
| ref - rnd | theta_err | rev3 | S | -0.003 [-0.004, -0.001] | gain | 6300 | 5 |
| ref - rnd | theta_err | rev3 | H | -0.040 [-0.047, -0.034] | gain | 6300 | 5 |
| ref - rnd | theta_err | rev3 | Hn | -0.0003 [-0.004, +0.003] | too wide | 6300 | 5 |
| ref - rnd | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.014 [-0.017, -0.011] | gain | 25200 | 5 |
| ref - rnd | theta_err | all | S6 | -0.005 [-0.009, -0.002] | gain | 32820 | 5 |
| ref - rnd | theta_err | all | S | -0.001 [-0.001, -0.0004] | gain | 32820 | 5 |
| ref - rnd | theta_err | all | H | -0.018 [-0.022, -0.014] | gain | 32820 | 5 |
| ref - rnd | theta_err | all | Hn | +0.001 [-0.001, +0.003] | too wide | 32820 | 5 |
| ref - rnd | theta_err | all | pooled(S6+S+H+Hn) | -0.006 [-0.007, -0.004] | gain | 131280 | 5 |
| ref - rnd | rmse_f | rev3 | S6 | -0.008 [-0.009, -0.007] | gain | 6300 | 5 |
| ref - rnd | rmse_f | rev3 | S | -0.002 [-0.002, -0.001] | gain | 6300 | 5 |
| ref - rnd | rmse_f | rev3 | H | -0.028 [-0.037, -0.019] | gain | 6300 | 5 |
| ref - rnd | rmse_f | rev3 | Hn | -0.003 [-0.005, -0.002] | gain | 6300 | 5 |
| ref - rnd | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.010 [-0.013, -0.008] | gain | 25200 | 5 |
| ref - rnd | rmse_f | all | S6 | -0.003 [-0.004, -0.003] | gain | 32850 | 5 |
| ref - rnd | rmse_f | all | S | -0.0004 [-0.001, -0.0002] | gain | 32850 | 5 |
| ref - rnd | rmse_f | all | H | -0.011 [-0.014, -0.008] | gain | 32850 | 5 |
| ref - rnd | rmse_f | all | Hn | -0.001 [-0.002, -0.001] | gain | 32850 | 5 |
| ref - rnd | rmse_f | all | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.003] | gain | 131400 | 5 |
| ref:M1 - rnd:M1 | theta_err | rev3 | S6 | -0.008 [-0.010, -0.006] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | theta_err | rev3 | S | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | theta_err | rev3 | H | -0.028 [-0.036, -0.020] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | theta_err | rev3 | Hn | +0.002 [-0.001, +0.005] | too wide | 6300 | 5 |
| ref:M1 - rnd:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.009 [-0.011, -0.007] | gain | 25200 | 5 |
| ref:M1 - rnd:M1 | theta_err | all | S6 | -0.003 [-0.005, -0.001] | gain | 32820 | 5 |
| ref:M1 - rnd:M1 | theta_err | all | S | -0.001 [-0.001, -0.0003] | gain | 32820 | 5 |
| ref:M1 - rnd:M1 | theta_err | all | H | -0.012 [-0.016, -0.007] | gain | 32820 | 5 |
| ref:M1 - rnd:M1 | theta_err | all | Hn | +0.002 [+0.001, +0.003] | no gain | 32820 | 5 |
| ref:M1 - rnd:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.003 [-0.005, -0.002] | gain | 131280 | 5 |
| ref:M1 - rnd:M1 | rmse_f | rev3 | S6 | -0.005 [-0.006, -0.004] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | rmse_f | rev3 | S | -0.001 [-0.001, -0.001] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | rmse_f | rev3 | H | -0.019 [-0.026, -0.013] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | rmse_f | rev3 | Hn | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| ref:M1 - rnd:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.007 [-0.009, -0.005] | gain | 25200 | 5 |
| ref:M1 - rnd:M1 | rmse_f | all | S6 | -0.002 [-0.002, -0.001] | gain | 32850 | 5 |
| ref:M1 - rnd:M1 | rmse_f | all | S | -0.0003 [-0.0004, -0.0002] | gain | 32850 | 5 |
| ref:M1 - rnd:M1 | rmse_f | all | H | -0.007 [-0.009, -0.005] | gain | 32850 | 5 |
| ref:M1 - rnd:M1 | rmse_f | all | Hn | -0.001 [-0.002, -0.0005] | gain | 32850 | 5 |
| ref:M1 - rnd:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.003 [-0.003, -0.002] | gain | 131400 | 5 |

### response - all-history

| pair | metric | subset | cell | mean [95% CI] | call | n rows | n seeds |
|---|---|---|---|---|---|---|---|
| ref - hall | theta_err | rev3 | S6 | -0.011 [-0.013, -0.009] | gain | 6300 | 5 |
| ref - hall | theta_err | rev3 | S | -0.001 [-0.002, -0.001] | gain | 6300 | 5 |
| ref - hall | theta_err | rev3 | H | -0.034 [-0.041, -0.028] | gain | 6300 | 5 |
| ref - hall | theta_err | rev3 | Hn | -0.004 [-0.007, -0.001] | gain | 6300 | 5 |
| ref - hall | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.013 [-0.014, -0.011] | gain | 25200 | 5 |
| ref - hall | theta_err | all | S6 | -0.005 [-0.006, -0.003] | gain | 32820 | 5 |
| ref - hall | theta_err | all | S | -0.0004 [-0.001, -0.0002] | gain | 32820 | 5 |
| ref - hall | theta_err | all | H | -0.014 [-0.018, -0.010] | gain | 32820 | 5 |
| ref - hall | theta_err | all | Hn | -0.001 [-0.002, -0.0002] | gain | 32820 | 5 |
| ref - hall | theta_err | all | pooled(S6+S+H+Hn) | -0.005 [-0.006, -0.004] | gain | 131280 | 5 |
| ref - hall | rmse_f | rev3 | S6 | -0.006 [-0.007, -0.005] | gain | 6300 | 5 |
| ref - hall | rmse_f | rev3 | S | -0.001 [-0.001, -0.001] | gain | 6300 | 5 |
| ref - hall | rmse_f | rev3 | H | -0.025 [-0.034, -0.017] | gain | 6300 | 5 |
| ref - hall | rmse_f | rev3 | Hn | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| ref - hall | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.009 [-0.011, -0.007] | gain | 25200 | 5 |
| ref - hall | rmse_f | all | S6 | -0.002 [-0.003, -0.002] | gain | 32850 | 5 |
| ref - hall | rmse_f | all | S | -0.0002 [-0.0005, +0.00000] | too wide | 32850 | 5 |
| ref - hall | rmse_f | all | H | -0.010 [-0.013, -0.007] | gain | 32850 | 5 |
| ref - hall | rmse_f | all | Hn | -0.001 [-0.001, -0.001] | gain | 32850 | 5 |
| ref - hall | rmse_f | all | pooled(S6+S+H+Hn) | -0.003 [-0.004, -0.003] | gain | 131400 | 5 |
| ref:M1 - hall:M1 | theta_err | rev3 | S6 | -0.008 [-0.009, -0.006] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | theta_err | rev3 | S | -0.001 [-0.002, -0.0005] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | theta_err | rev3 | H | -0.024 [-0.033, -0.016] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | theta_err | rev3 | Hn | -0.003 [-0.005, -0.001] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | theta_err | rev3 | pooled(S6+S+H+Hn) | -0.009 [-0.011, -0.007] | gain | 25200 | 5 |
| ref:M1 - hall:M1 | theta_err | all | S6 | -0.003 [-0.004, -0.002] | gain | 32820 | 5 |
| ref:M1 - hall:M1 | theta_err | all | S | -0.0003 [-0.001, -0.0002] | gain | 32820 | 5 |
| ref:M1 - hall:M1 | theta_err | all | H | -0.010 [-0.014, -0.006] | gain | 32820 | 5 |
| ref:M1 - hall:M1 | theta_err | all | Hn | -0.001 [-0.002, +0.0002] | too wide | 32820 | 5 |
| ref:M1 - hall:M1 | theta_err | all | pooled(S6+S+H+Hn) | -0.004 [-0.005, -0.002] | gain | 131280 | 5 |
| ref:M1 - hall:M1 | rmse_f | rev3 | S6 | -0.004 [-0.005, -0.004] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | rmse_f | rev3 | S | -0.001 [-0.001, -0.001] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | rmse_f | rev3 | H | -0.018 [-0.024, -0.012] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | rmse_f | rev3 | Hn | -0.002 [-0.003, -0.001] | gain | 6300 | 5 |
| ref:M1 - hall:M1 | rmse_f | rev3 | pooled(S6+S+H+Hn) | -0.006 [-0.008, -0.004] | gain | 25200 | 5 |
| ref:M1 - hall:M1 | rmse_f | all | S6 | -0.002 [-0.002, -0.001] | gain | 32850 | 5 |
| ref:M1 - hall:M1 | rmse_f | all | S | -0.0002 [-0.0002, -0.0001] | gain | 32850 | 5 |
| ref:M1 - hall:M1 | rmse_f | all | H | -0.006 [-0.008, -0.004] | gain | 32850 | 5 |
| ref:M1 - hall:M1 | rmse_f | all | Hn | -0.001 [-0.001, -0.0004] | gain | 32850 | 5 |
| ref:M1 - hall:M1 | rmse_f | all | pooled(S6+S+H+Hn) | -0.002 [-0.003, -0.002] | gain | 131400 | 5 |
