# v5.28 specification: a particle filter that remembers regimes against the paper's code, no change point given

Status: written 2026-12-25 (Chicago), before any run on the new redraws. Seen so far: the three R4 and three P20 redraws of v5.22 (1080/400, 1081/410, 1082/420), PAPER, MODE0. New code in
tools/recall_static/, results in figs/recall/s28/; calib/ and the other packages are imported, not changed. RESERVED, never used: stream seeds 1090-1092 and 7000-7999, splits 500-529.
**Changed 2026-12-25 after two reviews, before any run**: the rival is chosen on the first 12 redraws and frozen; the last 12 are read by themselves; two C-E configurations were added under A and E; a failed
MODE0 job stops nothing; no word where R fails; words and tests. The filter, its constants, the limits and the streams were not changed.
**One study redraw was built before the launch, by mistake.** A planted fault switched off the guard of streams.py, and its check then built R4 redraw 4100 (12:20 to 16:32 Chicago time, 2026-12-25; five times,
once in each full run of the faults) before it stopped. The stream existed in the memory of that process only: no filter or rival ran on it, no score was made, nobody saw a number of it, no copy was saved. The
seed stays in the study. Since then the builder itself refuses the study's numbers while checks run.

## Why
In v5.22 nobody was given change points and nothing was borrowed. With 4 rows a batch (R4) and the networks E our filter `free` lost to the best of 12 configurations of the paper's code, 0.526 against
0.428 min, in all five ensembles. Exploration on the same three redraws gave two causes: `free` lets theta walk by 0.4833 min in every batch although it is constant between changes, and it forgets
closed regimes. Question: does a particle filter with constant theta inside a regime and a jump law with memory beat the paper's code on redraws that no study has used?
**These streams are redraws of the same 1,200 plant rows. E was chosen after looking at those rows. The idea and its constants came from three R4 redraws of them.** So the study tests whether the gain
survives other orders of the regimes and other groupings of the rows. It cannot show that it holds for new plant data.

## Model
1. Before batch t the regime goes on with probability 1 - h and theta does not move; otherwise theta ~ J_t = (1 - m) U + m mean_k S_k. U is uniform on [1, 30] min; S_k is stored regime k, its cloud
   moved once by v5.24's truncated normal kernel with sd 0.4833 min. While nothing is stored J_t = U.
2. Likelihood and noise scale are v5.22's: s_t^2 = max(0.10^2, smallest SSE/N on the 1,201 points), from the emulator under test.
3. Storing. The current regime began with batch a. When births after a hold more than half of the posterior mass, the new regime begins with the most probable of them, b, and the posterior after batch
   b - 1 becomes a cloud; it serves from the next batch on. a regime of fewer than 4 batches is not stored. A new cloud replaces those whose mean is within 1.45 min of its own; there are at most 24.
4. Particles carry (theta, birth batch): 1,024 stay particles, 512 points of v5.24's guided jump sample, 256 atoms per cloud. After the systematic resampling, if fewer than a share of 0.5 of the stay
   particles have a theta of their own, each makes one Metropolis step that leaves J_b L_b .. L_{t-1} unchanged (sd 2.38 times the regime's own posterior sd). That replaces the random walk. In the jump
   sample 5 % of the points uniform. The sum of the weights is an approximate pseudo-evidence: proposal scales and clouds come from the particles. No arm and no reading uses it.

**What is v5.24's and what is not.** GM in tools/recall_multi is this model with a theta that walks by the kernel in every batch. Its jump sample, kernel, storing of clouds, resampling and constants
(m, atoms, 1.45 min, 24, half of the mass) are used by import. Its `run` cannot be used: the walk is a constant of its model, and it stores only when ONE batch gives the jump more than half of the mass,
which four rows seldom do. The birth batch, the Metropolis step and storing by births are new. In one dimension the search for modes before the jump sample changes nothing and is left out.

## Arms (none is given a change point, a level or a truth)
- `memory`: the method. `static`: the same with m = 0. `free`, `free-q`: v5.22's, by its code.
- Grids of all four on 1,201 points: numerical reference, no arm.
- Rivals: B-E, C-E and RRA by the paper's code exactly as v5.22 runs it, own detectors: published; prior [1, 30] with noise 0.05, 0.10 and adaptive. That is stage 2's twelve. For C-E also a warm-up of one
  batch, with noise 0.10 (the lowest on R4 under A in v5.22's stage 1) and with adaptive noise (on the old redraws 0.006 min better than "prior matched" under ensemble 52100). 14 configurations under every emulator:
  A and the five ensembles 52100, 52120, 52140, 52160, 52180.
- **The rival is chosen once.** All 14 run on the first 12 R4 redraws. Under A, and under E for the five ensembles together, the one with the lowest mean RMSE there wins, whichever method it is of; the
  score is the verdict's. The choice is written to selection.json with all scores and the digests of its records, once; a resumed run keeps it. The winner alone then runs on the last 12. Nothing is chosen
  again on all 24. Every winner job and the report make the choice again from the records and stop if it differs or is none of the 14.

## Constants, frozen, and why
- h = 0.05 per batch: a regime of 20 batches on average. The middle of the three tried (0.02, 0.05, 0.10). On R4 under E 0.10 was slightly better; it is not taken, because it was picked by the score.
  The streams' own rates (1/12 on R4, 1/10 on P20 and PAPER) are higher and are not used.
- m = 0.5: v5.24's value, half of the jump law stays uniform. 0.75 and 0.90 were about the same.
- Shortest stored regime 4 batches: below that, four rows a batch leave theta too vague. Set in the exploration, never varied. Particles: `free`'s 1,024; 512 and 256 are v5.24's.

## Streams
- R4: 24 redraws, stream seeds = split ids 4100-4123, 288 batches, 24 regimes of 12 batches, 18 of them returns. Primary. Our arms run on
  all of them, all configurations of the rivals on the first 12, 4100-4111, the chosen one alone on 4112-4123.
- P20: six redraws, 4130-4135, 60 batches of 20 rows, six levels, none returns. PAPER: the paper's own stream, particle seeds 0-2. Both for "no harm" only; our arms alone run there.
- MODE0, the drifting mode, particle seeds 0-2: reported as a known limitation (theta constant inside a regime is the wrong model there); enters no reading.
- On PAPER and MODE0 the rivals' numbers are v5.22's records of the same runs, and `free` and `free-q` have to equal those records number for number. Particle seed of a redraw = its split id.
- Unused before: the numbers 4100-4135 were looked for as whole words in all .py, .sh, .md, .txt, .jobs and .cmd files, as seed or split in every record under figs/ and scratch/, in file names
  (_s, _k), and in the ranges the studies name. No hit as a stream seed or split. Every job compares its new redraw with v5.22's by digest, and the choice waits until all 30 differ from each other.

**How many.** Development, gain of `memory` over the best rival (C-E) under E on the three old streams: 0.053, 0.024 and 0.008 min, mean 0.028, SD 0.023. With that SD the 95 % interval is +-0.010 min on
24 streams and +-0.015 on the last 12. An SD from three streams can be off by a factor of two: with twice the SD +-0.019 and +-0.029, and then the last 12 alone may not decide although the gain is real.

## Scoring
RMSE of the posterior mean against the nominal theta over all batches of a run; for E the mean over the five ensembles, per stream. "First two batches", batches 1 to 2 of a regime whose level was there before (revisit)
or was not (first visit; without the stream's first regime). Every comparison is paired by stream; intervals are 95 %, Student's t over the streams; mean, SD, median and the
number of streams with a gain are given together.

## Readings, fixed now
- **P** (R4; E is the main one, A the second). Gain = frozen rival minus `memory`.
  On all 24, CLEARLY BETTER: lower end above 0, mean gain at least 0.05 min (v5.22's limit for "clear") and, under E, a positive mean in at least 4 of the five ensembles. BETTER, NOT CLEARLY: lower end
  above 0, but not the rest. WORSE: upper end below 0. Otherwise UNDECIDED. The 24 hold the 12 of the choice. That favours the rival and takes away the usual meaning of 95 %: **this is a descriptive reading.**
  On the last 12, which had no part in the choice, with an interval and a sentence of their own: BETTER if it lies above 0, WORSE if below, otherwise NOT DECIDED.
  "Clearly better" may be written without a qualification only if the interval of the last 12 also lies above 0. Otherwise the text says which of the two holds. The same goes for
  BETTER, NOT CLEARLY, and for WORSE, which needs the last 12 below 0.
- **M** (R4, all 24 streams, E and A). `static` minus `memory` on all batches and on the first two of revisits: HELPS if the lower end is above 0, HARMS if the upper end is below 0, otherwise UNDECIDED.
  First visits, first two batches, loss of `memory`: upper end below 0: MEMORY IS BETTER; upper end below 0.15 min: no harm within the tolerance of 0.15 min, or, if the lower end is above 0, a loss within
  it (0.15 is the gain at revisits in development); mean below 0.15: HARM NOT EXCLUDED; otherwise HARM.
- **N** (P20 and PAPER, E and A). Loss of `memory` against `free`, upper end below 0.05 min: NO HARM WITHIN THE TOLERANCE OF 0.05 MIN, always with these words (a loss within it if the lower end is above 0);
  mean below it: HARM NOT EXCLUDED; otherwise HARM. PAPER is one stream: there the mean loss counts, and its spread is particle noise only. The loss on MODE0 stands beside N, without a word.
- **R** (every kind and emulator group). Mean RMSE of particles and grid differ by at most 0.02 min, for `memory` and for `static`. Otherwise P, M and N of that cell have no word, in report.md and in
  report.json; the numbers stay and say NOT USED.

## Expected, so that nobody reads it as a surprise
All from the three old redraws on which the idea was found, none of it evidence. The pool has grown to 14 configurations, so the rival can only be as good or better than in the first draft.
Under E the choice on two of them, five ensembles together, took "prior matched", 0.439 against 0.447 min for the added "warm-up 1, adaptive noise"; over all three that rival had 0.428 and `memory` 0.400, gain
0.028 min (7 %), 0.008 on the one redraw after the choice. Under ensemble 52100 alone the added configuration was the best, 0.500, and `memory` lost to it with 0.509, gain -0.009. **So P under E is expected to
end as BETTER, NOT CLEARLY or as UNDECIDED; both are likely, and the last 12 alone may well be NOT DECIDED.** The limit of 0.05 is v5.22's and stays. Under A the choice took the added configuration: 0.965
against 0.682 for `memory`, gain 0.283, median 0.076; it is large because the rival misses changes on one stream, and it varies strongly. On PAPER under A `memory` was about 0.02 min worse than `free`, on MODE0
0.058 (A) and 0.029 (E), the means of three particle seeds.

## What each outcome means
- P under E CLEARLY BETTER, also on the last 12: conditional on these historical rows, the frozen emulators and this way of replaying them, the particle filter with memory has a clearly lower mean RMSE of theta
  than the chosen configuration of the authors' published code on unseen groupings and orders, 4 rows a batch, no change point given.
- BETTER, NOT CLEARLY: it beats it by a small margin in the mean, which does not say that every stream gains; "clearly" may not be said, the size is given in every sentence. The goal set before new data is then not reached under E.
- UNDECIDED: no lead is shown; whether the loss of v5.22 is gone is read off the interval. WORSE: the idea does not carry over to other redraws; the three old ones misled us.
- A alone clear: the lead is one with the biased emulator, and the text says so. It is no evidence for E.
- M says what the memory adds. If it is UNDECIDED, a lead in P can be put down neither to the memory nor to the constant theta. If it HARMS, the lead is there in spite of the memory. Harm at first visits is stated beside every gain at revisits.
- N HARM on P20 or PAPER: `memory` may not replace `free` in general; it is a filter for streams with returns.

## What may not be said
Nothing about new plant data, other factories, or several parameters. No "confirmation". No comparison across emulators as one of methods. Nothing about the paper's algorithm beyond its published code and
these configurations: its detectors have their published settings but for the warm-up named, and batches of four rows are outside the design it was published for. No sentence that leaves out that levels are constant inside a regime and return exactly, which suits this model and not MODE0.

## Run
Parts ours (216 jobs), rivals (144), selection (1), winner (72), report. On six free workers about 4 h: ours 0.8 h, rivals 3.0 h (development launch; RRA by v5.22's times), winner 3 min if it is a C-E,
about half an hour if it is an RRA under both; on a busy machine up to 5 h. A MODE0 job of ours that fails stops nothing: the log and the report name it, a cell without all its planned runs is INCOMPLETE, and the exit code is 1; any other failure stops the parts
after it. Before the run: tools/recall_static/test_v528.py and faults_v528.py. The new redraws are built by jobs of the study alone. A correction in readings.py or report.py after the launch is allowed, is
committed, and is named in the report; the score and the choice (choice.py) are in the key. The limits above are checked against this text at the launch.
