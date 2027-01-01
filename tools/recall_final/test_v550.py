"""python -m tools.recall_final.test_v550 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.50: forecasts with the CRP's transitions, the bound of the specification, our arms against the finished
ones, the fixed orders, readings, runner; with --folder the scores of the report from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own

from . import arms as A
from . import readings as X
from . import run_v550 as V
from . import streams as S

SEED = 55940
KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v550_checks")


def stream(cell: str, batches: int = 0):
    return S.cut(S.make(S.Unit(cell, SEED), False, KNOWN), batches)


def plain(st, f: str, arm: str, rep: int = 0):
    z = A.SIZE[f]["ordinary"]
    return A.models.run(A.Q.world(st, f, A.Settings()._replace(start=z.start), rep, exact=False), arm, z, A.NOISE ** 2)


def t_filters() -> None:
    """With one row in a batch the filter's own evidence for it IS the density that it forecast."""
    for cell, batches in (("Dret", 60), ("Bc10", 60), ("Ac10", 40)):
        st = stream(cell, batches)
        st, f = replace(st, X=st.X[:, :1], Y=st.Y[:, :1]), A.family(cell)
        for arm in (A.MINE, A.SINGLE):
            a, b = A.one(st, f, arm, 0, True), plain(st, f, arm)
            gap = -np.array(a["ahead"]["log"]) - b.lz[1:]
            ok(f"{cell} {arm}: the forecast's log density of a row is the filter's evidence: mean difference {gap.mean():+.3f} nats, median size {np.median(np.abs(gap)):.3f}, largest {np.abs(gap).max():.2f}", abs(gap.mean()) < 0.03 and np.median(np.abs(gap)) < 0.05 and len(gap) == batches - 1)
            ok(f"... and the run is the finished filter's but for rounding, theta {np.abs(np.array(a['theta']) - b.mean).max():.0e}", max(np.abs(np.array(a["theta"]) - b.mean).max(), np.abs(np.array(a["change"]) - b.change).max()) < 1e-8 and abs(a["evidence"] - b.lz.sum()) < 1e-7)


def t_same() -> None:
    """POP with its forecasts is v5.47's run; without them every arm is v5.48's; the clock is taken off."""
    st = stream("Dret", 40)
    a, b = A.one(st, "B", A.POP, 1, True), A.F47.run(st, "B", "POP", 1)
    ok("POP forecasts as in v5.47, to the last bit", all(a["ahead"][k] == b[k] for k in A.scores.KEYS) and a["theta"] == b["theta"] and a["expected"] == b["change"] and 0 < a["seconds"] < b["seconds"] * 1.5)
    from tools.recall_rivals import arms as A48
    st = stream("Bu10", 40)
    same = lambda a, b: all(a[k] == b[k] for k in a if k != "seconds")
    ok("the other runs are v5.48's, to the last bit", all(same(A.one(st, "B", x, 1), A48.one(st, "B", x, 1)) for x in (A.MINE, A.POP, A.GUARD, A.SINGLE)))
    z = A.SIZE["B"]["ordinary"]
    r, w = A.one(st, "B", A.NEITHER, 1), A.pop.run(A.Q.world(st, "B", A.Settings()._replace(start=z.start), 1, exact=False), "popular", "shared", z, A.NOISE ** 2)
    ok("`popular + T` is POP's finished loop with v5.42's setting `popular`, to the last bit, and no other arm", r["theta"] == w.mean.tolist() and r["evidence"] == float(w.lz.sum()) and all(r["theta"] != A.one(st, "B", x, 1)["theta"] for x in (A.MINE, A.POP)))
    st = stream("Dnew", 30)
    a, b = A.one(st, "B", A.SW, 0, True), A.F47.run(st, "B", "SW", 0)
    ok("SW forecasts as in v5.47, to the last bit", all(a["ahead"][k] == b[k] for k in A.scores.KEYS) and a["theta"] == b["theta"])
    ok("the chance of a change before a batch is the finished hazard's: between 0 and 1, and a jump to the same label is in it", all(0.0 < v < 1.0 for v in A.one(stream("Dret", 20), "B", A.MINE, 0, True)["expected"]))
    got = {c: A.arms(c) for c in S.CELLS}
    ok("the arms of the cells", all(v[:2] == (A.MINE, A.POP) for v in got.values()) and got["Ac10"][2:] == (A.SINGLE, A.RIVAL) and got["Dc0"][2:] == (A.SINGLE,) and got["Bh0"][2:] == (A.GUARD,) and got["Enear"][2:] == (A.RIVAL,) and got["Dr30"][2:] == got["As30"][2:] == (A.NEITHER,) and got["Dnew"][2:] == (A.SW, A.RIVAL) and [A.times(c) for c in ("Ac0", "Bc10", "Au0", "Dr30", "Enear")] == [2, 2, 1, 1, 1] and {*A.chosen()} == {*A.FORECAST})


def t_bound() -> None:
    """The specification's bound, on streams: log m with T >= log m without - log E[labels].  For exact filters it is a theorem; the particles add noise."""
    for c in ("Bu10", "Bc0", "Dc10"):
        st = stream(c, 80)
        a, b = plain(st, A.family(c), A.MINE), plain(st, A.family(c), A.GUARD)
        d = np.cumsum(a.lz) - np.cumsum(b.lz) + np.log(b.labels)
        ok(f"{c}: evidence with T, without it and the bound after 80 batches: {a.lz.sum():.1f}, {b.lz.sum():.1f}, {b.lz.sum() - math.log(b.labels[-1]):.1f}; the least distance to the bound over the batches {d.min():+.2f} nats", d.min() > -1.0)


def t_streams() -> None:
    got = {c: stream(c) for c in S.CELLS}
    ok("15, 30 or 16 regimes of 8 batches of 4 rows", all(st.Y.shape == ((240 if c.endswith("30") else 128 if c in S.QUEUE else 120), 4) for c, st in got.items()))
    ok("the returns", {c[1:]: len(st.order) - len({*st.order.tolist()}) for c, st in got.items()} == dict(c0=0, c10=10, u0=0, u10=10, h0=0, r30=25, s30=25, ret=12, new=0, near=12))
    rounds = {f: got[f + "s30"].order.reshape(6, 5).tolist() for f in "ABD"}
    ok(f"the fixed order repeats; the other has the same first round, then shuffled ones, no product twice in a row, another in every family {rounds['A'][1:3]}", all(got[f + "r30"].order.tolist() == [0, 1, 2, 3, 4] * 6 for f in "ABD") and len({str(v) for v in rounds.values()}) == 3
       and all(v[0] == [0, 1, 2, 3, 4] and all(sorted(x) == v[0] for x in v) and len({*map(tuple, v)}) > 3 and (np.diff(got[f + "s30"].order) != 0).all() for f, v in rounds.items()))
    many = [S.sequence(S.ROUND["s30"], np.random.default_rng(k)) for k in range(4000)]
    after = np.array([[b for a, b in zip(v[4:], v[5:]) if a == 0].count(k) for v in many for k in range(1, 5)]).reshape(-1, 4).sum(0)
    ok(f"what follows a product is open: the next after the first one in 4000 orders {after.tolist()}", after.min() > 0.9 * after.max())
    for f in "ABD":
        a, b, c = (got[f + k] for k in ("s30", "r30", "c0"))
        firsts = lambda st, n: np.array([st.theta[st.order.tolist().index(k) * 8] for k in range(n)])
        ok(f"{f}: the cells of a seed share products and inputs, and the responses wherever the same product stands", np.array_equal(firsts(a, 5), firsts(c, 5)) and np.array_equal(firsts(b, 5), firsts(c, 5)) and np.array_equal(a.X, b.X) and (f == "D" or np.array_equal(b.X[:120], c.X)) and [np.array_equal(a.Y[i * 8:i * 8 + 8], b.Y[i * 8:i * 8 + 8]) for i in range(30)] == (a.order == b.order).tolist())
        ok("... a product that returns has the theta it had", all(np.array_equal(st.theta[i * 8 + j], st.theta[st.order.tolist().index(o) * 8]) for st in (a, b) for i, o in enumerate(st.order.tolist()) for j in (0, 7)))
    from tools.recall_pop import streams as S46
    from tools.recall_rivals import streams as S48
    mine = own(S48.make.__wrapped__, TAG=S.TAG, TRIAL=(SEED,))(S48.Unit("Bc10", SEED), False, KNOWN)
    ok("with this study's tag v5.48's builder makes the same stream; with its own another", mine.digest == got["Bc10"].digest != own(S48.make.__wrapped__, TRIAL=(SEED,))(S48.Unit("Bc10", SEED), False, KNOWN).digest)
    ok("the same stream with and without the folder", S.make(S.Unit("Bs30", SEED)).digest == got["Bs30"].digest and S46.REGIMES == 15 and [*S46.CELLS][0] == "Ac0")
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Bc10", 55100))) and refused(lambda: S.make(S.Unit("Bc10", 55100), True)))
    real = S.units(True)
    ok("16 test streams in 25 cells, all different, in the study's block; the two kinds of D have other seeds", len(real) == len({*real}) == 400 and all(55000 <= s <= 55399 for _, s in real) and not {s for c, s in real if S.CELLS[c].family == "D"} & {s for c, s in real if S.CELLS[c].family == "Q"})


def t_words() -> None:
    """Made-up intervals alone."""
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=20, below=0, sd=0.1)
    mean = {(s, b, c): g({X.TIME: 0.55, X.CRPS: 0.9 if b == A.RIVAL else 1.0}.get(s, 0.9 if b == A.SINGLE and c == X.OLD else 1.0), 0.02) for s, b, c in X.PAIRS}
    table = {(s, b, c): v for (s, b, cells), v in mean.items() for c in cells}
    group = lambda k, b=A.POP: (X.GROUPS[k][0], b, X.GROUPS[k][1])

    def read(means=(), cells=()):
        m, t = {**mean, **dict(means)}, {**table, **dict(cells)}
        return *X.claims(t, m), *X.kill(t, m)
    held, said, free, rule = read()
    ok("all hold: the method may change, SW's transitions stay as an ablation", all(held) and len(held) == 5 and free is True and "may take the published transitions" in rule and "ablation" in rule and "Within" not in rule and "carried" not in rule)
    k = "fixed order"
    held, said, free, rule = read({group(k): g(1.1, 0.04)})
    ok("one group lost and shown: POP stays, and SW's transitions are better there", held == [False, True, True, True, True] and free is False and f"YES, in: {k}.  DECISION: the method stays POP" in rule and f"SW's transitions are better there: {k}." in rule and "only not excluded" not in rule and "memory" not in rule)
    ok("... the passages are named only if the order's reading shows them", "memory of passages is shown to matter in the fixed order" in X.kill(table, {**mean, group(k): g(1.1, 0.04)}, True)[1] and "memory" not in X.kill(table, {**mean, group(k): g(1.1, 0.04)}, False)[1] and "memory" not in X.kill(table, {**mean, group("spread"): g(1.1, 0.04)}, True)[1])
    *_, free, rule = read({group(k): g(1.01, 0.04)})
    ok("one group not excluded and not shown: POP stays, and no use of SW's transitions is claimed", free is False and "better there" not in rule and f"Not shown worse, only not excluded: {k}." in rule)
    held, said, free, rule = read((), {(X.THETA, A.POP, "Ar30"): g(1.08, 0.03)})
    ok("a mean that holds over a cell wholly above 1.03: the claim falls", held[0] is False and free is False and "Ar30" in said and "Shown worse in a single cell, while the mean of its group is within the limit: Ar30 1.080" in rule and "only not excluded" not in rule)
    *_, free, rule = read({group(k): g(1.015, 0.01)})
    ok("a loss shown but within 3 %: the method may change, and the loss is named", free is True and "Within the 3 % POP is better in: " + k in rule)
    held, _, free, rule = read({(X.TIME, A.POP, X.OLD): g(0.98, 0.03)})
    ok("no time won in one group: no reason to change", held == [True, False, True, True, True] and free is False and "no reason to change" in rule)
    held, _, free, rule = read({(X.CRPS, A.RIVAL, X.FRESH): g(0.99, 0.02)}, {(X.THETA, A.GUARD, "Bh0"): g(1.04, 0.02)})
    ok("claims 3 and 4 fail: they do not decide, and are not carried over from POP", held == [True, True, False, False, True] and free is True and "Not carried over to CRP + T: claim 3, 4" in rule)
    ok("... nor does reuse by less than an estimated 5 %", read({(X.THETA, A.SINGLE, X.OLD): g(0.96, 0.02)})[0][4] is False and read({(X.THETA, A.SINGLE, X.NEW): g(1.02, 0.02)})[0][4] is False)
    ok("v5.47's safeguard against SW is part of claim 4", read({(X.CRPS, A.SW, X.FRESH): g(1.02, 0.02)})[0] == [True, True, True, False, True])
    r = np.random.default_rng(2)
    lr = {p: {c: {str(s): (0.2 if c in X.FIXED and p != X.CONTRASTS[1] else 0.0) + 0.03 * r.standard_normal() for s in range(16)} for c in (*X.FIXED, *X.SHUFFLED)} for p in X.CONTRASTS}
    o = X.order(lr)
    want = np.mean([np.mean([lr[X.CONTRASTS[0]][a][str(s)] - lr[X.CONTRASTS[0]][b][str(s)] for s in range(16)]) for a, b in zip(X.FIXED, X.SHUFFLED)])
    a, b, words = X.depends(o)
    ok("the order's reading is the paired difference, families with equal weight; each part needs its own", abs(math.log(o[X.CONTRASTS[0]]["between"]["ratio"]) - want) < 1e-12 and a is True and b is False and "  SHOWN: the value of remembering passages" in words and "NOT SHOWN: the value of leaving the present label out" in words)
    ok("a cell is missing: no reading", X.depends(X.order({}))[0] is None)
    ok("nothing there: nothing is shown, no reading", X.claims({}, {})[0] == [False] * 5 and X.kill({}, {})[0] is None and "NO READING" in X.weak({}))
    ok("the line of Enear gives the word, whatever it is", "WORSE" in X.weak({(X.CRPS, A.RIVAL, X.NEAR): g(1.09, 0.02)}) and "BETTER" in X.weak({(X.CRPS, A.RIVAL, X.NEAR): g(0.9, 0.02)}))
    ok("harm names every place but the time", "WORSE at 1 of 2 places: Bc0 theta / POP 1.20" in X.harm({(X.THETA, A.POP, "Bc0"): g(1.2, 0.1), (X.CRPS, A.POP, "Enew"): g(1.0, 0.1), (X.TIME, A.POP, "Bc0"): g(1.2, 0.1)}))
    ok("10 groups cover every cell, and every mean that a claim asks for is read", {c for _, v in X.GROUPS.values() for c in v} == {*S.CELLS} and all((n.score, n.rival, n.cells) in X.PAIRS for _, needs in X.CLAIMS for n in needs) and all(c in A.FORECAST for s, v in X.GROUPS.values() if s == X.CRPS for c in v))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s50/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") in (V.V48.__name__, V.V48.V43.__name__) and hasattr(f, "__code__") and k != "imported"))
    b = V.basis({}, True)
    ok("the key covers the filters, the forecasts, BRPC, the queue, the runners it borrows, and v5.47's choice", {"tools/recall_rivals/models.py", "tools/recall_rivals/run_v548.py", "tools/recall_forecast/filters.py", "tools/recall_forecast/rival.py", "tools/recall_pop/pop.py", "tools/recall_queue/queue.c", "tools/recall_queue/streams.py", "tools/recall_direct/run_v543.py", "tools/recall_final/streams.py", "tools/recall_final/arms.py"} <= {*b["code"]}
       and [*b["records"]] == [A.CHOSEN] and b["study"] == "v5.50" and len(b["plan"]["units"]) == 400)
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v550_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 55225\n")
    ok("the search finds a seed", len(own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()["used"]) == 1)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    read = lambda n: V.read_json(Path(folder) / f"{n}.json")
    m, rep, bad, logs = read("manifest"), read("report"), [], {}
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        for a, runs in r["runs"].items():
            put = [("seconds", float(np.mean([w["seconds"] for w in runs])))]
            if a != A.RIVAL:
                put.append(("theta", math.sqrt(np.mean([((np.array(w["theta"]) - np.array(r["truth"])) ** 2).mean() for w in runs]))))
            if c in A.FORECAST:
                put.append(("crps", float(np.mean([w["ahead"][r["config"][1]]["crps"] if a == A.RIVAL else w["ahead"]["crps"] for w in runs]))))
            for k, v in put:
                bad += [(c, s, a, k)] * (abs(v - rep["cells"][c]["scores"][k][a][str(s)]) > 1e-9)
                logs.setdefault((k, a), {}).setdefault(c, []).append(math.log(v))
    ok(f"every RMSE, CRPS and time again from the raw records {bad[:3]}", not bad)
    here = [(s, b, g) for s, b, g in X.PAIRS if {*g} <= {*logs[s, A.MINE]} and len(logs[s, A.MINE][g[0]]) > 1]
    by = lambda s, a, g: np.mean([np.mean([np.mean(logs[s, a][c]) for c in g if c[0] == f]) for f in {c[0] for c in g}])
    ok(f"... and the means of {len(here)} comparisons, families with equal weight", all(abs(math.exp(by(s, A.MINE, g) - by(s, b, g)) - rep["means"][f"{s} | {b} | {'+'.join(g)}"]["ratio"]) < 1e-9 for s, b, g in here))
    if {*X.FIXED, *X.SHUFFLED} <= {*logs["theta", A.NEITHER]}:
        d = lambda c: np.subtract(logs["theta", A.NEITHER][c], logs["theta", A.POP][c])
        ok("... and the order's reading", abs(math.exp(np.mean([np.mean(d(a) - d(b)) for a, b in zip(X.FIXED, X.SHUFFLED)])) - rep["order"][f"{A.NEITHER} | {A.POP}"]["between"]["ratio"]) < 1e-9)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first lines are the claims, the kill rule, the order, the close products and the harm", all(k in text[2 * i] for i, k in enumerate(("CLAIMS", "KILL", "ORDER", "CLOSE", "HARM"))))


TESTS = dict(filters=t_filters, same=t_same, bound=t_bound, streams=t_streams, words=t_words, runner=t_runner)


def main() -> None:
    import torch
    torch.set_num_threads(1)
    ap = argparse.ArgumentParser()
    os.environ[S.CHECKS] = "1"
    ap.add_argument("--folder")
    ap.add_argument("names", nargs="*", help=" ".join(TESTS))
    a = ap.parse_args()
    for k, f in TESTS.items():
        if k in a.names or not a.names and not a.folder:
            f()
    if a.folder:
        t_folder(a.folder)
    print(f"{len(failed)} failed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
