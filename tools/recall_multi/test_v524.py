"""Checks of v5.24, stage 1 (docs/notes/v524_spec.md; docs/notes/v524_derivation.md).  Run from the repository root:

    python -m tools.recall_multi.test_v524 [t_family ...]

Development seeds 9800-9899 only.  Every statement that the derivation calls exact or unbiased has a check against an exact reference: the tensor grid up to three
parameters, the factorised family above.  faults_v524.py puts faults into a copy of the package and expects these checks to fail.  The paper's code has its own checks
(test_paper_arms.py); here only its connection is checked.
BRPC_V524_SMOKE = the folder of a finished development launch of s24_v524_run.sh adds t_smoke."""
from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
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
from scipy.special import ndtr

from calib.recall.dim_screen import AddSinFamily, ThetaPF, min_sse

from . import arms as A
from . import exact as E
from . import filters as F
from . import integrals as I
from . import jump as J
from . import model as M
from . import readings as R
from . import report as P
from . import review_arms as V
from . import run_v524 as RUN
from . import scores as X
from . import streams as S

SEED = 9800
SMALL = S.Design(visits=2, length=3, unseen=3)
TINY = S.Design(regimes=2, visits=2, length=3, unseen=3)
HERE = Path(__file__).resolve().parent


def ok(what: str, holds) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {what}", flush=True)
    if not holds:
        raise AssertionError(what)


def refused(what: str, words: str, f, *a, **kw) -> None:
    """f stops by itself, with these words."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            f(*a, **kw)
    except (SystemExit, ValueError) as e:
        ok(f"refused: {what}", words in str(e))
        return
    ok(f"refused: {what}", False)


@contextlib.contextmanager
def patched(where, **values):
    old = {k: getattr(where, k) for k in values}
    for k, v in values.items():
        setattr(where, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(where, k, v)


@lru_cache(None)
def stream(family: str, d: int, seed: int = SEED, design: S.Design = SMALL) -> S.Stream:
    return S.make(family, d, seed, design)


def cut(st: S.Stream, n: int) -> S.Stream:
    """The first n batches (whole segments)."""
    return replace(st, X=st.X[:n], Y=st.Y[:n], theta=st.theta[:n], s2=st.s2[:n], order=st.order[:-(-n // st.length)])


def changed_from(st: S.Stream, t0: int) -> S.Stream:
    """Other rows and responses from batch t0 on, with the noise rule applied to them; the change points are the design's and stay."""
    rng = np.random.default_rng(5)
    X, Y, s2 = st.X.copy(), st.Y.copy(), st.s2.copy()
    for t in range(t0, len(X)):
        X[t] = st.fam.draw_x(len(X[t]), rng)
        Y[t] = st.fam.ysim(X[t], rng.uniform(0, 3, (1, st.d)))[0] + 0.3 * rng.standard_normal(len(Y[t]))
        s2[t] = S.noise_rule(st.fam, X[t], Y[t], 0.2) if st.searched else st.s2[t]
    return replace(st, X=X, Y=Y, s2=s2)


def centred(what: str, values, expected: float, se_most: float) -> None:
    """The mean is within four standard errors of the expected value, and the standard error is small enough to show a fault."""
    v = np.asarray(values, float)
    se = float(v.std(ddof=1) / math.sqrt(len(v)))
    ok(f"{what}: {v.mean():.4f} +- {se:.4f}, expected {expected:g}", abs(v.mean() - expected) <= 4 * se and se <= se_most)


def rms(a, b) -> float:
    return math.sqrt(float(((a - b) ** 2).mean()))


# ------------------------------------------------------------------------------------------------------------ model and streams
def t_family():
    rng = np.random.default_rng(1)
    for d in (1, 3, 5):
        f, g = M.Family(8, d), AddSinFamily(8, d)
        x, th = rng.random((7, 8)), np.vstack([rng.uniform(0, 3, (11, d)), np.zeros((1, d))])
        ok(f"d = {d}: the simulator is the project's, bit for bit", np.array_equal(f.ysim(x, th), g.ysim(x, th)))
        J_ = f.jacobian(x, th)
        fd = np.stack([(f.ysim(x, th + 3e-5 * e) - f.ysim(x, th - 3e-5 * e)) / 6e-5 for e in np.eye(d)], 2)          # smaller steps lose digits at theta = 0
        ok(f"d = {d}: Jacobian against differences ({np.abs(J_ - fd).max():.1e})", np.abs(J_ - fd).max() < 1e-7)
        ok(f"d = {d}: trend and parts add up to the simulator", np.abs(f.parts(x, th[:, 0])[1] + f.own_parts(x, th).sum(1) - f.ysim(x, th)).max() < 1e-12)
    f = M.Factorised(5)
    x = f.draw_x(20, rng)
    one = np.argmax(x != 0, 1)
    ok("factorised family: one input per row, every coordinate in turn", ((x != 0).sum(1) == 1).all() and np.array_equal(one, np.arange(20) % 5))
    th, v = rng.uniform(0, 3, (4, 5)), x[np.arange(20), one]
    ok("factorised family: a row's response depends on its own coordinate alone", np.abs(f.ysim(x, th) - np.sin(5 * th[:, one] * v) - 5 * v).max() < 1e-12)
    ok("factorised family: Jacobian", np.abs(f.jacobian(x, th) - np.where(one[:, None] == np.arange(5), 5 * v[:, None] * np.cos(5 * th[:, None, :] * v[:, None]), 0)).max() < 1e-12)
    st = stream("S", 3)
    like, th = M.Likelihood(st), rng.uniform(0, 3, (500, 3))
    th[0] = st.theta[4]
    direct = np.array([-((st.Y[4] - st.fam.ysim(st.X[4], v)[0]) ** 2).sum() / (2 * st.s2[4]) for v in th])
    got = like.log(4, th)
    ok(f"log L_t = -SSE_t / (2 s_t^2), float32 simulator with float64 sums: relative error {np.abs(got / direct - 1).max():.0e}", np.abs(got - direct).max() < 2e-3 and abs(got[0] - direct[0]) < 2e-4)
    sd = stream("D", 3)
    direct = np.array([-((sd.Y[4] - sd.fam.ysim(sd.X[4], v)[0]) ** 2).sum() / (2 * sd.s2[4]) for v in th])
    ok("... with the batch's own noise scale in family D", np.abs(M.Likelihood(sd).log(4, th) - direct).max() < 2e-3 and sd.s2[4] != 0.2 ** 2)
    c = th[:6]
    table = like.profiles(4, c, 16)
    mid = 3 * (np.arange(16) + 0.5) / 16
    want = np.array([[[-((st.Y[4] - st.fam.ysim(st.X[4], np.where(np.arange(3) == k, g, v))[0]) ** 2).sum() / (2 * st.s2[4]) for g in mid] for k in range(3)] for v in c])
    ok("the profile tables are log L_t with one coordinate moved", np.abs(table - want).max() < 1e-8)


def t_streams():
    full = S.Design()
    for d in (3, 5):
        s, n, u = (S.make(f, d, SEED) for f in "SNU")
        ok(f"d = {d}, S: 5 regimes x 3 visits x 10 batches of 20 rows and 8 inputs, none twice in a row, noise 0.2", s.X.shape == (150, 20, 8) and s.Y.shape == (150, 20)
           and sorted(s.order) == sorted([0, 1, 2, 3, 4] * 3) and (np.diff(s.order) != 0).all() and (s.s2 == 0.2 ** 2).all() and s.length == 10)
        ok(f"d = {d}, S: a regime has one theta, exactly the same at every return", all(np.ptp(s.theta[np.repeat(s.order, 10) == k], 0).max() == 0 for k in range(5)))
        eps = s.Y - np.array([s.fam.ysim(s.X[t], s.theta[t])[0] for t in range(150)])
        ok(f"d = {d}, S: responses from the simulator with noise sd 0.2 ({eps.std():.3f}, mean {eps.mean():+.3f})", abs(eps.std() - 0.2) < 0.012 and abs(eps.mean()) < 0.015)
        back = np.repeat(S.returns(s.order), 10)
        ok(f"d = {d}, N: S of the same seed but for theta at the returns", np.array_equal(n.X, s.X) and np.array_equal(n.order, s.order) and np.array_equal(n.theta[~back], s.theta[~back])
           and np.array_equal(n.Y[~back], s.Y[~back]))
        ok(f"d = {d}, N: every coordinate of every return is 0.10 away, inside the box", np.allclose(np.abs(n.theta - s.theta)[back], 0.10, atol=1e-12) and n.theta.min() >= 0 and n.theta.max() <= 3)
        ok(f"d = {d}, N: both signs, drawn per return and coordinate", len({tuple(v) for v in np.sign(n.theta - s.theta)[back][::10]}) > 3)
        ok(f"d = {d}, U: 15 regimes, one visit each, nothing returns", u.X.shape[0] == 150 and len(set(map(tuple, u.theta))) == 15 and not S.returns(u.order).any())
    ok("N: the sign is reversed where the shift would leave the box, and only there", np.allclose(S.shifted(np.array([0.05, 2.95, 1.0, 2.9]), np.array([-1.0, 1.0, -1.0, 1.0]), 0.1), [0.15, 2.85, 0.9, 3.0]))
    many = np.concatenate([S.sharp_regimes(5, 3, full, np.random.default_rng(k)) for k in range(200)])
    ok("sharp regimes use the whole box", many.min() < 0.02 and many.max() > 2.98 and abs(many.mean() - 1.5) < 0.1)
    near = [S.sharp_regimes(8, 1, full, np.random.default_rng(k)) for k in range(50)]
    ok("... and are 0.15 apart in the largest coordinate difference", min(np.abs(a - b).max() for v in near for i, a in enumerate(v) for b in v[:i]) >= 0.15)
    a, b = np.zeros(3), np.array([0.0, 0.0, 0.16])
    ok("one coordinate is enough to be apart", S.far(b, [a], 0.15) and not S.far(b * 0.9, [a], 0.15) and not S.far(a + 0.1, [a], 0.15))
    for d in (3, 5):
        st = stream("D", d)
        phis, ths, gaps = S.discrepant_regimes(5, st.fam, full, S.generator("D", d, SEED, 0))
        info = [st.fam.theta_star(p) for p in phis]
        ok(f"d = {d}, D: the target is the projection of each regime's truth, distinct, inside [0.2, 2.8]", all(np.array_equal(v, t) and i["gap_rel"] >= 0.2 for (v, i), t in zip(info, ths))
           and np.array_equal(st.theta[::3], ths[st.order]) and ths.min() >= 0.2 and ths.max() <= 2.8)
        t = 7
        f = st.fam.truth(st.X[t], phis[st.order[t // 3]])
        ok(f"d = {d}, D: responses from the truth, not from the simulator", np.abs(st.Y[t] - f).std() < 0.3 and rms(st.Y[t], f) < 0.35 < 10 * rms(f, st.fam.ysim(st.X[t], st.theta[t])[0]))
        ok(f"d = {d}, D: s_t^2 = max(0.2^2, min SSE_t / rows) of the batch itself", np.allclose(st.s2, [max(0.04, min_sse(AddSinFamily(8, d), x, y) / 20) for x, y in zip(st.X, st.Y)], rtol=1e-14)
           and st.s2.max() > 0.05 and st.searched == 1)
    x = np.random.default_rng(0).uniform(0, 3, (20000, 3))
    st = stream("D", 3)
    best = min(((st.Y[2] - st.fam.ysim(st.X[2], x[i:i + 1000])) ** 2).sum(1).min() for i in range(0, 20000, 1000))
    ok("... the smallest SSE is not above that of 20,000 random points", min_sse(st.fam, st.X[2], st.Y[2]) <= best * 1.0001)
    ok("the mean target of family D is that of the regimes of seeds 9700 to 9711", list(S.MEAN_SEEDS) == list(range(9700, 9712)) and all(np.abs(S.family_mean(d) - S.FAMILY_MEAN[d]).max() < 5.1e-5
                                                                                                                                      for d in (3, 5)))
    ok("a stream is a function of its name; seeds and families differ", stream("D", 3).digest == S.make("D", 3, SEED, SMALL).digest
       and len({S.make(f, 3, s, TINY).digest for f in "SDNU" for s in (SEED, SEED + 1)}) == 8)
    w = S.windows(np.array([0, 1, 0, 2, 1]), 4)
    want = dict(W0=range(0, 4), W1=[4, 5, 12, 13], W2=[8, 9, 16, 17], W3=[6, 7, 14, 15], W4=[10, 11, 18, 19], W5=range(4, 20))
    ok("windows: first segment apart, later first visits, returns, their first two batches and the rest", all(list(np.flatnonzero(w[k])) == list(v) for k, v in want.items()))
    ok("change points: the first batch of every segment but the first", list(np.flatnonzero(stream("S", 3).change)) == list(range(3, 30, 3)))


def t_draws():
    rng, lo, hi, n = np.random.default_rng(2), np.zeros(2), np.full(2, 3.0), 200000
    for at in (1.3, 0.02, 2.99):
        x = np.sort(M.move(np.full((n, 2), at), lo, hi, rng)[:, 0])
        cdf = lambda v: (ndtr((v - at) / 0.05) - ndtr((0 - at) / 0.05)) / (ndtr((3 - at) / 0.05) - ndtr((0 - at) / 0.05))
        gap = np.abs(cdf(x) - (np.arange(n) + 0.5) / n).max()
        ok(f"small motion from {at}: a normal step of 0.05 truncated to the box (largest gap of the distribution functions {gap:.4f})", gap < 1.63 / math.sqrt(n) and 0 <= x[0] and x[-1] <= 3)
    w = np.array([0.31, 0.0, 0.02, 0.47, 0.2])
    counts = np.array([np.bincount(M.systematic(w, 7, rng), minlength=5) for _ in range(40000)])
    ok("systematic ancestors: E(copies) = M w, and never more than one copy off", np.abs(counts.mean(0) - 7 * w).max() < 0.012 and (np.abs(counts - 7 * w) < 1).all())
    u = M.stratified(64, lo, hi, rng)
    ok("stratified points: one in every slice of every coordinate", all(np.array_equal(np.sort((u[:, k] / 3 * 64).astype(int)), np.arange(64)) for k in range(2)))


# ------------------------------------------------------------------------------------------------------------ exact references
def t_exact():
    for d, points in ((1, 301), (2, 121), (3, 41)):
        st = S.make("F", d, SEED, S.Design(regimes=3, visits=2, length=3))
        for words, restart in (("", None), (", restarts", st.change)):
            (a, la), (b, lb) = E.Grid(st, points).run(restart), E.Factorised(st, points).run(restart)
            ok(f"d = {d}{words}: tensor grid = mixture over the last jump, means {np.abs(a - b).max():.0e}, log evidence {np.abs(la - lb).max():.0e}", np.abs(a - b).max() < 1e-9 and
               np.abs(la - lb).max() < 1e-9)
        ok(f"d = {d}: ... and the same evidence of one batch", abs(E.Grid(st, points).jump_evidence(4) - E.Factorised(st, points).jump_evidence(4)) < 1e-9)
    st = stream("S", 3)
    g = E.Grid(st, 13)
    th = np.stack(np.meshgrid(g.x, g.x, g.x, indexing="ij"), -1).reshape(-1, 3)
    ok("the likelihood on the grid is the simulator's", np.abs(g.loglik(5).ravel() + 0.5 * ((st.Y[5] - st.fam.ysim(st.X[5], th)) ** 2).sum(1) / st.s2[5]).max() < 1e-8)
    # the recursion itself, written out on a coarse grid with the whole transition matrix
    st = S.make("S", 2, SEED, TINY)
    g = E.Grid(st, 31)
    th = np.stack(np.meshgrid(g.x, g.x, indexing="ij"), -1).reshape(-1, 2)
    c = np.where((th == 0) | (th == 3), 0.5, 1.0).prod(1)
    K = np.exp(-0.5 * ((th[:, None] - th[None]) ** 2).sum(2) / 0.05 ** 2) * c
    T, p, total = 0.98 * K / K.sum(1, keepdims=True) + 0.02 * c / c.sum(), None, []
    means, lz = g.run()
    for t in range(len(st.X)):
        q = (c / c.sum() if p is None else p @ T) * np.exp(-0.5 * ((st.Y[t] - st.fam.ysim(st.X[t], th)) ** 2).sum(1) / st.s2[t])
        total.append(math.log(q.sum()))
        p = q / q.sum()
        ok(f"batch {t}: the exact step is (0.98 K + 0.02 U) L_t", np.abs(p @ th - means[t]).max() < 1e-9 and abs(total[t] - lz[t]) < 1e-9)
    for f in "SD":
        st = cut(stream(f, 3), 9)
        a, b = E.Grid(st, 97).run()[0], E.Grid(st, 121).run()[0]
        ok(f"{f}3: 97 points per axis are enough (RMS change to 121 points {rms(a, b):.4f}, error against the target {rms(b, st.theta):.3f})", rms(a, b) < 0.03 * rms(b, st.theta))
    refused("a grid for five parameters", "at most three", E.Grid, stream("S", 5))
    refused("the factorised filter on another family", "factorised family only", E.Factorised, stream("S", 3))


# ------------------------------------------------------------------------------------------------------------ jump sample
def one_batch(d: int) -> tuple:
    """(stream, batch, log B_t, posterior mean of U L_t): tensor grid at d = 2, product form at d = 5."""
    st = S.make("S" if d == 2 else "F", d, SEED, TINY)
    ref = E.Grid(st, 401) if d == 2 else E.Factorised(st, 2401)
    return st, 4, ref.jump_evidence(4), ref.run(restart=np.ones(len(st.X), bool))[0][4]


def t_jump(reps: int = 250):
    for d in (2, 5):
        st, t, log_b, mean = one_batch(d)
        rng = np.random.default_rng(3)
        wrong = [np.clip(st.theta[t] + s * 0.45 + 0.02 * rng.standard_normal((256, d)), 0, 3) for s in (-1, 1)]
        for words, n, se, draw in (("profile mixture", 512, 0.01, lambda like, g: J.guided(like, t, 512, g)),
                                   ("Student mixture", 512, 0.02, lambda like, g: J.guided(like, t, 512, g, "student")),
                                   ("profile mixture with stored clouds in its proposal", 512, 0.01, lambda like, g: J.guided(like, t, 512, g, clouds=wrong)),
                                   ("blind", 4096, 0.03, lambda like, g: J.blind(like, t, 4096, g)))[:4 if d == 2 else 3]:
            like, got = M.Likelihood(st), [draw(M.Likelihood(st), np.random.default_rng([9, r])) for r in range(reps)]
            v = [np.exp(s.logv - log_b) for s in got]
            ok(f"d = {d}, {words}: {n} points", all(len(s.theta) == len(s.logv) == n for s in got))
            centred(f"d = {d}, {words}: E(sum v_j) / B_t", [q.sum() for q in v], 1.0, se)
            for k in (0, d - 1):
                centred(f"d = {d}, {words}: E(sum v_j theta_j{k}) / B_t - posterior mean", [(q * (s.theta[:, k] - mean[k])).sum() for q, s in zip(v, got)], 0.0, se)
    st, t, _, _ = one_batch(2)
    weak = replace(st, s2=np.full(len(st.X), 40.0))
    log_b, at = E.Grid(weak, 401).jump_evidence(t), np.random.default_rng(3).uniform(0, 3, (2, 256, 2))
    for words, kind, clouds in (("profile mixture", "profile", None), ("Student mixture", "student", None), ("profile mixture with stored clouds in its proposal", "profile", list(at))):
        v = [math.exp(J.guided(M.Likelihood(weak), t, 512, np.random.default_rng([9, r]), kind, clouds).log_evidence - log_b) for r in range(reps)]
        centred(f"a batch that says little (the uniform part and the box matter), {words}: E(sum v_j) / B_t", v, 1.0, 0.01)
    # the densities themselves integrate to one and are those of the draws
    st = S.make("S", 2, SEED, TINY)
    like, rng = M.Likelihood(st), np.random.default_rng(4)
    c, cov, w = J.explore(like, 4, rng, 256, 64)
    ok("explorer: distinct end points in the box, weights that add up", len(c) == len(np.unique(np.round(c / 0.03), axis=0)) and c.min() >= 0 and c.max() <= 3 and abs(w.sum() - 1) < 1e-12)
    ok("... one of them is the smallest SSE", abs(-2 * like.log(4, c).max() * st.s2[4] - min_sse(st.fam, st.X[4], st.Y[4])) < 0.01 * min_sse(st.fam, st.X[4], st.Y[4]))
    q = J.Profile(like, 4, c, w)
    mid = 3 * (np.arange(128) + 0.5) / 128
    grid = np.stack(np.meshgrid(mid, mid, indexing="ij"), -1).reshape(-1, 2)
    dens = np.exp(q.log_density(grid))
    ok("profile mixture: its density integrates to one", abs(dens.sum() * (3 / 128) ** 2 - 1) < 1e-10)
    x = q.draw(200000, rng)
    cell = np.minimum((x / 3 * 16).astype(int), 15)
    have, want = np.bincount(cell[:, 0] * 16 + cell[:, 1], minlength=256) / len(x), dens.reshape(16, 8, 16, 8).sum((1, 3)).ravel() * (3 / 128) ** 2
    ok(f"... and is the density of its draws (total variation {0.5 * np.abs(have - want).sum():.4f} on 256 cells)", 0.5 * np.abs(have - want).sum() < 0.01)
    s = J.Student(c, cov, w)
    fine = 40 * (np.arange(2000) + 0.5) / 2000 - 18.5
    total = sum(np.exp(s.log_density(np.stack([np.full(2000, a), fine], 1))).sum() for a in fine) * (40 / 2000) ** 2
    ok(f"Student mixture: its density integrates to one ({total:.4f})", abs(total - 1) < 0.01)
    y = s.draw(200000, rng)
    box = (y > 0).all(1) & (y < 3).all(1)
    cell = np.minimum((y[box] / 3 * 8).astype(int), 7)
    have, fine = np.bincount(cell[:, 0] * 8 + cell[:, 1], minlength=64) / len(y), 3 * (np.arange(512) + 0.5) / 512
    want = np.exp(s.log_density(np.stack(np.meshgrid(fine, fine, indexing="ij"), -1).reshape(-1, 2))).reshape(8, 64, 8, 64).sum((1, 3)).ravel() * (3 / 512) ** 2
    ok(f"... and is the density of its draws (total variation {0.5 * np.abs(have - want).sum():.4f})", 0.5 * np.abs(have - want).sum() < 0.012)


def t_integrals():
    """The reference of the gate against integrals that are known, then the jump sample at five parameters in the study's own families, where no exact filter exists, against it."""
    st = stream("F", 5)
    for t in (2, 7):
        g, ref = E.Factorised(st), I.reference(st, t, np.random.default_rng([21, t]), 500000)
        l = g.loglik(t)
        p = g.u1 * np.exp(l - l.max(1, keepdims=True))
        exact, se = (p @ g.x) / p.sum(1), ref["relative_se"]
        ok(f"factorised family, batch {t}: the reference is the known integral, {ref['log_integral'] - g.jump_evidence(t):+.4f} in the log, standard error {se[0]:.4f}; and so are its means",
           abs(ref["log_integral"] - g.jump_evidence(t)) < 4 * se[0] and se.max() < 0.005 and (np.abs(ref["mean"] / exact - 1) < 4 * se[1:] + 4 * se[0]).all())
    for f in "SD":
        st = stream(f, 5)
        for t in (4, 10):
            ref = I.reference(st, t, np.random.default_rng([11, t]), 1000000)
            ok(f"{f}5, batch {t}: the reference has relative standard errors up to {ref['relative_se'].max():.4f} ({ref['components']} components)", ref["relative_se"].max() < 0.005)
            clouds = [np.clip(st.theta[t] + 0.5 * k + 0.02 * np.random.default_rng(3).standard_normal((256, 5)), 0, 3) for k in (-1, 1)]
            for words, n, runs, kind, c in (("profile mixture", 512, 250, "profile", None), ("profile mixture with stored clouds", 512, 250, "profile", clouds), ("Student mixture", 2048, 40, "student", None)):
                q = I.repeated(st, t, ref, n, runs, kind, c, 1)
                z = np.abs(q["ratio"] - 1) / np.hypot(q["se"], ref["relative_se"])
                ok(f"{f}5, batch {t}, {words}: int U L_t {q['ratio'][0]:.4f} +- {q['se'][0]:.4f} of the reference, int theta U L_t {', '.join(f'{v:.4f}' for v in q['ratio'][1:])}",
                   z.max() < 4 and q["se"].max() < 0.02)


# ------------------------------------------------------------------------------------------------------------ the filter
def two_segments(seed: int = SEED) -> S.Stream:
    """Six batches of two parameters, eight rows each, a change after the third."""
    return cut(S.make("S", 2, seed, replace(TINY, rows=8)), 6)


def clouds_of(st: S.Stream) -> list:
    """A frozen archive of the right size, given from the start: one cloud on the second regime, one elsewhere."""
    rng = np.random.default_rng(6)
    return [np.clip(m + 0.06 * rng.standard_normal((256, st.d)), 0, 3) for m in (st.theta[4], 3 - st.theta[4])]


def t_evidence(reps: int = 1000):
    """The product evidence is unbiased: flat model with every proposal, memory as proposal, and memory as prior GIVEN a frozen archive."""
    st = two_segments()
    g, small = E.Grid(st, 241), dict(stay=512, jump=256, start=512)
    flat, clouds = g.run()[1].sum(), clouds_of(st)
    law = g.cloud_law(clouds)
    prior = g.run(jump=lambda t: 0.5 * g.u + 0.5 * law)
    given, only_wrong = [clouds] * len(st.X), [clouds[1:]] * len(st.X)
    wrong_law = g.cloud_law(clouds[1:])
    halved = g.run(jump=lambda t: 0.5 * g.u + 0.5 * wrong_law)[1].sum()
    ok(f"the two models differ on this stream (log evidence {flat:.2f} flat, {prior[1].sum():.2f} with the archive as prior)", prior[1].sum() - flat > 0.5)
    for words, a, archive, want in (("guided, no memory", F.Settings(**small), None, flat), ("Student mixture", F.Settings(**small, proposal="student"), None, flat),
                                    ("half of the particles blind", F.Settings(stay=4096, jump=4096, start=8192, proposal="blind"), None, flat),
                                    ("memory as proposal: the flat model's evidence", F.Settings(**small, memory="proposal"), given, flat),
                                    ("memory as prior, frozen archive: that model's evidence", F.Settings(**small, memory="prior"), given, prior[1].sum()),
                                    ("memory as prior, only a wrong regime in the archive", F.Settings(**small, memory="prior"), only_wrong, halved)):
        centred(f"{words}: E(Z) / Z over a stream with a change", [math.exp(F.run(st, a, r, archive).lz.sum() - want) for r in range(reps)], 1.0, 0.015)
    restart = g.run(restart=st.change)[1].sum()
    centred("restart at the given change: E(Z) / Z", [math.exp(F.run(st, F.Settings(**small, restart="prior"), r).lz.sum() - restart) for r in range(reps)], 1.0, 0.015)
    big = dict(stay=16384, jump=4096, start=16384)
    for words, a, archive, want in (("flat", F.Settings(**big), None, g.run()[0]), ("memory as proposal", F.Settings(**big, memory="proposal"), given, g.run()[0]),
                                    ("memory as prior, frozen archive", F.Settings(**big, memory="prior"), given, prior[0]), ("restart", F.Settings(**big, restart="prior"), None, g.run(st.change)[0])):
        got = F.run(st, a, 0, archive).mean
        ok(f"{words}: many particles give the exact means of that model (RMS {rms(got, want):.4f})", rms(got, want) < 0.004)
    ok(f"... and the two models' means differ (RMS {rms(prior[0], g.run()[0]):.3f})", rms(prior[0], g.run()[0]) > 0.01)


def t_halved():
    """16 times the stay particles and 8 times the jump points at least halve the distance to the exact filter: families D (weak batches) and F (five parameters).
    Sixteen repetitions in D: in D3_9802 one batch has a second mode that few particles find, a single large run there is up to 0.1 away, and one per stream decides nothing."""
    for f, d, ref, reps in (("D", 3, E.Grid, 16), ("F", 5, E.Factorised, 4)):
        for a in ("G0", "GP"):
            small, large, err = [], [], []
            for seed in (SEED + 1, SEED + 2, SEED + 3):
                st = stream(f, d, seed)
                exact, lz = ref(st).run()
                one = A.settings(a, st)
                small += [rms(F.run(st, one, r).mean, exact) ** 2 for r in range(reps)]
                large += [rms(F.run(st, one.larger(), r).mean, exact) ** 2 for r in range(reps)]
                err.append(rms(exact, st.theta) ** 2)
            s, l, e = (math.sqrt(np.mean(v)) for v in (small, large, err))
            ok(f"{f}{d} {a}: distance to the exact mean {s:.4f}, {l:.4f} with the larger run (ratio {l / s:.2f}); the exact error is {e:.3f}", l <= 0.5 * s and s <= 0.25 * e)
    one = F.Settings().larger()
    ok("the larger run: 16 times the stay particles, 8 times every jump sample, random numbers of its own", (one.stay, one.jump, one.start, one.size) == (65536, 4096, 32768, 16))


def t_budgets():
    """Amendment 2: which arms run at which particle numbers."""
    two = A.settings("G0x4", stream("S", 5))
    ok("the larger budget: 16,384 stay particles, 2,048 jump points, a start of 16,384, random numbers of its own", two == F.Settings(stay=16384, jump=2048, start=16384, size=4))
    ok("... every arm of the readings at d = 5 has it, with its own model and nothing else changed", all(A.settings(f"{a}x4", stream(f, 5)) == replace(A.settings(a, stream(f, 5)), stay=v, jump=j_, start=v0,
       size=4) for f in "SU" for a, v, j_, v0 in (("GP", 16384, 2048, 16384), ("GM", 16384, 2048, 16384), ("R2", 16384, 2048, 16384), ("R3", 16384, 2048, 16384), ("B", 12288, 12288, 24576),
                                                  ("GS", 16384, 2048, 16384), ("G0+", 16384 + 256 * (3 if f == "U" else 5), 2048, 16384))))
    want = {"X", "B", "G0", "G0+", "GP", "GM", "R2", "R3"}
    ok("which arms run where: both budgets at d = 5, one at d = 3; the review's code and the Student mixtures have one size", all(set(A.of_cell(c)) == want for c in ("S3", "D3", "N3", "U3")) and all(
        set(A.of_cell(c)) == want | {f"{a}x4" for a in want} for c in ("N5", "U5")) and all(set(A.of_cell(c)) == want | {f"{a}x4" for a in want} | {"GS", "GSx4", "R1", "V1", "V2", "G0t", "GMt"}
                                                                                       for c in ("S5", "D5")) and A.of_cell("F5") == ("G0", "G0x4"))


def samples(st, a: F.Settings, rep: int = 0) -> tuple:
    """(run, [(batch, points) of every guided sample it used])."""
    used = []

    def spy(like, t, n, rng, *x, **kw):
        s = J.guided(like, t, n, rng, *x, **kw)
        used.append((t, s.theta, s.logv))
        return s
    with patched(F, guided=spy):
        return F.run(st, a, rep), used


def t_shared():
    """The jump sample has a generator of its own, indexed by stream, repetition, batch and proposal."""
    st = stream("S", 3)
    runs = {k: samples(st, A.settings(k, st)) for k in ("G0", "G0+", "GP", "GM", "R2", "R3")}
    same = lambda a, b: all(np.array_equal(p, q) for p, q in zip(a[1:], b[1:]))
    base, T = {u[0]: u for u in runs["G0"][1]}, len(st.X)
    ok("G0 draws one sample per batch", sorted(base) == list(range(T)) == [u[0] for u in runs["G0"][1]])
    for k in ("G0+", "GM"):
        ok(f"{k} has G0's jump sample in every batch, points and weights", len(runs[k][1]) == T and all(same(u, base[u[0]]) for u in runs[k][1]))
    first = int(np.flatnonzero(runs["GP"][0].stored)[0])
    ok(f"GP has it while nothing is stored (to batch {first}) and draws its own afterwards", all(same(u, base[u[0]]) == (u[0] <= first) for u in runs["GP"][1]))
    ok("... and GP and GM are G0 number for number until then", all(np.array_equal(runs[k][0].mean[:first + 1], runs["G0"][0].mean[:first + 1]) for k in ("GP", "GM"))
       and runs["GM"][0].stored[first] and not np.array_equal(runs["GM"][0].mean[first + 1], runs["G0"][0].mean[first + 1]))
    ok("R2 has it except at the changes, where it draws a start of 4,096 points", all(same(u, base[u[0]]) == (not st.change[u[0]]) and len(u[1]) == (4096 if st.change[u[0]] or not u[0] else 512)
                                                                                     for u in runs["R2"][1]))
    r2 = {u[0]: u for u in runs["R2"][1]}
    ok("R3 starts a first visit with R2's sample and draws none at a return", all(same(u, r2[u[0]]) for u in runs["R3"][1]) and
       {u[0] for u in runs["R3"][1]} == set(range(T)) - {3 * i for i in np.flatnonzero(S.returns(st.order))})
    other = {u[0]: u for u in samples(st, A.G0, 1)[1]}
    ok("the other repetition has other samples", not any(same(other[t], base[t]) for t in base))
    twice = samples(st, A.G0)
    ok("the same call gives the same run", np.array_equal(twice[0].mean, runs["G0"][0].mean) and np.array_equal(twice[0].lz, runs["G0"][0].lz))
    keys = {tuple(np.random.default_rng([S.TAG + 1, S.LETTERS.index(f), d, s, r, z, t, p]).integers(1 << 62, size=2)) for f in "SD" for d in (3, 5) for s in (9800, 9801) for r in (0, 1)
            for z in (1, 4, 16) for t in (0, 1) for p in range(8)}
    ok("generators differ in every index", len(keys) == 2 ** 5 * 3 * 8 and np.array_equal(F.generator(st, 1, 16, 4, 2).random(3), np.random.default_rng([S.TAG + 1, 0, 3, SEED, 1, 16, 4, 2]).random(3)))


def t_memory():
    st = stream("S", 3)
    for k in ("GP", "GM"):
        r = F.run(st, A.settings(k, st))
        s, a = np.flatnonzero(r.stored), r.archives
        ok(f"{k}: stores exactly where the jump part takes more than half", np.array_equal(r.stored[1:], r.jump_mass[1:] > 0.5) and not r.stored[0] and len(s) >= 8)
        ok(f"{k}: a cloud serves from the next batch on", all(not any(np.array_equal(c, a[t + 1][-1]) for c in a[t]) for t in s if t + 1 < len(a)) and
           all(len(a[t + 1]) == len(a[t]) for t in range(len(a) - 1) if t not in s) and a[0] == a[int(s[0])] == [])
        ok(f"{k}: 256 atoms of the posterior BEFORE the batch: the cloud sits on the old regime", all(
            len(a[t + 1][-1]) == 256 and np.abs(a[t + 1][-1].mean(0) - st.theta[t - 1]).max() < 0.12 < np.abs(st.theta[t] - st.theta[t - 1]).max() for t in s if t + 1 < len(a)))
        ok(f"{k}: one cloud per regime at the end", len(a[-1]) == 5)
    c = lambda v: np.full((256, 2), float(v))
    ok("a new cloud replaces those within 0.15 of its mean, the largest coordinate difference", [x[0, 0] for x in F.store([c(0.5), c(1.0), c(1.2), c(1.5)], c(1.1))] == [0.5, 1.5, 1.1]
       and len(F.store([np.tile([1.0, 1.0], (256, 1))], np.tile([1.0, 1.2], (256, 1)))) == 2)
    many = []
    for v in range(40):
        many = F.store(many, c(v))
    ok("at most 24 clouds, the oldest go", [x[0, 0] for x in many] == list(range(16, 40)))
    given = [clouds_of(st)] * len(st.X)
    r = F.run(st, A.settings("GM", st), 0, given)
    ok("with a given archive nothing is stored", not r.stored.any() and all(len(a) == 2 and a[0] is given[0][0] for a in r.archives))
    donor = stream("S", 3, SEED + 1)
    gs, own = A.particle(st, "GS", 0, donor), F.run(donor, A.settings("GM", donor))
    ok("GS: at every batch the archive GM had there on the other stream, never its own", all(len(a) == len(b) and all(np.array_equal(p, q) for p, q in zip(a, b)) for a, b in zip(gs.archives, own.archives))
       and not gs.stored.any() and len(gs.archives[-1]) > 0)
    s5, d5 = stream("S", 5), stream("S", 5, SEED + 1)
    gs, own = A.particle(s5, "GSx4", 0, d5), F.run(d5, A.settings("GMx4", d5))
    ok("... and at the larger budget that of GM's run with the larger budget", all(len(a) == len(b) and all(np.array_equal(p, q) for p, q in zip(a, b)) for a, b in zip(gs.archives, own.archives)) and len(
        gs.archives[-1]) > 0 and np.array_equal(gs.mean, F.run(s5, replace(A.G0_LARGER, memory="prior"), 0, own.archives).mean))
    w = A.stored_where(st, replace(r, stored=np.isin(np.arange(30), [3, 6, 7]), archives=[[1, 2]] * 30))
    ok("storing diagnostics: at the first batch of a segment, elsewhere, changes without a store", w == dict(at_changes=2, elsewhere=1, missed=7, clouds=2))


def t_restarts():
    st = stream("S", 5)
    g0, r2, r3 = (F.run(st, A.settings(k, st)) for k in ("G0", "R2", "R3"))
    ok("R2 and R3 are G0 in the first segment and forget at a change", all(np.array_equal(r.mean[:3], g0.mean[:3]) and np.isnan(r.jump_mass[st.change]).all() for r in (r2, r3)))
    alone = replace(st, X=st.X[3:6], Y=st.Y[3:6], theta=st.theta[3:6], s2=st.s2[3:6], order=st.order[1:2])
    other = replace(st, X=np.concatenate([st.X[6:9], st.X[3:]]), Y=np.concatenate([st.Y[6:9], st.Y[3:]]))
    ok("R2 after a change does not depend on what was before", np.array_equal(F.run(other, A.settings("R2", st)).mean[3:], r2.mean[3:]) and len(alone.X) == 3)
    back = np.flatnonzero(S.returns(st.order)) * 3
    ok("R3 at a return starts from the regime's own last posterior: better than R2, within the small motion of theta", rms(r3.mean[back], st.theta[back]) < min(0.06, 0.8 * rms(r2.mean[back], st.theta[back])))
    first = [3 * i for i in range(1, len(st.order)) if not S.returns(st.order)[i]]
    ok("... and at a first visit it is R2", np.array_equal(r3.mean[first], r2.mean[first]) and len(first) > 0)
    moves, drawn = [], []
    with patched(F, move=lambda *x: moves.append(len(x[0])) or M.move(*x), systematic=lambda w, n, g: drawn.append((len(w), n)) or M.systematic(w, n, g)):
        F.run(st, A.settings("R3", st))
    ok("... from 256 atoms drawn up to 4,096 and moved once", drawn.count((256, 4096)) == len(back) and moves == [4096] * (len(st.X) - 1 - len(first)))
    u = stream("U", 3)
    ok("where nothing returns R3 is R2 number for number", np.array_equal(F.run(u, A.settings("R3", u)).mean, F.run(u, A.settings("R2", u)).mean))


def t_look():
    """No arm looks ahead: other data from batch t0 on change nothing before it."""
    t0 = 19
    for f, d in (("S", 5), ("D", 5), ("S", 3)):
        st = stream(f, d)
        other, donor = changed_from(st, t0), stream(f, d, SEED + 1)
        ok(f"{f}{d}: the noise scale of an earlier batch does not move", np.array_equal(other.s2[:t0], st.s2[:t0]) and (f != "D" or not np.array_equal(other.s2, st.s2)))
        for a in A.of_cell(st.cell):
            p, q = (A.particle(s, a, 0, changed_from(donor, t0) if a == "GS" and s is other else donor) for s in (st, other))
            same = all(np.array_equal(getattr(p, k)[:t0], getattr(q, k)[:t0], equal_nan=k != "stored") for k in ("mean", "lz", "jump_mass", "stored", "n"))
            ok(f"{f}{d} {a}", same and not np.array_equal(p.mean[t0:], q.mean[t0:]))
        if d == 3:
            p, q = (E.Grid(s, 41).run(s.change) for s in (st, other))
            ok("the exact filter", np.array_equal(p[0][:t0], q[0][:t0]) and not np.array_equal(p[0], q[0]))
    st = stream("D", 5)
    for k in ("P2-C-BRPC-F", "P2-B-BRPC-F", "P2-B-BRPC-E", "PT-BRPC-F"):
        p, q = (A.paper_record(s, k) for s in (cut(st, 21), cut(changed_from(st, t0), 21)))
        ok(f"the paper's {k}", all(np.array_equal(p[n][:, :t0], q[n][:, :t0]) for n in ("mean", "normalised")) and not np.array_equal(p["mean"], q["mean"]))


def t_cost():
    """The numbers of the specification's cost paragraph, per ordinary batch."""
    for f, d, general in (("S", 5, 40960), ("D", 3, 24576)):
        st = stream(f, d)
        k, plain, c = list(M.Likelihood.COSTS), ~st.change & (np.arange(len(st.X)) > 0), {}
        for a in ("X", "B", "G0", "G0+", "GP", "GM", "R2"):
            r = A.particle(st, a, 0)
            c[a] = {q: r.n[plain, i] for i, q in enumerate(k)}
            if a == "GM":
                clouds = np.array([len(v) for v in r.archives])[plain]
        ok(f"{f}{d}: G0 4,864 forward calls (256 + 512 + 4,096), 832 Jacobian calls", (c["G0"]["forward"] == 256 + 512 + 4096).all() and (c["G0"]["jacobian"] == 64 * 13).all()
           and A.planned_cost("G0") == dict(forward=4864, jacobian=832))
        ok(f"{f}{d}: ... 128 table rows, at most 64 centres, up to {general} calls without additive structure", (c["G0"]["rows"] == 128).all() and (c["G0"]["centres"] <= 64).all()
           and np.array_equal(c["G0"]["general"], c["G0"]["centres"] * d * 128) and 64 * d * 128 == general)
        ok(f"{f}{d}: GM adds 256 per stored cloud and is charged G0's whole jump sample", np.array_equal(c["GM"]["forward"], 4864 + 256 * clouds) and clouds.max() == (5 if f == "S" else 2)
           and all(np.array_equal(c["GM"][q], c["G0"][q]) for q in k[1:]))
        ok(f"{f}{d}: G0+ has 5 x 256 more; GP the clouds as further centres", (c["G0+"]["forward"] == 4864 + 1280).all() and (c["GP"]["forward"] == 4864).all() and (c["GP"]["centres"] <= 64 + 5).all()
           and c["GP"]["centres"].sum() > c["G0"]["centres"].sum())
        ok(f"{f}{d}: X and B 8,192, nothing else", all((c[a]["forward"] == 8192).all() and not any(c[a][q].any() for q in k[1:5]) for a in ("X", "B")))
        ok(f"{f}{d}: the noise rule's search is counted for every arm in family D alone", all((c[a]["search"] == (f == "D")).all() for a in c))
        starts = A.particle(st, "R2", 0).n[st.change]
        ok(f"{f}{d}: a restart costs the search and 4,096 points", (starts[:, 0] == 256 + 4096).all())
    s5 = stream("S", 5)
    c = {a: A.particle(s5, a, 0) for a in ("Xx4", "Bx4", "G0x4", "G0+x4", "GMx4")}
    plain, at = ~s5.change & (np.arange(len(s5.X)) > 0), lambda a: c[a].n[plain, 0]
    clouds = np.array([len(v) for v in c["GMx4"].archives])[plain]
    ok("the larger budget: G0 18,688 forward calls (256 + 2,048 + 16,384), GM 256 more per cloud, G0+ 5 x 256 more, X and B 24,576", (at("G0x4") == 256 + 2048 + 16384).all() and np.array_equal(
        at("GMx4"), 18688 + 256 * clouds) and clouds.max() == 5 and (at("G0+x4") == 18688 + 1280).all() and all((at(a) == 24576).all() for a in ("Xx4", "Bx4")) and (c["G0x4"].n[plain, 1] == 832).all())
    ok("X and B at both budgets: the first multiple of 4,096 that is not less than GM's evaluations with five clouds (U: fifteen), a Jacobian call counted as two", [
        math.ceil((g + 256 * k + 2 * 832) / 4096) * 4096 for g in (4864, 18688) for k in (5, 15)] == [A.BLIND, A.BLIND_UNSEEN, A.BLIND_LARGER, A.BLIND_LARGER])
    ok("X at the larger budget has random numbers of its own", not np.array_equal(c["Xx4"].mean, A.existing(s5, 0).mean) and np.array_equal(c["Xx4"].mean, A.existing(s5, 0, "x4").mean))
    u = stream("U", 3)
    ok("family U: X and B 12,288 particles, G0+ 256 per regime of the family", all((A.particle(u, a, 0).n[:, 0] == 12288).all() for a in ("X", "B")) and A.settings("G0+", u).stay == 4096 + 3 * 256
       and A.settings("G0+", S.make("U", 3, SEED)).stay == 4096 + 15 * 256)
    one = F.run(st, A.G0)
    r = A.record(st, [one])
    ok("a record holds the mean over the batches after segment 1, and the search's time in the total", np.allclose(r["cost"][0], one.n[3:].mean(0)) and st.search_seconds > 0
       and r["seconds"][0] == one.seconds + st.search_seconds)


# ------------------------------------------------------------------------------------------------------------ the other arms
REVIEW_CODE = "1d8ed13e6d02bbf0ee81de80979772b068b0b6c5eb4f505e75d82da5b8805694"


def t_others():
    text = (HERE / "review_arms.py").read_text(encoding="utf-8")
    body = text.split("# ---- the review's code begins\n")[1].split("# ---- the review's code ends\n")[0]
    ok("the review's code is the copy taken from it, unchanged", hashlib.sha256(body.encode()).hexdigest() == REVIEW_CODE)
    ok("its arms: R1 restarts at the given changes, V1 memory with a trigger birth, V2 with a small birth; 2,048 particles", V.ARMS == dict(R1="reset+birth", V1="memory+birth:0.5", V2="memory+sbirth:0.5")
       and V.PARTICLES == 2048 and V.Q == M.Q * 3 and V.H == M.H)
    st = stream("D", 5)
    a = A.review(st, "V1", 0)
    with patched(V, NOISE=0.7):
        b = A.review(st, "V1", 0)
    ok("the constant NOISE cancels in the trigger", np.array_equal(a.mean, b.mean))
    r1 = A.review(st, "R1", 0)
    other = replace(st, X=np.concatenate([st.X[3:6], st.X[3:]]), Y=np.concatenate([st.Y[3:6], st.Y[3:]]))
    ok("R1 has the change points, V1 and V2 have not", all(k in ast.dump(ast.parse(text)) for k in ("reset+birth",)) and rms(r1.mean[3:], A.review(other, "R1", 0).mean[3:]) < 1.0
       and np.array_equal(A.review(replace(st, order=st.order[::-1].copy()), "V1", 0).mean, a.mean))
    ok("X, B, R1, V1 and V2 differ between the repetitions", all(not np.array_equal(A.particle(st, k, 0).mean, A.particle(st, k, 1).mean) for k in ("X", "B", "R1", "V1", "V2")))
    # X is the existing filter: its own function gives the same last posterior
    for f, d in (("S", 3), ("D", 5)):
        st = stream(f, d)
        pf = ThetaPF(st.fam, 0.2, M=8192, seed=(S.TAG + 2, S.LETTERS.index(f), d, SEED, 0))
        for x, y, s2 in zip(st.X, st.Y, st.s2):
            pf.add_batch(x, y, s2 * len(y))
        th, w, _ = pf.filter_from(pf._start(pf.rng, pf.M), 0, len(st.X) - 1, pf.rng)
        ok(f"{f}{d} X: ThetaPF's own filter, coordinate jumps, 8,192 particles", np.abs(w @ th - A.existing(st, 0).mean[-1]).max() < 1e-9 and pf.h == 0.02)
    st = two_segments()
    b = replace(A.settings("B", stream("S", 3)), stay=1024, jump=1024, start=2048)
    jumps = []
    with patched(F, blind=lambda like, t, n, rng: jumps.append((t, n)) or J.blind(like, t, n, rng)):
        r = F.run(st, b)
    ok("B: half of the particles redrawn uniformly in every batch, weights h L / M_b", jumps == [(0, 2048)] + [(t, 1024) for t in range(1, 6)])
    ok("B is the plain filter of the joint-jump model", rms(np.mean([F.run(st, b, k).mean for k in range(8)], 0), E.Grid(st, 241).run()[0]) < 0.02)


def t_paper():
    from . import paper_arms as Q
    ok("configurations 1 and 2: six methods with noise 0.2 and with ours, 1,024 particles; two with true restarts, two with the constant hazard", len(A.PUBLISHED) == 12 and
       set(A.PUBLISHED) == {f"{p}-{m}" for p in ("P1", "P2") for m in A.METHODS} and [k for k in A.PAPER if k[:3] in ("PT-", "PH-")] == ["PT-BRPC-E", "PT-BRPC-F", "PH-B-BRPC-E", "PH-B-BRPC-F"]
       and all(v[3] == 1024 for k, v in A.PAPER.items() if k[:2] not in ("P3", "P4") and k[:3] not in ("PT3", "PT4")))
    for i, n in ((3, 8192), (4, 16384)):
        ok(f"configuration {i}: {n:,} particles, matched noise; BRPC-F, B-BRPC-F, C-BRPC-F, B-BRPC-E, C-BRPC-E and the oracle BRPC-F", {k: v for k, v in A.PAPER.items() if v[3] == n} == {
            **{f"P{i}-{m}": (m, "matched", None, n) for m in ("BRPC-F", "B-BRPC-F", "C-BRPC-F", "B-BRPC-E", "C-BRPC-E")}, f"PT{i}-BRPC-F": ("BRPC-F true", "matched", None, n)} and len(A.PAPER) == 28)
    ok("P* is chosen among configurations 1 to 4 and the constant hazard: every arm that is not given the change points, and no other", set(A.CONTEST) == {
        k for k, v in A.PAPER.items() if not v[0].endswith(" true")} == set(A.PAPER) - {"PT-BRPC-E", "PT-BRPC-F", "PT3-BRPC-F", "PT4-BRPC-F"} and len(A.CONTEST) == 24)
    ok("... those with 1,024 particles are configurations 1 and 2 and the constant hazard", set(A.SMALL) == set(A.PUBLISHED) | {"PH-B-BRPC-E", "PH-B-BRPC-F"} and len(A.SMALL) == 14)
    runs = {c: A.paper_runs(c) for c in ("S5", "D5")}
    ok("runs per stream: 21 in S, 26 in D; plain BRPC-E is read from BRPC-F, and in S configuration 2 from 1", [len(set(v.values())) for v in runs.values()] == [21, 26]
       and runs["D5"]["P2-BRPC-E"] == "P2-BRPC-F" and runs["S5"]["P2-BRPC-E"] == runs["S5"]["P1-BRPC-E"] == "P1-BRPC-F" and runs["S5"]["P2-C-BRPC-F"] == "P1-C-BRPC-F"
       and all(runs["D5"][k] == k for k in A.PAPER if k not in ("P1-BRPC-E", "P2-BRPC-E")) and all(runs[c][k] == k for c in runs for k in A.PAPER if k[:2] in ("P3", "P4", "PT", "PH")))
    asked = []

    def spy(method, config, data, seed):
        asked.append((method, config, data, seed))
        return Q_run(method, config, data, seed)
    Q_run = Q.run
    st = cut(stream("D", 5), 9)
    with patched(Q, run=spy):
        rec = {k: A.paper_record(st, k) for k in ("P1-C-BRPC-F", "P2-C-BRPC-F", "PT-BRPC-F", "PH-B-BRPC-F", "P3-BRPC-F", "PT3-BRPC-F", "P4-BRPC-F", "PT4-BRPC-F")}
    m, c, data, seed = zip(*asked)
    ok("the methods asked for", m == ("C-BRPC-F", "C-BRPC-F", "BRPC-F true", "B-BRPC-F", "BRPC-F", "BRPC-F true", "BRPC-F", "BRPC-F true"))
    ok("1,024 particles, 8,192 in configuration 3, 16,384 in configuration 4", [v.particles for v in c] == [1024] * 4 + [8192] * 2 + [16384] * 2 and [
        rec[k]["calls"] / rec["P1-C-BRPC-F"]["calls"] for k in ("P3-BRPC-F", "PT3-BRPC-F", "P4-BRPC-F", "PT4-BRPC-F")] == [8, 8, 16, 16])
    ok("noise: 0.2, then our own s_t of every batch", c[0].noise == 0.2 and all(np.array_equal(v.noise, np.sqrt(st.s2)) for v in c[1:]) and np.ptp(st.s2) > 0)
    ok("hazard 0.02 in the arms with the constant hazard alone; everything else as published", [v.hazard for v in c] == [None, None, None, 0.02, None, None, None, None] and all(
        replace(v, noise=0.05, hazard=None, particles=1024) == Q.Config() for v in c) and (Q.Config().particles, Q.Config().support, Q.Config().lambda_delta) == (1024, 128, 1.0))
    ok("the stream, its box, its simulator, its true changes and its seed", all(np.array_equal(v["X"], st.X) and np.array_equal(v["Y"], st.Y) and np.array_equal(v["change"], st.change)
       and v["box"][0] is st.fam.lo and v["box"][1] is st.fam.hi and np.array_equal(v["f"](st.X[0], st.theta[:1]), st.fam.ysim(st.X[0], st.theta[:1])) for v in data) and set(seed) == {SEED})
    own = Q.run("C-BRPC-F", Q.Config(noise=np.sqrt(st.s2)), A.paper_stream(st), SEED)
    ok("recorded: theta as the runner reports it, and normalised; support in use, mass outside the box", np.array_equal(rec["P2-C-BRPC-F"]["mean"][0], own["theta"])
       and np.array_equal(rec["P2-C-BRPC-F"]["normalised"][0], own["theta_norm"]) and np.array_equal(rec["P2-C-BRPC-F"]["support"], own["support"]) and own["support"].max() == 20
       and np.array_equal(rec["P2-C-BRPC-F"]["outside"], own["outside"]))
    away = own["theta"] + np.where(np.arange(own["theta"].size).reshape(own["theta"].shape) % 3, 0.0, 4.0) - 0.5
    with patched(Q, run=lambda *a: dict(own, theta=away)):
        q = A.paper_record(st, "P2-C-BRPC-F")
    ok("second reading: the runner's number clipped to the box, coordinate by coordinate; the first stays as it is", np.array_equal(q["mean"][0], away) and np.array_equal(
        q["clipped"][0], np.minimum(np.maximum(away, 0.0), 3.0)) and away.max() > 3 and away.min() < 0)
    ok("... never the worse one", (np.abs(q["clipped"][0] - st.theta) <= np.abs(away - st.theta)).all())
    ours = {k: A.particle(st, k, 0, st).mean for k in A.of_cell("D5")}
    ok("clipping changes nothing in our arms", all(np.array_equal(np.clip(v, st.fam.lo, st.fam.hi), v) for v in ours.values()))
    with patched(Q, run=lambda *a: dict(own, theta_norm=own["theta"] + 1)):
        q = A.paper_record(st, "P2-C-BRPC-F")
    ok("... and the two are not confused where they differ", np.array_equal(q["mean"][0], own["theta"]) and np.array_equal(q["normalised"][0], own["theta"] + 1))
    ok("true restarts happen at the true changes", list(np.flatnonzero(rec["PT-BRPC-F"]["restarted"])) == [3, 6])
    for k, s in (("matched", np.sqrt(st.s2)), ("fixed", 0.2)):
        e, f = (Q.run(v, Q.Config(noise=s), A.paper_stream(st), SEED) for v in ("BRPC-E", "BRPC-F"))
        ok(f"noise {k}: BRPC-E and BRPC-F give the same theta number for number", np.array_equal(e["theta"], f["theta"]) and np.array_equal(e["theta_norm"], f["theta_norm"]))
    sh = cut(stream("S", 5), 9)
    p, q = (Q.run("B-BRPC-F", Q.Config(noise=v), A.paper_stream(sh), SEED)["theta"] for v in (0.2, np.sqrt(sh.s2)))
    ok("in family S configuration 2 is configuration 1 number for number", np.array_equal(p, q) and (np.sqrt(sh.s2) == 0.2).all())


# ------------------------------------------------------------------------------------------------------------ scores and readings
TRUE_ORDER = {"U": [0, 1, 2, 3], "": [0, 1, 0, 2, 1, 2]}


def uneven(s: int) -> float:
    """The size of a stream's errors, the same factor for every arm: streams are not alike."""
    return math.exp(0.5 * np.random.default_rng([7, s]).standard_normal())


def made(size=None, streams=20, seed=0, at=None) -> dict:
    """Cells with made-up estimates: the error of an arm in a window has the size size(cell, arm, window) (default 1) up to 2 % (the exact filter: exactly), times uneven(stream).  The exact filter with
    restarts has errors of its own, and the evidence differs by stream, arm and repetition: nothing that a reading may confuse is equal.
    size is asked for the arm's name without its budget; at: only for the arms at this budget, those at the other one have the sizes good()."""
    size, cells, rng = size or (lambda c, a, w: 1.0), {}, np.random.default_rng(seed)
    for c in RUN.CELLS:
        d, order, n = int(c[1]), TRUE_ORDER.get(c[0], TRUE_ORDER[""]), streams
        w = S.windows(np.array(order), 4)
        T, rec = len(order) * 4, {}
        theta = rng.uniform(1, 2, (T, d))
        names = [*A.of_cell(c), *(["E"] if d == 3 or c[0] == "F" else []), *(f"{a}x16" for a in (("G0",) if c[0] == "F" else A.LARGE[d])),
                 *(sorted(set(A.paper_runs(c).values())) if c in A.PAPER_CELLS else [])]
        for s in range(n):
            rec[s] = {}
            sign = rng.choice([-1.0, 1.0], (T, d))
            for a in names:
                scale, (plain, k0) = np.ones(T), A.split(a)
                f = good if at is not None and plain in A.TWO and d == 5 and k0 != at else size
                for k in ("W1", "W2", "W3", "W4"):
                    scale[w[k]] = f(c, plain, k)
                e = (0.1 * uneven(s) * scale * (1 + 0.02 * rng.uniform(-1, 1) * (a != "E")))[:, None] * sign
                m = np.array([theta + e * (1 + 0.02 * k) for k in range(1 if a == "E" or "x16" in a or a in A.PAPER else 2)])
                turned = theta - 1.6 * e[:, ::-1]
                own = -300.0 - 40.0 * s                  # the stream's evidence; with restarts it is another number
                lz = [own] if a == "E" else [own + 0.5 + 0.3 * k + 0.1 * (s % 3) for k in range(len(m))]
                rec[s][a] = dict(mean=m, evidence=lz, evidence_restarts=[own + 45.0], restarts=turned if a != "E" else turned[None], normalised=m, clipped=m, seconds=[1.0] * len(m),
                                 search_seconds=0.1, cost=[[1, 2, 3, 4, 5, 6]] * len(m), storing=[dict(at_changes=1, elsewhere=0, missed=2, clouds=3)] * len(m),
                                 calls=90000.0 + len(a) if a[:3] in ("P3-", "PT3", "P4-", "PT4") else 7000.0, search=0, outside=[0.0] * T, support=[20] * T, restarted=[False] * T)
        cells[c] = X.Cell(c, {s: dict(theta=theta.tolist(), order=order, length=4) for s in range(n)}, rec)
    return cells


def good(c, a, w) -> float:
    """Sizes for which every reading holds."""
    if a in A.PAPER:
        return 3.0
    return 0.5 if a in ("GM", "R3") and w == "W2" and c[0] in "SD" else 1.0


def repeated(cell=None, seed=None, points=None, k=0, ratio=1.0, se=0.004, reference=0.001) -> list:
    """Made records of the jump integrals: all good, one number of one batch as asked for."""
    out = []
    for c in ("S5", "D5"):
        for s, t in I.BATCHES:
            here = (c, s) == (cell, seed)
            v = dict(cell=c, seed=s, batch=t, integrals=["U L", *(f"theta_{i} U L" for i in range(1, 6))], reference=dict(relative_se=[0.001] * 6),
                     samples=[dict(points=n, repeats=400, ratio=[1.002] * 6, se=[0.004] * 6) for n in (512, 2048)])
            if here:
                v["reference"]["relative_se"][k] = reference
                q = v["samples"][(512, 2048).index(points)]
                q["ratio"][k], q["se"][k] = ratio, se
            out.append(v)
    return out


def near_exact(cells: dict, dist=None, run=0) -> dict:
    """Moves the flat arms and the larger runs to a given distance from the reference (gate)."""
    given = dist or (lambda c, a: 0.1)
    for c, cell in cells.items():
        for s in cell.seeds:
            dist = lambda c, a: given(c, a) * uneven(s)
            r, order = cell.rec[s], np.random.default_rng(s).choice([-1.0, 1.0], cell.target[s].shape)
            ref = "E" if "E" in r else None
            for a in list(r):
                if not a.endswith("x16"):
                    continue
                b = a[:-3]
                if ref and b != "GM":
                    base = np.array(r["E"]["mean"][0])
                    r[b]["mean"] = [(base + 0.1 * dist(c, b) * order).tolist()] * 2
                    r[a]["mean"] = [(base + 0.1 * dist(c, a) * order).tolist()]
                else:
                    r[a]["mean"] = [(np.array(r[b]["mean"][0]) + 0.1 * dist(c, a) * order).tolist()]
    return cells


def t_scores():
    cells = made(lambda c, a, w: 1.5 if a == "GM" and w == "W1" else 1.0)
    c = cells["S3"]
    a, b = c.mse("GM", "W1", c.seeds), c.mse("R2", "W1", c.seeds)
    by_hand = [np.mean([(np.array(c.rec[s]["GM"]["mean"][r][t]) - c.target[s][t]) ** 2 for r in (0, 1) for t in (4, 5, 12, 13)]) for s in c.seeds]
    ok("mean squared error over the window's batches, the coordinates and the repetitions", np.allclose(a, by_hand, rtol=1e-12))
    ok("... the two repetitions differ and both count", not np.allclose(by_hand, [np.mean([(np.array(c.rec[s]["GM"]["mean"][0][t]) - c.target[s][t]) ** 2 for t in (4, 5, 12, 13)]) for s in c.seeds], rtol=1e-3))
    ok("W1 + W2: the first two batches of every segment but the first", all(list(np.flatnonzero(v[X.EARLY])) == [4, 5, 8, 9, 12, 13, 16, 17, 20, 21] for v in c.windows.values()))
    r = X.ratio(a, b, c.seeds)
    ok("the ratio is that of the pooled RMSEs", abs(r["ratio"] - math.sqrt(sum(a) / sum(b))) < 1e-12 and abs(X.rmse(a) - math.sqrt(np.mean(by_hand))) < 1e-12)
    rng = np.random.default_rng(8)
    x, y = rng.gamma(2, 1, 16), rng.gamma(2, 1, 16)
    r, draws = X.ratio(x, y, range(100, 116)), np.random.default_rng([524, 2000, 16]).integers(16, size=(2000, 16))
    boot = sorted(math.sqrt(sum(x[i] for i in q) / sum(y[i] for i in q)) for q in draws)
    at = lambda p: boot[int(p * 1999)] + (p * 1999 - int(p * 1999)) * (boot[int(p * 1999) + 1] - boot[int(p * 1999)])
    ok("paired bootstrap over streams, 2,000 resamples, 2.5 and 97.5 percentiles", abs(r["lo"] - at(0.025)) < 1e-12 and abs(r["hi"] - at(0.975)) < 1e-12 and X.RESAMPLES == 2000)
    each = np.sqrt(x / y)
    ok("median of the per-stream ratios, streams better and worse, the worst stream", abs(r["median"] - np.median(each)) < 1e-12 and r["better"] == sum(x < y) and r["worse"] == sum(x > y)
       and r["better"] + r["worse"] == r["n"] == 16 and r["worst"] == each.max() and r["worst_stream"] == 100 + int(each.argmax()))
    q = X.ratio(x, x * 4, range(16))
    ok("pairing: a constant factor has no spread", abs(q["ratio"] - 0.5) < 1e-12 and q["hi"] - q["lo"] < 1e-12)
    q = X.difference(4 * x, x)
    ok("difference of two RMS numbers with its interval", abs(q["difference"] - X.rmse(x)) < 1e-12 and q["lo"] < q["difference"] < q["hi"])
    ok("in family U the windows of returns are empty", np.isnan(cells["U3"].mse("GM", "W2", [0])).all() and np.array_equal(cells["U3"].windows[0]["W1"], cells["U3"].windows[0][X.EARLY]))
    # Amendment 2: the repetitions' share, the ratio without it, paired changes, constants
    hand = X.Cell("S5", {0: dict(theta=np.zeros((8, 1)), order=[0, 1], length=4), 1: dict(theta=np.zeros((8, 1)), order=[0, 1], length=4)}, {
        s_: dict(G0=dict(mean=np.array([np.full((8, 1), a_), np.full((8, 1), b_)]))) for s_, (a_, b_) in enumerate(((3.0, 1.0), (2.0, 2.0)))})
    ok("Monte Carlo share by hand: errors 3 and 1, then 2 and 2: sqrt(((3 - 1)^2 / 2 / 2) / ((5 + 4) / 2)) = sqrt(2 / 9)", abs(hand.noise("G0", "W5") - math.sqrt(2 / 9)) < 1e-12
       and abs(hand.noise("G0", "W5", [0]) - math.sqrt(2 / 5)) < 1e-12 and hand.noise("G0", "W1", [1]) == 0)
    ok("the ratio without it: 0.755 with shares 0.29 and 0.35 is 0.771", round(X.without_noise(0.755, 0.29, 0.35), 3) == 0.771 and X.without_noise(0.8, 0.3, 0.3) == 0.8 and X.without_noise(1, 0, 0.6) == 1.25)
    q = X.change((x, 4 * x), (x, 16 * x))
    ok("paired change of a ratio by hand: 1/2 - 1/4 in every resample", abs(q["change"] - 0.25) < 1e-12 and abs(q["lo"] - 0.25) < 1e-12 and abs(q["hi"] - 0.25) < 1e-12 and q["n"] == 16)
    q, i_ = X.change((x, y), (y[::-1], x)), X.resampled(16)
    boot = [math.sqrt(x[k_].mean() / y[k_].mean()) - math.sqrt(y[::-1][k_].mean() / x[k_].mean()) for k_ in i_]
    ok("... the same resample of the streams on all four sides", abs(q["change"] - math.sqrt(x.mean() / y.mean()) + math.sqrt(y.mean() / x.mean())) < 1e-12 and np.allclose([q["lo"], q["hi"]], np.percentile(
        boot, [2.5, 97.5]), rtol=0, atol=1e-12))
    c5 = cells["D5"]
    ok("family D has the two constant guesses as arms, the other families have none", c5.has("prior mean") and np.allclose(c5.mse("prior mean", "W5", [0]), [((1.5 - c5.target[0][c5.windows[0]["W5"]]) ** 2).mean()])
       and np.allclose(c5.mse("family mean", "W2", [1]), [((np.array([1.8651, 1.8142, 1.8221, 1.8436, 1.9318]) - c5.target[1][c5.windows[1]["W2"]]) ** 2).mean()]) and len(cells["D3"].constants) == 2
       and len(cells["D3"].constants["family mean"]) == 3 and not any(cells[c_].constants for c_ in cells if c_[0] != "D"))
    refused("an estimate that is no number", "number everywhere", X.Cell("S3", {0: dict(theta=[[1.0]] * 8, order=[0, 1], length=4)}, {0: dict(G0=dict(mean=[[[None]] * 8]))}).mse, "G0", "W5", [0])


def t_path():
    """From real records, through JSON as in the study, to the numbers of the gate and of the stop rule: every one of them is made again here from the filters themselves."""
    def real(c: str, seeds, arms) -> tuple:
        sts = {s: S.make(c[0], int(c[1]), s, TINY) for s in seeds}
        rec = {s: {a: A.exact_record(st) if a == "E" else A.large_record(st, a[:-3]) if a.endswith("x16") else A.particle_record(st, a) for a in arms} for s, st in sts.items()}
        info = {s: dict(theta=st.theta, order=st.order, length=st.length) for s, st in sts.items()}
        return sts, X.Cell(c, *({int(s): v for s, v in json.loads(json.dumps(RUN.plain(q))).items()} for q in (info, rec)))
    seeds = (SEED + 4, SEED + 5)
    cells = {c: real(c, seeds, ("G0", "GM", "R2", *(("E", "G0x16") if c[1] == "3" else ("G0x4", "GMx4", "R2x4", "R1", "V1", "V2")))) for c in ("S3", "D3", "S5", "D5")}
    pool = lambda v: math.sqrt(np.mean([np.mean(np.square(q)) for q in v]))
    for c in ("S3", "D3"):
        sts, cell = cells[c]
        late, early = slice(3, None), [t for t in range(3, 12) if t % 3 < 2]
        ref = {s: (E.Grid(st).run(), E.Grid(st).run(restart=st.change)) for s, st in sts.items()}
        runs, large = {s: [F.run(st, A.G0, k) for k in (0, 1)] for s, st in sts.items()}, {s: F.run(st, replace(A.G0, stay=65536, jump=4096, start=32768, size=16), 0) for s, st in sts.items()}
        ok(f"{c}: an exact record holds the filter without change points as mean, the one with restarts as restarts, each with its evidence", all(
            np.array_equal(cell.rec[s]["E"]["mean"][0], a[0]) and np.array_equal(cell.rec[s]["E"]["restarts"][0], b[0]) and cell.rec[s]["E"]["evidence"] == [a[1].sum()]
            and cell.rec[s]["E"]["evidence_restarts"] == [b[1].sum()] for s, (a, b) in ref.items()) and all(abs(a[1].sum() - b[1].sum()) > 1 and (c == "S3" or rms(a[0], b[0]) > 0.05) for a, b in ref.values()))
        ok(f"{c}: a record's evidence is that of the whole stream, the sum over its batches", all(np.allclose(cell.rec[s]["G0"]["evidence"], [math.fsum(q.lz) for q in v], rtol=1e-12, atol=0)
                                                                                                 for s, v in runs.items()))
        ok(f"{c}: the larger run has 65,536 stay particles, 4,096 jump points and random numbers of its own", all(np.array_equal(cell.rec[s]["G0x16"]["mean"][0], q.mean) for s, q in large.items()))
        con, beside = R.against_exact(cell, ("G0",), c == "S3")
        exact = lambda k: pool([ref[s][0][0][k] - sts[s].theta[k] for s in sts])
        for words, k in (("W5: RMS distance to the exact mean", late), ("W1+W2: RMS distance to the exact mean", early)):
            ok(f"{c}, gate, {words}: made again from the filters", abs(value(dict(conditions=con), words)["value"] * exact(k) / pool([q.mean[k] - ref[s][0][0][k] for s, v in runs.items() for q in v]) - 1) < 1e-9)
        ok(f"{c}, gate, halving: made again from the filters", abs(value(dict(conditions=con), "times the jump points")["value"] * pool([q.mean[late] - ref[s][0][0][late] for s, v in runs.items() for q in v])
                                                                  / pool([q.mean[late] - ref[s][0][0][late] for s, q in large.items()]) - 1) < 1e-9)
        gap = [q.lz.sum() - ref[s][0][1].sum() for s, v in runs.items() for q in v]
        ok(f"{c}, gate, evidence: made again from the filters ({np.mean(gap):+.2f}, sd {np.std(gap, ddof=1):.2f})", f"{np.mean(gap):+.2f}" in str(con + beside) and (c == "D3" or abs(value(
            dict(conditions=con), "sd of the same")["value"] - np.std(gap, ddof=1)) < 1e-9))
    r = R.stop_rule({c: v[1] for c, v in cells.items()})
    for c, (sts, _) in cells.items():
        first = {s: [t for t in range(3, 12) if t % 3 < 2 and not S.returns(st.order)[t // 3]] for s, st in sts.items()}
        for where, g in ({c: A.G0} if c[1] == "3" else {f"{c} at 4,096/512": A.G0, f"{c} at 16,384/2,048": F.Settings(stay=16384, jump=2048, start=16384, size=4)}).items():
            e = {a: pool([F.run(st, replace(g, **more), k).mean[first[s]] - st.theta[first[s]] for s, st in sts.items() for k in (0, 1)]) for a, more in (
                ("GM", dict(memory="prior")), ("R2", dict(restart="prior")))}
            ok(f"{where}, stop rule: {e['GM'] / e['R2']:.3f}, made again from the filters", abs(value(r, f"{where}, first visits")["value"] - e["GM"] / e["R2"]) < 1e-9)
    sts, cell = cells["S3"]
    q = next(v for v in r["beside"] if (v["a"], v["b"], v["cell"]) == ("GM", "E", "S3"))
    with patched(I, BATCHES=((SEED, 10),), REPEATS=6, LAST=100000):
        out = json.loads(json.dumps(RUN.plain([I.compute(c, SEED) for c in ("S5", "D5")])))
        got = R.jump_integrals(out)
    for v in out:
        st = S.make(v["cell"][0], 5, SEED)
        x = []
        for n in (512, 2048):
            smp = [J.guided(M.Likelihood(st), 10, n, np.random.default_rng([S.TAG + 4, S.LETTERS.index(st.family), 5, SEED, 10, n, k, 0])) for k in range(6)]
            one = np.array([[np.exp(p.logv).sum(), *(np.exp(p.logv)[:, None] * np.where(np.isfinite(p.logv)[:, None], p.theta, 0)).sum(0)] for p in smp])
            x.append(one / (math.exp(v["reference"]["log_integral"]) * np.array([1, *v["reference"]["mean"]])))
        se0 = np.array(v["reference"]["relative_se"])
        z = [np.abs(q_.mean(0) - 1) / np.sqrt(q_.var(0, ddof=1) / 6 + se0 ** 2) for q_ in x]
        own = [c_ for c_ in got if c_["what"].startswith(v["cell"])]
        ok(f"{v['cell']}, gate, jump integrals: made again from the samples, largest {z[0].max():.2f} and {z[1].max():.2f} standard errors", np.allclose([c_["value"] for c_ in own], [se0.max(), *(
            f_ for q_, z_ in zip(x, z) for f_ in (z_.max(), np.abs(q_.mean(0) - 1).max()))], rtol=1e-6) and v["digest"] == st.digest and v["batch"] == 10)
    ok("S beside it: GM / E is against the exact filter WITH restarts", all(list(np.flatnonzero(cell.windows[s]["W1"])) == [3, 4] for s in sts) and abs(q["ratio"] - np.sqrt(np.mean([((np.array(
        cell.rec[s]["GM"]["mean"]) - sts[s].theta)[:, 3:5] ** 2).mean() for s in sts]) / np.mean([((E.Grid(sts[s]).run(restart=sts[s].change)[0] - sts[s].theta)[3:5] ** 2).mean() for s in sts]))) < 1e-9)


def value(r: dict, *words) -> dict:
    """The condition with exactly this text, else the one with all these words."""
    hit = [c for c in r["conditions"] if c["what"] == words[0]] or [c for c in r["conditions"] if all(w in c["what"] for w in words)]
    ok(f"one condition: {' / '.join(words)}", len(hit) == 1)
    return hit[0]


def t_gate():
    judge = lambda cells, records=None: R.gate(cells, records or repeated())
    g = judge(near_exact(made(good)))
    ok(f"a filter near the exact one without halved distances fails: {sum(not c['holds'] for c in g['conditions'])} of {len(g['conditions'])} conditions", not g["holds"] and all(
        c["holds"] == ("16 times the stay particles and 8 times the jump points / distance" not in c["what"]) for c in g["conditions"]))
    n = dict(d3=3 * 4 * 3 + 3 * 3 * 2, f5=5, integrals=2 * 5)
    ok(f"the gate has {sum(n.values())} conditions: distance on W5 and W1 + W2, exactness and evidence of G0, G0+, GP at d = 3; the factorised family; the jump integrals of S5 and D5",
       len(g["conditions"]) == sum(n.values()) and sum("jump integrals" in c["what"] for c in g["conditions"]) == 10)
    fine = lambda c, a: 0.04 if a.endswith("x16") else 0.1
    ok("it holds when the larger runs are at 0.4 of the distance", judge(near_exact(made(good), fine))["holds"])
    for c, a, most in (("S3", "G0", True), ("D3", "GP", True), ("U3", "G0+", True), ("F5", "G0", True)):
        for v in (0.249, 0.251):
            g = judge(near_exact(made(good), lambda x, y, v=v: v if (x, y) == (c, a) else fine(x, y)))
            ok(f"{c} {a} at {v} of the exact RMSE: {'holds' if v < 0.25 else 'fails'}", g["holds"] == (v < 0.25) and value(g, f"{c} {a}, W5: RMS distance to the exact mean")["holds"] == (v < 0.25)
               and value(g, f"{c} {a}, W1+W2")["holds"] == (v < 0.25))
    for v in (0.0499, 0.0501):
        g = judge(near_exact(made(good), lambda c, a, v=v: v if (c, a) == ("N3", "G0x16") else fine(c, a)))
        ok(f"exactness: ratio {10 * v:.3f} {'holds' if v < 0.05 else 'fails'}", g["holds"] == (v < 0.05))
    # Amendment 2: the distance to the larger run is printed, for G0, GP, GM at both d, and decides nothing
    g = judge(near_exact(made(good), lambda x, y: 0.9 if x in ("D5", "U5") and y.endswith("x16") else 5.0 if y == "GMx16" else fine(x, y)))
    far = [b["what"] for b in g["beside"] if "one run with 65,536 stay particles and 4,096 jump points" in b["what"]]
    ok("far from the larger run at d = 5, and GM at d = 3 too: the gate holds, the distances are printed for G0, GP, GM in every cell, at d = 5 at both budgets", g["holds"] and [v.split(", W5")[0] for v in far] == [
        f"{f}{d}{at} {a}" for f in "SDNU" for d, ats in ((3, ("",)), (5, (" at 16,384/2,048", " at 4,096/512"))) for a in ("G0", "GP", "GM") for at in ats])
    cells = near_exact(made(good), fine)
    own = math.sqrt(np.mean([((cells["D5"].rec[s]["GPx4"]["mean"] - cells["D5"].rec[s]["GPx16"]["mean"][0])[:, 4:] ** 2).mean() for s in range(4)]) / np.mean([
        ((cells["D5"].rec[s]["GPx4"]["mean"] - cells["D5"].target[s])[:, 4:] ** 2).mean() for s in range(4)]))
    ok("... by hand for GP in D5 at the larger budget", f"D5 at 16,384/2,048 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE {own:.3f} (" in str(
        judge(cells)["beside"]))
    # Amendment 2: jump integrals
    whole = near_exact(made(good), fine)
    for what, kw, holds in (("int U L_t 2.9 combined standard errors from 1", dict(k=0, ratio=1 + 2.9 * math.hypot(0.004, 0.001), points=512), True), ("... 3.1", dict(k=0, ratio=1 + 3.1 * math.hypot(
            0.004, 0.001), points=512), False), ("... 3.1 below", dict(k=0, ratio=1 - 3.1 * math.hypot(0.004, 0.001), points=2048), False), ("int theta_4 U L_t 3.1 combined standard errors from 1", dict(
            k=4, ratio=1 + 3.1 * math.hypot(0.004, 0.001), points=2048), False), ("4.9 % from 1 within the standard errors", dict(k=0, ratio=1.049, se=0.02, points=512), True), ("5.1 %", dict(
            k=0, ratio=1.051, se=0.02, points=512), False), ("a theta integral 5.1 % too small", dict(k=5, ratio=0.949, se=0.02, points=2048), False), ("a reference with 0.49 % standard error", dict(
            k=2, reference=0.0049, points=512), True), ("0.51 %", dict(k=2, reference=0.0051, points=512), False)):
        for c, s in (("S5", 9881), ("D5", 9883)):
            g = judge(whole, repeated(c, s, **kw))
            ok(f"jump integrals, {c}_{s}: {what}: {'holds' if holds else 'fails'}", g["holds"] is holds and all(k["what"].startswith(f"{c}, jump integrals") for k in g["conditions"] if not k["holds"]))
    said = [c_["what"] for c_ in judge(whole)["conditions"] if "jump integrals" in c_["what"]]
    ok("jump integrals: every row says that the batches are fixed, whose proposal it is, and that the result was known", len(said) == 10 and all(v.startswith(tuple(
        f"{c}, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run" for c in ("S5", "D5"))) for v in said))
    r = repeated()
    refused("a fixed batch is missing", "not those of the fixed batches", judge, whole, r[1:])
    refused("a batch twice", "not those of the fixed batches", judge, whole, r + r[:1])
    refused("another batch in its place", "not those of the fixed batches", judge, whole, [dict(r[0], batch=11), *r[1:]])
    refused("fewer repetitions", "not 400 samples of 512 points", judge, whole, [dict(r[0], samples=[dict(r[0]["samples"][0], repeats=40), r[0]["samples"][1]]), *r[1:]])
    ok("the fixed batches: four development streams, the first batch of segments 2 to 5", I.BATCHES == ((9880, 10), (9881, 20), (9882, 30), (9883, 40)) and all(s in RUN.DEVELOPMENT for s, _ in I.BATCHES))
    for c, a, e, holds in (("S3", "G0", [2.9, 3.0], True), ("S3", "G0", [3.1, 3.1], False), ("N3", "GP", [-3.1, -3.1], False), ("U3", "G0+", [3.5, -3.5], False), ("F5", "G0", [3.1, 3.1], False),
                           ("D3", "G0", [8.5, 8.5], True)):
        cells = near_exact(made(good), fine)
        for s in cells[c].seeds:
            cells[c].rec[s][a]["evidence"] = [cells[c].rec[s]["E"]["evidence"][0] + v for v in e]
        g = judge(cells)
        ok(f"{c} {a}: log evidence minus the exact one {e[0]:+.1f} and {e[1]:+.1f} {'holds' if holds else 'fails'}{' (family D: reported only)' * (c == 'D3')}", g["holds"] is holds)
    cells = near_exact(made(good), fine)
    for s in list(cells["S3"].seeds)[4:]:
        cells["S3"].rec[s].pop("G0x16")
    ok("the larger runs are needed on the first four streams only", judge(cells)["holds"])
    ok("the difference between GP and G0 is reported with its interval", sum("distance of GP minus distance of G0" in b["what"] for b in g["beside"]) == 4)


def budgets_of(cell: str) -> dict:
    return {"x4": f"{cell} at 16,384/2,048", "": f"{cell} at 4,096/512"} if cell[1] == "5" else {None: cell}


def flip(what: str, f, cell: str, a: str, w: str, limit: float, base: float = 1.0) -> None:
    """The reading f holds with the size of (cell, arm, window) just under the limit and fails just above; at d = 5 at either budget alone, the other one being good."""
    for at, where in budgets_of(cell).items():
        for v in (limit * 0.985, limit * 1.015):
            size = lambda c, x, k: v * base if (c, x, k) == (cell, a, w) or ((c, x) == (cell, a) and w == "W5") else good(c, x, k)
            r = f(made(size, streams=40, at=at))
            ok(f"{what}: {where} {a} {w} at {v:.3f} {'holds' if v < limit else 'fails'}", r["holds"] == (v < limit) and all(c["what"].startswith(where + ",") for c in r["conditions"] if not c["holds"]))


def t_readings():
    cells = made(good)
    for k, f in dict(S=R.stop_rule, M=R.memory, N=R.near, U=R.unseen, P=R.headline).items():
        ok(f"{k} holds where every number is good", f(cells)["holds"])
    s = R.stop_rule(cells)
    ok("S: four cells, GM against the restart on first visits, at d = 5 at both budgets, the larger one first", [c["what"].split(", first")[0] for c in s["conditions"]] == [
        "S3", "S5 at 16,384/2,048", "S5 at 4,096/512", "D3", "D5 at 16,384/2,048", "D5 at 4,096/512"] and all(c["limit"] == "<= 1.1" for c in s["conditions"]))
    for c in ("S3", "S5", "D3", "D5"):
        flip("S", R.stop_rule, c, "GM", "W1", 1.10)
        flip("M, GM / G0", R.memory, c, "GM", "W2", 0.80)
    beside = [(b["a"], b["b"], b["cell"], b["points"]) for b in s["beside"]]
    small, large = "4,096/512", "16,384/2,048"
    where = [("S3", small), ("D3", small), ("S5", small), ("S5", large), ("D5", small), ("D5", large)]
    want = {(x, y, *q) for q in where for x, y in (("GM", "R2"), ("GM", "G0"), ("G0", "R2"))} | {("GM", "E", c, small) for c in ("S3", "D3")} | {
        (x, y, c, small) for c in ("S5", "D5") for x, y in (("GM", "R1"), ("V1", "R2"), ("V2", "R2"))} | {(a, k, *q) for q in where if q[0][0] == "D" for a in ("GM", "G0", "R2") for k in (
            "prior mean", "family mean")}
    ok("S beside: GM / G0, G0 / R2 at every budget; the exact restart at d = 3; R1, V1, V2 at d = 5 beside the smaller budget; both constants in family D", set(beside) == want and len(beside) == len(want))
    ok("S: paired changes of GM / R2 and GM / G0 between the budgets, at d = 5 alone", [(v["a"], v["b"], v["cell"], v["window"]) for v in s["changes"]] == [
        ("GM", b, c, "W1") for c in ("S5", "D5") for b in ("R2", "G0")])
    q = R.stop_rule(made(lambda c, a, w: 1.08 if (c, a, w) == ("D5", "GM", "W1") else good(c, a, w), at="x4"))
    v = [k["change"] for k in q["changes"] if (k["cell"], k["b"]) == ("D5", "R2")][0]
    ok(f"... the larger budget minus the smaller one: 1.08 - 1.00 is {v:+.3f}, not negative", abs(v - 0.08) < 0.01)
    words = {b["what"] for b in s["beside"] if b["b"] == "R2" and b["a"] == "GM"}
    one, two = dict(hi=1.0999), dict(hi=1.1)
    ok("S: \"not worse\" only where the interval's upper end is below 1.10, at both budgets", words == {"not worse than the restart"} and "no statement" in R.said([two]) and "no statement" not in R.said([one])
       and "no statement" in R.said([one, two]) and "no statement" in R.said([two, one]) and "no statement" not in R.said([one, one]))
    dear = R.stop_rule(made(lambda c, a, w: 1.05 if a == "GM" and w == "W1" else good(c, a, w)))
    ok("S: an interval of GM / G0 wholly above 1 is called a cost of the memory", dear["holds"] and all(b["what"] == "a cost of the memory at first visits" for b in dear["beside"] if (b["a"], b["b"]) == ("GM", "G0"))
       and not any("cost" in b.get("what", "") for b in s["beside"]))
    q = R.stop_rule(made(lambda c, a, w: 4.0 if (c, a, w) == ("D5", "R2", "W1") else good(c, a, w), at="x4"))
    won = {(b["a"], b["cell"], b["points"]) for b in q["beside"] if b["b"] == "prior mean" and b["what"] == "the constant wins"}
    ok("S: where a constant has the smaller error it is said to win, there alone", won == {("R2", "D5", large)} and q["holds"] and all((b["what"] == "the constant wins") == (b["ratio"] > 1) for b in q["beside"] if "mean" in b["b"]))
    for heavy, light, holds in ((1.5, 0.8, False), (0.9, 1.3, True)):
        cs = made(good)
        c5, order = cs["S5"], sorted(cs["S5"].seeds, key=uneven)
        for i, s_ in enumerate(order):                   # GM against R2 at first visits: one factor in the five streams with the largest errors, another in the fifteen others
            x, y, w = np.array(c5.rec[s_]["GM"]["mean"]), np.array(c5.rec[s_]["R2"]["mean"]), c5.windows[s_]["W1"]
            x[:, w] = c5.target[s_][w] + (heavy if i >= 15 else light) * (y[:, w] - c5.target[s_][w])
            c5.rec[s_]["GM"]["mean"] = x
        sq = {q: [np.mean([(np.array(c5.rec[s_][q]["mean"][k][t]) - c5.target[s_][t]) ** 2 for k in (0, 1) for t in (4, 5, 12, 13)]) for s_ in order] for q in ("GM", "R2")}
        pooled, v = math.sqrt(sum(sq["GM"]) / sum(sq["R2"])), value(R.stop_rule(cs), "S5 at 4,096/512, first visits")
        ok(f"S reads the ratio of the pooled errors, {pooled:.3f}, not the median of the streams' ratios, {light}: {'holds' if holds else 'fails'}", abs(v["value"] - pooled) < 1e-9 and
           v["holds"] is holds and (pooled <= 1.10) is holds and (light <= 1.10) is not holds)
    m = R.memory(cells)
    ok("M: ratio, upper end and share of the streams, against G0, G0+ and R2, in four cells, at d = 5 at both budgets; R3 and GP / G0 beside", len(m["conditions"]) == 9 * 6 and all(m["cells"].values()) and
       sum((b["a"], b["b"]) == ("GM", "R3") for b in m["beside"]) == sum((b["a"], b["b"]) == ("GP", "G0") for b in m["beside"]) == 6 and len(m["changes"]) == 6)
    for b in ("G0+", "R2"):
        for at in ("x4", ""):
            r = R.memory(made(lambda c, a, w: 0.6 if (c, a, w) == ("D5", b, "W2") else good(c, a, w), at=at))
            ok(f"M fails when {b} is nearly as good in one cell at one budget, and says which", not r["holds"] and r["cells"] == dict(S3=True, S5=True, D3=True, D5=False) and all(
                c["what"].startswith(budgets_of("D5")[at]) for c in r["conditions"] if not c["holds"]))

    def spread(k: int, cell: str = "S3", arm: str = "", n: int = 20) -> dict:
        """GM far better at returns in k of n streams, slightly worse in the others."""
        cs = made(good, streams=n)
        for i, s_ in enumerate(cs[cell].seeds):
            if i >= k:
                g0, w = np.array(cs[cell].rec[s_]["G0" + arm]["mean"]), cs[cell].windows[s_]["W2"]
                x = np.array(cs[cell].rec[s_]["GM" + arm]["mean"])
                x[:, w] = cs[cell].target[s_][w] + 1.04 * (g0[:, w] - cs[cell].target[s_][w])
                cs[cell].rec[s_]["GM" + arm]["mean"] = x
        return cs
    for cell, arm, where in (("S3", "", "S3"), ("S5", "x4", "S5 at 16,384/2,048"), ("S5", "", "S5 at 4,096/512")):
        r15, r14 = R.memory(spread(15, cell, arm)), R.memory(spread(14, cell, arm))
        of = lambda r: value(r, f"{where}, returns (W2): streams in which GM is better than G0")
        q15, q14 = (value(r, f"{where}, returns (W2): GM / G0, upper end") for r in (r15, r14))
        ok(f"M, {where}: better in at least three quarters of the streams: 15 of 20 hold, 14 do not", (of(r15)["holds"], of(r15)["value"], of(r14)["holds"], of(r14)["value"]) == (True, 15, False, 14) and q15["holds"]
           and q14["holds"] and not r14["cells"][cell])
    ok("M: the interval's upper end has to be below 1", not all(v["holds"] for v in R.gain(dict(a="a", b="b", ratio=0.7, hi=1.0, better=9, n=9), 0.8, "x")) and all(
        v["holds"] for v in R.gain(dict(a="a", b="b", ratio=0.7, hi=0.999, better=9, n=9), 0.8, "x")))
    for c in ("N3", "N5"):
        flip("N", R.near, c, "GM", "W2", 1.10)
        flip("N", R.near, c, "GM", "W4", 1.05)
    for c in ("U3", "U5"):
        flip("U", R.unseen, c, "GM", "W5", 1.03)
    # the repetitions' share
    q = {(v["cell"], v["points"], v["window"]): v for v in R.noise(cells)}
    c5 = cells["D5"]
    hand = {a: math.sqrt(np.mean([((np.diff(c5.rec[s_][a]["mean"][:, 4:6], axis=0)) ** 2).mean() / 2 for s_ in c5.seeds]) / np.mean([((c5.rec[s_][a]["mean"] - c5.target[s_])[:, 4:6] ** 2).mean() for s_ in c5.seeds]))
            for a in ("G0x4", "GMx4")}
    first = lambda v: [t for t in range(24) if v["W1"][t]]
    ok("the Monte Carlo share: G0, GM, R2 in W1, W2 and W5 apart, every cell and budget; W2 not in U", set(q) == {(f + d, p_, w) for f in "SDNU" for d in "35" for p_ in ((small, large) if d == "5" else (small,))
                                                                                                                for w in ("W1", "W2", "W5") if (f, w) != ("U", "W2")})
    ok("... by hand in W1 of D5 at the larger budget", first(c5.windows[0])[:2] == [4, 5] and all(abs(q["D5", large, "W1"]["share"][a[:2]] - hand[a]) < 1e-12 for a in hand))
    v = q["S5", small, "W2"]
    ok("... and GM / G0 without it beside the ratio itself", abs(v["corrected"] / v["ratio"] - math.sqrt((1 - v["share"]["GM"] ** 2) / (1 - v["share"]["G0"] ** 2))) < 1e-12 and 0.4 < v["ratio"] < 0.6)
    loud = made(good)
    for s_ in loud["N5"].seeds:                          # GM's repetitions far apart in W5 alone
        x = np.array(loud["N5"].rec[s_]["GMx4"]["mean"])
        x[0, 14:16], x[1, 14:16] = x[0, 14:16] + 0.3, x[1, 14:16] - 0.3
        loud["N5"].rec[s_]["GMx4"]["mean"] = x
    q2 = {(v["cell"], v["points"], v["window"]): v["share"]["GM"] for v in R.noise(loud)}
    changed = {k for k in q if abs(q2[k] - q[k]["share"]["GM"]) > 1e-9}
    v = next(v for v in R.noise(loud) if (v["cell"], v["points"], v["window"]) == ("N5", large, "W5"))
    ok(f"... GM's noise is taken out of GM's error: {v['ratio']:.3f} with a share of {v['share']['GM']:.2f} against {v['share']['G0']:.2f} becomes {v['corrected']:.3f}", v["share"]["GM"] > 0.3 and v["share"][
        "G0"] < 0.05 and abs(v["corrected"] / v["ratio"] - math.sqrt((1 - v["share"]["GM"] ** 2) / (1 - v["share"]["G0"] ** 2))) < 1e-12 and v["corrected"] < 0.96 * v["ratio"])
    ok("... a noisy batch late in a return shows in W5 at its own budget, not in W1 or W2", changed == {("N5", large, "W5")})
    # P
    p = R.headline(cells)
    ok("P: both cells, both budgets, W5: three conditions against P*, one against all; in D two more against the prior mean", [c["what"][:2] for c in p["conditions"]] == ["S5"] * 8 + ["D5"] * 12
       and set(p["cells"]) == {"S5", "D5"} and sum("eligible" in c["what"] for c in p["conditions"]) == 4 and sum("prior mean" in c["what"] for c in p["conditions"]) == 4)
    ok("P: seventeen configurations are eligible in S, twenty-two in D, each with two readings", "the 34 eligible" in str(p["conditions"][:8]) and "the 44 eligible" in str(p["conditions"][8:]))
    for c in ("S5", "D5"):
        for arm in ("P1-C-BRPC-F", "P3-B-BRPC-E", "P4-C-BRPC-F", "PH-B-BRPC-F"):
            first = lambda k: made(lambda x, a, w: (1.0 / 0.85 * k if x == c else 3.0) if a == arm else (3.0 if a in A.PAPER else 1.0))
            r, q = R.headline(first(1.03)), R.headline(first(0.97))
            ok(f"P: {c} alone decides at 0.85 (P* = {arm})", r["holds"] and not q["holds"] and all(v["cells"][c]["star"]["configuration"] == arm for v in (r, q)))
        for at, where in budgets_of(c).items():
            r = R.headline(made(lambda x, a, w: 2.7 if (x, a) == (c, "GM") else good(x, a, w), at=at))
            ok(f"P: GM at 0.9 of P* at one budget alone is enough to fail: {where}", not r["holds"] and any("all batches" in k["what"] and not k["holds"] for k in r["conditions"]) and all(
                k["what"].startswith(where + ",") for k in r["conditions"] if not k["holds"]))
    r = R.headline(made(lambda c, a, w: 0.1 if a.startswith("PT") else good(c, a, w)))
    ok("P: the arms that are given the change points are not P*, but are shown", r["holds"] and all(v["star"]["configuration"][:2] != "PT" and v["published"]["configuration"][:2] != "PT" and all(
        any(q["b"].startswith(k) for q in b["ratios"]) for k in ("PT-", "PT3", "PT4") for b in v["budgets"]) for v in r["cells"].values()))
    r = R.headline(made(lambda c, a, w: 1.0 if a == "PH-B-BRPC-E" else good(c, a, w)))
    ok("P: the constant hazard is not given the change points: where it is the best it is P* and decides, and it is the best with 1,024 particles", not r["holds"] and all(
        v["star"]["name"] == v["published"]["name"] == "PH-B-BRPC-E" for v in r["cells"].values()))
    r = R.headline(made(lambda c, a, w: 1.0 if a == "P1-BRPC-F" else good(c, a, w)))
    ok("P: plain BRPC-F takes part, and BRPC-E's rows are its run", not r["holds"] and all(v["star"]["configuration"] == "P1-BRPC-F" and v["rmse"]["mean"]["P1-BRPC-E"] == v["rmse"]["mean"]["P1-BRPC-F"]
                                                                                        for v in r["cells"].values()))
    for k in ("P3-C-BRPC-E", "P4-B-BRPC-F"):
        r = R.headline(made(lambda c, a, w: 1.0 if a == k else 2.0 if a == "P1-B-BRPC-F" else good(c, a, w)))
        ok(f"P: configuration {k[1]} decides; the best with 1,024 particles stands beside it", not r["holds"] and all(v["star"]["name"] == k and v["published"]["name"] == "P1-B-BRPC-F" and all(
            b["against_published"]["b"] == "P1-B-BRPC-F" and 0.4 < b["against_published"]["ratio"] / b["against_star"]["ratio"] < 0.6 for b in v["budgets"]) for v in r["cells"].values()))
    ok("P: both readings in W5, W1 and W2 for every configuration at both budgets, tracking and borrowing apart", all([b["points"] for b in v["budgets"]] == [large, small] and all(
        {(q["a"], q["b"], q["window"]) for q in b["ratios"]} == {(a, k + e, w) for a in ("GM", "G0") for k in A.PAPER for e in ("", " clipped") for w in ("W5", "W1", "W2")} and {q["points"] for q in b["ratios"]}
        == {b["points"]} and [q["window"] for q in b["borrowing"]] == ["W5", "W1", "W2"] and abs(b["tracking"]["ratio"] * b["borrowing"][0]["ratio"] / b["against_star"]["ratio"] - 1) < 1e-9
        for b in v["budgets"]) for v in p["cells"].values()))
    ok("P: P* is chosen once per cell; where clipping changes nothing it is named by the runner's number", all(v["star"]["reading"] == v["published"]["reading"] == "mean" and len({
        b["against_star"]["b"] for b in v["budgets"]}) == 1 for v in p["cells"].values()))
    for at, arm in (("x4", "P3-B-BRPC-E"), ("", "PH-B-BRPC-F")):      # one stream carries the error of another configuration: worse than P* in total, not reliably worse than GM
        cs = made(lambda c, a, w: 0.9 if (c, a) == ("S5", "P2-B-BRPC-E") else good(c, a, w))
        for s_ in cs["S5"].seeds:
            gm = cs["S5"].rec[s_]["GM" + at]["mean"][:1]
            cs["S5"].rec[s_][arm] = {**cs["S5"].rec[s_][arm], **{f: cs["S5"].target[s_] + (40.0 if s_ == 3 else 0.97) * (gm - cs["S5"].target[s_]) for f in ("mean", "clipped")}}
        r = R.headline(cs)
        bad = [k["what"] for k in r["conditions"] if not k["holds"]]
        ok(f"P: the interval has to lie below 1 against every eligible configuration, not only against P*: {arm}", not r["holds"] and len(bad) == 2 and all("34 eligible" in k and f"({arm}" in k for k in bad) and
           r["cells"]["S5"]["star"]["configuration"] != arm and all(q["ratio"] < 0.5 for b in r["cells"]["S5"]["budgets"] for q in b["ratios"] if (q["a"], q["b"], q["window"]) == ("GM", arm, "W5")))
    for w in ("W2", "W5"):
        for at, where in budgets_of("D5").items():
            q = R.headline(made(lambda c, a, k: 20.0 if a in A.PAPER else 5.0 if (c, a) == ("D5", "GM") and (k == "W2" if w == "W2" else k in ("W3", "W4")) else good(c, a, k), at=at))
            bad = [k["what"] for k in q["conditions"] if not k["holds"]]
            ok(f"P in D: GM has to beat the prior mean on {w} at {where[6:]}", f"{where}, {w}: GM / prior mean" in bad and all("prior mean" in k and where in k for k in bad) and (w == "W5" or bad[0] == f"{where}, W2: GM / prior mean"))
    q = R.headline(made(lambda c, a, k: 20.0 if a in A.PAPER else 5.0 if (c, a) == ("S5", "GM") else good(c, a, k)))
    ok("P in S: no constant is asked for", q["holds"])
    cs = made(good, streams=20)
    for s_ in list(cs["D5"].seeds)[16:]:
        for a in list(cs["D5"].rec[s_]):
            if a in A.PAPER:
                cs["D5"].rec[s_].pop(a)
    r = R.headline(cs)
    ok("P: on the first sixteen streams, on both sides of every ratio", all(q["n"] == 16 for v in r["cells"].values() for b in v["budgets"] for q in b["ratios"] + b["borrowing"] + b["constants"]))

    def field(what: str, arm: str) -> dict:
        """The records with this reading of one arm of S5 as good as GM."""
        cq = copy.copy(cs)
        cq["S5"] = X.Cell("S5", {s_: dict(theta=cs["S5"].target[s_], order=TRUE_ORDER[""], length=4) for s_ in cs["S5"].seeds}, {s_: dict(v) for s_, v in cs["S5"].rec.items()})
        for v in cq["S5"].rec.values():
            v[arm] = {**v[arm], what: v["GM"]["mean"][:1]}
        return cq
    q = R.headline(field("clipped", "P1-B-BRPC-E"))
    ok("P: the clipped reading of one configuration alone can be P*", not q["holds"] and q["cells"]["S5"]["star"]["name"] == q["cells"]["S5"]["published"]["name"] == "P1-B-BRPC-E clipped" and
       q["cells"]["S5"]["rmse"]["mean"] == r["cells"]["S5"]["rmse"]["mean"] and q["cells"]["D5"]["star"] == r["cells"]["D5"]["star"])
    q = R.headline(field("clipped", "PT3-BRPC-F"))
    ok("P: ... but not that of an arm with the change points", q["holds"] and q["cells"]["S5"]["star"] == r["cells"]["S5"]["star"])
    q = R.headline(field("normalised", "P1-B-BRPC-E"))
    ok("P: the normalised mean stands beside it and decides nothing", q["holds"] and abs(q["cells"]["S5"]["budgets"][1]["normalised"]["ratio"] - 1) < 0.05 and q["cells"]["S5"]["star"] == r["cells"]["S5"]["star"])
    # GS
    twice = lambda sizes, at=None: R.shuffled(made(lambda c, a, w: sizes.get(a, 1.0) if w == "W2" and c in ("S5", "D5") else good(c, a, w), at=at))
    kind = lambda g: {k: tuple(v[q] for q in ("like", "alone", "separated")) for k, v in g.items()}
    ok("GS: GM gains and GS does not: separated from shrinkage, in S5 and D5", kind(twice(dict(GM=0.5))) == dict(S5=(False, False, True), D5=(False, False, True)))
    ok("GS: both gain: GS gains like GM, also where GM is better still", kind(twice(dict(GM=0.5, GS=0.6)))["D5"] == (True, False, False) and all(v["own"]["hi"] < 1 for v in twice(dict(GM=0.5, GS=0.6))["D5"]["budgets"]))
    ok("GS: a foreign archive that does harm does not make a gain of GM", kind(twice(dict(GM=1.0, GS=2.0)))["S5"] == (False, False, False))
    ok("GS: it gains where GM does not", kind(twice(dict(GM=1.0, GS=0.5)))["S5"] == (False, True, False))
    for at in ("x4", ""):
        g = made(lambda c, a, w: 0.5 if (a, w) == ("GS", "W2") else good(c, a, w), at=at)
        ok("GS: one budget at which it gains like GM is enough", kind(R.shuffled(g))["S5"] == (True, False, False))
        ok("GS: separated from shrinkage at one budget alone is not separated", kind(twice(dict(GM=1.0), at)) == dict(S5=(False, False, False), D5=(False, False, False)))
    gone = made(good)
    for s_ in gone["D5"].seeds:
        gone["D5"].rec[s_].pop("GSx4")
    refused("the control GS is missing in D5", "the control GSx4 is required", R.shuffled, gone)
    # the order and the words
    e = R.evaluate(near_exact(made(good)), repeated())
    ok("the gate fails: nothing else is read", not e["G"]["holds"] and all(e[k] is None for k in ("S", "M", "N", "U", "P", "GS", "noise")) and len(R.outcome(e)) == 1 and "no other reading counts" in R.outcome(e)[0])
    fine = lambda c, a: 0.04 if a.endswith("x16") else 0.1

    def all_of(size, at=None) -> dict:
        """The gate from estimates that pass it, everything else from the sizes."""
        cs = made(size, at=at)
        with patched(R, gate=lambda *_: R_gate(near_exact(made(good), fine), repeated())):
            return R.evaluate(cs, [])
    R_gate = R.gate
    say = lambda size, at=None: " ".join(R.outcome(all_of(size, at)))
    fair = say(good)
    ok("outcome: S and M hold", "S and M hold" in fair and "P: clearly better" in fair and "is not written" not in fair)
    ok("outcome: what the gate checked is said, and that the filter at five parameters equals the posterior is not claimed", all(w in fair for w in (
        "against the exact filter at three parameters", "the factorised family against its exact filter at five", "jump sample's integrals at five in S and D", "was not checked and is not claimed",
        "of the filter with the stated numbers of particles")) and "the filter is the stated model's filter" not in fair)
    ok("outcome: the jump integrals are said to come from fixed development batches and to have been known to pass", "The jump integrals come from four fixed development batches (seeds 9880-9883) with G0's "
       "proposal, known to pass before the run" in fair)
    ok("outcome: the same decision at both budgets is not called a stable effect size", "is not a stable effect size" in fair)
    ok("outcome: S in family D is about harm relative to a restart; whether the constant wins is said", "a rule about harm relative to a restart, nothing more" in fair and "wins against none of GM, G0 and R2" in fair)
    wins = say(lambda c, a, w: 4.0 if c == "D5" and a in ("GM", "R2") and w == "W1" else good(c, a, w), "x4")
    ok("outcome: ... by name where it does", "the constant prior mean wins, RMSE over the constant's: GM in D5 at 16,384/2,048 (" in wins and "R2 in D5 at 16,384/2,048 (" in wins and "G0 in D5" not in wins and "at 4,096/512 (" not in wins)
    for at in (None, "x4", ""):
        ok("outcome: S fails, the study stops, at one budget too", "The study stops after stage 1" in say(lambda c, a, w: 1.3 if (c, a, w) == ("D5" if at is not None else "D3", "GM", "W1") else good(c, a, w), at))
        ok("outcome: M fails, at one budget too", "S holds, M fails" in say(lambda c, a, w: 0.9 if (c, a, w) == ("D5" if at is not None else "D3", "GM", "W2") else good(c, a, w), at))
    ok("outcome: the control gains too", "GS gains like GM (S5, D5): the gain is not recurrence" in say(lambda c, a, w: 0.5 if (a, w) == ("GS", "W2") else good(c, a, w)) and "GS gains" not in fair)
    ok("outcome: GM / GS separates the gain from shrinkage", "the interval of GM / GS lies below 1, at both budgets (S5, D5): the gain is more than shrinkage" in fair and "is not separated from shrinkage" not in fair)
    odd = say(lambda c, a, w: 1.0 if (c, a, w) == ("S5", "GM", "W2") else 0.5 if (a, w) == ("GS", "W2") else good(c, a, w))
    ok("outcome: ... said of the cells in which GM gains, not of the others", "GS gains like GM (D5)" in odd and "where GM does not (S5)" in odd and "(S5): true recurrence is not separated" in odd)
    lost = say(lambda c, a, w: 1.3 if (c, a, w) == ("D3", "GM", "W1") else good(c, a, w))
    ok("outcome: S fails and P's conditions hold: the headline is not claimed", "P: every condition holds, but S fails" in lost and "P: clearly better" not in lost)
    ok("outcome: N and U fail", "N and U fail" in say(lambda c, a, w: 1.3 if a == "GM" and c[0] in "NU" else good(c, a, w)) and "P: \"clearly better" in say(lambda c, a, w: 1.0 if a in A.PAPER else good(c, a, w)))


def t_report():
    fine = lambda c, a: 0.04 if a.endswith("x16") else 0.1
    bad, whole = near_exact(made(good)), made(good)
    r = R.evaluate(bad, repeated())
    text = P.write(r, bad, R.outcome(r), ["note"])
    ok("a report whose gate fails shows the gate and the costs, no other number", text.count("Not read: the gate does not hold.") == 5 and all(w not in text for w in ("Raw errors", "P*", "Monte Carlo share")) and "## C. Cost" in text)
    R_gate = R.gate
    with patched(R, gate=lambda *_: R_gate(near_exact(made(good), fine), repeated())):
        r = R.evaluate(whole, [])
    text = P.write(r, whole, R.outcome(r), ["note"])
    lines = text.splitlines()
    ok("a whole report: every condition of every reading with number, limit and yes or no", all(f"| {c['what']} | {P.num(c['value'])} | {c['limit']} | {'yes' if c['holds'] else 'NO'} |" in text
                                                                                              for k in "GSMNUP" for c in r[k]["conditions"]))
    ok("... every ratio with its budget, interval, median, counts and worst stream", all(f"| {b['cell']} | {b['points']} | {b['window']} | {b['a']} / {b['b']} | {P.row(b)[4]} |" in text for k in "SMNU" for b in r[k][
        "beside"] if "ratio" in b) and text.count(" of 20 |") > 40)
    ok("... the gate's title and every distance to the larger run, without a role", "## G. Gate: exact comparisons at d = 3 and in the factorised family, jump integrals at d = 5" in text and "stated model's filter" not in text
       and all(f"- {b['what']}" in lines for b in r["G"]["beside"]))
    ok("... raw errors of every arm in every window, at d = 5 at both budgets, the larger first; storing diagnostics, costs of every arm", all(f"### {c}, 20 streams" in text for c in RUN.CELLS) and "| GMt |" in text
       and "## Storing" in text and "| E restarts |" in text and "| P2-B-BRPC-E |" in text and [v.split("|")[1].strip() for v in lines[lines.index("### S5, 20 streams"):lines.index("### D3, 20 streams")]
                                                                                             if v.startswith("| G0 ")] == ["G0 16,384/2,048", "G0 4,096/512"] and text.count("| GM 16,384/2,048 |") == 8)
    of = lambda name: lines[lines.index(f"### {name}, 20 streams"):][:16]
    ok("Amendment 2: both constants in every table of family D, in no other", all(any(v.startswith(f"| {k} | ") for v in of(c)) == (c[0] == "D") for c in RUN.CELLS for k in ("prior mean", "family mean")) and all(
        any(f"| {c} |" in v and f"| {w} | GM / {k} |" in v for v in lines) == (c[0] == "D") for c in ("S3", "D3", "S5", "D5") for w in ("W1", "W2") for k in ("prior mean", "family mean")) and all(
            sum(v.startswith(f"| {k} | constant guess | ") for v in lines) == 1 and sum(f"| W5 | GM / {k} |" in v for v in lines) == 2 for k in ("prior mean", "family mean")))
    d5 = whole["D5"]
    ok("... with their own numbers", f"| prior mean | constant guess | {X.rmse(d5.mse('prior mean', 'W5', d5.seeds[:16])):.3f} |" in text and f"| {X.rmse(d5.mse('family mean', 'W5', d5.seeds)):.4f} |" in next(
        v for v in of("D5") if v.startswith("| family mean")))
    ok("... the paired changes between the budgets", all(f"| {v['cell']} | {v['window']} | {v['a']} / {v['b']} | {v['change']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}] |" in text for k in "SMNUP" for v in r[k]["changes"])
       and all(len(r[k]["changes"]) >= 1 for k in "SMNUP") and "the same decision at both budgets is not a stable effect size" in text)
    ok("... the Monte Carlo share in W1, W2 and W5 and the ratio without it", "## Monte Carlo share of the RMSE" in text and all(
        f"| {v['cell']} | {v['points']} | {v['window']} | {v['share']['G0']:.2f} | {v['share']['GM']:.2f} | {v['share']['R2']:.2f} | {v['ratio']:.3f} | {v['corrected']:.3f} |" in lines for v in r["noise"]))
    ok("... GM / GS on returns at both budgets", all(f"| {c} | {p_} | W2 | GM / GS |" in text for c in ("S5", "D5") for p_ in ("4,096/512", "16,384/2,048")))
    ok("... that plain BRPC-E was not run and why, the support in use, the mass outside the box", "Plain BRPC-E was not run: without a detector it gives BRPC-F's theta" in text and "is P1-BRPC-F" in text
       and "20 / 20" in text and "mass outside the box" in text)
    ok("... what carried the headline", text.count("= tracking G0 / P* ") == 4 and text.count(" x borrowing GM / G0 ") == 4)
    ok("... the ratio against the best configuration with 1,024 particles in the same sentence as the headline's, at both budgets", all(
        any(q.startswith(f"GM at {b['points']}: P* = {v['star']['name']}, W5 RMSE {v['star']['rmse']:.3f}. GM / P* {b['against_star']['ratio']:.3f} [") and
            f"GM / {v['published']['name']}, the best configuration with 1,024 particles" in q and f"{b['against_published']['ratio']:.3f} [" in q for q in lines) for v in r["P"]["cells"].values() for b in v["budgets"]))
    ok("... configuration 3 is called 8,192 particles, 4 16,384, and the counted evaluations stand beside the headline and in every row", "equal cost" not in text and "P2 with 8,192 particles" in text and
       "P4: P2 with 16,384 particles" in text and "24,576 parameter vectors" in text and "about 93,000; twice that in P4. This favours the paper" in text and text.count(
           "Simulator evaluations counted per batch after segment 1: P* ") == 4 and all(sum(line.startswith(f"| {k} ") and line.endswith(f"| {n} |") for line in lines) == 2 for k, n in (
               ("P3-B-BRPC-F", "90,011"), ("P4-B-BRPC-F", "90,011"), ("P1-BRPC-F", "7,000"))))
    ok("... what Amendment 1 wants said: no upper bound, partial restart and refresh, the refresh's noise, the constants, the choice in the paper's favour", all(w in text for w in (
        "NOT an upper bound", "partial restart and refresh on", "rebuilds the discrepancy with the current batch's noise", "random walk 0.08 or 0.1", "in the paper's favour", "effective sample size",
        "configurations 1 to 4, the constant hazard (PH) and both readings", "below 1 against every one of them")))
    ok("... no number that is none", "nan" not in text and "None" not in text and "inf" not in text.replace("informs", ""))
    changed = copy.deepcopy(r)
    changed["S"]["conditions"][0].update(value=1.234, holds=False)
    ok("a failed condition is shown as NO", "| 1.234 | <= 1.1 | NO |" in P.write(changed, whole, [], []))


# ------------------------------------------------------------------------------------------------------------ runner
def t_spec():
    RUN.precheck()
    ok("the constants of the code are the specification's", True)
    for where, k, v in ((M, "H", 0.03), (F, "ATOMS", 128), (F, "SAME_REGIME", 0.1), (J, "MEMORY_SHARE", 0.4), (A, "BLIND", 4096), (E, "POINTS", 65), (X, "RESAMPLES", 200), (F, "M_PRIOR", 0.4),
                        (A, "G0", replace(A.G0, stay=1024)), (R, "LIMITS", dict(R.LIMITS, first=1.2)), (R, "LIMITS", dict(R.LIMITS, headline=0.9)), (A, "MORE_PARTICLES", 4096), (A, "PUBLISHED_PARTICLES", 2048), (A, "CONTEST", A.PUBLISHED), (A, "G0_LARGER", replace(A.G0_LARGER, stay=8192)), (A, "G0_LARGER", replace(A.G0_LARGER, jump=1024)), (A, "MOST_PARTICLES", 8192),
                        (I, "REPEATS", 100), (I, "BATCHES", I.BATCHES[:3]), (I, "POINTS", (512, 1024)), (S, "MEAN_SEEDS", range(9700, 9711)), (R, "LIMITS", dict(R.LIMITS, reference=0.01)),
                        (R, "LIMITS", dict(R.LIMITS, integral_errors=4.0)), (R, "LIMITS", dict(R.LIMITS, integral_share=0.1)), (RUN, "CELLS", dict(RUN.CELLS, D3=32)), (RUN, "FIRST", 6100)):
        with patched(where, **{k: v}):
            refused(f"{k} = {str(v)[:40]}", "the constants are not those of", RUN.precheck)
    ok("a store at more than half of the posterior mass; two repetitions, the gate's four streams, 192 streams and eight of the factorised family", F.TAKES == 0.5 and A.REPS == 2 and A.GATE_STREAMS == 4 and sum(RUN.CELLS.values()) == 200)


def t_runner():
    real = RUN.launch({}, True)
    ok("the study: seeds from 6000, the specification's streams per cell and design", {c: (v[0], len(v)) for c, v in real["cells"].items()} == dict(
        S3=(6000, 16), S5=(6000, 16), D3=(6000, 64), D5=(6000, 32), N3=(6000, 16), N5=(6000, 16), U3=(6000, 16), U5=(6000, 16), F5=(6000, 8)) and real["design"] == RUN.asdict(S.Design()))
    refused("a study with settings", "the specification's seeds", RUN.launch, dict(streams=2), True)
    for g in (dict(), dict(streams=0), dict(streams=2, first=6000), dict(streams=2, first=9899), dict(streams=2, first=1090), dict(streams=2, first=9799), dict(streams=101)):
        refused(f"a development run with {g}", "a development run needs --streams", RUN.launch, g, False)
    refused("a design with an empty window", "a window is empty", RUN.launch, dict(streams=1, length=2), False)
    j = {p: RUN.jobs(p, real["cells"]) for p in RUN.PARTS}
    ok("jobs: 200 streams, 120 exact, 36 larger, 8 batches of jump integrals, 32 of the paper's code, the report", [len(j[p]) for p in RUN.PARTS] == [200, 120, 36, 8, 32, 1])
    ok("the jump integrals are those of the fixed development batches, the same in every launch", j["integrals"] == [f"{c}_{s}_J" for c in ("S5", "D5") for s in range(9880, 9884)] == RUN.jobs("integrals", {"S3": [9800]}))
    files = [f for p in RUN.PARTS for q in j[p] for f in RUN.files_of(q)]
    count = lambda end: sum(f.endswith(end) for f in files)
    ok("one result file per stream and arm, none twice", len(files) == len(set(files)) and count("_GM") == 192 and count("_G0") == 200 and count("_V1") == 48 and count("_E") == 120 and count("_G0x16") == 36
       and count("_G0+x16") == 16 and sum("_P" in f for f in files) == 16 * 21 + 16 * 26 and count("_stream") == 200 and count("_GMx4") == 80 and count("_G0x4") == 88 and count("_GSx4") == count("_GS") == 48
       and count("_J") == 8)
    for f, real_, words in ((RUN.DIR, False, "may not write"), (RUN.DIR + "/x", False, "may not write"), ("elsewhere", True, "writes to figs/recall/s24 only")):
        refused(f"writing to {f}", words, RUN.check_launch, RUN.ROOT / f, real_)
    with patched(RUN, uncommitted=lambda: [" M calib/x.py"]):
        refused("uncommitted files", "committed files", RUN.check_launch, RUN.ROOT / RUN.DIR, True)
    ok("what has to be committed: all of calib, every module of this package that a job imports, the launcher, the specification", {*RUN.COMMITTED} == {"calib", RUN.LAUNCHER, RUN.SPEC, *(
        f"tools/recall_multi/{p.name}" for p in HERE.glob("*.py") if not p.name.startswith(("test_", "faults_")))})
    found = RUN.unlisted
    ok("this process has imported nothing that the manifest would miss but the checks", [p for p in found()] == ["tools/recall_multi/test_v524.py"])
    with tempfile.TemporaryDirectory() as td, patched(RUN, unlisted=lambda: [p for p in found() if p != "tools/recall_multi/test_v524.py"]):
        given = dict(streams=1, visits=2, length=3, unseen=3)
        m = RUN.manifest(td, given, False, make=True)
        ok("manifest: seeds, design, constants, digests, versions, commit", m["development"] and m["cells"]["S3"] == [9800] and m["design"]["length"] == 3 and set(m["code"]) == {*RUN.CODE, RUN.LAUNCHER, RUN.SPEC,
           "calib/**/*.py"} and set(m["versions"]) == {"python", *RUN.LIBRARIES} and m["constants"]["guided"]["stay"] == 4096 and len(m["key"]) == 64 and "commit" in m)
        ok("the same launch again finds it", RUN.manifest(td, given, False, make=True) == m and RUN.manifest(td, {}, False, make=False) == m)
        refused("another launch in the folder", "different: given", RUN.manifest, td, dict(given, streams=2), False, True)
        refused("the study in a development folder", "the specification's seeds and design", RUN.manifest, td, {}, True, False)
        with patched(RUN, code=lambda: dict(m["code"], **{RUN.CODE[3]: "0"})):
            refused("code that has changed", f"code {RUN.CODE[3]}", RUN.manifest, td, {}, False, False)
        with patched(RUN, versions=lambda: dict(m["versions"], numpy="0")):
            refused("a library that has changed", "versions numpy", RUN.run_job, "F5_9800", td, False)
        with patched(F, ATOMS=128):
            refused("a constant that has changed", "constants", RUN.manifest, td, {}, False, False)
        refused("a job of another launch", "not a job of this launch", RUN.run_job, "S3_6000", td, False)
        refused("the report before the others", "the report comes last", RUN.run_job, "report", td, False)
        ok("no result file yet", not RUN.ended(td, "F5_9800") and RUN.files_of("F5_9800") == ["F5_9800_stream", "F5_9800_G0", "F5_9800_G0x4"])
        RUN.run_job("F5_9800", td, False)
        a = {f: (Path(td) / f"{f}.json").read_bytes() for f in RUN.files_of("F5_9800")}
        rec = {f: json.loads(v) for f, v in a.items()}
        st = S.make("F", 5, 9800, S.Design(visits=2, length=3, unseen=3))
        ok("a job writes its records: name, manifest, the stream's digest, two runs", RUN.ended(td, "F5_9800") and all(r["name"] == f and r["manifest"] == m["key"] and r["stream"] == st.digest for f, r in rec.items())
           and np.array_equal(rec["F5_9800_G0"]["mean"], [F.run(st, A.G0, k).mean for k in (0, 1)]) and np.array_equal(rec["F5_9800_stream"]["theta"], st.theta))
        (Path(td) / "F5_9800_G0.json").unlink()
        stamp = os.stat(Path(td) / "F5_9800_stream.json").st_mtime_ns
        with patched(RUN, compute=lambda s, arm, m_: dict(made_again=arm)):
            RUN.run_job("F5_9800", td, False)
        ok("resuming: only the missing arm is run", os.stat(Path(td) / "F5_9800_stream.json").st_mtime_ns == stamp and RUN.read_json(Path(td) / "F5_9800_G0.json")["made_again"] == "G0")
        (Path(td) / "F5_9800_G0.json").write_bytes(a["F5_9800_G0"])
        two, plan = [stream("S", 5, s) for s in (SEED, SEED + 1)], dict(cells=dict(S5=[SEED, SEED + 1]), design=RUN.asdict(SMALL))
        ok("GS takes the next stream of its cell, the last one the first, at both budgets", all(np.array_equal(RUN.compute(a_, k, plan)["mean"][0], A.particle(a_, k, 0, b_).mean) for a_, b_ in (two, two[::-1])
                                                                                              for k in ("GS", "GSx4")))
        RUN.run_job("F5_9800_E", td, False)
        RUN.run_job("F5_9800_x16", td, False)
        small = dict(m, cells={"F5": [9800]})
        asked = []
        with patched(I, compute=lambda c, s: asked.append((c, s)) or dict(cell=c, seed=s)):
            for q in RUN.jobs("integrals", {}):
                RUN.run_job(q, td, False)
            RUN.run_job("S5_9880_J", td, False)
        ok("a batch of jump integrals is a job with a record of its own, made once", asked == [(c, s) for c in ("S5", "D5") for s in range(9880, 9884)] and RUN.read_json(Path(td) / "D5_9883_J.json")["manifest"] == m["key"])
        cells, repeated_ = RUN.load(td, small)
        ok("the report's reader gives the jump integrals beside the cells", set(cells) == {"F5"} and [(v["cell"], v["seed"]) for v in repeated_] == asked)
        c = cells["F5"]
        ok("the report's reader: every arm of the stream, targets and windows", set(c.rec[9800]) == {"G0", "G0x4", "E", "G0x16"} and np.array_equal(c.target[9800], st.theta) and len(c.runs("G0x16", 9800)) == 1)
        for what, change, words in (("the record of another manifest", dict(manifest="0"), "not a record of this launch"), ("an arm on another stream", dict(stream="0"), "did not run on the same stream"),
                                    ("a record under another name", dict(name="F5_9801_G0"), "not a record of this launch")):
            RUN.write_json(Path(td) / "F5_9800_G0.json", dict(rec["F5_9800_G0"], **change))
            refused(what, words, RUN.load, td, small)
        RUN.write_json(Path(td) / "F5_9800_G0.json", rec["F5_9800_G0"])
        RUN.write_json(Path(td) / "S5_9880_J.json", dict(RUN.read_json(Path(td) / "S5_9880_J.json"), manifest="0"))
        refused("jump integrals of another manifest", "not a record of this launch", RUN.load, td, small)
        with patched(RUN, unlisted=lambda: ["tools/other.py"]):
            refused("a module that the manifest does not hold", "tools/other.py", RUN.run_job, "F5_9800_E", td, False) if (Path(td) / "F5_9800_E.json").unlink() is None else None
        RUN.write_json(Path(td) / "x.json", dict(a=np.array([1.5, math.nan]), b=np.int64(3), c=(True, None)))
        ok("records are strict JSON: a number that is none is null", json.loads((Path(td) / "x.json").read_text()) == dict(a=[1.5, None], b=3, c=[True, None]) and not list(Path(td).glob("*.tmp*")))


def t_launcher():
    launcher = RUN.ROOT / RUN.LAUNCHER
    text = launcher.read_text(encoding="utf-8")
    bash = lambda *a, **env: subprocess.run(["/bin/bash", str(launcher), *a], capture_output=True, text=True, cwd=RUN.ROOT, env={**{k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, **env})
    ok("the launcher is a whole script", subprocess.run(["/bin/bash", "-n", str(launcher)]).returncode == 0)
    real = RUN.launch({}, True)["cells"]
    ok("its text names the parts in their order with the numbers of their jobs", [v.split()[1:4] for v in text.splitlines() if v.startswith("#   ") and v.split()[1] in RUN.PARTS]
       == [[p, str(len(RUN.jobs(p, real))), "job" + "s" * (p != "report")] for p in RUN.PARTS] and f"for part in {' '.join(RUN.PARTS)}; do" in text)
    ok("one thread per process", all(f"{k}=1" in text for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS")))
    with tempfile.TemporaryDirectory() as td:
        for what, env, words in (("only one of the two development variables", dict(BRPC_V524_DEV="--streams 1"), "together"), ("no worker", dict(BRPC_V524_WORKERS="0", BRPC_V524_DEV="--streams 1", BRPC_V524_OUT=td), ">= 1"),
                                 ("the study's seeds in a development run", dict(BRPC_V524_DEV="--streams 1 --first 6000", BRPC_V524_OUT=td), "Nothing started"),
                                 ("... with three workers, which are accepted", dict(BRPC_V524_WORKERS="3", BRPC_V524_DEV="--streams 1 --first 6000", BRPC_V524_OUT=td), "the settings, the folder"),
                                 ("a development run in the study's folder", dict(BRPC_V524_DEV="--streams 1", BRPC_V524_OUT=RUN.DIR), "may not write")):
            r = bash(**env)
            ok(f"refused: {what}", r.returncode == 1 and words in r.stderr and "Nothing started" in r.stderr and not list(Path(td).iterdir()))


def t_smoke():
    d = os.environ.get("BRPC_V524_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V524_SMOKE to the folder of a finished development launch of s24_v524_run.sh")
        return
    d = Path(d)
    m = RUN.manifest(d, {}, False, make=False)
    ok("a development launch of this code: every part ended", all(RUN.ended(d, j) for p in RUN.PARTS for j in RUN.jobs(p, m["cells"])))
    cells, repeated_ = RUN.load(d, m)
    r, rec, text = R.evaluate(cells, repeated_), json.loads((d / "report.json").read_text()), (d / "report.md").read_text()
    ok("the report's readings come out again from the records", json.loads(json.dumps(RUN.plain(r))) == rec["readings"] and rec["text"] == hashlib.sha256(text.encode()).hexdigest() and rec["development"])
    ok("... and it says that it is a development run", "**DEVELOPMENT RUN" in text)
    ok("the jump integrals of the fixed batches hold", all(c["holds"] for c in R.jump_integrals(repeated_)))
    with patched(R, gate=lambda *_: dict(holds=True, conditions=[], beside=[], changes=[])):
        r = R.evaluate(cells, repeated_)
    ok("all other readings can be evaluated on real records", all(r[k]["conditions"] for k in "SMNUP") and "nan" not in P.write(r, cells, R.outcome(r), []))
    log = (d / "s24_v524_run.log").read_text().splitlines()
    ok("the log and the jobs' words hold no result", all(v.split()[0] in ("START", "PART", "DONE", "ALLDONE") for v in log) and all(p.read_text().startswith("v5.24 stage 1: ") and len(
        p.read_text().splitlines()) == 1 for p in d.glob("*.txt")))


TESTS = (t_family, t_streams, t_draws, t_exact, t_jump, t_integrals, t_evidence, t_halved, t_budgets, t_shared, t_memory, t_restarts, t_look, t_cost, t_others, t_paper, t_scores, t_path, t_gate, t_readings, t_report, t_spec, t_runner,
         t_launcher, t_smoke)


def main(argv=None) -> int:
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'the named' if asked else 'all'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
