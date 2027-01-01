"""The streams of v5.48 (docs/notes/v548_spec.md, binding): six cells of v5.46, products alike, built by its own code (tools/recall_pop/streams.py) with this study's seeds and tag."""
from __future__ import annotations

import functools
import os
from types import SimpleNamespace
from typing import List, NamedTuple

from tools.recall_fast import screened
from tools.recall_fast.filters import own
from tools.recall_multi import streams as MS
from tools.recall_pop import streams as S46
from tools.recall_pop.streams import cut                                       # noqa: F401

from . import fail

CELLS = {c: S46.CELLS[c] for c in ("Ac0", "Bc0", "Dc0", "Ac10", "Bc10", "Dc10")}
STREAMS, CHOSEN = 40, 0                                   # test streams of a cell; nothing is chosen
SEEDS = {f: range(51000 + 100 * i, 51000 + 100 * i + STREAMS) for i, f in enumerate("ABD")}
BLOCK, TRIAL = (51000, 51399), range(51900, 51950)       # of the study; of development
CHECKS = "V548_CHECKS"                                   # set by test_v548.py for itself and for the launches it starts
TAG = 548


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


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit.  folder: where what is true of the queue's products and which thetas are identified is kept.  v5.46's builder is told that the seed is one of development; what may be built is decided here."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in units(True) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    mine = lambda f, **names: own(f.__wrapped__, TAG=TAG, TRIAL=(u.seed,), guard=lambda *a: None, **names)
    if CELLS[u.cell].family == "D" or not folder:
        return mine(S46.make, world=mine(S46.world))(S46.Unit(*u), False, folder)
    other = SimpleNamespace(**dict(vars(S46), TAG=TAG, TRIAL=(u.seed,), make=SimpleNamespace(__wrapped__=mine(S46.make)), world=SimpleNamespace(__wrapped__=mine(S46.world))))
    return screened.make(other, S46.Unit(*u), folder)
