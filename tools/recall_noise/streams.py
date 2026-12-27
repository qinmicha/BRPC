"""The streams of v5.36 (docs/notes/v536_spec.md, binding): v5.31's simulator and error function (tools/recall_several/streams.py), 5 levels x 3 visits x 10 batches, exact returns, one error function
a stream, v5.33's check that the response identifies theta (tools/recall_range/streams.py: identified).

    R4      5 parameters, 4 rows a batch
    R20     5 parameters, 20 rows: R4's streams with the rest of their rows
    V4      R4's streams with loud noise, sd LOUD, in LOUDER of the five levels: the residual variance differs between regimes and comes back with its level
    C4      1 parameter, 4 rows, streams of their own
    PLANT   EXPLORATORY: redraws of the real plant's 1,200 rows, 288 batches of 4 rows, one parameter, as in v5.32 (tools/recall_compare/streams.py).  Stream seed = split = particle seed
R4, R20 and V4 of a seed are ONE stream under three conditions.  A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody: every
builder here asks `guard`.  DEVELOPMENT: the seeds TRIAL and the three old redraws OLD."""
from __future__ import annotations

import functools
import os
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_compare import streams as S4
from tools.recall_multi import streams as MS
from tools.recall_range.streams import identified, variance
from tools.recall_several import streams as S5

from . import fail


class Cell(NamedTuple):
    d: int = 5
    rows: int = 4
    loud: bool = False


CELLS: Dict[str, Cell] = dict(R4=Cell(), R20=Cell(rows=20), V4=Cell(loud=True), C4=Cell(d=1))
PLANT = "PLANT"
SEEDS = {5: range(36000, 36024), 1: range(36200, 36224)}  # by the number of parameters
REDRAWS = range(4800, 4804)
BLOCKS = ((36000, 36299), (4800, 4839))                  # of the study
TRIAL, OLD = range(36900, 36950), tuple((1080 + i, 400 + 10 * i) for i in range(3))                    # of development
CHECKS = "V536_CHECKS"                                   # set by test_v536.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST = 536, 5, 3, 10, 20    # MOST: rows drawn for a batch; a cell uses the first ones
LOUD, LOUDER = 0.6, 2                                    # noise sd, and in how many of the levels; S5.NOISE = 0.2 in the others


class Unit(NamedTuple):
    cell: str
    seed: int
    split: int = 0                                       # of a redraw

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """All units of the study, or the first `streams` of every cell of a development launch."""
    if real:
        return [Unit(c, s) for c, v in CELLS.items() for s in SEEDS[v.d]] + [Unit(PLANT, s, s) for s in REDRAWS]
    return [Unit(c, s) for c in CELLS for s in TRIAL[:streams]] + [Unit(PLANT, *v) for v in OLD[:streams]]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's blocks of numbers to everybody but a job of the study, and to all while checks run."""
    if any(lo <= int(n) <= hi for n in numbers for lo, hi in BLOCKS):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def check(u: Unit, real: bool) -> None:
    guard(real, u.seed, u.split)
    if not (u in units(True) if real else (u.seed, u.split) in OLD if u.cell == PLANT else u.cell in CELLS and u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm but `told` sees: clean, the noiseless responses; segments [(first batch, batches, level)]; told [batches], the mean square of
    y - f(x, theta) in the batch's regime, noise and simulator's error together; drawn; truth."""
    check(u, real)
    if u.cell not in CELLS:
        fail(f"{u.name}: plant() builds it")
    c = CELLS[u.cell]
    truth, n, gen = S5.Truth("C", c.d, u.seed), LEVELS * VISITS, lambda k: np.random.default_rng([TAG, c.d, u.seed, k])
    r, drawn, at = gen(3), dict(levels=0, refused=0), []
    order = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    while len(at) < LEVELS:
        th = r.uniform(*S5.INSIDE, c.d)
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART):
            if identified(truth, th):
                at.append(th)
            else:
                drawn["refused"] += 1
    sd = np.full(LEVELS, S5.NOISE)
    if c.loud:
        sd[gen(6).permutation(LEVELS)[:LOUDER]] = LOUD
    r = gen(4)
    X, e = r.random((n * LENGTH, MOST, S5.INPUTS))[:, :c.rows], r.standard_normal((n * LENGTH, MOST))[:, :c.rows]
    level = np.repeat(order, LENGTH)
    th = np.array(at)[level]
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    Y = clean + sd[level][:, None] * e
    told = np.array([variance(truth, v) - S5.NOISE ** 2 + q ** 2 for v, q in zip(at, sd)])[level]
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, th, S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=told, drawn=drawn, truth=truth))


def plant(u: Unit, real: bool = False):
    """A redraw of the plant's rows with the plant's responses, as recall_compare.streams gives it."""
    check(u, real)
    return S4.make(S4.Unit("R4", u.seed, u.split, u.split), True)
