"""Checks of v5.42 (docs/notes/v542_spec.md).  Run from the repository root:

    python -m tools.recall_switch.test_v542 [t_streams ...]

On development streams and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one that refuses the study's
numbers, so that it holds with streams.py broken too."""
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
from types import SimpleNamespace

import numpy as np
from scipy.special import gammainc, gammaln, logsumexp

from tools.recall_multi import streams as MS
from tools.recall_noise import arms as A36
from tools.recall_noise import filters as F
from tools.recall_range import streams as R35
from tools.recall_several.filters import Settings
from tools.recall_share import arms as A40
from tools.recall_share import run_v540 as V40
from tools.recall_share import streams as S40

from . import arms as A
from . import breakeven as B
from . import readings as X
from . import report as T
from . import run_v542 as V
from . import streams as S
from . import switch as W
from . import unused as U
from . import wide as Wd

STUDY, ASKED = {*range(44000, 44400)}, []                # written out: not what streams.py says
TRUE_RNG, SEED = np.random.default_rng, 44910


def watched(key=None):
    """numpy's generator without the study's numbers in the place of a seed."""
    if key is not None and any(int(v) in STUDY for v in np.atleast_1d(key).ravel()):
        ASKED.append(key)
        raise SystemExit("a generator was asked for a stream of the study by a check")
    return TRUE_RNG(key)


np.random.default_rng = watched
os.environ["V542_CHECKS"] = os.environ["V540_CHECKS"] = "1"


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


def near(a, b, by: float = 1e-10) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and bool(np.abs(a - b).max() <= by)


# ------------------------------------------------------------------------------------------------------------ the switching filter against the exact answer
FLOOR = 0.04


class Line:
    """A small world with one parameter: y = sin(1.5 theta x) + theta x' + noise.  Its places for a new label are spread evenly, so the proposal is exact arithmetic too."""

    def __init__(self, order, levels, seed, rows=3):
        r = TRUE_RNG([seed, 1])
        self.T, self.d, self.rows, self.a = len(order), 1, rows, Settings()
        self.X, self.s2, self.key = r.random((self.T, rows, 2)), np.full(self.T, 0.05), seed
        self.Y = np.array([self.f(x, np.array([[levels[o]]]))[0] for x, o in zip(self.X, order)]) + 0.2 * r.standard_normal((self.T, rows))

    def f(self, x, th):
        return np.sin(1.5 * th * x[None, :, 0] * 2) + 0.5 * th * x[None, :, 1]

    def gen(self, t, purpose):
        return TRUE_RNG([self.key, 2, t, purpose])

    def sse(self, b, t, x, v):
        return sum(v[s] * ((self.Y[s] - self.f(self.X[s], x)) ** 2).sum(1) for s in range(b, t + 1))

    def log(self, t, x):
        return -0.5 * self.sse(t, t, x, np.ones(self.T)) / self.s2[t]

    def sample(self, t, more):
        n = self.a.jump + more if t else self.a.start + more
        x = 3.0 * (np.arange(n) + self.gen(t, 7).random(n))[:, None] / n
        return SimpleNamespace(theta=x, logv=self.log(t, x) - math.log(n))


class Fresh(F.Learned):
    """The learned noise, but a new label starts with the first one's law: then the labels are independent and the answer can be written down."""

    def passed(self, a, b):
        return np.full(len(a), F.SHAPE), np.full(len(a), F.SHAPE * self.floor)


def answer(w: Line, goes: str, sticks: str) -> dict:
    """By enumeration of every history of labels: the evidence of every batch, theta's mean and P(new), and the posterior over the histories at the end.  Written apart from the filter: dictionaries and loops."""
    grid = (np.arange(6000) + 0.5)[:, None] * 3.0 / 6000
    sse = np.array([w.sse(t, t, grid, np.ones(w.T)) for t in range(w.T)])
    lp = lambda a, b: gammaln(a) + np.log(gammainc(a, b / FLOOR)) - a * np.log(b)
    kept = {}

    def cluster(of):
        if of not in kept:
            n, S = w.rows * len(of), sse[list(of)].sum(0)
            l = lp(1 + n / 2, 0.04 + S / 2) - lp(1.0, 0.04) - n / 2 * math.log(2 * math.pi)
            z = logsumexp(l) - math.log(len(grid))
            kept[of] = z, float(np.exp(l - logsumexp(l)) @ grid[:, 0])
        return kept[of]

    pairs = [(a, g) for a in (0.5, 2.0, 8.0, 32.0) for g in (0.5, 2.0, 8.0, 32.0, 128.0)] if goes in ("hdp", "popular") else [None]
    out, last, final = dict(lz=[], mean=[], new=[]), 0.0, {}
    states = {(p, (0,), (), ((0, 1),)): 1.0 / len(pairs) for p in pairs}         # (pair, labels, passages from a seen row, tables) -> prior
    for t in range(w.T):
        if t:
            more = {}
            for (p, z, seen, tab), v in states.items():
                j, K, c, tables = z[-1], max(z) + 1, sum(a != b for a, b in zip(z, z[1:])), dict(tab)
                if sticks == "shared":
                    h = (1 + c) / (20 + t - 1)
                else:
                    h = (1 + sum(a == j != b for a, b in zip(z, z[1:]))) / (20 + sum(a == j for a in z[:-1]))
                go = lambda z2, seen2, tab2, q: more.__setitem__(k := (p, z2, seen2, tab2), more.get(k, 0.0) + v * q)
                go((*z, j), seen, tab, 1 - h)
                others = [k for k in range(K) if k != j]
                if p is None:
                    free = [i for i in range(1, t) if z[i] != z[i - 1] and len({*z[:i]}) > 1]                # changes that had a choice
                    new = 1.0 if not others else 0.5 if goes == "half" else (1 + sum(z[i] not in z[:i] for i in free)) / (2 + len(free))
                    for k in others:
                        go((*z, k), seen, tab, h * (1 - new) / len(others))
                    go((*z, K), seen, tab, h * new)
                    continue
                a, g = p
                n = {k: sum(x == j and y == k for x, y in zip(z, z[1:])) for k in others}
                whole, tt = sum(n.values()) + a, sum(tables[k] for k in others) + g
                share = a / whole if goes == "hdp" else 1.0
                up = lambda k: tuple(sorted({**tables, k: tables.get(k, 0) + 1}.items()))
                for k in others:
                    if goes == "hdp" and n[k]:
                        go((*z, k), seen, tab, h * n[k] / whole)
                    go((*z, k), seen, up(k), h * share * tables[k] / tt)
                go((*z, K), seen, up(K), h * share * g / tt)
            states = more
        ev, m, new, final = [], 0.0, 0.0, {}
        for (p, z, *_), v in states.items():
            sets = [tuple(i for i, x in enumerate(z) if x == k) for k in range(max(z) + 1)]
            l = v * math.exp(sum(cluster(s)[0] for s in sets))
            ev.append(l)
            m += l * cluster(sets[z[-1]])[1]
            new += l * (len(sets[z[-1]]) == 1)
            final[z] = final.get(z, 0.0) + l
        total = sum(ev)
        out["lz"].append(math.log(total) - last), out["mean"].append(m / total), out["new"].append(new / total)
        last, final = math.log(total), {z: v / total for z, v in final.items()}
    return dict(out, final=final)


def t_enumeration():
    size = W.Size(3000, 12000, 60000, 60000)
    worst = {}
    for k, (goes, sticks) in enumerate(itertools.product(W.GOES, W.STICKS)):
        w = Line((0, 0, 1, 0, 1, 2), (0.4, 2.2, 1.3), 100 + k % 3)
        want, r = answer(w, goes, sticks), W.run(w, goes, sticks, size, FLOOR, Fresh)
        gap = [np.abs(np.array(want[a]) - np.array(b)).max() for a, b in (("lz", r.lz), ("mean", r.mean[:, 0]), ("new", r.new))]
        best = max(want["final"], key=want["final"].get)
        worst[goes, sticks] = [round(float(v), 4) for v in gap] + [list(best) == r.best, round(max(want["final"].values()), 2)]
    for k, v in worst.items():
        ok(f"{k[0]}, {k[1]}: evidence, theta and P(new) of every batch are those of the enumeration (largest gaps {v[:3]}), so is the likeliest history ({v[4]})", v[0] < 0.03 and v[1] < 0.02 and v[2] < 0.01 and v[3])


def t_counts():
    """What six batches hardly show: which counts a passage moves, and the sum of errors over a set with gaps."""
    H, lz = W.Histories(5), {}
    for t, (kind, k) in enumerate(((2, W.MOST), (2, 0), (1, 1)), 1):                # 0 to a new label, back by the franchise, the first passage again
        p, by = H.where("hdp")
        H.go(np.array([0]), np.array([kind]), np.array([k]), np.ones(1), t, by, t)
    ok("the first departure, which can only go to a new label, is no evidence for new labels; the two after it are for known ones", (H.free[0], H.fresh[0]) == (2, 0) and near(H.where("share")[0][0, 1, W.MOST], 1 / 4, 1e-12))
    pairs = np.array(W.GRID)
    a, g = pairs.T
    like = np.ones(len(a)) * (a / (0 + a) * 1 / (0 + g + 0.0) * g) * (a / a * 1 / (1 + g)) * (1 / (1 + a))
    lg = like / like.sum()
    ok("a passage seen before adds to the first urn alone, one by the franchise to both", H.n[0, :2, :2].tolist() == [[0, 2], [1, 0]] and H.m[0, :3].tolist() == [2, 1, 0] and H.c[0] == 3 and H.path[0].tolist() == [0, 1, 0, 1, 0])
    ok("the law of the concentrations is that of the passages so far", near(np.exp(H.lg[0]), lg, 1e-12))
    p, _ = H.where("hdp")
    want = [lg @ (1 / (1 + a)), lg @ (a / (1 + a) * 2 / (2 + g)), lg @ (a / (1 + a) * g / (2 + g))]
    ok("where a change goes next, by hand", near([p[0, 0, 0], p[0, 1, 0], p[0, 1, W.MOST]], want, 1e-12) and near(p.sum(), 1.0, 1e-12))
    w = Line((0, 0, 1, 0, 1, 2), (0.4, 2.2, 1.3), 101)
    x, of = np.linspace(0.1, 2.9, 7)[:, None], np.array([0, 1, 3, 5])
    ok("the errors of a set of batches with gaps are those of its own batches", near(W.sum_of(w, of, x, np.ones(w.T)), sum(w.sse(int(t), int(t), x, np.ones(w.T)) for t in of), 1e-9))


def t_optimal():
    r = TRUE_RNG(1)
    w = np.concatenate([[0.4, 0.2, 0.0], r.random(40) * 0.01])
    w /= w.sum()
    total, most = np.zeros(len(w)), 0
    for _ in range(20000):
        i, v = W.optimal(w, 9, r.random())
        most = max(most, len(i))
        total[i] += v
        assert len(set(i.tolist())) == len(i)
    ok("at most 9 of 43 are kept, none twice, and every expected weight is the weight", most == 9 and near(total / 20000, w, 0.0006))
    i, v = W.optimal(w, 9, 0.5)
    ok("the two heavy ones keep their weights, the others share one", near(v[:2], w[:2]) and list(i[:2]) == [0, 1] and np.ptp(v[2:]) == 0.0)
    ok("few enough stay as they are", near(W.optimal(np.array([0.5, 0.0, 0.5]), 2, 0.3)[1], [0.5, 0.5]))


def t_few():
    """With 3 histories at a time the evidence scatters but stays unbiased."""
    w = Line((0, 0, 1, 0, 1, 2), (0.4, 2.2, 1.3), 101)
    truth, v = sum(answer(w, "hdp", "shared")["lz"]), []
    for k in range(60):
        w.gen = lambda t, p, k=k: TRUE_RNG([5, k, t, p])
        v.append(math.exp(W.run(w, "hdp", "shared", W.Size(3, 3000, 4000, 4000), FLOOR, Fresh).lz.sum() - truth))
    ok(f"3 histories: the mean evidence of 60 runs over the exact one is 1 ({np.mean(v):.3f})", abs(np.mean(v) - 1) < 4 * np.std(v) / 60 ** 0.5 + 0.004)


stream = lambda cell, batches=0, seed=SEED: S.cut(S.make(S.Unit(cell, seed)), batches)
TINY = W.Size(24, 256, 1500, 3000)
SMALL = Settings()._replace(stay=256, jump=64, start=256, floor=16)


def t_switch():
    for cell in ("A10", "B10"):
        st = stream(cell, 40)
        f = S.CELLS[cell].family
        r = A.switching(st, f, "hdp shared", TINY, 0)
        other = replace(st, theta=np.zeros_like(st.theta), info={})
        ok(f"{cell}: the switching filter sees neither theta nor the segments, and repeats itself", near(A.switching(other, f, "hdp shared", TINY, 0)["theta"], r["theta"], 0.0))
        ok(f"{cell}: another repetition has other numbers", not near(A.switching(st, f, "hdp shared", TINY, 1)["theta"], r["theta"], 1e-6))
        late = replace(st, Y=np.concatenate([st.Y[:25], st.Y[25:] + 1.0]))
        q = A.switching(late, f, "hdp shared", TINY, 0)
        ok(f"{cell}: no estimate depends on a later batch", near(q["theta"][:25], r["theta"][:25], 0.0) and not near(q["theta"][25:], r["theta"][25:], 1e-6))
        big = W.run(A.place(st, f, W.Size(), 0), "hdp", "shared", W.Size(), 0.04)
        want = dict(A=((8192, 6144), (16384, 12288)), B=((12288, 10240), (24576, 20480)))[f]
        for (kind, z), (first, later) in zip(A.SIZE[f].items(), want):
            got = A.switching(S.cut(st, 4), f, "hdp shared", z, 0)["places"]
            ok(f"{cell}, {kind}: {got[0]} places are drawn for the opening batch, {got[1]} for every later one, as the specification says", got == [first, later, later])
        ok(f"{cell}: a world that draws another number is refused", refused(lambda: W.run(A.world(st, f, Settings(), 0), "hdp", "shared", W.Size(), 0.04), "places drawn"))
        mix = F.run(A.world(st, f, Settings(), 0), "mix", "learned", 0.04)
        ok(f"{cell}: the first batch has the evidence of our own filter ({big.lz[0]:.2f}, {mix.lz[0]:.2f})", abs(big.lz[0] - mix.lz[0]) < 0.25)
        ok(f"{cell}: every estimate is in the box, every probability one", np.isfinite(big.mean).all() and (big.mean >= 0).all() and (big.mean <= 3).all() and (big.change <= 1 + 1e-9).all() and (big.new <= big.change + 1e-9).all())
    st = stream("B10")
    late = np.flatnonzero([o in st.order[:i] for i, o in enumerate(st.order)])[:4] * 10 + 5
    r = W.run(A.place(st, "B", W.Size(), 0), "hdp", "shared", W.Size(), 0.04)
    path = np.array(r.best)
    back = [path[t] in path[:t - 5] and np.bincount(st.info["told"].searchsorted(-1) + np.repeat(st.order, 10)[:t - 5][path[:t - 5] == path[t]]).argmax() == st.order[t // 10] for t in late]
    ok(f"a level that comes back gets its old label: {sum(back)} of the first {len(back)} returns of a development stream", sum(back) >= len(back) - 1)


def t_streams():
    u, c = S.units(True), S.choice(True)
    count = lambda v, cell: [x.seed for x in v if x.cell == cell]
    ok("the study: 32 test streams in each of 7 cells, 12 others for SW's setting", {*S.CELLS} == {"A10", "A4", "A0", "B10", "B4", "B0", "A10n"} and all(count(u, k) == [*range(o, o + 32)] and count(c, k) == [*range(o + 200, o + 212)] for k in S.CELLS for o in [44000 + 100 * (k[0] == "B")])
       and len(u) == 224 and len(c) == 84)
    ok("no check, no development run and no unknown stream is built", refused(lambda: S.make(S.Unit("A10", 44000)), "by the study alone") and refused(lambda: S.make(S.Unit("A10", 44000), True), "while the checks run") and refused(lambda: S.make(S.Unit("A10", 44500)), "not a stream"))
    ok("development streams for the choice are others than those of the test", not {*S.units(False, 6)} & {*S.choice(False, 6)})
    for f in "AB":
        a, b, z = (stream(f"{f}{k}") for k in (10, 4, 0))
        n = [sum(o in v.order[:i] for i, o in enumerate(v.order)) for v in (a, b, z)]
        ok(f"{f}: 10, 4 and 0 of the 14 changes are returns; 4 rows, 150 batches", n == [10, 4, 0] and all(v.X.shape == (150, 4, 8) and len(v.order) == 15 for v in (a, b, z)))
        ok(f"{f}: the cells of a seed share inputs, first visits and the returns that stay", near(a.X, b.X, 0) and near(a.X, z.X, 0) and all(near(a.theta[t], b.theta[t], 0) for t in range(150) if b.order[t // 10] < 5) and all(near(b.theta[t], z.theta[t], 0) for t in range(150) if z.order[t // 10] == b.order[t // 10]))
        same = [t for t in range(150) if a.order[t // 10] == b.order[t // 10]]
        ok(f"{f}: ... and the noise", near(a.Y[same], b.Y[same], 0))
        e = np.concatenate([(a.Y[t] - a.info["truth"](a.X[t], a.theta[t])) for t in range(150)])
        ok(f"{f}: the noise sd is 0.2 and the simulator has an error", abs(e.std() / 0.2 - 1) < 0.1 and (a.info["told"] > 0.05).all())
        lev = np.array([z.theta[10 * i] for i in range(15)])
        ok(f"{f}: all levels lie apart and inside", all(MS.far(lev[i], [*np.delete(lev, i, 0)], 0.15) for i in range(15)) and lev.min() >= 0.2 and lev.max() <= 2.8)
    a, q = stream("A10"), stream("A10n")
    ok("A10n has A10's order, inputs and first visits", list(a.order) == list(q.order) and near(a.X, q.X, 0) and all(near(a.theta[10 * i], q.theta[10 * i], 0) for i, o in enumerate(a.order) if o not in a.order[:i]))
    far = []
    for i, o in enumerate(q.order):
        if o in q.order[:i]:
            j = max(k for k in range(i) if q.order[k] == o)
            t, th = q.info["truth"], q.theta[10 * j]
            J = t.fam.jacobian(q.X[10 * j:10 * j + 10].reshape(-1, 8), th[None])[0]
            step = q.theta[10 * i] - th
            far.append(float(step @ (J.T @ J / R35.variance(t, th)) @ step / 5))
    ok("every return of A10n is one posterior sd per coordinate from its level's last theta", len(far) == 10 and near(far, np.ones(10), 1e-6))


def t_levels():
    """The jobs look up which thetas are identified; the streams must be the same to the last bit."""
    for f in "AB":
        plain = stream(f"{f}4")
        S.world.cache_clear(), S.make.cache_clear()
        own, asked = S.identified, []
        S.KNOWN[f, SEED] = json.loads(json.dumps(S.levels(f, SEED)))["levels"]
        S.world.cache_clear()
        S.identified = lambda *a: asked.append(1) or True
        try:
            again = stream(f"{f}4")
        finally:
            S.identified = own
            S.KNOWN.clear(), S.world.cache_clear(), S.make.cache_clear()
        ok(f"{f}: with the levels of the record the stream is the same, counts too, and nothing is asked again", again.digest == plain.digest and again.info["drawn"] == plain.info["drawn"] and asked == [])
    u, own = S40.Unit("S4", 40949), S40.identified
    with tempfile.TemporaryDirectory() as d:
        plain = S40.make(u)
        Path(d, "choice_S0_40949.json").write_text(json.dumps(dict(truth=S40.make(S40.Unit("S0", 40949)).theta.tolist())))
        S40.world.cache_clear(), S40.make.cache_clear()
        with V.looked_up(d, 40949):
            replaced = S40.identified is not own
            again = S40.make(u)
        ok("... and so are v5.40's, looked up in its records; its own function is put back", replaced and again.digest == plain.digest and S40.identified is own)
        S40.world.cache_clear(), S40.make.cache_clear()


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        look = lambda name, text: (Path(d, name).write_text(text), U.used(d), Path(d, name).unlink())[1]
        ok("a seed of the study is found in a name, a record and code, and only named in a note", all(len(look(n, x)["used"]) == 1 for n, x in (("R_44010.json", "{}"), ("a.json", '{"seed": 44399}'), ("b.py", "seed = 44901"), ("c.py", "range(44200, 44212)")))
           and look("n.md", "seed 44000")["used"] == [] and len(look("n.md", "seed 44000")["named"]) == 1)
        ok("counts and other numbers are not", all(look(n, x)["used"] == [] for n, x in (("a.py", "for i in range(44000):"), ("b.py", "seed = 144000"), ("c.py", "seed = 44500"))))


def t_arms():
    for cell in ("A10", "B10"):
        st, f = stream(cell, 34), S.CELLS[cell].family
        own = {k: (lambda p: A36.of_run(r := (A36 if f == "A" else A40).one(st, p, "learned", SMALL, 1), p, r.mean, st.theta, st.info["segments"], 3.0))(k.split()[0]) for k in ("mix learned", "reset learned")}
        for k, want in own.items():
            got = A.ours(st, f, k, SMALL, 1)
            ok(f"{cell}: `{k}` is the earlier study's arm to the last bit", near(got["theta"], want["theta"], 0) and got["evidence"] == want["evidence"] and got["recorded"] == want["recorded"])
        got = A.ours(st, f, "mix learned", SMALL, 1)
        w, a, b = (np.array(got["split"][k]) for k in "wAF")
        ok(f"{cell}: archived and other particles together give the estimate, and some are archived", near(w[:, None] * a + (1 - w[:, None]) * b, got["theta"], 1e-9) and w.max() > 0.01 and w[0] == 0.0 and (w <= 1 + 1e-9).all())
        ok(f"{cell}: `pool` borrows 3/4 and is not `mix`", not near(A.ours(st, f, "pool learned", SMALL, 1)["theta"], got["theta"], 1e-6))
    r = A40.one(stream("B10", 34), "pool", "learned", SMALL, 1)
    ok("`pool` is v5.40's", near(A.ours(stream("B10", 34), "B", "pool learned", SMALL, 1)["theta"], r.mean, 0))
    ok("v5.36's names are put back after a run", F.LAWS["learned"] is F.Learned and "pool" not in F.PRIORS)
    st, u = stream("A10", 12), S.Unit("A10", SEED)
    t = A.test(st, u, "share own", "hdp own", SMALL, dict(stay=300), dict(ordinary=TINY, large=W.Size(30, 300, 2000, 3000)))
    ok("a test job has 2 ordinary runs and a large one of every arm, all different", [*t["runs"]] == [*t["large"]] == ["mix learned", "reset learned", "pool learned", "SW", "SW hdp"] and all(len(v) == 2 and len(t["large"][k]) == 1 and not near(v[0]["theta"], v[1]["theta"], 1e-9) and not near(v[0]["theta"], t["large"][k][0]["theta"], 1e-9) for k, v in t["runs"].items()))
    ok("... SW's with the setting and the sizes asked for", t["setting"] == "share own" and near(t["runs"]["SW"][1]["theta"], A.switching(st, "A", "share own", TINY, 1)["theta"], 0) and near(t["large"]["SW"][0]["theta"], A.switching(st, "A", "share own", W.Size(30, 300, 2000, 3000), 2)["theta"], 0))
    ok("... and the arm `SW hdp` with its own", t["learned"] == "hdp own" and near(t["runs"]["SW hdp"][0]["theta"], A.switching(st, "A", "hdp own", TINY, 0)["theta"], 0))
    ok("the large runs of SW have the histories of the ordinary ones and twice the points and places", all(z["large"] == (z["ordinary"][0], *(2 * v for v in z["ordinary"][1:])) for z in A.SIZE.values()))
    c = A.chosen_from(st, u, TINY)
    ok("a choice job has the 8 settings", len(c["settings"]) == 8 and near(c["settings"]["half own"]["theta"], W.run(A.place(st, "A", TINY, 0), "half", "own", TINY, A.NOISE ** 2).mean, 0))


def t_walk():
    n = lambda c: {(k, by): v for k, by, v in Wd.neighbours(c)}
    v = n("B-BRPC-F 16384 h 0.10 noise 0.35")
    ok("the neighbours are one rung away on one ladder", v == {("hazard", -1): "B-BRPC-F 16384 h 0.05 noise 0.35", ("hazard", 1): "B-BRPC-F 16384 h 0.20 noise 0.35", ("noise", -1): "B-BRPC-F 16384 h 0.10 noise 0.3", ("noise", 1): "B-BRPC-F 16384 h 0.10 noise 0.5",
                                                                        ("scale", -1): "B-BRPC-F 16384 h 0.10 noise 0.35 motion 0.04", ("scale", 1): "B-BRPC-F 16384 h 0.10 noise 0.35 motion 0.16"})
    v = n("C-BRPC-F 16384 noise running motion 0.64")
    ok("a noise law without a number and the published hazard are on no ladder; a ladder's end has no neighbour", v == {("scale", -1): "C-BRPC-F 16384 noise running motion 0.32", ("scale", 1): None})
    from tools.recall_share import motion
    ok("every configuration of v5.40 is known by the same name and settings", all(tuple(Wd.BY_NAME[k]) == tuple(c) for k, c in motion.BY_NAME.items()))
    for k in ("hazard", "noise", "scale"):
        ok(f"the ladder of {k} goes up and has v5.40's list and rungs beyond it", list(Wd.LADDERS[k]) == sorted(Wd.LADDERS[k]) and (lambda own: {*own} < {*Wd.LADDERS[k]} and min(own) > min(Wd.LADDERS[k]) and max(own) < max(Wd.LADDERS[k]))(dict(hazard=(0.05, 0.1, 0.2, 0.4), noise=(0.35, 0.5, 0.7, 1.0), scale=(0.04, 0.08, 0.16))[k]))
    best = dict(hazard=0.05, noise=0.3, scale=0.08)

    def loss(name):
        c = Wd.BY_NAME[name]
        return 0.3 * math.exp(sum(0.05 * abs(Wd.LADDERS[k].index(getattr(c, k)) - Wd.LADDERS[k].index(b)) if isinstance(getattr(c, k), float) else 0.12 for k, b in best.items())) * (1.0 if c.method[0] == "B" else 1.5)
    cell = lambda name: {"raw": {"a": loss(name) * 1.1, "b": loss(name) / 1.1}, "clipped": {"a": loss(name) * 1.3, "b": loss(name) / 1.1}}
    tried = {c: cell(c) for c in ("B-BRPC-F 16384 h 0.10 noise 0.35", "B-BRPC-F 16384 h 0.10 noise running", "C-BRPC-F 16384 noise 0.7")}
    for k in range(Wd.ROUNDS):
        for c in Wd.due({"ALL": tried}):
            tried[c] = cell(c)
    ok("three rounds", Wd.ROUNDS == 3)
    top = next(iter(Wd.means(tried)))
    ok(f"the walk finds the best configuration, two rungs away, and is then inside the list ({top}, {len(tried)} tried)", top == "B-BRPC-F 16384 h 0.05 noise 0.3" and Wd.inside(top, tried) == [] and near(Wd.means(tried)[top], 0.3))
    ok("another round has nothing to run", Wd.due({"ALL": tried}) == [])
    ok("an end of a ladder and a neighbour that did not run are named", Wd.inside("B-BRPC-F 16384 h 0.80 noise 0.35", {"B-BRPC-F 16384 h 0.60 noise 0.35": 0, "B-BRPC-F 16384 h 0.80 noise 0.3": 0, "B-BRPC-F 16384 h 0.80 noise 0.5": 0, "B-BRPC-F 16384 h 0.80 noise 0.35 motion 0.04": 0}) == ["hazard 0.8 is the highest", "motion 0.08: the higher neighbour did not run"])
    m = {"B-BRPC-F 16384 h 0.10 noise running": 0.30, "B-BRPC-F 16384 h 0.20 noise running": 0.301, "B-BRPC-F 16384 h 0.40 noise running": 0.3015, "B-BRPC-F 16384 h 0.05 noise 0.35": 0.302, "B-BRPC-F 16384 h 0.10 noise 0.35": 0.303, "C-BRPC-F 16384 noise 0.7": 0.305}
    ok("the centres: the three best, the best with a number for sigma, the other detector when it is close", Wd.centres(m) == [*list(m)[:4], "C-BRPC-F 16384 noise 0.7"] and Wd.centres({**m, "C-BRPC-F 16384 noise 0.7": 0.31}) == list(m)[:4])
    ok("v5.40's choice is a centre wherever it stands", {n for *_, n in Wd.neighbours("C-BRPC-F 1024 noise 1.0") if n} <= {*Wd.due({"ALL": {k: {"raw": {"a": v}} for k, v in m.items()}}, ["C-BRPC-F 1024 noise 1.0"])})
    ok("the finalists: the three best of every score and v5.40's choice", Wd.finalists({"ALL": {k: {"raw": {"a": v}} for k, v in m.items()}}, ["C-BRPC-F 1024 noise 1.0"]) == [*list(m)[:3], "C-BRPC-F 1024 noise 1.0"])
    ok("a configuration that broke down is no centre", "x" not in Wd.means({"x": {"raw": {"a": math.nan, "b": 0.1}}, "y": {"raw": {"a": 0.2, "b": 0.2}}}))
    # v5.40's own records, read: the first round there is the walk's round 0
    plan = V.launch({}, True)
    plan["walk"] = [v for v in plan["walk"] if v[0] == "S10"]
    got, short = V.tables("/nowhere", dict(plan=plan), 0), json.loads(Path(V.ROOT, V.OLD, "shortlist.json").read_text())["cells"]
    mine = {f"{c}, {k}": float(np.exp(np.mean(np.log(list(x.values()))))) for c, q in got["S10"]["ALL"].items() for k, x in q.items()}
    ok("the walk starts from the numbers of v5.40's shortlist", all(near(mine[k], v) for k, v in short["S10"]["ALL"]["means"].items()) and len(got["S10"]["ALL"]) > 33)


def t_breakeven():
    r = TRUE_RNG(3)
    n, p = 40000, None
    kind, w = r.integers(0, 2, n), r.random(n)
    A_, F_, Z = r.standard_normal((n, 2)), r.standard_normal((n, 2)) + 1.0, r.standard_normal((n, 2))
    M = w[:, None] * A_ + (1 - w[:, None]) * F_
    q = dict(kind=kind, stream=np.arange(n) // 1000, w=w, A=A_, F=F_, M=M, Z=Z)
    g = B.quantities(dict(q, theta=M + 0.5 * r.standard_normal((n, 2))))
    ok("a calibrated estimate: the identity is exact, the lower bounds of e are near 0 and G - C is 2 d^2", abs(g["identity"]) < 1e-9 and max(g["low"].values()) < 0.06 and abs((g["G"] - g["C"]) / g["d2"] / 2 - 1) < 0.03)
    wide = B.quantities(dict(q, theta=M + 3.0 * r.standard_normal((n, 2))))
    ok("... informative when the upper bound says so, NOT KNOWN when only a lower one is small", g["high"] < g["d"] / 2 and g["informative"] == "YES" and max(wide["low"].values()) < wide["d"] / 2 < wide["high"] and wide["informative"] == "NOT KNOWN")
    ok("one stream alone has no other to fit on: the bound is 0", B.projection(dict(q, stream=np.zeros(n, int), theta=M + 1.0), B.balanced(kind)) == 0.0)
    off = 0.9 * (A_ - F_) * w[:, None]
    g = B.quantities(dict(q, theta=M - off + 0.5 * r.standard_normal((n, 2))))
    e = math.sqrt((off ** 2).sum(1).mean())
    ok(f"a wrong weight is found by the recalibration: e = {e:.2f}, bound {g['low']['projection']:.2f}, never above", 0.9 * e < g["low"]["projection"] < 1.03 * e and g["low"]["cross"] <= 1.03 * e and abs(g["identity"]) < 1e-9)
    ok("... so the bound says nothing where e is above d / 2", g["informative"] == ("NO" if g["low"]["projection"] >= g["d"] / 2 else "NOT KNOWN"))
    loss = lambda on: float(((M - q2["theta"]) ** 2).sum(1)[on].mean() - ((Z - q2["theta"]) ** 2).sum(1)[on].mean())
    q2 = dict(q, theta=np.zeros((n, 2)))
    g = B.quantities(q2)
    ok("C is the extra error on new regimes, G what returns save, by their definitions", near(g["C"], loss(kind == 0)) and near(g["G"], -loss(kind == 1)))
    ok("the saving at another share", near(B.predicted(dict(G=0.6), dict(C=0.2), 0.25), 0.25 * 0.6 - 0.75 * 0.2))
    seg = [(0, 3, 0), (3, 3, 1), (6, 3, 0)]
    run = dict(theta=np.arange(18).reshape(9, 2).tolist(), split=dict(w=[0.5] * 9, A=np.zeros((9, 2)).tolist(), F=np.ones((9, 2)).tolist()))
    k = B.rows(run, run, np.zeros((9, 2)), seg, 7)
    ok("the opening regime is left out, a level that was there is a return", k["kind"].tolist() == [0, 0, 0, 1, 1, 1] and k["M"][0].tolist() == [6.0, 7.0])


def pair(low, high, big=None) -> dict:
    mk = lambda a, b: dict(ratio=(a * b) ** 0.5, low=a, high=b)
    o, l = mk(low, high), mk(*(big or (low, high)))
    return dict(ordinary=o, large=l, word=X.judged(o, l))


def t_readings():
    good, slight, flat, bad, split, cheap, dear = pair(0.8, 0.9), pair(0.9, 0.97), pair(0.95, 1.05), pair(1.02, 1.1), pair(0.8, 0.9, (0.9, 0.96)), pair(1.0, 1.08), pair(1.0, 1.12)
    say = lambda a, b, c=cheap, d=cheap: X.verdict(dict(A=a, B=b), dict(A=c, B=d))[0]
    ok("the claim needs an upper end below 0.95 in both families and both kinds of runs, and a loss of 10 % excluded where nothing returns", say(good, good) == X.OURS and {say(good, slight), say(good, split), say(good, good, cheap, dear), say(good, flat)} == {X.FAILED})
    ok("a win of the switching filter goes first", say(bad, bad) == X.THEIRS and say(bad, flat) == say(flat, bad) == X.ONE and say(good, bad) == X.SPLIT)
    ok("... with its consequence, in both families alone", X.CONSEQUENCE in X.verdict(dict(A=bad, B=bad), dict(A=cheap, B=cheap))[1] and X.CONSEQUENCE not in X.verdict(dict(A=bad, B=flat), dict(A=cheap, B=cheap))[1])
    w, t = X.harm({"a": bad, "b": good, "c": flat, "d": pair(0.8, 0.9, (0.9, 1.1))})
    ok("every place is counted and named", w == "`mix` WORSE at 1, BETTER at 1 of 4 places, 1 WITHHELD, 0 without an interval" and "Worse: a 1.06" in t and "Withheld: d" in t)
    ok("part B says whether v5.40's word stands", X.robust(good, slight) == "STANDS" and X.robust(flat, good) == "CHANGES from BETTER to UNDECIDED" and X.robust(dict(good, word=X.NOTHING), dict(good, word=X.NOTHING)) == "NO READING")
    ok("two signs agree or differ", X.sign(-0.1, -2.0) == "the signs agree" and X.sign(0.1, -2.0) == "THE SIGNS DIFFER")
    far, late = pair(0.7, 0.84), pair(0.7, 0.84, (0.7, 0.86))
    ok("a lead of 15 % that is gone is said, also when the large runs alone lose it", X.robust(good, far) == X.robust(late, far) == "BETTER, BUT NO LONGER BY AT LEAST 15 %" and X.robust(far, far) == X.robust(good, good) == "STANDS" and X.robust(far, good) == "STANDS, and now by at least 15 %")
    both = lambda **l: X.verdict(dict(A=good, B=good), dict(A=cheap, B=cheap), l)
    ok("our claim needs the better `hdp` setting too, where another one was chosen", both()[0] == both(A=good, B=good)[0] == X.OURS and both(A=slight)[0] == both(B=split)[0] == X.FAILED and "Against `hdp`: B WITHHELD" in both(B=dict(split, word=X.WITHHELD))[1])
    ok("SW's own win is judged on the chosen setting alone", X.verdict(dict(A=bad, B=bad), dict(A=cheap, B=cheap), dict(A=good, B=good))[0] == X.THEIRS and X.verdict(dict(A=good, B=good), dict(A=cheap, B=cheap), dict(A=bad, B=bad))[0] == X.FAILED)
    ok("what follows from a win is limited to what was tried", all(w in X.CONSEQUENCE for w in ("exact returns of constant regimes", "setting chosen per cell", "see A10n")))


# ------------------------------------------------------------------------------------------------------------ records
TRUTH_SEG = dict(A10=[0, 1, 0, 1], A4=[0, 1, 0, 2], A0=[0, 1, 2, 3])
SIZES = {"mix learned": 1.0, "reset learned": 1.3, "pool learned": 1.2, "SW": 1.1, "SW hdp": 1.15, "mix rule": 1.15}


def made(names, truth, k, r, factor=1.0, broke=None) -> dict:
    """{name: k runs}, theta off by a scatter of the size that SIZES gives."""
    out = {}
    for c in names:
        out[c] = [dict(theta=(truth + factor * SIZES.get(c, 1.0) * 0.1 * r.standard_normal(truth.shape)).clip(0, 3).tolist(), seconds=2.0, labels=[3.0] * len(truth), change=[0.1] * len(truth), archive=2, recorded=3, mass=[1.0] * len(truth), noise=[0.2] * len(truth), broke=broke) for _ in range(k)]
        for v in out[c]:
            v["split"] = dict(w=[0.5] * len(truth), A=v["theta"], F=v["theta"])
    return out


def folder(d: Path, streams: int = 4) -> tuple:
    """Made-up records of a whole launch: (its folder, the manifest)."""
    old, out, r = d / "old", d / "out", TRUE_RNG(9)
    old.mkdir(), out.mkdir()
    cells = ("S10", "S0")
    configs = ["B-BRPC-F 16384 h 0.10 noise 0.35", "C-BRPC-F 16384 noise 0.7"]
    plan = dict(old=str(old), walk=[[c, 40948 + k] for c in cells for k in range(2)], wide=[[c, 40900 + k] for c in cells for k in range(3)], units=[[c, 44900 + k] for c in S.CELLS for k in range(streams)], choice=[[c, 44949] for c in S.CELLS], batches=0)
    m = dict(plan=plan, key="k", development=True, commit="0" * 40, beside={})
    save = lambda f, name, x: Path(f, f"{name}.json").write_text(json.dumps(dict(x, name=name, manifest="k", version=V.VERSION)))
    seg = lambda order: [[5 * i, 5, o] for i, o in enumerate(order)]
    theta = lambda order: np.repeat(np.array([[0.5 + 0.5 * o] * 5 for o in order]), 5, 0)
    size = lambda c: 1.0 + 0.6 * abs(math.log(Wd.BY_NAME[c].scale / 0.32)) + 0.2 * (c[0] == "C")
    SIZES.update({c: size(c) for c in Wd.BY_NAME})
    of = lambda c, seed: dict(unit=[c, seed], digest=f"{c}{seed}", segments=seg([0, 1, 0, 1] if c != "S0" else [0, 1, 2, 3]), truth=theta([0, 1, 0, 1] if c != "S0" else [0, 1, 2, 3]).tolist())
    save(old, "manifest", dict(plan=dict(choice=plan["walk"], units=plan["wide"], batches=0), study="v5.40", development=True))
    first = {c: {s: dict(winner=f"{configs[0]}, clipped") for s in S40.claimed(c)} for c in cells}
    save(old, "selection", dict(cells=first))
    for c, seed in plan["walk"]:
        q = of(c, seed)
        save(old, f"choice_{c}_{seed}", dict(q, rivals=made(configs, np.array(q["truth"]), 1, r)))
        save(old, f"again_{c}_{seed}", dict(q, rivals=made(configs, np.array(q["truth"]), 1, r)))
    for k in V.WALKS:
        save(out, f"list{k}", V.listed(out, m, f"list{k}"))
        for c, seed in plan["walk"]:
            q = of(c, seed)
            save(out, f"walk{k}_{c}_{seed}", dict(q, rivals=made(json.loads((out / f"list{k}.json").read_text())["due"][c], np.array(q["truth"]), 1, r)))
    save(out, "finals", V.listed(out, m, "finals"))
    for c, seed in plan["walk"]:
        q = of(c, seed)
        save(out, f"final_{c}_{seed}", dict(q, rivals=made(json.loads((out / "finals.json").read_text())["due"][c], np.array(q["truth"]), 1, r)))
    save(out, "pick", V.picked(out, m))
    pick = json.loads((out / "pick.json").read_text())
    for c, seed in plan["wide"]:
        q = of(c, seed)
        t = np.array(q["truth"])
        save(old, f"test_{c}_{seed}", dict(q, runs=made(("mix learned", "mix rule"), t, 2, r), large=made(("mix learned", "mix rule"), t, 1, r), rivals=made(configs, t, 2, r, 1.4), rivals_large=made(configs, t, 1, r, 1.4)))
        names = V.wanted(pick, c)
        save(out, f"wide_{c}_{seed}", dict(q, stored=[], rivals=made(names, t, 2, r, 1.3), rivals_large=made(names, t, 1, r, 1.3), pick=V.sha256(out / "pick.json")))
    mine = lambda c, seed: dict(unit=[c, seed], digest=f"{c}{seed}", segments=seg(TRUTH_SEG["A" + c[1:].strip("n")]), truth=theta(TRUTH_SEG["A" + c[1:].strip("n")]).tolist())
    for c, seed in plan["choice"]:
        q = mine(c, seed)
        save(out, f"choice_{c}_{seed}", dict(q, settings={k: made([k], np.array(q["truth"]), 1, r, 0.5 if k == "popular own" else 1.0)[k][0] for k in A.SETTINGS}))
    save(out, "setting", V.setting(out, m))
    for c, seed in plan["units"]:
        q = mine(c, seed)
        t, learned = np.array(q["truth"]), json.loads((out / "setting.json").read_text())["learned"].get(c)
        arms = (*A.ARMS, "SW", *(["SW hdp"] if learned else []))
        save(out, f"test_{c}_{seed}", dict(q, runs=made(arms, t, 2, r), large=made(arms, t, 1, r), setting="popular own", learned=learned, moves=[], choice=V.sha256(out / "setting.json"), job_seconds=36.0))
    return out, m


def changed_record(out, name, f):
    p = Path(out) / f"{name}.json"
    was = p.read_text()
    x = json.loads(was)
    f(x)
    p.write_text(json.dumps(x))
    return lambda: p.write_text(was)


def t_report():
    with tempfile.TemporaryDirectory() as d:
        out, m = folder(Path(d))
        pick, due = json.loads((out / "pick.json").read_text()), json.loads((out / "list1.json").read_text())["due"]
        ok("the first list has the neighbours of v5.40's best, the choice goes to the best motion scale, and `SW hdp` runs at 10/14 alone", "B-BRPC-F 16384 h 0.10 noise 0.35 motion 0.16" in due["S10"] and all("motion 0.32" in v["winner"] and v["winner"].startswith("B-") for t in pick["cells"].values() for v in t.values()) and {c: v is not None for c, v in json.loads((out / "setting.json").read_text())["learned"].items()} == dict(A10=True, B10=True))
        two = V.tables(out, m, Wd.ROUNDS, True)
        ok("the choice rests on two repetitions of the finalists and of v5.40's choice", all(pick["before"][c][s].rsplit(", ", 1)[0] in two[c][s] and 4 <= len(two[c][s]) < pick["tried"][c] for c in two for s in two[c]))
        r = T.make(out, m, {"docs/x": "y"})
        t = r["markdown"]
        ok("the first line is the verdict", t.startswith("**" + r["verdict"][0]) and r["verdict"][0] in (X.OURS, X.FAILED))
        got, want = r["comparisons"]["A10 | ALL | mix learned | SW"], []
        for k in range(4):
            q = json.loads((out / f"test_A10_{44900 + k}.json").read_text())
            e = lambda a: np.mean([((np.array(v["theta"]) - np.array(q["truth"])) ** 2).mean() for v in q["runs"][a]])
            want.append(0.5 * math.log(e("mix learned") / e("SW")))
        ok("`mix` / SW on ALL is the geometric mean of the streams' ratios, repetitions averaged by squares", near(got["ordinary"]["ratio"], math.exp(np.mean(want))) and got["ordinary"]["n"] == 4 and got["ordinary"]["ratio"] < 1)
        ok("the large runs are other numbers", got["ordinary"]["ratio"] != got["large"]["ratio"])
        new = r["wide"]["comparisons"]
        ok("part B: BRPC with the new choice is better than with v5.40's, our stored runs are the same in both", new["S0 | ALL | BRPC | BRPC of v5.40"]["ordinary"]["ratio"] < 1 and new["S0 | ALL | mix learned | BRPC"]["ordinary"]["ratio"] > new["S0 | ALL | mix learned | BRPC of v5.40"]["ordinary"]["ratio"])
        ok("the report names changed files, the choice, what is outside the list, near returns and what may not be said", all(w in t for w in ("Changed since the launch", "`popular own`", "motion 0.32", "near returns", "What may not be said", "NOT", "DEVELOPMENT, no result")))
        ok("part C has a prediction for both families", {*r["shares"]["predicted"]} == {"A", "B"} and "Family A, saving in MSE" in t and "; observed: " in t and "true: " not in t and "descriptive" in t and "Break-even share from" not in t and "threshold" not in json.dumps(r["shares"]))
        ok("the better `hdp` setting is compared where another one was chosen, and named in the verdict", {k.split(" | ")[0] for k in r["comparisons"] if "SW hdp" in k} == {"A10", "B10"} and "Against `hdp`: A " in t and "SW hdp `hdp" in t)
        ends = [e for q in r["wide"]["ends"].values() for e in q.values()]
        ok("a choice that is not inside the list is called so, beside the word too", any(ends) and t.count("| NOT INSIDE: ") == sum(map(bool, ends)) and t.count("; the choice is not inside the list") == 2 * sum(map(bool, ends)))
        sec = r["cells"]["A10"]["seconds"]
        ok("processor times are given over those of `mix`", "over those of `mix`" in t and "approximately matched" in t and "| 1.00; 1.00 |" in t and set(sec["ordinary"]) == {*A.ARMS, "SW", "SW hdp"})
        for what, name, f, words in (("a test made with another choice", "test_A10_44900", lambda x: x.update(choice="z"), "another choice"), ("another setting", "test_A10_44900", lambda x: x.update(setting="half own"), "not the runs"), ("the same stream twice", "test_A10_44901", lambda x: x.update(digest="A1044900"), "same stream"),
                                     ("a missing run", "test_B0_44901", lambda x: x["runs"]["SW"].pop(), "not the runs"), ("no number", "test_B0_44901", lambda x: x["runs"]["SW"][0]["theta"][3].__setitem__(1, math.nan), "not a number"), ("a changed setting", "setting", lambda x: x["cells"]["A10"].update(winner="half own"), "not the choice"),
                                     ("a changed pick", "pick", lambda x: x["cells"]["S10"]["ALL"].update(winner="z, raw"), "not the choice"), ("another stream in part B", "wide_S0_40900", lambda x: x.update(digest="z"), "not the runs"), ("a walk with other runs", "walk1_S10_40948", lambda x: x["rivals"].popitem(), "not the runs"), ("another launch", "wide_S0_40900", lambda x: x.update(manifest="z"), "not that job")):
            back = changed_record(out, name, f)
            ok(f"refused: {what}", refused(lambda: T.make(out, m, {}), words))
            back()
        back = changed_record(out, "walk1_S0_40948", lambda x: next(iter(x["rivals"].values()))[0].update(broke=[3, "x"]))
        c = next(iter(json.loads((out / "walk1_S0_40948.json").read_text())["rivals"]))
        ok("a configuration that broke down on a choice stream is out", c not in Wd.means(V.tables(out, m, 1)["S0"]["ALL"]))
        back()


# ------------------------------------------------------------------------------------------------------------ the launcher
def launcher(out, dev: str, workers: int = 3, n: str = "v542") -> subprocess.CompletedProcess:
    sh = f"figs/recall/logs/s{n[2:]}_{n}_run.sh"
    env = dict(os.environ, **{f"BRPC_{n.upper()}_DEV": dev, f"BRPC_{n.upper()}_OUT": str(out), f"BRPC_{n.upper()}_WORKERS": str(workers)})
    return subprocess.run(["bash", sh], cwd=V.ROOT, capture_output=True, text=True, env=env)


def t_plan():
    p = V.launch({}, True)
    ok("the study: 60 jobs a round of the walk, 216 of part B's test, 88, 84 and 224 of part A, no settings", [len(V.jobs(k, p)) for k in V.PARTS] == [1, 60] * 3 + [1, 60, 1, 216, 88, 84, 1, 224, 1] and refused(lambda: V.launch(dict(streams="2"), True), "specification"))
    ok("part B comes first, its streams are v5.40's", V.PARTS[0] == "list1" and V.PARTS.index("wide") < V.PARTS.index("choice") and {tuple(v) for v in p["wide"]} == {*map(tuple, S40.units(True))} and {tuple(v) for v in p["walk"]} == {*map(tuple, S40.choice(True))})
    V.precheck()
    ok("the specification has the constants of the code", True)
    ok("the study writes to its folder alone, development to none of the studies'", refused(lambda: V.check_launch("/tmp/x", True), "the study writes to") and refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s40/x"), False), "may not write"))
    sh = Path(V.ROOT, V.LAUNCHER).read_text()
    ok("the launcher watches every file that the runs are made of, and runs the parts in the runner's order", all(c in sh.split('CODE="')[1].split('"')[0].split() for c in V.COMMITTED if not c.startswith(("figs", "docs/notes/v542"))) and "for part in $(for k in 1 2 3; do echo \"list$k walk$k\"; done) finals final pick wide levels choice setting test report; do" in sh and len(V.WALKS) == 3)
    ok("v5.40's records are part of the key", V.basis({}, True)["records"]["v5.40"] == V.of_old(str(V.ROOT / V.OLD)))


def t_launch():
    """v5.40's launcher makes a small folder of its own kind, then ours runs on it to its report."""
    with tempfile.TemporaryDirectory() as d:
        old, out = Path(d) / "old", Path(d) / "out"
        r = launcher(old, "--streams 1 --choice 1 --cells S10 --configs 'C-BRPC-F 1024 noise 0.7,C-BRPC-F 1024 noise 0.5' --batches 63", n="v540")
        ok(f"a small development folder of v5.40 is there {r.stderr[-300:]}", r.returncode == 0 and (old / "report.md").is_file())
        dev = f"--old {old} --cells A10 --batches 63"
        r = launcher(out, dev)
        log = (out / "s42_v542_run.log").read_text()
        ok(f"the launch ends with a report {r.stderr[-300:]}", r.returncode == 0 and "ALLDONE" in log and "MISSING" not in log and (out / "report.md").is_file() and "DEVELOPMENT" in log)
        rep = json.loads((out / "report.json").read_text())
        ok("a verdict needs every cell of the rule", rep["verdict"] is None and (out / "report.md").read_text().startswith("**NO VERDICT"))
        new = json.loads(next(out.glob("walk1_*.json")).read_text())
        ok("the walk ran new configurations", 2 <= len(new["rivals"]) and all(c in Wd.BY_NAME and len(v[0]["theta"]) == 63 for c, v in new["rivals"].items()))
        c, v = next(iter(new["rivals"].items()))
        st = S40.cut(S40.make(S40.Unit("S10", 40949)), 63)
        ok("... each of them as v5.40 would run it, with the stream's own seed", near(A40.paper(st, [Wd.BY_NAME[c]], [40949])[c][0]["theta"], v[0]["theta"], 0))
        w, pick = json.loads(next(out.glob("wide_*.json")).read_text()), json.loads((out / "pick.json").read_text())
        stored = json.loads(next(old.glob("test_*.json")).read_text())
        ok("a choice that v5.40 ran itself is read from its records", all((c in stored["rivals"]) == (c in w["stored"]) and (c not in stored["rivals"] or w["rivals"][c] == stored["rivals"][c]) for c in w["rivals"]) and list(w["rivals"]) == V.wanted(pick, "S10"))
        before = {f.name: f.stat().st_mtime for f in out.glob("*.json")}
        ok("the same command again makes nothing again", launcher(out, dev).returncode == 0 and before == {f.name: f.stat().st_mtime for f in out.glob("*.json")})
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(out, dev.replace("63", "64"))))
        (out / "walk1_S10_40949.json").unlink()
        again = lambda: subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_switch.run_v542", "run", "walk1_S10_40949", "--out", str(out)], cwd=V.ROOT, capture_output=True, text=True)
        stays = lambda r: r.returncode != 0 and "the choice has been made" in r.stderr
        ok("nothing that the choice rests on is run again after a test with it", stays(again()))
        for f in out.glob("wide_*.json"):
            f.unlink()
        ok("... nor after the choice alone", stays(again()))


CHECKS = [f for n, f in list(globals().items()) if n.startswith("t_")]


def main(names) -> int:
    bad = 0
    for f in CHECKS:
        if names and f.__name__ not in names:
            continue
        t0 = time.time()
        try:
            f()
        except AssertionError:
            bad += 1
        print(f"      {f.__name__} {time.time() - t0:.1f} s", flush=True)
    if not names or ASKED:
        bad += bool(ASKED)
        print(f"{'FAIL' if ASKED else 'ok  '}  no check asked for a stream of the study")
    print("ALL OK" if not bad else f"{bad} CHECKS FAILED")
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
