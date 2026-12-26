"""Checks of v5.31 (docs/notes/v531_spec.md).  Run from the repository root:

    python -m tools.recall_several.test_v531 [t_moves ...]

On development streams, made-up records and likelihoods alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and the generators below it (numpy's, for a key
that holds a seed of the block) and v5.27's builder are replaced here by ones that refuse, so that it holds with streams.py broken too; at the end nobody may have asked them.  No method runs on
cell I here.  faults_v531.py puts faults into a copy of the package and expects these checks to fail."""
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
from scipy.stats import t as student

from tools.recall_shared import paper as P27
from tools.recall_shared import streams as S27

from . import arms as A
from . import filters as F
from . import forecast as C
from . import grid as G
from . import readings as X
from . import report as T
from . import rivals as R
from . import run_v531 as V
from . import streams as S
from . import unused as U

STUDY, ASKED = range(31100, 31600), []                   # written out: not what streams.py says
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


same = lambda a, b: np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True)


def stream(cell: str, batches: int = 0, seed: int = 31000):
    return S.cut(S.make(S.Unit(cell[0], int(cell[1]), seed)), batches)


def later(st, t: int):
    """The stream with other responses from batch t on, and the noise scales that belong to them."""
    Y = st.Y.copy()
    Y[t:] += 1.5 * TRUE_RNG(5).standard_normal(Y[t:].shape)
    return replace(st, Y=Y, s2=S.noise(st.fam, st.X, Y))


# ------------------------------------------------------------------------------------------------------------ the filter
def t_moves():
    """The guided move against the integral on a grid and against the blind move, d = 1 and 2, small and large q."""
    for d in (1, 2):
        st, t = stream(f"D{d}"), 40
        g, n = TRUE_RNG(1), 64
        x = np.clip(st.theta[t] + 0.25 * g.standard_normal((n, d)), 0.0, F.BOX)
        x[:4] = [[0.01] * d, [2.99] * d, [1.0] * d, [2.0] * d]                          # at the walls too
        line = np.linspace(0.0, F.BOX, 3001 if d == 1 else 601)
        c = np.full(len(line), line[1])
        c[[0, -1]] /= 2.0
        L = np.exp(G.log_likelihood(st, t, line) - G.log_likelihood(st, t, line).max())
        top = G.log_likelihood(st, t, line).max()
        for q in (F.BOX / 64, F.BOX / 8):
            K = [np.exp(-0.5 * ((line[None] - x[:, [k]]) / q) ** 2) * c for k in range(d)]
            K = [k / k.sum(1, keepdims=True) for k in K]
            law = (K[0] * L).mean(0) if d == 1 else np.einsum("ni,nj->ij", *K) / n * L
            want = np.array([law.sum(), (law @ line) if d == 1 else law.sum(1) @ line, (law @ line ** 2) if d == 1 else law.sum(0) @ line])
            got, most = dict(guided=[], blind=[]), 0.0
            for _ in range(1500):
                th, lw, _ = F.guided_move(st, t, x, q, g)
                y = F.walk(x, q, g)
                most = max(most, float(np.exp(lw).max()))
                for k, u, w in (("guided", th, np.exp(lw)), ("blind", y, np.ones(n))):
                    r = st.Y[t][None] - st.fam.ysim(st.X[t], u)
                    e = w * np.exp(-0.5 * (r * r).sum(1) / st.s2[t] - top) / n
                    got[k].append([e.sum(), e @ u[:, 0], e @ (u[:, 0] ** 2 if d == 1 else u[:, 1])])
            z = {}
            for k, v in got.items():
                v = np.array(v)
                z[k] = np.abs(v.mean(0) - want) / (v.std(0) / math.sqrt(len(v)))
                close = np.abs(v.mean(0) / want - 1.0).max()
                ok(f"d = {d}, q = {q:.3f}, {k}: mass and two moments are the integral's ({close:.4f}, z {z[k].max():.1f})", z[k].max() < 4.5 and (close < 0.02 or k == "blind"))
            spread = {k: np.std(np.array(v)[:, 0]) for k, v in got.items()}
            ok(f"... guided weights are at most 1 / e^2 = 25 ({most:.6f}); for d = 2 and the large q they spread less than blind ones, {spread['guided'] / spread['blind']:.2f}", most <= 25.0 + 1e-9 and (d == 1 or q < 0.1 or spread["guided"] < 0.7 * spread["blind"]))


def t_walls():
    """The same with ancestors at the walls and a likelihood that is nearly flat, where the cut at the box counts; a cloud's density is one."""
    g = TRUE_RNG(2)
    for d in (1, 2):
        st = stream(f"D{d}")
        st, t, n, q = replace(st, s2=st.s2 * 400.0), 40, 64, F.BOX / 8
        x = np.where(g.random((n, d)) < 0.5, 0.05, 2.9) * np.ones((n, d))
        line = np.linspace(0.0, F.BOX, 601)
        c = np.full(601, line[1])
        c[[0, -1]] /= 2.0
        logs = G.log_likelihood(st, t, line)
        K = [np.exp(-0.5 * ((line[None] - x[:, [k]]) / q) ** 2) * c for k in range(d)]
        K = [k / k.sum(1, keepdims=True) for k in K]
        law = (K[0] * np.exp(logs - logs.max())).mean(0) if d == 1 else np.einsum("ni,nj->ij", *K) / n * np.exp(logs - logs.max())
        got = []
        for _ in range(800):
            th, lw, _ = F.guided_move(st, t, x, q, g)
            r = st.Y[t][None] - st.fam.ysim(st.X[t], th)
            got.append(float((np.exp(lw - 0.5 * (r * r).sum(1) / st.s2[t] - logs.max())).sum() / n))
        z = abs(np.mean(got) - law.sum()) / (np.std(got) / math.sqrt(len(got)))
        ok(f"d = {d}: at the walls the guided mass is the integral's too ({abs(np.mean(got) / law.sum() - 1):.4f}, z {z:.1f})", z < 4.5 and abs(np.mean(got) / law.sum() - 1) < 0.02)
        at = np.where(g.random((F.ATOMS, d)) < 0.5, 0.01, 2.98)
        mesh = line[:, None] if d == 1 else np.stack(np.meshgrid(line, line, indexing="ij"), -1).reshape(-1, 2)
        w = c if d == 1 else np.outer(c, c).ravel()
        ok("... and the density of a cloud at the walls sums to 1 over the box", abs(F.cloud_density(mesh, [at])[:, 0] @ w - 1.0) < 0.002)


def t_grid():
    """The grid for d = 2 against the sum over all histories; the particles against it, and for d = 1 against v5.30's law."""
    st, n, points = stream("C2", 3), 3, 31
    a = F.Settings(scales=(0.0, 1 / 16, 1 / 8))
    x, c = np.linspace(0.0, F.BOX, points), np.ones(points)
    c[[0, -1]] = 0.5
    one = [np.eye(points)] + [(lambda k: k / k.sum(1, keepdims=True))(np.exp(-0.5 * ((x[:, None] - x[None]) / (q * F.BOX)) ** 2) * c) for q in a.scales[1:]]
    U = np.outer(c, c) / c.sum() ** 2
    law, by = np.zeros((points, points)), np.zeros(3)
    for jumps in itertools.product((0, 1), repeat=n - 1):
        starts = [0] + [t for t, j in enumerate(jumps, 1) if j]
        for scales in itertools.product(range(3), repeat=len(starts)):
            weight = 1.0
            for t in range(n):
                if t in starts:
                    k = scales[starts.index(t)]
                    weight *= (0.5, 0.25, 0.25)[k] * ((1 / (19 + t)) if t else 1.0) * (p.sum() if t else 1.0)
                    p = U.copy()
                else:
                    weight *= 1.0 - 1 / (19 + t)
                    p = one[k].T @ p @ one[k]
                p = p * np.exp(G.log_likelihood(st, t, x))
            law, by[k] = law + weight * p, by[k] + weight * p.sum()
    r = G.run(st, a, points)
    ok("d = 2, the grid: mean, evidence, scales are the sums over all histories", not r.changes and np.abs(r.mean[-1] - [law.sum(1) @ x / law.sum(), law.sum(0) @ x / law.sum()]).max() < 1e-9
       and abs(r.lz.sum() - math.log(law.sum())) < 1e-9 and np.abs(r.scale[-1] - by / by.sum()).max() < 1e-9)
    for cell, batches in (("C1", 150), ("D1", 80), ("C2", 45), ("D2", 40)):              # d = 1: v5.30's own code is the grid
        st = stream(cell, batches)
        r, g = F.run(st), G.run(st)
        far, z = math.sqrt(float(((r.mean - g.mean) ** 2).mean())), abs(float(r.lz.sum() - g.lz.sum()))
        rmse = X.theta_rmse(r.mean, st.theta) / X.theta_rmse(g.mean, st.theta)
        ok(f"{cell}, {batches} batches: particles and grid, distance {far:.4f}, evidence {z:.2f}, RMSE ratio {rmse:.3f}, mass of q = 0 {abs(r.scale[:, 0].mean() - g.scale[:, 0].mean()):.3f}",
           far < 0.006 and z < 1.2 and abs(rmse - 1.0) < 0.03 and np.abs(r.scale[:, 0].mean() - g.scale[:, 0].mean()) < 0.03 and len(r.changes) == len(g.changes))
    ok("... with changes and clouds on the way", len(F.run(stream("C1", 150)).closed) >= 8)


def t_filter():
    st = stream("C2", 45)
    a, b = F.run(st), F.run(st)
    ok("the same numbers twice, others for another repetition", same(a.mean, b.mean) and not same(a.mean, F.run(st, rep=1).mean))
    th = np.column_stack([np.zeros(6), np.r_[0:3, 0:3]])
    ok("different vectors are counted, not first coordinates", F.vectors(th) == 3 and F.vectors(np.zeros((5, 2))) == 1)
    ok("the batch of 45 in C2 has clouds that stand for regimes, joined ones too", 1 <= len(a.clouds) <= len(a.closed) and a.stores == len(a.closed))
    blind = F.run(stream("D5", 40), F.Settings(blind=True))
    guided = F.run(stream("D5", 40))
    big = lambda r: np.nanmean(r.share[5:, -1])
    ok(f"d = 5, q = R/8: the effective share of guided particles is at least five times that of blind ones ({big(guided):.3f}, {big(blind):.3f})", big(guided) > 5 * big(blind))
    # the acceptance target and the proposal's covariance: a stream with one constant regime, d = 2
    calls, keep = [], np.linalg.cholesky
    try:
        np.linalg.cholesky = lambda M: (calls.append(np.array(M)), keep(M))[1]
        F.run(stream("C2", 12), F.Settings(scales=(0.0,)))
    finally:
        np.linalg.cholesky = keep
    single = [M for M in calls if M.shape == (2, 2)]
    ok("a Metropolis proposal is never narrower than 0.001 in any direction", len(single) >= 3 and min(np.linalg.eigvalsh(M)[0] for M in single) >= 1e-6 * (1 - 1e-6) and F.LEAST == 1e-3)


def t_paths():
    """The mean paths against their definition, from particles written out; and along a run, against a replay."""
    g, n, N, t, rows = TRUE_RNG(2), 9, 6, 30, 3
    w, born, k = g.random(n), np.array([0, 5, 29, 28, 12, 25, 30, 30, 30]), np.array([0, 1, 0, 2, 1, 0, 0, 1, 2])
    Fs, now = g.standard_normal((N, F.WINDOW - 1, rows)), g.standard_normal((n, rows))
    p = F.paths(w, born, k, Fs, now, t)
    good = True
    for u in range(F.WINDOW):
        batch = t - (F.WINDOW - 1 - u)
        for q, of in enumerate((k == 0, k > 0)):
            i = [j for j in range(n) if of[j] and born[j] <= batch]
            f = [now[j] if batch == t else Fs[j, u] for j in i]
            good &= abs(p.mass[q, u] - w[i].sum()) < 1e-12 and (not i or np.abs(p.f[q, u] - np.average(f, axis=0, weights=w[i])).max() < 1e-12)
    ok("mean paths of q = 0 and of q > 0, each over who was there, with their mass", good)
    p = F.paths(w, np.full(n, 30), k, Fs, now, t)
    ok("a batch that nobody covers has mass 0 and no response", (p.mass[:, :-1] == 0).all() and np.isnan(p.total[0][:-1]).all() and np.isfinite(p.total[0][-1]).all())
    st, seen, off = stream("M2", 40), [], []

    def look(st, t, s):
        seen.append(s)
        live = np.flatnonzero((s.w > 1e-6) & (s.k == 0))
        for j in live[::97]:                              # a constant particle's path is the simulator at its theta
            b = min(t - s.born[j], F.WINDOW)
            want = st.fam.ysim(st.X[t - b:t].reshape(-1, 8), s.theta[j])[0].reshape(b, -1)
            path = np.concatenate([s.F[j][F.WINDOW - b:], s.now[j][None]]) if b > 1 else s.now[j][None]
            off.append((np.abs(path - want).max(), not same(s.theta[j], s.birth[j])))
        return {}
    look.log = []
    F.run(st, forecast=look)
    ok("along a run a constant particle's path is the simulator at its theta, after Metropolis steps too, and its theta is that of its birth", len(seen) == 39 and len(off) > 100 and max(v[0] for v in off) < 1e-4 and not any(v[1] for v in off))
    s = seen[-1]
    moved = (s.k > 0) & (s.born < 38) & (s.w > 0)
    ok("a moving particle keeps the theta of its birth", moved.any() and (np.abs(s.theta - s.birth)[moved].max(1) > 0).all())


# ------------------------------------------------------------------------------------------------------------ the forecast
def closure(st, mass, rows=(3, 6)) -> tuple:
    g, L = TRUE_RNG(4), rows[1] - rows[0] + 1
    p = F.Paths(g.standard_normal((2, L, S.ROWS)), np.array(mass, float))
    return F.Closure(rows[0], rows[1], rows, p), p


def t_store():
    """The residuals of a store's rows, row by row."""
    st = stream("C2", 45)
    f0 = TRUE_RNG(6).standard_normal((4, S.ROWS))
    c, p = closure(st, [[0.3, 0.3, 0.0, 0.0], [0.0, 0.1, 0.2, 0.0]])
    Xs, r = C.borrowed(st, c, f0)
    want = [st.Y[3] - f0[0], st.Y[4] - 0.75 * f0[1] - 0.25 * p.f[1, 1], st.Y[5] - p.f[1, 2]]
    ok("only constant: theta at birth; both: by their share in that batch; only moving: their own path", np.abs(r - np.concatenate(want)).max() < 1e-12)
    ok("a batch that nobody covers is left out", len(r) == 3 * S.ROWS and same(Xs, st.X[3:6].reshape(-1, 8)))
    Xs, r = C.along(st, c)
    ok("for the kernel: the path of everybody there, no batch without one", len(r) == 3 * S.ROWS and np.abs(r[S.ROWS:2 * S.ROWS] - (st.Y[4] - 0.75 * p.f[0, 1] - 0.25 * p.f[1, 1])).max() < 1e-12)
    # a state by hand: one regime born at batch 40 beside one store; its theta has moved since
    birth, now = np.array([[0.7, 2.1]]), np.array([[1.4, 1.2]])
    cloud = birth + 0.01 * TRUE_RNG(7).standard_normal((F.ATOMS, 2))
    s = F.State(now, birth, np.ones(1), np.array([40]), np.array([3]), np.zeros((1, F.WINDOW - 1, S.ROWS)), st.fam.ysim(st.X[44], now), F.SCALES, 0.5, [([], [])] * 40 + [([cloud], [[c]])] * 5, [c], TRUE_RNG(8))
    back = C.Forecaster.returned(st, s, 40, np.array([0]), np.ones(1))
    ok("a store at the theta of birth is served, wherever the theta is now", len(back) == 1)
    ((q, Xs, r),) = back
    density = float(F.cloud_density(birth, [cloud])[0, 0])
    ok("P(store | birth) is the store's share of J at the theta of birth", abs(q - 0.5 * density / (0.5 / 9 + 0.5 * density)) < 1e-9 and q > 0.9)
    ok("... and its rows are explained by the theta of birth, not by the present one", np.abs(r[:S.ROWS] - (st.Y[3] - st.fam.ysim(st.X[3], birth)[0])).max() < 1e-5)
    ok("with m = 0 nothing is borrowed", C.Forecaster.returned(st, s._replace(memory=0.0), 40, np.array([0]), np.ones(1)) == [])


def t_kernel():
    """Evidence, prediction and choice from their formulas; the schedule of the choice."""
    g = TRUE_RNG(9)
    A8, B8 = g.random((30, 8)), g.random((7, 8))
    for k in (C.Kernel("isotropic", 1.0, 0.1), C.Kernel("additive", 0.3, 0.1)):
        slow = np.array([[math.exp(-0.5 * ((a - b) ** 2).sum()) if k.form == "isotropic" else np.mean([math.exp(-0.5 * ((u - v) / 0.3) ** 2) for u, v in zip(a, b)]) for b in B8] for a in A8])
        r = g.standard_normal(30)
        ok(f"{k.form}: correlation and prediction", np.abs(k(A8, B8) - slow).max() < 1e-12 and np.abs(C.gp(k, A8, r, B8) - slow.T @ np.linalg.inv(k(A8, A8) + 0.1 * np.eye(30)) @ r).max() < 1e-9)
    tau, r = np.exp(np.linspace(-12, 12, 20001)), g.standard_normal(12) * 0.3

    def direct(M):                                        # 1 / tau^2 ~ Gamma(1, rate 0.01), integrated numerically
        v, quad = 1.0 / tau, float(r @ np.linalg.solve(M, r))
        f = np.exp(-0.5 * 12 * np.log(v) - 0.5 * quad / v - 0.01 * tau) * tau
        return math.log(np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(np.log(tau)))) - 0.5 * np.linalg.slogdet(M)[1]
    M1, M2 = (C.correlation("isotropic", l, A8[:12], A8[:12]) + 0.1 * np.eye(12) for l in (0.5, 2.0))
    ok("the evidence is the marginal likelihood with the variance integrated out", abs((C.evidence(M1, r) - C.evidence(M2, r)) - (direct(M1) - direct(M2))) < 1e-6)
    far = g.random((200, 8))
    y = np.sin(9 * far[:, 0]) + np.cos(8 * far[:, 3]) + 0.05 * g.standard_normal(200)
    best, iso = C.choose([(far, y)])
    ok("additive residuals get the additive kernel, and an isotropic one stands beside it", best.form == "additive" and iso.form == "isotropic")
    st, asked = stream("C2", 45), []
    keep = C.choose
    C.choose = lambda sets: (asked.append(len(sets)), (C.Kernel("isotropic", 1.0, 0.1),) * 2)[1]
    try:
        c = [closure(st, np.ones((2, 4)), (i, i + 3))[0] for i in range(30)]
        logs = {}
        for m in (0.5, 0.0):
            f, s = C.Forecaster(), F.State(*[None] * 7, F.SCALES, m, [], [], None)
            for t in range(1, 9):
                f.learn(st, t, s, [(np.zeros((2, 8)), np.zeros(2))])
            for t, closed in ((9, c[:1]), (10, c[:1]), (11, c[:24]), (12, c[1:25]), (13, c[1:25])):      # 24 before and after: another newest one
                f.learn(st, t, s._replace(closed=closed), [])
            logs[m] = f.log
    finally:
        C.choose = keep
    ok("the kernel is chosen before batches 1, 4, 7, then whenever the newest closure is another one", [v[0] for v in logs[0.5]] == [1, 4, 7, 9, 11, 12] and [v[1] for v in logs[0.5]][3:] == [(0, 3), (23, 26), (24, 27)])
    ok("... on the last four closures at most, and alike with m = 0", asked[:6] == [1, 1, 1, 1, 4, 4] and logs[0.5] == logs[0.0])


def t_forecast():
    """A forecast from its formula, for a state in which nothing is approximate; the four names; it changes no estimate."""
    st = stream("C2", 45)
    th = np.array([[1.0, 2.0], [1.1, 1.9]])
    path = lambda j: st.fam.ysim(st.X[41:45].reshape(-1, 8), th[j])[0].reshape(4, -1)
    Fs = np.zeros((2, F.WINDOW - 1, S.ROWS))
    for j in range(2):
        Fs[j, -3:] = path(j)[:3]
    w = np.array([0.3, 0.7])
    s = F.State(th, th, w, np.array([41, 41]), np.zeros(2, int), Fs, np.stack([path(j)[3] for j in range(2)]), F.SCALES, 0.5, [([], [])] * 45, [], TRUE_RNG(1))
    f = C.Forecaster()
    full = stream("C2")
    out = f(full, 45, s)
    mean = w @ st.fam.ysim(full.X[45], th)
    r = (st.Y[41:45] - np.tensordot(w, np.stack([path(0), path(1)]), 1)).ravel()
    ok("simulator and own: the mean response, and the discrepancy from the regime's own rows", np.abs(out["simulator"] - mean).max() < 1e-5 and np.abs(out["own"] - mean - C.gp(f.kernels[0], st.X[41:45].reshape(-1, 8), r, full.X[45])).max() < 1e-4
       and list(out) == list(C.NAMES) and same(out["own"], out["recall"]))
    many = 200                                            # half of the mass in particles below LIGHT, which are not evaluated
    keep, C.LIGHT = C.LIGHT, 0.004
    try:
        pile = lambda v: np.concatenate([np.repeat(v[:1], many, 0), v[1:]])
        out = C.Forecaster()(full, 45, s._replace(theta=pile(th), birth=pile(th), w=np.r_[np.full(many, 0.5 / many), 0.5], born=np.full(many + 1, 41), k=np.zeros(many + 1, int), F=pile(Fs), now=pile(s.now)))
    finally:
        C.LIGHT = keep
    ok("particles too light to be evaluated do not pull the mean response to zero", np.abs(out["simulator"] - st.fam.ysim(full.X[45], th[1:])[0]).max() < 1e-5 and C.LIGHT == 1e-9)
    keep, C.BIRTH = C.BIRTH, 2.0
    try:
        out = C.Forecaster()(full, 45, s)
    finally:
        C.BIRTH = keep
    ok("without a birth of BIRTH of the mass the heaviest one is served", np.abs(out["simulator"] - mean).max() < 1e-5)
    a, b = F.run(st), F.run(st, forecast=C.Forecaster())
    ok("the forecast changes no estimate", same(a.mean, b.mean) and same(a.lz, b.lz) and [k for k in b.pred] == list(C.NAMES) and all(np.isnan(v[0]).all() and np.isfinite(v[1:]).all() for v in b.pred.values()))
    ok("on returns the borrowed forecast is another one", not same(b.pred["own"], b.pred["recall"]) and b.stores > 0)


def t_look():
    """Nothing after batch t - 1 is in the forecast of t or in the estimate at t - 1: other responses from batch t on, and the noise scales made again from them."""
    t = 26
    for cell in ("C2", "M5"):
        st = stream(cell, 34)
        new = later(st, t)
        ok(f"{cell}: the changed responses change the noise scales from batch {t} on alone", same(st.s2[:t], new.s2[:t]) and (st.s2[t:] != new.s2[t:]).any())
        for k, a in A.ARMS.items():
            r, q = (F.run(v, a, forecast=C.Forecaster()) for v in (st, new))
            ok(f"{cell}, {k}: estimates before batch {t} and forecasts up to it are the same, the next are not", same(r.mean[:t], q.mean[:t]) and all(same(r.pred[n][:t + 1], q.pred[n][:t + 1]) and not same(r.pred[n][t + 1], q.pred[n][t + 1]) for n in C.NAMES)
               and not same(r.mean[t], q.mean[t]))
    st = stream("M5", 14)
    new, t = later(st, 9), 9
    for c in (*R.CONFIGS, R.CONFIGS[0]._replace(fixed=0.2)):
        r, q = (R.run(v, c._replace(particles=128), 3) for v in (st, new))
        ok(f"{c.name}: mean and variance too", same(r["theta"][:t], q["theta"][:t]) and same(r["forecast_mean"][:t + 1], q["forecast_mean"][:t + 1]) and same(r["forecast_var"][:t + 1], q["forecast_var"][:t + 1])
           and not same(r["forecast_mean"][t + 1], q["forecast_mean"][t + 1]))
    r, q = (P27.run("B-BRPC-F", v, 3, 128) for v in (st, new))
    ok("... with v5.27's order the mean is the same too, the variance has seen the batch", same(r["forecast_mean"][:t + 1], q["forecast_mean"][:t + 1]) and not same(r["forecast_var"][t], q["forecast_var"][t]))


def t_memory():
    """m = 0: nothing is stored anywhere."""
    for cell in ("C2", "M5"):
        st, seen = stream(cell, 60), []

        class Look(C.Forecaster):
            def __call__(self, st, t, s):
                seen.append((len(s.closed), [v for v in s.served if v[0] or v[1]]))
                return super().__call__(st, t, s)
        r = F.run(st, A.ARMS["learn m=0"], forecast=Look())
        ok(f"{cell}: closures are there for the kernel, but no cloud, no store, and nothing is served", len(r.closed) >= 2 and seen[-1][0] >= 1 and not r.clouds and r.stores == 0 and not any(v[1] for v in seen))
        ok("... so its forecasts borrow nothing", same(r.pred["own"], r.pred["recall"]))
        ok("... and the kernel follows the closures", [k[1] for k in r.kernels if k[1]] == r.closed[:len([k for k in r.kernels if k[1]])])
    th = TRUE_RNG(3).random((50, 5)) * 3
    ok("J is uniform with m = 0, whatever the archive holds", np.allclose(F.log_jump(th, [th[:10]], 0.0), -5 * math.log(3)) and not np.allclose(F.log_jump(th, [np.tile(th[:1], (F.ATOMS, 1))], 0.5), -5 * math.log(3)))


def t_paper():
    """Against v5.27's code, the one that made its records: theta and mean forecast number for number.  (Its records stand on stream seeds from 7000 on, which may not be built.)"""
    known = S27.make("V5_55", 31020)
    for st in (S.cut(replace(known, info=dict(known.info, segments=[(0, len(known.X), 0)])), 25), stream("D5", 25)):
        for c in R.CONFIGS:
            r = R.run(st, c._replace(particles=256), 11)
            old = P27.run(c.method, st, 11, 256, hazard=c.hazard)
            ok(f"{st.name}, {c.name}: v5.27's code", same(r["theta"], old["theta"]) and same(r["forecast_mean"], old["forecast_mean"]) and r["support"] == old["support"].max())
    r = R.run(stream("D5", 25), R.CONFIGS[0]._replace(particles=256, fixed=0.2), 11)
    old = P27.P.run("B-BRPC-F", P27.P.Config(noise=0.2, particles=256, forecast=True), dict(X=stream("D5", 25).X, Y=stream("D5", 25).Y, f=stream("D5").fam.ysim, box=(np.zeros(5), np.full(5, 3.0))), 11)
    ok("a fixed noise of 0.2 is the code's own constant noise", same(r["theta"], old["theta"]) and same(r["forecast_var"], old["forecast_var"]))
    ok("eleven configurations, each once, by name", len({c.name for c in R.CONFIGS}) == 11 and {c.method for c in R.CONFIGS} == {"B-BRPC-F", "C-BRPC-F", "BRPC-F", "B-BRPC-E", "C-BRPC-E", "BRPC-E"} and all(c.particles == 16384 for c in R.CONFIGS if c.method.endswith("E")))


def t_carried():
    """The code breaks down in a batch: what was valid stands, the rest is its last valid state."""
    st, keep = stream("D5", 14), R.OnlineBayesCalibrator
    c = R.CONFIGS[0]._replace(particles=128)

    def breaking(at, how):
        left = [how]                                      # raised once

        class Breaks(keep):
            n = -1

            def step_batch(self, x, y):
                self.n += 1
                if self.n == at and left:
                    raise left.pop()
                return super().step_batch(x, y)
        return Breaks
    whole = R.run(st, c, 3)
    ok("no breakdown: nothing is carried", whole["broke"] is None)
    for how in (RuntimeError("x"), np.linalg.LinAlgError("x"), ValueError("x")):
        R.OnlineBayesCalibrator = breaking(6, how)
        try:
            r = R.run(st, c, 3)
        finally:
            R.OnlineBayesCalibrator = keep
        ok(f"{type(how).__name__} in batch 6: before it nothing changes, after it theta stays", r["broke"][0] == 6 and type(how).__name__ in r["broke"][1] and same(r["theta"][:6], whole["theta"][:6]) and same(r["theta"][6:], np.repeat(whole["theta"][5:6], 8, 0)))
    ok("... the forecast of batch 6 was made before; later ones are numbers, and the code's, not the simulator's alone", same(r["forecast_mean"][1:7], whole["forecast_mean"][1:7]) and np.isfinite(r["forecast_mean"][1:]).all()
       and not same(r["forecast_mean"][7:], whole["forecast_mean"][7:]) and np.abs(r["forecast_mean"][8] - st.fam.ysim(st.X[8], r["theta"][8])[0]).max() > 1e-3)
    R.OnlineBayesCalibrator = breaking(6, RuntimeError("x"))
    try:
        q = R.run(later(st, 6), c, 3)
        R.OnlineBayesCalibrator = breaking(6, RuntimeError("x"))
        rec = A.paper(st, S.Unit("D", 5, 31000), [c])["runs"][c.name]
    finally:
        R.OnlineBayesCalibrator = keep
    ok("... and it learns nothing from the batches it no longer sees", same(q["forecast_mean"], r["forecast_mean"]) and same(q["theta"], r["theta"]))
    ok("the record has the words, the batch and every number", rec["failed"] == "batch 6, RuntimeError: x" and len(rec["theta"]) == 14 and None not in rec["response"][1:])
    R.OnlineBayesCalibrator = breaking(0, RuntimeError("x"))
    try:
        r = R.run(st, c, 3)
    finally:
        R.OnlineBayesCalibrator = keep
    ok("a breakdown in the first batch: the middle of the box, and the simulator there", r["broke"][0] == 0 and (r["theta"] == 1.5).all() and np.isnan(r["forecast_mean"][0]).all() and same(r["forecast_mean"][4], st.fam.ysim(st.X[4], np.full(5, 1.5))[0]))
    keep_state = R.P.state
    calls = []

    def state(*a):
        s = keep_state(*a)
        calls.append(1)
        return dict(s, theta=s["theta"] * np.nan) if len(calls) == 5 else s
    R.P.state = state
    try:
        r = R.run(st, c, 3)
    finally:
        R.P.state = keep_state
    ok("an estimate that is no number is a breakdown too", r["broke"] and r["broke"][0] == 4 and "not finite" in r["broke"][1] and np.isfinite(r["theta"]).all())


# ------------------------------------------------------------------------------------------------------------ the streams
def t_streams():
    every = S.units(True)
    ok("the study: 24, 24, 36 and 24 streams with five parameters, 6 with two, every seed once and in the block", [len(S.STUDY[c]) for c in S.CELLS] == [24, 24, 36, 24] and len(every) == 114 and len({u.seed for u in every}) == 114 and all(u.seed in STUDY for u in every))
    some = [31100, 31153, 31195, 31240, 31353, 31599]
    ok("no builder gives a stream of the study to development", all(refused(lambda: S.make(S.Unit(k, d, s)), "study alone") for k in "CDMI" for d in (2, 5) for s in some) and all(refused(lambda: S.Truth(k, 5, s), "study alone") for k in "CI" for s in some))
    ok("... nor, while checks run, to a job of the study", all(refused(lambda: S.make(u, True), "checks run") for u in every[::7]) and refused(lambda: S.Truth("C", 5, 31100, True), "checks run"))
    ok("a method on cell I is refused outside the study, and so are other seeds", refused(lambda: S.make(S.Unit("I", 5, 31000)), "cell I") and refused(lambda: S.make(S.Unit("C", 5, 32000)), "not a stream") and not any(u.kind == "I" for u in S.units(False, 3)))
    for cell, T, n in (("C5", 150, 15), ("D5", 150, 1), ("M5", 144, 12), ("M2", 144, 12)):
        st = stream(cell)
        seg = st.info["segments"]
        flat = all((np.ptp(st.theta[a:a + b], axis=0) == 0).all() == (o >= 0) for a, b, o in seg)
        ok(f"{cell}: batches, stretches, constant where they say so, inside the box; the same twice", len(st.X) == T and len(seg) == n and sum(b for _, b, _ in seg) == T and flat and st.theta.min() >= 0.2 - 1e-9 and st.theta.max() <= 2.8 + 1e-9
           and all(a[2] != b[2] or a[2] < 0 for a, b in zip(seg, seg[1:])))
        S.make.cache_clear()
        ok("... the noise rule, and noise of 0.2", stream(cell).digest == st.digest and same(st.s2, [S.S.noise_rule(st.fam, x, y, 0.2) for x, y in zip(st.X, st.Y)]) and abs(np.std(st.Y - st.info["clean"]) - 0.2) < 0.01)
    st = stream("C5")
    ok("every level comes three times", sorted(np.bincount([o for *_, o in st.info["segments"]])) == [3] * 5)
    kinds = [o < 0 for *_, o in stream("M5").info["segments"]]
    ok("M: by turns constant and drifting", all(a != b for a, b in zip(kinds, kinds[1:])))
    c = S.cut(st, 23)
    ok("a cut stream is the beginning of the stream", c.info["segments"] == [(0, 10, st.order[0]), (10, 10, st.order[1]), (20, 3, st.order[2])] and same(c.Y, st.Y[:23]) and same(c.info["clean"], st.info["clean"][:23]))


def t_error():
    """The simulator's error: tangent, size, and I's kernel.  Generators alone."""
    th, u = np.array([0.5, 1.1, 2.0, 2.6, 1.7]), TRUE_RNG(1).random((400, 8))
    for kind in "CI":
        tr = S.Truth(kind, 5, 31007)
        J, e = tr.fam.jacobian(tr.X, th[None])[0], tr.delta(tr.X, th)
        ok(f"{kind}: orthogonal to the simulator's tangent at theta", np.abs(J.T @ e).max() < 1e-7 * len(tr.X) and np.abs(tr(u, th) - tr.fam.ysim(u, th)[0] - tr.delta(u, th)).max() < 1e-12)
        near, far = (np.mean((tr.delta(u, th) - tr.delta(u, np.clip(th + s, 0, 3))) ** 2) for s in (0.02, 1.0))
        ok("... smooth in theta, and different far away", near < 0.02 * far)
        raw = [np.mean((lambda t: (t.P @ t.coefficients(th)[0]) ** 2)(S.Truth(kind, 5, s))) for s in range(31000, 31040)]
        ok(f"... mean square {np.mean(raw):.3f} before the projection, nominal 0.10", abs(np.mean(raw) - 0.10) < 0.03)
    X6 = u[:60]
    got = np.mean([(lambda f: f @ f.T / f.shape[1])(S.Truth("I", 5, s).features(X6)) for s in range(31000, 31040)], 0)
    want = np.exp(-0.5 * ((X6[:, None] - X6[None]) ** 2).sum(2) / 0.75 ** 2)
    ok("I: the features have the squared-exponential kernel of length 0.75 in all inputs", np.abs(got - want).max() < 0.06)
    ok("... which are the values the paper's runner starts from", (lambda c: c.model.delta_kernel.lengthscale == 0.75 and c.model.delta_kernel.variance == 0.10)(R.P.settings("B-BRPC-F", R.P.Config())))


def t_audit():
    st = stream("D2", 25)
    a = S.audit(st)
    basis = st.info["truth"]

    class Near:                                           # another theta fits better, but it is close by
        def __call__(self, X, th):
            return st.fam.ysim(X, np.clip(th + 0.08, 0.0, 3.0))[0] + 0.05 * np.sin(20 * X[:, 0] * X[:, 1])
    b = S.audit(replace(st, info=dict(st.info, truth=Near())))
    ok("a better fit nearby is no other basin and has no gain", b["ambiguous"] == 0 and b["gain"] == 0)
    ok("the audit: the errors' mean square is that of the stream, all of it additive", abs(a["square"] / np.mean((st.info["clean"] - np.array([st.fam.ysim(x, t)[0] for x, t in zip(st.X, st.theta)])) ** 2) - 1) < 0.35 and a["additive"] > 0.99)
    ok("... no better basin far away on this stream", a["ambiguous"] == 0 and 0 <= a["gain"] < 0.2)

    class Else:                                           # responses that belong to another theta in the last batches
        def __call__(self, X, th):
            to = th if same(th, st.theta[0]) or list(map(bytes, st.theta)).index(bytes(th)) < 15 else np.where(th > 1.5, th - 1.2, th + 1.2)
            return st.fam.ysim(X, to)[0] + 0.05 * np.sin(20 * X[:, 0] * X[:, 1])
    b = S.audit(replace(st, info=dict(st.info, truth=Else())))
    ok(f"... and where another theta fits better, every batch counts ({b['ambiguous']:.2f})", abs(b["ambiguous"] - 0.4) < 1e-9 and b["gain"] > 0.5 and b["additive"] < 0.9 and basis is st.info["truth"])


def t_scores():
    seg = [(0, 3, 1), (3, 4, -1), (7, 2, 0), (9, 3, 1), (12, 1, 0)]
    m = S.masks(seg, 13)
    at = {k: np.flatnonzero(v).tolist() for k, v in m.items()}
    ok("the sets of batches", at == dict(ALL=list(range(1, 13)), PRED=[1, 2, 4, 5, 6, 8, 10, 11], REV=[10, 11], FIRST=[1, 2, 8], DRIFT=[4, 5, 6]))
    ok("RMSE over batches and coordinates; responses only over the set", abs(X.theta_rmse([[1, 1], [0, 0]], [[0, 0], [0, 2]]) - math.sqrt(6 / 4)) < 1e-12 and X.response_rmse([None, 1.0, 4.0], np.array([False, True, True])) == math.sqrt(2.5)
       and math.isnan(X.response_rmse([1.0], np.array([False]))) and abs(X.pooled([3.0, 4.0]) - math.sqrt(12.5)) < 1e-12)
    st = stream("C2", 5)
    ok("errors against the noiseless response, per batch", np.allclose(A.errors(st, st.info["clean"] + 0.5), 0.25) and A.errors(st, np.full(st.Y.shape, np.nan)) == [None] * 5)


# ------------------------------------------------------------------------------------------------------------ readings and report
gain = lambda low, high, p=0.001: dict(n=12, ratio=math.sqrt(low * high), low=low, high=high, median=1.0, below=6, sd=0.1, p=p)


def t_readings():
    a, b = [0.5, 0.8, 0.7, 1.1], [1.0, 1.0, 1.0, 1.0]
    g, v = X.ratio(a, b), np.log(a)
    half = student.ppf(0.975, 3) * v.std(ddof=1) / 2
    ok("the ratio: geometric mean, Student's interval on the logarithms", np.allclose([g["ratio"], g["low"], g["high"], g["below"], g["n"], g["median"]], [math.exp(v.mean()), math.exp(v.mean() - half), math.exp(v.mean() + half), 3, 4, math.sqrt(0.56)]))
    at = lambda s: [math.exp(s * x) for x in (0.9, 1.0, 1.1)]
    edge = X.ratio(at(1.0), [1.0] * 3)
    ok("... p is two-sided and fits the interval", abs(edge["p"] - 2 * student.sf(1.0 / (0.1 / math.sqrt(3)), 2)) < 1e-12 and (edge["p"] < 0.05) == (edge["low"] > 1.0 or edge["high"] < 1.0))
    e = 1e-9
    said = {(0.5, 1 - e): "BETTER", (0.5, 1.0): "UNDECIDED", (1.0, 2.0): "UNDECIDED", (1 + e, 2.0): "WORSE"}
    ok("the words at their limits", all(X.word(k, gain(*q)) == w for q, w in said.items() for k in "PYHB") and X.word("P", X.ratio([1.0], [2.0])) == X.NOTHING)
    ok("at least 15 %: the interval's end below 0.85, for the large runs too", X.word("P", gain(0.5, 0.85 - e)) == "BETTER BY AT LEAST 15 %" and X.word("P", gain(0.5, 0.85)) == "BETTER" and X.word("P", gain(0.5, 0.8), gain(0.5, 0.86)) == "BETTER")
    ok("at least 10 % for the response, never for H and B", X.word("Y", gain(0.5, 0.90 - e)) == "BETTER BY AT LEAST 10 %" and X.word("Y", gain(0.5, 0.90)) == "BETTER" and X.word("H", gain(0.1, 0.2)) == X.word("B", gain(0.1, 0.2)) == "BETTER")
    good, one = gain(0.5, 0.8), dict(learn=1.0)
    ok("R: nothing against it", X.stable(good, good, one, 1.0) == [] and X.stable(good, good, dict(learn=0.93), 0.95) == [] and X.stable(good, good, dict(learn=1.07), 1.05) == [])
    ok("... the grid, the mean RMSE, another word: each withholds", all(len(X.stable(*q)) == 1 for q in ((good, good, one, 0.95 - e), (good, good, one, 1.05 + e), (good, good, one, math.nan), (good, good, dict(learn=0.93 - e), 1.0),
       (good, good, {"learn": 1.0, "learn m=0": 1.07 + e}, 1.0), (good, gain(0.5, 1.01), one, 1.0), (gain(0.9, 1.2), good, one, 1.0))))
    ok("two runs: distance and basins", X.switches([[0, 0], [1, 1]], [[0, 0.15], [1, 1.1501]]) == dict(distance=math.sqrt((0.15 ** 2 + (1.1501 - 1) ** 2) / 4), basins=0.5))
    q = X.choose(dict(a={"1": 1.0, "2": 4.0}, b={"1": 2.4, "2": 2.4}, c={"1": 0.1, "2": math.nan}))
    ok("the choice: the lowest geometric mean, nobody who broke down", q["winner"] == "a" and abs(q["means"]["a"] - 2.0) < 1e-12 and q["means"]["c"] is None)
    ok("... who left, where it broke down, its mean on the rest and the winner's there", q["gone"] == dict(c=dict(broke=["2"], rest=q["gone"]["c"]["rest"], winner=1.0)) and abs(q["gone"]["c"]["rest"] - 0.1) < 1e-12
       and X.choose(dict(a={"1": 1.0}, b={"1": math.nan}))["gone"] == dict(b=dict(broke=["1"], rest=None, winner=None)))


def t_answers():
    def given(change=None, p=None, large=None):
        c = {q: dict(word="BETTER", gain=dict(p=0.001), large=dict(p=0.001)) for q in (*X.RETURNING, *X.DRIFT, ("H", "M5"))}
        for q, w in (change or {}).items():
            c[q] = dict(c[q], word=w)
        for q, v in (p or {}).items():
            c[q] = dict(c[q], gain=dict(p=v))
        for q, v in (large or {}).items():
            c[q] = dict(c[q], large=dict(p=v))
        return {k: v["answer"] for k, v in X.answers(c).items()}
    both = dict(RETURNING="YES", DRIFT="YES")
    ok("all BETTER: two YES; a stronger word serves too; H on M is no part of it", given() == both and given({("P", "C5"): "BETTER BY AT LEAST 15 %", ("H", "M5"): "WORSE"}) == both)
    parts = [("P", "C5"), ("P", "M5"), ("Y", "C5"), ("Y", "M5"), ("Y", "I5"), ("H", "C5"), ("B", "C5"), ("B", "M5"), ("B", "I5")]          # written out
    ok("each of the nine contrasts can stop RETURNING, and leaves DRIFT alone", {*parts} == {*X.RETURNING} and all(given({q: w}) == dict(RETURNING=a, DRIFT="YES") for q in parts for w, a in (("UNDECIDED", "NOT SHOWN"), ("WORSE", "NO"), ("WITHHELD: x", "NO ANSWER"), (X.NOTHING, "NO ANSWER"))))
    ok("each of the two can stop DRIFT", all(given({(k, "D5"): w}) == dict(RETURNING="YES", DRIFT=a) for k in "PY" for w, a in (("UNDECIDED", "NOT SHOWN"), ("WORSE", "NO"), ("WITHHELD: x", "NO ANSWER"))))
    ok("WORSE goes before a missing word, a missing word before UNDECIDED", given({("P", "C5"): "WORSE", ("Y", "C5"): "WITHHELD: x"})["RETURNING"] == "NO" and given({("P", "C5"): "UNDECIDED", ("Y", "C5"): "WITHHELD: x"})["RETURNING"] == "NO ANSWER")
    r, d = ("B", "I5"), ("P", "D5")
    ok("Holm: 0.04 passes behind the other's 0.025, neither passes behind 0.026", given(p={r: 0.025, d: 0.04}) == both and given(p={r: 0.026, d: 0.04}) == dict(RETURNING="NOT SHOWN", DRIFT="NOT SHOWN") and given(p={r: 0.04}) == both)
    ok("... an answer that fails takes nobody's level: the other needs 0.025", given({("Y", "D5"): "UNDECIDED"}, {r: 0.03})["RETURNING"] == "NOT SHOWN" and given({("Y", "D5"): "UNDECIDED"}, {r: 0.025})["RETURNING"] == "YES")


    ok("... the larger p of the two budgets counts, for the first and for the second answer", given({("Y", "D5"): "UNDECIDED"}, {r: 0.02}, {r: 0.04})["RETURNING"] == "NOT SHOWN" and given({("Y", "D5"): "UNDECIDED"}, {r: 0.02}, {r: 0.025})["RETURNING"] == "YES"
       and given(p={r: 0.02}, large={d: 0.051}) == dict(RETURNING="YES", DRIFT="NOT SHOWN") and given(large={r: 0.026, d: 0.03}) == dict(RETURNING="NOT SHOWN", DRIFT="NOT SHOWN"))


def made_up(out: Path, change=lambda name, r: r, plan=None) -> dict:
    """Records of the whole study with invented numbers, no stream built: `learn` 0.10, m = 0 0.15, rivals 0.20 and more; own rows 0.10, recall 0.05 on returns."""
    plan = plan or V.launch({}, True)
    m = dict(study=V.VERSION, development=False, key="k", plan=plan, commit="c" * 40, beside=V.beside(), given={})
    V.write_json(out / "manifest.json", m)
    g = TRUE_RNG(12)

    def write(name, r):
        r = change(name, r)
        V.write_json(out / f"{name}.json", dict(r, name=name, manifest="k", version=V.VERSION, development=False, job_seconds=1.0))

    def base(u):
        T = 150 if u.kind != "M" else 144
        seg = [[0, 150, -1]] if u.kind == "D" else [[i * 10, 10, i % 5] for i in range(15)] if u.kind != "M" else [[i * 12, 12, -1 if i % 2 else (i // 2) % 3] for i in range(12)]
        return dict(unit=list(u), digest=u.name, truth=np.ones((T, u.d)).tolist(), segments=seg), T
    level = {u.name: math.exp(0.1 * g.standard_normal()) for u in S.units(True)}

    def ours(u, T, seg, e, recall):
        rev = S.masks(seg, T)["REV"]
        row = lambda v: [None, *(np.square(v)[1:]).tolist()]
        s = level[u.name]
        one = dict(simulator=row(np.full(T, 0.3)), own=row(np.full(T, 0.2 * s)), recall=row(np.where(rev, recall, 0.2 * s)))
        return dict(theta=np.full((T, u.d), 1 + e * s).tolist(), response=dict(one, **{"recall iso": one["recall"]}), evidence=0.0, still=0.5, hazard=0.05, changes=[[5, 0, 4]], closed=[[0, 3]], clouds=1, stores=1, kernel=["additive", 0.3, 0.1], accepted=0.3, seconds=2.0)
    for name, u in V.jobs("ours", plan).items():
        r, T = base(u)
        jig = lambda: math.exp(0.02 * g.standard_normal())
        audit = dict(ambiguous=0.01, gain=0.02, square=0.08, additive=0.9, drawn=dict(levels=7, paths=8))
        if name.startswith("grid"):
            write(name, dict(r, grid=dict(theta=np.full((T, u.d), 1.1).tolist()), runs=[dict(theta=np.full((T, u.d), 1.1 + 1e-4 * i).tolist()) for i in range(2)], audit=audit))
        else:
            mine = lambda n: {"learn": [ours(u, T, r["segments"], 0.10 * jig(), 0.1 * jig()) for _ in range(n)], "learn m=0": [ours(u, T, r["segments"], 0.15 * jig(), 0.2 * level[u.name]) for _ in range(n)]}
            write(name, dict(r, runs=mine(2), large=mine(1), audit=audit, s2=[0.04] * T))

    def rival(u, T, names):
        return {n: dict(theta=np.full((T, u.d), 1 + level[u.name] * (0.2 + 0.01 * i) * math.exp(0.05 * g.standard_normal())).tolist(), response=[None] + [(level[u.name] * (0.3 + 0.01 * ((i + 3) % 10)) * math.exp(0.05 * g.standard_normal())) ** 2] * (T - 1),
                        restarts=3, support=20, seconds=5.0) for i, n in enumerate(names)}
    for name, u in V.jobs("rivals", plan).items():
        r, T = base(u)
        write(name, dict(r, runs=rival(u, T, plan["configs"])))
    write("selection", V.chosen(out, m))
    choice = V.frozen(out, m)
    for name, u in V.jobs("winner", plan).items():
        r, T = base(u)
        write(name, dict(r, runs=rival(u, T, [c.name for c in V.wanted(choice, u.cell)]), selection=V.sha256(out / "selection.json")))
    return m


def scaled(cell: str, arm: str, size: str, by: float, start: int = 0):
    """A change of the invented records: the theta errors of an arm of ours in a cell times `by`."""
    def f(name, r):
        if name.startswith(f"ours_{cell}_") and int(name[-5:]) >= start:
            for v in r[size][arm]:
                v["theta"] = (1 + (np.array(v["theta"]) - 1) * by).tolist()
        return r
    return f


def t_report():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "a"
        m = made_up(out)
        r = T.make(out, m, {})
        c, w = r["contrasts"], r["markdown"]
        ok("the whole study with invented numbers: both answers YES, in words", {k: v["answer"] for k, v in r["answers"].items()} == dict(RETURNING="YES", DRIFT="YES") and "**RETURNING: YES**" in w and "**DRIFT: YES**" in w and "Nothing is said there about borrowing." in w)
        ok("P and Y stand on the held-out streams, H and B on all", [c[k]["gain"]["n"] for k in ("P C5", "Y D5", "P M5", "Y I5", "H C5", "B M5", "H M5")] == [12, 12, 24, 12, 24, 36, 36])
        s = r["scores"]["M5"]
        late = [f"M5_{i}" for i in range(31172, 31196)]
        ok("... by the scores of the records", abs(c["P M5"]["gain"]["ratio"] - np.exp(np.mean([np.log(s[k]["learn theta base"] / s[k]["T theta"]) for k in late]))) < 1e-9)
        ok("the four sets of recall / own stand side by side, H on M too", all(f"response {k}, recall / own" in w for k in ("REV", "PRED", "ALL", "FIRST")) and "| H M5 |" in w and "B D5" not in c)
        b = r["beside"]["C5"]
        ok("... REV about 0.5, FIRST 1", 0.4 < b["response REV, recall / own"]["ratio"] < 0.6 and b["response FIRST, recall / own"]["ratio"] == 1.0 and b["response REV, recall / own"]["ratio"] < b["response PRED, recall / own"]["ratio"] < b["response ALL, recall / own"]["ratio"] < 1)
        ok("ONE and the fixed noise are rows without a word", all("learn / rival ONE, held out" in w.split(f"**{k}**")[1].split("**")[0] and "fixed noise of 0.2" in w.split(f"**{k}**")[1].split("**")[0] for k in S.CELLS))
        ok("the audit, the replicates and D's false stores are reported", all(v in w for v in ("batches with a better distant basin", "largest gain of one", "share of batches in different basins", "levels kept of drawn", "D5: closures were stored on 24 of 24 streams")))
        want = {"T": "B-BRPC-F 1024, raw", "Y": None}
        cells = r["selection"]["cells"]
        ok("the choice is the lowest of the first twelve", all(v["T"]["winner"] == min(v["T"]["means"], key=v["T"]["means"].get) and len(v["T"]["means"]) == 22 and len(v["Y"]["means"]) == 11 for v in cells.values()) and want["T"].split()[0] in w)
        rows, bad = w.split("\n"), []
        for i, v in enumerate(rows):
            if v.startswith("| ---"):
                j = i - 1
                while j < len(rows) and rows[j].startswith("|"):
                    bad += [rows[j]] * (rows[j].count("|") != v.count("|"))
                    j += 1
        ok("every row of every table has the columns of its head", not bad and sum(v.startswith("| ---") for v in rows) >= 13)
        line = next(v for v in rows if "**RETURNING" in v)
        ok("the headline names its cells and scores, and in the same sentence what is no part of it", all(v in line for v in ("configurations on C5, M5 (P)", "configurations on C5, M5, I5 (Y)", "against none on C5 (H)", "against none on C5, M5, I5 (B)",
           "NOT part of this answer", "configurations on I5: BETTER", "stored regimes against none on M5: BETTER")) and ". " not in line and "D5" not in line)
        ok("best of eleven, everywhere", "best of eleven" in w and "best of its eleven" in w and "best of ten" not in w)
        ok("every contrast has the means of theta and of its own scores", all({*c[k]["means"]} == {*v} for k, v in {"P C5": ["learn, theta"], "Y C5": ["learn, theta", "learn, recall PRED"], "H C5": ["learn, theta", "learn m=0, theta"],
           "B C5": ["learn, theta", "learn, recall REV", "learn, own REV"]}.items()) and "| B C5 | learn, own REV |" in w)

        def case(name, change, **answers):
            o = Path(td) / name
            q = T.make(o, made_up(o, change), {})
            ok(f"{name}: " + ", ".join(f"{k} {v}" for k, v in answers.items()), all(q["answers"][k]["answer"] == v and f"**{k}: {v}**" in q["markdown"] for k, v in answers.items()))
            return q
        q = case("worse under drift", lambda n, r: scaled("D5", "learn", "large", 4.0)(n, scaled("D5", "learn", "runs", 4.0)(n, r)), RETURNING="YES", DRIFT="NO")
        ok("... and the word is WORSE", q["contrasts"]["P D5"]["word"] == "WORSE" and "a NO rests on an unadjusted contrast" in q["markdown"] and "unadjusted contrast" not in w)
        q = case("other word with more particles", scaled("C5", "learn", "large", 2.5), RETURNING="NO ANSWER", DRIFT="YES")
        ok("... withheld, with the reason", q["contrasts"]["P C5"]["word"].startswith("WITHHELD") and "with more particles the word is WORSE" in q["markdown"] and "the mean RMSE moves" in q["markdown"])

        def grid(name, r):
            if name.startswith("grid_"):
                for v in r["runs"]:
                    v["theta"] = (1 + (np.array(v["theta"]) - 1) * 1.06).tolist()
            return r
        def response(cell, of, score, by, half=None):
            """The errors of one of our forecasts in the large runs times `by`."""
            def f(name, r):
                if name.startswith(f"ours_{cell}_") and (half is None or (int(name[-5:]) - S.STUDY[cell][0] < 12) == (half == "first")):
                    for v in r["large"]["learn"]:
                        v["response"][of] = [None if e is None else e * by ** 2 for e in v["response"][of]]
                return r
            return f
        for kind, of, by, score in (("Y", "recall", 1.2, "learn, recall PRED"), ("B", "own", 1.2, "learn, own REV"), ("B", "recall", 0.85, "learn, recall REV")):
            q = case(f"{of} moves by {by} in {kind} on C5 alone", response("C5", of, score, by), RETURNING="NO ANSWER", DRIFT="YES")
            g = q["contrasts"][f"{kind} C5"]
            ok("... though theta stands still and the word is the same", g["plain"].startswith("BETTER") and g["word"].startswith("WITHHELD") and g["why"] == [f"{score}: the mean RMSE moves with the number of particles"] and not q["contrasts"]["P C5"]["why"])
        q = case("recall moves on the choosing streams alone", response("D5", "recall", "", 1.3, "first"), RETURNING="YES", DRIFT="YES")

        def adverse(name, r):
            return scaled("I5", "learn", "large", 4.0)(name, scaled("I5", "learn", "runs", 4.0)(name, scaled("M5", "learn", "large", 1.7)(name, scaled("M5", "learn", "runs", 1.7)(name, r))))
        q = case("worse theta on I5 and by borrowing on M5", adverse, RETURNING="YES", DRIFT="YES")
        line = next(v for v in q["markdown"].split("\n") if "**RETURNING" in v)
        ok("... stands in the sentence of the YES", "configurations on I5: WORSE" in line and "against none on M5: WORSE" in line and ". " not in line)
        case("particles off the grid", grid, RETURNING="NO ANSWER", DRIFT="NO ANSWER")

        def broke(name, r):
            if name.startswith("winner_D5_31142"):
                k = next(iter(r["runs"]))
                r["runs"][k] = dict(r["runs"][k], failed="batch 9, FloatingPointError: x", theta=(np.array(r["runs"][k]["theta"]) + 5.0).tolist())
            return r
        q = case("a rival that breaks down on a held-out stream", broke, RETURNING="YES", DRIFT="YES")
        g, first = q["contrasts"]["P D5"], c["P D5"]
        ok("... counts with what it carried, is named, and the ratio without it stands beside", g["gain"]["n"] == 12 and g["gain"]["ratio"] < first["gain"]["ratio"] and g["carried"] == ["D5_31142"] and g["without"]["n"] == 11 and abs(math.log(g["without"]["ratio"] / first["gain"]["ratio"])) < 0.05
           and "D5_31142" in q["markdown"] and "broke down" in q["markdown"] and "1 left out" in q["markdown"] and first["carried"] == [] and q["contrasts"]["Y M5"]["without"] is None)

        def early(name, r):
            if name == "rivals_D5_31133":
                r["runs"]["B-BRPC-F 1024"]["failed"] = "batch 3, RuntimeError: x"
            return r
        q = case("a configuration that breaks down on a choosing stream", early, RETURNING="YES", DRIFT="YES")
        e = q["selection"]["cells"]["D5"]["T"]
        ok("... leaves the choice, with its mean on the rest beside the winner's", e["means"]["B-BRPC-F 1024, raw"] is None and e["winner"] != "B-BRPC-F 1024, raw" and e["gone"]["B-BRPC-F 1024, raw"]["broke"] == ["D5_31133"] and e["gone"]["B-BRPC-F 1024, raw"]["rest"] > 0
           and "  - B-BRPC-F 1024, raw left the choice: it broke down on D5_31133" in q["markdown"] and "ONE: B-BRPC-F 1024, raw left the choice" in q["markdown"])

        nan, two = math.nan, (("T", "theta"), ("Y", "theta"))
        ok("a score that is missing or no number empties a ratio: nothing is read from a part of a cell", T.pair({k: {two[0]: 1.0 + k, two[1]: 2.0} for k in range(3)}, range(3), *two)["n"] == 3
           and all(T.pair({0: {two[0]: 1.0, two[1]: 2.0}, 1: {two[0]: 1.5, two[1]: 2.0}, 2: bad}, range(3), *two)["n"] == 0 for bad in ({two[0]: 1.0}, {two[0]: nan, two[1]: 1.0}, {two[0]: nan, two[1]: nan})))

        def other(name, r):
            if name == "ours_C5_31105":
                r["digest"] = "x"
            return r
        ok("a record of another stream stops the report", refused(lambda: T.make(Path(td) / "z", made_up(Path(td) / "z", other), {}), "not the runs"))


def t_choice():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        m = made_up(out)
        f, keep = out / "selection.json", (out / "selection.json").read_text()
        r = json.loads(keep)
        ok("the choice rests on the records of the first twelve streams of every cell", len(r["records"]) == 48 and {k.split("_")[1] for k in r["records"]} == {*S.CELLS} and all(int(k[-5:]) - S.STUDY[k.split("_")[1]][0] < 12 for k in r["records"]))
        a, b = r["cells"]["C5"], r["cells"]["D5"]
        together = {k: math.exp((math.log(a["T"]["means"][k]) + math.log(b["T"]["means"][k]) + math.log(r["cells"]["M5"]["T"]["means"][k])) / 3) for k in a["T"]["means"]}
        ok("ONE is the lowest over C5, D5 and M5, without I5", r["one"]["winner"] == min(together, key=together.get) and all(abs(r["one"]["means"][k] / v - 1) < 1e-9 for k, v in together.items()))
        c = V.wanted(r, "C5")
        ok("a winner job runs T, Y, ONE, each once, and T with a fixed noise", c[-1] == c[0]._replace(fixed=0.2) and c[0].name == a["T"]["winner"].rsplit(", ", 1)[0] and a["Y"]["winner"] in [v.name for v in c] and len({v.name for v in c}) == len(c))
        r["cells"]["C5"]["T"]["winner"] = "BRPC-F 1024, raw" if a["T"]["winner"] != "BRPC-F 1024, raw" else "BRPC-F 16384, raw"
        f.write_text(json.dumps(r))
        ok("another choice than the records give is refused", refused(lambda: V.frozen(out, m), "not the choice"))
        f.write_text(keep)
        ok("no second choice once a winner job is there", refused(lambda: V.selection_job(out, m, None), "not made again"))
        r = V.score(dict(segments=[[0, 3, 0]], truth=[[1.0], [1.0], [1.0]]), dict(theta=[[1.0], [5.0], [1.0]], response=[None, 1.0, 9.0]))
        ok("a candidate's scores: raw, clipped to the box, the response on PRED", np.allclose([r["raw"], r["clipped"], r["response"]], [math.sqrt(16 / 3), math.sqrt(4 / 3), math.sqrt(5.0)]) and all(math.isnan(v) for v in V.score({}, dict(failed="x")).values()))


# ------------------------------------------------------------------------------------------------------------ specification and runner
def t_spec():
    ok("the constants of the code are the specification's", not refused(V.precheck))
    for where, name, value in ((F, "LEAST", 2e-3), (F, "BLIND", 0.1), (S, "FULL", 10), (S, "LENGTH", 0.6), (S, "TOTAL", 0.327), (X, "MARGIN", dict(P=0.9, Y=0.9)), (X, "MANY", (0.9, 1.1))):
        keep = getattr(where, name)
        setattr(where, name, value)
        try:
            ok(f"... another {name} is refused", refused(V.precheck, "constants are not those"))
        finally:
            setattr(where, name, keep)


def t_unused():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "a").mkdir()
        clean = {"a/x.py": "n = 31100\n", "a/y.json": '{"count": 31100}', "a/z.md": "seed 31100 is reserved", "figs_7000.json": "{}"}
        for f, t in clean.items():
            (root / f).write_text(t)
        r = U.used(root, ())
        ok("a count is no seed; a note is only named", not r["used"] and len(r["named"]) == 1 and r["files"] == 4)
        for f, t in {"a/b.py": "seed = 31100", "a/c.sh": "for s in range(31500, 3)", "a/d.json": '{"seed": 31599}', "a/e.json": '{"unit": ["C", 5, 31130]}', "a/C5_31100.json": "{}", "a/page31330.txt": "", "a/f_s31330.txt": ""}.items():
            (root / f).write_text(t)
            hit = bool(U.used(root, ())["used"])
            ok(f"{f}: {'a use' if f != 'a/page31330.txt' else 'no name of a run'}", hit == (f != "a/page31330.txt"))
            (root / f).unlink()
        ok("the study's own files are not looked at", {"tools/recall_several", V.SPEC, V.LAUNCHER, V.DIR} <= {*U.OWN})


def t_runner():
    ok("the study takes no settings", refused(lambda: V.launch(dict(streams="1"), True), "the study has"))
    p = V.launch({}, True)
    ok("the study: 114, 48, 1, 60 and 1 jobs, whole streams, eleven configurations", [len(V.jobs(k, p)) for k in V.PARTS] == [114, 48, 1, 60, 1] and p["batches"] == 0 and len(p["configs"]) == 11)
    first, late = V.jobs("rivals", p), V.jobs("winner", p)
    ok("no stream is in both halves; M5 has 24 held out", not {u.name for u in first.values()} & {u.name for u in late.values()} and sum(u.cell == "M5" for u in late.values()) == 24 and {len([u for u in first.values() if u.cell == c]) for c in S.CELLS} == {12})
    ok("development has no cell I", not any(u.kind == "I" for u in V.units(V.launch(dict(streams="3"), False))) and refused(lambda: V.launch(dict(streams="1", cells="I5"), False), "I5"))
    ok("development does not write into a study's folder", all(refused(lambda: V.check_launch(V.ROOT / f"figs/recall/{d}/x", False), "may not write") for d in ("s31", "s30", "s27", "s29")))
    ok("the study writes nowhere else", refused(lambda: V.check_launch("/tmp", True), "writes to"))
    keep = V.R.uncommitted
    try:
        for f in ("tools/recall_several", "tools/recall_learn", "tools/recall_multi", "tools/recall_shared", "calib", V.LAUNCHER, V.SPEC):
            V.R.uncommitted = lambda root, paths: [f" M {q}" for q in paths if q == f]
            ok(f"the study needs {f} committed", refused(lambda: V.check_launch(V.ROOT / V.DIR, True), "committed", f))
    finally:
        V.R.uncommitted = keep
    b = V.basis(dict(streams="1"), False)
    ok("in the key: this package's code but the report's, what it imports, calib", {*V.RUNS, "tools/recall_learn/filters.py", "tools/recall_multi/paper_arms.py", "tools/recall_multi/jump.py", "tools/recall_shared/streams.py", "tools/recall_static/filters.py", "calib/**/*.py"} <= {*b["code"]}
       and not {*V.SUMMARY} & {*b["code"]} and {*V.beside()} == {V.SPEC, V.LAUNCHER, *V.SUMMARY})
    ok("... and a change of code is seen", V.changed(b, dict(b, code=dict(b["code"], **{V.RUNS[1]: "0"}))) == [f"code {V.RUNS[1]}"])


def t_launch():
    """A small development launch by the launcher, stopped after the choice and resumed."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
    f = V.ROOT / V.LAUNCHER
    go = lambda **e: subprocess.run(["bash", str(f)], env={**env, **e}, capture_output=True, text=True)
    alone = lambda out, name: subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_several.run_v531", "run", name, "--out", str(out)], cwd=V.ROOT, env=env, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x"
        ok("a development launch needs both settings", "together" in go(BRPC_V531_DEV="--streams 1").stderr)
        given = dict(BRPC_V531_DEV="--streams 2 --full 1 --batches 24 --cells C5,C2 --configs 'BRPC-F 1024,C-BRPC-F 1024'", BRPC_V531_OUT=str(out), BRPC_V531_WORKERS="1")
        r = go(**given)
        log = (out / "s31_v531_run.log").read_text() if (out / "s31_v531_run.log").is_file() else r.stderr
        ok("all parts in their order, exit code 0", r.returncode == 0 and log.count(" rc=0 ") == 4 + 1 + 1 + 1 + 1 and log.index("DONE ours_C5") < log.index("DONE rivals_") < log.index("DONE selection") < log.index("DONE winner_") < log.index("DONE report"))
        stamps = lambda: {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        before, late = stamps(), "winner_C5_31001.json"
        (out / late).unlink()
        (out / "report.json").unlink()
        r = go(**given)
        now = stamps()
        ok("the same command again: what is missing is run, the choice and all else stay", r.returncode == 0 and {k for k in now if now[k] != before.get(k)} == {late, "report.json"})
        rep, j = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
        ok("the report: development, no answer without all cells", "DEVELOPMENT" in rep and "## Answers" not in rep and j["answers"] is None and "P C5" in j["contrasts"])
        words = "".join(p.read_text() for p in out.glob("*.txt")) + (out / "s31_v531_run.log").read_text()
        ok("no result in the log or in the jobs' words", not any(w in words for w in ("RMSE", "rmse", "BETTER", "UNDECIDED", "ratio", "winner is")))
        r = go(**given)
        ok("once more: nothing is run twice", r.returncode == 0 and now == stamps())
        r = go(**dict(given, BRPC_V531_DEV="--streams 2 --cells C5 --batches 24"))
        ok("other settings in the same folder are refused", r.returncode == 1 and "manifest of other runs" in r.stderr)
        ok("the choice and what it rests on are not made again", "stay" in alone(out, "selection").stderr and "stay" in alone(out, "rivals_C5_31000").stderr)
        (out / "ours_C5_31000.json").rename(out / "away")
        ok("without a record nothing goes on", "are not there yet" in alone(out, "report").stderr)
        (out / "away").rename(out / "ours_C5_31000.json")
        m = json.loads((out / "manifest.json").read_text())
        m["code"][V.RUNS[1]] = "0"
        (out / "manifest.json").write_text(json.dumps(m))
        ok("a job refuses to go on with other code", "changed since the launch" in alone(out, "report").stderr)


TESTS = (t_moves, t_walls, t_grid, t_filter, t_paths, t_store, t_kernel, t_forecast, t_look, t_memory, t_paper, t_carried, t_streams, t_error, t_audit, t_scores, t_readings, t_answers, t_report, t_choice, t_spec, t_unused, t_runner, t_launch)


def main(argv=None) -> int:
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    ok("no check asked a generator for a stream of the study", not ASKED)
    print(f"{'the named' if asked else 'all'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
