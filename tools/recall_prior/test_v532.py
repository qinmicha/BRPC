"""Checks of v5.32 (docs/notes/v532_spec.md).  Run from the repository root:

    python -m tools.recall_prior.test_v532 [t_weights ...]

On development streams, made-up archives and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator and the builder of R4
are replaced here by ones that refuse the study's numbers, so that it holds with streams.py broken too; at the end nobody may have asked them.  faults_v532.py puts faults into a copy of the package
and expects these checks to fail."""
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
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import multivariate_t
from scipy.stats import t as student

from tools.recall_compare import streams as S4
from tools.recall_learn import filters as F1
from tools.recall_several import filters as F5
from tools.recall_several import streams as S5

from . import arms as A
from . import filters as F
from . import laws as L
from . import readings as X
from . import report as T
from . import run_v532 as V
from . import scores as C
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(32100, 32300), *range(4700, 4740)}, []                          # written out: not what streams.py says
TRUE_RNG, TRUE_MAKE = np.random.default_rng, S4.make


def watched(key=None):
    """numpy's generator without the study's seeds."""
    if key is not None and any(int(v) in STUDY for v in np.atleast_1d(key).ravel()):
        ASKED.append(key)
        raise SystemExit("a generator was asked for a stream of the study by a check")
    return TRUE_RNG(key)


def watched_make(u, real):
    if {u.seed, u.split, u.particle} & STUDY:
        ASKED.append(u)
        raise SystemExit("a redraw of the study was asked for by a check")
    return TRUE_MAKE(u, real)


np.random.default_rng, S4.make = watched, watched_make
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


near = lambda a, b, tol=1e-9: float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) < tol


@lru_cache(None)
def plant():
    """(recall_refit's Shared, Plant, key, theta in box units, segments) of an old redraw under A."""
    st = S.plant(S.Unit("R4", *S.OLD[0]))
    v = S4.seen(st)
    o = A.O.Ours(v, V.V22.loaded(V.basis({"streams": "1"}, False), ["A"])[0], None)
    like = A.Plant(o.sh, "A", None)
    lo, hi = float(like.minutes(0.0)), float(like.minutes(L.BOX))
    return o.sh, like, A.PF.key(v.part, v.seed, v.split, v.repetition), (np.asarray(v.theta)[:, None] - lo) / (hi - lo) * L.BOX, [(a, n, int(v.level[a])) for a, n in v.segments], (lo, hi)


def cloud(state: int, mean, sd: float = 0.02, seed: int = 0) -> L.Cloud:
    mean = np.asarray(mean, float)
    x = np.clip(mean + sd * TRUE_RNG([7, state, seed]).standard_normal((F.ATOMS, len(mean))), 0.0, L.BOX)
    return L.Cloud(state, x.mean(0), np.cov(x.T).reshape(len(mean), len(mean)), x)


def memory(arm: str, means, **more) -> L.Memory:
    m = L.Memory(arm)
    for i, v in enumerate(means):
        c = cloud(i, v, **more)
        m.close(10 * i + 11, 10 * i, 10 * i + 9, c.mean, c.cov, c.law)
    return m


# ------------------------------------------------------------------------------------------------------------ the laws
def t_weights():
    """a_0, a_k and b of every law, and what the density says of the origin."""
    means, who = [[0.5], [1.4], [2.2]], np.eye(6)[0]
    want = dict(reset=(1, [0, 0, 0], 0), pooled=(0.5, [0, 0, 0], 0.5), last=(0.5, [0, 0, 0.5], 0), ours=(0.5, [1 / 6] * 3, 0), oracle=(0.5, [1 / 6] * 3, 0), both=(0.25, [1 / 6] * 3, 0.25))
    x = np.linspace(0.0, 3.0, 6001)[:, None]
    for arm in L.ARMS:
        ok(f"{arm}: all of it is U while nothing is stored", (lambda J: J.new == 1.0 and not len(J.each) and J.broad == 0.0)(L.Memory(arm).serve(who, L.NEW if arm == "oracle" else None)))
        J = memory(arm, means).serve(who)
        ok(f"{arm}: the weights sum to 1", abs(J.new + J.each.sum() + J.broad - 1.0) < 1e-12)
        if arm in want:
            ok(f"{arm}: they are the specification's", near([J.new, *J.each, J.broad], [want[arm][0], *want[arm][1], want[arm][2]], 1e-12))
        lj, origin = J.density(x, 6)
        ok(f"{arm}: J is a density ({np.trapezoid(np.exp(lj), x[:, 0]):.4f}) and the origins' probabilities sum to 1", abs(np.trapezoid(np.exp(lj), x[:, 0]) - 1.0) < 0.01 and near(origin.sum(1), 1.0))
        i = int(np.abs(x[:, 0] - 1.4).argmin())
        ok(f"{arm}: at cloud 1 the origin is {'state 1' if J.each[1] > 0 else 'fresh'}", origin[i].argmax() == (2 if J.each[1] > 0 else 0))
    m = memory("oracle", means)
    ok("oracle: told new it has U alone; told a state 0.95 on it", near([*(lambda J: (J.new, *J.each))(m.serve(who, L.NEW))], [1, 0, 0, 0]) and near([*(lambda J: (J.new, *J.each))(m.serve(who, 1))], [0.05, 0, 0.95, 0]))
    again = memory("ours", [*means, [1.42]])
    ok("a cloud within 5 % takes the place and the state of the old one, as the newest", [c.state for c in again.clouds] == [0, 2, 1] and again.next == 3 and again.closures[-1] == L.Closure(41, 30, 39, 1))
    ok("`last` has the regime closed last", near(memory("last", [*means, [1.42]]).serve(who).each, [0, 0, 0.5]))


def t_broad():
    """T against scipy's Student t with the specification's constants, and its integral over the box."""
    for d, n in ((1, 3), (2, 4), (5, 1), (5, 6)):
        r = TRUE_RNG([d, n])
        clouds = [cloud(i, r.uniform(0.3, 2.7, d), 0.1) for i in range(n)]
        T1, M, c = L.Broad(clouds), np.array([c.mean for c in clouds]), 1.5
        own = M - M.mean(0)
        psi = np.eye(d) * 9.0 / 12.0 + sum(np.cov(v.law.T).reshape(d, d) for v in clouds) + own.T @ own + n / (n + 1.0) * np.outer(M.mean(0) - c, M.mean(0) - c)
        law = multivariate_t((c + M.sum(0)) / (n + 1), psi * (n + 2) / ((n + 1) * (n + 3)), df=n + 3)
        x = r.uniform(0.0, 3.0, (200000, d))
        p = law.pdf(x)
        inside = float(p.mean()) * 3.0 ** d
        if d == 1:
            s = math.sqrt(float(np.squeeze(law.shape)))
            inside = float(np.diff(student.cdf((np.array([0.0, 3.0]) - float(np.squeeze(law.loc))) / s, n + 3))[0])
        got = T1.density(x)
        ok(f"d = {d}, {n} clouds: T is that law cut to the box, constant {T1.inside:.3f} against {inside:.3f}", np.abs(got * T1.inside / p - 1.0).max() < 1e-9 and abs(T1.inside / inside - 1.0) < 0.02)
        ok(f"... and integrates to 1 ({got.mean() * 3.0 ** d:.3f})", abs(got.mean() * 3.0 ** d - 1.0) < 0.03)


def t_states():
    """The counts and the weights of ihmm by hand."""
    s = L.States()
    s.passage(0, [], False)                              # start -> 0 -> 1 -> 0 -> 2 -> 1
    s.passage(1, [0], False)
    s.passage(0, [0, 1], True)
    s.passage(2, [0, 1], False)
    s.passage(1, [0, 1, 2], True)
    ok("the passages are counted, the start included", s.n == {-1: {0: 1}, 0: {1: 1, 2: 1}, 1: {0: 1}, 2: {1: 1}} and s.now == 1)
    a, g, m = 4.0, 0.25, np.array([2.0, 2.0, 1.0])       # tables: 0 from start and 1; 1 from 0 and 2; 2 from 0
    beta, new = m / (m.sum() + g), g / (m.sum() + g)
    by = {None: [a * new, *(a * beta)], 0: [a * new, 0, 1 + a * beta[1], 1 + a * beta[2]], 1: [a * new, 1 + a * beta[0], 0, a * beta[2]], 2: [a * new, a * beta[0], 1 + a * beta[1], 0]}
    by = {k: np.array(v) / sum(v) for k, v in by.items()}
    ok("out of every state: n + a beta, nothing for the state itself", all(near(s.out_of(j, [0, 1, 2], a, g), v, 1e-12) for j, v in by.items()))
    ok("a passage kind is one table, however often it came", (s.passage(0, [0, 1, 2], True), near(s.out_of(None, [0, 1, 2], a, g), by[None], 1e-12))[1])
    before = [s.out_of(j, [0, 1, 2], a, g) for j in (None, 0, 1, 2)]
    s.passage(s.now, [0, 1, 2], True)
    ok("a state after itself is no passage and no table", near([s.out_of(j, [0, 1, 2], a, g) for j in (None, 0, 1, 2)], before, 1e-15))
    s = L.States()
    s.passage(0, [], False)
    s.passage(1, [0], False)
    ok("a passage out of the only state says nothing about a and g", near(s.logs, 0.0, 1e-12))
    want = np.array([math.log(s.out_of(1, [0, 1], *p)[1]) for p in L.CONCENTRATIONS])
    s.passage(0, [0, 1], True)
    ok("then a and g are weighted by the probability they gave to the state that came, before it is counted", near(s.logs, want, 1e-12) and np.ptp(want) > 0.5)
    q = np.exp(want) / np.exp(want).sum()
    who = np.array([0.2, 0.5, 0.3])
    hand = sum(v * (who[0] * s.out_of(None, [0, 1], *p) + who[1] * s.out_of(0, [0, 1], *p) + who[2] * s.out_of(1, [0, 1], *p)) for v, p in zip(q, L.CONCENTRATIONS))
    ok("the weights are averaged over the present state and the pairs", near(s.weights([0, 1], who), hand, 1e-12))
    s.merge(1, 0)
    ok("two states become one; the passages between them are none any more", s.n == {-1: {0: 1}, 0: {}} and s.now == 0)
    m = memory("ihmm", [[0.5], [1.4], [0.5], [2.2]])
    J = m.serve(np.array([0.1, 0.0, 0.7, 0.2, 0.0, 0.0]))
    order = [c.state for c in m.clouds]
    ok("Memory asks for the states in the archive's order", order == [1, 0, 2] and near([J.new, *J.each], m.states.weights(order, [0.1, 0.7, 0.0, 0.2]), 1e-12))


def t_teller():
    """What the oracle is told, and when."""
    seg, theta = [(0, 10, 0), (10, 10, 1), (20, 10, 0), (30, 10, 2), (40, 10, 1)], np.repeat([[0.5], [1.4], [0.5], [2.2], [1.4]], 10, 0)
    tell, m = L.Teller(theta, seg), L.Memory("oracle")
    close = lambda t, a, b, at: (lambda c: m.close(t, a, b, c.mean, c.cov, c.law))(cloud(9, [at], seed=t))
    close(12, 0, 9, 0.5)
    ok("nothing at batch 0 and inside a regime", tell(0, m) is None and tell(15, m) is None and tell(25, m) is None)
    ok("a new level at its first batch", tell(10, L.Memory("oracle")) == L.NEW and tell(30, m) == L.NEW)
    ok("a returning one: its cloud's state", tell(20, m) == 0)
    ok("no news where the level left no cloud", tell(40, m) is None)
    close(22, 9, 19, 1.0)                                # one batch of level 0, ten of level 1, in a wrong place
    close(24, 12, 19, 1.45)
    ok("the level of a cloud is that of most of its batches, of two clouds the nearer one is told", L.levels_of(m.closures, tell.truth, 99) == {0: 0, 1: 1, 2: 1} and tell(40, m) == 2)
    ok("a closure counts from the next batch on", L.levels_of(m.closures, tell.truth, 24) == {0: 0, 1: 1})
    world = lambda: F.Several(S5.cut(S.make(S.Unit("C", 31000)), 1), F5.Settings(), 0)
    ok("no other arm has a teller, and the oracle has one", refused(lambda: F.run(world(), "ours", tell), "oracle") and refused(lambda: F.run(world(), "oracle"), "oracle") and all((A.told(a, theta, seg) is None) == (a != "oracle") for a in L.ARMS))


def t_alias():
    """Clouds at 0.50 and 0.70 become one when a regime at 0.59 is stored: a regime born from the second is one of the survivor's."""
    m = memory("ihmm", [[2.2], [0.5], [2.2], [0.70], [1.4], [0.59]], sd=0.001)
    ok("the nearer one keeps its name, the other is an alias; counts of both", [c.state for c in m.clouds] == [0, 3, 1] and m.alias == {2: 1} and m.states.n == {-1: {0: 1}, 0: {1: 2}, 1: {0: 1, 3: 1}, 3: {1: 1}})
    a, b = (m.serve(np.eye(8)[1 + k]) for k in (1, 2))
    ok("the present regime came from the merged state: k = j has weight 0, as for the survivor", near([a.new, *a.each], [b.new, *b.each], 1e-15) and b.each[2] == 0.0 and b.each[0] > 0.0)
    split = m.serve(np.array([0.0, 0.0, 0.4, 0.6, 0.0, 0.0, 0.0, 0.0]))
    ok("the probabilities of both names are added", near([split.new, *split.each], [a.new, *a.each], 1e-12))


# ------------------------------------------------------------------------------------------------------------ the filters
def t_same():
    """`ours` and `reset` are `learn` and `learn m=0` of v5.31 and v5.30."""
    st = S5.cut(S.make(S.Unit("C", 31000)), 80)
    for arm, m in (("ours", 0.5), ("reset", 0.0)):
        a, b = F.run(F.Several(st, F5.Settings(), 1), arm, equal=arm == "ours"), F5.run(st, F5.Settings(memory=m), 1)
        ok(f"d = 5, {arm}: v5.31's estimates, evidence and hazard ({np.abs(a.mean - b.mean).max():.1e}); {len(a.closures)} closures", near(a.mean, b.mean) and near(a.lz, b.lz) and near(a.hazard, b.hazard) and [c[1:3] for c in a.closures] == b.closed and len(a.closures) >= 4)
    sh, like, key, _, _, (lo, hi) = plant()
    n = 110
    for arm, m in (("ours", 0.5), ("reset", 0.0)):
        for how, a, b in (("particles", F.run(F.One(like, n, key, F1.Settings()), arm, equal=arm == "ours"), F1.run(like, n, key, F1.Settings(memory=m))), ("grid", F.grid(sh, "A", n, arm), F1.grid(sh, "A", n, F1.Settings(memory=m)))):
            mine = lo + (hi - lo) * a.mean[:, 0] / L.BOX
            ok(f"d = 1, {how}, {arm}: v5.30's ({np.abs(mine - b.mean).max():.1e} min); {len(a.closures)} closures", near(mine, b.mean, 1e-8) and near(a.lz, b.lz, 1e-8) and len(a.closures) >= 4)


def t_budget():
    """Every arm tries jump + ATOMS C places."""
    st, a = S5.cut(S.make(S.Unit("C", 31000)), 60), F5.Settings(stay=1024, start=1024, floor=64)
    keep = F.move, F.Memory
    for arm in L.ARMS:
        tried, held = [], []
        world = F.Several(st, a, 0)
        inner = world.sample

        def sample(t, more):
            s = inner(t, more)
            tried.append(len(s.theta)), held.append(len(own[0].clouds))
            return s

        def moved(x, *rest):
            tried[-1] += len(x)
            return keep[0](x, *rest)
        own = []
        world.sample, F.move, F.Memory = sample, moved, lambda v: (own.append(keep[1](v)), own[0])[1]
        try:
            F.run(world, arm, A.told(arm, st.theta, st.info["segments"]))
        finally:
            F.move, F.Memory = keep
        ok(f"{arm}: {tried[-1]} places with {held[-1]} clouds", held[-1] >= 3 and tried[1:] == [a.jump + F.ATOMS * c for c in held[1:]])


def t_repetitions():
    st = S5.cut(S.make(S.Unit("C", 31000)), 4)
    r = A.several(st, S.Unit("C", 31000), F5.Settings(stay=512, jump=128, start=512, floor=32), {}, ("ours", "reset"))          # as large as the ordinary ones: only their numbers differ
    first = [v["theta"][0][0] for v in (*r["runs"]["ours"], *r["large"]["ours"])]
    ok("two ordinary and two large repetitions, each with random numbers of its own", len(r["runs"]["ours"]) == len(r["large"]["ours"]) == 2 and len({*first}) == 4 and "reset" not in r["large"])
    a, b = (F.run(F.Several(st, F5.Settings(stay=512, jump=128, start=s, floor=32), i), "ours").mean[0, 0] for s, i in ((512, 0), (512, 1)))
    ok("... the first two are repetitions 0 and 1", first[:2] == [a, b])


def t_grid():
    """One parameter: particles against the grid for every law, in the estimate, the evidence and the origins."""
    sh, like, key, theta, seg, _ = plant()
    n = 150
    cut = [(a, min(m, n - a), o) for a, m, o in seg if a < n]
    for arm in L.ARMS:
        r = [F.run(F.One(like, n, (*key[:1], key[1] + 7 * i), F1.Settings(stay=4096, jump=2048)), arm, A.told(arm, theta, cut)) for i in range(2)]
        g = F.grid(sh, "A", n, arm, A.told(arm, theta, cut))
        mean, now, present = (np.mean([getattr(v, k) for v in r], 0) for k in ("mean", "now", "present"))
        gap, ev = np.sqrt(((mean - g.mean) ** 2).mean()) * 29 / 3, abs(np.mean([v.lz.sum() for v in r]) - g.lz.sum())
        states, there = len({c.state for c in g.closures}), np.abs(present - g.present).sum(1).mean()
        ok(f"{arm}: estimates {gap:.3f} min apart (rms), evidence {ev:.2f} nats, mass of the origins {np.abs(now - g.now).sum(1).mean():.4f} a batch, of the present regime {there:.3f}; {states} states", there < 0.05 and gap < 0.03 and ev < 0.5 and np.abs(now - g.now).sum(1).mean() < 0.004 and states >= 3)


def t_look():
    """No later batch, and no truth, reaches an estimate."""
    st = S5.cut(S.make(S.Unit("K", 31000)), 45)
    Y = st.Y.copy()
    Y[40:] += 1.5
    other, blind = replace(st, Y=Y, s2=S5.noise(st.fam, st.X, Y)), replace(st, theta=np.full_like(st.theta, np.nan), order=None, info={})
    for arm in ("ihmm", "both"):
        a, b, c = (F.run(F.Several(v, F5.Settings(stay=1024, jump=256, start=2048, floor=64), 0), arm) for v in (st, other, blind))
        ok(f"{arm}: the batches from 40 on change nothing before, and the truth nothing at all", (a.mean[:40] == b.mean[:40]).all() and (a.mean[40:] != b.mean[40:]).any() and (a.mean == c.mean).all())


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    count = {c: [u.seed for u in S.units(True) if u.cell == c] for c in S.STUDY}
    ok("24, 36, 24 streams and 12 redraws, all in the blocks that were searched", [len(v) for v in count.values()] == [24, 36, 24, 12] and {*sum(count.values(), [])} <= STUDY and {(u.seed, u.split) for u in S.units(True) if u.cell == "R4"} == {(s, s) for s in range(4700, 4712)})
    for u in (S.Unit("C", 32100), S.Unit("K", 32175), S.Unit("N", 32299)):
        ok(f"{u.name} is refused to development and, while checks run, to the study", refused(lambda: S.make(u), "by the study alone") and refused(lambda: S.make(u, True), "while the checks run"))
    ok("so is a redraw", refused(lambda: S.plant(S.Unit("R4", 4711, 4711)), "by the study alone") and refused(lambda: S.plant(S.Unit("R4", 4711, 4711), True), "while the checks run"))
    ok("development has its own numbers only", refused(lambda: S.make(S.Unit("K", 31100)), "not a stream") and refused(lambda: S.plant(S.Unit("R4", 1090, 500)), "not a stream"))
    a, b = S.make(S.Unit("C", 31000)), S5.make(S5.Unit("C", 5, 31000))
    ok("C is v5.31's cell C", all((getattr(a, k) == getattr(b, k)).all() for k in ("X", "Y", "theta", "s2")) and a.info["segments"] == b.info["segments"])
    for c, n, visits in (("K", 5, 3), ("N", 15, 1)):
        sds, centre = [], []
        for s in (31000, 31001):
            st = S.make(S.Unit(c, s))
            levels = np.unique(st.theta, axis=0)
            sds.append(levels.std(0, ddof=1)), centre.append(levels.mean(0))
            order = [o for _, _, o in st.info["segments"]]
            ok(f"{c} {s}: {n} levels x {visits}, 10 batches each, never twice running, inside the box, apart",
               len(levels) == n and all(order.count(o) == visits for o in range(n)) and all(x != y for x, y in zip(order, order[1:])) and len(st.X) == 150 and (levels > 0.2).all() and (levels < 2.8).all()
               and min(np.abs(x - y).max() for x, y in itertools.combinations(levels, 2)) >= 0.15)
        ok(f"{c}: the levels' sd is about 0.3 ({np.sqrt(np.mean(np.square(sds))):.2f})", 0.2 < np.sqrt(np.mean(np.square(sds))) < 0.4)


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        for f, text in {"a/ours_K_32150.json": "{}", "b/x.py": "seed = 32288", "c/y.json": '{"unit": ["R4", 4705, 4705, 4705]}', "d/n.md": "stream seeds 32200 to 32223", "e/z.py": "seed = 31000; n = 4740", "figs/recall/s31/q.json": '{"seed": 32100}',
                        "figs/recall/s31/ours_4700.json": "{}", "own/ours_32100.json": "{}"}.items():
            Path(d, f).parent.mkdir(parents=True, exist_ok=True)
            Path(d, f).write_text(text)
        r = U.used(d, ("own",))
        ok("a name, code and a record are found, a note is named, other numbers are not; of s31 only the names are read",
           sorted(v.split(":")[0] for v in r["used"]) == ["a/ours_K_32150.json", "b/x.py", "c/y.json", "figs/recall/s31/ours_4700.json"] and [v.split(":")[0] for v in r["named"]] == ["d/n.md"])


# ------------------------------------------------------------------------------------------------------------ scores and readings
SEG = [(0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 2), (16, 4, 1)]


def made(now: dict, before: dict, closures, T: int = 20) -> F.Run:
    a, b = np.zeros((T, 5)), np.zeros((T, 5))
    for v, of in ((a, now), (b, before)):
        for t, row in of.items():
            v[t, :len(row)] = row
    return F.Run(None, np.zeros(T), np.full(T, 0.1), [[c[3] for c in closures if c[0] < t] for t in range(T)], a, b, None, [L.Closure(*c) for c in closures], 0, [], np.zeros(20), 0.0)


def t_scores():
    V1 = C.visits(SEG)
    ok("opening, first visits and returns", [v.kind for v in V1] == ["opening", "first", "return", "first", "return"] and [v.earlier for v in V1] == [(), (0,), (1,), (0, 1), (0, 2)])
    ok("RET and FIRST are the first two batches, without the opening regime", C.batches(SEG, C.RETURN) == [8, 9, 16, 17] and C.batches(SEG, C.FIRST) == [4, 5, 12, 13])
    truth = np.repeat([[0.5, 0.5], [1.4, 1.4], [0.5, 0.5], [2.2, 2.2], [1.4, 1.4]], 4, 0)
    e = np.zeros((20, 1))
    e[[8, 9]], e[4], e[0] = 0.3, 0.5, 0.7
    got = C.errors([truth + e, truth - 2 * e], truth, SEG)
    want = dict(RET=math.sqrt((0.09 + 0.36) / 2 / 2), FIRST=math.sqrt((0.25 + 1.0) / 2 / 4), ALL=math.sqrt((1 + 4) / 2 * (0.18 + 0.25 + 0.49) / 20))
    ok("RMSE over these batches, the squared errors of the repetitions averaged", all(abs(got[k] - want[k]) < 1e-12 for k in want))
    # closures: state 0 = level 0, state 1 = level 1, recorded after batches 5 and 9
    run = made({4: [0.8], 8: [0.1, 0.6, 0.2], 9: [0.0, 0.05, 0.05], 12: [0.3, 0.0, 0.1], 13: [0.0, 0.0, 0.15], 16: [0.1, 0.2, 0.6]}, {5: [0.8], 9: [0.1, 0.6, 0.2], 13: [0.3, 0.0, 0.4], 17: [0.1, 0.2, 0.6]}, [(5, 0, 3, 0), (7, 4, 7, 1)])
    p = C.probabilities(run, "ours", truth, truth, SEG, 3.0)
    brier = (0.2 ** 2 + 0.1 ** 2 + 0.1 ** 2 + 0.6 ** 2 + 0.15 ** 2 + 0.1 ** 2) / 4
    which = (0.2 ** 2 + 0.2 ** 2) + (0.1 ** 2 + 0.1 ** 2 + 0.4 ** 2 + 0.2 ** 2) + (0.1 ** 2 + 2 * 0.05 ** 2) + (0.6 ** 2 + 0.7 ** 2 + 0.1 ** 2) + 2 * 0.15 ** 2 + (0.1 ** 2 + 0.1 ** 2 + 0.4 ** 2 + 0.2 ** 2)
    ok("Brier scores by hand, per true change", abs(p["brier"] - brier) < 1e-12 and abs(p["which"] - which / 4) < 1e-12)
    ok("a false return by label: stored regimes hold more than half after the second batch of a first visit", p["label"] == [False, True])
    b = np.array(p["return_bins"])
    known, fair, sly = [(5, 0, 3, 0), (7, 4, 7, 1), (15, 12, 15, 2)], [0.0, 1 / 3, 1 / 3, 1 / 3], [0.0, 0.3, 0.3, 0.3]
    loss = [np.mean([C.probabilities(made({16: row}, {}, known), "ours", truth, truth, [*SEG[:4], (16, 4, o)], 3.0)["which"] for o in range(3)]) for row in (fair, sly)]
    ok(f"the score is proper: three equally likely returns said truly {loss[0]:.4f}, with a tenth on an impossible stay {loss[1]:.4f}", loss[0] < loss[1])
    twice = C.probabilities(made({16: [0.0, 0.0, 0.5, 0.5]}, {}, [(5, 0, 3, 0), (7, 4, 7, 1), (9, 4, 7, 2)]), "ours", truth, truth, SEG, 3.0)["which"]
    ok("two states of one level are one category", abs(twice - 3 * 2 / 4) < 1e-12)
    ok("return to state k: one entry per state in the archive and batch, zeros too; the right one comes true", b[:, 0].sum() == 26 and b[:, 2].sum() == 2 and b[6].tolist() == [2, 1.2, 2])
    ok("change and hazard: every batch but the first; four changes", np.array(p["change_bins"]).sum(0)[[0, 2]].tolist() == [19, 4] and np.array(p["hazard_bins"])[1].tolist() == [19, 1.9000000000000006, 4])
    q = C.probabilities(run, "pooled", truth, truth, SEG, 3.0)
    ok("an arm that names no regime gets no number for it, not a zero", q["which"] is None and q["label"] is None and q["return_bins"] is None and q["brier"] == p["brier"])
    est = truth.copy()
    est[13] = [0.6, 0.4]                                 # near level 0 in both coordinates, second batch of a first visit
    est[5] = [0.6, 1.4]                                  # in one only
    est[9] = [1.45, 1.35]                                # a return: near the other level
    est[16] = [2.2, 2.2]                                 # the first batch does not count
    f = C.probabilities(run, "pooled", est, truth, SEG, 3.0)["estimate"]
    ok("a false return by estimate: within 5 % of the range of an earlier level in every coordinate, after the second batch", f == {"first": [False, True], "return": [True, False]})
    ok("the present level is no false one", not any(v for k in C.probabilities(run, "ours", truth, truth, SEG, 3.0)["estimate"].values() for v in k))


def t_readings():
    g = X.ratio([0.5, 0.6, 0.5, 0.45], [1.0, 1.1, 1.0, 1.0])
    ok("the first arm's errors over the second's: smaller is BETTER", g["ratio"] < 0.6 and X.direction(g) == X.BETTER and X.direction(X.ratio([1.0, 1.1, 1.0, 1.0], [0.5, 0.6, 0.5, 0.45])) == X.WORSE)
    u = X.ratio([1.0, 1.2, 0.8, 1.1], [1.0] * 4)
    ok("the same word with large runs, else WITHHELD", X.word(g, g) == X.BETTER and X.word(g, u) == X.WITHHELD and X.word(u, g) == X.WITHHELD and X.word(u, u) == X.UNDECIDED)
    B, W, N, H = X.BETTER, X.WORSE, X.UNDECIDED, X.WITHHELD
    ask = lambda r=(B, B), a=(B, B), h=(N, N), w=(N, N, N): X.answers(dict(Q1=dict(zip((("C", "RET"), ("K", "RET")), r)), Q2=dict(zip((("C", "ALL"), ("K", "ALL")), a)), Q3=dict(zip((("K", "FIRST"), ("N", "ALL")), h)),
                                                                          Q4=dict(zip((("C", "ALL"), ("K", "ALL"), ("N", "ALL")), w))))
    ok("the questions ask what the specification says", X.QUESTIONS == dict(Q1=(("ours", "pooled"), (("C", "RET"), ("K", "RET"))), Q2=(("ours", "pooled"), (("C", "ALL"), ("K", "ALL"))), Q3=(("ours", "pooled"), (("K", "FIRST"), ("N", "ALL"))),
                                                                        Q4=(("ihmm", "ours"), (("C", "ALL"), ("K", "ALL"), ("N", "ALL")))))
    ok("Q1 needs BETTER in both", all((ask(r=r)["Q1"][0] == "SUPPORTED") == (r == (B, B)) for r in itertools.product((B, W, N, H), repeat=2)) and "may NOT claim" in ask(r=(B, N))["Q1"][1] and "first two batches of exact returns" in ask()["Q1"][1])
    ok("Q2: without K, Q1's sentence says so", "no gain over the pooled prior" in ask(a=(B, N))["Q1"][1] and "no gain" not in ask(a=(N, B))["Q1"][1] and ask(a=(B, N))["Q2"][0] == "SUPPORTED in C" and ask(a=(N, H))["Q2"][0] == "NOT SUPPORTED")
    ok("Q3: one WORSE is harm; WITHHELD is no all-clear", ask(h=(W, N))["Q3"][0] == ask(h=(H, W))["Q3"][0] == "HARM" and ask(h=(N, B))["Q3"][0] == "NO HARM SHOWN" and ask(h=(N, H))["Q3"][0] == H)
    said = {h: ask(h=h)["Q3"][1] for h in itertools.product((B, W, N, H), repeat=2)}
    ok("... it names the window that is worse, and says of a withheld one that nothing is said", all((("better" in v and "new regimes in K" in v.split(".")[0]) == (h[0] == W)) and (("better" in v and "batches in N" in v.split(".")[0]) == (h[1] == W))
                                                                                                     and v.count("ordinary and large runs disagree: nothing is said about harm") == h.count(H) for h, v in said.items()))
    q4 = lambda *w: ask(w=w)["Q4"][0]
    ok("Q4: BETTER in C or K, WORSE nowhere, nothing withheld", all(q4(*w).endswith("learned weights") == ((B in w[:2]) and W not in w and H not in w) for w in itertools.product((B, W, N, H), repeat=3)))
    ok("... WORSE somewhere and BETTER nowhere: 1/(2C)", all(q4(*w).endswith("1/(2C)") == (W in w and B not in w) for w in itertools.product((B, W, N, H), repeat=3)))
    ok("... BETTER and WORSE in different cells are said to be opposite", all((q4(*w) == "OPPOSITE WORDS") == (B in w and W in w) for w in itertools.product((B, W, N, H), repeat=3)) and "BETTER in C, WORSE in K" in ask(w=(B, W, N))["Q4"][1])
    ok("... without Q1 the next study is recommended", "next study" in ask(r=(B, N))["Q4"][1] and "next study" not in ask()["Q4"][1])


# ------------------------------------------------------------------------------------------------------------ report and runner
SIZE = {("K", "pooled"): (2.0, 1.0, 1.0), ("N", "pooled"): (1.0, 0.5, 0.8), ("C", "pooled"): (2.0, 1.0, 1.5)}          # against ours: RET, FIRST, other batches


def records(out, cells=("C", "K", "N", "R4"), noisy: float = 1.0) -> dict:
    """A folder with made-up records of a development launch: the errors of `pooled` are SIZE times those of the other arms."""
    given = {"streams": "3", "cells": ",".join(cells), "emulators": "A,E 52100,E 52120"}
    m = dict(V.basis(given, False), commit="0" * 40, beside={})
    V.write_json(Path(out) / "manifest.json", m)
    for name, (u, e) in V.jobs("ours", m["plan"]).items():
        r, seg = TRUE_RNG([u.seed, ord(u.cell[0])]), [(i * 4, 4, o) for i, o in enumerate(range(5) if u.cell == "N" else (0, 1, 0, 2, 1))]
        truth, runs = np.repeat([[0.5 * o + 0.3] for _, _, o in seg], 4, 0), {}
        ret, first = C.batches(seg, C.RETURN), C.batches(seg, C.FIRST)
        noise = 0.1 * np.exp(0.02 * r.standard_normal((20, 1)))

        def one(arm: str, factor: float = 1.0) -> dict:
            f = np.full((20, 1), 1.0)
            a, b, c = SIZE.get((u.cell, arm), (1.0, 1.0, 1.0))
            f[:], f[ret], f[first] = c, a, b
            th = truth + factor * f * noise
            return A.of_run(made({4: [0.8]}, {}, [])._replace(mean=th), arm, th, truth, seg, 3.0)
        rec = dict(unit=list(u), digest=f"{u.name}", truth=truth.tolist(), segments=[list(v) for v in seg], width=3.0, runs={a: [one(a), one(a)][:1 if e else 2] for a in L.ARMS})
        rec.update(dict(emulator=e, grid={a: [one(a, 1.0 + (a == "last"))] for a in L.ARMS}) if e else dict(large={a: [one(a, noisy if a == "ours" else 1.0)] * 2 for a in A.MANY}))
        V.write_json(Path(out) / f"{name}.json", dict(rec, name=name, manifest=m["key"], version=V.VERSION, job_seconds=1.0))
    return m


def t_report():
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d), {"tools/recall_prior/report.py": "x"})
        md, q = r["markdown"], {(v["question"], v["cell"], v["score"]): v for v in r["questions"]}
        ok("the ratios have the arm named first on top", abs(q["Q1", "K", "RET"]["ordinary"]["ratio"] - 0.5) < 1e-9 and abs(q["Q3", "N", "ALL"]["ordinary"]["ratio"] - 1.0) > 0.1 and q["Q3", "K", "FIRST"]["word"] == X.UNDECIDED)
        ok("the answers are the rules'", r["answers"]["Q1"][0] == "SUPPORTED" and r["answers"]["Q2"][0] == "SUPPORTED in C and K" and r["answers"]["Q3"][0] == "HARM" and "over all batches in N" in r["answers"]["Q3"][1] and r["answers"]["Q4"][0] == "NO GAIN SHOWN")
        ok("all four stand in the text, with the three scores, both false-return rates and what is not said", all(w in md for w in ("| Q1 |", "| Q2 |", "| Q3 |", "| Q4 |", "RET, large", "FIRST, ordinary", "false return by label", "false return by estimate", "does not say", "Changed since the launch")))
        rows = [v for v in md.splitlines() if v.startswith("| R4")]
        ok(f"every row of R4 says exploratory ({len(rows)}), and the older versions are named", len(rows) > 60 and all("(exploratory)" in v for v in rows) and "fifteen earlier versions" in md and "never evidence" in md)
        ok("R4 has no word in the answers", not any("R4" in v["cell"] for v in r["questions"]))
        ok("particles far from the grid are named", "R4 A `last` RET" in md and "`ours` RET" not in md.split("Particles against the grid")[1].splitlines()[0])
        ok("a redraw under several ensembles counts once", T.contrast(T.gather(Path(d), V.read_json(f"{d}/manifest.json"))[0], "R4 E", "particles", ("ours", "pooled"), "ALL")["n"] == 3)
        ok("no note on noise", "| ALL is noisy |" not in md)
        f = Path(d) / "ours_K_31001.json"
        old = f.read_text()
        f.write_text(old.replace('"K_31001"', '"K_31000"'))
        ok("the same stream twice is refused", refused(lambda: T.gather(Path(d), V.read_json(f"{d}/manifest.json")), "same stream"))
        f.write_text(old.replace(V.read_json(f"{d}/manifest.json")["key"], "0" * 64))
        ok("a record of another launch is refused", refused(lambda: T.gather(Path(d), V.read_json(f"{d}/manifest.json")), "not that job"))
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d, ("K",), 1.2), {})
        ok("beside every question on K: large runs 1.20 times as wrong, ALL is noisy", sum("| ALL is noisy |" in v and "`ours` 1.20" in v for v in r["markdown"].splitlines()) == 4)
        ok("without C and N nothing is supported", r["answers"]["Q1"][0] == "NOT SUPPORTED")


def launcher(out, dev: str, **more) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V532_DEV=dev, BRPC_V532_OUT=str(out), BRPC_V532_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}", **more)
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    """The launcher from the manifest to the report on 30 batches of one old redraw; resuming; a failed job; what is refused."""
    V.precheck()
    ok("the study is 84 streams, 72 jobs on R4 and the report, and takes no settings", (lambda p: len(V.jobs("ours", p)) == 156 and p["emulators"] == list(A.EMULATORS) and len(p["emulators"]) == 6)(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s31/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    ok("the key has every file that makes a record, and none that only reads them",         # in a copy of faults_v532.py the other packages are links
       all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and ("tools/recall_several/filters.py" in V.USED or (V.ROOT / "tools/recall_several").is_symlink()) and {*V.RUNS, *V.USED} <= {*V.basis({"streams": "1"}, False)["code"]} and not {*V.SUMMARY} & {*V.basis({"streams": "1"}, False)["code"]})
    with tempfile.TemporaryDirectory() as d:
        dev = "--streams 1 --cells R4 --emulators A --batches 30"
        name = "ours_R4_1080_A"
        Path(d, f"{name}.json").mkdir()                  # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s32_v532_run.log").read_text()
        ok("a failed job ends the launcher with 1, and there is no report", r.returncode == 1 and f"DONE {name} rc=1" in log and f"MISSING {name}" in log and not Path(d, "report.json").exists())
        Path(d, f"{name}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s32_v532_run.log").read_text()
        ok("the same command resumes: records, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        made_at = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made_at)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("30", "31"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_prior/laws.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        ok("changed code is refused", refused(lambda: V.read_manifest(d, False), "changed since the launch", "tools/recall_prior/laws.py"))


TESTS = [t_weights, t_broad, t_states, t_alias, t_teller, t_same, t_budget, t_repetitions, t_grid, t_look, t_streams, t_unused, t_scores, t_readings, t_report, t_launch]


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
