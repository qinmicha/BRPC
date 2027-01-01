"""The streams of v5.51 (docs/notes/v551_spec.md, binding): v5.47's seven cells, built by the code of finished studies with this study's seeds and tag, and two in which the products share no error of the simulator.

    Dret Eret Dnew Enew Enear   tools/recall_queue/streams.py
    Ac10 Bc10                   tools/recall_pop/streams.py
    Bown    Bc10's builder and plan, but every product has an error function of its own (tools/recall_share/simulator.py: Truth), drawn from the same law
    Eown    Eret, but for every product QNA's error is taken out of the responses and another function put in, `Error`: of about the same mean square, drawn by itself, orthogonal to the simulator's tangent at theta, so theta is the
            projection still.  It lies in the span of the supplement's features but for that tangent: what the supplement could learn if the products shared it"""
from __future__ import annotations

import functools
import os
from dataclasses import replace
from typing import Dict, List, NamedTuple

import numpy as np
from scipy.optimize import least_squares

from calib.recall.dim_screen import sobol
from tools.recall_fast import screened
from tools.recall_fast.filters import own
from tools.recall_final import streams as S50
from tools.recall_multi import streams as MS
from tools.recall_pop.streams import cut                                       # noqa: F401
from tools.recall_pop import streams as S46
from tools.recall_queue import network as N
from tools.recall_queue import simulator as M
from tools.recall_queue import streams as S45
from tools.recall_share import simulator as M40

from . import fail
from .supplement import features


class Cell(NamedTuple):
    family: str                                          # D, E, A, B
    kind: str


CELLS: Dict[str, Cell] = {c: Cell(c[0], c[1:]) for c in ("Dret", "Eret", "Dnew", "Enew", "Enear", "Ac10", "Bc10", "Eown", "Bown")}
QUEUE, OWN = ("Dret", "Eret", "Dnew", "Enew", "Enear", "Eown"), ("Eown", "Bown")
STREAMS, CLOSE, CHOSEN = 20, 40, 0                        # test streams of a cell, and of Enear; nothing is chosen
SEEDS = {f: range(56000 + 100 * i, 56000 + 100 * i + STREAMS) for i, f in enumerate("DEAB")}
seeds = lambda cell: range(SEEDS["E"][0], SEEDS["E"][0] + CLOSE) if cell == "Enear" else SEEDS[CELLS[cell].family]          # of a cell in the study
BLOCK, TRIAL = (56000, 56399), range(56900, 56950)       # of the study; of development
CHECKS = "V551_CHECKS"                                   # set by test_v551.py for itself and for the launches it starts
TAG, NEARBY = 551, 0.02                                   # how far the projection may move, in a coordinate, when the error is exchanged


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next."""
    at = {c: seeds(c) if real else TRIAL[:streams] for c in CELLS}
    return [Unit(c, v[k]) for k in range(max(map(len, at.values()))) for c, v in at.items() if k < len(v)]


def choice(real: bool, streams: int = 0) -> list:
    return []


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


# ------------------------------------------------------------------------------------------------------------ B: a process for every product
class Each:
    """Processes with one simulator, a new one for every theta that is accepted.  It has the names that v5.46's builder asks for."""

    def __init__(self, seed: int):
        self.seed, self.of, self.made = seed, {}, {}
        self.fam, self.X = self.number(0).fam, self.number(0).X

    def number(self, k: int) -> M40.Truth:
        if k not in self.made:
            self.made[k] = M40.Truth((TAG, self.seed, 100 + k))
        return self.made[k]

    def identified(self, family: str, _, th: np.ndarray) -> bool:
        k = len(self.of)
        if not S46.identified(family, self.number(k), th):
            return False
        self.of[th.tobytes()] = k
        return True

    def one(self, th) -> M40.Truth:
        return self.made[self.of[th.tobytes()]]

    def delta(self, X, th) -> np.ndarray:
        return self.one(th).delta(X, th)

    def __call__(self, X, th) -> np.ndarray:
        return self.one(th)(X, th)


def apart(seed: int) -> MS.Stream:
    """Bown"""
    m, each = own(S50.module, TAG=TAG)(S50.Cell("B", "c10"), seed), Each(seed)
    world = lambda family, s, real=False: (each, *m.world.__wrapped__(family, s, real)[1:])
    st = own(m.make.__wrapped__, world=world, identified=each.identified)(S46.Unit("Bc10", seed), False, None)
    return replace(st, family="Bown", info=dict(st.info, errors=each))


# ------------------------------------------------------------------------------------------------------------ E: another error for every product
class Error:
    """What the mean response of a product lies above f at its theta, as a function of the inputs: of the network itself (`known`), and the one that is put in its place."""

    def __init__(self, scv: str, mean, th: np.ndarray, r):
        """r: a generator for the function put in"""
        self.fam, self.th, self.rate = M.Network(scv), th, (np.arange(M.GRID) + 0.5) / M.GRID
        m, rates = np.asarray(mean, float), M.RATES[0] + (M.RATES[1] - M.RATES[0]) * self.rate
        seeds = np.random.default_rng([TAG, *np.round(m * 1e6).astype(int).tolist()]).integers(2 ** 62, size=M.GRID * M.RUNS)
        y = np.log(N.simulated(np.repeat(rates, M.RUNS), m, N.SCV[scv], M.WARM, M.LENGTH, seeds)).reshape(M.GRID, M.RUNS, M.OUTPUTS) / M.UNIT[scv]
        X = M.inputs(np.repeat(rates, M.OUTPUTS), np.tile(np.arange(M.OUTPUTS), M.GRID))
        f, J, P = self.fam.ysim(X, th)[0], self.fam.jacobian(X, th)[0], features(X, True)
        self.kept = y.mean(1) - f.reshape(M.GRID, -1)                       # [rates, outputs]
        size = float((self.kept ** 2).mean() - y.var(1, ddof=1).mean() / M.RUNS)
        for self.tries in range(1, 200):
            c = r.standard_normal(P.shape[1])
            b = np.linalg.solve(J.T @ J, J.T @ (P @ c))
            g = P @ c - J @ b
            k = np.sqrt(size / (g @ g / len(g)))
            self.c, self.b, self.size = k * c, k * b, size
            to = f + k * g
            fits = [least_squares(lambda t: self.fam.ysim(X, t)[0] - to, a, jac=lambda t: self.fam.jacobian(X, t)[0], bounds=(0.0, M.BOX)) for a in (np.clip(th, 0.01, M.BOX - 0.01), *(M.BOX * (0.05 + 0.9 * sobol(M.D, M.PLACES, 546))))]
            if np.abs(min(fits, key=lambda v: v.cost).x - th).max() < NEARBY:
                return
        fail("no error that leaves the projection where it is")

    def known(self, X) -> np.ndarray:
        """The network's own, linear between the arrival rates."""
        k = X[:, 1:].argmax(1)
        return np.array([np.interp(x, self.rate, self.kept[:, j]) for x, j in zip(X[:, 0], k)])

    def square(self, n: int = 2000) -> float:
        """The mean square of what is put in, under the law of x: the rate uniform, the outputs equally often."""
        rate = M.RATES[0] + (M.RATES[1] - M.RATES[0]) * (np.arange(n) + 0.5) / n
        return float((self.put(M.inputs(np.repeat(rate, M.OUTPUTS), np.tile(np.arange(M.OUTPUTS), n))) ** 2).mean())

    def put(self, X) -> np.ndarray:
        return features(X, True) @ self.c - self.fam.jacobian(X, self.th)[0] @ self.b


def exchanged(seed: int, folder) -> MS.Stream:
    """Eown"""
    st = queue(Unit("Eret", seed), folder)
    errors = {k: Error("E", m, st.theta[int(np.argmax(np.repeat(st.order, st.X.shape[0] // len(st.order)) == k))], np.random.default_rng([TAG, seed, 7, k])) for k, m in enumerate(st.info["means"])}
    Y, told, size = st.Y.copy(), st.info["told"].copy(), [errors[k].square() for k in errors]
    for a, n, k in st.info["segments"]:
        X = st.X[a:a + n].reshape(-1, st.X.shape[2])
        Y[a:a + n] += (errors[k].put(X) - errors[k].known(X)).reshape(n, -1)
        told[a:a + n] += size[k] - st.info["error"][k]                    # the noise stays
    return replace(st, family="Eown", Y=Y, s2=S46.S5.noise(st.fam, st.X, Y), info=dict(st.info, told=told, error=size, errors=errors))


def queue(u: Unit, folder) -> MS.Stream:
    return own(S45.make.__wrapped__, TAG=TAG, TRIAL=(u.seed,), guard=lambda *a: None)(S45.Unit(*u), False, folder)


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, folder=None) -> MS.Stream:
    """The stream of a unit.  folder: where what is true of the queue's products and which thetas are identified is kept."""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in units(True) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    if u.cell in OWN:
        return exchanged(u.seed, folder) if u.cell == "Eown" else apart(u.seed)
    if u.cell in QUEUE:
        return queue(u, folder)
    m = own(S50.module, TAG=TAG)(S50.Cell(*CELLS[u.cell]), u.seed)
    return screened.make(m, S46.Unit(*u), folder) if folder else m.make.__wrapped__(S46.Unit(*u), False, None)
