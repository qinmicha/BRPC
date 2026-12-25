"""The gate's check of the jump sample at five parameters (docs/notes/v524_spec.md, Amendment 2, "Gate G, new"): repeated estimates of int U L_t and int theta U L_t against a
reference made with another proposal, on four development batches of S5 and of D5 that were fixed before anything was run.

The reference shares no code with jump.py:
    search       least squares of scipy (trust region, numerical derivatives) from 300 uniform points; distinct end points
    adaptation   normal mixture at the end points, four rounds of population Monte Carlo on 100,000 draws each: weights, means and covariances from the weighted draws
    last sample  2,000,000 draws of 0.9 x (Student mixture with the adapted centres and covariances) + 0.1 x U, weights U L_t / q, everything before it held fixed
so its estimates are plain means of independent draws, with a standard error of their own.  It does not see modes that no search ends in; two methods that miss the same mode
would agree.  On the factorised family, where the integrals are known, test_v524.py compares it with them."""
from __future__ import annotations

import math
import time

import numpy as np
from scipy.optimize import least_squares
from scipy.special import gammaln, logsumexp

from . import jump, streams
from .model import Likelihood

BATCHES = ((9880, 10), (9881, 20), (9882, 30), (9883, 40))          # (development seed, batch): the first batch of segments 2, 3, 4 and 5 at the study's design
POINTS, REPEATS = (512, 2048), 400
SEARCHES, ROUNDS, ROUND, LAST, CHUNK = 300, 4, 100_000, 2_000_000, 50_000
FREEDOM, UNIFORM, APART = 8, 0.1, 0.03


def log_likelihood(st, t: int, th: np.ndarray) -> np.ndarray:
    """In float64, from the simulator itself."""
    return -0.5 * ((st.Y[t][None, :] - st.fam.ysim(st.X[t], th)) ** 2).sum(1) / st.s2[t]


class Mixture:
    """sum_c w_c t_nu(theta; m_c, S_c)."""

    def __init__(self, w, m, S):
        self.w, self.m, self.L = w / w.sum(), m, np.linalg.cholesky(S)
        d = m.shape[1]
        self.inv = np.linalg.inv(self.L)
        self.log0 = gammaln((FREEDOM + d) / 2) - gammaln(FREEDOM / 2) - d / 2 * math.log(FREEDOM * math.pi) - np.log(np.diagonal(self.L, axis1=1, axis2=2)).sum(1) + np.log(self.w)

    def draw(self, n: int, rng) -> np.ndarray:
        c = rng.choice(len(self.w), n, p=self.w)
        z = rng.standard_normal((n, self.m.shape[1])) / np.sqrt(rng.chisquare(FREEDOM, n) / FREEDOM)[:, None]
        return self.m[c] + np.einsum("nij,nj->ni", self.L[c], z)

    def each(self, th: np.ndarray) -> np.ndarray:
        """[components, n]: log of w_c t_c."""
        d = th.shape[1]
        return np.stack([l0 - (FREEDOM + d) / 2 * np.log1p((((th - m) @ A.T) ** 2).sum(1) / FREEDOM) for l0, m, A in zip(self.log0, self.m, self.inv)])


def searched(st, t: int, rng) -> Mixture:
    s, lo, hi = math.sqrt(st.s2[t]), st.fam.lo, st.fam.hi
    fits = [least_squares(lambda v: (st.fam.ysim(st.X[t], v[None])[0] - st.Y[t]) / s, rng.uniform(lo, hi), bounds=(lo, hi)) for _ in range(SEARCHES)]
    fits.sort(key=lambda f: f.cost)
    kept = []
    for f in fits:
        if f.cost < fits[0].cost + 30 and all(np.abs(f.x - g.x).max() > APART for g in kept):
            kept.append(f)
    S = np.array([1.5 ** 2 * np.linalg.inv(f.jac.T @ f.jac + np.eye(st.d) * 4 / (hi - lo) ** 2) for f in kept])
    return Mixture(np.exp(0.5 * (fits[0].cost - np.array([f.cost for f in kept]))), np.array([f.x for f in kept]), S)


def weighted(st, t: int, q: Mixture, n: int, rng) -> tuple:
    """(draws inside the box, log weights U L_t / q, log of the mixture's parts there) of n draws; outside the box the weight is zero."""
    lo, hi, k = st.fam.lo, st.fam.hi, rng.binomial(n, UNIFORM)
    th = np.concatenate([q.draw(n - k, rng), rng.uniform(lo, hi, (k, st.d))])
    th = th[((th >= lo) & (th <= hi)).all(1)]
    each, log_u = q.each(th), -np.log(hi - lo).sum()
    return th, log_likelihood(st, t, th) + log_u - np.logaddexp(math.log(1 - UNIFORM) + logsumexp(each, 0), math.log(UNIFORM) + log_u), each


def reference(st, t: int, rng, last: int = 0) -> dict:
    """log int U L_t; the mean int theta U L_t / int U L_t; relative standard errors of the d + 1 integrals."""
    q, last = searched(st, t, rng), last or LAST
    for _ in range(ROUNDS):
        th, lw, each = weighted(st, t, q, ROUND, rng)
        p = np.exp(lw - logsumexp(lw)) * np.exp(each - logsumexp(each, 0))                            # [components, n]: the target's mass that each of them stands for
        a = p.sum(1)
        keep = (a > 1e-5) & (p.sum(1) ** 2 > 20 * (p ** 2).sum(1))                                    # at least twenty effective draws, or its covariance is noise
        m = (p[keep] @ th) / a[keep, None]
        S = np.stack([((th - c) * w[:, None]).T @ (th - c) / w.sum() for c, w in zip(m, p[keep])]) if keep.any() else None
        if S is None:
            break
        rest = ~keep                                                                                  # a component with too few draws keeps its place with a small weight
        old = q
        q = Mixture(np.concatenate([a[keep], np.full(rest.sum(), 0.002)]), np.concatenate([m, old.m[rest]]),
                    np.concatenate([1.2 * S + 1e-8 * np.eye(st.d), (old.L @ old.L.transpose(0, 2, 1))[rest]]))
    top, one, two, done = None, np.zeros(st.d + 1), np.zeros(st.d + 1), 0
    while done < last:
        n = min(CHUNK, last - done)
        th, lw, _ = weighted(st, t, q, n, rng)
        top = float(lw.max()) if top is None else top
        x = np.exp(lw - top)[:, None] * np.column_stack([np.ones(len(th)), th])
        one, two, done = one + x.sum(0), two + (x * x).sum(0), done + n
    mean = one / last
    se = np.sqrt((two / last - mean ** 2) / last) / mean
    return dict(log_integral=top + math.log(mean[0]), mean=mean[1:] / mean[0], relative_se=se, components=len(q.w), draws=last)


def repeated(st, t: int, ref: dict, n: int, repeats: int = 0, kind: str = "profile", clouds=None, tag: int = 0) -> dict:
    """The d + 1 integrals from repeated jump samples of n points, each over the reference's: means and standard errors."""
    repeats = repeats or REPEATS
    like, scale, x = Likelihood(st), np.array([1.0, *ref["mean"]]), []
    for r in range(repeats):
        s = jump.guided(like, t, n, np.random.default_rng([streams.TAG + 4, streams.LETTERS.index(st.family), st.d, st.seed, t, n, r, tag]), kind, clouds)
        v = np.exp(s.logv - ref["log_integral"])
        inside = v > 0
        x.append(np.concatenate([[v.sum()], v[inside] @ s.theta[inside]]) / scale)
    x = np.array(x)
    return dict(points=n, repeats=repeats, ratio=x.mean(0), se=x.std(0, ddof=1) / math.sqrt(repeats), sd=float(x[:, 0].std(ddof=1)))


def compute(cell: str, seed: int) -> dict:
    """The record of one batch."""
    t0, t = time.process_time(), dict(BATCHES)[seed]
    st = streams.make(cell[0], int(cell[1:]), seed)       # the study's design, whatever the launch's
    ref = reference(st, t, np.random.default_rng([streams.TAG + 5, streams.LETTERS.index(st.family), st.d, st.seed, t]))
    return dict(cell=cell, seed=seed, batch=t, integrals=["U L", *(f"theta_{k + 1} U L" for k in range(st.d))], reference=ref, samples=[repeated(st, t, ref, n) for n in POINTS],
                seconds=time.process_time() - t0, digest=st.digest)
