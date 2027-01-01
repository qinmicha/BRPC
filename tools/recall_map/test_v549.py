"""python -m tools.recall_map.test_v549 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.49: the law of the products, the simulator's error, the arms against v5.48's, streams, readings, runner; with
--folder every error from the raw records.  The filter itself is v5.48's and v5.46's, whose tests compare it with exact enumerations, also with a fixed share."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own

from . import arms as A
from . import readings as X
from . import run_v549 as V
from . import streams as S

SEED = 52940
KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v549_checks")


def stream(cell: str, batches: int = 0):
    return S.cut(S.make(S.Unit(cell, SEED), False, KNOWN), batches)


def t_law() -> None:
    r, n = np.random.default_rng(3), 40000
    for rho in S.RHO:
        x = np.array([S.products(rho, r.standard_normal(1), r.standard_normal((2, 1)))[:, 0] for _ in range(n)])
        gap = np.abs(np.sort(x[:, 1]) / 3.0 - (np.arange(n) + 0.5) / n).max()
        want = 6.0 / math.pi * math.asin(rho / 2.0)
        ok(f"rho {rho:g}: one product is uniform on [0, 3] (largest gap of the distribution {gap:.4f}); two correlate by {np.corrcoef(x.T)[0, 1]:.3f}, by the formula {want:.3f}", gap < 1.63 / math.sqrt(n) * 1.2 and abs(np.corrcoef(x.T)[0, 1] - want) < 0.02)


def t_error() -> None:
    """theta is the best fit everywhere, because delta is orthogonal to every function of one input."""
    r = np.random.default_rng(4)
    for d in (3, 5):
        t = S.Truth(d, (1, d))
        q, w = np.polynomial.legendre.leggauss(12)
        q, w = (q + 1) / 2, w / 2
        phi = math.sqrt(2) * np.cos(np.pi * q[:, None] * np.arange(1, S.WAVES + 1))
        ok(f"{d}: the cosines have mean 0 and are orthonormal, so a product of two inputs' has mean 0 given either input", np.abs(w @ phi).max() < 1e-10 and np.abs((phi * w[:, None]).T @ phi - np.eye(S.WAVES)).max() < 1e-10)
        X_, th = r.random((400000, S.INPUTS)), r.uniform(0, 3, d)
        delta = t.features(X_) @ t.coefficients(th)
        gaps = [float(delta @ (t.fam.ysim(X_, th)[0] - t.fam.ysim(X_, v)[0]) / math.sqrt((delta @ delta) * ((t.fam.ysim(X_, th)[0] - t.fam.ysim(X_, v)[0]) ** 2).sum())) for v in r.uniform(0, 3, (20, d))]
        ok(f"{d}: delta's mean square is {(delta ** 2).mean():.4f}, by the coefficients {t.error(th):.4f}; its correlation with f(theta) - f(v) is at most {np.abs(gaps).max():.4f} over 20 other v", abs((delta ** 2).mean() / t.error(th) - 1) < 0.02 and np.abs(gaps).max() < 4.5 / math.sqrt(len(X_)))
        size = np.mean([S.Truth(d, (2, d, i)).error(v) for i, v in enumerate(r.uniform(0, 3, (200, d)))])
        ok(f"{d}: over many streams the mean square is {size:.3f}", abs(size - 0.1) < 0.01)


def t_arms() -> None:
    from tools.recall_fast import filters as Q
    from tools.recall_pop import pop
    from tools.recall_rivals import models as M
    z = pop.Size(64, 512, 1024, 2048)
    for c in ("5r97", "Dr50"):
        st, f = stream(c, 40), A.family(c)
        mine = {a: A.one(st, f, a, 0, z) for a in (*A.ARMS, *A.CONTROLS)}
        for a in (A.PLAIN, A.LEARNED, "change-point", "change-point + T"):
            r = M.run(Q.world(st, f, A.Settings()._replace(start=z.start), 0, exact=False), a, z, 0.04)
            ok(f"{c}: `{a}` is v5.48's arm but for rounding", max(np.abs(r.mean - mine[a]["theta"]).max(), np.abs(r.labels - mine[a]["labels"]).max()) < 1e-9)
        ok("... `half` keeps its share at 1/2, `+ T` learns it, `CRP` has no birth from T", np.ptp(mine[A.HALF]["share"]) < 1e-9 and np.ptp(mine[A.LEARNED]["share"]) > 0.01 and max(mine[A.PLAIN]["born"]) == 0 < max(mine[A.HALF]["born"]) and len({str(r["theta"]) for r in mine.values()}) == 7)
        for a in ("told", "told + T"):
            ok(f"... `{a}` changes at the true changes alone and has one label a product", np.allclose(mine[a]["change"][1:], [float(t % 8 == 0) for t in range(1, 40)]) and np.allclose(mine[a]["labels"], [1 + t // 8 for t in range(40)]) and mine[a]["best"] == [t // 8 for t in range(40)])
        ok("... and `told + T` has births from T, `told` none", max(mine["told + T"]["born"]) > 0 == max(mine["told"]["born"]))


def t_streams() -> None:
    got = {c: stream(c) for c in S.CELLS}
    ok("12 cells of 15 new products, 8 batches of 4 rows, 3, 5 and 3 parameters", len(got) == 12 and all(st.Y.shape == (120, 4) and len({v.tobytes() for v in st.theta}) == 15 for st in got.values()) and [got[f"{f}r0"].theta.shape[1] for f in S.DIMENSION] == [3, 5, 3])
    ok("the four rho of a seed share their inputs, the families do not", all(np.array_equal(got[f"{f}r0"].X, got[f"{f}r97"].X) for f in S.DIMENSION) and not np.array_equal(got["3r0"].X, got["5r0"].X))
    from scipy.special import ndtri
    a, b = (ndtri(got[f"5r{k}"].theta[::8] / 3.0) for k in (0, 97))
    ok("... and the products' own numbers: what rho adds is one number a coordinate", np.ptp(b - math.sqrt(0.03) * a, axis=0).max() < 1e-6)
    sd = {c: np.std(st.info["physical"][::8], axis=0, ddof=1).mean() for c, st in got.items()}
    ok("the products lie closer together as rho grows", all(sd[f"{f}r0"] > sd[f"{f}r50"] > sd[f"{f}r85"] > sd[f"{f}r97"] for f in S.DIMENSION))
    e = np.array([got["3r0"].Y[t] - got["3r0"].fam.ysim(got["3r0"].X[t], got["3r0"].theta[t][None])[0] for t in range(120)])
    ok(f"the rows scatter about f at theta by the variance that is told, {(e ** 2).mean():.3f} and {got['3r0'].info['told'].mean():.3f}", abs((e ** 2).mean() / got["3r0"].info["told"].mean() - 1) < 0.35)
    ok("the same stream with and without the folder; a cut keeps the first batches", S.make.__wrapped__(S.Unit("5r50", SEED)).digest == got["5r50"].digest and np.array_equal(stream("5r50", 20).Y, got["5r50"].Y[:20]))
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("3r0", 52030))) and refused(lambda: S.make(S.Unit("3r0", 52030), True)))
    real = S.units(True)
    ok(f"{S.STREAMS} test streams in 12 cells, all different, in the study's block", len(real) == len({*real}) == 12 * S.STREAMS and all(52030 <= s <= 52099 or 52210 <= s <= 52299 for _, s in real))


def t_words() -> None:
    """Made-up numbers alone."""
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=24, below=0, sd=0.1)
    m = {X.ALIKE: g(0.85, 0.05), 0.5: g(1.0, 0.1), 0.85: g(0.9, 0.1), X.APART: g(1.0, 0.02), "between": g(0.85, 0.05)}
    table = {c: m[v.rho] for c, v in S.CELLS.items()}
    read = lambda d={}, e={}: X.claims({**table, **e}, {**m, **d})[0]
    ok("three claims, each for itself: the first by 0.95, the second by 1.03, the third by 1", [read(), read({X.ALIKE: g(0.93, 0.03)}), read({X.APART: g(1.01, 0.03)}), read({"between": g(0.97, 0.04)})] == [[True] * 3, [False, True, True], [True, False, True], [True, True, False]])
    ok("one cell wholly above 1.03 takes its claim, a cell of a middle rho none", [read({}, {"5r0": g(1.1, 0.05)}), read({}, {"Dr97": g(1.1, 0.05)}), read({}, {"Dr50": g(1.1, 0.05)})] == [[True, False, True], [False, True, True], [True] * 3])
    k = X.kill(table, {**m, X.APART: g(1.01, 0.03)})
    ok("the kill rule withdraws that claim alone, and calls nothing absent", "K1, claim 1 not shown: no" in k and "K2, claim 2 not shown: YES" in k and "does not claim non-inferiority, even on the mean" in k and "K3, claim 3 not shown: no" in k and "not shown to be absent" in k)
    ok("a cell missing: no reading", X.claims({}, {})[0] == [None] * 3 and "NO READING" in X.kill({}, {}))
    c = lambda a, b: {(0.85, 0.97): dict(mean=a), (0.85, 0.5): dict(mean=b)}
    low, open_ = g(0.9, 0.05), g(0.96, 0.05)
    ok("largest in between only if both intervals lie below 1", [X.shape(m, c(*v))[0] for v in ((low, low), (low, open_), (open_, low))] == [True, False, False] and "The gain is largest in between" in X.shape(m, c(low, low))[1])
    n = {**m, X.ALIKE: g(0.9, 0.05), 0.85: g(0.8, 0.05)}
    ok("... otherwise where the largest estimate was, and that no more is shown", "NOT SHOWN: the largest estimated gain among four similarities was at rho 0.85" in X.shape(n, c(open_, low))[1] and "among four similarities was at rho 0.97" in X.shape({**n, X.ALIKE: g(0.7, 0.05)}, c(open_, low))[1] and "No optimum is located and no cause is shown" in X.shape(n, c(low, low))[1])
    r = np.random.default_rng(1)
    logs = {c: {str(s): (-0.2 if v.rho == X.ALIKE else 0.0) + 0.5 * r.standard_normal() for s in range(6)} for c, v in S.CELLS.items()}
    want = np.mean([np.mean([logs[f"{f}r97"][s] - logs[f"{f}r0"][s] for s in logs["3r0"]]) for f in S.DIMENSION])
    ok("the third claim's ratio is paired by stream, families with equal weight", abs(math.log(X.means(logs)["between"]["ratio"]) - want) < 1e-12 and abs(math.log(X.contrasts(logs)[0.85, 0.5]["mean"]["ratio"]) - np.mean([np.mean([logs[f"{f}r85"][s] - logs[f"{f}r50"][s] for s in logs["3r0"]]) for f in S.DIMENSION])) < 1e-12 and abs(math.log(X.means(logs)[0.97]["ratio"]) - np.mean([np.mean([*logs[f"{f}r97"].values()]) for f in S.DIMENSION])) < 1e-12)
    from . import report as P
    e = P.errors([dict(theta=[[float(i)] for i in range(15) for _ in range(2)])], [[0.0]] * 30, [(2 * i, 2, i) for i in range(15)])
    ok("the parts of a stream are the regimes with 1-3, 4-7 and 8-14 before them", all(abs(e[k] - math.sqrt(np.mean(np.arange(a, b + 1.0) ** 2))) < 1e-12 for k, a, b in (("ALL", 0, 14), ("1-3", 1, 3), ("4-7", 4, 7), ("8-14", 8, 14))))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s49/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") in (V.V48.__name__, V.V48.V43.__name__) and hasattr(f, "__code__") and k != "imported"))
    ok("the key covers the filters, the queue and the runners that it borrows", {"tools/recall_rivals/models.py", "tools/recall_rivals/run_v548.py", "tools/recall_pop/pop.py", "tools/recall_switch/switch.py", "tools/recall_queue/queue.c", "tools/recall_several/streams.py", "tools/recall_direct/run_v543.py"} <= {*V.USED} and "tools/recall_map/streams.py" in V.RUNS)
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v549_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 52225\n")
    ok("the search finds a seed", len(own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()["used"]) == 1)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    read = lambda n: V.read_json(Path(folder) / f"{n}.json")
    m, rep, bad, logs = read("manifest"), read("report"), [], {}
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        for a, runs in r["runs"].items():
            e = math.sqrt(np.mean([((np.array(v["theta"]) - np.array(r["truth"])) ** 2).mean() for v in runs]))
            bad += [(c, s, a)] * (abs(e - rep["cells"][c]["errors"]["ALL"][a][str(s)]) > 1e-9)
            logs.setdefault((c, a), []).append(math.log(e))
    ok(f"every error on ALL again from the raw estimates {bad[:3]}", not bad)
    told = [(c, a) for c, s in m["plan"]["units"] for a in rep["cells"][c]["missed"] if abs(np.mean(rep["cells"][c]["missed"][a]) - np.mean([1 - np.mean([w["change"][t] for t, *_ in r["segments"][1:]]) for q, v in m["plan"]["units"] if q == c for r in [read(f"test_{c}_{v}")] for w in r["runs"][a]])) > 1e-9]
    ok(f"... and the mean chance of no change at the true changes {told[:3]}", not told)
    lr = {c: np.subtract(logs[c, A.LEARNED], logs[c, A.PLAIN]) for c, _ in logs}
    if {*S.CELLS} <= {*lr}:
        got = rep["means"][f"ALL | {A.LEARNED} | {A.PLAIN}"]
        ok("... the means over the families and the ratio between the extremes", all(abs(math.exp(np.mean([lr[c].mean() for c in X.at(r)])) - got[str(r)]["ratio"]) < 1e-9 for r in S.RHO) and abs(math.exp(np.mean([(lr[a] - lr[b]).mean() for a, b in zip(X.at(X.ALIKE), X.at(X.APART))])) - got["between"]["ratio"]) < 1e-9)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first four lines are the claims, the kill rules, the shape and the harm", all(k in text[2 * i] for i, k in enumerate(("CLAIMS", "KILL", "SHAPE", "HARM"))))


TESTS = dict(law=t_law, error=t_error, arms=t_arms, streams=t_streams, words=t_words, runner=t_runner)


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
