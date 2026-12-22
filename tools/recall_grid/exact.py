"""The grid filter of v5.17: v5.16's grid and moving transition (tools/recall_const/grid.py, imported, unchanged) and the interval ends of the
specification.

ends(grid, a)   the 2.5 % and 97.5 % quantiles of the law with log masses a: exact inversion of its piecewise linear density.  The masses p and
                the trapezoid masses w of the uniform law give the density f = p / w at the points, linear between them.  With C_i the mass below
                point i, the target u in the cell [x_i, x_i + D] and r = u - C_i, the quantile is x_i + d,
                    f_i d + (f_{i+1} - f_i) d^2 / (2 D) = r,   d = 2 r / (f_i + sqrt(f_i^2 + 2 (f_{i+1} - f_i) r / D)),
                the stable form of the root in [0, D].  v5.16 interpolated C linearly between the points instead (up to 0.003 min away).
Moments (mean, sd): v5.16's sums over the points, unchanged.
Grid            v5.16's grid.Grid whose transition matrix, the same numbers bit for bit, is built in blocks of rows: at 4,801 points the formula in
                one piece needs 0.9 GB for a moment, too much for six workers."""
from __future__ import annotations

import math

import numpy as np

from tools.recall_const import grid as G

PROBS = (0.025, 0.975)
POINTS = (1201, 4801)                            # the candidate and the numerical reference


class Grid(G.Grid):
    def kernel(self, sd: float) -> np.ndarray:
        if sd not in self._K:
            K = np.empty((len(self.x), len(self.x)))
            for i in range(0, len(K), 256):
                z = (self.x[None, :] - self.x[i:i + 256, None]) / sd
                k = np.exp(-0.5 * z * z) * self.w
                K[i:i + 256] = k / k.sum(1, keepdims=True)
            self._K[sd] = K
        return self._K[sd]


def ends(g: G.Grid, a: np.ndarray, probs=PROBS) -> np.ndarray:
    """The quantiles of the law with log masses a [G] (module text), in the grid's unit."""
    f = np.exp(a - a.max()) / g.w
    D = g.x[1] - g.x[0]
    C = np.concatenate([[0.0], np.cumsum(0.5 * D * (f[1:] + f[:-1]))])
    u = np.asarray(probs, float) * C[-1]
    i = np.clip(np.searchsorted(C, u, side="left") - 1, 0, len(f) - 2)            # C_i < u <= C_{i+1}: a cell with mass
    r, s = u - C[i], (f[i + 1] - f[i]) / D
    with np.errstate(invalid="ignore", divide="ignore"):
        d = 2.0 * r / (f[i] + np.sqrt(np.maximum(f[i] ** 2 + 2.0 * s * r, 0.0)))
    return g.x[i] + np.clip(np.nan_to_num(d), 0.0, D)


def stats(g: G.Grid, a: np.ndarray) -> tuple:
    """(mean, sd, 2.5 % and 97.5 % quantiles) of the law with log masses a [G]: grid.stats with the exact ends."""
    p = np.exp(a - a.max())
    p /= p.sum()
    m = float(p @ g.x)
    lo, hi = ends(g, a)
    return m, math.sqrt(float(p @ (g.x - m) ** 2)), float(lo), float(hi)
