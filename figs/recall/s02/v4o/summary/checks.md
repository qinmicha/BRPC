# Version v4o (retrieval diagnostics; oracle heads are DIAGNOSTIC ORACLES that read the true regime quantities)

Runs: S6: figs\recall\s02\v4o\S6 (profile p4oS6, version v4o, code 466af41, 30 of 30 jobs); S: figs\recall\s02\v4o\S (profile p4oS, version v4o, code 466af41, 30 of 30 jobs); H: figs\recall\s02\v4o\H (profile p4oH, version v4o, code 466af41, 30 of 30 jobs); Hn: figs\recall\s02\v4o\Hn (profile p4oHn, version v4o, code 466af41, 30 of 30 jobs).
Seeds: 10, 11, 12, 13, 14.  Version line: v4o (docs/notes/recall_versions.md).

Every job of every folder is finished, of version v4o, every job of a cell has the same heads, and every stream has the columns the tables read.

Heads in each cell: S6: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; S: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; H: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1; Hn: PS, flat, flat:M1, hall, hall:M1, off, oracle-dl, oracle-dl-top1, oracle-dl-top1:M1, oracle-dl:M1, oracle-th, oracle-th+dl, oracle-th+dl:M1, oracle-th-top1, oracle-th-top1:M1, oracle-th:M1, ref, ref:M1, rnd, rnd:M1, wend, wend:M1.

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:   PS                the restart baseline of the cell (the local learner);  off  the disabled head (no recall);   ref               the particle fused head with the response (mean-curve) retrieval: theta prior and discrepancy from                     the entrances the response rule retains (":e0.45:tfp", the method; the reference of every pair);   flat              flat theta prior, discrepancy borrowed (":e0.45:tfpflat");   oracle-th         DIAGNOSTIC ORACLE: theta prior from the k_t entrances nearest in the true theta (ret_theta otheta);   oracle-dl         DIAGNOSTIC ORACLE: discrepancy from the k_t entrances nearest in the true discrepancy (odelta);   oracle-th+dl      both;  "-top1" (ret_sel top1): the single nearest entrance instead of k_t;   rnd               control: theta prior from k_t entrances drawn at random from all candidates (equal weights);   hall              control: theta prior from all candidate entrances (equal weights);   wend              control: window-end prior (the smoothed laws at the batches aligned with t, only batch t absorbed);   ":M1"             mixture with the local learner (else hard decision). Every oracle and control head searches as ref (the same Q_t, decisions, recall timing and M1 start weight) and uses its random positions (common random numbers).  The theta of a hard particle head never reads its discrepancy: oracle-dl and oracle-dl-top1 have ref's theta in every row (theta_filt, theta_hat, th_lo90 and th_hi90 compared directly; checks.md). Metrics (row of batch t = the state after batch t - 1, summarize_v4): theta_err, th_cov90, th_w90, rmse_f, ls_joint, cov90.  Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4: after 1 to 3 batches) | first (first visits of a regime, segments after the first: no earlier segment of the true regime; its own earlier batches can still be candidates when the detected boundaries differ from the true ones, e.g. after a spurious restart inside the visit; retrieval.md gives the share of such search steps). Levels and paired differences A - B (B = ref for the oracle and control heads, also rnd / hall / ref - flat and ref - PS; the same with ":M1"): rows of A and B of the same stream and batch with a value of both; per stream the mean, per seed the mean over its streams, then mean and 95% t interval over the seeds; pooled: per seed the mean over the cells (summarize_v4.aggregate).  Split of a difference by the retrieval at the governing search step (raw column o_same of the oracle / random head: the search step that built the recalled learner of the row): no recall (the head's row has recall_on != 1) | sets identical (recall, o_same 1: the entrances and weights of theta prior and discrepancy are the response rule's; for a hard head the row equals ref's) | different (recall, o_same 0); share of the rows and mean [CI] per state. Retrieval (retrieval.md; the oracle diagnostics columns of ref's retrieval rows, every search step with candidates, and of the oracle / random heads' rows at the same step): share of the steps with a candidate of the current true regime (retr column any_reg), disagreement of the response-nearest entrance with the true-theta- / true-discrepancy-nearest (entrance, regime), true distances d_theta (theta units) and d_delta (L2 on [0, 1]) of the response top 1, the best candidate, the q-weighted response set, the oracle set with the response weights, the random set (rnd's theta-prior entrances; its d_delta from the evaluation-only column o_th_ddl) and all candidates; subsets all | rev | rev3 (search steps at the batches n_true 1-3 of a revisit: they build the learners of the rev3 rows) | first, at all steps with candidates and at the matched ones. Decision (decision.md): oracle - ref for theta_err and rmse_f on rev3 (and all); ref - rnd ("response - random") and ref - hall ("response - all-history"); call by the interval only: "gain" (upper end < 0: the first-named head is better), "no gain" (lower end >= 0, or identical: 0 in every seed), "too wide" (contains 0).

## Checks (every stream; max |difference| or count of violations; expected 0)

| check | head / pair | metric | cell | rows or steps | streams | max |
|---|---|---|---|---|---|---|
| o_same on exactly the recall rows | hall |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th:M1 |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd |  | S6 | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | S6 | 32850 | 30 | 0 |
| identical rows | oracle-th - ref | theta_err | S6 | 700 | 30 | 0 |
| identical rows | oracle-th - ref | th_cov90 | S6 | 700 | 30 | 0 |
| identical rows | oracle-th - ref | th_w90 | S6 | 700 | 30 | 0 |
| identical rows | oracle-th - ref | rmse_f | S6 | 700 | 30 | 0 |
| identical rows | oracle-th - ref | ls_joint | S6 | 700 | 30 | 0 |
| identical rows | oracle-th - ref | cov90 | S6 | 700 | 30 | 0 |
| identical rows | oracle-dl - ref | theta_err | S6 | 736 | 30 | 0 |
| identical rows | oracle-dl - ref | th_cov90 | S6 | 736 | 30 | 0 |
| identical rows | oracle-dl - ref | th_w90 | S6 | 736 | 30 | 0 |
| identical rows | oracle-dl - ref | rmse_f | S6 | 736 | 30 | 0 |
| identical rows | oracle-dl - ref | ls_joint | S6 | 736 | 30 | 0 |
| identical rows | oracle-dl - ref | cov90 | S6 | 736 | 30 | 0 |
| identical rows | oracle-th+dl - ref | theta_err | S6 | 609 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_cov90 | S6 | 609 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_w90 | S6 | 609 | 30 | 0 |
| identical rows | oracle-th+dl - ref | rmse_f | S6 | 609 | 30 | 0 |
| identical rows | oracle-th+dl - ref | ls_joint | S6 | 609 | 30 | 0 |
| identical rows | oracle-th+dl - ref | cov90 | S6 | 609 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | theta_err | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_cov90 | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_w90 | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | rmse_f | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | ls_joint | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | cov90 | S6 | 430 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | theta_err | S6 | 460 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_cov90 | S6 | 460 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_w90 | S6 | 460 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | rmse_f | S6 | 460 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | ls_joint | S6 | 460 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | cov90 | S6 | 460 | 30 | 0 |
| identical rows | rnd - ref | theta_err | S6 | 12 | 30 | 0 |
| identical rows | rnd - ref | th_cov90 | S6 | 12 | 30 | 0 |
| identical rows | rnd - ref | th_w90 | S6 | 12 | 30 | 0 |
| identical rows | rnd - ref | rmse_f | S6 | 12 | 30 | 0 |
| identical rows | rnd - ref | ls_joint | S6 | 12 | 30 | 0 |
| identical rows | rnd - ref | cov90 | S6 | 12 | 30 | 0 |
| identical rows | hall - ref | theta_err | S6 | 6 | 30 | 0 |
| identical rows | hall - ref | th_cov90 | S6 | 6 | 30 | 0 |
| identical rows | hall - ref | th_w90 | S6 | 6 | 30 | 0 |
| identical rows | hall - ref | rmse_f | S6 | 6 | 30 | 0 |
| identical rows | hall - ref | ls_joint | S6 | 6 | 30 | 0 |
| identical rows | hall - ref | cov90 | S6 | 6 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | theta_err | S6 | 700 | 30 | 0.0705 |
| identical rows | oracle-th:M1 - ref:M1 | th_cov90 | S6 | 700 | 30 | 1 |
| identical rows | oracle-th:M1 - ref:M1 | th_w90 | S6 | 700 | 30 | 0.151 |
| identical rows | oracle-th:M1 - ref:M1 | rmse_f | S6 | 700 | 30 | 0.0324 |
| identical rows | oracle-th:M1 - ref:M1 | ls_joint | S6 | 700 | 30 | 0.0861 |
| identical rows | oracle-th:M1 - ref:M1 | cov90 | S6 | 700 | 30 | 0.167 |
| identical rows | oracle-dl:M1 - ref:M1 | theta_err | S6 | 736 | 30 | 1.37 |
| identical rows | oracle-dl:M1 - ref:M1 | th_cov90 | S6 | 736 | 30 | 1 |
| identical rows | oracle-dl:M1 - ref:M1 | th_w90 | S6 | 736 | 30 | 1.34 |
| identical rows | oracle-dl:M1 - ref:M1 | rmse_f | S6 | 736 | 30 | 0.493 |
| identical rows | oracle-dl:M1 - ref:M1 | ls_joint | S6 | 736 | 30 | 0.366 |
| identical rows | oracle-dl:M1 - ref:M1 | cov90 | S6 | 736 | 30 | 0.333 |
| identical rows | oracle-th+dl:M1 - ref:M1 | theta_err | S6 | 609 | 30 | 1.37 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_cov90 | S6 | 609 | 30 | 1 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_w90 | S6 | 609 | 30 | 1.34 |
| identical rows | oracle-th+dl:M1 - ref:M1 | rmse_f | S6 | 609 | 30 | 0.493 |
| identical rows | oracle-th+dl:M1 - ref:M1 | ls_joint | S6 | 609 | 30 | 0.366 |
| identical rows | oracle-th+dl:M1 - ref:M1 | cov90 | S6 | 609 | 30 | 0.333 |
| identical rows | oracle-th-top1:M1 - ref:M1 | theta_err | S6 | 430 | 30 | 0.00498 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_cov90 | S6 | 430 | 30 | 0 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_w90 | S6 | 430 | 30 | 0.00943 |
| identical rows | oracle-th-top1:M1 - ref:M1 | rmse_f | S6 | 430 | 30 | 0.0125 |
| identical rows | oracle-th-top1:M1 - ref:M1 | ls_joint | S6 | 430 | 30 | 0.0195 |
| identical rows | oracle-th-top1:M1 - ref:M1 | cov90 | S6 | 430 | 30 | 0 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | theta_err | S6 | 460 | 30 | 0.828 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_cov90 | S6 | 460 | 30 | 1 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_w90 | S6 | 460 | 30 | 0.208 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | rmse_f | S6 | 460 | 30 | 0.493 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | ls_joint | S6 | 460 | 30 | 0.366 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | cov90 | S6 | 460 | 30 | 0.333 |
| identical rows | rnd:M1 - ref:M1 | theta_err | S6 | 12 | 30 | 0.0986 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | S6 | 12 | 30 | 1 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | S6 | 12 | 30 | 0.16 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | S6 | 12 | 30 | 0.0556 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | S6 | 12 | 30 | 0.166 |
| identical rows | rnd:M1 - ref:M1 | cov90 | S6 | 12 | 30 | 0.167 |
| identical rows | hall:M1 - ref:M1 | theta_err | S6 | 6 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | S6 | 6 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | S6 | 6 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | S6 | 6 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | S6 | 6 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | S6 | 6 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_filt | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_filt | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_hat | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_hat | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_lo90 | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_lo90 | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_hi90 | S6 | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_hi90 | S6 | 32850 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th |  | S6 | 17497 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th |  | S6 | 18783 | 30 | 0 |
| entrance count o_dl_n = n_sel | oracle-dl |  | S6 | 17497 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-dl |  | S6 | 18783 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th+dl |  | S6 | 17497 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th+dl |  | S6 | 18783 | 30 | 0 |
| entrance count o_th_n = n_sel | rnd |  | S6 | 17497 | 30 | 0 |
| k_t = ref's k_t at every search step | rnd |  | S6 | 18783 | 30 | 0 |
| entrance count o_th_n = n_ent | hall |  | S6 | 17497 | 30 | 0 |
| k_t = ref's k_t at every search step | hall |  | S6 | 18783 | 30 | 0 |
| window-end batches clipped to the segment end | wend |  | S6 | 17497 | 30 | 0 |
| o_same on exactly the recall rows | hall |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th:M1 |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd |  | S | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | S | 32850 | 30 | 0 |
| identical rows | oracle-th - ref | theta_err | S | 847 | 30 | 0 |
| identical rows | oracle-th - ref | th_cov90 | S | 847 | 30 | 0 |
| identical rows | oracle-th - ref | th_w90 | S | 847 | 30 | 0 |
| identical rows | oracle-th - ref | rmse_f | S | 847 | 30 | 0 |
| identical rows | oracle-th - ref | ls_joint | S | 847 | 30 | 0 |
| identical rows | oracle-th - ref | cov90 | S | 847 | 30 | 0 |
| identical rows | oracle-dl - ref | theta_err | S | 814 | 30 | 0 |
| identical rows | oracle-dl - ref | th_cov90 | S | 814 | 30 | 0 |
| identical rows | oracle-dl - ref | th_w90 | S | 814 | 30 | 0 |
| identical rows | oracle-dl - ref | rmse_f | S | 814 | 30 | 0 |
| identical rows | oracle-dl - ref | ls_joint | S | 814 | 30 | 0 |
| identical rows | oracle-dl - ref | cov90 | S | 814 | 30 | 0 |
| identical rows | oracle-th+dl - ref | theta_err | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_cov90 | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_w90 | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl - ref | rmse_f | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl - ref | ls_joint | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl - ref | cov90 | S | 744 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | theta_err | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_cov90 | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_w90 | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | rmse_f | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | ls_joint | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | cov90 | S | 429 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | theta_err | S | 399 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_cov90 | S | 399 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_w90 | S | 399 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | rmse_f | S | 399 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | ls_joint | S | 399 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | cov90 | S | 399 | 30 | 0 |
| identical rows | rnd - ref | theta_err | S | 4 | 30 | 0 |
| identical rows | rnd - ref | th_cov90 | S | 4 | 30 | 0 |
| identical rows | rnd - ref | th_w90 | S | 4 | 30 | 0 |
| identical rows | rnd - ref | rmse_f | S | 4 | 30 | 0 |
| identical rows | rnd - ref | ls_joint | S | 4 | 30 | 0 |
| identical rows | rnd - ref | cov90 | S | 4 | 30 | 0 |
| identical rows | hall - ref | theta_err | S | 0 | 30 | 0 |
| identical rows | hall - ref | th_cov90 | S | 0 | 30 | 0 |
| identical rows | hall - ref | th_w90 | S | 0 | 30 | 0 |
| identical rows | hall - ref | rmse_f | S | 0 | 30 | 0 |
| identical rows | hall - ref | ls_joint | S | 0 | 30 | 0 |
| identical rows | hall - ref | cov90 | S | 0 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | theta_err | S | 847 | 30 | 0.0138 |
| identical rows | oracle-th:M1 - ref:M1 | th_cov90 | S | 847 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | th_w90 | S | 847 | 30 | 0.0504 |
| identical rows | oracle-th:M1 - ref:M1 | rmse_f | S | 847 | 30 | 0.0276 |
| identical rows | oracle-th:M1 - ref:M1 | ls_joint | S | 847 | 30 | 0.0181 |
| identical rows | oracle-th:M1 - ref:M1 | cov90 | S | 847 | 30 | 0 |
| identical rows | oracle-dl:M1 - ref:M1 | theta_err | S | 814 | 30 | 0.12 |
| identical rows | oracle-dl:M1 - ref:M1 | th_cov90 | S | 814 | 30 | 1 |
| identical rows | oracle-dl:M1 - ref:M1 | th_w90 | S | 814 | 30 | 0.198 |
| identical rows | oracle-dl:M1 - ref:M1 | rmse_f | S | 814 | 30 | 0.0728 |
| identical rows | oracle-dl:M1 - ref:M1 | ls_joint | S | 814 | 30 | 0.11 |
| identical rows | oracle-dl:M1 - ref:M1 | cov90 | S | 814 | 30 | 0.05 |
| identical rows | oracle-th+dl:M1 - ref:M1 | theta_err | S | 744 | 30 | 0.00961 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_cov90 | S | 744 | 30 | 0 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_w90 | S | 744 | 30 | 0.198 |
| identical rows | oracle-th+dl:M1 - ref:M1 | rmse_f | S | 744 | 30 | 0.0728 |
| identical rows | oracle-th+dl:M1 - ref:M1 | ls_joint | S | 744 | 30 | 0.11 |
| identical rows | oracle-th+dl:M1 - ref:M1 | cov90 | S | 744 | 30 | 0.05 |
| identical rows | oracle-th-top1:M1 - ref:M1 | theta_err | S | 429 | 30 | 0.00516 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_cov90 | S | 429 | 30 | 0 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_w90 | S | 429 | 30 | 0.172 |
| identical rows | oracle-th-top1:M1 - ref:M1 | rmse_f | S | 429 | 30 | 0.0401 |
| identical rows | oracle-th-top1:M1 - ref:M1 | ls_joint | S | 429 | 30 | 0.0852 |
| identical rows | oracle-th-top1:M1 - ref:M1 | cov90 | S | 429 | 30 | 0.05 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | theta_err | S | 399 | 30 | 0.12 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_cov90 | S | 399 | 30 | 1 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_w90 | S | 399 | 30 | 0.198 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | rmse_f | S | 399 | 30 | 0.186 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | ls_joint | S | 399 | 30 | 0.11 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | cov90 | S | 399 | 30 | 0.15 |
| identical rows | rnd:M1 - ref:M1 | theta_err | S | 4 | 30 | 0.000166 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | S | 4 | 30 | 0 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | S | 4 | 30 | 0.00806 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | S | 4 | 30 | 0.00036 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | S | 4 | 30 | 0.000301 |
| identical rows | rnd:M1 - ref:M1 | cov90 | S | 4 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | theta_err | S | 0 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | S | 0 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | S | 0 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | S | 0 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | S | 0 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | S | 0 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_filt | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_filt | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_hat | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_hat | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_lo90 | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_lo90 | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_hi90 | S | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_hi90 | S | 32850 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th |  | S | 16625 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th |  | S | 17718 | 30 | 0 |
| entrance count o_dl_n = n_sel | oracle-dl |  | S | 16625 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-dl |  | S | 17718 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th+dl |  | S | 16625 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th+dl |  | S | 17718 | 30 | 0 |
| entrance count o_th_n = n_sel | rnd |  | S | 16625 | 30 | 0 |
| k_t = ref's k_t at every search step | rnd |  | S | 17718 | 30 | 0 |
| entrance count o_th_n = n_ent | hall |  | S | 16625 | 30 | 0 |
| k_t = ref's k_t at every search step | hall |  | S | 17718 | 30 | 0 |
| window-end batches clipped to the segment end | wend |  | S | 16625 | 30 | 0 |
| o_same on exactly the recall rows | hall |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th:M1 |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd |  | H | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | H | 32850 | 30 | 0 |
| identical rows | oracle-th - ref | theta_err | H | 455 | 30 | 0 |
| identical rows | oracle-th - ref | th_cov90 | H | 455 | 30 | 0 |
| identical rows | oracle-th - ref | th_w90 | H | 455 | 30 | 0 |
| identical rows | oracle-th - ref | rmse_f | H | 455 | 30 | 0 |
| identical rows | oracle-th - ref | ls_joint | H | 455 | 30 | 0 |
| identical rows | oracle-th - ref | cov90 | H | 455 | 30 | 0 |
| identical rows | oracle-dl - ref | theta_err | H | 500 | 30 | 0 |
| identical rows | oracle-dl - ref | th_cov90 | H | 500 | 30 | 0 |
| identical rows | oracle-dl - ref | th_w90 | H | 500 | 30 | 0 |
| identical rows | oracle-dl - ref | rmse_f | H | 500 | 30 | 0 |
| identical rows | oracle-dl - ref | ls_joint | H | 500 | 30 | 0 |
| identical rows | oracle-dl - ref | cov90 | H | 500 | 30 | 0 |
| identical rows | oracle-th+dl - ref | theta_err | H | 433 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_cov90 | H | 433 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_w90 | H | 433 | 30 | 0 |
| identical rows | oracle-th+dl - ref | rmse_f | H | 433 | 30 | 0 |
| identical rows | oracle-th+dl - ref | ls_joint | H | 433 | 30 | 0 |
| identical rows | oracle-th+dl - ref | cov90 | H | 433 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | theta_err | H | 389 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_cov90 | H | 389 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_w90 | H | 389 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | rmse_f | H | 389 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | ls_joint | H | 389 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | cov90 | H | 389 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | theta_err | H | 422 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_cov90 | H | 422 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_w90 | H | 422 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | rmse_f | H | 422 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | ls_joint | H | 422 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | cov90 | H | 422 | 30 | 0 |
| identical rows | rnd - ref | theta_err | H | 49 | 30 | 0 |
| identical rows | rnd - ref | th_cov90 | H | 49 | 30 | 0 |
| identical rows | rnd - ref | th_w90 | H | 49 | 30 | 0 |
| identical rows | rnd - ref | rmse_f | H | 49 | 30 | 0 |
| identical rows | rnd - ref | ls_joint | H | 49 | 30 | 0 |
| identical rows | rnd - ref | cov90 | H | 49 | 30 | 0 |
| identical rows | hall - ref | theta_err | H | 11 | 30 | 0 |
| identical rows | hall - ref | th_cov90 | H | 11 | 30 | 0 |
| identical rows | hall - ref | th_w90 | H | 11 | 30 | 0 |
| identical rows | hall - ref | rmse_f | H | 11 | 30 | 0 |
| identical rows | hall - ref | ls_joint | H | 11 | 30 | 0 |
| identical rows | hall - ref | cov90 | H | 11 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | theta_err | H | 455 | 30 | 0.0128 |
| identical rows | oracle-th:M1 - ref:M1 | th_cov90 | H | 455 | 30 | 1 |
| identical rows | oracle-th:M1 - ref:M1 | th_w90 | H | 455 | 30 | 1.08 |
| identical rows | oracle-th:M1 - ref:M1 | rmse_f | H | 455 | 30 | 0.0577 |
| identical rows | oracle-th:M1 - ref:M1 | ls_joint | H | 455 | 30 | 0.0491 |
| identical rows | oracle-th:M1 - ref:M1 | cov90 | H | 455 | 30 | 0.1 |
| identical rows | oracle-dl:M1 - ref:M1 | theta_err | H | 500 | 30 | 0.177 |
| identical rows | oracle-dl:M1 - ref:M1 | th_cov90 | H | 500 | 30 | 1 |
| identical rows | oracle-dl:M1 - ref:M1 | th_w90 | H | 500 | 30 | 2.06 |
| identical rows | oracle-dl:M1 - ref:M1 | rmse_f | H | 500 | 30 | 0.224 |
| identical rows | oracle-dl:M1 - ref:M1 | ls_joint | H | 500 | 30 | 0.359 |
| identical rows | oracle-dl:M1 - ref:M1 | cov90 | H | 500 | 30 | 0.25 |
| identical rows | oracle-th+dl:M1 - ref:M1 | theta_err | H | 433 | 30 | 0.0707 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_cov90 | H | 433 | 30 | 1 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_w90 | H | 433 | 30 | 2.06 |
| identical rows | oracle-th+dl:M1 - ref:M1 | rmse_f | H | 433 | 30 | 0.107 |
| identical rows | oracle-th+dl:M1 - ref:M1 | ls_joint | H | 433 | 30 | 0.206 |
| identical rows | oracle-th+dl:M1 - ref:M1 | cov90 | H | 433 | 30 | 0.25 |
| identical rows | oracle-th-top1:M1 - ref:M1 | theta_err | H | 389 | 30 | 0.0145 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_cov90 | H | 389 | 30 | 1 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_w90 | H | 389 | 30 | 1.21 |
| identical rows | oracle-th-top1:M1 - ref:M1 | rmse_f | H | 389 | 30 | 0.0381 |
| identical rows | oracle-th-top1:M1 - ref:M1 | ls_joint | H | 389 | 30 | 0.0242 |
| identical rows | oracle-th-top1:M1 - ref:M1 | cov90 | H | 389 | 30 | 0.1 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | theta_err | H | 422 | 30 | 0.516 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_cov90 | H | 422 | 30 | 1 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_w90 | H | 422 | 30 | 2.06 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | rmse_f | H | 422 | 30 | 0.101 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | ls_joint | H | 422 | 30 | 0.359 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | cov90 | H | 422 | 30 | 0.25 |
| identical rows | rnd:M1 - ref:M1 | theta_err | H | 49 | 30 | 0.027 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | H | 49 | 30 | 0 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | H | 49 | 30 | 0.0207 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | H | 49 | 30 | 0.0253 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | H | 49 | 30 | 0.0277 |
| identical rows | rnd:M1 - ref:M1 | cov90 | H | 49 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | theta_err | H | 11 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | H | 11 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | H | 11 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | H | 11 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | H | 11 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | H | 11 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_filt | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_filt | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_hat | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_hat | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_lo90 | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_lo90 | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_hi90 | H | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_hi90 | H | 32850 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th |  | H | 17118 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th |  | H | 19623 | 30 | 0 |
| entrance count o_dl_n = n_sel | oracle-dl |  | H | 17118 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-dl |  | H | 19623 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th+dl |  | H | 17118 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th+dl |  | H | 19623 | 30 | 0 |
| entrance count o_th_n = n_sel | rnd |  | H | 17118 | 30 | 0 |
| k_t = ref's k_t at every search step | rnd |  | H | 19623 | 30 | 0 |
| entrance count o_th_n = n_ent | hall |  | H | 17118 | 30 | 0 |
| k_t = ref's k_t at every search step | hall |  | H | 19623 | 30 | 0 |
| window-end batches clipped to the segment end | wend |  | H | 17118 | 30 | 0 |
| o_same on exactly the recall rows | hall |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl-top1:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-dl:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th+dl:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th-top1:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | oracle-th:M1 |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd |  | Hn | 32850 | 30 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | Hn | 32850 | 30 | 0 |
| identical rows | oracle-th - ref | theta_err | Hn | 485 | 30 | 0 |
| identical rows | oracle-th - ref | th_cov90 | Hn | 485 | 30 | 0 |
| identical rows | oracle-th - ref | th_w90 | Hn | 485 | 30 | 0 |
| identical rows | oracle-th - ref | rmse_f | Hn | 485 | 30 | 0 |
| identical rows | oracle-th - ref | ls_joint | Hn | 485 | 30 | 0 |
| identical rows | oracle-th - ref | cov90 | Hn | 485 | 30 | 0 |
| identical rows | oracle-dl - ref | theta_err | Hn | 513 | 30 | 0 |
| identical rows | oracle-dl - ref | th_cov90 | Hn | 513 | 30 | 0 |
| identical rows | oracle-dl - ref | th_w90 | Hn | 513 | 30 | 0 |
| identical rows | oracle-dl - ref | rmse_f | Hn | 513 | 30 | 0 |
| identical rows | oracle-dl - ref | ls_joint | Hn | 513 | 30 | 0 |
| identical rows | oracle-dl - ref | cov90 | Hn | 513 | 30 | 0 |
| identical rows | oracle-th+dl - ref | theta_err | Hn | 461 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_cov90 | Hn | 461 | 30 | 0 |
| identical rows | oracle-th+dl - ref | th_w90 | Hn | 461 | 30 | 0 |
| identical rows | oracle-th+dl - ref | rmse_f | Hn | 461 | 30 | 0 |
| identical rows | oracle-th+dl - ref | ls_joint | Hn | 461 | 30 | 0 |
| identical rows | oracle-th+dl - ref | cov90 | Hn | 461 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | theta_err | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_cov90 | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | th_w90 | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | rmse_f | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | ls_joint | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1 - ref | cov90 | Hn | 398 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | theta_err | Hn | 419 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_cov90 | Hn | 419 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | th_w90 | Hn | 419 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | rmse_f | Hn | 419 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | ls_joint | Hn | 419 | 30 | 0 |
| identical rows | oracle-dl-top1 - ref | cov90 | Hn | 419 | 30 | 0 |
| identical rows | rnd - ref | theta_err | Hn | 65 | 30 | 0 |
| identical rows | rnd - ref | th_cov90 | Hn | 65 | 30 | 0 |
| identical rows | rnd - ref | th_w90 | Hn | 65 | 30 | 0 |
| identical rows | rnd - ref | rmse_f | Hn | 65 | 30 | 0 |
| identical rows | rnd - ref | ls_joint | Hn | 65 | 30 | 0 |
| identical rows | rnd - ref | cov90 | Hn | 65 | 30 | 0 |
| identical rows | hall - ref | theta_err | Hn | 12 | 30 | 0 |
| identical rows | hall - ref | th_cov90 | Hn | 12 | 30 | 0 |
| identical rows | hall - ref | th_w90 | Hn | 12 | 30 | 0 |
| identical rows | hall - ref | rmse_f | Hn | 12 | 30 | 0 |
| identical rows | hall - ref | ls_joint | Hn | 12 | 30 | 0 |
| identical rows | hall - ref | cov90 | Hn | 12 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | theta_err | Hn | 485 | 30 | 0.0197 |
| identical rows | oracle-th:M1 - ref:M1 | th_cov90 | Hn | 485 | 30 | 0 |
| identical rows | oracle-th:M1 - ref:M1 | th_w90 | Hn | 485 | 30 | 0.0745 |
| identical rows | oracle-th:M1 - ref:M1 | rmse_f | Hn | 485 | 30 | 0.0269 |
| identical rows | oracle-th:M1 - ref:M1 | ls_joint | Hn | 485 | 30 | 0.0152 |
| identical rows | oracle-th:M1 - ref:M1 | cov90 | Hn | 485 | 30 | 0.05 |
| identical rows | oracle-dl:M1 - ref:M1 | theta_err | Hn | 513 | 30 | 0.279 |
| identical rows | oracle-dl:M1 - ref:M1 | th_cov90 | Hn | 513 | 30 | 1 |
| identical rows | oracle-dl:M1 - ref:M1 | th_w90 | Hn | 513 | 30 | 2.16 |
| identical rows | oracle-dl:M1 - ref:M1 | rmse_f | Hn | 513 | 30 | 0.11 |
| identical rows | oracle-dl:M1 - ref:M1 | ls_joint | Hn | 513 | 30 | 0.175 |
| identical rows | oracle-dl:M1 - ref:M1 | cov90 | Hn | 513 | 30 | 0.2 |
| identical rows | oracle-th+dl:M1 - ref:M1 | theta_err | Hn | 461 | 30 | 0.274 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_cov90 | Hn | 461 | 30 | 1 |
| identical rows | oracle-th+dl:M1 - ref:M1 | th_w90 | Hn | 461 | 30 | 2.16 |
| identical rows | oracle-th+dl:M1 - ref:M1 | rmse_f | Hn | 461 | 30 | 0.103 |
| identical rows | oracle-th+dl:M1 - ref:M1 | ls_joint | Hn | 461 | 30 | 0.178 |
| identical rows | oracle-th+dl:M1 - ref:M1 | cov90 | Hn | 461 | 30 | 0.2 |
| identical rows | oracle-th-top1:M1 - ref:M1 | theta_err | Hn | 398 | 30 | 0.0413 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_cov90 | Hn | 398 | 30 | 0 |
| identical rows | oracle-th-top1:M1 - ref:M1 | th_w90 | Hn | 398 | 30 | 0.121 |
| identical rows | oracle-th-top1:M1 - ref:M1 | rmse_f | Hn | 398 | 30 | 0.0457 |
| identical rows | oracle-th-top1:M1 - ref:M1 | ls_joint | Hn | 398 | 30 | 0.015 |
| identical rows | oracle-th-top1:M1 - ref:M1 | cov90 | Hn | 398 | 30 | 0.167 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | theta_err | Hn | 419 | 30 | 0.206 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_cov90 | Hn | 419 | 30 | 1 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | th_w90 | Hn | 419 | 30 | 2.16 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | rmse_f | Hn | 419 | 30 | 0.226 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | ls_joint | Hn | 419 | 30 | 0.222 |
| identical rows | oracle-dl-top1:M1 - ref:M1 | cov90 | Hn | 419 | 30 | 0.333 |
| identical rows | rnd:M1 - ref:M1 | theta_err | Hn | 65 | 30 | 0.0917 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | Hn | 65 | 30 | 0 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | Hn | 65 | 30 | 0.0538 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | Hn | 65 | 30 | 0.0209 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | Hn | 65 | 30 | 0.0404 |
| identical rows | rnd:M1 - ref:M1 | cov90 | Hn | 65 | 30 | 0.075 |
| identical rows | hall:M1 - ref:M1 | theta_err | Hn | 12 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | Hn | 12 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | Hn | 12 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | Hn | 12 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | Hn | 12 | 30 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | Hn | 12 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_filt | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_filt | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | theta_hat | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | theta_hat | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_lo90 | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_lo90 | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl - ref | th_hi90 | Hn | 32850 | 30 | 0 |
| hard oracle-dl theta = ref theta (all rows) | oracle-dl-top1 - ref | th_hi90 | Hn | 32850 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th |  | Hn | 18092 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th |  | Hn | 20762 | 30 | 0 |
| entrance count o_dl_n = n_sel | oracle-dl |  | Hn | 18092 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-dl |  | Hn | 20762 | 30 | 0 |
| entrance count o_th_n = n_sel | oracle-th+dl |  | Hn | 18092 | 30 | 0 |
| k_t = ref's k_t at every search step | oracle-th+dl |  | Hn | 20762 | 30 | 0 |
| entrance count o_th_n = n_sel | rnd |  | Hn | 18092 | 30 | 0 |
| k_t = ref's k_t at every search step | rnd |  | Hn | 20762 | 30 | 0 |
| entrance count o_th_n = n_ent | hall |  | Hn | 18092 | 30 | 0 |
| k_t = ref's k_t at every search step | hall |  | Hn | 20762 | 30 | 0 |
| window-end batches clipped to the segment end | wend |  | Hn | 18092 | 30 | 0 |

Hard heads and counts: all 0.  M1 heads on identical rows: the mixture weight carries the earlier batches of the segment, not 0 in general.
