"""Standing rows, round 2: the theta step.  Nothing of the repository is changed; its guided importance sampler (tools/recall_multi/jump.py) is used as it is, on a likelihood object of my own.

    Rows     L(theta) = exp(-sum_i w_i (y_i - f(x_i, theta))^2 / (2 s2)) [x N(theta; m, C) x volume of the box], for any set of rows, with row weights and, if wanted, a normal prior.
             With the prior the sample's evidence is  int exp(-SSE / 2 s2) N(theta; m, C) d theta  over the box; without it  int U exp(-SSE / 2 s2):  the two are comparable, both are marginal
             likelihoods of the same rows up to the same constant.
    sample   the guided sample of such a likelihood: (points, normalised weights, log evidence)."""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp

from tools.recall_multi.jump import guided
from tools.recall_multi.model import Likelihood

POINTS = 1024


class Rows(Likelihood):
    def __init__(self, fam, X, Y, s2: float, w=None, prior=None):
        self.fam, self.lo, self.hi, self.d = fam, fam.lo, fam.hi, fam.dth
        self.log_volume = float(np.log(self.hi - self.lo).sum())
        self.X, self.Y, self.s2 = np.asarray(X, float).reshape(-1, fam.dx), np.asarray(Y, float).ravel(), float(s2)
        self.w = np.ones(len(self.Y)) if w is None else np.asarray(w, float)
        self.rw, self.st, self.prior = np.sqrt(self.w), SimpleNamespace(s2=[self.s2]), prior is not None
        if self.prior:
            self.m, C = np.asarray(prior[0], float), np.asarray(prior[1], float)
            self.A = np.linalg.inv(C)
            self.L = np.linalg.cholesky(self.A)                                                      # A = L L'
            self.c0 = -0.5 * (self.d * math.log(2.0 * math.pi) + np.linalg.slogdet(C)[1]) + self.log_volume

    def count(self, t, what, k) -> None:
        pass

    def log(self, t: int, th: np.ndarray) -> np.ndarray:
        if len(self.Y):
            r = (self.Y.astype(np.float32)[None, :] - self.fam.ysim32(self.X, th)) * self.rw.astype(np.float32)[None, :]
            out = -0.5 * (r * r).sum(1, dtype=np.float64) / self.s2
        else:
            out = np.zeros(len(th))
        if self.prior:
            e = th - self.m
            out = out - 0.5 * np.einsum("ni,ij,nj->n", e, self.A, e) + self.c0
        return out

    def residuals(self, t: int, th: np.ndarray) -> tuple:
        r, J = (self.Y[None, :] - self.fam.ysim(self.X, th)) * self.rw[None, :], self.fam.jacobian(self.X, th) * self.rw[None, :, None]
        if self.prior:
            s = math.sqrt(self.s2)
            r = np.concatenate([r, s * (self.m - th) @ self.L], 1)
            J = np.concatenate([J, np.broadcast_to(s * self.L.T, (len(th), self.d, self.d))], 1)
        return r, J

    def profiles(self, t: int, centres: np.ndarray, cells: int) -> np.ndarray:
        d, w = self.d, self.w
        mid = self.lo[0] + (self.hi[0] - self.lo[0]) * (np.arange(cells) + 0.5) / cells
        table, trend = self.fam.parts(self.X, mid)
        own = self.fam.own_parts(self.X, centres)
        rest = (self.Y - trend)[None, :] - own.sum(1)
        out = np.empty((len(centres), d, cells))
        for k in range(d):
            r = rest + own[:, k]
            out[:, k] = (r * r * w[None, :]).sum(1)[:, None] - 2.0 * (r * w[None, :]) @ table[k].T + ((table[k] ** 2) @ w)[None, :]
        out = -0.5 * out / self.s2
        if self.prior:
            e = centres - self.m
            Ae, base = e @ self.A, np.einsum("ni,ij,nj->n", e, self.A, e)
            for k in range(d):
                u = mid[None, :] - centres[:, k, None]
                out[:, k] -= 0.5 * (base[:, None] + 2.0 * u * Ae[:, k, None] + u * u * self.A[k, k])
        return out


def sample(fam, X, Y, s2: float, rng, w=None, prior=None, n: int = POINTS) -> tuple:
    """(theta [n, d], weights [n] summing to 1, log evidence) of the guided sample of Rows(..)."""
    s = guided(Rows(fam, X, Y, s2, w, prior), 0, n, rng)
    z = float(logsumexp(s.logv))
    return s.theta, np.exp(s.logv - z), z


def moments(th: np.ndarray, w: np.ndarray) -> tuple:
    m = w @ th
    e = th - m
    return m, (e * w[:, None]).T @ e


def best_fit(fam, X, Y, th: np.ndarray, w: np.ndarray, rows_w=None, steps: int = 8) -> float:
    """Smallest weighted SSE found by Gauss-Newton with halved steps from the sample's best point."""
    rw = np.ones(len(Y)) if rows_w is None else np.sqrt(rows_w)
    sse = (((Y[None, :] - fam.ysim(X, th)) * rw[None, :]) ** 2).sum(1)
    at = th[int(np.argmin(sse))].copy()
    e = (Y - fam.ysim(X, at[None])[0]) * rw
    for _ in range(steps):
        J, step = fam.jacobian(X, at[None])[0] * rw[:, None], 1.0
        full = np.linalg.lstsq(J, e, rcond=None)[0]
        while step > 1e-3:
            new = np.clip(at + step * full, fam.lo, fam.hi)
            e2 = (Y - fam.ysim(X, new[None])[0]) * rw
            if e2 @ e2 < e @ e:
                at, e = new, e2
                break
            step /= 2.0
        else:
            break
    return float(e @ e)
