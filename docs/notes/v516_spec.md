# v5.16 specification: constant theta inside a segment (exploratory)

Status: written 2026-12-21 (Chicago) before any v5.15 result was seen and before any v5.16 code; design from consultation 31 (docs/notes/astra_consults.md). Exploratory; v5.12 and
calib/ stay frozen; code in tools/recall_explore/.

## Why
The filter lets theta move inside a segment (diffusion q, uniform redraw hazard h = 0.02), although theta is fixed there on our streams. A quick check on the R4 redraws (reused rows,
true-level history: tools/diag_constant_theta.py) gave RMSE 0.741 / 0.666 (flat / history) against the moving filter's 0.774 / 0.732. It changes diffusion, redraws and numerics at
once and cannot retrieve wrongly; this screen separates them and uses the real retrieval.

## Dynamics (all on a 1,201-point grid of [1, 30] min, same likelihood)
- moving: the existing transition (truncated Gaussian q, hazard h).   - constant: q = h = 0.   - hazard-only bridge: q = 0, h = 0.02 (flat only).
Existing particle-filter flat and veto are kept as references; the moving grid must agree with them up to Monte Carlo error.

## Memory, retrieval, veto
- Stored law of a closed segment: under moving dynamics as now; under constant dynamics its flat-start, full-segment posterior. All entrances of a segment share it: their selected weights
  are summed; posteriors are never multiplied and borrowed evidence is never stored.
- Selection D_n^2 <= 0.45^2 and entrance weights unchanged. Six-batch refresh, replaying the prefix once; then selection and veto are frozen and the likelihood updates continue.
- Veto recomputed under each dynamics from the undispersed prior: borrow iff fired and Z_n(H_n) / Z_n(U) > 1/3. That decision is held fixed across the dispersion arms of the same
  dynamics; counterfactual reopenings and closures are recorded.

## Arms
{moving, constant} x {flat, veto, veto + fixed, veto + mixture} with v5.15's dispersion scales unchanged; hazard-only flat; the two particle-filter references. No correction.

## Data
- Real: the 30 R4 / R20 / P4 / P20 redraws, v5.13's near-repeats (reused rows). Never seeds 1090-1092 or splits 500-529.
- Synthetic: seeds 2600-2639, v5.14's 12 settings with b = 4, both orders, matched controls.
- Stress (reported for the general claim): synthetic slope and mixed trajectories, PlantSim mode 0 (sinusoidal) and mode 2 (mixed), with uninterrupted pure drift; common causally detected
  boundaries; boundaries delayed by two batches; missed jumps. Scored from the true change on, including later contamination of memory. No arm may use the true stream type.

## Readings (each constant borrowing candidate; paired point estimates, seed intervals reported; gains and excesses against the same dynamics' flat)
1. R4 RMSE, all levels and 10-25 min: below constant flat, and at least 2 % below moving-grid veto.
2. Every real first-visit ratio <= 1.02; R4 and R20 early revisit gains >= 2/3 of the positive moving-veto gains.
3. Mean positive close-gap excess at most half the moving veto's, at n = 1 and at n <= 3, and the same for the real near-repeats at nominal 15 min; synthetic revisit gain >= 2/3 of
   the positive moving-veto gain, with and without neighbours.
4. Coverage of the 95 % interval, real, 5-25 min: loss <= 0.02 against moving veto; early and late separately reported.
All four required. Preference among passes: undispersed, fixed, mixture. If none passes, stop without retuning. A general tracking claim additionally needs RMSE <= 1.05 times moving veto
in every stress family; otherwise any adoption is limited to known stationary segments.
