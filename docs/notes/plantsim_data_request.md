# PlantSim data request (for the joint correction + veto evaluation)

Drafted 2026-12-21 from consultation 15 (docs/notes/astra_consults.md). To be forwarded by the owner to whoever runs PlantSim (model DBCsystem_v3.spp).

Please generate 3,600 fresh PlantSim observations using the same model, operating conditions, simulation horizon and NetRevenue definition as
`physical_data.csv`, mode 1.

- Three independently randomised panels. Each panel: 200 observations at each fixed CustomerLbd of 5, 10, 15, 20, 25 and 30 minutes (1,200 per panel).
- Integer inputs uniform within the existing physical ranges W = 10-15, R = 50-100, M1 and M2 = 1-3, Q = 50-100 (inclusive). Within each panel and setting,
  R balanced: four R values three observations each and the remaining 47 values four each; the other inputs randomised independently.
- Fresh, distinct input combinations within each setting across panels, excluding existing physical observations at that setting (any mode of physical_data.csv). One raw response per combination.
  Keep the original simulation randomness convention and record seeds.
- Return CSV columns `panel_id,t,mode,W,R,M1,M2,Q,NetRevenue,CustomerLbd_sec,CustomerLbd_min`, with unique row ids and the design seeds; `t` may run 1..200 within each level or across the panel.
- The whole delivery is reserved for the pre-specified joint evaluation: please do not use it for emulator training or exploratory tuning.

A stronger, level-specific calibration claim later would need about 30 panels per level (36,000 rows).
