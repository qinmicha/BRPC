"""The published model of the tunnel's pressure in the units of the filters (docs/notes/v553_spec.md, Model).

    P_downwind - P_ambient = zero + S_MAX (1 - r) g,  g = w_in^2 - w_out^2,  w the fan load after a first-order lag of LAG seconds         models A1, C2 and C3 of Gamella, Peters, Buehlmann 2025
    theta    r, the one parameter, an airflow ratio: more r, more air and less resistance; RANGE onto [0, 3]
    x        one input on [0, 1]: (g + 1) / 2
    y        (P_downwind - P_ambient - the zero of the recording) / UNIT
UNIT is no choice: the rule of the frozen plant evaluation (calib/recall/dim_screen.py: mc_scale_for) gives the simulator the spread over the box that the early studies' own had; noise sd 0.2 is then 2 Pa.
A1's floor is left out: the published speed does not fall below that of a small load, here w is the load itself.
Whatever C2 leaves out, and a zero that moves, is the simulator's error.  Nothing is added."""
from __future__ import annotations

import numpy as np

from calib.recall import dim_screen as D

S_MAX, LAG = 74.82, 1.7                                   # Pa, published; seconds, from train
RANGE, BOX = (0.5, 1.0), 3.0                              # of r: at 1 the fans make no pressure; the published values are 0.70 closed to 0.85 open

airflow = lambda th: RANGE[0] + (RANGE[1] - RANGE[0]) * np.asarray(th, float) / BOX
units = lambda r: BOX * (np.asarray(r, float) - RANGE[0]) / (RANGE[1] - RANGE[0])


class Tunnel:
    dth, dx, letter, kind, sigma, sigma_floor = 1, 1, "tunnel", "real", 0.2, 0.2
    unit, err_scale, err_zero = "r", (RANGE[1] - RANGE[0]) / BOX, RANGE[0]          # calib/recall/dim_screen.py reports its errors in r
    lo, hi = np.zeros(1), np.full(1, BOX)

    def __init__(self, pascal: float = None):
        self.pascal = UNIT if pascal is None else pascal

    def ysim(self, X, TH) -> np.ndarray:
        """[M, N]; defined for any theta"""
        x, th = np.asarray(X, float).reshape(-1), np.asarray(TH, float).reshape(-1)
        return np.outer((1.0 - airflow(th)) * S_MAX / self.pascal, 2.0 * x - 1.0)

    def ysim32(self, X, TH) -> np.ndarray:
        x, th = np.asarray(X, np.float32).reshape(-1), np.asarray(TH, np.float32).reshape(-1)
        a, b = np.float32((1.0 - RANGE[0]) * S_MAX / self.pascal), np.float32((RANGE[1] - RANGE[0]) / BOX * S_MAX / self.pascal)
        return np.outer(a - b * th, np.float32(2.0) * x - np.float32(1.0))

    def jacobian(self, X, TH) -> np.ndarray:
        n = len(np.asarray(TH, float).reshape(-1))
        slope = -(RANGE[1] - RANGE[0]) / BOX * S_MAX / self.pascal * (2.0 * np.asarray(X, float).reshape(-1) - 1.0)
        return np.broadcast_to(slope[None, :, None], (n, len(slope), 1)).copy()

    def parts(self, X, grid) -> tuple:
        """What the filters' proposal asks of a simulator that is a sum over its parameters, here of one: (values on the grid [1, grid, N], the rest [N])."""
        return self.ysim(X, grid)[None], np.zeros(len(X))

    def own_parts(self, X, TH) -> np.ndarray:
        return self.ysim(X, TH)[:, None]

    def to_unit(self, X) -> np.ndarray:
        return np.asarray(X, float).reshape(-1, 1)


def unit() -> float:
    """Pa per unit, from the simulator, its box and the early studies' number alone."""
    fam = Tunnel(1.0)
    return float(D.response_S(fam, D.eval_points(fam, "mid", 64)) / D.s_1d())


UNIT = 10.2                                               # `unit`, rounded


def lagged(load, seconds) -> np.ndarray:
    """The load after the lag; row i uses rows up to i."""
    u, a = np.asarray(load, float), 1.0 - np.exp(-np.diff(np.asarray(seconds, float)) / LAG)
    out = np.empty(len(u))
    out[0] = w = u[0]
    for i in range(1, len(u)):
        w += a[i - 1] * (u[i] - w)
        out[i] = w
    return out


def projection(x, y) -> float:
    """The least-squares theta of many rows, inside the box."""
    z = 2.0 * np.asarray(x, float).ravel() - 1.0
    slope = float(z @ np.asarray(y, float).ravel() / (z @ z)) * UNIT / S_MAX
    return float(np.clip(units(1.0 - slope), 0.0, BOX))
