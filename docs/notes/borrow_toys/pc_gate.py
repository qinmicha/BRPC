"""Reads the records of pc_run.py and prints the gate of method2.md: per cell the ratio PC / mix learned of the RMSE of theta, paired by stream.

Scores: ALL all batches; FIRST the first two batches of every regime after the opening one that is NOT a return; RET the same of returns (cell R); LATE batches 3-10 of the regimes after the opening one;
MOVED / REST (cells with a partial change): the coordinates that moved at the regime's start, and the others, over all batches of the regimes after the opening one.
Usage: python pc_gate.py [folder]"""
import glob
import json
import math
import sys

import numpy as np
from scipy.stats import t as student

OUT = sys.argv[1] if len(sys.argv) > 1 else "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/pc_out"
CELLS = ("P1", "P2", "X", "F", "R", "PV")
SEEDS = dict(P1=range(43000, 43006), P2=range(43010, 43016), F=range(43020, 43026), R=range(43030, 43036), X=range(43040, 43046), PV=range(43050, 43056))


def scores(rec, arm):
    th, m, order = np.array(rec["theta"]), np.array(rec["runs"][arm]["mean"]), rec["order"]
    se, T = (m - th) ** 2, len(th)
    seg, pos = np.arange(T) // 10, np.arange(T) % 10
    back = np.array([o in order[:i] for i, o in enumerate(order)])[seg]
    later = seg > 0
    out = dict(ALL=se.mean(), FIRST=se[later & ~back & (pos < 2)].mean(), LATE=se[later & (pos >= 2)].mean())
    if back.any():
        out["RET"] = se[later & back & (pos < 2)].mean()
    tg = np.array(rec["target"])
    moved = np.abs(np.diff(np.array(rec["phi"]), axis=0)) > 1e-9          # [regimes - 1, d], by the physical parameter
    if moved.sum(1).max() < moved.shape[1]:
        mv = np.zeros_like(se, bool)
        for g in range(1, len(order)):
            mv[g * 10:(g + 1) * 10] = moved[g - 1][None]
        out["MOVED"], out["REST"] = se[later[:, None] & mv].mean(), se[later[:, None] & ~mv].mean()
    return {k: math.sqrt(v) for k, v in out.items()}


def main():
    for cell in CELLS:
        recs = [json.load(open(f)) for f in sorted(glob.glob(f"{OUT}/{cell}_*.json")) if int(f.split("_")[-1].split(".")[0]) in SEEDS.get(cell, range(0))]
        if not recs:
            continue
        a, b = [scores(r, "mix") for r in recs], [scores(r, "pc") for r in recs]
        ch = np.array([[r["runs"][x]["changes"] for x in ("mix", "pc")] for r in recs], float)
        kinds = np.mean([r["runs"]["pc"]["kinds"] for r in recs], 0)
        sec = np.mean([[r["runs"][x]["seconds"] for x in ("mix", "pc")] for r in recs], 0)
        print(f"\n{cell}: {len(recs)} streams; recorded changes mix {ch[:, 0].mean():.1f}, pc {ch[:, 1].mean():.1f} (14 true; ratio {ch[:, 1].mean() / ch[:, 0].mean():.2f}); "
              f"pc's counts of kinds full / single / pair {np.round(kinds, 1).tolist()}; seconds a run {sec[0]:.0f} and {sec[1]:.0f}")
        for k in a[0]:
            x, y = np.array([s[k] for s in a]), np.array([s[k] for s in b])
            d = np.log(y / x)
            half = student.ppf(0.975, len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
            print(f"   {k:6s} mix {x.mean():.3f}  pc {y.mean():.3f}  ratio, geometric mean {math.exp(d.mean()):.3f} [{math.exp(d.mean() - half):.3f}, {math.exp(d.mean() + half):.3f}]  "
                  f"streams below 1: {int((d < 0).sum())} of {len(d)}  per stream {np.round(np.exp(d), 2).tolist()}")


if __name__ == "__main__":
    main()
