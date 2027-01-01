# v5.51 specification: a supplement to POP's forecasts

Status: 2027-01-01 (Chicago). Design and code, not launched, no study stream built.
In v5.47 BRPC forecast better than POP in one cell, Enear, by 9 % in CRPS. A diagnosis on development streams of v5.47 found that this lead goes with BRPC's discrepancy: without it BRPC is no better there. In Enear the simulator's error is nearly the same for all products, so it can be learned from past residuals. Here POP gets the simplest such term, outside the filter.
**Nothing here is about theta.** The filter does not see the supplement: theta, labels and evidence are POP's, by construction. **No novelty is claimed**: it is a linear regression of residuals, a discrepancy term kept out of the calibration.
Code: tools/recall_supplement/. Results: figs/recall/s51/.

## The supplement, fixed now
- **Residual** of a row of batch s: r = y - f(x, theta_s), theta_s POP's posterior mean of theta after batch s. It is never changed later.
- **Features.** Queue: 1, z, z^2 for each of the four outputs, z the arrival rate on [-1, 1]; 12 in all. A and B: 1, and z, z^2 of each of the eight inputs; 17 in all. No products of inputs.
- **Ridge.** r = features w + e, e ~ N(0, v), w ~ N(0, a v I). One penalty for all weights, the constants too. **All past rows of all regimes count alike**: no labels, no forgetting.
- **Penalty.** a is 0 or one of 16 values: 0 and 16 values from 0.001 to 30, evenly spaced on the log scale. Before every batch the one with the largest marginal likelihood of the past rows is taken. v is integrated out under an inverse gamma law worth 2 rows of the variance floor 0.04. That is the noise variance of A and B; for the queue it is only the least variance that its filters assume, its noise is not known. With a = 0 nothing is added.
- **First batches.** There is none before 4 batches have been seen; until then the forecast is POP's. Later the penalty alone holds it back.
- **Use.** Before batch t the ridge's mean at its inputs is added to the mean of every component of POP's mixture, with no regard to which regime the component stands for. Variances and weights stay.

**Narrowing, a second form without a claim.** The rule is fixed here, from what was added before, not from coverage: every component's variance is multiplied by (0.08 + sum (r - m)^2) / (0.08 + sum r^2), at most 1, over the past rows that had a supplement m. It never goes below the floor. It is reported beside the main form and decides nothing.

This differs in details from the diagnosis's ridge, which chose the penalty every fourth batch, had no a = 0 and began at the second batch. Its narrowing used residuals of the fit itself and lost coverage; that one is dropped.

## Cells
v5.47's seven, built by its code with new seeds.
- v5.45's queue: 16 regimes x 8 batches x 4 rows. `Dret`, `Eret`: four products four times each. `Dnew`, `Enew`: 16 products once each. `Enear`: four products close together, four times each.
- v5.46's builder: 15 regimes x 8 batches x 4 rows. `Ac10`, `Bc10`: five products, ten returns.

**New: products that share no error**, the case where pooling residuals over products could do harm.
- `Eown`: Eret's products, order, inputs and noise. For every product the network's error about f is taken out of the responses and another function is put in. It is drawn for that product alone, a random combination of the supplement's own 12 features, made orthogonal to the simulator's tangent at theta and scaled to about the same mean square (3 to 6 % larger in two development streams). Products have about nothing of it in common. It is drawn again until the projection, found by a search from many starts, moves by less than 0.02 in every coordinate. So theta stays the target. Responses are then no longer those of a network. The residual variance that the oracle is told is computed again, with the error that was put in.
- `Bown`: Bc10's builder, with a process (v5.40's) drawn anew for every product from the same law. In B the error does depend on theta already, but products share the process. The error's size varies from draw to draw: it is Bc10's on average, not in every stream.

A supplement could learn something in both: with four or five products that return, the mean of their errors is not zero.

Test: 20 streams a cell, 40 in Enear: 56100-56139 for Enear, 56000-56019 for D, 56100-56119 for E, 56200-56219 for A, 56300-56319 for B. Development: 56900-56949. Nothing is tuned.

## The arms
2 runs a cell, 1 in Enear, as in v5.47.
- `POP`: v5.47's code, the learned residual variance, forecasts from 2 x 4000 components.
- `POP + mean`: the supplement. The same run, the same components and random numbers.
- `POP + mean, narrowed`: the second form, no claim.
- `BRPC`, with the configuration and the form of forecast that v5.47 chose for the cell (figs/recall/s47/pick.json). Left out in Eown and Bown, where none was chosen.
- `oracle`, told theta's projection and the residual variance: a reference, no bound.

## Readings, fixed now
CRPS over every batch but the first. Ratio paired by stream, geometric mean, 95 % interval (t on logarithms), families with the same weight, not adjusted for the number of comparisons. Each claim stands for itself.
(1) **Enear**: `POP + mean` / BRPC with v5.47's configuration, upper end at most 1.03. That configuration (hazard 0.01, motion 0.02) stood at the edge of what v5.47 tried around it: its next lower hazard and its next lower motion were not run. So the claim is not about the best BRPC there could be.
(2) **The standard queue schedules**: `POP + mean` / POP, interval below 1 on the mean of Dret and Eret, and on the mean of Dnew and Enew.
(3) **No shared error**: `POP + mean` / POP, upper end at most 1.03 in each of Eown and Bown.
A claim about a mean fails too if in one of its cells the whole interval lies above 1.03.

**Kill rule.** If (1) or (3) fails, there is no supplement in the paper. If only (2) fails, the paper may name the supplement, but claims no gain over POP on the standard queue schedules.
Described, no claim: Ac10 and Bc10; every cell against BRPC; the batches by their place in a regime; coverage, width, log density; the narrowing. A line at the head of the report names every cell where `POP + mean` is worse than POP or BRPC.

## Development (NOT EVIDENCE)
The ridge was fixed before these runs and not changed after them. Streams 56900-56904 in Enear, Eown and Bown, 56900 and 56901 elsewhere. CRPS, geometric mean and interval:

| cells | streams | `POP + mean` / `POP` | `POP + mean` / BRPC | `POP` / BRPC |
|---|---|---|---|---|
| Enear | 5 | 0.933 [0.899, 0.967] | 0.988 [0.929, 1.052] | 1.060 [0.966, 1.162] |
| Dret, Eret | 2 | 0.964 [0.949, 0.980] | 0.806 [0.391, 1.660] | 0.835 [0.397, 1.758] |
| Dnew, Enew | 2 | 0.976 [0.949, 1.003] | 0.885 [0.826, 0.948] | 0.907 [0.848, 0.970] |
| Ac10, Bc10 | 2 | 0.958 [0.852, 1.076] | 0.911 [0.818, 1.016] | 0.952 [0.839, 1.079] |
| Eown | 5 | 0.995 [0.984, 1.007] | | |
| Bown | 5 | 0.998 [0.991, 1.005] | | |

- **Claim 1 is the open one.** The five ratios in Enear are 0.98, 1.00, 0.95, 1.07, 0.95. With that spread 20 streams would give an interval of about 2.4 % to each side, 40 give about 1.6 %; so Enear has 40, and the claim needs an estimate near 1.013 or less. The diagnosis had 0.956 [0.909, 1.006] on six streams of v5.47.
- Where products share no error the penalty closes the supplement: the ratio a ends at 0.004 to 0.12, in Enear at 0.24 to 0.49.
- **It can cost in the opening.** In a launch cut to 12 batches, two streams a cell, `POP + mean` / `POP` was 1.058 [0.921, 1.215] in Ac10 and 1.030 [0.704, 1.508] in Bown. Theta is poorly known then, so the residuals also hold its error. The rule was not changed for it.
- Narrowing changes CRPS by 0.3 % at most in every cell, and coverage by 0.6 points at most.
- Coverage of the 90 % interval in Enear: 0.934 for POP, 0.947 with the supplement.
- In Eown the share of the error that products have in common goes from 0.70 to about 0 (stream 56940). The 12 features explain 99 % of a product's error there, 62 % in Bown, 41 % in Bc10.

## What may not be said
Not that the supplement is new. Not that it improves theta. Not that it does no harm in general: two cells without a shared error were tried, errors of about one size, four or five products that return. Not that POP with it is better than BRPC in general; claim 1 excludes a loss above 3 % against one configuration, no more. Not that a claim not shown is false. The idea came from Enear itself: this study confirms it there on new streams of the same kind, not on another problem.

## Run
100 jobs of levels, 200 test jobs, the report. About 1.75 h on six workers, from the times of the development jobs, 2.25 h at most.
Launcher figs/recall/logs/s51_v551_run.sh; checks tools/recall_supplement/test_v551.py. Needs a C compiler (`cc`).
