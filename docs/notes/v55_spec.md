# v5.5 specification: cross-fitted theta-dependent emulator correction (PlantSim)

Status: written 2026-12-20 (Chicago) before any v5.5 run. Design settled by consultation 7 (docs/notes/astra_consults.md), on the owner's
request to try cross-fitting on the existing rows before asking for new PlantSim output. Scenario: a plant with labelled calibration rows
(known theta) at some settings, estimating unknown theta online. Not a new borrowing rule; the emulator (NN, transforms, floor) stays frozen.

## Rows (physical_data.csv, mode 1: 6 levels x 200 rows)
Stream seeds s = 1050, 1051, 1052; splits j = 0..9; K = 100 + 10 (s - 1050) + j.
- 5 min: the rows t = 47 and t = 180 are exact duplicates: t = 180 is discarded (199 rows left).
- Calibration rows, upper levels (15, 20, 25, 30 min): the level's row ids permuted by default_rng([56, s, level_index]); block j (positions 20j .. 20j+19)
  is the calibration block; the other 180 rows are the screening rows. Levels 5 and 10 have no calibration rows: the screening rows are the first 180 of
  the same permutation (of the 199 / 200 eligible ids). level_index = 0..5 for 5..30 min.
- Screening order: each level's screening ids sorted, then permuted by default_rng([53, K, level_index]); the same order in every arm and version.
- Calibration and screening ids are disjoint (asserted).
Geometry of the screen on the 180 screening rows per level:
| arm | response | stream |
|---|---|---|
| B3 / B4 | real / emu | replay, 20 rows per batch, chunks of 120 + 60 rows (6 + 3 batches) |
| B5 / B6 | real / emu | replay, 4 rows per batch, four 45-row chunks, the first 44 rows of each (11 batches) |
| B7 | real | plant1 (monotone), 4 rows per batch, all 180 rows (45 batches) |
replay_order(seed) as before (level order from the stream seed); m = 6, horizon 6.
Emu responses: y_s = y_sim(x, theta*) + 0.10 e for every original row, e from default_rng([54, K]) indexed by the original row id (as v5.3).

## Correction (`--emu_corr`, opt-in; off = no change)
d(theta) = a clip((theta - 12) / 3, 0, 1), theta in minutes, evaluated at each particle's theta (never the truth); used as y_sim(x, theta) + d(theta)
in every likelihood, smoother, query, borrow-rule, projection and min-SSE path (where --emu_intercept applied c), not in retrieval (mean curves), true-curve
diagnostics, motion or floor. --emu_intercept stays off.
a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0), rbar = mean of y_s - y_sim(x, theta*) over the calibration rows of the levels used (standardised units; real
or emu responses as the arm), N = their number (60 or 80).
Six versions of every stream (same screening rows and random numbers): V0 = no correction (baseline); V15, V20, V25, V30 = d fitted on the calibration
rows of the other three upper levels; Vall = d fitted on all four. One frozen d per run, for the whole stream (history and queries alike).
Runs: 5 arms x 3 seeds x 10 splits x 6 versions = 900; rules original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch; 1024 particles; s2 floor;
--calib. Output figs/recall/s05/v5.5/.

## Assembly and measures
Primary (leave one level out): corrected value at level L in {15, 20, 25, 30} from V_L; at 5 and 10 from Vall. Baseline from V0 at every level.
Secondary (within-level holdout): Vall at every level; descriptive only, cannot rescue a failure.
Measures as v5.4 (early = n <= 3; split means, then seed means; calibration over all eligible queries with theta* < 30; tolerance 1e-9), each level separately and overall,
on the assembled queries. Report a per run and the predicted / realised bias change per level.

## Readings fixed before the runs (rule wflat:0.25; "change" = corrected - baseline)
K1. B3 coverage of the 95 % posterior interval >= 0.90.
K2. B3 |mean PIT - 0.5| at most half the baseline's.
K3. B3 early MAE (all visits) at least 10 % below the baseline's.
K4. B4 and B6, each: coverage >= 0.93 and early MAE change <= +0.02 min.
K5. Corrected revisit gain flat - rule >= 0.078 min in B5 and >= 0 in B3.
K6. First-visit ratio MAE(rule) / MAE(flat): change <= +0.02 in each of B3, B5, B7.
K7. At every level separately in B3 and B5: early MAE change <= +0.02 min and coverage change >= -0.05 (coverage: theta* < 30).
Keep the correction if K1-K7 all pass. Ask for new PlantSim output if all pass, or if only K1 fails while B3 coverage rises by >= 0.04 and K2-K7 pass.
Otherwise drop this candidate and defer the data request.
Screening evidence: rows of one data set that informed the shape of d, 3 seeds (smallest sign-flip p 0.25).
