# v5.4 specification: a frozen emulator intercept (PlantSim)

Status: written 2026-12-20 (Chicago) before any v5.4 run. **WITHDRAWN before the evaluation runs (see the end).** Source: consultation 5 in docs/notes/astra_consults.md (recommendation adopted under the owner's
instruction of 2026-12-21 to let those consultations settle decisions). A correction of the emulator within BRPC, not a new borrowing rule.

## Question
v5.3: with real responses the theta posteriors are too narrow AND biased low (original: coverage 0.781, bias -0.385 min at theta* < 30); with
emulator-generated responses coverage is 0.97. Does one intercept, estimated offline from simulator rows only, remove most of that, without
losing the revisit gain and without hurting when there is no bias?

## The correction (`--emu_intercept`, opt-in, PlantSim only; default off = v5.3 number for number)
c = mean of y_s - y_sim(x, theta) over the 24 held-out npz TEST rows inside the physical x box (`dim_real.heldout_rms()['in_box']['mean']`,
+0.0224 in standardised y units). Simulator rows only: no physical row, no true theta of a stream. Used: y_sim + c in the fuser's likelihood of
history filters, smoothers and queries, and in min SSE (hence s_t^2) of every batch. Unchanged: the mean curves of retrieval (the screen's
selection), the transition kernel, the floor, the flat weight, every random number.
Synthetic responses (`--response emu`): there is no bias to remove, so c is estimated the same way from synthetic calibration errors: the same
24 rows, y = y_sim(x, theta) + 0.10 e, e from default_rng([55, K]), c = mean of the 24 errors (sd about 0.02). This measures the cost of correcting a
bias that does not exist.

## Runs
Arms A3-A7 of v5.3 with the intercept: same stream seeds 1040-1042, same split ids, same rules (original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8
oracle-switch), same settings, `--calib`. 150 runs into figs/recall/s04/v5.4/, named as in v5.3 (A3_s1040_k00 ...). The v5.3 runs are the paired
comparison (same rows, splits and random numbers).

## Measures
As v5.3 (early = n <= 3; split means, then seed means; theta* < 30 for calibration). Delta = v5.4 - v5.3 of the same arm, rule and split.
Reported overall and at 5, 10 and 25 min separately; also the local projection bias of the residual per level (with and without c).

## Readings fixed before the runs (primary rule wflat:0.25; limits with tolerance 1e-9)
K1. A3: coverage of the 95 % posterior interval >= 0.90.
K2. A3: |mean PIT - 0.5| at most half of v5.3's.
K3. A3: early MAE (all visits) at least 10 % below v5.3's.
K4. A4 and A6 (synthetic): coverage >= 0.93 and early MAE (all visits) at most 0.02 min above v5.3's, in each.
K5. Revisit gain flat - rule, both with the intercept: >= 0.078 min in A5 and >= 0 in A3.
K6. Early first-visit ratio MAE(rule) / MAE(flat), both with the intercept, in A3, A5, A7: at most 0.02 above v5.3's in each.
Keep the intercept if K1-K6 all hold; otherwise drop it. original, flat, wflat:0.1 and sgate:8 are reported beside, without a role.
Screening evidence: overlapping redraws of one physical data set, the same seeds as v5.3, 3 seeds (smallest sign-flip p 0.25). An independent check
needs new PlantSim output (consultation 5: at least 3600 rows, three independent 200-row panels per level).

## Withdrawn (2026-12-20, before any run on seeds 1040-1042; no K1-K6 verdict)
The internal code review found no defect but two design problems on development smoke runs (seed 999, split ids 950-958, wflat:0.25):
c = +0.0224 has standard error 0.021 (24 rows), so the synthetic control draws c with sd 0.020 and K4 failed by construction (A4 early MAE +0.142,
coverage 0.973 -> 0.831); and the bias depends on the level: the local projection bias b(c) is -0.353 - 12.99 c at 5 min but -0.719 + 21.19 c at 25 min,
so any constant c > 0 helps 15-30 min and hurts 5-10 min (smoke A3: 5 min coverage 0.78 -> 0.47, 25 min 0.66 -> 1.00). Consultation 6
(docs/notes/astra_consults.md) withdrew the recommendation: zero is the only constant correction that does not raise the bias at 5 or 25 min. The code
(`--emu_intercept`, summarize_v54.py, test_v54.py) stays on the branch, off by default, internally reviewed, not externally reviewed and not used for any result.
Next round (needs new PlantSim output, at least 3600 rows): one frozen theta-dependent correction d(theta) = 0.02815 clip((theta - 12) / 3, 0, 1), from the
198 simulator test rows outside the box with theta >= 15; K1-K6 plus a per-level no-harm reading K7; seeds 1050-1052. Descriptive only, now: widening the
intervals by 1.36 gives coverage 0.95 overall (0.85 at 10 min), width 1.26 -> 1.71 min, no change in MAE.
