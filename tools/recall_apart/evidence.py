"""Which evidence says that a stored regime is back (docs/notes/v533_spec.md, "The rules", binding).  Box units: theta in [0, BOX]^d.

    J_t(theta) G  =  a_0 U + sum_k a_k S_k(theta) G_k(theta),      a_0 = 1 - m, a_k = m / C, m = 1/2;  all of it U while nothing is stored
    G_k           =  1 - rho + rho mean_j B_j(theta)               j: the closures that cloud k stands for
    B_j(theta)    =  N(r_t; A r_j, tau^2 V) / N(r_t; 0, tau^2 (K_tt + g I)),   A = K_tj (K_jj + g I)^-1,   V = K_tt + g I - A K_jt
                     r = y - f(x, theta) at the SAME theta; r_j: the last ROWS batches of closure j
rho = 0 `theta`, 1 `response`, 1/2 `both`.  The reference `mix` (v5.32's law `both`) has rho = 0 and half of a_0 on T, v5.32's one broad law fitted to all clouds: a_0 / 2 (U + T).  The kernel (with g) is v5.31's choice from its last four closures, 1 / tau^2 the posterior mean of its precision on the same residuals (Errors).
A theta is judged by the batch of its birth alone.  Nothing here sees a level, a version of the error or a later batch."""
from __future__ import annotations

import math
from typing import List, NamedTuple, Optional

import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.special import ndtr

from tools.recall_multi.model import Q
from tools.recall_prior.laws import Broad, Cloud
from tools.recall_several import forecast as F
from tools.recall_several.filters import BOX

RULES = dict(theta=0.0, response=1.0, both=0.5)
MIX = "mix"
ROWS = 10                                                 # batches of a closure that judge a birth
FAR = 1e-17                                               # a_k S_k rho B_k certainly below this share of a_0 U, less than a double's last digit: B is not worked out there


def log(v) -> np.ndarray:
    """log, -inf at 0."""
    with np.errstate(divide="ignore"):
        return np.log(v)


def height(chol: np.ndarray, r: np.ndarray, tau2: float) -> np.ndarray:
    """log N(r; 0, tau2 chol chol') of the columns of r, without the constants that every ratio here loses."""
    return -0.5 * (solve_triangular(chol, r, lower=True) ** 2).sum(0) / tau2 - np.log(np.diag(chol)).sum()


def log_clouds(x: np.ndarray, clouds: list, least: Optional[np.ndarray] = None) -> np.ndarray:
    """log S_k(x) [n, clouds]: recall_several.filters.cloud_density in logs, so that it does not run out of digits far from a cloud.  least [n, clouds]: -inf where S_k is certainly smaller, by the
    distance to the smallest box around its atoms."""
    q, out, whole = Q * BOX, np.full((len(x), len(clouds)), -np.inf), x.shape[1] * math.log(Q * BOX * math.sqrt(2.0 * math.pi))
    for c, at in enumerate(clouds):
        z = np.log(ndtr((BOX - at) / q) - ndtr(-at / q)).sum(1)
        near = np.arange(len(x)) if least is None else np.flatnonzero(-0.5 * (np.maximum(np.maximum(at.min(0) - x, x - at.max(0)), 0.0) ** 2).sum(1) / q ** 2 - z.min() - whole > least[:, c])
        for i in range(0, len(near), 4096):
            v = x[near[i:i + 4096]]
            e = -0.5 * ((v * v).sum(1)[:, None] + (at * at).sum(1)[None] - 2.0 * v @ at.T) / q ** 2 - z
            m = e.max(1)
            out[near[i:i + 4096], c] = m + np.log(np.exp(e - m[:, None]).sum(1))
    return out - math.log(len(clouds[0]) if clouds else 1) - whole


class Kept(NamedTuple):
    index: int                                            # of the closure, in the order they were stored
    closure: object                                       # recall_several.filters.Closure


class Entry(NamedTuple):
    """A cloud of the archive."""
    state: int
    mean: np.ndarray                                      # [d]
    atoms: np.ndarray                                     # [ATOMS, d]; the grid: S_k at its points
    kept: tuple                                           # the closures it stands for


def plug_in(kernel, sets) -> float:
    """tau^2: the reciprocal of the posterior mean precision, B / A, under the prior of forecast.evidence, for residuals r ~ N(0, tau^2 (K + g I))."""
    q = n = 0.0
    for X, r in sets:
        C = kernel(X, X)
        C[np.diag_indices(len(C))] += kernel.nugget
        q += float(r @ cho_solve(cho_factor(C, lower=True), r))
        n += len(r)
    return (F.B0 + 0.5 * q) / (F.A0 + 0.5 * n)


class Errors:
    """The law of the simulator's error that B uses: chosen again at every new closure, by the rule of v5.31's forecast."""

    def __init__(self, fixed: Optional[tuple] = None):
        self.fixed, self.seen, self.now = fixed, None, None

    def __call__(self, st, closed: list) -> tuple:
        """(kernel, tau^2)"""
        if self.fixed is not None:
            return self.fixed
        key = closed[-1].first, closed[-1].last
        if key != self.seen:
            sets = [F.along(st, c) for c in closed[-F.LAST:]]
            kernel = F.choose(sets)[0]
            self.seen, self.now = key, (kernel, plug_in(kernel, sets))
        return self.now


class Judge(NamedTuple):
    """The law of a batch's residuals given one closure."""
    X: np.ndarray
    y: np.ndarray
    A: np.ndarray
    chol: np.ndarray                                      # of V


class Served:
    """The jump law of batch t."""

    def __init__(self, st, t: int, entries: List[Entry], closed: list, m: float, rho: float, errors: Errors, broad: bool = False):
        self.st, self.t, self.entries, self.rho = st, t, entries, rho
        self.new = 1.0 - m if entries else 1.0
        self.each = m / len(entries) if entries else 0.0
        self.judges = self.T = None
        if entries and broad:
            self.new, self.T = self.new / 2.0, Broad([Cloud(e.state, e.mean, np.cov(e.atoms.T).reshape(st.d, st.d), e.atoms) for e in entries])
        if entries and rho > 0.0:
            kernel, self.tau2 = errors(st, closed)
            X, C = st.X[t], kernel(st.X[t], st.X[t]) + kernel.nugget * np.eye(st.X.shape[1])
            self.chol, self.judges = np.linalg.cholesky(C), []
            for e in entries:
                own = []
                for k in e.kept:
                    first, last = k.closure.rows
                    Xj, Yj = F.flat(st, max(first, last - ROWS + 1), last)
                    K, cross = kernel(Xj, Xj), kernel(Xj, X)
                    K[np.diag_indices(len(K))] += kernel.nugget
                    A = cho_solve(cho_factor(K, lower=True), cross).T
                    own.append(Judge(Xj, Yj.ravel(), A, np.linalg.cholesky(C - A @ cross)))
                self.judges.append(own)

    def fresh(self, x: np.ndarray) -> np.ndarray:
        """The density of the part that names no regime [n]: a_0 U, of `mix` a_0 / 2 (U + T)."""
        return self.new * (BOX ** -x.shape[1] + (self.T.density(x) if self.T else 0.0)) * np.ones(len(x))

    def log_ratio(self, i: int, x: np.ndarray) -> np.ndarray:
        """log B_j(x) of the closures j of cloud i [n, closures]"""
        f = self.st.fam.ysim32
        r = (self.st.Y[self.t][None] - f(self.st.X[self.t], x)).T.astype(float)
        base = height(self.chol, r, self.tau2)
        return np.stack([height(j.chol, r - j.A @ (j.y[None] - f(j.X, x)).T.astype(float), self.tau2) - base for j in self.judges[i]], 1)

    def gain(self, i: int, x: np.ndarray) -> np.ndarray:
        """log G_k of points that were drawn from cloud i"""
        if self.judges is None:
            return np.zeros(len(x))
        l = self.log_ratio(i, x)
        return np.logaddexp(log(1.0 - self.rho), log(self.rho / l.shape[1]) + np.logaddexp.reduce(l, 1))

    def highest(self, x: np.ndarray) -> np.ndarray:
        """An upper bound of log B_j(x) for every closure of cloud i [n, clouds]: the predictive density of the residuals is at most that at its own mean."""
        r = (self.st.Y[self.t][None] - self.st.fam.ysim32(self.st.X[self.t], x)).T.astype(float)
        top = [max(-np.log(np.diag(j.chol)).sum() for j in own) for own in self.judges]
        return np.array(top)[None] - height(self.chol, r, self.tau2)[:, None]

    def density(self, x: np.ndarray, columns: int, S: Optional[np.ndarray] = None) -> tuple:
        """(log of the bracket [n]; the probability [n, columns] that a regime born at x is new, column 0, or comes from state k, column 1 + k; that it has the error of closure j, column j).
        S [n, clouds]: the clouds' densities, if they are known.  In logs throughout: a tiny S_k may meet a huge B_k.  B is not worked out where even its upper bound leaves the PRODUCT below FAR."""
        n = len(x)
        origin, back = np.full((n, columns), -np.inf), np.full((n, columns), -np.inf)
        origin[:, 0] = np.log(self.fresh(x))
        if self.entries:
            top = self.highest(x) + math.log(self.rho) if self.judges is not None else np.zeros((n, len(self.entries)))
            least = origin[:, :1] + math.log(FAR) - np.maximum(top, 0.0) - math.log(self.each)          # of S_k: below it neither a_k S_k nor a_k S_k rho B_k can reach FAR
            D = math.log(self.each) + (log_clouds(x, [e.atoms for e in self.entries], least) if S is None else log(S))
            near = D + top > origin[:, :1] + math.log(FAR)
            for i, e in enumerate(self.entries):
                part = D[:, i]
                if self.judges is not None:
                    part, of = log(1.0 - self.rho) + D[:, i], np.flatnonzero(near[:, i])
                    if len(of):
                        b = D[of, i, None] + math.log(self.rho / len(e.kept)) + self.log_ratio(i, x[of])
                        part[of] = np.logaddexp(part[of], np.logaddexp.reduce(b, 1))
                        for c, k in enumerate(e.kept):
                            back[of, k.index] = b[:, c]
                origin[:, 1 + e.state] = part
        J = np.logaddexp.reduce(origin, 1)
        return J, np.exp(origin - J[:, None]), np.exp(back - J[:, None])
