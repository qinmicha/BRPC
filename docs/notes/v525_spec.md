# v5.25: a remembered discrepancy. Does borrowed history beat the paper's methods in predicting the response? (exploratory; limits fixed before any scored run)

Status: written 2026-12-24 (Chicago), before any scored run; origin: consultation 50 (sections 1 and 4) and the independent review of the same day. Designed and piloted on streams that are not scored here (stream seeds 1083-1085,
splits 430-455) but are redraws of the same 1,200 rows: every number describes, none confirms. v5.12, its companion, v5.22 and v5.23 are untouched. New code only in tools/recall_memory/, results in figs/recall/s25/; nothing under
calib/ or in another tools/ folder changes. Never stream seeds 1090-1092 or splits 500-529.

## Question
One batch ahead (batch t+1 from data through batch t): does borrowing history from an earlier visit of the same regime beat B-E, C-E and RRA, and how much of it is the borrowed theta, the borrowed discrepancy, or both?

## What v3-v4o did, and why this is not a repeat
- v3 / v3p borrowed, with the fused theta, the discrepancy of archived checkpoints: a fixed-support GP state per entrance, frozen at the old visit's theta. v4 ran the 2 x 2 on the synthetic MultiRegime streams (1-D input, noise sd 0.2,
  seeds 10-14, 30 streams a cell). Forecast RMSE at early revisits (n 2-4), both minus the restart baseline: -0.052 [-0.062, -0.041], -0.024, -0.067, -0.057 on levels 0.19-0.37 (13-21 %); over all batches 2-10 %; discrepancy alone
  minus neither -0.039 / -0.027 / -0.008 / -0.037, theta alone -0.009 / 0.000 / -0.027 / -0.006. v4o: an oracle choice of the discrepancy's entrances gained 0.007, so retrieval was not the limit. After v4.2 the screens scored theta
  alone, and the PlantSim line (v4.4 dim to v5.23) never carried a discrepancy.
- Different now: (1) the plant's rows have no observation noise: the residual of 0.10 is all structure, where v4's floor was noise of 0.2; (2) v3-v4 paired a frozen discrepancy with whatever theta the new visit had (the workdoc's own
  caveat); here rows are stored and the discrepancy is recomputed for every particle (pilot, same gate, revisits: -39 % and -40 % against -23 % and -30 % for the frozen form); (3) five inputs and 4 or 20 rows a batch: a segment cannot
  learn its discrepancy alone; (4) the baseline is the paper's own code with prediction on, and the retrieval is the real one.

## Streams and theta filters (nothing new)
- R4 and R20 of figs/recall/s13: tools.compare_brpc_plantsim.rebuilt(arm, seed, split), stream seeds 1080-1082, splits 400 + 10 (seed - 1080) + j, j = 0..9: 30 streams each, never pooled. Plant responses, emulator A
  (nn_std.bundle.joblib), prior box [1, 30] min. The paper's code runs with seed = split id as in s13, ours with v5.22's key.
- True boundaries: a method learns that a segment began when the responses of its first batch arrive. The forecast of that batch comes from the old segment's state, for every method. The inputs of batch t+1 are known before its forecast.
- Theta: v5.22's filter as it is. tools.recall_grid.arms.run over tools.recall_refit.filters.Shared(batches, recall_nine.networks.Emulators()) with one tools.recall_compare.particles.Arm, key particles.key(arm, seed, split, 0):
  1,024 particles, redraw share 0.25 with its importance weights, q 0.4833 min, h 0.02, noise s_t^2 = max(0.10^2, smallest SSE / N), retrieval eps 0.45 over windows of m = 6 batches, refreshed at n = 1..6 and then kept, prior
  0.25 U + 0.75 H, veto lam > 1/3 (summarize_v58.veto_choice) kept from n = 6. No weight, evidence or distance reads the discrepancy. Kept after every batch t: the particles and weights of the flat run (the LOCAL law), those of the
  borrowing run where the veto takes it and of the flat run elsewhere (the BORROW law), and the selection (entrances, weights) of arms.run's row.

## Discrepancy and forecast (new)
- Standardised inputs x and responses y as in the stream's batches; f(x, theta) = emulator A. Inside one regime y = f(x, theta) + delta(x) + e, delta ~ GP(0, tau^2 c), e ~ N(0, rho tau^2), c(x, x') = exp(-|x - x'|^2 / (2 l^2)),
  l = 0.96, rho = 0.0144: one maximum-likelihood fit to the 1,200 MODE 0 rows with their recorded theta (kernel on x and theta, zero mean, nugget). Mode 0 has the same 1,200 input rows as mode 1 with other theta and other responses
  (no (x, theta) pair in common); none of its responses is in an R4 or R20 stream; its subsets give l 0.89-0.98. The scale differs sixfold between levels, so tau^2 ~ inverse gamma(1, 0.10^2), centred on the filter's floor, is integrated out.
- For rows D (X_D, y_D), a forecast row x* and a particle theta_i with weight w_i: C = c(X_D, X_D) + rho I; a = C^-1 c(X_D, x*); u = 1 + rho - c(x*, X_D) a; r_i = y_D - f(X_D, theta_i); mu_i = f(x*, theta_i) + a' r_i;
  b_i = 0.10^2 + r_i' C^-1 r_i / 2; nu = 2 + |D|. Forecast law: sum_i w_i Student-t_nu(centre mu_i, squared scale 2 b_i u / nu). Point forecast: sum_i w_i mu_i, taken to raw NetRevenue by the runner's inverse transform, as the paper's
  runner treats its own mean. Interval: the 5 % and 95 % points of the mixture after thinning to 128 equally weighted particles (one systematic draw, offset 1/2), by bisection; the ends go through the same transform.
- Simpler forms were piloted and dropped: against the GP, a ridge on (1, x) is 72-100 % worse at revisits and an offset 88-121 %; the GP with a6's or the runner's default values is 2-20 % worse than with the mode 0 values.
- No double counting: (1) no discrepancy function is stored; a row enters only through r_i, with the same theta_i on both sides, so what theta explains of a row is never added again by delta; (2) history reaches theta only through
  the stored laws in the prior H, never as likelihood factors, and reaches delta only through rows; (3) the floor 0.10 of the theta likelihood is not added to the forecast variance: tau takes its place; (4) weights and veto stay free of
  delta. Consequence, seen in the pilot: where the borrowed rows cover x*, a shift of theta is cancelled by a' f(X_D, theta), so the forecast hardly depends on which theta law is used.

## Memory
- Stored per closed segment: its rows (x, y), its smoothed theta laws as now, and a regime label. Theta is pooled as now (a mixture of the retained entrances' laws, never a product). The discrepancy is pooled by rows.
- Candidate after batch t: the closed segment with the largest summed weight of its retained entrances (ties: the earliest); candidate rows H = all rows of the closed segments that carry its label. No selection: no candidate.
  (Summing the weights per label fails: two visits of a neighbouring level outvote one visit of the right level; pure candidates 74 % against 99.9 %.)
- The discrepancy's check, after every batch, with fbar = sum_i w_i f(., theta_i) of the LOCAL law and the segment's rows so far (X, y): S_hist = mean of (y - fbar(X) - c(X, X_H) (c(X_H, X_H) + rho I)^-1 (y_H - fbar(X_H)))^2,
  S_sim = mean of (y - fbar(X))^2. Borrow the rows H iff S_hist < max(0.10^2, S_sim): the history alone must predict what the segment has shown within the filter's own noise scale. One decision per batch, shared by arms 3 and 4.
- Label at a segment's close: the candidate's label if the check accepted after its last batch, otherwise a new one. Segments shorter than six batches leave rows and a label, no entrance.
- Check refuses, no candidate or no history: the forecast is the arm's own without borrowed rows, number for number. The veto governs theta alone: where it refuses, the BORROW law is the LOCAL law, and the discrepancy still follows
  its own check (a wrong candidate that passes the check is the one unprotected case: W measures it).

## Arms (D = the current segment's rows through batch t, plus the borrowed rows) and the paper's methods
- 1 local: LOCAL law, no borrowed rows. 2 borrow theta (the veto method): BORROW law, none. 3 borrow discrepancy: LOCAL law, H when the check accepts. 4 borrow both: BORROW law, H when the check accepts.
- References, no claim rests on them: S simulator only (LOCAL, D empty); O arm 4 with all closed rows of the true level and no check; V arm 4 with H whenever the veto borrows and labels given by the veto (the first design);
  W control: arm 3 offered, instead of H, all closed rows of the nearest other level (ties: the lower), through the same check.
- B-E, C-E, RRA through tools.compare_brpc_plantsim as in fable_review/code/a11_brpc_response.py::brpc: runner(), method_meta, patched(R, st, "ours", all segment starts, fast False, log), R.run_plantSim(1, meta, batch, csv_path,
  seed = split id); noise 0.05 (published) and 0.10 (sigma_eps_s): six configurations (v5.22's adaptive noise for them is left out: its patch is not final). Kept: y_pred_hist (raw), y_var_hist divided by the y scaler's squared scale (standardised variance), theta_hist. "Best" = for a stream type and
  a table column, the configuration with the lowest mean over the 30 streams: chosen on the scored rows, in the paper's favour; all six are printed.

## Scores
- A forecast row carries n, the number of its batch in its true segment, and the kind of that segment. Strata: N1 (n = 1, the first batch after a change), REV (revisits, n >= 2), FIRST (first visits, n >= 2, the first segment
  included), PRED = REV + FIRST, ALL = N1 + PRED (the paper's Response RMSE). RMSE over the rows of a stratum in raw NetRevenue (the standardised scale beside it), per stream; ratios paired per stream; reported: mean, range and
  count below 1 over the 30 streams and the mean per stream seed. Streams are redraws: their spread is no sampling error of new data.
- PRIMARY, fixed now: RMSE on PRED, arm 4 against Best.
- The first batch after a change is shown, not hidden: N1 and ALL are columns of every table; one table gives the RMSE by n = 1, 2, 3, 4, 5-8, 9-12 for revisits and first visits; each method's share of squared error at n = 1 is printed.
- Also: the gates by n (rule fired, candidate of the true level, check, veto, false borrowing at first visits, W accepted), labels against levels, pooled rows against the rows of the true level; coverage and mean standardised width
  of the 90 % intervals by stratum and for 5-10 and 15-30 min, the paper's as mean +- 1.645 sd on the standardised scale.

## Readings, fixed now (means over the 30 streams of the per-stream ratios; each on R4 and on R20)
1. PRED: arm 4 / Best <= 0.85 on R4 and <= 0.90 on R20 (on R20 only 3 of 8 batches with n >= 2 are revisits).
2. REV: arm 4 / Best <= 0.80 (the review's line, set before this pilot).
3. REV: arm 4 / arm 1 <= 0.80: the gain is the history's, not that of our filter or kernel.
4. FIRST: arm 3 / arm 1 <= 1.02 and arm 4 / arm 1 <= 1.05: no price where there is no history.
5. ALL: arm 4 / arm 1 <= 1.00, and N1: arm 4 / arm 1 within 0.98-1.02.
6. W accepted in at most 0.5 % of its batches, and W / arm 1 <= 1.03 on PRED.
Killed: reading 1, 2 or 3 missed on either stream type; then borrowing history gives no clear win in response prediction and the direction ends until new data. Readings 4-6 missed: no claim until the gate is repaired, on other splits.
What theta and the discrepancy each give is read from arm 2 / arm 1, arm 3 / arm 1 and arm 4 / arm 3, whatever they show. Nothing is retuned after the scored run. What may be said:
- All readings met: "From the second batch of a segment on, memory of earlier visits lowers the one-batch-ahead response RMSE by x % against the best of the paper's configurations (y % at revisits); borrowing theta alone changes it by
  z %; over the whole stream the paper's own metric moves by w %, because the first batch after a change, which nobody can forecast, carries 85-96 % of the squared error." The four numbers always together.
- Under the paper's own metric (ALL) no win is claimed whatever the outcome (pilot: -0.7 % on R20, -4.0 % on R4 against Best). The win, if any, is on the batches that can be forecast; who does not accept that reading has no win here.
  Intervals are described, not claimed.

## Is it fair to the paper's methods?
- Equal: rows and order, emulator A, box, the boundaries and the moment they are revealed, the inputs of the batch to forecast. Nobody gets a level, a label or the kind of a visit.
- Ours only: (1) the memory, which is the treatment; (2) l and rho from mode 0 of the same plant, offline and with its recorded theta, where the paper's code fits its kernel on a segment's first rows (E) or refits it every batch
  (RRA): arm 1 has this too, so arm 4 / arm 1 is free of it and arm 1 / Best measures it; (3) a noise scale that reads the current batch's responses, after their forecast is scored.
- Theirs only: the best of six configurations chosen on the scored rows; RRA's refit of its kernel on the segment's own rows.
- Not neutral: R4 and R20 are our replays. Every level returns exactly and its emulator error with it, without observation noise; a method built to restart is asked to remember. The result says what memory adds to a restart where
  there is something to remember. A near-return, a noisy response and a repaired emulator (v5.23) are not tested.
- ALL cannot separate methods: the error at n = 1 differs between methods by 1-2 % for reasons that are not forecasting (the old segment's theta), which is as much as everything behind it.

## Checks the code must pass before the scored run (development streams: seeds 1083-1085, splits 430-459)
1. Guards: seeds 1090-1092 and splits 500-529 refused everywhere; no test reads a scored stream.
2. The posterior means of the LOCAL and BORROW laws and the veto's choices equal v5.22's flat and veto (tools.recall_compare.ours.Ours.run) exactly (pilot: they do).
3. No look-ahead: replacing the responses of all batches from t+1 on by random numbers changes no forecast, interval, check or label of the batches up to t+1, exactly, and changes later ones (three t per stream, one a segment's last batch).
4. Identities: arm 3 = arm 1 and arm 4 = arm 2 bit for bit wherever no rows are borrowed; all four equal in the first segment; sum_i w_i mu_i = fbar(x*) + a' (y_D - fbar(X_D)) to 1e-10; one particle: the interval is the Student-t
   quantile to 1e-6; a row of D equal to x* returns its y as rho -> 0; thinning to 128 moves no interval end by more than 0.005.
5. Kernel and scale: a script refits l and rho on mode 0 alone and lands in 0.94-0.98 and 0.012-0.017 (the constants are then used as written); our inverse transform equals the runner's on all 1,200 rows to 1e-9 relative.
6. The paper's runs: FedStream's check passes; y_true_hist equals our rows; theta_hist equals the saved s13 runs of the same configuration (18 R4 and 9 R20 streams) exactly: prediction on changes no theta.
7. Reference: with the theta laws from the 1,201-point grid (recall_grid.arms.GridArm, veto log Z(H) - log Z(U) > log 1/3) the RMSE on PRED of every arm is within 1 % of the particles' per stream on six development streams.
8. The pilot's particle runs of 1083:430, 1084:440 and 1085:450 (pilot/out/p10_R4p.pkl, p10_R20p.pkl; if the scratchpad is gone, pilot/p10_final.py makes them again) are reproduced within 0.5 % on PRED for arms 1-4.

## Run, time, outputs
- Order: tests, freeze (commit code and spec), the scored run once. Two processes at most, OMP_NUM_THREADS=1. Per stream one file with every forecast row (stream, batch, n, kind, level for scoring only, response, forecast and
  interval of every arm and method, gate facts); tables.md with the tables above; the commit and the digests of code and data.
- Time (pilot code, this Mac): ours 32 s (R20) and 90 s (R4) a stream, 1.0 h; the paper's six configurations 170 s (R20) and 443 s (R4, of which RRA 2 x 160 s) a stream, 5.1 h; about 3.1 h of wall time on two processes. If that is too long: splits j < 5 for every method alike, decided before the run.
- If the readings hold: the same with boundaries from the paper methods' alarms (v5.22's replay arm), then a frozen evaluation beside v5.12's for the delivered panels.

## Pilot (18 development streams per type, exact 1-D grid laws unless stated; mean of per-stream ratios with a 95 % t interval over streams, which are redraws and not independent)
| | R4 | R20 |
|---|---|---|
| arm 1 RMSE, thousands: REV / FIRST / N1 / ALL; share of squared error at n = 1 | 47.0 / 46.0 / 378 / 116; 0.85 | 42.3 / 37.0 / 387 / 171; 0.96 |
| arm 2 / arm 1: REV; FIRST | -1.1 % [-1.8, -0.4]; +2.2 % [-1.2, +5.7] | -0.7 % [-1.3, -0.1]; 0 |
| arm 3 / arm 1: REV; FIRST | -36.4 % [-40.4, -32.4]; 0 exactly | -45.4 % [-48.6, -42.1]; 0 exactly |
| arm 4 / arm 1: REV; PRED; ALL | -36.6 % [-40.3, -32.9]; -25.3 % [-28.9, -21.7]; -3.4 % [-3.9, -3.0] | -45.6 % [-48.8, -42.4]; -16.8 % [-19.3, -14.3]; -0.7 % [-0.9, -0.4] |
| arm 4 / arm 3, REV; arm 4 / O (true level), REV | -0.2 % [-0.9, +0.5]; +9.3 % [+4.1, +14.6] | -0.4 % [-0.9, +0.1]; +3.4 % [-3.8, +10.5] |
| check accepts: revisit batches; first visits; W | 98.1 % (96 % at n = 1); 0 of 448 offered; 1 of 4,968 | 99.3 %; 0 of 216; 0 of 972 |
| veto accepts: revisit batches; first visits | 99.3 %; 4 of 49 offered at n = 1, none later | 97.1 %; 0 |
| 90 % intervals, arm 4 and arm 1: coverage (width) at n >= 2 | 0.92 (0.11 at revisits) and 0.94 (0.22) | 0.91 (0.09) and 0.92 (0.16) |
| particles against the grid, PRED, 6 streams: mean; worst stream | -0.06 %; 0.5 % | 0.00 %; 0.06 % |
| arm 4 / Best, 6 streams: PRED; REV; FIRST; ALL; N1 | -28.0 % [-37.6, -18.3]; -37.9 % [-49.2, -26.6]; -2.7 % [-6.7, +1.2]; -4.0 % [-5.1, -2.9]; +1.1 % | -21.1 % [-28.4, -13.7]; -47.6 % [-53.3, -41.9]; -3.8 % [-10.8, +3.2]; -0.7 % [-1.4, 0.0]; +0.2 % |
| arm 1 / Best on PRED, 6 streams (not history; Best = RRA, noise 0.10) | -4.1 % [-5.6, -2.6] | -3.5 % [-11.2, +4.1] |
Also seen: W without any check is 5-6 times worse than local (235-243 thousand): the gain belongs to the matched regime, and a gate is needed. One visit instead of the pooled regime: +17.6 % at R4 revisits. A GP on y without the
simulator: 7-28 % better than local at revisits, 2-3 times worse at first visits. The paper's 90 % intervals: coverage 0.91-0.99 at widths 0.28-0.46 against ours at 0.09-0.22. Not a matter of scale or of one level: on the
standardised scale arm 4 / Best on PRED is -27 % (R4) and -20 % (R20), and at revisits arm 4 / arm 1 lies between -31 % and -54 % at each of the six levels. Record: /private/tmp/claude-501/s/202570774666/scratchpad/v525_design/pilot/
(README.md lists every script, p00-p14, and what it looked at; p10_final.py is a working reference of the algorithm, not production code; out/p11_R4.txt and out/p11_R20.txt hold the tables above).

## Amendment of 2026-12-24 (Chicago), before the code: corrections of consultation 52. It overrides the text above where they differ
1. Repeated observations. The mode 1 rows t = 47 and t = 180 are the same observation (inputs, revenue, theta) and can fall into different visits; 16 rows share an input vector with another row. Rule for every method alike: both copies of
   the repeated observation are left out of all scores, and a borrowed row that is the other copy of a row in the current segment or in the batch to forecast (known from the physical row ids alone) is dropped from H. Row ids are
   carried through and checked for uniqueness. Sensitivities: scores with the two copies, and scores without all 16 rows.
2. Three response measures, all printed for every arm and method, on PRED, REV, FIRST and the whole stream: (a) RMSE over pooled rows (primary on PRED, unchanged); (b) the mean over batches of the batch RMSE, which is what the paper's runner
   writes as y_rmse; (c) the runner's y_rel_rmse. The sentence "ALL is the paper's Response RMSE" is withdrawn: the runner's y_rmse is (b). In the pilot arm 4 against Best on the whole stream is -4.0 % / -0.7 % in (a) and -19.0 % / -6.0 % in (b)
   (R4 / R20). No reading is attached to (b): it was seen before the limits were written. "Best" is chosen separately for every measure and column and named there.
3. Whole-stream results stand in the main table beside the primary, with n = 1 and its share of the squared error. The first batch after a change is called "not predicted by any method here", never unpredictable.
4. The look-ahead test (check 3) also covers the paper's methods, and the check of their theta compares whole trajectories exactly, not rounded RMSE.
5. The study is exploratory: 15 of the 30 scored splits per stream type were already looked at in the review of the same day. Paired ranges and means per stream seed are reported, no confidence claims.
6. Wording: "adaptive modular prediction"; the check of the history uses the segment's responses that also shaped the local theta (causal, but in-sample). Arm 3 against arm 1 is the cleanest attribution to history.
7. Added sensitivity: arms 1 and 3 with the kernel values l and rho fitted without mode 0: maximum likelihood on the rows of the first segment of the stream, then fixed.

## Second amendment (2026-12-25, before the scored run; consultation 55, code review)
- The sentence for "all readings hold" credits memory only with the step from arm 1 to arm 4 (arm 1 = the same filter, kernel and noise scale without memory); the advantage over the paper's best configuration is named as that of the
  whole procedure. If arm 4 is not below arm 1 on PRED the text says that memory did not help. The readings and limits are unchanged.
- The kernel sensitivity (1, 3, 1k, 3k) leaves out, for all four arms, the first batch after the first segment, because 1k and 3k know there that the segment has ended; it prints measures a, b and c.
- The check against the grid (limit 1 % of the RMSE) covers every arm used in a reading, W included.
