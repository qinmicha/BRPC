# Version v4.1a (controls that replace more than the theta prior's source; no head reads the truth)

Runs: S6: figs\recall\s02\v4.1\a\S6 (profile p41aS6, version v4.1a, code 6e359f2, 18 of 18 jobs); H: figs\recall\s02\v4.1\a\H (profile p41aH, version v4.1a, code 6e359f2, 18 of 18 jobs).
Seeds: 10, 11, 12 (mean [95% t interval over the seeds]).
Seeds per cell: S6: 10, 11, 12; H: 10, 11, 12.  Pooled lines: the seeds of every cell, 10, 11, 12.
Discrepancy cap (dl_cap) of hall2 / hallA: hall2: 32, hall2:M1: 32, hallA: 32, hallA:M1: 32 (0 = every candidate; n = a uniform random subset of n candidates when there are more).

Every job of every folder is finished, of version v4.1a with oracle_diag, every job of a cell has the same heads, its raw rows cover every head and the local learner at every batch, and every stream has the columns the tables read.

Heads in each cell: S6: PS, flat, flat:M1, hall, hall2, hall2:M1, hall:M1, hallA, hallA:M1, loc, loc:M1, off, ref, ref:M1, rnd, rnd2, rnd2:M1, rnd:M1, top1th, top1th:M1; H: PS, flat, flat:M1, hall, hall2, hall2:M1, hall:M1, hallA, hallA:M1, loc, loc:M1, off, ref, ref:M1, rnd, rnd2, rnd2:M1, rnd:M1, top1th, top1th:M1.

Heads are named from their HeadSpec fields in the meta files, never from their names: PS the restart baseline of the cell (the local learner); off the disabled head; ref particle fused head, theta prior and discrepancy from the response retrieval (":e0.45:tfp", the method); flat flat theta prior, discrepancy from the response retrieval (":e0.45:tfpflat"); rnd v4o theta-only control: theta prior from k_t candidates drawn at random, discrepancy from the response set; hall v4o theta-only control: theta prior from all candidates, discrepancy from the response set; loc improved local (":tfploc": flat theta prior, fresh discrepancy, at every batch; nothing from history); rnd2 theta prior AND discrepancy from the same k_t random candidates (the entrances of rnd), equal weights; hall2 theta prior from all candidates, discrepancy from all candidates (at most dl_cap of them, a uniform random subset; the cap is printed in the header), equal weights; hallA as hall2 at every search step with candidates: no response distance anywhere (its sets in the order of the entrance index; M1 start weight 1/2); top1th theta prior from the response-nearest entrance alone (weight 1), discrepancy from the response set; ":M1" mixture with the local learner (else hard decision). rnd2, hall2 and top1th search as ref (same trigger, k_t and M1 start weight) on ref's random positions (common random numbers); hallA recalls also where ref does not and draws on random positions of its own (independent). The theta of a hard particle head never reads its discrepancy: rnd2 has rnd's theta and hall2 hall's theta in every row (checked), so rnd2 - rnd and hall2 - hall are 0 in theta for the hard heads and show the discrepancy source in the forecast metrics.

## Answers (cell pooled(S6+H), tau sources pooled; lower is better in both metrics; call by the interval)

| question | A - B | metric | subset | value | call |
|---|---|---|---|---|---|
| random theta prior and discrepancy vs the response retrieval | rnd2 - ref | theta_err | all | +0.012 [+0.007, +0.018] | ref better |
| random theta prior and discrepancy vs the response retrieval | rnd2 - ref | theta_err | rev3 | +0.028 [+0.018, +0.038] | ref better |
| random theta prior and discrepancy vs the response retrieval | rnd2 - ref | rmse_f | all | +0.140 [+0.113, +0.168] | ref better |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2 - rnd | theta_err | all | +0.000 [+0.000, +0.000] | identical (0 in every seed) |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2 - rnd | theta_err | rev3 | +0.000 [+0.000, +0.000] | identical (0 in every seed) |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2 - rnd | rmse_f | all | +0.132 [+0.103, +0.162] | rnd better |
| all-history theta prior and discrepancy vs the response retrieval | hall2 - ref | theta_err | all | +0.010 [+0.006, +0.014] | ref better |
| all-history theta prior and discrepancy vs the response retrieval | hall2 - ref | theta_err | rev3 | +0.024 [+0.018, +0.030] | ref better |
| all-history theta prior and discrepancy vs the response retrieval | hall2 - ref | rmse_f | all | +0.131 [+0.106, +0.156] | ref better |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2 - hall | theta_err | all | +0.000 [+0.000, +0.000] | identical (0 in every seed) |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2 - hall | theta_err | rev3 | +0.000 [+0.000, +0.000] | identical (0 in every seed) |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2 - hall | rmse_f | all | +0.124 [+0.097, +0.151] | hall better |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA - hall2 | theta_err | all | -0.010 [-0.021, +0.001] | too wide (interval contains 0) |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA - hall2 | theta_err | rev3 | -0.005 [-0.011, +0.001] | too wide (interval contains 0) |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA - hall2 | rmse_f | all | +0.017 [+0.004, +0.031] | hall2 better |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA - ref | theta_err | all | +0.0001 [-0.008, +0.008] | too wide (interval contains 0) |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA - ref | theta_err | rev3 | +0.019 [+0.016, +0.021] | ref better |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA - ref | rmse_f | all | +0.148 [+0.110, +0.186] | ref better |
| theta prior from the response top 1 alone vs the response set | top1th - ref | theta_err | all | -0.0003 [-0.004, +0.003] | too wide (interval contains 0) |
| theta prior from the response top 1 alone vs the response set | top1th - ref | theta_err | rev3 | -0.002 [-0.005, +0.001] | too wide (interval contains 0) |
| theta prior from the response top 1 alone vs the response set | top1th - ref | rmse_f | all | -0.001 [-0.001, -0.0003] | top1th better |
| the method vs the improved local (nothing from history) | ref - loc | theta_err | all | -0.031 [-0.055, -0.007] | ref better |
| the method vs the improved local (nothing from history) | ref - loc | theta_err | rev3 | -0.093 [-0.158, -0.028] | ref better |
| the method vs the improved local (nothing from history) | ref - loc | rmse_f | all | -0.018 [-0.032, -0.004] | ref better |
| random theta prior and discrepancy vs the response retrieval | rnd2:M1 - ref:M1 | theta_err | all | +0.014 [+0.002, +0.026] | ref:M1 better |
| random theta prior and discrepancy vs the response retrieval | rnd2:M1 - ref:M1 | theta_err | rev3 | +0.022 [+0.012, +0.033] | ref:M1 better |
| random theta prior and discrepancy vs the response retrieval | rnd2:M1 - ref:M1 | rmse_f | all | +0.053 [+0.051, +0.055] | ref:M1 better |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2:M1 - rnd:M1 | theta_err | all | +0.006 [-0.001, +0.013] | too wide (interval contains 0) |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2:M1 - rnd:M1 | theta_err | rev3 | +0.002 [-0.001, +0.006] | too wide (interval contains 0) |
| discrepancy from the random set vs from the response set (same random theta prior) | rnd2:M1 - rnd:M1 | rmse_f | all | +0.048 [+0.045, +0.051] | rnd:M1 better |
| all-history theta prior and discrepancy vs the response retrieval | hall2:M1 - ref:M1 | theta_err | all | +0.012 [+0.002, +0.023] | ref:M1 better |
| all-history theta prior and discrepancy vs the response retrieval | hall2:M1 - ref:M1 | theta_err | rev3 | +0.020 [+0.010, +0.031] | ref:M1 better |
| all-history theta prior and discrepancy vs the response retrieval | hall2:M1 - ref:M1 | rmse_f | all | +0.052 [+0.048, +0.057] | ref:M1 better |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2:M1 - hall:M1 | theta_err | all | +0.005 [-0.0003, +0.010] | too wide (interval contains 0) |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2:M1 - hall:M1 | theta_err | rev3 | +0.002 [-0.002, +0.006] | too wide (interval contains 0) |
| discrepancy from all history vs from the response set (all-history theta prior) | hall2:M1 - hall:M1 | rmse_f | all | +0.048 [+0.043, +0.053] | hall:M1 better |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA:M1 - hall2:M1 | theta_err | all | -0.005 [-0.010, +0.001] | too wide (interval contains 0) |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA:M1 - hall2:M1 | theta_err | rev3 | +0.0005 [-0.004, +0.005] | too wide (interval contains 0) |
| recall at every search step, no distance vs the response trigger (both all-history) | hallA:M1 - hall2:M1 | rmse_f | all | -0.006 [-0.009, -0.004] | hallA:M1 better |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA:M1 - ref:M1 | theta_err | all | +0.008 [-0.001, +0.017] | too wide (interval contains 0) |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA:M1 - ref:M1 | theta_err | rev3 | +0.021 [+0.009, +0.032] | ref:M1 better |
| unconditional historical prior (no retrieval mechanism) vs the method | hallA:M1 - ref:M1 | rmse_f | all | +0.046 [+0.039, +0.052] | ref:M1 better |
| theta prior from the response top 1 alone vs the response set | top1th:M1 - ref:M1 | theta_err | all | -0.0004 [-0.002, +0.002] | too wide (interval contains 0) |
| theta prior from the response top 1 alone vs the response set | top1th:M1 - ref:M1 | theta_err | rev3 | -0.001 [-0.004, +0.001] | too wide (interval contains 0) |
| theta prior from the response top 1 alone vs the response set | top1th:M1 - ref:M1 | rmse_f | all | -0.001 [-0.001, -0.0002] | top1th:M1 better |
| the method vs the improved local (nothing from history) | ref:M1 - loc:M1 | theta_err | all | -0.016 [-0.032, +0.001] | too wide (interval contains 0) |
| the method vs the improved local (nothing from history) | ref:M1 - loc:M1 | theta_err | rev3 | -0.061 [-0.105, -0.018] | ref:M1 better |
| the method vs the improved local (nothing from history) | ref:M1 - loc:M1 | rmse_f | all | -0.034 [-0.050, -0.019] | ref:M1 better |
