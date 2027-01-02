"""The streams of v5.53 (docs/notes/v553_spec.md, Scenes): batches of 4 or 20 rows, in the order in which they were recorded.

    jumps    one long recording; the hatch is shut or open and other settings jump too.  A segment: the rows between two moves of the hatch, 8 batches for every 10,000 rows
    square   the fast runs: the hatch moves every 1,250 rows or so, 8 batches between two moves
    walk     the hatch WANDERS between 0 and 45 degrees.  A recording is seen in pieces of PIECE rows with a pause of PAUSE rows between them: real gaps, the hatch is elsewhere afterwards.  A segment is a piece; the
             first hatch angle of a piece mostly lies somewhere on the path of an older piece, so a return starts in the middle of the past
TWO STRETCHES IN A ROW AT THE SAME HATCH POSITION ARE ONE SEGMENT, in jumps and square: where one recording ends and the next begins with the hatch where it was, nothing has changed.  No method is told of such a join, no score calls
it a change or a return, and the batches after it count as the later ones of their segment.  A join at which the position differs is a change like any other.  The rule asks the recorded position alone; on train it joins the two
square runs, which end and begin at 45 degrees.  Every walk piece is a segment of its own, in one recording and across two.

A batch is drawn from a stretch of rows: the stretch is cut into as many parts as the batch has rows, and one row is drawn in each.  The stretches follow each other and do not overlap.  Another seed draws other rows
of the same recording: it is no independent repeat.

THE ZERO.  The barometers' difference has an offset of its own in every recording, which C2 does not have.  It is measured once, on rows before the first scored one (ZERO; `usable` refuses anything else), as the intercept of a line through them, and taken off
for every method alike.  What it does afterwards is left in.

THE TRUTH.  jumps, square: the least-squares theta on ALL rows of the stretch.  walk: theta cannot be projected on so few rows, so it is MAP, r as a function of the recorded hatch angle fitted on train, at the mean angle
of the batch's stretch.  regime [batches]: what the hatch itself says: 0 shut, 1 open; in walk the angle in degrees.

info["mr"] is the same stream in the form of the early studies, whose code runs on it (calib/recall/driver.py), as in v5.52.  Their code asks for noiseless curves, which nobody has here: f = simulator at the true theta + the
mean of what the rows leave over it, over the stretch, in walk over the batch's part of it.  That is the discrepancy of this device as far as it is known, a zero that moved.  Only the oracle and the diagnostics read it."""
from __future__ import annotations

import functools
import os
from typing import Dict, List, NamedTuple, Sequence

import numpy as np

from calib.recall import multiregime as MR
from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import data, fail
from . import model as M


class Scene(NamedTuple):
    train: tuple
    test: tuple
    zero: tuple                                          # rows of a recording that give its zero; the stream begins at the second number, in square at the next move of the hatch


RUNS = lambda kind, numbers: tuple(f"{kind}_{k}" for k in numbers)
SCENES: Dict[str, Scene] = dict(
    jumps=Scene(("regime_jumps_single",), ("regime_jumps_multi",), (2000, 10000)),
    square=Scene(RUNS("loads_hatch_mix_fast_run", (1, 2)), RUNS("loads_hatch_mix_fast_run", (3, 4, 5)), (0, 1000)),
    walk=Scene(RUNS("actuators_random_walk", range(2, 9)), RUNS("actuators_random_walk", range(9, 17)), (0, 1000)))
ROWS, LENGTH, PER = (4, 20), 8, 10000                     # rows a batch; batches of a segment in square and walk, and for every PER rows in jumps
PIECE, PAUSE = 1600, 650                                  # rows; four pieces in a recording of 10,000
SHORTEST = 800                                            # rows of a segment in square; a shorter one (a recording that ends early) is left out
MAP = (0.7151, 0.1351)                                    # r at 0 degrees, and what 45 degrees add; `fitted`, on train
CELLS = {f"{s}{n}": (s, n) for s in SCENES for n in ROWS}
STUDY, TRIAL, CHECKS = (58000, 58399), range(58900, 58950), "V553_CHECKS"
TAG = 553


class Unit(NamedTuple):
    cell: str
    seed: int

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"


def guard(real: bool, seed: int) -> None:
    if STUDY[0] <= int(seed) <= STUDY[1]:
        if not real:
            fail("a stream of the study is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")
    elif real or seed not in TRIAL:
        fail(f"seed {seed} belongs to neither the study nor development")


def angle(h) -> np.ndarray:
    """theta of a hatch angle, by MAP."""
    return M.units(MAP[0] + MAP[1] * np.asarray(h, float) / 45.0)


def zero(r: data.Recording, rows: tuple) -> float:
    a, b = rows
    return float(np.polyfit(2.0 * r.x[a:b] - 1.0, r.pressure[a:b], 1)[1])


def stretches(scene: str, r: data.Recording) -> List[tuple]:
    """[(first row, end, batches)] of the segments of a recording."""
    start, T = SCENES[scene].zero[1], len(r.x)
    if scene == "walk":
        return [(a, a + PIECE, LENGTH) for a in range(start, T - PIECE + 1, PIECE + PAUSE)]
    at = [0, *(np.flatnonzero(np.diff(r.hatch > 0)) + 1).tolist(), T]
    if scene == "jumps":
        return [(a, b, round(LENGTH * (b - a) / PER)) for a, b in zip([start, *at[1:-1]], at[1:]) if b - a >= PER // 2]
    return [(a, b, LENGTH) for a, b in zip(at[1:-1], at[2:]) if a >= start and b - a >= SHORTEST]


def usable(scene: str, r: data.Recording) -> List[tuple]:
    """Its stretches, if it has any and the first one begins after the rows of the zero."""
    cut = stretches(scene, r)
    if not cut or min(a for a, *_ in cut) < SCENES[scene].zero[1]:
        raise data.Unfit(f"{r.name}: no stretch, or one that begins before the rows of the zero end")
    return cut


def drawn(a: int, b: int, batches: int, rows: int, g) -> np.ndarray:
    """[batches, rows] row numbers, increasing."""
    edge = np.linspace(a, b, batches * rows + 1).astype(int)
    return (edge[:-1] + np.floor(np.diff(edge) * g.random(batches * rows)).astype(int)).reshape(batches, rows)


def returns(scene: str, segments: Sequence) -> List[int]:
    """Numbers of the segments that are returns: jumps, square, a hatch position that the stream has shown before; walk, every piece but the first."""
    return [k for k, (_, _, o) in enumerate(segments) if (k > 0 if scene == "walk" else o in {q for *_, q in segments[:k]})]


def early(cell: str, seed: int, fam, X, Y, truth, left, segments, back) -> MR.Stream:
    """The early studies' form.  One batch more than is scored, a copy of the last: their row of batch t + 1 has the estimate after batch t.  phi: the constant discrepancy, `left`.
    regimes: blank, nothing of a method reads them; they have no phases, so v5.52's diagnostics compare none."""
    rows, batches, of = X.shape[1], [], [(k, j) for k, (_, n, _) in enumerate(segments) for j in range(n)]
    for t, (k, j) in enumerate([*of, (of[-1][0], of[-1][1] + 1)]):
        q = min(t, len(X) - 1)
        x, th, c = X[q, :, 0], float(truth[q, 0]), float(left[q])
        batches.append(dict(x=x, y=Y[q], f=fam.ysim(x, [th])[0] + c, seg=k, reg=int(segments[k][2]), phase=j, phi=c, th=th, N=rows, lo=0.0, hi=1.0, n_in_seg=j + 1))
    regimes = len({o for *_, o in segments})
    seg = [dict(reg=int(o), s0=0, len=n + (k == len(segments) - 1), tau=a, pred_type="uniform", prev_reg=int(segments[k - 1][2]) if k else -1, revisit=k in back, struct_hit=False) for k, (a, n, o) in enumerate(segments)]
    return MR.Stream(cfg=MR.MRConfig(K=regimes, design="S", batch_size=rows, n_segments=len(seg)), seed=seed, regimes=[MR.Regime(0.0, 0.0, 0.0)] * (1 + max(o for *_, o in segments)), structured=np.zeros(regimes, bool),
                     successor=np.zeros(regimes, int), segments=seg, batches=batches, regime_dist=None, f_grid=np.array([fam.ysim(MR.GRID, [b["th"]])[0] + b["phi"] for b in batches]), sid_extra=f"v5.53 {cell}")


def built(cell: str, recordings: Sequence[data.Recording], seed: int) -> MS.Stream:
    """info: segments [(first batch, batches, regime)], regime: in walk every piece is its own; stretches [(first batch, batches, number of the recording)]; regime [batches]; physical [batches]: theta by MAP; zero; zero_hatch [recordings]: how far the hatch was open over the rows of the zero, 0 to 1; kinds [segments]: first or return; mr."""
    scene, n = CELLS[cell]
    g = np.random.default_rng([TAG, list(CELLS).index(cell), int(seed)])
    fam = M.Tunnel()
    X, Y, truth, hatch, left, seg, parts, zeros, share, t = [], [], [], [], [], [], [], [], [], 0
    for k, r in enumerate(recordings):
        cut, z = usable(scene, r), zero(r, SCENES[scene].zero)
        share.append(float(r.hatch[slice(*SCENES[scene].zero)].mean() / 45.0))
        zeros.append(z)
        y = (r.pressure - z) / M.UNIT
        for a, b, m in cut:
            i, edge = drawn(a, b, m, n, g), np.linspace(a, b, m + 1).astype(int)
            X.append(r.x[i])
            Y.append(y[i])
            h = np.array([r.hatch[p:q].mean() for p, q in zip(edge[:-1], edge[1:])])
            hatch.append(h)
            truth.append(angle(h) if scene == "walk" else np.full(m, M.projection(r.x[a:b], y[a:b])))
            pieces = list(zip(edge[:-1], edge[1:])) if scene == "walk" else [(a, b)] * m
            left.append([float((y[p:q] - fam.ysim(r.x[p:q], [th])[0]).mean()) for (p, q), th in zip(pieces, truth[-1])])
            o = len(seg) if scene == "walk" else int(h[0] > 0)
            if seg and seg[-1][2] == o:
                seg[-1] = (seg[-1][0], seg[-1][1] + m, o)
            else:
                seg.append((t, m, o))
            parts.append((t, m, k))
            t += m
    X, Y, truth, hatch = np.concatenate(X)[:, :, None], np.concatenate(Y), np.concatenate(truth)[:, None], np.concatenate(hatch)
    back = returns(scene, seg)
    info = dict(kinds=["return" if k in back else "first" for k in range(len(seg))], mr=early(cell, int(seed), fam, X, Y, truth, np.concatenate(left), seg, back), segments=seg, stretches=parts, recordings=[r.name for r in recordings], regime=hatch if scene == "walk" else (hatch > 0).astype(float), physical=angle(hatch), zero=zeros, zero_hatch=share)
    return MS.Stream(cell, int(seed), fam, X, Y, truth, S5.noise(fam, X, Y), np.array([o for *_, o in seg]), 0, 1, 0.0, info)


@functools.lru_cache(8)
def trial(u: Unit) -> MS.Stream:
    """A development stream, from train recordings."""
    guard(False, u.seed)
    return built(u.cell, [data.train(n) for n in SCENES[CELLS[u.cell][0]].train], u.seed)


def fitted(window: int = 300) -> tuple:
    """MAP: of the train walks, a line through what stays of pressure and g when the mean of every window of rows is taken off, so that the moving zero does not enter."""
    A, b = [], []
    for name in SCENES["walk"].train:
        r = data.train(name)
        n = len(r.x) // window * window
        off = lambda v: (v[:n].reshape(-1, window) - v[:n].reshape(-1, window).mean(1, keepdims=True)).ravel()
        g = M.S_MAX * (2.0 * r.x - 1.0)
        A.append(np.stack([off(g), off(g * r.hatch / 45.0)], 1))
        b.append(off(r.pressure))
    c = np.linalg.lstsq(np.concatenate(A), np.concatenate(b), rcond=None)[0]
    return float(1.0 - c[0]), float(-c[1])
