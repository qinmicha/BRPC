# v5.22: the paper's methods and ours with two emulators (descriptive)

Status: written 2026-12-23 (Chicago) while v5.21 runs, before any of its scores was read; design from consultation 47. It is run whatever v5.21 shows. No pass/fail rule.

## Question
How much of our lead over B-E, C-E and RRA on the historical PlantSim rows is the filter and recall, how much the information we are given (change points, prior, noise), and does a better emulator change the gap between the methods?
The estimand is the interaction of emulator and filter on historical observations. The rows were used many times and E was chosen after looking at them: every number is optimistic, nothing here is a confirmation.

## Emulators
- A: the frozen file. E: v5.21's twenty ensembles of five, by digest from figs/recall/s21/freeze.json, scored one by one, never averaged in their predictions beyond the five.
- Ac: A with E's clipping of theta to [1, 30] min (sensitivity). E clips theta outside its training range; A extrapolates, and particles of the paper's methods leave the range. The particles' motion is unchanged. The posterior mass
  outside [1, 30] is recorded per batch for every method and emulator.
- The paper's methods get an emulator only through the runner's emulator classes; discrepancy, detector, particles, seeds stay the runner's.

## Streams
PAPER (the paper's own stream, mode 1, 20 rows, original order), P20 and R4: headline, never pooled. R20 and P4: secondary. All but PAPER are s13's redraws (stream seeds 1080-1082, splits 400-429): six splits each for R4 and P20 (the first
two of every stream seed), three each for R20 and P4 (the first of every stream seed), the same for all methods and emulators. Particle seed = split id as in s13; on PAPER particle seeds 0-9.

## Methods and configurations
- B-E, C-E, RRA: detected or true boundaries x prior [3, 21] or [1, 30], noise 0.05; then true boundaries, [1, 30] with noise 0.10 (fixed), and with the adaptive scale s_t^2 = max(0.10^2, smallest SSE/N on the 1,201-point grid),
  computed from the emulator under test, identical for every method.
- Ours (moving grid of v5.17 / v5.21): flat, veto. Constant theta inside a known segment, uniform prior on [1, 30], updated online, no recall. Retrieval fingerprints from A; history, evidence, noise per emulator.
- Secondary, detected boundaries for ours: each paper method's own theta-redrawing alarms (prior [1, 30], noise 0.05), replayed into flat and veto, per emulator and particle seed; restarts of the discrepancy alone are ignored; an alarm acts
  when it is raised, without retrospective correction; scores against the true visits. Known boundaries stay primary for isolating filters.

## Budget
- Endpoints (as published; true boundaries, [1, 30], adaptive noise; ours; constant theta): A, Ac and all twenty ensembles.
- All other cells: A, Ac and every fourth ensemble starting with the first (1, 5, 9, 13, 17); contrasts between endpoints and other cells are recomputed on these five.

## Aggregation and report
- RMSE over all batches of a run, scored per run. PAPER: particle seeds, then ensembles; E's run is paired with A's of the same particle seed; reported are the ensembles' mean, SD and range of the paired gains and, separately, the particle SD
  inside an ensemble; one physical stream stays one stream. Other streams: splits, stream seeds, ensembles. Deterministic grids run once per emulator and stream.
- Also early MAE (n <= 3) at first visits (without the stream's first segment) and at revisits, MAE, and by level, 10-25 min separately.
- For every matched method M: gap G_e = RMSE(M, e) - RMSE(veto, e), split through flat, and the interaction G_E - G_A. The decomposition of published -> matched is given in both orders of boundaries and prior; interacting parts get
  no unique percentage.
- Statements about methods only within one emulator, about emulators only within one method. Our method with E is never set against published numbers as a comparison of methods.
- Kept visible: RRA's Table 1 mean is not reproduced (1.499 against 1.048), B-E's only in the median, the expert-mass caveat of s13.

## Checks before the run
With A the legacy paths must give every saved estimate of s13 exactly, for every method, configuration and stream used here that s13 holds. Networks are admitted by digest. No seed 1090-1092 and no split 500-529.

## What each outcome allows us to say (fixed now, qualified by stream and component)
- Gains alike: a better emulator improves all filters similarly and leaves their order largely as it was.
- Theirs larger: a better emulator reduces the apparent advantage of recall over conventional calibration.
- Ours larger: a better emulator widens the advantage of the filter with recall under matched information.
