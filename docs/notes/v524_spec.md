# v5.24 specification: particle filter with a guided jump part and stored regimes, several calibration parameters

Status: revised 2026-12-24 (Chicago) after consultation 51, which reviewed the draft committed the same day; this text replaces that draft.
From the design study (v524_derivation.md, v524_development.md) and the independent review of the same day (not in the repository;
consultation 50, section 3). Seen so far: development streams 9600-9779 (ours) and 8800-8905 (the review's). Nothing has been run on the
study's seeds. v5.12, its companion, v5.22 and v5.23 are untouched; new code goes outside calib/ (tools/recall_multi/).

## Why
1. The filter. With several parameters the existing filter is far from its own model (3 parameters, no change point given: RMSE 0.257 against
   0.0395 for the exact filter of that model), the fixed share that repairs one dimension stops working from three (0.057 against 0.038) and
   fails at five (0.22), and the tempered proposal of the quick diagnostic is neither exact nor stable (its jump evidence varies by 1.4 nats at
   five parameters). A jump sample drawn by importance sampling from a frozen mixture is exact and reaches the exact filter up to five
   parameters (v524_development.md E0-E3).
2. The memory. The review found that stored regimes in the jump part cut the error at a return by 42-67 % against a restart that is given the
   change points. Its code changes the MODEL (the jump law becomes (U + M_t) / 2), so that is the gain of a history-dependent
   recurrent-regime prior, not of a proposal, and its size rested on few streams (without its stream 8804 the three-parameter return error
   is 0.0415 against 0.0306, not 0.094 against 0.031). Development here: against the same filter without memory the return error is
   0.72 [0.67, 0.78] at three parameters and 0.41 [0.31, 0.61] at five (sharp), 0.65 and 0.55 with discrepancy (E7).
   Its two birth variants each fail one case (trigger: never fires under strong discrepancy; 256-particle birth: too coarse when sharp).
The study asks, in this order: is the filter the stated model's filter; does it keep first visits as good as a restart without being told
the change points; what does memory add as a prior, and what as a mere proposal; how does that compare with the paper's code.

## The filter under test (fixed before the run; formulas in v524_derivation.md)
- Model: theta_t | theta_{t-1} ~ (1 - h) K + h J_t, K the truncated step (q = 0.05 of the range / 3), h = 0.02, a JOINT jump;
  J_t = (1 - m) U + m M_t, M_t = equal mixture of the stored clouds, each moved once by K. m = 0: flat model. m = 1/2: memory as prior.
- Stay part: 4,096 particles, systematic ancestors. (The draft had 1,024. Reason for the change, found before any study run: in the
  discrepant three-parameter family the RMS distance to the exact mean was 0.25 of the exact filter's RMSE with 1,024, 0.16 with 4,096,
  0.10 with 16,384, 0.06 with 65,536: the Monte Carlo error of the stay part, proportional to M^(-1/2). Neither the reference grid
  (97 against 161 points per axis: 0.003, near the box edges 0.002) nor the jump proposal (256 cells, four times the points, another
  mixture family: no change; jump evidence -0.002 +- 0.03 nats) contributes. v524_development.md E8.)
- Jump part: once per batch a properly weighted sample of 512 points for U L_t: explorer = Levenberg-Marquardt from the best 64 of 256
  stratified points (simulator Jacobian), frozen proposal = coordinate-profile mixture through its end points (at most 64 centres, 128
  cells per coordinate, 5 % uniform), weights U L_t / q_t. It is drawn from a generator of its own, indexed by stream, batch and proposal,
  so every arm with the same proposal uses the SAME sample of a batch; an arm with another proposal (GP) draws its own.
  Second proposal, reported without a role in the decisive cells: Student-t mixture at the end points (2,048 points).
- Memory (both uses): a cloud = 256 atoms of the posterior BEFORE a batch in which the jump part takes more than half of the posterior mass;
  it is used from the next batch on; a new cloud replaces those whose mean is within 0.15 (largest coordinate difference); at most 24.
  as PRIOR: each cloud's atoms, moved once by K, weighted by L_t, with mass h m / (number of clouds); the uniform part has mass h (1 - m).
  as PROPOSAL: m = 0; the clouds' means are added as profile centres with share 0.3; the weight divides by the whole mixture density.
- No eps, W, veto or given boundary in these arms. Their constants (m, equal cloud weights, the storing rule, 0.15, 24, 256) are fixed
  here and not tuned afterwards.
- What is claimed of it. Flat model, also with memory as proposal: every step is properly weighted given the past, so the product
  evidence is unbiased; its logarithm, normalised estimates and ratios are consistent only. Memory as prior: every step is properly
  weighted GIVEN the archive, but the archive is built from the run's own particles, so no unbiased evidence of a fixed model is
  claimed for the stream; it is a history-dependent transition that can reinforce an earlier mistake, not inference about persistent
  regime identities. In family D the noise scale comes from the batch, so "evidence" there is a pseudo-evidence.

## Two uses of memory, never pooled in one statement
PROPOSAL (GP): the target is the flat model's; its difference to the flat filter without memory (G0) is numerical (the two may have
different finite-particle errors). PRIOR (GM): another model; its difference to G0 is borrowing and is judged against the target, at
returns (gain) and at first visits, near-returns and without recurrence (harm).

## Arms (every particle arm twice per stream; change points are NOT given unless the arm says so)
| | arm | role |
|---|---|---|
| X | existing ThetaPF: coordinate jumps, blind; 8,192 particles (not less than GM's evaluations per batch with five clouds, a Jacobian call counted as two; family U: 12,288) | where we come from |
| B | joint jump, uniform prior, stratified share 0.5, the same particle numbers as X | plain filter at equal cost |
| G0 | joint jump, uniform prior, guided jump sample, no memory | our filter without memory |
| G0+ | G0 with GM's budget: 256 more stay particles per regime of the family (5; family U: 15) | so that GM's gain is not extra computation |
| GP | G0 with memory as proposal (density-corrected) | target unchanged |
| GM | memory as prior, m = 1/2, the same jump samples and particle numbers as G0 | candidate |
| R1 | change points given: tempered restart from the prior, the review's code (2,048 particles; it failed once in the review) | restart reference of the review |
| R2 | change points given: restart from the prior by a guided sample of 4,096 points, then G0 | restart reference of the stop rule |
| R3 | change points and regime names given: restart from 256 atoms of its own posterior at the end of that regime's last visit (GM's cloud size), drawn up to 4,096 and moved once by K; first visits as R2 | oracle reference (not a bound: GM can be better, e.g. at near-returns) |
| V1, V2 | the review's memory with trigger birth and with small birth, its own code copied unchanged; cells d = 5, S and D only | the two birth variants that failed |
| GS | optional: GM with the archive of another stream of the same family | control: gain without true recurrence |
| E | exact flat filter (d = 3: tensor grid, 97 points per axis; without change points and with restarts) | truth of the model |
| P | the paper's code on the same streams, see below | COMPULSORY for the headline |

## The paper's code (P; compulsory in the cells d = 5, S and D; written by another hand in tools/recall_multi/paper_arms.py)
- Methods, none of them given the change points: BRPC-E, B-BRPC-E, C-BRPC-E, BRPC-F, B-BRPC-F, C-BRPC-F. Plain BRPC-F is in: it is the
  paper's best parameter tracker in its own several-parameter experiment (Appendix F.10). As oracle references: BRPC-E and BRPC-F with an
  explicit restart at the true change points (the runner's plain entries only switch detection off; that is not a restart).
- Settings: the published ones of Appendix F.10, 1,024 particles, fixed support 128, lambda_delta = 1 (the diagnostic runner's defaults
  are 32 and 2; the support actually used is recorded, the implementation caps it); detector settings the runner's; prior = the box.
  Configuration 1: the runner's noise treatment with sigma = 0.2. Configuration 2: matched noise, our rule s_t^2 per batch (the cached
  discrepancy noise updated with it). Sensitivity, matched noise only: constant hazard 0.02 for B-BRPC-E and B-BRPC-F.
  12 configurations without change points + 2 oracle + 2 sensitivity = 16, one run each on 16 streams of S and the first 16 of D.
- Every method is scored after it has assimilated the batch; the particle mass outside the box is recorded.
- Before any study run: the adapter reproduces the runner's own numbers on the runner's own problem, and is timed on development streams.

## Streams (stage 1)
AddSinFamily(dx = 8, d), d = 3 and 5 (eight inputs per row: enough for eight parameters later), 20 rows per batch, noise 0.2;
5 regimes x 3 visits x 10 batches in random order, no regime twice in a row.
- S sharp: responses from the simulator (exact returns); regime thetas uniform on the whole prior box, at least 0.15 apart (with the
  prior's own law an approximate filter can beat the exact one only by chance). Likelihood noise 0.2.
- D discrepant: responses from the family's truth f(x; phi), phi drawn as in the review; target theta* (L2 projection; regimes with
  gap_rel < 0.2, a coordinate outside [0.2, 2.8] or closer than 0.15 to another regime redrawn). Likelihood noise by the project's own rule
  s_t^2 = max(0.2^2, min SSE_t / N_t) from the current batch, NOT from the stream's regimes (the review's oracle scale flattered the
  return gain in development: 0.39-0.50 of G0 against 0.55-0.65).
- N near-returns: S with every return shifted by 0.10 in every coordinate, sign at random, reversed where the shift would leave the box.
- U unseen only: 15 regimes, one visit each (no return).
Streams: S 16, N 16, U 16 per d; D 64 at d = 3 and 32 at d = 5 (its first-visit ratio is the noisy one: bootstrap interval
[0.78, 1.23] on 6 development streams at d = 3). Seeds 6000-6063 (fresh; never 1090-1092, splits 500-529). 192 streams.

## Scoring (fixed)
Windows of a stream: W0 = segment 1 (reported apart, in no reading: nothing can be remembered and every restart arm starts there);
W1 = later first visits, first two batches; W2 = returns (in N: near-returns), first two batches; W3 = batches 3-10 of later first
visits; W4 = batches 3-10 of returns; W5 = all batches after segment 1. Family U has no W2 and W4. RMSE = root of the mean squared
error against the target over the window's batches, coordinates, repetitions and streams. Every ratio comes with a paired 95 %
bootstrap interval over streams (2,000 resamples), the median of the per-stream ratios, the number of streams better and worse, and
the worst stream. Storing diagnostics of GM per stream: stores at true changes, stores elsewhere, changes without a store.

## Readings (all fixed now)
G. Gate (read first; nothing else is read if it fails).
   d = 3, all four families, the flat arms G0, G0+ and GP: RMS distance to the exact no-change-point mean <= 0.25 x the exact filter's
   RMSE against the target, on W5 and on W1 + W2 (the draft's limit, unchanged; development: 0.16 in D with 4,096 stay particles, 0.09
   in S already with 1,024). Exactness, on 4 streams per family: the same arm with 16 times the stay particles and 8 times the jump
   points is at most half as far on W5 (development, stay particles alone, D: 0.37). Log evidence of the stream minus the exact one in
   S, N, U: |mean| <= 3, sd <= 3 (in D reported only). GP and G0 have the same target but need not have the same finite-particle
   error: each is held to the limits, their difference is reported with its interval.
   d = 5 (no exact filter) and GM at both d, 4 streams per family, arms G0, GP, GM: RMS distance between the run and the same arm with
   16 times the stay particles and 8 times the jump points <= 0.25 x that arm's RMSE on W5 (for GM this is a sensitivity of a
   history-dependent filter, not a distance to an exact one). The factorised family (exact in any d) once at d = 5, 8 streams, G0,
   the d = 3 limits.
S. STOP RULE (first visits; window W1; families S and D; d = 3 and d = 5; four cells, all must hold):
   RMSE(GM) / RMSE(R2) <= 1.10 (point estimate; an engineering rule). If a cell fails the study stops after stage 1 and memory in the
   jump part is not adopted in this form; nothing is retuned. Beside it, with intervals: GM / G0 (what the memory itself costs a first
   visit; development D, d = 3: 1.11 [0.88, 1.29] while GM / R2 is 1.07 [0.78, 1.23]), G0 / R2, GM / R1, GM / E-with-restarts (d = 3),
   V1, V2. "Not worse than the restart" is written only where the interval's upper end is below 1.10; a GM / G0 interval wholly above
   1.00 is reported as a cost of the memory at first visits. Development GM / R2: 1.04 and 0.97 (S), 1.07 and 0.98 (D).
M. Memory as prior, returns, W2, families S and D, each d: GM / G0 <= 0.80 with the interval's upper end below 1 and GM better in at
   least three quarters of the streams; the same against G0+ and against R2. R3 is printed beside it as a reference.
   GP / G0 on W2 with its interval (expected to contain 1).
N. Near-returns: W2 GM / G0 <= 1.10, W4 GM / G0 <= 1.05. If not, the claim is limited to exact returns; a dispersed memory goes to stage 2.
U. No recurrence: W5 GM / G0 <= 1.03.
P. Headline (cells d = 5, S and D). On W5, W1 and W2, paired per stream: GM / P, G0 / P and GM / G0 for every P configuration, so that
   tracking (G0 / P) and borrowing (GM / G0) stay apart. P* = the configuration without change points with the lowest W5 RMSE of its cell
   (plain BRPC-F included; chosen after the run, which favours the paper). "Clearly better than the paper's method" is written only if in
   BOTH cells GM / P* <= 0.85 on W5, the interval's upper end is below 1 and GM is better in at least three quarters of the streams. The
   oracle-restart configurations are printed beside it.
C. Cost, per arm and batch, counted apart: forward simulator calls, Jacobian calls, profile construction, the noise rule's search, and
   processor time. Every arm is charged the full cost of the jump sample it uses, shared or not; nothing else is shared between arms.
   For G0 at 512 jump points: 4,864 forward calls (256 screen, 512 draws, 4,096 stay), 832 Jacobian calls, and the profile tables: in
   this additive family 128 table rows plus at most 64 centre evaluations; a simulator without additive structure would pay up to
   64 x d x 128 forward calls for them (40,960 at d = 5), which is why the t mixture is carried along. GM adds 256 forward calls per cloud.

## What each outcome means
- G fails: the filter is not its model's within the stated precision; fix that first, no other reading counts.
- S fails: without change points the candidate loses first visits against a restart; stop.
- S holds, M holds: stored regimes as a jump prior are the several-parameter form of recall; stage 2.
- S holds, M fails: memory adds nothing at returns beyond the flat filter with the same budget; stage 2 only for the filter.
- GS gains like GM: the gain is not recurrence; no borrowing claim.
- N or U fails: the memory prior is kept for exact recurrence only, and says so.
- P: G0 / P* below 1 alone is a tracking gain (a filter whose transition contains the jump), GM / G0 below 1 is the borrowing gain;
  the headline needs their product against P* as stated, and says which part carried it.

## Cost of stage 1 (six single-thread workers, one night; limit about 45 processor hours)
- Particle arms: 192 streams x 2 repetitions x 8 arms (X, B, G0, G0+, GP, GM, R2, R3; about 3 s a run at 4,096 stay particles): 2.6 h;
  R1, V1, V2, GS and the two t-mixture arms in the cells d = 5, S and D (48 streams): 0.6 h.
- Exact filters, d = 3: 112 streams x 2 runs x 35 s: 2.2 h. Gate runs with 16 times the stay particles and 8 times the jump points: 0.7 h.
- P: 32 streams x 16 configurations x 1 run: 17 h at 2 minutes a run (NOT measured; 34 h at 4 minutes).
- Total 23 h at 2 minutes, 40 h at 4. If the adapter's timing on development streams says more, cut in this order and no further:
  V1 and V2; the second repetition outside d = 5, S and D; the constant-hazard sensitivity; configuration 1 of the three E methods; D at
  d = 3 from 64 to 32 streams. Never cut: G0, G0+, GM, R2 and the matched-noise F methods in the cells d = 5, S and D.

## Stage 2 (only after stage 1 holds; its own short specification, the limits above reused where they apply)
- Dimension: d = 1, 2, 8 with dx = 8, and 4 rows per batch. Reading "does borrowing gain more with several parameters":
  g(d) = 1 - RMSE(GM) / RMSE(G0) on W2; prediction g(5) - g(1) >= 0.25 with a paired interval above 0, at 20 rows (development:
  g = 0.08, 0.20, 0.28, 0.59, 0.83 at d = 1, 2, 3, 5, 8). Why it should hold: a filter without memory has to locate theta in the box
  again, which costs evidence in proportion to d; choosing among K stored regimes costs log K.
  4 rows: the same reading, and the stop rule's quantity, which is NOT expected to hold there (development: W1 GM / R2 1.60 at one
  parameter, 1.13 at five; GM / G0 1.24 and 1.07): with weak batches the prior mass on old regimes captures new ones. Before anything
  is read at 4 rows, the gate at each d: at five parameters no arm of the development runs was within 0.25 of the exact mean
  (factorised family), so a flat reference may not exist there; then no reading is made for that cell and the report says so.
- d = 8: the two-batch refresh of a young regime (v524_derivation.md 5b), which brought the log evidence error from -38 to -3 nats there.
- Drift (a sine per coordinate), single-coordinate changes (coordinate-jump component h_C), late and missed announcements.
- A no-memory tempered birth at every batch without change points (the review's arm), a frozen archive built by an independent run
  (for which the evidence argument holds), and the stored cloud's size.
- The existing recall with given boundaries (retrieval by curve distance, W = 0.25, veto) against GM on the same streams, with the veto's
  ratio from shared components and the balance heuristic (v524_derivation.md 6; the existing ratio lets a wrong history through in 18-53 % of
  the queries from three parameters on) and the two-filter smoother (7) for its stored entrance laws.
- PlantSim, one parameter: v5.17's fresh four-row and drift streams; G0 and GM against the 1,201-point grid and the adopted fixed share.
- The paper's code in every cell.

## Not claimed by this study
Nothing about plant data, emulator error, intervals under discrepancy, or retrieval by curve distance. Synthetic responses throughout.
No claim about simulators without additive structure beyond the t-mixture rows.

## Amendment 1 (2026-12-24, before any study run; from the review of the adapter for the paper's code, development seeds 9800-9815)
The review found no fault in the adapter, but the comparison as planned was not fair in its particle budget: the paper's methods had the
published 1,024 particles, our arms cost about 8,192 simulator evaluations per batch (arms X and B are matched to that number).
With given boundaries at d = 5 (S, 8 streams) BRPC-F has W5 RMSE 0.699 / 0.410 / 0.210 / 0.102 at 1,024 / 4,096 / 16,384 / 65,536 particles.
- Configuration 3 (equal cost), added: 8,192 particles, matched noise, all else as configuration 2; BRPC-F, B-BRPC-F, C-BRPC-F, B-BRPC-E,
  C-BRPC-E and the oracle BRPC-F, on the same streams. It enters the choice of P*. Plain BRPC-E has the theta of plain BRPC-F and is not run.
- Second reading of every P arm, added: the estimate clipped to the prior box, coordinate by coordinate (the published random walk is not
  bounded; without a detector up to 0.71 of the mass leaves the box). P* is the lowest W5 RMSE over configurations 1 to 3 and both
  readings, a choice after the run which favours the paper. The same clipped reading changes nothing in our arms (their particles stay inside).
- The headline ("clearly better than the paper's method") is read against this P*, limits unchanged. The ratio against the best published
  configuration (1,024 particles) is printed beside it and is never quoted alone.
- Wording: the arms with given boundaries are NOT an upper bound for the paper's detectors. After a restart from 1,024 prior points the
  effective sample size of the restart batch has median 1.02 and the cloud stays in the basin of one point; B- does better (0.536 against
  0.705, S, 16 streams) because it restarts repeatedly.
- To be said in the report: the B- arms keep partial restart and refresh on, the paper's own synthetic suite switches them off (0.532 off,
  0.525 on in S; 0.601 and 0.583 in D: no difference beyond stream noise); a refresh rebuilds the discrepancy with the current batch's noise;
  the constants that differ between paper and code (random walk 0.08 or 0.1, kernel) moved the result within stream noise.
- Correction of the name: configuration 3 is equal in PARTICLES, not in simulator evaluations. The paper's code asks for 24,576 parameter
  vectors per batch at 8,192 particles, repeats included, and the B- arms for about 93,000; this favours the paper. The report says
  "8,192 particles" and prints the counted evaluations.

## Amendment 2 (2026-12-24, before any study run; review of the code, development seeds 9840-9843 and 9870-9877, consultation 53)
**Why.** The gate G as written fails at d = 5: the distance of a run to one 16x/8x run over the arm's W5 RMSE (limit 0.25) was 0.49 / 0.49 / 0.54 for
G0 / GP / GM in D5 (0.33 for GM in D3); against a 65,536/512 run 0.45 / 0.42 in D5, 0.37 / 0.20 in S5, 0.27 / 0.28 in U5 (G0 / GM). More particles
do not cure it: the Monte Carlo share of the W5 RMSE in D5 stays 0.25-0.35 up to 65,536. The ratios between arms hardly move (GM / G0 on W2 in D5
.578 .580 .560 .571 at 4,096/512, 16,384/512, 16,384/2,048, 65,536/512 stay/jump points). The study therefore speaks at d = 5 of the filter with a
stated number of particles, not of the exact posterior. The filter itself is not changed.

**Gate G, new.** As before, and still decisive: the exact-reference conditions at d = 3 (G0, G0+, GP) and the factorised family at d = 5. New and
decisive: in S5 and D5, on 4 development batches each fixed before the run, 400 repeated jump samples (512 and 2,048 points) against a
reference integral made with another proposal (relative standard error <= 0.5 %): the mean estimate of the integral of U L_t and of theta U L_t
agrees within 3 combined standard errors, and within 5 %. No longer decisive, still printed: the distance to the larger run, for G0, GP, GM
at both d.

**Two budgets, all d = 5 cells and all arms of the readings: 4,096/512 and 16,384/2,048 (stay / jump points).** A reading (S, M, N, U, P) holds only
if EVERY one of its conditions, interval ends and stream counts included, holds at both. The larger one is the main one in tables and text. Paired
changes between the budgets are printed; the same decision at both is not called a stable effect size. X, B and G0+ are matched at each budget. At
d = 3 the one budget 4,096/512 stays.
**Monte Carlo share** r (RMS difference of the two repetitions / sqrt 2 / RMSE), for W1, W2 and W5 apart, and the ratio with it removed,
R sqrt((1 - r_GM^2) / (1 - r_G0^2)). Primary scores stay those of single runs.

**The paper's methods.** Added to configurations 1-3: configuration 4, as 3 with 16,384 particles. P* is chosen once per cell over all configurations
without change points and both readings. Because P* is chosen on the scored runs, "clearly better" needs, beside the conditions against P* (0.85,
three quarters of the streams), the upper end of the interval below 1 against EVERY eligible configuration.

**Family D.** Two constant guesses are printed in every table of D: the prior mean 1.5, and the family's mean target (estimated on seeds 9700-9711,
knowledge no arm has). In development every filter, the restart that is told the change points included, was worse than the prior mean on
W1 (0.51-0.55 against 0.47 in D5). "Clearly better" needs in D also GM better than the prior mean on W2 and W5. The stop rule on W1 in D is an
engineering rule about harm relative to a restart; "not worse" only where the upper end is below 1.10, and the text says whether the constant wins.
The flat likelihood is not changed; tempering or a discrepancy term would be another study.
GS (GM with the archive of another stream of the family) is no longer optional in D5 and S5: GM / GS on W2 separates true recurrence from shrinkage
to the family's typical values.

**Wording.** The sentence printed when the gate passes says what was checked: the exact comparison at d = 3, the factorised case and the jump
integrals at d = 5; not that the d = 5 filter equals the posterior.
