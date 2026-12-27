"""The streams of v5.34 (docs/notes/v534_spec.md, binding): v5.32's cells C, K and N (tools/recall_prior/streams.py) with new seeds.

v5.32's `make` accepts its own seeds alone, so its lines stand here again; every part they call is v5.32's or v5.31's, and test_v534.py compares the two builders number for number on development
seeds of v5.32.  A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody.  DEVELOPMENT: TRIAL, and v5.32's development seeds."""
from __future__ import annotations

import os
from typing import List

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_prior import streams as S
from tools.recall_prior.streams import CELLS, LEVELS, Unit
from tools.recall_several import streams as S5

from . import fail

STUDY = dict(C=range(34000, 34048), K=range(34100, 34240), N=range(34250, 34286))
BLOCK, TRIAL = (34000, 34299), range(34900, 34950)       # of the study; of development
CHECKS = "V534_CHECKS"                                   # set by test_v534.py for itself and for the launches it starts


def units(real: bool, streams: int = 1) -> List[Unit]:
    return [Unit(c, s) for c in CELLS for s in (STUDY[c] if real else TRIAL[:streams])]


def guard(u: Unit, real: bool) -> None:
    if BLOCK[0] <= u.seed <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")
    if u.cell not in CELLS or u.seed not in (STUDY[u.cell] if real else (*TRIAL, *S.TRIAL)):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")


def make(u: Unit, real: bool = False) -> MS.Stream:
    guard(u, real)
    gen = lambda k: np.random.default_rng([S5.TAG, S.D, u.seed, k, S5.KINDS.index("C")] if u.cell == "C" else [S.TAG, u.seed, k, ord(u.cell)])
    (n, visits, length), truth, r = LEVELS[u.cell], S5.Truth("C", S.D, u.seed), gen(3)
    at = S5.levels(n, S.D, truth, r, dict(levels=0)) if u.cell == "C" else S.clustered(n, truth, r)
    order = np.arange(n) if visits == 1 else MS.visit_order(n, visits, r)
    th, r = np.repeat(at[order], length, 0), gen(4)
    X = r.random((len(th), S5.ROWS, S5.INPUTS))
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    Y = clean + S5.NOISE * r.standard_normal(clean.shape)
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, th, S5.noise(truth.fam, X, Y), order, length, 1, 0.0, dict(clean=clean, segments=[(i * length, length, int(o)) for i, o in enumerate(order)]))
