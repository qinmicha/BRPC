# v5.29 specification: borrowing the discrepancy when nobody is given a change point

Status: 2026-12-25 (Chicago), code written and checked, not run; no study redraw built. Method, streams, scores, readings and limits were written while v5.28 was running and without its result; its report (commit a0fdcd2) was read afterwards and
entered only the power paragraph, the expectation for T and the sentence on R. Code in tools/recall_borrow/, results in figs/recall/s29/;
calib/ and the other packages are imported, not changed. RESERVED, never used: stream seeds 1090-1092 and 7000-7999, splits 500-529; also not used here: v5.28's 4100-4123 and 4130-4135.

## Question, and why it is open
Does borrowing the discrepancy (response minus emulator) of earlier regimes still beat the paper's code in predicting the response one batch ahead, without a loss in theta, when NO arm is told the change
points: the filter of v5.28 supplies them and the returning regime, each with its probability?
v5.25 did not answer it. There every method, the paper's too, was told each true boundary at the first batch of a segment (tools/recall_memory/paper.py: experts emptied there, detector off; arms: `segments`
of the true stream). Nobody was told a level; arms 3 and 4 found the returning segment themselves, by v5.12's retrieval over windows that start at the true boundary, and a check. Only the references O and W read
the level. v5.25 used emulator A alone. Its result (arm 4 against the paper's best from the second batch on: 0.710 on R4, 0.799 on R20; whole stream 0.963 and 0.992) holds under given boundaries only.
Boundaries matter twice here: rows of two levels in one discrepancy spoil it, and a regime closed too early or too late leaves a wrong store.
**These streams are redraws of the same 1,200 plant rows, seen in many studies, and the method's form was chosen on some of them. The study tests other orders and groupings, not new plant data.**

## Method: arm `recall`
1. Theta: v5.28's filter `memory` as it is, with its constants (h 0.05, m 0.5, shortest stored regime 4 batches, 1,024 + 512 + 256 per cloud) and its random numbers. After batch t it gives particles
   (theta, birth batch b) with weights. Nothing below changes a weight: the theta estimates of `recall`, `own` and `simulator` are the same numbers.
2. Stores. When v5.28's filter closes a regime [a, b - 1], its rows are kept with its cloud. A cloud that takes the place of older ones (means within 1.45 min) takes over their rows too.
3. Which regime returned. For the particles born at b let S_k be the clouds that served batch b, J_b = (1 - m) U + m mean_k S_k. The probability that this regime is stored regime k is the mean over these particles of
   (m / K) S_k(theta) / J_b(theta); the rest belongs to "new". This is the filter's own posterior of the store given b; it does not see the discrepancy.
4. Forecast of batch t + 1, whose inputs are known: for each b with more than 0.01 of the mass (renormalised) and each k with more than 0.001, v5.25's Gaussian process on the rows D = own rows b .. t plus the rows of k (none for "new"),
   with that b's theta law on both sides, r_i = y_D - f(X_D, theta_i). The point forecast is the average with the weights of b and k. No row is used twice; rows of batches >= b never count as history of b. The repeated observation (rows 47 and 180, equal in
   inputs and response) is one observation: a borrowed history holds it at most once (of two copies the earlier stays) and not at all if its twin is among the own rows or in the batch to forecast. v5.25 had only the second half of this rule. Own rows stay as they came, as for the paper's code.
   This is a MODULAR forecast: theta and the store's membership are averaged separately given b, and the discrepancy changes neither. Their dependence is lost; it is not the exact Bayesian predictive mean.
   This choice of the returning regime, from the filter alone, is the only one in the study. The other one that was tried, by the evidence of the Gaussian process for the own rows given the rows of k (`gate`), is not run.
5. The forecast assumes that the regime goes on, as the paper's code does. A version with h in it was 3 % better on the first batch after a change and 3-18 % worse behind it; it is not run either.
6. Kernel: v5.25's form; l and rho by its maximum likelihood on the 1,200 mode 0 rows, once per emulator, as the first part of the run (A: 0.96, 0.0144; E 52100: 0.95, 0.039). No mode 0 row is in a stream, but
   mode 0 has the same 1,200 input vectors as mode 1, at other theta (no input-theta pair is in both). l and rho, two numbers, are all that comes from it; the paper's code has nothing of the kind. The optimizer's convergence is recorded; a chosen fit that did not converge stops the run.

## Arms (none is given a change point, a level or a truth)
- `recall`: the method. `own`: the same laws, D = own rows only. `recall` against `own` is what the borrowed discrepancy gives, and nothing else differs.
- `static own`: v5.28's filter without memory (m = 0), own rows: neither theta nor discrepancy is borrowed.
- `simulator`: the emulator at the theta law, no discrepancy. `shifted` (control): each cloud is given the rows of the next cloud, probabilities unchanged. Has to be far worse than `own`.
- `told` (reference, no arm): true boundaries and all earlier rows of the true level. It says what the unknown boundaries cost.
- Rivals: v5.28's 14 configurations of B-E, C-E and RRA by the paper's code with its own detectors, under every emulator (A and the ensembles 52100, 52120, 52140, 52160, 52180), now with the prediction switched on.
  Their forecast of batch t + 1 is the runner's, made before that batch is read. Prediction on has to leave theta as in the saved runs of s13 and v5.22 (it did in development for the 12 runs on R4 under A that s13 holds; test_v529.py repeats one).

## The paper's code at its best: two rivals, each chosen once
All 14 run on the first half of each kind of stream. Under A, and under E for the five ensembles together, and for R4 and R20 separately, the lowest mean over these streams among all 14 is chosen
- for the response: RMSE on PRED (rival Y);  - for theta: RMSE over all batches (rival T). They can differ: on the old R20 redraws under A the best in response, published RRA, had a theta error of 6.6 min.
Both choices, all scores and the digests of the records go once into selection.json; the winners alone run on the second half; nothing is chosen again. The rule is v5.28's (recall_static/choice.py). So theta is held against the rival that is best in theta, not against the one that is best in the response.

## Streams (new numbers, never used)
- R4 (setting B, main): 24 redraws, stream seeds = split ids 4300-4323; 288 batches of 4 rows, 24 regimes of 12 batches, 18 returns. Choice on 4300-4311, winners alone on 4312-4323.
- R20 (second, reported by itself, never pooled with R4): 12 redraws, 4330-4341; 60 batches of 20 rows, 12 regimes of 6 or 4 batches, 6 returns. Choice on 4330-4335, winners alone on 4336-4341.
Searched on 2026-12-25: 4300-4341 as whole words in all .py, .sh, .md, .txt, .jobs and .cmd files of the repository and of the scratch folder, in file names, and as seed, split or particle seed at the head of every .json record of the repository
(figs/recall/s28 after v5.28 had ended): no hit. To be repeated at the launch; the runner itself compares the new streams with v5.22's and v5.28's by digest. Particle seed = split id. The builder refuses these numbers unless a study job asks.

## Scores
v5.25's: n = number of the batch in its TRUE regime. PRED n >= 2, REV and FIRST its returns and first visits, N1 n = 1, ALL the whole stream. RMSE over the rows in raw NetRevenue; the two copies of the repeated observation are left out (but for BATCH).
BATCH, the secondary endpoint: the mean over ALL forecast batches of the RMSE inside the batch, every row, the paper runner's own y_rmse; it needs no boundary and no label. Ratios are paired per stream; for E the mean over the five ensembles of the RMSE first, then the ratio. Theta: RMSE over all batches, as in v5.28. Mean, SD, median, range, number of streams below 1; 95 % intervals by Student's t over the streams.
Beside them: births at the true boundary, the probability given to the true regime, to a wrong one and to "new" by n, purity of the stores.

## Outcome: what is said first, always in this form
For each kind of stream and emulator group, side by side: ours / best BRPC and borrowing / own, BOTH from the second batch on (PRED), and right under them the same two ratios on the WHOLE STREAM (development: 0.97 to 1.00 for borrowing / own, 0.94
to 1.00 against the best BRPC). With them stands the reason, by numbers from the run: the share of the first batch after a change in the squared error of the whole stream, and the RMSE on that batch. Both methods forecast that batch
as if the regime went on: neither anticipates a change, although R4 changes every 12 batches. `told`, which knows all boundaries so far, has the same error there. In development that share was 0.90 (R4, A), 0.96 (R4, E), 0.98 (R20, A) and 0.99 (R20, E) for `recall`. No win is claimed on the whole stream. The comparator there is named
as what it is: the rival chosen on the score from the second batch on. Whether the whole stream moves less than the score behind the first batch is said from the two numbers, not in advance.
Under these two lines stands the SECONDARY ENDPOINT, fixed in advance: BATCH, ours / the same frozen rival and borrowing / own, on all streams and on the later half, each with its interval. It has no limit and no word and no part in the answer. A change
weighs in it as one batch of twelve, not by its square. In development (table) it was 0.83 to 0.86 (R4) and 0.93 to 0.94 (R20) against the rival under E, 0.92 and 0.98 for borrowing / own; v5.25 had 0.814 and 0.943 under given boundaries.

## Readings, fixed now (E is the main one, A the second; R4 and R20 each by itself)
Two comparisons have a chosen rival (Y, T). Each stands twice: on ALL streams, descriptive, because the streams of the choice are among them, which favours the rival; and on the LATER half with its own interval. A word stands without a qualification only
if the later half agrees: for Y its interval has to lie below 1, for T it has to give the same word. Otherwise the word carries "on all streams (descriptive)" and what the later half says. An open word (UNDECIDED, LOSS NOT EXCLUDED) too gives way to a later half that is decided: a LOSS there is always printed.
- **Y** `recall` / rival Y on PRED. CLEARLY BETTER: upper end below 1, mean ratio <= 0.85 on R4 and <= 0.90 on R20 (v5.25's limits) and, under E, a mean below 1 in at least 4 of 5 ensembles. BETTER, NOT CLEARLY: upper end below 1, not the rest.
  WORSE: lower end above 1. Otherwise UNDECIDED.
- **B** `recall` / `own`, all streams (no choice is in it). On REV: THE HISTORY HELPS CLEARLY: upper end below 1 and mean <= 0.80 (v5.25's limit); HELPS: upper end below 1; HARMS: lower end above 1; otherwise UNDECIDED. On PRED the same words but
  for "clearly", for which v5.25 had no limit.
- **F** `recall` / `own` on FIRST: upper end <= 1.02: NO PRICE WITHIN THE TOLERANCE OF 1.02; mean <= 1.02: PRICE NOT EXCLUDED; otherwise PRICE.
- **T** Theta: loss of `recall` against rival T, minutes. Upper end below 0.05: NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN; mean below it: LOSS NOT EXCLUDED; otherwise LOSS. The loss against rival Y stands beside it, without a word.
- **C** Controls: `shifted` / `own` on REV above 1.5, and particles against grid within 0.02 min in the mean RMSE of theta (as v5.28's R, here again on these streams). If one fails, the cell has no word.
The limits for "clearly" are v5.25's and are looser than the effect in development (Y about 0.65, B on REV about 0.71): to pass them does not say that the development effect was reached. The ratio itself says that.
The question is answered by R4 under E ALONE: YES only if there Y is BETTER or CLEARLY BETTER, B on REV HELPS and T is NO LOSS, each without a qualification. If borrowing harms on PRED or on FIRST (interval above 1, or PRICE), the line of the YES says so; on FIRST within the tolerance it says: worse, within the tolerance.
The other three cells have their readings, not an answer.

## Development (one process; old redraws only; no study stream)
Three old R4 redraws (1080/400, 1081/410, 1082/420), on which `recall` was picked among three ways of finding the returning regime (the others: `gate` and v5.25's hard check of the best candidate), and six development redraws of v5.25 (1083-1085, splits 430, 431, 440, 441, 450, 451) looked at once afterwards; the same for R20. One
ensemble (E 52100); the theta laws were put on the 1,201-point grid for speed. v5.25 and v5.28 have used these redraws before. Mean of per-stream ratios (SD over streams):
| | R4, A: old 3; other 6 | R4, E: old 3; other 6 | R20, A: old 3; other 6 | R20, E: old 3; other 6 |
|---|---|---|---|---|
| `recall` / `own`, REV | 0.68 (0.05); 0.71 (0.06) | 0.72 (0.10); 0.71 (0.06) | 0.61 (0.08); 0.65 (0.15) | 0.71 (0.04); 0.73 (0.11) |
| `recall` / `own`, PRED | 0.77 (0.01); 0.80 (0.05) | 0.81 (0.08); 0.81 (0.05) | 0.82 (0.05); 0.86 (0.07) | 0.86 (0.01); 0.88 (0.06) |
| `recall` / `own`, FIRST | 0.99; 1.00 | 1.00; 1.00 | 1.00; 1.00 | 1.00; 1.00 |
| `recall` / `own`, ALL | 0.97; 0.97 | 0.99; 0.99 | 0.99; 0.99 | 1.00; 1.00 |
| `gate` / `own`, REV (no arm of the study) | 0.69; 0.71 | 0.80; 0.82 | 0.56; 0.54 | 0.72; 0.68 |
| `static own`, `told`, `shifted` / `own`, REV, old 3 | 1.02, 0.53, 5.4 | 1.01, 0.63, 9.8 | 1.00, 0.56, 5.8 | 1.00, 0.70, 10.0 |
| `recall` / best rival, PRED | 0.65 (0.11); - | 0.66 (0.09); 0.60 (0.14) | 0.62 (0.11); - | 0.65 (0.06); 0.65 (0.04) |
| `recall` / the same rival, ALL | 0.94; - | 0.99; 0.97 | 0.98; - | 1.00; 1.00 |
| BATCH: `recall` / the same rival | 0.78 (0.02); - | 0.86 (0.03); 0.83 (0.06) | 0.90 (0.03); - | 0.94 (0.02); 0.93 (0.02) |
| BATCH: `recall` / `own` | 0.86 (0.01); - | 0.92 (0.02); 0.92 (0.01) | 0.96 (0.01); - | 0.98 (0.00); 0.98 (0.01) |
| theta, minutes: `memory`; best rival in theta | 0.682, 0.965; 0.772, - | 0.509, 0.500; 0.526, 0.869 | 0.613, 2.418; 0.643, - | 0.462, 0.523; 0.470, 0.590 |
RMSE on PRED, thousands of NetRevenue, old three: R4 under E `recall` 22.0, `own` 27.3, best rival 33.4 (C-E, prior matched; with warm-up 1 and adaptive noise 33.5); under A 37.5, 49.0, 58.8. R20 under E 18.5, 21.6, 28.4; under A 30.7, 37.5, 51.2.
Caveats. "Best rival" was chosen on the same three streams, after the run, in the rivals' favour; on the other six only C-E with wide prior and noise 0.10 or adaptive was run, under E alone. On the old R4 redraws under E five of the 14 were not run (RRA published and prior fixed, B-E but prior matched; the three runs of these two methods had 70 to 94 thousand), on R20 under E no B-E.
`recall` was preferred to `gate` for R4 and because it is the filter's own probability; on R20 `gate` is better at returns in three of four cells. The emulator matters more than the memory: `own` under E beats `recall` under A.

## Power
With the larger SD of each pair above the 95 % half-widths are, for `recall` / rival Y on PRED, R4 under E (SD 0.14) 0.06 on 24 streams and 0.09 on the 12 of the second half; R20 (0.11) 0.07 on 12 and 0.12 on 6. For `recall` / `own` on REV: R4 (0.10) 0.04; R20 (0.15) 0.10.
The expected ratios lie 0.27 to 0.40 below 1, so Y and B are decided even with twice these SDs. The means stand closer to the limits: B on R4 0.71 against 0.80, on R20 0.71-0.73. 

T is the least certain, because the rival's error in theta has a heavy tail: on some streams C-E answers changes late or not at all. v5.28 has shown it since (R4 under E, C-E with warm-up 1 and adaptive noise): `memory` was ahead on 24 of 24 streams, gain 0.240 (SD 0.370),
median 0.118, but on its last 12 the interval of the gain was [-0.026, 0.518] (SD 0.428), and its reading P was not decided there. The same threatens T on the later half here: large gains widen the interval on both sides. T asks for less than P (upper end of the loss below
0.05, not below 0). Those last 12 have a loss of -0.246 [-0.518, 0.026]: NO LOSS, by 0.024 min. Drawn with replacement from v5.28's 24 losses, 12 streams give NO LOSS in 96 % of the draws (under A 99 %), but an interval wholly below 0 in only 76 %; from the nine losses of
development (E 52100 alone) NO LOSS in 83 %, and on 24 streams always. So the later half may qualify T although every stream gains. Then the median and the number of streams stand beside it, and the word stays as the rule gives it. The limits were fixed before v5.28's result and are not changed because of it.
Y and B are ratios of the response error and lie between 0 and about 1; a late rival makes Y smaller but cannot widen it without bound.

## Expected, so that nobody reads it as a surprise
- R4 under E: Y CLEARLY BETTER, ratio about 0.6-0.7, on ALL only 0.96-0.99; of that the history gives `recall` / `own` about 0.81 on PRED and 0.71 on REV, the rest is our filter and kernel. B HELPS CLEARLY. F: no price.
- R20 under E: the same with 0.65 and 0.73 at returns; B may miss its 0.80 in the mean, because returns are 4 batches long and there are six of them.
- T: NO LOSS on all streams, with a gain in the mean (v5.28: 0.24 min on R4 under E); on the later half likely, not certain (see Power).
- Under A the gains are larger, because its error is larger; that is no evidence for E. `shifted` far worse.
- What would surprise: `recall` / `own` above 0.9 at returns. Then the filter's stores are impure in the new orders, and the table of purity has to show it.

## What may not be said
- Nothing about new plant data, other factories or several parameters; no "confirmation". Every level returns exactly, with the same emulator error and without observation noise: that suits a memory. A regime that returns nearly, or drifts, is not tested.
- Not "borrowing beats BRPC by x %" for Y: `recall` / rival Y contains our filter, our kernel from mode 0 and our noise rule. Only B is the history. Both numbers stand in every sentence.
- Nothing about the first batch after a change, which neither method anticipates, and no win on the whole stream. The secondary endpoint is quoted as such, never in the place of Y.
- Not that the borrowed discrepancy improves theta: it never touches theta. T compares filters and repeats v5.28's question on other redraws.
- Nothing about the paper's algorithm beyond its published code and these 14 configurations; batches of four rows are outside the design it was published for. No comparison across emulators as one of methods.

## Before the run
- Checks (test_v529.py) and planted faults (faults_v529.py): the theta estimates equal v5.28's `memory` and `static` bit for bit; no later response, label or boundary changes a forecast; `recall` = `own` bit for bit while nothing is stored; the borrowed
  forecast against a mixture written out particle by particle; no row twice, the repeated observation once; the same rows, segments and truth in every record of a stream; no later response in any of the 14 configurations, their noise made again; prediction on changes no theta of the paper's code; the builder refuses the study's numbers to every check and every fault.
- The study WAITS for v5.28. At the launch the precheck reads its report: R, particles against the grid, has to agree on R4 and P20 under A and E, with the filter code of this commit; otherwise nothing starts. v5.28 has ended and R agrees in all eight
  cells, so this condition is met as long as its folder and filter code stay as they are.

## Run
30 to 34 h of processor time, 5 to 6 h on six workers (from a development launch with all 14 configurations on five workers): our arms 4.4 h (one stream and emulator about 90 s under E and 20 s under A on R4, 75 s and 10 s on R20); rivals on the first halves 25 h, of
which R4 19.5 h (per stream RRA 713 s, B-E 240 s, C-E 73 s for one ensemble); winners 1 h if both are C-E, up to 5 h if one is RRA. 548 jobs.
Parts kernel, ours, rivals, selection, winner, report. The limits above are checked against this text at the launch. Development scripts and numbers: the scratch folder v529/ (may be cleared; copy before the launch).
