# v5.46 specification: does a population of thetas, learned on the way, help with new products, and is a loss elsewhere excluded?

Status: 2026-12-31 (Chicago). Design and code, reviewed twice and changed, not launched, no study stream built. From docs/notes/borrow_method6.md.
**Kill rule K1, enforced:** the study's manifest is made only if v5.45's report shows `SW pop` better than SW in both Dnew and Enew, on ALL, against the projection; its hash is recorded.
Code: tools/recall_pop/; the finished filters, readings and runner are imported and not changed. Results figs/recall/s46/.

## The filter POP
SW (`hdp shared`) with one change: a new label is born either from the uniform law, as in SW, or from T, the broad law of `mix`, fitted to the thetas of the labels that own two batches or more. The origin is a flag of the label in every history; the chance of T is learned from the origins so far, Beta(1, 1). Without a population POP is SW to the last bit. On four small cases it gives the exact answer: evidence to 0.007 nats, theta to 0.002.
A T-born label has its own cloud. With weights on SW's, the same model, a stream of family A kept a median of 22 effective points of 1536.
For exact filters the log evidence of POP is at least SW's minus log(1 + labels). For our particles, with clouds of their own, this is a diagnostic, not a guarantee.

## Cells
15 regimes x 8 batches x 4 rows, 14 changes; 0 or 10 returns. Families A and B of v5.43 (5 parameters) and the queue D of v5.45 (3), theta its projection.
- **c**, products alike: normal around a centre drawn by stream, sd 0.05 of the box's side; Ac0, Bc0, Dc0, Ac10, Bc10, Dc10.
- **u**, spread: uniform on 0.2 to 2.8 of the box 0 to 3, so a little nearer to the middle than SW's prior; Au0, Bu0, Du0, Au10, Bu10, Du10.
- **h**, hard: two groups as narrow as in c, one box sd apart, a coin for each product, no returns: Ah0, Bh0.
- **m**, the population moves: the same two groups, 8 regimes from one, then 7 from the other, no returns: Am0, Bm0. A reading without a claim.

A theta nearer than 0.15 to an earlier one in every coordinate is drawn again, in A and B also one that is not identified. This widens c and thins u: the report gives the spread that came out and the size of the groups.
Test: 20 streams a cell, 12 in Am0 and Bm0 (the first ones), 49000-49019 for A, 49100-49119 for B, 49200-49219 for D. For BRPC's choice: 5 streams a cell, 49050-49054, 49150-49154, 49250-49254. Development: 49900-49949. The launch looks for earlier uses.

## Arms
**SW**, **POP**, **`mix learned`**, **BRPC**, and **BRPC-pool**: BRPC whose new experts draw half their particles from the same broad law, fitted to BRPC's own estimates at the end of each earlier stretch between restarts, with our own covariance (the code's is too wide). Our addition, not the authors'. 2 ordinary runs each, no large ones. m: SW, POP, `mix learned` alone. No BRPC-pool in Au10, Bu10, Du10, for the time.
**`POP half`**, 1 run, in the cells without returns but m: POP with the chance of a population-born label fixed at 1/2. A reading alone, against POP's first run.
BRPC is tuned in the c cells: 12 configurations, then 2 rounds of v5.45's walk, at most 4 rounds. **Elsewhere its configuration is transferred**: Au from v5.43's A0 and A10, Bu from v5.42's S0 and S10 (family B), all with 10 batches a regime instead of 8; Du from Dc; Ah, Bh from Ac0, Bc0. No claim rests on BRPC.

## Readings, fixed now
RMSE of theta on ALL, ratios paired by stream, geometric mean, 95 % interval (t on logarithms), not adjusted for the number of comparisons.
**Claims, in this order; the first that fails ends them.** Claims 1 and 5 must hold in every cell. Claims 2, 3 and 4 are judged on the mean over their cells, families weighted equally, a stream's mean over its family's cells as one value; and they fail if any cell's whole interval lies above 1.03.
(1) c, no returns: POP / SW at most 0.93, and its interval below 1.
(2) u, both return levels, mean: a loss above 3 % is excluded: upper end of POP / SW at most 1.03.
(3) c, 10 returns, mean: a loss above 2 % is excluded: upper end of POP / SW at most 1.02; and POP better than `mix learned`, which takes 2 to 5 times less processor time.
(4) c, no returns, mean: a loss above 3 % against `mix learned`, as cheap as said, is excluded: upper end at most 1.03.
(5) h: a loss above 5 % is excluded: upper end of POP / SW at most 1.05.
**The pooled form was chosen after development streams 49900-49904 showed that 20 streams cannot decide claims 2 to 4 cell by cell.** A mean can hide a loss in one cell: therefore the rule on single cells, the table by cell, and the harm line.
**Kill rules, decisions whatever the order.** K2: if claim 1 fails in both A and B, POP stays an option in the code and is not the paper's method. K3: if the upper end of the mean over u is above 1.03 or over h above 1.05, or a cell's whole interval lies above that limit, POP is dropped.
The first lines of the report: claims, kill rules, **harm** (every cell where an interval of POP over another arm lies above 1; BRPC's counted apart). Without a claim: `POP half`, m, labels, errors by batch of a visit, evidence.

## Development (NOT EVIDENCE)
5 streams a cell, 49900-49904, one or two runs each.

| | Ac0 | Bc0 | Dc0 | Ac10 | Bc10 | Dc10 | Au0 | Bu0 | Du0 | Au10 | Bu10 | Du10 | Ah0 | Bh0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| POP / SW | 0.78 | 0.87 | 0.76 | 0.96 | 0.91 | 0.89 | 1.00 | 1.01 | 1.03 | 1.02 | 1.01 | 0.98 | 0.90 | 0.82 |
| POP / `mix learned` | 1.02 | 1.00 | 0.97 | 1.00 | 0.88 | 0.87 | 0.90 | 0.94 | 1.02 | 0.86 | 0.93 | 0.92 | 0.99 | 0.98 |

**What 20 streams can decide**, if the development ratios are the truth; rough, from the scatter over 5 streams: claims 1, 2, 3 and 5 hold with a chance above 0.9 each, claim 4 with about 0.8. Cell by cell claims 2, 3 and 4 had 0.01 to 0.03.
**So we expect** a gain over SW where products are alike, no large loss elsewhere, and **POP about equal to `mix learned` without returns**, not better.

## What may not be said
Not that real products are alike. Not that POP costs nothing. Not that pooling cannot help BRPC. Two of the three families are ours; a family's cells share inputs, noise and error. The model is a sticky infinite HMM with a half-learned base law, not a new one. BRPC may be better where it was not tuned.

## Run
75 jobs of levels, 30 a round of the choice, 304 test jobs, the report. About 3.9 h on six workers (limit 4 h): levels 0.4, BRPC's choice 0.8, tests 2.6, `POP half` 0.15 of them; from a full-length development launch of two test streams a cell and one choice stream.
Launcher figs/recall/logs/s46_v546_run.sh; checks tools/recall_pop/test_v546.py. Needs a C compiler (`cc`).
