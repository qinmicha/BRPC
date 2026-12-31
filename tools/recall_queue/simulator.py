"""The network in the units of the filters (docs/notes/v545_spec.md, Units), and what is true of a product.

    theta    three mean service times m, a coordinate each: t = 3 (m - LOWEST) / (HIGHEST - LOWEST), so the box is [0, 3]^3 as in all studies.  At its top the loads are 0.97 to 0.98 at the highest arrival rate used
    x        five inputs on [0, 1]: the arrival rate between RATES, and four zeros and ones that say which time was measured, a visit to station 1, 2, 3 or the whole time in the network
    y        log(time) / UNIT.  UNIT is one number for a set of service SCVs, chosen so that 0.2, the noise sd that every method of the earlier studies is told, is a LOW residual sd here (`unit`)
f is QNA with the right SCVs.  Outside the box, where the filter of the paper lets particles go and QNA soon is infinite, f goes on along its tangent at the nearest point of the box, or stays at its value
there (`clipped`); our filters never use a point outside.
A ROW is one run of the network: it starts empty, WARM time units pass, then the visits that end within LENGTH are averaged.  Its scatter and its small bias are the network's own: nothing is added."""
from __future__ import annotations

import functools
import hashlib
import json
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.optimize import least_squares

from calib.recall.dim_screen import sobol

from . import network as N

LOWEST, HIGHEST, BOX = np.array([0.2, 0.2, 0.2]), np.array([1.5, 1.13, 2.28]), 3.0
RATES, OUTPUTS, D, INPUTS = (0.08, 0.215), 4, 3, 5
WARM, LENGTH = 2000.0, 20000.0
UNIT = dict(D=0.25, E=0.55)                               # `unit`, rounded to 0.05
UNROUNDED = dict(D=0.2653075, E=0.5697693)                # the numbers it gave, from UNIT_SEED
LOW, NOISE, UNIT_SEED, UNIT_PRODUCTS = 0.10, 0.2, 48901, 80                                # of `unit`
STEP, PART = 1e-20, 4096                                  # of the complex step; parameter vectors at a time
STARTS, BEST, STEPS = 256, 16, 40                         # of the least SSE of a batch
GRID, RUNS, PLACES = 16, 100, 12                          # of the truth: arrival rates, runs at each, starts of the fit

minutes = lambda t: LOWEST + (HIGHEST - LOWEST) * np.asarray(t, float) / BOX
units = lambda m: BOX * (np.asarray(m, float) - LOWEST) / (HIGHEST - LOWEST)


def inputs(rate, output) -> np.ndarray:
    """[.., 5] from arrival rates and outputs 0 .. 3."""
    return np.concatenate([(np.asarray(rate, float)[..., None] - RATES[0]) / (RATES[1] - RATES[0]), np.eye(OUTPUTS)[np.asarray(output)]], -1)


class Network:
    dth, dx = D, INPUTS
    lo, hi = np.zeros(D), np.full(D, BOX)

    def __init__(self, scv: str, outside: str = "tangent"):
        if outside not in ("tangent", "clipped"):
            raise ValueError(outside)
        self.scv, self.letter, self.outside = scv, f"queue {scv}", outside

    def inside(self, X, TH) -> np.ndarray:
        """f [M, N] for points of the box, in the type of TH (complex too)."""
        real = TH.real.dtype.type
        m = (LOWEST.astype(real) + TH * ((HIGHEST - LOWEST) / BOX).astype(real)).T[:, :, None]
        rate, of, out = (RATES[0] + (RATES[1] - RATES[0]) * X[:, 0]).astype(real), X[:, 1:].argmax(1), np.empty((len(TH), len(X)), TH.dtype)
        for k in range(OUTPUTS):
            j = np.flatnonzero(of == k)
            if len(j):
                out[:, j] = np.log(N.times(rate[j], *m, N.SCV[self.scv], only=k))
        out /= real(UNIT[self.scv])
        return out

    def through(self, X, TH) -> np.ndarray:
        X, out = np.asarray(X, float), np.empty((len(TH), len(X)), TH.dtype)
        P = np.clip(TH, 0.0, BOX)
        for i in range(0, len(TH), PART):
            out[i:i + PART] = self.inside(X, P[i:i + PART])
        off = np.flatnonzero((P != TH).any(1)) if self.outside == "tangent" else ()
        for i in range(0, len(off), PART):
            j = off[i:i + PART]
            out[j] += np.einsum("mnk,mk->mn", self.slope(X, P[j].astype(float)), (TH[j] - P[j]).astype(float)).astype(TH.dtype)
        return out

    def slope(self, X, TH) -> np.ndarray:
        """[M, N, d], inside the box: the complex step, exact to rounding."""
        return np.stack([self.inside(X, TH + 1j * STEP * np.eye(D)[k]).imag / STEP for k in range(D)], 2)

    def ysim(self, X, TH) -> np.ndarray:
        return self.through(X, np.asarray(TH, float).reshape(-1, D))

    def ysim32(self, X, TH) -> np.ndarray:
        return self.through(X, np.asarray(TH, np.float32).reshape(-1, D))

    def jacobian(self, X, TH) -> np.ndarray:
        return self.slope(np.asarray(X, float), np.clip(np.asarray(TH, float).reshape(-1, D), 0.0, BOX))

    def min_sse(self, X, y) -> float:
        """Least SSE of a batch inside the box: Levenberg-Marquardt from the best BEST of STARTS places; calib/recall/dim_screen.py: min_sse asks a simulator for it first."""
        y, th = np.asarray(y, float).reshape(-1), BOX * sobol(D, STARTS, 545)
        th = th[np.argsort(((y[None] - self.ysim(X, th)) ** 2).sum(1), kind="stable")[:BEST]]
        e, J, damp = y[None] - self.ysim(X, th), self.jacobian(X, th), np.full(BEST, 1e-2)
        s = (e * e).sum(1)
        for _ in range(STEPS):
            A = np.einsum("mnk,mnl->mkl", J, J)
            A += (damp[:, None] * (1e-6 + np.einsum("mkk->mk", A)))[:, :, None] * np.eye(D)
            new = np.clip(th + np.linalg.solve(A, np.einsum("mnk,mn->mk", J, e)[:, :, None])[:, :, 0], 0.0, BOX)
            e2 = y[None] - self.ysim(X, new)
            s2 = (e2 * e2).sum(1)
            ok = s2 < s
            th[ok], e[ok], s[ok], damp = new[ok], e2[ok], s2[ok], np.where(ok, damp / 3.0, damp * 4.0)
            J = self.jacobian(X, th)
        return float(s.min())


def measured(scv: str, m, rate, output, seeds) -> np.ndarray:
    """y of rows: one run each.  m [n, 3] or [3], rate, output, seeds [n]."""
    return np.log(N.simulated(rate, m, N.SCV[scv], WARM, LENGTH, seeds)[np.arange(len(seeds)), output]) / UNIT[scv]


class Product(NamedTuple):
    """What is true of three mean service times under the law of x (rate uniform, the four outputs equally often).  physical and projection in box units; error, noise: mean squares of the mean response - f at the
    projection, and of a row about its mean; spread: the covariance of the least-squares theta from ONE row, by the sandwich; rival: the least cost of a fit that ended elsewhere over the best one's, inf if none."""
    physical: np.ndarray
    projection: np.ndarray
    error: float
    noise: float
    spread: np.ndarray
    rival: float


def product(scv: str, m) -> Product:
    """From RUNS runs at each of GRID arrival rates, with seeds made from the product itself.  The projection is the least-squares theta on the mean of y: what every method here estimates from many rows."""
    m, fam = np.asarray(m, float), Network(scv)
    r = np.random.default_rng([545, int(hashlib.sha256(scv.encode() + m.tobytes()).hexdigest()[:12], 16)])
    rate = RATES[0] + (RATES[1] - RATES[0]) * (np.arange(GRID) + 0.5) / GRID
    y = np.log(N.simulated(np.repeat(rate, RUNS), m, N.SCV[scv], WARM, LENGTH, r.integers(2 ** 62, size=GRID * RUNS))).reshape(GRID, RUNS, OUTPUTS) / UNIT[scv]
    X, mean, var = inputs(np.repeat(rate, OUTPUTS), np.tile(np.arange(OUTPUTS), GRID)), y.mean(1).ravel(), y.var(1, ddof=1).ravel()
    fits = [least_squares(lambda t: fam.ysim(X, t)[0] - mean, a, jac=lambda t: fam.jacobian(X, t)[0], bounds=(0.0, BOX)) for a in (np.clip(units(m), 0.01, BOX - 0.01), *(BOX * (0.05 + 0.9 * sobol(D, PLACES, 546))))]
    best = min(fits, key=lambda f: f.cost)
    J, e2 = fam.jacobian(X, best.x)[0], best.fun ** 2
    A = np.linalg.inv(J.T @ J / len(X))
    other = [f.cost / best.cost for f in fits if np.abs(f.x - best.x).max() > 0.02]
    return Product(units(m), best.x, float(e2.mean()), float(var.mean()), A @ (J.T * (e2 + var)) @ J @ A / len(X), min(other, default=float("inf")))


@functools.lru_cache(None)
def _source() -> bytes:
    return b"".join(Path(__file__).with_name(f).read_bytes() for f in ("network.py", "queue.c", "simulator.py"))


def known(scv: str, m, folder=None) -> Product:
    """product(), kept in `folder` under the numbers that it depends on; two jobs may write at the same time."""
    if folder is None:
        return product(scv, m)
    f = Path(folder) / f"product_{hashlib.sha256(_source() + scv.encode() + np.asarray(m, float).tobytes() + repr((UNIT[scv], WARM, LENGTH)).encode()).hexdigest()[:24]}.json"
    if not f.is_file():
        p = product(scv, m)
        f.parent.mkdir(parents=True, exist_ok=True)
        part = f.with_suffix(f".{os.getpid()}")
        part.write_text(json.dumps([v.tolist() if isinstance(v, np.ndarray) else v for v in p]))
        os.replace(part, f)
    return Product(*(np.array(v) if isinstance(v, list) else v for v in json.loads(f.read_text())))


def unit(scv: str, seed: int = UNIT_SEED, products: int = UNIT_PRODUCTS) -> float:
    """The rule for UNIT: of `products` products drawn as in the study, the LOW quantile of the residual sd of log time (noise and QNA's error, after the least-squares fit), over NOISE.  Before any stream: from development seeds alone."""
    from .streams import anywhere
    r = np.random.default_rng([545, seed])
    sd = [np.sqrt(p.error + p.noise) * UNIT[scv] for p in (product(scv, anywhere(r)) for _ in range(products))]
    return float(np.quantile(sd, LOW) / NOISE)
