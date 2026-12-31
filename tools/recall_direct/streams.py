"""The streams of v5.43 (docs/notes/v543_spec.md, binding): 5 parameters, 15 regimes of 10 batches, 14 changes, the two simulator families of v5.42.

    A10 A4 A0, B10 B4 B0   v5.42's cells: 10, 4, 0 exact returns, 4 rows a batch        T4   B4 with 20 rows
    Ad3 Ad9 Bd3 Bd9        A10 and B10 with SLOW DRIFT: inside every regime theta goes in a straight line from its level (first batch) to level + k sqrt(5) L u (last batch), |u| = 1, L L' the local posterior
                           covariance of a visit at the level (tools/recall_range/streams.py: factor), so by k = 3 or 9 posterior sds per coordinate in the root mean square.  Every visit starts at the level
                           again and has a direction of its own; both sizes have the same directions unless one is refused
    Bn1 Bn3                B10 with NEAR returns: every return is moved from its level's last theta by k sqrt(5) L u
The cells of a family with the same seed are ONE stream under several conditions: levels, order, inputs, noise draws, first visits; B4 has the first rows of T4.  An end of a drift or a near return outside
the inside, near another level, or not identified is drawn again."""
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
from tools.recall_switch.streams import cut, identified                          # noqa: F401

from . import fail


class Cell(NamedTuple):
    family: str
    returns: int                                         # of CHANGES
    rows: int = 4
    drift: float = 0.0                                   # posterior sds per coordinate from the first to the last batch of a regime
    near: float = 0.0                                    # the same, from a level's last visit to the next


CELLS: Dict[str, Cell] = dict(A10=Cell("A", 10), B10=Cell("B", 10), A4=Cell("A", 4), B4=Cell("B", 4), A0=Cell("A", 0), B0=Cell("B", 0), T4=Cell("B", 4, rows=20),
                              Ad3=Cell("A", 10, drift=3.0), Ad9=Cell("A", 10, drift=9.0), Bd3=Cell("B", 10, drift=3.0), Bd9=Cell("B", 10, drift=9.0), Bn1=Cell("B", 10, near=1.0), Bn3=Cell("B", 10, near=3.0))
CLAIMS = ("A10", "B10", "A4", "B4", "A0", "B0")
ATTACK = ("Ad3", "Ad9", "Bd3", "Bd9", "Bn1", "Bn3")
TUNED = ("A10", "A4", "A0", "Ad3", "Ad9", "Bd3", "Bd9")   # the cells in which BRPC's configuration is chosen here, on streams of their own
STREAMS, FEWER, CHOSEN = 24, 16, 8                       # test streams of a cell of the claims, of another cell (the first ones), choice streams of a cell
SEEDS = dict(A=range(46000, 46000 + STREAMS), B=range(46100, 46100 + STREAMS))
CHOICE = dict(A=range(46200, 46200 + CHOSEN), B=range(46300, 46300 + CHOSEN))
BLOCK, TRIAL = (46000, 46399), range(46900, 46950)       # of the study; of development
CHECKS = "V543_CHECKS"                                   # set by test_v543.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST, D, INPUTS = 543, 5, 3, 10, 20, 5, 8
CHANGES, TRIES = LEVELS * VISITS - 1, 20000              # TRIES: directions; at 9 sds the box takes 1 to 90 % of them


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def scores(cell: str) -> tuple:
    return ("RET", "LATE", "FIRST", "ALL") if CELLS[cell].returns else ("FIRST", "ALL")


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items() if not real or c in CLAIMS or k < FEWER]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """Development: from the end of TRIAL, so other streams than the test's there too."""
    return [Unit(c, (CHOICE[CELLS[c].family] if real else TRIAL[-streams:])[k]) for k in range(CHOSEN if real else streams) for c in TUNED]


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


@functools.lru_cache(2)
def world(family: str, seed: int, real: bool = False) -> tuple:
    """What the cells of a seed share: (truth, levels, orders {returns: order}, X, noise draws, what was counted).  v5.42's (tools/recall_switch/streams.py) with this TAG and MOST rows."""
    guard(real, seed)
    if seed not in ((*SEEDS[family], *CHOICE[family]) if real else TRIAL):
        fail(f"{family} {seed}: not a stream of {'the study' if real else 'development'}")
    gen, n = lambda k: np.random.default_rng([TAG, "AB".index(family), seed, k]), CHANGES + 1
    truth, r, drawn, at = S5.Truth("C", D, seed) if family == "A" else M.Truth((TAG, seed, 0)), gen(3), dict(levels=0, refused=0), []
    order = orders(r)
    while len(at) < n:
        th = r.uniform(*S5.INSIDE, D)
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART):
            if identified(family, truth, th):
                at.append(th)
            else:
                drawn["refused"] += 1
    r = gen(4)
    return truth, np.array(at), order, r.random((n * LENGTH, MOST, INPUTS)), r.standard_normal((n * LENGTH, MOST)), drawn


def away(ask, c: Cell, truth, at: np.ndarray, X: np.ndarray, others: list, size: float, r) -> np.ndarray:
    """at + size sqrt(5) L u, |u| = 1.  ask: `identified`, handed over so that tools/recall_fast/screened.py can put its kept answers there; X: the rows of the visit at `at`."""
    L = R.factor(truth, at, X.reshape(-1, INPUTS))
    for _ in range(TRIES):
        u = r.standard_normal(D)
        th = at + size * math.sqrt(D) * L @ (u / np.linalg.norm(u))
        if (th >= S5.INSIDE[0]).all() and (th <= S5.INSIDE[1]).all() and MS.far(th, others, S5.APART) and ask(c.family, truth, th):
            return th
    fail(f"{c}: no place found")


def near(c: Cell, truth, at: np.ndarray, order: list, X: np.ndarray, seed: int) -> tuple:
    """([regimes, d] theta in the first batch of every regime, the same in the last one, the largest coordinate of every move: of every regime's drift, or of every near return from the level's last theta)."""
    first, last, seen, moves = [], [], {}, []
    for i, o in enumerate(order):
        r, rows = np.random.default_rng([TAG, "AB".index(c.family), seed, 5, i]), lambda j: X[j * LENGTH:(j + 1) * LENGTH]
        th = at[o]
        if c.near and o in seen:
            j = seen[o]
            th = away(identified, c, truth, first[j], rows(j), [v for q, v in zip(order, first) if q != o] + [at[q] for q in {*order} - {o}], c.near, r)
            moves.append(float(np.abs(th - first[j]).max()))
        seen[o] = i
        first.append(th)
        last.append(away(identified, c, truth, th, rows(i), [at[q] for q in {*order} - {o}], c.drift, r) if c.drift else th)
        if c.drift:
            moves.append(float(np.abs(last[-1] - th).max()))
    return np.array(first), np.array(last), moves


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; moves, near's; drawn; told [batches]; truth."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, at, order, X, e, drawn = world(c.family, u.seed, real)
    order, X, e = order[c.returns], X[:, :c.rows].copy(), e[:, :c.rows]
    first, last, moves = near(c, truth, at, order, X, u.seed)
    s = np.arange(LENGTH)[:, None] / (LENGTH - 1.0)
    theta = np.concatenate([a + s * (b - a) for a, b in zip(first, last)])
    clean = np.array([truth(x, th) for x, th in zip(X, theta)])
    Y = clean + S5.NOISE * e
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, theta, S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=np.repeat([R.variance(truth, v) for v in first], LENGTH), drawn=dict(drawn), moves=moves, truth=truth))
