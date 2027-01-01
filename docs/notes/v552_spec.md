# v5.52: entrance recall against POP

Written 2027-01-01, before any stream of the study was built.  Binding with docs/notes/v552_criteria.md, whose limits and interval rules are the owner's.  Code: tools/recall_matched/.

## Question

Has the proposed method of the paper, entrance recall, a value beyond POP, the strong baseline?  Nothing new is invented: the entrance family is the early studies' code (calib/recall, v4) unchanged, POP is v5.46's filter with v5.47's forecast.

One parameter only.  The fused entrance recall is written for one input and one parameter; no extension was built.  calib/recall/dim_screen.py takes more, but it is a screen of theta alone with told changes, not the method.

## Problem and scenes

The early studies' problem: truth a1 x cos(a2 x) + a3 x, simulator sin(5 theta x) + 5 x, theta in [0, 3] the projection of the truth, noise sd 0.2, inputs in equal strata of [0, 1].  4 and 20 rows a batch (20: the early studies' and the paper's own), always reported apart.

30 segments of 6 regimes; a first visit has 30 batches, a return 8 to 20.  `new` and `alike` have a new regime in every segment or in most, of 8 to 20 batches but for the first.  The scenes of a seed share the lengths.

| scene | a return is | class |
| --- | --- | --- |
| exact | the same regime, theta constant | static |
| near | the same regime with a shift of its own, theta constant | static |
| start | a path along which theta moves, from its beginning | dynamic |
| middle | the same paths, from a phase drawn between the 4th and the last that leaves room | dynamic |
| mild | `middle` with the early studies' small motion | beside |
| new | nothing returns | beside |
| alike | a new regime whose response is close to an old one's and whose theta is far | beside, in no verdict |

In `start` and `middle` a2 moves by 2 to 4 along the path, theta by about 0.25 to 0.9; in `mild` by at most 1, theta by about 0.04 in a visit.  In `near` the shift is 0.2 to 0.5 in a2 and 0 to 0.1 in a1.  In `alike` the pairs have responses at most 0.2 apart and thetas at least 0.3; the standard family has no such pairs, so a1, a2 and a3 come from a wider law there.

## Arms

| arm | theta after a change | discrepancy | code |
| --- | --- | --- | --- |
| BRPC | starts again, uniform | starts again | the local learner, 1024 particles |
| Flat | uniform prior, the fused estimator, at every change | starts again | `:tfploc` |
| Flat, delta | uniform prior, the fused estimator, at a match | borrowed as in Entrance | `:tfpflat` |
| Pooled | all entrances with equal weight, no distance | of the same entrances, at most 32 | `:tfp:hallA` |
| Entrance | the entrances within eps, softmax(-beta n D^2), smoothed theta | borrowed from the same | `:tfp` |
| Oracle | the entrances nearest in the true theta and discrepancy, as many and with the same weights, where Entrance recalls | the same | `:tfp:oth:odl` |
| POP | labels with constant theta; a new label from the law of the known ones or uniform | none; the residual variance is learned per label | v5.46, v5.47 |
| POP, no memory | every change a new label, uniform | none, as POP | v5.48's change-point, with room for a label a batch |

v5.48's change-point stops at 48 labels, which it reaches where theta moves; this study's package gives it room, and under 48 labels it is the same arm.  `Entrance, hard` is the form that was not chosen.  A pass runs the hard form before the mixed one of every arm, as the choice of the setting did, so the random draws are those of the choice.  Entrance against `Flat, delta` isolates the loan of theta; `Flat` borrows nothing.

What each is told:

| | noise | changes, `detected` | changes, `given` | motion of theta |
| --- | --- | --- | --- | --- |
| entrance family, BRPC | sd 0.2 | BOCPD of the local learner, the same restarts for all arms | the true ones | random walk 0.05 a batch, reset 0.02 |
| POP, POP no memory | at least sd 0.2, learned | its own filter, from the same data | the true ones; where to is still inferred | none under a label |

The two estimators differ and no arm removes that.  The product Entrance / POP = (Entrance / Flat) x (Flat / POP no memory) x (POP no memory / POP) describes where the ratio lies; it does not separate causes, since the arms differ in more than one thing.

`given` does not put the arms on one footing either.  POP knows of the change before it forecasts the batch, Entrance forecasts first and restarts after it, so POP's forecast has an advantage at the change; theta is scored after the batch for both.  And POP may open no label inside a segment, which hurts it where theta moves and which it does when it finds changes itself.  `given` therefore explains and does not decide, and it is compared with `detected` on the same streams only.

Entrances inside old segments.  Every batch of a finished segment whose whole window lies in the segment is an entrance, not only the first; all checkpoints are kept.  Lost are the last m - 1 batches of a segment, the segment still open, and after the softmax weights under 1e-4 or beyond the 32 largest.  A test reads this off the driver.

## Setting, chosen on development streams and frozen

Rule: the lowest theta MAE of Entrance in the early revisit, `detected`, geometric mean over the eight cells of the verdict and five streams, one setting for all.  Tried: detector BOCPD and CUSUM, both forms, eps 0.3 to 2, beta 1 to 30, m 3 and 6, not every combination, seeds 57900-57904.

Chosen: detector BOCPD, form mixed, eps 1.3, beta 10, m 3.  MAE 0.073; the next ones 0.073 to 0.075, no real difference.  The early setting eps 0.45, beta 1, m 6 had 0.091.  So eps is so wide that it refuses little: the softmax does the choosing.  The first grid ended at eps 0.9 with the best there; it was extended before the choice.

POP has no setting that was tuned for this; its constants are v5.46's.  The choice thus favours Entrance a little.

## Scores

theta MAE against the true theta of every batch.  EARLY, the main score: the first two batches of a return, counted from the TRUE change.  Beside it ALL, LATE (the rest of a return), FIRST (first two batches of a regime never seen), VISIT (all of such a visit), ALIKE; RMSE of theta for comparison with older studies; RMSE of the forecast of Y.  POP's forecast has no discrepancy and Entrance's has one, so the forecast compares models, not theta.

## Readings and decision

R = theta MAE of Entrance / POP, EARLY, paired by stream.

Primary combination: `detected`, the chosen form.  Within a stream the mean of log R over the four cells of a class: dynamic = start and middle with 4 and 20 rows, static = exact and near with 4 and 20 rows, every cell with equal weight; then mean and 95 % t interval over streams.  Limits: dynamic R <= 0.95, static R <= 1.05.

| class | holds | fails | undecided |
| --- | --- | --- | --- |
| dynamic | estimate <= 0.95 and upper end < 1 | lower end > 0.95 | else |
| static | upper end <= 1.05 | lower end > 1.05 | else |

The criteria say when a class holds and that a wide interval is no conclusion; that `fails` needs the whole interval beyond the limit is this specification's reading of it.  Outcomes: the four of the criteria when both classes hold or fail, and `still undecided` when one of them is undecided.  Nothing else enters: not `given`, a single cell, a row count, `mild`, `new`, `alike`, another score.  They are printed with intervals, not adjusted for their number, and may explain but not replace the verdict.  The line under the verdict names every row count, scene and cell whose word is not that of its class.

Also in the report: every arm's level; Entrance and POP over BRPC; Entrance over each arm of its family; the product above; restarts per true change, without those on the one batch that the early code needs beyond the scored ones; of the matches the share that kept an entrance, the weight on another regime (false matches), the weight inside a segment, and the distance between matched and true phase, theta and curve.  The matches are shown twice: of the searches in the early revisit itself, batch one and batch two apart, with the share of these batches that had a search; and of the last search of every segment of the detector's.

For the theory note every record keeps every search of Entrance, n = 1 .. m: entrances, weights, distances, and beside each the truth: same regime or not, theta difference, phase difference, true distance of the curves, batches since the true change.  These have no reading here.

## Streams

Test: 60 streams a cell, seeds 57000-57059; the first 12 have all seven scenes, `given`, and POP without a memory; the others the eight cells of the verdict, `detected`, without it.  552 test jobs, one run an arm.  Development: 57900-57949.

The number comes from the scatter of the development launch below and from the time.  Between streams log R of a class had a sd of 0.26 (dynamic) and 0.25 (static), so 60 streams give intervals of about -6/+7 %.  Static then holds for an estimate up to about 0.98 and fails from about 1.12 on; dynamic holds up to about 0.93 and fails from about 1.02 on; in between the class stays undecided.  In development a full stream took 275 s of processor time and another 122 s, in all 26 processor hours: 4.3 h on six workers if the Mac is free, 4.8 h if it is as busy as it was then.  `given` on more than 12 streams would add to that and was left out.  The number is not raised after results.

A job that fails for good.  A job without a record is run again by giving the start command again.  If it fails a second time, its name goes into figs/recall/s52/dropped.txt, one a line, and the command is given once more.  Its seed is then left out of every cell, arm and reading, not only the cell that failed, and the report names seed and job.  This depends on the failure alone, never on a result.  With more than 3 such seeds there is no verdict.  The code is not changed once records exist.

## Development

Not evidence, no result.  One launch on streams that did not choose the setting, 57910-57917, the first two full.  The numbers come from the code of the study, before the last changes to what is saved about the searches and to the report, which touch no estimate; their scatter set the number of streams.  An earlier launch with the mixed form first in the pass, so with other random draws, gave 1.32 and 1.28 for the first two lines.

It speaks against the proposed method.  Early revisit, `detected`, 8 streams:

| | Entrance / POP | Entrance / BRPC | POP / BRPC |
| --- | --- | --- | --- |
| dynamic, all four | 1.37 [1.10, 1.70] | 0.77 [0.66, 0.91] | 0.57 [0.45, 0.72] |
| static, all four | 1.25 [1.02, 1.54] | 0.81 [0.66, 0.99] | 0.65 [0.47, 0.89] |
| dynamic, 4 rows | 1.55 [1.20, 2.02] | 0.84 [0.69, 1.02] | 0.54 [0.39, 0.74] |
| dynamic, 20 rows | 1.20 [0.89, 1.61] | 0.71 [0.55, 0.93] | 0.59 [0.46, 0.77] |
| static, 4 rows | 1.48 [1.24, 1.77] | 0.72 [0.61, 0.86] | 0.49 [0.42, 0.58] |
| static, 20 rows | 1.06 [0.77, 1.46] | 0.91 [0.61, 1.35] | 0.85 [0.45, 1.62] |

With these numbers the dynamic class would fail and the static one would be undecided.  What else it showed:

- The loan of theta works within the family: Entrance / `Flat, delta` 0.82 [0.73, 0.93] dynamic, 0.81 [0.70, 0.94] static.  It is 10 % and 3 % behind its own Oracle, so better matching alone would not reach POP.
- Entrance beats POP over ALL batches where theta moves and a batch has 20 rows, 0.53 [0.44, 0.64]; with 4 rows it does not, 1.93.
- Told the changes (2 streams only) the dynamic R is 1.06 [0.59, 1.91]: nothing can be read from it.
- The detector restarts 2.2 to 2.6 times per true change with 4 rows; with 20 rows 1.2 times where theta stays and 2.7 to 2.8 where it moves much.  It meets 42 to 59 % of the changes within two batches with 4 rows, 81 to 89 % with 20.
- Searches in the early revisit: on the first batch after a change only 32 to 52 % of the returns have one, on the second 50 to 67 % with 4 rows and 86 to 90 % with 20.  Weight on another regime in the verdict's cells: first batch 58 to 74 % with 4 rows and 7 to 68 % with 20, second 36 to 64 % and 1 to 53 %.  (Judged by the last batch of the window; the study judges by the entrance itself.)

## What may not be said

Synthetic, one parameter, one family of curves.  Nothing about several parameters, PlantSim or the tunnel.  `alike` shows what can happen, not how often.  A verdict for Entrance is about theta in the early revisit, not about the forecast.
