"""The streams of v5.50 (docs/notes/v550_spec.md, binding), built by the code of finished studies with this study's seeds and tag.

    c0 c10 u0 u10 h0   tools/recall_pop/streams.py (v5.46): 15 regimes of 8 batches of 4 rows; A, B five parameters, D the queue with three; products alike, spread, in two groups; 0 or 10 returns
    r30 s30            the same builder, products alike, 30 regimes, 5 products, 6 rounds.  r30: a FIXED ORDER that repeats, A B C D E A B ..; s30: the same first round, every later one shuffled by itself, no product twice
                       in a row.  The same products, inputs and noise draws in both
    Dret Eret Dnew Enew Enear   tools/recall_queue/streams.py (v5.45): 16 regimes of 8 batches of 4 rows, for the forecasts
The cells of a family with the same seed share the simulator's error, inputs and noise draws; a seed of Dret is not a seed of Dc0."""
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
    family: str                                          # A, B, D of v5.46; Q, E: v5.45's queue with the service laws D and E
    kind: str


class Order(NamedTuple):
    products: int
    rounds: int
    shuffled: bool

    @property
    def regimes(self) -> int:
        return self.products * self.rounds

    @property
    def returns(self) -> int:
        return self.regimes - self.products


ROUND: Dict[str, Order] = {"r30": Order(5, 6, False), "s30": Order(5, 6, True)}
QUEUE = ("Dret", "Eret", "Dnew", "Enew", "Enear")
CELLS: Dict[str, Cell] = {**{c: Cell("Q" if c[0] == "D" else "E", c[1:]) for c in QUEUE}, **{f"{f}{k}": Cell(f, k) for k in ("c0", "c10", "u0", "u10", "h0", *ROUND) for f in "ABD" if k != "h0" or f != "D"}}
STREAMS, CHOSEN = 16, 0                                   # test streams of a cell; nothing is chosen
SEEDS = {"A": range(55000, 55000 + STREAMS), "B": range(55100, 55100 + STREAMS), "D": range(55200, 55200 + STREAMS), "Q": range(55250, 55250 + STREAMS), "E": range(55300, 55300 + STREAMS)}
BLOCK, TRIAL = (55000, 55399), range(55900, 55950)       # of the study; of development
CHECKS = "V550_CHECKS"                                   # set by test_v550.py for itself and for the launches it starts
TAG = 550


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
    """Nothing is chosen here."""
    return []


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def sequence(o: Order, r) -> List[int]:
    """The product of every regime."""
    out = list(range(o.products))
    while len(out) < o.regimes:
        new = r.permutation(o.products).tolist() if o.shuffled else list(range(o.products))
        if new[0] != out[-1]:
            out += new
    return out


def module(cell: Cell, seed: int) -> SimpleNamespace:
    """v5.46's module for this seed, and, in a cell of ROUND, for its order.  Its builder is told that the seed is one of development; what may be built is decided by `make` here."""
    names = dict(TAG=TAG, TRIAL=(seed,), guard=lambda *a: None)
    if cell.kind in ROUND:
        o = ROUND[cell.kind]
        names.update(REGIMES=o.regimes, Y_SHAPE=(o.regimes * S46.LENGTH, S46.ROWS), CELLS={f"{cell.family}{cell.kind}": S46.Cell(cell.family, "c", o.returns)}, orders=lambda r: {o.returns: sequence(o, r)})
    world = own(S46.world.__wrapped__, **names)
    return SimpleNamespace(**dict(vars(S46), **names, world=SimpleNamespace(__wrapped__=world), make=SimpleNamespace(__wrapped__=own(S46.make.__wrapped__, **names, world=world))))


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit.  folder: where what is true of the queue's products and which thetas are identified is kept."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in units(True) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    if u.cell in QUEUE:
        return own(S45.make.__wrapped__, TAG=TAG, TRIAL=(u.seed,), guard=lambda *a: None)(S45.Unit(*u), False, folder)
    m = module(CELLS[u.cell], u.seed)
    return screened.make(m, S46.Unit(*u), folder) if folder and CELLS[u.cell].family != "D" else m.make.__wrapped__(S46.Unit(*u), False, folder)
