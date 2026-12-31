"""The toys of method4 (gates: method4_gate.md).  SW is the repository's code (tools/recall_switch/switch.py through tools/recall_fast); nothing in the repository is changed.

    measure                         M1 and M2: over-dispersion of the score, and the projection under another input law (no filter)
    L family scale first n          one constant regime, 150 batches of 4 rows, uniform inputs: SW as it is, and with the residual variance held at the noise variance
    S family scale first n          one constant plant state, 15 visits with input laws of their own: SW as it is, with rows weighted by 1 / density (tilts told), and with the tilts estimated from the inputs
scale: factor on the VARIANCE of the simulator's error (1: as in the studies).  Nothing of the truth reaches an arm, but the told tilts of the arm that is called a ceiling."""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

from tools.recall_fast import filters as FF
from tools.recall_fast import kernels as K
from tools.recall_multi import streams as MS
from tools.recall_range import streams as R
from tools.recall_several import streams as S5
from tools.recall_several.filters import Settings
from tools.recall_share import simulator as M
from tools.recall_switch import switch as W

TAG, T, ROWS, D, INPUTS, NOISE, LENGTH, TILT = 4500, 150, 4, 5, 8, S5.NOISE, 10, 0.8
SIZES = dict(A=W.Size(), B=W.Size(192, 2048, 10240, 12288))
OUT, BIG = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/sw_out", 1e5


def truth_of(family: str, seed: int, scale: float):
    if not 45000 <= seed <= 45099:
        raise SystemExit("seeds 45000-45099 only")
    if family == "A":
        t = S5.Truth("C", D, seed)
        t.beta, t.A, t.kept = t.beta * math.sqrt(scale), t.A * math.sqrt(scale), {}
        return t
    return M.Truth((TAG, seed, 0), M.SIZE * scale)


def level(family: str, truth, r) -> np.ndarray:
    while True:
        th = r.uniform(*S5.INSIDE, D)
        if (R if family == "A" else M).identified(truth, th):
            return th


def tilted(r, c: np.ndarray, n: int) -> np.ndarray:
    """n rows whose input j has the density 1 + c_j (2x - 1)."""
    u, cc = r.random((n, INPUTS)), np.where(np.abs(c) < 1e-9, 1e-9, c)
    return np.where(np.abs(c) < 1e-9, u, (-(1.0 - cc) + np.sqrt((1.0 - cc) ** 2 + 4.0 * cc * u)) / (2.0 * cc))


def stream(family: str, seed: int, scale: float, shift: bool):
    """(the stream, the tilts of every batch [T, INPUTS])"""
    truth, r = truth_of(family, seed, scale), np.random.default_rng([TAG, seed, "AB".index(family), int(round(10 * scale)), int(shift)])
    th, c = level(family, truth, r), np.zeros((T, INPUTS))
    if shift:
        for v in range(T // LENGTH):
            c[v * LENGTH:(v + 1) * LENGTH, r.choice(INPUTS, 2, replace=False)] = TILT * r.choice([-1.0, 1.0], 2)
    X = np.array([tilted(r, c[t], ROWS) for t in range(T)])
    Y = np.array([truth(X[t], th) for t in range(T)]) + NOISE * r.standard_normal((T, ROWS))
    st = MS.Stream("L" if not shift else "S", seed, truth.fam, X, Y, np.repeat(th[None], T, 0), S5.noise(truth.fam, X, Y), np.zeros(T // LENGTH, int), LENGTH, 1, 0.0, {})
    return st, c


# ------------------------------------------------------------------------------------------------------------ SW and its variants
class Fixed(FF.Learned):
    """The residual variance held at the floor: its law is a point mass that every new label inherits."""

    def passed(self, a, b) -> tuple:
        return np.full_like(a, BIG), np.full_like(b, BIG * self.floor)


def weighted(cls):
    class Rows(cls):
        """sse with a weight for every row."""

        def sse(self, b: int, t: int, x: np.ndarray, v: np.ndarray) -> np.ndarray:
            X, Y = self.st.X[b:t + 1].reshape(-1, INPUTS), self.st.Y[b:t + 1].ravel().astype(np.float32)
            w = (self.row[b:t + 1] * np.asarray(v)[b:t + 1, None]).ravel()
            out = np.empty(len(x))
            for i in range(0, len(x), 8192):
                e = Y[None, :] - self.st.fam.ysim32(X, x[i:i + 8192])
                out[i:i + 8192] = (e * e).astype(np.float64) @ w
            return out
    return Rows


def sw(st, family: str, arm: str, row=None, rep: int = 0):
    size = SIZES[family]
    cls = dict(A=FF.Additive, B=FF.Coupled)[family]
    world = (weighted(cls) if row is not None else cls)(st, Settings()._replace(start=size.start), rep)
    world.exact = False
    if row is not None:
        world.row = row
    if arm == "fixed":
        return FF.own(W.run, log_lower=K.log_lower, SHAPE=BIG)(world, "hdp", "shared", size, NOISE ** 2, Fixed)
    return FF.switching(world, "hdp", "shared", size, NOISE ** 2)


def estimated(X: np.ndarray) -> np.ndarray:
    """Weights [T, ROWS] from the inputs alone: the tilt of every input from the last LENGTH batches, shrunk, 1 / density, scaled to mean one over that window."""
    out = np.ones(X.shape[:2])
    for t in range(len(X)):
        win = X[max(0, t - LENGTH + 1):t + 1].reshape(-1, INPUTS)
        m, se = 3.0 * (2.0 * win - 1.0).mean(0), 3.0 * math.sqrt(1.0 / 3.0 / len(win))
        c = np.clip(m * m * m / (m * m + se * se), -0.9, 0.9)
        dens = lambda x: np.prod(1.0 + c * (2.0 * x - 1.0), -1)
        out[t] = (1.0 / dens(X[t])) / np.mean(1.0 / dens(win))
    return out


def record(st, r, began: float) -> dict:
    e = np.sqrt(((r.mean - st.theta) ** 2).mean())
    return dict(rmse=float(e), late=float(np.sqrt(((r.mean - st.theta) ** 2)[50:].mean())), labels=[float(r.labels[t]) for t in (49, 99, 149)], best=len(set(r.best)), changes=float(r.change[1:].sum()),
                new=float(r.new[1:].sum()), seconds=float(r.seconds), built=began)


def cells(kind: str, family: str, scale: float, first: int, n: int) -> None:
    os.makedirs(OUT, exist_ok=True)
    for seed in range(first, first + n):
        t0 = time.process_time()
        st, c = stream(family, seed, scale, kind == "S")
        built, rec = time.process_time() - t0, {}
        if kind == "L":
            arms = dict(sw=("learned", None), fixed=("fixed", None))
        else:
            told = 1.0 / np.prod(1.0 + c[:, None, :] * (2.0 * st.X - 1.0), -1)
            arms = dict(sw=("learned", None), told=("learned", told), est=("learned", estimated(st.X)))
        for name, (arm, row) in arms.items():
            rec[name] = record(st, sw(st, family, arm, row), built)
        json.dump(rec, open(f"{OUT}/{kind}_{family}_{scale:g}_{seed}.json", "w"))
        print(f"{kind} {family} x{scale:g} {seed} (built {built:.0f} s): " + "; ".join(f"{k} rmse {v['rmse']:.3f} labels {v['labels'][-1]:.2f} (best {v['best']}) changes {v['changes']:.1f} {v['seconds']:.0f} s" for k, v in rec.items()), flush=True)


# ------------------------------------------------------------------------------------------------------------ measurements
def measure() -> None:
    r = np.random.default_rng([TAG, 99])
    for family in "AB":
        for scale in (1.0, 4.0):
            truth = truth_of(family, 45090, scale)
            lam, move, sd80, ratio, v_all = [], [], [], [], []
            for _ in range(8):
                th = level(family, truth, r)
                X = truth.X
                J, dl = truth.fam.jacobian(X, th[None])[0], truth.delta(X, th)
                v = float((dl ** 2).mean()) + NOISE ** 2
                G, Kk = J.T @ J / len(X), (J * (dl ** 2 + NOISE ** 2)[:, None]).T @ J / len(X)
                lam.append(np.sort(np.linalg.eigvals(np.linalg.solve(v * G, Kk)).real))
                sd = np.sqrt(v * np.diag(np.linalg.inv(G)) / 80.0)
                for _ in range(3):
                    c = np.zeros(INPUTS)
                    c[r.choice(INPUTS, 2, replace=False)] = TILT * r.choice([-1.0, 1.0], 2)
                    Xt = tilted(r, c, len(X))
                    new = truth.search.locally(Xt, truth(Xt, th), th)[0]
                    move.append(new - th), ratio.append((new - th) / sd)
                sd80.append(sd), v_all.append(v)
            lam, move, ratio = np.array(lam), np.array(move), np.array(ratio)
            print(f"family {family}, error variance x{scale:g}: residual variance {np.mean(v_all):.3f} ({np.mean(v_all) / NOISE ** 2:.1f} times the noise);  M1 eigenvalues of (vG)^-1 K: largest, median over thetas "
                  f"{np.median(lam[:, -1]):.2f} (range {lam[:, -1].min():.2f}-{lam[:, -1].max():.2f}), smallest {np.median(lam[:, 0]):.2f};  M2 move of the projection under the tilted law: rms of a coordinate "
                  f"{np.sqrt((move ** 2).mean()):.3f}, median |move| {np.median(np.abs(move)):.3f}, 90 % {np.quantile(np.abs(move), 0.9):.3f};  posterior sd of an 80-row label {np.mean(sd80):.3f};  "
                  f"move / that sd: rms {np.sqrt((ratio ** 2).mean()):.2f}, median {np.median(np.abs(ratio)):.2f}", flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "measure":
        measure()
    else:
        if len(a) > 6:                                    # rows a batch other than 4: an exploratory cell with files of its own
            ROWS, OUT = int(a[6]), OUT + f"_rows{int(a[6])}"
        cells(a[1], a[2], float(a[3]), int(a[4]), int(a[5]))
