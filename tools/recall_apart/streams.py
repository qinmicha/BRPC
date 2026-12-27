"""The streams of v5.33 (docs/notes/v533_spec.md, binding): v5.31's simulator with five parameters (tools/recall_several/streams.py), 15 regimes x 10 batches x 20 rows, exact returns of theta.

    y = f(x, theta) + delta_v(x, theta) + e          delta_v: error function v, projected off the simulator's tangent at theta, so theta is the least-squares target of every regime
    A   5 levels x 3 visits, one error function: theta and the error return together
    B   5 levels x 3 visits, every VISIT its own error function: theta returns, the error does not
    D   5 base levels x 2 visits with one error function, and one MASKED copy of each, once: theta is new, the response the closest to the old one found among the screened candidates (`mask`)
A regime's (level, version) names its response.  A level is kept only if v5.31's check `sound` holds for it with every error function it will have, and if it is IDENTIFIED by each response: every other basin,
all five coordinates refitted, leaves at least GAP more misfit (`margin`).  `sound` looks at profiles of one coordinate with the others held still, which misses basins that differ in several.
A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody: every builder here asks `guard`.  DEVELOPMENT: the seeds TRIAL."""
from __future__ import annotations

import functools
import math
import os
from dataclasses import replace
from typing import List, NamedTuple, Optional

import numpy as np
from scipy.stats import qmc

from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import fail

STUDY = dict(A=range(33100, 33124), B=range(33140, 33164), D=range(33200, 33230))
CELLS = ("A", "B", "D")
BLOCK, TRIAL = (33100, 33299), range(33000, 33100)       # of the study; of development
CHECKS = "V533_CHECKS"                                   # set by test_v533.py for itself and for the launches it starts
TAG, D = 533, 5
LEVELS, VISITS, LENGTH = 5, 3, 10                        # of A and B
BASES, REGIMES = 5, 15                                   # of D: levels 0 .. 4 twice, their masked copies 5 .. 9 once
STARTS, ROUNDS, DISTINCT, CANDIDATES = 256, 60, 0.05, 24 # the search for other minima
COMMON, HOPEFUL = 14, 0.5                                # 2^COMMON rows on which responses are compared and basins refitted; excess misfit on S5.REFERENCE rows above which a basin is no rival
MASKED_APART = 0.3                                       # least distance of a masked theta from its base, in some coordinate
LEAST, NEAREST = 0.3, 0.08                               # a base level is refused when its closest masked copy has c below LEAST or a response farther than NEAREST (mean square on the common rows)
DRAWN = ("levels", "sound", "unidentified", "bases", "refused", "unidentified copies")     # what is counted while levels are drawn
SHARES = tuple(round(0.1 * k, 1) for k in range(9, 0, -1))                                     # c


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 1) -> List[Unit]:
    """All units of the study, or the first `streams` of every cell of a development launch."""
    return [Unit(c, s) for c in CELLS for s in (STUDY[c] if real else TRIAL[:streams])]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


# ------------------------------------------------------------------------------------------------------------ error functions
class World:
    """One simulator and its error functions.  Version 0 is v5.31's; every other one has coefficients of its own, from the same law."""

    def __init__(self, seed: int):
        self.seed, self.base, self.versions = seed, S5.Truth("C", D, seed), {}
        self.fam = self.base.fam

    def version(self, v: int) -> S5.Truth:
        if v not in self.versions:
            t = S5.Truth.__new__(S5.Truth)
            t.__dict__.update(self.base.__dict__, kept={})                                      # a projection of its own
            if v:
                r, n = np.random.default_rng([TAG, self.seed, 1, v]), len(t.beta)
                t.beta = r.standard_normal(n) * math.sqrt(S5.SHARE * S5.TOTAL / n)
                t.A = r.standard_normal((n, S5.COSINES)) * math.sqrt((1.0 - S5.SHARE) * S5.TOTAL / n * 2.0 / S5.COSINES)
            self.versions[v] = t
        return self.versions[v]


class Masked:
    """The response of a masked regime: f(u) + delta, delta = c (old response - f(u)), projected at u like every other error."""

    def __init__(self, world: World, old: S5.Truth, at: np.ndarray, u: np.ndarray, c: float):
        self.world, self.old, self.at, self.u, self.c, self.fam = world, old, at, u, c, world.fam
        X = world.base.X
        J = self.fam.jacobian(X, u[None])[0]
        self.p = np.linalg.solve(J.T @ J, J.T @ (c * (old(X, at) - self.fam.ysim(X, u)[0])))

    def delta(self, X, th: np.ndarray) -> np.ndarray:
        if (th != self.u).any():
            fail("a masked error belongs to one theta")
        return self.c * (self.old(X, self.at) - self.fam.ysim(X, th)[0]) - self.fam.jacobian(X, th[None])[0] @ self.p

    def __call__(self, X, th: np.ndarray) -> np.ndarray:
        return self.fam.ysim(X, th)[0] + self.delta(X, th)

    def sound(self, th: np.ndarray) -> bool:
        """S5.Truth.sound for a level."""
        b, X = self.world.base, self.world.base.X[:S5.COARSE]
        z = self(X, th)
        return bool(np.abs(b.search.globally(X, z, th)[0] - th).max() <= S5.APART and S5.gap(self.fam, X, z, th, b.grid, b.tables) >= S5.GAP)


def minima(fam, X: np.ndarray, z: np.ndarray) -> list:
    """[(mean square residual, theta)] of the local least-squares fits to z found from STARTS places, best first."""
    th, damp, n = np.random.default_rng([TAG, 9, 0]).uniform(0.0, 3.0, (STARTS, D)), np.full(STARTS, 1e-2), len(X)
    e, J = z[None] - fam.ysim(X, th), fam.jacobian(X, th)
    s = (e * e).mean(1)
    for _ in range(ROUNDS):
        A, g = np.einsum("mnk,mnl->mkl", J, J) / n, np.einsum("mnk,mn->mk", J, e) / n
        A += (damp[:, None] * (1e-6 + np.einsum("mkk->mk", A)))[:, :, None] * np.eye(D)
        new = np.clip(th + np.linalg.solve(A, g[:, :, None])[:, :, 0], 0.0, 3.0)
        e2 = z[None] - fam.ysim(X, new)
        s2 = (e2 * e2).mean(1)
        ok = s2 < s
        th[ok], e[ok], s[ok] = new[ok], e2[ok], s2[ok]
        J, damp = fam.jacobian(X, th), np.where(ok, damp / 3.0, damp * 4.0).clip(1e-9, 1e9)
    out = []
    for i in np.argsort(s):
        if all(np.abs(th[i] - t).max() > DISTINCT for _, t in out):
            out.append((float(s[i]), th[i].copy()))
    return out


@functools.lru_cache(1)
def common() -> np.ndarray:
    """The rows on which responses are compared and basins refitted, the same for every stream: a Sobol set, because 50,000 random rows still move the gap of two basins by about a point (sd 0.7)."""
    return qmc.Sobol(S5.INPUTS, seed=TAG).random_base2(COMMON)


def margin(world: World, truth, th: np.ndarray, starts=()) -> float:
    """The least relative excess misfit of a competing basin: a local fit farther than APART from th in some coordinate, ALL coordinates refitted, as th's own basin is, on the common rows.  The basins
    come from the STARTS places on the coarse rows and from `starts`, are refitted on the S5.REFERENCE rows and, if within HOPEFUL there, on the common ones.  First `starts` alone, which is enough
    to refuse.  inf: none."""
    X, search, fam = world.base.X, world.base.search, world.fam
    z, zz = truth(X, th), truth(common(), th)
    own, (_, whole), seen, least = float(((z - fam.ysim(X, th)[0]) ** 2).sum()), search.locally(common(), zz, th), [], math.inf
    for some in (lambda: starts, lambda: [u for _, u in minima(fam, X[:S5.COARSE], z[:S5.COARSE])]):
        for u in some():
            v, sse = search.locally(X, z, u)
            if np.abs(v - th).max() <= S5.APART or any(np.abs(v - o).max() <= 0.01 for o in seen):
                continue
            seen.append(v)
            excess = sse / own - 1.0
            if excess < HOPEFUL:
                v, sse = search.locally(common(), zz, v)
                excess = sse / whole - 1.0 if np.abs(v - th).max() > S5.APART else math.inf
            least = min(least, excess)
        if least < S5.GAP:
            break
    return least


def mask(world: World, old: S5.Truth, th: np.ndarray, taken: list, drawn: dict) -> Optional[tuple]:
    """(theta, Masked, mean square distance of the two constructed responses on the common rows): the closest masked copy found among the screened candidates, not farther than NEAREST; None: there
    is none.  drawn["unidentified copies"]: the level has none, but would have one if `sound` alone were asked."""
    X, best, nearly = world.base.X, None, False
    was, rivals = old(common(), th), minima(world.fam, X[:S5.COARSE], old(X[:S5.COARSE], th))
    for m, u in rivals[1:1 + CANDIDATES]:
        if np.abs(u - th).max() < MASKED_APART or (u < S5.INSIDE[0]).any() or (u > S5.INSIDE[1]).any() or not MS.far(u, taken, S5.APART):
            continue
        for c in SHARES:                                 # the distance grows as c falls
            k = Masked(world, old, th, u, c)
            far = float(((k(common(), u) - was) ** 2).mean())
            if far > NEAREST or best is not None and far >= best[2]:
                break
            if k.sound(u):
                nearly = True
                if margin(world, k, u, [th, *(v for _, v in rivals)]) >= S5.GAP:
                    best = u, k, far
                    break
    drawn["unidentified copies"] += nearly and best is None
    return best


# ------------------------------------------------------------------------------------------------------------ regimes
def returning(cell: str, world: World, r, drawn: dict) -> list:
    """A and B: [(level, theta, response, version)]"""
    order, at, own = MS.visit_order(LEVELS, VISITS, r), [], []
    while len(at) < LEVELS:
        th, v = r.uniform(*S5.INSIDE, D), [0] * VISITS if cell == "A" else [1 + VISITS * len(at) + i for i in range(VISITS)]
        drawn["levels"] += 1
        if MS.far(th, at, S5.APART) and all(world.version(i).sound(th, True) for i in dict.fromkeys(v)):
            drawn["sound"] += 1
            if all(margin(world, world.version(i), th) >= S5.GAP for i in dict.fromkeys(v)):
                at.append(th), own.append(v)
            else:
                drawn["unidentified"] += 1
    seen, out = {}, []
    for o in map(int, order):
        n = seen.get(o, 0)
        seen[o] = n + 1
        out.append((o, at[o], world.version(own[o][n]), own[o][n]))
    return out


def masked(world: World, r, drawn: dict) -> tuple:
    """D: (the same list; what is known of the masked copies)"""
    t, at, copies = world.version(0), [], []
    while len(at) < BASES:
        th, taken = r.uniform(*S5.INSIDE, D), at + [m[0] for m in copies]
        drawn["levels"] += 1
        if not MS.far(th, taken, S5.APART) or not t.sound(th, True):
            continue
        drawn["sound"] += 1
        if margin(world, t, th) < S5.GAP:
            drawn["unidentified"] += 1                   # another basin of the response fits nearly as well
            continue
        drawn["bases"] += 1
        m = mask(world, t, th, taken + [th], drawn)
        if m is None or m[1].c < LEAST:
            drawn["refused"] += 1                        # a good level without a good copy
            continue
        at.append(th), copies.append(m)
    while True:                                          # a copy comes after its base's first visit and never next to its base
        o = r.permutation([*range(BASES)] * 2 + [*range(BASES, 2 * BASES)])
        where = {k: np.flatnonzero(o == k) for k in range(2 * BASES)}
        if (np.diff(o) != 0).all() and all(where[k + BASES][0] > where[k][0] and np.abs(where[k] - where[k + BASES][0]).min() > 1 for k in range(BASES)):
            break
    regimes = [(int(k), at[k], t, 0) if k < BASES else (int(k), copies[k - BASES][0], copies[k - BASES][1], int(k)) for k in o]
    X = world.base.X
    return regimes, dict(distance=[float(m[2]) for m in copies], c=[float(m[1].c) for m in copies], moved=[float(np.abs(m[0] - a).max()) for m, a in zip(copies, at)],
                         square=[float((m[1].delta(X, m[0]) ** 2).mean()) for m in copies])


@functools.lru_cache(4)
def make(u: Unit, real: bool = False) -> MS.Stream:
    """The stream of a unit.  info, which no arm sees: clean, the noiseless responses; segments [(first batch, batches, level)]; versions, of every segment; masked, the levels that are masked copies;
    drawn; copies; truths, the response of every segment."""
    guard(real, u.seed)
    if not (u in units(True) if real else u.cell in CELLS and u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    gen, drawn = lambda k: np.random.default_rng([TAG, u.seed, k, ord(u.cell)]), dict.fromkeys(DRAWN, 0)
    world, r = World(u.seed), gen(3)
    regimes, copies = masked(world, r, drawn) if u.cell == "D" else (returning(u.cell, world, r, drawn), {})
    r = gen(4)
    X = r.random((REGIMES * LENGTH, S5.ROWS, S5.INPUTS))
    th = np.repeat(np.array([v[1] for v in regimes]), LENGTH, 0)
    clean = np.array([regimes[t // LENGTH][2](x, th[t]) for t, x in enumerate(X)])
    Y = clean + S5.NOISE * r.standard_normal(clean.shape)
    return MS.Stream(u.cell, u.seed, world.fam, X, Y, th, S5.noise(world.fam, X, Y), np.array([v[0] for v in regimes]), LENGTH, 1, 0.0,
                     dict(clean=clean, segments=[(i * LENGTH, LENGTH, v[0]) for i, v in enumerate(regimes)], versions=[v[3] for v in regimes], masked=[*range(BASES, 2 * BASES)] if u.cell == "D" else [],
                          drawn=drawn, copies=copies, truths=[v[2] for v in regimes]))


def audit(st: MS.Stream) -> dict:
    """v5.31's audit (S5.audit) of every error function at the thetas it was used with, means over the batches.  gain: the largest; drawn: what was counted while levels were drawn."""
    of, parts = {}, []
    for (a, n, _), v, truth in zip(st.info["segments"], st.info["versions"], st.info["truths"]):
        of.setdefault(v, (truth, []))[1].extend(range(a, a + n))
    for truth, at in of.values():
        parts.append((len(at), S5.audit(replace(st, theta=st.theta[at], info=dict(truth=truth, drawn={})))))
    mean = lambda k: float(sum(n * p[k] for n, p in parts) / sum(n for n, _ in parts))
    return dict(ambiguous=mean("ambiguous"), gain=max(p["gain"] for _, p in parts), square=mean("square"), additive=mean("additive"), drawn=dict(st.info["drawn"]), copies=st.info["copies"])
