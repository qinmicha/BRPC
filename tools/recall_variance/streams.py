"""The streams of v5.44 (docs/notes/v544_spec.md, binding): v5.43's cells with exact returns, 5 parameters, 15 regimes of 10 batches, 14 changes, with the simulator's error at its usual size and at FOUR times its variance.

    A10 B10                10 returns, 4 rows a batch, the error of all studies before
    A10u B10u              the same with UNEQUAL errors: 2 or 3 of the 5 levels, drawn by seed, have the error of the next line, the others that of the first; a level keeps its size at every return
    A10x4 A0x4 B10x4 B0x4  10 and 0 returns with every error delta(x, theta) doubled, so its variance is four times as large at every theta
The cells of a family with the same seed are ONE stream under several conditions: levels, order, inputs, noise draws and the error's shape.

THE TRUTH is the generating theta, a checked local least-squares minimum.  The process is f(x, theta) + s delta(x, theta), s = 1 or 2, and delta has no part along the simulator's gradient at theta on the 3000 reference rows; that holds for every s, so theta
is a stationary point of the least-squares fit at both sizes.  Whether it is a minimum depends on s.  So a level is used only if at BOTH sizes (`identified`) v5.43's screen finds no rival basin and theta is a minimum on
those rows (`minimum`): the least eigenvalue of the Hessian there is positive, and descents from theta +- AWAY in every coordinate come back to it (STILL).  That no better fit exists anywhere is not proved.  In family A
about 2 to 10 % of the thetas, by stream, pass at four times, in B most: the levels of A are easier to tell than those of earlier studies, in all its cells alike."""
from __future__ import annotations

import functools
import math
import os
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_range import streams as R
from tools.recall_several import streams as S5
from tools.recall_share import simulator as M
from tools.recall_share.streams import orders
from tools.recall_switch import streams as S42
from tools.recall_switch.streams import cut                                      # noqa: F401

from . import fail


class Cell(NamedTuple):
    family: str
    returns: int                                         # of CHANGES
    error: float = 1.0                                   # factor on the variance of the simulator's error; UNEQUAL: by level
    rows: int = 4


UNEQUAL = 0.0
CELLS: Dict[str, Cell] = {f"{f}{n}{name}": Cell(f, n, e) for n, name, e in ((10, "", 1.0), (10, "u", UNEQUAL), (10, "x4", 4.0), (0, "x4", 4.0)) for f in "AB"}
FREE = tuple(c for c, v in CELLS.items() if v.error != 1.0)       # the cells in which BRPC's tuned configuration is chosen here; the others have v5.43's
STREAMS, CHOSEN = 20, 5                                  # test streams of a cell, choice streams of a cell
SEEDS = dict(A=range(47000, 47000 + STREAMS), B=range(47100, 47100 + STREAMS))
CHOICE = dict(A=range(47200, 47200 + CHOSEN), B=range(47300, 47300 + CHOSEN))
BLOCK, TRIAL = (47000, 47399), range(47900, 47950)       # of the study; of development
CHECKS = "V544_CHECKS"                                   # set by test_v544.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST, D, INPUTS = 544, 5, 3, 10, 4, 5, 8
CHANGES, SIZES, STILL, AWAY, TRIES = LEVELS * VISITS - 1, (1.0, 4.0), 1e-3, 0.02, 40000


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items()]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """Development: from the end of TRIAL, so other streams than the test's there too."""
    return [Unit(c, (CHOICE[v.family] if real else TRIAL[-streams:])[k]) for k in range(CHOSEN if real else streams) for c, v in CELLS.items()]


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def process(family: str, seed: int, error: float):
    """f + sqrt(error) delta.  The error is linear in its coefficients, so the same draws give the same function, larger."""
    if family == "B":
        return M.Truth((TAG, seed, 0), M.SIZE * error)
    truth = S5.Truth("C", D, seed)
    truth.beta, truth.A = truth.beta * math.sqrt(error), truth.A * math.sqrt(error)
    return truth


def curvature(truth, th: np.ndarray) -> np.ndarray:
    """The Hessian of half the mean squared misfit at theta on the reference rows: J'J - sum_n r_n (second derivatives of f), the second part by differences of the simulator's gradient."""
    X, step = truth.X, 1e-5
    J, r = truth.fam.jacobian(X, th[None])[0], truth.delta(X, th)
    bend = np.array([(truth.fam.jacobian(X, (th + h)[None])[0] - truth.fam.jacobian(X, (th - h)[None])[0]).T @ r / (2.0 * step) for h in step * np.eye(D)])
    H = (J.T @ J - bend) / len(X)
    return 0.5 * (H + H.T)


def minimum(truth, th: np.ndarray) -> bool:
    if np.linalg.eigvalsh(curvature(truth, th))[0] <= 0.0:
        return False
    z = truth(truth.X, th)
    return all(np.abs(truth.search.locally(truth.X, z, th + h)[0] - th).max() < STILL for h in (*(AWAY * np.eye(D)), *(-AWAY * np.eye(D))))


def identified(family: str, truth, th) -> bool:
    return S42.identified(family, truth, th) and minimum(truth, th)


def sizes(cell: Cell, seed: int, order: list) -> Dict[int, float]:
    """{level: factor on the variance of its error}"""
    names = sorted({*order})
    if cell.error != UNEQUAL:
        return {o: cell.error for o in names}
    r = np.random.default_rng([TAG, "AB".index(cell.family), seed, 5])
    large = r.choice(names, len(names) // 2 + int(r.integers(2)), replace=False)
    return {o: SIZES[int(o in large)] for o in names}


@functools.lru_cache(2)
def world(family: str, seed: int, real: bool = False) -> tuple:
    """What the cells of a seed share: (levels, orders {returns: order}, X, noise draws, what was counted)."""
    guard(real, seed)
    if seed not in ((*SEEDS[family], *CHOICE[family]) if real else TRIAL):
        fail(f"{family} {seed}: not a stream of {'the study' if real else 'development'}")
    gen, n = lambda k: np.random.default_rng([TAG, "AB".index(family), seed, k]), CHANGES + 1
    truths, r, drawn, at = [process(family, seed, e) for e in SIZES], gen(3), dict(levels=0, refused=0), []
    order = orders(r)
    while len(at) < n:
        if drawn["levels"] >= TRIES:
            fail(f"{family} {seed}: {len(at)} levels in {TRIES} tries")
        th = r.uniform(*S5.INSIDE, D)
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART):
            if all(identified(family, v, th) for v in truths[::-1]):              # the larger error first: it refuses most, and quickly
                at.append(th)
            else:
                drawn["refused"] += 1
    r = gen(4)
    return np.array(at), order, r.random((n * LENGTH, MOST, INPUTS)), r.standard_normal((n * LENGTH, MOST)), drawn


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; drawn; told [batches], the residual variance; sizes [regimes], the factors on the error's variance; truth, the process of the first regime."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    at, order, X, e, drawn = world(c.family, u.seed, real)
    order, X, e = order[c.returns], X[:, :c.rows].copy(), e[:, :c.rows]
    by = sizes(c, u.seed, order)
    truths = {v: process(c.family, u.seed, v) for v in {*by.values()}}
    of, truth, theta = [truths[by[o]] for o in order], truths[by[order[0]]], np.repeat(at[order], LENGTH, 0)
    clean = np.array([of[t // LENGTH](x, th) for t, (x, th) in enumerate(zip(X, theta))])
    Y = clean + S5.NOISE * e
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, theta, S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=np.repeat([R.variance(T, at[o]) for T, o in zip(of, order)], LENGTH), sizes=[by[o] for o in order], drawn=dict(drawn), truth=truth))
