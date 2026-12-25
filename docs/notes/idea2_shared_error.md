# SJ: the simulator's shared error, learned over the regimes and used only as far as they agree on it (new idea b; second worker, 2026-12-25)

Status: tested. All five decisive readings met (no harm without discrepancy, no harm when nothing is shared, family D, theta over the whole box, the paper's code).
On the factory's development rows there is nothing shared to learn: a clear negative there (section 7).
The first worker's note is kept as NOTE_first_worker.md (his test, seeds 9544-9559, and his development; his method = "+SD" here). New files: w2/. Own seeds: development 9530-9543, test
9650-9699. Repository read-only, one process, about 123 processor minutes. Marks: [proved] derived here, first order unless stated; [measured] on the seeds named; [guess] not checked.

## 1. The idea
Inside regime r: y = f(x, theta_r) + delta_r(x) + e, delta_r = b + c_r: b the part of the simulator's error that all regimes share, c_r the regime's own. BRPC and our filter weight theta by
exp(-|y - f(x, theta)|^2 / 2 s^2), so b + c_r is noise to them in every regime again, and BRPC throws its discrepancy away at a restart. SJ learns b from the closed regimes and shows the
unchanged filter y - b^. No discrepancy of the CURRENT regime enters the weights (that is the confounded one, and the reason BRPC keeps its weights free of it).

## 2. Verification of the first worker's method and code
- Code [measured, w2/checks.py]: my own run loop gives his numbers exactly (G0, GM, R2, with and without SD); replacing all later responses by random numbers changes nothing earlier;
  deleting the targets, the regime names and the stream's record of its discrepancy changes nothing. The change points reach only the arms that are told them (R2). What every arm knows: noise sd 0.2.
  What only SD / SJ know: the discrepancy is additive over the inputs (an 89-term basis), which is true in all synthetic families used here: a favourable assumption, not a leak.
- Does it estimate the score's theta*? Locally yes. Subtracting b moves the minimiser by rms 0.036 (d = 5) and 0.047 (d = 3), AWAY from the family's typical theta (slope -0.09, -0.15): b^ is
  no hidden shrinkage towards it. His first-order give-back leaves a bias of rms 0.026 / 0.034, because it drops the curvature term <delta, f''>; a local solve leaves 0.025 / 0.028; with
  the regime's own part known 0.016 / 0.010 (search error 0.010 / 0.006). The filter's error on W4 is about 0.05, so this bias is small but not nothing. [measured, v01, v02]
- Globally not always, and family D hides it. With Q(theta) = |zeta_r - f(theta)|^2: Q_b(theta') - Q_b(theta*) = Q(theta') - Q(theta*) - 2 <b, f(theta*) - f(theta')> [proved, exact]. The minimum
  changes basin when 2 <b, f(theta*) - f(theta')> exceeds the gap of theta'. Family D redraws regimes whose gap is below 20 %, and no regime of 25 changed basin. With the same amount of
  discrepancy and theta on the whole box WITHOUT that rule, 28 % of the regimes have their projection in another basin than the theta that generated the data (section 6, W).
  There the projection is the wrong answer physically, and SJ tends to the generating theta. The score then charges it as an error.

## 3. What "shared" means, and when it cannot be told from theta
1. Convention (the paper's): theta*_r = argmin |zeta_r - f(theta)|, so delta_r is orthogonal to the tangent T_r = span df/dtheta(theta_r) by definition. b = mean of these delta_r. So "shared" is
   the persistent error minus what each regime's own theta absorbs. Each closed regime identifies its own (theta*_r, delta_r) alone; nothing is confounded in the limit. [proved, by definition]
2. Without the convention (theta = the physical value): (theta_r, b) and (theta'_r, b + eta) fit equally well iff f(theta_r) - f(theta'_r) = eta for ALL regimes r [proved, c_r = 0]. So b is
   confounded with theta (a) with one regime, always; (b) if theta hardly varies between regimes: one eta then serves them all; (c) if f = g(x) + h(theta): a constant error is a shift of
   theta however many regimes there are; (d) with c_r present, up to the average of the c_r. Regimes with different theta and a simulator non-linear in theta remove (a) and (b), not (d).
3. Consequence: SJ cannot repair an error that looks like a shift of theta, under either reading: by the convention that part belongs to theta*, and SJ gives it back.

## 4. Repair of the harm: use b^ only as far as the regimes agree (w2/js.py)
Harm: his b^ = R / (R + 1) x pooled fit, whatever the regimes say. Confirmed on fresh S5 (24 streams): GM+SD / GM 1.090 [1.037, 1.173] on W5, 1.20 [1.07, 1.45] on W1, response +2 % in 24 of 24.
- Regimes, not segments, are the witnesses: closed segments with least-squares theta^ within 0.15 (the project's SAME_REGIME) are one group; a second visit does not count as agreement.
- delta_g = the curve fitted to group g's residuals, dbar = the mean over G groups, T = sum_g |delta_g - dbar|^2 / (G - 1). In the one-way model delta_g = b + c_g + sampling error (independent
  over g): E T = |c|^2 + sampling variance, E |dbar|^2 = |b|^2 + T / G. The best linear estimate of b from dbar is |b|^2 / (|b|^2 + T / G) x dbar. With both sizes estimated:
      rho = max(0, 1 - T / (G |dbar|^2)),     b^ = rho dbar,     v = rho T / G (what remains uncertain of b)      [proved for known sizes; plug-in sizes: James-Stein form]
- v enters the likelihood's noise floor: s_t^2 = max(0.2^2 + v, min SSE of the corrected rows / rows). v is a scalar on purpose: the part of b's uncertainty that lies in the tangent does not
  matter to a filter that estimates the minimiser for a KNOWN function b^ and gives b^ back; the rest acts as misfit, which this likelihood treats as white.
- G = 1: rho = 0, one regime says nothing about sharing. Nothing shared or no discrepancy: E |dbar|^2 = T / G, rho about 0, and the run is the present filter.
- Tried on development and dropped: averaging over the sizes of b and c by their evidence, "nothing shared" included (sh.Hier; its algebra agrees with dense Gaussian formulas to 1e-12). No harm
  in S, but it over-shrinks in D (mean square left / raw at the 3rd, 4th, 5th new regime 0.86 / 0.83 / 0.81; his fixed rule 0.80 / 0.56 / 0.61; SJ 0.82 / 0.55 / 0.57) because it must assume the shared and
  the own part have the same spectrum. SJ assumes none. No constant of SJ was tuned.

## 5. Closest published work (all from memory, nothing looked up)
Kennedy and O'Hagan 2001; Brynjarsdottir and O'Hagan 2014 (theta is learnable only with real prior knowledge of the discrepancy: here the other regimes supply it); Tuo and Wu 2015 (L2
projection); Plumlee 2017 (discrepancy orthogonal to the gradient); Arendt, Apley and Chen 2012 (several responses); James and Stein, Efron and Morris (the shrinkage); random-effects
meta-analysis (G studies, one mean). I know of none that learns the shared discrepancy online across detected regimes and feeds it to a discrepancy-free parameter update.

## 6. The test (w2/READING2.md, frozen with digests before a stream of 9650-9699 existed; all tables: w2/tables.md)
theta RMSE against the projection, W5 = all batches after the first segment; ratio [95 % bootstrap over streams], streams better / worse; one run per stream, 4,096 / 512 particles.
"Clearly below" = ratio <= 0.85, upper end < 1, better in three quarters of the streams.
| cell (streams) | G0 | GM | R2 | G0+SJ | GM+SJ | GM+SJ / GM | G0+SJ / G0 | GM+SJ / R2 | response n >= 2, GM+SJ / GM |
|---|---|---|---|---|---|---|---|---|---|
| D5, family D (24) | 0.293 | 0.215 | 0.307 | 0.168 | 0.132 | 0.617 [0.559, 0.677] 23/1 | 0.573 [0.530, 0.622] | 0.431 [0.386, 0.475] | 0.821 [0.805, 0.837] |
| S5, no discrepancy (24) | 0.070 | 0.047 | 0.069 | 0.070 | 0.047 | 1.001 [0.999, 1.003] | 0.998 [0.995, 1.000] | 0.686 [0.599, 0.784] | 1.000 |
| V5_00, share 0 % (12) | 0.293 | 0.230 | 0.281 | 0.280 | 0.222 | 0.965 [0.925, 1.003] 9/3 | 0.956 [0.925, 0.982] | 0.792 [0.707, 0.889] | 0.986 |
| V5_25, share 25 % (12) | 0.283 | 0.214 | 0.285 | 0.245 | 0.188 | 0.877 [0.790, 0.983] 10/2 | 0.863 [0.776, 0.960] | 0.660 [0.598, 0.727] | 0.928 |
| V5_55, share 55 % (12) | 0.300 | 0.243 | 0.293 | 0.222 | 0.184 | 0.756 [0.571, 0.967] 11/1 | 0.738 [0.681, 0.798] | 0.628 [0.467, 0.814] | 0.852 |
| V5_90, share 90 % (12) | 0.335 | 0.247 | 0.290 | 0.179 | 0.160 | 0.647 [0.410, 0.805] 12/0 | 0.536 [0.385, 0.658] | 0.552 [0.311, 0.796] | 0.704 |
| D3, family D (16) | 0.259 | 0.202 | 0.275 | 0.130 | 0.122 | 0.607 [0.515, 0.718] 15/1 | 0.502 [0.431, 0.599] | 0.445 [0.381, 0.518] | 0.854 |
| S3 (12) | 0.035 | 0.031 | 0.034 | 0.035 | 0.031 | 1.000 [0.997, 1.003] | 1.000 [0.999, 1.001] | 0.913 [0.887, 0.936] | 1.000 |
| V3_55 (8) | 0.197 | 0.159 | 0.178 | 0.150 | 0.128 | 0.806 [0.678, 0.962] 7/1 | 0.761 [0.675, 0.840] | 0.717 [0.585, 0.867] | 0.864 |
V: theta uniform on the box, b and c_r additive smooth functions, total mean square as in family D, ambiguous projections redrawn by D's rule.
- N1, N2 MET: the harm is gone (S5, S3 to the third digit) and nothing is lost when nothing is shared. The repair costs nothing visible in D: GM+SJ / GM+SD 1.058 [0.942, 1.197].
- G1 MET, G2 MET at 55 % and at 90 %: the gain does not need regimes that resemble each other in theta. It falls with the share (0.65, 0.76, 0.88, 0.97) and is smaller at 55 % than in family D
  with about the same share (0.62), so part of family D's gain is favourable to that family. At 55 % the upper end is 0.967 on 12 streams: real, its size uncertain.
- P1 MET. Paper's B-BRPC-F, 8,192 particles, noise matched, clipped (D5, first 16 streams): 0.391. GM+SJ / P 0.327 [0.297, 0.365], 16/0; W1 0.731 [0.602, 0.865], W2 0.196 [0.126, 0.261];
  response 0.587 [0.575, 0.599]. But GM / P is 0.519 [0.472, 0.573] before any correction: more than half of the distance is filter and memory (v5.24), not this idea.
- P2: THE CORRECTION CARRIES OVER. The paper's code given G0+SJ's b^, noise scales and give-back: 0.268; P+SJ / P 0.684 [0.610, 0.758], 16/0. SJ is a module, not a property of our filter.
  Even then GM+SJ / P+SJ 0.479 [0.416, 0.551], 15/1, and without memory G0+SJ / P+SJ 0.631 [0.559, 0.707]. S5, 2 streams only (planned 4): P 0.257, GM+SJ / P 0.18.
- Exact flat filter, D3, 5 streams: E+SJ / E 0.464 [0.374, 0.689]; G0 / E 1.004, G0+SJ / E+SJ 0.994: the gain is the model's, not a repair of the particles.
- When: D5, whole segments, GM -> GM+SJ: 2nd regime 0.324 -> 0.323 (rho = 0), 3rd 0.293 -> 0.206, 4th 0.275 -> 0.167, 5th 0.327 -> 0.177; returns 0.165 -> 0.063. At returns b^ also holds 1 / G of the
  regime's OWN part, so some of that gain is recall, not sharing. Noise scale s_t 0.50 -> 0.38 (D5), 0.46 -> 0.28 (V5_90). W1 in D5: GM+SJ is now below the constant prior mean, 0.811 [0.703, 0.909].
- W5_55 (10 streams, no rule against ambiguous projections; 28 % of the regimes lie in another basin than the generating theta). Against the projection GM+SJ / GM 0.858 [0.796, 0.923]; against the
  generating theta 0.832 [0.779, 0.889]. In the other-basin regimes (batches 3-10): 0.915 [0.786, 1.082] against the projection, 0.799 [0.702, 0.875] against the generating theta. My prediction of
  a loss against the projection there was wrong (no clear change); the predicted gain against the generating theta is there. All errors are large (0.43-0.57): theta is hardly determined.
Changed after the run: only table.py (no response ratio for the exact filter, which makes no forecast). The digests of everything else still match w2/frozen.txt.

## 7. Factory rows (w2/fac.py, fac.txt; 12 development streams of v5.25, seeds 1083-1085, true boundaries, emulator A, levels used to group: the best case for sharing): NEGATIVE
- Nothing is common to the levels. The mean of the other five levels' residual curves explains -0.18 to +0.05 of a level's curve at 5 and 10 min, and is far worse than nothing at 15-30 min (-0.5 to
  -4.9: the errors at 5 and 10 min are larger and swamp the mean). Evidence for "no shared part" 0.98-1.00 in every stream. rho = 0.16-0.31, as when nothing is shared (V5_00: 0.13-0.31 on average).
- Response one batch ahead: at levels not seen before, adding the other levels' rows gives 1.009 (R20) and 0.999 (R4) of own rows only. Rows of the SAME level give 0.693 and 0.733 at revisits, 6 of 6
  streams: that is v5.25's remembered discrepancy, which this idea does not improve.
- Nominal theta, first visits / revisits, RMSE in minutes: raw least-squares filter 0.615 / 0.640 (R20), 0.747 / 0.770 (R4). With SJ's convention 1.016 / 1.002 and 0.982 / 0.903 times that (0.903: 5 of 6
  streams, one of four numbers, with no shared part behind it: no claim). The honest version (theta of the closed segments free, no convention) is WORSE, 1.22-1.57 times.
- Why: a constant offset has squared cosine 0.84, 0.98, 0.99, 0.99 with the tangent at 15, 20, 25, 30 min (0.41, 0.32 at 5, 10): there the offset is a shift of theta. Only the two short levels could
  separate the two, and their error is a different one.

## 8. Where it fails, and what the test does not show
- Nothing in the first two regimes; little below a quarter shared (V5_25: new regimes 2-4 slightly worse, 0.264 -> 0.288, 0.267 -> 0.278, 0.272 -> 0.281; a wrong early segment can pass for a second regime).
- An error that differs by regime (the factory), or that looks like a shift of theta. b drifting in time, or groups of regimes with different b: not tested.
- The basis is additive and so is every synthetic discrepancy here; the simulator too (its tables make the archive's searches cheap). A discrepancy with interactions was not tested.
- Regimes 0.15 apart are assumed; near-returns would be merged. One run per stream, one budget; noise sd 0.2 known to all. Target bias of the give-back about 0.025. b^ enters as known up to v.

## 9. A full study, and whether it is worth it
By the rule fixed beforehand: yes for several parameters, synthetic, as added arms of v5.24's protocol. Not on the present plant rows.
1. Cells: D, S, V at 0 / 25 / 55 / 90 %, d = 3, 5, 8, 32 streams each, plus a non-additive discrepancy (basis then a Gaussian process on inducing points), b drifting, two groups of regimes with
   different b, 15 regimes without returns, near-returns. Theta uniform on the box in the main cell, not family D.
2. Arms: G0, GM, R2, each with and without SJ; the paper's code at 8,192 and 16,384 particles, with and WITHOUT the correction, so that filter, memory and correction stay apart. Both budgets, two runs.
3. Readings as here, plus: SJ given to the paper's code using ITS OWN restarts as segments; scores against the projection and the generating theta; intervals of theta with and without v.
4. Before that, one cheap check on any new plant: do the residual curves of two regimes agree (rho, evidence)? If not, stop: v5.25's regime-wise memory is the right tool there.
My probabilities [guess]: GM+SJ clearly beats the best BRPC configuration in such a synthetic study 0.9 (GM alone probably does); still clearly when BRPC is given the same correction 0.8; the correction
itself is worth 15 % or more with theta over the box and half of the error shared 0.65; any clear gain on the present factory rows below 0.05.

## 10. Files (w2/; run through w2/py.sh, which logs processor time in compute_log.txt)
js.py (the method), sh.py (filter loop, the dropped evidence version), fam.py (families V, W), run.py, exact3.py, table.py, basin.py, extra.py, checks.py (identities, dense algebra, look-ahead), v01_target.py and
v02_back.py (target), diag*.py (development), fac.py + fac.txt (factory), READING2.md + frozen.txt, out/ (one record per stream), dev/, dev_unguarded/, tables.md, out_log.txt. Nothing outside this folder was
written, nothing committed, no process left running.
