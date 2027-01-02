# v5.54: entrance recall, theta-only adaptation, on the old PlantSim rows, exploratory

LIMIT: this is not v5.52's method.  That takes one input; PlantSim has five, and without new method code the full method cannot run here.  What runs is a theta-only adaptation: theta is recalled, no discrepancy is borrowed.  Wherever this note or the report says Entrance, it means that.

Written 2027-01-01, before the run.  The 1200 rows of physical_data.csv, mode 1, were used for development many times: nothing here confirms anything, there is no verdict, and the results change no setting.  The locked panels, seeds 1090-1092 and split ids 500-529 are not read.  Code: tools/recall_plantold/.

## Can v5.52's method run here?  No

PlantSim has five inputs and one parameter.  calib/recall/driver.py is written for one input in [0, 1]:

| part | what stops it |
| --- | --- |
| fingerprint.py, the mean curve and the distance D | curve on a one-dimensional grid of 50 points, discrepancy on 12 support points and a kernel of \|x - x'\| in one input |
| theta_fuse_pf.py, theta_fuse.py, predictive.py, oracle.py | the formula sin(5 theta x) + 5 x is written in, x flattened to one number a row, theta in [0, 3] |
| driver.py, multiregime.py | every batch as `x[:, None]`; true curves on the same grid |

v5.53's adapter exchanges the formula in these places and nothing else: it hands on one input, so it does not carry over.  The learner's discrepancy support takes several inputs; that part does not stop it.

## What runs instead

calib/recall/dim_screen.py, unchanged, the same search in several inputs: mean curves with an additive discrepancy on 64 points of the input box, D, softmax, smoothed theta of the entrances, the fused particle filter.  Setting of v5.52: eps 1.3, beta 10, m 3.  D is made comparable by the frozen rule of the plant evaluation (mc_scale: the simulator has the spread of the early studies' one).  Differences from v5.52:

- Theta alone.  No discrepancy is borrowed or forecast.  Theta's weights never used it in v5.52 either, but the mixture's weights did.
- `mixed` is another mixture: the recalled filter and Flat, half each at the restart, then by their evidence (rule mix:log:0).  In v5.52 the partner is the BRPC learner, the start follows the distance, and the weights follow the forecasts with a share of 0.2 that is mixed again in every batch.  `hard`, the recalled filter alone, is shown beside it.
- The code has no detector.  Under `detected` it restarts where BRPC B-E's own BOCPD made a `full` restart.  A `delta_only` restart of B-E keeps its theta, so it restarts no recall arm.  One chain of restarts for all recall arms.

| arm | |
| --- | --- |
| BRPC C-E, B-E | tools/compare_brpc_plantsim.py, the paper's code; unchanged; prior 1 to 30 min as the other arms, noise sd fixed at 0.10.  `as published`: prior 3 to 21 min, noise 0.05, own detector; the prior leaves out 25 and 30 min, so its figure without 30 min is marked.  The rows of the replay under `detected` are marked too: outside the paper's setting (20 rows, levels in order), not a comparison |
| Flat | the same filter, uniform prior.  Noise variance of all recall arms: max(0.10^2, smallest SSE of the batch / rows) |
| Entrance | the theta-only adaptation.  Flat where nothing is within eps |
| Pooled | all entrances alike at every search, no distance read, as in v5.52 |
| Oracle | as many entrances as Entrance with its weights, nearest in the true theta (mean square over the window), selected by v5.52's own function.  Flat where Entrance is.  No upper bound: on a first visit it too has other levels alone to borrow from |
| POP, POP no memory | v5.52's, with the network as simulator read off a table; theta scaled to [0, 3], responses doubled so that the floor 0.2 of its learned noise is 0.10 |

## Streams, reported apart

- Paper's stream: 20 rows a batch, rows in the paper's order, 5, 10, .. 30 min, 10 batches each.  One stream, 10 runs (seeds 59000-59009) that differ in random numbers.  No level returns, so there is no EARLY.  With the true changes every entrance is of another level; under `detected` that does not hold, since after a false alarm the earlier part of the same level is an entrance.
- Replay: 4 rows a batch, 24 segments of 12 batches, every level four times, rows and order drawn by the seed.  24 redraws (seeds 59010-59033).

Trial seeds 59190-59199.  Each stream with the true changes, `given`, and with changes each method finds, `detected`.

## Scores, in minutes

Theta MAE and RMSE over all batches; EARLY, the first two batches after a return, and LATE, the rest of it; FIRST, the first two of a level never seen, without the stream's start.  Under `detected` ALL and LATE include what recall repairs of false alarms.  Each with and without the batches at 30 min, which is the edge of the prior's box and where the network is off by about a minute.  Entrance over every arm, and Flat over BRPC beside it, paired by stream, on the replay alone.  Its 95 % interval covers redraws of the same rows, not other plant data.  Under `detected` a table sorts the returns by the first alarm of B-E: full at once, one batch late, delta-only, neither batch.  It stands beside EARLY and replaces nothing.  False matches by true level: weight on entrances of another level, share whose heaviest entrance is of another level, distance in minutes.

## How to read it

- The value of the history is Entrance / Flat: same filter, same restarts.  Entrance / BRPC under `detected` is mostly something else.  B-E's detector often speaks one batch after the change, or resets the discrepancy alone, and until then B-E stays at the old level.  2 % of the recall arms' particles start anew in every batch, so Flat is there at once.  That gap is the 2 % jump of the estimator, not recall (checked on the two trial replays, `detected`, EARLY: without the jump Flat has 4.05 and 2.71 min, as B-E with 3.98 and 2.59; with it 0.57 and 0.91); Flat / BRPC is printed beside Entrance / BRPC.
- At eps 1.3 every search finds an entrance, on a first visit too; the softmax does the choosing and the mixture the protection.
- The two streams are never pooled, and v5.52 alone decides about Entrance and POP.

34 jobs: about 3 processor minutes for a run of the paper's stream, 6 for a replay; 30 to 45 minutes on six workers.
