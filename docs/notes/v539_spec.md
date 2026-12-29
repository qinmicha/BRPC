# v5.39 specification: a residual below the floor, and a level at the bound of the box

Status: 2026-12-29 (Chicago). Design and code after the one review, not launched, no study stream built. First of at most two rounds. Code tools/recall_floor/, results figs/recall/s39/. The filter is v5.36's, imported; none of its files is changed.

## Question
v5.38 guessed from old rows, after the fact: `mix learned` loses to `mix rule` at returns to 30 min because 30 min is the bound of the prior box, not because the response is flat there; a noisy regime slows the next change; and borrowing gains most at that bound. Each guess gives a prediction that can fail here, on synthetic streams alone.

## Streams (sizes in the plant's units; the code doubles them)
One parameter, 4 rows a batch, nobody told a change. Levels 5, 10, 12, 20 min and an end level at 30 or 27 min; box to 30 or 36 min. Every other level has 3 visits, the end level 5, of 8 batches; 10 cells. Every stream has at least one step from 10 to 12 min. y = g(theta) m(x) + b + e.
- **Place.** B: end level 30, box 1 to 30. W: **the same observations, box 1 to 36**, so that only the upper limit differs. I: end level 27, box to 30, flat alone; beside the others as a change of the level, which also changes the size of the jumps, and no test of the bound.
- **The other box.** The filter's files know one box. For W their constants for the box and for the two widths that are shares of it are set while the run lasts, so that every motion keeps its width in minutes. What the box itself defines goes with it: the uniform law, the broad law of `mix`, the truncations, and the range in which the rule looks for its least SSE. An independent route, the filter's own box with all else rescaled, gives the same numbers (a check).
- **Response at the end level:** flat 0.04, steep 0.27 per min, on up to 36 min. Elsewhere as on the plant: steep around 10 min, gentle at 5 and 20.
- **Noise:** floor sd 0.10; quiet 0.03, loud 0.20; simulator's error 0.015. Quiet: 0.03 at every level (0.09 of the floor's variance). Mixed: 0.20 (4 times) at the 10 min level, 0.03 elsewhere. The simulator's error b is a part of it: a constant per level, random sign, the same at every visit.
- Cells BFQ, WFQ, IFQ, BSQ, WSQ and the same with M (Flat, Steep; Quiet, Mixed). Those of a seed are one stream under ten conditions: same order, inputs, signs and normal draws.
- 40 seeds, 39000-39039; development 39900-39949. The search on 2026-12-29 found no earlier use; the launch repeats it.

## Arms, scores, targets
`reset rule`, `mix rule` (present method), `reset learned`, `mix learned`; one ordinary run (4,096 particles) and one large (16,384). RMSE of theta per stream over batches 1-2 of: returns to the end level (END, 4 returns); 12 min directly after 10 (STEP); other returns (OTHER); other first visits (FIRST); and over ALL. AFTER, everything after 10 min, stands beside. P(found at once): the filter's probability, after the first batch, that a change has just happened.

**Two targets.** The error b moves the theta that fits best away from the truth, at the flat level by 0.36 min, the same at every visit. No history removes that, so against the truth it hides part of what borrowing gains, except where the bound cuts the shift off. Q1, Q2 and Q4 are scored against the truth and against the best fit in the cell's box. **Claims are on the truth; the best fit stands beside.**

## Readings, fixed now
Ratios paired by seed, geometric mean, 95 % interval (Student's t on logarithms). WORSE: above 1; BETTER: below. The large runs must say the same, else WITHHELD. "Excluded" asks both kinds of runs for a loss above 5 %, or, in Q3, a probability lower by more than 0.05. Each of Q2, Q3, Q4 has exactly one of the outcomes listed, the first whose condition holds.
- **Q1,** `mix learned` / `mix rule` on END, STEP, OTHER and ALL, quiet and mixed cells apart: IT LOSES at n places, named; NO LOSS ABOVE 5 % ANYWHERE; else UNDECIDED. Gains and withheld places are named.
- **Q2,** the same ratio on END at a flat 30 min, mixed and quiet apart: b, box to 30; w, box to 36; c = b / w.
  1. w WORSE: A LOSS WITHOUT THE BOUND, LARGER AT IT if c is WORSE, else NOT SHOWN TO BE LARGER AT IT. It comes first, so an open result at the bound cannot hide it.
  2. b WORSE, but above 5 % excluded: A SMALL LOSS AT THE BOUND. Neither for nor against v5.38.
  3. b WORSE, c WORSE, and at w a loss above 5 % excluded: THE BOUND, v5.38's reading. **All three are needed.**
  4. b WORSE otherwise: A LOSS AT THE BOUND, ITS CAUSE NOT SETTLED.
  5. b not WORSE, above 5 % excluded: NO LOSS ABOVE 5 % AT THE BOUND. v5.38's prediction fails here.
  6. UNDECIDED.

  Beside it: the steep cells, flat against steep under both boxes, and 27 min.
- **Q3,** P(found at once) at the step from 10 to 12 min, mixed cells minus quiet ones, mean over the five geometries of a seed: `mix learned`'s own change, and minus `mix rule`'s.
  1. One of them withheld: UNDECIDED. 2. Own change below 0: SLOWED, AND MORE THAN `mix rule` if the difference is below 0 too, else NOT SHOWN TO BE MORE. 3. Only the difference below 0: NOT SHOWN TO BE SLOWED ITSELF, ONLY AGAINST `mix rule`. 4. Neither: NO SLOWING FOUND, saying whether more than 0.05 is excluded for both.

  The changes of all four arms, `reset learned` minus `reset rule`, and the errors at STEP stand beside. The archive takes regimes within 1.45 min for one; the step of 2 min lies just outside.
- **Q4,** `mix rule` / `reset rule` on END at a flat 30 min, quiet: b, w and c as in Q2; the same for `learned`.
  1. b not BETTER: BORROWING LOSES AT THE BOUND if WORSE, else NO GAIN SHOWN AT THE BOUND; the sequence ends. 2. b and c BETTER: A GAIN AT THE BOUND, LARGER THAN WITHOUT IT, and, if at w a gain above 5 % is excluded (both lower ends above 0.95), that too. 3. c WORSE: SMALLER THAN WITHOUT IT, nominal. 4. Else NOT SHOWN TO DIFFER.

  It says nothing about where most of what borrowing saves arises.
- **The cost of `mix learned`:** its largest loss with place, size and interval; and for every cell whether a loss above 5 % on ALL is excluded.
- **HARM,** as loud as the gain: every WORSE of `mix learned` / `mix rule` and of `mix` / `reset` with each noise law, 10 cells x END, STEP, OTHER, FIRST, ALL: 150 places. WITHHELD ones are counted and named apart.
- The 5 % holds for the ordered steps (b, then c, then w) of each Q2 and each Q4 by itself; all else is nominal and unadjusted.

## What this may be used for
**By design most residuals here lie below the floor: the study shows what learning the noise costs and not what it gains, and has to be read with v5.36 and v5.37.** It gives no verdict on the noise law or on the levels to ask for; both are the owner's. Against us: a loss of `learned` without the bound; no loss at it; no gain of borrowing without it.

## Chosen after looking at development data (seeds 39900-39949, no evidence)
- The first launch (8 seeds) had 15 min as third level: every change was found at once, and Q3 could not have failed.
- 11, 12 and 13 min were probed on six seeds; 11 was taken, where the slowing was largest. The second launch (8 seeds) had it and showed: `mix learned` / `mix rule` at a flat 30 min 1.09 (mixed) and 1.04 (quiet), at 27 min 1.01 and 1.01; `mix rule` / `reset rule` 0.63 and 0.92; P(found at once) 0.17 lower for `mix learned` than for `mix rule`. These were known when the present readings were written.
- After the review the level is 12, because 10 to 12 is the step in the levels proposed for the plant. The probe had shown a smaller slowing there.
- Q3 was narrowed after the first launch from all changes after 10 min to this step; Q2 for mixed cells was added then.
- A line saying which noise law the study speaks for was changed after the second launch, from ALL alone to a loss anywhere; the review dropped it, and the line on 27 min.
- The box to 36, the second target and the exclusive outcomes came with the review.
- The third launch (8 seeds) had the present design and showed at a flat 30 min `mix learned` / `mix rule` 1.09 (mixed) and 1.05 (quiet) with the box to 30, 1.00 and 0.98 with the box to 36; `mix rule` / `reset rule` 0.63 and 0.90; P(found at once) 0.15 lower after noise for `mix learned` and 0.08 for `mix rule`; the error at the step 1.6 to 1.7 times larger for `mix learned`. After it nothing changed but the number of seeds, 40 in place of 48, for the time, and that Q3's answer names the error at the step.

## Limits
Response, error b and normal noise are chosen, not measured. The plant's heavy tails at 10 min are left out. Steps under 2 min are not tested. The box to 36 shows what the bound does in this filter, not what a plant does beyond 30 min.

## Run
400 jobs and the report, six workers: about 2 h (80 development jobs took 23.5 min). Expected half-widths, from the spread of 8 development seeds and as rough as that: 0.02 for the ratios of Q2, 0.04 for those of Q4, 0.06 for Q3, 0.16 for STEP after noise. `bash tools/mac/job.sh start v539 -- bash figs/recall/logs/s39_v539_run.sh`
