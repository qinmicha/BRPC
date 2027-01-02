"""The two streams of v5.54 from the 1200 old rows, and the plant simulator in the units of POP.  The rows were used for development: nothing here is a confirmation.

    paper    calib/recall/dim_real.py `plant1`, 20 rows a batch, the rows in the paper's order: ONE stream; a seed is the methods' random numbers alone.  5, 10, .. 30 min, 10 batches each, no level comes back
    replay   `plant1-replay`, 4 rows a batch, rows of a level permuted by the seed, the order of the levels too: 24 segments of 12 batches, every level four times"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real
from tools import compare_brpc_plantsim as P
from tools.recall_multi import streams as MS
from tools.recall_several import streams as S5

from . import fail

ARMS = {"paper": ("plant1", 20), "replay": ("plant1-replay", 4)}
SEEDS = {"paper": range(59000, 59010), "replay": range(59010, 59034)}
TRIAL = range(59190, 59200)                               # of the checks and the small trial
BOX, UNITS = 3.0, 2.0                                     # POP: theta in [0, 3], and responses times 2, so that its noise floor 0.2 is the 0.10 of every other arm
POINTS = 2901                                             # of Plant's table


def make(name: str, seed: int, trial: bool = False) -> SimpleNamespace:
    if seed not in (TRIAL if trial else SEEDS[name]):
        fail(f"{name}, seed {seed}: not a stream of {'the trial' if trial else 'the study'}")
    P.guard(seed, seed)
    plant, rows = ARMS[name]
    return dim_real.make_real_stream(plant, seed, batch=rows, **(dict(row_split="both", split_id=seed, response="real") if name == "replay" else {}))


def minutes(st) -> np.ndarray:
    return P.truth_minutes(st)


class Plant:
    """y_sim of the frozen network as the filters want it: theta [M, 1] in [0, 3] for the box of the recall streams, 1 to 30 min.
    For the stream's own rows it is read off a table, linear in theta between points 0.01 min apart; the network is piecewise linear, so this is its own number but for the kinks (test_v554.py).  POP asks for millions of them."""
    dth, dx, letter, kind, unit = 1, 5, "plant", "real", "min"
    lo, hi = np.zeros(1), np.full(1, BOX)
    sigma = sigma_floor = UNITS * dim_real.SIGMA_PLANT

    def __init__(self, prob, X):
        self.prob = prob
        self.a, self.b = float(prob.lo[0]), float(prob.hi[0] - prob.lo[0]) / BOX
        X = np.asarray(X, float).reshape(-1, 5)
        self.at = {x.tobytes(): i for i, x in enumerate(X)}
        self.table = np.concatenate([self.network(X, v) for v in np.array_split(np.linspace(0.0, BOX, POINTS), 30)])

    own = lambda self, TH: self.a + self.b * np.asarray(TH, float).reshape(-1)
    minutes = lambda self, th: self.prob.err_zero + self.prob.err_scale * self.own(th)
    network = lambda self, X, TH: UNITS * self.prob.ysim(X, self.own(TH))

    def ysim(self, X, TH) -> np.ndarray:
        th = np.asarray(TH, float).reshape(-1)
        rows = np.array([self.at[x.tobytes()] for x in np.asarray(X, float).reshape(-1, 5)])
        u = np.clip(th, 0.0, BOX) * ((POINTS - 1) / BOX)
        i = np.minimum(u.astype(int), POINTS - 2)
        w, T = (u - i)[:, None], self.table
        return (1.0 - w) * T[i[:, None], rows] + w * T[i[:, None] + 1, rows]

    def ysim32(self, X, TH) -> np.ndarray:
        return self.ysim(X, TH).astype(np.float32)

    def jacobian(self, X, TH) -> np.ndarray:
        """Differences over 0.2 min, which smooth the kinks.  Only proposals read it, and their weights divide by what they proposed."""
        th, h = np.asarray(TH, float).reshape(-1), 0.01
        up, down = np.minimum(th + h, BOX), np.maximum(th - h, 0.0)
        return ((self.ysim(X, up) - self.ysim(X, down)) / (up - down)[:, None])[:, :, None]

    def parts(self, X, grid) -> tuple:
        """One parameter is a sum over its parameters."""
        return self.ysim(X, grid)[None], np.zeros(len(X))

    def own_parts(self, X, TH) -> np.ndarray:
        return self.ysim(X, TH)[:, None]

    def min_sse(self, X, y) -> float:
        return UNITS ** 2 * self.prob.min_sse(X, np.asarray(y, float) / UNITS)


def filters_form(st) -> MS.Stream:
    """The same batches for POP."""
    X, Y = np.array([b["x"] for b in st.batches]), UNITS * np.array([b["y"] for b in st.batches])
    fam = Plant(st.fam, X)
    th = (np.array([b["th"][0] for b in st.batches]) - fam.a) / fam.b
    return MS.Stream("A", st.seed, fam, X, Y, th[:, None], S5.noise(fam, X, Y), np.array([s["reg"] for s in st.segments]), 0, 1)
