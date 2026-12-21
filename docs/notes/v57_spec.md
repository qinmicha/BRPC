# v5.7 specification: rising theta-dependent correction with noise-based shrinkage (last correction screen on the existing rows)

Status: written 2026-12-21 (Chicago) before any v5.7 run; design frozen in consultation 11 (docs/notes/astra_consults.md), after v5.5 was dropped.
Exploratory screen: the shape was chosen after seeing v5.5's held-out results. A failure closes the correction programme on the existing PlantSim rows.
v5.6 dropped eps 0.20, so retrieval stays eps 0.45 with W = 0.25 (the primary rule wflat:0.25, as in v5.5), identically in corrected and baseline runs.

## Changes from v5.5 (everything else exactly as docs/notes/v55_spec.md)
- Shape: h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1), theta in minutes; d(theta) = a h(theta), at each particle's theta, in the same paths as v5.5.
- Estimator, on the calibration rows of the levels the version may use (real or emu responses as the arm):
  r_i = y_s,i - y_sim(x_i, theta*_i); S = sum_i h_i^2 with h_i = h(theta*_i);
  b = sum_i h_i r_i / S;  tau = sqrt( sum_L n_L h(L)^2 s_L^2 ) / S, s_L = sample sd (ddof 1) of the calibration residuals within level L, n_L their number;
  a = sign(b) max(|b| - tau, 0).
- Seeds 1070, 1071, 1072; ten splits each; K = 300 + 10 (s - 1070) + j. Calibration block j = K mod 10 (as v5.5's rule), rng streams as v5.5 with these seeds / K.
- Arms B3-B7, row exclusion, six versions V0 V15 V20 V25 V30 Vall, common random numbers, primary / secondary assembly, synthetic controls: unchanged.
  No width adjustment. Output figs/recall/s07/v5.7/.
## Readings
K1-K7 and every limit exactly as v5.5 (including the K1-only data-request exception). Additionally reported (no role): per-level PIT, and the mean over
levels 5-25 of |level mean PIT - 0.5| (exposes cancellation), b, tau, a per run.
## If it passes
Request new PlantSim output for an independent confirmation of this frozen design: three 200-row panels at each of 5, 10, ..., 30 min (3,600 rows), x random in
the existing physical box with balanced R.
