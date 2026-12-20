# v5.3 specification: is the 20-row negative transfer structural, and how credible are the theta laws (PlantSim)

Status: written 2026-12-20 before any v5.3 run. Source: external diagnosis of the v5.2 results (steps 1 and 2 of its list).
A DIAGNOSTIC round: no new borrow rule, no retuning. v5.2's verdict (sgate:8 fails (b), (c)) stays as recorded.

## Questions
Q1. v5.2, plant1-replay at 20 rows: recall is worse than flat at revisits, almost all of it at theta* = 5 min. Is that the split of
    the rows into batches (above all the history window's first batches), or does it stay under other splits?
Q2. If it stays, is the cause the emulator's mismatch to the physical rows, or the likelihood / smoother / borrowing itself?
Q3. Do the entrance laws s_a (history) and the posteriors of the rules cover the truth at their nominal level?
Q4. Does the choice between wflat:0.1 and wflat:0.25 (and sgate:8) hold under other splits?

## Row redraws (`--row_split ARM --split_id K`, plant1 and plant1-replay only; default orig = today's rows, number for number)
Within each level the 200 rows are exchangeable by design (constant theta; the order is only the batch order; check: lag-1
autocorrelation of x and of the residual y_s - y_sim(x, theta*) within the levels, reported, not a gate).
- `orig`: no change.
- `hist` (replay, 20 rows): the 120 rows of chunk 0 of each level permuted among themselves; chunk 1 as orig.
- `rev` (replay, 20 rows): the 80 rows of chunk 1 permuted among themselves; chunk 0 as orig.
- `both`: all 200 rows of each level permuted, then cut as today (any stream, any batch size).
Permutation generator: default_rng([53, K, level]) for every arm and stream, independent of the stream seed. The level order of the replay
stays a function of the stream seed only. For each K the `both` permutation at 4 and 20 rows is the same.
Redraws of the same 1200 physical rows: overlapping, NOT independent data.

## Responses (`--response real|emu`)
- `real`: y as today. `emu`: y_s = y_sim(x_s, theta*_s) + 0.10 e, e ~ N(0, 1) from default_rng([54, K]) indexed by ROW (a row keeps its
  noise in every arm, batch size and stream). x, theta*, splits, random numbers as in `real`. The simulator is then exact and the noise
  sd equals the fuser's floor: the well-specified control. Flagged SYNTHETIC RESPONSE in every output.

## Calibration record (`--calib`, opt-in; changes no estimate and no random draw)
For every query and each of flat, original, wflat:0.1, wflat:0.25, sgate:8: of the weighted posterior particles at t: mean, sd, equal-tailed
95 % interval [q025, q975] (weighted quantiles), PIT = P(theta <= theta*) with ties counted half. For every entrance law s_a of a closed segment (each eligible a): the same
numbers against theta* at a, with the segment, the level and the position of a. Minutes. theta* is constant within a segment.

## Runs
Stream seeds 1040 1041 1042 (fresh; not used before). Each seed has its own 10 splits: K = 10 (seed - 1040) + 0..9.
| arm | stream | rows | response |
|---|---|---|---|
| A0 | plant1-replay | 20 | orig, real (3 runs, K unused) |
| A1 | plant1-replay | 20 | hist, real |
| A2 | plant1-replay | 20 | rev, real |
| A3 | plant1-replay | 20 | both, real |
| A4 | plant1-replay | 20 | both, emu |
| A5 | plant1-replay | 4 | both, real |
| A6 | plant1-replay | 4 | both, emu |
| A7 | plant1 | 4 | both, real |
Rules: original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch. Settings as v5.2 (s2 floor, 1024 history and query particles, horizon 6).

## Measures (early = n <= 3)
Excess D(rule) = early revisit MAE(rule) - early revisit MAE(flat), per split, over the six levels and per level; early first-visit ratio
MAE(rule) / MAE(flat) (the split means pooled first); share of splits with D > 0; per level and overall.
Unit of inference: the stream seed (mean over its 10 splits first; t interval and sign-flip p over 3 seeds). The spread over the 30 splits
is descriptive (sd, quantiles). Calibration: coverage of the 95 % interval and mean PIT, per split first, then per seed.

## Readings fixed before the runs
Q1. With D the overall excess of original in A3 (30 splits):
  - mean D <= 0: the v5.2 failure was a property of that one split: "not structural".
  - mean D > 0 and all three seed means > 0: "structural" for these rows.
  - otherwise: undecided.
  Source of the spread at 5 min: compare the split sd of D in A1 (history redrawn) and A2 (revisit redrawn): A1 sd >= 2 x A2 sd = history
  driven; A2 sd >= 2 x A1 sd = revisit driven; else both.
Q2. Read only if A3 is not "not structural"; the same for a level whose own A3 mean D is > 0 in all three seeds. A4 mean D <= 0: the emulator's
  mismatch. A4 mean D > 0 in all three seeds: the method itself. Otherwise undecided.
Q3. Coverage of the entrance laws and of flat / original posteriors below 0.85 (nominal 0.95) in A3 while A4 is at or above 0.90: mismatch makes the laws
  overconfident. Below 0.85 in A4 too: the likelihood / smoother is overconfident even when well specified.
Q4. (a') early first-visit ratio <= 1.02 in A3, A5, A7, and (b') mean D <= 0 in A3 and flat - rule >= 2/3 max(0, flat - original) in A3 and A5. Recommend
  wflat:0.25 over wflat:0.1 if it meets more of these conditions; if equal, wflat:0.1 (the v5.2 score choice) stays. This cannot turn v5.2's verdict into a success
  and is not a claim of adaptive superiority: sgate:8 is reported beside them.
All of it is screening evidence on one physical data set; independent PlantSim runs would need new simulator output.
