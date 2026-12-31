**Correction (2026-12-30, consult 86): the theorem of section 3 is wrong as stated.** Part (a) needs centred spherical residuals and a linear simulator; part (b) holds at best for one fixed split, not for searched splits, short segments or many labels; part (c) needs balanced groups and one curvature. Until it is restated and proved it is a heuristic with a toy.

# SW and a biased simulator: what is new, true and useful (round 4, 2026-12-30)

**Short answer.** The gap you suspected is real, but SW as it is has already closed it, and the reason is the one calibration-specific fact I can prove and show: **the residual variance of the projection is the regime's learning rate.** On one constant regime with a biased simulator SW keeps 1.00 to 1.19 labels over 150 batches, at the studies' error size and at four times its variance, in both families. The same code with the variance held at the noise opens 6 to 13 labels at the studies' error and 34 to 40 at four times (the cap is 48), changes label in 54 to 117 of 149 batches, and has 2.4 to 4.6 times SW's theta error. Three gates written beforehand pass. What I looked for on top of SW is second order at these sizes: the score's over-dispersion is 1.04 (family A) and 1.2 to 1.4 (B); under a shifted input law the projection moves by 0.3 to 0.8 posterior sd of an 80-row label, and weighting rows to undo it makes theta worse (1.24 and 1.44; that gate fails, as predicted). **My recommendation: no new method on top of SW.** The paper's own content is the theorem below with its ablation, one guard, and the evaluation; that is an AISTATS, UAI or Technometrics paper as it stands, and a main-track one only with real data.

## 1. Where calibration could break SW

| What is special to calibration | What the theory says | Measured here |
|---|---|---|
| the simulator is biased and the working variance is the noise | labels at the rate P(chi^2_m > 2 c sigma^2 / v) a batch (Theorem a) | toy L: 6 to 40 labels |
| biased, variance learned by label | no growth (Theorem b) | 1.00 to 1.19 labels |
| error larger where the simulator is sensitive | odds of a split inflated by exp(sum lambda_j chi^2_1 / 2); the SafeBayes case | lambda_max 1.04 in A, 1.23 and 1.38 in B, up to 2.3; SW's only extra labels are in B at four times the error (1.14 and 1.97 in two streams) |
| the input law shifts between visits | the projection moves; labels follow (regime, law) once N D^2 / 2v > ((d+1)/2) log N | moves of 0.024 to 0.077 a coordinate, 0.34 to 0.80 sd of an 80-row label; SW keeps 1.0 to 1.3 labels; weights hurt |
| the error depends on theta | the variance differs by regime | by a factor 1.7 (A) and 1.9 (B) between thetas (M3) |
| two regimes with one biased response | one projection, one label: right for theta | - |
| near returns, drift inside a label | SW pools or opens labels; a visit-level deviation (round 3's convolution) or a local level would be the model | v5.42's A10n only: SW still ahead at one sd |
| a batch put into the wrong label | histories coalesce, so an old label is never revised; fixed-lag relabelling | not measured; "told labels" bounds it |

**The price (your point 4).** From v5.42, SW stands at 0.90 to 0.98 of `mix`, told labels at 0.71 to 0.94 (development, 5 streams). So SW reaches roughly a fifth to a third of what knowing the labels gives in family A with returns and in B4, about half in A0, and most of it in B10 and B0. The room in A is recognition at 4 rows (P(change) at a true change 0.63): it is a lack of evidence in the batch, which only candidate 2 attacks without new data.

## 2. Candidates

**C1, recommended: the variance as learning rate (about SW, with one guard on top).** Already in SW: label k has s_k^2 ~ inverse gamma, truncated at the noise variance, passed on to a new label with 5 pseudo-rows. To add:
- *report* for every label v_k^ / sigma^2 (how biased the simulator is in that regime) and the filter's own false-label rate P(chi^2_m > 2c) of the theorem;
- *guard*: for a label with n_k >= 10 d rows, at its cloud mean: r_i = y_i - f(x_i, theta), J_i = grad f(x_i, theta), v^ = mean r_i^2, G^ = mean J_i J_i', K^ = mean r_i^2 J_i J_i', lambda^ = lambda_max(G^-1 K^) / v^, shrunk to lambda~ = (n_k lambda^ + 50) / (n_k + 50). If lambda~ > 1.5 the label's likelihood is tempered by eta_k = 1 / lambda~: in the variance's law the label counts eta_k n rows with eta_k SSE, in its evidence and in its cloud's weights alike.
The guard is the sandwich correction (generalised Bayes with the learning rate that matches the score's true variance). M1 says it would rarely act in A and sometimes in B. It was not run.

**C2: residual curves for recognition, cut from theta.** Evidence of a batch under label k: the cloud's mean of N(y - f(x, theta) - b^(x) - c_k^(x); 0, v_k'), with b^ a ridge fit of the residuals of ALL labels at their cloud means (600 rows by the end of a stream) and c_k^ of label k's own (40 to 120), on the additive cosine basis of tools/recall_shared; theta's cloud keeps the plain likelihood, so an error of the curves cannot move theta. SW changes the premise that killed the fingerprint (few rows, closed regimes only): rows are pooled by label and the shared part uses every row. Gain bounded by told labels: about 20 % in A with returns, 7 % or less elsewhere; on the old filter the like reached 0.89 to 0.98 on returns. Not run.

**C3: labels that do not depend on the input law.** Rows weighted by reference law over current law. Not new ([Kisamori et al.](https://arxiv.org/abs/1809.08159v4) calibrate under covariate shift with importance-weighted kernels), too small here (M2), and the gate failed (S1). Dropped; it stays a remark for long labels and large errors.

## 3. Theorem (the working variance decides the labels)

One regime, rows i.i.d. with inputs from one law; response zeta, projection theta*, residual r = zeta(x) + e - f(x, theta*) with variance v = sigma^2 + |delta|^2. A label scores rows by N(f(x, theta), s^2). A batch has n rows, m = min(n, d); c is what opening a label for one batch costs in nats (prior odds of a change to a new label plus the evidence its own parameters cost).

**(a) s^2 fixed.** Against a label that already has many rows, a new label wins a batch when the drop in SSE from fitting the batch alone, over 2 s^2, exceeds c. At the projection that drop is r'Pr with P of rank m, so it is v chi^2_m for normal r, and

    P(new label at a batch) = P(chi^2_m > 2 c s^2 / v),

which tends to one as v / s^2 grows. With s^2 = sigma^2 that ratio is the simulator's error in units of the noise (3 here, 7 to 9 at four times the error variance). Labels then grow linearly in the batches until a batch finds a fitting one among them, after which the filter moves between labels at most batches.
**(b) s^2 learned by label.** Then s^2 -> v and the probability is P(chi^2_m > 2c), free of the error's size. For any split of the regime's N rows into parts with n_A and n_B rows that both grow, the posterior odds of the split against one label are O_p((n_A n_B / N)^-(d+1)/2) exp(sum_j lambda_j chi^2_{1,j} / 2), lambda_j the eigenvalues of (v G)^-1 K: they tend to zero whenever lambda_max is finite. The labels are consistent for the regimes and each label's theta for its projection.
**(c) Another input law** moves the projection by Delta; one plant state is split by law once N Delta'G Delta / 8v exceeds ((d+1)/2) log N.
*Proof.* (a) With a fixed variance the log likelihood ratio between the batch's own best fit and the pooled label is the SSE drop over 2 s^2; linearise f at theta*. (b) Inside a regime the pairs (x, y) are i.i.d. from one law and the working family is wrong in the same way on both sides of a split, so each side has the Laplace expansion of a misspecified model with the same pseudo-true value ([White 1982](https://www.econometricsociety.org/publications/econometrica/1982/01/01/maximum-likelihood-estimation-misspecified-models); [Sin and White 1996](https://ideas.repec.org/a/eee/econom/v71y1996i1-2p207-225.html)): the maximised likelihoods differ by a weighted chi-square, the penalties by ((d+1)/2) log(n_A n_B / N). (c) The same expansion with two pseudo-true values. ∎
*Hard step, named:* the constant c. The evidence of a new label over a multimodal likelihood has no closed form; I can bound it, not compute it, so (a) gives the shape of the rate (it fits: see the toy) and not its number.
*What it says to a user.* Not modelling the simulator's error is paid for as variance, and that variance must be learned; a filter that keeps it at the noise sees regimes that are not there, the more the worse the simulator. Learning it is tempering the likelihood by sigma^2 / v. BRPC's `sigma` is that rate set by hand: v5.42 widened its ladder to 1.4 for a noise of 0.2 (which rung won I did not find in the report).

## 4. Toys against their gates (method4_gate.md, written before any run)

**Toy L** (one constant regime, 150 batches of 4 rows, uniform inputs, 6 streams a cell; SW `hdp shared` as in v5.42; SW-fixed: the same code, variance held at 0.04):

| cell | labels after 50 / 100 / 150 batches: SW | SW-fixed | sum of P(change) | RMSE of theta, SW / SW-fixed |
|---|---|---|---|---|
| A, error as in the studies | 1.02 / 1.02 / 1.01 | 7.3 / 10.8 / 13.1 | 1.2 and 77.9 | 0.322 [0.219, 0.472] |
| A, four times the error variance | 1.03 / 1.02 / 1.01 | 21.7 / 33.2 / 39.9 | 1.0 and 111.6 | 0.216 [0.179, 0.260] |
| B, as in the studies | 1.00 / 1.00 / 1.00 | 3.1 / 5.0 / 5.7 | 0.2 and 54.1 | 0.421 [0.305, 0.581] |
| B, four times | 1.02 / 1.18 / 1.19 | 19.0 / 29.0 / 34.3 | 3.9 and 117.3 | 0.230 [0.177, 0.300] |

- L1 (SW at most 1.5 labels in all four cells): 1.01, 1.01, 1.00, 1.19. **Pass.**
- L2 (SW-fixed at least twice SW's labels at four times the error): 39.5 and 28.9 times. **Pass.**
- L3 (SW no worse than SW-fixed in theta there): 0.216 and 0.230. **Pass.**
- Exploratory, 20 rows a batch (family A, 3 streams; prediction written before: SW one label, SW-fixed more than 3): SW 1.00, 1.00, 1.00 labels; SW-fixed 4.2, 9.0, 6.0; theta 0.205 of SW-fixed's error. So it is not a matter of batches with fewer rows than parameters.

**Toy S** (one constant plant state, 15 visits with input laws of their own, four times the error variance, target the projection under the uniform law): weights estimated from the inputs alone / SW 1.239 [1.069, 1.435] in A and 1.440 [1.003, 2.067] in B; with the tilts told 1.372 and 1.622. S1 (at most 0.90): **fail**, as written beforehand. SW's labels at the end: 1.29 and 1.00.

**Measurements** (no filter): M1 and M2 as in section 1; M3: the projection's residual variance is 2.6 to 4.4 times the noise in A and 2.0 to 3.7 in B, depending on theta.
*Limits.* One constant regime, not a stream with changes; 6 streams, one run; the guard and C2 were not run; SW-fixed is my device, not a rival's code. Computing: 102 minutes, two processes, seeds 45000-45022 and 45090.

## 5. Literature (searched; I read abstracts and summaries, and of Yiu et al. the full text through a reader)

- [Yiu et al. 2026](https://arxiv.org/abs/2604.14322) (ICML): robust online iHMM. Their misfit is outliers; noise covariance is known; a weighted (generalised Bayes) update and switches only at batch borders; states capped and pruned; hyperparameters tuned by Bayesian optimisation; no result on the number of states. They report more than 30 spurious regimes for the plain iHMM under outliers and state that heavy tails alone do not cure it. For outliers they find that an unknown variance does not help. Ours is the systematic error of a simulator, where the learned variance is the cure: that case is not in their paper.
- Mixtures: the number of clusters is inconsistent for Dirichlet process mixtures ([Miller and Harrison](https://arxiv.org/abs/1301.2708)) and diverges for finite mixtures under any misspecification of the component ([Cai, Campbell and Broderick 2021](https://arxiv.org/abs/2007.04470)); tempering repairs it ([Miller and Dunson](https://arxiv.org/abs/1506.06101v1)). Theorem (b) says why a regime filter with random inputs escapes: the wrong component is wrong alike on both sides of a split in time. Doubt: a reviewer may hold that Cai et al. already imply (a).
- Misspecified Bayes needs a learning rate ([Grünwald and van Ommen 2017](https://www.arxiv.org/abs/1412.3730); calibration by the sandwich, [Lyddon et al. 2019](https://arxiv.org/pdf/1709.07616)); extra states absorb misfit in HMMs ([Pohle et al. 2017](https://arxiv.org/pdf/1701.08673)); robust online change points by another divergence ([Knoblauch et al. 2018](https://arxiv.org/pdf/1806.02261)).
- Calibration: the projection ([Tuo and Wu](https://arxiv.org/pdf/1507.07280)); covariate shift ([Kisamori et al.](https://arxiv.org/abs/1809.08159v4)); [BRPC](https://arxiv.org/abs/2605.06612).
**New, as far as I found:** the statement and proof that in online calibration with regime memory the residual variance of the projection sets the number of regimes the filter sees, with the rate; its test; the guard. The ingredients are classical.

## 6. The decisive study and its kill rule

Cells A10, A0, B10, B0 of v5.42 at the error's size, twice and four times its variance, 4 and 20 rows; 24 streams. Arms: SW; SW with ONE variance for the stream, learned; SW with the variance told at the noise; SW with the guard; BRPC with its ladder, and BRPC with sigma held at the noise; `reset learned`. Written before the run:
- K1: SW / SW at the noise variance at most 0.80 on all batches at the studies' error, and falling with the error;
- K2: BRPC's chosen sigma^2 within one rung of v; BRPC at the noise loses to its tuned self by at least 15 %;
- K3: SW's labels within one of the truth at every error size;
- K4: guard / SW at most 1.02 everywhere and at most 0.95 in B at four times the error; else the guard is dropped.
**Kill:** if SW with one learned variance for the stream is within 3 % of SW in every cell, "by label" is not needed (M3: regimes differ by a factor 1.7 to 1.9), and the message shrinks to "the variance must be learned", which BRPC's tuning already does by hand. Then there is no method contribution at all, only the evaluation.

## 7. Honest chances, and the paper without a new method

K1 and K3 hold: 0.9 (the toy's effect is a factor 3 to 5). K2: 0.7. K4's second part: 0.3. The kill rule is triggered: 0.5.
A main track will not take "a known filter, a classical theorem applied, synthetic streams": under 5 % as it stands, 10 to 15 % with a real plant or two public simulators and BRPC beaten there. As it stands it fits AISTATS or UAI (theory of a known method in a new setting), Technometrics or SIAM/ASA JUQ (calibration), or the datasets-and-benchmarks track if the streams, both simulator families and all arms are released as a benchmark for online calibration with recurring regimes: about one half at one of these. C2 is the only idea here that could add a method; its ceiling is told labels, and I put its chance of a clear gain in family A at one in three.

Scripts, records and logs: /private/tmp/claude-501/s/202570774666/scratchpad/borrow/ (sw_toy.py, sw_gate.py, sw_out*/, sw_*.log, method4_gate.md).
