# v5.13 specification: matched-history retrieval audit (exploratory)

Status: written 2026-12-21 (Chicago) before any v5.13 run; design from consultations 24 and 25 (docs/notes/astra_consults.md). Exploratory: every row was seen before. It
changes nothing in v5.12 (tag recall-v5.12-frozen), rescues no earlier verdict and adopts no rule. All new code lives in tools/recall_explore/ because the frozen check
covers calib/. The eps schedule below is frozen here.

Question: when batch size b and the number K of same-segment history windows are separated, how often does retrieval miss the right level and admit an adjacent one, and
what does that do to theta error, for fixed eps, the derived schedule, and the unchanged v5.8 veto?

## Data
- physical_data.csv mode 1, duplicate combination removed. Seeds 2300, 2301, 2302; ten paired redraws each. Per redraw and level: six historical and three query blocks of 20
  rows, disjoint; smaller batches nested in the blocks (first b rows). No correction.
- Histories: the exact level, and separately each adjacent level (both directions), one closed segment at a time; levels 5-25 equally weighted; pairs with 30 and queries at
  30 reported separately as diagnostics.
- b = 4, 10, 20 with K = 1 (six-batch history). At b = 4 and 10 also a twelve-batch history built from the unused ten rows of each historical block: its first entrance alone
  against all seven, on the identical smoothed history. K = 7 at b = 20 is omitted (it needs 240 rows per level; 200 exist).
- Near-repeats (descriptive, n = 1 only): queries at 10 and 15 min with responses replaced by paired mode-0 responses whose theta is 0.5-2 min lower (24 and 22 eligible rows;
  reserved first and excluded from the history); scored against the batch-mean theta.

## Rules (W = 0.25)
flat; eps 0.20; eps 0.45; the schedule of docs/notes/eps_batch_derivation.md section 6 (n = 1/2/3): b 4 K 1 0.32/0.33/0.33, b 4 K 7 0.22/0.26/0.27, b 10 K 1 0.32/0.33/0.33,
b 10 K 7 0.26/0.28/0.29, b 20 K 1 0.35/0.35/0.35. Each retrieval rule with and without the v5.8 veto, whose evidence is recomputed for each selection.

## Reported
1. Diagnostic targets, no pass requirement: misses <= 10 % and adjacent admissions <= 5 %, per comparison, at every b, K, n = 1, 2, 3, before and after the veto; feasible eps
   intervals; every level and pair; paired redraw uncertainty.
2. Operational readings per configuration (tolerance 1e-9): early (n <= 3) MAE ratio to flat on wrong-level histories <= 1.02; exact-history gain >= 2/3 of the positive gain of
   unvetoed eps 0.45, else >= 0.
3. Absolute harm in minutes, beneficial matches blocked, harmful matches admitted.
Seeds are redraws of the same rows, not independent replications.
