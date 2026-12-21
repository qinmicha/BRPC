# v5.6 specification: confirm the tighter retrieval threshold (eps 0.20)

Status: written 2026-12-20 (Chicago) before any v5.6 run; design from consultation 8 (docs/notes/astra_consults.md). Motivation: the owner's
hypothesis that eps = 0.45 (tuned in the 1-D screen) is too wide for PlantSim; on the v5.3 redraws (seeds 1040-1042) eps 0.20 cut first-visit
firing at 4 rows from 0.40 to 0.01 with the revisit ratio unchanged (0.83). That choice is post hoc; this round confirms or drops it. Runs after v5.5.

## Runs
- PlantSim: seeds 1060-1062, ten redraws each, --row_split both, split id K = 200 + 10 (s - 1060) + j. Real responses: plant1-replay and plant1, 4 and
  20 rows per batch. Emu (synthetic) responses: plant1-replay at 4 and 20 rows (diagnostic). No emulator correction.
- 1-D: the eight v5.2 settings (H, P, nr10, nr18w, stairs80, both phases), cov-len:4, seeds 1060-1062.
- 1024 particles, s2 floor, horizon 6, --calib where available.
- Rules: flat and the factorial eps in {0.20, 0.45} x W in {0.02, 0.25} (W = flat weight; 0.02 is the method's own); sensitivities eps 0.15 and 0.25 at W = 0.25.
  Two paired configurations differing only in tf.wflat, each with --borrow flat original strict:0.20 (+ strict:0.15 strict:0.25 in the W = 0.25 one).
  strict:0.20 added to CALIB_RULES for reporting only. Labels carry both parameters. eps constant in the existing scaled coordinates (no noise or sqrt(n) scaling).
Primary challenger (0.20, 0.25); references (0.45, 0.02) = original, (0.45, 0.25) = v5.3's preferred.

## Readings (fixed before the runs; early = n <= 3; splits averaged within seeds, then seeds, then ratios; tolerance 1e-9)
Keep (0.20, 0.25) for PlantSim only if all pass:
1. Early first-visit MAE <= 1.02 x flat in each real setting (replay 4, replay 20, plant1 4, plant1 20).
2. In each real replay setting, revisit gain (flat - rule) >= 2/3 of the original's (0.45, 0.02) when that is positive, else >= 0.
3. Mean first-visit ratio over the two 4-row real settings at least 0.01 below (0.45, 0.25)'s, lower in at least two seeds.
4. Real replay 95 % posterior coverage (eligible queries n <= 6, theta* < 30) at most 0.02 below (0.45, 0.25)'s at each batch size.
Otherwise drop. Sensitivities and emu controls cannot rescue a failure. 1-D portability (whether 0.20 may replace 0.45 generally): readings 1-2 on the
1-D settings and a lower eight-setting mean early MAE ratio than (0.45, 0.25). Dimension screens are out of scope (known: 0.20 would collapse revisit firing there).
Report per-level harm, NTR, positive excess, PIT, width, firing by n, all three paired differences. Screening evidence (fresh redraws of reused rows).
Cost: about 408 runs, 22-30 min with 5 workers.
