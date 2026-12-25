"""Exact filters of the stated model (docs/notes/v524_derivation.md, section 9): what the particle arms are measured against.

    Grid        tensor grid, up to three parameters, trapezoid masses, any jump law given as masses on the grid
    Factorised  the factorised family in any dimension: a mixture over the time of the last jump of products of one-dimensional grid laws

Both return the posterior means [batches, d] and the log evidence of every batch [batches], with the same likelihood (float64) as the particle arms."""
from __future__ import annotations

import math
from typing import Callable, Optional, Sequence

import numpy as np
from scipy.special import logsumexp

from .model import H, Q

POINTS = 97                                              # per axis at d = 3


def axis(points: int, lo: float, hi: float) -> tuple:
    """(grid, masses of the uniform law, transition matrix of the small motion) of one coordinate."""
    x, c = np.linspace(lo, hi, points), np.ones(points)
    c[[0, -1]] = 0.5
    K = np.exp(-0.5 * ((x[:, None] - x[None, :]) / (Q * (hi - lo))) ** 2) * c
    return x, c / c.sum(), K / K.sum(1, keepdims=True)


class Grid:
    def __init__(self, st, points: int = POINTS, h: float = H):
        if st.d > 3:
            raise ValueError("a tensor grid is for at most three parameters")
        self.st, self.G, self.d, self.h = st, points, st.d, h
        self.x, self.u1, self.K = axis(points, st.fam.lo[0], st.fam.hi[0])
        self.u = self.product([self.u1] * self.d)

    @staticmethod
    def product(laws: Sequence[np.ndarray]) -> np.ndarray:
        out = laws[0]
        for v in laws[1:]:
            out = np.multiply.outer(out, v)
        return out

    def loglik(self, t: int) -> np.ndarray:
        """log L_t on the grid.  y_sim is a sum over the coordinates, so SSE is a sum of terms with at most two of them."""
        P, trend = self.st.fam.parts(self.st.X[t], self.x)
        r = self.st.Y[t] - trend
        one = [(p * p).sum(1) - 2.0 * p @ r for p in P]
        shape = lambda a, *ks: a.reshape([self.G if k in ks else 1 for k in range(self.d)])
        sse = np.full([self.G] * self.d, float(r @ r))
        for k in range(self.d):
            sse += shape(one[k], k)
            for j in range(k):
                sse += shape(2.0 * P[j] @ P[k].T, j, k)
        return -0.5 * sse / self.st.s2[t]

    def moved(self, p: np.ndarray) -> np.ndarray:
        for a in range(self.d):
            p = np.moveaxis(np.moveaxis(p, a, -1) @ self.K, -1, a)
        return p

    def mean(self, p: np.ndarray) -> np.ndarray:
        return np.array([p.sum(tuple(k for k in range(self.d) if k != a)) @ self.x for a in range(self.d)])

    def cloud_law(self, clouds: Sequence[np.ndarray]) -> np.ndarray:
        """Masses of M = the equal mixture of the clouds, every atom moved once by K."""
        c = np.where(np.isin(np.arange(self.G), (0, self.G - 1)), 0.5, 1.0)
        out = np.zeros_like(self.u)
        for cloud in clouds:
            for a in cloud:
                k = [np.exp(-0.5 * ((self.x - v) / (Q * (self.x[-1] - self.x[0]))) ** 2) * c for v in a]
                out += self.product([v / v.sum() for v in k]) / (len(clouds) * len(cloud))
        return out

    def run(self, restart: Optional[np.ndarray] = None, jump: Optional[Callable] = None) -> tuple:
        """restart [batches]: True where the law starts again from U.  jump(t): the masses of J_t, None = U."""
        means, lz, p = [], [], None
        for t in range(len(self.st.X)):
            if p is None or (restart is not None and restart[t]):
                p = self.u
            else:
                p = (1.0 - self.h) * self.moved(p) + self.h * (self.u if jump is None else jump(t))
            l = self.loglik(t)
            top = l.max()
            p = p * np.exp(l - top)
            s = p.sum()
            p = p / s
            means.append(self.mean(p))
            lz.append(math.log(s) + top)
        return np.array(means), np.array(lz)

    def jump_evidence(self, t: int) -> float:
        """log B_t = log int U L_t."""
        l = self.loglik(t)
        return math.log((self.u * np.exp(l - l.max())).sum()) + float(l.max())


class Factorised:
    """Components lighter than exp(-45) of the total are dropped: an error below 1e-18 per batch."""

    def __init__(self, st, points: int = 1201, h: float = H):
        if st.fam.letter != "factorised":
            raise ValueError("this filter is exact for the factorised family only")
        self.st, self.h, self.d = st, h, st.d
        self.x, self.u1, self.K = axis(points, st.fam.lo[0], st.fam.hi[0])

    def loglik(self, t: int) -> np.ndarray:
        """[d, points]: the log likelihood of every coordinate from its own rows."""
        X, out = self.st.X[t], np.zeros((self.d, len(self.x)))
        for k in range(self.d):
            v = X[:, k] != 0
            r = self.st.Y[t][v][None, :] - np.sin(5.0 * self.x[:, None] * X[v, k][None, :]) - 5.0 * X[v, k][None, :]
            out[k] = -0.5 * (r * r).sum(1) / self.st.s2[t]
        return out

    def run(self, restart: Optional[np.ndarray] = None) -> tuple:
        means, lz, parts, total = [], [], [], 0.0        # parts: (laws [d, points], log mass) of every time of the last jump
        for t in range(len(self.st.X)):
            l = self.loglik(t)
            top = l.max(1, keepdims=True)
            e, new = np.exp(l - top), []
            start = t == 0 or (restart is not None and restart[t])
            old = [] if start else [((p @ self.K) * e, m + math.log(1.0 - self.h)) for p, m in parts]
            for p, m in [*old, (self.u1[None, :] * e, total + (0.0 if start else math.log(self.h)))]:
                s = p.sum(1)
                new.append((p / s[:, None], m + float(np.log(s).sum() + top.sum())))
            now = float(logsumexp([m for _, m in new]))
            parts = [(p, m) for p, m in new if m > now - 45.0]
            w = np.exp(np.array([m for _, m in parts]) - now)
            means.append(sum(a * (p @ self.x) for a, (p, _) in zip(w, parts)) / w.sum())
            lz.append(now - total)
            total = now
        return np.array(means), np.array(lz)

    def jump_evidence(self, t: int) -> float:
        l = self.loglik(t)
        top = l.max(1, keepdims=True)
        return float((np.log((self.u1[None, :] * np.exp(l - top)).sum(1)) + top[:, 0]).sum())
