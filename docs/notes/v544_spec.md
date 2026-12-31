# v5.44 specification: the residual variance decides how many regimes the filter sees

Status: 2026-12-30 (Chicago). Design and code, not launched, no study stream built. From docs/notes/borrow_method4.md, sections 3, 4 and 6.
Code: tools/recall_variance/ (streams, arms, choice, readings), on v5.43's package, which is imported and not changed. Results figs/recall/s44/.

The simulator is biased, so what a label leaves over has the variance v = noise + error, 2 to 4 times the noise's. A switching filter that holds the variance at the noise should see regimes that are not there; one that learns it should not. The formula for this in section 3 is a heuristic, not a proved theorem; this study is the evidence. The toys had one constant regime; here are streams with changes.

## Cells
5 levels x 3 visits x 10 batches x 4 rows, noise sd 0.2: 15 regimes, 14 changes, 5 parameters. Families A and B of v5.43, exact returns.
- A10, B10: 10 returns, the usual error. A10x4, B10x4, A0x4, B0x4: 10 and 0 returns, four times its variance.
- **A10u, B10u, unequal errors:** 10 returns; 2 or 3 of the 5 levels, drawn by seed, have four times the variance, the others the usual one. A level keeps its size at every return. Only here do the regimes of a stream differ in variance by design, so only here can one variance for the stream be expected to lose.

The cells of a family with one seed are one stream: same levels, inputs, noise and shape of the error.
**The truth is the generating theta, a checked local least-squares minimum.** The process is f(x, theta) + s delta(x, theta), s = 1 or 2; delta is made without any part along f's gradient at theta on 3000 reference rows. This holds for every s, so theta stays a stationary point of the least-squares fit. A level is used only if, at BOTH sizes: v5.43's screen finds no rival basin within 20 %; the least eigenvalue of the misfit's Hessian at theta is positive; and the ten descents from theta +- 0.02 in each coordinate end within 0.001 of it. That no better fit exists anywhere is not proved. In family A about 2 to 10 % of thetas, by stream, pass at four times (B: most). So A's levels, at both sizes, are easier to tell apart than in earlier studies.
Test: 20 streams a cell, 47000-47019 for A and 47100-47119 for B. For BRPC's choice: 5 streams a cell, 47200-47204 and 47300-47304. Development: 47900-47949. No earlier use found on 2026-12-30; the launch looks again.
Left out: 20 rows and 0 returns at the usual error (time), twice the variance, the sandwich guard, `reset learned`.

## Arms, one ordinary run each
Every SW arm has a cap of 150 labels, one a batch, so no count is capped (v5.43: 48).
- **SW:** `hdp shared` as in v5.43, a variance learned for every label.
- **SW noise:** the same code, every label's variance held at the noise's.
- **SW one:** one unknown variance for the whole stream. A grid of 10 values from 1 to 22.6 times the noise variance (steps of sqrt 2), each a whole run of SW held there; the runs are averaged by prior x evidence of the batches so far. That is Bayes' rule for one constant, up to the grid. The prior is that of SW's first label.
- **BRPC**, tuned per cell, and **BRPC noise**, sigma held at 0.2, its hazard and motion chosen again. Walk of v5.43, sigma's ladder closed for the second: from 4 configurations, and outside A10 and B10, where the tuned one is chosen here too, from 16; 2 rounds, at most 4. In A10 and B10 the tuned one is v5.43's choice, from streams with its own levels.

## Readings, fixed now
RMSE of theta on ALL, ratios paired by stream, geometric mean, 95 % interval (t on logarithms). Labels: the filter's mean number at the end, with its standard error over streams. P(change): its mean over batches without a change.
**Claims, in this order; the first that fails ends them.** (1) SW / SW noise below 0.80, the whole interval, in A10x4, B10x4, A0x4, B0x4; (2) the same at the usual error, in A10 and B10; (3) SW's labels within 1 of the truth on average in each of the four cells of claim 1, SW noise's in none; (4) the same in A10 and B10. The unequal cells carry no claim. The ratios come first because they are the surer steps on the development streams, where the labels of A0x4 lie at the edge; the order was fixed before any study stream. The claims hold for the levels used here: in family A these pass a hard screen (about 2 to 10 % of thetas by stream) and are easier to tell apart.
**Kill rule, the first line of the report,** a decision about the observed error of theta: SW one / SW within 3 % (at most 1.03, by the mean) in all eight cells: then "by label" is not needed. By the intervals too only if every upper bound is at most 1.03. Fired or not, the line names every cell whose interval lies above 1, and below 1; if none lies above, "by label helps" is not shown. If SW one falls behind only in A10u or B10u, it says exactly that.
**Harm:** the third line names every cell where SW is WORSE than any other arm. BRPC is a reading, no claim.

## Development (NOT EVIDENCE)
5 streams a cell (47900-47904), one run each; SW one in A10u and B10u on 5, elsewhere on one.

| | A10 | B10 | A10u | B10u | A10x4 | B10x4 | A0x4 | B0x4 |
|---|---|---|---|---|---|---|---|---|
| SW / SW noise | 0.67 | 0.71 | 0.59 | 0.51 | 0.59 | 0.44 | 0.75 | 0.54 |
| SW one / SW | 0.99 | 1.02 | 0.99 | 1.06 | 1.03 | 1.00 | 1.00 | 0.97 |
| true levels | 5 | 5 | 5 | 5 | 5 | 5 | 15 | 15 |
| labels, SW | 5.1 | 5.1 | 5.3 | 5.1 | 5.1 | 5.2 | 14.0 | 15.6 |
| labels, SW noise | 19.8 | 11.9 | 53.7 | 38.6 | 85.1 | 65.1 | 89.0 | 84.8 |

**So we expect** claims 1 and 2 to be safe (upper limits at 20 streams about 0.78 or lower). Claim 3 is the weak step: SW's labels in A0x4 average 14.0, right at the edge of 1, with single streams from 10.9 to 16; if it fails, claim 4 is not made. The kill rule is open: only B10u (1.06, streams from 0.96 to 1.21) speaks against it. No weight lay on the ends of the grid.

## What may not be said
Nothing about real plants, the forecast, other batch sizes, errors of another shape, or levels that the screen refuses. SW noise is our device, not a rival's code. Not that two arms are equal where neither is better.

## Run
50 jobs of levels, 40 a round of the choice, 160 test jobs, the report. About 3.8 h on six workers (limit 4 h): levels 0.3 h, BRPC's choices 1.4 h, tests 2.1 h, from the processor times of development runs and v5.43's pace on this machine.
Launcher figs/recall/logs/s44_v544_run.sh; checks tools/recall_variance/test_v544.py. It needs figs/recall/s43/pick.json, whose digest is in the key: launch after v5.43's choice is made.
