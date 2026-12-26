"""The streams of v5.30 (docs/notes/v530_spec.md, binding), in the study all with the plant's responses.  Stream seed = split id = particle seed.

    R4      24 new redraws of mode 1's rows, 4500-4523, and P20, 6, 4594-4599: built by v5.22's code (recall_compare.streams), as in v5.28
    SWING   drift.  24 redraws, 4530-4553: ALL 1,200 rows of mode 0, each whole (x, y, theta), in a new order, 60 batches of 20.  The path sin(2 pi (j / P + u)) at the places j = 0 .. 1199, P
            log-uniform on 200 to 1,200 rows, drawn again while it lies in 360 to 440 (mode 0's own is 400), u uniform; the place with the i-th lowest value gets the row with the i-th lowest
            theta, ties at random on both sides.  Where a cycle is not complete the rank matching bends the sine
    MIX     switching.  12 redraws, 4580-4591: 192 batches of 4 rows, 16 stretches of 12, by turns constant (5, 10, 15, 20 min, mode 1's rows, every level twice, never twice running) and
            drifting (the rows of mode 0 nearest to a walk or a swing, ties at random, no row twice).  Its segments are the constant stretches alone: visits are counted on them
    PAPER   mode 1 and MODE0 in the order of the file, known for long: particle seeds 0-2
Truth of a batch: the mean theta of its rows.
SWING's rivals: recall_compare hands the paper's runner mode 0's rows only for the arm called MODE0, so as_mode0 gives them the stream under that name; the runner's own check then compares
every batch, inputs, responses and theta, with the stream's.
A NEW redraw is built by a job of the study alone; neither a development launch nor a check gets one, and while checks run (CHECKS in the environment) nobody does.  make and every builder below
it (own, swing, mix) ask `guard`: the builders refuse the numbers of the study unless the study is named.
DEVELOPMENT: R4 and P20 on the three old redraws and PAPER, with the plant's responses; SWING, MIX and MODE0 with seeds of their own and ARTIFICIAL responses, A's curve at the row's theta + 0.10 e."""
from __future__ import annotations

import os
from types import SimpleNamespace
from typing import List

import numpy as np

from calib.recall import dim_real as D
from tools.recall_compare import streams as S
from tools.recall_compare.streams import Unit

from . import fail

NEW = {"R4": tuple(range(4500, 4524)), "SWING": tuple(range(4530, 4554)), "MIX": tuple(range(4580, 4592)), "P20": tuple(range(4594, 4600))}
FULL = 12                                                # SWING redraws on which every configuration of the paper's code runs and the rival is chosen
KNOWN, SEEDS = ("PAPER", "MODE0"), (0, 1, 2)
KINDS, OWN = (*NEW, *KNOWN), ("SWING", "MIX")
OLD, TRIAL, NOISE = tuple((1080 + i, 400 + 10 * i) for i in range(3)), 9700, 900          # development: v5.22's old redraws; first seed of SWING and MIX; first noise number of MODE0
CHECKS = "V530_CHECKS"                                   # set by test_v530.py for itself and for the launches it starts
PERIOD, AGAIN = (200.0, 1200.0), (360.0, 440.0)          # rows
LEVELS, STRETCH = (5, 10, 15, 20), 12                    # of MIX: minutes, batches
TAG = 530


def units(real: bool, streams: int = 3) -> List[Unit]:
    """All units of the study, or those of a development launch."""
    if real:
        return [Unit(k, s, s, s) for k, seeds in NEW.items() for s in seeds] + [Unit(k, None, None, p) for k in KNOWN for p in SEEDS]
    out = [Unit(k, s, c, c) for k in ("R4", "P20") for s, c in OLD[:streams]] + [Unit(k, *(TRIAL + i,) * 3) for k in OWN for i in range(streams)]
    return out + [Unit("PAPER", None, None, p) for p in SEEDS[:streams]] + [Unit("MODE0", None, NOISE + p, p) for p in SEEDS[:streams]]


def guard(real: bool, *numbers) -> None:
    """Refuses 4500 to 4599, the block of the new redraws, to everybody but a job of the study, and to all while checks run."""
    if any(n is not None and 4500 <= int(n) <= 4599 for n in numbers):
        if not real:
            fail("a new redraw is built by the study alone")
        if os.environ.get(CHECKS):
            fail("no new redraw while the checks run")


# ------------------------------------------------------------------------------------------------------------ orders of rows
def period(g) -> float:
    while True:
        P = float(np.exp(g.uniform(*np.log(PERIOD))))
        if not AGAIN[0] <= P <= AGAIN[1]:
            return P


def ranked(path: np.ndarray, theta: np.ndarray, g) -> np.ndarray:
    """The row for every place of the path: i-th lowest theta to the i-th lowest value, ties at random on both sides (values equal to nine decimals are ties)."""
    row = np.lexsort((g.random(len(theta)), np.round(theta, 9)))
    place, out = np.lexsort((g.random(len(path)), np.round(path, 9))), np.empty(len(path), int)
    out[place] = row
    return out


def swing(seed: int, real: bool = False) -> tuple:
    """(rows of mode 0 [60, 20], the period in rows).  real: for a job of the study."""
    guard(real, seed)
    g = np.random.default_rng([TAG, 1, int(seed)])
    P, u = period(g), g.random()
    return ranked(np.sin(2.0 * np.pi * (np.arange(1200) / P + u)), theta_of(0), g).reshape(60, 20), P


def drift(shape: str, g) -> np.ndarray:
    """The wanted theta of a drifting stretch of MIX, minutes per batch."""
    if shape == "walk":                                  # reflected at 3 and 20 min
        s = np.exp(g.uniform(*np.log((0.1, 1.0))))
        y = np.mod(g.uniform(3.0, 20.0) + np.concatenate([[0.0], np.cumsum(s * g.standard_normal(STRETCH - 1))]) - 3.0, 34.0)
        return 3.0 + np.where(y > 17.0, 34.0 - y, y)
    P, A = np.exp(g.uniform(*np.log((50.0, 300.0)))), g.uniform(2.0, 8.5)
    return g.uniform(3.0 + A, 20.0 - A) + A * np.sin(2.0 * np.pi * (np.arange(STRETCH) / P + g.random()))


def nearest(want: np.ndarray, theta: np.ndarray, free: np.ndarray, g) -> np.ndarray:
    """[batches, 4]: the four free rows nearest to every wanted theta, ties at random, the batches served in random order; they are taken out of `free`."""
    out = np.empty((len(want), 4), int)
    for t in g.permutation(len(want)):
        i = np.flatnonzero(free)
        out[t] = g.permutation(i[np.lexsort((g.random(len(i)), np.round(np.abs(theta[i] - want[t]), 9)))[:4]])
        free[out[t]] = False
    return out


def mix(seed: int, real: bool = False) -> tuple:
    """(rows [192, 4]: below 1200 mode 0's, from 1200 on mode 1's; the constant stretches as segments).  real: for a job of the study."""
    guard(real, seed)
    g, left, order = np.random.default_rng([TAG, 2, int(seed)]), {i: 2 for i in range(4)}, []
    while len(order) < 8:
        can = [i for i in left if left[i] and (not order or order[-1] != i)]
        if not can:                                      # only the last level is left: from the start
            left, order = {i: 2 for i in range(4)}, []
            continue
        order.append(int(g.choice(can)))
        left[order[-1]] -= 1
    level, theta, free, rows, seg = np.round(theta_of(1)).astype(int), theta_of(0), np.ones(1200, bool), [], []
    pool = [1200 + g.permutation(np.flatnonzero(level == v)) for v in LEVELS]
    for k, i in enumerate(order):
        back, n = order[:k].count(i), 4 * STRETCH
        seg.append(dict(tau=2 * STRETCH * k, len=STRETCH, reg=i, revisit=back > 0))
        rows += [pool[i][n * back:n * (back + 1)].reshape(-1, 4), nearest(drift(("walk", "swing")[(k + int(seed)) % 2], g), theta, free, g)]
    return np.concatenate(rows), seg


def theta_of(mode: int) -> np.ndarray:
    return D.plant_frame(mode)["CustomerLbd_min"].to_numpy(float)


# ------------------------------------------------------------------------------------------------------------ streams
def own(u: Unit, real: bool) -> SimpleNamespace:
    """A stream of SWING or MIX in the form of dim_real's, with path: what the order gave (minutes per batch)."""
    guard(real, u.seed, u.split, u.particle)
    e, frames = D.emulator(), [D.plant_frame(m) for m in ((0,) if u.arm == "SWING" else (0, 1))]
    every = lambda c: np.concatenate([f[c].to_numpy(float) for f in frames])
    X, th = e.x_s(np.column_stack([every(c) for c in D.X_COLS])), every("CustomerLbd_min")
    rows, more = swing(u.seed, real) if u.arm == "SWING" else mix(u.seed, real)
    seg = [] if u.arm == "SWING" else more
    noise = D.SIGMA_PLANT * np.random.default_rng([54, int(u.split), 0]).standard_normal(len(th))
    respond = (lambda r, Y=e.y_s(every("NetRevenue")): Y[r]) if real else lambda r: np.diagonal(e.y_sim(X[r], e.theta_s(th[r]))) + noise[r]
    st = SimpleNamespace(unit=u, real=bool(real), raw=None, segments=seg, fam=D.PlantProblem((1.0, 30.0), D._box()), batches=[])
    for t, r in enumerate(rows):
        s = next((i for i, v in enumerate(seg) if v["tau"] <= t < v["tau"] + v["len"]), None)
        st.batches.append(dict(x=X[r], y=respond(r), th=np.array([e.theta_s(th[r]).mean()]), seg=-1 if s is None else s, reg=-1 if s is None else seg[s]["reg"], N=len(r), rows=[int(v) for v in r]))
    if not real and u.arm == "SWING":
        S.through_raw(st)                                # what the paper's runner reads is in raw units
    means = th[rows].mean(1)
    step = np.abs(np.diff(means))
    st.path = dict(period=more if u.arm == "SWING" else None, step=float(step.mean()), largest=float(step.max()), within=float(th[rows].std(1).mean()))
    return st


def make(u: Unit, real: bool) -> SimpleNamespace:
    """The stream of a unit.  real: asked for by a job of the study."""
    guard(real, u.seed, u.split, u.particle)
    if u not in units(real):
        fail(f"{u.name}: not a stream of {'the study' if real else 'development'}")
    S.refuse(u)
    if u.arm in OWN:
        return own(u, real)
    st = S.make(u, real or u.arm != "MODE0")
    st.path = None
    return st


def as_mode0(st) -> SimpleNamespace:
    """A SWING stream under the name by which recall_compare reads mode 0's rows for the paper's runner (module text)."""
    if st.unit.arm != "SWING":
        fail(f"{st.unit.name} is not made of mode 0's rows alone")
    return SimpleNamespace(**{**vars(st), "unit": Unit("MODE0", None, st.unit.split, st.unit.particle)})


def about(st) -> dict:
    return dict(S.about(st), path=st.path)


def seen(st) -> SimpleNamespace:
    """The stream as our filters get it (recall_compare.streams.seen).  MIX without its segments: no filter is told that there are any."""
    return S.seen(st if st.unit.arm != "MIX" else SimpleNamespace(**{**vars(st), "segments": []}))
