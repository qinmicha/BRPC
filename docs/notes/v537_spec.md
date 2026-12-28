# v5.37 specification: our filter with learned noise and borrowed history against BRPC

Status: 2026-12-27 (Chicago). Design and code, reviewed once and changed as asked, not launched, no study stream built. First of at most two rounds.
Code: tools/recall_versus/, results figs/recall/s37/. calib/ and the other packages are imported, not changed.

## Question
v5.32 to v5.36 compared our own arms only. Since 2026-12-27 the main method has the mixed prior `mix` (the owner's decision); the learned noise is still undecided. The goal is that borrowed history clearly beats BRPC. The last comparison with several parameters (v5.31) had neither the mixed prior nor the learned noise, and its BRPC had only our noise rule, which v5.36 has shown to be bad at 4 rows.
1. Does our filter have a smaller error of theta than BRPC where regimes return, at 20 and at 4 rows a batch?
2. How much of that is borrowed history, how much the filter alone?
3. What happens where nothing returns?
4. Is `learned` too sure, and does it lose to `rule`, when the inputs of a batch are clustered, as a plant's are? This is one guess at the 5 to 12 % it lost at returns on the old plant rows; the cells can also refute it.
Theta alone: the forecast of the response is not scored. Drift is out of scope. The old plant rows are not used.

## Our arms
Filter, priors and noise laws of v5.36 (tools/recall_noise/filters.py), unchanged. Two arms are named in advance and get every verdict, each by itself: **present** = `mix rule` (the main method) and **candidate** = `mix learned`. Beside them the same two filters without history, `reset rule` and `reset learned`. These four run in every cell. The former prior `theta` is left out.
2 ordinary runs and 1 large one (16,384 stay particles; BRPC 65,536) of each arm; the squared errors of the ordinary runs are averaged.

## The rival
The paper's code with its own detectors: 33 configurations, the exact grid:
| detector | particles per expert | hazard per batch | sigma | number |
|---|---|---|---|---|
| B-BRPC-F | 16,384 | 0.05, 0.10, 0.20, 0.40 | rule, running, 0.35, 0.5, 0.7 | 4 x 5 = 20 |
| B-BRPC-F | 1,024 | published, 1 / (200 + rows) | rule | 1 |
| C-BRPC-F | 1,024 and 16,384 | none in its method | rule, running, 0.35, 0.5, 0.7, 1.0 | 2 x 6 = 12 |

- Left out because development showed them to be without hope (geometric means there, best in R20 ALL .170): BRPC-F without a detector (1.07 and worse), B-BRPC-E and C-BRPC-E (.279, .484; almost the numbers of -F), B-BRPC-F 16,384 with the published hazard (.290). That hazard is below 0.005, the true rate is 14 changes in 149 batches; it is not crossed with other noises.
- Hazard 0.02 was run in development with all five sigmas and was 6 to 102 % worse than the best configuration in every cell and score. 0.40 stands in its place: with 0.20 as the largest the best RET at 4 rows lay at the edge of the list, and 0.40 lowered it by 5 to 7 % (ALL was best at 0.05 to 0.20).
- **Four readings** of theta: the code's own number, clipped to the box or not, and both divided by the total mass of its experts. The code's number is the sum of the experts' means by their masses, and when an expert has just been dropped the masses sum to less than 1; divided, it is the mean of the posterior. The best reading is taken; of equals the clipped one.
- **Its noise variance.** BRPC has one number sigma that weighs its particles. `learned` learns ours, so BRPC must not be held to the bad rule. It gets: the rule s_t^2 from the batch; `running`, v5.36's online estimate max(0.04, (2 x 0.04 + sum of E_s) / (2 + rows)) over the batches before, E_s from BRPC's OWN particles; or a fixed sigma of 0.35, 0.5, 0.7 or (C-BRPC-F) 1.0.
  0.35 is about the true residual sd (0.3 to 0.4 here); larger ones make its particles less sure.
- **The choice,** on 12 streams that nothing else uses, in two rounds. Round one: all configurations, one repetition. Per cell and score (RET, ALL) the 3 best configurations go to round two and get their second repetition. Then the lowest geometric mean RMSE over both repetitions wins, once for RET and once for ALL: as many repetitions as a test stream has. selection.json is written once, before any test stream runs. On LATE and FIRST the one chosen for ALL stands in.
- On a test stream the chosen ones run twice, and once with 65,536 particles beside our large run; two that differ in their particles alone share that run.
- **Breakdowns.** Only a numerical failure of the paper's code counts as one: a matrix that cannot be factorised, a probability or an estimate that is no number, experts without mass. In the choice the configuration is out for that cell. On a test stream theta stays at its last valid value and the stream counts; the report names budget, repetition and batch, names the cells in every answer about BRPC, and gives that answer over the complete streams beside it. Any other error (memory, shapes, our wrapper) stops the job.

**What each side is told.** Both: the simulator, the box, that the noise sd is 0.2 (floor and start value of every variance estimate). Neither: a change, a level, a return, a residual variance.
**Tuning.** BRPC: hazard, sigma, detector, particles and reading picked on 12 streams of the same cell, per score. Ours: one set of constants for every cell, set in earlier studies on the same generator (v5.24 to v5.36), among them that a regime of fewer than 4 batches is not stored. Neither advantage is corrected.
**Computing effort is not equal, and no claim of that is made.** Ours: 4,096 stay particles (large 16,384) and in every batch new tries for a change, 512 at the start to 12,800 at the end (large 2,048 to 14,336). BRPC: 1,024 or 16,384 particles (large 65,536) for each of its experts, at most 5 with B-, one with C-. The report has the processor seconds.

## Cells
v5.31's simulator and error function, 15 regimes of 10 batches, 5 levels x 3 visits x 10 batches, noise sd 0.2, thetas that pass v5.33's screens (tools/recall_range/streams.py).
- **R20**: 5 parameters, 20 rows a batch, exact returns. **R4**: 5 parameters, 4 rows: the first rows of R20.
- **N20**: 5 parameters, 20 rows; **N4**: 5 parameters, 4 rows. Nothing returns: the same streams with every later visit replaced by a level of its own, 15 levels in all.
- **S4**: 5 parameters, 4 rows, clustered inputs: R4's streams, but the rows of a batch lie in one of 10 equal parts of every input. Over the batches the inputs stay uniform, so the residual variance to be learned is the same. Clustering does two things at once: the simulator's errors of a batch become alike (correlation about 0.95), and so do the rows' derivatives by theta, so that a batch says less about theta. The cell measures both together and cannot tell them apart. It is an extreme case: a plant that stays at one setting for a batch.
- **C1**: 1 parameter, 4 rows, independent inputs; **S1**: 1 parameter, 4 rows, clustered inputs. As many parameters as the plant replay had. No BRPC there.
Seeds. Test, five parameters: 24 streams, 37000-37023; one parameter: 24 streams, 37100-37123. For the choice of the rival: 12 streams, 37200-37211. Development: 37900-37949. The search of 2026-12-27 found no use of 37000-37299 and 37900-37949; the launch repeats it.

## Scores
RMSE of theta per stream: ALL; RET, the first two batches of returns; LATE, their other eight; FIRST, the first two of new regimes. For reference in every table: theta held at the middle of the box. No word: the share of history in the lead, on logarithms; changes; s^2 over the truth.

## Readings, fixed now
Ratios paired by stream, geometric mean, 95 % interval (Student t on logarithms). BETTER: below 1; WORSE: above. W: the large runs (ours against BRPC's) must give the same word, else WITHHELD, which says nothing. A claim is made cell by cell in a fixed order and ends at the first that is not BETTER, so nothing is adjusted inside a question. **The 5 % holds for each such sequence of BETTER claims** (Q1, both parts of Q2, Q3 against BRPC; each named arm by itself), not jointly. Everything else is nominal, unadjusted 95 % intervals: the margins below, Q4, the price in Q3, HARM, the tables.
Limits, by both kinds of runs, upper ends: 0.85 (by at least 15 %), 1.10 (loss above 10 % excluded), 1.05 (loss above 5 % excluded); coverage 0.80.
- **Q1:** arm / BRPC in the order R20 RET, R20 ALL, R4 RET, R4 ALL. "Clearly" is said only where the 15 % limit holds. A line of its own gives BRPC against the middle of the box on R4 RET, and wherever else BRPC is not better than it: a win over a rival that is worse than a constant says little.
- **Q2:** in the same order, (a) the same filter with `reset` / BRPC: the filter alone; (b) arm / the same filter with `reset`: borrowing. **Only (b) is credited to history.** Where (b) is not shown, borrowing is unresolved, not absent. `mix` joins the pooled law of theta and the stored regimes; their shares in a gain cannot be separated here.
- **Q3:** arm / BRPC on ALL in the order N20, N4; and the price of borrowing, arm / the same filter with `reset` on ALL, both cells, word and 10 % limit.
- **Q4,** candidate / present, that is `learned` / `rule` with the same prior, in S1 on RET and ALL, in S4 on ALL. IT LOSES: WORSE on one of the cell's scores. REFUTED HERE: a loss above 5 % (the least of the plant's) is excluded on all of them. Else OPEN.
  **S4 RET is shown without a word,** and is left out of HARM and of the fixed rule: in development none of our arms was better than the middle of the box there (.735) and BRPC hardly (.730), so a ratio cannot show a loss.
  Beside it: the same ratio divided by that in the control with independent inputs (R4, C1), which says whether clustering is what changes it. And TOO SURE: the 90 % interval of the variance has the truth in fewer than 80 % of the later batches, that is, the upper end of the 95 % interval of the mean over streams is below 80 %; NOT TOO SURE: the lower end is above; ordinary runs alone. The truth is the variance of the regime over uniform inputs; a regime's own rows scatter around it, so even a perfect law would miss it at times. Too sure of the variance is not yet a loss in theta.
- **HARM, as loud as the gain:** each named arm against BRPC and against its filter with `reset`, and the candidate against the present method, in every cell and score but S4 RET: 38 places for the present, 61 for the candidate, plain intervals, unadjusted; about 1 in 40 is expected by chance where nothing differs.
- **Fixed rule, present to candidate:** SUPPORTED if the candidate has all of Q1 and is BETTER than the present method on ALL in R20 and R4, and WORSE than it on RET or ALL in no cell (S4 RET aside); with a WORSE there: CONFLICT, the places listed; else NOT SUPPORTED. The line of SUPPORTED also lists every place where the candidate is WORSE than BRPC. **Whether the main method changes is the owner's decision.**

**What would go against us:** Q1 ending in R20 or at R4 RET; Q2(b) not shown, so that the lead is only the filter's; losing to BRPC or a price above 10 % in N20 or N4; IT LOSES in S4 or S1; harm anywhere.

## Power
One comparison, 24 streams, Student's t, by the SD of the logarithm of a ratio per stream; the large runs have to agree as well, so the real chances are a little lower:
| SD | half width | true ratio that is BETTER with probability 0.8 | "refuted" (limit 1.05) at a true 1; 0.95 | WORSE at a true 1.10 |
|---|---|---|---|---|
| 0.05 | 1.02 | 0.97 | 1.00; 1.00 | 1.00 |
| 0.10 | 1.04 | 0.94 | 0.63; 1.00 | 0.99 |
| 0.20 | 1.09 | 0.89 | 0.21; 0.65 | 0.61 |
| 0.35 | 1.16 | 0.81 | 0.10; 0.27 | 0.25 |
| 0.45 | 1.21 | 0.76 | 0.07; 0.18 | 0.17 |

SDs on three development streams, so very rough: against BRPC 0.05 to 0.45 in R20, 0.04 to 0.11 in R4, 0.02 to 0.1 in N20 and N4; candidate / present 0.03 to 0.05 in S4, 0.04 (RET) and 0.24 (ALL) in S1. So S1 will probably not refute on ALL even if nothing is lost: OPEN is then likely.

## Development (NOT EVIDENCE)
Whole pipeline, through the launcher, on 3 test streams a cell (37900-37902), rival chosen on 2 streams (37948, 37949). RMSE, ordinary runs, RET / ALL:
| cell | `reset rule` | `mix rule` | `reset learned` | `mix learned` | BRPC as chosen |
|---|---|---|---|---|---|
| R20 | .317 / .251 | .171 / .202 | .294 / .178 | .043 / .081 | .396 / .219 |
| R4 | .778 / .536 | .635 / .447 | .779 / .498 | .591 / .374 | .709 / .495 |
| N20 | - / .241 | - / .232 | - / .198 | - / .197 | - / .219 |
| N4 | - / .495 | - / .492 | - / .464 | - / .479 | - / .474 |
| S4 | .788 / .628 | .757 / .592 | .804 / .635 | .768 / .594 | .730 / .637 |
| C1 | .432 / .244 | .405 / .219 | .414 / .186 | .400 / .182 | |
| S1 | .602 / .454 | .558 / .434 | .536 / .395 | .510 / .382 | |

- **BRPC's noise matters much.** R20, ALL, the two choice streams: C-BRPC-F 16,384 has .484 with v5.31's rule and .170 with sigma 0.7; the best of v5.31's ten had .244. So part of the lead in v5.31 may have been BRPC's noise rule. Larger sigmas (1.0, 1.4) are worse in every cell. On these streams the present method is about level with BRPC on ALL in R20 (0.93), and has no lead in N20 and N4.
- Chosen here: C-BRPC-F 16,384 with sigma 0.7 (R20, N20); B-BRPC-F with sigma 0.35 and hazard 0.40 (R4 RET), 0.20 (R4 ALL) or 0.10 (N4); in S4 hazard 0.40 with sigma 0.7 (RET) and 0.20 with the rule (ALL). Clipped or normalised and clipped everywhere. No configuration broke down.
- **BRPC on R4 RET is about a constant:** 0.97 [0.81, 1.16] of the middle of the box. The best hazard there is the largest of the list; a still larger one makes BRPC still more like its prior.
- With clustered inputs the 90 % interval of the variance had the truth in 15 % (S4) and 53 % (S1) of the later batches, against 90 % and 94 % with independent inputs. Its median lies at 0.46 and 0.62 of the truth, the rule at 0.34 and 0.37. Candidate / present was 1.02 (RET) and 1.00 (ALL) in S4, 0.92 and 0.84 in S1. What causes this was not studied.
- What these streams decided: the list of the rival's configurations, and that S4 RET gets no word. No constant of our filter, arm, cell, limit or the fixed rule was set from them.

## What may not be said
Nothing about real plants, drift, approximate returns, other simulators, other numbers of rows, or the forecast of the response. Not "history beats BRPC" from Q1 alone. Not that BRPC could not do better with settings outside the list. Not that S4 and S1 are a plant: they test one property of its rows, at an extreme. Not that the shared simulator error is what acts there: the rows' information on theta changes with it. Not equal computing effort. If Q4 is refuted here, the plant's loss is still unexplained. "Not shown" and WITHHELD are not "no difference".

## Run
60 choice jobs, 1 shortlist, 60 second repetitions, 1 selection, 168 test jobs, the report. Measured with six processes, seconds: a choice stream in all five cells 3,630 in round one and 725 in round two, a test stream in all seven 3,180, so **36 processor hours, 6.0 h on six workers** with the configurations chosen in development. If B-BRPC-F is chosen in R20 or N20 too, it takes up to 6.8 h.
Launcher figs/recall/logs/s37_v537_run.sh; checks tools/recall_versus/test_v537.py; planted faults faults_v537.py. Manifest, key, resuming and refusal of changed code as in v5.36.
