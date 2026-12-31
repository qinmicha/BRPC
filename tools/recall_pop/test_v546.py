"""python -m tools.recall_pop.test_v546 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.46: POP against an exact answer, streams, BRPC-pool, readings, runner; with --folder every error from the raw records."""
from __future__ import annotations

import argparse
import itertools
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.special import gammainc, gammaln, logsumexp

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own
from tools.recall_switch.test_v542 import FLOOR, Fresh, Line

from . import arms as A
from . import pop as P
from . import readings as X
from . import rival as B
from . import run_v546 as V
from . import streams as S

SEED = 49940


# ------------------------------------------------------------------------------------------------------------ POP against the exact answer
def normal(centre: float, sd: float):
    """Log density of a normal law cut to [0, 3]."""
    phi = lambda v: 0.5 * math.erf((v - centre) / sd / math.sqrt(2.0))
    c = math.log((phi(3.0) - phi(0.0)) * sd * math.sqrt(2.0 * math.pi))
    return lambda x: -0.5 * ((x[:, 0] - centre) / sd) ** 2 - c


def answer(w: Line, goes: str, laws: dict, share: float = None) -> dict:
    """Every history of labels AND origins of `Line`, one parameter on a grid, stickiness `shared`.  laws {batch: log density}: births there can be T-born.  Written apart from the filter: dictionaries, sets, the
    definition of the model.  share: the chance of a T-born label if it is not learned."""
    grid = (np.arange(6000) + 0.5)[:, None] * 3.0 / 6000
    sse = np.array([w.sse(t, t, grid, np.ones(w.T)) for t in range(w.T)])
    lp = lambda a, b: gammaln(a) + np.log(gammainc(a, b / FLOOR)) - a * np.log(b)
    kept = {}

    def cluster(of, origin):
        if (of, origin) not in kept:
            n, S = w.rows * len(of), sse[list(of)].sum(0)
            l = lp(1 + n / 2, 0.04 + S / 2) - lp(1.0, 0.04) - n / 2 * math.log(2 * math.pi) + (laws[of[0]](grid) if origin else -math.log(3.0)) + math.log(3.0 / 6000)
            kept[of, origin] = float(logsumexp(l)), float(np.exp(l - logsumexp(l)) @ grid[:, 0])
        return kept[of, origin]

    pairs = [(a, g) for a in (0.5, 2.0, 8.0, 32.0) for g in (0.5, 2.0, 8.0, 32.0, 128.0)] if goes == "hdp" else [None]
    out, last = dict(lz=[], mean=[], new=[], born=[], labels=[]), 0.0
    states = {(p, (0,), (0,), ((0, 1),)): 1.0 / len(pairs) for p in pairs}        # (pair, labels, origin of every label, tables) -> prior
    for t in range(w.T):
        if t:
            more = {}
            for (p, z, o, tab), v in states.items():
                j, K_, tables = z[-1], max(z) + 1, dict(tab)
                h = (1 + sum(a != b for a, b in zip(z, z[1:]))) / (20 + t - 1)
                go = lambda *k, q: more.__setitem__(k, more.get(k, 0.0) + v * q)
                go(p, (*z, j), o, tab, q=1 - h)
                others = [k for k in range(K_) if k != j]
                counted = [o[k] for k in range(1, K_) if z.index(k) in laws]
                pop = 0.0 if t not in laws else (1 + sum(counted)) / (2 + len(counted)) if share is None else share
                if p is None:
                    new, table = 1.0 if not others else 0.5, tab
                    for k in others:
                        go(p, (*z, k), o, tab, q=h * (1 - new) / len(others))
                else:
                    a, g = p
                    n = {k: sum(x == j and y == k for x, y in zip(z, z[1:])) for k in others}
                    whole, tt = sum(n.values()) + a, sum(tables[k] for k in others) + g
                    up = lambda k: tuple(sorted({**tables, k: tables.get(k, 0) + 1}.items()))
                    for k in others:
                        go(p, (*z, k), o, tab, q=h * n[k] / whole)
                        go(p, (*z, k), o, up(k), q=h * a / whole * tables[k] / tt)
                    new, table = a / whole * g / tt, up(K_)
                go(p, (*z, K_), (*o, 0), table, q=h * new * (1 - pop))
                go(p, (*z, K_), (*o, 1), table, q=h * new * pop)
            states = more
        got = np.zeros(5)
        for (p, z, o, *_), v in states.items():
            if v:
                sets = [tuple(i for i, x in enumerate(z) if x == k) for k in range(max(z) + 1)]
                l = v * math.exp(sum(cluster(s, q)[0] for s, q in zip(sets, o)))
                first = len(sets[z[-1]]) == 1
                got += l * np.array([1.0, cluster(sets[z[-1]], o[z[-1]])[1], first, first and o[z[-1]], len(sets)])
        for k, v in zip(("lz", "mean", "new", "born", "labels"), (math.log(got[0]) - last, *got[1:] / got[0])):
            out[k].append(float(v))
        last = math.log(got[0])
    return out


def given(laws: dict):
    """A `fit` that gives the laws set beforehand; it is asked once a batch, from batch 1 on."""
    count = itertools.count(1)
    return lambda labels: laws.get(next(count))


def t_exact() -> None:
    size = P.Size(4000, 12000, 60000, 60000)
    cases = (("hdp", (0, 1, 2, 0, 3), (1.0, 1.2, 0.9, 1.1), 103, {k: normal(1.05, 0.2) for k in range(1, 5)}, 0.5), ("hdp", (0, 0, 1, 0, 1, 2), (0.4, 2.2, 2.0), 100, {k: normal(2.1, 0.25) for k in range(1, 6)}), ("half", (0, 1, 2, 0, 3), (1.0, 1.2, 0.9, 1.1), 101, {2: normal(1.6, 0.6), 3: normal(1.05, 0.1), 4: normal(1.9, 0.2)}),
             ("hdp", (0, 1, 1, 2, 2), (0.3, 2.6, 2.4), 102, {k: normal(0.6, 0.1) for k in range(1, 5)}))
    for goes, order, levels, seed, laws, *share in cases:
        w = Line(order, levels, seed)
        want, plain, r = answer(w, goes, laws, *share), answer(w, goes, {}), P.run(w, goes, "shared", size, FLOOR, Fresh, given(laws), *share)
        gap = [round(float(np.abs(np.array(want[a]) - np.array(b)).max()), 4) for a, b in (("lz", r.lz), ("mean", r.mean[:, 0]), ("new", r.new), ("born", r.born), ("labels", r.labels))]
        ok(f"{goes} {order}{' share fixed at 1/2' if share else ''}: evidence, theta, P(new), P(new and T-born), labels of every batch are the enumeration's over labels and origins {gap}; P(T-born) up to {max(want['born']):.2f}", gap[0] < 0.03 and gap[1] < 0.02 and max(gap[2:4]) < 0.01 and gap[4] < 0.03)
        if share:
            continue
        low = np.cumsum(want["lz"]) - np.cumsum(plain["lz"]) + np.log(1.0 + np.array(plain["labels"]))
        ok(f"... and log m_POP >= log m_SW - log(1 + E[labels]) after every batch, exactly; the gain over SW ends at {np.sum(want['lz']) - np.sum(plain['lz']):+.2f} nats", (low >= -1e-9).all())


def t_same() -> None:
    from tools.recall_direct import streams as S43
    from tools.recall_fast import filters as Q, screened
    from tools.recall_several.filters import Settings
    from tools.recall_switch import switch as W
    folder, z = Path(os.environ.get("TMPDIR", "/tmp")) / "v546_checks", W.Size(64, 512, 1024, 2048)
    for c in ("A10", "B0"):
        st = S43.cut(screened.make(S43, S43.Unit(c, 46900), folder), 45)
        new = lambda: Q.world(st, c[0], Settings()._replace(start=z.start), 0, exact=False)
        a, b, p = Q.switching(new(), "hdp", "shared", z, 0.04), P.run(new(), "hdp", "shared", z, 0.04, fit=P.nobody), P.run(new(), "hdp", "shared", z, 0.04)
        ok(f"{c}: without a population POP is SW to the last bit", all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("mean", "lz", "change", "new", "labels", "kept", "places")) and a.best == b.best)
        ok("... with one it is not, and SW until a label owns two batches", not np.array_equal(a.mean, p.mean) and np.array_equal(a.mean[:2], p.mean[:2]) and p.born.max() > 0)



def stream(cell: str, batches: int = 0):
    return V.stream(S.Unit(cell, SEED), KNOWN, dict(batches=batches), False)


KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v546_checks")


def t_streams() -> None:
    got = {c: stream(c) for c in ("Bc0", "Bc10", "Bu10", "Bh0", "Dc10", "Du0")}
    returns = lambda st: sum(o in st.order[:i] for i, o in enumerate(st.order))
    ok("15 regimes of 8 batches of 4 rows, 0 or 10 returns, never the same product twice running", all(st.Y.shape == (120, 4) and len(st.order) == 15 and (np.diff(st.order) != 0).all() for st in got.values()) and [returns(st) for st in got.values()] == [0, 10, 10, 0, 10, 0])
    ok("the cells of a seed share inputs, order and noise", np.array_equal(got["Bc0"].X, got["Bh0"].X) and np.array_equal(got["Bc10"].order, got["Bu10"].order) and np.array_equal(got["Dc10"].X, got["Du0"].X))
    ok("a product is the same at every return, and the thetas are apart", all(np.ptp(st.theta[np.repeat(st.order, 8) == o], 0).max() == 0 for st in got.values() for o in {*st.order.tolist()}) and all(np.abs(a - b).max() >= 0.15 for a, b in itertools.combinations(np.unique(got["Bc0"].theta, axis=0), 2)))
    e = np.array([got["Bc0"].Y[t] - got["Bc0"].fam.ysim(got["Bc0"].X[t], got["Bc0"].theta[t][None])[0] for t in range(120)])
    ok(f"the rows scatter about f at theta by the variance that is told, {(e ** 2).mean():.3f} and {got['Bc0'].info['told'].mean():.3f}", abs((e ** 2).mean() / got["Bc0"].info["told"].mean() - 1) < 0.35)
    r, d = np.random.default_rng(1), dict(centres=0, thetas=0, refused=0)
    yes = lambda th: True
    c = np.array([S.places("c", 5, 15, r, yes, d)[0] for _ in range(300)])
    h = [S.places("h", 5, 15, r, yes, d)[0] for _ in range(300)]
    u = np.array([S.places("u", 5, 15, r, yes, d)[0] for _ in range(100)])
    two = np.median([np.sqrt(((v[:, None] - v[None]) ** 2).mean(2)).max() for v in h])
    ok(f"clustered: sd {c.std(1, ddof=1).mean():.3f} in every stream (0.15 but for the thetas refused), the two groups about one box sd apart ({two:.2f}), uniform on the inside", abs(c.std(1, ddof=1).mean() - 0.15) < 0.02 and 0.85 < two < 1.25 and abs(u.mean() - 1.5) < 0.05 and abs(u.std() - 2.6 / 12 ** 0.5) < 0.03)
    st = stream("Bm0")
    group, at = st.info["groups"][st.order], st.theta[::8]
    apart = np.sqrt(((at[group == 0].mean(0) - at[group == 1].mean(0)) ** 2).mean())
    ok(f"m0: the first 8 regimes come from one group, the last 7 from the other, {apart:.2f} apart", group.tolist() == [0] * 8 + [1] * 7 and 0.7 < apart < 1.05)
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Bc0", 49100))) and refused(lambda: S.make(S.Unit("Bc0", 49100), True)))
    real = S.units(True), S.choice(True)
    seeds = [{(S.CELLS[c].family, s) for c, s in v} for v in real]
    ok("20 test streams in 14 cells, 12 in m0, and 5 choice streams in 6, all different, in the study's block", [len(v) for v in real] == [304, 30] and not seeds[0] & seeds[1] and all(49000 <= s <= 49399 for v in seeds for _, s in v))


def t_rival() -> None:
    from tools.recall_prior.laws import Broad
    from tools.recall_queue import arms as A45
    n, st = "B-BRPC-F 16384 h 0.05 noise 0.35", stream("Dc10", 30)
    a, b, c = A.paper(st, [3], [n])[n][0], A45.paper(st, [3], [n])[n][0], A.paper(st, [3], [n], True)[n][0]
    ok("BRPC is v5.45's, to the last bit", a["theta"] == b["theta"] and a["outside"] == b["outside"])
    ok("BRPC-pool is BRPC until an estimate of two batches is there, then not", a["theta"][:2] == c["theta"][:2] and a["theta"] != c["theta"] and c["stretches"] >= 1)
    from types import SimpleNamespace as N
    import torch
    cloud = lambda x, w, m: N(log_mass=math.log(m), pf=N(particles=N(theta=torch.tensor(x), logw=torch.log(torch.tensor(w)))))
    calib = lambda *e: N(bocpd=N(experts=e))
    r = np.random.default_rng(4)
    x, w = [r.uniform(0, 3, (k, 2)) for k in (5, 9)], [r.random(k) for k in (5, 9)]
    v, z = np.concatenate([0.2 * w[0] / w[0].sum(), 0.6 * w[1] / w[1].sum()]) / 0.8, np.concatenate(x)
    ok("BRPC-pool's covariance: none for two equal point masses, that of the whole weighted cloud else", np.allclose(B.spread(calib(cloud([[2.0]], [1.0], 0.5), cloud([[2.0]], [1.0], 0.5))), 0.0) and np.allclose(B.spread(calib(cloud(x[0], w[0], 0.2), cloud(x[1], w[1], 0.6))), np.cov(z.T, aweights=v, bias=True)))
    law = Broad([P.Label(np.array([1.0, 2.0, 2.8]) + 0.1 * k, 0.01 * np.eye(3)) for k in range(4)])
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(1)
        x = B.drawn(law, 40000).numpy()
    g = np.random.default_rng(2).uniform(0, 3, (400000, 3))
    w = law.density(g)
    w /= w.sum()
    ok(f"its draws follow the law: mean {x.mean(0).round(2)} and {(w @ g).round(2)}", np.abs(x.mean(0) - w @ g).max() < 0.02 and np.abs(x.std(0) - np.sqrt(w @ (g - w @ g) ** 2)).max() < 0.02 and x.min() >= 0 and x.max() <= 3)
    z, l = B.Stretches(), [P.Label(np.full(3, float(k)), np.eye(3)) for k in range(6)]
    for k, r in enumerate((False, False, True, True, False, False)):
        z.after(l[k], r)
    ok("a stretch counts from two batches on, by its last estimate", [int(v.mean[0]) for v in z.labels()] == [1, 5])


def t_words() -> None:
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=20, below=0, sd=0.1)
    good = {**{(c, b): g(0.85, 0.05) for c in X.NEW for b in ("SW", "mix learned")}, **{(c, "SW"): g(1.0, 0.02) for c in (*X.UNIFORM, *X.OLD, *X.HARD)}, **{(c, "mix learned"): g(0.9, 0.05) for c in X.OLD}}
    mean = {(1, "SW"): g(1.0, 0.02), (2, "SW"): g(0.95, 0.03), (2, "mix learned"): g(0.9, 0.05), (3, "mix learned"): g(0.98, 0.04), (4, "SW"): g(0.9, 0.05)}
    ok("five claims in order; all hold", X.claims(good, mean)[0] == 5 and X.claims(good, mean)[1].startswith("ALL 5") and X.kill(good, mean)[:2] == (False, False))
    cases = (({("Dc0", "SW"): g(0.94, 0.01)}, {}, 0, False, False), ({("Ac0", "SW"): g(0.92, 0.09), ("Bc0", "SW"): g(0.95, 0.02)}, {}, 0, True, False), ({("Du10", "SW"): g(1.06, 0.04)}, {}, 5, False, False), ({("Du10", "SW"): g(1.06, 0.02)}, {}, 1, False, True),
             ({}, {(1, "SW"): g(1.02, 0.02)}, 1, False, True), ({}, {(2, "SW"): g(1.0, 0.03)}, 2, False, False), ({}, {(2, "mix learned"): g(0.99, 0.02)}, 2, False, False), ({("Ac10", "mix learned"): g(1.1, 0.02)}, {}, 2, False, False), ({}, {(3, "mix learned"): g(1.0, 0.04)}, 3, False, False),
             ({("Bh0", "SW"): g(1.03, 0.03)}, {}, 4, False, False), ({("Bh0", "SW"): g(1.08, 0.02)}, {}, 4, False, True), ({}, {(4, "SW"): g(1.03, 0.03)}, 5, False, True))
    ok("... claims 1 and 5 by cell, 2 to 4 by the mean and no cell all above 1.03; K2 needs A and B, K3 a mean or a cell all above its limit", [(X.claims({**good, **d}, {**mean, **e})[0], *X.kill({**good, **d}, {**mean, **e})[:2]) for d, e, *_ in cases] == [tuple(v[2:]) for v in cases])
    ok("... a cell that is missing holds no claim and gives no kill rule", X.claims({}, {})[0] == 0 and X.kill({}, {})[:2] == (None, None))
    r = np.random.default_rng(3)
    logs = {c: {str(k): v for k, v in enumerate(r.normal(0.1, 0.05, 20))} for c in ("Ac0", "Bc0", "Dc0")}
    p, one = X.pooled(logs, ("Ac0",)), X.ratio(np.exp([*logs["Ac0"].values()]), np.ones(20))
    ok("the mean over one cell is that cell's ratio and interval", np.allclose([p[k] for k in ("ratio", "low", "high")], [one[k] for k in ("ratio", "low", "high")]))
    two = X.pooled({**logs, "Ac10": logs["Ac0"]}, ("Ac0", "Ac10", "Bc0"))
    ok("a family counts once however many cells it has, and a stream's cells are not independent", np.allclose([two[k] for k in ("ratio", "low", "high")], [X.pooled(logs, ("Ac0", "Bc0"))[k] for k in ("ratio", "low", "high")]) and math.isnan(X.pooled(logs, ("Ac0", "Au0"))["high"]))
    hit = np.mean([v["low"] <= 1.0 <= v["high"] for _ in range(4000) for v in [X.pooled({c: dict(enumerate(r.normal(0, sd, 20))) for c, sd in (("Ac0", 0.2), ("Bc0", 0.05), ("Dc0", 0.1))}, ("Ac0", "Bc0", "Dc0"))]])
    ok(f"its interval covers the truth in {hit:.3f} of 4000 draws", abs(hit - 0.95) < 0.015)
    ok("harm names every place", "SW and `mix learned` NO HARM IS SHOWN" in X.harm({**good, ("Au0", "BRPC"): g(1.2, 0.1)}) and "BRPC and BRPC-pool POP IS WORSE at 1 of 1 places: Au0 / BRPC 1.20" in X.harm({**good, ("Au0", "BRPC"): g(1.2, 0.1)}))
    r = dict(best=[0] * 8 + [1] * 8 + [0] * 8 + [1] * 5 + [2] * 3 + [3] * 8, labels=[4.0])
    m = A.merged(r, [(0, 8, 0), (8, 8, 1), (16, 8, 0), (24, 8, 2), (32, 8, 3)])
    ok("a new product under an old label is merged, a return under its own is found", m["merged"] == 1 / 3 and m["found"] == 1.0)


def k1_tests(empty: Path) -> None:
    from tools.recall_emulator.run_v519 import write_json
    e = empty.parent / "v546_k1"
    (e / "figs/recall/s45").mkdir(parents=True, exist_ok=True)
    one = lambda low, word: dict(ordinary=dict(ratio=low + 0.05, low=low, high=low + 0.1), word=word)

    def seen(a, b, dev=False):
        write_json(e / V.K1[0], dict(study="v5.45", development=dev))
        write_json(e / V.K1[1], dict(comparisons={"Dnew | ALL | SW pop": a, "Enew | ALL | SW pop": b}))
        return e
    yes, no = one(1.05, "WORSE"), one(0.98, "UNDECIDED")
    ok("K1: the study needs `SW pop` better in both cells of v5.45's study; one of two, neither, a development report or none refuse it", len(V.k1(seen(yes, yes))["files"]) == 2 and all(refused(lambda v=v: V.k1(seen(*v))) for v in ((yes, no), (no, yes), (no, no), (yes, yes, True))) and refused(lambda: V.k1(empty)))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s46/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported") and "test_Dh0_49200" not in V.jobs("test", V.launch({}, True)))
    ok("the key covers this package, the queue's and v5.43's", {"tools/recall_queue/queue.c", "tools/recall_queue/simulator.py", "tools/recall_queue/walk.py", "tools/recall_direct/arms.py", "tools/recall_direct/run_v543.py", "tools/recall_switch/switch.py"} <= {*V.USED})
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v546_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text('seeds="b9e5fc5606507c49025b61baa89096589d3a61df"\n')
    (d / "b.py").write_text("seed = 49025\n")
    r = own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()
    k1_tests(d)
    ok("the search finds a seed and takes no digest for one", [v[:4] for v in r["used"]] == ["b.py"])
    ok("the arms by cell", [len(A.arms(c)) for c in ("Ac0", "Ac10", "Au0", "Au10", "Ah0", "Am0")] == [6, 5, 6, 4, 6, 3])
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    m, read = V.read_json(Path(folder) / "manifest.json"), lambda n: V.read_json(Path(folder) / f"{n}.json")
    rep, pick, bad = read("report"), read("pick"), []
    cut = lambda run, kind: np.clip(np.array(run["theta"], float) / (np.array(run["mass"], float)[:, None] if "normalised" in kind else 1.0), *((0, 3) if "clipped" in kind else (-np.inf, np.inf)))
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        for a, runs in r["runs"].items():
            kind = pick["cells"][c]["winner"].rsplit(", ", 1)[1] if a.startswith("BRPC") else ""
            e = math.sqrt(np.mean([((cut(v, kind) - np.array(r["truth"])) ** 2).mean() for v in runs]))
            bad += [(c, s, a)] * (abs(e - rep["cells"][c]["errors"]["ALL"][a][str(s)]) > 1e-9)
    ok(f"every error on ALL again from the raw estimates {bad[:3]}", not bad)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first three lines are the claims, the kill rules and the harm", "CLAIMS" in text[0] and "KILL" in text[2] and "HARM" in text[4])


TESTS = dict(exact=t_exact, same=t_same, streams=t_streams, rival=t_rival, words=t_words, runner=t_runner)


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
