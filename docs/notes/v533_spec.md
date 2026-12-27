# v5.33 specification: when theta and the simulator's error return apart, which evidence should say that a regime is back?

Status: 2026-12-26 (Chicago). FINAL before the run. Design accepted, study code written, both reviews done (one round each); not launched, no study stream built. What the reviews changed stands at the end. Designed while v5.32 was running, without its results; v5.32 has ended since. Its result added the reference `mix` and one paragraph below; the questions, limits and rules are as they were.
RESERVED, never used: everything v5.32 lists, and v5.32's own 32100-32299 and 4700-4739. Code: tools/recall_apart/, results figs/recall/s33/; calib/ and the other packages are imported, not changed. First of at most two rounds for this idea.

## Question
The paper asks when regime-specific history improves online calibration of an imperfect simulator. With an imperfect simulator a regime has two parts, theta and the error delta, and "the old regime is back" can be true of one and not of the other.
A general online iHMM has one set of state parameters and recognises a state by the predictive likelihood of the response under them (Yiu et al. 2026, arXiv 2604.14322, eq. 12); there the two parts cannot come apart. **When they do: does our filter still
recognise the right old theta, how much does borrowing then help or harm theta, and which evidence should decide: theta alone, the response alone, or both?**

## What the true theta is when the error changes
y = eta(x) + e in a regime, eta(x) = f(x, theta) + delta(x). **theta is the projection target**: theta = argmin_u E_x (eta(x) - f(x, u))^2 over the inputs' law (Tuo and Wu 2015; Plumlee 2017). As in v5.31 the generator draws theta, then removes from delta
its projection on the simulator's tangent at theta, so theta is a stationary point; a level is kept only if the search finds no better basin farther than 0.15, no other minimum of a coordinate's profile (the others held still) lies within 20 % of the misfit, **and theta is identified by the response: every other basin farther than 0.15 in some coordinate,
all five refitted, leaves at least 20 % more misfit** (starts: the local minima from 256 places; refits on 16,384 common reference rows, a Sobol set). The last check is new: profiles miss basins that differ in several coordinates. It is made for every base level, every masked copy and every
error function, in all cells; the 20 % is the older check's. **Every new error
function is projected again at the same theta and checked again**, so "theta returned, the error changed" is exact, up to that search; v5.31's audit is repeated afterwards. What follows from the definition:
1. **The same response means the same theta.** "theta new, response the old one" does not exist; where someone claims it, two minima fit equally well and no data can decide. A case D with an identical response would score arms against an arbitrary label.
2. **A small change of theta cannot be masked**: to first order it moves the response inside the tangent space, which delta may not contain. A wrong loan that looks right needs a DISTANT second basin.

## The four cases, judged
| case | verdict |
|---|---|
| A: theta back, error back | well defined; v5.31's cell C; the reference |
| B: theta back, error changed | well defined; **the main case** |
| C: theta new, error unchanged | defined only as "the same error FUNCTION delta(x, theta)": the same curve in x is impossible, another tangent is removed. These are the first visits of cell A, so no cell of its own. None of the rules can lend an error without its theta |
| D: theta new, response nearly old | not definable with an equal response (point 1); defined as the closest response found among screened candidates for which theta is really new and identified, below |

**How D is made.** Take a level with response eta_o and the other local minima u of its own least-squares fit (256 starts), interior, at least 0.3 away. At u the residual eta_o - f(u) is already orthogonal to the tangent. Set the new theta = u and
delta = c (eta_o - f(u)): for c = 1 the response is eta_o itself and u is not the best fit. c is the largest of 0.9, 0.8 .. for which u passes both checks above; among the 24 best minima the copy whose constructed curve is closest to the old one is
taken, by the mean square of the difference of the two curves on the common rows. So it is the closest found among screened candidates, not the closest there is. No free number but the checks' 20 %. It is a worst case by construction and is called so: nothing says how often a plant does this.
Development, six streams (minimum, median, maximum): the response moves by a mean square of 0.030, 0.052, 0.069 in D, against 0.087, 0.152, 0.269 between two visits of a level in B (four streams, before the reviews), with noise 0.04; one coordinate of theta moves by 0.95, 1.6, 2.0.
**So the response is nearer to the old one where theta is new (D) than where theta is old (B)**: this pair of cells separates the two kinds of evidence. The error of a masked regime is small (0.009, 0.028, 0.062; the others 0.05 to 0.13). A base level is refused
and drawn again when its closest copy found has c < 0.3 or a distance above 0.08, or when it has none, so D's levels are selected; the report counts the refusals, those for want of identification apart, for base levels and for copies.

## The rules: one family with one number
Origin of a regime born at batch t: new (theta ~ U, new error), or cloud k with its error (theta ~ S_k, delta = delta_k), or cloud k with a new error; prior a_0 = 1/2, rho a_k, (1 - rho) a_k, a_k = 1/(2C). With r(theta) = y - f(x, theta):

    J_t(theta) L_t(theta)  becomes  c_t [ a_0 U + sum_k a_k S_k(theta) G_k(theta) ] L_t(theta),     G_k = 1 - rho + rho B_k(theta)
    B_k(theta) = mean over the closures j of cloud k of   N(r_t(theta); A_j r_j(theta), tau^2 V_j) / N(r_t(theta); 0, tau^2 (K_tt + g I))
    A_j = K_tj (K_jj + g I)^-1,   V_j = K_tt + g I - A_j K_jt,   r_j = residuals of the last 10 batches of closure j at the SAME theta

- **`theta`: rho = 0.** The present filter. The error is noise of variance s_t^2; whether it is back is not asked.
- **`response`: rho = 1.** The regime is back only if its whole response is: theta near S_k AND the stored error predicts the new batch.
- **`both`: rho = 1/2**, not tuned. Theta can be back with or without its error. Not a product of two scores: a mixture over an unknown yes or no.
- **What is exact and what is not.** B_k is an exact ratio of Gaussian-process predictives given kernel, g and tau^2 (v5.31's choice from the last four closures; 1 / tau^2 the posterior mean of the precision). In the code everything is in logs, and B_k is left out only where a_k S_k rho times an upper bound of B_k is below 1e-17 of a_0 U. With the process's own
  likelihood in place of L_t, L_t B_k would be the exact predictive of the batch given the old rows. L_t stays v5.24's working likelihood, so all three rules are **modular, not one joint posterior**.
- **c_t is a cut**: it gives the births of batch t together the mass they have under rho = 0. So the error's evidence says WHICH regime was born and never WHETHER one was. This is a rule of ours. Without it staying particles, which have the working likelihood
  alone, compete with births that also know the old error, and the filter restarts inside regimes: in development 100 recorded changes for 14 true ones in A. "Everything else identical" holds only with it.
- **No row counts twice.** Rows of closure j made S_k and enter B_k only as the condition on which y_t is predicted; y_t is in L_t and in a RATIO of two densities of y_t. S_k and the kernel do share the closed rows (empirical Bayes); no row of batch t
  is in either. Only the batch of birth is used: evidence from ten batches after it was tried (before c_t existed), cost more and did not help on D.
- The Metropolis target uses the same bracket at the batch of birth. A particle of q > 0 has its theta at birth in r_j.
- **Same tries for all, fixed in advance**: tries in batch t: 512 + 512 min(24, floor(t / 4)) for every arm, ordinary runs (large runs 2,048 in place of the first 512), a function of the batch number alone; floor(t / 4) is the most clouds that can be stored by then, 24 the archive's size.
  An atom drawn from a stored cloud is a try like a guided place. An arm with C clouds draws 256 C atoms and the rest as guided places, never fewer than 512 + 256 C; `reset` and `pooled` draw guided places alone. Otherwise the borrowing arms would search more than `reset`, which favours them
  in Q1 and hides harm in Q3, and a total that follows the arm's own archive would make the search depend on how many regimes an arm stored. With `jump` places alone all are v5.32's arms number for number (test).

Arms: `theta`, `response`, `both`; references `reset` (nothing borrowed), `pooled` (v5.32's, one broad prior T fitted to all clouds) and `mix`. Two repetitions. None is told a change, a level or an error.
**`mix` is v5.32's law that was called `both` there**: 1/4 U + 1/4 T + 1/(2C) on each cloud. It has another name here because `both` means two kinds of evidence. It uses theta evidence alone (rho = 0), has the same tries, ordinary runs only, no forecast, **and no word**:
it is there to see whether a broad part softens the harm on masked regimes in D. Added after v5.32's result and before any study stream; chosen because of that result, which is said wherever it is named.
**Forecast (supplement)**, one repetition of the three rules: the first ordinary one: v5.31's `recall` and `own`. A store's rows are used with the probability that its ERROR is back, by CLOSURE: a_k S_k rho B_kj / (closures of k) over the bracket, B_kj the
ratio of closure j, at theta at birth; for `theta` a_k S_k over J with all closures of the cloud, which is v5.31's and v5.29's rule: theta back means error back.

## Streams (d = 5, v5.31's simulator, 15 regimes x 10 batches x 20 rows, noise sd 0.2, error of nominal mean square 0.10)
- **A**: 5 levels x 3 visits, one error function. 24 streams, 33100-33123. (v5.32's C with new seeds.)
- **B**: 5 levels x 3 visits, every VISIT its own independent error function. 24 streams, 33140-33163. The other end of the scale: partly changed errors lie between A and B and are not run.
- **D**: 5 base levels x 2 visits with one error function, and one masked copy of each, after its base's first visit and never next to its base. 30 streams, 33200-33229.
Searched on 2026-12-26 with v5.32's rules for 33000-33399 in the repository and the scratch folder (file names only in s31 and s32): no use. To be repeated at the launch. Development: 33000-33099. No plant rows: nobody knows there which part returned.

## Scores
As in v5.32: theta RMSE per stream (squared errors of the repetitions averaged), ratios paired by stream, geometric mean, 95 % t interval on the logarithms, median, streams below 1; BETTER: upper end < 1, WORSE: lower end > 1, else UNDECIDED. Cells never pooled.
- **RET**: first two batches of returns (in D of the base levels); **MASK**: first two batches of masked regimes; **MASK10**: averaged over all ten, which says nothing about how long a harm lasts; **MASK3**: batches 3 to 10 of masked regimes, without a word; **FIRST**; **ALL**. ALL in D depends on our choice of five masked regimes in fifteen and is named so.
- **Origin**: v5.32's quadratic score over the fixed categories same, new, return to level l, per true change; probability of the right level, a wrong level, new, at every true change; the table of "return to k", zeros too. **False return**: at FIRST and MASK more
  than half of all mass on stored origins after the second batch. The probabilities at the true changes are given after the first and after the second batch; a state means the level it had when the regime was born, since a closure in between may change it. For `response` and `both` also: probability that the error is
back (true at a return whose level was there with the same error function), by cell, in the same bins.
- **Response**, noiseless, batches 2 to 10 of a return (REV) and of a masked regime: `recall` / `own` inside an arm, and `recall` of two arms.

## Readings, fixed now
- **W** first: a contrast made with the large runs (16,384 stay particles in place of 4,096, two repetitions, for `reset` and the three rules) gives the same word, else WITHHELD, which supports nothing. For an upper limit (1.05, 1.10): the same side of it.
- **Q1, does borrowing by theta's evidence still help theta when the error has changed?** `theta` / `reset` on RET in B: a benefit in theta, not a proof that the level was recognised; P(right level) is printed beside it. SUPPORTED if BETTER; ALL in B in the same sentence. Undecided or WORSE: the text may not claim this for an imperfect simulator whose error moves; v5.31's and
  v5.32's sentences then get "when the error returns too".
- **Q2, which evidence?** (a) `response` / `theta` on RET in B: WORSE means "the response alone is the wrong evidence for WHICH regime is back when the error can change". "enough" needs an upper end <= 1.10 on RET in B and BETTER on RET in A; beyond 1.10 the answer is "B undecided". `response` is our modular rule with the cut: births keep the mass that theta's evidence gives them, so theta still says WHETHER; no answer speaks about an iHMM. (b) `both` is RECOMMENDED over `theta` if it is BETTER on RET in A **and** its upper end is <= 1.10 on RET in B and
  <= 1.05 on MASK in D and on ALL in A, B and D. Else we recommend the simpler `theta`.
- **Q3, harm:** `theta` / `reset` and `both` / `reset` on MASK and MASK10. HARM where WORSE. The error's evidence PROTECTS only if `both` / `theta` is BETTER on MASK or MASK10 (both intervals are printed, unadjusted). A window without a reading is called that, a withheld one WITHHELD.
- **Q4, response, supplement:** in B on REV, `recall` / `own` of `theta` and of `both`. If `theta`'s is WORSE and the upper end of `both`'s <= 1.05: "lend the error only with evidence of its own". In A `recall` of `both` / `recall` of `theta`, upper end <= 1.05, must hold beside it. There are no large runs with forecasts: W does not reach Q4, and the report says so. `recall` / `own` compares inside one arm; the absolute errors of both arms are printed beside it. Recognising theta by theta alone together with a separate probability for the error was NOT run as an arm of its own.
- Without a word: everything against `pooled` and `mix`, FIRST, calibration, `response` in D.
Q1 and Q2(b) need all their parts; the others are unadjusted and called so. **The rules say what is supported, forbidden and recommended. Which law becomes the main method is the owner's decision.**

**What would go against us:** Q1 not BETTER; Q3 HARM, which we expect; `response` within 1.10 of `theta` in B and better in A, for then the second kind of evidence would do for WHICH; `both` no better than `theta` in A, for then the second kind of evidence is worth nothing for theta.

## Development (synthetic 33000-33005, final code after the reviews, two repetitions and two large ones; no reading)
Geometric means (range) of paired ratios, 6 streams a cell, ordinary runs.
| ratio | A | B | D |
|---|---|---|---|
| RET, `theta` / `reset` | 0.28 (0.17-0.50) | **0.27 (0.13-0.45)** | 0.34 (0.14-0.87) |
| RET, `response` / `theta` | 0.77 (0.50-1.09) | **3.65 (2.07-7.76)** | 0.73 (0.36-1.01) |
| RET, `both` / `theta` | **0.76 (0.49-1.11)** | **1.06 (0.96-1.20)** | 0.73 (0.35-1.08) |
| the same three with large runs | 0.28, 0.80, 0.82 | 0.26, 3.65, **1.06 (0.99-1.22)** | 0.32, 0.75, 0.75 |
| ALL, `theta` / `reset`; `both` / `theta` | 0.62; 0.91 | 0.78; 1.01 | **1.22 (0.91-1.94)**; 0.99 |
| ALL, `response` / `theta`; `pooled` / `reset`; `mix` / `theta` | 0.90; 0.86; 0.96 | 1.30; 0.94; 0.99 | 0.99; 0.98; 0.99 |
| MASK, `theta` / `reset`; `response` / `theta`; `both` / `theta` | - | - | **1.37 (0.98-1.80)**; 0.94; 0.99 |
| MASK10, the same three | - | - | **1.46 (0.96-2.47)**; 1.00; 1.00 |
| MASK3 (batches 3 to 10), the same three | - | - | 1.54 (0.95-2.94); 1.04; 1.01 |
| MASK; MASK10, `pooled` / `reset` and `mix` / `reset` | - | - | 1.06, **1.34**; 1.08, **1.46** |
| P(right level) in the first batch of a return: `theta`, `response`, `both` | 0.96, 1.00, 1.00 | 0.98, 0.21, 0.97 | 0.91, 0.99, 0.99 |
| origin score per change: the same three | 0.26, 0.21, 0.20 | 0.38, 1.57, 0.36 | 0.78, 0.67, 0.72 |
| false returns at new levels (48 a cell); at masked ones (60) | 0 % | 0 % | 0 %; 53, 40, 50 % (`mix` 53 %) |
| REV, `recall` / `own`, inside each arm: the same three | 0.62, 0.62, 0.63 | **1.60 (1.38-1.71)**, 1.11, **1.00 (0.99-1.00)** | 0.66, 0.63, 0.64 |
| REV, RMSE of `recall` and `own`: `theta`; `both` | 0.114, 0.181; 0.113, 0.178 | 0.301, 0.189; 0.188, 0.188 | - |
- **Before the reviews** (other levels in some streams, other tries): RET `theta` / `reset` 0.33, 0.27, 0.42; `both` / `theta` on RET 0.69, 1.03, 0.68 (large 0.75, 1.10, 0.67); MASK 1.34, MASK10 1.36. So the harm in D does not go away when theta has to be identified. Nothing was tuned on the new numbers.
- **B: theta evidence keeps its whole gain, response evidence loses it.** `response` refuses the old level in about three of four returns, because the stored error is not the present one; its error on RET is then near `reset`'s, which is a number of this development, not an identity.
- **D: no rule sees the trap, and `mix` does not soften it**: a broad part of 1/4 does not outweigh a cloud at the wrong place. About half of the masked regimes are given to the old level, and batches 3 to 10 are harmed as well. A stored cloud starts 9.8 to 12.7 nats ahead of the
  uniform law at its own place; the masked theta gains a median of 4.5 nats a batch (-1.6 to 11.6), so a wrong loan can take several batches to undo (prototype, not repeated). The stored error even speaks for the old level, because the response is nearly the old one.
- **Large runs** give the same direction everywhere: MASK `theta` / `reset` 1.39, MASK10 1.50. **`both` / `theta` on RET in B is 1.06 with ordinary and with large runs**, near the limit of Q2(b).
- **Levels.** Refused because the response does not identify theta: 1 of 31 levels in A, 1 of 31 in B, 1 of 38 base levels in D. Of the 37 others in D 7 were refused for want of a good copy; 2 of these had only copies whose theta is not identified. So D can be built.
- **The audit** finds a better place farther than 0.15 in 20 of D's 900 batches, a gain of 1.2 % of the misfit, on its own 1,000 rows. Before the reviews the one such case was a base level of 33004 and vanished on two other sets of 4,000 rows.
- Caveats. Six streams, and the size of the harm in D rests on about half of them. The rules were settled on 33000-33003: c_t after seeing 33000, 33002 and 33003 without it; the bounds on c and distance in D after 33000-33003.
  rho was never varied. The error kernel is additive, as the errors are.

## Power
Half widths as factors, from the SDs of the logarithms over these six streams (they can be off by two). Q1: RET in B 1.20 (SD 0.44). Q2(a): 1.21 (0.46). Q2(b): RET in A 1.13 (0.28; large runs 0.31): BETTER almost surely at a true ratio of 0.76, with probability about 0.75 at 0.85;
ALL in B and D and MASK 1.02 (0.04) or less; ALL in A 1.05 (0.11; large runs 0.22, 1.10). Q3: MASK 1.10 (0.25), MASK10 1.14 (0.35); at a true 1.2 WORSE has a probability of about 0.95 on MASK and 0.8 on MASK10.
**RET in B for `both` / `theta`: 1.03 to 1.04 (0.09, large 0.07), limit 1.10. It is kept only if the ratio comes out below about 1.06 with ordinary AND with large runs; development has 1.06 in both, so the odds are about even or worse.** The limit was fixed before these numbers and stays.

## Expected, so that nobody reads it as a surprise
- Q1 SUPPORTED, about 0.27 on RET, 0.78 on ALL. Q2(a) WORSE, near 3.7 on RET, with P(right level) about 0.2 for `response` against 0.98 for `theta`. Q2(b): `both` about 0.75 to 0.9 of `theta` on RET in A, level with it in D; **open whether RECOMMENDED**, because of the limit on RET in B: a miss or WITHHELD is as likely as not.
- **Q3 HARM for `theta` and `both`, about 1.4 on the first two batches and 1.45 averaged over the ten; neither kind of evidence protects, and `mix` has the same harm. `pooled` has little of it (1.06 and 1.08 of `reset`).** It is the price of a sharp prior, about 11 nats at the old place.
- Q4: v5.29's and v5.31's forecast rule makes the response worse by more than half in B; `both` removes that at no visible cost in A.
- The sentence that would then be allowed: "Borrowing by theta's evidence helps theta even when the error has changed, and hurts when theta moves to a distant value whose response is close to an old one. A stored error should be lent only with evidence of its own." The last part needs Q4 and holds for `both` as a whole:
  theta-only recognition with a separate probability for the error was not run as an arm.

## Is it worth a study?
Partly answered already: that an equal response cannot hide a new theta follows from the definition, and B's direction was the same on all six streams. Open are the size of the harm in D, and whether `both` beats `theta` in A at all.
**v5.32's result** (exact returns, one error function): recognising (`ours`, here `theta`) had 0.38 (C) and 0.57 (K) of `pooled`'s error on RET and 0.78 and 0.87 on ALL, all BETTER; `pooled` was better at new regimes (`ours` / `pooled` 1.13 on FIRST in K, 1.12 on ALL in N, WORSE). Its `both`, here `mix`,
had 0.99 and 0.95 of `ours`' error on RET and in N 0.85 on FIRST and 0.91 on ALL, without a reading fixed for it. So recognition is worth asking about when the error moves, and new regimes, of which D's are the hardest, are where it costs.

## What may not be said
Nothing about how often errors or masked changes occur in a plant; about partly changed errors, near returns of theta (a study of its own), a drifting error inside a regime, other numbers of rows or parameters. Not "robust to discrepancy change" without D in the same sentence. Not
"Bayesian recognition of the error" without "modular" and the cut. Not that an iHMM fails, nor that one would do: `response` is our modular rule with the cut, not the published method. Not that `response` equals `reset`. Not that D is typical. Scores are against the generating theta. Cell errors are additive, which suits our kernel.

## Sources
Read on the web: Yiu et al. 2026 (HTML, first half of the text: predictive likelihood of the batch per state, no error term); the definition of theta as the L2 minimiser and the orthogonality condition as stationarity, as reported by arXiv 2404.03152v3. NOT read: Tuo and Wu 2015, 2016
and Plumlee 2017 themselves (the PDF gave no text); cited through that paper. The literature thread's four cases came with the task; its notes were not seen.

## What the two reviews changed (2026-12-26, before any study stream)
The first found no fault that changes an answer; its own B_k, bracket, cut, Metropolis target, streams and readings agree with the code. The second found one that matters: a copy of development (33002) passed the profile check with 25 % while a basin 1.8 away in another coordinate, jointly refitted, was only 1.8 % worse, so its harm
was against a theta that the response hardly identifies. Changed: the joint check for all levels; distances between the constructed curves on common rows; a state's level taken when the regime was born; one total of tries by batch number; B_k in logs and pruned on the product; MASK3; the words of Q1 to Q4. No limit, rule or question changed.

## Run
Measured with the final code, five jobs at a time beside other work: 906 to 1,084 s a stream, mean 1,012 s (18 streams, 5.1 processor hours, forecasts, large runs and audit included). 78 streams: about 79,000 s, **3.7 h on six workers**, 4 h at the outside. Cut first: the large runs of `response`, then `pooled`. Never: B, D, `reset`. The paper's code is not run: it plays no part in the question.
The checks (tools/recall_apart/test_v533.py): `theta` equals v5.32's `ours` number for number with the extra tries off, and with v5.31's forecast; rho -> 0 gives `theta`; B_k against a direct joint Gaussian density; the births of a batch have the same total mass under every rho;
particles against the grid with one parameter; the same total of tries in every arm; no arm reads a level or an error; no test builds a study stream. Planted faults: faults_v533.py. After the runs of a stream v5.31's audit of the target is made for every error function apart.

## Settled by the owner's side on 2026-12-26
D stays the worst case only, no weaker masks. rho = 1/2 is fixed. `response` stays. The limits 1.05 and 1.10 stand.
