"""The streams of v5.39 (docs/notes/v539_spec.md, binding): one parameter, 4 rows a batch, 136 batches, a simulator made for the question.

    y = g(theta) m(x) + b_l + e       g increasing with a given slope, m(x) = (0.5 + x) / its root mean square, x uniform on [0, 1]
    b_l       the simulator's error at level l: a constant of size OFFSET and random sign, the same at every visit
    e         normal; b_l^2 + var e is the residual variance of the level: QUIET^2, or LOUD^2 at the level NOISY of a mixed cell
Theta is in minutes; a box unit is 29/3 min in every cell, so the box 1 to 30 is 0 to 3 and the box 1 to 36 is 0 to 3.62.  Sizes are twice the plant's: the floor is 0.2 here and 0.10 there, so v5.36's filter runs unchanged.
CELLS  place x response around the end level, Flat or Steep x Quiet or Mixed noise: "BFQ".  Place: B, end level 30 at the Bound of the box 1 to 30; W, the SAME observations, box 1 to 36 (Wide); I, end level 27,
       box 1 to 30, flat alone.  Cells of a seed are ONE stream under ten conditions: order, inputs, signs, normal draws.
BEST FIT  theta that fits best at a level with endless data, inside the cell's box: the simulator's error moves it away from the truth, by 0.36 min where the response is flat.
A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody.  DEVELOPMENT: the seeds TRIAL."""
from __future__ import annotations

import functools
import os
from typing import List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_several.filters import BOX
from tools.recall_several.streams import NOISE, cut as cut_

from . import fail

LOW, HIGH = 1.0, 30.0                                     # the box, minutes
OTHERS, END, TOP = (5.0, 10.0, 12.0, 20.0), dict(B=30.0, W=30.0, I=27.0), dict(B=30.0, W=36.0, I=30.0)       # TOP: upper limit of the box
NOISY, NEAR, LAST = 1, 2, len(OTHERS)                     # numbers of the noisy level (10 min), of the one a small step from it (12) and of the end level
VISITS, MORE, LENGTH, ROWS = 3, 5, 8, 4                   # visits of the other levels and of the end level, batches of a visit, rows
GENTLE, STEEP, QUIET, LOUD, OFFSET = 0.08, 0.54, 0.06, 0.4, 0.03
SLOPES = dict(F=((1, 0.10), (6, 0.10), (9, STEEP), (11, STEEP), (14, GENTLE), (36, GENTLE)), S=((1, 0.10), (6, 0.10), (9, STEEP), (11, STEEP), (14, GENTLE), (22, GENTLE), (24, STEEP), (36, STEEP)))
CELLS = tuple(a + c for c in "QM" for a in ("BF", "WF", "IF", "BS", "WS"))
SEEDS, BLOCK, TRIAL = range(39000, 39040), (39000, 39299), range(39900, 39950)
CHECKS, TAG = "V539_CHECKS", 539
MINUTES = (HIGH - LOW) / BOX


class Family:
    """The simulator, in the form that v5.36's filter asks for."""
    dth, lo = 1, np.zeros(1)

    def __init__(self, letter: str, top: float = HIGH):
        self.letter, self.hi, at = letter, np.full(1, (top - LOW) / MINUTES), np.linspace(LOW, top, int(round(1000 * (top - LOW))) + 1)
        s = np.interp(at, *zip(*SLOPES[letter]))
        self.at, self.s, self.g = at, s, np.r_[0.0, np.cumsum((s[1:] + s[:-1]) / 2 * np.diff(at))]
        self.g -= np.interp(OTHERS[-1], at, self.g)

    def curve(self, th):
        return np.interp(LOW + MINUTES * np.asarray(th, float), self.at, self.g)

    def slope(self, th):
        return MINUTES * np.interp(LOW + MINUTES * np.asarray(th, float), self.at, self.s)

    m = staticmethod(lambda X: (0.5 + np.asarray(X, float)[:, 0]) / np.sqrt(13.0 / 12.0))

    def ysim(self, X, th):
        return self.curve(np.atleast_2d(th)[:, 0])[:, None] * self.m(X)[None]

    def ysim32(self, X, th):
        return self.ysim(X, th).astype(np.float32)

    def jacobian(self, X, th):
        return (self.slope(np.atleast_2d(th)[:, 0])[:, None] * self.m(X)[None])[:, :, None]

    def parts(self, X, mid):
        """([d][cells, rows], what no parameter moves [rows])"""
        return [self.curve(mid)[:, None] * self.m(X)[None]], np.zeros(len(X))

    def own_parts(self, X, centres):
        return self.ysim(X, centres)[:, None]

    def best(self, th, b):
        """theta in the box that minimises E (g(th) m(x) + b - g(theta) m(x))^2; the mean of m is sqrt(12 / 13), that of m^2 is 1."""
        u = self.curve(th) + np.asarray(b, float) * np.sqrt(12.0 / 13.0)
        return (np.interp(u, self.g, self.at) - LOW) / MINUTES

    def least(self, X, y) -> float:
        """Least SSE over the box: the response is g m(x) with g free between its ends."""
        m = self.m(X)
        u = np.clip(m @ y / (m @ m), self.g[0], self.g[-1])
        return float(((y - u * m) ** 2).sum())


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """Seed by seed, so that a stopped run has whole seeds."""
    return [Unit(c, s) for s in (SEEDS if real else TRIAL[:streams]) for c in CELLS]


def guard(real: bool, *numbers) -> None:
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def visit_order(rng) -> np.ndarray:
    names = np.repeat(np.arange(LAST + 1), [VISITS] * LAST + [MORE])
    while True:
        o = rng.permutation(names)
        if (np.diff(o) != 0).all() and ((o[:-1] == NOISY) & (o[1:] == NEAR)).any():
            return o


@functools.lru_cache(len(CELLS))
def make(u: Unit, real: bool = False) -> MS.Stream:
    guard(real, u.seed)
    if u.cell not in CELLS or u.seed not in (SEEDS if real else TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    place, shape, noise = u.cell
    fam, gen = Family(shape, TOP[place]), lambda k: np.random.default_rng([TAG, u.seed, k])
    order, sign = visit_order(gen(1)), gen(2).choice([-1.0, 1.0], LAST + 1)
    n, level = len(order) * LENGTH, np.repeat(order, LENGTH)
    X, e = gen(3).random((n, ROWS, 1)), gen(4).standard_normal((n, ROWS))
    th = (np.array([*OTHERS, END[place]])[level] - LOW) / MINUTES
    told = np.where((level == NOISY) & (noise == "M"), LOUD, QUIET) ** 2
    clean = np.array([fam.ysim(x, [[v]])[0] for x, v in zip(X, th)])
    Y = clean + (OFFSET * sign[level])[:, None] + np.sqrt(told - OFFSET ** 2)[:, None] * e
    s2 = np.array([max(NOISE ** 2, fam.least(x, y) / ROWS) for x, y in zip(X, Y)])
    return MS.Stream(u.cell, u.seed, fam, X, Y, th[:, None], s2, order, LENGTH, 1, 0.0, dict(clean=clean, best=fam.best(th, OFFSET * sign[level]), segments=[(i * LENGTH, LENGTH, int(o)) for i, o in enumerate(order)], told=told, sign=sign))


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    out = cut_(st, batches)
    out.info.update({k: st.info[k][:batches] for k in ("told", "best")})
    return out
