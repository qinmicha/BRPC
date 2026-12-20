"""Summary of the v5.3 diagnostic: row redraws, synthetic responses, calibration (specification docs/notes/v53_spec.md with
its amendments 1-11, binding).  Run from the repository root:

    python -m calib.recall.summarize_v53 [--dir figs/recall/s03/v5.3] [--out FOLDER, default --dir]

Input: the 213 JSONs of figs/recall/logs/s03_v53_run.sh, <arm>_s<seed>_k<K>.json (A0: A0_s<seed>.json).  Stops if one is
missing, is not the run of its name with the settings of v5.2 (check), lacks a query, an entrance law or a value that its
stream's design has, or holds an impossible value (contents), or repeats another run of its arm.  Prints and writes
<out>/tables.md; <out>/summary.json has every number, also per seed.

Definitions (early = n <= 3; queries with history, as v5.2; minutes):
  D            early revisit MAE(rule) - early revisit MAE(flat) of one run (one split); |D| < 1e-9 counts as 0.
  first ratio  early first-visit MAE(rule) / MAE(flat), both averaged over the splits first.
  over seeds   mean over a seed's splits first, then over the 3 seeds: 95% t interval, exact two-sided sign-flip p (at least
               0.25).  Over splits (descriptive): share with D > 0, quantiles, sd: pooled over all splits, and within seed (root
               of the mean over the seeds of the variance of a seed's splits).  The splits are redraws of the same 1200 rows,
               not independent data.
  coverage     share of laws whose 95% equal-tailed interval holds the truth; mean PIT (0.5 if calibrated); both per split,
               then per seed, then over the seeds.  Posteriors: all n <= 6, both visits, unless said otherwise.
  theta* < 30  without the level 30 min: it is the upper edge of the prior box [1, 30], which an equal-tailed interval of a
               law inside the box cannot hold (coverage 0, PIT 1 by construction).
Readings Q1-Q4: the functions q1, q1_source, q2, q3, q4, on the numbers printed beside them (original's D, seed means).
Every limit has the tolerance TOL = 1e-9, as the ties of D: "> 0" is > TOL, "<= x" is <= x + TOL, ">= x" is >= x - TOL, "< x"
is < x - TOL, so that the rounding of a mean does not decide a reading.  NOTES: one line printed under Q1's source, Q2, Q3.
  Q1  from A3; "structural" and "not structural" only where A0 (today's split) has D > 0 in all three seeds.  Source at 5 min:
      what is left of A0's D at 5 min when the history (A1, r1) or the revisit (A2, r2) is redrawn.  Without a role: the split
      sds, and A0's rank in D among the 10 A3 splits of its seed (1 = the largest, 11 = the smallest).
  Q2  read unless A3's mean D is <= 0; at a level only where its own A3 seeds are all > 0.  Away from 5 min A4 differs from A3
      in the noise too (0.10 against the residual sd of the real rows, printed), so also over all levels.
  Q3  per law, on theta* < 30; the numbers over all six levels stand beside it without a verdict.
  Q4  counts five conditions: (a') in A3, A5, A7; (b') the gain in A3 (it contains D <= 0) and in A5.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import numpy as np

from . import dim_borrow as B
from . import dim_screen as D
from .dim_real import REPLAY_CHUNKS, lag1, replay_order
from .summarize_v52 import EARLY, FIRST_TOL, GAIN, agg, f2, f4, table, untie

VERSION = "v5.3 summary"
DIR = "figs/recall/s03/v5.3"
ARMS = {"A0": ("plant1-replay", 20, "orig", "real"), "A1": ("plant1-replay", 20, "hist", "real"),
        "A2": ("plant1-replay", 20, "rev", "real"), "A3": ("plant1-replay", 20, "both", "real"),
        "A4": ("plant1-replay", 20, "both", "emu"), "A5": ("plant1-replay", 4, "both", "real"),
        "A6": ("plant1-replay", 4, "both", "emu"), "A7": ("plant1", 4, "both", "real")}
SEEDS, SPLITS = (1040, 1041, 1042), 10
RULES = ("original", "flat", "wflat:0.1", "wflat:0.25", "wflat:0.5", "sgate:8", "oracle-switch")
LEVELS = (5, 10, 15, 20, 25, 30)                # minutes, by regime label
HORIZON = 6                                     # queries n = 1..6 of a segment
V = "floor|none"                                # the variant: s2 = floor, no coverage exponent
SETTINGS = dict(tuned="figs/recall/s02/v4o/tuned_v4o.json", alt="e0.45", sigma_eps=0.2, eps=0.45, beta=1.0, m=6, q=0.05, h=0.02,
                wflat=0.02)                     # the settings block of every v5.2 and v5.3 run
TOL = 1e-9                                      # of every limit of the readings (module text)
EDGE = 30                                       # the level at the edge of the prior box
QS = (0.05, 0.25, 0.5, 0.75, 0.95)
LOW, HIGH = 0.85, 0.90                          # Q3
Q3_LAWS = ("entrance", "flat", "original")
Q4_RULES = ("wflat:0.1", "wflat:0.25", "sgate:8")
SCOPES = {"theta* < 30": lambda lev: lev != EDGE, "all six levels": lambda lev: lev > 0}      # Q3 is read on the first
NOTES = dict(source="which redraw reduces the excess more, not an exclusive cause",
             Q2="A4 [SYNTHETIC RESPONSE] removes the emulator error AND replaces the residual distribution (sd 0.10, independent); a vanished excess is "
                "consistent with mismatch, it does not prove it as the only cause",
             Q3="coverage mixes bias and over-concentration; the inference model (moving theta, estimated s2) is approximate even "
                "under emu")
POS = {**{str(i): (i, i) for i in range(7)}, "7-19": (7, 19), "20-44": (20, 44)}      # entrance positions of the tables
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v53: {msg}")


# ------------------------------------------------------------------------------------------------------------ loading
def runs() -> Dict[tuple, str]:
    """{(arm, seed, K): file name without .json} of the specification's runs (A0: K = None)."""
    return {(a, s, k): f"{a}_s{s}" + ("" if k is None else f"_k{k:02d}") for a in ARMS for s in SEEDS
            for k in ((None,) if a == "A0" else range(SPLITS * (s - SEEDS[0]), SPLITS * (s - SEEDS[0]) + SPLITS))}


def design(arm: str, seed: int) -> SimpleNamespace:
    """What the stream of an arm holds, from its plan alone (dim_real.make_real_stream), not from a record: labels, the
    regime of each segment; queries, (segment, n, visit) for n = 1..HORIZON in every segment after the first (which has no
    history); laws, (segment, regime, position) of each entrance batch with m batches left in its segment, the last segment
    (never closed) apart.  The numbers of both are the same for every seed and split of an arm."""
    p, b = ARMS[arm][:2]
    ch = REPLAY_CHUNKS[b] if p != "plant1" else [(0, 200)]
    plan = [(r, ch[c][1] // b) for r, c in (replay_order(seed, len(LEVELS), len(ch)) if p != "plant1" else
                                            [(r, 0) for r in range(len(LEVELS))])]
    lab = [r for r, _ in plan]
    return SimpleNamespace(
        labels=lab, queries=[(g, n, "rev" if r in lab[:g] else "first") for g, (r, L) in enumerate(plan) if g
                             for n in range(1, min(HORIZON, L) + 1)],
        laws=[(g, r, i) for g, (r, L) in enumerate(plan[:-1]) for i in range(L - SETTINGS["m"] + 1)])


def check(rec: dict, arm: str, seed: int, K) -> list:
    """How a record's description differs from the run (arm, seed, K) of the specification."""
    p, b, split, resp = ARMS[arm]
    i, bo = rec.get("real_info", {}), rec.get("borrow", {})
    got = dict(stream=rec.get("case", {}), seed=rec.get("seed"), split=i.get("row_split", "orig"), K=i.get("split_id"),
               response=i.get("response", "real"), synthetic=i.get("synthetic_response", False), label=rec.get("label"),
               version=(rec.get("version"), bo.get("version")), rules=bo.get("rules"),
               calib=sorted(bo.get("calib", {}).get("res", {}).get(V, {})), horizon=rec.get("horizon"),
               M=(rec.get("M"), rec.get("M_query")), n_eval=(rec.get("eval"), rec.get("n_eval")), kappa=rec.get("kappa"),
               mc_scale=rec.get("mc_scale", {}).get("mode"),
               variants=[[v.get(k) for k in ("name", "s2", "cov", "kappa")] for v in rec.get("variants", [])],
               settings=rec.get("settings"))
    want = dict(stream=dict(problem=p, batch=b), seed=seed, split=split, K=K, response=resp, synthetic=resp == "emu",
                label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20),
                version=("v4.4 dim screen", "v5.2 borrow"), rules=list(RULES), calib=sorted(B.CALIB_RULES), horizon=HORIZON,
                M=(1024, 1024), n_eval=("sobol", 64), kappa=4.0, mc_scale="auto", variants=[[V, "floor", "none", 4.0]],
                settings=SETTINGS)
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def contents(rec: dict, arm: str, seed: int) -> list:
    """What a record lacks of its stream's design, and its impossible values (named without the values)."""
    w, bo, Q, c = design(arm, seed), rec["borrow"], rec["queries"], rec["borrow"]["calib"]
    nq, nl, th = len(w.queries), len(w.laws), lambda regs: [float(LEVELS[r]) for r in regs]
    bad = []

    def same(name, got, want):
        n = sorted({len(x) for x in got})
        if n != [len(want)]:
            bad.append(f"{name}: {' / '.join(map(str, n))} (expected {len(want)})")
        elif list(zip(*got)) != want:
            bad.append(f"{name}: not those of the stream's design")

    def values(name, x, n, law):
        x = {k: np.array(x.get(k, []), float) for k in (B.CALIB_KEYS if law else ("mae",))}
        if any(len(v) != n for v in x.values()):
            bad.append(f"{name}: {' / '.join(str(len(v)) for v in x.values())} values (expected {n})")
        elif not all(np.isfinite(v).all() for v in x.values()):
            bad.append(f"{name}: missing or non-finite values")
        elif (x["mae"] < 0).any() if not law else not (
                np.isin(x["cov"], (0, 1)).all() and (x["q025"] <= x["q975"]).all() and (x["sd"] >= 0).all()
                and ((x["pit"] >= 0) & (x["pit"] <= 1)).all()):
            bad.append(f"{name}: impossible values")
    same("segments", [rec["real_info"]["labels"]], [(r,) for r in w.labels])
    same("queries", [Q[k] for k in ("seg", "n", "visit")], w.queries)
    same("entrance laws", [c["laws"][k] for k in ("seg", "reg", "pos")], w.laws)
    same("true thetas of the queries", [c["theta"]], [(t,) for t in th(w.labels[g] for g, _, _ in w.queries)])
    same("true thetas of the entrance laws", [c["laws"]["theta"]], [(t,) for t in th(r for _, r, _ in w.laws)])
    for r in RULES:
        values(f"errors of {r}", bo["res"][V].get(r, {}), nq, False)
    for r in B.CALIB_RULES:
        values(f"posteriors of {r}", c["res"][V][r], nq, True)
    values("entrance laws", c["entrance"].get(V, {}), nl, True)
    return bad


def read(rec: dict) -> SimpleNamespace:
    """The arrays of a checked record: per query n, rev, lev, err and cal[rule] = (cov, pit); ent: the entrance laws."""
    b, Q = rec["borrow"], rec["queries"]
    c, lab = b["calib"], np.array(LEVELS)[np.array(rec["real_info"]["labels"], int)]
    e, L = {k: np.array(x, float) for k, x in c["entrance"][V].items()}, c["laws"]
    return SimpleNamespace(n=np.array(Q["n"], int), rev=np.array(Q["visit"]) == "rev", lev=lab[np.array(Q["seg"], int)],
                           err={r: np.array(b["res"][V][r]["mae"], float) for r in b["rules"]},
                           cal={r: {k: np.array(x[k], float) for k in ("cov", "pit")} for r, x in c["res"][V].items()},
                           ent=dict(lev=lab[np.array(L["seg"], int)], pos=np.array(L["pos"], int), cov=e["cov"], pit=e["pit"],
                                    sd=e["sd"], bias=e["mean"] - np.array(L["theta"], float)))


def load(d: str) -> Dict[str, Dict[tuple, SimpleNamespace]]:
    """{arm: {(seed, K): read(record)}} of all runs, checked."""
    want = runs()
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out, seen = {a: {} for a in ARMS}, {}
    for (a, s, k), n in want.items():
        rec = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
        bad = check(rec, a, s, k) or contents(rec, a, s)
        if bad:
            _fail(f"{n}.json is not that run: " + "; ".join(bad))
        out[a][(s, k)] = q = read(rec)
        o = seen.setdefault((a, q.err["flat"].tobytes()), n)
        if o != n:
            _fail(f"{o} and {n} are the same stream")
    return out


# ------------------------------------------------------------------------------------------------------------ measures
def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else NAN


def per_seed(v: Dict[tuple, float]) -> Dict[int, float]:
    """{(seed, K): value} -> {seed: mean over its splits} (nan: none has such a query)."""
    return {s: _mean([x for (z, _), x in v.items() if z == s]) for s in sorted({s for s, _ in v})}


def split_mae(q: SimpleNamespace, rule: str, lev, rev: bool) -> float:
    """Early MAE of a rule in one run: revisits or first visits, of one level or (lev "all") of all."""
    return _mean(q.err[rule][(q.n <= EARLY) & (q.rev == rev) & ((lev == "all") | (q.lev == lev))])


def measure(X: Dict[tuple, SimpleNamespace], rule: str, lev="all") -> dict:
    """The measures of a rule over the runs X of an arm (module text)."""
    r, f, a, b = ({k: split_mae(q, x, lev, v) for k, q in X.items()} for v in (True, False) for x in (rule, "flat"))
    d = {k: float(untie(r[k] - f[k])) for k in X}
    g, x = agg(per_seed(d)), np.array([v for v in d.values() if math.isfinite(v)])
    by = {s: [v for (z, _), v in d.items() if z == s] for s in g["v"]}
    a, b = per_seed(a), per_seed(b)
    return dict(rev=_mean(list(per_seed(r).values())), rev_flat=_mean(list(per_seed(f).values())), D=g["mean"],
                D_seeds=g["v"], D_splits=by, t_lo=g["lo"], t_hi=g["hi"], p=g["p"], n_splits=int(x.size),
                share_pos=float((x > 0).mean()) if x.size else NAN, sd=float(x.std(ddof=1)) if x.size > 1 else NAN,
                sd_within=math.sqrt(_mean([np.var(v, ddof=1) if len(v) > 1 else NAN for v in by.values()])),
                q={f"q{100 * u:02.0f}": float(np.quantile(x, u)) if x.size else NAN for u in QS},
                first=_mean(list(a.values())), first_flat=_mean(list(b.values())),
                ratio=_mean(list(a.values())) / _mean(list(b.values())), ratio_seeds={s: a[s] / b[s] for s in a})


def calib_cell(X: Dict[tuple, SimpleNamespace], get) -> dict:
    """get(run) -> (arrays by name, mask): their means per split, per seed, over the seeds; n = laws over all runs."""
    Y = {k: get(q) for k, q in X.items()}
    names = list(next(iter(Y.values()))[0])
    S = {c: per_seed({k: _mean(a[c][m]) for k, (a, m) in Y.items()}) for c in names}
    return dict({c: _mean(list(v.values())) for c, v in S.items()}, seeds=S, n=int(sum(m.sum() for _, m in Y.values())))


def calibration(X: Dict[tuple, SimpleNamespace]) -> dict:
    """level: the entrance laws by level and per scope; position: per scope and position; post: the posteriors per scope,
    rule, visit (all, rev, first) and n (1-6, "early", "all").  Scopes: SCOPES."""
    ent = lambda f: calib_cell(X, lambda q: ({c: q.ent[c] for c in ("cov", "pit", "bias", "sd")}, f(q.ent)))
    post = lambda r, f: calib_cell(X, lambda q: (q.cal[r], f(q)))
    vis = {"all": lambda q: q.n > 0, "rev": lambda q: q.rev, "first": lambda q: ~q.rev}
    ns = {**{str(i): (lambda q, i=i: q.n == i) for i in range(1, 7)}, "early": lambda q: q.n <= EARLY,
          "all": lambda q: q.n > 0}
    return dict(level={**{str(v): ent(lambda e, v=v: e["lev"] == v) for v in LEVELS},
                       **{k: ent(lambda e, g=g: g(e["lev"])) for k, g in SCOPES.items()}},
                position={k: {i: ent(lambda e, a=a, b=b, g=g: g(e["lev"]) & (e["pos"] >= a) & (e["pos"] <= b))
                              for i, (a, b) in POS.items()} for k, g in SCOPES.items()},
                post={k: {r: {v: {n: post(r, lambda q, g=g, f=f, h=h: g(q.lev) & f(q) & h(q)) for n, h in ns.items()}
                              for v, f in vis.items()} for r in B.CALIB_RULES} for k, g in SCOPES.items()})


# ------------------------------------------------------------------------------------------------------------ readings
def le(x, lim) -> bool:
    """x <= lim to rounding (TOL); gt is its opposite, ge and lt the mirror images.  All false for nan."""
    return bool(x <= lim + TOL)


def gt(x, lim) -> bool:
    return bool(x > lim + TOL)


def ge(x, lim) -> bool:
    return bool(x >= lim - TOL)


def lt(x, lim) -> bool:
    return bool(x < lim - TOL)


def pos(d: Dict[int, float]) -> bool:
    """D > 0 in every seed."""
    return all(gt(x, 0.0) for x in d.values())


def q1(d3: Dict[int, float], d0: Dict[int, float]) -> dict:
    """The seed means of D(original) over all levels in A3 and in A0.  a3: the reading of A3 alone (Q2 asks for it)."""
    m = float(np.mean(list(d3.values())))
    a3 = "not structural" if le(m, 0.0) else "structural" if pos(d3) else "undecided"
    return dict(D=m, D_seeds=d3, A0_seeds=d0, a3=a3, verdict=a3 if a3 == "undecided" or pos(d0)
                else "the failure does not reproduce on these seeds")


def q1_source(d0: Dict[int, float], d1: Dict[int, float], d2: Dict[int, float]) -> dict:
    """The seed means of D(original) at 5 min in A0, A1 (history redrawn) and A2 (revisit redrawn)."""
    e0, e1, e2 = (_mean(list(d.values())) for d in (d0, d1, d2))
    out = dict(E0=e0, E0_seeds=d0, A1=e1, A2=e2, r1=NAN, r2=NAN, verdict="not readable")
    if pos(d0):
        r1, r2 = e1 / e0, e2 / e0
        out.update(r1=r1, r2=r2, verdict="history driven" if le(r1, 1 / 3) and ge(r2, 1 / 3 + r1) else
                   "revisit driven" if le(r2, 1 / 3) and ge(r1, 1 / 3 + r2) else "both / undecided")
    return out


def q2(d4: Dict[int, float], read_it: bool) -> dict:
    """d4: the seed means of D(original) in A4; read_it: the reading's condition on A3."""
    m = float(np.mean(list(d4.values())))
    return dict(D=m, D_seeds=d4, verdict="not read" if not read_it else "the emulator's mismatch" if le(m, 0.0) else
                "the method itself" if pos(d4) else "undecided")


def q3(c3: float, c4: float) -> str:
    """Coverage of a law in A3 and in A4."""
    return ("neither" if not lt(c3, LOW) else "mismatch makes the laws overconfident" if ge(c4, HIGH) else
            "the likelihood / smoother is overconfident even when well specified" if lt(c4, LOW) else "undecided")


def q4(M: dict) -> dict:
    """M[arm][rule] = measure(...) over all levels.  Per rule the five conditions: [name, value, limit, met]."""
    C = {}
    for r in Q4_RULES:
        c = [[f"(a') {a} first ratio", M[a][r]["ratio"], FIRST_TOL, le(M[a][r]["ratio"], FIRST_TOL)]
             for a in ("A3", "A5", "A7")]
        for a in ("A3", "A5"):
            need = GAIN * max(0.0, -M[a]["original"]["D"])
            c.append([f"(b') {a} flat - rule", -M[a][r]["D"], need, ge(-M[a][r]["D"], need)])
        C[r] = dict(conditions=c, met=sum(bool(x[3]) for x in c), a=all(x[3] for x in c[:3]), b=all(x[3] for x in c[3:]))
    return dict(rules=C, verdict="wflat:0.25" if C["wflat:0.25"]["met"] > C["wflat:0.1"]["met"] else "wflat:0.1")


def readings(M: dict, C: dict) -> dict:
    """Every fixed reading.  M[arm][rule][level or "all"] = measure(...), C[arm] = calibration(...)."""
    o = {a: M[a]["original"] for a in M}
    seeds = lambda a, v="all": o[a][v]["D_seeds"]
    r1 = q1(seeds("A3"), seeds("A0"))
    r1["A0_rank"] = {s: 1 + sum(gt(x, d) for x in o["A3"]["all"]["D_splits"][s]) for s, d in seeds("A0").items()}
    r1["source"] = dict(q1_source(*(seeds(a, 5) for a in ("A0", "A1", "A2"))),
                        sd={a: {k: o[a][5][k] for k in ("sd", "sd_within")} for a in ("A1", "A2")})
    r2 = {"all": q2(seeds("A4"), r1["a3"] != "not structural")}
    for v in LEVELS:
        r2[v] = dict(q2(seeds("A4", v), pos(seeds("A3", v))), A3_seeds=seeds("A3", v))
    r3 = {}
    for s in SCOPES:
        cov = lambda a, w: (C[a]["level"][s] if w == "entrance" else C[a]["post"][s][w]["all"]["all"])["cov"]
        r3[s] = {w: dict(A3=cov("A3", w), A4=cov("A4", w)) for w in Q3_LAWS}
    for y in r3["theta* < 30"].values():
        y["verdict"] = q3(y["A3"], y["A4"])
    return dict(Q1=r1, Q2=r2, Q3=r3, Q4=q4({a: {r: M[a][r]["all"] for r in M[a]} for a in M}))


# ------------------------------------------------------------------------------------------------------------ output
def sg(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:+.4f}"


def sgs(v: dict) -> str:
    return ", ".join(sg(x) for x in v.values())


def tag(a: str) -> str:
    return a + " [SYNTHETIC RESPONSE]" * (ARMS[a][3] == "emu")


def title(a: str) -> str:
    p, b, split, resp = ARMS[a]
    return f"{tag(a)}: {p}{' [SEMI-SYNTHETIC]' * (p != 'plant1')}, {b} rows, {split}, {resp}"


def tables(M: dict, C: dict, R: dict, L: dict) -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.3 diagnostic: row redraws and calibration", "",
          f"{len(runs())} runs, stream seeds {', '.join(map(str, SEEDS))}, {SPLITS} splits each (A0: none). Specification "
          "docs/notes/v53_spec.md; definitions calib/recall/summarize_v53.py. Screening evidence on one physical data set.",
          "", "## Readings", ""]
    x, y = R["Q1"], R["Q1"]["source"]
    md += [f"- Q1: **{x['verdict']}**. Mean D of original in A3 {sg(x['D'])} (seeds {sgs(x['D_seeds'])}); A0 seeds "
           f"{sgs(x['A0_seeds'])}. A0's rank in D among the {SPLITS} A3 splits of its seed (1 = largest, {SPLITS + 1} = "
           f"smallest): {', '.join(map(str, x['A0_rank'].values()))}.",
           f"- Q1, source at 5 min: **{y['verdict']}**. E0 = D in A0 {sg(y['E0'])} (seeds {sgs(y['E0_seeds'])}); r1 = D in A1 / "
           f"E0 = {sg(y['A1'])} / E0 = {f2(y['r1'])}; r2 = D in A2 / E0 = {sg(y['A2'])} / E0 = {f2(y['r2'])}. Without a role, "
           "split sd pooled / within seed: " + ", ".join(f"{a} {f4(v['sd'])} / {f4(v['sd_within'])}" for a, v in y["sd"].items())
           + ".", f"- Q1, source, note: {NOTES['source']}."]
    res = {v: f"{L[str(v)]['residual_sd']:.3f}" for v in LEVELS}
    for k, x in R["Q2"].items():
        md.append(f"- Q2, {'all levels' if k == 'all' else f'{k} min'}: **{x['verdict']}**. Mean D of original in {tag('A4')} "
                  f"{sg(x['D'])} (seeds {sgs(x['D_seeds'])})" + (f"; A3 seeds {sgs(x['A3_seeds'])}." if k != "all" else ".")
                  + ("" if k == 5 else " Not a pure mismatch contrast: noise sd 0.10 in A4, residual sd of the real rows "
                     + (", ".join(res.values()) + " at 5 ... 30 min." if k == "all" else f"{res[k]}.")))
    md += [f"- Q2, note: {NOTES['Q2']}."]
    x, y = (R["Q3"][k] for k in SCOPES)
    md += [f"- Q3, theta* < 30, coverage A3 / {tag('A4')}: " + "; ".join(
               f"{w} {f4(v['A3'])} / {f4(v['A4'])}: **{v['verdict']}**" for w, v in x.items()) + ".",
           "- Q3, all six levels, no reading (30 min is the edge of the prior box): " + "; ".join(
               f"{w} {f4(v['A3'])} / {f4(v['A4'])}" for w, v in y.items()) + ".", f"- Q3, note: {NOTES['Q3']}."]
    x = R["Q4"]
    md += [f"- Q4: **{x['verdict']}**. Conditions met: " + ", ".join(
        f"{r} {y['met']} of 5 ((a') {yn[y['a']]}, (b') {yn[y['b']]})" for r, y in x["rules"].items()) + "."]
    md += table(["Q4 condition", "limit"] + list(Q4_RULES),
                [[c[0], ("<= " if i < 3 else ">= ") + f4(c[2])]
                 + [f"{f4(x['rules'][r]['conditions'][i][1])} {yn[bool(x['rules'][r]['conditions'][i][3])]}"
                 for r in Q4_RULES] for i, c in enumerate(x["rules"][Q4_RULES[0]]["conditions"])])
    md += ["## Measures (early, n <= 3)", "",
           "D = revisit MAE(rule) - MAE(flat): mean over the seeds [95% t interval] sign-flip p "
           "(seed means); over the splits: share D > 0, sd, quantiles 5 / 50 / 95%. first ratio: MAE(rule) / MAE(flat) (per seed)."]
    head = ["level", "rule", "rev MAE", "flat", "D", "share D > 0", "split sd pooled / within seed", "q05 / q50 / q95",
            "first ratio"]
    for a in ARMS:
        rows = []
        for v in ("all",) + LEVELS:
            for r in [r for r in RULES if r != "flat"]:
                m = M[a][r][v]
                d = "-" if not m["n_splits"] else (
                    f"{sg(m['D'])} [{sg(m['t_lo'])}, {sg(m['t_hi'])}] p={f2(m['p'])} ({sgs(m['D_seeds'])})")
                rows.append([str(v), r + "*" * (r == "oracle-switch"), f4(m["rev"]), f4(m["rev_flat"]), d,
                             f2(m["share_pos"]), f"{f4(m['sd'])} / {f4(m['sd_within'])}",
                             " / ".join(sg(m["q"][k]) for k in ("q05", "q50", "q95")),
                             f"{f4(m['ratio'])} ({', '.join(f4(y) for y in m['ratio_seeds'].values())})"])
        md += ["", f"### {title(a)} ({len(SEEDS) * (1 if a == 'A0' else SPLITS)} runs; * ORACLE)"] + table(head, rows)
    cp = lambda c: "-" if not c["n"] else f"{f2(c['cov'])} / {f2(c['pit'])}"
    md += ["## Calibration: coverage of the 95% interval / mean PIT", "", "### Entrance laws by level", "",
           "Then mean of (law mean - theta*) / mean sd, minutes."]
    lv = list(C["A0"]["level"])
    md += table(["arm"] + [f"{k} min" if k.isdigit() else k for k in lv],
                [[title(a)] + [cp(c) + (f" ({sg(c['bias'])} / {f4(c['sd'])})" if c["n"] else "")
                               for c in C[a]["level"].values()] for a in ARMS])
    note = {"theta* < 30": "theta* < 30", "all six levels": "all six levels, 30 min (coverage 0 by construction) included"}
    for k in SCOPES:
        md += [f"### Entrance laws by position of the entrance batch in its segment: {note[k]}"]
        md += table(["arm"] + list(POS), [[tag(a)] + [cp(c) for c in C[a]["position"][k].values()] for a in ARMS])
    ns = list(C["A0"]["post"]["theta* < 30"]["flat"]["all"])
    for k in SCOPES:
        md += [f"### Posteriors after batch t, by rule, visit and n: {note[k]}"]
        md += table(["arm", "rule", "visits"] + [f"n = {n}" if n.isdigit() else {"early": "n <= 3", "all": "all n"}[n] for n in ns],
                    [[tag(a), r, v] + [cp(c) for c in x.values()]
                     for a in ARMS for r, y in C[a]["post"][k].items() for v, x in y.items() if x["all"]["n"]])
    md += ["## Lag-1 autocorrelation within the levels, original row order (a check, not a gate; +-0.14 = 1.96 / sqrt(200))", "",
           "residual = y_s - y_sim(x, theta*)."]
    md += table(["level"] + list(L["5"]), [[k] + [f"{x:+.3f}" for x in v.values()] for k, v in L.items()])
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 213 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    a = ap.parse_args(argv)
    X = load(a.dir)
    M = {k: {r: {v: measure(X[k], r, v) for v in ("all",) + LEVELS} for r in RULES} for k in ARMS}
    C = {k: calibration(X[k]) for k in ARMS}
    R, L = readings(M, C), lag1()
    md, out = tables(M, C, R, L), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, arms={k: title(k) for k in ARMS}, seeds=SEEDS,
                                                        readings=R, measures=M, calibration=C, lag1=L))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
