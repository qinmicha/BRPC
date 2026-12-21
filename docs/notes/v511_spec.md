# v5.11 specification: the v5.8 veto under sharp 1-D likelihoods (final 1-D screen)

Status: written 2026-12-21 (Chicago) before any v5.11 run; design frozen in consultation 20 (docs/notes/astra_consults.md). After it, 1-D tuning stops.
1-D discrepancy-likelihood tuning is closed: l1k4 is reported as useful, marginally conservative, conditionally heterogeneous and directionally miscalibrated.

## Runs
Seeds 1120, 1121, 1122; the eight 1-D settings of s09 / s10 (oned()), both phases, 1024 particles, s2 floor, --horizon 6.
Configurations: l0k0 (--lam 0, --kappa cov-len:0; primary) and l1k0 (--lam 1, --kappa cov-len:0; diagnostic). 48 jobs (with the W 0.02 reference in the same runs if
the screen allows several borrow rules per run; otherwise as extra paired runs, stated in the launcher). Output figs/recall/s11/v5.11/.
Rules: flat; fixed (eps 0.45, W 0.25; tuned file figs/recall/s06/tuned_v56_wflat0.25.json); the v5.8 veto unchanged (original (0.45, 0.25) iff it fired and mix:log:0's
weight > 1/3, else flat); W 0.02 at eps 0.45 as the MAE reference.

## Readings (l0k0 primary; tolerance 1e-9)
1. Mitigation, first visits n = 1 (all eight settings, v5.9 aggregation, 90 % interval score):
   a. the veto removes at least half of the fixed rule's positive aggregate score excess over flat: (S_fixed - S_veto) >= 0.5 (S_fixed - S_flat), given S_fixed > S_flat;
   b. the veto's score is below the fixed rule's in at least two seeds;
   c. the veto's coverage >= 0.84.
2. Revisit retention: in H and P combined, early (n <= 3) revisit score gain over flat of the veto >= (2/3) x that of the fixed rule if the fixed rule's gain is positive,
   else the veto's gain >= 0.
3. Calibration and usefulness: v5.9's readings 1-3 (docs/notes/v59_spec.md) unchanged, applied to the veto and to the fixed rule, in both configurations.
4. v5.8's 1-D MAE adoption checks (summarize_v58), reported.
Claims: readings 1-2 met = a narrow negative-transfer mitigation claim under sharp likelihoods; the calibration-and-usefulness claim needs all v5.9 readings too.
No threshold search, no rescue variants, no reversal of the l1k4 verdict. Report veto counts, harmful and beneficial matches blocked, score decomposition by setting,
batch size and visit. Note (consultation 20, computed): an oracle choosing the better saved interval at first visits n = 1 reaches only 0.9528 x flat's overall score.

## Amendment 1 (2026-12-21, before launch; consultation 21)
- Reading 1's premise is a condition: S_fixed > S_flat + 1e-9, else reading 1 is not met (and no "share removed" is reported).
- Reading 2: limit (2/3) x max(0, fixed gain). Where the veto blocks no revisit, veto and fixed gains are identical and reading 2 reduces to a nonnegative fixed gain:
  equal negative gains are not met; a pass there is preservation by identical decisions, not an improvement by the veto.
- Claims: decided in l0k0 (primary). Mitigation (readings 1-2) plus the veto's three v5.9 readings in l0k0 supports a calibration-and-usefulness claim limited to the
  correct simulator; a claim spanning both configurations also needs them in l1k0. The fixed rule is a comparator only.
- Pooled blocked-score tables are descriptive; claims use the equally weighted decomposition.
