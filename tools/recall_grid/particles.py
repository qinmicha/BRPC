"""The particle filter of v5.17 and its sampling schemes (specification docs/notes/v517_spec.md, binding; derivations in the workdoc, section
"v5.17").

One model for every arm, dim_screen.ThetaPF's: theta_{s+1} | theta_s ~ T(theta_s, .) = (1 - h) N(theta_s, q^2) truncated to the box + h U(box),
the tempered batch likelihoods L_s with the adaptive noise scale, and the smoother (FFBSm) over the closed segments.  A step from batch s - 1 to s:
ancestors A_1 .. A_M from the weights W, then theta_i ~ T(theta_{A_i}, .), then the weights L_s(theta_i).
Schemes (what is drawn differently, never what is targeted):
  systematic   the existing filter's draws: u_i = (i + V) / M with one uniform V; every particle is redrawn by its own coin (probability h).
  ancestors    stratified ancestors: u_i = (i + V_i) / M with M independent uniforms.
  redraws      systematic ancestors; exactly K particles are redrawn, K = floor(M h + V) (so E K = M h), those of a random subset, at the
               stratified positions lo + (hi - lo) (k + V_k) / K, k = 0 .. K - 1, handed out in random order.  The Gaussian steps stay.
Both keep (A) E[number of particles with ancestor j | past] = M W_j and (B) theta_i | past, all ancestors ~ T(theta_{A_i}, .) for every single i.
(A) and (B) are all that is needed for E[(1/M) sum_i f(theta_i) | past] = sum_j W_j (T f)(theta_j), hence for an unbiased evidence prod_s
(1/M) sum_i L_s(theta_i): the particles need not be independent of each other.  Test: test_v517.t_schemes, t_evidence.
The scheme acts at every step of the history filter and of the query filters.  Start (stratified) and the draw from a borrowed prior (one
systematic draw over its components) are the existing ones in every arm.

Filter        ThetaPF with a scheme; close_segment = ThetaPF's, the transition matrix computed once per batch for every M (ThetaPF computes it
              twice above M = 2048).  Scheme systematic: ThetaPF bit for bit up to M = 2048.
Run           one filter over a segment, batch by batch: the draws and the arithmetic of dim_borrow.Borrow.run, without its extra diagnostics,
              and able to go on: first(tau, prior), next(s), next(s + 1) ... = Borrow.run(tau, t) for the last batch t, bit for bit."""
from __future__ import annotations

import math
import time
from typing import Optional

import numpy as np
from scipy.special import ndtr, ndtri

from calib.recall import borrow_rules as BR
from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D

SCHEMES = ("systematic", "ancestors", "redraws")
_T = {}                                          # one transition matrix, reused (134 MB at M = 4,096)


class Filter(D.ThetaPF):
    """The history filter, smoother and transition of an arm (module text); theta is one-dimensional."""

    def __init__(self, prob, S: dict, M: int, scheme: str, seed, data: Optional[list] = None):
        if scheme not in SCHEMES:
            raise ValueError(scheme)
        super().__init__(prob, prob.sigma_floor, "floor", q=S["q"], hazard=S["h"], M=M, seed=seed)
        self.scheme = scheme
        self.redrawn = np.zeros(0)               # where the last transition put its redrawn particles
        if data is not None:
            self.data = data                     # the stream's batches with their noise scales, shared by its arms

    def ancestors(self, w: np.ndarray, rng) -> np.ndarray:
        if self.scheme == "ancestors":
            return D.systematic_pos(w, (np.arange(len(w)) + rng.random(len(w))) / len(w))
        return D.systematic(w, len(w), rng.random())

    def move(self, th: np.ndarray, rng) -> np.ndarray:
        """One transition T of every particle: ThetaPF.move, the redraws as the scheme says."""
        M = len(th)
        u = rng.random((M, 1))
        if self.scheme == "redraws":
            k = int(math.floor(M * self.h + rng.random()))
            who, jump, v = rng.permutation(M)[:k], np.zeros((M, 1), bool), np.zeros((M, 1))
            jump[who], v[who, 0] = True, (np.arange(k) + rng.random(k)) / max(k, 1)
        else:
            jump = rng.random((M, 1)) < self.h
            v = rng.random((M, 1))
        lo, hi, q = self.lo[None, :], self.hi[None, :], self.q[None, :]
        a = ndtr((lo - th) / q)
        b = ndtr((hi - th) / q)
        new = np.clip(th + q * ndtri(a + u * (b - a)), lo, hi)
        v = lo + (hi - lo) * v
        self.redrawn = v[jump]
        return np.where(jump, v, new)

    def _transition(self, A: np.ndarray, B_: np.ndarray) -> np.ndarray:
        """ThetaPF.trans_pdf(A, B_), the same numbers, in one reused matrix."""
        M, q, lo, hi = len(A), self.q[0], self.lo[0], self.hi[0]
        if _T.get("M") != M:
            _T.clear()
            _T.update(M=M, d=np.empty((min(M, 512), M)), T=np.empty((M, M)))
        a = A[:, 0]
        c = (1.0 - self.h) / (q * D.SQRT2PI) / (ndtr((hi - a) / q) - ndtr((lo - a) / q))
        for i in range(0, M, 512):               # rows in blocks: the work stays in the cache
            g, r = _T["T"][i:i + 512], a[i:i + 512]
            d = _T["d"][:len(r)]
            np.subtract(B_[None, :, 0], r[:, None], out=d)
            d /= q
            np.multiply(d, -0.5, out=g)
            g *= d
            np.exp(g, out=g)
            g *= c[i:i + 512, None]
            g += self.h / (hi - lo)
        return _T["T"]

    def close_segment(self, s: int, e: int) -> None:
        t0, rng = time.perf_counter(), self.rng
        th = self._start(rng, self.M)
        F = [(th, D.norm_w(self.loglik(s, th)))]
        for b in range(s + 1, e + 1):
            th, w = F[-1]
            th = self.move(th[self.ancestors(w, rng)], rng)
            F.append((th, D.norm_w(self.loglik(b, th))))
        self.hist_ess.extend(D.ess(w) / self.M for _, w in F)
        ws = F[-1][1]
        self.smo[e] = (F[-1][0], ws)
        for b in range(e - 1, s - 1, -1):
            th, w = F[b - s]
            T = self._transition(th, F[b + 1 - s][0])
            ws = w * (T @ (ws / (w @ T)))
            ws = ws / ws.sum()
            self.smo[b] = (th, ws)
        self.seconds += time.perf_counter() - t0


class Run:
    """One query filter (module text).  seed: of its generator (dim_borrow: (seed, stream number, batch of the query, 712))."""

    def __init__(self, pf: Filter, seed):
        self.pf, self.rng, self.steps, self.redrawn = pf, np.random.default_rng(seed), [], np.zeros(0)

    def first(self, tau: int, sel, wf: float) -> "Run":
        """The particles from the prior (1 - wf) sum_j w_j s_{a_j} + wf U(box), sel = (a, w), or from U(box) (sel None), weighted by batch
        tau: the first likelihood once per distinct particle, as dim_borrow."""
        pf = self.pf
        th, keys = pf.prior_sample(*(sel or ([], [])), wf, sel is None, pf.M, self.rng, return_keys=True)
        _, one, inv = np.unique(keys, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        ll = pf.loglik(tau, th[one])
        n = np.bincount(inv, minlength=len(one)).astype(float)
        self.steps.append((BR.log_value(ll, n / n.sum()),))
        self.th, self.w = th, D.norm_w(ll[inv])
        return self

    def next(self, s: int) -> "Run":
        """Resample, move, weight by batch s."""
        pf = self.pf
        self.th = pf.move(self.th[pf.ancestors(self.w, self.rng)], self.rng)
        self.redrawn = pf.redrawn
        ll = pf.loglik(s, self.th)
        self.steps.append((BR.log_value(ll),))
        self.w = D.norm_w(ll)
        return self

    def upto(self, tau: int, t: int, sel, wf: float) -> "Run":
        self.first(tau, sel, wf)
        for s in range(tau + 1, t + 1):
            self.next(s)
        return self

    def stats(self) -> tuple:
        """(mean, sd, 2.5 % and 97.5 % quantiles) in the filter's unit: the weighted mean, dim_borrow.wquantile."""
        x, w = self.th[:, 0], self.w
        lo, hi = B.wquantile(x, w, (0.025, 0.975))
        return float((w @ self.th)[0]), math.sqrt(float(w @ (x - w @ x) ** 2)), float(lo), float(hi)

    def ess(self) -> float:
        return D.ess(self.w) / len(self.w)


def lam(rec: Run, loc: Run) -> float:
    """v5.8's evidence of a borrowing run against the flat one over the same batches: Z(R) / (Z(R) + Z(U)) (dim_borrow.lam_after)."""
    return B.lam_after(rec.steps, loc.steps, "log", 0.0, log_odds=True)
