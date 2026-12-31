**Repairs needed (consult 87, not yet worked in):** residuals centred given the inputs (Theorem 1, 3a); rank zero apart in Theorem 1; the working variance fixed independently of the data; Theorem 3b holds under A6 only, a constant price alone is not enough (two-state chain), so its headline is too strong; Corollary 2 needs its averaged condition instead of a uniform eigenvalue. Theorem 3b's identity is close to Lau and Green, Miller and Harrison, Camerlenghi et al. Use: appendix.

# When does a regime filter open false labels? A corrected statement (2026-12-31)

**Verdict.** Section 3 of method4.md is withdrawn; the referee's objections (consult 86, part B) stand. A narrower version holds for a LINEAR working model with one working variance s^2, with no chi-square law, Laplace expansion or search over splits. Too low a variance makes the true history lose exponentially (Theorem 2). The right variance bounds the share of false labels whatever the size of the simulator's error and, once a change costs about 2 log T, the mass of all histories with extra labels; but under a constant price of a change false one-batch labels still grow in number with the stream, for EVERY variance (Theorem 3). So the learned variance makes short false segments rarer and does not exclude them. Proposition level, not a headline theorem: the proofs are elementary, and SW as coded lies outside the assumptions (section 3). Nothing was computed beyond arithmetic.

## 1. Assumptions and notation

- **A1 (linear working model).** A label scores a row by N(phi(x)'theta, s^2); phi maps inputs to R^d and is known; s^2 is one number for all labels (held, or the learned value).
- **A2 (prior).** theta ~ N(m_0, tau^2 I), independent between labels.
- **A3 (one regime).** The rows (x_i, y_i) are i.i.d., E y^2 and E|phi|^2 finite, G = E[phi phi'] positive definite. theta* = G^-1 E[phi y] is the projection, r = y - phi'theta*, v = E r^2. So E[phi r] = 0; r need be neither normal nor independent of x.
- **A4 (batches).** Batch t = 1..T has n rows, design X_t, residuals r_t = y_t - X_t theta*.
- **A5 (exponential moment at alpha in (0, 1]; for 3a).** E exp(alpha |P_S r_S|^2 / 2s^2) <= A for every fixed set S of rows, P_S projecting on the columns of X_S.
- **A6 (price of a batch alone; for 3b).** For every t and every history H' with batch t alone in a label, the histories that differ from H' only in that t sits in another label of H' have prior mass at most e^rho Pi(H').

A history H partitions the batches into labels; Pi(H | D) is proportional to Pi(H) times the product over labels of m(rows of the label), m the marginal likelihood under A1-A2. H_1 has one label (the truth). H_C has each batch of C alone in a new label and the rest in one, at the **price** rho(C) = -log[Pi(H_C)/Pi(H_1)] / |C| a batch: log[(1-h)^2 / (h^2 p_new p_ret)] for a constant hazard h and chances p_new of a new label, p_ret of the return.

For batch t: P_t projects on the columns of X_t; D_t = |P_t r_t|^2 (what the batch's own least-squares fit gains on theta* in SSE); a = theta* - m_0; u_t = y_t - X_t m_0; A_t = s^2 I + tau^2 X_t X_t'; O_t = (1/2) log det(A_t / s^2), the Occam factor; omega_t = tau^2 l_t / s^2, l_t the smallest positive eigenvalue of X_t X_t'; m_new(y_t) = N(y_t; X_t m_0, A_t), a new label's evidence; b_t = (2π s^2)^(n/2) m_new(y_t) = exp(-O_t - u_t'A_t^-1 u_t / 2) <= 1; BF_t = m_new(y_t) / N(y_t; X_t theta*, s^2 I), a new label against one that knows theta*. For a set S of rows, completing the square gives

    (*)  log m(S) = -(|S|/2) log(2π s^2) - (1/2) log det(I + (tau^2/s^2) X_S'X_S) - R(S)/2s^2,    |r_S|^2 - |P_S r_S|^2 <= R(S) <= |r_S|^2 + (s^2/tau^2)|a|^2,

R(S) = min_theta {|y_S - X_S theta|^2 + (s^2/tau^2)|theta - m_0|^2}; the upper bound takes theta = theta*.

## 2. Results and proofs

**Theorem 1 (one batch; A1-A4).** Surely,

    (D_t / 2s^2)(1 - 2/(1+omega_t)) - |a|^2/tau^2 - O_t   <=   log BF_t   <=   D_t / 2s^2 - O_t.

D_t <= |r_t|^2, with equality when X_t has rank n (so n <= d); then E D_t = n v. If r is independent of x, E D_t = v E rank(X_t) <= v min(n, d).

*Proof.* Drop t. log BF = |r|^2/2s^2 - u'A^-1 u/2 - O. Let X X' = sum_j l_j q_j q_j'. If l_j = 0 then X'q_j = 0 and q_j'u = q_j'r (as u = Xa + r): the two quadratic terms cancel in that direction. The q_j with l_j > 0 span the columns of X, so

    log BF = D/2s^2 - (1/2) sum_{l_j > 0} (q_j'u)^2 / (s^2 + tau^2 l_j) - O.

The sum is not negative: the upper bound. For the lower one, (q_j'u)^2 <= 2 (q_j'Xa)^2 + 2 (q_j'r)^2; sum_j (q_j'Xa)^2/(s^2 + tau^2 l_j) = a'X'A^-1 X a <= |a|^2/tau^2, because X'A^-1 X = tau^-2 (I - s^2 (s^2 I + tau^2 X'X)^-1); and sum_{l_j>0} (q_j'r)^2/(s^2 + tau^2 l_j) <= D / (s^2 (1 + omega)). Rank n gives P = I and E|r_t|^2 = n v; for r independent of x, E[r'P r | X] = v rank(X). ∎

**Corollary 1 (how often; A1-A4).** The BF_t are i.i.d.; the share of batches with log BF_t > rho tends a.s. to p = P(log BF_t > rho), and for rho > 0

    P( D_t (1 - 2/(1+omega_t)) > 2s^2 (rho + O_t + |a|^2/tau^2) )   <=   p   <=   P( D_t > 2s^2 (rho + O_t) )   <=   n v / (2 s^2 rho).

If E exp(lambda r^2/s^2) <= M, also p <= M^n exp(-2 lambda rho). So for s^2 >= v, p <= n/2rho whatever the size of the error.
*Proof.* Strong law; Theorem 1; D_t <= |r_t|^2 and O_t >= 0; Markov's inequality, or Chernoff's with independent rows. ∎

So the withdrawn statement's constant c is rho + O_t: a price from the prior and the history plus an Occam factor from the batch's inputs; the law of D_t/s^2, whatever it is, decides. Rival labels are not in BF_t; they can only take mass from staying.

**Theorem 2 (variance too low; A1-A4).** For every set C of batches, surely,

    log [Pi(H_C | D) / Pi(H_1 | D)]   >=   sum_{t in C} (log BF_t - rho(C)) - |P r|^2/2s^2 - (1/2) log det(I + (tau^2/s^2) X_out'X_out) - |a|^2/2tau^2,

P projecting on the columns of the whole design X, r all residuals, X_out the design outside C. So for C_T = {t <= T: k divides t}, gamma = E log BF_t (a batch's expected gain of evidence) and rhobar = limsup rho(C_T): a.s. liminf (1/T) log [Pi(H_{C_T} | D) / Pi(H_1 | D)] >= (gamma - rhobar)/k. If gamma > rhobar, the true history is exponentially less probable than one with T/k false labels; with rank n and omega_t >= omega > 1 that holds once v/s^2 > 2 (rhobar + E O_t + |a|^2/tau^2) / (n (1 - 2/(1+omega))).

*Proof.* m(all rows) averages the likelihood over the prior, so it is at most the largest likelihood, (2π s^2)^(-N/2) exp(-(|r|^2 - |P r|^2)/2s^2), N the number of rows. By (*), log m(rows outside C) >= -(N_out/2) log(2π s^2) - (1/2) log det(I + (tau^2/s^2) X_out'X_out) - |r_out|^2/2s^2 - |a|^2/2tau^2. And log m_new(y_t) = log BF_t - (n/2) log(2π s^2) - |r_t|^2/2s^2. Add up: the first claim. Limits, by the strong law: |P r|^2/N = (X'r/N)'(X'X/N)^-1 (X'r/N) -> 0, as X'r/N -> E[phi r] = 0 and X'X/N -> G; the determinant is at most (1 + (tau^2/s^2)|X_out|_F^2)^d, whose log is O(log T); the mean of log BF_t over C_T tends to gamma, log BF_t being integrable by Theorem 1 (O_t <= tau^2 |X_t|_F^2/2s^2). Threshold: Theorem 1 with D_t = |r_t|^2. ∎

This does not put T/k labels in the posterior: histories that hop among a few false labels may be likelier still (toy, variance held: 54 to 117 changes of 149, 6 to 40 labels).

**Theorem 3 (all histories; one-batch labels).**
(a) *A1-A5; constant hazard h, any destinations.* If z = T A (h/(1-h))^alpha <= 1/2, then E[1 - Pi(H_1 | D)] <= 2 exp(alpha |a|^2/2tau^2) A z.
(b) *A1-A4, A6; any s^2, any law of r.* For all data and every t, Pi(batch t alone in a label | D) >= b_t / (b_t + e^rho). So a.s. liminf (1/T) E[number of labels | D] >= E[b_t/(b_t + e^rho)] >= beta/(1 + e^rho), with beta = E b_t > 0.

*Proof.* (a) det(I + M_1 + M_2) <= det(I + M_1) det(I + M_2) for positive semidefinite M_i: the left side is det(I + M_1) det(I + K M_2 K) with K = (I + M_1)^-1/2, and K M_2 K has the eigenvalues of M_2^1/2 K^2 M_2^1/2 <= M_2. With (*), for every history with labels S_1..S_L, surely,

    prod_l m(S_l) / m(all)   <=   exp(|a|^2/2tau^2) prod_l exp(|P_l r_l|^2 / 2s^2).

Posterior masses are at most 1, so Pi(H|D) <= [Pi(H|D)/Pi(H_1|D)]^alpha, and 1 - Pi(H_1|D) <= sum_{H != H_1} [Pi(H)/Pi(H_1)]^alpha [prod_l m(S_l)/m(all)]^alpha. In a fixed history the labels use disjoint, independent rows, and k changes make at most k+1 labels: by A5 the last factor has expectation at most exp(alpha|a|^2/2tau^2) A^(k+1). A history with k changes is given by their places, C(T-1, k) <= T^k/k! choices, and their destinations; its prior odds are (h/(1-h))^k times the destinations' chances. The j-th change has at most j destinations, and sum_i p_i^alpha <= j^(1-alpha) over them (Hölder). So the histories with k changes add at most exp(alpha|a|^2/2tau^2) A z^k / (k!)^alpha, and sum_{k>=1} z^k <= 2z.
(b) The histories in which batch t is not alone correspond one to one to the pairs (H', l): H' has t alone, l is another label of H', and t is moved into l. For such a pair, Pi(H'_{t->l} | D)/Pi(H' | D) = [Pi(H'_{t->l})/Pi(H')] p(y_t | rows of l)/m_new(y_t), and p(y_t | rows of l) is a normal density with covariance at least s^2 I, hence at most (2π s^2)^(-n/2) = m_new(y_t)/b_t. Summing over l (A6) and over H': Pi(t not alone | D) <= (e^rho/b_t) Pi(t alone | D). There are at least as many labels as batches alone; the b_t/(b_t + e^rho) are i.i.d. and bounded (strong law), and b_t <= 1. ∎

*Price and batch size.* By (b), the expected number of false one-batch labels stays bounded only if e^rho grows like T: log T - const per carved-out batch (two changes), for every working variance. (A6 holds with rho = 2 log(1/(h p)) for a constant hazard h and destinations' chances that are at least p and do not depend on where t sits.) By (a), a price per change of log((1-h)/h) >= (1/alpha) [log T + 2 log A + log(2/eta)] + |a|^2/2tau^2 leaves all histories with extra labels an expected mass of at most eta. For normal residuals independent of x, A = (1 - alpha v/s^2)^(-d/2) serves if s^2 > alpha v; at s^2 = v, where a learned variance tends (a large label's mean square residual tends to v by the strong law), alpha = 1/2 gives 2 log T + 2 d log 2 + const. Between (b) and (a) I have no result. Larger batches help twice: beyond n = d the fit term D_t stops growing while O_t grows like (d/2) log n, and N rows make only N/n batches.

**Corollary 2 (for calibration).** Let y = zeta(x) + e with noise e ~ N(0, sigma^2) independent of x; delta = zeta - phi'theta* is the simulator's error at the L2 projection ([Tuo and Wu](https://arxiv.org/abs/1507.07280)) and kappa = E delta^2 / sigma^2 the error-to-noise ratio, so v = sigma^2 (1 + kappa). Let every batch have rank n.
(i) Given a batch's inputs, D_t/sigma^2 is NONCENTRAL chi-square with n degrees of freedom and noncentrality sum_i delta(x_i)^2/sigma^2 (mean n kappa); central only where delta = 0.
(ii) *At the noise variance*, E D_t/2s^2 = (n/2)(1 + kappa), and the true history loses exponentially once kappa > 2 (rhobar + E O_t + |a|^2/tau^2) / (n (1 - 2/(1+omega))) - 1 (Theorem 2, with its omega). Below that a new label still wins on the share p of Corollary 1, whose lower bound is a tail of that noncentral law and rises as delta is scaled up.
(iii) *At s^2 = v*, E D_t/2s^2 = n/2 and p <= n/2rho, for every kappa.
A likelihood without a discrepancy term has to carry the discrepancy in its variance. With 4 rows the mean fit term E D_t/2s^2 is 2 nats at the right variance and, at the noise variance, 6 nats where v is 3 times the noise (the studies' usual error) and 14 to 18 where it is 7 to 9 times (four times the error variance); a carve-out at a hazard of 1/20 costs 2 log 19 = 5.9 nats, plus the destinations' chances and the Occam factor.

## 3. SW as coded: which assumptions fail

- **A1, A2.** The simulator is not linear and theta has a uniform prior on a box. The results are for the tangent model at theta*, which with 4 rows and 5 parameters fits every batch exactly (D_t = |r_t|^2); the simulator in its box need not, and a new label's evidence is an integral over several modes.
- **One s^2.** Each label has its own inverse-gamma variance, floored at the noise variance; a new label inherits the law with shape at most 5. Covered: a large label's variance tends to v, and at rank n with omega_t large a new label's evidence hardly depends on its variance (d log m_new / d log s^2 lies between -n/(2(1+omega_t)) and u_t'A_t^-1 u_t/(2(1+omega_t))). Not covered: the low variance a small label infers from a batch it fits exactly, which favours false labels beyond Theorem 3.
- **Price.** The hazard is learned, (1 + changes)/(19 + t) in the setting `shared`: with j changes elsewhere a carve-out costs log[(16+T-j)(17+T-j) / ((j+1)(j+2))] before the destinations' chances, 9.5 nats with none and 5.2 with ten in 150 batches. Under one regime that is about 2 log T, above (b)'s threshold and in line with the toy's 1.0 to 1.2 labels. Not proved: (a) fails for this prior, where each small number of changes has prior mass about 19/T, so the Occam factors that (a) drops must do the work. With real changes the price stops growing and every change, true or false, lowers it; A6 then holds only with the largest price, so (b) is silent. I expect a small rate of false labels in proportion to the stream; unproved.
- **A5** is unchecked. For large sets it amounts to s^2 > alpha lambda_max(G^-1 K), K = E[r^2 phi phi'] (the sandwich; heuristic, by the central limit theorem). Measured for method4.md: 1.04 v (family A), 1.23 to 1.38 v (B); at s^2 = v that leaves alpha below 0.96 and 0.72.
- **Posterior, A3.** SW keeps 128 or 192 histories, at most 48 labels (where Theorem 2's growth stops), and clouds for theta. A3 holds in the studies; it fails when the input law shifts inside a regime.

## 4. Known, and new

Known: the normal linear marginal likelihood (textbook). 3b is the mechanism of the inconsistency of Dirichlet process mixtures for the number of clusters ([Miller and Harrison](https://arxiv.org/abs/1301.2708)), here for a switching prior and as a count; under a misspecified component the count diverges in finite mixtures too ([Cai, Campbell and Broderick](https://arxiv.org/abs/2007.04470)). A variance below v is a learning rate above the safe one ([Grünwald and van Ommen](https://arxiv.org/abs/1412.3730)); tempering stops over-clustering ([Miller and Dunson](https://arxiv.org/abs/1506.06101)). One fixed split with growing parts is model selection under misspecification ([Sin and White](https://ideas.repec.org/a/eee/econom/v71y1996i1-2p207-225.html), abstract only seen; sandwich: [White](https://www.econometricsociety.org/publications/econometrica/1982/01/01/maximum-likelihood-estimation-misspecified-models)): all the old (b) could claim. [Yiu et al.](https://arxiv.org/abs/2604.14322): outliers, known noise covariance, nothing on label counts.
New as far as I found (with doubt: every step is elementary): Theorem 1 with price and Occam factor explicit; the threshold in v/s^2 and in kappa (Theorem 2, Corollary 2); the bound over all histories, recurrent ones included, valid at s^2 = v through the power alpha (3a); the count of one-batch labels for every variance (3b). The old (c) on input laws is withdrawn, not restated.
