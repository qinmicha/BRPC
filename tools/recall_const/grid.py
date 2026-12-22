"""Exact filtering of a one-dimensional theta on a grid (v5.16, specification docs/notes/v516_spec.md, binding).

Grid      1,201 equally spaced points of the prior box (PlantSim [1, 30] min: one every 0.024 min).  A law is one mass per point.  The
          uniform law U has the trapezoid rule's masses (half a share at both ends), so a sum over the points is an integral to second
          order in the spacing, also for a posterior that leans on an edge (theta* = 30 min).  measure = "points": equal masses, the
          rule of tools/diag_constant_theta.py, for the comparison with it (its end points count double).
Dynamics  theta_{s+1} | theta_s ~ (1 - h) N(theta_s, q^2) truncated to the box + h U, i.e. dim_screen.ThetaPF's transition (move,
          trans_pdf): moving = its own q and h (0.483 min and 0.02), constant = q = h = 0, hazard = q = 0 with its h.  The truncated
          normal's row is normalised on the grid: every step conserves mass.
Laws are log masses.  With P the law of a segment's first theta and L_s the batch likelihoods, run() gives the measure
          F_n(P)(x) = sum over the paths that end in theta_n = x of P(theta_1) L_1(theta_1) T(theta_1, theta_2) ... L_n(x),
          so the posterior is F_n(P) / Z_n(P), Z_n(P) = sum_x F_n(P)(x), and both are linear in P: a mixture prior is filtered component
          by component and mixed afterwards.  Logs, because under constant dynamics a point can lose thousands of nats to one stretch of
          data and win them back later (a missed jump); linear masses would have rounded it to 0 for good."""
from __future__ import annotations

import math

import numpy as np
from scipy.special import logsumexp

POINTS = 1201
MEASURE = "trapezoid"                            # the masses of U: decision 1 of the specification


def _log(p) -> np.ndarray:
    with np.errstate(divide="ignore"):
        return np.log(p)


def log_z(a) -> np.ndarray:
    """log Z of measures with log masses a [..., G]."""
    return logsumexp(a, axis=-1)


def mix(a, b, wa: float) -> np.ndarray:
    """log masses of wa A + (1 - wa) B."""
    return np.logaddexp(math.log(wa) + a, math.log1p(-wa) + b)


class Grid:
    def __init__(self, lo: float, hi: float, points: int = POINTS, measure: str = MEASURE):
        if measure not in ("trapezoid", "points"):
            raise ValueError(measure)
        self.x, w = np.linspace(float(lo), float(hi), int(points)), np.ones(int(points))
        if measure == "trapezoid":
            w[[0, -1]] = 0.5
        self.w = w / w.sum()                     # the masses of U
        self.U = np.log(self.w)
        self._K = {}

    def kernel(self, sd: float) -> np.ndarray:
        """[G, G], row i = the masses of N(x_i, sd^2) truncated to the box: normalised, no mass collects at an edge."""
        if sd not in self._K:
            z = (self.x[None, :] - self.x[:, None]) / sd
            K = np.exp(-0.5 * z * z) * self.w
            self._K[sd] = K / K.sum(1, keepdims=True)
        return self._K[sd]

    def disperse(self, a, sd: float) -> np.ndarray:
        """x ~ a, theta | x ~ N(x, sd^2) truncated to the box (one between-visit shift); sd = 0: a itself."""
        if sd == 0.0:
            return a
        m = a.max(-1, keepdims=True)
        return _log(np.exp(a - m) @ self.kernel(sd)) + m

    def stats(self, a) -> tuple:
        """(mean, sd, 2.5 % and 97.5 % quantiles) of the law with log masses a [G].  Quantiles: the distribution function of the
        piecewise linear density through the points, linear between them."""
        p = np.exp(a - a.max())
        p /= p.sum()
        m, f = float(p @ self.x), p / self.w
        c = np.concatenate([[0.0], np.cumsum(f[1:] + f[:-1])])
        lo, hi = np.interp((0.025, 0.975), c / c[-1], self.x)
        return m, math.sqrt(float(p @ (self.x - m) ** 2)), float(lo), float(hi)


class Dynamics:
    """The transition with step sd q and uniform redraw probability h on a grid (module text)."""

    def __init__(self, grid: Grid, q: float, h: float):
        self.g, self.q, self.h = grid, float(q), float(h)
        self.still = not (self.q or self.h)      # theta constant inside the segment

    def predict(self, a) -> np.ndarray:
        """The measures a [..., G] after one transition."""
        if self.still:
            return a
        m = a.max(-1, keepdims=True)
        p = np.exp(a - m)
        s = p.sum(-1, keepdims=True)
        if self.q:
            p = p @ self.g.kernel(self.q)
        return _log((1.0 - self.h) * p + self.h * s * self.g.w) + m

    def run(self, a, L) -> np.ndarray:
        """F_n(P) for the start laws P with log masses a [..., G]; L [n, G] = the log likelihoods of the segment's first n batches."""
        a = a + L[0]
        for l in L[1:]:
            a = self.predict(a) + l
        return a

    def stored(self, L) -> np.ndarray:
        """The laws a closed segment leaves for later segments, one per batch [n, G], from a flat start and all its batches: the smoothed
        law of theta_b (what ThetaPF.close_segment estimates); under constant dynamics that is one law, the segment's posterior."""
        f = [self.g.U + L[0]]
        for l in L[1:]:
            f.append(self.predict(f[-1]) + l)
        f = [a - log_z(a) for a in f]
        if self.still:
            return np.repeat(f[-1][None], len(L), 0)
        b, out = np.zeros(len(self.g.x)), [f[-1]]
        for s in range(len(L) - 2, -1, -1):
            v = b + L[s + 1]
            m = v.max()
            v = np.exp(v - m)
            b = _log((1.0 - self.h) * (self.g.kernel(self.q) @ v if self.q else v) + self.h * (self.g.w @ v))
            a = f[s] + b
            out.append(a - log_z(a))
        return np.array(out[::-1])
