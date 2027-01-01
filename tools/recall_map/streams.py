"""The streams of v5.49 (docs/notes/v549_spec.md, binding): 15 regimes of 8 batches of 4 rows, every one a new product, 14 changes, no returns.

    theta_k = 3 Phi(sqrt(rho) Z + sqrt(1 - rho) e_k), every coordinate by itself: Z one normal number of the stream, e_k one of the product.  Whatever rho is, a product alone is UNIFORM on the whole box (in D what the law draws, not its projection); rho is how alike the
    products of a stream are.  Nothing is screened or drawn again.
    3, 5    the AddSin simulator, eight inputs, with 3 or 5 parameters, and an error made of interactions alone (Truth)
    D       v5.45's queueing network, 3 parameters: the law draws the PRODUCT (physical), and theta is its projection, where the simulator fits it best
The cells of a seed are paired: Z, e_k, the simulator's error, inputs and noise (the queue: arrival rates, outputs, seeds of the runs) are the same for every rho."""
from __future__ import annotations

import functools
import math
import os
from typing import Dict, List, NamedTuple

import numpy as np
from scipy.special import ndtr

from tools.recall_multi import streams as MS
from tools.recall_multi.model import Family
from tools.recall_pop.streams import cut                                       # noqa: F401
from tools.recall_queue import simulator as M45
from tools.recall_several import streams as S5

from . import fail

RHO = (0.0, 0.5, 0.85, 0.97)
DIMENSION = {"3": 3, "5": 5, "D": 3}


class Cell(NamedTuple):
    family: str
    rho: float


name = lambda f, rho: f"{f}r{round(100 * rho)}"
CELLS: Dict[str, Cell] = {name(f, rho): Cell(f, rho) for rho in RHO for f in DIMENSION}
STREAMS, CHOSEN = 32, 0                                   # test streams of a cell; nothing is chosen
FIRST = {"3": 52030, "5": 52210, "D": 52260}             # 52000-52024, 52100-52199 and 52300 were training seeds and a stream of v5.20, v5.21 and v5.23
SEEDS = {f: range(k, k + STREAMS) for f, k in FIRST.items()}
BLOCK, TRIAL = (52000, 52399), range(52900, 52950)       # of the study; of development
CHECKS = "V549_CHECKS"                                   # set by test_v549.py for itself and for the launches it starts
TAG, REGIMES, LENGTH, ROWS, INPUTS, BOX = 549, 15, 8, 4, 8, 3.0
WAVES = 2                                                # cosines of an input in the error


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items()]


def choice(real: bool, streams: int = 0) -> list:
    return []


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


class Truth:
    """The process f + delta.  f is a sum of functions of one input each, whatever theta is.  delta(x, theta) = sum over pairs of inputs j < k of c_jkpq phi_p(x_j) phi_q(x_k), phi_p(x) = sqrt(2) cos(p pi x), p = 1 .. WAVES:
    for uniform inputs orthogonal to EVERY function of one input, so to f(., a) - f(., b) for all a, b.  The mean square of the process minus f(., v) is then that of f(., theta) - f(., v) plus delta's, and theta is the
    global least-squares answer everywhere in the box, with nothing to screen.  The coefficients are v5.31's: a constant part, SHARE of the mean square TOTAL, and one that changes smoothly with theta."""

    def __init__(self, d: int, key: tuple):
        self.fam, self.pairs = Family(INPUTS, d), [(j, k) for j in range(INPUTS) for k in range(j + 1, INPUTS)]
        n, r = len(self.pairs) * WAVES ** 2, np.random.default_rng([*key, 1])
        self.beta = r.standard_normal(n) * math.sqrt(S5.SHARE * S5.TOTAL / n)
        self.omega, self.phase = r.standard_normal((S5.COSINES, d)) / S5.THETA_LENGTH, r.uniform(0.0, 2.0 * np.pi, S5.COSINES)
        self.A = r.standard_normal((n, S5.COSINES)) * math.sqrt((1.0 - S5.SHARE) * S5.TOTAL / n * 2.0 / S5.COSINES)

    def features(self, X) -> np.ndarray:
        """[rows, features], orthonormal for uniform inputs."""
        phi = math.sqrt(2.0) * np.cos(np.pi * np.asarray(X)[:, :, None] * np.arange(1, WAVES + 1))
        return np.concatenate([(phi[:, j, :, None] * phi[:, k, None, :]).reshape(len(X), -1) for j, k in self.pairs], 1)

    def coefficients(self, th: np.ndarray) -> np.ndarray:
        return self.beta + self.A @ np.cos(self.omega @ th + self.phase)

    def error(self, th: np.ndarray) -> float:
        """Mean square of delta over uniform inputs, exact."""
        return float((self.coefficients(th) ** 2).sum())

    def __call__(self, X, th: np.ndarray) -> np.ndarray:
        return self.fam.ysim(X, th)[0] + self.features(X) @ self.coefficients(th)


def products(rho: float, Z: np.ndarray, e: np.ndarray) -> np.ndarray:
    return BOX * ndtr(math.sqrt(rho) * Z + math.sqrt(1.0 - rho) * e)


@functools.lru_cache(8)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit.  folder: where v5.45's truths of products are kept.  info, which no arm sees: segments [(first batch, batches, product)]; told [batches], the residual variance about f at theta; wrong [batches], the
    simulator's part of it; physical [batches, d], what the law drew (for 3 and 5 theta itself)."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in units(True) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c, T = CELLS[u.cell], REGIMES * LENGTH
    d, gen = DIMENSION[c.family], lambda k: np.random.default_rng([TAG, [*DIMENSION].index(c.family), u.seed, k])
    r, of = gen(0), np.repeat(np.arange(REGIMES), LENGTH)
    at = products(c.rho, r.standard_normal(d), r.standard_normal((REGIMES, d)))
    r = gen(2)
    if c.family == "D":
        fam, means = M45.Network("D"), M45.minutes(at)
        rate, output, seeds = r.uniform(*M45.RATES, (T, ROWS)), r.integers(M45.OUTPUTS, size=(T, ROWS)), r.integers(2 ** 62, size=(T, ROWS))
        true = [M45.known("D", m, folder) for m in means]
        X = M45.inputs(rate, output)
        Y = M45.measured("D", np.repeat(means[of], ROWS, 0), rate.ravel(), output.ravel(), seeds.ravel()).reshape(T, ROWS)
        theta, wrong = np.array([p.projection for p in true])[of], np.array([p.error for p in true])[of]
        told = wrong + np.array([p.noise for p in true])[of]
    else:
        truth = Truth(d, (TAG, [*DIMENSION].index(c.family), u.seed))
        fam, theta, X, e = truth.fam, at[of], r.random((T, ROWS, INPUTS)), r.standard_normal((T, ROWS))
        Y = np.array([truth(x, th) for x, th in zip(X, theta)]) + S5.NOISE * e
        wrong = np.array([truth.error(v) for v in at])[of]
        told = wrong + S5.NOISE ** 2
    return MS.Stream(u.cell, u.seed, fam, X, Y, theta, S5.noise(fam, X, Y), np.arange(REGIMES), LENGTH, 1, 0.0, dict(segments=[(i * LENGTH, LENGTH, i) for i in range(REGIMES)], told=told, wrong=wrong, physical=at[of]))
