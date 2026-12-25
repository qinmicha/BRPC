"""The model of v5.24 (docs/notes/v524_spec.md; formulas in docs/notes/v524_derivation.md): simulator families, the small motion, the batch likelihood with its costs.

    theta_t | theta_{t-1} ~ (1 - h) K(theta_{t-1}, .) + h J_t,     K = prod_k N(theta_k, q_k^2) truncated to the box,     J_t = (1 - m) U + m M_t
    log L_t(theta) = -SSE_t(theta) / (2 s_t^2)                     (the existing filter's, without its constant)

Family is the project's AddSinFamily with a Jacobian; Factorised is the test family in which every observation informs one coordinate, so an exact filter
exists in any dimension.  The particle arms evaluate the simulator in float32 with float64 sums, as the existing filter does; the exact filters in float64."""
from __future__ import annotations

import math
import time

import numpy as np
from scipy.special import logsumexp, ndtr, ndtri

from calib.recall.dim_screen import AddSinFamily, mu_sin

H = 0.02                                                  # probability of a jump per batch
Q = 0.05 / 3.0                                            # sd of the small motion, as a share of the range


# ------------------------------------------------------------------------------------------------------------ simulators
class Family(AddSinFamily):
    """y_sim(x, theta) = trend(x) + sum_k part_k(x, theta_k)."""
    letter = "addsin"

    def draw_x(self, rows: int, rng) -> np.ndarray:
        return rng.random((rows, self.dx))

    def jacobian(self, X, TH) -> np.ndarray:
        """d y_sim / d theta_k [M, N, d]."""
        TH = np.asarray(TH, float).reshape(-1, self.dth)
        out = np.zeros((len(TH), len(X), self.dth))
        for j, k in enumerate(self.groups):
            out[:, :, k] += np.cos(5.0 * TH[:, k, None] * X[None, :, j]) * (5.0 * self.cs * X[:, j])[None, :]
        z = 5.0 * TH
        zs = np.where(np.abs(z) > 1e-6, z, 1.0)
        slope = np.where(np.abs(z) > 1e-6, 5.0 * (zs * np.sin(zs) - 1.0 + np.cos(zs)) / zs ** 2, 2.5)        # of E sin(5 theta X)
        return out + (self.ci * self.n_k * slope)[:, None, :]

    def own_parts(self, X, TH) -> np.ndarray:
        """part_k(x, theta_k) of every parameter vector [M, d, N]."""
        out = np.zeros((len(TH), self.dth, len(X)))
        for j, k in enumerate(self.groups):
            out[:, k] += np.sin(5.0 * TH[:, k, None] * X[None, :, j])
        return self.cs * out + (self.ci * self.n_k * mu_sin(TH))[:, :, None]


class Factorised(Family):
    """d inputs, one of them different from zero in every row: y_sim = sin(5 theta_k x_k) + 5 x_k for the row's k.  The likelihood is a product over the coordinates."""
    letter = "factorised"

    def __init__(self, d: int):
        super().__init__(d, d)
        self.cs, self.ci = 1.0, 0.0

    def draw_x(self, rows: int, rng) -> np.ndarray:
        X, i = np.zeros((rows, self.dx)), np.arange(rows)
        X[i, i % self.dx] = 1.0 - rng.random(rows)       # (0, 1]: a zero would hide which coordinate the row informs
        return X


# ------------------------------------------------------------------------------------------------------------ draws
def stratified(n: int, lo, hi, rng) -> np.ndarray:
    """n uniform draws of the box, one in every one of n equal slices of every coordinate."""
    return np.stack([a + (b - a) * (rng.permutation(n) + rng.random(n)) / n for a, b in zip(lo, hi)], 1)


def systematic(w: np.ndarray, n: int, rng) -> np.ndarray:
    """n systematic ancestors: the expected number of copies of i is n w_i."""
    c = np.cumsum(w)
    return np.minimum(np.searchsorted(c, (rng.random() + np.arange(n)) / n * c[-1], side="right"), len(w) - 1)


def move(th: np.ndarray, lo, hi, rng) -> np.ndarray:
    """A draw from K(theta, .) for every row."""
    q = Q * (hi - lo)
    a, b = ndtr((lo - th) / q), ndtr((hi - th) / q)
    return np.clip(th + q * ndtri(a + rng.random(th.shape) * (b - a)), lo, hi)


def normalised(lw: np.ndarray) -> tuple:
    """(weights, log of the sum) of unnormalised log weights."""
    s = float(logsumexp(lw))
    return np.exp(lw - s), s


# ------------------------------------------------------------------------------------------------------------ likelihood and costs
class Likelihood:
    """L_t of a stream's batches for ONE run.  n [batches, COSTS] counts what the run asks for:
      forward   simulator calls: one parameter vector, all rows of the batch
      jacobian  simulator calls that also return the derivatives
      rows      rows of the one-dimensional profile tables, each worth one forward call: possible because this simulator is additive
      centres   parameter vectors whose parts are evaluated for the profiles, each worth one forward call
      general   forward calls that a simulator without additive structure would need instead of rows and centres
      search    searches for the smallest SSE, by which the noise rule sets s_t^2"""
    COSTS = ("forward", "jacobian", "rows", "centres", "general", "search")

    def __init__(self, st):
        self.st, self.fam, self.lo, self.hi, self.d = st, st.fam, st.fam.lo, st.fam.hi, st.fam.dth
        self.log_volume = float(np.log(self.hi - self.lo).sum())
        self.n = np.zeros((len(st.X), len(self.COSTS)), int)
        self.n[:, self.COSTS.index("search")] = st.searched
        self.started = time.process_time()

    def count(self, t: int, what: str, k: int) -> None:
        self.n[t, self.COSTS.index(what)] += k

    def log(self, t: int, th: np.ndarray) -> np.ndarray:
        self.count(t, "forward", len(th))
        r = self.st.Y[t].astype(np.float32)[None, :] - self.fam.ysim32(self.st.X[t], th)
        return -0.5 * (r * r).sum(1, dtype=np.float64) / self.st.s2[t]

    def residuals(self, t: int, th: np.ndarray) -> tuple:
        """(y - y_sim [M, N], Jacobian of y_sim [M, N, d])."""
        self.count(t, "jacobian", len(th))
        return self.st.Y[t][None, :] - self.fam.ysim(self.st.X[t], th), self.fam.jacobian(self.st.X[t], th)

    def profiles(self, t: int, centres: np.ndarray, cells: int) -> np.ndarray:
        """log L_t [C, d, cells] at every centre with one coordinate moved through the mid-points of equal cells."""
        X, d = self.st.X[t], self.d
        for what, k in (("rows", cells), ("centres", len(centres)), ("general", len(centres) * d * cells)):
            self.count(t, what, k)
        mid = self.lo[0] + (self.hi[0] - self.lo[0]) * (np.arange(cells) + 0.5) / cells
        table, trend = self.fam.parts(X, mid)
        own = self.fam.own_parts(X, centres)
        rest = (self.st.Y[t] - trend)[None, :] - own.sum(1)
        out = np.empty((len(centres), d, cells))
        for k in range(d):
            r = rest + own[:, k]
            out[:, k] = (r * r).sum(1)[:, None] - 2.0 * r @ table[k].T + (table[k] ** 2).sum(1)[None, :]
        return -0.5 * out / self.st.s2[t]

    def seconds(self) -> float:
        return time.process_time() - self.started
