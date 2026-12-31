"""python -m tools.recall_variance.test_v544 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.44: the error's size, the variance's laws, the mixture over the grid, BRPC's second choice, the
readings; with --folder also a launch: streams built again, both choices and every error from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused

from . import arms as A
from . import readings as X
from . import report as P
from . import run_v544 as V
from . import streams as S
from . import walk as W

SEED, KEEP = 47910, {}


def stream(cell: str):
    """With a stand-in for the slow question whether a theta is identified: it says no to every fourth theta, and to one more at four times the error."""
    if cell not in KEEP:
        real, S.identified = S.identified, lambda family, truth, th: int(1e6 * th[0]) % 4 > 0 and (np.mean(truth.delta(truth.X, th) ** 2) < 0.2 or int(1e6 * th[1]) % 4 > 0)
        S.world.cache_clear()
        try:
            KEEP[cell] = S.make(S.Unit(cell, SEED))
        finally:
            S.identified = real
    return KEEP[cell]


def t_streams() -> None:
    for f in "AB":
        a, b, none = (stream(c) for c in (f"{f}10", f"{f}10x4", f"{f}0x4"))
        da, db = (np.array([st.info["clean"][t] - st.fam.ysim(st.X[t], st.theta[t][None])[0] for t in range(150)]) for st in (a, b))
        ok(f"{f}: the same thetas, inputs and noise, the error exactly doubled", np.array_equal(a.theta, b.theta) and np.array_equal(a.X, b.X) and np.allclose(a.Y - a.info["clean"], b.Y - b.info["clean"]) and np.allclose(db, 2 * da, atol=1e-9) and np.abs(da).max() > 0.1)
        ok("... so what a regime leaves over is the noise + four times the error's variance", np.allclose(b.info["told"] - 0.04, 4 * (a.info["told"] - 0.04)))
        T, th = b.info["truth"], b.theta[0]
        J = np.stack([(T.fam.ysim(T.X, (th + h)[None])[0] - T.fam.ysim(T.X, (th - h)[None])[0]) / 2e-5 for h in 1e-5 * np.eye(5)], 1)
        r = T(T.X, th) - T.fam.ysim(T.X, th)[0]
        ok("... and theta is a stationary point of the fit at four times too", np.abs(J.T @ r).max() / len(r) < 1e-6)
        ok("... every level passed at both sizes", all(int(1e6 * v[0]) % 4 and (np.mean(T.delta(T.X, v) ** 2) < 0.2 or int(1e6 * v[1]) % 4) for v in b.theta[::10]))
        ok("10 and 0 returns", [15 - len({o for *_, o in st.info["segments"]}) for st in (a, none)] == [10, 0])
    for f in "AB":
        u, one, four = (stream(c) for c in (f"{f}10u", f"{f}10", f"{f}10x4"))
        by, level = {}, [o for *_, o in u.info["segments"]]
        for o, v in zip(level, u.info["sizes"]):
            by.setdefault(o, set()).add(v)
        big = np.repeat(np.array(u.info["sizes"]) == 4.0, 10)
        ok(f"{f}10u: every level keeps its size, 2 or 3 of 5 have the larger one", all(len(v) == 1 for v in by.values()) and len(by) == 5 and sum(v == {4.0} for v in by.values()) in (2, 3) and np.array_equal(u.theta, one.theta) and np.array_equal(u.X, one.X))
        ok("... and its responses and variances are those of the two other cells", all(np.array_equal(getattr(u, k)[on], getattr(st, k)[on]) and np.array_equal(u.info["told"][on], st.info["told"][on]) for k in ("Y",) for on, st in ((big, four), (~big, one))))
    draws = [S.sizes(S.CELLS["A10u"], s, [0, 1, 2, 3, 4]) for s in S.TRIAL]
    ok("... drawn by seed: 2 and 3 both occur, every level is large about half the time", {sum(v == 4.0 for v in d.values()) for d in draws} == {2, 3} and all(0.3 < np.mean([d[o] == 4.0 for d in draws]) < 0.7 for o in range(5)))
    for f in "AB":
        st = stream(f"{f}10x4")
        T, th = st.info["truth"], st.theta[0]
        z, h = T(T.X, th), 1e-3 * np.eye(5)
        loss = lambda v: 0.5 * float(((z - T.fam.ysim(T.X, v[None])[0]) ** 2).mean())
        want = np.array([[(loss(th + a + b) - loss(th + a - b) - loss(th - a + b) + loss(th - a - b)) / 4e-6 for b in h] for a in h])
        ok(f"{f}: the curvature is that of the misfit, second derivatives and all", np.allclose(S.curvature(T, th), want, atol=2e-3 * np.abs(want).max()))
    kept = dict(curvature=S.curvature)
    truth, th = S.process("B", SEED, 1.0), np.full(5, 1.5)
    away = SimpleTruth(truth)
    good = S.minimum(truth, th)
    try:
        S.curvature = lambda *a: np.eye(5)
        ok("a theta to which the descents do not come back is no minimum", good and S.minimum(truth, th) and not S.minimum(away, th))
        S.curvature = lambda *a: np.diag([1.0, 1.0, 1.0, 1.0, -1e-6])
        ok("... nor one with a negative eigenvalue", not S.minimum(truth, th))
    finally:
        S.curvature = kept["curvature"]
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("A10", 47000))) and refused(lambda: S.world("B", 47100, True)))
    real = S.units(True), S.choice(True)
    seeds = [{(S.CELLS[c].family, s) for c, s in v} for v in real]
    ok("20 test and 5 choice streams in each of 8 cells, all different, in the study's block", [len(v) for v in real] == [160, 40] and not seeds[0] & seeds[1] and all(47000 <= s <= 47399 for v in seeds for _, s in v) and len(S.CELLS) == 8)


class SimpleTruth:
    """A process whose fit is elsewhere: another theta's."""

    def __init__(self, truth):
        self.X, self.search, self.truth = truth.X, truth.search, truth

    def __call__(self, X, th):
        return self.truth(X, th + 0.05)


def t_laws() -> None:
    st = S.cut(stream("B10x4"), 12)
    r = np.random.default_rng(3)
    seen = []

    class Watch(A.Point):
        def passed(self, a, b):
            out = super().passed(a, b)
            seen.append((out[0].min(), out[0].max(), out[1].min(), out[1].max()))
            return out
    real, A.Point = A.Point, Watch
    try:
        run = A.held(st, "B", 0.08)
    finally:
        A.Point = real
    ok("a held variance: every new label starts from the same point", len(seen) == 11 and all(np.allclose(v, (A.SURE, A.SURE, A.SURE * 0.08, A.SURE * 0.08)) for v in seen))
    few = A.W.run
    base = A.Q.switching(A.world(st, "B"), A.GOES, A.STICKS, A.SIZE["B"]["ordinary"], 0.04)
    same = A.learned(st, "B")
    ok("the cap of 150 changes no number, but for rounding, of a run that needs fewer than 48 labels", np.allclose(base.mean, same["theta"], rtol=0, atol=1e-9) and np.allclose(base.lz, same["lz"], rtol=0, atol=1e-7) and np.allclose(base.labels, same["labels"], rtol=0, atol=1e-9) and same["labels"][-1] > 1.0)
    h = A.Histories(150)
    ok("... and there is room for one a batch", h.n.shape == (1, 150, 150) and h.m.shape == (1, 150) and A.W.MOST == 48 and A.W.Histories(3).m.shape == (1, 48) and A.W.run is few)
    z = lambda a, b: A.W.gammaln(a) - a * np.log(b)
    S0 = r.uniform(1.0, 200.0, 50)
    for n in (4, 600):
        got = z(A.SURE + n / 2, A.SURE * 0.08 + S0 / 2) - z(A.SURE, A.SURE * 0.08) - n / 2 * math.log(2 * math.pi)
        want = -S0 / 0.16 - n / 2 * math.log(2 * math.pi * 0.08)
        ok(f"... and {n} rows have the normal density with it", np.abs(got - want).max() < 0.1)
    ok("SW noise is the grid's first value, 0.04, and the grid ends at 22.6 times it", abs(A.GRID[0] - 0.04) < 1e-15 and abs(A.GRID[-1] - 0.04 * 2 ** 4.5) < 1e-12 and np.allclose(np.diff(np.log(A.GRID)), 0.5 * math.log(2)))
    g = np.linspace(math.log(0.04), math.log(0.04) + 4.5 * math.log(2), 10)
    p = np.exp(g) ** -2 * np.exp(-0.04 / np.exp(g)) * np.exp(g)
    ok("its prior is the law of SW's first label", np.allclose(np.exp(A.prior()), p / p.sum()))
    T = 6
    runs = [dict(theta=r.random((T, 5)).tolist(), change=r.random(T).tolist(), labels=(1 + r.random(T)).tolist(), best=[k] * T, lz=(-5 * r.random(T)).tolist(), seconds=1.0) for k in range(10)]
    m, w = A.mixed(runs), p / p.sum()
    good = []
    for t in range(T):
        like = np.array([math.exp(q["lz"][t]) for q in runs])
        z1, w = float(w @ like), w * like / (w @ like)
        good += [abs(z1 - math.exp(m["lz"][t])) < 1e-12, np.allclose(m["theta"][t], sum(a * np.array(q["theta"][t]) for a, q in zip(w, runs))), abs(m["change"][t] - sum(a * q["change"][t] for a, q in zip(w, runs))) < 1e-12, abs(m["variance"][t] - w @ np.array(A.GRID)) < 1e-12]
    ok("SW one is Bayes' rule over the grid, batch by batch, with nothing from later batches", all(good) and m["best"] == [int(w.argmax())] * T and m["seconds"] == 10.0)
    ok("a run's evidence is a number for every batch", len(run["lz"]) == 12 and np.isfinite(run["lz"]).all())


def t_walk() -> None:
    far = lambda s, h: lambda c: 1 + (3 if not isinstance(c.noise, float) else abs(math.log(c.noise / s))) + abs(math.log((c.hazard or 9) / h)) + abs(math.log(c.scale / 0.16))
    for cell, s in (("A10", 0.5), ("A10x4", 0.5)):
        error = far(s, 0.1)
        t, n = {c: {"clipped": {1: error(W.BY_NAME[c])}} for c in W.start(cell)}, []
        for k in range(1, W.ROUNDS + 1):
            new = W.due(cell, t, k)
            n.append(len(new))
            t.update({c: {"clipped": {1: error(W.BY_NAME[c])}} for c in new})
        h = W.picked("held", t)["winner"]
        ok(f"{cell}: under sigma = noise hazard and motion are chosen again {n}", "noise 0.2" in h and "h 0.10" in h and "motion 0.16" in h and not W.inside("held", h, t))
        if cell in S.FREE:
            q = W.picked("tuned", t)["winner"]
            ok("... and the tuned one is chosen from all of them", W.BY_NAME[q.rsplit(", ", 1)[0]].noise == 0.5 and not W.inside("tuned", q, t) and len(W.start(cell)) == 16)
        else:
            ok("... at the usual error nothing else runs", all(W.BY_NAME[c].noise == 0.2 for c in t) and n[2:] == [0, 0])


def t_words() -> None:
    g = lambda q, w=0.02: dict(ratio=q, low=q * (1 - w), high=q * (1 + w))
    every = X.EVERY
    ratios, labels = {c: g(0.7) for c in every}, {c: (5, 5.3, 12.0) for c in every}
    ok("all four claims, the ratios first, four times the error before the usual one", X.claims(ratios, labels)[0] == 4 and [("four times" in v, "labels" in v) for v in X.STEPS] == [(True, False), (False, False), (True, True), (False, True)])
    ok("an interval that reaches 0.80 ends the order, in one cell of eight", X.claims({**ratios, "B10": g(0.79)}, labels)[0] == 1 and X.claims({**ratios, "A0x4": g(0.79)}, labels)[0] == 0 and "A0x4" in X.claims({**ratios, "A0x4": g(0.79)}, labels)[1])
    ok("labels: SW more than one away, also below, or SW noise within one", all(X.claims(ratios, {**labels, c: v})[0] == n for c, n in (("A0x4", 2), ("A10", 3)) for v in ((15, 16.1, 30.0), (15, 13.9, 30.0), (15, 15.2, 15.9))))
    one = {c: g(1.0) for c in every}
    k = lambda **v: X.killed({**one, **v})
    ok("the kill rule fires at 3 % by the mean over all eight cells, the unequal ones too", len(every) == 8 and k()[0] and k(A10=g(1.029))[0] and not k(A10=g(1.05))[0] and not k(B10u=g(1.05))[0] and X.killed({c: g(0.8) for c in every})[0])
    ok("... by the intervals only if every upper bound is at most 1.03", "Every interval ends" in k()[1] and "do not settle it: they reach beyond 3 % in A10 1.02" in k(A10=g(1.02))[1])
    ok("... and where it fires it names a cell with a loss beyond doubt", "above 1 in A10x4 1.02" in k(A10x4=g(1.02, 0.005))[1] and "above 1 in" not in k()[1] and "NOT SHOWN" in k()[1])
    ok("where it does not, it says so if only the unequal cells fall behind", "ONLY where the regimes" in k(A10u=g(1.1))[1] and "ONLY" not in k(A10u=g(1.1), A10=g(1.1))[1])
    ok("... looks at all cells and at the direction", "above 1 in A10u 1.1" in k(A10u=g(1.1), A0x4=g(0.9))[1] and "BETTER with an interval below 1 in A0x4 0.9" in k(A10u=g(1.1), A0x4=g(0.9))[1] and "above 1 in A10x4 1.02" in k(A10u=g(1.05, 0.1), A10x4=g(1.02, 0.005))[1] and "NOT SHOWN" in k(A10u=g(1.05, 0.1))[1])
    ok("a missing cell gives no reading", X.killed({c: g(1.0) for c in X.USUAL})[0] is None and X.claims({c: g(0.7) for c in X.FOUR}, labels)[0] == 1 and X.claims(ratios, {c: labels[c] for c in X.USUAL})[0] == 2)
    e = lambda q: {str(i): 0.3 * q * (1 + 0.01 * (i % 3)) for i in range(24)}
    p = {("A10", a): X.compare(dict(ordinary={A.SW: e(1.0), a: {k: v * (1 + 0.003 * int(k)) for k, v in e(q).items()}}), A.SW, a) for a, q in ((A.FIXED, 1.5), (A.RIVAL, 0.5))}
    errors = {a: {k: v * (1 + 0.003 * int(k)) for k, v in e(q).items()} if a != A.SW else e(1.0) for a, q in ((A.SW, 1.0), (A.ONE, 1.2), (A.FIXED, 2.0), (A.RIVAL, 1.5), (A.HELD, 1.8))}
    c = {"A10": dict(errors=errors)}
    q = [P.ones(c)["A10"]["ratio"], *(P.pairs(c)["A10", a]["ordinary"]["ratio"] for a in A.ARMS[1:])]
    ok(f"directions: SW one / SW for the kill rule, SW / arm elsewhere {[round(v, 2) for v in q]}", q[0] > 1.2 and abs(q[1] * q[0] - 1) < 1e-9 and all(0.4 < a < b + 0.02 for a, b in zip(q[2:], (0.5, 0.67, 0.56))))
    ok("harm: the arm that beats SW is named", X.harm(p).startswith("HARM: SW IS WORSE at 1 of 2") and "A10 / BRPC" in X.harm(p) and p["A10", A.FIXED]["ordinary"]["ratio"] < 0.7)


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s44/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported") and V.record.__globals__ is vars(V) and V.jobs("test", V.launch({}, True)).keys() >= {"test_A10x4_47019"})
    ok("the key covers this package and v5.43's", {"tools/recall_direct/arms.py", "tools/recall_direct/walk.py", "tools/recall_direct/run_v543.py", "tools/recall_switch/switch.py"} <= {*V.USED} and "tools/recall_direct" in V.COMMITTED)
    loop = next(v for v in (V.ROOT / V.LAUNCHER).read_text().split("\n") if v.startswith("for part in "))
    ok("the launcher runs the parts of the runner in its order", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    m, read = V.read_json(Path(folder) / "manifest.json"), lambda n: V.read_json(Path(folder) / f"{n}.json")
    rep, pick, cells = read("report"), read("pick"), list(dict.fromkeys(c for c, _ in m["plan"]["units"]))
    u = S.Unit(next(c for c in cells if c[0] == "B"), S.TRIAL[0])
    if not m["plan"]["batches"]:
        ok(f"{u.name}: built without any kept answer it is the stream of the launch", S.make(u).digest == read(f"levels_B_{u.seed}")["digests"][u.name])
    cut = lambda run, kind: np.clip(np.array(run["theta"], float) / (np.array(run["mass"], float)[:, None] if "normalised" in kind else 1.0), *((0, 3) if "clipped" in kind else (-np.inf, np.inf)))
    rmse = lambda x, r: float(np.sqrt(((x - np.array(r["truth"])) ** 2).mean()))
    for c in cells:
        got = {}
        for part in (f"walk{k}" for k in range(W.ROUNDS + 1)):
            for s in (s for k, s in m["plan"]["choice"] if k == c):
                r = read(f"{part}_{c}_{s}")
                for conf, (run,) in r["rivals"].items():
                    for kind in ("clipped", "normalised and clipped", "raw", "normalised"):
                        got.setdefault(f"{conf}, {kind}", []).append(math.nan if run["broke"] else rmse(cut(run, kind), r))
        g = {k: float(np.exp(np.mean(np.log(v)))) for k, v in got.items()}
        for kind in W.kinds(c):
            best = min(v for k, v in g.items() if math.isfinite(v) and (kind == "tuned" or " noise 0.2" in k and " noise 0.25" not in k))
            ok(f"{c}: `{kind}` has the lowest error of its configurations", abs(g[pick["cells"][c][kind]["winner"]] - best) < 1e-9)
    bad = []
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        for a, (run,) in r["runs"].items():
            kind = pick["cells"][c]["tuned" if a == A.RIVAL else "held"]["winner"].rsplit(", ", 1)[1] if a in (A.RIVAL, A.HELD) else ""
            if abs(rmse(cut(run, kind), r) - rep["cells"][c]["errors"][a][str(s)]) > 1e-9:
                bad.append((c, s, a))
    ok(f"every error on ALL again from the raw estimates {bad[:3]}", not bad)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first three lines are the kill rule, the claims and the harm", "KILL RULE" in text[0] and "claims hold" in text[2] and "HARM" in text[4])


TESTS = dict(streams=t_streams, laws=t_laws, walk=t_walk, words=t_words, runner=t_runner)


def main() -> None:
    import torch
    torch.set_num_threads(1)
    os.environ[S.CHECKS] = "1"
    ap = argparse.ArgumentParser()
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
