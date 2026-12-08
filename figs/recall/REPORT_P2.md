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

| method | random | reset |
|---|---|---|
| B-BRPC-F | -0.411 [-0.444, -0.377] | -0.391 [-0.420, -0.361] |
| BRPC-F | -2.133 [-2.480, -1.787] | -2.605 [-3.204, -2.007] |
| C-BRPC-F | -0.919 [-0.994, -0.843] | -0.882 [-0.944, -0.821] |
| Oracle-BRPC-F | -0.882 [-0.958, -0.806] | -0.840 [-0.898, -0.782] |
| PS-B-BRPC-F | -0.430 [-0.470, -0.389] | -0.406 [-0.441, -0.371] |
| PS-C-BRPC-F | -0.968 [-1.053, -0.882] | -0.901 [-0.972, -0.830] |
| PS-Oracle-BRPC-F | -0.855 [-0.933, -0.777] | -0.805 [-0.864, -0.745] |

P1 (sigma_eps = 0.05), the same streams:

| method | random | reset |
|---|---|---|
| B-BRPC-F | -10.072 [-10.489, -9.654] | -9.885 [-10.347, -9.424] |
| BRPC-F | -38.479 [-51.788, -25.170] | -43.300 [-56.642, -29.959] |
| C-BRPC-F | -16.286 [-17.281, -15.291] | -16.158 [-17.056, -15.261] |
| Oracle-BRPC-F | -16.081 [-17.208, -14.953] | -15.203 [-15.980, -14.425] |
| PS-B-BRPC-F | -11.063 [-11.658, -10.468] | -11.023 [-11.515, -10.531] |
| PS-C-BRPC-F | -17.959 [-19.103, -16.816] | -17.581 [-18.594, -16.569] |
| PS-Oracle-BRPC-F | -16.213 [-17.371, -15.054] | -15.202 [-15.997, -14.407] |

RMSE of the forecast mean against the noiseless curve, step 1 then P1:

| method | random | reset |
|---|---|---|
| B-BRPC-F | 0.3089 [0.3025, 0.3153] | 0.3039 [0.2980, 0.3098] |
| BRPC-F | 0.5138 [0.4846, 0.5430] | 0.5401 [0.4976, 0.5826] |
| C-BRPC-F | 0.3673 [0.3590, 0.3756] | 0.3651 [0.3580, 0.3721] |
| Oracle-BRPC-F | 0.3584 [0.3509, 0.3660] | 0.3560 [0.3476, 0.3643] |
| PS-B-BRPC-F | 0.2934 [0.2860, 0.3008] | 0.2892 [0.2820, 0.2964] |
| PS-C-BRPC-F | 0.3527 [0.3442, 0.3612] | 0.3496 [0.3416, 0.3576] |
| PS-Oracle-BRPC-F | 0.3399 [0.3322, 0.3476] | 0.3367 [0.3284, 0.3450] |

| method | random | reset |
|---|---|---|
| B-BRPC-F | 0.3967 [0.3890, 0.4044] | 0.3922 [0.3836, 0.4007] |
| BRPC-F | 0.5125 [0.4661, 0.5590] | 0.5374 [0.4840, 0.5908] |
| C-BRPC-F | 0.3837 [0.3755, 0.3920] | 0.3796 [0.3721, 0.3870] |
| Oracle-BRPC-F | 0.3675 [0.3597, 0.3752] | 0.3650 [0.3558, 0.3742] |
| PS-B-BRPC-F | 0.3769 [0.3683, 0.3854] | 0.3740 [0.3663, 0.3817] |
| PS-C-BRPC-F | 0.3693 [0.3606, 0.3779] | 0.3661 [0.3572, 0.3750] |
| PS-Oracle-BRPC-F | 0.3497 [0.3419, 0.3576] | 0.3463 [0.3372, 0.3554] |

theta error, step 1 then P1:

| method | random | reset |
|---|---|---|
| B-BRPC-F | 0.1653 [0.1544, 0.1762] | 0.1612 [0.1506, 0.1717] |
| BRPC-F | 0.7064 [0.3751, 1.0377] | 0.8684 [0.3717, 1.3652] |
| C-BRPC-F | 0.2197 [0.1973, 0.2422] | 0.2269 [0.2043, 0.2494] |
| Oracle-BRPC-F | 0.2376 [0.2102, 0.2649] | 0.2325 [0.2059, 0.2591] |
| PS-B-BRPC-F | 0.1643 [0.1549, 0.1737] | 0.1694 [0.1533, 0.1855] |
| PS-C-BRPC-F | 0.2203 [0.2021, 0.2384] | 0.2294 [0.2045, 0.2543] |
| PS-Oracle-BRPC-F | 0.2376 [0.2102, 0.2649] | 0.2325 [0.2059, 0.2591] |

| method | random | reset |
|---|---|---|
| B-BRPC-F | 0.2826 [0.2571, 0.3081] | 0.2783 [0.2556, 0.3011] |
| BRPC-F | 1.2335 [0.6516, 1.8153] | 1.4333 [0.4022, 2.4643] |
| C-BRPC-F | 0.2454 [0.2294, 0.2615] | 0.2454 [0.2247, 0.2662] |
| Oracle-BRPC-F | 0.2845 [0.2502, 0.3187] | 0.2629 [0.2371, 0.2886] |
| PS-B-BRPC-F | 0.2887 [0.2668, 0.3106] | 0.2840 [0.2599, 0.3081] |
| PS-C-BRPC-F | 0.2452 [0.2274, 0.2630] | 0.2485 [0.2275, 0.2695] |
| PS-Oracle-BRPC-F | 0.2845 [0.2502, 0.3187] | 0.2629 [0.2371, 0.2886] |

Distribution of the per-forecast log score at 0.2:

| tau_source | phase | method | mean | q01 | q10 | median | q90 | share_below_clip | share_of_total_from_worst_1pct |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | PS-Oracle-BRPC-F | -0.854 | -12.656 | -2.294 | -0.125 | 0.215 | 0.001 | 0.239 |
| oracle | reset | PS-Oracle-BRPC-F | -0.805 | -12.551 | -2.162 | -0.126 | 0.219 | 0.001 | 0.247 |
| wcusum | random | PS-C-BRPC-F | -0.966 | -13.91 | -2.715 | -0.132 | 0.22 | 0.001 | 0.218 |
| wcusum | reset | PS-C-BRPC-F | -0.9 | -13.269 | -2.482 | -0.125 | 0.222 | 0.001 | 0.228 |
| bocpd | random | PS-B-BRPC-F | -0.429 | -9.674 | -0.91 | -0.011 | 0.255 | 0 | 0.368 |
| bocpd | reset | PS-B-BRPC-F | -0.405 | -8.757 | -0.855 | -0.009 | 0.258 | 0 | 0.384 |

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

| tau_source | phase | M0 - PS | M1 - PS | R2each - PS | R2lab - PS | R2orc - PS | ctrl - PS | ctrlA - PS |
|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.325 [+0.247, +0.403] | +0.536 [+0.468, +0.604] | +0.639 [+0.571, +0.707] | +0.536 [+0.468, +0.604] | +0.565 [+0.496, +0.635] | +0.041 [+0.031, +0.051] | +0.041 [+0.031, +0.051] |
| oracle | reset | +0.265 [+0.221, +0.309] | +0.505 [+0.462, +0.547] | +0.605 [+0.556, +0.654] | +0.505 [+0.462, +0.547] | +0.531 [+0.488, +0.575] | +0.030 [+0.025, +0.035] | +0.031 [+0.026, +0.036] |
| wcusum | random | +0.523 [+0.453, +0.592] | +0.692 [+0.627, +0.757] | +0.720 [+0.653, +0.787] | +0.692 [+0.627, +0.757] | +0.699 [+0.634, +0.765] | +0.043 [+0.032, +0.055] | +0.044 [+0.033, +0.055] |
| wcusum | reset | +0.445 [+0.375, +0.514] | +0.624 [+0.566, +0.683] | +0.656 [+0.596, +0.717] | +0.624 [+0.566, +0.683] | +0.633 [+0.573, +0.693] | +0.035 [+0.030, +0.040] | +0.036 [+0.031, +0.041] |
| bocpd | random | +0.144 [+0.121, +0.167] | +0.202 [+0.177, +0.228] | +0.230 [+0.203, +0.257] | +0.202 [+0.177, +0.228] | +0.207 [+0.182, +0.232] | +0.008 [+0.006, +0.011] | +0.009 [+0.007, +0.011] |
| bocpd | reset | +0.124 [+0.104, +0.144] | +0.182 [+0.163, +0.201] | +0.207 [+0.188, +0.226] | +0.182 [+0.163, +0.201] | +0.187 [+0.167, +0.206] | +0.007 [+0.006, +0.009] | +0.008 [+0.006, +0.009] |

CRPS (negative is better):

| tau_source | phase | M0 - PS | M1 - PS | R2each - PS | R2lab - PS | R2orc - PS | ctrl - PS | ctrlA - PS |
|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.0001 [-0.0044, +0.0046] | -0.0256 [-0.0287, -0.0225] | -0.0287 [-0.0318, -0.0256] | -0.0256 [-0.0287, -0.0225] | -0.0266 [-0.0297, -0.0235] | -0.0017 [-0.0022, -0.0012] | -0.0017 [-0.0022, -0.0013] |
| oracle | reset | +0.0057 [+0.0020, +0.0094] | -0.0224 [-0.0246, -0.0202] | -0.0256 [-0.0280, -0.0232] | -0.0224 [-0.0246, -0.0202] | -0.0235 [-0.0258, -0.0212] | -0.0012 [-0.0015, -0.0008] | -0.0012 [-0.0015, -0.0009] |
| wcusum | random | -0.0011 [-0.0064, +0.0042] | -0.0258 [-0.0292, -0.0223] | -0.0268 [-0.0303, -0.0233] | -0.0258 [-0.0292, -0.0223] | -0.0262 [-0.0297, -0.0227] | -0.0014 [-0.0018, -0.0010] | -0.0015 [-0.0019, -0.0011] |
| wcusum | reset | +0.0008 [-0.0042, +0.0057] | -0.0235 [-0.0266, -0.0203] | -0.0245 [-0.0277, -0.0213] | -0.0235 [-0.0266, -0.0203] | -0.0239 [-0.0271, -0.0207] | -0.0011 [-0.0014, -0.0008] | -0.0012 [-0.0015, -0.0009] |
| bocpd | random | -0.0008 [-0.0033, +0.0017] | -0.0164 [-0.0182, -0.0147] | -0.0173 [-0.0191, -0.0155] | -0.0164 [-0.0182, -0.0147] | -0.0167 [-0.0184, -0.0149] | -0.0006 [-0.0008, -0.0004] | -0.0007 [-0.0008, -0.0005] |
| bocpd | reset | +0.0007 [-0.0021, +0.0036] | -0.0149 [-0.0169, -0.0130] | -0.0158 [-0.0178, -0.0139] | -0.0149 [-0.0169, -0.0130] | -0.0151 [-0.0171, -0.0132] | -0.0004 [-0.0006, -0.0002] | -0.0005 [-0.0006, -0.0003] |

RMSE of the forecast mean (negative is better):

| tau_source | phase | M0 - PS | M1 - PS | R2each - PS | R2lab - PS | R2orc - PS | ctrl - PS | ctrlA - PS |
|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.0076 [+0.0002, +0.0151] | -0.0411 [-0.0454, -0.0367] | -0.0462 [-0.0505, -0.0420] | -0.0411 [-0.0454, -0.0367] | -0.0426 [-0.0469, -0.0383] | -0.0027 [-0.0034, -0.0020] | -0.0027 [-0.0035, -0.0020] |
| oracle | reset | +0.0150 [+0.0081, +0.0218] | -0.0365 [-0.0405, -0.0324] | -0.0422 [-0.0466, -0.0378] | -0.0365 [-0.0405, -0.0324] | -0.0385 [-0.0428, -0.0342] | -0.0019 [-0.0024, -0.0013] | -0.0019 [-0.0024, -0.0014] |
| wcusum | random | +0.0097 [+0.0006, +0.0188] | -0.0345 [-0.0399, -0.0292] | -0.0362 [-0.0416, -0.0308] | -0.0345 [-0.0399, -0.0292] | -0.0354 [-0.0408, -0.0300] | -0.0019 [-0.0025, -0.0013] | -0.0021 [-0.0026, -0.0015] |
| wcusum | reset | +0.0119 [+0.0032, +0.0205] | -0.0316 [-0.0372, -0.0261] | -0.0333 [-0.0390, -0.0277] | -0.0316 [-0.0372, -0.0261] | -0.0324 [-0.0381, -0.0268] | -0.0016 [-0.0022, -0.0011] | -0.0017 [-0.0023, -0.0012] |
| bocpd | random | -0.0015 [-0.0065, +0.0035] | -0.0317 [-0.0349, -0.0284] | -0.0328 [-0.0361, -0.0294] | -0.0317 [-0.0349, -0.0284] | -0.0320 [-0.0353, -0.0287] | -0.0009 [-0.0012, -0.0005] | -0.0009 [-0.0012, -0.0007] |
| bocpd | reset | -0.0002 [-0.0055, +0.0051] | -0.0293 [-0.0328, -0.0259] | -0.0305 [-0.0338, -0.0271] | -0.0293 [-0.0328, -0.0259] | -0.0296 [-0.0330, -0.0261] | -0.0005 [-0.0008, -0.0002] | -0.0006 [-0.0009, -0.0004] |

theta error (negative is better):

| tau_source | phase | M0 - PS | M1 - PS | R2each - PS | R2lab - PS | R2orc - PS | ctrl - PS | ctrlA - PS |
|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.0856 [+0.0409, +0.1303] | +0.0088 [-0.0141, +0.0316] | -0.0144 [-0.0388, +0.0099] | +0.0088 [-0.0141, +0.0316] | +0.0044 [-0.0197, +0.0286] | -0.0062 [-0.0102, -0.0022] | -0.0061 [-0.0099, -0.0023] |
| oracle | reset | +0.1094 [+0.0755, +0.1434] | +0.0237 [+0.0075, +0.0400] | +0.0001 [-0.0139, +0.0142] | +0.0237 [+0.0075, +0.0400] | +0.0201 [+0.0039, +0.0364] | -0.0033 [-0.0067, +0.0001] | -0.0034 [-0.0066, -0.0001] |
| wcusum | random | +0.1242 [+0.0816, +0.1668] | +0.0516 [+0.0294, +0.0738] | +0.0448 [+0.0235, +0.0660] | +0.0516 [+0.0294, +0.0738] | +0.0496 [+0.0281, +0.0711] | -0.0006 [-0.0028, +0.0015] | -0.0013 [-0.0033, +0.0007] |
| wcusum | reset | +0.1083 [+0.0717, +0.1450] | +0.0428 [+0.0220, +0.0636] | +0.0394 [+0.0191, +0.0596] | +0.0428 [+0.0220, +0.0636] | +0.0415 [+0.0206, +0.0625] | -0.0016 [-0.0041, +0.0009] | -0.0017 [-0.0041, +0.0007] |
| bocpd | random | +0.0395 [+0.0130, +0.0659] | +0.0119 [-0.0021, +0.0259] | +0.0119 [-0.0020, +0.0259] | +0.0119 [-0.0021, +0.0259] | +0.0124 [-0.0018, +0.0266] | -0.0003 [-0.0012, +0.0006] | -0.0005 [-0.0011, +0.0002] |
| bocpd | reset | +0.0631 [+0.0273, +0.0990] | +0.0227 [+0.0058, +0.0396] | +0.0200 [+0.0035, +0.0366] | +0.0227 [+0.0058, +0.0396] | +0.0223 [+0.0055, +0.0391] | -0.0007 [-0.0018, +0.0004] | -0.0010 [-0.0021, +0.0001] |

- **(2) against (1).** The M1 mixture gains +0.51 to +0.54 nats per point with oracle tau, +0.62 to +0.69 with wCUSUM tau
  and +0.18 to +0.20 with BOCPD tau; every interval excludes zero. RMSE falls by 0.029 to 0.041 on a level of 0.29 to 0.35
  (9 to 12%), CRPS by 0.015 to 0.026.
- The hard decision (M0) gains less log score (+0.12 to +0.52) and no point accuracy: its RMSE is 0.008 to 0.015 worse than
  the baseline with oracle and wCUSUM tau and unchanged with BOCPD tau. As in P1, recall is only safe inside the mixture.
- theta error does not improve. M1 is 0.01 to 0.05 worse than the baseline (two of the six intervals include zero), M0
  0.04 to 0.12 worse. Section 3.9.
- The two control heads gain +0.007 to +0.044, which is 4 to 8% of M1's gain. `ctrl` and `ctrlA` agree to the third decimal.

### 3.3 What continued recall adds: (3) minus (2)

| tau_source | phase | R2each - M1 | R2lab - M1 | R2orc - M1 |
|---|---|---|---|---|
| oracle | random | +0.103 [+0.093, +0.113] | +0.000 [+0.000, +0.000] | +0.030 [+0.023, +0.036] |
| oracle | reset | +0.100 [+0.087, +0.113] | +0.000 [+0.000, +0.000] | +0.027 [+0.021, +0.032] |
| wcusum | random | +0.028 [+0.022, +0.033] | +0.000 [+0.000, +0.000] | +0.007 [+0.004, +0.009] |
| wcusum | reset | +0.032 [+0.026, +0.038] | +0.000 [+0.000, +0.000] | +0.009 [+0.006, +0.012] |
| bocpd | random | +0.027 [+0.024, +0.031] | +0.000 [+0.000, +0.000] | +0.004 [+0.003, +0.005] |
| bocpd | reset | +0.025 [+0.021, +0.028] | +0.000 [+0.000, +0.000] | +0.004 [+0.003, +0.006] |

RMSE:

| tau_source | phase | R2each - M1 | R2lab - M1 | R2orc - M1 |
|---|---|---|---|---|
| oracle | random | -0.0052 [-0.0061, -0.0042] | +0.0000 [+0.0000, +0.0000] | -0.0015 [-0.0020, -0.0011] |
| oracle | reset | -0.0057 [-0.0070, -0.0045] | +0.0000 [+0.0000, +0.0000] | -0.0020 [-0.0027, -0.0013] |
| wcusum | random | -0.0017 [-0.0022, -0.0012] | +0.0000 [+0.0000, +0.0000] | -0.0009 [-0.0012, -0.0005] |
| wcusum | reset | -0.0017 [-0.0021, -0.0013] | +0.0000 [+0.0000, +0.0000] | -0.0008 [-0.0011, -0.0005] |
| bocpd | random | -0.0011 [-0.0014, -0.0008] | +0.0000 [+0.0000, +0.0000] | -0.0003 [-0.0005, -0.0002] |
| bocpd | reset | -0.0011 [-0.0014, -0.0008] | +0.0000 [+0.0000, +0.0000] | -0.0002 [-0.0003, -0.0001] |

By detection state of the forecast (joint log score):

| tau_source | phase | subset | share of forecasts | R2each - M1 | R2lab - M1 |
|---|---|---|---|---|---|
| oracle | random | undetected | 0.071 | +1.161 [+1.023, +1.300] | +0.000 [+0.000, +0.000] |
| oracle | random | after_change | 0.929 | +0.023 [+0.018, +0.028] | +0.000 [+0.000, +0.000] |
| oracle | reset | undetected | 0.071 | +1.117 [+0.960, +1.275] | +0.000 [+0.000, +0.000] |
| oracle | reset | after_change | 0.929 | +0.023 [+0.018, +0.027] | +0.000 [+0.000, +0.000] |
| wcusum | random | undetected | 0.280 | +0.095 [+0.075, +0.114] | +0.000 [+0.000, +0.000] |
| wcusum | random | after_change | 0.322 | +0.003 [+0.001, +0.004] | +0.000 [+0.000, +0.000] |
| wcusum | random | after_false_alarm | 0.398 | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.000] |
| wcusum | reset | undetected | 0.288 | +0.110 [+0.088, +0.132] | +0.000 [+0.000, +0.000] |
| wcusum | reset | after_change | 0.318 | +0.002 [+0.001, +0.004] | +0.000 [+0.000, +0.000] |
| wcusum | reset | after_false_alarm | 0.394 | +0.001 [-0.000, +0.002] | +0.000 [+0.000, +0.000] |
| bocpd | random | undetected | 0.180 | +0.152 [+0.127, +0.176] | +0.000 [+0.000, +0.000] |
| bocpd | random | after_change | 0.458 | +0.001 [+0.001, +0.002] | +0.000 [+0.000, +0.000] |
| bocpd | random | after_false_alarm | 0.362 | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.000] |
| bocpd | reset | undetected | 0.184 | +0.136 [+0.114, +0.158] | +0.000 [+0.000, +0.000] |
| bocpd | reset | after_change | 0.447 | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.000] |
| bocpd | reset | after_false_alarm | 0.369 | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.000] |

Forecasts made before the restart, split into the change batch itself and later batches:

| tau_source | phase | subset | share of undetected forecasts | M1 - PS | R2each - M1 | R2lab - M1 | R2orc - M1 | M1 - ctrl |
|---|---|---|---|---|---|---|---|---|
| oracle | random | undetected_pos1 | 1.000 | +1.797 [+1.578, +2.015] | +1.161 [+1.023, +1.300] | +0.000 [+0.000, +0.000] | +0.301 [+0.222, +0.379] | +1.572 [+1.374, +1.771] |
| oracle | reset | undetected_pos1 | 1.000 | +1.911 [+1.689, +2.132] | +1.117 [+0.960, +1.275] | +0.000 [+0.000, +0.000] | +0.288 [+0.226, +0.350] | +1.716 [+1.505, +1.927] |
| wcusum | random | undetected_pos1 | 0.254 | +2.776 [+2.467, +3.085] | +0.235 [+0.166, +0.304] | +0.000 [+0.000, +0.000] | +0.038 [+0.017, +0.059] | +2.585 [+2.291, +2.879] |
| wcusum | random | undetected_later | 0.746 | +1.064 [+0.951, +1.176] | +0.048 [+0.035, +0.060] | +0.000 [+0.000, +0.000] | +0.019 [+0.011, +0.027] | +0.977 [+0.889, +1.065] |
| wcusum | reset | undetected_pos1 | 0.248 | +2.607 [+2.314, +2.900] | +0.285 [+0.210, +0.361] | +0.000 [+0.000, +0.000] | +0.053 [+0.026, +0.080] | +2.435 [+2.161, +2.709] |
| wcusum | reset | undetected_later | 0.752 | +0.892 [+0.794, +0.990] | +0.051 [+0.039, +0.063] | +0.000 [+0.000, +0.000] | +0.023 [+0.015, +0.030] | +0.842 [+0.745, +0.940] |
| bocpd | random | undetected_pos1 | 0.400 | +0.936 [+0.818, +1.054] | +0.269 [+0.219, +0.319] | +0.000 [+0.000, +0.000] | +0.042 [+0.027, +0.057] | +0.896 [+0.782, +1.011] |
| bocpd | random | undetected_later | 0.600 | +0.144 [+0.121, +0.167] | +0.074 [+0.056, +0.092] | +0.000 [+0.000, +0.000] | +0.013 [+0.009, +0.017] | +0.141 [+0.118, +0.164] |
| bocpd | reset | undetected_pos1 | 0.392 | +0.905 [+0.757, +1.053] | +0.243 [+0.201, +0.285] | +0.000 [+0.000, +0.000] | +0.039 [+0.019, +0.059] | +0.864 [+0.718, +1.010] |
| bocpd | reset | undetected_later | 0.608 | +0.133 [+0.118, +0.147] | +0.067 [+0.055, +0.078] | +0.000 [+0.000, +0.000] | +0.014 [+0.009, +0.018] | +0.130 [+0.115, +0.145] |

The same three tables at the strict side setting, where the label rule is able to act:

| tau_source | phase | R2each - M1 | R2lab - M1 |
|---|---|---|---|
| oracle | random | +0.094 [+0.081, +0.107] | +0.041 [+0.032, +0.050] |
| oracle | reset | +0.104 [+0.089, +0.118] | +0.037 [+0.026, +0.049] |
| wcusum | random | +0.045 [+0.036, +0.053] | +0.032 [+0.025, +0.039] |
| wcusum | reset | +0.047 [+0.039, +0.055] | +0.036 [+0.029, +0.044] |
| bocpd | random | +0.013 [+0.011, +0.015] | +0.004 [+0.002, +0.005] |
| bocpd | reset | +0.011 [+0.009, +0.014] | +0.003 [+0.002, +0.004] |

| tau_source | phase | subset | share of forecasts | R2each - M1 | R2lab - M1 |
|---|---|---|---|---|---|
| oracle | random | undetected | 0.071 | +0.840 [+0.697, +0.984] | +0.309 [+0.218, +0.400] |
| oracle | random | after_change | 0.929 | +0.037 [+0.029, +0.046] | +0.021 [+0.014, +0.028] |
| oracle | reset | undetected | 0.071 | +0.961 [+0.808, +1.115] | +0.245 [+0.165, +0.326] |
| oracle | reset | after_change | 0.929 | +0.038 [+0.029, +0.048] | +0.021 [+0.013, +0.030] |
| wcusum | random | undetected | 0.280 | +0.148 [+0.122, +0.175] | +0.106 [+0.085, +0.128] |
| wcusum | random | after_change | 0.322 | +0.005 [+0.002, +0.009] | +0.003 [+0.001, +0.005] |
| wcusum | random | after_false_alarm | 0.398 | +0.003 [+0.000, +0.005] | +0.002 [-0.000, +0.005] |
| wcusum | reset | undetected | 0.288 | +0.152 [+0.127, +0.177] | +0.117 [+0.095, +0.140] |
| wcusum | reset | after_change | 0.318 | +0.008 [+0.003, +0.012] | +0.006 [+0.002, +0.011] |
| wcusum | reset | after_false_alarm | 0.394 | +0.002 [+0.001, +0.003] | +0.001 [-0.000, +0.003] |
| bocpd | random | undetected | 0.180 | +0.067 [+0.055, +0.079] | +0.019 [+0.011, +0.026] |
| bocpd | random | after_change | 0.458 | +0.002 [+0.001, +0.002] | +0.001 [+0.000, +0.001] |
| bocpd | random | after_false_alarm | 0.362 | +0.001 [+0.001, +0.001] | +0.001 [+0.000, +0.001] |
| bocpd | reset | undetected | 0.184 | +0.057 [+0.047, +0.068] | +0.013 [+0.007, +0.019] |
| bocpd | reset | after_change | 0.447 | +0.001 [+0.001, +0.002] | +0.000 [+0.000, +0.001] |
| bocpd | reset | after_false_alarm | 0.369 | +0.001 [+0.000, +0.001] | +0.000 [+0.000, +0.000] |

| tau_source | phase | subset | share of undetected forecasts | M1 - PS | R2each - M1 | R2lab - M1 | M1 - ctrl |
|---|---|---|---|---|---|---|---|
| oracle | random | undetected_pos1 | 1.000 | +1.230 [+1.045, +1.414] | +0.840 [+0.697, +0.984] | +0.309 [+0.218, +0.400] | +1.040 [+0.870, +1.210] |
| oracle | reset | undetected_pos1 | 1.000 | +1.318 [+1.175, +1.461] | +0.961 [+0.808, +1.115] | +0.245 [+0.165, +0.326] | +1.148 [+1.007, +1.288] |
| wcusum | random | undetected_pos1 | 0.254 | +1.528 [+1.329, +1.727] | +0.225 [+0.160, +0.289] | +0.109 [+0.072, +0.145] | +1.375 [+1.190, +1.561] |
| wcusum | random | undetected_later | 0.746 | +0.325 [+0.276, +0.374] | +0.122 [+0.097, +0.148] | +0.105 [+0.081, +0.130] | +0.297 [+0.250, +0.344] |
| wcusum | reset | undetected_pos1 | 0.248 | +1.572 [+1.392, +1.752] | +0.279 [+0.208, +0.351] | +0.181 [+0.123, +0.239] | +1.428 [+1.270, +1.586] |
| wcusum | reset | undetected_later | 0.752 | +0.273 [+0.241, +0.305] | +0.109 [+0.090, +0.129] | +0.095 [+0.075, +0.115] | +0.252 [+0.222, +0.281] |
| bocpd | random | undetected_pos1 | 0.400 | +0.544 [+0.459, +0.629] | +0.121 [+0.095, +0.148] | +0.028 [+0.014, +0.043] | +0.510 [+0.427, +0.593] |
| bocpd | random | undetected_later | 0.600 | +0.064 [+0.048, +0.080] | +0.030 [+0.022, +0.037] | +0.012 [+0.007, +0.018] | +0.061 [+0.045, +0.078] |
| bocpd | reset | undetected_pos1 | 0.392 | +0.563 [+0.449, +0.677] | +0.110 [+0.082, +0.137] | +0.026 [+0.010, +0.041] | +0.526 [+0.414, +0.639] |
| bocpd | reset | undetected_later | 0.608 | +0.066 [+0.055, +0.077] | +0.024 [+0.019, +0.030] | +0.006 [+0.004, +0.009] | +0.063 [+0.052, +0.074] |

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

| tau_source | phase | M1 - ctrl | M1 - ctrlA |
|---|---|---|---|
| oracle | random | +0.495 [+0.427, +0.563] | +0.495 [+0.427, +0.563] |
| oracle | reset | +0.475 [+0.432, +0.517] | +0.474 [+0.432, +0.517] |
| wcusum | random | +0.649 [+0.590, +0.708] | +0.648 [+0.589, +0.708] |
| wcusum | reset | +0.589 [+0.532, +0.646] | +0.588 [+0.531, +0.645] |
| bocpd | random | +0.194 [+0.170, +0.218] | +0.194 [+0.169, +0.218] |
| bocpd | reset | +0.175 [+0.157, +0.193] | +0.174 [+0.156, +0.193] |

| tau_source | phase | M1 - ctrl | M1 - ctrlA |
|---|---|---|---|
| oracle | random | -0.0383 [-0.0428, -0.0339] | -0.0383 [-0.0427, -0.0339] |
| oracle | reset | -0.0346 [-0.0386, -0.0306] | -0.0345 [-0.0385, -0.0305] |
| wcusum | random | -0.0326 [-0.0378, -0.0275] | -0.0325 [-0.0377, -0.0273] |
| wcusum | reset | -0.0300 [-0.0355, -0.0246] | -0.0299 [-0.0353, -0.0244] |
| bocpd | random | -0.0308 [-0.0341, -0.0276] | -0.0307 [-0.0340, -0.0275] |
| bocpd | reset | -0.0288 [-0.0321, -0.0255] | -0.0287 [-0.0320, -0.0254] |

Against the history pool without matching. Joint log score, all forecasts:

| tau_source | phase | nomatch (hard decision) - PS | nomatch:M1 - PS | M1 - PS | M1 - nomatch:M1 | e0.45:M1 - PS | e0.45:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | +0.165 [+0.088, +0.243] | +0.533 [+0.471, +0.596] | +0.536 [+0.468, +0.604] | +0.002 [-0.011, +0.016] | +0.444 [+0.382, +0.506] | -0.089 [-0.115, -0.064] |
| oracle | reset | +0.128 [+0.061, +0.195] | +0.509 [+0.465, +0.553] | +0.505 [+0.462, +0.547] | -0.004 [-0.012, +0.004] | +0.428 [+0.392, +0.464] | -0.081 [-0.099, -0.062] |
| wcusum | random | +0.402 [+0.297, +0.507] | +0.716 [+0.648, +0.783] | +0.692 [+0.627, +0.757] | -0.023 [-0.035, -0.011] | +0.417 [+0.378, +0.455] | -0.299 [-0.342, -0.256] |
| wcusum | reset | +0.424 [+0.349, +0.499] | +0.660 [+0.600, +0.721] | +0.624 [+0.566, +0.683] | -0.036 [-0.049, -0.024] | +0.387 [+0.350, +0.423] | -0.274 [-0.316, -0.232] |
| bocpd | random | +0.149 [+0.122, +0.175] | +0.235 [+0.208, +0.261] | +0.202 [+0.177, +0.228] | -0.032 [-0.042, -0.023] | +0.163 [+0.141, +0.186] | -0.071 [-0.085, -0.057] |
| bocpd | reset | +0.136 [+0.114, +0.158] | +0.218 [+0.197, +0.239] | +0.182 [+0.163, +0.201] | -0.036 [-0.044, -0.027] | +0.150 [+0.133, +0.167] | -0.068 [-0.080, -0.056] |

RMSE:

| tau_source | phase | nomatch (hard decision) - PS | nomatch:M1 - PS | M1 - PS | M1 - nomatch:M1 | e0.45:M1 - PS | e0.45:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | +0.0727 [+0.0632, +0.0822] | -0.0125 [-0.0169, -0.0081] | -0.0411 [-0.0454, -0.0367] | -0.0285 [-0.0323, -0.0247] | -0.0428 [-0.0472, -0.0384] | -0.0303 [-0.0345, -0.0261] |
| oracle | reset | +0.0728 [+0.0631, +0.0825] | -0.0139 [-0.0185, -0.0093] | -0.0365 [-0.0405, -0.0324] | -0.0226 [-0.0254, -0.0198] | -0.0416 [-0.0455, -0.0377] | -0.0277 [-0.0313, -0.0242] |
| wcusum | random | +0.0625 [+0.0527, +0.0723] | -0.0092 [-0.0150, -0.0034] | -0.0345 [-0.0399, -0.0292] | -0.0253 [-0.0290, -0.0217] | -0.0316 [-0.0352, -0.0281] | -0.0224 [-0.0268, -0.0181] |
| wcusum | reset | +0.0519 [+0.0424, +0.0615] | -0.0120 [-0.0176, -0.0063] | -0.0316 [-0.0372, -0.0261] | -0.0196 [-0.0225, -0.0168] | -0.0285 [-0.0321, -0.0249] | -0.0166 [-0.0202, -0.0129] |
| bocpd | random | +0.0622 [+0.0543, +0.0701] | -0.0009 [-0.0051, +0.0032] | -0.0317 [-0.0349, -0.0284] | -0.0307 [-0.0342, -0.0273] | -0.0349 [-0.0377, -0.0320] | -0.0339 [-0.0378, -0.0301] |
| bocpd | reset | +0.0594 [+0.0511, +0.0678] | -0.0001 [-0.0046, +0.0043] | -0.0293 [-0.0328, -0.0259] | -0.0292 [-0.0321, -0.0264] | -0.0339 [-0.0370, -0.0309] | -0.0338 [-0.0374, -0.0302] |

CRPS:

| tau_source | phase | nomatch (hard decision) - PS | nomatch:M1 - PS | M1 - PS | M1 - nomatch:M1 | e0.45:M1 - PS | e0.45:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | +0.0347 [+0.0290, +0.0404] | -0.0123 [-0.0153, -0.0092] | -0.0256 [-0.0287, -0.0225] | -0.0134 [-0.0153, -0.0114] | -0.0249 [-0.0279, -0.0219] | -0.0127 [-0.0149, -0.0105] |
| oracle | reset | +0.0360 [+0.0300, +0.0420] | -0.0120 [-0.0145, -0.0095] | -0.0224 [-0.0246, -0.0202] | -0.0104 [-0.0118, -0.0089] | -0.0238 [-0.0259, -0.0216] | -0.0117 [-0.0135, -0.0100] |
| wcusum | random | +0.0267 [+0.0204, +0.0330] | -0.0144 [-0.0181, -0.0106] | -0.0258 [-0.0292, -0.0223] | -0.0114 [-0.0134, -0.0094] | -0.0202 [-0.0225, -0.0180] | -0.0059 [-0.0085, -0.0033] |
| wcusum | reset | +0.0207 [+0.0152, +0.0262] | -0.0148 [-0.0180, -0.0117] | -0.0235 [-0.0266, -0.0203] | -0.0086 [-0.0100, -0.0072] | -0.0182 [-0.0204, -0.0160] | -0.0034 [-0.0052, -0.0015] |
| bocpd | random | +0.0286 [+0.0241, +0.0331] | -0.0042 [-0.0062, -0.0022] | -0.0164 [-0.0182, -0.0147] | -0.0122 [-0.0142, -0.0103] | -0.0168 [-0.0185, -0.0151] | -0.0126 [-0.0146, -0.0106] |
| bocpd | reset | +0.0270 [+0.0226, +0.0314] | -0.0037 [-0.0058, -0.0015] | -0.0149 [-0.0169, -0.0130] | -0.0112 [-0.0127, -0.0098] | -0.0160 [-0.0178, -0.0141] | -0.0123 [-0.0141, -0.0105] |

theta error:

| tau_source | phase | nomatch (hard decision) - PS | nomatch:M1 - PS | M1 - PS | M1 - nomatch:M1 | e0.45:M1 - PS | e0.45:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | +0.2417 [+0.1762, +0.3073] | +0.0608 [+0.0302, +0.0914] | +0.0088 [-0.0141, +0.0316] | -0.0520 [-0.0629, -0.0411] | -0.0084 [-0.0277, +0.0108] | -0.0692 [-0.0857, -0.0527] |
| oracle | reset | +0.2993 [+0.2285, +0.3701] | +0.0810 [+0.0567, +0.1053] | +0.0237 [+0.0075, +0.0400] | -0.0573 [-0.0726, -0.0420] | -0.0003 [-0.0149, +0.0143] | -0.0813 [-0.0986, -0.0639] |
| wcusum | random | +0.2356 [+0.1845, +0.2867] | +0.1006 [+0.0754, +0.1258] | +0.0516 [+0.0294, +0.0738] | -0.0490 [-0.0595, -0.0385] | +0.0005 [-0.0117, +0.0128] | -0.1001 [-0.1194, -0.0808] |
| wcusum | reset | +0.1981 [+0.1469, +0.2492] | +0.0856 [+0.0595, +0.1118] | +0.0428 [+0.0220, +0.0636] | -0.0428 [-0.0547, -0.0310] | +0.0072 [-0.0061, +0.0205] | -0.0784 [-0.0951, -0.0617] |
| bocpd | random | +0.1411 [+0.0935, +0.1888] | +0.0501 [+0.0284, +0.0718] | +0.0119 [-0.0021, +0.0259] | -0.0382 [-0.0485, -0.0280] | -0.0013 [-0.0113, +0.0087] | -0.0514 [-0.0662, -0.0366] |
| bocpd | reset | +0.1554 [+0.1028, +0.2079] | +0.0583 [+0.0359, +0.0806] | +0.0227 [+0.0058, +0.0396] | -0.0356 [-0.0455, -0.0257] | +0.0042 [-0.0054, +0.0139] | -0.0540 [-0.0688, -0.0393] |

By subset, joint log score then RMSE:

| tau_source | phase | cmp | revisit | first | firstk | late_revisit | late_first |
|---|---|---|---|---|---|---|---|
| oracle | random | nomatch:M1 - PS | +0.549 [+0.482, +0.617] | +0.420 [+0.309, +0.531] | +0.432 [+0.366, +0.498] | +0.356 [+0.286, +0.426] | +0.297 [+0.173, +0.421] |
| oracle | random | M1 - PS | +0.550 [+0.477, +0.623] | +0.435 [+0.322, +0.548] | +0.476 [+0.407, +0.544] | +0.395 [+0.322, +0.469] | +0.334 [+0.206, +0.462] |
| oracle | random | M1 - nomatch:M1 | +0.000 [-0.014, +0.015] | +0.015 [-0.011, +0.041] | +0.044 [+0.034, +0.054] | +0.040 [+0.030, +0.049] | +0.037 [-0.017, +0.091] |
| oracle | random | e0.45:M1 - PS | +0.483 [+0.415, +0.551] | +0.173 [+0.131, +0.215] | +0.428 [+0.364, +0.492] | +0.352 [+0.282, +0.423] | +0.097 [+0.057, +0.137] |
| oracle | random | e0.45:M1 - nomatch:M1 | -0.066 [-0.089, -0.043] | -0.247 [-0.345, -0.150] | -0.004 [-0.021, +0.013] | -0.004 [-0.029, +0.022] | -0.200 [-0.315, -0.085] |
| oracle | reset | nomatch:M1 - PS | +0.528 [+0.483, +0.574] | +0.377 [+0.260, +0.495] | +0.394 [+0.352, +0.436] | +0.334 [+0.294, +0.374] | +0.250 [+0.131, +0.368] |
| oracle | reset | M1 - PS | +0.523 [+0.478, +0.568] | +0.384 [+0.276, +0.492] | +0.432 [+0.389, +0.475] | +0.365 [+0.323, +0.408] | +0.265 [+0.142, +0.388] |
| oracle | reset | M1 - nomatch:M1 | -0.005 [-0.015, +0.004] | +0.006 [-0.019, +0.032] | +0.038 [+0.032, +0.044] | +0.031 [+0.018, +0.045] | +0.015 [-0.011, +0.042] |
| oracle | reset | e0.45:M1 - PS | +0.463 [+0.422, +0.504] | +0.183 [+0.129, +0.237] | +0.403 [+0.364, +0.441] | +0.334 [+0.298, +0.370] | +0.080 [+0.030, +0.129] |
| oracle | reset | e0.45:M1 - nomatch:M1 | -0.065 [-0.081, -0.050] | -0.194 [-0.286, -0.102] | +0.009 [-0.003, +0.020] | +0.000 [-0.020, +0.020] | -0.170 [-0.281, -0.059] |
| wcusum | random | nomatch:M1 - PS | +0.746 [+0.675, +0.818] | +0.500 [+0.418, +0.581] | +0.637 [+0.569, +0.706] | +0.338 [+0.280, +0.395] | +0.247 [+0.150, +0.343] |
| wcusum | random | M1 - PS | +0.720 [+0.651, +0.789] | +0.500 [+0.417, +0.583] | +0.643 [+0.574, +0.711] | +0.376 [+0.314, +0.439] | +0.259 [+0.164, +0.355] |
| wcusum | random | M1 - nomatch:M1 | -0.027 [-0.040, -0.013] | +0.001 [-0.013, +0.014] | +0.006 [-0.004, +0.015] | +0.039 [+0.028, +0.049] | +0.013 [+0.004, +0.022] |
| wcusum | random | e0.45:M1 - PS | +0.448 [+0.405, +0.492] | +0.194 [+0.160, +0.228] | +0.354 [+0.313, +0.396] | +0.315 [+0.271, +0.360] | +0.147 [+0.095, +0.200] |
| wcusum | random | e0.45:M1 - nomatch:M1 | -0.298 [-0.343, -0.253] | -0.306 [-0.377, -0.235] | -0.283 [-0.329, -0.237] | -0.022 [-0.047, +0.002] | -0.099 [-0.168, -0.031] |
| wcusum | reset | nomatch:M1 - PS | +0.681 [+0.614, +0.748] | +0.524 [+0.417, +0.630] | +0.571 [+0.515, +0.626] | +0.322 [+0.260, +0.384] | +0.228 [+0.132, +0.323] |
| wcusum | reset | M1 - PS | +0.640 [+0.576, +0.705] | +0.516 [+0.407, +0.624] | +0.568 [+0.512, +0.623] | +0.345 [+0.281, +0.409] | +0.231 [+0.136, +0.325] |
| wcusum | reset | M1 - nomatch:M1 | -0.041 [-0.055, -0.026] | -0.008 [-0.026, +0.010] | -0.003 [-0.011, +0.005] | +0.024 [+0.018, +0.030] | +0.003 [-0.002, +0.007] |
| wcusum | reset | e0.45:M1 - PS | +0.414 [+0.376, +0.453] | +0.196 [+0.128, +0.264] | +0.314 [+0.283, +0.346] | +0.292 [+0.234, +0.350] | +0.120 [+0.072, +0.169] |
| wcusum | reset | e0.45:M1 - nomatch:M1 | -0.267 [-0.312, -0.221] | -0.328 [-0.410, -0.246] | -0.256 [-0.301, -0.212] | -0.030 [-0.048, -0.012] | -0.107 [-0.172, -0.042] |
| bocpd | random | nomatch:M1 - PS | +0.249 [+0.220, +0.279] | +0.137 [+0.113, +0.161] | +0.163 [+0.139, +0.187] | +0.086 [+0.062, +0.111] | +0.041 [+0.011, +0.071] |
| bocpd | random | M1 - PS | +0.213 [+0.185, +0.242] | +0.128 [+0.103, +0.153] | +0.177 [+0.152, +0.201] | +0.104 [+0.079, +0.129] | +0.046 [+0.015, +0.077] |
| bocpd | random | M1 - nomatch:M1 | -0.036 [-0.046, -0.026] | -0.009 [-0.017, -0.000] | +0.014 [+0.010, +0.017] | +0.017 [+0.015, +0.020] | +0.006 [+0.004, +0.008] |
| bocpd | random | e0.45:M1 - PS | +0.178 [+0.151, +0.204] | +0.066 [+0.048, +0.084] | +0.158 [+0.136, +0.180] | +0.103 [+0.079, +0.128] | +0.038 [+0.009, +0.067] |
| bocpd | random | e0.45:M1 - nomatch:M1 | -0.071 [-0.086, -0.057] | -0.071 [-0.089, -0.053] | -0.005 [-0.012, +0.002] | +0.017 [+0.012, +0.021] | -0.003 [-0.019, +0.014] |
| bocpd | reset | nomatch:M1 - PS | +0.232 [+0.208, +0.255] | +0.120 [+0.085, +0.155] | +0.146 [+0.127, +0.165] | +0.071 [+0.052, +0.090] | +0.034 [+0.006, +0.061] |
| bocpd | reset | M1 - PS | +0.191 [+0.170, +0.212] | +0.119 [+0.087, +0.151] | +0.158 [+0.138, +0.177] | +0.088 [+0.068, +0.108] | +0.041 [+0.014, +0.068] |
| bocpd | reset | M1 - nomatch:M1 | -0.040 [-0.051, -0.030] | -0.001 [-0.007, +0.005] | +0.012 [+0.009, +0.015] | +0.017 [+0.015, +0.019] | +0.008 [+0.003, +0.012] |
| bocpd | reset | e0.45:M1 - PS | +0.160 [+0.141, +0.179] | +0.078 [+0.052, +0.104] | +0.145 [+0.127, +0.163] | +0.087 [+0.068, +0.107] | +0.037 [+0.013, +0.061] |
| bocpd | reset | e0.45:M1 - nomatch:M1 | -0.071 [-0.085, -0.057] | -0.042 [-0.059, -0.025] | -0.001 [-0.007, +0.005] | +0.016 [+0.011, +0.021] | +0.003 [-0.004, +0.010] |

| tau_source | phase | cmp | revisit | first | firstk | late_revisit | late_first |
|---|---|---|---|---|---|---|---|
| oracle | random | nomatch:M1 - PS | -0.0131 [-0.0179, -0.0084] | -0.0083 [-0.0178, +0.0011] | +0.0036 [-0.0020, +0.0092] | -0.0348 [-0.0401, -0.0295] | -0.0286 [-0.0388, -0.0184] |
| oracle | random | M1 - PS | -0.0436 [-0.0484, -0.0387] | -0.0235 [-0.0324, -0.0145] | -0.0378 [-0.0431, -0.0325] | -0.0515 [-0.0574, -0.0456] | -0.0363 [-0.0472, -0.0255] |
| oracle | random | M1 - nomatch:M1 | -0.0305 [-0.0345, -0.0264] | -0.0152 [-0.0198, -0.0105] | -0.0414 [-0.0466, -0.0362] | -0.0167 [-0.0208, -0.0127] | -0.0078 [-0.0154, -0.0001] |
| oracle | random | e0.45:M1 - PS | -0.0467 [-0.0515, -0.0419] | -0.0161 [-0.0227, -0.0095] | -0.0439 [-0.0487, -0.0390] | -0.0517 [-0.0582, -0.0452] | -0.0177 [-0.0278, -0.0077] |
| oracle | random | e0.45:M1 - nomatch:M1 | -0.0336 [-0.0379, -0.0292] | -0.0078 [-0.0160, +0.0004] | -0.0475 [-0.0527, -0.0422] | -0.0169 [-0.0220, -0.0118] | +0.0108 [-0.0000, +0.0217] |
| oracle | reset | nomatch:M1 - PS | -0.0154 [-0.0205, -0.0104] | -0.0031 [-0.0102, +0.0040] | +0.0015 [-0.0048, +0.0077] | -0.0362 [-0.0412, -0.0313] | -0.0216 [-0.0323, -0.0110] |
| oracle | reset | M1 - PS | -0.0396 [-0.0438, -0.0353] | -0.0151 [-0.0230, -0.0072] | -0.0331 [-0.0387, -0.0275] | -0.0474 [-0.0523, -0.0425] | -0.0275 [-0.0391, -0.0159] |
| oracle | reset | M1 - nomatch:M1 | -0.0241 [-0.0275, -0.0208] | -0.0120 [-0.0164, -0.0077] | -0.0346 [-0.0386, -0.0305] | -0.0112 [-0.0152, -0.0072] | -0.0059 [-0.0135, +0.0018] |
| oracle | reset | e0.45:M1 - PS | -0.0456 [-0.0499, -0.0414] | -0.0136 [-0.0196, -0.0075] | -0.0431 [-0.0478, -0.0383] | -0.0506 [-0.0547, -0.0464] | -0.0129 [-0.0211, -0.0046] |
| oracle | reset | e0.45:M1 - nomatch:M1 | -0.0302 [-0.0343, -0.0261] | -0.0105 [-0.0170, -0.0040] | -0.0446 [-0.0491, -0.0400] | -0.0143 [-0.0193, -0.0093] | +0.0087 [-0.0027, +0.0202] |
| wcusum | random | nomatch:M1 - PS | -0.0108 [-0.0168, -0.0049] | +0.0021 [-0.0059, +0.0102] | -0.0136 [-0.0207, -0.0065] | +0.0061 [-0.0002, +0.0125] | +0.0071 [-0.0011, +0.0153] |
| wcusum | random | M1 - PS | -0.0379 [-0.0434, -0.0323] | -0.0114 [-0.0193, -0.0035] | -0.0411 [-0.0479, -0.0343] | -0.0252 [-0.0312, -0.0192] | -0.0057 [-0.0136, +0.0021] |
| wcusum | random | M1 - nomatch:M1 | -0.0270 [-0.0311, -0.0229] | -0.0135 [-0.0160, -0.0111] | -0.0275 [-0.0318, -0.0232] | -0.0314 [-0.0355, -0.0273] | -0.0128 [-0.0159, -0.0098] |
| wcusum | random | e0.45:M1 - PS | -0.0344 [-0.0383, -0.0306] | -0.0119 [-0.0161, -0.0077] | -0.0329 [-0.0371, -0.0286] | -0.0330 [-0.0377, -0.0283] | -0.0138 [-0.0199, -0.0078] |
| wcusum | random | e0.45:M1 - nomatch:M1 | -0.0236 [-0.0280, -0.0191] | -0.0140 [-0.0203, -0.0078] | -0.0192 [-0.0248, -0.0137] | -0.0392 [-0.0435, -0.0348] | -0.0209 [-0.0277, -0.0142] |
| wcusum | reset | nomatch:M1 - PS | -0.0137 [-0.0196, -0.0078] | -0.0001 [-0.0094, +0.0092] | -0.0166 [-0.0233, -0.0099] | +0.0015 [-0.0058, +0.0088] | +0.0031 [-0.0096, +0.0157] |
| wcusum | reset | M1 - PS | -0.0343 [-0.0401, -0.0285] | -0.0130 [-0.0219, -0.0042] | -0.0375 [-0.0444, -0.0306] | -0.0243 [-0.0309, -0.0176] | -0.0073 [-0.0184, +0.0037] |
| wcusum | reset | M1 - nomatch:M1 | -0.0206 [-0.0238, -0.0175] | -0.0129 [-0.0163, -0.0096] | -0.0209 [-0.0240, -0.0178] | -0.0258 [-0.0301, -0.0215] | -0.0104 [-0.0144, -0.0065] |
| wcusum | reset | e0.45:M1 - PS | -0.0311 [-0.0350, -0.0272] | -0.0106 [-0.0152, -0.0059] | -0.0292 [-0.0332, -0.0251] | -0.0308 [-0.0361, -0.0254] | -0.0118 [-0.0177, -0.0058] |
| wcusum | reset | e0.45:M1 - nomatch:M1 | -0.0174 [-0.0211, -0.0137] | -0.0105 [-0.0184, -0.0025] | -0.0126 [-0.0170, -0.0082] | -0.0323 [-0.0372, -0.0273] | -0.0148 [-0.0246, -0.0050] |
| bocpd | random | nomatch:M1 - PS | -0.0022 [-0.0067, +0.0022] | +0.0081 [+0.0014, +0.0148] | -0.0014 [-0.0071, +0.0044] | +0.0062 [+0.0021, +0.0103] | +0.0120 [+0.0049, +0.0192] |
| bocpd | random | M1 - PS | -0.0353 [-0.0389, -0.0317] | -0.0067 [-0.0129, -0.0006] | -0.0413 [-0.0456, -0.0370] | -0.0225 [-0.0263, -0.0187] | +0.0024 [-0.0045, +0.0093] |
| bocpd | random | M1 - nomatch:M1 | -0.0331 [-0.0369, -0.0292] | -0.0148 [-0.0179, -0.0117] | -0.0399 [-0.0441, -0.0358] | -0.0287 [-0.0328, -0.0246] | -0.0096 [-0.0125, -0.0067] |
| bocpd | random | e0.45:M1 - PS | -0.0383 [-0.0416, -0.0351] | -0.0110 [-0.0146, -0.0074] | -0.0444 [-0.0482, -0.0407] | -0.0281 [-0.0317, -0.0244] | -0.0077 [-0.0125, -0.0028] |
| bocpd | random | e0.45:M1 - nomatch:M1 | -0.0361 [-0.0403, -0.0319] | -0.0191 [-0.0245, -0.0136] | -0.0431 [-0.0480, -0.0382] | -0.0342 [-0.0387, -0.0298] | -0.0197 [-0.0249, -0.0144] |
| bocpd | reset | nomatch:M1 - PS | -0.0019 [-0.0067, +0.0028] | +0.0122 [+0.0047, +0.0197] | -0.0004 [-0.0062, +0.0055] | +0.0073 [+0.0027, +0.0120] | +0.0086 [+0.0027, +0.0144] |
| bocpd | reset | M1 - PS | -0.0330 [-0.0369, -0.0291] | -0.0040 [-0.0099, +0.0020] | -0.0378 [-0.0423, -0.0333] | -0.0201 [-0.0241, -0.0161] | -0.0017 [-0.0064, +0.0030] |
| bocpd | reset | M1 - nomatch:M1 | -0.0311 [-0.0341, -0.0280] | -0.0162 [-0.0192, -0.0132] | -0.0374 [-0.0409, -0.0340] | -0.0274 [-0.0307, -0.0241] | -0.0103 [-0.0127, -0.0078] |
| bocpd | reset | e0.45:M1 - PS | -0.0369 [-0.0404, -0.0334] | -0.0131 [-0.0165, -0.0096] | -0.0437 [-0.0473, -0.0400] | -0.0260 [-0.0297, -0.0223] | -0.0077 [-0.0117, -0.0037] |
| bocpd | reset | e0.45:M1 - nomatch:M1 | -0.0350 [-0.0388, -0.0312] | -0.0253 [-0.0310, -0.0196] | -0.0433 [-0.0478, -0.0388] | -0.0334 [-0.0374, -0.0293] | -0.0162 [-0.0209, -0.0116] |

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

| tau_source | phase | cmp | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|
| oracle | random | nomatch:M1 - PS | +2.298 [+2.093, +2.503] | +0.399 [+0.333, +0.465] |  |
| oracle | random | M1 - PS | +1.797 [+1.578, +2.015] | +0.440 [+0.372, +0.508] |  |
| oracle | random | M1 - nomatch:M1 | -0.501 [-0.651, -0.351] | +0.041 [+0.032, +0.049] |  |
| oracle | random | e0.45:M1 - PS | +1.230 [+1.045, +1.414] | +0.385 [+0.322, +0.448] |  |
| oracle | random | e0.45:M1 - nomatch:M1 | -1.068 [-1.276, -0.860] | -0.015 [-0.035, +0.005] |  |
| oracle | reset | nomatch:M1 - PS | +2.419 [+2.137, +2.701] | +0.363 [+0.325, +0.402] |  |
| oracle | reset | M1 - PS | +1.911 [+1.689, +2.132] | +0.398 [+0.358, +0.438] |  |
| oracle | reset | M1 - nomatch:M1 | -0.508 [-0.633, -0.383] | +0.034 [+0.028, +0.041] |  |
| oracle | reset | e0.45:M1 - PS | +1.318 [+1.175, +1.461] | +0.360 [+0.326, +0.395] |  |
| oracle | reset | e0.45:M1 - nomatch:M1 | -1.101 [-1.276, -0.926] | -0.003 [-0.017, +0.012] |  |
| wcusum | random | nomatch:M1 - PS | +1.673 [+1.501, +1.844] | +0.343 [+0.275, +0.412] | +0.357 [+0.290, +0.424] |
| wcusum | random | M1 - PS | +1.501 [+1.354, +1.647] | +0.377 [+0.306, +0.448] | +0.392 [+0.321, +0.463] |
| wcusum | random | M1 - nomatch:M1 | -0.172 [-0.214, -0.130] | +0.034 [+0.026, +0.042] | +0.035 [+0.027, +0.043] |
| wcusum | random | e0.45:M1 - PS | +0.631 [+0.563, +0.699] | +0.327 [+0.266, +0.387] | +0.346 [+0.290, +0.401] |
| wcusum | random | e0.45:M1 - nomatch:M1 | -1.042 [-1.184, -0.900] | -0.017 [-0.035, +0.002] | -0.011 [-0.036, +0.014] |
| wcusum | reset | nomatch:M1 - PS | +1.507 [+1.349, +1.666] | +0.304 [+0.257, +0.350] | +0.337 [+0.269, +0.405] |
| wcusum | reset | M1 - PS | +1.319 [+1.185, +1.453] | +0.325 [+0.277, +0.373] | +0.365 [+0.293, +0.436] |
| wcusum | reset | M1 - nomatch:M1 | -0.189 [-0.234, -0.143] | +0.021 [+0.017, +0.025] | +0.028 [+0.021, +0.034] |
| wcusum | reset | e0.45:M1 - PS | +0.594 [+0.547, +0.640] | +0.279 [+0.233, +0.324] | +0.323 [+0.258, +0.388] |
| wcusum | reset | e0.45:M1 - nomatch:M1 | -0.914 [-1.064, -0.764] | -0.025 [-0.043, -0.007] | -0.014 [-0.033, +0.006] |
| bocpd | random | nomatch:M1 - PS | +0.756 [+0.657, +0.854] | +0.108 [+0.087, +0.128] | +0.150 [+0.116, +0.183] |
| bocpd | random | M1 - PS | +0.463 [+0.402, +0.524] | +0.129 [+0.109, +0.150] | +0.174 [+0.140, +0.208] |
| bocpd | random | M1 - nomatch:M1 | -0.293 [-0.348, -0.238] | +0.022 [+0.019, +0.024] | +0.025 [+0.021, +0.028] |
| bocpd | random | e0.45:M1 - PS | +0.257 [+0.215, +0.300] | +0.126 [+0.107, +0.146] | +0.169 [+0.135, +0.203] |
| bocpd | random | e0.45:M1 - nomatch:M1 | -0.498 [-0.581, -0.416] | +0.019 [+0.014, +0.024] | +0.020 [+0.011, +0.028] |
| bocpd | reset | nomatch:M1 - PS | +0.742 [+0.631, +0.853] | +0.082 [+0.071, +0.092] | +0.135 [+0.102, +0.167] |
| bocpd | reset | M1 - PS | +0.438 [+0.369, +0.507] | +0.103 [+0.092, +0.113] | +0.157 [+0.124, +0.191] |
| bocpd | reset | M1 - nomatch:M1 | -0.304 [-0.364, -0.244] | +0.021 [+0.019, +0.023] | +0.023 [+0.020, +0.025] |
| bocpd | reset | e0.45:M1 - PS | +0.262 [+0.209, +0.315] | +0.104 [+0.093, +0.114] | +0.153 [+0.120, +0.186] |
| bocpd | reset | e0.45:M1 - nomatch:M1 | -0.480 [-0.558, -0.402] | +0.022 [+0.019, +0.026] | +0.019 [+0.010, +0.028] |

RMSE by detection state:

| tau_source | phase | cmp | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|
| oracle | random | nomatch:M1 - PS | -0.0244 [-0.0302, -0.0187] | -0.0116 [-0.0162, -0.0070] |  |
| oracle | random | M1 - PS | -0.0185 [-0.0246, -0.0125] | -0.0428 [-0.0473, -0.0382] |  |
| oracle | random | M1 - nomatch:M1 | +0.0059 [+0.0021, +0.0096] | -0.0312 [-0.0352, -0.0271] |  |
| oracle | random | e0.45:M1 - PS | -0.0104 [-0.0160, -0.0047] | -0.0453 [-0.0502, -0.0405] |  |
| oracle | random | e0.45:M1 - nomatch:M1 | +0.0141 [+0.0100, +0.0181] | -0.0337 [-0.0381, -0.0293] |  |
| oracle | reset | nomatch:M1 - PS | -0.0309 [-0.0360, -0.0258] | -0.0126 [-0.0174, -0.0077] |  |
| oracle | reset | M1 - PS | -0.0228 [-0.0281, -0.0174] | -0.0375 [-0.0418, -0.0332] |  |
| oracle | reset | M1 - nomatch:M1 | +0.0081 [+0.0038, +0.0124] | -0.0249 [-0.0280, -0.0219] |  |
| oracle | reset | e0.45:M1 - PS | -0.0136 [-0.0186, -0.0086] | -0.0437 [-0.0478, -0.0397] |  |
| oracle | reset | e0.45:M1 - nomatch:M1 | +0.0173 [+0.0128, +0.0217] | -0.0312 [-0.0349, -0.0274] |  |
| wcusum | random | nomatch:M1 - PS | -0.0781 [-0.0867, -0.0694] | +0.0175 [+0.0090, +0.0260] | +0.0170 [+0.0099, +0.0241] |
| wcusum | random | M1 - PS | -0.0792 [-0.0855, -0.0730] | -0.0166 [-0.0240, -0.0093] | -0.0182 [-0.0252, -0.0111] |
| wcusum | random | M1 - nomatch:M1 | -0.0012 [-0.0057, +0.0033] | -0.0341 [-0.0391, -0.0291] | -0.0352 [-0.0397, -0.0307] |
| wcusum | random | e0.45:M1 - PS | -0.0321 [-0.0370, -0.0271] | -0.0300 [-0.0355, -0.0244] | -0.0331 [-0.0383, -0.0279] |
| wcusum | random | e0.45:M1 - nomatch:M1 | +0.0460 [+0.0370, +0.0550] | -0.0474 [-0.0533, -0.0416] | -0.0501 [-0.0551, -0.0451] |
| wcusum | reset | nomatch:M1 - PS | -0.0727 [-0.0807, -0.0648] | +0.0106 [+0.0030, +0.0182] | +0.0148 [+0.0066, +0.0231] |
| wcusum | reset | M1 - PS | -0.0681 [-0.0756, -0.0606] | -0.0163 [-0.0241, -0.0085] | -0.0168 [-0.0243, -0.0092] |
| wcusum | reset | M1 - nomatch:M1 | +0.0047 [+0.0017, +0.0076] | -0.0269 [-0.0310, -0.0229] | -0.0316 [-0.0361, -0.0271] |
| wcusum | reset | e0.45:M1 - PS | -0.0287 [-0.0343, -0.0231] | -0.0269 [-0.0329, -0.0208] | -0.0293 [-0.0352, -0.0234] |
| wcusum | reset | e0.45:M1 - nomatch:M1 | +0.0440 [+0.0366, +0.0515] | -0.0375 [-0.0425, -0.0324] | -0.0441 [-0.0502, -0.0380] |
| bocpd | random | nomatch:M1 - PS | -0.0477 [-0.0539, -0.0415] | +0.0103 [+0.0056, +0.0151] | +0.0067 [+0.0008, +0.0126] |
| bocpd | random | M1 - PS | -0.0382 [-0.0428, -0.0336] | -0.0264 [-0.0301, -0.0226] | -0.0362 [-0.0415, -0.0310] |
| bocpd | random | M1 - nomatch:M1 | +0.0095 [+0.0057, +0.0132] | -0.0367 [-0.0401, -0.0333] | -0.0429 [-0.0486, -0.0372] |
| bocpd | random | e0.45:M1 - PS | -0.0170 [-0.0202, -0.0137] | -0.0342 [-0.0377, -0.0307] | -0.0452 [-0.0502, -0.0402] |
| bocpd | random | e0.45:M1 - nomatch:M1 | +0.0307 [+0.0249, +0.0365] | -0.0446 [-0.0486, -0.0405] | -0.0519 [-0.0583, -0.0454] |
| bocpd | reset | nomatch:M1 - PS | -0.0461 [-0.0514, -0.0407] | +0.0123 [+0.0081, +0.0164] | +0.0071 [-0.0003, +0.0144] |
| bocpd | reset | M1 - PS | -0.0365 [-0.0412, -0.0318] | -0.0240 [-0.0278, -0.0202] | -0.0327 [-0.0388, -0.0267] |
| bocpd | reset | M1 - nomatch:M1 | +0.0096 [+0.0074, +0.0118] | -0.0363 [-0.0392, -0.0333] | -0.0398 [-0.0442, -0.0354] |
| bocpd | reset | e0.45:M1 - PS | -0.0186 [-0.0223, -0.0148] | -0.0341 [-0.0376, -0.0305] | -0.0416 [-0.0471, -0.0361] |
| bocpd | reset | e0.45:M1 - nomatch:M1 | +0.0275 [+0.0235, +0.0315] | -0.0463 [-0.0500, -0.0427] | -0.0487 [-0.0546, -0.0428] |

### 3.5 Where the differences sit: revisits, first visits, early and late forecasts

| tau_source | phase | cmp | revisit | first | firstk | late_revisit | late_first |
|---|---|---|---|---|---|---|---|
| oracle | random | M1 - PS | +0.550 [+0.477, +0.623] | +0.435 [+0.322, +0.548] | +0.476 [+0.407, +0.544] | +0.395 [+0.322, +0.469] | +0.334 [+0.206, +0.462] |
| oracle | random | R2each - M1 | +0.107 [+0.094, +0.119] | +0.079 [+0.052, +0.107] | +0.006 [+0.005, +0.008] | +0.047 [+0.036, +0.057] | +0.049 [+0.019, +0.079] |
| oracle | random | ctrl - PS | +0.044 [+0.032, +0.056] | +0.020 [+0.012, +0.029] | +0.028 [+0.020, +0.036] | +0.029 [+0.016, +0.042] | +0.013 [+0.005, +0.021] |
| oracle | random | M1 - ctrl | +0.506 [+0.433, +0.579] | +0.415 [+0.303, +0.526] | +0.448 [+0.379, +0.517] | +0.366 [+0.293, +0.440] | +0.321 [+0.193, +0.448] |
| oracle | reset | M1 - PS | +0.523 [+0.478, +0.568] | +0.384 [+0.276, +0.492] | +0.432 [+0.389, +0.475] | +0.365 [+0.323, +0.408] | +0.265 [+0.142, +0.388] |
| oracle | reset | R2each - M1 | +0.106 [+0.093, +0.120] | +0.056 [+0.039, +0.072] | +0.006 [+0.004, +0.007] | +0.050 [+0.039, +0.060] | +0.022 [+0.007, +0.036] |
| oracle | reset | ctrl - PS | +0.030 [+0.025, +0.035] | +0.032 [+0.018, +0.045] | +0.019 [+0.012, +0.026] | +0.016 [+0.012, +0.020] | +0.011 [+0.007, +0.016] |
| oracle | reset | M1 - ctrl | +0.493 [+0.448, +0.538] | +0.352 [+0.247, +0.457] | +0.413 [+0.369, +0.456] | +0.349 [+0.307, +0.390] | +0.254 [+0.132, +0.376] |
| wcusum | random | M1 - PS | +0.720 [+0.651, +0.789] | +0.500 [+0.417, +0.583] | +0.643 [+0.574, +0.711] | +0.376 [+0.314, +0.439] | +0.259 [+0.164, +0.355] |
| wcusum | random | R2each - M1 | +0.030 [+0.024, +0.036] | +0.015 [+0.007, +0.023] | +0.014 [+0.011, +0.018] | +0.010 [+0.006, +0.013] | +0.005 [+0.001, +0.009] |
| wcusum | random | ctrl - PS | +0.041 [+0.032, +0.050] | +0.057 [+0.011, +0.103] | +0.042 [+0.028, +0.056] | +0.016 [+0.011, +0.020] | +0.019 [+0.006, +0.033] |
| wcusum | random | M1 - ctrl | +0.678 [+0.613, +0.744] | +0.443 [+0.381, +0.506] | +0.601 [+0.540, +0.662] | +0.361 [+0.298, +0.423] | +0.240 [+0.147, +0.334] |
| wcusum | reset | M1 - PS | +0.640 [+0.576, +0.705] | +0.516 [+0.407, +0.624] | +0.568 [+0.512, +0.623] | +0.345 [+0.281, +0.409] | +0.231 [+0.136, +0.325] |
| wcusum | reset | R2each - M1 | +0.034 [+0.028, +0.041] | +0.016 [+0.009, +0.023] | +0.015 [+0.012, +0.019] | +0.010 [+0.008, +0.013] | +0.005 [-0.002, +0.012] |
| wcusum | reset | ctrl - PS | +0.037 [+0.031, +0.042] | +0.022 [+0.015, +0.030] | +0.030 [+0.024, +0.036] | +0.018 [+0.013, +0.022] | +0.007 [+0.002, +0.012] |
| wcusum | reset | M1 - ctrl | +0.604 [+0.541, +0.667] | +0.494 [+0.386, +0.602] | +0.537 [+0.484, +0.591] | +0.328 [+0.264, +0.391] | +0.224 [+0.129, +0.319] |
| bocpd | random | M1 - PS | +0.213 [+0.185, +0.242] | +0.128 [+0.103, +0.153] | +0.177 [+0.152, +0.201] | +0.104 [+0.079, +0.129] | +0.046 [+0.015, +0.077] |
| bocpd | random | R2each - M1 | +0.028 [+0.024, +0.033] | +0.020 [+0.012, +0.028] | +0.013 [+0.010, +0.016] | +0.002 [+0.002, +0.003] | -0.001 [-0.002, +0.001] |
| bocpd | random | ctrl - PS | +0.009 [+0.006, +0.011] | +0.005 [+0.002, +0.008] | +0.005 [+0.003, +0.007] | +0.007 [+0.003, +0.011] | +0.002 [-0.000, +0.004] |
| bocpd | random | M1 - ctrl | +0.204 [+0.177, +0.232] | +0.123 [+0.098, +0.148] | +0.171 [+0.148, +0.194] | +0.097 [+0.073, +0.121] | +0.044 [+0.014, +0.074] |
| bocpd | reset | M1 - PS | +0.191 [+0.170, +0.212] | +0.119 [+0.087, +0.151] | +0.158 [+0.138, +0.177] | +0.088 [+0.068, +0.108] | +0.041 [+0.014, +0.068] |
| bocpd | reset | R2each - M1 | +0.027 [+0.023, +0.031] | +0.012 [+0.006, +0.017] | +0.013 [+0.011, +0.014] | +0.002 [+0.001, +0.002] | -0.001 [-0.001, +0.000] |
| bocpd | reset | ctrl - PS | +0.007 [+0.006, +0.009] | +0.006 [+0.002, +0.009] | +0.005 [+0.003, +0.008] | +0.003 [+0.002, +0.004] | +0.003 [+0.000, +0.006] |
| bocpd | reset | M1 - ctrl | +0.184 [+0.164, +0.204] | +0.113 [+0.082, +0.144] | +0.152 [+0.134, +0.170] | +0.085 [+0.066, +0.105] | +0.038 [+0.012, +0.064] |

| tau_source | phase | cmp | revisit | first | firstk | late_revisit | late_first |
|---|---|---|---|---|---|---|---|
| oracle | random | M1 - PS | -0.0436 [-0.0484, -0.0387] | -0.0235 [-0.0324, -0.0145] | -0.0378 [-0.0431, -0.0325] | -0.0515 [-0.0574, -0.0456] | -0.0363 [-0.0472, -0.0255] |
| oracle | random | R2each - M1 | -0.0055 [-0.0065, -0.0046] | -0.0032 [-0.0062, -0.0002] | -0.0005 [-0.0008, -0.0001] | -0.0110 [-0.0131, -0.0089] | -0.0063 [-0.0132, +0.0006] |
| oracle | random | ctrl - PS | -0.0030 [-0.0039, -0.0022] | -0.0003 [-0.0017, +0.0011] | -0.0026 [-0.0034, -0.0019] | -0.0034 [-0.0045, -0.0023] | -0.0001 [-0.0027, +0.0024] |
| oracle | random | M1 - ctrl | -0.0405 [-0.0454, -0.0357] | -0.0232 [-0.0321, -0.0142] | -0.0352 [-0.0406, -0.0297] | -0.0481 [-0.0538, -0.0423] | -0.0362 [-0.0476, -0.0248] |
| oracle | reset | M1 - PS | -0.0396 [-0.0438, -0.0353] | -0.0151 [-0.0230, -0.0072] | -0.0331 [-0.0387, -0.0275] | -0.0474 [-0.0523, -0.0425] | -0.0275 [-0.0391, -0.0159] |
| oracle | reset | R2each - M1 | -0.0068 [-0.0082, -0.0053] | +0.0016 [-0.0001, +0.0033] | -0.0006 [-0.0009, -0.0003] | -0.0147 [-0.0181, -0.0112] | +0.0034 [-0.0007, +0.0074] |
| oracle | reset | ctrl - PS | -0.0019 [-0.0024, -0.0014] | -0.0016 [-0.0035, +0.0002] | -0.0019 [-0.0026, -0.0013] | -0.0023 [-0.0031, -0.0016] | -0.0013 [-0.0032, +0.0007] |
| oracle | reset | M1 - ctrl | -0.0377 [-0.0419, -0.0334] | -0.0135 [-0.0213, -0.0056] | -0.0312 [-0.0367, -0.0257] | -0.0451 [-0.0500, -0.0402] | -0.0262 [-0.0378, -0.0147] |
| wcusum | random | M1 - PS | -0.0379 [-0.0434, -0.0323] | -0.0114 [-0.0193, -0.0035] | -0.0411 [-0.0479, -0.0343] | -0.0252 [-0.0312, -0.0192] | -0.0057 [-0.0136, +0.0021] |
| wcusum | random | R2each - M1 | -0.0018 [-0.0024, -0.0013] | -0.0006 [-0.0017, +0.0005] | -0.0017 [-0.0022, -0.0012] | -0.0018 [-0.0029, -0.0008] | -0.0007 [-0.0027, +0.0012] |
| wcusum | random | ctrl - PS | -0.0017 [-0.0022, -0.0012] | -0.0031 [-0.0058, -0.0005] | -0.0024 [-0.0033, -0.0016] | -0.0010 [-0.0015, -0.0006] | -0.0023 [-0.0044, -0.0002] |
| wcusum | random | M1 - ctrl | -0.0362 [-0.0416, -0.0307] | -0.0082 [-0.0151, -0.0014] | -0.0387 [-0.0451, -0.0322] | -0.0242 [-0.0303, -0.0181] | -0.0034 [-0.0110, +0.0042] |
| wcusum | reset | M1 - PS | -0.0343 [-0.0401, -0.0285] | -0.0130 [-0.0219, -0.0042] | -0.0375 [-0.0444, -0.0306] | -0.0243 [-0.0309, -0.0176] | -0.0073 [-0.0184, +0.0037] |
| wcusum | reset | R2each - M1 | -0.0019 [-0.0023, -0.0015] | -0.0003 [-0.0013, +0.0007] | -0.0017 [-0.0021, -0.0012] | -0.0021 [-0.0031, -0.0012] | -0.0002 [-0.0017, +0.0013] |
| wcusum | reset | ctrl - PS | -0.0017 [-0.0023, -0.0011] | -0.0012 [-0.0024, -0.0001] | -0.0019 [-0.0026, -0.0012] | -0.0016 [-0.0023, -0.0009] | -0.0013 [-0.0032, +0.0007] |
| wcusum | reset | M1 - ctrl | -0.0327 [-0.0383, -0.0270] | -0.0118 [-0.0208, -0.0028] | -0.0356 [-0.0424, -0.0289] | -0.0226 [-0.0291, -0.0161] | -0.0061 [-0.0174, +0.0052] |
| bocpd | random | M1 - PS | -0.0353 [-0.0389, -0.0317] | -0.0067 [-0.0129, -0.0006] | -0.0413 [-0.0456, -0.0370] | -0.0225 [-0.0263, -0.0187] | +0.0024 [-0.0045, +0.0093] |
| bocpd | random | R2each - M1 | -0.0012 [-0.0015, -0.0009] | -0.0001 [-0.0010, +0.0008] | -0.0017 [-0.0020, -0.0013] | -0.0000 [-0.0005, +0.0005] | +0.0023 [+0.0012, +0.0035] |
| bocpd | random | ctrl - PS | -0.0009 [-0.0012, -0.0005] | -0.0008 [-0.0015, -0.0001] | -0.0008 [-0.0012, -0.0005] | -0.0010 [-0.0015, -0.0005] | -0.0003 [-0.0011, +0.0004] |
| bocpd | random | M1 - ctrl | -0.0344 [-0.0381, -0.0308] | -0.0060 [-0.0120, +0.0001] | -0.0405 [-0.0448, -0.0361] | -0.0216 [-0.0252, -0.0179] | +0.0027 [-0.0041, +0.0096] |
| bocpd | reset | M1 - PS | -0.0330 [-0.0369, -0.0291] | -0.0040 [-0.0099, +0.0020] | -0.0378 [-0.0423, -0.0333] | -0.0201 [-0.0241, -0.0161] | -0.0017 [-0.0064, +0.0030] |
| bocpd | reset | R2each - M1 | -0.0013 [-0.0017, -0.0010] | +0.0006 [-0.0002, +0.0013] | -0.0018 [-0.0022, -0.0013] | +0.0000 [-0.0003, +0.0003] | +0.0029 [+0.0020, +0.0039] |
| bocpd | reset | ctrl - PS | -0.0006 [-0.0009, -0.0002] | -0.0003 [-0.0008, +0.0003] | -0.0006 [-0.0010, -0.0002] | -0.0005 [-0.0009, -0.0002] | -0.0002 [-0.0010, +0.0006] |
| bocpd | reset | M1 - ctrl | -0.0324 [-0.0362, -0.0287] | -0.0037 [-0.0097, +0.0022] | -0.0372 [-0.0415, -0.0329] | -0.0195 [-0.0235, -0.0155] | -0.0015 [-0.0063, +0.0033] |

Gain by position in the true segment (pos1 = the first batch of a new regime, forecast before anything from it is seen):

| tau_source | phase | mix | pos1_revisit | pos1_first | firstk_revisit | firstk_first | late_revisit | late_first |
|---|---|---|---|---|---|---|---|---|
| oracle | random | M0 | +1.30 [+1.07, +1.52] | +0.94 [+0.30, +1.58] | +0.37 [+0.29, +0.45] | -0.21 [-0.36, -0.05] | +0.23 [+0.14, +0.33] | -0.10 [-0.28, +0.09] |
| oracle | random | M1 | +1.83 [+1.60, +2.06] | +1.54 [+0.98, +2.10] | +0.49 [+0.42, +0.56] | +0.37 [+0.28, +0.47] | +0.40 [+0.32, +0.47] | +0.33 [+0.21, +0.46] |
| oracle | reset | M0 | +1.46 [+1.22, +1.71] | +1.17 [+0.59, +1.75] | +0.31 [+0.26, +0.36] | -0.37 [-0.50, -0.25] | +0.17 [+0.12, +0.22] | -0.30 [-0.49, -0.11] |
| oracle | reset | M1 | +1.92 [+1.68, +2.15] | +1.85 [+1.41, +2.28] | +0.45 [+0.41, +0.50] | +0.29 [+0.19, +0.38] | +0.37 [+0.32, +0.41] | +0.26 [+0.14, +0.39] |
| wcusum | random | M0 | +2.59 [+2.24, +2.94] | +2.06 [+1.37, +2.76] | +0.56 [+0.48, +0.63] | -0.09 [-0.24, +0.06] | +0.24 [+0.18, +0.31] | -0.12 [-0.26, +0.03] |
| wcusum | random | M1 | +2.83 [+2.50, +3.15] | +2.39 [+1.76, +3.01] | +0.67 [+0.60, +0.74] | +0.44 [+0.35, +0.52] | +0.38 [+0.31, +0.44] | +0.26 [+0.16, +0.35] |
| wcusum | reset | M0 | +2.49 [+2.16, +2.83] | +1.96 [+1.44, +2.48] | +0.45 [+0.38, +0.52] | -0.02 [-0.20, +0.17] | +0.20 [+0.13, +0.28] | -0.25 [-0.44, -0.06] |
| wcusum | reset | M1 | +2.65 [+2.33, +2.97] | +2.24 [+1.81, +2.66] | +0.58 [+0.51, +0.64] | +0.51 [+0.36, +0.66] | +0.35 [+0.28, +0.41] | +0.23 [+0.14, +0.33] |
| bocpd | random | M0 | +0.90 [+0.77, +1.03] | +0.79 [+0.53, +1.05] | +0.15 [+0.12, +0.18] | -0.15 [-0.20, -0.09] | +0.06 [+0.04, +0.09] | -0.11 [-0.16, -0.07] |
| bocpd | random | M1 | +0.95 [+0.82, +1.07] | +0.85 [+0.61, +1.09] | +0.19 [+0.16, +0.22] | +0.09 [+0.07, +0.11] | +0.10 [+0.08, +0.13] | +0.05 [+0.02, +0.08] |
| bocpd | reset | M0 | +0.87 [+0.70, +1.04] | +0.71 [+0.44, +0.97] | +0.13 [+0.11, +0.15] | -0.13 [-0.19, -0.07] | +0.05 [+0.03, +0.07] | -0.13 [-0.17, -0.09] |
| bocpd | reset | M1 | +0.92 [+0.76, +1.09] | +0.76 [+0.52, +1.01] | +0.17 [+0.14, +0.19] | +0.10 [+0.06, +0.14] | +0.09 [+0.07, +0.11] | +0.04 [+0.01, +0.07] |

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

| tau_source | phase | subset | share of forecasts | M0 - PS | M1 - PS | ctrl - PS | M1 - ctrl |
|---|---|---|---|---|---|---|---|
| wcusum | random | undetected | 0.280 | +1.330 [+1.178, +1.482] | +1.501 [+1.354, +1.647] | +0.112 [+0.075, +0.150] | +1.388 [+1.264, +1.513] |
| wcusum | random | after_change | 0.322 | +0.196 [+0.119, +0.272] | +0.377 [+0.306, +0.448] | +0.020 [+0.012, +0.028] | +0.357 [+0.289, +0.426] |
| wcusum | random | after_false_alarm | 0.398 | +0.234 [+0.155, +0.312] | +0.392 [+0.321, +0.463] | +0.015 [+0.011, +0.019] | +0.377 [+0.306, +0.448] |
| wcusum | reset | undetected | 0.288 | +1.152 [+1.011, +1.292] | +1.319 [+1.185, +1.453] | +0.080 [+0.067, +0.093] | +1.239 [+1.110, +1.368] |
| wcusum | reset | after_change | 0.318 | +0.131 [+0.073, +0.189] | +0.325 [+0.277, +0.373] | +0.019 [+0.013, +0.026] | +0.306 [+0.259, +0.352] |
| wcusum | reset | after_false_alarm | 0.394 | +0.185 [+0.100, +0.270] | +0.365 [+0.293, +0.436] | +0.015 [+0.011, +0.020] | +0.349 [+0.280, +0.419] |
| bocpd | random | undetected | 0.180 | +0.434 [+0.371, +0.497] | +0.463 [+0.402, +0.524] | +0.018 [+0.013, +0.023] | +0.445 [+0.386, +0.504] |
| bocpd | random | after_change | 0.458 | +0.068 [+0.047, +0.089] | +0.129 [+0.109, +0.150] | +0.005 [+0.003, +0.007] | +0.124 [+0.104, +0.144] |
| bocpd | random | after_false_alarm | 0.362 | +0.105 [+0.074, +0.136] | +0.174 [+0.140, +0.208] | +0.008 [+0.004, +0.012] | +0.166 [+0.134, +0.199] |
| bocpd | reset | undetected | 0.184 | +0.408 [+0.337, +0.479] | +0.438 [+0.369, +0.507] | +0.018 [+0.014, +0.022] | +0.420 [+0.353, +0.488] |
| bocpd | reset | after_change | 0.447 | +0.041 [+0.027, +0.054] | +0.103 [+0.092, +0.113] | +0.004 [+0.002, +0.006] | +0.099 [+0.089, +0.108] |
| bocpd | reset | after_false_alarm | 0.369 | +0.090 [+0.054, +0.126] | +0.157 [+0.124, +0.191] | +0.006 [+0.003, +0.008] | +0.152 [+0.119, +0.185] |

Step 1, RMSE:

| tau_source | phase | subset | share of forecasts | M0 - PS | M1 - PS | ctrl - PS | M1 - ctrl |
|---|---|---|---|---|---|---|---|
| wcusum | random | undetected | 0.280 | -0.0637 [-0.0736, -0.0538] | -0.0792 [-0.0855, -0.0730] | -0.0037 [-0.0055, -0.0020] | -0.0755 [-0.0812, -0.0698] |
| wcusum | random | after_change | 0.322 | +0.0451 [+0.0330, +0.0572] | -0.0166 [-0.0240, -0.0093] | -0.0015 [-0.0020, -0.0009] | -0.0152 [-0.0224, -0.0079] |
| wcusum | random | after_false_alarm | 0.398 | +0.0317 [+0.0200, +0.0434] | -0.0182 [-0.0252, -0.0111] | -0.0010 [-0.0015, -0.0005] | -0.0172 [-0.0243, -0.0100] |
| wcusum | reset | undetected | 0.288 | -0.0522 [-0.0634, -0.0409] | -0.0681 [-0.0756, -0.0606] | -0.0025 [-0.0038, -0.0013] | -0.0655 [-0.0728, -0.0582] |
| wcusum | reset | after_change | 0.318 | +0.0418 [+0.0296, +0.0539] | -0.0163 [-0.0241, -0.0085] | -0.0013 [-0.0020, -0.0006] | -0.0150 [-0.0226, -0.0075] |
| wcusum | reset | after_false_alarm | 0.394 | +0.0354 [+0.0244, +0.0463] | -0.0168 [-0.0243, -0.0092] | -0.0011 [-0.0018, -0.0004] | -0.0157 [-0.0232, -0.0081] |
| bocpd | random | undetected | 0.180 | -0.0374 [-0.0443, -0.0305] | -0.0382 [-0.0428, -0.0336] | -0.0008 [-0.0014, -0.0002] | -0.0374 [-0.0421, -0.0327] |
| bocpd | random | after_change | 0.458 | +0.0128 [+0.0067, +0.0188] | -0.0264 [-0.0301, -0.0226] | -0.0009 [-0.0013, -0.0004] | -0.0255 [-0.0293, -0.0217] |
| bocpd | random | after_false_alarm | 0.362 | -0.0032 [-0.0108, +0.0043] | -0.0362 [-0.0415, -0.0310] | -0.0009 [-0.0015, -0.0003] | -0.0354 [-0.0404, -0.0303] |
| bocpd | reset | undetected | 0.184 | -0.0371 [-0.0437, -0.0304] | -0.0365 [-0.0412, -0.0318] | -0.0006 [-0.0010, -0.0002] | -0.0359 [-0.0407, -0.0311] |
| bocpd | reset | after_change | 0.447 | +0.0128 [+0.0066, +0.0190] | -0.0240 [-0.0278, -0.0202] | -0.0004 [-0.0009, +0.0000] | -0.0236 [-0.0272, -0.0200] |
| bocpd | reset | after_false_alarm | 0.369 | +0.0016 [-0.0084, +0.0116] | -0.0327 [-0.0388, -0.0267] | -0.0006 [-0.0011, -0.0001] | -0.0321 [-0.0381, -0.0262] |

P1 (sigma_eps = 0.05, eps = 0.6):

| tau_source | phase | subset | share of forecasts | M0 ls_joint | M1 ls_joint | M0 ls_joint_clip | M1 ls_joint_clip | M0 rmse_f | M1 rmse_f |
|---|---|---|---|---|---|---|---|---|---|
| wcusum | random | undetected | 0.289 | +12.63 [+11.19, +14.07] | +17.06 [+15.68, +18.43] | +3.68 [+3.21, +4.16] | +4.99 [+4.63, +5.35] | -0.0409 [-0.0527, -0.0291] | -0.0471 [-0.0556, -0.0386] |
| wcusum | random | after_change | 0.262 | +2.56 [+1.42, +3.69] | +5.09 [+4.13, +6.04] | +1.74 [+1.33, +2.16] | +3.16 [+2.79, +3.53] | +0.0220 [+0.0118, +0.0321] | -0.0054 [-0.0119, +0.0012] |
| wcusum | random | after_false_alarm | 0.449 | +1.91 [+1.09, +2.72] | +4.25 [+3.61, +4.90] | +1.47 [+1.14, +1.80] | +2.80 [+2.56, +3.05] | +0.0247 [+0.0155, +0.0338] | +0.0010 [-0.0045, +0.0065] |
| wcusum | reset | undetected | 0.283 | +12.93 [+11.35, +14.51] | +16.83 [+15.20, +18.47] | +3.52 [+3.15, +3.89] | +4.79 [+4.46, +5.12] | -0.0407 [-0.0495, -0.0319] | -0.0457 [-0.0517, -0.0398] |
| wcusum | reset | after_change | 0.270 | +2.26 [+1.18, +3.35] | +4.61 [+3.79, +5.43] | +1.83 [+1.40, +2.26] | +3.21 [+2.85, +3.57] | +0.0126 [+0.0013, +0.0239] | -0.0117 [-0.0196, -0.0039] |
| wcusum | reset | after_false_alarm | 0.446 | +2.00 [+1.10, +2.89] | +4.25 [+3.60, +4.91] | +1.44 [+1.13, +1.75] | +2.76 [+2.51, +3.01] | +0.0169 [+0.0059, +0.0278] | -0.0051 [-0.0122, +0.0020] |
| bocpd | random | undetected | 0.151 | +13.07 [+11.10, +15.04] | +14.37 [+12.39, +16.35] | +3.25 [+2.86, +3.64] | +3.57 [+3.19, +3.95] | -0.0409 [-0.0488, -0.0330] | -0.0410 [-0.0470, -0.0349] |
| bocpd | random | after_change | 0.254 | +2.65 [+2.14, +3.16] | +3.09 [+2.58, +3.61] | +1.53 [+1.32, +1.74] | +1.92 [+1.72, +2.12] | +0.0306 [+0.0183, +0.0429] | +0.0017 [-0.0064, +0.0097] |
| bocpd | random | after_false_alarm | 0.595 | +2.78 [+2.35, +3.20] | +3.25 [+2.84, +3.66] | +1.67 [+1.54, +1.81] | +2.06 [+1.93, +2.19] | +0.0240 [+0.0113, +0.0367] | -0.0019 [-0.0100, +0.0062] |
| bocpd | reset | undetected | 0.149 | +14.74 [+12.50, +16.98] | +15.98 [+13.87, +18.09] | +3.40 [+2.94, +3.85] | +3.70 [+3.28, +4.11] | -0.0464 [-0.0564, -0.0364] | -0.0447 [-0.0507, -0.0387] |
| bocpd | reset | after_change | 0.253 | +2.19 [+1.87, +2.51] | +2.71 [+2.41, +3.00] | +1.47 [+1.31, +1.63] | +1.87 [+1.74, +2.00] | +0.0243 [+0.0127, +0.0359] | +0.0001 [-0.0073, +0.0075] |
| bocpd | reset | after_false_alarm | 0.598 | +2.67 [+2.29, +3.04] | +3.18 [+2.81, +3.55] | +1.69 [+1.52, +1.87] | +2.07 [+1.92, +2.22] | +0.0243 [+0.0123, +0.0363] | +0.0001 [-0.0080, +0.0083] |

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

| tau_source | phase | cmp | all | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|---|
| oracle | random | W1 - W0 (hard decision) | -0.079 [-0.100, -0.057] | +0.027 [-0.112, +0.166] | -0.087 [-0.107, -0.066] |  |
| oracle | random | W1 - W0 (M1 mixture) | -0.022 [-0.031, -0.012] | +0.062 [-0.046, +0.169] | -0.028 [-0.035, -0.021] |  |
| oracle | reset | W1 - W0 (hard decision) | -0.047 [-0.071, -0.023] | +0.178 [+0.047, +0.308] | -0.064 [-0.087, -0.041] |  |
| oracle | reset | W1 - W0 (M1 mixture) | -0.011 [-0.020, -0.001] | +0.136 [+0.028, +0.244] | -0.022 [-0.027, -0.016] |  |
| wcusum | random | W1 - W0 (hard decision) | -0.058 [-0.074, -0.043] | -0.075 [-0.120, -0.030] | -0.074 [-0.092, -0.056] | -0.032 [-0.048, -0.017] |
| wcusum | random | W1 - W0 (M1 mixture) | -0.026 [-0.037, -0.016] | -0.057 [-0.088, -0.026] | -0.020 [-0.029, -0.012] | -0.008 [-0.014, -0.003] |
| wcusum | reset | W1 - W0 (hard decision) | -0.034 [-0.050, -0.019] | -0.055 [-0.096, -0.014] | -0.047 [-0.070, -0.025] | -0.006 [-0.028, +0.015] |
| wcusum | reset | W1 - W0 (M1 mixture) | -0.015 [-0.022, -0.008] | -0.039 [-0.062, -0.016] | -0.011 [-0.016, -0.006] | -0.001 [-0.005, +0.004] |
| bocpd | random | W1 - W0 (hard decision) | -0.008 [-0.012, -0.003] | +0.018 [-0.003, +0.039] | -0.025 [-0.029, -0.021] | +0.001 [-0.003, +0.006] |
| bocpd | random | W1 - W0 (M1 mixture) | +0.001 [-0.002, +0.005] | +0.022 [+0.004, +0.040] | -0.009 [-0.010, -0.007] | +0.004 [+0.002, +0.006] |
| bocpd | reset | W1 - W0 (hard decision) | -0.009 [-0.015, -0.003] | +0.019 [-0.005, +0.042] | -0.028 [-0.033, -0.023] | +0.001 [-0.006, +0.008] |
| bocpd | reset | W1 - W0 (M1 mixture) | -0.000 [-0.004, +0.003] | +0.020 [+0.001, +0.040] | -0.009 [-0.011, -0.007] | +0.002 [-0.000, +0.003] |

Step 1, RMSE:

| tau_source | phase | cmp | all | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|---|
| oracle | random | W1 - W0 (hard decision) | +0.0297 [+0.0261, +0.0333] | -0.0056 [-0.0114, +0.0003] | +0.0324 [+0.0285, +0.0364] |  |
| oracle | random | W1 - W0 (M1 mixture) | +0.0128 [+0.0110, +0.0146] | -0.0017 [-0.0059, +0.0026] | +0.0139 [+0.0120, +0.0158] |  |
| oracle | reset | W1 - W0 (hard decision) | +0.0241 [+0.0192, +0.0290] | -0.0082 [-0.0130, -0.0034] | +0.0266 [+0.0213, +0.0318] |  |
| oracle | reset | W1 - W0 (M1 mixture) | +0.0083 [+0.0063, +0.0103] | -0.0030 [-0.0063, +0.0003] | +0.0091 [+0.0070, +0.0112] |  |
| wcusum | random | W1 - W0 (hard decision) | +0.0140 [+0.0111, +0.0169] | +0.0129 [+0.0079, +0.0180] | +0.0277 [+0.0233, +0.0322] | +0.0035 [+0.0003, +0.0067] |
| wcusum | random | W1 - W0 (M1 mixture) | +0.0045 [+0.0030, +0.0059] | +0.0110 [+0.0084, +0.0135] | +0.0079 [+0.0052, +0.0105] | -0.0030 [-0.0048, -0.0013] |
| wcusum | reset | W1 - W0 (hard decision) | +0.0117 [+0.0092, +0.0142] | +0.0156 [+0.0102, +0.0210] | +0.0257 [+0.0221, +0.0293] | -0.0025 [-0.0069, +0.0018] |
| wcusum | reset | W1 - W0 (M1 mixture) | +0.0027 [+0.0012, +0.0043] | +0.0098 [+0.0065, +0.0130] | +0.0078 [+0.0057, +0.0099] | -0.0065 [-0.0091, -0.0039] |
| bocpd | random | W1 - W0 (hard decision) | +0.0140 [+0.0122, +0.0159] | +0.0030 [-0.0011, +0.0070] | +0.0299 [+0.0272, +0.0326] | -0.0007 [-0.0035, +0.0021] |
| bocpd | random | W1 - W0 (M1 mixture) | +0.0040 [+0.0031, +0.0050] | +0.0028 [+0.0007, +0.0049] | +0.0105 [+0.0094, +0.0116] | -0.0036 [-0.0052, -0.0019] |
| bocpd | reset | W1 - W0 (hard decision) | +0.0146 [+0.0125, +0.0167] | +0.0023 [-0.0011, +0.0057] | +0.0305 [+0.0272, +0.0338] | +0.0012 [-0.0017, +0.0041] |
| bocpd | reset | W1 - W0 (M1 mixture) | +0.0052 [+0.0040, +0.0065] | +0.0021 [-0.0004, +0.0047] | +0.0120 [+0.0104, +0.0136] | -0.0016 [-0.0035, +0.0003] |

P1, joint log score and RMSE:

| tau_source | phase | cmp | all | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|---|
| oracle | random | W1 - W0 (hard decision) | -2.224 [-2.913, -1.534] | -2.871 [-6.305, +0.563] | -2.179 [-2.902, -1.456] |  |
| oracle | reset | W1 - W0 (hard decision) | -1.502 [-2.061, -0.944] | -2.385 [-5.019, +0.248] | -1.433 [-1.951, -0.916] |  |
| wcusum | random | W1 - W0 (hard decision) | -2.046 [-2.621, -1.471] | -4.129 [-5.456, -2.803] | -2.667 [-3.583, -1.750] | -0.448 [-0.852, -0.045] |
| wcusum | reset | W1 - W0 (hard decision) | -2.209 [-2.611, -1.807] | -4.465 [-5.508, -3.421] | -2.841 [-3.341, -2.340] | -0.435 [-0.761, -0.109] |
| bocpd | random | W1 - W0 (hard decision) | -0.513 [-0.681, -0.345] | -1.878 [-2.780, -0.976] | -0.463 [-0.651, -0.276] | -0.200 [-0.321, -0.079] |
| bocpd | reset | W1 - W0 (hard decision) | -0.467 [-0.662, -0.272] | -2.001 [-3.084, -0.918] | -0.447 [-0.633, -0.262] | -0.104 [-0.253, +0.045] |

| tau_source | phase | cmp | all | undetected | after_change | after_false_alarm |
|---|---|---|---|---|---|---|
| oracle | random | W1 - W0 (hard decision) | +0.0244 [+0.0182, +0.0307] | -0.0045 [-0.0114, +0.0025] | +0.0267 [+0.0201, +0.0332] |  |
| oracle | reset | W1 - W0 (hard decision) | +0.0173 [+0.0121, +0.0224] | -0.0032 [-0.0117, +0.0053] | +0.0188 [+0.0133, +0.0243] |  |
| wcusum | random | W1 - W0 (hard decision) | +0.0041 [-0.0008, +0.0089] | +0.0152 [+0.0065, +0.0239] | +0.0165 [+0.0093, +0.0238] | -0.0097 [-0.0154, -0.0040] |
| wcusum | reset | W1 - W0 (hard decision) | +0.0083 [+0.0040, +0.0127] | +0.0174 [+0.0105, +0.0242] | +0.0255 [+0.0183, +0.0328] | -0.0076 [-0.0121, -0.0030] |
| bocpd | random | W1 - W0 (hard decision) | -0.0043 [-0.0079, -0.0007] | +0.0134 [+0.0074, +0.0194] | +0.0019 [-0.0044, +0.0082] | -0.0116 [-0.0160, -0.0072] |
| bocpd | reset | W1 - W0 (hard decision) | -0.0052 [-0.0085, -0.0018] | +0.0115 [+0.0060, +0.0171] | +0.0007 [-0.0055, +0.0070] | -0.0119 [-0.0162, -0.0076] |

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

| tau_source | phase | variant | searches | Q_nonempty | spawns | drops | n_rec |
|---|---|---|---|---|---|---|---|
| bocpd | random | R2each | 362.93 | 1 | 362.93 | 242.07 | 2.48 |
| bocpd | random | R2lab | 362.93 | 1 | 0 | 0 | 1 |
| bocpd | random | R2orc | 362.93 | 1 | 22.1 | 0.5 | 1.21 |
| bocpd | random | e0.45:R2each | 362.93 | 0.8 | 292.2 | 185.3 | 2.17 |
| bocpd | random | e0.45:R2lab | 362.93 | 0.8 | 23.23 | 0.77 | 1.07 |
| bocpd | reset | R2each | 362.33 | 1 | 362.33 | 239.47 | 2.47 |
| bocpd | reset | R2lab | 362.33 | 1 | 0 | 0 | 1 |
| bocpd | reset | R2orc | 362.33 | 1 | 22.27 | 0.2 | 1.2 |
| bocpd | reset | e0.45:R2each | 362.33 | 0.81 | 293.57 | 184.93 | 2.17 |
| bocpd | reset | e0.45:R2lab | 362.33 | 0.81 | 21.07 | 0.93 | 1.05 |
| oracle | random | R2each | 631.53 | 1 | 631.53 | 473.53 | 2.62 |
| oracle | random | R2lab | 631.53 | 1 | 0 | 0 | 1 |
| oracle | random | R2orc | 631.53 | 1 | 33.83 | 0.83 | 1.27 |
| oracle | random | e0.45:R2each | 631.53 | 0.87 | 550.83 | 399.1 | 2.38 |
| oracle | random | e0.45:R2lab | 631.53 | 0.87 | 31.3 | 0.8 | 1.11 |
| oracle | reset | R2each | 631.53 | 1 | 631.53 | 473.53 | 2.62 |
| oracle | reset | R2lab | 631.53 | 1 | 0 | 0 | 1 |
| oracle | reset | R2orc | 631.53 | 1 | 35.8 | 0.97 | 1.28 |
| oracle | reset | e0.45:R2each | 631.53 | 0.88 | 554.6 | 402.83 | 2.4 |
| oracle | reset | e0.45:R2lab | 631.53 | 0.88 | 28.77 | 1.07 | 1.11 |
| wcusum | random | R2each | 233.7 | 1 | 233.7 | 128.27 | 2.28 |
| wcusum | random | R2lab | 233.7 | 1 | 0 | 0 | 1 |
| wcusum | random | R2orc | 233.7 | 1 | 15.7 | 0.27 | 1.24 |
| wcusum | random | e0.45:R2each | 233.7 | 0.78 | 182.27 | 89 | 1.84 |
| wcusum | random | e0.45:R2lab | 233.7 | 0.78 | 29.4 | 1.57 | 1.09 |
| wcusum | reset | R2each | 247.5 | 1 | 247.5 | 139.4 | 2.31 |
| wcusum | reset | R2lab | 247.5 | 1 | 0 | 0 | 1 |
| wcusum | reset | R2orc | 247.5 | 1 | 19.4 | 0.43 | 1.26 |
| wcusum | reset | e0.45:R2each | 247.5 | 0.78 | 194.67 | 96.47 | 1.83 |
| wcusum | reset | e0.45:R2lab | 247.5 | 0.78 | 31.07 | 1.3 | 1.06 |

New recalled experts, pooled over seeds:

| tau_source | phase | variant | state | spawns | top_entrance_in_true_regime | weight_on_true_regime | true_regime_already_in_mixture | revisit |
|---|---|---|---|---|---|---|---|---|
| bocpd | random | R2each | change not detected yet | 2533 | 0.252 | 0.152 | 0.25 | 0.901 |
| bocpd | random | R2each | inside the detected regime | 8355 | 0.64 | 0.209 | 0.541 | 0.894 |
| bocpd | random | R2orc | change not detected yet | 207 | 0.222 | 0.131 | 0.14 | 0.952 |
| bocpd | random | R2orc | inside the detected regime | 456 | 0.546 | 0.163 | 0.43 | 0.956 |
| bocpd | random | e0.45:R2each | change not detected yet | 1908 | 0.299 | 0.267 | 0.331 | 0.947 |
| bocpd | random | e0.45:R2each | inside the detected regime | 6858 | 0.715 | 0.627 | 0.733 | 0.959 |
| bocpd | random | e0.45:R2lab | change not detected yet | 167 | 0.269 | 0.264 | 0.144 | 0.952 |
| bocpd | random | e0.45:R2lab | inside the detected regime | 530 | 0.581 | 0.54 | 0.474 | 0.93 |
| bocpd | reset | R2each | change not detected yet | 2619 | 0.267 | 0.156 | 0.262 | 0.917 |
| bocpd | reset | R2each | inside the detected regime | 8251 | 0.64 | 0.204 | 0.55 | 0.884 |
| bocpd | reset | R2orc | change not detected yet | 201 | 0.204 | 0.149 | 0.09 | 0.945 |
| bocpd | reset | R2orc | inside the detected regime | 467 | 0.591 | 0.157 | 0.448 | 0.949 |
| bocpd | reset | e0.45:R2each | change not detected yet | 1995 | 0.312 | 0.282 | 0.34 | 0.947 |
| bocpd | reset | e0.45:R2each | inside the detected regime | 6812 | 0.724 | 0.635 | 0.756 | 0.962 |
| bocpd | reset | e0.45:R2lab | change not detected yet | 172 | 0.314 | 0.285 | 0.105 | 0.913 |
| bocpd | reset | e0.45:R2lab | inside the detected regime | 460 | 0.589 | 0.541 | 0.561 | 0.924 |
| oracle | random | R2each | inside the detected regime | 18946 | 0.66 | 0.204 | 0.608 | 0.884 |
| oracle | random | R2orc | inside the detected regime | 1015 | 0.533 | 0.153 | 0.426 | 0.931 |
| oracle | random | e0.45:R2each | inside the detected regime | 16525 | 0.724 | 0.617 | 0.777 | 0.949 |
| oracle | random | e0.45:R2lab | inside the detected regime | 939 | 0.545 | 0.502 | 0.564 | 0.912 |
| oracle | reset | R2each | inside the detected regime | 18946 | 0.669 | 0.201 | 0.62 | 0.884 |
| oracle | reset | R2orc | inside the detected regime | 1074 | 0.596 | 0.153 | 0.442 | 0.928 |
| oracle | reset | e0.45:R2each | inside the detected regime | 16638 | 0.735 | 0.623 | 0.793 | 0.951 |
| oracle | reset | e0.45:R2lab | inside the detected regime | 863 | 0.597 | 0.535 | 0.563 | 0.896 |
| wcusum | random | R2each | change not detected yet | 3506 | 0.529 | 0.186 | 0.41 | 0.892 |
| wcusum | random | R2each | inside the detected regime | 3505 | 0.615 | 0.204 | 0.468 | 0.884 |
| wcusum | random | R2orc | change not detected yet | 265 | 0.434 | 0.161 | 0.113 | 0.958 |
| wcusum | random | R2orc | inside the detected regime | 206 | 0.505 | 0.156 | 0.35 | 0.966 |
| wcusum | random | e0.45:R2each | change not detected yet | 2667 | 0.607 | 0.538 | 0.607 | 0.953 |
| wcusum | random | e0.45:R2each | inside the detected regime | 2801 | 0.69 | 0.595 | 0.707 | 0.956 |
| wcusum | random | e0.45:R2lab | change not detected yet | 520 | 0.54 | 0.509 | 0.298 | 0.942 |
| wcusum | random | e0.45:R2lab | inside the detected regime | 362 | 0.566 | 0.535 | 0.467 | 0.925 |
| wcusum | reset | R2each | change not detected yet | 3804 | 0.518 | 0.173 | 0.412 | 0.883 |
| wcusum | reset | R2each | inside the detected regime | 3621 | 0.64 | 0.205 | 0.506 | 0.885 |
| wcusum | reset | R2orc | change not detected yet | 350 | 0.454 | 0.147 | 0.154 | 0.946 |
| wcusum | reset | R2orc | inside the detected regime | 232 | 0.569 | 0.172 | 0.336 | 0.918 |
| wcusum | reset | e0.45:R2each | change not detected yet | 2867 | 0.622 | 0.541 | 0.608 | 0.952 |
| wcusum | reset | e0.45:R2each | inside the detected regime | 2973 | 0.716 | 0.617 | 0.715 | 0.954 |
| wcusum | reset | e0.45:R2lab | change not detected yet | 548 | 0.52 | 0.476 | 0.246 | 0.932 |
| wcusum | reset | e0.45:R2lab | inside the detected regime | 384 | 0.62 | 0.59 | 0.484 | 0.935 |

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

| tau_source | phase | theta_err PS | theta_err SR | SR - PS | part: only SR low | part: only PS low | part: same state |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.238 | 0.323 | +0.086 [+0.041, +0.130] | +0.179 [+0.132, +0.226] | -0.097 [-0.119, -0.075] | +0.004 [+0.002, +0.005] |
| oracle | reset | 0.232 | 0.342 | +0.109 [+0.076, +0.143] | +0.198 [+0.158, +0.237] | -0.091 [-0.106, -0.077] | +0.003 [+0.001, +0.005] |
| wcusum | random | 0.22 | 0.343 | +0.124 [+0.082, +0.167] | +0.194 [+0.150, +0.238] | -0.071 [-0.084, -0.058] | +0.002 [-0.001, +0.005] |
| wcusum | reset | 0.229 | 0.337 | +0.108 [+0.072, +0.145] | +0.185 [+0.142, +0.229] | -0.082 [-0.097, -0.066] | +0.005 [+0.002, +0.007] |
| bocpd | random | 0.164 | 0.204 | +0.039 [+0.013, +0.066] | +0.071 [+0.043, +0.099] | -0.039 [-0.044, -0.034] | +0.007 [+0.006, +0.008] |
| bocpd | reset | 0.169 | 0.232 | +0.063 [+0.027, +0.099] | +0.097 [+0.060, +0.133] | -0.040 [-0.049, -0.031] | +0.007 [+0.006, +0.007] |

| tau_source | phase | low PS | low SR (eps=1.5) | low e0.45 | low M1 |
|---|---|---|---|---|---|
| oracle | random | 0.07 | 0.114 | 0.087 | 0.082 |
| oracle | reset | 0.068 | 0.122 | 0.092 | 0.087 |
| wcusum | random | 0.058 | 0.126 | 0.067 | 0.099 |
| wcusum | reset | 0.065 | 0.122 | 0.08 | 0.099 |
| bocpd | random | 0.032 | 0.051 | 0.036 | 0.042 |
| bocpd | reset | 0.036 | 0.068 | 0.046 | 0.052 |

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

| tau_source | phase | variant | n | corr_w | top1 | auc | Q_nonempty |
|---|---|---|---|---|---|---|---|
| bocpd | random | W0 | 1 | 0.155 | 0.441 | 0.819 | 1 |
| bocpd | random | W1 | 1 | 0.163 | 0.366 | 0.8 | 1 |
| bocpd | random | e0.45 | 1 | 0.477 | 0.441 | 0.819 | 0.995 |
| bocpd | reset | W0 | 1 | 0.15 | 0.524 | 0.824 | 1 |
| bocpd | reset | W1 | 1 | 0.157 | 0.46 | 0.802 | 1 |
| bocpd | reset | e0.45 | 1 | 0.467 | 0.524 | 0.824 | 0.993 |
| oracle | random | W0 | 1 | 0.143 | 0.426 | 0.786 | 1 |
| oracle | random | W1 | 1 | 0.136 | 0.209 | 0.656 | 1 |
| oracle | random | e0.45 | 1 | 0.427 | 0.426 | 0.786 | 1 |
| oracle | reset | W0 | 1 | 0.142 | 0.532 | 0.781 | 1 |
| oracle | reset | W1 | 1 | 0.135 | 0.349 | 0.661 | 1 |
| oracle | reset | e0.45 | 1 | 0.416 | 0.532 | 0.781 | 0.999 |
| wcusum | random | W0 | 1 | 0.155 | 0.41 | 0.811 | 1 |
| wcusum | random | W1 | 1 | 0.158 | 0.328 | 0.771 | 1 |
| wcusum | random | e0.45 | 1 | 0.474 | 0.41 | 0.811 | 0.995 |
| wcusum | reset | W0 | 1 | 0.155 | 0.467 | 0.806 | 1 |
| wcusum | reset | W1 | 1 | 0.158 | 0.403 | 0.779 | 1 |
| wcusum | reset | e0.45 | 1 | 0.458 | 0.467 | 0.806 | 0.992 |

Share of first visits with a nonempty Q and the size of Q there (at n = 1 and at n = m = 6):

| tau_source | phase | variant | n | Q_nonempty | Qsize |
|---|---|---|---|---|---|
| bocpd | random | W0 | 1 | 0.997 | 50.322 |
| bocpd | random | W0 | 6 | 1 | 53.766 |
| bocpd | random | W1 | 1 | 1 | 52.563 |
| bocpd | random | W1 | 6 | 1 | 53.207 |
| bocpd | random | e0.45 | 1 | 0.654 | 5.913 |
| bocpd | random | e0.45 | 6 | 0.275 | 1.536 |
| bocpd | reset | W0 | 1 | 0.995 | 52.045 |
| bocpd | reset | W0 | 6 | 1 | 59.219 |
| bocpd | reset | W1 | 1 | 1 | 53.439 |
| bocpd | reset | W1 | 6 | 1 | 59.322 |
| bocpd | reset | e0.45 | 1 | 0.662 | 5.98 |
| bocpd | reset | e0.45 | 6 | 0.336 | 1.518 |
| oracle | random | W0 | 1 | 0.996 | 83.519 |
| oracle | random | W0 | 6 | 1 | 85.904 |
| oracle | random | W1 | 1 | 1 | 84.619 |
| oracle | random | W1 | 6 | 1 | 86.063 |
| oracle | random | e0.45 | 1 | 0.763 | 11.193 |
| oracle | random | e0.45 | 6 | 0.378 | 2.322 |
| oracle | reset | W0 | 1 | 0.996 | 83.485 |
| oracle | reset | W0 | 6 | 1 | 86.307 |
| oracle | reset | W1 | 1 | 1 | 85.396 |
| oracle | reset | W1 | 6 | 1 | 86.379 |
| oracle | reset | e0.45 | 1 | 0.781 | 11.293 |
| oracle | reset | e0.45 | 6 | 0.404 | 3.1 |
| wcusum | random | W0 | 1 | 1 | 37.898 |
| wcusum | random | W0 | 6 | 1 | 33.753 |
| wcusum | random | W1 | 1 | 1 | 37.837 |
| wcusum | random | W1 | 6 | 1 | 30.608 |
| wcusum | random | e0.45 | 1 | 0.636 | 4.756 |
| wcusum | random | e0.45 | 6 | 0.242 | 1.154 |
| wcusum | reset | W0 | 1 | 0.993 | 38.437 |
| wcusum | reset | W0 | 6 | 1 | 33.096 |
| wcusum | reset | W1 | 1 | 1 | 39.222 |
| wcusum | reset | W1 | 6 | 1 | 32.817 |
| wcusum | reset | e0.45 | 1 | 0.712 | 5.628 |
| wcusum | reset | e0.45 | 6 | 0.283 | 1.601 |

Estimated-label accuracy:

| tau_source | phase | W0 | W1 | e0.45 |
|---|---|---|---|---|
| bocpd | random | 0.107 | 0.12 | 0.581 |
| bocpd | reset | 0.1 | 0.115 | 0.582 |
| oracle | random | 0.092 | 0.115 | 0.563 |
| oracle | reset | 0.092 | 0.113 | 0.546 |
| wcusum | random | 0.093 | 0.11 | 0.638 |
| wcusum | reset | 0.093 | 0.114 | 0.65 |

Detection and cost per stream:

| tau_source | local | phase | n_true | n_detected | detected_within2 | false_alarm_share | wall_s | local_s | heads_s | n_heads | archive_mb |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bocpd | B-BRPC-F | random | 79 | 166.57 | 0.84 | 0.47 | 32.89 | 25.2 | 0 | 0 | 8.75 |
| bocpd | B-BRPC-F | reset | 79 | 165.83 | 0.84 | 0.47 | 32.72 | 25.33 | 0 | 0 | 8.75 |
| bocpd | PS-B-BRPC-F | random | 79 | 166.13 | 0.86 | 0.48 | 173.48 | 28.44 | 129.9 | 15 | 82.6 |
| bocpd | PS-B-BRPC-F | reset | 79 | 165.07 | 0.84 | 0.49 | 173.76 | 28.65 | 130.31 | 15 | 83.43 |
| none | BRPC-F | random | 79 | 0 | 0 |  | 7.6 | 3.48 | 0 | 0 | 8.75 |
| none | BRPC-F | reset | 79 | 0 | 0 |  | 7.19 | 3.5 | 0 | 0 | 8.75 |
| oracle | Oracle-BRPC-F | random | 79 | 79 | 1 | 0 | 8.65 | 4.48 | 0 | 0 | 8.75 |
| oracle | Oracle-BRPC-F | reset | 79 | 79 | 1 | 0 | 8.31 | 4.47 | 0 | 0 | 8.75 |
| oracle | PS-Oracle-BRPC-F | random | 79 | 79 | 1 | 0 | 149.66 | 5.18 | 134.93 | 15 | 70.72 |
| oracle | PS-Oracle-BRPC-F | reset | 79 | 79 | 1 | 0 | 150.09 | 5.2 | 135.72 | 15 | 71.33 |
| wcusum | C-BRPC-F | random | 79 | 160.2 | 0.62 | 0.56 | 9.85 | 5.66 | 0 | 0 | 8.75 |
| wcusum | C-BRPC-F | reset | 79 | 158.83 | 0.61 | 0.56 | 9.53 | 5.68 | 0 | 0 | 8.75 |
| wcusum | PS-C-BRPC-F | random | 79 | 157.8 | 0.64 | 0.55 | 116.73 | 6.37 | 99.76 | 15 | 77.26 |
| wcusum | PS-C-BRPC-F | reset | 79 | 155.37 | 0.64 | 0.55 | 118.32 | 6.34 | 101.74 | 15 | 76.66 |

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
