"""python -m tools.recall_rivals.test_v548 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.48: the two published transition models against exact answers, our arms against the finished filters,
streams, readings, runner; with --folder every error from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.special import gammainc, gammaln, logsumexp

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own
from tools.recall_pop import pop
from tools.recall_pop.test_v546 import given, normal
from tools.recall_switch.test_v542 import FLOOR, Fresh, Line

from . import arms as A
from . import models as M
from . import readings as X
from . import run_v548 as V
from . import streams as S

SEED = 51940
KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v548_checks")


def stream(cell: str, batches: int = 0):
    return S.cut(S.make(S.Unit(cell, SEED), False, KNOWN), batches)


def answer(w: Line, model: str, laws: dict) -> dict:
    """Every history of SEGMENTS, their labels and the labels' origins of `Line`, from the papers' definitions: a jump before batch t with chance (1 + jumps) / (20 + t - 1); then a new value (change-point), or the value of an
    earlier segment, each with the same chance, or a new one with weight gamma (CRP).  laws {batch: log density}: births there can be T-born.  Dictionaries and sets, nothing of the filter."""
    grid = (np.arange(6000) + 0.5)[:, None] * 3.0 / 6000
    sse = np.array([w.sse(t, t, grid, np.ones(w.T)) for t in range(w.T)])
    lp = lambda a, b: gammaln(a) + np.log(gammainc(a, b / FLOOR)) - a * np.log(b)
    kept = {}

    def cluster(of, origin):
        if (of, origin) not in kept:
            n, e = w.rows * len(of), sse[list(of)].sum(0)
            l = lp(1 + n / 2, 0.04 + e / 2) - lp(1.0, 0.04) - n / 2 * math.log(2 * math.pi) + (laws[of[0]](grid) if origin else -math.log(3.0)) + math.log(3.0 / 6000)
            kept[of, origin] = float(logsumexp(l)), float(np.exp(l - logsumexp(l)) @ grid[:, 0])
        return kept[of, origin]

    gammas = (0.5, 2.0, 8.0, 32.0, 128.0) if model == "CRP" else (None,)
    states = {(g, ((0, 1),), (0,)): 1.0 / len(gammas) for g in gammas}            # (gamma, ((label, batches) of every segment), origins) -> prior
    out, last = dict(lz=[], mean=[], change=[], new=[], born=[], labels=[]), 0.0
    for t in range(w.T):
        if t:
            more = {}
            for (g, segs, o), v in states.items():
                h, i = len(segs) / (20 + t - 1), len(segs)
                tried = [o[k] for k in range(1, len(o)) if sum(n for _, n in segs[:[l for l, _ in segs].index(k)]) in laws]
                share = (1 + sum(tried)) / (2 + len(tried)) if t in laws else 0.0
                new = 1.0 if g is None else g / (g + i)
                steps = [((*segs[:-1], (segs[-1][0], segs[-1][1] + 1)), o, 1 - h), ((*segs, (len(o), 1)), (*o, 0), h * new * (1 - share)), ((*segs, (len(o), 1)), (*o, 1), h * new * share)]
                steps += [((*segs, (l, 1)), o, h * (1 - new) / i) for l, _ in segs]
                for s, q, p in steps:
                    if p:
                        more[g, s, q] = more.get((g, s, q), 0.0) + v * p
            states = more
        got = np.zeros(6)
        for (g, segs, o), v in states.items():
            z = [l for l, n in segs for _ in range(n)]
            sets = [tuple(i for i, l in enumerate(z) if l == k) for k in range(len(o))]
            l = v * math.exp(sum(cluster(s, q)[0] for s, q in zip(sets, o)))
            first = len(sets[z[-1]]) == 1
            got += l * np.array([1.0, cluster(sets[z[-1]], o[z[-1]])[1], t > 0 and segs[-1][1] == 1, first, first and o[z[-1]], len(o)])
        for k, v in zip(out, (math.log(got[0]) - last, *got[1:] / got[0])):
            out[k].append(float(v))
        last = math.log(got[0])
    return out


def t_exact() -> None:
    size = pop.Size(4000, 12000, 60000, 60000)
    for model in ("change-point", "CRP"):
        for order, levels, seed, laws in (((0, 1, 2, 0, 3), (1.0, 1.2, 0.9, 1.1), 103, {k: normal(1.05, 0.2) for k in range(1, 5)}), ((0, 0, 1, 0, 1, 2), (0.4, 2.2, 2.0), 100, {k: normal(2.1, 0.25) for k in range(1, 6)}), ((0, 1, 1, 0, 1), (0.4, 2.4), 104, {})):
            w = Line(order, levels, seed)
            want, r = answer(w, model, laws), M.run(w, model + " + T", size, FLOOR, given(laws), law=Fresh)
            gap = {k: round(float(np.abs(np.array(want[k])[1:] - np.array(getattr(r, k)).reshape(w.T, -1)[1:, 0]).max()), 4) for k in want}
            ok(f"{model} {order}{'' if laws else ', uniform births'}: every batch is the enumeration's over segments, labels and origins {gap}; P(change) up to {max(want['change'][1:]):.2f}, labels {want['labels'][-1]:.2f}", gap["lz"] < 0.03 and gap["mean"] < 0.02 and max(gap[k] for k in ("change", "new", "born")) < 0.01 and gap["labels"] < 0.03)


def t_same() -> None:
    from tools.recall_fast import filters as Q
    z = pop.Size(64, 512, 1024, 2048)
    for c in ("Ac10", "Dc0"):
        st, f = stream(c, 45), A.family(c)
        new = lambda: Q.world(st, f, A.Settings()._replace(start=z.start), 0, exact=False)
        pairs = (("SW", Q.switching(new(), "hdp", "shared", z, 0.04)), ("POP", pop.run(new(), "hdp", "shared", z, 0.04)))
        ok(f"{c}: SW and POP are the finished filters, to the last bit", all(np.array_equal(getattr(M.run(new(), a, z, 0.04), k), getattr(r, k)) for a, r in pairs for k in ("mean", "lz", "change", "new", "labels")))
        runs = {a: M.run(new(), a, z, 0.04) for a in M.ARMS}
        ok("... six different filters, the same in the first batch; uniform births hold nothing of T", len({r.mean.tobytes() for r in runs.values()}) == 6 and len({r.mean[0].tobytes() for r in runs.values()}) == 1 and all((r.born.max() > 0) == M.ARMS[a].births for a, r in runs.items()))
        steps = np.diff([0, *runs["change-point"].best])
        ok(f"... change-point never takes an old label again ({runs['change-point'].labels[-1]:.1f} labels)", (steps >= 0).all())
    st, seen = stream("Bc0", 24), []
    small = lambda most: own(M.run, MOST=most)
    M.run(Q.world(st, "B", A.Settings()._replace(start=z.start), 0, exact=False), "change-point", z, 0.04, seen=seen)
    ok(f"the cap is watched before every batch but the first, and far away here ({max(k for k, _ in seen)} labels)", len(seen) == 23 and all(v == 0 for _, v in seen) and seen[0][0] == 1)
    low = []
    small(2)(Q.world(st, "B", A.Settings()._replace(start=z.start), 0, exact=False), "change-point", z, 0.04, seen=low)
    ok("... with the limit it looks for set to 2, it finds the histories there", max(v for _, v in low) > 0.99 and low[0][1] == 0)
    # the CRP differs from v5.42's `popular` by the present label alone
    h = [cls(4) for cls in (M.Restaurant, pop.Flagged)]
    for x in h:
        x.k[:], x.cur[:], x.m[0, :3] = 3, 1, (2, 3, 4)
    lg = np.exp(h[0].lg[0])
    want = (lg[:, None] * np.stack([np.array([2, 3, 4, g]) / (9 + g) for g in M.GAMMAS])).sum(0)
    p, q = h[0].where("hdp")[0][0], h[1].where("popular")[1][0]
    ok("the restaurant's chances are equation 8 of the paper; v5.42's `popular` is the same without the present label", np.allclose(p[1, [0, 1, 2, M.MOST]], want) and p[0].sum() == 0 and np.allclose(q[:, 1, [0, 1, 2, M.MOST]], np.stack([np.array([2, 0, 4, g]) / (6 + g) for g in M.GAMMAS])))


def t_streams() -> None:
    from tools.recall_pop import streams as S46
    got = {c: stream(c) for c in S.CELLS}
    ok("15 regimes of 8 batches of 4 rows, 0 or 10 returns", all(st.Y.shape == (120, 4) for st in got.values()) and [len(st.order) - len({*st.order.tolist()}) for st in got.values()] == [0, 0, 0, 10, 10, 10])
    ok("other draws than v5.46's of the same seed", all(own(S46.make.__wrapped__, TRIAL=(SEED,), world=own(S46.world.__wrapped__, TRIAL=(SEED,)))(S46.Unit(c, SEED), False, KNOWN + "_46").digest != got[c].digest for c in ("Bc0", "Dc10")) and S.TAG != S46.TAG)
    ok("the same stream with and without the folder", S.make(S.Unit("Bc10", SEED)).digest == got["Bc10"].digest)
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Bc10", 51100))) and refused(lambda: S.make(S.Unit("Bc10", 51100), True)))
    real = S.units(True)
    ok("40 test streams in 6 cells, all different, in the study's block", len(real) == len({*real}) == 240 and all(51000 <= s <= 51399 for _, s in real))


def t_words() -> None:
    """Made-up intervals alone."""
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=40, below=0, sd=0.1)
    mean = {(n.cells, n.arm, n.rival): g(1.0, 0.02) for _, v in X.STEPS for n in v}
    mean.update({(X.NEW, a, b): g(0.9, 0.05) for a, b in zip(X.BORN, X.PLAIN)})
    old, new, rold, rnew = (X.OLD, "POP", "change-point + T"), (X.NEW, "POP", "change-point + T"), (X.OLD, "POP", "CRP + T"), (X.NEW, "POP", "CRP + T")
    mean[old] = g(0.9, 0.04)
    table = {(c, a, b): v for (cells, a, b), v in mean.items() for c in cells}

    def read(means=(), cells=()):
        m, t = {**mean, **dict(means)}, {**table, **dict(cells)}
        return *X.claims(t, m), *X.kill(t, m), *X.transitions(t, m)
    n, said, k, kills, rows, free, way = read()
    ok("all hold: three claims, no kill rule, both groups undecided and inside, the choice does not matter; on the mean over the families", n == 3 and not any(k) and rows == {"ten returns": ("UNDECIDED", True), "no returns": ("UNDECIDED", True)} and free and "does not matter here, within 3 %" in way and all(X.MEAN in v for v in (said, way)) and "5 % or more" in said)
    ok("the size of 5 % is shown only with the upper end at most 0.95", "5 % itself is shown" in said and "5 % itself is not shown, it is an estimate" in read({old: g(0.94, 0.03)})[1] and read({old: g(0.94, 0.03)})[0] == 3)
    n, _, k, _, rows, free, way = read({rold: g(0.985, 0.01), rnew: g(0.99, 0.01)})
    ok("better AND inside 3 %: both are said", n == 3 and rows["ten returns"] == ("BETTER", True) and rows["no returns"][1] and free and "no claim of a gain" not in way and "With ten returns: BETTER, inside" in way)
    *_, rows, free, way = read({rold: g(0.9, 0.02)})
    ok("better and outside: the choice matters", rows["ten returns"] == ("BETTER", False) and not free and "it may not be said" in way)
    n, said, k, kills, rows, free, way = read({rold: g(0.999, 0.003), rnew: g(1.0, 0.003)}, {("Bc10", "POP", "CRP + T"): g(1.05, 0.006)})
    ok("one cell wholly above 1.03 under two tight means: claim 3 falls, and it may not be said that the choice does not matter", n == 2 and k == [False, False, True] and rows["ten returns"][1] and rows["no returns"][1] and not free and "Bc10" in way and "it may not be said" in way and "prefers neither" in kills)
    none = {(X.NEW, a, b): g(0.99, 0.03) for a, b in zip(X.BORN, X.PLAIN)}
    n, said, k, kills, *_ = read({**none, rnew: g(1.1, 0.02)})
    ok("T shown nowhere: it is dropped, and K3 chooses nothing", n == 0 and k == [True, False, True] and "the population law is dropped.  K2" in kills and "nothing is chosen" in kills and "takes the place" not in kills and "NOT SHOWN" in said)
    n, _, k, kills, *_ = read({rnew: g(1.1, 0.02)})
    ok("POP worse, T shown in the CRP: the CRP takes its place, without claim 2", n == 2 and k == [False, False, True] and "takes the place of POP" in kills and "not carried over" in kills and "test of its own" in kills)
    one = {(X.NEW, "CRP + T", "CRP"): g(0.99, 0.03)}
    _, _, k, kills, *_ = read({**one, rnew: g(1.1, 0.02)})
    ok("POP worse, T not shown in the CRP: neither is preferred, and the models where it is shown are named", k == [True, False, True] and "takes the place" not in kills and "prefers neither" in kills and "shown in CRP + T.  DECISION: the paper names the models in which it is shown, change-point + T, POP" in kills)
    a, b = read({old: g(0.96, 0.02)}), read({new: g(1.02, 0.03)})
    ok("claim 2 not shown, by size or by a loss: nothing is called absent", all(v[0] == 1 and v[2] == [False, True, False] and "that it adds nothing is not shown either" in v[3] for v in (a, b)))
    ok("nothing there: no claim, no reading", X.claims({}, {})[0] == 0 and X.kill({}, {})[0] == [None] * 3 and X.transitions({}, {})[1] is None)
    ok("harm names every place", "WORSE at 1 of 2 places: Bc0 / CRP 1.20" in X.harm({("Bc0", "CRP"): g(1.2, 0.1), ("Bc0", "SW"): g(1.0, 0.1)}))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s48/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported"))
    ok("the key covers the filters, the queue and the runner that it borrows", {"tools/recall_pop/pop.py", "tools/recall_pop/streams.py", "tools/recall_switch/switch.py", "tools/recall_queue/queue.c", "tools/recall_noise/filters.py", "tools/recall_direct/run_v543.py"} <= {*V.USED} and "tools/recall_rivals/models.py" in V.RUNS)
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v548_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 51325\n")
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
    groups = [g for g in (X.NEW, X.OLD) if {*g} <= {c for c, _ in logs}]
    ok(f"... and the means over the families, {len(groups)} groups of cells", all(abs(math.exp(np.mean([np.mean(logs[c, a]) - np.mean(logs[c, b]) for c in g])) - rep["means"][f"{'+'.join(g)} | {a} | {b}"]["ratio"]) < 1e-9 for g in groups for a, b in X.PAIRS))
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first four lines are the claims, the kill rules, the transitions and the harm", all(k in text[2 * i] for i, k in enumerate(("CLAIMS", "KILL", "TRANSITIONS", "HARM"))))


TESTS = dict(exact=t_exact, same=t_same, streams=t_streams, words=t_words, runner=t_runner)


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
