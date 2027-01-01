"""python -m tools.recall_forecast.test_v547 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.47: scores, the forecasts of our filters and of BRPC, streams, readings, runner; with --folder the
CRPS of the report from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as N

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own

from . import arms as A
from . import filters as FF
from . import readings as X
from . import rival as B
from . import run_v547 as V
from . import scores as C
from . import streams as S

SEED = 50940
KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v547_checks")


def stream(cell: str, batches: int = 0):
    return S.cut(S.make(S.Unit(cell, SEED), False, KNOWN), batches)


def one_row(st):
    return replace(st, X=st.X[:, :1], Y=st.Y[:, :1])


def t_scores() -> None:
    g, y = np.random.default_rng(1), np.array([0.3, -2.0, 1.0, 4.0])
    mean, sd = np.array([0.0, 0.5, 1.0, 1.0]), np.array([1.0, 0.5, 2.0, 1.0])
    a = C.normal(mean, sd, y)
    same = lambda n: [(np.tile(mean, (n, 1)), np.tile(sd, (n, 1)), g.random(n)) for _ in range(2)]
    b = [C.mixture(same(1000), y, g) for _ in range(60)]
    off = {k: abs(np.mean([v[k] for v in b]) - a[k]) for k in ("crps", "log", "se", "width")}
    ok(f"a mixture of equal laws has the normal law's scores {({k: round(float(v), 4) for k, v in off.items()})}; a batch's CRPS scatters by {np.std([v['crps'] for v in b]) / a['crps']:.1%}", off["crps"] < 0.005 and off["log"] < 1e-9 and off["se"] < 1e-9 and off["width"] < 0.03)
    m, s, w = np.array([-1.0, 2.0]), np.array([0.3, 1.0]), np.array([0.25, 0.75])
    grid = np.linspace(-15, 15, 300001)
    cdf = sum(p * C.ndtr((grid - u) / v) for p, u, v in zip(w, m, s))
    exact = ((cdf - (grid >= 0.4)) ** 2).sum() * (grid[1] - grid[0])
    pdf = sum(p * np.exp(-0.5 * ((0.4 - u) / v) ** 2) / v / C.ROOT for p, u, v in zip(w, m, s))
    for n in (3, 1000):                                  # with three draws of each a bias of 1 / (2 N) would show
        part = np.concatenate([np.full(n, 0.25 / n), np.full(2 * n, 0.75 / (2 * n))]), np.repeat(m, (n, 2 * n))[:, None], np.repeat(s, (n, 2 * n))[:, None]
        r = [C.mixture([(part[1], part[2], part[0])] * 2, np.array([0.4]), g) for _ in range(60000 // n)]
        c = np.array([v["crps"] for v in r])
        ok(f"two different laws with unequal weights, {3 * n} components a set: CRPS {c.mean():.4f}, by integration {exact:.4f}, error {(c.mean() - exact) / c.std() * len(c) ** 0.5:+.1f} standard errors; log score", abs(c.mean() - exact) < 3.5 * c.std() / len(c) ** 0.5 and abs(r[0]["log"] + math.log(pdf)) < 1e-9)
    lo, hi = (grid[np.searchsorted(cdf, q)] for q in (0.05, 0.95))
    ok("... and its interval", abs(np.mean([v["width"] for v in r]) - (hi - lo)) < 0.03)
    p = C.places([(0, 8, 0), (8, 8, 1), (16, 3, 0)])
    ok("the places of the batches: entry 0 is batch 1", p["FIRST"].nonzero()[0].tolist() == [7, 15] and p["NEXT"].nonzero()[0].tolist() == [0, 1, 8, 9, 16, 17] and (p["FIRST"] ^ p["NEXT"] ^ p["LATE"]).all() and p["ALL"].all())
    a, b = np.array([1.5, 30.0, 300.0]).repeat(20000), np.array([0.06, 1.0, 2.0]).repeat(20000)
    v = FF.variance(a, b, 0.04, g).reshape(3, -1)
    grid = np.exp(np.linspace(math.log(0.04), math.log(400.0), 200001))
    want = []
    for k, q in ((1.5, 0.06), (30.0, 1.0), (300.0, 2.0)):
        l = -k * np.log(grid) - q / grid                 # the density times s^2: of log s^2
        l = np.exp(l - l.max())
        want.append([float((l * np.log(grid)).sum() / l.sum()), float(l[grid < np.median(v[len(want)])].sum() / l.sum())])
    ok(f"the variance's draws follow the cut law: mean of the logarithm {np.log(v).mean(1).round(3)} and {np.round([w[0] for w in want], 3)}", v.min() >= 0.04 and np.abs(np.log(v).mean(1) - [w[0] for w in want]).max() < 0.02 and np.abs(np.array([w[1] for w in want]) - 0.5).max() < 0.015)


def size_of(x) -> bytes:
    """The bytes of every array that a state holds."""
    if isinstance(x, np.ndarray):
        return x.tobytes()
    if isinstance(x, (list, tuple)):
        return b"".join(map(size_of, x))
    if isinstance(x, dict):
        return b"".join(map(size_of, x.values()))
    return b"".join(size_of(v) for v in vars(x).values()) if hasattr(x, "__dict__") and type(x).__module__.startswith("tools.") and not callable(x) else repr(x).encode() if isinstance(x, (int, float, bool)) else b""


def t_filters() -> None:
    """With one row in a batch the filter's own evidence for it IS the density that it forecast: the one check of everything that goes into a forecast."""
    for cell, batches in (("Dret", 60), ("Bc10", 60), ("Ac10", 40)):
        st = one_row(stream(cell, batches))
        f = A.family(cell)
        for arm in (A.POP, A.SW, A.MIX):
            own_lz, kept, changed = [], [], []

            class Look(FF.Forecaster):
                def pop(self, *a):
                    before = size_of(a)
                    super().pop(*a)
                    changed.append(before != size_of(a))

                def mix(self, *a):
                    before = size_of(a[:-1])
                    super().mix(*a)
                    changed.append(before != size_of(a[:-1]))
            grab = lambda run: lambda *a, **k: own_lz.append(run(*a, **k)) or own_lz[-1]
            mixed = own(FF.run, Forecaster=Look, own=lambda g, **k: grab(own(g, **k)) if g in (FF.POP, FF.Q.run) else own(g, **k))
            r = mixed(st, f, arm, 0)
            lz = own_lz[-1].lz
            gap = -np.array(r["log"]) - lz[1:]
            plain = (FF.pop.run(FF.Q.world(st, f, FF.Settings()._replace(start=FF.SIZE[f]["ordinary"].start), 0, exact=False), FF.GOES, FF.STICKS, FF.SIZE[f]["ordinary"], 0.04, **({} if arm == A.POP else dict(fit=FF.pop.nobody))) if arm != A.MIX
                     else FF.Q.run(FF.Q.world(st, f, FF.Settings(), 0), "mix", "learned", 0.04))
            ok(f"{cell} {arm}: the forecast's log density of a row is the filter's evidence: mean difference {gap.mean():+.3f} nats, median size {np.median(np.abs(gap)):.3f}, largest {np.abs(gap).max():.2f}", abs(gap.mean()) < 0.03 and np.median(np.abs(gap)) < 0.05)
            ok(f"... and the run is the finished filter's but for rounding, evidence {np.abs(lz - plain.lz).max():.0e}, theta {np.abs(np.array(r['theta']) - plain.mean).max():.0e}; the forecaster changes nothing that it is given", max(np.abs(lz - plain.lz).max(), np.abs(np.array(r["theta"]) - plain.mean).max()) < 1e-8 and not any(changed) and len(changed) == batches - 1)


def t_draws() -> None:
    """Are the log scores of our filters converged in the number of draws?  The same runs with eight times as many."""
    for cell in ("Dret", "Ac10"):
        st = stream(cell, 64)
        at = C.places(st.info["segments"])
        for arm in (A.POP, A.SW, A.MIX):
            a, b = FF.run(st, A.family(cell), arm, 0), own(FF.run, Forecaster=type("More", (FF.Forecaster,), {k: own(getattr(FF.Forecaster, k), KNOWN=8 * FF.KNOWN, NEW=8 * FF.NEW, CLOUD=8 * FF.CLOUD) for k in ("pop", "mix")}))(st, A.family(cell), arm, 0)
            d = {p: float((np.array(a["log"]) - np.array(b["log"]))[at[p]].mean()) for p in C.PLACES}
            e = {p: float(np.log(np.array(a["crps"])[at[p]].mean() / np.array(b["crps"])[at[p]].mean())) for p in C.PLACES}
            ok(f"{cell} {arm}: eight times as many draws change minus the log density by {({k: round(-v, 3) for k, v in d.items()})} nats, CRPS by {({k: f'{-v:+.2%}' for k, v in e.items()})}", abs(d["ALL"]) < 0.02 and abs(d["FIRST"]) < 0.1 and abs(e["ALL"]) < 0.01)


def t_rival() -> None:
    from tools.recall_queue import arms as A45
    n, st, seen = "B-BRPC-F 16384 h 0.05 noise 0.35", stream("Dret", 30), []
    a, b = A.paper(st, [3], [n])[n][0], A45.paper(st, [3], [n])[n][0]
    ok("the forecast leaves BRPC's estimates as they are, to the last bit", a["theta"] == b["theta"] and a["mass"] == b["mass"])
    def look(calib, st_, t, g, hazard):
        x = B.torch.tensor(st_.X[t])
        m, s, w = B.laws(calib, st_, t, calib.bocpd.experts)
        p, r = calib.predict_batch(x), B.ahead(calib, st_, t, g, hazard)
        m2, s2, w2 = B.laws(calib, st_, t, [B.fresh(calib, st_.X.shape[2])])
        mean = w @ m
        seen.append((np.abs(mean - p["mu"].numpy()).max(), (w @ (s ** 2 + (m - mean) ** 2) / p["var"].numpy()).min(), (w @ (s ** 2 + (m - mean) ** 2) / p["var"].numpy()).max(), r["mixture"]["log"] + C.logs(m, s, w, st_.Y[t]).mean(),
                     r["change"]["log"] + np.log((1 - (hazard or 0)) * np.exp(C.logs(m, s, w, st_.Y[t])) + (hazard or 0) * np.exp(C.logs(m2, s2, w2, st_.Y[t]))).mean(), np.exp([e.log_mass for e in calib.bocpd.experts]).sum(), len(w), max(abs(a.mean() - b.mean()) / math.sqrt(a.var() / len(a) + b.var() / len(b)) for a, b in zip(m2.T, st_.fam.ysim(st_.X[t], np.random.default_rng(t).uniform(0, 3, (20000, st_.fam.dth))).T)), r["mixture"]["crps"] - r["change"]["crps"]))
        return r
    c = own(B.run, ahead=look)(st, A.walk.BY_NAME[n], 3)
    plain, v = B.run(st, A.walk.BY_NAME[n], 3, watch=False), np.array(seen)
    ok(f"over ALL its particles ({int(v[:, 6].min())} to {int(v[:, 6].max())}) BRPC's forecast has the code's mean (gap {v[:, 0].max():.0e}) and its variance or a larger one ({v[:, 1].min():.3f} to {v[:, 2].max():.2f} times)", v[:, 0].max() < 1e-4 and v[:, 1].min() > 0.999 and len(v) == 29)
    ok(f"the log score of the mixture is that of all particles, that of `change` with the hazard times a new expert more {np.abs(v[:, 3]).max():.0e} {np.abs(v[:, 4]).max():.1e}", np.abs(v[:, 3]).max() < 1e-9 and np.abs(v[:, 4]).max() < 0.05)
    ok(f"the new expert's theta follows the prior (means of f within {v[:, 7].max():.1f} standard errors, the largest of 116), and looking at it changes no estimate of the code", v[:, 7].max() < 4.5 and c["theta"] == plain["theta"] and np.abs(v[:, 8]).max() > 0)
    seen.clear()
    n = "C-BRPC-F 16384 noise 0.5"
    r = own(B.run, ahead=look)(st, A.walk.BY_NAME[n], 3)
    ok("C-BRPC, one expert without a hazard: its variance is the code's, `change` is the mixture", max(abs(np.array(seen)[:, k] - 1).max() for k in (1, 2)) < 1e-4 and r["ahead"]["change"] == r["ahead"]["mixture"])

    def broken(calib, st_, t, g, hazard):
        if t == 9:
            raise B.rivals.Broken("made up")
        return B.ahead(calib, st_, t, g, hazard)
    r = own(B.run, ahead=broken, rivals=N(**dict(vars(B.rivals), numerical=lambda e: isinstance(e, B.rivals.Broken))))(st, A.walk.BY_NAME[n], 3)
    at = np.array(r["theta"][8]) / r["mass"][8]
    want = C.normal(st.fam.ysim(st.X[20], at[None])[0], np.full(4, 0.5), st.Y[20])["crps"]
    ok("after a breakdown it forecasts from its last estimate, for every batch left", bool(r["broke"]) and all(len(v) == 29 for k in B.KINDS for v in r["ahead"][k].values()) and abs(r["ahead"]["mixture"]["crps"][19] - want) < 1e-9)
    ok("the choice neither starts with nor can reach the noise rule, which looks at the batch", not any("rule" in c for c in A.START) and not any("rule" in (to or "") for c in A.walk.BY_NAME if "rule" not in c for *_, to in A.walk.neighbours(c)))


def t_streams() -> None:
    from tools.recall_pop import streams as S46
    from tools.recall_queue import streams as S45
    got = {c: stream(c) for c in S.CELLS}
    ok("the plans: 16 or 15 regimes of 8 batches of 4 rows; 12, 12, 0, 0, 12, 10, 10 returns", [st.Y.shape for st in got.values()] == [(128, 4)] * 5 + [(120, 4)] * 2 and [len(st.order) - len({*st.order.tolist()}) for st in got.values()] == [12, 12, 0, 0, 12, 10, 10])
    ok("other draws than v5.45's and v5.46's of the same seed", all(own(m.make.__wrapped__, TRIAL=(SEED,))(m.Unit(c, SEED), False, KNOWN).digest != got[c].digest for c, m in (("Dret", S45),)) and S.TAG not in (S45.TAG, S46.TAG))
    e = A.oracle(got["Dret"])
    ok(f"the oracle covers {np.mean(e['hit']):.2f} with its 90 % interval", 0.85 < np.mean(e["hit"]) < 0.97)
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Bc10", 50300))) and refused(lambda: S.make(S.Unit("Bc10", 50300), True)))
    real = S.units(True), S.choice(True)
    seeds = [{(S.CELLS[c].family, s) for c, s in v} for v in real]
    ok("20 test and 5 choice streams in 7 cells, all different, in the study's block", [len(v) for v in real] == [140, 35] and not seeds[0] & seeds[1] and all(50000 <= s <= 50399 for v in seeds for _, s in v))


def t_words() -> None:
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=20, below=0, sd=0.1)
    table = {(c, b): g(0.9, 0.05) for c in (*X.RET, *X.NEW) for b in ("SW", "BRPC")}
    mean = {(X.RET, "BRPC"): g(0.9, 0.05), (X.NEW, "SW"): g(1.0, 0.02), (X.NEW, "BRPC"): g(0.95, 0.03)}
    cases = (({}, {}, 3, False), ({}, {(X.RET, "BRPC"): g(0.98, 0.03)}, 0, True), ({}, {(X.NEW, "SW"): g(1.01, 0.03)}, 1, True), ({}, {(X.NEW, "BRPC"): g(1.0, 0.03)}, 2, False), ({("Eret", "BRPC"): g(1.1, 0.05)}, {}, 0, True), ({("Enew", "BRPC"): g(1.1, 0.05)}, {}, 2, False))
    ok("three claims in order, each by the mean and no cell all above 1.03; the kill rule asks for the first two", [(X.claims({**table, **d}, {**mean, **e})[0], X.kill({**table, **d}, {**mean, **e})[0]) for d, e, *_ in cases] == [v[2:] for v in cases])
    ok("nothing there: no claim, no kill rule", X.claims({}, {})[0] == 0 and X.kill({}, {})[0] is None)
    ok("harm names every place", "WORSE at 1 of 2 places: Dret LATE / BRPC 1.20" in X.harm({("Dret", "LATE", "BRPC"): g(1.2, 0.1), ("Dret", "ALL", "BRPC"): g(1.0, 0.1)}))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s47/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported"))
    ok("the key covers the filters, the queue, the walk and the runner that it borrows", {"tools/recall_pop/pop.py", "tools/recall_pop/streams.py", "tools/recall_queue/queue.c", "tools/recall_queue/walk.py", "tools/recall_noise/filters.py", "tools/recall_versus/rivals.py", "tools/recall_direct/run_v543.py"} <= {*V.USED})
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v547_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 50325\n")
    ok("the search finds a seed", len(own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()["used"]) == 1)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    read = lambda n: V.read_json(Path(folder) / f"{n}.json")
    m, rep, pick, logs = read("manifest"), read("report"), read("pick"), {}
    for c, s in m["plan"]["units"]:
        r, kind = read(f"test_{c}_{s}"), pick["cells"][c]["winner"].rsplit(", ", 1)[1]
        for a, runs in r["runs"].items():
            logs.setdefault((c, a), []).append(math.log(np.mean([(w["ahead"][kind] if a == A.RIVAL else w)["crps"] for w in runs])))
    bad = [(c, b) for c, _ in {*map(tuple, m["plan"]["units"])} for b in (A.SW, A.MIX, A.RIVAL) if abs(math.exp(np.mean(logs[c, A.POP]) - np.mean(logs[c, b])) - rep["comparisons"]["ALL"][f"{c} | {b}"]["ratio"]) > 1e-9]
    ok(f"every ratio on ALL again from the raw scores {bad[:3]}", not bad)
    if {"Dret", "Eret"} <= {c for c, _ in m["plan"]["units"]}:
        two = math.exp(np.mean([np.mean(logs[c, A.POP]) - np.mean(logs[c, A.RIVAL]) for c in X.RET]))
        ok("... and the mean of claim 1", abs(two - rep["means"]["ALL | Dret+Eret | BRPC"]["ratio"]) < 1e-9)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first three lines are the claims, the kill rule and the harm", "CLAIMS" in text[0] and "KILL" in text[2] and "HARM" in text[4])


TESTS = dict(scores=t_scores, filters=t_filters, draws=t_draws, rival=t_rival, streams=t_streams, words=t_words, runner=t_runner)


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
