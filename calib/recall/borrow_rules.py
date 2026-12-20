"""v4.5 "when to borrow": the arithmetic of the borrow rules that does not depend on the screen (workdoc section
"v4.5 borrow rules (screen)"; docs/notes/recall_versions.md "v4.5").

Pure functions, arrays in / arrays out, no random numbers and no state; shared by the 1-D fast theta screen
(calib/recall/quick_theta_screen.py --borrow) and the dimension screen.  Checks: python -m calib.recall.test_borrow_rules.

Rules (parse_rule; every constant fixed in advance, no tuning):
  original          the present method (the grid rule D_n(a)^2 <= eps^2, softmax weights, the distance prior).
  strict:E          the same rule with eps = E.
  accum:K           no borrowing for n < K (the source does not fire: local); from n = K on the present rule.
  mix:U:A           trust weight lambda between the recalled filter (rec) and the local one (loc), both from tau with
                    common random numbers; lambda_0 = LAM0 where rec fires (else lambda = 0: local).  After batch s
                    (its predictive values u computed before the filters assimilate it):
                        lambda <- lambda u_rec / (lambda u_rec + (1 - lambda) u_loc)          (lambda_update)
                        lambda <- (1 - A) lambda + A * SHARE_TARGET                           (fixed share, A in [0, 1))
                    U = log:    u = sum_i w_i exp(ll_i), ll_i = the filter's own (tempered) log likelihood of the whole
                                batch at particle i, (w_i) the filter's weights before the batch          (log_value)
                        logpt:  the same to the power 1 / N_s                                            (per_point)
                        sq:     u = exp(-e / (2 s_s^2)), e = mean squared error of the filter's predictive mean on the
                                batch                                                                  (sq_log_value)
                    estimate = (1 - lambda) mean_loc + lambda mean_rec                               (mix_estimate)
  pred[:nodelta]    matching by predictive density: S_n(a) = -(1 / sum_r N_r) sum_{r < n} log p_r(a) (pred_score),
                    log p_r(a) = log sum_i w_i prod_x N(y_x; mu_i(x) + d_a(x), s2 + v_a(x)) (pred_logp,
                    pred_logp_quad); retained:
                    S_n(a) < S_n(0), the PRED_MAX smallest, weights proportional to exp(-PRED_BETA (S_n(a) - min S))
                    (pred_select).  nodelta: d = 0, v = 0.
  pred+mix          pred for which history, then mix:logpt:0.1 for how much.
  pred-chi:L        pred's score S_n(a) for the ranking and the weights, the acceptance S_n(a) < S_n(0) replaced by an
                    absolute adequacy test fixed in advance: with z_ri(a) = sum_x (y_x - mu_i(x) - d_a(x))^2 /
                    (s2 + v_a(x)) (aligned batch r, component i of a's predictive mixture) and the posterior
                    responsibilities rho_ri = w_i N(y; mu_i + d_a, s2 + v_a) / p_r(a) of the components given the batch,
                        Q_r(a) = sum_i rho_ri z_ri(a)                                                 (pred_chi_quad)
                        z2_n(a) = sum_{r < n} Q_r(a) / N_tot,  N_tot = sum_{r < n} N_r;
                    accept a iff N_tot z2_n(a) <= the L quantile of chi-square with N_tot degrees of freedom
                    (pred_chi_accept); the PRED_MAX smallest S among the accepted, weights as pred (pred_select_ok).
                    Why responsibilities: under a's own model (component I ~ w, y | I Gaussian with the diagonal
                    variance of the density) z_rI ~ chi2(N_r) given I; a component drawn from rho has the joint law
                    of (I, y), so z at that draw is exactly chi2(N_r) and the sum over r exactly chi2(N_tot) (batches
                    independent under the product density); Q_r is its conditional mean given y (mean N_r, less
                    dispersed: the test keeps at least about L of a's own data; a point-mass theta law: exactly
                    chi2).  The prior-weighted mean sum_i w_i z_ri adds the theta spread again (mean > N_r), the
                    residual of the mixture mean over the total variance has mean N_r but is over-dispersed (the
                    points of a batch share theta): both reject a's own data more often than 1 - L.
  pred-chi:L:sig    pred-chi with the noise variance sigma_fit^2 of the mean-curve fit (the noise under which d_a and
                    v_a are derived) in place of the fuser's s2, in the density (hence S_n, its reference and the
                    weights) and in z and rho alike: one predictive model.  Chosen after the acceptance shares of one
                    validation stream (not blind; workdoc).  parse_rule: sig = True (pred-chi:L: sig = False).
  ugate:L           accept a iff Pr(D_n(a) <= eps | data) >= L, the probability = the share of UGATE_DRAWS joint
                    posterior draws of the two mean curves with D^2 <= eps^2 (accept_prob); weights as now among the
                    accepted.

v5.2 "negative transfer" (opt-in; specification docs/notes/v52_spec.md; is_v52 is True for exactly these kinds).
rec = the filter from the original retained set, loc = the filter from the flat prior U, both from tau with the query's
common random numbers; w_flat = the method's flat weight (0.02); a candidate is an entrance of a closed segment:
  flat              never borrows (= loc).
  pooled            every candidate, equal weights, flat weight w_flat (= the source all-always).
  last              the smoothed law of the last batch of the previous segment (batch tau - 1), weight 1 - w_flat;
                    always fires.
  wflat:W           the original retained set with flat weight W in the prior instead of w_flat, 0 <= W <= 1 (no match:
                    local).  wflat:<w_flat> = original number for number, wflat:1 = flat.
  pmix:C            projected adaptive mixture (C > 0): at batch s, before the filters assimilate it, theta_j = the
                    weighted mean of filter j's particles (j = rec, loc),
                        L_j = (1 / N_s) sum_x (y_x - y_sim(x, theta_j))^2                 (no discrepancy)
                        log u_j = -C alpha_s N_s L_j / (2 s_s^2)                          (proj_log_value)
                    alpha_s = the batch's coverage weight, applied exactly once (the tempered likelihood alpha_s log L_s
                    is not used here); alpha_s = 0: both log utilities 0.  lambda_0 = LAM0 where rec fires (else 0), no
                    share; the log odds are accumulated directly,
                        logit lambda_s = logit lambda_0 + sum_{r <= s} (log u_rec,r - log u_loc,r)   (logit_path)
                    and turned into lambda only for the estimate (mix_estimate) and the report: a lambda that rounds to
                    0 or 1 is not absorbing (lambda_update's is: a v5.2 run uses logit_path for mix:U:0 as well).
  sgate:K           soft gate with the local prior as a candidate (K >= 1; sgate:all: every candidate): over the K
  sgate:all         candidates of smallest D_n^2 before the threshold (ties: the earlier), K' = their number,
                        S = (1 / K') sum_a exp(-beta D_n(a)^2),   lambda = S / (S + exp(-beta eps^2)),
                        omega_a proportional to exp(-beta n D_n(a)^2),   prior = lambda sum_a omega_a s_a + (1 - lambda) U
                    (sgate_weights): the flat weight is 1 - lambda; always fires.  S <= 1, so lambda <= 1 / (1 +
                    exp(-beta eps^2)) (0.5505 at beta = 1, eps = 0.45).
  oracle-switch     ORACLE: per query the one of loc and original with the smaller true error (the bound of any rule
                    that only chooses between the two).
  oracle-cand       ORACLE: the candidate with the smallest mean_r (theta*_{tau + r} - theta*_{a + r})^2, weight
                    1 - w_flat (a truth-informed candidate, no guaranteed error bound).
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy.special import expit, logit, logsumexp

LAM0 = 0.5               # mix: lambda after the prior, where rec fires
SHARE_TARGET = 0.5       # mix: the fixed-share target
PRED_BETA = 20.0         # pred: weight exponent per point of S
PRED_MAX = 32            # pred: at most this many retained candidates (the method's max_ent)
UGATE_DRAWS = 200        # ugate: joint posterior draws per mean curve
MIX_UTILS = ("log", "logpt", "sq")
PRED_MIX = ("logpt", 0.1)            # pred+mix: the mix part
# the rules of the v4.5 screen (the specification's list, in its order)
RULES_V45 = ("original", "strict:0.30", "strict:0.20", "accum:3", "mix:log:0", "mix:log:0.1", "mix:logpt:0.1",
             "mix:sq:0", "mix:sq:0.1", "pred", "pred:nodelta", "pred+mix", "pred-chi:0.9", "pred-chi:0.9:sig",
             "ugate:0.9")
# v5.2 (opt-in): the kinds of the negative-transfer screen and its rule list ("v52" in parse_rules; spec order)
KINDS_V52 = ("flat", "pooled", "last", "wflat", "pmix", "sgate", "oracle-switch", "oracle-cand")
ORACLES_V52 = ("oracle-switch", "oracle-cand")      # read the truth: diagnostics, not methods
RULES_V52 = ("original", "flat", "pooled", "last", "wflat:0", "wflat:0.02", "wflat:0.1", "wflat:0.25", "wflat:0.5",
             "wflat:0.51", "wflat:0.75", "wflat:1", "mix:log:0", "mix:log:0.1", "mix:logpt:0.1", "pmix:0.25", "pmix:1",
             "pmix:4", "sgate:8", "sgate:all", "oracle-switch", "oracle-cand")


# ------------------------------------------------------------------------------------------------------------- rules
def parse_rule(s: str) -> dict:
    """Rule string -> dict(label, kind, ...): kind original | strict (eps) | accum (K) | mix (util, share) | pred
    (delta: bool, mix: None or (util, share)) | pred-chi (level, sig: bool = the fit's noise variance in place of
    the fuser's s2, delta True, mix None) | ugate (level); v5.2: flat | pooled | last | wflat (W) | pmix (C) | sgate
    (K: int, None = every candidate) | oracle-switch | oracle-cand (both with oracle: True).  Raises ValueError on
    anything else."""
    lab = str(s).strip()
    p = lab.split(":")
    try:
        if p == ["original"]:
            return dict(label=lab, kind="original")
        if p[0] == "strict" and len(p) == 2:
            e = float(p[1])
            if not (math.isfinite(e) and e > 0.0):
                raise ValueError
            return dict(label=lab, kind="strict", eps=e)
        if p[0] == "accum" and len(p) == 2:
            k = int(p[1])
            if k < 1 or str(k) != p[1]:
                raise ValueError
            return dict(label=lab, kind="accum", K=k)
        if p[0] == "mix" and len(p) == 3:
            a = float(p[2])
            if p[1] not in MIX_UTILS or not 0.0 <= a < 1.0:
                raise ValueError
            return dict(label=lab, kind="mix", util=p[1], share=a)
        if p == ["pred"] or p == ["pred", "nodelta"]:
            return dict(label=lab, kind="pred", delta=len(p) == 1, mix=None)
        if p == ["pred+mix"]:
            return dict(label=lab, kind="pred", delta=True, mix=PRED_MIX)
        if p[0] == "pred-chi" and (len(p) == 2 or (len(p) == 3 and p[2] == "sig")):
            lv = float(p[1])
            if not 0.0 < lv < 1.0:
                raise ValueError
            return dict(label=lab, kind="pred-chi", level=lv, sig=len(p) == 3, delta=True, mix=None)
        if p[0] == "ugate" and len(p) == 2:
            lv = float(p[1])
            if not 0.0 < lv <= 1.0:
                raise ValueError
            return dict(label=lab, kind="ugate", level=lv)
        if len(p) == 1 and p[0] in ("flat", "pooled", "last"):           # v5.2 from here on
            return dict(label=lab, kind=p[0])
        if len(p) == 1 and p[0] in ORACLES_V52:
            return dict(label=lab, kind=p[0], oracle=True)
        if p[0] == "wflat" and len(p) == 2:
            wf = float(p[1])
            if not 0.0 <= wf <= 1.0:
                raise ValueError
            return dict(label=lab, kind="wflat", W=wf)
        if p[0] == "pmix" and len(p) == 2:
            cc = float(p[1])
            if not (math.isfinite(cc) and cc > 0.0):
                raise ValueError
            return dict(label=lab, kind="pmix", C=cc)
        if p[0] == "sgate" and len(p) == 2:
            if p[1] == "all":
                return dict(label=lab, kind="sgate", K=None)
            k = int(p[1])
            if k < 1 or str(k) != p[1]:
                raise ValueError
            return dict(label=lab, kind="sgate", K=k)
    except ValueError:
        pass
    raise ValueError(f"borrow rule {lab!r}: one of original, strict:E (E > 0), accum:K (K >= 1), mix:U:A (U in "
                     f"{', '.join(MIX_UTILS)}, 0 <= A < 1), pred, pred:nodelta, pred+mix, pred-chi:L[:sig] (0 < L < 1), "
                     f"ugate:L (0 < L <= 1), flat, pooled, last, wflat:W (0 <= W <= 1), pmix:C (C > 0), sgate:K (K >= 1), "
                     f"sgate:all, oracle-switch, oracle-cand")


def is_v52(rl: dict) -> bool:
    """True for a v5.2 rule (a parse_rule dict of one of KINDS_V52); False for every earlier one (original and mix too)."""
    return rl["kind"] in KINDS_V52


def parse_rules(items: Sequence[str]) -> List[dict]:
    """The rules of a run: "original" first (the reference, added when absent), each rule once (by label); the item
    "v52" stands for RULES_V52."""
    out: Dict[str, dict] = {"original": parse_rule("original")}
    for s in items:
        for x in [z for y in str(s).split(",") for z in (RULES_V52 if y.strip() == "v52" else (y,))]:
            if x.strip():
                r = parse_rule(x)
                if r["label"] in out and r["label"] != "original":
                    raise ValueError(f"borrow rule {r['label']!r} twice")
                out[r["label"]] = r
    return list(out.values())


# ------------------------------------------------------------------------------------------------------------- mix
def log_value(ll: np.ndarray, w=None) -> float:
    """log u = log sum_i w_i exp(ll_i): the predictive value of a batch under particles (theta_i, w_i) with the log
    likelihood values ll_i of the whole batch (w None: equal weights 1 / len(ll))."""
    ll = np.asarray(ll, float)
    if w is None:
        return float(logsumexp(ll) - math.log(len(ll)))
    with np.errstate(divide="ignore"):
        return float(logsumexp(ll + np.log(np.asarray(w, float))))


def per_point(log_u, N) -> np.ndarray:
    """logpt: log u / N_s (u to the power 1 / N_s); array in, array out."""
    return np.asarray(log_u, float) / np.asarray(N, float)


def sq_log_value(e, s2) -> np.ndarray:
    """sq: log u = -e / (2 s_s^2), e = mean squared error of the filter's predictive mean on the batch."""
    return -np.asarray(e, float) / (2.0 * np.asarray(s2, float))


def lambda_update(lam: float, lu_rec: float, lu_loc: float) -> float:
    """lambda u_rec / (lambda u_rec + (1 - lambda) u_loc) in logs; lambda = 0 or 1 stays; both u = 0: unchanged."""
    if lam <= 0.0 or lam >= 1.0:
        return float(lam)
    a = math.log(lam) + float(lu_rec)
    b = math.log1p(-lam) + float(lu_loc)
    m = max(a, b)
    if m == -math.inf:
        return float(lam)
    if a == math.inf or b == math.inf:
        raise ValueError("lambda_update: infinite predictive value")
    return float(math.exp(a - (m + math.log(math.exp(a - m) + math.exp(b - m)))))


def lambda_path(lu_rec: Sequence[float], lu_loc: Sequence[float], lam0: float = LAM0, share: float = 0.0,
                target: float = SHARE_TARGET) -> np.ndarray:
    """lambda after each batch s = 1..S: lambda_s = (1 - A) U(lambda_{s-1}) + A target, U = lambda_update with the log
    predictive values (lu_rec[s], lu_loc[s]); lambda_0 = lam0.  Returns the S values (lam0 = 0: zeros, rec unused)."""
    lr, lo = np.asarray(lu_rec, float), np.asarray(lu_loc, float)
    if lr.shape != lo.shape or lr.ndim != 1:
        raise ValueError("lambda_path: two 1-D arrays of the same length")
    out = np.empty(len(lr))
    lam = float(lam0)
    for s in range(len(lr)):
        if lam0 > 0.0:
            lam = (1.0 - share) * lambda_update(lam, lr[s], lo[s]) + share * target
        out[s] = lam
    return out


def mix_estimate(mean_loc, mean_rec, lam) -> np.ndarray:
    """(1 - lambda) mean_loc + lambda mean_rec."""
    lam = np.asarray(lam, float)
    return (1.0 - lam) * np.asarray(mean_loc, float) + lam * np.asarray(mean_rec, float)


# ------------------------------------------------------------------------------------------------------------- v5.2
def proj_log_value(L, N, s2, alpha, C: float) -> np.ndarray:
    """pmix: log u = -C alpha N L / (2 s2), L = the mean squared error of a filter's projected prediction
    y_sim(x, E theta) on the batch's N points, s2 = the fuser's likelihood scale of the batch, alpha = its coverage weight
    (applied here, once); alpha = 0 gives 0 whatever the rest (a gated batch has no s2: pass nan).  Elementwise over
    arrays; scalars give a scalar."""
    L, N, s2, alpha = np.broadcast_arrays(*(np.asarray(v, float) for v in (L, N, s2, alpha)))
    on = alpha != 0.0
    if not (math.isfinite(float(C)) and float(C) > 0.0):
        raise ValueError("proj_log_value: C > 0")
    if not (np.all(alpha[on] > 0.0) and np.all(s2[on] > 0.0)):      # also refuses nan
        raise ValueError("proj_log_value: alpha >= 0, and s2 > 0 where alpha > 0")
    out = np.zeros(L.shape)
    out[on] = -float(C) * alpha[on] * N[on] * L[on] / (2.0 * s2[on])
    return out[()]


def logit_path(lu_rec: Sequence[float], lu_loc: Sequence[float], lam0: float = LAM0) -> Tuple[np.ndarray, np.ndarray]:
    """(lambda, log odds) after each batch s = 1..S from accumulated log odds: logit lambda_s = logit lambda_0 +
    sum_{r <= s} (lu_rec[r] - lu_loc[r]), lambda_s = expit of it.  The values of a longer path start with those of a
    shorter one (sequential sums): a path may be continued.  Both log values -inf: no information (difference 0); one
    of them, or lambda_0 = 0 or 1: infinite log odds from there on (lambda_0 = 0: zeros, rec unused)."""
    lr, lo = np.asarray(lu_rec, float), np.asarray(lu_loc, float)
    if lr.shape != lo.shape or lr.ndim != 1:
        raise ValueError("logit_path: two 1-D arrays of the same length")
    if not 0.0 <= float(lam0) <= 1.0:
        raise ValueError("logit_path: 0 <= lambda_0 <= 1")
    if np.any(np.isnan(lr) | np.isnan(lo) | (lr == np.inf) | (lo == np.inf)):
        raise ValueError("logit_path: log predictive values must be finite or -inf")
    cur, out = float(logit(float(lam0))), np.empty(len(lr))
    for s in range(len(lr)):
        if math.isfinite(cur) and not (lr[s] == -np.inf and lo[s] == -np.inf):
            cur += float(lr[s]) - float(lo[s])
        out[s] = cur
    return expit(out), out


def sgate_weights(D2: np.ndarray, n: int, K, beta: float, eps: float) -> Tuple[np.ndarray, np.ndarray, float]:
    """sgate: (positions, omega, lambda) from the window distances D2 [number of candidates] = D_n(a)^2 of every
    candidate (no threshold applied).  positions = the K smallest D2 in increasing order (ties: the earlier position; K
    None or above the number of candidates: all), omega = exp(-beta n D2) normalised over them, lambda = S / (S +
    exp(-beta eps^2)) with S = mean exp(-beta D2) over them: the prior is lambda sum_a omega_a s_a + (1 - lambda) U.
    No candidate: empty arrays and lambda 0."""
    D2 = np.asarray(D2, float)
    if D2.ndim != 1 or not np.all(np.isfinite(D2)):
        raise ValueError("sgate_weights: a 1-D array of finite squared distances")
    if K is not None and int(K) < 1:
        raise ValueError("sgate_weights: K >= 1 or None")
    if D2.size == 0:
        return np.zeros(0, int), np.zeros(0), 0.0
    pos = np.argsort(D2, kind="stable")[:None if K is None else int(K)]
    d = D2[pos]
    om = np.exp(-float(beta) * n * (d - d[0]))
    log_S = float(logsumexp(-float(beta) * d)) - math.log(len(d))
    return pos, om / om.sum(), float(expit(log_S + float(beta) * float(eps) ** 2))


# ------------------------------------------------------------------------------------------------------------- pred
def pred_logp(R: np.ndarray, var: np.ndarray, w: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """log p = log sum_i w_i prod_x N(R_ix; 0, var_x) for every candidate, and its log-variance term.
    R [K, P, N] residuals y_x - mu_i(x) - d(x) (mu_i = the simulator at particle i), var [K, N] (s2 + v(x), > 0),
    w [K, P] particle weights (summing to 1 per candidate).  Returns (logp [K], lv [K]) with
    lv = -0.5 sum_x log(2 pi var_x) (the log-variance term; logp - lv = the fit term
    log sum_i w_i exp(-0.5 sum_x R_ix^2 / var_x))."""
    R = np.asarray(R, float)
    var = np.asarray(var, float)
    if np.any(var <= 0.0):
        raise ValueError("pred_logp: variances must be > 0")
    return pred_logp_quad((R * R / var[:, None, :]).sum(-1), var, w)


def pred_logp_quad(qf: np.ndarray, var: np.ndarray, w: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """pred_logp from the quadratic forms qf [K, P] = sum_x R_ix^2 / var_x (computed by the caller, e.g. expanded as
    sum E^2 / var - 2 sum E d / var + sum d^2 / var): log p = log sum_i w_i exp(-qf_i / 2) + lv,
    lv = -0.5 sum_x log(2 pi var_x); var [K, N] (> 0), w [K, P].  Returns (logp [K], lv [K])."""
    var = np.asarray(var, float)
    w = np.asarray(w, float)
    if np.any(var <= 0.0):
        raise ValueError("pred_logp: variances must be > 0")
    lv = -0.5 * np.log(2.0 * math.pi * var).sum(-1)
    with np.errstate(divide="ignore"):
        fit = logsumexp(-0.5 * np.asarray(qf, float) + np.log(w), axis=-1)
    return fit + lv, lv


def pred_score(logp_r: np.ndarray, N_r: Sequence[int]) -> np.ndarray:
    """S_n(a) = -(1 / sum_r N_r) sum_r log p_r(a); logp_r [K, n] (one column per aligned batch r < n), N_r [n]."""
    lp = np.asarray(logp_r, float)
    return -lp.sum(-1) / float(np.sum(N_r))


def pred_select(S: np.ndarray, S0: float, cap: int = PRED_MAX, beta: float = PRED_BETA) -> Tuple[np.ndarray, np.ndarray]:
    """Retained candidates and weights: S < S0, the cap smallest S (ties: the earlier position), weights
    exp(-beta (S - min S)) normalised.  Returns (positions in increasing S, weights); empty arrays without a match."""
    S = np.asarray(S, float)
    return pred_select_ok(S, S < float(S0), cap, beta)


def pred_select_ok(S: np.ndarray, ok: np.ndarray, cap: int = PRED_MAX,
                   beta: float = PRED_BETA) -> Tuple[np.ndarray, np.ndarray]:
    """pred_select with the acceptance given (ok bool [K], e.g. pred_chi_accept): among the accepted the cap smallest S
    (ties: the earlier position), weights exp(-beta (S - min S)) normalised (min over the retained).  Returns
    (positions in increasing S, weights); empty arrays when none is accepted."""
    S = np.asarray(S, float)
    ok = np.flatnonzero(np.asarray(ok, bool))
    if ok.size == 0:
        return np.zeros(0, int), np.zeros(0)
    pos = ok[np.argsort(S[ok], kind="stable")][:int(cap)]
    w = np.exp(-float(beta) * (S[pos] - S[pos].min()))
    return pos, w / w.sum()


def pred_chi_quad(qf: np.ndarray, w: np.ndarray) -> np.ndarray:
    """pred-chi, one aligned batch: Q(a) = sum_i rho_i qf_i with the posterior responsibilities
    rho_i = w_i exp(-qf_i / 2) / sum_j w_j exp(-qf_j / 2) of the components of a's predictive mixture given the batch
    (the variance of a component does not depend on i, so its normaliser cancels).  qf [K, P] = sum_x R_ix^2 / var_x
    (R = y - mu_i - d_a, var = s2 + v_a; the quadratic forms of pred_logp_quad), w [K, P] the mixture weights.
    Returns Q [K]."""
    qf = np.asarray(qf, float)
    with np.errstate(divide="ignore"):
        lr = np.log(np.asarray(w, float)) - 0.5 * qf
    lr = lr - logsumexp(lr, axis=-1, keepdims=True)
    return (np.exp(lr) * qf).sum(-1)


def pred_chi(R: np.ndarray, var: np.ndarray, w: np.ndarray) -> np.ndarray:
    """pred_chi_quad from the residuals: R [K, P, N] = y_x - mu_i(x) - d(x), var [K, N] (> 0), w [K, P] (the arguments
    of pred_logp).  Returns Q [K]."""
    R = np.asarray(R, float)
    var = np.asarray(var, float)
    if np.any(var <= 0.0):
        raise ValueError("pred_chi: variances must be > 0")
    return pred_chi_quad((R * R / var[:, None, :]).sum(-1), w)


def pred_chi_accept(Q_r: np.ndarray, N_r: Sequence[int], level: float) -> Tuple[np.ndarray, float, np.ndarray]:
    """pred-chi acceptance: Q_r [K, n] (pred_chi_quad of the aligned batches r < n, one column each), N_r [n] (points
    per batch).  z2_n(a) = sum_r Q_r(a) / N_tot, N_tot = sum_r N_r; accept a iff sum_r Q_r(a) (= N_tot z2_n(a)) <= thr,
    thr = the level quantile of chi-square with N_tot degrees of freedom.  Returns (z2 [K], thr, accepted bool [K])."""
    from scipy.stats import chi2
    if not 0.0 < float(level) < 1.0:
        raise ValueError("pred_chi_accept: 0 < level < 1")
    Qs = np.asarray(Q_r, float).sum(-1)
    nt = int(np.sum(N_r))
    thr = float(chi2.ppf(float(level), nt))
    return Qs / nt, thr, Qs <= thr


# ------------------------------------------------------------------------------------------------------------- ugate
def accept_prob(D2_draws: np.ndarray, eps: float) -> np.ndarray:
    """Pr(D <= eps | data) per candidate: the share of the draws (columns) with D^2 <= eps^2; D2_draws [K, J]."""
    return (np.asarray(D2_draws, float) <= float(eps) ** 2).mean(-1)


def ugate_accept(D2_draws: np.ndarray, eps: float, level: float) -> np.ndarray:
    """Accepted candidates (bool [K]): accept_prob >= level."""
    return accept_prob(D2_draws, eps) >= float(level)


# ------------------------------------------------------------------------------------------------------------- diagnostics
def spearman(a, b) -> float:
    """Spearman rank correlation (average ranks for ties); nan with fewer than 3 values or a constant input."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.size < 3 or np.all(a == a[0]) or np.all(b == b[0]):
        return float("nan")
    from scipy.stats import rankdata
    ra, rb = rankdata(a), rankdata(b)
    return float(np.corrcoef(ra, rb)[0, 1])
