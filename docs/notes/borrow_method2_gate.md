# Partial change: borrowing coordinates, not regimes (second round)

DRAFT. This file was begun on 2026-12-30 with the gate below, before any cell of the toy was run. The rest is filled in afterwards; the gate is not edited.

## Gate, written before the run (2026-12-30, 00:31 by this Mac's clock; the file was created then)

**Toy 2, the test of the idea.** The present filter itself (tools/recall_noise/filters.py, prior `mix`, noise `learned`, ordinary settings), copied to the scratch folder with ONE addition: births of the kind "partial change". Nothing of the truth reaches either arm. Streams of my own: v5.31's simulator and error function, 5 parameters, 4 rows a batch, 15 regimes of 10 batches, seeds 43000-43089; development (debugging, the regression check, the check of the sampler) on 43090-43099 only, and nothing is tuned on the gate cells.

Version under test, fixed now, called PC:
- at every batch, besides the present births, points born from the present particles with one coordinate redrawn (singles) or two (pairs);
- the three kinds of change (all coordinates as today / one / two) have weights (1/2 + count) / (3/2 + sum), counted from the regimes the filter itself records; the coordinate that moves has weight (1/2 + count_k) / sum;
- a redrawn coordinate has the law 1/2 uniform + 1/2 the values that coordinate has in the stored clouds;
- the same total number of tried places per batch as `mix learned` (the partial points are taken out of the fresh sample).

Cells (6 streams each, one run an arm, arms `mix learned` and PC on the same streams):
- **P1** one coordinate moves at every change, to a new uniform value. **P2** two coordinates move.
- **F** all five move and nothing returns (the idea's assumption is false). **R** all five move and regimes return, 5 levels x 3 visits (false too; today's home cell).
- **X** physically one coordinate moves, but the simulator's error is NOT projected again at the new place, so the projected theta (the score's target, computed on reference rows) shifts in the other coordinates as well: "the others stay" is false to the extent that the error says.

Score: RMSE of theta over all batches (ALL), per stream; the ratio PC / `mix learned`, geometric mean over the 6 streams (an interval by Student's t on the logarithms is printed, it will be wide).

The gate:
1. gain where the assumption holds: P1 <= 0.80 and P2 <= 0.90;
2. cost where it is false: F <= 1.05; R <= 1.05 on ALL and <= 1.10 on the first two batches of returns;
3. cross-talk: X <= 0.90;
4. recorded changes of PC at most 1.25 times those of `mix learned` in every cell.
PASS: all four. STOP: P1 above 0.80. Anything else: "needs a guard", naming the part that failed. A sixth cell, PV (one coordinate moves among three values of its own), is run only if the time allows and has no part in the gate.

Before the cells run, on development seeds: (a) with the addition switched off the copy must give the repository filter's numbers to the last bit; (b) the partial births' weights must reproduce a brute-force quadrature of the same integral within 5 %.

**Toy 1, a measurement without a gate.** How far the projected theta of an unmoved coordinate shifts when one physical coordinate moves and the error is not projected again, in both simulator families, with an error that depends on theta (the generators' own) and with one that does not. Reading fixed now: a shift above one posterior sd of a 40-row visit (root mean square) would make "the others stay" too wrong to use at 4 rows without a small motion scale for the unmoved coordinates.

**Added 2026-12-30, 00:45 by the same clock, before any gate cell ran** (after the checks and ONE development stream, P1 with seed 43091). The checks passed: (a) equal to the last bit on 30 batches; (b) sampler over brute force 0.9994 (singles) and 1.0020 (pairs). The version is fixed as run there: at most 512 partial points a batch, half singles and half pairs; a pair's two values are drawn from a joint table of the batch's likelihood on 32 x 32 cells, computed for one centre in eight. Seeds: P1 43000-43005, P2 43010-43015, F 43020-43025, R 43030-43035, X 43040-43045, PV 43050-43055. PC needs about three times the processor time of `mix learned` (the tables): the tried places are equal, the computing is not, and this is said with every result. One cell more, exploratory and no part of the gate: **P1 at 20 rows** (seeds 43060-43065), because the development stream showed that at 4 rows a move of one coordinate is itself hard to detect (the present filter recorded 5 changes of 14).

**Added 2026-12-30, 01:07 by the same clock, while the gate cells were running** (P1 and F complete, P2, X and R not). Seen so far: PC records about twice the changes of `mix learned` (P1 19 against 9, F 29 against 18, 14 true), so part 4 of the gate will fail whatever the errors do. A guard is therefore written now and tried on FRESH seeds, as a second and last change of the idea at toy level; it is bookkeeping only: when the births that would begin a new regime are mostly partial ones and their mean lies within 2 x max(sd, 0.05) of the filter's law one batch before them in every coordinate, the regime is not recorded as changed (no closure, no count for the hazard). The reason for it: a redraw of one or two coordinates guided by the newest batch also refines a regime that is still being located, and the filter then books refinement as change.
Gate of the guard (version PCG = PC with it; arms `mix learned`, PC, PCG; 3 streams each of P1, seeds 43070-43072, and of F, seeds 43080-43082; one run): PCG's recorded changes at most 1.25 x 14 = 17.5 on average in each cell; PCG / `mix learned` on ALL <= 0.80 in P1 and <= 1.05 in F (geometric means). Three streams decide little: it is a smoke test, and it is called so. PV is dropped for the time; the exploratory cell P1 at 20 rows gets 4 streams (43060-43063).

**Amended 2026-12-30, 01:14, before the guard ran:** R's first four streams have come in at 1.06, 1.13, 1.00 and 1.18, so the cost shows where regimes return, not in F (0.99 on six streams). The smoke test of the guard therefore takes R in place of F: 3 streams of P1 (43070-43072) and 3 of R (43080-43082); PCG / `mix learned` on ALL <= 0.80 in P1 and <= 1.05 in R; recorded changes of PCG at most 17.5 on average in each.

**Added 2026-12-30, 01:45 by the same clock, before PV ran:** about ten minutes of the two hours are left. They go to PV with 3 streams (seeds 43050-43052, arms `mix learned` and PC as in the gate, no guard), exploratory and no part of any gate: it is the only cell that asks whether a coordinate's own earlier values help. Nothing else will be run.

**Note 02:00, after the runs:** the third PV stream (seed 43052) was stopped by hand after 7 minutes inside the stream's construction (the loop that looks for an identified next level did not end); PV therefore has 2 streams. This file is the record as it stood at 01:45 plus this note; the write-up is method2.md.
