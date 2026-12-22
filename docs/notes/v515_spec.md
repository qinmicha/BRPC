# v5.15 specification: between-visit dispersion of borrowed history (exploratory)

Status: written 2026-12-21 (Chicago) before any v5.15 code or run; design from consultation 29 (docs/notes/astra_consults.md). Exploratory; v5.12 and calib/ stay frozen.
Code in tools/recall_explore/ (new modules; v5.13 / v5.14 summaries must still reproduce).

## Why
v5.13 and v5.14: a level 1-3 min from a stored one is borrowed as if it were the same level; the harm is excessive borrowing strength, mostly at n = 1. Stored law H_j says
"exactly this level"; the arms below say "this level up to a between-visit shift".

## Definition (frozen)
Selection (eps 0.45) and normalised entrance weights a_jn unchanged. Prior of a segment:
P_n = 0.25 U + 0.75 sum_j a_jn sum_k pi_k H_jk;  x ~ H_j, theta_1 | x, k ~ N(x, tau_k^2) truncated to [1, 30].
- mixture: tau = (0, 0.5, 1, 2) min, pi_k = 1/4. tau 0 is the stored law; 0.5 and 2 are v5.13's prespecified near-repeat band, 1 their geometric midpoint; equal masses are a
  design choice.
- fixed: one tau = sqrt(1.3125) = 1.146 min (the mixture's added variance before truncation).
- Dispersion is applied once, at entrance. Transitions, likelihood and the six-batch refresh as now; at each refresh the prefix is replayed once; posterior component weights
  proportional to 0.75 a_jn pi_k Z_n(H_jk) and 0.25 Z_n(U). Neighbouring levels stay separate components; locations are never averaged. Record the posterior neighbour mass
  beside the selection mass.
- Veto held fixed: the decision is the unchanged v5.8 one, computed from the original rule (fired, and Z_n(0.75 H_n + 0.25 U) / Z_n(U) > 0.5); otherwise flat. Report separately how
  many decisions a veto recomputed under dispersion would reopen.

## Screen
- Arms: flat, original (0.45, 0.25), v5.8 veto, reference (0.45, 0.02), veto + fixed, veto + mixture.
- Synthetic: v5.14 generator, seeds 2500-2559, 36 settings, both orders, matched controls, no discrepancy, n = 1..3; histories shared by the arms; one 1,024-particle filter per arm
  with component ancestry.
- Real: v5.13's 30 near-repeat redraws; v5.8's R4 and P4 redraws; no correction. Never seeds 1090-1092 or splits 500-529.

## Readings (paired point estimates; all four required, each new arm separately)
1. Nine settings gap 1-3, b 4: mean positive part of the first-visit excess over flat at most half the veto's, at n = 1 and at n <= 3.
2. Same settings: revisit gain over flat >= 2/3 of the veto's positive aggregate gain, separately with the neighbour (main) and without it (control).
3. Real near-repeats at nominal 15 min, v5.13 configurations equally weighted: positive excess at most half the veto's. 10 min reported separately.
4. No loss where it worked: every gap-5 setting that passed v5.14's readings with the veto on these seeds still passes; R4 / P4 first ratios <= 1.02; R4 revisit gain >= 2/3 of the
   positive (0.45, 0.02) gain; coverage loss <= 0.02 against the original rule.
Report all 36 original readings and paired seed intervals. If both arms pass, prefer fixed. If neither passes, stop: no retuning of tau, pi or W on these data. A pass supports a
mitigation claim only.

## Known before the run (from v5.14's saved seeds, consultation 29)
Mean positive first excess / revisit gain (min), nine settings: veto 0.141 / 0.111; flat at n = 1 then veto 0.049 / 0.037; equal average of flat and veto estimates 0.052 / 0.063
(both fail the gain requirement in all 36). At b 4, gap 2, midpoint 22.5 the veto needs a revisit frequency above 74 % to break even with flat.
