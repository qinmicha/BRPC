"""The streams of v5.31 (docs/notes/v531_spec.md, binding).  AddSin simulator, eight inputs uniform on [0, 1], 20 rows a batch, noise sd 0.2, theta in [0, 3]^d.

    y = f(x, theta_t) + delta(x, theta_t) + e,     delta(x, theta) = F(x)'(beta + g(theta)) - its projection on the simulator's tangent at theta
beta, g(theta) Gaussian and independent over the features, g smooth in theta (256 random cosines, length 1.0); nominal mean square TOTAL, share SHARE of it in beta.  One error function belongs to a
whole stream.  The projection makes the generating theta a STATIONARY point of the least-squares fit on the reference rows.  It does not make it the global one: `sound` looks for a better basin
while a stream is drawn, not everywhere and not without error, and `audit` counts afterwards, in every batch, where another basin fits better.  Scores are against the generating theta.

    C   returns.   5 levels x 3 visits x 10 batches, never twice running
    D   drift.     150 batches, every coordinate a sine with its own period, amplitude, centre and phase
    M   both.      12 stretches of 12 batches, by turns constant (3 levels x 2 visits) and drifting, a new path each time
    I   as C, but F = FEATURES random cosines of ALL inputs, sqrt(2) cos(w'x + u), w ~ N(0, I / LENGTH^2): BEFORE the projection nearly a Gaussian process with the isotropic squared-exponential
        kernel, length and variance from which the paper's runner starts.  Projection and the refusal of levels change that covariance, and about 60 % of the kernel's variance about the mean
        is additive by itself, so I is not free of what an additive kernel can use.  In C, D and M F has five functions of every input alone, a line and four cosines (v5.27)
A stream of the study is built by a job of the study alone, and while checks run (CHECKS in the environment) by nobody: every builder here asks `guard`.
DEVELOPMENT has C, D and M alone: no method runs on I before the study, only the generator's own checks build it (make(.., generator=True))."""
from __future__ import annotations

import functools
import math
import os
from dataclasses import replace
from typing import List, NamedTuple

import numpy as np

from tools.recall_multi import streams as S
from tools.recall_multi.model import Family
from tools.recall_shared.shared import Search
from tools.recall_shared.streams import gap, smooth

from . import fail

STUDY = dict(C5=range(31100, 31124), D5=range(31130, 31154), M5=range(31160, 31196), I5=range(31330, 31354), C2=range(31200, 31202), D2=range(31220, 31222), M2=range(31240, 31242))
CELLS, GRIDS, FULL = ("C5", "D5", "M5", "I5"), ("C2", "D2", "M2"), 12                      # FULL: streams of a cell on which every configuration of the paper's code runs and the rival is chosen
BLOCK, TRIAL = (31100, 31599), range(31000, 31100)       # of the study; of development
CHECKS = "V531_CHECKS"                                   # set by test_v531.py for itself and for the launches it starts
TAG, KINDS = 531, "CDMI"
INPUTS, ROWS, NOISE = 8, 20, 0.2
TOTAL, SHARE, THETA_LENGTH, COSINES = 0.10, 0.55, 1.0, 256
FEATURES, LENGTH = 256, 0.75                             # of I
REFERENCE, COARSE = 3000, 800                            # rows of the projection; of the search for another basin
APART, INSIDE, GAP = 0.15, (0.2, 2.8), 0.2
PERIOD, AMPLITUDE, AMBIGUOUS, EVERY = (20.0, 100.0), (0.4, 1.2), 0.1, 5
LEVELS = dict(C=(5, 3, 10), I=(5, 3, 10), M=(3, 2, 12))  # levels, visits, batches of a stretch
DRIFT = 150


class Unit(NamedTuple):
    kind: str
    d: int
    seed: int

    @property
    def cell(self) -> str:
        return f"{self.kind}{self.d}"

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def units(real: bool, streams: int = 2) -> List[Unit]:
    """All units of the study, or the first `streams` of every kind of a development launch."""
    seeds = STUDY if real else {c: TRIAL[:streams] for c in STUDY if c != "I5"}
    return [Unit(c[0], int(c[1]), s) for c in STUDY if c in seeds for s in seeds[c]]


def guard(real: bool, *numbers) -> None:
    """Refuses the study's block of seeds to everybody but a job of the study, and to all while checks run."""
    if any(BLOCK[0] <= int(n) <= BLOCK[1] for n in numbers):
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


# ------------------------------------------------------------------------------------------------------------ the error of the simulator
class Truth:
    def __init__(self, kind: str, d: int, seed: int, real: bool = False):
        guard(real, seed)
        self.fam, self.kind, gen = Family(INPUTS, d), kind, lambda k: np.random.default_rng([TAG, d, seed, k])
        if kind == "I":
            r = gen(9)
            self.w, self.u = r.standard_normal((FEATURES, INPUTS)) / LENGTH, r.uniform(0.0, 2.0 * np.pi, FEATURES)
        n, r = FEATURES if kind == "I" else 5 * INPUTS, gen(1)
        self.beta = r.standard_normal(n) * math.sqrt(SHARE * TOTAL / n)
        self.omega, self.phase = r.standard_normal((COSINES, d)) / THETA_LENGTH, r.uniform(0.0, 2.0 * np.pi, COSINES)
        self.A = r.standard_normal((n, COSINES)) * math.sqrt((1.0 - SHARE) * TOTAL / n * 2.0 / COSINES)
        self.X = gen(2).random((REFERENCE, INPUTS))
        self.P, self.kept, self.search = self.features(self.X), {}, Search(self.fam)
        self.grid = np.linspace(0.0, 3.0, 601)
        self.tables = self.fam.parts(self.X[:COARSE], self.grid)[0]

    def features(self, X) -> np.ndarray:
        return math.sqrt(2.0) * np.cos(X @ self.w.T + self.u) if self.kind == "I" else smooth(X)

    def coefficients(self, th: np.ndarray) -> tuple:
        """(of the features, of the tangent)"""
        k = th.tobytes()
        if k not in self.kept:
            J, u = self.fam.jacobian(self.X, th[None])[0], self.beta + self.A @ np.cos(self.omega @ th + self.phase)
            self.kept[k] = u, np.linalg.solve(J.T @ J, J.T @ (self.P @ u))
        return self.kept[k]

    def delta(self, X, th: np.ndarray) -> np.ndarray:
        u, c = self.coefficients(th)
        return self.features(X) @ u - self.fam.jacobian(X, th[None])[0] @ c

    def __call__(self, X, th: np.ndarray) -> np.ndarray:
        return self.fam.ysim(X, th)[0] + self.delta(X, th)

    def sound(self, th: np.ndarray, level: bool) -> bool:
        """No better basin found on COARSE rows; of a level, no other local minimum of a profile within GAP of its misfit either (v5.27's rule)."""
        X = self.X[:COARSE]
        z = self(X, th)
        if np.abs(self.search.globally(X, z, th)[0] - th).max() > APART:
            return False
        return not level or gap(self.fam, X, z, th, self.grid, self.tables) >= GAP


# ------------------------------------------------------------------------------------------------------------ theta
def levels(n: int, d: int, truth: Truth, r, drawn: dict) -> np.ndarray:
    out = []
    while len(out) < n:
        th = r.uniform(*INSIDE, d)
        drawn["levels"] += 1
        if S.far(th, out, APART) and truth.sound(th, True):
            out.append(th)
    return np.array(out)


def sines(n: int, d: int, r) -> np.ndarray:
    P, a = np.exp(r.uniform(*np.log(PERIOD), d)), r.uniform(*AMPLITUDE, d)
    centre, u = INSIDE[0] + a + r.random(d) * (INSIDE[1] - INSIDE[0] - 2.0 * a), r.random(d)
    return centre + a * np.sin(2.0 * np.pi * (np.arange(n)[:, None] / P + u))


def drift(n: int, d: int, truth: Truth, r, drawn: dict) -> np.ndarray:
    """A path that has another basin at no more than a share AMBIGUOUS of the places looked at, every fifth batch."""
    while True:
        p, places, bad = sines(n, d, r), range(0, n, EVERY), 0
        drawn["paths"] += 1
        for i in places:
            bad += not truth.sound(p[i], False)
            if bad > AMBIGUOUS * len(places):
                break
        else:
            return p


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, generator: bool = False) -> S.Stream:
    """The stream of a unit.  info, which no arm sees: clean [batches, rows], the noiseless responses; segments [(first batch, batches, level or -1)]; drawn; truth."""
    guard(real, u.seed)
    if u.kind == "I" and not (real or generator):
        fail("no method runs on cell I before the study")
    if not (u in units(True) if real else u.seed in TRIAL and u.kind in KINDS):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    d, gen, drawn = u.d, lambda k: np.random.default_rng([TAG, u.d, u.seed, k, KINDS.index(u.kind)]), dict(levels=0, paths=0)
    truth, r = Truth(u.kind, d, u.seed, real), gen(3)
    if u.kind == "D":
        th, segments, length = drift(DRIFT, d, truth, r, drawn), [(0, DRIFT, -1)], DRIFT
    else:
        n, visits, length = LEVELS[u.kind]
        at, order = levels(n, d, truth, r, drawn), S.visit_order(n, visits, r)
        if u.kind == "M":
            first = r.integers(2)
            order = [int(order[i // 2]) if i % 2 == first else -1 for i in range(2 * n * visits)]
        th = np.concatenate([np.repeat(at[o][None], length, 0) if o >= 0 else drift(length, d, truth, r, drawn) for o in order])
        segments = [(i * length, length, int(o)) for i, o in enumerate(order)]
    r, T = gen(4), len(th)
    X = r.random((T, ROWS, INPUTS))
    clean = np.array([truth(x, v) for x, v in zip(X, th)])
    Y = clean + NOISE * r.standard_normal(clean.shape)
    return S.Stream(u.kind, u.seed, truth.fam, X, Y, th, noise(truth.fam, X, Y), np.array([s[2] for s in segments]), length, 1, 0.0, dict(clean=clean, segments=segments, drawn=drawn, truth=truth))


def cut(st: S.Stream, batches: int) -> S.Stream:
    """The first batches of a stream, for the checks and small development launches; 0: all of it."""
    if not batches:
        return st
    seg = [(a, min(n, batches - a), o) for a, n, o in st.info["segments"] if a < batches]
    return replace(st, X=st.X[:batches], Y=st.Y[:batches], theta=st.theta[:batches], s2=st.s2[:batches], order=np.array([s[2] for s in seg]), info=dict(st.info, clean=st.info["clean"][:batches], segments=seg))


def noise(fam, X, Y) -> np.ndarray:
    """s_t^2 of every batch from the batch itself (v5.24's rule)."""
    return np.array([S.noise_rule(fam, x, y, NOISE) for x, y in zip(X, Y)])


# ------------------------------------------------------------------------------------------------------------ afterwards
def another_basin(fam, X, z, tables: list, trend: np.ndarray, grams: dict, starts: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """The least-squares theta of the responses z: coordinate descent on a grid from all starts, by the Gram matrices of the additive parts, then Gauss-Newton with halved steps."""
    r, d = z - trend, fam.dth
    c, at = [t @ r for t in tables], starts.copy()
    for _ in range(100):
        old = at.copy()
        for k in range(d):
            at[:, k] = ((grams[k, k].diagonal() - 2.0 * c[k])[None] + 2.0 * sum(grams[l, k][at[:, l]] for l in range(d) if l != k)).argmin(1)
        if (at == old).all():
            break
    misfit = sum(grams[k, k].diagonal()[at[:, k]] - 2.0 * c[k][at[:, k]] for k in range(d)) + 2.0 * sum(grams[k, l][at[:, k], at[:, l]] for k in range(d) for l in range(k))
    th = grid[at[int(misfit.argmin())]]
    e = z - fam.ysim(X, th)[0]
    for _ in range(50):
        J, step = fam.jacobian(X, th[None])[0], 1.0
        full = np.linalg.lstsq(J, e, rcond=None)[0]
        while step > 1e-4:
            new = np.clip(th + step * full, fam.lo, fam.hi)
            e2 = z - fam.ysim(X, new)[0]
            if e2 @ e2 < e @ e:
                break
            step /= 2.0
        else:
            break
        moved, th, e = np.abs(new - th).max(), new, e2
        if moved < 1e-7:
            break
    return th


def audit(st, rows: int = 1000, starts: int = 256, points: int = 301) -> dict:
    """In EVERY batch, on fresh rows, from fresh starts and by code of its own: does a theta farther than APART from the generating one fit the noiseless response better?  `gain`: the largest
    part of the misfit that such a distant theta removes, 0 without one; a better fit nearby does not count.  And what the error of the simulator really is: its mean square, and the share of its
    variance about the mean that the functions of one input alone (v5.27's) explain on these rows, fitted on the same rows."""
    truth, fam, r = st.info["truth"], st.fam, np.random.default_rng([TAG, st.d, st.seed, 8])
    X, grid = r.random((rows, INPUTS)), np.linspace(0.0, 3.0, points)
    tables, trend = fam.parts(X, grid)
    grams = {(k, l): tables[k] @ tables[l].T for k in range(st.d) for l in range(st.d)}
    at, basis, found = r.integers(points, size=(starts, st.d)), np.column_stack([np.ones(rows), smooth(X)]), {}
    for th in st.theta:
        if th.tobytes() in found:
            continue
        z = truth(X, th)
        own = z - fam.ysim(X, th)[0]
        best = another_basin(fam, X, z, tables, trend, grams, at, grid)
        e = z - fam.ysim(X, best)[0]
        left = own - basis @ np.linalg.lstsq(basis, own, rcond=None)[0]
        away = bool(np.abs(best - th).max() > APART and e @ e < own @ own)
        found[th.tobytes()] = (float(away), 1.0 - float(e @ e) / float(own @ own) if away else 0.0, float(own @ own) / rows, 1.0 - float(left @ left) / float(((own - own.mean()) ** 2).sum()))
    other, gain, square, additive = np.array([found[th.tobytes()] for th in st.theta]).T
    return dict(ambiguous=float(other.mean()), gain=float(gain.max()), square=float(square.mean()), additive=float(additive.mean()), drawn=dict(st.info["drawn"]))


# ------------------------------------------------------------------------------------------------------------ scores
SETS = ("ALL", "PRED", "REV", "FIRST", "DRIFT")


def masks(segments, batches: int) -> dict:
    """Batches of a score of the response: ALL but batch 0; PRED from the second batch of a true stretch on; of these REV on returns, FIRST on first visits, DRIFT on drifting stretches."""
    n, kind, seen = np.zeros(batches, int), np.zeros(batches, int), set()
    for first, length, level in segments:
        n[first:first + length], kind[first:first + length] = np.arange(1, length + 1), 2 if level < 0 else int(level in seen)
        seen.add(level)
    later = n >= 2
    return dict(ALL=np.arange(batches) > 0, PRED=later, REV=later & (kind == 1), FIRST=later & (kind == 0), DRIFT=later & (kind == 2))
