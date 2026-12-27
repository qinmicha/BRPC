"""Checks of v5.33 (docs/notes/v533_spec.md).  Run from the repository root:

    python -m tools.recall_apart.test_v533 [t_ratio ...]

On development streams, made-up archives and made-up records alone.  No check can build a stream of the study: streams.guard refuses while CHECKS is set, and numpy's generator is replaced here by one
that refuses the study's numbers, so that it holds with streams.py broken too; at the end nobody may have asked it.  faults_v533.py puts faults into a copy of the package and expects these checks to
fail."""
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
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp
from scipy.stats import multivariate_normal

from tools.recall_multi import streams as MS
from tools.recall_multi.model import Q
from tools.recall_prior import filters as F2
from tools.recall_several import filters as F5
from tools.recall_several import forecast as F31
from tools.recall_several import streams as S5

from . import arms as A
from . import evidence as E
from . import filters as F
from . import forecast as W
from . import readings as X
from . import report as T
from . import run_v533 as V
from . import scores as C
from . import streams as S
from . import unused as U

STUDY, ASKED = {*range(33100, 33300)}, []                # written out: not what streams.py says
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


near = lambda a, b, tol=1e-9: float(np.abs(np.asarray(a, float) - np.asarray(b, float)).max()) < tol
SMALL = F5.Settings(stay=1024, jump=256, start=2048, floor=64)
FIXED = F31.Kernel("additive", 0.3, 0.3), 0.14           # a kernel and tau^2 that nothing chose
stream = lambda cell, batches=0: S5.cut(S.make(S.Unit(cell, 33000)), batches)


def back_again(st) -> int:
    """The first batch of the second visit of the opening level."""
    return [a for a, _, o in st.info["segments"] if o == st.info["segments"][0][2]][1]


def entry(st, state: int, mean, rows: list, sd: float = 0.02) -> E.Entry:
    """A made-up cloud around `mean` that stands for closures with these rows [(first, last)]."""
    x = np.clip(np.asarray(mean, float) + sd * TRUE_RNG([7, state]).standard_normal((F.ATOMS, len(mean))), 0.0, F.BOX)
    return E.Entry(state, x.mean(0), x, tuple(E.Kept(i, F5.Closure(a, b, (a, b), None)) for i, a, b in rows))


# ------------------------------------------------------------------------------------------------------------ the evidence
def t_ratio():
    """B_j against the joint Gaussian density of old and new residuals, written out."""
    st, x = stream("A"), TRUE_RNG(1).uniform(0.0, 3.0, (4, 5))
    now, (kernel, tau2) = back_again(st), FIXED
    entries, x[0] = [entry(st, 0, st.theta[0], [(0, 0, 3), (1, 10, 24)]), entry(st, 1, st.theta[10], [(2, 5, 9)])], st.theta[0]
    J = E.Served(st, now, entries, [], 0.5, 1.0, E.Errors(FIXED))

    def log_normal(rows, th):
        X = np.concatenate([st.X[t] for t in rows])
        r = np.concatenate([st.Y[t] - st.fam.ysim(st.X[t], th)[0] for t in rows])
        K = sum(np.exp(-0.5 * (X[:, j, None] - X[None, :, j]) ** 2 / 0.3 ** 2) for j in range(8)) / 8 + 0.3 * np.eye(len(X))
        return multivariate_normal(np.zeros(len(X)), tau2 * K).logpdf(r)
    for i, e in enumerate(entries):
        got = J.log_ratio(i, x)
        for c, k in enumerate(e.kept):
            a, b = k.closure.rows
            old = [*range(max(a, b - 9), b + 1)]
            want = [log_normal([*old, now], th) - log_normal(old, th) - log_normal([now], th) for th in x]
            ok(f"cloud {i}, closure {c}, {len(old)} batches: log B from {min(want):.1f} to {max(want):.1f}, off by {np.abs(got[:, c] - want).max():.1e}", near(got[:, c], want, 2e-3))
        G = logsumexp(got, 1) - math.log(got.shape[1])
        for rho in (0.5, 1.0):
            H = E.Served(st, now, entries, [], 0.5, rho, E.Errors(FIXED))
            ok(f"... G = 1 - rho + rho x the mean over the closures, rho {rho}", near(np.logaddexp(math.log(1 - rho) if rho < 1 else -np.inf, math.log(rho) + G), H.gain(i, x), 1e-9))
    ok("rho = 0 asks nothing", near(E.Served(st, now, entries, [], 0.5, 0.0, E.Errors(FIXED)).gain(0, x), 0.0, 1e-15))


def t_bracket():
    """The bracket at a point, the origins and the errors that may be back, by hand."""
    st = stream("A")
    entries = [entry(st, 0, st.theta[0], [(0, 0, 3), (1, 10, 14)], 0.1), entry(st, 3, st.theta[0] + 0.1, [(2, 5, 9)], 0.1)]
    x = np.concatenate([entries[0].atoms[:5], entries[1].atoms[:5], TRUE_RNG(2).uniform(0.0, 3.0, (5, 5))])
    dens, flat = F5.cloud_density(x, [e.atoms for e in entries]), 3.0 ** -5
    for rho in (0.0, 0.5, 1.0):
        J = E.Served(st, back_again(st), entries, [], 0.5, rho, E.Errors(FIXED))
        lj, origin, back = J.density(x, 8)
        B = [np.exp(J.log_ratio(i, x)) for i in (0, 1)] if rho else [np.zeros((15, 2)), np.zeros((15, 1))]
        part = [0.25 * dens[:, i] * (1 - rho + rho * B[i].mean(1)) for i in (0, 1)]
        whole = 0.5 * flat + part[0] + part[1]
        ok(f"... B from {min(b.min() for b in B):.1e} to {max(b.max() for b in B):.1e}", not rho or max(b.max() for b in B) > 100)
        ok(f"rho {rho}: a_0 U + sum a_k S_k G_k", near(lj, np.log(whole), 1e-8))
        ok("... the origins: new, state 0, state 3; their probabilities sum to 1", near(origin[:, [0, 1, 4]], np.stack([0.5 * flat / whole, part[0] / whole, part[1] / whole], 1), 1e-8) and near(origin.sum(1), 1.0, 1e-12))
        want = np.stack([0.25 * dens[:, 0] * rho * B[0][:, 0] / 2 / whole, 0.25 * dens[:, 0] * rho * B[0][:, 1] / 2 / whole, 0.25 * dens[:, 1] * rho * B[1][:, 0] / whole], 1)
        ok("... the errors by closure", near(back[:, :3], want, 1e-8) and not back[:, 3:].any())
    lj, origin, _ = E.Served(st, 0, [], [], 0.5, 0.5, E.Errors(FIXED)).density(x, 8)
    ok("all of it is U while nothing is stored", near(lj, math.log(flat), 1e-12) and (origin[:, 0] == 1).all())


def t_far():
    """A tiny S_k may meet a huge B_k: what is left out is judged by the product."""
    st = stream("A")
    entries = [entry(st, 0, st.theta[0], [(0, 0, 3)], 0.05), entry(st, 3, st.theta[0] + 0.1, [(1, 5, 9)], 0.05)]
    for rho in (0.5, 1.0):
        J = E.Served(st, back_again(st), entries, [], 0.5, rho, E.Errors(FIXED))
        line = np.clip(st.theta[0] + np.linspace(0.0, 1.4, 1401)[:, None] * np.sign(1.5 - st.theta[0]), 0.0, 3.0)
        S_ = E.log_clouds(line, [e.atoms for e in entries])
        share = math.log(J.each) + S_ - (math.log(0.5) - 5 * math.log(3.0))                                # log of a_k S_k / (a_0 U)
        ok(f"log S_k is that of v5.31, from {S_.min():.0f} on", near(np.exp(S_), F5.cloud_density(line, [e.atoms for e in entries]), 1e-9))
        real = np.stack([J.log_ratio(i, line).max(1) for i in (0, 1)], 1)
        ok(f"the bound of log B holds, closest {(J.highest(line) - real).min():.1f}", (J.highest(line) >= real - 1e-9).all())
        for tens, height in ((26, 62.0), (120, 278.5)):
            at = np.array([int(np.abs(share[:, 0] + tens * math.log(10)).argmin())])
            J.log_ratio, J.highest = lambda i, x: np.full((len(x), 1), height if i == 0 else -5.0), lambda x: np.full((len(x), 2), height + 0.5)
            lj, origin, back = J.density(line[at], 8)
            G = [np.logaddexp(math.log(1 - rho) if rho < 1 else -np.inf, math.log(rho) + b) for b in (height, -5.0)]
            more = float(np.logaddexp.reduce([0.0, *(share[at[0]] + G)]))
            ok(f"rho {rho}: a_k S_k = 1e{share[at[0], 0] / math.log(10):.0f} of a_0 U and log B = {height}: the bracket is {math.exp(more):.2f} a_0 U, not 1",
               abs(lj[0] - more - math.log(0.5) + 5 * math.log(3.0)) < 1e-9 and more > 0.3 and abs(origin.sum() - 1) < 1e-12 and back[0, 0] > 0.2)


def t_mix():
    """The law of `mix`: 1/4 uniform, 1/4 broad, 1/(2C) on each cloud."""
    st = stream("A", 40)
    entries = [entry(st, 0, st.theta[0], [(0, 0, 9)], 0.1), entry(st, 1, st.theta[10], [(1, 10, 19)], 0.1)]
    x, J = TRUE_RNG(2).uniform(0.0, 3.0, (400, 5)), E.Served(st, 30, entries, [], 0.5, 0.0, None, True)
    x[:5] = entries[1].atoms[:5]
    T_ = E.Broad([E.Cloud(0, e.mean, np.cov(e.atoms.T), e.atoms) for e in entries]).density(x)
    parts = np.stack([0.25 * 3.0 ** -5 + 0.25 * T_, *(0.25 * F5.cloud_density(x, [e.atoms for e in entries])).T], 1)
    lj, origin, back = J.density(x, 8)
    ok("the density, the origins, no error", near(lj, np.log(parts.sum(1)), 1e-9) and near(origin[:, :3], parts / parts.sum(1)[:, None], 1e-9) and not back.any())
    ok("all of it is U while nothing is stored", near(E.Served(st, 0, [], [], 0.5, 0.0, None, True).density(x, 8)[0], -5 * math.log(3.0), 1e-12))


def t_errors():
    """The kernel is v5.31's choice from the last four closures; tau^2 is B / A, the reciprocal of the posterior mean of the precision."""
    st, seen = stream("A", 60), []

    def keep(st, t, S_):
        seen[:] = S_.closed
        return {}
    F.run(st, 0.0, SMALL, 0, keep)
    ok(f"{len(seen)} closures at the last batch", len(seen) >= 3)
    kernel, tau2 = E.Errors()(st, seen)
    sets = [F31.along(st, c) for c in seen[-4:]]
    ok("the kernel", kernel == F31.choose(sets)[0])
    quad = sum(r @ np.linalg.solve(kernel(X_, X_) + kernel.nugget * np.eye(len(r)), r) for X_, r in sets)
    ok(f"tau^2 {tau2:.4f}", abs(tau2 - (0.01 + quad / 2) / (1.0 + sum(len(r) for _, r in sets) / 2)) < 1e-9)
    e = E.Errors()
    a = e(st, seen[:1])
    ok("chosen again when there is a new closure", e(st, seen[:1]) is a and e(st, seen)[1] == tau2 and a[1] != tau2)


# ------------------------------------------------------------------------------------------------------------ the filter
def t_same():
    """rho = 0 without the extra places is v5.32's `ours` and v5.31's `learn`, its forecast included; rho -> 0 gives rho = 0."""
    st = stream("A", 80)
    a, b = F.run(st, 0.0, F5.Settings(), 1, W.Apart(), extra=False), F2.run(F2.Several(st, F5.Settings(), 1), "ours")
    ok(f"v5.32's `ours`: estimates, evidence, hazard, origins, closures ({np.abs(a.mean - b.mean).max():.0e}); {len(a.closures)} closures",
       all(near(getattr(a, k), getattr(b, k), 1e-10) for k in ("mean", "lz", "hazard")) and near(a.now, b.now, 1e-12) and near(a.before, b.before, 1e-12) and a.closures == b.closures and a.stored == b.stored and len(a.closures) >= 4)
    c = F5.run(st, F5.Settings(), 1, F31.Forecaster())
    ok("v5.31's forecasts", all(near(a.pred[k][1:], c.pred[k][1:], 1e-12) for k in F31.NAMES))
    z, y = F.run(st, 0.0, SMALL, 0), F.run(st, 1e-300, SMALL, 0)
    ok("rho -> 0: the same numbers", near(z.mean, y.mean, 1e-9) and near(z.lz, y.lz, 1e-9) and near(z.now, y.now, 1e-9))
    ok("... and the extra places change them", not near(F.run(st, 0.0, SMALL, 0, extra=False).mean, z.mean, 1e-6))
    a, b = F.run(st, 0.0, F5.Settings(), 1, extra=False, broad=True), F2.run(F2.Several(st, F5.Settings(), 1), "both")
    ok(f"`mix` without the extra places is v5.32's `both` ({np.abs(a.mean - b.mean).max():.0e})", all(near(getattr(a, k), getattr(b, k), 1e-10) for k in ("mean", "lz", "now", "before")) and a.closures == b.closures)
    ok("... and `mix` has them, rho = 0 and the broad part", near(A.one(st, "mix", SMALL, 0).mean, F.run(st, 0.0, SMALL, 0, broad=True).mean, 1e-15) and not near(A.one(st, "mix", SMALL, 0).mean, F.run(st, 0.0, SMALL, 0, extra=False, broad=True).mean, 1e-6))
    keep, F.tries = F.tries, lambda a, t: a.jump
    try:
        ok("the references with `jump` places are v5.32's without its extra ones", all(near(A.one(st, k, SMALL, 0).mean, F2.run(F2.Several(st, SMALL, 0), k, equal=False).mean, 1e-15) for k in A.REFERENCES))
    finally:
        F.tries = keep


def t_cut():
    """The first batch with a stored regime is a true return: the births have the same mass under every rho, only their origins differ."""
    st = stream("A")
    first = F.run(S5.cut(st, 40), 0.0, SMALL, 0).closures[0].batch
    again = back_again(st)
    at = np.r_[0:first + 1, again:again + 4]
    short, t = replace(st, X=st.X[at], Y=st.Y[at], theta=st.theta[at], s2=st.s2[at], info={}), first + 1
    r = {rho: F.run(short, rho, SMALL, 0, errors=FIXED) for rho in (0.0, 0.5, 1.0)}
    ok(f"batch {t}: births {', '.join(f'{v.now[t].sum():.6f}' for v in r.values())} of the mass, evidence off by {max(abs(v.lz[t] - r[0.0].lz[t]) for v in r.values()):.0e}",
       all(near(v.now[t].sum(), r[0.0].now[t].sum(), 1e-9) and near(v.lz[t], r[0.0].lz[t], 1e-9) for v in r.values()) and r[0.0].now[t].sum() > 0.01 and (r[0.0].mean[:t] == r[1.0].mean[:t]).all())
    ok(f"... from a stored state {', '.join(f'{v.now[t, 1:].sum() / v.now[t].sum():.6f}' for v in r.values())} of them", not near(r[1.0].now[t], r[0.0].now[t], 1e-6))
    free = F.run(short, 1.0, SMALL, 0, errors=FIXED, cut=False)
    ok(f"without the cut it is another mass ({free.now[t].sum():.6f}), evidence {free.lz[t] - r[0.0].lz[t]:+.2f}", abs(free.lz[t] - r[0.0].lz[t]) > 1e-3)


def on_grid(st, rho: float, a: F5.Settings, points: int = 601) -> F.Run:
    """The same model with one parameter, without random numbers: mass by (birth, origin, q, theta)."""
    x, c, T, K = np.linspace(0.0, 3.0, points), np.ones(points), len(st.X), len(a.scales)
    c[[0, -1]] = 0.5
    area, columns = c * 3.0 / (points - 1), 2 + T // a.shortest

    def kernel(q: float) -> np.ndarray:
        k = np.exp(-0.5 * ((x[:, None] - x[None]) / q) ** 2) * c
        return k / k.sum(1, keepdims=True)
    walks, disperse = [kernel(q * 3.0) for q in a.scales[1:]], kernel(Q * 3.0)
    counts, reg, entries, unused, closed, closures, laws = F.Counts(a), F.Regimes(a.shortest), [], 0, [], [], {}
    mass, born, origin, back = np.zeros((0, K, points)), np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    mean, lz, hazard, now, error, scale = np.zeros((T, 1)), np.zeros(T), np.zeros(T), np.zeros((T, columns)), np.zeros((T, 2)), np.zeros((T, K))
    for t in range(T):
        h, p, J = counts.hazard(t), counts.law(), E.Served(st, t, entries, closed, a.memory, rho, E.Errors(FIXED))
        plain = E.Served(st, t, entries, closed, a.memory, 0.0, None)
        D = np.stack([e.atoms for e in entries], 1) if entries else None
        l = -0.5 * ((st.Y[t][None] - st.fam.ysim(st.X[t], x[:, None])) ** 2).sum(1) / st.s2[t]
        for j, k in enumerate(walks if t else [], 1):
            mass[:, j] = mass[:, j] @ k
        (lj, o, e), (l0, _, _) = J.density(x[:, None], columns, D), plain.density(x[:, None], columns, D)
        like = np.exp(l - l.max())
        birth = area * np.exp(lj) * like
        birth *= (area * np.exp(l0) * like).sum() / birth.sum()                                         # the cut
        new = (h if t else 1.0) * birth * o.T
        lent = float((birth * e.sum(1)).sum() / birth.sum())
        mass = np.concatenate([mass * (1.0 - h) * like, new[:, None, :] * p[None, :, None]])
        born, origin = np.concatenate([born, np.full(columns, t)]), np.concatenate([origin, np.arange(columns)])
        z = mass.sum()
        mass, lz[t], hazard[t] = mass / z, math.log(z) + l.max(), h
        total = mass.sum((1, 2))
        laws[t], scale[t], now[t] = mass.sum((0, 1)), mass.sum((0, 2)), total[born == t]
        mean[t], error[t, 0] = laws[t] @ x, now[t].sum() * lent
        first, end = reg.start, reg.closed(t, np.bincount(born, total, t + 1))
        counts.n += reg.start != first
        if end is not None:
            counts.c = counts.c + scale[end]
            n = min(end - first + 1, F.WINDOW)
            entries, unused = F.archived(entries, unused, np.array([laws[end] @ x]), laws[end] @ disperse / area, E.Kept(len(closed), F5.Closure(first, end, (end - n + 1, end), None)))
            closed = [*closed, None]
            closures.append(F.Closure(t, first, end, entries[-1].state))
        alive = total > 1e-14
        mass, born, origin = mass[alive], born[alive], origin[alive]
    return F.Run(mean, lz, hazard, [], now, None, None, error, closures, counts.n, [], {}, 0.0)


def t_grid():
    """One parameter: particles against the grid for the three rules, in the estimate, the evidence, the origins and the error's probability."""
    st = S5.make(S5.Unit("C", 1, 31000))
    many = F5.Settings(stay=8192, jump=2048, start=8192)
    for name, rho in E.RULES.items():
        g, r = on_grid(st, rho, F5.Settings()), [F.run(st, rho, many, i, errors=FIXED) for i in range(2)]
        avg = lambda k: np.mean([getattr(v, k) for v in r], 0)
        gap, ev, of, er = np.sqrt(((avg("mean") - g.mean) ** 2).mean()), abs(avg("lz").sum() - g.lz.sum()), np.abs(avg("now") - g.now).sum(1), np.abs(avg("error")[:, 0] - g.error[:, 0])
        ok(f"{name}: estimates {gap:.4f} apart (rms, range 3), evidence {ev:.2f} nats, origins {of.mean():.4f} a batch and {of.max():.3f} at most, error back {er.max():.3f} at most; {len(g.closures)} closures, error back {g.error[:, 0].sum():.2f} times",
           gap < 0.005 and ev < 0.6 and of.mean() < 0.004 and er.max() < 0.08 and len(g.closures) >= 5 and (rho == 0.0) == (g.error[:, 0].sum() < 0.5) and all(abs(len(v.closures) - len(g.closures)) <= 1 for v in r))


def t_tries():
    """The tries of a batch are a function of its number: `reset` and `pooled` have guided places alone, the others ATOMS C atoms among them, and never fewer guided ones than jump + ATOMS C."""
    st, keep, tried = stream("A", 45), (F.guided, F2.guided, F.move), {}

    def spy(f):
        def inner(like, t, n, g):
            s = f(like, t, n, g)
            own.append([t, len(s.theta), s.theta.sum()])
            return s
        return inner

    def moved(x, *rest):
        atoms.append(len(x))
        return keep[2](x, *rest)
    F.guided, F2.guided, F.move = spy(keep[0]), spy(keep[1]), moved
    try:
        for arm in A.ARMS:
            own, atoms = [], []
            r = A.one(st, arm, SMALL, 0)
            clouds = [len(v) for v in r.stored]
            tried[arm] = own
            drawn = [0] * (len(own) - len(atoms)) + atoms                                              # atoms are drawn from the first stored cloud on
            total = [v[1] + n for v, n in zip(own, drawn)]
            ok(f"{arm}: {own[-1][1]} guided places and {drawn[-1]} atoms with {clouds[-1]} clouds", clouds[-1] >= 2 and own[0][1] == SMALL.start and drawn == [256 * c * (arm in A.NAMING) for c in clouds])
            ok(f"... {total[-1]} tries, the same function of the batch number, no fewer guided places than jump + 256 C", total[1:] == [SMALL.jump + 512 * min(24, t // 4) for t in range(1, len(own))]
               and all(v[1] >= SMALL.jump + 256 * c for v, c in zip(own[1:], clouds[1:])))
    finally:
        F.guided, F2.guided, F.move = keep
    for one_, other in (("reset", "pooled"), *(("theta", k) for k in ("mix", "response", "both"))):
        same = [(a, b) for a, b in zip(tried[one_], tried[other]) if a[1] == b[1]]
        ok(f"{one_} and {other} have the same guided places with equally many clouds, {len(same)} batches", len(same) > 30 and all(a[2] == b[2] for a, b in same))


def t_carried():
    """Every particle carries the origin and the errors of its theta AT BIRTH under the law of its batch of birth, whatever resampling and Metropolis steps did."""
    st, laws, keep, seen = stream("A", 60), [], F.Served, {}

    def recorded(*a):
        laws.append(keep(*a))
        return laws[-1]

    def look(st, t, s):
        if t % 7 == 3:
            gap = 0.0
            for b in np.unique(s.born):
                of = np.flatnonzero(s.born == b)
                gap = max(gap, np.abs(laws[b].density(s.birth[of], s.back.shape[1])[2] - s.back[of]).max())
            still = s.k == 0
            seen[t] = gap, float(s.w @ s.back.sum(1)), bool((s.birth[still] == s.theta[still]).all())
        return {}
    F.Served = recorded
    try:
        F.run(st, 0.5, SMALL, 0, look)
    finally:
        F.Served = keep
    ok(f"off by {max(v[0] for v in seen.values()):.0e} at most; a stored error is back with probability up to {max(v[1] for v in seen.values()):.3f}", max(v[0] for v in seen.values()) < 1e-9 and max(v[1] for v in seen.values()) > 0.5)
    ok("a constant theta is its theta at birth", all(v[2] for v in seen.values()))


def t_returns():
    """The first true return of A and of B: `both` names the level in both, and says that the error is back in A only; `response` refuses the level in B."""
    for cell in "AB":
        st = stream(cell)
        a = next(a for (a, _, _), k in zip(st.info["segments"], C.kinds(st.info["segments"], [])) if k == C.RETURN)
        st = S5.cut(st, a + 2)
        for arm in ("both", "response"):
            row = A.of_run(A.one(st, arm, F5.Settings(), 0), arm, st)["changes"][-1][2]
            want = dict(both=(True, cell == "A"), response=(cell == "A", cell == "A"))[arm]
            ok(f"{cell}, {arm}, after two batches: right level {row[0]:.2f}, wrong {row[1]:.2f}, new {row[2]:.2f}, error back {row[3]:.2f}", (row[0] > 0.8) == want[0] and (row[3] > 0.8) == want[1] and row[1] < 0.1 and (want[1] or row[3] < 0.2))


def t_forecast():
    """The rows of a store and their weights: with the probabilities of rho = 0 put in, closure by closure, it is v5.31's loan; a cloud of two closures lends them apart."""
    st, got = stream("A", 120), []

    def look(st, t, s):
        got.append((t, s))
        return {}
    F.run(st, 0.5, SMALL, 0, look)
    n = 0
    for t, s in got:
        b = int(np.bincount(s.born, s.w).argmax())
        clouds, stores = s.served[b]
        if not clouds:
            continue
        of = np.flatnonzero(s.born == b)
        v = s.w[of] / s.w[of].sum()
        dens = F5.cloud_density(s.birth[of], clouds) * 0.5 / len(clouds)
        post, back, index = dens / (0.5 * 3.0 ** -5 + dens.sum(1))[:, None], np.zeros_like(s.back), {id(c.paths.f): j for j, c in enumerate(s.closed)}
        for k, own in enumerate(stores):
            for c in own:
                back[of, index[id(c.paths.f)]] = post[:, k] / len(own)
        full = np.zeros((len(s.born), s.back.shape[1]))
        full[of] = back[of]
        mine, theirs = W.Apart().returned(st, s._replace(back=full), b, of, v), F31.Forecaster.returned(st, s, b, of, v)
        single = [q for q, own in zip(v @ post, stores) if q > F31.STORE and len(own) == 1]
        if len(single) == len(theirs) and theirs:
            n += 1
            ok_ = len(mine) == len(theirs) and all(any(near(p[0], q[0], 1e-9) and p[1].shape == q[1].shape and near(p[2], q[2], 1e-9) for q in theirs) for p in mine)
            if not ok_:
                ok(f"batch {t}: the same loan", False)
        elif theirs and any(len(own) > 1 for own in stores) and len(mine) > len(theirs):
            n += 1000
    ok(f"the same loan as v5.31's in {n % 1000} batches, a cloud's closures apart in {n // 1000}", n % 1000 > 5 and n // 1000 > 0)
    t, s = got[-1]
    none = W.Apart()(st, t, s._replace(back=np.zeros_like(s.back)))
    ok("no probability, no loan: `recall` is `own`", near(none["recall"], none["own"], 1e-12))
    ok("`theta` lends by v5.31's rule", near(W.Apart()(st, t, s._replace(rho=0.0, rng=TRUE_RNG(5)))["recall"], F31.Forecaster()(st, t, s._replace(rng=TRUE_RNG(5)))["recall"], 1e-15))


def t_look():
    """No later batch, no truth, no level and no error function reaches an estimate or a forecast."""
    st = stream("D", 45)
    Y = st.Y.copy()
    Y[40:] += 1.5
    other, blind = replace(st, Y=Y, s2=S5.noise(st.fam, st.X, Y)), replace(st, theta=np.full_like(st.theta, np.nan), order=None, info={})
    for arm in E.RULES:
        a, b, c = (A.one(v, arm, SMALL, 0, True) for v in (st, other, blind))
        ok(f"{arm}: the batches from 40 on change nothing before, and the truth nothing at all", (a.mean[:40] == b.mean[:40]).all() and (a.mean[40:] != b.mean[40:]).any() and (a.mean == c.mean).all() and (a.pred["recall"][1:41] == b.pred["recall"][1:41]).all()
           and (a.pred["recall"][1:] == c.pred["recall"][1:]).all())


def t_repetitions():
    st, tiny = stream("A", 4), F5.Settings(stay=512, jump=128, start=512, floor=32)
    r = A.several(st, S.Unit("A", 33000), tiny, {})       # the large runs as large as the ordinary ones: only their numbers differ
    for arm in A.ARMS:
        first = [v["theta"][0][0] for v in (*r["runs"][arm], *r["large"].get(arm, []))]
        ok(f"{arm}: two ordinary runs{' and two large ones' if arm in A.MANY else ', no large one'}, each with random numbers of its own", len(r["runs"][arm]) == 2 and len(first) == len({*first}) == (4 if arm in A.MANY else 2)
           and first[:2] == [A.one(st, arm, tiny, i).mean[0, 0] for i in (0, 1)])
        ok("... a forecast in the first run of a rule alone", ["response" in v for v in (*r["runs"][arm], *r["large"].get(arm, []))] == [arm in E.RULES] + [False] * (len(first) - 1))
    want = ((A.one(st, "both", tiny, 0, True).pred["recall"] - st.info["clean"]) ** 2).mean(1)
    ok("against the noiseless responses, nothing in batch 0", r["runs"]["both"][0]["response"]["recall"][0] is None and near(r["runs"]["both"][0]["response"]["recall"][1:], want[1:], 1e-12))
    ok("large runs have four times the particles and places", A.LARGE == dict(stay=4 * 4096, jump=4 * 512, start=4 * 4096, floor=4 * 256))


# ------------------------------------------------------------------------------------------------------------ streams
def t_streams():
    count = {c: [u.seed for u in S.units(True) if u.cell == c] for c in S.STUDY}
    ok("24, 24, 30 streams, all in the block that was searched, none twice", [len(v) for v in count.values()] == [24, 24, 30] and {*sum(count.values(), [])} <= STUDY and len({*sum(count.values(), [])}) == 78)
    for u in (S.Unit("A", 33100), S.Unit("B", 33163), S.Unit("D", 33299)):
        ok(f"{u.name} is refused to development and, while checks run, to the study", refused(lambda: S.make(u), "by the study alone") and refused(lambda: S.make(u, True), "while the checks run"))
    ok("development has its own numbers only", refused(lambda: S.make(S.Unit("A", 31000)), "not a stream") and refused(lambda: S.make(S.Unit("C", 33000)), "not a stream"))
    x = TRUE_RNG(3).random((4000, 8))
    for cell, seed in itertools.product("ABD", (33000, 33001)):
        st = S.make(S.Unit(cell, seed))
        i = st.info
        seg, eta, th = i["segments"], [f(x, st.theta[a]) for f, (a, _, _) in zip(i["truths"], i["segments"])], [st.theta[a] for a, _, _ in i["segments"]]
        levels = [o for _, _, o in seg]
        same = [(p, q) for p, q in itertools.combinations(range(15), 2) if levels[p] == levels[q]]
        ok(f"{cell} {seed}: 15 regimes of 10 batches, never the same twice running, a level has one theta", len(st.X) == 150 and [s[:2] for s in seg] == [(10 * k, 10) for k in range(15)] and all(a != b for a, b in zip(levels, levels[1:]))
           and all((th[p] == th[q]).all() for p, q in same) and min(np.abs(th[p] - th[q]).max() for p, q in itertools.combinations(range(15), 2) if levels[p] != levels[q]) >= 0.15 and sorted(map(levels.count, {*levels})) == ([1] * 5 + [2] * 5 if cell == "D" else [3] * 5))
        gaps = [float(((eta[p] - eta[q]) ** 2).mean()) for p, q in same]
        ok(f"... two visits of a level have {'another response: mean square ' + format(min(gaps), '.3f') + ' or more, and another version each' if cell == 'B' else 'one response'}", (min(gaps) > 0.03 and len({*i["versions"]}) == 15) if cell == "B" else max(gaps) == 0.0)
        XR = S5.Truth("C", 5, seed).X
        tilt = [np.abs(st.fam.jacobian(XR, t[None])[0].T @ (f(XR, t) - st.fam.ysim(XR, t)[0]) / len(XR)).max() for f, t in zip(i["truths"], th)]
        ok(f"... every error is orthogonal to the simulator's tangent at its theta ({max(tilt):.0e}), of mean square {min(((e - st.fam.ysim(x, t)[0]) ** 2).mean() for e, t in zip(eta, th)):.3f} or more", max(tilt) < 1e-9)
        ok("... the responses are those of the regimes, with noise of sd 0.2", near(i["clean"][[5, 77, 149]], [i["truths"][t // 10](st.X[t], st.theta[t]) for t in (5, 77, 149)], 1e-12) and abs((st.Y - i["clean"]).std() - 0.2) < 0.01)
        if cell != "D":
            ok("... nothing is masked", i["masked"] == [] and i["drawn"]["refused"] == 0)
            continue
        where = lambda o: [k for k, v in enumerate(levels) if v == o]
        far = [float(((eta[where(k + 5)[0]] - eta[where(k)[0]]) ** 2).mean()) for k in range(5)]
        ok(f"... five masked copies, each after its base's first visit and not next to its base; the responses {', '.join(f'{v:.3f}' for v in far)} apart, recorded {', '.join(f'{v:.3f}' for v in i['copies']['distance'])}",
           i["masked"] == [5, 6, 7, 8, 9] and all(where(k + 5)[0] > where(k)[0] and min(abs(where(k + 5)[0] - v) for v in where(k)) > 1 for k in range(5)) and all(abs(a / b - 1) < 0.1 for a, b in zip(far, i["copies"]["distance"])) and max(i["copies"]["distance"]) <= 0.08 and all(S.margin(S.World(seed), i["truths"][where(k + 5)[0]], th[where(k + 5)[0]]) >= 0.2 for k in range(5)))
        moved = [np.abs(th[where(k + 5)[0]] - th[where(k)[0]]).max() for k in range(5)]
        ok(f"... with a theta that is new, {min(moved):.2f} or more away in a coordinate; c {i['copies']['c']}", min(moved) >= 0.3 and near(moved, i["copies"]["moved"], 1e-12) and min(i["copies"]["c"]) >= 0.3 and i["drawn"]["bases"] == 5 + i["drawn"]["refused"])


def t_refused():
    """A base level without a good copy is drawn again and counted."""
    keep, asked, w = (S.mask, S.margin), [], S.World(33002)

    def poor(world, old, th, taken, drawn):
        asked.append(th)
        n = len(asked)
        copy_ = SimpleNamespace(c=0.2 if n == 2 else 0.5, delta=lambda X_, u: np.zeros(len(X_)))
        return None if n == 1 else (np.full(5, 0.3) + 0.4 * n / 10, copy_, 0.05)

    def blurred(world, truth, th, starts=()):
        seen.append(th)
        return 0.19 if len(seen) == 2 else 0.21
    S.mask, S.margin, seen = poor, blurred, []
    try:
        drawn = dict.fromkeys(S.DRAWN, 0)
        regimes, _ = S.masked(w, TRUE_RNG(4), drawn)
        ok(f"none, c too small: two refusals; a base level with a gap of 19 %: another ({drawn})", drawn["refused"] == 2 and drawn["unidentified"] == 1 and drawn["bases"] == 7 == len(asked) and drawn["sound"] == 8 == len(seen) and drawn["levels"] >= 8)
        ok("... and the refused levels are not in the stream", all((v[1] != a).any() for v in regimes for a in (*asked[:2], seen[1])))
        for cell, each in (("A", 1), ("B", 3)):
            seen, drawn = [], dict.fromkeys(S.DRAWN, 0)
            regimes = S.returning(cell, w, TRUE_RNG(4), drawn)
            ok(f"{cell}: the same, asked for {each} error function(s) of a level ({drawn})", drawn["unidentified"] == 1 and drawn["sound"] == 6 and len(seen) == 5 * each + (1 if cell == "A" else 2) and all((v[1] != seen[1 if cell == "A" else 0]).any() for v in regimes))
    finally:
        S.mask, S.margin = keep


def t_margin():
    """Development 33002: a copy that passed the check of one coordinate at a time although a basin 1.8 in another coordinate, all five refitted, fits within 1.8 %."""
    w, th, u = S.World(33002), np.array([0.3930, 0.6566, 0.2673, 1.4231, 1.3993]), np.array([0.4050, 2.5044, 0.3811, 1.3855, 1.4124])
    t, x, keep, rivals = w.version(0), TRUE_RNG(5).random((200000, 8)), S.minima, S.minima(w.fam, w.base.X[:S5.COARSE], w.version(0)(w.base.X[:S5.COARSE], th))
    k = S.Masked(w, t, th, u, 0.5)
    ok(f"the gap is {S.margin(w, k, u):.4f}, and the older check is content; from the other basins as starts the same", k.sound(u) and abs(S.margin(w, k, u) - 0.018) < 0.002 and near(S.margin(w, k, u, [th]), S.margin(w, k, u), 1e-4))
    ok("with c = 0.4 theta is identified, and so is the base level", S.margin(w, S.Masked(w, t, th, u, 0.4), u) > 0.2 and S.margin(w, t, th) > 0.2)
    away = next((m, v) for m, v in rivals if np.abs(v - u).max() < 0.02)

    def ask(*some) -> tuple:
        drawn = dict.fromkeys(S.DRAWN, 0)
        S.minima = lambda fam, X_, z: [rivals[0], *some]
        try:
            return S.mask(w, t, th, [], drawn), drawn["unidentified copies"]
        finally:
            S.minima = keep
    gone, n = ask(away)
    ok(f"no copy there: c = 0.5 is not identified, c = 0.4 is too far ({n})", gone is None and n == 1)
    th = np.array([2.56, 0.93, 0.78, 2.66, 2.65])         # a base level with two possible copies, the farther one first in the search
    rivals = S.minima(w.fam, w.base.X[:S5.COARSE], t(w.base.X[:S5.COARSE], th))
    far = lambda r: float(((r[1](x, r[0]) - t(x, th)) ** 2).mean())
    got, (best, n) = [r for v in rivals[1:9] for r in [ask(v)[0]] if r], ask(*rivals[1:9])
    ok(f"of the copies {', '.join(f'{far(r):.4f}' for r in got)} away the closest, {best[2]:.4f}", len(got) == 2 and far(got[1]) < far(got[0]) - 0.005 and n == 0 and best[2] == got[1][2] and all(abs(far(r) / r[2] - 1) < 0.01 for r in got))
    th = np.array([0.3930, 0.6566, 0.2673, 1.4231, 1.3993])
    c = S.Masked(w, t, th, u, 0.6)
    ok("the distance is that of the two constructed curves", (S.common().shape == (16384, 8)) and abs(float(((c(S.common(), u) - t(S.common(), th)) ** 2).mean()) / float(((c(x, u) - t(x, th)) ** 2).mean()) - 1) < 0.01)


def t_audit():
    """v5.31's audit sees every error function apart: a regime with a wrong theta is found."""
    st = S.make(S.Unit("B", 33000))
    a = S.audit(st)
    ok(f"nothing better far away in {100 * (1 - a['ambiguous']):.0f} % of the batches; mean square {a['square']:.3f}", a["ambiguous"] == 0.0 and 0.03 < a["square"] < 0.2 and a["drawn"]["levels"] >= 5)
    truths = [*st.info["truths"]]
    truths[7] = lambda X_, th, f=truths[7], away=st.theta[0]: f(X_, away) if (th != away).any() else f(X_, th)
    b = S.audit(replace(st, info=dict(st.info, truths=truths)))
    ok(f"the response of another theta in regime 7 of 15: {b['ambiguous']:.4f} of the batches", abs(b["ambiguous"] - 1 / 15) < 1e-12 and b["gain"] > 0.3)


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        for f, text in {"a/ours_B_33150.json": "{}", "b/x.py": "seed = 33288", "c/y.json": '{"unit": ["D", 33205]}', "d/n.md": "stream seeds 33200 to 33223", "e/z.py": "seed = 33000; n = 33300", "figs/recall/s32/q.json": '{"seed": 33100}',
                        "figs/recall/s31/ours_33101.json": "{}", "own/ours_33100.json": "{}"}.items():
            Path(d, f).parent.mkdir(parents=True, exist_ok=True)
            Path(d, f).write_text(text)
        r = U.used(d, ("own",))
        ok("a name, code and a record are found, a note is named, other numbers are not; of s31 and s32 only the names are read",
           sorted(v.split(":")[0] for v in r["used"]) == ["a/ours_B_33150.json", "b/x.py", "c/y.json", "figs/recall/s31/ours_33101.json"] and [v.split(":")[0] for v in r["named"]] == ["d/n.md"])


# ------------------------------------------------------------------------------------------------------------ scores and readings
SEG, MASKED, ONE, EACH = [(0, 4, 0), (4, 4, 1), (8, 4, 0), (12, 4, 5), (16, 4, 1)], [5], [0, 0, 0, 5, 0], [1, 2, 3, 4, 5]


def made(now: dict, before: dict, closures, error: dict = {}, T: int = 20) -> F.Run:
    a, b, e = np.zeros((T, 5)), np.zeros((T, 5)), np.zeros((T, 2))
    for v, of in ((a, now), (b, before), (e, error)):
        for t, row in of.items():
            v[t, :len(row)] = row
    return F.Run(None, np.zeros(T), np.full(T, 0.1), [[c[3] for c in closures if c[0] < t] for t in range(T)], a, b, None, e, [F.Closure(*c) for c in closures], 0, [], {}, 0.0)


def t_scores():
    ok("opening, first, return, masked", C.kinds(SEG, MASKED) == ["opening", "first", "return", "masked", "return"] and C.kinds(SEG, []) == ["opening", "first", "return", "first", "return"])
    s = C.sets(SEG, MASKED)
    ok("the batches of every score", s["RET"] == [8, 9, 16, 17] and s["MASK"] == [12, 13] and s["MASK10"] == [12, 13, 14, 15] and s["MASK3"] == [14, 15] and s["FIRST"] == [4, 5] and s["REV"] == [9, 10, 11, 17, 18, 19] and s["MREV"] == [13, 14, 15] and s["ALL"] == [*range(20)])
    truth = np.repeat([[0.5, 0.5], [1.4, 1.4], [0.5, 0.5], [2.2, 2.2], [1.4, 1.4]], 4, 0)
    e = np.zeros((20, 1))
    e[[8, 9]], e[4], e[12], e[15] = 0.3, 0.5, 0.7, 0.2
    got, two = C.errors([truth + e, truth - 2 * e], truth, SEG, MASKED), 2.5
    want = dict(RET=0.18 / 4, FIRST=0.25 / 2, MASK=0.49 / 2, MASK10=0.53 / 4, MASK3=0.04 / 2, ALL=(0.18 + 0.25 + 0.53) / 20)
    ok("RMSE over these batches, the squared errors of the repetitions averaged", all(abs(got[k] - math.sqrt(two * v)) < 1e-12 for k, v in want.items()))
    square = [None, *(0.01 * t for t in range(1, 20))]
    r = C.responses(square, SEG, MASKED)
    ok("responses: root of the mean square; batch 0 has none", abs(r["REV"] - math.sqrt(0.01 * 84 / 6)) < 1e-12 and abs(r["MREV"] - math.sqrt(0.14)) < 1e-12 and abs(r["ALL"] - math.sqrt(0.1)) < 1e-12)
    ok("the error is back only with the same version", C.came_back(SEG, ONE) == [False, False, True, False, True] and C.came_back(SEG, EACH) == [False] * 5)
    # state 0 = level 0, state 1 = level 1, recorded after batches 5 and 9
    run = made({4: [0.8], 8: [0.1, 0.6, 0.2], 9: [0.0, 0.05, 0.05], 12: [0.2, 0.0, 0.7], 13: [0.0, 0.0, 0.05], 16: [0.1, 0.2, 0.6], 17: [0.0, 0.0, 0.1]}, {5: [0.7], 9: [0.1, 0.5, 0.2], 13: [0.3, 0.0, 0.4], 17: [0.1, 0.1, 0.7]},
               [(5, 0, 3, 0), (7, 4, 7, 1)], {8: [0.55], 9: [0.02, 0.5], 12: [0.65], 13: [0.01, 0.3], 16: [0.6], 17: [0.05, 0.7]})
    ask = lambda names, says, versions=ONE: C.probabilities(run, truth, truth, SEG, MASKED, versions, 3.0, names, says)
    p = ask(True, True)
    ok("false returns: more than half after the second batch, the kind beside it; 0.45 at the masked regime is none", p["label"] == [["first", False], ["masked", False]])
    more = C.probabilities(run._replace(before=run.before + np.eye(20)[13][:, None] * np.eye(5)[1] * 0.1), truth, truth, SEG, MASKED, ONE, 3.0, True, True)
    ok("... 0.55 is one", more["label"] == [["first", False], ["masked", True]])
    row = {r[0] + str(i): r[1:] for i, r in enumerate(p["changes"])}
    ok("right, wrong, new, error at a true change, after the first and the second batch", [*row] == ["first0", "return1", "masked2", "return3"] and near(row["return1"], [[0.6, 0.2, 0.1, 0.55], [0.55, 0.25, 0.1, 0.52]], 1e-12)
       and near(row["masked2"], [[0.0, 0.7, 0.2, 0.65], [0.0, 0.45, 0.3, 0.31]], 1e-12) and near(row["return3"], [[0.6, 0.2, 0.1, 0.6], [0.8, 0.1, 0.1, 0.75]], 1e-12))
    late = made({8: [0.1, 0.6], 9: [0.1, 0.0, 0.3]}, {9: [0.1, 0.4]}, [(5, 0, 3, 0), (8, 4, 7, 0), (8, 0, 3, 1)])
    ok("a state keeps the level it had when the regime was born: state 0 is level 0 in batch 8 and, after a closure, level 1 in batch 9", near(C.probabilities(late, truth, truth, SEG, MASKED, ONE, 3.0, True, True)["changes"][1][1:], [[0.6, 0.0, 0.1, 0.0], [0.7, 0.0, 0.2, 0.0]], 1e-12))
    b = np.array(p["error_bins"])
    ok("the error's probability: every batch but the first; true at the two returns", b[:, 0].sum() == 19 and b[:, 2].sum() == 2 and b[6].tolist() == [2, 1.25, 1] and b[5].tolist() == [1, 0.55, 1])
    ok("... with a new error at every visit it is never true", np.array(ask(True, True, EACH)["error_bins"])[:, 2].sum() == 0)
    which = (0.2 ** 2 + 0.2 ** 2) + (0.1 ** 2 + 0.1 ** 2 + 0.4 ** 2 + 0.2 ** 2) + (0.1 ** 2 + 2 * 0.05 ** 2) + (0.1 ** 2 + 0.8 ** 2 + 0.7 ** 2) + 2 * 0.05 ** 2 + (0.1 ** 2 + 0.1 ** 2 + 0.4 ** 2 + 0.2 ** 2) + 2 * 0.1 ** 2
    ok("v5.32's origin score, a masked regime being a new level", abs(p["which"] - which / 4) < 1e-12)
    ok("\"return to state k\": one entry per state in the archive and batch, zeros too", np.array(p["return_bins"])[:, 0].sum() == 26 and np.array(p["return_bins"])[0, 0] >= 14)
    q, z = ask(True, False), ask(False, False)
    ok("an arm gets no number for what it does not say", q["error_bins"] is None and q["changes"][0][1][3] is None and q["which"] == p["which"] and all(z[k] is None for k in ("which", "label", "changes", "return_bins", "error_bins")) and z["brier"] == p["brier"])


BE, WO, UN, WI, NO, IN, OUT = X.BETTER, X.WORSE, X.UNDECIDED, X.WITHHELD, X.NOTHING, X.WITHIN, X.BEYOND
FINE = {k: IN if v[4] else UN for k, v in X.CONTRASTS.items()} | {"Q1": BE, "Q1 all": BE, "Q2a": WO, "Q2b": BE}
SAID = {"theta B": WO, "both B": IN, "both A": IN}


def t_readings():
    g = X.ratio([0.5, 0.6, 0.5, 0.45], [1.0, 1.1, 1.0, 1.0])
    ok("the first arm's errors over the second's: smaller is BETTER", g["ratio"] < 0.6 and X.direction(g) == BE and X.direction(X.ratio([1.0, 1.1, 1.0, 1.0], [0.5, 0.6, 0.5, 0.45])) == WO)
    u, tight, wide = X.ratio([1.0, 1.2, 0.8, 1.1], [1.0] * 4), dict(high=1.04, low=0.9), dict(high=1.06, low=1.01)
    ok("the same word with large runs, else WITHHELD", X.word(g, g) == BE and X.word(g, u) == WI and X.word(u, g) == WI and X.word(u, u) == UN and X.word(g) == BE)
    ok("a limit: the same side of it, else WITHHELD", X.word(tight, tight, 1.05) == IN and X.word(wide, wide, 1.05) == OUT and X.word(tight, wide, 1.05) == X.word(wide, tight, 1.05) == WI and X.word(wide, wide, 1.10) == IN and X.word(dict(high=1.05), dict(high=1.05), 1.05) == IN)
    ok("no numbers, no reading", X.word(X.ratio([], []), X.ratio([], [])) == NO and X.word(X.ratio([], []), X.ratio([], []), 1.05) == NO)
    th, re, bo = ("theta", "reset"), ("response", "theta"), ("both", "theta")
    ok("the contrasts are the specification's", X.CONTRASTS == {
        "Q1": ("Q1", th, "B", "RET", None), "Q1 all": ("Q1", th, "B", "ALL", None), "Q2a": ("Q2(a)", re, "B", "RET", None), "Q2a limit": ("Q2(a)", re, "B", "RET", 1.10), "Q2a A": ("Q2(a)", re, "A", "RET", None), "Q2b": ("Q2(b)", bo, "A", "RET", None), "Q2b RET B": ("Q2(b)", bo, "B", "RET", 1.10),
        "Q2b MASK D": ("Q2(b)", bo, "D", "MASK", 1.05), "Q2b ALL A": ("Q2(b)", bo, "A", "ALL", 1.05), "Q2b ALL B": ("Q2(b)", bo, "B", "ALL", 1.05), "Q2b ALL D": ("Q2(b)", bo, "D", "ALL", 1.05), "Q3 theta MASK": ("Q3", th, "D", "MASK", None),
        "Q3 theta MASK10": ("Q3", th, "D", "MASK10", None), "Q3 both MASK": ("Q3", ("both", "reset"), "D", "MASK", None), "Q3 both MASK10": ("Q3", ("both", "reset"), "D", "MASK10", None), "Q3 protects MASK": ("Q3", bo, "D", "MASK", None),
        "Q3 protects MASK10": ("Q3", bo, "D", "MASK10", None)} and X.RESPONSES == {"theta B": ("B", "REV", ("theta", "recall"), ("theta", "own"), None), "both B": ("B", "REV", ("both", "recall"), ("both", "own"), 1.05), "both A": ("A", "REV", ("both", "recall"), ("theta", "recall"), 1.05)})
    ask, words = lambda q, r=SAID, **w: X.answers({**FINE, **{k.replace("_", " "): v for k, v in w.items()}}, r)[q], (BE, WO, UN, WI, NO)
    q1 = {(a, b): ask("Q1", Q1=a, Q1_all=b) for a, b in itertools.product(words, repeat=2)}
    ok("Q1: SUPPORTED if and only if BETTER on returns in B, all batches of B in the same text", all((v[0] == "SUPPORTED") == (a == BE) and "over all batches of B" in v[1] and ("may NOT claim" in v[1] and "when the error returns too" in v[1]) == (a != BE) for (a, _), v in q1.items())
       and "it is WORSE" in q1[BE, WO][1] and "is undecided" in q1[BE, UN][1])
    ok("... a withheld one is WITHHELD, not NOT SUPPORTED", q1[WI, BE][0] == WI and "disagree" in q1[WI, BE][1] and "undecided" not in q1[WI, BE][1])
    qa = {(a, b, c): ask("Q2(a)", Q2a_A=a, Q2a=b, Q2a_limit=c) for a, b, c in itertools.product(words, words, (IN, OUT, WI, NO))}
    ok("Q2(a): WORSE in B is the wrong evidence", all(("WRONG EVIDENCE" in v[0]) == (b == WO) for (_, b, _), v in qa.items()))
    ok("... enough only if BETTER in A and within 1.10 in B", all(("ENOUGH" in v[0]) == ("was enough" in v[1]) == (a == BE and b in (BE, UN) and c == IN) for (a, b, c), v in qa.items()))
    ok("... undecided beyond 1.10: \"B undecided\"; withheld says nothing", all((v[0] == "B UNDECIDED") == (b in (BE, UN) and c == OUT) for (_, b, c), v in qa.items()) and all(v[0] == WI for (_, b, c), v in qa.items() if b != WO and WI in (b, c)) and all(v[0] == NO for (_, b, c), v in qa.items() if b != WO and WI not in (b, c) and NO in (b, c)))
    ok("... and never without the cut and the iHMM", all("WHETHER" in v[1] and "no statement about an iHMM" in v[1] for v in qa.values()))
    limits = ["Q2b_RET_B", "Q2b_MASK_D", "Q2b_ALL_A", "Q2b_ALL_B", "Q2b_ALL_D"]
    ok("Q2(b): `both` needs BETTER in A", all((ask("Q2(b)", Q2b=a)[0] == "RECOMMENDED: both") == (a == BE) for a in words))
    ok("... and every limit, a withheld one counting against it", all(ask("Q2(b)", **{k: v})[0] == "RECOMMENDED: theta" and ("beyond the limit" in ask("Q2(b)", **{k: v})[1]) == (v == OUT) for k in limits for v in (OUT, WI, NO)))
    q3 = {(a, b, c, d): ask("Q3", Q3_theta_MASK=a, Q3_theta_MASK10=b, Q3_both_MASK=c, Q3_protects_MASK=d) for a, b, c, d in itertools.product(words, repeat=4)}
    ok("Q3: one WORSE is HARM", all(v[0].startswith("HARM") and not v[0].startswith("HARM NOT") if WO in k[:3] else not v[0].startswith("HARM,") and v[0] != "HARM" for k, v in q3.items()))
    ok("... withheld is no all-clear, and a part without a reading is not called withheld", all(v[0].startswith(WI) for k, v in q3.items() if WO not in k[:3] and WI in k[:3]) and all(v[0].startswith("A PART HAS NO READING") for k, v in q3.items() if WO not in k[:3] and WI not in k[:3] and NO in k[:3])
       and "there is no reading" in q3[NO, UN, WI, UN][1] and q3[NO, UN, WI, UN][1].count("disagree") == 1 and q3[UN, BE, UN, UN][0] == "HARM NOT SHOWN")
    ok("... PROTECTS if and only if both / theta is BETTER", all(("PROTECTS" in v[0]) == ("PROTECTS in" in v[1]) == (k[3] == BE) for k, v in q3.items()) and "PROTECTS" in ask("Q3", Q3_protects_MASK10=BE)[0])
    a, b = q3[WO, UN, UN, UN][1].split("`theta` in ")[0], ask("Q3", Q3_theta_MASK10=WO, Q3_theta_MASK=WI)[1]
    ok("... the window is named, and of a withheld one nothing is said", "HARMS theta in the first two batches" in a and "HARMS theta in the average over the ten batches" in b and "`theta`: in the first two batches of masked regimes ordinary and large runs disagree, so nothing is said" in b)
    every = [X.answers({**{k: WI for k in FINE}}, SAID)[q] for q in ("Q1", "Q2(a)", "Q2(b)", "Q3")]
    ok("everything withheld: no text says no harm, no difference, not shown", not any(w in v[1].lower() for v in every for w in ("no harm", "no difference", "not shown", "not harm", "undecided")) and [v[0] for v in every] == [WI, WI, "RECOMMENDED: theta", WI])
    ok("Q4: theta's loan WORSE, both's within the limit in B and in A", all((ask("Q4", {"theta B": a, "both B": b, "both A": c})[0] == "SUPPORTED") == ((a, b, c) == (WO, IN, IN)) for a in words for b in (IN, OUT, NO) for c in (IN, OUT, NO)) and all(v in ask("Q4")[1] for v in ("no large runs", "inside each arm", "not run as an arm of its own")))
    ok("Q1 speaks of borrowing, not of recognition", "benefit of borrowing in theta" in ask("Q1")[1] and "recogni" not in ask("Q1")[1].lower())


# ------------------------------------------------------------------------------------------------------------ report and runner
SIZE = {("B", "reset"): 4.0, ("A", "reset"): 3.0, ("D", "reset"): 1.0, ("B", "response"): 4.0, ("A", "both"): 0.7, ("D", "theta"): 1.5, ("D", "response"): 1.5, ("D", "both"): 1.5}          # of the errors, against 1
LOAN = {("B", "theta", "recall"): 1.5}


def records(out, noisy: float = 1.0) -> dict:
    """A folder with made-up records of a development launch."""
    m = dict(V.basis({"streams": "4"}, False), commit="0" * 40, beside={})
    V.write_json(Path(out) / "manifest.json", m)
    for name, u in V.jobs("ours", m["plan"]).items():
        r, truth = TRUE_RNG([u.seed, ord(u.cell)]), np.repeat([[0.5 * o + 0.3] for _, _, o in SEG], 4, 0)
        masked, versions = (MASKED, ONE) if u.cell == "D" else ([], EACH if u.cell == "B" else [0] * 5)
        st = SimpleNamespace(theta=truth, info=dict(segments=SEG, masked=masked, versions=versions, clean=np.zeros((20, 3))))
        noise = 0.1 * np.exp(0.02 * r.standard_normal((20, 1)))

        def one(arm: str, fore: bool, factor: float = 1.0) -> dict:
            pred = {k: np.full((20, 3), 0.3 * LOAN.get((u.cell, arm, k), 1.0)) * np.exp(0.01 * r.standard_normal((20, 1))) for k in A.KEPT} if fore else {}
            run = made({4: [0.8], 8: [0.1, 0.8], 12: [0.1, 0.0, 0.8]}, {5: [0.8], 13: [0.1, 0.0, 0.8]}, [(5, 0, 3, 0), (7, 4, 7, 1)], {8: [0.7]})
            return A.of_run(run._replace(mean=truth + factor * SIZE.get((u.cell, arm), 1.0) * noise * np.exp(0.01 * r.standard_normal((20, 1))), pred=pred), arm, st)
        rec = dict(unit=list(u), digest=u.name, truth=truth.tolist(), segments=[list(v) for v in SEG], masked=masked, versions=versions, runs={a: [one(a, a in E.RULES), one(a, False)] for a in A.ARMS},
                   large={a: [one(a, False, noisy if (u.cell, a) in (("B", "theta"), ("D", "both")) else 1.0)] * 2 for a in A.MANY},
                   audit=dict(ambiguous=0.0, gain=0.0, square=0.1, additive=0.9, drawn=dict(levels=9, sound=8, unidentified=1, bases=7 if u.cell == "D" else 0, refused=2 if u.cell == "D" else 0, **{"unidentified copies": int(u.cell == "D")}), copies=dict(distance=[0.05], c=[0.5], moved=[1.5], square=[0.03]) if u.cell == "D" else {}))
        V.write_json(Path(out) / f"{name}.json", dict(rec, name=name, manifest=m["key"], version=V.VERSION, job_seconds=1.0))
    return m


def t_report():
    with tempfile.TemporaryDirectory() as d:
        r = T.make(d, records(d), {"tools/recall_apart/report.py": "x"})
        md, q, a = r["markdown"], {v["name"]: v for v in r["questions"]}, r["answers"]
        ok("the ratios have the arm named first on top", abs(q["Q1"]["ordinary"]["ratio"] - 0.25) < 0.02 and abs(q["Q2a"]["large"]["ratio"] - 4.0) < 0.3 and abs(q["theta B"]["ordinary"]["ratio"] - 1.5) < 0.05 and q["theta B"]["large"] is None)
        ok("the answers are the rules'", a["Q1"][0] == "SUPPORTED" and "WRONG EVIDENCE" in a["Q2(a)"][0] and a["Q2(b)"][0] == "RECOMMENDED: both" and a["Q3"][0] == "HARM" and a["Q4"][0] == "SUPPORTED")
        ok("all five stand in the text, with W, the worst case and what may not be said", all(w in md for w in ("| Q1 |", "| Q2(a) |", "| Q2(b) |", "| Q3 |", "| Q4 |", "W: a word", "WORST CASE by construction", "What may not be said", "Changed since the launch", "owner's decision")))
        ok("the numbers beside Q1 and Q4", "`theta` 0.40 and 0.00" in a["Q1"][1] and "RIGHT level" in md and "in B `theta` 0.4" in a["Q4"][1])
        ok("the refused levels are counted, both kinds", "of 28 base levels that passed both checks, 8 were refused" in md and "4 of them had only copies" in md and "D 32, 4" in md and r["streams"]["D"]["drawn"]["refused"] == 8)
        ok("false returns at masked regimes, new ones apart", r["origins"]["D"]["both"]["false"] == {"first": [0, 8], "masked": [8, 8]} and r["origins"]["A"]["both"]["false"]["masked"] == [0, 0] and "100 % (8 of 8)" in md)
        zeros = r["origins"]["A"]["theta"]["return_bins"][0]
        ok(f"the table of \"return to k\" with its zeros ({int(zeros[0])} entries in the first bin)", "zeros too" in md and zeros[0] > 100 and f"({int(zeros[0])})" in md)
        ok("nothing for what an arm does not say", r["origins"]["A"]["theta"]["error_bins"] is None and r["origins"]["A"]["reset"]["which"] is None and "does not say" in md)
        ok("the error's probability is judged by the version: at the return of A, never in B", [np.array(r["origins"][c]["both"]["error_bins"])[7].tolist()[2] for c in "AB"] == [8, 0])
        man = V.read_json(f"{d}/manifest.json")
        f = Path(d) / "ours_B_33001.json"
        old = f.read_text()
        f.write_text(old.replace('"digest": "B_33001"', '"digest": "B_33000"'))
        ok("the same stream twice is refused", refused(lambda: T.gather(Path(d), man), "same stream"))
        f.write_text(old.replace(man["key"], "0" * 64))
        ok("a record of another launch is refused", refused(lambda: T.gather(Path(d), man), "not that job"))
    with tempfile.TemporaryDirectory() as d:
        a = T.make(d, records(d, 5.0), {})["answers"]
        ok("large runs that say otherwise: Q1 is WITHHELD, `both` is not recommended", a["Q1"][0] == WI and a["Q2(b)"][0] == "RECOMMENDED: theta" and "no word: masked regimes in D" in a["Q2(b)"][1] and a["Q3"][0] == "HARM")


def launcher(out, dev: str, **more) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V533_DEV=dev, BRPC_V533_OUT=str(out), BRPC_V533_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}", **more)
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    """The launcher from the manifest to the report on 12 batches of one development stream; resuming; a failed job; what is refused."""
    V.precheck()
    ok("the study is 78 jobs and the report, and takes no settings", (lambda p: len(V.jobs("ours", p)) == 78 and p["large"] == 1 and not p["batches"])(V.launch({}, True)) and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s32/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has every file that makes a record, and none that only reads them",         # in a copy of faults_v533.py the other packages are links
       all((V.ROOT / f).is_file() for f in (*V.RUNS, *V.SUMMARY, *V.USED)) and ("tools/recall_prior/filters.py" in V.USED or (V.ROOT / "tools/recall_prior").is_symlink()) and {*V.RUNS, *V.USED} <= code and not {*V.SUMMARY} & code
       and {f.name for f in (V.ROOT / "tools/recall_apart").glob("*.py")} == {Path(f).name for f in (*V.RUNS, *V.SUMMARY)} | {"test_v533.py", "faults_v533.py"})
    with tempfile.TemporaryDirectory() as d:
        dev = "--streams 1 --cells A --batches 12 --large 0"
        name = "ours_A_33000"
        Path(d, f"{name}.json").mkdir()                  # the record cannot be written
        r = launcher(d, dev)
        log = Path(d, "s33_v533_run.log").read_text()
        ok("a failed job ends the launcher with 1, and there is no report", r.returncode == 1 and f"DONE {name} rc=1" in log and f"MISSING {name}" in log and not Path(d, "report.json").exists())
        Path(d, f"{name}.json").rmdir()
        r = launcher(d, dev)
        log = Path(d, "s33_v533_run.log").read_text()
        ok("the same command resumes: records, report, exit code 0", r.returncode == 0 and Path(d, "report.md").is_file() and log.count(f"DONE {name} rc=0") == 1 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        made_at = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == made_at)
        ok("other settings are refused in the same folder", (lambda r: r.returncode == 1 and "other runs" in r.stderr)(launcher(d, dev.replace("12", "13"))))
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_apart/evidence.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        ok("changed code is refused", refused(lambda: V.read_manifest(d, False), "changed since the launch", "tools/recall_apart/evidence.py"))


TESTS = [t_ratio, t_bracket, t_far, t_mix, t_errors, t_same, t_cut, t_grid, t_tries, t_carried, t_returns, t_forecast, t_look, t_repetitions, t_streams, t_refused, t_margin, t_audit, t_unused, t_scores, t_readings, t_report, t_launch]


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
