# v5.19 specification: a better PlantSim emulator from simulator rows only (exploratory)

Status: written 2026-12-22 (Chicago) before any v5.19 code; design from consultation 39 (docs/notes/astra_consults.md). Known when it was written: tools/diag_emulator_bias.py, i.e. the frozen NN and one GP (candidate 3
below) on the 400 held-out simulator rows and on the physical rows. calib/, v5.12 and its files stay frozen. Code in tools/recall_emulator/, outputs figs/recall/s19/.

## Question
Does an emulator chosen on simulator rows alone remove the systematic theta error in the recall filter on PlantSim, with honest intervals, and does the veto keep its value with it?

## Stage 1: selection (no physical row in training, selection, variance estimation or stopping)
- Data: the original 1,600 training rows of factory_aggregated.npz (train_test_split 0.2, random state 0). The other 400 were looked at before: descriptive only.
- Candidates: 1. the existing NN recipe, refitted (comparator); 2. an ensemble of five networks on nine features (W, R, M1, M2, Q, theta, 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta)); 3. the diagnostic's
  Gaussian process, ARD Matern-5/2 on the same nine features; 4. a blend of 2 and 3, GP weight 3 u^2 - 2 u^3, u = clip((theta - 10) / 10, 0, 1).
- Nested cross-validation: five outer, four inner folds, grouped by input vector, balanced by integer theta and membership of the physical box; seeds 3600-3604. Transformations and every learned component refitted
  inside the folds.
- Measure: at each integer theta level L, d_L = argmin over t in [1, 30] of sum_i w_i [y_i - f_{-i}(x_i, t)]^2, minus L; out-of-fold curves, rows in the physical box weighted fourfold.
- Choice: smallest RMS of d_L over L = 15..29, subject to: response RMSE at theta 1-7, 8-14, 15-30 and in the physical box each <= 1.05 times the refitted NN's, and RMS of d_L over 1-14 <= 1.05 times the refitted
  NN's. Ties by candidate order.
- Outer check of the whole choosing procedure: every safeguard kept, and RMS of d_L over 15-29 at least 20 % below the refitted NN's. Otherwise v5.19 stops here.
- Then the choice is repeated on all 1,600 rows and frozen (file hashes). Signed residuals at 30 min are reported apart.
- Variance: log-link regression, regularised, of the cross-fitted squared residuals on theta splines, both load ratios and the machine counts; predicted sd not below the tenth percentile of its cross-fitted values. It
  is the total predictive error of the emulator, simulator variability included. Coverage on simulator rows is audited by load.

## Stage 2: filter study (only after a pass of stage 1)
- Arms, each flat and with the veto: A frozen NN; B frozen NN + v5.7 cross-fitted correction (reference only); C new mean with the old adaptive noise; D new mean with the conditional variance v_i(t), primary:
  log-likelihood -1/2 sum_i [log v_i(t) + r_i(t)^2 / v_i(t)], the log term kept, neither the 0.10 floor nor a minimum-SSE variance added.
- Moving model, 1,201-point grid, exact interval ends (v5.17); q 0.05, h 0.02, eps 0.45, W 0.25, six-batch refresh. Retrieval fingerprints the same in all arms (frozen NN); history laws, smoothing and veto evidence
  recomputed per arm.
- Streams with true boundaries: R4, R20, P4 on v5.7's deduplicated 180-row geometry, and P20; seeds 3610-3612, ten paired splits each, split ids 800-829. Mode 0 uninterrupted, 60 batches of 20 rows, once, arms A, C, D.
- Never seeds 1090-1092 or splits 500-529.

## Readings (all required; D against A; splits averaged within a seed first; early = n <= 3)
1. Flat and veto separately, in each of R4, R20, P4, P20: all-batch RMSE at least 5 % lower; at 5 and at 10 min separately at most 0.05 min worse. Mode 0: RMSE ratio <= 1.05.
2. Each stream, flat and veto: coverage of the central 95 % interval at 5-25 min >= 0.90, lost at most 0.02 overall and 0.05 at any level; interval score no worse. PIT, width, early and late coverage reported.
3. Each stream: early first-visit MAE veto / flat <= 1.02, the first segment left out. Absolute excess, and the result without 30 min, reported.
4. R4 and R20 separately: early revisit gain of the veto >= 2/3 of arm A's when that is positive, else >= 0.
No rescue arm, no retuning. C and B are reported beside D without a role.

## What the outcomes mean
A pass is exploratory evidence on rows that have been used many times: the calibration error had been an emulator error, and the method works better with a proper emulator. It does not confirm anything on new data and does not
show the absence of a difference between simulator and plant. A failure of reading 2 alone means the variance model is not honest enough; the mean may still be better (arm C). Neither outcome changes v5.12.
