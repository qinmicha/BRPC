# v5.31 specification: the complete method with several parameters

Status: revised on 2026-12-26 (Chicago) after an independent review of the draft; code in tools/recall_several/, launcher figs/recall/logs/s31_v531_run.sh, results figs/recall/s31/. No study stream has been built, the study
has not been started. Written before v5.30's result, which was a condition; it is YES. Changed again on 2026-12-26 after two reviews of the code, before any study data. Not used here: stream seeds 1090-1092 and
7000-7999 (7000-7047 are v5.27's), splits 500-529, redraws 4100-4123, 4130-4135, 4300-4341, 4500-4599. calib/ and the other packages are imported, not changed.

## Question
v5.28 to v5.30 have one parameter. Does the same method, v5.30's filter plus v5.29's borrowed discrepancy, with ONE set of constants and nobody told about changes, beat the paper's code with five parameters when the simulator
is wrong, and how much of that is borrowed history? **Two answers, never pooled: RETURNING, where levels of theta come back, and DRIFT, where they never do.** There is no plant data with several parameters. Every stream is
synthetic, and we wrote its generator. v5.27's streams do not serve: theta is constant in every regime there, and the regime's own error has no relation to theta, so it is undefined on a path.

## Model of the arm `learn` (v5.30's, theta in [0, 3]^d)
1. Regime r has a movement scale q_r, 0 or one of R/256 to R/8 by halvings, R = 3 in every coordinate; theta_t ~ prod_k N(theta_{t-1,k}, q_r^2) truncated to the box. One q for all coordinates.
2. A regime begins at batch 0 for certain, before batch t >= 1 with h_t = (1 + n_t) / (20 + t - 1); then theta ~ J_t = (1 - m) U + m mean_k S_k, m = 0.5, and q ~ p_t(q) = (a_q + c_q) / (1 + sum c), a = 1/2, 1/12, .., 1/12.
   Counts, recording, storing (regimes of at least 4 batches; clouds of 256 atoms; one whose mean is within 0.15 in every coordinate is replaced; at most 24) are v5.30's: plug-in statistics, no exact posterior.
3. log L_t = -SSE_t / (2 s_t^2), s_t^2 = max(0.2^2, min SSE_t / rows), v5.24's rule, from the batch itself; the paper's code gets the same s_t, after its forecast of the batch.

## Particles and weights
State (theta, birth b, class q). W_q = mass of class q after batch t - 1, N_q its number of stay particles, C the number of clouds, v_j the weights of v5.24's guided sample for U L_t.
- **stay, q = 0**: w = (1 - h) W_0 L_t / N_0. When fewer than half of the class's theta VECTORS are different ones, one Metropolis step, target J_b L_b .. L_{t-1}, normal proposal with covariance
  2.38^2 / d (covariance of the birth's own particles before the resampling + 0.001^2 I).
- **stay, q > 0, GUIDED**. x_1 .. x_N: systematic ancestors inside the class. For each, two Gauss-Newton steps from x_i on o_i(u) = -SSE_t(u) / (2 s^2) - |u - x_i|^2 / (2 q^2), only uphill, at most 0.5 per coordinate; they end at
  m_i, with C_i = (J'J / s^2 + I / q^2)^-1. Then
      a_i = (1 - e) l_i / sum l + e / N,  l_i = exp(o_i(m_i)) |C_i|^(1/2),  e = 0.2          which ancestors go on (systematic)
      r_i = (1 - e) t_5(m_i, 1.2^2 C_i) + e K_q(x_i, .)                                      where they go; t_5 is not truncated
      w = (1 - h) (W_q / N) K_q(x_i, theta) L_t(theta) / (N a_i r_i(theta)),  K_q with its truncation constant, 0 outside the box
  The mean of sum w f over the draws is that of the blind move, whatever the search found, and K_q / (N a_i r_i) <= 1 / e^2 = 25. Blind moves with a large q do not work in five dimensions (Development).
- **new regime**: uniform part h (1 - m) p_t(q) v_j, memory part h m p_t(q) L_t / (256 C) as in v5.30, every point once for each q.
- 4,096 stay particles, at least 256 for every q; 512 jump points, 4,096 at batch 0. The large runs: 16,384, 2,048, 1,024 (stay, jump, floor), 16,384 at batch 0. The same for d = 2 and 5.

## Forecast of batch t + 1 (theta is never changed by it)
v5.29's form: for each birth b above 0.01 of the mass, the simulator's mean over the law of theta (particles of q > 0 moved once by K_q) plus a Gaussian process with nugget on the residuals of the regime's own rows; `recall` adds
the rows of store k with the filter's own probability (m / K) S_k / J_b, above 0.001. What had to change because theta may move:
- every particle carries the simulator's responses along its own path, so the residual of an old row belongs to the theta of ITS batch. The probability of a store uses the theta AT BIRTH.
- **rows of a store**: pi_u = the share of q = 0 in the mass, after the regime's last batch, of the particles that were already there in batch u. Residual = y - pi_u f(x_u, the present regime's theta at birth)
  - (1 - pi_u) (mean path of the particles with q > 0 that were there). A batch that no surviving particle covers is left out; no response is ever set to zero.
- particles lighter than 1e-9 are not evaluated for the coming batch; the weights of the others are renormalised inside their birth. If no birth has 0.01 of the mass, the heaviest one is served.
- **kernel** by marginal likelihood, variance integrated out: isotropic, exp(-|x - x'|^2 / (2 l^2)), l in {0.5, 1, 2, 4}, or additive, mean_j exp(-(x_j - x'_j)^2 / (2 l^2)), l in {0.075, 0.15, 0.3, 0.6, 1.2}; nugget in {0.01, 0.03, 0.1, 0.3, 1,
  3}. Learned from the last four closed regimes, again whenever the newest closure (first, last batch) is another one; before the first closure from the longest own segment, before batches 1, 4, 7, ... It uses every closure and no
  store, so `learn m=0` has the same rule. Own rows, and the rows of a closure: the last 20 batches.

## Arms (none is given a change point, a level or a truth)
- `learn`, forecast `recall`; beside it from the same run `own` (own rows only), `simulator`, and `recall` with the best isotropic kernel. `learn m=0`: no stored regime in the jump law, no store in the forecast. **What borrowing
  adds = `learn` / `learn m=0` for theta, `recall` / `own` for the response.** Two repetitions of both, squared errors averaged; one large run of both with random numbers of its own.
- **The paper's code**, its own detectors, 11 configurations: B-BRPC-F, C-BRPC-F, BRPC-F with 1,024 (published) and 16,384 particles; B-BRPC-F 16,384 with a constant hazard of 0.02 and 0.05; B-BRPC-E, C-BRPC-E and
  BRPC-E, the last without a detector (expanding support), with 16,384. It fits a squared-exponential kernel with one length PER INPUT (ARD) on a batch; F's 128 support points normally become the 20 rows of that batch. All run on the first 12 streams of a cell. There the
  lowest geometric mean is chosen, per cell, for theta (raw or clipped to the box: rival T) and for the response (rival Y), written once to selection.json; the held-out streams get only the chosen ones. So a rival is
  always the "best of eleven".
- **When the paper's code breaks down** (an error, or an estimate that is no number; fixed before any data). On a choosing stream: the configuration is out of the choice; the report names it, the streams, its mean on the rest and the
  winner's there. On a held-out stream: the stream COUNTS, with the rival's last valid state carried forward. theta stays, and the code as it stood after the batch before (run again with the same random numbers) forecasts every later
  batch without learning from any; if that gives no number, the simulator at that theta; before any estimate, the middle of the box. The report counts such streams and gives the ratio without them beside.
- Table rows without a word: rival ONE, the best single configuration for theta on C5, D5 and M5 together, and rival T with a fixed noise of 0.2.

## Streams (AddSin simulator, eight inputs uniform on [0, 1], 20 rows a batch, noise sd 0.2)
y = f(x, theta_t) + delta(x, theta_t) + e. delta(x, theta) = F(x)'(beta + g(theta)) less its projection on the simulator's tangent at theta, on 3,000 reference rows. beta, g Gaussian with nominal mean square 0.10, 55 % of it in beta; g
smooth in theta (256 random cosines, length 1.0). In C, D and M, F has v5.27's 40 additive functions (per input a line and four cosines). One error function belongs to a whole stream, nearby thetas have nearby errors.
**The projection makes the generating theta a stationary point of the least-squares fit, not its global minimum.** Another basin can fit better; the builder searches for one, approximately, and accepts some. So every stream is
audited afterwards, in every batch, on fresh rows, from other starts and by other code. The report gives the share of batches with a better basin more than 0.15 away, the largest gain of such a distant basin, the real mean square of delta, the share of its variance about the mean
that additive functions explain (fitted and measured on the same rows), and how many levels and paths were drawn and refused. All scores are against the generating theta.
- **C**: 5 levels x 3 visits x 10 batches, never twice running; levels in [0.2, 2.8]^d, 0.15 apart, no rival basin found (v5.27's rule). **D**: 150 batches, every coordinate a sine with its own period (log-uniform 20 to 100
  batches), amplitude (0.4 to 1.2), centre and phase. **M**: 12 stretches of 12 batches, by turns constant (3 levels x 2 visits) and drifting, a new path each time. A path is drawn again when a better basin is found at more than
  10 % of the places looked at (every fifth batch).
- **I**: as C, but F = 256 random cosines of all inputs, length 0.75: before the projection nearly a Gaussian process with the squared-exponential kernel, length and variance (0.10) from which the
  paper's runner starts. Projection and the refusal of levels change that covariance, so no kernel here is exact. About 60 % of such a kernel's variance about the mean is additive by itself: I is meant to be harder for our additive kernel than C, not
  free of what it can use. **No method has run on it; only the generator's checks built it, on six development seeds.** Y and B may fail there, and the answer then says so.
- **C** d = 5: 24 streams, 31100-31123. **D** d = 5: 24 streams, 31130-31153. **M** d = 5: 36 streams, 31160-31195. **I** d = 5: 24 streams, 31330-31353.
- Beside, a check of the particles against a grid of 201 x 201 points, no rival: **C** d = 2: 2 streams, 31200-31201. **D** d = 2: 2 streams, 31220-31221. **M** d = 2: 2 streams, 31240-31241.
Development seeds 31000-31099. The search for 31100-31599 (unused.py: code, notes, job lists, record heads, file names) found nothing on 2026-12-26 outside figs/recall/s30, which was not opened; the launch repeats it with that
folder. Every builder refuses the block unless a study job asks, and to everybody while checks run.

## Scores and readings, fixed now
Theta: RMSE over all batches and coordinates. Response: RMSE of the forecast against the NOISELESS response on PRED (from the second batch of a true stretch on), REV (of these, returns), FIRST, DRIFT and ALL. Two arms are compared by the
ratio, paired by stream: geometric mean, 95 % interval by Student's t on the logarithms, median, streams below 1. Cells are never pooled.
- **P** theta, `learn` / rival T, and **Y** PRED, `recall` / rival Y: held-out streams. **H** theta, `learn` / `learn m=0`, and **B** REV, `recall` / `own`: all streams. H on M is always reported and is no part of an answer.
- Words: BETTER, upper end < 1; WORSE, lower end > 1; else UNDECIDED. "BY AT LEAST 15 %" (P) or "10 %" (Y) only when the upper end is below 0.85 (theta) or 0.90 (response), with the ordinary and with the large runs.
- **R** before every word: d = 2, mean RMSE within 5 % of the grid's; mean RMSE of the large runs / ordinary ones between 0.93 and 1.07, over the contrast's own streams, for theta of the arms used and for every response score of ours in the
  contrast (Y: `recall` on PRED; B: `recall` and `own` on REV); and the contrast made with the large runs in place of the ordinary ones
  gives the same of the three words. Else WITHHELD, with the reason. Printed beside: distance of the two repetitions, and the share of batches in which two runs lie farther than 0.15 apart in a coordinate (another basin).
**RETURNING is YES only if P and Y on C and M, Y on I, H on C, and B on C, M and I are all BETTER. DRIFT is YES only if P and Y on D are BETTER, each against D's OWN best rival.** NO: one of them is WORSE. NO ANSWER: one has no word.
Otherwise NOT SHOWN, naming what is undecided. Holm between the two: a contrast's p is the larger of those with the ordinary and with the large runs, the largest p of an answer counts for it; the smaller of the two has to be <= 0.025, the other <= 0.05. Inside an answer all have to hold, so nothing is adjusted.
**Holm protects a YES alone: a NO rests on an unadjusted contrast, and the report says so.** The headline names the cells and scores of its answer, and in the same sentence theta on I (P and H) and H on M, whatever they are.
`recall` / `own` stands on REV, PRED, ALL and FIRST side by side. Only H and B measure what history adds; no other part of a lead is credited to it.

## Development (seeds 31000-31005; C, D, M with d = 5; no reading)
Our numbers were computed again on 2026-12-26 with the corrected code (two repetitions, scores as above); nothing was tuned afterwards. The rivals' numbers are the first ones: on the later seeds only two to five configurations ran.
| ratio, geometric mean (range), 6 streams | C | M | D |
|---|---|---|---|
| theta, `learn` / best rival seen (C, M: B-BRPC-F 16,384 h 0.02; D: BRPC-F 16,384) | 0.48 (0.41-0.58) | 0.61 (0.44-1.08) | **1.12 (0.57-2.01)** |
| theta, `learn m=0` / the same rival | 0.66 (0.60-0.79) | 0.63 (0.44-0.99) | 1.14 (0.57-2.07) |
| theta, `learn` / `learn m=0` | 0.73 (0.67-0.79) | 0.97 (0.84-1.09) | 0.98 (0.96-1.00) |
| PRED, `recall` / the same rival (D: B-BRPC-F, published hazard) | 0.46 (0.41-0.51) | 0.71 (0.68-0.74) | 0.85 (0.81-0.88) |
| the same with the isotropic kernel alone | 0.73 (0.65-0.78) | 0.85 (0.82-0.88) | 0.92 (0.87-0.95) |
| `recall` / `own` on REV | 0.64 (0.50-0.79) | 0.66 (0.59-0.73) | no returns |
| ... on PRED; on ALL; on FIRST | 0.80; 0.94; 0.99 | 0.97; 0.98; 1.00 | 1.00; 1.00; - |
| theta, large runs / ordinary ones | 1.04 (0.96-1.14) | 1.01 (0.99-1.05) | 0.99 (0.89-1.02) |
| batches in which two repetitions lie in different basins | 2 to 6 % | 0 to 8 % | 1 to 6 % |
- **These numbers are optimistic.** The size of the discrepancy, the guided move and the forecast were settled on 31000-31002, the additive kernel after a weak response on two other streams; 31003-31005 were untouched by that. C, D and M have an
  additive discrepancy, which that kernel fits: read Y there beside the row with the isotropic kernel, and beside I.
- The corrections of the review changed `recall` and `own` only: `recall` / `own` on REV was 0.60 and 0.62 in the draft, Y 0.44 on C. The theta of a single run is the draft's.
- The mean RMSE of the large runs / ordinary ones for the responses: Y 0.99 on C, 1.00 on M and D; B 0.98 and 0.99 (C), 0.98 and 0.98 (M) for `recall` and `own`. The renormalisation of light particles changed the squared error of a
  batch by at most 4 parts in 100,000 on five streams computed again, so the table stands.
- B-BRPC-E and C-BRPC-E ran on 31000-31002 only. B-BRPC-E is close to B-BRPC-F h 0.02 in theta on C (geometric means 0.33 and 0.32) and M (0.33 and 0.29), level with it in the response, and may well be chosen; on D it is behind BRPC-F.
  C-BRPC-E is behind everywhere. These E runs had other random numbers than the F runs, and one run of the paper's code can depend on them: BRPC-F 16,384 has 0.17, 0.32 and 0.30 on 31000 of D with three seeds, 0.12 each time on 31001.
  Every configuration gets one run a stream, the seed being the stream's.
- BRPC-E gives the theta of BRPC-F for the same seed; only its response differs. It ran on 31000, and on 31001 of M, no further for its time: about 300 s, as its support grows with every batch.
- **Guided against blind**, q = R/8: effective share of the particles about 0.2 against 0.01. Blind loses 12 to 30 nats of evidence and up to 0.03 of RMSE under drift, nothing where theta is constant.
- **Why BRPC-F wins on some streams of D: it never restarts.** With the hazard at 0 our filter has 0.124, 0.115, 0.093 on 31000-31002, with the learned one 0.135, 0.130, 0.131; BRPC-F 0.166, 0.118, 0.099. This is the price of
  allowing jumps, and no constant is changed for it.
- Cell I, generator alone, 31000-31005: mean square of delta 0.05 to 0.08 (nominal 0.10, the projection removes the rest), 45 to 55 % of its variance additive, no better distant basin found, 7 to 21 levels drawn for the 5 kept. C, D, M: 0.075 to 0.10,
  more than 99 % additive (all shares as in the audit), better distant basins in none of C's batches, in up to 7 % of D's and 5 % of M's.

## Power (half widths of the intervals as factors, from the SDs of the logarithms above: six streams each, so they can be off by two)
P: 1.09 on C (SD 0.13, 12 streams), 1.17 on M (0.37, 24 streams), 1.33 on D (0.45, 12 streams). Y: 1.02 to 1.06. H: 1.03 on C, 1.03 on M (0.10, 36 streams). B: 1.07 on C, 1.03 on M. With twice the SD on M, P has 1.37, and 0.61 would still be BETTER.
**D has little power for P.** `learn` would need a true ratio of about 0.67 against D's own best rival to be BETTER with probability 0.8; at 0.85 the probability is about 0.2. Development says about 1. So DRIFT = NOT SHOWN is by far the
likeliest answer, and it will not mean that the two are equal.

## Expected, so that nobody reads it as a surprise
- C and M: P and Y BETTER; H BETTER on C; B BETTER. H on M near 0.97, probably UNDECIDED. **I is open:** nothing has run there, our additive kernel should gain less than on C, and RETURNING needs Y and B on it.
- D: P UNDECIDED, possibly WORSE, against BRPC-F; Y BETTER near 0.85. Nothing returns on D, so nothing there is evidence about history, whatever is stored.
- Much of the lead in theta is the filter and the global sample, not history: compare the first two rows of the table.

## What may not be said
Nothing about plant data, a real factory, other simulators, more than five parameters or larger discrepancies. Not "beats the paper's code under drift" unless DRIFT is YES. Not that borrowing helps under drift. Not "a better discrepancy
model" from C, D or M without the isotropic row and I. Not "converged with five parameters": R looks at RMSEs and words, and single runs do settle in different basins. Not that the generating theta is the best fit. Returns are exact,
stretches have equal lengths and the error is smooth in theta: all three suit a memory. "Bayes" only with "plug-in".

## Run
Parts ours (114 jobs), rivals (48), selection (1), winners (60), report (1). Development times: ours about 270 s a stream on C, 190 on M, 155 on D; all eleven configurations about 750 s, 300 of them BRPC-E; the chosen ones 150 to 300 s. In all about 75,000 to
80,000 processor seconds: **3.5 to 4.5 h on six workers, 6 h at the outside**. There is no shorter version: every part is needed for the report. Manifest, key, resuming and the refusal of changed code are v5.30's. The study
starts only from committed files. Checks: test_v531.py; planted faults: faults_v531.py. v5.27's records of the paper's code stand on stream seeds from 7000 on, which may not
be built here, so the wrapper is compared with v5.27's CODE instead: theta and mean forecast are the same numbers; the variance is not, because v5.27 set the noise of a batch before forecasting it.
