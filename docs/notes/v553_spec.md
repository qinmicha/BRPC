# v5.53: the methods of v5.52 on real wind tunnel data

Written 2027-01-01, before any test file was opened. Binding from the tag `v553-freeze` on. Beside it: `docs/notes/wind_tunnel_split.md` (the split) and `docs/notes/v552_criteria.md` (the criteria). The simulator's source: `docs/notes/public_simulators.md`. Code: `tools/recall_tunnel/`.

## Question

Does entrance recall, the proposed method, estimate theta better than BRPC, and not worse than POP, when regimes return on a real device? It is the same method with the same setting as in v5.52. Nothing was designed for these data.

**Said beforehand.**

- Entrance / POP will likely be UNDECIDED: the test has about 27 static returns, in four recordings of one device. The two scenes disagree on train, and the better one rests on three returns of one run (Train).
- If it HOLDS, the reason will mostly be the detector, not the loan: in the jumps of train Flat, which borrows nothing, is ahead of POP too.
- Entrance / BRPC will likely be UNDECIDED too: on train it is 0.97 against a BRPC that is tuned on the same segments.
- v5.52's dynamic criterion cannot be tested here. The only scene with a moving theta, the walks, moves it less than any of the methods can see (Train). The walks get no reading.

## Data

Wind tunnel recordings of Gamella, Peters, Bühlmann 2025 (`wt_walks_v1`, CC BY 4.0). Two fans with changing loads, a hatch in the side, barometers. The hatch is what changes and returns. It is recorded, and no method sees it.

- Train: one run of jumps, two of the fast square wave, walks 2 to 8. Test: one run of jumps, three of the square wave, walks 9 to 16.
- Dropped, decided on train: the slow square wave (one change, no return); walk 1 (1,016 rows).

## Model

One parameter r, an airflow ratio between 0 and 1, from the published models A1, C2 and C3. More r means more air and less resistance; opening the hatch raises it.

P_downwind - P_ambient = zero + 74.82 (1 - r) (w_in^2 - w_out^2) Pa, w = fan load after a first-order lag of 1.7 s.

- Input: x = (w_in^2 - w_out^2 + 1) / 2, in [0, 1]. Commanded loads, not measured speeds: in some regimes the speed sensors are switched and read wrong.
- Box: r in [0.5, 1.0], mapped to [0, 3]. At 1 the fans make no pressure. Published values: 0.70 closed, 0.85 open.
- Unit: 10.2 Pa, by the rule of the frozen plant evaluation (`calib/recall/dim_screen.py`: `mc_scale_for`). The noise sd 0.2 that all methods are told is then 2.04 Pa. On train the rows scatter by 2.2 to 2.5 Pa (median over segments) around a line through their segment, and by 1.0 to 1.4 Pa inside 100 rows.
- **eps and beta mean what they mean in v5.52.** Both act on the distance of response curves in units of y. 0.2 of these units is the noise sd that the methods assume, there and here, so eps = 1.3 is 6.5 noise sds in both. Shut and open hatch are 0.6 apart, 3 noise sds; v5.52's regimes are at least 0.25 apart. The unit comes from the simulator and its box alone, not from any result.
- Left out: A1's minimum-load floor. The published fan speed does not fall below that of a small load; here w is the commanded load itself. On train the speeds level off near load 0.1. That is worth at most 0.2 Pa, a tenth of the noise the methods are told, and counts as the simulator's error.
- The rest of the simulator's error is the model's own: both fans act alike in C2 and do not in the data, the fan curve is straight, and the zero moves.
- **The zero.** The two barometers differ by an offset that C2 does not have: -7 to +17 Pa, another one in each recording. It is measured once, before the first batch, as the intercept of a line (rows 2,000 to 10,000 of the jumps, since the barometers warm up; the first 1,000 rows elsewhere), and taken off for all methods. Scored rows begin after these rows; the code refuses anything else. Its later drift stays in. Each record keeps the zero and how far the hatch was open over its rows.

## Scenes

A batch is 4 or 20 rows, drawn from a stretch of rows, one in each equal part; batches follow the clock. 4 and 20 are reported apart.

| scene | segment | batches | returns on test | class |
| --- | --- | --- | --- | --- |
| jumps | between two changes of the hatch position; other settings jump too | 8 per 10,000 rows | about 10 | static |
| square | between two changes, about 1,250 rows | 8 | about 17 | static |
| walk | the hatch wanders over 0 to 45 degrees; seen in pieces of 1,600 rows with pauses of 650 | 8 | 31 | none: no reading |

**Joins.** A stream puts the recordings of a scene one after the other. Rule for jumps and square, fixed on train: two stretches in a row at the same hatch position are one segment. Nothing has changed at such a join, so no method is told of it, it is neither a change nor a return, and the batches after it count as later batches (LATE) of the segment. If the position differs at a join, it is a change like any other. On train both square runs begin and end at 45 degrees, so their join falls away: 11 returns, not 12. In the walks every piece is a segment of its own, in one recording and across two.

In the walks the first angle of a piece lies close to an older one (median 0.3 degrees on train), and in 78 % of the cases that one is not the first batch of its piece: returns into the middle of an old path.

**Truth.** Jumps and square: least-squares r on all rows of the stretch between two moves. Walks: a line r = 0.715 + 0.135 H / 45 in the recorded angle H, fitted on train (published: 0.70 and 0.15). Beside it the recorded hatch position, free of any model, for false matches.

The oracle also needs a true discrepancy. It gets the constant that the rows of the stretch (walk: of the batch's part of it) leave over the simulator at the true theta. On this device that is mostly the moving zero: up to 3 Pa either way in the square wave, 7 Pa with the hatch open in the jumps.

## Arms

| arm | what | code |
| --- | --- | --- |
| Entrance | the proposed method, whole: distance of mean curves, softmax, smoothed theta and discrepancy borrowed, then the learner's own updates, mixed with the local learner | v5.52's call, `tools/recall_matched/arms.py` `family`, of `calib/recall/driver.py` |
| Flat; Flat, delta; Pooled; Oracle; Entrance, hard | its family, as in v5.52 | the same call |
| BRPC as in v5.52 | the local learner inside the family, 1024 particles, not tuned | the same call |
| BRPC | the paper's code, configuration chosen on train | `tools/recall_versus/rivals.py` |
| POP; POP, no memory | strong baseline; its estimator without history | `tools/recall_matched/filters.py` |
| a constant | the mean truth on train, always. No method: it shows what a scene can tell | |

**The simulator.** `calib/recall/` has sin(5 theta x) + 5 x written into nine places. `tools/recall_tunnel/adapter.py` rebinds them while the driver runs, as `calib/recall/fastfit.py` rebinds its fit, and puts them back. `calib/` is not edited. The checks (`test_v553.py`):

- with the early simulator put in through the adapter, v5.52 development streams give the same rows, searches, labels and diagnostics, bit for bit;
- the comparison sees a simulator that is off by 1e-12;
- no sine is computed in a run on the tunnel;
- no arm but the oracle reads the truth, and the noiseless curves that the driver asks for enter no estimate and no forecast.

Nothing of the method had to change.

**Change points, as in v5.52.** `detected`: every method finds the changes itself, the entrance family by BOCPD in its local learner. This decides. `given`: every method is told the true first batches; POP still infers where a change goes. This explains. It does not put the arms on one footing either: POP knows of a change before it forecasts the batch, Entrance forecasts first and restarts after it, so POP's forecast has an advantage at the change; theta is scored after the batch for both. The tuned BRPC starts afresh at every true change and may still restart inside a segment.

## Settings

- Entrance and its family: v5.52's, frozen there: BOCPD, form mixed, eps 1.3, beta 10, m 3. No choice here.
- POP: v5.52's.
- BRPC: chosen on train for each cell and each reading, by the reported main score itself, the arithmetic mean over segments and over the three draws. 12 configurations, then the neighbours of the best, at most 4 rounds (the walk of v5.45). A configuration whose code breaks down numerically on a draw is out and is named in the record. In the test a breakdown keeps the last valid theta, is scored, and is counted in the report.

Seeds (they draw rows, no more): 58000-58009 test, 58200-58202 choice, 58900-58949 development.

## Scores

Main: mean absolute error of r in the first two batches of a return, counted from the TRUE change (EARLY). Beside it: the rest of a return (LATE), the first two batches of a regime never seen (FIRST), all batches (ALL), and the RMSE in Pa of each method's own forecast. POP's forecast has no discrepancy and the tuned BRPC's code reports none.

R = error of Entrance / error of the other arm, summed over segments after the mean over draws. The interval resamples segments (4,000 times), so more draws do not narrow it. Every arm and both cells of a scene must have the same segments; the report refuses a record that is missing, not finite or not in line.

**Reading**, v5.52's for a static class: Entrance / POP, `detected`, EARLY, geometric mean over jumps4, jumps20, square4, square20.

- HOLDS: upper end at most 1.05. FAILS: lower end above 1.05. Else UNDECIDED.
- "Entrance better than BRPC" is said only if the upper end is below 1 against both BRPC columns, the tuned one and `BRPC as in v5.52`.
- Ratios over every batch meet a BRPC that was tuned for the first two batches of a return, so `BRPC as in v5.52`, which is not tuned, always stands beside it there.
- The constant: where an arm has no less error than the constant, a ratio with it says which arm errs less, not that either has found theta. Where that is so for every arm, the cell shows no estimation at all. The report names these arms and cells (jumps4 is the candidate). The cell stays in the class either way.
- Nothing else enters: not `given`, a single scene, a row count, the walks.
- **A HOLDS is about this aggregate on these recordings.** It is no evidence for another tunnel. The jumps are one physical run and carry half of the weight.
- Jumps and square always stand beside the verdict, in the same table, with their numbers of returns.
- A HOLDS is about the whole method, detector included. It is not credited to borrowing; for that the report has Entrance / Flat.

False matches: the weight that Entrance puts on entrances of the other hatch position, in the first two batches of a return.

## Test

1. `bash figs/recall/logs/s53_v553_run.sh choice`: train files alone; writes BRPC's configurations.
2. `V553_STUDY=1 python -m tools.recall_tunnel.run_v553 freeze --out figs/recall/s53` checks that the choices come from draws 58200-58202, builds these streams again and compares their digests and segments with the choice records, and writes `docs/notes/v553_freeze.json`: sha256 of every file used, and the choices. Commit all files that it names (the launcher with `git add -f`, since `figs/` is ignored); tag `v553-freeze`.
3. `bash figs/recall/logs/s53_v553_run.sh test`. It refuses without the tag, or if a frozen file differs on disk, in HEAD or under the tag. It checks the archive's sha256, writes `docs/notes/v553_opened.json` before the first byte of a test file is read, unpacks the test files alone, and runs once: the seeds 58000-58009 and all cells, nothing else. With a report there, no test file is read again.

**If something fails**, fixed before the run:

- The archive has another sha256: nothing is opened and nothing is written.
- The unpacking is cut off: `v553_opened.json` stays, and the same command unpacks anew. No result can exist by then, since jobs read the finished folder only.
- A test recording fails a check (a column lacks or is not finite, time runs backwards, no stretch after the zero's rows): it is left out, alike for every method, draw and row count, and the report names it and the check. Nothing is repaired. If a scene has no recording left, its jobs fail.
- A test job leaves no record: the launcher runs it once more. A walk cell that still lacks a record, or has a wrong one, is left out whole and named, and the report is made. A cell of the jumps or the square wave that still lacks one: no report and no verdict, and that is what is reported, with the words of the failed job.

One launcher at a time: it holds the folder `figs/recall/s53/lock`. A record is never written over.

`python -m tools.recall_tunnel.test_v553 --path FOLDER` rehearses all three steps in a copy of the repository, on train files under the test's names.

## Train

Development draws 58901-58903 of the train recordings, the study's own test job, after the join rule. BRPC is tuned by the study's full walk on one other draw of the same segments (58925), the study itself uses three; in the walks it has only the best of its 12 first configurations. It never broke down. Mean absolute error of r in the first two batches of a return:

| cell (returns) | changes | Entrance | Flat | Pooled | Oracle | BRPC | BRPC as in v5.52 | POP | POP, no memory | a constant |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| jumps4 (3) | detected | 0.058 | 0.065 | 0.062 | 0.057 | 0.068 | 0.077 | 0.092 | 0.102 | 0.070 |
| jumps20 (3) | detected | 0.023 | 0.031 | 0.027 | 0.023 | 0.026 | 0.034 | 0.041 | 0.037 | 0.070 |
| square4 (11) | detected | 0.057 | 0.062 | 0.059 | 0.057 | 0.054 | 0.077 | 0.051 | 0.052 | 0.071 |
| square20 (11) | detected | 0.047 | 0.052 | 0.050 | 0.045 | 0.043 | 0.063 | 0.045 | 0.050 | 0.071 |
| walk4 (27) | detected | 0.068 | 0.069 | 0.071 | 0.063 | 0.055 | 0.078 | 0.058 | 0.059 | 0.036 |
| walk20 (27) | detected | 0.087 | 0.083 | 0.089 | 0.084 | 0.076 | 0.099 | 0.097 | 0.093 | 0.036 |
| jumps4 (3) | given | 0.031 | 0.045 | 0.037 | 0.025 | 0.037 | 0.046 | 0.040 | 0.043 | 0.070 |
| jumps20 (3) | given | 0.008 | 0.013 | 0.008 | 0.008 | 0.011 | 0.013 | 0.010 | 0.012 | 0.070 |
| square4 (11) | given | 0.034 | 0.042 | 0.038 | 0.022 | 0.037 | 0.043 | 0.021 | 0.038 | 0.071 |
| square20 (11) | given | 0.036 | 0.041 | 0.040 | 0.036 | 0.033 | 0.043 | 0.032 | 0.039 | 0.071 |
| walk4 (27) | given | 0.063 | 0.074 | 0.069 | 0.057 | 0.072 | 0.082 | 0.047 | 0.063 | 0.036 |
| walk20 (27) | given | 0.081 | 0.087 | 0.088 | 0.080 | 0.081 | 0.095 | 0.070 | 0.078 | 0.036 |

Ratios, first two batches of a return. The jumps have three returns, so they and the static class have no interval on train.

| ratio | changes | static | jumps | square | walk |
| --- | --- | --- | --- | --- | --- |
| Entrance / POP | detected | 0.80 | 0.60 | 1.08 [0.97, 1.24] | 1.02 [0.88, 1.20] |
| Entrance / BRPC | detected | 0.97 | 0.88 | 1.07 [0.94, 1.22] | 1.18 [0.97, 1.47] |
| Entrance / BRPC as in v5.52 | detected | 0.73 | 0.72 | 0.74 [0.58, 0.89] | 0.87 [0.79, 0.96] |
| POP / BRPC | detected | 1.21 | 1.47 | 0.99 [0.89, 1.06] | 1.15 [0.87, 1.54] |
| Entrance / Flat | detected | 0.87 | 0.83 | 0.91 [0.83, 0.98] | 1.02 [0.91, 1.18] |
| Flat / POP | detected | 0.93 | 0.72 | 1.18 [1.07, 1.41] | 1.01 [0.89, 1.13] |
| Entrance / POP | given | 1.04 | 0.79 | 1.37 [1.18, 1.71] | 1.25 [1.12, 1.38] |
| Entrance / BRPC | given | 0.89 | 0.79 | 1.01 [0.82, 1.19] | 0.93 [0.86, 1.02] |
| Entrance / BRPC as in v5.52 | given | 0.72 | 0.64 | 0.82 [0.69, 0.96] | 0.81 [0.72, 0.90] |
| POP / BRPC | given | 0.85 | 0.99 | 0.74 [0.53, 0.88] | 0.75 [0.68, 0.84] |
| Entrance / Flat | given | 0.74 | 0.64 | 0.85 [0.73, 0.98] | 0.89 [0.82, 0.96] |
| Flat / POP | given | 1.41 | 1.24 | 1.60 [1.22, 2.31] | 1.41 [1.27, 1.54] |

What it shows.

- **The loan helps a little.** Entrance / Flat in the square wave is 0.91 [0.83, 0.98] detected and 0.85 [0.73, 0.98] given.
- **Against POP, detected:** ahead in the jumps, about equal in the square wave. The lead in the jumps seems to come mostly from the detector: POP meets 0.25 of the changes within two batches in jumps4, the entrance family 0.58; Flat / POP is 0.72 detected and 1.24 given. Three returns carry this.
- **Against POP, given:** with the detector out of the way POP is better in the square wave, 1.37 [1.18, 1.71]. POP goes on learning in the later batches: over every batch of the static class Entrance / POP is 1.78 [1.56, 2.11] given and 1.13 [1.04, 1.18] detected.
- **Against the tuned BRPC, detected:** no lead shown: 0.97 over the static class, 1.07 [0.94, 1.22] in the square wave, 0.88 in the jumps (three returns). Tuning decides this: against the best of BRPC's 12 first configurations the square wave had 0.71 [0.54, 0.87]. Against `BRPC as in v5.52`, not tuned, it is 0.74 [0.58, 0.89].
- **Over every batch** of the static class, detected, Entrance is at 0.84 [0.71, 0.89] of the tuned BRPC and at 0.84 [0.74, 0.95] of `BRPC as in v5.52`; given, at 1.19 [0.98, 1.36] and 1.02 [0.94, 1.09]. The tuned one was tuned for the first two batches of a return, not for this.
- **The constant.** In jumps4, detected, POP and `BRPC as in v5.52` have more error than a constant (0.092 and 0.077 against 0.070), Entrance has less (0.058). In square4 `BRPC as in v5.52` has more.
- **Detection is the weak part here.** The entrance family restarts 3 (jumps4), 7 (jumps20), 1.3 (square4) and 2.6 (square20) times for every true change. A likely reason, not tested: neighbouring rows share a slow error, and the detector takes it for a change.
- **False matches.** Where Entrance searched, the other hatch position got 0.25 (jumps4), 0.08 (jumps20), 0.28 (square4) and 0.33 (square20) of the weight at batch 1 of a return. A batch of the square wave covers 0.22 to 0.33 of the input range (median), while the distance compares curves over the whole range.
- **The walks decide nothing.** Theta moves by 0.036 (sd), and a batch cannot see it: with ALL rows of a batch the least-squares error is 0.105. A constant has a smaller error (0.036) than every arm (0.047 to 0.099), the oracle included.

**Expected on the test**, `detected`. Train segments (3 jumps, 11 square) drawn again to the number of test returns, about 10 and 17:

| ratio | static | jumps | square |
| --- | --- | --- | --- |
| Entrance / POP | 0.81 [0.63, 0.96] | 0.62 [0.37, 0.84] | 1.08 [0.99, 1.20] |
| Entrance / BRPC | 0.97 [0.74, 1.17] | 0.89 [0.53, 1.26] | 1.07 [0.97, 1.18] |
| Entrance / BRPC as in v5.52 | 0.73 [0.65, 0.79] | 0.72 [0.65, 0.77] | 0.74 [0.62, 0.85] |

These ranges are too narrow: the jumps repeat three returns of one run. They are no statement of power, and no chance of a HOLDS is given.

## Weak points

- One device. The jumps are one physical run; the square wave has three. Four returns are enough for an interval by the code, and about ten of one run are still one run.
- The static mean mixes two different results. Jumps and square are shown apart.
- A HOLDS cannot say that borrowing beats POP's memory. `given`, and the bridge Entrance / Flat x Flat / POP, no memory x POP, no memory / POP in the report, say more about that.
- POP learns the residual variance, the entrance family holds 0.2. The two estimators differ.
- The rows' errors are alike over about 20 seconds; every method treats them as independent.
- In the jumps the zero is 6 Pa higher with the hatch open. C2 does not know that; it helps to tell the positions apart and is part of the truth's error.
- Truth in the jumps and the square wave is a projection that uses the same zero; it moves by about 0.01 between segments of one position.
- In the train table BRPC's configuration and the constant were fitted on the same segments that score them, so both look better there than they may on the test. With three returns in the jumps BRPC's choice can fit chance: in jumps20, detected, the chosen one has 0.026 on the table's draws and one of the first 12 had 0.017.
- The entrance family draws its particles from a seed that depends on the stream's description. Four seeds on one train draw of square4 gave EARLY errors of 0.0525 to 0.0529 for Entrance and 0.054 to 0.056 for Flat.
- The tuned BRPC reports no forecast; the forecast of `BRPC as in v5.52` stands in the report.

## Time

Measured on one process beside another run. The choice: 7 to 25 minutes a draw for a static cell (jumps20 the longest), so about 1.5 h on six workers for three draws; the walk cells were not timed. The test: 60 jobs of 1 to 4 minutes, about 30 minutes. About 2 h in all.
