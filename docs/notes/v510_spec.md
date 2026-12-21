# v5.10 specification: explanatory audit of the 1-D filter's over-coverage and one-sided misses

Status: written 2026-12-21 (Chicago) before any v5.10 run; design from consultation 18 (docs/notes/astra_consults.md). Explanatory only: no winner selection,
global narrowing or boundary correction; v5.9's calibration and usefulness criteria stay unchanged and are reported for every arm.

## Hypotheses (consultation 18, from the v5.9 records)
Boundary and discretisation ruled out (truths 1.12-2.79 in prior [0, 3]; no endpoint ties). Candidates: (a) tempering of partial windows (alpha = 1/16 under cov-len:4)
widening intervals; (b) simulator discrepancy entering the residual scale s_t^2 = max(0.04, min SSE / N), so the likelihood is too dispersed, plus partial-window
projection shifting the optimum (middle window upward in 237 / 237 stair levels, median +0.120: misses below); (c) the s2 floor (expected negligible).

## Runs
Seeds 1110, 1111, 1112; the eight 1-D settings of s09 (oned()), both phases, 1024 particles, --horizon 6, rules flat and original at eps 0.45, W 0.25
(tuned file figs/recall/s06/tuned_v56_wflat0.25.json), records as in v5.9.
Arms: lam in {1 (discrepant, as v5.9), 0 (correct simulator)} x kappa in {cov-len:4 (as v5.9), cov-len:0}, floor kept; plus nofloor at lam 1, cov-len:4.
Five arms x 8 settings x 3 seeds = 120 jobs. Output figs/recall/s10/v5.10/.
Window classes per query (from the design): any full window; partial only, including [0.25, 0.75] (middle); partial only, excluding it.

## Readings (explanatory; each needs the aggregate and the same direction in at least two seeds; tolerance 1e-9)
1. Tempering: in both lam arms, removing tempering (cov-len:4 -> 0) reduces partial-only early (n <= 3) flat mean width by >= 20 % and flat coverage by >= 0.02.
2. Discrepancy: at cov-len:0, removing discrepancy (lam 1 -> 0) reduces full-window n = 1 flat excess coverage (coverage - 0.90) by >= 0.03 and the middle-window
   n = 1 flat signed tail imbalance (below - above) by >= 0.03.
3. Floor: negligible if nofloor vs the v5.9 configuration changes aggregate early coverage by < 0.01 and mean width by < 5 % (both rules).
Each arm also gets v5.9's readings 1-3 (no role here) and the v5.9 measures by window class, visit and n, for flat and (0.45, 0.25).
