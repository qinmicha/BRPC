"""The streams of the standing-rows toy (seeds 43100-43199; the gate is in method3_gate.md).  v5.31's simulator and error function, 5 parameters, noise sd 0.2, 15 regimes of 10 batches.

One World a seed holds the truth, the levels, the random inputs and all noise; the cells take what they need from it, so cells of one seed are paired:
    E            5 levels x 3 visits, exact returns
    N0.5 N1 N2   at every return the level's theta has moved from its value at the visit before, in a random direction, so far that the true response changes by k noise sds (rms on 800 reference rows)
    F            15 levels, nothing returns
    M            v5.33's masked construction (tools/recall_apart/streams.py: `masked`): 5 base levels twice and one masked copy of each
    B            E with a shift common to all rows of a batch, N(0, 0.2^2)
`data(cell, rows, standing)` gives what an arm sees: random rows [T, rows - standing], their responses, and the responses of the standing rows; standing = 0: random rows only.
No arm sees a theta, a name or a variance."""
from __future__ import annotations

import functools

import numpy as np

from tools.recall_apart import streams as AP
from tools.recall_multi import streams as MS
from tools.recall_range import streams as R
from tools.recall_several import streams as S5

TAG, D, LEVELS, VISITS, LENGTH, MOST, SIGMA, SHIFT = 4310, 5, 5, 3, 10, 20, S5.NOISE, 0.2
REGIMES, T, MOST_STANDING, CANDIDATES, THETAS = LEVELS * VISITS, LEVELS * VISITS * LENGTH, 4, 512, 256
CELLS = ("E", "N0.5", "N1", "N2", "F", "M", "B")
TRIES = 30


def standing_inputs(fam, r, n: int = MOST_STANDING) -> np.ndarray:
    """n of CANDIDATES uniform inputs, taken one after the other: the one whose simulated response varies most over random parameter vectors, after what the chosen ones explain is removed.  No data."""
    Xc, TH = r.random((CANDIDATES, fam.dx)), r.uniform(fam.lo, fam.hi, (THETAS, fam.dth))
    F = fam.ysim(Xc, TH)
    F = F - F.mean(0)
    out = []
    for _ in range(n):
        j = int(np.argmax((F * F).sum(0)))
        out.append(j)
        u = F[:, j] / np.linalg.norm(F[:, j])
        F = F - np.outer(u, u @ F)
    return Xc[out]


class World:
    def __init__(self, seed: int):
        if not 43100 <= seed <= 43199:
            raise SystemExit("seeds 43100-43199 only")
        self.seed, gen = seed, lambda k: np.random.default_rng([TAG, seed, k])
        self.truth = S5.Truth("C", D, seed)
        self.fam, r = self.truth.fam, gen(3)
        at = []
        while len(at) < REGIMES:                         # the first LEVELS are the levels of E, N and B; all fifteen those of F
            th = r.uniform(*S5.INSIDE, D)
            if MS.far(th, at, S5.APART) and R.identified(self.truth, th):
                at.append(th)
        self.levels, self.order = np.array(at), [int(o) for o in MS.visit_order(LEVELS, VISITS, r)]
        self.Xs = standing_inputs(self.fam, gen(6))
        r = gen(4)
        self.X, self.e, self.es, self.z = r.random((T, MOST, S5.INPUTS)), r.standard_normal((T, MOST)), r.standard_normal((T, MOST_STANDING)), r.standard_normal(T)
        self.ref = self.truth.X[:S5.COARSE]

    # ---- the regimes of a cell: [(theta, response function of (X, theta), name)]; names of returns repeat
    def near(self, k: float) -> list:
        r, now, out = np.random.default_rng([TAG, self.seed, 5, int(round(10 * k))]), {}, []
        for i, o in enumerate(self.order):
            if o in now:
                old, was = now[o], self.truth(self.ref, now[o])
                for _ in range(TRIES):
                    u = r.standard_normal(D)
                    u /= np.linalg.norm(u)
                    lo, hi = 0.0, 1.0
                    for _ in range(30):                  # the step at which the response has moved by k noise sds
                        mid = 0.5 * (lo + hi)
                        new = old + mid * u
                        far = np.sqrt(((self.truth(self.ref, np.clip(new, 0.0, 3.0)) - was) ** 2).mean())
                        lo, hi = (mid, hi) if far < k * SIGMA else (lo, mid)
                    new = old + 0.5 * (lo + hi) * u
                    others = [v for q, v in now.items() if q != o]
                    if (new >= S5.INSIDE[0]).all() and (new <= S5.INSIDE[1]).all() and MS.far(new, others, S5.APART) and self.truth.sound(new, False):
                        break
                else:
                    raise SystemExit(f"seed {self.seed}: no near return found")
                now[o] = new
            else:
                now[o] = self.levels[o]
            out.append((now[o].copy(), self.truth, o))
        return out

    @functools.lru_cache(None)
    def regimes(self, cell: str) -> tuple:
        """([(theta, response, name)], names of masked copies)"""
        if cell in ("E", "B"):
            return [(self.levels[o], self.truth, o) for o in self.order], []
        if cell == "F":
            return [(self.levels[i], self.truth, i) for i in range(REGIMES)], []
        if cell.startswith("N"):
            return self.near(float(cell[1:])), []
        if cell == "M":
            world, drawn = AP.World(self.seed), dict.fromkeys(AP.DRAWN, 0)
            reg, self.copies = AP.masked(world, np.random.default_rng([TAG, self.seed, 7]), drawn)
            return [(th, f, name) for name, th, f, _ in reg], [*range(AP.BASES, 2 * AP.BASES)]
        raise SystemExit(f"no cell {cell}")

    def data(self, cell: str, rows: int, standing: int) -> dict:
        reg, masked = self.regimes(cell)
        n, shift = rows - standing, (SHIFT * self.z if cell == "B" else np.zeros(T))
        Xr, Yr, Ys, theta = self.X[:, :n], np.empty((T, n)), np.empty((T, standing)), np.empty((T, D))
        for t in range(T):
            th, f, _ = reg[t // LENGTH]
            Yr[t] = f(Xr[t], th) + SIGMA * self.e[t, :n] + shift[t]
            if standing:
                Ys[t] = f(self.Xs[:standing], th) + SIGMA * self.es[t, :standing] + shift[t]
            theta[t] = th
        names = [name for _, _, name in reg]
        seg = np.repeat(np.arange(REGIMES), LENGTH)
        back = np.array([names[i] in names[:i] for i in range(REGIMES)])[seg]
        msk = np.array([names[i] in masked for i in range(REGIMES)])[seg]
        return dict(fam=self.fam, Xs=self.Xs[:standing], Xr=Xr, Yr=Yr, Ys=Ys, theta=theta, names=names, ret=back, msk=msk)

    def stream(self, cell: str, rows: int) -> MS.Stream:
        """Random rows only, as the repository's filters take them."""
        d = self.data(cell, rows, 0)
        return MS.Stream(cell, self.seed, self.fam, d["Xr"], d["Yr"], d["theta"], S5.noise(self.fam, d["Xr"], d["Yr"]), np.array(d["names"]), LENGTH, 1, 0.0, {})
