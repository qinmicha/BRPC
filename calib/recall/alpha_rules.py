"""Per-batch likelihood weights from the partial-projection bias (version "v4.3 screen"; opt-in, used only by the fast
screen, calib/recall/quick_theta_screen.py --kappa <rule>; workdoc section "v4.3 screen").

PF weighting.  A rule changes the weighting of the screen's particle fuser: the log likelihood of batch t is multiplied
by alpha_t, computed from discrepancy estimates.  The repository's guardrail keeps PF weighting discrepancy-free unless
a change introduces and documents another design; this module is that documented design, and it is confined to the
fast screen (no learner, runner or full run uses it).

Model.  A batch on the input interval I (inputs x_1..x_n), y = y_sim(x, theta*) + delta(x) + eps, eps ~ N(0, sigma^2)
(sigma = 0.2), theta* the full-interval L2 projection, so <g, delta>_[0,1] = 0 for g = d y_sim / d theta at theta*
(y_sim(x, theta) = sin(5 theta x) + 5 x, g(x; theta) = 5 x cos(5 theta x)).  The fuser (ParticleThetaFuser,
kappa="given") weights batch t by exp(-alpha_t SSE_t(theta) / (2 s_t^2)) with its batch scale
s_t^2 = max(sigma_eps^2, min over its theta grid of SSE_t / n) (batch_s2; sigma_eps = 0.2, a setting of the fuser), not
with the noise variance.  Linearised, the batch's least-squares estimate is theta* + b_I + e with the partial-projection
bias b_I = sum_i g_i delta_i / G_I, e ~ N(0, sigma^2 / G_I), G_I = sum_i g(x_i)^2, and the tempered likelihood is a
normal one of precision lambda = alpha G_I / s_t^2.

The optimal weight.  With a prior N(theta* + e0, 1 / P0) whose error e0 has variance 1 / P0 (a calibrated prior) and is
independent of e, the posterior mean has the error (P0 e0 + lambda (b_I + e)) / (P0 + lambda) and the mean squared error
(P0 + lambda^2 (b_I^2 + sigma^2 / G_I)) / (P0 + lambda)^2, smallest at lambda = G_I / (sigma^2 + G_I b_I^2) for every
P0:
    alpha* = min(1, s_t^2 / (sigma^2 + G_I b_I^2))        (the fuser's weights do not exceed 1),
and with a random bias of second moment tau_I^2 (independent of e and e0) tau_I^2 in place of b_I^2 (alpha_opt).  The
rules alpha = 1 / (1 + J_I tau_I^2) (alpha_formula) use J_I = G_I / s_t^2, or G_I / 0.2^2 (bias oracles), or
G_I / sigma_eps^2 (the -s0 variants); this is alpha* only where s_t^2 = sigma^2.  Since s_t^2 >= sigma_eps^2 = sigma^2,
alpha* >= 1 / (1 + J_I tau_I^2) with J_I on s_t^2, and the true-bias optimum min(1, s_t^2 / (sigma^2 + G_I b_I^2)) is
s_t^2 / sigma^2 times alpha-bias-oracle's weight sigma^2 / (sigma^2 + G_I b_I^2) (capped at 1): the earlier oracles are
not the optimum for the fuser's likelihood, so the room they show (oracle minus kappa = 4) is not the room of the
derived optimum (alpha-opt-oracle).  The derivation assumes the linear model, a calibrated prior and s_t^2 fixed: the
screen's prior is the filtered law of earlier tempered batches and need not be calibrated (with prior error variance V0
the optimum is lambda = P0 V0 / (b_I^2 + sigma^2 / G_I)), and s_t^2 depends on the batch's responses.  It is a
one-batch optimum: with n batches of one bias (one regime and interval type; the filter adds their likelihoods) the
same algebra gives min(1, s_t^2 / (sigma^2 + n G_I b_I^2)) per batch; no rule uses n.

<u, v>_I is the mean of u v over the points of XQ (100 midpoints, 25 in each quarter of [0, 1]) inside I.  A batch whose
inputs reach all four quarters of [0, 1] has alpha = 1 under every rule (the online I is the union of the quarters its
inputs reach, the rule of the gate).

Rules (RULES; "oracle" = reads the truth: a diagnostic, never a method; flagged wherever its numbers appear):
  alpha-bias-oracle       ORACLE: b_I = |theta*_I - theta*| (multiregime.projection_bias: the exact, non-linearised
                          projection on the batch's interval [lo, hi], 401 points), J_I with the true theta* and the
                          true noise sd 0.2; batches on [0, 1]: 1.
  alpha-bias-oracle-lin   ORACLE: the same with the linearised b_I = <g, delta>_I / <g, g>_I - <g, delta> / <g, g>
                          (true delta = noiseless curve - y_sim(., theta*), g at theta*; the second term is the
                          full-interval part, 0 up to the theta grid).
  alpha-bias-oracle-lin-s2  ORACLE diagnostic: alpha-bias-oracle-lin with J_I = sum_i g(x_i; theta*)^2 / s_t^2, the
                          fuser's batch scale (the J of the online rules) instead of the true noise variance.
  alpha-opt-oracle        ORACLE: the derived optimum with the true bias: alpha = min(1, s_t^2 / (0.2^2 + G_I b_I^2)),
                          alpha-bias-oracle's exact b_I, G_I = sum_i g(x_i; theta*)^2, the fuser's s_t^2.
  alpha-pop               online: alpha_t = 1 / (1 + J_t tau_t^2), J_t = sum_i g(x_i; theta_cur)^2 / s_t^2 (theta_cur
                          the running theta estimate, below); tau_t^2 = the pair estimate (below) over the history of
                          b_I(a) = <g, d_a>_I / <g, g>_I, I = batch t's quarters, d_a the discrepancy estimate of
                          historical batch a re-projected so that <g, d_a>_[0,1] = 0, g at theta_cur.
  alpha-pop-raw           online control: as alpha-pop with the raw second moment mean_a b_I(a)^2 (the estimation noise
                          of the curves enters tau^2, so alpha < 1 also without any discrepancy).
  alpha-pop-exact         online variant: as alpha-pop (J_t, theta_cur, pair estimate) with the exact, non-linearised
                          bias of the historical curve: b_I(a) = theta_I(f_a) - theta_[0,1](f_a), f_a = y_sim(.,
                          theta_hat_a) + d_a on XQ (d_a before the re-projection; for a batch that reaches all four
                          quarters f_a is its mean curve), theta_I(f) = argmin over the grid THG (3001 points on [0, 3],
                          the oracle's) of the sum over the points of XQ in I of (f - y_sim(., theta))^2.  b does not
                          use theta_cur.  Chosen after a look at seed 1000 (post hoc; workdoc).
  alpha-match             online: stored alphas (history) as alpha-pop; at a query with a match of the grid rule, every
                          batch s of the window tau..t that misses a quarter gets tau^2 = the q-weighted mean over the
                          retained entrances a of b(h) b(h') (h = a + s - tau, the historical batch aligned with s;
                          h' its neighbour h + 1, else h - 1, in its closed segment); a query without a match: the
                          stored alphas.
  alpha-cum               online: stored alphas as alpha-pop; at every query one common alpha for the window's batches
                          that miss a quarter: the pooled bias b_U(a) = sum_s J_s b_s(a) / sum_s J_s (the bias of the
                          pooled weighted least-squares fit over those batches, the union U of their intervals),
                          tau_U^2 its pair estimate, alpha = 1 / (1 + J_U tau_U^2), J_U = sum_s J_s.
  alpha-pop-s0, alpha-match-s0, alpha-pop-exact-s0  online variants: alpha-pop / alpha-match / alpha-pop-exact with
                          J_I = sum_i g(x_i)^2 / sigma_eps^2, the fuser's noise floor (the tuned sigma_eps 0.2, a
                          setting of the fuser) instead of its batch scale s_t^2.
  alpha-pop-oracle-tau    ORACLE diagnostic: alpha-pop's formula and J with tau_I^2 = the true second moment of the
                          linearised b_I over every batch of the stream (its own g and delta), per interval type.
  alpha-pop-oracle-tau-exact  ORACLE diagnostic: the same with the exact b_I (theta_star_interval over the hull of
                          the interval type, 401 points).
  alpha-opt-oracle-tau    ORACLE diagnostic: alpha = min(1, s_t^2 / (sigma_eps^2 + G_t tau_I^2)), G_t = sum_i g(x_i;
                          theta_cur)^2, tau_I^2 alpha-pop-oracle-tau-exact's (per type, exact bias, the true second
                          moment over every batch of the stream).
  alpha-opt               online: alpha = min(1, s_t^2 / (sigma_eps^2 + G_t tau_t^2)) with alpha-pop's G_t (theta_cur),
                          s_t^2 and tau_t^2.
  alpha-opt-exact         online: alpha-opt with alpha-pop-exact's tau_t^2.
  alpha-pop-exact-rob, alpha-opt-exact-rob  online: alpha-pop-exact / alpha-opt-exact with
                          tau_t^2 = max(pair estimate, m2 - nu): m2 = mean over the rows of b_I(a)^2 (the raw second
                          moment of the exact biases), nu = mean over the rows of (b*_I(a) - b_I(a))^2, b*_I(a) the
                          exact bias of row a rebuilt from bootstrap curves (below): an estimate of the estimation
                          error in m2 that does not need two batches with the same bias.
  alpha-pop-exact-fine    online: alpha-pop-exact on XF (400 midpoints, 100 in each quarter) instead of XQ: the mean
                          curves evaluated exactly on XF from their states, the patching and the argmin on XF.
Fallback: a rule with a pair estimate needs an adjacent pair of historical rows (two neighbouring batches of one closed
segment, both with a discrepancy estimate), alpha-pop-raw one row; without it (the first segment, and later segments
until such a pair exists) the online rules fall back to alpha = (quarters / 4) ** 4 (kappa = 4).

Pair estimate.  tau^2 = the mean over the adjacent pairs (a, a + 1) of one closed segment of b_I(a) b_I(a + 1), clipped
at 0 in the formula (a negative mean gives alpha = 1; reported: the share of batches whose pair estimate is negative,
"clip").  It is a lag-one cross moment: for the true biases E[b(a) b(a + 1)] = (E b(a)^2 + E b(a + 1)^2) / 2 - E[(b(a) -
b(a + 1))^2] / 2, the second moment only where neighbouring batches have the same bias.  Within a segment theta* and
delta move with the phase, and the exact projection jumps between branches of the SSE: the true curves of batches 8 and
9 of design H, seed 1000, phase reset (theta* 2.190 and 2.194) have exact biases +0.357 and -2.194 on [0, 0.5] (the
projection jumps from 2.547 to the edge 0 of the grid), a negative product.  The parity patching makes the two curve
estimates of a pair come from disjoint batches, but both residuals use the smoothed theta of the same segment fuser, so
their errors need not be independent and the noise correction is approximate; the re-projection (linearised rules) gives
b_[0,1] = 0 to first order only and no second-order guarantee, and none for the exact rule.

Bootstrap curves (the -rob rules).  For every batch b: data y*_b = mu_b(x_b) + sigma_eps z_b (mu_b its mean curve at its
inputs, z_b standard normal from the generator (seed, stream number, T_BOOT, b)), its mean curve refitted with the
screen's mean-curve fit and evaluated on XQ; the rows b*(a) are built from these curves as the rows from the mean
curves (same theta_hat, same patch sources).  theta_hat is held fixed, so nu leaves out the noise of the smoothed theta.

Quadrature.  The 25 midpoints of a quarter are a quadrature of the interval projection; where two branches of the SSE
have nearly equal minima the argmin on them can differ from a fine grid's: the true curve of batch 31 of the
five-segment stream of seed 3 (K 5, phase reset) on [0.75, 1]: theta_I - theta* = +1.400 on XQ, -0.043 on 2000 points
and in theta_star_interval (test_alpha_rules_v43, regression case).  XF (alpha-pop-exact-fine) gives -0.043 there; a
finite grid can flip any near tie.

Discrepancy estimate of a historical batch a (available once its segment is closed): d_a = the residual
r_b = mu_b - y_sim(., theta_hat_b) patched quarter by quarter, mu_b the mean curve of batch b evaluated exactly on XQ
from its mean-curve state (the mean curve the search compares on its grid), theta_hat_b the smoothed posterior
mean of batch b (the screen's history fuser, so it depends on the rule's alphas); in each quarter of [0, 1] r_b of the
batch b of a's closed segment with the same parity of position in the segment as a, whose inputs reach that quarter and
which is nearest to a (ties: the mean of the two).  A batch whose inputs reach all four quarters uses its own residual
only; a batch is left out when some quarter is reached by no batch of its parity in its segment.  a and a + 1 have
estimates from disjoint batches.

Running theta estimate (g and J of the online rules): a bootstrap filter over the current segment, M particles from the
population prior (the all-always prior: every candidate entrance's smoothed law with equal weights, (1 - w_flat) of the
mass, w_flat U[0, 3]; U[0, 3] alone without history), the same tempered likelihoods as the fuser (its stored batches and
alphas), its own generator (seed, stream number, tau, T_ALPHA); theta_cur(t) = the filtered mean after batch t - 1 (the
prior mean for the first batch of a segment).

What a weight depends on (depends(); checked by test_alpha_rules_v43, isolation and causality).  Every engine rule
computes the stored alpha_t in add_segment before batch t enters the fuser, on the segment boundaries the screen runs on
(the stream's, for every kappa):
  x_t          the quarter mask and G_t;
  current      theta_cur(t): batches tau..t - 1 of the current segment (inputs, responses, stored alphas), the
               population prior (smoothed laws of the closed segments' entrances) and the generator;
  closed       the closed segments: mean curves (each a function of its batch's own data) and smoothed theta (a function
               of the closed segments' data and stored alphas); -rob: also the bootstrap draws of their batches;
  y_t          the batch's own responses, through s_t^2: every rule except the -s0 variants and alpha-bias-oracle(-lin);
  window       alpha-match / alpha-cum query alphas: at the query of batch t (window tau..t) the alpha of a window batch
               s < t also reads the window's later batches s + 1..t (alpha-match: the grid rule's retained set and
               weights at t; alpha-cum: the pooled J_U and b_U up to t): causal as of the query (nothing after t),
               retrospective for the earlier batches of the window; the stored alphas (history) do not change;
  truth_t      alpha-bias-oracle(-lin, -lin-s2), alpha-opt-oracle: theta*, phi, lam and the design interval [lo, hi] of
               batch t;
  truth_all    alpha-pop-oracle-tau(-exact), alpha-opt-oracle-tau: phi, theta* and lam of every batch of the stream
               (earlier and later).
No online rule reads theta*, phi, lam, the regime labels or list, the segment flags, the interval labels lo / hi or the
true curves.
"""
from __future__ import annotations

import copy
import math
from typing import Dict, List, Optional, Sequence

import numpy as np

from .driver import quarter_mask
from .multiregime import SIGMA, THG, projection_bias, theta_star_interval, truth
from .theta_fuse_pf import norm_w, systematic

XQ = (np.arange(100) + 0.5) / 100.0          # 25 midpoints in each quarter of [0, 1]
QX = np.minimum(np.floor(4.0 * XQ).astype(int), 3)
XF = (np.arange(400) + 0.5) / 400.0          # alpha-pop-exact-fine: 100 midpoints in each quarter
QF = np.minimum(np.floor(4.0 * XF).astype(int), 3)
T_ALPHA = 720                                 # generator tag of the running filter (the screen's tags are 711-716)
T_BOOT = 721                                  # generator tag of the bootstrap curves (-rob rules)
FULL = 15                                     # quarter mask of a batch that reaches all four quarters

# name -> oracle (reads the truth), kind (bias: precomputed per batch; pop / match / cum: the engine), tau^2 estimator,
# form (pop: 1 / (1 + J tau^2); opt: min(1, s_t^2 / (sigma_eps^2 + G tau^2))), scale, grid
RULES: Dict[str, dict] = {
    "alpha-bias-oracle": dict(oracle=True, kind="bias", est="exact"),
    "alpha-bias-oracle-lin": dict(oracle=True, kind="bias", est="lin"),
    "alpha-bias-oracle-lin-s2": dict(oracle=True, kind="bias", est="lin", scale="fuser"),
    "alpha-pop": dict(oracle=False, kind="pop", est="cross"),
    "alpha-pop-raw": dict(oracle=False, kind="pop", est="raw"),
    "alpha-pop-exact": dict(oracle=False, kind="pop", est="cross-exact"),
    "alpha-pop-exact-s0": dict(oracle=False, kind="pop", est="cross-exact", scale="sigma"),
    "alpha-match": dict(oracle=False, kind="match", est="cross"),
    "alpha-cum": dict(oracle=False, kind="cum", est="cross"),
    "alpha-pop-s0": dict(oracle=False, kind="pop", est="cross", scale="sigma"),
    "alpha-match-s0": dict(oracle=False, kind="match", est="cross", scale="sigma"),
    "alpha-pop-oracle-tau": dict(oracle=True, kind="pop", est="true-lin"),
    "alpha-pop-oracle-tau-exact": dict(oracle=True, kind="pop", est="true-exact"),
    # second round (new labels; the rules above are unchanged)
    "alpha-opt-oracle": dict(oracle=True, kind="bias", est="exact", form="opt"),
    "alpha-opt-oracle-tau": dict(oracle=True, kind="pop", est="true-exact", form="opt"),
    "alpha-opt": dict(oracle=False, kind="pop", est="cross", form="opt"),
    "alpha-opt-exact": dict(oracle=False, kind="pop", est="cross-exact", form="opt"),
    "alpha-opt-exact-rob": dict(oracle=False, kind="pop", est="rob-exact", form="opt"),
    "alpha-pop-exact-rob": dict(oracle=False, kind="pop", est="rob-exact"),
    "alpha-pop-exact-fine": dict(oracle=False, kind="pop", est="cross-exact", grid="fine"),
}
ONLINE = tuple(r for r, d in RULES.items() if not d["oracle"])
PAIR_EST = ("cross", "cross-exact", "rob-exact")      # the estimators with a pair estimate


def depends(rule: str) -> frozenset:
    """What the weights of a rule read (module text, "What a weight depends on")."""
    d = RULES[rule]
    if d["kind"] == "bias":
        out = {"x_t", "truth_t"}
        if d.get("scale") == "fuser" or d.get("form") == "opt":
            out.add("y_t")
        return frozenset(out)
    out = {"x_t", "current", "closed"}
    if d.get("scale") != "sigma":
        out.add("y_t")
    if d["kind"] in ("match", "cum"):
        out.add("window")
    if d["est"].startswith("true"):
        out.add("truth_all")
    return frozenset(out)


def ysim(x, th: float) -> np.ndarray:
    x = np.asarray(x, float)
    return np.sin(5.0 * float(th) * x) + 5.0 * x


def gsim(x, th: float) -> np.ndarray:
    """g(x; theta) = d y_sim / d theta = 5 x cos(5 theta x)."""
    x = np.asarray(x, float)
    return 5.0 * x * np.cos(5.0 * float(th) * x)


def alpha_formula(J: float, tau2: float) -> float:
    """alpha = 1 / (1 + J tau^2), tau^2 clipped at 0 (a negative estimate gives alpha = 1)."""
    return 1.0 / (1.0 + float(J) * max(float(tau2), 0.0))


def alpha_opt(G: float, s2: float, sig2: float, tau2: float) -> float:
    """The derived optimum alpha* = min(1, s_t^2 / (sigma^2 + G tau^2)) (module text, "The optimal weight"): G = sum_i
    g(x_i)^2, s2 the fuser's batch scale, sig2 the noise variance (sigma_eps^2 online), tau^2 clipped at 0."""
    return min(1.0, float(s2) / (float(sig2) + float(G) * max(float(tau2), 0.0)))


def mask_in(mask: int, qx: np.ndarray = QX) -> np.ndarray:
    """The points of XQ (qx = QF: of XF) in the quarters of the mask (bit q = quarter [q/4, (q+1)/4])."""
    return ((int(mask) >> qx) & 1) == 1


def mask_label(mask: int) -> str:
    """[lo,hi] for a contiguous set of quarters, else q<i>+q<j>..."""
    qs = [q for q in range(4) if (int(mask) >> q) & 1]
    if qs and qs == list(range(qs[0], qs[-1] + 1)):
        return f"[{qs[0] / 4:g},{(qs[-1] + 1) / 4:g}]"
    return "+".join(f"q{q}" for q in qs)


def n_quarters(mask: int) -> int:
    return bin(int(mask)).count("1")


def lin_bias(g: np.ndarray, D: np.ndarray, inI: np.ndarray) -> np.ndarray:
    """b_I of the rows of D (or one curve) for the derivative g on XQ, after the re-projection that makes every row
    orthogonal to g on [0, 1]: <g, d>_I / <g, g>_I - <g, d>_[0,1] / <g, g>_[0,1]."""
    D = np.asarray(D, float)
    return (D[..., inI] @ g[inI]) / float(g[inI] @ g[inI]) - (D @ g) / float(g @ g)


def lin_bias_rows(G: np.ndarray, D: np.ndarray, inI: np.ndarray) -> np.ndarray:
    """lin_bias with a derivative of its own for every row (G [n, len(XQ)])."""
    return (G[:, inI] * D[:, inI]).sum(1) / (G[:, inI] ** 2).sum(1) - (G * D).sum(1) / (G ** 2).sum(1)


def theta_interval(f: np.ndarray, X: np.ndarray, inI: np.ndarray) -> float:
    """argmin over THG of the sum over the points of X in inI of (f - y_sim(., theta))^2 (the exact projection of the
    online rules on a point set; plain SSE)."""
    Y = np.sin(5.0 * THG[:, None] * X[None, inI]) + 5.0 * X[None, inI]
    return float(THG[((np.asarray(f, float)[None, inI] - Y) ** 2).sum(1).argmin()])


def batch_s2(pf, x, y) -> float:
    """The fuser's batch scale s_t^2 = max(sigma_eps^2, min over its theta grid of SSE_t / N_t): the arithmetic of
    ParticleThetaFuser.add_batch, so the number equals the one the fuser stores."""
    x = np.asarray(x, float).reshape(-1)
    y = np.asarray(y, float).reshape(-1)
    ys = np.sin(5.0 * pf.grid[:, None] * x[None, :]) + 5.0 * x[None, :]
    sse = ((y[None, :] - ys) ** 2).sum(1)
    return max(pf.s2, float(sse.min()) / len(x))


def fallback_alpha(mask: int) -> float:
    """No adjacent pair of historical rows (alpha-pop-raw: no row): (quarters / 4) ** 4, the tempered gate with
    kappa = 4."""
    return float((n_quarters(mask) / 4.0) ** 4) if int(mask) != FULL else 1.0


def boot_curves(st, sig: float, W: np.ndarray, MB: np.ndarray, fp, X: np.ndarray, seed: int, sid: int) -> np.ndarray:
    """The -rob rules: one bootstrap mean curve per batch on X (module text, "Bootstrap curves"): the batch's data
    replaced by its own mean curve at its inputs plus N(0, sig^2) noise (sig = the fuser's sigma_eps), refitted."""
    YS, G = fp.design(X)
    out = np.empty((len(st.batches), len(X)))
    for b, bt in enumerate(st.batches):
        x = np.asarray(bt["x"], float).reshape(-1)
        ysx, gx = fp.design(x)
        mu = np.asarray(W[b]) @ ysx + np.asarray(MB[b]) @ gx
        z = np.random.default_rng([int(seed), int(sid), T_BOOT, int(b)]).standard_normal(len(x))
        w, m = fp.fit(x, mu + float(sig) * z)
        out[b] = w @ YS + (w @ m) @ G
    return out


# ------------------------------------------------------------------------------------------------ oracle rules
def bias_oracle_alphas(st, lin: bool, pf=None, form: str = "pop") -> Dict[str, np.ndarray]:
    """alpha-bias-oracle[-lin] (ORACLE): alpha_t = 1 / (1 + J_t b_t^2) for every batch whose interval [lo, hi] is not
    [0, 1], J_t = sum_i g(x_i; theta*_t)^2 / 0.2^2, b_t = projection_bias's b_I (exact) or the linearised bias of the
    true discrepancy on the points of XQ inside [lo, hi]; 1 for the other batches.  pf given (alpha-bias-oracle-lin-s2):
    J_t with the fuser's batch scale s_t^2 (batch_s2) instead of 0.2^2, the scale of the online rules.  form "opt"
    (alpha-opt-oracle; pf needed): alpha_t = min(1, s_t^2 / (0.2^2 + G_t b_t^2)), G_t = sum_i g(x_i; theta*_t)^2, J_t
    reported on s_t^2.  Returns alpha, b, J (nan where 1)."""
    T = len(st.batches)
    a, bb, JJ = np.ones(T), np.full(T, np.nan), np.full(T, np.nan)
    lam = float(getattr(st.cfg, "lam", 1.0))
    opt = form == "opt"
    if opt and pf is None:
        raise ValueError("bias_oracle_alphas: form 'opt' needs the fuser (its batch scale)")
    ex = {}
    if not lin:
        pb = projection_bias(st)
        ex = dict(zip(pb["t"].tolist(), pb["b_I"].tolist()))
    for t, b in enumerate(st.batches):
        lo, hi = float(b["lo"]), float(b["hi"])
        if (lo, hi) == (0.0, 1.0):
            continue
        th = float(b["th"])
        gx = gsim(b["x"], th)
        if opt:
            s2 = batch_s2(pf, b["x"], b["y"])
            J = float(gx @ gx) / s2
        else:
            J = float(gx @ gx) / (SIGMA ** 2 if pf is None else batch_s2(pf, b["x"], b["y"]))
        if lin:
            inI = (XQ > lo) & (XQ < hi)
            d = truth(XQ, b["phi"], th, lam) - ysim(XQ, th)
            bI = float(lin_bias(gsim(XQ, th), d, inI))
        else:
            bI = float(ex[t])
        a[t] = alpha_opt(float(gx @ gx), s2, SIGMA ** 2, bI * bI) if opt else alpha_formula(J, bI * bI)
        bb[t], JJ[t] = bI, J
    return dict(alpha=a, b=bb, J=JJ)


def true_tau2(st, masks: np.ndarray, exact: bool) -> Dict[int, float]:
    """alpha-pop-oracle-tau[-exact], alpha-opt-oracle-tau (ORACLE): for every quarter mask of a partial batch of the
    stream, the mean over EVERY batch of the stream (its regime, phase and theta*) of b_I^2 with I = that mask's
    quarters: the linearised bias of its true discrepancy (its own g), or the exact |theta*_I - theta*|
    (theta_star_interval on the hull of the quarters)."""
    types = sorted({int(m) for m in masks if int(m) != FULL})
    lam = float(getattr(st.cfg, "lam", 1.0))
    out: Dict[int, float] = {}
    if not types:
        return out
    if not exact:
        TH = np.array([float(b["th"]) for b in st.batches])
        G = 5.0 * XQ[None, :] * np.cos(5.0 * TH[:, None] * XQ[None, :])
        D = np.array([truth(XQ, b["phi"], float(b["th"]), lam) for b in st.batches]) - \
            (np.sin(5.0 * TH[:, None] * XQ[None, :]) + 5.0 * XQ[None, :])
        for m in types:
            out[m] = float(np.mean(lin_bias_rows(G, D, mask_in(m)) ** 2))
        return out
    cache: Dict = {}
    memo: Dict = {}
    for m in types:
        qs = [q for q in range(4) if (m >> q) & 1]
        lo, hi = qs[0] / 4.0, (qs[-1] + 1) / 4.0
        v = []
        for b in st.batches:
            key = (lo, hi, tuple(float(p) for p in b["phi"]), float(b["th"]))
            if key not in memo:
                memo[key] = theta_star_interval(b["phi"], b["th"], lam, lo, hi, cache) - float(b["th"])
            v.append(memo[key] ** 2)
        out[m] = float(np.mean(v))
    return out


# ------------------------------------------------------------------------------------------------ summaries
def _qs(x: np.ndarray) -> dict:
    x = np.asarray(x, float)
    if not x.size:
        return dict(n=0)
    q = np.quantile(x, [0.25, 0.5, 0.75])
    return dict(n=int(x.size), mean=float(x.mean()), q25=float(q[0]), q50=float(q[1]), q75=float(q[2]),
                min=float(x.min()), max=float(x.max()))


def alpha_summary(alphas: np.ndarray, masks: np.ndarray) -> dict:
    """Distribution of alpha over the batches that miss a quarter (mean, quartiles, min, max) and by interval type
    (the quarters the inputs reach, mask_label)."""
    alphas, masks = np.asarray(alphas, float), np.asarray(masks, int)
    part = masks != FULL
    out = dict(partial=_qs(alphas[part]), by_type={})
    for m in sorted(set(masks[part].tolist())):
        out["by_type"][mask_label(m)] = _qs(alphas[part & (masks == m)])
    return out


# ------------------------------------------------------------------------------------------------ online rules
class AlphaEngine:
    """The online rules (and alpha-pop-oracle-tau[-exact], alpha-opt-oracle-tau) inside one stream of the screen: stored
    alphas of every batch (add_segment: computed in order and passed to the fuser), the population store of historical
    discrepancy estimates (close_segment), and the window alphas of a query (query_alphas, alpha-match / alpha-cum;
    view)."""

    def __init__(self, rule: str, st, pf, S: dict, M: int, seed: int, sid: int, W: np.ndarray, MB: np.ndarray, fp):
        if rule not in RULES or RULES[rule]["kind"] == "bias":
            raise ValueError(f"AlphaEngine: {rule!r} is not an engine rule")
        self.rule, self.info = rule, RULES[rule]
        self.form = self.info.get("form", "pop")
        if self.form == "opt" and self.info["kind"] != "pop":
            raise ValueError(f"AlphaEngine: {rule!r}: the optimal form is defined for stored alphas only")
        self.st, self.pf, self.S, self.M = st, pf, S, int(M)
        self.seed, self.sid = int(seed), int(sid)
        fine = self.info.get("grid") == "fine"
        self.X, self.QXg = (XF, QF) if fine else (XQ, QX)       # points of the curves (exact rules)
        YS, G = fp.design(self.X)
        self.muq = np.asarray(W) @ YS + np.asarray(MB) @ G            # mean curves on X, exact [T, len(X)]
        T = len(st.batches)
        self.masks = np.array([quarter_mask(b["x"]) for b in st.batches], int)
        # population store (rows: historical batches with a discrepancy estimate)
        self.rows: List[np.ndarray] = []
        self.row_batch: List[int] = []
        self.row_own: List[bool] = []
        self.row_of: Dict[int, int] = {}
        self.partner: Dict[int, int] = {}          # row -> row of h + 1 (else h - 1) in the same closed segment
        self.pairs: List[tuple] = []               # (row of a, row of a + 1)
        self.frows: List[np.ndarray] = []          # f_a = y_sim(., theta_hat_a) + d_a on X (exact rules)
        self.frows_b: List[np.ndarray] = []        # the same from the bootstrap curves (-rob rules)
        self._thI: Dict[int, np.ndarray] = {}      # mask -> theta_I(f_a) over the rows so far
        self._thI_b: Dict[int, np.ndarray] = {}
        self._YQ = None
        self._D = None
        self._pi = self._pj = None
        self.muq_b = boot_curves(st, math.sqrt(pf.s2), W, MB, fp, self.X, seed, sid) \
            if self.info["est"] == "rob-exact" else None
        # per batch (evaluation: theta_err of the running estimate reads the truth only for the report)
        self.theta_cur = np.full(T, np.nan)
        self.J = np.full(T, np.nan)
        self.tau2 = np.full(T, np.nan)
        self.tau2_pair = np.full(T, np.nan)        # the pair estimate before the clip (rules with one)
        self.m2c = np.full(T, np.nan)              # -rob: m2 - nu
        self.nu = np.full(T, np.nan)               # -rob: nu
        self.s2 = np.full(T, np.nan)               # the batch scale (optimal form)
        self.alpha = np.full(T, np.nan)
        self.fallback = np.zeros(T, bool)
        self.n_pop = np.zeros(T, int)
        self.u: Dict[int, np.ndarray] = {}         # batch -> b_I(a) over the rows (current segment)
        self.qrec: List[tuple] = []                # (t, s, alpha in the query filter, stored alpha, override)
        self.n_query = self.n_override = 0
        self.n_qtau = self.n_qneg = 0              # query tau^2 values (alpha-match / alpha-cum) and the negative ones
        self.tt2 = true_tau2(st, self.masks, self.info["est"] == "true-exact") if self.info["est"].startswith("true") \
            else None

    # ------------------------------------------------------------------ history
    def _arrays(self):
        if self._D is None and self.rows:
            self._D = np.array(self.rows)
            self._pi = np.array([i for i, _ in self.pairs], int)
            self._pj = np.array([j for _, j in self.pairs], int)
        return self._D

    def _in(self, mask: int) -> np.ndarray:
        return ((int(mask) >> self.QXg) & 1) == 1

    def close_segment(self, s: int, e: int) -> None:
        """After the fuser's close_segment(s, e): the discrepancy estimates of the segment's batches (module text)."""
        pf = self.pf
        L = e - s + 1
        X, QXg = self.X, self.QXg
        thh = np.array([float(pf.smo[b][1] @ pf.smo[b][0]) for b in range(s, e + 1)])
        Ysm = np.sin(5.0 * thh[:, None] * X[None, :]) + 5.0 * X[None, :]
        R = self.muq[s:e + 1] - Ysm
        Rb = self.muq_b[s:e + 1] - Ysm if self.muq_b is not None else None
        mk = self.masks[s:e + 1]
        row_k: Dict[int, int] = {}
        for k in range(L):
            same = np.arange(k % 2, L, 2)
            d = np.empty(len(X))
            db = np.empty(len(X)) if Rb is not None else None
            ok = True
            for q in range(4):
                cov = same[((mk[same] >> q) & 1) == 1]
                if cov.size == 0:
                    ok = False
                    break
                dist = np.abs(cov - k)
                near = cov[dist == dist.min()]
                d[QXg == q] = R[near][:, QXg == q].mean(0)
                if db is not None:
                    db[QXg == q] = Rb[near][:, QXg == q].mean(0)
            if ok:
                row_k[k] = len(self.rows)
                self.row_of[s + k] = len(self.rows)
                self.rows.append(d)
                self.frows.append(ysim(X, thh[k]) + d)
                if db is not None:
                    self.frows_b.append(ysim(X, thh[k]) + db)
                self.row_batch.append(s + k)
                self.row_own.append(bool(mk[k] == FULL))
        for k, r in row_k.items():
            if k + 1 in row_k:
                self.pairs.append((r, row_k[k + 1]))
                self.partner[r] = row_k[k + 1]
            elif k - 1 in row_k:
                self.partner[r] = row_k[k - 1]
        self._D = None
        self.u = {}

    # ------------------------------------------------------------------ stored alphas
    def _tau2_pop(self, u: np.ndarray) -> float:
        if self.info["est"] == "raw":
            return float(np.mean(u * u))
        return float(np.mean(u[self._pi] * u[self._pj]))

    def exact_bias(self, mask: int, boot: bool = False) -> np.ndarray:
        """The exact rules: b_I(a) = theta_I(f_a) - theta_[0,1](f_a) over the rows (module text), I = the points of X in
        the mask's quarters (boot: of the bootstrap rows); theta_I per mask computed once per row (rows do not change
        once their segment is closed)."""
        frows, cache = (self.frows_b, self._thI_b) if boot else (self.frows, self._thI)
        n = len(frows)
        if self._YQ is None:
            self._YQ = np.sin(5.0 * THG[:, None] * self.X[None, :]) + 5.0 * self.X[None, :]
        th = []
        for m in (int(mask), FULL):
            have = cache.get(m, np.zeros(0))
            if have.size < n:
                inI = self._in(m)
                Y = self._YQ[:, inI]
                F = np.array(frows[have.size:])[:, inI]
                crit = (Y * Y).sum(1)[None, :] - 2.0 * (F @ Y.T)
                have = np.concatenate([have, THG[crit.argmin(1)]])
                cache[m] = have
            th.append(have)
        return th[0] - th[1]

    def _has_pop(self) -> bool:
        D = self._arrays()
        if D is None:
            return False
        return self.info["est"] == "raw" or len(self.pairs) > 0

    def _batch_alpha(self, t: int, theta_cur: float, x, y) -> float:
        mask = int(self.masks[t])
        self.theta_cur[t] = theta_cur
        if mask == FULL:
            return 1.0
        if self.tt2 is None and not self._has_pop():
            self.fallback[t] = True
            return fallback_alpha(mask)
        gx = gsim(x, theta_cur)
        s2 = self.pf.s2 if self.info.get("scale") == "sigma" else batch_s2(self.pf, x, y)
        J = float(gx @ gx) / s2
        if self.tt2 is not None:
            tau2 = self.tt2[mask]
        else:
            est = self.info["est"]
            if est in ("cross-exact", "rob-exact"):
                u = self.exact_bias(mask)
            else:
                u = lin_bias(gsim(XQ, theta_cur), self._arrays(), mask_in(mask))
            self.u[t] = u
            tau2 = self._tau2_pop(u)
            if est in PAIR_EST:
                self.tau2_pair[t] = tau2
            if est == "rob-exact":
                nu = float(np.mean((self.exact_bias(mask, boot=True) - u) ** 2))
                self.nu[t], self.m2c[t] = nu, float(np.mean(u * u)) - nu
                tau2 = max(tau2, self.m2c[t])
            self.n_pop[t] = len(self.rows)
        self.J[t], self.tau2[t] = J, tau2
        if self.form == "opt":
            self.s2[t] = s2
            return alpha_opt(float(gx @ gx), s2, self.pf.s2, tau2)
        return alpha_formula(J, tau2)

    def add_segment(self, tau: int, end: int, ents: Sequence[int]) -> None:
        """Computes the stored alpha of every batch tau..end in order and adds the batch to the fuser with it; the
        running filter (module text) gives theta_cur(t) from batches tau..t - 1 only."""
        pf, M, S = self.pf, self.M, self.S
        batches = self.st.batches
        need = self.tt2 is not None or self._has_pop()
        rng = np.random.default_rng([self.seed, self.sid, int(tau), T_ALPHA])
        th = w = None
        if need:
            ents = np.asarray(ents, int)
            n = len(ents)
            th, _ = pf.prior_sample(ents, np.full(n, 1.0 / n) if n else [], S["wflat"], n == 0, M, rng)
            w = np.full(M, 1.0 / M)
        for t in range(tau, end + 1):
            x, y = batches[t]["x"], batches[t]["y"]
            a = self._batch_alpha(t, float(w @ th) if need else float("nan"), x, y)
            self.alpha[t] = a
            pf.add_batch(x, y, alpha=a)
            if need:
                if t > tau:
                    th, _ = pf.move(th[systematic(w, M, rng.random())], rng)
                w = norm_w(pf.loglik(t, th))

    # ------------------------------------------------------------------ query alphas
    def query_alphas(self, tau: int, t: int, ents: np.ndarray, g: Optional[dict]) -> Optional[Dict[int, float]]:
        """alpha-match / alpha-cum: the alphas of the window's batches that miss a quarter in the filter of the query
        at batch t (None: the stored alphas).  Reads the batches tau..t, the closed segments and the grid rule's
        retained set of this query only."""
        kind = self.info["kind"]
        if kind not in ("match", "cum"):
            return None
        self.n_query += 1
        P = [s for s in range(tau, t + 1) if self.masks[s] != FULL]
        out: Dict[int, float] = {}
        if not P or any(s not in self.u for s in P):        # no history: the stored (fallback) alphas
            pass
        elif kind == "cum":
            Js = np.array([self.J[s] for s in P])
            U = sum(j * self.u[s] for j, s in zip(Js, P)) / Js.sum()
            tq = float(np.mean(U[self._pi] * U[self._pj]))
            self.n_qtau += 1
            self.n_qneg += int(tq < 0.0)
            a = alpha_formula(float(Js.sum()), tq)
            out = {s: a for s in P}
        elif g is not None:
            ea = np.asarray(ents, int)[np.asarray(g["pos"], int)]
            q = np.asarray(g["w"], float)
            for s in P:
                r, u = s - tau, self.u[s]
                num = den = 0.0
                for a_, qa in zip(ea, q):
                    i = self.row_of.get(int(a_) + r)
                    j = self.partner.get(i) if i is not None else None
                    if j is None:
                        continue
                    num += qa * u[i] * u[j]
                    den += qa
                if den > 0.0:
                    self.n_qtau += 1
                    self.n_qneg += int(num / den < 0.0)
                    out[s] = alpha_formula(self.J[s], num / den)
        for s in P:            # every (query, batch) pair of the window: the alpha its filter uses
            self.qrec.append((int(t), int(s), float(out.get(s, self.alpha[s])), float(self.alpha[s]), s in out))
        if not out:
            return None
        self.n_override += 1
        return out

    def view(self, alphas: Dict[int, float]):
        """A shallow copy of the fuser whose loglik uses these alphas for the listed batches (the fuser's own
        arithmetic: alpha log L_t; alpha = 1: the untempered batch); its other state is the fuser's."""
        v = copy.copy(self.pf)
        v.alpha = dict(self.pf.alpha)
        for s, a in alphas.items():
            if self.pf.data[s] is None:
                raise ValueError(f"batch {s} is stored as gated (alpha 0); a query alpha cannot revive it")
            if a == 1.0:
                v.alpha.pop(s, None)
            else:
                v.alpha[s] = float(a)
        return v

    # ------------------------------------------------------------------ report
    def stats(self) -> dict:
        part = self.masks != FULL
        th = np.array([float(b["th"]) for b in self.st.batches])
        ok = part & np.isfinite(self.theta_cur)
        out = dict(fallback=int(self.fallback.sum()),
                   pop=dict(rows=len(self.rows), own_full=int(sum(self.row_own)), pairs=len(self.pairs),
                            mean_rows=float(self.n_pop[part & ~self.fallback].mean())
                            if (part & ~self.fallback).any() else 0.0),
                   tau2=_qs(self.tau2[part & np.isfinite(self.tau2)]),
                   J=_qs(self.J[part & np.isfinite(self.J)]),
                   theta_cur_err=float(np.abs(self.theta_cur[ok] - th[ok]).mean()) if ok.any() else None)
        if self.tt2 is not None:
            out["tau2_true"] = {mask_label(m): v for m, v in self.tt2.items()}
        if self.info["est"] in PAIR_EST:     # the pair estimate: how often it is negative (clipped at 0 in the formula)
            pe = self.tau2_pair[part & np.isfinite(self.tau2_pair)]
            out["clip"] = dict(n=int(pe.size), neg=int((pe < 0.0).sum()),
                               share=float((pe < 0.0).mean()) if pe.size else None)
        if self.info["est"] == "rob-exact":  # how often max(pair, m2 - nu) takes the second moment
            k = part & np.isfinite(self.m2c)
            out["rob"] = dict(m2_minus_nu=_qs(self.m2c[k]), nu=_qs(self.nu[k]),
                              share_m2=float((self.m2c[k] > self.tau2_pair[k]).mean()) if k.any() else None)
        if self.form == "opt":
            k = part & np.isfinite(self.s2)
            out["s2_over_sigma2"] = _qs(self.s2[k] / self.pf.s2)
        if self.info["kind"] in ("match", "cum"):
            qa = np.array([r[2] for r in self.qrec])
            qm = np.array([int(self.masks[r[1]]) for r in self.qrec], int)
            ov = np.array([r[4] for r in self.qrec], bool)
            ch = np.array([r[2] != r[3] for r in self.qrec], bool)
            qt = np.array([r[0] for r in self.qrec], int)
            n_qch = len(set(qt[ch].tolist()))
            out["query"] = dict(queries=self.n_query, override_queries=self.n_override,
                                share_override=self.n_override / self.n_query if self.n_query else 0.0,
                                pairs=len(self.qrec), overridden=int(ov.sum()), changed=int(ch.sum()),
                                share_changed=float(ch.mean()) if len(ch) else 0.0, changed_queries=n_qch,
                                share_changed_queries=n_qch / self.n_query if self.n_query else 0.0,
                                tau2=self.n_qtau, tau2_neg=self.n_qneg, **alpha_summary(qa, qm))
        return out
