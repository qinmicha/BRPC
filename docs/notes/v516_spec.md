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

## Decisions made after the code was written and before any run (2026-12-21; no result of a constant arm in this study seen, only the quick check quoted under "Why"; v5.15's result was known)
1. Trapezoid masses. 2. Reading 3's gain over the nine gap 1-3 settings, as in v5.15; all twelve printed. 3. Readings 2 and 4 asked of R4, R20, P4 and P20 separately (gains: R4, R20);
coverage from all batches at 5-25 min. 4. No reading counts if the moving grid leaves the particle filter, flat or veto, in any part: |mean difference| > 0.005 min over
all batches, under 95 % of the batches with true level 10-30 min within 0.05 min, or under 97 % equal vetoes among the fired queries with n <= 6 (a part without one is named and does not
fail). The 95 % is asked of R4, R20, P4 and P20, the other two of these and syn. The sd at 10-30 min, the sd at 5 min and the pooled sd are printed without a role.
(Amended on 2026-12-22 after the code review, before any study run and without any constant arm. Why no limit on the sd: where the posterior has several modes one run of 1,024 particles is
itself off, by an sd of 0.5 min between runs at one batch at 5 min and of 1.7 min at one at 10 min. In a simulation laid out as the study, on development redraws, an sd limit of 0.05 min
at 10-30 min failed in 44-54 % of the sets through this noise, without any fault of the grid; the whole amended precondition (mean, 95 % and vetoes together) fails in 0-0.7 % of them.
Known weak spot: these limits do not notice a doubled hazard. The independent recomputation of the transition in the code review covers it, and so does a test of the streams' transition
against the filter's own density.)
5. Stress streams are the paper's, 20 rows a batch; slope and mixed on their own box [0, 3], dispersion scales as shares of the box. 6. Detected boundaries: C-BRPC-E's alarms at its
published settings, one set for all arms. 7. Every other true change is missed, the first included; delays and misses apply to streams with jumps. 8. The general claim is asked of every
family (stream kind x boundary condition). PlantSim mode 2 counts although about a third of its rows recur (this helps the history of every arm); mode 0 is one data set, without replication.
9. Added: R4 with boundaries two batches late and with missed jumps, a sudden stream with revisits, where contaminated memory matters most. Two more families of the general claim; the four
readings do not change. 10. Code in tools/recall_const/, not tools/recall_explore/.
