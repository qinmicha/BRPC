"""Checks of v5.30 (docs/notes/v530_spec.md).  Run from the repository root:

    python -m tools.recall_learn.test_v530 [t_filter ...]

On artificial responses, on the old redraws and on made-up likelihoods alone.  No check can build a redraw of the study: streams.make refuses them while CHECKS is set, and below it the builder
of R4 and P20 (dim_real.make_real_stream) and those of SWING and MIX (streams.swing, streams.mix) are replaced here by ones that refuse its numbers, so that it holds with streams.py broken too;
at the end nobody may have asked them.  faults_v530.py puts faults into a copy of the package and expects these checks to fail.  Helpers come from v5.28's checks."""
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
from pathlib import Path

import numpy as np
from scipy.stats import truncnorm

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as DR
from tools.recall_compare import ours as O
from tools.recall_compare import streams as S0
from tools.recall_static import filters as F8
from tools.recall_static import test_v528 as T8
from tools.recall_static.test_v528 import E1, Toy, artificial, ok, refused, same, shared

from . import arms as A
from . import filters as F
from . import readings as X
from . import report as T
from . import run_v530 as V
from . import streams as S
from . import unused as U

STUDY, ASKED = range(4500, 4600), []                      # written out: not what streams.py says


def watched(build):
    """A builder of streams without the study's redraws."""
    def f(*a, **k):
        if any(isinstance(v, (int, np.integer)) and v in STUDY for v in (*a, *k.values())):
            ASKED.append((a, k))
            raise SystemExit("the builder was asked for a redraw of the study by a check")
        return build(*a, **k)
    return f


BUILDERS = S.swing, S.mix                                # as streams.py has them, without the watch
DR.make_real_stream, S.swing, S.mix = watched(DR.make_real_stream), watched(S.swing), watched(S.mix)
os.environ[S.CHECKS] = "1"
rms = lambda a: float(np.sqrt(np.mean(np.square(a))))
trial = lambda kind, i=0: S.make(S.Unit(kind, *(S.TRIAL + i,) * 3), False)


def particle(sh, batches: int, key=(1, 2), **k) -> F.Run:
    return F.run(F.Plant(sh, "A", None), batches, key, F.Settings(**k))


def shared_of(st):
    return O.Ours(S.seen(st), V.V.N.Emulators()).sh


# ------------------------------------------------------------------------------------------------------------ the model
def t_same():
    """Constant theta alone and v5.28's hazard: v5.28's `memory`, on the grid and draw for draw."""
    sh, a = shared(), F.Settings(scales=(0.0,), hazard=0.05)
    g, old = F.grid(sh, "A", 60, a, 1201), F8.grid(sh, "A", 60)
    ok("Q = {0} and h = 0.05: the grid is that of `memory`", np.abs(g.mean - old.mean).max() < 1e-9 and np.abs(g.lz - old.lz).max() < 1e-9 and g.stored == old.stored and len(g.stored) >= 3 and same(g.law, np.ones((60, 1))))
    vague = Toy([1.0] * 6 + [1.6] * 6 + [1.0] * 6, [0.35] * 18).points                  # changes that stay in doubt: births before the recorded regime keep mass
    doubt, old = F.grid(vague, "A", 18, a, 1201), F8.grid(vague, "A", 18)
    ok("... also where a recorded change stays in doubt", np.abs(doubt.mean - old.mean).max() < 1e-9 and np.abs(doubt.lz - old.lz).max() < 1e-9 and len(doubt.changes) >= 1)
    keep = F.TAG
    try:
        F.TAG = F8.TAG
        r, old = F.run(F.Plant(sh, "A", None), 60, (1, 2), a), F8.run(F8.Plant(sh, "A", None), 60, (1, 2))
    finally:
        F.TAG = keep
    ok("... and so are the particles, with its random numbers", np.abs(r.mean - old.mean).max() < 1e-9 and np.abs(r.lz - old.lz).max() < 1e-9 and r.stored == old.stored and r.accepted == old.accepted > 0)
    ok("... the evidence of one batch is no more than the likelihood under U", abs(g.lz[0] - float(np.log(np.exp(F.A.grid_of(sh.prob, 1201).U) @ np.exp(np.ravel(sh.L["A"][0]))))) < 1e-9)


def t_grid():
    """The grid against the sum over all histories of changes and scales, written out, on 61 points."""
    sh, n = shared(), 4
    x = F.A.grid_of(sh.prob, 61).x
    w, L = np.r_[0.5, np.ones(59), 0.5] / 60, [np.ravel(sh.L["A"][t])[::20] for t in range(n)]
    span, q = x[-1] - x[0], (0.0, 1 / 16, 1 / 8)
    move = [np.eye(61)] + [(lambda k: k / k.sum(1, keepdims=True))(np.exp(-0.5 * ((x[None] - x[:, None]) / (v * span)) ** 2) * w) for v in q[1:]]
    for name, fixed, hazard in (("fixed", 0.2, [0.2] * 5), ("learned", None, [None, 1 / 20, 1 / 21, 1 / 22])):
        law, total, by = np.zeros(61), 0.0, np.zeros(3)
        for jumps in itertools.product((0, 1), repeat=n - 1):
            starts = [0] + [t for t, j in enumerate(jumps, 1) if j]
            for scales in itertools.product(range(3), repeat=len(starts)):
                weight = 1.0
                for t in range(n):
                    if t in starts:
                        k = scales[starts.index(t)]
                        weight *= (0.5, 0.25, 0.25)[k] * (hazard[t] if t else 1.0) * (p.sum() if t else 1.0)
                        p = w.copy()
                    else:
                        weight *= 1 - hazard[t]
                        p = p @ move[k]
                    p = p * np.exp(L[t])
                law, total, by[k] = law + weight * p, total + weight * p.sum(), by[k] + weight * p.sum()
        r = F.grid(sh, "A", n, F.Settings(scales=q, hazard=fixed), 61)
        ok(f"hazard {name}: mean, evidence and the posterior of the scale are the sums over all histories", not r.changes and abs(r.mean[-1] - (sh.prob.err_zero + sh.prob.err_scale * (law @ x) / total)) < 1e-9
           and abs(r.lz.sum() - math.log(total)) < 1e-9 and np.abs(r.scale[-1] - by / total).max() < 1e-9)
    ok("601 and 1,201 points give the same to 0.002 min", np.abs(F.grid(sh, "A", 60).mean - F.grid(sh, "A", 60, points=1201).mean).max() < 0.002)


def short() -> Toy:
    """Clear regimes of 6, 2, 6, 5 (the first again) and 5 batches: the second is too short to be stored, the fourth takes the place of the first's cloud."""
    return Toy([1.0] * 6 + [2.5] * 2 + [1.8] * 6 + [1.02] * 5 + [2.5] * 5, [0.05] * 24)


def t_counts():
    """h_t and p_t from their definition, for the particles and the grid."""
    c = F.Counts(F.Settings())
    ok("the first birth is certain, h_1 = 1/20, h_2 = 1/21", [c.hazard(t) for t in range(3)] == [1.0, 1 / 20, 1 / 21])
    ok("the prior: a half for q = 0, a twelfth for each of the six others; one scale alone has prior 1", np.allclose(c.law(), [0.5] + [1 / 12] * 6) and same(F.Counts(F.Settings(scales=(0.0,))).law(), [1.0]))
    ok("the scales in minutes", np.allclose(29 * np.array(F.SCALES), [0, .1132813, .2265625, .453125, .90625, 1.8125, 3.625], atol=1e-6))
    toy = short()
    for name, r in (("particles", F.run(toy, 24, (4, 1))), ("grid", F.grid(toy.points, "A", 24))):
        ok(f"{name}: four changes, of which three leave a regime of four batches or more", [v[1:] for v in r.changes] == [(0, 6), (6, 8), (8, 14), (14, 19)] and [v[1:] for v in r.stored] == [(0, 6), (8, 14), (14, 19)])
        h, p = [], []
        for t in range(24):
            n = sum(v[0] < t for v in r.changes)
            votes = np.sum([r.scale[b - 1] for s, a, b in r.stored if s < t] or [np.zeros(7)], 0)
            h.append(1.0 if t == 0 else (1 + n) / (19 + t))
            p.append((np.array([6, 1, 1, 1, 1, 1, 1]) / 12 + votes) / (1 + votes.sum()))
        ok(f"{name}: h_t counts every change recorded before batch t, the short regime's too", np.allclose(r.hazard, h, atol=1e-12))
        ok(f"{name}: p_t has one vote per stored regime, its last batch's posterior over all births", np.allclose(r.law, p, atol=1e-12) and np.allclose(r.law.sum(1), 1.0) and np.allclose(r.scale.sum(1), 1.0))
        ok(f"{name}: a cloud that was replaced leaves its vote", len(r.clouds) == 2 and abs(r.law[-1][0] * 4 - 0.5 - sum(r.scale[b - 1][0] for _, _, b in r.stored)) < 1e-9)
    ok("... and constant regimes make q = 0 more probable, moving ones less", F.grid(short().points, "A", 24).law[-1][0] > 0.6 and drifts().law[-1][0] < 0.35)


def drifts() -> F.Run:
    """Two moving regimes with a jump between and one after."""
    path = np.r_[0.5 + 0.12 * np.arange(12), 0.4 + 0.12 * np.arange(12), 2.8 - 0.12 * np.arange(8)]
    return F.grid(Toy(path, [0.03] * 32).points, "A", 32)


def t_weights():
    """Every weight of a tiny run against the specification's formula, by plain loops."""
    toy, seen, sampled, a = Toy([1.0] * 5 + [2.4] * 6, [0.05] * 5 + [0.2] * 6), [], [], F.Settings(stay=80, jump=20, floor=8)
    keep = F.normalised, F.weighted_draws, F.move
    moved = []
    try:
        F.normalised = lambda lw: seen.append(np.array(lw)) or keep[0](lw)
        F.weighted_draws = lambda *v: sampled.append(keep[1](*v)) or sampled[-1]
        F.move = lambda *v: moved.append(keep[2](*v)) or moved[-1]
        r = F.run(toy, 11, (8, 0), a)
    finally:
        F.normalised, F.weighted_draws, F.move = keep
    ok("a cloud serves in the tiny run", len(moved) >= 3 and len(r.stored) == 1)
    first, bad, size = 11 - len(moved), [], []
    for t in range(1, 11):
        lw, s, old = seen[t], sampled[t], moved[t - first] if t >= first else np.zeros((0, 1))
        C_, m, h, p = len(old) // 256, 0.5 if len(old) else 0.0, r.hazard[t], r.law[t]
        for q in range(7):
            for j in range(20):
                bad.append(lw[80 + 20 * q + j] - math.log(h * (1 - m) * p[q]) - s.logv[j])
            for j in range(0, len(old), 17):
                bad.append(lw[80 + 140 + len(old) * q + j] - (math.log(h * m * p[q] / (256 * C_)) - 0.5 * ((old[j, 0] - toy.c[t]) / toy.s[t]) ** 2))
        size.append(len(lw) == 80 + 7 * (20 + len(old)))
    ok("new regimes: h_t (1 - m) p_t(q) v_j and h_t m p_t(q) L_t / (256 C), every point once for each q", max(map(abs, bad)) < 1e-9 and all(size))
    ok("... at batch 0 the whole mass is new", np.allclose(seen[0], np.log(np.repeat(r.law[0], 80)) + np.tile(sampled[0].logv, 7), atol=1e-12))
    # the stay part, on batches that say nothing: the weights of class q are (1 - h) W_q / N_q
    flat, seen = Toy([1.0] + [1.5] * 4, [0.3] + [1e9] * 4), []
    try:
        F.normalised = lambda lw: seen.append(np.array(lw)) or keep[0](lw)
        r = F.run(flat, 5, (8, 1), a)
    finally:
        F.normalised = keep[0]
    good = []
    for t in range(1, 5):
        n = F.share(r.scale[t - 1], 80, 8)
        want = np.concatenate([np.full(k, (1 - r.hazard[t]) * W / k) for W, k in zip(r.scale[t - 1], n)])
        good.append(np.abs(np.exp(seen[t][:80]) - want).max() < 1e-9)
    ok("stay: (1 - h_t) W_q L_t / N_q", all(good))
    n = F.share(np.array([.9, .05, .05, 1e-9]), 1024, 64)
    ok("every scale has at least 64 particles, all 1,024 are given, the rest by mass", same(n, [755, 103, 102, 64]))


def t_moves():
    """The kernel; and a class at rest is not moved but by steps that leave its law."""
    g = np.random.default_rng(5)
    for th, q in ((0.05, 0.375), (1.5, 0.375), (2.99, 0.0117)):
        x, law = F.walk(np.full((40000, 1), th), q, g)[:, 0], truncnorm(-th / q, (3 - th) / q, th, q)
        ok(f"from {th} with q = {q}: a normal truncated to the box", abs(x.mean() - law.mean()) < 5 * law.std() / 200 and abs(x.std() / law.std() - 1) < 0.02 and x.min() >= 0 and x.max() <= 3)
    toy = Toy([0.9] + [1.5] * 30, [0.5] + [1e3] * 30)                                  # one batch with something to say, thirty without
    s = dict(memory=0.0, hazard=1e-9)
    grid = F.grid(toy.points, "A", 31, F.Settings(**s))
    rs = [F.run(toy, 31, (5, k), F.Settings(**s, distinct=1.1)) for k in range(12)]
    d = np.mean([r.mean - grid.mean for r in rs], 0)
    ok("thirty batches without information: moving classes spread, the constant one stays, as on the grid", np.abs(d[-15:]).max() < 0.35 and abs(d[-15:].mean()) < 0.15 and all(0.3 < r.accepted < 0.9 for r in rs) and grid.mean[-1] - grid.mean[0] > 0.5)


def t_filter():
    """Particles against the grid, on constant and on drifting streams."""
    st = trial("SWING")
    for name, sh, n, far in (("constant", shared(), 60, (0.5, 0.8, 0.12)), ("drift", shared_of(st), 60, (1.2, 1.5, 0.25))):         # blind moves: noisier under drift
        for m in (0.5, 0.0):
            g = F.grid(sh, "A", n, F.Settings(memory=m))
            rs = [particle(sh, n, (7, k), memory=m) for k in range(6)]
            d = np.array([r.mean - g.mean for r in rs])
            ok(f"{name}, m = {m}: the mean of six runs is the grid's, and one run is near it", rms(d.mean(0)) < 0.03 and abs(d.mean()) < 0.01 and max(np.sqrt((d ** 2).mean(1))) < 0.08)
            z = np.array([r.lz.sum() - g.lz.sum() for r in rs])
            ok(f"{name}, m = {m}: the pseudo-evidence, the changes and the posterior of the scales too", abs(z.mean()) < far[0] and z.std() < far[1] and [v[1:] for v in rs[0].changes] == [v[1:] for v in g.changes]
               and np.abs(np.mean([r.scale for r in rs], 0) - g.scale).max() < far[2])
    ok("the drift is seen: little mass at q = 0", g.scale[-1][0] < 0.05 and not g.changes)
    toy = Toy([1.0] * 6 + [2.2] * 6 + [1.3] * 8, [0.1] * 12 + [0.3] * 8)               # a return whose responses are vague: the remembered law decides
    g, rs = F.grid(toy.points, "A", 20), [F.run(toy, 20, (3, k)) for k in range(16)]
    d = np.mean([r.mean - g.mean for r in rs], 0)
    ok("particles and grid agree at a vague return", np.abs(d[12:]).max() < 0.12 and all([v[1:] for v in r.stored] == [v[1:] for v in g.stored] for r in rs) and abs(np.mean([r.lz.sum() for r in rs]) - g.lz.sum()) < 0.15)
    far = F.grid(toy.points, "A", 20, F.Settings(memory=0.0))
    ok("... to which the remembered law pulls the estimate", far.mean[14] - g.mean[14] > 0.5)


# ------------------------------------------------------------------------------------------------------------ what it may know
def t_look():
    """No later batch, no truth, no true border; the hazard and the scales' prior of a batch are fixed before it comes."""
    for name, st, cut in (("constant", artificial(), 30), ("MIX", trial("MIX"), 100)):
        T_ = len(st.batches)
        sh = shared_of(st)
        base, grid = particle(sh, T_), F.grid(sh, "A", T_)
        other = copy.copy(st)
        other.batches = copy.deepcopy(st.batches)
        for b in other.batches[cut:]:
            b["y"] = b["y"][::-1] + 0.7
        so = shared_of(other)
        for how, a, b in (("particles", particle(so, T_), base), ("grid", F.grid(so, "A", T_), grid)):
            ok(f"{name}, {how}: later batches change no estimate before them", same(a.mean[:cut], b.mean[:cut]) and same(a.lz[:cut], b.lz[:cut]) and not same(a.mean[cut:], b.mean[cut:]))
            ok(f"{name}, {how}: h_t and p_t of a batch are there before it", same(a.hazard[:cut + 1], b.hazard[:cut + 1]) and same(a.law[:cut + 1], b.law[:cut + 1]) and len(b.changes) >= 3)
        ok(f"{name}: nor does the length of the stream", same(particle(sh, cut).mean, base.mean[:cut]))
        blind = copy.deepcopy(S.seen(st))
        blind.theta, blind.level, blind.visits, blind.segments, blind.batches = blind.theta * 0 + 7.0, None, [], [], [dict(x=b["x"], y=b["y"]) for b in st.batches]
        sh = O.Ours(blind, V.V.N.Emulators()).sh
        ok(f"{name}: without truths, levels, borders in reach the numbers are the same", same(particle(sh, T_).mean, base.mean) and same(F.grid(sh, "A", T_).mean, grid.mean))
    v = S.seen(trial("MIX"))
    ok("our filters are not told MIX's stretches", v.segments == [] and v.visits == [] and v.level is None)


def t_memory():
    sh, n = shared(), 60
    a, b = particle(sh, n), particle(sh, n, memory=0.0)
    first = a.stored[0][0]
    ok("until a cloud serves, learn and learn m=0 are the same run bit for bit", same(a.mean[:first + 1], b.mean[:first + 1]) and same(a.lz[:first + 1], b.lz[:first + 1]) and same(a.scale[:first + 1], b.scale[:first + 1]))
    ok("... from the next batch on they differ", a.lz[first + 1] != b.lz[first + 1])
    ok("... with the same rules for hazard and scales, and no cloud", A.OURS["learn m=0"] == F.Settings()._replace(memory=0.0) and A.OURS["learn"] == F.Settings() and not b.clouds and len(b.stored) >= 3 and b.law[-1][0] != b.law[0][0]
       and b.hazard[-1] == (1 + len(b.changes)) / (19 + n - 1))
    ok("a run is the same twice, another particle seed is another run", same(particle(sh, n).mean, a.mean) and not same(particle(sh, n, (1, 3)).mean, a.mean))


# ------------------------------------------------------------------------------------------------------------ arms and older records
def t_arms():
    """The four arms under A and E on 24 artificial batches, and rivals on a SWING order."""
    st, emu, sets, rec = T8.under_e()
    sh, r = O.Ours(S.seen(st), emu, rec).sh, {}
    st.path = None
    for e in ("A", E1):
        r[e] = A.ours(st, e, emu, sets, rec)
        laws, like = r[e]["laws"], F.Plant(sh, e, sets.get(e))
        key = A.PF.key("R4", st.unit.seed, st.unit.split, 0)
        ok(f"{e}: every arm is its own filter", same(laws["learn"], F.run(like, 24, key).mean) and same(laws["learn m=0"], F.run(like, 24, key, F.Settings(memory=0.0)).mean) and same(laws["memory"], F8.run(like, 24, key).mean))
        ok(f"{e}: ... and every grid", same(laws["learn grid"], F.grid(sh, e, 24).mean) and same(laws["learn m=0 grid"], F.grid(sh, e, 24, F.Settings(memory=0.0)).mean) and same(laws["memory grid"], F8.grid(sh, e, 24).mean)
           and {*laws} == {*T.OURS})
        q = r[e]["filters"]["learn"]
        ok(f"{e}: what was learned is in the record", len(q["particles"]["hazard"]) == 24 and len(q["grid"]["law"]) == 7 and abs(sum(q["particles"]["scale"]) - 1) < 1e-9)
    ok("the two emulators do not give the same", not same(r["A"]["laws"]["learn grid"], r[E1]["laws"]["learn grid"]))
    json.dumps(r)


def t_rows():
    """The paper's runner is handed mode 0's rows for SWING, each batch as the stream has it, with the plant's responses too."""
    frame, R = DR.plant_frame(0), C.runner()
    st = S.own(S.Unit("SWING", 9700, 9700, 9700), True)   # the plant's responses in an order of development: compared, given to no filter
    with S0.fed():
        f, got = C.FedStream(S.as_mode0(st), R), []
        for _ in st.batches:
            got.append(f.next(20))
        rows = [b["rows"] for b in st.batches]
        ok("the rival's rows are mode 0's, inputs, responses and theta", same(np.concatenate([g[0] for g in got]), frame[list(DR.X_COLS)].to_numpy()[np.ravel(rows)]) and same(np.concatenate([g[1] for g in got]), frame["NetRevenue"].to_numpy()[np.ravel(rows)])
           and same(np.concatenate([g[2] for g in got]), frame["CustomerLbd_min"].to_numpy()[np.ravel(rows)]))
        try:
            C.FedStream(st, R).next(20)
            stopped = False
        except AssertionError as e:
            stopped = "not the recall stream's" in str(e)
        ok("... under its own name it would get mode 1's, and the runner's check would stop it", stopped)
    st, seen, keep = trial("SWING"), [], C.FedStream.next
    try:
        C.FedStream.next = lambda self, n: seen.append(keep(self, n)) or seen[-1]
        run = A.rivals(st, "C-E", ["A"], {"A": [0.01] * 60}, {}, None, "published")
    finally:
        C.FedStream.next = keep
    th = frame["CustomerLbd_min"].to_numpy()
    ok("a rivals job on SWING does that, on artificial responses in development", len(run) == 1 and len(run[0]["theta"]) == 60 and len(seen) >= 60 and all(same(v[2], th[b["rows"]]) and same(v[1], st.raw[b["rows"]]) for v, b in zip(seen, st.batches)))
    ok("no rival runs on MIX", refused(lambda: A.rivals(trial("MIX"), "C-E", ["A"], {}, {}, None), "no rival"))


def t_old():
    """The older arms are the older records' numbers."""
    u = S.Unit("R4", 1080, 400, 400)
    st, m = S.make(u, False), dict(source=V.B.source())
    r = A.ours(st, "A", *V.V.loaded(m, ["A"]))
    ok("free-q on an old redraw is v5.22's record", V.same_as_before(r, u) == 2 * 288)
    ok("... and another number stops the job", refused(lambda: V.same_as_before(dict(r, laws=dict(r["laws"], **{"free-q": [1.0] * 288})), u), "not the older record's numbers"))
    u = S.Unit("MODE0", None, None, 1)
    o, new = V.B.old_ours(u), V.read_json(V.old_file(u, E1))
    r = dict(real=True, digest=new["digest"], emulator=E1, laws={**{k: o["free"][E1][k] for k in ("free-q", "free-q grid")}, **{k: new["laws"][k] for k in ("memory", "memory grid")}})
    ok("a known run is compared with both records, free-q and memory", V.same_as_before(r, u) == 4 * 60 and refused(lambda: V.same_as_before(dict(r, laws=dict(r["laws"], memory=[1.0] * 60)), u), "memory: not the older")
       and refused(lambda: V.same_as_before(dict(r, digest="0"), u), "not the stream"))
    ok("artificial responses are compared with nothing", V.same_as_before(dict(r, real=False, digest="0"), u) == 0)
    ok("the frozen rival is v5.28's choice", V.frozen_before() == V.sha256(V.ROOT / V.V528 / "selection.json") and A.FROZEN.split(" ", 1)[1] in A.cells("C-E"))


# ------------------------------------------------------------------------------------------------------------ streams
def t_swing():
    frame, e = DR.plant_frame(0), DR.emulator()
    th, X_, Y = frame["CustomerLbd_min"].to_numpy(float), e.x_s(frame[list(DR.X_COLS)].to_numpy(float)), e.y_s(frame["NetRevenue"].to_numpy(float))
    st = S.own(S.Unit("SWING", 9701, 9701, 9701), True)   # compared, given to no filter
    rows = np.array([b["rows"] for b in st.batches])
    ok("SWING: every row of mode 0 once, 60 batches of 20", rows.shape == (60, 20) and same(np.sort(rows.ravel()), np.arange(1200)))
    ok("... each whole: inputs, response and theta belong together", all(same(b["x"], X_[r]) and same(b["y"], Y[r]) and abs(b["th"][0] - e.theta_s(th[r]).mean()) < 1e-12 for b, r in zip(st.batches, rows)))
    _, P = S.swing(9701)
    g = np.random.default_rng([S.TAG, 1, 9701])
    path = np.sin(2 * np.pi * (np.arange(1200) / S.period(g) + g.random()))
    ok("... theta has the order of the path", np.all(np.diff(th[rows.ravel()][np.argsort(path, kind="stable")]) >= -1e-9) and st.path["period"] == P)
    ok("... the truth of a batch is its rows' mean theta, and the record tells the steps", np.abs(C.truth_minutes(st) - th[rows].mean(1)).max() < 1e-9 and abs(st.path["largest"] - np.abs(np.diff(th[rows].mean(1))).max()) < 1e-12
       and abs(st.path["within"] - th[rows].std(1).mean()) < 1e-12)
    tied = [S.ranked(np.array([0., 0, 0, 1, 1, 1]), np.array([5., 5, 5, 9, 9, 9 + 1e-12]), np.random.default_rng(k)) for k in range(300)]
    count = np.array([[sum(t[i] == j for t in tied) for j in range(6)] for i in range(6)])
    ok("ties at random: every tied row in every tied place", count[:3, :3].min() > 60 and count[3:, 3:].min() > 60 and count[:3, 3:].max() == 0)
    close = [S.ranked(np.array([0., 1, 2]), np.array([5., 5, 5 + 1e-12]), np.random.default_rng(k)) for k in range(300)]
    ok("... rows that differ by rounding alone are tied", min(sum(t[i] == j for t in close) for i in range(3) for j in range(3)) > 60)
    sides = [S.ranked(np.array([0., 0]), np.array([5., 9]), np.random.default_rng(k))[0] for k in range(300)]
    ok("... on the path's side too", 100 < sum(v == 0 for v in sides) < 200)
    g = np.random.default_rng(1)
    P = np.array([S.period(g) for _ in range(4000)])
    ok("periods: log-uniform on 200 to 1,200 rows without 360 to 440", P.min() >= 200 and P.max() <= 1200 and not ((P > 360) & (P < 440)).any() and abs(np.mean(P < 360) - math.log(1.8) / (math.log(6) - math.log(440 / 360))) < 0.03)
    levels, n = np.unique(np.round(th, 9), return_counts=True)
    ok("mode 0 has 201 values of theta, 199 of them six times, as the specification says", len(levels) == 201 and (n == 6).sum() == 199)


def t_mix():
    a, b = DR.plant_frame(0)["CustomerLbd_min"].to_numpy(float), DR.plant_frame(1)["CustomerLbd_min"].to_numpy(float)
    th, kinds = np.concatenate([a, b]), {}
    for i in range(3):
        st = trial("MIX", i)
        rows, seg = np.array([v["rows"] for v in st.batches]), st.segments
        ok(f"MIX {i}: 192 batches of four, no row twice", rows.shape == (192, 4) and len({*rows.ravel()}) == 768)
        on = np.zeros(192, bool)
        for s in seg:
            on[s["tau"]:s["tau"] + 12] = True
        ok("... constant stretches of mode 1's rows at their level, drifting ones of mode 0's", same(on, np.tile(np.r_[np.ones(12, bool), np.zeros(12, bool)], 8)) and (rows[on] >= 1200).all() and (rows[~on] < 1200).all()
           and all((th[rows[s["tau"]:s["tau"] + 12]] == S.LEVELS[s["reg"]]).all() for s in seg))
        order = [s["reg"] for s in seg]
        ok("... every level twice, never twice running, the second time a return", sorted(order) == [0, 0, 1, 1, 2, 2, 3, 3] and all(x != y for x, y in zip(order, order[1:])) and [s["revisit"] for s in seg] == [v in order[:k] for k, v in enumerate(order)])
        ok("... the four rows of a drifting batch lie together", th[rows[~on]].std(1).mean() < 0.1 and (th[rows[~on]] >= 3).all())
    ok("the drift goes by turns, a swing and a walk", shapes(9700) == ["walk", "swing"] * 4 and shapes(9701) == ["swing", "walk"] * 4)
    pick = [S.nearest(np.array([5.0]), np.full(12, 5.0), np.ones(12, bool), np.random.default_rng(k))[0] for k in range(300)]
    ok("ties of the nearest rows at random", np.bincount(np.ravel(pick), minlength=12).min() > 60)


def shapes(seed: int) -> list:
    keep, seen = S.drift, []
    try:
        S.drift = lambda shape, g: seen.append(shape) or keep(shape, g)
        S.mix(seed)
    finally:
        S.drift = keep
    return seen


def t_streams():
    us = S.units(True)
    new = [u for u in us if u.arm in S.NEW]
    ok("the study: 24 R4, 24 SWING, 12 MIX, 6 P20, three particle seeds each on PAPER and MODE0", [sum(u.arm == k for u in us) for k in S.KINDS] == [24, 24, 12, 6, 3, 3])
    ids = [v for u in new for v in {u.seed, u.split, u.particle}]
    ok("one number per redraw, none twice, none reserved, used before or outside 4500-4599", len(ids) == len({*ids}) == 66 and all(4500 <= v < 4600 for v in ids))
    plan, seen = V.launch({}, True), {}
    for u, m, es in V.jobs("rivals", plan).values():
        seen.setdefault((m, u.arm), []).extend((u.seed, e) for e in es)
    ok("every method runs once under every emulator on the first twelve SWING redraws and on MODE0", all({*seen[k, "SWING"]} == {(s, e) for s in range(4530, 4542) for e in A.EMULATORS} and len(seen[k, "SWING"]) == 72 and len(seen[k, "MODE0"]) == 6 for k in V.GROUP)
       and {k for _, k in seen} == {"SWING", "MODE0"})
    late = [(u.arm, u.seed, es[0]) for u, _, es in V.jobs("winner", plan).values()]
    ok("... the winner on the other twelve, the frozen one on all 24 R4", len(late) == 216 and {*late} == {("SWING", s, e) for s in range(4542, 4554) for e in A.EMULATORS} | {("R4", s, e) for s in range(4500, 4524) for e in A.EMULATORS})
    ok("a new redraw is refused outside the study", all(refused(lambda: S.make(S.Unit(k, s, s, s), False), "study alone") for k, s in (("R4", 4500), ("SWING", 4530), ("MIX", 4580), ("P20", 4594))) and refused(lambda: S.make(S.Unit("R4", 1080, 400, 4530), False), "study alone"))
    ok("... and to the study itself while the checks run", all(refused(lambda: S.make(u, True), "while the checks run") for u in new))
    asks = (lambda: S0.make(S.Unit("R4", 4500, 4500, 4500), True), lambda: C.rebuilt("P20", 4599, 4599), lambda: S.swing(4530, True), lambda: S.mix(4591, True))
    ok("... and the builders below refuse it to a check", all(refused(f, "by a check") for f in asks) and len(ASKED) == 4)
    ASKED.clear()
    keep, reached = (S.period, S.theta_of), []
    S.period = S.theta_of = lambda *a: reached.append(a) or S.fail("a builder went on")  # below the builders, so that nothing is built where the guard is broken
    try:
        own = lambda k, s, real: (lambda: S.own(S.Unit(k, s, s, s), real))
        ok("own, swing and mix refuse it by themselves", all(refused(f, "study alone") for f in (own("SWING", 4530, False), own("MIX", 4580, False), lambda: BUILDERS[0](4553), lambda: BUILDERS[1](4591))) and not reached and not ASKED)
        ok("... to the study too while the checks run", all(refused(f, "while the checks run") for f in (own("SWING", 4530, True), own("MIX", 4580, True), lambda: BUILDERS[0](4553, True), lambda: BUILDERS[1](4591, True))) and not reached and not ASKED)
        ok("... the gaps of the block and a number given as text as well", all(refused(f, "study alone") for f in (lambda: BUILDERS[0](4524), lambda: BUILDERS[1](4570), lambda: S.guard(False, "4530"))))
        ok("... and go on for others", refused(lambda: BUILDERS[0](9700), "a builder went on") and refused(lambda: BUILDERS[1](9700), "a builder went on"))
    finally:
        S.period, S.theta_of = keep
        ASKED.clear()
    ok("no other stream than those of the launch", refused(lambda: S.make(S.Unit("R4", 1080, 400, 400), True), "not a stream of the study") and refused(lambda: S.make(S.Unit("SWING", 9800, 9800, 9800), False), "not a stream of development"))
    dev = [S.make(u, False) for u in S.units(False, 1)]
    ok("development: the plant's responses on the old redraws and PAPER alone", {st.unit.arm: st.real for st in dev} == dict(R4=True, P20=True, PAPER=True, SWING=False, MIX=False, MODE0=False) and len({C.digest(st) for st in dev}) == 6)


# ------------------------------------------------------------------------------------------------------------ readings
def g_(low, high):
    return dict(mean=(low + high) / 2, low=low, high=high)


def t_readings():
    w = lambda low, high: X.tolerance(g_(low, high), .05)
    ok("K, F, N in words, at every limit", [w(*v) for v in ((-.2, -.1), (-.01, .0499), (.01, .0499), (.01, .05), (.04, .06), (.05, .06), (.0501, .06), (.2, .4), (math.nan, math.nan))]
       == ["NO LOSS WITHIN THE TOLERANCE"] * 3 + ["INCONCLUSIVE"] * 3 + ["LOSS ABOVE THE TOLERANCE"] * 2 + ["no reading"])
    v = lambda low, high, side: X.verdict(g_(low, high), side)
    ok("G, P, H in words, at every limit", [v(*q) for q in ((.04, .06001, 4), (.04, .06001, None), (.04, .06001, 3), (.04, .0599, 5), (.0, .2, 5), (-.1, .2, 5), (-.2, .0, 0), (-.2, -.0001, 0), (math.nan, math.nan, 5))]
       == ["CLEARLY BETTER", "CLEARLY BETTER", "BETTER", "BETTER", "UNDECIDED", "UNDECIDED", "UNDECIDED", "WORSE", "no reading"])
    arms = lambda n=6, **k: {f"S_{i}": {a.replace("_", " ").replace("learn m0", "learn m=0"): {q: x + i * (j + 1) / 5000 for q in X.KEYS} for j, (a, x) in enumerate(k.items())} for i in range(n)}
    t = arms(learn=.40, memory=.50, learn_grid=.40, memory_grid=.50)
    k = X.loss({"A": t}, "memory", .02)
    ok("a loss is learn minus the other", abs(k["gain"]["mean"] - (-.1 - .0005)) < 1e-9 and k["word"] == "NO LOSS WITHIN THE TOLERANCE" and k["against"] == "memory")
    b = X.better({"A": t}, "memory")
    ok("a gain is the other minus learn", abs(b["gain"]["mean"] - .1005) < 1e-9 and b["word"] == "CLEARLY BETTER" and (abs(b["theirs"] - .501) < 1e-3))
    off = lambda **d: X.agreement(arms(1, **{**dict(learn=.40, memory=.50, learn_grid=.40, memory_grid=.50), **d}), "learn", "memory")
    ok("R: 0.02 min for each arm, both signs", off(learn=.419)["agree"] and not off(learn=.421)["agree"] and not off(learn=.379)["agree"] and not off(memory=.521)["agree"] and not off(memory=.479)["agree"])
    ok("... and for their difference: opposite errors of 0.015 fail", not off(learn=.415, memory=.485)["agree"] and off(learn=.415, memory=.515)["agree"] and abs(off(learn=.415, memory=.485)["difference"]["learn minus memory"] - .03) < 1e-9)
    bad = arms(learn=.40, memory=.50, learn_grid=.40, memory_grid=.53)
    ok("a failed R withholds the word, the numbers stay", X.loss({"A": bad}, "memory", .02)["word"] == X.better({"A": bad}, "memory")["word"] == X.WITHHELD and X.better({"A": bad}, "memory")["gain"]["mean"] > .09)
    riv = arms(learn=.40, C=.50, learn_grid=.40)
    ok("... for a rival, which has no grid, learn alone is looked at", [*X.better({"A": riv}, "C")["r"]["difference"]] == ["learn"] and X.better({"A": riv}, "C")["word"] == "CLEARLY BETTER" and X.better({"A": arms(learn=.40, C=.50, learn_grid=.43)}, "C")["word"] == X.WITHHELD)
    five = {f"E {i}": arms(learn=.40, C=.55 if i < 3 else .39, learn_grid=.40) for i in range(5)}
    b = X.better(five, "C")
    ok("under E: the mean of the ensembles, three of five on our side are not clear", b["side"] == 3 and b["word"] == "BETTER" and abs(b["gain"]["mean"] - (.6 * .15 - .4 * .01 + .0005)) < 1e-9)
    ok("... on some streams alone", X.better(five, "C", ["S_1", "S_3"])["gain"]["n"] == 2)
    K, G = "NO LOSS WITHIN THE TOLERANCE", "BETTER"
    say = lambda k, f, g: X.answer(dict(K=k, F=f, G=g))
    ok("YES only if K and F show no loss and G is better, clearly or not", say(K, K, G)["answer"] == say(K, K, "CLEARLY BETTER")["answer"] == "YES" and all(say(*v)["answer"] == "NO" for v in (("INCONCLUSIVE", K, G), (K, "INCONCLUSIVE", G),
       ("LOSS ABOVE THE TOLERANCE", K, G), (K, "LOSS ABOVE THE TOLERANCE", G), (K, K, "UNDECIDED"), (K, K, "WORSE"))) and say(K, "INCONCLUSIVE", "WORSE")["failed"] == ["F", "G"])
    ok("a withheld word gives no answer, unless another reading fails", say(K, X.WITHHELD, G) == dict(answer="NO ANSWER", failed=[], silent=["F"]) and say("INCOMPLETE", K, G)["answer"] == "NO ANSWER" and say(X.WITHHELD, K, "WORSE")["answer"] == "NO")


# ------------------------------------------------------------------------------------------------------------ choice and report on made-up records
def invented(out: Path, plan: dict, off: dict, drop=()) -> dict:
    """Records of a whole launch with made-up estimates, truth + a constant: off {arm or "method cell": its error, or a function of (kind, stream's number, emulator)}; the choice by the job.
    No stream is built: a new redraw gets a made-up digest, PAPER and MODE0 the older records'."""
    m = dict(plan=plan, key="k", commit="c" * 40, development=False, digests=V.old_digests(), beside={})
    seg = [dict(tau=4 * i, len=4, revisit=i > 2) for i in range(6)]
    say = lambda name, r: V.write_json(out / f"{name}.json", dict(r, name=name, manifest="k", version=V.VERSION))

    def about(u):
        if u.arm in S.KNOWN:
            old = V.B.old_ours(u)
            return {k: old[k] for k in ("digest", "segments", "truth")} | dict(path=None)
        path = dict(period=300.0 + u.seed if u.arm == "SWING" else None, step=1.0, largest=2.0, within=.3) if u.arm in S.OWN else None
        return dict(digest=f"d{u.seed}", segments=[] if u.arm == "SWING" else seg, truth=[10.0] * 24, path=path)

    def theta(arm, u, e, a):
        v = off.get(arm, 1.0)
        v = v(u.arm, int(u.split or 0), e) if callable(v) else v
        return [x + v for x in a["truth"]]
    for name, (u, _, (e,)) in V.jobs("ours", plan).items():
        if name not in drop:
            a, n = about(u), 0 if u.arm in ("SWING", "MODE0") else 3
            q = dict(changes=[[1, 0, 1]] * n, stored=[[1, 0, 1]] * n, clouds=[5.0] * n, hazard=[.05], law=[.5, .5], scale=[.5, .5])
            other = dict(q, changes=[[1, 0, 1]] * n if u.arm != "SWING" or e != "A" else [[9, 0, 8]])
            say(name, dict(a, unit=list(u), real=True, emulator=e, laws={k: theta(k, u, e, a) for k in T.OURS}, filters=dict(learn=dict(particles=q, grid=other)), same_as_before=0, seconds={}))
    run = lambda u, method, c, e, a: dict(method=method, cell=c, emulator=e, theta=theta(f"{method} {c}", u, e, a), restarts=[], seconds=1.0)
    for name, (u, method, es) in V.jobs("rivals", plan).items():
        a = about(u)
        if name not in drop:
            say(name, dict(a, unit=list(u), method=method, runs=[run(u, method, c, e, a) for e in es for c in A.cells(method)]))
    say("selection", V.selection_job(out, m, (), True))
    for name, (u, _, (e,)) in V.jobs("winner", plan).items():
        a, (method, c) = about(u), (A.FROZEN if u.arm == "R4" else V.read_json(out / "selection.json")["groups"]["A" if e == "A" else "E"]["winner"]).split(" ", 1)
        say(name, dict(a, unit=list(u), runs=[run(u, method, c, e, a)], **({} if u.arm == "R4" else dict(selection=V.sha256(out / "selection.json")))))
    return m


def t_report():
    """The choice and the report in the full shape of the study, on made-up records."""
    plan, wave = V.launch({}, True), lambda x, by=.005: lambda kind, k, e: (x[kind] if isinstance(x, dict) else x) + by * (k % 3 - 1)
    both = lambda name, x: {name: wave(x), f"{name} grid": wave(x)}
    by = lambda r4, swing, rest=.45: {"R4": r4, "SWING": swing, **{k: rest for k in ("MIX", "P20", "PAPER", "MODE0")}}
    base = {"learn": .40, "learn grid": .40, **both("memory", by(.395, .60)), **both("learn m=0", by(.44, .41)), **both("free-q", by(.46, .39)), "B-E prior": wave(.50), A.FROZEN: wave(.62)}

    def made(drop=(), **off):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            m = invented(out, plan, {**base, **{k.replace("__", "=").replace("_", " ").replace("B E", "B-E"): v for k, v in off.items()}}, drop)
            r = T.make(out, m, {})
            return r["markdown"], json.loads(json.dumps(r, allow_nan=False)), V.read_json(out / "selection.json")

    text, j, sel = made()
    get = lambda cell, k: j["readings"][cell][k]
    ok("the study's report answers YES under E, with P and H beside it", j["answer"]["answer"] == "YES" and "**YES: one filter" in text and "last 12 redraws of SWING, E): CLEARLY BETTER" in text and "(H, R4, E): BETTER, gain" in text)
    ok("... K and H on 24 R4, F and G on 24 SWING, N on 6 P20", [get(c, k)["gain"]["n"] for c, k in (("R4 E", "K"), ("R4 E", "H"), ("SWING E", "F"), ("SWING E", "G"), ("P20 E", "N"))] == [24, 24, 24, 24, 6]
       and [get(c, k)["against"] for c, k in (("R4 E", "K"), ("SWING E", "F"), ("P20 E", "N"))] == ["memory", "free-q", "memory"] and [get(c, k)["limit"] for c, k in (("R4 E", "K"), ("SWING E", "F"), ("P20 E", "N"))] == [.02, .05, .05]
       and (get("SWING E", "G")["other"], get("R4 E", "H")["other"]) == ("memory", "learn m=0"))
    ok("... P on SWING: the rival chosen on the first 12, read on the last 12, all 24 descriptive", get("SWING E", "P")["other"] == sel["groups"]["E"]["winner"] == "B-E prior" and (get("SWING E", "P")["gain"]["n"], get("SWING E", "P all")["gain"]["n"]) == (12, 24)
       and "| P, E, SWING, the last 12 | CLEARLY BETTER | MAIN" in text and "| P, E, SWING, all 24 | descriptive: CLEARLY BETTER |" in text)
    ok("... P on R4: v5.28's frozen rival on all 24", get("R4 A", "P")["other"] == A.FROZEN and get("R4 A", "P")["gain"]["n"] == 24 and "nothing chosen here" in text)
    ok("... beside H: returns, first visits and MIX, without a word", all(f"| {w} | no word |" in text for w in ("beside H, E: first two batches of returns", "beside H, E: first two batches of first visits", "beside H, E: MIX, learn m=0 minus learn")))
    ok("... clouds under drift, and that a win without them is no evidence for borrowing", "SWING, E: 120 of 120 runs" in text and "MODE0, A: 3 of 3 runs" in text and "A win under drift without stored clouds is no evidence for borrowing" in text)
    ok("... the grid's changes beside the particles'", "| changes recorded, particles | changes recorded, grid | runs in which these differ |" in text and "| SWING | A | 0.0 | 0.0 | 1.0 | 24 of 24 |" in text and "| SWING | E | 0.0 | 0.0 | 0.0 | 0 of 120 |" in text and "knife-edge" in text)
    ok("... MIX's `late` says what it mixes", "the 96 drifting batches and the 80 later batches" in text)
    ok("... SWING's streams by their period, with steps and the SD inside a batch", "| stream | period, rows | mean step | largest step | SD of theta in a batch |" in text and "| SWING_s4530_k4530 | 4830 | 1.00 | 2.00 | 0.30 |" in text)
    ok("... MODE0 and PAPER enter no reading; all 14 configurations stand in MODE0's table", not {"K", "F", "G", "P", "H", "N"} & {*j["readings"]["MODE0 E"], *j["readings"]["PAPER E"]} and sum(a[:3] in ("B-E", "C-E", "RRA") for a in j["tables"]["MODE0 A"]["MODE0_p0"]) == 14
       and "MODE0, E: seen before, enters no reading, all 3 runs" in text)
    ok("... what the specification wants said", all(v in " ".join(text.split()) for v in ("not about new plant data, and it is no confirmation", "plug-in counts, not by an exact Bayesian model", "no loss within one does not say \"better\"", "under A alone, however clear, is no evidence for E",
       "nothing is said there about the paper", "outside the design it was published for")))
    ok("... every reading's R", text.count("| R for ") == 2 * 8 and "| R for P, the last 12, SWING, E |" in text and "| R for P, all 24, SWING, E |" in text and "AGREE" in text and "DIFFER" not in text and "learn minus free-q" in text)
    text, j, _ = made(learn=lambda kind, k, e: .45 if kind == "R4" else .40, learn_grid=lambda kind, k, e: .45 if kind == "R4" else .40)
    ok("a loss on R4: NO, with the reading that failed; P on SWING still beside it", j["answer"] == dict(answer="NO", failed=["K"], silent=[]) and "**NO: K is LOSS ABOVE THE TOLERANCE.**" in text and "of SWING, E): CLEARLY BETTER" in text)
    text, j, _ = made(learn=lambda kind, k, e: .45 if kind == "R4" and e != "A" else .40, learn_grid=lambda kind, k, e: .45 if kind == "R4" and e != "A" else .40)
    ok("the answer is E's, whatever A says", j["answer"]["answer"] == "NO" and j["readings"]["R4 A"]["K"]["word"] == "NO LOSS WITHIN THE TOLERANCE")
    text, j, _ = made(**{"free-q grid": lambda kind, k, e: .36 + .005 * (k % 3 - 1) if kind == "SWING" else .46})
    ok("free-q's particles off the grid: F is withheld and there is no answer; G, which does not need them, keeps its word", j["readings"]["SWING E"]["F"]["word"] == X.WITHHELD and j["readings"]["SWING E"]["G"]["word"] == "CLEARLY BETTER"
       and j["answer"] == dict(answer="NO ANSWER", failed=[], silent=["F"]) and "**NO ANSWER: F is WITHHELD" in text and "| F, E (SWING) | WITHHELD" in text and "DIFFER" in text)
    text, j, _ = made(learn_grid=.43)
    ok("learn's off the grid: every word is withheld", all(j["readings"][c][k]["word"] == X.WITHHELD for c, k in (("R4 E", "K"), ("R4 E", "P"), ("R4 E", "H"), ("SWING E", "F"), ("SWING E", "G"), ("SWING E", "P"), ("SWING A", "P all"), ("P20 E", "N")))
       and "BETTER |" not in text.split("## Readings")[1].split("| R for")[0] and "drift (P, last 12 redraws of SWING, E): WITHHELD" in text)
    late = lambda kind, k, e: (.52 if k < 4542 else .40) + .005 * (k % 3 - 1)
    text, j, _ = made(B_E_prior=late)
    ok("a lead that the last 12 do not show: the answer's sentence has both", j["readings"]["SWING E"]["P"]["word"] == "UNDECIDED" and j["readings"]["SWING E"]["P all"]["word"] == "CLEARLY BETTER" and "of SWING, E): UNDECIDED" in text and "on all 24, the choice among them: CLEARLY BETTER" in text)
    lost = ("ours_MODE0_p1_E52140", "rivals_RRA_MODE0_p0_A")
    text, j, _ = made(drop=lost)
    ok("jobs on MODE0 that failed are named and take nothing else away", {*j["missing"]} == {*lost} and "INCOMPLETE: 2 jobs" in text and j["incomplete"] == ["MODE0 E"] and "| MODE0, E | INCOMPLETE |" in text and "MODE0, A: seen before, enters no reading, the 1 on which more configurations ran (not all" in text and j["answer"]["answer"] == "YES")


def t_choice():
    """The choice is made once, from the records; what does not fit stops the report."""
    plan = V.launch({}, True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        m = invented(out, plan, {"C-E prior matched": .5, "RRA prior": .6, "B-E prior": lambda kind, k, e: .7 if e == "A" else .4 if kind == "SWING" else 0.0})
        f, one, late, r4 = (out / f"{v}.json" for v in ("selection", "rivals_RRA_SWING_s4533_k4533_A", "winner_SWING_s4545_k4545_A", "winner_R4_s4503_k4503_A"))
        keep, V.read_manifest = V.read_manifest, lambda out, real: m
        try:
            ok("neither the choice nor what it rests on is made again", refused(lambda: V.run("selection", out, True), "has been made") and refused(lambda: V.run(one.stem, out, True), "has been made"))
            f.rename(out / "away")
            ok("... nor while a winner job on SWING is there", refused(lambda: V.run("selection", out, True), "72 winner jobs are there"))
            (out / "away").rename(f)
        finally:
            V.read_manifest = keep
        T.make(out, m, {})
        keep, ran = V.rivals_job, []
        V.rivals_job = lambda out, m, job, real, only: ran.append((job[0].arm, job[2][0], f"{job[1]} {only}")) or {}
        try:
            made = [V.winner_job(out, m, v, True) for v in V.jobs("winner", plan).values()]
        finally:
            V.rivals_job = keep
        ok("a winner job on SWING runs the winner of its own emulator group, on R4 v5.28's frozen rival", {*ran} == {("SWING", e, "C-E prior matched" if e == "A" else "B-E prior") for e in A.EMULATORS} | {("R4", e, A.FROZEN) for e in A.EMULATORS}
           and {v.get("selection") for v in made} == {V.sha256(f), None})

        def broken(path, change, *words, job=False):
            old, keep, ran = path.read_bytes(), V.rivals_job, []
            r = json.loads(old)
            change(r)
            V.write_json(path, r)
            V.rivals_job = lambda *a: ran.append(a) or {}
            try:
                return refused(lambda: V.winner_job(out, m, V.jobs("winner", plan)[late.stem], True) if job else T.make(out, m, {}), *words) and not ran
            except (KeyError, ValueError):               # it went on with the wrong record
                return False
            finally:
                V.rivals_job = keep
                path.write_bytes(old)
        ok("a winner job does not start with a damaged choice: another winner, score or digest", broken(f, lambda r: r["groups"]["A"].update(winner="C-E prior"), "not the choice", job=True)
           and broken(f, lambda r: r["groups"]["E"]["means"].update({"RRA prior": .1}), "not the choice", job=True) and broken(f, lambda r: r["records"].update({one.stem: "0"}), "not the choice", job=True))
        keep, V.chosen = V.chosen, lambda out, m: {}      # as if the records gave it
        try:
            ok("... nor with a configuration that is none of the 14", broken(f, lambda r: r["groups"]["A"].update(winner="C-E matched"), "C-E matched is not one of", job=True))
        finally:
            V.chosen = keep
        ok("the report sees another winner in the file and a rival's record that changed after the choice", broken(f, lambda r: r["groups"]["A"].update(winner="RRA prior"), "not the choice") and broken(one, lambda r: r.update(more=1), "not the choice"))
        ok("... a winner job with another configuration, or made with another choice", broken(late, lambda r: r["runs"][0].update(cell="prior"), "not the runs") and broken(late, lambda r: r.update(selection="0"), "not the runs")
           and broken(r4, lambda r: r["runs"][0].update(cell="prior"), "not the runs"))
        old, twin = V.old_digests(), out / "ours_MIX_s4581_k4581_A.json"
        ok("two redraws that are one stream are seen", broken(twin, lambda r: r.update(digest="d4582")))
        for q in out.glob("ours_MIX_s4581_*.json"):
            V.write_json(q, dict(V.read_json(q), digest="d4582"))
        ok("... under every emulator too", refused(lambda: V.distinct(out, m), "the same stream"))
        for q in out.glob("ours_MIX_s4581_*.json"):
            V.write_json(q, dict(V.read_json(q), digest=old[0]))
        s28 = V.read_json(V.ROOT / V.V528 / "ours_R4_s4100_k4100_A.json")["digest"]
        ok("a new redraw that is a stream of v5.22 or v5.28 is seen", len(old) >= 36 and s28 in old and refused(lambda: V.distinct(out, m), "a stream of v5.22 or v5.28"))


# ------------------------------------------------------------------------------------------------------------ specification, runner, launcher
def t_spec():
    ok("the constants of the code are the specification's", not refused(V.precheck))
    ok("the specification has at most 160 lines", len((V.ROOT / V.SPEC).read_text(encoding="utf-8").splitlines()) <= 160)
    n = {p: len(V.jobs(p, V.launch({}, True))) for p in V.PARTS}
    launcher = (V.ROOT / V.LAUNCHER).read_text(encoding="utf-8")
    ok("the launcher takes the checks' mark out of the study's environment, before anything runs", 0 < launcher.find("\n[ -z \"$KIND\" ] || unset V530_CHECKS") < launcher.find("$PY run") and S.CHECKS == "V530_CHECKS")
    ok("the jobs the launcher announces", all(f"#   {p:<9} {n[p]:>4}   " in launcher for p in V.PARTS))


def t_unused():
    """The search for earlier uses of the study's numbers."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        def put(name, text="{}"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text)
        put("a/table.md", "n 4521, pages 4528-4537")
        put("a/count.json", '{"rows": 4521, "theta": 0.4531}')
        put("a/code.py", "x = linspace(0, 1, 4501)  # 45301 rows")
        put("figs/recall/s30/ours_R4_s4500_k4500_A.json", '{"unit": ["R4", 4500, 4500, 4500]}')
        put("docs/notes/v530_spec.md", "redraws 4500-4523")
        ok("counts, pages, other numbers and this study's own files are no use", U.used(root) == dict(used=[], named=[], files=3))
        put("docs/notes/other.md", "v5.30 takes redraws 4500-4523")
        ok("a note is named and forbids nothing", U.used(root)["named"] == ["docs/notes/other.md: redraws 4500"] and not U.used(root)["used"])
        cases = {"figs/recall/s29/ours_R4_s4501_k4501_A.txt": "", "figs/recall/s29/x.json": '{"unit": ["R4", 4502, 4502, 4502]}', "figs/recall/s29/y.json": '{"seed": 4503}', "s/manifest.json": " " * 9000 + '"units": [["P20", 4599, 1, 1]]',
                 "b/run.py": "for seed in range(4530, 4554): pass", "b/x.jobs": "rivals_C-E_R4_s4504_k4504_A", "b/z.sh": "go --seeds 4580 4581"}
        for f, said in cases.items():
            put(f, said)
        got = [v.split(":")[0] for v in U.used(root)["used"]]
        ok("names, records, manifests, code and job lists are seen, in v5.29's folder too", sorted(got) == sorted(cases))
        keep, U.used, basis = U.used, lambda *a: dict(used=["x.json: seed 4500"], named=[], files=1), V.basis
        V.basis = lambda given, real: dict(plan=V.launch({}, True), key="k")
        try:
            ok("the first launch of the study does not start then, and writes no manifest", refused(lambda: V.make_manifest(root / "new", {}, True), "have been used") and not (root / "new/manifest.json").exists())
            U.used = lambda *a: dict(used=[], named=[], files=7)
            (root / "new").mkdir()
            ok("... otherwise the manifest holds the search", V.make_manifest(root / "new", {}, True)["search"]["files"] == 7)
        finally:
            U.used, V.basis = keep, basis


def t_runner():
    ok("the study takes no settings", refused(lambda: V.launch(dict(streams="1"), True), "the study has"))
    ok("development does not write into a study's folder", all(refused(lambda: V.check_launch(V.ROOT / f"figs/recall/{d}/x", False), "may not write") for d in ("s30", "s28", "s29", "s22")))
    ok("the study writes nowhere else", refused(lambda: V.check_launch("/tmp", True), "writes to"))
    keep = V.R.uncommitted
    try:
        for p in ("tools/recall_learn", "tools/recall_static", V.LAUNCHER, V.SPEC):
            V.R.uncommitted = lambda root, paths: [f" M {q}" for q in paths if q == p]
            ok(f"the study needs {p} committed", refused(lambda: V.check_launch(V.ROOT / V.DIR, True), "committed", p))
    finally:
        V.R.uncommitted = keep
    b = V.basis(dict(streams="1"), False)
    ok("in the key: this package's code, v5.28's, v5.24's, v5.22's, calib, the networks, the older records; not the readings", {*(f"tools/recall_learn/{f}.py" for f in ("__init__", "filters", "streams", "arms", "unused", "run_v530")), "tools/recall_static/filters.py",
       "tools/recall_static/choice.py", "tools/recall_static/arms.py", *V.B.USED, "tools/recall_compare/methods.py", "calib/**/*.py"} <= {*b["code"]} and len(b["source"]["networks"]) == 25 and not {*V.SUMMARY} & {*b["code"]}
       and {V.V528, V.B.V522, f"{V.V528}/selection.json"} <= {*b["data"]} and {*V.SUMMARY, *V.B.SUMMARY, V.SPEC, V.LAUNCHER} == {*V.beside()})
    ok("... and a change of code is seen", V.changed(b, dict(b, code=dict(b["code"], **{V.RUNS[1]: "0"}))) == [f"code {V.RUNS[1]}"])


def t_launch():
    """A small development launch by the launcher with a MODE0 job that fails; then again, resumed after the choice of the rival."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
    f = V.ROOT / V.LAUNCHER
    go = lambda **e: subprocess.run(["bash", str(f)], env={**env, **e}, capture_output=True, text=True)
    alone = lambda out, name: subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_learn.run_v530", "run", name, "--out", str(out)], cwd=V.ROOT, env=env, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x"
        ok("a development launch needs both settings", "together" in go(BRPC_V530_DEV="--streams 1").stderr)
        given = dict(BRPC_V530_DEV="--streams 2 --full 1 --kinds R4,SWING,MODE0 --methods C-E --emulators A", BRPC_V530_OUT=str(out), BRPC_V530_WORKERS="1")
        (out / "ours_MODE0_p1_A.json").mkdir(parents=True)                            # no file can be put there: this job fails at its end
        r = go(**given)
        log = (out / "s30_v530_run.log").read_text() if (out / "s30_v530_run.log").is_file() else r.stderr
        ok("a MODE0 job that fails is named, the others go on, the exit code is 1", r.returncode == 1 and log.count("MISSING") == 1 and "MISSING ours_MODE0_p1_A" in log and log.count(" rc=0 ") == 5 + 2 + 1 + 3 + 1 and "ALLDONE" in log)
        ok("... in the order of the parts", log.index("DONE ours_R4") < log.index("DONE rivals_") < log.index("DONE selection") < log.index("DONE winner_") < log.index("DONE report"))
        ok("... the report names it", "INCOMPLETE" in (out / "report.md").read_text() and json.loads((out / "report.json").read_text())["missing"] == ["ours_MODE0_p1_A"])
        stamps = lambda: {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        before, late = stamps(), "winner_SWING_s9701_k9701_A.json"
        (out / "ours_MODE0_p1_A.json").rmdir()
        (out / late).unlink()                             # as if stopped after the choice; the report that lacks the MODE0 job stays there
        r = go(**given)
        now = stamps()
        ok("the same command again: what is missing is run, the choice and all else stay", r.returncode == 0 and {k for k in now if now[k] != before.get(k)} == {"ours_MODE0_p1_A.json", late, "report.json"})
        rep, j = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
        ok("the report: development, the readings under A, no answer without E", "DEVELOPMENT" in rep and all(f"| {v}" in rep for v in ("K, A (R4)", "F, A (SWING)", "G, A (SWING)", "P, A, SWING, the last 1", "P, A, R4", "H, A (R4)")) and "## Answer" not in rep and "INCOMPLETE" not in rep)
        t = j["tables"]["SWING A"]
        ok("... the rival is the lowest on the first stream, and alone on the second", j["selection"] == {"A": min((v["rmse"], a) for a, v in t["SWING_s9700_k9700"].items() if a.startswith("C-E"))[1]} and [a for a in t["SWING_s9701_k9701"] if a.startswith("C-E")] == [j["selection"]["A"]])
        row = j["tables"]["R4 A"]["R4_s1080_k400"]
        ok("... the scores are those of the records; the frozen rival alone on R4", abs(row["C-E warm-up 1, adaptive noise"]["rmse"] - old_rival()) < 5e-4 and [a for a in row if a.startswith("C-E")] == [A.FROZEN] and j["same_as_before"] == 2 * 2 * 288)
        words = "".join(p.read_text() for p in out.glob("*.txt")) + (out / "s30_v530_run.log").read_text()
        ok("no result in the log or in the jobs' words", not any(w in words for w in ("RMSE", "rmse", "BETTER", "UNDECIDED", "gain", "prior", "warm-up", "LOSS")))
        r = go(**given)
        ok("once more: nothing is run twice", r.returncode == 0 and now == stamps())
        r = go(**dict(given, BRPC_V530_DEV="--streams 2 --kinds R4 --methods C-E --emulators A"))
        ok("other settings in the same folder are refused", r.returncode == 1 and "manifest of other runs" in r.stderr)
        (out / "ours_R4_s1080_k400_A.json").rename(out / "away")
        r = alone(out, "report")
        ok("without a job that a reading needs nothing goes on", r.returncode != 0 and "are not there yet" in r.stderr)
        (out / "away").rename(out / "ours_R4_s1080_k400_A.json")
        m = json.loads((out / "manifest.json").read_text())
        m["code"][V.RUNS[1]] = "0"
        (out / "manifest.json").write_text(json.dumps(m))
        r = alone(out, "report")
        ok("a job refuses to go on with other code", r.returncode != 0 and "changed since the launch" in r.stderr)


def old_rival() -> float:
    """RMSE of the frozen rival under A on the old redraw 1080, by a run of its own."""
    u = S.Unit("R4", 1080, 400, 400)
    st, o = S.make(u, False), V.B.old_ours(u)
    (r,) = V.A.A8.rivals(st, "C-E", ["A"], {"A": o["s2"]["A"]}, {}, None, A.FROZEN.split(" ", 1)[1])
    return X.score(r["theta"], o["truth"], o["segments"])["rmse"]


TESTS = (t_same, t_grid, t_counts, t_weights, t_moves, t_filter, t_look, t_memory, t_arms, t_rows, t_old, t_swing, t_mix, t_streams, t_readings, t_report, t_choice, t_spec, t_unused, t_runner, t_launch)


def main(argv=None) -> int:
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    ok("no check asked a builder for a redraw of the study", not ASKED and not T8.ASKED)
    print(f"{'the named' if asked else 'all'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
