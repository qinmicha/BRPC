"""v5.2 "negative transfer", the 1-D fast theta screen's side (opt-in; specification docs/notes/v52_spec.md; workdoc
section "v5.2 negative transfer (1-D screen)"; the rule arithmetic: calib/recall/borrow_rules.py).

calib/recall/quick_theta_screen.py calls this module only in a v5.2 run: --borrow holds a v5.2 rule
(borrow_rules.is_v52) or --borrow_full is set.  Every other run takes the v4.5 code path and writes what it wrote before.

Query after batch t = tau + n - 1, n = 1..min(segment length, H) (retrieval refreshed at every batch):
  * the v4.5 rules of the run go through quick_theta_screen._borrow_query itself (its fields, selections and numbers),
    which only takes its filters from here (Runs.old: the same prior, generator and draws); only the lambda of a mix
    without share (mix:U:0) comes from lam_at at every n: accumulated log odds (borrow_rules.logit_path), because
    borrow_rules.lambda_path, the v4.5 runs' recursion, never leaves a lambda that has rounded to 0 or 1;
  * every v5.2 rule is a prior (1 - W) sum_a w_a s_a + W U[0, 3] given by (history batches, weights, flat weight W), or
    a mixture of two filters (pmix), or a choice by the truth (the oracles):
        flat          no history: local
        pooled        every candidate in the order and weights of the source all-always, W = w_flat
        last          batch tau - 1, W = w_flat
        wflat:W       the grid rule's retained set and weights (as original), W
        sgate:K       borrow_rules.sgate_weights, W = 1 - lambda
        oracle-cand   ORACLE: the candidate with the smallest mean_r (theta*_{tau + r} - theta*_{a + r})^2 (ties: the
                      response rank, as the source oracle-1), W = w_flat
        pmix:C        original's filter and the local one, weighted by borrow_rules.logit_path of
                      borrow_rules.proj_log_value of the two filters' projected losses L
        oracle-switch ORACLE: the one of local and original with the smaller |error| at this n (a tie: local)
    every prior is drawn by ParticleThetaFuser.prior_sample and filtered from tau with the query's generator
    (seed, stream number, t, T_FILTER): common random numbers.  One filter per distinct prior; the key holds the flat
    weight, the history batches themselves and the weights.
--borrow_full: after the query n = m the filters of that query go on over the batches m + 1..segment length (Filt.step:
the same particles, weights and generator; nothing is drawn again), and so do the log values behind every adaptive
lambda; the retained sets, their weights, sgate's lambda and the matches stay those of n = m (records with frozen =
True).  oracle-switch chooses anew at every n.
Segments without an eligible candidate (the first one) are recorded too, with no_hist = True: every rule is the local
estimate, nothing fires.

A rule fires when the prior it uses holds history: wflat:1 (= flat) never does, and neither does a choice of local by
oracle-switch.  hmass = the history mass of the rule's prior at tau: 0 when it does not fire, else 1 - W, lambda for
sgate; for the mixtures of rec and local (mix, pmix) lambda_0 (1 - w_flat) = 0.49, the history mass of the mixture prior
they are (1 - 0.51: that of wflat:0.51).  lam = the posterior weight of rec after batch t (mix, pmix), another quantity.

Record fields next to the v4.5 ones (seg ... err_local; per rule k, wtrue, has, lam, est_rec, fired, est, err):
  per query   no_hist, frozen (n > m; then dtrue_all, dtrue_same, k_grid are those of n = m and the bins are left out),
              c_t = hi - lo of the batch's input window (1 = full batch), N_next = points of the next batch of the same
              segment (nan at its end), fc_se_local = sum_x (y_x - y_sim(x, est_local))^2 over that batch, and the pmix
              diagnostics dL = L_rec - L_loc at batch t and de = |theta_rec - theta*_t| - |theta_loc - theta*_t| of the
              two filters' means before they assimilate batch t (nan where original does not fire; evaluation only)
  per rule    hmass, fc_se (the forecast of the next batch from est: theta only, no discrepancy), logit (pmix: the log
              odds behind lam)
"""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, List, Optional

import numpy as np

from . import borrow_rules as BR
from .oracle import response_rank, select_all
from .theta_fuse_pf import norm_w, systematic

VERSION = "v5.2 borrow"
NAN = float("nan")
ADAPTIVE = ("log", "logpt", "sq", "proj")       # Use.mix[0] of the mixtures of rec and local with a data-driven lambda
TIE = 1e-9                                      # print_table, NTR_0: a smaller difference is a tie (as in summarize_v52)


def wanted(borrow) -> bool:
    """Whether (rules, H[, full]) of a run is a v5.2 run: a v5.2 rule, or --borrow_full."""
    return bool(borrow) and (any(BR.is_v52(rl) for rl in borrow[0]) or (len(borrow) > 2 and bool(borrow[2])))


def setup(c: SimpleNamespace, borrow, query, tag: int) -> None:
    """Puts the v5.2 settings on the stream's context c: c.v52 (rules = every rule of the run in its order, full, query =
    quick_theta_screen._borrow_query, tag = the tag of a query's generator) and c.borrow = the v4.5 rules alone (original
    is always one), which is what _borrow_query and the v4.5 caches read."""
    rules = list(borrow[0])
    full = len(borrow) > 2 and bool(borrow[2])
    if full and int(borrow[1]) != int(c.S["m"]):
        raise ValueError("v5.2 full segments: the filters go on from the query n = m; H = m needed")
    if not any(rl["kind"] == "original" for rl in rules):
        raise ValueError("v5.2: the rules need original (borrow_rules.parse_rules adds it)")
    c.borrow = [rl for rl in rules if not BR.is_v52(rl)]
    c.v52 = SimpleNamespace(rules=rules, full=full, query=query, tag=int(tag),
                            sq=any(rl.get("util") == "sq" for rl in rules))


def config_info(borrow, S: dict) -> dict:
    """The settings of a v5.2 run for the JSON (config v44 v52)."""
    return dict(version=VERSION, full=len(borrow) > 2 and bool(borrow[2]), m=int(S["m"]), wflat=float(S["wflat"]),
                lam0=BR.LAM0, beta=float(S["beta"]), eps=float(S["eps"]),
                oracles=[rl["label"] for rl in borrow[0] if rl.get("oracle")])


def ysim(x: np.ndarray, th: np.ndarray) -> np.ndarray:
    """The simulator at every theta of th (rows) and input x (columns), as in the fuser's likelihood."""
    return np.sin(5.0 * np.asarray(th, float)[:, None] * x[None, :]) + 5.0 * x[None, :]


def _xy(c: SimpleNamespace, s: int) -> tuple:
    b = c.batches[s]
    return np.asarray(b["x"], float).reshape(-1), np.asarray(b["y"], float).reshape(-1)


# ------------------------------------------------------------------------------------------------------------ filters
class Filt:
    """One prior's particle filter over the batches tau, tau + 1, ...: particles, weights and draws of
    quick_theta_screen.filter_trace (= ParticleThetaFuser.filter_from), one batch per step, so that it can go on.
    Lists with one value per batch s (index s - tau): est = the weighted mean after the batch; lu = log mean_i
    exp(log L_s(theta_i)) and lq = -e_s / (2 s_s^2) (filter_trace's values for the mix rules; lq only with a sq rule in the
    run); mp = the mean of the equally weighted particles before the filter assimilates batch s (pmix's theta_j) and
    L = (1 / N_s) sum_x (y_x - y_sim(x, mp))^2."""

    def __init__(self, c: SimpleNamespace, tau: int, th0: np.ndarray, rng: np.random.Generator):
        self.c, self.s, self.rng = c, int(tau) - 1, rng
        self.est: List[float] = []
        self.lu: List[float] = []
        self.lq: List[float] = []
        self.mp: List[float] = []
        self.L: List[float] = []
        self._assimilate(th0)

    def _assimilate(self, th: np.ndarray) -> None:
        self.s += 1
        pf, s = self.c.pf, self.s
        x, y = _xy(self.c, s)
        ll, d = pf.loglik(s, th), pf.data[s]
        self.lu.append(0.0 if d is None else BR.log_value(ll))
        if self.c.v52.sq:
            self.lq.append(0.0 if d is None else float(BR.sq_log_value(float(np.mean((y - ysim(x, th).mean(0)) ** 2)), d[2])))
        m = float(th.mean())
        self.mp.append(m)
        self.L.append(float(np.mean((y - ysim(x, [m])[0]) ** 2)))
        self.th, self.w = th, norm_w(ll)
        self.est.append(float(self.w @ th))

    def step(self) -> None:
        """The next batch: systematic resampling, transition, reweighting."""
        th, _ = self.c.pf.move(self.th[systematic(self.w, len(self.th), self.rng.random())], self.rng)
        self._assimilate(th)


class Runs:
    """The filters of one query, one per distinct prior (memo): every prior is drawn and filtered over tau..t with a
    generator of its own from the query's seed (seed, stream number, t, tag), so the priors share their random numbers."""

    def __init__(self, c: SimpleNamespace, tau: int, t: int):
        self.c, self.tau, self.t = c, int(tau), int(t)
        self.memo: Dict[object, Filt] = {}

    def get(self, hist, w, W: float) -> Filt:
        """The filter of the prior (1 - W) sum_a w_a s_a + W U, a = the history batches hist; U alone (the local filter)
        for an empty hist or W = 1."""
        c = self.c
        hist, w, W = np.asarray(hist, np.int64).reshape(-1), np.asarray(w, float).reshape(-1), float(W)
        loc = len(hist) == 0 or W >= 1.0
        key = "local" if loc else (W, hist.tobytes(), w.tobytes())
        if key not in self.memo:
            rng = np.random.default_rng([c.seed, c.sid, self.t, c.v52.tag])
            if loc:
                th0, _ = c.pf.prior_sample([], [], c.S["wflat"], True, c.M, rng)
            else:
                th0, _ = c.pf.prior_sample(hist, w, W, False, c.M, rng)
            f = Filt(c, self.tau, th0, rng)
            while f.s < self.t:
                f.step()
            self.memo[key] = f
        return self.memo[key]

    def local(self) -> Filt:
        return self.get([], [], 1.0)

    def old(self, ents: np.ndarray, sel: Optional[dict]) -> dict:
        """The filter of a selection of _borrow_query (None: local; else positions in ents and weights, flat weight
        w_flat) in the form that function reads."""
        f = self.local() if sel is None else self.get(ents[sel["pos"]], sel["w"], self.c.S["wflat"])
        N = np.array([len(self.c.batches[s]["x"]) for s in range(self.tau, self.t + 1)], int)
        return dict(est=f.est[-1], lu=np.array(f.lu), lq=np.array(f.lq), N=N)

    def step(self) -> None:
        for f in self.memo.values():
            f.step()


# ------------------------------------------------------------------------------------------------------------ rules
class Use:
    """What a rule does at a query: f = the filter of its prior (None: it does not borrow), hmass, the history set's size
    k and its evaluation wtrue / has (weight on the current true regime / whether the set holds it), and mix = None (the
    estimate is f's) | (util, share) of a mix rule | ("proj", C) (pmix) | ("switch",) (oracle-switch)."""

    def __init__(self, c: SimpleNamespace, t: int, f: Optional[Filt] = None, hist=(), w=(), hmass: float = 0.0, mix=None):
        self.f, self.mix = f, mix
        self.k, self.hmass, self.wtrue, self.has = 0, 0.0, NAN, NAN
        if f is not None:
            same = c.reg[np.asarray(hist, int)] == c.reg[t]
            self.k, self.hmass = int(len(same)), float(hmass)
            self.wtrue, self.has = float(np.asarray(w, float) @ same), float(same.any())


def mix_of(rl: dict):
    """(util, share) of a v4.5 rule with lambda, else None."""
    return (rl["util"], rl["share"]) if rl["kind"] == "mix" else rl.get("mix")


def _use_old(c: SimpleNamespace, runs: Runs, ents: np.ndarray, rl: dict, sel: Optional[dict]) -> Use:
    mix, W = mix_of(rl), float(c.S["wflat"])
    if sel is None:
        return Use(c, runs.t, mix=mix)
    hist = ents[sel["pos"]]
    return Use(c, runs.t, runs.get(hist, sel["w"], W), hist, sel["w"], (1.0 - W) * (1.0 if mix is None else BR.LAM0), mix)


def _use_new(c: SimpleNamespace, runs: Runs, ents: np.ndarray, rl: dict, D2: np.ndarray, g: Optional[dict]) -> Use:
    """The v5.2 rule rl at the query of runs: D2 = D_n(a)^2 of every candidate, g = the grid rule's retained set (None:
    no match)."""
    kind, t, w0 = rl["kind"], runs.t, float(c.S["wflat"])
    if kind == "flat":
        return Use(c, t)
    if kind in ("wflat", "pmix", "oracle-switch"):                 # the original retained set
        mix = ("proj", rl["C"]) if kind == "pmix" else ("switch",) if kind == "oracle-switch" else None
        W = rl["W"] if kind == "wflat" else w0
        if g is None or W >= 1.0:
            return Use(c, t, mix=mix)
        hist, w = ents[g["pos"]], np.asarray(g["w"], float)
        return Use(c, t, runs.get(hist, w, W), hist, w, (1.0 - W) * (BR.LAM0 if kind == "pmix" else 1.0), mix)
    if kind == "last":                                             # the previous segment is closed: smoothed law of tau - 1
        a = runs.tau - 1
        if a not in c.pf.smo:
            return Use(c, t)
        return Use(c, t, runs.get([a], [1.0], w0), [a], [1.0], 1.0 - w0)
    if kind == "sgate":
        pos, w, lam = BR.sgate_weights(D2, t - runs.tau + 1, rl["K"], c.spg.beta, c.spg.eps)
        return Use(c, t, runs.get(ents[pos], w, 1.0 - lam), ents[pos], w, lam)
    rank = g["rank"] if g is not None else response_rank(D2, np.zeros(len(ents), bool), None)      # as _query
    if kind == "pooled":
        pos, w = select_all(len(ents), rank)
    elif kind == "oracle-cand":                                    # ORACLE: reads the true theta
        r = np.arange(t - runs.tau + 1)
        d2 = ((c.th[runs.tau + r][None, :] - c.th[ents[:, None] + r[None, :]]) ** 2).mean(1)
        pos, w = np.lexsort((rank, d2))[:1], np.ones(1)
    else:
        raise ValueError(kind)
    return Use(c, t, runs.get(ents[pos], w, w0), ents[pos], w, 1.0 - w0)


def lam_at(q: SimpleNamespace, u: Use, j: int) -> tuple:
    """(lambda, log odds or None) of rec after the batches tau..tau + j of a mixture of rec (u.f) and local: the
    recursion of its rule over the two filters' values, from lambda_0 = LAM0; without a share as accumulated log odds."""
    util, a = u.mix
    f, loc, J = u.f, q.runs.local(), slice(0, j + 1)
    if util == "proj":
        lr, ll = (BR.proj_log_value(v.L[J], q.N[J], q.s2[J], q.al[J], a) for v in (f, loc))
        lam, lo = BR.logit_path(lr, ll, BR.LAM0)
        return float(lam[-1]), float(lo[-1])
    if util == "sq":
        lr, ll = f.lq[J], loc.lq[J]
    elif util == "logpt":
        lr, ll = BR.per_point(f.lu[J], q.N[J]), BR.per_point(loc.lu[J], q.N[J])
    else:
        lr, ll = f.lu[J], loc.lu[J]
    return float((BR.lambda_path(lr, ll, BR.LAM0, a) if a else BR.logit_path(lr, ll, BR.LAM0)[0])[-1]), None


def entry(q: SimpleNamespace, u: Use, j: int) -> dict:
    """A rule's record entry after batch tau + j from the filters of the query q (without fc_se)."""
    loc, th = q.runs.local(), q.th[q.tau + j]
    adaptive = u.mix is not None and u.mix[0] in ADAPTIVE
    f, est, x = u.f, loc.est[j], {}
    if f is not None and u.mix == ("switch",) and not abs(f.est[j] - th) < abs(loc.est[j] - th):
        f = None                                                   # ORACLE: local has the smaller error (or a tie)
    if adaptive:
        lam, lo = lam_at(q, u, j) if f is not None else (0.0, NAN)
        x["lam"] = lam
        if u.mix[0] == "proj":
            x["logit"] = lo
        elif f is not None:
            x["est_rec"] = f.est[j]
        if f is not None:
            est = float(BR.mix_estimate(loc.est[j], f.est[j], lam))
    elif f is not None:
        est = f.est[j]
    fired = f is not None
    return dict(k=u.k if fired else 0, wtrue=u.wtrue if fired else NAN, has=u.has if fired else NAN, **x, fired=fired,
                est=float(est), err=abs(float(est) - th), hmass=u.hmass if fired else 0.0)


# ------------------------------------------------------------------------------------------------------------ records
def _finish(c: SimpleNamespace, q: SimpleNamespace, n: int, rec: dict, ents: Dict[str, dict], frozen: bool) -> dict:
    """The record of the query after batch tau + n - 1: rec (the query's own fields), the v5.2 ones and the rules' entries
    ents (in the order of the run's rules) with the forecast of the next batch from every estimate."""
    j, t = n - 1, q.tau + n - 1
    loc, f = q.runs.local(), q.uses["original"].f
    b = c.batches[t]
    labs = [rl["label"] for rl in c.v52.rules]
    if n < q.length:                                               # the next batch belongs to the same segment
        x, y = _xy(c, t + 1)
        se = ((y[None, :] - ysim(x, [rec["est_local"]] + [ents[lab]["est"] for lab in labs])) ** 2).sum(1)
        N_next = len(x)
    else:
        se, N_next = np.full(len(labs) + 1, NAN), NAN
    th = q.th[t]
    rec.update(no_hist=q.no_hist, frozen=bool(frozen), c_t=float(b["hi"]) - float(b["lo"]), N_next=N_next,
               fc_se_local=float(se[0]), dL=NAN if f is None else f.L[j] - loc.L[j],
               de=NAN if f is None else abs(f.mp[j] - th) - abs(loc.mp[j] - th))
    for lab, v in zip(labs, se[1:]):
        rec[lab] = dict(ents[lab], fc_se=float(v))
    return rec


def _refreshed(c: SimpleNamespace, tau: int, n: int, ents: np.ndarray, visit: str, length: int, cache: dict) -> SimpleNamespace:
    """The query n <= m (retrieval at this batch): its state q with the record q.rec, its filters q.runs and what every
    rule does, q.uses."""
    t, pf = tau + n - 1, c.pf
    seg = range(tau, tau + length)
    q = SimpleNamespace(tau=int(tau), length=int(length), no_hist=len(ents) == 0, runs=Runs(c, tau, t), uses={},
                        th=c.th, N=np.array([len(c.batches[s]["x"]) for s in seg], int),
                        s2=np.array([NAN if pf.data[s] is None else float(pf.data[s][2]) for s in seg]),
                        al=np.array([pf.alpha_of(s) for s in seg]))
    old: Dict[str, dict] = {}
    if q.no_hist:                                                  # nothing to borrow: every rule keeps the local estimate
        loc = q.runs.local()
        q.rec = dict(seg=int(c.segk), visit=visit, vkind=c.vkind, n=n, len=int(length), tau=int(tau), t=int(t),
                     theta_star=float(c.th[t]), reg=int(c.reg[t]), n_cand=0, n_same=0, dtrue_all=NAN, dtrue_same=NAN,
                     k_grid=0, N_t=int(q.N[n - 1]), alpha_t=float(pf.alpha_of(t)), est_local=loc.est[-1],
                     err_local=abs(loc.est[-1] - c.th[t]))
        for rl in c.v52.rules:
            mix = ("proj", rl["C"]) if rl["kind"] == "pmix" else mix_of(rl)
            q.uses[rl["label"]] = Use(c, t, mix=mix)
    else:
        ex = dict(run=lambda sel: q.runs.old(ents, sel), sel={})
        q.rec = c.v52.query(c, tau, n, ents, visit, length, cache, ex)          # the v4.5 rules and the query's fields
        for rl in c.v52.rules:
            lab = rl["label"]
            if BR.is_v52(rl):
                q.uses[lab] = _use_new(c, q.runs, ents, rl, ex["D2"], ex["g"])
            else:
                q.uses[lab] = u = _use_old(c, q.runs, ents, rl, ex["sel"][lab])
                v = q.rec.pop(lab)
                if u.mix is None or u.mix[1]:                      # else (a mix without share): entry, lambda by lam_at
                    old[lab] = dict(v, hmass=u.hmass)
    e = {rl["label"]: old[rl["label"]] if rl["label"] in old else entry(q, q.uses[rl["label"]], n - 1)
         for rl in c.v52.rules}
    _finish(c, q, n, q.rec, e, False)
    return q


def _frozen(c: SimpleNamespace, q: SimpleNamespace, base: dict, n: int) -> dict:
    """The record at n > m: every filter of the query n = m one batch further (called for n = m + 1, m + 2, ... in turn),
    retrieval as at n = m."""
    t = q.tau + n - 1
    q.runs.step()
    est = q.runs.local().est[n - 1]
    rec = dict(base, n=n, t=int(t), theta_star=float(c.th[t]), reg=int(c.reg[t]), N_t=int(q.N[n - 1]),
               alpha_t=float(q.al[n - 1]), est_local=est, err_local=abs(est - c.th[t]))
    return _finish(c, q, n, rec, {lab: entry(q, u, n - 1) for lab, u in q.uses.items()}, True)


def segment(c: SimpleNamespace, tau: int, length: int, ents: np.ndarray, visit: str) -> List[dict]:
    """The records of a segment: n = 1..min(length, H) with retrieval refreshed and, with full segments, n = m + 1..length
    from the filters of the query n = m.  ents = the eligible candidates (empty: no_hist records)."""
    ents = np.asarray(ents, np.int64)
    cache: dict = {}
    H, out, q = min(int(length), int(c.bor_H)), [], None
    for n in range(1, H + 1):
        q = _refreshed(c, tau, n, ents, visit, length, cache)
        out.append(q.rec)
    if c.v52.full and length > H:
        labs = {rl["label"] for rl in c.v52.rules}
        base = {k: v for k, v in q.rec.items() if k not in labs and k != "dtrue_bins"}
        out.extend(_frozen(c, q, base, n) for n in range(H + 1, int(length) + 1))
    return out


# ------------------------------------------------------------------------------------------------------------ table
def print_table(res: dict, file=None) -> None:
    """A reading aid for the run's text output (every seed and phase pooled; the summary pools per seed first): per rule
    the mean |error| of early (n <= 3) revisits and first visits on history-eligible queries and of every record, the early
    forecast RMSE, then over the early and over all eligible queries the share with a larger error than flat (NTR_0; ties,
    |difference| < TIE, count as not larger) and the share that borrows without a truly similar window (nosim: dtrue_all >
    0.45), then the prior history mass and the posterior weight lam (early queries, where fired)."""
    recs = [r for st in res["streams"] for r in st.get("borrow", [])]
    if not recs:
        return
    c = res["config"]["v44"]
    elig = [r for r in recs if not r["no_hist"]]
    early = [r for r in elig if r["n"] <= 3]
    nos, nos_all = ([r for r in q if r["dtrue_all"] > 0.45] for q in (early, elig))
    orc = c["v52"]["oracles"]
    print(f"\n{VERSION} rules ({len(recs)} records: {sum(r['no_hist'] for r in recs)} without history, "
          f"{sum(r['frozen'] for r in recs)} after n = m; with history: {len(elig)} queries, {len(nos_all)} without a similar "
          f"window (nosim); early = those with n <= 3: {len(early)}, {len(nos)} nosim; NTR_0 and fired nosim: early, then all "
          f"with history; hmass, lam: early, where fired; every seed and phase pooled):", file=file)
    print(f"  {'rule':22s}{'early rev':>10s}{'early first':>12s}{'all n':>9s}{'early fcRMSE':>13s}{'early NTR_0':>12s}"
          f"{'NTR_0':>8s}{'early fired nosim':>18s}{'fired nosim':>12s}{'hmass':>8s}{'lam':>8s}", file=file)

    def mean(v) -> float:
        return float(np.mean(v)) if len(v) else NAN

    for lab in c["borrow"]:
        fired = [r[lab] for r in early if r[lab]["fired"]]
        fc = [(r[lab]["fc_se"], r["N_next"]) for r in early if math.isfinite(r["N_next"])]
        row = (mean([r[lab]["err"] for r in early if r["visit"] == "rev"]),
               mean([r[lab]["err"] for r in early if r["visit"] == "first"]), mean([r[lab]["err"] for r in recs]),
               math.sqrt(sum(a for a, _ in fc) / sum(b for _, b in fc)) if fc else NAN,
               *(mean([r[lab]["err"] - r["err_local"] >= TIE for r in q]) for q in (early, elig)),
               *(mean([r[lab]["fired"] for r in q]) for q in (nos, nos_all)),
               mean([e["hmass"] for e in fired]), mean([e["lam"] for e in fired if "lam" in e]))
        cells = "".join("-".rjust(k) if not math.isfinite(v) else f"{v:{k}.{d}f}"
                        for v, (k, d) in zip(row, ((10, 4), (12, 4), (9, 4), (13, 4), (12, 3), (8, 3), (18, 3), (12, 3),
                                                   (8, 3), (8, 3))))
        print(f"  {lab + (' [ORACLE]' if lab in orc else ''):22s}{cells}", file=file)
