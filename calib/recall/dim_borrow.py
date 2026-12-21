"""Borrow rules of v4.5 "when to borrow" for the dim screen (python -m calib.recall.dim_screen ... --borrow RULE ...;
workdoc "v4.5 borrow rules (PlantSim)").  Opt-in: without --borrow the screen and its records are unchanged.

Question: with few observations, when is history worth borrowing, which history, and how much.  At a query after
batch t = tau + n - 1 of a segment (tau its first batch) the screen has the candidates a (entrances of closed segments,
windows of m = 6 batches), the distances D_n(a)^2 = mean_{r < n} e(tau + r, a + r) of the mean curves, the existing rule
(Q = {D_n^2 <= eps^2}, weights softmax(-beta n D_n^2) on Q, the top 32 with q >= 1e-4) and the existing prior of a
selection (a_j, q_j):  rec = (1 - w_flat) sum_j q_j s_{a_j} + w_flat U(box), s_a = the smoothed theta law of the
candidate's entrance batch, w_flat = 0.02; loc = U(box) (the flat / local learner).  Rules (constants fixed in advance):
  original       the existing rule (the same numbers as the source "distance").
  strict:E       the existing rule with eps = E.
  accum:K        no borrowing for n < K (counts with flat); from n = K the existing rule on the n aligned batches.
  accum-pool:K   the same with ONE mean curve fitted to the pooled points of the n aligned batches, against the
                 candidate's pooled window: D^2(a) = mean_P (mu_pool(tau..t) - mu_pool(a..a+n-1))^2, then the existing
                 rule with this D^2 (weights softmax(-beta n D^2)).
  mix:U:A        two filters from tau (common random numbers): rec from the existing selection, loc from U(box); trust
                 lambda_0 = 0.5 where rec fires (else lambda = 0: local).  At every batch s = tau..t, before the filters
                 use it: lambda <- lambda u_rec / (lambda u_rec + (1 - lambda) u_loc), then lambda <- (1 - A) lambda + A / 2
                 (fixed share; borrow_rules.lambda_path).  u of a filter = its predictive value of batch s under its current particles (equal weights
                 after the resample-move step; the prior draw at s = tau):
                     log    u = mean_i exp(-alpha_s SSE_s(theta_i) / (2 s_s^2))  (the fuser's own tempered likelihood)
                     logpt  u^(1 / N_s)
                     sq     u = exp(-e / (2 s_s^2)), e = mean over the batch of (y - mean_i y_sim(x, theta_i))^2
                 (the factors common to both filters cancel).  Estimate after t: (1 - lambda) mean_loc + lambda mean_rec.
                 The existing prior is (1 - w_flat) rec + w_flat loc with w_flat = 0.02: mix:log:0 is in expectation one
                 filter with w_flat = 0.5 (Bayes model averaging with the filters' evidence estimates).
  pred[:nodelta] matching by predictive density.  For candidate a and aligned batch r < n, with b = a + r and the current
                 batch c = tau + r:
                     p_r(a) = sum_i ws_i prod_{points} N(y; y_sim(x, theta_i) + d_b(x), s_c^2 + v_b(x))
                 (theta_i, ws_i) = the smoothed law of batch b (the candidate's aligned batch); d_b, v_b = posterior mean and
                 variance at x of batch b's fitted discrepancy (the mean curve's GP: delta = G(x) beta, beta | data ~
                 N(mbar, C); response scale c removed); s_c^2 = the fuser's s^2 of batch c.  ":nodelta": d = v = 0.
                     S_n(a) = -(1 / sum_r N_r) sum_r log p_r(a)
                 Reference S_n(0): the flat theta law (the mean curve's theta set, equal weights), d = 0, v = the prior
                 variance of G(x) beta (nodelta: v = 0).  Retain a iff S_n(a) < S_n(0), the 32 smallest S, weights
                 proportional to exp(-20 (S_n(a) - min S)) (borrow_rules.pred_select; unlike the existing selection no
                 1e-4 floor); prior of the existing form.  The same batches are used for matching and for the update
                 (the filter then reweights with them again): only an untempered evidence would be a coherent joint update.
  pred+mix       pred for which history, then mix:logpt:0.1 for how much.
  pred-chi:L     pred's S_n(a) for the ranking and the weights; acceptance by an absolute adequacy test instead of
                 S_n(a) < S_n(0): with the components i of a's predictive mixture (pred's density, with the
                 discrepancy) z_ri(a) = sum_x (y - y_sim(x, theta_i) - d_b(x))^2 / (s_c^2 + v_b(x)) and the
                 responsibilities rho_ri (the components' posterior weights given batch c), Q_r(a) = sum_i rho_ri z_ri(a);
                 accept a iff sum_{r<n} Q_r(a) <= the L quantile of chi-square with N_tot = sum_r N_r degrees of freedom
                 (borrow_rules.pred_chi_quad, pred_chi_accept); among the accepted the 32 smallest S, weights as pred.
  pred-chi:L:sig the same with sigma_fit^2 (the mean-curve fit's noise variance, prob.sigma^2 = 0.01 on PlantSim) in
                 place of the fuser's s_c^2 everywhere: the density (S_n, the weights), the reference S_n(0) (variance
                 sigma_fit^2 + the prior variance of G(x) beta), z and rho.  With s2 = floor and the floor's sigma equal
                 to the fit's (both 0.10 on PlantSim) the two rules coincide at every query whose aligned batches all
                 have the floor binding (s_c^2 = sigma_fit^2); the record counts those (chi_diag s2_is_sig).
  ugate:P        keep eps; accept a iff Pr(D_n(a) <= eps | data) >= P, the probability from 200 posterior draws of the two
                 mean curves at the evaluation points (independent between batches and so between windows); weights as
                 now (softmax(-beta n D_n^2) of the plug-in distance) among the accepted.  One draw of batch b's curve:
                 theta_j ~ the mean curve's tempered weights w (categorical on its theta set), beta_j ~ N(mbar(theta_j), C)
                 with mbar(theta) = C G^T R^-1 (y - y_sim(x, theta)) (the mean curve's GP posterior given that theta),
                 curve_j(P) = y_sim(P, theta_j) + G(P) beta_j (scaled units); its mean over draws is the mean curve.
Every rule's filter is the screen's filter of the query with the screen's generators (common random numbers: a rule
whose prior equals another rule's or source's gives the same numbers; "original" = "distance").  No rule reads the
truth: fired / estimate / selection come from the data; the errors and the match diagnostics are computed afterwards
(evaluation only, test: scrambling the truth changes none of the decisions): the weight on the true regime (stream
labels) and, as the 1-D screen's dtrue, the true-curve distance of every candidate window
    Dtrue_n(a)^2 = mean_{r<n} mean_P (c y_sim(P, theta*_{a+r}) - c y_sim(P, theta*_{tau+r}))^2
(the simulator at the batches' true thetas, the search's evaluation points P and response scale c); "a truly similar
window exists" iff min_a Dtrue_n(a) <= eps (0.45); the candidates and, per rule with an acceptance set (original,
strict, accum-pool, pred, pred-chi, ugate; before the cap of 32), the accepted candidates counted in the bins of Dtrue
(DTRUE_BINS: (0, 0.45], (0.45, 0.7], (0.7, 1.0], (1.0, 1.5], above 1.5).

Shared formulas: calib/recall/borrow_rules.py (rule parsing, lambda path with fixed share, predictive values, mixture
estimate, pred log densities / scores / selection, ugate acceptance, Spearman) -- the module of the 1-D screen; here
only what depends on the dim screen (filters, smoothed laws, mean-curve GP, draws) and accum-pool:K.

v5.2 "negative transfer" (--borrow v52 = borrow_rules.RULES_V52; specification docs/notes/v52_spec.md, formulas in
borrow_rules, workdoc "v5.2 negative transfer (PlantSim)").  Opt-in: a run without one of its kinds (is_v52) writes the
v4.5 record unchanged.  rec, loc as above; theta is a vector (dtheta >= 1):
  flat           loc; never fires.
  pooled         every candidate, equal weights, flat weight w_flat (= the source all-always, in its candidate order).
  last           the smoothed law of batch tau - 1 (the last batch of the previous segment), flat weight w_flat.
  wflat:W        the existing selection with flat weight W in the prior (no match: loc); W = w_flat is original, W = 1
                 is flat (no history in the prior: never fires).
  pmix:C         rec and loc weighted by their projected errors: before filter j assimilates batch s, theta_j = the mean
                 vector of its particles (equal weights: the prior draw at tau, the resampled and moved set after it),
                     L_j = (1 / N_s) sum_x (y_x - y_sim(x, theta_j))^2,   log u_j = -C alpha_s N_s L_j / (2 s_s^2)
                 (0 for both where alpha_s = 0); the log odds of lambda accumulate from lambda_0 = 0.5, no share;
                 estimate (1 - lambda) loc + lambda rec; lambda = 0 where rec does not fire.
  sgate:K, all   the K candidates of smallest D_n^2 (all: every one), no threshold: S = mean exp(-beta D^2), lambda =
                 S / (S + exp(-beta eps^2)), prior lambda sum_a omega_a s_a + (1 - lambda) U(box), omega proportional to
                 exp(-beta n D^2); always fires.
  oracle-switch  ORACLE: loc or original, whichever has the smaller mean absolute error over the coordinates (a tie: loc).
  oracle-cand    ORACLE: the candidate with the smallest mean_{r<n} |theta*_{tau+r} - theta*_{a+r}|^2 (summed over the
                 coordinates; ties, the rule among windows of one regime: the response rank), flat weight w_flat.
A mix without share (mix:log:0) takes lambda from accumulated log odds in such a run (lam_after).
The oracles are evaluated after every other rule of the query and are the only rules that read the truth.  Extra fields of
such a record (version "v5.2 borrow"; the meanings of the 1-D screen, calib/recall/borrow_v52.py):
  per rule and query   hmass, the history mass of the prior used: 0 not fired, else 1 - its flat weight, i.e. lambda for
                 sgate and lambda_0 (1 - w_flat) = 0.49 for mix / pmix (the mass of the mixture prior they are, as
                 wflat:0.51; lam, their posterior weight, is another quantity).
                 fc_se = sum_x (y_x - y_sim(x, est))^2 over the next batch of the same segment, in the response's own units
                 (the scale c of the mean curves is not applied; theta only, no discrepancy).
                 pmix also logit, the log odds of lam (lam itself rounds to 1 on PlantSim).
  per query      N_next, that batch's number of points (nan, like fc_se, after the segment's last batch).
  pmix_diag      per variant and query (evaluation; nan where rec does not fire): dL = L_rec - L_loc at batch t, de = the
                 mean absolute error of theta_rec minus that of theta_loc (the same estimates, before batch t; in the units
                 of mae), and c_t, the batch's window coverage.
  no_hist        the queries n = 1..horizon of the segments that start before any candidate exists (the screen skips them),
                 only the local estimate: every rule is local there (not fired, lam 0, hmass 0), pooled, last, sgate and
                 the oracles included.

Calibration record (v5.3, --calib, with --real; specification docs/notes/v53_spec.md; 1-D theta): key "calib" of the borrow
record, evaluation only: it reads particles the filters have already used and changes no estimate and no random draw.
A law = weighted particles; against the true theta: mean, sd, q025 and q975 (weighted quantiles: the smallest particle
whose cumulative weight reaches the level), pit = P(theta <= theta*) with ties counted half, cov = 1 if
q025 <= theta* <= q975.  Minutes.
  res            per variant and rule of CALIB_RECORD in the run (CALIB_RULES and, v5.6, strict:0.20): its posterior after
                 batch t, per query of the record (theta: the truth per query); no_hist: the local posterior at the queries
                 without history.
  entrance       per variant: the smoothed law s_a of every eligible entrance batch a of a closed segment against theta*_a
                 (laws: seg, reg = the level, pos = a - the segment's first batch, theta).
The equal-tailed interval cannot hold a truth at the edge of the box (PlantSim: theta* = 30 min), whatever the law: the
summary gives that level apart.

Emulator intercept (v5.4, dim_screen --emu_intercept; dim_screen.lik_sim): y_sim + c in every place a rule evaluates the
simulator against data: the filters' likelihoods (_ll, hence the predictive values of mix), pred's densities (the
candidates' smoothed laws and the flat reference), pmix's projected errors and fc_se.  Not in the mean curves, their GP
(gp_fit, ugate's draws, accum-pool's pooled curves) and the true-curve distances (evaluation): retrieval sees no c.
Emulator correction (v5.5, dim_screen --emu_corr; dim_screen.lik_sim): y_sim + d(theta) in the same places as c, d at the
theta of every particle (filters, candidates' smoothed laws), of the flat reference's theta set (pred), of the projected
estimate (pmix) and of the estimate (fc_se); nowhere in retrieval or in the true-curve distances.  v5.7 (--emu_corr_form v57):
the same places, with its shape d = a h(theta) (dim_real.PlantProblem.corr).
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Sequence

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.special import logsumexp

from . import borrow_rules as BR
from . import dim_screen as D

BORROW_VERSION = "v4.5 borrow"
BORROW_VERSION_52 = "v5.2 borrow"        # a run with a v5.2 rule: the extra record fields of the module text
ALL_RULES = BR.RULES_V45[:4] + ("accum-pool:3",) + BR.RULES_V45[4:]     # the shared module's 15 rules + accum-pool:3
DTRUE_BINS = (0.45, 0.7, 1.0, 1.5)   # true-curve distance bins of the acceptance counts (the 1-D screen's; evaluation)
ACC_KINDS = ("original", "strict", "accum-pool", "pred", "pred-chi", "ugate")   # rules with an acceptance set
CHI_KEYS = ("S0", "S_min", "n_below", "n_acc", "thr_pt", "z2_top", "z2_min", "s2_is_sig")
T_UGATE = 715            # tag of a batch's generator of the posterior mean-curve draws (ugate)
TIE = 1e-12              # oracle-cand: squared distances of theta this close are a tie (rounding must not decide it)
CALIB_RULES = ("flat", "original", "wflat:0.1", "wflat:0.25", "sgate:8")     # the rules of the calibration record
# v5.6 (docs/notes/v56_spec.md): strict:0.20 is recorded too, for reporting only.  Kept out of CALIB_RULES, which the v5.3-v5.5
# summaries compare with the record of each of their runs; a run without strict:0.20 (or without --calib) writes what it wrote.
CALIB_V56 = ("strict:0.20",)
CALIB_RECORD = CALIB_RULES + CALIB_V56       # the rules whose posteriors the calibration record holds (those in the run)
CALIB_KEYS = ("mean", "sd", "q025", "q975", "pit", "cov")
UTILS = BR.MIX_UTILS     # ("log", "logpt", "sq"): index of a filter step's predictive values


# ------------------------------------------------------------------------------------------------ rules
def parse_rule(s: str) -> dict:
    """borrow_rules.parse_rule, plus accum-pool:K (dim screen only)."""
    p = str(s).strip().split(":")
    if p[0] == "accum-pool" and len(p) == 2 and p[1].isdigit() and int(p[1]) >= 1:
        return dict(label=str(s).strip(), kind="accum-pool", K=int(p[1]))
    return BR.parse_rule(s)


def expand(rules: Sequence[str]) -> List[str]:
    """Rule labels of a run: "all" = ALL_RULES, "v52" = borrow_rules.RULES_V52; "original" first (the reference), each
    rule once."""
    out = ["original"]
    for r in rules:
        for x in (ALL_RULES if r == "all" else [z for y in str(r).split(",") if y.strip()
                                                for z in (BR.RULES_V52 if y.strip() == "v52" else (y,))]):
            lab = parse_rule(x)["label"]
            if lab not in out:
                out.append(lab)
    return out


def lam_of(sp: dict):
    """(util, share) of a rule with lambda, else None."""
    if sp["kind"] == "mix":
        return sp["util"], sp["share"]
    if sp["kind"] == "pred" and sp.get("mix"):
        return tuple(sp["mix"])
    return None


def has_lambda(rule: str) -> bool:
    """Rules whose record carries lam, the posterior weight of rec: those of lam_of and pmix."""
    sp = parse_rule(rule)
    return sp["kind"] == "pmix" or lam_of(sp) is not None


def lam_after(rec_steps, loc_steps, util: str, share: float, log_odds: bool = False) -> float:
    """lambda after the last batch from the two filters' per-batch predictive values (tuples in the order of UTILS),
    lambda_0 = LAM0 (rec fires).  log_odds (v5.2 runs): without a share from accumulated log odds, because
    borrow_rules.lambda_path, the v4.5 runs' recursion, never leaves a lambda that has rounded to 0 or 1."""
    j = UTILS.index(util)
    lr, lo = [s[j] for s in rec_steps], [s[j] for s in loc_steps]
    if log_odds and not share:
        return float(BR.logit_path(lr, lo, BR.LAM0)[0][-1])
    return float(BR.lambda_path(lr, lo, lam0=BR.LAM0, share=float(share))[-1])


def pmix_lam(rec_proj, loc_proj, C: float) -> tuple:
    """pmix: (lambda, its log odds) after the last batch from the two filters' (L, N, s2, alpha) per batch."""
    lu = (BR.proj_log_value(*np.asarray(p, float).T, C) for p in (rec_proj, loc_proj))
    lam, lo = BR.logit_path(*lu, BR.LAM0)
    return float(lam[-1]), float(lo[-1])


# ------------------------------------------------------------------------------------------------ calibration record
def wquantile(x, w, q) -> np.ndarray:
    """Weighted quantiles: the smallest x whose cumulative weight reaches q (to rounding, TIE)."""
    o = np.argsort(x, kind="stable")
    c = np.cumsum(np.asarray(w, float)[o])
    return np.asarray(x, float)[o][np.minimum(np.searchsorted(c / c[-1], np.asarray(q, float) - TIE), len(o) - 1)]


def pit(x, w, v: float) -> float:
    """P(theta <= v) under the weighted particles, ties (|x - v| <= TIE) counted half."""
    d, w = np.asarray(x, float) - v, np.asarray(w, float)
    return float((w[d < -TIE].sum() + 0.5 * w[np.abs(d) <= TIE].sum()) / w.sum())


def law_stats(x, w, v: float, scale: float = 1.0, zero: float = 0.0) -> dict:
    """CALIB_KEYS of the weighted particles x against the truth v; theta in the unit zero + scale * theta."""
    w = np.asarray(w, float) / np.sum(w)
    m = float(w @ x)
    lo, hi = wquantile(x, w, (0.025, 0.975))
    out = dict(mean=zero + scale * m, sd=scale * math.sqrt(float(w @ (x - m) ** 2)), q025=zero + scale * lo,
               q975=zero + scale * hi, pit=pit(x, w, v))
    return dict({k: round(float(z), 6) for k, z in out.items()}, cov=int(lo - TIE <= v <= hi + TIE))


# ------------------------------------------------------------------------------------------------ mean-curve GP
def gp_fit(mc, x, y) -> dict:
    """MeanCurves.mean of one batch with its GP posterior: the same arithmetic (mu equal to mc.mean(x, y)), plus
    C (posterior covariance of beta), A (mbar = A (y_c - Ys w) for the residual of any theta mixture) and Ys."""
    prob = mc.prob
    nv = (mc.c * prob.sigma) ** 2
    yc = mc.c * np.asarray(y, float).reshape(-1)
    Ys = mc.c * prob.ysim(x, mc.TH)
    lw = -mc.eta_theta * ((yc[None, :] - Ys) ** 2).sum(1) / (2 * nv)
    w = np.exp(lw - logsumexp(lw))
    U = prob.to_unit(x)
    G = mc.G(U)
    s = 1.0 / mc.dx
    p = len(mc.Z)
    R = nv * np.eye(len(yc))
    for j in range(mc.dx):
        Gj = G[:, j * p:(j + 1) * p]
        R += s * (mc.k1(U[:, j], U[:, j]) - Gj @ mc.k1(mc.Z, U[:, j]))
    Rc = cho_factor(0.5 * (R + R.T))
    Cinv = mc.P0inv + mc.eta_delta * G.T @ cho_solve(Rc, G)
    C = np.linalg.inv(0.5 * (Cinv + Cinv.T))
    mbar = C @ (mc.eta_delta * G.T @ cho_solve(Rc, yc - w @ Ys))
    A = C @ (mc.eta_delta * G.T @ cho_solve(Rc, np.eye(len(yc))))
    return dict(w=w, Ys=Ys, yc=yc, C=C, mbar=mbar, A=A, mu=w @ mc.YSP + mc.GP @ mbar)


# ------------------------------------------------------------------------------------------------ evaluator
class Borrow:
    """Evaluates the borrow rules inside dim_screen.screen_stream (hooks setup, query, no_history, entrance_laws, result)."""

    def __init__(self, rules: Sequence[str], n_draws: int = BR.UGATE_DRAWS, calib: bool = False):
        self.rules = expand(rules)
        self.spec = {r: parse_rule(r) for r in self.rules}
        self.n_draws = int(n_draws)
        self.seconds = 0.0
        sps = list(self.spec.values())
        self.chi_rules = [(sp["label"], sp["level"], sp["sig"]) for sp in sps if sp["kind"] == "pred-chi"]
        modes = set()
        for sp in sps:
            if sp["kind"] == "pred":
                modes.add("delta" if sp["delta"] else "nodelta")
            elif sp["kind"] == "pred-chi":
                modes.add("sig" if sp["sig"] else "delta")
        self.pred_modes = tuple(m for m in ("delta", "nodelta", "sig") if m in modes)
        self.ugate_levels = [sp["level"] for sp in sps if sp["kind"] == "ugate"]
        self.acc_rules = [r for r in self.rules if self.spec[r]["kind"] in ACC_KINDS]
        self.v52 = any(BR.is_v52(sp) for sp in sps)            # the extra record fields and the no_hist queries
        self.pmix = any(sp["kind"] == "pmix" for sp in sps)    # the filters keep their projected errors
        self.order = sorted(self.rules, key=lambda r: bool(self.spec[r].get("oracle")))    # the oracles last
        self.calib = bool(calib)     # the calibration record (module text)
        self.trace = False           # tests: keep the particle sets of every filter step (run(...)["trace"])

    # ---- once per stream
    def setup(self, st, S: dict, mc, mse, seed: int, sid: int, Mq: int, fusers: dict) -> None:
        self.st, self.S, self.mc, self.mse = st, S, mc, np.asarray(mse, float)
        self.prob = st.fam
        self.seed, self.sid, self.Mq = int(seed), int(sid), int(Mq)
        self.names = list(fusers)
        keys = ("fired", "est", "mae", "rmse", "k", "wtrue", "lam", "ess_end") + (("hmass", "fc_se") if self.v52 else ())
        self.res = {nm: {r: {k: [] for k in keys + (("logit",) if self.spec[r]["kind"] == "pmix" else ())}
                         for r in self.rules} for nm in self.names}
        self.pdiag = {nm: {k: [] for k in PDIAG_KEYS} for nm in self.names}
        self.udiag = {nm: {k: [] for k in ("n_acc", "pr_max", "infl_med")} for nm in self.names}
        self.cdiag = {nm: {lab: {k: [] for k in CHI_KEYS} for lab, _, _ in self.chi_rules} for nm in self.names}
        self.accb = {nm: {r: [] for r in self.acc_rules} for nm in self.names}
        self.truth = dict(dtrue_all=[], dtrue_bins=[])
        self.sig2 = float(self.prob.sigma) ** 2      # sigma_fit^2: the mean-curve fit's noise variance (unscaled)
        # evaluation only (never read by a rule): the simulator at every batch's true theta on the search's points
        th_star = np.array([np.asarray(b["th"], float).reshape(-1) for b in st.batches])
        self._F = mc.c * self.prob.ysim(mc.P, th_star)                       # [T, |P|]
        self._th = th_star                                                    # read by the oracles and the errors only
        self._reg = np.array([int(b["reg"]) for b in st.batches])             # evaluation only (wtrue of "last")
        self._end = {int(sg["tau"]): int(sg["tau"] + sg["len"] - 1) for sg in st.segments}
        self.n_next: List[float] = []
        self.t_query: List[int] = []
        self.mdiag = {nm: {k: [] for k in ("dL", "de")} for nm in self.names}
        self.nohist = dict(queries={k: [] for k in ("visit", "n", "t", "tau", "seg", "N_next")},
                           res={nm: {k: [] for k in ("est", "mae", "rmse", "fc_se")} for nm in self.names})
        if self.calib and self.prob.dth != 1:
            raise ValueError("--calib: a 1-D theta only")
        self.cal = {nm: dict(res={r: {k: [] for k in CALIB_KEYS} for r in self.rules if r in CALIB_RECORD},
                             **{w: {k: [] for k in CALIB_KEYS} for w in ("no_hist", "entrance")}) for nm in self.names}
        self.laws = {k: [] for k in ("seg", "reg", "pos", "theta")}
        self._gp: Dict[int, dict] = {}
        self._G: Dict[int, np.ndarray] = {}
        self._ysTH: Dict[int, np.ndarray] = {}
        self._draws: Dict[int, np.ndarray] = {}
        self._pool: Dict[tuple, np.ndarray] = {}
        self._cys: Dict[tuple, np.ndarray] = {}
        self._cys_tau = None
        P0 = np.linalg.inv(mc.P0inv)
        self._P0 = 0.5 * (P0 + P0.T)

    # ---- caches
    def gp(self, b: int) -> dict:
        if b not in self._gp:
            bb = self.st.batches[b]
            self._gp[b] = gp_fit(self.mc, bb["x"], bb["y"])
        return self._gp[b]

    def Gx(self, c: int) -> np.ndarray:
        if c not in self._G:
            self._G[c] = self.mc.G(self.prob.to_unit(self.st.batches[c]["x"]))
        return self._G[c]

    def ys_flat(self, c: int) -> np.ndarray:
        """y_sim of batch c's inputs on the flat theta law (the mean curve's theta set)."""
        if c not in self._ysTH:
            self._ysTH[c] = D.lik_sim(self.prob, self.st.batches[c]["x"], self.mc.TH)
        return self._ysTH[c]

    def cand_ys(self, name: str, pf, b: int, c: int) -> np.ndarray:
        """y_sim of batch c's inputs at the particles of batch b's smoothed law (cleared at every new segment)."""
        key = (name, b, c)
        if key not in self._cys:
            self._cys[key] = D.lik_sim(self.prob, self.st.batches[c]["x"], pf.smo[b][0])
        return self._cys[key]

    def draws(self, b: int) -> np.ndarray:
        """n_draws posterior draws of batch b's mean curve at the evaluation points [n_draws, |P|] (module text)."""
        if b not in self._draws:
            g = self.gp(b)
            rng = np.random.default_rng([self.seed, self.sid, int(b), T_UGATE])
            idx = rng.choice(len(g["w"]), size=self.n_draws, p=g["w"] / g["w"].sum())
            z = rng.standard_normal((self.n_draws, g["C"].shape[0]))
            L = np.linalg.cholesky(0.5 * (g["C"] + g["C"].T) + 1e-12 * np.eye(g["C"].shape[0]))
            beta = (g["yc"][None, :] - g["Ys"][idx]) @ g["A"].T + z @ L.T
            self._draws[b] = self.mc.YSP[idx] + beta @ self.mc.GP.T
        return self._draws[b]

    def pooled(self, b0: int, n: int) -> np.ndarray:
        key = (int(b0), int(n))
        if key not in self._pool:
            bs = [self.st.batches[b0 + r] for r in range(n)]
            self._pool[key] = self.mc.mean(np.concatenate([b["x"] for b in bs]), np.concatenate([b["y"] for b in bs]))
        return self._pool[key]

    # ---- filters
    @staticmethod
    def _ll(pf, s: int, th: np.ndarray):
        """pf.loglik(s, th) (the same arithmetic) and the simulator values, intercept included (None for a batch without
        data)."""
        d = pf.data[s]
        if d is None:
            return np.zeros(len(th)), None
        x, y, s2, a = d
        if pf.d > 1 and hasattr(pf.prob, "ysim32"):
            ys = D.lik_sim(pf.prob, x, th, f32=True)
            r = y.astype(np.float32)[None, :] - ys
            sse = (r * r).sum(1, dtype=np.float64)
            return ((a * (-0.5 * sse / s2)) if a != 1.0 else (-0.5 * sse / s2)), ys
        ys = D.lik_sim(pf.prob, x, th)
        r = y[None, :] - ys
        if a != 1.0:
            return a * (-0.5 * (r * r).sum(1) / s2), ys
        return -0.5 * (r * r).sum(1) / s2, ys

    @staticmethod
    def _step(pf, s: int, ll: np.ndarray, ys, w=None) -> tuple:
        """Predictive values of batch s under the filter's particles before it assimilates s (weights w; None = equal
        weights after the resample-move step): (log u, log u / N_s, log u of sq), in the order of UTILS.  A batch
        without data: (0, 0, 0) (no update)."""
        d = pf.data[s]
        if d is None or ys is None:
            return 0.0, 0.0, 0.0
        x, y, s2, a = d
        lu = BR.log_value(ll, w)
        ys = np.asarray(ys, float)
        yhat = ys.mean(0) if w is None else np.asarray(w, float) @ ys
        e = float(((y - yhat) ** 2).mean())
        return lu, float(BR.per_point(lu, len(y))), float(BR.sq_log_value(e, s2))

    def _proj(self, pf, s: int, th: np.ndarray) -> tuple:
        """pmix, batch s before the filter (particles th, equal weights) assimilates it: the projected estimate theta_j =
        mean of th, and (L_j, N_s, s_s^2, alpha_s), L_j = the mean squared error of y_sim(x, theta_j); a batch without
        data in the fuser (alpha_s = 0) has s_s^2 = nan."""
        b, d = self.st.batches[s], pf.data[s]
        m = th.mean(0)
        y = np.asarray(b["y"], float)
        L = float(((y - D.lik_sim(self.prob, b["x"], m[None, :])[0]) ** 2).mean())
        return m, (L, len(y)) + ((float("nan"), 0.0) if d is None else (float(d[2]), float(d[3])))

    def run(self, cache: dict, pf, a, w, flat_only: bool, tau: int, t: int, wf=None) -> dict:
        """The screen's query filter (dim_screen.ThetaPF.prior_sample + filter_from, the same generators and draws) from
        the prior (1 - wf) sum_j w_j s_{a_j} + wf U(box) (wf None: the method's w_flat) with the predictive values per
        batch; cached per prior, i.e. flat weight, history batches and weights (equal priors give equal numbers)."""
        fo = bool(flat_only or len(a) == 0)
        wf = float(self.S["wflat"] if wf is None else wf)
        key = (fo,) if fo else (wf, tuple(int(v) for v in a), tuple(float(v) for v in w))
        if key in cache:
            return cache[key]
        rng = np.random.default_rng([self.seed, self.sid, int(t), D.T_FILTER])
        rng_flat = np.random.default_rng([self.seed, self.sid, int(t), D.T_FLAT])
        th, keys = pf.prior_sample(a, w, wf, fo, self.Mq, rng, rng_flat=rng_flat, return_keys=True)
        _, first, inv = np.unique(keys, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        ll_d, ys_d = self._ll(pf, tau, th[first])            # once per distinct particle, as filter_from
        ll = ll_d[inv]
        cnt = np.bincount(inv, minlength=len(first)).astype(float)
        steps = [self._step(pf, tau, ll_d, ys_d, w=cnt / cnt.sum())]
        trace = [th] if self.trace else None
        proj = [self._proj(pf, tau, th)] if self.pmix else None
        wt = D.norm_w(ll)
        for s in range(tau + 1, t + 1):
            th = pf.move(th[D.systematic(wt, len(th), rng.random())], rng)
            ll, ys = self._ll(pf, s, th)
            steps.append(self._step(pf, s, ll, ys))
            if trace is not None:
                trace.append(th)
            if proj is not None:
                proj.append(self._proj(pf, s, th))
            wt = D.norm_w(ll)
        out = dict(est=wt @ th, steps=steps, ess_end=D.ess(wt) / len(th))
        if self.calib:
            out["law"] = (th[:, 0], wt)
        if trace is not None:
            out["trace"] = trace
        if proj is not None:
            out["pre"], out["proj"] = [p[0] for p in proj], [p[1] for p in proj]
        cache[key] = out
        return out

    # ---- selections (data only)
    def pred_scores(self, name: str, pf, ents: np.ndarray, n: int, tau: int, modes=("delta",)) -> dict:
        """The pred family's scores at a query (module text), one pass over the aligned batches, per mode: "delta"
        (pred, pred+mix, pred-chi:L: the fuser's s2 and the discrepancy), "nodelta" (pred:nodelta: d = v = 0), "sig"
        (pred-chi:L:sig: sigma_fit^2 in place of s2).  Each: S [nc], S0, Svar, S0var (log-variance terms), sel (pred's
        selection S < S0, None if empty), NR, Q [nc, n] (pred-chi's statistic per aligned batch; delta and sig) and
        s2_is_sig (share of the aligned batches whose fuser s2 equals sigma_fit^2: there "delta" and "sig" coincide);
        "delta" also the diagnostic with v replaced by its median."""
        c_mc = self.mc.c
        nc = len(ents)
        acc = {m: dict(lp=[], lv=[], lp0=[], lv0=[], Q=[]) for m in modes}
        NR, parts, eq = [], [], []
        for r in range(n):
            c = tau + r
            y = np.asarray(self.st.batches[c]["y"], float)
            s2 = pf.data[c][2] if pf.data[c] is not None else pf.s2_of(self.mse[c], len(y))
            NR.append(len(y))
            eq.append(float(s2) == self.sig2)
            bs = [int(b) for b in ents + r]
            Y = np.stack([self.cand_ys(name, pf, b, c) for b in bs])                  # [nc, M, N]
            W = np.stack([pf.smo[b][1] for b in bs])                                  # [nc, M]
            Y0 = self.ys_flat(c)
            R0 = (y[None, :] - Y0)[None]
            W0 = np.full((1, len(Y0)), 1.0 / len(Y0))
            if "delta" in modes or "sig" in modes:
                Gc = self.Gx(c)
                d = np.stack([Gc @ self.gp(b)["mbar"] for b in bs]) / c_mc
                v = np.stack([np.einsum("ij,jk,ik->i", Gc, self.gp(b)["C"], Gc) for b in bs]) / c_mc ** 2
                v0 = np.einsum("ij,jk,ik->i", Gc, self._P0, Gc) / c_mc ** 2
                R = y[None, None, :] - Y - d[:, None, :]
                for m, s2m in (("delta", s2), ("sig", self.sig2)):
                    if m not in modes:
                        continue
                    var = np.asarray(s2m + v, float)
                    qf = (R * R / var[:, None, :]).sum(-1)                            # [nc, M]
                    a_lp, a_lv = BR.pred_logp_quad(qf, var, W)
                    b_lp, b_lv = BR.pred_logp(R0, (s2m + v0)[None], W0)
                    A = acc[m]
                    A["lp"].append(a_lp); A["lv"].append(a_lv); A["lp0"].append(b_lp[0]); A["lv0"].append(b_lv[0])
                    A["Q"].append(BR.pred_chi_quad(qf, W))
                if "delta" in modes:
                    parts.append((R, W, v, s2))
            if "nodelta" in modes:
                z = np.zeros((nc, len(y)))
                a_lp, a_lv = BR.pred_logp(y[None, None, :] - Y - z[:, None, :], s2 + z, W)
                b_lp, b_lv = BR.pred_logp(R0, (s2 + np.zeros(len(y)))[None], W0)
                A = acc["nodelta"]
                A["lp"].append(a_lp); A["lv"].append(a_lv); A["lp0"].append(b_lp[0]); A["lv0"].append(b_lv[0])
        out = {}
        for m in modes:
            A = acc[m]
            S = BR.pred_score(np.stack(A["lp"], 1), NR)
            o = dict(S=S, S0=float(BR.pred_score(np.array([A["lp0"]]), NR)[0]),
                     Svar=BR.pred_score(np.stack(A["lv"], 1), NR), S0var=float(BR.pred_score(np.array([A["lv0"]]), NR)[0]),
                     NR=list(NR), s2_is_sig=float(np.mean(eq)))
            if A["Q"]:
                o["Q"] = np.stack(A["Q"], 1)
            pos, w = BR.pred_select(S, o["S0"])
            o["sel"] = dict(pos=pos, w=w, k=len(pos)) if len(pos) else None
            out[m] = o
        if "delta" in modes and nc:
            o = out["delta"]
            vmed = float(np.median(np.concatenate([p[2].reshape(-1) for p in parts])))
            lpm = np.stack([BR.pred_logp(R, np.full(v.shape, s2 + vmed), W)[0] for R, W, v, s2 in parts], 1)
            o.update(Smed=BR.pred_score(lpm, NR), vmean=np.mean([p[2].mean(1) for p in parts], axis=0), vmed=vmed,
                     s2mean=float(np.mean([p[3] for p in parts])))
            pm, wm = BR.pred_select(o["Smed"], o["S0"])
            o["sel_med"] = dict(pos=pm, w=wm, k=len(pm)) if len(pm) else None
        return out

    def chi_sel(self, P: dict, level: float) -> tuple:
        """pred-chi at one query from the scores of its mode: (selection or None, accepted bool [nc], diagnostic)."""
        z2, thr, ok = BR.pred_chi_accept(P["Q"], P["NR"], level)
        pos, w = BR.pred_select_ok(P["S"], ok)
        i = int(np.argmin(P["S"]))
        dg = dict(S0=float(P["S0"]), S_min=float(P["S"][i]), n_below=int((P["S"] < P["S0"]).sum()), n_acc=int(ok.sum()),
                  thr_pt=float(thr / np.sum(P["NR"])), z2_top=float(z2[i]), z2_min=float(z2.min()),
                  s2_is_sig=float(P["s2_is_sig"]))
        return (dict(pos=pos, w=w, k=len(pos)) if len(pos) else None), ok, dg

    def ugate_probs(self, ents: np.ndarray, n: int, tau: int, D2: np.ndarray) -> tuple:
        """Draws of D_n(a)^2 from the paired posterior draws of the current and the candidate's batches [n_cand,
        n_draws], and diagnostics (largest acceptance probability, median over candidates of E D^2_draw - D^2)."""
        d2 = np.zeros((len(ents), self.n_draws))
        for r in range(n):
            cur = self.draws(tau + r)
            cand = np.stack([self.draws(int(a) + r) for a in ents])
            d2 += ((cand - cur[None, :, :]) ** 2).mean(2)
        d2 /= n
        pr = BR.accept_prob(d2, self.S["eps"])
        return d2, dict(pr_max=float(pr.max()) if len(pr) else float("nan"),
                        infl_med=float(np.median(d2.mean(1) - D2)) if len(D2) else float("nan"))

    def ugate_sel(self, d2: np.ndarray, n: int, D2: np.ndarray, level: float):
        acc = BR.ugate_accept(d2, self.S["eps"], level)
        if not acc.any():
            return None
        q, keep, qsel = D.select_q(-self.S["beta"] * n * D2, acc)
        return dict(pos=np.flatnonzero(acc)[keep], w=qsel, k=len(qsel))

    # ---- one query of the screen
    def query(self, fusers: dict, ents: np.ndarray, n: int, tau: int, t: int, D2: np.ndarray, g, same: np.ndarray,
              th_star_t: np.ndarray) -> None:
        """Every rule at the query after batch t (D2, g: the screen's distances and existing selection).  same and
        th_star_t (truth) are used only by _record, _pmix_diag and _truth, after the decisions, and by the v5.2 oracles,
        which come after every other rule (self.order)."""
        t0 = time.perf_counter()
        S = self.S
        nb = self._next(tau, t) if self.v52 else None
        if self._cys_tau != tau:
            self._cys = {}
            self._cys_tau = tau
        ams = {}
        for name, (pf, _al) in fusers.items():
            cache: dict = {}
            loc = self.run(cache, pf, [], [], True, tau, t)
            prs = self.pred_scores(name, pf, ents, n, tau, self.pred_modes) if self.pred_modes else {}
            if prs.get("delta") is not None or prs.get("nodelta") is not None:
                self._pred_diag(name, prs.get("delta"), prs.get("nodelta"))
            chi = {}
            for lab, lv, sig in self.chi_rules:
                sel_c, ok, dg = self.chi_sel(prs["sig" if sig else "delta"], lv)
                chi[lab] = (sel_c, ok)
                for kk, vv in dg.items():
                    self.cdiag[name][lab][kk].append(vv)
            if self.ugate_levels:
                d2u, ud = self.ugate_probs(ents, n, tau, D2)
                ud["n_acc"] = int(BR.ugate_accept(d2u, S["eps"], min(self.ugate_levels)).sum())
                for kk, vv in ud.items():
                    self.udiag[name][kk].append(vv)
            am_f = {}
            for rl in self.order:
                sp = self.spec[rl]
                k = sp["kind"]
                am = None                # accepted candidates before the cap (evaluation counts only)
                wf, hm = None, 1.0 - S["wflat"]      # flat weight of the prior (None: the method's), its history mass
                laws, sm = ents, same    # the batches a selection's positions refer to, their true-regime flags (evaluation)
                if k == "original":
                    sel, am = g, D2 <= S["eps"] ** 2
                elif k == "strict":
                    sel, am = D.rule(D2, n, dict(S, eps=sp["eps"]))[0], D2 <= sp["eps"] ** 2
                elif k == "accum":
                    sel = g if n >= sp["K"] else None
                elif k == "accum-pool":
                    sel = None
                    if n >= sp["K"]:
                        cur = self.pooled(tau, n)
                        D2p = np.array([((self.pooled(int(a), n) - cur) ** 2).mean() for a in ents])
                        sel, am = D.rule(D2p, n, S)[0], D2p <= S["eps"] ** 2
                elif k in ("mix", "pmix"):
                    sel = g
                elif k == "flat":
                    sel = None
                elif k == "pooled":          # in the order of the source all-always: the same systematic draw
                    o = np.argsort(D.rule(D2, n, S)[1], kind="stable")
                    sel = dict(pos=o, w=np.full(len(o), 1.0 / len(o)), k=len(o))
                elif k == "last":
                    laws = np.array([tau - 1])
                    sm = self._reg[laws] == self._reg[t]
                    sel = dict(pos=np.zeros(1, int), w=np.ones(1), k=1) if tau - 1 in pf.smo else None
                elif k == "wflat":
                    sel, wf, hm = g if sp["W"] < 1.0 else None, sp["W"], 1.0 - sp["W"]
                elif k == "sgate":
                    pos, om, hm = BR.sgate_weights(D2, n, sp["K"], S["beta"], S["eps"])
                    sel, wf = dict(pos=pos, w=om, k=len(pos)), 1.0 - hm
                elif k == "oracle-switch":   # truth
                    sel = None
                    if g:
                        e_o = self.run(cache, pf, ents[g["pos"]], g["w"], False, tau, t)["est"]
                        if self._abs_err(e_o, th_star_t).mean() < self._abs_err(loc["est"], th_star_t).mean():
                            sel = g
                elif k == "oracle-cand":     # truth
                    r_ = np.arange(n)
                    d2 = ((self._th[ents[:, None] + r_] - self._th[tau + r_][None]) ** 2).sum(2).mean(1)
                    i = np.flatnonzero(d2 <= d2.min() + TIE)              # ties: the response rank
                    sel = dict(pos=i[[np.argmin(D.rule(D2, n, S)[1][i])]], w=np.ones(1), k=1)
                elif k == "pred":
                    P = prs["delta" if sp["delta"] else "nodelta"]
                    sel, am = P["sel"], P["S"] < P["S0"]
                elif k == "pred-chi":
                    sel, am = chi[rl]
                elif k == "ugate":
                    sel = self.ugate_sel(d2u, n, D2, sp["level"])
                    am = BR.ugate_accept(d2u, S["eps"], sp["level"])
                else:
                    raise ValueError(k)
                am_f[rl] = am
                lm = lam_of(sp)
                mixed = lm is not None or k == "pmix"
                lam, lo = 0.0 if mixed else float("nan"), float("nan")      # lo: pmix's log odds of lam
                if not sel:
                    est, ess_end = loc["est"], loc["ess_end"]
                else:
                    rec = self.run(cache, pf, laws[sel["pos"]], sel["w"], False, tau, t, **({} if wf is None else dict(wf=wf)))
                    est, ess_end = rec["est"], rec["ess_end"]
                    if k == "pmix":
                        lam, lo = pmix_lam(rec["proj"], loc["proj"], sp["C"])
                    elif mixed:
                        lam = lam_after(rec["steps"], loc["steps"], *lm, log_odds=self.v52)
                    if mixed:
                        est = BR.mix_estimate(loc["est"], rec["est"], lam)
                self._record(name, rl, sel, est, lam, ess_end, sm, th_star_t)
                if self.calib and rl in CALIB_RECORD:
                    self._calib(self.cal[name]["res"][rl], (rec if sel else loc)["law"], t)
                if self.v52:
                    R = self.res[name][rl]
                    R["hmass"].append(float(hm) * (BR.LAM0 if mixed else 1.0) if sel else 0.0)
                    R["fc_se"].append(self.forecast_se(est, nb))
                    if k == "pmix":
                        R["logit"].append(lo)
            if self.pmix:
                self._pmix_diag(name, self.run(cache, pf, ents[g["pos"]], g["w"], False, tau, t) if g else None, loc,
                                th_star_t)
            ams[name] = am_f
        self._truth(ents, n, tau, ams)
        if self.v52:
            self.n_next.append(float("nan") if nb is None else len(nb["y"]))
        self.t_query.append(int(t))
        self.seconds += time.perf_counter() - t0

    def no_history(self, fusers: dict, tau: int, n_max: int, visit: str) -> None:
        """v5.2: the queries n = 1..n_max of a segment that starts before any candidate exists (the screen has no query
        there): the local estimate, which is every rule's; kept apart from the queries of the record (no_hist)."""
        t0 = time.perf_counter()
        Q, th = self.nohist["queries"], self._th
        for n in range(1, int(n_max) + 1):
            t = tau + n - 1
            nb = self._next(tau, t)
            for kk, vv in (("visit", visit), ("n", n), ("t", int(t)), ("tau", int(tau)), ("seg", D.seg_index(self.st, tau)),
                           ("N_next", float("nan") if nb is None else len(nb["y"]))):
                Q[kk].append(vv)
            for name, (pf, _al) in fusers.items():
                loc = self.run({}, pf, [], [], True, tau, t)
                est = loc["est"]
                err = self._abs_err(est, th[t])
                if self.calib:
                    self._calib(self.cal[name]["no_hist"], loc["law"], t)
                R = self.nohist["res"][name]
                R["est"].append([float(v) for v in est])
                R["mae"].append(float(err.mean()))
                R["rmse"].append(float(math.sqrt((err ** 2).mean())))
                R["fc_se"].append(self.forecast_se(est, nb))
        self.seconds += time.perf_counter() - t0

    def _calib(self, out: dict, law: tuple, b: int) -> None:
        """Appends the calibration numbers of a law (particles, weights) against the truth at batch b (evaluation only)."""
        for k, v in law_stats(*law, float(self._th[b, 0]), self.prob.err_scale, getattr(self.prob, "err_zero", 0.0)).items():
            out[k].append(v)

    def entrance_laws(self, fusers: dict, tau: int, ents) -> None:
        """--calib, after the segment from tau is closed: its eligible entrance laws s_a (evaluation only)."""
        for a in ents:
            for k, v in zip(self.laws, (D.seg_index(self.st, tau), int(self._reg[a]), int(a - tau), self._unit(a))):
                self.laws[k].append(v)
            for name, (pf, _al) in fusers.items():
                th, w = pf.smo[a]
                self._calib(self.cal[name]["entrance"], (th[:, 0], w), a)

    def _unit(self, b: int) -> float:
        """The true theta of batch b in the error unit (minutes)."""
        return round(float(getattr(self.prob, "err_zero", 0.0) + self.prob.err_scale * self._th[b, 0]), 6)

    def _next(self, tau: int, t: int):
        """Batch t + 1 of the segment that starts at tau, None after its last batch."""
        return self.st.batches[t + 1] if t < self._end[int(tau)] else None

    def forecast_se(self, est, b) -> float:
        """fc_se: sum_x (y_x - y_sim(x, est))^2 over batch b in the response's own units (nan without a batch)."""
        if b is None:
            return float("nan")
        ys = D.lik_sim(self.prob, b["x"], np.asarray(est, float).reshape(1, -1))[0]
        return float(((np.asarray(b["y"], float) - ys) ** 2).sum())

    def _abs_err(self, est, th) -> np.ndarray:
        """|est - theta*| per coordinate in the problem's error units (truth: evaluation and the oracles)."""
        return np.abs(np.asarray(est, float) - th) * self.prob.err_scale

    def _pmix_diag(self, name: str, rec, loc: dict, th_star_t) -> None:
        """dL and de of the two filters' projected estimates before batch t (module text; evaluation only)."""
        dg = self.mdiag[name]
        dg["dL"].append(float("nan") if rec is None else float(rec["proj"][-1][0] - loc["proj"][-1][0]))
        dg["de"].append(float("nan") if rec is None else float(self._abs_err(rec["pre"][-1], th_star_t).mean()
                                                               - self._abs_err(loc["pre"][-1], th_star_t).mean()))

    def _truth(self, ents: np.ndarray, n: int, tau: int, ams: dict) -> None:
        """Evaluation only, after every decision of the query: true-curve distances of the candidate windows (module
        text), the nearest one, the candidates per distance bin, and per rule the accepted candidates per bin (None
        where the rule has no acceptance set at this n, e.g. accum-pool:K for n < K)."""
        r = np.arange(n)
        ia = ents[:, None] + r[None, :]
        dtr = np.sqrt(((self._F[ia] - self._F[tau + r][None, :, :]) ** 2).mean(2).mean(1))
        bi = np.searchsorted(np.asarray(DTRUE_BINS), dtr, side="left")
        nb = len(DTRUE_BINS) + 1
        self.truth["dtrue_all"].append(float(dtr.min()))
        self.truth["dtrue_bins"].append(np.bincount(bi, minlength=nb).tolist())
        for name, am_f in ams.items():
            for rl in self.acc_rules:
                am = am_f.get(rl)
                self.accb[name][rl].append(None if am is None else np.bincount(bi[np.asarray(am, bool)], minlength=nb).tolist())

    def _pred_diag(self, name: str, pr, prn) -> None:
        dg = self.pdiag[name]
        nan = float("nan")
        if pr is not None and len(pr["S"]):
            S, sel = pr["S"], pr["sel"]
            i = int(np.argmin(S))
            dg["n_ret"].append(int(sel["k"]) if sel else 0)
            dg["S0"].append(float(pr["S0"])); dg["Smin"].append(float(S[i]))
            dg["fit_top"].append(float(S[i] - pr["Svar"][i])); dg["logvar_top"].append(float(pr["Svar"][i]))
            dg["fit_ref"].append(float(pr["S0"] - pr["S0var"])); dg["logvar_ref"].append(float(pr["S0var"]))
            dg["rank_corr_med"].append(BR.spearman(S, pr["Smed"]))
            dg["top1_same_med"].append(float(int(np.argmin(pr["Smed"])) == i))
            a = set(sel["pos"].tolist()) if sel else set()
            b = set(pr["sel_med"]["pos"].tolist()) if pr.get("sel_med") else set()
            dg["jacc_med"].append(float(len(a & b) / len(a | b)) if (a | b) else nan)
            dg["corr_v_S"].append(BR.spearman(pr["vmean"], S))
            dg["v_ret_over_med"].append(float(pr["vmean"][sel["pos"]].mean() / np.median(pr["vmean"])) if sel else nan)
            dg["v_med"].append(float(pr["vmed"])); dg["s2_mean"].append(float(pr["s2mean"]))
        else:
            for kk in PDIAG_KEYS[:12] + ("v_med", "s2_mean"):
                dg[kk].append(nan)
        if prn is not None and len(prn["S"]):
            dg["n_ret_nodelta"].append(int(prn["sel"]["k"]) if prn["sel"] else 0)
            dg["S0_nodelta"].append(float(prn["S0"])); dg["Smin_nodelta"].append(float(prn["S"].min()))
        else:
            for kk in PDIAG_KEYS[12:]:
                dg[kk].append(nan)

    def _record(self, name: str, rl: str, sel, est, lam: float, ess_end: float, same, th_star_t) -> None:
        """Errors and match diagnostics (evaluation only: the truth enters here)."""
        R = self.res[name][rl]
        err = self._abs_err(est, th_star_t)
        R["fired"].append(bool(sel))
        R["est"].append([float(v) for v in np.asarray(est, float).reshape(-1)])
        R["mae"].append(float(err.mean()))
        R["rmse"].append(float(math.sqrt((err ** 2).mean())))
        R["k"].append(int(sel["k"]) if sel else 0)
        R["wtrue"].append(float(np.asarray(sel["w"]) @ same[sel["pos"]]) if sel else float("nan"))
        R["lam"].append(float(lam))
        R["ess_end"].append(float(ess_end))

    # ---- record
    def result(self, variants: list, alias: dict) -> dict:
        res, pd, ud, cd, ab = {}, {}, {}, {}, {}
        for v in variants:
            src = alias[v["name"]]
            res[v["name"]] = dict(self.res[src], alias_of=src if src != v["name"] else None)
            pd[v["name"]] = self.pdiag[src]
            ud[v["name"]] = self.udiag[src]
            cd[v["name"]] = self.cdiag[src]
            ab[v["name"]] = self.accb[src]
        out = dict(version=BORROW_VERSION, rules=list(self.rules), n_draws=self.n_draws, pred_beta=BR.PRED_BETA,
                   pred_max=BR.PRED_MAX, lam0=BR.LAM0, share_target=BR.SHARE_TARGET, sigma_fit2=self.sig2,
                   borrow_dtrue_bins=list(DTRUE_BINS), dsim=float(self.S["eps"]), truth=self.truth, res=res,
                   pred_diag=pd, ugate_diag=ud, chi_diag=cd, acc_bins=ab, seconds=self.seconds)
        if self.v52:
            nh = {v["name"]: dict(self.nohist["res"][alias[v["name"]]], alias_of=res[v["name"]]["alias_of"]) for v in variants}
            out.update(version=BORROW_VERSION_52, N_next=self.n_next, no_hist=dict(queries=self.nohist["queries"], res=nh))
        if self.calib:
            out["calib"] = dict(unit=self.prob.unit, theta=[self._unit(t) for t in self.t_query], laws=self.laws,
                                **{w: {v["name"]: self.cal[alias[v["name"]]][w] for v in variants}
                                   for w in ("res", "no_hist", "entrance")})
        if self.pmix:            # c_t by the variant's own coverage measure (--cov none: the mean window length)
            out["pmix_diag"] = {v["name"]: dict(self.mdiag[alias[v["name"]]], c_t=[
                D.coverage(self.st.batches[t], "mean" if v["cov"] == "none" else v["cov"]) for t in self.t_query])
                for v in variants}
        return out


PDIAG_KEYS = ("n_ret", "S0", "Smin", "fit_top", "logvar_top", "fit_ref", "logvar_ref", "rank_corr_med", "top1_same_med",
              "jacc_med", "corr_v_S", "v_ret_over_med", "n_ret_nodelta", "S0_nodelta", "Smin_nodelta", "v_med", "s2_mean")
# v_med: median of v_b(x) over candidates, points and aligned batches; s2_mean: the fuser's s2 of the aligned batches
# (the two parts of the pred density's variance s2 + v)


def brief(rec: dict) -> str:
    """Lines per variant and rule: MAE at revisits / first visits (non-firing rules count with flat), share fired."""
    b = rec.get("borrow")
    if not b:
        return ""
    vis = np.array(rec["queries"]["visit"])
    lines = [f"  borrow rules ({b['version']}; {b['seconds']:.1f} s): MAE rev / first, fired rev / first, mean lambda rev / first"]
    for v, rr in b["res"].items():
        for rl in b["rules"]:
            r = rr[rl]
            mae = np.array(r["mae"], float)
            fired = np.array(r["fired"], bool)
            lam = np.array(r["lam"], float)
            parts = []
            for s in ("rev", "first"):
                m = vis == s
                parts.append((f"{mae[m].mean():.4f}" if m.any() else "-", f"{fired[m].mean():.2f}" if m.any() else "-",
                              f"{np.nanmean(lam[m]):.3f}" if m.any() and np.isfinite(lam[m]).any() else "-"))
            hm = [f"{np.mean(np.array(r['hmass'])[vis == s]):.2f}" if (vis == s).any() else "-"
                  for s in ("rev", "first")] if "hmass" in r else []
            lines.append(f"  {v:<12} {rl:<14} MAE {parts[0][0]} / {parts[1][0]}  fired {parts[0][1]} / {parts[1][1]}"
                         + (f"  history mass {hm[0]} / {hm[1]}" if hm else "")
                         + (f"  lambda {parts[0][2]} / {parts[1][2]}" if has_lambda(rl) else ""))
        if "calib" in b:
            c = dict(b["calib"]["res"][v], **{"entrance laws": b["calib"]["entrance"][v]})
            lines.append(f"  {v:<12} 95% interval holds the truth / mean PIT: " + ", ".join(
                f"{rl} {np.mean(x['cov']):.2f} / {np.mean(x['pit']):.2f}" for rl, x in c.items() if x["cov"]))
        if "no_hist" in b:
            mae = np.array(b["no_hist"]["res"][v]["mae"], float)
            lines.append(f"  {v:<12} {'no history':<14} {len(mae)} queries before any candidate (every rule local): MAE "
                         + (f"{mae.mean():.4f}" if mae.size else "-"))
    return "\n".join(lines)
