# Version v4.1a (controls that replace more than the theta prior's source; no head reads the truth)

Runs: S6: figs\recall\s02\v4.1\a\S6 (profile p41aS6, version v4.1a, code 6e359f2, 18 of 18 jobs); H: figs\recall\s02\v4.1\a\H (profile p41aH, version v4.1a, code 6e359f2, 18 of 18 jobs).
Seeds: 10, 11, 12 (mean [95% t interval over the seeds]).
Seeds per cell: S6: 10, 11, 12; H: 10, 11, 12.  Pooled lines: the seeds of every cell, 10, 11, 12.
Discrepancy cap (dl_cap) of hall2 / hallA: hall2: 32, hall2:M1: 32, hallA: 32, hallA:M1: 32 (0 = every candidate; n = a uniform random subset of n candidates when there are more).

Every job of every folder is finished, of version v4.1a with oracle_diag, every job of a cell has the same heads, its raw rows cover every head and the local learner at every batch, and every stream has the columns the tables read.

Heads in each cell: S6: PS, flat, flat:M1, hall, hall2, hall2:M1, hall:M1, hallA, hallA:M1, loc, loc:M1, off, ref, ref:M1, rnd, rnd2, rnd2:M1, rnd:M1, top1th, top1th:M1; H: PS, flat, flat:M1, hall, hall2, hall2:M1, hall:M1, hallA, hallA:M1, loc, loc:M1, off, ref, ref:M1, rnd, rnd2, rnd2:M1, rnd:M1, top1th, top1th:M1.

Heads are named from their HeadSpec fields in the meta files, never from their names: PS the restart baseline of the cell (the local learner); off the disabled head; ref particle fused head, theta prior and discrepancy from the response retrieval (":e0.45:tfp", the method); flat flat theta prior, discrepancy from the response retrieval (":e0.45:tfpflat"); rnd v4o theta-only control: theta prior from k_t candidates drawn at random, discrepancy from the response set; hall v4o theta-only control: theta prior from all candidates, discrepancy from the response set; loc improved local (":tfploc": flat theta prior, fresh discrepancy, at every batch; nothing from history); rnd2 theta prior AND discrepancy from the same k_t random candidates (the entrances of rnd), equal weights; hall2 theta prior from all candidates, discrepancy from all candidates (at most dl_cap of them, a uniform random subset; the cap is printed in the header), equal weights; hallA as hall2 at every search step with candidates: no response distance anywhere (its sets in the order of the entrance index; M1 start weight 1/2); top1th theta prior from the response-nearest entrance alone (weight 1), discrepancy from the response set; ":M1" mixture with the local learner (else hard decision). rnd2, hall2 and top1th search as ref (same trigger, k_t and M1 start weight) on ref's random positions (common random numbers); hallA recalls also where ref does not and draws on random positions of its own (independent). The theta of a hard particle head never reads its discrepancy: rnd2 has rnd's theta and hall2 hall's theta in every row (checked), so rnd2 - rnd and hall2 - hall are 0 in theta for the hard heads and show the discrepancy source in the forecast metrics.

## Checks (every stream; max |difference| or count of violations; expected 0 for the hard heads and the counts; M1 heads on identical rows are not 0 in general)

| check | head / pair | metric | cell | rows or steps | streams | max |
|---|---|---|---|---|---|---|
| o_same on exactly the recall rows | hall |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | S6 | 20058 | 18 | 0 |
| identical rows | rnd - ref | theta_err | S6 | 9 | 18 | 0 |
| identical rows | rnd - ref | th_cov90 | S6 | 9 | 18 | 0 |
| identical rows | rnd - ref | th_w90 | S6 | 9 | 18 | 0 |
| identical rows | rnd - ref | rmse_f | S6 | 9 | 18 | 0 |
| identical rows | rnd - ref | ls_joint | S6 | 9 | 18 | 0 |
| identical rows | rnd - ref | cov90 | S6 | 9 | 18 | 0 |
| identical rows | hall - ref | theta_err | S6 | 6 | 18 | 0 |
| identical rows | hall - ref | th_cov90 | S6 | 6 | 18 | 0 |
| identical rows | hall - ref | th_w90 | S6 | 6 | 18 | 0 |
| identical rows | hall - ref | rmse_f | S6 | 6 | 18 | 0 |
| identical rows | hall - ref | ls_joint | S6 | 6 | 18 | 0 |
| identical rows | hall - ref | cov90 | S6 | 6 | 18 | 0 |
| identical rows | rnd:M1 - ref:M1 | theta_err | S6 | 9 | 18 | 9.83e-08 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | S6 | 9 | 18 | 0 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | S6 | 9 | 18 | 0 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | S6 | 9 | 18 | 1.23e-07 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | S6 | 9 | 18 | 1.36e-07 |
| identical rows | rnd:M1 - ref:M1 | cov90 | S6 | 9 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | theta_err | S6 | 6 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | S6 | 6 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | S6 | 6 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | S6 | 6 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | S6 | 6 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | S6 | 6 | 18 | 0 |
| entrance count o_th_n = n_sel | rnd |  | S6 | 10741 | 18 | 0 |
| k_t = ref's k_t at every search step | rnd |  | S6 | 11542 | 18 | 0 |
| entrance count o_th_n = n_ent | hall |  | S6 | 10741 | 18 | 0 |
| k_t = ref's k_t at every search step | hall |  | S6 | 11542 | 18 | 0 |
| o_same on exactly the recall rows | hall2 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hall2:M1 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hallA |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hallA:M1 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd2 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd2:M1 |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | top1th |  | S6 | 20058 | 18 | 0 |
| o_same on exactly the recall rows | top1th:M1 |  | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | theta_filt | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | theta_hat | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | th_lo90 | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | th_hi90 | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | theta_filt | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | theta_hat | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | th_lo90 | S6 | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | th_hi90 | S6 | 20058 | 18 | 0 |
| k_t = ref's k_t at every search step | rnd2 |  | S6 | 11542 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | rnd2 |  | S6 | 11542 | 18 | 0 |
| entrance count o_th_n | rnd2 |  | S6 | 10741 | 18 | 0 |
| entrance count o_dl_n | rnd2 |  | S6 | 10741 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_dq | S6 | 10741 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_ddl | S6 | 10741 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_corr_w | S6 | 10741 | 18 | 0 |
| k_t = ref's k_t at every search step | hall2 |  | S6 | 11542 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | hall2 |  | S6 | 11542 | 18 | 0 |
| entrance count o_th_n | hall2 |  | S6 | 10741 | 18 | 0 |
| entrance count o_dl_n | hall2 |  | S6 | 10741 | 18 | 0 |
| k_t = ref's k_t at every search step | hallA |  | S6 | 11542 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | hallA |  | S6 | 11542 | 18 | 0 |
| entrance count o_th_n | hallA |  | S6 | 11542 | 18 | 0 |
| entrance count o_dl_n | hallA |  | S6 | 11542 | 18 | 0 |
| k_t = ref's k_t at every search step | top1th |  | S6 | 11542 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | top1th |  | S6 | 11542 | 18 | 0 |
| entrance count o_th_n | top1th |  | S6 | 10741 | 18 | 0 |
| entrance count o_dl_n | top1th |  | S6 | 10741 | 18 | 0 |
| o_same on exactly the recall rows | hall |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hall:M1 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd:M1 |  | H | 20058 | 18 | 0 |
| identical rows | rnd - ref | theta_err | H | 32 | 18 | 0 |
| identical rows | rnd - ref | th_cov90 | H | 32 | 18 | 0 |
| identical rows | rnd - ref | th_w90 | H | 32 | 18 | 0 |
| identical rows | rnd - ref | rmse_f | H | 32 | 18 | 0 |
| identical rows | rnd - ref | ls_joint | H | 32 | 18 | 0 |
| identical rows | rnd - ref | cov90 | H | 32 | 18 | 0 |
| identical rows | hall - ref | theta_err | H | 7 | 18 | 0 |
| identical rows | hall - ref | th_cov90 | H | 7 | 18 | 0 |
| identical rows | hall - ref | th_w90 | H | 7 | 18 | 0 |
| identical rows | hall - ref | rmse_f | H | 7 | 18 | 0 |
| identical rows | hall - ref | ls_joint | H | 7 | 18 | 0 |
| identical rows | hall - ref | cov90 | H | 7 | 18 | 0 |
| identical rows | rnd:M1 - ref:M1 | theta_err | H | 32 | 18 | 0.027 |
| identical rows | rnd:M1 - ref:M1 | th_cov90 | H | 32 | 18 | 0 |
| identical rows | rnd:M1 - ref:M1 | th_w90 | H | 32 | 18 | 0.0207 |
| identical rows | rnd:M1 - ref:M1 | rmse_f | H | 32 | 18 | 0.0253 |
| identical rows | rnd:M1 - ref:M1 | ls_joint | H | 32 | 18 | 0.00524 |
| identical rows | rnd:M1 - ref:M1 | cov90 | H | 32 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | theta_err | H | 7 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | th_cov90 | H | 7 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | th_w90 | H | 7 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | rmse_f | H | 7 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | ls_joint | H | 7 | 18 | 0 |
| identical rows | hall:M1 - ref:M1 | cov90 | H | 7 | 18 | 0 |
| entrance count o_th_n = n_sel | rnd |  | H | 10495 | 18 | 0 |
| k_t = ref's k_t at every search step | rnd |  | H | 11888 | 18 | 0 |
| entrance count o_th_n = n_ent | hall |  | H | 10495 | 18 | 0 |
| k_t = ref's k_t at every search step | hall |  | H | 11888 | 18 | 0 |
| o_same on exactly the recall rows | hall2 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hall2:M1 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hallA |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | hallA:M1 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd2 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | rnd2:M1 |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | top1th |  | H | 20058 | 18 | 0 |
| o_same on exactly the recall rows | top1th:M1 |  | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | theta_filt | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | theta_hat | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | th_lo90 | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | rnd2 - rnd | th_hi90 | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | theta_filt | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | theta_hat | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | th_lo90 | H | 20058 | 18 | 0 |
| hard theta = counterpart theta (all rows) | hall2 - hall | th_hi90 | H | 20058 | 18 | 0 |
| k_t = ref's k_t at every search step | rnd2 |  | H | 11888 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | rnd2 |  | H | 11888 | 18 | 0 |
| entrance count o_th_n | rnd2 |  | H | 10495 | 18 | 0 |
| entrance count o_dl_n | rnd2 |  | H | 10495 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_dq | H | 10495 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_ddl | H | 10495 | 18 | 0 |
| rnd2 theta set = rnd theta set (same columns) | rnd2 - rnd | o_th_corr_w | H | 10495 | 18 | 0 |
| k_t = ref's k_t at every search step | hall2 |  | H | 11888 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | hall2 |  | H | 11888 | 18 | 0 |
| entrance count o_th_n | hall2 |  | H | 10495 | 18 | 0 |
| entrance count o_dl_n | hall2 |  | H | 10495 | 18 | 0 |
| k_t = ref's k_t at every search step | hallA |  | H | 11888 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | hallA |  | H | 11888 | 18 | 0 |
| entrance count o_th_n | hallA |  | H | 11888 | 18 | 0 |
| entrance count o_dl_n | hallA |  | H | 11888 | 18 | 0 |
| k_t = ref's k_t at every search step | top1th |  | H | 11888 | 18 | 0 |
| recall exactly at its trigger steps (tf_err written) | top1th |  | H | 11888 | 18 | 0 |
| entrance count o_th_n | top1th |  | H | 10495 | 18 | 0 |
| entrance count o_dl_n | top1th |  | H | 10495 | 18 | 0 |

Hard heads and counts: all 0.
