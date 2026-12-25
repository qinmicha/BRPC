"""Checks of v5.27 (docs/notes/v527_spec.md, "Checks before the first run").  Run from the repository root:

    python -m tools.recall_shared.test_v527 [t_same ...]

Development seeds only (9530-9543, 9700-9799).  faults_v527.py puts faults into a copy of the package and expects these checks to fail.
BRPC_V527_SMOKE = the folder of a finished development launch of s27_v527_run.sh (stage1 and stage2) adds t_smoke."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import numpy as np
from scipy.optimize import least_squares

from tools.recall_multi import exact
from tools.recall_multi import filters as F0
from tools.recall_multi import paper_arms as P0
from tools.recall_multi import streams as S
from tools.recall_multi.arms import G0, G0_LARGER, LARGER, paper_stream
from tools.recall_multi.model import Family

from . import arms as A
from . import decisions as D
from . import filters as F
from . import paper as P
from . import precheck
from . import readings as R
from . import report as T
from . import run_v527 as V
from . import scores as X
from . import shared as H
from . import streams as Z
from . import summary as U

SEED, OWN_SEED = 9730, 9705
SMALL = S.Design(visits=2, length=5, unseen=4)
OPEN = dict(D.DEVELOPMENT, EXTRA_PAPER=(("B-BRPC-F", 16384, 0.02),))      # as decided from v5.24: G0 is the candidate
EXTRA = "P-B-BRPC-F-16384-h0.02"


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
def stream(cell: str, seed: int = SEED, design: S.Design = SMALL):
    return Z.make(cell, seed, design)


@lru_cache(None)
def free(cell: str, seed: int = SEED):
    """The cell without the ambiguity rule: no regime is drawn again, which is what makes a stream slow."""
    with patched(Z, gap=lambda *a: math.inf, INSIDE=(-1.0, 4.0)):
        return Z.make.__wrapped__(cell, seed, SMALL)


def nameless(st, **kw):
    """The same rows and responses; the targets and `info` are gone, the length of a segment is wrong, and the regimes' names stand in blocks, so that none returns and most borders have
    the same name on both sides."""
    return replace(st, theta=np.full_like(st.theta, np.nan), info={}, length=7, order=np.sort(st.order)[::-1] + 1, **kw)


def blinded(st, t0: int):
    """Nameless, and other rows and responses from batch t0 on."""
    rng = np.random.default_rng(5)
    X, Y, s2 = st.X.copy(), st.Y.copy(), st.s2.copy()
    for t in range(t0, len(X)):
        X[t] = st.fam.draw_x(len(X[t]), rng)
        Y[t] = st.fam.ysim(X[t], rng.uniform(0, 3, (1, st.d)))[0] + 0.3 * rng.standard_normal(len(Y[t]))
        s2[t] = S.noise_rule(st.fam, X[t], Y[t], 0.2) if st.searched else st.s2[t]
    return nameless(st, X=X, Y=Y, s2=s2)


def rows(fam, th, curve, n: int, rng, noise: float = 0.2) -> tuple:
    X = rng.random((n, fam.dx))
    return X, fam.ysim(X, th)[0] + curve(X) + noise * rng.standard_normal(n)


# ------------------------------------------------------------------------------------------------------------ filter
def t_same():
    """Without an archive the loop is tools/recall_multi/filters.run, number for number."""
    for cell in ("S3", "D5", "V5_55"):
        st = stream(cell)
        for name, a in (("G0", G0), ("GM", replace(G0, memory="prior")), ("R2", replace(G0, restart="prior")), ("GM larger", replace(G0_LARGER, memory="prior"))):
            if name == "GM larger" and cell != "V5_55":
                continue
            old, new = F0.run(st, a, 1), F.run(st, a, 1)
            ok(f"{cell} {name}: means, jump masses and counts are those of v5.24's filter", np.array_equal(old.mean, new.mean) and np.array_equal(old.jump_mass, new.jump_mass, equal_nan=True)
               and np.array_equal(old.n, new.n))
    st = stream("V5_55")
    quiet = F.run(st, replace(G0, memory="prior"), 0, archive=H.Archive(st.fam, 0.2))
    plain = F.run(st, replace(G0, memory="prior"), 0)
    first = int(np.argmax(quiet.rho > 0)) if (quiet.rho > 0).any() else len(st.X)
    ok(f"with an archive it is the same filter until rho > 0 (batch {first})", first >= 2 * SMALL.length and np.array_equal(quiet.mean[:first], plain.mean[:first]) and first < len(st.X)
       and not np.array_equal(quiet.mean, plain.mean))
    refused("an arm of v5.24 that is not carried over", "only v5.24's G0, GM and R2", F.run, st, replace(G0, memory="proposal"))


class Spy(H.Archive):
    """Every segment as it came, and what b^ was from which batch on."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.came = []

    def close(self, X, y, start, span):
        self.came.append((np.array(X), np.array(y), span))
        return super().close(X, y, start, span)


def t_correction():
    """When a segment ends, and what batch t is weighted with: y - b^ and max(noise^2 + v, min SSE of the corrected rows / rows), b^ of segments closed before t."""
    born = np.array([3, 3, 7, 8, 8])
    end = lambda *w: F.segment_end(born, np.array(w), 3)
    ok("a segment ends when more than half of the mass is younger, and the next begins where most of that mass was born", [end(0.25, 0.25, 0.25, 0.125, 0.125), end(0.3, 0.19, 0.2, 0.11, 0.2), end(0.2, 0.2, 0.4, 0.1, 0.1), end(0.4, 0.2, 0.4, 0.0, 0.0),
                                                                                                                          F.segment_end(born, np.full(5, 0.2), 7)] == [None, 8, 7, None, None])
    for cell, base in (("V5_55", "G0"), ("V5_55", "R2"), ("S5", "GM")):
        st = stream(cell)
        spy = Spy(st.fam, 0.2)
        r = F.run(st, A.settings(base, ""), 0, archive=spy)
        raw = all(np.array_equal(y, st.Y[a:b].reshape(-1)) and np.array_equal(x, st.X[a:b].reshape(-1, 8)) for x, y, (a, b) in spy.came)
        ends = [s[1] for _, _, s in spy.came]
        ok(f"{cell} {base}: {len(ends)} segments, one after the other without a gap, with their raw rows", raw and [s[0] for _, _, s in spy.came] == [0, *ends[:-1]])
        if base == "R2":
            ok("told the change points it closes there", ends == [t for t in range(1, len(st.X)) if st.change[t]])
        if (cell, base) == ("V5_55", "G0"):
            true = [0, *(t for t in range(1, len(st.X)) if st.change[t])]
            whole = sum((a, b) in {s for _, _, s in spy.came} for a, b in zip(true, true[1:]))
            ok(f"it finds the changes: {whole} of {len(true) - 1} visits are segments from their first batch to their last", whole >= 6)
        again, b, v, k = H.Archive(st.fam, 0.2), np.zeros_like(st.Y), np.zeros(len(st.X)), 0
        for t in range(len(st.X)):
            # a filter that finds the change itself has seen batch t when it closes; one that is told closes before it
            while t and k < len(ends) and (r.starts[t - 1] >= ends[k] if base != "R2" else ends[k] <= t):
                x, y, (a, e) = spy.came[k]
                again.close(x, y, r.mean[e - 1], (a, e))
                k += 1
            if again.active:
                b[t], v[t] = again.b(st.X[t]), again.v
        ok(f"{cell} {base}: b^ and v of every batch are the archive's before the batch", np.array_equal(b, r.shown) and np.array_equal(v, r.v))
        if cell[0] == "V":
            ok(f"{cell} {base}: there is a correction to check", (v > 0).sum() > 3)
            want = np.array([S.noise_rule(st.fam, st.X[t], st.Y[t] - b[t], math.sqrt(0.04 + v[t])) if v[t] or b[t].any() else st.s2[t] for t in range(len(st.X))])
            ok(f"{cell} {base}: s_t^2 = max(noise^2 + v, min SSE of the corrected rows / rows)", np.allclose(want, r.s2, rtol=1e-12))
            floor = [t for t in range(len(st.X)) if v[t] > 0 and abs(r.s2[t] - 0.04 - v[t]) < 1e-12]
            ok(f"{cell} {base}: v is in the floor ({len(floor)} batches stand on it)", len(floor) >= 1)
    st = stream("S5")
    big = F.corrected(st, 3, np.zeros(20), 0.5, 0.2)
    ok("family S, noise given: s_t^2 = noise^2 + v", big[1] == 0.04 + 0.5 and np.array_equal(big[0], st.Y[3]))


def fed(run):
    """(what `run` gives, every call that hands the archive a segment: rows, responses, first guess, span).  A search from a wrong first guess ends at the same place, so the numbers alone do not show it."""
    calls, close = [], H.Archive.close

    def seen(self, X, y, start, span):
        calls.append(np.concatenate([X.ravel(), y, start, span]))
        return close(self, X, y, start, span)
    with patched(H.Archive, close=seen):
        return run(), np.concatenate(calls or [np.zeros(0)])


def t_look():
    """No arm sees a later batch, a target, a regime's name, or where the visits begin and how long they are."""
    st, n = stream("V5_55"), 32
    other, plain = blinded(st, n), nameless(st)
    ok("the check hides them: other names, order and length, no target", plain.length != st.length and not np.array_equal(plain.order, st.order) and np.isnan(plain.theta).all() and not plain.info
       and (np.diff(plain.order) == 0).any() and np.array_equal(plain.Y, st.Y) and not np.array_equal(plain.change, st.change))
    for name in ("G0", "GM", "G0+SJ", "GM+SJ", "G0+SH", "G0+AVG"):
        (a, x), (b, y) = (fed(lambda: A.particle(s, name, 0)) for s in (st, plain))
        ok(f"{name}: the whole run is the same without names, order, length and targets", all(np.array_equal(getattr(a, k), getattr(b, k), equal_nan=True) for k in ("mean", "forecast", "shown", "s2", "v", "starts")))
        ok(f"{name}: so is what the archive is given", np.array_equal(x, y) and bool(len(x)) == ("+" in name))
        a, b = (A.particle(s, name, 0) for s in (st, other))
        same = np.array_equal(a.mean[:n], b.mean[:n]) and np.array_equal(a.forecast[1:n], b.forecast[1:n]) and np.array_equal(a.shown[:n], b.shown[:n]) and np.array_equal(a.s2[:n], b.s2[:n])
        ok(f"{name}: batches before {n} do not depend on later ones or on the truth", same and not np.array_equal(a.mean[n:], b.mean[n:]) and np.array_equal(a.starts[:n], b.starts[:n]))
        if "+" in name:
            ok(f"{name}: a correction was at work before batch {n}", a.shown[:n].any())
    (a, x), (b, y) = (fed(lambda: P.run("B-BRPC-F", s, SEED, 256, H.Archive(s.fam, 0.2))) for s in (st, plain))
    ok("the paper's code with the correction by its own restarts: the whole run is the same", len(x) and np.array_equal(x, y) and all(np.array_equal(a[k], b[k], equal_nan=True) for k in ("theta", "shown", "s2", "forecast_mean", "closed")) and a["shown"].any())
    a, b = (P.run("B-BRPC-F", s, SEED, 256, H.Archive(s.fam, 0.2)) for s in (st, other))
    ok("the paper's code with the correction by its own restarts: the same", np.array_equal(a["theta"][:n], b["theta"][:n]) and np.array_equal(a["shown"][:n], b["shown"][:n])
       and np.array_equal(a["forecast_mean"][1:n], b["forecast_mean"][1:n]) and a["shown"][:n].any())


def t_forecast():
    """The forecast: 128 particles, b^, a ridge fit of the open segment; made before the batch."""
    st, basis = stream("V5_55"), H.Basis(8, F.OWN)
    cloud, b = np.random.default_rng(1).uniform(0, 3, (7, 5)), lambda X: 3.0 + X[:, 0]
    th = cloud[0]
    got = F.forecast_of(basis, st, 9, 5, th, cloud, b, 0.2)
    X, y = st.X[5:9].reshape(-1, 8), st.Y[5:9].reshape(-1)
    r = y - st.fam.ysim(X, th)[0] - b(X)
    Phi, p = basis(X, 10), basis.terms(10)
    cov = max((r * r).mean() - 0.04, 0.01) / p * Phi @ Phi.T + 0.04 * np.eye(len(X))
    want = st.fam.ysim(st.X[9], cloud).mean(0) + b(st.X[9]) + max((r * r).mean() - 0.04, 0.01) / p * basis(st.X[9], 10) @ (Phi.T @ np.linalg.solve(cov, r))
    ok("a forecast = mean response + b^ + the Gaussian-process mean of the open segment's residuals", np.allclose(got, want, atol=1e-9))
    run = F.run(st, A.settings("GM", ""), 0)
    ok("no forecast of the first batch, one of every other", np.isnan(run.forecast[0]).all() and np.isfinite(run.forecast[1:]).all())


# ------------------------------------------------------------------------------------------------------------ archive
def hand_made(seed: int, G: int = 4, shared: float = 0.2, own: float = 0.1, n: int = 200, noise: float = 0.2, size: int = 3, d: int = 3):
    """An archive, told the noise 0.2, of G regimes with a known b and known c_r in the basis; (archive, true b coefficients)."""
    rng, fam = np.random.default_rng([527, seed]), Family(8, d)
    basis = H.Basis(8)
    p = basis.terms(size)
    beta = rng.standard_normal(p) * math.sqrt(shared / p)
    a = H.Archive(fam, 0.2)
    for r in range(G):
        u = beta + rng.standard_normal(p) * math.sqrt(own / p)
        th = rng.uniform(0.3, 2.7, d)
        X, y = rows(fam, th, lambda X: basis(X, size) @ u, n, rng, noise)
        a.close(X, y, th, (10 * r, 10 * r + 10))
    return a, beta


def t_basis():
    b, X = H.Basis(8), np.random.default_rng(2).random((200000, 8))
    Phi = b(X[:, :], 5)
    ok("the terms of a smaller basis are the first of a larger one", np.array_equal(b(X[:50], 5), b(X[:50], 40)[:, :b.terms(5)]) and b.terms(5) == 49 and b(X[:3], 40).shape[1] == b.terms(40) == len(b.degree))
    K = Phi.T @ Phi / len(X)
    ok("unit variance, and a constant", np.abs(np.diag(K) - 1).max() < 0.02 and np.all(Phi[:, 0] == 1))
    waves = b(X[:100], 3)[:, 9:].reshape(100, 3, 8)
    ok("cosines: degree first, then input", np.allclose(waves[:, 1, 4], math.sqrt(2) * np.cos(2 * math.pi * X[:100, 4])))


def t_search():
    """theta^ is the least-squares minimum over the box."""
    fam, rng, far = Family(8, 5), np.random.default_rng(3), []
    for k in range(4):
        th = rng.uniform(0.1, 2.9, 5)
        X, y = rows(fam, th, lambda X: 0.8 * np.cos(math.pi * X[:, 0]), 200, rng)
        s = H.Search(fam)
        got, sse = s.globally(X, y, np.full(5, 1.5))
        ref = min((least_squares(lambda t: fam.ysim(X, t)[0] - y, x0, bounds=(fam.lo, fam.hi), x_scale=1.0, xtol=1e-12, ftol=1e-12, gtol=1e-12) for x0 in [got, th, *rng.uniform(0, 3, (6, 5))]),
                  key=lambda r: r.cost)
        far.append((sse - 2 * ref.cost, np.abs(got - ref.x).max()))
        ok(f"search {k}: SSE {sse:.4f}, no start of scipy's search ends lower", sse <= 2 * ref.cost + 1e-3 and abs(sse - ((y - fam.ysim(X, got)[0]) ** 2).sum()) < 1e-9)
    ok(f"and theta^ agrees ({max(f[1] for f in far):.1e})", max(f[1] for f in far) < 2e-3)
    ok("the work is counted: a search in the tables and as another simulator would need it", s.searches == 1 and s.points >= (H.GRID + H.STARTS) * 200 and s.general > 10 * s.points)


def t_groups():
    """One theta explains both segments: one group; a revisit is no second witness, whatever theta^ says."""
    fam, basis = Family(8, 5), H.Basis(8)
    rng = np.random.default_rng(4)
    th = [rng.uniform(0.3, 2.7, 5) for _ in range(3)]
    u = [rng.standard_normal(41) * math.sqrt(0.3 / 41) for _ in range(3)]
    a, order = H.Archive(fam, 0.2), [0, 1, 0, 2, 1, 0]
    for s, r in enumerate(order):
        X, y = rows(fam, th[r], lambda X: basis(X, 4) @ u[r], 200, rng)
        a.close(X, y, th[r], (10 * s, 10 * s + 10))
    ok(f"six visits of three regimes are three groups ({[g.spans for g in a.groups]})", [sorted({order[s[0] // 10] for s in g.spans}) for g in a.groups] == [[0], [1], [2]] and [g.n for g in a.groups] == [600, 400, 200])
    g = a.groups[0]
    th0, sse = H.Search(fam).locally(g.X, g.y, g.th)
    ok("the group's theta is that of all its rows", np.abs(th0 - g.th).max() < 1e-4 and abs(g.sse - ((g.y - fam.ysim(g.X, g.th)[0]) ** 2).sum()) < 1e-9 and abs(g.e - g.sse) < 1e-9)
    one, two = a.groups[1], a.groups[2]
    gain, _, joint = H.same_regime(a.search, one, two)
    want = (joint - one.sse - two.sse) / ((one.sse + two.sse) / 600) - 5 * math.log(600)
    ok(f"the rule is BIC: misfit saved in units of the residual variance less d ln(rows) = {want:.1f}", abs(gain - want) < 1e-9 and gain > 0)
    # the joint fit descends from the thetas of BOTH groups: one of them sits in a wrong basin
    X, y = rows(fam, th[0], lambda X: basis(X, 4) @ u[0], 400, rng)
    good, best = a.search.globally(X, y, th[0])
    wrong = next(v for v in (a.search.locally(X, y, rng.uniform(0, 3, 5))[0] for _ in range(200)) if ((y - fam.ysim(X, v)[0]) ** 2).sum() > 1.2 * best)
    left, right = (H.Group(X[k], y[k], v, ((y[k] - fam.ysim(X[k], v)[0]) ** 2).sum(), [(0, 10)]) for k, v in ((slice(0, 200), wrong), (slice(200, 400), good)))
    ok("two groups are fitted together from the theta of either", all(abs(H.same_regime(a.search, *p)[2] - best) < 1e-6 * best for p in ((left, right), (right, left))))
    for gains, want in (((-1.0, -5.0, 3.0), 1), ((-5.0, -1.0, -2.0), 0), ((2.0, 1.0, 3.0), 3)):
        few = H.Archive(fam, 0.2)
        few.groups = [H.Group(X[:80], y[:80], good, 1.0, [(k, k + 4)]) for k in range(3)]
        with patched(H, same_regime=lambda search, g, new: (gains[g.spans[0][0]], good, 1.0)):
            few.add(H.Group(X[80:160], y[80:160], good, 1.0, [(50, 54)]))
        ok(f"gains {gains}: the segment joins the best group, or opens one", [(50, 54) in g.spans for g in few.groups].index(True) == want and len(few.groups) == (4 if want == 3 else 3))
    short = H.Archive(fam, 0.2)
    ok("a segment under four batches does not enter", not short.close(g.X[:60], g.y[:60], g.th, (0, 3)) and not short.closed and short.close(g.X[:80], g.y[:80], g.th, (0, 4)))
    ok("one group: no correction", not short.active and not short.b(g.X[:5]).any() and short.v == 0.0)


def dense(g, basis, p: int, variance: float):
    r = g.y - Family(8, len(g.th)).ysim(g.X, g.th)[0]
    return r, basis(g.X, H.SIZES[-1])[:, :p], max(float(r @ r) / g.n - variance, H.FLOOR * variance)


def t_solve():
    """Curves, T, rho, v, SH and the marginal likelihood against dense Gaussian algebra on random archives."""
    worst = dict.fromkeys(("evidence", "curve and rho", "SH"), 0.0)
    for k in range(5):                                   # the last with more noise than the archive is told
        a, _ = hand_made(k, G=2 + k, shared=(0.0, 0.05, 0.2, 0.3, 0.3)[k], own=0.1, n=100, noise=0.2 if k < 4 else 0.35)
        basis, G = a.basis, len(a.groups)
        ok(f"archive {k}: {2 + k} regimes, {G} groups, variance beside the curves {a.variance:.2f}", G == 2 + k and (a.variance > 0.05) == (k == 4))
        by = {}
        for M in (5, 10):
            p = basis.terms(M)
            for q in H.NOISES:
                total = 0.0
                for g in a.groups:
                    r, Phi, s = dense(g, basis, p, q * a.s2)
                    C = q * a.s2 * np.eye(g.n) + s / p * Phi @ Phi.T
                    sign, logdet = np.linalg.slogdet(C)
                    value = -0.5 * (g.n * math.log(2 * math.pi) + logdet + r @ np.linalg.solve(C, r))
                    worst["evidence"] = max(worst["evidence"], abs(value - g.log_evidence(p, q * a.s2)))
                    total += value
                by[M, q * a.s2] = total
        best = max(((sum(g.log_evidence(basis.terms(M), q * a.s2) for g in a.groups), M, q * a.s2) for M in H.SIZES for q in H.NOISES))
        ok(f"archive {k}: basis {a.size} and variance {a.variance:.2f} have the largest marginal likelihood", (best[1], best[2]) == (a.size, a.variance) and best[0] >= max(by.values()) - 1e-6)
        p, X = basis.terms(a.size), np.concatenate([g.X for g in a.groups])
        U_ = np.array([s / p * Phi.T @ np.linalg.solve(a.variance * np.eye(len(r)) + s / p * Phi @ Phi.T, r) for r, Phi, s in (dense(g, basis, p, a.variance) for g in a.groups)])
        curves = U_ @ basis(X, a.size).T                  # [groups, rows]
        mean = curves.mean(0)
        T_ = ((curves - mean) ** 2).mean(1).sum() / (G - 1)
        rho = max(0.0, 1.0 - T_ / (G * (mean ** 2).mean()))
        new = X[:40] * 0.9
        worst["curve and rho"] = max(worst["curve and rho"], abs(rho - a.rho), abs(rho * T_ / G - a.v), np.abs(a.b(new) - rho * basis(new, a.size) @ U_.mean(0)).max())
        plain = H.Archive(a.fam, 0.2, "AVG")
        plain.groups = a.groups
        plain.solve()
        ok(f"archive {k}: AVG is the plain mean of the same curves (rho of SJ {rho:.2f})", np.allclose(plain.b(new), basis(new, a.size) @ U_.mean(0), atol=1e-9) and plain.rho == 1.0 and abs(plain.v - T_ / G) < 1e-9)
        h = H.Archive(a.fam, 0.2, "SH")
        h.groups = a.groups
        h.solve()
        worst["SH"] = max(worst["SH"], *against_dense(h, new))
    for what, v in worst.items():
        ok(f"{what}: largest difference to dense algebra {v:.1e}", v < 1e-6)


def against_dense(h, new) -> tuple:
    """SH's mean, v and P(shared) from the joint Gaussian of all groups' residuals."""
    basis, s2, p = h.basis, h.variance, h.basis.terms(h.size)
    parts = [dense(g, basis, p, s2) for g in h.groups]
    r, Phi = np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts])
    of = np.repeat(np.arange(len(parts)), [len(q[0]) for q in parts])
    X = np.concatenate([g.X for g in h.groups])
    sizes = [(0.0, 0.5)] + [(m * s2, 0.5 / len(H.MULTIPLES)) for m in H.MULTIPLES]
    found = []
    for k in H.DECAYS:
        w = np.maximum(basis.degree[:p], 1.0) ** -float(k)
        K = (Phi * (w / w.sum())) @ Phi.T
        cross, at_x = (basis(new, h.size) * (w / w.sum())) @ Phi.T, (basis(X, h.size) * (w / w.sum())) @ Phi.T
        for tb, pb in sizes:
            for tc, pc in sizes:
                C = s2 * np.eye(len(r)) + tb * K + tc * K * (of[:, None] == of[None])
                L = np.linalg.cholesky(C)
                z, B = np.linalg.solve(L, r), np.linalg.solve(L, tb * at_x.T)
                sol = np.linalg.solve(L.T, z)
                var = tb * ((basis(X, h.size) ** 2) @ (w / w.sum())) - (B ** 2).sum(0)
                found.append((math.log(pb * pc) - np.log(np.diag(L)).sum() - 0.5 * z @ z, tb * cross @ sol, tb * at_x @ sol, var.mean(), tb))
    l = np.array([f[0] for f in found])
    q = np.exp(l - l.max())
    q /= q.sum()
    mean, at = sum(a * f[1] for a, f in zip(q, found)), sum(a * f[2] for a, f in zip(q, found))
    v = sum(a * (f[3] + (f[2] ** 2).mean()) for a, f in zip(q, found)) - (at ** 2).mean()
    return np.abs(mean - h.b(new)).max(), abs(v - h.v), abs(sum(a for a, f in zip(q, found) if f[4]) - h.rho)


def t_shrink():
    """With known b, c_r and noise: T / G is the mean squared error of the mean curve, rho falls to 0 with nothing shared, and SJ is nearer to b than the plain mean."""
    X, out = np.random.default_rng(6).random((4000, 8)), {}
    for shared, own in ((0.0, 0.2), (0.2, 0.2)):
        rec = []
        for k in range(60):
            rng, fam = np.random.default_rng([528, k]), Family(8, 3)
            a, p = H.Archive(fam, 0.2), H.Basis(8).terms(4)
            beta = rng.standard_normal(p) * math.sqrt(shared / p)
            for r in range(5):                           # curves only: theta is known, so nothing but b, c_r and noise is in the residuals
                u, th = beta + rng.standard_normal(p) * math.sqrt(own / p), rng.uniform(0.3, 2.7, 3)
                x, y = rows(fam, th, lambda x: a.basis(x, 4) @ u, 400, rng)
                g = H.Group(x, y, th, 0.0, [(0, 10)])
                g.residuals(fam, a.basis)
                a.groups.append(g)
            a.random_effects(a.basis.terms(a.size))
            true = a.basis(X, 4) @ beta
            both = a.b(X)
            rec.append((a.rho, a.v / a.rho if a.rho else np.nan, ((both / a.rho - true) ** 2).mean() if a.rho else np.nan, ((both - true) ** 2).mean()))
        out[shared] = np.array(rec)
    v = out[0.2]
    ok(f"T / G {np.nanmean(v[:, 1]):.4f} against the mean curve's squared error {np.nanmean(v[:, 2]):.4f} (own part 0.2 / 5 regimes)", abs(np.nanmean(v[:, 1]) / np.nanmean(v[:, 2]) - 1) < 0.15)
    ok(f"half shared: rho {v[:, 0].mean():.2f}, near 1 - 0.04 / 0.24", 0.70 < v[:, 0].mean() < 0.90)
    z = out[0.0]
    ok(f"nothing shared: rho {z[:, 0].mean():.2f}, and b^'s mean square {z[:, 3].mean():.4f} is under a third of the plain mean's 0.04", z[:, 0].mean() < 0.25 and z[:, 3].mean() < 0.04 / 3)


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    st = Z.make("V5_55", 9531)
    ok("the pilot's stream at seed 9531, number for number", hashlib.sha256(st.X.tobytes() + st.Y.tobytes() + st.order.tobytes()).hexdigest() == PILOT)
    X = np.random.default_rng(7).random((60000, 8))
    K, W = Z.smooth(X).T @ Z.smooth(X) / len(X), Z.rough(X).T @ Z.rough(X) / len(X)
    ok(f"every feature has variance 1; the rough ones are uncorrelated, a line and the lowest cosine are not ({K[0, 1]:.3f})", max(np.abs(np.diag(K) - 1).max(), np.abs(W - np.eye(40)).max()) < 0.03
       and abs(K[0, 1] / math.sqrt(K[0, 0] * K[1, 1]) + 0.9927) < 0.002)
    pairs = [(0, 1, 1, 2), (3, 4, 2, 2), (5, 7, 1, 1)]
    Q, B = Z.products(X, pairs), H.Basis(8)(X, 10)
    ok("products: variance 1, orthogonal to the additive basis", np.abs((Q ** 2).mean(0) - 1).max() < 0.03 and np.abs(Q.T @ B / len(X)).max() < 0.03)
    size = {}
    for cell in ("V5_00", "V5_25", "V5_90", "V5R", "V5I"):
        shared, own = [], []
        for seed in range(SEED, SEED + 5):
            v = free(cell, seed)
            shared.append((v.info["b"] ** 2).mean())
            r = v.info["clean"] - np.array([v.fam.ysim(x, th)[0] for x, th in zip(v.X, v.info["generating"])]) - v.info["b"]
            own.append((r ** 2).mean())
        size[cell] = np.mean(shared), np.mean(own)
    share = lambda c: Z.split(c)[2]
    for c, (b, o) in size.items():
        ok(f"{c}: mean squares of b {b:.3f} and c_r {o:.3f}, expected {share(c) * 0.327:.3f} and {(1 - share(c)) * 0.327:.3f}", abs(b - share(c) * 0.327) <= 0.3 * share(c) * 0.327 and abs(o - (1 - share(c)) * 0.327) <= 0.3 * (1 - share(c)) * 0.327)
    a, z = free("V5_00"), free("V5_90")
    ok("cells of one seed share rows, order and noise", np.array_equal(a.X, z.X) and np.array_equal(a.order, z.order) and np.allclose(a.Y - a.info["clean"], z.Y - z.info["clean"]))
    v, fam = stream("V5_55"), stream("V5_55").fam
    for r in range(2):                                   # the target is the projection: a second search on other rows
        t = int(np.flatnonzero(np.repeat(v.order, v.length) == r)[0])
        Xr = np.random.default_rng(8 + r).random((20000, 8))
        Phi, g = np.concatenate([Z.smooth(v.X[k]) for k in range(len(v.X)) if v.order[k // v.length] == r]), np.concatenate([v.info["clean"][k] - fam.ysim(v.X[k], v.info["generating"][k])[0] for k in range(len(v.X)) if v.order[k // v.length] == r])
        u = np.linalg.lstsq(Phi, g, rcond=None)[0]
        z = fam.ysim(Xr, v.info["generating"][t])[0] + Z.smooth(Xr) @ u
        th = H.Search(fam).globally(Xr, z, v.info["generating"][t])[0]
        ok(f"regime {r}: target against the projection on 20,000 other rows ({np.abs(th - v.theta[t]).max():.3f})", np.abs(th - v.theta[t]).max() < 0.06)
    w = free("V5T")
    ok("V5T: b goes from one curve to an independent one in equal steps, every visit has a target of its own", turned(w))
    ok("and its coefficients, made again from the seed alone, are the stream's", redrawn(w))
    m = free("V5M")
    b = {r: np.linalg.lstsq(Z.smooth(m.X[m_of(m, r)].reshape(-1, 8)), m.info["b"][m_of(m, r)].reshape(-1), rcond=None)[0] for r in range(5)}
    ok("V5M: regimes 1-3 have one b, 4-5 another", np.allclose(b[0], b[2]) and np.allclose(b[3], b[4]) and abs(np.corrcoef(b[0], b[3])[0, 1]) < 0.5)
    ok("V5U: every regime once", np.array_equal(free("V5U").order, np.arange(SMALL.unseen)))
    noise = [free("V5Q", s).info["noise"] for s in range(SEED, SEED + 3)]
    ok(f"V5Q: another noise in every stream ({noise}), and the rule is told 0.2", len(set(noise)) == 3 and all(0.1 <= v <= 0.4 for v in noise) and free("V5Q").s2.min() >= 0.04
       and abs((free("V5Q").Y - free("V5Q").info["clean"]).std() / noise[0] - 1) < 0.1)
    drawn = [stream(c, s).info["drawn"] for c in ("V5_55", "V5W") for s in (SEED, SEED + 1)]
    ok(f"V5W keeps what the rule refuses elsewhere: drawn per regime {np.mean(drawn[2:]):.1f} against {np.mean(drawn[:2]):.1f}", np.mean(drawn[2:]) < 1.4 < np.mean(drawn[:2]))
    c = np.array([[1.0, 1.0], [3.0, 3.0]])
    ok("shares: one-way random effects by hand", Z.shares(c) == (4.0 - 2.0 / 2, 2.0))
    d = stream("D5")
    ok("D and S are v5.24's, with the noiseless responses beside them", np.array_equal(d.Y, S.make("D", 5, SEED, SMALL).Y) and abs((d.Y - d.info["clean"]).std() - 0.2) < 0.01
       and abs((stream("S5").Y - stream("S5").info["clean"]).std() - 0.2) < 0.01)
    refused("an unknown cell", "unknown cell", Z.make, "V5Z", SEED, SMALL)


PILOT = "3487a1a4103e35dab48fb81599b48d12146a985a5af18ac423c4cd6e70bf9aa9"


def m_of(st, r: int) -> np.ndarray:
    return np.flatnonzero(np.repeat(st.order, st.length) == r)


def redrawn(st) -> bool:
    return np.array_equal(st.info["b"], np.array([Z.smooth(x) @ X.drift(st.seed, len(st.order))[t // st.length] for t, x in enumerate(st.X)]))


def turned(st) -> bool:
    u = [np.linalg.lstsq(Z.smooth(st.X[a:a + st.length].reshape(-1, 8)), st.info["b"][a:a + st.length].reshape(-1), rcond=None)[0] for a in range(0, len(st.X), st.length)]
    level = st.theta[::st.length]
    n = len(u) - 1
    turn = [u[k] @ u[0] for k in range(n + 1)]
    want = [math.cos(k * math.pi / 2 / n) * u[0] @ u[0] + math.sin(k * math.pi / 2 / n) * u[n] @ u[0] for k in range(n + 1)]
    back = [(a, b) for a in range(n + 1) for b in range(a) if st.order[a] == st.order[b]]
    return np.allclose(turn, want) and all(0 < np.abs(level[a] - level[b]).max() for a, b in back)


# ------------------------------------------------------------------------------------------------------------ the paper's code
def t_paper():
    st = stream("V5_55")
    for method in A.METHODS:
        old = P0.run(method, P0.Config(noise=np.sqrt(st.s2), particles=256, forecast=True), paper_stream(st), SEED)
        new = P.run(method, st, SEED, 256)
        bad = [k for k in old if k not in ("cpu", "seconds") and isinstance(old[k], np.ndarray) and not (k in new and same(old[k], new[k]))]
        ok(f"{method}: batch by batch without a correction it is paper_arms.run, {sum(isinstance(v, np.ndarray) for v in old.values())} fields {bad}", not bad and "theta" in old)
    spy = Spy(st.fam, 0.2)
    r = P.run("B-BRPC-F", st, SEED, 256, spy)
    at = [t for t in range(1, len(st.X)) if r["restart"][t] in P0.THETA_RESTARTS]
    ok(f"own: its own restarts close the segments, {len(at)} of them, raw rows", [s[1] for *_, s in spy.came] == at and [s[0] for *_, s in spy.came] == [0, *at[:-1]]
       and all(np.array_equal(y, st.Y[a:b].reshape(-1)) for _, y, (a, b) in spy.came))
    ok("own: only segments of four batches enter", list(r["closed"]) == [b for a, b in zip([0, *at], at) if b - a >= H.SHORTEST])
    again, good, k, seen = H.Archive(st.fam, 0.2), True, 0, 0
    for t in range(len(st.X)):
        while k < len(at) and at[k] < t:                  # the batch of the restart itself still had the old b^
            x, y, span = spy.came[k]
            again.close(x, y, np.clip(r["theta"][span[1] - 1], 0, 3), span)
            k += 1
        b = again.b(st.X[t]) if again.active else np.zeros(20)
        good &= np.array_equal(b, r["shown"][t])
        if again.active:
            seen += 1
            good &= abs(r["s2"][t] - S.noise_rule(st.fam, st.X[t], st.Y[t] - b, math.sqrt(0.04 + again.v))) < 1e-12
    ok(f"own: b^ and the noise scale come from its own archive, from the batch after the restart ({seen} batches)", good and seen > 3)
    b, s2 = np.random.default_rng(9).standard_normal(st.Y.shape) * 0.1, st.s2 * 1.1
    ours = P.run("B-BRPC-F", st, SEED, 256, shown=(b, s2))
    want = P0.run("B-BRPC-F", P0.Config(noise=np.sqrt(s2), particles=256, forecast=True), paper_stream(replace(st, Y=st.Y - b)), SEED)
    ok("ours: the paper's code on the responses and noise scales it is shown; its forecast has b^ added", np.array_equal(ours["theta"], want["theta"]) and np.allclose(ours["forecast_mean"][1:], (want["forecast_mean"] + b)[1:]))
    refused("two corrections at once", "one correction", P.run, "B-BRPC-F", st, SEED, 16, H.Archive(st.fam, 0.2), (b, s2))


def same(a, b) -> bool:
    return np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b)


# ------------------------------------------------------------------------------------------------------------ arms and records
def t_arms():
    d = OPEN
    main, plain = A.of_cell("V5_55", d), A.of_cell("V5R", d)
    ok("the arms of the main cell: GM and GM+SJ beside the candidate G0", set(main) == {"G0", "GM", "G0+SJ", "GM+SJ", "G0+SH", "R2", "R2+SJ", "G0x4", "GMx4", "G0+SJx4", "GM+SJx4", "G0+SHx4", "R2x4", "R2+SJx4", "G0+AVG", "G0+b"} and len(main) == 16)
    ok("of another cell, of d = 3", len(plain) == 10 and A.of_cell("V3_55", d) == ["G0", "GM", "G0+SJ", "GM+SJ"] and "G0+AVG" in A.of_cell("S5", d) and "G0+AVG" not in plain)
    ok("with GM as candidate", {"GM+SH", "GM+AVG", "GM+b"} <= set(A.of_cell("V5_55", dict(d, CANDIDATE="GM"))))
    ok("the paper's arms, in family D too: the constant hazard and BRPC-F without a detector", len(A.contest(d)) == 7 and {EXTRA, R.UNDETECTED} <= set(A.paper_of("D5", d)) and len(A.with_correction()) == 4 and len(A.paper_of("V5_55", d)) == 14
       and len(A.paper_of("D5", d)) == 11 and A.paper_of("V5U", d) == ["P-B-BRPC-F-16384", "P-B-BRPC-F-16384+own"])
    more = dict(d, EXTRA_PAPER=(("BRPC-E", 8192), ("B-BRPC-F", 8192), ("B-BRPC-F", 8192, 0.02)))
    ok("a configuration that won in v5.24 joins, one that is there does not come twice", A.contest(more) == A.contest(d)[:6] + ["P-BRPC-E-8192", "P-B-BRPC-F-8192-h0.02"])
    ok("streams of the paper's arms", [A.paper_streams(c) for c in ("V5_55", "D5", "V5R", "V5_00", "S5", "V3_55")] == [32, 16, 12, 0, 0, 0])
    st = stream("V5_55")
    for name, base, kind, big in (("G0+SJ", "G0", "SJ", ""), ("GM+SJ", "GM", "SJ", ""), ("G0+SH", "G0", "SH", ""), ("G0+AVG", "G0", "AVG", ""), ("R2+SJx4", "R2", "SJ", LARGER)):
        with patched(F, run=lambda st, a, rep, **kw: (a, rep, kw)):
            a, rep, kw = A.particle(st, name, 1)
        ok(f"{name} is its filter with its rule at its budget", a == A.settings(base, big) and kw["archive"].kind == kind and rep == 1 and a.stay == (16384 if big else 4096))
    told = A.particle(st, "G0+b", 0)
    ok("C+b is shown the true b", np.allclose(told.shown, st.info["b"]) and told.archive is None and np.allclose(told.s2, [S.noise_rule(st.fam, x, y - b, 0.2) for x, y, b in zip(st.X, st.Y, st.info["b"])]))
    f = np.where(np.arange(20) < 10, 1.0, -1.0) + st.info["clean"]
    ok("the response is scored against the noiseless responses", np.allclose(A.response(st, f), 1.0))
    run = A.particle(st, "GM+SJ", 0)
    r = A.record(st, [run, run])
    ok("a record: runs first, calls per batch, the correction's own work apart", r["mean"].shape == (2, len(st.X), 5) and len(r["cost"]) == 2 and r["extra"][0]["points"] > 0 and r["history"][0][-1]["groups"] == len(run.archive.groups))
    spans = [[(0, 5), (10, 15)], [(5, 10)], [(15, 20), (20, 25)], [(25, 32)]]
    fake = SimpleNamespace(groups=[SimpleNamespace(spans=v) for v in spans], closed=[(*s, None) for v in spans for s in v])
    names = SimpleNamespace(order=np.array([0, 1, 0, 0, 2, 1, 2]), length=5)
    ok("groups against regimes by hand", A.grouping(names, fake) == dict(groups=4, regimes=3, split=2, merged=1, archived=6, mixed=1))
    e = stream("V3_55")
    ex = A.exact_records(e)
    g = A.particle(e, "G0+SJ", 0)
    want = exact.Grid(replace(e, Y=e.Y - g.shown, s2=g.s2)).run()[0]
    ok("E+SJ is the exact filter on what G0+SJ was shown", np.array_equal(ex["E+SJ"]["shown_to"], g.mean) and np.array_equal(ex["E+SJ"]["mean"][0], want) and g.shown.any() and ex["E"]["mean"].shape == (1, len(e.X), 3)
       and np.array_equal(ex["E"]["mean"][0], exact.Grid(e).run()[0]))
    calls = []
    with patched(P, run=lambda *a, **kw: calls.append((*a, kw["hazard"])) or (_ for _ in ()).throw(KeyError)):
        for name in ("P-B-BRPC-F-8192", "P-C-BRPC-F-16384", "P-B-BRPC-F-16384+own", "P-B-BRPC-F-8192+ours", "P-B-BRPC-F-8192-h0.02"):
            with contextlib.suppress(KeyError):
                A.paper_record(st, name)
    big = A.particle(st, "G0+SJ" + LARGER, 0)
    T_ = len(st.X)
    wild = dict(theta=np.linspace(-2.0, 5.0, 5 * T_).reshape(T_, 5), forecast_mean=np.zeros(st.Y.shape), cpu=np.ones(T_), evals=np.full(T_, 6.0), outside=np.zeros(T_), restarted=np.zeros(T_, bool), closed=np.zeros(0, int))
    with patched(P, run=lambda *a, **kw: wild):
        r = A.paper_record(st, "P-BRPC-F-8192")
    ok("the paper's two readings: as its runner reports theta, and clipped to the box", np.array_equal(r["mean"][0], wild["theta"]) and np.array_equal(r["clipped"][0], np.minimum(np.maximum(wild["theta"], 0.0), 3.0)) and r["clipped"].min() == 0.0)
    asked = []
    with patched(A, particle=lambda st, name, rep: asked.append((name, rep)) or big), patched(P, run=lambda *a, **kw: (_ for _ in ()).throw(KeyError)), contextlib.suppress(KeyError):
        A.paper_record(st, "P-B-BRPC-F-8192+ours")
    ok("ours: G0+SJ at the larger budget, first repetition", asked == [("G0+SJx4", 0)])
    ok("the paper's arms are called as named", [(c[0], c[3], c[4] is not None, c[5] is not None) for c in calls] == [("B-BRPC-F", 8192, False, False), ("C-BRPC-F", 16384, False, False), ("B-BRPC-F", 16384, True, False), (
        "B-BRPC-F", 8192, False, True), ("B-BRPC-F", 8192, False, False)] and [c[6] for c in calls] == [None] * 4 + [0.02] and np.array_equal(calls[3][5][0], big.shown) and np.array_equal(calls[3][5][1], big.s2))


# ------------------------------------------------------------------------------------------------------------ scores and readings, by hand
HAND = S.Design(visits=2, length=5, unseen=4)
ORDER = np.array([0, 1, 2, 0, 1, 2, 3, 4, 3, 4])


def hand(name: str, values: dict, n: int = 8, paper: int = 4, shift: float = 0.0, response: Optional[dict] = None, shares=(0.1, 0.1)) -> X.Cell:
    """A cell whose arms have exactly these errors: values[arm] = a number, a list (one per stream) or {window: number, "": the rest}.  Every coordinate is off by the error, with a sign that
    changes from batch to batch, times 1, 2, 3 .. in the streams (it cancels in paired ratios).  values["shown"]: how far G0+SJ's first run is from E+SJ.  values["closed"]: {arm: the ends of its archived segments, a list per
    run}, else the true borders.  The generating theta is the target + shift.  Arms of the paper: the first `paper` streams."""
    values = dict(values)
    d, order, shown, closed = int(name[1]), np.arange(10) if name == "V5U" else ORDER, values.pop("shown", 0.05), values.pop("closed", {})
    T, rng, streams, rec = 5 * len(order), np.random.default_rng(1), {}, {}
    win = {**S.windows(order, 5), X.LAST: np.arange(T) >= T - 25}
    signs = np.where(np.arange(T) % 2, 1.0, -1.0)[:, None] * np.ones(d)
    base = np.where(rng.random((len(order), d)) < 0.5, -1.0, 1.0)
    for i in range(n):
        seed, scale = 7000 + i, 0.1 * (1 + i)
        theta = np.repeat(1.5 + 30.0 * scale * base, 5, 0)
        streams[seed] = dict(theta=theta, order=order, length=5, generating=None if name[0] == "D" else theta + shift * scale * signs, shares=shares, drawn=1.0, moved=[0.1])
        rec[seed] = {}

        def error(v) -> np.ndarray:
            v = v[i] if isinstance(v, list) else v
            if not isinstance(v, dict):
                return np.full(T, float(v))
            e = np.full(T, float(v[""]))
            for w, x in v.items():
                if w:
                    e[win[w]] = x
            return e

        for arm, v in values.items():
            if arm.startswith("P-") and i >= paper:
                continue
            e = scale * error(v)[:, None] * signs
            r = dict(mean=np.array([theta + e] * (1 if arm.startswith(("P-", "E")) else 2)), response=np.array([(scale * error((response or {}).get(arm, v))) ** 2] * (1 if arm.startswith("P-") else 2)), seconds=[1.0])
            if arm.startswith("P-"):
                r["clipped"] = theta[None] + 0.95 * e
            if arm == "E+SJ":
                r["shown_to"] = r["mean"][0] + shown * scale * signs
            if "+S" in arm or "+own" in arm or "+AVG" in arm:
                r.update(grouping=[dict(groups=6, regimes=5, split=1, merged=0, archived=9, mixed=0)], history=[[dict(rho=0.5, size=5, end=x) for x in ends] for ends in closed.get(arm, [range(5, T, 5)] * len(r["mean"]))])
            if "+S" in arm and not arm.startswith(("P-", "E")):
                r["extra"] = [dict(points=10.0, general=1000.0, searches=9)]
            rec[seed][arm] = r
    return X.Cell(name, streams, rec)


OURS = {"G0": 1.0, "GM": 0.95, "G0+SJ": 0.7, "GM+SJ": 0.65, "G0+SH": 0.7}
PAPER = {**{A.label(m, n): 2.0 for m in A.METHODS for n in A.PARTICLES}, "P-B-BRPC-F-16384": 1.9, EXTRA: 2.0, **{A.label("B-BRPC-F", n, "own"): 1.5 for n in A.PARTICLES}, **{A.label("B-BRPC-F", n, "ours"): 1.4 for n in A.PARTICLES}}
both = lambda v: {**v, **{a + LARGER: x for a, x in v.items()}}
FLAT = {a: 1.0 for a in OURS}
THREE = {"E": 1.0, "E+SJ": 0.7, "G0": 1.1, "GM": 1.0, "G0+SJ": 0.75, "GM+SJ": 0.7}


def cells1(**change) -> dict:
    """Stage 1, G0 the candidate, with every reading met but H; change: {cell: {arm: value}}, or "<cell>_shift", "<cell>_response"."""
    v = dict(V5_55={**both({**OURS, "R2": 0.8, "R2+SJ": 0.5}), "G0+AVG": 0.9, "G0+b": 0.4, **PAPER, **{A.label(m, 1024): 3.0 for m in A.METHODS}}, S5={**both(FLAT), "G0+AVG": 1.0}, V5_00={**both(FLAT), "G0+AVG": 1.0},
             V3_55=THREE, V5U=both(OURS), V5W=both(OURS))
    return {c: hand(c, {**a, **change.get(c, {})}, shift=change.get(f"{c}_shift", 0.0), response=change.get(f"{c}_response")) for c, a in v.items()}


def cells2(**change) -> dict:
    flat = {"E": 1.0, "E+SJ": 1.0, "G0": 1.1, "GM": 1.1, "G0+SJ": 1.1, "GM+SJ": 1.1}
    v = dict({c: {**both(OURS), A.PB: 1.9, A.PB + "+own": 1.5} for c in ("V5_25", "V5_90", *R.BREAK, "V5U", "V5W")}, D5={**both(OURS), **PAPER}, S3=flat, V3_00=flat, V3_90=THREE, D3=THREE)
    return {c: hand(c, {**a, **change.get(c, {})}, response=change.get(f"{c}_response")) for c, a in v.items()}


def t_scores():
    c = hand("V5_55", {"a": {"": 9.0, "W5": 2.0, "W1": 4.0}, "b": 1.0, "P-x-1": 2.0}, n=3, paper=2, shift=1.0)
    k = {w: int(m.sum()) for w, m in c.windows[7000].items()}
    ok(f"windows by hand {k}", (k["W0"], k["W1"], k["W3"], k["W2"], k["W4"], k["W5"], k[X.RESPONSE], k[X.LAST]) == (5, 8, 12, 10, 15, 45, 36, 25))
    ok("the first batch of a segment is not in the response's window", not c.windows[7000][X.RESPONSE][::5].any() and not c.windows[7000][X.RESPONSE][:5].any())
    ok("mean squared errors per stream", np.allclose(c.error("a", "W1"), [0.16, 0.64, 1.44]) and np.allclose(c.error("a", "W5"), np.array([0.01, 0.04, 0.09]) * (8 * 16 + 37 * 4) / 45))
    ok("against the generating theta", np.allclose(c.error("b", "W5", measure="generating"), 0.0) and np.allclose(c.error("a", "W1", measure="generating"), [0.09, 0.36, 0.81]))
    ok("the clipped reading", np.allclose(c.error("P-x-1 clipped", "W5", [7000, 7001]), np.array([0.04, 0.16]) * 0.95 ** 2))
    ok("the response is its own field", np.allclose(hand("V5_55", {"a": 1.0}, n=2, response={"a": 3.0}).error("a", X.RESPONSE, measure="response"), [0.09, 0.36]))
    ok("the prior mean", np.allclose(c.error(X.PRIOR_MEAN, "W5"), [9.0, 36.0, 81.0]))
    r = X.compare(c, "a", "b", "W1")
    ok("a ratio with its streams", abs(r["ratio"] - 4) < 1e-12 and abs(r["hi"] - 4) < 1e-9 and (r["better"], r["worse"], r["n"], r["window"], r["measure"]) == (0, 3, 3, "W1", "theta") and X.compare(c, "a", "b", measure="response")["window"] == X.RESPONSE)
    parts = X.logs(hand("V5_55", {"a": 4.0, "b": 2.0, "c": 1.0}), ["a", "b", "c"], range(7000, 7008), "theta")
    ok("ln of a ratio, step by step", np.allclose([p["log"] for p in parts], math.log(2)) and np.allclose([p["share"] for p in parts], 0.5))
    refused("an unknown measure", "unknown measure", c.error, "a", "W5", None, "x")
    refused("a window that is empty in a stream", "not a number", hand("V5U", {"a": 1.0}).error, "a", "W2")


def failing(r: dict) -> set:
    out = set()
    for k, q in r["readings"].items():
        out |= {f"{k} {p}" for p in ("module", "more", "harmless", "gain") if p in q and not q[p]["holds"]} if "holds" not in q else set() if q["holds"] else {k}
    return out


def parts(r: dict) -> dict:
    """{reading or part of one: its conditions}"""
    return {f"{k} {p}".strip(): v["conditions"] for k, q in r["readings"].items() for p, v in ([("", q)] if "conditions" in q else [(p, q[p]) for p in ("module", "more", "harmless", "gain") if p in q])}


def asked(conditions: list) -> set:
    """Our arms with their budgets that a reading's conditions are about."""
    return {a for q in conditions for a in re.findall(r"(?:G0|GM)\+S[JH](?:x4)?(?= / )", q["what"])}


ALL, NOT_GM = {"GM": True, "G0": True}, {"GM": False, "G0": True}         # N's verdicts of stage 1
ONE, BOTH = {"G0+SJ", "G0+SJx4"}, {"G0+SJ", "G0+SJx4", "GM+SJ", "GM+SJx4"}
COUNT1 = {"G": (3, {"G0+SJ"}), "N": (64, BOTH), "C": (8, BOTH), "Y": (6, ONE), "T": (4, BOTH), "F": (16, BOTH), "H": (5, {"G0+SH", "G0+SHx4"}), "P": (10, ONE), "A module": (6, set()), "A more": (6, ONE),
          "U": (8, BOTH), "UY": (6, ONE), "UF": (16, BOTH), "W": (8, BOTH), "WY": (6, ONE), "WT": (4, BOTH)}
COUNT2 = {"G": (12, {"G0+SJ"}), "N": (32, {"G0+SJ", "GM+SJ"}), "DC": (8, BOTH), "DY": (6, ONE), "DP": (12, ONE), "DA module": (6, set()), "DA more": (6, ONE), "S25": (12, ONE),
          **{f"B {c} {p}": (n, a) for c, m in (("V5R", 8), ("V5I", 8), ("V5T", 16), ("V5M", 16), ("V5Q", 8)) for p, n, a in (("harmless", m, BOTH), ("gain", 4, ONE))}}
FEW_BETTER, WILD = [1.001] * 3 + [0.4] * 5, [0.3] * 7 + [1.3]      # better in five of eight streams, the interval below 1; better in seven, the interval over 1


def at(w: str, values: list, rest: float) -> list:
    """The error `rest`, in window w one value per stream."""
    return [{"": rest, w: v} for v in values]


def t_readings1():
    """Stage 1: everything met but H, then one change at a time, and the readings that have to fail (or, for H, to hold)."""
    r = R.stage1(cells1(), OPEN)
    ok(f"every reading but H holds {failing(r)}", failing(r) == {"H"} and not r["stop"]["ends"])
    ok("every reading has all its conditions, for the arms it is about", {k: (len(v), asked(v)) for k, v in parts(r).items()} == COUNT1)
    ok("no reading of a gain by the correction but Y, F has a limit on the ratio", not [q["what"] for k in ("C", "U", "W", "T", "WT") for q in parts(r)[k] if q["limit"].startswith("<=")])
    cases = [
        # C and the stop rule: the sign, both filters, both budgets
        ("C has no limit on the ratio", dict(V5_55={"GM+SJ": 0.9}), {"F", "H"}, False),
        ("GM at the smaller budget: three quarters of the streams", dict(V5_55={"GM+SJ": FEW_BETTER}), {"C", "H"}, False),
        ("G0 at the larger budget: three quarters of the streams", dict(V5_55={"G0+SJx4": FEW_BETTER}), {"C", "Y", "H"}, False),
        ("GM: an upper end above 1 is enough", dict(V5_55={"GM+SJx4": WILD}), {"C", "T", "F", "H"}, False),
        ("the candidate: an upper end above 1 ends the study", dict(V5_55={"G0+SJx4": WILD}), {"C", "Y", "T", "F", "H"}, True),
        ("the candidate: a ratio above 0.95 ends it although C holds", dict(V5_55={"G0+SJ": 0.96}), {"Y", "F", "H"}, True),
        ("GM's ratio does not end it", dict(V5_55={"GM+SJ": 0.93, "GM+SJx4": 0.93}), {"F", "H"}, False),
        # Y
        ("the response: the ratio", dict(V5_55_response={"G0+SJ": 0.95}), {"Y", "H"}, False),
        ("the response: three quarters of the streams", dict(V5_55_response={"G0+SJ": FEW_BETTER}), {"Y", "H"}, False),
        ("the response: the upper end", dict(V5_55_response={"G0+SJx4": WILD}), {"Y", "H"}, False),
        # F
        ("first visits, late: the ratio", dict(V5_55={"G0+SJ": {"": 0.7, "W3": 0.92}}), {"F", "H"}, False),
        ("first visits, late: the upper end", dict(V5_55={"GM+SJx4": at("W3", WILD, 0.65)}), {"F", "H"}, False),
        ("first visits, early: the ratio", dict(V5_55={"GM+SJ": {"": 0.65, "W1": 1.03}}), {"F", "H"}, False),
        ("first visits, early: the upper end", dict(V5_55={"G0+SJ": at("W1", [0.7] * 7 + [1.3], 0.7)}), {"F", "H"}, False),
        # T: beyond the middle of the two errors the sign turns
        ("the generating theta, G0 only", dict(V5_55_shift=0.9, V5_55=both({"GM": 1.4, "GM+SJ": 1.0})), {"T", "H"}, False),
        ("the generating theta, GM only", dict(V5_55_shift=0.9, V5_55=both({"G0": 1.4, "G0+SJ": 1.0, "G0+SH": 1.0})), {"T", "H"}, False),
        # N, eight kinds of conditions: a miss of GM's goes on, a miss of the candidate's ends the study
        ("nothing shared, theta, GM", dict(V5_00={"GM+SJ": 1.06}), {"N", "H"}, False),
        ("nothing shared, theta, the upper end, GM", dict(V5_00={"GM+SJx4": [0.9] * 7 + [1.2]}), {"N", "H"}, False),
        ("nothing shared, response, GM", dict(V5_00_response={"GM+SJ": 1.06}), {"N", "H"}, False),
        ("nothing shared, W3, the upper end only, GM", dict(V5_00={"GM+SJ": at("W3", [0.8] * 7 + [1.35], 1.0)}), {"N", "H"}, False),
        ("no discrepancy, W1, GM", dict(S5={"GM+SJ": {"": 1.0, "W1": 1.06}}), {"N", "H"}, False),
        ("no discrepancy, response, GM", dict(S5_response={"GM+SJx4": 1.03}), {"N", "H"}, False),
        ("GM misses all of it", dict(S5=both({"GM+SJ": 2.0}), V5_00=both({"GM+SJ": 2.0})), {"N", "H"}, False),
        ("nothing shared, theta, G0", dict(V5_00={"G0+SJ": 1.06}), {"N", "H"}, True),
        ("nothing shared, theta, the upper end, G0", dict(V5_00={"G0+SJ": [0.9] * 7 + [1.2]}), {"N", "H"}, True),
        ("nothing shared, response, G0", dict(V5_00_response={"G0+SJx4": 1.06}), {"N", "H"}, True),
        ("nothing shared, W3, G0", dict(V5_00={"G0+SJx4": {"": 1.0, "W3": 1.11}}), {"N", "H"}, True),
        ("nothing shared, W1, the upper end only, G0", dict(V5_00={"G0+SJ": at("W1", [0.8] * 7 + [1.35], 1.0)}), {"N", "H"}, True),
        ("no discrepancy, W1, the upper end only, G0", dict(S5={"G0+SJx4": at("W1", [0.9] * 7 + [1.2], 1.0)}), {"N", "H"}, True),
        ("no discrepancy, response, G0", dict(S5_response={"G0+SJ": 1.03}), {"N", "H"}, True),
        ("both miss it", dict(S5={"G0+SJ": 1.03, "GM+SJ": 1.03}), {"N", "H"}, True),
        ("SH's harm is no fault of SJ", dict(S5={"G0+SH": 1.06}), {"H"}, False),
        # G, both sides
        ("G0 too far from the exact filter", dict(V3_55={"G0": 1.26, "G0+SJ": 0.86}), {"G"}, True),
        ("G0+SJ too far from the exact filter", dict(V3_55={"shown": 0.2}), {"G"}, True),
        ("the correction's ratio is larger than the exact one", dict(V3_55={"G0": 0.95, "G0+SJ": 0.75}), {"G"}, True),
        ("the correction's ratio is smaller than the exact one", dict(V3_55={"G0+SJ": 0.66}), {"G"}, True),
        # H
        ("SH better by more than five per cent", dict(V5_55={"G0+SH": 0.64, "G0+SHx4": 0.64}), set(), False),
        ("SH better at one budget", dict(V5_55={"G0+SHx4": 0.4}), {"H"}, False),
        ("SH better by less than five per cent", dict(V5_55={"G0+SH": 0.68, "G0+SHx4": 0.68}), {"H"}, False),
        ("SH better, the upper end above 1", dict(V5_55=both({"G0+SH": [0.3] * 7 + [0.95]})), {"H"}, False),
        ("SH better, but not harmless", dict(V5_55={"G0+SH": 0.5, "G0+SHx4": 0.5}, V5_00={"G0+SHx4": 1.2}), {"H"}, False),
        # P and A
        ("one configuration of the paper is nearly as good", dict(V5_55={"P-C-BRPC-F-8192": 0.8}), {"P", "H"}, False),
        ("the constant hazard is one of them", dict(V5_55={EXTRA: 0.8}), {"P", "H"}, False),
        ("BRPC-F without a detector is one of them", dict(V5_55={R.UNDETECTED: 0.8}), {"P", "H"}, False),
        ("one configuration of the paper wins too often to be excluded", dict(V5_55={"P-C-BRPC-F-8192": [0.5, 0.5, 0.5, 8.0] + [1.0] * 4}), {"P", "H"}, False),
        ("worse than the prior mean", dict(V5_55={k: 60.0 * v for k, v in both(OURS).items()} | {k: 150.0 for k in PAPER}), {"P", "A module", "H"}, False),
        ("the correction does not help the paper's code at one size", dict(V5_55={"P-B-BRPC-F-8192+own": 1.8}), {"A module", "H"}, False),
        ("the sizes are compared with themselves", dict(V5_55={"P-B-BRPC-F-8192": 4.0, "P-B-BRPC-F-8192+own": 3.0}), {"H"}, False),
        ("the corrected paper's code is as good as ours", dict(V5_55={"P-B-BRPC-F-16384+ours": 0.75}), {"A more", "H"}, False),
        # U and W
        ("no returns: no gain", dict(V5U={"GM+SJ": 0.95}), {"U", "UF", "H"}, False),
        ("no returns: few streams better", dict(V5U={"G0+SJ": FEW_BETTER}), {"U", "UY", "H"}, False),
        ("ambiguous regimes: few streams better", dict(V5W={"GM+SJ": FEW_BETTER}), {"W", "H"}, False),
        ("ambiguous regimes, response", dict(V5W_response={"G0+SJ": 0.92}), {"WY", "H"}, False),
        ("ambiguous regimes, generating theta", dict(V5W_shift=0.9), {"WT", "H"}, False)]
    for what, change, want, ends in cases:
        r = R.stage1(cells1(**change), OPEN)
        ok(f"{what}: {sorted(failing(r))}, {'ends' if r['stop']['ends'] else 'goes on'}", failing(r) == want and r["stop"]["ends"] == ends)
        if "G" in want:
            continue
        n = r["readings"]["N"]
        own = {f: [q["holds"] for q in n["conditions"] if re.search(rf": {f}\+SJ(x4)? / ", q["what"])] for f in R.FILTERS}
        if n["met"] != {f: all(v) for f, v in own.items()} or [len(v) for v in own.values()] != [32, 32] or ("N" in want) != bool(r["missed"]):
            ok(f"{what}: each filter's verdict on N rests on its own 32 conditions", False)
    ok("in every case each filter's verdict on N rests on its own 32 conditions", True)


def t_words():
    """The size in words by the interval alone, what C's gain may be called, the names beside P*, the split, and GM as candidate."""
    v = lambda lo, x, hi: dict(lo=lo, ratio=x, hi=hi)
    ok("size: at least 15 % where both upper ends are at most 0.85", R.size([v(0.6, 0.7, 0.85), v(0.6, 0.7, 0.8)]) == "by at least 15 %")
    ok("size: less than 15 % where both lower ends are above 0.85", R.size([v(0.86, 0.9, 0.95), v(0.851, 0.9, 0.99)]) == "by less than 15 %")
    ok("size: else the numbers alone, one budget is enough", R.size([v(0.6, 0.7, 0.86), v(0.6, 0.7, 0.8)]) == "to 0.70 [0.60, 0.86] and 0.70 [0.60, 0.80] of what it is without it" and R.size([v(0.85, 0.9, 0.95), v(0.9, 0.93, 0.95)])[:3] == "to ")
    good = R.stage1(cells1(), OPEN)
    said = " ".join(R.outcome1(good))
    ok("the outcome in words", all(w in said for w in ("goes on to stage 2", "C holds: ", "after segment 1, by at least 15 %.", "P holds", "SJ stays", "it is a module", "best P-B-BRPC-F-16384 clipped; without a detector P-BRPC-F-16384 clipped: G0+SJx4 / it 0.37")))
    no_u, no_f = dict(V5U={"GM+SJ": FEW_BETTER}), dict(V5_55={"GM+SJ": {"": 0.65, "W3": 0.92}})
    for change, words in (({}, "C, U and F hold"), (no_f, "C and U hold, F fails"), (no_u, "C and F hold, U fails"), ({**no_u, **no_f}, "C holds, U and F fail: the gain may be recall")):
        r = R.stage1(cells1(**change), OPEN)
        said = R.outcome1(r)
        ok(f"{words} ..", sum(x.startswith(words) for x in said) == 1 and sum(x.startswith(tuple(R.BORROWED.values())) for x in said) == 1)
    said = R.outcome1(R.stage1(cells1(V5_55={"GM+SJ": FEW_BETTER}), OPEN))
    ok("C fails: neither a size nor a name for the gain", any(x.startswith("C fails") for x in said) and not any(x.startswith(tuple(R.BORROWED.values())) for x in said))
    tail, own = ". No statement that the correction lowers the error of theta.", lambda x4, x: f"The candidate's own numbers: G0+SJx4 / G0x4 {x4} streams; G0+SJ / G0 {x} streams"
    eight, big, small = "0.700 [0.700, 0.700], better in 8 of 8", "16,384/2,048", "4,096/512"
    few = R.pair(cells1(V5_55={"G0+SJ": FEW_BETTER})["V5_55"], "G0+SJ", "G0")
    few = f"{few['ratio']:.3f} [{few['lo']:.3f}, {few['hi']:.3f}], better in 5 of 8"
    for change, who, numbers in ((dict(V5_55={"GM+SJ": FEW_BETTER}), f"GM+SJ at {small}", own(eight, eight)), (dict(V5_55=both({"GM+SJ": FEW_BETTER})), f"GM+SJ at {big} and {small}", own(eight, eight)),
                                 (dict(V5_55={"G0+SJ": FEW_BETTER}), f"G0+SJ at {small}", own(eight, few)), (dict(V5_55={"G0+SJ": FEW_BETTER, "GM+SJx4": FEW_BETTER}), f"GM+SJ at {big} and by G0+SJ at {small}", own(eight, few))):
        said = [x for x in R.outcome1(R.stage1(cells1(**change), OPEN)) if x.startswith("C ")]
        ok(f"C fails: who missed it, at which budget, the candidate's numbers at both, nothing else ({who})", said == [f"C fails, missed by {who}. {numbers}{tail}"])
    said = R.outcome1(R.stage1(cells1(V5_55={"GM+SJ": FEW_BETTER}, V5_00={"GM+SJ": 1.3}), OPEN))
    ok("and GM+SJ keeps its mark there", any(x.startswith(f"C fails, missed by GM+SJ (missed N at d = 5) at {small}. ") for x in said))
    said = " ".join(R.outcome1(R.stage1(cells1(V5_55=both({"GM+SJ": 0.9})), OPEN)))
    ok("the filters may differ in size, both are named", "GM+SJ: by less than 15 %; G0+SJ: by at least 15 %" in said)
    bad = {f: dict(V5_00={f"{f}+SJ": 1.3}) for f in R.FILTERS}
    n = lambda change, d=OPEN: R.outcome1(R.stage1(cells1(**change), d))
    said = n(bad["GM"])
    ok("GM misses N: stage 2 follows, no harm is said of G0+SJ only", said[0] == "The study goes on to stage 2." and said[1].startswith("N holds for G0+SJ, the candidate: no harm ") and "GM+SJ did not meet N (harm in 4 ratios, the whole interval above 1)" in said[1]
       and "that sentence may be written for G0+SJ only" in said[1])
    ok("and GM+SJ's size stands beside it, marked, also where both sizes agree", any("GM+SJ (missed N at d = 5): by at least 15 %; G0+SJ: by at least 15 %" in x for x in said[2:]) and not re.search(r"GM\+SJ(?! \(missed)", " ".join(said[2:])))
    said = n(bad["G0"])
    ok("the candidate misses N: the end, no sentence says no harm", said[0].startswith("The study ENDS after stage 1: the candidate G0+SJ misses N where nothing is shared: harm in 4 ratios") and said[1].startswith("N is missed by G0+SJ, the candidate")
       and "GM+SJ meets N, which decides nothing" in said[1] and "no harm" not in " ".join(said))
    said = n(dict(V5_00={"GM+SJ": 1.3, "G0+SJ": 1.3}))
    ok("both miss N", "ENDS" in said[0] and "GM+SJ did not meet N either: harm in 4 ratios" in said[1] and "no harm" not in " ".join(said))
    ok("both meet N: said of both, no mark", "N holds for both filters: no harm" in n({})[1] and "missed" not in " ".join(n({})))
    m = R.missing({"5": {"GM": False, "G0": True}, "3": {"GM": False, "G0": False}})
    text = "GM+SJx4 / GMx4, GM+SJ; GM+SJ's, GM+SH, E+SJ, G0+SJ / G0, P-B-BRPC-F-8192+own"
    ok("the mark: at either budget, only the filter's own correction, once", m == {"GM": "missed N at d = 5 and 3", "G0": "missed N at d = 3"} and R.marked(R.marked(text, m), m) == text.replace("GM+SJx4", "GM+SJx4 (missed N at d = 5 and 3)").replace(
        "GM+SJ;", "GM+SJ (missed N at d = 5 and 3);").replace("GM+SJ's", "GM+SJ (missed N at d = 5 and 3)'s").replace("G0+SJ", "G0+SJ (missed N at d = 3)"))
    said = R.outcome1(R.stage1(cells1(V3_55={"G0": 1.5}), OPEN))
    ok("behind a failed gate nothing else is said", said == ["The study ENDS after stage 1. G fails: nothing else is read or printed, the filter is repaired first."])
    p = good["readings"]["P"]["beside"]
    ok("beside P*: GM+SJ, and BRPC-F without a detector on W5, W1 and W2", {("GM+SJx4", "P-B-BRPC-F-16384 clipped", "W5"), *(("G0+SJx4", "P-BRPC-F-16384 clipped", w) for w in ("W5", "W1", "W2"))} <= {(q["a"], q["b"], q["window"]) for q in p})
    ln = lambda *v: [math.log(x) for x in v]
    a = good["readings"]["A"]["splits"]
    of = lambda q: {k: [x["log"] for x in v] for k, v in q["parts"].items()}
    ok("the split of the advantage by hand: G0+SJ into filter and correction, GM+SJ into filter, memory and correction, at both budgets", [(q["points"], q["end"], q["measure"]) for q in a] == [
        (n, e + x, m) for n, x in (("16,384/2,048", "x4"), ("4,096/512", "")) for e in ("G0+SJ", "GM+SJ") for m in ("theta", "response")] and a[0]["start"] == "P-B-BRPC-F-16384"
        and abs(a[0]["whole"] - math.log(1.9 / 0.7)) < 1e-9 and abs(a[2]["whole"] - math.log(1.9 / 0.65)) < 1e-9
        and same_parts(of(a[0]), dict(filter=ln(1.9 / 1.0, 1.5 / 0.7), correction=ln(1.0 / 0.7, 1.9 / 1.5)))
        and same_parts(of(a[2]), dict(filter=ln(1.9 / 1.0, 1.5 / 0.7), memory=ln(1.0 / 0.95, 0.7 / 0.65), correction=ln(0.95 / 0.65, 1.9 / 1.5))))
    g, swap = dict(OPEN, CANDIDATE="GM"), {"G0+SH": "GM+SH", "G0+SHx4": "GM+SHx4", "G0+AVG": "GM+AVG", "G0+b": "GM+b"}
    c = cells1()
    for x in c.values():
        x.rec = {s: {swap.get(k, k): q for k, q in arms.items()} for s, arms in x.rec.items()}
    r = R.stage1(c, g)
    ok(f"with GM as candidate the claims are GM+SJ's {failing(r)}", failing(r) == {"H"} and all(asked(parts(r)[k]) == {"GM+SJ", "GM+SJx4"} for k in ("Y", "P", "A more")) and [q["end"] for q in r["readings"]["A"]["splits"]] == ["GM+SJx4"] * 2 + ["GM+SJ"] * 2)
    c["V5_55"].rec = {s: {**arms, "GM+SJ": {**arms["GM+SJ"], "mean": arms["GM"]["mean"]}} for s, arms in c["V5_55"].rec.items()}
    ok("and the stop rule asks GM", R.stage1(c, g)["stop"]["ends"] and "GM+SJ / GM" in R.stage1(c, g)["stop"]["why"][0])
    for f, ends in (("GM", True), ("G0", False)):
        c = cells1(**bad[f])
        for x in c.values():
            x.rec = {s: {swap.get(k, k): q for k, q in arms.items()} for s, arms in x.rec.items()}
        r = R.stage1(c, g)
        ok(f"with GM as candidate a miss of {f}'s {'ends the study' if ends else 'does not end it'}", r["stop"]["ends"] == ends and [v for v in r["stop"]["why"]] == ["the candidate GM+SJ misses N where nothing is shared: harm in 4 ratios, the whole interval above 1"] * ends)


def same_parts(a: dict, b: dict) -> bool:
    return list(a) == list(b) and all(np.allclose(a[k], b[k]) for k in b)


def t_readings2():
    main, zero = cells1()["V5_55"], cells1()["V5_00"]
    go = lambda met=ALL, **k: R.stage2(cells2(**k), main, zero, OPEN, met)
    r = go()
    ok(f"stage 2: every reading holds {failing(r)}", not failing(r))
    ok("every reading has all its conditions, for the arms it is about", {k: (len(v), asked(v)) for k, v in parts(r).items()} == COUNT2)
    for what, change, want in (
            ("drift: harm in the last five segments only", dict(V5T={"GM+SJ": {"": 0.5, X.LAST: 1.05}}), {"B V5T harmless"}),
            ("two groups: harm on W1 only", dict(V5M={"G0+SJ": {"": 0.7, "W1": 1.1}}), {"B V5M harmless"}),
            ("products: W1 has no limit there", dict(V5I={"G0+SJ": {"": 0.7, "W1": 1.1}}), set()),
            ("rough: no gain, no harm", dict(V5R={"G0+SJ": 1.0}), {"B V5R gain"}),
            ("rough: GM's gain is not asked", dict(V5R=both({"GM+SJ": 0.95})), set()),
            ("noise unknown: harm by the upper end", dict(V5Q={"GM+SJ": [0.6] * 7 + [1.3]}), {"B V5Q harmless"}),
            ("a quarter shared: W3", dict(V5_25={"G0+SJ": {"": 0.8, "W3": 1.15}}), {"S25"}),
            ("a quarter shared: the larger budget", dict(V5_25={"G0+SJx4": 1.06}), {"S25"}),
            ("a quarter shared: GM's harm is no veto", dict(V5_25=both({"GM+SJ": 1.5})), set()),
            ("a quarter shared: W1, the upper end", dict(V5_25={"G0+SJ": at("W1", [0.7] * 7 + [1.5], 0.7)}), {"S25"}),
            ("family D: worse than the prior mean on W2", dict(D5={"G0+SJ": {"": 0.7, "W2": 31.0}}), {"DC", "DY", "DP", "DA more"}),
            ("family D: BRPC-F without a detector is nearly as good", dict(D5={R.UNDETECTED: 0.8}), {"DP"}),
            ("a gate at d = 3", dict(D3={"G0": 1.3, "G0+SJ": 0.9}), {"G"}), ("harm at d = 3", dict(V3_00={"GM+SJ": 1.2}), {"N"}), ("harm at d = 3, G0", dict(S3={"G0+SJ": 1.2}), {"N"})):
        q = failing(go(**change))
        ok(f"{what}: {sorted(q)}", q == want)
    t = r["shares"]
    ok("the table of shares, with the realised one", [x["cell"] for x in t[::4]] == list(R.SHARES) and t[0]["realised"] == 0.5 and [x["measure"] for x in t[:2]] == ["theta", "response"])
    b = r["beside"]
    ok("the paper's code beside the other cells", {x["cell"] for x in b["described"]} == {"V5_25", "V5_90", *R.BREAK, "V5U", "V5W"} and all(x["n"] == 4 for x in b["described"]))
    ok("groups against regimes for our arm and the paper's", {g["arm"] for g in b["groups"]} == {"G0+SJ", "G0+SJx4", A.PB + "+own"} and b["groups"][0]["split"] == 1.0)
    said = R.outcome2(r)
    ok("the outcome names the cells and BRPC-F without a detector", "that miss their no-harm limits: none" in " ".join(said) and "without a detector P-BRPC-F-16384 clipped" in said[2] and R.outcome2(go(V5T={"GM+SJ": 1.2}))[4] == "Break cells that miss their no-harm limits: V5T (GM+SJ: harm in 2 ratios, the whole interval above 1).")
    for met, change, words, missed in (
            (ALL, {}, "GM+SJ meets it, G0+SJ meets it. With stage 1's verdicts, no harm where nothing is shared may be written for GM+SJ (d = 5 and 3) and G0+SJ (d = 5 and 3).", {}),
            (NOT_GM, {}, "GM+SJ meets it, G0+SJ meets it. With stage 1's verdicts, no harm where nothing is shared may be written for G0+SJ (d = 5 and 3).", {"GM": "missed N at d = 5"}),
            (NOT_GM, dict(V3_00={"GM+SJ": 1.3}), "GM+SJ misses it (harm in 4 ratios, the whole interval above 1), G0+SJ meets it. With stage 1's verdicts, no harm where nothing is shared may be written for G0+SJ (d = 5 and 3).", {"GM": "missed N at d = 5 and 3"}),
            (ALL, dict(V3_00={"G0+SJ": 1.2}), "GM+SJ meets it, G0+SJ misses it (harm in 2 ratios, the whole interval above 1). With stage 1's verdicts, no harm where nothing is shared may be written for GM+SJ (d = 5 and 3) and G0+SJ (d = 5 only).", {"G0": "missed N at d = 3"}),
            (NOT_GM, dict(D3={"G0": 1.3, "G0+SJ": 0.9}), ". With stage 1's verdicts, no harm where nothing is shared may be written for G0+SJ (d = 5 only).", {"GM": "missed N at d = 5"})):
        x = go(met, **change)
        ok(f"N at d = 3 beside stage 1's: {words[:32]} {missed}", R.outcome2(x)[1] == ("N at d = 3, which ends nothing: " if words[0] == "G" else "N at d = 3 is not read") + words and x["missed"] == missed and "stop" not in x)


def t_report():
    for stage, cells, r, said in ((1, cells1(), R.stage1(cells1(), OPEN), R.outcome1), (2, cells2(), R.stage2(cells2(), cells1()["V5_55"], cells1()["V5_00"], OPEN, ALL), R.outcome2)):
        for c in cells.values():
            for arms in c.rec.values():
                for v in arms.values():
                    v.setdefault("calls", 7.0)
        text = T.write(r, cells, said(r), ["note"], stage)
        want = ["## Outcome", "holds |", "## Raw errors", "### ", "Whose advantage", "The archive against the regimes", "own shares"] + (["H. SH instead of SJ?: FAILS", "## U and F without the running regime's own rows"] if stage == 1 else ["B V5T. No harm: GM+SJ holds, G0+SJ holds", "S. A quarter shared: no harm: G0+SJ holds", "## V5T: how far b really turns", "Over 8 streams", "Gain against the shared part"])
        ok(f"stage {stage}: report with every part ({len(text.splitlines())} lines)", all(w in text for w in want))
        count = sum(len(q["conditions"]) for v in r["readings"].values() for q in ([v] if "conditions" in v else [v[k] for k in ("module", "more", "harmless", "gain") if k in v]))
        ok(f"stage {stage}: every one of the {count} conditions has its line", sum(l.rstrip().endswith(("| yes |", "| NO |")) for l in text.splitlines()) == count)
        ok(f"stage {stage}: tables are whole", all(l.count("|") == text.splitlines()[i - 1].count("|") for i, l in enumerate(text.splitlines()) if l.startswith("|---")))
        json.dumps(V.plain(r), allow_nan=False)
        ok(f"stage {stage}: both changes of the rules stand there with their numbers", "## Changed after the development results were known and before any run of the study" in text and all(
            w in text for w in ("- C, and with it", "a ratio <= 0.85", "in 0.65, the new one in 0.83", "- STOP: until then", "resampled from 16 development streams of V5_00, G0 met N in 0.98, GM in 0.46 and both in 0.45",
                      "worse in both (W5 0.227 and 0.224 against 0.116 and 0.187, ratio 1.45); over the other streams GM+SJ / GM is 1.01 [0.98, 1.04].")))
        ok(f"stage {stage}: the corrections after the start and the factory's finding stand there", "## Corrected after the start of stage 1 and before any result was read" in text and all(f"- {s}" in text.splitlines() for s in T.CORRECTED) and len(T.CORRECTED) == 8
           and "On the factory's rows the correction is NEGATIVE (pilot, 12 development streams of v5.25" in text and "1.01 (R20) and 1.00 (R4) of that from own rows only" in text)
        ok(f"stage {stage}: both met N, nothing is marked", "missed N" not in text and f"No harm where nothing is shared, d = {5 if stage == 1 else 3}: GM+SJ holds, G0+SJ holds" in text)
        bad = cells1(V5_00={"GM+SJ": 1.3}) if stage == 1 else cells
        for c in bad.values():
            for arms in c.rec.values():
                for v in arms.values():
                    v.setdefault("calls", 7.0)
        r = R.stage1(bad, OPEN) if stage == 1 else R.stage2(bad, cells1()["V5_55"], cells1()["V5_00"], OPEN, NOT_GM)
        lines = T.write(r, bad, said(r), ["note"], stage).splitlines()
        lines = [l for i, l in enumerate(lines) if not re.match(r"- (N holds for|N at d = 3|STOP: )", l)]          # the sentences that say it
        named, bare = [l for l in lines if "GM+SJ" in l], [l for l in lines if re.search(r"GM\+SJ(x4)?(?! \(missed N at d = 5\))(?!x4)", l)]
        ok(f"stage {stage}: GM missed N, and all {len(named)} lines with a GM+SJ say so {bare[:1]}", len(named) > 60 and not bare and not any("G0+SJ (missed" in l for l in lines))
        ab = [l for l in lines if l.startswith("|") and "| GM+SJ" in l and any(f"| {k} |" in l for k in ("filter", "memory", "correction"))]
        ok(f"stage {stage}: among them the split through GM+SJ, filter, memory and correction", len(ab) == 12)


def dressed(cells: dict) -> dict:
    for c in cells.values():
        for arms in c.rec.values():
            for v in arms.values():
                v.setdefault("calls", 7.0)
    return cells


def t_corrected():
    """The corrections made after the start of stage 1, one by one."""
    main, zero = cells1()["V5_55"], cells1()["V5_00"]
    two = lambda met=ALL, **k: R.stage2(cells2(**k), main, zero, OPEN, met)
    # 1. a failed gate at d = 3
    full = two()
    for cell in ("S3", "V3_00", "V3_90", "D3"):
        change = {cell: {"G0": 1.5}, **({} if cell == "S3" else {"S3": {"GM+SJ": 1.4}})}
        r = two(**change)
        said, text = R.outcome2(r), T.write(r, dressed(cells2(**change)), R.outcome2(r), ["note"], 2)
        a, b = text.index("## G. Gate"), text.index("## D. Family D: C's rule")
        rest = text[:a] + text[b:]
        ok(f"G fails in {cell}: of d = 3 nothing but G is read or printed, d = 5 stays", failing(r) == {"G"} and "N" not in r["readings"] and r["missed"] == {} and set(r["met"]) == {"5"} and said[0].startswith("G fails at d = 3: nothing else")
           and said[1].startswith("N at d = 3 is not read. ") and "d = 5 and 3" not in " ".join(said) and said[2:] == R.outcome2(full)[2:] and not re.search(r"\b(S3|V3_\d+|D3)\b", rest) and "## N." not in text and "### V5T, 8 streams" in text)
    text = T.write(full, dressed(cells2()), R.outcome2(full), ["note"], 2)
    ok("G holds: the cells of d = 3 are there", all(f"### {c}, 8 streams" in text for c in ("S3", "V3_00", "V3_90", "D3")) and "## N." in text)
    # 2. PB by the raw reading
    c = cells1(V5_55={"P-B-BRPC-F-8192": 1.8})
    for arms in c["V5_55"].rec.values():
        if "P-B-BRPC-F-16384" in arms:
            v, th = arms["P-B-BRPC-F-16384"], c["V5_55"].target[next(s for s, a in c["V5_55"].rec.items() if a is arms)]
            v["clipped"] = th + 0.8 * (v["mean"] - th)
    r = R.stage1(c, OPEN)
    ok("the split starts from the size with the lower raw error, P* may be the other's clipped reading", r["readings"]["P"]["best"] == "P-B-BRPC-F-16384 clipped" and {q["start"] for q in r["readings"]["A"]["splits"]} == {"P-B-BRPC-F-8192"}
       and all(p[1]["b"] == "P-B-BRPC-F-8192+own" for q in r["readings"]["A"]["splits"] for k, p in q["parts"].items() if k == "correction") and r["readings"]["A"]["splits"][0]["parts"]["filter"][0]["a"] == "P-B-BRPC-F-8192")
    # 3. P's sentence
    c = hand("V5_55", {**both(OURS), **PAPER, **{A.label(m, 1024): 3.0 for m in A.METHODS}, "P-C-BRPC-F-8192": [0.69] * 6 + [6.0] * 10}, n=16, paper=16)
    q = R.against_paper({"V5_55": c}, "V5_55", OPEN, [(R.PRIOR_MEAN, "W5")])
    r = R.pair(c, "G0+SJ", "P-C-BRPC-F-8192", seeds=c.seeds)
    n = 2 * len(A.contest(OPEN))
    ok(f"P holds although another configuration wins in {r['worse']} of 16 streams, and its sentence claims no more than was asked", q["holds"] and r["worse"] == 6 and r["hi"] < 1 and len(q["ranking"]) == n
       and R.beaten(q).startswith(f"holds: clearly better than the best configuration and reading of the paper's code; against each of the other {n - 1} only the interval was asked to lie below 1, and it does; best P-B-BRPC-F-16384 clipped; ")
       and "every" not in R.beaten(q))
    q = R.against_paper({"V5_55": hand("V5_55", {**both(OURS), **PAPER, **{A.label(m, 1024): 3.0 for m in A.METHODS}, EXTRA: 0.8})}, "V5_55", OPEN, [(R.PRIOR_MEAN, "W5")])
    ok("P fails: no such statement, and how many conditions were missed", R.beaten(q).startswith("fails, 2 of 10 conditions missed: no statement that it is clearly better than the paper's code; best P-B-BRPC-F-16384-h0.02 clipped; "))
    for said in (R.outcome1(R.stage1(cells1(), OPEN)), R.outcome2(full)):
        ok("no outcome says better than every configuration", not any("every configuration" in x for x in said) and sum("clearly better than the best configuration" in x for x in said) == 1)
    # 4. the running regime's own rows
    closed = {"G0+SJ": [[5, 10, 13, 15, 20], [5, 11, 20, 26, 29]]}
    c = hand("V5U", {**both(OURS), "closed": closed})
    own = np.zeros((2, 50), bool)
    own[0, 14], own[1, 12:15], own[1, 27:30] = True, True, True             # ends 13; 11; 26 (29 acts from batch 30 on, the next visit)
    ok("own rows by hand: an end on a true border brings none, an end within a visit from the batch after it to the visit's end", all(np.array_equal(X.own_rows(c, "G0+SJ", s), own) for s in c.seeds) and not X.own_rows(c, "GM+SJ", 7000).any())
    v = {arm: c.rec[7003][arm]["mean"] - c.target[7003] for arm in ("G0", "G0+SJ")}
    c = hand("V5U", {**both(OURS), "closed": closed})
    for s in c.seeds:                                      # a gain at the batches with own rows only
        a, b = c.rec[s]["G0+SJ"], c.rec[s]["G0"]
        b["mean"], b["response"] = np.where(own[..., None], 2.0 * b["mean"] - c.target[s], b["mean"]), np.where(own, 4.0, 1.0) * b["response"]
        a["mean"] = np.where(own[..., None], c.target[s] + 0.1 * (b["mean"] - c.target[s]), b["mean"])
        a["response"] = np.where(own, 0.01, 1.0) * b["response"]
    q, whole = X.foreign(c, "G0+SJ", "G0", "W5"), X.compare(c, "G0+SJ", "G0", "W5")
    ok(f"without them the ratio is that of the other batches, both arms on the same ones, kept {q['kept']:.3f}", abs(q["ratio"] - 1) < 1e-12 and whole["ratio"] < 0.97 and abs(q["kept"] - (1 - 7 / 90)) < 1e-12 and q["n"] == 8)
    q = X.foreign(c, "G0+SJ", "G0", X.RESPONSE, "response")
    ok("the response too, on its own window", abs(q["ratio"] - 1) < 1e-12 and abs(q["kept"] - (1 - 7 / 72)) < 1e-12)
    ok("a stream without other batches drops out", X.foreign(hand("V5U", {**OURS, "closed": {"G0+SJ": [[x for x in range(1, 50) if x % 5 == 1]] * 2}}), "G0+SJ", "G0", "W1")["kept"] == 1.0)
    d = hand("V5U", {**OURS, "closed": {"G0+SJ": [[x for x in range(1, 50) if x % 5]] * 2}})
    for s in d.seeds:                                      # a closing within every visit, a window behind it
        d.windows[s]["late"] = np.arange(50) % 5 > 1
    q = X.foreign(d, "G0+SJ", "G0", "late")
    r = R.stage1(cells1(), OPEN)
    r["without_own"] = [dict(x, **{k: q[k] for k in ("ratio", "lo", "hi", "n", "kept")}) if x["cell"] == "V5U" and x["a"] == "G0+SJ" else x for x in r["without_own"]]
    ok("no batch without own rows is left: no ratio, no name by U, and the report is still written", (q["n"], q["kept"]) == (0, 0.0) and math.isnan(q["ratio"]) and R.borrowed(r).startswith(R.BORROWED[False, True])
       and json.dumps(V.plain(r), allow_nan=False) and "nan [nan, nan]" in T.write(r, dressed(cells1()), R.outcome1(r), ["note"], 1))
    cells = cells1()
    r = R.stage1(cells, OPEN)
    ok("every ratio of U and F stands there again, at both budgets, for both filters", len(r["without_own"]) == 24 and {(q["cell"], q["window"], q["measure"]) for q in r["without_own"]} == {
        ("V5_55", "W1", "theta"), ("V5_55", "W3", "theta"), *(("V5U", w, "theta") for w in ("W5", "W1", "W3")), ("V5U", X.RESPONSE, "response")} and all(abs(q["ratio"] - q["all"]["ratio"]) < 1e-12 and q["kept"] == 1.0 for q in r["without_own"]))
    names = [x for x in R.outcome1(r) if x.startswith("C, U and F hold")]
    ok("the sentence that names the shared error has these ratios beside it", len(names) == 1 and "it may be called the shared error's. A segment closed too early" in names[0] and "(W5) 0.68 to 0.70, largest upper end 0.70, 0.0 % of the batches left out" in names[0])
    cells["V5U"] = c
    r = R.stage1(cells, OPEN)
    names = [x for x in R.outcome1(r) if x.startswith(tuple(R.BORROWED.values()))]
    ok("U met by batches with own rows only: its verdict stays, but it does not carry the name", r["readings"]["U"]["holds"] and len(names) == 1 and names[0].startswith("C and F hold, U fails") and "U holds over all batches, but not without" in names[0]
       and any(x.startswith("U (never returning): the gain is there") for x in R.outcome1(r)))
    cells = cells1(V5_55={"closed": {"GM+SJ": [[5, 10, 11, 15]] * 2}})
    for s in cells["V5_55"].seeds:                         # in W3 (batches 7-9, 12-14, 32-34, 37-39) GM+SJ is better at 12-14 only, where its archive has rows of their own
        a, b = (cells["V5_55"].rec[s][k] for k in ("GM+SJ", "GM"))
        a["mean"][:, 12:15] = cells["V5_55"].target[s][12:15]
        for k in (7, 32, 37):
            a["mean"][:, k:k + 3] = b["mean"][:, k:k + 3]
    r = R.stage1(cells, OPEN)
    ok("F in the same way, one filter at one budget is enough", r["readings"]["F"]["holds"] and any(x.startswith("C and U hold, F fails") and "F holds over all batches, but not without" in x for x in R.outcome1(r)))
    # 5. no harm not shown, and harm
    v = lambda lo, x, hi, w="W5": dict(cell="V5_00", measure="theta", window=w, a="G0+SJ", b="G0", lo=lo, ratio=x, hi=hi)
    say = lambda *rs: R.state(R.spared([("G0", r, (1.05, 1.10), "") for r in rs]), "G0")
    ok("a missed limit whose interval holds 1 is no harm not shown", say(v(0.9, 0.99, 1.11)) == "no harm not shown" and say(v(1.0, 1.06, 1.2)) == "no harm not shown")
    ok("the whole interval above 1 and a missed limit: harm", say(v(1.01, 1.06, 1.09)) == "harm in 1 ratio, the whole interval above 1" and say(v(1.01, 1.06, 1.09), v(0.9, 1.0, 1.2), v(1.2, 1.3, 1.4)) == "harm in 2 ratios, the whole interval above 1")
    ok("above 1 within the limits is no harm, also beside another miss", say(v(1.01, 1.02, 1.04)) == "no harm" and say(v(1.01, 1.02, 1.04), v(0.9, 1.0, 1.2)) == "no harm not shown")
    wide = [0.9] * 7 + [1.2]
    said = " ".join(R.outcome1(R.stage1(cells1(V5_00={"G0+SJ": wide}), OPEN)))
    ok("N, the candidate", "ENDS after stage 1: the candidate G0+SJ misses N where nothing is shared: no harm not shown." in said and "N is missed by G0+SJ, the candidate, where the correction has nothing to learn: no harm not shown; it is not adopted" in said and "harm in" not in said)
    said = " ".join(R.outcome1(R.stage1(cells1(V5_00={"GM+SJ": wide}), OPEN)))
    ok("N, the other filter", "GM+SJ did not meet N (no harm not shown): the study goes by the candidate" in said and "harm in" not in said)
    low, high = [0.6] * 7 + [1.3], 1.3
    said = R.outcome2(two(V5Q={"GM+SJ": low}, V5R={"GM+SJ": low, "G0+SJ": high}, V5I={"G0+SJ": high}, V5_25={"G0+SJ": high}))
    ok("every break cell and the quarter shared in the same words", said[4] == "Break cells that miss their no-harm limits: V5R (GM+SJ: no harm not shown, G0+SJ: harm in 1 ratio, the whole interval above 1); V5I (G0+SJ: harm in 1 ratio, the whole interval above 1); "
       "V5Q (GM+SJ: no harm not shown)." and said[3] == "A quarter shared, G0+SJ: harm in 3 ratios, the whole interval above 1.")
    r = two(V5Q={"GM+SJ": low}, V5I={"G0+SJ": high})
    text = T.write(r, dressed(cells2()), R.outcome2(r), ["note"], 2)
    ok("and in the report's sections, with the ratios that show harm", "## B V5Q. No harm: GM+SJ FAILS (no harm not shown), G0+SJ holds" in text and "## B V5I. No harm: GM+SJ holds, G0+SJ FAILS (harm in 1 ratio, the whole interval above 1)" in text
       and text.count("Harm, a missed limit with the whole interval above 1: V5I at 4,096/512, theta, W5: G0+SJ / G0 1.300 [1.300, 1.300].") == 1 and text.count("Harm, a missed") == 1)
    # 6. the drift as it was drawn
    u = X.drift(9730, 15)
    x = np.random.default_rng(3).random((200000, 8))
    b, t = Z.smooth(x) @ u.T, X.turned(9730, 15)
    norm = np.sqrt((b ** 2).mean(0))
    angle = math.degrees(math.acos((b[:, 0] * b[:, -1]).mean() / norm[0] / norm[-1]))
    ok(f"V5T's turn and size are those of the curves ({t['angle']:.1f}, {angle:.1f})", abs(t["angle"] - angle) < 0.6 and np.allclose([t["last"], t["least"], t["most"]], [norm[-1] / norm[0], norm.min() / norm[0], norm.max() / norm[0]], atol=0.01))
    many = [X.turned(s, 15) for s in range(9700, 9800)]
    ok("90 degrees and a constant size hold in the mean only", abs(np.mean([q["angle"] for q in many]) - 90) < 3 and max(q["angle"] for q in many) > 105 and min(q["angle"] for q in many) < 75 and max(q["last"] for q in many) > 1.3)
    text = T.write(full, dressed(cells2()), R.outcome2(full), ["note"], 2)
    q = [X.turned(s, 10) for s in range(7000, 7008)]
    ok("the report has them for the cell's own streams", f"b {np.median([v['angle'] for v in q]):.0f} [{min(v['angle'] for v in q):.0f}, {max(v['angle'] for v in q):.0f}] degrees" in text and len(full["turned"]) == 8)
    # 7. a quarter shared
    q = two(V5_25=both({"GM+SJ": 1.5}))["readings"]["S25"]
    ok("a quarter shared: the candidate decides, the other filter stands beside it", q["holds"] and q["met"] == {"G0": True} and [(x["a"], x["window"]) for x in q["beside"]] == [(a, w) for a in ("GM+SJx4", "GM+SJ") for w in ("W5", "W1", "W3")])


def t_own_rows():
    """On a stream whose filter closes a segment too early (development seed): no batch that was served by an archive with rows of the running regime passes for one that was not."""
    st = Z.make("V5U", OWN_SEED)
    at, true = {x.tobytes(): t for t, x in enumerate(st.X)}, {}

    class Watched(H.Archive):
        def b(self, X):
            t = at.get(X.tobytes())
            if t is not None:                             # the first call for a batch's rows is its own forecast
                true.setdefault(t, any(end > t - t % st.length for _, end, _ in self.closed))
            return super().b(X)

    run = F.run(st, A.settings("G0", ""), 0, archive=Watched(st.fam, A.NOISE, "SJ"))
    c = SimpleNamespace(target={0: st.theta}, info={0: dict(length=st.length)}, rec={0: {"a": dict(history=[run.archive.history])}})
    mask, true = X.own_rows(c, "a", 0)[0], np.array([true.get(t, False) for t in range(len(st.X))])
    ok("the records have the end of every archived segment", [q["end"] for q in run.archive.history] == [end for _, end, _ in run.archive.closed])
    ok(f"{int(true.sum())} batches had rows of their own regime in the archive, {int(mask.sum())} are taken out, none is missed", true.sum() > 0 and not (true & ~mask).any() and mask.sum() <= true.sum() + 3 * len(st.order))


# ------------------------------------------------------------------------------------------------------------ specification, runner, launcher
def t_spec():
    try:
        precheck.check()
        why = ""
    except SystemExit as e:
        why = str(e)
    ok(f"the constants are those of the specification's sentences {why}", not why)
    text = (V.ROOT / V.SPEC).read_text(encoding="utf-8")
    ok(f"the specification has {len(text.splitlines())} lines, no open place", len(text.splitlines()) <= 150 and "@@" not in text)
    for what, where, k, v in (("the limit of the gain", R.LIMITS, "clearly", 0.9), ("the stop rule", R.LIMITS, "stop", 0.99), ("the no-harm limit of V5_25", R.LIMITS, "little", (1.1, 1.3)), ("the streams of D5", A.STAGES[2], "D5", 32)):
        old = where[k]
        where[k] = v
        try:
            refused(f"{what} is another than written", "the constants are not those", precheck.check)
        finally:
            where[k] = old
    with patched(H, SHORTEST=5):
        refused("a segment of another length", "the constants are not those", precheck.check)


def headings(text: str) -> list:
    return [l for l in text.splitlines() if l.startswith("## ")]


def handed_over(one: Path, two: Path, m: dict, n: dict) -> None:
    """Both stages' report jobs on hand-made cells: what stage 2 knows of N at d = 5 is what stage 1's report.json says, filter by filter.  m, n: the manifests of the folders."""
    for met in (dict(GM=False, G0=True), dict(GM=True, G0=False), dict(GM=False, G0=False), dict(GM=True, G0=True)):
        first = cells1(V5_00={f"{f}+SJ": 1.3 for f, v in met.items() if not v})
        cells = {1: first, 2: {**cells2(), A.MAIN: first[A.MAIN], "V5_00": first["V5_00"]}}
        for c in (*cells[1].values(), *cells[2].values()):
            for arms in c.rec.values():
                for v in arms.values():
                    v.setdefault("calls", 7.0)
        for stage, out, launch in ((1, one, m), (2, two, n)):
            with patched(U, load=lambda out, m, only=None: {c: c for c in only or (first if stage == 1 else cells2())}, joined=lambda a, b: a, cell_of=lambda name, by: cells[stage][name]):
                U.report_job(out, launch)
        a, b = (json.loads((f / "report.json").read_text()) for f in (one, two))
        text = (two / "report.md").read_text()
        ok(f"stage 2 is handed stage 1's verdicts on N as they are: {met}", a["readings"]["readings"]["N"]["met"] == met == b["readings"]["met"]["5"]
           and set(b["readings"]["missed"]) == {f for f, v in met.items() if not v} and all((f"{f}+SJ (missed N at d = 5)" in text) != v for f, v in met.items()))
    ok("both reports' JSON has the corrections after the start", a["corrected"] == b["corrected"] == list(T.CORRECTED))
    first = cells1(V3_55={"G0": 1.5})
    with patched(U, load=lambda out, m, only=None: {c: c for c in only or first}, joined=lambda a, b: a, cell_of=lambda name, by: first[name]):
        U.report_job(one, m)
    a, text = json.loads((one / "report.json").read_text()), (one / "report.md").read_text()
    ok("stage 1's gate fails: its JSON has G and the reason of the end, nothing else that was read", set(a["readings"]) == {"readings", "stop", "missed", "candidate", "shown"} and set(a["readings"]["readings"]) == {"G"}
       and a["readings"]["stop"] == dict(ends=True, why=["the gate failed"]) and not re.search("V5|S5|GM", json.dumps(dict(a, rules_changed=0, corrected=0))))
    ok("and so does the report", headings(text) == ["## Outcome", "## G. Gate: the particle filter against the exact one, d = 3: FAILS"] and not re.search(r"V5|S5|GM", text.split("## Outcome")[1]))
    refused("the study ends there", "ended the study: the gate failed", V.before, two, dict(n, development=False))
    with patched(U, load=lambda out, m, only=None: {c: c for c in only or cells2()}, joined=lambda a, b: a, cell_of=lambda name, by: cells[2][name]):
        U.report_job(two, n)
    b = json.loads((two / "report.json").read_text())
    ok("a development stage 2 behind it: nobody met N at d = 5", b["readings"]["met"]["5"] == dict(GM=False, G0=False))
    ok("both reports' JSON has the two changed rules in full", a["rules_changed"] == b["rules_changed"] == list(T.CHANGED) and len(T.CHANGED) == 2 and T.CHANGED[0].startswith("C, ") and T.CHANGED[1].startswith("STOP: "))


DEV = dict(streams=2, visits=2, length=5, unseen=3)


def t_runner():
    a = V.launch(1, {}, True)
    ok("the study: seeds from 7000, stage 1", a["cells"]["V5_55"] == list(range(7000, 7048)) and {c: len(v) for c, v in a["cells"].items()} == dict(V5_55=48, S5=16, V5_00=16, V3_55=24, V5U=24, V5W=24)
       and {c: len(v) for c, v in a["paper"].items()} == dict(V5_55=32))
    b = V.launch(2, {}, True)
    ok("stage 2: the paper's code in every cell of d = 5, on stage 1's V5U and V5W too", {c: len(v) for c, v in b["paper"].items()} == dict(D5=16, **{c: 12 for c in ("V5_25", "V5_90", *R.BREAK, "V5U", "V5W")})
       and "V5U" not in b["cells"] and len(b["cells"]) == 12)
    top = max(max(v) for x in (a, b) for v in x["cells"].values())
    ok(f"no seed outside 7000-7999 (largest {top})", top < 8000)
    refused("a study with settings", "has the specification's seeds", V.launch, 1, DEV, True)
    refused("a development run on the study's seeds", "all seeds in", V.launch, 1, dict(streams=1, first=7000), False)
    refused("one that runs out of the development seeds", "all seeds in", V.launch, 1, dict(streams=3, first=9542), False)
    refused("segments too short for an archive", "five batches", V.launch, 1, dict(streams=1, length=4), False)
    for first in (6000, 7047, 7900, 7999, 1090, 9544, 9699, 9800):
        refused(f"a development run at seed {first}", "all seeds in", V.launch, 1, dict(streams=1, first=first), False)
    ok("the development seeds are the specification's", sorted(V.DEVELOPMENT) == [*range(9530, 9544), *range(9700, 9800)])
    m = dict(V.launch(1, DEV, False), decisions=OPEN)
    ok("jobs", V.jobs("filters", m)[:2] == ["V5_55_9530", "V5_55_9531"] and V.jobs("exact", m) == ["V3_55_9530_E", "V3_55_9531_E"] and V.jobs("paper", m) == ["V5_55_9530_P", "V5_55_9531_P"] and V.jobs("report", m) == ["report"])
    ok("a job's name and back", V.parse("V5_55_9530_P") == ("V5_55", 9530, "P") and V.parse("S5_7001") == ("S5", 7001, None) and V.parse("V5_00_7001_P-B-BRPC-F-8192+own") == ("V5_00", 7001, "P-B-BRPC-F-8192+own"))
    ok("files", V.files_of("V3_55_9530_E", OPEN) == ["V3_55_9530_E", "V3_55_9530_E+SJ"] and V.files_of("S5_9530", OPEN)[0] == "S5_9530_stream" and len(V.files_of("V5_55_9530_P", OPEN)) == 14)
    every = [f for p in V.PARTS[:-1] for j in V.jobs(p, m) for f in V.files_of(j, OPEN)]
    ok("no two arms write one file", len(every) == len(set(every)))
    # decisions
    real = D.values(False)
    ok("the settings are filled in and sound, G0 is the candidate", not D.fault(real) and {k: v for k, v in real.items() if k != "V524_REPORT"} == {k: v for k, v in OPEN.items() if k != "V524_REPORT"})
    old = V.ROOT / V.V524 / "report.json"
    if old.is_file():                                     # not in the copies of faults_v527
        q = json.loads(old.read_text(encoding="utf-8"))["readings"]
        ok("they are what v5.24's report says, and calib/ and tools/recall_multi are v5.24's", V.behind_v524(real) == "" and q["G"]["holds"] is True and (q["S"]["holds"] and q["M"]["holds"]) == (real["CANDIDATE"] == "GM"))
    with patched(D, STARTS=None):
        ok("an open setting stops the study and is named", "STARTS" in D.fault(D.values(False)) and not D.fault(D.values(True)))
    good = dict(V524_REPORT="x", STARTS=True, CANDIDATE="G0", EXTRA_PAPER=(("B-BRPC-RRA", 8192),))
    ok("filled in", not D.fault(good) and "does not start" in D.fault(dict(good, STARTS=False)) and "neither" in D.fault(dict(good, CANDIDATE="GP")) and "EXTRA_PAPER" in D.fault(dict(good, EXTRA_PAPER=(("no such", 5),))))
    ok("the study asks for v5.24's report by its digest", "no final report" in V.behind_v524(good) or "digest" in V.behind_v524(good))
    with tempfile.TemporaryDirectory() as td, patched(V, ROOT=Path(td), code=lambda: {"calib/**/*.py": "1", V.FROZEN + "arms.py": "2", V.OWN + "arms.py": "3"}):
        home = Path(td) / V.V524
        home.mkdir(parents=True)
        (home / "report.json").write_text("{}")
        (home / "manifest.json").write_text(json.dumps(dict(code={"calib/**/*.py": "1", V.FROZEN + "arms.py": "2"})))
        right = dict(good, V524_REPORT=hashlib.sha256(b"{}").hexdigest())
        ok("and for v5.24's code", V.behind_v524(right) == "" and "digest" in V.behind_v524(good))
        (home / "manifest.json").write_text(json.dumps(dict(code={"calib/**/*.py": "0", V.FROZEN + "arms.py": "2"})))
        ok("another calib/ is refused", "calib" in V.behind_v524(right))
    # launch guards
    with tempfile.TemporaryDirectory() as td:
        refused("a development run in the study's folder", "may not write", V.check_launch, V.ROOT / V.DIR / "stage1", False)
        refused("the study elsewhere", "writes to", V.check_launch, Path(td) / "stage1", True)
        refused("a folder that is no stage", "not a stage's folder", V.check_launch, td, False)
        V.check_launch(Path(td) / "stage1", False)
        with patched(D, V524_REPORT="x", STARTS=True, CANDIDATE="GM", EXTRA_PAPER=()), patched(V, behind_v524=lambda d: "", uncommitted=lambda: ["?? a"]):
            refused("uncommitted files", "only from committed files", V.check_launch, V.ROOT / V.DIR / "stage1", True)
        with patched(D, V524_REPORT="0" * 64), patched(V, uncommitted=lambda: []):
            refused("decisions that do not rest on v5.24's report", "report", V.check_launch, V.ROOT / V.DIR / "stage1", True)
        with patched(D, STARTS=False), patched(V, behind_v524=lambda d: "", uncommitted=lambda: []):
            refused("a study that v5.24 forbids", "does not start", V.check_launch, V.ROOT / V.DIR / "stage1", True)
        for real in (True, False):                        # a file may have been edited since the launch: every job looks again
            did = []
            with patched(V, check_launch=lambda out, study: did.append(("check", study)), run_job=lambda job, out, study: did.append(("run", study))), contextlib.redirect_stdout(io.StringIO()):
                V.main(["run", "S5_7000", "--stage", "1", "--out", td, *["--study"] * real])
            ok(f"a job checks the launch before it runs {did}", did == [("check", real), ("run", real)])
    ok("what is not committed is seen", any("tools/recall_shared" in v or "not in HEAD" in v or v.startswith("git failed") for v in V.uncommitted()) or not V.uncommitted())
    # manifest
    with tempfile.TemporaryDirectory() as td:
        one, two = Path(td) / "stage1", Path(td) / "stage2"
        m = V.manifest(one, DEV, False, make=True)
        ok("a manifest, and the same again", V.manifest(one, DEV, False, make=True) == m and V.manifest(one, {}, False, make=False) == m and m["stage"] == 1 and m["decisions"]["CANDIDATE"] == "G0")
        ok("what makes records is in the key, what reads them beside it", set(V.RUNS) <= set(m["code"]) and set(V.USED) <= set(m["code"]) and not {*V.SUMMARY, V.SPEC, V.LAUNCHER} & set(m["code"])
           and {*V.SUMMARY, *V.READ, V.SPEC, V.LAUNCHER} == set(m["summary"]))
        refused("another launch in the folder", "not this launch's", V.manifest, one, dict(DEV, streams=1), False, True)
        with patched(H, FLOOR=0.3):
            refused("another constant", "constants floor", V.manifest, one, {}, False, False)
        with patched(D, CANDIDATE="GM"):
            refused("another decision", "decisions CANDIDATE", V.manifest, one, {}, False, False)
        old = V.code()
        with patched(V, code=lambda: {**old, V.OWN + "shared.py": "0"}):
            refused("changed code", "code tools/recall_shared/shared.py", V.manifest, one, {}, False, False)
        ok("no reading file changed since", U.since(m) == [] and U.since(dict(m, summary={**m["summary"], V.SUMMARY[1]: "0"})) == [V.SUMMARY[1]])
        ok("and the report says it", "Changed since the launch" in " ".join(U.notes(dict(m, summary={**m["summary"], V.SUMMARY[1]: "0"}))) and "DEVELOPMENT" in U.notes(m)[0])
        refused("stage 2 without stage 1's report", "report.json", V.manifest, two, DEV, False, True)
        V.write_json(one / "report.json", dict(manifest=m["key"], readings=dict(stop=dict(ends=True, why=["because"]))))
        n = V.manifest(two, DEV, False, make=True)
        ok("in development stage 2 runs behind any report", n["stage"] == 2 and n["key"] != m["key"] and set(n["paper"]) >= {"V5U", "D5"})
        refused("in the study a stage 1 that ends it is the end", "ended the study: because", V.before, two, dict(n, development=False))
        refused("stage 2 with other code than stage 1", "other code", V.before, two, dict(n, code={}))
        refused("a report of another run", "is not of", lambda: (V.write_json(one / "report.json", dict(manifest="0")), V.before(two, n)))
        handed_over(one, two, m, n)
        ok("nothing has ended yet", not V.ended(one, "S5_9530", OPEN))
        refused("a report before the records", "comes last", V.run_job, "report", one, False)
        refused("a job that is none", "not a job", V.run_job, "V5R_9530", one, False)
        with patched(V, unlisted=lambda: []):             # this process has the checks and the readings loaded
            V.run_job("V3_55_9530", one, False)
        f = one / "V3_55_9530_GM+SJ.json"
        r = json.loads(f.read_text())
        ok("a job writes a file for every arm", V.ended(one, "V3_55_9530", OPEN) and r["manifest"] == m["key"] and r["name"] == f.stem and np.array(r["mean"]).shape == (2, 50, 3))
        before = f.stat().st_mtime_ns
        with patched(V, unlisted=lambda: []):             # this process has the checks and the readings loaded
            V.run_job("V3_55_9530", one, False)
        ok("and skips what is there", f.stat().st_mtime_ns == before)
        ok("the record is the arm's run", np.array_equal(r["mean"][1], A.particle(Z.make("V3_55", 9530, S.Design(visits=2, length=5, unseen=3)), "GM+SJ", 1).mean))
        ok("the records carry the digest of the stream", r["stream"] == json.loads((one / "V3_55_9530_G0.json").read_text())["stream"])
        refused("a record of another launch", "not a record of this launch", U.one, one, "V3_55_9530_G0", dict(m, key="0"))
        by = {9530: {a: U.one(one, f"V3_55_9530_{a}", m) for a in ("stream", "G0", "GM")}}
        ok("a cell from files", U.cell_of("V3_55", by).error("G0", "W5").shape == (1,))
        by[9530]["GM"]["stream"] = "0"
        refused("arms on two streams", "same stream", U.cell_of, "V3_55", by)
        with patched(V, unlisted=lambda: ["tools/x.py"]):
            refused("a module that the manifest does not hold", "imported, but not in the manifest", V.run_job, "V3_55_9531", one, False)
    words = "from tools.recall_shared import run_v527 as V, paper; print(V.unlisted())"
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", words], cwd=V.ROOT, capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(V.ROOT)))
    ok(f"a job of any part imports nothing that the manifest does not hold: {r.stdout.strip()}", r.stdout.strip() == "[]")


STUB = """#!/bin/bash
# in the place of run_v527: notes how it is called; two jobs a part; BREAK: a job that writes nothing; ENDS: stage 1 ended the study
shift 4
echo "$*" >> calls
opt() { while [ $# -gt 1 ]; do [ "$1" = "$OPT" ] && echo "$2"; shift; done; }
out=$(OPT=--out opt "$@"); stage=$(OPT=--stage opt "$@")
case $1 in
  manifest) if [ "$2" = 2 ] && [ -n "$ENDS" ]; then echo "v5.27: stage 1 ended the study: because" >&2; exit 1; fi; mkdir -p "$out/stage$2" ;;
  jobs) for j in a_$2 b_$2; do [ -f "$out/stage$stage/$j.json" ] || echo $j; done ;;
  run) [ "$2" = "$BREAK" ] || touch "$out/stage$stage/$2.json" ;;
esac
"""


def driven(td: str, **e) -> tuple:
    """The launcher itself with STUB for the runner: (exit code, the runner's `run` calls, its `manifest` calls, the log)."""
    home = Path(td)
    (home / ".venv/Scripts").mkdir(parents=True)
    (home / V.LAUNCHER).parent.mkdir(parents=True)
    (home / V.LAUNCHER).write_bytes((V.ROOT / V.LAUNCHER).read_bytes())
    (home / ".venv/Scripts/python").write_text(STUB)
    (home / ".venv/Scripts/python").chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
    r = subprocess.run(["bash", str(home / V.LAUNCHER)], env={**env, "BRPC_V527_WORKERS": "1", **e}, capture_output=True, text=True)
    calls = (home / "calls").read_text().splitlines()
    log = Path(e["BRPC_V527_OUT"]) / "s27_v527_run.log" if "BRPC_V527_OUT" in e else home / "figs/recall/logs/s27_v527_run.log"
    return r.returncode, [c for c in calls if c.startswith("run")], [c for c in calls if c.startswith("manifest")], log.read_text()


def t_launcher():
    f = V.ROOT / V.LAUNCHER
    text = f.read_text(encoding="utf-8")
    ok("the launcher is sound shell", subprocess.run(["bash", "-n", str(f)]).returncode == 0)
    ok("it runs the parts in the runner's order and both stages", f"for part in {' '.join(V.PARTS)}; do" in text and 'STAGES=${BRPC_V527_STAGES:-1 2}' in text and "MISSING" in text and "STOP after stage 1" in text)
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
    go = lambda **e: subprocess.run(["bash", str(f)], env={**env, **e}, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as td:
        r = go(BRPC_V527_DEV="--streams 1")
        ok("a development launch needs both settings", r.returncode == 1 and "together" in r.stderr)
        r = go(BRPC_V527_DEV="--streams 1", BRPC_V527_OUT=td, BRPC_V527_WORKERS="0")
        ok("workers", r.returncode == 1 and "WORKERS" in r.stderr)
        r = go(BRPC_V527_DEV="--streams 1", BRPC_V527_OUT=td, BRPC_V527_STAGES="3")
        ok("stages", r.returncode == 1 and "STAGES" in r.stderr)
        r = go(BRPC_V527_DEV="--streams 1 --first 7000", BRPC_V527_OUT=td)
        ok("refused seeds start nothing", r.returncode == 1 and "9530-9543" in r.stderr and "Nothing started" in r.stderr and not (Path(td) / "s27_v527_run.log").exists())
    want = lambda stages, out, kind: [f"run {j}_{p} --stage {n} --out {out}{kind}" for n in stages for p in V.PARTS for j in "ab"]
    with tempfile.TemporaryDirectory() as td:
        code, runs, made, log = driven(td)
        ok("without variables it is the study: --study in every call, both stages, the parts in order, every job once", code == 0 and runs == want((1, 2), V.DIR, " --study") and made == [f"manifest {n} --out {V.DIR} --study" for n in (1, 2)]
           and "DEVELOPMENT" not in log and "MISSING" not in log and log.count("DONE 1 ") == log.count("DONE 2 ") == 8 and log.splitlines()[-1].startswith("ALLDONE"))
    with tempfile.TemporaryDirectory() as td:
        code, runs, made, log = driven(td, BRPC_V527_DEV="--streams 1 --first 9700", BRPC_V527_OUT=f"{td}/x")
        ok("a development launch is none: no --study, its own folder and log", code == 0 and runs == want((1, 2), f"{td}/x", "") and made == [f"manifest {n} --out {td}/x --streams 1 --first 9700" for n in (1, 2)] and "DEVELOPMENT" in log)
    for gone, before in (("b_filters", 2), ("a_exact", 4), ("b_report", 8)):
        with tempfile.TemporaryDirectory() as td:
            code, runs, made, log = driven(td, BREAK=gone)
            ok(f"{gone} writes nothing: no later part and no stage 2, exit code 1", code == 1 and runs == want((1,), V.DIR, " --study")[:before] and f"MISSING {gone}" in log and log.splitlines()[-1].startswith("ALLDONE"))
    with tempfile.TemporaryDirectory() as td:
        code, runs, made, log = driven(td, ENDS="1")
        ok("stage 1 ends the study: STOP, no job of stage 2", code == 0 and runs == want((1,), V.DIR, " --study") and "STOP after stage 1" in log and "STAGE 2" not in log)


def t_smoke():
    """The folder of a finished development launch: every file, both reports; the records say nothing about the method."""
    out = os.environ.get("BRPC_V527_SMOKE")
    if not out:
        print("--    t_smoke: BRPC_V527_SMOKE is not set")
        return
    for stage in (1, 2):
        f = V.folder(Path(out).resolve(), stage)
        m, r, text = V.read_json(f / "manifest.json"), V.read_json(f / "report.json"), (f / "report.md").read_text(encoding="utf-8")
        ok(f"stage {stage}: every job ended", all(V.ended(f, j, m["decisions"]) for p in V.PARTS for j in V.jobs(p, m)))
        ok(f"stage {stage}: a report of this launch", r["manifest"] == m["key"] and "DEVELOPMENT RUN" in text and len(r["outcome"]) >= (1 if stage == 1 else 5))
        q = r["readings"]
        if stage == 1 and "N" not in q["readings"]:         # a launch of one stream may well miss the gate
            ok("stage 1's gate failed: nothing else is there", q["stop"]["why"] == ["the gate failed"] and len(headings(text)) == 2)
            met = dict(GM=False, G0=False)
            continue
        met = q["readings"]["N"]["met"] if stage == 1 else met
        ok(f"stage {stage}: stage 1's verdicts on N {met}, and the marks that follow", set(met) == {"GM", "G0"} and (stage == 1 or q["met"]["5"] == met) and all((f"{f}+SJ (missed N at d = 5" in text) != v for f, v in met.items()))
    log = (Path(out) / "s27_v527_run.log").read_text(encoding="utf-8")
    ok("the log: both stages, no missing job, the end", "STAGE 1" in log and "STAGE 2" in log and "MISSING" not in log and "ALLDONE" in log and not [l for l in log.splitlines() if l.startswith("DONE") and " rc=0 " not in l])


TESTS = (t_same, t_correction, t_look, t_forecast, t_basis, t_search, t_groups, t_solve, t_shrink, t_streams, t_paper, t_arms, t_scores, t_readings1, t_words, t_readings2, t_report, t_corrected, t_own_rows, t_spec, t_runner,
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
