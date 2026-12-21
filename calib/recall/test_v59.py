"""Checks of v5.9, the calibration audit of the 1-D recall prior (specification docs/notes/v59_spec.md): the interval records
(extraction and matching against a hand-built record with every measure by hand, and against real 64-particle runs of the
screen), the summary calib/recall/summarize_v59.py by loops on made-up records, every reading at its limits, and the launcher
figs/recall/logs/s09_v59_run.sh.  Run from the repository root:

    python -m calib.recall.test_v59                  # or the named ones: ... t_hand t_readings
    BRPC_V59_SMOKE=<folder of seed 999 runs> python -m calib.recall.test_v59 t_smoke

One line per check; exits 1 on the first failure.  Real runs use seed 999 with 64 particles (not the study's); the summary checks
use records made up here (seeds 997-999); no screen of the study's seeds 1100-1102 is run.  t_smoke (only with BRPC_V59_SMOKE)
reads the launcher's development runs of seed 999 (full size) and checks every interval and measure of them by loops."""
from __future__ import annotations

import copy
import io
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from . import dim_screen as D
from . import quick_theta_screen as QS
from . import summarize_v52 as S2
from . import summarize_v56 as S6
from . import summarize_v59 as S
from . import test_v53 as T3
from .test_dim_borrow import ok
from .test_v53 import refused

LAUNCHER = D.ROOT / "figs/recall/logs/s09_v59_run.sh"
TUNED25 = "--tuned " + S6.TUNED_W25
F_, A_, B_ = S.FLAT, S.W02, S.W25
DEV = (997, 998, 999)
TQ2 = 4.302652729911275                 # 0.975 quantile of t with 2 degrees of freedom
NSET = dict({str(i): (i,) for i in range(1, 7)}, **{"1-3": (1, 2, 3), "4-6": (4, 5, 6)})
SMALL = ("--seeds 999 --design H --kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full --n_segments 8 --particles 64 "
         "--steps --priors distance all flat --by_n --v44 --borrow flat original")


def run1(args: str) -> dict:
    """The JSON of a 1-D screen command line (in this process)."""
    with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
        QS.main(args.split() + ["--json", f"{td}/r.json"])
        return json.loads(Path(td, "r.json").read_text(encoding="utf-8"))


def mean(u) -> float:
    u = [v for v in u if v == v]
    return sum(u) / len(u) if u else math.nan


def flip(x) -> float:
    tot = abs(sum(x))
    pats = list(itertools.product((1, -1), repeat=len(x)))
    return sum(abs(sum(a * v for a, v in zip(p, x))) >= tot - 1e-9 * sum(abs(v) for v in x) for p in pats) / len(pats)


# ------------------------------------------------------------------------------------------------ records
def wrap(setting: str, s: int, c: str, streams: list) -> dict:
    """A 1-D JSON around its streams, with the description of the run (setting, seed s, configuration c)."""
    return dict(tool="calib.recall.quick_theta_screen", version="v4.4 screen", settings=S6.settings_of(c), streams=streams,
                config=dict(seeds=[s], phases=["reset", "random"], cfg=dict(design="H", **S2.CFG1[setting]), design="H",
                            gate=False, particles=1024, horizon=6, priors=list(S.PRIORS), v42=True, kappa="cov-len:4",
                            v44=dict(s2="floor", borrow=list(S.RULES), borrow_horizon=6,
                                     v52=dict(full=True, wflat=S.CFGS[c]["wflat"], eps=0.45, lam0=0.5))))


def brec(seg, visit, n, L, tau, t, x, el, nh, f, e, W, c, dt=0.5) -> dict:
    """A borrow record: original fires (f) with estimate e, else the local estimate el; flat never fires."""
    eo = e if f else el
    return dict(seg=seg, visit=visit, n=n, len=L, tau=tau, t=t, theta_star=x, no_hist=nh, frozen=n > 6, est_local=el,
                err_local=abs(el - x), dtrue_all=None if nh else dt, c_t=c, k_grid=3 if f else 0,
                original=dict(k=3 if f else 0, fired=f, est=eo, err=abs(eo - x), hmass=1.0 - W if f else 0.0),
                flat=dict(k=0, fired=False, est=el, err=abs(el - x), hmass=0.0))


def srec(seg, visit, n, tau, t, x, el, lo, hi, f, d, c) -> dict:
    """An interval record: the local interval [lo, hi]; distance (d = (est, lo, hi)) and the flat source only where f."""
    no = dict.fromkeys(("est", "err", "lo", "hi"))
    return dict(visit=visit, n=n, t=t, tau=tau, seg=seg, theta_star=x, est_local=el, err_local=abs(el - x), lo_local=lo,
                hi_local=hi, width_t=c, k_grid=3 if f else 0,
                distance=dict(fired=f, k=3 if f else None, **(dict(est=d[0], err=abs(d[0] - x), lo=d[1], hi=d[2]) if f else no)),
                flat=dict(fired=f, **(dict(est=el, err=abs(el - x), lo=lo, hi=hi) if f else no)))


# (phase, t, n, x, est_local, lo_local, hi_local, fired, (est, lo, hi) of w02, of w25, width_t)
HAND = [("reset", 2, 1, 1.0, 1.1, 0.5, 1.5, False, None, None, 1.0),
        ("reset", 3, 2, 2.0, 1.8, 1.0, 1.9, True, (2.1, 2.05, 2.15), (2.0, 1.7, 2.3), 0.5),
        ("reset", 4, 3, 1.5, 1.5, 1.5, 2.5, True, (1.45, 1.4, 1.5), (1.55, 1.2, 1.8), 1.0),
        ("reset", 5, 4, 0.8, 1.0, 0.9, 1.6, False, None, None, 1.0),
        ("reset", 6, 5, 2.5, 2.0, 1.5, 2.4, True, (2.3, 2.2, 2.45), (2.4, 2.1, 2.6), 0.5),
        ("reset", 7, 6, 1.2, 1.3, 1.0, 1.4, True, (1.25, 1.1, 1.3), (1.3, 1.25, 1.35), 1.0),
        ("random", 1, 1, 2.2, 2.0, 1.8, 2.1, True, (2.2, 2.0, 2.4), (2.15, 1.9, 2.5), 0.5),
        ("random", 2, 2, 0.5, 0.7, 0.6, 1.2, False, None, None, 1.0),
        ("random", 3, 3, 3.0, 2.6, 2.0, 2.9, True, (2.8, 2.5, 3.0), (2.7, 2.4, 3.1), 0.5)]
# per query and cell (coverage, below, above, width, score), worked out by hand from HAND
WANT = [{F_: (1, 0, 0, 1.0, 1.0), A_: (1, 0, 0, 1.0, 1.0), B_: (1, 0, 0, 1.0, 1.0)},
        {F_: (0, 0, 1, 0.9, 2.9), A_: (0, 1, 0, 0.1, 1.1), B_: (1, 0, 0, 0.6, 0.6)},
        {F_: (1, 0, 0, 1.0, 1.0), A_: (1, 0, 0, 0.1, 0.1), B_: (1, 0, 0, 0.6, 0.6)},
        {F_: (0, 1, 0, 0.7, 2.7), A_: (0, 1, 0, 0.7, 2.7), B_: (0, 1, 0, 0.7, 2.7)},
        {F_: (0, 0, 1, 0.9, 2.9), A_: (0, 0, 1, 0.25, 1.25), B_: (1, 0, 0, 0.5, 0.5)},
        {F_: (1, 0, 0, 0.4, 0.4), A_: (1, 0, 0, 0.2, 0.2), B_: (0, 1, 0, 0.1, 1.1)},
        {F_: (0, 0, 1, 0.3, 2.3), A_: (1, 0, 0, 0.4, 0.4), B_: (1, 0, 0, 0.6, 0.6)},
        {F_: (0, 1, 0, 0.6, 2.6), A_: (0, 1, 0, 0.6, 2.6), B_: (0, 1, 0, 0.6, 2.6)},
        {F_: (0, 0, 1, 0.9, 2.9), A_: (1, 0, 0, 0.5, 0.5), B_: (1, 0, 0, 0.7, 0.7)}]


def hand(c: str) -> dict:
    """The hand-built record of configuration c (setting H, seed 999).  Phase reset: segment 0 = t 0, 1 without history;
    segment 1 = t 2..8, first visit, n = 1..7 (interval records n = 1..6; n = 7 frozen, none).  Phase random: segment 0 = t 0
    without history; segment 1 = t 1..3, a revisit, n = 1..3.  The queries of HAND; the others x = 1, local estimate 1.05."""
    W, k = S.CFGS[c]["wflat"], (8 if c == "w02" else 9)
    q = {(h[0], h[1]): h for h in HAND}
    streams = []
    for ph, segs in (("reset", ((0, 2, "first"), (2, 7, "first"))), ("random", ((0, 1, "first"), (1, 3, "rev")))):
        B, St = [], []
        for g, (tau, L, vis) in enumerate(segs):
            for n in range(1, L + 1):
                t = tau + n - 1
                h = q.get((ph, t))
                if h is None:
                    B.append(brec(g, vis, n, L, tau, t, 1.0, 1.05, g == 0, False, None, W, 1.0))
                    continue
                d = h[k]
                B.append(brec(g, vis, n, L, tau, t, h[3], h[4], False, h[7], d[0] if h[7] else None, W, h[10]))
                St.append(srec(g, vis, n, tau, t, h[3], h[4], h[5], h[6], h[7], d, h[10]))
        streams.append(dict(seed=999, phase=ph, T=len(B), borrow=B, steps=St))
    return wrap("H", 999, c, streams)


def fake(setting: str, s: int, c: str) -> dict:
    """A made-up run: two phases of six segments (the first without history, 1-3 batches; then 2-9), revisits only in H and P,
    partial windows only in the P settings and half of the H ones, original firing at 65 % of the queries with history; the
    stream (truth, local estimate and interval, firing, windows) the same in both configurations, the distance interval the
    configuration's; truth on an interval's end at about 5 % of the queries each."""
    W = S.CFGS[c]["wflat"]
    streams = []
    for ip, ph in enumerate(("reset", "random")):
        rng = np.random.default_rng([S.SET1.index(setting), s, ip, 59])
        rc = np.random.default_rng([S.SET1.index(setting), s, ip, 59, 1 + list(S.CFGS).index(c)])
        B, St, t = [], [], 0
        for g in range(6):
            L = int(rng.integers(1, 4)) if g == 0 else int(rng.integers(2, 10))
            vis = "rev" if g and setting in S.RECUR1 and rng.random() < 0.5 else "first"
            nh, tau = g == 0, t
            for n in range(1, L + 1):
                x = round(1.0 + 1.5 * float(rng.random()), 6)
                el = round(x + float(rng.normal(0.0, 0.3)), 6)
                lo, hi = round(el - float(rng.uniform(0.1, 0.8)), 6), round(el + float(rng.uniform(0.1, 0.8)), 6)
                u = rng.random()
                if u < 0.05:
                    lo, hi = x, max(hi, x)
                elif u < 0.10:
                    lo, hi = min(lo, x), x
                cw = 0.5 if setting.startswith("P") or rng.random() < 0.5 else 1.0
                f = (not nh) and bool(rng.random() < 0.65)
                dt = None if nh else round(float(rng.random()), 6)
                sc = 0.15 if c == "w02" else 0.25
                e = round(x + float(rc.normal(0.0, sc)), 6)
                dlo, dhi = round(e - float(rc.uniform(0.02, 2 * sc)), 6), round(e + float(rc.uniform(0.02, 2 * sc)), 6)
                v = rc.random()
                if v < 0.05:
                    dlo, dhi = x, max(dhi, x)
                elif v < 0.10:
                    dlo, dhi = min(dlo, x), x
                B.append(brec(g, vis, n, L, tau, t, x, el, nh, f, e, W, cw, dt))
                if not nh and n <= 6:
                    St.append(srec(g, vis, n, tau, t, x, el, lo, hi, f, (e, dlo, dhi), cw))
                t += 1
        streams.append(dict(seed=s, phase=ph, T=t, borrow=B, steps=St))
    return wrap(setting, s, c, streams)


def write_fakes(d: Path) -> dict:
    J = {(k, s, c): fake(k, s, c) for k in S.SET1 for s in DEV for c in S.CFGS}
    names = S.runs(DEV)
    for key, r in J.items():
        (d / f"{names[key]}.json").write_text(json.dumps(r), encoding="utf-8")
    return J


# ------------------------------------------------------------------------------------------------ by loops
def queries(a: dict, b: dict) -> list:
    """The queries of a run from the raw interval records of its w02 (a) and w25 (b) JSONs, by loops: n, visit, fired, full
    window, truth and {cell: (L, U)}."""
    out = []
    for sa, sb in zip(a["streams"], b["streams"]):
        for qa, qb in zip(sa["steps"], sb["steps"]):
            f = qa["distance"]["fired"]
            loc = (qa["lo_local"], qa["hi_local"])
            iv = {F_: loc, A_: (qa["distance"]["lo"], qa["distance"]["hi"]) if f else loc,
                  B_: (qb["distance"]["lo"], qb["distance"]["hi"]) if f else (qb["lo_local"], qb["hi_local"])}
            out.append(dict(n=qa["n"], visit=qa["visit"], fired=f, full=qa["width_t"] == 1.0, x=qa["theta_star"], iv=iv))
    return out


def mq(q: dict, cell: str, what: str) -> float:
    L, U = q["iv"][cell]
    x = q["x"]
    return {"cov": float(L <= x <= U), "below": float(x < L), "above": float(x > U), "width": U - L,
            "score": (U - L) + 20.0 * (max(L - x, 0.0) + max(x - U, 0.0))}[what]


def pick(q: dict, ng: str, vis: str, fired=None, window=None) -> bool:
    return (q["n"] in NSET[ng] and vis in ("all", q["visit"]) and (fired is None or q["fired"] == (fired == "fired"))
            and (window is None or q["full"] == (window == "full")))


def seedv(Q: dict, k: str, cell: str, what: str, ng: str, vis: str = "all", fired=None, window=None) -> dict:
    """{seed: mean over the seed's picked queries} (diff: below - above)."""
    if what == "diff":
        b, a = (seedv(Q, k, cell, w, ng, vis, fired, window) for w in ("below", "above"))
        return {s: b[s] - a[s] for s in b}
    return {s: mean([mq(q, cell, what) for q in Q[k, s] if pick(q, ng, vis, fired, window)]) for s in sorted({s for _, s in Q})}


def setv(Q, k, cell, what, ng, vis="all", fired=None, window=None) -> float:
    if what == "diff":
        return setv(Q, k, cell, "below", ng, vis, fired, window) - setv(Q, k, cell, "above", ng, vis, fired, window)
    return mean(list(seedv(Q, k, cell, what, ng, vis, fired, window).values()))


def aggv(Q, cell, what, ng, vis="all", fired=None, window=None) -> tuple:
    """(value, {seed: value}) of the aggregate over the eight settings, by loops."""
    if what == "diff":
        (b, bs), (a, as_) = (aggv(Q, cell, w, ng, vis, fired, window) for w in ("below", "above"))
        return b - a, {s: bs[s] - as_[s] for s in bs}
    ks = sorted({k for k, _ in Q})
    sv = {k: seedv(Q, k, cell, what, ng, vis, fired, window) for k in ks}
    seeds = sorted({s for _, s in Q})
    return mean([mean(list(sv[k].values())) for k in ks]), {s: mean([sv[k][s] for k in ks]) for s in seeds}


def counts(Q, k, cell, ng, vis="all", fired=None, window=None) -> dict:
    qs = [q for s in sorted({s for _, s in Q}) for q in Q[k, s] if pick(q, ng, vis, fired, window)]
    return dict(queries=len(qs), fired=sum(q["fired"] for q in qs), miss_below=int(sum(mq(q, cell, "below") for q in qs)),
                miss_above=int(sum(mq(q, cell, "above") for q in qs)))


# ------------------------------------------------------------------------------------------------ the interval records
def t_hand():
    """Extraction, matching, every per-query measure and the block means on a record built by hand."""
    J = {c: hand(c) for c in S.CFGS}
    x = {c: S.steps_1d(J[c]) for c in S.CFGS}
    b = {c: S.borrow_1d(J[c]) for c in S.CFGS}
    ok("hand-built record: passes every check of its run (settings, layout, borrow records, interval records, matching, pair)",
       all(S.check_1d(J[c], "H", 999, c) == [] and S6.layout_1d(J[c]) == [] and S.borrow_checks(b[c], S.CFGS[c]["wflat"]) == []
           and S.steps_checks(x[c]) == [] and S.match(x[c], b[c]) == [] for c in S.CFGS)
       and S.pair(x["w02"], b["w02"], x["w25"], b["w25"]) == [])
    q = S.run_1d(x["w02"], x["w25"])
    want = {F_: [(h[5], h[6]) for h in HAND], A_: [(h[8][1], h[8][2]) if h[7] else (h[5], h[6]) for h in HAND],
            B_: [(h[9][1], h[9][2]) if h[7] else (h[5], h[6]) for h in HAND]}
    ok("... the intervals: flat = lo_local / hi_local; (0.45, 0.02) / (0.45, 0.25) = w02's / w25's distance.lo / hi where it "
       "fires, else local; the queries in order (n, visit, fired, window, truth)",
       all(list(zip(q.lo[c], q.hi[c])) == want[c] for c in S.CELLS)
       and q.n.tolist() == [h[2] for h in HAND] and q.rev.tolist() == [h[0] == "random" for h in HAND]
       and q.fired.tolist() == [h[7] for h in HAND] and q.full.tolist() == [h[10] == 1.0 for h in HAND]
       and q.x.tolist() == [h[3] for h in HAND])
    bad = [f"query {i} {c} {m}" for i, w in enumerate(WANT) for c in S.CELLS for j, m in enumerate(S.MEAS)
           if abs(q.v[c][m][i] - w[c][j]) > 1e-12]
    ok("... per query, by hand: coverage (closed interval: truth on L or U is covered), below (x < L), above (x > U), width, "
       "score = width + 20 x miss", not bad, "; ".join(bad[:4]))
    R = {999: q}
    cases = [  # (cell, n group, visit, fired, window, measure, value by hand)
        (B_, "1-3", "all", None, None, "cov", 5 / 6), (B_, "1-3", "all", None, None, "below", 1 / 6),
        (B_, "1-3", "all", None, None, "above", 0.0), (B_, "1-3", "all", None, None, "width", 4.1 / 6),
        (B_, "1-3", "all", None, None, "score", 6.1 / 6), (B_, "1-3", "all", None, None, "diff", 1 / 6),
        (F_, "1-3", "all", None, None, "cov", 2 / 6), (F_, "1-3", "all", None, None, "above", 3 / 6),
        (F_, "1-3", "all", None, None, "width", 4.7 / 6), (F_, "1-3", "all", None, None, "score", 12.7 / 6),
        (F_, "1-3", "all", None, None, "diff", -2 / 6),
        (A_, "4-6", "all", None, None, "cov", 1 / 3), (A_, "4-6", "all", None, None, "below", 1 / 3),
        (A_, "4-6", "all", None, None, "above", 1 / 3), (A_, "4-6", "all", None, None, "width", 1.15 / 3),
        (A_, "4-6", "all", None, None, "score", 4.15 / 3),
        (B_, "1-3", "rev", None, None, "cov", 2 / 3), (B_, "1-3", "first", None, None, "cov", 1.0),
        (B_, "1-3", "all", "fired", None, "cov", 1.0), (B_, "1-3", "all", "fired", None, "width", 2.5 / 4),
        (B_, "1-3", "all", "not fired", None, "cov", 0.5), (F_, "1-3", "all", None, "full", "cov", 2 / 3),
        (A_, "1-3", "all", None, "partial", "cov", 2 / 3), (B_, "5", "all", None, None, "cov", 1.0),
        (B_, "6", "all", None, None, "score", 1.1), (A_, "6", "first", None, None, "width", 0.2)]
    bad = [f"{c} {ng} {v} {f} {w} {m}: {S.block(R, c, ng, v, f, w)[m]} / {want_}" for c, ng, v, f, w, m, want_ in cases
           if abs(S.block(R, c, ng, v, f, w)[m] - want_) > 1e-12]
    x3 = S.block(R, B_, "1-3")
    x4 = S.block(R, F_, "1-3")
    ok("... block means by hand (n groups, visits, fired / not fired, full / partial windows) and counts (6 primary queries, "
       "4 fired; misses: (0.45, 0.25) 1 below, flat 1 below and 3 above)", not bad
       and (x3["queries"], x3["fired"], x3["miss_below"], x3["miss_above"]) == (6, 4, 1, 0)
       and (x4["miss_below"], x4["miss_above"]) == (1, 3) and math.isnan(S.block(R, B_, "1-3", "rev", "not fired", "partial")["cov"])
       and S.block(R, B_, "1-3", "rev", "not fired", "partial")["queries"] == 0, "; ".join(bad[:3]))

    def stops(c, edit, *words, f=None):
        """The words in what the check f (default: the record's checks in order) finds after edit."""
        j = copy.deepcopy(J)
        edit(j[c])
        if f is None:
            xs, bs = S.steps_1d(j[c]), S.borrow_1d(j[c])
            got = S.borrow_checks(bs, S.CFGS[c]["wflat"]) or S.steps_checks(xs) or S.match(xs, bs)
        else:
            got = f(j)
        return bool(got) and all(any(w in g for g in got) for w in words) if words else got == []
    st = lambda j, ph: next(z for z in j["streams"] if z["phase"] == ph)["steps"]
    bo = lambda j, ph: next(z for z in j["streams"] if z["phase"] == ph)["borrow"]

    def setp(ph, i, key, v, sub=None):
        def f(j):
            r = st(j, ph)[i] if sub is None else st(j, ph)[i][sub]
            r[key] = v(r[key]) if callable(v) else v
        return f

    def fire(j):                     # distance (and the flat source) fire at reset's first query: the records then disagree
        r = st(j, "reset")[0]
        r["distance"].update(fired=True, est=1.0, err=0.0, lo=0.8, hi=1.2, k=3)
        r["flat"].update(fired=True, est=r["est_local"], err=r["err_local"], lo=r["lo_local"], hi=r["hi_local"])
    cases = [
        ("w25", setp("reset", 1, "theta_star", lambda v: v + 0.01), ["truth"]),
        ("w02", setp("random", 1, "est_local", lambda v: v + 1e-8), ["local estimate"]),
        ("w25", fire, ["firing (distance against original)"]),
        ("w02", setp("reset", 1, "est", lambda v: v + 1e-8, "distance"), ["estimate where it fires"]),
        ("w25", setp("reset", 1, "k_grid", 4), ["retrieval set size"]),
        ("w02", setp("reset", 2, "width_t", 0.5), ["window (width_t against c_t)"]),
        ("w25", setp("random", 0, "visit", "first"), ["position (n, segment, visit)"]),
        ("w02", lambda j: st(j, "reset").pop(3), ["1 without an interval record, 0 interval records without one"]),
        ("w25", lambda j: st(j, "reset").append(dict(st(j, "reset")[0], t=0, seg=0)),
         ["0 without an interval record, 1 interval records without one"]),
        ("w02", lambda j: st(j, "random").append(copy.deepcopy(st(j, "random")[0])), ["an interval record twice"]),
        ("w25", setp("reset", 0, "lo_local", 1.6), ["a local interval with L > U"]),
        ("w02", setp("reset", 0, "lo", 0.5, "distance"), ["distance has an interval where it does not fire"]),
        ("w25", setp("reset", 1, "hi", None, "distance"), ["distance fires without its estimate or interval"]),
        ("w02", setp("reset", 1, "lo", 2.2, "distance"), ["distance's interval with L > U"]),
        ("w25", setp("reset", 1, "lo", lambda v: v + 0.01, "flat"), ["the flat source's estimate or interval"]),
        ("w02", setp("reset", 0, "fired", True, "flat"), ["the flat source does not fire where distance does"]),
        ("w25", setp("reset", 5, "n", 7), ["n outside 1..6"]),
        ("w02", setp("reset", 4, "theta_star", None), ["a missing or non-finite position, truth"]),
        ("w25", lambda j: bo(j, "reset").__getitem__(3)["original"].__setitem__("err", 0.5), ["errors of original are not"]),
        ("w02", lambda j: bo(j, "reset").__getitem__(2)["original"].__setitem__("hmass", 0.75), ["original: history mass"]),
    ]
    bad = [f"{c} {w}" for c, e, w in cases if not stops(c, e, *w)]
    ok("hand-built record: each disagreement stops it, named: truth, local estimate (1e-8), firing, estimate where it fires "
       "(1e-8), k_grid, window, visit, a query without an interval record, an interval record without a query, one twice, L > U "
       "(local and distance's), an interval where distance does not fire, none where it does, the flat source off the local "
       "interval or firing elsewhere, n = 7, a missing truth; a borrow error or history mass off", not bad, "; ".join(bad[:3]))
    def reflect(rule, t, e=None):    # the estimate of rule at reset's batch t reflected across theta* (its error unchanged)
        def f(j):
            r = bo(j, "reset")[t]
            r[rule]["est"] = 2.0 * r["theta_star"] - r[rule]["est"] if e is None else r[rule]["est"] + e
        return f

    def bc(edit, c="w25"):
        j = copy.deepcopy(J[c])
        edit(j)
        return S.borrow_checks(S.borrow_1d(j), S.CFGS[c]["wflat"])
    ok("borrow records: an estimate of a rule that does not fire reflected across theta* (its error unchanged) stops it: "
       "original at a query, at a batch without history, flat where original fires; within 1e-10 it passes (where original "
       "fires its estimate is the matching's: distance's)",
       bc(reflect("original", 2)) == ["original does not fire and its estimate is not the local estimate"]
       and bc(reflect("original", 0), "w02") == ["original does not fire and its estimate is not the local estimate"]
       and bc(reflect("flat", 3)) == ["flat does not fire and its estimate is not the local estimate"]
       and bc(reflect("flat", 3, 1e-10)) == [] and bc(reflect("original", 4)) == []
       and any("estimate where it fires" in z for z in (lambda j: S.match(S.steps_1d(j), S.borrow_1d(j)))(
           (lambda j: (reflect("original", 4)(j), j)[1])(copy.deepcopy(J["w25"])))))
    ok("... within the tolerance 1e-9 (1e-10 on the local estimate and on distance's estimate) it passes",
       stops("w02", setp("random", 1, "est_local", lambda v: v + 1e-10)) and stops("w02", setp("reset", 1, "est", lambda v: v + 1e-10, "distance")))

    def pr(j):
        xs = {c: S.steps_1d(j[c]) for c in S.CFGS}
        bs = {c: S.borrow_1d(j[c]) for c in S.CFGS}
        return S.pair(xs["w02"], bs["w02"], xs["w25"], bs["w25"])

    def kk(j):                       # w25's retrieval set size at t = 3 of reset, in both of its records
        st(j, "reset")[1]["k_grid"] = 4
        bo(j, "reset")[3]["k_grid"] = 4
        bo(j, "reset")[3]["original"]["k"] = 4

    def truth(j):                    # w25's truth at t = 3 of reset moved in both of its records (errors with it)
        for r in (st(j, "reset")[1], bo(j, "reset")[3]):
            r["theta_star"] += 0.01
            r["err_local"] = abs(r["est_local"] - r["theta_star"])
        b_ = bo(j, "reset")[3]
        for rl in ("original", "flat"):
            b_[rl]["err"] = abs(b_[rl]["est"] - b_["theta_star"])
        st(j, "reset")[1]["distance"]["err"] = abs(st(j, "reset")[1]["distance"]["est"] - b_["theta_star"])
    cases = [(setp("reset", 0, "lo_local", 0.45), "flat_endpoints"), (setp("random", 1, "hi_local", 1.3), "flat_endpoints"),
             (kk, "retrieval"), (truth, "truth")]
    ok("pair: w25's flat endpoints differing from w02's (where nothing fires), its retrieval set size, its truth (each "
       "consistent within w25, which passes its own checks, so only the pair sees it)",
       all(stops("w25", e) for e, _ in cases) and all(stops("w25", e, w, f=pr) for e, w in cases)
       and pr(J) == [])


def exact(x, b) -> bool:
    """distance's estimate where it fires, the local estimate and the truth of the interval records are the borrow records'
    (original's) to the last digit."""
    where = {(p, t): i for i, (p, t) in enumerate(zip(b.phase, b.t))}
    i = np.array([where[k] for k in zip(x.phase, x.t)], int)
    return (np.array_equal(x.est[x.fired], b.est["original"][i][x.fired]) and np.array_equal(x.est_loc, b.est_loc[i])
            and np.array_equal(x.x, b.theta[i]))


def t_real():
    """Real 64-particle runs of the screen (seed 999, design H, eight segments): the records the summary reads."""
    t0 = time.perf_counter()
    r = {"w02": run1(SMALL + " --horizon 6"), "w25": run1(SMALL + " --horizon 6 " + TUNED25),
         "w25h3": run1(SMALL + " --horizon 3 " + TUNED25)}
    bad = {c: S.check_1d(r[c], "H", 999, c) for c in S.CFGS}
    ok("real runs: their description is the specification's apart from the small run's own options (eight segments, 64 "
       "particles): horizon 6, the priors distance all flat with pop-fallback, v4.2 intervals, the rules original flat, W",
       all(sorted(z.split(" ")[0] for z in bad[c]) == ["cfg", "particles"] for c in S.CFGS), str(bad))
    x = {c: S.steps_1d(r[c]) for c in S.CFGS}
    b = {c: S.borrow_1d(r[c]) for c in S.CFGS}
    ok("... the borrow records, the interval records and their matching pass (distance = original: truth, local estimate, "
       "firing and estimate exactly; k_grid; window), and the pair (flat's endpoints and estimate identical)",
       all(S6.layout_1d(r[c]) == [] and S.borrow_checks(b[c], S.CFGS[c]["wflat"]) == [] and S.steps_checks(x[c]) == []
           and S.match(x[c], b[c]) == [] for c in S.CFGS) and S.pair(x["w02"], b["w02"], x["w25"], b["w25"]) == []
       and all(exact(x[c], b[c]) for c in S.CFGS))
    q = S.run_1d(x["w02"], x["w25"])
    Q = queries(r["w02"], r["w25"])
    bad = [f"{i} {c}" for i, z in enumerate(Q) for c in S.CELLS if (q.lo[c][i], q.hi[c][i]) != z["iv"][c]]
    bad += [f"{i} {c} {m}" for i, z in enumerate(Q) for c in S.CELLS for m in S.MEAS if abs(q.v[c][m][i] - mq(z, c, m)) > 1e-12]
    ok(f"... every interval and per-query measure of the {len(Q)} queries by loops over the raw records", not bad
       and len(Q) == len(q.n), "; ".join(bad[:3]))
    elig = sum(1 for st in r["w25"]["streams"] for z in st["borrow"] if not z["no_hist"] and z["n"] <= 6)
    f = q.fired
    diff = ~((q.lo[A_] == q.lo[B_]) & (q.hi[A_] == q.hi[B_]))
    ok(f"... the records cover the cases: {len(Q)} queries = the history-eligible borrow records with n <= 6 ({elig}); fired "
       f"{int(f.sum())}, not {int((~f).sum())}; revisits {int(q.rev.sum())}; n 1..6; full windows {int(q.full.sum())}, partial "
       f"{int((~q.full).sum())}; the W = 0.02 and 0.25 intervals differ at {int(diff.sum())} of the fired queries and nowhere "
       "else", len(Q) == elig and f.any() and (~f).any() and q.rev.any() and (~q.rev).any() and sorted(set(q.n)) == list(range(1, 7))
       and q.full.any() and (~q.full).any() and not diff[~f].any() and diff[f].mean() > 0.9)
    h3, h6 = r["w25h3"], r["w25"]
    ok("--horizon 6 instead of 3 adds the interval records n = 4..6 and changes nothing else: the borrow records and the "
       "records n <= 3 identical",
       all(a["borrow"] == z["borrow"] for a, z in zip(h3["streams"], h6["streams"]))
       and all(a["steps"] == [s for s in z["steps"] if s["n"] <= 3] for a, z in zip(h3["streams"], h6["streams"]))
       and any(s["n"] > 3 for z in h6["streams"] for s in z["steps"]), f"{time.perf_counter() - t0:.0f} s")


def t_smoke():
    """The launcher's development runs of seed 999 (folder BRPC_V59_SMOKE): they pass the summary's checks, and every interval
    and measure of the summary over them is the one by loops over the raw records."""
    d = os.environ.get("BRPC_V59_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V59_SMOKE to a folder of the launcher's runs of seed 999")
        return
    X = S.load(d, (999,))
    names = S.runs((999,))
    Q, bad = {}, []
    for k in S.SET1:
        J = {c: json.loads((Path(d) / f"{names[k, 999, c]}.json").read_text(encoding="utf-8")) for c in S.CFGS}
        Q[k, 999] = queries(J["w02"], J["w25"])
        q = X[k][999]
        bad += [f"{k} {i} {c}" for i, z in enumerate(Q[k, 999]) for c in S.CELLS if (q.lo[c][i], q.hi[c][i]) != z["iv"][c]]
    M = S.measures(X)
    for k in S.SET1:
        for v in S.visits(k):
            for ng in S.NGS:
                for c in S.CELLS:
                    for m in S.PMEAS:
                        a, w = M["sv"][k][v][ng][c][m], setv(Q, k, c, m, ng, v)
                        if not (abs(a - w) <= 1e-12 or (a != a and w != w)):
                            bad.append(f"{k} {v} {ng} {c} {m}")
    for ng in S.NGS:
        for c in S.CELLS:
            for m in S.PMEAS:
                a, w = M["agg"]["all"][ng][c][m], aggv(Q, c, m, ng)[0]
                if not abs(a - w) <= 1e-12:
                    bad.append(f"aggregate {ng} {c} {m}")
    n = sum(len(z) for z in Q.values())
    ok(f"smoke runs ({d}): pass every check; their {n} queries' intervals and every measure (setting x visit x n, aggregate) "
       "by loops", not bad, "; ".join(bad[:3]))


# ------------------------------------------------------------------------------------------------ the summary
def t_summary():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        J = write_fakes(d)
        args = ["--dir", td, "--seeds", *map(str, DEV)]
        with redirect_stdout(io.StringIO()) as o:
            S.main(args)
        X = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        md = o.getvalue()
        ok("the made-up development set (48 runs) passes every check; marked DEVELOPMENT SET", "DEVELOPMENT SET" in md
           and X["development"] and X["seeds"] == list(DEV) and X["version"] == S.VERSION)
        Q = {(k, s): queries(J[k, s, "w02"], J[k, s, "w25"]) for k in S.SET1 for s in DEV}
        allq = [q for z in Q.values() for q in z]
        on_end = sum(q["x"] in q["iv"][c] for q in allq for c in S.CELLS)
        ok(f"... it has every kind of query: {len(allq)} queries, fired {sum(q['fired'] for q in allq)}, revisits "
           f"{sum(q['visit'] == 'rev' for q in allq)} (H, P only), full windows {sum(q['full'] for q in allq)}, truth on an end "
           f"{on_end}, misses below and above in every cell, segments shorter than 6",
           all(0 < sum(q[k_] for q in allq) < len(allq) for k_ in ("fired", "full")) and on_end > 0
           and {k for (k, _), z in Q.items() if any(q["visit"] == "rev" for q in z)} == set(S.RECUR1)
           and all(any(mq(q, c, w) for q in allq) for c in S.CELLS for w in ("below", "above"))
           and any(r["len"] < 6 and not r["no_hist"] for j in J.values() for z in j["streams"] for r in z["borrow"]))
        M, bad = X["measures"], []

        def close(name, a, b, tol=1e-12):
            a = math.nan if a is None else a
            if not (a == b or (abs(a - b) <= tol * max(1.0, abs(b)) if a == a and b == b else (a != a and b != b))):
                bad.append(f"{name}: {a} / {b}")

        def same_block(name, got, k=None, cell=None, ng=None, vis="all", fired=None, window=None):
            for m in S.PMEAS:
                if k is None:
                    v, sv = aggv(Q, cell, m, ng, vis, fired, window)
                else:
                    v, sv = setv(Q, k, cell, m, ng, vis, fired, window), seedv(Q, k, cell, m, ng, vis, fired, window)
                close(f"{name} {m}", got[m], v)
                for s in DEV:
                    close(f"{name} {m} seed {s}", got["seeds"][m][str(s)], sv[s])
            ks = [k] if k is not None else list(S.SET1)
            cn = {w: sum(counts(Q, z, cell, ng, vis, fired, window)[w] for z in ks) for w in S.COUNTS}
            if any(got[w] != cn[w] for w in S.COUNTS):
                bad.append(f"{name} counts {[got[w] for w in S.COUNTS]} / {cn}")
        for k in S.SET1:
            for v in S.VIS:
                for ng in S.NGS:
                    for c in S.CELLS:
                        same_block(f"{k} {v} {ng} {c}", M["sv"][k][v][ng][c], k, c, ng, v)
        for v in S.VIS:
            for ng in S.NGS:
                for c in S.CELLS:
                    same_block(f"aggregate {v} {ng} {c}", M["agg"][v][ng][c], None, c, ng, v)
                    want = [z for z in S.SET1 if counts(Q, z, c, ng, v)["queries"]]
                    if M["agg"][v][ng][c]["settings"] != want:
                        bad.append(f"aggregate {v} {ng} {c} settings")
        for f in S.FIRED:
            for v in S.VIS:
                for ng in (S.PRIMARY, S.SECONDARY):
                    for c in S.CELLS:
                        same_block(f"{f} aggregate {v} {ng} {c}", M["fired_agg"][f][v][ng][c], None, c, ng, v, fired=f)
                        for k in S.SET1:
                            same_block(f"{f} {k} {v} {ng} {c}", M["fired"][f][k][v][ng][c], k, c, ng, v, fired=f)
        for w in S.WINDOWS:
            for ng in (S.PRIMARY, S.SECONDARY):
                for c in S.CELLS:
                    same_block(f"{w} aggregate {ng} {c}", M["window_agg"][w][ng][c], None, c, ng, window=w)
                    for k in S.SET1:
                        same_block(f"{w} {k} {ng} {c}", M["window"][w][k][ng][c], k, c, ng, window=w)
        for a_, b_ in S.PAIRS:
            P = M["pairs"][f"{a_} - {b_}"]
            scopes = [("aggregate", v, ng, lambda c, m, v=v, ng=ng: aggv(Q, c, m, ng, v)[1]) for v in S.VIS
                      for ng in (S.PRIMARY, S.SECONDARY)]
            scopes += [(k, v, ng, lambda c, m, k=k, v=v, ng=ng: seedv(Q, k, c, m, ng, v)) for k in S.SET1 for v in S.visits(k)
                       for ng in (S.PRIMARY, S.SECONDARY)]
            for sc, v, ng, fn in scopes:
                g = P["aggregate"][v][ng] if sc == "aggregate" else P["settings"][sc][v][ng]
                for m in S.PMEAS:
                    x, y = fn(a_, m), fn(b_, m)
                    dd = [0.0 if abs(x[s] - y[s]) < 1e-9 else x[s] - y[s] for s in DEV]
                    m_, sd = mean(dd), math.sqrt(sum((z - mean(dd)) ** 2 for z in dd) / 2)
                    for i, z in enumerate((g[m]["mean"], g[m]["lo"], g[m]["hi"], g[m]["p"])):
                        close(f"pair {a_} - {b_} {sc} {v} {ng} {m} [{i}]", z, (m_, m_ - TQ2 * sd / math.sqrt(3),
                                                                              m_ + TQ2 * sd / math.sqrt(3), flip(dd))[i], 1e-9)
        ok("every measure by loops over the raw records: coverage, below, above, below - above, width, score (seed values, "
           "setting means, the aggregate with settings weighted equally and its seed values) and the counts (queries, fired, "
           "misses) by setting x visit x n (1..6, 1-3, 4-6), fired / not fired and full / partial window (with aggregates); the "
           "paired seed differences against flat and (0.45, 0.02) (mean, t interval, sign-flip p)", not bad, "; ".join(bad[:4]))
        x = M["agg"]["all"]["1-3"][B_]
        ok("... the aggregate (settings weighted equally) = the mean over the seeds of the seeds' aggregates (no setting misses "
           "a seed)", abs(x["cov"] - mean(list(x["seeds"]["cov"].values()))) < 1e-12
           and abs(x["score"] - mean(list(x["seeds"]["score"].values()))) < 1e-12)
        # the readings from the numbers by loops
        A, As = {m: aggv(Q, B_, m, "1-3")[0] for m in S.MEAS}, {m: aggv(Q, B_, m, "1-3")[1] for m in S.MEAS}
        Fl, Fs = {m: aggv(Q, F_, m, "1-3")[0] for m in S.MEAS}, {m: aggv(Q, F_, m, "1-3")[1] for m in S.MEAS}
        inr = lambda v, a, b: a - 1e-9 <= v <= b + 1e-9
        four = lambda c, b, a: inr(c, 0.87, 0.93) and inr(b, 0.02, 0.08) and inr(a, 0.02, 0.08) and abs(b - a) <= 0.03 + 1e-9
        c1 = [inr(A["cov"], 0.87, 0.93), inr(A["below"], 0.02, 0.08), inr(A["above"], 0.02, 0.08),
              abs(A["below"] - A["above"]) <= 0.03 + 1e-9,
              sum(four(As["cov"][s], As["below"][s], As["above"][s]) for s in DEV) >= 2]
        c2 = []
        for k in S.SET1:
            for v in ("first", "rev") if k in S.RECUR1 else ("first",):
                c2 += [inr(setv(Q, k, B_, "cov", "1-3", v), 0.84, 0.96),
                       abs(setv(Q, k, B_, "below", "1-3", v) - setv(Q, k, B_, "above", "1-3", v)) <= 0.06 + 1e-9]
        for n in ("1", "2", "3"):
            c2 += [inr(aggv(Q, B_, "cov", n)[0], 0.84, 0.96), abs(aggv(Q, B_, "diff", n)[0]) <= 0.06 + 1e-9]
        c3 = [A["width"] <= Fl["width"] + 1e-9, A["score"] <= 0.95 * Fl["score"] + 1e-9,
              sum(As["score"][s] < Fs["score"][s] - 1e-9 for s in DEV) >= 2]
        RR = X["readings"]
        every = all(c1) and all(c2) and all(c3)
        off = [k for k, z in (("1", c1), ("2", c2), ("3", c3)) if not all(z)]
        ok(f"readings 1-3 by hand from the numbers by loops: {len(c1)} + {len(c2)} + {len(c3)} conditions, the readings met, the "
           f"statement ({RR['statement']})", [c["met"] for c in RR["conditions"]] == c1 + c2 + c3
           and RR["passed"] == {"1": all(c1), "2": all(c2), "3": all(c3)} and RR["all"] == every
           and RR["statement"] == (S.CLAIM if every else f"{S.NOCLAIM}: reading{'s' * (len(off) > 1)} {', '.join(off)} not met")
           and [c["scope"] for c in RR["conditions"]][5:27:2] == [f"{k} {v}" for k in S.SET1 for v in (
               ("first", "rev") if k in S.RECUR1 else ("first",))] + ["n = 1"])
        def dirs(c, b, a):
            out = []
            for v, lo, hi, nm in ((c, 0.87, 0.93, "coverage"), (b, 0.02, 0.08, "below-tail"), (a, 0.02, 0.08, "above-tail"),
                                  (b - a, -0.03, 0.03, "imbalance")):
                if nm == "coverage":
                    out += ["under-coverage"] * (v < lo - 1e-9) + ["over-coverage"] * (v > hi + 1e-9)
                elif nm == "imbalance":
                    out += ["imbalance below > above"] * (v > hi + 1e-9) + ["imbalance above > below"] * (v < lo - 1e-9)
                else:
                    out += [f"{nm} excess"] * (v > hi + 1e-9) + [f"{nm} deficit"] * (v < lo - 1e-9)
            return out
        dl = lambda cell, f=None: dirs(*(aggv(Q, cell, m, "1-3", fired=f)[0] for m in ("cov", "below", "above")))
        mine = dl(B_)
        AI, fl = X["aids"], list(X["aids"]["flags"])
        ok(f"aids by loops: failure directions of (0.45, 0.25) {mine}, flat {dl(F_)}, on the fired queries "
           f"{dl(B_, 'fired')} / flat {dl(F_, 'fired')}; shared by flat and where it fires (paired) from them",
           AI["directions"][B_] == mine and AI["directions"][F_] == dl(F_) and AI["directions"][f"{B_}, fired"] == dl(B_, "fired")
           and AI["directions"][f"{F_}, fired"] == dl(F_, "fired") and AI["directions"][f"{B_}, not fired"] == dl(B_, "not fired")
           and AI["flags"][fl[3]] == [x for x in mine if x in dl(F_)]
           and AI["flags"][fl[4]] == [x for x in mine if x in dl(B_, "fired") and x not in dl(F_, "fired")] and mine)
        r_, f_ = aggv(Q, B_, "diff", "1-3", fired="fired"), aggv(Q, F_, "diff", "1-3", fired="fired")
        dd = [0.0 if abs(r_[1][s] - f_[1][s]) < 1e-9 else r_[1][s] - f_[1][s] for s in DEV]
        fp = AI["fired_paired"]["diff"]
        sd_ = math.sqrt(sum((z - mean(dd)) ** 2 for z in dd) / 2)
        ok("... the paired fired-only signed tail difference (0.45, 0.25) minus flat by loops: per seed, mean, t interval, "
           "sign-flip p, both cells' values", all(abs(a - b) <= 1e-9 for a, b in (
               (fp["mean"], mean(dd)), (fp["lo"], mean(dd) - TQ2 * sd_ / math.sqrt(3)), (fp["hi"], mean(dd) + TQ2 * sd_ / math.sqrt(3)),
               (fp["p"], flip(dd)), (fp["rule"], r_[0]), (fp["flat"], f_[0])))
           and all(abs(fp["v"][str(s)] - z) <= 1e-12 for s, z in zip(DEV, dd)) and "Paired on the fired queries" in md)
        ok("... the score against (0.45, 0.02): reported (ratio and per seed), no role",
           abs(RR["against_w02"]["ratio"] - A["score"] / aggv(Q, A_, "score", "1-3")[0]) < 1e-12
           and RR["against_w02"]["role"] == "reported, no role")
        cell = r"(-|\d+\.\d{4} / \d+\.\d{4} / \d+\.\d{4} / \d+\.\d{4} / \d+\.\d{4} \[\d+/\d+\])"

        def rows(head):
            sec = md.split(head)[1].split("\n## ")[0]
            return [ln.strip(" |").split(" | ") for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| setting")
                    and not ln.startswith("| n |")]
        sv_rows, n_rows, ag_rows = rows("## By setting and visit\n"), rows("## By setting, visit and n"), rows("## Aggregate:")
        ok("tables: the aggregate (72 rows), by setting and visit (24 rows: rev and all only in H and P), by setting, visit and "
           "n (72 rows), fired / not fired, windows, paired differences; each cell coverage / below / above / width / score "
           "[misses]", len(ag_rows) == 72 and len(sv_rows) == 24 and len(n_rows) == 72
           and all(re.fullmatch(cell, z) for r in sv_rows + n_rows for z in r[4:])
           and [r[:2] for r in sv_rows[:8:2]] == [["H", "first"], ["H", "rev"], ["H", "all"], ["P", "first"]]
           and all(h in md for h in ("## Fired-only and not fired", "## Full / partial window", "## Paired seed differences",
                                     "## Interpretation aids", "Reading 1 per seed", "Reading 3 per seed")))
        # the checks stop the summary
        names = S.runs(DEV)

        def tamper(keys, f, *words):
            keep = {}
            for key in keys:
                p = d / f"{names[key]}.json"
                keep[p] = p.read_text(encoding="utf-8")
                r = json.loads(keep[p])
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            res = refused(lambda: S.main(args), *words)
            for p, t in keep.items():
                p.write_text(t, encoding="utf-8")
            return res

        def put(path, v):
            def f(r):
                x_ = r
                for k_ in path[:-1]:
                    x_ = x_[k_]
                x_[path[-1]] = v(x_[path[-1]]) if callable(v) else v
            return f
        bo = lambda r, ph: next(z for z in r["streams"] if z["phase"] == ph)["borrow"]
        st = lambda r, ph: next(z for z in r["streams"] if z["phase"] == ph)["steps"]
        fs = lambda r, v: next(z for z in st(r, "reset") if z["distance"]["fired"] is v)
        bf = lambda r, v: next(z for z in bo(r, "reset") if z["original"]["fired"] is v and not z["no_hist"])

        def fire(r):                 # distance fires at a query where original does not (the interval record alone)
            z = fs(r, False)
            z["distance"].update(fired=True, est=z["theta_star"], err=0.0, lo=z["lo_local"], hi=z["hi_local"], k=3)
            z["flat"].update(fired=True, est=z["est_local"], err=z["err_local"], lo=z["lo_local"], hi=z["hi_local"])

        def both(f):
            return [(k, s, c) for k, s in [f] for c in S.CFGS]

        def revisit(r):
            for ph in ("reset", "random"):
                for z in bo(r, ph) + st(r, ph):
                    if z["seg"] == 2:
                        z["visit"] = "rev"

        def truth(r):                # w25's truth moved at one query in both of its records (errors with it)
            z = fs(r, True)
            b_ = next(y for y in bo(r, "reset") if y["t"] == z["t"])
            for y in (z, b_):
                y["theta_star"] += 0.01
                y["err_local"] = abs(y["est_local"] - y["theta_star"])
            for rl in ("original", "flat"):
                b_[rl]["err"] = abs(b_[rl]["est"] - b_["theta_star"])
            z["distance"]["err"] = abs(z["distance"]["est"] - z["theta_star"])

        def kk(r):
            z = fs(r, True)
            b_ = next(y for y in bo(r, "reset") if y["t"] == z["t"])
            z["k_grid"] = b_["k_grid"] = b_["original"]["k"] = 7

        def de(e):                   # the local estimate of a query where nothing fires moved by e
            return lambda r: fs(r, False).__setitem__("est_local", fs(r, False)["est_local"] + e)
        cases = [
            ([("H", 997, "w02")], put(["config", "horizon"], 3), ["H_s997_w02", "horizon 3"]),
            ([("P", 998, "w25")], put(["config", "priors"], ["distance", "all", "flat"]), ["P_s998_w25", "priors"]),
            ([("H_nr10", 999, "w02")], put(["config", "particles"], 512), ["particles"]),
            ([("P_nr10", 997, "w25")], put(["config", "v44", "v52", "wflat"], 0.02), ["wflat"]),
            ([("H_nr18w", 998, "w02")], put(["settings", "tuned"], S6.TUNED_W25), ["settings"]),
            ([("H_stairs80", 999, "w25")], put(["config", "v44", "borrow"], ["original", "flat", "strict:0.20"]), ["rules"]),
            ([("P_stairs80", 997, "w02")], put(["config", "cfg", "n_segments"], 12), ["cfg"]),
            ([("H", 998, "w25")], put(["config", "v42"], False), ["v42"]),
            ([("P", 999, "w02")], lambda r: r["streams"][0].pop("steps"), ["steps False"]),
            ([("P_nr18w", 999, "w25")], lambda r: bo(r, "random").pop(), ["phase random"]),
            ([("H", 999, "w02")], lambda r: bf(r, False)["flat"].__setitem__("fired", True), ["flat fires"]),
            ([("P", 997, "w25")], lambda r: bf(r, False)["original"].__setitem__("err", 9.0), ["original does not fire"]),
            ([("P", 998, "w25")], lambda r: bf(r, False)["original"].__setitem__("est", 2 * bf(r, False)["theta_star"]
                                                                                 - bf(r, False)["original"]["est"]),
             ["original does not fire and its estimate is not the local estimate"]),
            ([("H", 999, "w25")], lambda r: bf(r, True)["flat"].__setitem__("est", 2 * bf(r, True)["theta_star"]
                                                                            - bf(r, True)["flat"]["est"]),
             ["flat does not fire and its estimate is not the local estimate"]),
            ([("H_nr10", 998, "w25")], lambda r: bf(r, True)["original"].__setitem__("hmass", 0.98), ["history mass"]),
            ([("P_nr10", 999, "w02")], lambda r: bf(r, True)["original"].__setitem__("est", bf(r, True)["original"]["est"] + 0.01),
             ["errors of original are not"]),
            ([("H_nr18w", 997, "w25")], lambda r: st(r, "reset").pop(0), ["without an interval record"]),
            ([("P_nr18w", 998, "w02")], lambda r: st(r, "random")[1].__setitem__("theta_star", 9.0), ["truth"]),
            ([("H_stairs80", 997, "w02")], de(1e-8), ["local estimate"]),
            ([("P_stairs80", 998, "w25")], fire, ["firing"]),
            ([("H", 997, "w25")], lambda r: fs(r, True)["distance"].__setitem__("est", fs(r, True)["distance"]["est"] + 1e-8),
             ["estimate where it fires"]),
            ([("P", 998, "w02")], lambda r: fs(r, False)["distance"].__setitem__("lo", 1.0), ["where it does not fire"]),
            ([("H_nr10", 997, "w02")], lambda r: fs(r, True)["distance"].__setitem__("lo", 9.0), ["distance's interval with L > U"]),
            ([("P_nr10", 998, "w25")], lambda r: fs(r, True)["flat"].__setitem__("hi", 9.0), ["the flat source's"]),
            ([("H_nr18w", 999, "w02")], lambda r: st(r, "reset")[0].pop("lo_local"), ["without a field"]),
            ([("P_nr18w", 997, "w25")], lambda r: fs(r, False).__setitem__("lo_local", fs(r, False)["lo_local"] - 0.05),
             ["flat_endpoints"]),
            ([("H_stairs80", 998, "w25")], kk, ["retrieval"]),
            ([("P_stairs80", 999, "w25")], truth, ["truth"]),
            (both(("H_nr10", 998)), revisit, ["settings with revisits"]),
        ]
        bad = [f"{keys[0]} {w}" for keys, f, w in cases if not tamper(keys, f, *w)]
        ok("stops, naming the run: settings (horizon 3, the priors, particles, W, the tuned file, rules, the setting, v4.2, no "
           "interval records), a truncated phase, the borrow records (flat fires, a non-firing rule not local: its error, or its "
           "estimate reflected across theta*; history mass, an error), the interval records (one missing, truth, local estimate, firing, estimate where it fires, an interval where "
           "distance does not fire, L > U, the flat source, a field missing), the pair (flat's endpoints, retrieval, truth), "
           "revisits outside H and P", not bad, "; ".join(bad[:3]))
        ok("... within the tolerance it passes (the local estimate moved by 1e-10)", tamper([("H_stairs80", 997, "w02")], de(1e-10)))

        def same(r):
            o_ = json.loads((d / f"{names['H', 997, 'w02']}.json").read_text(encoding="utf-8"))
            o_["config"]["seeds"] = [998]
            for z in o_["streams"]:
                z["seed"] = 998
            r.clear()
            r.update(o_)
        ok("stops: a stream twice (both runs named)", tamper([("H", 998, "w02")], same, "H_s997_w02", "H_s998_w02", "same stream"))
        p_ = d / f"{names['P', 999, 'w25']}.json"
        keep = p_.read_text(encoding="utf-8")
        p_.write_text(keep[: len(keep) // 2], encoding="utf-8")
        ok("stops: a truncated file (not readable JSON), named", refused(lambda: S.main(args), "P_s999_w25", "not readable JSON"))
        p_.write_text(keep, encoding="utf-8")
        ok("... every file restored: the summary passes again", refused(lambda: S.main(args)) is False)
        rel = ["figs/recall/s09/v5.9", "FIGS/recall/S09/V5.9", "figs/recall/s09/V5.9/dev", "./figs/recall/s09/../s09/v5.9"]
        sf = D.ROOT / S.DIR                         # the study folder of this tree, there or not (its runs may be going on)
        snap = lambda: (sf.parent.is_dir(), sf.is_dir(), sorted(p.name for p in sf.parent.iterdir()) if sf.parent.is_dir() else [],
                        [(p.stat().st_mtime_ns if p.exists() else None) for p in (sf / "summary.json", sf / "tables.md",
                                                                                  sf / "dev" / "summary.json")])
        before = snap()
        ok(f"a development summary (--seeds) whose --out is the study folder ({'there' if sf.is_dir() else 'not there'}; case "
           "ignored): refused before anything is read or written", all(refused(lambda o=o: S.main(args + ["--out", o]),
                                                                              "may not write to the study folder") for o in rel)
           and snap() == before)
        keep_dir = S.DIR
        try:
            study = d / "study"                     # an existing study folder (S.DIR made absolute for the check)
            study.mkdir()
            S.DIR = str(study)
            (d / "lnk").symlink_to(study)
            outs = [str(study), str(study) + "/", str(d / "STUDY"), str(d / "Study" / "dev"), str(d / "x" / ".." / "study"),
                    str(d / "lnk"), str(d / "lnk" / "dev")]
            fl = Path("/System/Volumes/Data" + os.path.realpath(study))
            outs += [str(fl)] if fl.is_dir() else []
            ok(f"... an existing study folder: refused in {len(outs)} spellings (case, '..', a symbolic link, the volume's "
               "firmlink where there is one), nothing written",
               all(refused(lambda o=o: S.main(args + ["--out", o]), "may not write to the study folder") for o in outs)
               and not list(study.iterdir()))
            ok("... and by identity: a folder the same as the study folder by os.path.samefile (here its firmlink path) is "
               "inside it", not fl.is_dir() or S.in_study(fl / "dev"))
            beside = d / "study-dev"
            beside.mkdir()
            ok("... a folder beside it (study-dev) is not the study folder: the development summary is written there",
               refused(lambda: S.main(args + ["--out", str(beside)])) is False and (beside / "tables.md").is_file()
               and (beside / "summary.json").is_file())
            ok("... the study's own summary (no --seeds) may write to the study folder (the check is for development sets)",
               S.in_study(str(study)) and not S.in_study(str(beside)))
        finally:
            S.DIR = keep_dir
        (d / f"{names['H_stairs80', 997, 'w25']}.json").unlink()
        ok("stops: a run missing", refused(lambda: S.main(args), "1 of 48 runs missing", "H_stairs80_s997_w25"))


# ------------------------------------------------------------------------------------------------ readings at their limits
def blk(cov=0.90, below=0.05, above=0.05, width=0.6, score=0.7) -> dict:
    """A block with the same value in every study seed."""
    v = dict(cov=cov, below=below, above=above, width=width, score=score)
    return dict(v, diff=below - above, seeds={m: {s: x for s in S.SEEDS} for m, x in v.items()}, queries=100, fired=60,
                miss_below=5, miss_above=5, settings=list(S.SET1))


def comfortable() -> dict:
    """The fields readings() and aids() read, every condition comfortably met; flat wide (coverage 0.98, width 1.2, score
    1.3), (0.45, 0.02) narrow."""
    cells = lambda: {F_: blk(0.98, 0.015, 0.005, 1.2, 1.3), A_: blk(0.85, 0.12, 0.03, 0.4, 0.75), B_: blk()}
    return dict(agg={"all": {ng: cells() for ng in S.NGS}},
                sv={k: {v: {ng: cells() for ng in S.NGS} for v in S.VIS} for k in S.SET1},
                fired_agg={f: {"all": {S.PRIMARY: cells()}} for f in S.FIRED})


def t_readings():
    M0 = comfortable()
    r = S.readings(M0)
    ok("comfortable numbers: all three readings met, the claim; 5 + 26 + 3 conditions (setting x visit: first in the eight, "
       "rev in H and P; n = 1, 2, 3)", r["all"] and r["statement"] == S.CLAIM and r["passed"] == {"1": True, "2": True, "3": True}
       and len(r["conditions"]) == 34 and not r["failed"]
       and [c["scope"] for c in r["conditions"] if c["reading"] == "2"][::2]
       == [f"{k} {v}" for k in S.SET1 for v in (("first", "rev") if k in S.RECUR1 else ("first",))] + ["n = 1", "n = 2", "n = 3"])

    def run(edit):
        M = copy.deepcopy(M0)
        edit(M)
        return S.readings(M)

    def setb(b, **kv):               # a block's values, the seeds' with them unless given
        for k, v in kv.items():
            if k == "seeds":
                for m, sv in v.items():
                    b["seeds"][m] = dict(zip(S.SEEDS, sv))
            else:
                b[k] = v
                b["seeds"][k] = {s: v for s in S.SEEDS}
        b["diff"] = b["below"] - b["above"]
    A = lambda M: M["agg"]["all"][S.PRIMARY][B_]
    eps = (0.0, 1e-10, 1e-6)                        # at the limit, within TOL, beyond it

    def met(edit, reading):
        return run(edit)["passed"][reading]
    for name, kv in (("coverage 0.87", lambda e: dict(cov=0.87 - e)), ("coverage 0.93", lambda e: dict(cov=0.93 + e)),
                     ("below-tail 0.02", lambda e: dict(below=0.02 - e, above=0.03)),
                     ("below-tail 0.08", lambda e: dict(below=0.08 + e, above=0.06)),
                     ("above-tail 0.02", lambda e: dict(above=0.02 - e, below=0.03)),
                     ("above-tail 0.08", lambda e: dict(above=0.08 + e, below=0.06)),
                     ("below - above 0.03", lambda e: dict(below=0.065 + e, above=0.035)),
                     ("above - below 0.03", lambda e: dict(below=0.035, above=0.065 + e))):
        res = [met(lambda M, e=e: setb(A(M), **kv(e)), "1") for e in eps]
        ok(f"reading 1, aggregate {name}: at the limit met, within 1e-10 met, 1e-6 beyond not", res == [True, True, False])
    ok("reading 1: nan coverage fails", not met(lambda M: setb(A(M), cov=math.nan), "1"))
    seedcases = [((0.95, 0.90, 0.90), {}, True, "one seed off in coverage: 2 seeds"),
                 ((0.95, 0.90, 0.90), dict(below=(0.05, 0.10, 0.05), above=(0.05, 0.08, 0.05)), False,
                  "one seed off in coverage, another in the below-tail only: 1 seed"),
                 ((0.95, 0.96, 0.90), {}, False, "two seeds off: 1 seed"),
                 ((0.95, 0.87 - 1e-10, 0.90), {}, True, "a seed at 0.87 - 1e-10 counts"),
                 ((0.95, 0.87 - 1e-6, 0.90), {}, False, "a seed at 0.87 - 1e-6 does not"),
                 ((0.90, 0.90, 0.90), dict(below=(0.07, 0.07, 0.05), above=(0.03, 0.035, 0.05)), False,
                  "two seeds with abs(below - above) 0.04 and 0.035: 1 seed")]
    for cv, more, want, what in seedcases:
        x = run(lambda M, cv=cv, more=more: setb(A(M), seeds=dict(cov=cv, **more)))
        ok(f"reading 1, seeds (all four jointly in at least two): {what} -> {'met' if want else 'not met'}",
           x["passed"]["1"] == want and x["conditions"][4]["value"] == sum(z["met"] for z in x["seeds1"].values()))
    ok("reading 1: met in every seed but not in the aggregate -> not met",
       not met(lambda M: (A(M).__setitem__("cov", 0.95)), "1"))
    for k in S.SET1:
        for v in ("first", "rev") if k in S.RECUR1 else ("first",):
            b = lambda M, k=k, v=v: M["sv"][k][v][S.PRIMARY][B_]
            res = [[met(lambda M, e=e, f=f: f(b(M), e), "2") for e in eps] for f in (
                lambda x, e: setb(x, cov=0.84 - e), lambda x, e: setb(x, cov=0.96 + e),
                lambda x, e: setb(x, below=0.08 + e, above=0.02), lambda x, e: setb(x, below=0.02, above=0.08 + e))]
            ok(f"reading 2, {k} {v}: coverage 0.84 / 0.96 and abs(below - above) 0.06 (either sign) at, within, beyond the limit",
               res == [[True, True, False]] * 4)
    ok("reading 2: not read in the visits without a role (rev of the non-recurring settings, all, the secondary n)",
       met(lambda M: [setb(M["sv"][k]["rev"][S.PRIMARY][B_], cov=math.nan) for k in S.SET1 if k not in S.RECUR1]
           + [setb(M["sv"][k]["all"][S.PRIMARY][B_], cov=0.5) for k in S.SET1]
           + [setb(M["sv"][k][v][S.SECONDARY][B_], cov=0.5) for k in S.SET1 for v in S.VIS], "2"))
    for n in ("1", "2", "3"):
        b = lambda M, n=n: M["agg"]["all"][n][B_]
        res = [[met(lambda M, e=e, f=f: f(b(M), e), "2") for e in eps] for f in (
            lambda x, e: setb(x, cov=0.84 - e), lambda x, e: setb(x, cov=0.96 + e), lambda x, e: setb(x, below=0.09 + e, above=0.03))]
        ok(f"reading 2, marginal n = {n}: coverage 0.84 / 0.96 and abs(below - above) 0.06 at, within, beyond", res == [[True, True, False]] * 3)
    ok("reading 2: n = 4..6 and the group 1-3 of the aggregate are not its marginal n",
       met(lambda M: [setb(M["agg"]["all"][n][B_], cov=0.5) for n in ("4", "5", "6", S.SECONDARY)], "2"))
    ok("reading 2: nan coverage fails", not met(lambda M: setb(M["sv"]["P"]["rev"][S.PRIMARY][B_], cov=math.nan), "2"))
    res = [met(lambda M, e=e: setb(A(M), width=1.2 + e), "3") for e in eps]
    ok("reading 3: mean width = flat's (1.2) met, + 1e-10 met, + 1e-6 not", res == [True, True, False])
    res = [met(lambda M, e=e: setb(A(M), score=0.95 * 1.3 + e), "3") for e in eps]
    ok("reading 3: mean score = 0.95 x flat's met, + 1e-10 met, + 1e-6 not", res == [True, True, False])
    for sc, want in (((0.7, 0.7, 1.4), True), ((0.7, 1.4, 1.4), False), ((0.7, 1.3, 1.3 - 1e-10), False),
                     ((0.7, 1.3 - 2e-9, 1.4), True)):
        x = run(lambda M, sc=sc: setb(A(M), seeds=dict(score=sc)))
        ok(f"reading 3, seeds: score {sc} against flat's 1.3 -> below in {x['conditions'][-1]['value']:.0f} -> "
           f"{'met' if want else 'not met'} (equal within 1e-9 is not below)", x["passed"]["3"] == want)
    ok("reading 3: nan score fails", not met(lambda M: setb(A(M), score=math.nan), "3"))
    ok("(0.45, 0.02) has no role (anything there), and flat only as reading 3's reference",
       run(lambda M: [setb(z[A_], cov=0.1, below=0.9, above=0.0, width=9.0, score=9.0) for z in
                      [M["agg"]["all"][n] for n in S.NGS] + [M["sv"][k][v][n] for k in S.SET1 for v in S.VIS for n in S.NGS]]
           + [setb(z[F_], cov=0.1, below=0.9, above=0.0) for z in [M["agg"]["all"][n] for n in S.NGS]
              + [M["sv"][k][v][n] for k in S.SET1 for v in S.VIS for n in S.NGS]])["all"])
    x = run(lambda M: setb(M["agg"]["all"][S.PRIMARY][A_], score=0.56))
    ok("the score against (0.45, 0.02): ratio and per seed, reported", abs(x["against_w02"]["ratio"] - 0.7 / 0.56) < 1e-12
       and all(abs(v - 0.7 / 0.56) < 1e-12 for v in x["against_w02"]["seeds"].values()))
    x = run(lambda M: setb(M["sv"]["H"]["rev"][S.PRIMARY][B_], cov=0.97))
    ok("one reading not met: the statement names it, the failed condition named", not x["all"]
       and x["statement"] == f"{S.NOCLAIM}: reading 2 not met" and x["failed"] == ["2 H rev: coverage"])
    x = run(lambda M: (setb(A(M), cov=0.95), setb(A(M), width=1.3)))
    ok("two readings not met: 'readings 1, 3 not met'", x["statement"] == f"{S.NOCLAIM}: readings 1, 3 not met")
    # the interpretation aids (descriptive)
    ag = lambda M: S.aids(M)["flags"]
    fl = list(ag(M0))
    ok("aids, comfortable numbers: no pattern flag", not any(ag(M0).values()))
    ok("aids: too wide = coverage above 0.93 with balanced tails", ag(run_m(M0, lambda M: setb(A(M), cov=0.95, below=0.03,
                                                                                              above=0.02)))[fl[0]]
       and not ag(run_m(M0, lambda M: setb(A(M), cov=0.95, below=0.045, above=0.005)))[fl[0]])
    ok("aids: below-tail excess in the aggregate and two seeds (not with one)",
       ag(run_m(M0, lambda M: setb(A(M), below=0.07, above=0.02, seeds=dict(below=(0.07, 0.07, 0.04), above=(0.02,) * 3))))[fl[1]]
       and not ag(run_m(M0, lambda M: setb(A(M), below=0.07, above=0.02, seeds=dict(below=(0.07, 0.04, 0.04),
                                                                                    above=(0.02,) * 3))))[fl[1]]
       and ag(run_m(M0, lambda M: setb(A(M), below=0.01, above=0.07)))[fl[2]])
    D_ = S.DIRS
    lim = [(dict(cov=0.87 - e), D_[0]) for e in eps] + [(dict(cov=0.93 + e), D_[1]) for e in eps]
    lim += [(dict(below=0.08 + e, above=0.06), D_[2]) for e in eps] + [(dict(below=0.02 - e, above=0.03), D_[3]) for e in eps]
    lim += [(dict(above=0.08 + e, below=0.06), D_[4]) for e in eps] + [(dict(above=0.02 - e, below=0.03), D_[5]) for e in eps]
    lim += [(dict(below=0.065 + e, above=0.035), D_[6]) for e in eps] + [(dict(below=0.035, above=0.065 + e), D_[7]) for e in eps]
    got = [S.directions(dict(blk(), **kv, diff=0.0)) for kv, _ in lim]
    ok("aids, the direction of a reading 1 failure: each of the eight (under- / over-coverage, below / above-tail excess / "
       "deficit, imbalance either way) at the limit none, within 1e-10 none, 1e-6 beyond that one alone; a nan coverage fails "
       "without a direction ('coverage nan')",
       got == [w for _, d in lim[::3] for w in ([], [], [d])] and S.directions(blk(cov=math.nan)) == ["coverage nan"]
       and S.directions(blk(0.95, 0.10, 0.01)) == [D_[1], D_[2], D_[5], D_[6]], str(got))
    FA = lambda M, c, f="fired": M["fired_agg"][f]["all"][S.PRIMARY][c]
    AF = lambda M: M["agg"]["all"][S.PRIMARY][F_]
    sh, wf = fl[3], fl[4]
    m = [run_m(M0, lambda M: setb(A(M), cov=0.95)),                                              # flat over-covers too (0.98)
         run_m(M0, lambda M: setb(A(M), cov=0.85)),                                              # under against flat's over
         run_m(M0, lambda M: setb(A(M), below=0.09, above=0.05)),                                # below excess, flat's deficit
         run_m(M0, lambda M: setb(A(M), below=0.04, above=0.01))]                                # above deficit like flat's
    ok("aids, shared by flat = the same direction: over-coverage with flat over-covering yes; under-coverage against flat's "
       "over-coverage no (the same measure, the other direction); a below-tail excess against flat's deficit no; an above-tail "
       "deficit like flat's yes", [ag(z)[sh] for z in m] == [[D_[1]], [], [], [D_[5]]]
       and S.aids(m[1])["directions"][F_] == [D_[1], D_[3], D_[5]])
    m = [run_m(M0, lambda M: (setb(A(M), cov=0.85), setb(FA(M, B_), cov=0.85))),                  # flat on the fired: 0.98
         run_m(M0, lambda M: (setb(A(M), cov=0.85), setb(FA(M, B_), cov=0.85), setb(FA(M, F_), cov=0.86))),
         run_m(M0, lambda M: (setb(A(M), cov=0.85), setb(FA(M, B_), cov=0.85), setb(FA(M, F_), cov=0.86),
                              setb(FA(M, B_, "not fired"), cov=0.90), setb(FA(M, F_, "not fired"), cov=0.90))),
         run_m(M0, lambda M: (setb(A(M), cov=0.85), setb(FA(M, F_), cov=0.86))),                 # the fired ones meet it
         run_m(M0, lambda M: (setb(A(M), cov=0.85), setb(FA(M, B_), cov=0.95), setb(FA(M, F_), cov=0.95)))]
    ok("aids, where it fires = paired on the fired queries: under-coverage there with flat on the same queries covering yes; "
       "with flat under-covering the same queries no (also when the not-fired queries meet it: populations are not compared); "
       "the fired queries meeting it no; over-coverage on them (another direction) no", [ag(z)[wf] for z in m] == [[D_[0]], [], [], [], []])
    sd = dict(below=(0.10, 0.08, 0.06), above=(0.01, 0.02, 0.03))
    mp = run_m(M0, lambda M: (setb(FA(M, B_), below=0.08, above=0.02, seeds=sd), setb(FA(M, F_), below=0.02, above=0.01)))
    fp = S.aids(mp)["fired_paired"]
    h = TQ2 * 0.03 / math.sqrt(3)
    ok("aids, paired fired-only differences (0.45, 0.25) minus flat, per seed then over the seeds: below - above (0.08, 0.05, "
       "0.02): mean 0.05, t interval +- 4.303 x 0.03 / sqrt 3, sign-flip p 0.25, with both cells' values; below, above",
       all(abs(a - b) < 1e-9 for a, b in ((fp["diff"]["mean"], 0.05), (fp["diff"]["lo"], 0.05 - h), (fp["diff"]["hi"], 0.05 + h),
                                           (fp["diff"]["p"], 0.25), (fp["diff"]["rule"], 0.06), (fp["diff"]["flat"], 0.01),
                                           (fp["below"]["mean"], 0.06), (fp["above"]["mean"], 0.01), (fp["above"]["flat"], 0.01)))
       and [round(v, 12) for v in fp["diff"]["v"].values()] == [0.08, 0.05, 0.02])
    ok("the limits, cells and runs of the specification", S.LIMITS == dict(cov=(0.87, 0.93), tail=(0.02, 0.08), diff=0.03, seeds=2,
                                                                         het_cov=(0.84, 0.96), het_diff=0.06, score=0.95)
       and S.TOL == 1e-9 and S.PEN == 20.0 and S.SEEDS == (1100, 1101, 1102) and S.DIR == "figs/recall/s09/v5.9"
       and len(S.runs()) == 48 and S.CELLS == {F_: ("w02", "local"), A_: ("w02", "distance"), B_: ("w25", "distance")}
       and S.CFGS == {"w02": dict(tuned="figs/recall/s02/v4o/tuned_v4o.json", wflat=0.02),
                      "w25": dict(tuned="figs/recall/s06/tuned_v56_wflat0.25.json", wflat=0.25)}
       and S.NG[S.PRIMARY] == (1, 2, 3) and S.NG[S.SECONDARY] == (4, 5, 6) and S.RECUR1 == ("H", "P") and len(S.SET1) == 8)
    ok("precheck: the tuned pair and the rules of this tree pass", refused(S.precheck) is False)
    keep = S6.check_tuned
    try:
        def bad_tuned():
            raise SystemExit("summarize_v56: the tuned file differs")
        S6.check_tuned = bad_tuned
        ok("... refuses a W = 0.25 tuned file that check_tuned refuses", refused(S.precheck, "tuned file differs"))
    finally:
        S6.check_tuned = keep


def run_m(M0: dict, edit) -> dict:
    M = copy.deepcopy(M0)
    edit(M)
    return M


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, p: str, s: int, c: str, out: str) -> str:
    """The command line of one run, written out from the specification (v5.2's 1-D jobs, horizon 6, the configuration)."""
    cfg = "--borrow flat original" if c == "w02" else f"{TUNED25} --borrow flat original"
    return (f"-m calib.recall.quick_theta_screen --seeds {s} {S6.OPTS1[p]} --kappa cov-len:4 --s2 floor --borrow_horizon 6 "
            f"--borrow_full --particles 1024 --horizon 6 --steps --priors distance all flat --by_n --v44 {cfg} --json {out}/{n}.json.part")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s09_v59_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    jobs52 = {}
    for line in (D.ROOT / "figs/recall/logs/s02_v52.jobs").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#") and "covlen4" in line:
            nm, o = line.split("|")
            jobs52[nm.split("__")[0]] = o.replace(" --borrow v52", "")
    common = re.search(r'COMMON="([^"$]*)', (D.ROOT / "figs/recall/logs/s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    ok("1-D options = the eight v5.2 jobs (s02_v52.jobs without --borrow v52) and s02_v44_run.sh's common options with "
       "--horizon 6", set(jobs52) == set(S.SET1) and all(sorted((S6.OPTS1[k] + " --kappa cov-len:4 --s2 floor --borrow_horizon 6 "
                                                                  "--borrow_full").split()) == sorted(jobs52[k].split()) for k in S.SET1)
       and common == "--particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44".split())
    s08 = D.ROOT / "figs/recall/logs/s08_v58_run.sh"
    if s08.is_file():
        t8 = s08.read_text(encoding="utf-8")
        oc = lambda t: re.search(r'\nOC="([^"]*)"', t).group(1)
        body = lambda t: re.search(r"\noned\(\) \{.*?\n\}\n", t, re.S).group(0)
        ok("... the same as s08_v58_run.sh's (oned() verbatim; its options with --horizon 3 -> 6)",
           oc(t8).replace("--horizon 3", "--horizon 6") == oc(text) and body(t8) == body(text))
    ok("defaults: 5 workers, the study's seeds 1100-1102, all eight settings, the study folder, the W = 0.25 tuned file",
       "WORKERS=${BRPC_V59_WORKERS:-5}" in text and "SEEDS=${BRPC_V59_SEEDS:-1100 1101 1102}" in text
       and "PARTS=${BRPC_V59_PARTS:-$ONED_PARTS}" in text and f"STUDY={S.DIR}" in text and f"TUNED25={S6.TUNED_W25}" in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        g = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                       "-c", "commit.gpgsign=false", *a], capture_output=True, text=True)
        g("init", "-q")
        g("commit", "-q", "--allow-empty", "-m", "sandbox")
        head = g("rev-parse", "HEAD").stdout.strip()
        out, log = root / S.DIR, root / "figs/recall/logs/s09_v59_run.log"
        names = S.runs()
        rc = go(fail="P_s1101_w25.json", BRPC_V59_PARTS="P H_nr10", BRPC_V59_WORKERS="2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (p, _, _), n in names.items() if p in ("P", "H_nr10")}
        ok("BRPC_V59_PARTS: the runs of those parts (12); a failed run is logged MISSING and gives exit code 1", rc == 1
           and want - got == {"P_s1101_w25"} and got < want and len(want) == 12
           and "DONE P_s1101_w25 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "H_nr10_s1100_w02.json").stat().st_mtime_ns
        rc = go(BRPC_V59_WORKERS="3").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all parts: the 48 runs of the specification, finished ones skipped, exit code 0, no .part left; the START line with "
           "the commit", rc == 0 and set(got) == set(names.values()) and len(got) == 48
           and (out / "H_nr10_s1100_w02.json").stat().st_mtime_ns == keep and L.count("DONE P_s1101_w25") == 2
           and "runs 48 " in L and "workers 3" in L and not list(out.glob("*.part")) and "DEVELOPMENT" not in L
           and "ALLDONE" in L and len(head) == 40 and L.count(f"commit {head} dirty 0 runs") == 2, head)
        bad = [n for (p, s, c), n in names.items() if got[n].strip() != expected(n, p, s, c, S.DIR)]
        ok("... each with its setting, seed, configuration (w02: the method's tuned file; w25: the W = 0.25 one), the rules "
           "flat original, horizon 6 and the v5.2 options", not bad, " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V59_SEEDS="999", BRPC_V59_OUT=str(dev), BRPC_V59_PARTS="H_nr10 H", BRPC_V59_WORKERS="1").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,))
        want = {n for (p, _, _), n in dn.items() if p in ("H_nr10", "H")}
        dl = (dev / "s09_v59_run.log").read_text()
        ok("development set: BRPC_V59_SEEDS and _OUT; its log in the folder, marked DEVELOPMENT; the longest settings first",
           rc == 0 and set(got) == want and all(got[n].strip() == expected(n, p, s, c, str(dev)) for (p, s, c), n in dn.items()
                                               if n in want)
           and f"DEVELOPMENT seeds 999 out {dev}" in dl and log.read_text().count("START") == 2
           and re.findall(r"^DONE (\S+) rc=0", dl, re.M) == ["H_s999_w02", "H_s999_w25", "H_nr10_s999_w02", "H_nr10_s999_w25"])
        dv = dict(BRPC_V59_SEEDS="999", BRPC_V59_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V59_PARTS="H"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and dl == (dev / "s09_v59_run.log").read_text() and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V59_PARTS="H A3"), "A3"), (dict(dv, BRPC_V59_SEEDS="99x"), "99x")):
            ok(f"an unknown part, or (with both development overrides) a seed that is not a number ({w}): nothing started",
               nothing(env, w, "Nothing started"))
        for k in dv:
            ok(f"development overrides incomplete ({k} only): refused, nothing started",
               nothing({k: dv[k]}, "BRPC_V59_SEEDS and BRPC_V59_OUT together"))
        for sd in ("1100", "999 1101", "01102"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V59_SEEDS=sd), "may not use the study seeds"))
        r = go(**dict(dv, BRPC_V59_SEEDS="1099 1103", BRPC_V59_OUT=str(root / "dev3"), BRPC_V59_PARTS="H"))
        ok("... 1099 and 1103 are not study seeds: that development run goes ahead",
           r.returncode == 0 and len(list((root / "dev3").glob("*.json"))) == 4)
        (root / "lnk").symlink_to(root / "figs/recall/s09")
        fl = "/System/Volumes/Data" + os.path.realpath(root / S.DIR)
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s09/../s09//v5.9", str(root / S.DIR), S.DIR + "/dev", "lnk/v5.9",
                  "figs/recall/s09/V5.9", "FIGS/recall/s09/v5.9", "figs/Recall/S09/v5.9/Dev", "LNK/V5.9",
                  *((fl,) if os.path.isdir(fl) else ())):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V59_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V59_OUT="figs/recall/s09/v5.9-dev", BRPC_V59_PARTS="H"))
        ok("... a folder beside it (figs/recall/s09/v5.9-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and len(list((root / "figs/recall/s09/v5.9-dev").glob("*.json"))) == 2)
        with tempfile.TemporaryDirectory() as td2:     # a fresh copy: the study folder (and figs/recall/s09) not there yet
            r2 = Path(td2)
            go2 = T3.sandbox(r2, LAUNCHER)
            for o in ("figs/recall/s09/V5.9", "FIGS/RECALL/S09/V5.9/dev", "figs/recall/S09/v5.9"):
                r = go2(**dict(dv, BRPC_V59_OUT=o, BRPC_V59_PARTS="H"))
                ok(f"no study folder yet: a development run into {o} (the same folder on a volume that ignores case) refused, "
                   "nothing started", r.returncode == 1 and "may not write to the study folder" in r.stderr
                   and not (r2 / "figs/recall/s09").exists() and not (root / "dev2").exists())
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (summarize_v59.precheck): its stderr shown, nothing started",
           nothing({}, "precheck said no", "the precheck failed", "Nothing started"))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_hand, t_readings, t_summary, t_launcher, t_real, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
