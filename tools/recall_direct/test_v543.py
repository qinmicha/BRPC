"""python -m tools.recall_direct.test_v543 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.43: streams, scores, directions, the order of the claims, the runner's guards; with
--folder also the choice and the ratios of a whole launch, computed again from the raw records.  Under a minute, with --folder 4."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import report as P
from . import run_v543 as V
from . import streams as S
from . import walk as W

SEED, failed = 46910, []
KEEP = {}


def ok(what: str, true) -> None:
    print("ok  " if true else "FAIL", what, flush=True)
    if not true:
        failed.append(what)


def refused(f) -> bool:
    try:
        f()
    except SystemExit:
        return True
    return False


def stream(cell: str):
    """Built with a stand-in for the slow question whether a theta is identified, that says no to every fourth theta: what is built from the answers is checked here, the real ones in t_folder."""
    if cell not in KEEP:
        real, S.identified = S.identified, lambda family, truth, th: int(1e6 * th[0]) % 4 > 0
        S.world.cache_clear()
        try:
            KEEP[cell] = S.make(S.Unit(cell, SEED))
        finally:
            S.identified = real
    return KEEP[cell]


# ------------------------------------------------------------------------------------------------------------ streams
def distance(st, i: int, move: np.ndarray, at: np.ndarray, visit: int) -> float:
    """Of a move, in posterior sds per coordinate (root mean square), from the covariance of regime `visit` at `at`, written here again with differences in place of the Jacobian."""
    truth, X = st.info["truth"], st.X[visit * 10:(visit + 1) * 10].reshape(-1, 8)
    J = np.stack([(st.fam.ysim(X, (at + h)[None])[0] - st.fam.ysim(X, (at - h)[None])[0]) / 2e-5 for h in 1e-5 * np.eye(5)], 1)
    s2 = 0.04 + float((truth.delta(truth.X, at) ** 2).mean())
    return math.sqrt(float(move @ (J.T @ J) @ move) / s2 / 5)


def t_drift() -> None:
    for cells in (("A10", "Ad3", "Ad9"), ("B10", "Bd3", "Bd9")):
        base, small, big = map(stream, cells)
        ok(f"{cells[0]}: the same inputs, noise draws, order and levels in all three", all(np.array_equal(st.X, base.X) and np.allclose(st.Y - st.info["clean"], base.Y - base.info["clean"]) and st.info["segments"] == base.info["segments"] and np.array_equal(st.theta[::10], base.theta[::10]) for st in (small, big)))
        for st, k in ((small, 3.0), (big, 9.0)):
            th = st.theta.reshape(15, 10, 5)
            d = [distance(st, i, th[i, 9] - th[i, 0], th[i, 0], i) for i in range(15)]
            ok(f"... drift of {k:g} posterior sds per coordinate from the first to the last batch ({min(d):.3f} to {max(d):.3f})", np.allclose(d, k, rtol=1e-3))
            ok("... in equal steps along a line, inside the box", np.abs(np.diff(th, 2, axis=1)).max() < 1e-12 and st.theta.min() >= 0.2 and st.theta.max() <= 2.8)
            ok("... and the responses follow it", np.allclose(st.info["clean"][7], st.info["truth"](st.X[7], st.theta[7])) and not np.allclose(st.info["clean"][7], base.info["clean"][7]))
        u, v = (st.theta[9::10] - st.theta[::10] for st in (small, big))
        ok("... with the same directions where neither end was refused", np.mean(np.abs(v - 3 * u).max(1) < 1e-9) > 0.1)
        e = st.fam.ysim(st.X[7], st.theta[7][None])[0]
        ok("... the simulator at the truth differs from it by the error alone", np.abs(e - st.info["clean"][7]).max() < 1.5 and not np.allclose(e, st.info["clean"][7]))


def t_near() -> None:
    base = stream("B10")
    for cell, k in (("Bn1", 1.0), ("Bn3", 3.0)):
        st, seen, d, still = stream(cell), {}, [], []
        for i, (a, n, o) in enumerate(st.info["segments"]):
            if o in seen:
                j = seen[o]
                d.append(distance(st, i, st.theta[a] - st.theta[j * 10], st.theta[j * 10], j))
            else:
                still.append(np.array_equal(st.theta[a], base.theta[a]))
            seen[o] = i
        prev = {}
        jumps = [(st.theta[a] - st.theta[prev[o]], prev.update({o: a}))[0] if o in prev else prev.update({o: a}) for a, _, o in st.info["segments"]]
        ok("... recorded: the ten displacements from the level's last theta, no first visit", len(st.info["moves"]) == 10 and np.allclose(st.info["moves"], [np.abs(j).max() for j in jumps if j is not None]))
        ok(f"{cell}: 10 returns, each {k:g} posterior sds per coordinate from the level's last theta", len(d) == 10 and np.allclose(d, k, rtol=1e-3))
        ok("... first visits as in B10, theta constant in a regime", all(still) and np.abs(np.diff(st.theta.reshape(15, 10, 5), axis=1)).max() == 0)


def t_cells() -> None:
    four, twenty, ten, none = map(stream, ("B4", "T4", "B10", "B0"))
    ok("B4 has the first rows of T4", twenty.X.shape[1] == 20 and four.X.shape[1] == 4 and np.array_equal(twenty.X[:, :4], four.X) and np.array_equal(twenty.Y[:, :4], four.Y))
    count = lambda st: 15 - len({o for *_, o in st.info["segments"]})
    ok("10, 4 and 0 returns, exact", [count(st) for st in (ten, four, none)] == [10, 4, 0] and all(len({tuple(st.theta[a]) for a, _, o in st.info["segments"] if o == q}) == 1 for st in (ten, four) for q in range(5)))
    ok("no level that was refused is used", all(int(1e6 * stream(c).theta[a][0]) % 4 for c in ("A10", "B0", "Bn1", "Bn3") for a in range(0, 150, 10)) and all(int(1e6 * stream(c).theta[a][0]) % 4 for c in ("Ad3", "Ad9") for a in range(9, 150, 10)) and stream("A0").info["drawn"]["refused"] > 0)
    ok("both families are what they are called", stream("A10").fam.letter == "addsin" and ten.fam.letter == "coupled")
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("A10", 46000))) and refused(lambda: S.world("B", 46100, True)))
    held = os.environ.pop(S.CHECKS)
    ok("... the first also when no checks run", refused(lambda: S.guard(False, 46000)) and S.guard(True, 46000) is None and S.guard(False, SEED) is None)
    os.environ[S.CHECKS] = held
    real = S.units(True), S.choice(True)
    count = {c: sum(v == c for v, _ in real[0]) for c in S.CELLS}
    ok("24 streams in the cells of the claims, 16 in the others", all(n == (24 if c in S.CLAIMS else 16) for c, n in count.items()) and len(real[0]) == 256)
    ok("test and choice streams are different and lie in the study's block", not {*real[0]} & {*real[1]} and not {(S.CELLS[c].family, s) for c, s in real[0]} & {(S.CELLS[c].family, s) for c, s in real[1]} and all(46000 <= s <= 46399 for v in real for _, s in v))


# ------------------------------------------------------------------------------------------------------------ scores and words
def t_scores() -> None:
    st = stream("Ad9")
    seg, truth = st.info["segments"], st.theta
    r = np.random.default_rng(0)
    runs = [truth + 0.1 * r.standard_normal(truth.shape) * (1 + np.arange(150)[:, None] / 50) for _ in range(2)]
    seen, kinds = set(), []
    for i, (*_, o) in enumerate(seg):
        kinds += ["open" if not i else "ret" if o in seen else "new"] * 10
        seen.add(o)
    kinds, j = np.array(kinds), np.arange(150) % 10
    e2 = np.mean([((x - truth) ** 2).mean(1) for x in runs], 0)
    want = dict(RET=(kinds == "ret") & (j < 2), LATE=(kinds == "ret") & (j >= 2), FIRST=(kinds == "new") & (j < 2), ALL=j >= 0)
    got = V.errors([x.tolist() for x in runs], truth.tolist(), [list(s) for s in seg])
    ok("RET, LATE, FIRST and ALL against the moving truth", all(abs(got[k] - math.sqrt(e2[on].mean())) < 1e-12 for k, on in want.items()))
    run = dict(best=[0] * 5 + [1] * 5 + [2] * 10, change=[1.0] + [0.1] * 9 + [0.8] + [0.1] * 9, labels=[3.0])
    ok("a regime with two labels has one extra", A.split(run, [(0, 10, 0), (10, 10, 1)]) == dict(extra=0.5, inside=float(np.mean([0.1] * 18)), at=0.8, labels=3.0))


def made(ratio: float, noise: float = 0.02, n: int = 24) -> dict:
    r = np.random.default_rng(1)
    b = {str(i): float(v) for i, v in enumerate(r.uniform(0.3, 0.5, n))}
    a = {k: v * ratio * math.exp(noise * r.standard_normal()) for k, v in b.items()}
    return {k: {"SW": a, "BRPC": b} for k in X.KINDS}


def t_words() -> None:
    p = X.compare(made(0.8), "SW", "BRPC")
    ok("SW / BRPC is below 1 and BETTER when SW's error is smaller", 0.78 < p["ordinary"]["ratio"] < 0.82 and p["word"] == X.BETTER and X.compare(made(1.2), "SW", "BRPC")["word"] == X.WORSE)
    e = dict(made(0.8), large=made(1.2)["large"])
    ok("ordinary and large runs that disagree give no word; without large ones the ordinary ones do", X.compare(e, "SW", "BRPC")["word"] == X.WITHHELD and X.compare(dict(ordinary=e["ordinary"]), "SW", "BRPC")["word"] == X.BETTER)
    good = {(c, r): X.BETTER for r, cells in X.STEPS for c in cells}
    ok("the order: at 10, 4, 0 returns BRPC, then reset, both families in each", [(r, *c) for r, c in X.STEPS] == [("BRPC", "A10", "B10"), ("reset learned", "A10", "B10"), ("BRPC", "A4", "B4"), ("reset learned", "A4", "B4"), ("BRPC", "A0", "B0"), ("reset learned", "A0", "B0")])
    ok("all six", len(X.claims(good)[0]) == 6 and X.claims(good)[1] is None)
    wrong = []
    for k, (r, cells) in enumerate(X.STEPS):
        for c in cells:
            for w in (X.WORSE, X.OPEN, X.WITHHELD):
                got, stop, text = X.claims({**good, (c, r): w})
                if (len(got), stop) != (k, (r, cells)) or X.WHY[w] not in text or not text.startswith(f"{k} of 6"):
                    wrong.append((r, c, w))
    ok(f"one family that fails ends the order, whatever comes after {wrong[:2]}", not wrong)
    up, down, flat = (X.compare(dict(ordinary=made(q, s)["ordinary"]), "SW", "BRPC") for q, s in ((1.2, 0.02), (0.8, 0.02), (1.0, 0.2)))
    two = lambda x, y: dict(BRPC=x, reset=y)
    ok("SW breaks if it is WORSE, or no longer BETTER where it was", X.breaks(two(up, down), two(flat, down))[0] and X.breaks(two(flat, down), two(down, down))[0] and not X.breaks(two(flat, down), two(flat, down))[0] and not X.breaks(two(down, down), two(down, flat))[0])
    cells = {c: dict(errors=dict(ALL=dict(ordinary={A.SW: {str(s): (0.4 if c == "Bd9" else 0.2) * (1 + 0.01 * (s % 3)) for s in seeds}, A.RIVAL: {str(s): 0.3 for s in seeds}, A.RESET: {str(s): 0.5 for s in seeds}})),
                     split={str(s): [dict(extra=float(c == "Bd9"), labels=5.0 + 2 * (c == "Bd9"))] * 2 for s in seeds}) for c, seeds in (("B10", range(24)), ("Bd9", range(16)))}
    cells["B10"]["errors"]["ALL"]["ordinary"][A.RIVAL].update({str(s): 0.01 for s in range(16, 24)})       # seeds that the attacked cell does not have
    v = P.attacks(cells)["Bd9"]
    ok("... on the 16 seeds that both cells have, with SW over itself and the labels", v["breaks"] and v["seeds"] == 16 and v["why"] == "BRPC: WORSE, BETTER without the attack" and abs(v["own"]["ordinary"]["ratio"] - 2) < 1e-9 and v["extra"] == [1.0, 0.0] and v["labels"] == [7.0, 5.0])
    places = {("Bd9", "ALL", "BRPC"): X.compare(made(1.3), "SW", "BRPC"), ("A10", "ALL", "BRPC"): X.compare(made(0.8), "SW", "BRPC"), ("Bd9", "RET", "BRPC"): X.compare(made(1.4), "SW", "BRPC")}
    a, b = X.harm(places)
    ok("harm is named with its cell, rival and size", a.startswith("HARM: SW IS WORSE at 1 of 2 places on ALL: Bd9 / BRPC 1.") and "Bd9 RET / BRPC 1." in b and "A10" not in a.split("BETTER")[0])


# ------------------------------------------------------------------------------------------------------------ BRPC's walk
def t_walk() -> None:
    def go(error) -> tuple:
        """The walk on made-up errors: (table, how many configurations each round ran)."""
        t, n = {c: {"clipped": {1: error(W.BY_NAME[c])}} for c in A.START}, []
        for k in range(1, W.ROUNDS + 1):
            new = W.due(t, k)
            n.append(len(new))
            t.update({c: {"clipped": {1: error(W.BY_NAME[c])}} for c in new})
        return t, n, W.inside(W.picked(t)["winner"].rsplit(", ", 1)[0], t)
    far = lambda want: lambda c: 1 + (3 if c.method != "B-BRPC-F" or not isinstance(c.noise, float) else abs(math.log(c.noise / 0.35))) + abs(math.log((c.hazard or 9) / 0.1)) + abs(math.log(c.scale / want))
    t, n, ends = go(far(0.08))
    ok(f"a choice that is inside after two rounds runs nothing more {n}", n[0] and n[1] and n[2:] == [0, 0] and not ends)
    t, n, ends = go(far(0.32))
    ok(f"one that is not goes on until it is {n}", n[2] and n[3] == 0 and not ends and W.BY_NAME[W.picked(t)["winner"].rsplit(", ", 1)[0]].scale == 0.32)
    t, n, ends = go(far(9.0))
    ok(f"after 4 rounds the walk ends, at motion 1.28, and the choice is named {ends}", len(n) == 4 and n[3] and any("motion 1.28" in v for v in ends))
    ok("motion's ladder has two steps more, the others are v5.42's, and v5.42's own is as it was", W.LADDERS["scale"][-3:] == (0.64, 1.28, 2.56) and W.wide.LADDERS["scale"][-1] == 0.64 and all(W.LADDERS[k] == W.wide.LADDERS[k] for k in ("hazard", "noise")))
    loop = next(v for v in (V.ROOT / V.LAUNCHER).read_text().split("\n") if v.startswith("for part in "))
    ok("the launcher runs the parts of the runner in its order", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS)


# ------------------------------------------------------------------------------------------------------------ runner
def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s43/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files", not r["used"])
    st = S.cut(stream("Bn1"), 20)
    q = A.test(st, S.Unit("Bn1", SEED), A.START[-2])
    ok("a test job of a cell without claims: four arms, two ordinary runs, no large ones", tuple(q["runs"]) == (A.SW, A.RESET, A.MIX, A.RIVAL) and all(len(v) == 2 for v in q["runs"].values()) and not q["large"] and json.dumps(q))
    ok("SW runs with the one setting", (A.GOES, A.STICKS) == ("hdp", "shared") and all(len(A.arms(c)) == 3 and A.large(c) == A.arms(c) for c in S.CLAIMS))


def t_folder(folder: str) -> None:
    for c in ("Ad3", "Bn3"):
        u = S.Unit(c, S.TRIAL[0])
        ok(f"{u.name}: built without any kept answer it is the stream of the launch", S.make(u).digest == V.read_json(Path(folder) / f"levels_{S.CELLS[c].family}_{u.seed}.json")["digests"][u.name])
    m, read = V.read_json(Path(folder) / "manifest.json"), lambda n: V.read_json(Path(folder) / f"{n}.json")
    rep, pick = read("report"), read("pick")
    # the choice again: every configuration and reading that ran, geometric mean of the RMSE on ALL
    for c in S.TUNED:
        got = {}
        for part in (f"walk{k}" for k in range(W.ROUNDS + 1)):
            for u in (u for k, u in m["plan"]["choice"] if k == c):
                r = read(f"{part}_{c}_{u}")
                for conf, (run,) in r["rivals"].items():
                    raw = np.array(run["theta"], float)
                    norm = raw / np.array(run["mass"], float)[:, None]
                    for k, x in {"clipped": np.clip(raw, 0, 3), "normalised and clipped": np.clip(norm, 0, 3), "raw": raw, "normalised": norm}.items():
                        got.setdefault(f"{conf}, {k}", []).append(math.nan if run["broke"] else math.sqrt(((x - np.array(r["truth"])) ** 2).mean()))
        g = {k: float(np.exp(np.mean(np.log(v)))) for k, v in got.items()}
        best = min(v for v in g.values() if math.isfinite(v))
        ok(f"{c}: BRPC's choice has the lowest error of {len(got) // 4} configurations", abs(g[pick["cells"][c]["winner"]] - best) < 1e-9)
    old = V.read_json(V.ROOT / V.CHOSEN)["cells"]
    ok("the other cells have v5.42's choice", all(pick["cells"][c]["winner"] == old[s]["ALL"]["winner"] for c, s in V.SAME.items()))
    bad = []
    for key, p in rep["comparisons"].items():
        c, s, rival = key.split(" | ")
        if s != "ALL":
            continue
        for way, k in (("ordinary", "runs"), ("large", "large")):
            logs = []
            for cell, u in m["plan"]["units"]:
                if cell == c and way in p:
                    r = read(f"test_{c}_{u}")
                    truth, e = np.array(r["truth"]), {}
                    for arm in (A.SW, rival):
                        x = []
                        for run in r[k][arm]:
                            th = np.array(run["theta"], float)
                            if arm == A.RIVAL:
                                kind = pick["cells"][c]["winner"].rsplit(", ", 1)[1]
                                th = th / np.array(run["mass"], float)[:, None] if "normalised" in kind else th
                                th = np.clip(th, 0, 3) if "clipped" in kind else th
                            x.append(((th - truth) ** 2).mean())
                        e[arm] = math.sqrt(np.mean(x))
                    told = rep["cells"][c]["errors"]["ALL"][way]
                    bad += [f"{key} {way} {u}" for arm in e if abs(told[arm][str(u)] - e[arm]) > 1e-9]
                    logs.append(math.log(e[A.SW] / e[rival]))
            if len(logs) > 1 and abs(math.exp(np.mean(logs)) - p[way]["ratio"]) > 1e-9:
                bad.append(f"{key} {way}")
    ok(f"every error on ALL, and every ratio if there are two streams, again from the raw estimates {bad[:3]}", not bad)
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first three lines are the claims, the harm and whether SW breaks", text[0].startswith("**") and "HARM" in text[2] and "BREAK" in text[4])


TESTS = dict(cells=t_cells, drift=t_drift, near=t_near, scores=t_scores, words=t_words, walk=t_walk, runner=t_runner)


def main() -> None:
    import torch
    torch.set_num_threads(1)
    os.environ[S.CHECKS] = "1"
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder")
    ap.add_argument("names", nargs="*", help=" ".join(TESTS))
    a = ap.parse_args()
    for k, f in TESTS.items():
        if k in a.names or not a.names:
            f()
    if a.folder:
        t_folder(a.folder)
    print(f"{len(failed)} failed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
