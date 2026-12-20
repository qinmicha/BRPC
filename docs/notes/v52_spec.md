# v5.2 specification: negative transfer (theta screen)

Status: specification written 2026-12-20 before any v5.2 run. Source: Michael's plan of 2026-12-18 ("stop adding methods;
focus on negative transfer and credibility"). An earlier v5.2 draft on the Windows PC was never pushed; this one is
written from scratch on the Mac.

## Questions
1. Can borrowing keep the early revisit gain without hurting first visits / non-recurring streams (negative transfer)?
2. Does an adaptive trust weight beat the best FIXED flat weight? H1: conditional on the selected history law H,
   rec = 0.98 H + 0.02 U. With common transition kernels and identical (possibly tempered) likelihood potentials, unshared
   whole-batch log-score mixing (mix:log:0) is under exact filtering the same as wflat:W with W = 1 - 0.98 lambda_0; at
   lambda_0 = 0.5, W = 0.51. Finite-particle resampling adds an approximation error. The identity does not generally extend
   to fixed share or logpt.
3. Does the projected loss L track the theta error when batches are small / partial?

## New rules (parse_rule kinds; opt-in through --borrow; nothing changes without them)
rec = the existing retained set ("original"), U = U[0, 3] (dim screen: the box), loc = filter from U, both from tau, with
the query's common random numbers. Priors are sampled with prior_sample.
- `flat`: never borrows (= loc). Restarted BRPC. (The paper's "Original BRPC" = flat without coverage weighting: a separate
  job at --kappa 0, not a rule.)
- `pooled`: every candidate, equal weights, flat weight w_flat (= source all-always).
- `last`: the smoothed law of the last batch of the previous segment (batch tau - 1), weight 1 - w_flat, always fires.
- `wflat:W` (0 <= W <= 1): the original retained set with flat weight W in the prior instead of w_flat = 0.02 (no match:
  local). Grid W = 0, 0.02, 0.1, 0.25, 0.5, 0.51, 0.75, 1. wflat:0.02 = original number for number; wflat:1 = flat.
- `pmix:C` (C > 0), projected adaptive mixture: at batch s, before assimilation, theta_j = the weighted mean of learner j's
  predictive particles (j = rec, loc), L_j = (1/N_s) sum_x (y_x - y_sim(x, theta_j))^2 (no discrepancy),
  log u_j = -C alpha_s N_s L_j / (2 s_s^2) (alpha_s applied exactly once; alpha_s = 0: both log utilities 0), s_s^2 = the
  fuser's scale of the batch, lambda_0 = 0.5, no share. Log odds are accumulated directly (logit lambda_s = logit lambda_0 +
  sum (log u_rec - log u_loc)) and turned into lambda only for reporting and the estimate: no absorbing rounded endpoints.
  Estimate (1 - lambda) loc + lambda rec. C = 0.25, 1, 4. Where rec does not fire lambda = 0.
- `sgate:K` (K >= 1) and `sgate:all`, soft gate with local as a candidate: over the K candidates of smallest D_n^2 BEFORE the
  threshold (all: every candidate), S = mean exp(-beta D^2), lambda = S / (S + exp(-beta eps^2)), weights omega proportional
  to exp(-beta n D^2) within those K; prior = lambda sum omega_a s_a + (1 - lambda) U (so the flat weight is 1 - lambda).
  Always fires. beta = 1, eps = 0.45 unchanged: lambda <= 1 / (1 + exp(-0.2025)) = 0.5505 (known, reported, not tuned).
  K = 8 main, all secondary.
- `oracle-switch` (ORACLE): per query the one of loc / original with the smaller true error (bound for any choice of how much
  in {0, 1}).
- `oracle-cand` (ORACLE): the candidate with the smallest mean_r (theta*_{tau+r} - theta*_{a+r})^2, weight 1 - w_flat (truth-informed
  candidate benchmark, no guaranteed error bound).

Reused: original (= "matched"), mix:log:0, mix:log:0.1, mix:logpt:0.1. Dropped in v5.2: pred*, ugate, strict, accum, sq.
RULES_V52 = original flat pooled last wflat:{0,0.02,0.1,0.25,0.5,0.51,0.75,1} mix:log:0 mix:log:0.1 mix:logpt:0.1 pmix:0.25 pmix:1
pmix:4 sgate:8 sgate:all oracle-switch oracle-cand.

## Horizon
n <= m = 6: retrieval refreshed at every batch (as now). New opt-in --borrow_full: n > m up to the segment end with retrieval,
omega and the sgate lambda frozen at n = m, the filters and the adaptive lambdas (mix, pmix) going on, random numbers of the
query n = m; needed for the overall theta MAE. 1-D only.

After m continue particles, weights, adaptive log odds and RNG state from m.

## Query population and caches
Every rule is evaluated on identical queries, non-firing queries included with their exact local estimate. Segments without
any eligible history (today skipped) are recorded too under the v5.2 rules, as no_hist = True with only the local estimate
(every rule = local, not fired, lam 0; pooled, last, sgate and the oracles as well), so that history-eligible results and
all-segment MAE are reported separately. `last` uses tau - 1 only if that segment is closed and has a smoothed law. Prior
cache keys must contain the flat weight and the actual history indices (today's memo keys do not).

## Record fields (per query and rule, next to the existing ones)
fired, est, err, hmass (prior history mass: 0 not fired, 1 - the flat weight
of the prior used otherwise, lambda for sgate; mix and pmix: the mixture's own,
lambda_0 (1 - w_flat) = 0.49), lam (posterior expert weight, mix / pmix only), and for the forecast of the next batch of the same segment fc_se = sum_x (y_x - y_sim(x, est))^2 and N_next (nan at
the segment end). This is a theta-only forecast (no discrepancy), not the full BRPC forecast.
pmix diagnostics (one per query, evaluation only): dL = L_rec - L_loc at batch t and de = |theta_rec - theta*_t| - |theta_loc - theta*_t|
of the same pre-assimilation estimates, and c_t (coverage) of the batch.

## Metrics (summary; seed = unit of inference)
Early = n <= 3. Delta = err(rule) - err(flat) of the same query.
- early revisit MAE, early first-visit MAE, overall MAE (all n, all visits), early forecast RMSE;
- NTR_d = mean 1{Delta > d} over all eligible queries, ties and non-firings included, d = 0 and 0.02 in the screen's theta
  units (PlantSim: minutes); mean max(Delta, 0); at rev / first / nosim;
- false recall = P(fired | nosim) on history-eligible queries (nosim: dtrue_all > 0.45); first-visit firing separately; prior
  history mass (`hmass`) and posterior expert weight (`lam`) separately, never pooled;
- pmix: Spearman(dL, de) and share of equal sign on fired queries only (ties counted apart), by full / partial batch.
Inference: pool phases within a seed; paired differences per seed first, then over seeds. Report the individual
differences, descriptive 95% t intervals and two-sided exact sign-flip p (3 seeds: smallest reachable 0.25). plant1 has fixed
data: descriptive only. Replay inference concerns random orders of the same observations. All fresh-seed conclusions are
screening evidence.

## Settings
1-D (cov-len:4, s2 floor, design H, 1024 particles): H (recurring), P (recurring, all batches partial), H_nr10, P_nr10,
H_nr18w, P_nr18w (non-recurring), H_stairs80, P_stairs80 (increasing drift). H and P also at --kappa 0 (flat = Original BRPC).
PlantSim: plant1-replay 4 rows (recurring), plant1 4 rows (non-recurring), plant1-replay and plant1 20 rows.
Validation seeds 1020-1022, fresh seeds 1030-1032.

## Choice and success (fixed before the runs)
Score = mean over the settings of MAE(rule) / MAE(flat), early history-eligible queries, all visits, the two data families
(1-D, PlantSim) with equal weight; oracles and the kappa 0 jobs excluded. On the validation seeds select one fixed W (wflat
grid) and one adaptive challenger (mix:log:0.1, mix:logpt:0.1, pmix:0.25, pmix:1, pmix:4, sgate:8; ties: this order). Freeze
both before evaluating the fresh seeds. Only the frozen challenger may claim success. On the fresh seeds it requires
(a) early first-visit MAE <= 1.02 x flat in each setting;
(b) in each recurring setting (H, P, replay 4 and 20 rows) MAE_flat - MAE_rule >= (2/3) max(0, MAE_flat - MAE_original) on
    early revisits;
(c) a strictly smaller score than the frozen W.
Each condition is reported separately, with the failing settings named.
The kappa 0 jobs (H and P) are excluded from (a), (b), (c) and the score; their own (a) and (b) are a descriptive table only
(added 2026-12-20, before any v5.2 result of the validation or fresh seeds was opened; development seeds had been seen (and one 12-segment, 64-particle smoke run of seed 1020)).

## Code interface (shared by both screens)
borrow_rules.parse_rule returns dict(label, kind, ...) with kind flat | pooled | last | wflat (W) | pmix (C) | sgate (K: int or
None for all) | oracle-switch | oracle-cand (oracle: True on both); RULES_V52 = the list above; is_v52(rule dict) -> bool.
proj_log_value(L, N, s2, alpha, C) -> log u. logit_path(lu_rec, lu_loc, lam0) -> (lambda per batch, log odds per batch), from
accumulated log odds. sgate_weights(D2, n, K, beta, eps) -> (positions in increasing D2, ties the earlier position; omega;
lambda). RULES_V45 and "--borrow all" of the dim screen stay as they are; "--borrow v52" expands to RULES_V52 in both screens.
A run without any v5.2 rule and without --borrow_full writes exactly what it wrote before (JSON byte-identical but for times).
