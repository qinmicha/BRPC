# v5.24 development: results of the design study's small experiments (2026-12-24; revised the same day after consultation 51)

Development seeds only (9600-9779; the independent review's streams 8800-8905 were read, not rerun). Quick and unreviewed by anyone else: every
number is a trend on 2 to 6 streams per cell. Unit of cost: one likelihood evaluation = the simulator at one theta for one batch (a Jacobian
call was counted as two; the parts are given apart in E9). Processor times are from a shared machine and are for orientation only (the
synthetic simulator costs about 1 microsecond per evaluation, so with it the mixture densities, not the simulator, dominate the time).
Code, raw results and the full tables (tables_*.md, written by the sum_*.py scripts) are in the design study's scratch folder, not in
the repository. Added in the revision: intervals and the scoring note in E7, E8 (why the gate quantity is 0.25 in the discrepant
family) and E9 (costs counted apart). The particle arms of E0-E7 have 1,024 stay particles; v524_spec.md now asks for 4,096 (E8).

Exact references used throughout (pfd.py, checked in test_pfd.py):
- tensor grid, d <= 3 (trapezoid masses, separable kernel): 1,201 points (d = 1), 301 per axis (d = 2; 601 changes the means by 2e-11),
  97 per axis (d = 3), for the joint-jump and for the coordinate-jump model;
- any d: the factorised family (every observation informs one coordinate; same information per coordinate as AddSin with dx = d), where the
  joint-jump filter is exactly a mixture over the time of the last jump of products of one-dimensional grid laws. Grid and product form agree to
  1e-8 where both exist (2-D and 3-D, both models, with and without resets);
- the quick diagnostic's streams and its 1-D grid are reproduced bit for bit by pfd.make_stream / GridRef (test t_stream).

## E0. The quick diagnostic checked (tools/diag_particle_jumps.py)

Reproduction: its numbers come out as reported (no change point given; 2 / 3 / 5 parameters: existing 0.145 / 0.249 / 0.315, share 50 %
0.025 / 0.057 / 0.236, tempered 0.025 / 0.035 / 0.075).

What is wrong or missing in it:
1. Two models in one table. `coord` (the existing filter) has coordinatewise jumps, every other arm a joint jump. Computed exactly, the model
   costs little with 20-row batches and much with weak ones: exact coordinate-jump against exact joint-jump RMSE 0.0263 / 0.0259 (d = 2),
   0.0395 / 0.0384 (d = 3), factorised family 0.095 / 0.081 (d = 5) and 0.180 / 0.143 (d = 8); with 4-row batches 0.288 / 0.203 (d = 3).
   The existing filter's loss is almost all SAMPLING: its particle version is 0.152 (d = 2) and 0.257 (d = 3), i.e. 0.150 and 0.254 away
   from the exact filter of its own model. With "all coordinates jump" at probability h^d no particle ever makes the joint move.
2. Costs were not matched: the tempered arm used about 11,000 evaluations per batch, the others 4,096. At 12,288: share 50 % 0.0260 (d = 2),
   0.046 (d = 3), 0.138 (d = 5), 0.57 (d = 8); existing 0.151, 0.240, 0.32, 0.48.
3. The tempered arm is not the filter of the stated model, and RMSE against the truth hides it. At d = 3 it scores 0.0348, BELOW the exact
   filter's 0.0384 (0.051 against 0.065 in the first two batches after a change), while its distance to the exact posterior mean there is 0.020
   against 0.003-0.006 for the importance-sampled arms. Reason: it uses the tempered population with equal weights and the ladder's own evidence
   estimate. The stream's thetas are drawn from [0.3, 2.7]^d, the prior is [0, 3]^d, so an approximation that drops minor modes can beat the
   exact posterior mean against the truth. Its evidence is adaptive (ladder by bisection on the running particles, move scale and
   differential-evolution population from the running particles): consistent, not unbiased. No bias was detectable (mean ratio 0.99 +- 0.02 in
   2-D); the noise is the problem (E1).
4. Noise. Its 3 seeds x 2 repetitions cannot rank the guided arms. Standard deviation of a stream's RMSE between repetitions, tempered arm
   1,024 + 512: 0.001 (d = 3), 0.022 (d = 5), 0.09 (d = 8); between seeds 0.02 at d = 5. The reported 0.075 (1,024) against 0.061 (4,096) at
   five parameters is inside that noise: on 6 seeds both are 0.054. The importance-sampled arms repeat to 0.0001-0.001 at d = 5.
5. Small things: the differential-evolution move draws its two partners by independent permutations, so a particle can be its own partner (the
   proposal is then not symmetric) and all particles move at once from the current population (not a valid Metropolis kernel for a single
   particle); both are of order 1 / M and immaterial next to 3-4. The arms `strat`, `alloc`, `blind` and the grid are right.

Corrected table (no change point given, AddSin with 20 rows, 6 seeds x 2 repetitions, d = 8: 4 seeds; RMSE over all scored batches; in
brackets the RMS distance to the exact mean of the arm's own model; evaluations per batch):

| | d = 1 | d = 2 | d = 3 | d = 5 | d = 8 |
|---|---|---|---|---|---|
| exact, joint jump | 0.0207 | 0.0259 | 0.0384 | none | none |
| exact, coordinate jumps | 0.0207 | 0.0263 | 0.0395 | none | none |
| existing (coordinate jumps), 4,096 | 0.0214 [0.005] | 0.152 [0.150] | 0.257 [0.254] | 0.333 | 0.516 |
| joint, share 50 %, 4,096 | 0.0207 [0.001] | 0.0267 [0.006] | 0.057 [0.041] | 0.218 | 0.635 |
| joint, share 50 %, 12,288 | 0.0207 | 0.0260 [0.003] | 0.046 [0.020] | 0.138 | 0.572 |
| tempered as in the diagnostic, 1,024 + 512 (7-12k) | 0.0207 | 0.0260 [0.002] | 0.0348 [0.008] | 0.054 (sd 0.022) | 0.24 (sd 0.09) |
| the same, 4,096 + 2,048 (29-47k) | 0.0206 | 0.0259 | 0.036 [0.008] | 0.054 | 0.15 |
| guided, optimiser > profile mixture, 1,024 + 512 (3.6k) | 0.0207 [0.001] | 0.0259 [0.002] | 0.0376 [0.003] | 0.0539 (sd 0.0005) | 0.126 (sd 0.018) |
| guided, optimiser > profile mixture, 1,024 + 2,048 (10.7k) | 0.0207 | 0.0259 | 0.0378 [0.003] | 0.0535 | 0.101 |
| guided, optimiser > t mixture, 1,024 + 2,048 (18k) | 0.0207 | 0.0259 | 0.0385 [0.003] | 0.0536 | 0.099 |
| guided, tempered pilot > kernel mixture, 1,024 + 2,048 (15-24k) | 0.0207 | 0.0259 | 0.0383 [0.003] | 0.0536 | 0.109 |

With true boundaries given, the guided arms equal the exact filter (d = 3: 0.0376-0.0383 against 0.0384, distance to the exact mean 0.003);
the blind restarts are 0.02 from it at d = 3 and fail beyond (share 50 % with 4,096: 0.20 at d = 5, 0.65 at d = 8; guided 0.054 and 0.13).

## E1. Jump proposals on single batches (item 3)

Target: the jump posterior U L_t of one batch and its evidence B_t. 6 batches x 24 repetitions per cell; error of log B^ against the reference
(grid for d <= 3, exact for the factorised family, two very large runs of different proposals otherwise). Standard deviation of log B^,
median over the batches (share of runs off by more than 1 nat); AddSin, 20 rows:

| proposal | evaluations | d = 1 | d = 2 | d = 3 | d = 5 | d = 8 |
|---|---|---|---|---|---|---|
| blind, stratified | 16,384 | 0.000 | 0.20 | 0.75 (15 %) | 3.8 (85 %) | 4.6 (99 %) |
| tempered SMC, raw output (the diagnostic's), 1,024 | 12-21k | 0.056 | 0.13 | 0.37 (1 %) | 1.4 (49 %) | 2.9 (85 %) |
| tempered pilot (subspace moves) > kernel mixture, 2,048 | 14-23k | 0.016 | 0.026 | 0.034 | 0.047 (1 %) | 0.88 (19 %) |
| optimiser > t mixture, 2,048 | 17k | 0.011 | 0.016 | 0.022 | 0.039 | 0.18 (4 %) |
| optimiser > t mixture, 512 | 4.3k | 0.023 | 0.032 | 0.049 | 0.071 | 1.7 (28 %) |
| Gibbs pilot on additive tables > profile mixture, 2,048 | 9-17k | 0.007 | 0.009 | 0.012 | 0.021 | 0.046 |
| the same, 512 | 2-4k | 0.018 | 0.020 | 0.027 | 0.040 | 0.075 (1 %) |
| optimiser > profile mixture through 8 centres, 2,048 | 9.7k | 0.016 | 0.016 | 0.021 | 0.051 (1 %) | 0.44 (8 %) |

- Every importance-sampled proposal is unbiased as far as it can be measured (mean B^ / B within two standard errors of 1 wherever fewer than
  5 % of the runs are far off; where a mode is missed the mean stays below 1 in a finite run although the estimator is unbiased: the missing
  mass sits in rare large weights of the uniform share).
- The raw tempered output has the SAME population as the tempered pilot; what fails is its evidence and its equal weights, not its mode
  finding. That answers the question about the five-parameter noise: the jump's mass h B^ is wrong by a factor exp(1.4) from run to run
  (typically too low), so the same stream jumps or not by chance.
- Factorised family (exact reference), d = 8: profile mixture 0.013-0.04, optimiser > t mixture 0.17, tempered pilot > kernel mixture 0.34,
  raw tempered 1.7.
- Weak batches (4 rows): the jump posterior is wide, blind sampling is good again and the narrow mixtures lose. d = 5: blind 0.07 at 16k
  evaluations, profile mixture 0.10 at 9k, optimiser > t mixture 0.17 at 16k; d = 8: blind 0.08, profile 0.29, t mixture 0.61. An adaptive
  uniform share chosen from the optimiser's blind screen was tried and did not help; a fixed larger share is the simple remedy.
- Gradient moves (MALA pilot > kernel mixture) cost twice per move and were not better than the subspace differential-evolution pilot at equal
  evaluations (d = 8: 0.19 at 55k against 0.16 at 43k with six moves; d = 5: 0.038 at 53k against 0.039 at 40k). Full-space moves
  (differential evolution without subspaces, random walk with the population covariance) lose from 8 dimensions on (0.45-2.7 against
  0.33-0.82 for the subspace version on the same four batches at equal cost).
- Equal time: with the 1-microsecond simulator the kernel and t mixtures spend most of their time in their own density (2,048 draws, 256
  components: 100-170 ms a batch at d = 5-8), the profile mixture 28-190 ms; an emulator of 20 microseconds or more per evaluation reverses
  that, and then the evaluation counts above are the costs.

## E2. The filters on streams, against the exact filter

Corrected table in E0. Beyond it:
- Factorised family, 20 rows, no change point (exact reference; RMSE [distance to the exact mean], log evidence of the 96-batch stream minus
  the exact one):

| | d = 5 | d = 8 |
|---|---|---|
| exact, joint jump | 0.0814 | 0.1433 |
| optimiser > profile mixture, 1,024 + 512 | 0.0819 [0.008], -1.4 +- 1.6 | 0.158 [0.069], -63 +- 22 |
| Gibbs pilot > profile mixture, 1,024 + 512 | 0.0817 [0.009], -3.4 +- 3.1 | 0.149 [0.048], -39 +- 26 |
| optimiser > t mixture, 1,024 + 2,048 | 0.0810 [0.008], -1.3 +- 2.3 | 0.207 [0.146], -141 +- 50 |
| tempered as in the diagnostic, 1,024 + 512 | 0.126 [0.090], -23 +- 12 | 0.334 [0.307], -426 +- 75 |
| joint, share 50 %, 12,288 | 0.237 [0.219], -293 | 0.61 [0.59], -1,738 |

  Up to five parameters the guided filter with 3,600 evaluations per batch IS the exact filter for practical purposes; at eight a gap stays in
  the batches after a jump although the jump evidence is accurate. E3 is about that gap.
- Weak batches (4 rows). d = 3 (grid): exact 0.2025; every joint-jump arm is 0.20-0.22 and 0.03-0.07 from the exact mean, the share 50 % as
  good as the guided ones. d = 5, factorised: exact 0.440; NO arm is closer than 0.25 to the exact mean (RMSE 0.46-0.62): with four rows for
  five parameters the posterior stays multi-modal over many batches and 1,024-4,096 particles lose modes. A flat filter in that regime is not a
  trustworthy reference with any arm tried here.
- Regime-stratified form (lag 4) against the pooled one with the same weak proposal (t mixture, 512): distance to the exact mean 0.029
  against 0.052 (factorised d = 5); no difference where the proposal is good.

## E3. The young regime refreshed from a two-batch sample (v524_derivation.md, 5b)

Factorised family, d = 8, 3 seeds x 2 repetitions, no change point given, exact RMSE 0.1433:

| arm | evaluations per batch | RMSE | distance to the exact mean: all / first two / later | log evidence error |
|---|---|---|---|---|
| pooled, 1,024 + 512, profile mixture | 3,600 | 0.152 | 0.052 / 0.090 / 0.040 | -38 +- 21 |
| the same with the two-batch refresh | 9,700 | 0.146 | 0.019 / 0.036 / 0.013 | -3.0 +- 2.4 |
| more particles instead: 4,096 + 2,048 | 13,900 | 0.149 | 0.043 / 0.066 / 0.036 | -19 +- 13 |
| more particles instead: 16,384 + 2,048 | 26,700 | 0.145 | 0.033 / 0.060 / 0.024 | -14 +- 8 |

At d = 3 and 5 the refresh changes nothing (the pooled filter is already within 0.003-0.008 of the exact mean). On AddSin d = 8 (no exact
reference) 2 seeds do not separate the arms (0.09-0.13).

## E7. Stored regimes in the jump part: prior against proposal; the birth in the sharp and in the discrepant case

Streams of the review's design with our seeds (5 regimes x 3 visits x 10 batches, 20 rows, dx = 6, d = 8: dx = 8; no change point given unless
the arm is a restart), 6 streams x 2 repetitions per cell at d = 3 and 5, 4 streams elsewhere. Arms (pfd3.py): R2 = restart at the true
change points by the guided jump sample; R3 = oracle regime identity; G0 = guided filter, no memory; GP = memory as proposal (density-corrected,
target unchanged); GM = memory as prior (m = 1/2), same jump sample and particle numbers; R1, V1, V2 = the review's tempered restart, memory
with trigger birth, memory with small birth, run through the review's own code. Ratios of RMSE in the first two batches after a change, to R2;
"median" is the median of the per-stream ratios.
Scoring as in pfd3.score_rec: the stream's first segment is left out; "first visits" are the later first visits, "returns" the returns,
never pooled with each other. Two things differ from what v524_spec.md now fixes: R3 restarted from 1,024 stored particles while GM
holds 256 atoms per cloud, and G0 and GM did not share their jump samples (equal seeds, but the generators part at GM's first store).

| rows | d | case | first visits: G0 | GM (median; streams worse by > 10 %) | returns: G0 | GM (median; streams better) | GP / G0 at returns | R3 (oracle regime identity) | review R1 first; return | V1 first; return | V2 first; return |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 1 | sharp | 1.00 | 1.04 (1.09; 2/4) | 1.02 | 0.94 (0.96; 3/4) | - | 0.86 | - | - | - |
| 20 | 2 | sharp | 1.00 | 1.02 (1.02; 0/4) | 1.01 | 0.81 (0.84; 4/4) | - | 0.80 | - | - | - |
| 20 | 3 | sharp | 1.02 | 1.04 (1.00; 1/6) | 1.02 | 0.73 (0.70; 6/6) | 1.00 | 0.73 | 1.00; 1.00 | 2.00; 0.76 | 1.05; 0.74 |
| 20 | 5 | sharp | 0.96 | 0.97 (0.99; 1/6) | 1.02 | 0.42 (0.60; 6/6) | 1.05 | 0.42 | 0.87; 1.35 | 0.69; 0.42 | 1.99; 0.42 |
| 20 | 8 | sharp | 1.01 | 1.04 (1.10; 2/4) | 1.18 | 0.21 (0.22; 4/4) | - | 0.19 | - | - | - |
| 20 | 3 | discrepant, the review's oracle noise scale | 0.89 | 0.84 (0.88; 1/6) | 0.86 | 0.34 (0.34; 6/6) | 0.97 | 0.10 | 1.00; 1.02 | 1.07; 0.41 | 0.86; 0.31 |
| 20 | 5 | discrepant, oracle noise scale | 1.01 | 1.04 (0.99; 2/6) | 0.91 | 0.45 (0.38; 6/6) | 1.04 | 0.32 | 1.16; 1.05 | 1.26; 0.85 | 0.96; 0.57 |
| 20 | 3 | discrepant, the project's adaptive noise scale | 0.96 | 1.07 (1.01; 3/6) | 0.96 | 0.63 (0.55; 6/6) | 0.99 | 0.29 | 0.97; 1.06 | 1.11; 0.59 | 1.09; 0.66 |
| 20 | 5 | discrepant, adaptive noise scale | 1.04 | 0.98 (0.96; 2/6) | 1.00 | 0.54 (0.49; 6/6) | 0.99 | 0.18 | 1.22; 1.05 | 1.21; 0.77 | 1.07; 0.50 |
| 20 | 3 | sharp, near-returns (0.10 in every coordinate) | 1.01 | 1.01 (1.02; 0/4) | 1.00 | 1.03 (1.02; 2/4) | 1.01 | 1.16 | 1.00; 1.00 | 1.59; 1.15 | 1.02; 1.08 |
| 20 | 5 | sharp, near-returns | 0.99 | 0.97 (0.96; 0/4) | 0.97 | 0.46 (0.47; 4/4) | 1.00 | 0.52 | 1.02; 1.15 | 2.27; 0.57 | 2.67; 0.48 |
| 4 | 1 | sharp | 1.29 | 1.60 (1.69; 3/4) | 1.20 | 1.11 (0.91; 2/4) | - | 0.34 | - | - | - |
| 4 | 3 | sharp | 1.03 | 1.03 (0.98; 1/4) | 1.09 | 0.55 (0.44; 4/4) | - | 0.10 | - | - | - |
| 4 | 5 | sharp | 1.06 | 1.13 (1.12; 2/4) | 1.05 | 0.51 (0.53; 4/4) | - | 0.11 | - | - | - |

The decisive ratios with paired 95 % bootstrap intervals over the streams and, in brackets, the range when one stream is left out
(tables_mem_boot.md; 6 streams a cell, 20 rows):

| d | family | later first visits: GM / R2 | GM / G0 | returns: GM / R2 | GM / G0 |
|---|---|---|---|---|---|
| 3 | sharp | 1.04 [1.00, 1.12] (1.00-1.06) | 1.02 [0.96, 1.12] (0.98-1.06) | 0.73 [0.68, 0.79] (0.71-0.75) | 0.72 [0.67, 0.78] (0.70-0.73) |
| 5 | sharp | 0.97 [0.95, 1.02] (0.97-0.98) | 1.01 [1.00, 1.08] (1.00-1.04) | 0.42 [0.32, 0.62] (0.39-0.47) | 0.41 [0.31, 0.61] (0.38-0.47) |
| 3 | discrepant, adaptive noise | 1.07 [0.78, 1.23] (0.92-1.13) | 1.11 [0.88, 1.29] (0.96-1.16) | 0.63 [0.45, 0.76] (0.55-0.66) | 0.65 [0.46, 0.83] (0.55-0.69) |
| 5 | discrepant, adaptive noise | 0.98 [0.87, 1.08] (0.94-1.01) | 0.94 [0.88, 0.98] (0.92-0.96) | 0.54 [0.41, 0.68] (0.49-0.58) | 0.55 [0.40, 0.68] (0.48-0.59) |

At first visits GM / R2 hides part of what the memory costs where the filter without change points is better than the restart: in the
discrepant three-parameter family G0 / R2 is 0.96 and GM / G0 1.11. With 4 rows GM / G0 at first visits is 1.24 [1.06, 1.45] at one
parameter and 1.07 [0.98, 1.12] at five. Six streams decide none of the first-visit ratios in the discrepant family.

What it says:
1. Prior against proposal. Memory as a density-corrected PROPOSAL changes nothing (GP / G0 at returns 0.97-1.05; its distance to the exact
   flat mean at d = 3 is G0's, 0.004-0.005). All of the gain at a return belongs to memory as PRIOR. The review's reading "proposal" was a
   naming slip; its code is the prior (a7_pf.py lines 120-145: weights (component mass) / (share of draws), no division by the archive
   density), as consultation 50 says.
2. Size. With 20 rows the return error of GM against the restart is 0.94, 0.81, 0.73, 0.42, 0.21 at 1, 2, 3, 5, 8 parameters, and GM
   is level with the oracle regime identity there (0.86, 0.80, 0.73, 0.42, 0.19). So the gain is small in one dimension and large from five on:
   borrowing does gain more with several parameters (development streams; the restart's return error grows with d, the memory's stays at
   the steady level 0.02-0.05). At three parameters it is 27 %, the review's "67 %" was its stream 8804 (in its log: restart 0.2427 there;
   without it 0.0415 against 0.0306). Under discrepancy the gain is 37-46 % with the project's noise rule and 55-66 % with the review's
   oracle scale, i.e. the oracle scale flatters it, and with the project's rule GM covers only 52-55 % of the way from the restart to
   the oracle regime identity (a reference, not a bound: at near-returns GM is the better of the two).
3. First visits, the stop rule's quantity. GM against the restart: 1.04 and 0.97 (sharp, d = 3, 5), 1.07 and 0.98 (discrepant, adaptive
   noise). Inside 10 % everywhere at 20 rows, but the discrepant three-parameter cell has 3 of 6 streams individually worse by more than
   10 %, and the ratio's standard deviation over streams (bootstrap) is 0.12 there with 6 streams, about 0.07 with 16: that cell decides
   the rule and needs more streams. The review's variants fail as it reported: the trigger 2.00 (sharp, d = 3) and 1.07-1.26 under
   discrepancy, the small birth 1.99 (sharp, d = 5).
   With 4 rows the memory prior LOSES first visits: 1.60 at one parameter (five levels in one dimension are confusable with 4 rows), 1.13
   at five.
4. The restart is not a bound for a filter without change points when batches are weak: with discrepancy the exact flat filter without
   change points (d = 3: first visits 0.484, returns 0.444) is as good as or better than the exact restart (0.498, 0.473).
5. Pooled RMSE in the first two batches is ruled by single streams (sharp, d = 5: guided restart 0.114 pooled, 0.064 per-stream median,
   0.246 worst stream; the review's trigger arm "beats" the restart there, 0.69, by that one stream). Hence medians and counts beside every
   pooled number.
6. Near-returns of 0.10: no gain and no harm at three parameters (1.03), still a large gain at five (0.46).
7. Cost: G0 3,500 evaluations per batch, GM 4,100-5,000 (256 per stored cloud); the review's small-birth arm 4,500-7,400, its trigger arm
   2,300-2,900, the tempered restart 3,600-5,900.

## E4. Smoothing of a closed segment (v524_derivation.md 7): the present smoother against the two-filter smoother

Segments of 12 batches with true boundaries, flat start, 1,024 + 1,024 particles, profile-mixture jump samples shared by the forward and
the backward filter; exact smoothed means from the tensor grid (d <= 3) and from the product form (factorised family); 2 seeds x 4
segments x 2 repetitions. Effective particles of the stored cloud (median) and RMS error of its mean against the exact smoothed mean:

| | batch 0 of the segment | batch 1 | batch 3 | batch 6 | batch 11 |
|---|---|---|---|---|---|
| d = 3, present (FFBSm) | 402; 0.003 | 109; 0.003 | 223; 0.002 | 189; 0.002 | 200; 0.003 |
| d = 3, two-filter | 202; 0.003 | 169; 0.004 | 173; 0.002 | 196; 0.003 | 358; 0.002 |
| d = 5, present | 39; 0.015 | 6; 0.019 | 70; 0.007 | 48; 0.007 | 111; 0.005 |
| d = 5, two-filter | 129; 0.007 | 67; 0.007 | 59; 0.007 | 98; 0.005 | 101; 0.007 |
| d = 8, present | 3; 0.047 | 2; 0.051 | 18; 0.032 | 24; 0.013 | 96; 0.011 |
| d = 8, two-filter | 79; 0.011 | 17; 0.036 | 23; 0.023 | 27; 0.025 | 2; 0.053 |
(the exact smoothed mean is 0.03-0.04 from the truth at every position)

- Up to three parameters both are fine. From five on the present smoother fails exactly at the entrance batches (the first batches of a
  segment): 6-39 effective particles at five parameters, 2-3 at eight (every run below 20), and at eight its error (0.05) is larger than
  the error of the exact smoothed mean against the truth (0.04): the stored cloud is then noise. Backward SAMPLING uses the same filter
  clouds and inherits this; the quadratic cost was never the limit at 1,000-2,000 particles.
- The two-filter smoother repairs the first batch (no combination needed there: 79-129 effective particles, error 0.007-0.011) and is the
  mirror image at the end, so each batch should take the side that has seen more batches. In the middle of an eight-parameter segment both
  sides hold only 10-30 effective particles at this size.
- A free check falls out: the forward and the backward filter must give the same evidence. Median difference 0.07-0.2 nats (d <= 3),
  0.5 (d = 5), 5.4 (d = 8): the young-regime gap of E3 again.
- The memory of E7 stores the posterior before the jump, i.e. the END of a regime, and needs no smoother at all.

## E5. The veto's evidence ratio rho_n = Z_n(H) / Z_n(U), n = 1..6 (v524_derivation.md 6)

H = a truncated Gaussian product with sd 0.04 (a stand-in with a known density, so an exact ratio exists: tensor grid for d <= 3, product
form for the factorised family): right (0.02 from the segment's theta), near (0.12 away in every coordinate), wrong (a random point).
2 seeds x 5 segments x 2-3 repetitions per cell, 20 rows. Error of log rho^ against the exact value: median (standard deviation, values
clipped to +-20), at n = 1; share of wrong decisions (rho > 1/3) over n = 1..6:

| | d = 3 | d = 5 | d = 8 |
|---|---|---|---|
| right history: existing construction (two filters, blind flat start), 4,096 | +0.7 (2.0) | +12.1 (7.1) | +12.0 (6.7) |
| the same, 65,536 | +0.02 (0.43) | +1.7 (3.1) | +3.9 (5.0) |
| shared components, 1,024 + 1,024, profile-mixture jump sample | 0.00 (0.03) | +0.01 (0.04) | -0.01 (0.05) |
| WRONG history let through: existing, 4,096 / 65,536 | 18 % / 19 % | 53 % / 26 % | 26 % / 28 % |
| wrong history let through: shared components | 0 % | 0 % | 0 % |
| near history, n = 1: shared, atoms of H only | -0.01 (0.31) | -0.02 (0.64) | -0.13 (0.53) |
| near history, n = 1: shared, H with a density, balance heuristic | -0.03 (0.12) | -0.02 (0.30) | +0.03 (0.47) |
| near history, n = 1..6: the same | +0.02 (0.30) | -0.01 (0.93) | +0.7 (4.8) |
| near history, n = 1..6: one particle system with per-particle history shares | +0.03 (0.63) | +1.5 (2.8) | +12 (5.7) |

- The existing construction divides two blind estimates. From three parameters on its flat evidence is too low in the typical run, so the
  ratio is too HIGH (by 2 to 12 nats at five parameters) and a wrong history passes the veto in 18-53 % of the queries, also with 65,536
  query particles. In one dimension it is fine (error 0.00 +- 0.01), which is where it was validated.
- Shared components (one jump sample per batch for both worlds, the history-born and the uniform-born first component filtered apart)
  remove both: 0.00 +- 0.05 at the first batch for a right history, no wrong history let through, at 8,500 evaluations per batch against
  131,072.
- A history that sits beside the data needs a density: its atoms alone rarely fall where the likelihood is. With the balance heuristic over
  the draws of H and of the jump proposal (pfd2.veto_strat_bal, unbiased: 1.005 +- 0.004 in a 2-D check) the first-batch noise halves.
  After several batches the two components' evidences drift apart (0.9 at five parameters over n <= 6; at eight the young-regime gap of E3
  shows, +0.7 +- 4.8); of the queries whose exact log rho is within 3 of the threshold, 29 % are still decided wrongly at five parameters.
- Carrying the two worlds in ONE particle system with a history share per particle (attractive on paper: no ratio of two estimates) is worse
  from five parameters on: after a few resamplings few first-batch ancestors are left and the share is biased up (+1.5, +12). Not recommended.
- 4-row batches (d = 3, and d = 5 factorised): every estimator is within 0.1-0.4; the blind one with 65,536 particles is adequate there.

## E8. Why the gate quantity is 0.25 in the discrepant three-parameter family (found before any limit was touched)

The draft's gate asked: RMS distance of the guided filter's mean to the exact mean without change points <= 0.25 x the exact filter's RMSE
against the target. In E7 it is 0.09 in the sharp families but 0.265 (G0) and 0.273 (GP) with discrepancy and the project's noise rule at
three parameters (0.375 with the review's oracle scale): a miss in development, as consultation 51 found. The cause was looked for on
the same six development streams, fresh random numbers, three repetitions (diag_gate.py, tables_gate.md); exact filter 0.304 against
the target:

| what was changed | RMS distance to the exact mean | relative to the exact RMSE |
|---|---|---|
| reference grid: 65 / 97 / 129 points per axis against 161 | 0.0090 / 0.0029 / 0.0009 (near a box edge 0.0047 / 0.0015 / 0.0005) | 0.03 / 0.01 / 0.003 |
| G0 as in E7: 1,024 stay particles, 512 jump points, profile mixture with 128 cells | 0.077 | 0.253 |
| profile mixture with 256 cells | 0.082 | 0.268 |
| 2,048 jump points | 0.076 | 0.249 |
| Student-t mixture, 2,048 jump points | 0.078 | 0.256 |
| 4,096 stay particles (512 / 2,048 jump points) | 0.047 / 0.050 | 0.156 / 0.164 |
| 16,384 stay particles | 0.029 | 0.096 |
| 65,536 stay particles | 0.018 | 0.058 |

- Not the reference: 97 points per axis are 0.003 from 161, 0.002 where the exact mean is within 0.3 of a box edge (5 % of the batches).
- Not the jump proposal: its evidence on single batches is -0.002 +- 0.027 nats from the grid's, and twice the cells, four times the
  points or another mixture family move nothing.
- The number of stay particles: the distance falls as M^(-1/2). With the noise scale inflated by the discrepancy (0.56 instead of 0.2)
  the likelihood of a batch is weak, the posterior stays wide and many-moded for many batches, and 1,024 particles carry its mean with an
  error of a quarter of the exact filter's own error. Most of it is variance between repetitions (the average of three repetitions is
  0.054 from the exact mean, against 0.077 for one); against the target it costs 3 % (0.313 against 0.304). It is the weak-batch effect
  of E2 (4 rows, three parameters: 0.03-0.07 on 0.20).
- The sharp family for comparison (two streams, two repetitions; exact RMSE 0.031; the 97-point grid is within 0.00001 of the 161-point
  one there): distance in the later batches of a segment 0.0025, 0.0013, 0.0006, 0.0004 with 1,024, 4,096, 16,384, 65,536 stay
  particles; in the first two batches after a change 0.0025-0.004 whatever the stay particles and 0.0014 with 4,096 jump points instead
  of 512. So there too the distance is Monte Carlo error, of the stay part later in a segment and of the jump sample at its start.
- Consequence drawn in v524_spec.md: the limit stays 0.25; the stay part gets 4,096 particles in every arm of ours (0.16 here; reason:
  the measured M^(-1/2) law, the same for every family and arm); and the gate also asks that 16 times the stay particles with 8 times
  the jump points at least halve the distance, which is the actual test of "the model's filter" (stay particles alone: 0.37 here).

## E9. Costs counted apart (per batch, guided filter with the profile mixture, 512 jump points)

| part | calls | note |
|---|---|---|
| forward simulator calls | 256 (screen) + 512 (weighted draws) + stay particles (1,024 in E0-E7; 4,096 in the specification) | memory as prior adds 256 per stored cloud |
| Jacobian calls (with residuals) | 832 = 64 starts x (1 + 12 Levenberg-Marquardt steps) | counted as two evaluations each in the tables above |
| profile construction | this additive family: 128 table rows + at most 64 centre evaluations | a simulator without additive structure: up to 64 x d x 128 forward calls (24,576 at d = 3, 40,960 at d = 5), or 8 x d x 64 with the 8-centre variant of E1 |
| noise rule (discrepant family) | one min-SSE search per batch, shared by all arms | dim_screen.min_sse |

So the "3,600 evaluations per batch" of E0-E3 is a cost in THIS family: 1,792 forward calls, 832 Jacobians counted double, and about 190
for the tables. For a simulator whose one-dimensional profiles are not cheap the profile mixture is not the cheap arm; the Student-t
mixture (17,000-18,000 evaluations with 2,048 points, E1) is the one to count on there, and it is weak at eight parameters.
