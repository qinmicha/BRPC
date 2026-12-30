"""The streams of part A of v5.42 (docs/notes/v542_spec.md, binding): 5 parameters, 4 rows a batch, 15 regimes of 10 batches, 14 changes, both simulator families.

    A10, A4, A0   v5.37's family (tools/recall_several/streams.py), 10, 4 and 0 of the 14 changes are exact returns
    B10, B4, B0   v5.40's family (tools/recall_share/simulator.py), the same
    A10n          A10 with NEAR returns: every return is moved from its level's last theta by sqrt(5) L u, |u| = 1, L L' the local posterior covariance after that visit, so by one posterior sd per coordinate
                  in the root mean square (tools/recall_range/streams.py: factor)
The cells of a family with the same seed are ONE stream under several conditions, as in v5.40: 4/14 and 0 keep the first 4 and 0 of one random order of A10's returns, each of the others gets a level of its
own; first visits, error, inputs and noise draws are the same.  A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody.  DEVELOPMENT: the seeds
TRIAL.  Part B has no streams of its own: it reads those of v5.40 (tools/recall_share/streams.py)."""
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

from . import fail


class Cell(NamedTuple):
    family: str
    returns: int                                         # of CHANGES
    near: bool = False


CELLS: Dict[str, Cell] = dict(A10=Cell("A", 10), A4=Cell("A", 4), A0=Cell("A", 0), B10=Cell("B", 10), B4=Cell("B", 4), B0=Cell("B", 0), A10n=Cell("A", 10, True))
STREAMS = 32
SEEDS = dict(A=range(44000, 44000 + STREAMS), B=range(44100, 44100 + STREAMS))             # test streams
CHOICE = dict(A=range(44200, 44212), B=range(44300, 44312))                                # those on which SW's setting is chosen, where none of our filters runs
BLOCK, TRIAL = (44000, 44399), range(44900, 44950)       # of the study; of development
CHECKS = "V542_CHECKS"                                   # set by test_v542.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, ROWS, D, INPUTS = 542, 5, 3, 10, 4, 5, 8
CHANGES, STEP, TRIES = LEVELS * VISITS - 1, math.sqrt(D), 200


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def scores(cell: str) -> tuple:
    """The scores of tools/recall_range/scores.py that a cell has."""
    return ("RET", "LATE", "FIRST", "ALL") if CELLS[cell].returns else ("FIRST", "ALL")


def units(real: bool, streams: int = 1) -> List[Unit]:
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items()]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """Development: seeds from the end of TRIAL, others than the test streams' there too."""
    return [Unit(c, s) for c, v in CELLS.items() for s in (CHOICE[v.family] if real else TRIAL[-streams:])]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def identified(family: str, truth, th) -> bool:
    return (R if family == "A" else M).identified(truth, th)


def levels(family: str, seed: int, real: bool = False) -> dict:
    """The levels of a seed for the record of a `levels` job: whether a theta is identified takes most of a minute for them, so it is asked once and not by every job."""
    _, at, *_, drawn = world(family, seed, real)
    return dict(levels=at.tolist(), drawn=dict(drawn))


KNOWN: Dict[tuple, list] = {}                            # {(family, seed): the levels that a `levels` job has found}: `world` then draws the same numbers and looks the answers up


@functools.lru_cache(2)
def world(family: str, seed: int, real: bool = False) -> tuple:
    """What the cells of a seed share: (truth, the levels, orders, X, noise draws, what was counted while levels were drawn)."""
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
            if th.tolist() in KNOWN[family, seed] if (family, seed) in KNOWN else identified(family, truth, th):
                at.append(th)
            else:
                drawn["refused"] += 1
    r = gen(4)
    return truth, np.array(at), order, r.random((n * LENGTH, ROWS, INPUTS)), r.standard_normal((n * LENGTH, ROWS)), drawn


def near(family: str, truth, at: np.ndarray, order: list, X: np.ndarray, seed: int) -> tuple:
    """([regimes, d] theta of every regime when returns are only near, the length of every move in posterior sds per coordinate).  A step that leaves the inside, comes near another level or is not identified is
    drawn again."""
    out, last, moves = [], {}, []
    for i, o in enumerate(order):
        th = at[o]
        if o in last:
            j = last[o]
            L, r = R.factor(truth, out[j], X[j * LENGTH:(j + 1) * LENGTH].reshape(-1, INPUTS)), np.random.default_rng([TAG, "AB".index(family), seed, 5, i])
            others = [v for q, v in zip(order, out) if q != o] + [at[q] for q in {*order} - {o}]
            for _ in range(TRIES):
                u = r.standard_normal(D)
                th = out[j] + STEP * L @ (u / np.linalg.norm(u))
                if (th >= S5.INSIDE[0]).all() and (th <= S5.INSIDE[1]).all() and MS.far(th, others, S5.APART) and identified(family, truth, th):
                    break
            else:
                fail(f"{family} {seed}: no near return found")
            moves.append(float(np.abs(th - out[j]).max()))
        last[o] = i
        out.append(th)
    return np.array(out), moves


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; told [batches], the mean square of y - f(x, theta) in the regime over uniform inputs;
    drawn; moves of near returns; truth."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, at, order, X, e, drawn = world(c.family, u.seed, real)
    order, moves = order[c.returns], []
    of = at[order]
    if c.near:
        of, moves = near(c.family, truth, at, order, X, u.seed)
    clean = np.array([truth(x, of[t // LENGTH]) for t, x in enumerate(X)])
    Y = clean + S5.NOISE * e
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, np.repeat(of, LENGTH, 0), S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], told=np.repeat([R.variance(truth, v) for v in of], LENGTH), drawn=dict(drawn), moves=moves, truth=truth))


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    out = S5.cut(st, batches)
    out.info["told"] = out.info["told"][:batches]
    return out
