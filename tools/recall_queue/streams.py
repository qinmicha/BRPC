"""The streams of v5.45 (docs/notes/v545_spec.md, binding): the queueing network, 16 regimes of 8 batches of 4 rows, 15 changes; a regime is a product, its theta three mean service times.

    Dret Eret     the four published products (network.py: MEANS), each made four times in an order drawn by seed: 12 of the 15 changes are returns
    Dnew Enew     16 different products, each mean service time uniform between the least and the largest published one: no returns
    Dnear Enear   as ret, but four products CLOSE TOGETHER about one drawn like those of `new`: the PHYSICAL thetas of any two are 2 posterior sds of one visit apart, per coordinate in the root mean square of that posterior's own metric
D, E: the service SCVs, published names.  The cells of a letter with the same seed share the arrival rates, the outputs, the seeds of the runs and the order (ret, near).
A stream's theta is the PROJECTION (simulator.py: product); the physical one stands in info."""
from __future__ import annotations

import functools
import math
import os
from dataclasses import replace
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import fail
from . import network as N
from . import simulator as M


class Cell(NamedTuple):
    family: str                                          # D, E
    kind: str                                            # ret, new, near


CELLS: Dict[str, Cell] = {f"{f}{k}": Cell(f, k) for k in ("ret", "new", "near") for f in "DE"}
CLAIMS = ("Dret", "Eret", "Dnew", "Enew")
STREAMS, CHOSEN, FEWER = 20, 8, 5                        # test streams of a cell; choice streams of a cell of the claims, of a near cell
SEEDS = dict(D=range(48000, 48000 + STREAMS), E=range(48100, 48100 + STREAMS))
CHOICE = dict(D=range(48200, 48200 + CHOSEN), E=range(48300, 48300 + CHOSEN))
BLOCK, TRIAL = (48000, 48399), range(48900, 48950)       # of the study; of development
CHECKS = "V545_CHECKS"                                   # set by test_v545.py for itself and for the launches it starts
TAG, PRODUCTS, VISITS, LENGTH, ROWS = 545, 4, 4, 8, 4
REGIMES = PRODUCTS * VISITS
CHANGES, NEAR = REGIMES - 1, 2.0
RANGE = tuple(zip(*((min(v), max(v)) for v in zip(*N.MEANS.values()))))                 # of `new`: ((lowest three), (highest three))


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def scores(cell: str) -> tuple:
    return ("FIRST", "ALL") if CELLS[cell].kind == "new" else ("RET", "LATE", "FIRST", "ALL")


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items()]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """Development: from the end of TRIAL, so other streams than the test's there too."""
    return [Unit(c, (CHOICE[v.family] if real else TRIAL[-streams:])[k]) for k in range(CHOSEN if real else streams) for c, v in CELLS.items() if not real or c in CLAIMS or k < FEWER]


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def anywhere(r) -> np.ndarray:
    """A product of `new`."""
    return r.uniform(*RANGE)


def close(scv: str, r, folder=None) -> np.ndarray:
    """Four products, the corners of a regular tetrahedron in the metric of the posterior of one visit at its middle, which is a product of `new`; turned at random; drawn again if a corner leaves RANGE by more than a tenth."""
    corners = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) / math.sqrt(8.0)                                 # one apart from each other
    lo, hi = np.array(RANGE)
    for _ in range(1000):
        m = anywhere(r)
        L = np.linalg.cholesky(M.known(scv, m, folder).spread / (LENGTH * ROWS))
        turn = np.linalg.qr(r.standard_normal((M.D, M.D)))[0]
        out = M.minutes(M.units(m) + NEAR * math.sqrt(M.D) * corners @ turn.T @ L.T)
        if (out >= lo - 0.1 * (hi - lo)).all() and (out <= hi + 0.1 * (hi - lo)).all():
            return out
    fail(f"{scv}: no four products close together")


def apart(true: list) -> List[float]:
    """The distances between the PROJECTIONS of products, every pair, in posterior sds of one visit per coordinate (the mean of the products' spreads)."""
    L = np.linalg.cholesky(np.mean([p.spread for p in true], 0) / (LENGTH * ROWS))
    x = np.linalg.solve(L, np.array([p.projection for p in true]).T).T
    return [float(np.sqrt(((x[i] - x[j]) ** 2).mean())) for i in range(len(x)) for j in range(i)]


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  folder: where what is true of a product is kept.  info, which no arm sees: segments [(first batch, batches, product)]; physical [batches, d], box units; means
    [products, 3]; told [batches], the residual variance; error [products], the part of it that is QNA's; rival [products], simulator.py: Product; apart [pairs], `apart`."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    gen = lambda k: np.random.default_rng([TAG, "DE".index(c.family), u.seed, k])
    r, T = gen(1), REGIMES * LENGTH
    rate, output, runs = r.uniform(*M.RATES, (T, ROWS)), r.integers(M.OUTPUTS, size=(T, ROWS)), r.integers(2 ** 62, size=(T, ROWS))
    order = np.arange(REGIMES) if c.kind == "new" else np.array([int(o) for o in MS.visit_order(PRODUCTS, VISITS, gen(2))])
    means = np.array(list(N.MEANS.values())) if c.kind == "ret" else close(c.family, gen(3), folder) if c.kind == "near" else np.array([anywhere(r) for r in [gen(4)] for _ in order])
    true = [M.known(c.family, m, folder) for m in means]
    of = np.repeat(order, LENGTH)
    X, fam = M.inputs(rate, output), M.Network(c.family)
    Y = M.measured(c.family, np.repeat(means[of], ROWS, 0), rate.ravel(), output.ravel(), runs.ravel()).reshape(T, ROWS)
    pick = lambda k: np.array([getattr(p, k) for p in true])
    return MS.Stream(u.cell, u.seed, fam, X, Y, pick("projection")[of], S5.noise(fam, X, Y), order, LENGTH, 1, 0.0,
                     dict(segments=[(i * LENGTH, LENGTH, int(o)) for i, o in enumerate(order)], physical=pick("physical")[of], means=means.tolist(), told=(pick("error") + pick("noise"))[of], error=pick("error").tolist(), rival=pick("rival").tolist(), apart=apart(true)))


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    seg = [(a, min(n, batches - a), o) for a, n, o in st.info["segments"] if a < batches]
    return replace(st, X=st.X[:batches], Y=st.Y[:batches], theta=st.theta[:batches], s2=st.s2[:batches], order=np.array([o for *_, o in seg]), info=dict(st.info, segments=seg, **{k: st.info[k][:batches] for k in ("told", "physical")}))
