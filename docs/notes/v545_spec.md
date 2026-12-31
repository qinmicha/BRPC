# v5.45 specification: the first test bed that is not ours, a queueing network and its published approximation

Status: 2026-12-31 (Chicago). Design and code, reviewed once and changed, not launched, no study stream built. From docs/notes/public_simulators.md, 2B and 3B.
Code: tools/recall_queue/. Filters, readings and runner are v5.43's, imported and not changed. Results figs/recall/s45/.

## The test bed, checked at the source
Network: Dai, Nguyen, Reiman, Operations Research 42 (1994), section 3.1: three stations, Poisson arrivals, returning customers. **Truth:** event simulation (queue.c). **f: QNA as in the tables of Dai, Nguyen, Reiman**, in closed form, with the right service variabilities, D (0, 2.25, 2.25) or E (8, 8, 0.25). theta: the three mean service times.
- Our f gives all 20 published totals to five digits and the 12 station times of system D to three decimals. For that it needs a correction, for arrival streams with an SCV above 1, that Whitt's paper of 1983 does not have; we found it from the tables. The error of QNA itself is 3 to 97 %. Our simulation gives the 20 published simulated times within their sampling error.
- **A row** is one run of the network at an arrival rate, uniform on 0.08 to 0.215, and one of four times, drawn at random: a visit to station 1, 2, 3, or the whole time. The network starts empty, 2000 time units pass, then the visits that end within 20000 are averaged. The noise is the runs' own: its sd grows up to 6.5 times from light to heavy load. Runs of 2000 units would hide QNA's error: 3 to 12 % of the residual variance for the published products, here 19 to 51 %. Twice the warm-up moves no mean beyond its sampling error.
- y = log(time) / UNIT.
- **Two truths.** The projection, the least-squares theta of f on the mean of y over the law of x, from 100 runs at each of 16 arrival rates: the main one, as in all studies. The physical theta: what a factory asks for. They lie 0.15 to 0.35 box units (0 to 3) apart in the root mean square, up to 0.48 in a coordinate; no method here can remove that. Ratios against the physical theta are often nearer to 1, but need not be.
- One minimum in each of 216 development products (13 starts). 4 rows alone leave a posterior sd of about 0.03 to 0.16.

## Units, and what every method is told
theta in the box [0, 3], service times from 0.2 to 1.5, 1.13 and 2.28: loads up to 0.98 at the highest rate.
Our filters need a floor for the residual variance and were built for a noise sd of 0.2. **The rule, fixed beforehand:** UNIT makes 0.2 the tenth percentile of a product's residual sd over 80 products of development seed 48901. It gave 0.2653 and 0.5698; rounded to 0.05, UNIT is 0.25 for D and 0.55 for E. Everything else stays as in v5.43, family B; nothing of ours is tuned.
BRPC sees the same y, box and 0.2, and its sigma, hazard and motion are chosen on separate streams of the same cell whose truth is known. So it is told more than ours; in the cells with returns those streams have the very products of the test. **Tuned means tuned within that list.** Its particles may leave the box; there f keeps its value at the nearest point of the box, which on 20 development streams was 1 % better for BRPC than f's tangent. The report gives its mass outside.

## Cells
16 regimes x 8 batches x 4 rows, 15 changes. D and E each:
- **ret:** the four published products, each made four times, order by seed: 12 returns. Three of the four differ in one service time only, so claim 2 also measures the keeping of what did not change.
- **new:** 16 different products, service times uniform on the published ranges, 3 % of the box: no returns. "No returns" here means new products from a narrow range, which can be learned.
- **near:** as ret, four products of which any two 2 posterior sds of one visit apart in the physical theta; between the projections 1.4 to 2.4 in development, reported. No claim.

Test: 20 streams a cell, 48000-48019 for D and 48100-48119 for E. For BRPC's choice: 8 streams a cell, 5 in near, 48200-48207 and 48300-48307. Development: 48900-48949. No earlier use found on 2026-12-31; the launch looks again.

## Arms
**SW** (`hdp shared`), **`reset learned`**, **`mix learned`**, and **`SW pop`**: SW whose new label draws theta from half the uniform law and half one broad law fitted to the thetas of its old labels, the law and the weight that `mix` has for its pooled part. **BRPC** tuned per cell: 12 configurations, then 2 rounds of the walk, at most 4 rounds; v5.43's ladders with hazards and motions 0.0025 and 0.005 below. 2 ordinary runs, and 1 large one in ret and new (not `mix learned`, `SW pop`).

## Readings, fixed now
RMSE of theta on ALL, ratios paired by stream, geometric mean, 95 % interval (t on logarithms), not adjusted for the number of comparisons; BETTER if ordinary and large runs both say so.
**Claims, against the projection, in this order; the first that fails ends them.** (1) SW better than BRPC in Dret and Eret; (2) SW better than `reset learned` in Dret and Eret; (3) SW better than BRPC in Dnew and Enew.
**A reading without a claim:** `SW pop` helps if it is better than SW in Dnew and Enew and worse in no cell. SW is not exchanged for it here.
The first four lines of the report: the claims; the same comparisons against the physical theta; **harm**, every place where SW is WORSE than any arm; `SW pop`.

## Development (NOT EVIDENCE)
One ordinary run a stream, 3 streams in ret, 6 in new, 2 in near. BRPC: the best of 4 configurations, not tuned, so its ratios flatter SW.

| | Dret | Eret | Dnew | Enew | Dnear | Enear |
|---|---|---|---|---|---|---|
| SW / BRPC | 0.72 | 0.59 | 0.81 | 0.82 | | |
| SW / BRPC, physical theta | 0.88 | 0.88 | 0.93 | 0.96 | | |
| SW / `reset learned` | 0.84 | 0.80 | 0.98 | 0.97 | 1.02 | 0.99 |
| SW / `mix learned` | 0.99 | 1.02 | 1.18 | 1.11 | 1.02 | 1.01 |
| `SW pop` / SW | 0.97 | 0.99 | 0.85 | 0.90 | 0.99 | 0.92 |

**So we expect** claims 1 and 2 to hold, claim 3 to be the weak step once BRPC is tuned, **harm: `mix learned` and `SW pop` beat SW without returns**. On v5.43's families, thetas uniform over the box, `SW pop` / SW was 0.98 to 1.01 (4 cells, 5 streams each).

## What may not be said
One network, one approximation; schedule, rates and run length are ours. The ret cells hold for these four products. Not the physical theta, the forecast or real plants. Not that two arms are equal where neither is better.

## Run
56 jobs of levels, 42 a round of the choice, 120 test jobs, the report. About 3.7 h on six workers (limit 4 h): levels 0.2, BRPC's choice 1.0, tests 2.5, from a full-length development launch of one test and two choice streams a cell.
Launcher figs/recall/logs/s45_v545_run.sh; checks tools/recall_queue/test_v545.py. Needs a C compiler (`cc`).
