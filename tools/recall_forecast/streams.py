"""The streams of v5.47 (docs/notes/v547_spec.md, binding): v5.45's queue and two cells of v5.46, built by their own code with this study's seeds and tag.

    Dret Eret Dnew Enew Enear     tools/recall_queue/streams.py: 16 regimes of 8 batches of 4 rows; four published products four times each, 16 different products, four products close together
    Ac10 Bc10                     tools/recall_pop/streams.py: 15 regimes of 8 batches of 4 rows, products alike, 10 of 14 changes are returns"""
from __future__ import annotations

import functools
import os
from types import SimpleNamespace
from typing import Dict, List, NamedTuple

from tools.recall_fast import screened
from tools.recall_fast.filters import own
from tools.recall_multi import streams as MS
from tools.recall_pop import streams as S46
from tools.recall_pop.streams import cut                                       # noqa: F401
from tools.recall_queue import streams as S45

from . import fail


class Cell(NamedTuple):
    family: str                                          # D, E, A, B
    kind: str


CELLS: Dict[str, Cell] = {c: Cell(c[0], c[1:]) for c in ("Dret", "Eret", "Dnew", "Enew", "Enear", "Ac10", "Bc10")}
QUEUE = tuple(c for c in CELLS if c in S45.CELLS)
STREAMS, CHOSEN = 20, 5                                  # test streams and choice streams of a cell
SEEDS = {f: range(50000 + 100 * i, 50000 + 100 * i + STREAMS) for i, f in enumerate("DEAB")}
CHOICE = {f: range(50050 + 100 * i, 50050 + 100 * i + CHOSEN) for i, f in enumerate("DEAB")}
BLOCK, TRIAL = (50000, 50399), range(50900, 50950)       # of the study; of development
CHECKS = "V547_CHECKS"                                   # set by test_v547.py for itself and for the launches it starts
TAG, LENGTH, ROWS = 547, 8, 4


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


def mine(f, seed: int, **names):
    """A finished builder with this study's tag.  It is told that the seed is one of development; what may be built is decided by `make` here."""
    return own(f.__wrapped__, TAG=TAG, TRIAL=(seed,), guard=lambda *a: None, **names)


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit.  folder: where what is true of the queue's products and which thetas are identified is kept.  info: as there; told [batches], the residual variance about f at theta."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    if u.cell in QUEUE:
        return mine(S45.make, u.seed)(S45.Unit(*u), False, folder)
    other = SimpleNamespace(**dict(vars(S46), TAG=TAG, TRIAL=(u.seed,), make=SimpleNamespace(__wrapped__=mine(S46.make, u.seed)), world=SimpleNamespace(__wrapped__=mine(S46.world, u.seed))))       # v5.46's module for this seed
    return screened.make(other, S46.Unit(*u), folder) if folder else mine(S46.make, u.seed, world=other.world.__wrapped__)(S46.Unit(*u), False, None)
