"""Toy 2: the present filter (prior mix, learned noise) with and without births of the kind "partial change", on streams of my own (seeds 43000-43099).  The gate is in method2.md.

Streams: v5.31's simulator and error function, 5 parameters, ROWS rows a batch, 15 regimes of 10 batches.
    P1, P2   at every change one (two) coordinates, chosen at random, are redrawn uniformly, at least 0.3 away; every theta passes v5.33's screen
    F        15 levels, all coordinates new every time, nothing returns
    R        5 levels x 3 visits, all coordinates new, regimes return (v5.37's R4 with other seeds)
    X        as P1 for the PHYSICAL parameter phi, but the response is f(x, phi) + F(x)'(beta + g(phi)), the error NOT projected again: the score's target is the least-squares fit next to
             phi on the 3,000 reference rows, which shifts in the unmoved coordinates too
    PV       every coordinate has three values of its own, at least 0.3 apart; at a change one coordinate goes to another of ITS values
Arms: mix (the copy with pc=None, the repository's numbers) and pc (pc_filter.run with PC below).  Nothing of the truth reaches an arm.
Usage: python pc_run.py cell first_seed streams [batches]"""
from __future__ import annotations

import json
import math
import sys
import time

import numpy as np

from tools.recall_multi import streams as MS
from tools.recall_range import streams as R
from tools.recall_several import streams as S5
from tools.recall_several.filters import Settings

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import pc_filter2 as PF                                   # noqa: E402

TAG, LENGTH, REGIMES, ROWS, D = 4300, 10, 15, 4, 5
PC = dict(points=512, pairs=True, values=0.5)             # the version of the gate
OUT = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/pc_out"
GUARD = False


def levels(cell: str, truth, r) -> tuple:
    """(the regimes' parameters [REGIMES, D], the level of each regime)"""
    def fresh(others=()):
        while True:
            th = r.uniform(*S5.INSIDE, D)
            if MS.far(th, others, S5.APART) and R.identified(truth, th):
                return th
    if cell == "R":
        order, lv = [int(o) for o in MS.visit_order(5, 3, r)], []
        while len(lv) < 5:
            lv.append(fresh(lv))
        return np.array(lv)[order], order
    if cell == "F":
        lv = []
        while len(lv) < REGIMES:
            lv.append(fresh(lv))
        return np.array(lv), list(range(REGIMES))
    if cell in ("P1", "P2", "X"):
        out = [fresh()]
        while len(out) < REGIMES:
            th = out[-1].copy()
            for k in r.choice(D, 2 if cell == "P2" else 1, replace=False):
                while abs(th[k] - out[-1][k]) < 0.3:
                    th[k] = r.uniform(*S5.INSIDE)
            if R.identified(truth, th):
                out.append(th)
        return np.array(out), list(range(REGIMES))
    if cell == "PV":
        while True:
            vals = np.sort(r.uniform(*S5.INSIDE, (D, 3)), 1)
            if (np.diff(vals, axis=1) >= 0.3).all():
                break
        idx, out, seen = [0] * D, [], []
        out.append(vals[np.arange(D), idx].copy())
        seen.append(tuple(idx))
        while len(out) < REGIMES:
            k, new = int(r.integers(D)), list(idx)
            new[k] = int(r.choice([j for j in range(3) if j != idx[k]]))
            th = vals[np.arange(D), new]
            if R.identified(truth, th):
                idx = new
                out.append(th.copy())
                seen.append(tuple(idx))
        names = {s: i for i, s in enumerate(dict.fromkeys(seen))}
        return np.array(out), [names[s] for s in seen]
    raise SystemExit(f"no cell {cell}")


def build(cell: str, seed: int, batches: int = 0) -> MS.Stream:
    if not 43000 <= seed <= 43099:
        raise SystemExit("seeds 43000-43099 only")
    truth = S5.Truth("C", D, seed)
    g = lambda k: np.random.default_rng([TAG, seed, k])
    phi, order = levels(cell, truth, g(3))
    r = g(4)
    X, e = r.random((REGIMES * LENGTH, ROWS, S5.INPUTS)), r.standard_normal((REGIMES * LENGTH, ROWS))

    def response(x, p):
        if cell != "X":
            return truth(x, p)
        return truth.fam.ysim(x, p[None])[0] + truth.features(x) @ (truth.beta + truth.A @ np.cos(truth.omega @ p + truth.phase))
    target = phi if cell != "X" else np.array([truth.search.locally(truth.X, response(truth.X, p), p)[0] for p in phi])
    Y = np.array([response(X[t], phi[t // LENGTH]) for t in range(len(X))]) + S5.NOISE * e
    T = batches or len(X)
    X, Y = X[:T], Y[:T]
    return MS.Stream(cell, seed, truth.fam, X, Y, np.repeat(target, LENGTH, 0)[:T], S5.noise(truth.fam, X, Y), np.array(order), LENGTH, 1, 0.0,
                     dict(order=order, phi=phi.tolist(), target=target.tolist()))


def main(cell: str, first: int, streams: int, batches: int = 0) -> None:
    import os
    os.makedirs(OUT, exist_ok=True)
    began = time.process_time()
    for seed in range(first, first + streams):
        st = build(cell, seed, batches)
        built = time.process_time() - began
        rec = dict(cell=cell, seed=seed, order=st.info["order"], theta=st.theta.tolist(), target=st.info["target"], phi=st.info["phi"], runs={})
        for arm, pc in (("mix", None), ("pc", PC), ("pcg", dict(PC, guard=True))) if GUARD else (("mix", None), ("pc", PC)):
            r = PF.run(PF.Several(st, Settings(), 0), "mix", "learned", S5.NOISE ** 2, pc)
            rec["runs"][arm] = dict(mean=r.mean.tolist(), changes=int(r.changes), kinds=r.kinds.tolist(), coords=r.coords.tolist(), born=r.born.sum(0).tolist(), seconds=r.seconds, clouds=len(r.clouds), held=int(r.held))
        json.dump(rec, open(f"{OUT}/{cell}_{seed}{'_' + str(batches) if batches else ''}.json", "w"))
        err = {a: math.sqrt(np.mean((np.array(v["mean"]) - st.theta) ** 2)) for a, v in rec["runs"].items()}
        print(f"{cell} {seed}: ALL " + " ".join(f"{a} {v:.3f}" for a, v in err.items()) + f" ratio {err['pc'] / err['mix']:.3f}; changes " + " ".join(str(v['changes']) for v in rec['runs'].values()) + "; "
              f"kinds {np.round(rec['runs']['pc']['kinds'], 1).tolist()}; seconds {rec['runs']['mix']['seconds']:.0f} {rec['runs']['pc']['seconds']:.0f}; in all {time.process_time() - began:.0f} (build {built:.0f})", flush=True)
        began = time.process_time()


if __name__ == "__main__":
    if len(sys.argv) > 5 and int(sys.argv[5]) != 4:       # rows a batch other than 4: an exploratory cell, written to files of its own
        ROWS = int(sys.argv[5])
        OUT = OUT + f"_rows{ROWS}"
    if len(sys.argv) > 6:                                 # the guard's arm too, files of their own
        GUARD, OUT = True, OUT + "_guard"
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0)
