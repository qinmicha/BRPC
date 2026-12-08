# Soft historical recall on BRPC: P1 report

Branch `recall-experiments` (local, not pushed). Run of 2026-12-07 on commit `d2643e0`. This report covers priority P1 of
`PROMPT_recall_experiments.md` with the scope change of 2026-12-07 (W2 dropped, one W1 run, W3 at fixed kappa = 1, gamma = 0.5,
Exp 2 first). P2 and P3 have not been started.

Every table below is copied by `calib/recall/build_report.py` from `figs/recall/p1/summary/tables.md` and, for Section 3.6,
from `figs/recall/p1/summary/theta_diag.md`; nothing is retyped. Revision of the same evening: Section 3.6 (why theta error
rises under recall) was added and the reading of the theta result in Section 3.2 was replaced.
Cells are the mean over the 30 test seeds of the within-seed paired difference, with a 95% t-interval. The two phase modes are
never pooled. Unless a table says otherwise the metric is the exact joint log score of the batch divided by its size
(`ls_joint`, nats per point, higher is better).

## 1. Answers in brief

Ranges are over the six cells (three tau sources x two phase modes). "PS restart" is the same learner and detector with
recall switched off; "shared restart" is the repository's default variant with the same detector.

**Q0. Does recall beat Yang Xu's BRPC variants on MultiRegime?** On the predictive scores, yes, in all six cells. On point
accuracy, only with the soft mixture. On theta, no.

- Joint log score. SR with the hard decision (M0) gains +2.5 to +5.2 nats per point over PS restart and +2.5 to +3.7 over
  shared restart; every interval excludes zero. With the soft mixture (M1) the gain is +4.9 to +8.1 over PS restart and
  +3.8 to +6.7 over shared restart. With the tail of the score clipped at -30 the gains are +1.6 to +2.2 (M0) and
  +2.3 to +3.5 (M1), so they are not produced by a few catastrophic forecasts.
- RMSE of the predictive mean against the noiseless curve. M0 is not better than PS restart: no change with oracle or
  wCUSUM tau, 0.014 to 0.016 worse with BOCPD tau (on a level of 0.35 to 0.38). M1 is better in every cell, by 0.007 to 0.023.
  CRPS: M0 is 0.003 to 0.011 better (one of the six intervals includes zero), M1 0.021 to 0.026 better (level 0.27 to 0.28).
- Theta error gets worse with recall in every cell: +0.08 to +0.13 for M0 and +0.04 to +0.08 for M1, on a level of
  0.25 to 0.29. The whole increase comes from forecasts in which the learner sits in a second mode of the simulator-only
  fit, near theta = 0 or at negative theta: 7 to 10% of the forecasts of PS restart and 12 to 17% of SR's. Where neither
  learner is in that mode the two errors are equal (0.10 to 0.11). The cause is not a wrong recalled regime, and the second
  mode also costs forecast accuracy: with oracle tau, M0's RMSE is 0.010 to 0.016 better than PS restart on the forecasts
  where neither learner is in it (Section 3.6).
- Cost on first visits (M0, oracle or wCUSUM tau): the clipped log score drops by 0.6 to 0.9, RMSE rises by 0.027 to 0.037,
  CRPS by 0.011 to 0.017. The raw log score change (-0.7 to +0.5) cannot be told from zero.
- Confusable pairs: no extra cost. The gain on segments whose regime has a confusable partner (+2.9 to +5.1) is the same
  as the overall gain.
- Yang Xu's original, non-recurring environments: not run yet (P2).

**Q2. Does the soft local/recall mixture beat the hard decision?** Yes. M1 minus M0 is +3.8 to +3.9 with oracle tau,
+2.8 to +3.0 with wCUSUM tau and +0.6 with BOCPD tau. It removes the first-visit cost: on first visits M1 is +2.4 to +5.0
above PS restart in log score and 0.009 to 0.016 better in CRPS. M1T equals M1 to within 0.01 nats. M2 (hard switch on the
last three scores) is between M0 and M1 with oracle and wCUSUM tau and no better than M0 with BOCPD tau.

**Q1 (reduced). What helps at n = 1?** Neither variant. W1 (pre-change context) loses 1.5 to 2.2 nats against W0 with
oracle and wCUSUM tau and 0.5 with BOCPD tau, and it also loses after structured sources with phase `reset`, the one case
where it was expected to help. W3 (transition prior) does not help: -0.02 to -0.32 overall with either kind of label, and
-0.09 to +0.16 on the first m forecasts after a structured source with oracle labels, with no interval above zero. Both
findings agree with Michael's numpy toy. The rho_s sweep and delayed tau are P2.

**Q3.** Not run (P3).

**Three things limit how far these numbers go.** Section 6 gives the evidence.

1. `sigma_eps` = 0.05 against a data noise of 0.2 makes every learner here overconfident. With oracle tau the median
   per-point log score of the baseline is -6.6, about what a perfect mean with only that noise variance would get (-5.9),
   and 9 to 10% of its forecasts score below -30. A method that is merely less sure of itself gains log score in this setting.
2. Part of M1's gain is the gain of averaging two learners, not of recalling. Late in first visits, where there is nothing
   to recall and the restart learner has settled, M1 still gains +1.3 to +4.0 nats. P1 has no control that separates the
   two effects.
3. The selected setting recalls almost always (on 87 to 96% of forecasts, from 10 to 25 entrances), and with detected tau
   about half (BOCPD) to about 70% (wCUSUM) of the M0 gain comes from forecasts made while a change has not been detected
   yet. My reading
   is that the recalled learner wins there because its particle population is broader, not because it found the right regime.

**What I suggest for P2**, in this order: the `sigma_eps` = 0.2 run (it decides how much of the above stands), a control
head that mixes two independent restart learners (it separates recall from averaging), design S, Yang Xu's original
environments, then the rho_s sweep and delayed tau for W1 and W3.

## 2. What was run

### 2.1 Environment

MultiRegime (`calib/recall/multiregime.py`), built as Section 2 of the prompt describes: simulator
`y_sim(x, theta) = sin(5 theta x) + 5x`, theta in [0, 3]; physical curve `a1 x cos(a2 x) + a3 x` with `a3 = 5`,
`a1 ~ U[1.5, 3]`, and `a2` drifting linearly with the phase `s` in [0, 30) from `b0 ~ U[5, 9.5]` to `b0 + U[-1, 1]`;
observation noise sd 0.2; K = 10 regimes; 80 segments of 8 to 20 batches, so a stream has 1,031 to 1,196 batches (mean 1,120);
10 first visits and 70 revisits per stream. Design H: the batch size is drawn from {6, 10, 20, 40} and half of the batches cover
only a half interval `[c, c + 0.5]`, `c` in {0, 0.25, 0.5}. Both phase modes are run on the same regime sequence.

Readings I took where the prompt leaves a choice (each is a field of `MRConfig`):

| Item | Reading taken | Consequence |
|---|---|---|
| Separation of regimes | The 8 base regimes are sampled with pairwise distance of at least 0.25 between their phase-averaged noiseless curves (RMS over x ~ U[0,1]). The 2 confusable partners copy a base regime with `a2` shifted by +-0.3. | On the test seeds a confusable pair is 0.19 apart on average (0.12 to 0.29). The smallest distance among all 10 regimes is 0.17 on average (minimum 0.09), because a partner can land near a third regime. Michael's numpy toy used a minimum separation of 0.15, so my non-confusable regimes are easier to tell apart than the toy's, and my confusable pairs are about as close as the toy's closest pairs. |
| rho_s = 0.25 with K = 10 | 2.5 structured sources rounds to 2 (Python's `round`). | 19% of the changepoints follow a structured source; about 14 structured transitions per stream. |
| Structured transition | From a structured source the successor is taken with probability 0.9, otherwise uniform over the other regimes. | Each structured transition occurs 7 times per stream on average (1 to 14). |
| First k forecasts | Positions 2 to k + 1 of the true segment, k = min(8, segment length - 1). | The forecast of a segment's first batch is made before any learner can know of the change, so it is not counted as "after the changepoint". |

Enough history (pitfall "Enough history"): a changepoint that follows a structured transition has seen that same transition
3.5 times before on average; 14% of them are the first occurrence, 72% have at least 2 earlier occurrences and 58% at least 3
(`figs/recall/p1/summary/stream_structure.json`).

### 2.2 Methods

All baselines are the repository's own classes, configured as `calib/run_synthetic_cpd_suite.py` configures them; no existing
file was edited.

| Name | What it is |
|---|---|
| `BRPC-F` | no change detection |
| `Oracle-BRPC-F`, `C-BRPC-F`, `B-BRPC-F` | restart from the prior at the true changepoints, at wCUSUM alarms, or by BOCPD; shared discrepancy (the repository's default variants) |
| `PS-Oracle-BRPC-F`, `PS-C-BRPC-F`, `PS-B-BRPC-F` | the same three with the repository's particle-specific fixed-support discrepancy (`particle_gp_fixedsupport_online_bpc_shared_hyper`). This is the "PS restart" baseline: SR with recall switched off reproduces it exactly, so every SR gain below is a paired difference on the same stream, the same detector and the same local learner. |
| `SR-Oracle-BRPC-F`, `SR-C-BRPC-F`, `SR-B-BRPC-F` | soft historical recall on top of the PS learner. Default flags: window W0, hard decision M0, PART initialisation, labels ride with the particles, retrieval only during the search phase n <= m. |

How SR is wired into the repository (details in `rolled_cusum_modeling_workdoc.md`, section "2026-12 Soft Historical Recall"):

- The local learner is an unchanged repository calibrator. It alone drives detection; a head never feeds back into it.
  After every batch its anchor expert is stored as a float32 checkpoint.
- The batch mean curve mu_hat_b is the reference file's `model_mean`, computed from (x, y) only with the reference
  file's own settings (noise 0.2, tempering 0.1, fixed kernel on 12 support points). No learner state enters a
  distance.
- When the controller opens a segment at tau, for n = 1..m the entrances `a` in completed segments are scored by
  `-beta |R| D^2(a)` (plus `kappa log P_hat` for W3), `Q = {a : D <= eps}`, and the recalled learner is rebuilt from the
  checkpoints `archive[a + n - 1]` of the at most 32 entrances with weight above 1e-4, then assimilates the batch with the
  repository's own particle filter step. If Q is empty at step n the forecast is the local learner's. After n = m the recalled
  learner continues without further retrieval (this is R1 of Exp 3).
- M0 replaces the anchor expert's forecast by the recalled learner's (for B-BRPC-F it takes the anchor's BOCPD mass; the other
  experts stay). M1 mixes the local and recalled forecasts with weights updated by their predictive densities and a fixed share
  alpha; M1T tempers the update by eta; M2 switches hard on the last 3 scores.
- W3 multiplies the entrance weights by the transition-count prior. It acts on labels, never on particle-filter weights.
  Estimated labels are the weighted-majority label of the entrances in Q at the decision, or a new label when recall was not used.
- Every batch is scored with the forecast frozen on X_t before Y_t is assimilated. The audit counters in `meta/` confirm it for all
  469,882 scored batches of P1.

### 2.3 Hyperparameter check (pitfall "Hyperparameters")

The reference file is a numpy port with its own constants. The repository's BRPC-F differs from it in the items marked below;
I used the repository's values everywhere, unchanged.

| Item | Reference file (numpy port) | Repository, as used here |
|---|---|---|
| Discrepancy kernel | RBF, variance 0.5, lengthscale 0.15, fixed | scaled RBF; hyperparameters fitted by marginal likelihood (80 Adam steps, lr 0.1) when an expert is created, then kept (**differs**) |
| Support | 12 fixed points on [0, 1] | up to 20 points taken from the expert's first batch, so 6, 10 or 20 points under design H (**differs**) |
| Theta weights | likelihood tempered by eta_theta = 0.1, noise sd 0.2 | Gaussian likelihood with sd `sigma_eps` = 0.05; the repository's filter has no tempering parameter (**differs**: about 160 times sharper per observation) |
| Discrepancy update | eta_delta = 1, noise sd 0.2 | `delta_bpc_lambda` = 1, noise sd `sigma_eps` = 0.05 (**differs** in the noise) |
| Discrepancy drift | rho = 1, process noise 0.02 K | rho = 1, process noise 1e-5 K (**differs**) |
| Random-walk scale | 0.1 | 0.1 |
| Particles | 512 | 1024 (**differs**) |
| Resampling | systematic at ESS < 0.5 M | systematic at ESS < 0.5 M |
| wCUSUM | not in the file | warm-up 3 batches, window 4, threshold 0.25, kappa 0.25, sigma floor 0.25 |
| BOCPD | not in the file | hazard 1/200, at most 5 experts, restart margin 1, cooldown 10 |

The one that matters for reading the results is `sigma_eps`. Michael fixed `sigma_eps` = 0.05 (the repository default) for P1 and
0.2 as a sensitivity run in P2. The data noise is 0.2, so at 0.05 every learner here, baseline or SR, is overconfident. Section 6
quantifies what that does to the log score.

### 2.4 Tuning and test protocol

- Validation seeds 1000 to 1009, both phase modes (20 streams), oracle tau. Criterion: mean paired gain in `ls_joint` over the
  head with recall off. W0 grid m in {2, 4, 6} x eps in {0.3, 0.45, 0.6, 0.8, 1.0} x beta in {1, 3, 10, 30}.
  Selected **m = 6, eps = 0.6, beta = 3**, validation gain +2.67 [+1.58, +3.75]. The top of the grid is flat: seven settings are
  within 0.4 of the best (`figs/recall/tune/selection.csv`).
- Mixture flags, tuned next on the same seeds with oracle and wCUSUM tau: alpha in {0.01, 0.05, 0.2}, start weight in
  {1/2, distance-based}, eta in {0.1, 0.3}. Selected **alpha = 0.2, distance-based start, eta = 0.1**. All 18 mixture settings
  are within 0.06 nats of each other, so these flags are not sensitive (`figs/recall/tune2/selection.csv`).
- Not tuned, by the scope change: W3 uses kappa = 1 and gamma = 0.5; W1 uses W0's eps and beta.
- Two stricter settings were also fixed on the validation seeds, before any test seed was run, because the selected one recalls
  on almost every forecast (Section 3.5): eps = 0.45 (m = 4, beta = 3; validation gain +2.37) and eps = 0.3 (m = 4, beta = 3;
  +1.40). They are a strictness check, not a second round of tuning.
- Test: seeds 0 to 29, both phase modes, 7 local learners per stream, 420 runs. The same seeds are used for every method.

## 3. Q0: does recall beat the BRPC variants?

### 3.1 Main table

SR with default flags (W0, M0) minus PS restart, joint log score per point. Columns are the splits of Exp 0: all forecasts,
revisited segments, first visits, the first k forecasts after each changepoint, and segments whose regime has a confusable partner.

{{table: Exp 0. SR (default | keep=tau_source,phase,all,revisit,first,firstk,confusable}}

The same comparison with the score of every forecast clipped below at -30 (`ls_joint_clip`), which removes the influence of
the catastrophic forecasts:

{{table: same comparison, ls_joint_clip}}

Against the repository's default (shared-discrepancy) variant with the same tau source:

{{table: SR - shared restart (the repository's shared-discrepancy variant with the same tau source), ls_joint | keep=tau_source,phase,all,revisit,first}}

With the soft mixture M1 instead of the hard decision, against the same shared-discrepancy variants:

{{table: SR:M1 - shared restart (the repository's shared-discrepancy variant with the same tau source), ls_joint | keep=tau_source,phase,all,revisit,first}}

Sanity checks from `summary/tables.md`: SR with recall switched off minus PS restart is +0.000 [+0.000, +0.000] in all six
cells, so the comparison is exact. PS restart and shared restart are close with oracle tau (-0.13 and 0.00) and PS is 1.0 to
1.7 nats behind with detected tau. `BRPC-F` without change detection is 25 to 37 nats behind SR.

### 3.2 The other metrics

Levels by method (means over the 30 seeds; lower is better for `crps`, `rmse_f` and `theta_err`). Phase `reset`:

{{table: levels by method, phase reset}}

Phase `random`:

{{table: levels by method, phase random}}

Paired differences, SR (M0) minus PS restart. RMSE of the predictive mean against the noiseless curve:

{{table: same comparison, rmse_f}}

CRPS:

{{table: same comparison, crps}}

Absolute error of the posterior mean of theta against theta* (the L2 projection of the true curve):

{{table: same comparison, theta_err}}

Reading. With the hard decision, recall does not improve the mean forecast overall: it helps on revisits early in the
segment and hurts on first visits and late in the segment (Section 3.3), and the two cancel. It improves the scores that
reward an honest spread (log score, CRPS). Theta error rises by about a quarter to a half of its level. Section 3.6 traces
that rise, and part of the missing RMSE gain, to one mechanism: the recalled learner jumps more often than the restart
learner into a second mode of the simulator-only fit, near theta = 0 or below. The first version of this report read the
theta result as the discrepancy absorbing a wrong theta at no cost to the forecast; the data do not support that reading,
because forecasts made in that mode are clearly worse. The damage shrinks with a stricter threshold (Section 3.5) and is
halved by the soft mixture (Section 4).

### 3.3 Where the gain comes from

By position of the forecast batch in its true segment. `pos1` is the segment's first batch, whose forecast is made before
any learner can react to the change; `firstk` is positions 2 to k + 1; `late` is position 9 and later.

{{table: gain over PS restart by position in the true segment, ls_joint}}

The same with the clipped score, oracle tau only (the other tau sources are in `summary/tables.md`):

{{table: gain over PS restart by position in the true segment, ls_joint_clip | where=^oracle}}

And for the RMSE against the noiseless curve (negative is better), oracle tau only:

{{table: gain over PS restart by position in the true segment, rmse_f | where=^oracle}}

For the hard decision M0 with oracle tau this is the picture recall was designed for: a gain of +3.8 to +4.3 nats and
0.010 to 0.012 in RMSE on the first k forecasts of revisits, which fades late in the segment (+0.4 to +1.1 nats, not
significant, and an RMSE 0.01 worse), and a cost on first visits (0.6 to 1.0 nats on the first k forecasts, not significant in
the raw score, significant in the clipped score, and 0.04 in RMSE).
`figs/recall/p1/summary/gain_by_position.png` shows the same by position, and `segment_gain_by_predecessor.png` per segment.

Two entries do not fit that picture and matter for the interpretation:

- The largest raw gains are at `pos1`, the forecast made across a changepoint by the learner of the segment that just
  ended (on revisits +8.6 to +9.9 for M0 with oracle tau, +28 to +35 with detected tau). No method can know the new regime
  there; the recalled learner is less wrong. With the clipped score the `pos1` gain shrinks to +1.5 to +1.7 with oracle tau
  and +5.6 to +6.5 with detected tau.
- M1 gains late in first visits (+3.4 to +4.0 nats and 0.017 to 0.019 in RMSE with oracle tau). There is nothing to recall
  on a first visit, so this part of M1's gain is the gain of averaging two learners (Section 6).

Split by the detection state of the forecast. With oracle tau "undetected" is only the first batch of each segment (7% of
the forecasts); with detected tau it is every forecast made between a true change and the next restart.

{{table: detected tau: gain over PS restart by detection state}}

With wCUSUM tau 28 to 29% of the forecasts are made while a change has not been detected yet, and those carry about 70% of
the M0 gain (0.29 x 12.6 of 5.2). With BOCPD tau it is 15% of the forecasts and about half of the gain. On those forecasts
the RMSE also improves, by 0.04. After a restart, whether it follows a true change or is a false alarm, M0 gains +1.9 to
+2.8 nats but its RMSE is 0.01 to 0.03 worse; M1 gains more and leaves the RMSE unchanged.

### 3.4 First visits and confusable pairs

First visits measure the false-recall cost. With the hard decision and oracle or wCUSUM tau the cost is visible in every
metric except the raw log score: clipped log score -0.6 to -0.9, CRPS +0.011 to +0.017, RMSE +0.027 to +0.037 (tables in
3.1 and 3.2, column `first`). With BOCPD tau first visits gain in log score (+1.6 to +1.8). My reading is that this comes
from BOCPD's false alarms (62% of its restarts fall inside a segment), after which recall restores the segment's own
earlier state; RMSE on first visits is still 0.03 worse. The threshold does not screen first visits out: at n = 1 the
candidate set Q is non-empty on 87% of first visits with oracle tau (Section 7).

Confusable pairs show no extra cost. The gain on segments whose regime has a confusable partner is +2.9 to +5.1 nats, the
same as overall, and the theta-error increase there (+0.07 to +0.13) is also the same as overall.

### 3.5 How strict should recall be?

The validation seeds selected eps = 0.6, which is larger than the distance between most regimes (at least 0.25 between base
regimes), so the threshold removes little and the softmax does the selection. The two stricter settings fixed on the
validation seeds give, on the test seeds (hard decision M0):

{{table: #### ls_joint: SR minus PS restart | keep=tau_source,phase,setting,all,first | where=\| M0 \|}}

RMSE against the noiseless curve (negative is better):

{{table: #### rmse_f: SR minus PS restart | keep=tau_source,phase,setting,all,first | where=\| M0 \|}}

Theta error:

{{table: #### theta_err: SR minus PS restart | keep=tau_source,phase,setting,all,first | where=\| M0 \|}}

With the hard decision, eps = 0.45 has the same log score as the selected setting (differences between -0.4 and +0.4), a
better RMSE than PS restart in every cell (0.004 to 0.022, the two oracle intervals include zero) where the selected
setting has none, and a smaller first-visit cost in RMSE (0.007 to 0.018 against 0.027 to 0.037) and in the clipped score,
though not in the raw score. eps = 0.3 keeps about half of the log-score gain with oracle and wCUSUM tau, costs little or
nothing on first visits and leaves theta almost alone with oracle tau (+0.02).

The same two settings with the soft mixture M1 (eps = 0.3 is in `summary/tables.md`). Joint log score:

{{table: #### ls_joint: SR minus PS restart | keep=tau_source,phase,setting,all,first | where=\| M1 \| | drop=e0\.3 }}

RMSE against the noiseless curve:

{{table: #### rmse_f: SR minus PS restart | keep=tau_source,phase,setting,all,first | where=\| M1 \| | drop=e0\.3 }}

With the mixture, eps = 0.45 gives up 0.4 to 0.7 nats against eps = 0.6 with oracle and wCUSUM tau and gains 0.2 with BOCPD
tau. Its RMSE gain is 0.024 to 0.026 in every cell, where eps = 0.6 has 0.007 to 0.023; the difference is largest with BOCPD
tau (0.025 against 0.007). CRPS is 0.024 to 0.030 better (eps = 0.6: 0.021 to 0.026) and the theta error is about the same
(+0.04 to +0.07).

I have not switched the default, because that would be selecting on test seeds; the validation criterion (log score only)
could not tell 0.45 from 0.6. For P2 I suggest carrying eps = 0.45 next to the selected setting, as P1 did.

### 3.6 Why theta error rises under recall

**What is compared.** theta* of a batch is the L2 projection of the true curve onto the simulator family under x ~ U[0, 1],
searched over the prior range [0, 3]; it is recomputed for every batch because a2 drifts. theta_hat is the weighted
posterior mean of the forecasting state, by the same formula for every method. The error |theta_hat - theta*| of SR is
compared with PS restart on the same stream: the same learner and detector, restarted from the prior U[0, 3] at every tau,
with recall off. The tables of this section are written by `calib/recall/diag_theta.py` to `summary/theta_diag.md`.

**The error has two levels.** Call a forecast *low* when theta_hat < 0.9. theta* is never below 1.24 here, so a low forecast
has an error of about 2. The medians of the two methods are about 0.05 and SR's is never the higher one; the means differ
because SR is low more often.

{{table: level of the theta error and the part carried by low forecasts}}

{{table: decomposition of SR - PS}}

{{table: shares of low forecasts}}

The difference SR - PS is the forecasts on which only SR is low, minus those on which only PS restart is low. Forecasts on
which both are in the same state contribute +0.001 to +0.005. Where neither is low (78 to 84% of the forecasts) the two
errors differ by at most 0.002. PS restart's own level is also mostly this: 53 to 63% of its mean error comes from its
7 to 10% of low forecasts.

**Where the second mode comes from.** The repository's particle filter weights a particle by how well the simulator alone
fits the batch (the weights are discrepancy-free), with sd `sigma_eps` = 0.05, so a single batch decides where the
particles go. The simulator-only fit has more than one minimum in theta. In 45% of the 300 regimes of the test seeds the
best negative theta (median -1.02) fits the full interval better than theta*, which is searched inside [0, 3] only; the
median ratio of the two RMS misfits is 1.02. And a batch that covers only [0, 0.5] usually prefers a theta far from theta*:

{{table: batches whose own least-squares theta is far from theta*}}

The filter's random walk has no bounds, so particles that start near 0 leave the prior range: theta_hat is negative on
3 to 4% of PS restart's forecasts and on 10 to 14% of SR's.

**Why SR is there more often (oracle tau).** PS restart is exposed once per segment. Its particles cover [0, 3] only at
its first batch; after that they sit within about 0.1 of each other and cannot cross to the other mode. A PS restart
learner that is low at forecast position 2 is still low at position 8 in 99.3% of the segments, and one that is not low
at position 2 is low at position 8 in 0.1%. So its state is fixed by the design of the segment's first batch. SR's
recalled learner is rebuilt from the pooled checkpoints at each of the m = 6 search steps, so it is exposed six times,
and the batch of the last rebuild fixes its state for the rest of the segment.

{{table: late forecasts by the design of one earlier batch}}

{{table: by position and the design of the batch just assimilated}}

A rerun of six streams with logging of the particle sets shows the route directly. The archive is the local learner's
history, of which about 8% is low, so a pool of up to 32 entrances often holds a low one. The rebuilt learner ends low
only when its pool held a low entrance, and then almost always if the batch covers [0, 0.5]:

{{table: state of the rebuilt learner after it assimilates the batch}}

**What it is not.**

- Not a wrong recalled regime. SR is low more often than PS restart in every bin of the retrieval weight, also when more
  than 90% of the weight is on the true regime (11.4% against 9.1%). The excess is smallest there (2 points against 4 to
  8 in the other bins), which fits the pool mechanism: a pool concentrated on one regime holds fewer entrances. Where
  neither learner is low the errors are equal in every bin except the last, where SR's is 0.006 lower:

{{table: revisits by retrieval weight on the true regime}}

- Not the phase mode or the phase gap: `reset` and `random` give the same shares and the same decomposition.
- Not false alarms: with detected tau the share of low forecasts rises in each of the three detection states, by about
  the same amount after a true change as after a false alarm, and by less before detection:

{{table: Detected tau: share of low forecasts by detection state}}

- Not a loss of particle diversity. Both learners resample at every batch and have the same spread afterwards:

{{table: ESS before resampling and spread of theta after the step}}

**It costs forecast accuracy.** The discrepancy does not make the second mode harmless. Oracle tau (the other tau sources
are in `summary/theta_diag.md`):

{{table: Forecast quality by theta state | where=oracle}}

On the forecasts where only SR is low its RMSE is about 0.2 worse than PS restart's; where only PS restart is low the
reverse holds. Where neither is low, SR with the hard decision is 0.010 to 0.016 better in RMSE with oracle tau
(0.009 to 0.013 with wCUSUM tau, where one of the two intervals reaches zero; no difference with BOCPD tau). So the
statement of Section 3.2 that M0 does not improve the RMSE holds for the average, and the average hides a gain on about
80% of the forecasts and a loss on the forecasts where recall put the learner into the second mode. One reason the second mode forecasts badly: most low learners were
born on a [0, 0.5] batch, and the repository takes the support of a learner's discrepancy from its first batch, so the
discrepancy has no support on the other half of the interval (six logged streams):

{{table: local learner checkpoints by state, with the range of the discrepancy support}}

**What follows.**

- The rise in theta error is produced by three things together: the half-interval batches of design H, the repository's
  filter (discrepancy-free weights at `sigma_eps` = 0.05 and an unbounded random walk), and SR's rebuild from the pool at
  every search step. Design S has no half-interval batches, so the P2 run on design S is a direct check.
- A stricter threshold helps because the pool is smaller: at eps = 0.3 the share of low forecasts is 0.01 to 0.015 above
  PS restart's with oracle and wCUSUM tau, and 0.03 to 0.04 above with BOCPD tau.

{{table: share of low forecasts, other heads}}

- A remedy that would stay opt-in, not implemented: at a rebuild, drop the pooled particles that lie outside the prior
  range, and weight the pool on all batches of the current segment so far instead of on the newest batch only.

## 4. Q2: soft mixture against the hard decision

Variant minus the hard decision M0, joint log score per point. `firstk_first` is the first k forecasts of first visits,
where a false recall costs most.

{{table: Exp 2. Soft mixture: variant minus hard decision | keep=tau_source,phase,variant,all,revisit,first,firstk_first}}

Variant minus PS restart:

{{table: variant minus the particle-specific restart baseline | keep=tau_source,phase,variant,all,revisit,first}}

RMSE against the noiseless curve, variant minus PS restart (negative is better):

{{table: variant minus PS restart, rmse_f | keep=tau_source,phase,variant,all,first}}

Theta error, variant minus PS restart:

{{table: variant minus PS restart, theta_err | keep=tau_source,phase,variant,all,first}}

- M1 beats M0 in every cell and every split. The margin is largest where the hard decision is weakest: on first visits
  (+4.0 to +5.1 with oracle and wCUSUM tau). With BOCPD tau the margin is small (+0.6), probably because BOCPD already mixes experts.
- Does it reduce the false-recall cost? Yes. On first visits M1 is above PS restart in log score (+2.4 to +5.0) and CRPS,
  and its RMSE is no worse (-0.013 to -0.001; four of the six intervals include zero), where M0 was 0.03 worse.
  `figs/recall/p1/summary/exp2_tradeoff.png` plots the revisit gain against the first-visit gain for the four rules.
- M1T (tempered update, eta = 0.1) is within 0.01 nats of M1 everywhere and 0.002 to 0.005 better in RMSE and CRPS. The
  tempering is not worth a separate method.
- M2 (hard switch on the last three scores) recovers about half of M1's margin with oracle tau, a fifth with wCUSUM tau and
  nothing with BOCPD tau, and its theta error is nearly as large as M0's.
- The mixture roughly halves the theta damage of recall (+0.04 to +0.08 instead of +0.08 to +0.13) but does not remove it.
  Its theta_hat is the weighted average of the two learners, so it carries the recalled learner's visits to the second
  theta mode at the mixture weight (Section 3.6).
- The mean weight on the recalled learner is 0.62 to 0.66 (Section 7): the mixture does not collapse onto one side.

The caveat of Section 6 applies most strongly here: a mixture of two overconfident forecasts scores better than either
even when neither is better, and P1 cannot say how much of M1's margin is that.

## 5. Q1 (reduced): information at n = 1

One W1 configuration at W0's eps and beta, and W3 at kappa = 1, gamma = 0.5 with estimated and with oracle labels, all
compared with W0 on the same streams. `firstm` is the first m = 6 forecasts after the changepoint.

{{table: Exp 1 (reduced). Variant minus W0 | keep=tau_source,phase,variant,all,firstm,structured,uniform}}

Stratified by the predecessor of the changepoint:

{{table: by predecessor type (first m forecasts}}

Correct-label weight at n = 1 (the weight the softmax puts on entrances of the true regime), revisits after a structured
source:

{{table: correct-label weight at n = 1, revisits after a structured source | keep=tau_source,phase,W0,W1,W3est,W3oracle}}

and after a uniform source:

{{table: correct-label weight at n = 1, revisits after a uniform source | keep=tau_source,phase,W0,W1,W3est,W3oracle}}

Accuracy of the estimated labels (pitfall "Labels"; share of detected segments whose label is consistent with their true regime):

{{table: Estimated-label accuracy}}

- **W1 hurts everywhere**, including after structured sources with phase `reset` (-1.8 [-2.7, -1.0] with oracle tau,
  -3.3 [-4.6, -1.9] with wCUSUM tau on the first m forecasts). The hypothesis that pre-change context helps in that case is
  not supported. With detected tau W1 raises the correct-label weight at n = 1 a little (0.46 to 0.50 with wCUSUM, 0.38 to
  0.42 with BOCPD, after structured sources) and the forecasts still lose. With oracle tau and phase `reset` W1 lowers that
  weight (0.42 to 0.36 after structured sources, 0.33 to 0.24 after uniform ones).
- **W3 does not help**, with either kind of label. With oracle labels and oracle tau the prior does what it is meant to do
  to the retrieval: after a structured source the correct-label weight at n = 1 rises from 0.42-0.43 to 0.71-0.72, and it
  is unchanged after a uniform source. The forecasts do not improve (+0.16 [-0.36, +0.68] and +0.02 [-0.20, +0.24] on the
  first m forecasts after a structured source). With detected tau even oracle labels do not move the correct-label weight.
  My reading: about 60% of the detected restarts are false alarms, and after a false alarm the "previous label" is the
  current regime, so a prior over successors points away from it.
- **Estimated labels are poor at the selected threshold**: 28 to 45% of the segments are labelled consistently, because a
  loose Q merges regimes. So W3 with estimated labels ran on mostly wrong labels, and its result (-0.03 to -0.32) says more
  about the labels than about the prior. At eps = 0.3 the label accuracy is 78 to 84%; W3 was not run there.
- How much does W3 lose with estimated labels against oracle labels? Nothing measurable, because neither gains: the
  difference between the two is within 0.3 nats in every cell and changes sign.
- Not answered in P1: the dependence on rho_s and on detection delay (P2). With rho_s = 0.25 only 19% of the changepoints
  follow a structured source, so the structured strata here are small (about 14 changepoints per stream).

## 6. Reading the log score at sigma_eps = 0.05

Distribution of the per-forecast joint log score per point, pooled over seeds. `share_below_clip` is the share of forecasts
below -30; the last column is the share of the summed score that comes from the worst 1% of forecasts.

{{table: Distribution of the per-forecast joint log score}}

1. **All learners are overconfident.** The data noise sd is 0.2 and the learners assume 0.05. A forecast with a perfect mean
   and only that noise variance would score about -5.9 per point; the baselines' medians are -5.3 to -7.0. A learner with
   the right noise level would score about +0.2. Between 5 and 12% of the baseline forecasts are below -30 and the worst 1%
   of forecasts carry 17 to 23% of the total. The raw log score is therefore dominated by how wrong a method is when it is
   wrong, and anything that widens the predictive law is rewarded. This is why BOCPD, which mixes several experts, has a
   much better log score than the oracle restart (-10 against -16) while its RMSE is worse (0.39 against 0.37).
   I report the clipped score, CRPS and RMSE next to the raw score for this reason. The `sigma_eps` = 0.2 run planned for P2
   is the direct test.
2. **Averaging against recalling.** M1 mixes two learners. Under overconfidence a two-component mixture beats both
   components in log score even if the second component carries no information. The evidence that this effect is present:
   M1's gain late in first visits (+3.4 to +4.0 nats with oracle tau, Section 3.3), where the recalled learner has nothing
   to offer. The evidence that it is not the whole story: M1's gain is larger on revisits than on first visits at every
   position (by 1.9 to 2.0 nats on the first k forecasts with oracle tau), and M0, which does not average, already gains on
   revisits. P1 has no control that separates the two. A head that mixes the local learner with a second, independent
   restart learner under the same rule would do it, at the cost of one more local pass per stream.
3. **Robustness against recall.** With detected tau, about half (BOCPD) to about 70% (wCUSUM) of the M0 gain comes from
   forecasts made before a
   change is detected (Section 3.3). A learner rebuilt from many historical checkpoints has a broader particle population
   and recovers faster from an undetected change; that is a real benefit of SR in this setting, but it is not evidence that
   the right regime was retrieved. Retrieval itself is modest: at n = 1 the AUC is 0.78 to 0.81 and the top-ranked entrance
   is a true match in 28 to 53% of the revisits (Section 7).

## 7. Diagnostics

Detection and cost per stream (means over the 30 seeds). `detected_within2` is the share of true changes followed by a
restart within 2 batches; `false_alarm_share` is the share of restarts more than 2 batches away from any true change.

{{table: Detection and cost per stream}}

Both detectors over-segment at `sigma_eps` = 0.05: wCUSUM restarts 172 times for 79 changes and still misses 40% of them
within 2 batches; BOCPD restarts about 340 times.

Recall diagnostics for the selected setting (shown on its M1 head, which shares the recalled learner with M0) and the two
stricter settings (means over forecasts): share of forecasts made with a recalled learner, size of Q, largest entrance
weight, and the mean mixture weight on the recalled learner.

{{table: Recall diagnostics (mean over forecasts) | where=BRPC-F(:M1|:e0\.45|:e0\.3) \|}}

Retrieval at n = 1 on revisited segments. `corr_w` is the correct-label weight, `top1` the share of cases whose top-ranked
entrance is a true match (aligned true curves within L2 distance 0.05), `auc` the area under the ROC curve of the score
against that ground truth.

{{table: Retrieval at n = 1 (search phase) | where=\| (W0|W1|W3oracle|e0\.3) \|}}

False recall: share of first visits (restart within 2 batches of the true change) on which Q is non-empty, at n = 1 and n = 6
(the stricter settings use m = 4, so only their n = 1 rows appear).

{{table: False recall: share of first visits | where=\| (W0|e0\.45|e0\.3) \|}}

## 8. Speed, memory and resuming

- Profiling showed that 85 to 96% of a pass was the repository's gpytorch hyperparameter fit, called once per new expert.
  `calib/recall/fastfit.py` does the same fit (same objective, parameterisation, initial values and Adam update) with analytic
  gradients in numpy, agrees with gpytorch to 5e-14 and is about 15 times faster. Heads with the same retrieval settings share
  one recalled learner. Check on 28 full streams against the original code: identical restart times, largest per-batch score
  difference 3e-7 (`figs/recall/speed_check/compare_vs_pilot.txt`). `--no_fast_fit` and `--no_share_learners` switch both off.
- The validation runs were made before these speed-ups, the test runs after; by the check above this does not change a number
  beyond the seventh digit.
- P1 took 38 minutes of wall time on 9 workers (420 streams of about 1,120 batches). Per stream the local learner takes
  5 s with oracle restarts, 6 s with wCUSUM and 23 s with BOCPD. The 12 heads share 6 recalled learners and take 71 to
  93 s together, so one recalled learner costs 12 to 15 s per stream, about 11 to 14 ms per batch.
- Memory (pitfall "Memory"): the archive holds one float32 checkpoint of the anchor expert per batch, 65 to 78 KB each, so
  71 to 85 MB for a stream. That matches M(1 + 1 + |S|) + |S|^2 numbers with M = 1024 and |S| = 6, 10 or 20 (at most
  92 KB at 4 bytes per number). One covariance is stored per checkpoint; per-particle covariances are not stored. Nothing
  is pruned in P1, so the archive grows linearly with the stream; pruning belongs to Exp 3. Peak process memory was 0.52 to
  0.57 GB per worker.
- Resuming: every stream writes its files atomically and its metadata last; rerunning the same command skips finished
  streams and refuses a changed configuration unless `--allow_config_change` is given. `figs/recall/p1/profile.json` is the
  run manifest.

## 9. Commands

On this machine there is no conda, so `.venv\Scripts\python` stands in for `conda run -n BRPC python`.

    python -m calib.run_recall_multiregime --profile tune  --workers 9
    python -m calib.recall.select --stage tune  --dir figs/recall/tune  --out figs/recall/tuned.json
    python -m calib.run_recall_multiregime --profile tune2 --workers 9 --tuned figs/recall/tuned.json
    python -m calib.recall.select --stage tune2 --dir figs/recall/tune2 --out figs/recall/tuned.json
    python -m calib.run_recall_multiregime --profile p1    --workers 9 --tuned figs/recall/tuned.json
    python -m calib.recall.summarize --dir figs/recall/p1
    python -m calib.recall.diag_theta --dir figs/recall/p1 --pool_seeds 0 1 2
    python -m calib.recall.build_report --template calib/recall/report_p1.tmpl.md --tables figs/recall/p1/summary/tables.md figs/recall/p1/summary/theta_diag.md --out figs/recall/REPORT.md

Outputs: per-forecast rows in `figs/recall/p1/raw/*.csv.gz` (with regime, predecessor type, phase mode, rho_s, tau source and
position in the true and the detected segment), retrieval diagnostics in `retr/`, estimated labels in `labels/`, run metadata
in `meta/`, and the tables, CSVs and figures in `figs/recall/p1/summary/`.

## 10. Not done, and what comes next

Not run in P1:

- Yang Xu's original environments (the cost of recall without recurrence), design S, the rho_s sweep, delayed tau and the
  `sigma_eps` = 0.2 run: all P2. The runner already has the profiles `p2rho`, `p2delay`, `p2S` and `p2sigma`; the original
  environments still need to be wired to the SR driver.
- Exp 3 (retrieval after n = m, tracking, lower-bound pruning, the ANN index), the K sweep and the optional environments: P3.
- W2 (dropped by the scope change; the window is implemented but was not run), the ENT and MM initialisations, the `fullT`
  label update and the Mahalanobis-overlap distance: not implemented. P1 used PART initialisation, labels that ride with
  the particles, and the plain L2 distance between mean curves throughout.

Suggested order for P2, with the reason for each change from the prompt's order:

1. `sigma_eps` = 0.2 on the P1 design (profile `p2sigma`, about 40 minutes). Every conclusion above is conditional on the
   learners being overconfident, so this run comes first.
2. A control head for Exp 2 that mixes the local learner with a second, independent restart learner under the M1 rule.
   It separates the gain of recalling from the gain of averaging. This is new, small code and one more local pass per stream.
3. Design S for Exp 0 and Yang Xu's original environments. Design S is also the direct check of Section 3.6: without
   half-interval batches the rise in theta error should mostly go away.
4. The rho_s sweep and delayed tau for W1 and W3. P1 gives no sign that either helps, so I would run these last and only
   with oracle tau, as the prompt's best case for them (rho_s = 1, oracle labels).

Open choices for Michael: whether to add the control head (my recommendation: yes), whether to keep eps = 0.45 as a
second setting in P2 (my recommendation: yes, it costs one more recalled learner per stream), and whether to add an
opt-in head with the remedy of Section 3.6 next to the unchanged default (my recommendation: yes; it tells whether the
theta damage and the missing RMSE gain of the hard decision are this one mechanism).
