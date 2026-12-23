"""The variance of the chosen emulator, v5.19, stage 1 (specification docs/notes/v519_spec.md): total predictive error on the standardised response,
simulator variability included; a regression with log link on cross-fitted squared residuals.

u_i = mean over the sets (the repeated cross-validations on all rows) of the squared residual of row i under fits that have not seen it.  With v_i =
v(x_i, theta_i)

    log v(x, t) = b_0 + sum_j b_j z_j(x, t),        b minimises  sum_i (log v_i + u_i / v_i) / 2  +  (RIDGE / 2) sum_(j >= 1) b_j^2

(minus the log-likelihood of normal errors with variance v; convex; Newton's method; b_0 is not penalised.)  The 13 columns z_j, each minus its mean
and divided by its sd over the rows: nine cubic B-splines of t on [1, 30] with inner knots 5, 10, 15, 20, 25; the two load ratios as log(1 + W / (M1
t)) and log(1 + W / (M2 t)); M1; M2.  RIDGE = 1: a standard normal prior on what one sd of a column does to log v; it also settles what the splines,
which add up to one, share with b_0.  The load ratios enter through log(1 + .) because they reach 26 while three quarters of the rows lie below 1.7:
with a log link the ratios themselves would make v grow exponentially in them, with a slope set by the few rows at 1 to 3 min.  Fixed before any
residual was seen: columns, knots and RIDGE.

Floor: the regression is fitted once more without each of the four folds; the 1,600 sds it predicts for the rows left out are its cross-fitted values,
and FLOOR is their tenth percentile.  The sd used is never below it: sd(x, t) = max(sqrt(v(x, t)), floor).

Audit: shares of residuals inside the central intervals of a normal law with these cross-fitted sds (floor applied), by load = the larger of the two
ratios W / (M theta), theta band and side of the box.  It has no limit and no role."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple

import numpy as np

KNOTS, DEGREE = (5.0, 10.0, 15.0, 20.0, 25.0), 3
RANGE = (1.0, 30.0)                                      # minutes
RIDGE = 1.0
PERCENTILE = 10.0
FLOOR_NOTE = "the tenth percentile of its cross-fitted values"
LEVELS_OF_INTERVALS = (0.50, 0.80, 0.95)
NAMES = (*(f"spline {j}" for j in range(1, 10)), "log(1 + W / (M1 theta))", "log(1 + W / (M2 theta))", "M1", "M2")
LOADS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 3.0, math.inf)  # the audit's classes: from the first number on, below the next


class Variance(NamedTuple):
    """b [14]; mean, sd [13] of the columns; floor: sd of the standardised response."""
    b: np.ndarray
    mean: np.ndarray
    sd: np.ndarray
    floor: float

    def of(self, X, theta) -> np.ndarray:
        """v at the pairs (X[i], theta[i]), floor applied."""
        return np.maximum(np.exp(self.log(X, theta)), self.floor ** 2)

    def log(self, X, theta) -> np.ndarray:
        """log v without the floor."""
        return self.b[0] + ((columns(X, theta) - self.mean) / self.sd) @ self.b[1:]


def loads(X, theta) -> tuple:
    """W / (M1 theta), W / (M2 theta)"""
    X, t = np.asarray(X, float), np.asarray(theta, float)
    return X[:, 0] / (X[:, 2] * t), X[:, 0] / (X[:, 3] * t)


def columns(X, theta) -> np.ndarray:
    """[n, 13] (module text)."""
    from scipy.interpolate import BSpline
    X, t = np.asarray(X, float), np.asarray(theta, float)
    knots = np.r_[[RANGE[0]] * (DEGREE + 1), KNOTS, [RANGE[1]] * (DEGREE + 1)]
    a, b = loads(X, t)
    return np.column_stack([BSpline.design_matrix(t, knots, DEGREE).toarray(), np.log1p(a), np.log1p(b), X[:, 2], X[:, 3]])


def objective(b, A, u) -> float:
    """Infinite or no number where a trial step went much too far: no improvement either way."""
    eta = A @ b
    with np.errstate(over="ignore", invalid="ignore"):
        return 0.5 * float((eta + u * np.exp(-eta)).sum()) + 0.5 * RIDGE * float(b[1:] @ b[1:])


def solve(A, u) -> np.ndarray:
    """The minimiser b for the design A (first column ones) and mean squares u: Newton with step halving from b = (log mean u, 0, ..).  It ends with a
    last full step when the fall that step promises, g H^-1 g / 2, is below 5e-11: less than the objective, a sum of some thousands, can show."""
    b, P = np.zeros(A.shape[1]), np.diag([0.0] + [RIDGE] * (A.shape[1] - 1))
    b[0] = math.log(float(u.mean()))
    f = objective(b, A, u)
    for _ in range(200):
        q = u * np.exp(-(A @ b))
        g = 0.5 * A.T @ (1.0 - q) + P @ b
        step = np.linalg.solve(0.5 * (A.T * q) @ A + P, g)
        if g @ step < 1e-10:
            return b - step
        s = 1.0
        while not objective(b - s * step, A, u) < f:
            s /= 2.0
            if s < 1e-10:
                raise SystemExit("recall_emulator: the variance regression did not converge")
        b = b - s * step
        f = objective(b, A, u)
    raise SystemExit("recall_emulator: the variance regression did not converge")


def regress(X, theta, u) -> Variance:
    """The regression on these rows, floor 0."""
    C, u = columns(X, theta), np.asarray(u, float)
    if not (np.isfinite(u).all() and (u >= 0).all() and u.mean() > 0):
        raise SystemExit("recall_emulator: the squared residuals are not finite numbers >= 0")
    mean, sd = C.mean(0), C.std(0)
    return Variance(solve(np.column_stack([np.ones(len(u)), (C - mean) / sd]), u), mean, sd, 0.0)


def fit(X, theta, u, fold) -> tuple:
    """(Variance with its floor, the cross-fitted sds of the rows [n] without the floor); fold [n]: the four folds."""
    X, theta, u, fold = (np.asarray(v) for v in (X, theta, u, fold))
    own = np.empty(len(u))
    for k in np.unique(fold):
        out = fold == k
        own[out] = np.sqrt(regress(X[~out], theta[~out], u[~out]).of(X[out], theta[out]))
    return regress(X, theta, u)._replace(floor=float(np.percentile(own, PERCENTILE))), own


# ------------------------------------------------------------------------------------------------------------ audit
def groups(X, theta, box) -> Dict[str, np.ndarray]:
    """name -> rows, for the audit's table."""
    load, theta = np.maximum(*loads(X, theta)), np.asarray(theta)
    out = {}
    for a, b in zip(LOADS[:-1], LOADS[1:]):
        out[f"load {a:g}-{b:g}" if math.isfinite(b) else f"load {a:g} and more"] = (load >= a) & (load < b)
    for a, b in ((1, 7), (8, 14), (15, 30)):
        out[f"theta {a}-{b}"] = (theta >= a) & (theta <= b)
    out["physical box"], out["all"] = np.asarray(box), np.ones(len(theta), bool)
    return out


def audit(X, theta, box, r, sd) -> List[dict]:
    """r [sets, n] residuals, sd [n] predicted.  Per group: rows, root mean square residual, root mean predicted variance, mean of r^2 / v, mean of
    the signed r / sd, coverage of the central intervals.  None where a group is empty."""
    from scipy.stats import norm
    r, sd = np.atleast_2d(np.asarray(r, float)), np.asarray(sd, float)
    z, half = r / sd, [float(norm.ppf(0.5 + p / 2.0)) for p in LEVELS_OF_INTERVALS]
    rows = []
    for name, on in groups(X, theta, box).items():
        mean = lambda v: float(v[..., on].mean()) if on.any() else None
        root = lambda v: None if v is None else math.sqrt(v)
        rows.append(dict(group=name, rows=int(on.sum()), rms=root(mean(r ** 2)), sd=root(mean(sd ** 2)), ratio=mean(z ** 2), signed=mean(z),
                         coverage=[mean(np.abs(z) <= h) for h in half]))
    return rows
