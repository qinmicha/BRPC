# Recall method: status after v5.5-v5.11 (2026-12-21)

Sources: docs/notes/recall_versions.md (one entry per round), docs/notes/astra_consults.md (consultations 7-22), specs v55-v512.
All rounds are screens on simulated 1-D streams or on reused PlantSim rows, three seeds each, readings frozen before running.

## Claims that stand
- 1-D, default configuration (eps 0.45, W 0.25, simulator discrepancy, cov-len:4 tempering): recall improves early estimation and interval usefulness.
  Early 90 % intervals: coverage 0.949, tails 0.044 below / 0.007 above, interval score 0.757 vs flat 1.370, width about half of flat's (v5.9).
- Recall's benefit is conditional on recurrence: revisit gains are robust in every round; first visits are where it can hurt.
- PlantSim: the v5.8 predictive-evidence veto passed all four retrieval readings (borrows at 0 / 201 first visits and 1617 / 1620 revisits at R4; revisit gains
  0.099 / 0.032 min kept). Kept for PlantSim as a screening-supported choice on reused rows.

## Non-claims
- Calibration is not established. 1-D intervals are useful, marginally conservative, conditionally heterogeneous and directionally miscalibrated: misses are
  one-sided because simulator discrepancy shifts partial-window projections of theta* upward; tempering protects against the resulting under-coverage at the price of
  over-coverage (v5.9, v5.10).
- General negative-transfer protection is not established. In 1-D under sharp likelihoods the veto blocks too few first-visit matches (removes 3 % of the excess,
  v5.11); at W 0.25 it accepts whenever Z(H)/Z(U) > 1/3, so it detects only strong conflict and guarantees no loss improvement.
- PlantSim: 97 % of the veto's first-visit improvement comes from theta* = 30 min (the prior box edge); without 30 its margin is +0.0015.
- PlantSim bias corrections (v5.5, v5.7) improved accuracy substantially (v5.7: early MAE -44 %, PIT fixed) but failed their first-visit safeguard; by v5.7's rule,
  correction work on the existing rows is closed. Tightening eps (v5.6) failed.

## What moves it next
- Fresh PlantSim panels (docs/notes/plantsim_data_request.md: 3 x 200 rows at each of 5-30 min) for the pre-frozen joint correction x veto evaluation (v5.12).
  Three panels give at best p = 0.25 for unanimous improvement: a limited replication. A level-specific calibration claim would need about 30 panels per level.
