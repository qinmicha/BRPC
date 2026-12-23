"""Checks of v5.18, stage 1 (factory.py, designs.py, emulator.py, gate.py, run_v518.py, the launcher; specification docs/notes/v518_spec.md).
Run from the repository root:

    python -m tools.factory_des.test_v518 [t_hand ...]

Development seeds (9100 and above) only.  The gate stays blind: where a check runs the specified factory it prints whether two calculations of
the same thing agree, never a revenue, a throughput, a coarse / fine difference or how anything depends on theta; the gate's arithmetic is
checked on artificial numbers.  BRPC_V518_SMOKE = the folder of a development launch adds t_smoke.
faults_v518.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import warnings
from contextlib import redirect_stdout
from fractions import Fraction
from itertools import repeat
from pathlib import Path

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.stats import chi2, kstest, norm, poisson

from . import designs as D
from . import emulator as E
from . import factory as F
from . import gate as G
from . import reference as X
from . import run_v518 as RUN

DEV = 9100
LAUNCHER = RUN.ROOT / RUN.LAUNCHER
COUNTS = ("N", "lost", "waiting", "wip", "A", "S", "O", "received", "stock")
near = lambda a, b, tol=1e-9: bool(np.all(np.abs(np.asarray(a, float) - np.asarray(b, float)) <= tol))


def ok(what: str, cond, detail: str = "") -> None:
    print(("ok    " if cond else "FAIL  ") + what + (f"  [{detail}]" if detail and not cond else ""), flush=True)
    if not cond:
        raise SystemExit(1)


def refused(f, words: str) -> bool:
    try:
        with redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return words in str(e)
    return False


# ------------------------------------------------------------------------------------------------ hand-computed traces
def events(text: str) -> list:
    """'8: assembled 0@1, order 1' per line -> [(8.0, 'assembled', 0, 1), (8.0, 'order', 1, None)]"""
    out = []
    for line in text.strip().splitlines():
        t, rest = line.split(":")
        for e in rest.split(","):
            what, who = e.split()
            n, _, m = who.partition("@")
            out.append((float(t), what, int(n), int(m) if m else None))
    return out


# name: (R, Q, M1, M2, arrivals, assembly, cleaning, inspection, end, events, results).  All worked out on paper.
HAND = {
    "one customer at 0, W = 10, coarse: out at 5 + 10.625 + 10 = 25.625 min": (
        50, 50, 1, 1, [0], 5, 10.625, 10, 14400, """
        0: accepted 0, assemble 0@1
        5: assembled 0@1, clean 0@1
        15.625: cleaned 0@1, inspect 0@1
        25.625: shipped 0@1""",
        dict(A=1, S=1, O=0, stock=99, held=99 * 14400, work=[5, 10.625, 10], blocked=[0, 0, 0], Y=500 - 300 - 14400 - 198)),
    "blocking behind the cleaner, W = 16 (8, 17, 16)": (
        10, 10, 1, 1, [0, 0, 0], 8, 17, 16, 14400, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2
        8: assembled 0@1, clean 0@1, assemble 1@1
        16: assembled 1@1
        25: cleaned 0@1, inspect 0@1, clean 1@1, assemble 2@1
        33: assembled 2@1
        41: shipped 0@1
        42: cleaned 1@1, inspect 1@1, clean 2@1
        58: shipped 1@1
        59: cleaned 2@1, inspect 2@1
        75: shipped 2@1""",
        dict(A=3, S=3, O=0, work=[24, 51, 48], blocked=[9 + 9, 0, 0])),
    "a slow inspector: one shipment sets the whole line in motion at the same instant": (
        10, 10, 1, 1, [0, 0, 0, 0], 2, 3, 10, 14400, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2, accepted 3
        2: assembled 0@1, clean 0@1, assemble 1@1
        4: assembled 1@1
        5: cleaned 0@1, inspect 0@1, clean 1@1, assemble 2@1
        7: assembled 2@1
        8: cleaned 1@1
        15: shipped 0@1, inspect 1@1, clean 2@1, assemble 3@1
        17: assembled 3@1
        18: cleaned 2@1
        25: shipped 1@1, inspect 2@1, clean 3@1
        28: cleaned 3@1
        35: shipped 2@1, inspect 3@1
        45: shipped 3@1""",
        dict(A=4, S=4, work=[8, 12, 40], blocked=[1 + 8 + 8, 7 + 7 + 7, 0])),
    "two cleaners end at the same instant as the inspector: cleaner 1 goes first, with the later customer": (
        10, 10, 2, 1, [0, 0, 0], 1, [3, 12, 10], [10, 5, 5], 14400, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2
        1: assembled 0@1, clean 0@1, assemble 1@1
        2: assembled 1@1, clean 1@2, assemble 2@1
        3: assembled 2@1
        4: cleaned 0@1, inspect 0@1, clean 2@1
        14: cleaned 2@1, cleaned 1@2, shipped 0@1, inspect 2@1
        19: shipped 2@1, inspect 1@1
        24: shipped 1@1""",
        dict(A=3, S=3, blocked=[1, 5, 0])),
    "three cleaners, one inspector: finished bicycles leave in the order in which they were finished (1, 2, 3, 0)": (
        10, 10, 3, 1, [0, 0, 0, 0], 1, [20, 5, 9, 11], 8, 14400, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2, accepted 3
        1: assembled 0@1, clean 0@1, assemble 1@1
        2: assembled 1@1, clean 1@2, assemble 2@1
        3: assembled 2@1, clean 2@3, assemble 3@1
        4: assembled 3@1
        7: cleaned 1@2, inspect 1@1, clean 3@2
        12: cleaned 2@3
        15: shipped 1@1, inspect 2@1
        18: cleaned 3@2
        21: cleaned 0@1
        23: shipped 2@1, inspect 3@1
        31: shipped 3@1, inspect 0@1
        39: shipped 0@1""",
        dict(A=4, S=4, blocked=[3, 3 + 5 + 10, 0])),
    "the lowest free machine, not the one that has waited longest": (
        10, 10, 2, 2, [0, 3, 40], 2, [20, 5, 10], [1, 14, 10], 14400, """
        0: accepted 0, assemble 0@1
        2: assembled 0@1, clean 0@1
        3: accepted 1, assemble 1@1
        5: assembled 1@1, clean 1@2
        10: cleaned 1@2, inspect 1@1
        22: cleaned 0@1, inspect 0@2
        23: shipped 0@2
        24: shipped 1@1
        40: accepted 2, assemble 2@1
        42: assembled 2@1, clean 2@1
        52: cleaned 2@1, inspect 2@1
        62: shipped 2@1""",
        dict(A=3, S=3, blocked=[0, 0, 0])),
    "six places: the eighth and ninth customer of nine at 0 are lost; an arrival at the instant a place becomes free is not": (
        50, 50, 1, 1, [0] * 9 + [5, 5, 10, 15.625], 5, 10.625, 10, 20, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2, accepted 3, accepted 4, accepted 5, accepted 6, lost 7, lost 8
        5: assembled 0@1, clean 0@1, assemble 1@1, accepted 9, lost 10
        10: assembled 1@1, lost 11
        15.625: cleaned 0@1, inspect 0@1, clean 1@1, assemble 2@1, accepted 12""",
        dict(N=13, lost=4, waiting=6, wip=3, A=3, S=0, work=[14.375, 15, 4.375], blocked=[5.625, 0, 0])),
    "out of stock twice, R = 1, Q = 2: orders at issues 2, 4, 6, each 480 min on the way": (
        1, 2, 1, 1, [0] * 6, 5, 5, 5, 14400, """
        0: accepted 0, assemble 0@1, accepted 1, accepted 2, accepted 3, accepted 4, accepted 5
        5: assembled 0@1, clean 0@1, assemble 1@1, order 1
        10: assembled 1@1, cleaned 0@1, inspect 0@1, clean 1@1, assemble 2@1
        15: assembled 2@1, cleaned 1@1, shipped 0@1, inspect 1@1, clean 2@1
        20: cleaned 2@1, shipped 1@1, inspect 2@1
        25: shipped 2@1
        485: delivery 1, assemble 3@1, order 2
        490: assembled 3@1, clean 3@1, assemble 4@1
        495: assembled 4@1, cleaned 3@1, inspect 3@1, clean 4@1
        500: cleaned 4@1, shipped 3@1, inspect 4@1
        505: shipped 4@1
        965: delivery 2, assemble 5@1, order 3
        970: assembled 5@1, clean 5@1
        975: cleaned 5@1, inspect 5@1
        980: shipped 5@1
        1445: delivery 3""",
        dict(A=6, S=6, O=3, received=3, stock=3, held=10 + 5 + 5 + 480 + 3 * 12955, Y=3000 - 1800 - 150 - 14400 - 0.2 * 39365 / 1440)),
    "three orders outstanding, R = 2, Q = 1; a delivery at the instant a service ends": (
        2, 1, 1, 1, [0] * 5, 5, 5, 5, 14400, """
        0: accepted 0, assemble 0@1, order 1, accepted 1, accepted 2, accepted 3, accepted 4
        5: assembled 0@1, clean 0@1, assemble 1@1, order 2
        10: assembled 1@1, cleaned 0@1, inspect 0@1, clean 1@1, assemble 2@1, order 3
        15: assembled 2@1, cleaned 1@1, shipped 0@1, inspect 1@1, clean 2@1
        20: cleaned 2@1, shipped 1@1, inspect 2@1
        25: shipped 2@1
        480: delivery 1, assemble 3@1, order 4
        485: delivery 2, assembled 3@1, clean 3@1, assemble 4@1, order 5
        490: delivery 3, assembled 4@1, cleaned 3@1, inspect 3@1, clean 4@1
        495: cleaned 4@1, shipped 3@1, inspect 4@1
        500: shipped 4@1
        960: delivery 4
        965: delivery 5""",
        dict(A=5, S=5, O=5, received=5, stock=3, held=10 + 5 + 470 + 10 + 3 * 13435)),
    "the end: a bicycle ready at exactly 14400 min is not shipped, its material is paid": (
        50, 50, 1, 1, [14374.375], 5, 10.625, 10, 14400, """
        14374.375: accepted 0, assemble 0@1
        14379.375: assembled 0@1, clean 0@1
        14390: cleaned 0@1, inspect 0@1""",
        dict(A=1, S=0, wip=1, work=[5, 10.625, 10], held=100 * 14374.375 + 99 * 25.625, Y=-300 - 14400 - 0.2 * (1440000 - 25.625) / 1440)),
    "... an eighth of a minute earlier it is": (
        50, 50, 1, 1, [14374.25], 5, 10.625, 10, 14400, """
        14374.25: accepted 0, assemble 0@1
        14379.25: assembled 0@1, clean 0@1
        14389.875: cleaned 0@1, inspect 0@1
        14399.875: shipped 0@1""",
        dict(A=1, S=1, wip=0)),
    "an order counts when placed, a delivery due at exactly 14400 min does not come; an arrival at the end is none": (
        1, 1, 1, 1, [13920, 14400], 5, 10.625, 10, 14400, """
        13920: accepted 0, assemble 0@1, order 1
        13925: assembled 0@1, clean 0@1
        13935.625: cleaned 0@1, inspect 0@1
        13945.625: shipped 0@1""",
        dict(A=1, S=1, O=1, received=0, stock=1, held=2 * 13920 + 480, Y=500 - 300 - 50 - 14400 - 0.2 * 28320 / 1440)),
}


def t_hand():
    """Both simulators and the recursions on the traces worked out by hand."""
    for name, (R, Q, M1, M2, arrivals, *times, end, text, want) in HAND.items():
        n, log = len(arrivals), []
        times = [np.broadcast_to(np.asarray(v, float), n) for v in times]
        r = F.simulate(R, Q, M1, M2, arrivals, *times, end=end, log=log)
        refs = [X.reference(R, Q, M1, M2, arrivals, *times, end=end, unit=u) for u in (float, X.exact)]
        r["Y"] = F.revenue(r, M1, M2)
        for v in refs:
            v["Y"] = F.revenue(v, M1, M2)
        wrong = [k for k, v in want.items() if not all(near(z[k], v) for z in (r, *refs) if k != "Y" or end == F.END)]
        inside = [t for t in arrivals if t < end]
        ok(f"{name}: {len(log)} events", log == events(text) and all(v["log"] == log for v in refs) and not wrong
           and X.equations(log, R, Q, M1, M2, inside, *(v[:len(inside)] for v in times), end=end) == [], f"wrong: {wrong}")
    one = [np.array([v]) for v in (5.0, 10.0, 5.0)]
    want = events("0: accepted 0, assemble 0@1\n5: assembled 0@1, clean 0@1\n75: cleaned 0@1, inspect 0@1\n80: shipped 0@1")
    v = X.reference(50, 50, 1, 1, [0], *one, points={0: [3, 7]}, unit=X.exact)
    log = []
    F.simulate(50, 50, 1, 1, [0], one[0], one[1] + 30 * 2, one[2], log=log)
    ok("a cleaning of 10 min that fails after 3 and 7 productive minutes: down 8-38 and 42-72, done at 5 + 10 + 2 x 30 = 75", v["log"] == want == log
       and v["down"] == [(8.0, "failure", 0, 1), (38.0, "repaired", 0, 1), (42.0, "failure", 0, 1), (72.0, "repaired", 0, 1)]
       and v["failed"] == {0: 2})
    v = X.reference(50, 50, 1, 1, [0], *one, points={0: [3, 10]}, unit=X.exact)
    ok("... a failure due at the very instant of completion: completion wins, one failure, done at 45", v["failed"] == {0: 1}
       and (45.0, "cleaned", 0, 1) in v["log"] and v["down"][-1] == (38.0, "repaired", 0, 1))
    two = [np.full(2, x) for x in (5.0, 10.0, 5.0)]
    v = X.reference(50, 50, 1, 1, [0, 50], *two, clocks=[iter([14.0, 1e6])], unit=X.exact)
    ok("... a cleaner that fails after 14 productive minutes: 10 with customer 0, none while it is idle from 15 to 55, the failure 4 min into "
       "customer 1",
       v["down"] == [(59.0, "failure", 1, 1), (89.0, "repaired", 1, 1)] and (95.0, "cleaned", 1, 1) in v["log"])


# ------------------------------------------------------------------------------------------------ against the independent simulator
def random_design(g, box=None) -> F.Design:
    b = box or (*D.BOX.values(), D.THETA)
    return F.Design(*(int(g.integers(lo, hi + 1)) for lo, hi in b))


def compare(x, t, times, points=None, **kw) -> list:
    """What differs between factory.simulate and the reference: bit for bit with the reference in doubles; with exact time and explicit
    failures (points) every event within 1e-9 min and in the same order, and the recursions."""
    log, bad = [], []
    r = F.simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=log, **kw)
    v = X.reference(x.R, x.Q, x.M1, x.M2, t, *times, **kw)
    if v["log"] != log or any(r[k] != v[k] for k in COUNTS) or not near(r["held"], v["held"], 1e-6) or not near(r["work"], v["work"], 1e-7) \
            or not near(r["blocked"], v["blocked"], 1e-7):
        bad.append("the reference in doubles")
    bad += X.equations(log, x.R, x.Q, x.M1, x.M2, t, *times, **kw)[:3]
    if points is not None:
        k = np.array([len(points.get(n, ())) for n in range(len(t))])
        w = X.reference(x.R, x.Q, x.M1, x.M2, t, times[0], times[1] - 30.0 * k, times[2], points=points, unit=X.exact, **kw)
        if any(r[c] != w[c] for c in COUNTS) or not near(r["held"], w["held"], 1e-5) or not near(r["work"], w["work"], 1e-6) \
                or not near(r["blocked"], w["blocked"], 1e-6) or not alike(log, w["log"]):
            bad.append("the reference in exact time")
        if any(w["failed"].get(n, 0) != k[n] for t_, what, n, _ in log if what == "cleaned"):
            bad.append("the number of failures")
    return bad


def alike(a: list, b: list, tol: float = 1e-9) -> bool:
    """The same events within tol.  Events closer than tol may change places (a sum rounded in doubles, equal in exact time) and then a free
    machine of the same stage may be another one; the order of the customers at every stage may not."""
    kinds = lambda v: {k: [e[2] for e in v if e[1] == k] for k in {e[1] for e in v}}
    at = {(e[1], e[2]): e[0] for e in b}
    if len(a) != len(b) or kinds(a) != kinds(b) or not all(abs(at[e[1], e[2]] - e[0]) <= tol for e in a):
        return False
    gaps = [y[0] - x[0] for v in (a, b) for x, y in zip(v, v[1:]) if y[0] != x[0]]
    return min(gaps, default=1.0) <= tol or [e[1:] for e in a] == [e[1:] for e in b]


def failure_points(g, works, k) -> dict:
    """k_n failures at uniform productive minutes of the cleaning n (multiples of 2^-20, inside it)."""
    out = {}
    for n in np.flatnonzero(k):
        top = int(works[n] * 2 ** 20) - 1
        out[int(n)] = sorted(float(v) / 2 ** 20 for v in g.choice(np.arange(1, top), int(k[n]), replace=False)) if top < 5_000_000 else \
            sorted({float(int(v)) / 2 ** 20 for v in g.uniform(1, top, int(k[n]))})
    return out


def t_random():
    """Event by event against reference.py and the recursions: physical designs, designs far from the box, and times on a coarse lattice, where
    nearly everything happens at the same instants."""
    g, n, ev, ties = np.random.default_rng([DEV, 1]), 0, 0, 0
    for i in range(60):
        x = random_design(g)
        t = F.arrival_times(x.theta, DEV, i, 0)
        z = F.shocks(DEV, i, 0, len(t))
        a, d, ins = F.fine_times(x.W, z, mtbf=math.inf)
        for times, pts in ((F.coarse_times(x.W, len(t)), {}), (F.fine_times(x.W, z), None)):
            if pts is None:                                      # the K the production draws, placed at random inside the cleanings
                k = np.rint((times[1] - d) / F.REPAIR).astype(int)
                pts = failure_points(g, d, k)
                times = (times[0], d + 30.0 * k, times[2])
            bad = compare(x, t, times, pts)
            n += 1
            if bad:
                ok(f"design {i}: {x}", False, "; ".join(bad))
    ok(f"{n} runs of 60 random designs of the box, coarse and fine: event log and counts equal the reference's bit for bit in doubles, and in exact "
       f"time with every failure and repair as an event of its own; the recursions hold", True)
    for i in range(300):
        x = random_design(g, ((1, 40), (0, 12), (1, 4), (1, 4), (1, 12), (1, 40)))
        kw = dict(end=float(g.choice([700.0, 3000.0])), lead=float(g.choice([37.5, 480.0, 5.0])), places=int(g.integers(1, 9)))
        m = int(1.5 * kw["end"] / x.theta) + 5
        t = np.cumsum(x.theta * g.exponential(size=m))
        t = t[t < kw["end"]]
        times = [x.W * f * g.gamma(2.0, 0.5, len(t)) + 0.01 for f in (0.5, 1.0, 1.0)]
        bad = compare(x, t, times, {}, **kw)
        if bad:
            ok(f"odd design {i}: {x} {kw}", False, "; ".join(bad))
    ok("300 designs far outside the box (stock 0 + 1 to 12 + 12 kits, 1-4 machines, 1-8 places, lead times 5, 37.5 and 480 min): the same", True)
    for i in range(400):
        x = random_design(g, ((1, 1), (0, 5), (1, 4), (1, 3), (1, 5), (1, 1)))
        kw = dict(end=float(g.integers(60, 400)), lead=float(g.integers(1, 30)), places=int(g.integers(1, 7)))
        t = np.sort(g.integers(0, int(kw["end"]), int(g.integers(5, 200)))).astype(float)
        times = [g.integers(1, h, len(t)).astype(float) for h in g.integers(2, 9, 3)]
        log = []
        bad = compare(x, t, times, {}, **kw)
        F.simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=log, **kw)
        ev += len(log)
        ties += len(log) - len({e[0] for e in log})
        if bad:
            ok(f"lattice design {i}: {x} {kw}", False, "; ".join(bad))
    ok(f"400 designs with whole minutes everywhere ({100 * ties / ev:.0f} % of {ev} events share their instant with another one): the same", True)
    x = F.Design(10, 60, 2, 2, 60, 9)
    t = F.arrival_times(x.theta, DEV, 0, 0)
    times = F.coarse_times(x.W, len(t))
    log = []
    F.simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=log)
    i = next(k for k, e in enumerate(log) if e[1] == "inspect")
    late, less = list(log), [e for e in log if e[1:3] != ("shipped", 0)]
    late[i] = (log[i][0] + 1e-6, *log[i][1:])
    ok("the recursions notice one inspection that starts a microminute late, one shipment left out, one lost customer called accepted",
       all(X.equations(v, x.R, x.Q, x.M1, x.M2, t, *times) for v in (late, less, [*log, (1.0, "lost", 0, None)])))


# ------------------------------------------------------------------------------------------------ failures
def tail(x, k: int) -> np.ndarray:
    return np.array([np.sum(x == j) for j in range(k)] + [np.sum(x >= k)], float)


def law_of(k, lam, m: int) -> float:
    """p value of the counts k against independent Poisson(lam_n), classes 0 .. m - 1 and m or more, within thirds of lam."""
    stat, df = 0.0, 0
    for part in np.array_split(np.argsort(lam), 3):
        want = np.array([poisson.pmf(j, lam[part]).sum() for j in range(m)] + [poisson.sf(m - 1, lam[part]).sum()])
        stat, df = stat + ((tail(k[part], m) - want) ** 2 / want).sum(), df + m
    return float(chi2.sf(stat, df))


def t_failures():
    """The process of the specification (each cleaner has a clock of productive time, exponential from failure to failure) = D + 30 K."""
    g, bad, seen = np.random.default_rng([DEV, 2]), [], 0
    for i in range(40):
        x = random_design(g)
        t = F.arrival_times(x.theta, DEV, 1000 + i, 0)
        a, d, ins = F.fine_times(x.W, F.shocks(DEV, 1000 + i, 0, len(t)), mtbf=math.inf)
        mean = float(g.choice([480.0, 60.0, 15.0]))
        clocks = [map(lambda _: float(int(g.exponential(mean) * 2 ** 30) + 1) / 2 ** 30, repeat(0)) for _ in range(x.M1)]
        v = X.reference(x.R, x.Q, x.M1, x.M2, t, a, d, ins, clocks=clocks, unit=X.exact)
        k = np.array([v["failed"].get(n, 0) for n in range(len(t))])
        log = []
        r = F.simulate(x.R, x.Q, x.M1, x.M2, t, a, d + 30.0 * k, ins, log=log)
        seen += int(k.sum())
        bad += [i] * (not alike(log, v["log"]) or any(r[c] != v[c] for c in COUNTS) or not near(r["work"], v["work"], 1e-6))
    ok(f"path by path: 40 factories with explicit clocks (mean 480, 60 and 15 productive min; {seen} failures, exact time) give the trace of the "
       f"event loop fed with D + 30 K, K = the failures counted in each cleaning", not bad and seen > 2000, str(bad))
    for mean, m, runs, count in ((480.0, 2, 8, 6000), (20.0, 5, 3, 4000)):
        K, L, nxt = [], [], []
        for i in range(runs):
            M1 = 1 + i % 3
            n = count + 50
            d = 15.0 * np.exp(0.29 * g.standard_normal(n) - 0.29 ** 2 / 2)
            clocks = [map(lambda _: float(g.exponential(mean)), repeat(0)) for _ in range(M1)]
            v = X.reference(10 ** 7, 1, M1, 2, np.zeros(n), np.full(n, 3.0), d, np.full(n, 9.0), clocks=clocks, places=n, end=1e9)
            k = np.array([v["failed"].get(j, 0) for j in range(n)])
            by = {j: c for _, what, j, c in v["log"] if what == "clean"}
            K.append(k[:count])
            L.append(d[:count] / mean)
            e = (K[-1] - L[-1]) / np.sqrt(L[-1])
            nxt += [e[p] * e[q] for c in range(1, M1 + 1) for p, q in zip(*(lambda s: (s[:-1], s[1:]))([j for j in range(count) if by[j] == c]))]
        k, lam = np.concatenate(K), np.concatenate(L)
        z = (k.sum() - lam.sum()) / math.sqrt(lam.sum())
        slope = ((k - lam) * (lam - lam.mean())).sum() / math.sqrt((lam * (lam - lam.mean()) ** 2).sum())
        zn = float(np.mean(nxt) * math.sqrt(len(nxt)) / np.std(nxt))
        p = law_of(k, lam, m)
        ok(f"in law, mean {mean:g} min: K given D over {len(k)} cleanings is Poisson(D / {mean:g}) (p {p:.2f}; total z {z:.1f}; dependence on D z "
           f"{slope:.1f}), independent of the same cleaner's bicycle before (z {zn:.1f})",
           p > 1e-3 and max(abs(z), abs(slope), abs(zn)) < 3.5)
    lam = 15.0 * np.exp(0.29 * g.standard_normal(200000)) / 480.0
    u = np.random.default_rng([DEV, 3]).random(200000)
    k = F.failure_count(u, lam)
    want = [next(j for j in range(99) if a < poisson.cdf(j, b)) for a, b in zip(u[:3000], lam[:3000])]
    big = F.failure_count(u[:20000], np.full(20000, 55.0))
    ok(f"the K the simulator draws: the smallest k with u < P(K <= k), scipy's quantile, the same law (p {law_of(k, lam, 2):.2f}); also for large "
       f"means and for u next to 1", (k[:3000] == want).all() and (k == poisson.ppf(u, lam)).all() and law_of(k, lam, 2) > 1e-3
       and (big == poisson.ppf(u[:20000], 55.0)).all() and F.failure_count([np.nextafter(1.0, 0.0)] * 3, [0.0, 0.03, 3.0]).max() < 40
       and F.failure_count([0.0, 0.5, 0.999], [0.0, 0.0, 0.0]).tolist() == [0, 0, 0])


# ------------------------------------------------------------------------------------------------ random numbers
def t_shocks():
    """Streams, laws, indices; one after the other from numpy's generator, without factory.py's functions."""
    raw = lambda tag, i=7, r=3: np.random.Generator(np.random.PCG64(np.random.SeedSequence([DEV, i, r, tag])))
    e, t, want = raw(1), 0.0, []
    while True:
        t += 4 * e.standard_exponential()
        if t >= 14400:
            break
        want.append(t)
    got = F.arrival_times(4, DEV, 7, 3)
    ok(f"arrivals: running sums of 4 x the draws of default_rng([seed, design, rep, 1]), the first after one gap, those before 14400 ({len(want)})",
       len(got) == len(want) and near(got, want) and (np.diff(got) > 0).all() and got[0] > 0)
    n, W = len(got), 13.0
    z = [raw(k).standard_normal(n) for k in (2, 3, 4)]
    u, s = raw(5).random(n), math.sqrt(math.log(1.09))
    dur = [m * np.exp(s * v - math.log(1.09) / 2) for m, v in zip((W / 2, W, W), z)]
    k = poisson.ppf(u, dur[1] / 480)
    a = F.fine_times(W, F.shocks(DEV, 7, 3, n))
    ok("service times: tags 2, 3, 4 = assembly, cleaning, inspection, tag 5 = failures; exp(N(log mean - log 1.09 / 2, log 1.09)), means W/2, W, W; "
       "cleaning + 30 K", near(a[0], dur[0]) and near(a[1], dur[1] + 30 * k) and near(a[2], dur[2]) and k.max() >= 1)
    ok("... coarse: W/2, 17 W/16, W", [v.tolist() for v in F.coarse_times(W, 5)] == [[6.5] * 5, [13.8125] * 5, [13.0] * 5])
    m = 400000
    z = [F.generator(DEV, 1, 0, w).standard_normal(m) for w in ("assembly", "cleaning", "inspection")]
    a, c, i = F.fine_times(12.0, (*z, F.generator(DEV, 1, 0, "failures").random(m)), mtbf=math.inf)
    gaps = np.diff(F.arrival_times(1, DEV, 2, 0, end=200000.0), prepend=0.0)
    ok("... over 400,000 customers: means W/2, W, W and coefficient of variation 0.30 to 0.3 %, log variance log 1.09, normal logs; gaps exponential "
       "of mean theta",
       all(abs(v.mean() / q - 1) < 0.003 and abs(v.std() / v.mean() / 0.30 - 1) < 0.01 and abs(np.log(v).var() / math.log(1.09) - 1) < 0.01
                         and kstest(np.log(v[:50000]), norm(math.log(q) - math.log(1.09) / 2, s).cdf).pvalue > 1e-3
           for v, q in ((a, 6), (c, 12), (i, 12)))
       and kstest(gaps, "expon").pvalue > 1e-3)
    c = F.fine_times(12.0, (*z, F.generator(DEV, 1, 0, "failures").random(m)))[1]
    ok("... the mean of a cleaning with its repairs is the coarse one, 17 W/16 (to 0.3 %)", abs(c.mean() / (17 * 12 / 16) - 1) < 0.003)
    both = np.corrcoef([*(v[:len(gaps)] for v in z), F.generator(DEV, 1, 0, "failures").random(len(gaps)), gaps[:m]])
    ok("... the five streams are uncorrelated", np.abs(both - np.eye(5)).max() < 5 / math.sqrt(len(gaps)))
    ok("the shocks of a customer do not depend on how many customers there are, and neither do his failures", all(
        np.array_equal(p[:40], q) for p, q in zip(F.shocks(DEV, 7, 3, 900), F.shocks(DEV, 7, 3, 40)))
       and np.array_equal(F.fine_times(W, F.shocks(DEV, 7, 3, 900))[1][:40], F.fine_times(W, F.shocks(DEV, 7, 3, 40))[1]))
    seen, real = [], F.simulate
    x = F.Design(15, 50, 1, 1, 50, 5)                    # many customers are lost here
    try:
        F.simulate = lambda *v, **kw: (seen.append((v, kw)), real(*v, **kw))[1]
        for kind, y, r in (("coarse", x, 3), ("fine", x, 3), ("fine", x._replace(M1=3, M2=2, R=90), 3), ("fine", x, 4),
                           ("coarse", x._replace(W=11), 3)):
            F.run(kind, y, DEV, 7, r, log=[])
    finally:
        F.simulate = real
    (co, _), (fi, fk), (other, _), (rep, _), (w11, _) = seen
    ok("a coarse and a fine run of the same design and replication get the very same arrivals; another replication other ones; a fine run gets the "
       "same service times whatever M1, M2 and R are", np.array_equal(co[4], fi[4]) and np.array_equal(co[4], w11[4])
       and not np.array_equal(fi[4][:20], rep[4][:20]) and all(np.array_equal(p, q) for p, q in zip(fi[4:], other[4:])))
    ok("... and the design's R, Q, M1, M2 in their places", co[:4] == (50, 50, 1, 1) and other[:4] == (90, 50, 3, 2))
    at = {(e[1], e[2]): e[0] for e in fk["log"]}
    lost, served = [n for w, n in at if w == "lost"], [n for w, n in at if w == "shipped"]
    ok("... shocks belong to the potential customer: with customers lost in between, customer n is served with the n-th draw of every stream",
       len(lost) > 100 and min(lost) < max(served) and all(near([at["assembled", n] - at["assemble", n], at["cleaned", n] - at["clean", n],
                                                                 at["shipped", n] - at["inspect", n]], [fi[5][n], fi[6][n], fi[7][n]])
                                                           for n in served))
    ok("the same run twice: the same numbers and events; another seed, design or replication: not",
       F.run("fine", x, DEV, 7, 3) == F.run("fine", x, DEV, 7, 3)
       and len({F.run("fine", x, *v)["held"] for v in ((DEV, 7, 3), (DEV + 1, 7, 3), (DEV, 8, 3), (DEV, 7, 4))}) == 4)
    code = (f"import hashlib\nfrom tools.factory_des import factory as F\nlog = []\nr = F.run('fine', F.Design(*{tuple(x)}), {DEV}, 7, 3, log=log)\n"
            "print(hashlib.sha256(repr((r, log)).encode()).hexdigest())")
    out = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RUN.ROOT).stdout for _ in range(2)]
    ok("... and in two other processes: the same digest of counts and events", out[0] == out[1] and len(out[0].strip()) == 64)
    ok("neither coarse nor fine: refused", isinstance(caught(lambda: F.run("Fine", x, DEV, 7, 3)), ValueError))


def caught(f):
    try:
        f()
    except Exception as e:                               # noqa: BLE001
        return e
    return None


def stops(f) -> bool:
    return refused(f, "")


# ------------------------------------------------------------------------------------------------ mechanisms switched off, limiting cases
def t_same():
    """Without variability, failures and the downtime allowance the two factories are one."""
    g, bad, alone = np.random.default_rng([DEV, 4]), [], {"cv": 0, "mtbf": 0, "allowance": 0}
    for i in range(60):
        x = random_design(g)
        t = F.arrival_times(x.theta, DEV, 2000 + i, 0)
        z, logs = F.shocks(DEV, 2000 + i, 0, len(t)), {}
        for name, times in dict(coarse=F.coarse_times(x.W, len(t), allowance=0.0), fine=F.fine_times(x.W, z, cv=0.0, mtbf=math.inf),
                                cv=F.fine_times(x.W, z, mtbf=math.inf), mtbf=F.fine_times(x.W, z, cv=0.0),
                                allowance=F.coarse_times(x.W, len(t))).items():
            logs[name] = []
            r = F.simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=logs[name])
            logs[name].append(r)
        bad += [i] * (logs["coarse"] != logs["fine"])
        for k in alone:
            alone[k] += logs[k] != logs["coarse"]
    ok("60 random designs: traces, counts and machine times agree exactly", not bad, str(bad))
    ok("... and each of the three mechanisms alone changes the trace (in all 60 designs)", set(alone.values()) == {60}, str(alone))


def t_limits():
    """Factories with an answer in closed form."""
    n, bad = 0, []
    for i in range(40):                                  # customers that never meet
        x = random_design(np.random.default_rng([DEV, 5, i]))
        t = F.arrival_times(4000.0, DEV, 3000 + i, 0)
        for times in (F.coarse_times(x.W, len(t)), F.fine_times(x.W, F.shocks(DEV, 3000 + i, 0, len(t)))):
            log, through = [], np.sum(times, axis=0)
            if len(t) and np.diff(t, append=1e9).min() > through.max():
                r = F.simulate(x.R, x.Q, x.M1, x.M2, t, *times, log=log)
                out = [e[0] for e in log if e[1] == "shipped"]
                n += 1
                bad += [i] * (not near(out, (t + through)[t + through < F.END]) or r["lost"] != 0 or max(r["blocked"]) > 0 or r["S"] != len(out))
    ok(f"theta = 4000 min, nobody meets ({n} runs, coarse and fine): every customer is out after exactly the sum of his three service times "
       f"(coarse 41 W / 16), none is lost, nothing is blocked", n > 60 and not bad and near(sum(v[0] for v in F.coarse_times(16, 1)), 41))
    bad = []
    for W in (10, 12, 15):                               # always somebody waiting, always a kit (R + 1 > 480 / (W / 2))
        for M1 in (1, 2, 3):
            for M2 in (1, 2, 3):
                t = F.arrival_times(0.05, DEV, 4000, 0)
                r = F.simulate(100, 100, M1, M2, t, *F.coarse_times(W, len(t)))
                p = max(W / 2, 17 * W / 16 / M1, W / M2)
                want = (F.END - t[0] - 41 * W / 16) / p + 1
                bad += [(W, M1, M2)] * bool(abs(r["S"] - want) > 3)
                if M1 == M2 == 1:
                    bad += ["exact"] * bool(r["S"] != sum(t[0] + 1.5 * W + 17 * W / 16 * k < F.END for k in range(1, 5000)))
    ok("theta = 0.05 min, coarse, all 9 crews, W 10, 12, 15: one bicycle per W max(1/2, 17/(16 M1), 1/M2) min, within 3 bicycles of the closed form; "
       "with one cleaner and one inspector exactly those with t_1 + 3 W / 2 + 17 W n / 16 < 14400", not bad, str(bad))
    t = F.arrival_times(0.05, DEV, 4001, 0)
    log = []
    F.simulate(50, 100, 3, 3, t, *F.coarse_times(10, len(t)), log=log)
    s = np.array([e[0] for e in log if e[1] == "assemble"])
    ok("... short of kits (R = 50, Q = 100, W = 10, three and three): after the first 100 every 100 issues take 480 + (100 - 50 - 1) x 5 = 725 min",
       len(s) > 1000 and near(s[200:] - s[100:-100], 725.0, 1e-7))
    n = 150000                                           # one cleaner, one inspector, a bicycle always ready: a transfer every max(C + 30 K, I)
    s2, W = math.log(1.09), 13.0
    z = np.random.default_rng([DEV, 6])
    for mtbf in (math.inf, 480.0, 60.0):
        a, c, i = F.fine_times(W, (*(z.standard_normal(n) for _ in range(3)), z.random(n)), mtbf=mtbf)
        log = []
        F.simulate(10 ** 9, 1, 1, 1, np.zeros(n), np.full(n, 1e-6), c, i, places=n, end=1e12, log=log)
        go = np.diff([e[0] for e in log if e[1] == "inspect"])
        law = norm(math.log(W) - s2 / 2, math.sqrt(s2))
        if mtbf == math.inf:
            want = 2 * W * norm.cdf(math.sqrt(s2 / 2))
        else:                                            # E max = integral of 1 - P(C + 30 K <= v) P(I <= v), first part = sum over K
            logc, v = np.linspace(law.ppf(1e-12), law.ppf(1 - 1e-12), 20001), np.linspace(1e-9, 600, 60001)
            both = [cumulative_trapezoid(law.pdf(logc) * poisson.pmf(k, np.exp(logc) / mtbf), logc, initial=0) for k in range(12)]
            inside = sum(np.interp(np.log(np.maximum(v - 30 * k, 1e-9)), logc, b) for k, b in enumerate(both))
            want = np.trapezoid(1 - inside * law.cdf(np.log(v)), v)
        zc = (go.mean() - want) / (go.std() / math.sqrt(len(go)))
        ok(f"fine, one cleaner and one inspector that never wait for bicycles, failures every {mtbf:g} min: mean time between transfers = E "
           f"max(cleaning with repairs, inspection)" + (" = 2 W Phi(sqrt(log(1.09) / 2)) = 1.1644 W" if mtbf == math.inf else "") + f" (z {zc:.1f})",
           abs(zc) < 3.5
           and (mtbf < math.inf or abs(want / W - 1.1644) < 1e-4))
    for rho in (0.9, 1.3):                               # one exponential server and six places: the loss formula of M/M/1/7
        n = 400000
        t, a = np.cumsum(z.exponential(1.0, n)), z.exponential(rho, n)
        log = []
        F.simulate(10 ** 9, 1, 1, 1, t, a, np.full(n, 1e-9), np.full(n, 1e-9), end=1e12, log=log)
        lost = np.zeros(n)
        lost[[e[2] for e in log if e[1] == "lost"]] = 1
        b = lost.reshape(100, -1).mean(1)
        want = (1 - rho) * rho ** 7 / (1 - rho ** 8)
        zc = (b.mean() - want) / (b.std(ddof=1) / 10)
        ok(f"exponential assembly at load {rho}, the rest instantaneous: the share of customers lost is that of M/M/1/7 (z {zc:.1f})", abs(zc) < 3.5)


# ------------------------------------------------------------------------------------------------ conservation laws and accounting
def replay(log: list, x: F.Design, N: int, end: float = F.END) -> dict:
    """The run told again from its events alone, checking every law at every instant: counts, stock and machine time, all by other sums than
    factory.simulate's (stock integral = sum over kits; machine time = sum over bicycles)."""
    stock, out, line, waiting, at = x.R + x.Q, 0, dict(assembler=set(), cleaner={}, inspector={}), [], {}
    c, wrong, last, integral = dict(lost=0, A=0, S=0, O=0, received=0, accepted=0), set(), 0.0, Fraction(x.R + x.Q) * Fraction(end)
    for t, what, n, m in log:
        if not last <= t < end:
            wrong.add("time")
        last = t
        at[what, n] = t
        if what == "accepted":
            waiting.append(n)
            c["accepted"] += 1
        elif what == "lost":
            c["lost"] += 1
            wrong |= {"lost with a free place"} if len(waiting) != 6 else set()
        elif what == "assemble":
            wrong |= {"not first come, first served"} if waiting.pop(0) != n else set()
            wrong |= {"assembler taken"} if line["assembler"] else set()
            line["assembler"].add(n)
            stock, c["A"] = stock - 1, c["A"] + 1
            integral -= Fraction(end) - Fraction(t)
        elif what == "order":
            out, c["O"] = out + 1, c["O"] + 1
            wrong |= {"order too early"} if stock + (out - 1) * x.Q > x.R else set()
        elif what == "delivery":
            stock, out, c["received"] = stock + x.Q, out - 1, c["received"] + 1
            integral += x.Q * (Fraction(end) - Fraction(t))
            wrong |= {"lead time"} if abs(t - at["order", n] - 480) > 1e-9 else set()
        elif what in ("clean", "inspect"):
            here = line["cleaner" if what == "clean" else "inspector"]
            wrong |= {"machine taken"} if m in here or not 1 <= m <= (x.M1 if what == "clean" else x.M2) else set()
            here[m] = n
            if what == "clean":
                line["assembler"].remove(n)
            else:
                line["cleaner"] = {k: v for k, v in line["cleaner"].items() if v != n}
        elif what == "shipped":
            c["S"] += 1
            wrong |= {"shipped by another machine"} if line["inspector"].pop(m) != n else set()
        if what in ("assemble", "order") and stock + out * x.Q <= x.R and what == "order":
            wrong.add("a second order was due")
        wrong |= {"stock below 0"} if stock < 0 else set()
        wrong |= {"stock above capacity"} if stock > x.R + x.Q else set()
        wrong |= {"more than six waiting"} if len(waiting) > 6 else set()
        inside = len(line["assembler"]) + len(line["cleaner"]) + len(line["inspector"])
        wrong |= {"bicycles"} if c["A"] - c["S"] != inside or c["accepted"] - c["A"] != len(waiting) else set()
    s = lambda what, n: min(at.get((what, n), end), end)
    going = lambda a, b: math.fsum(s(b, n) - s(a, n) for n in range(N) if (a, n) in at)
    return dict(c, N=N, wip=c["A"] - c["S"], waiting=len(waiting), stock=stock, held=float(integral), wrong=sorted(wrong),
                work=[going("assemble", "assembled"), going("clean", "cleaned"), going("inspect", "shipped")],
                blocked=[going("assembled", "clean"), going("cleaned", "inspect"), 0.0])


def t_accounts():
    """Every law at every instant, and revenue from the events alone."""
    g, bad, runs, outs = np.random.default_rng([DEV, 7]), [], 0, 0
    for i in range(80):
        x = random_design(g)
        for kind in F.KINDS:
            log = []
            r = F.run(kind, x, DEV, 5000 + i, 0, log=log)
            q = replay(log, x, r["N"])
            y = 500 * q["S"] - 300 * q["A"] - 50 * q["O"] - 4800 * (1 + x.M1 + x.M2) - q["held"] / 7200
            stock = [e for e in log if e[1] in ("assemble", "delivery")]
            outs += any(e[1] == "delivery" for e in stock)
            runs += 1
            bad += [(i, kind, q["wrong"])] * bool(q["wrong"] or any(r[k] != q[k] for k in COUNTS) or not near(r["held"], q["held"], 1e-6)
                                                  or not near(r["work"], q["work"], 1e-7) or not near(r["blocked"], q["blocked"], 1e-7)
                                                  or abs(r["Y"] - y) > 1e-6 or F.violations(r, x))
    ok(f"{runs} runs told again from their events: never a negative stock or one above R + Q, never more than six waiting, one bicycle per machine, "
       f"first come first served, orders when due and 480 min on the way, customers, bicycles and kits conserved at every instant",
       not bad, str(bad[:3]))
    ok("... revenue = 500 S - 300 A - 50 O - 4800 (1 + M1 + M2) - (kit-minutes) / 7200 from the events alone, the stock integral as a sum over kits, "
       "machine time as a sum over bicycles", not bad and outs > 100)
    x = F.Design(12, 60, 2, 1, 70, 8)
    r = F.run("fine", x, DEV, 1, 0)
    change = dict(customers=dict(lost=r["lost"] + 1), bicycles=dict(S=r["S"] - 1), kits=dict(received=r["received"] - 1), stock=dict(stock=-1),
                  places=dict(waiting=7), machines=dict(wip=5), orders=dict(O=r["O"] + 1), deliveries=dict(received=r["O"] + 1),
                  holding=dict(held=-1.0),
                  time=dict(work=[14401.0, 0.0, 0.0]))
    ok("violations(): nothing on a right run; each law names itself when its number is changed", F.violations(r, x) == []
       and all(k in F.violations(dict(r, **v), x) for k, v in change.items()) and len(change) == 10)
    real = F.violations
    try:
        F.violations = lambda *_: ["bicycles"]
        ok("... and a run that breaks one stops", isinstance(caught(lambda: F.run("coarse", x, DEV, 1, 0)), RuntimeError))
    finally:
        F.violations = real


# ------------------------------------------------------------------------------------------------ designs
def t_designs():
    A, used = D.hypercube(DEV), None
    boxes = ((10, 15), (50, 100), (1, 3), (1, 3), (50, 100), (1, 30))
    counts = [np.bincount(A[:, k])[lo:] for k, (lo, hi) in enumerate(boxes)]
    ok("training: 2,000 distinct rows of integers; every value of every input occurs 2000 / L times up to rounding, nothing outside the box",
       A.shape == (2000, 6) and A.dtype.kind == "i" and len({tuple(v) for v in A.tolist()}) == 2000
       and all(len(c) == hi - lo + 1 and c.min() >= math.floor(2000 / len(c)) and c.max() <= math.ceil(2000 / len(c)) and c.sum() == 2000
               for c, (lo, hi) in zip(counts, boxes)))
    r = np.corrcoef(A.T) - np.eye(6)
    ok("... the columns are shuffled independently of each other (largest correlation below 4.5 standard errors), the same for the same seed, other "
       "rows for another", np.abs(r).max() < 4.5 / math.sqrt(2000) and (D.hypercube(DEV) == A).all() and (D.hypercube(DEV + 1) != A).any())
    g, tries = np.random.default_rng([DEV, 0, 0, 0]), 0
    while True:
        tries += 1
        B = np.column_stack([lo + np.sort(np.arange(2000) * (hi - lo + 1) // 2000)[g.permutation(2000)] for lo, hi in boxes])
        if len({tuple(v) for v in B.tolist()}) == 2000:
            break
    ok("... from default_rng([seed, 0, 0, 0]); a hypercube with a repeated row is thrown away as a whole", (A == B).all())
    many = [D.hypercube(s) for s in range(9200, 9212)]
    ok("... twelve other seeds: distinct rows every time", all(len(np.unique(a, axis=0)) == 2000 for a in many))
    keep = D.BOX
    try:
        D.BOX = dict(W=(1, 2), R=(1, 3), M1=(1, 2), M2=(1, 1), Q=(1, 2))
        small = [D.hypercube(s, n=60) for s in range(9300, 9340)]
    finally:
        D.BOX = keep
    ok("... also where repeated rows are the rule (60 rows of 720)", all(len(np.unique(a, axis=0)) == 60 for a in small))
    a = D.gate_designs(DEV + 2, A)
    want = []
    for i in range(100):
        g = np.random.default_rng([DEV + 2, i, 0, 0])
        while True:
            v = [int(g.integers(lo, hi + 1)) for lo, hi in boxes[:5]] + [5 * (i % 6 + 1)]
            if v not in A.tolist():
                break
        want.append(v)
    ok("gate: 100 designs, design i from default_rng([seed, i, 0, 0]), W, R, M1, M2, Q uniform integers of the box; theta 5, 10, .., 30, 5, ..: 17 "
       "designs at 5-20 min, 16 at 25 and 30; none a training combination", a.tolist() == want and [int((a[:, 5] == v).sum()) for v in D.LEVELS]
       == [17, 17, 17, 17, 16, 16] and not {tuple(v) for v in a.tolist()} & {tuple(v) for v in A.tolist()})
    b = D.gate_designs(DEV + 2, [*A.tolist(), a[13].tolist(), a[70].tolist()])
    ok("... a combination that is taken is drawn again, the other designs stay", [i for i in range(100) if (a[i] != b[i]).any()] == [13, 70]
       and (a[:, 5] == b[:, 5]).all())
    x = np.vstack([D.gate_designs(s, []) for s in range(9400, 9440)])
    p = [chi2.sf(((np.bincount(x[:, k])[lo:] - len(x) / (hi - lo + 1)) ** 2 / (len(x) / (hi - lo + 1))).sum(), hi - lo)
         for k, (lo, hi) in enumerate(boxes[:5])]
    ok(f"... uniform over the box (smallest of five p values over 4,000 designs {min(p):.2f})", min(p) > 1e-3 and [x[:, k].min() for k in range(5)]
       == [b_[0] for b_ in boxes[:5]] and [x[:, k].max() for k in range(5)] == [b_[1] for b_ in boxes[:5]])


# ------------------------------------------------------------------------------------------------ emulator
def made_up(A, seed: int = 0, noise: float = 4000.0) -> np.ndarray:
    """Artificial dollars, four per design: a smooth formula of the inputs that is no factory; some are negative, one is 0."""
    g = np.random.default_rng([DEV, 8, seed])
    mu = 90000 * np.sin(A[:, 5] / 9.0) + 9000 * (A[:, 0] - 12) * (A[:, 2] - 2) - 300 * (A[:, 1] - 75) + 40000
    Y = mu[:, None] + noise * g.standard_normal((len(A), 4))
    Y[3, 1] = 0.0
    return Y


def t_emulator():
    import torch
    A = D.hypercube(DEV)
    Y = made_up(A)
    a, b = E.split(DEV + 1, 2000)
    order = np.random.default_rng([DEV + 1, 0, 0, 0]).permutation(2000)
    ok("split: 1,800 training and 200 validation designs, disjoint, from default_rng([network seed, 0, 0, 0])", len(a) == 1800 and len(b) == 200
       and sorted([*a, *b]) == list(range(2000)) and set(a) == set(order[:1800]))
    em, rec = E.fit(A, Y, DEV + 1)
    v = sorted(abs(y) for i in a for y in Y[i] if y != 0)
    c = (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2
    T = [math.copysign(math.log(1 + abs(y) / c), y) if y else 0.0 for i in a for y in Y[i]]
    mu = math.fsum(T) / len(T)
    sd = math.sqrt(math.fsum((t - mu) ** 2 for t in T) / len(T))
    X_ = A[a].astype(float)
    ok("transform by loops over the 7,200 single responses of the training split: c = median non-zero |Y|, sign(Y) log(1 + |Y| / c), mean and "
       "population SD; inputs standardised with the 1,800 training designs",
       near([em.c, em.mean, em.sd], [c, mu, sd]) and near(em.transform(Y[a]).ravel(), [(t - mu) / sd for t in T])
       and near(em.xmean, X_.mean(0)) and near(em.xsd, np.sqrt(((X_ - X_.mean(0)) ** 2).mean(0))) and len(v) == 7199 + (3 not in a))
    ok("... by hand: with c = 100, Y = -100, 0, 100 e - 100 -> -log 2, 0, 1; and no response of a validation design moves it",
       near(E.signed_log([-100, 0, 100 * math.e - 100], 100.0), [-math.log(2), 0, 1])
       and E.scales(A[a], Y[a])[:3] == E.fit(A, np.where(np.isin(np.arange(2000), b)[:, None], Y * 3 + 7, Y), DEV + 1)[0][1:4])
    f, s = em.predict(A), float(np.std(em.transform(Y).mean(1)))
    target = em.transform(Y).mean(1)
    ok(f"network 6-256-256-128-1, trained on the four-replication means: validation RMSE {math.sqrt(rec['validation_mse']) / s:.3f} of the "
       f"response's SD on an artificial surface", [w.shape for w, _ in em.weights] == [(256, 6), (256, 256), (128, 256), (1, 128)]
       and math.sqrt(rec["validation_mse"]) < 0.25 * s and abs(((f[b] - target[b]) ** 2).mean() / rec["validation_mse"] - 1) < 1e-3)
    q = rec["curve"]
    ok(f"stopped 30 epochs after the best one ({rec['best_epoch']} of {rec['epochs']}); the weights are those of the earliest minimum of the "
       f"validation error",
       q.index(min(q)) + 1 == rec["best_epoch"] and rec["epochs"] == min(400, rec["best_epoch"] + 30) and rec["validation_mse"] == min(q)
       and len(q) == rec["epochs"])
    # the whole training again, written with torch directly
    x = torch.tensor((A - X_.mean(0)) / X_.std(0), dtype=torch.float32)
    y = torch.tensor(target, dtype=torch.float32)
    torch.manual_seed(DEV + 1)
    net = torch.nn.Sequential(torch.nn.Linear(6, 256), torch.nn.ReLU(), torch.nn.Linear(256, 256), torch.nn.ReLU(), torch.nn.Linear(256, 128),
                              torch.nn.ReLU(), torch.nn.Linear(128, 1))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, betas=(0.9, 0.999), eps=1e-8, weight_decay=1e-6)
    order, val = torch.Generator().manual_seed(DEV + 1), []
    for _ in range(3):
        perm = torch.randperm(1800, generator=order)
        for k in range(0, 1800, 128):
            i = torch.as_tensor(a)[perm[k:k + 128]]
            opt.zero_grad()
            torch.nn.functional.mse_loss(net(x[i]).squeeze(1), y[i]).backward()
            opt.step()
        with torch.no_grad():
            val.append(float(torch.nn.functional.mse_loss(net(x[torch.as_tensor(b)]).squeeze(1), y[torch.as_tensor(b)])))
    ok("... the first three epochs written out with torch give the same validation errors: AdamW 1e-3, decay 1e-6, batches of 128 in a new order "
       "every epoch, all 1,800 designs", near(val, q[:3], 1e-6), f"{val} {q[:3]}")
    dbl = torch.nn.Sequential(*(m for w, h in em.weights for m in (torch.nn.Linear(w.shape[1], w.shape[0], dtype=torch.float64),
                                                                   torch.nn.ReLU())))[:-1]
    with torch.no_grad():
        for m, (w, h) in zip([m for m in dbl if hasattr(m, "weight")], em.weights):
            m.weight.copy_(torch.tensor(w))
            m.bias.copy_(torch.tensor(h))
        g = dbl(torch.tensor((A - em.xmean) / em.xsd)).numpy()[:, 0]
    ok("predict() = torch's forward pass with the stored weights in double precision", near(f, g, 1e-10))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        em.save(p / "a.npz")
        ok("the artefact read back gives the same numbers bit for bit", np.array_equal(E.Emulator.load(p / "a.npz").predict(A), f)
           and np.array_equal(E.Emulator.load(p / "a.npz").transform(Y), em.transform(Y)))
        code = (f"import sys\nfrom tools.factory_des import designs as D, emulator as E, test_v518 as T\nA = D.hypercube({DEV})\n"
                f"E.fit(A, T.made_up(A), {DEV + 1})[0].save(sys.argv[1])")
        subprocess.run([sys.executable, "-c", code, str(p / "b.npz")], check=True, cwd=RUN.ROOT)
        ok("trained again in another process: the same bytes, so the same sha256", RUN.sha256(p / "a.npz") == RUN.sha256(p / "b.npz"))
    keep = E.EPOCHS, E.PATIENCE
    try:
        E.EPOCHS, E.PATIENCE = 12, 3
        short = [E.fit(A[:300], made_up(A[:300], k, 60000.0), DEV + k, n_fit=250)[1] for k in range(6)]
    finally:
        E.EPOCHS, E.PATIENCE = keep
    ok("... patience counts epochs without a new minimum, and the longest training is respected (six short ones)", all(
        r["epochs"] == min(12, r["curve"].index(min(r["curve"])) + 1 + 3) and r["best_epoch"] == r["curve"].index(min(r["curve"])) + 1 for r in short)
       and any(r["epochs"] < 12 for r in short))


# ------------------------------------------------------------------------------------------------ the gate, artificial numbers only
def mean(v) -> float:
    v = list(v)
    return math.fsum(v) / len(v)


def var(v) -> float:
    v = list(v)
    m = mean(v)
    return math.fsum((x - m) ** 2 for x in v) / (len(v) - 1)


def by_hand(theta, dollars, C, F_, f) -> dict:
    """The gate from the sentences of the specification, with loops: {(item, where): (value, limit)}, passed."""
    n, reps, out = len(theta), range(len(C[0])), {}
    at = lambda *levels: [i for i in range(n) if theta[i] in levels]
    D2 = lambda I: mean((mean(F_[i]) - mean(C[i])) ** 2 - var(F_[i][r] - C[i][r] for r in reps) / 30 for i in I)
    E2 = lambda I: mean((mean(C[i]) - f[i]) ** 2 - var(C[i]) / 30 for i in I)
    V = lambda I: mean(var(F_[i]) for i in I)
    for sim in ("coarse", "fine"):
        for a, b in ((15, 20), (20, 25)):
            p, q = ([dollars[sim][i][r] for i in at(v) for r in reps] for v in (a, b))
            sd = math.sqrt(((len(p) - 1) * var(p) + (len(q) - 1) * var(q)) / (len(p) + len(q) - 2))
            out[1, f"{sim}, {a} to {b} min"] = (mean(p) - mean(q), sd)
    for name, I in (("5-30 min", at(5, 10, 15, 20, 25, 30)), ("15-30 min", at(15, 20, 25, 30))):
        out[2, name] = (D2(I), 4 * max(0.0, E2(I)))
        out[3, name] = (D2(I), V(I) / 4)
    for a in (15, 20, 25):
        d = [mean(F_[i]) - mean(C[i]) for i in at(a)]
        out[4, f"{a} min"] = (mean(d) ** 2 - var(d) / len(d), max(V(at(a)) / 20, 4 * max(0.0, E2(at(a)))))
    hold = {k: v[0] >= v[1] and (k[0] != 2 or v[0] > 0) for k, v in out.items()}
    return dict(rows=out, hold=hold, passed=all(hold[k] for k in hold if k[0] < 4) and sum(hold[k] for k in hold if k[0] == 4) >= 2)


OWN = {**{(1, f"{s}, {a} to {b} min"): (a, b) for s in ("coarse", "fine") for a, b in ((15, 20), (20, 25))},        # the levels of each row's set
       **{(i, w): v for i in (2, 3) for w, v in (("5-30 min", (5, 10, 15, 20, 25, 30)), ("15-30 min", (15, 20, 25, 30)))},
       **{(4, f"{a} min"): (a,) for a in (15, 20, 25)}}


def jackknife_by_hand(theta, dollars, C, F_, f) -> dict:
    """{(item, where): (designs, value - limit, standard error)}: the gate of by_hand() again without design i, for every i of the row's levels;
    se^2 = sum over these levels of (n_L - 1) / n_L x sum of squares around the level's own mean."""
    def gap(I) -> dict:
        part = lambda v: [v[i] for i in I]
        return {k: v[0] - v[1] for k, v in by_hand(part(theta), {s: part(d) for s, d in dollars.items()}, part(C), part(F_), part(f))["rows"].items()}
    n, out = len(theta), {}
    full, less = gap(range(n)), [gap([j for j in range(n) if j != i]) for i in range(n)]
    for k, levels in OWN.items():
        designs, square = 0, 0.0
        for a in levels:
            v = [less[i][k] for i in range(n) if theta[i] == a]
            m = mean(v)
            designs, square = designs + len(v), square + (len(v) - 1) / len(v) * math.fsum((x - m) ** 2 for x in v)
        out[k] = (designs, full[k], math.sqrt(square))
    return out


def lists(a) -> list:
    """Gate data as nested lists."""
    return [v.tolist() if isinstance(v, np.ndarray) else {s: np.asarray(d).tolist() for s, d in v.items()} for v in a]


def numbers(seed: int, shift=0.3, spread=0.1, err=0.05, noise=0.2, fall=40000.0, sd=9000.0) -> tuple:
    """Artificial gate data: 100 designs, 30 replications.  F - C has mean shift (a number or {level: number}) and SD spread over the designs."""
    g = np.random.default_rng([DEV, 9, seed])
    theta = np.array([5 * (i % 6 + 1) for i in range(100)])
    mu, z = g.standard_normal(100), noise * g.standard_normal((100, 30))
    C = mu[:, None] + z
    s = np.array([shift.get(int(t), 0.0) if isinstance(shift, dict) else shift for t in theta])
    F_ = C + (s + spread * g.standard_normal(100))[:, None] + 0.5 * noise * g.standard_normal((100, 30))
    dollars = {k: 3e5 - fall * theta[:, None] / 5 + sd * g.standard_normal((100, 30)) for k in ("coarse", "fine")}
    return theta, dollars, C, F_, mu + err * g.standard_normal(100)


def t_gate():
    n = 0
    for k, kw in enumerate((dict(), dict(shift=0.02), dict(err=0.5), dict(fall=4000.0), dict(shift=0.0, spread=0.0, noise=0.3),
                            dict(shift={15: .3, 25: -.4}))):
        a = numbers(k, **kw)
        r, w = G.decide(*a), by_hand(*lists(a))
        rows = {(c["item"], c["where"]): c for c in r["conditions"]}
        same = set(rows) == set(w["rows"]) and all(near([rows[q]["value"], rows[q]["limit"]], w["rows"][q], 1e-9 * (1 + abs(w["rows"][q][0])))
                                                   and rows[q]["ok"] == w["hold"][q] for q in rows)
        n += len(rows)
        ok(f"artificial gate {k + 1} ({', '.join(f'{p} {v}' for p, v in kw.items()) or 'as drawn'}): 11 inequalities and the verdict = loops written "
           f"from the specification; {'passes' if r['passed'] else 'fails'}", same and r["passed"] == w["passed"] and len(rows) == 11
           and r["items"] == {j: (all if j < 4 else lambda v: sum(v) >= 2)([w["hold"][q] for q in w["hold"] if q[0] == j]) for j in (1, 2, 3, 4)})
    est = []
    for s in range(400):                                 # truth: D^2 = shift^2 + spread^2, E^2 = err^2, V = noise^2 (1 + 1/4), (mean d)^2 = shift^2
        th, _, C, F_, f = numbers(1000 + s, shift=0.12, spread=0.09, err=0.07, noise=0.4)
        p, d = G.parts(C, F_, f), F_.mean(1) - C.mean(1)
        est.append([p["structural"].mean(), p["error"].mean(), p["noise"].mean(), p["noise_C"].mean(),
                    mean(d[th == a].mean() ** 2 - d[th == a].var(ddof=1) / (th == a).sum() for a in (15, 20, 25))])
    est, want = np.array(est), np.array([0.12 ** 2 + 0.09 ** 2, 0.07 ** 2, 0.16 * 1.25, 0.16, 0.12 ** 2])
    z = (est.mean(0) - want) / (est.std(0) / 20)
    ok(f"over 400 artificial gates every part is unbiased: structural part, emulator error, both operating variances, squared mean difference "
       f"(largest |z| {np.abs(z).max():.1f})", np.abs(z).max() < 3.5)
    a, cond = numbers(0), lambda i, w, r: next(c for c in r["conditions"] if (c["item"], c["where"]) == (i, w))
    base = G.decide(*a)
    ok("the first artificial gate passes with every inequality", base["passed"] and all(c["ok"] for c in base["conditions"]))

    def with_(limits: dict, **kw) -> dict:
        keep = {k: getattr(G, k) for k in limits}
        try:
            for k, v in limits.items():
                setattr(G, k, v)
            return G.decide(*(numbers(0, **kw) if kw else a))
        finally:
            for k, v in keep.items():
                setattr(G, k, v)
    v = {i: cond(i, w, base) for i, w in ((2, "5-30 min"), (3, "15-30 min"))}
    edge2, edge3 = v[2]["value"] / (v[2]["limit"] / 4), v[3]["limit"] * 4 / v[3]["value"]
    up = lambda x, k=4: float(x * (1 + k * 2.3e-16))
    down = lambda x, k=4: float(x * (1 - k * 2.3e-16))
    ok("a value at its limit holds, one just beyond does not (items 2 and 3)", cond(2, "5-30 min", with_(dict(RATIO=down(edge2))))["ok"]
       and not cond(2, "5-30 min", with_(dict(RATIO=up(edge2))))["ok"] and cond(3, "15-30 min", with_(dict(SHARE=up(edge3))))["ok"]
       and not cond(3, "15-30 min", with_(dict(SHARE=down(edge3))))["ok"])
    flat = dict(coarse=np.zeros((100, 30)), fine=np.zeros((100, 30)))
    t = a[0]
    for q in flat.values():                              # every level: 15 responses at -1 and 15 at +1 per design; mean 0, SD about 1
        q[:, ::2] -= 1.0
        q[:, 1::2] += 1.0
    step = G.pooled_sd(flat["fine"][t == 15], flat["fine"][t == 20])
    lower = lambda k: {s: q - np.where(t >= 20, k * step, 0.0)[:, None] - np.where(t >= 25, step + 1.0, 0.0)[:, None] for s, q in flat.items()}
    r1, r2 = (cond(1, "fine, 15 to 20 min", G.decide(t, lower(k), *a[2:])) for k in (1.0 + 1e-12, 1.0 - 1e-9))
    ok("item 1: a fall of one pooled SD holds, a little less does not", r1["ok"] and not r2["ok"] and abs(step - math.sqrt(1020 / 1018)) < 1e-12)
    rise = G.decide(*numbers(0, fall=-40000.0))
    ok("... a rise of several pooled SD is no fall",
       not rise["items"][1] and all(c["value"] < -c["limit"] for c in rise["conditions"] if c["item"] == 1))
    p = [numbers(0)[1][s][t == b] for s in ("coarse",) for b in (15, 20)]
    p[1] = np.concatenate([p[1] * 3, p[1][:4]])
    ok("... the pooled SD weights each level with its degrees of freedom, around its own mean, all designs and replications together", near(
        G.pooled_sd(*p), math.sqrt(((p[0].size - 1) * var(p[0].ravel()) + (p[1].size - 1) * var(p[1].ravel())) / (p[0].size + p[1].size - 2)), 1e-6)
       and abs(G.pooled_sd(*p) / np.concatenate([v.ravel() for v in p]).std() - 1) > 0.01)
    alone = {1: dict(fall=3000.0), 2: dict(err=0.35), 3: dict(noise=1.2), 4: dict(shift=0.0, spread=0.6, err=0.05, noise=0.2)}
    out = {k: G.decide(*numbers(3, **kw))["items"] for k, kw in alone.items()}
    ok("each item alone can fail the gate: " + ", ".join(f"{k} fails" for k in alone), not out[1][1] and all(out[1][k] for k in (2, 3, 4))
       and not out[2][2] and out[2][1] and out[2][3] and not out[3][3] and out[3][1] and out[3][2] and not out[4][4]
       and all(out[4][k] for k in (1, 2, 3)),
       str(out))
    two = {n: G.decide(*numbers(5, shift={v: 0.4 for v in lv}, spread=0.02))
           for n, lv in enumerate(((15,), (15, 20), (20, 25), (5, 10, 25), (15, 20, 25)))}
    ok("item 4 needs two of 15, 20, 25 min; 5, 10 and 30 min do not count", [r["items"][4] for r in two.values()] == [False, True, True, False, True])
    ok("... either sign of the difference counts", G.decide(*numbers(5, shift={15: -0.4, 25: 0.4}, spread=0.02))["items"][4])
    one = numbers(6, shift={5: 1.0, 10: 1.0}, spread=0.0, noise=0.4)
    r = G.decide(*one)
    ok("a difference at 5 and 10 min alone passes items 2 and 3 over all levels and fails them over 15-30 min",
       [cond(i, w, r)["ok"] for i in (2, 3) for w in ("5-30 min", "15-30 min")] == [True, False] * 2 and not r["passed"])
    zero = G.decide(t, a[1], a[2], a[2].copy(), a[2].mean(1))
    ok("equal simulators: the structural part is 0 and items 2, 3 and 4 fail, also with a perfect emulator",
       all(cond(2, w, zero)["value"] == 0.0 for w in ("5-30 min", "15-30 min")) and not any(zero["items"][k] for k in (2, 3, 4)))
    better = G.decide(t, a[1], a[2], a[3], a[2].mean(1))
    ok("a negative estimate of the emulator error counts as 0", cond(2, "5-30 min", better)["limit"] == 0.0 and better["passed"])
    for k, where in enumerate(("coarse revenue", "fine revenue", "C", "F", "f")):
        b = [t, {s: v.copy() for s, v in a[1].items()}, *(v.copy() for v in a[2:])]
        (b[1]["coarse"] if k == 0 else b[1]["fine"] if k == 1 else b[k])[20 if k < 4 else 20] = np.nan
        ok(f"a nan in {where} fails the gate", not G.decide(*b)["passed"])
    x, g = np.column_stack([np.random.default_rng([DEV, 10]).integers(1, 4, (100, 5)), t]), np.random.default_rng([DEV, 11])
    cnt = {s: dict(S=g.integers(300, 900, (100, 30)), N=g.integers(900, 990, (100, 30)), lost=g.integers(0, 60, (100, 30)),
                   work=g.uniform(0, 5000, (100, 30, 3)), blocked=g.uniform(0, 900, (100, 30, 3))) for s in G.SIMS}
    L, bad = G.by_level(t, x, a[1], cnt, *a[2:], 14400.0), []
    for r in L:
        I = [i for i in range(100) if t[i] == r["theta"]]
        w = dict(designs=len(I), d=mean(mean(a[3][i]) - mean(a[2][i]) for i in I), noise=mean(var(a[3][i]) for i in I),
                 noise_C=mean(var(a[2][i]) for i in I),
                 structural=mean((mean(a[3][i]) - mean(a[2][i])) ** 2 - var(a[3][i] - a[2][i]) / 30 for i in I),
                 error=mean((mean(a[2][i]) - a[4][i]) ** 2 - var(a[2][i]) / 30 for i in I))
        bad += [k for k in w if abs(r[k] - w[k]) > 1e-9]
        for s in G.SIMS:
            q, c, y = r[s], cnt[s], [v for i in I for v in a[1][s][i]]
            v = dict(revenue=mean(y), sd=math.sqrt(var(y)), shipments=mean(v for i in I for v in c["S"][i]),
                     lost=mean(v for i in I for v in c["lost"][i]),
                     lost_share=sum(int(c["lost"][i].sum()) for i in I) / sum(int(c["N"][i].sum()) for i in I))
            bad += [k for k in v if abs(q[k] - v[k]) > 1e-9 * (1 + abs(v[k]))]
            for k in ("work", "blocked"):
                bad += [k] * (not near(q[k], [mean(c[k][i][j][h] / 14400 / (1, x[i][2], x[i][3])[h] for i in I for j in range(30))
                                              for h in range(3)]))
    ok("the tables by level = loops: parts, revenue, shipments, lost customers, machine time over that of all installed machines of the stage",
       not bad and [r["theta"] for r in L] == [5, 10, 15, 20, 25, 30], str(bad))
    texts = {k: G.report(G.decide(*v), G.margins(*v), L, dict(seeds="x"), art)
             for k, v, art in (("pass", a, False), ("fail", numbers(3, err=0.35), False), ("dev", a, True))}
    lines = lambda s: [v for v in s.splitlines() if v]
    ok("the report begins with the verdict: passed, or failed with the items and the end of the study; a development report says that its numbers "
       "are artificial and gives no go-ahead", lines(texts["pass"])[1].startswith("**Gate passed: all four items hold.** Stage 2 may")
       and "**Gate failed: item" in lines(texts["fail"])[1] and "2" in lines(texts["fail"])[1].split("**")[1]
       and "ends here" in lines(texts["fail"])[1]
       and "ARTIFICIAL" in lines(texts["dev"])[1] and "Stage 2" not in texts["dev"] and "Gate passed" not in texts["dev"]
       and all(whole(s) for s in texts.values()))


def t_margins():
    """The estimates' own noise beside the limits: artificial numbers, no role."""
    for k, kw in ((0, dict()), (2, dict(err=0.5)), (4, dict(shift=0.0, spread=0.0, noise=0.3)), (5, dict(shift={15: .3, 25: -.4}))):
        a = numbers(k, **kw)
        r, w = {(m["item"], m["where"]): m for m in G.margins(*a)}, jackknife_by_hand(*lists(a))
        bad = [q for q, (n, gap, se) in w.items() if r[q]["designs"] != n or not near([r[q]["difference"], r[q]["se"]], [gap, se], 1e-8 * (1e-3 + se))
               or abs(r[q]["ratio"] / (gap / se) - 1) > 1e-7]
        ok(f"artificial gate {k + 1}: value - limit, its standard error and their ratio = every design of the row's own set left out by loops, "
           "squares around the mean of its level",
           not bad and list(r) == [(c["item"], c["where"]) for c in G.decide(*a)["conditions"]] and set(r) == set(OWN), str(bad))
    ok("... own sets: 34 and 33 designs at the two levels compared, 100 and 66, 17, 17 and 16 at one level", [r[q]["designs"] for q in r]
       == [34, 33, 34, 33, 100, 66, 100, 66, 17, 17, 16])
    a = numbers(0)
    p, r = G.parts(*a[2:]), {(m["item"], m["where"]): m for m in G.margins(*a)}
    q = {(3, w): (p["structural"] - p["noise"] / 4)[np.isin(a[0], OWN[3, w])] for w in ("5-30 min", "15-30 min")}
    q |= {(2, w): (p["structural"] - 4 * p["error"])[np.isin(a[0], OWN[2, w])] for w in ("5-30 min", "15-30 min")}
    within = lambda v, t: math.sqrt(sum((n - 1) ** 2 / n * s2 for n, s2 in ((sum(t == b), var(v[t == b])) for b in set(t.tolist())))) / (len(v) - 1)
    ok("where value - limit is a mean over designs (items 3 and 2) its standard error is the closed form, sqrt(sum over levels of (n_L - 1)^2 / n_L "
       "x variance within the level) / (n - 1)", all(near(r[k]["se"], within(v, a[0][np.isin(a[0], OWN[k])]), 1e-12)
                                                     and near(r[k]["difference"], mean(v), 1e-12) for k, v in q.items()))

    def reported(n: int, **kw) -> dict:                  # root mean square of the reported errors / true spread of value - limit over n gates
        m = [G.margins(*numbers(3000 + s, **kw)) for s in range(n)]
        return {(v["item"], v["where"]): math.sqrt(mean(g[k]["se"] ** 2 for g in m) / var(g[k]["difference"] for g in m)) for k, v in enumerate(m[0])}
    one, two = reported(150), reported(150, shift={5: 1.5, 10: 1.0, 15: .6, 20: .3, 25: .2, 30: .1})
    ok(f"over 150 artificial gates it is the spread of value - limit from gate to gate, for all eleven (reported / true {min(one.values()):.2f} to "
       f"{max(one.values()):.2f})", all(0.8 < v < 1.25 for v in one.values()))
    ok(f"... also with a steep trend over the levels, which is no noise ({min(two.values()):.2f} to {max(two.values()):.2f})",
       all(0.8 < v < 1.25 for v in two.values()))
    wild = [a[0], {s: np.where(a[0][:, None] == 15, v, v * 7 - 1e6) for s, v in a[1].items()}, *(np.where((a[0] == 15) if v.ndim == 1 else
                                                                                                          (a[0] == 15)[:, None], v, 5 - 3 * v)
                                                                                                 for v in a[2:])]
    other = {(m["item"], m["where"]): m for m in G.margins(*wild)}
    ok("designs outside a row's own set do not move it", other[4, "15 min"] == r[4, "15 min"] and other[4, "20 min"] != r[4, "20 min"])
    flat = [a[0], {s: np.repeat(3e5 - 1e4 * a[0][:, None], 30, axis=1) for s in G.SIMS}, *a[2:]]
    few = [v[:12] if isinstance(v, np.ndarray) else {s: d[:12] for s, d in v.items()} for v in a]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                  # two designs at a level: no variance is left without one of them
        none = [G.margins(*flat)[0], G.margins(*few)[-1]]
    ok("no error, no ratio: a standard error of 0 or one that cannot be computed gives none, and JSON takes it", none[0]["se"] == 0.0
       and none[0]["ratio"] is None and none[0]["difference"] == 5e4 and none[1]["se"] is None and none[1]["ratio"] is None
       and "null" in json.dumps(none, allow_nan=False))
    g, own = G.decide(*a), G.margins(*a)
    own[7] = dict(own[7], se=None, ratio=None)
    text = G.report(g, own, [], dict(seeds="x"))
    rows = [[c.strip() for c in v.strip("|").split("|")] for v in text.splitlines() if v.startswith("| ")]
    head = next(k for k, v in enumerate(rows) if v[:3] == ["item", "where", "value"])
    body = rows[head + 2:head + 13]
    said = [["-" if m[k] is None else f"{m[k]:.1f}" if k == "ratio" else f"{m[k]:,.0f}" if m["item"] == 1 else f"{m[k]:.4g}"
             for k in ("difference", "se", "ratio")] for m in own]
    ok("the report shows them beside each limit, a missing one as -, and says in every heading and below the table that they have no role",
       [v[1] for v in body] == [c["where"] for c in g["conditions"]] and [v[5:] for v in body] == said and body[7][6:] == ["-", "-"]
       and rows[head][5:] == ["value - limit (no role)", "its standard error (no role)", "ratio (no role)"]
       and "The last three columns have NO ROLE in the decision" in text and "a result near a limit counts as it falls" in text
       and "by a jackknife within levels, because theta is fixed by design" in text and whole(text))
    ok("... and that item 2 also needs D^2 > 0 strictly", "## Every inequality (holds if value >= limit; item 2 also needs its value D^2 > 0 "
       "strictly)" in text.splitlines())


def whole(md: str) -> bool:
    """Every table row has its header's number of cells."""
    n = None
    for line in md.splitlines():
        if line.startswith("|"):
            if n not in (None, line.count("|")):
                return False
            n = line.count("|")
        else:
            n = None
    return "nan" not in md


# ------------------------------------------------------------------------------------------------ the runner
class Small:
    """The runner with a small study (120 + 24 designs, 6 epochs; no precheck, t_spec has it) and a simulator that returns artificial numbers and
    counts its calls; with a folder also stand-ins for the study's seeds and folder and for the committed code: nothing of the study can run."""

    def __init__(self, folder=None):
        self.folder, self.calls = folder, []

    def __enter__(self):
        names = {D: "N_TRAIN N_GATE REPS_GATE hypercube gate_designs", E: "EPOCHS fit", F: "run", G: "margins",
                 RUN: "CHUNK SEEDS DIR HOME uncommitted precheck versions"}
        self.keep = [(m, k, getattr(m, k)) for m, v in names.items() for k in v.split()]
        fit, cube, designs = E.fit, D.hypercube, D.gate_designs
        D.N_TRAIN, D.N_GATE, D.REPS_GATE, E.EPOCHS, RUN.CHUNK = 120, 24, 5, 6, dict(train=40, coarse=12, fine=12)
        D.hypercube, D.gate_designs = (lambda seed, n=120: cube(seed, 120)), (lambda seed, used, n=24: designs(seed, used, 24))
        E.fit = lambda X_, Y, seed: fit(X_, Y, seed, n_fit=100)
        F.run = lambda kind, x, seed, i, rep, log=None: (self.calls.append((kind, seed, i, rep)), RUN.artificial(kind, x, seed, i, rep))[1]
        RUN.precheck = lambda: None
        if self.folder:
            RUN.SEEDS, RUN.DIR, RUN.HOME, RUN.uncommitted = (9150, 9151, 9152), str(self.folder), str(self.folder), lambda root=None: []
        return self

    def __exit__(self, *_):
        for m, k, v in self.keep:
            setattr(m, k, v)


def everything(out, *kind) -> list:
    names = [n for p in RUN.PARTS for n in RUN.jobs(p)]
    for n in names:
        RUN.main(["run", n, "--out", str(out), *kind])
    return names


def quiet(f, *a):
    with redirect_stdout(io.StringIO()) as s:
        f(*a)
    return s.getvalue()


def t_runner():
    go = lambda *v: RUN.main([str(x) for x in v])
    with tempfile.TemporaryDirectory() as td:
        out, dev = Path(td).resolve() / "study", Path(td).resolve() / "dev"
        with Small(out) as small:
            quiet(go, "manifest", "--out", out, "--study")
            names = [n for p in RUN.PARTS for n in RUN.jobs(p)]
            ok("a small study with a stand-in simulator: " + ", ".join(names),
               names == ["train_0", "train_1", "train_2", "emulator", "coarse_0", "coarse_1", "noise",
                                                                                    "fine_0", "fine_1", "gate"])
            early = {n: refused(lambda: go("run", n, "--out", out, "--study"), "jobs are not there yet")
                     for n in ("emulator", "coarse_0", "noise", "fine_0", "gate")}
            ok("... a job refuses to start before the parts before it are there", all(early.values()) and not small.calls, str(early))
            quiet(everything, out, "--study")
            recs = {n: json.loads((out / f"{n}.json").read_text()) for n in names}
            ok("... order and pairing of the runs: training [seed 1, design, 0-3], coarse and fine gate runs [seed 3, design, 0-4], every one once",
               small.calls == [("coarse", 9150, i, r) for i in range(120) for r in range(4)]
               + [(k, 9152, i, r) for k in ("coarse", "fine") for i in range(24) for r in range(5)])
            em, A = E.Emulator.load(out / "emulator.npz"), D.hypercube(9150)
            B = D.gate_designs(9152, A)
            Y = np.array([[F.run("coarse", F.Design(*x), 9150, i, r)["Y"] for r in range(4)] for i, x in enumerate(A.tolist())])
            c, f = (np.array([[F.run(k, F.Design(*x), 9152, i, r)["Y"] for r in range(5)] for i, x in enumerate(B.tolist())])
                    for k in ("coarse", "fine"))
            fit = E.fit(A, Y, 9151)
            ok("... the emulator is the one trained on the training runs with seed 2; its record names the sha256 of the file", np.array_equal(
                fit[0].predict(B), em.predict(B)) and recs["emulator"]["sha256"] == RUN.sha256(out / "emulator.npz")
               and fit[1]["curve"] == recs["emulator"]["curve"])
            s2 = mean((float(em.transform(c[i, r])) - float(em.predict(B[i:i + 1])[0])) ** 2 for i in range(24) for r in range(5))
            ok("... sigma^2 = mean (C_ir - f_i)^2 over the coarse gate runs", near(recs["noise"]["sigma2"], s2, 1e-12)
               and near(recs["noise"]["sigma"], math.sqrt(s2))
               and recs["noise"]["runs"] == 120 and recs["gate"]["sigma2"] == recs["noise"]["sigma2"])
            data = (B[:, 5], dict(coarse=c, fine=f), em.transform(c), em.transform(f), em.predict(B))
            w, own = G.decide(*data), recs["gate"]["margins"]
            ok("... the decision is the one of these runs", recs["gate"]["conditions"] == json.loads(json.dumps(w["conditions"]))
               and recs["gate"]["passed"] == w["passed"])
            ok("... gate.json has the estimates' own noise of these runs beside all eleven, marked as without a role", own["role"] == "none"
               and "jackknife within levels" in own["method"] and own["rows"] == json.loads(json.dumps(G.margins(*data))) and len(own["rows"]) == 11
               and all(m["se"] > 0 for m in own["rows"]))
            real, judge, m, kept = G.margins, G.decide, RUN.read_manifest(out, True), {}
            for passed in (True, False):                 # decide() says so; the noise says "far below every limit" and "far above"
                for ratio in (-99.0, 99.0):
                    G.decide = lambda *v: dict(judge(*v), passed=passed, items={k: passed for k in (1, 2, 3, 4)})
                    G.margins = lambda *v: [dict(r, difference=ratio, se=1.0, ratio=ratio) for r in real(*v)]
                    r = json.loads(json.dumps(RUN.gate_job(out, m)))
                    kept[passed, ratio] = r["conditions"], r["items"], r["passed"], (out / "gate.md").read_text().splitlines()[2]
            G.decide, G.margins = judge, real
            ok("... whatever they say, conditions, items and verdict are those of decide(), passed or failed", all(
                v == (recs["gate"]["conditions"], {k: p for k in "1234"}, p, kept[p, 99.0][3]) and v[3].startswith(
                    "**Gate passed: all four" if p else "**Gate failed") for (p, _), v in kept.items()))
            r = json.loads(json.dumps(RUN.gate_job(out, m)))
            ok("... the gate again: the same record", all(r[k] == recs["gate"][k] for k in r))
            dig = dict(emulator=RUN.sha256(out / "emulator.npz"), noise=RUN.sha256(out / "noise.json"))
            ok("... coarse gate runs and sigma^2 carry the emulator's digest, fine runs and the gate also that of sigma^2; training runs none",
               all(recs[n].get("frozen") == {**({"emulator": dig["emulator"]} if n[:4] in ("coar", "nois", "fine", "gate") else {}),
                                             **({"noise": dig["noise"]} if n[:4] in ("fine", "gate") else {})} or n[:4] in ("trai", "emul")
                   and "frozen" not in recs[n] for n in names))
            text = (out / "gate.md").read_text()
            ok("... gate.md: a study report, no word of artificial numbers; the seeds, the commit, the digests", "ARTIFICIAL" not in text
               and "**Gate " in text
               and all(v in text for v in ("9150", "9151", "9152", dig["emulator"][:12], f"numpy {np.__version__}")) and whole(text)
               and not any(recs[n]["development"] for n in names))
            time0 = {n: (out / f"{n}.json").stat().st_mtime_ns for n in names}
            quiet(go, "manifest", "--out", out, "--study")
            ok("... a resumed launch finds its manifest", {n: (out / f"{n}.json").stat().st_mtime_ns for n in names} == time0)

            def tampered(name, change, again, words):
                p = out / f"{name}.json"
                old = p.read_text()
                rec = json.loads(old)
                change(rec)
                p.write_text(json.dumps(rec))
                r = refused(lambda: go("run", again, "--out", out, "--study"), words)
                p.write_text(old)
                return r

            def y(rec):
                rec["runs"]["Y"][1][2] += 1.0

            def s(rec):
                rec["runs"]["S"][1][2] += 1

            def swap(rec):
                for v in rec["runs"].values():
                    v[0], v[1] = v[1], v[0]
            ok("changed records stop the next step, naming what is wrong: a revenue that is not the ledger's, a shipment too many, two designs "
               "exchanged, another design, another manifest, a job under another name, a missing replication, artificial numbers in a study",
               tampered("train_1", y, "emulator", "train_1.json, design 41, replication 2: revenue") and tampered("coarse_1", s, "noise", "bicycles")
               and tampered("fine_0", swap, "gate", "fine_0.json, design")
               and tampered("coarse_1", lambda r: r["x"][2].__setitem__(5, 7), "noise", "not that job: x")
               and tampered("coarse_0", lambda r: r.update(manifest="0"), "noise", "manifest")
               and tampered("fine_1", lambda r: r.update(name="fine_0"), "gate", "name")
               and tampered("fine_1", lambda r: r["runs"]["S"][0].pop(), "gate", "S")
               and tampered("coarse_0", lambda r: r.update(artificial=True), "noise", "artificial"))
            ok("... another emulator or another sigma^2 than the runs were made with: the gate stops", tampered(
                "fine_1", lambda r: r["frozen"].update(emulator="0"), "gate", "another emulator") and tampered(
                "noise", lambda r: r.update(sigma2=r["sigma2"] * 1.01), "gate", "another emulator or another sigma^2") and tampered(
                "coarse_0", lambda r: r["frozen"].update(emulator="0"), "gate", "another emulator")
               and tampered("emulator", lambda r: r.update(sha256="0"), "coarse_0", "not the artefact"))
            z = (out / "emulator.npz").read_bytes()
            (out / "emulator.npz").write_bytes(z[:-1] + b"x")
            r = refused(lambda: go("run", "fine_0", "--out", out, "--study"), "not the artefact")
            (out / "emulator.npz").write_bytes(z)
            ok("... an artefact that was changed after its job too", r)
            mf = out / "manifest.json"
            old = mf.read_text()
            mf.write_text(json.dumps(dict(json.loads(old), key="0" * 64)))
            r = refused(lambda: go("run", "fine_0", "--out", out, "--study"), "changed since the launch")
            m = json.loads(old)
            m["code"]["tools/factory_des/factory.py"] = "0" * 64
            mf.write_text(json.dumps(m))
            r = r and refused(lambda: go("manifest", "--out", out, "--study"), "code tools/factory_des/factory.py")
            mf.write_text(json.dumps(dict(json.loads(old), spec=dict(file=RUN.SPEC, sha256="0" * 64))))
            r = r and refused(lambda: go("run", "gate", "--out", out, "--study"), "changed since the launch: spec;")
            mf.write_text(old)
            ok("an edit of the code or of the specification during a launch stops the jobs that have not started, and a later launch into the folder",
               r)
            real, has = RUN.versions, json.loads(old)["versions"]
            ok("the manifest holds the versions of the Python, numpy and torch that ran the jobs",
               has == dict(python=sys.version.split()[0], numpy=np.__version__, torch=recs["emulator"]["torch"]))
            r = {}
            for k in has:
                RUN.versions = lambda k=k: dict(real(), **{k: "0.0"})
                r[k] = refused(lambda: go("manifest", "--out", out, "--study"), f"(different: versions {k})") and all(
                    refused(lambda: go("run", n, "--out", out, "--study"), f"changed since the launch: versions {k};") for n in ("train_0", "gate"))
            RUN.versions = real
            mf.write_text(json.dumps({k: v for k, v in json.loads(old).items() if k != "versions"}))
            r["none"] = refused(lambda: go("manifest", "--out", out, "--study"), "versions numpy, versions python, versions torch")
            mf.write_text(old)
            ok("... another version of any of them: a later launch into the folder and every job are refused, naming it; so is a manifest without "
               "them",
               all(r.values()) and len(r) == 4 and "manifest.json" in quiet(go, "manifest", "--out", out, "--study"), str(r))
            RUN.uncommitted = lambda root=None: [" M tools/factory_des/factory.py"]
            ok("--study with uncommitted code: refused at the launch and at every job",
               all(refused(lambda: go(*v, "--out", out, "--study"), "equal to HEAD):  M tools/factory_des/factory.py")
                   for v in (("manifest",), ("run", "train_0"), ("run", "gate"))))
            RUN.uncommitted = lambda root=None: []
            ok("... in another folder than the study's: refused; its folder as a development folder: refused",
               refused(lambda: go("manifest", "--out", dev, "--study"), "writes to")
               and refused(lambda: go("manifest", "--out", out / "x", "--seeds", 9100, 9101, 9102), "may not write")
               and refused(lambda: go("run", "train_0", "--out", out), "may not write"))
        with Small() as small:
            truth = {}                                   # what "the factory" answers: other numbers that obey every law, so nothing else would notice

            def factory(kind, x, seed, i, rep, log=None):
                r = truth[kind, seed, i, rep] = RUN.artificial(kind, x, seed + 1000, i, rep)
                return r
            F.run = factory
            quiet(go, "manifest", "--out", dev, "--seeds", 9100, 9101, 9102)
            said = quiet(everything, dev)
            text = said + "".join(p.read_text() for p in sorted(dev.glob("*")) if p.suffix in (".json", ".md"))
            told = [k for k, r in truth.items() if any(json.dumps(v) in text for v in (r["Y"], r["held"], *r["work"], *r["blocked"]))]
            rec = json.loads((dev / "fine_1.json").read_text())
            ok("a development run simulates every run of the study's design and neither writes nor prints any of its numbers: all of them are the "
               "artificial factory's", len(truth) == 120 * 4 + 2 * 24 * 5 and {s for _, s, _, _ in truth} == {9100, 9102} and not told
               and rec["artificial"] and rec["development"] and "ARTIFICIAL" in (dev / "gate.md").read_text()
               and rec["runs"]["Y"][3][4] == RUN.artificial("fine", rec["x"][3], 9102, 15, 4)["Y"], f"{len(told)} runs told")
            ok("... its folder is no study folder, and its records no study records",
               refused(lambda: RUN.read_manifest(dev, True), "that of a development folder"))
    quiet(RUN.precheck)
    bad = lambda *s: refused(lambda: RUN.check_seeds(s, False), "three different numbers from 9100 on")
    ok("development seeds: three different ones from 9100 on; the study's (3500-3502, 3510-3512), v5.12's (1090-1092) and any other below are "
       "refused", RUN.check_seeds((9100, 9101, 9102), False) == (9100, 9101, 9102)
       and all(bad(*s) for s in ((3500, 3501, 3502), (9100, 9101, 3502), (3510, 9101, 9102), (1090, 9100, 9101), (9099, 9100, 9101),
                                 (9100, 9100, 9101), (9100,), ()))
       and RUN.check_seeds((), True) == (3500, 3501, 3502) and refused(lambda: RUN.check_seeds((9100, 9101, 9102), True), "the study's seeds"))
    ok("the study's jobs: 40 of training, 10 coarse, 10 fine, one each of emulator, noise and gate; every design in one job",
       [len(RUN.jobs(p)) for p in RUN.PARTS] == [40, 1, 10, 1, 10, 1] and [i for n in RUN.jobs("train") for i in RUN.rows_of(n)] == list(range(2000))
       and [i for n in RUN.jobs("fine") for i in RUN.rows_of(n)] == list(range(100))
       and RUN.PARTS == ("train", "emulator", "coarse", "noise", "fine", "gate"))
    ok("names that are no job: refused", all(refused(lambda: RUN.part_of(n), "not a job")
                                             for n in ("train_40", "train_1", "coarse_10", "gate_0", "fine", "x", "")))
    for f in ("figs/recall/s18", "figs/recall/s18/gate", "figs/recall/s18/other/deeper", "FIGS/recall/S18/gate"):
        ok(f"a development folder {f}: refused", refused(lambda: RUN.check_launch(RUN.ROOT / f, False), "may not write"))
    ok("... a neighbour's is not", RUN.check_launch(RUN.ROOT / "figs/recall/s18b", False) is None)
    rec, B = RUN.simulate_job("fine_3", dict(seeds=[9100, 9101, 9102]), True), D.gate_designs(9102, D.hypercube(9100))
    one = F.run("fine", F.Design(*B[34].tolist()), 9102, 34, 17)
    ok("the study's own path without a stand-in (one job on development seeds, compared, not shown): the numbers of F.run, columns "
       "[designs][replications]",
       rec["x"] == B[30:40].tolist() and not rec["artificial"] and all(rec["runs"][c][4][17] == one[c] for c in RUN.COLS)
       and np.shape(rec["runs"]["Y"]) == (10, 30) and np.shape(rec["runs"]["work"]) == (10, 30, 3))


def t_spec():
    """The constants are the specification's: another value in the code is refused."""
    ok("precheck", RUN.precheck() is None)
    other = {
        F: dict(END=[14000.0], PLACES=[5], LEAD=[240.0], CV=[0.25], MTBF=[500.0], REPAIR=[20.0], PRICE=[510.0], MATERIAL=[200.0], ORDER=[60.0],
                MACHINE=[25.0], HOLDING=[0.3], TAGS=[dict(F.TAGS, cleaning=4, inspection=3)]),
        D: dict(BOX=[dict(D.BOX, W=(10, 16)), dict(D.BOX, M2=(1, 4))], THETA=[(1, 31)], LEVELS=[(5, 10, 15, 20, 26, 30)], N_TRAIN=[1999],
                REPS_TRAIN=[3], N_GATE=[99], REPS_GATE=[20]),
        E: dict(WIDTHS=[(6, 256, 128, 128, 1)], N_FIT=[1700], LR=[2e-3], DECAY=[1e-5], BATCH=[64], EPOCHS=[300], PATIENCE=[20]),
        G: dict(STEPS=[((10, 15), (20, 25))], UPPER=[(20, 25, 30)], RATIO=[3.0], SHARE=[5.0], BATCH=[10.0], NEED=[1], MIDDLE=[(15, 20, 30)],
                FALL=[0.5], LEVELS=[(10, 15, 20, 25, 30)]),
        RUN: dict(SEEDS=[(3500, 3501, 3503)])}
    for mod, name, v in ((m, k, v) for m, d in other.items() for k, vs in d.items() for v in vs):
        keep = getattr(mod, name)
        try:
            setattr(mod, name, v)
            ok(f"... {mod.__name__.split('.')[-1]}.{name} = {str(v)[:60]}: refused", stops(RUN.precheck))
        finally:
            setattr(mod, name, keep)
    d = RUN.design()
    ok("the manifest holds every one of them, the levels pooled in item 1 too",
       d["gate"]["pooled"] == "the two levels compared" and d["factory"]["places"] == 6 and d["training"]["box"]["R"] == [50, 100]
       and d["emulator"]["patience"] == 30 and d["gate"]["replications"] == 30 and d["chunk"]["train"] == 50)
    keep = RUN.SPEC
    try:
        with tempfile.TemporaryDirectory() as td:
            text = (RUN.ROOT / keep).read_text()
            for old, new in (("lead time 480 min", "lead time 240 min"), ("CV 0.30", "CV 0.20"), ("six waiting places", "four waiting places"),
                             ("seed 3502", "seed 3602"), ("max{ V_L / 20", "max{ V_L / 10"), ("Completion", "completion")):
                assert old in text
                p = Path(td) / "spec.md"
                p.write_text(text.replace(old, new))
                RUN.SPEC = str(p)
                said = "refused" if old != "Completion" else "a word without a number changes nothing here (the digest does)"
                ok(f"another specification ({new}): {said}", stops(RUN.precheck) == (old != "Completion"))
    finally:
        RUN.SPEC = keep


def t_imports():
    """The package stands alone, and what a record depends on is digested."""
    code = ("import sys\nfrom tools.factory_des import run_v518 as R\nR.precheck()\nR.basis((9100, 9101, 9102), False)\n"
            "print('\\n'.join(m.__file__ for n, m in sys.modules.items() if getattr(m, '__file__', None) and 'factory_des' in m.__file__ "
            "or n.split('.')[0] in ('calib', 'torch')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RUN.ROOT).stdout.split()
    files = {Path(f).name for f in out}
    ok("a run loads nothing of calib and no torch, only this package; its modules are the ones the manifest digests",
       files == {"__init__.py", *(Path(c).name for c in RUN.CODE)})
    b, c = RUN.basis((9100, 9101, 9102), False), RUN.basis((9100, 9101, 9103), False)
    real = RUN.versions
    try:
        RUN.versions = lambda: dict(real(), numpy="0.0")
        other = RUN.basis((9100, 9101, 9102), False)["key"]
    finally:
        RUN.versions = real
    ok("... the key depends on the seeds, the kind of launch, the constants, the versions and the code",
       len({b["key"], c["key"], RUN.basis((9100, 9101, 9102), True)["key"], other}) == 4
       and set(b["code"]) == set(RUN.CODE) and all(v == RUN.sha256(RUN.ROOT / k) for k, v in b["code"].items()))


GUARDED = ("tools/factory_des/factory.py", "tools/factory_des/gate.py", RUN.SPEC)


def sandbox(root: Path, add: bool = True):
    """A repository with small stand-ins for the guarded files and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                     *a],
                                    capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\n"), *((f, "x") for f in GUARDED)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER)
    git("init", "-q")
    git("config", "core.excludesFile", "/dev/null")      # nothing depends on what this machine ignores everywhere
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
        (root / "tools/factory_des/new.py").write_text("x")
        ok("... a new file in tools/factory_des: named", RUN.uncommitted(root) == ["?? tools/factory_des/new.py"])
        (root / "tools/factory_des/new.py").unlink()
        for f in ("tools/factory_des/.DS_Store", "tools/factory_des/with space/.DS_Store"):
            (root / f).parent.mkdir(exist_ok=True)
            (root / f).write_text("x")
        seen = [RUN.uncommitted(root)]
        git("add", "tools/factory_des/.DS_Store")
        git("commit", "-q", "-m", "Finder")
        (root / "tools/factory_des/.DS_Store").write_text("y")
        seen.append(RUN.uncommitted(root))
        ok("... Finder's .DS_Store, new or changed: left out", seen == [[], []] and ".DS_Store" in git("status", "--porcelain").stdout)
        names = ("x.DS_Store", ".DS_Store.py", ".DS_Store2", "folder/.DS_Store/a.py")
        for f in names:
            (root / "tools/factory_des" / f).parent.mkdir(parents=True, exist_ok=True)
            (root / "tools/factory_des" / f).write_text("x")
        ok("... only files of exactly this name: " + ", ".join(names) + " are named", sorted(RUN.uncommitted(root))
           == sorted(f"?? tools/factory_des/{f}" for f in names))
        for f in names:
            (root / "tools/factory_des" / f).unlink()
        git("rm", "-q", "-f", "tools/factory_des/.DS_Store")
        git("commit", "-q", "-m", "no Finder")
        git("mv", "tools/factory_des/factory.py", "tools/factory_des/.DS_Store")
        ok("... a module renamed to .DS_Store is still named as deleted", RUN.uncommitted(root) == ["D  tools/factory_des/factory.py"])


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$3" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; echo x > "$out/manifest.json"; exit 0 ;;
  jobs) case "$4" in train) seq -f "train_%02g" 0 39 ;; coarse|fine) seq -f "$4_%g" 0 9 ;; *) echo "$4" ;; esac; exit 0 ;;
esac
[ "$4" = "$STUB_FAIL" ] && exit 3
sleep 0.02
echo "end $4" >> "$STUB_LOG"
echo x > "$out/$4.json"
'''


def t_launcher():
    names = {p: RUN.jobs(p) for p in RUN.PARTS}
    every = [n for p in RUN.PARTS for n in names[p]]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        calls = root / "calls"

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(calls))
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **env))
        out, log = root / RUN.DIR, root / "figs/recall/logs/s18_v518_gate.log"
        (root / "tools/factory_des/a folder").mkdir()
        for f in (".DS_Store", "a folder/.DS_Store"):    # do not count as uncommitted
            (root / "tools/factory_des" / f).write_text("x")
        there, mod = lambda d=None: {p.stem for p in (d or out).glob("*.json")} - {"manifest"}, "-m tools.factory_des.run_v518"
        r = go(fail="coarse_7", BRPC_V518_WORKERS="3")
        ok("a failed job: logged, MISSING, exit code 1; the other jobs of its part are there, no later part starts (no fine run before the coarse "
           "ones and sigma^2)",
           r.returncode == 1 and there() == {*names["train"], "emulator", *names["coarse"]} - {"coarse_7"} and "DONE coarse_7 rc=3" in log.read_text()
           and log.read_text().count("MISSING") == 1 and "PART noise" not in log.read_text(), r.stderr)
        t, n0 = (out / "train_00.json").stat().st_mtime_ns, len(calls.read_text().splitlines())
        r = go()
        text, new = log.read_text(), calls.read_text().splitlines()[n0:]
        head = git("rev-parse", "HEAD").stdout.strip()
        ran = [c.split()[3] for c in new if " run " in c]
        ok("... launched again: only what is missing runs, exit code 0; START with commit, 0 uncommitted files, 6 workers by default",
           r.returncode == 0
           and there() == set(every) and (out / "train_00.json").stat().st_mtime_ns == t
           and sorted(ran) == sorted(["coarse_7", "noise", *names["fine"], "gate"])
           and f"commit {head} dirty 0 workers 6" in text and f"commit {head} dirty 0 workers 3" in text and "DEVELOPMENT" not in text
           and text.count("ALLDONE") == 2)
        ok("... every job with --study into the study's folder, the manifest first", new[0] == f"{mod} manifest --out {RUN.DIR} --study"
           and all(c == f"{mod} run {c.split()[3]} --out {RUN.DIR} --study" for c in new if " run " in c))
        dev = root / "dev"
        n0 = len(calls.read_text().splitlines())
        (root / "tools/factory_des/new.py").write_text("x")
        r = go(BRPC_V518_SEEDS="9100 9101 9102", BRPC_V518_OUT=str(dev), BRPC_V518_WORKERS="4")
        new = calls.read_text().splitlines()[n0:]
        starts, ends = ({c.split()[k]: i for i, c in enumerate(new) if c.startswith(w)} for k, w in ((3, f"{mod} run"), (1, "end")))
        order = all(max(ends[n] for n in names[a]) < min(starts[n] for n in names[b]) for a, b in zip(RUN.PARTS, RUN.PARTS[1:]))
        ok("a development launch: its seeds, folder and log, no --study, marked DEVELOPMENT, uncommitted files counted; a part starts after the last "
           "job of the part before has ended: train, emulator, coarse, noise, fine, gate", r.returncode == 0 and there(dev) == set(every) and order
           and new[0] == f"{mod} manifest --out {dev} --seeds 9100 9101 9102" and not any("--study" in c for c in new) and log.read_text() == text
           and "dirty 1 workers 4 DEVELOPMENT seeds 9100 9101 9102" in (dev / "s18_v518_gate.log").read_text()
           and [v.split()[1] for v in (dev / "s18_v518_gate.log").read_text().splitlines() if v.startswith("PART")] == list(RUN.PARTS))
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), sum(" run " in c for c in calls.read_text().splitlines()))
        s = state()
        for env, w in ((dict(BRPC_V518_SEEDS="9100 9101 9102"), "together"), (dict(BRPC_V518_OUT=str(root / "dev2")), "together"),
                       (dict(BRPC_V518_WORKERS="0"), "WORKERS 0"), (dict(BRPC_V518_WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(str(root), '.')}: refused, nothing started", r.returncode == 1
               and w in r.stderr
               and "Nothing started" in r.stderr and state() == s)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed code, precheck, other code): its words shown, nothing started",
           r.returncode == 1
           and "manifest said no" in r.stderr and "Nothing started" in r.stderr and state() == s)


def t_smoke():
    d = os.environ.get("BRPC_V518_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V518_SMOKE to the folder of a development launch")
        return
    m = RUN.read_manifest(d, False)
    rec = {n: json.loads((Path(d) / f"{n}.json").read_text()) for n in m["jobs"]}
    ok(f"a development launch of the launcher: {len(rec)} jobs there, all artificial", len(rec) == 63 and all(r["development"] for r in rec.values())
       and all(rec[n]["artificial"] for p in ("train", "coarse", "fine") for n in RUN.jobs(p)))
    em, A = E.Emulator.load(Path(d) / "emulator.npz"), D.hypercube(m["seeds"][0])
    Y = {p: [v for n in RUN.jobs(p) for v in rec[n]["runs"]["Y"]] for p in ("train", "coarse", "fine")}
    x = [v for n in RUN.jobs("coarse") for v in rec[n]["x"]]
    f = em.predict(np.array(x)).tolist()
    C, F_ = (em.transform(np.array(Y[p])).tolist() for p in ("coarse", "fine"))
    w = by_hand([v[5] for v in x], dict(coarse=Y["coarse"], fine=Y["fine"]), C, F_, f)
    g = rec["gate"]
    ok("... its gate from the raw records with loops: every inequality and the verdict; sigma^2; training on the training runs alone",
       all(near([c["value"], c["limit"]], w["rows"][c["item"], c["where"]], 1e-9 * (1 + abs(c["value"])))
           and c["ok"] == w["hold"][c["item"], c["where"]]
           for c in g["conditions"]) and g["passed"] == w["passed"] and len(g["conditions"]) == 11
       and near(g["sigma2"], mean((C[i][r] - f[i]) ** 2 for i in range(100) for r in range(30)), 1e-12)
       and x == D.gate_designs(m["seeds"][2], A).tolist()
       and near(em.c, np.median(np.abs(np.array(Y["train"])[rec["emulator"]["fit"]]))))
    j = jackknife_by_hand([v[5] for v in x], dict(coarse=Y["coarse"], fine=Y["fine"]), C, F_, f)
    ok("... the estimates' own noise beside every limit too, without a role", g["margins"]["role"] == "none" and len(g["margins"]["rows"]) == 11
       and all(near([m["difference"], m["se"]], j[m["item"], m["where"]][1:], 1e-8 * (1e-3 + m["se"])) and m["designs"] == j[m["item"], m["where"]][0]
               for m in g["margins"]["rows"]) and m["versions"] == RUN.versions())
    ok("... its report is whole and says ARTIFICIAL; the log holds no number of a result", whole((Path(d) / "gate.md").read_text())
       and "ARTIFICIAL" in (Path(d) / "gate.md").read_text() and all(v.split()[0] in ("START", "PART", "DONE", "ALLDONE")
                                                                     for v in (Path(d) / "s18_v518_gate.log").read_text().splitlines()))


TESTS = (t_hand, t_random, t_failures, t_shocks, t_same, t_limits, t_accounts, t_designs, t_emulator, t_gate, t_margins, t_runner, t_spec, t_imports,
         t_committed, t_launcher,
         t_smoke)


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in TESTS:
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
