# v5.21 specification: the nine-feature ensemble as PlantSim emulator, with fresh training seeds (exploratory)

Status: written 2026-12-23 (Chicago) before any v5.21 code; design from consultation 45 (docs/notes/astra_consults.md). This is a new question, chosen AFTER v5.20 showed its arm E to be far better on the same physical rows. The
same candidate failed two safeguards of v5.19 (RMS theta displacement at 1-14 min on simulator rows, 1.057 and 1.153 times the refit's, limit 1.05); both failures stand and are not narrowed afterwards. calib/, v5.12 and its files
stay frozen. Code in tools/recall_nine/, outputs figs/recall/s21/.

## Question
Is the gain of the nine-feature five-network ensemble over the file in use a property of its recipe, or of the one set of training seeds v5.20 happened to draw? Do honest intervals and the memory's value hold with it?

## Emulators (all fitted, saved and hashed BEFORE any of them meets a physical row; simulator's 1,600 training rows only)
- A: nn_std.bundle.joblib, reference. B: A with v5.7's leave-one-level-out correction; R4, R20, P4 only; descriptive.
- E: primary. Twenty disjoint ensembles of five networks on v5.19's nine features, recipe of v5.19's candidate 2, training seeds 52100-52199 in consecutive groups of five. The mean prediction of its five networks is one emulator.
- F: twenty ensembles of five with the six inputs alone (the first six of the nine), otherwise the same: training seeds, validation subsets, batch permutations, budget and evaluation precision matched to E's. Separates the
  features from the averaging. Descriptive.
No exclusion, no selection among ensembles.

## Filter and streams
As v5.20 in everything: moving model, 1,201-point grid, exact interval ends, q 0.05, h 0.02, eps 0.45, W 0.25, six-batch refresh, flat and veto, fingerprints from A in every arm, everything else recomputed per emulator, adaptive
noise variance. R4, R20, P4 on the 180-row geometry, P20 on v5.8's 200-row stream, true boundaries; stream seeds 3700-3702, ten paired splits each, split ids 830-859. Mode 0 (theta drifts), 60 batches of 20, once per ensemble.
Never seeds 1090-1092 or splits 500-529.

## Aggregation
Score every run; average the splits within a stream seed, then stream seeds, then the twenty ensembles, equal weights; ratios last.

## Readings (all required; E against A; early = n <= 3)
1. Each of R4, R20, P4, P20, flat and veto separately: RMSE ratio <= 0.95; at 5 and at 10 min separately RMSE at most 0.05 min worse. Mode 0: ratio <= 1.05. At least 16 of 20 ensembles with a lower RMSE than A averaged over the
   eight; the number that is lower in each of the eight is reported apart.
2. Each stream and rule: coverage of the central 95 % interval at 5-25 min >= 0.90, lost at most 0.02 overall and 0.05 at any level; interval score at 5-25 min no worse.
3. Each stream: early first-visit MAE veto / flat <= 1.02, the first segment left out.
4. R4 and R20 separately: early revisit gain (flat - veto MAE) >= 2/3 of A's when that is positive, else >= 0.
Reported: every ensemble's readings, sd, range; the verdict with each ensemble left out (16 of 19); PIT, width, early and late coverage, coverage and signed error by level; absolute first-visit excess; everything without 30 min;
mode 0 below 5 min apart; the paired results E against F and E against B, each with a conclusion of its own that has no part in the verdict. No rescue arm, no retuning.

## What the outcomes mean
Known beforehand (consultation 45): judged by these conditions, v5.20's one ensemble missed six (coverage at 10 min in R20 and P20, R4 first visits narrowly, R20 revisit gain). A FAIL of readings 2 to 4 is therefore well possible.
- Pass: with fresh training seeds and redrawn streams the recipe lowers the filter's theta error on these rows, with honest intervals and the memory's value kept.
- One or two narrow misses still mean FAIL: the joint claim is not established. If reading 1 holds, the report says so: the gain in point estimation is a property of the recipe on these rows and not of one draw. Misses are given
  with their excess; they are not put down to chance.
- Neither outcome is physical replication: the rows are the same, and twenty training draws are no twenty plants (16 of 20 gives a one-sided 95 % lower bound of 0.60 for the share of draws). Neither changes v5.12.
