"""Checks of v5.28 (docs/notes/v528_spec.md).  Run from the repository root:

    python -m tools.recall_static.test_v528 [t_filter ...]

On artificial responses (stream seeds 9600-, v5.22's development range) and on the old redraws alone.  No check can build a new one: streams.make refuses them while CHECKS is set, and here
the builder below it, dim_real.make_real_stream, is replaced by one that refuses their numbers (watched), so that it holds with streams.py broken too; at the end nobody may have asked it.  faults_v528.py puts faults into a copy of
the package and expects these checks to fail."""
from __future__ import annotations

import copy
import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as DR
from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_compare import streams as S0

from . import arms as A
from . import choice as CH
from . import filters as F
from . import readings as X
from . import report as T
from . import run_v528 as V
from . import streams as S

OLD = S.Unit("R4", 1080, 400, 400)
E1 = "E 52100"
STUDY, ASKED, BUILDER = range(4100, 4136), [], DR.make_real_stream          # written out: not what streams.py says


def watched(*a, **k):
    """The builder of all streams, without the study's redraws."""
    if any(isinstance(v, (int, np.integer)) and v in STUDY for v in (*a, *k.values())):
        ASKED.append((a, k))
        raise SystemExit("the builder was asked for a redraw of the study by a check")
    return BUILDER(*a, **k)


DR.make_real_stream = watched
os.environ[S.CHECKS] = "1"
same = lambda a, b: np.array_equal(np.asarray(a), np.asarray(b))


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


@lru_cache(None)
def artificial(batches: int = 60, first: int = 0, kind: str = "R4", seed: int = 9600):
    st = copy.copy(S0.make(S.Unit(kind, seed, 900, 900), False))
    st.batches = st.batches[first:first + batches]
    return st


@lru_cache(None)
def shared(batches: int = 60, first: int = 0):
    """Our filters' shared part on an artificial stream under A."""
    v = S0.seen(artificial())
    v.batches = artificial(batches, first).batches
    return O.Ours(v, V.V.N.Emulators()).sh


def particle(sh, batches: int, key=(1, 2), **k) -> F.Run:
    return F.run(F.Plant(sh, "A", None), batches, key, F.Settings(**k))


# ------------------------------------------------------------------------------------------------------------ the model
def t_grid():
    """The grid against the sum over all 2^5 histories of changes, written out."""
    sh, T, h = shared(), 6, 0.2
    g, L = F.A.grid_of(sh.prob, 1201), [sh.L["A"][t] for t in range(6)]
    top, z = np.full(len(g.x), -np.inf), -np.inf
    for jumps in itertools.product((0, 1), repeat=T - 1):
        lp, law = 0.0, g.U + L[0]
        for t, j in enumerate(jumps, 1):
            if j:
                lp, law = lp + math.log(h) + logsumexp(law), g.U + L[t]
            else:
                lp, law = lp + math.log(1 - h), law + L[t]
        top, z = np.logaddexp(top, lp + law), np.logaddexp(z, lp + logsumexp(law))
    r = F.grid(sh, "A", T, F.Settings(memory=0.0, h=h))
    want = sh.prob.err_zero + sh.prob.err_scale * float(np.exp(top - z) @ g.x)
    ok("without memory: the mean and the evidence are the sum over all histories of changes", abs(r.mean[-1] - want) < 1e-9 and abs(r.lz.sum() - z) < 1e-9)


def t_jump():
    clouds = [np.full((F.ATOMS, 1), 0.02), np.full((F.ATOMS, 1), 2.0)]
    x = (np.arange(30000) + 0.5)[:, None] * F.BOX / 30000
    p = np.exp(F.log_jump(x, clouds, 0.5))
    ok("the jump law integrates to one, also with a cloud at the edge", abs(p.mean() * F.BOX - 1) < 1e-6)
    near = np.abs(x[:, 0] - 2.0) < 0.25
    ok("... half of it uniform, a quarter for each of two clouds", abs(p[(x[:, 0] > 0.6) & (x[:, 0] < 1.6)].mean() - 0.5 / F.BOX) < 1e-6 and abs(p[near].sum() * F.BOX / 30000 - 0.25 - 0.5 * 0.5 / F.BOX) < 1e-3)
    ok("... the kernel is v5.24's: 0.4833 min", abs(F.Q * 29.0 - 0.4833) < 1e-4 and abs(p[near].max() - (0.5 / F.BOX + 0.25 / (0.05 * math.sqrt(2 * math.pi)))) < 1e-3)
    ok("no cloud or m = 0: uniform", same(F.log_jump(x, [], 0.5), F.log_jump(x, clouds, 0.0)) and abs(F.log_jump(x, [], 0.5)[0] + math.log(F.BOX)) < 1e-12)


def t_filter():
    """Particles against the grid, with and without memory; the pseudo-evidence is near the grid's."""
    sh, n = shared(), 60
    for m in (0.0, 0.5):
        g = F.grid(sh, "A", n, F.Settings(memory=m))
        rs = [particle(sh, n, (7, k), memory=m) for k in range(6)]
        d = np.array([r.mean - g.mean for r in rs])
        ok(f"m = {m}: the mean of six runs is the grid's", np.sqrt((d.mean(0) ** 2).mean()) < 0.03 and abs(d.mean()) < 0.01)
        ok(f"m = {m}: one run is near the grid", max(np.sqrt((d ** 2).mean(1))) < 0.08)
        z = np.array([r.lz.sum() - g.lz.sum() for r in rs])
        ok(f"m = {m}: the pseudo-evidence", abs(z.mean()) < 0.5 and z.std() < 0.8)
        ok(f"m = {m}: the same regimes are found, by both", len(g.stored) >= 3 and [s[1:] for s in rs[0].stored] == [s[1:] for s in g.stored])
    one = shared(12)
    g, rs = F.grid(one, "A", 12, F.Settings(memory=0.0, h=1e-6)), [particle(one, 12, (1, k), memory=0.0, h=1e-6) for k in range(20)]
    d = np.mean([r.mean - g.mean for r in rs], 0)
    ok("theta does not move inside a regime: with h near 0 the posterior of all batches so far", np.abs(d[4:]).max() < 0.06 and np.abs(d).max() < 0.15 and all(0.2 < r.accepted < 0.8 for r in rs))
    law = lambda t: one.L["A"][t]
    a = F.A.grid_of(one.prob, 1201).U + sum(law(t) for t in range(12))
    ok("... which is prior times all likelihoods", abs(g.mean[-1] - one.minutes(F.A.E.stats(F.A.grid_of(one.prob, 1201), a - logsumexp(a)))[0]) < 1e-3)


class Toy(F.Plant):
    """Likelihoods N(centre_t, sd_t^2) of theta in box units, on the plant's box."""

    def __init__(self, centres, sds):
        super().__init__(shared(), "A", None)
        self.c, self.s = np.asarray(centres, float), np.asarray(sds, float)

    def log(self, t, th):
        return -0.5 * ((th[:, 0] - self.c[t]) / self.s[t]) ** 2

    def since(self, b, t, th):
        return sum(self.log(s, th) for s in range(b, t + 1))

    @property
    def points(self):
        x = (F.A.grid_of(self.sh.prob, 1201).x[:, None] - self.a) / self.b
        return SimpleNamespace(prob=self.sh.prob, L={"A": {t: self.log(t, x) for t in range(len(self.c))}})


def t_toy():
    """A return whose responses are vague: the remembered law decides, so every place where J enters shows."""
    toy = Toy([1.0] * 6 + [2.2] * 6 + [1.3] * 8, [0.1] * 12 + [0.3] * 8)
    for m in (0.5, 0.0):
        g = F.grid(toy.points, "A", 20, F.Settings(memory=m))
        rs = [F.run(toy, 20, (3, k), F.Settings(memory=m)) for k in range(12)]
        d = np.mean([r.mean - g.mean for r in rs], 0)
        ok(f"m = {m}: particles and grid agree at a vague return", np.abs(d[12:]).max() < 0.1 and all([s[1:] for s in r.stored] == [s[1:] for s in g.stored] for r in rs))
        z = np.array([r.lz.sum() for r in rs]) - g.lz.sum()
        ok(f"m = {m}: ... the evidence too", abs(z.mean()) < 0.1)
        if m:
            keep = g.mean[15]
    ok("... and memory pulls the estimate to the old regime", g.mean[15] - keep > 1.0 and [s[1:] for s in g.stored] == [(0, 6), (6, 12)])


def t_moves():
    """Metropolis steps alone leave the law as it is, wherever a particle lies; which clouds are the same regime."""
    toy = Toy([0.9] + [1.5] * 40, [0.5] + [1e3] * 40)                                  # one batch with something to say, forty without; a step in every batch
    g = F.grid(toy.points, "A", 41, F.Settings(memory=0.0, h=1e-9))
    rs = [F.run(toy, 41, (5, k), F.Settings(memory=0.0, h=1e-9, distinct=1.1)) for k in range(12)]
    d = np.mean([r.mean - g.mean for r in rs], 0)
    ok("forty Metropolis steps do not shift a wide posterior", abs(d[-20:].mean()) < 0.08 and all(0.3 < r.accepted < 0.9 for r in rs))
    near = Toy([1.0] * 6 + [1.3] * 6 + [2.2] * 6 + [1.05] * 6 + [2.6] * 4, [0.03] * 28)      # 1.0 and 1.3: 2.9 min apart, two regimes; 1.05 is 1.0 again
    g, r = F.grid(near.points, "A", 28), F.run(near, 28, (6, 0))
    want = [near.minutes(v) for v in (1.3, 2.2, 1.05)]
    ok("levels 2.9 min apart leave two clouds, 0.5 min apart the later one, particles and grid", all(len(q.clouds) == 3 and np.abs(np.array(q.clouds) - want).max() < 0.2 and len(q.stored) == 4 for q in (g, r)))


def t_likelihood():
    sh = shared()
    like, th = F.Plant(sh, "A", None), np.random.default_rng(3).random((9, 1)) * F.BOX
    pts = (F.A.grid_of(sh.prob, 1201).x[::240, None] - like.a) / like.b
    ok("the likelihood is v5.22's at the grid's points", np.abs(like.log(3, pts) - sh.L["A"][3][::240]).max() < 1e-4)
    ok("the history's likelihood is the sum over its batches, first and last included", np.abs(like.since(2, 5, th) - sum(like.log(t, th) for t in range(2, 6))).max() < 1e-4)
    ok("minutes: the box is [1, 30]", abs(float(like.minutes(0.0)) - 1) < 1e-9 and abs(float(like.minutes(F.BOX)) - 30) < 1e-9)
    ok("v5.24's profile gets the whole range", like.profiles(3, np.zeros((2, 1)), 128).shape == (2, 1, 128) and same(like.profiles(3, np.zeros((1, 1)), 3)[0, 0], like.log(3, np.array([[0.5], [1.5], [2.5]]))))


# ------------------------------------------------------------------------------------------------------------ what it may know
def t_look():
    """No later batch, no truth, no true border."""
    st, n = artificial(), 30
    base, grid = particle(shared(), 60), F.grid(shared(), "A", 60)
    other = copy.deepcopy(S0.seen(st))
    other.batches = copy.deepcopy(st.batches)
    for b in other.batches[n:]:
        b["y"] = b["y"][::-1] + 0.7
    sh = O.Ours(other, V.V.N.Emulators()).sh
    a, g = particle(sh, 60), F.grid(sh, "A", 60)
    ok("later batches change nothing before them, particles and grid", same(a.mean[:n], base.mean[:n]) and same(g.mean[:n], grid.mean[:n]) and same(a.lz[:n], base.lz[:n]) and not same(a.mean[n:], base.mean[n:]))
    cut = particle(shared(), n)
    ok("... nor does the length of the stream", same(cut.mean, base.mean[:n]))
    blind = copy.deepcopy(S0.seen(st))
    blind.theta, blind.level, blind.visits, blind.segments = blind.theta[::-1] * 0 + 7.0, None, [], [(0, 60)]
    blind.batches = [dict(x=b["x"], y=b["y"]) for b in st.batches]
    sh = O.Ours(blind, V.V.N.Emulators()).sh
    ok("without truths, levels, borders in reach the numbers are the same", same(particle(sh, 60).mean, base.mean) and same(F.grid(sh, "A", 60).mean, grid.mean))
    a, g = particle(shared(53, 7), 53), F.grid(shared(53, 7), "A", 53)
    true = {5, 17, 29, 41}
    ok("a stream that begins in the middle of a regime: the regimes found begin where the changes are now", {s[2] for s in g.stored} <= {t + d for t in true for d in (-1, 0, 1)} and len(g.stored) >= 3 and [s[1:] for s in a.stored] == [s[1:] for s in g.stored])
    ok("... and they are found within three batches of it, wherever it lies", max(s[0] - s[2] for s in (*a.stored, *g.stored)) <= 3)


def t_regimes():
    r = F.Regimes(4)
    ok("half of the mass is not enough", r.closed(6, np.array([.5, 0, 0, 0, 0, .3, .2])) is None and r.start == 0)
    ok("more than half: the new regime begins at the batch of most mass, the last batch of the old one is stored", r.closed(6, np.array([.4, 0, 0, 0, 0, .35, .25])) == 4 and r.start == 5 and r.log == [(6, 0, 5)])
    ok("mass of earlier births does not count", r.closed(7, np.array([.6, 0, 0, 0, 0, .1, .2, .1])) is None and r.start == 5)
    ok("a regime of three batches is not stored, but it ends", r.closed(8, np.array([0, 0, 0, 0, 0, .2, 0, 0, .8])) is None and r.start == 8 and len(r.log) == 1)
    ok("four batches are stored", r.closed(12, np.r_[np.zeros(12), 1.0]) == 11 and r.log[-1] == (12, 8, 12))


def t_memory():
    sh, n = shared(), 60
    a, b = particle(sh, n), particle(sh, n, memory=0.0)
    first = a.stored[0][0]
    ok("until a cloud serves, memory and static are the same run bit for bit", same(a.mean[:first + 1], b.mean[:first + 1]) and same(a.lz[:first + 1], b.lz[:first + 1]))
    ok("... from the next batch on they differ", a.lz[first + 1] != b.lz[first + 1])
    off, seen = [], []
    keep = F.log_jump
    try:
        F.log_jump = lambda th, clouds, m: seen.append((len(clouds), m)) or keep(th, clouds, m)
        off = particle(sh, n, memory=0.0)
    finally:
        F.log_jump = keep
    ok("memory off is the arm without memory: no cloud is ever made", same(off.mean, b.mean) and {c for c, _ in seen} == {0} and not off.clouds and A.OURS["static"] == F.Settings(memory=0.0))
    ok("a run is the same twice", same(particle(sh, n).mean, a.mean))
    one = particle(sh, n, shortest=99)
    ok("nothing long enough: memory is static, bit for bit", same(one.mean, b.mean))
    g = F.grid(sh, "A", n)
    ok("the clouds are the grid's stored laws", len(a.clouds) == len(g.clouds) and np.abs(np.array(a.clouds) - g.clouds).max() < 0.15)
    t, s, e = g.stored[0]
    post = F.grid(sh, "A", e).mean[-1]
    ok("the first cloud is the posterior after the old regime's last batch, not later", abs(F.grid(sh, "A", t + 1).clouds[0] - post) < 1e-9)


def t_return():
    """A regime that comes back is found sooner with memory: mean over artificial streams."""
    d = []
    for seed in range(9601, 9607):
        st = artificial(288, 0, "R4", seed)
        v = S0.seen(st)
        sh = O.Ours(v, V.V.N.Emulators()).sh
        q = {m: X.score(F.grid(sh, "A", 288, F.Settings(memory=m)).mean, v.theta, C.segments_of(st)) for m in (0.0, 0.5)}
        d.append([q[0.0][k] - q[0.5][k] for k in ("rmse", "revisit")])
    ok("memory lowers the error of the first two batches of a revisit on artificial responses", np.mean(d, 0)[1] > 0.05 and np.mean(d, 0)[0] > 0)


# ------------------------------------------------------------------------------------------------------------ v5.22's arms
@lru_cache(None)
def under_e():
    st = artificial(24)
    return (st, *V.V.loaded(dict(source=V.source()), ["A", E1]))


def t_arms():
    """The new filter under E, every grid with its own model, and a rivals job with two emulators, on 24 artificial batches."""
    st, emu, sets, rec = under_e()
    r, sh = {e: A.ours(st, e, emu, sets, rec) for e in ("A", E1)}, O.Ours(S.seen(st), emu, rec).sh
    x = F.A.grid_of(sh.prob, 1201).x[::240, None]
    for e in r:
        like = F.Plant(sh, e, sets.get(e))
        ok(f"{e}: the filter's likelihood is that emulator's", np.abs(like.log(3, (x - like.a) / like.b) - sh.L[e][3][::240]).max() < 1e-4)
        ok(f"{e}: each grid is that of its own arm", all(same(r[e]["laws"][f"{a} grid"], F.grid(sh, e, 24, k).mean) for a, k in A.OURS.items()) and not same(r[e]["laws"]["memory grid"], r[e]["laws"]["static grid"]))
        ok(f"{e}: particles near the grid", all(np.sqrt(np.mean((np.array(r[e]["laws"][a]) - r[e]["laws"][f"{a} grid"]) ** 2)) < 0.12 for a in A.OURS))
    ok("the two emulators do not give the same", not same(r["A"]["laws"]["memory grid"], r[E1]["laws"]["memory grid"]) and r["A"]["s2"] != r[E1]["s2"])
    keep, seen = A.M.run, []
    noise = {e: r[e]["s2"] for e in r}
    try:
        A.M.run = lambda method, c, under, st, s2, freeze: seen.append((under if isinstance(under, str) else under.name, s2)) or keep(method, c, under, st, s2, freeze)
        both = A.rivals(st, "C-E", ["A", E1], noise, sets, rec)
    finally:
        A.M.run = keep
    ok("a rivals job with two emulators: each gets its own noise", len(seen) == 12 and all(s2 == noise[e] for e, s2 in seen) and [v["emulator"] for v in both] == ["A"] * 6 + [E1] * 6)
    one = A.rivals(st, "C-E", [E1], noise, sets, rec, "prior matched")
    ok("... and the numbers of a job of its own; the winner's job runs one configuration", [v["cell"] for v in one] == ["prior matched"] and one[0]["theta"] == next(v["theta"] for v in both if (v["emulator"], v["cell"]) == (E1, "prior matched")))
    with A.added():
        ok("the added configuration: prior [1, 30], own detector, a warm-up of one batch, noise s_t", A.M.configuration("C-E", A.ADDED) == ("ours", "detect", "adaptive", {"controller_wcusum_warmup_batches": 1}))
    ok("... and v5.22's settings are as before", A.ADDED not in A.M.SETTINGS["C-E"])


def t_v522():
    m = dict(source=V.source())
    old = V.old_ours(OLD)
    st = S.make(OLD, False)
    for e in ("A", E1):
        emu, sets, rec = V.V.loaded(m, [e])
        o = O.Ours(S.seen(st), emu, rec)
        f = o.free([e])[e]
        ok(f"{e}: free, free-q, their grids and the noise are v5.22's record", all(f[k] == old["free"][e][k] for k in (*A.OLDER, "free grid", "free-q grid")) and o.s2[e] == old["s2"][e])
        runs = A.rivals(st, "C-E", [e], {e: o.s2[e]}, sets, rec)
        want = {}
        for f in (V.ROOT / V.V522).glob(f"*_C-E_{OLD.name}_*.json"):
            want.update({(r["emulator"], r["cell"]): r["theta"] for r in V.read_json(f)["runs"]})
        for f in (V.ROOT / V.V522).parent.glob(f"stage1/settings_C-E_{OLD.name}_*.json"):
            want.update({(r["emulator"], r["cell"]): r["theta"] for r in V.read_json(f)["runs"]})
        held = [r for r in runs if (e, r["cell"]) in want]
        ok(f"{e}: C-E's {len(held)} configurations that v5.22 has are its records number for number", len(runs) == 6 and len(held) == 4 + (e == "A") and all(r["theta"] == want[e, r["cell"]] for r in held))
        if e == E1:                                      # a reviewer's runs on this old redraw
            ok("... the added ones have the RMSE that a reviewer found by his own script", [round(X.score(r["theta"], old["truth"], old["segments"])["rmse"], 4) for r in runs[4:]] == [0.5278, 0.5328])
    emu, sets, rec = V.V.loaded(m, [E1])
    ok("E meets the plant's responses only with the freeze record", refused(lambda: O.Ours(S.seen(st), emu, None), "freeze") and refused(lambda: A.rivals(st, "C-E", [E1], {E1: o.s2[E1]}, sets, None), "freeze"))
    r = dict(digest=C.digest(st), emulator="A", laws={k: old["free"]["A"][k] for k in (*A.OLDER, "free grid", "free-q grid")})
    ok("the job's comparison with v5.22: counts, and stops at another number", V.same_as_v522(r, OLD) == 4 * 288 and refused(lambda: V.same_as_v522(dict(r, laws=dict(r["laws"], free=[1.0] * 288)), OLD), "not v5.22's numbers"))


def t_rivals():
    """B-E and RRA under A on one old redraw against v5.22's records (ten minutes; named by no fault)."""
    st, old = S.make(OLD, False), V.old_ours(OLD)
    _, sets, rec = V.V.loaded(dict(source=V.source()), ["A"])
    for method in ("B-E", "RRA"):
        runs, want = A.rivals(st, method, ["A"], {"A": old["s2"]["A"]}, sets, rec), {}
        for f in (V.ROOT / V.V522).glob(f"*_{method}_{OLD.name}_*.json"):
            want.update({r["cell"]: r for r in V.read_json(f)["runs"] if r["emulator"] == "A"})
        ok(f"A: {method}'s {len(runs)} runs are v5.22's records number for number, the restarts too", len(runs) == 4 and all(same(r["theta"], want[r["cell"]]["theta"]) and r["restarts"] == want[r["cell"]]["restarts"] for r in runs))


def t_streams():
    us = S.units(True)
    new = [u for u in us if u.arm in ("R4", "P20")]
    ok("the study: 24 R4, 6 P20, three particle seeds each on PAPER and MODE0", [sum(u.arm == k for u in us) for k in S.KINDS] == [24, 6, 3, 3])
    ids = {v for u in new for v in (u.seed, u.split, u.particle)}
    ok("one number per redraw, none twice, none reserved or used by v5.22", len(ids) == 30 and not ids & {*range(1090, 1093), *range(500, 530), *range(7000, 8000), *range(1080, 1086), *range(400, 460)})
    plan, seen = V.launch({}, True), {}
    for u, m, es in V.jobs("rivals", plan).values():
        seen.setdefault(m, []).extend((u.seed, e) for e in es)
    every = {(s, e) for s in S.NEW["R4"] for e in A.EMULATORS}
    ok("every method runs on the first twelve R4 redraws, once under every emulator", all(len(v) == len({*v}) for v in seen.values()) and all({*seen[k]} == {(s, e) for s, e in every if s < 4112} for k in V.GROUP))
    late = [(u.seed, es[0]) for u, _, es in V.jobs("winner", plan).values()]
    ok("... the winner on the other twelve, whatever it will be", len(late) == 72 and {*late} == {(s, e) for s, e in every if s >= 4112})
    ok("... a development launch has its own number of them", [len(v) for v in V.halves(V.launch(dict(streams="3", full="2"), False))] == [2, 1] and refused(lambda: V.launch(dict(streams="1", full="2"), False), "not above"))
    ok("a new redraw is refused outside the study", refused(lambda: S.make(new[0], False), "study alone") and refused(lambda: S.make(S.Unit("R4", 1080, 400, 4100), False), "study alone"))
    study = S.Unit("R4", 4100, 4100, 4100)
    ok("... and to the study itself while the checks run", refused(lambda: S.make(study, True), "while the checks run"))
    ok("... and the builder below refuses it to a check", all(refused(f, "by a check") for f in (lambda: S0.make(study, True), lambda: C.rebuilt("R4", 4100, 4100), lambda: C.rebuilt("P20", 4135, 4135))) and len(ASKED) == 3)
    ASKED.clear()
    ok("the study takes no other stream", refused(lambda: S.make(OLD, True), "not a stream of the study"))
    ok("a development launch has the old redraws", {(u.seed, u.split) for u in S.units(False) if u.arm == "R4"} == {(1080, 400), (1081, 410), (1082, 420)} and not {u.seed for u in S.units(False)} & ids)


# ------------------------------------------------------------------------------------------------------------ readings
def row(**k):
    """{arm: score}.  A number stands for every key; a tuple gives them one by one, in the order of KEYS."""
    return {a.replace("_", " "): dict(zip(X.KEYS, v if isinstance(v, tuple) else (v,) * 5)) for a, v in k.items()}


def t_readings():
    seg = [dict(tau=0, len=3, revisit=False), dict(tau=3, len=3, revisit=False), dict(tau=6, len=3, revisit=True)]
    e = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9.0])
    s = X.score(10 + e, np.full(9, 10.0), seg)
    r = lambda *v: math.sqrt(np.mean(np.square(v)))
    ok("score: all batches, first two of revisits, of first visits without the start, the rest", np.allclose([s[k] for k in X.KEYS[:4]], [r(*e), r(7, 8), r(4, 5), r(3, 6, 9)]) and s["at 30"] is None)
    ok("... MODE0 has the one number", X.score(e, 0 * e, [])["rmse"] == r(*e) and X.score(e, 0 * e, [])["first"] is None)
    i = X.interval([1.0, 2.0, 3.0, 6.0])
    ok("interval: Student's t; the median beside it", np.allclose([i["mean"], i["low"], i["high"], i["median"]], [3.0, 3 - 3.182446 * 2.160247 / 2, 3 + 3.182446 * 2.160247 / 2, 2.5], atol=1e-5) and i["positive"] == 4)
    g = lambda mean, half: dict(mean=mean, low=mean - half, high=mean + half)
    ok("P in words, all redraws", [X.verdict(g(*v), n) for *v, n in ((.06, .02, None), (.05, .02, 4), (.06, .02, 3), (.04, .02, 5), (.04, .05, 5), (-.04, .02, 0), (.0, .0, 5))]
       == ["CLEARLY BETTER", "CLEARLY BETTER", "BETTER, NOT CLEARLY", "BETTER, NOT CLEARLY", "UNDECIDED", "WORSE", "UNDECIDED"])
    ok("... the last ones", [X.alone(g(*v)) for v in ((.04, .02), (.04, .05), (-.04, .02), (.02, .02))] == ["BETTER", "NOT DECIDED", "WORSE", "NOT DECIDED"])
    ok("... a lead stands without a qualification only if the last ones show it", [X.together(*v, 24, 12) for v in (("CLEARLY BETTER", "BETTER"), ("CLEARLY BETTER", "NOT DECIDED"), ("BETTER, NOT CLEARLY", "WORSE"), ("UNDECIDED", "BETTER"), ("WORSE", "WORSE"), ("WORSE", "NOT DECIDED"))]
       == ["CLEARLY BETTER", "CLEARLY BETTER ON ALL 24 (descriptive); THE LAST 12 ALONE: NOT DECIDED", "BETTER, NOT CLEARLY ON ALL 24 (descriptive); THE LAST 12 ALONE: WORSE", "UNDECIDED", "WORSE",
           "WORSE ON ALL 24 (descriptive); THE LAST 12 ALONE: NOT DECIDED"])

    names = [f"R4_{i}" for i in range(6)]
    # C-E y is lowest on the first three streams, C-E z on all six, B-E x lies between; `late` runs the other way, so that the score matters
    long = lambda by: {s: {a.replace("C ", "C-E ").replace("B ", "B-E "): v for a, v in row(memory=.4 + i / 100, static=.45, C_y=(.5 if i < 3 else .9, 1, 1, 1, 1), C_z=.52 + i / 1000, B_x=(by + i / 1000, 0, 0, 0, 0)).items()}
                       for i, s in enumerate(names)}
    only = lambda t, *arms: {s: {a: v for a, v in r.items() if a in arms} for s, r in t.items()}
    them, first = ("C-E y", "C-E z", "B-E x"), names[:3]
    pick = lambda **by: CH.choose({k: only(long(v), *them) for k, v in by.items()}, first)
    c = pick(a=.6)
    ok("the choice: the lowest mean RMSE on the first streams, not on all, with every score", c["winner"] == "C-E y" and c["streams"] == first and abs(c["means"]["B-E x"] - .601) < 1e-9 and np.allclose(c["scores"]["C-E z"], [.52, .521, .522]))
    ok("... whichever method it is of", pick(a=.45)["winner"] == "B-E x")
    ok("... under E by the mean over the ensembles", pick(a=.45, b=.6)["winner"] == "C-E y" and pick(a=.3, b=.6)["winner"] == "B-E x" and pick(b=.6, a=.3)["winner"] == "B-E x")
    p = X.reading_p({"A": long(.6)}, first, "C-E y")
    ok("P: the frozen rival on all streams, no other in its place", (p["winner"], p["gain"]["n"], p["last"]["n"]) == ("C-E y", 6, 3) and abs(p["theirs"] - .7) < 1e-9 and abs(p["ours"] - .425) < 1e-9)
    ok("... and on the last ones alone", abs(p["theirs_last"] - .9) < 1e-9 and abs(p["last"]["mean"] - .46) < 1e-9 and p["last_word"] == "BETTER")
    ok("... every method's lowest on the first streams beside it", {k: v["best"] for k, v in p["methods"].items()} == {"C-E": "C-E y", "B-E": "B-E x"} and p["methods"]["B-E"]["gain"]["n"] == 3
       and abs(p["methods"]["B-E"]["gain"]["mean"] - .191) < 1e-9 and abs(p["ours_first"] - .41) < 1e-9)
    p = X.reading_p({"E 1": long(.45), "E 2": long(.3)}, first, "B-E x")
    ok("a B-E that was chosen is judged on all streams too", (p["gain"]["n"], p["last"]["n"], p["first"]) == (6, 3, 3) and abs(p["ours"] - .425) < 1e-9 and {v["n"] for v in p["each"].values()} == {6})
    ok("... with the ensembles counted on them", p["side"] == 1 and p["last_word"] == "WORSE")

    arms = lambda **k: {f"R4_{i}": row(**{a: tuple(x + i * (j + 1) / 2000 for x in v) for j, (a, v) in enumerate(k.items())}) for i in range(4)}
    q = X.reading_m(arms(memory=(.4, .3, .8, .45, .5), static=(.45, .5, .6, .40, .5)))            # better on all and at revisits, worse at first visits (by 0.2) and late
    ok("M: every word from its own batches", (q["all"], q["revisits"], q["first"]) == ("HELPS", "HELPS", "HARM") and abs(q["harm"]["mean"] - (.2 - .00075)) < 1e-9)
    q = X.reading_m(arms(memory=(.5, .6, .5, .30, .5), static=(.45, .5, .6, .40, .5)))
    ok("... and the other way round; better at first visits is no harm within a limit", (q["all"], q["revisits"], q["first"]) == ("HARMS", "HARMS", "MEMORY IS BETTER"))
    w = lambda mean, half: X.loss_word(g(mean, half), .15)
    ok("a loss in words", [w(-.05, .02), w(.0, .05), w(.05, .02), w(.1, .1), w(.2, .3)]
       == ["MEMORY IS BETTER", "NO HARM WITHIN THE TOLERANCE OF 0.15 MIN", "LOSS, WITHIN THE TOLERANCE OF 0.15 MIN", "HARM NOT EXCLUDED", "HARM"])
    n = lambda name, *loss: X.reading_n({f"{name}{i}": row(memory=.4 + v, free=.4) for i, v in enumerate(loss)})["verdict"]
    ok("N: the upper end over streams, the mean on the one stream PAPER, always with the tolerance", n("P20_", -.01, .02, .01) == "NO HARM WITHIN THE TOLERANCE OF 0.05 MIN" and n("P20_", .0, .06, .03) == "HARM NOT EXCLUDED"
       and n("P20_", -.03, -.02, -.03) == n("PAPER_p", -.03, -.02, -.03) == "NO HARM WITHIN THE TOLERANCE OF 0.05 MIN" and n("P20_", .02, .021, .022) == "LOSS, WITHIN THE TOLERANCE OF 0.05 MIN"
       and n("P20_", .07, .06, .08) == "HARM" and n("PAPER_p", .0, .06, .03) == "NO HARM WITHIN THE TOLERANCE OF 0.05 MIN")
    f = lambda d, k=0.0: X.reading_r({"a": row(memory=.4 + d, static=.4 + k, memory_grid=.4, static_grid=.4)})["agree"]
    ok("R: 0.02 min, both signs, both arms", f(.019) and not f(.021) and not f(-.021) and not f(0.0, .021) and not f(0.0, -.021))


# ------------------------------------------------------------------------------------------------------------ choice and report on made-up records
def invented(out: Path, plan: dict, off: dict, drop=()) -> dict:
    """Records of a whole launch with made-up estimates, truth + a constant: off {arm or "method cell": its error, or a function of (kind, stream's number, emulator)}; the choice by the job.
    Streams are never built: a new redraw gets a made-up digest, PAPER and MODE0 those of v5.22's records."""
    m = dict(plan=plan, key="k", commit="c" * 40, development=False, digests=V.old_digests(), beside={})
    seg = [dict(tau=4 * i, len=4, revisit=i > 2) for i in range(6)]
    say = lambda name, r: V.write_json(out / f"{name}.json", dict(r, name=name, manifest="k", version=V.VERSION))

    def about(u):
        if u.arm in S.KNOWN:
            old = V.old_ours(u)
            return {k: old[k] for k in ("digest", "segments", "truth")}
        return dict(digest=f"d{u.seed}", segments=seg, truth=[10.0] * 24)

    def theta(arm, u, e, a):
        v = off.get(arm, 1.0)
        v = v(u.arm, int(u.split or 0), e) if callable(v) else v
        return [x + v for x in a["truth"]]

    names = [*A.ARMS, *(f"{a} grid" for a in A.ARMS)]
    for name, (u, _, (e,)) in V.jobs("ours", plan).items():
        if name not in drop:
            a = about(u)
            say(name, dict(a, unit=list(u), emulator=e, laws={k: theta(k, u, e, a) for k in names}, filters=dict(memory=dict(stored=[], clouds=[])), same_as_v522=0, seconds={}))
    run = lambda u, method, c, e, a: dict(method=method, cell=c, emulator=e, theta=theta(f"{method} {c}", u, e, a), restarts=[], seconds=1.0)
    for name, (u, method, es) in V.jobs("rivals", plan).items():
        a = about(u)
        say(name, dict(a, unit=list(u), method=method, runs=[run(u, method, c, e, a) for e in es for c in A.cells(method)]))
    say("selection", V.selection_job(out, m, (), True))
    for name, (u, _, (e,)) in V.jobs("winner", plan).items():
        a, (method, c) = about(u), V.read_json(out / "selection.json")["groups"]["A" if e == "A" else "E"]["winner"].split(" ", 1)
        say(name, dict(a, unit=list(u), runs=[run(u, method, c, e, a)], selection=V.sha256(out / "selection.json")))
    return m


def t_report():
    """The choice and the report in the full shape of the study, on made-up records."""
    plan, wave = V.launch({}, True), lambda x, by=.01: lambda kind, k, e: x + by * (k % 3 - 1)
    base = {"memory": .40, "memory grid": .40, "static": .46, "static grid": .46, "free": wave(.5), "free grid": .5, "free-q": .5, "free-q grid": .5, "C-E prior matched": wave(.50), "B-E prior": .60}
    late = lambda early, then: lambda kind, k, e: (early if k < 4112 else then) + .01 * (k % 3 - 1)

    def made(drop=(), **off):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            m = invented(out, plan, {**base, **{k.replace("_", " ").replace("C E", "C-E").replace("B E", "B-E"): v for k, v in off.items()}}, drop)
            r = T.make(out, m, {})
            return r, r["markdown"], json.loads(json.dumps(r, allow_nan=False)), V.read_json(out / "selection.json")

    r, text, j, sel = made()
    p = j["readings"]["R4 E"]["p"]
    ok("the study's report: the frozen rival on all 24 and on the last 12", p["winner"] == "C-E prior matched" and (p["gain"]["n"], p["last"]["n"]) == (24, 12) and p["verdict"] == "CLEARLY BETTER"
       and "| P, E, the last 12 alone | BETTER |" in text and "descriptive" in text and "excludes 0" in text and "| M, E, all batches | HELPS | `static` minus `memory` 0.060" in text)
    ok("... the file of the choice has all 14 configurations, their scores on 12 streams and the digests of 144 records", len(sel["groups"]["E"]["means"]) == 14 and {len(v) for v in sel["groups"]["E"]["scores"].values()} == {12} and len(sel["records"]) == 144 and sel["redraws"] == 30)
    ok("... M over all 24", j["readings"]["R4 E"]["m"]["gains"]["rmse"]["n"] == 24 and j["readings"]["R4 A"]["m"]["harm"]["n"] == 24)
    ok("... MODE0 has no word, its loss stands beside N", not {"n", "p", "m"} & {*j["readings"]["MODE0 E"]} and "| beside N: MODE0, E | no reading |" in text and text.index("N, PAPER, A") < text.index("beside N: MODE0, E"))
    ok("... what the specification wants said", all(w in " ".join(text.split()) for w in ("theta is constant inside a regime and a level that comes back is exactly the old one", "published detector settings", "outside the design it was published for",
       "under A alone, however clear, is no evidence for E", "MODE0 is mode 0's own rows, no redraw", "conditional on these historical rows", "What a gain in reading P means", "M compares `memory` with `static`, the same filter without memory", "it is open whether a lead in P comes from the memory or from the constant theta", "median")))
    _, text, j, _ = made(C_E_prior_matched=late(.54, .40))
    p = j["readings"]["R4 E"]["p"]
    ok("a lead that the last 12 do not show is qualified, in both files", p["all_word"] == "CLEARLY BETTER" and p["verdict"] == "CLEARLY BETTER ON ALL 24 (descriptive); THE LAST 12 ALONE: NOT DECIDED" and "may not be written without saying so" in text and "includes 0" in text)
    _, text, j, sel = made(B_E_prior=late(.45, .70))
    p = j["readings"]["R4 A"]["p"]
    ok("a B-E wins on the first 12: it alone runs on the last 12 and is judged on all 24", sel["groups"]["A"]["winner"] == p["winner"] == "B-E prior" and p["gain"]["n"] == 24 and abs(p["theirs_last"] - .70) < 1e-9 and "C-E prior matched" not in j["tables"]["R4 A"]["R4_s4112_k4112"])
    _, text, j, _ = made(static_grid=lambda kind, k, e: .46 if kind != "R4" else .49, memory_grid=lambda kind, k, e: .43 if kind in ("P20", "MODE0") else .40)
    words = json.dumps({k: v for k, v in j["readings"].items() if k.split()[0] in ("R4", "P20", "MODE0")})
    shown = "\n".join(v for v in text.split("| R, ")[0].split("## Readings")[1].splitlines() if "PAPER" not in v)
    ok("where R fails no word stands, in neither file", not any(w in words + shown for w in ("BETTER", "HELPS", "NO HARM WITHIN THE TOLERANCE OF 0.15", "UNDECIDED", "HARM NOT")) and words.count(X.UNUSED) == 2 * (3 + 3 + 1))
    ok("... the gains per ensemble say so, and no sentence is made", f"all redraws ({X.UNUSED})" in text and f"Under E no sentence about the paper's code: {X.UNUSED}" in text and "excludes 0" not in text)
    ok("... PAPER, where R holds, keeps its word", j["readings"]["PAPER E"]["n"]["verdict"] == "NO HARM WITHIN THE TOLERANCE OF 0.05 MIN")
    lost = "ours_MODE0_p1_E52140"
    _, text, j, _ = made(drop=(lost,))
    ok("a MODE0 job that failed is named and takes nothing else away", j["missing"] == [lost] and f"INCOMPLETE: 1 jobs of ours on MODE0 have failed: {lost}" in text and "MODE0 E" not in j["readings"] and "MODE0 A" in j["readings"] and "R4 E" in j["readings"]
       and j["incomplete"] == ["MODE0 E"] and "| beside N: MODE0, E | INCOMPLETE |" in text)
    _, text, j, _ = made(drop=tuple(f"ours_MODE0_p{i}_E52140" for i in range(3)))
    ok("... all three of one ensemble: E is not read from the other four", "MODE0 E" not in j["readings"] and j["incomplete"] == ["MODE0 E"] and "| beside N: MODE0, E | INCOMPLETE |" in text and "## MODE0, E" not in text)


def t_choice():
    """The choice is made once, from the records; what does not fit stops the report."""
    plan = V.launch({}, True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        m = invented(out, plan, {"C-E prior matched": .5, "RRA prior": .6, "B-E prior": lambda kind, k, e: .7 if e == "A" else .4})
        f, one, late = out / "selection.json", out / "rivals_RRA_R4_s4103_k4103_A.json", out / "winner_R4_s4115_k4115_A.json"
        keep, V.read_manifest = V.read_manifest, lambda out, real: m
        try:
            ok("neither the choice nor what it rests on is made again", refused(lambda: V.run("selection", out, True), "has been made") and refused(lambda: V.run(one.stem, out, True), "has been made"))
            f.rename(out / "away")
            ok("... nor while a winner job is there", refused(lambda: V.run("selection", out, True), "72 winner jobs are there"))
            (out / "away").rename(f)
        finally:
            V.read_manifest = keep
        T.make(out, m, {})
        keep, ran = V.rivals_job, []
        V.rivals_job = lambda out, m, job, real, only: ran.append((job[2][0], f"{job[1]} {only}")) or {}
        try:
            made = [V.winner_job(out, m, v, True) for v in V.jobs("winner", plan).values()]
        finally:
            V.rivals_job = keep
        ok("a winner job runs the winner of its own emulator group", len(ran) == 72 and {*ran} == {(e, "C-E prior matched" if e == "A" else "B-E prior") for e in A.EMULATORS} and {v["selection"] for v in made} == {V.sha256(f)})

        def dispatched(change, *words):
            """Whether a winner job with a changed selection.json stops before anything runs."""
            old, keep, ran = f.read_bytes(), V.rivals_job, []
            r = json.loads(old)
            change(r)
            V.write_json(f, r)
            V.rivals_job = lambda *a: ran.append(a) or {}
            try:
                return refused(lambda: V.winner_job(out, m, V.jobs("winner", plan)[late.stem], True), *words) and not ran
            finally:
                V.rivals_job = keep
                f.write_bytes(old)
        ok("a winner job does not start with a damaged choice: another winner, another score, another digest", dispatched(lambda r: r["groups"]["A"].update(winner="C-E matched"), "not the choice")
           and dispatched(lambda r: r["groups"]["E"]["means"].update({"RRA prior": .1}), "not the choice") and dispatched(lambda r: r["records"].update({one.stem: "0"}), "not the choice"))
        keep, V.chosen = V.chosen, lambda out, m: {}                                  # as if the records gave it
        try:
            ok("... nor with a configuration that is none of the 14", dispatched(lambda r: r["groups"]["A"].update(winner="C-E matched"), "C-E matched is not one of"))
        finally:
            V.chosen = keep

        def broken(path, change, *words):
            old = path.read_bytes()
            r = json.loads(old)
            change(r)
            V.write_json(path, r)
            try:
                got = refused(lambda: T.make(out, m, {}), *words)
            except (KeyError, ValueError):               # it went on with the wrong record
                got = False
            path.write_bytes(old)
            return got
        ok("another winner in the file is seen", broken(f, lambda r: r["groups"]["A"].update(winner="RRA prior"), "not the choice"))
        ok("a rival's record that changed after the choice is seen", broken(one, lambda r: r.update(more=1), "not the choice"))
        ok("a winner job with another configuration, or made with another choice, is seen", broken(late, lambda r: r["runs"][0].update(cell="prior"), "not the runs") and broken(late, lambda r: r.update(selection="0"), "not the runs"))
        same_digest, old = out / "ours_P20_s4131_k4131_A.json", V.old_digests()
        ok("two redraws that are one stream are seen", broken(same_digest, lambda r: r.update(digest="d4100")))
        for q in out.glob("ours_P20_s4131_*.json"):
            V.write_json(q, dict(V.read_json(q), digest=old[0]))
        ok("a new redraw that is a stream of v5.22 is seen", len(old) >= 6 and refused(lambda: V.distinct(out, m), "a stream of v5.22"))
        for q in out.glob("ours_P20_s4131_*.json"):
            V.write_json(q, dict(V.read_json(q), digest="d4100"))
        ok("... and one that is another new one", refused(lambda: V.distinct(out, m), "the same stream"))
        for q in (f, *out.glob("winner_*.json")):
            q.unlink()
        ok("the choice is not made before the redraws differ", refused(lambda: V.selection_job(out, m, (), True), "the same stream"))


def t_spec():
    ok("the constants of the code are the specification's", not refused(V.precheck))
    text = (V.ROOT / V.SPEC).read_text(encoding="utf-8")
    ok("the specification has at most 110 lines", len(text.splitlines()) <= 110)
    n = {p: len(V.jobs(p, V.launch({}, True))) for p in V.PARTS}
    launcher = (V.ROOT / V.LAUNCHER).read_text(encoding="utf-8")
    ok("the jobs the launcher announces", all(f"#   {p:<9} {n[p]:>4}   " in launcher for p in V.PARTS))


# ------------------------------------------------------------------------------------------------------------ runner and launcher
def t_runner():
    ok("the study takes no settings", refused(lambda: V.launch(dict(streams="1"), True), "the study has"))
    ok("development does not write into a study's folder", refused(lambda: V.check_launch(V.ROOT / V.DIR / "x", False), "may not write") and refused(lambda: V.check_launch(V.ROOT / "figs/recall/s22/x", False), "may not write"))
    ok("the study writes nowhere else", refused(lambda: V.check_launch("/tmp", True), "writes to"))
    keep, V.R.uncommitted = V.R.uncommitted, lambda root, paths: [f" M {p}" for p in paths if p.startswith("tools/recall_static")]
    try:
        ok("the study needs committed files, this package's too", refused(lambda: V.check_launch(V.ROOT / V.DIR, True), "committed", "tools/recall_static"))
    finally:
        V.R.uncommitted = keep
    b = V.basis(dict(streams="1"), False)
    ok("in the key: this package's code, v5.24's, v5.22's, calib, the networks; not the readings", {*(f"tools/recall_static/{f}.py" for f in ("__init__", "filters", "streams", "arms", "choice", "run_v528")), *V.USED, "tools/recall_compare/methods.py", "calib/**/*.py"} <= {*b["code"]} and len(b["source"]["networks"]) == 25
       and not {*V.SUMMARY} & {*b["code"]})
    ok("a change of code is seen", V.changed(b, dict(b, code=dict(b["code"], **{V.RUNS[1]: "0"}))) == [f"code {V.RUNS[1]}"] and not V.changed(b, dict(b, key="0")))


def t_launch():
    """A small development launch by the launcher with a MODE0 job that fails; then again, resumed after the choice of the rival."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
    f = V.ROOT / V.LAUNCHER
    go = lambda **e: subprocess.run(["bash", str(f)], env={**env, **e}, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x"
        ok("a development launch needs both settings", "together" in go(BRPC_V528_DEV="--streams 1").stderr)
        given = dict(BRPC_V528_DEV='--streams 2 --full 1 --kinds R4,MODE0 --methods C-E --emulators A', BRPC_V528_OUT=str(out), BRPC_V528_WORKERS="4")
        (out / "ours_MODE0_p0_A.json").mkdir(parents=True)                            # no file can be put there: this job fails at its end
        r = go(**given)
        log = (out / "s28_v528_run.log").read_text() if (out / "s28_v528_run.log").is_file() else r.stderr
        ok("a MODE0 job that fails is named, the others go on, the exit code is 1", r.returncode == 1 and log.count("MISSING") == 1 and "MISSING ours_MODE0_p0_A" in log and log.count(" rc=0 ") == 7 and "ALLDONE" in log)
        ok("... in the order of the parts", log.index("DONE ours_R4") < log.index("DONE rivals_") < log.index("DONE selection") < log.index("DONE winner_R4_s1081") < log.index("DONE report"))
        ok("... the report names it", "INCOMPLETE" in (out / "report.md").read_text() and json.loads((out / "report.json").read_text())["missing"] == ["ours_MODE0_p0_A"])
        before = {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        (out / "ours_MODE0_p0_A.json").rmdir()
        (out / "winner_R4_s1081_k410_A.json").unlink()                                # as if stopped after the choice; the report that lacks the MODE0 job stays there
        r = go(**given)
        now = {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        ok("the same command again: what is missing is run, the choice and all else stay", r.returncode == 0 and {k for k in now if now[k] != before.get(k)} == {"ours_MODE0_p0_A.json", "winner_R4_s1081_k410_A.json", "report.json"})
        rep, j = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
        ok("the report: development, readings P and M under A, MODE0 apart", "DEVELOPMENT" in rep and "| P, A |" in rep and "| M, A, all batches |" in rep and "a known limitation" in rep and "N, MODE0" not in rep and "INCOMPLETE" not in rep)
        ok("... the rival is the lowest on the first stream, and alone on the second", j["selection"] == {"A": min(((v["rmse"], a) for a, v in j["tables"]["R4 A"][OLD.name].items() if a.startswith("C-E")))[1]}
           and [a for a in j["tables"]["R4 A"]["R4_s1081_k410"] if a.startswith("C-E")] == [j["selection"]["A"]])
        row = j["tables"]["R4 A"][OLD.name]
        ok("... the scores are those of the records", abs(row["free"]["rmse"] - 0.702) < 5e-4 and abs(row["C-E prior matched"]["rmse"] - 0.712) < 5e-4 and abs(row["C-E warm-up 1, noise 0.10"]["rmse"] - 0.711) < 5e-4)
        ok("... free on MODE0 was compared with v5.22's record", j["same_as_v522"] == 2 * 4 * 288 + 2 * 4 * 60)
        words = "".join(p.read_text() for p in out.glob("*.txt")) + (out / "s28_v528_run.log").read_text()
        ok("no result in the log or in the jobs' words", not any(w in words for w in ("RMSE", "rmse", "BETTER", "UNDECIDED", "gain", "prior", "warm-up")))
        (out / "winner_R4_s1081_k410_A.json").unlink()
        r, old = go(**given), now
        now = {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        ok("a winner record that is made again after the report: the report is made again", r.returncode == 0 and {k for k in now if now[k] != old[k]} == {"winner_R4_s1081_k410_A.json", "report.json"})
        r = go(**given)
        ok("once more: nothing is run twice", r.returncode == 0 and now == {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")})
        r = go(**dict(given, BRPC_V528_DEV="--streams 2 --kinds R4 --methods C-E --emulators A"))
        ok("other settings in the same folder are refused", r.returncode == 1 and "manifest of other runs" in r.stderr)
        (out / "ours_R4_s1080_k400_A.json").rename(out / "away")
        (out / "report.json").unlink()
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_static.run_v528", "run", "report", "--out", str(out)], cwd=V.ROOT, env=env, capture_output=True, text=True)
        ok("without a job that has a verdict nothing goes on", r.returncode != 0 and "are not there yet" in r.stderr)
        (out / "away").rename(out / "ours_R4_s1080_k400_A.json")
        m = json.loads((out / "manifest.json").read_text())
        m["code"][V.RUNS[1]] = "0"
        (out / "manifest.json").write_text(json.dumps(m))
        r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_static.run_v528", "run", "report", "--out", str(out)], cwd=V.ROOT, env=env, capture_output=True, text=True)
        ok("a job refuses to go on with other code", r.returncode != 0 and "changed since the launch" in r.stderr)


TESTS = (t_grid, t_jump, t_likelihood, t_toy, t_moves, t_filter, t_look, t_regimes, t_memory, t_return, t_arms, t_v522, t_rivals, t_streams, t_readings, t_report, t_choice, t_spec, t_runner, t_launch)


def main(argv=None) -> int:
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    ok("no check asked the builder for a redraw of the study", not ASKED)
    print(f"{'the named' if asked else 'all'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
