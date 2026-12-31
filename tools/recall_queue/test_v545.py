"""python -m tools.recall_queue.test_v545 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.45: the approximation and the simulation against the published tables, units, truth, streams,
readings, runner; with --folder also a launch: a stream built again, the choice and every error from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused

from . import arms as A
from . import network as N
from . import readings as X
from . import report as P
from . import run_v545 as V
from . import simulator as M
from . import pop
from . import streams as S
from . import walk as K

SEED = 48940


def solved(rate, m, scv, visits=N.VISITS) -> float:
    """QNA's time in the network written the usual way, for any routing: the equations of variability by a linear solver."""
    R, start = np.array([[0, 1, 0], [0.5, 0, 0.5], [0, 0.5, 0]]), np.array([1.0, 0, 0])
    lam = np.linalg.solve(np.eye(3) - R.T, rate * start)
    r, c = lam * m, np.array(scv)
    p, p0 = lam[:, None] * R / lam, rate * start / lam
    w = 1 / (1 + 4 * (1 - r) ** 2 * (1 / ((p ** 2).sum(0) + p0 ** 2) - 1))
    K = w * p * R * (1 - r ** 2)[:, None]
    a = np.linalg.solve(np.eye(3) - K.T, 1 + w * (p0 - 1 + (p * (1 - R + R * (r ** 2 * c)[:, None])).sum(0)))
    g = np.where(a < 1, np.exp(-2 * (1 - r) * (1 - a) ** 2 / (3 * r * (a + c))), np.exp(-(1 - r) * (a - 1) / ((1 + r) * (a + 10 * c ** 2))))
    return float(lam @ (m + m * r * (a + c) * g / (2 * (1 - r))) / rate)


def t_network() -> None:
    import torch
    q = {(k, c): float(N.times(np.array(N.RATE), *map(np.array, m), N.SCV[k])[3]) for k in N.SCV for c, m in N.MEANS.items()}
    ok(f"QNA is the published one in all 20 totals, to five digits (largest difference {max(abs(q[k, c] - N.QNA[k][c - 1]) for k, c in q):.4f})", all(abs(v - N.QNA[k][c - 1]) < (5.1e-3 if v > 100 else 6e-4) for (k, c), v in q.items()))
    ok("... and in all 12 times at the stations of system D, to three decimals", all(np.allclose([float(v) for v in N.times(np.array(N.RATE), *map(np.array, m), N.SCV["D"])[:3]], N.STATIONS[c], rtol=0, atol=6e-4) for c, m in N.MEANS.items()))
    r = np.random.default_rng(1)
    m = r.uniform(M.LOWEST, M.HIGHEST, (50, 3))
    ok("the closed form is the linear system solved", all(abs(float(N.times(np.array(0.2), *map(np.array, v), N.SCV[k])[3]) / solved(0.2, v, N.SCV[k]) - 1) < 1e-11 for k in N.SCV for v in m))
    T = [torch.tensor(v) for v in m.T]
    ok("numpy and torch agree", all(np.allclose(np.array(N.times(np.array(0.2), *m.T, N.SCV[k])), np.array([v.numpy() for v in N.times(torch.tensor(0.2, dtype=torch.float64), *T, N.SCV[k], torch)]), rtol=1e-13) for k in "DE"))
    z = N.simulated(0.2, (1.0, 1.0, 1.5), (1.0, 1.0, 1.0), 5e3, 1e5, np.arange(60) + 5)
    d = (z.mean(0) - (2.5, 5.0, 3.75, 35.0)) / (z.std(0, ddof=1) / 60 ** 0.5)
    ok(f"exponential service: the simulation has the exact times of a Jackson network {d.round(1)}, and QNA too", np.abs(d).max() < 3.5 and np.allclose(N.times(np.array(0.2), *map(np.array, (1.0, 1.0, 1.5)), (1.0, 1.0, 1.0)), (2.5, 5.0, 3.75, 35.0)))
    d = []
    for k in N.SCV:
        for c, v in N.MEANS.items():
            z = N.simulated(N.RATE, v, N.SCV[k], 5e3, 1e5, np.arange(20) + 700)[:, 3]
            d.append((z.mean() - N.SIMULATED[k][c - 1]) / math.hypot(z.std(ddof=1) / 20 ** 0.5, N.SIMULATED[k][c - 1] * N.WIDTH[k][c - 1] / 226.2))          # their half-width: t with 9 degrees
    ok(f"the simulation gives the published simulated times: 20 differences, mean {np.mean(d):.2f}, RMS {np.sqrt(np.mean(np.square(d))):.2f}, largest {np.abs(d).max():.1f} standard errors", abs(np.mean(d)) < 0.6 and np.sqrt(np.mean(np.square(d))) < 1.6 and np.abs(d).max() < 4)
    ok("the same seed is the same run", np.array_equal(N.simulated(0.2, v, N.SCV["E"], 0.0, 1e4, [3, 4]), N.simulated(0.2, v, N.SCV["E"], 0.0, 1e4, [3, 4])))


def t_units() -> None:
    r = np.random.default_rng(2)
    for k in "DE":
        f, th, rate, of = M.Network(k), r.uniform(0, 3, (40, 3)), r.uniform(*M.RATES, 30), r.integers(4, size=30)
        X_ = M.inputs(rate, of)
        want = np.array([[math.log(N.times(np.array(a), *map(np.array, M.minutes(t)), N.SCV[k])[o]) / M.UNIT[k] for a, o in zip(rate, of)] for t in th])
        ok(f"{k}: f is the log of QNA's time at the right station and rate, in units", np.allclose(f.ysim(X_, th), want, rtol=1e-12) and np.allclose(f.ysim32(X_, th), want, atol=2e-5) and f.ysim32(X_, th).dtype == np.float32)
        h = 1e-6
        J = np.stack([(f.ysim(X_, th + h * e) - f.ysim(X_, th - h * e)) / (2 * h) for e in np.eye(3)], 2)
        ok("... its derivative too", np.allclose(f.jacobian(X_, th), J, atol=1e-5 * np.abs(J).max()))
        out, edge = th + r.choice([-4, 0, 4], (40, 3)), 0
        P_ = np.clip(out, 0, 3)
        ok("... outside the box it goes on along the tangent, finite and without a jump", np.allclose(f.ysim(X_, out), f.ysim(X_, P_) + np.einsum("mnk,mk->mn", f.jacobian(X_, P_), out - P_), rtol=1e-10) and np.isfinite(f.ysim32(X_, 50 * out)).all())
        load = np.array(N.VISITS) * M.RATES[1] * M.HIGHEST
        ok("... every load in the box is below 0.985 at the highest rate", load.max() < 0.985)
        y = f.ysim(X_, np.array([1.1, 2.0, 0.7]))[0]
        e = r.standard_normal(30) * 0.2
        best = min(((y + e - f.ysim(X_, t)[0]) ** 2).sum() for t in r.uniform(-0.05, 0.05, (3000, 3)) + (1.1, 2.0, 0.7))
        ok("the least SSE of a batch is found", f.min_sse(X_, y) < 1e-12 and 0 < f.min_sse(X_, y + e) <= best + 1e-9)


def t_truth() -> None:
    p, m = M.product("E", (1.0, 0.8, 1.4)), np.array([1.0, 0.8, 1.4])
    r = np.random.default_rng(5)
    n = 4000
    rate, of = r.uniform(*M.RATES, n), r.integers(4, size=n)
    X_, y, f = M.inputs(rate, of), M.measured("E", m, rate, of, r.integers(2 ** 60, size=n)), M.Network("E")
    e, J = y - f.ysim(X_, p.projection)[0], f.jacobian(X_, p.projection)[0]
    step = np.linalg.solve(J.T @ J, J.T @ e)
    z = step / np.sqrt(np.diag(p.spread) / n)
    ok(f"4000 fresh rows are fitted best at the projection, to within its spread {z.round(1)}", np.abs(z).max() < 3.5)
    ok(f"... and leave the variance that is told, {e.var():.4f} and {p.error + p.noise:.4f}", abs(e.var() / (p.error + p.noise) - 1) < 0.1 and p.error > 0)
    ok("the physical theta is the product itself, in box units", np.allclose(M.minutes(p.physical), m) and np.allclose(M.units(M.HIGHEST), 3) and np.abs(p.projection - p.physical).max() > 0.2)
    again = M.product("E", m)
    ok("it is the same whenever it is asked", np.array_equal(again.projection, p.projection) and again.error == p.error)


def t_streams() -> None:
    known = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v545_checks")
    got = {c: S.make(S.Unit(c, SEED), False, known) for c in ("Dret", "Dnew", "Dnear")}
    a, new, near = got.values()
    ok("16 regimes of 8 batches of 4 rows; 12, 0 and 12 returns", all(st.Y.shape == (128, 4) and len(st.info["segments"]) == 16 for st in got.values()) and [15 - len({*st.order.tolist()}) + 1 for st in got.values()] == [12, 0, 12] and all((np.diff(st.order) != 0).all() for st in got.values()))
    ok("rates and outputs are shared by the cells of a seed; the published products", np.array_equal(a.X, new.X) and np.array_equal(a.X, near.X) and np.allclose(a.info["means"], list(N.MEANS.values())))
    ok("the truth of a regime is its product's projection, the same at every return", all(np.allclose(a.theta[s:s + n], a.theta[[t for t, _, q in a.info["segments"] if q == o][0]]) for s, n, o in a.info["segments"]) and not np.allclose(a.theta, a.info["physical"]))
    ok("... and new products lie within the published ones' ranges", (np.array(new.info["means"]) >= S.RANGE[0]).all() and (np.array(new.info["means"]) <= S.RANGE[1]).all() and np.allclose(S.RANGE, [(1, 0.75, 1), (4 / 3, 1, 2)]))
    e = np.array([a.Y[t] - a.fam.ysim(a.X[t], a.theta[t][None])[0] for t in range(128)])
    ok(f"the rows scatter about f at the projection by the variance that is told, {e.var():.3f} and {a.info['told'].mean():.3f}", abs((e ** 2).mean() / a.info["told"].mean() - 1) < 0.35)
    spread, u = [], M.units(near.info["means"])
    c = M.known("D", M.minutes(u.mean(0)), known).spread / 32
    d = [math.sqrt((u[i] - u[j]) @ np.linalg.solve(c, u[i] - u[j]) / 3) for i in range(4) for j in range(i)]
    ok(f"near: any two of the four are 2 posterior sds of a visit apart {np.round(d, 2)}", np.allclose(d, 2.0, rtol=0.1) and max(d) < 1.03 * min(d))          # the spread is simulated anew here
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Dret", 48000))) and refused(lambda: S.make(S.Unit("Dret", 48000), True)))
    real = S.units(True), S.choice(True)
    seeds = [{(S.CELLS[c].family, s) for c, s in v} for v in real]
    ok("20 test streams in each of 6 cells, 8 choice streams in those of the claims and 5 in the others, all different, in the study's block", [len(v) for v in real] == [120, 42] and not seeds[0] & seeds[1] and all(48000 <= s <= 48399 for v in seeds for _, s in v))
    short = S.cut(a, 20)
    ok("a shortened stream", len(short.Y) == 20 == len(short.info["physical"]) and short.info["segments"][-1][:2] == (16, 4))


def t_words() -> None:
    full = {(c, r): X.BETTER for c in S.CLAIMS for r in ("BRPC", "reset learned")}
    ok("three claims in the order asked for", X.claims(full)[2].startswith("ALL 3 CLAIMS HOLD") and [s[0] for s in X.STEPS] == ["BRPC", "reset learned", "BRPC"] and X.STEPS[2][1] == ("Dnew", "Enew"))
    ok("... one cell of a step that fails ends the order, also WITHHELD", all(len(X.claims({**full, k: w})[0]) == n for k, n in ((("Eret", "BRPC"), 0), (("Dret", "reset learned"), 1), (("Enew", "BRPC"), 2)) for w in (X.OPEN, X.WORSE, X.WITHHELD)) and len(X.claims({**full, ("Dnew", "reset learned"): X.WORSE})[0]) == 3)
    e = lambda q: {str(i): 0.3 * q * (1 + 0.01 * (i % 3)) for i in range(20)}
    p = X.compare(dict(ordinary={A.SW: e(1.0), A.MIX: {k: v * (1 + 0.002 * int(k)) for k, v in e(0.8).items()}}), A.SW, A.MIX)
    ok("a rival that beats SW is harm, and is named against the physical truth", "HARM: SW IS WORSE at 1 of 1" in X.harm({("Dret", "ALL", A.MIX): p})[0] and "WORSE: Dret / mix learned 1.2" in X.physical({("Dret", A.MIX): p}))
    w = lambda **k: X.wider({c: X.compare(dict(ordinary={A.SW: e(1.0), A.POP: {n: v * (1 + 0.02 * (-1) ** int(n)) for n, v in e(k.get(c, 0.85)).items()}}), A.POP, A.SW) for c in S.CELLS})
    ok("SW pop helps only if it is BETTER in both cells without returns and WORSE nowhere", " HELPS" in w() and " HELPS" in w(Dret=1.0) and all("IS NOT SHOWN TO HELP" in w(**k) for k in (dict(Dnew=1.0), dict(Enear=1.2))) and "WORSE in Enear" in w(Enear=1.2) and "no reading" in X.wider({}))
    r = dict(truth=[[1.0] * 3] * 16, physical=[[2.0] * 3] * 16, segments=[[0, 8, 0], [8, 8, 1]])
    v = P.errors(A.SW, [dict(theta=[[1.5] * 3] * 16)], dict(r, physical=[[3.5] * 3] * 16), "", ("ALL",))
    ok("the two truths are not mixed up", abs(v["ALL"] - 0.5) < 1e-12 and abs(v[P.PHYSICAL] - 2.0) < 1e-12)


def t_pop() -> None:
    from tools.recall_prior.laws import Broad
    from tools.recall_several.filters import BOX, Settings
    from tools.recall_switch import switch as W
    Q, known = A.Q, str(Path(os.environ.get("TMPDIR", "/tmp")) / "v545_checks")
    st, z = S.cut(S.make(S.Unit("Dret", SEED), False, known), 24), W.Size(64, 512, 1024, 2048)
    run = lambda f, *a: f(Q.world(st, A.WORLD, Settings()._replace(start=z.start), 0, exact=False), A.GOES, A.STICKS, z, 0.04, *a)
    plain, none, some = run(Q.switching), run(pop.switching, 0.0), run(pop.switching)
    ok("SW pop with a share of 0 is SW, to the last bit; with its share it is another filter", np.array_equal(plain.mean, none.mean) and np.array_equal(plain.lz, none.lz) and not np.allclose(plain.mean, some.mean))
    ok("... and until a label owns two batches it is SW", np.array_equal(plain.mean[:2], some.mean[:2]))
    seen, law = [], Broad
    class Watch(law):
        def __init__(self, labels, *a, **k):
            seen.append(labels)
            super().__init__(labels, *a, **k)
    keep, pop.Broad = pop.Broad, Watch
    try:
        run(pop.switching)
    finally:
        pop.Broad = keep
    true = np.array([st.theta[a] for a, *_ in st.info["segments"]])
    gap = [np.abs(np.asarray(v.mean) - true).max(1).min() for v in seen[-1]]
    ok(f"... its labels are clouds near thetas that were there {np.round(gap, 2)}", 1 <= len(seen[-1]) <= 4 and max(gap) < 0.5)
    u = np.random.default_rng(3).uniform(0, BOX, (200000, 3))
    ok("... the law it is given is one: its density over the box has integral 1", abs(float(np.mean((1 - pop.SHARE) + pop.SHARE * BOX ** 3 * law(seen[-1]).density(u))) - 1) < 0.05)


def t_rival() -> None:
    from tools.recall_share import motion
    names = [c.name for c in K.BY_NAME.values()]
    ok("BRPC's list: every name once, v5.43's configurations all in it, hazard and motion with two lower steps", len({*names}) == len(names) and {*K.W.BY_NAME} <= {*names} and K.LADDERS["hazard"][:3] == (0.0025, 0.005, 0.01) and K.LADDERS["scale"][:2] == (0.0025, 0.005))
    n = A.START[0]
    ok("... the start configurations are in it, and a neighbour below 0.01 is another configuration", {*A.START} <= {*names} and K.BY_NAME["B-BRPC-F 16384 h 0.005 noise 0.35"].hazard == 0.005)
    st = S.cut(S.make(S.Unit("Dret", SEED), False, str(Path(os.environ.get("TMPDIR", "/tmp")) / "v545_checks")), 6)
    mine, theirs = A.paper(st, [7], [n], outside="tangent")[n][0], motion.paper(st, [K.W.BY_NAME[n]], [7])[n][0]
    ok("BRPC watched is BRPC, to the last bit; its mass outside the box stands beside every batch", len(mine["outside"]) == 6 and all(0 <= v <= 1 + 1e-9 for v in mine["outside"]) and mine["theta"] == theirs["theta"])
    f, g, th = M.Network("D"), M.Network("D", "clipped"), np.array([[1.0, 2.0, 3.5], [1.0, 2.0, 2.5]])
    ok("f outside the box: clipped is the value at the nearest point, inside nothing changes", np.array_equal(g.ysim(st.X[0], th)[0], f.ysim(st.X[0], np.clip(th, 0, 3))[0]) and np.array_equal(g.ysim(st.X[0], th)[1], f.ysim(st.X[0], th)[1]) and not np.allclose(g.ysim(st.X[0], th)[0], f.ysim(st.X[0], th)[0]))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s45/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported") and V.jobs("test", V.launch({}, True)).keys() >= {"test_Enew_48119"})
    ok("the key covers this package, the C source and v5.43's", "tools/recall_queue/queue.c" in V.RUNS and {"tools/recall_direct/arms.py", "tools/recall_direct/walk.py", "tools/recall_direct/run_v543.py", "tools/recall_switch/switch.py"} <= {*V.USED} and {"tools/recall_direct", "tools/recall_queue"} <= {*V.COMMITTED})
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    m, read = V.read_json(Path(folder) / "manifest.json"), lambda n: V.read_json(Path(folder) / f"{n}.json")
    rep, pick, cells = read("report"), read("pick"), list(dict.fromkeys(c for c, _ in m["plan"]["units"]))
    u = S.Unit(*m["plan"]["units"][0])
    if not m["plan"]["batches"]:
        ok(f"{u.name}: built without anything kept it is the stream of the launch", S.make(u).digest == read(f"levels_{S.CELLS[u.cell].family}_{u.seed}")["digests"][u.name])
    cut = lambda run, kind: np.clip(np.array(run["theta"], float) / (np.array(run["mass"], float)[:, None] if "normalised" in kind else 1.0), *((0, 3) if "clipped" in kind else (-np.inf, np.inf)))
    rmse = lambda runs, kind, r, truth="truth": float(np.sqrt(np.mean([((cut(v, kind) - np.array(r[truth])) ** 2).mean() for v in runs])))
    for c in cells:
        got = {}
        for part in (f"walk{k}" for k in range(5)):
            for s in (s for k, s in m["plan"]["choice"] if k == c):
                r = read(f"{part}_{c}_{s}")
                for conf, (run,) in r["rivals"].items():
                    for kind in ("clipped", "normalised and clipped", "raw", "normalised"):
                        got.setdefault(f"{conf}, {kind}", []).append(math.nan if run["broke"] else rmse([run], kind, r))
        g = {k: float(np.exp(np.mean(np.log(v)))) for k, v in got.items()}
        ok(f"{c}: BRPC's choice has the lowest error of {len(g) // 4} configurations", abs(g[pick["cells"][c]["winner"]] - min(v for v in g.values() if math.isfinite(v))) < 1e-9)
    bad = []
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        for way, key in V.KINDS.items():
            for a, runs in r[key].items():
                kind = pick["cells"][c]["winner"].rsplit(", ", 1)[1] if a == A.RIVAL else ""
                bad += [(c, s, a, w) for w, t in (("ALL", "truth"), (P.PHYSICAL, "physical")) if abs(rmse(runs, kind, r, t) - rep["cells"][c]["errors"][w][way][a][str(s)]) > 1e-9]
    ok(f"every error on ALL again from the raw estimates, against both truths {bad[:3]}", not bad)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first three lines are the claims, the physical truth and the harm", ("CLAIMS" in text[0] or "claims hold" in text[0] or "NO VERDICT" in text[0]) and "PHYSICAL" in text[2] and "HARM" in text[4])


TESTS = dict(network=t_network, units=t_units, truth=t_truth, streams=t_streams, words=t_words, pop=t_pop, rival=t_rival, runner=t_runner)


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
