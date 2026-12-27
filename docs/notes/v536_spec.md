# v5.36 specification: does learning the residual variance online repair the filter at few rows?

Status: 2026-12-27 (Chicago). Design and code, reviewed once by two reviewers, their changes are in; not launched, no study stream built. First of at most two rounds.
Code: tools/recall_noise/, results figs/recall/s36/. calib/ and the other packages are imported, not changed.

## Question
The filter uses s_t^2 = max(0.04, least SSE of the batch / rows). In v5.35, telling it the residual variance at 4 rows lowered the RMSE of `theta` over all batches from 0.486 to 0.353, and recorded changes from 39.5 to 17.6 with 14 true (a lead, no word there).
**Can an estimate made online, without being told, recover a good part of that at 4 rows, without harm at 20, for the priors `theta`, `mix` and `reset` alike?** Drift is out of scope: every regime here is constant.

## The noise laws
- `rule`: as now. The batch sets its own s_t^2 by its own best fit, so the same rows are used twice, and that fit takes up part of the noise.
- `learned`: the candidate, below.
- `running`: the one simpler rival, below.
- `told`: the true mean square of y - f(x, theta) in the present regime, noise and simulator's error together. A reference, not attainable, and no optimum. **It is not v5.35's benchmark:** there one number, the mean over the stream, was told; here each level has its own. The two differ, this one knows more, and Q3's share is a share of its gain. The old one is not run.

All of them run in the same particle filter with the priors `reset`, `theta` (1/2 uniform, 1/2 stored) and `mix` (1/4 uniform, 1/4 pooled, 1/2 stored). `rule` and `told` give v5.35's numbers to 1e-13 (checked).

### `learned`: derivation
Rows of a regime: y_i = f(x_i, theta) + r_i, r_i ~ N(0, s^2), s^2 ~ IG(a, b) cut to s^2 >= f0, that is, precision 1/s^2 ~ Gamma(a, rate b) cut to at most 1 / f0. f0 = 0.04 is the known noise variance, the floor that `rule` and `running` have too.
1. **Batch density.** Let Z(a, b) = Gamma(a) P(a, b / f0) / b^a, with P the regularised lower incomplete gamma function. For a particle with theta and (a, b), a batch of n rows with SSE S has
   p = Z(a + n/2, b + S/2) / Z(a, b) x (2 pi)^(-n/2), and afterwards a + n/2, b + S/2.
   Without the floor P = 1 and this is a Student t with 2a degrees of freedom. All constants stay: a and b differ between particles, so they no longer cancel.
2. **Shared or per regime?** Both are wrong at an end. One variance for the stream becomes surer with every row, with relative sd sqrt(2 / rows), below 0.1 after 200 rows, while the residual variance differs between regimes, because the simulator's error depends on theta (relative sd between the levels of a development stream 0.06 to 0.16) and because
   a plant may be noisier in one state than in another. A variance of its own for every regime starts from nothing each time, and 4 rows with 5 parameters say nothing about it. So: **each regime has its own variance, near that of the regime before it.**
3. **What a change does.** (a, b) becomes (phi a, phi b), phi = min(1, KEEP / a), KEEP = 5, worth 10 rows: b / a stays and the certainty shrinks; without the floor a new regime's variance then lies within about a factor of 2.5 of the old one's. Without the floor this is the exact result of precision x B / phi, B ~ Beta(phi a, (1 - phi) a).
   With it, the cut law with (phi a, phi b) IS the model of the new regime's variance given the past, and near the floor its mean does move, upwards: from (105, 4.2) to (5, 0.2) it goes from 0.0434 to 0.0657. "The centre stays" is an intuition for variances well above the floor. phi = 1 for good would be the shared variance, KEEP near 0 a variance per regime. KEEP was set from this arithmetic before any run and not tuned.
4. **Start.** a = 1, b = a x 0.04, worth 2 rows, with a long tail upwards.
5. **In the particle.** (a, b) at birth and S since birth. A new particle draws an ancestor from the weights BEFORE the batch and takes (phi a, phi b) from it; theta comes from the prior law, independent of it. The Metropolis step targets J_b(theta) x (the density of all rows since birth, given (a, b) at birth).
   The guided proposals need one number for s^2 and get a plug-in; the weights correct for it exactly.
6. **Degrees of freedom.** Nothing is corrected. theta is integrated over the particles, not set to its best fit, so rows used up by theta give no certainty about s^2.
7. **The change decision.** "Go on" and "new regime" are both proper densities of the batch, given only the batches before it, with theta and s^2 integrated out. Their ratio is a Bayes factor, so births are calibrated if the model holds. The rule breaks this: its s_t^2 comes from the batch it judges.

**The floor was not in the first version.** It came in after one old redraw of the plant (1080, development) had been seen: the emulator's residuals there lie below the plant's floor of 0.10^2 (standardised), `learned` without a floor followed them down and got worse than `rule` (over all batches 0.460 against 0.365 min, prior `theta`, geometric mean of two ensembles of E; recorded changes 30.5 against 23).
The other two laws know the floor, so `learned` must too. On synthetic streams the effect was looked at on one development stream alone (36901), RMSE on ALL with / without the floor: R4 `reset` .572 / .560, `theta` .414 / .435; C4 `reset` .319 / .318, `theta` .262 / .273. One stream shows no direction. Nothing else was changed after a run.

**Checked against brute force.** One parameter, 6 batches of 4 rows with a true change, all 32 sequences of births, theta and b on grids: log evidence, E theta and P(birth) of the filter agree in every batch, within the Monte Carlo error of 30 runs (sd of one run's log evidence 0.006 to 0.024); so do evidence and theta over nine batches of one regime, where the Metropolis steps work. The batch density agrees with quadrature over the precision to 1e-7.
**Calibration.** 600 streams of 20 batches of 4 rows, one parameter, drawn from the model of steps 1 to 5: true births 1,109. Sum of P(birth): `learned` 1,143, `told` 1,119, `running` 1,369, `rule` 1,724. Where P(birth) was above 0.9 (mean 0.98 to 0.99) a birth was true in 0.99, 0.99, 0.87 and 0.70 of the cases. The 90 % interval of `learned` had the variance in 90 % of the batches. This is the world in which `learned` is right by construction; the cells below are not.

### The simulator's error inside the residual
r_i = noise + delta(x_i, theta) is not independent noise: delta is one fixed function in a regime. What that does depends on the inputs.
- **Inputs drawn independently, as here:** given the function, the r_i are independent draws from one law. s^2 then goes to noise variance + mean delta^2, the number that the likelihood needs, and not to 0.04. Its width can be right only if the r_i have about the fourth moment of a normal law. On development streams the kurtosis is 2.84 to 3.02 and the variance of the mean square of 40 rows 0.93
  times that of a normal law. That is no sign against the width, and it shows no calibration: the coverage in the results decides.
- **Inputs that repeat or cluster** (a plant that stays at one setting): rows share delta, the effective number of rows is smaller, with correlation c inside groups of m the variance of the mean square is about 1 + (m - 1) c^2 times larger, and `learned` is then too sure. Nothing here corrects that; no synthetic cell tests it. KEEP limits what is carried over a change, not the certainty inside a regime.
- **Between regimes** delta changes with theta: step 3 is for that.
- theta takes up a part of delta that looks like the tangent. In these streams delta is orthogonal to the tangent, so this part is small; elsewhere it is an error of theta that no variance repairs.
The report counts how often the 90 % interval has the true value.

### `running`
s_t^2 = max(0.04, (2 x 0.04 + sum over the batches before t of E_s) / (2 + rows before t)), E_s = mean over the particles after batch s of SSE_s. One number for the stream, a plug-in without uncertainty, never from the batch itself. The intuition: E_s is about least SSE + s^2 x (degrees of freedom that theta used), so the particles' scatter pays for them, and a
batch that says nothing about the variance returns the present value. This holds for a flat prior of theta; with a concentrated one (a stored regime) it fails. No reading uses it. It starts at 0.04 and rises slowly where few rows meet many parameters; it cannot follow a variance that differs between regimes.

## Cells
v5.31's simulator and error function as in v5.35: 5 levels x 3 visits x 10 batches, noise sd 0.2, exact returns, thetas that pass v5.33's two screens.
- **R4**: 5 parameters, 4 rows a batch.
- **V4**: R4's streams with noise sd 0.6 in 2 of the 5 levels: the residual variance differs about fourfold between regimes and comes back with its level. Made so that one shared variance can fail.
- **C4**: 1 parameter, 4 rows; streams of their own.
- **R20**: 5 parameters, 20 rows: R4's streams with the rest of their rows.

Not included for time: 10 rows a batch.
Seeds. With five parameters: 24 streams, 36000-36023, the same in R4, V4 and R20; one parameter: 24 streams, 36200-36223. Development: 36900-36949.
**Exploratory, no word: the old plant rows**, 288 batches of 4 rows, one parameter, as in v5.32 (`reset`, `ours`, `both` there are `reset`, `theta`, `mix` here). The plant: 4 redraws, 4800-4803, under the older single emulator A and one of v5.32's five ensembles (E 52100), one run an arm, no `told`. The 1,200 rows are old data.
The search of 2026-12-27 found no use of 36000-36299, 36900-36949 and redraws 4800-4839; the launch repeats it.

## Runs
2 ordinary runs and 2 large ones (16,384 stay particles in place of 4,096) of each arm, squared errors averaged; the large ones only in R4 and R20, for `rule`, `learned` and `running`. Tries for a new regime as in v5.35, the same for all arms. Both noise laws thus have the same evidence. Every sentence about V4, C4 or `told` rests on ordinary runs alone and says so.

## Scores
Theta RMSE per stream: ALL; RET, the first two batches of returns; LATE, their other eight; FIRST, the first two of new regimes without the opening one. Beside them, no word: recorded changes, P(birth) at and away from true changes, s^2 over the truth, how often `learned`'s 90 % interval has the truth.

## Readings, fixed now
Ratios paired by stream, geometric mean, 95 % interval (Student t on logarithms). BETTER: it lies below 1; WORSE: above. `learned` and `running` are asked the same questions with the same evidence, each by itself. **A cell is claimed only if all three priors show it**, and cells are asked in a fixed order until one fails, so nothing is adjusted for priors or cells.
W: where both arms have large runs these must give the same word, else WITHHELD, which says nothing in either direction. Q2 is no such word: it asks both kinds of runs for a bound.
- **Q1, gain at 4 rows:** against `rule` on ALL, in the order R4, V4, C4.
- **Q2, is a loss above 10 % excluded at 20 rows:** against `rule` on ALL in R20: yes if the upper 95 % end is <= 1.10 for each of the three priors, in the ordinary AND in the large runs. Only this bound counts: ordinary [0.81, 0.99] and large [0.95, 1.04] pass, though their words differ.
  Whether a prior is BETTER or WORSE there is reported beside it, and a prior that is WORSE although within the bound is named.
- **Q3, share of the told gain, R4, ALL:** more than half, on logarithms: RMSE below sqrt(rule x told) for all three priors. Asked only if `told` itself is BETTER for all three. `told` is the stronger benchmark described above, so this share is not comparable with v5.35's numbers. The shares are in a table.
- **Q4, does borrowing still help once the noise is right:** under `learned` and under `running`, `theta` / `reset` and `mix` / `reset` on RET, in the order R20, R4, C4, V4. The same ratios under `rule` and `told` are shown without a word.
- **HARM, as loud as the gain:** every cell, prior and score against `rule`, and `theta` and `mix` against `reset` under the same noise law. 80 plain intervals for each noise law, unadjusted on purpose. With no difference anywhere about 2 are expected by chance; that is an expected count, no ceiling (fewer where large runs must agree). The word lists every place.
- **Q5:** `learned` / `running` on ALL, each prior in each cell. It carries no simultaneous guarantee over the 12 comparisons.
- **Fixed rule for a recommendation:** a law is eligible if Q1 holds in R4 and Q2's bound holds; the same for both laws. If one is eligible, that one. If both are, `learned` against `running` decides, by Q5's words:
  `learned` if it is BETTER for all three priors in R4 or in V4 and WORSE for no single prior in any cell; if it is BETTER in that sense but WORSE for some prior somewhere, the results conflict: NONE, and both are listed; otherwise `running`, which is simpler.
  A shown loss within 10 % at 20 rows is no veto, but the recommendation names it, and it gives the number of HARM places of the recommended law. **Whether it enters the main method is the owner's decision.**

**What would go against us:** no claim in R4 for one of the priors; a loss at 20 rows that is not excluded; harm at returns or first visits (a filter less sure of a batch leaves an old regime later: with 1 parameter this is the likely place); borrowing that no longer helps; `running` as good as `learned`, which would make the derivation above unnecessary.

## Power
SD of the logarithm of a ratio per stream. From v5.35's `told` against `rule` at 4 rows, ALL: 0.08 (`reset`), 0.15 (`theta`, `mix`); at 20 rows only from six development streams: 0.2 to 0.28. With 24 streams, for ONE prior; all three together have less, at least 1 minus the sum of their misses:
| SD | half width | BETTER at a true 0.95; 0.9; 0.85; 0.8 | HARM at a true 1.05; 1.1; 1.2 | loss above 10 % excluded at a true 0.9; 0.95; 1 |
|---|---|---|---|---|
| 0.10 | 1.04 | 0.67; 1.00; 1.00; 1.00 | 0.63; 0.99; 1.00 | 1.00; 1.00; 0.99 |
| 0.15 | 1.07 | 0.36; 0.91; 1.00; 1.00 | 0.33; 0.85; 1.00 | 1.00; 1.00; 0.85 |
| 0.21 | 1.09 | 0.21; 0.65; 0.95; 1.00 | 0.19; 0.57; 0.98 | 0.99; 0.91; 0.57 |
| 0.28 | 1.13 | 0.14; 0.42; 0.78; 0.96 | 0.13; 0.36; 0.86 | 0.92; 0.69; 0.36 |

Q1's power depends on the size of the effect and on all three priors showing it together, with the large runs agreeing in R4: high if the true ratios are 0.85 or less, not if one of them is near 0.95. **Q2 is not if the true ratio is 1:** "not excluded" would then be the likely answer and no sign of harm.

## Development (NOT EVIDENCE; nothing was tuned on it, with ONE exception: the floor of `learned`, added after old plant redraw 1080 had been seen)
Stream 36900 through the launcher, filter as frozen, RMSE on ALL, ordinary runs, `reset`, `theta`, `mix`; in brackets the recorded changes with `theta`, 14 true:
| cell | `rule` | `learned` | `running` | `told` |
|---|---|---|---|---|
| R4 | .502 .472 .454 (30.5) | .474 .391 .391 (18.0) | .465 .401 .389 (24.0) | .445 .358 .355 (17.5) |
| V4 | .614 .574 .567 (58.0) | .546 .468 .459 (23.0) | .547 .490 .486 (47.5) | .500 .427 .413 (17.5) |
| C4 | .260 .285 .291 (27.0) | .205 .181 .182 (14.0) | .194 .170 .173 (14.0) | .186 .154 .155 (14.0) |
| R20 | .169 .120 .120 (19.5) | .133 .085 .086 (14.5) | .126 .083 .078 (15.0) | .130 .087 .088 (15.0) |

FIRST gets worse in some cells: C4 `theta` .501 with `rule`, .611 with `learned`; R20 .178 and .213, and `told` does the same at 20 rows (.211). In V4 the 90 % interval of `learned` had the truth in 52 % of the first two batches of a regime and in 71 % later: it is too sure where the variance jumps fourfold.
Six streams (36900-36905, one run an arm, before the floor came in) gave `running` / `learned` between 0.94 and 1.07 on ALL in R4, C4 and R20, so UNDECIDED or `running` in Q5 would be no surprise.
Old plant redraw 1080, ALL, `theta`, minutes: A .660 `rule`, .673 `learned`, .672 `running`; E 52100 .526, .526, .530: nothing gained there. The rule's s_t^2 sits at its floor in most batches of that replay, so there is little to repair.

## What may not be said
Nothing about drift, other numbers of rows, approximate returns, rows whose errors depend on each other, or a real plant. Not "no harm" for "harm not shown" or for an excluded 10 % loss. Not that `told` is a bound. Not that the variance is calibrated outside these cells. Not that `running` equals `learned` where Q5 is UNDECIDED. The plant rows support no claim, and they cannot test the floor of `learned`: it was added after redraw 1080 of these same 1,200 rows had been seen. Their ratios are given without intervals, because redraws of the same rows are not independent.

## Run
104 jobs: 4 cells x 24 streams, then 4 redraws x 2 emulators. Measured with six processes, seconds a job: R4 1,400 and R20 1,540 (mean of three development streams, with all large runs), V4 560 and C4 360 (one stream), 2,250 s for one redraw under both emulators, so **28 processor hours, 4.7 h on six workers**.
Launcher figs/recall/logs/s36_v536_run.sh; checks tools/recall_noise/test_v536.py; planted faults faults_v536.py. Manifest, key, resuming and refusal of changed code as in v5.35.
If the time must fall: the plant rows. Never: a cell, a prior, a noise law, or the large runs, which Q1 and Q2 need.
