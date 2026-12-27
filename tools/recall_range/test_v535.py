"""Checks of v5.35 (docs/notes/v535_spec.md).  Run from the repository root:

    python -m tools.recall_range.test_v535 [t_cells ...]

On development streams and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one that refuses the
study's numbers, so that it holds with streams.py broken too.  The filter and the laws are v5.33's and are held by its own checks; here: that they are called as they are."""
from __future__ import annotations

import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from tools.recall_apart import arms as A33
from tools.recall_apart import filters as F33
from tools.recall_apart import streams as S33
from tools.recall_multi import jump as J24
from tools.recall_prior import filters as F2
from tools.recall_several import filters as F5
from tools.recall_several import streams as S5

from . import arms as A
from . import readings as X
from . import report as T
from . import run_v535 as V
from . import scores as C
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(35000, 35300)}, []                # written out: not what streams.py says
TRUE_RNG = np.random.default_rng


def watched(key=None):
    """numpy's generator without the study's seeds."""
    if key is not None and any(int(v) in STUDY for v in np.atleast_1d(key).ravel()):
        ASKED.append(key)
        raise SystemExit("a generator was asked for a stream of the study by a check")
    return TRUE_RNG(key)


np.random.default_rng = watched
os.environ[S.CHECKS] = "1"


def ok(what: str, holds) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {what}", flush=True)
    if not holds:
        raise AssertionError(what)


def refused(f, *words) -> bool:
    try:
        f()
    except SystemExit as e:
        return all(w in str(e) for w in words)
    return False


near = lambda a, b, tol=1e-9: np.shape(a) == np.shape(b) and float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) < tol
SMALL = F5.Settings(stay=512, jump=128, start=512, floor=32)
stream = lambda cell, batches=0: S5.cut(S.make(S.Unit(cell, 35900)), batches)


# ------------------------------------------------------------------------------------------------------------ streams
def t_cells():
    u = S.units(True)
    count = {c: [v.seed for v in u if v.cell == c] for c in S.CELLS}
    ok("13 cells of 24 streams, those with five parameters the same ones, all in the block that was searched", len(u) == 312 and [len(v) for v in count.values()] == [24] * 13 and {v.seed for v in u} <= STUDY
       and all((count[c] == [*range(35000, 35024)]) == (v.d == 5) for c, v in S.CELLS.items()) and count["P2"] == [*range(35100, 35124)] and count["P1"] == count["C4"] == [*range(35200, 35224)])
    base = S.CELLS["BASE"]
    ok("every cell of the question differs from the base in one factor", all(sum(a != b for a, b in zip(S.CELLS[c], base)) == 1 for v in X.SEQUENCES.values() for c in v[1:]) and all(v[0] == "BASE" for v in X.SEQUENCES.values()))
    of = dict(rows="rows", offset="offset", parameters="d")
    ok("... by the value that the report prints", all(float(v) == getattr(S.CELLS[c], of[f]) for f, seq in X.SEQUENCES.items() for c, v in zip(seq, X.VALUES[f])))
    ok("the rows come first, then the offsets, then the parameters", [v.cell for v in u[::24]] == ["BASE", "R10", "R4", "R2", "K0.5", "K1", "K2", "K4", "K8", "P2", "P1", "N4", "C4"])
    for v in (S.Unit("BASE", 35000), S.Unit("P1", 35299)):
        ok(f"{v.name} is refused to development and, while checks run, to the study", refused(lambda: S.make(v), "by the study alone") and refused(lambda: S.make(v, True), "while the checks run"))
    ok("development has its own numbers only", refused(lambda: S.make(S.Unit("BASE", 33000)), "not a stream") and refused(lambda: S.make(S.Unit("K3", 35900)), "not a stream"))


def t_streams():
    """One stream under several conditions."""
    b = stream("BASE")
    seg, same = b.info["segments"], lambda x, y, n: (x.X == y.X[:, :n]).all() and (x.theta == y.theta).all() and (x.Y == y.Y[:, :n]).all()
    levels = [o for _, _, o in seg]
    ok("15 regimes of 10 batches, 5 levels three times, never the same twice running, a level has one theta", b.X.shape == (150, 20, 8) and [v[:2] for v in seg] == [(10 * k, 10) for k in range(15)] and sorted(levels) == sorted([*range(5)] * 3)
       and all(x != y for x, y in zip(levels, levels[1:])) and len({v.tobytes() for v in b.theta}) == 5)
    ok("noise of sd 0.2 on the truth", abs((b.Y - b.info["clean"]).std() - 0.2) < 0.01 and near(b.info["clean"][77], b.info["truth"](b.X[77], b.theta[77])))
    for c, n in (("R10", 10), ("R4", 4), ("R2", 2), ("N4", 4)):
        ok(f"{c}: the first {n} rows of the base's batches", stream(c).X.shape[1] == n and same(stream(c), b, n))
    rule = lambda st: np.array([max(0.04, S5.S.noise_rule(st.fam, x, y, 0.2)) for x, y in zip(st.X, st.Y)])
    ok(f"the noise rule from the batch's own rows: {b.s2.mean():.3f}, with 4 rows {stream('R4').s2.mean():.3f}", near(b.s2, rule(b)) and near(stream("R4").s2, rule(stream("R4"))) and stream("R4").s2.mean() < 0.045)
    square = lambda st: np.mean([((st.info["clean"][a:a + n] - np.array([st.fam.ysim(x, st.theta[a])[0] for x in st.X[a:a + n]])) ** 2).mean() for a, n, _ in st.info["segments"]])
    ok(f"N4 is told one number, {stream('N4').s2[0]:.3f}; from the base's rows {0.04 + square(b):.3f}", len({*stream("N4").s2}) == 1 and abs(stream("N4").s2[0] / (0.04 + square(b)) - 1) < 0.1)
    p, q, r = stream("P2"), stream("P1"), stream("C4")
    ok("2 and 1 parameters; C4 is P1 with 4 rows", p.d == 2 and q.d == r.d == 1 and p.X.shape == q.X.shape == (150, 20, 8) and same(r, q, 4))
    for st in (b, p, q):
        x = S5.Truth("C", st.d, 35900).X
        tilt = max(np.abs(st.fam.jacobian(x, th[None])[0].T @ (st.info["truth"](x, th) - st.fam.ysim(x, th)[0]) / len(x)).max() for th in np.unique(st.theta, axis=0))
        ok(f"{st.d} parameters: the error is orthogonal to the simulator's tangent ({tilt:.0e})", tilt < 1e-9)


def t_offset():
    """A return is exactly k local reference posterior sd away from the visit before, by a covariance worked out here; what does not depend on k is the base's."""
    b = stream("BASE")
    seg = b.info["segments"]
    for c, k in (("K1", 1.0), ("K8", 8.0)):
        st = stream(c)
        got, last, step = [], {}, []
        for a, n, o in seg:
            th = st.theta[a]
            if o in last:
                was, first = last[o]
                f = lambda t: st.fam.ysim(b.X[first:first + n].reshape(-1, 8), t)[0]
                J = np.stack([(f(was + e) - f(was - e)) / 2e-5 for e in 1e-5 * np.eye(5)], 1)
                x = b.info["truth"].X
                v = 0.04 + ((b.info["truth"](x, was) - st.fam.ysim(x, was)[0]) ** 2).mean()
                got.append(math.sqrt((th - was) @ (J.T @ J / v) @ (th - was)))
                step.append(np.abs(th - was).max())
            else:
                got_first = near(th, b.theta[a], 1e-15)
                ok(f"{c}: level {o} starts at the base's theta", got_first)
            last[o] = th, a
        ok(f"... ten returns, {min(got):.4f} to {max(got):.4f} sd from the visit before; coordinates move by up to {min(step):.2f} to {max(step):.2f}", len(got) == 10 and near(np.array(got), np.full(10, k), 1e-3 * k) and near(step, st.info["steps"], 1e-12))
        ok("... the base's inputs, order and noise", (st.X == b.X).all() and st.info["segments"] == seg and near(st.Y - st.info["clean"], b.Y - b.info["clean"], 1e-12))
        ok("... theta stays inside, away from the other levels and identified", st.theta.min() >= 0.2 and st.theta.max() <= 2.8 and all(np.abs(st.theta[x[0]] - st.theta[y[0]]).max() >= 0.15 for x, y in itertools.combinations(seg, 2) if x[2] != y[2])
           and all(S.identified(st.info["truth"], st.theta[a]) for a, _, _ in seg[-3:]))
    st, u = stream("K1"), []
    for i, (a, _, o) in enumerate(seg):
        if o in [v[2] for v in seg[:i]]:
            was = seg[max(j for j in range(i) if seg[j][2] == o)][0]
            u.append(np.linalg.solve(S.factor(b.info["truth"], st.theta[was], b.X[was:was + 10].reshape(-1, 8)), st.theta[a] - st.theta[was]))
    G = np.array(u) @ np.array(u).T
    ok(f"ten unit directions, all different: cosines up to {np.abs(G - np.eye(10)).max():.2f}", near(np.diag(G), np.ones(10), 1e-6) and np.abs(G - np.eye(10)).max() < 0.99)
    keep, S.identified = S.identified, lambda truth, th: False
    try:
        drawn = dict(directions=0)
        ok("40 directions, then none", S.moved(b.info["truth"], b.theta[0], b.X[:10].reshape(-1, 8), 1.0, [], TRUE_RNG(1), drawn) is None and drawn["directions"] == 40)
    finally:
        S.identified = keep


def t_sd():
    """V against posteriors worked out on a grid: one parameter, the rows of one visit."""
    st = stream("P1")
    truth, x, r = st.info["truth"], np.linspace(0.0, 3.0, 6001), TRUE_RNG(4)
    for rows in (20, 4):
        out = []
        for a, _, _ in 4 * st.info["segments"]:
            th, X_ = st.theta[a], r.random((10 * rows, 8))
            v = 0.04 + ((truth(truth.X, th) - st.fam.ysim(truth.X, th)[0]) ** 2).mean()
            y = st.fam.ysim(X_, th)[0] + math.sqrt(v) * r.standard_normal(len(X_))
            l = -0.5 * ((y[None] - st.fam.ysim(X_, x[:, None])) ** 2).sum(1) / v
            w = np.exp(l - l.max()) * (np.abs(x - x[l.argmax()]) < 0.5)
            w /= w.sum()
            out.append(math.sqrt(w @ (x - w @ x) ** 2) / float(S.factor(truth, th, X_)[0, 0]))
        ok(f"{rows} rows: sd on the grid / ours {np.mean(out):.2f} on average over {len(out)} visits, {min(out):.2f} to {max(out):.2f}", abs(np.mean(out) - 1) < 0.1 and np.median(np.abs(np.array(out) - 1)) < 0.2)
    b = stream("BASE")
    L = lambda n: S.factor(b.info["truth"], b.theta[0], b.X[:10, :n].reshape(-1, 8))
    size = lambda M: float(np.linalg.det(M)) ** 0.2
    ok(f"the sd goes as 1 / sqrt(rows): {size(L(5)) / size(L(20)):.2f} for a quarter of them", abs(size(L(5)) / size(L(20)) - 2.0) < 0.3)


def t_identified():
    """The margin is v5.33's."""
    w, truth, r = S33.World(35901), S5.Truth("C", 5, 35901), TRUE_RNG(3)
    pairs = [(S33.margin(w, w.version(0), th), S.margin(truth, th)) for th in r.uniform(0.2, 2.8, (6, 5))]
    ok("the least gap of a competing basin: " + ", ".join(f"{a:.3f} {b:.3f}" for a, b in pairs), all(abs(a - b) < 0.01 or min(a, b) > 0.3 for a, b in pairs) and sum(a < 0.2 for a, _ in pairs) >= 2)
    keep, S.margin = S.margin, lambda truth, th: 0.19
    try:
        sound = [th for th in r.uniform(0.2, 2.8, (60, 5)) if truth.sound(th, True)][0]
        ok("a gap of 19 % is refused", not S.identified(truth, sound))
        S.margin = lambda truth, th: 0.21
        ok("... of 21 % not, unless the older check fails", S.identified(truth, sound) and not all(S.identified(truth, th) for th in r.uniform(0.2, 2.8, (30, 5))))
    finally:
        S.margin = keep


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        for f, text in {"a/ours_BASE_35050.json": "{}", "b/x.py": "seed = 35288", "c/y.json": '{"unit": ["K1", 35205]}', "d/n.md": "stream seeds 35200 to 35223", "e/z.py": "seed = 34000; n = 35300", "f/w.py": "seed = 35949", "figs/recall/s34/q.json": '{"seed": 35100}',
                        "figs/recall/s34/ours_35101.json": "{}", "figs/recall/s35/ours_35100.json": "{}"}.items():
            Path(d, f).parent.mkdir(parents=True, exist_ok=True)
            Path(d, f).write_text(text)
        r = U.used(d)
        ok("a name, code and a record are found, a note is named, other numbers are not, the study's own folder is left out",
           sorted(v.split(":")[0] for v in r["used"]) == ["a/ours_BASE_35050.json", "b/x.py", "c/y.json", "f/w.py", "figs/recall/s34/ours_35101.json", "figs/recall/s34/q.json"] and [v.split(":")[0] for v in r["named"]] == ["d/n.md"])


# ------------------------------------------------------------------------------------------------------------ arms
def t_arms():
    """v5.33's rule and references as they are, with the same tries, and blind."""
    st = stream("R2", 40)
    r = A.several(st, S.Unit("R2", 35900), SMALL, {})
    ok("four arms, two ordinary and two large runs each, random numbers of their own", list(r["runs"]) == list(r["large"]) == ["reset", "pooled", "theta", "mix"] and all(len({json.dumps(v["theta"][0]) for v in r["runs"][k] + r["large"][k]}) == 4 for k in A.ARMS))
    ok("`theta` is v5.33's filter with rho = 0, the references its own", all(r["runs"][k][n]["theta"] == A33.one(st, k, SMALL, n).mean.tolist() for k in A.ARMS for n in (0, 1)) and r["runs"]["theta"][0]["theta"] == F33.run(st, 0.0, SMALL, 0).mean.tolist())
    ok("`mix` is v5.33's: 1/4 uniform, 1/4 pooled, 1/2 stored, theta's evidence", r["runs"]["mix"][1]["theta"] == F33.run(st, 0.0, SMALL, 1, broad=True).mean.tolist() and all({"label", "changes"} <= {*r["runs"][k][0]} for k in A.LAWS))
    keep, F33.tries = F33.tries, lambda a, t: a.jump
    try:
        ok("... which with v5.32's places is v5.32's `reset` and `pooled`", all(near(A33.one(st, k, SMALL, 0).mean, F2.run(F2.Several(st, SMALL, 0), k, equal=False).mean, 1e-12) for k in ("reset", "pooled")))
    finally:
        F33.tries = keep
    ok("... and `theta`, `mix` are its `ours`, `both`", all(near(F33.run(st, 0.0, SMALL, 0, extra=False, broad=b).mean, F2.run(F2.Several(st, SMALL, 0), k).mean, 1e-10) for k, b in (("ours", False), ("both", True))))
    ok("large runs where the specification has them", A.MANY == dict(BASE=A.ARMS, R10=A.ARMS, R4=A.ARMS, R2=A.ARMS, K8=A.ARMS)
       and list(A.several(S5.cut(stream("R10"), 3), S.Unit("R10", 35900), SMALL, {})["large"]) == list(A.ARMS) and A.several(S5.cut(stream("K1"), 3), S.Unit("K1", 35900), SMALL, {})["large"] == {})
    ok("large means four times", A.LARGE == dict(stay=4 * 4096, jump=4 * 512, start=4 * 4096, floor=4 * 256))
    for cell in ("K8", "C4", "N4"):
        v = stream(cell, 45)
        blind = replace(v, theta=np.full_like(v.theta, np.nan), order=None, info={})
        ok(f"{cell}: no arm looks at a truth", all((A33.one(v, k, SMALL, 0).mean == A33.one(blind, k, SMALL, 0).mean).all() for k in A.ARMS))
    seen, guided = [], J24.guided

    def spy(like, t, n, rng, *more):
        seen.append((t, n))
        return guided(like, t, n, rng, *more)
    keep = F33.guided, F2.guided
    F33.guided = F2.guided = spy
    try:
        for k in A.ARMS:
            seen.clear()
            clouds = [len(v) for v in A33.one(st, k, SMALL, 0).stored]
            ok(f"{k}: the same tries, a function of the batch number, {clouds[-1]} clouds at the end", clouds[-1] >= 1 and all(n + 256 * clouds[t] * (k in A.LAWS) == (128 + 512 * min(24, t // 4) if t else 512) for t, n in seen))
    finally:
        F33.guided, F2.guided = keep


# ------------------------------------------------------------------------------------------------------------ scores and readings
SEG = [(0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 2), (16, 4, 1)]


def t_scores():
    truth = np.repeat([[0.5, 0.5], [1.4, 1.4], [0.5, 0.5], [2.2, 2.2], [1.4, 1.4]], 4, 0)
    e = np.zeros((20, 1))
    e[8], e[9], e[4], e[11], e[17], e[0] = 0.3, 0.1, 0.5, 0.2, 0.4, 0.6
    got, two = C.errors([truth + e, truth - 2 * e], truth, SEG), 2.5
    want = dict(RET=(0.09 + 0.01 + 0.16) / 4, LATE=0.04 / 4, FIRST=0.25 / 4, ALL=(0.09 + 0.01 + 0.16 + 0.04 + 0.25 + 0.36) / 20)
    ok("RMSE over the batches of every score, the squared errors of the repetitions averaged", list(got) == list(want) and all(abs(got[k] - math.sqrt(two * v)) < 1e-12 for k, v in want.items()))
    ok("batch by batch after a return", near(C.curve([truth + e, truth - 2 * e], truth, SEG), [math.sqrt(two * v / 2) for v in (0.09, 0.01 + 0.16, 0.0, 0.04)], 1e-12))


def t_readings():
    ours, theirs = [0.5, 0.6, 0.5, 0.45], [1.0, 1.1, 1.0, 1.0]
    g, v = X.ratio(ours, theirs), np.log(np.array(ours) / theirs)
    half = lambda q: q * v.std(ddof=1) / 2
    ok("the first arm's errors over the second's; 95 % for harm, 1 - 0.05 / 3 for gain", abs(g["ratio"] - math.exp(v.mean())) < 1e-12 and abs(g["high"] - math.exp(v.mean() + half(3.18244630528))) < 1e-9 and abs(g["low"] - math.exp(v.mean() - half(3.18244630528))) < 1e-9
       and abs(g["gain"] - math.exp(v.mean() + half(4.85673))) < 1e-4 and g["below"] == 4)
    up, flat, wide = X.ratio(theirs, ours), X.ratio([1.0, 1.2, 0.8, 1.1], [1.0] * 4), dict(gain=1.02, high=0.99, low=0.7)
    ok("BETTER only by the adjusted interval, HARM by the plain one", X.gained(g) == X.BETTER and X.gained(wide) == X.OPEN and X.harmed(up) == X.WORSE and X.harmed(flat) == X.OPEN and X.gained(up) == X.OPEN and X.gained(X.ratio([], [])) == X.harmed(X.ratio([1.0], [1.0])) == X.NOTHING)
    ok("the same word with large runs, else WITHHELD", X.both(X.gained, g, g) == X.BETTER and X.both(X.gained, g, flat) == X.both(X.gained, flat, g) == X.both(X.harmed, up, flat) == X.WITHHELD and X.both(X.gained, g) == X.BETTER)
    ok("a loss above 10 % is bounded by both kinds of runs", X.bounded(dict(high=1.10)) and not X.bounded(dict(high=1.11)) and not X.bounded(dict(high=1.0), dict(high=1.2)) and not X.bounded(dict(high=math.nan)))
    B, N, W_ = X.BETTER, X.OPEN, X.WITHHELD
    seq = dict(rows=("BASE", "R10", "R4", "R2"), offset=("BASE", "K0.5", "K1", "K2", "K4", "K8"), parameters=("BASE", "P2", "P1"))
    ok("the orders are the specification's", X.SEQUENCES == seq)
    ok("a range ends at the first cell that is not BETTER, whatever comes later", all(X.reach(dict(zip(seq["rows"], w)), "rows") == (lambda n: (list(seq["rows"][:n]), None if n == 4 else seq["rows"][n]))(next((i for i, x in enumerate(w) if x != B), 4)) for w in itertools.product((B, N, W_), repeat=4)))
    cells = [*dict.fromkeys(c for v in seq.values() for c in v)]

    def ask(gain={}, harm={}, safe=(), bare=("K0.5", "K1"), law="theta"):
        out = X.answers(law, {(r, c): gain.get((r, c), B) for r in X.RIVALS for c in cells}, {(r, c, s): harm.get((r, c, s), N) for r in X.RIVALS for c in cells for s in X.HARMED}, {(r, c, s): (r, c, s) in safe for r in X.RIVALS for c in cells for s in X.HARMED}, dict(reset=bare, pooled=cells))
        return {k.replace(f"`{law}`, ", ""): v for k, v in out.items()}
    a = ask()
    ok("eight questions; a range without an end says so", list(a) == ["Q1, rows", "Q1, offset", "Q1, parameters", "Q2, rows", "Q2, offset", "Q2, parameters", "Q3, against `reset`", "Q3, against `pooled`"] and a["Q1, rows"][0] == "20, 10, 4, 2 of 20, 10, 4, 2" and "end of the range was not found" in a["Q1, rows"][1]
       and "borrowing nothing" in a["Q1, rows"][1] and "one pooled prior" in a["Q2, rows"][1])
    ok("the law that is asked about is the one that is named", (lambda b: all("`theta`" not in v[1] for v in b.values()) and all("`mix`" in b[k][1] for k in ("Q1, rows", "Q2, offset", "Q3, against `reset`")))(ask(harm={("reset", "K8", "RET"): X.WORSE}, law="mix")))
    said = a["Q1, offset"][1].split("  ")
    ok("... what has ordinary runs alone has a sentence of its own, with the mark in it", "at 0.5, 1 local reference posterior sd of offset (ordinary runs alone)" in said[2] and "at 0, 2, 4, 8 local" in said[0] and "alone" not in said[0] and "alone" not in a["Q1, rows"][1] and "2 rows a batch (ordinary runs alone)" in a["Q2, rows"][1])
    ok("... and every sentence about 8 sd is followed by the fixed one, no other", [v == X.FAR for v in said[:3]] == [False, True, False] and said.count(X.FAR) == 1)
    ok("... and Q2 of `mix`, alone, says that it does not isolate recognition", all((X.UNEQUAL in v[1]) == (law == "mix" and k.startswith("Q2")) for law in A.LAWS for gain in ({}, {("pooled", "BASE"): N}) for k, v in ask(gain, law=law).items()))
    b = ask({("reset", "R4"): N})["Q1, rows"]
    ok("4 rows undecided, 2 BETTER: 20 and 10 are claimed, 2 is not, and the text says so", b[0] == "20, 10 of 20, 10, 4, 2" and "The claim ends before 4" in b[1] and "not a proof" in b[1] and "Beyond it nothing is claimed, although the interval at 2 lies below 1" in b[1])
    b = ask({("reset", "R10"): W_, ("pooled", "BASE"): N})
    ok("withheld: nothing is said; no base, no range of any factor", "ordinary and large runs disagree there, so nothing is said" in b["Q1, rows"][1] and "not a proof" not in b["Q1, rows"][1] and all(b[f"Q2, {f}"][0] == "NO RANGE" for f in seq) and all(b[f"Q1, {f}"][0].startswith(("20 of", "0, 0.5", "5, 2")) for f in seq))
    h = ask(harm={("reset", "K8", "RET"): X.WORSE, ("reset", "K2", "RET"): X.WORSE, ("reset", "R2", "ALL"): X.WORSE, ("pooled", "P1", "FIRST"): X.WORSE, ("pooled", "R4", "RET"): W_}, safe={("reset", "BASE", "RET")})
    r, p = h["Q3, against `reset`"], h["Q3, against `pooled`"]
    sd = "local reference posterior sd of offset"
    ok("harm: every flagged value and score is listed, and nothing between them", r[0] == f"HARM at these tested values: RET: {sd} 2, 8. ALL: rows a batch 2. {X.FAR}" and f"HARM in the first two batches of returns at these tested values: {sd} 2, 8.  The error of `theta` is larger there.  {X.FAR}" in r[1]
       and "HARM in all batches at these tested values: rows a batch 2." in r[1] and not any(w in v for v in r for w in ("starts", "from 2")))
    ok("... harm elsewhere with RET withheld is called that", p[0] == "harm detected elsewhere, RET unresolved (rows a batch 4). HARM at these tested values: FIRST: by ordinary runs alone, parameters 1" and "nothing is said about these tested values (ordinary runs alone): rows a batch 4." in p[1])
    b = ask(harm={("reset", "K1", "RET"): X.WORSE, ("reset", "R4", "RET"): W_, ("reset", "R2", "RET"): X.WORSE})["Q3, against `reset`"][0]
    ok("... also beside harm on RET, and the mark is in the list", b == f"HARM at these tested values: RET: rows a batch 2 and, by ordinary runs alone, {sd} 1. RET unresolved: rows a batch 4")
    ok("... what is not bounded is said, and the bound is a pointwise one of the mean ratio", "the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base." in r[1] and "is not bounded at a 10 % loss either, at these tested values: rows a batch 10, 4, 2;" in r[1]
       and "not bounded at a 10 % loss either, at these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1." in r[1] and ask()["Q3, against `reset`"][0] == "HARM NOT SHOWN" and ask(harm={("reset", "K8", "RET"): W_})["Q3, against `reset`"][0].startswith("SOME CELLS SAY NOTHING"))
    ok("... and no reading anywhere is no all-clear either", ask(harm={(r, c, s): X.NOTHING for r in X.RIVALS for c in cells for s in X.HARMED})["Q3, against `pooled`"][0] == X.NOTHING)


# ------------------------------------------------------------------------------------------------------------ report and runner
SIZE = {**{c: 0.3 for c in ("BASE", "R10", "K0.5", "K1", "K2", "P2")}, "R4": 0.6, "R2": 1.0, "K4": 0.7, "K8": 1.5, "P1": 1.0, "N4": 0.5, "C4": 0.8}                    # `theta` / reset at returns
BROAD = {**SIZE, "R4": 1.0, "K8": 0.8}                      # `mix` / reset


def records(out, only: str = "", noisy: float = 1.0) -> dict:
    """A folder with made-up records of a development launch."""
    m = dict(V.basis({"streams": "6", **({"cells": only} if only else {})}, False), commit="0" * 40, beside={})
    V.write_json(Path(out) / "manifest.json", m)
    truth = np.repeat([[0.5 * o + 0.3] for _, _, o in SEG], 4, 0)
    back = np.isin(np.arange(20), [8, 9, 16, 17])[:, None]
    for name, u in V.jobs("ours", m["plan"]).items():
        r = TRUE_RNG([u.seed, *map(ord, u.cell)])

        def one(arm: str, factor: float = 1.0) -> dict:
            size = (0.8 if arm == "pooled" else 1.0) * np.where(back & (arm in A.LAWS), (BROAD if arm == "mix" else SIZE)[u.cell] * factor, 1.0)
            return dict(theta=(truth + 0.1 * size * np.exp(0.03 * r.standard_normal((20, 1)))).tolist(), recorded=5, closures=[], clouds=2, seconds=1.0, brier=0.1, label=[["first", False], ["first", arm == "theta"]] if arm in A.LAWS else None,
                        changes=[["first", [0.0, 0.1, 0.8, None], [0.0, 0.0, 0.9, None]], ["return", [0.7 if arm == "theta" else 0.6, 0.1, 0.1, None], [0.9, 0.0, 0.1, None]]] if arm in A.LAWS else None)
        facts = dict(drawn=dict(levels=9, refused=2, directions=12, again=2 * (u == ("K4", 35903))), steps=([0.1, 0.2, 0.4] if u != ("K8", 35901) else [0.1, 0.149, 0.15]) if u.cell[0] == "K" else [], s2=0.06, variance=0.12, audit=dict(ambiguous=0.0, gain=0.0) if S.CELLS[u.cell].rows == 20 else None)
        V.write_json(Path(out) / f"{name}.json", dict(unit=list(u), digest=u.name, truth=truth.tolist(), segments=[list(v) for v in SEG], runs={a: [one(a), one(a)] for a in A.ARMS},
                                                      large={a: [one(a, noisy if u.cell == "R10" else 1.0)] * 2 for a in A.MANY.get(u.cell, ())}, facts=facts, name=name, manifest=m["key"], version=V.VERSION, job_seconds=1.0))
    return m


def t_report():
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d), {"tools/recall_range/report.py": "x"})
        md, a, q = r["markdown"], r["answers"], r["comparisons"]
        ok("the ratio has `theta` on top", abs(q["theta | reset | K8 | RET"]["ordinary"]["ratio"] - 1.5) < 0.05 and abs(q["theta | pooled | BASE | RET"]["ordinary"]["ratio"] - 0.375) < 0.02 and abs(q["theta | reset | R4 | RET"]["large"]["ratio"] - 0.6) < 0.03 and q["theta | reset | K1 | RET"]["large"] is None and q["theta | pooled | P2 | RET"]["large"] is None)
        ok("the ranges and the harm that were put in", a["`theta`, Q1, rows"][0] == "20, 10, 4 of 20, 10, 4, 2" and a["`theta`, Q1, offset"][0] == "0, 0.5, 1, 2, 4 of 0, 0.5, 1, 2, 4, 8" and a["`theta`, Q1, parameters"][0] == "5, 2 of 5, 2, 1" and a["`theta`, Q3, against `reset`"][0].startswith("HARM at these tested values: RET: local reference posterior sd of offset 8. "))
        ok("... and those of `mix`, by themselves", a["`mix`, Q1, rows"][0] == "20, 10 of 20, 10, 4, 2" and a["`mix`, Q1, offset"][0].startswith("0, 0.5, 1, 2, 4, 8 of") and "RET" not in a["`mix`, Q3, against `reset`"][0] and "`mix`" in a["`mix`, Q1, rows"][1] and len(a) == 16 and abs(q["mix | reset | R4 | RET"]["ordinary"]["ratio"] - 1.0) < 0.05)
        ok("curves: a table for each factor with every value, the figure, the change against the base", all(f"## {w}" in md for w in ("Rows a batch", "Local reference posterior sd of offset", "Parameters")) and (Path(d) / "curves.png").stat().st_size > 20000 and "| 8 | " in md and "/ the base's" in md)
        line = next(v for v in md.splitlines() if v.startswith("| 4 | ")).split(" | ")
        ok(f"... 4 rows: {line[-2]} streams, against the base {line[-1]}", line[-2] == "6 of 6" and line[-1].startswith(("1.9", "2.0")))
        ok("what must stand there", all(w in md for w in ("66 comparisons for each law", "about 1.7 would be called HARM by chance for each law, at most", X.FAR, "11 of 18", "2, in 1 of 6 streams", "0, in 0 of 6 streams", "too sure of every batch", "measures that replacement at 4 rows and nothing else", "unadjusted on purpose", "No word compares the two", "`mix` / `theta`, no word", "What may not be said", "Two cells beside the question, no word", "4 rows, residual variance told", "owner's decision", "Changed since the launch", "DEVELOPMENT, no result")))
        word = lambda k: {w for w in ("gain", "harm", "bounded") if w in q[k]}
        ok("report.json has words where the specification gives one: gain up to the end of a range, harm on RET, FIRST, ALL in the cells of the question", word("theta | reset | R2 | RET") == {"gain", "harm", "bounded"} == word("mix | reset | R4 | RET") and word("mix | reset | R2 | RET") == {"harm", "bounded"} == word("theta | reset | BASE | ALL")
           and all(not word(k) and v["diagnostic"] for k, v in q.items() if "LATE" in k or "N4" in k or "C4" in k) and all(not v["diagnostic"] for k, v in q.items() if not ("LATE" in k or "N4" in k or "C4" in k)))
        g = q["theta | reset | R4 | RET"]
        ok("the table has the adjusted upper ends", f"| {g['ordinary']['gain']:.3f}; {g['large']['gain']:.3f} | 6 of 6 |" in md and g["ordinary"]["gain"] > g["ordinary"]["high"])
        w = r["cells"]["K8"]["recognised"]["theta"]
        ok("what `theta` recognises: the right level after one and two batches, false returns", near(w["right"], [0.7, 0.9], 1e-12) and near(w["new"], [0.8, 0.9], 1e-12) and w["false"] == [12, 24] and r["cells"]["K8"]["recognised"]["mix"]["false"] == [0, 24] and "12 of 24" in md and near(r["cells"]["K8"]["recognised"]["mix"]["right"], [0.6, 0.9], 1e-12) and "0.10, 0.20, 0.40" in md)
        man = V.read_json(f"{d}/manifest.json")
        f = Path(d) / "ours_R4_35901.json"
        old = f.read_text()
        f.write_text(old.replace('"digest": "R4_35901"', '"digest": "R4_35900"'))
        ok("the same stream twice is refused", refused(lambda: T.gather(Path(d), man), "same stream"))
        f.write_text(old.replace(man["key"], "0" * 64))
        ok("a record of another launch is refused", refused(lambda: T.gather(Path(d), man), "not that job"))
        x = json.loads(old)
        x["runs"]["theta"][0]["theta"][3][0] = None
        f.write_text(json.dumps(x))
        ok("an estimate that is no number is refused", refused(lambda: T.gather(Path(d), man), "not a number"))
    with tempfile.TemporaryDirectory() as d:
        a = T.make(d, records(d, noisy=5.0), {})["answers"]
        ok("large runs that say otherwise at 10 rows end the claim there", a["`theta`, Q1, rows"][0] == "20 of 20, 10, 4, 2" and "disagree" in a["`theta`, Q1, rows"][1] and a["`theta`, Q1, offset"][0].startswith("0, 0.5"))
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, "BASE,R4"), {})
        ok("without all cells there is no answer, only curves", r["answers"] == {} and not any({"gain", "harm"} & {*v} for v in r["comparisons"].values()) and "No answers" in r["markdown"] and "## Rows a batch" in r["markdown"] and "## Parameters" not in r["markdown"])


def launcher(out, dev: str, **more) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V535_DEV=dev, BRPC_V535_OUT=str(out), BRPC_V535_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}", **more)
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    """The launcher from the manifest to the report on 12 batches of one development stream; resuming; a failed job; what is refused."""
    ok("the constants are the specification's", not refused(V.precheck))
    ok("the study is 312 jobs and the report, and takes no settings", (lambda p: len(V.jobs("ours", p)) == 312 and p["large"] == 1 and not p["batches"])(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s34/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has every file that makes a record, and none that only reads them",         # in a copy of faults_v535.py the other packages are links
       all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and ("tools/recall_apart/filters.py" in V.USED or (V.ROOT / "tools/recall_apart").is_symlink()) and {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code
       and {f.name for f in (V.ROOT / "tools/recall_range").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v535.py", "faults_v535.py"})
    text = (V.ROOT / V.LAUNCHER).read_text()
    ok("the launcher counts uncommitted files of every package that is used", all(p in text for p in {"/".join(f.split("/")[:2]) for f in V.USED}))
    with tempfile.TemporaryDirectory() as d:
        dev = "--streams 1 --cells BASE,C4 --batches 12 --large 0"
        name = "ours_BASE_35900"
        Path(d, f"{name}.json").mkdir()                  # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s35_v535_run.log").read_text()
        ok("a failed job ends the launcher with 1, and there is no report", r.returncode == 1 and f"DONE {name} rc=1" in log and f"MISSING {name}" in log and not Path(d, "report.json").exists())
        Path(d, f"{name}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s35_v535_run.log").read_text()
        ok("the same command resumes: records, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        made_at = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made_at)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("12", "13"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_range/arms.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_range.run_v535", "run", name, "--out", d], capture_output=True, text=True, cwd=V.ROOT)          # as a job is started: in a copy of
        ok("changed code is refused by a job", r.returncode == 1 and "changed since the launch: code tools/recall_range/arms.py;" in r.stderr)                             # faults_v535.py this process sees other paths


TESTS = [t_cells, t_streams, t_offset, t_sd, t_identified, t_unused, t_arms, t_scores, t_readings, t_report, t_launch]


def main(names) -> int:
    known = {f.__name__: f for f in TESTS}
    bad = [n for n in names if n not in known]
    if bad:
        raise SystemExit(f"no check {' '.join(bad)}")
    for f in [known[n] for n in names] or TESTS:
        t0 = time.perf_counter()
        print(f"---- {f.__name__}", flush=True)
        f()
        print(f"     {time.perf_counter() - t0:.0f} s", flush=True)
    ok("nobody asked for a stream of the study", not ASKED)
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
