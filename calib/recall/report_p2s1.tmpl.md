# Soft Historical Recall, P2 step 1: the whole pipeline at sigma_eps = 0.2

Branch `recall-experiments` (local, not pushed), run of 2026-12-07. Test seeds 0 to 29 on the P1 streams (MultiRegime,
design H, K = 10, rho_s = 0.25, 80 segments, data noise 0.2), both phase modes, oracle, wCUSUM and BOCPD tau.

Every table is copied by `calib/recall/build_report.py` from `figs/recall/s02/step1/summary/tables.md`, from
`figs/recall/s02/step1/summary/theta_diag.md` (Section 3.9), or from the P1 summary where a table is marked "P1"; nothing
is retyped. Cells are the mean over the 30 test seeds of the within-seed paired difference with a 95% t-interval. The two
phase modes are never pooled. Unless a table says otherwise the metric is the exact joint log score of the batch divided
by its size (`ls_joint`, nats per point, higher is better). Ranges in the text are over the six cells (three tau sources
x two phase modes) unless a tau source is named. The P1 report (`figs/recall/REPORT.md`, sigma_eps = 0.05, the BRPC
paper's setting) is unchanged and stays the paper-setting comparison.

## 1. Answers in brief

The three methods, all at sigma_eps = 0.2 and recomputed from the raw data: (1) the restart baseline; (2) recall during
the first m = 6 batches after a restart, as a mixture of the local learner and the recalled learner (M1); (3) the same
with recall continued after that. "Before detection" means forecasts made after the true regime has changed and before
the learner has restarted.

**A. (2) against (1): recall still helps when the model noise is right.**

- Joint log score: +0.51 to +0.69 nats per point with oracle and wCUSUM tau, +0.18 to +0.20 with BOCPD tau.
- RMSE of the forecast mean: 0.029 to 0.041 lower, which is 9 to 12%. CRPS: 0.015 to 0.026 lower. Every interval
  excludes zero.
- theta error is not better: 0.01 to 0.05 worse (two of the six intervals include zero).
- Only the mixture is safe. The hard decision gains log score (+0.12 to +0.52) and no RMSE.

**B. (3) minus (2): continued recall adds little, and mostly not by recognising regimes.**

- With a new recalled expert at every batch that has a match: +0.10 with oracle tau and +0.03 with wCUSUM and BOCPD tau;
  RMSE 0.001 to 0.006 lower. All intervals exclude zero.
- With a new expert only for a regime label that the mixture does not have yet: exactly zero at the tuned setting,
  because the labels do not work there; +0.03 to +0.04 at the strict setting with oracle and wCUSUM tau.
- Nearly all of the gain is before detection. Inside a regime that the learner has already restarted on, continued
  recall changes nothing (at most +0.02).
- Most of it is on the first batch of a new regime, where nothing of that regime has been seen, so it is hedging. The
  part that is late recognition, on later batches before the restart, is +0.05 to +0.12 with wCUSUM tau and +0.02 to
  +0.07 with BOCPD tau.

**C. (2) minus the two-learner control: the gain is not the gain of averaging two learners.**

- The mixture of two restart learners without history gains +0.007 to +0.044 over the baseline, 4 to 8% of M1's gain.
- M1 is +0.47 to +0.65 above that control with oracle and wCUSUM tau and +0.17 to +0.19 with BOCPD tau.

**D. But a history pool without any matching gets the whole log score gain.** This control was added after the main run,
because the tuned eps = 1.5 lets almost every past segment through.

- A learner pooled from all past segments with equal weight, in the same mixture, gains +0.51 to +0.72 with oracle and
  wCUSUM tau and +0.22 to +0.24 with BOCPD tau. That equals M1 with oracle tau and is 0.02 to 0.04 above M1 with
  detected tau.
- It does not get the point accuracy. Its RMSE gain is a quarter to two fifths of M1's with oracle and wCUSUM tau and
  zero with BOCPD tau, and its theta error is 0.05 to 0.10 worse than the baseline.
- The two gains sit in different places. Before detection any history in the mixture helps the log score, and the
  unmatched pool helps most (+1.5 to +2.4 there with oracle and wCUSUM tau). After a restart matching is what helps:
  M1's RMSE is 0.025 to 0.043 lower than the unmatched pool's, and with detected tau the unmatched pool is worse than
  the baseline there.
- The strict setting eps = 0.45 gives up the hedge and keeps the accuracy: log score gain +0.39 to +0.44 (oracle,
  wCUSUM) and +0.15 to +0.16 (BOCPD), RMSE 0.028 to 0.043 lower than the baseline, a lower RMSE after a restart than the
  tuned setting in every cell, and no theta cost.
- Reading: at 0.2 the log score mostly rewards a mixture that is less sure at the moment of change. Finding the right
  regime shows in point accuracy after the restart. The validation log score selected the hedge.

**E. Detected tau, true changes against false alarms.**

- After false alarms recall gains as much as after true changes: +0.36 to +0.39 against +0.32 to +0.38 with wCUSUM tau,
  +0.16 to +0.17 against +0.10 to +0.13 with BOCPD tau. RMSE is 0.017 to 0.036 lower after false alarms.
- That is new against P1, where the RMSE gain after false alarms was zero.
- The largest gain per forecast is before detection, +1.3 to +1.5 (wCUSUM) and +0.44 to +0.46 (BOCPD). Those forecasts
  carry about 60% and about 40% of M1's overall gain.

**F. W1 against W0.** W1 is not better overall at 0.2 either (-0.03 to +0.00 in log score, RMSE 0.003 to 0.013 worse).
After false alarms the log score does not move and RMSE is 0.002 to 0.007 lower; after true changes RMSE is 0.008 to
0.014 higher. P1 shows the same pattern at 0.05.

**G. The baseline at 0.2.** Its log score is -0.41 to -0.97, against -11.0 to -18.0 at 0.05, and the share of forecasts
below -30 falls from 9 to 10% to 0.1%. The overconfidence that limited the P1 numbers is gone. RMSE of the baseline
changes little with oracle tau and falls from 0.37 to 0.29 with BOCPD tau.

**What I would change for step 2** (Section 6; Michael decides): report eps = 1.5 and eps = 0.45 side by side instead of
one default; keep the unmatched pool as a control head in every run; look at RMSE and CRPS next to the log score when
settings are selected.

## 2. What was run

### 2.1 What changed against P1

| Item | P1 | Step 1 |
|---|---|---|
| Model noise `sigma_eps` | 0.05 (repository and paper default) | 0.2, equal to the data noise |
| Streams and seeds | test seeds 0 to 29, both phase modes | the same streams |
| Local learners, checkpoints, detected tau | computed at 0.05 | recomputed from the raw data at 0.2; nothing from the 0.05 runs is reused |
| Mean curves and distances | the reference file's settings, noise 0.2, tempering 0.1 | identical (see the note below) |
| m, mixture flags (alpha = 0.2, distance-based start) | tuned on validation seeds at 0.05 | kept: m = 6, alpha = 0.2 |
| eps, beta | 0.6, 3 | retuned on the validation seeds at 0.2: eps = 1.5, beta = 0.3 (Section 2.3) |
| Heads | off, M0, M1, M1T, M2, W1, W3, side settings | off, M0, M1, continued recall (three rules), two control heads, W1, the strict side setting, and a history pool without matching |

Note on the mean curves. In this code the batch mean curve mu_hat_b has always been computed with its own fixed settings
(noise 0.2, tempering eta_theta = 0.1, fixed kernel on 12 support points; `calib/recall/fingerprint.py`), from (x, y)
only. It never read the learner's `sigma_eps`. So the distances between batches are the same numbers as in P1, and no
0.05-era quantity enters a 0.2 run anywhere: the archive, the recalled learners and the restart times are all recomputed.
eps and beta were retuned anyway, because how much a given match is worth changes with the learner.

### 2.2 The three methods and the controls

All compared methods see the same stream and the same local learner, so every difference is paired.

- **(1) Restart baseline (PS).** The repository's particle-specific BRPC-F restart learner with the given tau source
  (`PS-Oracle-BRPC-F`, `PS-C-BRPC-F`, `PS-B-BRPC-F`). No recall. The head `:off` reproduces it exactly.
- **(2) Recall for n <= m (R1).** The search phase of P1: at each of the first m = 6 batches after a restart the recalled
  learner is rebuilt from the pooled checkpoints, then it continues without re-initialisation. `M0` is the hard decision
  at n = m. `M1` is the mixture of the local learner and the recalled learner with weights
  `pi_e <- pi_e p_e(Y_t | X_t)`, then `pi <- (1 - alpha) pi + alpha / E`. M1 is the form used for the comparison.
- **(3) Recall continued after n = m (R2).** The same M1 mixture, plus: at every batch after n = m a full search over all
  entrances is run on the sliding window of the last m batches (aligned checkpoint a + m - 1). A new match starts one more
  recalled expert in the mixture; an existing expert is never re-initialised. At most 3 recalled experts; when the cap is
  reached the one with the lowest pi is dropped. A new expert enters with the fixed-share weight alpha / E.
  For n <= m an R2 head is the M1 head, number for number, so (3) minus (2) is the effect of what happens after n = m.
- **Control with two restart learners.** The M1 mixture of the local learner and a second restart learner that uses no
  history. It is restarted from the prior at the same batches as the local learner and runs on its own random stream.
- **Control with a history pool and no matching** (added after the main run, Section 3.4). The M1 mixture of the local
  learner and a learner that is built, for n <= m, from every past entrance with equal weight: no distance threshold, no
  distance weighting, no cap on the pool. It is (2) with the matching taken out.

The prompt does not say when a match counts as new, so (3) was run with three rules:

| Head | A match at batch t starts a new expert when |
|---|---|
| `R2each` | Q_t is nonempty: a fresh recalled expert at every batch with a match |
| `R2lab` | the top estimated regime label of Q_t is carried by no live recalled expert |
| `R2orc` | the same test with the true regime labels (diagnostic upper bound, not a usable method) |

and the two-learner control in two forms:

| Head | The second restart learner is in the mixture |
|---|---|
| `ctrl` | exactly when the recalled learner of (2) is, starting with the same weight. `M1 - ctrl` is what the recalled state adds over a fresh learner mixed in the same way |
| `ctrlA` | from every restart on, starting at (1/2, 1/2): the plain two-learner ensemble, also on first visits |

### 2.3 Retuning eps and beta at 0.2

Validation seeds 1000 to 1009, both phase modes, oracle and wCUSUM tau, m = 6 and the mixture flags fixed. Criterion: gain
of the M1 mixture over recall off in the joint log score, mean over the two tau sources. No test seed was used.

- First grid, eps in {0.3, 0.45, 0.6, 0.8, 1.0} x beta in {1, 3, 10, 30}: the best point was the corner (1.0, 1), so the
  grid was extended to eps in {1.0, 1.5, 2.5} x beta in {0.1, 0.3, 1.0}.
- Result: every point with eps >= 1.0 and beta <= 1 is within 0.006 of the others (+0.557 to +0.563). The argmax is
  **eps = 1.5, beta = 0.3** (+0.563 [+0.507, +0.619]) and that is the default of this report.
- eps = 0.45 (the P1 strict side setting, here with its best beta = 1) reaches +0.399 on validation. It is carried through
  every table as the side setting `e0.45`.

What the selected setting means matters for everything below. With eps = 1.5 almost every past entrance is inside the
threshold (Section 4: Q is nonempty on 99 to 100% of first visits and holds 33 to 86 entrances there), and the weights
exp(-0.3 n D^2) are close to flat at small n. What is left of the matching is the cap: the pool is the 32 nearest
entrances. With eps = 0.45 the matching is real: at n = 1 the pool puts 0.42 to 0.48 of its weight on the true regime on
revisits, against 0.14 to 0.16 at the default, and estimated regime labels are right for 55 to 65% of the segments,
against 9 to 11%. The validation log score prefers the loose setting. Section 3.4 shows why, and what it costs.

## 3. Results

### 3.1 The restart baseline at 0.2 and at 0.05

Joint log score per point, levels. Step 1 (sigma_eps = 0.2):

{{table: levels, ls_joint (all forecasts | drop=^SR- | file=1}}

P1 (sigma_eps = 0.05), the same streams:

{{table: levels, ls_joint (all forecasts | drop=^SR- | file=2}}

RMSE of the forecast mean against the noiseless curve, step 1 then P1:

{{table: levels, rmse_f (all forecasts | drop=^SR- | file=1}}

{{table: levels, rmse_f (all forecasts | drop=^SR- | file=2}}

theta error, step 1 then P1:

{{table: levels, theta_err (all forecasts | drop=^SR- | file=1}}

{{table: levels, theta_err (all forecasts | drop=^SR- | file=2}}

Distribution of the per-forecast log score at 0.2:

{{table: Distribution of the per-forecast joint log score | where=PS- | file=1}}

- The log score is on another scale. The PS restart baseline is at -0.81 to -0.97 with oracle and wCUSUM tau and -0.41 to
  -0.43 with BOCPD tau; at 0.05 it was -15.2 to -18.0 and -11.0 to -11.1. The share of forecasts below -30 falls from 9 to
  10% to 0.1%, and the median forecast scores -0.13 (oracle and wCUSUM) or -0.01 (BOCPD). A correct mean with noise 0.2
  would score 0.19. The first limit named in the P1 report, that every learner was overconfident, is gone.
- Point accuracy of the baseline changes little with oracle tau (RMSE 0.346 to 0.350 at 0.05, 0.337 to 0.340 at 0.2),
  somewhat with wCUSUM tau (0.366 to 0.369, now 0.350 to 0.353) and a lot with BOCPD tau (0.374 to 0.377, now 0.289 to
  0.293). BOCPD raises fewer false alarms at 0.2 (Section 4), and its theta error falls from 0.28 to 0.29 to 0.16 to 0.17.
- So all gains below are measured against a stronger baseline than in P1, and in nats they cannot be compared with P1's.

### 3.2 Methods (1), (2), (3) and the controls against the restart baseline

Joint log score per point, method minus PS, all forecasts:

{{table: setting default (eps=1.5): against the restart baseline, ls_joint | file=1}}

CRPS (negative is better):

{{table: setting default (eps=1.5): against the restart baseline, crps | file=1}}

RMSE of the forecast mean (negative is better):

{{table: setting default (eps=1.5): against the restart baseline, rmse_f | file=1}}

theta error (negative is better):

{{table: setting default (eps=1.5): against the restart baseline, theta_err | file=1}}

- **(2) against (1).** The M1 mixture gains +0.51 to +0.54 nats per point with oracle tau, +0.62 to +0.69 with wCUSUM tau
  and +0.18 to +0.20 with BOCPD tau; every interval excludes zero. RMSE falls by 0.029 to 0.041 on a level of 0.29 to 0.35
  (9 to 12%), CRPS by 0.015 to 0.026.
- The hard decision (M0) gains less log score (+0.12 to +0.52) and no point accuracy: its RMSE is 0.008 to 0.015 worse than
  the baseline with oracle and wCUSUM tau and unchanged with BOCPD tau. As in P1, recall is only safe inside the mixture.
- theta error does not improve. M1 is 0.01 to 0.05 worse than the baseline (two of the six intervals include zero), M0
  0.04 to 0.12 worse. Section 3.9.
- The two control heads gain +0.007 to +0.044, which is 4 to 8% of M1's gain. `ctrl` and `ctrlA` agree to the third decimal.

### 3.3 What continued recall adds: (3) minus (2)

{{table: setting default (eps=1.5): what continued recall adds and what recall adds over averaging, ls_joint | keep=tau_source,phase,R2each - M1,R2lab - M1,R2orc - M1 | file=1}}

RMSE:

{{table: setting default (eps=1.5): what continued recall adds and what recall adds over averaging, rmse_f | keep=tau_source,phase,R2each - M1,R2lab - M1,R2orc - M1 | file=1}}

By detection state of the forecast (joint log score):

{{table: setting default (eps=1.5): by detection state of the forecast, ls_joint | keep=tau_source,phase,subset,share of forecasts,R2each - M1,R2lab - M1 | file=1}}

Forecasts made before the restart, split into the change batch itself and later batches:

{{table: setting default (eps=1.5): forecasts before detection, the change batch against later batches, ls_joint | file=1}}

The same three tables at the strict side setting, where the label rule is able to act:

{{table: setting e0.45 (eps=0.45): what continued recall adds and what recall adds over averaging, ls_joint | keep=tau_source,phase,R2each - M1,R2lab - M1 | file=1}}

{{table: setting e0.45 (eps=0.45): by detection state of the forecast, ls_joint | keep=tau_source,phase,subset,share of forecasts,R2each - M1,R2lab - M1 | file=1}}

{{table: setting e0.45 (eps=0.45): forecasts before detection, the change batch against later batches, ls_joint | file=1}}

- **`R2each` (a new expert at every batch with a match).** Continued recall adds +0.10 nats per point with oracle tau
  and +0.03 with wCUSUM and BOCPD tau; every interval excludes zero. That is about a fifth of what (2) gains over the
  baseline with oracle tau, a twentieth with wCUSUM tau and a seventh with BOCPD tau. RMSE falls by another 0.005 to
  0.006 with oracle tau and 0.001 to 0.002 with detected tau.
- **`R2lab` (a new expert only for a regime label not yet in the mixture).** At the default setting it does nothing: no
  new expert was started in any of the 180 streams, so R2lab equals M1 to the last digit. With eps = 1.5 every segment
  recalls something and inherits a label, the estimated labels are right for 9 to 11% of the segments (Section 4), and
  no match ever carries a label that the mixture does not already have. At the strict setting the labels work (55 to 65%
  right) and the rule adds +0.04 with oracle tau, +0.03 to +0.04 with wCUSUM tau and +0.003 to +0.004 with BOCPD tau.
- **`R2orc` (the same rule with the true labels).** +0.03 with oracle tau and below +0.01 with detected tau. A regime
  that is truly missing from the mixture after n = m is a rare event, so the larger gain of R2each does not come from
  finding missing regimes.
- **Where the gain sits.** Almost all of it is in forecasts made after the regime has changed and before the learner has
  restarted. With oracle tau that state is the forecast of the first batch of each new segment (7% of the forecasts):
  R2each gains +1.1 to +1.2 there and +0.02 on the other 93%. With detected tau it gains +0.10 to +0.15 before detection
  and at most +0.003 after a restart, after a true change and after a false alarm alike.
- **Before detection, two different things happen.** On the change batch itself nothing of the new regime has been seen,
  and R2each still gains +1.1 to +1.2 (oracle) and +0.23 to +0.29 (detected tau). That cannot be recognition of the new
  regime. My reading: R2each replaces its recalled experts all the time (it starts one at every search and drops one
  once three are alive, Section 3.8), and a freshly pooled expert is less committed to the regime that is about to end.
  Section 3.4 supports this: a pool of all history without any matching, which cannot recognise anything, also beats M1
  on the forecasts before detection, by 0.17 to 0.51. On the later batches before the restart, where the sliding window
  does contain the new regime, R2each gains +0.05 (wCUSUM) and +0.07 (BOCPD) at the default setting and +0.11 to +0.12
  and +0.02 to +0.03 at the strict one; the label rule at the strict setting gains +0.10 with wCUSUM tau. This second
  part is continued recall working as intended: it finds the new regime while the detector is still silent. It matters
  with a slow detector. With wCUSUM tau about 21% of all forecasts are in that state.
- **Answer to "what is the gain of continued recall itself".** Small and positive. +0.10 with oracle tau, of which four
  fifths is the effect on the change batch; +0.03 with detected tau, nearly all of it before detection. Inside a regime
  that the learner has already restarted on, continued recall changes nothing measurable.

### 3.4 What recall adds over two restart learners, and what matching adds over pooled history

Against the two-learner control:

{{table: setting default (eps=1.5): what continued recall adds and what recall adds over averaging, ls_joint | keep=tau_source,phase,M1 - ctrl,M1 - ctrlA | file=1}}

{{table: setting default (eps=1.5): what continued recall adds and what recall adds over averaging, rmse_f | keep=tau_source,phase,M1 - ctrl,M1 - ctrlA | file=1}}

Against the history pool without matching. Joint log score, all forecasts:

{{table: no-matching control, ls_joint (all forecasts) | file=1}}

RMSE:

{{table: no-matching control, rmse_f (all forecasts) | file=1}}

CRPS:

{{table: no-matching control, crps (all forecasts) | file=1}}

theta error:

{{table: no-matching control, theta_err (all forecasts) | file=1}}

By subset, joint log score then RMSE:

{{table: no-matching control by subset, ls_joint | file=1}}

{{table: no-matching control by subset, rmse_f | file=1}}

- **Two restart learners are not the explanation.** M1 is +0.47 to +0.65 above the two-learner control with oracle and
  wCUSUM tau and +0.17 to +0.19 with BOCPD tau, and 0.029 to 0.038 better in RMSE. The control itself gains +0.007 to
  +0.044 over the baseline and at most 0.003 in RMSE. The always-on form `ctrlA` gives the same numbers.
- **A history pool without matching gets the whole log score gain.** `nomatch:M1` gains +0.51 to +0.53 with oracle tau,
  +0.66 to +0.72 with wCUSUM tau and +0.22 to +0.24 with BOCPD tau. M1 minus this control is +0.00 with oracle tau (both
  intervals include zero) and -0.02 to -0.04 with detected tau (all four intervals below zero). The strict setting is
  0.07 to 0.30 below it.
- **It does not get the point accuracy.** Its RMSE is 0.009 to 0.014 below the baseline with oracle and wCUSUM tau and
  equal to the baseline with BOCPD tau. M1 is 0.020 to 0.031 below it in RMSE, 0.009 to 0.013 in CRPS and 0.036 to 0.057
  in theta error; the strict setting is 0.017 to 0.034 below it in RMSE and 0.05 to 0.10 in theta error. Against the
  baseline the unmatched pool's theta error is 0.05 to 0.10 worse. Used as a hard decision the unmatched pool is 0.05 to
  0.07 worse than the baseline in RMSE.
- **First visits.** On first visits the unmatched pool gains as much log score as M1 (+0.38 to +0.52 with oracle and
  wCUSUM tau; the difference to M1 is -0.01 to +0.02). This is where the first-visit gain of M1 in Section 3.5 comes
  from. In RMSE M1 is still 0.012 to 0.016 better than the unmatched pool on first visits: matching on the mean curve
  also finds regimes that resemble the new one.
- **Where each gain sits** (tables below). Before detection the unmatched pool is the best head in log score: +2.3 to
  +2.4 over the baseline with oracle tau, +1.5 to +1.7 with wCUSUM tau, +0.74 to +0.76 with BOCPD tau; M1 is 0.17 to
  0.51 below it there and the strict setting 0.48 to 1.10 below it. After a restart M1 is +0.02 to +0.04 above the
  unmatched pool in log score (every interval excludes zero) and 0.025 to 0.043 better in RMSE, and with detected tau
  the unmatched pool's RMSE is 0.007 to 0.018 worse than the baseline's (seven of the eight intervals exclude zero).
- **The strict setting after a restart** is more accurate than the default in every cell: RMSE 0.027 to 0.045 below the
  baseline, against 0.016 to 0.043 for the default, and 0.031 to 0.052 below the unmatched pool. Before detection it is
  the weakest of the three in both metrics.
- **Why the validation log score chose eps = 1.5.** The 32 nearest of everything keeps most of the hedge of the
  unmatched pool before detection and most of the accuracy of matching after a restart. On the criterion used, it cannot
  be told from the unmatched pool.
- **What this means for the claim.** At this noise level "recall improves the log score" cannot be told from "any
  history in the mixture improves the log score". What is specific to recall is the gain in point accuracy after a
  restart, and it is larger with strict matching.

Joint log score by detection state:

{{table: no-matching control by detection state of the forecast, ls_joint | file=1}}

RMSE by detection state:

{{table: no-matching control by detection state of the forecast, rmse_f | file=1}}

### 3.5 Where the differences sit: revisits, first visits, early and late forecasts

{{table: setting default (eps=1.5): by subset, ls_joint | drop=R2lab|R2orc|ctrlA | file=1}}

{{table: setting default (eps=1.5): by subset, rmse_f | drop=R2lab|R2orc|ctrlA | file=1}}

Gain by position in the true segment (pos1 = the first batch of a new regime, forecast before anything from it is seen):

{{table: gain over PS restart by position in the true segment, ls_joint | file=1}}

- **Revisits against first visits.** At the default setting M1 gains +0.52 to +0.72 on revisits with oracle and wCUSUM
  tau (+0.19 to +0.21 with BOCPD tau) and +0.38 to +0.52 on first visits (+0.12 to +0.13). A first visit has no earlier
  copy of its regime in the archive, and it still gets 60 to 81% of the revisit gain. At the strict setting the first
  visits get 36 to 49% of the revisit gain (Section 3.4).
- **The change batch.** The forecast of the first batch of a new regime gains most: +1.5 to +1.9 with oracle tau, +2.2
  to +2.8 with wCUSUM tau and +0.76 to +0.95 with BOCPD tau, on revisits and on first visits. No method can know the new
  regime at that point. The gain there comes from a mixture that is less sure of the old regime, not from one that knows
  the new one.
- **RMSE.** On revisits M1 is 0.033 to 0.044 better than the baseline in every cell. On first visits it is 0.011 to
  0.024 better with oracle and wCUSUM tau and 0.004 to 0.007 with BOCPD tau (one of the two BOCPD intervals includes
  zero).
- **The open question of P1, the late part of first visits.** There the two-learner control gains +0.00 to +0.02 and M1
  gains +0.23 to +0.33 with oracle and wCUSUM tau (+0.04 to +0.05 with BOCPD tau). So that gain is not the gain of
  averaging two learners. It is not regime recall either, since nothing of this regime is in the archive. Section 3.4
  shows what it is: the unmatched history pool gets nearly the same gain there (+0.23 to +0.30 with oracle and wCUSUM
  tau).

### 3.6 Detected tau: true changepoints against false alarms

undetected = the true regime has changed and the learner has not restarted yet; after_change = the current detected
segment started within 2 batches of a true change; after_false_alarm = it started later inside a true segment.

Step 1, joint log score:

{{table: setting default (eps=1.5): by detection state of the forecast, ls_joint | keep=tau_source,phase,subset,share of forecasts,M0 - PS,M1 - PS,ctrl - PS,M1 - ctrl | where=wcusum|bocpd | file=1}}

Step 1, RMSE:

{{table: setting default (eps=1.5): by detection state of the forecast, rmse_f | keep=tau_source,phase,subset,share of forecasts,M0 - PS,M1 - PS,ctrl - PS,M1 - ctrl | where=wcusum|bocpd | file=1}}

P1 (sigma_eps = 0.05, eps = 0.6):

{{table: detected tau: gain over PS restart by detection state of the forecast | where=wcusum|bocpd | file=2}}

- **After false alarms recall gains as much as after true changes.** Log score: +0.36 to +0.39 after false alarms
  against +0.32 to +0.38 after true changes with wCUSUM tau, and +0.16 to +0.17 against +0.10 to +0.13 with BOCPD tau.
  RMSE: 0.017 to 0.018 better against 0.016 to 0.017 (wCUSUM), and 0.033 to 0.036 better against 0.024 to 0.026 (BOCPD).
  After a false alarm the restart baseline has thrown away a posterior that was still valid, and the archive holds the
  earlier part of the same segment.
- **This is new against P1.** At 0.05 the M1 mixture gained log score after false alarms (+3.2 to +4.3) but no RMSE
  (-0.005 to +0.001, all four intervals include zero).
- **The largest gain per forecast is before detection:** +1.3 to +1.5 with wCUSUM tau and +0.44 to +0.46 with BOCPD tau,
  RMSE 0.068 to 0.079 and 0.036 to 0.038 better. These forecasts are 28 to 29% of the stream with wCUSUM tau and 18%
  with BOCPD tau, and they carry about 60% and about 40% of M1's overall log score gain.
- **The two-learner control** gains +0.02 to +0.11 before detection and at most +0.02 after a restart.
- **The hard decision (M0)** is better than the baseline before detection and worse after a restart in RMSE with wCUSUM
  tau (0.03 to 0.045 worse, after true changes and after false alarms).
- At 0.2 the detectors raise fewer false alarms than at 0.05 (Section 4): 36 to 40% of the forecasts follow a false
  alarm, against 45% (wCUSUM) and 60% (BOCPD) in P1.

### 3.7 W1 against W0 by detection state

W1 adds the n batches before the detected changepoint to the matching window. It was meant for false alarms, where those
batches belong to the same regime.

Step 1, joint log score:

{{table: W1 minus W0, ls_joint | file=1}}

Step 1, RMSE:

{{table: W1 minus W0, rmse_f | file=1}}

P1, joint log score and RMSE:

{{table: W1 minus W0, ls_joint | file=2}}

{{table: W1 minus W0, rmse_f | file=2}}

- **Overall, at 0.2, W1 is not better than W0.** In the M1 mixture the log score difference is -0.03 to +0.00 (four of
  the six intervals are below zero) and RMSE is 0.003 to 0.013 worse.
- **After false alarms,** the case W1 was built for, the log score does not move (-0.008 to +0.004) and RMSE is 0.002 to
  0.007 better (three of the four intervals exclude zero).
- **After true changes** W1 is worse: log score -0.01 to -0.03 and RMSE 0.008 to 0.014 worse in the M1 mixture, 0.026 to
  0.032 worse with the hard decision.
- **P1 shows the same pattern at 0.05** (hard decision only; P1 had no W1 head in the mixture): after false alarms W1
  loses 0.10 to 0.45 in log score and is 0.008 to 0.012 better in RMSE; after true changes it loses 0.4 to 2.8 in log
  score, and its RMSE is 0.017 to 0.027 worse with oracle and wCUSUM tau and unchanged with BOCPD tau.
- So in both runs W1 buys a small RMSE gain after false alarms and pays more than that after true changes. It would only
  pay off if the method knew which restarts are false alarms, and the detector does not say.

### 3.8 What the continued search does

Per stream (about 1,120 batches), mean over seeds:

{{table: Continued search after n = m | file=1}}

New recalled experts, pooled over seeds:

{{table: new recalled experts by state | file=1}}

- **How often the search runs.** At 632 batches per stream with oracle tau (56% of the batches), 234 to 248 with wCUSUM
  tau and 362 with BOCPD tau. Detected segments are short (155 to 166 restarts against 79 true changes), so n often does
  not get past m = 6.
- **`R2each` is a rolling refresh.** At the default setting Q is never empty, so a new expert is started at every
  search, and once three are alive one is dropped each time (474 drops per stream with oracle tau). On average 2.3 to
  2.6 recalled experts are alive. At the strict setting Q is nonempty in 78 to 88% of the searches.
- **`R2lab`** starts no expert at the default setting and 21 to 31 per stream at the strict one. `R2orc` starts 16 to
  36.
- **Quality of the new experts.** Inside the detected regime the nearest entrance comes from the true regime in 62 to
  67% of the starts at the default setting and 69 to 74% at the strict one; the weight of the pool on the true regime is
  0.20 against 0.60 to 0.64. Before detection, when the window straddles the change, the nearest entrance is from the
  new regime in 52 to 53% of the starts with wCUSUM tau and 25 to 27% with BOCPD tau (61 to 62% and 30 to 31% at the
  strict setting). BOCPD restarts quickly, so its windows before detection hold few batches of the new regime.

### 3.9 theta error

{{table: decomposition of SR - PS | file=3}}

{{table: share of low forecasts, other heads | file=3}}

- The mechanism is the one of the P1 report (Section 3.6 there). The increase in theta error under recall comes from
  forecasts in which the learner sits in the second mode of the simulator-only fit (theta_hat below 0.9). Where neither
  learner is in that mode, the hard decision and the baseline differ by +0.000 to +0.007.
- At 0.2 the baseline is in that mode in 6 to 7% of its forecasts with oracle and wCUSUM tau and 3 to 4% with BOCPD tau.
  The hard decision at eps = 1.5 is there in 11 to 13% (5 to 7% with BOCPD tau), the M1 mixture in 8 to 10% (4 to 5%),
  the strict hard decision in 7 to 9% (4 to 5%).
- In the M1 mixture the theta error is 0.01 to 0.05 above the baseline at the default setting (Section 3.2) and equal to
  it at the strict setting (-0.008 to +0.007, all six intervals include zero; Section 3.4). Continued recall with
  `R2each` lowers it by 0.02 with oracle tau and by 0.00 to 0.01 with detected tau.
- This is what the reflected random walk of step 2 is meant to address: it keeps theta inside [0, 3] for every method.

## 4. Diagnostics

Retrieval at n = 1 on revisited segments (corr_w = weight of the pool on the true regime; top1 = the nearest entrance is
from the true regime):

{{table: Retrieval at n = 1 (search phase), revisited segments | file=1}}

Share of first visits with a nonempty Q and the size of Q there (at n = 1 and at n = m = 6):

{{table: False recall: share of first visits | file=1}}

Estimated-label accuracy:

{{table: Estimated-label accuracy | file=1}}

Detection and cost per stream:

{{table: Detection and cost per stream | keep=tau_source,local,phase,n_true,n_detected,detected_within2,false_alarm_share,wall_s,local_s,heads_s,n_heads,archive_mb | file=1}}

- **How selective the pool is.** At n = 1 on revisits the nearest entrance is from the true regime in 41 to 53% of the
  searches (the distances are the same for both settings). The weight of the pool on the true regime is 0.14 to 0.16 at
  the default setting and 0.42 to 0.48 at the strict one; with 10 regimes an unselective pool would give about 0.1.
- **First visits.** At the default setting Q is nonempty in 99 to 100% of the first visits and holds 33 to 86 entrances.
  At the strict setting it is nonempty in 64 to 78% at n = 1 (5 to 11 entrances) and in 24 to 40% at n = 6 (1 to 3).
- **Labels.** Right for 9 to 11% of the segments at the default setting and 55 to 65% at the strict one.
- **Detection at 0.2.** wCUSUM: 155 to 158 restarts for 79 true changes, 64% of the true changes found within 2 batches,
  55% of the restarts are false alarms (P1: 172 to 173 restarts, 59 to 60%, 59%). BOCPD: 165 to 166 restarts, 84 to 86%,
  48 to 49% (P1: 336 to 342 restarts, 91 to 92%, 62 to 63%).
- **Cost.** One stream with its 15 heads takes 117 to 174 s on one core; the local learner alone takes 5 to 29 s. The
  420 streams of the main run took 56 minutes on 9 workers, the 180 streams of the unmatched-pool control 40 minutes
  (its pool has no cap, so each rebuild is larger).
- **Audit.** 469,882 scored batches; in every one the learner state changed only after the batch was scored. Old heads
  are unchanged by the new code: the rows of the local learner and of the heads `:off`, default and `:M1` are identical
  with and without the new heads, an R2 head with the cap set to zero equals M1, and every R2 head equals M1 up to n =
  m. The control run of Section 3.4 reproduces the baseline rows of the main run exactly (402,756 shared forecasts,
  largest difference 0).

## 5. Commands and files

Commands, in order (on this machine the interpreter is `.venv/Scripts/python`; the repository documents them as
`conda run -n BRPC python -m ...`):

    # retune eps and beta on the validation seeds at sigma_eps = 0.2 (m and the mixture flags come from tuned_in.json)
    python -m calib.run_recall_multiregime --profile tune_eb  --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune
    python -m calib.run_recall_multiregime --profile tune_eb2 --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune_ext
    python -m calib.recall.select --stage tune_eb --dir figs/recall/s02/tune --more figs/recall/s02/tune_ext --base figs/recall/s02/tuned_in.json --out figs/recall/s02/tuned.json
    # test seeds: main run, then the history pool without matching
    python -m calib.run_recall_multiregime --profile p2s1  --workers 9 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step1
    python -m calib.run_recall_multiregime --profile p2s1b --workers 9 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step1b
    # tables and this report
    python -m calib.recall.summarize  --dir figs/recall/s02/step1 --more figs/recall/s02/step1b
    python -m calib.recall.diag_theta --dir figs/recall/s02/step1
    python -m calib.recall.build_report --template calib/recall/report_p2s1.tmpl.md --tables figs/recall/s02/step1/summary/tables.md figs/recall/p1/summary/tables.md figs/recall/s02/step1/summary/theta_diag.md --out figs/recall/REPORT_P2.md

Every run resumes when the same command is repeated; finished streams are skipped.

| What | Where |
|---|---|
| Continued recall (R2), control heads | `calib/recall/driver.py` (`r2_step`, `r2_forecast`, `ControlLearner`, `ctrl_forecast`); all opt-in through `HeadSpec` |
| Profiles `tune_eb`, `tune_eb2`, `p2s1`, `p2s1b` | `calib/run_recall_multiregime.py` |
| Selection of eps and beta | `calib/recall/select.py`, result in `figs/recall/s02/tuned.json`, grid in `figs/recall/s02/tune/selection_eb.csv` |
| Tables | `calib/recall/summarize.py`, output in `figs/recall/s02/step1/summary/` (`tables.md`, `step1_paired.csv`, `nomatch_paired.csv`, `w1_by_detection_state.csv`, `r2_events.csv.gz`) |
| Math and commands | `rolled_cusum_modeling_workdoc.md`, subsection "P2 step 1" |
| Per-forecast rows | `figs/recall/s02/step1/raw/`, `figs/recall/s02/step1b/raw/` (on disk, not committed) |

## 6. What step 2 would run, and what step 1 changes about it

Step 2 as approved: sigma_eps stays at 0.2, one factor is changed at a time against the step 1 default.

1. theta random walk reflected into [0, 3], for every method, behind an opt-in flag.
2. eps = 0.45 next to the tuned eps.
3. The pool weighted by all batches of the current segment, as a separate head.

What step 1 suggests changing, for Michael to decide:

- **Report both settings side by side, not one default.** The tuned eps = 1.5 is close to a history pool without
  matching (Section 3.4); the strict eps = 0.45 is the setting in which recall recognises regimes. Both already run as
  heads of the same pass, so factors 1 and 3 can be run at both settings at almost no extra cost, and factor 2 becomes
  this comparison.
- **Keep the history pool without matching as a head in every later run.** It is the control that tells recall from
  hedging with history, and it costs one more head.
- **Add RMSE and CRPS next to the log score when settings are selected on validation seeds.** The log score alone
  selects the hedge.
- **Continued recall.** Its gain is small and sits before detection. It is worth carrying into step 2 only with the
  label rule at the strict setting or as `R2each`; it is also the most expensive head (a new learner at every batch).
- **W1** can be dropped: it loses overall in both runs.
- **A variant that step 1 points to, not built:** a mixture of three experts, the local learner, a strictly matched
  recalled learner and the unmatched history pool. It would keep the hedge before detection and the accuracy after a
  restart.

Step 3 is unchanged: design S, Yang Xu's original sudden and mixed environments (5 seeds, m no longer than the segment),
the rho_s sweep and delayed tau.
