"""Checks of v5.29 (docs/notes/v529_spec.md).  Run from the repository root:

    python -m tools.recall_borrow.test_v529 [t_look ...]

On the old redraws, or parts of them, alone.  No check can build a new one: streams.make refuses them while CHECKS is set, and here the builder below it, dim_real.make_real_stream, is replaced by one that refuses
their numbers (watched), so that it holds with streams.py broken too; at the end nobody may have asked it.  Records of the study's shape are made up (invented).  faults_v529.py puts faults into a copy of the
package and expects these checks to fail."""
from __future__ import annotations

import contextlib
import copy
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.stats import norm, truncnorm

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as DR
from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_compare import streams as S0
from tools.recall_memory import kernel as K
from tools.recall_memory import streams as MS
from tools.recall_static import filters as F

from . import arms as A
from . import choice as CH
from . import discrepancy as D
from . import laws as L
from . import readings as X
from . import report as T
from . import run_v529 as V
from . import streams as S

E1, E2 = "E 52100", "E 52120"
KERNEL = K.Kernel(0.96, 0.0144)
STUDY, ASKED, BUILDER = range(4300, 4342), [], DR.make_real_stream          # written out: not what streams.py says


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
def whole(kind: str = "R4"):
    return S.make(S.Unit(kind, 1080, 400, 400), False)


@lru_cache(None)
def old(batches: int = 60, kind: str = "R4"):
    """The first batches of an old redraw."""
    st = copy.copy(whole(kind))
    st.batches, st.segments = st.batches[:batches], [dict(s, len=min(s["len"], batches - s["tau"])) for s in st.segments if s["tau"] < batches]
    return st


@lru_cache(None)
def emulators(*names):
    import torch
    torch.set_num_threads(1)
    return V.V.loaded(dict(source=V.V28.source()), list(names))


@lru_cache(None)
def ours(batches: int = 60, name: str = "A", kind: str = "R4") -> dict:
    return A.ours(old(batches, kind), name, *emulators(name), KERNEL)


@lru_cache(None)
def kept(batches: int = 60, memory: float = 0.5) -> tuple:
    """(what laws.keep gives on an old redraw under A, table, the shared part of our filters)."""
    v = S.seen(old(batches))
    sh = O.Ours(v, emulators("A")[0]).sh
    k = L.keep(F.Plant(sh, "A", None), batches, PF.key(v.part, v.seed, v.split, v.repetition), F.Settings(memory=memory))
    p = MS.plant()
    return k, np.concatenate([emulators("A")[0].at(p.x[i:i + 200], sh.points)["A"] for i in range(0, 1200, 200)], 1).astype(float), sh


rows_of = lambda st: [np.asarray(b["rows"], int) for b in st.batches]


@contextlib.contextmanager
def altered(st, cut: int):
    """The stream with other responses in every batch from `cut` on, in the plant's rows wherever they are read."""
    late = np.concatenate(rows_of(st)[cut:])
    p, frame, keep = MS.plant(), DR.plant_frame, (MS.plant, CH.plant, DR.plant_frame)
    raw = p.raw.copy()
    raw[late] = np.round(raw[late][::-1] * 1.7 + 50000.0)
    other = SimpleNamespace(**dict(vars(p), raw=raw, y=DR.emulator().y_s(raw)))
    new = copy.copy(st)
    new.batches = [b if t < cut else dict(b, y=other.y[np.asarray(b["rows"], int)]) for t, b in enumerate(st.batches)]
    MS.plant = CH.plant = lambda: other
    DR.plant_frame = lambda mode: frame(mode) if mode != 1 else frame(1).assign(NetRevenue=raw)
    try:
        yield new
    finally:
        MS.plant, CH.plant, DR.plant_frame = keep


# ------------------------------------------------------------------------------------------------------------ what the filter leaves
def t_laws():
    k, table, sh = kept()
    v = S.seen(old())
    r = F.run(F.Plant(sh, "A", None), 60, PF.key(v.part, v.seed, v.split, v.repetition), F.Settings())
    ok("the filter with its laws kept is v5.28's, bit for bit", all(same(getattr(k.run, f), getattr(r, f)) for f in ("mean", "lz")) and k.run.stored == r.stored and len(r.stored) >= 3)
    minutes = 1.0 + 29.0 / F.BOX * L.points()
    law = [sum(b.values()) for b in k.births]
    ok("... every batch's law on the points has mass 1 and the filter's mean", max(abs(x.sum() - 1) for x in law) < 1e-9 and max(abs(float(x @ minutes) - m) for x, m in zip(law, r.mean)) < 1e-6)
    ok("... no birth later than the batch, and births at the first batch alone after it", all(max(b) <= t for t, b in enumerate(k.births)) and [*k.births[0]] == [0])
    g = np.random.default_rng(1)
    th, w = g.uniform(0, F.BOX, 500), g.dirichlet(np.ones(500))
    x = MS.plant().x[:6]
    direct = w @ emulators("A")[0].at(x, np.interp(th, L.points(), sh.points))["A"].astype(float)
    ok("a law on the points gives the emulator's mean over its particles", np.abs(L.on_grid(th, w) @ table[:, :6] - direct).max() < 1e-3 * np.abs(direct).max() and abs(L.on_grid(np.array([0.0, F.BOX]), np.array([.3, .7]))[-1] - .7) < 1e-12)


def t_stores():
    """Rows and clouds of the closed regimes; a cloud that takes the place of others brings their rows."""
    k, *_ = kept(120)
    ok("one store per regime the filter stored, with that regime's rows last", [(s.after, s.regimes[-1]) for s in k.stores] == [(t, (a, b - 1)) for t, a, b in k.run.stored])
    born = [min((t for t, n in enumerate(k.served) if i in n), default=None) for i in range(len(k.stores))]
    ok("a store serves from the batch after the one that made it", all(b == s.after + 1 for b, s in zip(born, k.stores) if b is not None) and k.served[0] == ())
    ok("... and holds no batch from then on", all(z <= s.after for s in k.stores for _, z in s.regimes))
    cloud = lambda at: np.full((256, 1), at) + np.linspace(-.02, .02, 256)[:, None]
    a, b, a2, c = cloud(.5), cloud(1.5), cloud(.6), cloud(2.5)                       # a2 within SAME_REGIME of a: takes its place
    served = [[], [], [], [], [a], [a], [a], [a], [a, b], [a, b], [a, b], [a, b], [b, a2], [b, a2], [b, a2], [b, a2], [b, a2, c]]
    made, numbers = L.stores(served, [(3, 0, 4), (7, 4, 8), (11, 8, 12), (15, 12, 16)])
    ok("a cloud near an old one takes its rows over, the others do not", [s.regimes for s in made] == [((0, 3),), ((4, 7),), ((0, 3), (8, 11)), ((12, 15),)] and [s.after for s in made] == [3, 7, 11, 15])
    ok("... and serves in its place", numbers[7:9] == [(0,), (0, 1)] and numbers[12] == (1, 2) and numbers[16] == (1, 2, 3))
    q = F.Q * F.BOX
    by_hand = np.mean([truncnorm.pdf(L.points(), (0 - m) / q, (F.BOX - m) / q, loc=m, scale=q) for m in b[:, 0]], 0)
    ok("the density of a store is its cloud moved once by the filter's kernel", np.abs(made[1].density - by_hand).max() < 1e-9 * by_hand.max() and abs(np.trapezoid(by_hand, L.points()) - 1) < 1e-3)


def t_returned():
    """Which regime came back: against the average written out particle by particle."""
    k, *_ = kept()
    t = next(t for t in range(59, 0, -1) if len(k.served[max(k.births[t], key=lambda b: k.births[t][b].sum())]) >= 3)
    b = max(k.births[t], key=lambda b: k.births[t][b].sum())
    law, n = k.births[t][b], len(k.served[b])
    p = np.zeros(n)
    for i, w in enumerate(law / law.sum()):
        S_k = [k.stores[j].density[i] for j in k.served[b]]
        J = 0.5 / F.BOX + 0.5 * sum(S_k) / n
        p += [w * 0.5 / n * s / J for s in S_k]
    got = L.returned(k, b, law)
    ok("the probability of every store is the filter's own posterior", [*got] == [*k.served[b]] and np.abs(np.array([*got.values()]) - p).max() < 1e-12 and 0 < sum(p) < 1)
    ok("... the scale of the law does not matter", np.allclose([*L.returned(k, b, 7 * law).values()], p, atol=1e-12))
    first = next(iter(k.births[3]))
    ok("nothing stored: everything is new", L.returned(k, first, k.births[3][first]) == {})


# ------------------------------------------------------------------------------------------------------------ the forecasts
def by_hand(k, table, st, t: int, wrong: bool = False) -> tuple:
    """(recall, own) for batch t + 1, written out: every matrix inverted, the kernel and the copies by hand, one theta point at a time.  wrong: with the next store's rows."""
    p, rows = MS.plant(), rows_of(st)
    c = lambda a, b: np.array([[math.exp(-sum((u - v) ** 2 for u, v in zip(p.x[i], p.x[j])) / (2 * KERNEL.l ** 2)) for j in b] for i in a])
    new, mass = list(rows[t + 1]), {b: v.sum() for b, v in k.births[t].items()}
    big = {b: m for b, m in mass.items() if m > 0.01}
    recall, own = np.zeros(len(new)), np.zeros(len(new))

    def forecast(D, law):
        a = np.linalg.inv(c(D, D) + KERNEL.rho * np.eye(len(D))) @ c(D, new)
        return sum(w * (table[i, new] + a.T @ (p.y[D] - table[i, D])) for i, w in enumerate(law) if w > 0)
    for b, m in big.items():
        W, law = m / sum(big.values()), k.births[t][b] / mass[b]
        mine = [r for s in range(b, t + 1) for r in rows[s]]
        alone = forecast(mine, law)
        own += W * alone
        n, rest = len(k.served[b]), 1.0
        for at, j in enumerate(k.served[b]):
            S_all = sum(k.stores[q].density for q in k.served[b])
            P = float(np.sum(law * 0.5 / n * k.stores[j].density / (0.5 / F.BOX + 0.5 * S_all / n)))
            if P <= 0.001:
                continue
            j = k.served[b][(at + 1) % n] if wrong else j
            held = [r for first, last in k.stores[j].regimes for s in range(first, last + 1) for r in rows[s]]
            for one, two in ((46, 179), (179, 46)):
                if one in mine + new:
                    held = [r for r in held if r != two]
            if 46 in held and 179 in held:
                held.remove(max(46, 179, key=held.index))
            recall += W * P * forecast(held + mine, law)
            rest -= P
        recall += W * rest * alone
    return recall, own


def t_mixture():
    k, table, _ = kept()
    st, p = old(), MS.plant()
    rows, near, borrowed = rows_of(st), 0.0, 0
    f = D.forecasts(k, table, p.x, p.y, rows, KERNEL)
    for t in (5, 30, 41, 50, 58):
        at = slice(4 * t, 4 * t + 4)                                                 # batch t + 1 among the batches 1 ..
        recall, own = by_hand(k, table, st, t)
        near = max(near, np.abs(f["recall"][at] - recall).max(), np.abs(f["own"][at] - own).max(), np.abs(f["shifted"][at] - by_hand(k, table, st, t, True)[0]).max())
        borrowed += np.abs(recall - own).max() > 1e-3
    ok("recall, own and shifted are the mixtures written out by hand", near < 1e-8 and borrowed >= 2)
    t = 50
    law = sum(k.births[t].values())
    ok("simulator is the emulator under the theta law", np.abs(f["simulator"][4 * t:4 * t + 4] - law @ table[:, rows[t + 1]]).max() < 0.05)
    first = min(s.after for s in k.stores)
    ok("while nothing is stored recall, own and shifted are the same, bit for bit; later they are not", same(f["recall"][:4 * (first + 1)], f["own"][:4 * (first + 1)]) and same(f["shifted"][:4 * (first + 1)], f["own"][:4 * (first + 1)]) and not same(f["recall"], f["own"]))
    none, table, _ = kept(60, 0.0)
    g = D.forecasts(none, table, p.x, p.y, rows, KERNEL)
    ok("a filter without memory stores nothing and borrows nothing", not none.stores and same(g["recall"], g["own"]))


def small(regimes, served: tuple, birth: int, n: int = 1201) -> L.Kept:
    """A made-up Kept of a filter that is sure of its birth batch and of theta = 1.5 box units; every store sits there."""
    law = L.on_grid(np.array([1.5]), np.array([1.0]))
    peak = norm.pdf(L.points(), 1.5, 0.05)
    T = 12
    return L.Kept(None, [{min(birth, t): law} for t in range(T)], [L.Store(r, peak, 3) for r in regimes], [served if t >= birth else () for t in range(T)], 0.5)


def t_rows():
    """Which rows a forecast uses."""
    p, table = MS.plant(), np.zeros((1201, 1200))
    rows = [np.arange(100 + 4 * t, 104 + 4 * t) for t in range(12)]
    used, keep = [], D.gp
    D.gp = lambda x, d, r, new, k: used.append(list(d)) or keep(x, d, r, new, k)
    try:
        D.mixture(small([((0, 3),)], (0,), 6), table, p.x, p.y, rows, 8, rows[9], KERNEL)
        own, both = sorted(used, key=len)
        ok("own: the rows from the birth to today; recall: the store's rows before them", own == [*range(124, 136)] and both == [*range(100, 116), *own])
        ok("a store that holds rows of the running regime is refused", refused(lambda: D.mixture(small([((0, 6),)], (0,), 6), table, p.x, p.y, rows, 8, rows[9], KERNEL), "running regime"))
        rows[1], used[:] = np.array([104, 46, 106, 107]), []
        rows[9] = np.array([136, 179, 138, 139])
        D.mixture(small([((0, 3),)], (0,), 6), table, p.x, p.y, rows, 8, rows[9], KERNEL)
        ok("a borrowed copy of a row to forecast is dropped", 46 not in max(used, key=len) and len(max(used, key=len)) == 27)
        rows[1], rows[9], used[:] = np.array([104, 179, 46, 107]), np.arange(136, 140), []
        D.mixture(small([((0, 3),)], (0,), 6), table, p.x, p.y, rows, 8, rows[9], KERNEL)
        both = max(used, key=len)
        ok("both copies in the borrowed history, none near: the earlier one stays, alone", 179 in both and 46 not in both and len(both) == 15 + 12)
        ok("... whatever their order", D.history(np.array([1, 46, 2, 179]), np.array([5]), np.array([6])).tolist() == [1, 46, 2])
        ok("a filter without a birth batch of weight stops the run", refused(lambda: D.mixture(L.Kept(None, [{b: np.full(1201, 0.009 / 1201) for b in range(9)}] * 12, [], [()] * 12, 0.5), table, p.x, p.y, rows, 8, rows[9], KERNEL), "no birth batch"))
        rows[1] = np.arange(104, 108)
        rows[9] = np.array([136, 104, 138, 139])
        ok("a row that is used twice stops the run", refused(lambda: D.mixture(small([((0, 3),)], (0,), 6), table, p.x, p.y, rows, 8, rows[9], KERNEL), "used twice"))
        used.clear()
        rows = [np.arange(100 + 4 * t, 104 + 4 * t) for t in range(12)]
        seg = [dict(tau=0, len=3, reg=1, revisit=False), dict(tau=3, len=4, reg=2, revisit=False), dict(tau=7, len=5, reg=1, revisit=True)]
        D.told(small([], (), 0), table, p.x, p.y, rows, seg, KERNEL)
        ok("told: true boundaries and the earlier rows of the true level", used[8] == [*range(100, 112), *range(128, 136)] and used[4] == [*range(112, 120)] and len(used) == 11)
        rows[1], used[:] = np.array([104, 179, 46, 107]), []
        D.told(small([], (), 0), table, p.x, p.y, rows, seg, KERNEL)
        ok("... with the repeated observation once too", 179 in used[8] and 46 not in used[8] and len(used[8]) == 11 + 8)
    finally:
        D.gp = keep


def t_look():
    """Neither later responses nor labels change a forecast."""
    cut, base = 41, ours()
    with altered(old(), cut) as st:
        new = A.ours(st, "A", *emulators("A"), KERNEL)
    upto = 4 * cut                                                                    # the batches 1 .. cut: cut's own responses are other ones
    ok("other responses from batch 41 on: no forecast up to that of batch 41 changes, in no arm", all(same(new["forecasts"][a][:upto], base["forecasts"][a][:upto]) and not same(new["forecasts"][a], base["forecasts"][a]) for a in A.FORECASTS))
    ok("... nor an estimate of theta before it", all(same(new["theta"][a][:cut], base["theta"][a][:cut]) and not same(new["theta"][a], base["theta"][a]) for a in base["theta"]))
    st = copy.copy(old())
    st.batches = [dict(b, seg=0, reg=0) for b in st.batches]
    st.segments = [dict(st.segments[0], tau=7 * i, len=min(7, 60 - 7 * i), reg=i % 2, revisit=i > 1) for i in range(9)]
    keep, C.truth_minutes = C.truth_minutes, lambda st: np.full(len(st.batches), 9.0)
    try:
        new = A.ours(st, "A", *emulators("A"), KERNEL)
    finally:
        C.truth_minutes = keep
    ok("other boundaries, levels and true values: no number of an arm changes, only those of the reference", all(same(new["forecasts"][a], base["forecasts"][a]) for a in A.FORECASTS if a != "told") and not same(new["forecasts"]["told"], base["forecasts"]["told"]) and new["theta"] == base["theta"])


def t_arms():
    r, st = ours(), old()
    k, _, sh = kept()
    ok("the estimates of theta are those of v5.28's memory and static", same(r["theta"]["memory"], k.run.mean) and same(r["theta"]["static"], kept(60, 0.0)[0].run.mean) and A.OURS == {"memory": F.Settings(), "static": F.Settings(memory=0.0)})
    ok("... and of its grid", same(r["theta"]["memory grid"], F.grid(sh, "A", 60, F.Settings()).mean) and same(r["theta"]["static grid"], F.grid(sh, "A", 60, F.Settings(memory=0.0)).mean))
    none, table, _ = kept(60, 0.0)
    p = MS.plant()
    ok("static own comes from the filter without memory, and all forecasts are raw NetRevenue", same(r["forecasts"]["static own"], MS.to_raw(D.forecasts(none, table, p.x, p.y, rows_of(st), KERNEL)["own"])) and [*r["forecasts"]] == [*A.FORECASTS])
    know = np.array([r["known"][q] for q in ("right", "wrong", "new")])
    ok("what the filter knew adds up", np.abs(know.sum(0) - 1).max() < 1e-9 and know.min() > -1e-9 and max(r["known"]["birth"]) > .9)
    b = dict(st.batches[7], rows=st.batches[8]["rows"])
    odd = copy.copy(st)
    odd.batches = [*st.batches[:7], b, *st.batches[8:]]
    ok("a batch whose rows are not its data is refused", refused(lambda: A.ours(odd, "A", *emulators("A"), KERNEL), "does not hold"))
    want = dict(PRED=37477.7853, REV=28549.9255, FIRST=56309.9451, N1=387947.4101, ALL=115082.5908)
    k0 = A.kernel("A", *emulators("A")[:2])
    ok("the kernel of A is v5.25's", abs(k0["l"] - 0.96254) < 1e-4 and abs(k0["rho"] - 0.014402) < 1e-5 and k0["rows"] == 1200)
    full = A.ours(whole(), "A", *emulators("A"), K.Kernel(k0["l"], k0["rho"]))
    got = CH.response(full["forecasts"]["recall"], full["rows"], full["segments"])
    ok("a whole old redraw: the scores of development", all(abs(got[q] / v - 1) < 1e-3 for q, v in want.items()) and abs(CH.error(full["theta"]["memory"], full["truth"]) - 0.6531) < 5e-4)


def t_kernel():
    """The fit of the two numbers of the discrepancy, for A and two ensembles."""
    fits = {e: A.kernel(e, *emulators(e)[:2]) for e in ("A", E1, E2)}
    ok("every start is recorded and the chosen fit converged", all(len(f["starts"]) == 3 and f["starts"][f["chosen"]]["converged"] and f["value"] == min(q["value"] for q in f["starts"]) == f["starts"][f["chosen"]]["value"] for f in fits.values()))
    ok("... with a gradient near zero, the fits of development", all(f["starts"][f["chosen"]]["gradient"] < 1e-4 for f in fits.values()) and abs(fits[E1]["l"] - .9495) < 1e-3 and abs(fits[E1]["rho"] - .0391) < 1e-3)
    keep = K.minimize

    def stopped(*a, **k):
        o = keep(*a, **dict(k, options=dict(k["options"], maxiter=2)))
        return o
    K.minimize = stopped
    try:
        ok("a fit that did not converge stops the run", refused(lambda: A.kernel("A", *emulators("A")[:2]), "did not converge"))
    finally:
        K.minimize = keep
    a, b = (DR.plant_frame(m) for m in (0, 1))
    pairs = lambda d, more=(): {tuple(v) for v in d[[*DR.X_COLS, *more]].to_numpy(float)}
    ok("what the specification says of mode 0: the same input vectors as mode 1, no input-theta pair in both", len(a) == len(b) == 1200 and pairs(a) == pairs(b) and not pairs(a, ("CustomerLbd_min",)) & pairs(b, ("CustomerLbd_min",)))


def t_two():
    """Two ensembles in one job, and one alone."""
    n = 14
    emu, sets, rec = emulators(E1, E2)
    both = {e: A.ours(old(n), e, emu, sets, rec, KERNEL) for e in (E1, E2)}
    alone = A.ours(old(n), E2, *emulators(E2), KERNEL)
    ok("our arms under an ensemble do not depend on what else is loaded", both[E2]["forecasts"] == alone["forecasts"] and both[E2]["theta"] == alone["theta"] and both[E1]["forecasts"] != alone["forecasts"] and both[E1]["theta"] != alone["theta"])
    noise = {e: v["s2"] for e, v in both.items()}
    runs = A.rivals(old(n), "C-E", [E1, E2], noise, sets, rec)
    one = {e: A.rivals(old(n), "C-E", [e], {e: noise[e]}, {e: sets[e]}, emulators(e)[2]) for e in (E1, E2)}
    keys = lambda rs: [(r["emulator"], r["cell"], tuple(r["theta"]), tuple(r["forecast"])) for r in rs]
    ok("the paper's runs of a job with two ensembles are those of two jobs, each with its own forecasts", keys(runs) == keys(one[E1] + one[E2]) and not {k[3] for k in keys(runs) if k[0] == E1} & {k[3] for k in keys(runs) if k[0] == E2})


def t_rivals():
    st = old()
    noise = {"A": ours()["s2"]}
    emu, sets, rec = emulators("A")
    keep = C.run_brpc, C.runner().run_plantSim
    base = A.rivals(st, "C-E", ["A"], noise, sets, rec)
    ok("one forecast per row of the batches 1 .., and the harness is as before afterwards", all(len(r["forecast"]) == 59 * 4 for r in base) and [r["cell"] for r in base] == [*A.cells("C-E")] and (C.run_brpc, C.runner().run_plantSim) == keep)
    without = V.V28.A.rivals(st, "C-E", ["A"], noise, sets, rec)
    ok("prediction on: the paper's theta stays what it is without", [r["theta"] for r in base] == [r["theta"] for r in without] and all("forecast" not in r for r in without))
    said, R = [], C.runner()
    run = R.run_plantSim
    R.run_plantSim = lambda *a, **k: said.append(run(*a, **k)) or said[-1]
    try:
        again = A.rivals(st, "C-E", ["A"], noise, sets, rec)
    finally:
        R.run_plantSim = run
    own = [float(np.mean(next(iter(q.values()))["rmse_hist"][1:])) for q in said]
    mine = [CH.response(r["forecast"], [v.tolist() for v in rows_of(st)], S.about(st)["segments"])["BATCH"] for r in again]
    ok("the mean of the batch RMSEs is the paper runner's own y_rmse", len(own) == len(mine) == 6 and np.abs(np.array(own) / mine - 1).max() < 1e-9)
    ok("one configuration alone gives the same run", A.rivals(st, "C-E", ["A"], noise, sets, rec, "prior matched")[0]["forecast"] == next(r["forecast"] for r in base if r["cell"] == "prior matched"))
    ok("a run without forecasts of its own is refused", refused(lambda: _unfed(st, noise, sets, rec), "not one per run"))
    record = V.read_json(V.ROOT / V.V28.V522 / "cells_C-E_R4_s1080_k400_A.json")
    want = next(r for r in record["runs"] if r["cell"] == "prior matched")
    full = whole()
    ok("the stream is v5.22's", record["digest"] == C.digest(full))
    ok("... and so is the whole run of a rival with prediction on", A.rivals(full, "C-E", ["A"], {"A": O.Ours(S.seen(full), emu).s2["A"]}, sets, rec, "prior matched")[0]["theta"] == want["theta"])


def t_look_rivals():
    """No configuration of the paper's code sees a later response; the noise that follows our filters is made again from the changed stream."""
    cut, st = 15, old(24)
    emu, sets, rec = emulators("A")
    noise = lambda s: {"A": O.Ours(S.seen(s), emu).s2["A"]}
    base, first = {m: A.rivals(st, m, ["A"], noise(st), sets, rec) for m in V.GROUP}, noise(st)["A"]
    with altered(st, cut) as other:
        then = noise(other)["A"]
        new = {m: A.rivals(other, m, ["A"], noise(other), sets, rec) for m in V.GROUP}
    ok("the noise of the changed stream is another one from batch 15 on, and the same before", then[:cut] == first[:cut] and then[cut:] != first[cut:])
    pairs = [(m, a, b) for m in V.GROUP for a, b in zip(base[m], new[m])]
    ok("other responses from batch 15 on: no forecast up to that of batch 15 changes, in none of the 14 configurations", len(pairs) == 14 and all(a["cell"] == b["cell"] and a["forecast"][:4 * cut] == b["forecast"][:4 * cut] for _, a, b in pairs))
    ok("... and later ones change in all", all(a["forecast"][4 * cut:] != b["forecast"][4 * cut:] for _, a, b in pairs))
    ok("... theta before it does not", all(a["theta"][:cut] == b["theta"][:cut] for _, a, b in pairs))


def _unfed(st, noise, sets, rec):
    keep, A.predicting = A.predicting, lambda got: contextlib.nullcontext()
    try:
        return A.rivals(st, "C-E", ["A"], noise, sets, rec, "prior")
    finally:
        A.predicting = keep


def t_streams():
    us, plan = S.units(True), V.launch({}, True)
    ids = {v for u in us for v in (u.seed, u.split, u.particle)}
    ok("the study: 24 R4 and 12 R20, one number per redraw, none reserved, none of an earlier study", [sum(u.arm == k for u in us) for k in S.KINDS] == [24, 12] and ids == {*range(4300, 4324), *range(4330, 4342)} and ids <= {*STUDY})
    every = lambda k, early: {(k, s, e) for s in S.NEW[k] for e in A.EMULATORS if (s < {"R4": 4312, "R20": 4336}[k]) == early}
    for m in V.GROUP:
        ran = [(u.arm, u.seed, e) for u, q, es in V.jobs("rivals", plan).values() if q == m for e in es]
        ok(f"{m} runs on the first half of each kind, once under every emulator", len(ran) == len({*ran}) and {*ran} == every("R4", True) | every("R20", True))
    late = [(u.arm, u.seed, es[0]) for u, _, es in V.jobs("winner", plan).values()]
    ok("... the winners on the other half", len(late) == len({*late}) and {*late} == every("R4", False) | every("R20", False))
    study = S.Unit("R4", 4300, 4300, 4300)
    ok("a new redraw is refused outside the study, whichever number asks for it", all(refused(lambda u=u: S.make(u, False), "study alone") for u in (study, S.Unit("R4", 1080, 400, 4300), S.Unit("R4", 1080, 4341, 400))))
    ok("... and to the study itself while the checks run", refused(lambda: S.make(study, True), "while the checks run"))
    ok("... and the builder below refuses it to a check", all(refused(f, "by a check") for f in (lambda: S0.make(study, True), lambda: C.rebuilt("R4", 4300, 4300), lambda: C.rebuilt("R20", 4341, 4341))) and len(ASKED) == 3)
    ASKED.clear()
    ok("the study takes no other stream, development no other either", refused(lambda: S.make(S.Unit("R4", 1080, 400, 400), True), "not a stream of the study") and refused(lambda: S.make(S.Unit("R4", 1083, 430, 430), False), "old redraws alone"))
    ok("all streams have the plant's responses", whole().real and whole("R20").real and same(whole("R20").batches[3]["y"], MS.plant().y[rows_of(whole("R20"))[3]]))
    ok("development: its own number of streams with every configuration", [[len(h) for h in V.halves(V.launch(dict(streams="3", full="2"), False), k)] for k in S.KINDS] == [[2, 1]] * 2 and refused(lambda: V.launch(dict(streams="1", full="2"), False), "not above"))


# ------------------------------------------------------------------------------------------------------------ scores and readings
def t_scores():
    rows = [np.array(v) for v in ([1, 2], [3, 4], [5, 6], [7, 46], [8, 9], [10, 11])]
    seg = [dict(tau=0, len=3, revisit=False), dict(tau=3, len=3, revisit=True)]
    on = CH.strata(rows, seg)
    ok("strata: by the true regime, without the first batch and without the copies", {k: np.flatnonzero(v).tolist() for k, v in on.items()} == dict(PRED=[0, 1, 2, 3, 6, 7, 8, 9], REV=[6, 7, 8, 9], FIRST=[0, 1, 2, 3], N1=[4], ALL=[0, 1, 2, 3, 4, 6, 7, 8, 9]))
    e = np.array([1, 1, 1, 1, 20, 999, 3, 3, 3, 3.])
    got = CH.response(MS.plant().raw[np.concatenate(rows[1:])] + e, rows, seg)
    want = dict(PRED=math.sqrt(5), REV=3, FIRST=1, N1=20, ALL=math.sqrt(440 / 9), share=400 / 440, BATCH=(1 + 1 + math.sqrt((400 + 999 ** 2) / 2) + 3 + 3) / 5)
    ok("the RMSE of every stratum and the share of the first batch after a change", all(abs(got[k] - v) < 1e-9 for k, v in want.items()) and [*got, "theta"] == [*CH.KEYS])
    ok("theta: over all batches", abs(CH.error([1, 2, 3, 6], [1, 2, 3, 2]) - 2) < 1e-12)
    a, b = ({"s": {"x": dict.fromkeys(CH.KEYS, v), "y": dict(dict.fromkeys(CH.KEYS), theta=v)}} for v in (1.0, 3.0))
    ok("E: the mean of the ensembles' scores", CH.mean_of([a, b])["s"]["x"]["PRED"] == 2 and CH.mean_of([a, b])["s"]["y"] == dict(dict.fromkeys(CH.KEYS), theta=2))


def table_of(n: int = 24, **arms) -> dict:
    """{stream: {arm: score}}: arms {name: {key: value}}, every other key a number of its own that no other key has; small differences between the streams."""
    base = {k: 1000.0 * (7 + i) for i, k in enumerate(CH.KEYS)}
    return {f"s{i:02d}": {a.replace("_", " "): {k: (v[k](i) if callable(v[k]) else v[k]) if k in v else base[k] for k in CH.KEYS} for a, v in arms.items()} for i in range(n)}


def t_readings():
    wave = lambda x, by=.01: lambda i: x + by * (i % 3 - 1)
    ours = dict(PRED=wave(60), REV=wave(35), FIRST=wave(40), N1=wave(330), ALL=wave(95), share=.9, BATCH=wave(66), theta=wave(.50))
    own = dict(PRED=80, REV=50, FIRST=38, N1=300, ALL=100, share=.8, BATCH=82.5, theta=.61)
    y, z = dict(PRED=100, REV=140, FIRST=160, N1=275, ALL=190, share=.7, BATCH=120, theta=.90), dict(PRED=130, REV=170, FIRST=200, N1=250, ALL=380, share=.6, BATCH=400, theta=.52)
    other = dict(shifted=dict(REV=wave(100)), static_own=dict(PRED=75, theta=.7), told=dict(REV=30), memory_grid=dict(theta=.505), static_grid=dict(theta=.69))
    t = table_of(recall=ours, own=own, Y=y, Z=z, **other)
    first = list(t)[:12]
    v = X.against("R4", {"A": t}, first, dict(Y="Y", T="Z"))
    mean = lambda g, x: abs(g["mean"] - x) < 1e-6
    ok("Y reads the response from the second batch on, against rival Y", mean(v["y"]["all"], .6) and mean(v["y"]["later"], .6) and (v["y"]["all"]["n"], v["y"]["later"]["n"], v["first"]) == (24, 12, 12) and v["y"]["verdict"] == X.LEAD[0])
    ok("... beside it the whole stream, the first batch after a change, returns and first visits", mean(v["whole"], .5) and mean(v["whole_later"], .5) and mean(v["one"], 1.2) and mean(v["revisits"], .25) and mean(v["firsts"], .25))
    ok("... and the means of the three arms", all(abs(v["means"][a][k] - x) < 1e-9 for a, k, x in (("recall", "share", .9), ("Y", "share", .7), ("own", "N1", 300), ("own", "ALL", 100), ("Y", "PRED", 100))))
    ok("T reads theta, against rival T, and beside it against rival Y", mean(v["t"]["all"], -.02) and mean(v["t"]["against_y"], -.40) and v["t"]["verdict"] == X.NO_LOSS and v["t"]["rival"] == "Z" and v["t"]["theirs"] == .52)
    b = v["batch"]
    ok("the secondary endpoint: the mean of the batch RMSEs, against the same rival and own, all streams and the later half", mean(b["rival"], .55) and mean(b["rival later"], .55) and mean(b["own"], .8) and (b["rival"]["n"], b["own later"]["n"]) == (24, 12) and not any("word" in k for q in b.values() for k in q))
    h = X.history(t)
    ok("B and F read returns, all batches but the first, and first visits, against own", mean(h["ratios"]["REV"], .7) and mean(h["ratios"]["PRED"], .75) and mean(h["ratios"]["FIRST"], 40 / 38) and mean(h["ratios"]["N1"], 1.1) and mean(h["ratios"]["ALL"], .95)
       and (h["revisits"], h["pred"], h["firsts"]) == (*X.HELP, "PRICE") and mean(h["static"], .8) and mean(h["told"], .6))
    c = X.controls(t)
    ok("C reads the wrong store at returns and theta of particles and grid", abs(c["shifted"] - 2) < 1e-6 and abs(c["difference"]["memory"] + .005) < 1e-9 and abs(c["difference"]["static"] - .01) < 1e-9 and c["agree"])
    ok("... it fails on a control that is not far worse, or with particles off the grid", not X.controls(table_of(recall=ours, own=own, **dict(other, shifted=dict(REV=74))))["agree"] and not X.controls(table_of(recall=ours, own=own, **dict(other, memory_grid=dict(theta=.525))))["agree"])
    early = lambda a, b, by=.0: lambda i: (a if i < 12 else b) + by * (i % 3 - 1)
    lost = X.against("R4", {"A": table_of(recall=dict(ours, PRED=early(40, 97, 20)), own=own, Y=y, Z=z)}, first, dict(Y="Y", T="Z"))["y"]
    ok("a lead that the later half does not show is qualified", lost["all_word"] == X.LEAD[0] and lost["later_word"] == "NOT DECIDED" and lost["verdict"] == "CLEARLY BETTER ON ALL 24 (descriptive); THE LATER 12 ALONE: NOT DECIDED")
    lost = X.against("R4", {"A": table_of(recall=dict(ours, theta=early(.30, .62)), own=own, Y=y, Z=z)}, first, dict(Y="Y", T="Z"))["t"]
    ok("... and so is \"no loss\"", lost["all_word"] == X.NO_LOSS and lost["later_word"] == "LOSS" and lost["verdict"].startswith(X.NO_LOSS + " ON ALL 24 (descriptive)"))
    late = X.against("R4", {"A": table_of(recall=dict(ours, theta=lambda i: .52 + (-.9 * (i == 0) + .1 * (i == 1) if i < 12 else .10 + .01 * (i % 2))), own=own, Y=y, Z=z)}, first, dict(Y="Y", T="Z"))["t"]
    ok("a loss of the later half is said even if all streams leave it open", late["all_word"] == "LOSS NOT EXCLUDED" and late["later_word"] == "LOSS" and late["verdict"] == "LOSS NOT EXCLUDED ON ALL 24 (descriptive); THE LATER 12 ALONE: LOSS")
    ok("... two open words are one", X.together("UNDECIDED", "NOT DECIDED", False, 24, 12) == "UNDECIDED" and X.together("LOSS NOT EXCLUDED", "LOSS NOT EXCLUDED", True, 24, 12) == "LOSS NOT EXCLUDED" and X.together("UNDECIDED", "WORSE", False, 24, 12).endswith("ALONE: WORSE"))
    g = lambda m, half: dict(mean=m, low=m - half, high=m + half)
    ok("the words of Y", [X.word_y(g(*a), k, s) for a, k, s in (((.85, .1), "R4", None), ((.86, .1), "R4", None), ((.89, .05), "R20", 4), ((.89, .05), "R20", 3), ((.95, .06), "R4", 5), ((1.1, .05), "R4", 5))]
       == [X.LEAD[0], X.LEAD[1], X.LEAD[0], X.LEAD[1], "UNDECIDED", "WORSE"])
    ok("... of B, F and T", [X.word_b(g(*a), .8) for a in ((.8, .1), (.81, .1), (.95, .06), (1.1, .05))] == [*X.HELP, "UNDECIDED", "THE HISTORY HARMS"] and [X.word_f(g(*a)) for a in ((1.0, .02), (1.01, .02), (1.03, .02))] == [X.NO_PRICE, "PRICE NOT EXCLUDED", "PRICE"]
       and [X.word_t(g(*a)) for a in ((.02, .02), (.04, .02), (.05, .02))] == [X.NO_LOSS, "LOSS NOT EXCLUDED", "LOSS"] and X.word_y(X.interval([.5]), "R4", None) == "no reading")
    ens = {f"E {i}": table_of(recall=dict(ours, PRED=wave(60 if i < 3 else 101)), own=own, Y=y, Z=z) for i in range(5)}
    v5 = X.against("R4", ens, first, dict(Y="Y", T="Z"))["y"]
    ok("E: mean over the ensembles first, and four of five on our side", v5["side"] == 3 and mean(v5["all"], .764) and v5["verdict"] == X.LEAD[1])
    cell = dict(v, h=h, c=c)
    ok("the answer: YES needs Y, returns and theta without a qualification", X.answer(cell).startswith("YES") and X.answer(dict(cell, t=lost)) == "ON ALL STREAMS ONLY (descriptive), NOT ON THE LATER HALF" + X.but(h) and X.answer(dict(cell, h=dict(h, revisits="UNDECIDED"))) == "NOT SHOWN"
       and X.answer(dict(cell, y=dict(v["y"], verdict="UNDECIDED", all_word="UNDECIDED"))) == "NOT SHOWN" and X.answer(dict(cell, c=dict(c, agree=False))) == X.UNUSED)
    q = lambda pred, visits, word: dict(h, firsts=word, ratios=dict(h["ratios"], PRED=g(pred, .01), FIRST=g(visits, .005)))
    said = [X.answer(dict(cell, h=q(*a))) for a in ((.8, 1.0, X.NO_PRICE), (1.2, 1.0, X.NO_PRICE), (.8, 1.01, X.NO_PRICE), (1.2, 1.3, "PRICE"))]
    ok("... and it names what borrowing harms, in the same line", said == ["YES", "YES; BUT BORROWING HARMS FROM THE SECOND BATCH ON (ratio 1.200)", "YES; AT FIRST VISITS BORROWING IS WORSE, WITHIN THE TOLERANCE OF 1.02 (ratio 1.010)",
       "YES; BUT BORROWING HARMS FROM THE SECOND BATCH ON (ratio 1.200) AND AT FIRST VISITS (ratio 1.300)"])


    f = dict(mean=1.010, low=1.005, high=1.015)
    ok("first visits 1.010 [1.005, 1.015]: worse, within the tolerance, and no word of harm", X.word_f(f) == "NO PRICE WITHIN THE TOLERANCE OF 1.02" and "HARMS" not in X.but(dict(h, firsts=X.word_f(f), ratios=dict(h["ratios"], FIRST=f)))
       and "HARMS AT FIRST VISITS" in X.but(dict(h, firsts=X.word_f(dict(f, high=1.025)), ratios=dict(h["ratios"], FIRST=dict(f, high=1.025)))))


# ------------------------------------------------------------------------------------------------------------ choice and report, on made-up records
def invented(out: Path, plan: dict, off: dict, development: bool = False) -> dict:
    """Records of a whole launch: forecasts = response + a constant per stratum, theta = truth + a constant.  off {arm or "method cell": (n = 1, returns, first visits, theta) or a function of (kind, stream's
    number, emulator) that gives them}.  Streams are never built: a new redraw gets a made-up digest and rows."""
    m = dict(plan=plan, key="k", commit="c" * 40, development=development, digests=V.old_digests(False), beside={}, waits=dict(agree={"R4 E": True, "PAPER A": False}, report="r"))
    seg = [dict(tau=4 * i, len=4, reg=i % 3, revisit=i > 2) for i in range(6)]
    rows = [list(range(300 + 4 * t, 304 + 4 * t)) for t in range(24)]
    flat, raw = np.concatenate(rows[1:]), MS.plant().raw
    on = CH.strata(rows, seg)
    say = lambda name, r: V.write_json(out / f"{name}.json", dict(r, name=name, manifest="k", version=V.VERSION))
    about = lambda u: dict(unit=list(u), digest=f"d{u.seed}", rows=rows, segments=seg, truth=[10.0] * 24)

    def errors(arm, u, e):
        v = off.get(arm, (400e3, 200e3, 200e3, 3.0))
        return v(u.arm, int(u.split), e) if callable(v) else v

    def forecast(arm, u, e):
        one, back, first, _ = errors(arm, u, e)
        return np.round(raw[flat] + one * on["N1"] + back * on["REV"] + first * on["FIRST"], 3).tolist()
    theta = lambda arm, u, e: [10.0 + errors(arm, u, e)[3]] * 24
    for name, (_, _, (e,)) in V.jobs("kernel", plan).items():
        say(name, dict(l=1.0, rho=0.01, chosen=0, starts=[dict(converged=True, words="CONVERGENCE", value=0.0, gradient=1e-9, iterations=1)]))
    known = dict(birth=[.9] * 24, right=[.6] * 24, wrong=[.1] * 24, new=[.3] * 24, purity=[1.0, .75])
    for name, (u, _, (e,)) in V.jobs("ours", plan).items():
        laws = {"memory": "recall", "memory grid": "recall", "static": "static own", "static grid": "static own"}
        say(name, dict(about(u), emulator=e, forecasts={a: forecast(a, u, e) for a in A.FORECASTS}, theta={k: theta(off.get(k) and k or v, u, e) for k, v in laws.items()}, s2=[], known=known, kernel=[1.0, 0.01], seconds=dict(memory=1.0)))
    run = lambda u, a, e: dict(method=a.split(" ", 1)[0], cell=a.split(" ", 1)[1], emulator=e, theta=theta(a, u, e), forecast=forecast(a, u, e), restarts=[], seconds=1.0)
    for name, (u, method, es) in V.jobs("rivals", plan).items():
        say(name, dict(about(u), method=method, runs=[run(u, f"{method} {c}", e) for e in es for c in A.cells(method)]))
    say("selection", V.selection_job(out, m, (), True))
    for name, (u, _, (e,)) in V.jobs("winner", plan).items():
        g = V.read_json(out / "selection.json")["groups"][V.cell_of(u, e)]
        say(name, dict(about(u), runs=[run(u, a, e) for a in V.winners(g)], selection=V.sha256(out / "selection.json")))
    return m


wave = lambda n1, rev, first, theta, by=.01: lambda kind, k, e: tuple(v * (1 + by * (k % 3 - 1)) for v in (n1, rev, first, theta))
BASE = {"recall": wave(380e3, 20e3, 40e3, .50), "own": (390e3, 30e3, 40e3, .50), "simulator": (390e3, 45e3, 45e3, .50), "shifted": (350e3, 200e3, 90e3, .50), "static own": (390e3, 31e3, 40e3, .60), "told": (380e3, 15e3, 35e3, .50),
        "C-E prior matched": (385e3, 60e3, 50e3, 2.0), "RRA prior": (380e3, 80e3, 70e3, .55), "RRA published": (250e3, 95e3, 95e3, 3.0), "B-E prior": lambda kind, k, e: (380e3, 55e3 if kind == "R20" else 90e3, 50e3, .52 if e == "A" else .9)}           # RRA published: the lowest on the whole stream alone
WINNERS = {"R4 A": ("C-E prior matched", "B-E prior"), "R4 E": ("C-E prior matched", "RRA prior"), "R20 A": ("B-E prior", "B-E prior"), "R20 E": ("B-E prior", "RRA prior")}


def made(plan=None, change=None, **k) -> tuple:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        m = invented(out, plan or V.launch({}, True), {**BASE, **(change or {})}, **k)
        r = T.make(out, m, {})
        return r["markdown"], json.loads(json.dumps(r, allow_nan=False)), V.read_json(out / "selection.json")


def t_left():
    """The sentence on the whole stream."""
    why = "because one batch per regime"
    a, b, c, d = T.left(1.0, .6, (.9, .8)), T.left(1.02, .6, (.9, .5)), T.left(.98, .6, (.9, .8)), T.left(.98, .6, (.4, .8))
    ok("a whole-stream ratio at or above 1: no lead is left", all("no lead is left" in v and "less than half" not in v for v in (a, b)) and "no lead on either" in T.left(1.1, 1.2, (.9, .9)))
    ok("the reason stands only if the first batches have more than half of the squared error in both methods", why in a and why in c and why not in b and why not in d and "less than half" in c and "less than half" in d)
    ok("... and not where half of the difference is there", why not in T.left(.7, .6, (.9, .9)) and "at least half" in T.left(.7, .6, (.9, .9)) and why not in T.left(.98, 1.1, (.9, .9)))


def t_report():
    text, j, sel = made()
    ok("two rivals per kind and emulator group, for the response and for theta, each its own", {c: (g["Y"]["winner"], g["T"]["winner"]) for c, g in sel["groups"].items()} == WINNERS and j["selection"] == {c: dict(Y=y, T=t) for c, (y, t) in WINNERS.items()})
    ok("... among 14 configurations, on the first 12 and 6 streams, with the digests of 216 records", all(len(v["means"]) == 14 and len(v["streams"]) == (12 if c[:2] == "R4" else 6) for c, g in sel["groups"].items() for v in g.values()) and len(sel["records"]) == 216 and sel["redraws"] == 36)
    n1, back, first = 5 * 4, 9 * 4, 9 * 4                                                   # rows by stratum: 5 changes; three returns and three first visits of four batches
    rm = lambda b, f: math.sqrt((back * b * b + first * f * f) / (back + first))
    r = j["readings"]["R4 E"]
    ok("the report's numbers are those of the records", abs(r["y"]["all"]["mean"] - rm(20, 40) / rm(60, 50)) < 1e-6 and abs(r["h"]["ratios"]["PRED"]["mean"] - rm(20, 40) / rm(30, 40)) < 1e-6 and abs(r["h"]["ratios"]["REV"]["mean"] - 2 / 3) < 1e-6 and abs(r["t"]["all"]["mean"] + .05) < 1e-6
       and (r["y"]["all"]["n"], r["y"]["later"]["n"]) == (24, 12) and (j["readings"]["R20 E"]["y"]["all"]["n"], j["readings"]["R20 E"]["y"]["later"]["n"]) == (12, 6))
    share = n1 * 380 ** 2 / (n1 * 380 ** 2 + (back + first) * rm(20, 40) ** 2)
    ok("... the share of the first batch after a change too", abs(r["means"]["recall"]["share"] - share) < 1e-3 and f"carries {100 * r['means']['recall']['share']:.1f} % of the squared error of `recall`" in text)
    part = text[text.index("### R4 E"):text.index("### R4 A")]
    order = [part.find(w) for w in ("ours / best BRPC (C-E prior matched), second batch on", "borrowing / own, second batch on", "ours / BRPC (C-E prior matched, chosen on the score from the second batch on), WHOLE STREAM", "borrowing / own, WHOLE STREAM", "ours / BRPC (the same), MEAN OF THE BATCH RMSEs", "borrowing / own, MEAN OF THE BATCH RMSEs", "less than half of the difference is left")]
    ok("the outcome: the two ratios from the second batch on, the whole stream right under them, then the reason", order == sorted(order) and order[0] > 0 and "### R4 E: YES" in part and text.index("## Outcome") < text.index("### R4 E") < text.index("## Readings") and text.index("### R4 A") < text.index("### R20 E"))
    ok("... what has to be said", all(w in " ".join(text.split()) for w in ("looser than the effect seen in development", "nothing here is a confirmation on new data", "only `recall` / `own` is what the borrowed discrepancy gives", "`told` reads the truth and is no arm", "outside the design", "no win is claimed on it",
       "A lead under A alone, however clear, is no evidence for E", "v5.28's reading R at the launch: R4 E agrees, PAPER A DIFFERS", "neither method anticipates a change, although these streams change every 12 batches", "modular", "the same 1,200 input vectors as mode 1")))
    late = lambda a, b: lambda kind, k, e: tuple(v * (1 + .3 * (k % 3 - 1)) for v in (a if k < 4312 or 4330 <= k < 4336 else b))
    text, j, _ = made(change={"recall": late((380e3, 15e3, 20e3, .30), (380e3, 52e3, 52e3, .80))})
    r = j["readings"]["R4 E"]
    ok("a lead that the first half alone has is qualified in both files", r["y"]["all_word"] in X.LEAD and "THE LATER 12 ALONE" in r["y"]["verdict"] and not r["answer"].startswith("YES") and "R4 E: the lead over the paper's code holds on all streams, which is descriptive" in text)
    text, j, _ = made(change={"shifted": (350e3, 31e3, 90e3, .50)})
    ok("where the control fails no word stands, in neither file", j["readings"]["R4 E"]["answer"] == X.UNUSED and all(r["y"]["verdict"] == r["h"]["revisits"] == r["t"]["verdict"] == X.UNUSED for r in j["readings"].values()) and not re.search("BETTER|HELPS|NO LOSS WITHIN|UNDECIDED|NO PRICE|YES", text.split("## The two rivals")[0]) and not re.search("BETTER|HELPS|NO LOSS WITHIN", json.dumps(j["readings"])))
    text, j, _ = made(change={"memory grid": lambda kind, k, e: (0, 0, 0, .50 if kind == "R4" else .55)})
    ok("... particles off the grid on R20: only R20 loses its words", j["readings"]["R4 E"]["answer"] == "YES" and j["readings"]["R20 E"]["y"]["verdict"] == j["readings"]["R20 A"]["y"]["verdict"] == X.UNUSED and j["readings"]["R4 A"]["y"]["verdict"] in X.LEAD)
    ok("R4 under E alone answers the question", [c for c, r in j["readings"].items() if r["answer"] is not None] == ["R4 E"] and text.count("YES") == 1 and "### R4 A: beside the study's answer" in text)
    text, j, _ = made(change={"C-E prior matched": (100e3, 60e3, 50e3, 2.0), "recall": wave(40e3, 20e3, 25e3, .50)})
    ok("the sentence on the whole stream follows from the number", "the whole stream shows at least half of the difference too" in text.split("### R4 A")[0] and "less than half" not in text.split("### R4 A")[0])
    ok("no field names a stream or arm that is not there", {*j["tables"]} == {f"{k} {e}" for k in S.KINDS for e in A.EMULATORS} and len(j["tables"]["R4 A"]) == 24 and [a for a in j["tables"]["R4 A"]["R4_s4312_k4312"] if a[:3] in ("C-E", "RRA", "B-E")] == [*WINNERS["R4 A"]])


def t_choice():
    """The choice is made once, from the records; what does not fit stops the winners and the report."""
    plan = V.launch({}, True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        m = invented(out, plan, BASE)
        f, one, late = out / "selection.json", out / "rivals_RRA_R4_s4303_k4303_A.json", out / "winner_R4_s4315_k4315_A.json"
        keep, V.read_manifest = V.read_manifest, lambda out, real: m
        try:
            ok("neither the choice nor what it rests on is made again", refused(lambda: V.run("selection", out, True), "has been made") and refused(lambda: V.run(one.stem, out, True), "has been made"))
            f.rename(out / "away")
            ok("... nor while a winner job is there", refused(lambda: V.run("selection", out, True), "108 winner jobs are there"))
            (out / "away").rename(f)
        finally:
            V.read_manifest = keep
        ran, keep = [], V.rivals_job
        V.rivals_job = lambda out, m, job, real, only: ran.append((V.cell_of(job[0], job[2][0]), f"{job[1]} {only}")) or dict(digest="d", runs=[only])
        try:
            some = [V.winner_job(out, m, v, True) for v in V.jobs("winner", plan).values()]
        finally:
            V.rivals_job = keep
        ok("a winner job runs both rivals of its own cell, one run if they are the same", {*ran} == {(c, a) for c, w in WINNERS.items() for a in w} and len(ran) == 12 * 2 + 60 * 2 + 6 + 30 * 2 and {v["selection"] for v in some} == {V.sha256(f)} and {len(v["runs"]) for v in some} == {1, 2})

        T.make(out, m, {})

        def dispatched(change, *words):
            """Whether a winner job with a changed selection.json stops before anything runs."""
            before, keep, ran = f.read_bytes(), V.rivals_job, []
            r = json.loads(before)
            change(r)
            V.write_json(f, r)
            V.rivals_job = lambda *a: ran.append(a) or dict(runs=[])
            try:
                return refused(lambda: V.winner_job(out, m, V.jobs("winner", plan)[late.stem], True), *words) and not ran
            finally:
                V.rivals_job = keep
                f.write_bytes(before)
        ok("a winner job does not start with a damaged choice: another winner, another score, another digest", dispatched(lambda r: r["groups"]["R4 A"]["T"].update(winner="C-E prior"), "not the choice")
           and dispatched(lambda r: r["groups"]["R20 E"]["Y"]["means"].update({"RRA prior": .1}), "not the choice") and dispatched(lambda r: r["records"].update({one.stem: "0"}), "not the choice"))
        keep, V.chosen = V.chosen, lambda out, m: {}                                        # as if the records gave it
        try:
            ok("... nor with a configuration that is none of the 14", dispatched(lambda r: r["groups"]["R4 A"]["Y"].update(winner="C-E matched"), "C-E matched is not one of"))
        finally:
            V.chosen = keep

        def broken(path, change, *words):
            before = path.read_bytes()
            r = json.loads(before)
            change(r)
            V.write_json(path, r)
            try:
                got = refused(lambda: T.make(out, m, {}), *words)
            except (KeyError, ValueError):                                                  # it went on with the wrong record
                got = False
            path.write_bytes(before)
            return got
        ok("a rival's record that changed after the choice is seen", broken(one, lambda r: r.update(more=1), "not the choice"))
        ok("a winner job with another configuration, or made with another choice, is seen", broken(late, lambda r: r["runs"][0].update(cell="prior"), "not the runs") and broken(late, lambda r: r.update(selection="0"), "not the runs"))
        for f_, change in ((out / "ours_R4_s4303_k4303_E52140.json", lambda r: r["rows"].reverse()), (one, lambda r: r["rows"][3].reverse()), (out / "ours_R4_s4303_k4303_A.json", lambda r: r["truth"].reverse() or r["truth"].__setitem__(0, 9.0)),
                           (out / "rivals_C-E_R4_s4303_k4303_E52100.json", lambda r: r["segments"][2].update(revisit=True)), (one, lambda r: r.pop("rows"))):
            before = f_.read_bytes()
            r = json.loads(before)
            change(r)
            V.write_json(f_, r)
            seen = refused(lambda: V.chosen(out, m), "not the rows, segments and truth") and refused(lambda: T.make(out, m, {}), "not the rows, segments and truth")
            f_.write_bytes(before)
            ok(f"other rows, segments or truth in one record stop the choice and the report: {f_.stem}", seen)
        ok("... a winner's too", broken(late, lambda r: r["rows"].reverse(), "not the rows, segments and truth"))
        lone = out / "ours_R20_s4331_k4331_A.json"
        ok("two redraws that are one stream are seen, and forecasts made with another kernel", broken(lone, lambda r: r.update(digest="d4300"), "not the rows") and broken(lone, lambda r: r.update(kernel=[1.0, 0.02]), "kernel"))
        for d, words in ((V.old_digests(False)[0], "a stream of v5.22"), ("d4300", "the same stream")):
            for q in out.glob("*_R20_s4331_*.json"):
                V.write_json(q, dict(V.read_json(q), digest=d))
            ok(f"a new redraw is refused: {words}", refused(lambda: V.distinct(out, m), words))
        for q in (f, *out.glob("winner_*.json")):
            q.unlink()
        ok("the choice is not made before the redraws differ", refused(lambda: V.selection_job(out, m, (), True), "the same stream"))


# ------------------------------------------------------------------------------------------------------------ specification, runner, launcher
def t_waits():
    """What the study reads in v5.28's report, on made-up folders."""
    cells = [f"{k} {g}" for k in ("R4", "P20", "PAPER", "MODE0") for g in ("A", "E")]
    code = {p: V.sha256(V.ROOT / p) for p in ("tools/recall_static/filters.py", "tools/recall_static/arms.py")}

    def folder(off=(), drop=(), late=False, **k):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            V.write_json(d / "manifest.json", dict(key="q", jobs=["ours_a", "ours_MODE0_p0_A", "report"], code={**code, **k.pop("code", {})}))
            V.write_json(d / "ours_a.json", {})
            (d / "report.md").write_text("x")
            V.write_json(d / "report.json", dict(dict(version="v5.28", manifest="q", development=False, readings={c: dict(r=dict(agree=c not in off)) for c in cells if c not in drop}), **k))
            if late:
                os.utime(d / "ours_a.json", (time.time() + 60,) * 2)
            for f in k.get("gone", ()):
                (d / f).unlink()
            return V.waits(d)
    ok("v5.28 with particles on the grid: the study may start, and its report is noted", len(folder()["report"]) == 64 and folder(off=("PAPER A", "MODE0 E"))["agree"]["PAPER A"] is False)
    ok("... not if they differ on R4 or P20, under either group, or the cell is missing", all(refused(lambda c=c: folder(off=(c,)), "does not agree", c) and refused(lambda c=c: folder(drop=(c,)), "does not agree", c) for c in ("R4 A", "R4 E", "P20 A", "P20 E")))
    ok("... not before v5.28 has ended", refused(lambda: folder(gone=("report.json",)), "not ended") and refused(lambda: folder(gone=("report.md",)), "not ended") and refused(lambda: folder(gone=("ours_a.json",)), "complete study") and refused(lambda: folder(late=True), "newer"))
    ok("... not from a development report, another launch or another filter", refused(lambda: folder(development=True), "complete study") and refused(lambda: folder(manifest="z"), "complete study") and refused(lambda: folder(code={"tools/recall_static/filters.py": "0"}), "filter has changed"))
    asked, keep = [], (V.waits, V.basis)
    V.waits, V.basis = lambda: asked.append(1) or V.fail("waits"), lambda *a: V.fail("went on")
    try:
        ok("the launch of the study asks before anything else", refused(lambda: V.make_manifest("/nowhere", {}, True), "waits") and asked == [1])
    finally:
        V.waits, V.basis = keep


def t_spec():
    ok("the constants of the code are the specification's", not refused(V.precheck))
    n = {p: len(V.jobs(p, V.launch({}, True))) for p in V.PARTS}
    launcher, text = ((V.ROOT / f).read_text(encoding="utf-8") for f in (V.LAUNCHER, V.SPEC))
    ok("the jobs the launcher announces, in the runner's order", all(f"#   {p:<9} {n[p]:>4}   " in launcher for p in V.PARTS) and f"for part in {' '.join(V.PARTS)}; do" in launcher)
    names = "|".join(("cla" + "ude", "g" + "pt", "op" + "us", "son" + "net", "as" + "tra", "anth" + "ropic", "open" + "ai"))
    ok("no file of this version names a model that wrote it", not re.search(rf"\b({names})\b", " ".join([launcher, text, *(p.read_text(encoding="utf-8") for p in (V.ROOT / "tools/recall_borrow").glob("*.py"))]), re.I))


def t_runner():
    ok("the study takes no settings", refused(lambda: V.launch(dict(streams="1"), True), "the study has"))
    ok("development does not write into a study's folder", all(refused(lambda d=d: V.check_launch(V.ROOT / d, False), "may not write") for d in ("figs/recall/s29/x", "figs/recall/s28", "figs/recall/s22/x")))
    ok("the study writes nowhere else", refused(lambda: V.check_launch("/tmp", True), "writes to"))
    keep, V.R.uncommitted = V.R.uncommitted, lambda root, paths: [f" M {p}" for p in paths if p.startswith("tools/recall_borrow")]
    try:
        ok("the study needs committed files, this package's too", refused(lambda: V.check_launch(V.ROOT / V.DIR, True), "committed", "tools/recall_borrow"))
    finally:
        V.R.uncommitted = keep
    b = V.basis(dict(streams="1"), False)
    ok("in the key: this package's code, v5.28's, v5.25's kernel, calib, the networks; not the readings", {*(f"tools/recall_borrow/{f}.py" for f in ("__init__", "laws", "discrepancy", "streams", "arms", "choice", "run_v529")), "tools/recall_memory/kernel.py", "tools/recall_static/filters.py",
       "tools/recall_static/choice.py", "tools/recall_compare/methods.py", "calib/**/*.py"} <= {*b["code"]} and len(b["source"]["networks"]) == 25 and not {*V.SUMMARY} & {*b["code"]})
    ok("... and the readings, the specification and the launcher beside it", {*V.SUMMARY, "tools/recall_static/readings.py", V.SPEC, V.LAUNCHER} <= {*V.beside()})
    ok("a change of code is seen", V.changed(b, dict(b, code=dict(b["code"], **{V.RUNS[1]: "0"}))) == [f"code {V.RUNS[1]}"] and not V.changed(b, dict(b, key="0")))


def t_launch():
    """A small development launch by the launcher in which a job fails, which is resumed; then with a winner that is made again."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}

    def go(**e):
        """The launcher with settings of development.  Never without one of them: with neither it would start the study."""
        assert e.get("BRPC_V529_DEV")
        return subprocess.run(["bash", str(V.ROOT / V.LAUNCHER)], env={**env, **e}, capture_output=True, text=True)
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x"
        ok("a development launch needs both settings", "together" in go(BRPC_V529_DEV="--streams 1").stderr)
        given = dict(BRPC_V529_DEV="--streams 2 --full 1 --kinds R20 --methods C-E --emulators A", BRPC_V529_OUT=str(out), BRPC_V529_WORKERS="1")
        (out / "ours_R20_s1081_k410_A.json").mkdir(parents=True)                         # no file can be put there: this job fails at its end
        r = go(**given)
        log = (out / "s29_v529_run.log").read_text() if (out / "s29_v529_run.log").is_file() else r.stderr
        ok("a job that fails is named and nothing goes on without it", r.returncode == 1 and "MISSING ours_R20_s1081_k410_A" in log and log.count("MISSING") == 1 and "PART rivals" not in log and "ALLDONE" in log and log.count(" rc=0 ") == 2)
        stamp = lambda: {p.name: p.stat().st_mtime_ns for p in out.glob("*.json")}
        before = stamp()
        (out / "ours_R20_s1081_k410_A.json").rmdir()
        r, now = go(**given), stamp()
        log = (out / "s29_v529_run.log").read_text()
        ok("the same command again: what is missing is run, the rest stays", r.returncode == 0 and all(now[k] == v for k, v in before.items() if "s1081" not in k) and {*now} == {"manifest.json", *(f"{n}.json" for n in V.read_json(out / "manifest.json")["jobs"])})
        ok("... in the order of the parts", log.rindex("DONE ours_") < log.index("DONE rivals_") < log.index("DONE selection") < log.index("DONE winner_R20_s1081") < log.index("DONE report"))
        text, j = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
        cell = j["readings"]["R20 A"]
        ok("the report: development, one cell with its readings, two rivals", "DEVELOPMENT" in text and "| Y, R20 A |" in text and "| T, R20 A |" in text and [*j["readings"]] == ["R20 A"] and (cell["y"]["all"]["n"], cell["y"]["later"]["n"]) == (2, 1))
        both = {j["selection"]["R20 A"][q] for q in ("Y", "T")}
        row = j["tables"]["R20 A"]["R20_s1080_k400"]
        ok("... each the lowest in its own score on the first stream, and they alone on the second", all(j["selection"]["R20 A"][q] == min((v[k], a) for a, v in row.items() if a.startswith("C-E"))[1] for q, k in CH.BY.items())
           and {a for a in j["tables"]["R20 A"]["R20_s1081_k410"] if a.startswith("C-E")} == both)
        ok("... the forecast scores of development", abs(row["recall"]["PRED"] / 1000 - 28.90) < 5 and row["recall"]["REV"] < row["own"]["REV"] < row["shifted"]["REV"])
        words = "".join(p.read_text() for p in out.glob("*.txt")) + log
        ok("no result in the log or in the jobs' words", not any(w in words for w in ("RMSE", "BETTER", "UNDECIDED", "HELPS", "prior", "warm-up")))
        (out / "winner_R20_s1081_k410_A.json").unlink()                                   # as if stopped after the choice
        r, before, now = go(**given), now, stamp()
        ok("a winner record that is made again after the report: the report is made again, the choice stays", r.returncode == 0 and {k for k in now if now[k] != before[k]} == {"winner_R20_s1081_k410_A.json", "report.json"})
        r = go(**given)
        ok("once more: nothing is run twice", r.returncode == 0 and now == stamp())
        r = go(**dict(given, BRPC_V529_DEV="--streams 2 --kinds R20 --methods C-E --emulators A"))
        ok("other settings in the same folder are refused", r.returncode == 1 and "manifest of other runs" in r.stderr)
        alone = lambda: subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_borrow.run_v529", "run", "report", "--out", str(out)], cwd=V.ROOT, env=env, capture_output=True, text=True)
        (out / "kernel_A.json").rename(out / "away")
        ok("without a job of an earlier part nothing goes on", "are not there yet" in alone().stderr)
        (out / "away").rename(out / "kernel_A.json")
        m = json.loads((out / "manifest.json").read_text())
        m["code"][V.RUNS[1]] = "0"
        (out / "manifest.json").write_text(json.dumps(m))
        ok("a job refuses to go on with other code", "changed since the launch" in alone().stderr)


TESTS = (t_laws, t_stores, t_returned, t_mixture, t_rows, t_look, t_arms, t_kernel, t_two, t_rivals, t_look_rivals, t_streams, t_scores, t_readings, t_left, t_report, t_choice, t_waits, t_spec, t_runner, t_launch)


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
