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

| tau_source | phase | all | revisit | first | firstk | confusable |
|---|---|---|---|---|---|---|
| oracle | random | +2.938 [+1.906, +3.970] | +3.377 [+2.349, +4.405] | -0.185 [-2.401, +2.031] | +3.652 [+2.494, +4.810] | +3.041 [+1.839, +4.244] |
| oracle | reset | +2.460 [+1.578, +3.342] | +2.883 [+1.848, +3.918] | -0.597 [-1.988, +0.794] | +3.252 [+2.659, +3.844] | +2.857 [+1.903, +3.811] |
| wcusum | random | +5.155 [+4.448, +5.863] | +5.994 [+5.247, +6.741] | -0.715 [-2.133, +0.702] | +4.114 [+3.319, +4.908] | +4.796 [+4.015, +5.578] |
| wcusum | reset | +5.140 [+4.418, +5.862] | +5.810 [+4.975, +6.646] | +0.488 [-0.852, +1.827] | +3.746 [+2.962, +4.530] | +5.070 [+4.020, +6.119] |
| bocpd | random | +4.299 [+3.801, +4.797] | +4.683 [+4.156, +5.210] | +1.648 [+0.897, +2.399] | +2.681 [+2.256, +3.106] | +3.915 [+3.264, +4.567] |
| bocpd | reset | +4.329 [+3.900, +4.758] | +4.699 [+4.237, +5.160] | +1.801 [+1.004, +2.598] | +2.519 [+2.208, +2.830] | +4.060 [+3.500, +4.621] |

The same comparison with the score of every forecast clipped below at -30 (`ls_joint_clip`), which removes the influence of
the catastrophic forecasts:

| tau_source | phase | all | revisit | first | firstk | confusable |
|---|---|---|---|---|---|---|
| oracle | random | +1.6193 [+1.2789, +1.9596] | +1.9885 [+1.6291, +2.3480] | -0.9365 [-1.6765, -0.1965] | +2.4009 [+2.0212, +2.7807] | +1.7935 [+1.2755, +2.3115] |
| oracle | reset | +1.6674 [+1.3916, +1.9432] | +2.0029 [+1.6976, +2.3081] | -0.6925 [-1.3449, -0.0401] | +2.4824 [+2.2501, +2.7148] | +2.0262 [+1.4652, +2.5873] |
| wcusum | random | +2.1819 [+1.9211, +2.4427] | +2.5884 [+2.3097, +2.8671] | -0.6285 [-1.0726, -0.1844] | +2.3699 [+2.0766, +2.6633] | +2.3209 [+1.9355, +2.7063] |
| wcusum | reset | +2.1253 [+1.8507, +2.4000] | +2.5201 [+2.2231, +2.8171] | -0.6347 [-1.2035, -0.0659] | +2.2811 [+2.0038, +2.5584] | +2.4305 [+2.0119, +2.8490] |
| bocpd | random | +1.8738 [+1.7132, +2.0345] | +2.0736 [+1.9026, +2.2447] | +0.4983 [+0.3082, +0.6884] | +1.6199 [+1.4586, +1.7812] | +1.9401 [+1.7055, +2.1747] |
| bocpd | reset | +1.8883 [+1.7069, +2.0696] | +2.0863 [+1.8942, +2.2785] | +0.5110 [+0.2923, +0.7298] | +1.6429 [+1.4899, +1.7958] | +1.9748 [+1.7351, +2.2144] |

Against the repository's default (shared-discrepancy) variant with the same tau source:

| tau_source | phase | all | revisit | first |
|---|---|---|---|---|
| oracle | random | +2.806 [+1.791, +3.820] | +3.231 [+2.218, +4.243] | -0.223 [-2.432, +1.987] |
| oracle | reset | +2.461 [+1.577, +3.344] | +2.897 [+1.858, +3.936] | -0.686 [-2.044, +0.672] |
| wcusum | random | +3.482 [+2.724, +4.240] | +4.228 [+3.508, +4.947] | -1.820 [-3.562, -0.077] |
| wcusum | reset | +3.717 [+2.942, +4.492] | +4.320 [+3.443, +5.197] | -0.531 [-2.141, +1.080] |
| bocpd | random | +3.308 [+2.851, +3.765] | +3.642 [+3.181, +4.103] | +0.989 [+0.183, +1.795] |
| bocpd | reset | +3.191 [+2.702, +3.681] | +3.596 [+3.074, +4.118] | +0.372 [-0.372, +1.116] |

With the soft mixture M1 instead of the hard decision, against the same shared-discrepancy variants:

| tau_source | phase | all | revisit | first |
|---|---|---|---|---|
| oracle | random | +6.745 [+5.810, +7.681] | +7.000 [+6.022, +7.978] | +4.918 [+3.074, +6.763] |
| oracle | reset | +6.226 [+5.730, +6.723] | +6.497 [+5.933, +7.061] | +4.362 [+3.298, +5.425] |
| wcusum | random | +6.464 [+5.858, +7.069] | +6.985 [+6.361, +7.609] | +2.761 [+1.464, +4.058] |
| wcusum | reset | +6.470 [+5.839, +7.102] | +6.897 [+6.191, +7.602] | +3.441 [+1.979, +4.903] |
| bocpd | random | +3.897 [+3.473, +4.320] | +4.205 [+3.768, +4.642] | +1.755 [+1.003, +2.507] |
| bocpd | reset | +3.814 [+3.382, +4.247] | +4.175 [+3.709, +4.641] | +1.290 [+0.633, +1.946] |

Sanity checks from `summary/tables.md`: SR with recall switched off minus PS restart is +0.000 [+0.000, +0.000] in all six
cells, so the comparison is exact. PS restart and shared restart are close with oracle tau (-0.13 and 0.00) and PS is 1.0 to
1.7 nats behind with detected tau. `BRPC-F` without change detection is 25 to 37 nats behind SR.

### 3.2 The other metrics

Levels by method (means over the 30 seeds; lower is better for `crps`, `rmse_f` and `theta_err`). Phase `reset`:

| method | ls_joint | ls_joint_clip | crps | rmse_f | theta_err |
|---|---|---|---|---|---|
| BRPC-F | -43.30 | -18.75 | 0.3925 | 0.5374 | 1.433 |
| Oracle-BRPC-F | -15.20 | -9.96 | 0.2761 | 0.3650 | 0.263 |
| PS-Oracle-BRPC-F | -15.20 | -9.58 | 0.2656 | 0.3463 | 0.263 |
| SR-Oracle-BRPC-F | -12.74 | -7.91 | 0.2607 | 0.3463 | 0.381 |
| SR-Oracle-BRPC-F:M1 | -8.98 | -6.19 | 0.2412 | 0.3233 | 0.332 |
| C-BRPC-F | -16.16 | -10.20 | 0.2863 | 0.3796 | 0.245 |
| PS-C-BRPC-F | -17.58 | -10.08 | 0.2811 | 0.3661 | 0.248 |
| SR-C-BRPC-F | -12.44 | -7.96 | 0.2698 | 0.3657 | 0.355 |
| SR-C-BRPC-F:M1 | -9.69 | -6.63 | 0.2548 | 0.3477 | 0.316 |
| B-BRPC-F | -9.89 | -7.34 | 0.2890 | 0.3922 | 0.278 |
| PS-B-BRPC-F | -11.02 | -7.18 | 0.2832 | 0.3740 | 0.284 |
| SR-B-BRPC-F | -6.69 | -5.29 | 0.2773 | 0.3878 | 0.360 |
| SR-B-BRPC-F:M1 | -6.07 | -4.92 | 0.2617 | 0.3674 | 0.328 |

Phase `random`:

| method | ls_joint | ls_joint_clip | crps | rmse_f | theta_err |
|---|---|---|---|---|---|
| BRPC-F | -38.48 | -17.18 | 0.3728 | 0.5125 | 1.233 |
| Oracle-BRPC-F | -16.08 | -10.09 | 0.2785 | 0.3675 | 0.284 |
| PS-Oracle-BRPC-F | -16.21 | -9.76 | 0.2689 | 0.3497 | 0.284 |
| SR-Oracle-BRPC-F | -13.27 | -8.14 | 0.2633 | 0.3511 | 0.385 |
| SR-Oracle-BRPC-F:M1 | -9.34 | -6.31 | 0.2433 | 0.3272 | 0.332 |
| C-BRPC-F | -16.29 | -10.32 | 0.2882 | 0.3837 | 0.245 |
| PS-C-BRPC-F | -17.96 | -10.23 | 0.2827 | 0.3693 | 0.245 |
| SR-C-BRPC-F | -12.80 | -8.05 | 0.2750 | 0.3742 | 0.333 |
| SR-C-BRPC-F:M1 | -9.82 | -6.70 | 0.2583 | 0.3547 | 0.299 |
| B-BRPC-F | -10.07 | -7.39 | 0.2915 | 0.3967 | 0.283 |
| PS-B-BRPC-F | -11.06 | -7.20 | 0.2840 | 0.3769 | 0.289 |
| SR-B-BRPC-F | -6.76 | -5.33 | 0.2807 | 0.3925 | 0.423 |
| SR-B-BRPC-F:M1 | -6.18 | -4.95 | 0.2631 | 0.3698 | 0.364 |

Paired differences, SR (M0) minus PS restart. RMSE of the predictive mean against the noiseless curve:

| tau_source | phase | all | revisit | first | firstk | confusable |
|---|---|---|---|---|---|---|
| oracle | random | +0.0014 [-0.0062, +0.0089] | -0.0024 [-0.0105, +0.0058] | +0.0265 [+0.0117, +0.0412] | -0.0032 [-0.0120, +0.0056] | +0.0015 [-0.0100, +0.0131] |
| oracle | reset | +0.0000 [-0.0077, +0.0077] | -0.0044 [-0.0125, +0.0037] | +0.0308 [+0.0127, +0.0489] | -0.0059 [-0.0147, +0.0028] | -0.0007 [-0.0137, +0.0122] |
| wcusum | random | +0.0049 [-0.0030, +0.0128] | +0.0003 [-0.0079, +0.0086] | +0.0367 [+0.0223, +0.0511] | -0.0032 [-0.0113, +0.0049] | +0.0034 [-0.0087, +0.0154] |
| wcusum | reset | -0.0004 [-0.0088, +0.0080] | -0.0058 [-0.0146, +0.0030] | +0.0372 [+0.0217, +0.0526] | -0.0063 [-0.0153, +0.0027] | +0.0007 [-0.0136, +0.0150] |
| bocpd | random | +0.0157 [+0.0049, +0.0265] | +0.0132 [+0.0010, +0.0254] | +0.0325 [+0.0185, +0.0464] | +0.0154 [+0.0042, +0.0267] | +0.0160 [+0.0008, +0.0311] |
| bocpd | reset | +0.0138 [+0.0038, +0.0237] | +0.0116 [+0.0008, +0.0224] | +0.0281 [+0.0159, +0.0403] | +0.0107 [-0.0002, +0.0217] | +0.0141 [-0.0022, +0.0303] |

CRPS:

| tau_source | phase | all | revisit | first | firstk | confusable |
|---|---|---|---|---|---|---|
| oracle | random | -0.0056 [-0.0099, -0.0013] | -0.0080 [-0.0125, -0.0035] | +0.0110 [+0.0021, +0.0199] | -0.0098 [-0.0150, -0.0046] | -0.0053 [-0.0117, +0.0010] |
| oracle | reset | -0.0049 [-0.0093, -0.0006] | -0.0078 [-0.0122, -0.0034] | +0.0151 [+0.0040, +0.0262] | -0.0099 [-0.0146, -0.0052] | -0.0067 [-0.0141, +0.0007] |
| wcusum | random | -0.0078 [-0.0119, -0.0036] | -0.0113 [-0.0156, -0.0070] | +0.0172 [+0.0091, +0.0253] | -0.0116 [-0.0158, -0.0073] | -0.0082 [-0.0147, -0.0017] |
| wcusum | reset | -0.0113 [-0.0159, -0.0068] | -0.0151 [-0.0201, -0.0100] | +0.0147 [+0.0061, +0.0233] | -0.0135 [-0.0184, -0.0085] | -0.0115 [-0.0186, -0.0044] |
| bocpd | random | -0.0033 [-0.0085, +0.0019] | -0.0057 [-0.0115, +0.0001] | +0.0135 [+0.0054, +0.0216] | -0.0026 [-0.0082, +0.0030] | -0.0032 [-0.0108, +0.0044] |
| bocpd | reset | -0.0058 [-0.0109, -0.0007] | -0.0080 [-0.0136, -0.0024] | +0.0088 [+0.0017, +0.0159] | -0.0060 [-0.0118, -0.0003] | -0.0062 [-0.0142, +0.0017] |

Absolute error of the posterior mean of theta against theta* (the L2 projection of the true curve):

| tau_source | phase | all | revisit | first | firstk | confusable |
|---|---|---|---|---|---|---|
| oracle | random | +0.1003 [+0.0503, +0.1503] | +0.1117 [+0.0567, +0.1667] | +0.0198 [-0.0508, +0.0903] | +0.1094 [+0.0594, +0.1595] | +0.1059 [+0.0311, +0.1807] |
| oracle | reset | +0.1181 [+0.0773, +0.1589] | +0.1221 [+0.0820, +0.1623] | +0.0879 [+0.0104, +0.1655] | +0.1272 [+0.0882, +0.1662] | +0.1283 [+0.0716, +0.1851] |
| wcusum | random | +0.0881 [+0.0539, +0.1223] | +0.0930 [+0.0583, +0.1277] | +0.0568 [-0.0017, +0.1154] | +0.0873 [+0.0558, +0.1189] | +0.0788 [+0.0383, +0.1193] |
| wcusum | reset | +0.1069 [+0.0681, +0.1457] | +0.1167 [+0.0755, +0.1579] | +0.0399 [-0.0012, +0.0811] | +0.0983 [+0.0612, +0.1354] | +0.1262 [+0.0771, +0.1753] |
| bocpd | random | +0.1338 [+0.0894, +0.1782] | +0.1407 [+0.0959, +0.1855] | +0.0877 [+0.0179, +0.1575] | +0.1335 [+0.0876, +0.1794] | +0.1287 [+0.0703, +0.1870] |
| bocpd | reset | +0.0761 [+0.0369, +0.1153] | +0.0866 [+0.0460, +0.1271] | +0.0035 [-0.0478, +0.0548] | +0.0737 [+0.0345, +0.1128] | +0.0733 [+0.0173, +0.1293] |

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

| tau_source | phase | mix | pos1_revisit | pos1_first | firstk_revisit | firstk_first | late_revisit | late_first |
|---|---|---|---|---|---|---|---|---|
| oracle | random | M0 | +8.57 [+4.06, +13.09] | +3.73 [-4.81, +12.27] | +4.32 [+3.19, +5.45] | -1.02 [-3.67, +1.63] | +1.05 [-0.30, +2.39] | +0.32 [-1.96, +2.60] |
| oracle | random | M1 | +24.34 [+20.48, +28.19] | +14.50 [+7.43, +21.56] | +6.41 [+5.39, +7.43] | +4.50 [+2.98, +6.01] | +4.98 [+3.97, +5.98] | +4.04 [+1.80, +6.27] |
| oracle | reset | M0 | +9.90 [+5.51, +14.29] | +1.42 [-8.08, +10.93] | +3.80 [+3.11, +4.50] | -0.63 [-1.80, +0.54] | +0.37 [-1.07, +1.82] | -1.02 [-2.82, +0.79] |
| oracle | reset | M1 | +23.89 [+20.53, +27.24] | +17.28 [+11.87, +22.69] | +5.66 [+5.13, +6.19] | +3.65 [+2.65, +4.65] | +4.41 [+3.86, +4.95] | +3.37 [+2.11, +4.63] |
| wcusum | random | M0 | +34.26 [+30.16, +38.36] | +12.27 [+4.46, +20.07] | +4.94 [+4.11, +5.76] | -1.66 [-2.98, -0.34] | +2.10 [+1.41, +2.79] | -1.79 [-3.53, -0.06] |
| wcusum | random | M1 | +40.46 [+36.14, +44.77] | +21.74 [+16.34, +27.15] | +7.57 [+6.99, +8.14] | +2.64 [+1.94, +3.34] | +4.36 [+3.77, +4.96] | +2.41 [+1.08, +3.75] |
| wcusum | reset | M0 | +35.49 [+29.83, +41.15] | +16.38 [+8.63, +24.13] | +4.30 [+3.43, +5.16] | -0.10 [-1.71, +1.52] | +2.29 [+1.30, +3.27] | -1.46 [-2.88, -0.05] |
| wcusum | reset | M1 | +40.91 [+35.30, +46.52] | +24.31 [+18.52, +30.10] | +6.82 [+6.22, +7.42] | +3.62 [+2.26, +4.97] | +4.37 [+3.65, +5.09] | +2.48 [+1.60, +3.35] |
| bocpd | random | M0 | +28.11 [+23.80, +32.42] | +15.17 [+6.09, +24.25] | +2.97 [+2.49, +3.45] | +0.65 [+0.12, +1.18] | +2.69 [+2.24, +3.14] | +0.81 [+0.32, +1.30] |
| bocpd | random | M1 | +30.67 [+26.32, +35.01] | +17.11 [+8.44, +25.78] | +3.38 [+2.90, +3.85] | +1.44 [+0.94, +1.94] | +3.10 [+2.66, +3.55] | +1.37 [+0.94, +1.79] |
| bocpd | reset | M0 | +30.98 [+26.09, +35.87] | +17.63 [+9.80, +25.46] | +2.75 [+2.41, +3.08] | +0.92 [+0.26, +1.58] | +2.54 [+2.16, +2.92] | +0.53 [+0.05, +1.01] |
| bocpd | reset | M1 | +33.35 [+28.74, +37.95] | +19.39 [+11.92, +26.86] | +3.21 [+2.89, +3.53] | +1.82 [+1.32, +2.32] | +2.96 [+2.58, +3.33] | +1.27 [+0.95, +1.58] |

The same with the clipped score, oracle tau only (the other tau sources are in `summary/tables.md`):

| tau_source | phase | mix | pos1_revisit | pos1_first | firstk_revisit | firstk_first | late_revisit | late_first |
|---|---|---|---|---|---|---|---|---|
| oracle | random | M0 | +1.65 [+1.12, +2.18] | +0.30 [-0.61, +1.22] | +2.88 [+2.49, +3.28] | -0.98 [-1.89, -0.06] | +0.78 [+0.33, +1.23] | -1.12 [-1.92, -0.33] |
| oracle | random | M1 | +3.66 [+3.27, +4.06] | +1.83 [+1.20, +2.47] | +4.02 [+3.65, +4.40] | +2.17 [+1.65, +2.70] | +3.14 [+2.78, +3.49] | +1.74 [+1.11, +2.37] |
| oracle | reset | M0 | +1.51 [+1.00, +2.02] | -0.22 [-1.13, +0.69] | +2.93 [+2.67, +3.20] | -0.67 [-1.32, -0.03] | +0.85 [+0.39, +1.31] | -0.82 [-1.64, -0.01] |
| oracle | reset | M1 | +3.53 [+3.13, +3.92] | +1.92 [+1.29, +2.55] | +3.93 [+3.72, +4.15] | +2.26 [+1.83, +2.69] | +3.09 [+2.85, +3.32] | +2.05 [+1.53, +2.57] |

And for the RMSE against the noiseless curve (negative is better), oracle tau only:

| tau_source | phase | mix | pos1_revisit | pos1_first | firstk_revisit | firstk_first | late_revisit | late_first |
|---|---|---|---|---|---|---|---|---|
| oracle | random | M0 | -0.0094 [-0.0183, -0.0005] | +0.0034 [-0.0157, +0.0226] | -0.0096 [-0.0189, -0.0003] | +0.0413 [+0.0232, +0.0593] | +0.0105 [+0.0001, +0.0209] | +0.0121 [-0.0052, +0.0293] |
| oracle | random | M1 | -0.0137 [-0.0206, -0.0069] | +0.0011 [-0.0136, +0.0159] | -0.0277 [-0.0345, -0.0208] | -0.0075 [-0.0158, +0.0008] | -0.0211 [-0.0273, -0.0150] | -0.0168 [-0.0282, -0.0054] |
| oracle | reset | M0 | -0.0124 [-0.0227, -0.0022] | -0.0120 [-0.0299, +0.0059] | -0.0123 [-0.0215, -0.0031] | +0.0386 [+0.0223, +0.0550] | +0.0080 [-0.0028, +0.0188] | +0.0273 [+0.0014, +0.0533] |
| oracle | reset | M1 | -0.0189 [-0.0259, -0.0118] | -0.0150 [-0.0260, -0.0039] | -0.0278 [-0.0347, -0.0210] | -0.0087 [-0.0175, +0.0001] | -0.0212 [-0.0263, -0.0161] | -0.0192 [-0.0305, -0.0078] |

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

| tau_source | phase | subset | share of forecasts | M0 ls_joint | M1 ls_joint | M0 ls_joint_clip | M1 ls_joint_clip | M0 rmse_f | M1 rmse_f |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | undetected | 0.071 | +8.02 [+3.60, +12.44] | +23.21 [+19.62, +26.81] | +1.49 [+1.01, +1.98] | +3.46 [+3.10, +3.81] | -0.0079 [-0.0162, +0.0004] | -0.0120 [-0.0183, -0.0057] |
| oracle | random | after_change | 0.929 | +2.56 [+1.46, +3.66] | +5.64 [+4.67, +6.61] | +1.63 [+1.27, +1.99] | +3.45 [+3.11, +3.79] | +0.0020 [-0.0060, +0.0101] | -0.0233 [-0.0286, -0.0180] |
| oracle | reset | undetected | 0.071 | +8.94 [+5.19, +12.68] | +23.13 [+20.28, +25.99] | +1.31 [+0.84, +1.79] | +3.34 [+3.00, +3.69] | -0.0124 [-0.0217, -0.0031] | -0.0184 [-0.0246, -0.0123] |
| oracle | reset | after_change | 0.929 | +1.96 [+1.17, +2.76] | +4.94 [+4.47, +5.40] | +1.69 [+1.42, +1.97] | +3.39 [+3.20, +3.58] | +0.0010 [-0.0071, +0.0090] | -0.0233 [-0.0284, -0.0182] |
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

| tau_source | phase | setting | all | first |
|---|---|---|---|---|
| oracle | random | e0.45 (eps=0.45) | +2.590 [+1.764, +3.416] | -1.054 [-2.997, +0.889] |
| oracle | random | e0.3 (eps=0.3) | +1.313 [+0.757, +1.870] | -0.581 [-1.262, +0.100] |
| oracle | random | default (eps=0.6) | +2.938 [+1.906, +3.970] | -0.185 [-2.401, +2.031] |
| oracle | reset | e0.45 (eps=0.45) | +2.028 [+1.225, +2.832] | -0.023 [-1.066, +1.021] |
| oracle | reset | e0.3 (eps=0.3) | +1.376 [+0.847, +1.904] | +0.242 [-0.351, +0.835] |
| oracle | reset | default (eps=0.6) | +2.460 [+1.578, +3.342] | -0.597 [-1.988, +0.794] |
| wcusum | random | e0.45 (eps=0.45) | +5.046 [+4.534, +5.559] | +0.499 [-0.548, +1.545] |
| wcusum | random | e0.3 (eps=0.3) | +2.412 [+2.059, +2.766] | +0.115 [-0.490, +0.721] |
| wcusum | random | default (eps=0.6) | +5.155 [+4.448, +5.863] | -0.715 [-2.133, +0.702] |
| wcusum | reset | e0.45 (eps=0.45) | +5.284 [+4.845, +5.724] | +1.516 [+0.518, +2.513] |
| wcusum | reset | e0.3 (eps=0.3) | +2.681 [+2.344, +3.019] | +0.351 [-0.270, +0.973] |
| wcusum | reset | default (eps=0.6) | +5.140 [+4.418, +5.862] | +0.488 [-0.852, +1.827] |
| bocpd | random | e0.45 (eps=0.45) | +4.600 [+4.171, +5.028] | +1.753 [+1.211, +2.296] |
| bocpd | random | e0.3 (eps=0.3) | +3.411 [+3.044, +3.779] | +1.146 [+0.595, +1.696] |
| bocpd | random | default (eps=0.6) | +4.299 [+3.801, +4.797] | +1.648 [+0.897, +2.399] |
| bocpd | reset | e0.45 (eps=0.45) | +4.751 [+4.434, +5.068] | +2.365 [+1.679, +3.051] |
| bocpd | reset | e0.3 (eps=0.3) | +3.496 [+3.185, +3.807] | +1.286 [+0.744, +1.828] |
| bocpd | reset | default (eps=0.6) | +4.329 [+3.900, +4.758] | +1.801 [+1.004, +2.598] |

RMSE against the noiseless curve (negative is better):

| tau_source | phase | setting | all | first |
|---|---|---|---|---|
| oracle | random | e0.45 (eps=0.45) | -0.0070 [-0.0153, +0.0013] | +0.0128 [-0.0039, +0.0295] |
| oracle | random | e0.3 (eps=0.3) | -0.0062 [-0.0121, -0.0003] | +0.0051 [-0.0012, +0.0113] |
| oracle | random | default (eps=0.6) | +0.0014 [-0.0062, +0.0089] | +0.0265 [+0.0117, +0.0412] |
| oracle | reset | e0.45 (eps=0.45) | -0.0038 [-0.0120, +0.0044] | +0.0184 [+0.0050, +0.0317] |
| oracle | reset | e0.3 (eps=0.3) | -0.0068 [-0.0128, -0.0008] | -0.0016 [-0.0088, +0.0056] |
| oracle | reset | default (eps=0.6) | +0.0000 [-0.0077, +0.0077] | +0.0308 [+0.0127, +0.0489] |
| wcusum | random | e0.45 (eps=0.45) | -0.0124 [-0.0190, -0.0058] | +0.0182 [+0.0055, +0.0309] |
| wcusum | random | e0.3 (eps=0.3) | -0.0062 [-0.0105, -0.0018] | +0.0055 [-0.0017, +0.0127] |
| wcusum | random | default (eps=0.6) | +0.0049 [-0.0030, +0.0128] | +0.0367 [+0.0223, +0.0511] |
| wcusum | reset | e0.45 (eps=0.45) | -0.0131 [-0.0194, -0.0069] | +0.0165 [+0.0058, +0.0272] |
| wcusum | reset | e0.3 (eps=0.3) | -0.0070 [-0.0107, -0.0034] | +0.0108 [+0.0029, +0.0187] |
| wcusum | reset | default (eps=0.6) | -0.0004 [-0.0088, +0.0080] | +0.0372 [+0.0217, +0.0526] |
| bocpd | random | e0.45 (eps=0.45) | -0.0197 [-0.0273, -0.0121] | +0.0084 [-0.0017, +0.0184] |
| bocpd | random | e0.3 (eps=0.3) | -0.0151 [-0.0213, -0.0089] | +0.0007 [-0.0042, +0.0056] |
| bocpd | random | default (eps=0.6) | +0.0157 [+0.0049, +0.0265] | +0.0325 [+0.0185, +0.0464] |
| bocpd | reset | e0.45 (eps=0.45) | -0.0217 [-0.0281, -0.0152] | +0.0069 [-0.0038, +0.0176] |
| bocpd | reset | e0.3 (eps=0.3) | -0.0136 [-0.0183, -0.0090] | +0.0004 [-0.0055, +0.0062] |
| bocpd | reset | default (eps=0.6) | +0.0138 [+0.0038, +0.0237] | +0.0281 [+0.0159, +0.0403] |

Theta error:

| tau_source | phase | setting | all | first |
|---|---|---|---|---|
| oracle | random | e0.45 (eps=0.45) | +0.0761 [+0.0297, +0.1225] | +0.0076 [-0.0555, +0.0706] |
| oracle | random | e0.3 (eps=0.3) | +0.0197 [-0.0093, +0.0487] | +0.0175 [-0.0020, +0.0370] |
| oracle | random | default (eps=0.6) | +0.1003 [+0.0503, +0.1503] | +0.0198 [-0.0508, +0.0903] |
| oracle | reset | e0.45 (eps=0.45) | +0.0908 [+0.0449, +0.1367] | +0.0487 [-0.0013, +0.0987] |
| oracle | reset | e0.3 (eps=0.3) | +0.0216 [-0.0111, +0.0543] | +0.0057 [-0.0171, +0.0285] |
| oracle | reset | default (eps=0.6) | +0.1181 [+0.0773, +0.1589] | +0.0879 [+0.0104, +0.1655] |
| wcusum | random | e0.45 (eps=0.45) | +0.0821 [+0.0534, +0.1109] | +0.0443 [+0.0040, +0.0846] |
| wcusum | random | e0.3 (eps=0.3) | +0.0318 [+0.0121, +0.0515] | +0.0235 [-0.0004, +0.0474] |
| wcusum | random | default (eps=0.6) | +0.0881 [+0.0539, +0.1223] | +0.0568 [-0.0017, +0.1154] |
| wcusum | reset | e0.45 (eps=0.45) | +0.1073 [+0.0774, +0.1372] | +0.0418 [+0.0051, +0.0784] |
| wcusum | reset | e0.3 (eps=0.3) | +0.0340 [+0.0165, +0.0515] | +0.0255 [+0.0006, +0.0503] |
| wcusum | reset | default (eps=0.6) | +0.1069 [+0.0681, +0.1457] | +0.0399 [-0.0012, +0.0811] |
| bocpd | random | e0.45 (eps=0.45) | +0.1169 [+0.0838, +0.1500] | +0.0592 [+0.0183, +0.1002] |
| bocpd | random | e0.3 (eps=0.3) | +0.0729 [+0.0472, +0.0986] | +0.0404 [+0.0158, +0.0649] |
| bocpd | random | default (eps=0.6) | +0.1338 [+0.0894, +0.1782] | +0.0877 [+0.0179, +0.1575] |
| bocpd | reset | e0.45 (eps=0.45) | +0.0905 [+0.0617, +0.1194] | +0.0306 [-0.0034, +0.0647] |
| bocpd | reset | e0.3 (eps=0.3) | +0.0619 [+0.0401, +0.0837] | +0.0127 [-0.0041, +0.0295] |
| bocpd | reset | default (eps=0.6) | +0.0761 [+0.0369, +0.1153] | +0.0035 [-0.0478, +0.0548] |

With the hard decision, eps = 0.45 has the same log score as the selected setting (differences between -0.4 and +0.4), a
better RMSE than PS restart in every cell (0.004 to 0.022, the two oracle intervals include zero) where the selected
setting has none, and a smaller first-visit cost in RMSE (0.007 to 0.018 against 0.027 to 0.037) and in the clipped score,
though not in the raw score. eps = 0.3 keeps about half of the log-score gain with oracle and wCUSUM tau, costs little or
nothing on first visits and leaves theta almost alone with oracle tau (+0.02).

The same two settings with the soft mixture M1 (eps = 0.3 is in `summary/tables.md`). Joint log score:

| tau_source | phase | setting | all | first |
|---|---|---|---|---|
| oracle | random | e0.45 (eps=0.45) | +6.203 [+5.294, +7.111] | +2.882 [+1.883, +3.881] |
| oracle | random | default (eps=0.6) | +6.877 [+5.937, +7.818] | +4.956 [+3.121, +6.792] |
| oracle | reset | e0.45 (eps=0.45) | +5.795 [+5.267, +6.323] | +3.388 [+2.457, +4.320] |
| oracle | reset | default (eps=0.6) | +6.225 [+5.734, +6.717] | +4.451 [+3.391, +5.510] |
| wcusum | random | e0.45 (eps=0.45) | +7.430 [+6.921, +7.939] | +3.636 [+3.149, +4.123] |
| wcusum | random | default (eps=0.6) | +8.137 [+7.581, +8.693] | +3.865 [+2.973, +4.758] |
| wcusum | reset | e0.45 (eps=0.45) | +7.432 [+6.972, +7.891] | +4.147 [+3.222, +5.071] |
| wcusum | reset | default (eps=0.6) | +7.894 [+7.340, +8.447] | +4.459 [+3.465, +5.453] |
| bocpd | random | e0.45 (eps=0.45) | +5.103 [+4.675, +5.531] | +2.702 [+2.156, +3.249] |
| bocpd | random | default (eps=0.6) | +4.888 [+4.418, +5.358] | +2.414 [+1.729, +3.099] |
| bocpd | reset | e0.45 (eps=0.45) | +5.178 [+4.834, +5.521] | +2.921 [+2.266, +3.576] |
| bocpd | reset | default (eps=0.6) | +4.952 [+4.558, +5.346] | +2.719 [+2.004, +3.433] |

RMSE against the noiseless curve:

| tau_source | phase | setting | all | first |
|---|---|---|---|---|
| oracle | random | e0.45 (eps=0.45) | -0.0257 [-0.0311, -0.0202] | -0.0101 [-0.0169, -0.0032] |
| oracle | random | default (eps=0.6) | -0.0225 [-0.0274, -0.0176] | -0.0106 [-0.0189, -0.0022] |
| oracle | reset | e0.45 (eps=0.45) | -0.0241 [-0.0286, -0.0195] | -0.0100 [-0.0177, -0.0023] |
| oracle | reset | default (eps=0.6) | -0.0230 [-0.0277, -0.0182] | -0.0129 [-0.0210, -0.0047] |
| wcusum | random | e0.45 (eps=0.45) | -0.0238 [-0.0280, -0.0197] | -0.0071 [-0.0132, -0.0009] |
| wcusum | random | default (eps=0.6) | -0.0146 [-0.0194, -0.0098] | -0.0044 [-0.0123, +0.0035] |
| wcusum | reset | e0.45 (eps=0.45) | -0.0253 [-0.0295, -0.0211] | -0.0078 [-0.0133, -0.0024] |
| wcusum | reset | default (eps=0.6) | -0.0184 [-0.0238, -0.0129] | -0.0026 [-0.0078, +0.0026] |
| bocpd | random | e0.45 (eps=0.45) | -0.0251 [-0.0299, -0.0202] | -0.0102 [-0.0162, -0.0041] |
| bocpd | random | default (eps=0.6) | -0.0071 [-0.0138, -0.0003] | -0.0014 [-0.0089, +0.0060] |
| bocpd | reset | e0.45 (eps=0.45) | -0.0254 [-0.0301, -0.0207] | -0.0092 [-0.0150, -0.0035] |
| bocpd | reset | default (eps=0.6) | -0.0066 [-0.0131, -0.0001] | -0.0024 [-0.0084, +0.0037] |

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

| tau_source | phase | median PS | median SR | mean PS | of which from low forecasts PS | mean SR | of which from low forecasts SR |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.052 | 0.052 | 0.285 | 0.174 | 0.385 | 0.289 |
| oracle | reset | 0.049 | 0.049 | 0.262 | 0.153 | 0.38 | 0.287 |
| wcusum | random | 0.049 | 0.043 | 0.245 | 0.129 | 0.333 | 0.233 |
| wcusum | reset | 0.047 | 0.043 | 0.248 | 0.135 | 0.354 | 0.259 |
| bocpd | random | 0.05 | 0.048 | 0.288 | 0.18 | 0.421 | 0.336 |
| bocpd | reset | 0.048 | 0.044 | 0.284 | 0.177 | 0.359 | 0.267 |

| tau_source | phase | theta_err PS | theta_err SR | SR - PS | part: only SR low | part: only PS low | part: same state |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.285 | 0.385 | +0.100 [+0.050, +0.150] | +0.220 [+0.166, +0.273] | -0.121 [-0.145, -0.098] | +0.002 [-0.001, +0.005] |
| oracle | reset | 0.262 | 0.38 | +0.118 [+0.077, +0.159] | +0.219 [+0.180, +0.258] | -0.102 [-0.118, -0.085] | +0.001 [-0.001, +0.003] |
| wcusum | random | 0.245 | 0.333 | +0.088 [+0.054, +0.122] | +0.165 [+0.128, +0.203] | -0.081 [-0.093, -0.068] | +0.004 [+0.001, +0.006] |
| wcusum | reset | 0.248 | 0.354 | +0.107 [+0.068, +0.146] | +0.182 [+0.142, +0.223] | -0.080 [-0.091, -0.068] | +0.004 [+0.003, +0.006] |
| bocpd | random | 0.288 | 0.421 | +0.134 [+0.089, +0.178] | +0.220 [+0.180, +0.260] | -0.091 [-0.106, -0.076] | +0.005 [+0.003, +0.006] |
| bocpd | reset | 0.284 | 0.359 | +0.076 [+0.037, +0.115] | +0.161 [+0.122, +0.200] | -0.090 [-0.103, -0.077] | +0.005 [+0.004, +0.006] |

| tau_source | phase | low PS | low SR | theta_hat<0 PS | theta_hat<0 SR | neither low: share | neither low: theta_err PS | neither low: theta_err SR | neither low: SR - PS |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.088 | 0.141 | 0.04 | 0.11 | 0.794 | 0.112 | 0.111 | -0.0005 [-0.0032, +0.0023] |
| oracle | reset | 0.079 | 0.138 | 0.035 | 0.104 | 0.806 | 0.108 | 0.108 | -0.0005 [-0.0033, +0.0024] |
| wcusum | random | 0.068 | 0.115 | 0.028 | 0.097 | 0.841 | 0.112 | 0.114 | +0.0020 [-0.0013, +0.0053] |
| wcusum | reset | 0.069 | 0.123 | 0.029 | 0.105 | 0.833 | 0.107 | 0.109 | +0.0019 [+0.0002, +0.0036] |
| bocpd | random | 0.095 | 0.167 | 0.039 | 0.143 | 0.782 | 0.102 | 0.102 | +0.0005 [-0.0007, +0.0016] |
| bocpd | reset | 0.093 | 0.132 | 0.036 | 0.109 | 0.817 | 0.104 | 0.105 | +0.0013 [+0.0001, +0.0024] |

The difference SR - PS is the forecasts on which only SR is low, minus those on which only PS restart is low. Forecasts on
which both are in the same state contribute +0.001 to +0.005. Where neither is low (78 to 84% of the forecasts) the two
errors differ by at most 0.002. PS restart's own level is also mostly this: 53 to 63% of its mean error comes from its
7 to 10% of low forecasts.

**Where the second mode comes from.** The repository's particle filter weights a particle by how well the simulator alone
fits the batch (the weights are discrepancy-free), with sd `sigma_eps` = 0.05, so a single batch decides where the
particles go. The simulator-only fit has more than one minimum in theta. In 45% of the 300 regimes of the test seeds the
best negative theta (median -1.02) fits the full interval better than theta*, which is searched inside [0, 3] only; the
median ratio of the two RMS misfits is 1.02. And a batch that covers only [0, 0.5] usually prefers a theta far from theta*:

| batch design | batches | share_far |
|---|---|---|
| full | 33634 | 0.036 |
| half [0.00, 0.50] | 11148 | 0.597 |
| half [0.25, 0.75] | 11071 | 0.001 |
| half [0.50, 1.00] | 11333 | 0.015 |

The filter's random walk has no bounds, so particles that start near 0 leave the prior range: theta_hat is negative on
3 to 4% of PS restart's forecasts and on 10 to 14% of SR's.

**Why SR is there more often (oracle tau).** PS restart is exposed once per segment. Its particles cover [0, 3] only at
its first batch; after that they sit within about 0.1 of each other and cannot cross to the other mode. A PS restart
learner that is low at forecast position 2 is still low at position 8 in 99.3% of the segments, and one that is not low
at position 2 is low at position 8 in 0.1%. So its state is fixed by the design of the segment's first batch. SR's
recalled learner is rebuilt from the pooled checkpoints at each of the m = 6 search steps, so it is exposed six times,
and the batch of the last rebuild fixes its state for the rest of the segment.

| conditioning batch | its design | forecasts | low_PS | low_SR |
|---|---|---|---|---|
| first batch of the segment | full | 16426 | 0.032 | 0.129 |
| first batch of the segment | half [0.00, 0.50] | 5692 | 0.368 | 0.141 |
| first batch of the segment | half [0.25, 0.75] | 5591 | 0.004 | 0.138 |
| first batch of the segment | half [0.50, 1.00] | 5443 | 0.014 | 0.127 |
| batch 6 of the segment (last rebuild) | full | 16434 | 0.082 | 0.068 |
| batch 6 of the segment (last rebuild) | half [0.00, 0.50] | 5726 | 0.081 | 0.435 |
| batch 6 of the segment (last rebuild) | half [0.25, 0.75] | 5874 | 0.082 | 0.117 |
| batch 6 of the segment (last rebuild) | half [0.50, 1.00] | 5552 | 0.085 | 0.023 |

| forecast position | low_PS after another design | low_PS after half [0.00, 0.50] | low_SR after another design | low_SR after half [0.00, 0.50] |
|---|---|---|---|---|
| 2 | 0.023 | 0.387 | 0.069 | 0.679 |
| 3 | 0.084 | 0.089 | 0.064 | 0.574 |
| 4 | 0.085 | 0.084 | 0.08 | 0.554 |
| 5 | 0.088 | 0.069 | 0.073 | 0.499 |
| 6 | 0.086 | 0.078 | 0.077 | 0.506 |
| 7 | 0.084 | 0.087 | 0.068 | 0.446 |
| 8 | 0.086 | 0.081 | 0.132 | 0.134 |
| 9 | 0.084 | 0.076 | 0.132 | 0.143 |

A rerun of six streams with logging of the particle sets shows the route directly. The archive is the local learner's
history, of which about 8% is low, so a pool of up to 32 entrances often holds a low one. The rebuilt learner ends low
only when its pool held a low entrance, and then almost always if the batch covers [0, 0.5]:

| design of the assimilated batch | pool | rebuilds | share_low_after_the_step | pooled_particles_low | median_ESS |
|---|---|---|---|---|---|
| full | holds a low entrance | 532 | 0.197 | 0.246 | 40.955 |
| full | no low entrance | 812 | 0 | 0 | 53.772 |
| half [0.00, 0.50] | holds a low entrance | 243 | 0.947 | 0.203 | 5.146 |
| half [0.00, 0.50] | no low entrance | 238 | 0 | 0 | 74.34 |
| half [0.25, 0.75] | holds a low entrance | 180 | 0.244 | 0.242 | 33.496 |
| half [0.25, 0.75] | no low entrance | 284 | 0 | 0 | 49.992 |
| half [0.50, 1.00] | holds a low entrance | 179 | 0.145 | 0.216 | 31.33 |
| half [0.50, 1.00] | no low entrance | 290 | 0 | 0 | 40.793 |

**What it is not.**

- Not a wrong recalled regime. SR is low more often than PS restart in every bin of the retrieval weight, also when more
  than 90% of the weight is on the true regime (11.4% against 9.1%). The excess is smallest there (2 points against 4 to
  8 in the other bins), which fits the pool mechanism: a pool concentrated on one regime holds fewer entrances. Where
  neither learner is low the errors are equal in every bin except the last, where SR's is 0.006 lower:

| weight on the true regime at the last search step | forecasts | low_PS | low_SR | theta_err_PS_neither_low | theta_err_SR_neither_low |
|---|---|---|---|---|---|
| (-0.01, 0.1] | 1753 | 0.078 | 0.137 | 0.105 | 0.106 |
| (0.1, 0.5] | 9049 | 0.085 | 0.164 | 0.106 | 0.105 |
| (0.5, 0.9] | 12875 | 0.08 | 0.124 | 0.102 | 0.101 |
| (0.9, 1.0] | 5302 | 0.091 | 0.114 | 0.106 | 0.1 |

- Not the phase mode or the phase gap: `reset` and `random` give the same shares and the same decomposition.
- Not false alarms: with detected tau the share of low forecasts rises in each of the three detection states, by about
  the same amount after a true change as after a false alarm, and by less before detection:

| tau_source | phase | detection state | share of forecasts | low PS | low SR |
|---|---|---|---|---|---|
| wcusum | random | after a false alarm | 0.449 | 0.067 | 0.123 |
| wcusum | random | after a true change | 0.261 | 0.069 | 0.126 |
| wcusum | random | before detection | 0.289 | 0.067 | 0.093 |
| wcusum | reset | after a false alarm | 0.447 | 0.072 | 0.134 |
| wcusum | reset | after a true change | 0.27 | 0.066 | 0.118 |
| wcusum | reset | before detection | 0.283 | 0.07 | 0.112 |
| bocpd | random | after a false alarm | 0.595 | 0.089 | 0.172 |
| bocpd | random | after a true change | 0.254 | 0.091 | 0.156 |
| bocpd | random | before detection | 0.151 | 0.12 | 0.169 |
| bocpd | reset | after a false alarm | 0.598 | 0.09 | 0.134 |
| bocpd | reset | after a true change | 0.253 | 0.087 | 0.125 |
| bocpd | reset | before detection | 0.149 | 0.115 | 0.137 |

- Not a loss of particle diversity. Both learners resample at every batch and have the same spread afterwards:

| stage | steps | ESS_recalled | ESS_local | theta_sd_recalled | theta_sd_local |
|---|---|---|---|---|---|
| after the search phase | 3724 | 38.215 | 37.514 | 0.1 | 0.1 |
| search phase (rebuilt each step) | 2758 | 43.94 | 27.413 | 0.1 | 0.1 |

**It costs forecast accuracy.** The discrepancy does not make the second mode harmless. Oracle tau (the other tau sources
are in `summary/theta_diag.md`):

| tau_source | phase | state | share | rmse_f PS | rmse_f SR | rmse_f SR - PS | ls_joint_clip PS | ls_joint_clip SR |
|---|---|---|---|---|---|---|---|---|
| oracle | random | neither low | 0.794 | 0.288 | 0.278 | -0.0102 [-0.0172, -0.0033] | -8.89 | -6.92 |
| oracle | random | only SR low | 0.118 | 0.354 | 0.544 | +0.1841 [+0.1482, +0.2199] | -9.57 | -9.25 |
| oracle | random | only PS low | 0.065 | 0.46 | 0.267 | -0.2033 [-0.2438, -0.1627] | -7.5 | -7.19 |
| oracle | random | both low | 0.024 | 0.499 | 0.504 | +0.0308 [-0.0076, +0.0693] | -7 | -7.17 |
| oracle | reset | neither low | 0.806 | 0.288 | 0.272 | -0.0159 [-0.0228, -0.0091] | -8.66 | -6.77 |
| oracle | reset | only SR low | 0.115 | 0.356 | 0.551 | +0.2007 [+0.1558, +0.2456] | -9.9 | -8.53 |
| oracle | reset | only PS low | 0.055 | 0.441 | 0.261 | -0.1821 [-0.2227, -0.1415] | -6.94 | -6.6 |
| oracle | reset | both low | 0.023 | 0.473 | 0.514 | +0.0555 [-0.0107, +0.1217] | -6.76 | -7.12 |

On the forecasts where only SR is low its RMSE is about 0.2 worse than PS restart's; where only PS restart is low the
reverse holds. Where neither is low, SR with the hard decision is 0.010 to 0.016 better in RMSE with oracle tau
(0.009 to 0.013 with wCUSUM tau, where one of the two intervals reaches zero; no difference with BOCPD tau). So the
statement of Section 3.2 that M0 does not improve the RMSE holds for the average, and the average hides a gain on about
80% of the forecasts and a loss on the forecasts where recall put the learner into the second mode. One reason the second mode forecasts badly: most low learners were
born on a [0, 0.5] batch, and the repository takes the support of a learner's discrepancy from its first batch, so the
discrepancy has no support on the other half of the interval (six logged streams):

| state | checkpoints | median_theta_mean | min_theta_mean | support_min | support_max |
|---|---|---|---|---|---|
| low | 569 | 0.01 | -1.07 | 0.02 | 0.49 |
| not low | 6203 | 2 | 1.23 | 0.07 | 0.95 |

**What follows.**

- The rise in theta error is produced by three things together: the half-interval batches of design H, the repository's
  filter (discrepancy-free weights at `sigma_eps` = 0.05 and an unbounded random walk), and SR's rebuild from the pool at
  every search step. Design S has no half-interval batches, so the P2 run on design S is a direct check.
- A stricter threshold helps because the pool is smaller: at eps = 0.3 the share of low forecasts is 0.01 to 0.015 above
  PS restart's with oracle and wCUSUM tau, and 0.03 to 0.04 above with BOCPD tau.

| tau_source | phase | low PS | low SR (eps=0.6) | low e0.45 | low e0.3 | low M1 |
|---|---|---|---|---|---|---|
| oracle | random | 0.088 | 0.141 | 0.127 | 0.098 | 0.127 |
| oracle | reset | 0.079 | 0.138 | 0.123 | 0.088 | 0.126 |
| wcusum | random | 0.068 | 0.115 | 0.112 | 0.083 | 0.109 |
| wcusum | reset | 0.069 | 0.123 | 0.123 | 0.084 | 0.116 |
| bocpd | random | 0.095 | 0.167 | 0.156 | 0.132 | 0.155 |
| bocpd | reset | 0.093 | 0.132 | 0.139 | 0.124 | 0.13 |

- A remedy that would stay opt-in, not implemented: at a rebuild, drop the pooled particles that lie outside the prior
  range, and weight the pool on all batches of the current segment so far instead of on the newest batch only.

## 4. Q2: soft mixture against the hard decision

Variant minus the hard decision M0, joint log score per point. `firstk_first` is the first k forecasts of first visits,
where a false recall costs most.

| tau_source | phase | variant | all | revisit | first | firstk_first |
|---|---|---|---|---|---|---|
| oracle | random | M1 | +3.940 [+3.176, +4.704] | +3.769 [+2.969, +4.569] | +5.141 [+3.664, +6.618] | +5.518 [+3.382, +7.654] |
| oracle | random | M1T | +3.949 [+3.185, +4.712] | +3.778 [+2.979, +4.578] | +5.146 [+3.670, +6.623] | +5.523 [+3.387, +7.659] |
| oracle | random | M2 | +2.111 [+1.462, +2.759] | +1.946 [+1.260, +2.631] | +3.297 [+2.136, +4.459] | +3.380 [+1.884, +4.876] |
| oracle | reset | M1 | +3.766 [+2.951, +4.580] | +3.600 [+2.699, +4.501] | +5.047 [+3.698, +6.396] | +4.283 [+3.309, +5.257] |
| oracle | reset | M1T | +3.774 [+2.959, +4.589] | +3.609 [+2.708, +4.509] | +5.054 [+3.705, +6.402] | +4.290 [+3.316, +5.263] |
| oracle | reset | M2 | +2.057 [+1.438, +2.675] | +1.887 [+1.197, +2.577] | +3.337 [+2.174, +4.499] | +2.738 [+1.904, +3.573] |
| wcusum | random | M1 | +2.981 [+2.448, +3.515] | +2.758 [+2.219, +3.296] | +4.581 [+3.496, +5.665] | +4.298 [+3.100, +5.496] |
| wcusum | random | M1T | +2.989 [+2.456, +3.522] | +2.766 [+2.227, +3.304] | +4.587 [+3.502, +5.671] | +4.302 [+3.104, +5.501] |
| wcusum | random | M2 | +0.603 [+0.314, +0.892] | +0.373 [+0.104, +0.642] | +2.260 [+1.282, +3.238] | +2.152 [+1.354, +2.949] |
| wcusum | reset | M1 | +2.753 [+2.225, +3.281] | +2.576 [+1.998, +3.155] | +3.971 [+3.266, +4.677] | +3.713 [+2.948, +4.478] |
| wcusum | reset | M1T | +2.761 [+2.233, +3.289] | +2.585 [+2.007, +3.163] | +3.977 [+3.272, +4.682] | +3.717 [+2.953, +4.482] |
| wcusum | reset | M2 | +0.550 [+0.341, +0.760] | +0.379 [+0.158, +0.599] | +1.764 [+1.118, +2.410] | +1.756 [+1.168, +2.344] |
| bocpd | random | M1 | +0.589 [+0.516, +0.662] | +0.563 [+0.490, +0.636] | +0.766 [+0.549, +0.983] | +0.792 [+0.571, +1.013] |
| bocpd | random | M1T | +0.595 [+0.522, +0.668] | +0.570 [+0.497, +0.643] | +0.769 [+0.551, +0.986] | +0.794 [+0.573, +1.016] |
| bocpd | random | M2 | -0.081 [-0.158, -0.005] | -0.094 [-0.178, -0.011] | +0.013 [-0.142, +0.167] | +0.120 [+0.008, +0.233] |
| bocpd | reset | M1 | +0.623 [+0.480, +0.766] | +0.579 [+0.430, +0.729] | +0.918 [+0.662, +1.174] | +0.893 [+0.572, +1.213] |
| bocpd | reset | M1T | +0.629 [+0.486, +0.772] | +0.586 [+0.437, +0.735] | +0.921 [+0.665, +1.177] | +0.895 [+0.575, +1.216] |
| bocpd | reset | M2 | -0.062 [-0.126, +0.003] | -0.069 [-0.139, +0.002] | -0.015 [-0.175, +0.144] | +0.045 [+0.003, +0.087] |

Variant minus PS restart:

| tau_source | phase | variant | all | revisit | first |
|---|---|---|---|---|---|
| oracle | random | M1 | +6.877 [+5.937, +7.818] | +7.146 [+6.166, +8.125] | +4.956 [+3.121, +6.792] |
| oracle | random | M1T | +6.886 [+5.946, +7.826] | +7.155 [+6.176, +8.134] | +4.962 [+3.126, +6.797] |
| oracle | random | M2 | +5.048 [+4.070, +6.026] | +5.322 [+4.325, +6.320] | +3.113 [+1.260, +4.965] |
| oracle | reset | M1 | +6.225 [+5.734, +6.717] | +6.483 [+5.923, +7.042] | +4.451 [+3.391, +5.510] |
| oracle | reset | M1T | +6.234 [+5.742, +6.725] | +6.492 [+5.932, +7.051] | +4.457 [+3.398, +5.516] |
| oracle | reset | M2 | +4.516 [+4.026, +5.007] | +4.770 [+4.205, +5.334] | +2.740 [+1.778, +3.702] |
| wcusum | random | M1 | +8.137 [+7.581, +8.693] | +8.751 [+8.108, +9.395] | +3.865 [+2.973, +4.758] |
| wcusum | random | M1T | +8.145 [+7.589, +8.701] | +8.760 [+8.116, +9.403] | +3.871 [+2.979, +4.764] |
| wcusum | random | M2 | +5.758 [+5.183, +6.334] | +6.367 [+5.720, +7.014] | +1.545 [+0.778, +2.312] |
| wcusum | reset | M1 | +7.894 [+7.340, +8.447] | +8.387 [+7.725, +9.048] | +4.459 [+3.465, +5.453] |
| wcusum | reset | M1T | +7.902 [+7.348, +8.455] | +8.395 [+7.733, +9.056] | +4.465 [+3.471, +5.459] |
| wcusum | reset | M2 | +5.691 [+5.065, +6.316] | +6.189 [+5.467, +6.911] | +2.252 [+1.163, +3.340] |
| bocpd | random | M1 | +4.888 [+4.418, +5.358] | +5.246 [+4.736, +5.757] | +2.414 [+1.729, +3.099] |
| bocpd | random | M1T | +4.894 [+4.424, +5.364] | +5.253 [+4.742, +5.764] | +2.417 [+1.731, +3.102] |
| bocpd | random | M2 | +4.218 [+3.738, +4.698] | +4.589 [+4.072, +5.105] | +1.660 [+0.968, +2.352] |
| bocpd | reset | M1 | +4.952 [+4.558, +5.346] | +5.278 [+4.851, +5.706] | +2.719 [+2.004, +3.433] |
| bocpd | reset | M1T | +4.958 [+4.564, +5.352] | +5.285 [+4.857, +5.712] | +2.722 [+2.007, +3.436] |
| bocpd | reset | M2 | +4.267 [+3.865, +4.669] | +4.630 [+4.195, +5.065] | +1.785 [+1.014, +2.556] |

RMSE against the noiseless curve, variant minus PS restart (negative is better):

| tau_source | phase | variant | all | first |
|---|---|---|---|---|
| oracle | random | M1 | -0.0225 [-0.0274, -0.0176] | -0.0106 [-0.0189, -0.0022] |
| oracle | random | M1T | -0.0253 [-0.0303, -0.0204] | -0.0147 [-0.0228, -0.0066] |
| oracle | random | M2 | -0.0089 [-0.0147, -0.0032] | -0.0002 [-0.0094, +0.0091] |
| oracle | reset | M1 | -0.0230 [-0.0277, -0.0182] | -0.0129 [-0.0210, -0.0047] |
| oracle | reset | M1T | -0.0255 [-0.0304, -0.0206] | -0.0162 [-0.0243, -0.0081] |
| oracle | reset | M2 | -0.0100 [-0.0157, -0.0043] | -0.0035 [-0.0122, +0.0053] |
| wcusum | random | M1 | -0.0146 [-0.0194, -0.0098] | -0.0044 [-0.0123, +0.0035] |
| wcusum | random | M1T | -0.0174 [-0.0224, -0.0124] | -0.0067 [-0.0142, +0.0008] |
| wcusum | random | M2 | -0.0011 [-0.0068, +0.0046] | +0.0098 [+0.0010, +0.0187] |
| wcusum | reset | M1 | -0.0184 [-0.0238, -0.0129] | -0.0026 [-0.0078, +0.0026] |
| wcusum | reset | M1T | -0.0215 [-0.0272, -0.0159] | -0.0046 [-0.0104, +0.0012] |
| wcusum | reset | M2 | -0.0056 [-0.0124, +0.0011] | +0.0092 [+0.0016, +0.0167] |
| bocpd | random | M1 | -0.0071 [-0.0138, -0.0003] | -0.0014 [-0.0089, +0.0060] |
| bocpd | random | M1T | -0.0113 [-0.0181, -0.0046] | -0.0051 [-0.0124, +0.0021] |
| bocpd | random | M2 | +0.0123 [+0.0032, +0.0214] | +0.0165 [+0.0050, +0.0280] |
| bocpd | reset | M1 | -0.0066 [-0.0131, -0.0001] | -0.0024 [-0.0084, +0.0037] |
| bocpd | reset | M1T | -0.0111 [-0.0178, -0.0044] | -0.0062 [-0.0120, -0.0003] |
| bocpd | reset | M2 | +0.0122 [+0.0036, +0.0208] | +0.0188 [+0.0096, +0.0280] |

Theta error, variant minus PS restart:

| tau_source | phase | variant | all | first |
|---|---|---|---|---|
| oracle | random | M1 | +0.0479 [+0.0216, +0.0742] | +0.0038 [-0.0262, +0.0339] |
| oracle | random | M1T | +0.0486 [+0.0214, +0.0757] | +0.0023 [-0.0269, +0.0315] |
| oracle | random | M2 | +0.0729 [+0.0410, +0.1048] | +0.0194 [-0.0119, +0.0506] |
| oracle | reset | M1 | +0.0688 [+0.0427, +0.0950] | +0.0435 [+0.0012, +0.0859] |
| oracle | reset | M1T | +0.0694 [+0.0421, +0.0967] | +0.0442 [+0.0016, +0.0869] |
| oracle | reset | M2 | +0.0974 [+0.0659, +0.1289] | +0.0609 [+0.0108, +0.1110] |
| wcusum | random | M1 | +0.0542 [+0.0328, +0.0757] | +0.0127 [-0.0086, +0.0340] |
| wcusum | random | M1T | +0.0543 [+0.0321, +0.0764] | +0.0122 [-0.0100, +0.0344] |
| wcusum | random | M2 | +0.0816 [+0.0548, +0.1084] | +0.0318 [+0.0024, +0.0613] |
| wcusum | reset | M1 | +0.0671 [+0.0420, +0.0923] | +0.0190 [-0.0005, +0.0385] |
| wcusum | reset | M1T | +0.0688 [+0.0429, +0.0947] | +0.0200 [-0.0003, +0.0402] |
| wcusum | reset | M2 | +0.0996 [+0.0688, +0.1303] | +0.0401 [+0.0121, +0.0681] |
| bocpd | random | M1 | +0.0756 [+0.0501, +0.1012] | +0.0211 [-0.0052, +0.0475] |
| bocpd | random | M1T | +0.0734 [+0.0476, +0.0991] | +0.0171 [-0.0085, +0.0427] |
| bocpd | random | M2 | +0.1279 [+0.0953, +0.1605] | +0.0648 [+0.0206, +0.1090] |
| bocpd | reset | M1 | +0.0436 [+0.0198, +0.0674] | -0.0106 [-0.0369, +0.0157] |
| bocpd | reset | M1T | +0.0419 [+0.0179, +0.0659] | -0.0105 [-0.0366, +0.0156] |
| bocpd | reset | M2 | +0.0813 [+0.0493, +0.1133] | +0.0168 [-0.0260, +0.0595] |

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

| tau_source | phase | variant | all | firstm | structured | uniform |
|---|---|---|---|---|---|---|
| oracle | random | W1 | -2.224 [-2.913, -1.534] | -2.926 [-3.599, -2.254] | -1.604 [-2.918, -0.290] | -2.407 [-3.189, -1.624] |
| oracle | random | W3est | -0.315 [-0.563, -0.066] | -0.239 [-0.355, -0.124] | -0.069 [-0.657, +0.520] | -0.380 [-0.645, -0.115] |
| oracle | random | W3oracle | -0.292 [-0.595, +0.012] | -0.218 [-0.392, -0.045] | -0.304 [-0.913, +0.304] | -0.279 [-0.612, +0.054] |
| oracle | reset | W1 | -1.502 [-2.061, -0.944] | -2.397 [-2.834, -1.960] | -1.035 [-2.109, +0.040] | -1.615 [-2.313, -0.917] |
| oracle | reset | W3est | -0.029 [-0.240, +0.181] | -0.178 [-0.329, -0.026] | -0.181 [-0.924, +0.563] | +0.026 [-0.211, +0.264] |
| oracle | reset | W3oracle | -0.298 [-0.534, -0.062] | -0.336 [-0.503, -0.168] | +0.121 [-0.449, +0.690] | -0.391 [-0.691, -0.091] |
| wcusum | random | W1 | -2.046 [-2.621, -1.471] | -2.593 [-3.330, -1.856] | -1.376 [-2.138, -0.613] | -2.211 [-2.831, -1.591] |
| wcusum | random | W3est | -0.174 [-0.294, -0.054] | -0.188 [-0.307, -0.069] | -0.149 [-0.535, +0.236] | -0.180 [-0.305, -0.055] |
| wcusum | random | W3oracle | -0.079 [-0.202, +0.044] | -0.144 [-0.271, -0.016] | -0.198 [-0.459, +0.063] | -0.056 [-0.196, +0.084] |
| wcusum | reset | W1 | -2.209 [-2.611, -1.807] | -2.913 [-3.458, -2.369] | -2.366 [-3.246, -1.486] | -2.258 [-2.693, -1.822] |
| wcusum | reset | W3est | -0.215 [-0.377, -0.052] | -0.186 [-0.401, +0.030] | -0.218 [-0.562, +0.125] | -0.202 [-0.357, -0.046] |
| wcusum | reset | W3oracle | -0.083 [-0.224, +0.058] | -0.056 [-0.219, +0.106] | +0.003 [-0.206, +0.212] | -0.100 [-0.265, +0.065] |
| bocpd | random | W1 | -0.513 [-0.681, -0.345] | -0.387 [-0.516, -0.258] | -0.568 [-0.782, -0.355] | -0.507 [-0.689, -0.324] |
| bocpd | random | W3est | -0.097 [-0.153, -0.041] | -0.049 [-0.094, -0.004] | -0.157 [-0.237, -0.077] | -0.085 [-0.147, -0.023] |
| bocpd | random | W3oracle | -0.020 [-0.054, +0.014] | -0.004 [-0.027, +0.019] | +0.016 [-0.038, +0.070] | -0.030 [-0.070, +0.009] |
| bocpd | reset | W1 | -0.467 [-0.662, -0.272] | -0.361 [-0.541, -0.181] | -0.492 [-0.813, -0.171] | -0.477 [-0.685, -0.270] |
| bocpd | reset | W3est | -0.059 [-0.107, -0.010] | -0.048 [-0.094, -0.003] | -0.081 [-0.145, -0.016] | -0.056 [-0.110, -0.002] |
| bocpd | reset | W3oracle | -0.018 [-0.067, +0.031] | +0.009 [-0.034, +0.052] | -0.035 [-0.072, +0.003] | -0.013 [-0.074, +0.049] |

Stratified by the predecessor of the changepoint:

| tau_source | phase | variant | after structured source, firstm | after structured source, revisit | after uniform source, firstm | after uniform source, revisit |
|---|---|---|---|---|---|---|
| oracle | random | W1 | -2.021 [-3.387, -0.656] | -1.281 [-2.628, +0.067] | -3.135 [-3.940, -2.331] | -2.645 [-3.425, -1.865] |
| oracle | random | W3est | -0.268 [-0.640, +0.104] | -0.035 [-0.639, +0.569] | -0.213 [-0.369, -0.058] | -0.455 [-0.756, -0.154] |
| oracle | random | W3oracle | +0.160 [-0.361, +0.682] | -0.254 [-0.965, +0.457] | -0.298 [-0.454, -0.142] | -0.380 [-0.742, -0.018] |
| oracle | reset | W1 | -1.847 [-2.663, -1.030] | -1.141 [-2.274, -0.007] | -2.568 [-3.066, -2.070] | -1.786 [-2.606, -0.966] |
| oracle | reset | W3est | -0.110 [-0.431, +0.210] | -0.239 [-1.008, +0.530] | -0.184 [-0.356, -0.012] | +0.022 [-0.244, +0.289] |
| oracle | reset | W3oracle | +0.023 [-0.197, +0.243] | +0.103 [-0.493, +0.699] | -0.431 [-0.666, -0.196] | -0.418 [-0.729, -0.107] |
| wcusum | random | W1 | -2.047 [-3.142, -0.951] | -1.496 [-2.320, -0.672] | -2.694 [-3.490, -1.898] | -2.480 [-3.135, -1.825] |
| wcusum | random | W3est | -0.028 [-0.264, +0.207] | -0.131 [-0.551, +0.289] | -0.227 [-0.350, -0.103] | -0.203 [-0.344, -0.062] |
| wcusum | random | W3oracle | +0.035 [-0.220, +0.289] | -0.191 [-0.471, +0.089] | -0.183 [-0.315, -0.050] | -0.048 [-0.207, +0.111] |
| wcusum | reset | W1 | -3.251 [-4.613, -1.890] | -2.496 [-3.335, -1.658] | -2.970 [-3.554, -2.385] | -2.416 [-2.894, -1.937] |
| wcusum | reset | W3est | -0.179 [-0.356, -0.002] | -0.243 [-0.598, +0.113] | -0.193 [-0.444, +0.058] | -0.234 [-0.392, -0.076] |
| wcusum | reset | W3oracle | +0.044 [-0.180, +0.268] | +0.014 [-0.210, +0.237] | -0.088 [-0.299, +0.123] | -0.111 [-0.285, +0.062] |
| bocpd | random | W1 | -0.598 [-0.946, -0.251] | -0.601 [-0.825, -0.378] | -0.338 [-0.445, -0.231] | -0.550 [-0.739, -0.360] |
| bocpd | random | W3est | -0.079 [-0.138, -0.021] | -0.158 [-0.245, -0.072] | -0.043 [-0.091, +0.006] | -0.095 [-0.159, -0.032] |
| bocpd | random | W3oracle | +0.002 [-0.036, +0.041] | +0.020 [-0.036, +0.077] | -0.005 [-0.033, +0.022] | -0.035 [-0.078, +0.008] |
| bocpd | reset | W1 | -0.489 [-0.922, -0.056] | -0.498 [-0.840, -0.155] | -0.354 [-0.536, -0.173] | -0.534 [-0.741, -0.327] |
| bocpd | reset | W3est | -0.149 [-0.267, -0.031] | -0.083 [-0.158, -0.009] | -0.025 [-0.079, +0.028] | -0.064 [-0.125, -0.003] |
| bocpd | reset | W3oracle | -0.092 [-0.156, -0.028] | -0.037 [-0.077, +0.002] | +0.036 [-0.020, +0.091] | -0.016 [-0.083, +0.052] |

Correct-label weight at n = 1 (the weight the softmax puts on entrances of the true regime), revisits after a structured
source:

| tau_source | phase | W0 | W1 | W3est | W3oracle |
|---|---|---|---|---|---|
| bocpd | random | 0.377 | 0.419 | 0.335 | 0.334 |
| bocpd | reset | 0.381 | 0.423 | 0.336 | 0.342 |
| oracle | random | 0.434 | 0.404 | 0.444 | 0.722 |
| oracle | reset | 0.42 | 0.364 | 0.425 | 0.711 |
| wcusum | random | 0.467 | 0.51 | 0.443 | 0.465 |
| wcusum | reset | 0.464 | 0.496 | 0.428 | 0.468 |

and after a uniform source:

| tau_source | phase | W0 | W1 | W3est | W3oracle |
|---|---|---|---|---|---|
| bocpd | random | 0.331 | 0.357 | 0.301 | 0.284 |
| bocpd | reset | 0.326 | 0.357 | 0.297 | 0.277 |
| oracle | random | 0.336 | 0.244 | 0.324 | 0.34 |
| oracle | reset | 0.329 | 0.236 | 0.316 | 0.332 |
| wcusum | random | 0.378 | 0.402 | 0.349 | 0.345 |
| wcusum | reset | 0.366 | 0.39 | 0.331 | 0.331 |

Accuracy of the estimated labels (pitfall "Labels"; share of detected segments whose label is consistent with their true regime):

| tau_source | phase | W0 | W1 | W3est | W3oracle | e0.3 | e0.45 |
|---|---|---|---|---|---|---|---|
| bocpd | random | 0.446 | 0.531 | 0.421 | 0.432 | 0.824 | 0.533 |
| bocpd | reset | 0.43 | 0.526 | 0.406 | 0.415 | 0.831 | 0.547 |
| oracle | random | 0.327 | 0.438 | 0.315 | 0.328 | 0.813 | 0.513 |
| oracle | reset | 0.306 | 0.414 | 0.282 | 0.297 | 0.781 | 0.487 |
| wcusum | random | 0.383 | 0.493 | 0.368 | 0.382 | 0.841 | 0.511 |
| wcusum | reset | 0.386 | 0.497 | 0.361 | 0.383 | 0.843 | 0.493 |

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

| tau_source | phase | method | mean | q01 | q10 | median | q90 | share_below_clip | share_of_total_from_worst_1pct |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | Oracle-BRPC-F | -16.063 | -178.583 | -30.257 | -6.996 | -2.455 | 0.101 | 0.181 |
| oracle | reset | Oracle-BRPC-F | -15.211 | -178.979 | -28.581 | -7.011 | -2.465 | 0.095 | 0.188 |
| oracle | random | PS-Oracle-BRPC-F | -16.195 | -194.741 | -29.731 | -6.603 | -2.312 | 0.099 | 0.194 |
| oracle | reset | PS-Oracle-BRPC-F | -15.21 | -190.947 | -27.392 | -6.615 | -2.287 | 0.091 | 0.2 |
| oracle | random | SR-Oracle-BRPC-F | -13.268 | -179.948 | -21.364 | -5.559 | -1.517 | 0.073 | 0.225 |
| oracle | reset | SR-Oracle-BRPC-F | -12.752 | -176.247 | -19.679 | -5.472 | -1.481 | 0.068 | 0.23 |
| oracle | random | SR-Oracle-BRPC-F:M1 | -9.332 | -130.411 | -11.538 | -4.862 | -1.297 | 0.036 | 0.265 |
| oracle | reset | SR-Oracle-BRPC-F:M1 | -8.984 | -130.246 | -11.132 | -4.834 | -1.265 | 0.034 | 0.264 |
| wcusum | random | C-BRPC-F | -16.279 | -174.449 | -32.24 | -7.027 | -2.465 | 0.108 | 0.167 |
| wcusum | reset | C-BRPC-F | -16.145 | -185.342 | -31.927 | -7.006 | -2.469 | 0.107 | 0.175 |
| wcusum | random | PS-C-BRPC-F | -17.947 | -211.449 | -36.558 | -6.715 | -2.367 | 0.119 | 0.179 |
| wcusum | reset | PS-C-BRPC-F | -17.563 | -215.539 | -34.944 | -6.708 | -2.347 | 0.114 | 0.19 |
| wcusum | random | SR-C-BRPC-F | -12.803 | -158.758 | -22.57 | -5.406 | -1.455 | 0.078 | 0.201 |
| wcusum | reset | SR-C-BRPC-F | -12.438 | -162.256 | -20.652 | -5.414 | -1.478 | 0.072 | 0.202 |
| wcusum | random | SR-C-BRPC-F:M1 | -9.819 | -125.03 | -13.532 | -4.875 | -1.271 | 0.05 | 0.223 |
| wcusum | reset | SR-C-BRPC-F:M1 | -9.679 | -132.814 | -12.909 | -4.904 | -1.302 | 0.046 | 0.23 |
| bocpd | random | B-BRPC-F | -10.062 | -113.691 | -14.995 | -5.456 | -1.915 | 0.053 | 0.179 |
| bocpd | reset | B-BRPC-F | -9.882 | -107.772 | -14.543 | -5.454 | -1.91 | 0.05 | 0.184 |
| bocpd | random | PS-B-BRPC-F | -11.05 | -148.391 | -14.154 | -5.353 | -1.849 | 0.053 | 0.228 |
| bocpd | reset | PS-B-BRPC-F | -11.017 | -152.111 | -13.635 | -5.324 | -1.859 | 0.054 | 0.232 |
| bocpd | random | SR-B-BRPC-F | -6.761 | -70.136 | -9.187 | -4.412 | -1.037 | 0.02 | 0.232 |
| bocpd | reset | SR-B-BRPC-F | -6.694 | -71.701 | -9.088 | -4.355 | -1.021 | 0.021 | 0.228 |
| bocpd | random | SR-B-BRPC-F:M1 | -6.173 | -59.03 | -8.41 | -4.177 | -0.948 | 0.017 | 0.233 |
| bocpd | reset | SR-B-BRPC-F:M1 | -6.074 | -59.402 | -8.375 | -4.143 | -0.942 | 0.018 | 0.225 |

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

| tau_source | local | phase | n_true | n_detected | detected_within2 | false_alarm_share | wall_s | local_s | heads_s | n_heads | archive_mb | kb_per_checkpoint | peak_rss_mb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bocpd | B-BRPC-F | random | 79 | 361.57 | 0.92 | 0.62 | 26.75 | 20.73 | 0 | 0 | 8.75 | 8 | 528.47 |
| bocpd | B-BRPC-F | reset | 79 | 365.13 | 0.92 | 0.62 | 26.33 | 20.74 | 0 | 0 | 8.75 | 8 | 527.3 |
| bocpd | PS-B-BRPC-F | random | 79 | 336.1 | 0.91 | 0.63 | 100.92 | 22.71 | 71.37 | 12 | 74.99 | 68.57 | 520.21 |
| bocpd | PS-B-BRPC-F | reset | 79 | 341.57 | 0.92 | 0.62 | 101.81 | 22.74 | 72.63 | 12 | 75.2 | 68.76 | 522.32 |
| none | BRPC-F | random | 79 | 0 | 0 |  | 7.99 | 3.64 | 0 | 0 | 8.75 | 8 | 572.6 |
| none | BRPC-F | reset | 79 | 0 | 0 |  | 7.65 | 3.67 | 0 | 0 | 8.75 | 8 | 569.44 |
| oracle | Oracle-BRPC-F | random | 79 | 79 | 1 | 0 | 9.04 | 4.67 | 0 | 0 | 8.75 | 8 | 572.52 |
| oracle | Oracle-BRPC-F | reset | 79 | 79 | 1 | 0 | 8.66 | 4.65 | 0 | 0 | 8.75 | 8 | 572.58 |
| oracle | PS-Oracle-BRPC-F | random | 79 | 79 | 1 | 0 | 86.03 | 4.95 | 76.6 | 12 | 70.72 | 64.67 | 554.83 |
| oracle | PS-Oracle-BRPC-F | reset | 79 | 79 | 1 | 0 | 86.65 | 4.98 | 77.59 | 12 | 71.33 | 65.23 | 557.83 |
| wcusum | C-BRPC-F | random | 79 | 175.07 | 0.59 | 0.6 | 10.54 | 6.19 | 0 | 0 | 8.75 | 8 | 571.42 |
| wcusum | C-BRPC-F | reset | 79 | 174.3 | 0.59 | 0.59 | 10.2 | 6.2 | 0 | 0 | 8.75 | 8 | 570.39 |
| wcusum | PS-C-BRPC-F | random | 79 | 172.2 | 0.59 | 0.59 | 101.66 | 6.44 | 90.67 | 12 | 85.33 | 78.04 | 560.57 |
| wcusum | PS-C-BRPC-F | reset | 79 | 172.77 | 0.6 | 0.59 | 103.22 | 6.43 | 92.63 | 12 | 85.33 | 78.04 | 561.15 |

Both detectors over-segment at `sigma_eps` = 0.05: wCUSUM restarts 172 times for 79 changes and still misses 40% of them
within 2 batches; BOCPD restarts about 340 times.

Recall diagnostics for the selected setting (shown on its M1 head, which shares the recalled learner with M0) and the two
stricter settings (means over forecasts): share of forecasts made with a recalled learner, size of Q, largest entrance
weight, and the mean mixture weight on the recalled learner.

| tau_source | phase | method | recall_on | Qsize | qmax | pi_rec |
|---|---|---|---|---|---|---|
| bocpd | random | SR-B-BRPC-F:M1 | 0.869 | 10.472 | 0.311 | 0.642 |
| bocpd | random | SR-B-BRPC-F:e0.3 | 0.658 | 4.221 | 0.42 |  |
| bocpd | random | SR-B-BRPC-F:e0.45 | 0.892 | 12.105 | 0.257 |  |
| bocpd | reset | SR-B-BRPC-F:M1 | 0.871 | 10.036 | 0.322 | 0.655 |
| bocpd | reset | SR-B-BRPC-F:e0.3 | 0.664 | 4.408 | 0.416 |  |
| bocpd | reset | SR-B-BRPC-F:e0.45 | 0.889 | 12.121 | 0.253 |  |
| oracle | random | SR-Oracle-BRPC-F:M1 | 0.957 | 25.314 | 0.194 | 0.624 |
| oracle | random | SR-Oracle-BRPC-F:e0.3 | 0.692 | 5.523 | 0.414 |  |
| oracle | random | SR-Oracle-BRPC-F:e0.45 | 0.92 | 18.509 | 0.186 |  |
| oracle | reset | SR-Oracle-BRPC-F:M1 | 0.961 | 25.552 | 0.194 | 0.634 |
| oracle | reset | SR-Oracle-BRPC-F:e0.3 | 0.709 | 5.936 | 0.401 |  |
| oracle | reset | SR-Oracle-BRPC-F:e0.45 | 0.925 | 18.865 | 0.183 |  |
| wcusum | random | SR-C-BRPC-F:M1 | 0.919 | 17.075 | 0.273 | 0.662 |
| wcusum | random | SR-C-BRPC-F:e0.3 | 0.627 | 5.57 | 0.391 |  |
| wcusum | random | SR-C-BRPC-F:e0.45 | 0.89 | 15.358 | 0.236 |  |
| wcusum | reset | SR-C-BRPC-F:M1 | 0.93 | 17.637 | 0.267 | 0.662 |
| wcusum | reset | SR-C-BRPC-F:e0.3 | 0.648 | 5.912 | 0.385 |  |
| wcusum | reset | SR-C-BRPC-F:e0.45 | 0.897 | 15.909 | 0.226 |  |

Retrieval at n = 1 on revisited segments. `corr_w` is the correct-label weight, `top1` the share of cases whose top-ranked
entrance is a true match (aligned true curves within L2 distance 0.05), `auc` the area under the ROC curve of the score
against that ground truth.

| tau_source | phase | variant | n | corr_w | top1 | auc | Q_nonempty |
|---|---|---|---|---|---|---|---|
| bocpd | random | W0 | 1 | 0.341 | 0.277 | 0.782 | 0.966 |
| bocpd | random | W1 | 1 | 0.369 | 0.243 | 0.794 | 0.933 |
| bocpd | random | W3oracle | 1 | 0.295 | 0.121 | 0.689 | 0.966 |
| bocpd | random | e0.3 | 1 | 0.575 | 0.385 | 0.791 | 0.948 |
| bocpd | reset | W0 | 1 | 0.337 | 0.325 | 0.778 | 0.968 |
| bocpd | reset | W1 | 1 | 0.371 | 0.303 | 0.797 | 0.934 |
| bocpd | reset | W3oracle | 1 | 0.291 | 0.141 | 0.689 | 0.968 |
| bocpd | reset | e0.3 | 1 | 0.57 | 0.443 | 0.794 | 0.947 |
| oracle | random | W0 | 1 | 0.357 | 0.426 | 0.786 | 1 |
| oracle | random | W1 | 1 | 0.278 | 0.209 | 0.656 | 0.988 |
| oracle | random | W3oracle | 1 | 0.417 | 0.28 | 0.785 | 1 |
| oracle | random | e0.3 | 1 | 0.576 | 0.424 | 0.785 | 0.991 |
| oracle | reset | W0 | 1 | 0.349 | 0.532 | 0.781 | 1 |
| oracle | reset | W1 | 1 | 0.263 | 0.349 | 0.661 | 0.988 |
| oracle | reset | W3oracle | 1 | 0.409 | 0.342 | 0.783 | 1 |
| oracle | reset | e0.3 | 1 | 0.566 | 0.509 | 0.78 | 0.994 |
| wcusum | random | W0 | 1 | 0.396 | 0.411 | 0.809 | 0.998 |
| wcusum | random | W1 | 1 | 0.423 | 0.324 | 0.787 | 0.987 |
| wcusum | random | W3oracle | 1 | 0.369 | 0.237 | 0.75 | 0.998 |
| wcusum | random | e0.3 | 1 | 0.631 | 0.474 | 0.807 | 0.992 |
| wcusum | reset | W0 | 1 | 0.388 | 0.465 | 0.809 | 0.996 |
| wcusum | reset | W1 | 1 | 0.412 | 0.415 | 0.798 | 0.987 |
| wcusum | reset | W3oracle | 1 | 0.36 | 0.278 | 0.755 | 0.996 |
| wcusum | reset | e0.3 | 1 | 0.624 | 0.535 | 0.808 | 0.993 |

False recall: share of first visits (restart within 2 batches of the true change) on which Q is non-empty, at n = 1 and n = 6
(the stricter settings use m = 4, so only their n = 1 rows appear).

| tau_source | phase | variant | n | Q_nonempty | Qsize |
|---|---|---|---|---|---|
| bocpd | random | W0 | 1 | 0.66 | 3.387 |
| bocpd | random | W0 | 6 | 0.516 | 2.294 |
| bocpd | random | e0.3 | 1 | 0.343 | 1.148 |
| bocpd | random | e0.45 | 1 | 0.654 | 3.708 |
| bocpd | reset | W0 | 1 | 0.714 | 3.013 |
| bocpd | reset | W0 | 6 | 0.657 | 3.882 |
| bocpd | reset | e0.3 | 1 | 0.381 | 1.251 |
| bocpd | reset | e0.45 | 1 | 0.613 | 3.766 |
| oracle | random | W0 | 1 | 0.874 | 22.441 |
| oracle | random | W0 | 6 | 0.719 | 11.467 |
| oracle | random | e0.3 | 1 | 0.581 | 4.219 |
| oracle | random | e0.45 | 1 | 0.796 | 13.563 |
| oracle | reset | W0 | 1 | 0.867 | 21.804 |
| oracle | reset | W0 | 6 | 0.741 | 13.385 |
| oracle | reset | e0.3 | 1 | 0.552 | 4.552 |
| oracle | reset | e0.45 | 1 | 0.789 | 13.715 |
| wcusum | random | W0 | 1 | 0.82 | 7.308 |
| wcusum | random | W0 | 6 | 0.571 | 4.657 |
| wcusum | random | e0.3 | 1 | 0.473 | 2.268 |
| wcusum | random | e0.45 | 1 | 0.769 | 7.72 |
| wcusum | reset | W0 | 1 | 0.823 | 8.653 |
| wcusum | reset | W0 | 6 | 0.669 | 6.228 |
| wcusum | reset | e0.3 | 1 | 0.562 | 4.034 |
| wcusum | reset | e0.45 | 1 | 0.733 | 10.49 |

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
