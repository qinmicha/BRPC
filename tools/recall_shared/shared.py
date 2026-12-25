"""The simulator's shared error, learned from closed regimes (docs/notes/v527_spec.md, "The method under test").

    regime r        y = f(x, theta_r) + b(x) + c_r(x) + e;   b shared by the regimes, c_r the regime's own part
    segment         batches between two regime changes (found by the caller); on closing its RAW rows give theta^ = least squares over the box
    group           segments that one theta explains as well as two (BIC): one regime, however often it comes back, is one witness
    curve           delta_g = ridge fit of the group's residuals y - f(x, theta_g) on an additive cosine basis; its size and the noise beside it by marginal likelihood
    b^              SJ   rho x mean curve, rho = the estimated share of the mean curve that is not chance (random effects, one closed form)
                    SH   the posterior mean of b, averaged over sizes and smoothness of b and c_r with their marginal likelihood
                    AVG  the plain mean curve (rho = 1)
    v               what is left uncertain of b^, a mean square: it enters the likelihood's noise floor

b^ is never used for theta^, for the groups or for the curves, so an error of b^ cannot confirm itself.  Everything here sees rows, never a target or a regime's name."""
from __future__ import annotations

import math
from typing import List

import numpy as np

from calib.recall.dim_screen import SOBOL_START_SEED, sobol

KINDS = ("SJ", "SH", "AVG")
SHORTEST = 4                                              # batches a closed segment needs to enter the archive
SIZES = (5, 10, 20, 40)                                   # cosines per input among which the marginal likelihood chooses
NOISES = (1.0, 2.0, 4.0, 8.0)                             # ... and the variance beside the curve, as multiples of the noise variance that is told
FLOOR = 0.25                                              # smallest mean square of a group's discrepancy, as a multiple of the noise variance
GRID, STARTS, BEST = 1201, 512, 4                         # global search: grid per coordinate, starts, descents
STEPS, STILL = 200, 1e-5                                  # local search: most steps; it has arrived when an accepted step is shorter (with large residuals it converges slowly)
MULTIPLES, DECAYS = (0.25, 1.0, 4.0, 16.0), (0, 2, 4)     # SH: sizes of b and c_r as multiples of the noise variance (each also 0, with probability 1/2); smoothness exponents


# ------------------------------------------------------------------------------------------------------------ basis
class Basis:
    """Additive in the inputs, ordered by degree so that a smaller basis is the beginning of a larger one: 1; per input sqrt 12 (x - 1/2); per input sqrt 2 cos(m pi x), m = 1, 2, ..
    Unit variance under the uniform design."""

    def __init__(self, dx: int, most: int = SIZES[-1]):
        self.dx, self.most, self.degree = dx, most, np.concatenate([[0], np.ones(dx, int), np.repeat(np.arange(1, most + 1), dx)])

    def terms(self, size: int) -> int:
        return 1 + self.dx * (size + 1)

    def __call__(self, X, size: int) -> np.ndarray:
        X = np.asarray(X, float).reshape(-1, self.dx)
        k = np.arange(1, size + 1)[:, None] * math.pi
        waves = math.sqrt(2.0) * np.cos(X[:, None, :] * k)                                            # [rows, degree, input]
        return np.concatenate([np.ones((len(X), 1)), math.sqrt(12.0) * (X - 0.5), waves.reshape(len(X), -1)], 1)


def ridge(A: np.ndarray, c: np.ndarray, mean_square: float, variance: float) -> np.ndarray:
    """Coefficients u of a curve with prior mean square `mean_square`, spread evenly over the terms: argmin |r - Phi u|^2 / variance + p |u|^2 / mean_square."""
    p = len(c)
    return np.linalg.solve(A + variance * p / mean_square * np.eye(p), c)


def size_of(residual_square: float, variance: float) -> float:
    """Mean square of a discrepancy from the mean square of the residuals."""
    return max(residual_square - variance, FLOOR * variance)


# ------------------------------------------------------------------------------------------------------------ least squares over the box
class Search:
    """Counts its simulator work: `points` = parameter vectors x rows, a Jacobian call counted as two; the tables of an additive simulator as one vector per table row.
    `general`: the same for a simulator without additive structure."""

    def __init__(self, fam):
        self.fam, self.points, self.general, self.searches = fam, 0, 0, 0

    def globally(self, X, y, start: np.ndarray) -> tuple:
        """(theta, SSE): coordinate descent on a grid from the best of a fixed set of starts and from `start`; as the project's noise rule searches (dim_screen.min_sse)."""
        fam, d, y = self.fam, self.fam.dth, np.asarray(y, float).reshape(-1)
        grid = np.linspace(float(fam.lo[0]), float(fam.hi[0]), GRID)
        P, trend = fam.parts(X, grid)
        r, P2 = y - trend, [(p * p).sum(1) for p in P]
        at = np.minimum((sobol(d, STARTS, SOBOL_START_SEED) * GRID).astype(int), GRID - 1)
        sse = ((r[None, :] - sum(P[k][at[:, k]] for k in range(d))) ** 2).sum(1)
        own = np.clip(np.rint((np.asarray(start, float) - grid[0]) / (grid[1] - grid[0])).astype(int), 0, GRID - 1)
        idx, sweeps = np.concatenate([at[np.argsort(sse, kind="stable")[:BEST]], own[None]]), 0
        rest = r[None, :] - sum(P[k][idx[:, k]] for k in range(d))
        for _ in range(100):
            old = idx.copy()
            sweeps += 1
            for k in range(d):
                base = rest + P[k][idx[:, k]]
                idx[:, k] = (P2[k][None, :] - 2.0 * base @ P[k].T).argmin(1)
                rest = base - P[k][idx[:, k]]
            if (idx == old).all():
                break
        sse = (rest ** 2).sum(1)
        self.searches += 1
        self.points += (GRID + STARTS) * len(X)
        self.general += (STARTS + sweeps * d * GRID * len(idx)) * len(X)
        return self.locally(X, y, grid[idx[int(sse.argmin())]])

    def locally(self, X, y, th: np.ndarray) -> tuple:
        """(theta, SSE) of the minimum next to th: Levenberg-Marquardt, only downhill, inside the box, until it stands still."""
        fam, th = self.fam, np.array(th, float)
        r = y - fam.ysim(X, th)[0]
        sse, damp = float(r @ r), 1e-2
        k, J = 0, fam.jacobian(X, th[None])[0]
        while k < STEPS and damp < 1e8:
            k, A = k + 1, J.T @ J
            new = np.clip(th + np.linalg.solve(A + damp * np.diag(1e-6 + np.diag(A)), J.T @ r), fam.lo, fam.hi)
            r2 = y - fam.ysim(X, new)[0]
            if float(r2 @ r2) < sse:
                step = float(np.abs(new - th).max())
                th, r, sse, damp = new, r2, float(r2 @ r2), damp / 3.0
                if step < STILL:
                    break
                J = fam.jacobian(X, th[None])[0]
            else:
                damp *= 4.0
        self.points += (1 + 3 * k) * len(X)
        self.general += (1 + 3 * k) * len(X)
        return th, sse


# ------------------------------------------------------------------------------------------------------------ groups
class Group:
    """Rows of one regime as far as the archive can tell, their least-squares theta, and what the fits need of the residuals."""

    def __init__(self, X, y, th, sse, spans):
        self.X, self.y, self.th, self.sse, self.spans, self.n = X, y, th, sse, spans, len(y)

    def residuals(self, fam, basis: Basis) -> None:
        r = self.y - fam.ysim(self.X, self.th)[0]
        Phi = basis(self.X, basis.most)
        self.A, self.c, self.e = Phi.T @ Phi, Phi.T @ r, float(r @ r)
        self.spectra, self.kept = {}, {}

    def spectrum(self, p: int) -> tuple:
        """Eigenvalues of A[:p, :p] and c in its eigenvectors: with them the marginal likelihood costs nothing per variance."""
        if p not in self.spectra:
            l, Q = np.linalg.eigh(self.A[:p, :p])
            self.spectra[p] = np.maximum(l, 0.0), Q.T @ self.c[:p]
        return self.spectra[p]

    def log_evidence(self, p: int, variance: float) -> float:
        """log N(residuals; 0, variance I + (s / p) Phi Phi'), s = size_of(..)."""
        l, z = self.spectrum(p)
        a = size_of(self.e / self.n, variance) / p / variance
        return -0.5 * (self.n * math.log(2.0 * math.pi * variance) + float(np.log1p(a * l).sum()) + (self.e - a * float((z * z / (1.0 + a * l)).sum())) / variance)

    def without_own(self, p: int, s2: float, k: int, D: np.ndarray, tc: float) -> tuple:
        """(P, h, log factor): the group's likelihood of a (shared coefficients = D a) with its own part gamma = D g, g ~ N(0, tc I), and the noise s2 integrated out:
        exp(log factor + h'a - a'P a / 2), without the terms that are the same for all settings."""
        key = (p, s2, k, tc)
        if key not in self.kept:
            if (p, s2, k) not in self.kept:
                l, Q = np.linalg.eigh(D[:, None] * self.A[:p, :p] * D / s2)
                self.kept[p, s2, k] = np.maximum(l, 0.0), Q, Q.T @ (D * self.c[:p]) / s2
            l, Q, z = self.kept[p, s2, k]
            q = 1.0 / (1.0 + tc * l)
            self.kept[key] = (Q * (l * q)) @ Q.T, Q @ (q * z), 0.5 * tc * float((q * z * z).sum()) + 0.5 * float(np.log(q).sum())
        return self.kept[key]


def same_regime(search: Search, a: Group, b: Group) -> tuple:
    """(gain, theta, SSE) of the two groups' rows under ONE theta.  gain = the misfit that a second theta would take away, in units of the residual variance, minus its price
    d ln(rows) (BIC): one regime where it is not above 0.  Another basin with nearly the same misfit is so no other regime, nor is a chance difference of two short visits."""
    X, y, n = np.concatenate([a.X, b.X]), np.concatenate([a.y, b.y]), a.n + b.n
    th, sse = min((search.locally(X, y, g.th) for g in (a, b)), key=lambda v: v[1])
    apart = a.sse + b.sse
    return (sse - apart) / (apart / n) - len(th) * math.log(n), th, sse


# ------------------------------------------------------------------------------------------------------------ the archive
class Archive:
    def __init__(self, fam, noise: float, kind: str = "SJ"):
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind}")
        self.fam, self.s2, self.kind, self.basis, self.search = fam, noise ** 2, kind, Basis(fam.dx), Search(fam)
        self.groups: List[Group] = []
        self.closed: List[tuple] = []                    # (first batch, batch after the last, theta^) of every archived segment
        self.history: List[dict] = []                    # what b^ rested on after every one of them
        self.size, self.variance, self.rho, self.v = SIZES[0], self.s2, 0.0, 0.0
        self.m = np.zeros(self.basis.terms(self.size))

    @property
    def active(self) -> bool:
        """False: b^ = 0, and the caller is the filter without a correction."""
        return self.rho > 0.0

    def b(self, X) -> np.ndarray:
        return self.basis(X, self.size) @ self.m

    def close(self, X, y, start: np.ndarray, span: tuple) -> bool:
        """A segment has ended: rows X [n, dx], RAW responses y [n]; start: a first guess of theta (the filter's mean), one more start of the search."""
        if span[1] - span[0] < SHORTEST:
            return False
        th, sse = self.search.globally(X, y, start)
        new = Group(X, y, th, sse, [span])
        self.closed.append((*span, th))
        self.add(new)
        self.solve()
        self.history.append(dict(end=span[1], groups=len(self.groups), size=self.size, variance=self.variance, rho=self.rho, v=self.v))
        return True

    def add(self, new: Group) -> None:
        """The segment joins the group with which one theta explains it best, if one theta is enough (BIC); else it is a group of its own.  The group's rows are fitted again together."""
        fits = [(*same_regime(self.search, g, new), i) for i, g in enumerate(self.groups)]
        gain, th, sse, i = min(fits, key=lambda v: v[0]) if fits else (math.inf, None, None, -1)
        if gain <= 0.0:
            g = self.groups[i]
            self.groups[i] = new = Group(np.concatenate([g.X, new.X]), np.concatenate([g.y, new.y]), th, sse, g.spans + new.spans)
        else:
            self.groups.append(new)
        new.residuals(self.fam, self.basis)

    # -------------------------------------------------------------------------------------------------------- b^
    def solve(self) -> None:
        """Basis size and variance beside the curves: the largest marginal likelihood of all groups' residuals together; then the rule for b^."""
        _, self.size, self.variance = max((sum(g.log_evidence(self.basis.terms(M), k * self.s2) for g in self.groups), M, k * self.s2) for M in SIZES for k in NOISES)
        p = self.basis.terms(self.size)
        self.m, self.rho, self.v = np.zeros(p), 0.0, 0.0
        if len(self.groups) < 2:                          # one witness cannot tell a shared error from its own
            return
        if self.kind == "SH":
            self.averaged(p)
        else:
            self.random_effects(p)

    def random_effects(self, p: int) -> None:
        """delta_g = b + c_g + sampling error:  T = sum |delta_g - mean|^2 / (G - 1),  E |mean|^2 = |b|^2 + T / G,  rho = 1 - T / (G |mean|^2) (positive part),  v = rho T / G."""
        G, K = len(self.groups), sum(g.A[:p, :p] for g in self.groups) / sum(g.n for g in self.groups)
        U = np.array([ridge(g.A[:p, :p], g.c[:p], size_of(g.e / g.n, self.variance), self.variance) for g in self.groups])
        square = lambda u: float(u @ K @ u)              # mean square of a curve over the archived inputs
        mean = U.mean(0)
        T = sum(square(u - mean) for u in U) / (G - 1)
        self.rho = 1.0 if self.kind == "AVG" else max(0.0, 1.0 - T / (G * max(square(mean), 1e-300)))
        self.m, self.v = self.rho * mean, self.rho * T / G

    def averaged(self, p: int) -> None:
        """beta ~ N(0, tb S), gamma_g ~ N(0, tc S) independent over the groups, S diagonal with trace 1 and exponent k (degree m has weight m^-k); tb and tc each 0 with
        probability 1/2, else a multiple of the variance; k: all with their marginal likelihood.  m = E beta, v = the mean variance of Phi beta over the archived inputs."""
        s2, p1 = self.variance, np.maximum(self.basis.degree[:p], 1.0)
        sizes = [(0.0, 0.5)] + [(q * s2, 0.5 / len(MULTIPLES)) for q in MULTIPLES]
        K, found = sum(g.A[:p, :p] for g in self.groups) / sum(g.n for g in self.groups), []
        for k in DECAYS:
            S = p1 ** -float(k)
            D = np.sqrt(S / S.sum())
            for tc, pc in sizes:
                parts = [g.without_own(p, s2, k, D, tc) for g in self.groups]
                P, h, base = sum(q[0] for q in parts), sum(q[1] for q in parts), math.log(pc) + sum(q[2] for q in parts)
                l, Q = np.linalg.eigh(P)                  # beta = D a, a ~ N(0, tb I): everything in the eigenvectors of its precision
                l, z, V = np.maximum(l, 0.0), Q.T @ h, D[:, None] * Q
                k_diagonal = np.einsum("ij,ij->j", V, K @ V)
                for tb, pb in sizes:
                    shrink = tb / (1.0 + tb * l)
                    found.append((base + math.log(pb) + 0.5 * float((shrink * z * z).sum()) - 0.5 * float(np.log1p(tb * l).sum()), V @ (shrink * z), float((shrink * k_diagonal).sum()), tb))
        l = np.array([f[0] for f in found])
        w = np.exp(l - l.max())
        w /= w.sum()
        square = lambda u: float(u @ K @ u)
        self.m = sum(a * f[1] for a, f in zip(w, found))
        self.v = max(sum(a * (f[2] + square(f[1])) for a, f in zip(w, found)) - square(self.m), 0.0)
        self.rho = float(sum(a for a, f in zip(w, found) if f[3]))                                    # P(there is a shared error | archive)
