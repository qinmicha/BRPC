"""The forecast of a batch's responses, v5.29's borrowed discrepancy when theta may move (docs/notes/v531_spec.md, "Forecast").  It changes no estimate of theta.

    simulator   sum_b P(b) f_b, f_b = the simulator's mean over the law of theta for the coming batch, the particles with q > 0 moved once by K_q
    own         sum_b P(b) (f_b + GP on the residuals of the regime's own rows), a residual taken along every particle's own path
    recall      sum_b P(b) (f_b + sum_k P(k | b) GP on the own rows and the rows of store k + (1 - sum_k P(k | b)) the own GP),  P(k | b) = mean of (m / K) S_k / J_b at theta AT BIRTH
    recall iso  recall with the best isotropic kernel in place of the best kernel

A STORE's rows.  Row u of a closed regime: pi_u = the share of q = 0 in the mass, after its last batch, of the particles that were there in batch u.  Residual = y - pi_u f(x_u, theta at the birth
of the present regime) - (1 - pi_u) (mean path of the particles with q > 0 that were there).  A batch that nobody covers is left out: no response is ever made up.
KERNEL.  Marginal likelihood, the variance integrated out, of the residuals along the paths: of the last LAST closures, chosen again when the newest closure is another one; before the first
closure of the longest own segment, in the batches 1, 1 + EVERY, 1 + 2 EVERY ..  Stores play no part, so m = 0 has the same rule."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from scipy.linalg import cho_factor, cho_solve

from .filters import BOX, WINDOW, State, cloud_density, walk

ISOTROPIC, ADDITIVE, NUGGETS = (0.5, 1.0, 2.0, 4.0), (0.075, 0.15, 0.3, 0.6, 1.2), (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)
A0, B0 = 1.0, 0.01                                        # inverse gamma prior of the variance
LAST, EVERY = 4, 3
LIGHT = 1e-9                                             # particles below this weight are not evaluated; the mean response is over the others, renormalised
BIRTH, STORE = 0.01, 1e-3                                 # least masses of a birth batch and of a store that are served
NAMES = ("simulator", "own", "recall", "recall iso")


class Kernel(NamedTuple):
    form: str                                             # isotropic | additive
    length: float
    nugget: float

    def __call__(self, A: np.ndarray, B: np.ndarray) -> np.ndarray:
        return correlation(self.form, self.length, A, B)


def correlation(form: str, length: float, A: np.ndarray, B: np.ndarray) -> np.ndarray:
    if form == "isotropic":
        return np.exp(-0.5 * np.maximum((A * A).sum(1)[:, None] + (B * B).sum(1)[None] - 2.0 * A @ B.T, 0.0) / length ** 2)
    return sum(np.exp(-0.5 * (A[:, j, None] - B[None, :, j]) ** 2 / length ** 2) for j in range(A.shape[1])) / A.shape[1]


def evidence(C: np.ndarray, r: np.ndarray) -> float:
    """log marginal likelihood of r ~ N(0, tau^2 C), 1 / tau^2 ~ Gamma(A0, B0), without the terms that are the same for every C."""
    f = cho_factor(C, lower=True)
    return -float(np.log(np.diag(f[0])).sum()) - (A0 + 0.5 * len(r)) * math.log(B0 + 0.5 * float(r @ cho_solve(f, r)))


def choose(sets) -> tuple:
    """(the best kernel, the best isotropic one) for these [(X, residuals)]; the first of equals."""
    found = []
    for form, lengths in (("isotropic", ISOTROPIC), ("additive", ADDITIVE)):
        for l in lengths:
            C = [correlation(form, l, X, X) for X, _ in sets]
            found += [(sum(evidence(c + g * np.eye(len(r)), r) for c, (_, r) in zip(C, sets)), Kernel(form, l, g)) for g in NUGGETS]
    top = lambda v: max(v, key=lambda q: q[0])[1]
    return top(found), top([v for v in found if v[1].form == "isotropic"])


def gp(kernel: Kernel, X: np.ndarray, r: np.ndarray, new: np.ndarray) -> np.ndarray:
    if not len(r):
        return np.zeros(len(new))
    C = kernel(X, X)
    C[np.diag_indices(len(C))] += kernel.nugget
    return kernel(new, X) @ cho_solve(cho_factor(C, lower=True, overwrite_a=True), r)


def flat(st, first: int, last: int) -> tuple:
    return st.X[first:last + 1].reshape(-1, st.X.shape[2]), st.Y[first:last + 1]


def along(st, c) -> tuple:
    """(X, residuals along the paths of everybody) of a closure, for the kernel."""
    X, Y = flat(st, *c.rows)
    f, mass = c.paths.total
    there = np.repeat(mass > 0, Y.shape[1])
    return X[there], (Y - f).ravel()[there]


def borrowed(st, c, f0: np.ndarray) -> tuple:
    """(X, residuals) of a closure's rows for a regime whose theta at birth gives them the responses f0 [batches, rows] (module text, A STORE's rows)."""
    X, Y = flat(st, *c.rows)
    mass = c.paths.mass
    s = mass.sum(0)
    ok = s > 0
    still = (mass[0, ok] / s[ok])[:, None]
    return X.reshape(len(ok), -1, X.shape[1])[ok].reshape(-1, X.shape[1]), (Y[ok] - still * f0[ok] - (1.0 - still) * c.paths.f[1, ok]).ravel()


class Forecaster:
    def __init__(self):
        self.kernels, self.seen, self.log = None, None, []

    def learn(self, st, t: int, S: State, own: list) -> None:
        newest = (S.closed[-1].first, S.closed[-1].last) if S.closed else None
        if self.kernels is None or newest != self.seen or (newest is None and t % EVERY == 1):
            self.kernels = choose([along(st, c) for c in S.closed[-LAST:]] if S.closed else [max(own, key=lambda v: len(v[1]))])
            self.seen = newest
            self.log.append((t, newest, tuple(self.kernels[0])))

    def __call__(self, st, t: int, S: State) -> dict:
        new, x, live = st.X[t], S.theta.copy(), S.w > LIGHT
        for j in range(1, len(S.scales)):
            of = S.k == j
            if of.any():
                x[of] = walk(S.theta[of], S.scales[j] * BOX, S.rng)
        mass = np.bincount(S.born, S.w)
        births = np.flatnonzero(mass > BIRTH)
        if not len(births):                              # no birth has BIRTH of the mass: the heaviest one
            births = np.array([mass.argmax()])
        f = np.zeros((len(x), len(new)))
        f[live] = st.fam.ysim32(new, x[live])
        parts = []
        for b in births:
            of = np.flatnonzero(S.born == b)
            v, n = S.w[of] / S.w[of].sum(), min(t - b, WINDOW)
            path = (v @ S.now[of])[None]
            if n > 1:                                     # who was born before batch t - 1 has come through the stay part: all have a path
                path = np.concatenate([(v @ S.F[of][:, -(n - 1):].reshape(len(of), -1)).reshape(n - 1, -1), path])
            X, Y = flat(st, t - n, t - 1)
            heavy = v * live[of]                          # f is there for the live ones alone: their weights sum to 1 in the mean response
            parts.append((b, of, v, heavy @ f[of] / heavy.sum(), X, (Y - path).ravel()))
        self.learn(st, t, S, [(p[4], p[5]) for p in parts])
        out, total = {k: np.zeros(len(new)) for k in NAMES}, mass[births].sum()
        for b, of, v, mean, X, r in parts:
            W = mass[b] / total
            own = {k: gp(k, X, r, new) for k in {*self.kernels}}
            back = self.returned(st, S, b, of, v)
            out["simulator"] += W * mean
            out["own"] += W * (mean + own[self.kernels[0]])
            for name, k in zip(("recall", "recall iso"), self.kernels):
                g = (1.0 - sum(p for p, _, _ in back)) * own[k]
                for p, Xs, rs in back:
                    g = g + p * gp(k, np.concatenate([X, Xs]), np.concatenate([r, rs]), new)
                out[name] += W * (mean + g)
        return out

    @staticmethod
    def returned(st, S: State, b: int, of: np.ndarray, v: np.ndarray) -> list:
        """[(P(k | b), X, residuals)] of the stores that J_b was made of."""
        clouds, stores = S.served[b]
        if not clouds or not S.memory:
            return []
        birth, m = S.birth[of], S.memory
        D = cloud_density(birth, clouds) * m / len(clouds)
        post, out = v @ (D / ((1.0 - m) * BOX ** -st.d + D.sum(1))[:, None]), []
        for p, closures in zip(post, stores):
            if p > STORE:
                sets = [borrowed(st, c, (v @ st.fam.ysim32(flat(st, *c.rows)[0], birth)).astype(float).reshape(c.rows[1] - c.rows[0] + 1, -1)) for c in closures]
                out.append((float(p), np.concatenate([s[0] for s in sets]), np.concatenate([s[1] for s in sets])))
        return out
