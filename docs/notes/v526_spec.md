# v5.26: the arrival rate predicted directly, an inverse model beside the filter (descriptive; fixed before any inverse network meets a row of the plant)

Status: written 2026-12-24 (Chicago), before any code of the study and before review. Origin: the owner's question "why not build a model that predicts the arrival rate directly?". Designed on simulator rows (cross-validation) and on
artificial responses only: no inverse network has seen a response of the plant. It sits beside v5.22 (fourth amendment: stages, nobody is given the change points); v5.12, its companion and v5.22-v5.25 are untouched. New code only in
tools/recall_inverse/, results in figs/recall/s26/; calib/, nn_std.bundle.joblib and the existing tools/ folders do not change. Never seeds 1090-1092 or splits 500-529.

## Question
Trained on the same 1,600 simulator rows as the emulator, does a network that returns theta (customer interarrival time, 1-30 min) from a row's inputs and NetRevenue give a lower theta error on the factory's streams than the emulator
inside our particle filter, and than the paper's methods? Two contrasts are kept apart: inverse against forward model (what the networks are trained to give), and with against without filtering (what is done with a batch over time).

## Theory, and what fails with 1,600 rows
- Right in theory: the rows of a batch are separate simulator runs, independent given theta, so p(theta | batch) is proportional to prior(theta) x the product over its rows of q(theta | row) / pi(theta), q = one row's posterior under the
  training prior pi. A network for the likelihood ratio q / pi is the same thing without the division. A set network that reads whole batches is right too and needs no independence.
- The set network cannot be trained: 1,600 rows hold 30 values of theta (whole minutes) and, of the plant's box, 133 rows, 0 to 10 per level: thirty batch-level examples, none like a batch of the plant.
- Thirty separate outputs (the plain binned softmax) learn each level from about 53 rows and say nothing between whole minutes: out-of-fold log probability of the true level -1.57, against -1.15 with theta as an input (one network
  each). A mixture density is not used: theta takes whole minutes in training, where a density's likelihood has no bound.
- The product multiplies the rows' errors, which the rows of a batch share (one network, one level): out of fold the plain product's 90 % interval holds the truth in 71 % of the batches of 20 rows (88 % with 4). One number per row is the
  row's posterior mean, in the middle of the range where revenue is saturated, and a batch's average keeps that bias (out of fold +4.4 min at 5 min, -3.0 at 30 min). And the density is as sharp as the simulator's rows are: nothing in
  it stands for a response that the simulator would not give (see "Plant and simulator").

## The models
All fitted on data.training(), the emulator's 1,600 rows (the other 400 are not opened), by the recipe of learners.train_network: 128-64-32, ReLU, AdamW 1e-3 / 1e-6, batches of 128, at most 200 epochs, 10 % validation rows drawn by the
seed, patience 30, best epoch, CPU. Depth, width and features are the same on both sides and are not varied.
- INV10, the main form. One network g(x, y, theta) -> one number, on learners.features(x, theta) (E's nine inputs, theta among them) and the standardised response y (data.Scale, the frozen network's). The classes are the simulator's 30
  whole minutes: the loss of a row at level k is -log(pi_k e^g(k) / sum_j pi_j e^g(j)), pi = the levels' shares under a uniform law on [1, 30] rounded to minutes (half a share at 1 and 30). So it is a binned softmax whose thirty logits
  come from one network, and r(theta | row) = e^g(theta) / sum_j pi_j e^g(j) is q / pi, the likelihood ratio, at every theta in [1, 30]. Trained with noise on the response: y + 0.10 e, e standard normal, new for every row in every
  minibatch (validation: eight fixed draws). 0.10 is the forward filter's noise floor (v4.4, from simulator rows): the inverse and the forward model then assume the same noise, and what differs is the form alone.
- INV0, the one alternative: the same without noise, the simulator's rows as they are. It assumes that the plant is the simulator, and has no forward counterpart here (a forward likelihood with the simulator's own error scale is v5.23's).
- Ensemble and batch. Five networks of consecutive training seeds are one ensemble; its ratio is the mean of their five r. A batch of N rows: log L(theta) = (1 / T_N) sum_i log r(theta | x_i, y_i), T_N = 1 + (N - 1) rho (its rows count
  as N / T_N). rho = 0 for INV10 and 0.15 for INV0 (T_4 = 1.45, T_20 = 3.85), fixed now by the rule: the largest mean log density at the truth of the out-of-fold batch laws, batches of 4 and of 20 rows weighing the same, rho in 0, 0.05, .., 0.50.
- NAIVE, what was asked: five networks (W, R, M1, M2, Q, y) -> theta in minutes, squared error, no noise. Batch estimate: the mean over its rows of the five networks' mean, cut to [1, 30]; interval: mean +- t(0.95, N - 1) sd / sqrt(N). It
  is not put into the filter: it has no likelihood, and a Gaussian around its mean would be a third model.
- FWD, the forward twin: five networks of E's recipe by recall_nine.networks.fit with the same training seeds (new draws of v5.21's E, the same validation rows as the inverse network of the seed). A: the file in use.
- Five training draws, seeds 54000-54024 in consecutive fives; INV10, INV0, NAIVE and FWD of a draw share its seeds. Everything is scored within a draw; predictions are never averaged beyond the five networks.

## Time, streams, stages (nobody is given a change point; v5.22's units and batches by tools.recall_compare.streams, as frozen for v5.22's stage 1)
- alone: the law of batch t is uniform on [1, 30] x L_t, on recall_grid's 1,201 points; the estimate is its mean. For FWD and A the same with the filter's own L_t = exp(-SSE_t / (2 s_t^2)), s_t^2 = max(0.10^2, smallest SSE_t / N): the
  Bayes estimate of one batch given the forward emulator (v5.22's "constant" at the first batch of a segment).
- free: v5.22's filter without boundaries as it is (tools.recall_compare.particles: 1,024 particles, redraw share 0.25, q 0.4833 min per batch, h 0.02, uniform start, the run's key), with L_t for the emulator's likelihood and nothing else
  changed; the ratio is evaluated at the particles. FWD and A run through v5.22's free itself. The grid filter runs beside (v5.22's limit of 0.02 min on the mean RMSE; beyond it the particle numbers are not used and their readings are unclear).
- Per training draw the four cells {INV10, FWD} x {alone, free}; beside them INV0 (alone, free), A (alone, free), NAIVE (alone). free-q is left out: a second question about filtering.
- PAPER: mode 1 in its order, 60 batches of 20 rows: the headline. R4: 4 rows per batch, every level four times, splits 400, 410, 420 of stream seeds 1080-1082 (particle seed = split id): beside PAPER, never pooled with it; it is the
  other batch size (P20 would be PAPER's rows in another order). MODE0, reported apart: the drift, 60 batches of 20, theta 3-20 min, truth = the mean theta of a batch's rows, which differ by up to 2.5 min (every arm assumes one theta per batch).
- Stage 1: particle seeds 0-2 on PAPER and MODE0, the three R4 streams, all five training draws: the whole table once. Stage 2: particle seeds 3-9 on PAPER and MODE0, run after stage 1 whatever it shows; alone and NAIVE have no particle
  seed. The readings are taken after stage 2; stage 1's table stays beside them.

## Plant and simulator: is there a difference, and what does the inverse model do with one?
- None is known. Both files come from the same Plant Simulation model; the plant's inputs are one corner of the simulator's design (the box W 10-15, R and Q 50-100), its responses show no added noise (the one repeated observation, t = 47
  and 180 of mode 1, agrees to the dollar). A direct check is impossible: no row of the plant shares its input vector with any of the 2,000 simulator rows (checked 2026-12-24, both modes, 0 of 2,400: so no scored row and no repeat of one
  is among the training rows; the code checks it again and stops otherwise). Indirectly there is no sign of one: E's residual on the plant's rows at the true theta (0.06 / 0.12 at 5 / 10 min, 0.01-0.02 from 15 min on) is what the same
  recipe leaves on simulator rows in the box that it has not seen (0.10 at 1-7 min, 0.16 at 8-14, 0.017 at 15-30).
- A shift of the response moves theta by shift / slope for every model alike; no arm here has a discrepancy term. Pilot (held-out simulator rows, 4 rows, levels 10-30 min): shift 0.03: INV0 0.53, INV10 0.61, forward 0.56 min.
- Noise that it was not trained with breaks the inverse model, and its intervals do not widen. Same rows, noise sd 0 / 0.02 / 0.03 / 0.05 / 0.10: INV0 0.16 / 0.24 / 0.49 / 3.2 / 9.2 min, INV10 0.38 / 0.40 / 0.43 / 0.54 / 0.89, forward
  0.32 / 0.36 / 0.40 / 0.52 / 0.86. On artificial responses in PAPER's geometry (A's curve + 0.10 e) INV0 has RMSE 13.4 min with 35 % coverage, INV10 0.66, the forward posterior with A, the true model there, 0.43 (alone) and 0.35 (free).
- So the noise of the responses it will meet has to be in an inverse model's training rows. The simulator's rows hold no replicate (2,000 distinct pairs of inputs and theta): what INV0 learns is how sharply 1,600 rows separate the levels,
  not a noise. INV10 is given the forward filter's assumption. Nothing is fitted, chosen or calibrated on a row of the plant: networks, rho and 0.10 are fixed and hashed before (a freeze record, as in v5.21). Reported without a role: per
  batch the largest mean log ratio, max over theta of (1 / N) sum_i log r, against its out-of-fold distribution on simulator batches of that size; a low value says that the rows agree on no theta.

## Scores, uncertainty, 5 min and a reference
- Per run v5.22's scores.score against the nominal theta: RMSE over all batches (the paper's measure, the headline), at 5 min, over 10-25 min, at 30 min, and by batch since the change (1, 2, 3, 4 and later); MODE0: RMSE, MAE, bias. RMSE
  per run, then the mean over runs, then over draws. Besides, per level, the theta at which the summed log ratio of the level's 200 rows is largest (the inverse model's own target), next to the forward emulators' projected targets.
- Uncertainty, per arm and batch: the central 90 % interval (laws on the grid: recall_grid.exact.ends at 0.05 and 0.95; NAIVE: its t interval; the paper's methods: mean +- 1.645 sd of their particles), whether it holds the truth, its
  width, and the log score = log density per minute at the truth of 0.99 x the law + 0.01 x the uniform law (no batch below -7.97; NAIVE and the paper's methods as normal laws). Reported: coverage, mean width, mean and median log score,
  over all batches, without the first batch after a change, and at 5 / 10-25 / 30 min. Our filter's laws are the grid's here, forward and inverse alike; the particles' weighted 5 % and 95 % points stand beside them.
- 5 min: revenue hardly changes between 3 and 6 min (v5.21's diagnostic). The level stands apart in every table, and every reading is printed a second time for 10-25 min.
- Reference 1, on the scored batches: FWD alone and A alone, the Bayes estimate of a batch given the forward emulator. An inverse model trained with the same noise estimates the same posterior: it can come close to that estimate and
  pass it only where the emulator's curve or its noise scale is wrong.
- Reference 2, if the emulator were right: the plant's inputs with responses A's curve + 0.10 e (40 draws), posterior mean of the batch alone: RMSE 0.56 / 0.09 / 0.30 / 0.34 / 0.47 / 0.60 min at 5 .. 30 min with 20 rows (0.43 over the six
  levels), 0.99 over the six with 4 rows; with noise 0.03: 0.13 and 0.31. No bound at a single level, and none for the plant, whose residual from 15 min on is far below 0.10: a result below it there shows a sharper noise, not a better form.

## Readings, fixed now (descriptive; nothing passes or fails)
D = RMSE of the other arm minus RMSE of the inverse arm, paired by training draw and run (particle seed; on R4 the stream), averaged over the runs of a draw: D_1 .. D_5. v5.22's limits, with the draws as units: clear for one side on a
stream if |mean D| >= 0.05 min, at least four of the five D_j have that sign and |mean D| >= 2 SE (SE^2 = variance of the D_j / 5 + variance over runs of the runs' means / number of runs); level if |mean D| <= 0.02 and 2 SE <= 0.05; else unclear.
1. Inverse against forward, the main reading: INV10 free against FWD free. "The inverse model is better" = clear for INV10 on PAPER and on R4, and not clear for FWD on MODE0. "The forward model is better": the mirror image. Otherwise
   "no clear difference", with the streams' verdicts.
2. The same without the filter: INV10 alone against FWD alone.
3. With against without filtering: free against alone, for INV10 and for FWD separately, per stream and by batch since the change.
4. Against what runs now: INV10 free against free with A, and against the lowest configuration of the paper's methods on the stream (v5.22's stage 1, with A; chosen on the scored runs, in their favour). FWD free against the same two
   stands beside it: where both are ahead, the gain is that of a retrained network (as v5.21's E), not of inverting. No sentence sets an inverse arm against the paper's methods without naming the emulator they ran with.
5. INV0 in the place of INV10 in readings 1, 2 and 4, printed beside them with its own sentence, "trained on the simulator's rows as they are, that is, if the plant is the simulator without noise, ...". It never makes reading 1.
6. NAIVE alone against INV10 alone and against free with A: "one number per row is enough" only if it is level with both or clearly ahead.
7. Uncertainty: the mean log score of INV10 free minus that of FWD free, judged like D with 0.10 per batch in the place of 0.05 min; coverage is called honest between 0.85 and 0.95 without the first batch after a change.
PAPER is one physical stream and R4 a redraw of its rows: "clear" means clear on these 1,200 rows. Nothing is added, dropped or retuned after a network has met a row of the plant.

## Is it fair?
- Equal for all arms: rows, batches, order, the box [1, 30] with a uniform start, no change point, particle seeds, the filter's constants; for INV10 and FWD besides: training rows, features, recipe, training seeds, the noise 0.10.
  On the forward side alone: a noise scale that reads the current batch's responses, and so grows when its rows disagree (MODE0). On the inverse side alone: rho (INV0), from simulator rows.
- The levels. PAPER's and R4's six levels are whole minutes, the values of theta at which every network here (A and E too) was trained; MODE0's are not. Pilot, a level left out of training (5, 10, 15, 20, 25 min; batches of 20): at
  10-25 min the batch estimate moves by at most 0.25 min for every model; at 5 min the bias goes from -1.1 to -2.8 min (INV0), from -1.05 to -3.1 (INV10), from -0.8 to -1.5 (forward). So 5 min on PAPER flatters all of them, the inverse
  model most. Sensitivity without a role: draw 1 of INV10 and of FWD once more, trained with its own seeds but without the 291 rows of these five levels, on PAPER.
- The paper's methods ran with A, whose offset at 15-30 min is known (v5.19-v5.21): what an inverse arm gains over them is never called a gain of the inverse form; reading 1 alone speaks about the form.

## Checks before the scored run (on simulator rows and on v5.22's artificial responses: development stream seeds 9600-9699, split ids from 900)
1. Guards: seeds 1090-1092 and splits 500-529 refused; no test reads a response of the plant; a network meets the plant only if this study's freeze record names it by its digest.
2. No row of the plant has the input vector of a simulator row (both modes, all 2,000 rows); the batches' standardised inputs and responses equal the training transforms' to 1e-6.
3. With the forward likelihood put through the new path the estimates are v5.22's free exactly; alone with FWD or A equals v5.22's constant at the first batch of every segment; A's free equals v5.22's record of the same run where one exists.
4. The ratio: sum_k pi_k r(k) = 1 for every row and network; a batch's law does not depend on the order of its rows; one row with T = 1 returns its own posterior; at whole minutes the ensemble's law is the mean of the five softmaxes.
5. No look-ahead: other responses from batch t + 1 on change nothing up to batch t, exactly; alone reads batch t and nothing else. Particles against the grid: v5.22's limit and its three measures, for the inverse likelihoods as well.
6. The study's own cross-fit (five folds of data.folds, seed 5260; five networks per fold and model, seeds 54100-54124; rows as they are) must put the rule's rho in 0.10-0.20 for INV0 and in 0-0.05 for INV10 (the constants are then used as
   written) and give the pilot's table again within 0.1 min at 10-25 min and 0.3 min at 5 and 30 min for every model: a check against mistakes, not a result.

## Run, time, outputs
- Order: tests; training and cross-fit (simulator rows only), the out-of-fold tables written first; freeze (commit of code, specification, networks and their digests); stage 1; stage 2; tables. Two processes, OMP_NUM_THREADS=1.
- Time (pilot code, this Mac, one thread): a network takes 6-12 s (INV0, INV10), 2 s (forward), 1 s (NAIVE): about 8 min for the 100 networks of the five draws and as much for the cross-fit; a particle run of a stream 8 s per ensemble
  (131 ms for a batch of 20 rows at 1,024 particles), the ratio on the grid 10 s per stream. Stage 1 about 25 min on two processes with the training, stage 2 about 15 min.
- Outputs: per run and batch every arm's estimate, interval ends and log score, the noise scales, the largest mean log ratio; tables.md: one main table per stream (arms x {alone, free}: RMSE over all batches, at 5, over 10-25, at 30 min,
  after a change; coverage, width, log score), the readings with their D_j, the out-of-fold tables, the levels' targets, the times; the manifest with all digests. v5.22's rows are read from its records, not run again (stage 2's E beside FWD).

## Pilot (2026-12-24; simulator rows, five folds grouped by input vector, five networks per fold; batches of rows of one level, each batch alone; scripts and outputs: /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/)
| out of fold | INV0 | INV10 | forward (five networks, nine features, the filter's noise) | NAIVE |
|---|---|---|---|---|
| 20 rows, RMSE at 5 / 10 / 15 / 20 / 25 / 30 min | 1.24 / 0.20 / 0.11 / 0.06 / 0.09 / 0.12 | 1.54 / 0.22 / 0.10 / 0.10 / 0.18 / 0.60 | 1.05 / 0.23 / 0.06 / 0.06 / 0.08 / 0.41 | 4.52 / 0.69 / 1.80 / 1.61 / 0.84 / 3.06 |
| the six levels; 10-25 min: 20 rows, and 4 rows | 0.52; 0.13, and 0.64; 0.26 | 0.69; 0.16, and 1.05; 0.33 | 0.47; 0.13, and 0.75; 0.23 | 2.48; 1.32, and 2.95; 1.73 |
| 90 % interval holds the truth, 20 / 4 rows; mean log score, 20 / 4 rows | 0.96 / 0.94; 0.18 / -0.19 | 0.91 / 0.94; -0.51 / -1.04 | 0.74 / 0.81; -1.25 / -1.45 | 0.29 / 0.74; -4.40 / -2.94 |
Per row: log probability of the true level -1.02 for INV0 (-0.25 at 15-30 min; -2.66 at 1-7 min, where a row says almost nothing), -1.90 for INV10, -2.47 for the forward posterior with noise 0.10; six inputs and y do as well as nine (-1.15,
one network). The rule gives rho 0.15 for INV0 (coverage with 20 rows 0.71 -> 0.96) and 0 for INV10. Where a row says little, small errors of one sign in twenty log ratios decide the estimate: INV10 is 0.6 min low at 30 min, the forward
posterior with the same noise 0.4. A stand-in for the plant (its inputs; responses = a forward twin's curve at every row's theta, no noise: A is off there about as on the plant; the twin's own arm, the true model, says nothing), RMSE alone /
free: PAPER's geometry A 0.80 / 0.77, INV0 0.42 / 0.50, INV10 0.69 / 0.69; R4's A 0.95 / 0.84, INV0 0.65 / 0.56, INV10 1.13 / 1.08; MODE0's A 0.68 / 0.73, INV0 0.86 / 1.09, INV10 0.92 / 1.05 (1.1-1.35 where rows differ by over 1.5 min).
Expected on the plant: FWD at 0.45-0.5 min on PAPER (as E in v5.21), INV0 near it if the plant is the simulator, INV10 near the file's 0.70 (5, 25 and 30 min) and behind the file with 4 rows, NAIVE above 2 min; on MODE0 both inverse forms
behind the forward arms; reading 1 "the forward model is better"; coverage of the inverse intervals 0.65-0.75 as in the stand-in (the file's 0.53-0.62). The pilot's rows come from the whole design, the plant's from one corner of it.

## Amendment (2026-12-25, before any code; consultation 54). It wins where it differs from the text above.
**Smaller.** An exploratory run in one stage: PAPER (headline) with particle seeds 0-2, and R4 (splits 400, 410, 420) as a robustness table; five training draws. Arms: INV0, INV10 and FWD, each alone and free; NAIVE alone; A alone and
free; the grid beside every free arm. Cut: stage 2, MODE0, the projected targets, reference 2, NAIVE's intervals, the leave-levels-out sensitivity (the left-out classes stay in the softmax as negatives, so it does not measure what it
says). The paper's methods are not a reading: their rows of v5.22's stage 1 are printed under the main table if those records exist, with the words "with emulator A".
**INV0 and INV10 stand side by side.** Both are named in every table and sentence. 0.10 is the old emulator's error on held-out simulator rows, not a noise measured at the plant; the pilot cannot tell which assumption fits the plant.
**Readings (descriptive), per stream; PAPER decides, R4 is printed.** D as above, over five training draws.
 1. INV free against FWD free, for INV0 and for INV10. "The forward model is better" without qualification only if clear against both; "the inverse model is better" names the variant.
 2. INV alone against FWD alone.
 3. INV alone against FWD free: can the filter be dispensed with? This is the owner's question; it is printed first, with NAIVE alone against FWD free beside it.
 4. Free against alone inside each model.
 Limits: |mean D| >= 0.05 min and at least four of five draws of one sign = clear; |mean D| <= 0.02 min = level; else unclear. The SD over training draws and the SD over particle seeds are printed apart; the combined SE is withdrawn (it counts
 the interaction twice).
**Wording.** The comparison is one of complete procedures: only the forward side reads its noise scale from the current batch. FWD with the noise fixed at 0.10 (FWD10, alone and free) is added, so that INV10 against FWD10 differs in form only.
The sentence that an inverse model can pass FWD alone only where the emulator is wrong is withdrawn. Between whole minutes the ratio is an interpolation learned by the network; dividing by T_N is empirical tempering, rho is no estimate of a
correlation. It is a historical exploratory evaluation with frozen models: no plant response trains a network, but the plant's inputs and levels were known to the designer and the pilots.
**Cross-validation.** The pilot's batches of 20 rows mixed five folds' networks, which hides the shared error rho is meant for. rho 0.15 and 0 stay as exploratory constants; check 6's thresholds are withdrawn. The study's cross-fit prints batches whose
rows all come from one fold (4 rows; 20 only where a fold has them).
**Coverage** is judged at 5-25 min, without the first batch after a change; 30 min is the edge of the box, which a central interval never holds, and stands apart.
**Named as possible stronger inverse models, not built:** Deep Sets on resampled batches of simulator rows; a mixture density integrated over whole-minute bins. "Cannot be trained" above is too strong for the first: its support in the plant's box is thin.

## Second amendment (2026-12-25, before any run on plant responses; code review)
Where the particle filter of an arm misses the grid by more than 0.02 min in a training draw, the comparisons of that arm in that draw are read on the grid filter for BOTH arms, labelled "grid, not read with particles"; the draw is no longer
called unclear for that reason. Everything else is read on the particles as before. Reading 3 (alone against FWD free) names what it compares: one batch alone with the inverse model against the forward model with the filter.
