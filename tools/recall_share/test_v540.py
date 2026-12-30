"""Checks of v5.40 (docs/notes/v540_spec.md).  Run from the repository root:

    python -m tools.recall_share.test_v540 [t_streams ...]

On development streams and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one that refuses the study's
numbers, so that it holds with streams.py broken too."""
from __future__ import annotations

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
from scipy.optimize import least_squares
from linear_operator.utils.errors import NanError, NotPSDError
from scipy.special import logsumexp

from calib import pf
from tools.recall_multi.jump import UNIFORM, Student, explore
from tools.recall_noise import arms as A36
from tools.recall_noise import filters as F
from tools.recall_prior import laws
from tools.recall_several.filters import Settings
from tools.recall_versus import rivals as B
from tools.recall_versus import streams as S37

from . import arms as A
from . import motion as Mo
from . import readings as X
from . import report as T
from . import run_v540 as V
from . import simulator as M
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(40000, 40400)}, []                # written out: not what streams.py says
TRUE_RNG, SEED = np.random.default_rng, 40900
F2_JUMPED = A.JUMPED
SMALL = Settings()._replace(stay=256, jump=64, start=256, floor=16)


def watched(key=None):
    """numpy's generator without the study's numbers in the place of a seed."""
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


def near(a, b, by: float = 1e-10) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and bool(np.abs(a - b).max() <= by)


stream = lambda cell, batches=0, seed=SEED: S.cut(S.make(S.Unit(cell, seed)), batches)


# ------------------------------------------------------------------------------------------------------------ the simulator
def t_simulator():
    r, f = TRUE_RNG(4), M.Coupled()
    X_, th = r.random((50, 8)), r.uniform(0, 3, (40, 5))
    want = np.empty((40, 50))
    for i, (a, b, c, d, e) in enumerate(th):             # the specification's formula, a number at a time
        for j, x in enumerate(X_):
            u, v = 2.6 * math.exp(-c * x[2] * (0.5 + x[3])) * math.sin(3 * a * x[0] + 2 * b * x[1]), math.sin(3 * d * x[4] - 2.5 * e * x[5])
            want[i, j] = u + (0.8 + x[6]) * v + 0.5 * x[7] * u * v
    ok("the simulator is the specification's formula, in both precisions", near(f.ysim(X_, th), want, 1e-12) and near(f.ysim32(X_, th), want, 1e-4) and f.ysim32(X_, th).dtype == np.float32)
    ok("more vectors than one part give the same numbers", near(f.ysim(X_, np.tile(th, (300, 1)))[-40:], want, 1e-12))
    step = [np.eye(5)[k] * 1e-5 for k in range(5)]
    ok("its derivatives are those of finite differences", near(f.jacobian(X_, th), np.stack([(f.ysim(X_, th + s) - f.ysim(X_, th - s)) / 2e-5 for s in step], 2), 1e-7))
    mixed = [np.abs(f.ysim(X_, th + 0.3 * (np.eye(5)[j] + np.eye(5)[k])) - f.ysim(X_, th + 0.3 * np.eye(5)[j]) - f.ysim(X_, th + 0.3 * np.eye(5)[k]) + want).max() for j in range(5) for k in range(j)]
    ok("every pair of parameters interacts", min(mixed) > 0.05)
    least = []
    for n in (4, 20):
        for k in range(4):
            x, y = r.random((n, 8)), None
            y = f.ysim(x, r.uniform(0, 3, (1, 5)))[0] + 0.4 * r.standard_normal(n)
            best = min(2 * least_squares(lambda t: y - f.ysim(x, t[None])[0], s, bounds=(0, 3)).cost for s in r.uniform(0.05, 2.95, (60, 5)))
            least.append((n, f.min_sse(x, y), best))
    ok("the noise rule's least SSE is within 3 % of what 60 fits of another optimiser find", all(a <= 1.03 * b + 1e-3 for _, a, b in least) and all(a > 0.5 * b for n, a, b in least if n == 20) or print(least))
    c = r.uniform(0, 3, (3, 5))
    t = M.Truth((540, SEED, 7))
    J, d = f.jacobian(t.X, c[:1])[0], t.delta(t.X, c[0])
    ok("the error leaves the generating theta a stationary point of the fit", np.abs(J.T @ d).max() / len(d) < 1e-9 < np.abs(J.T @ t.raw(t.X, c[0])).max() / len(d))
    many = [M.Truth((540, SEED, 100 + k)) for k in range(60)]
    x, far = r.random((400, 8)), np.array([[1.0] * 5, [1.0] * 4 + [3.0]])
    raw = np.array([[q.raw(x, v) for v in far] for q in many])
    ok("its mean square is 0.10 before the projection, its correlation over a change of 2 in theta exp(-1/2)", abs((raw ** 2).mean() / 0.10 - 1) < 0.12 and abs((raw[:, 0] * raw[:, 1]).mean() / (raw ** 2).mean() - math.exp(-0.5)) < 0.08)
    one = np.tile(r.random(8), (2, 1))
    one[1, 0] = (one[0, 0] + 0.5) % 1.0
    gap = abs(one[1, 0] - one[0, 0])
    pair = np.array([q.raw(one, far[0]) for q in (M.Truth((540, SEED, 200 + k)) for k in range(1500))])
    ok("... and over the inputs that of the length 0.75", abs(np.corrcoef(pair.T)[0, 1] - math.exp(-0.5 * (gap / 0.75) ** 2)) < 0.05)
    # the screen: replay the draws of a stream that refused some
    truth, at, *_, drawn = S.world(SEED)
    g, out = np.random.default_rng([S.TAG, SEED, 3]), []
    S.orders(g)
    while len(out) < drawn["levels"]:
        out.append(g.uniform(0.2, 2.8, 5))
    bad = [v for v in out if not any(near(v, w) for w in at)]
    ok("a refused theta has another basin that fits nearly as well, by another optimiser; the kept ones pass", drawn["refused"] == len(bad) > 0 and all(M.identified(truth, v) for v in at[:3]) and rival_basin(truth, bad[0], r) < 1.3)


def rival_basin(truth, th, r) -> float:
    """The least misfit farther than 0.1 from th, by theta's own."""
    x = r.random((1500, 8))
    z = truth(x, th)
    fits = [least_squares(lambda t: z - truth.fam.ysim(x, t[None])[0], s, bounds=(0, 3)) for s in r.uniform(0.05, 2.95, (60, 5))]
    return min((2 * q.cost for q in fits if np.abs(q.x - th).max() > 0.15), default=math.inf) / float(((z - truth.fam.ysim(x, th[None])[0]) ** 2).sum())


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    u, c = S.units(True), S.choice(True)
    count = lambda cell: [v.seed for v in u if v.cell == cell]
    ok("the study: 48 test streams at 4 rows, the first 24 of them at 20, 12 others for the choice", all(count(k) == [*range(40000, 40048)] for k in ("S10", "S7", "S4", "S0")) and count("T4") == [*range(40000, 40024)] and len(u) == 216 and len(c) == 60 and {v.seed for v in c} == {*range(40200, 40212)}
       and {v.cell for v in c} == {*S.CELLS} and not {v.seed for v in S.choice(False, 6)} & {v.seed for v in S.units(False, 6)})
    ok("no stream of the study is built by a check, nor by anybody but the study", all(refused(lambda: S.make(S.Unit("S4", k), r)) for r in (True, False) for k in (40000, 40200)) and refused(lambda: S.world(40001)) and refused(lambda: S.guard(False, 40399), "alone") and refused(lambda: S.guard(True, 40000), "checks")
       and refused(lambda: S.make(S.Unit("S4", 37900)), "not a stream"))
    s = {k: stream(k) for k in S.CELLS}
    a = s["S10"]
    seen = lambda st: [o in st.order[:i] for i, o in enumerate(st.order)]
    ok("14 changes in every cell, of which 10, 7, 4 and 0 are returns", all(len(v.order) == 15 and (np.diff(v.order) != 0).all() for v in s.values()) and [sum(seen(s[k])) for k in ("S10", "S7", "S4", "S0", "T4")] == [10, 7, 4, 0, 4] and near(np.bincount(a.order), [3] * 5))
    ok("the returns of a lower share are returns of the higher ones, to the same theta", all(near(s[p].theta[10 * i], s[q].theta[10 * i]) and seen(s[q])[i] for p, q in (("S4", "S7"), ("S7", "S10")) for i in range(15) if seen(s[p])[i]))
    ok("a replaced visit has the same new theta in every cell; first visits are the same everywhere", all(near(s[k].theta[10 * i], s["S0"].theta[10 * i]) for k in ("S10", "S7", "S4") for i in range(15) if not seen(s[k])[i]))
    ok("S0 has 15 levels, at least 0.15 apart", len(np.unique(s["S0"].theta, axis=0)) == 15 and min(np.abs(v - w).max() for i, v in enumerate(s["S0"].theta[::10]) for w in s["S0"].theta[::10][:i]) >= 0.15)
    ok("the same inputs and noise in all cells; S4 has the first four rows of T4", a.X.shape == (150, 4, 8) and s["T4"].X.shape == (150, 20, 8) and all(near(v.X, a.X) and near(v.Y - v.info["clean"], a.Y - a.info["clean"]) for k, v in s.items() if k != "T4") and near(s["T4"].X[:, :4], a.X) and near(s["T4"].Y[:, :4], s["S4"].Y))
    ok("the responses are the process at the regime's theta, with noise of sd 0.2", near(s["S7"].info["clean"][77], a.info["truth"](s["S7"].X[77], s["S7"].theta[77])) and abs((s["T4"].Y - s["T4"].info["clean"]).std() / 0.2 - 1) < 0.05)
    x = TRUE_RNG(5).random((40000, 8))
    ok("the true residual variance is that of noise and simulator's error over uniform inputs", np.abs(s["S0"].info["told"][::10] / [float((a.info["truth"].delta(x, v) ** 2).mean()) + 0.04 for v in s["S0"].theta[::10]] - 1).max() < 0.1)
    ok("s2 of a stream is the noise rule's, by this simulator's search", near(a.s2[:9], [max(0.04, a.fam.min_sse(p, q) / 4) for p, q in zip(a.X[:9], a.Y[:9])]) and (s["T4"].s2 > 0.06).mean() > 0.5 and len(stream("S4", 7).info["told"]) == 7 == len(stream("S4", 7).X))
    later = [np.flatnonzero(np.array([o in q[:i] for i, o in enumerate(q)])) for q in (S.orders(TRUE_RNG(k))[4] for k in range(400))]
    base = [np.flatnonzero(np.array([o in q[:i] for i, o in enumerate(q)])) for q in (S.orders(TRUE_RNG(k))[10] for k in range(400))]
    ok("which visits stay returns is chosen without regard to their place", abs(np.mean(np.concatenate(later)) - np.mean(np.concatenate(base))) < 0.3)


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        def look(name, text):
            f = Path(d, name)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            r = U.used(d)
            f.unlink()
            return len(r["used"]), len(r["named"])
        ok("the search finds seeds in names, records and code, and names notes", look("a_40007.json", "{}") == (1, 0) and look("x.json", '{"seed": 40399}') == (1, 0) and look("x.py", "seed = 40949") == (1, 0) and look("m/manifest.json", '["R4", 40223]') == (1, 0) and look("x.md", "seeds 40300") == (0, 1) and look("x.py", "range(40000, 40010)") == (1, 0))
        ok("... and nothing else", look("x.py", "seed = 40400") == (0, 0) and look("x.json", '{"seed": 39900}') == (0, 0) and look("x.py", "for _ in range(40000)") == (0, 0) and look("tools/recall_share/x.py", "seed = 40000") == (0, 0))


# ------------------------------------------------------------------------------------------------------------ the arms
def t_arms():
    u, st, many = S.Unit("S10", SEED), stream("S10", 24), dict(stay=768, jump=192, floor=48)
    ok("the arms: three priors, two noise laws; the main method and the one with learned noise are named", {*A.ARMS} == {f"{p} {q}" for p in ("reset", "mix", "pool") for q in ("rule", "learned")} and (A.PRESENT, A.CANDIDATE) == ("mix rule", "mix learned") == tuple(T.NAMED))
    own, kept = S37.cut(S37.make(S37.Unit("R4", 37900)), 22), A.Several.sample
    A.Several.sample = F.Several.sample
    try:
        ok("on the first family, with the old proposal, the filter is v5.36's to the last digit", all(near(A.one(own, p, q, SMALL, 1).mean, A36.one(own, p, q, SMALL, 1).mean, 0.0) for p in ("reset", "mix") for q in A.NOISES))
    finally:
        A.Several.sample = kept
    # batch 0 has a uniform prior: evidence and mean by plain Monte Carlo
    g, l, x = TRUE_RNG(1), [], []
    for _ in range(40):
        v = g.uniform(0, 3, (100000, 5))
        e = -0.5 * ((st.Y[0].astype(np.float32) - st.fam.ysim32(st.X[0], v)) ** 2).sum(1).astype(float) / st.s2[0]
        l.append(e), x.append(v)
    l, x = np.concatenate(l), np.concatenate(x)
    r = [A.one(S.cut(st, 1), "reset", "rule", Settings(start=16384), n) for n in range(4)]
    w = np.exp(l - logsumexp(l))
    ok("evidence and mean of a first batch are those of four million uniform draws", abs(np.mean([v.lz[0] for v in r]) - logsumexp(l) + math.log(len(l))) < 0.05 and near(np.mean([v.mean[0] for v in r], 0), w @ x, 0.1) or print([v.lz[0] for v in r], logsumexp(l) - math.log(len(l)), [v.mean[0] for v in r], w @ x))
    far_draws(S.cut(st, 16))
    # pool
    before = A.one(st, "mix", "learned", SMALL, 0).mean
    served, tries, serve, sample = {}, {}, F.Memory.serve, A.Several.sample
    for p in ("mix", "pool", "reset"):
        served[p], tries[p] = [], []

        def watch(self, who, told=None, own=(A.Pool if p == "pool" else laws.Memory).serve, to=served[p]):
            to.append(own(self, who, told))
            return to[-1]

        def drawn(self, t, more, to=tries[p]):
            v = sample(self, t, more)
            to.append((t, len(v.theta)))
            return v
        A.Several.sample = drawn
        cls = A.Pool if p == "pool" else laws.Memory
        old = cls.serve
        cls.serve = watch
        try:
            A.one(st, p, "rule", SMALL, 0)
        finally:
            cls.serve, A.Several.sample = old, sample
    ok("`pool` runs on a memory of its own", len(served["pool"]) == 24 == len(served["mix"]))
    late = {p: v[-1] for p, v in served.items()}
    ok("`pool` serves 1/4 uniform and 3/4 on the broad law, `mix` 1/4, 1/2 and 1/4: the same mass outside the uniform part", (late["pool"].new, late["pool"].broad, float(sum(late["pool"].each))) == (0.25, 0.75, 0.0) and near([late["mix"].new, late["mix"].broad, sum(late["mix"].each)], [0.25, 0.25, 0.5]) and late["reset"].new == 1.0)
    ok("before anything is stored all of it is uniform", served["pool"][0].new == 1.0 and served["pool"][0].broad == 0.0 and served["pool"][3].T is None)
    x = TRUE_RNG(2).uniform(0, 3, (200000, 5))
    J = np.exp(late["pool"].density(x, 2)[0])
    ok("... and its density is a density on the box, that broad law included", abs(J.mean() * 3.0 ** 5 - 1) < 0.02 and near(J, 0.25 / 243 + 0.75 * late["pool"].T.density(x), 1e-12))
    known = {p: len(served[p][-1].used) for p in served}
    ok("every prior has the same number of tries: `mix` spends some on the stored regimes", known["mix"] > 0 == known["pool"] and tries["mix"][-1][1] + 256 * known["mix"] == tries["pool"][-1][1])
    ok("the filter's own names are put back, after an error too, and the other arms keep their numbers", F.Memory is laws.Memory and "pool" not in F.PRIORS and near(A.one(st, "mix", "learned", SMALL, 0).mean, before, 0.0) and stops(st) and F.Memory is laws.Memory and "pool" not in F.PRIORS)
    kept, A.BORROWED = A.BORROWED, 0.5
    try:
        a = A.one(st, "pool", "rule", SMALL, 0).mean
    finally:
        A.BORROWED = kept
    F.PRIORS["half"] = "pooled"
    try:
        ok("with 1/2 in place of 3/4 it is v5.32's `pooled`", near(a, F.run(A.Several(st, SMALL, 0), "half", "rule", 0.04).mean, 0.0) and not near(a, A.one(st, "pool", "rule", SMALL, 0).mean, 1e-6))
    finally:
        del F.PRIORS["half"]
    st = S.cut(st, 14)
    r = A.ours(st, u, SMALL, many)
    ok("two runs and a large one of every arm, with random numbers of their own", list(r["runs"]) == list(A.ARMS) == list(r["large"]) and all(near(r["runs"][k][n]["theta"], A.one(st, *k.split(), SMALL, n).mean) for k in ("mix rule", "pool learned") for n in (0, 1))
       and all(len(v) == 1 and near(v[0]["theta"], A.one(st, *k.split(), SMALL._replace(**many), 2).mean) for k, v in r["large"].items()))


def far_draws(st):
    """The numerical fault that a review of v5.40 found: a draw far outside the box has weight zero, but the simulator overflows there, and nan times zero is nan."""
    draws, plain, planted = A.weighted_draws, A.Several.sample, []

    def old(self, t, more):                              # the filter's draws as they were, outside points and all
        g = self.gen(t, F2_JUMPED)
        return A.weighted_draws(self.like, t, Student(*explore(self.like, t, g, *A.SEARCH)), UNIFORM["student"], self.a.jump + more if t else self.a.start, g)

    def with_one(*a):
        v = draws(*a)
        j = np.flatnonzero(~np.isfinite(v.logv))
        if len(j):
            v.theta[j[0]] = (1.5, 1.5, -65.0, 1.0, 1.2)
            planted.append(j[0])
        return v

    def means(sample, drawn, of):
        A.Several.sample, A.weighted_draws = sample, drawn
        try:
            with np.errstate(all="ignore"):
                return [A.one(of, *k.split(), SMALL, 0) for k in A.ARMS]
        finally:
            A.Several.sample, A.weighted_draws = plain, draws
    same = lambda p, q: all(np.array_equal(getattr(a, k), getattr(b, k)) for a, b in zip(p, q) for k in ("mean", "lz", "present", "noise"))
    ok("without a far draw every arm has the numbers it had before the draws outside the box were moved, to the last bit", same(means(plain, draws, st), means(old, draws, st)))
    X_, Y = st.X.copy(), st.Y.copy()
    X_[:, 0] = (0.5, 0.5, 0.99, 0.99, 0.0, 0.8, 0.5, 0.9)
    Y[:, 0] = [st.fam.ysim(x[:1], v[None])[0, 0] for x, v in zip(X_, st.theta)]
    st = replace(st, X=X_, Y=Y)
    ok("a draw at theta3 = -65 made the means nan under both noise laws", all(np.isnan(v.mean).any() for v in means(old, with_one, st)) and planted)
    got = means(plain, with_one, st)
    ok("... and no longer does: the numbers are finite and those of the same run without that draw", all(np.isfinite(v.mean).all() and np.isfinite(v.lz).all() for v in got) and same(got, means(plain, draws, st)))
    v = A.Several(st, SMALL, 0).sample(3, 400)
    out = ~np.isfinite(v.logv)
    ok("the draws outside the box keep weight zero", 0 < out.sum() < len(out) and (v.theta[out] == 1.5).all() and ((v.theta >= 0) & (v.theta <= 3)).all())


def stops(st) -> bool:
    kept, A.Several = A.Several, None
    try:
        A.one(st, "pool", "rule", SMALL, 0)
    except TypeError:
        return True
    finally:
        A.Several = kept
    return False


def t_motion():
    st, seen, walk = stream("S10", 24), [], pf.random_walk_move
    names = ("C-BRPC-F 1024 noise 0.5", "B-BRPC-F 16384 h 0.40 noise 0.35")
    small = lambda n, s=0.08: Mo.BY_NAME[n]._replace(particles=1024, scale=s)
    ok("the rival's list is v5.37's, with the paper's scale; each has two relatives, at half and double", [c.name for c in Mo.CONFIGS] == list(B.BY_NAME) and len(Mo.BY_NAME) == 99 and all(c.scale == 0.08 for c in Mo.CONFIGS) and Mo.moved(names[:1]) == [f"{names[0]} motion 0.04", f"{names[0]} motion 0.16"] and Mo.BY_NAME[f"{names[1]} motion 0.16"] == ("B-BRPC-F", 16384, 0.4, 0.35, 0.16))
    own = {n: B.run(st, B.Config(*small(n)[:4]), 3) for n in names}
    ok("at 0.08 the runs are v5.37's to the last digit, on the second family too", all(near(A.paper(st, [small(n)], [3])[small(n).name][0][k], own[n][k], 0.0) for n in names for k in ("theta", "mass", "noise")) and all(v["broke"] is None for v in own.values()))
    pf.random_walk_move = lambda th, s: (seen.append(s), walk(th, s))[1]
    try:
        for s in (0.04, 0.16):
            seen.clear()
            r = A.paper(st, [small(n, s) for n in names], [3])
            ok(f"at {s} every move of every expert has that scale, and the estimates are others", len(seen) > 20 and {*seen} == {s} and list(r) == [small(n, s).name for n in names] and sum(v[0]["restarts"] for v in r.values()) > 0 and not any(near(r[small(n, s).name][0]["theta"], own[n]["theta"], 1e-6) for n in names))
        seen.clear()
        b = Mo.Config("C-BRPC-F", 512, None, 0.5)
        kept, B.LARGE = B.LARGE, 2048
        try:
            r = A.large(S.cut(st, 12), [b, b._replace(particles=1024), b._replace(scale=0.16)], [3])
        finally:
            B.LARGE = kept
        a = [v[0]["theta"] for v in r.values()]
        ok("large runs keep the scale; two that differ in their particles alone share one", {*seen} == {0.08, 0.16} and near(a[0], a[1], 0.0) and not near(a[0], a[2], 1e-6))
    finally:
        pf.random_walk_move = walk
    settings, numerical, step = B.P.settings, B.numerical, B.step

    def breaks(e):
        def f(calib, s, t):
            try:
                raise e
            except Exception as x:
                if B.numerical(x):
                    raise B.Broken(str(x)) from x
                raise
        B.step = f
        try:
            return A.paper(st, [small(names[0])], [3])[small(names[0]).name][0]["broke"]
        except Exception as x:
            return type(x)
        finally:
            B.step = step
    ok("a matrix that is not positive definite and a number that is none are breakdowns, other errors stop the job", [breaks(e) for e in (NotPSDError("a"), NanError("b"), RuntimeError("out of memory"), TypeError("c"))] == [(0, "a"), (0, "b"), RuntimeError, TypeError] and not B.numerical(NanError("b")))
    ok("v5.37's own names are put back, after an error too", (B.P.settings, B.numerical) == (settings, numerical))
    ok("settings at an end of their list are named", [Mo.ends(n) for n in ("B-BRPC-F 16384 h 0.40 noise 0.35", "B-BRPC-F 16384 h 0.10 noise rule motion 0.16", "C-BRPC-F 1024 noise 0.7", "C-BRPC-F 1024 noise 1.0", "B-BRPC-F 16384 h 0.05 noise 0.7")]
       == ["hazard 0.4 is the highest; sigma 0.35 is the lowest", "motion 0.16 is the highest", "none", "sigma 1 is the highest", "hazard 0.05 is the lowest; sigma 0.7 is the highest"])


# ------------------------------------------------------------------------------------------------------------ readings and report
def two(a, b=None, w=None) -> dict:
    g = lambda v: dict(ratio=math.sqrt(v[0] * v[1]), low=v[0], high=v[1])
    p = dict(ordinary=g(a), large=g(b or a))
    return dict(p, word=w or X.judged(p["ordinary"], p["large"]))


GOOD, FAINT, FLAT, BAD, SPLIT, WIDE = two((0.4, 0.7)), two((0.8, 0.95)), two((0.96, 1.04)), two((1.02, 1.3)), two((0.9, 0.99), (0.9, 1.03)), two((0.8, 1.2))


def t_readings():
    ok("large runs must say the same", [v["word"] for v in (GOOD, FAINT, FLAT, BAD, SPLIT, WIDE)] == ["BETTER", "BETTER", "UNDECIDED", "WORSE", "WITHHELD", "UNDECIDED"])
    ok("the claims go from the highest share down", X.ALL == ("S10", "S7", "S4", "S0") and X.SHARES == dict(S10="10/14", S7="7/14", S4="4/14", S0="0", T4="4/14 at 20 rows"))
    c = lambda *v: X.claims(dict(zip(X.ALL, v)), X.ALL)
    ok("a claim ends at the first share that is not better, and says how far it holds", c(GOOD, GOOD, FAINT, GOOD) == ("AT EVERY SHARE ASKED", "S0", "By at least 15 % at 10/14, 7/14, 0.") and c(GOOD, FAINT, FLAT, GOOD)[:2] == ("DOWN TO", "S7") and c(BAD, GOOD, GOOD, GOOD)[:2] == ("NO MINIMUM SHARE ESTABLISHED", None) == c(SPLIT, GOOD, GOOD, GOOD)[:2])
    ok("... why it ends, and that a better word below is no claim", "Ends at 4/14: not shown" in c(GOOD, FAINT, FLAT, GOOD)[2] and "Below that, no claim: 0 BETTER." in c(GOOD, FAINT, FLAT, GOOD)[2] and "Ends at 10/14: the error is LARGER" in c(BAD, GOOD, GOOD, GOOD)[2] and "nothing is said" in c(GOOD, SPLIT, GOOD, GOOD)[2])
    ok("the cost has its word and its bound", X.cost(two((1.01, 1.09))) == ("WORSE", "a loss above 10 % excluded") and X.cost(two((0.98, 1.05), (0.98, 1.12))) == ("UNDECIDED", "a loss above 10 % NOT excluded") and X.cost(dict(FLAT, word="no interval"))[0] == "no interval")
    ok("Q3 at one share: every outcome", [X.recognised(v) for v in (GOOD, BAD, FLAT, WIDE, SPLIT, two((0.96, 1.04), (0.94, 1.04)))] == ["`mix` BEATS `pool`", "`pool` BEATS `mix`", "`pool` IS AS GOOD, a gain of `mix` above 5 % excluded", "UNDECIDED", "WITHHELD", "UNDECIDED"])
    ok("Q4: a loss on all batches goes before a gain at returns", [X.lead(*v) for v in ((GOOD, BAD), (BAD, GOOD), (FLAT, GOOD), (SPLIT, GOOD), (FLAT, FLAT), (SPLIT, BAD))] == ["THE LEAD IS THERE", "REVERSED: BRPC IS BETTER", "GAIN AT RETURNS SHOWN, ALL BATCHES UNRESOLVED", "GAIN AT RETURNS SHOWN, ALL BATCHES UNRESOLVED", "NO LEAD SHOWN", "NO LEAD SHOWN"])
    ok("the trend", [X.trend(v)[:19] for v in (GOOD, BAD, FLAT, SPLIT)] == ["THE RATIO IS LOWER ", "THE RATIO IS HIGHER", "NOT SHOWN TO DIFFER", "WITHHELD"])
    h = X.harm({"a": BAD, "b": SPLIT, "c": GOOD, "d": FLAT})
    ok("harm is listed place by place, and what is withheld is counted and named", h == ("HARM at 1 of 4 places; 1 WITHHELD, 0 without an interval", "a 1.15.  Withheld: b.") and X.harm({"c": GOOD})[0] == "HARM NOT SHOWN at any of 1 places; 0 WITHHELD, 0 without an interval")


C1, C2 = "C-BRPC-F 1024 noise 0.5", "C-BRPC-F 16384 noise 0.5"          # they differ in their particles alone
ERR = {"reset rule": 0.67, "mix rule": 0.5, "pool rule": 0.55, "reset learned": 0.6, "mix learned": 0.3, "pool learned": 0.4}
FEWER = dict(S10=1.0, S7=1.1, S4=1.2, S0=1.4, T4=0.9)                    # what the share does to `mix`
THEIRS = dict(S10=1.0, S7=1.02, S4=1.04, S0=1.06, T4=0.8)                # and to the rival


def size(arm: str, cell: str) -> float:
    return ERR[arm] * (FEWER[cell] if arm.startswith("mix") else 1.0) * (0.7 if cell == "T4" else 1.0)


def records(d, cells: str = None, streams: int = 3) -> dict:
    """A folder with made-up records.  The error of an arm is size() in every batch; of the rival C1 1.0 early in a regime and 0.4 later, of C2 0.8 always, times THEIRS, with half and double the motion scale 1.1 and 1.2 times that; its mass is 1.  All errors of the large runs are 1.1 times as large."""
    m = dict(study=V.VERSION, development=True, commit="c" * 40, key="k" * 64, plan=V.launch(dict(streams=str(streams), configs=f"{C1},{C2}", **(dict(cells=cells) if cells else {})), False))
    V.write_json(f"{d}/manifest.json", m)

    def put(name, x):
        V.write_json(f"{d}/{name}.json", dict(x, version=V.VERSION, name=name, manifest=m["key"], development=True, job_seconds=3600.0))

    def head(u):
        seg = [[i * 4, 4, [0, 1, 0, 2, 1][i] if S.CELLS[u.cell].returns else i] for i in range(5)]
        return dict(unit=list(u), digest=f"{u.cell}{u.seed}", truth=np.ones((20, 2)).tolist(), segments=seg), TRUE_RNG([1, u.seed, len(u.cell), sum(map(ord, u.cell))])

    def paper(r, u, broke=None, more=1.0):
        early = np.arange(20) % 4 < 2
        return {f"{c}{w}": [dict(theta=(1 + np.outer(e * by * more * THEIRS[u.cell] * math.exp(0.004 * r.standard_normal()), [1, 1])).tolist(), mass=[1.0] * 20, noise=[0.2] * 20, restarts=3, broke=broke if c == C1 else None, seconds=5.0 if c == C1 else 7.0) for _ in range(2)] for w, by in (("", 1.0), (" motion 0.04", 1.1), (" motion 0.16", 1.2)) for c, e in ((C1, np.where(early, 1.0, 0.4)), (C2, np.full(20, 0.8)))}
    for name, u in V.jobs("choice", m["plan"]).items():
        h, r = head(u)
        put(name, dict(h, rivals={c: v[:1] for c, v in paper(r, u).items() if c in (C1, C2)}))
    if m["plan"]["choice"]:
        put("shortlist", V.listed(d, m))
        for name, u in V.jobs("again", m["plan"]).items():
            h, r = head(u)
            short = V.record(d, "shortlist", m)
            put(name, dict(h, rivals={**{c: paper(r, u)[c][:1] for c in short["names"][u.cell]}, **{c: paper(r, u)[c] for c in short["moved"][u.cell]}}))
        put("selection", V.chosen(d, m))
    for name, u in V.jobs("test", m["plan"]).items():
        h, r = head(u)

        def go(arm, more=1.0):
            return dict(theta=np.full((20, 2), 1 + size(arm, u.cell) * more * math.exp(0.004 * r.standard_normal())).tolist(), noise=[[0.05, 0.1, 0.2]] * 20, change=[0.9 if t in (4, 8, 12, 16) else 0.05 for t in range(20)], recorded=4, seconds=1.0, archive=[0] * 10 + [6] * 10)
        x = dict(h, told=[0.1] * 20, rule=[0.04] * 20, drawn={}, runs={a: [go(a), go(a)] for a in A.ARMS}, large={a: [go(a, 1.1)] for a in A.ARMS})
        if m["plan"]["choice"]:
            want = [c.name for c in V.wanted(V.record(d, "selection", m), u.cell)]
            p, q = paper(r, u), paper(r, u, more=1.1)
            x.update(rivals={c: p[c] for c in want}, rivals_large={c: q[c][:1] for c in want}, selection=V.sha256(Path(d) / "selection.json"))
        put(name, x)
    return m


def t_choice():
    """The choice is v5.37's code; what is new here is that every cell has a rival, and the names of the cells."""
    with tempfile.TemporaryDirectory() as d:
        m = records(d, streams=1)
        c = V.fixed(d, m, "selection")["cells"]
        ok("a configuration is chosen for RET and one for ALL in every cell; without returns for ALL alone", list(c) == ["S10", "S7", "S4", "S0", "T4"] and all(list(v) == (["ALL"] if k == "S0" else ["RET", "ALL"]) for k, v in c.items()))
        ok("the best for RET is not the best for ALL here, and both run on the test streams", all(c[k]["ALL"]["winner"] == f"{C1}, clipped" for k in c) and c["S4"]["RET"]["winner"] == f"{C2}, clipped" and [k.name for k in V.wanted(dict(cells=c), "S4")] == [C2, C1])
        f = Path(d) / "again_S4_40949.json"
        old = f.read_text()
        x = json.loads(old)
        x["rivals"][C2][0]["broke"] = [3, "planted"]
        f.write_text(json.dumps(x))
        g = V.chosen(d, m)["cells"]["S4"]["RET"]
        ok("a configuration that broke down in either repetition is out, and named", g["winner"] == f"{C2} motion 0.04, clipped" and {V.config_of(k) for k in g["gone"]} == {C2})
        ok("a choice that its records do not give is refused", refused(lambda: V.fixed(d, m, "selection"), "not the choice"))
        x["rivals"][C2][0].update(broke=None, theta=np.full((20, 2), 1 + 1.5).tolist())
        f.write_text(json.dumps(x))
        one = lambda *v: V.tables(d, m, *v)[0]["S4"]["RET"][f"{C2}, clipped"]["S4_40949"]
        first = json.loads(Path(d, "choice_S4_40949.json").read_text())["rivals"][C2][0]["theta"][0][0] - 1
        ok("the choice pools both repetitions, the shortlist has the first alone", near(one("again", V.listed(d, m)), math.sqrt((first ** 2 + 1.5 ** 2) / 2)) and near(one("choice"), first))
        x = json.loads(old)
        moved = f"{C1} motion 0.16"
        ok("the second round has the shortlist's second repetition, and both of the best ones with half and double the motion scale", {k: len(v) for k, v in x["rivals"].items()} == {C2: 1, C1: 1, f"{C2} motion 0.04": 2, f"{C2} motion 0.16": 2, f"{C1} motion 0.04": 2, moved: 2})
        for v in x["rivals"][moved]:
            v["theta"] = np.full((20, 2), 1.01).tolist()
        f.write_text(json.dumps(x))
        c = V.chosen(d, m)["cells"]["S4"]
        ok("a moved scale can be chosen, and then runs on the test streams", c["ALL"]["winner"] == f"{moved}, clipped" == c["RET"]["winner"] and V.wanted(dict(cells=dict(S4=c)), "S4") == [Mo.BY_NAME[moved]] and Mo.BY_NAME[moved].scale == 0.16)
        x["rivals"][moved].pop()
        f.write_text(json.dumps(x))
        ok("... on as many repetitions as the others", refused(lambda: V.chosen(d, m), "repetitions"))
        f.write_text(old)
        at = [k.name for k in Mo.CONFIGS]
        kept, V.choose = V.choose, lambda t: dict(winner="", means={f"{at[k]}, {w}": 0.1 * k + (w == "raw") for k in range(6) for w in ("raw", "clipped")} | {f"{at[9]}, raw": None}, gone={})
        try:
            ok("the shortlist has the 3 best configurations of every score by their best reading, and names the relatives of the first", V.listed(d, m)["names"]["S4"] == at[:3] and V.listed(d, m)["moved"]["S4"] == Mo.moved(at[:1]))
        finally:
            V.choose = kept
        e = V.rival_errors([dict(theta=[[1.6], [2.0]], mass=[0.8, 0.5])], [[2.0], [3.0]], [[0, 2, 0]])
        ok("the four readings: divided by the experts' mass or not, clipped or not", near(e["normalised"]["ALL"], math.sqrt(1 / 2)) and near(e["normalised and clipped"]["ALL"], 0.0, 1e-6) and near(e["raw"]["ALL"], math.sqrt((0.16 + 1) / 2)) and list(e)[0] == "clipped")
        real, V.read_manifest = V.read_manifest, lambda out, r: m
        try:
            Path(d, "test_S0_40900.json").rename(Path(d, "kept.json"))
            ok("neither a choice job nor the selection is made again after the selection", all(refused(lambda: V.run(n, d, False), "has been made") for n in ("choice_S4_40949", "shortlist", "again_S4_40949", "selection")))
            Path(d, "selection.json").unlink()
            ok("the choice is not made after a test job, and a test job waits for it", refused(lambda: V.run("selection", d, False), "after a job that uses it") and refused(lambda: V.run("test_S0_40900", d, False), "not there yet"))
        finally:
            V.read_manifest = real


def t_report():
    with tempfile.TemporaryDirectory() as d:
        m = records(d)
        r = T.make(d, m, {"docs/notes/v540_spec.md": "x"})
        a, md, q = r["answers"], r["markdown"], r["comparisons"]
        whole = math.sqrt((1 + 0.16) / 2)
        want = {(c, s, x, y): size(x, c) / (size(y, c) if y != "BRPC" else THEIRS[c] * (0.8 if s == "RET" else 0.4 if s == "LATE" else 1.0 if s == "FIRST" else whole)) for c in S.CELLS for s in S.scores(c) for x, y in
                [(x, "BRPC") for x in A.ARMS] + [(f"{p} {n}", f"{o} {n}") for n in A.NOISES for p, o in (("mix", "reset"), ("mix", "pool"), ("pool", "reset"))] + [("mix learned", "mix rule")]}
        ok("every ratio is that of its own two arms, cell and score, in both kinds of runs; the rival on RET is the one chosen for RET", {" | ".join(k) for k in want} == {*q} and all(abs(q[" | ".join(k)][w]["ratio"] / v - 1) < 0.02 for k, v in want.items() for w in ("ordinary", "large")))
        main, noisy = "mix rule", "mix learned"
        level = lambda c, w, x, s: np.mean(list(r["cells"][c][w][x][s].values()))
        ok("the large runs are the large runs' records, ours and the rival's", all(abs(level(c, "large", x, "ALL") / level(c, "ordinary", x, "ALL") - 1.1) < 0.02 for c in S.CELLS for x in (*A.ARMS, "BRPC")))
        cells = T.gather(Path(d), m)[0]
        other = lambda k, v: T.asked(cells, {**T.judged(cells)[0], k: v})
        ok("Q4 is read in S10 on ALL and RET, and nowhere else", other(("S10", "ALL", main, "BRPC"), BAD)[T.Q4][main][0] == "REVERSED: BRPC IS BETTER" and other(("S10", "ALL", main, "BRPC"), FLAT)[T.Q4][main][0] == "GAIN AT RETURNS SHOWN, ALL BATCHES UNRESOLVED" and other(("S7", "ALL", main, "BRPC"), BAD)[T.Q4][main][0] == "THE LEAD IS THERE")
        ok("Q4 is read first, at 10/14, beside v5.37's numbers", list(a)[0] == T.Q4 and a[T.Q4][main][0] == "THE LEAD IS THERE" and "the lead at returns alone" in a[T.Q4][main][1] and "three things at once" in a[T.Q4][main][1] and "0.752" in a[T.Q4][noisy][1])
        ok("Q1: against BRPC; the filter alone against it", a[T.Q1][main][0] == "AT EVERY SHARE ASKED" == a[T.Q1][noisy][0] and a[T.ALONE][noisy][0] == "AT EVERY SHARE ASKED" and a[T.ALONE][main][0] == "AT EVERY SHARE ASKED")
        ok("Q2: against the same filter without borrowing, down to the lowest share that shows it; the cost at 0", a[T.Q2][main] == ["DOWN TO 4/14", "By at least 15 % at 10/14, 7/14.  Ends at 0: the error is LARGER."] and a[T.PRICE][main][0] == "WORSE" and a[T.Q2][noisy][0] == "AT EVERY SHARE ASKED" and a[T.PRICE][noisy][0] == "BETTER")
        ok("Q3: against `pool`, the claim and share by share", a[T.Q3][main][0] == "`mix` BEATS `pool`: DOWN TO 10/14" and "10/14 `mix` BEATS `pool`; 7/14 `pool` IS AS GOOD, a gain of `mix` above 5 % excluded; 4/14 `pool` BEATS `mix`; 0 `pool` BEATS `mix`." in a[T.Q3][main][1] and a[T.Q3][noisy][0] == "`mix` BEATS `pool`: DOWN TO 4/14" and "less mass on new levels" in a[T.Q3][main][1])
        ok("`pool` against both others", a[T.POOLED][main][0].count("BETTER") == 4 and "Against BRPC: 10/14 BETTER" in a[T.POOLED][main][1])
        s = T.shift(T.gather(Path(d), m)[0], main, "BRPC")["ordinary"]["ratio"]
        ok("the trend is the ratio at 10/14 over that at 0", abs(s / (1.06 / 1.4) - 1) < 0.02 and a[T.TREND][main][0] == "against BRPC: THE RATIO IS LOWER AT 10/14 THAN AT 0; against `reset`: THE RATIO IS LOWER AT 10/14 THAN AT 0" and T.span(q["T4 | ALL | mix rule | BRPC"]["ordinary"]) in a[T.TWENTY][main][0])
        ok("harm is looked for in every place", " of 54 places" in a[T.HARM][main][0] and " of 72 places" in a[T.HARM][noisy][0] and "0 ALL against `pool rule` 1.27" in a[T.HARM][main][1] and "10/14 LATE against BRPC 1.25" in a[T.HARM][main][1] or print(a[T.HARM]))
        ok("a rival that is no better than the middle of the box is named", (lambda v: v[0] == "NOT EVERYWHERE" and "10/14 RET 1.6" in v[1] and "WORSE" in v[1])(a["Is BRPC itself better than a constant, the middle of the box?"]["both"]))
        ok("the curve has every share, and no threshold", "| ALL, ordinary runs | 10/14 | 7/14 | 4/14 | 0 | 4/14 at 20 rows |" in md and "No threshold between the shares tested" in md)
        ok("development and changed files are named; the report is short", "DEVELOPMENT, no result" in md and "Changed since the launch" in md and md.index("## The answers") < 700 and len(md.split("\n")) < 310 and "15 test streams of 3 seeds" in md)
        e = T.by_coordinate([[[1.0, 0.0]] * 2 + [[0.0, 3.0]] * 2, [[1.0, 0.0]] * 2 + [[0.0, 1.0]] * 2], np.zeros((4, 2)), [[0, 4, 0]])
        ok("the error by coordinate: mean squares over all batches and from a regime's third on, for ours and for BRPC as chosen for ALL", near(e, [[0.5, 2.5], [0.0, 5.0]]) and "| S10 | `mix rule` | 0.50 0.50 | 0.50 0.50 | 50 50 |" in md and "| S10 | BRPC | 0.76 0.76 | 0.40 0.40 | 50 50 |" in md)
        ok("levels and stored regimes of every cell", all(f"| {k} | `mix rule` | " in md and f"| 4.0 | {n} | 6.0, 3.0 |" in md for k, n in (("S10", 5), ("S7", 8), ("S4", 11), ("S0", 15))))
        ok("the times of the settings for RET and for ALL stand apart", "BRPC as chosen for RET 7, BRPC as chosen for ALL 5" in md and "BRPC as chosen for RET" not in md.split("S0 reset rule")[1].split("; T4")[0])
        ok("the choice says what lies at an end of its list and what the paper's own scale gave", f"| S10 | RET | {C2} motion 0.04" not in md and f"| S10 | ALL | {C1}, clipped (" in md and "| at an end of its list |" in md and f") | none | {C1}, clipped (" in md)
        f = Path(d) / "test_S4_40901.json"
        old = f.read_text()
        for new, words in ((old.replace("S440901", "S440900"), "same stream"), (old.replace(m["key"], "0" * 64), "not that job"), (old.replace('"mix rule"', '"mix rule!"'), "not the runs"), (old.replace(json.loads(old)["selection"], "0" * 64), "another choice"), (old.replace("rivals_large", "rivals_big"), "not the runs")):
            f.write_text(new)
            ok(f"refused: {words}", refused(lambda: T.gather(Path(d), m), words))
        x = json.loads(old)
        x["runs"]["mix rule"][0]["theta"][3][0] = None
        f.write_text(json.dumps(x))
        ok("an estimate that is no number is refused", refused(lambda: T.gather(Path(d), m), "not a number"))
        x = json.loads(old)
        x["rivals_large"][C1][0].update(broke=[3, "planted"], theta=np.full((20, 2), 3.0).tolist())
        f.write_text(json.dumps(x))
        r = T.make(d, m, {})
        md, a, q, full = r["markdown"], r["answers"], r["comparisons"], r["complete"]
        ok("a breakdown on a test stream counts, and is reported with budget, repetition and batch", f"its last valid value: S4 40901 {C1}, large run 1, batch 4 (planted)" in md and q["S4 | ALL | mix rule | BRPC"]["large"]["ratio"] < 0.6)
        ok("... the answers about BRPC name it, with the answer over complete streams beside it", "BRPC broke down at 4/14 " in a[T.Q1][main][1] and "ALL (1 streams)" in a[T.Q1][main][1] and "over complete streams alone: AT EVERY SHARE ASKED." in a[T.Q1][main][1] and "broke down" in a[T.HARM][noisy][1] and "broke down" not in a[T.Q2][main][1] + a[T.Q3][main][1] and full["S4 | ALL | mix rule | BRPC"]["large"]["n"] == 2)
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, cells="S10,S0"), {})
        ok("without all cells there are numbers and no answer", r["answers"] == {} and "not every cell" in r["markdown"] and "### S0" in r["markdown"])


# ------------------------------------------------------------------------------------------------------------ the launch
def launcher(out, dev: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V540_DEV=dev, BRPC_V540_OUT=str(out), BRPC_V540_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    ok("the constants are the specification's", not refused(V.precheck))
    ok("the study is 60 choice jobs, the shortlist, 60 second repetitions, the selection, 216 test jobs and the report, and takes no settings", (lambda p: [len(V.jobs(k, p)) for k in V.PARTS] == [60, 1, 60, 1, 216, 1] and len(p["configs"]) == 33 and not p["batches"])(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s37/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has every file that makes a record, and none of this package that only reads records", all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and all(f"tools/{f}.py" in V.USED or (V.ROOT / "tools" / f.split("/")[0]).is_symlink() for f in ("recall_noise/filters", "recall_versus/rivals", "recall_versus/arms", "recall_multi/jump", "recall_range/streams", "recall_prior/laws"))
       and "tools/recall_share/simulator.py" in code and {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code and {f.name for f in (V.ROOT / "tools/recall_share").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v540.py", "faults_v540.py"})
    text = (V.ROOT / V.LAUNCHER).read_text()
    ok("the launcher counts uncommitted files of every package that is used", {"tools/" + m.split(".")[1] for m in sys.modules if m.startswith("tools.recall_")} <= {*text.split()})
    with tempfile.TemporaryDirectory() as d:
        dev = f"--streams 1 --choice 1 --cells S10 --configs '{C1},{C2}' --batches 63"          # both streams have a return by then
        name, first = f"test_S10_{SEED}", "choice_S10_40949"
        Path(d, f"{first}.json").mkdir()                 # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s40_v540_run.log").read_text()
        ok("a failed job ends the launcher with 1, and no later part starts", r.returncode == 1 and f"DONE {first} rc=1" in log and f"MISSING {first}" in log and "PART shortlist" not in log)
        Path(d, f"{first}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s40_v540_run.log").read_text()
        ok("the same command resumes: choice, shortlist, second repetitions, selection, test, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        x, c = json.loads(Path(d, f"{name}.json").read_text()), json.loads(Path(d, "selection.json").read_text())["cells"]["S10"]
        go = lambda k, seed: A.paper(st, [k], [seed])[k.name][0]["theta"]
        want = [c[s]["winner"].rsplit(", ", 1)[0] for s in ("RET", "ALL")]
        st = S.cut(S.make(S.Unit("S10", SEED)), 63)
        big = Mo.BY_NAME[want[0]]._replace(particles=65536)
        ok("a test stream has the chosen configurations, twice, and once with 65,536 particles, and our six arms", list(x["rivals"]) == [*dict.fromkeys(want)] == list(x["rivals_large"]) and near(x["rivals_large"][want[0]][0]["theta"], go(big, SEED + 2000000), 1e-9)
           and near(x["rivals"][want[0]][1]["theta"], go(Mo.BY_NAME[want[0]], SEED + 1000000), 1e-9) and list(x["runs"]) == list(A.ARMS))
        x, y = (json.loads(Path(d, f"{k}_S10_40949.json").read_text())["rivals"] for k in ("choice", "again"))
        st = S.cut(S.make(S.Unit("S10", 40949)), 63)
        ok("the two repetitions of the choice have the seeds that a test stream's have", near(x[C1][0]["theta"], B.run(st, B.BY_NAME[C1], 40949)["theta"], 1e-9) and near(y[C1][0]["theta"], B.run(st, B.BY_NAME[C1], 40949 + 1000000)["theta"], 1e-9)
           and all(near(y[k][n]["theta"], go(Mo.BY_NAME[k], 40949 + n * 1000000), 1e-9) for k in list(y)[-2:] for n in (0, 1)) and all("motion" in k for k in list(y)[-2:]))
        made = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("--batches 63", "--batches 64"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_share/simulator.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_share.run_v540", "run", name, "--out", d], capture_output=True, text=True, cwd=V.ROOT)          # as a job is started
        ok("changed code is refused by a job", r.returncode == 1 and "changed since the launch: code tools/recall_share/simulator.py;" in r.stderr)


TESTS = [t_simulator, t_streams, t_unused, t_arms, t_motion, t_readings, t_choice, t_report, t_launch]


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
