"""v5.38: v5.36's filter on redraws of the old plant rows under several noise laws, for a diagnosis (docs/notes/v538_diagnosis.md).  EXPLORATORY.

    python -m tools.recall_noise_plant.run_v538 [--workers 6]       all jobs without a record; figs/recall/s38/<emulator>_<redraw>.json, written at the job's end
    python -m tools.recall_noise_plant.run_v538 --seen              the streams' facts in the records again, no filter
    python -m tools.recall_noise_plant.run_v538 --check             `rule` and `learned` give v5.36's own numbers on redraw 4800

LAWS, all with v5.36's code: rule, learned    as they are, floor 0.01 = 0.10^2
    rule again, learned again    the same with other random numbers: what the particles alone move
    told          s^2 = mean square of the residuals at the TRUE theta over the stream's rows of that level under that emulator, no less than the floor
    told low      the same without a floor
    flat          s^2 = the floor in every batch
    plug          s_t^2 = the median that `learned` believed after batch t in its own run.  That median has seen batch t, so it carries a slow recognition with it: the arm does not isolate the uncertainty
    learned low   `learned` with the floor 0.0001: the cut, the centre of the first law and the plug of the proposals change together
`told`, `told low` know the truth and are no methods."""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_compare import run_v522 as V22
from tools.recall_compare import streams as S4
from tools.recall_emulator.run_v519 import read_json, write_json
from tools.recall_learn.filters import Settings
from tools.recall_noise import filters as F
from tools.recall_refit import streams as SR
from tools.recall_several.filters import BOX
from tools.recall_static.filters import Plant as Seen

ROOT = Path(__file__).resolve().parents[2]
OUT, LOW = ROOT / "figs/recall/s38", 1e-4
MIX = ("rule", "learned", "told", "told low", "plug", "learned low")
ARMS = {"A": [("mix", q) for q in (*MIX, "flat", "rule again", "learned again")] + [("reset", q) for q in ("rule", "learned", "told", "told low")],
        "E 52100": [("mix", q) for q in MIX] + [("reset", q) for q in ("rule", "learned")]}
JOBS = [(e, k) for i in range(30) for e, n in (("A", 30), ("E 52100", 12)) for k in [4840 + i] if i < n]


def facts(st, emulator: str) -> tuple:
    """(what the arms need, what the report needs) of a redraw under an emulator."""
    v = S4.seen(st)
    emu, sets, freeze = V22.loaded(read_json(ROOT / "figs/recall/s36/manifest.json"), [emulator])
    o = O.Ours(v, emu, freeze)
    like, T = Seen(o.sh, emulator, sets.get(emulator)), len(v.batches)
    lo, hi = float(like.minutes(0.0)), float(like.minutes(BOX))
    f = lambda t, m: like.pf.curves(o.sh.xy[t][0], like.own((np.atleast_1d(m)[:, None] - lo) / (hi - lo) * BOX))
    R = np.array([o.sh.xy[t][1] - f(t, v.theta[t])[0] for t in range(T)])
    up, down = np.minimum(v.theta + 0.1, hi), np.maximum(v.theta - 0.1, lo)                              # the emulator is clipped to the box, so the step ends there too
    slope = np.array([(f(t, up[t]) - f(t, down[t]))[0] / (up[t] - down[t]) for t in range(T)])
    grid = np.linspace(lo, hi, 1201)
    sse = np.array([((o.sh.xy[t][1][None] - f(t, grid)) ** 2).sum(1) for t in range(T)])
    least = sse.min(1) / R.shape[1]
    fit = {str(l): float(grid[sse[v.level == l].sum(0).argmin()]) for l in SR.LEVELS}                     # theta in the box that fits all rows of the level best
    told = np.array([(R[v.level == v.level[t]] ** 2).mean() for t in range(T)])
    key = PF.key(v.part, v.seed, v.split, v.repetition)
    seen = dict(residuals=R.tolist(), slope=slope.tolist(), x=[np.asarray(o.sh.xy[t][0]).tolist() for t in range(T)], told=told.tolist(), rule=[float(x) for x in o.sh.s2[emulator][:T]], least=least.tolist(), fit=fit,
                truth=[float(x) for x in v.theta], level=[int(x) for x in v.level], segments=[[int(a), int(n), SR.LEVELS.index(v.level[a])] for a, n in v.segments], floor=float(o.sh.lik.s2f), lo=lo, hi=hi)
    return like, T, key, seen


def arm(like, T: int, key: tuple, seen: dict, prior: str, law: str, belief=None) -> dict:
    again = law.endswith(" again")
    law, floor = law.replace(" again", ""), LOW if law == "learned low" else seen["floor"]
    w = F.Plant(like, T, key, Settings(), int(again))
    s2 = {"told": np.maximum(seen["told"], floor), "told low": np.array(seen["told"]), "flat": np.full(T, floor), "plug": belief, "learned low": np.maximum(seen["least"], LOW)}.get(law)
    if s2 is not None:
        w.s2[:] = s2
    r = F.run(w, prior, "learned" if law.startswith("learned") else "told" if law in ("told", "told low", "flat", "plug") else law, floor)
    return dict(theta=(seen["lo"] + (seen["hi"] - seen["lo"]) * r.mean[:, 0] / BOX).tolist(), noise=r.noise.tolist(), now=r.now.sum(1).tolist(), before=r.before.sum(1).tolist(), closures=[[int(x) for x in c[:4]] for c in r.closures], changes=int(r.changes), seconds=r.seconds)


def job(emulator: str, k: int) -> str:
    import torch
    torch.set_num_threads(1)
    t0 = time.time()
    like, T, key, seen = facts(S4.make(S4.Unit("R4", k, k, k), True), emulator)
    runs = {}
    for p, q in ARMS[emulator]:
        runs[f"{p} {q}"] = arm(like, T, key, seen, p, q, np.array(runs["mix learned"]["noise"])[:, 1] if q == "plug" else None)
    write_json(path(emulator, k), dict(emulator=emulator, redraw=k, seen=seen, runs=runs))
    return f"{emulator} {k} {time.time() - t0:.0f} s"


def path(emulator: str, k: int) -> Path:
    return OUT / f"{emulator.replace(' ', '')}_{k}.json"


def rebuild() -> None:
    """`seen` of every record again, after the slope at the bound of the box was corrected.  No filter runs; whatever else is in `seen` has to be what it was."""
    for e, k in JOBS:
        rec = read_json(path(e, k))
        new = facts(S4.make(S4.Unit("R4", k, k, k), True), e)[3]
        bad = [q for q, x in rec["seen"].items() if q not in ("slope", "fit") and new[q] != x]
        lev = np.array(new["level"])
        moved = float(np.abs(np.array(new["slope"]) - np.array(rec["seen"]["slope"]))[lev != max(SR.LEVELS)].max())
        if bad or moved > 1e-9:
            sys.exit(f"{e} {k}: {bad} differ, slope inside the box moved by {moved}")
        write_json(path(e, k), dict(rec, seen=new))
        print(e, k, flush=True)


def check() -> None:
    like, T, key, seen = facts(S4.make(S4.Unit("R4", 4800, 4800, 4800), True), "A")
    old = read_json(ROOT / "figs/recall/s36/ours_PLANT_4800_A.json")["runs"]
    for p, q in (("mix", "rule"), ("mix", "learned"), ("reset", "learned")):
        d = float(np.abs(np.array(arm(like, T, key, seen, p, q)["theta"]) - np.array(old[f"{p} {q}"][0]["theta"])[:, 0]).max())
        print(f"{p} {q}: largest difference from v5.36's record {d:.2e} min", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--seen", action="store_true", help="only rebuild what the report needs of the streams; no filter")
    a = ap.parse_args()
    if a.seen:
        sys.exit(rebuild())
    if a.check:
        sys.exit(check())
    todo = [j for j in JOBS if not path(*j).exists()]
    print(f"{len(todo)} jobs", flush=True)
    with ProcessPoolExecutor(a.workers) as pool:
        for f in as_completed([pool.submit(job, *j) for j in todo]):
            print(f.result(), flush=True)
    print("ALLDONE", flush=True)
