# v5.9 specification: calibration audit of the 1-D recall prior (eps 0.45, W 0.25)

Status: written 2026-12-21 (Chicago) before any v5.9 run; design frozen in consultation 16 (docs/notes/astra_consults.md). An audit: no method selection, veto,
threshold search or recalibration. PlantSim waits for new data (docs/notes/plantsim_data_request.md).

## Runs
Seeds 1100, 1101, 1102; the eight 1-D settings of figs/recall/logs/s06_v56_run.sh / s08_v58_run.sh (oned()), both phases, cov-len:4, s2 floor, 1024 particles.
Two paired tuned configurations as in s06: w02 (the method's tuned file, W 0.02) and w25 (figs/recall/s06/tuned_v56_wflat0.25.json); eps 0.45 in both.
Options: --borrow flat original --borrow_horizon 6 --borrow_full --steps --priors distance all flat --by_n --v44, with --horizon 6 (not 3). 48 jobs, about 5-7 min.
Output figs/recall/s09/v5.9/.

## Intervals
The 1-D screen records only central 90 % filtered theta intervals (weighted Q05 / Q95) in streams[].steps: use distance.lo / hi where the query fired, otherwise
lo_local / hi_local; flat always local. Match against the borrow records by phase and t, checking truth, estimates and firing; flat endpoints must be identical across
the two configurations. No reconstructed PIT: the two tail frequencies are the PIT diagnostic.

## Measures
All history-eligible queries (fired or not). Per setting x visit x n: counts, coverage, below-tail (truth below L), above-tail, signed tail difference, mean width,
interval score S = (U - L) + 20 [(L - x)+ + (x - U)+]. Fired-only and full / partial-window diagnostics. Revisits: H and P only. Aggregation: phases pooled within seed,
seeds averaged, settings weighted equally; paired seed differences. Primary n = 1..3, secondary n = 4..6.

## Readings (W = 0.25, primary queries; tolerance 1e-9)
1. Marginal calibration: coverage in [0.87, 0.93], each tail in [0.02, 0.08], |below - above| <= 0.03; jointly in the aggregate and in at least two seeds.
2. Heterogeneity: every setting x visit aggregate and every marginal n: coverage in [0.84, 0.96] and |below - above| <= 0.06.
3. Usefulness: mean width <= flat's and mean score <= 0.95 x flat's, with a score improvement in at least two seeds. Score against W = 0.02 reported, no role.
All pass: approximate early 90 % calibration on this generator (screening, 3 seeds). Interpretation of failures (consultation 16): excess coverage with balanced tails =
too wide; persistent below-tail excess = location / shape error; failures shared by flat = the common likelihood / tempering; failures only where it fires = borrowing.
