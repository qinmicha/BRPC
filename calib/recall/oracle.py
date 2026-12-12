"""Retrieval sources of the particle fused head (version v4o; opt-in, HeadSpec.ret_theta / ret_delta / ret_sel / oracle,
PassConfig.oracle_diag; docs/notes/recall_versions.md, workdoc section "v4o").

The search of a head is always the response (mean-curve) rule of driver.head_step: candidate entrances, aligned window,
Q_t = {D^2 <= eps^2}, the retained set (k_t entrances, weights q) and therefore the batches with recall and the M1 start
weight.  A retrieval source only changes WHICH entrances, with which weights, feed (a) the theta prior of the fused head
and (b) its borrowed discrepancy, at the steps where the response rule retains k_t >= 1 entrances.

DIAGNOSTIC ORACLES ("otheta", "odelta"): NOT a method.  They read the simulation's TRUE regime quantities at run time,
to bound what a separate retrieval for theta and for the discrepancy could gain.  Only heads flagged HeadSpec.oracle =
True take decisions from them; PassConfig.oracle_diag writes evaluation-only columns.  No other head reads them.

True quantities of batch b (calib/recall/multiregime.py, MultiRegime streams): theta*_b = batches[b]["th"] =
theta_star(phi_b), the L2 projection over [0, 1] of the regime curve eta(.; phi_b) onto y_sim on the 3001-point theta
grid (the theta* of every theta table), and the true discrepancy (rho = 1)
    delta*_b(x) = f_b(x) - y_sim(x, theta*_b),   f_b = truth(x, phi_b, theta*_b, lam),   y_sim(x, th) = sin(5 th x) + 5 x,
i.e. lam (a1 x cos(a2 x) + a3 x - sin(5 theta*_b x) - 5 x) with phi_b = (a1, a2, a3) of the batch (its phase within the
regime's cycle and, with MRConfig.drift, its drift shift).  Both are per batch: theta* and delta* change within a
segment with the phase.

Distances of a candidate entrance a at a search step (current segment start tau, window offsets R of the response rule,
aligned pairs = current batch tau + r with historical batch a + r, r in R; W0: R = 0..n-1):
    d_theta^2(a) = (1 / |R|) sum_{r in R} (theta*_{tau+r} - theta*_{a+r})^2
    d_delta^2(a) = (1 / |R|) sum_{r in R} int_0^1 (delta*_{tau+r}(x) - delta*_{a+r}(x))^2 dx
(the integral by the midpoint rule on G_DELTA = 400 points (k + 1/2) / G_DELTA).

Selections (positions into the candidate list; every set is listed in the response rule's order, ``response_rank``):
  oracle "match"  the k_t candidates nearest in d^2 (ties: the response rule's order), weighted with the response rule's
                  own retained weights in rank order (the nearest gets the largest): same count and same weights as the
                  reference, only the entrances differ; equal to the reference's (entrances, weights) exactly when the
                  oracle ranks the retained set as the response rule does;
  oracle "top1"   the single nearest candidate, weight 1;
  random          k_t candidates drawn uniformly without replacement (the head's own selection generator, ``SEL_TAG``),
                  equal weights;
  all             every candidate, equal weights.
Version v4.1a (opt-in, no truth): response top 1 (``select_resp_top1``: the first retained entrance of the response rule,
weight 1); discrepancy subset (``select_subset``: dl_cap of the theta-prior set's candidates uniformly without
replacement, a generator of the head's own seeded with ``SUB_TAG``, equal weights).  A head with ret_on = "cand" (no
response distance) orders its candidates by ``canonical_rank`` (entrance index ascending) instead of the response rank:
the order decides the subset draw and the particle allocation of the fuser, so that no distance enters its estimate.
"""
from __future__ import annotations

import numpy as np

G_DELTA = 400           # midpoint grid of the true-discrepancy integral on [0, 1]
SEL_TAG = 0x524E44      # seed component of the random-selection generator of a head with ret_theta = "random"
SUB_TAG = 0x535542      # seed component of the discrepancy-subset generator of a head with dl_cap > 0 (v4.1a)


class OracleTruth:
    """The true per-batch quantities of a stream (theta*_b and delta*_b on the midpoint grid), built once per pass when a
    head is an oracle or PassConfig.oracle_diag is on."""

    def __init__(self, st, T: int, G: int = G_DELTA):
        from .multiregime import truth
        lam = float(getattr(getattr(st, "cfg", None), "lam", 1.0))
        B = st.batches[:T]
        if any("phi" not in b or "th" not in b for b in B):
            raise ValueError("the oracle needs the true regime quantities of a MultiRegime stream (batch fields phi, th)")
        self.x = (np.arange(G) + 0.5) / G
        self.th = np.array([float(b["th"]) for b in B])
        self.delta = np.array([truth(self.x, b["phi"], float(b["th"]), lam) - (np.sin(5.0 * float(b["th"]) * self.x) + 5.0 * self.x)
                               for b in B]).reshape(len(B), G)

    def pair_d2_theta(self, ia: np.ndarray, ic: np.ndarray) -> np.ndarray:
        d = self.th[ia] - self.th[ic]
        return d * d

    def pair_d2_delta(self, ia: np.ndarray, ic: np.ndarray) -> np.ndarray:
        d = self.delta[ia] - self.delta[ic]
        return (d * d).mean(1)


def step_distances(tr, t: int, ents: np.ndarray, R) -> tuple:
    """(d_theta^2, d_delta^2) of every candidate entrance at the search step of batch t (current segment start tr.tau,
    window offsets R), cached for the step (every head of the step gets the same numbers).  Reads the truth."""
    if getattr(tr, "oracle", None) is None:
        raise RuntimeError("oracle distances requested in a pass without the oracle truth (no oracle head, oracle_diag off)")
    key = (int(t), int(tr.tau), tuple(int(r) for r in R))
    c = getattr(tr, "ocache", None)
    if c is not None and c[0] == key and np.array_equal(c[1], ents):
        return c[2]
    Ra = np.asarray(R, int)
    ia = (ents[:, None] + Ra[None, :]).reshape(-1)
    ic = np.repeat((tr.tau + Ra)[None, :], len(ents), 0).reshape(-1)
    d2t = tr.oracle.pair_d2_theta(ia, ic).reshape(len(ents), len(Ra)).mean(1)
    d2d = tr.oracle.pair_d2_delta(ia, ic).reshape(len(ents), len(Ra)).mean(1)
    tr.ocache = (key, ents.copy(), (d2t, d2d))
    return d2t, d2d


def response_rank(D2: np.ndarray, inQ: np.ndarray, q) -> np.ndarray:
    """Rank of every candidate in the response rule's order: Q_t in the order of driver.select_q (argsort of -q; its
    first k_t are the retained entrances, in the order the reference passes them), then the other candidates by D2."""
    pq = np.flatnonzero(inQ)
    if q is not None and len(pq):
        pq = pq[np.argsort(-q)]
    rest = np.flatnonzero(~inQ)
    rest = rest[np.argsort(D2[rest], kind="stable")]
    order = np.concatenate([pq, rest]).astype(int)
    rank = np.empty(len(D2), int)
    rank[order] = np.arange(len(D2))
    return rank


def _in_order(pos: np.ndarray, w: np.ndarray, rank: np.ndarray):
    r = np.argsort(rank[pos], kind="stable")
    return pos[r], w[r]


def select_oracle(d2: np.ndarray, rank: np.ndarray, qsel: np.ndarray, sel: str):
    """Oracle selection (positions, weights) among all candidates; qsel = the response rule's retained weights (its
    order: non-increasing); sel = "match" (k_t = len(qsel) nearest, weights qsel by rank) | "top1"."""
    qsel = np.asarray(qsel, float)
    if not len(qsel):
        return np.zeros(0, int), np.zeros(0)
    o = np.lexsort((rank, d2))                      # nearest first; ties: the response rule's order
    if sel == "match":
        pos, w = o[: len(qsel)], -np.sort(-qsel)    # the j-th nearest gets the j-th largest retained weight
    elif sel == "top1":
        pos, w = o[:1], np.ones(1)
    else:
        raise ValueError(sel)
    return _in_order(pos, w, rank)


def select_random(rng: np.random.Generator, n_cand: int, k: int, rank: np.ndarray):
    """k candidates uniformly without replacement (the head's own selection generator), equal weights."""
    if k <= 0:
        return np.zeros(0, int), np.zeros(0)
    pos = rng.choice(n_cand, size=k, replace=False).astype(int)
    return _in_order(pos, np.full(k, 1.0 / k), rank)


def select_all(n_cand: int, rank: np.ndarray):
    """Every candidate, equal weights."""
    pos = np.arange(n_cand)
    return _in_order(pos, np.full(n_cand, 1.0 / n_cand), rank)


def select_resp_top1(sel_pos: np.ndarray):
    """v4.1a: the response rule's nearest retained entrance (the first of its retained set, in select_q's order: the
    largest q, i.e. the smallest window distance), weight 1."""
    return np.asarray(sel_pos, int)[:1], np.ones(1)


def canonical_rank(ents: np.ndarray) -> np.ndarray:
    """v4.1a ret_on = "cand": rank of every candidate by its entrance index (ascending), used in place of the response
    rank for the order of the sets (no response distance read)."""
    order = np.argsort(np.asarray(ents, int), kind="stable")
    rank = np.empty(len(order), int)
    rank[order] = np.arange(len(order))
    return rank


def select_subset(rng: np.random.Generator, pos: np.ndarray, k: int, rank: np.ndarray):
    """v4.1a: k of the candidates pos uniformly without replacement (the head's own subset generator), equal weights."""
    pos = np.asarray(pos, int)
    pick = pos[rng.choice(len(pos), size=k, replace=False)]
    return _in_order(pick, np.full(k, 1.0 / k), rank)


def diag_columns(tr, t: int, ents: np.ndarray, rank: np.ndarray, dist: tuple, sel_pos: np.ndarray, qsel: np.ndarray) -> dict:
    """Evaluation-only columns of a search step (PassConfig.oracle_diag): the response-nearest entrance (first in the
    response order), the true-theta- and true-discrepancy-nearest (ties: response order), their regimes (true regime of
    the entrance batch), whether they differ, and the distances d_theta = sqrt(d_theta^2) (theta units) and
    d_delta = sqrt(d_delta^2) (L2 on [0, 1]) of: the response top 1, the best candidate, the mean over all candidates
    (uniform weights) and, at steps with k_t >= 1, the retained set weighted by q (respq) and the oracle "match" set
    (oq, the response weights in oracle-rank order: the smallest weighted distance with that count and those weights)."""
    d2t, d2d = dist
    dt, dd = np.sqrt(d2t), np.sqrt(d2d)
    reg = tr.reg_of_batch
    r1 = int(np.argmin(rank))
    t1 = int(np.lexsort((rank, d2t))[0])
    l1 = int(np.lexsort((rank, d2d))[0])
    rg = lambda p: int(reg[int(ents[p])])
    nan = float("nan")
    out = dict(n_true=int(tr.st.batches[t]["n_in_seg"]),
               o_resp1=int(ents[r1]), o_resp1_reg=rg(r1), o_th1=int(ents[t1]), o_th1_reg=rg(t1), o_dl1=int(ents[l1]), o_dl1_reg=rg(l1),
               o_ne_th=int(t1 != r1), o_ne_th_reg=int(rg(t1) != rg(r1)), o_ne_dl=int(l1 != r1), o_ne_dl_reg=int(rg(l1) != rg(r1)),
               o_dth_resp1=float(dt[r1]), o_dth_best=float(dt[t1]), o_dth_all=float(dt.mean()), o_dth_respq=nan, o_dth_oq=nan,
               o_ddl_resp1=float(dd[r1]), o_ddl_best=float(dd[l1]), o_ddl_all=float(dd.mean()), o_ddl_respq=nan, o_ddl_oq=nan)
    if len(qsel):
        pt, wt = select_oracle(d2t, rank, qsel, "match")
        pl, wl = select_oracle(d2d, rank, qsel, "match")
        out.update(o_dth_respq=float(qsel @ dt[sel_pos]), o_dth_oq=float(wt @ dt[pt]),
                   o_ddl_respq=float(qsel @ dd[sel_pos]), o_ddl_oq=float(wl @ dd[pl]))
    return out
