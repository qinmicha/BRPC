"""The streams of v5.35 (docs/notes/v535_spec.md, binding): v5.31's simulator and error function (tools/recall_several/streams.py), 5 levels x 3 visits x 10 batches, one error function a stream,
v5.33's check that the response identifies theta.  One base case and three factors, each varied alone:

    BASE              5 parameters, 20 rows a batch, exact return
    R10, R4, R2       10, 4, 2 rows a batch: the FIRST rows of the base's batches, same thetas, same noise
    K0.5 .. K8        a return is k local reference posterior sd away from the visit of its level before (`moved`); same first visits, inputs, noise and directions as the base's stream
    P2, P1            2 and 1 parameters, streams of their own
    N4                R4 with the residual variance told, one number a stream, in place of the noise rule: a diagnosis, no word
    C4                1 parameter and 4 rows, two factors at once, as many as the replay of the real plant has: P1's streams, no word
The cells that share a seed are ONE stream under several conditions, so a curve over a factor is paired by stream.  A stream of the study is built by a job of the study alone, and while checks run
(CHECKS in the environment) by nobody: every builder here asks `guard`.  DEVELOPMENT: the seeds TRIAL."""
from __future__ import annotations

import functools
import math
import os
from typing import Dict, List, NamedTuple, Optional

import numpy as np
from scipy.stats import qmc

from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import fail


class Cell(NamedTuple):
    d: int = 5
    rows: int = 20
    offset: float = 0.0                                  # local reference posterior sd
    told: bool = False


CELLS: Dict[str, Cell] = dict(BASE=Cell(), R10=Cell(rows=10), R4=Cell(rows=4), R2=Cell(rows=2), **{f"K{k:g}": Cell(offset=k) for k in (0.5, 1.0, 2.0, 4.0, 8.0)}, P2=Cell(d=2), P1=Cell(d=1),
                              N4=Cell(rows=4, told=True), C4=Cell(d=1, rows=4))
SEEDS = {5: range(35000, 35024), 2: range(35100, 35124), 1: range(35200, 35224)}             # by the number of parameters
BLOCK, TRIAL = (35000, 35299), range(35900, 35950)       # of the study; of development
CHECKS = "V535_CHECKS"                                   # set by test_v535.py for itself and for the launches it starts
TAG, LEVELS, VISITS, LENGTH, MOST = 535, 5, 3, 10, 20    # MOST: rows drawn for a batch; a cell uses the first ones
STARTS, ROUNDS, DISTINCT, STILL = 256, 60, 0.05, 1e-6    # the search for other minima, as in v5.33; a start whose step is smaller has arrived
COMMON, HOPEFUL = 14, (1.0, 0.5)                         # 2^COMMON rows on which basins are refitted; excess misfit on S5.COARSE, on S5.REFERENCE rows above which a basin is no rival
TRIES = 40                                               # directions tried for one return before the levels are drawn anew


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """All units of the study, or the first `streams` of every cell of a development launch."""
    return [Unit(c, s) for c, v in CELLS.items() for s in (SEEDS[v.d] if real else TRIAL[:streams])]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


# ------------------------------------------------------------------------------------------------------------ is theta identified?
def minima(fam, X: np.ndarray, z: np.ndarray) -> list:
    """[(mean square residual, theta)] of local least-squares fits to z from STARTS places, best first: recall_apart.streams.minima for any number of parameters."""
    d, n = fam.dth, len(X)
    th, damp = np.random.default_rng([TAG, 9, d]).uniform(0.0, 3.0, (STARTS, d)), np.full(STARTS, 1e-2)
    s, go = ((z[None] - fam.ysim(X, th)) ** 2).mean(1), np.arange(STARTS)
    for _ in range(ROUNDS):                              # `go`: the starts that still move
        e, J = z[None] - fam.ysim(X, th[go]), fam.jacobian(X, th[go])
        A, g = np.einsum("mnk,mnl->mkl", J, J) / n, np.einsum("mnk,mn->mk", J, e) / n
        A += (damp[go, None] * (1e-6 + np.einsum("mkk->mk", A)))[:, :, None] * np.eye(d)
        new = np.clip(th[go] + np.linalg.solve(A, g[:, :, None])[:, :, 0], 0.0, 3.0)
        s2, step = ((z[None] - fam.ysim(X, new)) ** 2).mean(1), np.abs(new - th[go]).max(1)
        ok = s2 < s[go]
        th[go[ok]], s[go[ok]], damp[go] = new[ok], s2[ok], np.where(ok, damp[go] / 3.0, damp[go] * 4.0).clip(1e-9, 1e9)
        go = go[step > STILL]
        if not len(go):
            break
    out = []
    for i in np.argsort(s):
        if all(np.abs(th[i] - t).max() > DISTINCT for _, t in out):
            out.append((float(s[i]), th[i].copy()))
    return out


@functools.lru_cache(1)
def common() -> np.ndarray:
    return qmc.Sobol(S5.INPUTS, seed=TAG).random_base2(COMMON)


def margin(truth: S5.Truth, th: np.ndarray) -> float:
    """v5.33's: the least relative excess misfit of a basin farther than S5.APART from th in some coordinate, all coordinates refitted, as th's own is, on the common rows, among the basins that
    are rivals on fewer rows.  inf: none."""
    X, search, fam = truth.X, truth.search, truth.fam
    z, zz = truth(X, th), truth(common(), th)
    own, whole, seen, least = float(((z - fam.ysim(X, th)[0]) ** 2).sum()), search.locally(common(), zz, th)[1], [], math.inf
    coarse = float(((z - fam.ysim(X, th)[0])[:S5.COARSE] ** 2).mean())
    for m, u in minima(fam, X[:S5.COARSE], z[:S5.COARSE]):
        if m > (1.0 + HOPEFUL[0]) * coarse:
            break
        v, sse = search.locally(X, z, u)
        if np.abs(v - th).max() <= S5.APART or any(np.abs(v - o).max() <= 0.01 for o in seen):
            continue
        seen.append(v)
        excess = sse / own - 1.0
        if excess < HOPEFUL[1]:
            v, sse = search.locally(common(), zz, v)
            excess = sse / whole - 1.0 if np.abs(v - th).max() > S5.APART else math.inf
        least = min(least, excess)
    return least


def identified(truth: S5.Truth, th: np.ndarray) -> bool:
    return truth.sound(th, True) and margin(truth, th) >= S5.GAP


# ------------------------------------------------------------------------------------------------------------ the local reference posterior sd
def variance(truth: S5.Truth, th: np.ndarray) -> float:
    """Mean square of y - f(x, theta) in a regime: the noise and the simulator's error."""
    return S5.NOISE ** 2 + float((truth.delta(truth.X, th) ** 2).mean())


def factor(truth: S5.Truth, th: np.ndarray, X: np.ndarray) -> np.ndarray:
    """L with L L' = V = variance x (sum over the rows X of J J')^-1, J the simulator's gradient at th: the covariance of the posterior of theta given all rows of ONE visit, uniform prior, change
    points known, residual variance known, by Gauss-Newton at th.  V goes as 1 / rows.  One local reference posterior sd in the direction u is the step L u, |u| = 1: a Mahalanobis distance of 1 whatever u is."""
    J = truth.fam.jacobian(X, th[None])[0]
    return np.linalg.cholesky(np.linalg.inv(J.T @ J) * variance(truth, th))


def moved(truth: S5.Truth, th: np.ndarray, X: np.ndarray, k: float, others: list, r, drawn: dict) -> Optional[np.ndarray]:
    """theta of the next visit: th + k L u, u uniform on the sphere, drawn again while the new value is outside, near another level or not identified.  X: the rows of the visit at th."""
    L = factor(truth, th, X)
    for _ in range(TRIES):
        u = r.standard_normal(len(th))
        new = th + k * L @ (u / np.linalg.norm(u))
        drawn["directions"] += 1
        if (new >= S5.INSIDE[0]).all() and (new <= S5.INSIDE[1]).all() and MS.far(new, others, S5.APART) and identified(truth, new):
            return new
    return None


# ------------------------------------------------------------------------------------------------------------ streams
@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; drawn, what was counted while thetas were drawn; steps, for every return
    the largest move of a coordinate; truth; masked and versions for recall_apart.scores."""
    guard(real, u.seed)
    if u.cell not in CELLS or u.seed not in (SEEDS[CELLS[u.cell].d] if real else TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    c = CELLS[u.cell]
    truth, n = S5.Truth("C", c.d, u.seed), LEVELS * VISITS
    r = np.random.default_rng([TAG, c.d, u.seed, 4])
    X, noise = r.random((n * LENGTH, MOST, S5.INPUTS))[:, :c.rows], r.standard_normal((n * LENGTH, MOST))[:, :c.rows]
    drawn, at = dict(levels=0, refused=0, directions=0, again=0), None
    while at is None:                                    # the same draws for every cell of a seed; a second round only where a return found no direction
        r, first = np.random.default_rng([TAG, c.d, u.seed, 3, drawn["again"]]), []
        order = [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
        while len(first) < LEVELS:
            th = r.uniform(*S5.INSIDE, c.d)
            drawn["levels"] += 1
            if MS.far(th, first, S5.APART):
                if identified(truth, th):
                    first.append(th)
                else:
                    drawn["refused"] += 1
        at, now, steps = [], [[v] for v in first], []
        for i, o in enumerate(order):
            if c.offset and o in order[:i]:
                j = max(k for k in range(i) if order[k] == o)
                g = np.random.default_rng([TAG, c.d, u.seed, 5, drawn["again"], i])
                new = moved(truth, now[o][-1], X[j * LENGTH:(j + 1) * LENGTH].reshape(-1, S5.INPUTS), c.offset, [v for q in range(LEVELS) if q != o for v in now[q]], g, drawn)
                if new is None:
                    at, drawn["again"] = None, drawn["again"] + 1
                    break
                steps.append(float(np.abs(new - now[o][-1]).max()))
                now[o].append(new)
            at.append(now[o][-1])
    th = np.repeat(np.array(at), LENGTH, 0)
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    Y = clean + S5.NOISE * noise
    s2 = np.full(len(X), np.mean([variance(truth, v) for v in first])) if c.told else S5.noise(truth.fam, X, Y)
    return MS.Stream(u.cell, u.seed, truth.fam, X, Y, th, s2, np.array(order), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, o) for i, o in enumerate(order)], drawn=drawn, steps=steps, truth=truth, masked=[], versions=[0] * n))
