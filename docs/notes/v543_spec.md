# v5.43 specification: SW directly against BRPC, and where SW's assumptions break

Status: 2026-12-30 (Chicago). Design and code, not launched, no study stream built.
Code: tools/recall_direct/, results figs/recall/s43/. calib/ and the other packages are imported, not changed.

v5.42 found the switching filter SW better than our filter `mix` in all seven cells. SW is now proposed as the main method. Two things are missing: SW against BRPC on the same streams, with ONE setting of SW, and streams that break what SW assumes (theta constant in a regime, returns exact).

## Cells
5 levels x 3 visits x 10 batches, noise sd 0.2: 15 regimes, 14 changes, 5 parameters, 4 rows a batch, both simulator families of v5.42.
- **Claims:** A10, A4, A0, B10, B4, B0: 10, 4, 0 exact returns.
- **T4:** B4 with 20 rows. No claim.
- **Attack: drift** Ad3, Ad9, Bd3, Bd9: A10 and B10, but in every regime theta goes in a straight line from its level (first batch) to a point k sqrt(5) L u away (last batch), u a random unit vector, L L' the local posterior covariance of one visit: k = 3 and 9 posterior sds per coordinate (root mean square). The next visit starts at the level again. A direction whose end leaves the inside of the box, comes near another level or is not identified is drawn again; at size 9 about three in four are, so theta moves more often in the directions that have room.
- **Attack: near returns** Bn1, Bn3: B10, but every return is moved from its level's last theta by 1 or 3 posterior sds per coordinate in the same sense. Family B only; v5.42 had size 1 in family A.

The cells of a family with one seed are one stream under several conditions. Which thetas are identified is asked once per seed and kept.
Test: 24 streams a cell, 46000-46023 for A and 46100-46123 for B; in T4 and the attacking cells the first 16 of them. For BRPC's choice: 8 streams a cell, 46200-46207 and 46300-46307. Development: 46900-46949. The search of 2026-12-30 found no earlier use; the launch repeats it.

## Arms
- **SW, `hdp shared` in every cell.** Fixed from v5.42's choice streams (12 a cell, 7 cells): its RMSE on ALL is on average 0.5 % above the best setting of each cell, the lowest of the 8, and at most 1.3 %, also the lowest. Sizes as in v5.42.
- **`reset learned`**, and **`mix learned`** in T4 and the attacking cells only: elsewhere v5.42 has compared it with SW.
- **BRPC** (B- and C-BRPC-F of the paper's code), one configuration per cell for ALL. B10, B4, B0, T4: v5.42's choices for the same cells, from 12 streams and a longer walk. Bn1, Bn3: transferred from B10, because BRPC has no memory and cannot tell a near return from an exact one. The seven other cells: 12 configurations, then 2 rounds of neighbours on the ladders of v5.42 (hazard, sigma, motion; motion's goes on to 1.28 and 2.56), one repetition; the lowest geometric mean wins. A cell whose choice is not inside its list then goes on, at most 4 rounds in all; a settled one runs nothing more. "Tuned" means tuned within that list; the report names every choice still outside it after 4.

BRPC is tuned per cell, SW is not. SW against `reset learned` compares two filters, not memory alone: `reset` also learns a motion of theta, and has another law of changes and another budget. SW and ours run in the fast form of tools/recall_fast (SW with the torch simulator, ours with their own).
2 ordinary runs, and 1 large one in the six cells of the claims. Squared errors of the ordinary runs are averaged.

## Readings, fixed now
RMSE of theta per stream; ratios SW / rival paired by stream, geometric mean, 95 % interval (Student t on logarithms). BETTER, WORSE, UNDECIDED; in the cells of the claims WITHHELD when the large run does not give the same word.
**Claims:** 6 steps in a fixed order, on ALL. At 10 returns SW better than BRPC, then than `reset learned`; the same at 4; the same at 0. So a weak step does not close surer ones. A step holds if SW is BETTER in both families. The first step that fails ends the claims.
**Harm:** the second line of the report names every cell where SW is WORSE on ALL than any rival, with its size, as loudly as the claims. The attacking cells and T4 have ordinary runs alone, single unadjusted intervals and no claim. With 16 streams and ordinary runs alone, "no harm shown" excludes a loss of about 4 to 5 % at best. RET, LATE, FIRST beside them.
**SW breaks** in an attacking cell, nominal, no claim, if on ALL, against `reset learned` or BRPC, it is WORSE, or not BETTER where it was BETTER in the cell without the attack (A10 or B10; both cells on the 16 seeds they share, ordinary runs). The third line of the report says where. Beside it, on the same seeds: SW attacked / SW not attacked, and the difference in labels.
Under drift the report also shows whether SW's labels split: extra labels per true regime, and P(change) inside a regime, next to the cells without drift.

## Development (NOT EVIDENCE)
RMSE on ALL over that of SW, one run each, 3 to 6 streams a cell (46900-46905); above 1 is worse than SW. BRPC here has v5.42's configuration for S10, not tuned.

| | A10 | Ad3 | Ad9 | B10 | Bd3 | Bd9 |
|---|---|---|---|---|---|---|
| BRPC | 1.47 | 1.26 | 1.04 | 1.66 | 1.41 | 1.05 |
| `reset learned` | 1.38 | 1.20 | 1.03 | 1.49 | 1.25 | 1.02 |
| `mix learned` | 1.10 | 1.00 | 0.94 | 1.00 | 1.01 | 1.00 |
| extra labels a regime, SW | 0.18 | 0.46 | 1.42 | 0.04 | 0.07 | 0.91 |

**So we expect SW to keep its lead at size 3, smaller, and to lose most or all of it at size 9**, where its labels split about once a regime. A drift of size 3 moves the farthest coordinate by about 0.4, of size 9 by about 1.1 (at most 2.4), on a box of 3. At size 9 all ends were found in 15 streams of A and 12 of B. A small motion of theta inside a label repaired nothing at sizes 1 and 3, so it is no arm.
The last step of the claims (SW / `reset learned` at 0 returns) rests on 1 to 3 % in v5.42: with 24 streams its power is only about one third. Chosen after development runs: the sizes 3 and 9 (at size 1 nothing changed), 16 streams outside the claims and no large runs there, for time.

## What may not be said
Nothing about real plants, the forecast of the response, other numbers of parameters, near returns in family A, or drift of another shape. Not that methods are equal where neither is better.

## Run
64 jobs of levels, 56 a round of the choice, 256 test jobs, the report. About 3.7 h on six workers, from the job times of development launches: levels and BRPC's choice 1.6 h, tests 2.1 h (limit 4 h). This counts rounds 3 and 4 in the two cells of size 9 alone, as in development; if every cell needed both, about 4.2 h.
Launcher figs/recall/logs/s43_v543_run.sh; checks tools/recall_direct/test_v543.py; planted faults faults_v543.py. It needs figs/recall/s42/pick.json, whose digest is in the key.
