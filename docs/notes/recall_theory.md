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

## 8. The readings on v5.52's records, written before they were computed (2027-01-01 20:12 PST)

Seen before writing this: the two failed criteria (Entrance / POP 1.37 dynamic and 1.21 static, told to me), the headings of the report, the structure of a record (its keys, no error and no distance), the specification, and the tuned constants (flat weight 0.02, reset 0.02 a batch, motion 0.05, box 0 to 3; the study's eps 1.3, beta 10, m 3). Not seen: any table of the report, any error or distance in a record.

Definitions. e_A(t) = arm A's theta minus the true theta at batch t. `since` = batches from the true change, 0 at the change. Squared errors are pooled over the batches named. Intervals are 95 %, by bootstrap over streams (500 draws); 4 and 20 rows apart. Local standard error: se(cell, since) = RMSE of `Flat` under `given` at that `since`. The loan's distance at a search: its record's `of.loan`, the absolute weighted mean over the kept entrances of theta at the entrance's aligned batch minus theta now. Gain of A over B on a set of batches: 1 - sum e_A^2 / sum e_B^2.

- **V1, gain by the loan's distance (Theorem A).** Reading `given`; every search with kept entrances (n = 1, 2, 3) and its batch, all scenes; d = loan / se(cell, since); bins [0, 0.25), [0.25, 0.5), [0.5, 1), [1, 2), [2, 4), [4, inf). Gain of Entrance over `Flat, delta`, and beside it over `Flat`, in each bin. Supported if, for 4 and for 20 rows: (a) the gain in [0, 0.25) is positive, interval above 0; (b) the gain in [1, 2) is lower than in [0, 0.25), interval of the difference below 0; (c) some bin from 0.5 on has a negative gain, interval below 0. Refuted if (a) fails with the interval below 0, or the gain in [1, 2) or [2, 4) is at least that of [0, 0.25) with the interval of the difference above 0. A bin with fewer than 200 batches or 10 streams is not testable. Reported without a verdict: the bin where the sign changes and the bin of the largest loss. The same table under `detected` beside it, no verdict.
- **V2, near against exact.** `given`, EARLY (since 0 and 1 of returns): the gain of Entrance over `Flat, delta` in `near` minus that in `exact`, by rows. Supported if negative with its interval below 0 at both row counts; refuted if positive with its interval above 0 at either.
- **V3, early against late at exact returns (Theorem A: a_j falls).** Scene exact, `given`: the gain of Entrance over `Flat, delta` at EARLY minus that at LATE (since 2 and more of returns). Supported if positive with its interval above 0 at both row counts; refuted if negative with its interval below 0 at either. Beside it the same against `Flat`, and under `detected`.
- **V4, 4 against 20 rows.** Scene exact, `given`, EARLY. (a) RMSE of Entrance over RMSE of `Flat, delta`: the same ratio at 4 and at 20 rows. Supported if the two ratios differ by less than 0.10 and the interval of the difference holds 0; refuted if they differ by more than 0.15 and it does not. (b) The absolute gain, the mean of e^2 of `Flat, delta` minus that of Entrance, is smaller at 20 rows: supported if the difference, 20 minus 4, is negative with its interval below 0.
- **V5, told against detected (a late detection adds an error).** The same streams, scene exact and all scenes together, by rows: EARLY squared error of Entrance under `detected` minus under `given`, paired by stream. Supported if positive with its interval above 0 at both row counts in `exact`. Beside it: the share of true changes with a restart within two batches, and the same difference for `Flat`.
- **V6, alike against Theorem B.** Scene alike, `given`, alike segments. (a) The benchmark's bound with w = 0.02, R = 3, a = 1: Lambda_j = log(49) + log(3 / sqrt(2 pi se(cell, j)^2)). RMSE of Entrance over RMSE of `Flat, delta` at since 0, at since 1 and at since 2 and more, against 1 + sqrt(2 Lambda_j), for the last with j = 2. Supported if every ratio's interval lies below its bound; refuted if one lies above it. (b) Batch by batch: the share of batches of alike segments with |theta of Entrance - theta of `Flat, delta`| > sqrt(2 Lambda_j) se(cell, j). The benchmark says 0; as a description of the code it is refuted if the share is above 0.01. (c) Theorem B (ii): the ratio of (a) at since 2 and more minus that at since 0 and 1. Supported if negative with its interval below 0 at both row counts; refuted if positive with its interval above 0 at either.
- **V7, the distance of same-regime entrances by n.** Scene exact, `given`, searches in return segments, kept entrances with `same` = 1, D^2 = the recorded distance squared. Mean D^2 at n = 3 over mean D^2 at n = 1, by rows. Supported (no fall with the window) if the ratio is at least 0.8; refuted if at most 0.5 (a fall like 1/n gives 0.33). Said beforehand: the records list the kept entrances only, at most the 32 with the largest weights, so these are the nearest of those looked at; the height of a floor cannot be read off, only whether the distance falls with n.
- **V8, the weight on another regime by n.** Scene exact, `given`, return segments: the mean of `of.wrong` at n = 3 minus that at n = 1, by rows. Supported if negative with its interval below 0 at both row counts; refuted if positive with its interval above 0 at either. Beside it the same under `detected`, and the share of searches with a kept entrance by n.

## 9. Outcome of the readings (computed 2027-01-01 after section 8 was written; records read only)

`given` exists in 168 of the 552 records, 12 streams a cell; section 8 was written without knowing that, and every `given` reading rests on those 12. Scripts and output: the scratchpad's v552_read.py and v552_out.json.

| reading | numbers, with 95 % intervals | verdict |
|---|---|---|
| V1 gain by the loan's distance, in local standard errors | 4 rows: 0.50, 0.32, 0.16, -0.23 in the bins up to 2; the bin [2, 4) has 87 batches. 20 rows: 0.54, 0.30, 0.32, -0.20, -0.73 up to 4; beyond it 43 batches. Gain in [1, 2) minus gain in [0, 0.25): -0.73 [-0.92, -0.59] and -0.74 [-1.08, -0.47] | **supported** at both. The sign changes between the bins [0.5, 1) and [1, 2), at about one local standard error. The loss is largest in the farthest bin that has enough batches; where it is worst cannot be told |
| V2 near against exact | 4 rows: +0.02 [-0.13, 0.16]. 20 rows: -0.20 [-0.55, -0.12] | **not supported as written**: it holds at 20 rows; at 4 rows there is no difference. (The shift of `near` is under a quarter of the 4-row standard error, so Theorem A expects none there; my reading did not say so.) |
| V3 early against late, exact | 4 rows: 0.53 early, 0.13 late, difference 0.40 [0.18, 0.64]. 20 rows: 0.99 and 0.67, 0.31 [0.31, 0.97] | **supported**. Under `detected` the difference is gone: -0.01 [-0.16, 0.18] and -0.08 [-0.34, 0.71] |
| V4a the same ratio at 4 and 20 rows | RMSE of Entrance over `Flat, delta`: 0.69 [0.55, 0.78] at 4 rows, 0.12 [0.09, 0.49] at 20; difference -0.57 [-0.68, -0.14] | **refuted** |
| V4b a smaller absolute gain at 20 rows | 0.139 at 4 rows, 0.009 at 20; difference -0.129 [-0.167, -0.091] | **supported** |
| V5 a late detection adds an error, exact | 4 rows: +0.009 [-0.031, 0.044]. 20 rows: +0.0045 [0.0011, 0.0105] | **not supported as written**: it holds at 20 rows, not at 4. Over all scenes it is positive at both, +0.031 [0.010, 0.057] and +0.013 [0.007, 0.019] |
| V6a alike against the benchmark's bound | Entrance over `Flat, delta` at since 0, 1, 2 and more: 1.02, 1.08, 1.02 at 4 rows; 1.40 [1.28, 1.55], 1.23, 1.04 at 20 rows. Bounds 3.9 to 4.0 | **supported**, weakly: the bound is three times the largest harm |
| V6b shifts over the bound, batch by batch | 0 of 1,919 at 4 rows; 2 of 1,919 at 20 rows, the largest 1.07 of the bound | **supported** (under 0.01); the benchmark's "never" is not exact for the code |
| V6c the harm ends | late minus early: -0.03 [-0.10, 0.05] at 4 rows, -0.28 [-0.37, -0.20] at 20 | **not supported as written**: it holds at 20 rows; at 4 rows there is no early harm that could end |
| V7 same-regime distance by n | D^2 at n = 1, 2, 3: 0.120, 0.168, 0.191 at 4 rows, ratio 1.59 [1.49, 1.70]; 0.0203, 0.0220, 0.0224 at 20 rows, 1.10 [1.07, 1.14]. The true curves' distance is 0 | **supported**: the distance does not fall with the window, it rises |
| V8 weight on another regime by n | `given`: 0.43, 0.30, 0.23 at 4 rows, -0.20 [-0.23, -0.17]; 0.012, 0.004, 0.002 at 20 rows, -0.011 [-0.013, -0.008] | **supported** |

Not testable on these records: where the loss is worst (the softmax seldom lends from far, so far loans are few); the height of the distance's floor (only kept entrances are listed); Theorem B (i) itself (single-entrance estimates are not saved).

Computed afterwards, with no reading written beforehand (v552_more.py, v552_tail.py, v552_late.py), for section 10:
- Large errors. Without a memory the first two batches of an exact return are off by more than 0.3 in 26 % of cases at 4 rows and 0.9 % at 20 (`Flat, delta`, told changes); these cases carry 95 % of the squared error. With the loan: Entrance 11.6 % and 0 %; POP 2.1 % and 0 %.
- When Entrance is off by more than 0.3 at 4 rows, what it borrowed was near (mean distance 0.06; far in 1.5 % of these cases), `Flat, delta` was off the same way in 94 %, and the Oracle's entrances leave 73 % of them off.
- What history holds. At the last batch of a segment (exact, 4 rows, told changes) Entrance is off by more than 0.3 in 6.1 % of cases, `Flat` in 6.4 %, POP in 0 %, POP without memory in 0.6 %; squared errors 0.124, 0.126, 0.0002, 0.004. At 20 rows: 0.002 for Entrance, 0.00001 for POP.
- The gain of Entrance over `Flat, delta` at 4 rows hardly depends on the weight on other regimes: 0.54, 0.52, 0.58 for weights up to 0.1, 0.3, 0.6, and 0.41 above.
- Under `detected` a return's first search comes within its first two batches in 64 % of cases at 4 rows (never in 9 %), in 91 % at 20 rows.
- In the median the first batch of an exact return is helped alike: Entrance to 0.37 of `Flat, delta`, POP to 0.39 of POP without memory (4 rows); 0.37 and 0.34 at 20 rows.

## 10. For the owner's report: what the theory explains of v5.52, and what it does not

**What the records show.** Entrance beats BRPC (0.74 dynamic, 0.78 static) and its own estimator without history (`Flat`: 0.80 and 0.80; 0.63 and 0.57 with told changes), and loses to POP (1.37, 1.21), almost wholly at 4 rows (1.80 and 1.37, against 1.04 and 1.07 at 20). Without a memory the two estimators are about level in the early revisit (`Flat` over POP without memory 1.15 and 0.84). So the difference lies in what the memory is worth: POP's memory takes its error to 0.72 and 0.61 of its own arm without one, Entrance's history to 0.80.

**What the theory explains.**
- *Why the loan helps.* Theorem A: a loan within a quarter of a local standard error removes half the squared error, the gain falls with the distance and becomes a loss beyond about one standard error (V1), and it is larger early than late (V3). BRPC and `Flat` start every segment with nothing.
- *Why not as much as POP.* Theorem A prices a memory by its own error: J = the local variance over the variance of what is lent. At 4 rows what the entrance family can lend is poor: at a segment's last batch its own estimate has squared error 0.12 and is off by more than 0.3 in 6 % of cases, where POP's label has 0.0002 and 0 %. The first batch without memory has 0.29, so the loan is worth about two batches to Entrance and hundreds to POP. Measured in the first batch of an exact return: squared error 0.44 of the arm without memory for Entrance, 0.08 for POP.
- *Why 4 rows are the weak case.* (1) The loan comes late: a third of returns have no search in the two batches that are scored, and Theorem A's gain is early; under detected changes the gain is no longer larger early than late. (2) History's own error, as above; at 20 rows both memories are sharp, and both arms take the first batch's error to about a third in the median.
- *What is not the cause.* The weight of 0.4 to 0.7 on entrances of other regimes at 4 rows costs little: the gain is the same for weights from 0 to 0.6, because other regimes lie within a quarter of the 4-row standard error, which Theorem A says is harmless. And Entrance's large errors are not wrong recalls: what was borrowed was near, and even the Oracle's entrances leave three quarters of them.

**What it does not explain.**
- The benchmark said the same ratio at 4 and 20 rows; the records say 0.69 against 0.12 (V4a, refuted). The Gaussian benchmark has no wrong basins, and here they are 95 % of the squared error.
- Why the entrance family's own estimate stays poor at 4 rows late in a segment (`Flat` has the same error, POP without memory a thirtieth of it). That is the estimator, not the borrowing, and this note has no theorem on it.
- The late batches, where POP is four times better in the static scenes and POP without memory still two times; the dynamic scenes; how POP finds its label; the size of the harm in `alike` (1.40 at the first batch at 20 rows, inside Theorem B's bound of 4).
- Three readings hold at 20 rows only (V2, V5, V6c).

**Conjecture, not shown by the records.** That the motion and the reset of the entrance family's filter are what keep its estimate from settling at 4 rows, and that the flat parts which guard against a wrong loan are what let a wrong basin back in. The records show the size of the effect, not its mechanism.
