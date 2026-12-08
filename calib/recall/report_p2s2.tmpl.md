# Soft Historical Recall, P2 step 2: random-history control, retrieval accuracy, intervals, reflection, segment-weighted pool

Branch `recall-experiments` (local, not pushed), runs of 2026-12-08. Test seeds 0 to 29 on the P1 / step 1 streams
(MultiRegime, design H, K = 10, rho_s = 0.25, 80 segments, data noise 0.2), both phase modes, oracle, wCUSUM and BOCPD
tau, sigma_eps = 0.2. Nothing was retuned; m and beta were not touched.

Every table is copied by `calib/recall/build_report.py` from `figs/recall/s02/step2/summary/tables.md`; nothing is
retyped. Cells are the mean over the 30 test seeds of the within-seed paired difference with a 95% t-interval, unless a
table says "levels". The two phase modes are never pooled. `ls_joint` is the exact joint log score of the next batch
divided by its size (nats per point, higher is better); `rmse_f` is the RMSE of the forecast mean against the noiseless
curve (lower is better). Ranges in the text are over the six cells (three tau sources x two phase modes) unless a tau
source is named.

## 1. Answers in brief

**A. Random-history control: the log score gain does not come from choosing the right history; the RMSE gain does.**

- Primary 1 (log score, all forecasts). The method minus its control is +0.015 and +0.016 with oracle tau, zero with
  wCUSUM tau (+0.007 and -0.003, intervals include zero) and -0.020 and -0.018 with BOCPD tau, where the control is
  better. At eps = 0.45 it is +0.027 to +0.041 (oracle), +0.012 to +0.016 (wCUSUM) and -0.009 to -0.017 (BOCPD). The
  control itself gains +0.20 to +0.69 over the restart baseline, the method +0.18 to +0.69.
- Primary 2 (RMSE, first three forecasts after the first batch of a true revisit). The method is better than its control
  in every cell: by 0.010 to 0.052 at eps = 1.5 and by 0.023 to 0.053 at eps = 0.45; every interval excludes zero.
  Counting only the forecasts made after the restart on the revisit: 0.031 to 0.064 and 0.035 to 0.068. There the
  control at eps = 1.5 is 0.014 to 0.019 worse than the baseline with oracle and wCUSUM tau and 0.010 to 0.013 better
  with BOCPD tau.
- Over all forecasts the method's RMSE is 0.016 to 0.026 (eps = 1.5) and 0.023 to 0.031 (eps = 0.45) below its
  control's, and its CRPS 0.007 to 0.012 below.
- Before the restart and on the first batch of a new segment the choice of entrances does not help: there the control
  is as good or slightly better.

**B. Main table (eps = 1.5, eps = 0.45, equal-weight pool).**

- Primary 1: +0.18 to +0.69 (eps = 1.5), +0.15 to +0.44 (eps = 0.45), +0.22 to +0.72 (equal-weight pool). The pool
  without matching is level with eps = 1.5 with oracle tau and 0.02 to 0.04 above it with detected tau.
- Primary 2: 0.032 to 0.073 lower than the baseline (eps = 1.5) and 0.037 to 0.064 lower (eps = 0.45). The equal-weight
  pool is 0.020 to 0.024 worse than the baseline with oracle tau and 0.033 to 0.050 better with detected tau.
- eps = 0.45 against eps = 1.5 on primary 2 changes sign with the tau source: 0.011 to 0.013 better with oracle tau,
  0.026 to 0.028 worse with wCUSUM tau, 0.005 to 0.009 worse with BOCPD tau. The reason is the detection delay: with
  detected tau 36 to 48% of these forecasts are made before the restart. After the restart eps = 0.45 is better in all
  six cells (by 0.008 to 0.022); before the restart eps = 1.5 is better by 0.031 to 0.083, and the equal-weight pool is
  better still.

**C. Is the lower RMSE of eps = 0.45 from the right history or from borrowing less? (Section 4.4)**

- In the mixture it is not from borrowing less. Over all forecasts, the batches where both thresholds borrow on a
  revisit contribute -0.0045 to -0.0072 to the RMSE difference; the batches where only eps = 1.5 borrows contribute
  +0.002 to +0.010 on revisits (eps = 0.45 loses there) and about zero on first visits.
- With the hard decision about half is from borrowing less: not borrowing on first visits contributes -0.008 to -0.011
  and the batches where both borrow on a revisit -0.007 to -0.013, out of -0.013 to -0.026.
- The control cannot say that eps = 0.45 identifies better history. The choice of entrances is worth the same at both
  thresholds (after the restart the difference of the two is -0.0005 to -0.010 and five of six intervals include
  zero); the rest of the advantage also appears between the two random controls. So the advantage sits in the batches
  where both borrow, and it goes with the smaller pool of eps = 0.45; whether "smaller" or "closer" is the cause this
  run does not separate.

**D. Retrieval accuracy.**

- Revisits: the weight on entrances of the correct regime is 0.37 to 0.49 at eps = 1.5 and 0.49 to 0.58 at eps = 0.45;
  random drawing gives 0.11 to 0.13. The closest entrance is of the correct regime at 66 to 76% of the search steps.
- First visits: eps = 1.5 borrows at 99.7% or more of the search steps (23 to 27 entrances); eps = 0.45 borrows at 43 to
  56% (5 to 8 entrances), 67 to 78% at the first step and 26 to 40% at the sixth.

**E. Intervals after a restart.** The baseline covers too little everywhere, not only after a restart: its 90% interval
covers 0.79 to 0.82 in the first three forecasts after a restart and 0.78 to 0.83 over all forecasts. The recall
mixtures cover 0.87 to 0.91 after a restart with intervals 10 to 28% wider. The random controls have the same coverage
(0.87 to 0.90). A widened baseline is therefore the control still missing for the log score; the RMSE results do not
depend on it. I recommend running it (Section 6).

**F. Reflection of the theta random walk** changes little and no conclusion: baseline log score -0.014 to +0.017 and
RMSE 0.001 to 0.005 lower; recall heads RMSE 0.003 to 0.014 lower and theta error 0.006 to 0.084 lower.

**G. Pool weighted by all batches of the current segment** lowers RMSE by 0.017 to 0.026 in every cell, at both
thresholds and equally for the equal-weight pool, so it is not a matching effect. Log score: +0.03 with oracle tau,
about zero with BOCPD tau, -0.04 to -0.05 with wCUSUM tau at eps = 1.5.

**H. Slow drift.** The gain from borrowing does not shrink with the revisit gap. With oracle tau drift lowers the RMSE
gain after a restart by 0.008 to 0.014 overall, most at the shortest gaps (0.017 to 0.025) and not at the longest
(-0.001 to +0.005). At both thresholds the method stays 0.026 to 0.068 better than its random control at every gap. The scenario tests
"the regime's own history is stale", not "nothing in the archive is close" (Section 9).

## 2. What was run

| Run | Profile | Streams | What it adds |
|---|---|---|---|
| step 2 main | `p2s2` | 360 | the two approved factors, one at a time against step 1: theta random walk reflected into [0, 3] (all learners of a pass), and the pool weighted by all batches of the current segment (`wseg`) |
| step 2 control | `p2s2b` | 180 | the step 1 heads of the main table again (identical forecasts, now with interval diagnostics and retrieval records), and the random-history control |
| slow drift | `p2s2d` | 180 | the `p2s2b` heads on the same streams with every regime drifting slowly (Section 9) |

Settings are those of step 1: m = 6; tuned threshold eps = 1.5 with beta = 0.3; strict-matching threshold eps = 0.45 with
beta = 1; M1 mixture with alpha = 0.2 and the distance-based start weight.

Heads, each as a hard decision and in the M1 mixture:

- `PS`: the restart baseline (local BRPC only).
- `M0` / `M1`: recall at the tuned threshold eps = 1.5.
- `e0.45` / `e0.45:M1`: recall at the strict-matching threshold.
- `nomatch` / `nomatch:M1`: history pool without matching, every available entrance with equal weight.
- `rand` / `rand:M1`, `e0.45:rand` / `e0.45:rand:M1`: random-history control of the two thresholds.
- `wseg...`: the same heads with the pool weighted by all batches of the current segment.

**Random-history control.** At every batch where the method pools k entrances with weights q_1 >= ... >= q_k, the control
pools k entrances with the same weights, drawn uniformly at random without replacement from all entrances available at
that batch. Where the method has no match, the control has none. The hard decision, the start weight of the mixture and
the mixture rule are the method's. Both then forecast the next batch, which neither has seen. The comparison holds fixed
when history is borrowed, how many entrances are pooled and how concentrated the weights are; only which entrances are
pooled differs.

**Two metrics fixed before the control was run** (2026-12-08, before any `rand` head had been run on a test seed and
before the subset below had been computed for any method):

1. the next-batch joint log score per point over the whole run (`ls_joint`, all forecasts);
2. the RMSE of the forecast mean on the first three forecasts made after the first batch of a true revisit has been
   observed (batches 2 to 4 of a true revisit segment, subset `rev3`), counted whether or not the change was detected and
   whether or not recall was used.

Both are paired within seed on the 30 test seeds. What had been seen before they were fixed: the step 1 tables of `M1`,
`e0.45:M1` and `nomatch:M1` on the same seeds, over all forecasts and over the subsets of the step 1 report. Everything
else in this report is secondary.

**Retrieval accuracy** uses the true regime labels and the true mean curves for evaluation only; no method reads them.

**Intervals.** Coverage is exact: for every observed point the marginal CDF of the forecast mixture is evaluated at the
observation, and the point counts as covered by the central 90% interval when that value lies in [0.05, 0.95]. Width is
3.29 times the predictive standard deviation, which is the 90% width of the Gaussian with the forecast's mean and
variance; the width of the exact mixture interval was not computed.

## 3. Main table: eps = 1.5, eps = 0.45 and the pool without matching on the two fixed metrics

### 3.1 Primary 1: joint log score over all forecasts

Each method minus the restart baseline:

{{table: main table, primary 1, ls_joint over all forecasts: each method minus the restart baseline (M1 mixture) | keep=tau_source,phase,M1,e0.45:M1,nomatch:M1,rand:M1,e0.45:rand:M1}}

Contrasts between methods:

{{table: main table, primary 1, ls_joint over all forecasts: contrasts between methods (M1 mixture)}}

The three history heads and the random control are within 0.04 of each other in every cell, and all are far above the
baseline. The strict threshold gives up 0.03 to 0.28 against the tuned one, most with wCUSUM tau.

### 3.2 Primary 2: RMSE on the first three forecasts after the first batch of a true revisit

Each method minus the restart baseline (negative is better):

{{table: main table, primary 2, rmse_f on rev3: each method minus the restart baseline (M1 mixture) | keep=tau_source,phase,M1,e0.45:M1,nomatch:M1,rand:M1,e0.45:rand:M1}}

Contrasts between methods:

{{table: main table, primary 2, rmse_f on rev3: contrasts between methods (M1 mixture)}}

Levels:

{{table: main table, primary 2, rmse_f on rev3: levels | keep=tau_source,phase,plain/PS,plain/M1,plain/e0.45:M1,plain/nomatch:M1,plain/rand:M1,plain/e0.45:rand:M1}}

Both thresholds beat the baseline and their random controls in every cell. The equal-weight pool and the random
controls are worse than the baseline with oracle tau and better with detected tau.

**The same metric by detection state (secondary).** With detected tau a part of these forecasts is made before the local
learner has restarted on the revisit, so by the learner of the previous segment. Share of the `rev3` forecasts before and
after the restart:

{{table: primary 2 by detection state: share of the rev3 forecasts made before and after the restart}}

After the restart, each method minus the restart baseline, and the contrasts:

{{table: primary 2 by detection state, rmse_f on rev3_after: each method minus the restart baseline (M1 mixture) | keep=tau_source,phase,M1,e0.45:M1,nomatch:M1,rand:M1,e0.45:rand:M1}}

{{table: primary 2 by detection state, rmse_f on rev3_after: contrasts between methods (M1 mixture)}}

Before the restart:

{{table: primary 2 by detection state, rmse_f on rev3_before: each method minus the restart baseline (M1 mixture) | keep=tau_source,phase,M1,e0.45:M1,nomatch:M1,rand:M1,e0.45:rand:M1}}

{{table: primary 2 by detection state, rmse_f on rev3_before: contrasts between methods (M1 mixture)}}

After the restart the order is the same for all three tau sources: eps = 0.45, then eps = 1.5, and the equal-weight pool
and the random controls at or above the baseline (with BOCPD tau slightly below it). Before the restart every head with
broad history is far better than the baseline, the equal-weight pool most, and eps = 0.45 least: these forecasts are
made by the learner of the previous segment, and any history in the mixture hedges against it.

### 3.3 The same with the hard decision

{{table: main table, primary 1, ls_joint over all forecasts: each method minus the restart baseline (hard decision) | keep=tau_source,phase,M0,e0.45,nomatch,rand,e0.45:rand}}

{{table: main table, primary 2, rmse_f on rev3: each method minus the restart baseline (hard decision) | keep=tau_source,phase,M0,e0.45,nomatch,rand,e0.45:rand}}

{{table: main table, primary 2, rmse_f on rev3: contrasts between methods (hard decision)}}

With the hard decision the random controls are 0.06 to 0.08 worse than the baseline on primary 2 with oracle tau; the
method is 0.024 to 0.102 better than its control in every cell. The log score of the strict random control falls below
the baseline with oracle and wCUSUM tau.

## 4. Random-history control

### 4.1 The method minus its control, all forecasts

Log score:

{{table: method minus random-history control, ls_joint (all forecasts)}}

RMSE:

{{table: method minus random-history control, rmse_f (all forecasts)}}

CRPS:

{{table: method minus random-history control, crps (all forecasts)}}

theta error:

{{table: method minus random-history control, theta_err (all forecasts)}}

The fourth table is the theta error. RMSE and CRPS are better than the control in every cell; the log score is not;
the theta error is no better with detected tau (0.007 to 0.009 worse with BOCPD tau).

### 4.2 Where the choice of entrances matters

RMSE, the method minus its control, by position in the stream:

First three forecasts after the first batch of a true revisit (`rev3`, primary 2):

{{table: method minus random-history control, rmse_f, subset rev3}}

Of these, the forecasts made after the restart on the revisit (`rev3_after`) and before it (`rev3_before`):

{{table: method minus random-history control, rmse_f, subset rev3_after}}

{{table: method minus random-history control, rmse_f, subset rev3_before}}

The same three forecasts of a first visit (`first3`):

{{table: method minus random-history control, rmse_f, subset first3}}

The first batch of a true segment (`pos1`), where nothing of the new regime has been seen:

{{table: method minus random-history control, rmse_f, subset pos1}}

Forecasts before the restart (`undetected`):

{{table: method minus random-history control, rmse_f, subset undetected}}

First three forecasts after a restart that follows a true change (`det3_change`):

{{table: method minus random-history control, rmse_f, subset det3_change}}

First three forecasts after a false alarm (`det3_false`):

{{table: method minus random-history control, rmse_f, subset det3_false}}

Log score on the same subsets:

{{table: method minus random-history control, ls_joint, subset rev3}}

{{table: method minus random-history control, ls_joint, subset pos1}}

{{table: method minus random-history control, ls_joint, subset undetected}}

{{table: method minus random-history control, ls_joint, subset det3_change}}

The choice of entrances is worth most after a restart that follows a true change (0.027 to 0.060) and as much after a
false alarm (0.028 to 0.059). On first visits it is worth 0.001 to 0.022. On the first batch of a segment the method is
0.005 to 0.014 worse than its control. In log score the method is above its control after a restart (+0.03 to +0.09)
and 0.08 to 0.60 below it before the restart and on the first batch, which is why the two cancel over all forecasts.

### 4.3 The random control against the baseline and against the pool without matching

{{table: random-history control against the baseline and the pool without matching, ls_joint (all forecasts)}}

{{table: random-history control against the baseline and the pool without matching, rmse_f (all forecasts)}}

The random control at eps = 1.5 is 0.01 to 0.03 below the equal-weight pool in log score and 0.003 to 0.007 better in
RMSE: it behaves like the equal-weight pool.

### 4.4 Is the lower RMSE of eps = 0.45 from borrowing the right history, or from borrowing less?

Per seed, the difference between the two thresholds splits exactly into two parts:

    (e0.45:M1 - M1) = [ (e0.45:M1 - e0.45:rand:M1) - (M1 - rand:M1) ] + (e0.45:rand:M1 - rand:M1)

The first part is how much more the choice of entrances is worth at the strict threshold than at the tuned one. The second
part compares the two thresholds when both pool randomly drawn entrances: it holds what differs in when history is
borrowed, how many entrances are pooled and how concentrated the weights are, with the content made uninformative.

RMSE, all forecasts:

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset all}}

RMSE, `rev3` (primary 2):

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset rev3}}

RMSE, `rev3` after the restart and before the restart:

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset rev3_after}}

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset rev3_before}}

RMSE, `first3`:

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset first3}}

RMSE, first three forecasts after a restart (`det3`):

{{table: strict against tuned threshold in two parts (M1 mixture), rmse_f, subset det3}}

Log score, all forecasts:

{{table: strict against tuned threshold in two parts (M1 mixture), ls_joint, subset all}}

Log score, before the restart (`undetected`):

{{table: strict against tuned threshold in two parts (M1 mixture), ls_joint, subset undetected}}

**Second split, by which of the two is borrowing.** Every forecast is put into one cell by whether the strict head and
the tuned head forecast with history at that batch, and by whether the true segment is a revisit or a first visit. The
contribution of a cell is its share of the forecasts times the mean difference strict minus tuned inside it, so the cells
sum to the total. A head that is not borrowing forecasts with the local learner alone, so in the cells "only tuned
borrows" the strict head is the restart baseline. No cell has the strict head borrowing while the tuned head does not.

Share of the forecasts in each cell (M1 mixture; the hard decision has the same cells):

{{table: split by who borrows (M1 mixture): share of the forecasts}}

M1 mixture, contribution of each cell to `e0.45:M1 - M1` in RMSE (negative: the strict threshold is better):

{{table: split by who borrows (M1 mixture): contribution to the difference in rmse_f}}

M1 mixture, mean difference in RMSE inside the cell:

{{table: split by who borrows (M1 mixture): mean difference in rmse_f inside the cell}}

M1 mixture, contribution to the difference in log score (positive: the strict threshold is better):

{{table: split by who borrows (M1 mixture): contribution to the difference in ls_joint}}

Hard decision, contribution of each cell to `e0.45 - M0` in RMSE:

{{table: split by who borrows (hard decision): contribution to the difference in rmse_f}}

Hard decision, contribution to the difference in log score:

{{table: split by who borrows (hard decision): contribution to the difference in ls_joint}}

Reading. In the mixture the strict threshold wins where both borrow and loses where it abstains; over all forecasts the
two nearly cancel with oracle and BOCPD tau and the loss is larger with wCUSUM tau. With the hard decision abstaining on
first visits is worth as much as the better pool on revisits. In log score the strict threshold loses in every cell of
the split, most where only the tuned threshold borrows.

## 5. Retrieval accuracy

Search steps are the batches at which a head looks for history (the first m = 6 batches after a restart). "Revisit,
correct history exists": the true regime has been seen before and at least one of its entrances is in the archive.
"First visit": the true regime is new, so every borrowed entrance is from another regime. `step` is the search step
(all, the first, the last).

### 5.1 Revisits

Share of search steps at which history is borrowed:

{{table: retrieval, revisit, correct history exists: borrowed | where=all}}

Total weight on entrances of the correct regime (0 when nothing is borrowed):

{{table: retrieval, revisit, correct history exists: corr_w | where=all}}

The same, only at steps where history is borrowed:

{{table: retrieval, revisit, correct history exists: corr_w_borrowed | where=all}}

Share of steps at which the closest entrance is of the correct regime:

{{table: retrieval, revisit, correct history exists: top1_reg_ok | where=all | keep=tau_source,phase,step,M0,e0.45}}

Number of entrances pooled:

{{table: retrieval, revisit, correct history exists: n_sel | where=all}}

True distance between the current mean curve and the pooled entrances, weighted by q (RMS over the design range; the
reference for the closest available entrance is the next table):

{{table: retrieval, revisit, correct history exists: sel_Dtrue | where=all}}

{{table: retrieval, revisit, correct history exists: min_Dtrue | where=all}}

By search step, total weight on the correct regime:

{{table: retrieval, revisit, correct history exists: corr_w | drop=all}}

At eps = 1.5 more than half of the borrowed weight is on other regimes, but on close ones: the borrowed entrances are
0.22 to 0.36 from the current curve, against 0.80 to 0.84 for random drawing and 0.00 to 0.07 for the closest entrance
that exists. At eps = 0.45 they are 0.16 to 0.21 away. The last-but-one table has the same column for every head: it is
the closest available entrance.

### 5.2 First visits

Share of search steps at which history is borrowed although the regime is new:

{{table: retrieval, first visit, no correct history: borrowed | where=all}}

Number of entrances pooled:

{{table: retrieval, first visit, no correct history: n_sel | where=all}}

True distance of what is borrowed, and of the closest entrance that exists:

{{table: retrieval, first visit, no correct history: sel_Dtrue | where=all}}

{{table: retrieval, first visit, no correct history: min_Dtrue | where=all}}

By search step:

{{table: retrieval, first visit, no correct history: borrowed | drop=all}}

What eps = 0.45 borrows on a first visit is 0.33 to 0.36 from the current curve, closer than the closest entrance on an
average first visit (0.44 to 0.48), because it borrows only when something close exists. eps = 1.5 borrows entrances
0.65 to 0.73 away.

## 6. Interval width and coverage after a restart

First three forecasts after a restart of the local learner (`det3`). Nominal coverage is 0.90 and 0.50.

Coverage of the central 90% interval (levels):

{{table: intervals, subset det3: cov90}}

Coverage of the central 50% interval (levels):

{{table: intervals, subset det3: cov50}}

Width of the 90% interval (levels):

{{table: intervals, subset det3: width of the 90% interval (moment-matched Gaussian)}}

Predictive sd, each method minus the restart baseline:

{{table: intervals, subset det3: sd_pred, each method minus the restart baseline}}

Coverage, each method minus the restart baseline:

{{table: intervals, subset det3: cov90, each method minus the restart baseline}}

Restarts after a true change and after a false alarm, coverage of the 90% interval:

{{table: intervals, subset det3_change: cov90}}

{{table: intervals, subset det3_false: cov90}}

From the fourth forecast after a restart on (`det_late`):

{{table: intervals, subset det_late: cov90}}

{{table: intervals, subset det_late: width of the 90% interval (moment-matched Gaussian)}}

Before the restart (`undetected`):

{{table: intervals, subset undetected: cov90}}

All forecasts:

{{table: intervals, subset all: cov90}}

{{table: intervals, subset all: width of the 90% interval (moment-matched Gaussian)}}

The baseline's intervals are too narrow in every subset; the 50% interval covers 0.43 to 0.45 after a restart. Every
head with history is close to nominal after a restart, with or without matching, and its interval is 0.10 to 0.35 wider
in absolute terms (baseline 0.96 to 0.97). Before the restart nothing is calibrated (0.51 to 0.67 for the baseline, up
to 0.81 for the heads with broad history).

For the "widened baseline" decision: the log score gain of every history head coincides with wider, better calibrated
intervals, and the random control shows that this part needs no matching. A baseline whose predictive sd is multiplied
by one factor chosen on the validation seeds would show how much of the +0.18 to +0.69 is calibration alone. It is one
more head on the existing passes. The RMSE and CRPS comparisons against the random control do not need it.

## 7. Factor: theta random walk reflected into [0, 3]

Each method against itself without reflection, all forecasts:

{{table: reflection, each method against itself without reflection, ls_joint (all forecasts)}}

{{table: reflection, each method against itself without reflection, rmse_f (all forecasts)}}

{{table: reflection, each method against itself without reflection, theta_err (all forecasts)}}

The step 1 comparisons without and with reflection:

{{table: the step 1 comparisons without and with reflection, ls_joint (all forecasts) | keep=tau_source,phase,variant,M1 - PS,e0.45:M1 - PS,nomatch:M1 - PS,M1 - nomatch:M1,e0.45:M1 - M1}}

{{table: the step 1 comparisons without and with reflection, rmse_f (all forecasts) | keep=tau_source,phase,variant,M1 - PS,e0.45:M1 - PS,nomatch:M1 - PS,M1 - nomatch:M1,e0.45:M1 - M1}}

{{table: the step 1 comparisons without and with reflection, rmse_f, subset rev3}}

The third table is the theta error. With reflection the recall heads improve more than the baseline, so the RMSE gain
over the baseline grows slightly (primary 2 at eps = 1.5: 0.056 to 0.085 with reflection, 0.032 to 0.073 without). The
log score comparisons move by at most 0.03. The order of the methods does not change in any table.

## 8. Factor: pool weighted by all batches of the current segment (`wseg`)

Against the same head with the default weighting, all forecasts:

{{table: wseg against the same head with the default weighting, ls_joint (all forecasts; both variants) | where=plain}}

{{table: wseg against the same head with the default weighting, rmse_f (all forecasts; both variants) | where=plain}}

On `rev3`:

{{table: wseg against the same head with the default weighting, rmse_f, subset rev3 (without reflection)}}

From the fourth forecast after a restart on (`det_late`):

{{table: wseg against the same head with the default weighting, rmse_f, subset det_late (without reflection)}}

{{table: wseg against the same head with the default weighting, ls_joint, subset det_late (without reflection)}}

The RMSE gain is in the later forecasts of a segment (0.016 to 0.025 from the fourth forecast after a restart on) and is
the same for the equal-weight pool. On primary 2 it helps with oracle tau (0.022 to 0.028) and hurts at eps = 1.5 with
wCUSUM tau (0.028 to 0.030 worse).

## 9. Slow drift

Separate scenario, same streams (profile `p2s2d`, 180 streams): segment order, lengths, designs and noise draws are
those of the main experiment; the parameter a2 of every regime moves by 2.5 per 1000 batches of global time, in a
direction drawn per regime, reflected into the range of b0. The median a2 shift since the regime's previous visit is 0.05,
0.125, 0.245 and 0.51 in the four gap quartiles (gap up to 32, 71, 144 batches, and longer). For scale: the median distance
between the mean curves of two visits of the same regime is 0.035 to 0.37 across the quartiles, and two different
regimes are 0.32 to 1.57 apart. Tables are copied from `figs/recall/s02/drift/summary/drift_tables.md`. The score is the
RMSE of those of the first three forecasts after the first batch of a revisit that are made after the restart; gain is
the method minus the restart baseline.

All revisits:

{{table: gain over all true revisit segments: rmse3a | where=\s(M1|e0\.45:M1|rand:M1)\s\| | file=2}}

Gain by gap without drift, with drift, and the paired difference for the same segment of the same seed:

{{table: gain by gap, without drift (M1 mixture): rmse3a | where=\s(M1|e0\.45:M1|rand:M1)\s\| | file=2}}

{{table: gain by gap, with drift (M1 mixture): rmse3a | where=\s(M1|e0\.45:M1|rand:M1)\s\| | file=2}}

{{table: gain with drift minus gain without drift, by gap (M1 mixture): rmse3a | where=\s(M1|e0\.45:M1|rand:M1)\s\| | file=2}}

Contrasts between methods with drift:

{{table: contrasts between methods by gap, with drift: rmse3a | file=2}}

Weight on the regime's own entrances, without and with drift:

{{table: corr_w by gap, without drift | file=2}}

{{table: corr_w by gap, with drift | file=2}}

Distance of the closest available entrance with drift (the column is the same for every head):

{{table: min_Dtrue by gap, with drift | where=\sM0\s\| | file=2}}

What it shows. With drift the weight on the regime's own entrances falls at every gap and is near chance at the longest
gaps, yet the gain does not fall with the gap, and the method stays better than its random control at every gap. Drift
costs 0.008 to 0.014 of the gain with oracle tau, most at the shortest gaps; I have no tested explanation for that
pattern. With detected tau most intervals of the paired difference include zero.

What it cannot show. The archive holds 30 or more entrances of ten regimes that keep moving, so when a regime's own
history is stale another entrance is usually close (the closest one is 0.03 to 0.11 away with oracle tau and at most
0.18 with detected tau). The scenario therefore tests "own history stale", not "no close history". A manipulation that makes all
history stale (a common offset, or drift in a3) moves theta* to another mode for many regimes in this simulator, which
changes the task itself; whether to build such a scenario is a decision for Michael.

## 10. Judgement calls made without asking

The GPT chat could not be reached during the night (the Chrome extension was not connected and the request for desktop
access was not answered), so the points below are my own decisions. Each can be changed and rerun.

1. **The main run was not interrupted.** `p2s2` had started before the additions arrived. The additions run as separate
   profiles on the same streams and seeds (`p2s2b`, `p2s2d`); the step 1 heads that `p2s2b` runs again give the same
   forecasts as in step 1 (Section 11).
2. **Primary 2** is `rmse_f` on batches 2 to 4 of a true revisit segment: the forecast of batch 2 is the first one issued
   after the first batch of the revisit has been observed. True segment starts are used, so with detected tau some of
   these forecasts are made before the restart.
3. **Random-history control.** The entrances are drawn afresh at every search step, uniformly without replacement from
   all entrances available at that step, including those of the correct regime and those the method chose. The method's
   weights are given to the drawn entrances in the order drawn, so which weight meets which entrance is random as well.
   Each control head has its own random stream, so no other head changes.
4. **Intervals.** Coverage is exact (from the CDF of the forecast mixture at each observation). Width is 3.29 times the
   predictive standard deviation, not the width of the exact mixture interval.
5. **Retrieval accuracy** is recorded per search step: the weight on entrances whose true regime is the current true
   regime, and whether anything is borrowed. The true distance of the borrowed entrances was added because at eps = 1.5
   most of the borrowed weight is on other regimes and the label alone does not say how far they are.
6. **Two further splits of eps = 0.45 against eps = 1.5** (Section 4.4) were defined after seeing seed 0 only and are
   secondary to the two fixed metrics.
7. **Slow drift** (Section 9): what drifts, how fast and in which direction is my design. The alternatives I rejected and
   what the scenario can and cannot show are listed there.
8. **Not done:** no retuning, m and beta unchanged, no "widened baseline" run (Section 6 gives the numbers for that
   decision), the 30-seed main experiment was not enlarged.

## 11. Commands, files, checks

Commands, in order (on this machine the interpreter is `.venv/Scripts/python`; the repository documents them as
`conda run -n BRPC python -m ...`):

    python -m calib.run_recall_multiregime --profile p2s2  --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step2
    python -m calib.run_recall_multiregime --profile p2s2b --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step2b
    python -m calib.run_recall_multiregime --profile p2s2d --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/drift
    python -m calib.recall.summarize_s2 --dir figs/recall/s02/step2 --ref figs/recall/s02/step2b figs/recall/s02/step1 figs/recall/s02/step1b
    python -m calib.recall.summarize_drift --dir figs/recall/s02/drift --ref figs/recall/s02/step2b
    python -m calib.recall.build_report --template calib/recall/report_p2s2.tmpl.md --tables figs/recall/s02/step2/summary/tables.md figs/recall/s02/drift/summary/drift_tables.md --out figs/recall/REPORT_P2S2.md

Every run resumes when the same command is repeated; finished streams are skipped.

| What | Where |
|---|---|
| Random-history control, retrieval records, interval diagnostics | `calib/recall/driver.py` (`HeadSpec.pick`, `HeadSpec.rng_index`, `PassConfig.intervals`, `head_step`), `calib/recall/predictive.py` (`OPTS["pit"]`); all opt-in |
| Reflection of the theta random walk | `calib/pf.py`, `calib/configs.py` (`PFConfig.theta_reflect_bounds`, default None), `calib/recall/local.py` (method-name suffix `-Refl`); opt-in |
| Segment-weighted pool | `calib/recall/driver.py` (`HeadSpec.pool_w="seg"`); opt-in |
| Slow drift | `calib/recall/multiregime.py` (`MRConfig.drift`, `drift_shift`); opt-in, drift = 0 reproduces the old streams bit for bit |
| Profiles `p2s2`, `p2s2b`, `p2s2d` | `calib/run_recall_multiregime.py` |
| Tables | `calib/recall/summarize_s2.py`, `calib/recall/summarize_drift.py`; output in `figs/recall/s02/step2/summary/` and `figs/recall/s02/drift/summary/` |
| Math and commands | `rolled_cusum_modeling_workdoc.md`, subsections "P2 step 2", "P2 step 2b", "P2 step 2c" |
| Per-forecast rows | `figs/recall/s02/step2/raw/`, `figs/recall/s02/step2b/raw/`, `figs/recall/s02/drift/raw/` (on disk, not committed) |

Checks.

- The step 1 heads that `p2s2b` runs again (M0, M1, e0.45, e0.45:M1, nomatch, nomatch:M1, PS) were compared with the
  step 1 folders on all streams: 1,440 stream means, largest absolute difference in `ls_joint` 0.
- With drift = 0 the stream generator reproduces the old streams bit for bit (20 of 20 cases checked).
- All 720 streams finished without an error file; the scoring audit passed in every pass.
- Cost per stream on 8 workers: about 300 s (`p2s2`, 3 h 47 min in all), about 185 s (`p2s2b`, 70 min), `p2s2d` 67 min in
  all. Peak memory below 0.6 GB per worker.
