"""The law of the discrepancy in v5.25 (docs/notes/v525_spec.md, "Discrepancy and forecast"): inside one regime

    y = f(x, theta) + delta(x) + e,   delta ~ GP(0, tau^2 c),   e ~ N(0, rho tau^2),   c(x, x') = exp(-|x - x'|^2 / (2 l^2)),   tau^2 ~ inverse gamma(1, 0.10^2)

on the standardised scales; tau^2 is integrated out (memory.forecast).

WHERE l AND rho COME FROM.  MODE0 = (0.96, 0.0144), used as written: one maximum-likelihood fit to the residuals y - f(x, theta) of the 1,200 rows of mode 0 at their recorded theta, zero mean, the
kernel on x and theta, a nugget.  Those rows are in no R4 or R20 stream.  fit_mode0() makes the fit again (the check: l in 0.94-0.98, rho in 0.012-0.017).
SENSITIVITY WITHOUT MODE 0 (the amendment's point 7): fit_segment(), the same likelihood on the rows of the stream's own first segment, inside which theta is taken as constant, with the residuals
y - fbar(x) of the LOCAL law after its last batch; then fixed.

THE LIKELIHOOD.  C = exp(-d_x / (2 l^2) - d_theta / (2 l_theta^2)) + rho I, r ~ N(0, v C); at the best v = r' C^-1 r / N

    -log L / N = log(v) / 2 + log det C / (2 N) + (1 + log 2 pi) / 2
    its derivative in p = log l, log rho, log l_theta:   [ tr(C^-1 dC/dp) - a' (dC/dp) a / v ] / (2 N),   a = C^-1 r"""
from __future__ import annotations

import math
from typing import NamedTuple, Optional, Sequence

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

from calib.recall import dim_real as D

from .streams import fail


class Kernel(NamedTuple):
    l: float
    rho: float


MODE0 = Kernel(0.96, 0.0144)
SHAPE, SCALE = 1.0, 0.10 ** 2                            # tau^2 ~ inverse gamma(SHAPE, SCALE), centred on the filter's noise floor
BOX = dict(l=(0.1, 10.0), rho=(1e-6, 1.0), l_theta=(0.01, 10.0))
MODE0_STARTS = ((1.0, 0.03, 1.0), (2.0, 0.1, 0.5), (0.5, 0.02, 0.3))
SEGMENT_STARTS = tuple((l, rho) for l in (0.5, 1.0, 2.0, 4.0) for rho in (1e-4, 1e-2, 1e-1))


def squares(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """|a - b|^2 for all pairs."""
    return ((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)


def c(A: np.ndarray, B: np.ndarray, k: Kernel) -> np.ndarray:
    return np.exp(-0.5 * squares(A, B) / k.l ** 2)


def objective(p: Sequence[float], dx: np.ndarray, r: np.ndarray, dt: Optional[np.ndarray] = None) -> tuple:
    """(-log L / N, its gradient) at p = log l, log rho and, with dt, log l_theta (module text)."""
    n, l2, rho = len(r), math.exp(2 * p[0]), math.exp(p[1])
    ex, et = dx / l2, None if dt is None else dt / math.exp(2 * p[2])
    E = np.exp(-0.5 * (ex if et is None else ex + et))
    try:
        f = cho_factor(E + rho * np.eye(n), lower=True)
    except np.linalg.LinAlgError:
        return 1e10, np.zeros(len(p))
    Ci, a = cho_solve(f, np.eye(n)), cho_solve(f, r)
    v = float(r @ a) / n
    W = Ci - np.outer(a, a) / v                          # tr(C^-1 dC) - a' dC a / v = sum of W * dC
    g = [float((W * E * ex).sum()), rho * float(np.trace(W))] + ([] if et is None else [float((W * E * et).sum())])
    return 0.5 * math.log(v) + float(np.log(np.diag(f[0])).sum()) / n + 0.5 * (1 + math.log(2 * math.pi)), np.array(g) / (2 * n)


def fit(x: np.ndarray, r: np.ndarray, theta: Optional[np.ndarray], starts: Sequence[tuple]) -> dict:
    """The maximum-likelihood l, rho (and l_theta) from the best of several starts; "edge": the parameters that end on the box."""
    dx, dt = squares(x, x), None if theta is None else squares(theta[:, None], theta[:, None])
    names = ("l", "rho") if theta is None else ("l", "rho", "l_theta")
    box, best = [tuple(math.log(v) for v in BOX[k]) for k in names], None
    for s in starts:
        o = minimize(objective, np.log(s), args=(dx, np.asarray(r, float), dt), jac=True, method="L-BFGS-B", bounds=box, options=dict(maxiter=200, ftol=1e-12, gtol=1e-7))
        if best is None or o.fun < best.fun:
            best = o
    if not math.isfinite(best.fun) or best.fun > 1e9:
        fail("the likelihood of the discrepancy has no maximum here")
    return dict({k: math.exp(v) for k, v in zip(names, best.x)}, value=float(best.fun), rows=len(r), edge=[k for k, v, b in zip(names, best.x, box) if min(v - b[0], b[1] - v) < 1e-6])


def fit_mode0() -> dict:
    """l, rho and l_theta (standardised) of mode 0 (module text)."""
    import torch
    e, d = D.emulator(), D.plant_frame(0)
    x, y, th = e.x_s(d[list(D.X_COLS)].to_numpy(float)), e.y_s(d["NetRevenue"].to_numpy(float)), e.theta_s(d["CustomerLbd_min"].to_numpy(float))
    with torch.no_grad():                                # every row at its own theta
        f = e.net(torch.from_numpy(np.column_stack([x, th]).astype(np.float32))).numpy()[:, 0].astype(float)
    return fit(x, y - f, th, MODE0_STARTS)


def fit_segment(x: np.ndarray, r: np.ndarray) -> dict:
    """l and rho of the residuals r at the inputs x of one segment (module text)."""
    return fit(x, r, None, SEGMENT_STARTS)
