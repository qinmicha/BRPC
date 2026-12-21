"""Checks of v5.11, the v5.8 veto under sharp 1-D likelihoods (specification docs/notes/v511_spec.md): the veto's derivation (by
hand, against v5.8's own reader and composition summarize_v58.queries_1d / read_1d on real records, and on v5.8's study records
when they are here), the summary calib/recall/summarize_v511.py by loops on made-up records, every reading at its limits, the
claims, and the launcher figs/recall/logs/s11_v511_run.sh.  Run from the repository root:

    python -m calib.recall.test_v511                  # or the named ones: ... t_veto t_readings
    BRPC_V511_SMOKE=<folder of seed 999 runs> python -m calib.recall.test_v511 t_smoke

One line per check; exits 1 on the first failure.  Real runs use seed 999 with 64 particles (not the study's); the summary checks
use records made up here (seeds 997-999); no screen of the study's seeds 1120-1122 is run.  t_v58 (when figs/recall/s08/v5.8 is
here) only reads v5.8's 1-D records.  t_smoke (only with BRPC_V511_SMOKE) reads the launcher's development runs of seed 999 (full
size) and checks the veto, every interval and measure of them by loops and against v5.8's code."""
from __future__ import annotations

import copy
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import dim_screen as D
from . import quick_theta_screen as QS
from . import summarize_v56 as S6
from . import summarize_v58 as S8
from . import summarize_v59 as S9
from . import summarize_v510 as S10
from . import summarize_v511 as S
from . import test_v53 as T3
from . import test_v59 as T9
from . import test_v510 as T10
from .summarize_v52 import f4
from .test_dim_borrow import ok
from .test_v53 import refused

LAUNCHER = D.ROOT / "figs/recall/logs/s11_v511_run.sh"
L510 = D.ROOT / "figs/recall/logs/s10_v510_run.sh"
F_, X_, V_, W2 = S.FLAT, S.FIXED, S.VETO, S.W02
DEV = (997, 998, 999)
THIRD = 1.0 / 3.0
ARMOPTS = {"l0k0": "--lam 0 --kappa cov-len:0 --s2 floor", "l1k0": "--lam 1 --kappa cov-len:0 --s2 floor"}   # the specification's
TUNED25 = "figs/recall/s06/tuned_v56_wflat0.25.json"
SMALL = ("--seeds 999 --design H --borrow_horizon 6 --borrow_full --n_segments 8 --particles 64 --horizon 6 --steps --priors "
         f"distance all flat --by_n --v44 --tuned {TUNED25} --borrow flat original wflat:0.02 mix:log:0")
LAMS = (THIRD, THIRD + 1e-12, THIRD - 1e-12, 0.0, 1.0, 0.2, 0.5)       # made-up lam values at and around the cut
close = T10.close


# ------------------------------------------------------------------------------------------------ by loops
def hand_choice(js: dict) -> dict:
    """{(phase, t): the veto borrows} of every borrow record, by hand: n <= 6: original fires and lam of mix:log:0 > 1/3; n > 6:
    the choice at n = 6 of the same segment."""
    out = {}
    for st in js["streams"]:
        at = {}
        for r in st["borrow"]:
            if r["n"] <= 6:
                c = bool(r["original"]["fired"]) and r["mix:log:0"]["lam"] > THIRD
                if r["n"] == 6:
                    at[r["seg"]] = c
            else:
                c = at[r["seg"]]
            out[st["phase"], r["t"]] = c
    return out


def queries(js: dict) -> list:
    """The queries of a run from its raw interval records, by loops: n, visit, fired (original), full window, truth, N_t, the
    veto's choice (hand_choice at the borrow record of the same phase and t), its state and {cell: (L, U)}."""
    ch, out = hand_choice(js), []
    for st in js["streams"]:
        for q in st["steps"]:
            f = q["distance"]["fired"]
            bor = ch[st["phase"], q["t"]]
            loc = (q["lo_local"], q["hi_local"])
            dist = (q["distance"]["lo"], q["distance"]["hi"]) if f else loc
            out.append(dict(n=q["n"], visit=q["visit"], fired=f, full=q["width_t"] == 1.0, x=q["theta_star"], N=q["N_t"],
                            borrow=bor, state="borrows" if bor else "blocked" if f else "not fired",
                            iv={F_: loc, X_: dist, V_: dist if bor else loc}))
    return out


def maeq(js: dict) -> list:
    """The history-eligible borrow records of a run, by loops: n, visit, error per MAE cell (the veto by hand_choice), H, borrow,
    lam."""
    ch, out = hand_choice(js), []
    for st in js["streams"]:
        for r in st["borrow"]:
            if r["no_hist"]:
                continue
            b = ch[st["phase"], r["t"]]
            e = {F_: r["flat"]["err"], X_: r["original"]["err"], W2: r["wflat:0.02"]["err"]}
            e[V_] = e[X_] if b else e[F_]
            out.append(dict(n=r["n"], visit=r["visit"], err=e, H=bool(r["original"]["fired"]), borrow=b, lam=r["mix:log:0"]["lam"]))
    return out


def comp(q: dict, cell: str, what: str) -> float:
    """The score of a query's cell or a part of it (width, below / above-miss penalty), by hand."""
    L, U = q["iv"][cell]
    x = q["x"]
    return {"score": T9.mq(q, cell, "score"), "width": U - L, "below": 20.0 * max(L - x, 0.0), "above": 20.0 * max(x - U, 0.0)}[what]


def same_measures(M: dict, Q: dict, seeds) -> list:
    """Every block of the measures M (one arm) against the loops over Q (one arm): values, seed values, counts, settings, and
    the H and P revisit aggregate."""
    bad = []
    for ng in S.NGS:
        for c in S.CELLS:
            for k in S.SET1:
                for v in S9.visits(k):
                    got = M["sv"][k][v][ng][c]
                    for m in S9.PMEAS:
                        close(bad, f"{k} {v} {ng} {c} {m}", got[m], T9.setv(Q, k, c, m, ng, v))
                        sv = T9.seedv(Q, k, c, m, ng, v)
                        for s in seeds:
                            close(bad, f"{k} {v} {ng} {c} {m} seed {s}", got["seeds"][m][s], sv[s])
                    cn = T9.counts(Q, k, c, ng, v)
                    if any(got[w] != cn[w] for w in S9.COUNTS):
                        bad.append(f"{k} {v} {ng} {c} counts")
            for v in S9.VIS:
                got = M["agg"][v][ng][c]
                for m in S9.PMEAS:
                    x, xs = T9.aggv(Q, c, m, ng, v)
                    close(bad, f"aggregate {v} {ng} {c} {m}", got[m], x)
                    for s in seeds:
                        close(bad, f"aggregate {v} {ng} {c} {m} seed {s}", got["seeds"][m][s], xs[s])
                if got["settings"] != [k for k in S.SET1 if T9.counts(Q, k, c, ng, v)["queries"]]:
                    bad.append(f"aggregate {v} {ng} {c} settings")
            QH = {key: z for key, z in Q.items() if key[0] in S.RECUR1}
            for m in S9.PMEAS:
                x, xs = T9.aggv(QH, c, m, ng, "rev")
                close(bad, f"H and P rev {ng} {c} {m}", M["rev_hp"][ng][c][m], x)
    return bad


def by_loop_decomp(Q: dict, scope: str, a: str, b: str, seeds) -> dict:
    """The decomposition of a - b in a scope by loops: total, settings (value, contribution), N, visit, state; each per part."""
    sc = S.SCOPES[scope]
    pick = lambda q: q["n"] in sc["ns"] and sc["vis"] in ("all", q["visit"])
    out = {}
    for w in S.COMP:
        sval = {}
        parts = {}
        for k in sc["settings"]:
            per = {}
            pp = {}
            for s in seeds:
                qs = [q for q in Q[k, s] if pick(q)]
                if not qs:
                    continue
                d = [comp(q, a, w) - comp(q, b, w) for q in qs]
                per[s] = sum(d) / len(qs)
                for g, f in (("N", lambda q: str(q["N"])), ("visit", lambda q: q["visit"]), ("state", lambda q: q["state"])):
                    for q, z in zip(qs, d):
                        pp.setdefault((g, f(q)), {}).setdefault(s, 0.0)
                        pp[g, f(q)][s] += z / len(qs)
                    for key in [key for key in pp if key[0] == g]:
                        pp[key].setdefault(s, 0.0)
            if per:
                sval[k] = T9.mean(list(per.values()))
                for key, v in pp.items():
                    parts.setdefault(key, {})[k] = T9.mean([v.get(s, 0.0) for s in per])
        out[w] = dict(total=T9.mean(list(sval.values())), settings={k: (v, v / len(sval)) for k, v in sval.items()},
                      parts={key: sum(v.values()) / len(sval) for key, v in parts.items()})
    return out


# ------------------------------------------------------------------------------------------------ v5.8's own code
def v58_run(js: dict) -> SimpleNamespace:
    """v5.8's own reader and composition (summarize_v58.queries_1d, read_1d) on a v5.11 record: the eligible queries with the
    veto's choice (borrow) and error.  v5.8's reader also reads sgate:8 and pmix:1, which a v5.11 run has not: filled here from
    flat and mix:log:0 (the veto reads neither)."""
    j = copy.deepcopy(js)
    for st in j["streams"]:
        for z in st["borrow"]:
            z.setdefault("sgate:8", dict(z["flat"]))
            z.setdefault("pmix:1", dict(z["mix:log:0"]))
    return S8.read_1d(S8.queries_1d(j))


def mine(js: dict) -> tuple:
    """(composed run on every record, MAE run, b, e) of a record by summarize_v511's readers (no description checks)."""
    b, e = S9.borrow_1d(js), S.extra_1d(js)
    q = S.compose_veto(b, e)
    return q, S.mae_run(q, b.elig), b, e


def against_v58(js: dict) -> list:
    """Where summarize_v511's veto (choice, error, H, h) differs from v5.8's own code on a record."""
    q8 = v58_run(js)
    _, m, _, _ = mine(js)
    bad = []
    for name, u, v in (("borrow", m.borrow, q8.borrow), ("H", m.H, q8.H), ("error", m.err[V_], q8.err[V_]),
                       ("h", m.h, q8.h), ("flat error", m.err[F_], q8.err["flat"]), ("fixed error", m.err[X_], q8.err[X_]),
                       ("W 0.02 error", m.err[W2], q8.err[W2]), ("n", m.n, q8.n), ("rev", m.rev, q8.rev)):
        if not np.array_equal(u, v, equal_nan=True):
            bad.append(name)
    if m.seg != q8.seg:
        bad.append("segments")
    return bad


# ------------------------------------------------------------------------------------------------ the veto
def t_veto():
    """The veto's rule by hand (summarize_v58.veto_choice / compose through summarize_v511.compose_veto) on a made-up stream."""
    # one phase: segment 0 without history (n = 1, 2), segment 1 (n = 1..8, original fires except at n = 2), segment 2 (n = 1..3)
    rows = [(0, 1, False, 0.0), (0, 2, False, 0.0)]
    lam1 = [0.9, 0.9, THIRD, THIRD + 1e-12, 0.2, 0.34, 0.0, 1.0]       # n = 1..8 of segment 1; n = 2 does not fire
    rows += [(1, n, n != 2, lam1[n - 1] if n != 2 else 0.0) for n in range(1, 9)]
    rows += [(2, n, True, v) for n, v in zip((1, 2, 3), (THIRD - 1e-12, 0.5, 1.0))]
    n = np.array([r[1] for r in rows], float)
    fired = np.array([r[2] for r in rows], bool)
    lam = np.array([r[3] for r in rows], float)
    ef, eo = np.linspace(0.1, 0.2, len(rows)), np.linspace(0.3, 0.4, len(rows))
    b = SimpleNamespace(phase=["reset"] * len(rows), seg=np.array([r[0] for r in rows], float), n=n,
                        rev=np.zeros(len(rows), bool), err={"flat": ef, "original": eo}, fired={"flat": np.zeros(len(rows), bool),
                                                                                                "original": fired})
    e = SimpleNamespace(err={"wflat:0.02": eo + 1.0}, fired={"wflat:0.02": fired}, lam=lam)
    q = S.compose_veto(b, e)
    want = [False, False,                                          # segment 0: no history
            True, False, False, True, False, True, True, True,      # n = 1 (0.9), 2 (no H), 3 (1/3), 4 (1/3 + 1e-12), 5 (0.2),
                                                                    # 6 (0.34), 7 and 8 (lam 0 and 1: n = 6's choice)
            False, True, True]                                      # segment 2: 1/3 - 1e-12, 0.5, 1
    ok("by hand: borrows iff original fires and lam > 1/3 (lam = 1/3 exactly not; 1/3 + 1e-12 yes: no tolerance, as v5.8); n > 6 "
       "takes the segment's n = 6 choice (n = 7 lam 0 and n = 8 lam 1 both borrow as n = 6 did); no H, no borrowing",
       q.borrow.tolist() == want, str(q.borrow.astype(int).tolist()))
    ok("... the veto's error is original's where it borrows, flat's elsewhere; H = original's firing; lam > 1/3 <=> h = (5 lam - 1) "
       "/ (4 lam) > 1/2 on a grid (summarize_v58.h_of)",
       np.array_equal(q.err[V_], np.where(want, eo, ef)) and np.array_equal(q.H, fired)
       and all((S8.h_of(np.array([v]))[0] > 0.5) == (v > THIRD) for v in np.linspace(0.0, 1.0, 10001)))
    ok("summarize_v511 uses v5.8's code and constants: the cut 2 W / (1 + 2 W) = 1/3 at W = 0.25, mix:log:0, the cells",
       S.LAM_CUT == S8.LAM_CUT and abs(S.LAM_CUT - THIRD) < 1e-15 and S.LAM == S8.LAM == "mix:log:0" and S.W == 0.25
       and (S.FIXED, S.W02, S.VETO) == (S8.REF, S8.ORIGINAL, S8.VETO))
    m = S.mae_run(q, n > 0)
    ok("mae_run keeps the composed arrays (here every record)", np.array_equal(m.borrow, q.borrow) and m.seg == q.seg)


def t_real():
    """Real 64-particle runs of both arms (seed 999): the v5.11 records pass the record checks; the veto by summarize_v511 equals
    v5.8's own code and the hand rule; the intervals by loops."""
    t0 = time.perf_counter()
    J = {a: T9.run1(f"{SMALL} {ARMOPTS[a]}") for a in S.ARMS}
    bad = []
    for a, js in J.items():
        b, x, e, N = S9.borrow_1d(js), S9.steps_1d(js), S.extra_1d(js), S.step_N(js)
        bad += [f"{a}: {z}" for z in S9.borrow_checks(b, S.W) + S.extra_checks(b, e) + S9.steps_checks(x) + S9.match(x, b)
                + S.n_checks(x, b, e, N) + S6.layout_1d(js) + S10.s2_checks(js)]
        if js["config"]["v44"]["borrow"] != list(S.RULES) or js["config"]["v44"]["v52"]["lam0"] != 0.5:
            bad.append(f"{a}: rules / lam0")
    ok(f"real runs of both arms (64 particles): the rules {' '.join(S.RULES)}, lambda_0 1/2, and every record check passes "
       "(layout, borrow records of the four rules, interval records, matching, N_t, s_t^2 reports)", not bad, "; ".join(bad[:3]))
    for a, js in J.items():
        q, m, b, e = mine(js)
        hc = hand_choice(js)
        ok(f"{a}: the veto equals v5.8's own code (summarize_v58.queries_1d + read_1d: choice, H, error, h, the other cells, n, "
           f"segments) and the hand rule on every record; borrows {int(m.borrow.sum())}, blocked {int((m.H & ~m.borrow).sum())} of "
           f"{int(m.H.sum())} H, n > 6 records {int((m.n > 6).sum())}",
           not against_v58(js) and q.borrow.tolist() == [hc[p, int(t)] for p, t in zip(b.phase, b.t)]
           and 0 < int((m.H & ~m.borrow).sum()) < int(m.H.sum()) and (m.n > 6).any(), str(against_v58(js)))
        x = S9.steps_1d(js)
        r = S.run_11(x, q, S.step_index(x, b), S.step_N(js))
        Q = queries(js)
        badq = [f"{i} {c}" for i, z in enumerate(Q) for c in S.CELLS if (r.lo[c][i], r.hi[c][i]) != z["iv"][c]]
        badq += [f"{i} {c} {w}" for i, z in enumerate(Q) for c in S.CELLS for w in S9.MEAS if abs(r.v[c][w][i] - T9.mq(z, c, w)) > 1e-12]
        badq += [f"{i} state" for i, z in enumerate(Q) if r.state[i] != z["state"] or r.N[i] != z["N"]]
        ok(f"{a}: run_11: every interval, per-query measure, state and N_t of the {len(Q)} queries by loops", not badq,
           "; ".join(badq[:3]) + f" ({time.perf_counter() - t0:.0f} s)")
    js = copy.deepcopy(J["l0k0"])
    js["config"]["v44"]["borrow"] = ["original", "flat"]
    ok("a record with v5.10's rules (original flat) is refused by check_run", any("rules ['original', 'flat']" in z for z in
                                                                                   S.check_run(js, "H", 999, "l0k0")))


def t_v58():
    """On v5.8's own 1-D study records (they hold the four rules and more): summarize_v511's readers and composition give v5.8's
    veto, query for query."""
    d = D.ROOT / S8.DIR
    files = [d / f"{k}_s{s}.json" for k in S.SET1 for s in S8.SEEDS]
    if not all(f.is_file() for f in files):
        print(f"SKIP  t_v58: v5.8's 1-D records are not in {S8.DIR}")
        return
    bad, nq, nb = [], 0, 0
    for f in files:
        js = json.loads(f.read_text(encoding="utf-8"))
        q8 = S8.read_1d(S8.queries_1d(js))
        bad += [f"{f.stem}: {z}" for z in against_v58(js)]
        nq, nb = nq + len(q8.n), nb + int((q8.H & ~q8.borrow).sum())
    ok(f"v5.8's 24 1-D study records ({nq} eligible queries, {nb} blocked): summarize_v511's veto = v5.8's (choice, H, error, h, "
       "cells, segments)", not bad, "; ".join(bad[:3]))


# ------------------------------------------------------------------------------------------------ made-up records
def fake(setting: str, s: int, arm: str) -> dict:
    """A made-up v5.11 run: v5.10's made-up run of the arm (test_v510.fake, on its made-up design) with the rules of v5.11:
    wflat:0.02 and mix:log:0 where original fires (lam drawn, at and around 1/3 in a fifth of them; the mixture estimate (1 - lam)
    flat + lam original; est_rec original's), flat's elsewhere (lam 0); the interval records' N_t from their borrow records."""
    js = T10.fake(setting, s, arm)
    js["config"]["v44"]["borrow"] = list(S.RULES)
    for ip, st in enumerate(js["streams"]):
        rng = np.random.default_rng([S.SET1.index(setting), s, ip, 511, list(S.ARMS).index(arm)])
        N = {}
        for z in st["borrow"]:
            x = z["theta_star"]
            if z["original"]["fired"]:
                e2 = round(x + float(rng.normal(0.0, 0.15)), 6)
                lam = LAMS[int(rng.integers(len(LAMS)))] if rng.random() < 0.2 else round(float(rng.random()), 6)
                em = (1.0 - lam) * z["flat"]["est"] + lam * z["original"]["est"]
                z["wflat:0.02"] = dict(k=3, fired=True, est=e2, err=abs(e2 - x), hmass=0.98)
                z["mix:log:0"] = dict(k=3, fired=True, lam=lam, est_rec=z["original"]["est"], est=em, err=abs(em - x), hmass=0.375)
            else:
                z["wflat:0.02"] = dict(z["flat"])
                z["mix:log:0"] = dict(z["flat"], lam=0.0)
            N[z["t"]] = z["N_t"]
        for y in st["steps"]:
            y["N_t"] = N[y["t"]]
    return js


def t_summary():
    with tempfile.TemporaryDirectory() as td, T10.patched(T10.fdesign):
        d = Path(td)
        names = S.runs(DEV)
        J = {key: fake(*key) for key in names}
        for key, js in J.items():
            (d / f"{names[key]}.json").write_text(json.dumps(js), encoding="utf-8")
        args = ["--dir", td, "--seeds", *map(str, DEV)]
        with redirect_stdout(io.StringIO()) as o:
            S.main(args)
        md = o.getvalue()
        XJ = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        ok("the made-up development set (48 runs) passes every check; marked DEVELOPMENT SET; tables and summary.json written",
           "DEVELOPMENT SET" in md and XJ["development"] and XJ["seeds"] == list(DEV) and XJ["version"] == S.VERSION
           and "48 runs" in md and (d / "tables.md").read_text(encoding="utf-8") in md)
        X, Xm = S.load(td, DEV)
        M, M1, R, VR, SB, DC = S.summarize(X, Xm)
        Q = {a: {(k, s): queries(J[k, s, a]) for k in S.SET1 for s in DEV} for a in S.ARMS}
        allq = [q for z in Q["l0k0"].values() for q in z]
        lams = [r["mix:log:0"]["lam"] for js in J.values() for st in js["streams"] for r in st["borrow"] if r["original"]["fired"]]
        ok(f"... it has every kind of query: {len(allq)} queries per arm, H {sum(q['fired'] for q in allq)}, borrows "
           f"{sum(q['borrow'] for q in allq)}, revisits {sum(q['visit'] == 'rev' for q in allq)}, batch sizes "
           f"{sorted({q['N'] for q in allq})}; lam exactly 1/3 {sum(v == THIRD for v in lams)} times, 1/3 + 1e-12 "
           f"{sum(v == THIRD + 1e-12 for v in lams)}", all(sum(q["state"] == w for q in allq) > 50 for w in S.STATES)
           and sum(v == THIRD for v in lams) > 5 and sum(v == THIRD + 1e-12 for v in lams) > 5
           and all(any(T9.mq(q, c, w) for q in allq) for c in S.CELLS for w in ("below", "above")))
        bad = []
        for a in S.ARMS:
            bad += [f"{a} {z}" for z in same_measures(M[a], Q[a], DEV)]
            for k in S.SET1:
                for s in DEV:
                    r, z = X[a][k][s], Q[a][k, s]
                    bad += [f"{a} {k} {s} {i} {c}" for i, y in enumerate(z) for c in S.CELLS if (r.lo[c][i], r.hi[c][i]) != y["iv"][c]]
                    bad += [f"{a} {k} {s} state" for _ in [0] if r.state.tolist() != [y["state"] for y in z]]
                    bad += [f"{a} {k} {s} v58" for _ in [0] if against_v58(J[k, s, a])]
        ok("every interval (flat, fixed, veto by the hand rule), state and measure by loops: coverage, below, above, below - above, "
           "width, score (seed values, setting means, the aggregate with settings weighted equally and its seed values, the H "
           "and P revisit aggregate), counts and settings, by arm x visit x n x cell; the veto = v5.8's own code on every run",
           not bad, "; ".join(bad[:4]))
        # readings 1 and 2 by loops
        bad = []
        for a in S.ARMS:
            sc = {c: T9.aggv(Q[a], c, "score", "1", "first") for c in S.CELLS}
            cv = T9.aggv(Q[a], V_, "cov", "1", "first")[0]
            (sf, sfs), (sv, svs), (sl, _) = sc[X_], sc[V_], sc[F_]
            w1 = [(sf, sf > sl + 1e-9), (sf - sv, sf - sv >= 0.5 * (sf - sl) - 1e-9),
                  (sum(svs[s] < sfs[s] - 1e-9 for s in DEV), sum(svs[s] < sfs[s] - 1e-9 for s in DEV) >= 2), (cv, cv >= 0.84 - 1e-9)]
            QH = {key: z for key, z in Q[a].items() if key[0] in S.RECUR1}
            g = {c: T9.aggv(QH, F_, "score", "1-3", "rev")[0] - T9.aggv(QH, c, "score", "1-3", "rev")[0] for c in (X_, V_)}
            w2 = [(g[V_], g[V_] >= 2.0 / 3.0 * max(0.0, g[X_]) - 1e-9)]
            got = [(c["value"], c["met"]) for c in R["arms"][a]["r1"] + R["arms"][a]["r2"]]
            if len(got) != 5 or any(abs(u[0] - w[0]) > 1e-12 or u[1] != w[1] for u, w in zip(got, w1 + w2)):
                bad.append(f"{a}: {got} / {w1 + w2}")
            if R["arms"][a]["met1"] != all(w[1] for w in w1) or R["arms"][a]["met2"] != w2[0][1]:
                bad.append(f"{a} met")
        ok("readings 1 (premise, a, b, c) and 2 by loops in both arms (values and met)", not bad, "; ".join(bad[:2]))
        inr = lambda v, lo, hi: lo - 1e-9 <= v <= hi + 1e-9
        four = lambda c, b, a: inr(c, 0.87, 0.93) and inr(b, 0.02, 0.08) and inr(a, 0.02, 0.08) and abs(b - a) <= 0.03 + 1e-9
        bad = []
        for a in S.ARMS:
            Fl = {m: T9.aggv(Q[a], F_, m, "1-3") for m in S9.MEAS}
            for c in (V_, X_):
                G = {m: T9.aggv(Q[a], c, m, "1-3") for m in S9.MEAS}
                c1 = four(G["cov"][0], G["below"][0], G["above"][0]) and sum(
                    four(G["cov"][1][s], G["below"][1][s], G["above"][1][s]) for s in DEV) >= 2
                c2 = all(inr(T9.setv(Q[a], k, c, "cov", "1-3", v), 0.84, 0.96) and abs(T9.setv(Q[a], k, c, "diff", "1-3", v)) <= 0.06 + 1e-9
                         for k in S.SET1 for v in (("first", "rev") if k in S.RECUR1 else ("first",)))
                c2 = c2 and all(inr(T9.aggv(Q[a], c, "cov", str(n))[0], 0.84, 0.96) and abs(T9.aggv(Q[a], c, "diff", str(n))[0])
                                <= 0.06 + 1e-9 for n in (1, 2, 3))
                c3 = (G["width"][0] <= Fl["width"][0] + 1e-9 and G["score"][0] <= 0.95 * Fl["score"][0] + 1e-9
                      and sum(G["score"][1][s] < Fl["score"][1][s] - 1e-9 for s in DEV) >= 2)
                if R["arms"][a]["v59"][c]["passed"] != {"1": c1, "2": c2, "3": c3} or len(R["arms"][a]["v59"][c]["conditions"]) != 34:
                    bad.append(f"{a} {c}: {R['arms'][a]['v59'][c]['passed']} / {c1, c2, c3}")
        ok("reading 3: v5.9's readings 1-3 by loops on the veto and the fixed rule in both arms (5 + 26 + 3 conditions each)",
           not bad, "; ".join(bad))
        # reading 4 and the MAE measures by loops
        bad = []
        for a in S.ARMS:
            for k in S.SET1:
                E = {s: maeq(J[k, s, a]) for s in DEV}
                mae = lambda c, vis, s: T9.mean([q["err"][c] for q in E[s] if q["n"] <= 3 and vis in ("all", q["visit"])])
                for c in (F_, W2, X_, V_):
                    got = M1[a][k]["cells"][c]
                    for vis in ("first", "rev", "all"):
                        cm = T9.mean([mae(c, vis, s) for s in DEV])
                        fm = T9.mean([mae(F_, vis, s) for s in DEV])
                        close(bad, f"{a} {k} {c} {vis} mae", got[vis]["mae"], cm)
                        close(bad, f"{a} {k} {c} {vis} ratio", got[vis]["ratio"], cm / fm if fm else math.nan)
                    close(bad, f"{a} {k} {c} gain", got["gain"], T9.mean([mae(F_, "rev", s) for s in DEV])
                          - T9.mean([mae(c, "rev", s) for s in DEV]))
            cs = R["arms"][a]["r4"]["conditions"]
            w = [M1[a][k]["cells"][V_]["first"]["ratio"] <= 1.02 + 1e-9 for k in S.SET1]
            w += [M1[a][k]["cells"][V_]["gain"] >= 2 / 3 * max(0.0, M1[a][k]["cells"][W2]["gain"]) - 1e-9 for k in S.RECUR1]
            r8 = {c: T9.mean([M1[a][k]["cells"][c]["all"]["ratio"] for k in S.SET1]) for c in (V_, X_)}
            w += [r8[V_] < r8[X_] - 1e-9]
            if [c["met"] for c in cs] != w or R["arms"][a]["r4"]["met"] != all(w):
                bad.append(f"{a} reading 4")
        ok("reading 4: v5.8's MAE measures (first / rev / all MAE, ratios, gains of the four cells, the veto by hand) and its 11 "
           "conditions by loops", not bad, "; ".join(bad[:3]))
        # veto counts (MAE) and the blocked matches by score
        bad = []
        for a in S.ARMS:
            for k in list(S.SET1) + ["all"]:
                E = [q for kk in (S.SET1 if k == "all" else (k,)) for s in DEV for q in maeq(J[kk, s, a])]
                for vis in ("first", "rev"):
                    for n in S.NS:
                        z = [q for q in E if q["visit"] == vis and (q["n"] <= 3 if n == "early" else q["n"] == int(n))]
                        bl = [q for q in z if q["H"] and not q["borrow"]]
                        dd = lambda q: q["err"][X_] - q["err"][F_]
                        want = dict(eligible=len(z), H=sum(q["H"] for q in z), borrow=sum(q["borrow"] for q in z), blocked=len(bl),
                                    lost=sum(dd(q) < -1e-9 for q in bl), avoided=sum(dd(q) > 1e-9 for q in bl),
                                    tie=sum(abs(dd(q)) < 1e-9 for q in bl), h_neg=sum(q["H"] and q["lam"] < 0.2 for q in z),
                                    edge=sum(q["H"] and abs(q["lam"] - THIRD) < 1e-9 for q in z))
                        if VR[a]["counts"][k][vis][n] != want:
                            bad.append(f"{a} {k} {vis} {n} counts {VR[a]['counts'][k][vis][n]} / {want}")
                        Z = [q for kk in (S.SET1 if k == "all" else (k,)) for s in DEV for q in Q[a][kk, s]
                             if q["visit"] == vis and (q["n"] <= 3 if n == "early" else q["n"] == int(n))]
                        ds = lambda q: T9.mq(q, X_, "score") - T9.mq(q, F_, "score")
                        zb = [q for q in Z if q["state"] == "blocked"]
                        zo = [q for q in Z if q["borrow"]]
                        want = dict(queries=len(Z), H=sum(q["fired"] for q in Z), borrows=len(zo), blocked=len(zb),
                                    blocked_harmful=sum(ds(q) > 1e-9 for q in zb), blocked_beneficial=sum(ds(q) < -1e-9 for q in zb),
                                    blocked_tie=sum(abs(ds(q)) < 1e-9 for q in zb), borrow_harmful=sum(ds(q) > 1e-9 for q in zo),
                                    borrow_beneficial=sum(ds(q) < -1e-9 for q in zo), borrow_tie=sum(abs(ds(q)) < 1e-9 for q in zo))
                        got = SB[a][k][vis][n]
                        if any(got[w] != want[w] for w in want):
                            bad.append(f"{a} {k} {vis} {n} score counts")
                        if Z:
                            av = sum(max(ds(q), 0.0) for q in zb if abs(ds(q)) >= 1e-9) / len(Z)
                            ls = sum(max(-ds(q), 0.0) for q in zb if abs(ds(q)) >= 1e-9) / len(Z)
                            close(bad, f"{a} {k} {vis} {n} avoided", got["avoided"], av, 1e-10)
                            close(bad, f"{a} {k} {vis} {n} lost", got["lost"], ls, 1e-10)
                            close(bad, f"{a} {k} {vis} {n} net = mean S_veto - mean S_fixed", got["net"],
                                  T9.mean([T9.mq(q, V_, "score") - T9.mq(q, X_, "score") for q in Z]), 1e-10)
        nb = sum(VR[a]["counts"]["all"][v]["early"]["blocked"] for a in S.ARMS for v in ("first", "rev"))
        ok(f"veto counts (MAE; {nb} early blocked: lost / avoided / ties, lam < 1/5, lam = 1/3) and the blocked and borrowed "
           "matches by the interval score (harmful / beneficial / ties, avoided, lost, net = S_veto - S_fixed) by loops, per arm x "
           "setting (and all) x visit x n", not bad and nb > 50, "; ".join(bad[:3]))
        # the decomposition by loops
        bad = []
        for a in S.ARMS:
            for sc in S.SCOPES:
                for x, y in S.PAIRS:
                    got = DC[a][sc][f"{x} - {y}"]
                    want = by_loop_decomp(Q[a], sc, x, y, DEV)
                    for w in S.COMP:
                        close(bad, f"{a} {sc} {x}-{y} {w} total", got["total"][w], want[w]["total"], 1e-10)
                        for k, z in got["settings"].items():
                            if k in want[w]["settings"]:
                                close(bad, f"{a} {sc} {k} {w}", z["value"][w], want[w]["settings"][k][0], 1e-10)
                                close(bad, f"{a} {sc} {k} {w} contribution", z["contribution"][w], want[w]["settings"][k][1], 1e-10)
                        for g in ("N", "visit", "state"):
                            for v, z in got[g].items():
                                close(bad, f"{a} {sc} {g} {v} {w}", z["value"][w], want[w]["parts"].get((g, v), 0.0), 1e-10)
                            close(bad, f"{a} {sc} {g} sum {w}", sum(z["value"][w] for z in got[g].values()), got["total"][w], 1e-10)
                        close(bad, f"{a} {sc} settings sum {w}", sum(z["contribution"][w] for z in got["settings"].values()),
                              got["total"][w], 1e-10)
                    close(bad, f"{a} {sc} parts", sum(got["total"][w] for w in S.COMP[1:]), got["total"]["score"], 1e-10)
                    blk = lambda c: S.blk_of(M[a]["sv"], M[a]["agg"], M[a]["rev_hp"], sc, c)["score"]
                    close(bad, f"{a} {sc} total = aggregate difference", got["total"]["score"], blk(x) - blk(y), 1e-10)
        ok("score decomposition by loops: totals (= the aggregate differences of the scopes), by setting (values, contributions), "
           "batch size, visit and state; score = width + below + above; every split adds up", not bad, "; ".join(bad[:3]))
        ora = {a: T9.aggv({key: [dict(q, iv=dict(q["iv"], o=q["iv"][F_] if q["n"] == 1 and q["visit"] == "first"
                                                 and T9.mq(q, F_, "score") < T9.mq(q, X_, "score") else q["iv"][X_]))
                                 for q in z] for key, z in Q[a].items()}, "o", "score", "1-3")[0] for a in S.ARMS}
        ok("oracle by loops (consultation 20: the lower-scoring saved interval at first-visit n = 1, fixed elsewhere)",
           all(abs(M[a]["agg"]["all"]["1-3"][S.ORACLE]["score"] - ora[a]) < 1e-12 for a in S.ARMS))
        ok("tables: claims, readings 1-4, counts, blocked by score, decomposition, oracle, paired differences, both arms' "
           "aggregate and per-setting tables; every row with its header's '|' count",
           all(h in md for h in ("## Claims (l0k0)", "## Readings 1 and 2", "## Reading 3:", "## Reading 4:", "## Veto counts",
                                 "## Harmful and beneficial matches blocked", "## Score decomposition", "## Oracle",
                                 "## Paired seed differences", "## l0k0: aggregate", "## l1k0: by setting"))
           and not T10.md_rows(md), str(T10.md_rows(md)[:2]))

        # Amendment 1: blocked revisits, the equally weighted veto - fixed beside the pooled net, the seeds' wording
        bad = []
        for a in S.ARMS:
            z = [q for k in S.RECUR1 for s in DEV for q in Q[a][k, s] if q["visit"] == "rev" and q["n"] <= 3]
            d2 = R["arms"][a]["d2"]
            if (d2["blocked"], d2["rev_queries"], d2["rev_H"], d2["identical"]) != (
                    sum(q["state"] == "blocked" for q in z), len(z), sum(q["fired"] for q in z), not any(q["state"] == "blocked" for q in z)):
                bad.append(f"{a} blocked revisits")
            for k in list(S.SET1) + ["all"]:
                for vis in ("first", "rev"):
                    for n in S.NS:
                        ng = "1-3" if n == "early" else n
                        QQ = Q[a] if k == "all" else {key: v for key, v in Q[a].items() if key[0] == k}
                        x, _ = T9.aggv(QQ, V_, "score", ng, vis)
                        y, _ = T9.aggv(QQ, X_, "score", ng, vis)
                        close(bad, f"{a} {k} {vis} {n} ew", SB[a][k][vis][n]["ew"], x - y if SB[a][k][vis][n]["queries"] else math.nan,
                              1e-10)
                        if k == "all":
                            e = SB[a]["ew_decomposition"][vis][n]
                            close(bad, f"{a} {vis} {n} ew decomposition total", e["total"]["score"], SB[a][k][vis][n]["ew"], 1e-10)
                            close(bad, f"{a} {vis} {n} ew blocked part", e["state"]["blocked"]["value"]["score"], e["total"]["score"],
                                  1e-10)
                            close(bad, f"{a} {vis} {n} ew settings", sum(w["contribution"]["score"] for w in e["settings"].values()
                                                                     if math.isfinite(w["contribution"]["score"])),
                                  e["total"]["score"], 1e-10)
        ok("Amendment 1 by loops: blocked revisits of reading 2's scope (count, queries, H, identical); beside each pooled row of "
           "the blocked-by-score table the equally weighted S_veto - S_fixed (a setting: seed mean; all: settings weighted "
           "equally), its decomposition (total = that value, all of it from the blocked queries, settings adding up)",
           not bad, "; ".join(bad[:3]))
        signs = sum((SB[a]["all"][v][n]["net"] > 1e-9) != (SB[a]["all"][v][n]["ew"] > 1e-9) for a in S.ARMS for v in ("first", "rev")
                    for n in S.NS if SB[a]["all"][v][n]["queries"])
        ok(f"... the pooled net and the equally weighted value are different numbers on these records ({signs} rows differ in "
           "sign); the table says the pooled one is descriptive",
           any(abs(SB[a]["all"]["first"]["early"]["net"] - SB[a]["all"]["first"]["early"]["ew"]) > 1e-6 for a in S.ARMS)
           and "(interval queries, n <= 6; pooled, descriptive)" in md and "| net (pooled) | veto - fixed (equally weighted) |" in md)
        txt = {n: S.tables(M, M1, R, VR, SB, DC, "x", 48, DEV[:n]) for n in (1, 2, 3)}
        ok("the seeds' wording from the number of seeds (Amendment 1 review): one seed / two seeds / three seeds of one generator",
           "Screening evidence: three seeds of one generator." in md and all(
               f"Screening evidence: {w} of one generator." in txt[n] and sum(f"{v} of one generator" in txt[n] for v in S.NWORD.values()) == 1
               for n, w in S.NWORD.items()))
        # the checks stop the summary
        def tamper(keys, f, *words):
            keep = {}
            for key in keys:
                p = d / f"{names[key]}.json"
                keep[p] = p.read_text(encoding="utf-8")
                r = json.loads(keep[p])
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            try:
                return refused(lambda: S.main(args), *words)
            finally:
                for p, t in keep.items():
                    p.write_text(t, encoding="utf-8")
        one = [("P", 998, "l1k0")]
        fired = lambda r: next(z for z in r["streams"][0]["borrow"] if z["original"]["fired"])
        quiet = lambda r: next(z for z in r["streams"][0]["borrow"] if not z["original"]["fired"] and not z["no_hist"])

        def setlam(z, v):
            z["mix:log:0"]["lam"] = v
            z["mix:log:0"]["est"] = (1 - v) * z["flat"]["est"] + v * z["original"]["est"]
            z["mix:log:0"]["err"] = abs(z["mix:log:0"]["est"] - z["theta_star"])
        for edit, w in ((lambda r: r["config"]["v44"].__setitem__("borrow", ["original", "flat"]), "rules ['original', 'flat']"),
                        (lambda r: r["config"]["v44"].__setitem__("borrow", list(S.RULES) + ["sgate:8"]), "rules"),
                        (lambda r: r["config"]["v44"]["v52"].__setitem__("lam0", 0.4), "lam0 0.4 (expected 0.5)"),
                        (lambda r: r["config"]["cfg"].__setitem__("lam", 0.0), "lam 0.0 (expected 1.0)"),
                        (lambda r: r["config"].__setitem__("kappa", "cov-len:4"), "kappa cov-len:4 (expected cov-len:0)"),
                        (lambda r: fired(r)["wflat:0.02"].__setitem__("fired", False), "wflat:0.02 fires elsewhere than original"),
                        (lambda r: fired(r)["mix:log:0"].__setitem__("hmass", 0.75), "mix:log:0: history mass not 0.375"),
                        (lambda r: fired(r)["wflat:0.02"].__setitem__("hmass", 0.75), "wflat:0.02: history mass not 0.98"),
                        (lambda r: setlam(fired(r), 1.2), "lam not in [0, 1]"),
                        (lambda r: quiet(r)["mix:log:0"].__setitem__("lam", 0.5), "not 0 where original does not fire"),
                        (lambda r: fired(r)["mix:log:0"].__setitem__("lam", None), "non-finite error, estimate or lam"),
                        (lambda r: fired(r)["mix:log:0"].__setitem__("est", fired(r)["mix:log:0"]["est"] + 0.01),
                         "estimate not (1 - lam) flat + lam original"),
                        (lambda r: fired(r)["mix:log:0"].__setitem__("est_rec", 1.234), "est_rec is not original's estimate"),
                        (lambda r: quiet(r)["mix:log:0"].__setitem__("est_rec", 1.0), "est_rec is not original's estimate"),
                        (lambda r: fired(r)["wflat:0.02"].__setitem__("err", fired(r)["wflat:0.02"]["err"] + 0.01),
                         "errors of wflat:0.02 are not |estimate - theta*|"),
                        (lambda r: quiet(r)["wflat:0.02"].__setitem__("err", 0.5), "wflat:0.02 does not fire and is not flat's"),
                        (lambda r: fired(r)["mix:log:0"].__setitem__("fired", 1), "fired is not true or false"),
                        (lambda r: r["streams"][0]["steps"][3].__setitem__("N_t", r["streams"][0]["steps"][3]["N_t"] + 1),
                         "N_t is not the borrow record's"),
                        (lambda r: r["streams"][0]["borrow"][0].pop("N_t"), "without a field (KeyError('N_t'))")):
            ok(f"stops: {w}", tamper(one, edit, "P_s998_l1k0.json is not that run", w))

        def nboth(r):            # N_t of a borrow record and its interval record changed alike (the run's own checks pass)
            y = r["streams"][0]["steps"][2]
            z = next(v for v in r["streams"][0]["borrow"] if v["t"] == y["t"])
            y["N_t"] = z["N_t"] = z["N_t"] + 1
        ok("stops: N_t not the design's (changed alike in both records of a run)", tamper(one, nboth, "N_t is not the design's"))
        g = {a: (S9.steps_1d(J["H", 997, a]), S9.borrow_1d(J["H", 997, a]), S.extra_1d(J["H", 997, a]), S.step_N(J["H", 997, a]))
             for a in S.ARMS}
        ok("arms_pair on the made-up records: none differs (the retrieval may: lam 0 and 1 fire elsewhere here)",
           S.arms_pair(g) == [] and not np.array_equal(g["l0k0"][0].fired, g["l1k0"][0].fired))
        for name, part, edit in (("n", "queries (l1k0)", lambda x, b, e, N: x.n.__setitem__(0, 9)),
                                 ("N_t", "queries (l1k0)", lambda x, b, e, N: N.__setitem__(0, N[0] + 1)),
                                 ("truth", "truth (l1k0)", lambda x, b, e, N: x.x.__setitem__(0, 2.99))):
            h = {k: tuple(copy.deepcopy(v)) for k, v in g.items()}
            edit(*h["l1k0"])
            ok(f"arms_pair: {name} differs in l1k0 -> {part}", S.arms_pair(h) == [part], str(S.arms_pair(h)))
        keep_dir = S.DIR
        try:
            S.DIR = td
            ok("a development summary into the study folder (or inside it) is refused, nothing written",
               refused(lambda: S.main(args), "may not write to the study folder")
               and refused(lambda: S.main(args + ["--out", str(d / "sub")]), "may not write to the study folder")
               and not (d / "sub").exists())
        finally:
            S.DIR = keep_dir
        (d / f"{names['P_stairs80', 999, 'l0k0']}.json").unlink()
        ok("stops: a run missing", refused(lambda: S.main(args), "1 of 48 runs missing", "P_stairs80_s999_l0k0"))


# ------------------------------------------------------------------------------------------------ readings at their limits
def blk(cov=0.9, below=0.05, above=0.05, width=0.6, score=0.7, seeds=S.SEEDS) -> dict:
    """A block with the same value in every seed."""
    v = dict(cov=cov, below=below, above=above, width=width, score=score)
    return dict(v, diff=below - above, seeds=dict({m: {s: x for s in seeds} for m, x in v.items()},
                                                  diff={s: below - above for s in seeds}),
                queries=100, fired=60, miss_below=5, miss_above=5, settings=list(S.SET1))


def setb(b: dict, seeds=None, **v) -> dict:
    """b with the measures v (all its seeds alike) and the per-seed values seeds {measure: (values in seed order)}."""
    for m, x in v.items():
        b[m] = x
        b["seeds"][m] = {s: x for s in b["seeds"][m]}
    for m, xs in (seeds or {}).items():
        b["seeds"][m] = dict(zip(b["seeds"][m], xs))
    return b


def comfortable() -> tuple:
    """(M, M1): the blocks the readings read, every condition comfortably met in both arms (calibrated, useful veto)."""
    def arm():
        good = dict(cov=0.9, below=0.05, above=0.05, width=0.5, score=0.6)
        sv = {k: {v: {ng: {c: blk(**good) for c in S.CELLS + (S.ORACLE,)} for ng in S.NGS} for v in S9.visits(k)} for k in S.SET1}
        ag = {v: {ng: {c: blk(**good) for c in S.CELLS + (S.ORACLE,)} for ng in S.NGS} for v in S.VIS}
        for c in S.CELLS:
            ag["all"]["1-3"][c] = blk(**dict(good, width=0.5 if c != F_ else 0.6, score=0.6 if c != F_ else 0.7))
        ag["first"]["1"] = {F_: blk(score=1.0), X_: blk(score=1.2), V_: blk(score=1.0, cov=0.88), S.ORACLE: blk()}
        hp = {ng: {c: blk(**good) for c in S.CELLS + (S.ORACLE,)} for ng in S.NGS}
        hp["1-3"] = {F_: blk(score=1.0), X_: blk(score=0.7), V_: blk(score=0.7), S.ORACLE: blk()}
        return dict(sv=sv, agg=ag, rev_hp=hp, rev_hp_blocked=dict(queries=100, H=90, blocked=5))

    def marm():
        m = lambda first, rev, all_, gain: dict(first=dict(ratio=first, ratio_seeds={s: first for s in S.SEEDS}),
                                               rev=dict(mae=0.0), all=dict(ratio=all_), gain=gain)
        return {k: dict(cells={F_: m(1.0, 1, 1.0, 0.0), W2: m(1.1, 1, 1.0, 0.03), X_: m(1.05, 1, 0.99, 0.03),
                               V_: m(1.0, 1, 0.98, 0.03)}) for k in S.SET1}
    return {a: arm() for a in S.ARMS}, {a: marm() for a in S.ARMS}


def t_readings():
    M0, N0 = comfortable()
    R = S.readings(M0, N0)
    ok("comfortable numbers: readings 1 (premise, a, b, c), 2, 3 (v5.9's 1-3 on the veto and the fixed rule) and 4 met in both "
       "arms; both claims; 4 + 1 conditions", R["mitigation"] and R["calibration"] and R["calibration_both"]
       and all(R["arms"][a]["met1"] and R["arms"][a]["met2"] and R["arms"][a]["r4"]["met"] and R["arms"][a]["v59"][c]["all"]
               for a in S.ARMS for c in (V_, X_)) and [len(R["arms"]["l0k0"][r]) for r in ("r1", "r2")] == [4, 1]
       and R["statements"][0] == S.CLAIM1 and R["statements"][1] == S.CLAIM2 + "; a claim spanning both configurations is "
       "supported too: the veto also meets v5.9's readings 1-3 in l1k0" and R["v59_diag"]
       and "limited to the correct simulator" in S.CLAIM2 and not R["arms"]["l0k0"]["d2"]["identical"])

    def run(edit, a="l0k0"):
        M, N = copy.deepcopy(M0), copy.deepcopy(N0)
        edit(M[a], N[a])
        return S.readings(M, N)
    first = lambda M, c: M["agg"]["first"]["1"][c]
    c1 = lambda R, i, a="l0k0": R["arms"][a]["r1"][i]["met"]
    # the premise S_fixed > S_flat (flat 1.0)
    for sf, want in ((1.0 + 2e-9, True), (1.0 + 1e-9, False), (1.0 + 5e-10, False), (1.0, False), (0.9, False)):
        r = run(lambda M, N, sf=sf: (setb(first(M, X_), score=sf), setb(first(M, V_), score=1.0)))
        ok(f"reading 1 premise: S_fixed {sf!r} against S_flat 1.0 -> {'met' if want else 'not met'} (> limit + 1e-9); reading 1 "
           f"{'met' if want else 'not met'} although a ({c1(r, 1)}), b ({c1(r, 2)}) and c hold",
           c1(r, 0) == want and r["arms"]["l0k0"]["met1"] == want and c1(r, 3)
           and (want or "no mitigation claim: reading 1 not met in l0k0" == r["statements"][0]))
    # a: removed >= half the excess (flat 1.0, fixed 1.2: S_veto <= 1.1)
    for sv, want, what in ((1.1, True, "at the limit"), (1.1 + 1e-10, True, "within 1e-10"), (1.1 + 1e-6, False, "beyond 1e-6"),
                           (1.0, True, "all of it"), (1.25, False, "worse than fixed"), (math.nan, False, "nan")):
        r = run(lambda M, N, sv=sv: setb(first(M, V_), score=sv, seeds=dict(score=(1.0, 1.0, 1.0))))
        ok(f"reading 1 a: S_veto {sv!r} against 1.1 (half of the excess 0.2 removed) {what} -> {'met' if want else 'not met'}",
           c1(r, 1) == want and r["arms"]["l0k0"]["met1"] == want)
    # b: two seeds below the fixed rule's (fixed 1.2 in every seed)
    for sv, want in (((1.0, 1.0, 1.3), True), ((1.0, 1.2, 1.3), False), ((1.0, 1.2 - 1e-10, 1.3), False),
                     ((1.0, 1.2 - 2e-9, 1.3), True), ((1.0, math.nan, 1.0), True), ((1.3, 1.3, 1.0), False)):
        r = run(lambda M, N, sv=sv: setb(first(M, V_), seeds=dict(score=sv)))
        ok(f"reading 1 b: veto seed scores {sv} against the fixed rule's 1.2 -> {'met' if want else 'not met'} (two seeds below "
           "by more than 1e-9; equal or within 1e-9 is not below; nan not below)", c1(r, 2) == want)
    # c: coverage >= 0.84
    for cv, want in ((0.84, True), (0.84 - 1e-10, True), (0.84 - 1e-6, False), (math.nan, False)):
        r = run(lambda M, N, cv=cv: setb(first(M, V_), cov=cv))
        ok(f"reading 1 c: coverage of the veto {cv!r} -> {'met' if want else 'not met'}", c1(r, 3) == want)
    # 2: retention (flat 1.0 over H and P)
    hp = lambda M, c: M["rev_hp"]["1-3"][c]
    for gf, gv, want, what in ((0.3, 0.2, True, "fixed gain 0.3: two thirds at the limit"),
                               (0.3, 0.2 - 1e-10, True, "within 1e-10"), (0.3, 0.2 - 1e-6, False, "beyond 1e-6"),
                               (-0.1, 0.0, True, "fixed gain negative: the veto's gain 0"), (-0.1, -1e-10, True, "within 1e-10"),
                               (-0.1, -0.05, False, "a negative gain, though above the fixed rule's"),
                               (0.0, 0.0, True, "fixed gain 0: the limit 0"), (math.nan, 0.5, False, "fixed gain nan"),
                               (0.3, math.nan, False, "the veto's gain nan")):
        r = run(lambda M, N, gf=gf, gv=gv: (setb(hp(M, X_), score=1.0 - gf), setb(hp(M, V_), score=1.0 - gv)))
        ok(f"reading 2 ({what}): gains fixed {gf!r}, veto {gv!r} -> {'met' if want else 'not met'}",
           r["arms"]["l0k0"]["r2"][0]["met"] == want and r["arms"]["l0k0"]["met2"] == want
           and r["mitigation"] == want)
    # Amendment 1: no share removed without the premise (S_fixed > S_flat + 1e-9)
    for sf, sv, want in ((1.2, 1.1, 0.5), (1.0 + 2e-9, 1.0, 1.0), (1.0 + 1e-9, 1.0, None), (1.0, 1.0, None), (0.9, 1.0, None),
                         (0.9, 0.95, None)):
        r = run(lambda M, N, sf=sf, sv=sv: (setb(first(M, X_), score=sf), setb(first(M, V_), score=sv)))
        d = r["arms"]["l0k0"]["d1"]
        got = d["share"]
        ok(f"share removed (Amendment 1): S_flat 1.0, S_fixed {sf!r}, S_veto {sv!r} -> "
           f"{'share ' + format(want, 'g') if want is not None else 'premise not met: no share (nan, shown as -)'}",
           (abs(got - want) < 1e-6 if want is not None else math.isnan(got)) and d["premise"] == (want is not None)
           and d["premise"] == c1(r, 0) and abs(d["removed"] - (sf - sv)) < 1e-15, f"share {got}")
    # Amendment 1: reading 2 where the veto blocks no revisit (veto and fixed gains identical)
    hpb = lambda M, n: M["rev_hp_blocked"].__setitem__("blocked", n)
    for g, nb, want, what in ((0.3, 0, True, "equal positive gains"), (0.0, 0, True, "equal zero gains"),
                              (-1e-10, 0, True, "equal gains -1e-10 (within the tolerance)"),
                              (-0.0015, 0, False, "equal negative gains (the smoke's -0.0015)"),
                              (0.3, 3, True, "equal gains, 3 blocked revisits")):
        r = run(lambda M, N, g=g, nb=nb: (setb(hp(M, X_), score=1.0 - g), setb(hp(M, V_), score=1.0 - g), hpb(M, nb)))
        d = r["arms"]["l0k0"]["d2"]
        note = S.IDENT.format(q=100)
        ok(f"reading 2 with {what}: {'met' if want else 'not met'}; blocked revisits {nb} reported"
           + ("; the pass named preservation by identical decisions (table note and the mitigation statement)" if want and not nb
              else ""),
           r["arms"]["l0k0"]["met2"] == want and d["blocked"] == nb and d["rev_queries"] == 100 and d["identical"] == (nb == 0)
           and d["note"] == (note if nb == 0 else "")
           and r["statements"][0] == ((S.CLAIM1 + f" (reading 2: {note})" if nb == 0 else S.CLAIM1) if want
                                      else "no mitigation claim: reading 2 not met in l0k0")
           and "preservation by identical decisions, not an improvement by the veto" in note, r["statements"][0])
    r = run(lambda M, N: hpb(M, 0), a="l1k0")
    ok("... l1k0 blocking no revisit changes no statement (no role)", r["statements"][0] == S.CLAIM1
       and r["arms"]["l1k0"]["d2"]["identical"])
    # reading 3: v5.9's readings on the right blocks
    r = run(lambda M, N: setb(M["agg"]["all"]["1-3"][V_], cov=0.95))
    ok("reading 3: the veto's coverage 0.95 in l0k0 -> v5.9's reading 1 of the veto not met (the fixed rule's still met); "
       "mitigation stays, the calibration-and-usefulness claim goes", not r["arms"]["l0k0"]["v59"][V_]["passed"]["1"]
       and r["arms"]["l0k0"]["v59"][X_]["all"] and r["mitigation"] and not r["calibration"]
       and r["statements"][1] == "no calibration-and-usefulness claim for the veto: v5.9's reading 1 of the veto not met in l0k0")
    r = run(lambda M, N: setb(M["sv"]["P_nr10"]["first"]["1-3"][V_], seeds={"below": (0.2, 0.2, 0.2)}, below=0.2))
    ok("reading 3: one setting x visit block of the veto (P_nr10 first, below - above 0.15) -> v5.9's reading 2 of the veto not "
       "met (25/26), the fixed rule's met", r["arms"]["l0k0"]["v59"][V_]["r2_met"] == 25 and not r["arms"]["l0k0"]["v59"][V_]["passed"]["2"]
       and r["arms"]["l0k0"]["v59"][X_]["passed"]["2"])
    r = run(lambda M, N: setb(M["agg"]["all"]["1-3"][V_], score=0.7 * 0.95 + 2e-9))
    ok("reading 3: the veto's score just above 0.95 x flat's -> v5.9's reading 3 not met", not r["arms"]["l0k0"]["v59"][V_]["passed"]["3"])
    r = run(lambda M, N: setb(M["agg"]["all"]["1-3"][V_], cov=0.5), a="l1k0")
    ok("reading 3 in l1k0 (diagnostic): the veto fails v5.9's reading 1 there -> the claim stands (l0k0), reported as not in l1k0",
       r["calibration"] and not r["calibration_both"] and not r["v59_diag"] and r["statements"][1] == S.CLAIM2
       + "; not a claim spanning both configurations: in l1k0, the diagnostic configuration, the veto does not meet v5.9's reading 1")
    r = run(lambda M, N: setb(first(M, V_), cov=0.5), a="l1k0")
    ok("readings 1-2 in l1k0 have no role: l1k0's reading 1 not met, the claims stand", r["mitigation"] and r["calibration"]
       and not r["arms"]["l1k0"]["met1"] and r["arms"]["l1k0"]["role"].startswith("reported"))
    r = run(lambda M, N: (setb(first(M, V_), cov=0.5), setb(hp(M, V_), score=1.5)))
    ok("statements: readings 1 and 2 not met -> 'no mitigation claim: readings 1, 2 not met in l0k0' and no calibration claim",
       r["statements"][0] == "no mitigation claim: readings 1, 2 not met in l0k0"
       and r["statements"][1].startswith("no calibration-and-usefulness claim for the veto: the mitigation readings"))
    # reading 4 (v5.8's conditions)
    c4 = lambda r, a="l0k0": [c["met"] for c in r["arms"][a]["r4"]["conditions"]]
    for v, want in ((1.02, True), (1.02 + 1e-10, True), (1.02 + 1e-6, False)):
        r = run(lambda M, N, v=v: N["H_nr10"]["cells"][V_]["first"].__setitem__("ratio", v))
        ok(f"reading 4 (v5.8's 1-D 1): first ratio of the veto {v!r} in H_nr10 -> {'met' if want else 'not met'}",
           c4(r)[2] == want and r["arms"]["l0k0"]["r4"]["met"] == want)
    for gw, gv, want in ((0.03, 0.02, True), (0.03, 0.02 - 1e-6, False), (-0.01, 0.0, True), (-0.01, -1e-6, False)):
        r = run(lambda M, N, gw=gw, gv=gv: (N["P"]["cells"][W2].__setitem__("gain", gw), N["P"]["cells"][V_].__setitem__("gain", gv)))
        ok(f"reading 4 (v5.8's 1-D 2): (0.45, 0.02) gain {gw}, veto gain {gv!r} in P -> {'met' if want else 'not met'}",
           c4(r)[9] == want)
    for v, want in ((0.99, False), (0.99 - 5e-10, False), (0.99 - 2e-9, True)):
        r = run(lambda M, N, v=v: [N[k]["cells"][V_]["all"].__setitem__("ratio", v) for k in S.SET1])
        ok(f"reading 4 (v5.8's 1-D 3): mean all-visit ratio of the veto {v!r} against the fixed rule's 0.99 -> "
           f"{'met' if want else 'not met'} (strictly below by more than 1e-9); no role in the claims", c4(r)[10] == want
           and r["mitigation"] and r["calibration"])


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, p: str, s: int, a: str, out: str) -> str:
    """The command line of one run, written out from the specification (v5.10's 1-D jobs of the arm, the four rules)."""
    return (f"-m calib.recall.quick_theta_screen --seeds {s} {S6.OPTS1[p]} {ARMOPTS[a]} --borrow_horizon 6 --borrow_full "
            f"--particles 1024 --horizon 6 --steps --priors distance all flat --by_n --v44 --tuned {TUNED25} --borrow flat original "
            f"wflat:0.02 mix:log:0 --json {out}/{n}.json.part")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s11_v511_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    if L510.is_file():
        t10 = L510.read_text(encoding="utf-8")
        fn = lambda t, name: re.search(rf"\n{name}\(\) \{{.*?\n\}}\n", t, re.S).group(0)
        ok("oned(), canon(), lower() and in_study() verbatim from s10_v510_run.sh (the guards as s10's, case ignored)",
           all(fn(t10, f) == fn(text, f) for f in ("oned", "canon", "in_study"))
           and re.search(r"\nlower\(\).*\n", t10).group(0) == re.search(r"\nlower\(\).*\n", text).group(0))
        for a in S.ARMS:
            w = T10.expected("X", "H", 1120, a, "o").split()
            ok(f"{a}'s command = v5.10's {a} command with the rules wflat:0.02 mix:log:0 added (the same tokens otherwise)",
               sorted(w + ["wflat:0.02", "mix:log:0"]) == sorted(expected("X", "H", 1120, a, "o").split()))
    ok("defaults: 5 workers, the study's seeds 1120-1122, all eight settings, the two arms, the study folder, the W = 0.25 tuned "
       "file; the launcher says W = 0.02 is in the same runs (no paired configurations)",
       "WORKERS=${BRPC_V511_WORKERS:-5}" in text and "SEEDS=${BRPC_V511_SEEDS:-1120 1121 1122}" in text
       and "PARTS=${BRPC_V511_PARTS:-$ONED_PARTS}" in text and f"STUDY={S.DIR}" in text and f"TUNED25={TUNED25}" in text
       and f'ARMS="{" ".join(S.ARMS)}"' in text and "carried by the SAME runs (no paired configurations)" in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        g = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                       "-c", "commit.gpgsign=false", *a], capture_output=True, text=True)
        g("init", "-q")
        g("commit", "-q", "--allow-empty", "-m", "sandbox")
        head = g("rev-parse", "HEAD").stdout.strip()
        out, log = root / S.DIR, root / "figs/recall/logs/s11_v511_run.log"
        names = S.runs()
        rc = go(fail="P_s1121_l0k0.json", BRPC_V511_PARTS="P H_nr10", BRPC_V511_WORKERS="2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (p, _, _), n in names.items() if p in ("P", "H_nr10")}
        ok("BRPC_V511_PARTS: the runs of those parts (12); a failed run is logged MISSING and gives exit code 1", rc == 1
           and want - got == {"P_s1121_l0k0"} and got < want and len(want) == 12
           and "DONE P_s1121_l0k0 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "H_nr10_s1120_l1k0.json").stat().st_mtime_ns
        rc = go(BRPC_V511_WORKERS="3").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all parts: the 48 runs of the specification, finished ones skipped, exit code 0, no .part left; the START line with "
           "the commit and the arms", rc == 0 and set(got) == set(names.values()) and len(got) == 48
           and (out / "H_nr10_s1120_l1k0.json").stat().st_mtime_ns == keep and L.count("DONE P_s1121_l0k0") == 2
           and "runs 48 " in L and "workers 3" in L and f"arms {' '.join(S.ARMS)}" in L and not list(out.glob("*.part"))
           and "DEVELOPMENT" not in L and "ALLDONE" in L and len(head) == 40 and L.count(f"commit {head} dirty 0 runs") == 2, head)
        bad = [n for (p, s, a), n in names.items() if got[n].strip() != expected(n, p, s, a, S.DIR)]
        ok("... each with its setting, seed and arm (lam, kappa, s2), the W = 0.25 tuned file, the rules flat original wflat:0.02 "
           "mix:log:0, horizon 6 and the v5.2 options", not bad, " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V511_SEEDS="999", BRPC_V511_OUT=str(dev), BRPC_V511_PARTS="H_nr10 H", BRPC_V511_WORKERS="1").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,))
        want = {n for (p, _, _), n in dn.items() if p in ("H_nr10", "H")}
        dl = (dev / "s11_v511_run.log").read_text()
        ok("development set: BRPC_V511_SEEDS and _OUT; its log in the folder, marked DEVELOPMENT; the longest settings first, "
           "then seeds, then arms", rc == 0 and set(got) == want
           and all(got[n].strip() == expected(n, p, s, a, str(dev)) for (p, s, a), n in dn.items() if n in want)
           and f"DEVELOPMENT seeds 999 out {dev}" in dl and log.read_text().count("START") == 2
           and re.findall(r"^DONE (\S+) rc=0", dl, re.M) == [f"{p}_s999_{a}" for p in ("H", "H_nr10") for a in S.ARMS])
        dv = dict(BRPC_V511_SEEDS="999", BRPC_V511_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V511_PARTS="H"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and dl == (dev / "s11_v511_run.log").read_text() and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V511_PARTS="H A3"), "A3"), (dict(dv, BRPC_V511_SEEDS="99x"), "99x"),
                       (dict(BRPC_V511_WORKERS="x"), "BRPC_V511_WORKERS x"), (dict(BRPC_V511_WORKERS="0"), "BRPC_V511_WORKERS 0")):
            ok(f"an unknown part, a seed that is not a number (development) or workers not >= 1 ({w}): nothing started",
               nothing(env, w, "Nothing started"))
        for k in dv:
            ok(f"development overrides incomplete ({k} only): refused, nothing started",
               nothing({k: dv[k]}, "BRPC_V511_SEEDS and BRPC_V511_OUT together"))
        for sd in ("1120", "999 1121", "01122"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V511_SEEDS=sd), "may not use the study seeds"))
        r = go(**dict(dv, BRPC_V511_SEEDS="1119 1123", BRPC_V511_OUT=str(root / "dev3"), BRPC_V511_PARTS="H"))
        ok("... 1119 and 1123 are not study seeds: that development run goes ahead",
           r.returncode == 0 and len(list((root / "dev3").glob("*.json"))) == 4)
        (root / "lnk").symlink_to(root / "figs/recall/s11")
        fl = "/System/Volumes/Data" + os.path.realpath(root / S.DIR)
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s11/../s11//v5.11", str(root / S.DIR), S.DIR + "/dev", "lnk/v5.11",
                  "figs/recall/s11/V5.11", "FIGS/recall/s11/v5.11", "figs/Recall/S11/v5.11/Dev", "LNK/V5.11",
                  *((fl,) if os.path.isdir(fl) else ())):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V511_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V511_OUT="figs/recall/s11/v5.11-dev", BRPC_V511_PARTS="H"))
        ok("... a folder beside it (figs/recall/s11/v5.11-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and len(list((root / "figs/recall/s11/v5.11-dev").glob("*.json"))) == 2)
        with tempfile.TemporaryDirectory() as td2:     # a fresh copy: the study folder (and figs/recall/s11) not there yet
            r2 = Path(td2)
            go2 = T3.sandbox(r2, LAUNCHER)
            for o in ("figs/recall/s11/V5.11", "FIGS/RECALL/S11/V5.11/dev", "figs/recall/S11/v5.11"):
                r = go2(**dict(dv, BRPC_V511_OUT=o, BRPC_V511_PARTS="H"))
                ok(f"no study folder yet: a development run into {o} (the same folder on a volume that ignores case) refused, "
                   "nothing started", r.returncode == 1 and "may not write to the study folder" in r.stderr
                   and not (r2 / "figs/recall/s11").exists() and not (root / "dev2").exists())
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (summarize_v511.precheck): its stderr shown, nothing started",
           nothing({}, "precheck said no", "the precheck failed", "Nothing started"))
    ok("summarize_v511.precheck passes here (tuned file, v5.10's arms and their options, lambda_0, the four rules)", S.precheck() is None)
    keep_arms, keep_rules = {a: dict(x) for a, x in S.ARMS.items()}, S.LAUNCH_RULES
    try:
        S.ARMS["l0k0"]["kappa"] = "cov-len:4"
        r1 = refused(S.precheck, "the arms l0k0 l1k0 are not v5.10's")
        S.ARMS["l0k0"].update(keep_arms["l0k0"])
        S.LAUNCH_RULES = ("flat", "original", "mix:log:0", "wflat:0.02")
        r2 = refused(S.precheck, "parse to")
        S.LAUNCH_RULES = ("flat", "original", "wflat:0.02", "mix:log:0.5")
        r3 = refused(S.precheck, "parse to")
    finally:
        S.ARMS.clear()
        S.ARMS.update(keep_arms)
        S.LAUNCH_RULES = keep_rules
    ok("... and refuses an arm that is not v5.10's, the rules in another order, or mix with a share", r1 and r2 and r3)


# ------------------------------------------------------------------------------------------------ the smoke
def t_smoke():
    """The launcher's development runs of seed 999 (folder BRPC_V511_SMOKE): they pass the summary's checks; the veto equals v5.8's
    own code and the hand rule on every record; every interval and measure of the summary is the one by loops over the raw
    records."""
    d = os.environ.get("BRPC_V511_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V511_SMOKE to a folder of the launcher's runs of seed 999")
        return
    t0 = time.perf_counter()
    X, Xm = S.load(d, (999,))
    names = S.runs((999,))
    J = {key: json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8")) for key, n in names.items()}
    Q = {a: {(k, 999): queries(J[k, 999, a]) for k in S.SET1} for a in S.ARMS}
    bad, nb, nh = [], 0, 0
    for (k, s, a), js in J.items():
        bad += [f"{a} {k} v58: {z}" for z in against_v58(js)]
        q8 = v58_run(js)
        nb, nh = nb + int(q8.borrow.sum()), nh + int(q8.H.sum())
        r = X[a][k][s]
        bad += [f"{a} {k} {i} {c}" for i, z in enumerate(Q[a][k, s]) for c in S.CELLS if (r.lo[c][i], r.hi[c][i]) != z["iv"][c]]
        bad += [f"{a} {k} state" for _ in [0] if r.state.tolist() != [z["state"] for z in Q[a][k, s]]]
    M, M1, R, VR, SB, DC = S.summarize(X, Xm)
    for a in S.ARMS:
        bad += [f"{a} {z}" for z in same_measures(M[a], Q[a], (999,))]
    n = sum(len(z) for z in Q["l0k0"].values())
    ok(f"smoke runs ({d}): pass every check; the veto = v5.8's own code (summarize_v58.queries_1d + read_1d) on all 16 records "
       f"({nb} borrows of {nh} H); their {n} interval queries per arm: intervals, states and every measure by loops", not bad,
       "; ".join(bad[:3]) + f" ({time.perf_counter() - t0:.0f} s)")
    md = S.tables(M, M1, R, VR, SB, DC, "smoke", 16, (999,))
    P = R["arms"]["l0k0"]
    e1 = {a: (SB[a]["all"]["first"]["early"]["net"], SB[a]["all"]["first"]["early"]["ew"]) for a in S.ARMS}
    ok(f"... Amendment 1 on the smoke: l0k0 blocks {P['d2']['blocked']} of {P['d2']['rev_queries']} early revisits (the table and "
       f"the note say a pass would be preservation by identical decisions); l1k0 blocks {R['arms']['l1k0']['d2']['blocked']}; "
       f"first-visit early veto - fixed pooled / equally weighted: l0k0 {e1['l0k0'][0]:+.4f} / {e1['l0k0'][1]:+.4f}, l1k0 "
       f"{e1['l1k0'][0]:+.4f} / {e1['l1k0'][1]:+.4f}; one seed of one generator",
       P["d2"]["identical"] and P["d2"]["blocked"] == 0 and P["d2"]["note"] in md and "| 0 of 840 (840 H) |" in md
       and "Screening evidence: one seed of one generator." in md and "three seeds" not in md and e1["l1k0"][0] < 0 < e1["l1k0"][1])
    ok(f"... readings on the smoke (one seed: every two-seed condition fails by construction): l0k0 first n = 1 score flat "
       f"{f4(P['d1']['S_flat'])} / fixed {f4(P['d1']['S_fixed'])} / veto {f4(P['d1']['S_veto'])}, veto coverage "
       f"{f4(P['d1']['cov'][V_])}; tables whole", not T10.md_rows(md) and not P["r1"][2]["met"], str(T10.md_rows(md)[:2]))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_veto, t_readings, t_summary, t_launcher, t_real, t_v58, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
