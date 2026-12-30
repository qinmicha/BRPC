"""Tables beside the gate, from the records alone (no filter runs): the guard's smoke test, P1 at 20 rows, PV, the error by the batch's place in its regime, and how false "the others stay" is in cell X.
Usage: python pc_more.py"""
import glob
import json
import math

import numpy as np

B = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow"


def rmse(rec, arm, sel=None):
    se = (np.array(rec["runs"][arm]["mean"]) - np.array(rec["theta"])) ** 2
    return math.sqrt(se.mean() if sel is None else se[sel].mean())


def gm(x):
    x = np.log(np.array(x, float))
    return math.exp(x.mean())


def load(folder, cell, seeds):
    return [json.load(open(f"{B}/{folder}/{cell}_{s}.json")) for s in seeds if glob.glob(f"{B}/{folder}/{cell}_{s}.json")]


print("GUARD (smoke test, 3 streams a cell): ratio to mix learned on ALL, per stream and geometric mean; recorded changes mix / pc / pcg; batches held back")
for cell, seeds in (("P1", range(43070, 43073)), ("R", range(43080, 43083))):
    recs = load("pc_out_guard", cell, seeds)
    a, b = [rmse(r, "pc") / rmse(r, "mix") for r in recs], [rmse(r, "pcg") / rmse(r, "mix") for r in recs]
    ch = np.array([[r["runs"][x]["changes"] for x in ("mix", "pc", "pcg")] for r in recs], float)
    print(f"   {cell}: pc {np.round(a, 3).tolist()} -> {gm(a):.3f};  pcg {np.round(b, 3).tolist()} -> {gm(b):.3f};  changes {ch.mean(0).round(1).tolist()} (14 true);  held {[r['runs']['pcg']['held'] for r in recs]}")

for name, folder, cell, seeds in (("P1 at 20 rows (exploratory)", "pc_out_rows20", "P1", range(43060, 43064)), ("PV at 4 rows (exploratory)", "pc_out", "PV", range(43050, 43053))):
    recs = load(folder, cell, seeds)
    if not recs:
        continue
    T = len(recs[0]["theta"])
    pos, later = np.arange(T) % 10, np.arange(T) >= 10
    out = {}
    for key, sel in (("ALL", None), ("FIRST", later & (pos < 2)), ("LATE", later & (pos >= 2))):
        out[key] = [rmse(r, "pc", sel) / rmse(r, "mix", sel) for r in recs]
    ch = np.array([[r["runs"][x]["changes"] for x in ("mix", "pc")] for r in recs], float)
    kinds = np.mean([r["runs"]["pc"]["kinds"] for r in recs], 0)
    print(f"\n{name}: {len(recs)} streams; mix ALL {np.mean([rmse(r, 'mix') for r in recs]):.3f}, pc ALL {np.mean([rmse(r, 'pc') for r in recs]):.3f}; changes mix {ch[:, 0].tolist()}, pc {ch[:, 1].tolist()} (14 true); "
          f"kinds full / single / pair {np.round(kinds, 1).tolist()}")
    for key, v in out.items():
        print(f"   {key:6s} pc / mix per stream {np.round(v, 3).tolist()} -> geometric mean {gm(v):.3f}")

print("\nError by the batch's place in its regime (regimes 2-15, 6 streams, root mean square over streams and regimes), 4 rows")
for cell, seeds in (("P1", range(43000, 43006)), ("F", range(43020, 43026)), ("R", range(43030, 43036))):
    recs = load("pc_out", cell, seeds)
    T = len(recs[0]["theta"])
    pos, later = np.arange(T) % 10, np.arange(T) >= 10
    for arm in ("mix", "pc"):
        print(f"   {cell} {arm:3s} " + " ".join(f"{math.sqrt(np.mean([((np.array(r['runs'][arm]['mean']) - np.array(r['theta'])) ** 2)[later & (pos == j)].mean() for r in recs])):.3f}" for j in range(10)))

print("\nCell X: how far the score's target (the projected theta) of a coordinate whose physical value did NOT move shifts at a change")
sh, mv = [], []
for r in load("pc_out", "X", range(43040, 43046)):
    phi, tg = np.array(r["phi"]), np.array(r["target"])
    moved = np.abs(np.diff(phi, axis=0)) > 1e-9
    d = np.diff(tg, axis=0)
    sh.append(d[~moved]), mv.append(np.abs(d[moved]))
sh, mv = np.concatenate(sh), np.concatenate(mv)
print(f"   unmoved coordinates: root mean square shift {math.sqrt((sh ** 2).mean()):.3f}, median |shift| {np.median(np.abs(sh)):.3f}, 90 % {np.quantile(np.abs(sh), 0.9):.3f}, share above 0.15: {np.mean(np.abs(sh) > 0.15):.2f}; "
      f"the moved coordinate moves by {mv.mean():.2f} on average")
