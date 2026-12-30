"""The streams of v5.40 (docs/notes/v540_spec.md, binding): the simulator and the error of simulator.py, 5 parameters, 15 regimes of 10 batches, 14 changes, exact returns.

    S10   10 of the 14 changes are returns: 5 levels x 3 visits, v5.37's R          S7, S4   7 and 4 of them          S0   none, v5.37's N          4 rows a batch
    T4    S4's streams with 20 rows a batch
The cells of a seed are ONE stream under several conditions.  Of S10's ten later visits, S7, S4 and S0 keep the first 7, 4 and 0 of one random order as returns; each of the others gets a level of its own, the
same in every cell that replaces it.  First visits, error, inputs and noise draws are the same, and S4 has the first rows of T4.  A stream of the study is built by a job of the study alone, and while checks
run (CHECKS in the environment) by nobody: every builder here asks `guard`.  DEVELOPMENT: the seeds TRIAL."""
from __future__ import annotations

import functools
import os
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_range.scores import THETA
from tools.recall_range.streams import variance
from tools.recall_several import streams as S5

from . import fail
from .simulator import D, INPUTS, Truth, identified


class Cell(NamedTuple):
    returns: int                                         # of CHANGES
    rows: int = 4


CELLS: Dict[str, Cell] = dict(S10=Cell(10), S7=Cell(7), S4=Cell(4), S0=Cell(0), T4=Cell(4, rows=20))
CURVE = ("S10", "S7", "S4", "S0")                        # the cells with 4 rows, from the highest share down
STREAMS = dict(S10=48, S7=48, S4=48, S0=48, T4=24)       # test streams of a cell: the first seeds of SEEDS
SEEDS, CHOICE = range(40000, 40048), range(40200, 40212)                     # test streams; those on which the rival's configuration is chosen, where none of our filters runs
BLOCK, TRIAL = (40000, 40399), range(40900, 40950)       # of the study; of development
CHECKS = "V540_CHECKS"                                   # set by test_v540.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST = 540, 5, 3, 10, 20    # MOST: rows drawn for a batch; a cell uses the first ones
CHANGES = LEVELS * VISITS - 1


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
    return [Unit(c, s) for c in CELLS for s in (SEEDS[:STREAMS[c]] if real else TRIAL[:streams])]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """The streams on which the rival is chosen.  Development: seeds from the end of TRIAL, so that they are others than the test streams' there too."""
    return [Unit(c, s) for c in CELLS for s in (CHOICE if real else TRIAL[-streams:])]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def orders(r) -> Dict[int, List[int]]:
    """{returns: level of every regime}.  Levels 0 .. LEVELS - 1 are S10's; the level LEVELS + j belongs to the j-th later visit and stands there in every cell that does not keep it as a return."""
    base = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    later = [i for i, o in enumerate(base) if o in base[:i]]
    rank = {int(i): k for k, i in enumerate(r.permutation(later))}
    return {n: [o if i not in rank or rank[i] < n else LEVELS + later.index(i) for i, o in enumerate(base)] for n in sorted({c.returns for c in CELLS.values()})}


@functools.lru_cache(2)
def world(seed: int, real: bool = False) -> tuple:
    """What the cells of a seed share: (truth, the levels, orders, X, noise draws, what was counted while levels were drawn).  All levels of S0 are drawn for every cell."""
    guard(real, seed)
    if not (seed in (*SEEDS, *CHOICE) if real else seed in TRIAL):
        fail(f"{seed}: not a stream of {'the study' if real else 'development'}")
    gen, n = lambda k: np.random.default_rng([TAG, seed, k]), CHANGES + 1
    truth, r, drawn, at = Truth((TAG, seed, 0)), gen(3), dict(levels=0, refused=0), []
    order = orders(r)
    while len(at) < n:
        th = r.uniform(*S5.INSIDE, D)
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART):
            if identified(truth, th):
                at.append(th)
            else:
                drawn["refused"] += 1
    r = gen(4)
    return truth, np.array(at), order, r.random((n * LENGTH, MOST, INPUTS)), r.standard_normal((n * LENGTH, MOST)), drawn


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; told [batches], the mean square of
    y - f(x, theta) in the regime over uniform inputs, noise and simulator's error together; drawn; truth."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, at, order, X, e, drawn = world(u.seed, real)
    order, X, e = order[c.returns], X[:, :c.rows].copy(), e[:, :c.rows]
    level = np.repeat(order, LENGTH)
    clean = np.array([truth(x, at[l]) for x, l in zip(X, level)])
    Y = clean + S5.NOISE * e
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, at[level], S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=np.array([variance(truth, v) for v in at])[level], drawn=dict(drawn), truth=truth))


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    out = S5.cut(st, batches)
    out.info["told"] = out.info["told"][:batches]        # cut() gives info a dict of its own
    return out
