# Particle filter with a guided jump part: derivation (design study, 2026-12-24; revised the same day after consultation 51)

Derivation behind v524_spec.md. The study's code (`pfd.py`: model, exact references, proposals, filters; `pfd2.py`: veto ratio, smoothing;
`pfd3.py`: stored regimes; `pfd4.py`: two-batch refresh) is in the design study's scratch folder, not in the repository. Numbers quoted are
in v524_development.md. Changed in the revision: section 3 (proper weighting is conditional; generators), 4 (M_b of the fixed share;
condition (C); what the evidence statement covers), 6, 7, 8, 9 and 10 (the self-built archive).

Notation. theta_t in the box B = prod_k [lo_k, hi_k], volume V, U = uniform law on B. Batch t has the likelihood L_t(theta) (ThetaPF's: the
tempered Gaussian with the adaptive noise scale; a fixed function of theta once the batch is in, the same for every arm and every prior, so
its constants cancel in every evidence ratio). q_k = 0.05 (hi_k - lo_k) / 3, h = 0.02.

## 1. Transition model

    T(theta, theta') = (1 - h_J - h_C) K(theta, theta') + h_J U(theta') + h_C C(theta, theta')

- small motion  K(theta, theta') = prod_k phi((theta'_k - theta_k) / q_k) / (q_k Z_k(theta_k)),
  Z_k(theta_k) = Phi((hi_k - theta_k) / q_k) - Phi((lo_k - theta_k) / q_k)   (the existing truncated step);
- joint regime jump  U(theta'): every coordinate is redrawn;
- coordinate jump  C(theta, theta') = (1/d) sum_k U_k(theta'_k) prod_{j != k} K_j(theta_j, theta'_j): one coordinate is redrawn, the others move.

The existing ThetaPF has prod_k [(1 - h) K_k + h U_k] = sum over subsets S of h^|S| (1 - h)^(d - |S|) prod_{k in S} U_k prod_{k not in S} K_k.
For d = 1 all forms agree with (1 - h) K + h U. For d > 1 the existing form gives a joint change of all coordinates the probability h^d
(4e-4, 8e-6, 3e-9, 3e-14 for d = 2, 3, 5, 8) and "something jumps" the probability 1 - (1 - h)^d (0.04, 0.06, 0.10, 0.15): it is at once
too stiff for a regime change and too loose inside a regime, and both grow with d.

Default of this design: h_J = h = 0.02, h_C = 0 (a regime change redraws theta; this is what the streams of the project do, and it is the
one-dimensional model). h_C > 0 is a prespecified variant for streams in which single parameters change. The choice is a modelling
decision, separate from the sampling: section 9 says how each is checked.

## 2. Exact recursion and the two facts the filter uses

Unnormalised filter measure gamma_t (joint of theta_t and the batches so far), Z_t = gamma_t(1). With h_C = 0:

    gamma_t(theta') = L_t(theta') [ (1 - h) int gamma_{t-1}(d theta) K(theta, theta') + h Z_{t-1} U(theta') ]
                    = stay part                                              + h Z_{t-1} B_t beta_t(theta'),
    B_t = int U L_t   (jump evidence of batch t),     beta_t = U L_t / B_t   (jump posterior of batch t).

(F1) The jump term does not depend on the past: B_t and beta_t are functions of batch t alone. One sample of it serves every filter that
     processes batch t: the flat run, every borrowing run, the replays of a query, the history filter, the backward filter of section 7.
(F2) gamma_t is linear in the start law, and the first batch of a flat start is the jump term itself: gamma_tau(U) = B_tau beta_tau.

Run-length form. Let G_{r->t} be the measure "born from U at batch r, no jump since":
    G_{r->r} = U L_r,     G_{r->t}(theta') = (1 - h) L_t(theta') int G_{r->t-1}(d theta) K(theta, theta'),     g_{r,t} = its mass,
and G^P_{tau->t}, g^P_{tau,t} the same from a start law P at tau. Then for every start law P
    gamma_t(P) = G^P_{tau->t} + h sum_{r = tau+1..t} Z_{r-1}(P) G_{r->t},      Z_t(P) = g^P_{tau,t} + h sum_{r = tau+1..t} Z_{r-1}(P) g_{r,t}.
Only the first term knows the prior. With the coordinate jump the stay kernel K is replaced by ((1 - h_J - h_C) K + h_C C) / (1 - h_J)
everywhere; nothing else changes.

## 3. The jump sample: explore, then importance-sample

Needed per batch: a sample J_t = {(vartheta_j, v_j), j = 1..M_b}, v_j >= 0, that is PROPERLY WEIGHTED GIVEN THE PAST AND ITS PROPOSAL:
    E[ sum_j v_j f(vartheta_j) | F_{t-1}, q_t ] = int f U L_t   for every bounded f   (so B^_t = sum_j v_j is unbiased for B_t).
The condition is conditional on purpose: the proposal q_t may be built from anything known before the weighted draws are made, the
past particles and the stored clouds included; only the draws themselves must be fresh given q_t.
Construction:
 1. Explorer. Any algorithm that looks at batch t and returns points with shapes and weights (c_m, S_m, omega_m). It may adapt freely
    (temperature ladder, move scales, populations, optimiser starts, earlier particles, stored history clouds).
 2. Frozen proposal  q_t(theta) = (1 - eps) sum_m omega_m k_m(theta) + eps U(theta),   eps = 0.1 (0.05 for the profile mixture),
    k_m one of:  kernel mixture (Gaussian or Student t_5 at c_m with covariance from the 4d + 2 nearest pilot points);
                 Laplace mixture (t_5 at an optimiser end point, inflated Gauss-Newton covariance);
                 coordinate-profile mixture  k_m(theta) = prod_k q_mk(theta_k), q_mk piecewise constant on G cells and proportional to
                 L_t(c_m with coordinate k moved through the cells): the one-dimensional conditionals through c_m.
 3. vartheta_j ~ q_t, the numbers per component by one systematic draw, independent of step 1 given q_t;
    v_j = U(vartheta_j) L_t(vartheta_j) / (M_b q_t(vartheta_j))   (0 outside the box).
Unbiasedness needs only that q_t is fixed before the vartheta_j are drawn and that eps > 0 (then v_j <= L_t / (M_b eps): finite variance).
With the systematic allocation n_m (E n_m = M_b times the component's share) and the FULL mixture density in the weight,
    E sum_j v_j f = sum_m E[n_m] int k_m f U L_t / (M_b q_t) = int f U L_t.
Nothing the explorer does can bias the evidence; a bad explorer costs variance only (a missed mode is then found by the eps-share alone).
Sharing: one sample of a batch may serve every filter whose proposal q_t is the same (flat run, restart run, memory-as-prior run);
a filter with another proposal (memory as proposal: the clouds enter q_t) needs draws of its own. So the jump sample gets a random
number generator of its own, indexed by stream, batch and proposal, apart from the filters' generators: arms then share it by
construction instead of by the accident of equal seeds (in the development runs G0 and GM started from equal seeds and their jump
samples parted as soon as GM drew for its first stored cloud).

Why not use the tempered SMC's own output as the jump sample (the quick diagnostic did)? Its evidence is the product of the ladder's
increments, estimated with a population that reallocates itself among modes. Measured on single batches (v524_development.md, E1): standard
deviation of the log evidence 1.4 (five parameters) and 2.9 (eight) at 20,000 evaluations, the typical run 1 to 3 nats too low; the same
kind of population followed by steps 2-3 has 0.05 and 0.9, an optimiser's end points followed by steps 2-3 0.04 and 0.18, the profile
mixture 0.02 and 0.05. The tempered output is also exact only with a ladder and move kernels fixed beforehand; with the adaptation the
diagnostic used it is consistent, not unbiased. And with equal weights it under-represents minor modes: against the truth that can look
better than the exact filter (v524_development.md, E0, point 3), which is why arms are compared with the exact filter of their model.

Cost. Explorer + M_b evaluations for step 3. Step 3 also evaluates q_t: O(M_b C d^2) flops for C kernel components (the largest part of
the processor time with a cheap simulator; C <= 256), O(M_b C d) table look-ups for the profile mixture.

## 4. The filter step, its weights and the evidence

State after batch t - 1: particles (theta_i, W_i), i = 1..M, sum W_i = 1, and Z^_{t-1}.
 stay   a_i by systematic resampling from W;  theta'_i ~ K(theta_{a_i}, .);  u_i = (1 - h) L_t(theta'_i) / M
 jump   the batch's jump sample, weights h v_j
 c^_t = sum_i u_i + h sum_j v_j,    Z^_t = Z^_{t-1} c^_t,    new particles = the M + M_b points with weights (u, h v) / c^_t
(the next step's resampling reduces them to M). With the coordinate jump: of the M stay particles a fixed share p_C has one coordinate
(chosen with probability 1/d) replaced by a stratified uniform draw; those get the factor h_C / p_C, the others (1 - h - h_C) / (1 - p_C),
in place of (1 - h). The one-dimensional remedy "fixed share p" of N particles is this step with the blind proposal q_t = U and
M = (1 - p) N stay particles, i.e. M_b = p N = p M / (1 - p) jump points (the draft said p M; corrected).

Unbiasedness. Write gamma^_t = Z^_t sum (weights) delta, Q_t f(theta) = int T(theta, theta') L_t(theta') f(theta') d theta'. Given the
past F_{t-1}: (A) E[number of i with a_i = j] = M W_j; (B) theta'_i | a_i ~ K(theta_{a_i}, .); (C) the jump sample is properly weighted
given F_{t-1} (section 3; it need not be independent of the past, and the draft's "independent" was more than is needed or true once the
proposal looks at stored clouds). Hence, by linearity alone,
    E[gamma^_t(f) | F_{t-1}] = Z^_{t-1} [ (1 - h) sum_j W_j int K(theta_j, theta') L_t f + h int f U L_t ] = gamma^_{t-1}(Q_t f),
and by induction E gamma^_t(f) = gamma_t(f); f = 1 gives E Z^_t = Z_t for every M and M_b. The particles need not be independent
(stratified numbers, shared jump samples): only (A), (B), (C) are used. This is a particle filter with random-weight proposals (nested
SMC); it is consistent as M and M_b grow.
What the statement covers: a FIXED transition and fixed potentials L_t, i.e. the flat model, with or without memory in the proposal.
It does not cover memory as prior with an archive the run builds itself (section 10). The logarithm of the evidence, normalised
estimates (posterior means) and ratios of evidences are biased in finite samples and consistent. Where the noise scale s_t^2 is
computed from the batch (the project's rule) L_t is not a likelihood of a fixed model and the product is a pseudo-evidence; it is still
the same function for every arm and for the exact reference.

## 5. Regime-stratified form (used inside the veto window; optional elsewhere)

Keep the jump samples of the last `lag` batches as separate components c = (particles, weights, log mass m_c), each advanced by the stay
step alone with its own particle number, and merge older ones into one pooled component by resampling from the union with weights
mass x weight (unbiased, as any resampling):
    stay of a component:  m_c <- m_c + log(1 - h) + log mean_i L_t(theta'_i);    birth at t:  m = log h + log Z^_{t-1} + log B^_t;
    Z^_t = sum_c exp(m_c);   posterior = sum_c exp(m_c - log Z^_t) (component's weighted particles).
lag = 0 is section 4. A component's mass estimate is then made with all of its particles whatever its current share, where the pooled
filter gives a component of share s about s M particles; this matters when a change shows only after several weak batches. It is the
particle form of the run-length recursion of section 2.

## 5b. The young regime: refresh from a two-batch sample (optional; tested in E3)

After a jump the stay step must carry a one-batch cloud (wide, many modes) through a second batch that leaves only a small part of it.
In 8 dimensions this, not the jump sample, is what keeps the filter from the exact one for a few batches (v524_development.md, E2: with an
accurate jump evidence the distance to the exact mean stays 0.08 to 0.10 in the first two batches of a regime and the stream's log
evidence is 40 to 65 nats low). The same construction as section 3 repairs it without leaving the model. For the regime born at t - 1,
at batch t:
    theta_{t-1} ~ q~ (frozen mixture from an explorer that looks at the POOLED rows of batches t - 1 and t, target U L_{t-1} L_t),
    theta_t ~ K(theta_{t-1}, .),        weight = U(theta_{t-1}) L_{t-1}(theta_{t-1}) L_t(theta_t) / (M_b q~(theta_{t-1})).
K is drawn from the model itself and cancels, so the pair has exactly the model's law U L_{t-1} K L_t, and the sum of the weights is an
unbiased estimate of g_{t-1,t} / (1 - h). In the notation of section 5 the component born at t - 1 gets these particles and the mass
log h + log Z^_{t-2} + log(1 - h) + log(sum of weights) in place of its moved one-batch cloud; Z^_{t-1} (made with the one-batch sample)
stays what it was, every term of Z^_t is unbiased, so Z^_t is. Cost: one more guided sample per batch on twice the rows.
Looking back further (three pooled batches) works the same way but the forward steps from theta_{t-2} cost effective particles
(by a rough Gaussian estimate about a factor 0.4 per further batch in 8 dimensions with this family's information per batch): one batch is the useful depth.

## 6. Start from a borrowed prior, and the veto's evidence ratio

Prior of a segment at tau:  R = w U + (1 - w) H,  H = sum_a q_a s_a (stored smoothed clouds), w = 0.25. By (F1), (F2):
    gamma_tau(R) = w B_tau beta_tau + (1 - w) H L_tau.
 - U part: the jump sample of batch tau, mass w B^_tau. No blind draw from the box is ever weighted by a likelihood.
 - H part: M_H particles from H by one systematic draw over the selected clouds, each distinct atom's likelihood once;
   Z^_tau(H) = sum_i (n_i / M_H) L_tau(theta_i)   (exact for the atomic H when every atom is used).
Two "worlds" share everything but their first component:
    Z_n(U) = g^U_{tau,n} + h sum_r Z_{r-1}(U) g_{r,n},     Z_n(H) = g^H_{tau,n} + h sum_r Z_{r-1}(H) g_{r,n},     Z_n(R) = w Z_n(U) + (1 - w) Z_n(H).
The components born at r > tau (their particles and their survival evidence g^_{r,n}) are common to both worlds and enter with the masses
h Z^_{r-1}(U) and h Z^_{r-1}(H). So one set of components gives the flat posterior, the borrowing posterior and the veto statistic
    rho_n = Z_n(H) / Z_n(U)   (borrow iff rho_n > w / (1 - w) = 1/3),
both evidences unbiased, the ratio consistent, the common terms identical numbers (perfect common random numbers). Its noise is that of
g^_H and g^_U of the two first components. After n = 6 the decision is frozen and the chosen world's components are merged into the
pooled filter.

The later components do not cancel in the ratio: they carry the same particles but enter the two worlds with different masses
h Z^_{r-1}(U) and h Z^_{r-1}(H), so their noise reaches rho_n through those.

A history that sits beside the data rather than on it (a near-return) needs a density: its atoms alone rarely fall where the likelihood
is. Give H a density (a kernel mixture on its atoms with a small bandwidth; this is a slightly different prior from the atomic H, and
the bandwidth is then a constant of the method) and treat
the M_H draws of H and the M_b draws of the batch's jump proposal q_tau as ONE sample of the mixture (M_H H + M_b q_tau) / (M_H + M_b)
(balance heuristic): every draw gets, for the history-born component, the weight H L_tau / ((M_H + M_b) x mixture density). Unbiased for
Z_tau(H) whatever H and q_tau are; measured, it halves the first-batch noise for near histories and costs nothing for right ones (E5).

Not recommended: one particle system for the mixture prior R with a history share u = (1 - w) H / R per particle (lambda_n = sum W_i u_i).
On paper it avoids the ratio of two estimates; measured from five parameters on, the few first-batch ancestors left after some
resamplings bias the share upwards (E5: +1.5 and +12 nats at five and eight parameters over n <= 6).

Measured for the existing construction (two filters, the flat one from a blind start): the flat evidence is typically too LOW from three
parameters on (the median of a blind estimate lies far below its mean), so the ratio is too high (2 to 12 nats at five parameters) and
a wrong history passes the veto in 18-53 % of the queries, with 65,536 query particles too (E5).

## 7. Smoothing for the stored history

Wanted: for the entrance batches a of a closed segment [s, e], a weighted cloud for p(theta_a | y_{s:e}) under a flat start.
The present smoother (FFBSm) reweights the FILTER cloud of batch a:  ws_i = W_i sum_j ws'_j T(theta_i, theta'_j) / (sum_l W_l T(theta_l, theta'_j)),
O(M^2 d) per batch. Backward sampling (FFBSi) draws N_s trajectories from the same backward kernel: O(N_s M d), or O(N_s) with rejection
where the transition density is bounded and the acceptance is not small (with a narrow K in several dimensions it is small).

The quadratic cost is not the problem: with a guided jump part the filter needs 1,000 to 2,000 particles, not 65,536, and M^2 d = 8e6
flops per batch at M = 1,024, d = 8. The problem is the SUPPORT. Both smoothers can only reweight or re-draw the filter particles of batch
a, and the filter cloud of an entrance batch (one or a few batches of a new segment) is much wider than the smoothed law (all batches
of the segment); in several dimensions almost no filter particle lies where the smoothed law is. Backward sampling does not change that.

Two-filter smoother with the right support. psi_b(theta) = p(y_{b:e} | theta_b = theta) obeys
    psi_e = L_e,     psi_b(theta) = L_b(theta) [ (1 - h) int K(theta, theta') psi_{b+1}(theta') d theta' + h int U psi_{b+1} ].
Because U is a proper law on the box, Psi_b = U psi_b is a finite measure and its recursion is the forward filter's, run over the batches
in reverse order: a "stay" step draws theta ~ truncated N(theta', q^2) and carries the extra factor prod_k Z_k(theta'_k) / Z_k(theta_k)
(K is symmetric up to its truncation constants; the factor is 1 farther than about 3 q from an edge), and the jump part is the SAME jump
sample of batch b with mass h (mass of Psi_{b+1}) B^_b. The total mass of Psi_s is Z again (a check). Then
    p(theta_b | y_{s:e})  proportional to  p(theta_b | y_{s:b-1}) psi_b(theta_b):
    weights on the backward particles of batch b:   W~_i sum_j W_{b-1,j} T(theta_{b-1,j}, theta~_i)     (b = s: W~_i itself, no sum).
(The factor 1 / U of the exact combination is a constant on the box and drops out.) The derivation is for the flat transition; with
memory as prior the backward recursion would need the archive as it stood at every batch, which is not worked out here.
Cost O(M M' d) per stored batch with M' forward particles in the sum (the cost of FFBSm, less with M' < M), no new likelihood
evaluation beyond the backward filter's own M per batch, and the support at an entrance is a cloud that has seen all later batches.
Rule: for a stored batch use the side that has seen more batches (backward support while b - s < e - b, the forward cloud with FFBSm
otherwise). Measured (E4, 1,024 particles): effective particles of the stored cloud at the first batch of a segment, present smoother
against two-filter: 402 / 202 (d = 3), 39 / 129 (d = 5), 3 / 79 (d = 8); in the middle of an eight-parameter segment both sides hold
only 10-30. A memory that stores the END of a regime (section 10) needs no smoother.

## 8. What is exact and what is approximate

| part | status |
|---|---|
| transition model, likelihood | as specified; the choice joint / coordinate jump is a model choice, checked against the exact filter of each model |
| evidence Z^_t of the flat model, every start law, memory in the proposal or not | unbiased for every M, M_b (section 4); its logarithm, posterior means and ratios consistent only |
| memory as prior with an archive built by the run itself | each step properly weighted GIVEN the archive; no unbiasedness claim for the stream's evidence (section 10); an archive frozen beforehand by an independent run would restore the argument |
| noise scale from the batch (family D, the project's rule) | L_t is then no likelihood of a fixed model: pseudo-evidence, the same function for every arm |
| posterior means, intervals | consistent; Monte Carlo error only |
| jump proposal: ladder, move scales, DE population, optimiser, number and shape of mixture components | adaptive without restriction: they define q_t, which is frozen before the weighted draws; they change variance, never the target |
| raw tempered-SMC evidence (not used) | unbiased only with ladder and kernels fixed beforehand; with adaptation consistent, O(1/M_b) bias |
| veto ratio rho_n | ratio of two unbiased estimates with shared components: consistent; bias O(1/M) of a ratio; a kernel density for H is a (slightly) different prior |
| stored clouds (two-filter) | consistent; the forward predictive density is a particle mixture |
| merging components, systematic resampling, stratified allocations | exact (they keep (A)) |
| float32 simulator, min-SSE search for the noise scale | as in the existing code, outside this design |

## 9. Checks that tell model from sampling

- Exact filter of the stated model: tensor grid for d <= 3 (trapezoid masses, separable kernel; 301 against 601 points per axis in 2-D agree
  to 1e-10); for any d the factorised family (each observation informs one coordinate), where the joint-jump filter is exactly a mixture
  over the time of the last jump of products of one-dimensional grid laws. The two references agree to 1e-8 where both exist.
- Sampling error = distance to the exact filter of the SAME model (posterior mean, log evidence).
- Model error = exact filter of model A against exact filter of model B on the same stream, scored against the truth.
- Reading the distance. It has three sources, and they are told apart by what moves it (v524_development.md E8, discrepant family, three
  parameters): the reference grid (97 against 161 points per axis: 0.003, 0.002 near the box edges), the jump proposal (twice the cells,
  four times the points, another mixture family: no change; jump evidence -0.002 +- 0.03 nats) and the number of stay particles
  (0.077, 0.047-0.050, 0.029, 0.018 at 1,024, 4,096, 16,384, 65,536, i.e. proportional to M^(-1/2)). Where the likelihood is weak
  (few rows, or a noise scale inflated by discrepancy) the stay part's Monte Carlo error is the whole distance; where it is sharp the
  distance in the first batches after a change does not fall with the stay particles and is the young-regime effect of 5b. A filter is
  "its model's filter" when the distance falls as it should with the particles, not when it is small at one size.

## 10. Stored regimes in the jump part: proposal or prior (added after the independent review, 2026-12-24)

One parameter separates the two uses. Let M_t = sum_c omega_c (S_c moved once by K) be the law of the stored clouds S_c (everything in it is
known before batch t), and let the MODEL's jump law be
    J_t = (1 - m) U + m M_t,        T_t(theta, theta') = (1 - h) K(theta, theta') + h J_t(theta').

(a) Memory as PROPOSAL, m = 0. The model is the flat one. The stored clouds only enter the frozen proposal of section 3:
    q_t = (1 - eps - a) sum_m omega_m k_m + a sum_c omega_c kappa_c + eps U,    v_j = U L_t / (M_b q_t),
    kappa_c any density on the cloud (kernel components on its atoms; for the profile mixture the cloud's mean as one more centre).
    The weight divides by the density of the memory part, so nothing of sections 3-4 changes: same target, same evidence, same posterior
    as without memory. What it can gain is bounded by the sampling error of the no-memory filter; with a jump sample that already finds
    the modes this is nothing (measured: v524_development.md, E7). A draw from the memory WITHOUT that division is not this case.

(b) Memory as PRIOR, m > 0. Old regimes get the prior mass h m per batch (0.01 with m = 1/2). The jump term becomes
    h Z_{t-1} [ (1 - m) B_t beta_t + m sum_c omega_c (S_c K) L_t ],
    its first part the batch's jump sample with mass h (1 - m) B^_t, its second part drawn from the prior itself: atoms of S_c, moved
    once by K, weighted by L_t (mass h m omega_c mean L_t). GIVEN the archive this step is properly weighted for T_t. No likelihood is
    used twice: a cloud is the posterior BEFORE the batch that raised the alarm and serves from the next batch on, as an alternative
    to continuing, not on top of it.
    What cannot be claimed (consultation 51, and it is right): the archive is built from the run's own particles (which batch stores,
    which cloud is merged or replaced), so T_t is a function of the run and the induction of section 4, which needs a fixed
    transition, does not give an unbiased evidence of any fixed model for the stream. The honest name is a history-dependent
    recurrent-regime prior: an empirical transition driven by the observations, which can reinforce an earlier mistake (a cloud stored
    on a false alarm is offered again), not Bayesian inference about persistent regime identities. An archive frozen beforehand by an
    independent run would restore the fixed-transition argument; that variant is in stage 2 of the specification.
    The posterior mass of "regime c has returned" against "a new regime" is omega_c m int (S_c K) L_t against (1 - m) B_t: the same
    evidence comparison as the veto's ratio of section 6, but mixed instead of cut at 1/3, at every batch instead of at a given boundary,
    and over all stored regimes instead of the retrieved ones.
    The existing recall is the special case: h = 1 at an announced boundary, m = 1 - W = 0.75, omega from the retrieval (eps), and
    the veto's threshold in place of the mixture. The independent review's "memory" arms (a7_pf.py, lines 120-145) are case (b) with
    m = 1/2, omega_c equal, S_c = the posterior before the batch in which the jump part took more than half of the mass, clouds within
    0.15 of a new one replaced, at most 24: the weights there are (component mass) / (share of draws) for the uniform and the memory part
    separately and never divide by the memory's density. Its gain at a return is therefore the gain of a recurrent-regime PRIOR
    (borrowing), not of a proposal; its constants m, omega, the storing rule, the merge distance and what is stored take the place of
    eps, W and the veto, they do not remove them.

What each can claim. (a): the filter of the flat model computed better or cheaper; judged by its distance to the exact flat filter. (b): a
different model that knows regimes recur; judged against the truth, at returns (gain), at first visits and near-returns (harm: a stored
cloud close to but not at the new theta takes the mass, and the small motion q then pulls it over only slowly), and without recurrence.
References for (b), neither of them a bound: oracle restart (change points given, flat prior; with weak batches the exact filter WITHOUT
change points is at least as good as the exact restart, v524_development.md E7) and oracle regime identity (change points and the
regime's name given; with the same 256 atoms as the memory, so that it differs in what it is told and not in its cloud; at a
near-return the mixing memory is the better of the two).
