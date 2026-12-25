# v5.27 specification: the simulator's shared error, learned over regimes, in the particle filter for several parameters

Status: written 2026-12-25 (Chicago), before any run of this study, after two independent reviews (of this text, then of the code); v5.24's decisions are filled in. Origin: direction 2
(idea2_shared_error.md). Seen so far: seeds 9530-9559 and 9700-9737 (development), 9650-9699 (pilot). The main cell has their generator, so it can confirm them, not widen them. RESERVED: stream seeds
7000-7999. Development seeds 9530-9543 and 9700-9799; never 1090-1092, splits 500-529. New code in tools/recall_shared/, results in figs/recall/s27/; calib/ and tools/recall_multi/ do not change.
CORRECTED on 2026-12-25 after the start of stage 1 (08:30) and before any result was read, after a second review of the code; no limit and no file that makes a record changed: (1) behind a failed G nothing
else is computed or printed; (2) A's PB is chosen by the raw reading, which its split uses; (3) P's sentence claims the full rule against P* only; (4) U and F are printed once more without the running
regime's own rows in the archive, and these ratios can only take the name of a shared error away; (5) a missed no-harm limit is "no harm not shown", "harm" only where the whole interval of the missed ratio
lies above 1; (6) V5T's turn and size hold in expectation only, the realised ones are printed; (7) V5_25 is judged by C+SJ / C alone, as written, the code had asked both filters; (8) the report has the
factory finding. The numbers mark the places below.

## Why
1. With a discrepancy no filter gets the first batches of a regime right, and a better prior for theta does not help (direction 1: 0.96 [0.90, 1.00] of GM): the likelihood takes a structured error for
   white noise. If part of that error is the same in every regime, closed regimes show it and it can be taken out before the next one.
2. Theta RMSE after segment 1, correction / same filter without it: pilot 0.62 [0.56, 0.68] in family D, 1.00 without discrepancy, 0.97 [0.93, 1.00] with nothing shared. Development with the method below,
   40 streams of the main cell: G0 0.75 [0.71, 0.79], GM 0.83 [0.76, 0.93] (the worst 1.7, one segment in a wrong basin); response 0.76 and 0.78, better in every stream.
3. Where that gain sits (G0): returns 0.74 and 0.52 (batches 1-2, 3-10), first visits 0.94 [0.90, 0.99] and 0.95 [0.81, 1.12]. At returns recall and more witnesses cannot be told apart. Where no regime
   returns (V5U, 12 streams, up to 14 witnesses) it is 0.77 [0.66, 0.88] for G0, 0.77 [0.65, 0.89] for GM: that is the shared error.
Question: does it lower theta error and response error, and how much of the advantage over the paper's method is filter, how much memory, how much correction?

## The method under test (SJ; no constant is changed after this text)
- Model of regime r: y = f(x, theta_r) + b(x) + c_r(x) + e; b shared, c_r the regime's own part. Target theta*_r = L2 projection of the regime's truth on the simulator.
- Segments, no change point given: a segment ends when more than half of the posterior mass was born after its start, and the next one starts where most of that mass was born. Closed segments of at least 4
  batches enter the archive: theta^ = least squares over the box on the segment's RAW rows (b^ is not used, so an error of b^ cannot confirm itself).
- Groups: two segments are one regime if ONE theta explains the rows of both: (SSE together - SSE apart) / residual variance <= d ln(rows), i.e. BIC. A segment joins the group it fits best, or opens a new
  one; the group's rows are then fitted again together, theta_g, and its residuals are y - f(x, theta_g), g = 1..G. A regime that returns is one witness, not two.
- Curve of a group: ridge fit of its residuals on an additive basis (constant; per input a line, M cosines). M (5, 10, 20 or 40) and the variance beside the curve (1, 2, 4 or 8 times noise^2) are those
  with the largest marginal likelihood of all residuals, chosen at every closing; prior mean square of a curve = residual mean square less that variance, at least a quarter of it.
- Shrinkage: dbar = mean curve; T = sum_g |delta_g - dbar|^2 / (G - 1); rho = max(0, 1 - T / (G |dbar|^2)); b^ = rho dbar; v = rho T / G. While rho = 0 (always for G = 1) the run is the present filter.
- Likelihood of batch t: y - b^(x) in the place of y, s_t^2 = max(0.2^2 + v, min SSE of the corrected rows / rows) (family S, noise given: 0.2^2 + v). b^ is made of batches < t.
- The posterior mean is reported as it is. The pilot moved it back by what a parameter shift imitates of b^; with and without that step the W5 RMSE differs by 0-4 %, so it is left out, with its two
  constants. The price is a floor that more data do not remove: the target of the corrected problem is off by rms 0.02-0.05, largest 0.14 (four development streams).
- Forecast of batch t from the state after t - 1, EVERY arm: mean of f over 128 particles, + b^ (0 without SJ), + ridge fit of the open segment's own residuals (ten cosines per input).

## What the review changed in the method, and why
- Grouping. The pilot joined segments whose theta^ were within 0.15 in every coordinate; that split a regime in 58-92 % of the V streams, and its own part counted as shared. Most split pairs differ by
  theta^'s sampling error, 21-35 % by another basin that fits nearly as well; a tolerance scaled by theta^'s uncertainty repairs the first kind only, BIC on the rows both.
- Basis. With ten cosines an error in cosines 11-23 is not seen (reviewer: rho about 0, ratio 1.005, no harm). More cosines alone add noise to every smooth curve; a Gaussian process over all inputs would
  have to learn products from a few hundred rows. Choosing M needs no truth and costs milliseconds.
- Development of the two changes (GM, smaller budget): 5 groups for 5 regimes in 38 of 39 streams of the main cell, but 4 for 5 in 2 of 5 streams of family D, whose regimes can lie 0.2 apart; M chosen
  against ten cosines 0.99 [0.95, 1.04] in the main cell, 0.84 against 1.04 of GM in V5R (5 streams).
- Outside every M stay products of inputs and more than 40 cosines. They cannot move the target (of the simulator's tangent 0.1 % lies outside ten, under 0.01 % outside 40 additive cosines) and remain
  noise to the filter. This is the scope of the claim: shared errors that are additive in the inputs.

## Arms (two repetitions; change points not given unless said; candidate C = G0, see below)
| arm | what it is | where |
|---|---|---|
| G0, GM, G0+SJ, GM+SJ | v5.24's filter without memory, and with stored regimes as jump prior (m = 1/2), as frozen there; the same with the correction | all cells |
| C+SH | the same groups and basis, but b^ = posterior mean under b and c_r Gaussian, averaged over their sizes (0 included) and smoothness with the marginal likelihood | all cells, d = 5 |
| C+AVG | plain mean of the curves, rho = 1: what the shrinkage is for; smaller budget | V5_55, S5, V5_00 |
| R2, R2+SJ | told the change points: restart from the box by a guided sample, then G0; segments close there | V5_55 |
| C+b | told the TRUE b: how much there is to gain; no role, smaller budget | V5_55 |
| E, E+SJ | exact filter of the flat model (grid, 97 points per axis), raw and shown what G0+SJ was shown | d = 3 |
| P | the paper's code (tools/recall_multi/paper_arms.py), matched noise s_t: B-BRPC-F, C-BRPC-F, BRPC-F with 8,192 and 16,384 particles, raw and clipped to the box, B-BRPC-F with hazard 0.02 at 16,384; one run | below |
| P+SJ own | B-BRPC-F, both sizes, with an SJ archive of its own: a segment ends where ITS record says that theta was restarted (full, wcusum) | below |
| P+SJ ours | the same code shown the corrected responses and s_t of G0+SJ (larger budget, repetition 1), i.e. with our segments | below |
- P in V5_55 on the first 32 streams and in D5 on 16, all configurations; the three methods at the published 1,024 particles are printed beside them in V5_55, never quoted alone. In the other d = 5 cells
  with a discrepancy (not V5_00) PB = B-BRPC-F at 16,384 and PB+SJ own on 12 streams, a description without limits.
- P+SJ own: b^ changes from the batch after the restart, rows assimilated earlier keep the b^ they were shown; noise scale s_t^2 = max(0.2^2 + v, min SSE of the rows less b^ / rows) with ITS archive's b^
  and v. The paper's code has no switch that carries its discrepancy over a restart of theta: a restart opens an empty one.
- Budgets (stay / jump points): d = 5: 4,096 / 512 AND 16,384 / 2,048, a reading holds only if every condition holds at both, the larger is the main one in text. d = 3: 4,096 / 512.
- Decided from v5.24 (digest of its report in tools/recall_shared/decisions.py). The gate holds: v5.27 starts. C = G0, because the stop rule S failed (GM / R2 on first visits 1.112 in S3, 1.163 and 1.182
  in S5, limit 1.10); GM and GM+SJ run in every cell, "both filters" are G0 and GM. The constant hazard joins P: in D5 it beat B-BRPC-F at 1,024 particles (0.527 against 0.584) but never ran with more. The
  best configuration in D5 was BRPC-F with 16,384, clipped: 0.300, G0 / it 0.99 [0.72, 1.41]; the family's mean target, a constant, has 0.300 too. It has no detector and is named beside P*.
Left out: direction 3's pooled rows (unplanned find, changes the memory), direction 1's learned prior (no gain), d = 8 (filter validated to d = 5), near-returns (v5.24's family N has them).

## Streams (AddSinFamily, eight inputs, 20 rows a batch, 5 regimes x 3 visits x 10 batches, box [0, 3]^d; v5.24's designs unless said)
V<d>_<share>, main cell V5_55: theta_r uniform on the box, at least 0.15 apart; b and c_r additive (per input a line and the four lowest cosines, Gaussian coefficients), expected mean squares share x 0.327
and (1 - share) x 0.327 (family D's size at d = 5). Ambiguous regimes are drawn again by family D's rule (gap >= 0.2, target in [0.2, 2.8]). That rule prefers some errors, so the shared part of what the
projection leaves is about 0.46, not 0.55, in the main cell; the realised share stands in the report beside every cell. S and D are v5.24's families.
| cell (d = 5, share 55 %) | what changes | what it could break; prediction for C+SJ / C |
|---|---|---|
| V5U no return | 15 regimes, one visit each | nothing can be recalled, most witnesses; 0.70-0.85 |
| V5W no guard | ambiguous regimes are kept (pilot: 28 % of the targets in another basin than the generating theta) | the projection itself; pilot 0.86 [0.80, 0.92], generating theta 0.83 |
| V5R rough | b and c_r are cosines of degree 11, 13, 16, 19 and 23 | the basis; ten cosines alone 1.00, with the choice of M 0.75-0.90 |
| V5I interactions | half of the mean square of b and of c_r sits in 12 random products of cosines of two inputs | outside every additive basis; 0.85-0.95 |
| V5T drift | b turns by 90 degrees over the stream, in equal steps at the segment borders, size constant, both in expectation (6): from one random curve to an independent one (60 development seeds: 63 to 114 degrees, last size 0.69 to 1.41 of the first); every visit has its own target | b^ is an average of old errors; below 1.05 |
| V5M two groups | regimes 1-3 share one b, regimes 4-5 an independent one of the same size | b^ is wrong for whoever comes next; 0.85-1.00 |
| V5Q noise unknown | true noise sd per stream log-uniform on [0.1, 0.4], every arm and P told 0.2 | groups, basis and floor use a wrong noise; below 1.05 |

## Scoring (fixed)
- Windows of v5.24: W1 first two batches of later first visits, W2 of returns, W3 and W4 batches 3-10 of each, W5 all batches after segment 1. Theta RMSE against the projection; in all V cells also against
  the theta that generated the data. Response: RMSE of the forecast against the NOISELESS response at batches 2-10 of every segment after the first; P: its own (+ b^).
- Ratios paired by stream, runs pooled, 95 % bootstrap over streams (2,000). "Clearly lower" (against the paper's code) = ratio <= 0.85, upper end < 1, better in at least three quarters of the streams.
- W5 counts two things that the correction lowers: the shared error and, when a regime returns, the 1/G of its own part c_r that b^ holds. Only V5U and first visits (F) tell them apart, and only as far as
  no segment was closed too early: that puts the running regime's own rows into the archive (4; development: 6 % of V5U's segments, 2 % of its batches; without them W5 is 0.76 instead of 0.77 for G0).
- Printed for every cell, without a role: groups against regimes (archived and mixed segments, regimes split, groups merged, rho, M), the realised share, and the correction's own simulator work (parameter
  vectors x rows per batch, with the additive tables and as another simulator would need it).

## Stage 1: V5_55 48 streams, S5 16, V5_00 16, V3_55 24, V5U 24, V5W 24; seeds from 7000
G. Gate, V3_55, W5: RMS distance of G0 to E and of G0+SJ to E+SJ <= 0.25 x the exact arm's RMSE, and the correction's ratio G0+SJ / G0 within 10 % of E+SJ / E. Failed: nothing else is read or printed (1).
N. No harm, GM+SJ / GM and G0+SJ / G0: S5 on W5, theta and response, <= 1.02 with the upper end <= 1.05, on W1 and W3 <= 1.05 with the upper end <= 1.10; V5_00 on W5, theta and response, <= 1.05 with the
   upper end <= 1.10, on W1 and W3 <= 1.10 with the upper end <= 1.20. Each filter has its own verdict, the candidate's can end the study (STOP). A miss reads "no harm not shown", or "harm" where the whole
   interval of a missed ratio lies above 1, here and in every cell (5). If GM+SJ misses N, "no harm where nothing is shared" is written for G0+SJ only, and every number of GM+SJ is marked with the miss.
C. V5_55, theta, the primary reading: G0+SJ / G0 and GM+SJ / GM on W5 with the upper end < 1 and better in at least three quarters of the streams. Size in words, by the interval alone: "at least 15 %" if
   the upper end <= 0.85 at both budgets, "less than 15 %" if the lower end > 0.85 at both, else numbers alone. CHANGED after the development results were known and before any run of the study: until then
   C also asked for a ratio <= 0.85. The variance argument expects 0.82-0.87 at first visits, so a point rule there is a coin flip (GM, one budget, 48 resampled streams: old rule 0.65, new 0.83).
Y. Response, V5_55: C+SJ / C <= 0.90 with the upper end < 1, better in three quarters of the streams.
T. The same theta ratios against the generating theta: upper end < 1, else the claim is about the projection only.
F. First visits, V5_55, where nothing can be recalled: W3 <= 0.90 with the upper end < 1, W1 <= 1.05 with the upper end <= 1.15, both filters. (W3, one filter, one budget: met in 0.16 of resampled
   development studies.)
P. Against the paper, V5_55: C+SJ / P* clearly lower on W5 (P* = the configuration and reading with the lowest W5 RMSE of the cell, chosen after the run, which favours the paper), the upper end < 1 against
   EVERY configuration and reading, and C+SJ better than the constant prior mean on W5. The sentence says "clearly better" of P* only (3).
A. Whose advantage, V5_55, W5, theta and response, printed with intervals from PB = the B-BRPC-F size with the lower raw error (2) to GM+SJ: ln(PB / GM+SJ) split as filter PB / G0, memory G0 / GM,
   correction GM / GM+SJ; and in the other order: correction PB / (PB+SJ own), filter (PB+SJ own) / (G0+SJ), memory (G0+SJ) / (GM+SJ). To G0+SJ the same without memory. A share is quoted as the range of
   the two orders. Two sentences have limits: "the correction also helps the paper's code": (P+SJ own) / P, same size, clearly lower at both sizes; (P+SJ ours) / P beside it says what its own restarts
   cost; "our advantage is more than the correction": C+SJ / the best P+SJ (own or ours, either size, either reading) clearly lower.
H. SJ or SH: all claims are read for SJ. (SH / SJ on W5 was known when this rule was written, 0.98 [0.92, 1.03] with GM; with G0 it is 1.00 [0.98, 1.03]: SJ is expected to stay.) SH takes its place in
   later work only if C+SH / C+SJ <= 0.95 with the upper end < 1 on W5 in V5_55 and C+SH meets every condition of N that is put to C+SJ; sentences about the correction then have to hold for both.
U and W. C's rule and Y's limits on V5U and V5W, F's on V5U, T's on V5W. If W fails, every claim says "unambiguous regimes".
What C's gain may be called: if U holds, the shared error's (and if F fails, that is said beside it); if only F holds, the same for first visits of the main cell only. C holds, U and F fail: it may be
   recall of the returning regimes' own part, and no sentence names a shared error. Here U and F count only if the upper end is < 1 (U: W5, F: W3; both filters and budgets) also over the batches whose
   archive held no row of the running regime; the sentence quotes these ratios (4).
STOP. The study ends after stage 1 if G fails or the candidate C+SJ misses N, or if in V5_55 the theta ratio C+SJ / C is above 0.95 or its upper end is not below 1 at either budget. Then the correction is
   not adopted for theta, nothing is retuned, no stream is added, and the report says whether the response gain stood alone. Otherwise stage 2 runs in full; it never changes a verdict of stage 1. CHANGED
   after the development results were known and before any run of the study: until then a miss of N by either filter ended it. In studies resampled from 16 development streams of V5_00 G0 meets N in 0.98,
   GM in 0.46, both in 0.45, because of one stream (9700, smaller budget) that settles in another basin. GM alone does that there in one of two runs, but the correction is worse in both (W5 0.227 and 0.224
   against 0.116 and 0.187, ratio 1.45); over the other streams GM+SJ / GM is 1.01 [0.98, 1.04]. N's limits are the same. The report states this change and C's.

## Stage 2: d = 5: V5_25 48 streams, V5_90, D5, V5R, V5I, V5T, V5M, V5Q 24 each; d = 3 with E: S3, V3_00, V3_90, D3, 24 each; PB also on V5U and V5W; seeds from 7000
D. Family D: C, Y, P and A once more on D5; "clearly better than the paper" also needs C+SJ better than the prior mean on W2 and W5. The family's mean target is printed as a second constant.
S. Share: C+SJ / C at 0, 25, 55 and 90 % in one table, no limit; it should fall with the share, and if not, what is learned is not the shared error. V5_25 has limits for C+SJ / C, the other filter is
   printed beside it (7): W5 <= 1.05 with the upper end <= 1.15; W1 and W3 <= 1.10 with the upper end <= 1.25 (pilot: W3 0.995 [0.76, 1.38]).
B. V5R, V5I, V5T, V5M, V5Q, each read alone: "no harm" = GM+SJ / GM and G0+SJ / G0 <= 1.05 with the upper end <= 1.15 on W5 (V5M also on W1, V5T also on the last five segments); "the gain survives" = C's
   rule for C+SJ / C. Every sentence about robustness lists the cells that failed. A cell that misses "no harm", in either wording (5): the method needs that condition, and it goes into the abstract.
G and N are read once more at d = 3 (G in all four cells, N in S3 and V3_00) and end nothing: a miss of G in any cell drops all else on d = 3 (1), a miss of N a filter's no-harm sentence there.

## What each outcome means
- C, U and P hold: the shared error is a second thing to borrow besides theta, with the stated size at the stated share. C without U and F: perhaps another form of recall. P without C: filter and memory.
- "The correction also helps the paper's code" holds: it is a module, to be presented as such. C+SJ / best P+SJ not clearly lower: the advantage is mostly the correction.

## Checks before the first run (development seeds, code reviewed by another hand; all done, tools/recall_shared/test_v527.py and faults_v527.py)
- With b^ = 0 the filter equals recall_multi's and the stepwise paper code paper_arms.run, number for number; the algebra against dense and simulated references; no look-ahead and no truth, P+SJ own
  included; the streams' sizes, shares and targets; every reading on hand-made cells, met and missed; planted faults are caught; a small development launch of both stages, then the freeze.

## Cost (processor seconds measured on the loaded machine; six single-thread workers)
- A stream takes 445 s in V5_55 with the paper's code, 144 s where only PB and PB+SJ own run, 30 s at d = 3. Stage 1: 8.4 h, about 1.4 hours; stage 2: 13.0 h, about 2.2 hours.

## What may be said if it holds, and what not
- May be said: "On synthetic streams with five parameters and unambiguous regimes, where part of the simulator's error is common to the regimes and additive in the inputs, a particle filter that learns
  that part from the regimes it has closed, without being told when they change, lowers the error of the projected parameters by x % and of the one-batch-ahead response by y % against the same filter, and
  by z % against the best of seven configurations of BRPC; filter, memory and correction carry a, b and c of it (ranges); it does no harm where nothing is shared." If GM+SJ misses N, the last clause is
  G0+SJ's alone, and b (the memory) and GM+SJ's other numbers carry "GM+SJ did not meet N". With realised share and failed cells; "unambiguous" goes if W holds. "Common to the regimes" needs U or F.
- Beside it: no gain in the first two regimes; part of the gain at returns is recall; b is identified only if theta varies over the regimes and no parameter shift imitates it; the noise level is told
  except in V5Q; the correction's searches cost 82,000 parameter vectors x rows a batch beside the filter's 100,000 (smaller budget), and 2.4 million with a simulator that is not additive.
- The factory rows are NEGATIVE and are reported with it (pilot, 12 development streams of v5.25): the response at new levels is 1.00 of that from own rows.
- Not to be said: anything about plant data or other simulators; "the true parameter" without "projected" (unless T holds, then both are named); robustness beyond the cells run; more than five parameters;
  interval coverage; "first" or "new" before a literature search.
- Expected before the run: C 0.75 (GM decides it), U 0.85, F 0.1, Y 0.95, P 0.8 in V5_55 and 0.4 in D5, W 0.6, more than the paper's code with the same correction 0.8, a break cell that misses "no harm"
  0.5 (V5T or V5M), G 0.9 in V3_55 and 0.5 in D3 (development: 0.18 and 0.26). N 0.95 for G0, 0.45 for GM; stage 2 is reached 0.85. Likeliest: C and U hold, F fails.
