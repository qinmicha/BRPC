# v5.42 specification: would an ordinary switching model that remembers do as well as our filter?

Status: 2026-12-30 (Chicago). Design and code, not launched, no study stream built.
Code: tools/recall_switch/, results figs/recall/s42/. calib/ and the other packages are imported, not changed.

BRPC, the rival so far, cannot remember. So the first question of a hostile reader is whether our filter only does what any recurrent switching model does. Part A asks it. Part B gives BRPC a wider list. Part C has no claim.

## Part A: the switching filter SW (tools/recall_switch/switch.py)
**Model.** Batches have labels. A label owns one theta, uniform on the box when new and constant for good, and one residual variance under v5.36's learned law. So a level that returns is measured with ALL rows of all its visits. The label stays but for a change; a change goes to another known label or to a new one.
**Filter.** Each particle is a whole history of labels, with its own transition counts, change counts and learned concentrations. Theta is integrated out in every history: what is known of a label depends only on the set of batches it owns, and histories that agree on a set share one weighted cloud of theta. Every history is continued in every way; the best are kept by Fearnhead and Clifford's unbiased resampling. Clouds are renewed by Metropolis steps on all rows of their set. The estimate is the mean over all continuations.
In family A a label's cloud can lose a basin of theta, also the right one, and stay in another; on whole development streams three times the Metropolis steps lowered the RMSE on ALL by about 1 %.
**Same as in our filter:** simulator, likelihood, noise law and its passing to a new regime (one law, pooled over all histories; the check against enumeration switches this passing off), the guided places for a new label, the prior Beta(1, 19) of the chance of a change.
**8 settings,** one chosen per cell by ALL on separate streams: where a change goes (`hdp`: the infinite HMM's two urns, both concentrations learned; `popular`: a Chinese restaurant over labels, concentration learned; `share`: learned chance of a new label, else every known one alike, counted on changes that had a choice, so not on the first departure; `half`: 1/2 new, the rule of our `mix`) times the chance of a change (`shared` by the stream, or `own` to each label: stickiness learned label by label).
**Size,** with a processor time approximately matched to that of `mix` (the report gives the ratios per cell). In A: ordinary 128 histories, 1,536 points a cloud, 6,144 places tried, 8,192 in the first batch; large 128, 3,072, 12,288, 16,384. In B: 192, 2,048, 10,240, 12,288; large 192, 4,096, 20,480, 24,576. The large run doubles points and places, where the Monte Carlo error sits; more histories change nothing.

**Who is favoured where.** Exact returns favour SW, which pools rows; our filter keeps the last visit's cloud, widened a little. SW's theta never moves inside a regime, which is true here; our filter allows drift and pays for it. SW gets a setting per cell; our filter has one for all. Near returns make SW's assumption wrong and favour our filter. Both take the simulator's error for independent noise.

## Cells and streams
5 levels x 3 visits x 10 batches of 4 rows, noise sd 0.2: 15 regimes, 14 changes, 5 parameters.
- **A10, A4, A0**: v5.37's simulator family with 10, 4, 0 exact returns among the 14 changes. **B10, B4, B0**: v5.40's family, the same.
- **A10n**: A10 with near returns: each is moved from its level's last theta in a random direction, by one posterior sd (all rows of one visit) per coordinate. Outside the rule. Near returns in family B were left out for time.
- The cells of a family with one seed are one stream under several conditions, as in v5.40.

Test: 32 streams a cell, 44000-44031 for A and 44100-44131 for B. For SW's setting: 12 streams a cell, 44200-44211 and 44300-44311. Development: 44900-44949. The search of 2026-12-30 found no earlier use; the launch repeats it.
Arms: `mix learned`, `reset learned`, `pool learned` as in v5.40 (in A with v5.37's proposal), and SW. 2 ordinary runs and 1 large one of each; squared errors of the ordinary runs are averaged.

## Readings, fixed now
RMSE of theta per stream; ratios paired by stream, geometric mean, 95 % interval (Student t on logarithms). BETTER, WORSE, UNDECIDED; WITHHELD when the large runs do not give the same word. ALL is primary; RET, LATE, FIRST beside it.
**The rule.** "Our borrowing is better than an ordinary switching model" only if the upper end of `mix` / SW on ALL at 10/14 is below 0.95 in both families, and the upper end of `mix` / `reset` on ALL at 0 returns is below 1.10 in both families, each by ordinary and by large runs. Otherwise the claim is dropped. If the setting chosen in A10 or B10 is not one of the two `hdp` ones, the better `hdp` one on the choice streams runs there too, as `SW hdp`; our claim then needs the same bound against both. SW's own win is judged on the chosen setting.
**If SW is BETTER at 10/14, in one family or both, the first line of the report says so.** In both: for exact returns of constant regimes, and with a setting per cell, the paper's method should then become SW or a mixture of both; see A10n for near returns. "Not shown" is not "as good": there is no claim of equivalence. Everything else, A10n included, is nominal; the report counts and names every place where `mix` is WORSE or BETTER than SW.
Power, for one family and one kind of run (32 streams, SD of log(`mix` / SW) 0.11, the largest on development streams): 77 % for our bound of 0.95 if the true ratio is 0.90; 17 % for SW BETTER if SW is better by 2 %. Both families and both kinds of runs together: less. So a small win of SW may well go unseen.

## Part B: BRPC with a wider list. A check of robustness on seen streams, not a new test
Several choices of v5.40 lay at an end of their list. The ladders are now hazard 0.01, 0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8; sigma 0.15, 0.2, 0.25, 0.3, 0.35, 0.5, 0.7, 1.0, 1.4; motion 0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64.
A walk starts from v5.40's records on its 12 choice streams per cell (40200-40211). A round runs every neighbour, one rung up or down on one ladder, of the leading configurations of each score (the three best, the best with a number for sigma, the best of the other detector if within 2 %, v5.40's choice); at most 3 rounds, for time. A choice that is still at an end of a ladder, or has a neighbour that never ran, runs all the same; the report calls it NOT INSIDE the list and says so beside its word. The three best per score and v5.40's choice get a second repetition; the lowest mean wins and runs once, with v5.40's repetitions and seeds, on v5.40's test streams (40000-40047). It is compared with the stored runs of `mix learned` and `mix rule`. The report says whether v5.40's word STANDS, and apart from it whether a lead "by at least 15 %" (both upper ends below 0.85) is still one.

## Part C: what returns save and new regimes cost, no claim (breakeven.py)
M and Z are the estimates of `mix` and `reset` on the same stream, M = w A + (1 - w) F, w the posterior mass of particles born from a stored regime. C: extra MSE of M on new regimes; G: MSE it saves on returns; d^2 = E|M - Z|^2 over a population half new, half returns; e^2 = E|M - E[theta | w, A, F, Z]|^2. Then |G - C - 2 d^2| <= 4 d e, which tells a sign only if e < d / 2.
**e is not observable.** The report gives two lower bounds of it (from the cross term; from a recalibration fitted on other streams) and one upper bound (the root of M's own MSE), and says NO, YES or NOT KNOWN: a description by estimates that have sampling errors. It predicts the saving at 4/14 from G at 10/14 and C at 0, and shows the observed one beside it. One sign per family is weak evidence. No break-even share is given.

## Development (NOT EVIDENCE)
Streams 44900-44904 (5 a cell). RMSE on ALL over that of `mix learned` (geometric mean); below 1 is better than our filter.

| | A10 | A4 | A0 | B10 | B4 | B0 | A10n |
|---|---|---|---|---|---|---|---|
| SW (`hdp shared`), ordinary, two runs | 1.00, 0.98 | 0.91, 0.90 | 0.95, 0.94 | 0.97, 0.96 | 0.96, 0.94 | 0.98, 0.97 | 0.99, 0.96 |
| SW told the true labels | 0.72 | 0.77 | 0.87 | 0.94 | 0.90 | 0.93 | 0.71 |
| `reset learned` (6 streams) | 1.44 | 1.07 | 1.01 | 1.52 | 1.10 | 0.98 | 1.36 |
| SD of log(`mix` / SW) | 0.11 | 0.04 | 0.03 | 0.04 | 0.05 | 0.04 | 0.07 |

**So we expect the claim to fail, and SW may win.** Chosen after such runs: the 8 settings (all were near each other), the sizes of SW, 32 streams, and the rule for the centres of the walk (tried on v5.40's choice records and on made-up losses). The table is from an earlier state: the ordinary sizes of A in both families, 4,096 places in the opening batch, and the old counts of `share`.
After a review, before any study run: SW's opening batch draws its own number of places, its large run has more points in place of more histories, `share` leaves out compulsory events, `SW hdp`, the 15 % limit apart, 3 rounds in place of 8. The rule of part A was fixed before any run; `SW hdp` only makes our claim harder.

## What may not be said
Not that SW is the best switching model. Nothing about drift, other sizes of near returns, other numbers of rows or parameters, real plants, or the forecast of the response. No break-even share from part C. Part B is no confirmation.

## Run
Part B first: 60 jobs a round, 60 second repetitions, 216 test jobs of part B, 88 of levels, 84 choice jobs, 224 test jobs of part A, the report.
About 8 h on six workers (limit 9 h), from job times of development runs: part B 2 to 3.3 h (the first round 0.5 h, three rounds at most), levels and SW's settings 1.2 h, the test of part A 4.3 h, of which `SW hdp` 0.4 h if it runs in both cells. If every round were as long as the first and every choice new: 8.8 h.
Launcher figs/recall/logs/s42_v542_run.sh; checks tools/recall_switch/test_v542.py; planted faults faults_v542.py. It needs v5.40's records in figs/recall/s40, whose digest is in the key.
