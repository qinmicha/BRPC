# v5.20 specification: ordinary refits of the PlantSim network in place of the one weight file (exploratory)

Status: written 2026-12-23 (Chicago) before any v5.20 code; design from consultation 42 (docs/notes/astra_consults.md). Known when it was written: v5.19 stage 1 and tools/diag_frozen_nn.py (simulator rows). No refit of the
recipe has met a physical row. v5.19 is closed. calib/, v5.12 and its files stay frozen. Code in tools/recall_refit/, outputs figs/recall/s20/.

## Question
Does drawing an ordinary refit of the recorded recipe, instead of the file nn_std.bundle.joblib, lower the recall filter's theta error on PlantSim, with honest intervals and with the veto's value kept?

## Emulators (all fitted, saved and hashed BEFORE any of them meets a physical row)
- A: the file in use, reference.
- B: A with the v5.7 leave-one-level-out correction; descriptive.
- C: primary. Twenty networks of the recorded recipe (six inputs, 128-64-32, 200 epochs, best validation checkpoint, deterministic CPU), training seeds 52000-52019, the original 1,600 rows, the recorded validation split
  with random state 0. No exclusion, no selection; each network is an emulator of its own.
- D: mean prediction of the twenty C networks; E: five networks on v5.19's nine features, seeds 52020-52024 (their mean). Both descriptive.

## Filter
Moving model, 1,201-point grid, exact interval ends (v5.17); q 0.05, h 0.02, eps 0.45, W 0.25, six-batch refresh; flat and veto (v5.8). Retrieval fingerprints from A in every arm. Smoothing, history laws, veto evidence and
the adaptive variance max(0.10^2, min over theta of SSE / N) recomputed for each emulator. v5.19's conditional variance is left out on purpose: this round changes the mean only.
Streams with true boundaries: R4, R20, P4 on v5.7's deduplicated 180-row geometry, and P20; stream seeds 3610-3612, ten paired splits each, split ids 800-829. Mode 0 uninterrupted, 60 batches of 20, once per emulator without
correction. Never seeds 1090-1092 or splits 500-529.

## Aggregation
Score every run; average the splits within a stream seed, then stream seeds, then the training seeds of C, all with equal weight; ratios after that. Predictions of the C networks are never averaged in C.

## Readings (all required; C against A; early = n <= 3)
1. Each stream, flat and veto separately: all-batch RMSE ratio <= 0.95; at 5 and at 10 min separately at most 0.05 min worse. Mode 0: ratio <= 1.05. In addition at least 16 of the 20 networks each have a lower RMSE than A
   averaged over the eight stream-rule combinations.
2. Each stream and rule: coverage of the central 95 % interval at 5-25 min >= 0.90, lost at most 0.02 overall and 0.05 at any level; interval score no worse.
3. Each stream: early first-visit MAE veto / flat <= 1.02, the first segment left out.
4. R4 and R20 separately: early revisit gain (flat minus veto MAE) >= 2/3 of A's when that is positive, else >= 0.
Reported: every training seed's readings, their sd and range, the verdict with each training seed left out; signed errors by level; PIT, width, early and late coverage; absolute first-visit excess; everything without 30 min.
No rescue arm, no retuning.

## My reading of one clause
Consultation 42 asks for networks that "individually improve RMSE across all eight stream/rule combinations". Read here as an improvement of the mean over the eight; the number of networks that improve in each of the eight
separately is reported beside it.

## What the outcomes mean
A pass: the theta error on these rows came largely from one badly fitted file, and the same filter works better with an ordinary fit. Exploratory: the physical rows have been used many times, and the variation between training
seeds is no independent physical replication. It proves no agreement between simulator and plant. Neither outcome changes v5.12.
Amended before the launch, after consultation 43 (first text: "A failure: the offset on simulator rows is real but is not what limits the filter", which does not follow from a single missed condition): one or two narrow misses
still mean FAIL, the joint claim is then not established. If reading 1 holds, the report calls it exploratory evidence that replacing the file improves the point estimates on these rows. Every missed condition is given with
its excess and the leave-one-out verdicts; a miss is neither put down to chance nor read as showing that the emulator is irrelevant. No rescue, no retuning. P20 is v5.8's stream with all 200 rows per level, the duplicate
included, a departure from consultation 42's "180-row geometry" for all four.
