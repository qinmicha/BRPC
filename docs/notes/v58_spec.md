# v5.8 specification: predictive-evidence veto on borrowing (data-adaptive retrieval)

Status: written 2026-12-21 (Chicago) before any v5.8 run; design frozen in consultation 12 (docs/notes/astra_consults.md), on the owner's proposal of a
data-adaptive distance after v5.6 showed no constant eps serves 4-row, 20-row PlantSim and 1-D at once. No new filter and no fitted constant.

## Rule (primary, "veto")
H_n = the existing eps 0.45 selected, distance-weighted entrance law; U = flat; R_n = 0.75 H_n + 0.25 U (W = 0.25). Z_n(P) = prefix normalising constant under prior P with
the fuser's transitions, whole-batch likelihoods, coverage tempering and floor. Use the recalled posterior iff H_n exists and log Z_n(R_n) - log Z_n(U) > log(1/2)
(equivalently: posterior history mass > 1/2); otherwise the flat posterior. Refreshed through n = 6, then frozen.
Implementation with existing rules: the v5.6 w25 tuned file (figs/recall/s06/tuned_v56_wflat0.25.json), --borrow flat original wflat:0.02 mix:log:0. Under w25,
original = (0.45, 0.25) and wflat:0.02 = (0.45, 0.02). mix:log:0 records lambda = the posterior history mass; veto query value = original's (estimate and saved
interval) iff original fired and lambda > 1/3 [as consultation 12 states; the summary must verify from the code that this lambda threshold is equivalent to the
Z-ratio condition above and report the mapping], else flat's. Composite computed in the summary from per-query records; nothing new in the screen.

## Runs
Seeds 1080, 1081, 1082; ten redraws each, --row_split both, K = 400 + 10 (s - 1080) + j. PlantSim R4, R20, P4, P20 (real) and E4, E20 (emu, diagnostic), no correction;
the eight v5.2 1-D settings (both phases, cov-len:4); 1024 particles, s2 floor, horizon 6, --calib where available. 204 jobs, about 8-11 min with 5 workers.
Output figs/recall/s08/v5.8/.

## Readings (v5.6 aggregation, tolerance 1e-9; references flat, (0.45, 0.02), (0.45, 0.25))
1. Early first-visit MAE of veto <= 1.02 x flat in each real setting (R4, R20, P4, P20).
2. In each real replay setting, revisit gain of veto >= 2/3 of the (0.45, 0.02) gain when that is positive, else >= 0.
3. Mean R4 / P4 first ratio of veto at least 0.01 below (0.45, 0.25)'s, lower in at least two seeds.
4. R4 and R20 posterior 95 % coverage of veto at most 0.02 below (0.45, 0.25)'s (eligible n <= 6, theta* < 30).
Keep for PlantSim iff all pass. General adoption additionally: readings 1-2 in the applicable 1-D settings and a strictly lower eight-setting mean early ratio than
(0.45, 0.25). No rescue variants. Report veto counts by n, level and visit, lost beneficial matches, NTR, positive excess, PIT, width, paired seed differences.
Screening evidence (reused PlantSim rows).

Amendment 1 (2026-12-21, before any run): sgate:8 and pmix:1 (the v5.2 soft gate and projected mixture) are added to every run's rule list as descriptive
comparison rows (no role in the readings), with the history-weight distribution at early queries by visit, to show whether the veto behaves differently from them.

Amendment 2 (2026-12-21, before any run; wording, no change to the rule): mix:log:0's recorded lambda is Z(R)/(Z(R)+Z(U)) (lambda_0 = 1/2), not the posterior history
mass h; under exact filtering h = 1 - W Z(U)/Z(R) = (5 lambda - 1)/(4 lambda) at W = 1/4, so h > 1/2 <=> lambda > 2W/(1+2W) = 1/3, the threshold above (verified in
calib/recall/test_v58.py). 1-D queries with n > 6 use the segment's n = 6 choice. Coverage rows exist for the veto, original, flat and sgate:8 (pmix:1 and wflat:0.02
record no posterior intervals).
