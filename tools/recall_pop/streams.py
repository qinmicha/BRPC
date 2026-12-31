"""The streams of v5.46 (docs/notes/v546_spec.md, binding): 15 regimes of 8 batches of 4 rows, 14 changes; three simulators, three laws for the thetas of the products.

    A, B     v5.43's two families (tools/recall_direct/streams.py), 5 parameters: simulator, error of the simulator, noise and the question whether a theta is identified are the same code
    D        v5.45's queueing network (tools/recall_queue/simulator.py), service variability D, 3 parameters
    c0 c10   CLUSTERED: thetas normal with sd SPREAD (0.05 of the box's side) around a centre drawn by the stream; no returns, or 10 of the 14 changes are returns among 5 products
    u0 u10   uniform on the INSIDE of the box, 0.2 to 2.8 in every coordinate: near the law that SW assumes, but not it (half of the box's volume in 5 dimensions lies outside), and nearer to the middle, where T starts
    h0       HARD, A and B alone: two clusters of that sd, one box sd apart in the root mean square of the coordinates, a coin for every product; no returns
    m0       MOVED, A and B alone, fewer streams, no claim: the same two clusters, but the first MOVE regimes come from one and the others from the other; no returns
The order of c10 and u10 is v5.40's: five levels three times each, a level's later visits replaced by new ones where there are fewer returns.  The cells of a family with the same seed share the error of the simulator, inputs, noise draws and order.
For A and B theta is where the simulator is wrong but fits best, by construction; for D the PRODUCT is drawn by the law and theta is its projection.  A theta outside the inside, near another or not identified is drawn
again; a centre around which too many are refused is too."""
from __future__ import annotations

import functools
import math
import os
from dataclasses import replace
from typing import Dict, List, NamedTuple

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_queue import simulator as M45
from tools.recall_range import streams as R
from tools.recall_several import streams as S5
from tools.recall_share import simulator as M40
from tools.recall_switch.streams import identified                               # noqa: F401

from . import fail


class Cell(NamedTuple):
    family: str
    law: str                                             # c, u, h, m
    returns: int


CELLS: Dict[str, Cell] = {f"{f}{l}{r}": Cell(f, l, r) for l, r in (("c", 0), ("c", 10), ("u", 0), ("u", 10), ("h", 0), ("m", 0)) for f in "ABD" if l not in "hm" or f != "D"}
TUNED = tuple(c for c, v in CELLS.items() if v.law == "c")                      # the cells in which BRPC's configuration is chosen here
STREAMS, CHOSEN, FEW = 20, 5, 12                                  # test streams of a cell, choice streams of a cell of TUNED, test streams of a cell of law m
SEEDS = {f: range(49000 + 100 * i, 49000 + 100 * i + STREAMS) for i, f in enumerate("ABD")}
CHOICE = {f: range(49050 + 100 * i, 49050 + 100 * i + CHOSEN) for i, f in enumerate("ABD")}
BLOCK, TRIAL = (49000, 49399), range(49900, 49950)       # of the study; of development
CHECKS = "V546_CHECKS"                                   # set by test_v546.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, ROWS, INPUTS = 546, 5, 3, 8, 4, 8
REGIMES = LEVELS * VISITS
CHANGES, BOX, MOVE = REGIMES - 1, 3.0, 8
SPREAD, BETWEEN = 0.05 * BOX, BOX / math.sqrt(12.0)
CENTRE, PATIENCE = (0.5, 2.5), 200                       # where a centre may lie, in every coordinate; places tried for a product before the centre is drawn again


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def scores(cell: str) -> tuple:
    return ("RET", "LATE", "FIRST", "ALL") if CELLS[cell].returns else ("FIRST", "ALL")


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    return [Unit(c, (SEEDS[v.family] if real else TRIAL)[k]) for k in range(STREAMS if real else streams) for c, v in CELLS.items() if k < FEW or v.law != "m"]


def choice(real: bool, streams: int = 1) -> List[Unit]:
    """Development: from the end of TRIAL, so other streams than the test's there too."""
    return [Unit(c, (CHOICE[CELLS[c].family] if real else TRIAL[-streams:])[k]) for k in range(CHOSEN if real else streams) for c in TUNED]


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


def orders(r) -> Dict[int, List[int]]:
    """{returns: product of every regime}: tools/recall_share/streams.py: orders, for 0 and 10 returns."""
    base = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
    return {10: base, 0: [o if o not in base[:i] else LEVELS + sum(q in base[:j] for j, q in enumerate(base[:i])) for i, o in enumerate(base)]}


def places(law: str, d: int, n: int, r, fits, drawn: dict, late=None) -> tuple:
    """(n thetas by the law, inside, apart from each other, and right in the eyes of `fits`; the cluster of each).  late [n], law m: the cluster of every product."""
    inside = lambda th: (th >= S5.INSIDE[0]).all() and (th <= S5.INSIDE[1]).all()
    while True:
        at, of, bad = [], [], 0
        if law == "c":
            centres = [r.uniform(*CENTRE, d)]
        elif law in "hm":
            u, a = r.standard_normal(d), r.uniform(*CENTRE, d)
            centres = [a, a + BETWEEN * math.sqrt(d) * u / np.linalg.norm(u)]
            if (centres[1] < CENTRE[0]).any() or (centres[1] > CENTRE[1]).any():
                continue
        drawn["centres"] += law != "u"
        while len(at) < n and (law == "u" or bad < PATIENCE):
            k = int(r.integers(2)) if law == "h" else int(late[len(at)]) if law == "m" else 0
            th = r.uniform(*S5.INSIDE, d) if law == "u" else centres[k] + SPREAD * r.standard_normal(d)
            if not inside(th) or not MS.far(th, at, S5.APART):
                continue
            drawn["thetas"] += 1
            if fits(th):
                at.append(th)
                of.append(k)
            else:
                drawn["refused"], bad = drawn["refused"] + 1, bad + 1
        if len(at) == n:
            return np.array(at), np.array(of)


@functools.lru_cache(2)
def world(family: str, seed: int, real: bool = False) -> tuple:
    """What the cells of a seed share: (truth or None, orders, inputs, noise draws or the seeds of the runs)."""
    guard(real, seed)
    if seed not in ((*SEEDS[family], *CHOICE[family]) if real else TRIAL):
        fail(f"{family} {seed}: not a stream of {'the study' if real else 'development'}")
    gen, T = lambda k: np.random.default_rng([TAG, "ABD".index(family), seed, k]), REGIMES * LENGTH
    order, r = orders(gen(3)), gen(4)
    if family == "D":
        return None, order, (r.uniform(*M45.RATES, (T, ROWS)), r.integers(M45.OUTPUTS, size=(T, ROWS))), r.integers(2 ** 62, size=(T, ROWS))
    return S5.Truth("C", 5, seed) if family == "A" else M40.Truth((TAG, seed, 0)), order, r.random((T, ROWS, INPUTS)), r.standard_normal((T, ROWS))


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit, with the noise rule's s2.  folder: where v5.45's truths of products are kept.  info, which no arm sees: segments [(first batch, batches, product)]; drawn; told [batches], the residual
    variance about f at theta; groups [products], 0 or 1, the cluster of each; wrong [batches], the simulator's part of it; and for D physical [batches, d]."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in (*units(True), *choice(True)) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, order, X, e = world(c.family, u.seed, real)
    order, drawn = order[c.returns], dict(centres=0, thetas=0, refused=0)
    r = np.random.default_rng([TAG, "ABD".index(c.family), u.seed, 5, "cuhm".index(c.law)])
    late = np.array([order.index(k) >= MOVE for k in range(max(order) + 1)])
    at, groups = places(c.law, 3 if c.family == "D" else 5, max(order) + 1, r, (lambda th: True) if truth is None else (lambda th: identified(c.family, truth, th)), drawn, late)
    of, segments, more = np.repeat(order, LENGTH), [(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], {}
    if truth is None:
        means, fam = M45.minutes(at), M45.Network("D")
        true = [M45.known("D", m, folder) for m in means]
        rate, output = X
        X = M45.inputs(rate, output)
        Y = M45.measured("D", np.repeat(means[of], ROWS, 0), rate.ravel(), output.ravel(), e.ravel()).reshape(Y_SHAPE)
        theta, wrong = np.array([p.projection for p in true])[of], np.array([p.error for p in true])[of]
        more, told = dict(physical=at[of]), wrong + np.array([p.noise for p in true])[of]
    else:
        fam, theta = truth.fam, at[of]
        Y = np.array([truth(x, th) for x, th in zip(X, theta)]) + S5.NOISE * e
        told = np.array([R.variance(truth, v) for v in at])[of]
        wrong = told - S5.NOISE ** 2
    return MS.Stream(u.cell, u.seed, fam, X.copy(), Y, theta, S5.noise(fam, X, Y), np.array(order), LENGTH, 1, 0.0, dict(segments=segments, drawn=drawn, groups=groups, told=told, wrong=wrong, **more))


Y_SHAPE = (REGIMES * LENGTH, ROWS)


def cut(st: MS.Stream, batches: int) -> MS.Stream:
    """The first batches, for the checks and small development launches; 0: all."""
    if not batches:
        return st
    seg = [(a, min(n, batches - a), o) for a, n, o in st.info["segments"] if a < batches]
    return replace(st, X=st.X[:batches], Y=st.Y[:batches], theta=st.theta[:batches], s2=st.s2[:batches], order=np.array([o for *_, o in seg]),
                   info=dict(st.info, segments=seg, **{k: st.info[k][:batches] for k in ("told", "wrong", "physical") if k in st.info}))
