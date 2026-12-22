# v5.17 specification: numerical audit of the moving grid filter (exploratory)

Status: written 2026-12-22 (Chicago) before any v5.17 code; design from consultation 34 (docs/notes/astra_consults.md). v5.12 and calib/ stay frozen whatever the outcome. Code in tools/recall_grid/.

## Why
In v5.16 the grid version of the unchanged moving model equalled the 1,024-particle filter under true boundaries and had 6-13 % lower RMSE on the PlantSim streams when theta moved without a boundary.
Nearly all of that comes from the first two batches after a change. Competing explanation: with h = 0.02 and 1,024 particles, half of the batches have no redrawn particle in a given one-minute interval.
The question is numerical: is the grid a better implementation of the same filter, and does better sampling close the gap? No claim about retrieval.

## Scope
Moving dynamics (q, h), likelihood, noise floor, selection, smoothing, six-batch refresh and veto (Z(H)/Z(U) > 1/3) all unchanged. No correction, no dispersion. Flat and veto throughout.

## Data
- Fresh, four rows: 24 seeds 2700-2723, v5.14's emulator-plus-noise generator (N(0, 0.10^2)), distinct inputs without replacement; eight 12-batch segments, a random permutation of the levels
  7, 14, 16, 24 min repeated twice. Boundaries: true; every one two batches late; every other one missed, the first included.
- Fresh, drift: the same seeds, 50 uninterrupted batches of 20 rows, theta_t = 11.5 + 8.5 sin(2 pi t / 20 + phi), phi uniform; independent generators for inputs, noise and phase.
- Historical, descriptive: R4 / R20 / P4 / P20, seeds 2800-2805 paired with splits 600-605; R4 also late and missed; uninterrupted mode 0. (Rows seen before.)
- Never seeds 1090-1092 or splits 500-529.

## Arms
- Grid with 1,201 points (candidate); 4,801 points (numerical reference). The likelihood's own minimum-SSE grid stays as it is. Interval ends by exact inversion of the piecewise-linear density.
- Particle filter, systematic resampling: 512, 1,024 (standard), 1,201, 4,096 particles, history and query counts matching.
- At 1,024 also: stratified ancestor resampling; and, separately, systematic ancestors with stratified uniform redraws (randomised rounding of M h, randomised assignment, transition marginals kept).
- Four independent repetitions of every particle arm per stream; the existing implementation as a reference.
- Efficient sequential continuation after the refresh for both implementations in the timing.

## Decision (all four; fixed now)
1. 1,201 against 4,801 points: RMS difference of posterior means <= 0.005 min, 99th percentile of interval-end differences <= 0.01 min, >= 99.5 % equal vetoes among fired queries.
2. Every true-boundary setting against the standard 1,024: RMSE, early (n <= 3) first-visit MAE and early revisit MAE worse by at most 0.01 min; coverage of the 95 % interval, 5-25 min, lower by at most 0.01.
3. Fresh late, missed and drift families, equally weighted: mean RMSE ratio to the standard 1,024 <= 0.95, upper end of its paired 95 % bootstrap interval < 1, and each family <= 1.02 times its best particle
   arm. Asked of flat and of veto separately.
4. End-to-end time not above the efficient 1,024 filter's, smoothing and likelihood included.
Each repetition is scored first, then averaged. The bootstrap resamples stream seeds. Reported without a role: recovery by lag after a change, redraw counts, effective sample size, memory, latency,
and all historical results.

## What the outcomes mean
- 1 fails: the numerical comparison is invalid. 2, 3 or 4 fails: the grid stays a reference only. No retuning after the run.
- If stratification closes the gap, the gain is credited to the finite-particle approximation, not to the grid as such.
- A pass supports the grid as the scalar implementation of the same filter in new code. It says nothing about retrieval, several calibration parameters, or v5.12, which keeps its particle filter.

## Decisions made after the code was written and before any study run (2026-12-22)
No accuracy comparison of the grid with a particle arm on a fresh stream had been seen; the timing ratio of the development smoke had (0.68 in total, 1.08 on drift).
1. Reading 2 is asked of the fresh true-boundary setting; R4, R20, P4 and P20 are printed beside it, without a role. 2. Reading 4 is asked of the total time over the four fresh settings; every setting is
printed, and the report must say that the grid is slower on drift if it is. 3. "Best particle arm" = the lowest mean RMSE among the six specified particle arms (not the existing implementation).
4. Late and missed families are scored from the first true change on, drift on all 50 batches; the first segment is no first visit. 5. A family's ratio is the ratio of seed means; the three are averaged
equally; one set of 2,000 seed resamples. 6. Reading 1 pools all fresh batches; vetoes at fired queries with n <= 6. 7. The share of the grid's gain that each particle variant reaches is printed without a verdict.
8. Timing: alone after the runs, first four fresh seeds, medians of three passes; the 1,024 filter in its fastest valid form.
Known risk: reading 3's mean ratio fails through noise in about 6 % of studies if the true ratio is 0.93 and 23 % if it is 0.94.
9. (After the code review.) The timed 1,024 filter re-filters a segment when it closes, as the existing code does. Reusing its flat pass would raise the ratio by about 0.07 (0.68 -> 0.75 on the development
smoke); if the measured ratio is above 0.90, reading 4 is reported as undecided. 10. The timing is valid if processor time / wall time >= 0.98 and the load average after it is <= 2; otherwise
timing.json is deleted and the timing step run once more, and that second result stands with its load reported.
