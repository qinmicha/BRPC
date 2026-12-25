"""The restart and the two memory variants of the independent review (docs/notes/v524_spec.md, arms R1, V1, V2).

Everything between the two marks is the review's own code, copied unchanged; its streams, scores and command line are left out.  Its arms used here:
    reset+birth         R1  the change points are given: a tempered sequential Monte Carlo run from the prior at each of them
    memory+birth:0.5    V1  stored regimes in half of the jump share, a tempered birth only when the best particle explains the batch badly
    memory+sbirth:0.5   V2  the same with a small tempered birth in every batch
NOISE cancels in the birth trigger (best SSE / rows > 2 s_t^2 whatever its value), so it is not touched.  The review jitters by 0.05 = Q (hi - lo) on this box."""
from __future__ import annotations

import numpy as np
from scipy.special import logsumexp, ndtr, ndtri

H, Q, NOISE = 0.02, 0.05, 0.2


# ---- the review's code begins
def gauss(th, lo, hi, rng):
    a = ndtr((lo - th) / Q); b = ndtr((hi - th) / Q)
    return np.clip(th + Q * ndtri(a + rng.random(th.shape) * (b - a)), lo, hi)


def lhs(M, lo, hi, rng):
    return np.stack([lo[k] + (hi[k] - lo[k]) * (rng.permutation(M) + rng.random(M)) / M for k in range(len(lo))], 1)


def resample(w, M, rng):
    c = np.cumsum(w); c /= c[-1]
    return np.minimum(np.searchsorted(c, (rng.random() + np.arange(M)) / M), len(w) - 1)


def tempered(ll, M, lo, hi, rng, n_mcmc=3):
    """Adaptive tempered SMC from U(box) to U(box) L: particles (equal weights), log evidence, likelihood evaluations."""
    d = len(lo)
    th = lhs(M, lo, hi, rng); l = ll(th); nev = M; beta = 0.0; logZ = 0.0; scale = 1.0
    while beta < 1.0:
        def ess(b):
            w = (b - beta) * l
            return np.exp(2 * logsumexp(w) - logsumexp(2 * w))
        if ess(1.0) >= M / 2:
            nb = 1.0
        else:
            a, c = beta, 1.0
            for _ in range(40):
                m = 0.5 * (a + c)
                if ess(m) < M / 2: c = m
                else: a = m
            nb = max(a, beta + 1e-9)
        w = (nb - beta) * l
        logZ += logsumexp(w) - np.log(M)
        p = np.exp(w - logsumexp(w))
        mu = p @ th
        C = (th - mu).T @ ((th - mu) * p[:, None]) + 1e-12 * np.eye(d)
        i = resample(p, M, rng); th, l = th[i], l[i]; beta = nb
        Lc = np.linalg.cholesky(C)
        for _ in range(n_mcmc):
            pr = th + scale * (2.38 / np.sqrt(d)) * rng.standard_normal((M, d)) @ Lc.T
            ok = ((pr >= lo) & (pr <= hi)).all(1)
            lp = np.full(M, -np.inf); lp[ok] = ll(pr[ok]); nev += int(ok.sum())
            acc = np.log(rng.random(M)) < beta * (lp - l)
            th = np.where(acc[:, None], pr, th); l = np.where(acc, lp, l)
            scale = float(np.clip(scale * np.exp(acc.mean() - 0.25), 0.05, 3.0))
    return th, logZ, nev


class Memory:
    def __init__(self, tol=0.15, cap=24):
        self.clouds, self.tol, self.cap = [], tol, cap

    def store(self, th):
        m = th.mean(0)
        self.clouds = [c for c in self.clouds if np.abs(c.mean(0) - m).max() > self.tol]
        self.clouds.append(th.copy())
        self.clouds = self.clouds[-self.cap:]

    def draw(self, n, lo, hi, rng):
        k = rng.integers(len(self.clouds), size=n)
        th = np.stack([self.clouds[j][rng.integers(len(self.clouds[j]))] for j in k])
        return gauss(th, lo, hi, rng)


def run(arm, lls, lo, hi, changes, M, rng, N_rows):
    kind = arm.split(":")[0]
    p = float(arm.split(":")[1]) if ":" in arm else None
    d = len(lo)
    th, w, est, nev, mem, post_prev, n_birth = None, None, [], 0, Memory(), None, 0
    for t, ll in enumerate(lls):
        if th is None or (kind == "reset+birth" and t in changes):
            th, _, n = tempered(ll, M, lo, hi, rng); nev += n; w = np.full(M, 1.0 / M)
        elif kind == "reset+birth":
            th = gauss(th[resample(w, M, rng)], lo, hi, rng); l = ll(th); nev += M; w = np.exp(l - logsumexp(l))
        else:
            base = th[resample(w, M, rng)]                       # the posterior before this batch (equal weights)
            th = gauss(base, lo, hi, rng)
            if kind == "coord":
                j = rng.random(th.shape) < H
                th = np.where(j, lo + (hi - lo) * rng.random(th.shape), th); l = ll(th); nev += M; lw = l
            elif kind == "blind":
                j = rng.random((M, 1)) < H
                th = np.where(j, lo + (hi - lo) * rng.random(th.shape), th); l = ll(th); nev += M; lw = l
            elif kind == "alloc":
                k = int(M * p); i = rng.permutation(M)[:k]
                th[i] = lhs(k, lo, hi, rng); l = ll(th); nev += M
                lw = l + np.log((1 - H) / (1 - p)); lw[i] = l[i] + np.log(H / p)
            elif kind == "birth":
                l = ll(th); nev += M
                nb, zb, n = tempered(ll, M // 2, lo, hi, rng); nev += n
                lw = np.r_[l + np.log((1 - H) / M), np.full(M // 2, np.log(H) + zb - np.log(M // 2))]
                th = np.r_[th, nb]
            elif kind in ("memory", "memory+birth", "memory+sbirth"):
                k = int(M * p); i = rng.permutation(M)[:k]
                has = len(mem.clouds) > 0
                ku = k // 2 if has else k
                iu, im = i[:ku], i[ku:]
                th[iu] = lhs(ku, lo, hi, rng)
                if has:
                    th[im] = mem.draw(len(im), lo, hi, rng)
                l = ll(th); nev += M
                lw = l + np.log((1 - H) / (1 - p))
                lw[iu] = l[iu] + np.log(H * (0.5 if has else 1.0) / (ku / M))
                if has:
                    lw[im] = l[im] + np.log(H * 0.5 / (len(im) / M))
                jump = np.zeros(M, bool); jump[i] = True
                small = kind == "memory+sbirth"                 # a small tempered birth (M / 8 particles) at EVERY batch: no trigger at all
                if small or (kind == "memory+birth" and (-2.0 * l.max() * NOISE ** 2 / N_rows) > 2.0 * NOISE ** 2):      # best particle's SSE / N > 2 sigma^2
                    Mb = M // 8 if small else M // 2
                    nb, zb, n = tempered(ll, Mb, lo, hi, rng); nev += n; n_birth += 1
                    # the uniform part of the jump prior is now represented by the birth particles instead of the blind draws
                    lw[iu] = -np.inf
                    lw = np.r_[lw - np.log(M), np.full(Mb, np.log(H * (0.5 if has else 1.0)) + zb - np.log(Mb))]
                    th = np.r_[th, nb]; jump = np.r_[jump, np.ones(Mb, bool)]
                wj = np.exp(lw - logsumexp(lw))
                if wj[jump].sum() > 0.5:
                    mem.store(base)
            w = np.exp(lw - logsumexp(lw))
        est.append(w @ th)
    return np.array(est), nev / len(lls), n_birth
# ---- the review's code ends


PARTICLES = 2048
ARMS = dict(R1="reset+birth", V1="memory+birth:0.5", V2="memory+sbirth:0.5")


def estimate(st, name: str, like, rng) -> tuple:
    """(posterior means [batches, d], tempered births) of one of the ARMS on a stream; like (model.Likelihood) counts its simulator calls."""
    lls = [lambda th, t=t: like.log(t, th) for t in range(len(st.X))]
    est, _, births = run(ARMS[name], lls, st.fam.lo, st.fam.hi, {0, *np.flatnonzero(st.change)}, PARTICLES, rng, st.Y.shape[1])
    return est, births
