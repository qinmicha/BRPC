# Entrance recall: when borrowed history helps and when it harms (theory for the paper; revised 2027-01-01 after the referee's review)

For the original entrance recall only; no new mechanism. Two theorems are the centre: **A**, benefit and harm of a loan, and **B**, protection against a wrong recall under any selection. One parameter throughout. The Gaussian analysis is a **benchmark**, not a model of the code: the coded method repeats and cuts its selection, and its particle filter has a batch-dependent likelihood scale and a transition with a flat part. Section 4 says what the benchmark leaves out and how large that is in toys. What the review changed, and the one point I do not accept, is in section 7.

## 1. Setting

- **S1.** In regime r a row is y = zeta_r(x) + e, the x independent draws from one law, e independent of x with mean 0 and variance sigma^2. Norms and inner products are those of L2 of that law.
- **S2.** theta_r is the minimiser of Q_r(theta) = ||zeta_r - f(., theta)||^2 on one isolated branch, chosen the same way for every regime. g_theta = df/dtheta.

**Lemma 1 (alike responses, alike thetas; standard).** Let I be an interval on which Q_1'' / 2 >= lambda > 0 and ||g_theta|| <= B, and let theta_1, theta_2 minimise Q_1, Q_2 over I, inside or at an end. Then

    |theta_1 - theta_2|  <=  |<zeta_1 - zeta_2, g at theta_2>| / lambda  <=  (B / lambda) ||zeta_1 - zeta_2||.

*Proof.* Optimality on I gives Q_1'(theta_1)(theta_2 - theta_1) >= 0 and Q_2'(theta_2)(theta_1 - theta_2) >= 0. Strong convexity gives [Q_1'(theta_2) - Q_1'(theta_1)](theta_2 - theta_1) >= 2 lambda (theta_2 - theta_1)^2. So 2 lambda (theta_2 - theta_1)^2 <= Q_1'(theta_2)(theta_2 - theta_1) <= [Q_1'(theta_2) - Q_2'(theta_2)](theta_2 - theta_1), and Q_1' - Q_2' = -2 <zeta_1 - zeta_2, g>. ∎

Only the part of the response difference along the simulator's tangent moves theta; a response distance of zero forces the same theta on the branch. The converse fails (the same theta with another discrepancy), and across two basins there is no bound. Toy: the ratio of the two sides is at most 0.92 in 2,771 pairs.

## 2. Theorem A: benefit and harm of a loan

Assumptions.
- **A1.** Inside the current segment theta is constant, and after j batches the likelihood of its rows is Gaussian in theta, proportional to exp(-(theta - X_j)^2 / (2 v_j)), with X_j unbiased for theta and of variance v_j. v_j is the actual cumulative variance; it need not fall like 1 / j.
- **A2.** The checkpoint N(m_a, v_a) is fixed before the current segment's rows are seen. m_a is unbiased for its regime's theta_a with variance v_a, and independent of the current rows.
- **A3.** The prior of theta is that checkpoint alone. Delta = theta - theta_a.

**Theorem A.** Let a_j = v_j / (v_j + v_a). The posterior mean X_j + a_j (m_a - X_j) has expected squared error, over both visits,

    v_j + a_j^2 (Delta^2 - v_j - v_a).

So: (1) at batch j the loan lowers the error iff Delta^2 < v_j + v_a; (2) over a set S of batches it lowers the summed error iff

    Delta^2  <  Delta_c^2 = sum over S of a_j v_j / sum over S of a_j^2,

the information-weighted threshold; (3) for a return, Delta = 0, the error is v_j v_a / (v_j + v_a); (4) if both regimes' thetas lie in an interval on which Lemma 1 holds with B and lambda, then **||zeta - zeta_a|| < (lambda / B) Delta_c** is enough for (2).

*Proof.* The error is (1 - a_j)(X_j - theta) + a_j (m_a - theta_a) - a_j Delta: two independent terms of mean 0 and a constant. Its mean square is (1 - a_j)^2 v_j + a_j^2 v_a + a_j^2 Delta^2, and a_j (v_j + v_a) = v_j turns this into the display. Sum it for (2). (4) is Lemma 1. ∎

Remarks.
- **In batches.** With equal information in every batch, v_j = v_1 / j, and a checkpoint worth J batches, v_a = v_1 / J: a return's squared error is the local one times j / (j + J), and Delta_c = kappa one-batch sds. kappa is 0.42 to 1.03 in the cases I tabulated (J from 2 to very large, loans from batch 1 or 3 of 10 or 20): 0.70 for J = 10 from batch 1 of 10. These numbers are illustrations. A better history and a longer segment make the safe distance smaller.
- **What J is.** A checkpoint filtered up to its segment's k-th batch: k. Smoothed over a segment of M batches with a constant theta: M. Under a random walk of variance r v_1 a batch, for a linear Gaussian filter in its steady state and a two-sided smoother inside a long segment: (1 + sqrt(1 + 4/r)) / 2 filtered, sqrt(1 + 4/r) smoothed.
- **In noise units.** The local estimate from N rows has, asymptotically and under the usual conditions (independent rows, a consistent solution inside the box, a finite score variance, lambda_r > 0), variance (sigma^2 B_r^2 + E[delta_r^2 g^2]) / (lambda_r^2 N), with B_r and lambda_r at theta_r. So the condition in (4) holds if ||zeta - zeta_a|| < kappa sigma / (c sqrt(b)), with c = (B / lambda) / (B_r / lambda_r) >= 1 and b rows a batch. c tends to 1 as the two regimes come together; only then has lambda gone. (The first version claimed this without c. The referee's example f = theta^2, responses 9 and 4, has c = 6 and shows the claim false.)
- Toy (linear, 40,000 replicates): Theorem A's value, averaged over the designs that were drawn, matches the measured error to three decimals at every batch and distance; the summed gain is zero at 0.67 one-batch sds where the formula says 0.68.

## 3. Theorem B: protection against a wrong recall

Setting. Theta is the box. L is the likelihood of the current segment's rows, any non-negative function, the same under every prior (it may contain the filter's transitions; then the laws below are laws of theta at the segment's start and the means are those of the current theta). U is the flat law on the box, pi_1 .. pi_K are the entrances' laws, w in (0, 1] is the flat weight. For weights q that sum to one write est(q) for the posterior mean under (1 - w) sum q_k pi_k + w U; est_k under (1 - w) pi_k + w U; est_0 under U alone, the arm `Flat`; m_k and m_0 for the evidences of pi_k and U.

**Theorem B.** (i) est(q) = sum of omega_k est_k, with omega_k proportional to q_k [(1 - w) m_k + w m_0]. Hence, for EVERY q, also one chosen from the same rows (a threshold on the distance, softmax weights, keeping the best 32, all of it repeated at every batch),

    |est(q) - est_0|  <=  the largest |est_k - est_0| over the entrances with q_k > 0.

(ii) est_k - est_0 = p_k (nu_k - est_0), nu_k the posterior mean under pi_k alone and p_k = (1 - w) m_k / ((1 - w) m_k + w m_0) <= min(1, ((1 - w) / w) m_k / m_0). So an entrance moves the estimate only while the rows' Bayes factor for its law against the flat law is not small.
(iii) Gaussian benchmark on the whole line: L proportional to exp(-(theta - X)^2 / (2 v_j)), pi_k = N(m_k, v_k), the flat part of density w / R everywhere. With a = v_j / (v_j + v_k) and Lambda = log((1 - w) / w) + log(R / sqrt(2 pi (v_j + v_k))) >= 1/2: |est_k - est_0| <= sqrt(2 a Lambda v_j). With (i): whatever is selected, and however far away it is, the RMSE is at most (1 + sqrt(2 a Lambda)) times that of `Flat`, a and Lambda the largest among the entrances.

*Proof.* (i) Numerator and denominator of est(q) are linear in q, because the q_k sum to one: each is the q-weighted sum of the single-entrance numerators or denominators. A weighted mean lies between its extremes. (ii) The posterior under (1 - w) pi_k + w U is the mixture of the posteriors under pi_k and under U with weights (1 - w) m_k and w m_0. (iii) Here est_0 = X, nu_k = X + a t with t = m_k - X, and p_k <= min(1, exp(Lambda - t^2 / (2 s^2))), s^2 = v_j + v_k. If t^2 <= 2 s^2 Lambda then p_k^2 t^2 <= 2 s^2 Lambda; beyond it p_k^2 t^2 <= exp(2 Lambda) t^2 exp(-t^2 / s^2), which falls from that value. And a^2 s^2 = a v_j. Minkowski's inequality gives the RMSE. ∎

Remarks.
- A flat weight that depends on the data and is at least w only shrinks the shift: for a fixed q the weight p of the history part falls as the flat weight rises.
- (i) and (ii) hold for any box and any likelihood. (iii) is proved on the line only. At a box edge the flat part's evidence and both means are those of truncated normals, as the referee says, and I have no proof there. Checked instead: in 20,000 draws with the local estimate from 2 sds outside to 3 sds inside an edge the bound was never exceeded (largest 0.75 of it); on the line, 0.78 in a million draws. I had expected violations at the edge.
- Size, toy with the threshold in front (Lambda 6.9 at w = 0.02 and 4.1 at w = 0.25; the bound allows 4.6 and 3.8 times `Flat`): the loss is largest for a regime about 2 one-batch sds away, 1.9 times the local RMSE over a segment of 10 at w = 0.02 and 1.6 at w = 0.25; a true return has 0.50 and 0.51. v5.33 saw about 1.5 with another filter.
- Heuristic: the history part lasts until the rows have spoken about Lambda nats against it. Summed over a segment a wrong loan then costs about Lambda one-batch variances at the worst distance (toy: 7.4 and 3.9; I had predicted twice that), against a gain of 2.1 for a true return.
- A second basin (v5.33's case D): Lemma 1 gives nothing, and by (ii) the loan lasts as long as the Bayes factor stays large, about Lambda / (b rho^2) batches if the rows speak rho^2 nats each against the old theta. This assumes a fixed Gaussian working variance and two simple hypotheses. Toy, one case: thetas 1.29 apart, responses 0.54 apart, 0.58 nats a row; 3.2 times the local RMSE over the segment at w = 0.02, 2.2 at w = 0.25.
- The coded transition has a flat part of its own at every batch. It adds protection and is not analysed here.

## 4. What the benchmark leaves out, measured in toys

**Selection on the same rows: the weakest link.** Theorem A needs a checkpoint chosen beforehand; the method admits by a distance computed from the very rows it then calibrates on. Theorem B covers this but bounds only the shift. Measured (one earlier visit; threshold keeping 90 % of one-window returns; squared error over Theorem A's value with the same admissions):

| distance, one-batch sds | batch 1 | batch 2 | batch 6 |
|---|---|---|---|
| 0, a return | 1.47 | 1.11 | 1.04 |
| 1 | 1.07 | 1.03 | 1.02 |
| 2 | 1.05 | 1.03 | 1.01 |

At a return the excess comes from the 0.3 % of cases in which every entrance is refused: those have the worst local estimates, 16 times the average squared error. Among the admitted the two errors stay uncorrelated (0.00 to 0.05). With four earlier visits the choice among entrances costs more: 0.056 of the local squared error at batch 1 with the threshold against 0.037 with all admitted, and 0.089 to 0.103 for the nearest entrance alone. So the benchmark is good to a few per cent except at the first batch of a return.

**Admission by estimated curves.** For fixed, independent pairs of batches whose fitted curves have mean difference d and a common covariance C with trace S: E D_n^2 = ||d||^2 + 2 S, and with normal deviations Var D_n^2 = (8 tr C^2 + 8 d'C d) / n (the variance of ||d + Z||^2 for Z with covariance 2 C, over n). The floor 2 S is an expectation; what eps keeps is a quantile; no band follows from these moments. What the toy shows, as a fact of that toy: the eps that keeps 90 % of one-window returns admits a regime 2 sds away in 60 % of cases after one batch and 25 % after six, and one 3 sds away in 30 % and 1 %.

**A changed discrepancy.** With 4 rows the fitted discrepancy is shrunk, so the distance is mostly one of thetas. A return whose discrepancy changed by 2 noise sds in L2 was still admitted (0.94 at batch 1, 0.83 at batch 6); at 4 noise sds it was lost (0.49, 0.06). The first version said such a return "is missed"; that was unjustified.

**4 rows against 20.** Every statement above is in one-batch sds, and with 20 rows that unit is 2.2 times smaller: a return gains the same ratio (0.49 of the local RMSE in the toy at both) but of an error five times smaller, and the neighbours that are harmed sit 2.2 times nearer (worst at 1 four-row sd instead of 2), while a regime 2 four-row sds away is admitted in 30 % of cases after one batch and never after six. So with 20 rows both gain and harm are smaller in absolute terms, and the comparison between scenes turns on how far apart the regimes are in 20-row sds.

## 5. What v5.52's records can show

The records hold: errors by place (EARLY, LATE, FIRST, ALIKE, ..), for given and for detected changes, 4 and 20 rows, the arms `Flat`, `Flat, delta`, `Pooled`, `Entrance`, `Oracle`; and every search of `Entrance` at n = 1 .. m with the kept entrances' distances, weights, regimes and theta differences.

- **exact scene.** `Entrance` against `Flat, delta`, which isolates theta's loan, and against `Flat`: the gain is larger at EARLY than at LATE (Theorem A: a_j falls as the segment's own information grows). Against the theorem if the later gain is the larger one.
- **near scene.** The gain is smaller than in `exact`, and the loan's distance (the weighted mean of the kept entrances' theta differences) goes with a smaller gain or a loss. Where the sign changes is not a test.
- **alike scene.** `Entrance` can lose to `Flat` in the first two batches (place ALIKE); by Theorem B (ii) the loss ends once the rows' evidence is against the old theta, so it should be smaller in the later batches of the same segments, which the per-batch estimates in the records give.
- **4 and 20 rows.** The same ratio at exact returns; smaller gains and smaller losses in absolute terms at 20 rows.
- **given and detected changes.** The theorems are for given changes; a late detection adds an error of its own, which the comparison of the two readings shows.
- **searches.** The weight on entrances of another regime should fall as n grows.

Not tests of these theorems: the exact ratios; one crossover or worst distance for all cells; monotonicity in the raw length of a segment; the dynamic scenes; MAE against POP. And the study has no arm for the nearest entrance alone, other flat weights or smoothing off, so those lines of the first version are dropped.

## 6. Toys and predictions

Scratchpad /private/tmp/claude-501/s/202570774666/scratchpad/borrow/: recall_gate.md (predictions before each run), recall_toy.py, recall_out.json, recall_toy2.py, recall_out2.json, and run 1 under _run1 names. Linear world: f = theta (x + 0.5), a discrepancy of the noise's size orthogonal to the regressor, 4 rows, 40,000 replicates. Nonlinear world: f = sin(2 pi theta x).

Predictions that held: Theorem A's formulas (exact when averaged over the designs; in batch counts within 0.03 to batch 8); the steady-state J; the zero-gain distance; Lemma 1; the sandwich variance (0.0073 against 0.0073, where sigma^2 / B^2 alone gives 0.0014); Theorem B's identity (to 4e-15 in 7,020 cases) and bounds; the order of the weights (uniform or the code's softmax 0.037, one visit 0.079, nearest alone 0.089 of the local squared error at batch 1); the three statements on rows; the size of the selection effect at a return.
Predictions that missed: normal laws for D^2 (spread 25 to 50 % too small, admitted shares off by up to 0.13); the summed cost of a wrong loan (half of what I predicted); a changed discrepancy losing the return at 2 noise sds; the look-alike at w = 0.02 (3.2 against at most 2.5); violations of (iii) at a box edge (none found). Run 1 of the toy had f = theta x, rows that can know nothing, and a first batch 1.6 times more variable than its rows say; the batch-count forms then missed by up to 35 %, which is why Theorem A is now written in v_j.

## 7. Standard parts, the review, and what I do not accept

Standard: Lemma 1; the sandwich variance ([White 1982](https://www.econometricsociety.org/publications/econometrica/1982/01/01/maximum-likelihood-estimation-misspecified-models)); Theorem A, which is conjugate normal shrinkage and its bias and variance ([Viele et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC3951812/), named by the referee, not opened by me); the moments of D^2; Theorem B (ii), the posterior under a robust mixture prior ([Schmidli et al. 2014](https://ideas.repec.org/a/bla/biomet/v70y2014i4p1023-1032.html)). theta as a projection is [Tuo and Wu](https://arxiv.org/abs/1507.07280). I make no claim of priority for Theorem B (i) and (iii) or for the threshold Delta_c; I did not find them stated, after little search.

Accepted from the review, each checked: Lemma 2's cancellation was false (their example gives 6 <= 5); Theorems 3 and 4 needed the Gaussian likelihood and a preselected, unbiased, independent checkpoint, and are now one theorem in a_j; the old (iii) inherited the error; Theorem 5 is moments only; the box; the stability bound holds at a box end but the Pythagoras remainder does not (removed); a small lambda implies neither a narrow basin nor a near second one (removed); the drift formulas' conditions; selection as the weakest link.

Not accepted, one point: that the saved match diagnostics hold only the last search. The report's table uses the last search (scores.matched), but each job's record keeps every search at n = 1 .. m with the kept entrances' distances, weights and truth (tools/recall_matched/arms.py, lines 30 to 31; entrance.py, lines 87 to 102). What the records lack is the refused entrances, which are only counted; so a false-match rate by distance is indeed not in them.
