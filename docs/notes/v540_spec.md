# v5.40 specification: how often must regimes return before borrowing pays, on a second simulator family

Status: 2026-12-29 (Chicago). Design and code, reviewed once (changes: Development), not launched, no study stream built. First of at most two rounds.
Code: tools/recall_share/, results figs/recall/s40/. calib/ and the other packages are imported, not changed.

## Questions, in this order of importance
v5.37 has only the two ends (4 rows, all batches, `mix learned` / BRPC: 0.75 where every regime returns, 1.00 where none does), and everything so far comes from one generator family.
1. At which shares of returns among the changes does the filter beat BRPC in theta on all batches, at 4 rows and 5 parameters?
2. At which shares does borrowing beat the same filter without it, and what does it cost at 0?
3. Does `mix`, which names stored regimes, beat a broad pooled prior that borrows as much?
4. Is v5.37's lead there on the second family at all? If not, that is a main result.

## The simulator (tools/recall_share/simulator.py)
Eight inputs uniform on [0, 1], five parameters on [0, 3], true ones drawn inside [0.2, 2.8]^5, none of the first family's code:
u = 2.6 exp(-t3 x3 (0.5 + x4)) sin(3 t1 x1 + 2 t2 x2); v = sin(3 t4 x5 - 2.5 t5 x6); f = u + (0.8 + x7) v + 0.5 x8 u v.
The first family is a sum of sines, one parameter each; here about half of the variance of f over theta is not additive in theta.
**Error.** The process is f + delta, delta one draw per stream of a Gaussian process in x and theta together, made of 512 random cosines, mean square 0.10, lengths 0.75 in x and 2.0 in theta, minus its projection on the tangent of f at theta, so that the generating theta is a stationary point of the least-squares fit (on 3,000 reference rows, not on the rows of a stream). Noise sd 0.2 as before.
**Screens.** A theta is refused if another basin, all coordinates refitted, has a misfit within 20 % of its own (v5.33's), or if it lies within 0.15 of another level. v5.27's profile screen needs an additive simulator and is left out.
**What was looked at before it was fixed,** simulator alone, no method run: sd of f over the inputs, slopes, posterior sd of theta from the 40 rows of a visit (Gauss-Newton), the part not additive in theta, rival basins, the size of delta, time per call. A form with saturating rates was dropped because 40 rows left a posterior sd of 0.2 to 0.7; of five forms with waves one was taken and its constants set for an sd of f like the first family's.
Fixed at: sd of f 1.39 (first family 1.39); posterior sd of a visit, median 0.05, 0.07, 0.17, 0.05, 0.06 (first 0.06, 0.06, 0.06, 0.08, 0.08), so t3 is known less well than anything in the first family; delta's mean square after the projection 0.080 (mean of 400 draws, median 0.073), its root 20 % of the sd of f, as in the first family. The screen seldom refuses: 2 of 107 thetas on seven development seeds (first family: 15 of 35 on four). One thing is easier: two thetas differ in f by 1.9 on average, in the first family by 0.8, so changes stand out more, for both sides.

## Cells
5 levels x 3 visits x 10 batches, noise sd 0.2: 15 regimes, 14 changes, exact returns.
- **S10**: 10 returns, 4 rows a batch; v5.37's order, "three quarters". **S7**: 7 returns, 4 rows. **S4**: 4 returns, 4 rows, "a quarter". **S0**: 0 returns, 4 rows. **T4**: 4 returns, 20 rows: the lowest share with returns, because at 20 rows the high end was clear in v5.37.
- One seed is one stream under all five conditions: of the ten later visits the first 7, 4 or 0 of one random order stay returns, each of the others gets a new level, the same one in every cell. First visits, delta, inputs and noise draws are the same; S4 has the first 4 of T4's 20 rows.
- The share goes with the number of different levels, 5, 8, 11, 15 from S10 to S0; that is not separated. The report has the levels and the archive sizes that the filters really had: a filter that does not recognise a return stores it once more.

Seeds. Test, 4 rows: 48 streams, 40000-40047; 20 rows: the first 24 of them. For the choice of the rival: 12 streams, 40200-40211. Development: 40900-40949. The search of 2026-12-29 found no use of 40000-40399 and 40900-40949; the launch repeats it.

## Arms
v5.36's filter, its constants unchanged; they were set on the first family. Each prior with both noise laws, `rule` and `learned`:
- `reset`: a new regime comes from U, uniform on the box. `mix`: 1/4 U, 1/2 over the stored regimes, 1/4 T, one broad law fitted to all stored regimes.
- `pool`: 0.25 uniform and 0.75 on T. It borrows as much as `mix` and names no regime (v5.32's `pooled` with other masses). The two differ in more than recognition: `mix` puts less mass on new levels (1/2 against 1), the shape of the prior differs, and so does what is stored later.

Named in advance, each with every verdict: `mix rule`, the main method, and `mix learned`, on which the owner has not decided.
**One numerical change, in all six arms.** The filter's places for a new regime came from products of one-dimensional conditionals. With interacting parameters that proposal wastes nearly all its points: on one development stream each, median effective share 0.01 at 4 rows and 0.03 at 20, against 0.09 and 0.35 on the first family. v5.24's other proposal, Student t about the least-squares fits, has 0.05 and 0.36 (by batch mostly 0.01 to 0.06, and 0.13 to 0.4) and takes its place, with fits from 256 places (512, as in v5.24, gave the same at twice the time). The weights divide by the proposal's density, so the target is the same. It was picked by these numbers and the scatter of a batch's evidence, before any error of theta was read. Its draws outside the box have weight zero; they are moved to the middle of the box, because the simulator overflows far outside and one nan would spoil a run. No other number changes.
2 ordinary runs and 1 large one (16,384 stay particles; BRPC 65,536) of each arm; the squared errors of the ordinary runs are averaged. Large runs barely enlarge the tries for a new regime (late in a stream 14,336 against 12,800), so W tests those less than the rest.

**The rival** is v5.37's: the paper's code, 33 configurations of detector, hazard, sigma and particles, four readings, chosen in two rounds (the 3 best configurations per score get a second repetition), once for RET and once for ALL. **New: its motion scale, 0.08 in the paper's runner, is also tried at 0.04 and 0.16,** because our proposal was fitted to this simulator and its random walk was not: the best configuration of round one for each score enters round two at both, with both repetitions. It is set from outside; calib/ is untouched. The report names every chosen setting that lies at an end of its list, and every claim is one against this tuned implementation.
A numerical breakdown (v5.37's list, and gpytorch's NotPSDError and NanError) puts a configuration out of the choice; on a test stream theta stays at its last valid value. Any other error of the paper's code stops the job and the launcher: nothing is scored until it is understood.
**Chosen per cell, not once for all shares:** this is v5.37's rule and the stronger rival, because one choice for all could handicap it at some share. BRPC thus gets a setting for the share and our filter does not. In v5.37 the hazard chosen for ALL at 4 rows was 0.10 with returns and 0.20 without, against what one would expect, so part of such a difference is chance; where the configuration changes, the curve may have a step.
Both sides know the simulator, the box and the noise sd; neither knows a change, a level, a return or the residual variance. Computing effort is not equal; the report has the seconds.

## Scores
RMSE of theta per stream. **ALL, all batches, is primary.** Beside it RET, the first two batches of returns; LATE, their other eight; FIRST, the first two of new regimes, without the opening one. For reference the middle of the box.

## Readings, fixed now
Ratios paired by stream, geometric mean, 95 % interval (Student t on logarithms). BETTER: below 1; WORSE: above; else UNDECIDED. W: the large runs must give the same word, else WITHHELD, which says nothing.
Limits: 0.85 (by at least 15 %), 1.10 (loss above 10 % excluded), 0.95 (gain above 5 % excluded), each by both kinds of runs.
- **Q1, Q2 and Q3 are claims on ALL in the order S10, S7, S4, S0,** ending at the first that is not BETTER: arm / BRPC; arm / `reset`; arm / `pool`; each with its own noise law. Outcomes: AT EVERY SHARE ASKED; DOWN TO a share, the lowest one tested where it holds; NO MINIMUM SHARE ESTABLISHED, when it fails at 10/14 already, which does not say that there is none. The words below the end are shown and are no claim. **No threshold is interpolated.** `reset` / BRPC gets the same claim, to tell the filter from the borrowing.
- **Q2, cost at 0:** arm / `reset` in S0, word and 10 % limit.
- **Q3, share by share (nominal):** `mix` BEATS `pool`; `pool` BEATS `mix`; `pool` IS AS GOOD (undecided, and a gain above 5 % excluded); UNDECIDED; WITHHELD. None of them is a word about recognition or, at 0, about returns. `pool` against `reset` and BRPC beside it.
- **Q4,** arm / BRPC in S10: THE LEAD IS THERE (ALL BETTER); REVERSED (ALL WORSE, whatever RET says); GAIN AT RETURNS SHOWN, ALL BATCHES UNRESOLVED (RET BETTER, ALL withheld or undecided); NO LEAD SHOWN. v5.37's numbers stand beside it, without a test between the families; for `mix rule` it had only the lead on RET. This family differs from v5.37's in three things: interacting parameters, the form of the simulator's error, our proposal. NO LEAD could not be put down to one of them.
- **Trend (nominal):** the ratio in S10 divided by that in S0, paired: "the ratio is lower / higher at 10/14 than at 0". Nothing about the order in between. **T4 (nominal):** the three ratios on ALL.
- **HARM, as loud as the gain:** each named arm against BRPC, `reset` and `pool`, `mix learned` against `mix rule` too, in every cell and score: 54 and 72 places. The withheld ones are counted and named.
- Without a word: the error by coordinate of theta, the noise, the changes, the seconds of our arms and of BRPC's settings for RET and for ALL.
- The report names the places where BRPC is not better than the middle of the box: a win there says little.

The 5 % holds for each sequence of claims, per arm and question, not jointly; everything else is nominal. The cells share seeds: the points of a curve are not independent.
**What would go against us:** Q4 not THE LEAD IS THERE; Q1 or Q2 ending high; `pool` as good as `mix`; a cost above 10 % at 0; harm anywhere.

## Power
SDs of the logarithm of a ratio per stream on ALL in v5.37 at 4 rows: against BRPC 0.11 (`mix rule`) and 0.14 (`mix learned`) with returns, 0.06 without; against `reset` 0.08 and 0.13, 0.03 and 0.04 without. True ratio that is BETTER with probability 0.8, one comparison; the large runs have to agree, so the real chances are a little lower:
| streams | SD 0.06 | 0.08 | 0.11 | 0.14 |
|---|---|---|---|---|
| 24 | 0.965 | 0.953 | 0.936 | 0.920 |
| **48** | 0.976 | 0.968 | 0.956 | 0.944 |
| 60 | 0.978 | 0.971 | 0.960 | 0.950 |

48 because `mix rule` / BRPC was 0.96 in v5.37, WITHHELD on 24 streams: 24 would find it with probability 0.43, 48 with 0.73. A later claim of a sequence also needs all those before it. **On the second family the SDs against BRPC look larger:** 0.02 to 0.28 on three development streams. With 0.20 the ratio found with probability 0.8 is 0.92, with 0.25 it is 0.90; **a true 0.95 is found with probability 0.41, and 0.8 would need about 122 streams**, which do not fit into 9 h. If a claim fails at 10/14, no minimum share was established; that is not a proof that none exists. The power of Q3 is unknown: no earlier study compared `mix` with this `pool`. At 20 rows (24 streams; SD 0.29 and 0.34 in v5.37) only ratios below about 0.84 and 0.82 are found.

## Development (NOT EVIDENCE)
The whole pipeline through the launcher, 3 test streams a cell (40900-40902), rival chosen on 2 (40948, 40949). RMSE on ALL, ordinary runs, means:
| cell | `reset rule` | `mix rule` | `pool rule` | `reset learned` | `mix learned` | `pool learned` | BRPC as chosen |
|---|---|---|---|---|---|---|---|
| S10 | .324 | .266 | .297 | .251 | .186 | .219 | .291 |
| S7 | .335 | .297 | .313 | .262 | .224 | .241 | .306 |
| S4 | .338 | .306 | .318 | .276 | .254 | .265 | .323 |
| S0 | .353 | .333 | .335 | .282 | .284 | .272 | .299 |
| T4 | .076 | .071 | .076 | .072 | .065 | .072 | .105 |

- Three streams decide nothing: for either named arm Q1 ended at the first share. On ALL `mix rule` / BRPC was 0.91, 0.97, 0.95, 1.11 from S10 to S0, `mix learned` / BRPC 0.63, 0.73, 0.79, 0.95. If the first is near the truth, the main method will not get its claim on 48 streams.
- At 4 rows the rule's variance is a third of the true one, and `rule` arms record 23 to 28 changes for 14; `learned` arms 15 to 16. The archives of the `rule` arms end with 14 to 16 regimes at every share, `mix learned` with 6.5, 9, 12, 14 from S10 to S0: under the rule returns are hardly recognised as such.
- The other motion scales were chosen in 5 of 9 places, for gains of at most 2 % on the choice streams.
- **Changed after code had run on development streams, before any error of theta was read:** the proposal and its 256 starts (Arms). A first launch with 512 starts was stopped for its time; its seconds and BRPC's chosen configurations were seen, its errors not. **After development errors had been read, and after a review:** the draws outside the box are moved (our six arms have the same numbers to the last bit on the 6 development test streams compared (S10 and S7)), BRPC got the motion scales, more of its errors count as breakdowns, one outcome of Q4 and several words were renamed, tables were added. The table above is of the launch after that. Our filter's numbers, the cells, seeds and limits stayed.

## What may not be said
No threshold between the shares. Nothing about real plants, drift, approximate returns, other numbers of changes, rows or parameters, or the forecast of the response. Two families are not all. Not "history beats BRPC" from Q1 alone. Not that BRPC could not do better with settings outside the list. "Not shown" and WITHHELD are not "no difference".

## Run
60 choice jobs, 1 shortlist, 60 second repetitions, 1 selection, 216 test jobs, the report. Measured with six processes, seconds: a choice stream in all five cells 1,859 in round one and 593 in round two (396 without the motion scales: 0.7 processor hours in all); a test stream 593 to 740 in a cell. So **47.6 processor hours, 7.9 h on six workers.** Not included, for the owner to decide before the launch: 12 more streams in S10 and S7 (40048-40059) would take 4.5 processor hours more, 8.7 h in all, and find a true 0.95 at SD 0.20 with probability 0.50 instead of 0.41.
Launcher figs/recall/logs/s40_v540_run.sh; checks tools/recall_share/test_v540.py; planted faults faults_v540.py. Manifest, key, resuming and refusal of changed code as in v5.37.
