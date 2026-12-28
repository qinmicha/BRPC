"""The streams of v5.37 (docs/notes/v537_spec.md, binding): v5.31's simulator and error function (tools/recall_several/streams.py), 15 regimes of 10 batches, one error function a stream, v5.33's check that
the response identifies every theta (tools/recall_range/streams.py: identified).

    R20, R4   5 parameters, 20 and 4 rows a batch: 5 levels x 3 visits, exact returns
    N20, N4   nothing returns: R's streams with every later visit replaced by a level of its own
    S4        R4's streams with SHARED errors: the rows of a batch lie together, in one of BINS equal parts of every input, so that they share most of the simulator's error; over the batches the inputs are
              uniform as in R4
    C1, S1    1 parameter, 4 rows, streams of their own: independent inputs, and the same with clustered inputs
Cells with the same seed and number of parameters are ONE stream under several conditions: same first visits, error function and noise draws; R4 has the first rows of R20.  A stream of the study is built by
a job of the study alone, and while checks run (CHECKS in the environment) by nobody: every builder here asks `guard`.  DEVELOPMENT: the seeds TRIAL."""
from __future__ import annotations

import functools
import os
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_range.scores import THETA
from tools.recall_range.streams import identified, variance
from tools.recall_several import streams as S5

from . import fail


class Cell(NamedTuple):
    d: int = 5
    rows: int = 4
    returns: bool = True
    shared: bool = False


CELLS: Dict[str, Cell] = dict(R20=Cell(rows=20), R4=Cell(), N20=Cell(rows=20, returns=False), N4=Cell(returns=False), S4=Cell(shared=True), C1=Cell(d=1), S1=Cell(d=1, shared=True))
RIVALS = tuple(c for c, v in CELLS.items() if v.d == 5)  # the cells in which the paper's code runs
SEEDS = {5: range(37000, 37024), 1: range(37100, 37124)}  # test streams, by the number of parameters
CHOICE = range(37200, 37212)                             # streams on which the rival's configuration is chosen; none of our filters runs there
BLOCK, TRIAL = (37000, 37299), range(37900, 37950)       # of the study; of development
CHECKS = "V537_CHECKS"                                   # set by test_v537.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST = 537, 5, 3, 10, 20    # MOST: rows drawn for a batch; a cell uses the first ones
BINS = 10


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def scores(cell: str) -> tuple:
    """The scores of tools/recall_range/scores.py that a cell has: without returns there is neither RET nor LATE."""
    return THETA if CELLS[cell].returns else ("FIRST", "ALL")


def claimed(cell: str) -> tuple:
    """The scores for which a rival is chosen.  On LATE and FIRST the one chosen for ALL stands in."""
    return tuple(s for s in scores(cell) if s in ("RET", "ALL"))


def units(real: bool, streams: int = 1) -> List[Unit]:
    """The test streams of the study, or the first `streams` of every cell of a development launch."""
    return [Unit(c, s) for c, v in CELLS.items() for s in (SEEDS[v.d] if real else TRIAL[:streams])]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """The streams on which the rival is chosen.  Development: seeds from the end of TRIAL, so that they are others than the test streams' there too."""
    return [Unit(c, s) for c in RIVALS for s in (CHOICE if real else TRIAL[-streams:])]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; told [batches], the mean square of
    y - f(x, theta) in the regime over uniform inputs, noise and simulator's error together; share, the part of the error's variance that is common to a batch; drawn; truth."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, n, gen = S5.Truth("C", c.d, u.seed), LEVELS * VISITS, lambda k: np.random.default_rng([TAG, c.d, u.seed, k])
    r, drawn, at = gen(3), dict(levels=0, refused=0), []
    order = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    while len(at) < (LEVELS if c.returns else n):        # the first LEVELS are the same with and without returns
        th = r.uniform(*S5.INSIDE, c.d)
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART):
            if identified(truth, th):
                at.append(th)
            else:
                drawn["refused"] += 1
    if not c.returns:
        more = iter(range(LEVELS, n))
        order = [o if o not in order[:i] else next(more) for i, o in enumerate(order)]
    r = gen(4)
    X, e = r.random((n * LENGTH, MOST, S5.INPUTS))[:, :c.rows], r.standard_normal((n * LENGTH, MOST))[:, :c.rows]
    if c.shared:
        X = (gen(5).integers(BINS, size=(n * LENGTH, 1, S5.INPUTS)) + X) / BINS
    level = np.repeat(order, LENGTH)
    th = np.array(at)[level]
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    err = clean - np.array([truth.fam.ysim(x, v)[0] for x, v in zip(X, th)])
    return MS.Stream(u.cell, u.seed, truth.fam, X, clean + S5.NOISE * e, th, S5.noise(truth.fam, X, clean + S5.NOISE * e), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=np.array([variance(truth, v) for v in at])[level], share=shared(err), drawn=drawn, truth=truth))


def shared(err: np.ndarray) -> float:
    """Correlation of the simulator's errors [batches, rows] of two rows of a batch: one-way analysis of variance."""
    n = err.shape[1]
    within, between = err.var(1, ddof=1).mean(), n * err.mean(1).var(ddof=1)
    return float((between - within) / (between + (n - 1) * within))


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    out = S5.cut(st, batches)
    out.info["told"] = out.info["told"][:batches]        # cut() gives info a dict of its own
    return out
