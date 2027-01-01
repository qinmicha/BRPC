"""The streams of v5.52 (docs/notes/v552_spec.md, binding): the early studies' problem in one parameter (calib/recall/multiregime.py: truth a1 x cos(a2 x) + a3 x, simulator sin(5 theta x) + 5 x, theta its projection, noise sd 0.2,
inputs in equal strata of [0, 1]) with a plan of visits of our own, so that scenes differ in one thing.  A stream is 30 segments.  A segment follows the PATH of a regime: a2 goes from b0 to b1 in 30 equal steps, the phases, and a
segment covers consecutive ones.  A regime's first visit has all 30 phases, every later visit 8 to 20.

    scene    what a return is                                                          class
    exact    the same regime, constant                                                 static
    near     the same regime with a shift of its own in a1 and a2, constant            static
    start    a path that moves far, from its first phase again                         dynamic
    middle   the same, from a phase drawn between the 4th and the last possible one    dynamic
    mild     `middle` with the early studies' small motion                             beside
    new      nothing returns, constant                                                 beside
    alike    a regime never seen whose response is close to an old one's and whose theta is far from it    beside
Scenes of one seed share lengths and, where they have the same regimes, order.  The guard: nobody but the study builds its streams."""
from __future__ import annotations

import functools
import os
from typing import Dict, List, NamedTuple

import numpy as np

from calib.recall import multiregime as MR
from tools.recall_multi import streams as MS
from tools.recall_multi.model import Family
from tools.recall_several import streams as S5

from . import fail

STATIC, DYNAMIC, BESIDE = "static", "dynamic", "beside"
SCENES = dict(exact=STATIC, near=STATIC, start=DYNAMIC, middle=DYNAMIC, mild=BESIDE, new=BESIDE, alike=BESIDE)
ROWS = (4, 20)                                            # 20: the early studies' and the paper's own number of rows in a batch


class Cell(NamedTuple):
    scene: str
    rows: int


CELLS: Dict[str, Cell] = {f"{s}{n}": Cell(s, n) for s in SCENES for n in ROWS}
SEGMENTS, REGIMES, SHORT, LONG, EARLY = 30, 6, 8, 20, 2
MOVES, MILD, EARLIEST = (2.0, 4.0), 1.0, 3                # how far a2 goes along a path; the early studies' largest; the first phase a return of `middle` may begin with (from 0)
RANGE = (5.0, 9.5)                                        # of a2 at the start of a path, the early studies'; a path that moves far stays in PATHS
PATHS = (4.0, 11.0)
NEAR = ((0.2, 0.5), (0.0, 0.1))                           # size of the shift in a2 and in a1
PAIRS, CLOSE, FAR = 12, 0.2, 0.3                          # `alike`: pairs; the responses' distance at most, theta's at least
STREAMS, FULL, TRIED = 60, 12, 2                                   # seeds of the cells in the verdict; the first ones, with the other scenes and the arms that explain; of a development launch the first TRIED have them
SEEDS = range(57000, 57000 + STREAMS)
BLOCK, TRIAL = (57000, 57399), range(57900, 57950)        # of the study; of development: 57900-57904 chose the setting
FRESH = range(57910, 57918)                               # a development launch takes its streams from here
CHECKS = "V552_CHECKS"                                    # set by test_v552.py for itself and for the launches it starts
TAG = 552


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def full(u: Unit) -> bool:
    """Does this stream have every arm?"""
    return u.seed - SEEDS[0] < FULL if u.seed in SEEDS else u.seed - FRESH[0] < TRIED


def units(real: bool, streams: int = 1) -> List[Unit]:
    """In the order they run: a stream of every cell, then the next; after the full ones only the cells of the verdict."""
    return [u for s in (SEEDS if real else FRESH[:streams]) for c, v in CELLS.items() for u in [Unit(c, s)] if full(u) or SCENES[v.scene] != BESIDE]


CHOSEN = 0                                                # no streams for a choice: the setting is frozen


def choice(real: bool, streams: int = 0) -> list:
    return []


def guard(real: bool, seed: int) -> None:
    if BLOCK[0] <= int(seed) <= BLOCK[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")


# ------------------------------------------------------------------------------------------------------------ the regimes
far = lambda c, others, least: all(MR._l2(c, o) >= least for o in others)


def drawn(scene: str, r) -> list:
    """REGIMES regimes whose mean curves are at least the early studies' 0.25 apart"""
    out, curves = [], []
    for _ in range(100000):
        b0, a1, u = r.uniform(*RANGE), r.uniform(1.5, 3.0), r.uniform(size=2)
        b1 = b0 if SCENES[scene] == STATIC else b0 + (2.0 * u[0] - 1.0) * MILD if scene == "mild" else b0 + (1 if u[0] < 0.5 else -1) * (MOVES[0] + (MOVES[1] - MOVES[0]) * u[1])
        if not PATHS[0] <= b1 <= PATHS[1]:
            continue
        g = MR.Regime(a1=a1, b0=b0, b1=b1)
        c = MR._mean_curve(g)
        if far(c, curves, 0.25):
            out.append(g)
            curves.append(c)
            if len(out) == REGIMES:
                return out
    fail("no regimes that far apart")


def shifted(g: MR.Regime, r) -> MR.Regime:
    """`near`: a copy of its own for every return"""
    s, (a, b) = np.where(r.random(2) < 0.5, -1.0, 1.0), (r.uniform(*v) for v in NEAR)
    return MR.Regime(a1=g.a1 + s[1] * b, b0=g.b0 + s[0] * a, b1=g.b0 + s[0] * a)


def pairs(r) -> list:
    """`alike`: PAIRS times two regimes with close responses and distant thetas, drawn from a wider law: a1 in [0.3, 3], a2 in [1, 11], a3 in [3, 7]; no pair near another one"""
    n = 4000
    a = np.c_[r.uniform(0.3, 3.0, n), r.uniform(1.0, 11.0, n), r.uniform(3.0, 7.0, n)]
    th = np.array([MR.theta_star(tuple(v)) for v in a])
    C = np.array([MR.eta(MR.GRID, v) for v in a])
    left = np.sqrt(((C - np.sin(5.0 * th[:, None] * MR.GRID) - 5.0 * MR.GRID) ** 2).mean(1))
    ok = np.flatnonzero((left < 0.8) & (th > 0.05) & (th < 2.95))             # the simulator's error is no larger than in the other scenes
    a, th, C = a[ok], th[ok], C[ok]
    out, curves = [], []
    for i in range(len(a)):
        d = np.sqrt(((C - C[i]) ** 2).mean(1))
        j = np.flatnonzero((d <= CLOSE) & (np.abs(th - th[i]) >= FAR))
        if len(j) and far(C[i], curves, 0.25):
            j = j[r.integers(len(j))]
            out.append([MR.Regime(a1=float(x), b0=float(y), b1=float(y), a3=float(z)) for x, y, z in (a[i], a[j])])
            curves += [C[i], C[j]]
            if len(out) == PAIRS:
                return out
    fail("not enough pairs")


def plan(scene: str, seed: int) -> tuple:
    """(regimes, [[regime, label, first phase, batches, kind]]).  label: the regime as the scores count it, a shifted copy has its original's; kind: first, return, alike"""
    g = lambda k: np.random.default_rng([TAG, seed, k])
    lens, at, order = g(1).integers(SHORT, LONG + 1, SEGMENTS), g(2), g(3)
    if scene == "alike":
        regs, seq, olds, left = [v for p in pairs(g(4)) for v in p], [], [], list(range(PAIRS))
        later = []                                        # partners whose original has been seen
        while len(seq) < SEGMENTS:
            # an original, then, at least one segment later, its partner; when all have been seen, returns of originals
            ready = [q for q in later if q != seq[-1] + 1]
            if ready and (not left or order.random() < 0.5):
                seq.append(ready[int(order.integers(len(ready)))])
                later.remove(seq[-1])
            elif left:
                k = left.pop(0)
                seq.append(2 * k)
                olds.append(2 * k)
                later.append(2 * k + 1)
            else:
                seq.append(int(order.choice([q for q in olds if q != seq[-1]])))
        seen, out = set(), []
        for k, q in enumerate(seq):
            out.append([q, q, 0, MR.L_FULL if not seen else int(lens[k]), "return" if q in seen else "alike" if q % 2 else "first"])
            seen.add(q)
        return regs, out
    if scene == "new":
        r, regs, curves = g(4), [], []
        while len(regs) < SEGMENTS:                       # the early studies' rule where many regimes are needed: 0.25 from the one before, half of it from all
            b0 = r.uniform(*RANGE)
            v = MR.Regime(a1=r.uniform(1.5, 3.0), b0=b0, b1=b0)
            c = MR._mean_curve(v)
            if far(c, curves, 0.125) and far(c, curves[-1:], 0.25):
                regs.append(v)
                curves.append(c)
        return regs, [[k, k, 0, MR.L_FULL if not k else int(lens[k]), "first"] for k in range(SEGMENTS)]
    regs, out, seen, r = drawn(scene, g(4)), [], set(), g(5)
    for k in range(SEGMENTS):
        q = int(order.choice([v for v in range(REGIMES) if not out or v != out[-1][1]]))
        if q not in seen:
            out.append([q, q, 0, MR.L_FULL, "first"])
            seen.add(q)
            continue
        n, which = int(lens[k]), q
        if scene == "near":
            regs.append(shifted(regs[q], r))
            which = len(regs) - 1
        out.append([which, q, int(at.integers(EARLIEST, MR.L_FULL - n + 1)) if scene in ("middle", "mild") else 0, n, "return"])
    return regs, out


# ------------------------------------------------------------------------------------------------------------ the stream
def source(u: Unit) -> MR.Stream:
    """In the form of the early studies, whose code runs on it.  One batch more than is scored: their row of batch t + 1 has the estimate after batch t."""
    scene, rows = CELLS[u.cell]
    regs, visits = plan(scene, u.seed)
    visits[-1][3] += 1                                    # the batch more, which nobody scores
    r, segments, batches, cache, seen = np.random.default_rng([TAG, u.seed, 6, rows]), [], [], {}, set()
    for k, (which, label, s0, n, _) in enumerate(visits):
        segments.append(dict(reg=label, s0=s0, len=n, tau=len(batches), pred_type="uniform", prev_reg=visits[k - 1][1] if k else -1, revisit=label in seen, struct_hit=False))
        seen.add(label)
        for j in range(n):
            s = min(s0 + j, MR.L_FULL - 1)
            phi = regs[which].phi(s)
            if phi not in cache:
                cache[phi] = MR.theta_star(phi)
            x = (np.arange(rows) + r.random(rows)) / rows
            r.shuffle(x)
            f = MR.truth(x, phi, cache[phi])
            batches.append(dict(x=x, y=f + MR.SIGMA * r.standard_normal(rows), f=f, seg=k, reg=label, phase=s, phi=phi, th=cache[phi], N=rows, lo=0.0, hi=1.0, n_in_seg=j + 1))
    curves = [MR._mean_curve(v) for v in regs]
    grid = np.array([MR.truth(MR.GRID, b["phi"], b["th"]) for b in batches])
    return MR.Stream(cfg=MR.MRConfig(K=len(regs), design="S", batch_size=rows, n_segments=SEGMENTS), seed=u.seed, regimes=regs, structured=np.zeros(len(regs), bool), successor=np.zeros(len(regs), int), segments=segments, batches=batches,
                     regime_dist=np.array([[MR._l2(a, b) for b in curves] for a in curves]), f_grid=grid, sid_extra=f"v5.52 {u.cell}", info=dict(visits=visits))


@functools.lru_cache(4)
def make(u: Unit, real: bool = False, batches: int = 0) -> MS.Stream:
    """The stream in the form of our filters; batches: only the first ones, 0 all.  info: mr, the early studies' form; segments [(first batch, batches, label)]; kinds [segments]"""
    guard(real, u.seed)
    if u.cell not in CELLS or not (u in units(True) if real else u.seed in TRIAL):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    s = source(u)
    n = min(batches or len(s.batches), len(s.batches) - 1)
    b, fam = s.batches[:n], Family(1, 1)
    X, Y, th = np.array([v["x"] for v in b])[:, :, None], np.array([v["y"] for v in b]), np.array([[v["th"]] for v in b])
    seg = [(g["tau"], min(g["len"], n - g["tau"]), int(g["reg"])) for g in s.segments if g["tau"] < n]
    return MS.Stream(u.cell, u.seed, fam, X, Y, th, S5.noise(fam, X, Y), np.array([k for *_, k in seg]), 0, 1, 0.0, dict(segments=seg, kinds=[v[4] for v in s.info["visits"]][:len(seg)], mr=s))
