# v5.47 specification: who forecasts the response of the next batch better?

Status: 2026-12-31 (Chicago). Design and code, reviewed twice and changed, not launched, no study stream built.
No report so far says who forecasts the response better. This one asks it, one batch ahead.
Code: tools/recall_forecast/; the finished filters and the paper's code are run as they are, and only read before each batch. Results figs/recall/s47/.

## A warning, written before the study
**BRPC learns the simulator's error as a function of the input; our filters put it into the residual variance.** Late in a visit, when theta is settled, BRPC may well forecast better. That would be a true and important result, and the report shows those batches apart.

## The forecast
Before batch t is seen, each arm gives a law for the response of each of its 4 inputs, from batches 1 to t - 1 and the inputs alone. The opening batch is not scored. **Rows are forecast one by one**: the dependence between the rows of a batch is not scored.
- **POP, SW**: every history stays, returns or begins a label by its own chances; then f at a theta of that label, plus noise with a variance drawn from the label's law. A new label has the prior of new labels.
- **`mix learned`**: the present regime with chance 1 - h, theta moved by its walk; a new one from the jump law with chance h.
- **BRPC**: the predictive law of the paper's code: f at its particles plus the mean of its discrepancy process, with that process's variance plus sigma squared, over its experts. **Its youngest expert has already seen the batch before, so before batch t BRPC has no mass on a regime that begins now.** Three forms, chosen with the configuration by CRPS, cell by cell: `mixture`, that law; `normal`, the mean and variance that the code reports; `change`, **our addition**: with the configuration's hazard a new expert as the code starts one, theta from the prior, the mixture with the rest.
- **Oracle**, a reference line: told the projection of theta and the residual variance there; a normal law. It is no bound: who learns the simulator's error can beat it.

So our filters' forecasts hold the chance of a change before the batch, BRPC's only in the form `change`. This matters in FIRST, for the log density most of all.
Each law is drawn twice, independently, each time with 2000 draws of known labels, 1000 of each law of a new one, 500 of each stored cloud of `mix learned`; for BRPC 2000, and 1000 of a new expert. BRPC's log density and mean come from all its particles. Eight times as many draws change our filters' mean log density by at most 0.005 nats in any group of batches and by 0.001 on ALL (Dret, Ac10).

## Cells
- v5.45's queue: 16 regimes x 8 batches x 4 rows. Dret, Eret: four products, four times each. Dnew, Enew: 16 products. Enear: four products close together. Dnear is left out for the time.
- v5.46's Ac10, Bc10: 15 regimes x 8 batches x 4 rows, products alike, 10 of 14 changes are returns.

Test: 20 streams a cell, 50000-50019, 50100-50119, 50200-50219, 50300-50319 for D, E, A, B. For BRPC's choice: 5 streams a cell, 50050-50054, 50150-50154, 50250-50254, 50350-50354. Development: 50900-50949. The launch looks for earlier uses.
Every arm has 2 runs, 1 in Enear, where a run takes longest and no claim is made; their scores are averaged. BRPC is tuned in every cell **for the forecast**, by the CRPS on ALL: 12 configurations, then 2 rounds of v5.45's walk, at most 4 rounds.

## Scores
CRPS, from two independent sets of draws, so without the bias of pairs within one set; RMSE of the mean; coverage and width of the central 90 % interval; log density. Means over rows, batches and runs of a stream.
ALL; FIRST, the first batch of a regime, before which no data tell of the change; NEXT, its second and third; LATE, the other five.

## Readings, fixed now
Ratios of CRPS on ALL, paired by stream, geometric mean, 95 % interval (t on logarithms), D and E with the same weight; not adjusted for the number of comparisons.
**Claims, in this order; the first that fails ends them.**
(1) Dret, Eret: POP forecasts better than BRPC: interval of POP / BRPC below 1.
(2) Dnew, Enew: a loss above 3 % is excluded: upper end of POP / SW at most 1.03.
(3) Dnew, Enew: POP forecasts better than BRPC: interval below 1.
Each fails too if a cell's whole interval lies above 1.03.
**Kill rule:** unless claims 1 and 2 both hold, the paper claims no better forecasts. If they hold, it may say: POP forecasts better than BRPC where products return, and a loss above 3 % against SW is excluded where all are new.
The first lines of the report: claims, kill rule, harm (every cell and group of batches where an interval of POP over another arm lies above 1). Without a claim: Enear, Ac10, Bc10, the other scores, the groups of batches, BRPC's numerical breakdowns, and theta's RMSE in the same runs against the projection and the physical theta; BRPC is tuned for the forecast there.

## Development (NOT EVIDENCE)
5 streams a cell, 50900-50904; BRPC chosen on 2 other streams. Ratios of CRPS; log density: minus the mean, in nats.

| | Dret | Eret | Dnew | Enew | Enear | Ac10 | Bc10 |
|---|---|---|---|---|---|---|---|
| POP / BRPC, ALL | 0.85 | 0.87 | 0.91 | 0.92 | **1.11** | 1.02 | 0.98 |
| FIRST | 0.93 | 0.97 | 0.94 | 0.97 | **1.10** | 1.01 | 0.99 |
| NEXT | 0.56 | 0.74 | 0.80 | 0.85 | **1.13** | 0.96 | 0.99 |
| LATE | 0.97 | 0.90 | 0.94 | 0.94 | **1.10** | 1.05 | 0.98 |
| POP / SW, ALL | 1.00 | 1.00 | 0.95 | 0.97 | 1.00 | 0.99 | 0.97 |
| POP / `mix learned`, ALL | 0.98 | 0.99 | 0.99 | 0.99 | 0.99 | 0.98 | 0.96 |
| log density, FIRST: POP | 2.26 | 1.55 | 2.63 | 1.52 | 0.03 | 0.66 | 1.27 |
| BRPC, `mixture` | 10.28 | 3.07 | 8.51 | 1.87 | -0.05 | 0.67 | 1.40 |
| BRPC, `change` | 2.69 | 1.68 | 2.71 | 1.47 | -0.04 | 0.67 | 1.36 |

Means of claims 1, 2, 3: 0.859 [0.839, 0.878], 0.958 [0.949, 0.967], 0.913 [0.883, 0.945]; if these are the truth each holds with a chance above 0.95 with 20 streams. Rough: 5 streams.
**What we expect, and what it does not say.** POP wins most in NEXT, the second and third batch of a regime. The warning above did not come true late in a visit in Dret to Enew, but BRPC forecasts about 10 % better where products are close together (Enear), in every group of batches. CRPS chose `mixture` for BRPC in every cell. Most of BRPC's large loss of log density in FIRST comes from the missing mass on a new regime: `change` removes it. So that loss must not be called a fault of its theta or its discrepancy.

## What may not be said
Not that a good forecast shows a right theta, or that a better theta is why a forecast is better. Not that BRPC's theta here is its best: it is tuned for the forecast. Not that it holds in a plant: the queue is a simulation. Nothing about a whole batch's joint law.

## Run
100 jobs of levels, 35 a round of the choice, 140 test jobs, the report. About 2.9 h on six workers: levels 0.15, BRPC's choice 1.2, tests 1.55, from development jobs at full length on a busy machine. One run instead of two in Enear saves 0.3 h of it.
Launcher figs/recall/logs/s47_v547_run.sh; checks tools/recall_forecast/test_v547.py. Needs a C compiler (`cc`).
