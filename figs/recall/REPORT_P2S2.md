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

| tau_source | phase | M1 | e0.45:M1 | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | +0.536 [+0.468, +0.604] | +0.444 [+0.382, +0.506] | +0.533 [+0.471, +0.596] | +0.521 [+0.460, +0.582] | +0.403 [+0.350, +0.456] |
| oracle | reset | +0.505 [+0.462, +0.547] | +0.428 [+0.392, +0.464] | +0.509 [+0.465, +0.553] | +0.489 [+0.445, +0.532] | +0.401 [+0.367, +0.436] |
| wcusum | random | +0.692 [+0.627, +0.757] | +0.417 [+0.378, +0.455] | +0.716 [+0.648, +0.783] | +0.685 [+0.622, +0.749] | +0.400 [+0.368, +0.433] |
| wcusum | reset | +0.624 [+0.566, +0.683] | +0.387 [+0.350, +0.423] | +0.660 [+0.600, +0.721] | +0.628 [+0.568, +0.687] | +0.375 [+0.342, +0.408] |
| bocpd | random | +0.202 [+0.177, +0.228] | +0.163 [+0.141, +0.186] | +0.235 [+0.208, +0.261] | +0.223 [+0.198, +0.248] | +0.172 [+0.154, +0.190] |
| bocpd | reset | +0.182 [+0.163, +0.201] | +0.150 [+0.133, +0.167] | +0.218 [+0.197, +0.239] | +0.201 [+0.181, +0.220] | +0.167 [+0.150, +0.183] |

Contrasts between methods:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M1 - nomatch:M1 | e0.45:M1 - nomatch:M1 | e0.45:M1 - M1 | rand:M1 - nomatch:M1 | e0.45:rand:M1 - rand:M1 |
|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.015 [+0.001, +0.028] | +0.041 [+0.024, +0.058] | +0.002 [-0.011, +0.016] | -0.089 [-0.115, -0.064] | -0.092 [-0.115, -0.069] | -0.012 [-0.024, -0.001] | -0.118 [-0.136, -0.100] |
| oracle | reset | +0.016 [+0.007, +0.026] | +0.027 [+0.012, +0.042] | -0.004 [-0.012, +0.004] | -0.081 [-0.099, -0.062] | -0.077 [-0.095, -0.058] | -0.020 [-0.030, -0.011] | -0.087 [-0.113, -0.062] |
| wcusum | random | +0.007 [-0.002, +0.017] | +0.016 [+0.001, +0.032] | -0.023 [-0.035, -0.011] | -0.299 [-0.342, -0.256] | -0.276 [-0.316, -0.236] | -0.030 [-0.040, -0.021] | -0.285 [-0.324, -0.245] |
| wcusum | reset | -0.003 [-0.013, +0.006] | +0.012 [-0.001, +0.025] | -0.036 [-0.049, -0.024] | -0.274 [-0.316, -0.232] | -0.237 [-0.274, -0.200] | -0.033 [-0.043, -0.023] | -0.253 [-0.293, -0.213] |
| bocpd | random | -0.020 [-0.028, -0.013] | -0.009 [-0.019, +0.001] | -0.032 [-0.042, -0.023] | -0.071 [-0.085, -0.057] | -0.039 [-0.047, -0.031] | -0.012 [-0.018, -0.006] | -0.051 [-0.061, -0.041] |
| bocpd | reset | -0.018 [-0.027, -0.010] | -0.017 [-0.025, -0.009] | -0.036 [-0.044, -0.027] | -0.068 [-0.080, -0.056] | -0.032 [-0.039, -0.026] | -0.017 [-0.023, -0.012] | -0.034 [-0.041, -0.026] |

The three history heads and the random control are within 0.04 of each other in every cell, and all are far above the
baseline. The strict threshold gives up 0.03 to 0.28 against the tuned one, most with wCUSUM tau.

### 3.2 Primary 2: RMSE on the first three forecasts after the first batch of a true revisit

Each method minus the restart baseline (negative is better):

| tau_source | phase | M1 | e0.45:M1 | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0362 [-0.0446, -0.0279] | -0.0471 [-0.0540, -0.0401] | +0.0244 [+0.0155, +0.0332] | +0.0160 [+0.0071, +0.0248] | +0.0057 [-0.0012, +0.0126] |
| oracle | reset | -0.0315 [-0.0404, -0.0226] | -0.0447 [-0.0519, -0.0375] | +0.0200 [+0.0100, +0.0300] | +0.0142 [+0.0058, +0.0226] | +0.0017 [-0.0072, +0.0106] |
| wcusum | random | -0.0689 [-0.0785, -0.0593] | -0.0411 [-0.0473, -0.0350] | -0.0481 [-0.0593, -0.0370] | -0.0556 [-0.0652, -0.0460] | -0.0129 [-0.0200, -0.0059] |
| wcusum | reset | -0.0630 [-0.0724, -0.0537] | -0.0373 [-0.0428, -0.0318] | -0.0498 [-0.0607, -0.0389] | -0.0529 [-0.0633, -0.0424] | -0.0139 [-0.0210, -0.0068] |
| bocpd | random | -0.0729 [-0.0798, -0.0660] | -0.0644 [-0.0700, -0.0588] | -0.0348 [-0.0441, -0.0255] | -0.0378 [-0.0466, -0.0290] | -0.0254 [-0.0321, -0.0187] |
| bocpd | reset | -0.0651 [-0.0719, -0.0583] | -0.0601 [-0.0652, -0.0549] | -0.0326 [-0.0415, -0.0237] | -0.0342 [-0.0407, -0.0276] | -0.0239 [-0.0297, -0.0180] |

Contrasts between methods:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M1 - nomatch:M1 | e0.45:M1 - nomatch:M1 | e0.45:M1 - M1 | rand:M1 - nomatch:M1 | e0.45:rand:M1 - rand:M1 |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0522 [-0.0595, -0.0448] | -0.0527 [-0.0599, -0.0456] | -0.0606 [-0.0680, -0.0532] | -0.0714 [-0.0790, -0.0639] | -0.0108 [-0.0132, -0.0085] | -0.0084 [-0.0126, -0.0042] | -0.0103 [-0.0149, -0.0057] |
| oracle | reset | -0.0457 [-0.0524, -0.0389] | -0.0464 [-0.0540, -0.0389] | -0.0515 [-0.0586, -0.0444] | -0.0647 [-0.0726, -0.0569] | -0.0133 [-0.0165, -0.0100] | -0.0058 [-0.0089, -0.0027] | -0.0125 [-0.0157, -0.0092] |
| wcusum | random | -0.0133 [-0.0188, -0.0078] | -0.0282 [-0.0340, -0.0223] | -0.0208 [-0.0267, -0.0149] | +0.0070 [-0.0021, +0.0161] | +0.0278 [+0.0214, +0.0342] | -0.0075 [-0.0115, -0.0034] | +0.0427 [+0.0343, +0.0510] |
| wcusum | reset | -0.0102 [-0.0151, -0.0053] | -0.0234 [-0.0292, -0.0176] | -0.0133 [-0.0173, -0.0092] | +0.0125 [+0.0041, +0.0209] | +0.0257 [+0.0185, +0.0330] | -0.0031 [-0.0066, +0.0004] | +0.0390 [+0.0286, +0.0493] |
| bocpd | random | -0.0351 [-0.0397, -0.0305] | -0.0390 [-0.0450, -0.0330] | -0.0381 [-0.0431, -0.0330] | -0.0295 [-0.0366, -0.0225] | +0.0085 [+0.0052, +0.0119] | -0.0030 [-0.0078, +0.0018] | +0.0124 [+0.0076, +0.0173] |
| bocpd | reset | -0.0309 [-0.0355, -0.0263] | -0.0362 [-0.0417, -0.0307] | -0.0325 [-0.0372, -0.0277] | -0.0275 [-0.0341, -0.0208] | +0.0050 [+0.0013, +0.0087] | -0.0016 [-0.0059, +0.0027] | +0.0103 [+0.0052, +0.0154] |

Levels:

| tau_source | phase | plain/PS | plain/M1 | plain/e0.45:M1 | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.3304 [0.3205, 0.3402] | 0.2941 [0.2843, 0.3040] | 0.2833 [0.2744, 0.2922] | 0.3547 [0.3450, 0.3645] | 0.3463 [0.3370, 0.3556] | 0.3360 [0.3271, 0.3449] |
| oracle | reset | 0.3275 [0.3164, 0.3385] | 0.2960 [0.2857, 0.3062] | 0.2827 [0.2733, 0.2922] | 0.3474 [0.3351, 0.3598] | 0.3416 [0.3298, 0.3535] | 0.3292 [0.3167, 0.3416] |
| wcusum | random | 0.4058 [0.3932, 0.4184] | 0.3369 [0.3264, 0.3474] | 0.3647 [0.3519, 0.3774] | 0.3577 [0.3463, 0.3691] | 0.3502 [0.3394, 0.3611] | 0.3929 [0.3781, 0.4077] |
| wcusum | reset | 0.3983 [0.3861, 0.4106] | 0.3353 [0.3244, 0.3462] | 0.3610 [0.3485, 0.3736] | 0.3485 [0.3373, 0.3598] | 0.3454 [0.3343, 0.3566] | 0.3844 [0.3697, 0.3992] |
| bocpd | random | 0.3552 [0.3446, 0.3657] | 0.2822 [0.2730, 0.2915] | 0.2908 [0.2820, 0.2996] | 0.3203 [0.3078, 0.3328] | 0.3173 [0.3055, 0.3292] | 0.3298 [0.3171, 0.3425] |
| bocpd | reset | 0.3445 [0.3340, 0.3550] | 0.2795 [0.2707, 0.2883] | 0.2845 [0.2759, 0.2930] | 0.3119 [0.3010, 0.3229] | 0.3103 [0.3010, 0.3197] | 0.3207 [0.3091, 0.3322] |

Both thresholds beat the baseline and their random controls in every cell. The equal-weight pool and the random
controls are worse than the baseline with oracle tau and better with detected tau.

**The same metric by detection state (secondary).** With detected tau a part of these forecasts is made before the local
learner has restarted on the revisit, so by the learner of the previous segment. Share of the `rev3` forecasts before and
after the restart:

| tau_source | phase | rev3_before | rev3_after |
|---|---|---|---|
| oracle | random | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] |
| oracle | reset | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] |
| wcusum | random | 0.476 [0.457, 0.495] | 0.524 [0.505, 0.543] |
| wcusum | reset | 0.473 [0.453, 0.493] | 0.527 [0.507, 0.547] |
| bocpd | random | 0.364 [0.346, 0.382] | 0.636 [0.618, 0.654] |
| bocpd | reset | 0.378 [0.358, 0.399] | 0.622 [0.601, 0.642] |

After the restart, each method minus the restart baseline, and the contrasts:

| tau_source | phase | M1 | e0.45:M1 | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0362 [-0.0446, -0.0279] | -0.0471 [-0.0540, -0.0401] | +0.0244 [+0.0155, +0.0332] | +0.0160 [+0.0071, +0.0248] | +0.0057 [-0.0012, +0.0126] |
| oracle | reset | -0.0315 [-0.0404, -0.0226] | -0.0447 [-0.0519, -0.0375] | +0.0200 [+0.0100, +0.0300] | +0.0142 [+0.0058, +0.0226] | +0.0017 [-0.0072, +0.0106] |
| wcusum | random | -0.0138 [-0.0256, -0.0019] | -0.0354 [-0.0444, -0.0264] | +0.0330 [+0.0190, +0.0471] | +0.0186 [+0.0070, +0.0301] | +0.0067 [-0.0024, +0.0158] |
| wcusum | reset | -0.0125 [-0.0241, -0.0009] | -0.0290 [-0.0387, -0.0194] | +0.0262 [+0.0135, +0.0388] | +0.0189 [+0.0074, +0.0303] | +0.0063 [-0.0021, +0.0147] |
| bocpd | random | -0.0766 [-0.0863, -0.0669] | -0.0850 [-0.0936, -0.0764] | -0.0102 [-0.0237, +0.0034] | -0.0130 [-0.0258, -0.0001] | -0.0175 [-0.0279, -0.0072] |
| bocpd | reset | -0.0690 [-0.0782, -0.0597] | -0.0786 [-0.0865, -0.0707] | -0.0078 [-0.0188, +0.0032] | -0.0100 [-0.0189, -0.0010] | -0.0152 [-0.0230, -0.0075] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M1 - nomatch:M1 | e0.45:M1 - nomatch:M1 | e0.45:M1 - M1 | rand:M1 - nomatch:M1 | e0.45:rand:M1 - rand:M1 |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0522 [-0.0595, -0.0448] | -0.0527 [-0.0599, -0.0456] | -0.0606 [-0.0680, -0.0532] | -0.0714 [-0.0790, -0.0639] | -0.0108 [-0.0132, -0.0085] | -0.0084 [-0.0126, -0.0042] | -0.0103 [-0.0149, -0.0057] |
| oracle | reset | -0.0457 [-0.0524, -0.0389] | -0.0464 [-0.0540, -0.0389] | -0.0515 [-0.0586, -0.0444] | -0.0647 [-0.0726, -0.0569] | -0.0133 [-0.0165, -0.0100] | -0.0058 [-0.0089, -0.0027] | -0.0125 [-0.0157, -0.0092] |
| wcusum | random | -0.0323 [-0.0398, -0.0248] | -0.0421 [-0.0500, -0.0341] | -0.0468 [-0.0542, -0.0394] | -0.0684 [-0.0776, -0.0591] | -0.0216 [-0.0267, -0.0165] | -0.0144 [-0.0207, -0.0082] | -0.0118 [-0.0180, -0.0057] |
| wcusum | reset | -0.0314 [-0.0384, -0.0244] | -0.0354 [-0.0426, -0.0281] | -0.0387 [-0.0438, -0.0335] | -0.0552 [-0.0633, -0.0471] | -0.0165 [-0.0218, -0.0113] | -0.0073 [-0.0125, -0.0021] | -0.0125 [-0.0194, -0.0056] |
| bocpd | random | -0.0637 [-0.0696, -0.0578] | -0.0675 [-0.0750, -0.0600] | -0.0665 [-0.0734, -0.0596] | -0.0748 [-0.0844, -0.0653] | -0.0084 [-0.0127, -0.0040] | -0.0028 [-0.0080, +0.0025] | -0.0046 [-0.0094, +0.0003] |
| bocpd | reset | -0.0590 [-0.0657, -0.0524] | -0.0634 [-0.0696, -0.0572] | -0.0612 [-0.0670, -0.0553] | -0.0708 [-0.0788, -0.0628] | -0.0097 [-0.0147, -0.0046] | -0.0021 [-0.0073, +0.0030] | -0.0053 [-0.0110, +0.0004] |

Before the restart:

| tau_source | phase | M1 | e0.45:M1 | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|
| wcusum | random | -0.1304 [-0.1437, -0.1172] | -0.0475 [-0.0556, -0.0394] | -0.1391 [-0.1562, -0.1220] | -0.1390 [-0.1545, -0.1235] | -0.0348 [-0.0429, -0.0267] |
| wcusum | reset | -0.1194 [-0.1327, -0.1062] | -0.0458 [-0.0550, -0.0366] | -0.1345 [-0.1508, -0.1183] | -0.1331 [-0.1494, -0.1169] | -0.0355 [-0.0456, -0.0254] |
| bocpd | random | -0.0695 [-0.0791, -0.0599] | -0.0293 [-0.0352, -0.0234] | -0.0826 [-0.0955, -0.0698] | -0.0857 [-0.0979, -0.0735] | -0.0414 [-0.0490, -0.0339] |
| bocpd | reset | -0.0589 [-0.0662, -0.0517] | -0.0279 [-0.0328, -0.0231] | -0.0750 [-0.0857, -0.0643] | -0.0760 [-0.0860, -0.0660] | -0.0382 [-0.0459, -0.0305] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M1 - nomatch:M1 | e0.45:M1 - nomatch:M1 | e0.45:M1 - M1 | rand:M1 - nomatch:M1 | e0.45:rand:M1 - rand:M1 |
|---|---|---|---|---|---|---|---|---|
| wcusum | random | +0.0086 [+0.0008, +0.0163] | -0.0127 [-0.0198, -0.0056] | +0.0086 [+0.0002, +0.0171] | +0.0916 [+0.0753, +0.1079] | +0.0829 [+0.0714, +0.0945] | +0.0001 [-0.0046, +0.0048] | +0.1042 [+0.0876, +0.1208] |
| wcusum | reset | +0.0137 [+0.0069, +0.0205] | -0.0103 [-0.0177, -0.0029] | +0.0151 [+0.0080, +0.0222] | +0.0887 [+0.0728, +0.1047] | +0.0736 [+0.0605, +0.0868] | +0.0014 [-0.0022, +0.0051] | +0.0976 [+0.0800, +0.1152] |
| bocpd | random | +0.0162 [+0.0093, +0.0230] | +0.0121 [+0.0064, +0.0178] | +0.0131 [+0.0053, +0.0209] | +0.0533 [+0.0409, +0.0657] | +0.0402 [+0.0319, +0.0485] | -0.0030 [-0.0103, +0.0042] | +0.0442 [+0.0335, +0.0550] |
| bocpd | reset | +0.0171 [+0.0108, +0.0233] | +0.0103 [+0.0034, +0.0172] | +0.0161 [+0.0107, +0.0214] | +0.0471 [+0.0370, +0.0572] | +0.0310 [+0.0238, +0.0382] | -0.0010 [-0.0067, +0.0047] | +0.0378 [+0.0277, +0.0479] |

After the restart the order is the same for all three tau sources: eps = 0.45, then eps = 1.5, and the equal-weight pool
and the random controls at or above the baseline (with BOCPD tau slightly below it). Before the restart every head with
broad history is far better than the baseline, the equal-weight pool most, and eps = 0.45 least: these forecasts are
made by the learner of the previous segment, and any history in the mixture hedges against it.

### 3.3 The same with the hard decision

| tau_source | phase | M0 | e0.45 | nomatch | rand | e0.45:rand |
|---|---|---|---|---|---|---|
| oracle | random | +0.325 [+0.247, +0.403] | +0.274 [+0.214, +0.334] | +0.165 [+0.088, +0.243] | +0.138 [+0.064, +0.212] | -0.109 [-0.176, -0.042] |
| oracle | reset | +0.265 [+0.221, +0.309] | +0.261 [+0.225, +0.297] | +0.128 [+0.061, +0.195] | +0.096 [+0.051, +0.141] | -0.067 [-0.129, -0.006] |
| wcusum | random | +0.523 [+0.453, +0.592] | +0.290 [+0.254, +0.326] | +0.402 [+0.297, +0.507] | +0.369 [+0.288, +0.449] | -0.107 [-0.165, -0.049] |
| wcusum | reset | +0.445 [+0.375, +0.514] | +0.253 [+0.215, +0.291] | +0.424 [+0.349, +0.499] | +0.351 [+0.273, +0.429] | -0.096 [-0.154, -0.037] |
| bocpd | random | +0.144 [+0.121, +0.167] | +0.128 [+0.106, +0.151] | +0.149 [+0.122, +0.175] | +0.129 [+0.105, +0.152] | +0.047 [+0.031, +0.062] |
| bocpd | reset | +0.124 [+0.104, +0.144] | +0.113 [+0.097, +0.130] | +0.136 [+0.114, +0.158] | +0.106 [+0.086, +0.126] | +0.044 [+0.028, +0.060] |

| tau_source | phase | M0 | e0.45 | nomatch | rand | e0.45:rand |
|---|---|---|---|---|---|---|
| oracle | random | -0.0168 [-0.0274, -0.0062] | -0.0274 [-0.0374, -0.0175] | +0.0661 [+0.0537, +0.0784] | +0.0626 [+0.0499, +0.0753] | +0.0744 [+0.0629, +0.0859] |
| oracle | reset | -0.0135 [-0.0244, -0.0027] | -0.0282 [-0.0377, -0.0187] | +0.0592 [+0.0464, +0.0721] | +0.0592 [+0.0481, +0.0703] | +0.0635 [+0.0516, +0.0755] |
| wcusum | random | -0.0522 [-0.0654, -0.0390] | -0.0261 [-0.0347, -0.0176] | -0.0169 [-0.0311, -0.0027] | -0.0225 [-0.0345, -0.0104] | +0.0380 [+0.0273, +0.0487] |
| wcusum | reset | -0.0488 [-0.0607, -0.0369] | -0.0216 [-0.0292, -0.0139] | -0.0261 [-0.0399, -0.0122] | -0.0252 [-0.0393, -0.0111] | +0.0345 [+0.0226, +0.0465] |
| bocpd | random | -0.0675 [-0.0763, -0.0587] | -0.0676 [-0.0750, -0.0602] | -0.0154 [-0.0270, -0.0037] | -0.0160 [-0.0267, -0.0054] | +0.0122 [+0.0017, +0.0227] |
| bocpd | reset | -0.0606 [-0.0690, -0.0523] | -0.0636 [-0.0705, -0.0567] | -0.0162 [-0.0272, -0.0052] | -0.0158 [-0.0239, -0.0077] | +0.0091 [+0.0009, +0.0173] |

| tau_source | phase | M0 - rand | e0.45 - e0.45:rand | M0 - nomatch | e0.45 - nomatch | e0.45 - M0 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0794 [-0.0885, -0.0703] | -0.1019 [-0.1121, -0.0916] | -0.0829 [-0.0915, -0.0742] | -0.0935 [-0.1030, -0.0840] | -0.0106 [-0.0136, -0.0077] |
| oracle | reset | -0.0728 [-0.0807, -0.0648] | -0.0917 [-0.1018, -0.0816] | -0.0727 [-0.0810, -0.0645] | -0.0874 [-0.0973, -0.0775] | -0.0147 [-0.0186, -0.0107] |
| wcusum | random | -0.0298 [-0.0371, -0.0224] | -0.0641 [-0.0723, -0.0560] | -0.0353 [-0.0432, -0.0275] | -0.0093 [-0.0207, +0.0022] | +0.0261 [+0.0174, +0.0348] |
| wcusum | reset | -0.0236 [-0.0306, -0.0166] | -0.0561 [-0.0663, -0.0459] | -0.0228 [-0.0282, -0.0173] | +0.0045 [-0.0060, +0.0150] | +0.0272 [+0.0189, +0.0356] |
| bocpd | random | -0.0515 [-0.0573, -0.0457] | -0.0798 [-0.0893, -0.0704] | -0.0522 [-0.0590, -0.0453] | -0.0522 [-0.0608, -0.0437] | -0.0001 [-0.0035, +0.0033] |
| bocpd | reset | -0.0448 [-0.0510, -0.0386] | -0.0726 [-0.0815, -0.0637] | -0.0444 [-0.0502, -0.0387] | -0.0474 [-0.0555, -0.0393] | -0.0029 [-0.0075, +0.0016] |

With the hard decision the random controls are 0.06 to 0.08 worse than the baseline on primary 2 with oracle tau; the
method is 0.024 to 0.102 better than its control in every cell. The log score of the strict random control falls below
the baseline with oracle and wCUSUM tau.

## 4. Random-history control

### 4.1 The method minus its control, all forecasts

Log score:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | +0.015 [+0.001, +0.028] | +0.041 [+0.024, +0.058] | +0.187 [+0.139, +0.235] | +0.383 [+0.333, +0.433] |
| oracle | reset | +0.016 [+0.007, +0.026] | +0.027 [+0.012, +0.042] | +0.169 [+0.139, +0.199] | +0.328 [+0.268, +0.388] |
| wcusum | random | +0.007 [-0.002, +0.017] | +0.016 [+0.001, +0.032] | +0.154 [+0.112, +0.196] | +0.397 [+0.340, +0.454] |
| wcusum | reset | -0.003 [-0.013, +0.006] | +0.012 [-0.001, +0.025] | +0.094 [+0.068, +0.119] | +0.349 [+0.305, +0.393] |
| bocpd | random | -0.020 [-0.028, -0.013] | -0.009 [-0.019, +0.001] | +0.015 [+0.006, +0.024] | +0.082 [+0.065, +0.098] |
| bocpd | reset | -0.018 [-0.027, -0.010] | -0.017 [-0.025, -0.009] | +0.018 [+0.008, +0.028] | +0.069 [+0.056, +0.083] |

RMSE:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0250 [-0.0285, -0.0214] | -0.0266 [-0.0298, -0.0235] | -0.0601 [-0.0667, -0.0536] | -0.0766 [-0.0821, -0.0711] |
| oracle | reset | -0.0189 [-0.0214, -0.0163] | -0.0242 [-0.0276, -0.0208] | -0.0544 [-0.0607, -0.0482] | -0.0702 [-0.0784, -0.0620] |
| wcusum | random | -0.0186 [-0.0222, -0.0150] | -0.0267 [-0.0301, -0.0232] | -0.0472 [-0.0533, -0.0411] | -0.0787 [-0.0866, -0.0708] |
| wcusum | reset | -0.0160 [-0.0187, -0.0132] | -0.0230 [-0.0264, -0.0196] | -0.0403 [-0.0449, -0.0358] | -0.0708 [-0.0785, -0.0630] |
| bocpd | random | -0.0262 [-0.0292, -0.0232] | -0.0305 [-0.0337, -0.0272] | -0.0609 [-0.0668, -0.0550] | -0.0907 [-0.0981, -0.0834] |
| bocpd | reset | -0.0258 [-0.0285, -0.0231] | -0.0297 [-0.0328, -0.0267] | -0.0587 [-0.0630, -0.0544] | -0.0867 [-0.0933, -0.0800] |

CRPS:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0116 [-0.0133, -0.0099] | -0.0122 [-0.0138, -0.0107] | -0.0320 [-0.0359, -0.0281] | -0.0416 [-0.0448, -0.0383] |
| oracle | reset | -0.0086 [-0.0099, -0.0074] | -0.0112 [-0.0129, -0.0096] | -0.0286 [-0.0323, -0.0248] | -0.0379 [-0.0425, -0.0332] |
| wcusum | random | -0.0083 [-0.0102, -0.0063] | -0.0120 [-0.0137, -0.0103] | -0.0248 [-0.0288, -0.0208] | -0.0430 [-0.0477, -0.0383] |
| wcusum | reset | -0.0074 [-0.0087, -0.0060] | -0.0103 [-0.0120, -0.0086] | -0.0209 [-0.0236, -0.0183] | -0.0391 [-0.0437, -0.0346] |
| bocpd | random | -0.0101 [-0.0115, -0.0087] | -0.0120 [-0.0136, -0.0105] | -0.0275 [-0.0307, -0.0242] | -0.0439 [-0.0480, -0.0398] |
| bocpd | reset | -0.0099 [-0.0112, -0.0086] | -0.0113 [-0.0128, -0.0098] | -0.0259 [-0.0283, -0.0234] | -0.0407 [-0.0444, -0.0371] |

theta error:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0134 [-0.0219, -0.0049] | -0.0067 [-0.0149, +0.0015] | -0.0637 [-0.0882, -0.0393] | -0.0283 [-0.0462, -0.0105] |
| oracle | reset | -0.0046 [-0.0136, +0.0044] | -0.0084 [-0.0164, -0.0004] | -0.0664 [-0.0975, -0.0353] | -0.0301 [-0.0483, -0.0118] |
| wcusum | random | +0.0068 [-0.0038, +0.0174] | -0.0005 [-0.0062, +0.0052] | -0.0127 [-0.0334, +0.0079] | -0.0064 [-0.0218, +0.0089] |
| wcusum | reset | +0.0082 [-0.0003, +0.0167] | +0.0080 [+0.0002, +0.0158] | -0.0051 [-0.0221, +0.0118] | +0.0115 [-0.0029, +0.0260] |
| bocpd | random | +0.0092 [+0.0044, +0.0140] | +0.0072 [+0.0023, +0.0121] | -0.0025 [-0.0132, +0.0082] | +0.0085 [-0.0025, +0.0194] |
| bocpd | reset | +0.0082 [+0.0022, +0.0142] | +0.0073 [+0.0040, +0.0106] | -0.0039 [-0.0168, +0.0091] | +0.0084 [+0.0014, +0.0155] |

The fourth table is the theta error. RMSE and CRPS are better than the control in every cell; the log score is not;
the theta error is no better with detected tau (0.007 to 0.009 worse with BOCPD tau).

### 4.2 Where the choice of entrances matters

RMSE, the method minus its control, by position in the stream:

First three forecasts after the first batch of a true revisit (`rev3`, primary 2):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0522 [-0.0595, -0.0448] | -0.0527 [-0.0599, -0.0456] | -0.0794 [-0.0885, -0.0703] | -0.1019 [-0.1121, -0.0916] |
| oracle | reset | -0.0457 [-0.0524, -0.0389] | -0.0464 [-0.0540, -0.0389] | -0.0728 [-0.0807, -0.0648] | -0.0917 [-0.1018, -0.0816] |
| wcusum | random | -0.0133 [-0.0188, -0.0078] | -0.0282 [-0.0340, -0.0223] | -0.0298 [-0.0371, -0.0224] | -0.0641 [-0.0723, -0.0560] |
| wcusum | reset | -0.0102 [-0.0151, -0.0053] | -0.0234 [-0.0292, -0.0176] | -0.0236 [-0.0306, -0.0166] | -0.0561 [-0.0663, -0.0459] |
| bocpd | random | -0.0351 [-0.0397, -0.0305] | -0.0390 [-0.0450, -0.0330] | -0.0515 [-0.0573, -0.0457] | -0.0798 [-0.0893, -0.0704] |
| bocpd | reset | -0.0309 [-0.0355, -0.0263] | -0.0362 [-0.0417, -0.0307] | -0.0448 [-0.0510, -0.0386] | -0.0726 [-0.0815, -0.0637] |

Of these, the forecasts made after the restart on the revisit (`rev3_after`) and before it (`rev3_before`):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0522 [-0.0595, -0.0448] | -0.0527 [-0.0599, -0.0456] | -0.0794 [-0.0885, -0.0703] | -0.1019 [-0.1121, -0.0916] |
| oracle | reset | -0.0457 [-0.0524, -0.0389] | -0.0464 [-0.0540, -0.0389] | -0.0728 [-0.0807, -0.0648] | -0.0917 [-0.1018, -0.0816] |
| wcusum | random | -0.0323 [-0.0398, -0.0248] | -0.0421 [-0.0500, -0.0341] | -0.0561 [-0.0660, -0.0461] | -0.0970 [-0.1084, -0.0855] |
| wcusum | reset | -0.0314 [-0.0384, -0.0244] | -0.0354 [-0.0426, -0.0281] | -0.0509 [-0.0596, -0.0423] | -0.0830 [-0.0960, -0.0700] |
| bocpd | random | -0.0637 [-0.0696, -0.0578] | -0.0675 [-0.0750, -0.0600] | -0.0844 [-0.0915, -0.0774] | -0.1236 [-0.1349, -0.1124] |
| bocpd | reset | -0.0590 [-0.0657, -0.0524] | -0.0634 [-0.0696, -0.0572] | -0.0775 [-0.0862, -0.0688] | -0.1134 [-0.1238, -0.1030] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| wcusum | random | +0.0086 [+0.0008, +0.0163] | -0.0127 [-0.0198, -0.0056] | +0.0005 [-0.0087, +0.0097] | -0.0275 [-0.0368, -0.0182] |
| wcusum | reset | +0.0137 [+0.0069, +0.0205] | -0.0103 [-0.0177, -0.0029] | +0.0067 [-0.0029, +0.0163] | -0.0262 [-0.0371, -0.0153] |
| bocpd | random | +0.0162 [+0.0093, +0.0230] | +0.0121 [+0.0064, +0.0178] | +0.0080 [-0.0010, +0.0170] | -0.0016 [-0.0113, +0.0081] |
| bocpd | reset | +0.0171 [+0.0108, +0.0233] | +0.0103 [+0.0034, +0.0172] | +0.0104 [+0.0034, +0.0174] | -0.0035 [-0.0137, +0.0066] |

The same three forecasts of a first visit (`first3`):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0172 [-0.0222, -0.0123] | -0.0160 [-0.0265, -0.0056] | -0.0272 [-0.0353, -0.0190] | -0.0533 [-0.0685, -0.0381] |
| oracle | reset | -0.0109 [-0.0165, -0.0054] | -0.0218 [-0.0318, -0.0117] | -0.0205 [-0.0269, -0.0140] | -0.0556 [-0.0719, -0.0394] |
| wcusum | random | -0.0009 [-0.0081, +0.0062] | -0.0053 [-0.0143, +0.0037] | -0.0100 [-0.0154, -0.0046] | -0.0300 [-0.0435, -0.0165] |
| wcusum | reset | -0.0022 [-0.0082, +0.0038] | -0.0094 [-0.0149, -0.0040] | -0.0062 [-0.0133, +0.0009] | -0.0407 [-0.0560, -0.0254] |
| bocpd | random | -0.0075 [-0.0109, -0.0042] | -0.0159 [-0.0238, -0.0081] | -0.0155 [-0.0217, -0.0093] | -0.0487 [-0.0634, -0.0339] |
| bocpd | reset | -0.0097 [-0.0159, -0.0036] | -0.0177 [-0.0247, -0.0106] | -0.0210 [-0.0330, -0.0091] | -0.0571 [-0.0728, -0.0414] |

The first batch of a true segment (`pos1`), where nothing of the new regime has been seen:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | +0.0053 [+0.0021, +0.0085] | +0.0081 [+0.0041, +0.0121] | +0.0135 [+0.0069, +0.0201] | +0.0239 [+0.0163, +0.0315] |
| oracle | reset | +0.0056 [+0.0019, +0.0093] | +0.0104 [+0.0070, +0.0138] | +0.0173 [+0.0092, +0.0255] | +0.0275 [+0.0215, +0.0335] |
| wcusum | random | +0.0069 [+0.0022, +0.0117] | +0.0112 [+0.0071, +0.0153] | +0.0153 [+0.0093, +0.0212] | +0.0353 [+0.0265, +0.0442] |
| wcusum | reset | +0.0086 [+0.0045, +0.0126] | +0.0124 [+0.0079, +0.0169] | +0.0134 [+0.0074, +0.0194] | +0.0251 [+0.0150, +0.0352] |
| bocpd | random | +0.0119 [+0.0066, +0.0172] | +0.0137 [+0.0090, +0.0184] | +0.0284 [+0.0207, +0.0362] | +0.0369 [+0.0273, +0.0465] |
| bocpd | reset | +0.0097 [+0.0060, +0.0134] | +0.0133 [+0.0094, +0.0173] | +0.0245 [+0.0188, +0.0303] | +0.0417 [+0.0324, +0.0509] |

Forecasts before the restart (`undetected`):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | +0.0053 [+0.0021, +0.0085] | +0.0081 [+0.0041, +0.0121] | +0.0135 [+0.0069, +0.0201] | +0.0239 [+0.0163, +0.0315] |
| oracle | reset | +0.0056 [+0.0019, +0.0093] | +0.0104 [+0.0070, +0.0138] | +0.0173 [+0.0092, +0.0255] | +0.0275 [+0.0215, +0.0335] |
| wcusum | random | -0.0005 [-0.0044, +0.0034] | -0.0076 [-0.0110, -0.0042] | -0.0129 [-0.0197, -0.0061] | -0.0195 [-0.0278, -0.0112] |
| wcusum | reset | +0.0033 [+0.0006, +0.0060] | -0.0040 [-0.0076, -0.0005] | -0.0045 [-0.0108, +0.0018] | -0.0170 [-0.0235, -0.0104] |
| bocpd | random | +0.0109 [+0.0073, +0.0144] | +0.0101 [+0.0073, +0.0129] | +0.0085 [+0.0011, +0.0159] | +0.0086 [+0.0030, +0.0143] |
| bocpd | reset | +0.0085 [+0.0050, +0.0121] | +0.0077 [+0.0044, +0.0110] | +0.0051 [+0.0005, +0.0097] | +0.0078 [+0.0014, +0.0141] |

First three forecasts after a restart that follows a true change (`det3_change`):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.0478 [-0.0545, -0.0411] | -0.0481 [-0.0550, -0.0413] | -0.0729 [-0.0811, -0.0647] | -0.0958 [-0.1056, -0.0859] |
| oracle | reset | -0.0413 [-0.0472, -0.0354] | -0.0434 [-0.0499, -0.0368] | -0.0662 [-0.0733, -0.0592] | -0.0872 [-0.0965, -0.0779] |
| wcusum | random | -0.0291 [-0.0357, -0.0226] | -0.0384 [-0.0451, -0.0318] | -0.0547 [-0.0625, -0.0469] | -0.0938 [-0.1030, -0.0845] |
| wcusum | reset | -0.0272 [-0.0328, -0.0216] | -0.0331 [-0.0384, -0.0277] | -0.0487 [-0.0561, -0.0412] | -0.0828 [-0.0930, -0.0725] |
| bocpd | random | -0.0540 [-0.0589, -0.0492] | -0.0603 [-0.0666, -0.0540] | -0.0768 [-0.0835, -0.0702] | -0.1185 [-0.1285, -0.1085] |
| bocpd | reset | -0.0502 [-0.0565, -0.0438] | -0.0576 [-0.0632, -0.0520] | -0.0706 [-0.0786, -0.0626] | -0.1113 [-0.1200, -0.1025] |

First three forecasts after a false alarm (`det3_false`):

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| wcusum | random | -0.0283 [-0.0344, -0.0223] | -0.0395 [-0.0459, -0.0331] | -0.0502 [-0.0574, -0.0430] | -0.0955 [-0.1065, -0.0845] |
| wcusum | reset | -0.0291 [-0.0343, -0.0240] | -0.0326 [-0.0375, -0.0276] | -0.0506 [-0.0566, -0.0445] | -0.0835 [-0.0915, -0.0756] |
| bocpd | random | -0.0507 [-0.0569, -0.0444] | -0.0590 [-0.0655, -0.0525] | -0.0714 [-0.0793, -0.0634] | -0.1126 [-0.1240, -0.1011] |
| bocpd | reset | -0.0478 [-0.0521, -0.0435] | -0.0543 [-0.0612, -0.0474] | -0.0675 [-0.0729, -0.0621] | -0.1064 [-0.1173, -0.0955] |

Log score on the same subsets:

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | +0.059 [+0.047, +0.070] | +0.093 [+0.079, +0.106] | +0.220 [+0.163, +0.277] | +0.411 [+0.342, +0.479] |
| oracle | reset | +0.051 [+0.043, +0.059] | +0.072 [+0.057, +0.086] | +0.174 [+0.133, +0.214] | +0.317 [+0.256, +0.377] |
| wcusum | random | -0.018 [-0.039, +0.002] | +0.035 [+0.012, +0.058] | +0.071 [+0.021, +0.121] | +0.330 [+0.265, +0.395] |
| wcusum | reset | -0.034 [-0.050, -0.019] | +0.008 [-0.013, +0.029] | +0.047 [+0.008, +0.085] | +0.254 [+0.199, +0.310] |
| bocpd | random | -0.003 [-0.010, +0.005] | +0.015 [+0.004, +0.026] | +0.021 [+0.011, +0.031] | +0.108 [+0.082, +0.133] |
| bocpd | reset | -0.004 [-0.012, +0.005] | +0.013 [+0.001, +0.025] | +0.023 [+0.011, +0.036] | +0.101 [+0.076, +0.127] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.418 [-0.555, -0.281] | -0.407 [-0.547, -0.266] | -0.440 [-0.616, -0.264] | -0.404 [-0.592, -0.215] |
| oracle | reset | -0.250 [-0.370, -0.129] | -0.440 [-0.583, -0.297] | -0.219 [-0.358, -0.080] | -0.411 [-0.553, -0.269] |
| wcusum | random | -0.238 [-0.343, -0.133] | -0.596 [-0.738, -0.454] | -0.212 [-0.339, -0.084] | -0.552 [-0.700, -0.405] |
| wcusum | reset | -0.239 [-0.350, -0.128] | -0.439 [-0.575, -0.304] | -0.234 [-0.365, -0.103] | -0.373 [-0.512, -0.235] |
| bocpd | random | -0.471 [-0.572, -0.371] | -0.506 [-0.609, -0.404] | -0.490 [-0.595, -0.385] | -0.515 [-0.625, -0.405] |
| bocpd | reset | -0.452 [-0.557, -0.347] | -0.600 [-0.696, -0.504] | -0.478 [-0.583, -0.374] | -0.636 [-0.724, -0.548] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | -0.418 [-0.555, -0.281] | -0.407 [-0.547, -0.266] | -0.440 [-0.616, -0.264] | -0.404 [-0.592, -0.215] |
| oracle | reset | -0.250 [-0.370, -0.129] | -0.440 [-0.583, -0.297] | -0.219 [-0.358, -0.080] | -0.411 [-0.553, -0.269] |
| wcusum | random | -0.076 [-0.107, -0.045] | -0.142 [-0.185, -0.099] | +0.019 [-0.039, +0.078] | +0.028 [-0.049, +0.106] |
| wcusum | reset | -0.088 [-0.118, -0.057] | -0.112 [-0.155, -0.069] | -0.053 [-0.098, -0.009] | +0.043 [-0.013, +0.099] |
| bocpd | random | -0.222 [-0.267, -0.177] | -0.230 [-0.274, -0.187] | -0.223 [-0.270, -0.177] | -0.224 [-0.270, -0.178] |
| bocpd | reset | -0.210 [-0.258, -0.163] | -0.261 [-0.304, -0.218] | -0.212 [-0.260, -0.165] | -0.264 [-0.303, -0.224] |

| tau_source | phase | M1 - rand:M1 | e0.45:M1 - e0.45:rand:M1 | M0 - rand | e0.45 - e0.45:rand |
|---|---|---|---|---|---|
| oracle | random | +0.053 [+0.043, +0.063] | +0.092 [+0.080, +0.103] | +0.206 [+0.152, +0.260] | +0.409 [+0.339, +0.478] |
| oracle | reset | +0.047 [+0.040, +0.053] | +0.073 [+0.059, +0.087] | +0.161 [+0.126, +0.196] | +0.319 [+0.263, +0.376] |
| wcusum | random | +0.030 [+0.022, +0.039] | +0.075 [+0.058, +0.092] | +0.148 [+0.099, +0.198] | +0.427 [+0.361, +0.492] |
| wcusum | reset | +0.026 [+0.019, +0.033] | +0.054 [+0.043, +0.065] | +0.134 [+0.096, +0.172] | +0.405 [+0.354, +0.457] |
| bocpd | random | +0.036 [+0.032, +0.041] | +0.055 [+0.047, +0.063] | +0.077 [+0.067, +0.088] | +0.188 [+0.156, +0.219] |
| bocpd | reset | +0.035 [+0.029, +0.042] | +0.052 [+0.042, +0.063] | +0.078 [+0.063, +0.093] | +0.181 [+0.153, +0.208] |

The choice of entrances is worth most after a restart that follows a true change (0.027 to 0.060) and as much after a
false alarm (0.028 to 0.059). On first visits it is worth 0.001 to 0.022. On the first batch of a segment the method is
0.005 to 0.014 worse than its control. In log score the method is above its control after a restart (+0.03 to +0.09)
and 0.08 to 0.60 below it before the restart and on the first batch, which is why the two cancel over all forecasts.

### 4.3 The random control against the baseline and against the pool without matching

| tau_source | phase | rand:M1 - PS | e0.45:rand:M1 - PS | rand:M1 - nomatch:M1 | e0.45:rand:M1 - nomatch:M1 |
|---|---|---|---|---|---|
| oracle | random | +0.521 [+0.460, +0.582] | +0.403 [+0.350, +0.456] | -0.012 [-0.024, -0.001] | -0.130 [-0.151, -0.110] |
| oracle | reset | +0.489 [+0.445, +0.532] | +0.401 [+0.367, +0.436] | -0.020 [-0.030, -0.011] | -0.108 [-0.132, -0.084] |
| wcusum | random | +0.685 [+0.622, +0.749] | +0.400 [+0.368, +0.433] | -0.030 [-0.040, -0.021] | -0.315 [-0.358, -0.272] |
| wcusum | reset | +0.628 [+0.568, +0.687] | +0.375 [+0.342, +0.408] | -0.033 [-0.043, -0.023] | -0.286 [-0.327, -0.245] |
| bocpd | random | +0.223 [+0.198, +0.248] | +0.172 [+0.154, +0.190] | -0.012 [-0.018, -0.006] | -0.063 [-0.075, -0.050] |
| bocpd | reset | +0.201 [+0.181, +0.220] | +0.167 [+0.150, +0.183] | -0.017 [-0.023, -0.012] | -0.051 [-0.061, -0.041] |

| tau_source | phase | rand:M1 - PS | e0.45:rand:M1 - PS | rand:M1 - nomatch:M1 | e0.45:rand:M1 - nomatch:M1 |
|---|---|---|---|---|---|
| oracle | random | -0.0161 [-0.0205, -0.0117] | -0.0162 [-0.0199, -0.0124] | -0.0036 [-0.0051, -0.0020] | -0.0037 [-0.0061, -0.0012] |
| oracle | reset | -0.0176 [-0.0217, -0.0135] | -0.0174 [-0.0219, -0.0129] | -0.0037 [-0.0056, -0.0018] | -0.0035 [-0.0058, -0.0013] |
| wcusum | random | -0.0160 [-0.0212, -0.0107] | -0.0050 [-0.0091, -0.0008] | -0.0068 [-0.0091, -0.0045] | +0.0042 [+0.0001, +0.0083] |
| wcusum | reset | -0.0157 [-0.0207, -0.0107] | -0.0055 [-0.0102, -0.0009] | -0.0037 [-0.0054, -0.0020] | +0.0064 [+0.0034, +0.0095] |
| bocpd | random | -0.0055 [-0.0094, -0.0016] | -0.0044 [-0.0075, -0.0013] | -0.0046 [-0.0067, -0.0024] | -0.0035 [-0.0061, -0.0008] |
| bocpd | reset | -0.0035 [-0.0072, +0.0001] | -0.0042 [-0.0072, -0.0012] | -0.0034 [-0.0054, -0.0014] | -0.0041 [-0.0069, -0.0012] |

The random control at eps = 1.5 is 0.01 to 0.03 below the equal-weight pool in log score and 0.003 to 0.007 better in
RMSE: it behaves like the equal-weight pool.

### 4.4 Is the lower RMSE of eps = 0.45 from borrowing the right history, or from borrowing less?

Per seed, the difference between the two thresholds splits exactly into two parts:

    (e0.45:M1 - M1) = [ (e0.45:M1 - e0.45:rand:M1) - (M1 - rand:M1) ] + (e0.45:rand:M1 - rand:M1)

The first part is how much more the choice of entrances is worth at the strict threshold than at the tuned one. The second
part compares the two thresholds when both pool randomly drawn entrances: it holds what differs in when history is
borrowed, how many entrances are pooled and how concentrated the weights are, with the content made uninformative.

RMSE, all forecasts:

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0018 [-0.0039, +0.0003] | -0.0017 [-0.0038, +0.0005] | -0.0001 [-0.0025, +0.0023] | -0.0266 [-0.0298, -0.0235] | -0.0250 [-0.0285, -0.0214] |
| oracle | reset | -0.0051 [-0.0073, -0.0030] | -0.0053 [-0.0074, -0.0033] | +0.0002 [-0.0019, +0.0022] | -0.0242 [-0.0276, -0.0208] | -0.0189 [-0.0214, -0.0163] |
| wcusum | random | +0.0029 [-0.0001, +0.0059] | -0.0081 [-0.0111, -0.0051] | +0.0110 [+0.0075, +0.0146] | -0.0267 [-0.0301, -0.0232] | -0.0186 [-0.0222, -0.0150] |
| wcusum | reset | +0.0031 [+0.0000, +0.0062] | -0.0071 [-0.0093, -0.0048] | +0.0101 [+0.0073, +0.0130] | -0.0230 [-0.0264, -0.0196] | -0.0160 [-0.0187, -0.0132] |
| bocpd | random | -0.0032 [-0.0045, -0.0019] | -0.0043 [-0.0060, -0.0026] | +0.0011 [-0.0004, +0.0026] | -0.0305 [-0.0337, -0.0272] | -0.0262 [-0.0292, -0.0232] |
| bocpd | reset | -0.0046 [-0.0062, -0.0030] | -0.0039 [-0.0056, -0.0022] | -0.0007 [-0.0024, +0.0010] | -0.0297 [-0.0328, -0.0267] | -0.0258 [-0.0285, -0.0231] |

RMSE, `rev3` (primary 2):

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0108 [-0.0132, -0.0085] | -0.0005 [-0.0043, +0.0032] | -0.0103 [-0.0149, -0.0057] | -0.0527 [-0.0599, -0.0456] | -0.0522 [-0.0595, -0.0448] |
| oracle | reset | -0.0133 [-0.0165, -0.0100] | -0.0008 [-0.0056, +0.0040] | -0.0125 [-0.0157, -0.0092] | -0.0464 [-0.0540, -0.0389] | -0.0457 [-0.0524, -0.0389] |
| wcusum | random | +0.0278 [+0.0214, +0.0342] | -0.0149 [-0.0195, -0.0102] | +0.0427 [+0.0343, +0.0510] | -0.0282 [-0.0340, -0.0223] | -0.0133 [-0.0188, -0.0078] |
| wcusum | reset | +0.0257 [+0.0185, +0.0330] | -0.0132 [-0.0199, -0.0066] | +0.0390 [+0.0286, +0.0493] | -0.0234 [-0.0292, -0.0176] | -0.0102 [-0.0151, -0.0053] |
| bocpd | random | +0.0085 [+0.0052, +0.0119] | -0.0039 [-0.0085, +0.0008] | +0.0124 [+0.0076, +0.0173] | -0.0390 [-0.0450, -0.0330] | -0.0351 [-0.0397, -0.0305] |
| bocpd | reset | +0.0050 [+0.0013, +0.0087] | -0.0053 [-0.0099, -0.0007] | +0.0103 [+0.0052, +0.0154] | -0.0362 [-0.0417, -0.0307] | -0.0309 [-0.0355, -0.0263] |

RMSE, `rev3` after the restart and before the restart:

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0108 [-0.0132, -0.0085] | -0.0005 [-0.0043, +0.0032] | -0.0103 [-0.0149, -0.0057] | -0.0527 [-0.0599, -0.0456] | -0.0522 [-0.0595, -0.0448] |
| oracle | reset | -0.0133 [-0.0165, -0.0100] | -0.0008 [-0.0056, +0.0040] | -0.0125 [-0.0157, -0.0092] | -0.0464 [-0.0540, -0.0389] | -0.0457 [-0.0524, -0.0389] |
| wcusum | random | -0.0216 [-0.0267, -0.0165] | -0.0098 [-0.0145, -0.0051] | -0.0118 [-0.0180, -0.0057] | -0.0421 [-0.0500, -0.0341] | -0.0323 [-0.0398, -0.0248] |
| wcusum | reset | -0.0165 [-0.0218, -0.0113] | -0.0040 [-0.0114, +0.0033] | -0.0125 [-0.0194, -0.0056] | -0.0354 [-0.0426, -0.0281] | -0.0314 [-0.0384, -0.0244] |
| bocpd | random | -0.0084 [-0.0127, -0.0040] | -0.0038 [-0.0093, +0.0018] | -0.0046 [-0.0094, +0.0003] | -0.0675 [-0.0750, -0.0600] | -0.0637 [-0.0696, -0.0578] |
| bocpd | reset | -0.0097 [-0.0147, -0.0046] | -0.0044 [-0.0106, +0.0019] | -0.0053 [-0.0110, +0.0004] | -0.0634 [-0.0696, -0.0572] | -0.0590 [-0.0657, -0.0524] |

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| wcusum | random | +0.0829 [+0.0714, +0.0945] | -0.0212 [-0.0303, -0.0122] | +0.1042 [+0.0876, +0.1208] | -0.0127 [-0.0198, -0.0056] | +0.0086 [+0.0008, +0.0163] |
| wcusum | reset | +0.0736 [+0.0605, +0.0868] | -0.0240 [-0.0339, -0.0140] | +0.0976 [+0.0800, +0.1152] | -0.0103 [-0.0177, -0.0029] | +0.0137 [+0.0069, +0.0205] |
| bocpd | random | +0.0402 [+0.0319, +0.0485] | -0.0040 [-0.0117, +0.0036] | +0.0442 [+0.0335, +0.0550] | +0.0121 [+0.0064, +0.0178] | +0.0162 [+0.0093, +0.0230] |
| bocpd | reset | +0.0310 [+0.0238, +0.0382] | -0.0068 [-0.0125, -0.0010] | +0.0378 [+0.0277, +0.0479] | +0.0103 [+0.0034, +0.0172] | +0.0171 [+0.0108, +0.0233] |

RMSE, `first3`:

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0130 [-0.0233, -0.0027] | +0.0012 [-0.0090, +0.0114] | -0.0142 [-0.0290, +0.0007] | -0.0160 [-0.0265, -0.0056] | -0.0172 [-0.0222, -0.0123] |
| oracle | reset | -0.0306 [-0.0367, -0.0245] | -0.0108 [-0.0218, +0.0001] | -0.0198 [-0.0320, -0.0076] | -0.0218 [-0.0318, -0.0117] | -0.0109 [-0.0165, -0.0054] |
| wcusum | random | +0.0210 [+0.0053, +0.0367] | -0.0043 [-0.0161, +0.0074] | +0.0254 [+0.0112, +0.0395] | -0.0053 [-0.0143, +0.0037] | -0.0009 [-0.0081, +0.0062] |
| wcusum | reset | +0.0159 [+0.0010, +0.0307] | -0.0073 [-0.0141, -0.0004] | +0.0231 [+0.0094, +0.0369] | -0.0094 [-0.0149, -0.0040] | -0.0022 [-0.0082, +0.0038] |
| bocpd | random | +0.0125 [+0.0028, +0.0223] | -0.0084 [-0.0168, -0.0000] | +0.0209 [+0.0083, +0.0335] | -0.0159 [-0.0238, -0.0081] | -0.0075 [-0.0109, -0.0042] |
| bocpd | reset | -0.0134 [-0.0228, -0.0041] | -0.0079 [-0.0150, -0.0008] | -0.0055 [-0.0166, +0.0055] | -0.0177 [-0.0247, -0.0106] | -0.0097 [-0.0159, -0.0036] |

RMSE, first three forecasts after a restart (`det3`):

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.0111 [-0.0139, -0.0083] | -0.0003 [-0.0040, +0.0034] | -0.0108 [-0.0156, -0.0059] | -0.0481 [-0.0550, -0.0413] | -0.0478 [-0.0545, -0.0411] |
| oracle | reset | -0.0154 [-0.0185, -0.0124] | -0.0020 [-0.0062, +0.0021] | -0.0134 [-0.0166, -0.0102] | -0.0434 [-0.0499, -0.0368] | -0.0413 [-0.0472, -0.0354] |
| wcusum | random | -0.0109 [-0.0146, -0.0071] | -0.0088 [-0.0128, -0.0047] | -0.0021 [-0.0071, +0.0029] | -0.0328 [-0.0384, -0.0273] | -0.0241 [-0.0296, -0.0186] |
| wcusum | reset | -0.0100 [-0.0140, -0.0059] | -0.0046 [-0.0079, -0.0013] | -0.0053 [-0.0086, -0.0020] | -0.0278 [-0.0320, -0.0235] | -0.0231 [-0.0276, -0.0186] |
| bocpd | random | -0.0056 [-0.0086, -0.0025] | -0.0073 [-0.0108, -0.0038] | +0.0018 [-0.0014, +0.0049] | -0.0541 [-0.0596, -0.0486] | -0.0468 [-0.0516, -0.0420] |
| bocpd | reset | -0.0090 [-0.0120, -0.0061] | -0.0071 [-0.0106, -0.0037] | -0.0019 [-0.0049, +0.0011] | -0.0510 [-0.0561, -0.0459] | -0.0439 [-0.0482, -0.0395] |

Log score, all forecasts:

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.092 [-0.115, -0.069] | +0.026 [+0.011, +0.041] | -0.118 [-0.136, -0.100] | +0.041 [+0.024, +0.058] | +0.015 [+0.001, +0.028] |
| oracle | reset | -0.077 [-0.095, -0.058] | +0.011 [-0.006, +0.028] | -0.087 [-0.113, -0.062] | +0.027 [+0.012, +0.042] | +0.016 [+0.007, +0.026] |
| wcusum | random | -0.276 [-0.316, -0.236] | +0.009 [-0.006, +0.023] | -0.285 [-0.324, -0.245] | +0.016 [+0.001, +0.032] | +0.007 [-0.002, +0.017] |
| wcusum | reset | -0.237 [-0.274, -0.200] | +0.015 [+0.003, +0.028] | -0.253 [-0.293, -0.213] | +0.012 [-0.001, +0.025] | -0.003 [-0.013, +0.006] |
| bocpd | random | -0.039 [-0.047, -0.031] | +0.012 [+0.005, +0.018] | -0.051 [-0.061, -0.041] | -0.009 [-0.019, +0.001] | -0.020 [-0.028, -0.013] |
| bocpd | reset | -0.032 [-0.039, -0.026] | +0.002 [-0.004, +0.008] | -0.034 [-0.041, -0.026] | -0.017 [-0.025, -0.009] | -0.018 [-0.027, -0.010] |

Log score, before the restart (`undetected`):

| tau_source | phase | e0.45:M1 - M1 | choice of entrances | when, how many, how concentrated | e0.45:M1 - e0.45:rand:M1 | M1 - rand:M1 |
|---|---|---|---|---|---|---|
| oracle | random | -0.567 [-0.723, -0.411] | +0.011 [-0.161, +0.183] | -0.578 [-0.717, -0.439] | -0.407 [-0.547, -0.266] | -0.418 [-0.555, -0.281] |
| oracle | reset | -0.593 [-0.725, -0.461] | -0.191 [-0.375, -0.006] | -0.402 [-0.592, -0.213] | -0.440 [-0.583, -0.297] | -0.250 [-0.370, -0.129] |
| wcusum | random | -0.870 [-0.989, -0.751] | -0.066 [-0.116, -0.016] | -0.803 [-0.908, -0.699] | -0.142 [-0.185, -0.099] | -0.076 [-0.107, -0.045] |
| wcusum | reset | -0.725 [-0.848, -0.602] | -0.024 [-0.065, +0.016] | -0.701 [-0.821, -0.580] | -0.112 [-0.155, -0.069] | -0.088 [-0.118, -0.057] |
| bocpd | random | -0.205 [-0.246, -0.165] | -0.008 [-0.038, +0.021] | -0.197 [-0.243, -0.152] | -0.230 [-0.274, -0.187] | -0.222 [-0.267, -0.177] |
| bocpd | reset | -0.176 [-0.207, -0.145] | -0.051 [-0.081, -0.020] | -0.125 [-0.162, -0.089] | -0.261 [-0.304, -0.218] | -0.210 [-0.258, -0.163] |

**Second split, by which of the two is borrowing.** Every forecast is put into one cell by whether the strict head and
the tuned head forecast with history at that batch, and by whether the true segment is a revisit or a first visit. The
contribution of a cell is its share of the forecasts times the mean difference strict minus tuned inside it, so the cells
sum to the total. A head that is not borrowing forecasts with the local learner alone, so in the cells "only tuned
borrows" the strict head is the restart baseline. No cell has the strict head borrowing while the tuned head does not.

Share of the forecasts in each cell (M1 mixture; the hard decision has the same cells):

| tau_source | phase | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|
| oracle | random | 0.828 [0.821, 0.836] | 0.053 [0.047, 0.058] | 0.046 [0.037, 0.055] | 0.061 [0.055, 0.066] | 0.000 [0.000, 0.000] | 0.013 [0.011, 0.014] |
| oracle | reset | 0.838 [0.829, 0.847] | 0.055 [0.049, 0.060] | 0.036 [0.027, 0.044] | 0.058 [0.053, 0.064] | 0.000 [0.000, 0.000] | 0.013 [0.011, 0.014] |
| wcusum | random | 0.738 [0.721, 0.755] | 0.055 [0.050, 0.060] | 0.136 [0.119, 0.153] | 0.060 [0.055, 0.064] | 0.000 [-0.000, 0.000] | 0.011 [0.009, 0.013] |
| wcusum | reset | 0.739 [0.726, 0.752] | 0.054 [0.049, 0.058] | 0.135 [0.122, 0.147] | 0.060 [0.056, 0.065] | 0.000 [0.000, 0.000] | 0.012 [0.010, 0.014] |
| bocpd | random | 0.819 [0.810, 0.827] | 0.056 [0.051, 0.061] | 0.056 [0.047, 0.064] | 0.056 [0.051, 0.061] | 0.000 [0.000, 0.000] | 0.014 [0.012, 0.016] |
| bocpd | reset | 0.822 [0.814, 0.830] | 0.058 [0.053, 0.063] | 0.052 [0.044, 0.061] | 0.054 [0.049, 0.059] | 0.000 [0.000, 0.000] | 0.014 [0.012, 0.017] |

M1 mixture, contribution of each cell to `e0.45:M1 - M1` in RMSE (negative: the strict threshold is better):

| tau_source | phase | total | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0018 [-0.0039, +0.0003] | -0.0045 [-0.0061, -0.0030] | -0.0002 [-0.0006, +0.0003] | +0.0018 [+0.0010, +0.0026] | +0.0011 [+0.0003, +0.0019] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| oracle | reset | -0.0051 [-0.0073, -0.0030] | -0.0072 [-0.0091, -0.0053] | -0.0005 [-0.0009, -0.0001] | +0.0019 [+0.0009, +0.0028] | +0.0007 [-0.0000, +0.0014] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| wcusum | random | +0.0029 [-0.0001, +0.0059] | -0.0072 [-0.0093, -0.0051] | -0.0012 [-0.0016, -0.0008] | +0.0102 [+0.0085, +0.0119] | +0.0011 [+0.0005, +0.0017] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| wcusum | reset | +0.0031 [+0.0000, +0.0062] | -0.0058 [-0.0079, -0.0037] | -0.0007 [-0.0011, -0.0003] | +0.0086 [+0.0068, +0.0104] | +0.0009 [+0.0002, +0.0016] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| bocpd | random | -0.0032 [-0.0045, -0.0019] | -0.0046 [-0.0058, -0.0034] | -0.0006 [-0.0008, -0.0003] | +0.0019 [+0.0014, +0.0025] | +0.0000 [-0.0004, +0.0004] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| bocpd | reset | -0.0046 [-0.0062, -0.0030] | -0.0052 [-0.0065, -0.0038] | -0.0007 [-0.0009, -0.0004] | +0.0017 [+0.0010, +0.0024] | -0.0005 [-0.0008, -0.0001] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |

M1 mixture, mean difference in RMSE inside the cell:

| tau_source | phase | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|
| oracle | random | -0.0055 [-0.0073, -0.0036] | -0.0036 [-0.0120, +0.0049] | +0.0482 [+0.0204, +0.0760] | +0.0200 [+0.0060, +0.0341] |  | +0.0000 [+0.0000, +0.0000] |
| oracle | reset | -0.0086 [-0.0109, -0.0063] | -0.0095 [-0.0172, -0.0019] | +0.0466 [+0.0291, +0.0640] | +0.0110 [-0.0014, +0.0233] |  | +0.0000 [+0.0000, +0.0000] |
| wcusum | random | -0.0099 [-0.0127, -0.0071] | -0.0214 [-0.0287, -0.0142] | +0.0759 [+0.0669, +0.0849] | +0.0195 [+0.0087, +0.0304] | +0.0000 [+nan, +nan] | +0.0000 [+0.0000, +0.0000] |
| wcusum | reset | -0.0080 [-0.0108, -0.0051] | -0.0114 [-0.0184, -0.0044] | +0.0632 [+0.0522, +0.0742] | +0.0148 [+0.0029, +0.0267] |  | +0.0000 [+0.0000, +0.0000] |
| bocpd | random | -0.0057 [-0.0072, -0.0041] | -0.0114 [-0.0163, -0.0064] | +0.0365 [+0.0252, +0.0479] | +0.0008 [-0.0058, +0.0073] |  | +0.0000 [+0.0000, +0.0000] |
| bocpd | reset | -0.0063 [-0.0080, -0.0047] | -0.0128 [-0.0179, -0.0078] | +0.0404 [+0.0227, +0.0580] | -0.0105 [-0.0203, -0.0007] |  | +0.0000 [+0.0000, +0.0000] |

M1 mixture, contribution to the difference in log score (positive: the strict threshold is better):

| tau_source | phase | total | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.092 [-0.115, -0.069] | -0.023 [-0.032, -0.013] | -0.002 [-0.004, -0.000] | -0.036 [-0.047, -0.024] | -0.031 [-0.044, -0.019] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| oracle | reset | -0.077 [-0.095, -0.058] | -0.025 [-0.035, -0.015] | -0.003 [-0.006, -0.000] | -0.027 [-0.038, -0.017] | -0.021 [-0.031, -0.012] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| wcusum | random | -0.276 [-0.316, -0.236] | -0.069 [-0.081, -0.058] | -0.006 [-0.009, -0.003] | -0.168 [-0.197, -0.138] | -0.032 [-0.040, -0.025] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| wcusum | reset | -0.237 [-0.274, -0.200] | -0.063 [-0.076, -0.050] | -0.005 [-0.007, -0.003] | -0.135 [-0.161, -0.109] | -0.034 [-0.044, -0.025] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| bocpd | random | -0.039 [-0.047, -0.031] | -0.016 [-0.021, -0.011] | -0.002 [-0.004, -0.001] | -0.015 [-0.020, -0.010] | -0.005 [-0.007, -0.003] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| bocpd | reset | -0.032 [-0.039, -0.026] | -0.014 [-0.017, -0.010] | -0.001 [-0.002, -0.001] | -0.013 [-0.018, -0.009] | -0.004 [-0.006, -0.002] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |

Hard decision, contribution of each cell to `e0.45 - M0` in RMSE:

| tau_source | phase | total | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0156 [-0.0196, -0.0116] | -0.0065 [-0.0095, -0.0035] | -0.0000 [-0.0008, +0.0008] | -0.0010 [-0.0024, +0.0003] | -0.0081 [-0.0097, -0.0064] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| oracle | reset | -0.0212 [-0.0252, -0.0172] | -0.0108 [-0.0145, -0.0071] | -0.0007 [-0.0014, +0.0000] | -0.0007 [-0.0022, +0.0007] | -0.0090 [-0.0107, -0.0072] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| wcusum | random | -0.0167 [-0.0223, -0.0111] | -0.0119 [-0.0156, -0.0082] | -0.0011 [-0.0017, -0.0005] | +0.0039 [+0.0016, +0.0062] | -0.0076 [-0.0093, -0.0059] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| wcusum | reset | -0.0134 [-0.0185, -0.0084] | -0.0078 [-0.0112, -0.0044] | -0.0006 [-0.0013, +0.0001] | +0.0027 [+0.0002, +0.0052] | -0.0077 [-0.0092, -0.0062] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| bocpd | random | -0.0244 [-0.0270, -0.0217] | -0.0127 [-0.0144, -0.0109] | -0.0010 [-0.0014, -0.0006] | -0.0009 [-0.0017, -0.0001] | -0.0098 [-0.0115, -0.0082] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |
| bocpd | reset | -0.0264 [-0.0297, -0.0231] | -0.0133 [-0.0154, -0.0112] | -0.0013 [-0.0018, -0.0009] | -0.0009 [-0.0023, +0.0005] | -0.0108 [-0.0125, -0.0091] | +0.0000 [+0.0000, +0.0000] | +0.0000 [+0.0000, +0.0000] |

Hard decision, contribution to the difference in log score:

| tau_source | phase | total | both borrow, revisit | both borrow, first visit | only tuned borrows, revisit | only tuned borrows, first visit | neither borrows, revisit | neither borrows, first visit |
|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.051 [-0.095, -0.006] | -0.043 [-0.072, -0.014] | -0.008 [-0.013, -0.003] | -0.021 [-0.034, -0.009] | +0.021 [+0.003, +0.040] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| oracle | reset | -0.004 [-0.033, +0.025] | -0.020 [-0.046, +0.007] | -0.008 [-0.016, +0.001] | -0.013 [-0.024, -0.002] | +0.037 [+0.023, +0.051] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| wcusum | random | -0.233 [-0.281, -0.184] | -0.095 [-0.115, -0.075] | -0.011 [-0.018, -0.005] | -0.137 [-0.165, -0.109] | +0.011 [-0.003, +0.025] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| wcusum | reset | -0.192 [-0.240, -0.143] | -0.095 [-0.119, -0.072] | -0.011 [-0.016, -0.006] | -0.099 [-0.126, -0.072] | +0.013 [-0.000, +0.027] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| bocpd | random | -0.015 [-0.024, -0.007] | -0.014 [-0.020, -0.007] | -0.004 [-0.006, -0.001] | -0.010 [-0.015, -0.005] | +0.012 [+0.008, +0.016] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| bocpd | reset | -0.011 [-0.019, -0.003] | -0.012 [-0.017, -0.006] | -0.004 [-0.005, -0.002] | -0.009 [-0.013, -0.005] | +0.014 [+0.011, +0.016] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |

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

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.975 [0.969, 0.980] | 0.975 [0.969, 0.980] | 1.000 [1.000, 1.000] |
| oracle | reset | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.979 [0.974, 0.984] | 0.979 [0.974, 0.984] | 1.000 [1.000, 1.000] |
| wcusum | random | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.896 [0.884, 0.908] | 0.896 [0.884, 0.908] | 1.000 [1.000, 1.000] |
| wcusum | reset | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.902 [0.892, 0.912] | 0.902 [0.892, 0.912] | 1.000 [1.000, 1.000] |
| bocpd | random | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.957 [0.950, 0.963] | 0.957 [0.950, 0.963] | 1.000 [1.000, 1.000] |
| bocpd | reset | all | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.959 [0.952, 0.965] | 0.959 [0.952, 0.965] | 1.000 [1.000, 1.000] |

Total weight on entrances of the correct regime (0 when nothing is borrowed):

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.488 [0.473, 0.504] | 0.119 [0.114, 0.123] | 0.583 [0.562, 0.604] | 0.117 [0.113, 0.121] | 0.119 [0.115, 0.123] |
| oracle | reset | all | 0.486 [0.471, 0.501] | 0.119 [0.114, 0.123] | 0.578 [0.558, 0.599] | 0.117 [0.113, 0.122] | 0.119 [0.115, 0.123] |
| wcusum | random | all | 0.365 [0.350, 0.379] | 0.125 [0.120, 0.130] | 0.489 [0.469, 0.509] | 0.114 [0.109, 0.119] | 0.124 [0.119, 0.129] |
| wcusum | reset | all | 0.367 [0.351, 0.383] | 0.126 [0.121, 0.132] | 0.486 [0.464, 0.507] | 0.116 [0.110, 0.122] | 0.127 [0.122, 0.132] |
| bocpd | random | all | 0.431 [0.416, 0.447] | 0.124 [0.120, 0.129] | 0.550 [0.530, 0.571] | 0.121 [0.116, 0.126] | 0.124 [0.120, 0.129] |
| bocpd | reset | all | 0.430 [0.411, 0.449] | 0.123 [0.117, 0.129] | 0.550 [0.528, 0.572] | 0.119 [0.112, 0.125] | 0.123 [0.117, 0.129] |

The same, only at steps where history is borrowed:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.488 [0.473, 0.504] | 0.119 [0.114, 0.123] | 0.598 [0.576, 0.620] | 0.120 [0.115, 0.125] | 0.119 [0.115, 0.123] |
| oracle | reset | all | 0.486 [0.471, 0.501] | 0.119 [0.114, 0.123] | 0.590 [0.569, 0.612] | 0.120 [0.115, 0.125] | 0.119 [0.115, 0.123] |
| wcusum | random | all | 0.365 [0.350, 0.379] | 0.125 [0.120, 0.130] | 0.546 [0.524, 0.568] | 0.127 [0.122, 0.132] | 0.124 [0.119, 0.129] |
| wcusum | reset | all | 0.367 [0.351, 0.383] | 0.126 [0.121, 0.132] | 0.539 [0.515, 0.563] | 0.129 [0.122, 0.135] | 0.127 [0.122, 0.132] |
| bocpd | random | all | 0.431 [0.416, 0.447] | 0.124 [0.120, 0.129] | 0.575 [0.554, 0.596] | 0.127 [0.122, 0.132] | 0.124 [0.120, 0.129] |
| bocpd | reset | all | 0.430 [0.411, 0.449] | 0.123 [0.117, 0.129] | 0.574 [0.551, 0.597] | 0.124 [0.117, 0.131] | 0.123 [0.117, 0.129] |

Share of steps at which the closest entrance is of the correct regime:

| tau_source | phase | step | M0 | e0.45 |
|---|---|---|---|---|
| oracle | random | all | 0.746 [0.720, 0.772] | 0.746 [0.720, 0.772] |
| oracle | reset | all | 0.760 [0.740, 0.781] | 0.760 [0.740, 0.781] |
| wcusum | random | all | 0.655 [0.636, 0.673] | 0.655 [0.636, 0.673] |
| wcusum | reset | all | 0.659 [0.639, 0.680] | 0.659 [0.639, 0.680] |
| bocpd | random | all | 0.730 [0.711, 0.749] | 0.730 [0.711, 0.749] |
| bocpd | reset | all | 0.737 [0.719, 0.756] | 0.737 [0.719, 0.756] |

Number of entrances pooled:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 31.94 [31.90, 31.97] | 31.94 [31.90, 31.97] | 20.51 [19.85, 21.17] | 20.51 [19.85, 21.17] | 396.40 [388.96, 403.84] |
| oracle | reset | all | 31.94 [31.90, 31.97] | 31.94 [31.90, 31.97] | 20.76 [20.00, 21.52] | 20.76 [20.00, 21.52] | 396.40 [388.96, 403.84] |
| wcusum | random | all | 31.70 [31.63, 31.78] | 31.70 [31.63, 31.78] | 14.72 [13.79, 15.65] | 14.72 [13.79, 15.65] | 183.62 [176.40, 190.83] |
| wcusum | reset | all | 31.64 [31.50, 31.78] | 31.64 [31.50, 31.78] | 15.08 [14.14, 16.02] | 15.08 [14.14, 16.02] | 188.29 [181.73, 194.85] |
| bocpd | random | all | 31.78 [31.71, 31.86] | 31.78 [31.71, 31.86] | 18.27 [17.50, 19.05] | 18.27 [17.50, 19.05] | 249.07 [240.89, 257.25] |
| bocpd | reset | all | 31.85 [31.79, 31.91] | 31.85 [31.79, 31.91] | 18.63 [17.74, 19.52] | 18.63 [17.74, 19.52] | 249.85 [238.47, 261.23] |

True distance between the current mean curve and the pooled entrances, weighted by q (RMS over the design range; the
reference for the closest available entrance is the next table):

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.242 [0.235, 0.248] | 0.824 [0.785, 0.863] | 0.174 [0.168, 0.180] | 0.819 [0.779, 0.858] | 0.823 [0.784, 0.862] |
| oracle | reset | all | 0.224 [0.218, 0.230] | 0.802 [0.762, 0.842] | 0.159 [0.154, 0.164] | 0.797 [0.756, 0.837] | 0.802 [0.761, 0.842] |
| wcusum | random | all | 0.363 [0.348, 0.378] | 0.835 [0.794, 0.876] | 0.206 [0.200, 0.213] | 0.815 [0.776, 0.855] | 0.834 [0.793, 0.875] |
| wcusum | reset | all | 0.344 [0.332, 0.356] | 0.813 [0.773, 0.853] | 0.196 [0.190, 0.201] | 0.797 [0.757, 0.838] | 0.813 [0.773, 0.854] |
| bocpd | random | all | 0.297 [0.287, 0.307] | 0.830 [0.790, 0.870] | 0.190 [0.184, 0.195] | 0.822 [0.782, 0.862] | 0.830 [0.790, 0.870] |
| bocpd | reset | all | 0.281 [0.270, 0.292] | 0.809 [0.768, 0.850] | 0.175 [0.170, 0.181] | 0.801 [0.761, 0.842] | 0.809 [0.769, 0.850] |

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.012 [0.010, 0.013] | 0.012 [0.010, 0.013] | 0.012 [0.010, 0.013] | 0.012 [0.010, 0.013] | 0.012 [0.010, 0.013] |
| oracle | reset | all | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| wcusum | random | all | 0.065 [0.060, 0.070] | 0.065 [0.060, 0.070] | 0.065 [0.060, 0.070] | 0.065 [0.060, 0.070] | 0.065 [0.060, 0.070] |
| wcusum | reset | all | 0.054 [0.050, 0.058] | 0.054 [0.050, 0.058] | 0.054 [0.050, 0.058] | 0.054 [0.050, 0.058] | 0.054 [0.050, 0.058] |
| bocpd | random | all | 0.036 [0.033, 0.039] | 0.036 [0.033, 0.039] | 0.036 [0.033, 0.039] | 0.036 [0.033, 0.039] | 0.036 [0.033, 0.039] |
| bocpd | reset | all | 0.025 [0.023, 0.027] | 0.025 [0.023, 0.027] | 0.025 [0.023, 0.027] | 0.025 [0.023, 0.027] | 0.025 [0.023, 0.027] |

By search step, total weight on the correct regime:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | n=1 | 0.464 [0.448, 0.479] | 0.119 [0.114, 0.124] | 0.511 [0.492, 0.530] | 0.119 [0.113, 0.124] | 0.119 [0.115, 0.123] |
| oracle | random | n=6 | 0.516 [0.498, 0.533] | 0.119 [0.115, 0.123] | 0.623 [0.596, 0.649] | 0.116 [0.108, 0.124] | 0.119 [0.115, 0.123] |
| oracle | reset | n=1 | 0.466 [0.450, 0.481] | 0.118 [0.113, 0.123] | 0.509 [0.490, 0.527] | 0.119 [0.114, 0.124] | 0.119 [0.115, 0.123] |
| oracle | reset | n=6 | 0.512 [0.495, 0.529] | 0.119 [0.115, 0.124] | 0.627 [0.603, 0.652] | 0.113 [0.107, 0.120] | 0.119 [0.115, 0.123] |
| wcusum | random | n=1 | 0.379 [0.364, 0.394] | 0.128 [0.122, 0.133] | 0.503 [0.484, 0.522] | 0.126 [0.121, 0.132] | 0.127 [0.122, 0.132] |
| wcusum | random | n=6 | 0.374 [0.356, 0.392] | 0.123 [0.117, 0.130] | 0.458 [0.432, 0.483] | 0.099 [0.089, 0.109] | 0.122 [0.117, 0.128] |
| wcusum | reset | n=1 | 0.387 [0.372, 0.402] | 0.128 [0.123, 0.134] | 0.494 [0.474, 0.515] | 0.128 [0.121, 0.134] | 0.129 [0.124, 0.134] |
| wcusum | reset | n=6 | 0.376 [0.357, 0.395] | 0.125 [0.118, 0.131] | 0.463 [0.435, 0.492] | 0.105 [0.094, 0.116] | 0.125 [0.119, 0.130] |
| bocpd | random | n=1 | 0.440 [0.424, 0.457] | 0.125 [0.120, 0.130] | 0.530 [0.511, 0.549] | 0.127 [0.122, 0.133] | 0.126 [0.121, 0.130] |
| bocpd | random | n=6 | 0.441 [0.424, 0.457] | 0.124 [0.118, 0.130] | 0.555 [0.529, 0.581] | 0.117 [0.108, 0.126] | 0.123 [0.118, 0.128] |
| bocpd | reset | n=1 | 0.438 [0.420, 0.456] | 0.123 [0.117, 0.130] | 0.529 [0.509, 0.549] | 0.121 [0.114, 0.128] | 0.123 [0.117, 0.130] |
| bocpd | reset | n=6 | 0.443 [0.420, 0.466] | 0.124 [0.117, 0.132] | 0.562 [0.531, 0.593] | 0.122 [0.112, 0.132] | 0.124 [0.118, 0.131] |

At eps = 1.5 more than half of the borrowed weight is on other regimes, but on close ones: the borrowed entrances are
0.22 to 0.36 from the current curve, against 0.80 to 0.84 for random drawing and 0.00 to 0.07 for the closest entrance
that exists. At eps = 0.45 they are 0.16 to 0.21 away. The last-but-one table has the same column for every head: it is
the closest available entrance.

### 5.2 First visits

Share of search steps at which history is borrowed although the regime is new:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.999 [0.997, 1.001] | 0.999 [0.997, 1.001] | 0.540 [0.502, 0.578] | 0.540 [0.502, 0.578] | 1.000 [1.000, 1.000] |
| oracle | reset | all | 0.999 [0.998, 1.001] | 0.999 [0.998, 1.001] | 0.557 [0.522, 0.592] | 0.557 [0.522, 0.592] | 1.000 [1.000, 1.000] |
| wcusum | random | all | 0.998 [0.995, 1.002] | 0.998 [0.995, 1.002] | 0.431 [0.387, 0.476] | 0.431 [0.387, 0.476] | 1.000 [1.000, 1.000] |
| wcusum | reset | all | 0.997 [0.993, 1.001] | 0.997 [0.993, 1.001] | 0.436 [0.394, 0.478] | 0.436 [0.394, 0.478] | 1.000 [1.000, 1.000] |
| bocpd | random | all | 0.998 [0.996, 1.001] | 0.998 [0.996, 1.001] | 0.484 [0.448, 0.521] | 0.484 [0.448, 0.521] | 1.000 [1.000, 1.000] |
| bocpd | reset | all | 1.000 [0.999, 1.001] | 1.000 [0.999, 1.001] | 0.512 [0.474, 0.550] | 0.512 [0.474, 0.550] | 1.000 [1.000, 1.000] |

Number of entrances pooled:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 27.13 [26.50, 27.77] | 27.13 [26.50, 27.77] | 7.68 [6.46, 8.90] | 7.68 [6.46, 8.90] | 88.71 [79.50, 97.92] |
| oracle | reset | all | 27.28 [26.66, 27.91] | 27.28 [26.66, 27.91] | 8.38 [7.23, 9.53] | 8.38 [7.23, 9.53] | 88.71 [79.50, 97.92] |
| wcusum | random | all | 23.09 [21.80, 24.39] | 23.09 [21.80, 24.39] | 4.96 [4.00, 5.92] | 4.96 [4.00, 5.92] | 45.65 [39.71, 51.59] |
| wcusum | reset | all | 23.18 [21.69, 24.67] | 23.18 [21.69, 24.67] | 5.26 [4.11, 6.42] | 5.26 [4.11, 6.42] | 43.50 [37.20, 49.80] |
| bocpd | random | all | 24.33 [23.49, 25.16] | 24.33 [23.49, 25.16] | 6.09 [4.94, 7.23] | 6.09 [4.94, 7.23] | 56.19 [50.06, 62.33] |
| bocpd | reset | all | 25.38 [24.06, 26.70] | 25.38 [24.06, 26.70] | 6.75 [5.75, 7.74] | 6.75 [5.75, 7.74] | 58.76 [52.67, 64.84] |

True distance of what is borrowed, and of the closest entrance that exists:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.667 [0.635, 0.699] | 0.924 [0.875, 0.972] | 0.351 [0.335, 0.367] | 0.841 [0.789, 0.893] | 0.925 [0.877, 0.973] |
| oracle | reset | all | 0.648 [0.614, 0.681] | 0.905 [0.854, 0.956] | 0.344 [0.325, 0.363] | 0.803 [0.745, 0.861] | 0.907 [0.856, 0.958] |
| wcusum | random | all | 0.732 [0.696, 0.768] | 0.913 [0.865, 0.961] | 0.349 [0.333, 0.365] | 0.822 [0.765, 0.880] | 0.916 [0.868, 0.963] |
| wcusum | reset | all | 0.717 [0.682, 0.752] | 0.888 [0.842, 0.933] | 0.334 [0.315, 0.352] | 0.799 [0.733, 0.865] | 0.892 [0.846, 0.937] |
| bocpd | random | all | 0.734 [0.689, 0.779] | 0.944 [0.886, 1.002] | 0.357 [0.336, 0.378] | 0.840 [0.777, 0.904] | 0.943 [0.885, 1.001] |
| bocpd | reset | all | 0.706 [0.665, 0.746] | 0.917 [0.860, 0.974] | 0.337 [0.319, 0.355] | 0.818 [0.757, 0.880] | 0.917 [0.860, 0.974] |

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | all | 0.444 [0.419, 0.469] | 0.444 [0.419, 0.469] | 0.444 [0.419, 0.469] | 0.444 [0.419, 0.469] | 0.444 [0.419, 0.469] |
| oracle | reset | all | 0.435 [0.411, 0.459] | 0.435 [0.411, 0.459] | 0.435 [0.411, 0.459] | 0.435 [0.411, 0.459] | 0.435 [0.411, 0.459] |
| wcusum | random | all | 0.481 [0.448, 0.514] | 0.481 [0.448, 0.514] | 0.481 [0.448, 0.514] | 0.481 [0.448, 0.514] | 0.481 [0.448, 0.514] |
| wcusum | reset | all | 0.460 [0.432, 0.487] | 0.460 [0.432, 0.487] | 0.460 [0.432, 0.487] | 0.460 [0.432, 0.487] | 0.460 [0.432, 0.487] |
| bocpd | random | all | 0.475 [0.442, 0.509] | 0.475 [0.442, 0.509] | 0.475 [0.442, 0.509] | 0.475 [0.442, 0.509] | 0.475 [0.442, 0.509] |
| bocpd | reset | all | 0.464 [0.433, 0.495] | 0.464 [0.433, 0.495] | 0.464 [0.433, 0.495] | 0.464 [0.433, 0.495] | 0.464 [0.433, 0.495] |

By search step:

| tau_source | phase | step | M0 | rand | e0.45 | e0.45:rand | nomatch |
|---|---|---|---|---|---|---|---|
| oracle | random | n=1 | 0.996 [0.989, 1.004] | 0.996 [0.989, 1.004] | 0.763 [0.718, 0.808] | 0.763 [0.718, 0.808] | 1.000 [1.000, 1.000] |
| oracle | random | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.378 [0.320, 0.436] | 0.378 [0.320, 0.436] | 1.000 [1.000, 1.000] |
| oracle | reset | n=1 | 0.996 [0.989, 1.004] | 0.996 [0.989, 1.004] | 0.781 [0.740, 0.823] | 0.781 [0.740, 0.823] | 1.000 [1.000, 1.000] |
| oracle | reset | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.404 [0.353, 0.454] | 0.404 [0.353, 0.454] | 1.000 [1.000, 1.000] |
| wcusum | random | n=1 | 0.996 [0.987, 1.004] | 0.996 [0.987, 1.004] | 0.668 [0.617, 0.720] | 0.668 [0.617, 0.720] | 1.000 [1.000, 1.000] |
| wcusum | random | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.255 [0.215, 0.295] | 0.255 [0.215, 0.295] | 1.000 [1.000, 1.000] |
| wcusum | reset | n=1 | 0.994 [0.987, 1.002] | 0.994 [0.987, 1.002] | 0.700 [0.645, 0.755] | 0.700 [0.645, 0.755] | 1.000 [1.000, 1.000] |
| wcusum | reset | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.269 [0.204, 0.334] | 0.269 [0.204, 0.334] | 1.000 [1.000, 1.000] |
| bocpd | random | n=1 | 0.997 [0.992, 1.001] | 0.997 [0.992, 1.001] | 0.676 [0.633, 0.720] | 0.676 [0.633, 0.720] | 1.000 [1.000, 1.000] |
| bocpd | random | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.305 [0.254, 0.356] | 0.305 [0.254, 0.356] | 1.000 [1.000, 1.000] |
| bocpd | reset | n=1 | 0.997 [0.992, 1.003] | 0.997 [0.992, 1.003] | 0.698 [0.652, 0.744] | 0.698 [0.652, 0.744] | 1.000 [1.000, 1.000] |
| bocpd | reset | n=6 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.331 [0.274, 0.389] | 0.331 [0.274, 0.389] | 1.000 [1.000, 1.000] |

What eps = 0.45 borrows on a first visit is 0.33 to 0.36 from the current curve, closer than the closest entrance on an
average first visit (0.44 to 0.48), because it borrows only when something close exists. eps = 1.5 borrows entrances
0.65 to 0.73 away.

## 6. Interval width and coverage after a restart

First three forecasts after a restart of the local learner (`det3`). Nominal coverage is 0.90 and 0.50.

Coverage of the central 90% interval (levels):

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.804 [0.796, 0.811] | 0.879 [0.873, 0.885] | 0.907 [0.903, 0.911] | 0.876 [0.870, 0.881] | 0.901 [0.897, 0.905] | 0.864 [0.858, 0.869] | 0.899 [0.896, 0.902] | 0.896 [0.891, 0.900] | 0.890 [0.887, 0.894] |
| oracle | reset | 0.809 [0.804, 0.815] | 0.874 [0.868, 0.880] | 0.906 [0.901, 0.910] | 0.876 [0.871, 0.882] | 0.905 [0.900, 0.909] | 0.860 [0.854, 0.867] | 0.898 [0.894, 0.902] | 0.897 [0.893, 0.901] | 0.893 [0.888, 0.898] |
| wcusum | random | 0.790 [0.783, 0.798] | 0.863 [0.857, 0.869] | 0.893 [0.889, 0.897] | 0.852 [0.846, 0.857] | 0.877 [0.872, 0.881] | 0.853 [0.847, 0.860] | 0.889 [0.885, 0.894] | 0.889 [0.885, 0.894] | 0.870 [0.865, 0.876] |
| wcusum | reset | 0.794 [0.788, 0.799] | 0.860 [0.853, 0.866] | 0.889 [0.885, 0.893] | 0.847 [0.841, 0.852] | 0.873 [0.870, 0.877] | 0.855 [0.849, 0.861] | 0.886 [0.882, 0.891] | 0.884 [0.880, 0.888] | 0.869 [0.865, 0.873] |
| bocpd | random | 0.819 [0.812, 0.826] | 0.879 [0.875, 0.884] | 0.904 [0.901, 0.907] | 0.879 [0.875, 0.883] | 0.896 [0.893, 0.900] | 0.870 [0.865, 0.875] | 0.899 [0.896, 0.903] | 0.900 [0.897, 0.903] | 0.890 [0.886, 0.894] |
| bocpd | reset | 0.824 [0.818, 0.830] | 0.879 [0.876, 0.883] | 0.904 [0.902, 0.907] | 0.880 [0.877, 0.884] | 0.897 [0.894, 0.900] | 0.872 [0.868, 0.876] | 0.901 [0.897, 0.904] | 0.901 [0.897, 0.904] | 0.892 [0.888, 0.896] |

Coverage of the central 50% interval (levels):

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.433 [0.428, 0.439] | 0.511 [0.503, 0.518] | 0.529 [0.523, 0.535] | 0.509 [0.502, 0.516] | 0.525 [0.520, 0.531] | 0.499 [0.492, 0.505] | 0.520 [0.514, 0.526] | 0.513 [0.507, 0.519] | 0.509 [0.504, 0.514] |
| oracle | reset | 0.442 [0.437, 0.447] | 0.513 [0.505, 0.522] | 0.534 [0.527, 0.541] | 0.517 [0.509, 0.525] | 0.532 [0.526, 0.538] | 0.498 [0.491, 0.506] | 0.521 [0.514, 0.527] | 0.516 [0.509, 0.523] | 0.515 [0.509, 0.521] |
| wcusum | random | 0.426 [0.421, 0.431] | 0.499 [0.491, 0.507] | 0.520 [0.513, 0.526] | 0.494 [0.486, 0.501] | 0.505 [0.500, 0.511] | 0.489 [0.481, 0.498] | 0.512 [0.505, 0.518] | 0.512 [0.505, 0.518] | 0.496 [0.489, 0.502] |
| wcusum | reset | 0.430 [0.425, 0.434] | 0.498 [0.490, 0.506] | 0.518 [0.511, 0.525] | 0.488 [0.480, 0.495] | 0.504 [0.499, 0.509] | 0.491 [0.483, 0.499] | 0.513 [0.505, 0.520] | 0.508 [0.501, 0.514] | 0.494 [0.489, 0.500] |
| bocpd | random | 0.449 [0.443, 0.455] | 0.513 [0.509, 0.518] | 0.534 [0.529, 0.538] | 0.514 [0.509, 0.518] | 0.527 [0.524, 0.530] | 0.504 [0.499, 0.510] | 0.527 [0.522, 0.532] | 0.526 [0.522, 0.531] | 0.519 [0.513, 0.524] |
| bocpd | reset | 0.452 [0.447, 0.458] | 0.516 [0.511, 0.520] | 0.535 [0.530, 0.539] | 0.515 [0.510, 0.520] | 0.528 [0.523, 0.532] | 0.505 [0.500, 0.511] | 0.526 [0.521, 0.531] | 0.525 [0.520, 0.529] | 0.519 [0.514, 0.524] |

Width of the 90% interval (levels):

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.963 [0.956, 0.970] | 1.202 [1.189, 1.216] | 1.223 [1.210, 1.236] | 1.163 [1.151, 1.175] | 1.184 [1.173, 1.196] | 1.306 [1.291, 1.322] | 1.317 [1.301, 1.332] | 1.290 [1.273, 1.307] | 1.256 [1.241, 1.270] |
| oracle | reset | 0.967 [0.955, 0.979] | 1.202 [1.180, 1.225] | 1.224 [1.203, 1.245] | 1.168 [1.147, 1.189] | 1.190 [1.171, 1.209] | 1.301 [1.273, 1.328] | 1.309 [1.285, 1.334] | 1.286 [1.264, 1.309] | 1.255 [1.235, 1.274] |
| wcusum | random | 0.957 [0.949, 0.965] | 1.200 [1.177, 1.224] | 1.224 [1.205, 1.243] | 1.130 [1.112, 1.148] | 1.151 [1.137, 1.165] | 1.266 [1.240, 1.293] | 1.287 [1.265, 1.309] | 1.269 [1.248, 1.291] | 1.211 [1.194, 1.228] |
| wcusum | reset | 0.961 [0.953, 0.968] | 1.206 [1.183, 1.229] | 1.228 [1.209, 1.246] | 1.134 [1.118, 1.151] | 1.157 [1.144, 1.171] | 1.272 [1.246, 1.299] | 1.288 [1.266, 1.310] | 1.270 [1.249, 1.291] | 1.211 [1.196, 1.226] |
| bocpd | random | 0.970 [0.961, 0.978] | 1.060 [1.047, 1.072] | 1.108 [1.096, 1.121] | 1.011 [1.001, 1.021] | 1.071 [1.061, 1.082] | 1.160 [1.140, 1.180] | 1.200 [1.182, 1.218] | 1.196 [1.178, 1.215] | 1.170 [1.157, 1.184] |
| bocpd | reset | 0.962 [0.952, 0.971] | 1.054 [1.041, 1.066] | 1.100 [1.087, 1.113] | 1.005 [0.994, 1.016] | 1.062 [1.051, 1.073] | 1.153 [1.139, 1.167] | 1.189 [1.174, 1.203] | 1.182 [1.167, 1.198] | 1.159 [1.147, 1.172] |

Predictive sd, each method minus the restart baseline:

| tau_source | phase | M0 | M1 | e0.45 | e0.45:M1 | nomatch | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.0728 [+0.0692, +0.0763] | +0.0789 [+0.0756, +0.0822] | +0.0608 [+0.0575, +0.0641] | +0.0672 [+0.0642, +0.0703] | +0.1044 [+0.1006, +0.1082] | +0.1075 [+0.1039, +0.1111] | +0.0994 [+0.0953, +0.1035] | +0.0890 [+0.0858, +0.0922] |
| oracle | reset | +0.0716 [+0.0671, +0.0761] | +0.0782 [+0.0741, +0.0823] | +0.0611 [+0.0569, +0.0654] | +0.0679 [+0.0647, +0.0710] | +0.1015 [+0.0952, +0.1077] | +0.1041 [+0.0987, +0.1095] | +0.0971 [+0.0926, +0.1017] | +0.0874 [+0.0839, +0.0909] |
| wcusum | random | +0.0740 [+0.0674, +0.0805] | +0.0811 [+0.0762, +0.0860] | +0.0525 [+0.0477, +0.0573] | +0.0589 [+0.0559, +0.0620] | +0.0940 [+0.0869, +0.1011] | +0.1003 [+0.0949, +0.1058] | +0.0949 [+0.0896, +0.1002] | +0.0771 [+0.0733, +0.0810] |
| wcusum | reset | +0.0746 [+0.0686, +0.0806] | +0.0811 [+0.0768, +0.0854] | +0.0528 [+0.0489, +0.0567] | +0.0598 [+0.0574, +0.0622] | +0.0947 [+0.0875, +0.1020] | +0.0995 [+0.0939, +0.1052] | +0.0941 [+0.0890, +0.0993] | +0.0761 [+0.0729, +0.0793] |
| bocpd | random | +0.0274 [+0.0236, +0.0311] | +0.0422 [+0.0391, +0.0453] | +0.0127 [+0.0094, +0.0160] | +0.0309 [+0.0283, +0.0334] | +0.0579 [+0.0524, +0.0634] | +0.0700 [+0.0654, +0.0745] | +0.0689 [+0.0644, +0.0735] | +0.0610 [+0.0581, +0.0639] |
| bocpd | reset | +0.0280 [+0.0254, +0.0306] | +0.0422 [+0.0400, +0.0444] | +0.0131 [+0.0108, +0.0155] | +0.0305 [+0.0290, +0.0321] | +0.0582 [+0.0550, +0.0614] | +0.0690 [+0.0660, +0.0721] | +0.0671 [+0.0640, +0.0703] | +0.0602 [+0.0582, +0.0621] |

Coverage, each method minus the restart baseline:

| tau_source | phase | M0 | M1 | e0.45 | e0.45:M1 | nomatch | nomatch:M1 | rand:M1 | e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.075 [+0.067, +0.083] | +0.103 [+0.096, +0.110] | +0.072 [+0.065, +0.079] | +0.098 [+0.091, +0.104] | +0.060 [+0.052, +0.069] | +0.095 [+0.088, +0.103] | +0.092 [+0.085, +0.099] | +0.087 [+0.081, +0.093] |
| oracle | reset | +0.065 [+0.059, +0.071] | +0.096 [+0.092, +0.100] | +0.067 [+0.062, +0.072] | +0.096 [+0.092, +0.099] | +0.051 [+0.045, +0.057] | +0.089 [+0.084, +0.093] | +0.088 [+0.084, +0.092] | +0.083 [+0.079, +0.088] |
| wcusum | random | +0.073 [+0.066, +0.080] | +0.103 [+0.097, +0.108] | +0.061 [+0.056, +0.067] | +0.086 [+0.081, +0.091] | +0.063 [+0.055, +0.071] | +0.099 [+0.093, +0.104] | +0.099 [+0.094, +0.104] | +0.080 [+0.075, +0.084] |
| wcusum | reset | +0.066 [+0.059, +0.073] | +0.095 [+0.090, +0.100] | +0.053 [+0.048, +0.059] | +0.080 [+0.076, +0.084] | +0.061 [+0.054, +0.068] | +0.093 [+0.088, +0.098] | +0.090 [+0.086, +0.095] | +0.075 [+0.071, +0.079] |
| bocpd | random | +0.060 [+0.054, +0.066] | +0.085 [+0.079, +0.090] | +0.059 [+0.054, +0.065] | +0.077 [+0.072, +0.082] | +0.050 [+0.044, +0.056] | +0.080 [+0.074, +0.085] | +0.081 [+0.075, +0.086] | +0.070 [+0.066, +0.074] |
| bocpd | reset | +0.055 [+0.049, +0.062] | +0.080 [+0.075, +0.086] | +0.056 [+0.050, +0.062] | +0.073 [+0.068, +0.079] | +0.048 [+0.043, +0.054] | +0.077 [+0.072, +0.081] | +0.077 [+0.072, +0.082] | +0.068 [+0.064, +0.073] |

Restarts after a true change and after a false alarm, coverage of the 90% interval:

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.804 [0.796, 0.811] | 0.879 [0.873, 0.885] | 0.907 [0.903, 0.911] | 0.876 [0.870, 0.881] | 0.901 [0.897, 0.905] | 0.864 [0.858, 0.869] | 0.899 [0.896, 0.902] | 0.896 [0.891, 0.900] | 0.890 [0.887, 0.894] |
| oracle | reset | 0.809 [0.804, 0.815] | 0.874 [0.868, 0.880] | 0.906 [0.901, 0.910] | 0.876 [0.871, 0.882] | 0.905 [0.900, 0.909] | 0.860 [0.854, 0.867] | 0.898 [0.894, 0.902] | 0.897 [0.893, 0.901] | 0.893 [0.888, 0.898] |
| wcusum | random | 0.822 [0.814, 0.831] | 0.876 [0.870, 0.883] | 0.914 [0.910, 0.918] | 0.878 [0.872, 0.885] | 0.904 [0.900, 0.908] | 0.861 [0.856, 0.867] | 0.904 [0.901, 0.908] | 0.907 [0.903, 0.912] | 0.895 [0.890, 0.900] |
| wcusum | reset | 0.825 [0.818, 0.832] | 0.875 [0.868, 0.883] | 0.909 [0.904, 0.915] | 0.873 [0.865, 0.881] | 0.902 [0.897, 0.907] | 0.868 [0.860, 0.875] | 0.903 [0.898, 0.908] | 0.904 [0.899, 0.908] | 0.894 [0.889, 0.900] |
| bocpd | random | 0.842 [0.835, 0.849] | 0.898 [0.893, 0.903] | 0.926 [0.922, 0.930] | 0.903 [0.899, 0.908] | 0.920 [0.916, 0.924] | 0.885 [0.879, 0.890] | 0.918 [0.914, 0.921] | 0.920 [0.916, 0.923] | 0.911 [0.908, 0.915] |
| bocpd | reset | 0.849 [0.843, 0.855] | 0.896 [0.891, 0.901] | 0.924 [0.921, 0.928] | 0.903 [0.898, 0.908] | 0.921 [0.917, 0.924] | 0.886 [0.881, 0.891] | 0.917 [0.914, 0.921] | 0.917 [0.913, 0.921] | 0.914 [0.909, 0.918] |

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| wcusum | random | 0.825 [0.817, 0.833] | 0.885 [0.879, 0.891] | 0.915 [0.910, 0.919] | 0.882 [0.876, 0.889] | 0.909 [0.904, 0.914] | 0.870 [0.863, 0.878] | 0.907 [0.902, 0.912] | 0.908 [0.903, 0.912] | 0.899 [0.893, 0.904] |
| wcusum | reset | 0.830 [0.822, 0.838] | 0.882 [0.875, 0.889] | 0.914 [0.909, 0.919] | 0.878 [0.871, 0.885] | 0.908 [0.903, 0.912] | 0.872 [0.866, 0.879] | 0.907 [0.903, 0.912] | 0.906 [0.901, 0.911] | 0.900 [0.895, 0.905] |
| bocpd | random | 0.839 [0.831, 0.847] | 0.892 [0.886, 0.897] | 0.917 [0.913, 0.921] | 0.896 [0.891, 0.901] | 0.916 [0.912, 0.919] | 0.879 [0.872, 0.885] | 0.908 [0.903, 0.913] | 0.909 [0.905, 0.913] | 0.905 [0.901, 0.910] |
| bocpd | reset | 0.842 [0.834, 0.851] | 0.894 [0.890, 0.898] | 0.919 [0.916, 0.922] | 0.898 [0.894, 0.902] | 0.916 [0.913, 0.919] | 0.883 [0.877, 0.889] | 0.911 [0.907, 0.916] | 0.912 [0.909, 0.916] | 0.908 [0.904, 0.913] |

From the fourth forecast after a restart on (`det_late`):

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.785 [0.778, 0.793] | 0.827 [0.821, 0.833] | 0.866 [0.863, 0.869] | 0.817 [0.812, 0.823] | 0.850 [0.847, 0.854] | 0.808 [0.800, 0.815] | 0.869 [0.865, 0.872] | 0.864 [0.861, 0.868] | 0.847 [0.842, 0.851] |
| oracle | reset | 0.790 [0.785, 0.795] | 0.824 [0.819, 0.830] | 0.868 [0.864, 0.871] | 0.823 [0.817, 0.829] | 0.856 [0.851, 0.860] | 0.808 [0.801, 0.815] | 0.871 [0.868, 0.874] | 0.867 [0.864, 0.871] | 0.852 [0.847, 0.857] |
| wcusum | random | 0.774 [0.767, 0.781] | 0.831 [0.824, 0.838] | 0.867 [0.864, 0.871] | 0.799 [0.792, 0.807] | 0.824 [0.817, 0.831] | 0.819 [0.812, 0.827] | 0.873 [0.869, 0.877] | 0.868 [0.864, 0.872] | 0.821 [0.813, 0.828] |
| wcusum | reset | 0.780 [0.774, 0.786] | 0.835 [0.829, 0.841] | 0.870 [0.866, 0.874] | 0.804 [0.796, 0.811] | 0.829 [0.822, 0.836] | 0.831 [0.824, 0.837] | 0.876 [0.872, 0.880] | 0.871 [0.867, 0.875] | 0.825 [0.818, 0.833] |
| bocpd | random | 0.833 [0.830, 0.836] | 0.839 [0.836, 0.843] | 0.860 [0.857, 0.864] | 0.836 [0.833, 0.840] | 0.850 [0.846, 0.853] | 0.833 [0.827, 0.838] | 0.870 [0.867, 0.873] | 0.866 [0.863, 0.870] | 0.856 [0.853, 0.860] |
| bocpd | reset | 0.834 [0.830, 0.837] | 0.841 [0.837, 0.845] | 0.862 [0.859, 0.865] | 0.839 [0.836, 0.843] | 0.851 [0.847, 0.855] | 0.836 [0.830, 0.841] | 0.870 [0.867, 0.874] | 0.867 [0.864, 0.870] | 0.857 [0.853, 0.860] |

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.960 [0.954, 0.966] | 1.108 [1.094, 1.122] | 1.106 [1.096, 1.116] | 1.056 [1.045, 1.067] | 1.064 [1.055, 1.073] | 1.185 [1.173, 1.198] | 1.164 [1.154, 1.174] | 1.144 [1.134, 1.155] | 1.098 [1.089, 1.107] |
| oracle | reset | 0.965 [0.955, 0.976] | 1.119 [1.100, 1.139] | 1.118 [1.101, 1.134] | 1.067 [1.050, 1.083] | 1.073 [1.058, 1.088] | 1.200 [1.172, 1.228] | 1.173 [1.153, 1.193] | 1.150 [1.132, 1.168] | 1.107 [1.092, 1.122] |
| wcusum | random | 0.956 [0.950, 0.962] | 1.150 [1.130, 1.170] | 1.140 [1.128, 1.152] | 1.034 [1.021, 1.046] | 1.038 [1.030, 1.046] | 1.227 [1.205, 1.249] | 1.202 [1.189, 1.215] | 1.180 [1.166, 1.194] | 1.080 [1.070, 1.091] |
| wcusum | reset | 0.962 [0.955, 0.969] | 1.152 [1.131, 1.173] | 1.140 [1.126, 1.154] | 1.045 [1.033, 1.057] | 1.048 [1.039, 1.058] | 1.225 [1.200, 1.250] | 1.194 [1.177, 1.211] | 1.176 [1.158, 1.193] | 1.082 [1.071, 1.092] |
| bocpd | random | 0.924 [0.918, 0.930] | 1.019 [1.009, 1.029] | 1.001 [0.993, 1.009] | 0.959 [0.951, 0.966] | 0.960 [0.953, 0.967] | 1.121 [1.107, 1.136] | 1.071 [1.060, 1.082] | 1.057 [1.045, 1.068] | 1.020 [1.012, 1.028] |
| bocpd | reset | 0.925 [0.920, 0.929] | 1.022 [1.013, 1.032] | 1.006 [0.998, 1.014] | 0.964 [0.957, 0.972] | 0.963 [0.957, 0.970] | 1.124 [1.110, 1.137] | 1.073 [1.062, 1.083] | 1.059 [1.049, 1.070] | 1.022 [1.014, 1.029] |

Before the restart (`undetected`):

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.507 [0.493, 0.521] | 0.554 [0.539, 0.569] | 0.563 [0.547, 0.580] | 0.533 [0.518, 0.549] | 0.549 [0.532, 0.565] | 0.569 [0.552, 0.585] | 0.579 [0.562, 0.596] | 0.572 [0.556, 0.589] | 0.559 [0.542, 0.575] |
| oracle | reset | 0.508 [0.494, 0.521] | 0.551 [0.536, 0.565] | 0.565 [0.550, 0.581] | 0.533 [0.517, 0.548] | 0.548 [0.533, 0.564] | 0.565 [0.550, 0.580] | 0.578 [0.563, 0.594] | 0.571 [0.555, 0.588] | 0.560 [0.545, 0.576] |
| wcusum | random | 0.662 [0.653, 0.670] | 0.773 [0.767, 0.780] | 0.795 [0.789, 0.801] | 0.702 [0.691, 0.712] | 0.717 [0.706, 0.728] | 0.781 [0.772, 0.789] | 0.813 [0.807, 0.818] | 0.806 [0.801, 0.811] | 0.722 [0.710, 0.733] |
| wcusum | reset | 0.671 [0.661, 0.681] | 0.772 [0.763, 0.781] | 0.794 [0.785, 0.802] | 0.708 [0.696, 0.720] | 0.722 [0.709, 0.735] | 0.786 [0.778, 0.795] | 0.813 [0.805, 0.820] | 0.805 [0.798, 0.813] | 0.727 [0.714, 0.740] |
| bocpd | random | 0.647 [0.629, 0.665] | 0.700 [0.685, 0.715] | 0.703 [0.688, 0.719] | 0.669 [0.652, 0.687] | 0.677 [0.659, 0.694] | 0.724 [0.710, 0.738] | 0.728 [0.715, 0.742] | 0.726 [0.712, 0.739] | 0.698 [0.680, 0.715] |
| bocpd | reset | 0.655 [0.637, 0.672] | 0.705 [0.689, 0.721] | 0.709 [0.694, 0.725] | 0.676 [0.659, 0.693] | 0.684 [0.667, 0.702] | 0.728 [0.713, 0.743] | 0.735 [0.720, 0.749] | 0.730 [0.716, 0.744] | 0.704 [0.687, 0.720] |

All forecasts:

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.789 [0.782, 0.796] | 0.838 [0.832, 0.843] | 0.875 [0.872, 0.877] | 0.830 [0.825, 0.835] | 0.861 [0.858, 0.864] | 0.820 [0.813, 0.826] | 0.875 [0.872, 0.878] | 0.871 [0.868, 0.874] | 0.856 [0.853, 0.860] |
| oracle | reset | 0.794 [0.789, 0.799] | 0.835 [0.830, 0.840] | 0.876 [0.873, 0.879] | 0.835 [0.829, 0.840] | 0.866 [0.862, 0.870] | 0.819 [0.813, 0.825] | 0.877 [0.874, 0.880] | 0.874 [0.870, 0.877] | 0.861 [0.856, 0.865] |
| wcusum | random | 0.781 [0.774, 0.788] | 0.845 [0.838, 0.851] | 0.878 [0.875, 0.882] | 0.822 [0.815, 0.828] | 0.846 [0.841, 0.852] | 0.834 [0.827, 0.841] | 0.880 [0.876, 0.884] | 0.877 [0.873, 0.881] | 0.842 [0.835, 0.848] |
| wcusum | reset | 0.786 [0.781, 0.791] | 0.845 [0.840, 0.851] | 0.878 [0.874, 0.882] | 0.822 [0.816, 0.828] | 0.848 [0.843, 0.852] | 0.841 [0.835, 0.847] | 0.881 [0.877, 0.884] | 0.877 [0.873, 0.880] | 0.844 [0.838, 0.849] |
| bocpd | random | 0.827 [0.824, 0.831] | 0.856 [0.853, 0.860] | 0.879 [0.877, 0.881] | 0.854 [0.852, 0.857] | 0.869 [0.867, 0.872] | 0.848 [0.843, 0.853] | 0.882 [0.880, 0.884] | 0.881 [0.878, 0.883] | 0.870 [0.867, 0.873] |
| bocpd | reset | 0.830 [0.826, 0.833] | 0.857 [0.854, 0.860] | 0.880 [0.877, 0.882] | 0.856 [0.854, 0.859] | 0.870 [0.868, 0.873] | 0.851 [0.847, 0.855] | 0.883 [0.880, 0.885] | 0.881 [0.878, 0.883] | 0.872 [0.869, 0.874] |

| tau_source | phase | plain/PS | plain/M0 | plain/M1 | plain/e0.45 | plain/e0.45:M1 | plain/nomatch | plain/nomatch:M1 | plain/rand:M1 | plain/e0.45:rand:M1 |
|---|---|---|---|---|---|---|---|---|---|---|
| oracle | random | 0.961 [0.955, 0.966] | 1.128 [1.115, 1.142] | 1.131 [1.121, 1.141] | 1.079 [1.068, 1.090] | 1.090 [1.080, 1.099] | 1.211 [1.199, 1.224] | 1.197 [1.186, 1.207] | 1.176 [1.165, 1.186] | 1.132 [1.123, 1.140] |
| oracle | reset | 0.966 [0.955, 0.976] | 1.137 [1.118, 1.157] | 1.141 [1.124, 1.158] | 1.089 [1.072, 1.105] | 1.098 [1.083, 1.113] | 1.222 [1.194, 1.249] | 1.202 [1.181, 1.223] | 1.179 [1.161, 1.198] | 1.139 [1.124, 1.154] |
| wcusum | random | 0.957 [0.950, 0.963] | 1.171 [1.150, 1.193] | 1.176 [1.161, 1.190] | 1.074 [1.061, 1.088] | 1.086 [1.076, 1.095] | 1.243 [1.220, 1.267] | 1.238 [1.222, 1.254] | 1.218 [1.201, 1.235] | 1.136 [1.124, 1.148] |
| wcusum | reset | 0.961 [0.954, 0.968] | 1.175 [1.153, 1.196] | 1.177 [1.161, 1.192] | 1.083 [1.069, 1.096] | 1.094 [1.083, 1.104] | 1.245 [1.219, 1.270] | 1.233 [1.215, 1.252] | 1.215 [1.197, 1.234] | 1.136 [1.124, 1.147] |
| bocpd | random | 0.943 [0.937, 0.949] | 1.036 [1.025, 1.047] | 1.046 [1.037, 1.056] | 0.981 [0.973, 0.989] | 1.007 [0.999, 1.015] | 1.137 [1.121, 1.154] | 1.125 [1.112, 1.139] | 1.116 [1.102, 1.130] | 1.084 [1.073, 1.094] |
| bocpd | reset | 0.940 [0.934, 0.947] | 1.035 [1.025, 1.046] | 1.046 [1.036, 1.056] | 0.981 [0.973, 0.990] | 1.005 [0.997, 1.013] | 1.136 [1.123, 1.149] | 1.121 [1.109, 1.133] | 1.111 [1.098, 1.124] | 1.080 [1.070, 1.089] |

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

| tau_source | phase | PS | M0 | M1 | e0.45 | e0.45:M1 | nomatch:M1 | R2each | ctrl |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | +0.017 [+0.003, +0.031] | +0.047 [+0.021, +0.072] | +0.013 [+0.005, +0.021] | +0.022 [+0.004, +0.040] | +0.006 [-0.003, +0.015] | +0.023 [+0.013, +0.034] | +0.009 [+0.004, +0.015] | +0.008 [-0.003, +0.019] |
| oracle | reset | +0.006 [-0.004, +0.016] | +0.070 [+0.042, +0.097] | +0.008 [-0.000, +0.016] | +0.040 [+0.023, +0.058] | +0.012 [+0.004, +0.020] | +0.020 [+0.011, +0.028] | +0.008 [+0.003, +0.012] | +0.008 [-0.002, +0.018] |
| wcusum | random | -0.001 [-0.019, +0.018] | +0.055 [+0.029, +0.080] | +0.014 [+0.003, +0.024] | +0.020 [+0.002, +0.038] | +0.008 [-0.007, +0.023] | +0.029 [+0.018, +0.040] | +0.016 [+0.009, +0.024] | -0.002 [-0.019, +0.015] |
| wcusum | reset | -0.014 [-0.032, +0.004] | +0.054 [+0.028, +0.080] | +0.009 [-0.002, +0.020] | +0.016 [-0.004, +0.036] | -0.001 [-0.016, +0.015] | +0.016 [+0.006, +0.027] | +0.012 [+0.001, +0.022] | -0.015 [-0.033, +0.003] |
| bocpd | random | +0.004 [-0.008, +0.017] | +0.007 [-0.004, +0.018] | +0.003 [-0.003, +0.009] | -0.000 [-0.009, +0.009] | +0.000 [-0.005, +0.005] | +0.000 [-0.008, +0.008] | +0.003 [-0.003, +0.008] | +0.003 [-0.009, +0.014] |
| bocpd | reset | +0.008 [+0.002, +0.015] | +0.017 [+0.010, +0.025] | +0.010 [+0.004, +0.016] | +0.011 [+0.004, +0.019] | +0.006 [-0.000, +0.012] | +0.007 [+0.001, +0.013] | +0.008 [+0.001, +0.015] | +0.008 [+0.001, +0.015] |

| tau_source | phase | PS | M0 | M1 | e0.45 | e0.45:M1 | nomatch:M1 | R2each | ctrl |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0043 [-0.0057, -0.0028] | -0.0163 [-0.0223, -0.0104] | -0.0100 [-0.0134, -0.0066] | -0.0124 [-0.0170, -0.0078] | -0.0080 [-0.0107, -0.0053] | -0.0158 [-0.0195, -0.0120] | -0.0089 [-0.0119, -0.0059] | -0.0037 [-0.0052, -0.0023] |
| oracle | reset | -0.0050 [-0.0065, -0.0034] | -0.0241 [-0.0289, -0.0192] | -0.0140 [-0.0170, -0.0111] | -0.0159 [-0.0201, -0.0116] | -0.0097 [-0.0122, -0.0072] | -0.0150 [-0.0176, -0.0123] | -0.0123 [-0.0151, -0.0095] | -0.0051 [-0.0066, -0.0036] |
| wcusum | random | -0.0025 [-0.0046, -0.0005] | -0.0207 [-0.0263, -0.0151] | -0.0136 [-0.0173, -0.0098] | -0.0109 [-0.0155, -0.0064] | -0.0084 [-0.0116, -0.0052] | -0.0192 [-0.0235, -0.0148] | -0.0132 [-0.0170, -0.0093] | -0.0026 [-0.0048, -0.0004] |
| wcusum | reset | -0.0021 [-0.0049, +0.0007] | -0.0208 [-0.0279, -0.0138] | -0.0141 [-0.0186, -0.0095] | -0.0127 [-0.0180, -0.0073] | -0.0086 [-0.0123, -0.0048] | -0.0165 [-0.0209, -0.0121] | -0.0139 [-0.0185, -0.0093] | -0.0025 [-0.0055, +0.0004] |
| bocpd | random | -0.0017 [-0.0042, +0.0007] | -0.0075 [-0.0109, -0.0040] | -0.0047 [-0.0071, -0.0024] | -0.0046 [-0.0076, -0.0016] | -0.0031 [-0.0052, -0.0010] | -0.0077 [-0.0117, -0.0036] | -0.0047 [-0.0070, -0.0023] | -0.0016 [-0.0040, +0.0008] |
| bocpd | reset | -0.0014 [-0.0035, +0.0007] | -0.0110 [-0.0155, -0.0066] | -0.0082 [-0.0111, -0.0054] | -0.0067 [-0.0095, -0.0040] | -0.0054 [-0.0073, -0.0034] | -0.0107 [-0.0149, -0.0066] | -0.0082 [-0.0109, -0.0054] | -0.0015 [-0.0036, +0.0005] |

| tau_source | phase | PS | M0 | M1 | e0.45 | e0.45:M1 | nomatch:M1 | R2each | ctrl |
|---|---|---|---|---|---|---|---|---|---|
| oracle | random | -0.0264 [-0.0346, -0.0182] | -0.1470 [-0.1889, -0.1051] | -0.0673 [-0.0868, -0.0479] | -0.0928 [-0.1244, -0.0612] | -0.0465 [-0.0627, -0.0303] | -0.1087 [-0.1359, -0.0815] | -0.0473 [-0.0628, -0.0318] | -0.0212 [-0.0270, -0.0154] |
| oracle | reset | -0.0235 [-0.0307, -0.0163] | -0.1620 [-0.1982, -0.1257] | -0.0749 [-0.0923, -0.0575] | -0.0997 [-0.1254, -0.0739] | -0.0498 [-0.0646, -0.0350] | -0.1221 [-0.1486, -0.0956] | -0.0535 [-0.0677, -0.0394] | -0.0221 [-0.0284, -0.0158] |
| wcusum | random | -0.0111 [-0.0198, -0.0023] | -0.1563 [-0.1959, -0.1167] | -0.0841 [-0.1067, -0.0616] | -0.0575 [-0.0811, -0.0338] | -0.0323 [-0.0481, -0.0165] | -0.1243 [-0.1506, -0.0981] | -0.0786 [-0.1003, -0.0569] | -0.0100 [-0.0195, -0.0005] |
| wcusum | reset | -0.0123 [-0.0217, -0.0028] | -0.1459 [-0.1841, -0.1078] | -0.0825 [-0.1058, -0.0592] | -0.0753 [-0.1023, -0.0484] | -0.0435 [-0.0604, -0.0266] | -0.1190 [-0.1480, -0.0901] | -0.0792 [-0.1022, -0.0562] | -0.0112 [-0.0210, -0.0015] |
| bocpd | random | +0.0068 [+0.0007, +0.0129] | -0.0464 [-0.0739, -0.0190] | -0.0197 [-0.0348, -0.0046] | -0.0227 [-0.0426, -0.0027] | -0.0063 [-0.0179, +0.0053] | -0.0473 [-0.0679, -0.0266] | -0.0191 [-0.0340, -0.0042] | +0.0063 [+0.0000, +0.0125] |
| bocpd | reset | +0.0015 [-0.0051, +0.0082] | -0.0691 [-0.0994, -0.0389] | -0.0314 [-0.0475, -0.0154] | -0.0326 [-0.0526, -0.0126] | -0.0133 [-0.0247, -0.0018] | -0.0587 [-0.0805, -0.0368] | -0.0286 [-0.0446, -0.0127] | +0.0025 [-0.0042, +0.0093] |

The step 1 comparisons without and with reflection:

| tau_source | phase | variant | M1 - PS | e0.45:M1 - PS | nomatch:M1 - PS | M1 - nomatch:M1 | e0.45:M1 - M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | plain | +0.536 [+0.468, +0.604] | +0.444 [+0.382, +0.506] | +0.533 [+0.471, +0.596] | +0.002 [-0.011, +0.016] | -0.092 [-0.115, -0.069] |
| oracle | random | refl | +0.532 [+0.468, +0.596] | +0.433 [+0.373, +0.494] | +0.540 [+0.481, +0.599] | -0.008 [-0.018, +0.002] | -0.099 [-0.119, -0.079] |
| oracle | reset | plain | +0.505 [+0.462, +0.547] | +0.428 [+0.392, +0.464] | +0.509 [+0.465, +0.553] | -0.004 [-0.012, +0.004] | -0.077 [-0.095, -0.058] |
| oracle | reset | refl | +0.507 [+0.463, +0.552] | +0.435 [+0.399, +0.471] | +0.523 [+0.479, +0.568] | -0.016 [-0.027, -0.005] | -0.072 [-0.094, -0.051] |
| wcusum | random | plain | +0.692 [+0.627, +0.757] | +0.417 [+0.378, +0.455] | +0.716 [+0.648, +0.783] | -0.023 [-0.035, -0.011] | -0.276 [-0.316, -0.236] |
| wcusum | random | refl | +0.707 [+0.641, +0.773] | +0.425 [+0.384, +0.466] | +0.745 [+0.674, +0.816] | -0.038 [-0.048, -0.029] | -0.282 [-0.321, -0.243] |
| wcusum | reset | plain | +0.624 [+0.566, +0.683] | +0.387 [+0.350, +0.423] | +0.660 [+0.600, +0.721] | -0.036 [-0.049, -0.024] | -0.237 [-0.274, -0.200] |
| wcusum | reset | refl | +0.647 [+0.590, +0.705] | +0.400 [+0.370, +0.431] | +0.691 [+0.628, +0.754] | -0.044 [-0.055, -0.032] | -0.247 [-0.285, -0.208] |
| bocpd | random | plain | +0.202 [+0.177, +0.228] | +0.163 [+0.141, +0.186] | +0.235 [+0.208, +0.261] | -0.032 [-0.042, -0.023] | -0.039 [-0.047, -0.031] |
| bocpd | random | refl | +0.201 [+0.180, +0.222] | +0.159 [+0.142, +0.176] | +0.231 [+0.207, +0.255] | -0.030 [-0.038, -0.021] | -0.042 [-0.049, -0.034] |
| bocpd | reset | plain | +0.182 [+0.163, +0.201] | +0.150 [+0.133, +0.167] | +0.218 [+0.197, +0.239] | -0.036 [-0.044, -0.027] | -0.032 [-0.039, -0.026] |
| bocpd | reset | refl | +0.184 [+0.169, +0.199] | +0.148 [+0.134, +0.161] | +0.217 [+0.199, +0.235] | -0.033 [-0.041, -0.024] | -0.036 [-0.042, -0.031] |

| tau_source | phase | variant | M1 - PS | e0.45:M1 - PS | nomatch:M1 - PS | M1 - nomatch:M1 | e0.45:M1 - M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | plain | -0.0411 [-0.0454, -0.0367] | -0.0428 [-0.0472, -0.0384] | -0.0125 [-0.0169, -0.0081] | -0.0285 [-0.0323, -0.0247] | -0.0018 [-0.0039, +0.0003] |
| oracle | random | refl | -0.0468 [-0.0510, -0.0426] | -0.0465 [-0.0509, -0.0422] | -0.0240 [-0.0286, -0.0195] | -0.0228 [-0.0258, -0.0197] | +0.0003 [-0.0014, +0.0019] |
| oracle | reset | plain | -0.0365 [-0.0405, -0.0324] | -0.0416 [-0.0455, -0.0377] | -0.0139 [-0.0185, -0.0093] | -0.0226 [-0.0254, -0.0198] | -0.0051 [-0.0073, -0.0030] |
| oracle | reset | refl | -0.0456 [-0.0501, -0.0410] | -0.0463 [-0.0503, -0.0423] | -0.0239 [-0.0279, -0.0199] | -0.0217 [-0.0242, -0.0192] | -0.0008 [-0.0030, +0.0014] |
| wcusum | random | plain | -0.0345 [-0.0399, -0.0292] | -0.0316 [-0.0352, -0.0281] | -0.0092 [-0.0150, -0.0034] | -0.0253 [-0.0290, -0.0217] | +0.0029 [-0.0001, +0.0059] |
| wcusum | random | refl | -0.0456 [-0.0509, -0.0402] | -0.0375 [-0.0420, -0.0330] | -0.0258 [-0.0314, -0.0202] | -0.0197 [-0.0221, -0.0173] | +0.0081 [+0.0056, +0.0105] |
| wcusum | reset | plain | -0.0316 [-0.0372, -0.0261] | -0.0285 [-0.0321, -0.0249] | -0.0120 [-0.0176, -0.0063] | -0.0196 [-0.0225, -0.0168] | +0.0031 [+0.0000, +0.0062] |
| wcusum | reset | refl | -0.0436 [-0.0472, -0.0399] | -0.0350 [-0.0381, -0.0318] | -0.0264 [-0.0311, -0.0217] | -0.0172 [-0.0197, -0.0146] | +0.0086 [+0.0059, +0.0113] |
| bocpd | random | plain | -0.0317 [-0.0349, -0.0284] | -0.0349 [-0.0377, -0.0320] | -0.0009 [-0.0051, +0.0032] | -0.0307 [-0.0342, -0.0273] | -0.0032 [-0.0045, -0.0019] |
| bocpd | random | refl | -0.0347 [-0.0383, -0.0311] | -0.0362 [-0.0390, -0.0334] | -0.0069 [-0.0113, -0.0025] | -0.0278 [-0.0306, -0.0251] | -0.0015 [-0.0028, -0.0003] |
| bocpd | reset | plain | -0.0293 [-0.0328, -0.0259] | -0.0339 [-0.0370, -0.0309] | -0.0001 [-0.0046, +0.0043] | -0.0292 [-0.0321, -0.0264] | -0.0046 [-0.0062, -0.0030] |
| bocpd | reset | refl | -0.0362 [-0.0397, -0.0326] | -0.0379 [-0.0407, -0.0351] | -0.0095 [-0.0137, -0.0052] | -0.0267 [-0.0293, -0.0240] | -0.0017 [-0.0033, -0.0002] |

| tau_source | phase | variant | M1 - PS | e0.45:M1 - PS | M1 - nomatch:M1 | e0.45:M1 - nomatch:M1 | R2each - M1 |
|---|---|---|---|---|---|---|---|
| oracle | random | plain | -0.0362 [-0.0446, -0.0279] | -0.0471 [-0.0540, -0.0401] | -0.0606 [-0.0680, -0.0532] | -0.0714 [-0.0790, -0.0639] | +0.0000 [+0.0000, +0.0000] |
| oracle | random | refl | -0.0563 [-0.0627, -0.0498] | -0.0623 [-0.0681, -0.0566] | -0.0501 [-0.0572, -0.0430] | -0.0562 [-0.0636, -0.0487] | +0.0000 [+0.0000, +0.0000] |
| oracle | reset | plain | -0.0315 [-0.0404, -0.0226] | -0.0447 [-0.0519, -0.0375] | -0.0515 [-0.0586, -0.0444] | -0.0647 [-0.0726, -0.0569] | +0.0000 [+0.0000, +0.0000] |
| oracle | reset | refl | -0.0569 [-0.0643, -0.0495] | -0.0628 [-0.0694, -0.0562] | -0.0449 [-0.0489, -0.0409] | -0.0507 [-0.0552, -0.0462] | +0.0000 [+0.0000, +0.0000] |
| wcusum | random | plain | -0.0689 [-0.0785, -0.0593] | -0.0411 [-0.0473, -0.0350] | -0.0208 [-0.0267, -0.0149] | +0.0070 [-0.0021, +0.0161] | -0.0013 [-0.0019, -0.0006] |
| wcusum | random | refl | -0.0845 [-0.0930, -0.0761] | -0.0470 [-0.0533, -0.0406] | -0.0117 [-0.0155, -0.0078] | +0.0259 [+0.0196, +0.0322] | -0.0009 [-0.0016, -0.0002] |
| wcusum | reset | plain | -0.0630 [-0.0724, -0.0537] | -0.0373 [-0.0428, -0.0318] | -0.0133 [-0.0173, -0.0092] | +0.0125 [+0.0041, +0.0209] | -0.0009 [-0.0016, -0.0002] |
| wcusum | reset | refl | -0.0824 [-0.0899, -0.0748] | -0.0460 [-0.0512, -0.0407] | -0.0065 [-0.0109, -0.0021] | +0.0299 [+0.0207, +0.0391] | -0.0011 [-0.0017, -0.0004] |
| bocpd | random | plain | -0.0729 [-0.0798, -0.0660] | -0.0644 [-0.0700, -0.0588] | -0.0381 [-0.0431, -0.0330] | -0.0295 [-0.0366, -0.0225] | -0.0038 [-0.0048, -0.0029] |
| bocpd | random | refl | -0.0758 [-0.0832, -0.0684] | -0.0646 [-0.0702, -0.0589] | -0.0323 [-0.0371, -0.0274] | -0.0210 [-0.0269, -0.0151] | -0.0033 [-0.0041, -0.0025] |
| bocpd | reset | plain | -0.0651 [-0.0719, -0.0583] | -0.0601 [-0.0652, -0.0549] | -0.0325 [-0.0372, -0.0277] | -0.0275 [-0.0341, -0.0208] | -0.0044 [-0.0055, -0.0034] |
| bocpd | reset | refl | -0.0806 [-0.0864, -0.0748] | -0.0685 [-0.0730, -0.0640] | -0.0280 [-0.0325, -0.0236] | -0.0159 [-0.0222, -0.0096] | -0.0036 [-0.0044, -0.0028] |

The third table is the theta error. With reflection the recall heads improve more than the baseline, so the RMSE gain
over the baseline grows slightly (primary 2 at eps = 1.5: 0.056 to 0.085 with reflection, 0.032 to 0.073 without). The
log score comparisons move by at most 0.03. The order of the methods does not change in any table.

## 8. Factor: pool weighted by all batches of the current segment (`wseg`)

Against the same head with the default weighting, all forecasts:

| tau_source | phase | variant | wseg - M0 | wseg:M1 - M1 | e0.45:wseg - e0.45 | e0.45:wseg:M1 - e0.45:M1 | nomatch:wseg - nomatch | nomatch:wseg:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|---|
| oracle | random | plain | +0.080 [+0.056, +0.103] | +0.033 [+0.025, +0.041] | +0.024 [+0.012, +0.036] | +0.016 [+0.010, +0.022] | +0.144 [+0.081, +0.207] | +0.043 [+0.026, +0.061] |
| oracle | reset | plain | +0.086 [+0.054, +0.117] | +0.027 [+0.019, +0.035] | +0.040 [+0.019, +0.061] | +0.025 [+0.017, +0.032] | +0.157 [+0.100, +0.213] | +0.032 [+0.020, +0.043] |
| wcusum | random | plain | -0.067 [-0.093, -0.041] | -0.051 [-0.062, -0.039] | -0.071 [-0.089, -0.054] | -0.013 [-0.020, -0.006] | +0.040 [-0.013, +0.093] | -0.037 [-0.051, -0.023] |
| wcusum | reset | plain | -0.047 [-0.070, -0.023] | -0.040 [-0.052, -0.028] | -0.065 [-0.081, -0.049] | -0.020 [-0.027, -0.014] | -0.047 [-0.088, -0.007] | -0.039 [-0.050, -0.027] |
| bocpd | random | plain | +0.012 [+0.006, +0.018] | +0.003 [-0.001, +0.007] | +0.011 [+0.007, +0.016] | +0.009 [+0.006, +0.012] | +0.023 [+0.012, +0.033] | -0.001 [-0.008, +0.005] |
| bocpd | reset | plain | +0.011 [+0.005, +0.017] | +0.004 [-0.001, +0.008] | +0.010 [+0.005, +0.015] | +0.008 [+0.004, +0.012] | +0.022 [+0.015, +0.029] | +0.002 [-0.004, +0.007] |

| tau_source | phase | variant | wseg - M0 | wseg:M1 - M1 | e0.45:wseg - e0.45 | e0.45:wseg:M1 - e0.45:M1 | nomatch:wseg - nomatch | nomatch:wseg:M1 - nomatch:M1 |
|---|---|---|---|---|---|---|---|---|
| oracle | random | plain | -0.0394 [-0.0432, -0.0357] | -0.0223 [-0.0243, -0.0202] | -0.0314 [-0.0341, -0.0287] | -0.0194 [-0.0212, -0.0176] | -0.0533 [-0.0623, -0.0443] | -0.0274 [-0.0312, -0.0235] |
| oracle | reset | plain | -0.0437 [-0.0481, -0.0392] | -0.0258 [-0.0282, -0.0233] | -0.0334 [-0.0368, -0.0299] | -0.0208 [-0.0229, -0.0187] | -0.0536 [-0.0595, -0.0477] | -0.0268 [-0.0291, -0.0245] |
| wcusum | random | plain | -0.0306 [-0.0349, -0.0264] | -0.0179 [-0.0202, -0.0156] | -0.0280 [-0.0303, -0.0257] | -0.0194 [-0.0208, -0.0180] | -0.0418 [-0.0488, -0.0348] | -0.0211 [-0.0250, -0.0172] |
| wcusum | reset | plain | -0.0290 [-0.0338, -0.0243] | -0.0169 [-0.0199, -0.0138] | -0.0273 [-0.0304, -0.0243] | -0.0180 [-0.0201, -0.0160] | -0.0311 [-0.0367, -0.0256] | -0.0158 [-0.0189, -0.0127] |
| bocpd | random | plain | -0.0313 [-0.0342, -0.0284] | -0.0219 [-0.0235, -0.0203] | -0.0271 [-0.0295, -0.0246] | -0.0209 [-0.0224, -0.0195] | -0.0507 [-0.0566, -0.0449] | -0.0268 [-0.0294, -0.0242] |
| bocpd | reset | plain | -0.0307 [-0.0333, -0.0280] | -0.0234 [-0.0252, -0.0216] | -0.0259 [-0.0284, -0.0233] | -0.0214 [-0.0230, -0.0197] | -0.0455 [-0.0498, -0.0411] | -0.0262 [-0.0281, -0.0243] |

On `rev3`:

| tau_source | phase | wseg:M1 - M1 | e0.45:wseg:M1 - e0.45:M1 | nomatch:wseg:M1 - nomatch:M1 |
|---|---|---|---|---|
| oracle | random | -0.0243 [-0.0283, -0.0203] | -0.0220 [-0.0262, -0.0178] | -0.0315 [-0.0380, -0.0249] |
| oracle | reset | -0.0279 [-0.0336, -0.0222] | -0.0237 [-0.0279, -0.0196] | -0.0288 [-0.0359, -0.0217] |
| wcusum | random | +0.0297 [+0.0218, +0.0376] | -0.0061 [-0.0094, -0.0028] | +0.0361 [+0.0241, +0.0481] |
| wcusum | reset | +0.0275 [+0.0179, +0.0371] | -0.0039 [-0.0084, +0.0006] | +0.0391 [+0.0274, +0.0507] |
| bocpd | random | -0.0028 [-0.0065, +0.0010] | -0.0111 [-0.0137, -0.0086] | -0.0085 [-0.0152, -0.0018] |
| bocpd | reset | -0.0057 [-0.0100, -0.0014] | -0.0107 [-0.0137, -0.0078] | -0.0071 [-0.0141, -0.0000] |

From the fourth forecast after a restart on (`det_late`):

| tau_source | phase | wseg:M1 - M1 | e0.45:wseg:M1 - e0.45:M1 | nomatch:wseg:M1 - nomatch:M1 |
|---|---|---|---|---|
| oracle | random | -0.0219 [-0.0243, -0.0194] | -0.0190 [-0.0211, -0.0170] | -0.0263 [-0.0307, -0.0220] |
| oracle | reset | -0.0254 [-0.0280, -0.0227] | -0.0205 [-0.0230, -0.0180] | -0.0263 [-0.0286, -0.0239] |
| wcusum | random | -0.0185 [-0.0215, -0.0155] | -0.0222 [-0.0240, -0.0205] | -0.0185 [-0.0232, -0.0138] |
| wcusum | reset | -0.0162 [-0.0194, -0.0130] | -0.0195 [-0.0216, -0.0174] | -0.0120 [-0.0157, -0.0084] |
| bocpd | random | -0.0237 [-0.0258, -0.0216] | -0.0223 [-0.0242, -0.0204] | -0.0219 [-0.0251, -0.0186] |
| bocpd | reset | -0.0240 [-0.0259, -0.0221] | -0.0232 [-0.0249, -0.0216] | -0.0218 [-0.0243, -0.0194] |

| tau_source | phase | wseg:M1 - M1 | e0.45:wseg:M1 - e0.45:M1 | nomatch:wseg:M1 - nomatch:M1 |
|---|---|---|---|---|
| oracle | random | +0.041 [+0.032, +0.050] | +0.020 [+0.012, +0.027] | +0.058 [+0.037, +0.078] |
| oracle | reset | +0.034 [+0.024, +0.043] | +0.030 [+0.021, +0.040] | +0.044 [+0.031, +0.058] |
| wcusum | random | -0.051 [-0.067, -0.035] | -0.005 [-0.013, +0.003] | -0.037 [-0.057, -0.017] |
| wcusum | reset | -0.037 [-0.054, -0.021] | -0.017 [-0.026, -0.008] | -0.039 [-0.056, -0.023] |
| bocpd | random | +0.010 [+0.005, +0.015] | +0.013 [+0.009, +0.018] | +0.002 [-0.009, +0.012] |
| bocpd | reset | +0.010 [+0.004, +0.015] | +0.013 [+0.009, +0.017] | +0.002 [-0.007, +0.010] |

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

| tau_source | phase | col | no drift | drift | drift - no drift |
|---|---|---|---|---|---|
| oracle | random | M1 | -0.0362 [-0.0446, -0.0279] | -0.0225 [-0.0299, -0.0151] | +0.0137 [+0.0070, +0.0205] |
| oracle | random | e0.45:M1 | -0.0471 [-0.0540, -0.0401] | -0.0375 [-0.0431, -0.0319] | +0.0096 [+0.0044, +0.0148] |
| oracle | random | rand:M1 | +0.0160 [+0.0071, +0.0248] | +0.0189 [+0.0113, +0.0266] | +0.0030 [-0.0048, +0.0108] |
| oracle | reset | M1 | -0.0315 [-0.0404, -0.0226] | -0.0234 [-0.0300, -0.0167] | +0.0081 [+0.0015, +0.0148] |
| oracle | reset | e0.45:M1 | -0.0447 [-0.0519, -0.0375] | -0.0363 [-0.0419, -0.0307] | +0.0085 [+0.0020, +0.0149] |
| oracle | reset | rand:M1 | +0.0142 [+0.0058, +0.0226] | +0.0193 [+0.0101, +0.0284] | +0.0051 [-0.0043, +0.0145] |
| wcusum | random | M1 | -0.0156 [-0.0267, -0.0044] | -0.0137 [-0.0239, -0.0035] | -0.0006 [-0.0138, +0.0127] |
| wcusum | random | e0.45:M1 | -0.0357 [-0.0440, -0.0273] | -0.0309 [-0.0396, -0.0221] | +0.0039 [-0.0066, +0.0144] |
| wcusum | random | rand:M1 | +0.0175 [+0.0061, +0.0288] | +0.0242 [+0.0126, +0.0358] | +0.0060 [-0.0065, +0.0184] |
| wcusum | reset | M1 | -0.0136 [-0.0249, -0.0023] | -0.0048 [-0.0139, +0.0042] | +0.0063 [-0.0063, +0.0190] |
| wcusum | reset | e0.45:M1 | -0.0293 [-0.0384, -0.0202] | -0.0267 [-0.0326, -0.0208] | +0.0015 [-0.0073, +0.0104] |
| wcusum | reset | rand:M1 | +0.0189 [+0.0069, +0.0309] | +0.0261 [+0.0152, +0.0370] | +0.0032 [-0.0111, +0.0175] |
| bocpd | random | M1 | -0.0845 [-0.0951, -0.0739] | -0.0636 [-0.0759, -0.0512] | +0.0234 [+0.0084, +0.0384] |
| bocpd | random | e0.45:M1 | -0.0899 [-0.0987, -0.0811] | -0.0730 [-0.0825, -0.0635] | +0.0189 [+0.0072, +0.0306] |
| bocpd | random | rand:M1 | -0.0220 [-0.0348, -0.0093] | -0.0106 [-0.0226, +0.0013] | +0.0150 [-0.0027, +0.0326] |
| bocpd | reset | M1 | -0.0753 [-0.0856, -0.0649] | -0.0684 [-0.0766, -0.0601] | +0.0066 [-0.0046, +0.0179] |
| bocpd | reset | e0.45:M1 | -0.0829 [-0.0912, -0.0746] | -0.0745 [-0.0803, -0.0687] | +0.0083 [-0.0015, +0.0181] |
| bocpd | reset | rand:M1 | -0.0167 [-0.0259, -0.0074] | -0.0170 [-0.0259, -0.0081] | -0.0026 [-0.0142, +0.0090] |

Gain by gap without drift, with drift, and the paired difference for the same segment of the same seed:

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M1 | -0.0444 [-0.0594, -0.0294] | -0.0354 [-0.0508, -0.0200] | -0.0417 [-0.0574, -0.0259] | -0.0285 [-0.0443, -0.0128] |
| oracle | random | e0.45:M1 | -0.0514 [-0.0649, -0.0379] | -0.0487 [-0.0618, -0.0356] | -0.0497 [-0.0636, -0.0358] | -0.0420 [-0.0558, -0.0283] |
| oracle | random | rand:M1 | +0.0072 [-0.0078, +0.0223] | +0.0141 [+0.0008, +0.0273] | +0.0133 [-0.0051, +0.0317] | +0.0240 [+0.0078, +0.0401] |
| oracle | reset | M1 | -0.0468 [-0.0636, -0.0300] | -0.0287 [-0.0440, -0.0135] | -0.0349 [-0.0519, -0.0179] | -0.0160 [-0.0287, -0.0033] |
| oracle | reset | e0.45:M1 | -0.0596 [-0.0739, -0.0453] | -0.0415 [-0.0560, -0.0271] | -0.0481 [-0.0614, -0.0348] | -0.0305 [-0.0419, -0.0192] |
| oracle | reset | rand:M1 | -0.0071 [-0.0263, +0.0122] | +0.0200 [+0.0066, +0.0333] | +0.0105 [-0.0034, +0.0244] | +0.0318 [+0.0201, +0.0435] |
| wcusum | random | M1 | -0.0181 [-0.0413, +0.0052] | -0.0119 [-0.0327, +0.0089] | -0.0219 [-0.0381, -0.0057] | -0.0045 [-0.0211, +0.0122] |
| wcusum | random | e0.45:M1 | -0.0404 [-0.0576, -0.0232] | -0.0300 [-0.0462, -0.0139] | -0.0402 [-0.0543, -0.0261] | -0.0292 [-0.0418, -0.0165] |
| wcusum | random | rand:M1 | +0.0163 [-0.0027, +0.0353] | +0.0189 [-0.0038, +0.0416] | +0.0135 [-0.0073, +0.0343] | +0.0263 [+0.0026, +0.0500] |
| wcusum | reset | M1 | -0.0155 [-0.0356, +0.0047] | -0.0091 [-0.0298, +0.0115] | -0.0168 [-0.0357, +0.0020] | +0.0008 [-0.0177, +0.0193] |
| wcusum | reset | e0.45:M1 | -0.0316 [-0.0495, -0.0137] | -0.0260 [-0.0422, -0.0098] | -0.0365 [-0.0526, -0.0204] | -0.0147 [-0.0293, -0.0000] |
| wcusum | reset | rand:M1 | +0.0076 [-0.0131, +0.0282] | +0.0262 [+0.0048, +0.0476] | +0.0176 [-0.0015, +0.0366] | +0.0355 [+0.0189, +0.0521] |
| bocpd | random | M1 | -0.0972 [-0.1145, -0.0798] | -0.0923 [-0.1142, -0.0704] | -0.0778 [-0.0972, -0.0583] | -0.0739 [-0.0947, -0.0531] |
| bocpd | random | e0.45:M1 | -0.1037 [-0.1187, -0.0888] | -0.0960 [-0.1162, -0.0758] | -0.0835 [-0.0966, -0.0704] | -0.0788 [-0.0950, -0.0625] |
| bocpd | random | rand:M1 | -0.0344 [-0.0542, -0.0147] | -0.0348 [-0.0589, -0.0107] | -0.0120 [-0.0333, +0.0092] | -0.0127 [-0.0351, +0.0097] |
| bocpd | reset | M1 | -0.0911 [-0.1116, -0.0707] | -0.0764 [-0.0950, -0.0577] | -0.0764 [-0.0938, -0.0591] | -0.0584 [-0.0757, -0.0411] |
| bocpd | reset | e0.45:M1 | -0.0955 [-0.1115, -0.0795] | -0.0853 [-0.1015, -0.0691] | -0.0802 [-0.0934, -0.0670] | -0.0711 [-0.0857, -0.0565] |
| bocpd | reset | rand:M1 | -0.0368 [-0.0579, -0.0157] | -0.0182 [-0.0396, +0.0032] | -0.0233 [-0.0384, -0.0083] | +0.0109 [-0.0051, +0.0269] |

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M1 | -0.0193 [-0.0334, -0.0052] | -0.0187 [-0.0311, -0.0062] | -0.0248 [-0.0358, -0.0137] | -0.0258 [-0.0419, -0.0097] |
| oracle | random | e0.45:M1 | -0.0348 [-0.0455, -0.0241] | -0.0361 [-0.0452, -0.0270] | -0.0392 [-0.0480, -0.0304] | -0.0375 [-0.0508, -0.0242] |
| oracle | random | rand:M1 | +0.0153 [+0.0015, +0.0292] | +0.0250 [+0.0110, +0.0390] | +0.0191 [+0.0070, +0.0313] | +0.0150 [+0.0012, +0.0289] |
| oracle | reset | M1 | -0.0246 [-0.0393, -0.0100] | -0.0272 [-0.0409, -0.0134] | -0.0291 [-0.0404, -0.0178] | -0.0168 [-0.0307, -0.0029] |
| oracle | reset | e0.45:M1 | -0.0382 [-0.0505, -0.0260] | -0.0376 [-0.0482, -0.0270] | -0.0425 [-0.0521, -0.0329] | -0.0307 [-0.0436, -0.0179] |
| oracle | reset | rand:M1 | +0.0155 [+0.0010, +0.0299] | +0.0159 [-0.0028, +0.0346] | +0.0160 [+0.0032, +0.0288] | +0.0264 [+0.0108, +0.0419] |
| wcusum | random | M1 | +0.0026 [-0.0146, +0.0198] | -0.0248 [-0.0427, -0.0069] | -0.0169 [-0.0359, +0.0022] | -0.0105 [-0.0271, +0.0061] |
| wcusum | random | e0.45:M1 | -0.0251 [-0.0391, -0.0110] | -0.0396 [-0.0551, -0.0242] | -0.0301 [-0.0444, -0.0158] | -0.0244 [-0.0379, -0.0110] |
| wcusum | random | rand:M1 | +0.0283 [+0.0109, +0.0457] | +0.0183 [-0.0030, +0.0397] | +0.0212 [+0.0006, +0.0417] | +0.0315 [+0.0128, +0.0503] |
| wcusum | reset | M1 | +0.0004 [-0.0165, +0.0173] | -0.0038 [-0.0213, +0.0138] | -0.0260 [-0.0437, -0.0082] | +0.0028 [-0.0119, +0.0175] |
| wcusum | reset | e0.45:M1 | -0.0259 [-0.0386, -0.0132] | -0.0294 [-0.0428, -0.0160] | -0.0399 [-0.0529, -0.0269] | -0.0181 [-0.0283, -0.0079] |
| wcusum | reset | rand:M1 | +0.0305 [+0.0096, +0.0514] | +0.0220 [+0.0034, +0.0406] | +0.0128 [-0.0059, +0.0314] | +0.0339 [+0.0178, +0.0500] |
| bocpd | random | M1 | -0.0755 [-0.0932, -0.0577] | -0.0590 [-0.0802, -0.0377] | -0.0619 [-0.0819, -0.0420] | -0.0540 [-0.0737, -0.0343] |
| bocpd | random | e0.45:M1 | -0.0837 [-0.0978, -0.0695] | -0.0737 [-0.0887, -0.0587] | -0.0688 [-0.0824, -0.0552] | -0.0626 [-0.0771, -0.0480] |
| bocpd | random | rand:M1 | -0.0234 [-0.0413, -0.0055] | -0.0035 [-0.0205, +0.0135] | -0.0065 [-0.0278, +0.0147] | -0.0071 [-0.0268, +0.0127] |
| bocpd | reset | M1 | -0.0636 [-0.0783, -0.0489] | -0.0786 [-0.0933, -0.0640] | -0.0694 [-0.0849, -0.0539] | -0.0656 [-0.0813, -0.0498] |
| bocpd | reset | e0.45:M1 | -0.0686 [-0.0791, -0.0581] | -0.0859 [-0.0980, -0.0737] | -0.0751 [-0.0878, -0.0624] | -0.0726 [-0.0840, -0.0613] |
| bocpd | reset | rand:M1 | -0.0191 [-0.0352, -0.0031] | -0.0228 [-0.0415, -0.0041] | -0.0147 [-0.0316, +0.0023] | -0.0155 [-0.0332, +0.0023] |

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M1 | +0.0251 [+0.0125, +0.0377] | +0.0167 [+0.0010, +0.0324] | +0.0169 [+0.0029, +0.0309] | +0.0028 [-0.0111, +0.0167] |
| oracle | random | e0.45:M1 | +0.0166 [+0.0051, +0.0280] | +0.0126 [+0.0008, +0.0245] | +0.0105 [-0.0012, +0.0222] | +0.0045 [-0.0078, +0.0169] |
| oracle | random | rand:M1 | +0.0081 [-0.0027, +0.0188] | +0.0109 [-0.0039, +0.0257] | +0.0058 [-0.0098, +0.0215] | -0.0089 [-0.0230, +0.0052] |
| oracle | reset | M1 | +0.0222 [+0.0073, +0.0372] | +0.0016 [-0.0119, +0.0150] | +0.0057 [-0.0085, +0.0200] | -0.0008 [-0.0165, +0.0149] |
| oracle | reset | e0.45:M1 | +0.0213 [+0.0083, +0.0343] | +0.0039 [-0.0091, +0.0169] | +0.0056 [-0.0073, +0.0186] | -0.0002 [-0.0158, +0.0154] |
| oracle | reset | rand:M1 | +0.0225 [+0.0063, +0.0387] | -0.0041 [-0.0211, +0.0130] | +0.0055 [-0.0091, +0.0200] | -0.0054 [-0.0226, +0.0118] |
| wcusum | random | M1 | +0.0174 [-0.0100, +0.0447] | -0.0124 [-0.0363, +0.0115] | +0.0081 [-0.0180, +0.0342] | -0.0155 [-0.0405, +0.0094] |
| wcusum | random | e0.45:M1 | +0.0166 [-0.0077, +0.0409] | -0.0121 [-0.0312, +0.0069] | +0.0138 [-0.0098, +0.0374] | +0.0004 [-0.0217, +0.0225] |
| wcusum | random | rand:M1 | +0.0166 [-0.0111, +0.0443] | -0.0043 [-0.0291, +0.0206] | +0.0145 [-0.0151, +0.0441] | +0.0013 [-0.0286, +0.0312] |
| wcusum | reset | M1 | +0.0176 [-0.0079, +0.0432] | -0.0011 [-0.0288, +0.0267] | -0.0024 [-0.0269, +0.0221] | -0.0122 [-0.0458, +0.0215] |
| wcusum | reset | e0.45:M1 | +0.0090 [-0.0106, +0.0287] | -0.0065 [-0.0306, +0.0176] | +0.0032 [-0.0129, +0.0193] | -0.0130 [-0.0360, +0.0100] |
| wcusum | reset | rand:M1 | +0.0192 [-0.0094, +0.0477] | -0.0132 [-0.0419, +0.0156] | +0.0027 [-0.0250, +0.0303] | -0.0093 [-0.0340, +0.0154] |
| bocpd | random | M1 | +0.0249 [+0.0013, +0.0485] | +0.0319 [+0.0038, +0.0601] | +0.0188 [-0.0064, +0.0439] | +0.0227 [+0.0013, +0.0442] |
| bocpd | random | e0.45:M1 | +0.0217 [+0.0002, +0.0433] | +0.0214 [+0.0004, +0.0424] | +0.0182 [+0.0004, +0.0359] | +0.0193 [+0.0025, +0.0362] |
| bocpd | random | rand:M1 | +0.0182 [-0.0087, +0.0450] | +0.0294 [+0.0033, +0.0556] | +0.0104 [-0.0172, +0.0380] | +0.0099 [-0.0174, +0.0372] |
| bocpd | reset | M1 | +0.0273 [+0.0058, +0.0488] | -0.0017 [-0.0206, +0.0171] | +0.0012 [-0.0228, +0.0252] | -0.0056 [-0.0316, +0.0205] |
| bocpd | reset | e0.45:M1 | +0.0256 [+0.0066, +0.0445] | -0.0004 [-0.0178, +0.0169] | +0.0026 [-0.0173, +0.0225] | -0.0005 [-0.0246, +0.0236] |
| bocpd | reset | rand:M1 | +0.0133 [-0.0081, +0.0347] | -0.0002 [-0.0241, +0.0236] | -0.0003 [-0.0224, +0.0218] | -0.0273 [-0.0517, -0.0029] |

Contrasts between methods with drift:

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M1 - rand:M1 | -0.0346 [-0.0460, -0.0232] | -0.0436 [-0.0532, -0.0340] | -0.0439 [-0.0514, -0.0364] | -0.0408 [-0.0487, -0.0329] |
| oracle | random | e0.45:M1 - e0.45:rand:M1 | -0.0429 [-0.0528, -0.0331] | -0.0491 [-0.0592, -0.0390] | -0.0472 [-0.0579, -0.0366] | -0.0411 [-0.0508, -0.0313] |
| oracle | random | M1 - nomatch:M1 | -0.0480 [-0.0586, -0.0374] | -0.0570 [-0.0656, -0.0484] | -0.0564 [-0.0630, -0.0499] | -0.0507 [-0.0583, -0.0431] |
| oracle | random | e0.45:M1 - nomatch:M1 | -0.0635 [-0.0745, -0.0524] | -0.0744 [-0.0840, -0.0649] | -0.0709 [-0.0790, -0.0627] | -0.0625 [-0.0709, -0.0540] |
| oracle | random | e0.45:M1 - M1 | -0.0155 [-0.0214, -0.0096] | -0.0174 [-0.0234, -0.0114] | -0.0144 [-0.0187, -0.0102] | -0.0117 [-0.0161, -0.0074] |
| oracle | reset | M1 - rand:M1 | -0.0401 [-0.0501, -0.0301] | -0.0431 [-0.0533, -0.0329] | -0.0451 [-0.0522, -0.0381] | -0.0431 [-0.0530, -0.0333] |
| oracle | reset | e0.45:M1 - e0.45:rand:M1 | -0.0418 [-0.0518, -0.0317] | -0.0380 [-0.0466, -0.0294] | -0.0403 [-0.0477, -0.0328] | -0.0441 [-0.0549, -0.0334] |
| oracle | reset | M1 - nomatch:M1 | -0.0420 [-0.0504, -0.0336] | -0.0457 [-0.0554, -0.0361] | -0.0479 [-0.0551, -0.0408] | -0.0574 [-0.0682, -0.0466] |
| oracle | reset | e0.45:M1 - nomatch:M1 | -0.0556 [-0.0650, -0.0463] | -0.0562 [-0.0672, -0.0452] | -0.0613 [-0.0705, -0.0520] | -0.0714 [-0.0832, -0.0595] |
| oracle | reset | e0.45:M1 - M1 | -0.0136 [-0.0184, -0.0089] | -0.0105 [-0.0153, -0.0057] | -0.0133 [-0.0189, -0.0078] | -0.0140 [-0.0191, -0.0089] |
| wcusum | random | M1 - rand:M1 | -0.0257 [-0.0356, -0.0157] | -0.0432 [-0.0546, -0.0318] | -0.0380 [-0.0476, -0.0284] | -0.0420 [-0.0585, -0.0256] |
| wcusum | random | e0.45:M1 - e0.45:rand:M1 | -0.0359 [-0.0504, -0.0213] | -0.0381 [-0.0505, -0.0257] | -0.0413 [-0.0526, -0.0300] | -0.0328 [-0.0433, -0.0223] |
| wcusum | random | M1 - nomatch:M1 | -0.0420 [-0.0534, -0.0306] | -0.0456 [-0.0542, -0.0371] | -0.0502 [-0.0570, -0.0434] | -0.0458 [-0.0579, -0.0338] |
| wcusum | random | e0.45:M1 - nomatch:M1 | -0.0697 [-0.0869, -0.0525] | -0.0604 [-0.0739, -0.0469] | -0.0634 [-0.0752, -0.0517] | -0.0598 [-0.0750, -0.0446] |
| wcusum | random | e0.45:M1 - M1 | -0.0277 [-0.0368, -0.0186] | -0.0148 [-0.0250, -0.0046] | -0.0132 [-0.0225, -0.0039] | -0.0139 [-0.0236, -0.0042] |
| wcusum | reset | M1 - rand:M1 | -0.0301 [-0.0420, -0.0182] | -0.0257 [-0.0389, -0.0126] | -0.0387 [-0.0517, -0.0258] | -0.0311 [-0.0438, -0.0184] |
| wcusum | reset | e0.45:M1 - e0.45:rand:M1 | -0.0332 [-0.0466, -0.0197] | -0.0410 [-0.0562, -0.0259] | -0.0428 [-0.0567, -0.0289] | -0.0358 [-0.0520, -0.0196] |
| wcusum | reset | M1 - nomatch:M1 | -0.0349 [-0.0514, -0.0184] | -0.0464 [-0.0583, -0.0345] | -0.0467 [-0.0573, -0.0361] | -0.0430 [-0.0562, -0.0298] |
| wcusum | reset | e0.45:M1 - nomatch:M1 | -0.0612 [-0.0798, -0.0426] | -0.0721 [-0.0876, -0.0565] | -0.0606 [-0.0759, -0.0454] | -0.0639 [-0.0805, -0.0473] |
| wcusum | reset | e0.45:M1 - M1 | -0.0263 [-0.0349, -0.0177] | -0.0257 [-0.0349, -0.0165] | -0.0139 [-0.0244, -0.0035] | -0.0209 [-0.0292, -0.0126] |
| bocpd | random | M1 - rand:M1 | -0.0521 [-0.0624, -0.0419] | -0.0555 [-0.0682, -0.0428] | -0.0554 [-0.0622, -0.0486] | -0.0469 [-0.0572, -0.0367] |
| bocpd | random | e0.45:M1 - e0.45:rand:M1 | -0.0595 [-0.0718, -0.0473] | -0.0584 [-0.0702, -0.0466] | -0.0611 [-0.0710, -0.0513] | -0.0491 [-0.0585, -0.0397] |
| bocpd | random | M1 - nomatch:M1 | -0.0560 [-0.0658, -0.0461] | -0.0648 [-0.0749, -0.0548] | -0.0659 [-0.0755, -0.0563] | -0.0610 [-0.0694, -0.0526] |
| bocpd | random | e0.45:M1 - nomatch:M1 | -0.0642 [-0.0771, -0.0512] | -0.0795 [-0.0934, -0.0657] | -0.0727 [-0.0870, -0.0585] | -0.0696 [-0.0822, -0.0570] |
| bocpd | random | e0.45:M1 - M1 | -0.0082 [-0.0147, -0.0017] | -0.0147 [-0.0245, -0.0049] | -0.0068 [-0.0156, +0.0019] | -0.0086 [-0.0170, -0.0001] |
| bocpd | reset | M1 - rand:M1 | -0.0445 [-0.0510, -0.0380] | -0.0558 [-0.0662, -0.0455] | -0.0547 [-0.0639, -0.0456] | -0.0501 [-0.0627, -0.0375] |
| bocpd | reset | e0.45:M1 - e0.45:rand:M1 | -0.0502 [-0.0595, -0.0409] | -0.0682 [-0.0771, -0.0593] | -0.0553 [-0.0632, -0.0474] | -0.0560 [-0.0694, -0.0425] |
| bocpd | reset | M1 - nomatch:M1 | -0.0539 [-0.0629, -0.0448] | -0.0589 [-0.0684, -0.0495] | -0.0577 [-0.0659, -0.0495] | -0.0644 [-0.0744, -0.0544] |
| bocpd | reset | e0.45:M1 - nomatch:M1 | -0.0588 [-0.0723, -0.0453] | -0.0661 [-0.0784, -0.0539] | -0.0634 [-0.0751, -0.0517] | -0.0715 [-0.0865, -0.0564] |
| bocpd | reset | e0.45:M1 - M1 | -0.0050 [-0.0120, +0.0020] | -0.0072 [-0.0141, -0.0004] | -0.0057 [-0.0139, +0.0025] | -0.0071 [-0.0167, +0.0026] |

Weight on the regime's own entrances, without and with drift:

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M0 | 0.530 [0.506, 0.555] | 0.527 [0.496, 0.558] | 0.505 [0.482, 0.527] | 0.388 [0.371, 0.406] |
| oracle | random | e0.45 | 0.634 [0.603, 0.665] | 0.614 [0.579, 0.650] | 0.602 [0.575, 0.628] | 0.479 [0.456, 0.503] |
| oracle | random | rand | 0.153 [0.143, 0.164] | 0.132 [0.124, 0.140] | 0.113 [0.108, 0.118] | 0.074 [0.070, 0.077] |
| oracle | random | e0.45:rand | 0.150 [0.140, 0.161] | 0.131 [0.122, 0.140] | 0.113 [0.107, 0.118] | 0.072 [0.069, 0.076] |
| oracle | random | nomatch | 0.154 [0.144, 0.163] | 0.133 [0.126, 0.141] | 0.113 [0.108, 0.117] | 0.074 [0.071, 0.078] |
| oracle | reset | M0 | 0.530 [0.503, 0.557] | 0.520 [0.493, 0.548] | 0.494 [0.467, 0.522] | 0.391 [0.378, 0.404] |
| oracle | reset | e0.45 | 0.624 [0.587, 0.660] | 0.613 [0.583, 0.643] | 0.585 [0.556, 0.614] | 0.484 [0.461, 0.507] |
| oracle | reset | rand | 0.152 [0.142, 0.162] | 0.133 [0.126, 0.141] | 0.113 [0.108, 0.117] | 0.074 [0.070, 0.078] |
| oracle | reset | e0.45:rand | 0.155 [0.144, 0.166] | 0.130 [0.121, 0.139] | 0.111 [0.105, 0.117] | 0.074 [0.069, 0.079] |
| oracle | reset | nomatch | 0.154 [0.144, 0.163] | 0.133 [0.126, 0.141] | 0.113 [0.108, 0.117] | 0.074 [0.071, 0.078] |
| wcusum | random | M0 | 0.397 [0.376, 0.418] | 0.382 [0.357, 0.406] | 0.357 [0.338, 0.377] | 0.275 [0.260, 0.290] |
| wcusum | random | e0.45 | 0.507 [0.478, 0.537] | 0.489 [0.461, 0.516] | 0.468 [0.441, 0.495] | 0.397 [0.374, 0.421] |
| wcusum | random | rand | 0.160 [0.149, 0.170] | 0.137 [0.128, 0.147] | 0.117 [0.111, 0.124] | 0.078 [0.074, 0.082] |
| wcusum | random | e0.45:rand | 0.136 [0.126, 0.147] | 0.122 [0.112, 0.132] | 0.106 [0.099, 0.113] | 0.076 [0.071, 0.081] |
| wcusum | random | nomatch | 0.159 [0.149, 0.169] | 0.135 [0.126, 0.145] | 0.118 [0.112, 0.124] | 0.079 [0.076, 0.083] |
| wcusum | reset | M0 | 0.393 [0.365, 0.421] | 0.385 [0.356, 0.413] | 0.358 [0.335, 0.380] | 0.267 [0.255, 0.280] |
| wcusum | reset | e0.45 | 0.485 [0.449, 0.520] | 0.480 [0.447, 0.514] | 0.462 [0.433, 0.490] | 0.382 [0.359, 0.405] |
| wcusum | reset | rand | 0.156 [0.146, 0.167] | 0.143 [0.133, 0.152] | 0.118 [0.112, 0.124] | 0.077 [0.073, 0.082] |
| wcusum | reset | e0.45:rand | 0.141 [0.128, 0.154] | 0.128 [0.117, 0.138] | 0.106 [0.098, 0.113] | 0.067 [0.062, 0.072] |
| wcusum | reset | nomatch | 0.157 [0.146, 0.169] | 0.142 [0.132, 0.152] | 0.118 [0.113, 0.124] | 0.078 [0.074, 0.082] |
| bocpd | random | M0 | 0.471 [0.446, 0.496] | 0.471 [0.442, 0.499] | 0.430 [0.405, 0.455] | 0.329 [0.311, 0.347] |
| bocpd | random | e0.45 | 0.594 [0.564, 0.623] | 0.581 [0.551, 0.612] | 0.555 [0.525, 0.585] | 0.447 [0.420, 0.473] |
| bocpd | random | rand | 0.157 [0.145, 0.169] | 0.140 [0.129, 0.150] | 0.114 [0.108, 0.119] | 0.078 [0.074, 0.082] |
| bocpd | random | e0.45:rand | 0.155 [0.143, 0.167] | 0.136 [0.126, 0.147] | 0.111 [0.106, 0.117] | 0.074 [0.069, 0.078] |
| bocpd | random | nomatch | 0.158 [0.147, 0.170] | 0.139 [0.129, 0.150] | 0.114 [0.109, 0.119] | 0.077 [0.073, 0.081] |
| bocpd | reset | M0 | 0.474 [0.446, 0.503] | 0.455 [0.425, 0.486] | 0.428 [0.405, 0.451] | 0.335 [0.321, 0.349] |
| bocpd | reset | e0.45 | 0.583 [0.549, 0.617] | 0.569 [0.537, 0.601] | 0.552 [0.522, 0.582] | 0.458 [0.432, 0.484] |
| bocpd | reset | rand | 0.157 [0.146, 0.168] | 0.137 [0.125, 0.148] | 0.116 [0.110, 0.121] | 0.077 [0.072, 0.081] |
| bocpd | reset | e0.45:rand | 0.152 [0.140, 0.165] | 0.130 [0.119, 0.141] | 0.113 [0.107, 0.118] | 0.076 [0.071, 0.081] |
| bocpd | reset | nomatch | 0.157 [0.146, 0.168] | 0.137 [0.126, 0.147] | 0.116 [0.111, 0.121] | 0.076 [0.072, 0.080] |

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M0 | 0.352 [0.329, 0.376] | 0.346 [0.323, 0.369] | 0.294 [0.274, 0.314] | 0.165 [0.152, 0.178] |
| oracle | random | e0.45 | 0.426 [0.397, 0.456] | 0.417 [0.385, 0.449] | 0.345 [0.316, 0.374] | 0.172 [0.151, 0.194] |
| oracle | random | rand | 0.153 [0.144, 0.163] | 0.135 [0.128, 0.143] | 0.114 [0.109, 0.119] | 0.074 [0.071, 0.078] |
| oracle | random | e0.45:rand | 0.152 [0.141, 0.162] | 0.124 [0.116, 0.132] | 0.110 [0.103, 0.117] | 0.070 [0.066, 0.074] |
| oracle | random | nomatch | 0.154 [0.144, 0.163] | 0.133 [0.126, 0.141] | 0.113 [0.108, 0.117] | 0.074 [0.071, 0.078] |
| oracle | reset | M0 | 0.358 [0.335, 0.381] | 0.345 [0.325, 0.365] | 0.287 [0.268, 0.306] | 0.154 [0.141, 0.168] |
| oracle | reset | e0.45 | 0.432 [0.403, 0.460] | 0.408 [0.382, 0.433] | 0.334 [0.307, 0.360] | 0.160 [0.142, 0.178] |
| oracle | reset | rand | 0.155 [0.145, 0.165] | 0.134 [0.126, 0.141] | 0.111 [0.107, 0.116] | 0.075 [0.071, 0.079] |
| oracle | reset | e0.45:rand | 0.148 [0.139, 0.158] | 0.131 [0.121, 0.140] | 0.110 [0.104, 0.116] | 0.072 [0.067, 0.077] |
| oracle | reset | nomatch | 0.154 [0.144, 0.163] | 0.133 [0.126, 0.141] | 0.113 [0.108, 0.117] | 0.074 [0.071, 0.078] |
| wcusum | random | M0 | 0.290 [0.269, 0.311] | 0.279 [0.259, 0.300] | 0.236 [0.219, 0.252] | 0.149 [0.139, 0.159] |
| wcusum | random | e0.45 | 0.344 [0.317, 0.372] | 0.330 [0.303, 0.357] | 0.274 [0.252, 0.296] | 0.162 [0.144, 0.181] |
| wcusum | random | rand | 0.160 [0.148, 0.173] | 0.141 [0.132, 0.150] | 0.118 [0.112, 0.125] | 0.079 [0.075, 0.084] |
| wcusum | random | e0.45:rand | 0.130 [0.117, 0.144] | 0.117 [0.106, 0.129] | 0.098 [0.090, 0.105] | 0.067 [0.062, 0.073] |
| wcusum | random | nomatch | 0.158 [0.146, 0.171] | 0.141 [0.132, 0.150] | 0.118 [0.111, 0.125] | 0.079 [0.075, 0.083] |
| wcusum | reset | M0 | 0.288 [0.264, 0.311] | 0.272 [0.251, 0.292] | 0.237 [0.219, 0.255] | 0.145 [0.136, 0.154] |
| wcusum | reset | e0.45 | 0.346 [0.323, 0.369] | 0.330 [0.305, 0.354] | 0.272 [0.250, 0.293] | 0.163 [0.144, 0.181] |
| wcusum | reset | rand | 0.156 [0.144, 0.168] | 0.138 [0.129, 0.147] | 0.117 [0.111, 0.122] | 0.080 [0.076, 0.084] |
| wcusum | reset | e0.45:rand | 0.131 [0.120, 0.142] | 0.117 [0.107, 0.127] | 0.100 [0.094, 0.107] | 0.074 [0.067, 0.080] |
| wcusum | reset | nomatch | 0.155 [0.143, 0.166] | 0.140 [0.130, 0.149] | 0.116 [0.111, 0.121] | 0.081 [0.077, 0.085] |
| bocpd | random | M0 | 0.314 [0.290, 0.338] | 0.311 [0.289, 0.332] | 0.254 [0.236, 0.272] | 0.152 [0.140, 0.163] |
| bocpd | random | e0.45 | 0.408 [0.380, 0.436] | 0.398 [0.372, 0.424] | 0.318 [0.291, 0.345] | 0.170 [0.155, 0.185] |
| bocpd | random | rand | 0.158 [0.146, 0.171] | 0.138 [0.127, 0.150] | 0.113 [0.107, 0.119] | 0.074 [0.070, 0.078] |
| bocpd | random | e0.45:rand | 0.148 [0.135, 0.161] | 0.131 [0.121, 0.141] | 0.108 [0.102, 0.114] | 0.070 [0.064, 0.076] |
| bocpd | random | nomatch | 0.157 [0.144, 0.170] | 0.138 [0.127, 0.149] | 0.112 [0.107, 0.117] | 0.076 [0.072, 0.079] |
| bocpd | reset | M0 | 0.319 [0.297, 0.342] | 0.303 [0.282, 0.324] | 0.257 [0.239, 0.274] | 0.155 [0.146, 0.165] |
| bocpd | reset | e0.45 | 0.400 [0.372, 0.427] | 0.383 [0.357, 0.408] | 0.318 [0.291, 0.346] | 0.170 [0.153, 0.186] |
| bocpd | reset | rand | 0.153 [0.142, 0.165] | 0.135 [0.126, 0.144] | 0.111 [0.106, 0.117] | 0.077 [0.073, 0.081] |
| bocpd | reset | e0.45:rand | 0.146 [0.133, 0.159] | 0.127 [0.117, 0.137] | 0.105 [0.099, 0.111] | 0.070 [0.065, 0.075] |
| bocpd | reset | nomatch | 0.154 [0.143, 0.165] | 0.135 [0.126, 0.144] | 0.112 [0.108, 0.117] | 0.077 [0.073, 0.080] |

Distance of the closest available entrance with drift (the column is the same for every head):

| tau_source | phase | col | gap <= 32 | 32 < gap <= 71 | 71 < gap <= 144 | gap > 144 |
|---|---|---|---|---|---|---|
| oracle | random | M0 | 0.037 [0.032, 0.042] | 0.055 [0.048, 0.063] | 0.086 [0.076, 0.095] | 0.113 [0.102, 0.124] |
| oracle | reset | M0 | 0.027 [0.023, 0.031] | 0.051 [0.045, 0.056] | 0.087 [0.078, 0.095] | 0.114 [0.103, 0.126] |
| wcusum | random | M0 | 0.136 [0.117, 0.155] | 0.140 [0.126, 0.154] | 0.161 [0.150, 0.173] | 0.168 [0.157, 0.179] |
| wcusum | reset | M0 | 0.115 [0.100, 0.130] | 0.136 [0.123, 0.148] | 0.154 [0.139, 0.168] | 0.178 [0.164, 0.192] |
| bocpd | random | M0 | 0.077 [0.069, 0.085] | 0.084 [0.076, 0.091] | 0.124 [0.112, 0.136] | 0.147 [0.135, 0.160] |
| bocpd | reset | M0 | 0.071 [0.063, 0.079] | 0.083 [0.075, 0.091] | 0.116 [0.105, 0.126] | 0.141 [0.130, 0.152] |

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
