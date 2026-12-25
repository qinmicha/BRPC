# v5.22: the paper's methods and ours with two emulators (descriptive)

Status: written 2026-12-23 (Chicago) while v5.21 runs, before any of its scores was read; design from consultation 47. It is run whatever v5.21 shows. No pass/fail rule.

## Question
How much of our lead over B-E, C-E and RRA on the historical PlantSim rows is the filter and recall, how much the information we are given (change points, prior, noise), and does a better emulator change the gap between the methods?
The estimand is the interaction of emulator and filter on historical observations. The rows were used many times and E was chosen after looking at them: every number is optimistic, nothing here is a confirmation.

## Emulators
- A: the frozen file. E: v5.21's twenty ensembles of five, by digest from figs/recall/s21/freeze.json, scored one by one, never averaged in their predictions beyond the five.
- Ac: A with E's clipping of theta to [1, 30] min (sensitivity). E clips theta outside its training range; A extrapolates, and particles of the paper's methods leave the range. The particles' motion is unchanged. The posterior mass
  outside [1, 30] is recorded per batch for every method and emulator.
- The paper's methods get an emulator only through the runner's emulator classes; discrepancy, detector, particles, seeds stay the runner's.

## Streams
PAPER (the paper's own stream, mode 1, 20 rows, original order), P20 and R4: headline, never pooled. R20 and P4: secondary. All but PAPER are s13's redraws (stream seeds 1080-1082, splits 400-429): six splits each for R4 and P20 (the first
two of every stream seed), three each for R20 and P4 (the first of every stream seed), the same for all methods and emulators. Particle seed = split id as in s13; on PAPER particle seeds 0-9.

## Methods and configurations
- B-E, C-E, RRA: detected or true boundaries x prior [3, 21] or [1, 30], noise 0.05; then true boundaries, [1, 30] with noise 0.10 (fixed), and with the adaptive scale s_t^2 = max(0.10^2, smallest SSE/N on the 1,201-point grid),
  computed from the emulator under test, identical for every method.
- Ours (moving grid of v5.17 / v5.21): flat, veto. Constant theta inside a known segment, uniform prior on [1, 30], updated online, no recall. Retrieval fingerprints from A; history, evidence, noise per emulator.
- Secondary, detected boundaries for ours: each paper method's own theta-redrawing alarms (prior [1, 30], noise 0.05), replayed into flat and veto, per emulator and particle seed; restarts of the discrepancy alone are ignored; an alarm acts
  when it is raised, without retrospective correction; scores against the true visits. Known boundaries stay primary for isolating filters.

## Budget
- Endpoints (as published; true boundaries, [1, 30], adaptive noise; ours; constant theta): A, Ac and all twenty ensembles.
- All other cells: A, Ac and every fourth ensemble starting with the first (1, 5, 9, 13, 17); contrasts between endpoints and other cells are recomputed on these five.

## Aggregation and report
- RMSE over all batches of a run, scored per run. PAPER: particle seeds, then ensembles; E's run is paired with A's of the same particle seed; reported are the ensembles' mean, SD and range of the paired gains and, separately, the particle SD
  inside an ensemble; one physical stream stays one stream. Other streams: splits, stream seeds, ensembles. Deterministic grids run once per emulator and stream.
- Also early MAE (n <= 3) at first visits (without the stream's first segment) and at revisits, MAE, and by level, 10-25 min separately.
- For every matched method M: gap G_e = RMSE(M, e) - RMSE(veto, e), split through flat, and the interaction G_E - G_A. The decomposition of published -> matched is given in both orders of boundaries and prior; interacting parts get
  no unique percentage.
- Statements about methods only within one emulator, about emulators only within one method. Our method with E is never set against published numbers as a comparison of methods.
- Kept visible: RRA's Table 1 mean is not reproduced (1.499 against 1.048), B-E's only in the median, the expert-mass caveat of s13.

## Checks before the run
With A the legacy paths must give every saved estimate of s13 exactly, for every method, configuration and stream used here that s13 holds. Networks are admitted by digest. No seed 1090-1092 and no split 500-529.

## What each outcome allows us to say (fixed now, qualified by stream and component)
- Gains alike: a better emulator improves all filters similarly and leaves their order largely as it was.
- Theirs larger: a better emulator reduces the apparent advantage of recall over conventional calibration.
- Ours larger: a better emulator widens the advantage of the filter with recall under matched information.

## Amendment of 2026-12-24 (Chicago), before any run and before any score: the filter is a particle filter again
Decision of the project's owner: a grid does not scale with the number of parameters, so the method keeps the particle filter; the grid is a one-dimensional reference only. Wherever this text says "moving grid" for one of our
arms, the reported arm is now the particle filter below, and the grid is run beside it as a numerical reference without a role.
Particle filter: 1,024 particles, systematic ancestors, unchanged model (q, h). Of every transition a fixed share p = 0.25 of the particles is redrawn uniformly from the box at stratified positions; importance weights h / p for them and
(1 - h) / (1 - p) for the others keep the model exact (evidence and smoother use the weights). Reason: with h = 0.02 the old filter redraws only about 20 of 1,024 particles, so few or none is near a new level; quick diagnostic on
fresh synthetic plant streams (three seeds, unreviewed), RMSE under drift 0.732 old, 0.581 new, 0.579 grid; without boundaries 0.685 / 0.523 / 0.524; with true boundaries all equal. This is a one-dimensional remedy; several parameters
need a proposal that looks at the data and get a study of their own.
The constant-theta posterior stays a grid: it is a reference, not our method.

## Second amendment of 2026-12-24 (Chicago), before any run: nobody is given the change points
Origin: independent review of the whole project of the same day. It looked at the historical rows, so the arms below were chosen with their approximate result known; they describe, they do not confirm. The new headline question is what
every method does when no change point is given; the matched comparison with true boundaries stays as the analysis that isolates the filters.
1. Ours without boundaries, "free": the particle filter of the first amendment (q 0.4833 min per batch, h 0.02, share 0.25, 1,024 particles, uniform start on [1, 30]) run once over the whole stream, no segment, no recall, no veto.
2. "free-q": three such filters with q = 0.05, 0.4833 and 2.0 min per batch; the estimate is the mean of their posterior means weighted by exp(sum of all past log one-step evidences, the current batch included), equal prior weights,
   no forgetting. The same noise scale for all three. Cost three times that of "free"; stated in the report.
   Both also as exact grid references. Particle and grid RMSE of an arm must agree within 0.02 min on the mean over the runs of a stream; otherwise the particle numbers are not used and the report says so.
3. The paper's methods with their own detectors, prior [1, 30]: the published settings (already specified) and this fixed grid, noise 0.05 unless stated:
   C-E: warm-up 1; warm-up 1 with threshold 0.10 and kappa 0.10; warm-up 2; warm-up 1 with noise 0.10. B-E: hazard 1/20; margin 0 with cooldown 0; hazard 1/20 with margin 0 and cooldown 0; the last one with noise 0.10.
   RRA: noise 0.10. Reported per setting; besides, per stream the setting with the lowest RMSE over all runs of that stream. That choice is made on the scored rows and therefore favours the paper's methods; it is said so.
4. Stream MODE0 (the paper's drifting mode, 20 rows, original order, particle seeds 0-9) is added for: free, free-q, and the paper's methods at the published settings with priors [3, 21] and [1, 30]. No segments, visits or
   recall exist there; no arm that needs boundaries runs on it. The truth of a batch is the mean theta of its rows, as in the paper's runner. MODE0 is never called the paper's main setting.
5. Every estimate is scored against the nominal theta (headline, as in the paper) and against the projected target of the emulator under test (the theta that minimises the squared error over all rows of the level; not on MODE0).
6. By batch since the change (first, second, third, fourth and later) for every arm without boundaries.
7. Dropped: the secondary analysis that replays the paper methods' alarms into our filter. It hands our filter their delay and answers no question that item 1 does not answer better.
Emulators of the new cells: A, Ac and ensembles 1, 5, 9, 13, 17. The grid of item 3 runs with A only. Streams of items 1-3: PAPER, P20, R20, R4, P4.
What may be said: on PAPER and P20 the published settings are the paper's own design, and the comparison is direct. On R20, R4 and P4 the published detector is outside its design, so only the best setting is quoted against ours.
No result of items 1-4 is evidence for recall: "free" does not use history.

## Third amendment of 2026-12-24 (Chicago), before any run: corrections of consultation 50
It overrides the second amendment where they differ.
1. Item 7 is withdrawn: the paper methods' alarms replayed into flat and veto stay in, as the only arm that asks whether borrowing helps when the boundaries are detected imperfectly.
2. The paper's methods with their own detectors and prior [1, 30] also run with fixed noise 0.10 and with the adaptive scale of ours, for all three methods, on A, Ac and ensembles 1, 5, 9, 13, 17. For B-E and RRA a constant hazard of 0.02 per
   batch is added as a sensitivity (noise 0.05 and adaptive, A only). The code's own hazard is 1 / (lambda + run length in rows): "1/20" in the grid means lambda = 20.
3. Our particle arms (flat, veto, free, free-q) run with particle seeds 0-9 on PAPER and MODE0, paired with the paper's methods. One convention everywhere: RMSE per run, then the mean over runs.
4. Particle filter against grid: mean RMSE (limit 0.02 min), and besides the RMS difference of the trajectories and the difference in the first batch after a change.
5. For every true change: whether a paper method restarted in that batch, later or never, and the error of the batch in each case. The paper's methods can restart in the alarming batch itself.
6. Wording: with the response-dependent noise scale the evidence is a pseudo-likelihood score, so free-q is adaptive weighting by it. The runner takes the mass of a new expert from the existing experts' predictive likelihoods, the paper's
   Eq. 30 from the new expert's own: the results hold for the authors' published code. The best setting per stream is the lowest over ALL configurations of the paper's methods that ran on it, RRA included.

## Fourth amendment (2026-12-24, before any run of the study): stages
The full design (1,559 jobs, about 31 h on six workers) is not run; nine tenths of it was the paper's methods with twenty retrained ensembles.
Where this section differs from the text above, it wins.

**Stage 1 (about 1 h).** Emulators A and Ac. Change points given to nobody. Ours: free, free-q, the grid beside them. The paper's methods with
their own detector: published, prior, prior fixed, prior matched, the other detector settings. PAPER and MODE0 with particle seeds 0-9, P20 and R4
with splits 400, 410, 420 (the first of every stream seed). Ten seeds on PAPER and MODE0, because the lowest of 24 configurations on three seeds
would be a winner's pick (the paper gives a seed SD of 0.41 for RRA and 0.24 for C-BRPC-E).
**Stage 2 (about 2.6 h).** The same without the other detector settings, with the five ensembles (spec's five); PAPER and MODE0 with seeds 0-2; A
again on the same runs. Run after stage 1 whatever it shows.
**Stage 3 (the rest: twenty ensembles, given boundaries, replay, R20, P4).** Only if stages 1 and 2 end unclear by the rule below, and then as a new
amendment that names the cells needed. The question of the original outcome sentence (does a better emulator help recall more than theirs) belongs to
stage 3 and is not answered before; no sentence of stages 1 and 2 speaks of recall, since free uses no history.

**Rule, fixed now.** D = RMSE of theirs minus RMSE of free, paired by run. Theirs is the lowest configuration of the stream (chosen on the scored
runs, in favour of the paper); on PAPER and P20 also published and prior are printed.
- Clear for one side on a stream: |D| >= 0.05 min, every run has that sign, and |D| >= 2 standard errors over runs.
- Level: |D| <= 0.02 min and 2 standard errors <= 0.05 min. Otherwise unclear.
- Clear overall: PAPER, P20 and R4 give the same verdict under A; under E the mean of the five ensembles gives it too, with at least four of the five on
  that side; free is within 0.02 min of the grid.
- PAPER is one physical stream; its standard error is particle noise only, and the text says so. The three streams are the same factory's rows: "clear"
  means clear on these rows. MODE0 is reported apart and enters no verdict.

**Tables.** Every arm that is given change points is marked so in its name, in every table. On R20, R4 and P4 only the lowest own-detector configuration
stands beside free; the others go to one table at the end. The column Ac - A is printed before any sentence, because clipping at 30 min can handicap the
paper's unbounded particles. "Widens" or "narrows the advantage" is written only when ours is ahead under both emulators.

**Three readings settled (2026-12-25, after the code review, before any run).**
- "The same verdict" in "clear overall" means clear for the same side. Level on every stream is no clear result: overall unclear, and the text says that it is level everywhere.
- Under A the paper's lowest configuration is chosen among all 24, under E among the 12 that run with the ensembles (the other detector settings do not).
  If A's lowest is one of the other settings, E is judged against a weaker candidate, in our favour; the report has to say so beside the overall verdict.
- MODE0 runs published and prior only, as in the second amendment.
Measured times: stage 1 about 1.4 h, stage 2 about 3.0 h on six free workers.
