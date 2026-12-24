# v5.23: one emulator from 100 networks, with its own uncertainty in the likelihood (descriptive)

Status: written 2026-12-23 (Chicago), before any code; design from consultations 48 and 49. No adoption verdict, no retuning: the rows were used many times, E's recipe and the decision to pool were taken after looking at them.
v5.12 and its companion stay frozen and untouched.

## Question
v5.21: about half of the squared error at 5 min is training variation, and the constant noise floor 0.10 is far too wide from 15 min on. Does pooling all networks remove the first, and does an uncertainty calibrated on simulator
rows alone make the intervals and the prediction better?

## Emulator P
Mean of E's 100 frozen networks (figs/recall/s21, all digests checked against freeze.json). f_ij = prediction of network j at row i, fbar_i their mean, v_i = 1/99 sum_j (f_ij - fbar_i)^2, on A's standardised response scale.

## Calibration (the 1,600 simulator training rows only)
- Ten folds. Inside the plant's box the rows of one integer theta level stay together in one fold; the other rows are balanced over the folds by level; rows with identical inputs stay together. For each fold 100 networks of E's recipe
  (1,000 trainings, seeds 52300-53299) on the other nine, with transformations and early stopping refitted inside. All predictions are converted to the common scale before anything is estimated.
- Scale: s_i^2 = a + b v_i, a, b >= 0, weighted Gaussian maximum likelihood on the held-out residuals, weight 4 inside the box, 1 outside. No floor.
- Correlation: blocks = held-out in-box rows of the same level (expected: 28 blocks, 301 pairs, at most 10 rows). U_i = the centred network predictions of row i, normalised to length 1, S = diag(s).
  y | theta ~ N(fbar, S[(1 - rho) I + rho U U'] S); one rho in [0, 1), summed block log likelihood with its determinant, s fixed.
- Reported: signed and standardised residuals by load, theta band and box; the likelihood profile of rho; estimates with one level left out. The blocks cannot validate the dependence over 20 rows or long segments: stated in the report.

## Filter arms (flat and veto; dynamics, boundaries, refresh, A's fingerprints as in v5.21)
1. A-fix: A, noise 0.10 fixed. 2. P-fix: P, noise 0.10 fixed. 3. P-diag: P, independent noise s(x, theta), log determinant kept: PRIMARY. 4. P-corr: P with the correlated likelihood.
References with the old adaptive noise (it uses the current responses, so its log score is no proper forecast): A-ad, P-ad.
P-corr: latent z ~ N(0, I) constant within a segment and drawn anew for every segment; one grid filter per draw with mean fbar + s sqrt(rho) U z and noise s sqrt(1 - rho); mixture weights = cumulative evidence; mixed before the
veto is computed; each draw smoothed, combined with the final evidence of the segment. No sharing of z between segments: it would mix emulator error, real discrepancy and theta.

## Numerical gate of P-corr, before any comparison is read
K = 64 scrambled Sobol draws, antithetic; 256, then 1,024 if a limit fails; failure at 1,024 stops arm 4, not the study. For each prior apart (flat, borrowed), on the study's designs (segments up to P4's 45 batches and mode 0's 60):
smallest effective number of draws >= 16; two independent scrambles agree within 0.005 min RMS of the posterior mean, 0.01 min at the 99th percentile of the interval ends, 0.001 nat per row of the mean log score, 99.5 % of the veto's choices.
Also the exact joint Gaussian at constant theta, and a finer grid.

## Streams
R4, R20, P4, P20, plant responses, stream seeds 3800-3802, splits 860-889 (ten paired per seed); mode 0 once, flat only.

## Readings (descriptive, limits fixed now; per stream and rule; contrasts 2-1, 3-2, 4-3)
- Prequential log score per row, forecast before the current retrieval or veto refresh, with the decision of the batch before: gain >= 0.01 nat; interval score at 5-25 min no worse.
- RMSE overall at most 2 % worse; at 5 and at 10 min at most 0.05 min worse each.
- Coverage of the central 95 % interval >= 0.90 over 5-25 min, by level individually.
- Early first visits (n <= 3): veto / flat MAE <= 1.02; early revisit gain at least two thirds of the predecessor's, if that is positive.
Every contrast is reported, whatever it shows. Redraws measure sensitivity; they are no independent confirmation.

## Stopping rule for the emulator
If pooling removes the bias at 15-30 min and neither P-diag nor P-corr improves the log score and the errors at 5 min materially (limits above, 3-2 and 4-3), work on the emulator ends and an additional observable is the way on.
If they improve, the best is frozen and waits for independent validation.

## Amendment of 2026-12-24 (Chicago), before any run and before any score: the filter is a particle filter again
Decision of the project's owner: a grid does not scale with the number of parameters, so the method keeps the particle filter; the grid is a one-dimensional reference only. Wherever this text says "moving grid" for one of our
arms, the reported arm is now the particle filter below, and the grid is run beside it as a numerical reference without a role.
Particle filter: 1,024 particles, systematic ancestors, unchanged model (q, h). Of every transition a fixed share p = 0.25 of the particles is redrawn uniformly from the box at stratified positions; importance weights h / p for them and
(1 - h) / (1 - p) for the others keep the model exact (evidence and smoother use the weights). Reason: with h = 0.02 the old filter redraws only about 20 of 1,024 particles, so few or none is near a new level; quick diagnostic on
fresh synthetic plant streams (three seeds, unreviewed), RMSE under drift 0.732 old, 0.581 new, 0.579 grid; without boundaries 0.685 / 0.523 / 0.524; with true boundaries all equal. This is a one-dimensional remedy; several parameters
need a proposal that looks at the data and get a study of their own.
P-corr: one such particle filter per draw of z, the same mixture. The gate's limits are asked of the grid version as before; the particle version must in addition agree with the grid within the Monte Carlo error of four repetitions.
