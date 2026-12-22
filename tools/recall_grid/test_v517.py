"""Checks of v5.17 (particles.py, exact.py, arms.py, gen_v517.py, timing.py, run_v517.py, summarize_v517.py, noise_v517.py, the launcher;
specification docs/notes/v517_spec.md).  Run from the repository root:

    python -m tools.recall_grid.test_v517 [t_schemes ...]

Development seeds (9000 ..) and split ids (950 ..) only, except t_grid, which rebuilds one saved redraw of v5.16 (seed 1080, split 400; skipped
where figs/ is not there).  Nothing is printed about how the grid compares in accuracy with the particle filters on a fresh stream.
BRPC_V517_SMOKE = the folder of a development launch adds t_smoke (its numbers against loops over the raw records; none is printed)."""
from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.optimize import brentq
from scipy.stats import chi2, kstest, truncnorm

from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from tools.recall_const import arms as A16
from tools.recall_const import grid
from tools.recall_const import stress as T
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore import gen_v514 as G4
from tools.recall_explore.test_recall_explore import ok, quiet, refused, whole

from . import arms as A
from . import exact as E
from . import gen_v517 as G
from . import noise_v517 as NOISE
from . import particles as P
from . import run_v517 as RUN
from . import summarize_v517 as Z
from . import timing as TM

LAUNCHER = C.ROOT / RUN.LAUNCHER
DEV, SPLIT = 9000, 950
nan = float("nan")
mean = lambda v: sum(v) / len(v) if len(v) else nan
same = lambda a, b: json.dumps(D._clean(a)) == json.dumps(D._clean(b))               # nan = nan
col = lambda rows, arm, law, k=0: np.array([(r["out"][arm][law] or r["out"][arm]["flat"])[k] for r in rows])     # k: 0 mean, 1 sd, 2 and 3 the ends


class Toy:
    """y = theta x + noise on theta in [0, 3]: the smallest problem dim_screen.ThetaPF takes."""
    kind, dth, dx, sigma_floor, err_scale, err_zero = "toy", 1, 1, 0.5, 1.0, 0.0
    lo, hi = np.zeros(1), np.full(1, 3.0)

    def ysim(self, X, TH):
        return np.asarray(TH, float).reshape(-1, 1) * np.asarray(X, float).reshape(1, -1)


def toy(scheme: str, M_: int = 64, q: float = 0.05, h: float = 0.02, seed: int = 0, truth=()) -> P.Filter:
    """A toy filter with one batch of four rows per entry of truth."""
    pf, r = P.Filter(Toy(), dict(q=q, h=h), M_, scheme, (seed, 1)), np.random.default_rng(5)
    x = np.array([0.4, 0.6, 0.8, 1.0])
    for th in truth:
        pf.add_batch(x[:, None], th * x + 0.5 * r.standard_normal(4), 0.0)
    return pf


# ------------------------------------------------------------------------------------------------ the schemes
def t_schemes():
    """Every scheme keeps E[offspring] = M W and, for every single particle, the transition's own law."""
    n, m, r = 20000, 64, np.random.default_rng(1)
    w = r.dirichlet(np.full(m, 0.5))
    old = D.ThetaPF(Toy(), 0.5, "floor", q=0.05, hazard=0.02, M=m, seed=(0,))
    for s in P.SCHEMES:
        pf, g = toy(s), np.random.default_rng(2)
        N = np.array([np.bincount(pf.ancestors(w, g), minlength=m) for _ in range(n)])
        z = (N.mean(0) - m * w) / np.maximum(N.std(0, ddof=1) / math.sqrt(n), 1e-9)
        off = np.abs(N - m * w).max()
        ok(f"{s}: a particle of weight W has on average M W descendants (largest |z| of 64: {np.abs(z).max():.1f}), never more than {off:.2f} away "
           + ("(more than 1: independent uniforms in the strata)" if s == "ancestors" else "(less than 1: one uniform for all)"),
           np.abs(z).max() < 4.5 and (1 < off < 2 if s == "ancestors" else off < 1) and (N.sum(1) == m).all())
        # who is redrawn and where: with a tiny q the others stay
        pf = toy(s, q=1e-6)
        th = np.linspace(0.0, 3.0, m)[:, None]
        count, at, K = np.zeros(m), [], []
        for _ in range(n):
            new = pf.move(th, g)
            i = np.flatnonzero(np.abs(new - th)[:, 0] > 1e-4)
            count[i] += 1
            at += [(j, float(new[j, 0])) for j in i]
            K.append(len(pf.redrawn))
        p, i, x = 0.02 * (1 - 2e-4 / 3), np.array([a for a, _ in at]), np.array([b for _, b in at])
        z = (count - n * p) / math.sqrt(n * p * (1 - p))
        ks = [kstest(x[(i >= a) & (i < a + 16)] / 3.0, "uniform").pvalue for a in range(0, m, 16)]
        rho = np.corrcoef(i, x)[0, 1] * math.sqrt(len(x))
        ok(f"{s}: every one of the 64 particles is redrawn with probability h = 0.02 (chi-square p {chi2.sf((z ** 2).sum(), m):.2f}, largest |z| "
           f"{np.abs(z).max():.1f}), the first quarter as the last; a redrawn one is uniform on the box whatever its number (p {min(ks):.2f} or "
           f"more, "
           f"correlation z {rho:.1f})", chi2.sf((z ** 2).sum(), m) > 1e-3 and np.abs(z).max() < 4.5 and min(ks) > 1e-3 and abs(rho) < 4)
        K = np.array(K)
        ok(f"... redraws per step: mean {K.mean():.3f} (M h = 1.28), " + ("1 or 2 (randomised rounding)" if s == "redraws" else f"0 to {K.max()}"),
           abs(K.mean() - 1.28) < 4 * max(K.std(), 0.4) / math.sqrt(n) and (set(K) == {1, 2}) == (s == "redraws"))
        # the whole law of a step from one point, near the edge and inside, with the filter's q and h
        big, worst = toy(s, 4096), 0.0
        for x0 in (0.0, 0.04, 1.7, 3.0):
            v = np.concatenate([big.move(np.full((4096, 1), x0), g)[:, 0] for _ in range(25)])
            law = truncnorm((0 - x0) / 0.05, (3 - x0) / 0.05, loc=x0, scale=0.05)
            worst = max(worst, kstest(v, lambda y: 0.98 * law.cdf(y) + 0.02 * y / 3.0).statistic)
        ok(f"{s}: a step from a point has the law 0.98 truncated normal + 0.02 uniform, at the edges too (largest distance of the distribution "
           f"functions "
           f"{worst:.4f} over 102,400 draws)", worst < 1.95 / math.sqrt(102400))
        # resampling and moving together, a function far from the particles
        f, y = (lambda t: np.exp(-0.5 * ((t - 2.6) / 0.1) ** 2)), np.linspace(0, 3, 30001)
        base = np.sort(np.random.default_rng(3).normal(0.8, 0.1, m))[:, None]
        want = 0.02 * np.trapezoid(f(y), y) / 3.0                              # no Gaussian step reaches it
        pf = toy(s)
        v = np.array([f(pf.move(base[pf.ancestors(w, g)], g)).mean() for _ in range(n)])
        ok(f"{s}: resample and move: the particles' mean of a function that only redraws reach is right on average ({v.mean() / want:.3f} +- "
           f"{v.std() / want / math.sqrt(n):.3f} of its expectation; sd of one step {v.std() / want:.2f})",
           abs(v.mean() - want) < 4 * v.std() / math.sqrt(n))
    g1, g2, th = np.random.default_rng(4), np.random.default_rng(4), r.uniform(0, 3, (m, 1))
    a, b = toy("systematic").move(th, g1), old.move(th, g2)
    ok("systematic: ThetaPF.move bit for bit, and as many random numbers used", np.array_equal(a, b) and g1.random() == g2.random())
    pf, g, bad = toy("redraws", 1024), np.random.default_rng(6), 0
    for _ in range(300):
        pf.move(np.full((1024, 1), 1.0), g)
        k = len(pf.redrawn)
        bad += k not in (20, 21) or sorted((pf.redrawn * k / 3.0).astype(int)) != list(range(k))
    ok("redraws at 1,024 particles: 20 or 21 (M h = 20.48), one in each of as many equal strata of the box", not bad)
    pf, g, order = toy("redraws", 1024), np.random.default_rng(7), []
    for _ in range(400):
        pf.move(np.zeros((1024, 1)), g)          # redrawn: in the order of the particles
        order.append(np.corrcoef(np.arange(len(pf.redrawn)), pf.redrawn)[0, 1])
    ok(f"... handed out in random order: no trend between the chosen particles' number and their stratum (mean correlation {np.mean(order):+.3f})",
       abs(np.mean(order)) < 4 * np.std(order) / math.sqrt(len(order)))


    for s in P.SCHEMES:
        pf, seen = toy(s, truth=(1.0,) * 12), []
        pf.ancestors, pf.move = (lambda w_, g_, f=pf.ancestors: (seen.append("A"), f(w_, g_))[1]), (lambda x, g_, f=pf.move: (seen.append("M"),
                                                                                                                              f(x, g_))[1])
        pf.close_segment(0, 11)
        k = len(seen)
        P.Run(pf, [1, 2]).upto(3, 8, None, 0.25).next(9)
        ok(f"{s}: the scheme draws the ancestors and the moves at every step of the history filter (11) and of a query filter (6)",
           seen == ["A", "M"] * 17 and k == 22)


def t_evidence():
    """Unbiased evidence of every scheme, flat and borrowing, against the exact value on a fine grid."""
    truth = (0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.9, 0.9, 1.9, 1.9)                    # a closed segment 0-5, a query segment 6-9 with a jump inside
    g, n = grid.Grid(0.0, 3.0, 4801), 6000
    for s in P.SCHEMES:
        pf = toy(s, truth=truth)
        pf.close_segment(0, 5)
        dyn = grid.Dynamics(g, pf.q[0], pf.h)
        L = [pf.loglik(t, g.x[:, None]) for t in range(6, 10)]
        exact = float(np.exp(grid.log_z(dyn.run(g.U, L))))
        b = np.ones(len(g.x))                    # E[L_7 L_8 L_9 | theta_6]: backwards on the grid, read off at the stored particles
        for l in L[:0:-1]:
            v = b * np.exp(l)
            b = (1 - pf.h) * (g.kernel(pf.q[0]) @ v) + pf.h * (g.w @ v)
        beta = np.exp(L[0]) * b
        x, w = pf.smo[0]
        hist = float(w @ np.interp(x[:, 0], g.x, beta))
        want = dict(flat=exact, borrowing=0.25 * exact + 0.75 * hist)
        one = lambda i, sel: math.exp(sum(u for u, in P.Run(pf, [i, 9]).upto(6, 9, sel, 0.25).steps))
        for what, sel in (("flat", None), ("borrowing", (np.array([0]), np.ones(1)))):
            v = np.array([one(i, sel) for i in range(n)]) / want[what]
            ok(f"{s}, {what}: the mean of {n} evidence estimates from 64 particles over four batches with an unmarked jump = the exact value "
               f"({v.mean():.3f} +- {v.std() / math.sqrt(n):.3f} of it; one run's sd {v.std():.2f})", abs(v.mean() - 1) < 4 * v.std() / math.sqrt(n)
               and v.std() / math.sqrt(n) < 0.02)
    # on a development stream: the arms' lam against the grid's evidence ratio
    st = G.four(DEV)
    segs = T.segments(st.changes, 96)
    sh = A.Shared(st.batches)
    rows, _ = A.run(sh, segs, dict(grid=A.GridArm(sh, 1201), **{s: A.ParticleArm(sh, 1024, s, DEV, 11) for s in P.SCHEMES}))
    lz = np.array([r["out"]["grid"]["ev"] for r in rows if r["sel"] and r["n"] <= 6])
    exact = np.log(0.25 + 0.75 * np.exp(lz))
    for s in P.SCHEMES:
        lam = np.array([r["out"][s]["ev"] for r in rows if r["sel"] and r["n"] <= 6])
        d = np.log(lam / (1 - lam)) - exact
        ok(f"{s}: lam at {len(d)} fired queries of a development stream = Z(R) / (Z(R) + Z(U)) of the grid (log ratio: mean difference "
           f"{d.mean():+.3f}, sd "
           f"{d.std():.3f})", abs(d.mean()) < 0.05 and d.std() < 0.15 and len(d) > 25)


def t_history():
    """The history filter and smoother: ThetaPF's, and for the other schemes the grid's stored laws on average."""
    st = G.four(DEV)
    sh = A.Shared(st.batches)
    sh.arrive(11)
    prob, S = sh.prob, sh.S
    for m in (1024, 2100):
        a = P.Filter(prob, S, m, "systematic", (1, 2), data=sh.lik.data)
        b = D.ThetaPF(prob, prob.sigma_floor, "floor", q=S["q"], hazard=S["h"], M=m, seed=(1, 2))
        b.data = sh.lik.data
        for f in (a, b):
            f.close_segment(0, 11)
            f.close_segment(6, 11)               # the generator runs on
        d = max(np.abs(a.smo[t][1] - b.smo[t][1]).max() for t in range(12))
        ok(f"M = {m}: close_segment = ThetaPF's " + ("bit for bit" if m <= 2048
                                                     else f"(its two-pass form: weights within {d:.0e})") + "; the same particles",
           all(np.array_equal(a.smo[t][0], b.smo[t][0]) for t in range(12)) and (d == 0 if m <= 2048 else d < 1e-15) and a.hist_ess == b.hist_ess)
    th, th2 = a.smo[3][0], a.smo[4][0]
    ok("... the transition matrix = ThetaPF.trans_pdf bit for bit", np.array_equal(a._transition(th, th2), b.trans_pdf(th, th2)))
    arm = A.GridArm(sh, 1201)
    arm.close(0, 11)
    z = lambda x: prob.err_zero + prob.err_scale * x
    want = np.array([z(np.exp(arm.laws[t]) @ arm.g.x) for t in range(12)])
    for s in P.SCHEMES:
        v = []
        for i in range(40):
            f = P.Filter(prob, S, 256, s, (i, 3), data=sh.lik.data)
            f.close_segment(0, 11)
            v.append([float(z(f.smo[t][1] @ f.smo[t][0][:, 0])) for t in range(12)])
        v = np.array(v)
        e = np.abs(v.mean(0) - want) / (v.std(0, ddof=1) / math.sqrt(len(v)))
        ok(f"{s}: the smoothed means of a closed segment (40 runs of 256 particles) spread around the grid's stored laws (largest |z| {e.max():.1f}; "
           f"one run's "
           f"sd {v.std(0).max():.3f} min at most)", e.max() < 4.5)


def t_runs():
    """The standard arm is the existing implementation at n <= 6, number for number, and has its law afterwards; so has the version for the timing."""
    st = G.four(DEV + 1)
    for cond in ("true", "missed"):
        segs = T.segments(G.boundaries(cond, 96, st.changes), 96)[:4]
        sh = A.Shared(st.batches)
        rows, _ = A.run(sh, segs, dict(std=A.ParticleArm(sh, 1024, "systematic", DEV + 1, 5), old=A.Existing(sh, segs, DEV + 1, 5)))
        a, b = ([r["out"][x] for r in rows if r["n"] <= 6] for x in ("std", "old"))
        keys = ("flat", "borrow", "ev", "ess")
        late = [(r["out"]["std"], r["out"]["old"]) for r in rows if r["n"] > 6]
        ok(f"{cond}: standard arm = core.Bank at every query with n <= 6 ({len(a)}, {sum(r['sel'] is not None for r in rows if r['n'] <= 6)} with "
           f"history): flat "
           "and borrowing mean, sd, interval, evidence, effective sample size, bit for bit", all(x[k] == y[k] for x, y in zip(a, b) for k in keys)
           and all(x.get("ess_b") == y.get("ess_b") for x, y in zip(a, b)) and any(x["borrow"] for x in a))
        ok(f"... at n > 6 other random numbers ({len(late)} queries): it goes on with the filter of n = 6 where the existing code replays the segment",
           all(x["flat"][0] != y["flat"][0] for x, y in late) and all(x["ev"] == y["ev"] for x, y in late))
    q = G.real("R20", DEV, SPLIT)                # segments of six and of four batches: the short ones are closed too, though they leave no entrance
    segs, sid = T.segments(q.changes, 60), G.sids("R20", DEV, q.label)
    sh = A.Shared(q.batches)
    rows, _ = A.run(sh, segs, {(x, r): A.ParticleArm(sh, 1024, "systematic", DEV, sid[r]) if x == "std" else A.Existing(sh, segs, DEV, sid[r])
                               for x in ("std", "old") for r in (0, 2)})
    ok("R20, repetitions 0 and 2: all 60 queries (none beyond n = 6) of the standard arm = the existing implementation's, bit for bit, borrowing at "
       f"{sum(r['sel'] is not None for r in rows)}", all(r["out"]["std", i][k] == r["out"]["old", i][k] for r in rows for i in (0, 2)
                                                         for k in ("flat", "borrow", "ev"))
       and any(r["sel"] for r in rows) and {n for _, n in segs} == {4, 6} and rows[0]["out"]["std", 0]["flat"] != rows[0]["out"]["std", 2]["flat"])
    # the same law of every estimate: one segment with an unmarked change, 150 runs of 256 particles each way
    segs, m = [(0, 12), (12, 24)], 256
    sh, n = A.Shared(st.batches), 150
    ways = dict(std=lambda i: A.ParticleArm(sh, m, "systematic", i, 6), once=lambda i: A.ParticleArm(sh, m, "systematic", i, 6, once=True),
                old=lambda i: A.Existing(sh, segs, i, 6, m))
    out = {k: [] for k in ways}
    for i in range(n):
        rows, _ = A.run(sh, segs, {k: f(i) for k, f in ways.items()})
        for k in out:
            out[k].append([[r["out"][k]["flat"][0], (r["out"][k]["borrow"] or r["out"][k]["flat"])[0]] for r in rows if r["seg"] == 1])
    v = {k: np.array(x) for k, x in out.items()}                               # [runs, batches, laws]
    for k in ("std", "once"):
        z = (v[k].mean(0) - v["old"].mean(0)) / np.sqrt((v[k].var(0, ddof=1) + v["old"].var(0, ddof=1)) / n)
        on = v["old"].std(0) > 1e-3
        ratio = (v[k].std(0) / np.maximum(v["old"].std(0), 1e-9))[on]
        ok(f"{'the standard arm' if k == 'std' else 'the version for the timing (flat in one pass, common random numbers)'} has the law of the "
           f"existing one: over "
           f"24 batches with an unmarked change in the middle, {n} runs each, flat and borrowing: means (largest |z| {np.abs(z).max():.1f}), spreads "
           f"(mean ratio "
           f"{ratio.mean():.2f})", np.abs(z).max() < 4.5 and 0.85 < ratio.mean() < 1.18)
    a = A.ParticleArm(sh, m, "systematic", 3, 6, once=True)
    b = A.ParticleArm(sh, m, "systematic", 3, 6)
    ra, rb = A.run(sh, segs, dict(x=a))[0], A.run(sh, segs, dict(x=b))[0]
    ok("... it differs from the scored one in numbers only: the same stored laws, and at n = 1 the same query numbers", all(
        np.array_equal(a.pf.smo[t][1], b.pf.smo[t][1]) for t in range(12))
        and all(x["out"]["x"]["flat"] == y["out"]["x"]["flat"] and x["out"]["x"]["borrow"]
                                                                                  == y["out"]["x"]["borrow"] for x, y in zip(ra, rb) if x["n"] == 1))
    steps = lambda arm: (lambda c: (A.run(sh, segs, dict(x=arm)), c)[1])([])
    calls, real = [], P.Filter.loglik
    try:
        P.Filter.loglik = lambda self, t, th: (calls.append(t), real(self, t, th))[1]
        counts = []
        for once in (True, False):
            calls.clear()
            A.run(sh, segs, dict(x=A.ParticleArm(sh, 64, "systematic", 3, 6, once=once)))
            counts.append(len(calls))
    finally:
        P.Filter.loglik = real
    fired = [r["sel"] is not None for r in ra if r["seg"] == 1]
    ok(f"likelihood evaluations over the two segments: {counts[0]} for the timing, {counts[1]} as scored (12 for the closed segment; flat 12 + 24 "
       f"against 27 + 39; "
       "borrowing 21 + 18 in both where the rule fires throughout)", counts[1] - counts[0] == 2 * 15
       and (not all(fired) or counts[0] == 12 + 36 + 39))


def t_converge():
    """Every scheme has the grid's posterior as its limit, also right after an unmarked change (a development redraw of R4, historical rows)."""
    st = G.real("R4", DEV, SPLIT)
    sh = A.Shared(st.batches)
    sh.arrive(23)
    g = A.GridArm(sh, 1201)
    want = np.array([g.query(0, n, None, False)["flat"][0] for n in range(1, 25)])             # the change at batch 12 is not told
    for s in P.SCHEMES:
        off = {}
        for m, runs in ((256, 60), (8192, 14)):
            v = np.array([[a.query(0, n, None, False)["flat"][0] for n in range(1, 25)]
                          for a in (A.ParticleArm(sh, m, s, i, 8) for i in range(runs))])
            off[m] = (np.sqrt(((v - want) ** 2).mean(0)), np.abs(v.mean(0) - want) / np.maximum(v.std(0, ddof=1) / math.sqrt(runs), 1e-3))
        a, b = off[256][0][12:14].max(), off[8192][0][12:14].max()
        ok(f"{s}: over 24 batches with an unmarked change in the middle the flat estimates of 8,192 particles spread around the grid's posterior "
           f"means (largest |z| "
           f"{off[8192][1].max():.1f} of 24); one run's root mean square distance to them in the two batches after the change falls from {a:.2f} min "
           f"with 256 particles to "
           f"{b:.2f}", off[8192][1].max() < 4.5 and b < 0.45 * a)


# ------------------------------------------------------------------------------------------------ the grid
def t_exact():
    """Interval ends: exact inversion of the piecewise linear density."""
    g, r = grid.Grid(0.0, 3.0), np.random.default_rng(1)
    log = lambda f: np.log(np.maximum(f, 1e-300)) + g.U
    lo, hi = E.ends(g, log(np.maximum(1 - np.abs(g.x - 1.0) / 0.5, 0.0)))
    q = 0.5 + 0.5 * math.sqrt(0.05)
    ok(f"a triangular density: the ends to rounding ({abs(lo - q):.0e}, {abs(hi - (2 - q)):.0e})", max(abs(lo - q), abs(hi - (2 - q))) < 1e-12)

    def cdf(f, x):                               # the integral of the line through the points, cell by cell, by hand
        dx, out = g.x[1] - g.x[0], 0.0
        for i in range(len(f) - 1):
            u = min(max(x - g.x[i], 0.0), dx)
            out += f[i] * u + 0.5 * (f[i + 1] - f[i]) / dx * u * u
            if u < dx:
                break
        return out
    small, worst, linear = grid.Grid(0.0, 3.0, 61), 0.0, 0.0
    g = small
    for k in range(40):
        f = r.gamma(0.4, size=61) * (r.random(61) < 0.6)                        # rough, with empty cells
        f[r.integers(61)] += 1.0
        a = np.where(f > 0, np.log(np.maximum(f, 1e-300)), -np.inf) + small.U
        total = cdf(f, 3.0)
        v = E.ends(small, a, (0.025, 0.4, 0.975))
        worst = max(worst, *(abs(cdf(f, x) / total - p) for x, p in zip(v, (0.025, 0.4, 0.975))))
        root = brentq(lambda x: cdf(f, x) / total - 0.975, 0.0, 3.0, xtol=1e-14)
        linear = max(linear, abs(small.stats(a)[3] - v[2]))
        worst = max(worst, abs(cdf(f, root) - cdf(f, v[2])) / total)
    ok(f"40 rough densities with empty cells: the mass below each end is the asked one ({worst:.0e}) by a cell-by-cell integral and a root finder; "
       f"v5.16's "
       f"rule is up to {linear:.3f} away (cells of 0.05)", worst < 1e-12 and linear > 1e-3)
    for a, want in ((np.where(np.arange(61) == 0, 0.0, -np.inf), (0.0, 0.05)), (np.where(np.arange(61) == 60, 0.0, -np.inf), (2.95, 3.0)),
                    (np.where(np.arange(61) == 30, 0.0, -np.inf), (1.45, 1.55)), (small.U, (0.0, 3.0))):
        v = E.ends(small, a)
        ok(f"... a law on one point, at the edges too, or uniform: ends {v[0]:.4f}, {v[1]:.4f} inside its support", want[0] < v[0] < v[1] < want[1])
    st, p = T.make("R4", DEV, SPLIT), A.C.context().prob
    sh, d, wide = A.Shared(st.batches), [], []
    rows, _ = A.run(sh, [(0, 12), (12, 12), (24, 12)], {k: A.GridArm(sh, k) for k in E.POINTS})
    for law in ("flat", "borrow"):
        d += [np.abs(col(rows, 1201, law, k) - col(rows, 4801, law, k)).max() for k in (2, 3)]
    arm = A.GridArm(sh, 1201)
    for t in range(12):
        a = (arm.g.U if t == 0 else arm.dyn.predict(a)) + arm.ll(t)
        wide.append(max(abs(x - y) * p.err_scale for x, y in zip(E.ends(arm.g, a), arm.g.stats(a)[2:])))
        ok_ = arm.g.stats(a)[:2] == E.stats(arm.g, a)[:2]
        if not ok_:
            break
    ok(f"a development redraw: ends of 1,201 and 4,801 points within {max(d):.4f} min; v5.16's rule up to {max(wide):.4f} min away; mean and sd are "
       f"v5.16's own "
       "numbers", max(d) < 0.003 and 1e-4 < max(wide) < 0.006 and ok_)
    q = T.replay(9003, 953, "plant1", 20)        # the case of consultation 33: theta constant over the five batches 10-14
    got = {}
    for k in (1201, 24001):
        s = A16.Stream(A16.plant(), q.batches[:15], [(10, 5)], 9003, 1, dynamics=("constant",), particles=False, points=k)
        a = s.grid.U + s.L[10:15].sum(0)
        got[k] = [p.err_zero + p.err_scale * x for x in (s.grid.stats(a)[3], E.ends(s.grid, a)[1])]
    ok(f"consultation 33's case (P20, seed 9003, split 953, batch 14, a narrow posterior; truth 10 min): upper end {got[1201][1]:.5f} min, v5.16's "
       f"rule "
       f"{got[1201][0]:.5f}, 24,001 points {got[24001][1]:.5f}: its three numbers",
       [round(got[1201][0], 5), round(got[1201][1], 5), round(got[24001][1], 5)]
       == [10.00209, 9.99944, 9.99744])


def saved16(part: str):
    f = C.ROOT / f"figs/recall/s16/v5.16/{part}_s1080_k400.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def t_grid():
    """The grid arm = v5.16's moving grid, with true and with wrong boundaries; the regression on its saved redraw."""
    p = C.context().prob
    q = D.ThetaPF(p, p.sigma_floor, q=0.05, hazard=0.02, M=1).q[0]
    a, b = ((f(p.lo[0], p.hi[0], n) for f in (E.Grid, grid.Grid)) for n in E.POINTS)
    ok("the transition matrices built in blocks of rows = v5.16's, bit for bit, at 1,201 and at 4,801 points", all(
        np.array_equal(x.kernel(q), y.kernel(q)) and x.kernel(q) is x.kernel(q) for x, y in (a, b)) and isinstance(A.grid_of(p, 1201), E.Grid))
    for part, seed, split in (("R4", DEV, SPLIT), ("R20", DEV + 1, SPLIT + 1)):
        st = G.real(part, seed, split)
        segs = T.segments(st.changes, len(st.theta))
        sh = A.Shared(st.batches)
        rows, _ = A.run(sh, segs, dict(g=A.GridArm(sh, 1201)))
        old = A16.run_stream(A16.Stream(A16.plant(), st.batches, segs, seed, 1, dynamics=("moving",), particles=False), segs)
        d = max(abs(x - y) for r, o in zip(rows, old) for law, c in (("flat", "moving flat"), ("borrow", "moving veto"))
                for x, y in zip((r["out"]["g"][law] or r["out"]["g"]["flat"])[:2], o["post"][c][:2]))
        e = max(abs(x - y) for r, o in zip(rows, old) for x, y in zip((r["out"]["g"]["borrow"] or r["out"]["g"]["flat"])[2:],
                                                                      o["post"]["moving veto"][2:]))
        z = max(abs(r["out"]["g"]["ev"] - o["lz"]["moving"][0]) for r, o in zip(rows, old) if r["sel"])
        sel = all((r["sel"] is None) == (o["sel"] is None) and (r["sel"] is None or (np.array_equal(r["sel"][0], o["sel"][0]) and np.array_equal(
            r["sel"][1], o["sel"][1]))) and (r["win"], r["k"], r["seg"], r["n"], r["t"]) == (o["win"], o["k"], o["seg"], o["n"], o["t"])
            for r, o in zip(rows, old))
        ok(f"{part}, seed {seed}: the grid arm = v5.16's moving grid at all {len(rows)} batches: selections equal, means and sds within {d:.0e} min, "
           f"log evidence "
           f"ratios {z:.0e}; its interval ends, interpolated otherwise, within {e:.4f} min", sel and d < 1e-12 and z < 1e-12 and 0 < e < 0.006
           and any(r["sel"] for r in rows))
    a, b = saved16("R4"), saved16("R4bounds")
    if a is None or b is None:
        print("SKIP  the saved redraw of v5.16 is not here (figs/ is not in the repository)")
        return
    st = G.real("R4", 1080, 400)
    sh, L, sid = A.Shared(st.batches), {}, G.sids("R4", 1080, st.label)[0]
    for cond in G.CONDITIONS["R4"]:
        rec = a if cond == "true" else b
        at = [i for i in range(len(rec["queries"]["n"])) if cond == "true" or rec["queries"]["condition"][i] == cond]
        segs, lab = G.labels(st, cond)
        rows, _ = A.run(sh, segs, dict(g=A.GridArm(sh, 1201, L), pf=A.ParticleArm(sh, 1024, "systematic", 1080, sid)))
        want = lambda c, k: np.array([rec["post"][c][k][i] for i in at])
        six = np.array([r["n"] <= 6 for r in rows])
        lz = np.array([nan if rec["lz"]["moving"]["veto"][i] is None else rec["lz"]["moving"]["veto"][i] for i in at])
        mine = np.array([nan if r["sel"] is None else r["out"]["g"]["ev"] for r in rows])
        lam = np.array([r["out"]["pf"]["ev"] or 0.0 for r in rows])
        d = max(np.abs(col(rows, "g", "flat") - want("moving flat", "mean")).max(),
                np.abs(col(rows, "g", "borrow") - want("moving veto", "mean")).max())
        ok(f"R4, seed 1080, split 400, {cond} boundaries: the grid arm = v5.16's saved study run at all {len(rows)} batches (means within {d:.0e} "
           f"min, evidence "
           f"{np.nanmax(np.abs(lz - mine)):.0e}); the first repetition of the standard arm = its saved particle filter at n <= 6, bit for bit, "
           f"evidence at every n",
           d < 1e-12 and np.nanmax(np.abs(lz - mine)) < 1e-12 and (np.isnan(lz) == np.isnan(mine)).all()
           and (col(rows, "pf", "flat")[six] == want("pf flat", "mean")[six]).all()
           and (col(rows, "pf", "borrow")[six] == want("pf veto", "mean")[six]).all()
           and lam.tolist() == [rec["queries"]["lam"][i] for i in at] and [x["theta"] for x in lab] == [rec["queries"]["theta"][i] for i in at]
           and (cond == "true" or [x["scored"] for x in lab] == [rec["queries"]["scored"][i] for i in at]))



# ------------------------------------------------------------------------------------------------ the streams and their boundaries
def t_streams():
    """The fresh streams are the specification's, their generators separate; the historical ones are v5.16's."""
    x, emu = G4.inputs(), R.emulator()
    known = {tuple(v) for v in np.round(emu.x_s(x), 9)}
    for name, f, k, batches, rows in (("four", G.four, 0, 96, 4), ("drift", G.drift, 3, 50, 20)):
        st, need = f(DEV), batches * rows
        X, y = np.concatenate([b["x"] for b in st.batches]), np.concatenate([b["y"] for b in st.batches])
        used = {tuple(v) for v in np.round(X, 9)}
        perm = np.random.default_rng([517, DEV, k]).permutation(1192)[:need]
        th = np.repeat(st.theta, rows)
        e = (y - np.array([float(emu.y_sim(a[None], [emu.theta_s(b)])[0, 0]) for a, b in zip(X, th)])) / 0.10
        want = np.random.default_rng([517, DEV, k + 1]).standard_normal(need)
        ok(f"{name}: {batches} batches of {rows} rows, {need} different input combinations of the 1,192, in the order of generator [517, seed, {k}]; "
           f"responses = "
           f"emulator at the batch's theta + 0.10 x the normals of generator [517, seed, {k + 1}] (sd {e.std():.3f})",
           [len(b["y"]) for b in st.batches] == [rows] * batches and len(used) == need and used <= known and np.allclose(X, emu.x_s(x[perm]), atol=0)
           and np.abs(e - want).max() < 1e-4 and all(abs(b["th"][0] - emu.theta_s(t)) < 1e-12 for b, t in zip(st.batches, st.theta)))
    a, b = G.four(DEV), G.drift(DEV)
    order = np.random.default_rng([517, DEV, 2]).permutation(4)
    ok("four: a permutation of 7, 14, 16, 24 min, then the same one again, 12 batches each; visits start, first x 3, revisit x 4; no change without "
       "a jump",
       a.theta.tolist() == [float((7, 14, 16, 24)[i]) for i in (*order, *order) for _ in range(12)]
       and a.visits == ["start"] + ["first"] * 3 + ["rev"] * 4
       and a.changes == [12, 24, 36, 48, 60, 72, 84] and all(a.theta[c] != a.theta[c - 1] for c in a.changes))
    phi = np.random.default_rng([517, DEV, 5]).uniform(0, 2 * math.pi)
    ok("drift: theta_t = 11.5 + 8.5 sin(2 pi t / 20 + phi), t = 0 .. 49, phi from its own generator; between 3 and 20 min, up to 2.7 min a batch",
       np.allclose(b.theta, [11.5 + 8.5 * math.sin(2 * math.pi * t / 20 + phi) for t in range(50)], atol=1e-12) and b.changes == []
       and 3 <= b.theta.min() < 3.2 and 19.8 < b.theta.max() <= 20 and 2.5 < np.abs(np.diff(b.theta)).max() < 2.7)
    seeds = range(20000, 20600)
    counts = np.unique([tuple(np.random.default_rng([517, s, 2]).permutation(4)) for s in seeds], axis=0, return_counts=True)[1]
    ph = [np.random.default_rng([517, s, 5]).uniform(0, 2 * math.pi) / (2 * math.pi) for s in seeds]
    ok(f"over 600 development seeds: all 24 orders (chi-square p {chi2.sf(((counts - 25.0) ** 2 / 25).sum(), 23):.2f}), phases uniform (p "
       f"{kstest(ph, 'uniform').pvalue:.2f})",
       len(counts) == 24 and chi2.sf(((counts - 25.0) ** 2 / 25).sum(), 23) > 1e-3 and kstest(ph, "uniform").pvalue > 1e-3)
    for part, n, segs in (("R4", 288, 24), ("R20", 60, 12), ("P4", 300, 6), ("P20", 60, 6)):
        st, w = G.real(part, DEV, SPLIT), T.replay(DEV, SPLIT, *G.REAL[part])
        ok(f"{part}: v5.8's redraw as v5.16 built it: {n} batches, {segs} segments, truths in minutes, {st.visits.count('rev')} revisits",
           len(st.batches) == n == len(st.theta) and len(st.visits) == segs == len(st.changes) + 1
           and all(np.array_equal(p["y"], q["y"]) for p, q in zip(
               st.batches, w.batches)) and set(np.round(st.theta, 6)) == set(float(v) for v in C.LEVELS) and st.visits.count("rev") == sum(
                   s["revisit"] for s in w.segments) and st.changes == [s["tau"] for s in w.segments[1:]])
    st, w = G.make("mode0", DEV), T.make("mode0", DEV + 1, 0.0)
    ok("mode0: the 1,200 rows in 60 batches whatever the seed, uninterrupted", len(st.batches) == 60 and all(
        np.array_equal(p["y"], q["y"]) for p, q in zip(st.batches, w.batches)) and st.changes == [] and np.array_equal(st.theta, w.theta))
    label = {p: G.real(p, DEV, SPLIT).label for p in G.REAL}
    every = [s for part in G.PARTS for seed in range(9000, 9040) for s in G.sids(part, seed, label.get(part))]
    ok(f"the four repetitions have different stream numbers, other ones for every part and seed ({len(every)}); the real parts' first is the "
       f"existing screen's",
       len(set(every)) == len(every) == 7 * 40 * 4 and G.sids("R4", 1080, label["R4"])[0] == D.stream_number("plant1-replay[SEMI-SYNTHETIC]", 1080,
                                                                                                             "real", ""))


def t_boundaries():
    """True, late and missed boundaries: what the arms are told, what they do with it, how the batches are labelled."""
    st = G.four(DEV)
    cut = {c: G.labels(st, c) for c in G.CONDITIONS["four"]}
    ok("four: true 12, 24, .., 84; late 14, 26, .., 86; missed 24, 48, 72 told, 12, 36, 60, 84 (the first included) not",
       [s[0] for s in cut["true"][0][1:]] == list(range(12, 85, 12)) and cut["delayed"][0] == [(0, 14), *((t, 12) for t in range(14, 75, 12)),
                                                                                               (86, 10)]
       and cut["missed"][0] == [(0, 24), (24, 24), (48, 24), (72, 24)])
    at = lambda c, t: {k: cut[c][1][t][k] for k in ("seg", "n", "lag", "told", "scored", "visit")}
    ok("labels.  Late: batch 12 is n = 13 of segment 0, lag 0 of a change that will be told; batch 14 is n = 1 at lag 2",
       at("delayed", 11) == dict(seg=0, n=12, lag=None, told=None, scored=0, visit="")
       and at("delayed", 12) == dict(seg=0, n=13, lag=0, told=1, scored=1, visit="")
       and at("delayed", 14) == dict(seg=1, n=1, lag=2, told=1, scored=1, visit=""))
    ok("... missed: batch 12 is n = 13, lag 0 of an untold change; batch 24 is n = 1, lag 0 of a told one; batch 35 lag 11, 36 untold again",
       at("missed", 12) == dict(seg=0, n=13, lag=0, told=0, scored=1, visit="") and at("missed", 24) == dict(seg=1, n=1, lag=0, told=1, scored=1,
                                                                                                             visit="")
       and at("missed", 35)["lag"] == 11 and at("missed", 36) == dict(seg=1, n=13, lag=0, told=0, scored=1, visit=""))
    ok("... true: every batch scored, visits by segment", all(x["scored"] == 1 for x in cut["true"][1])
       and [cut["true"][1][t]["visit"] for t in (0, 12, 47, 48, 95)]
       == ["start", "first", "first", "rev", "rev"] and at("true", 25) == dict(seg=2, n=2, lag=1, told=1, scored=1, visit="first"))
    few = dict(arms=("pf512", "pf1024 ancestors", "pf1024 redraws"), points=(1201,), reps=2)
    a = G.record("four", DEV, **few)
    keep = T.boundaries
    try:
        T.boundaries = lambda c, n, changes, alarms: list(changes)
        b = G.record("four", DEV, **few)
    finally:
        T.boundaries = keep
    row = lambda r, c: [i for i, x in enumerate(r["queries"]["condition"]) if x == c]
    cells = lambda r: [w for z in (*r["grid"].values(), *(v for u in r["pf"].values() for v in u)) for w in (z["flat"], z["borrow"])]
    take = lambda r, i: [[v[j] for j in i] for w in cells(r) for v in w.values()]
    ok("told the true boundaries, the code path of the late and of the missed condition gives the true one in every number of every arm (96 batches)",
       take(b, row(b, "true")) == take(b, row(b, "delayed")) == take(b, row(b, "missed")) == take(a, row(a, "true")))
    ok("before the first true change the three conditions agree in every number of every arm and repetition; at that batch none does",
       take(a, row(a, "true")[:12]) == take(a, row(a, "delayed")[:12]) == take(a, row(a, "missed")[:12])
       and all(w["mean"][12] != w["mean"][96 + 12] == w["mean"][192 + 12] for w in cells(a)))
    q, m = a["queries"], row(a, "missed")
    key = lambda i: (q["fired"][i], q["win"][i], q["k"][i])
    ok("a missed change starts no query: n runs on to 24, selection and firing stay those of n = 6", all(
        key(m[24 * g + n]) == key(m[24 * g + 5]) and q["n"][m[24 * g + n]] == n + 1 for g in range(4) for n in range(6, 24))
        and any(q["fired"][i] for i in m))
    sh = A.Shared(st.batches)
    arm = dict(g=A.GridArm(sh, 1201), p=A.ParticleArm(sh, 64, "systematic", DEV, 1))
    asked, S_ = [], A.Shared.select
    try:
        A.Shared.select = lambda self, ents, tau, n: (asked.append((tau, n, list(ents))), S_(self, ents, tau, n))[1]
        rows, _ = A.run(sh, cut["missed"][0], arm)
    finally:
        A.Shared.select = S_
    ents = lambda g: [e for i in range(g) for e in range(24 * i, 24 * i + 19)]
    seen = {int(e) for r in rows if r["sel"] for e in r["sel"][0]}
    ok("memory of merged segments: one entrance per window of six batches, those across the missed change included (0 .. 18, 24 .. 42, ..), asked at "
       "n = 1 .. 6 of the "
       f"next ones only; a law per closed batch in both kinds of arms ({len(seen)} entrances selected)",
       asked == [(24 * g, n, ents(g)) for g in (1, 2, 3)
       for n in range(1, 7)] and seen and sorted(arm["g"].laws) == sorted(arm["p"].pf.smo) == list(range(72)))


class Blind(dict):
    """A batch that remembers which of its fields were read."""
    read: set = set()

    def __getitem__(self, k):
        Blind.read.add(k)
        return super().__getitem__(k)


def t_blind():
    """No arm sees a truth, a level, or which boundaries are true."""
    st, r, seen, Blind.read = G.four(DEV), np.random.default_rng(3), [], set()
    few, S, real = dict(arms=("pf512", "existing"), points=(1201,), reps=1), A.Shared, G.make
    a = G.record("four", DEV, **few)
    other = SimpleNamespace(**dict(vars(st), batches=[Blind(b, th=r.normal(size=1), reg=int(r.integers(9)), rows=None) for b in st.batches],
                                   theta=st.theta[::-1].copy()))
    try:
        A.Shared = type("Spy", (S,), dict(__init__=lambda self, xy: (seen.append(xy), S.__init__(self, xy))[1]))
        G.make = lambda *k: other
        b = G.record("four", DEV, **few)
    finally:
        A.Shared, G.make = S, real
    num = lambda rec: [{k: w[k] for k in ("mean", "sd", "q025", "q975")} | {"ev": w.get("ev")}
                       for z in (*rec["grid"].values(), *(v for u in rec["pf"].values()
                       for v in u)) for w in (z["flat"], z["borrow"])]
    same_q = all(a["queries"][k] == b["queries"][k] for k in ("fired", "win", "k", "d2"))
    ok("inputs and responses are the only fields of a batch that are read; other truths and levels change no number of any arm, evidence or selection",
       Blind.read == {"x", "y"} and num(a) == num(b) and same_q and a["queries"]["theta"] != b["queries"]["theta"] and len(seen) == 1)
    got, keep = [], (A.GridArm, A.ParticleArm, A.Existing, A.run)
    try:
        A.GridArm = lambda *v, **k: (got.append(("grid", v[1:2], k)), keep[0](*v, **k))[1]
        A.ParticleArm = lambda *v, **k: (got.append(("pf", v[1:], k)), keep[1](*v, **k))[1]
        A.Existing = lambda *v, **k: (got.append(("old", v[1:], k)), keep[2](*v, **k))[1]
        A.run = lambda sh, segs, go: (got.append(("run", segs)), keep[3](sh, segs, go))[1]
        G.record("four", DEV, conditions=("missed",), **few)
    finally:
        A.GridArm, A.ParticleArm, A.Existing, A.run = keep
    sid, segs = G.sids("four", DEV)[0], [(0, 24), (24, 24), (48, 24), (72, 24)]
    ok("... an arm is given the stream's shared data, its own size and scheme, a seed, a stream number and the told boundaries, nothing else",
       got == [("grid", (1201,), {}), ("pf", (512, "systematic", DEV, sid), {}), ("old", (segs, DEV, sid), {}), ("run", segs)])


def t_records():
    """What a record holds against what the arms return."""
    r = G.record("four", DEV, arms=("pf512", "pf1024 redraws"), points=(1201,), reps=2, conditions=("delayed",))
    st = G.four(DEV)
    sh, (segs, lab) = A.Shared(st.batches), G.labels(st, "delayed")
    sid = G.sids("four", DEV)
    rows, _ = A.run(sh, segs, dict(g=A.GridArm(sh, 1201), a=A.ParticleArm(sh, 512, "systematic", DEV, sid[1]),
                                   b=A.ParticleArm(sh, 1024, "redraws", DEV, sid[0])))
    z = dict(g=r["grid"]["1201"], a=r["pf"]["pf512"][1], b=r["pf"]["pf1024 redraws"][0])
    bad = []
    for i, w in enumerate(rows):
        th = st.theta[w["t"]]
        for k, o in w["out"].items():
            for law in ("flat", "borrow"):
                m, sd, lo, hi = o[law] or o["flat"]
                c = z[k][law]
                bad += [(i, k, law)] * int([c["mean"][i], c["sd"][i], c["q025"][i], c["q975"][i], c["cov"][i]] != [m, round(sd, 6), round(lo, 6),
                                                                                                                   round(hi, 6), int(lo <= th <= hi)])
            bad += [(i, k, "ev")] * int(z[k]["borrow"]["ev"][i] != o["ev"])
            if k != "g":
                pos = None if o["redrawn"] is None else sh.prob.err_zero + sh.prob.err_scale * o["redrawn"]
                want = (None, None) if pos is None else (len(pos), sum(abs(p - th) <= 0.5 for p in pos))
                bad += [(i, k, "redraws")] * int((z[k]["flat"]["redraws"][i], z[k]["flat"]["near"][i]) != want or z[k]["flat"]["ess"][i] != o["ess"]
                                                 or z[k]["borrow"]["ess"][i] != o.get("ess_b"))
        own = None if w["sel"] is None else sum(v for e, v in zip(*w["sel"]) if st.theta[e] == th)
        bad += [(i, "wtrue")] * int((own is None) != (r["queries"]["wtrue"][i] is None)
                                    or (own is not None and abs(own - r["queries"]["wtrue"][i]) > 1e-12))
    red = np.array([v for v in z["b"]["flat"]["redraws"] if v is not None])
    r_, chance = np.random.default_rng(1), {}
    for a, (m, scheme) in G.ARMS.items():        # where the redraws of the arms fall, on the box itself: minutes anywhere between 1.5 and 29.5
        pf = P.Filter(sh.prob, sh.S, m, scheme, (1,), data=[])
        hit = [abs(sh.prob.err_zero + sh.prob.err_scale * pf.redrawn - v).min(initial=99) > 0.5
               for v in r_.uniform(1.5, 29.5, 3000 if m < 4096 else 1500)
               if len(pf.move(np.zeros((m, 1)), r_))]
        chance[a] = (np.mean(hit), Z.empty(a), math.sqrt(Z.empty(a) * (1 - Z.empty(a)) / len(hit)))
    ok("the chance of a minute without a redrawn particle, as the tables expect it: " + ", ".join(f"{a} {y:.3f} ({x:.3f} drawn)"
                                                                                                  for a, (x, y, _) in chance.items()),
       all(abs(x - y) < 4 * se for x, y, se in chance.values()) and round(chance["pf1024"][1], 3) == 0.493 and round(chance["pf4096"][1], 3) == 0.059)
    ok(f"the columns of a record = the arms' numbers run on their own (so no arm or repetition depends on the others): estimates, intervals, "
       f"coverage, evidence, "
       f"effective sizes, redraws and those near the truth, the selection's weight on the right level ({len(rows)} batches); none of redraws at n = 1",
       not bad and [i for i, v in enumerate(z["b"]["flat"]["redraws"]) if v is None] == [i for i, x in enumerate(lab) if x["n"] == 1]
       and set(red) == {20, 21}, str(bad[:5]))
    d = G.record("drift", DEV, arms=("pf512",), points=(1201,), reps=2)
    ok("drift: no history, so no firing, and the borrowing columns are flat's", not any(d["queries"]["fired"])
       and d["grid"]["1201"]["borrow"]["mean"] == d["grid"][
        "1201"]["flat"]["mean"] and set(d["queries"]["lag"]) == {None} and max(d["queries"]["n"]) == 50 and all(d["queries"]["scored"]))
    R_ = Z.Cells(dict(r, pf={k: v for k, v in r["pf"].items()}))
    s, q = R_.score("delayed"), r["queries"]
    six = {}
    for i, n in enumerate(q["n"]):
        if n == 6:
            six[q["seg"][i]] = q["fired"][i] and z["g"]["borrow"]["ev"][i] > math.log(1 / 3)
    use = [q["fired"][i] and z["g"]["borrow"]["ev"][i] > math.log(1 / 3) if n <= 6 else six[q["seg"][i]] for i, n in enumerate(q["n"])]
    e = [abs((z["g"]["borrow"] if u else z["g"]["flat"])["mean"][i] - q["theta"][i]) for i, u in enumerate(use)]
    ok("the scoring class: vetoes from the arm's own evidence, frozen at n = 6; RMSE from the first true change on",
       R_.use["grid1201"][0].tolist() == use
       and abs(s["grid1201", "veto", "rmse"][0] - math.sqrt(mean([v * v for v in e[12:]]))) < 1e-12 and s["pf512", "flat", "rmse"].shape == (2,)
       and any(use))



# ------------------------------------------------------------------------------------------------ readings
def fake(**kw) -> dict:
    """The measures the readings read, every one well inside its limit; kw: {name: value} (names: flat_rms, veto_best2, time ..)."""
    v = dict(vetoes=0.999, time=0.5)
    for law in Z.LAWS:
        v.update({f"{law}_{k}": x for k, x in dict(rms=0.001, ends=0.002, rmse=0.0, first=-0.01, rev=0.002, coverage=0.001, ratio=0.9, upper=0.93,
                                                   best0=0.99,
                                                   best1=1.0, best2=1.01).items()})
    assert set(kw) <= set(v), set(kw) - set(v)
    v.update(kw)
    d = lambda x: dict(mean=x, lo=x - 1.0, hi=x + 1.0)
    laws = {law: {Z.CAND: {k: dict(diff=d(-v[f"{law}_{k}"] if k == "coverage" else v[f"{law}_{k}"])) for k in Z.SCORES}} for law in Z.LAWS}
    fam = {law: dict(arms={Z.CAND: dict(value=v[f"{law}_ratio"], ci=[0.0, v[f"{law}_upper"]])},
                     best={Z.skey(f): dict(arm="pf4096", ratio=v[f"{law}_best{i}"]) for i, f in enumerate(Z.FAMILIES)}) for law in Z.LAWS}
    return dict(numerics=dict(fresh=dict({law: dict(rms=v[f"{law}_rms"], ends=v[f"{law}_ends"]) for law in Z.LAWS}, vetoes=dict(share=v["vetoes"]))),
                settings={Z.skey(Z.TRUE): dict(laws=laws)}, families=fam, time={"grid": dict(ratio=v["time"], ratio_repeats=[v["time"]])})


def t_readings():
    """Every reading at its limit, within and beyond the tolerance, at nan; each condition alone; the words of the verdict."""
    e, far = 5e-10, 1e-6
    V = Z.readings(fake())
    ok("everything inside: all four readings hold, 24 conditions (5, 8, 10, 1); the verdict says what follows and what does not", V["passes"]
       and [sum(c["reading"] == r for c in V["conditions"]) for r in "1234"] == [5, 8, 10, 1]
       and "supported as the scalar implementation of the same filter in "
       "new code" in V["verdict"] and "v5.12, which keeps its particle filter" in V["verdict"] and V["verdict"].endswith("No retuning."))
    edge = {f"{law}_{k}": x for law in Z.LAWS for k, x in dict(rms=("1", 0.005, 1), ends=("1", 0.01, 1), rmse=("2", 0.01, 1), first=("2", 0.01, 1),
                                                               rev=("2", 0.01, 1),
            coverage=("2", 0.01, 1), ratio=("3", 0.95, 1), upper=("3", 1.0, 1), best0=("3", 1.02, 1), best1=("3", 1.02, 1),
            best2=("3", 1.02, 1)).items()}
    edge.update(vetoes=("1", 0.995, -1), time=("4", 1.0, 1))
    for k, (r, lim, side) in edge.items():       # side: the side that fails; the upper end asks strictly below
        bad, strict = [], k.endswith("upper")
        for v, met in ((lim, not strict), (lim - side * far, True), (lim + side * e, not strict), (lim + side * far, False), (nan, False)):
            V = Z.readings(fake(**{k: v}))
            bad += [v] * int(V["met"] != {x: x != r or met for x in "1234"} or V["passes"] is not met or V["failed"] != [r] * (not met)
                             or sum(not c["met"] for c in V["conditions"]) != (not met))
        ok(f"reading {r}, {k}: limit {lim}" + " (strictly below)" * strict + ", tolerance 1e-9, nan fails; nothing else is touched", not bad
           and len(edge) == 24, str(bad))
    say = lambda **k: Z.readings(fake(**k))["verdict"]
    ok("verdicts: reading 1 failed = the numerical comparison is invalid, whatever the others; another one failed = a reference only, the failing "
       "ones named",
       say(flat_rms=1.0).startswith("reading 1 fails: the numerical comparison is invalid.")
       and "(readings 3, 4 fail too)" in say(vetoes=0.0, time=2.0, veto_ratio=1.0)
       and say(time=2.0) == "reading 4 fails: the grid stays a reference only. No retuning." and say(flat_best1=2.0, veto_first=1.0).startswith(
           "readings 2, 3 fail: the grid stays a reference only"))


# ------------------------------------------------------------------------------------------------ the summary on made-up records
_MADE = {}


def made(key: tuple, mkey: str, dev: bool = True) -> dict:
    """A record with the design's labels and truths and made-up numbers that satisfy the records' identities."""
    part, seed, split = key
    st, r, cut, q = G.make(part, seed, split), np.random.default_rng([seed, 17, G.PARTS.index(part)]), {}, {c: [] for c in G.COLS}
    first = st.changes[0] if st.changes else 0
    lit = lambda a: [x.item() if hasattr(x, "item") else x for x in a]
    grid_, pf = {str(p): dict(flat={}, borrow={}) for p in E.POINTS}, {a: [dict(flat={}, borrow={}) for _ in range(G.REPS)]
                                                                       for a in (*G.ARMS, Z.EXISTING)}
    start = {}
    for cond in G.CONDITIONS[part]:
        segs, lab = G.labels(st, cond)
        cut[cond] = [t for t, _ in segs[1:]]
        N, n, seg = len(lab), np.array([x["n"] for x in lab]), [x["seg"] for x in lab]
        th, away = np.array([x["theta"] for x in lab]), np.array(seg) == 0
        d2 = r.random(N) * 0.27
        fired = A16.frozen(n, (d2 <= C.EPS ** 2) & ~away, seg)
        on = (n <= 6) & ~away
        for c, v in dict({c: [x[c] for x in lab] for c in lab[0]}, fired=lit(fired), win=lit(np.where(on, d2 <= C.EPS ** 2, fired).astype(int)),
                         k=lit(fired.astype(int)),
                         d2=[float(x) if k else None for x, k in zip(d2, on)],
                         wtrue=[float(x) if k else None for x, k in zip(r.random(N), fired)]).items():
            q[c] += v

        def law(noise, extra, flat=None):
            m, h = th + noise * r.normal(size=N), noise * (r.random(N) + 0.3)
            z = dict(mean=m, sd=np.round(h, 6), q025=np.round(m - 2 * h, 6), q975=np.round(m + 2 * h, 6))
            if flat:
                z = {k: np.where(fired, v, np.array(flat[k])) for k, v in z.items()}
            z["cov"] = ((z["q025"] <= th) & (th <= z["q975"])).astype(int)
            z = {k: lit(v) for k, v in z.items()}
            for k, v in extra.items():
                z[k] = v
            return z
        some = lambda v, keep: [float(x) if k else None for x, k in zip(v, keep)]
        cells = {}
        for p in grid_:
            f = law(1.0, {})
            b = law(1.0, dict(ev=some(np.where(r.random(N) < 0.1, math.log(1 / 3), r.normal(-1, 1.5, N)), fired)), f)
            cells[p] = (f, b)
        near = {p: copy.deepcopy(cells["1201"]) for p in ("4801",)}             # the reference close to the candidate
        for z in near["4801"]:
            for k in ("mean", "q025", "q975"):
                z[k] = [v + 1e-3 * math.sin(i) for i, v in enumerate(z[k])]
            z["cov"] = [int(a <= t <= b) for a, b, t in zip(z["q025"], z["q975"], th)]
        near["4801"][1].update({k: [b if f else a for a, b, f in zip(near["4801"][0][k], near["4801"][1][k], fired)] for k in G.STATS})
        near["4801"][1]["ev"] = [v if v is None or r.random() > 0.1 else float(r.normal(-1, 1.5))
                                 for v in near["4801"][1]["ev"]]       # some other vetoes
        cells.update(near)
        lam = lambda: some(np.where(r.random(N) < 0.1, 1 / 3, r.random(N)), fired)
        for a in (*G.ARMS, Z.EXISTING):
            for i in range(G.REPS):
                if a == Z.EXISTING:              # the standard's numbers up to n = 6
                    f0, b0 = cells[Z.STANDARD, i]
                    f, b = law(1.1, dict(ess=lit(r.random(N)))), None
                    b = law(1.1, dict(ev=lam(), ess=some(r.random(N), fired)), f)
                    for z, w in ((f, f0), (b, b0)):
                        for k in z:
                            z[k] = [y if m <= 6 else x for x, y, m in zip(z[k], w[k], n)]
                    b.update({k: [x if g else y for x, y, g in zip(b[k], f[k], fired)] for k in G.STATS})
                else:
                    red = [None if m == 1 else int(x) for m, x in zip(n, r.integers(15, 26, N))]
                    f = law(1.2 if a == "pf512" else 1.1,
                            dict(ess=lit(r.random(N)), redraws=red, near=[None if x is None else int(r.integers(0, 3)) for x in red]))
                    b = law(1.1, dict(ev=lam(), ess=some(r.random(N), fired)), f)
                cells[a, i] = (f, b)
        for k, (f, b) in cells.items():
            z = grid_[k] if isinstance(k, str) else pf[k[0]][k[1]]
            for w, y in ((z["flat"], f), (z["borrow"], b)):
                for c, v in y.items():
                    if cond == G.CONDITIONS[part][0]:
                        start[k, y is f, c] = v[:first]
                    elif first:                  # before the first true change: the first condition's numbers
                        v = start[k, y is f, c] + v[first:]
                    w.setdefault(c, []).extend(v)
    if first and len(G.CONDITIONS[part]) > 1:    # and its selection (segment 0 has none)
        assert not any(q["fired"][i] for i, x in enumerate(q["seg"]) if x == 0)
    return dict(version=G.VERSION, study="v517", part=part, seed=seed, split=split, sids=G.sids(part, seed, getattr(st, "label", None)), reps=G.REPS,
                synthetic_response=part in ("four", "drift"), facts=json.loads(json.dumps(D._clean(st.facts))), changes=list(st.changes),
                boundaries=cut, queries=q,
                grid=grid_, pf=pf, history_ess={}, busy={}, seconds=1.0, manifest=mkey, development=dev, commit="")


def made_timing(seeds, mkey: str, dev: bool = True) -> dict:
    r, keys = np.random.default_rng(8), [f"{p} {c} s{s}" for s in seeds for p, c in TM.SETTINGS]
    base = {"grid": 0.5, "pf1024": 1.0, "grid shared": 0.4, "pf1024 scored": 1.2}
    w = {i: {k: (b * r.uniform(0.8, 1.3, TM.REPEATS)).tolist() for k in keys} for i, b in base.items()}
    ms = dict(median=1.0, q95=2.0, largest=3.0)
    return dict(version=G.VERSION, study="v517", part="timing", seeds=list(seeds), repeats=TM.REPEATS, settings=[list(x) for x in TM.SETTINGS],
                wall=w,
                cpu=copy.deepcopy(w), parts={i: dict(shared=1.0, filters=2.0, smoothing=3.0) for i in base}, existing={k: 3.0 for k in keys[:4]},
                latency_ms={i: dict(batch=ms, close=ms) for i in base}, kernel_seconds=0.01, memory_mb={i: {"four true": 1.0} for i in TM.READ},
                stored_kb_per_batch=dict(grid=9.6, pf1024=16.4), load=[[1.0, 1.0, 1.0]] * 2, threads=dict(torch=1, **{k: "1" for k in TM.THREADS}),
                seconds=1.0,
                manifest=mkey, development=dev, commit="")


class Loops:
    """The measures and readings (Y, V) against plain loops over the raw records X and the timing t; bad = the differences."""

    def __init__(self, X: dict, t: dict, Y: dict, V: dict):
        self.Y, self.bad, self.n, self.t = Y, [], 0, t
        self.X = {k: self.rows(r) for k, r in X.items()}
        self.arms = ["grid1201", "grid4801", *G.ARMS, "existing"]
        self.reps = {a: 1 if a.startswith("grid") else G.REPS for a in self.arms}
        self.seeds = {p: sorted(k for k in X if k[0] == p) for p in G.PARTS}
        self.one = {}
        for p, cond in Z.FRESH + Z.HISTORICAL:
            for k in self.seeds[p]:
                for a in self.arms:
                    for i in range(self.reps[a]):
                        for law in ("flat", "veto"):
                            self.one[p, cond, k, a, i, law] = self.score([x for x in self.X[k] if x["condition"] == cond], cond, a, i, law)
        self.scores()
        self.readings(V)
        self.rest()

    def eq(self, what, a, b):
        self.n += 1
        if not (abs(a - b) <= 1e-9 or (math.isnan(a) and math.isnan(b))):
            self.bad.append(f"{what}: {a} {b}")

    @staticmethod
    def rows(rec) -> list:
        q, out, six = rec["queries"], [], {}
        cells = {("grid1201", 0): rec["grid"]["1201"], ("grid4801", 0): rec["grid"]["4801"],
                 **{(a, i): z for a, v in rec["pf"].items() for i, z in enumerate(v)}}
        for i in range(len(q["n"])):
            x = {k: v[i] for k, v in q.items()}
            seg, x["use"], x["est"], x["cov"], x["lo"], x["hi"], x["aux"] = (x["condition"], x["seg"]), {}, {}, {}, {}, {}, {}
            for k, z in cells.items():
                ev = z["borrow"]["ev"][i]
                own = x["fired"] and (ev > math.log(1 / 3) if k[0].startswith("grid") else ev > 1 / 3)
                if x["n"] == 6:
                    six[seg, k] = own
                use = own if x["n"] <= 6 else six[seg, k]
                x["use"][k] = use
                for law, w in (("flat", z["flat"]), ("veto", z["borrow"] if use else z["flat"]), ("borrow", z["borrow"])):
                    x["est"][k, law], x["cov"][k, law], x["lo"][k, law], x["hi"][k, law] = w["mean"][i], w["cov"][i], w["q025"][i], w["q975"][i]
                x["aux"][k] = {c: z["flat"][c][i] for c in ("ess", "redraws", "near") if c in z["flat"]}
            out.append(x)
        return out

    def score(self, xs, cond, a, i, law) -> dict:
        err = lambda x: abs(x["est"][(a, i), law] - x["theta"])
        begin = 0 if cond in ("true", "uninterrupted") else next(x["t"] for x in xs if x["lag"] == 0)
        in_ = [x for x in xs if x["t"] >= begin]
        return dict(rmse=math.sqrt(mean([err(x) ** 2 for x in in_])),
                    first=mean([err(x) for x in xs if x["visit"] == "first" and x["n"] in (1, 2, 3)]),
                    rev=mean([err(x) for x in xs if x["visit"] == "rev" and x["n"] in (1, 2, 3)]),
                    coverage=mean([x["cov"][(a, i), law] for x in in_ if 5 <= x["theta"] <= 25]))

    def per(self, f, a, law, k) -> list:
        """One value per stream: the repetitions scored one by one, then averaged."""
        return [mean([self.one[(*f, s, a, i, law)][k] for i in range(self.reps[a])]) for s in self.seeds[f[0]]]

    def scores(self):
        for f in Z.FRESH + Z.HISTORICAL:
            z = self.Y["settings"][f"{f[0]}, {f[1]}"]
            for law in ("flat", "veto"):
                for a in self.arms:
                    for k in ("rmse", "first", "rev", "coverage"):
                        v, r = self.per(f, a, law, k), self.per(f, "pf1024", law, k)
                        y = z["laws"][law][a][k]
                        self.eq(f"{f} {law} {a} {k}", y["value"], mean(v))
                        self.eq(f"{f} {law} {a} {k} difference", y["diff"]["mean"], mean([p - q for p, q in zip(v, r)]) if not math.isnan(mean(v))
                                else nan)
                    v, r = self.per(f, a, law, "rmse"), self.per(f, "pf1024", law, "rmse")
                    self.eq(f"{f} {law} {a} ratio", z["laws"][law][a]["ratio"]["value"], mean(v) / mean(r))

    def readings(self, V):
        want, L = [], {}
        fresh = [x for k, v in self.X.items() if k[0] in ("four", "drift") for x in v]
        for law in ("flat", "veto"):
            d = [x["est"][("grid1201", 0), law] - x["est"][("grid4801", 0), law] for x in fresh]
            ends = [abs(x[w][("grid1201", 0), law] - x[w][("grid4801", 0), law]) for x in fresh for w in ("lo", "hi")]
            want += [("1", math.sqrt(mean([v * v for v in d])), 0.005, "<="), ("1", float(np.quantile(ends, 0.99)), 0.01, "<=")]
        asked = [x for x in fresh if x["fired"] and x["n"] <= 6]
        equal = [x["use"]["grid1201", 0] == x["use"]["grid4801", 0] for x in asked]
        want.append(("1", mean(equal), 0.995, ">="))
        self.eq("fired queries, n <= 6", self.Y["numerics"]["fresh"]["vetoes"]["fired"], len(asked))
        self.eq("equal vetoes", self.Y["numerics"]["fresh"]["vetoes"]["equal"], sum(equal))
        for law in ("flat", "veto"):
            for k in ("rmse", "first", "rev", "coverage"):
                g, p = mean(self.per(("four", "true"), "grid1201", law, k)), mean(self.per(("four", "true"), "pf1024", law, k))
                want.append(("2", p - g if k == "coverage" else g - p, 0.01, "<="))
        fam = [("four", "delayed"), ("four", "missed"), ("drift", "uninterrupted")]
        W = M.boot_weights(len(self.seeds["four"]), 517)
        for law in ("flat", "veto"):
            g, p = [self.per(f, "grid1201", law, "rmse") for f in fam], [self.per(f, "pf1024", law, "rmse") for f in fam]
            T_ = mean([mean(a) / mean(b) for a, b in zip(g, p)])
            boot = [mean([sum(w * x for w, x in zip(ws, a)) / sum(w * x for w, x in zip(ws, b)) for a, b in zip(g, p)]) for ws in W.tolist()]
            want += [("3", T_, 0.95, "<="), ("3", float(np.quantile(boot, 0.975)), 1.0, "<")]
            for f, a in zip(fam, g):
                want.append(("3", mean(a) / min(mean(self.per(f, x, law, "rmse")) for x in ("pf512", "pf1024", "pf1201", "pf4096", "pf1024 ancestors",
                                                                                            "pf1024 redraws")),
                             1.02, "<="))
            for a in self.arms:
                q = mean([mean(self.per(f, a, law, "rmse")) / mean(x) for f, x in zip(fam, p)])
                self.eq(f"{law} {a} mean ratio", self.Y["families"][law]["arms"][a]["value"], q)
                self.eq(f"{law} {a} gain reached", self.Y["families"][law]["arms"][a]["closed"]["value"], (1 - q) / (1 - T_))
        w = self.t["wall"]
        total = {i: sum(sorted(v)[len(v) // 2] for v in w[i].values()) for i in ("grid", "pf1024")}
        want.append(("4", total["grid"] / total["pf1024"], 1.0, "<="))
        met = {r: True for r in "1234"}
        for c, (r, v, lim, op) in zip(V["conditions"], want):
            m = {"<": v < lim - 1e-9, "<=": v <= lim + 1e-9, ">=": v >= lim - 1e-9}[op]
            met[r] = met[r] and m
            self.eq(f"reading {r}, {c['what']}", c["value"], v)
            self.bad += [f"reading {r}: {c['setting']} {c['what']}"] * int((c["reading"], c["met"], c["op"]) != (r, m, op)
                                                                           or abs(c["limit"] - lim) > 1e-12)
        self.bad += ["readings"] * int(len(want) != len(V["conditions"]) or V["met"] != met or V["passes"] != all(met.values()))

    def rest(self):
        """Recovery, sampling, vetoes, the grids by setting, the clock."""
        for name, cond, told in (("four, delayed: every change", "delayed", 1), ("four, missed: missed changes", "missed", 0),
                                 ("four, missed: told changes", "missed", 1)):
            xs = [x for k in self.seeds["four"] for x in self.X[k] if x["condition"] == cond and x["told"] == told]
            for law in ("flat", "veto"):
                z, tot = self.Y["recovery"][name][law], {}
                for a in self.arms:
                    for j, on in enumerate([*(lambda x, i=i: x["lag"] == i for i in range(6)), lambda x: x["lag"] > 5]):
                        v = [(x["est"][(a, i), law] - x["theta"]) ** 2 for x in xs if on(x) for i in range(self.reps[a])]
                        self.eq(f"{name} {law} {a} lag {j}", z["arms"][a][j], math.sqrt(mean(v)))
                        tot[a, j] = sum(v) / self.reps[a]
                more = [tot["pf1024", j] - tot["grid1201", j] for j in range(7)]
                self.eq(f"{name} {law} first two", z["first_two"], sum(more[:2]) / sum(more))
        for f in Z.FRESH:
            xs = [x for k in self.seeds[f[0]] for x in self.X[k] if x["condition"] == f[1]]
            for a in G.ARMS:
                y, two = self.Y["sampling"][f"{f[0]}, {f[1]}"][a], [x for x in xs if x["n"] > 1]
                get = lambda c, v: [x["aux"][a, i][c] for x in v for i in range(G.REPS)]
                self.eq(f"{f} {a} redraws", y["redraws"], mean(get("redraws", two)))
                self.eq(f"{f} {a} none", y["none"], mean([v == 0 for v in get("near", two)]))
                self.eq(f"{f} {a} none at a change", y["none_jump"], mean([v == 0 for v in get("near", [x for x in two if x["lag"] == 0])]))
                self.eq(f"{f} {a} ess", y["ess"], float(np.median(get("ess", two))))
        for f in Z.FRESH + Z.HISTORICAL:
            xs = [x for k in self.seeds[f[0]] for x in self.X[k] if x["condition"] == f[1] and x["fired"] and x["n"] <= 6]
            y = self.Y["vetoes"][f"{f[0]}, {f[1]}"]
            self.eq(f"{f} fired", y["fired"], len(xs))
            self.eq(f"{f} borrowed", y["borrowed"], sum(x["use"]["grid1201", 0] for x in xs))
            for a in self.arms:
                self.eq(f"{f} {a} vetoes", y["equal"][a], mean([x["use"][a, i] == x["use"]["grid1201", 0] for x in xs for i in range(self.reps[a])]))
            z = [x for k in self.seeds[f[0]] for x in self.X[k] if x["condition"] == f[1] and x["fired"]]
            v = [x["est"][("grid1201", 0), "borrow"] - x["est"][("grid4801", 0), "borrow"] for x in z]
            self.eq(f"{f} borrowing grids", self.Y["numerics"][f"{f[0]}, {f[1]}"]["borrow"]["rms"], math.sqrt(mean([u * u for u in v])) if v else nan)
        for i, w in self.t["wall"].items():
            for p, c in TM.SETTINGS:
                self.eq(f"time {i} {p} {c}", self.Y["time"][i]["settings"][f"{p}, {c}"],
                        sum(sorted(v)[len(v) // 2] for k, v in w.items() if k.split(" s")[0] == f"{p} {c}"))


def folder(td, seeds=None) -> Path:
    """A folder with its manifest and made-up records: a development set, or the study's own runs (seeds None)."""
    p, m = Path(td), RUN.manifest(seeds, seeds is None)
    C.write_manifest(p, m)
    for k, n in G.runs(seeds).items():
        D.write_json_atomic(str(p / f"{n}.json"), made(k, m["key"], seeds is not None))
    D.write_json_atomic(str(p / "timing.json"), made_timing(RUN.timed(m), m["key"], seeds is not None))
    return p


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        p = folder(td, (9101, 9102, 9103))
        go = lambda: Z.main(["--dir", str(p), "--dev"])
        out = quiet(go)
        m, X, t = Z.load(p, False)
        Y = Z.measures(X, t)
        V = Z.readings(Y)
        L = Loops(X, t, Y, V)
        ok(f"the summary on made-up records ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries, evidence at the cut "
           f"included): every reading, score, "
           f"ratio, interval, gain reached, recovery, redraw count, effective size, veto share and time = loops over the raw records ({L.n} numbers)",
           not L.bad and L.n > 2000, f"{len(L.bad)}: " + "; ".join(L.bad[:5]))
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        at = [md.index(x) for x in ("**DEVELOPMENT SET (seeds 9101 9102 9103)", V["verdict"][1:], "## Readings (all four required",
                                    "Share of the grid's gain",
                                    "## Fresh families", "### flat", "### veto", "## Fresh, true boundaries", "## Recovery by lag",
                                    "## Redraws and effective", "## 1,201 against 4,801",
                                    "## Vetoes", "## Time, latency, memory", "## Historical rows (seen before; descriptive, no role)")]
        ok("tables.md: development mark and verdict first, then the readings, the share of the gain, the fresh families, true boundaries, recovery, "
           "sampling, grids, vetoes, "
           "time, and the historical rows last, marked without a role; every table whole", at == sorted(at) and whole(md)
           and "SYNTHETIC RESPONSES" in md and "nan" not in md)
        ok("a development summary is written, not printed", "not printed" in out and "RMSE" not in out and len(out) < 400)
        ok("summary.json: verdict, limits, manifest key, timing", J["readings"]["verdict"] == V["verdict"] and J["limits"]["best"] == 1.02
           and J["manifest"] == m["key"]
           and J["development"].startswith("DEVELOPMENT") and set(J["measures"]["settings"]) == {Z.skey(f) for f in Z.FRESH + Z.HISTORICAL})
        X2 = {k: copy.deepcopy(r) if k[0] in (*G.REAL, "mode0") else r for k, r in X.items()}
        for k, r in X2.items():
            for z in (r["grid"]["1201"]["flat"], r["grid"]["1201"]["borrow"]) if k[0] in (*G.REAL, "mode0") else ():
                z["mean"] = [v + 9.0 for v in z["mean"]]
        ok("the historical rows have no role: with the grid 9 min off in all of them no condition of a reading moves",
           same(Z.readings(Z.measures(X2, t)), V))
        X3 = {k: dict(r, pf=dict(r["pf"], existing=[dict(flat=dict(z["flat"], mean=r["queries"]["theta"]),
                                                         borrow=dict(z["borrow"], mean=r["queries"]["theta"]))
                                                    for z in r["pf"]["existing"]])) for k, r in X.items()}
        Y3 = Z.measures(X3, t)
        ok("... nor has the existing implementation: without any error it is still not the best particle arm", same(Z.readings(Y3), V)
           and Y3["settings"]["four, missed"]["laws"]["flat"]["existing"]["rmse"]["value"] == 0.0)

        def stops(name: str, change, words: str) -> bool:
            f = p / name
            old = f.read_bytes()
            rec = json.loads(old)
            change(rec)
            f.write_text(json.dumps(rec), encoding="utf-8")
            r = refused(go, words) and refused(go, name)
            f.write_bytes(old)
            return r
        hit = lambda r: r["queries"]["fired"].index(True)
        idle = lambda r: r["queries"]["fired"].index(False)
        std = lambda r, i=2: r["pf"]["pf1024"][i]

        def key_(r): r["manifest"] = "0" * 64
        def seed_(r): r["seed"] = 9102
        def label_(r): r["queries"]["n"][0] = 2
        def told_(r): r["queries"]["told"][300 - 96] = 1 - (r["queries"]["told"][300 - 96] or 0)
        def truth_(r): r["queries"]["theta"][0] += 1
        def fire_(r): r["queries"]["win"][hit(r)] = 0
        def distance_(r): r["queries"]["d2"][hit(r)] = 0.3
        def evidence_(r): r["pf"]["pf512"][1]["borrow"]["ev"][hit(r)] = None
        def ghost_(r): r["grid"]["1201"]["borrow"]["ev"][idle(r)] = 0.1
        def gone_(r): r["pf"]["pf4096"][0]["flat"]["mean"][3] = None
        def flat_(r): r["grid"]["4801"]["borrow"]["mean"][idle(r)] += 0.01
        def cover_(r): r["grid"]["1201"]["flat"]["cov"][20] ^= 1
        def repetition_(r): r["pf"]["pf1201"].pop()
        def arm_(r): r["pf"].pop("pf1024 redraws")
        def points_(r): r["grid"].pop("4801")
        def existing_(r): std(r)["flat"]["mean"][2] += 1e-12
        def existing2_(r): r["pf"]["existing"][3]["borrow"]["ev"][next(i for i, f in enumerate(r["queries"]["fired"]) if f)] += 1e-12
        def before_(r): r["pf"]["pf1024 ancestors"][1]["flat"]["ess"][96 + 7] += 1e-12
        def before2_(r): r["grid"]["1201"]["borrow"]["sd"][192 + 11] += 1e-6
        def number_(r): r["sids"][0] += 1
        def cut_(r): r["boundaries"]["missed"][0] = 12
        def mark_(r): r["synthetic_response"] = False
        def order_(r): r["facts"]["levels"][0] = 99.0
        for f, w in ((key_, "manifest not of this run"), (seed_, "seed not of this run"), (label_, "queries not those"), (told_, "queries not those"),
                     (truth_, "theta* is not the design's"), (fire_, "does not fire exactly"), (distance_, "does not fire exactly"),
                     (evidence_, "pf512, repetition 1: evidence missing"),
                     (ghost_, "grid1201: evidence missing"), (gone_, "pf4096, repetition 0: missing values"),
                     (flat_, "grid4801: does not borrow and is not flat"),
                     (cover_, "grid1201: coverage flags"), (repetition_, "arms or repetitions"), (arm_, "arms or repetitions"),
                     (points_, "arms or repetitions"),
                     (existing_, "not the existing implementation at n <= 6"), (existing2_, "not the existing implementation at n <= 6"),
                     (before_, "differs between boundary conditions"), (before2_, "differs between boundary conditions"),
                     (number_, "stream numbers, changes or boundaries"),
                     (cut_, "stream numbers, changes or boundaries"), (mark_, "not the stream of its name"), (order_, "not the stream of its name")):
            ok(f"... a record with a changed {f.__name__.strip('_')} stops the summary, named", stops("four_s9101.json", f, w), w)

        def split_(r): r["split"] = 951
        def late_(r):                            # a decision that changes after n = 6
            q = r["queries"]
            q["fired"][next(i for i, n in enumerate(q["n"]) if n == 8 and q["fired"][i])] = False
        def pass_(r): r["wall"]["grid"].popitem()
        def negative_(r): next(iter(r["wall"]["pf1024"].values()))[0] = 0.0
        def thread_(r): r["threads"]["torch"] = 6
        def threads_(r): r["threads"]["OMP_NUM_THREADS"] = None
        def seeds_(r): r["seeds"] = [9101]
        ok("... firing that changes after n = 6; another split id; a timing with a pass missing or empty, more than one thread, other seeds", stops(
            "R4_s9102_k951.json", late_, "does not fire exactly") and stops("R4_s9103_k952.json", split_, "split not of this run")
            and stops("timing.json", pass_, "passes missing")
           and stops("timing.json", negative_, "passes missing") and stops("timing.json", thread_, "more than one thread")
           and stops("timing.json", threads_, "more than one thread")
           and stops("timing.json", seeds_, "seeds not of this run"))
        for n in ("P4_s9103_k952.json", "timing.json"):
            (p / n).rename(p / "away")
            ok(f"... {n} missing", refused(go, "1 of 22 runs missing"))
            (p / "away").rename(p / n)
        ok("a development folder is not the study's", refused(lambda: Z.main(["--dir", str(p)]), "asked: the study set") or refused(
            lambda: Z.main(["--dir", str(p)]), "committed code"))
        for o in (G.DIR, "figs/recall/s17/V5.17/dev", str(C.ROOT / G.DIR)):
            ok(f"... a development summary into {o.replace(str(C.ROOT), 'ROOT')}: refused",
               refused(lambda: Z.main(["--dir", str(p), "--dev", "--out", o]), "study folder"))
        old = json.loads((p / "manifest.json").read_text())
        for sp in (dict(old["spec"], sha256="0" * 64), {}):
            (p / "manifest.json").write_text(json.dumps(dict(old, spec=sp)))
            ok("... a specification other than the one of the launch" + " (none in the manifest)" * (not sp),
               refused(go, f"{G.SPEC} is not the text of the launch"))
        old["design"]["drift"]["amplitude"] = 8.0
        (p / "manifest.json").write_text(json.dumps(old))
        ok("... a manifest of another design", refused(go, "the design is not this code's"))
    make, committed, reps, before = G.make, RUN.check_committed, G.REPS, RUN.precheck
    with tempfile.TemporaryDirectory() as td:
        try:                                     # the study's names with development streams (no study stream is generated here), one repetition
            G.make, RUN.check_committed = lambda part, seed, split=None: make(part, seed + 7000, None if split is None else split + 350), lambda: None
            G.REPS, RUN.precheck = 1, lambda: None
            p = folder(td)
            ok("the study's 79 runs with made-up numbers: refused as a development set",
               refused(lambda: Z.main(["--dir", str(p), "--dev"]), "asked: the development set"))
            out = quiet(Z.main, ["--dir", str(p)])
        finally:
            G.make, RUN.check_committed, G.REPS, RUN.precheck = make, committed, reps, before
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        ok("... study mode writes and prints the summary of all of them, not marked development: 24 fresh seeds, 6 of every historical part, 4 seeds "
           "timed",
           J["runs"] == 79 and J["development"] is None and J["measures"]["streams"] == dict(four=24, drift=24, R4=6, R20=6, P4=6, P20=6, mode0=6)
           and md in out
           and "DEVELOPMENT" not in md and whole(md) and J["seeds"] == list(range(2700, 2724)) and J["timing"]["seeds"] == [2700, 2701, 2702, 2703])



# ------------------------------------------------------------------------------------------------ the noise of the readings, the timing
def stub_cells(g: dict, p: dict) -> dict:
    """{(part, seed): what noise_v517 reads of a Cells} from RMSE and other scores g[setting, law, score] [seeds] and p[arm][...] [seeds, repetitions]."""
    seeds, out = len(next(iter(g.values()))), {}
    for i in range(seeds):
        for part in ("four", "drift"):
            def score(cond, i=i, part=part):
                z = {(Z.CAND, law, k): g[(part, cond), law, k][i:i + 1] for law in Z.LAWS for k in Z.SCORES}
                z.update({(a, law, k): v[(part, cond), law, k][i] for a, v in p.items() for law in Z.LAWS for k in Z.SCORES})
                return z
            out[part, 9200 + i] = SimpleNamespace(use=[Z.CAND, *p], score=score)
    return out


def t_noise():
    """The noise tool: chances that are known, and no word about who is more accurate."""
    r, S = np.random.default_rng(2), 400
    keys = [(f, law, k) for f in Z.FRESH for law in Z.LAWS for k in Z.SCORES]
    base = {k: r.uniform(0.9, 1.1, S) for k in keys}
    sd = 0.01 / 1.6449 * math.sqrt(24)           # the study's difference then has a standard error of 0.01 / 1.645: a limit of 0.01 fails in 5 %
    p = {Z.STANDARD: {k: np.repeat(base[k][:, None], 4, 1) for k in keys}}
    g = {k: base[k] + r.normal(0, sd, S) * (k[2] != "rmse" or k[0] == Z.TRUE) for k in keys}
    seeds, v = NOISE.numbers(stub_cells(g, p), (Z.CAND, Z.STANDARD))
    rows = NOISE.reading2(v, NOISE.Draw(len(seeds), 6000, r))
    chance = [float(x[4].split()[0]) for x in rows[:-1]]
    ok(f"reading 2 with a standard error of 0.01 / 1.645 on every condition: fails through noise in about 5 % of the simulated studies each "
       f"({min(chance)}-{max(chance)} %), "
       f"any of the eight in about 34 % ({rows[-1][4]})", len(seeds) == S and all(3.4 < c < 6.8 for c in chance)
       and 26 < float(rows[-1][4].split()[0]) < 41)
    rel = 0.02 * math.sqrt(24)                   # per family a ratio with a standard error of 2 %, three independent families: 1.15 %
    g = {k: base[k] * (1 + r.normal(0, rel, S)) for k in keys}
    seeds, v = NOISE.numbers(stub_cells(g, p), (Z.CAND, Z.STANDARD))
    se, rows = NOISE.reading3(v, "flat", NOISE.Draw(len(seeds), 1500, r), r.multinomial(24, np.full(24, 1 / 24), size=400).astype(float))
    at = {x[0]: float(x[1].split()[0]) for x in rows}
    ok(f"reading 3 with 2 % per family: standard error of the mean ratio {100 * se:.2f} % (1.15); at a true ratio of 0.95 the point value fails half "
       f"the time ({at['0.95']} %), at "
       f"0.93 in about 3 % ({at['0.93']} %), at 0.90 never", 0.0095 < se < 0.0135 and 44 < at["0.95"] < 56 and 0.8 < at["0.93"] < 7
       and at["0.90"] == 0)
    rep = 0.0196 / 1.6449 * math.sqrt(24 / (1 / 4 + 3 / 16))                     # repetitions so noisy that 1 / mean > 1.02 in 5 % of the studies
    six = {a: {k: np.repeat(base[k][:, None], 4, 1) * (1.0 if a == "pf4096" else 1.5) for k in keys} for a in Z.PARTICLES}
    six["pf4096"] = {k: v * (1 + rep * r.standard_normal((S, 4))) for k, v in six["pf4096"].items()}
    v = NOISE.numbers(stub_cells({k: base[k] for k in keys}, six), (Z.CAND, *Z.PARTICLES))[1]
    rows = NOISE.best(v, "flat", NOISE.Draw(S, 8000, r))
    lone = [[float(x.split()[0]) for x in y[2:6]] for y in rows[:3]]
    six["pf512"] = {k: 0.9 * base[k][:, None] * (1 + 0.3 * r.standard_normal((S, 4))) for k in keys}
    worse = NOISE.best(NOISE.numbers(stub_cells({k: base[k] for k in keys}, six), (Z.CAND, *Z.PARTICLES))[1], "flat", NOISE.Draw(S, 2000, r))
    ok(f"the best arm: the grid at the level of 4,096 particles, the only noisy arm, five others far behind: fails in about 5 % "
       f"({[x[0] for x in lone]} %), more often if it "
       f"is 1 % worse ({[x[1] for x in lone]} %); a noisy arm that is truly 10 % better makes it fail almost always ({worse[0][2]})",
       all(3.5 < x[0] < 6.8 and x[1] > 3 * x[0]
       for x in lone) and all(float(x[2].split()[0]) > 90 for x in worse[:3]))
    arms = {a: {k: base[k][:, None] * (1 + r.normal(0, 0.05, (S, 4))) for k in keys} for a in Z.PARTICLES}
    g = {k: base[k] for k in keys}
    text = lambda g_, p_: NOISE.report(stub_cells(g_, p_), 300)
    one = text(g, arms)
    better = text({k: v - 0.3 if k[0] == Z.TRUE else 0.8 * v for k, v in g.items()}, arms)
    ok("it is blind to the comparison: a grid with every error 0.3 min smaller under true boundaries and 20 % smaller in the families gives the same "
       "report, word for word",
       one == better and one.count("\n|") > 35 and "0.95 |" in one)
    wild = {a: {k: v.copy() for k, v in z.items()} for a, z in arms.items()}
    for k in keys:
        wild[Z.STANDARD][k][5, 0] += 40.0        # one repetition in 1,600 went astray
    seeds, v = NOISE.numbers(stub_cells(g, wild), (Z.CAND, Z.STANDARD))
    calm = NOISE.numbers(stub_cells(g, arms), (Z.CAND, Z.STANDARD))[1]
    a, b = (float(NOISE.reading2(x, NOISE.Draw(S, 3000, np.random.default_rng(1)))[0][2]) for x in (calm, v))
    ok(f"a single repetition far astray shows in the standard error ({a:.4f} -> {b:.4f})", b > 10 * a)
    noisy = {Z.STANDARD: {k: 1.0 + 0.1 * r.standard_normal((S, 4)) for k in keys}}
    v = NOISE.numbers(stub_cells({k: np.ones(S) for k in keys}, noisy), (Z.CAND, Z.STANDARD))[1]
    share = np.mean([float(x[2]) ** 2 * 24 / 0.01 for x in NOISE.reading2(v, NOISE.Draw(S, 4000, r))[:-1]])
    ok(f"... repetitions are drawn anew within a seed: with noise in them alone, a seed's variance is (1 / 4 + 3 / 16) of a repetition's "
       f"({share:.3f}; 0.25 without)",
       0.40 < share < 0.48)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "four_s2700.json"
        f.write_text(json.dumps(dict(study="v517", part="four", seed=2700)))
        ok("a record of a study seed is refused", refused(lambda: NOISE.main([str(f)]), "study seed of v5.17"))
        r1 = json.loads(json.dumps(D._clean(G.record("four", DEV, arms=("pf512",), points=(1201,), reps=2))))
        r2 = json.loads(json.dumps(D._clean(G.record("four", DEV, arms=(), points=(4801,), reps=2))))
        for i, x in enumerate((r1, r2)):
            (Path(td) / f"p{i}.json").write_text(json.dumps(x))
        X = NOISE.merged([Path(td) / "p0.json", Path(td) / "p1.json"])
        s = NOISE.straddle(X)
        ev = lambda r_, p_: [v for v, n in zip(r_["grid"][p_]["borrow"]["ev"], r_["queries"]["n"]) if v is not None and n <= 6]
        a, b = ev(r1, "1201"), ev(r2, "4801")
        ok(f"partial records of a seed are merged; the two grids' evidence differs by {s['largest']:.0e} at most over {s['queries']} queries, no "
           f"veto differs", list(X) == [("four", DEV)]
           and set(X["four", DEV].use) == {"grid1201", "grid4801", "pf512"} and s["queries"] == len(a)
           and abs(s["largest"] - max(abs(x - y) for x, y in zip(a, b))) < 1e-15
           and s["differ"] == sum((x > math.log(1 / 3)) != (y > math.log(1 / 3)) for x, y in zip(a, b)) and s["largest"] < 1e-3)


def t_timing():
    """Reading 4: what a pass does, from nothing; the order; one thread; never beside a run."""
    four, drift = G.four(DEV), G.drift(DEV)
    cut = lambda st, n, c: SimpleNamespace(batches=st.batches[:n], theta=st.theta[:n], changes=c, visits=st.visits, facts=st.facts)
    short = {"four": cut(four, 36, [12, 24]), "drift": cut(drift, 12, [])}
    segs, seen = [(0, 12), (12, 12), (24, 12)], {}
    for name in (*TM.IMPLEMENTATIONS, "existing"):
        w, u, sec, rows = TM.once(name, short["four"], segs, DEV, 3)
        seen[name] = [r["out"][name] for r in rows]
        ok(f"{name}: a pass over 36 batches and two closed segments: {w:.2f} s, processor {u:.2f} s, every batch and closing clocked", w > 0 and u > 0
           and [len(sec[k]) for k in ("arrive", "select")] == [36, 36] and (len(sec["query"][name]), len(sec["close"][name])) == (36, 2)
           and sum(sec["arrive"]) + sum(sec["select"]) + sum(sec["query"][name]) + sum(sec["close"][name]) <= w)
    ok("grid shared: the same numbers bit for bit (the search for the smallest squared error uses the filter's own 1,201 points)",
       seen["grid"] == seen["grid shared"])
    ok("pf1024 scored = the standard arm of the accuracy runs and, at n <= 6, the existing filter; pf1024 differs in its random numbers only (n = 1 "
       "is the same)", all(
        x["flat"] == y["flat"] and x["borrow"] == y["borrow"] for i, (x, y) in enumerate(zip(seen["pf1024 scored"], seen["existing"])) if i % 12 < 6)
       and all((x["flat"] == y["flat"]) == (i % 12 == 0) for i, (x, y) in enumerate(zip(seen["pf1024"], seen["pf1024 scored"]))))
    calls, real, make = [], D.lik_sim, G.make
    try:                                         # the search for min SSE calls it from dim_real, the likelihoods from dim_screen
        D.lik_sim = R.lik_sim = lambda prob, X, TH, f32=False: (calls.append(len(TH)), real(prob, X, TH, f32))[1]
        n = {}
        for name in TM.IMPLEMENTATIONS:
            calls.clear()
            TM.once(name, short["four"], segs, DEV, 3)
            n[name] = (len(calls), sum(calls))
    finally:
        D.lik_sim = R.lik_sim = real
    ok(f"evaluations of the emulator over the 36 batches, min SSE included: grid 72 of 1,201 points (the search's and its own), grid shared 36, "
       f"pf1024 36 and "
       f"{n['pf1024'][0] - 36} of up to 1,024 particles, scored 36 and {n['pf1024 scored'][0] - 36}: every pass starts from nothing",
       n["grid"] == (72, 72 * 1201)
       and n["grid shared"] == (36, 36 * 1201) and n["pf1024 scored"][0] - n["pf1024"][0] == 45 and n["pf1024"][0] > 36 + 24 + 36)
    order, once = [], TM.once
    try:
        G.make = lambda part, seed, split=None: short[part]
        TM.once = lambda name, *a: (order.append(name), once(name, *a))[1]
        t = TM.record([DEV, DEV + 1], repeats=2)
    finally:
        G.make, TM.once = make, once
    n = len(TM.IMPLEMENTATIONS)
    body = order[n + 1:n + 1 + 2 * 2 * 4 * n]
    ok("the order of the implementations is turned round from repeat to repeat; two seeds, four settings, two repeats",
       [tuple(body[i:i + n]) for i in range(0, len(body), n)]
       == [TM.IMPLEMENTATIONS] * 8 + [TM.IMPLEMENTATIONS[::-1]] * 8 and Z.check_timing(t) == []
       and order[:n + 1] == [*TM.IMPLEMENTATIONS, "existing"])
    c = Z.clock(t)
    med = lambda i, p, q: sum(sum(t["wall"][i][f"{p} {q} s{s}"]) / 2 for s in (DEV, DEV + 1))
    ok("the reading's number: medians over the repeats, summed over streams and settings, grid over pf1024; one thread; load, latency, memory "
       "(transition matrix included) and the "
       f"existing filter recorded (grid {t['memory_mb']['grid']['four true']:.0f} MB, pf1024 {t['memory_mb']['pf1024']['four true']:.0f} MB)",
       abs(c["grid"]["ratio"] - sum(
           med("grid", *f) for f in TM.SETTINGS) / sum(med("pf1024", *f) for f in TM.SETTINGS)) < 1e-12 and t["threads"]["torch"] == 1
       and abs(c["grid"]["ratios"]["drift, uninterrupted"] - med("grid", "drift", "uninterrupted") / med("pf1024", "drift", "uninterrupted")) < 1e-12
       and t["memory_mb"]["grid"]["four true"] > 8 * 1201 ** 2 / 1e6 and t["memory_mb"]["pf1024"]["four true"] > 8 * 1024 ** 2 / 1e6
       and len(t["existing"]) == 4
       and len(t["load"]) == 2 and t["latency_ms"]["grid"]["batch"]["median"] > 0 and TM.TIMED == 4 and TM.REPEATS == 3)
    run = subprocess.Popen(["/bin/bash", "-c", "exec -a 'python -m tools.recall_grid.run_v517 run four_s9000 --out x' sleep 20"])
    try:
        time.sleep(0.5)
        ok("while a run of the study is going on the timing refuses to start", len(TM.busy()) == 1
           and refused(lambda: TM.record([DEV]), "not measured while runs"))
    finally:
        run.kill()
        run.wait()
    ok("... and without one it does not", TM.busy() == [])



# ------------------------------------------------------------------------------------------------ manifest, seeds, committed code, launcher
def t_manifest():
    st, a, part = RUN.manifest(is_study=True), RUN.manifest((DEV, 9001)), lambda r: "timing" if r == "timing" else RUN.parse(r)[0]
    ok("the study: 78 runs and the timing: seeds 2700-2723 in four and drift, 2800-2805 paired with splits 600-605 in the four real parts, 2800-2805 "
       "in mode0; the key does not depend "
       "on the seeds", {p: sum(part(r) == p for r in st["runs"]) for p in (*G.PARTS, "timing")} == dict(four=24, drift=24, R4=6, R20=6, P4=6, P20=6,
                                                                                                        mode0=6, timing=1)
       and {"four_s2700", "drift_s2723", "R4_s2800_k600", "P20_s2805_k605", "mode0_s2802"} <= set(st["runs"]) and "R4_s2800_k601" not in st["runs"]
       and st["key"] == a["key"] and not st["development"] and a["development"] and "R20_s9001_k951" in a["runs"] and len(a["runs"]) == 15
       and RUN.timed(st) == [2700, 2701, 2702, 2703] and RUN.timed(a) == [9000, 9001])
    own = {f"tools/recall_grid/{f}.py" for f in ("arms", "exact", "gen_v517", "particles", "run_v517", "timing")}
    probe = subprocess.run([sys.executable, "-c",
                            "import sys\nfrom tools.recall_grid import gen_v517 as G, run_v517\nG.make('mode0', 9000)\nG.make('R4', 9000, 950)\n"
                            "print('\\n'.join(m.__file__ for n, m in sys.modules.items() if n.startswith(('tools.', 'calib')) and getattr(m, "
                            "'__file__', None)))"],
                           capture_output=True, text=True, cwd=C.ROOT).stdout.split()
    loaded = {str(Path(f).resolve().relative_to(C.ROOT.resolve())) for f in probe if not f.endswith("__init__.py")}
    mine = {f for f in loaded if not f.startswith("calib/")}
    # recall_const/gen_v516 and recall_explore/{gen_v513, gen_v515, common}: names of taken seeds and helpers of the runner, nothing a record depends on
    ok(f"... digests of the code a record depends on: this package without summary, noise and tests, v5.16's grid, arms and streams, the shared core "
       f"and v5.14's generator, single modules of "
       f"calib, and one digest over all of calib; no other module of tools is loaded by a run except those that name the taken seeds ({len(loaded)} "
       f"loaded)",
       own <= set(st["code"]) and mine - set(st["code"]) == {"tools/recall_const/gen_v516.py",
                                                             *(f"tools/recall_explore/{f}.py" for f in ("common", "gen_v513", "gen_v515"))}
       and {f for f in st["code"] if not f.startswith("calib/")} <= mine and "calib/**/*.py" in st["code"]
       and len(st["code"]) == 6 + 3 + 3 + 5 + 1 + 1
       and set(st["data"]) == set(C.DATA) and st["spec"]["file"] == G.SPEC, str(mine ^ set(st["code"])))
    ok("... launch order: the long runs first, without the timing",
       [part(x) for x in RUN.ordered(a["runs"])] == [p for p in ("R4", "P4", "four", "R20", "P20", "mode0", "drift")
                                                                                                                for _ in range(2)])
    ok("the constants and the readings' limits are the specification's (precheck)", Z.precheck() is None)
    for mod, name, v in ((G, "SEEDS", tuple(range(2700, 2723))), (G, "SEEDS_H", tuple(range(2801, 2807))), (G, "LEVELS", (7, 14, 17, 24)),
                         (G, "AMP", 8.0), (G, "NOISE", 0.2),
                         (E, "POINTS", (1201, 2401)), (G, "ARMS", dict(G.ARMS, pf512=(500, "systematic"))),
                         (G, "ARMS", {k: v for k, v in G.ARMS.items() if k != "pf1024 redraws"}),
                         (G, "REPS", 3), (T, "DELAY", 1), (Z, "LIMITS", dict(Z.LIMITS, ratio=0.96)), (Z, "LIMITS", dict(Z.LIMITS, best=1.05)),
                         (Z, "EARLY", 6)):
        keep = getattr(mod, name)
        try:
            setattr(mod, name, v)
            ok(f"... another "
               f"{name}{' (' + str({k: x for k, x in v.items() if keep.get(k) != x} or 'one missing') + ')' if isinstance(v, dict) else ' ' + str(v)[:40]}: refused",
               refused(Z.precheck, "not those of"))
        finally:
            setattr(mod, name, keep)
    with tempfile.TemporaryDirectory() as td:
        d, x = str(Path(td) / "dev"), str(Path(td) / "devx")
        go, rec, tim, com = lambda *v: RUN.main(list(v)), G.record, TM.record, RUN.uncommitted

        def never(*a, **k):
            raise AssertionError("a filter run was started")
        G.record = TM.record = never
        try:
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            names = ["R4_s9000_k950", "P4_s9000_k950", "four_s9000", "R20_s9000_k950", "P20_s9000_k950", "mode0_s9000", "drift_s9000"]
            ok("a resumed launch with the same code, design and runs passes; other runs are refused", quiet(go, "jobs", "--out", d).split() == names
               and refused(lambda: go("manifest", "--out", d, "--seeds", "9000", "9001"), "different: runs"))
            new = lambda *v: ("manifest", "--out", x, *v)
            run = lambda n, o=d: ("run", n, "--out", o)
            for v, w in ((new("--seeds", "9000", "2723"), "study seed of v5.17"), (new("--seeds", "2803"), "study seed of v5.17"),
                         (new("--seeds", "2639"), "study seed of v5.16"),
                         (new("--seeds", "2500"), "study seed of v5.15"), (new("--seeds", "2400"), "study seed of v5.14"),
                         (new("--seeds", "2301"), "study seed of v5.13"),
                         (new("--seeds", "1081"), "study seed of v5.8"), (new("--seeds", "1091"), "frozen v5.12"), (new(), "needs --seeds"),
                         (new("--seeds", "9", "9"), "a seed twice"),
                         (("manifest", "--out", G.DIR, "--seeds", "9000"), "may not write to the study folder"),
                         (("manifest", "--out", G.DIR + "/dev", "--seeds", "9000"), "may not write to the study folder"),
                         (("timing", "--out", G.DIR), "may not write to the study folder"),
                         (run("four_s2700"), "study seed of v5.17"), (run("drift_s2710"), "study seed of v5.17"),
                         (run("mode0_s2800"), "study seed of v5.17"),
                         (run("R4_s2800_k600"), "study seed of v5.17"), (run("P20_s9000_k605"), "split id 605 is a study's (v5.17)"),
                         (run("R20_s9000_k400"), "split id 400 is a study's"), (run("P4_s9000_k529"), "frozen v5.12"),
                         (run("R4_s9000_k500"), "frozen v5.12"),
                         (run("four_s1090"), "frozen v5.12"), (run("four_s9001"), "is not a run of"), (run("four_s09000"), "not the name of"),
                         (run("E4_s9000_k950"), "not the name of"),
                         (run("R4_s9000"), "not the name of"), (run("four_s9000", x), "manifest.json is missing"),
                         (("timing", "--out", d), "7 are not there yet")):
                ok(f"{' '.join(v).replace(td, 'DIR')}: refused ({w})", refused(lambda: go(*v), w) and not Path(x).exists())
            RUN.uncommitted = lambda root=None: []
            ok("--study: only the study's runs, no --seeds", all(refused(lambda: go(*v, "--study"), w) for v, w in (
                (run("four_s9000"), "not a run of the study"), (run("R4_s2800_k601"), "not a run of the study"),
                (run("R4_s2801_k950"), "not a run of the study"),
                (run("four_s2800"), "not a run of the study"), (run("four_s2700"), "is not a run of"), (new("--seeds", "2700"), "takes no --seeds"))))
            G.record = lambda part, seed, split=None: dict(version=G.VERSION, queries=dict(n=[1]), seconds=0.0, ran=[part, seed, split])
            TM.record = lambda seeds: dict(version=G.VERSION, seconds=0.0, timed=seeds)
            quiet(go, "manifest", "--out", x, "--study")
            quiet(go, *run("four_s2700", x), "--study")
            quiet(go, *run("R20_s2805_k605", x), "--study")
            z = [json.loads((Path(x) / f"{n}.json").read_text()) for n in ("four_s2700", "R20_s2805_k605")]
            early = refused(lambda: go("timing", "--out", x, "--study"), "the timing comes after the runs: 76 are not there yet")
            for n in quiet(go, "jobs", "--out", x).split():
                (Path(x) / f"{n}.json").touch()
            quiet(go, "timing", "--out", x, "--study")
            t = json.loads((Path(x) / "timing.json").read_text())
            ok("... from committed code (a stand-in for the filters): the study's manifest and runs go ahead; the JSON has the manifest's key, "
               "development false; the timing waits for all 78 and "
               "takes the first four seeds; a development run into that folder is refused", len(quiet(go, "jobs", "--out", x).split()) == 78 and early
               and [r["ran"] for r in z] == [["four", 2700, None], ["R20", 2805, 605]]
               and all(r["manifest"] == st["key"] and r["development"] is False for r in (*z, t))
               and t["timed"] == [2700, 2701, 2702, 2703] and refused(lambda: go(*run("four_s9000", x)), "is not a run of"))
            G.record = never
            shutil.rmtree(x)
            for name in ("tools/recall_grid/arms.py", "tools/recall_const/grid.py", G.SPEC):
                RUN.uncommitted = lambda root=None: [f" M {name}"]
                ok(f"--study with an uncommitted {name}: refused at the launch, at a run and at the timing, naming the file; the summary in study "
                   f"mode too", all(
                    refused(lambda: go(*v, "--study"), f"equal to HEAD):  M {name}") for v in (new(), run("four_s2700", x), ("timing", "--out", x)))
                    and not Path(x).exists()
                    and refused(lambda: Z.main(["--dir", d]), f"equal to HEAD):  M {name}"))
            RUN.uncommitted = com
            f = Path(d) / "manifest.json"
            m = json.loads(f.read_text())
            f.write_text(json.dumps(dict(m, key="0" * 64)))
            ok("an edit of the code during a launch stops the runs that have not started, and the timing",
               refused(lambda: go(*run("four_s9000")), "changed since the launch")
               and refused(lambda: go("timing", "--out", d), "changed since the launch"))
            m["code"]["tools/recall_grid/particles.py"] = "0" * 64
            f.write_text(json.dumps(m))
            ok("... and a later launch into the folder", refused(lambda: go("manifest", "--out", d, "--seeds", "9000"),
                                                                 "code tools/recall_grid/particles.py"))
        finally:
            G.record, TM.record, RUN.uncommitted = rec, tim, com


GUARDED = ("calib/a.py", "tools/recall_explore/core.py", "tools/recall_const/grid.py", "tools/recall_grid/arms.py", "docs/notes/v517_spec.md")


def sandbox(root: Path, add: bool = True):
    """A repository with the guarded paths (small stand-ins) and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                     *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\njobs\n"), *((f, "x") for f in GUARDED)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER) if LAUNCHER.is_file() else (root / RUN.LAUNCHER).write_text("x")
    git("init", "-q")
    git("add", "-A")
    if add:
        git("add", "-f", RUN.LAUNCHER)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", RUN.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("the launcher not added (figs/ is ignored, git status alone is empty): named as not in HEAD", git("status", "--porcelain").stdout == ""
           and RUN.uncommitted(root) == [f"not in HEAD: {RUN.LAUNCHER}"])
        git("add", "-f", RUN.LAUNCHER)
        git("commit", "-q", "-m", "launcher")
        (root / "docs/notes/other.md").write_text("x")
        ok("everything guarded committed: nothing, whatever else is new", RUN.uncommitted(root) == [])
        for name in (*GUARDED, RUN.LAUNCHER):
            f = root / name
            old, seen = f.read_text(), []
            f.write_text(old + "# x")
            seen.append(RUN.uncommitted(root))
            f.unlink()
            seen.append(RUN.uncommitted(root))
            f.write_text(old)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen)
               and RUN.uncommitted(root) == [])
        (root / "tools/recall_grid/new.py").write_text("x")
        ok("... a new file in tools/recall_grid: named", RUN.uncommitted(root) == ["?? tools/recall_grid/new.py"])


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$3" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; exit 0 ;;
  jobs) cat "$STUB_JOBS"; exit 0 ;;
  timing) echo "left $(pgrep -f "$STUB_MARK" | wc -l | tr -d ' ')" >> "$STUB_LOG"; [ "$STUB_FAIL" = timing ] && exit 4; echo x > "$out/timing.json"; exit 0 ;;
esac
[ "$4" = "$STUB_FAIL" ] && exit 3
/bin/bash -c "exec -a $STUB_MARK sleep 0.05"
echo x > "$out/$4.json"
'''


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher is not here (figs/ is not in the repository)")
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        names, slog, jobs, mark = RUN.ordered(G.runs().values()), root / "calls", root / "jobs", f"v517stub{os.getpid()}"
        jobs.write_text("\n".join(names) + "\n")

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(slog),
                        STUB_JOBS=str(jobs), STUB_MARK=mark)
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **env))
        head, out, log = git("rev-parse", "HEAD").stdout.strip(), root / G.DIR, root / "figs/recall/logs/s17_v517_run.log"
        r = go(fail=names[7], BRPC_V517_WORKERS="2")
        ok("a failed run is logged and MISSING, exit code 1; the others are there", r.returncode == 1
           and set(names) - {p.stem for p in out.glob("*.json")} == {names[7]}
           and f"DONE {names[7]} rc=3" in log.read_text() and log.read_text().count("MISSING") == 1, r.stderr)
        (out / "timing.json").unlink()
        r = go(fail="timing")
        ok("... a failed timing too", r.returncode == 1 and "DONE timing rc=4" in log.read_text() and "MISSING timing" in log.read_text()
           and (out / f"{names[7]}.json").is_file())
        t, before = (out / f"{names[0]}.json").stat().st_mtime_ns, len(slog.read_text().splitlines())
        r = go()
        T_, calls, mod = log.read_text(), slog.read_text().splitlines(), "-m tools.recall_grid.run_v517"
        run = lambda n, k=" --study", o=G.DIR: f"{mod} run {n} --out {o}{k}"
        ok("... again: only what is missing runs, exit code 0; START with commit, 0 uncommitted files, 78 runs, 6 workers by default",
           r.returncode == 0
           and (out / f"{names[0]}.json").stat().st_mtime_ns == t and T_.count("ALLDONE") == 3 and "DEVELOPMENT" not in T_
           and all(f"commit {head} dirty 0 runs 78 and the timing workers {w}" in T_ for w in (2, 6))
           and calls[before:] == [f"{mod} manifest --out {G.DIR} --study", f"{mod} jobs --out {G.DIR}", f"{mod} timing --out {G.DIR} --study",
                                  "left 0"])
        first = calls[:calls.index("left 0") + 1]
        ok("... the manifest of the study first, then its jobs, each with --study, and the timing last, after the last worker has ended",
           first[:2] == [
            f"{mod} manifest --out {G.DIR} --study", f"{mod} jobs --out {G.DIR}"] and sorted(first[2:-2]) == sorted(run(n) for n in names)
           and first[-2:] == [f"{mod} timing --out {G.DIR} --study", "left 0"] and first[2] in [run(n) for n in names[:2]])
        dev, few = root / "dev", ["four_s9000", "R4_s9000_k950"]
        jobs.write_text("\n".join(few) + "\n")
        (root / "tools/recall_grid/new.py").write_text("x")
        (root / "docs/notes/v517_spec.md").write_text("another text")
        (root / "docs/notes/other.md").write_text("not guarded")
        n = len(slog.read_text().splitlines())
        r = go(BRPC_V517_SEEDS="9000 9001", BRPC_V517_OUT=str(dev))
        dl, new = (dev / "s17_v517_run.log").read_text(), slog.read_text().splitlines()[n:]
        ok("a development set: its seeds, folder and log, no --study, marked DEVELOPMENT, uncommitted files counted, the specification too",
           r.returncode == 0
           and {p.stem for p in dev.glob("*.json")} == {*few, "timing"} and "DEVELOPMENT seeds 9000 9001" in dl and " dirty 2 runs 2" in dl
           and log.read_text() == T_
           and new[0] == f"{mod} manifest --out {dev} --seeds 9000 9001" and sorted(new[2:-2]) == sorted(run(k, "", dev) for k in few)
           and new[-2:] == [f"{mod} timing --out {dev}", "left 0"])
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()),
                         len([c for c in slog.read_text().splitlines() if " run " in c or " timing " in c]))
        s = state()
        for env, w in ((dict(BRPC_V517_SEEDS="9000"), "together"), (dict(BRPC_V517_OUT=str(root / "dev2")), "together"),
                       (dict(BRPC_V517_WORKERS="0"), "WORKERS 0"),
                       (dict(BRPC_V517_WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(td, '.')}: refused, nothing started", r.returncode == 1 and w in r.stderr
               and "Nothing started" in r.stderr
               and state() == s)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed code, precheck, other code): its words shown, nothing started",
           r.returncode == 1
           and "manifest said no" in r.stderr and "Nothing started" in r.stderr and state() == s)
        jobs.write_text("")
        r = go()
        ok("... no list of runs: nothing started", r.returncode == 1 and "lists no runs" in r.stderr and state() == s)


def t_smoke():
    d = os.environ.get("BRPC_V517_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V517_SMOKE to the folder of a development launch")
        return
    m, X, t = Z.load(d, False)
    Y = Z.measures(X, t)
    L = Loops(X, t, Y, Z.readings(Y))
    ok(f"the smoke of the launcher ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries): every check of a record passed (the "
       f"standard arm = the existing filter at n <= 6, "
       f"equal numbers before the first change); the measures and readings = loops over the raw records ({L.n} numbers; none printed)", not L.bad,
       f"{len(L.bad)} differences")
    ok("... its tables are whole", whole((Path(d) / "tables.md").read_text(encoding="utf-8")) if (Path(d) / "tables.md").is_file() else True)


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in (t_schemes, t_evidence, t_history, t_runs, t_converge, t_exact, t_grid, t_streams, t_boundaries, t_blind, t_records, t_readings,
               t_summary, t_noise, t_timing, t_manifest, t_committed, t_launcher, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
