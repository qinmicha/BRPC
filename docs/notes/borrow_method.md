# A better way to borrow history: diagnosis, selection, three candidates

2026-12-29. Method thinking with toy calculations. Nothing in the repository was changed, no study stream was built, figs/recall/s40 was not read. Toys: seeds 41900-41935, own draws of v5.31's simulator and error function, about 50 processor minutes, never more than two processes. **A toy number is a ceiling computed without the filter**: the exact posterior over stay / stored level / new, with stores and counts built from the true change points. It says what a design can reach, not what the filter will reach, and only for this one generator: additive error, exact returns.

## 1. Diagnosis: recognition limits borrowing, memory does not

RMSE of theta in the first two batches of a return (RET), five parameters:

| | no borrowing | present filter | oracle | share of the oracle's gain reached |
|---|---|---|---|---|
| 20 rows, v5.32 C | 0.337 | 0.117 | 0.097 (told level and time) | 92 % |
| 20 rows, learned noise, v5.37 | 0.311 | 0.055 | about 0.035 (pooled store, toy) | 93 % |
| 4 rows, learned noise, v5.37 | 0.723 | 0.515 | about 0.08 (the stored posterior; my estimate) | 32 % |

History could help most where batches are small (4 rows cannot place 5 parameters, a stored regime can), and there the batch cannot say which hypothesis is true: P(right level) after batch 1 and 2 is 0.93 and 0.97 at 20 rows, 0.28 and 0.42 at 4 rows (v5.35; 0.36 and 0.64 with the variance told).

**Where the loss at 4 rows is** (toy, 12 streams, 120 returns; P after batch 1 / 2, the other columns after batch 1):

| design | P(right) | still "stay" | taken for new | wrong level | RET |
|---|---|---|---|---|---|
| store of the last visit, weights by hand (the present design, clean) | 0.44 / 0.70 | 0.31 | 0.18 | 0.07 | 0.456 |
| the same with 15 clouds in the archive | 0.29 / 0.58 | 0.37 | 0.29 | 0.04 | 0.534 |
| store pooled over visits; then return frequency counted | 0.46 / 0.73; 0.49 / 0.75 | 0.27 | 0.19 | 0.07 | 0.431; 0.417 |
| stored theta known exactly | 0.54 / 0.81 | 0.20 | 0.19 | 0.07 | 0.384 |
| pooled + the stored error LEARNED from the stored rows (fingerprint) | 0.66 / 0.93 | 0.13 | 0.14 | 0.06 | 0.271 |
| ... with an isotropic kernel (wrong family for an additive error) | 0.54 / 0.80 | 0.19 | 0.20 | 0.07 | 0.369 |
| ... fingerprint only says WHICH regime (v5.33's cut) | 0.55 / 0.86 | 0.27 | 0.12 | 0.05 | 0.382 |
| pooled + the stored error KNOWN | 0.77 / 0.97 | 0.09 | 0.11 | 0.03 | 0.209 |

1. **The filter is near the ceiling of its own design.** It has 0.36 / 0.64 and RET 0.47 with the variance told (0.52 learned; 0.28 / 0.42 and 0.59 with the rule), where the clean design allows 0.44 / 0.70 and 0.456 (other streams, so roughly). Frozen or contaminated stores are not where the two thirds go.
2. **Better stores and weights give 9 % together** (0.456 to 0.417). An archive of 15 where 5 exist costs 17 %: the merging radius is a fixed 0.15, cloud means are off by 0.2 to 0.4 at 4 rows. Learned noise removes most of that (v5.40's development: 6.5 clouds).
3. **The limit is evidence.** In the first batch of a return at 4 rows the right stored level has 8.5 +- 7.8 nats over staying (one return in ten below 1.2), against a prior cost of 4.5 = log(0.9 / 0.01); and 2.6 +- 1.4 nats over "new", against a prior cost of 1.6 = log 5 (2.7 with 15 clouds). At 20 rows: 46 and 7.8.
4. **"Return against new" is an Occam factor.** In the local linear model its expected log Bayes factor is `1/2 sum_i [log(1 + s_i) - s_i / (1 + s_i)]` over at most min(n, d) directions (Theorem 1 below): it grows like (d / 2) log n, 1.6 nats at n = 4, 5.0 at 20, 6.7 at 40 (check_formulas.py: Monte Carlo and formula agree to 0.02). So weights set by hand and the size of the archive, 1 to 3 nats, decide at 4 rows.
5. **The simulator's error is counted as noise, and it is the regime's fingerprint.** v = 0.123 where the noise is 0.04: every likelihood ratio is divided by three. If the regime's error returns with it, the stored rows forecast the new residuals, which adds `(n / 2) log(v / v_k)` nats, linear in n (v_k = the variance left after the stored rows are used: 0.069 learned from 40 to 80 rows, 0.04 known). Toy at 4 rows: 3.7 nats over new, as the formula says, and 16.8 over staying; at 20 rows 18.4 and 130.
6. **Harm is the same Occam factor on the wrong side.** A stored cloud is 10 to 13 nats ahead of the uniform law at its own place; a masked theta gains a median of 4.5 nats a batch (both v5.33). Toy D (20 rows, change time given, 21 masked regimes from a cruder screen than v5.33's): the present kind of prior has 1.3 to 2.0 times the error of no borrowing in the first five batches.
7. **New regimes.** In their first two batches at 4 rows every method is at the middle of the box (0.72 to 0.77 against 0.733); `mix` is 5 % behind `reset` because mass on a wrong stored level is worse than the middle. At returns `reset` is 6 to 8 % behind BRPC. BRPC scores restarts with the full predictive, discrepancy included, our filter with noise alone; whether that is part of the gap was not tested.

## 2. Ideas, and the selection

| idea | verdict |
|---|---|
| regime evidence by the full predictive with the stored error; theta by projection | **candidate 1** |
| learn the weights online; pooled store of rows, merged by the filter's own origin probability | in 1; alone +0.03 in P(right) and 5 % at 4 rows, and up to 0.69 nats a change where nothing returns |
| choose inputs: standing sentinel rows; rows that separate two hypotheses | **candidate 2**, if inputs can be set |
| safe prior: cap the advantage of a stored cloud | **candidate 3**: the bound is provable, near-oracle gain is not possible with it |
| minimax multiple shrinkage (superharmonic priors at the stored regimes) | dropped: no loss for d >= 3 in normal means, but only Stein's gain (risk 2 against d, from memory); basins are not normal means |
| borrow per direction or coordinate | dropped: inside a component precisions already add; by coordinate it gave 0.92 to 0.96 with a discrepancy (idea 1 of 2026-12-25) |
| repeat stored rows after an alarm; durations and transitions | dropped: tested, 1.00 (idea c, first form); `ihmm` 0.986 and 0.994, and equal stretches are an artefact |
| amortised recognition; test-then-pool with error control; orthogonal-process likelihood for theta | dropped: the bias is what is unknown; strict error control leaves no gain (as in Kopp-Schneider 2019); the last lets the discrepancy into theta |

## 3. Literature, refreshed on 2026-12-29 (opened or seen in search results)

- **Candidate 1.** Closest: [Xu and Park 2026, BRPC](https://arxiv.org/abs/2605.06612) (a [NeurIPS 2026 poster](https://neurips.cc/virtual/2026/poster/151573)): theta updated without the discrepancy, restarts scored with the full predictive, no memory ("adaptive memory-reset strategies" are future work). [Yiu et al. 2026](https://arxiv.org/abs/2604.14322) (ICML): online iHMM with a regime library; misfit is down-weighted as outliers; no theta. [Xu et al. 2020](https://arxiv.org/abs/2006.11441): one Gaussian process per kind of dynamics, old ones reused; no parametric simulator. [Wu 2026, MICE](https://arxiv.org/pdf/2610.36585): a stored context is worth the relearning it saves (classification). Regret with a small pool of recurring experts: [Bousquet and Warmuth 2002](https://jmlr.org/papers/v3/bousquet02b.html). Here: v5.33's `both`. **New:** the stored regime's own error as evidence of its return while theta stays a projection; the two growth laws; the kinds of origin learned. **Doubt:** I did not read Yiu's or Xu's experiments; a switching-process paper with a parametric mean may exist (a search for regime-switching calibration found none); (d / 2) log n is BIC, so the first law is known in other words.
- **Candidate 2.** Check standards ([NIST handbook](https://itl.nist.gov/div898/handbook/mpc/section3/mpc352.htm)); design for model discrimination after Box and Hill (seen through [arXiv 1802.04170](https://arxiv.org/pdf/1802.04170)); idea c of this project. **New:** recognition that needs no simulator, inside online calibration. **Doubt:** design for change detection in calibration was not searched deeply.
- **Candidate 3.** Robust mixture priors ([Weru et al. 2024](https://arxiv.org/html/2412.03185v1), [Ratta and Mozgunov 2025](https://arxiv.org/pdf/2509.01435)), limited translation ([Efron and Morris 1971](https://www.rand.org/pubs/reports/R647.html)), density-ratio classes ([DeRobertis and Hartigan 1981](https://projecteuclid.org/journals/annals-of-statistics/volume-9/issue-2/Bayesian-Inference-Using-Intervals-of-Measures/10.1214/aos/1176345391.full)), [Kopp-Schneider et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC7079072), [Brown and Low 1996](https://projecteuclid.org/journals/annals-of-statistics/volume-24/issue-6/A-constrained-risk-inequality-with-applications-to-nonparametric-functional-estimation/10.1214/aos/1032181166.full). **New: little**, only the transfer to a memory of regimes.

## 4. Candidates, best first

### Candidate 1: fingerprint memory. A regime's mass follows its forecast of the response; theta inside a regime follows the projection alone

**Model.** A regime born at batch t has one of four origins: U (uniform), P (pooled law T), Theta_k (theta of stored entry k, a new error), R_k (theta and error of entry k). Weights `pi_o = (1/2 + N_o) / (2 + sum N)`, N_o = the sum over closed regimes of the filter's own probability of that kind; equal shares over the C entries inside Theta and R; all on U while nothing is stored. An entry holds the rows of every visit recognised as it (the newest 600) and 256 atoms (the last such visit's final particles, so pooled). No radius: a closed regime joins entry k if it ends with probability at least 1/2 that k's error returned; else it is a new entry.

**Algorithm, as changes to tools/recall_noise/filters.py.** Every particle carries its birth batch b and the component it was drawn from (entry k, or the fresh sample); a group is such a pair. With r(theta) = y - f(x, theta), kernel K, nugget g and scale tau^2 as in v5.33 (tools/recall_apart/evidence.py), and D a set of earlier rows:
`B_s(theta; D) = N(r_s; A_D r_D, tau^2 V_D) / N(r_s; 0, tau^2 (K_ss + g I))`, `A_D = K_sD (K_DD + g I)^-1`, `V_D = K_ss + g I - A_D K_Ds`, all residuals at the same theta;
`F_s(group; D)` = the mean of B_s over 64 draws of the group, weighted by their working likelihood of batch s: the group's evidence with the fingerprint over its evidence without; 1 for an empty D.
1. Birth: the fresh sample has the prior `pi_U U + pi_P T`; atom i of entry k gets `h (1 / (256 C)) L_t(theta_i) [pi_Theta + pi_R F_t(k; rows of k)]`. The group keeps rho, its probability that the error returned (the second term's share).
2. Every later batch s, every group with mass above 0.001 multiplies ALL its particles by one number: a fresh group by F_s(its own rows of batches b .. s - 1); a memory group by `rho F_s(own and k's rows) + (1 - rho) F_s(own rows)`, and rho is updated by these two terms. (v5.33's cut stood in for this: without it, births that knew the old error beat staying particles that did not, 100 recorded changes for 14.)
3. Inside a group nothing changes: working likelihood, learned variance, Metropolis steps. The estimate is the mean over all particles.

**Theorem 1 (two growth laws).** Local model at theta_k: J the simulator's gradient on the batch; a new theta ~ N(theta_k + m, T); the error a Gaussian process, independent between regimes that do not share it; A_0 its prior covariance on the batch plus noise, A_k the same given entry k's rows. If the batch is a return of k with its error, then, averaged over batch and store,
`E log p_R / p_new = 1/2 log det(A_0 A_k^-1) + 1/2 sum_i [log(1 + s_i) - s_i / (1 + s_i)] + 1/2 m'J'(A_0 + J T J')^-1 J m`,
s_i the non-zero eigenvalues of A_0^-1/2 J T J' A_0^-1/2. The first term is the information the stored rows carry about the new ones, (n / 2) log(v / v_k) for errors nearly independent between rows; Theta_k lacks it. The second is at most (min(n, d) / 2) log(1 + s_max). If the error did NOT return, R_k loses `tr(A_k^-1 A_0) - n - 1/2 log det(A_0 A_k^-1)` nats a batch against Theta_k and is dropped; the mixture loses at most log(1 / pi_Theta).
*Proof.* Three Gaussian integrals, and E[A_k + m_k m_k'] = A_0 (law of total variance; m_k the stored rows' forecast of the error). Not proved: the local linear model; over the box the toy has 2.6 nats where the formula has 1.6 (n = 4).
**Proposition 2.** Every fingerprint factor is one number for a whole group, so the law of theta inside a group is the projection posterior whatever the kernel. A wrong kernel changes which regime is believed and when, never the estimate inside it. This is BRPC's division of labour, with a memory.
**Proposition 3 (safety in nats).** For every stream and every path of hypotheses, the model's log evidence is at least the path's, minus log(1 / (h pi_o)) for each change and log(1 / (1 - h)) for each stay. With a Dirichlet(1/2) prior on the four weights, S changes cost at most S times the entropy of the stream's own origin frequencies plus about 1.5 log S + 2.3: where nothing returns 4.3 nats in 14 changes, where the fixed weights lose 9.7 (check_formulas.py). Exact when the working likelihood is the fresh process's own density, so that every factor is a ratio of two forecasts; it bounds evidence, not the error of theta.

**Helps (toy ceilings).** Returns with their error, 4 rows: RET 0.431 to 0.271 (0.254 with counted weights; 0.369 with the wrong kernel family); if these ratios carried to the filter, R4 against BRPC would be 0.5 to 0.65 in place of 0.76. 20 rows: 0.092 to 0.040, the first number carried by three or four missed returns of 80 (v5.33 measured 0.68 for `both` / `theta`). Theta returns with a NEW error at every visit (toy B, 12 streams): still 0.411 to 0.36 with rho counted, because a regime that goes on forecasts with its own fingerprint and is dropped sooner; rho fixed at 0.9 is 4 % worse than theta's evidence. First batches of new regimes: 0.713 to 0.689.
**Cannot help.** Masked regimes: toy D has 1.4 to 2.1 times no borrowing for five batches and more, as bad as the present prior or worse, because a masked response nearly IS the old response. A simulator that is nearly right (old plant rows: residual below the floor at most levels), where (n / 2) log(v / v_k) = 0. An error that stored rows cannot forecast at new inputs. Drift was not looked at.
**Cost.** Per heavy group and batch one Cholesky factor of at most 600 rows and 64 x (its rows) simulator rows: about 1.5 times a run of today.
**Cheapest decisive experiment.** Cells R4, B4 (R4 with a new error function at every visit), N4, R20; arms, all with learned noise: `mix`, `FM`, `FM-which` (cut kept), `FM-fixed` (weights 1/4 each), `reset`; 2 ordinary runs, 1 large for `mix` and `FM`; 24 streams a cell; RET, FIRST, ALL, recorded changes, P(right). The SD of log(arm / arm) on RET at R4 was 0.13 (v5.36): half width a factor 1.06, a true 0.93 found three times in four; the toy says 0.63. About 25 processor hours, 4 h on six workers. BRPC need not run: v5.37's numbers stand beside.
**Killed if** `FM` / `mix` on RET in R4 is not BETTER with ordinary and large runs; or recorded changes exceed `mix`'s by more than a quarter; or it is more than 10 % worse on RET in B4; or WORSE on ALL in N4. It would count as the second and last round of v5.33's idea, so it should be one careful study.

### Candidate 2: designed rows. Sentinels for recognition, separating rows for ambiguity

**Model and algorithm.** n_s rows of every batch lie at fixed inputs, chosen once where the simulator's response varies most over the box. Entry k keeps ubar_k, its mean response at each sentinel over N_k batches; sigma_s^2 is the replicate variance. Origin R_k at birth gets the factor `prod_q N(y^s_q; ubar_kq, sigma_s^2 (1 + 1 / N_k))` over the working likelihood of the same rows; a group that goes on gets the same with its own mean. Sentinel rows stay out of theta's likelihood (they would change the input law of the projection). Second part: when two hypotheses h, h' hold most of the mass, the next free rows maximise `(mu_h(x) - mu_h'(x))^2 / (v_h(x) + v_h'(x))` (Box and Hill).
**Proposition.** After m batches of level k the expected posterior probability of a wrong stored level j is at most `sqrt(pi_j / pi_k) exp(-m n_s Delta_jk^2 / (8 sigma_s^2 (1 + m / N)))`, Delta_jk^2 the mean squared difference of the two levels' responses at the sentinels. No simulator and no kernel enter: it holds for any discrepancy. *Proof:* the Bhattacharyya bound for two normal laws of equal variance.
**Toy.** 2 sentinels of 4 rows: P(right) 0.75 / 0.89, RET 0.253 (0.431 without), 27.8 nats over staying (8.5); 2 of 20: 0.052 (0.092). On the same stream theta's evidence alone has 0.347 (the sentinel rows stayed in theta's fits), so about half of the gain is the sentinel evidence. Idea c, 30 streams: 0.217 on returns. A separating row for a masked regime is worth about ten nats where a random row gives 0.1 to 0.3 (rough arithmetic, not run): the only lever found against masked regimes.
**Cannot help** where inputs cannot be set; at inexact returns (idea c: 1.03 to 1.12 when the truth moves by twice the noise) unless a drift variance is added to sigma_s^2; it costs rows for theta, one of four.
**Experiment.** R4 with 1 sentinel, R20 with 2, N4, a near-return cell; plain and sentinel streams of the same seed; 24 streams, about 3 h. **Killed if** RET is not below 0.8 of `mix` on the plain stream, or ALL in N4 is more than 5 % worse, or near returns are harmed by more than 10 %. If the new PlantSim panels can carry one standing input row in every batch, asking for it costs little.

### Candidate 3: capped advantage. The safe prior, and why it cannot be near the oracle

**Model and algorithm.** Each cloud is widened until it is at most e^A times as dense as the uniform law: `S_k^A = atoms + N(0, q_A^2 I)`, q_A the smallest width with max S_k^A / U <= e^A. One constant in `cloud_density` and `move`; the present prior (q = 0.05) has A of 10 to 13.
**Proposition (delay bound).** If the prior J of a regime's theta satisfies a U <= J <= (a + e^A) U, then for every data set, every birth batch b and every region E, `P_J(theta in E | born at b, data) <= ((a + e^A) / a) P_U(theta in E | born at b, data)`. So, given the birth, borrowing delays the rejection of any wrong region by at most (A + log(1 + 1/a)) / kappa batches, kappa the nats a batch at which no borrowing rejects it. *Proof:* bound numerator and denominator of Bayes' formula (a density-ratio class).
**Why not near the oracle (Brown and Low's inequality).** If a procedure has root-mean-square error gamma at a return after N rows, then at a regime whose response differs by eps (root mean square over these rows) and whose theta is D away its error is at least `D - gamma exp(N eps^2 / (2 sigma^2))`. Sharp at returns means wrong, for N* = (2 sigma^2 / eps^2) log(D / gamma) rows, at every regime that these rows cannot tell from the return: 3 to 6 rows for eps^2 = 0.05 (gamma 0.05 to 0.2, D = 1.6); 28 to 46 if only theta_k is known and eps is the misfit gap, about 0.006 (a heuristic reading). A procedure that must also learn the new regime needs far more: over 100 rows in toy D even with the old error known.
**Toy D, the frontier** (error over no borrowing's after 1 / 3 / 5 batches; 20 rows, change time given):

| prior | true returns | masked regimes |
|---|---|---|
| present kind (tight; A about 15 in this toy) | 0.20 / 0.33 / 0.41 | 1.34 / 1.98 / 1.34 |
| A = 7 | 0.49 / 0.56 / 0.64 | 1.27 / 1.48 / 0.99 |
| A = 5 | 0.62 / 0.63 / 0.68 | 1.11 / 1.23 / 0.99 |
| A = 3 | 0.80 / 0.83 / 0.73 | 0.98 / 1.06 / 1.00 |
| fingerprint (learned) | 0.15 / 0.35 / 0.43 | 1.42 / 2.07 / 1.88 |

The cap shortens the harm (A = 7: gone by batch 5) or removes it (A = 3) and takes a third (A = 7) to three quarters (A = 3) of the gain: a knob with a guarantee, not a better way. At 4 rows, where the whole gain is localisation, I expect it to lose nearly everything (not run).
**Experiment.** v5.33's cells A and D, v5.35's K8 (a wide store may beat a tight one at near returns), R4; `reset`, `mix`, `mix` with A = 8 and A = 5; 102 streams, about 7 processor hours, 1.2 h. **Killed as a better way if** no A has MASK / `reset` below 1.25 with RET in A within 1.25 of the present prior's error. The toy predicts exactly that; what remains is the frontier, measured.

## 5. Recommendation

**Build candidate 1 first.** It is the only one that attacks the weak place that matters for the claim (returns at 4 rows, two thirds of the oracle's gain unused); in the toys it also helps where the error does not return and at new regimes; and its mechanism is a statement about calibration that the literature check did not find. Candidate 2 is stronger where inputs can be set and the only one that could resolve masked regimes: decide it with the plant side. Candidate 3 is an hour of computing and gives the paper its frontier figure.

**The paper's sentence, if it works:** when regimes return, what an imperfect simulator gets wrong is the best evidence of which regime is back; a filter that weighs regime hypotheses by their forecast of the response, stored error included, and estimates theta by projection alone, recovers most of the oracle's gain even with fewer rows than parameters, and where nothing returns it loses a bounded number of nats.

**A hostile reviewer:** an iHMM or switching Gaussian process in calibration clothes, the future work of the authors' own BRPC; the cut is not Bayes; all streams are the authors', the additive kernel suits the additive generator, the rival is the authors' method; masked regimes are untouched; the theorem is Gaussian algebra in a local model that the numbers follow only roughly.

**Chance.** That FM gives at least 15 % on RET at 4 rows in the filter without extra false changes: about 55 %. That the paper then reaches the main track of NeurIPS or ICML on theory, two synthetic families and public simulators: 25 to 30 %, so about 15 % in all; with new plant data that show the same, 35 to 40 % given success. What would lift it: plant or public data in which regimes really return, a cell whose error is not additive, and the masked case stated as a limit with its frontier, not hidden. Without real returns in real data I do not think any of the three reaches the standard alone.

## Files
In /private/tmp/claude-501/s/202570774666/scratchpad/borrow/: toyA3.py (section 1; toyA3_rows4.log, toyA3_rows20.log), toyB.py (a new error at every visit; toyB_rows4.log), toyD.py (masked regimes; toyD_rows20.log), check_formulas.py (check_formulas.log). toyA.py and toyA2.py are first versions: their evidence for "new" is plain quasi-Monte Carlo and fails at 20 rows.

## Added 2026-12-30: the toy repeated with the referee's corrections (v5.41, step 1)

The gain of candidate 1 mostly disappears. RET at 4 rows, fingerprint / the same prior by the working likelihood, 20 streams a cell, seeds 41950-41989 (41999 a smoke run); approximate 95 % intervals of the geometric mean.

| cell | full kernel list | isotropic kernels only | own fingerprint, no archive | with archive / own |
|---|---|---|---|---|
| exact returns, additive error | 0.887 [0.854, 0.920] | 0.949 [0.927, 0.973] | 0.958 (pooled) | 0.933 |
| near returns, 85 % interaction error | 0.979 [0.956, 1.003] | 0.978 (pooled) | 0.982 (pooled) | 0.998 |

- The first toy's 0.431 to 0.271 used stores and variances from the truth, the generator's own features, theta weighted by the fingerprint, and a sampler whose shares did not match the density it evaluated.
- Gate set before the run: stop below 10 %. It is met in one cell only with kernels of the generator's own class, and not fixed beforehand was which list decides. The idea is stopped here: no study is run.
- Exploratory, 10 streams: with the generator's own kernel 0.749 and 0.834. The signal exists, a kernel learned from a few closed regimes at 4 rows does not find it. Keeping the fingerprint out of theta costs nothing.
