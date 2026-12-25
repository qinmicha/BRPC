# v5.24 specification (DRAFT): particle filter with a guided jump part and stored regimes, several calibration parameters

Status: draft of 2026-12-24 (Chicago) from the design study (v524_derivation.md,
v524_development.md) and the independent review of the same day (not in the repository; consultation 50, section 3).
Seen so far: development streams 9600-9779 (ours) and 8800-8905 (the review's). Nothing has been run on the study's seeds. Not yet approved, not
in the repository. v5.12, its companion, v5.22 and v5.23 are untouched; new code goes outside calib/.

## Why
1. The filter. With several parameters the existing filter is far from its own model (3 parameters, no change point given: RMSE 0.257 against
   0.0395 for the exact filter of that model), the fixed share that repairs one dimension stops working from three (0.057 against 0.038) and
   fails at five (0.22), and the tempered proposal of the quick diagnostic is neither exact nor stable (its jump evidence varies by 1.4 nats at
   five parameters). A jump sample drawn by importance sampling from a frozen mixture is exact and reaches the exact filter up to five
   parameters at 3,600 evaluations per batch (v524_development.md E0-E3).
2. The memory. The review found that stored regimes in the jump part cut the error at a return by 42-67 % against a restart that is given the
   change points. Its code changes the MODEL (the jump law becomes (U + M_t) / 2), so that is the gain of a recurrent-regime prior, not of a
   proposal, and its size rests on few streams: without stream 8804, where the tempered restart itself failed, the three-parameter return
   error is 0.0415 against 0.0306, not 0.094 against 0.031 (checked in its log). Its two birth variants each fail one case: the trigger
   never fires under strong discrepancy, the 256-particle birth is too coarse for a sharp posterior.
The study asks, in this order: is the filter the stated model's filter; does it keep first visits as good as a restart without being told
the change points; what does memory add as a prior, and what as a mere proposal; how does that compare with the paper's code.

## The filter under test (fixed before the run; formulas in v524_derivation.md)
- Model: theta_t | theta_{t-1} ~ (1 - h) K + h J_t, K the truncated step (q = 0.05 of the range / 3), h = 0.02, a JOINT jump;
  J_t = (1 - m) U + m M_t, M_t = equal mixture of the stored clouds, each moved once by K. m = 0: flat model. m = 1/2: memory as prior.
- Stay part: 1,024 particles, systematic ancestors. Jump part: once per batch a properly weighted sample of 512 points for U L_t:
  explorer = Levenberg-Marquardt from the best 64 of 256 stratified points (simulator Jacobian), frozen proposal = coordinate-profile
  mixture through its end points (at most 64 centres, 128 cells per coordinate, 5 % uniform), weights U L_t / q_t. Second proposal,
  reported without a role: Student-t mixture at the end points (2,048 points), for simulators without cheap one-dimensional profiles.
- Memory (both uses): a cloud = 256 atoms of the posterior BEFORE a batch in which the jump part takes more than half of the posterior mass;
  a new cloud replaces those whose mean is within 0.15 (largest coordinate difference); at most 24.
  as PRIOR: each cloud's atoms, moved once by K, weighted by L_t, with mass h m / (number of clouds); the uniform part has mass h (1 - m).
  as PROPOSAL: m = 0; the clouds' means are added as profile centres with share 0.3; the weight divides by the whole mixture density.
- No eps, W, veto or given boundary in these arms. Their constants (m, equal cloud weights, the storing rule, 0.15, 24, 256) are fixed
  here and not tuned afterwards.

## Two uses of memory, never pooled in one statement
PROPOSAL (GP): the target is the flat model's. Its estimate must agree with the flat filter without memory (G0) and with the exact flat
filter; any difference is numerical. PRIOR (GM): another model; its difference to G0 is borrowing and is judged against the truth, at
returns (gain) and at first visits, near-returns and without recurrence (harm).

## Arms (every particle arm twice per stream; change points are NOT given unless the arm says so)
| | arm | role |
|---|---|---|
| X | existing ThetaPF: coordinate jumps, blind, particles = GM's evaluations per batch | where we come from |
| B | joint jump, uniform prior, stratified share 0.5, the same evaluations | plain filter at equal cost |
| G0 | joint jump, uniform prior, guided jump sample, no memory | our filter without memory |
| GP | G0 with memory as proposal (density-corrected) | target unchanged: must equal G0 |
| GM | memory as prior, m = 1/2, identical jump sample and particle numbers | candidate |
| R1 | change points given: tempered restart from the prior, the review's code (2,048 particles; it failed once in the review, stream 8804) | restart reference of the review |
| R2 | change points given: restart from the prior by GM's own jump sample (1,024 points) | restart reference of the stop rule |
| R3 | change points and regime names given: restart from the cloud stored at the end of that regime's last visit, else as R2 | ceiling of any memory on these clouds |
| V1, V2 | the review's memory with trigger birth and with small birth, through its own code (a7_pf.py, copied unchanged) | the two birth variants that failed |
| E | exact flat filter (d = 3: tensor grid, 97 points per axis; without change points and with restarts) | truth of the model |
| P | the paper's code on the same streams: B-BRPC-E, C-BRPC-E (detected boundaries), BRPC-E with the true boundaries, B-BRPC-F, C-BRPC-F | the comparison the owner wants |
The paper's several-parameter variants BRPC-F, B-BRPC-F, C-BRPC-F are in the repository (calib/method_names.py,
calib/run_synthetic_highdim_projected_diag.py: OnlineBayesCalibrator with DeterministicSimulator); they take any torch simulator, so
they need an AddSin simulator function and the box prior, nothing else. Their particle numbers, detector settings and noise are the
runner's; prior = the box; the same noise rule as ours in a second configuration. If the adapter cannot be validated in time (it must
reproduce the runner's own smoke numbers on the runner's own problem), P moves to stage 2 and nothing else changes.

## Streams (stage 1)
AddSinFamily(dx = 8, d), d = 3 and 5 (eight inputs per row: enough for eight parameters later), 20 rows per batch, noise 0.2;
5 regimes x 3 visits x 10 batches in random order, no regime twice in a row; regime thetas uniform on the whole prior box, at least 0.15 apart.
- S sharp: responses from the simulator (exact returns). Likelihood noise 0.2.
- D discrepant: responses from the family's truth f(x; phi), phi drawn as in the review; target theta* (L2 projection; regimes with
  gap_rel < 0.2, a coordinate outside [0.2, 2.8] or closer than 0.15 to another regime redrawn). Likelihood noise by the project's own rule
  s_t^2 = max(0.2^2, min SSE_t / N_t) from the current batch, NOT from the stream's regimes (the review's oracle scale flattered the
  return gain in development: 55-66 % against 37-46 %).
- N near-returns: S with every return shifted by 0.10 in every coordinate (random signs).
- U unseen only: 15 regimes, one visit each (no recurrence).
16 streams per family and d, 32 in family D (its first-visit ratio is the noisy one: standard deviation over streams about 0.07 with 16
streams at d = 3 in development); seeds 6000-6031 (fresh; never 1090-1092, splits 500-529). 8 cells, 160 streams.

## References
- d = 3: the exact filter of the flat model on every stream (also in D: the same likelihood), means and evidence.
- d = 5: no exact filter for AddSin. Numerical gate there: G0 with 4 x the particles and the second proposal must agree with G0 (below).
  The factorised family (exact in any d) is run once at d = 5 as a check of the code path (8 streams, G0 only).

## Readings (all fixed now; RMSE = root of the mean squared error over streams, repetitions, batches, coordinates; "first two" = the first
two batches after a true change; every reading is also reported per stream: median, number of streams better / worse, worst stream)
G. Gate (d = 3, all four families; read first, nothing else is read if it fails):
   G0 and GP: RMS distance to the exact no-change-point mean <= 0.25 x the exact filter's RMSE against the target, over all batches and
   over the first two; log evidence of the stream minus the exact one: |mean| <= 3, sd <= 3. GP against G0: |RMSE difference| within
   two paired standard errors on all batches and on the first two batches of returns (a real difference means a sampling fault).
   d = 5: G0 against G0 with 4,096 + 2,048 points and against the t-mixture proposal: RMSE within 3 %.
S. STOP RULE (first visits, first two batches; families S and D; d = 3 and d = 5; four cells, all must hold):
   RMSE(GM) / RMSE(R2) <= 1.10. Reported beside it without a role: G0 / R2, GM / R1, GM / E-with-restarts (d = 3), V1 and V2.
   If a cell fails, the study stops after stage 1 and memory in the jump part is not adopted in this form; nothing is retuned.
   Development (6 streams a cell, not these seeds): 1.04 and 0.97 (S, d = 3 and 5), 1.07 and 0.98 (D). Known risk: if the true ratio in
   D at d = 3 is 1.00 the rule stops wrongly in about 2 % of studies, if it is 1.065 in about a quarter.
M. Memory as prior, returns, first two batches, families S and D, each d: RMSE(GM) / RMSE(R2) <= 0.80 and GM better than R2 in at least
   three quarters of the streams; the same against G0. Reported: (R2 - GM) / (R2 - R3), the share of the ceiling.
   (Development: 0.73 and 0.42 in S, 0.63 and 0.54 in D, every stream better; ceiling reached in S, 52-55 % of it in D.)
N. Near-returns (family N): first two batches of a return GM / G0 <= 1.10, later batches <= 1.05. If not, the claim is limited to exact
   returns and a dispersed memory (v5.15's idea) goes to stage 2.
U. No recurrence (family U): all batches GM / G0 <= 1.03.
C. Cost: likelihood evaluations per batch and processor time of every arm; GM <= 1.5 x G0; G0 <= 4,096.
P. Paper's code (families S and D, d = 5; descriptive, no role in the stop rule): all batches, first two batches at first visits and at
   returns, paired per stream. "Clearly better" is used only if GM / (the best paper variant with detected boundaries) <= 0.85 with GM
   better in at least three quarters of the streams, and is then also reported against the true-boundary variant.
Coverage of the central 95 % interval per coordinate is reported for G0, GP, GM in S and N (no limit: the discrepant target is not what the
posterior covers).

## What each outcome means
- G fails: the filter is not its model's; fix that first, no other reading counts.
- S fails: without change points the candidate loses first visits against a restart; stop.
- S holds, M holds: stored regimes as a jump prior are the several-parameter form of recall; stage 2.
- S holds, M fails: memory adds nothing at returns beyond the flat filter; recall is not where the gain is; stage 2 only for the filter.
- GP differs from G0: a fault. GP equal to G0 while GM gains: the gain is the prior's, as claimed.
- N or U fails: the memory prior is kept for exact recurrence only, and says so.
- P: whatever it shows is reported with both boundary settings; a gain against detected boundaries alone is a tracking gain, not recall.

## Cost of stage 1 (one night)
Per stream and repetition, d = 5 (measured in development): G0 1.8 s, GM 2.0 s, t-mixture arms 2.6 s, the review's arms 1-6 s, X and B 1 s;
exact filters at d = 3 (two models, with and without restarts): 105 s per stream. 160 streams x 2 repetitions x 13 particle arms: about 3
processor hours; exact filters 2.5 h; the paper's code on 48 streams x 5 configurations: 8 h if a run takes 2 minutes (not measured).
About 14 processor hours: one night on three to six processes.

## Stage 2 (only after stage 1 holds; its own short specification, the limits above reused where they apply)
- Dimension: d = 1, 2, 8 with dx = 8, and 4 rows per batch. Reading "does borrowing gain more with several parameters":
  g(d) = 1 - RMSE(GM) / RMSE(R2) at returns, first two batches; prediction g(5) - g(1) >= 0.25 with a paired interval above 0, at 20 rows
  (development: g = 0.06, 0.19, 0.27, 0.58, 0.79 at d = 1, 2, 3, 5, 8, the ceiling R3 the same). Why it should hold: a restart has to
  locate theta in the box again, which costs evidence in proportion to d; choosing among K stored regimes costs log K.
  4 rows: the same reading, and the stop rule's quantity, which is NOT expected to hold there (development: first visits GM / R2 1.60 at
  one parameter, 1.13 at five): with weak batches the prior mass on old regimes captures new ones. Before anything is read at 4 rows, the
  gate at each d: at five parameters no arm of the development runs was within 0.25 of the exact mean (factorised family), so a flat
  reference may not exist there; then no reading is made for that cell and the report says so.
- d = 8: the two-batch refresh of a young regime (v524_derivation.md 5b), which brought the log evidence error from -38 to -3 nats there.
- Drift (a sine per coordinate), single-coordinate changes (coordinate-jump component h_C), late and missed announcements.
- The existing recall with given boundaries (retrieval by curve distance, W = 0.25, veto) against GM on the same streams, with the veto's
  ratio from shared components and the balance heuristic (v524_derivation.md 6; the existing ratio lets a wrong history through in 18-53 % of
  the queries from three parameters on) and the two-filter smoother (7) for its stored entrance laws.
- PlantSim, one parameter: v5.17's fresh four-row and drift streams; G0 and GM against the 1,201-point grid and the adopted fixed share.
- The paper's code in every cell.

## Not claimed by this study
Nothing about plant data, emulator error, intervals under discrepancy, or retrieval by curve distance. Synthetic responses throughout.
