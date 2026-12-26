# v5.30 specification: one particle filter for constant and for drifting theta

Status: binding from the commit that holds it; written 2026-12-25/26 (Chicago) after a design review. No study redraw has been built. Written while v5.29 was running, without its records. RESERVED, never used: stream seeds
1090-1092 and 7000-7999, splits 500-529; also not used here: 4100-4123, 4130-4135 (v5.28), 4300-4341 (v5.29). Code: tools/recall_learn/, launcher figs/recall/logs/s30_v530_run.sh, results figs/recall/s30/. calib/ and the
other packages are imported, not changed.

## Question
v5.28's `memory` (theta constant inside a regime) beat the paper's code on R4 but is poor where theta drifts: on MODE0 0.775 min (E) and 0.937 (A), against 0.595 and 0.769 for v5.22's `free-q`.
Can ONE particle filter, with nothing set per data set, be as good as `memory` where theta is constant and returns, and as good as `free-q` where it drifts? Whether it then also beats the paper's code under drift is a
second question with its own reading; development says probably not under E (see Expected).
**All streams are new orders of the same 2,400 plant rows (modes 0 and 1), seen in many studies. The study tests other orders, not new plant data.**

## Model of the arm `learn`: v5.28's filter with two of its constants made unknown
Batches are counted from t = 0.
1. Every regime r has a movement scale q_r from Q: 7 scales, 0 and R/256 to R/8 by halvings (R/256, R/128, R/64, R/32, R/16, R/8), R = 29 min the range of theta: 0, 0.11, 0.23, 0.45, 0.91, 1.81, 3.63 min per batch.
   Inside the regime theta_t ~ N(theta_{t-1}, q_r^2) truncated to the box; q_r = 0 is v5.28's constant theta. A regime keeps its q.
2. A regime begins at batch 0 for certain; before batch t >= 1 a new one begins with probability h_t. Then theta ~ J_t = (1 - m) U + m mean_k S_k as in v5.28 (m = 0.5; J_t = U while nothing is stored), and q ~ p_t, independent of theta.
3. h_t = (1 + n_t) / (20 + t - 1): the mean of a Beta(1, 19) law after the t - 1 transitions before this one, of which n_t were recorded as changes; h_1 = 0.05 = v5.28's constant. n_t counts EVERY change that v5.28's rule
   (births after the current regime's hold more than half of the mass) has recorded in the batches before t, short regimes too.
4. p_t(q) = (a_q + c_q) / (1 + sum c), a = 0.5 for q = 0 and 1/12 for each of the six others. When a regime is closed that v5.28 would store (at least 4 batches), with last batch e, then once c_q <- c_q + sum_i w_{e,i} 1(q_i = q),
   the sum over ALL particles after batch e: the marginal posterior of the scale over all surviving births, not the one given the recorded regime. A cloud that is replaced or dropped later takes nothing from c.
   n and c change at the end of the batch that recorded the change and serve from the next one on.
   They are **empirical pseudo-counts**: plug-in statistics of the whole filter, as v5.28's clouds are, not of a particle. No likelihood is multiplied twice, but an early observation can influence several votes, so the feedback can
   strengthen a mistake. 3 and 4 are no exact posterior of a hierarchical model.
5. Likelihood, noise scale, recording, storing (clouds within 1.45 min replaced, at most 24) are v5.28's, unchanged.

## Particles
State (theta, birth batch b, class q). Unnormalised weights after batch t; W_q = mass of class q after batch t - 1, N_q its number of stay particles, C the number of clouds, L_t the batch likelihood:
- **stay** w = (1 - h_t) W_q L_t / N_q. 1,024 stay particles, at least 64 for every q, the rest in proportion to W_q (largest remainders); inside a class systematic ancestors. So a scale that is unlikely now keeps particles, and
  the weights stay exact. q > 0: a draw from the truncated normal. q = 0: v5.28's Metropolis step when fewer than a share of 0.5 of THIS class have a theta of their own; its target is J_b L_b .. L_{t-1}, J_b as it was at batch b.
- **new regime, uniform part** w = h_t (1 - m) p_t(q) v_j: 512 guided points and 256 atoms per cloud (next line) are v5.28's; v_j already holds the likelihood and the correction for the proposal. h_0 = 1, with 1,024 points.
- **new regime, memory part** w = h_t m p_t(q) L_t / (256 C). m = 0 while C = 0.
- Every new point is there once for each q. Its first likelihood does not depend on q, so this costs no simulator call, and p_t(q) is the whole correction: no factor 7. The number of calls still differs from `memory`'s, because
  Metropolis steps and stored clouds differ.
- Q = {0}: its prior is 1. With h fixed at 0.05 the filter is then `memory`; draw for draw when it is also given v5.28's tag of the random numbers (tested so; the arms have tags of their own).
- The grid (601 points) is the same model without random numbers and without pruning. Births before the current regime's are pooled, which is exact.
- q is one share of the range for all coordinates, so with several parameters the form stays; there blind moves with a large q will need a guided proposal, which is not tested here.

## What was tried and left out (synthetic streams and the three old R4 redraws)
- **The share m learned** (Beta(1, 1), each closed regime counted with its probability of having been a return). It does not cure the first visits: on R4 the RMSE on their first two batches falls by 0.001 min. On synthetic
  returning streams it falls by up to 0.03 there, but the returns lose up to 0.03, and over all batches it is worse by 0.004 to 0.012. It helps (0.001 to 0.007) where nothing ever returns. The loss at first visits stays, and the text says so.
- h fixed at 0.05 beside an unknown q: no difference on R4 and P20, 0.005 to 0.03 worse on the three synthetic constant kinds, between 0.008 better and 0.034 worse under drift. p fixed instead of learned: 0 to 0.015 worse.
- Classes with a speed (theta moves on by v, v a random walk): always preferred by the evidence on smooth drift, but the RMSE was better in 9 and worse in 11 of 20 runs. The error under drift is not lag (lag at most 0.16
  batches); it sits at theta below 8 min (0.8 to 1.4 min there, 0.2 to 0.6 above), where an emulator error is taken for movement. No law of movement repairs that.

## Arms (none is given a change point, a level or a truth)
- `learn`: the method. `learn m=0`: the same, hazard and scales learned identically, no stored regime in the jump law: what is left of `learn` without borrowing. `memory`: v5.28's filter by its code. `free-q`: v5.22's by its code.
- Grids of all four: numerical reference, no arm.
- The paper's code, its own detectors, v5.28's 14 configurations of B-E, C-E and RRA, under A and the ensembles 52100, 52120, 52140, 52160, 52180.
  R4: v5.28's frozen winner, C-E "warm-up 1, adaptive noise" (under A and E); nothing is chosen, so all 24 streams are independent of the choice (not of the rows).
  SWING: all 14 configurations on the first 12 redraws of SWING; the lowest mean RMSE there, once for A and once for the five ensembles together, is written to selection.json by v5.28's rule and runs alone on the last 12.
  The paper's runner reads mode 0's rows there; its own check compares every batch with the stream.
  MIX, P20: no rival, no sentence about the paper. MODE0: all 14, particle seed 0, beside the table.

## Streams, all with the plant's responses. Stream seed = split id = particle seed
- **R4**: 24 new redraws, 4500-4523, as v5.28: 288 batches of 4 rows, 24 regimes, 18 returns.
- **SWING** (drift): 24 redraws, 4530-4553, 60 batches of 20: ALL 1,200 rows of mode 0, each kept whole (x, y, theta), in a new order. Place j has the path value sin(2 pi (j / P + u)), P log-uniform on 200 to 1,200 rows, u uniform;
  the place with the i-th lowest value gets the row with the i-th lowest theta. Theta has 201 different values to nine decimals, 199 of them six times: ties are random on both rankings. MODE0 itself has P = 400: a P from 360 to 440
  is drawn again. Rank matching gives a bent sine where the last cycle is not complete. Theta moves inside a batch too, more so at short periods, which an adaptive noise scale can absorb: the report gives steps and SD of theta
  inside a batch by period.
- **MIX** (switching): 12 redraws, 4580-4591, 192 batches of 4 rows: 16 stretches of 12, by turns constant (5, 10, 15 or 20 min, mode 1's rows, every level twice, never twice running) and drifting: the rows of mode 0 nearest to a walk
  (reflected at 3 and 20 min, SD per batch log-uniform on 0.1 to 1 min) or to a swing (period 50 to 300 batches, amplitude 2 to 8.5 min), by turns, ties at random, no row twice. Visits are counted on the constant stretches.
- **P20**: 6 redraws, 4594-4599, as v5.28. PAPER and MODE0: particle seeds 0-2, known for long; a table, no reading.
Truth of a batch: the mean theta of its rows, as in the paper's runner. Searched on 2026-12-25: 4500-4599 as whole words in all .py, .sh, .md, .txt, .jobs and .cmd files of the repository and of the scratch folder, in file names, and as seed,
split or particle at the head of every .json record (s29, then running, left out): no hit as a seed or split, only counts and page numbers. Repeated on 2026-12-26 with s29:
no use. The first launch repeats it on the repository (unused.py) and does not start if a record, a file name, code or a job list has one of these numbers as a seed. All builders refuse them unless a study job asks, and to everybody
while checks run; every job of ours compares the stream's digest with v5.22's and v5.28's.
A walk over mode 0's rows (draft: WALK) was dropped: reflection and rank matching change its law, and it favours the method's own.

## How drift is tested without tuning on mode 0
1. Q is a ladder of halvings of the range, all prior weights are round numbers, and neither was varied. But mode 0's path (steps up to 2.65 min per batch) was known when the ladder's top, 3.63, was set. The method was chosen on synthetic responses (ensemble 52180 at the row's theta + 0.10 noise) and the old R4.
2. The verdict on drift comes from SWING, real responses in orders on which no filter ever ran. The development paths used mode 0's inputs and thetas, never its responses, and seeds of their own. To test the
   feeding of the paper's runner a reviewer built one SWING order with real responses under the development seed 9700, and the tests build two (9700, 9701) to compare rows; no method ran on them.
3. MODE0 and PAPER were run with `learn` in one look, after it was fixed: particle seed 0, A and two ensembles, once more at twice the particles, and the grid. Later the grid and three fixed-q filters ran on MODE0 again to see where the
   error sits, and the 14 rival configurations once. After the design review `learn` was corrected (hazard, target of the Metropolis step in v5.28's form) and `learn` and `learn m=0` ran there ONCE more, particle seed 0, the same
   emulators, particles and grid: the numbers in the table. No rule or constant was changed because of these runs. MODE0 enters no reading.
4. `free-q` is no untouched yardstick: its scales 0.05, 0.4833 and 2.0 were set after a review that had seen these rows (v522_spec.md, second amendment). On SWING both meet new orders.
5. The limit of this: every SWING redraw holds the same 1,200 rows, so an emulator error at low theta is in all of them. The interval is over orders.

## Scores
RMSE of the posterior mean over all batches; for E the mean over the five ensembles, per stream; R4 and MIX also over the first two batches of returns and of first visits. The OPENING regime is neither: every filter
starts there from the uniform law. So R4 has 5 first visits and 18 returns, MIX 3 and 4. Paired by stream, 95 % intervals by Student's t, with mean, SD,
median and number of streams with a gain. Kinds are never pooled.

## Readings, fixed now (E is the main one, A the second)
Words for a loss against a margin (K, F, N): upper end of the interval below the margin: NO LOSS WITHIN THE TOLERANCE; lower end above it: LOSS ABOVE THE TOLERANCE; otherwise INCONCLUSIVE.
Words for a gain (G, P, H): CLEARLY BETTER: lower end above 0, mean at least 0.05 min and, under E, at least 4 of 5 ensembles positive; BETTER: lower end above 0; WORSE: upper end below 0; otherwise UNDECIDED.
- **K** (R4) loss of `learn` against `memory`, margin 0.02 min: less than half of what memory gave in v5.28 (0.049 E, 0.041 A).
- **F** (SWING) loss of `learn` against `free-q`, margin 0.05 min: less than a third of the lead of `free-q` over `memory` on MODE0 (0.18 E, 0.17 A). Both margins are conventions from earlier results, not shown to matter in operation.
- **G** (SWING) `memory` minus `learn`.
- **P** the paper's rival minus `learn`. SWING: the last 12 redraws are the MAIN reading, all 24 descriptive (the choice is among them). R4: all 24.
- **H** (R4), what borrowing adds: `learn m=0` minus `learn`. Beside it, without a word: the first two batches of returns and of first visits, and MIX (all batches, returns, first visits).
  The report counts the regimes and clouds stored on SWING and MODE0: a win under drift without stored clouds is no evidence for borrowing.
- **N** (P20, beside the answer) loss of `learn` against `memory`, margin 0.05 min. MIX: the differences to `memory` and `free-q` with intervals, no word.
- **R** comes first, per reading and emulator group: the mean RMSE of particles and grid differ by at most 0.02 min for each of our arms in the reading (K: `learn`, `memory`; F: `learn`, `free-q`; G: `learn`, `memory`;
  H: `learn`, `learn m=0`; N as K; P: `learn`) and for the paired difference that the reading is about. Two arms each within 0.02 could be 0.04 apart. Where one is not, the word is WITHHELD and the numbers stay.
**The answer is YES only if under E K and F both are NO LOSS WITHIN THE TOLERANCE and G is BETTER or CLEARLY BETTER.** If one of them has another word: NO, naming it. If none has, but one is WITHHELD: NO ANSWER. It is given in one
sentence with P on SWING and H on R4 beside it, whatever they are.

## Development (one process; all numbers from one ensemble, 52100, and A; RMSE in min, E / A)
| streams | `memory` | `learn` | `learn m=0` | `free-q` |
|---|---|---|---|---|
| R4, 3 old redraws | 0.507 / 0.682 | 0.515 / 0.692 | 0.534 / 0.718 | 0.547 / 0.728 |
| P20, 3 old redraws | 0.460 / 0.601 | 0.460 / 0.618 | 0.460 / 0.619 | 0.458 / 0.629 |
| synthetic, constant, 6 levels return: 24 x 12 batches of 4 rows (4 streams) | 0.876 / 1.276 | 0.848 / 1.240 | 0.889 / 1.266 | 0.960 / 1.310 |
| the same, 12 x 5 batches of 20 rows (4) | 0.403 / 0.770 | 0.419 / 0.789 | 0.464 / 0.807 | 0.451 / 0.804 |
| synthetic SWING (6), the study's generator | 0.885 / 0.889 | 0.636 / 0.796 | 0.639 / 0.796 | 0.624 / 0.779 |
| synthetic MIX (8), the study's generator | 0.634 / 0.807 | 0.604 / 0.806 | 0.627 / 0.820 | 0.622 / 0.806 |
| the same, first two batches of returns | 0.698 / 0.847 | 0.802 / 0.889 | 0.988 / 1.044 | 0.963 / 0.987 |
| MODE0, seen before (ensembles 52100, 52140 / A) | 0.676, 0.810 / 0.937 | 0.586, 0.611 / 0.758 | the same runs | 0.587, 0.607 / 0.769 |
| PAPER, seen before | 0.402, 0.144 / 0.718 | 0.408, 0.150 / 0.692 | 0.406, 0.149 / 0.696 | 0.428, 0.153 / 0.693 |
Computed after the corrections with the study's code. All rows but the last two are grids; the synthetic responses are ensemble 52180's. `learn` was picked among seven variants on R4, P20, the constant rows, an older MIX and 24 more synthetic
streams, so those rows are optimistic; SWING and MIX here are new orders (seeds 9700-9707) made after it was fixed. MODE0 and PAPER: particles; `memory` and `free-q` are means of three particle seeds from v5.28's records, the other
two are seed 0. Stored regimes: 23 on every R4 stream, none on 11 of the 12 SWING runs (one on the other), none on MODE0. The corrections moved nothing on R4 by more than 0.001 min. Particles minus grid on the six SWING
runs of `learn`: 0.000 in the mean (A, four particle seeds, SD of a run 0.005) and 0.009 in the mean (E 52100, one seed, single runs up to 0.028).
A reviewer's replications on development SWING gave -0.002, SD 0.015 per run: 1,024 stay particles are kept.

## Power
Half widths on 24 streams. K: loss 0.008 (E) and 0.011 (A), SD 0.006 and 0.005 over three streams; with three times that SD 0.008. F: +0.013 (SD 0.015) and +0.018 (SD 0.037), 0.006 and 0.016. G: 0.249 (SD 0.140) and 0.093 (SD 0.077),
0.059 and 0.033. H: 0.019 and 0.026, SD 0.005 and 0.004; with three times that SD 0.007. SDs come from three and six streams and can be off by a factor of two. P on R4: v5.28's SD 0.37 gives +-0.16 around about 0.23; P on the last 12
of SWING has half the streams. All these half widths come from grids: particle noise of about 0.015 per SWING stream adds to them, so that of F under E is about 0.009 instead of 0.006.

## Expected, so that nobody reads it as a surprise
- K and F NO LOSS, G CLEARLY BETTER: YES. `learn` does not beat the better of the two on either side: it costs about 0.01 min on R4 and 0.01 to 0.02 against `free-q`. Its gain is that nobody has to know which filter to take.
- **H: BETTER, not CLEARLY**: on the old R4 redraws borrowing adds about 0.02 min, below the floor of 0.05 for "clearly"; about 0.08 on the first two batches of returns, and it loses 0.03 to 0.06 on those of first visits. On SWING and
  MODE0 `learn` and `learn m=0` are almost always the same run.
- P on R4: better by about 0.23 min in the mean, 0.11 in the median (v5.28: 0.240 [0.084, 0.396] on 24, of which memory gave 0.049; its last 12 alone NOT DECIDED).
- **P on SWING: open.** All 14 configurations on three synthetic SWING orders of the study's generator (periods 319, 883 and 260 rows), RMSE per order. E: `learn` 0.621, 0.749, 0.658 (mean 0.676), the lowest configuration C-E published
  0.694, 0.467, 1.122 (0.761), then B-E published (0.764). A: `learn` 0.743, 0.695, 0.915 (0.784), the lowest RRA prior fixed 0.858, 0.726, 1.090 (0.891). So `learn` was ahead on the two fast paths and, under E, clearly behind on
  the slow one. The draft expected WORSE under E, from three orders of the older generator on which the paper's code did better; three orders decide nothing. The gain varies between orders with an SD of about 0.37 under E, which is a half
  width of 0.24 on the last 12: UNDECIDED is likely there. On MODE0, seen before, `learn` had 0.586 against 0.628 for the best of the 14 (E 52100) and 0.758 against 0.789 (A).
- MIX: overall level with `memory` or slightly better, but 0.04 to 0.1 min worse on the first two batches of returns: after a drifting stretch the filter expects movement.

## What may not be said
Nothing about new plant data, other factories or several parameters. No "confirmation". Not "beats the paper under drift" unless P on SWING says so under E on the last 12 redraws AND on all 24; not "better than `free-q`": F is a tolerance. Not "learns the hazard and the
drift by Bayes" without "plug-in". Not that borrowing helps under drift. No sentence about MIX against the paper. SWING's paths are smooth and periodic and its rows are in every redraw. MODE0's numbers are never quoted without saying that they were seen before.

## Run
Parts: ours (66 redraws and 6 known runs, six emulators: 432 jobs), rivals (12 redraws of SWING and MODE0, 156 jobs), selection, winner (SWING last 12, R4 24: 216 jobs), report. On six workers, from
development times on a busy machine: ours 1.8 h, rivals 2.4 h, winner 0.5 h, **about 5 h** together. Before the run: an independent review of code and text.
Selection discipline, manifest, resuming and refusal of changed code as in v5.28 (run_v530.py). `free-q` and `memory` on PAPER and MODE0 have to give the records of v5.22 and v5.28 number for number. Tests: test_v530.py; planted
faults: faults_v530.py. No test, fault or development launch may build or score a study redraw: streams.py refuses, and the tests replace the builders below it by ones that refuse. Development launches use the old redraws, and for
SWING, MIX and MODE0 artificial responses.
