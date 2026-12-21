# v5.12 specification: prepare and freeze the joint PlantSim evaluation (correction x veto) before the data arrive

Status: written 2026-12-21 (Chicago); design from consultation 22 (docs/notes/astra_consults.md). Preparation only: code, spec and manifest are frozen before the
fresh panels (docs/notes/plantsim_data_request.md) are delivered; synthetic performance cannot change any threshold. After it the research loop pauses until the data arrive.

## Study (run only on the delivered panels)
- Data: three fresh panels; seeds 1090-1092, one panel each; ten paired splits per panel, split ids 500-529. As v5.7: per panel, 20 rotating labelled calibration rows per
  upper level, 180 screening rows per level, leave-one-level-out assembly, common random numbers.
- Arms: real replay and monotone streams at 4 and 20 rows; synthetic (emulator-response) replay controls at both sizes; v5.7's six correction versions.
  Cross correction (off / on, v5.7's estimator) with retrieval (fixed eps 0.45 W 0.25 / v5.8 veto), with matched flat and W 0.02 references. The veto's evidence is
  recomputed under each correction. 1,080 jobs by construction (the launcher states the count it derives).
- Decision (all must pass): K1-K7 of docs/notes/v55_spec.md unchanged, comparing corrected vs uncorrected under the veto; v5.8 readings 1-4 (docs/notes/v58_spec.md)
  unchanged, comparing the corrected retrieval rules (incl. monotone P20). Report the paired correction x veto interaction and absolute first-visit excess beside ratios.
- Boundary: prior box [1, 30] kept; all levels count for operational MAE; calibration on 5-25 with levelwise reporting; a broad first-visit protection claim also needs
  v5.8 reading 3 without 30 min.
- Resolution: three independent panels; unanimous improvement gives at best an exact sign-flip p = 0.25; the ten splits improve within-panel precision only.

## Preparation deliverables (this round)
1. Data loader for the delivered CSV (panel_id,t,mode,W,R,M1,M2,Q,NetRevenue,CustomerLbd_sec,CustomerLbd_min) with schema, design and isolation checks
   (fresh combinations, R balance, levels, 200 rows per level per panel, no overlap with physical_data.csv), and a manifest (hashes) frozen on delivery.
2. calib/recall/dim_real.py: panel-specific rows (not the historical duplicate), panel-specific residual caching, cross-fitted monotone P20.
3. Launcher figs/recall/logs/s12_v512_run.sh and calib/recall/summarize_v512.py implementing the decision above, refusing to run the study until a delivered,
   manifest-verified file exists.
4. Validation on emulator-generated development panels (development seeds only, never 1090-1092 or ids 500-529): zero correction and a known injected correction;
   verify panel isolation, disjoint calibration rows, pairing, assembly and verdict logic.
