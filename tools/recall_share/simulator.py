"""The second simulator family (docs/notes/v540_spec.md, The simulator): eight inputs on [0, 1], five parameters on [0, 3], written for v5.40 without any part of the first one (AddSinFamily).

    u = 2.6 exp(-t3 x3 (0.5 + x4)) sin(3 t1 x1 + 2 t2 x2)        a wave whose phase two parameters share, damped by a third
    v = sin(3 t4 x5 - 2.5 t5 x6)                                 a second wave, undamped, whose phase is a difference
    f(x, t) = u + (0.8 + x7) v + 0.5 x8 u v                      the waves add up and interfere
Inputs multiply each other and every pair of parameters interacts, so nothing here is additive in theta: the tables of one parameter's parts that the first family offers do not exist, and the
filter's proposal that needs them cannot be used (arms.py).

Error: the process is f + delta, delta(x, t) = G(x, t) - its projection on the tangent of f at t, G a Gaussian process in x and t TOGETHER, drawn as FEATURES random cosines (squared exponential,
lengths LENGTH_X and LENGTH_T, mean square SIZE).  The projection makes the generating theta a stationary point of the least-squares fit; `margin` of v5.33 then looks for a rival basin."""
from __future__ import annotations

import math

import numpy as np

from calib.recall.dim_screen import sobol
from tools.recall_range import streams as R
from tools.recall_shared.shared import Search

INPUTS, D, BOX = 8, 5, 3.0
SIZE, LENGTH_X, LENGTH_T, FEATURES = 0.10, 0.75, 2.0, 512
REFERENCE = 3000                                         # rows of the projection
STARTS, BEST, STEPS = 512, 32, 40                        # of the least SSE of a batch, for the noise rule
PART = 8192                                              # parameter vectors a call works on at a time: it stays in the processor's cache


class Coupled:
    letter, dth, dx = "coupled", D, INPUTS
    lo, hi = np.zeros(D), np.full(D, BOX)

    def values(self, X, TH) -> tuple:
        """(damping, the two phases), in the type of TH."""
        t, x = [TH[:, k, None] for k in range(D)], X.T
        return np.exp(-t[2] * (x[2] * (0.5 + x[3]))), t[0] * (3.0 * x[0]) + t[1] * (2.0 * x[1]), t[3] * (3.0 * x[4]) - t[4] * (2.5 * x[5])

    def through(self, X, TH) -> np.ndarray:
        out = np.empty((len(TH), len(X)), TH.dtype)
        for i in range(0, len(TH), PART):
            damping, p, q = self.values(X, TH[i:i + PART])
            u, v = 2.6 * damping * np.sin(p), np.sin(q)
            out[i:i + PART] = u + (0.8 + X[:, 6] + 0.5 * X[:, 7] * u) * v
        return out

    def ysim(self, X, TH) -> np.ndarray:
        """[M, N]"""
        return self.through(np.asarray(X, float), np.asarray(TH, float).reshape(-1, D))

    def ysim32(self, X, TH) -> np.ndarray:
        return self.through(np.asarray(X, np.float32), np.asarray(TH, np.float32).reshape(-1, D))

    def jacobian(self, X, TH) -> np.ndarray:
        """[M, N, d]"""
        X, TH = np.asarray(X, float), np.asarray(TH, float).reshape(-1, D)
        damping, p, q = self.values(X, TH)
        x, u, v = X.T, 2.6 * damping * np.sin(p), np.sin(q)
        by_u, by_v = 1.0 + 0.5 * x[7] * v, 0.8 + x[6] + 0.5 * x[7] * u
        by_p, by_q = by_u * 2.6 * damping * np.cos(p), by_v * np.cos(q)
        return np.stack([by_p * 3.0 * x[0], by_p * 2.0 * x[1], -by_u * u * x[2] * (0.5 + x[3]), by_q * 3.0 * x[4], -by_q * 2.5 * x[5]], 2)

    def min_sse(self, X, y) -> float:
        """Least SSE of a batch: Levenberg-Marquardt from the best BEST of STARTS places; calib/recall/dim_screen.py: min_sse asks a simulator for it first."""
        y, th = np.asarray(y, float).reshape(-1), BOX * sobol(D, STARTS, 540)
        th = th[np.argsort(((y[None] - self.ysim(X, th)) ** 2).sum(1), kind="stable")[:BEST]]
        e, J, damp = y[None] - self.ysim(X, th), self.jacobian(X, th), np.full(BEST, 1e-2)
        s = (e * e).sum(1)
        for _ in range(STEPS):
            A = np.einsum("mnk,mnl->mkl", J, J)
            A += (damp[:, None] * (1e-6 + np.einsum("mkk->mk", A)))[:, :, None] * np.eye(D)
            new = np.clip(th + np.linalg.solve(A, np.einsum("mnk,mn->mk", J, e)[:, :, None])[:, :, 0], self.lo, self.hi)
            e2 = y[None] - self.ysim(X, new)
            s2 = (e2 * e2).sum(1)
            ok = s2 < s
            th[ok], e[ok], s[ok], damp = new[ok], e2[ok], s2[ok], np.where(ok, damp / 3.0, damp * 4.0)
            J = self.jacobian(X, th)
        return float(s.min())


class Truth:
    """The process of one stream.  It has the names that v5.33's screens ask for: fam, X, search, delta, and a call."""

    def __init__(self, key: tuple, size: float = SIZE):
        gen = lambda k: np.random.default_rng([*key, k])
        self.fam, self.kept, r = Coupled(), {}, gen(1)
        self.w, self.v, self.u = r.standard_normal((FEATURES, INPUTS)) / LENGTH_X, r.standard_normal((FEATURES, D)) / LENGTH_T, r.uniform(0.0, 2.0 * np.pi, FEATURES)
        self.a = r.standard_normal(FEATURES) * math.sqrt(2.0 * size / FEATURES)
        self.X, self.search = gen(2).random((REFERENCE, INPUTS)), Search(self.fam)

    def raw(self, X, th: np.ndarray) -> np.ndarray:
        return np.cos(X @ self.w.T + self.v @ th + self.u) @ self.a

    def delta(self, X, th: np.ndarray) -> np.ndarray:
        k = th.tobytes()
        if k not in self.kept:
            J = self.fam.jacobian(self.X, th[None])[0]
            self.kept[k] = np.linalg.solve(J.T @ J, J.T @ self.raw(self.X, th))
        return self.raw(X, th) - self.fam.jacobian(X, th[None])[0] @ self.kept[k]

    def __call__(self, X, th: np.ndarray) -> np.ndarray:
        return self.fam.ysim(X, th)[0] + self.delta(X, th)


def identified(truth: Truth, th: np.ndarray) -> bool:
    """v5.33's screen: no basin farther than 0.15 away whose misfit, all coordinates refitted, is within 20 % of the generating theta's.  v5.27's other rule needs additive tables and asks less: it moves one
    coordinate at a time."""
    return R.margin(truth, th) >= R.S5.GAP
