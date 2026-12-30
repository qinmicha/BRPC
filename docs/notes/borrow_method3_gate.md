# Standing rows, round 2: the gate, written before any run (2026-12-30; the clock time of this file's creation is its date)

This file is kept as it is written. Additions are dated and say what had been seen when they were made. The write-up is method3.md.

## Version under test, fixed now: SR2

Histories as particles (every batch belongs to a visit of a stored regime or begins a new regime), weighted by the standing rows ALONE; theta given the history from the random rows through the simulator, with a prior that the history supplies. The parts that are new against round 1:

1. **Graded identity.** Standing responses of visit v of regime r: y = m_r + d_v + b_t 1 + e, with d_v ~ N(0, tau^2 I) a shift of the visit (an exact return is d_v = 0), b_t ~ N(0, omega^2) a shift common to the batch, e ~ N(0, sigma^2 I). sigma^2 from the repeats inside visits (contrasts between standing rows when there are two or more), omega^2 from the batch means of the same residuals, tau^2 from the differences of visit means over completed returns; each with a weak prior (sigma: sd 0.3 worth two repeats; tau: the size of the noise, worth one return). Predictive densities are Student's with the degrees of freedom of sigma^2.
2. **Theta at a return visit v of regime r**, u the regime's visit before: a mixture of three priors, weighted afterwards by the evidence of v's random rows: *fresh* (uniform, prior weight 0.05), *exact* (N(theta_u, S_u), the posterior of visit u), *near* (N(theta_u, S_u + t^2 I)), where t^2 = sum_p E[d_p^2 | standing rows] / sum_p |grad f(x_p, theta_u)|^2 is the measured shift of the standing responses taken through the simulator's tangent; exact and near share the rest by the posterior probability that the shift is zero (prior 1/2). A first visit has the fresh prior alone.
3. **Batch shift**: the random rows of a batch are corrected by the shrunk mean residual of its standing rows before they enter theta's likelihood.
4. The hazard is the repository's rule (1 + changes) / (19 + t) by history; a change goes half to a new regime, half evenly to the stored ones.
5. Standing inputs: chosen once, without data, among 512 uniform inputs so that the simulator's responses of random parameter vectors are spread and not redundant. They enter theta's likelihood once each, with their mean response.
Not in the toy, formulas only: drift inside a visit; choosing standing inputs again.

SR2 is told the simulator, the box and the rows. It is NOT told the noise sd, the batch shift's sd, the size of the simulator's error, or anything of the regimes.

## Arms

- **SR2** with 4 standing rows of 20 and 2 of 4 (the main arms); side arms, no gate: 2 of 20 and 1 of 4.
- **SR0**: SR2 with memory off (a change always begins a new regime, theta always fresh), on the same rows: "no borrowing".
- **SR1**: my replica of round 1 (docs/notes/idea3_repeated_inputs.md, section 4: exact identity, noise sd 0.2 told, hazard 0.02, all rows of a recognised regime pooled), on the same rows. The original code is gone from the scratch folder; this is written again from the note.
- **PF**: the present filter (`mix learned`, the repository's code, noise floor 0.04 as always) on batches of random rows only, same truth, same number of rows. Only in cells E and F (it costs ten times the others).
BRPC is not run in the toy.

## Streams (seeds 43100-43189; development, checks and timing on 43190-43199 only)

v5.31's simulator and error function (the error depends on theta), 5 parameters, noise sd 0.2, 15 regimes of 10 batches. One truth a seed, shared by the cells:
- **E** exact returns: 5 levels x 3 visits.
- **N0.5, N1, N2** near returns: at every return the level's theta has moved from its value at the visit before, in a random direction, so far that the true response changes by 0.5, 1, 2 noise sds (root mean square over reference inputs).
- **F** nothing returns: 15 levels.
- **M** masked (v5.33's construction): 5 base levels twice and one masked copy of each (a new theta whose response is the closest found to the base's).
- **B** E with a shift common to all rows of a batch, N(0, 0.2^2), a new one every batch (20 rows only).
Each at 20 rows and at 4 rows (the first rows of the same batches; M at 4 rows only if the time allows). How many streams a cell is written here before the gate cells start.

## Scores and gate

RMSE of theta against the target, per stream; ALL batches; RET the batches of return visits; MSK the batches of masked regimes. Ratios paired by stream, geometric mean over streams, with Student's interval on the logarithms.

- **G1 borrowing pays at exact returns.** E, RET: SR2 / SR0 <= 0.50 at 20 rows and <= 0.70 at 4 rows.
- **G2 it fades, it does not break.** RET, SR2 / SR0: N0.5 <= 0.70, N1 <= 0.85, N2 <= 1.00 at 20 rows; <= 0.80, 0.90, 1.00 at 4 rows. And against round 1 where round 1 failed: N2 at 20 rows, RET, SR2 / SR1 <= 0.90.
- **G3 never more than a few per cent behind no borrowing.** ALL, SR2 / SR0 <= 1.03 in E, N0.5, N1, N2, F, B and <= 1.05 in M, at both row counts; in M on MSK <= 1.15.
- **G4 the exact case is not given away.** E at 20 rows: SR2 / SR1 <= 1.50 on RET and <= 1.15 on ALL.
- **G5 batch shift.** B: SR2 / SR1 <= 0.90 on ALL, and SR2 / SR0 <= 0.60 on RET.
- **G6 against the present filter on random rows.** ALL, SR2 / PF: E <= 0.80 at 20 rows and <= 0.90 at 4 rows; F <= 1.10 at 20 rows and <= 1.25 at 4 rows (the price of rows that are not random).

**PASS**: all six. **STOP**: G1 fails at 20 rows, or G3 is missed by more than 0.10 in E or an N cell. Anything else: "needs work", naming the parts.

## Checks before the gate cells (development seeds)

(a) the posterior over histories equals brute force over all histories of a short stream to 1e-9, with the variance components held fixed; (b) the sample with a normal prior reproduces a quadrature of the same integral (evidence within 5 %, mean within Monte Carlo error) in two parameters; (c) no look-ahead: the output at batch t does not change when later batches are altered; (d) with tau = 0, sigma told and omega = 0 the history weights are round 1's formula.

Limits: two processes at most, two hours of computing in all, one run an arm.

## Added before the gate cells started (2026-12-30, by this Mac's clock the time of this edit; about 12 minutes of computing used)

Seen so far, all on development seeds: the four checks passed at the first run (sr_check.log: histories against brute force 4.8e-09 and 3.7e-08; sample against quadrature 0.9996 and 1.0055; no look-ahead; round 1's density to nine places). One development stream (43191, cells E and N2, sr_dev1.log): E at 20 rows, ALL / RET: SR2 0.065 / 0.024, SR0 0.100 / 0.095, SR1 0.066 / 0.026, PF 0.059 / 0.026; E at 4 rows: SR2 0.234 / 0.135, SR0 0.439 / 0.476, SR1 0.283 / 0.208, PF 0.315 / 0.311; N2 at 20 rows: SR2 0.095 / 0.088, SR0 0.114 / 0.116, SR1 0.115 / 0.118; N2 at 4 rows: SR2 0.398 / 0.415, SR0 0.484 / 0.537. So I expect G6 to fail in E at 20 rows (the present filter on random rows did as well as SR2 there) and the side arm with one standing row of four to be poor (it declared 4 changes of 14). Nothing in SR2 was changed after these runs; one bug was mended in the replica SR1 (an index in its pooled rows), before any SR1 number existed.
Masked regimes take 188 s a seed to draw (seed 43192, sr_dev2.log).

**Streams:** seeds 43100-43105, 6 streams a cell, for E, N0.5, N1, N2, F at 20 and 4 rows and B at 20 rows; M on seeds 43100, 43101, 43103, 43104 (4 streams) at 20 and 4 rows. PF in E and F as said, and, added now as exploratory without a gate, in N2 (what the present filter does at near returns is needed to read G2). Two processes, three seeds each.
Three measurements on the generator, no method and no gate, were also made (sr_measure.py): how often two regimes agree at standing inputs, what full-weight standing rows do to the projection, and what a nearest earlier input is worth.

## Added 2026-12-30, 03:16 by this Mac's clock, while the gate cells were running (seen: E, N0.5 and N1 of seeds 43100 and 43103)

On these two seeds the present filter on random rows is as good as SR2 or better in E at both row counts (ALL 0.087 against 0.112 and 0.104 against 0.129 at 20 rows; 0.288 against 0.299 and 0.256 against 0.313 at 4 rows), so G6 will probably fail in E. The cell where standing rows have a function that no filter on random rows can have is B (the batch shift), and PF was not planned there. Added now, exploratory and without a gate, to be run after the two processes have ended: **PF in B** on the six seeds (random rows only, the shift in every row).

## Added 2026-12-30, 04:02, after the gate cells had ended and before PF ran in B

The gate cells used about 100 minutes, the work before them 12. PF in B therefore runs on four seeds, not six (43100, 43101, 43103, 43104; each needs the world drawn again, 45 s, and 35 to 50 s of the filter), so that the whole stays within two hours. Nothing else will be run.
