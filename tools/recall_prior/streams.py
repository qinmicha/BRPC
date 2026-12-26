"""The streams of v5.32 (docs/notes/v532_spec.md, binding).  Exact returns in all of them.

    C    d = 5: v5.31's cell C (tools/recall_several/streams.py), generator unchanged: 5 levels uniform in the box x 3 visits x 10 batches of 20 rows, simulator with a discrepancy
    K    the same with levels normal around a centre, sd SPREAD per coordinate, the centre uniform on CENTRE: the decisive cell
    N    levels as in K, 15 of them, one visit each: nothing returns
    R4   EXPLORATORY: redraws of the plant's 1,200 rows, 288 batches of 4 rows, one parameter, built by v5.22's code (recall_compare.streams).  Stream seed = split id = particle seed
A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody: every builder here asks `guard`.
DEVELOPMENT: the seeds TRIAL, and the three old redraws of R4."""
from __future__ import annotations

import functools
import os
from typing import List, NamedTuple

import numpy as np

from tools.recall_compare import streams as S4
from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import fail

STUDY = dict(C=range(32100, 32124), K=range(32140, 32176), N=range(32200, 32224), R4=range(4700, 4712))
CELLS, PLANT = ("C", "K", "N"), "R4"
BLOCKS = ((32100, 32299), (4700, 4739))                  # of the study
TRIAL, OLD = range(31000, 31100), tuple((1080 + i, 400 + 10 * i) for i in range(3))                    # of development
CHECKS = "V532_CHECKS"                                   # set by test_v532.py for itself and for the launches it starts
TAG, D = 532, 5
CENTRE, SPREAD = (0.9, 2.1), 0.3
LEVELS = dict(C=(5, 3, 10), K=(5, 3, 10), N=(15, 1, 10))  # levels, visits, batches of a visit


class Unit(NamedTuple):
    cell: str
    seed: int
    split: int = 0                                       # of an R4 redraw

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """All units of the study, or the first `streams` of every cell of a development launch."""
    if real:
        return [Unit(c, s, s if c == PLANT else 0) for c, v in STUDY.items() for s in v]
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


def clustered(n: int, truth, r) -> np.ndarray:
    centre, out = r.uniform(*CENTRE, D), []
    while len(out) < n:
        th = centre + SPREAD * r.standard_normal(D)
        if ((th > S5.INSIDE[0]) & (th < S5.INSIDE[1])).all() and MS.far(th, out, S5.APART) and truth.sound(th, True):
            out.append(th)
    return np.array(out)


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """A stream of C, K or N.  info: segments [(first batch, batches, level)]; clean, the noiseless responses, which nothing here reads."""
    check(u, real)
    if u.cell not in CELLS:
        fail(f"{u.name}: plant() builds it")
    gen = lambda k: np.random.default_rng([S5.TAG, D, u.seed, k, S5.KINDS.index("C")] if u.cell == "C" else [TAG, u.seed, k, ord(u.cell)])
    (n, visits, length), truth, r = LEVELS[u.cell], S5.Truth("C", D, u.seed), gen(3)
    at = S5.levels(n, D, truth, r, dict(levels=0)) if u.cell == "C" else clustered(n, truth, r)
    order = np.arange(n) if visits == 1 else MS.visit_order(n, visits, r)
    th, r = np.repeat(at[order], length, 0), gen(4)
    X = r.random((len(th), S5.ROWS, S5.INPUTS))
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    Y = clean + S5.NOISE * r.standard_normal(clean.shape)
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, th, S5.noise(truth.fam, X, Y), order, length, 1, 0.0, dict(clean=clean, segments=[(i * length, length, int(o)) for i, o in enumerate(order)]))


def plant(u: Unit, real: bool = False):
    """A redraw of R4 with the plant's responses, as recall_compare.streams gives it."""
    check(u, real)
    return S4.make(S4.Unit(u.cell, u.seed, u.split, u.split), True)
