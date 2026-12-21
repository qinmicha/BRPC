"""Summary of v5.5, the cross-fitted theta-dependent emulator correction (PlantSim; specification docs/notes/v55_spec.md, binding).
Run from the repository root:

    python -m calib.recall.summarize_v55 [--dir figs/recall/s05/v5.5] [--out FOLDER, default --dir]

Input: the 900 JSONs of figs/recall/logs/s05_v55_run.sh, <arm>_s<seed>_k<K>_<version>.json: arms B3-B7 (ARMS), stream seeds
1050-1052 with the split ids K = 100 + 10 (seed - 1050) + j, j = 0..9 (calibration block j = K mod 10), versions V0 V15 V20 V25
V30 Vall of --emu_corr.  Stops, naming the run, if one is missing or
  settings      is not the run of its name with the settings of v5.3 (stream, rows per batch, response, split id, seed, label,
                rules, calibration record, particles, horizon, variant, the settings block; --row_split v55; its version of
                --emu_corr; no --emu_intercept),
  layout        lacks a query, a law or a value of its arm's design (labels from the replay order, the chunk layout of the
                specification) or holds an impossible value; or its rows (real_info v55: the calibration block, the
                discarded duplicate id 179, per level the calibration ids and the screening ids in screening order, the row ids
                of the batches in stream order) are not those of the specification, recomputed here from it (geometry,
                stream_rows: default_rng([56, s, l]) of the eligible ids, block j, default_rng([53, K, l]) of the sorted
                screening ids, the chunks),
  correction    holds another version, other levels, other rows than the calibration ids of the version's levels, N other
                than their number, or rbar or a other than recomputed from those rows (to TOL; the residuals of
                dim_real.cal_residuals under the arm's responses, a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0)); V0: no rows,
                a = 0,
  disjointness  screens a calibration row (of any upper level), the correction's rows or the duplicate,
  versions      differs from the V0 run of its arm, seed and split where the correction cannot act (stream number, label,
                real_info apart from emu_corr, the queries with their retrieval, the true-curve distances); with a = 0
                differs from V0 at all, with a != 0 has flat's errors of V0 (not applied); a of the real arms (B3, B5, B7),
                and of the synthetic ones (B4, B6), differs (by more than TOL) between arms of the same seed, split and
                version,
  repeats       another run of its arm and version (flat's errors equal).
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Assembly (one stream, six versions, the same queries and laws): corrected (primary, leave one level out) = at 15, 20, 25,
30 min the queries and entrance laws of V15, V20, V25, V30, at 5 and 10 those of Vall; baseline = V0 at every level;
secondary (within-level holdout, descriptive only, no role in a verdict) = Vall at every level.
Definitions (early = n <= 3; queries with history; minutes; as summarize_v54, on the assembled queries; scopes "all" and
each level):
  MAE, rev, first  early MAE of a rule of one run: all visits, revisits, first visits.  "all" = every level.
  gain         flat - rule of the early revisit MAE of one run.
  first ratio  early first-visit MAE(rule) / MAE(flat), both averaged over the splits and the seeds first.
  calibration  coverage of the 95 % interval, mean PIT, bias (law mean - theta*) and sd of the posteriors after batch t (all n,
               both visits; dim_borrow.CALIB_RULES) and of the entrance laws; "all" = theta* < 30.
  cor, base    the value of a set (corrected, baseline): per run, mean over a seed's splits, then over the 3 seeds.
  change       cor - base; Delta: paired per run, seed means, mean over the seeds, 95 % t interval, sign-flip p.
  a per run    of each version; the same for B3, B5, B7 (real responses) and for B4, B6 (synthetic), checked.
  bias change  per arm and level: predicted = the change of the local projection bias of the run's screened rows, b = g'r /
               g'g (minutes; g = d y_sim / d theta at theta*, central difference STEP = 0.01 min; r = y_s - y_sim(x, theta*)),
               with r - d(theta*) of the version assembled at the level (0 at 5 and 10 min), mean over the runs; realised =
               Delta bias of the posteriors of the primary rule and of the entrance laws.
Readings K1-K7 (docs/notes/v55_spec.md; primary rule wflat:0.25; every limit with the tolerance TOL = 1e-9 of summarize_v53: ">="
is >= x - TOL, "<=" is <= x + TOL; nan fails): kread, the conditions with the numbers they use.  Verdict (verdict): keep the
correction and ask for new PlantSim output if K1-K7 all hold; ask for new PlantSim output (correction not kept) if K1 alone
fails while B3's coverage rises by >= 0.04 (corrected - baseline) and K2-K7 hold; otherwise drop this candidate and defer the
data request.  original, flat, wflat:0.1 and sgate:8 beside, the secondary assembly beside: no role.
--seeds / --ids: a development set (smoke) of other seeds and split ids, every seed with every id; marked as such.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from . import summarize_v54 as S4
from .dim_real import replay_order
from .summarize_v52 import agg, f2, f4, table, untie

VERSION = "v5.5 summary"
DIR = "figs/recall/s05/v5.5"
ARMS = {"B3": ("plant1-replay", 20, "real"), "B4": ("plant1-replay", 20, "emu"), "B5": ("plant1-replay", 4, "real"),
        "B6": ("plant1-replay", 4, "emu"), "B7": ("plant1", 4, "real")}
CHUNKS = {"B3": [(0, 120), (120, 60)], "B4": [(0, 120), (120, 60)], "B5": [(0, 44), (45, 44), (90, 44), (135, 44)],
          "B6": [(0, 44), (45, 44), (90, 44), (135, 44)], "B7": [(0, 180)]}      # (first position, rows) per chunk of a level
SEEDS, SPLITS = (1050, 1051, 1052), 10
VERSIONS = ("V0", "V15", "V20", "V25", "V30", "Vall")
FIT = {"V0": (), "V15": (20, 25, 30), "V20": (15, 25, 30), "V25": (15, 20, 30), "V30": (15, 20, 25), "Vall": (15, 20, 25, 30)}
LEVELS = Z.LEVELS                                        # 5 ... 30 min
PLAN = {"primary": {5: "Vall", 10: "Vall", 15: "V15", 20: "V20", 25: "V25", 30: "V30"},
        "secondary": {lv: "Vall" for lv in LEVELS}, "baseline": {lv: "V0" for lv in LEVELS}}
UPPER = (15, 20, 25, 30)
DROP = 179                                               # row id of t = 180, the duplicate of t = 47 (5 min)
SCOPES = ("all",) + LEVELS
RULES = Z.RULES
PRIMARY = "wflat:0.25"
BESIDE = ("original", "flat", "wflat:0.1", "sgate:8")
ERRS, CAL = S4.ERRS, S4.CAL
LIMITS = dict(K1=0.90, K2=0.5, K3=0.10, K4_cov=0.93, K4_mae=0.02, K5_B5=0.078, K5_B3=0.0, K6=0.02, K7_mae=0.02, K7_cov=-0.05,
              ask_cov=0.04)
STEP = S4.STEP
TOL = Z.TOL
KEEP = "keep the correction; ask for new PlantSim output"
ASK = "ask for new PlantSim output (the correction is not kept: K1 alone fails, B3 coverage rises by >= 0.04)"
DROPPED = "drop this candidate; defer the data request"
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v55: {msg}")


# ------------------------------------------------------------------------------------------------------------ the runs
def split_ids(seed: int, ids=None) -> list:
    """The split ids of a stream seed: the study's K = 100 + 10 (seed - 1050) + j, j = 0..9; ids: a development set."""
    return list(ids) if ids is not None else [100 + SPLITS * (seed - SEEDS[0]) + j for j in range(SPLITS)]


def runs(seeds: Sequence[int] = SEEDS, ids=None) -> Dict[tuple, str]:
    """{(arm, seed, K, version): file name without .json}."""
    return {(a, s, k, v): f"{a}_s{s}_k{k:03d}_{v}" for a in ARMS for s in seeds for k in split_ids(s, ids) for v in VERSIONS}


# ------------------------------------------------------------------------------------------------------------ the specification
def geometry(seed: int, K: int) -> dict:
    """{level (minutes): (calibration ids sorted, screening ids in screening order)} from the specification alone (module text)."""
    j, out = int(K) % 10, {}
    for l, lv in enumerate(LEVELS):
        ids = np.array([r for r in range(200 * l, 200 * l + 200) if r != DROP])
        perm = np.random.default_rng([56, int(seed), l]).permutation(ids)
        if lv in UPPER:
            cal = sorted(int(r) for r in perm[20 * j:20 * j + 20])
            scr = [int(r) for i, r in enumerate(perm) if not 20 * j <= i < 20 * j + 20]
        else:
            cal, scr = [], [int(r) for r in perm[:180]]
        out[lv] = (cal, [int(r) for r in np.random.default_rng([53, int(K), l]).permutation(np.array(sorted(scr)))])
    return out


def plan(arm: str, seed: int) -> list:
    """[(level index, chunk)] of an arm's segments: the replay order of the seed, or the levels in order (plant1)."""
    p, ch = ARMS[arm][0], CHUNKS[arm]
    return [(l, 0) for l in range(len(LEVELS))] if p == "plant1" else replay_order(seed, len(LEVELS), len(ch))


def stream_rows(arm: str, seed: int, K: int, geo=None) -> list:
    """The row ids of the arm's batches in stream order (the chunks of the screening order)."""
    geo = geometry(seed, K) if geo is None else geo
    return [r for l, c in plan(arm, seed) for r in geo[LEVELS[l]][1][CHUNKS[arm][c][0]:CHUNKS[arm][c][0] + CHUNKS[arm][c][1]]]


def design(arm: str, seed: int) -> SimpleNamespace:
    """summarize_v53.design for the v5.5 chunks: labels, queries (segment, n, visit), laws (segment, regime, position)."""
    b = ARMS[arm][1]
    pl = [(l, CHUNKS[arm][c][1] // b) for l, c in plan(arm, seed)]
    lab = [l for l, _ in pl]
    return SimpleNamespace(labels=lab, queries=[(g, n, "rev" if r in lab[:g] else "first") for g, (r, L) in enumerate(pl) if g
                                                for n in range(1, min(Z.HORIZON, L) + 1)],
                           laws=[(g, r, i) for g, (r, L) in enumerate(pl[:-1]) for i in range(L - Z.SETTINGS["m"] + 1)],
                           T=sum(L for _, L in pl))


def a_of(rows, response: str, K: int) -> tuple:
    """(a, rbar) recomputed from calibration rows: rbar = mean residual (dim_real.cal_residuals of the response), a = sign(rbar)
    max(|rbar| - 0.10 / sqrt(N), 0); no rows: (0, None)."""
    if not len(rows):
        return 0.0, None
    rbar = float(R.cal_residuals(response, K)[np.asarray(rows, int)].mean())
    m = abs(rbar) - 0.10 / math.sqrt(len(rows))
    return (math.copysign(m, rbar) if m > 0.0 else 0.0), rbar


# ------------------------------------------------------------------------------------------------------------ validation
def check(rec: dict, arm: str, seed: int, K: int, version: str) -> list:
    """How a record's description differs from the run (arm, seed, K, version) of the specification."""
    p, b, resp = ARMS[arm]
    i, bo = rec.get("real_info", {}), rec.get("borrow", {})
    got = dict(stream=rec.get("case", {}), seed=rec.get("seed"), split=i.get("row_split"), K=i.get("split_id"),
               response=i.get("response"), synthetic=i.get("synthetic_response"), label=rec.get("label"),
               version=(rec.get("version"), bo.get("version")), rules=bo.get("rules"),
               calib=sorted(bo.get("calib", {}).get("res", {}).get(Z.V, {})), horizon=rec.get("horizon"),
               M=(rec.get("M"), rec.get("M_query")), n_eval=(rec.get("eval"), rec.get("n_eval")), kappa=rec.get("kappa"),
               mc_scale=rec.get("mc_scale", {}).get("mode"),
               variants=[[v.get(k) for k in ("name", "s2", "cov", "kappa")] for v in rec.get("variants", [])],
               settings=rec.get("settings"), emu_corr=(i.get("emu_corr") or {}).get("version"),
               emu_intercept="emu_intercept" in i)
    want = dict(stream=dict(problem=p, batch=b), seed=seed, split="v55", K=K, response=resp, synthetic=resp == "emu",
                label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20),
                version=("v4.4 dim screen", "v5.2 borrow"), rules=list(RULES), calib=sorted(B.CALIB_RULES), horizon=Z.HORIZON,
                M=(1024, 1024), n_eval=("sobol", 64), kappa=4.0, mc_scale="auto", variants=[[Z.V, "floor", "none", 4.0]],
                settings=Z.SETTINGS, emu_corr=version, emu_intercept=False)
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def contents(rec: dict, w: SimpleNamespace) -> list:
    """summarize_v53.contents against the design w: what a record lacks, its impossible values (named without the values)."""
    bo, Q, c = rec["borrow"], rec["queries"], rec["borrow"]["calib"]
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
    if rec.get("T") != w.T:
        bad.append(f"batches: {rec.get('T')} (expected {w.T})")
    for r in RULES:
        values(f"errors of {r}", bo["res"][Z.V].get(r, {}), nq, False)
    for r in B.CALIB_RULES:
        values(f"posteriors of {r}", c["res"][Z.V][r], nq, True)
    values("entrance laws", c["entrance"].get(Z.V, {}), nl, True)
    return bad


def layout(rec: dict, arm: str, seed: int, K: int, geo: dict) -> list:
    """What is wrong with a record's rows (real_info v55) against the specification, and their disjointness."""
    v = rec.get("real_info", {}).get("v55")
    if not isinstance(v, dict):
        return ["no rows of v5.5 (real_info v55)"]
    bad = [f"{k} {v.get(k)} (expected {w})" for k, w in (("cal_block", int(K) % 10), ("dropped", [DROP]),
                                                         ("chunks", [list(c) for c in CHUNKS[arm]])) if v.get(k) != w]
    lv = v.get("levels") or {}
    for L in LEVELS:
        x = lv.get(str(L)) or {}
        if x.get("cal") != geo[L][0]:
            bad.append(f"calibration ids of {L} min not those of the specification")
        if x.get("screen") != geo[L][1]:
            bad.append(f"screening ids of {L} min not those of the specification (or not in its order)")
    rows = v.get("rows")
    if rows != stream_rows(arm, seed, K, geo):
        bad.append("row ids of the batches not those of the specification")
    cal = {r for L in UPPER for r in geo[L][0]}
    if isinstance(rows, list) and (cal & set(rows) or DROP in rows or len(set(rows)) != len(rows)):
        bad.append("a calibration row, the discarded duplicate or a row twice among the screened rows")
    return bad


def correction(rec: dict, arm: str, K: int, version: str, geo: dict) -> list:
    """What is wrong with a record's correction (real_info emu_corr): rows, N, rbar and a recomputed (module text)."""
    e = rec.get("real_info", {}).get("emu_corr")
    if not isinstance(e, dict):
        return ["no emulator correction (real_info emu_corr)"]
    resp, want_rows = ARMS[arm][2], sorted(r for L in FIT[version] for r in geo[L][0])
    bad = [f"{k} {e.get(k)} (expected {w})" for k, w in (("version", version), ("levels", list(FIT[version])),
                                                         ("response", resp), ("N", len(want_rows))) if e.get(k) != w]
    if e.get("rows") != want_rows:
        bad.append(f"correction rows not the calibration ids of {', '.join(map(str, FIT[version])) or 'no level'}")
        return bad
    a, rbar = a_of(want_rows, resp, K)
    ra, rr = e.get("a"), e.get("rbar")
    if not isinstance(ra, (int, float)) or isinstance(ra, bool) or not math.isfinite(ra) or abs(ra - a) > TOL:
        bad.append(f"a {ra} (recomputed {a})")
    if (rbar is None) != (rr is None) or (rbar is not None and (not isinstance(rr, (int, float)) or abs(rr - rbar) > TOL)):
        bad.append(f"rbar {rr} (recomputed {rbar})")
    used = set((rec.get("real_info", {}).get("v55") or {}).get("rows") or [])
    if used & set(want_rows):
        bad.append("a correction row is screened")
    return bad


def strip_seconds(x):
    """A record part without its run times (any key 'seconds')."""
    if isinstance(x, dict):
        return {k: strip_seconds(v) for k, v in x.items() if k != "seconds"}
    if isinstance(x, list):
        return [strip_seconds(v) for v in x]
    return x


def versions(recs: Dict[str, dict]) -> list:
    """What differs between the six versions of one stream where the correction cannot act, or shows it not applied."""
    base, bad = recs["V0"], []
    for v, rec in recs.items():
        if v == "V0":
            continue
        bad += [f"{v}: {w} differs from V0" for w, x, y in (
            ("stream number", rec.get("sid"), base.get("sid")), ("label", rec.get("label"), base.get("label")),
            ("real_info apart from emu_corr", {k: u for k, u in rec["real_info"].items() if k != "emu_corr"},
             {k: u for k, u in base["real_info"].items() if k != "emu_corr"}),
            ("queries (retrieval)", rec["queries"], base["queries"]),
            ("true-curve distances", rec["borrow"].get("truth"), base["borrow"].get("truth"))) if x != y]
        a = rec["real_info"]["emu_corr"]["a"]
        f = [r["borrow"]["res"][Z.V]["flat"]["mae"] for r in (rec, base)]
        if a == 0.0 and (strip_seconds(rec["borrow"]) != strip_seconds(base["borrow"]) or strip_seconds(rec["res"])
                         != strip_seconds(base["res"])):
            bad.append(f"{v}: a = 0 but its numbers are not those of V0")
        elif a != 0.0 and f[0] == f[1]:
            bad.append(f"{v}: a = {a} but flat's errors are those of V0 (no correction applied)")
    return bad


def read(rec: dict) -> SimpleNamespace:
    """summarize_v54.read (errors, posteriors with bias and sd, entrance laws) and the correction's a."""
    q = S4.read(rec)
    q.a = float(rec["real_info"]["emu_corr"]["a"])
    return q


def load(d: str, seeds: Sequence[int] = SEEDS, ids=None) -> Dict[str, Dict[tuple, Dict[str, SimpleNamespace]]]:
    """{arm: {(seed, K): {version: read(record)}}} of all runs, checked (module text)."""
    want = runs(seeds, ids)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out, seen, avals = {a: {} for a in ARMS}, {}, {}
    for s in seeds:
        for k in split_ids(s, ids):
            geo = geometry(s, k)
            for a in ARMS:
                w, recs = design(a, s), {}
                for v in VERSIONS:
                    n = want[a, s, k, v]
                    rec = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                    bad = (check(rec, a, s, k, v) or contents(rec, w) or layout(rec, a, s, k, geo)
                           or correction(rec, a, k, v, geo))
                    if bad:
                        _fail(f"{n}.json is not that run: " + "; ".join(bad))
                    recs[v] = rec
                bad = versions(recs)
                if bad:
                    _fail(f"{a}_s{s}_k{k:03d}: " + "; ".join(bad))
                out[a][s, k] = q = {v: read(r) for v, r in recs.items()}
                for v in VERSIONS:
                    o = seen.setdefault((a, v, q[v].err["flat"].tobytes()), want[a, s, k, v])
                    if o != want[a, s, k, v]:
                        _fail(f"{o} and {want[a, s, k, v]} are the same stream")
                    resp = ARMS[a][2]
                    x = avals.setdefault((resp, s, k, v), (a, q[v].a))
                    if abs(x[1] - q[v].a) > TOL:
                        _fail(f"{a}_s{s}_k{k:03d}_{v}: a {q[v].a} but {x[0]} (the same responses) has {x[1]}")
    return out


# ------------------------------------------------------------------------------------------------------------ assembly
def assemble(Q: Dict[str, SimpleNamespace], which: str) -> SimpleNamespace:
    """One run's queries and entrance laws, each from the version PLAN[which] gives its level (module text)."""
    pl, base = PLAN[which], Q["V0"]

    def pick(lev, get):
        out = np.full(len(lev), np.nan)
        for L in LEVELS:
            m = lev == L
            out[m] = get(Q[pl[L]])[m]
        return out
    return SimpleNamespace(
        n=base.n, rev=base.rev, lev=base.lev, a={L: Q[pl[L]].a for L in LEVELS},
        err={r: pick(base.lev, lambda q, r=r: q.err[r]) for r in base.err},
        cal={r: {k: pick(base.lev, lambda q, r=r, k=k: q.cal[r][k]) for k in base.cal[r]} for r in base.cal},
        ent=dict(lev=base.ent["lev"], pos=base.ent["pos"], **{k: pick(base.ent["lev"], lambda q, k=k: q.ent[k])
                                                               for k in ("cov", "pit", "sd", "bias")}))


def assembled(X: dict) -> Dict[str, Dict[str, Dict[tuple, SimpleNamespace]]]:
    """{primary, secondary, baseline: {arm: {(seed, K): assembled run}}}."""
    return {w: {a: {k: assemble(Q, w) for k, Q in X[a].items()} for a in X} for w in PLAN}


# ------------------------------------------------------------------------------------------------------------ measures
def cell(X: Dict[tuple, SimpleNamespace], Y: Dict[tuple, SimpleNamespace], f) -> dict:
    """f(run) -> value: cor, base = mean over the seeds of the seed means; d = the paired cor - base per run over the seeds (agg);
    n = runs with both values."""
    a = {k: f(q) for k, q in X.items()}
    b = {k: f(Y[k]) for k in X}
    d = {k: float(untie(a[k] - b[k])) for k in X}
    return dict(cor=Z._mean(list(Z.per_seed(a).values())), base=Z._mean(list(Z.per_seed(b).values())), d=agg(Z.per_seed(d)),
                n=int(sum(math.isfinite(v) for v in d.values())))


def measures(X: dict, Y: dict) -> dict:
    """P[arm][rule or "entrance"][scope][measure] of the set X against the baseline Y (module text); scopes as strings."""
    P = {}
    for a in X:
        P[a] = {}
        for r in RULES:
            P[a][r] = {}
            for s in SCOPES:
                e = {m: cell(X[a], Y[a], lambda q, m=m: S4.value(q, r, s, m)) for m in ERRS}
                if r != "flat":
                    e["gain"] = cell(X[a], Y[a], lambda q: S4.value(q, r, s, "gain"))
                    (rc, sc), (rb, sb) = S4.ratio(X[a], r, s), S4.ratio(Y[a], r, s)
                    e["ratio"] = dict(cor=rc, base=rb, d=rc - rb, seeds_cor=sc, seeds_base=sb)
                if r in B.CALIB_RULES:
                    e.update({m: cell(X[a], Y[a], lambda q, m=m: S4.value(q, r, s, m)) for m in CAL})
                P[a][r][str(s)] = e
        P[a]["entrance"] = {str(s): {m: cell(X[a], Y[a], lambda q, m=m, s=s: S4.value(q, "entrance", s, m)) for m in CAL}
                            for s in SCOPES}
    return P


# ------------------------------------------------------------------------------------------------------------ the correction
def a_table(X: dict) -> dict:
    """a per run and version, of the real responses (B3) and the synthetic ones (B4), with per version mean, sd, min, max and the
    share of a = 0."""
    out = {}
    for resp, a in (("real", "B3"), ("emu", "B4")):
        if a not in X:
            continue
        runs_ = {f"{s}_{k}": {v: Q[v].a for v in VERSIONS} for (s, k), Q in sorted(X[a].items())}
        stats = {}
        for v in VERSIONS:
            x = np.array([r[v] for r in runs_.values()])
            stats[v] = dict(mean=float(x.mean()), sd=float(x.std(ddof=1)) if x.size > 1 else NAN, min=float(x.min()),
                            max=float(x.max()), zero=float((x == 0.0).mean()), n=int(x.size))
        out[resp] = dict(runs=runs_, stats=stats)
    return out


_G: dict = {}


def slope() -> np.ndarray:
    """g = d y_sim / d theta (per minute) of every row of mode 1 at its theta* (central difference STEP)."""
    if "g" not in _G:
        emu, d = R.emulator(), R.plant_frame(1)
        X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
        th = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
        h = STEP / emu.theta_sd
        _G["g"] = (S4.row_sim(emu, X, th + h) - S4.row_sim(emu, X, th - h)) / (2.0 * STEP)
    return _G["g"]


def dval(a: float, L: float) -> float:
    """d(theta*) of the correction with amplitude a at the level L (minutes)."""
    return a * min(max((L - R.CORR_KNOT) / R.CORR_WIDTH, 0.0), 1.0)


def bias_change(X: dict, A: dict, P: dict) -> dict:
    """Per arm and level: d at theta* (mean over the runs), the local projection bias b of the screened rows without and with d
    (b_d), the predicted change b_d - b (seed means of the split means, then over the seeds), and the realised Delta bias of the
    primary rule's posteriors and of the entrance laws (module text)."""
    g, out = slope(), {}
    for a in X:
        resp = ARMS[a][2]
        rows = {}
        for (s, k), q in X[a].items():
            sr = np.array(stream_rows(a, s, k), int)
            r = R.cal_residuals(resp, k)
            lev = np.array(LEVELS)[sr // 200]
            for L in LEVELS:
                i = sr[lev == L]
                gg = float(g[i] @ g[i])
                dd = dval(A[a][s, k].a[L], L)
                b0 = float(g[i] @ r[i]) / gg
                rows.setdefault(L, {})[s, k] = (dd, b0, b0 - dd * float(g[i].sum()) / gg)
        out[a] = {}
        for L, v in rows.items():
            m = lambda j: Z._mean(list(Z.per_seed({k: x[j] for k, x in v.items()}).values()))
            e, p = P[a][PRIMARY][str(L)]["bias"], P[a]["entrance"][str(L)]["bias"]
            out[a][str(L)] = dict(d=m(0), b=m(1), b_d=m(2), predicted=m(2) - m(1), realised=e["d"]["mean"],
                                  realised_base=e["base"], realised_cor=e["cor"], entrance=p["d"]["mean"])
    return out


# ------------------------------------------------------------------------------------------------------------ readings
def cond(name: str, value: float, op: str, limit: float, **used) -> dict:
    """One condition: value op limit with the tolerance (summarize_v53.ge / le), and the numbers used."""
    return dict(name=name, value=value, op=op, limit=limit, met=(Z.ge if op == ">=" else Z.le)(value, limit), used=used)


def kread(P: dict, rule: str = PRIMARY) -> dict:
    """K1-K7 of a rule (module text): per reading its conditions (cond) and met = all of them; flat has no gain and no ratio
    (K5, K6 empty: not met)."""
    p = lambda a, m, s="all": P[a][rule][str(s)][m]
    L = LIMITS
    cov, pit, mae = p("B3", "cov"), p("B3", "pit"), p("B3", "mae")
    x, y = abs(pit["cor"] - 0.5), abs(pit["base"] - 0.5)
    K = dict(K1=[cond("B3 coverage, corrected", cov["cor"], ">=", L["K1"], base=cov["base"])],
             K2=[cond("B3 abs(mean PIT - 0.5), corrected (limit: half the baseline's)", x, "<=", L["K2"] * y, pit_cor=pit["cor"],
                      pit_base=pit["base"])],
             K3=[cond("B3 early MAE reduction, 1 - corrected / baseline", 1.0 - mae["cor"] / mae["base"], ">=", L["K3"],
                      cor=mae["cor"], base=mae["base"])],
             K4=[], K5=[], K6=[], K7=[])
    for a in ("B4", "B6"):
        c, m = p(a, "cov"), p(a, "mae")
        K["K4"] += [cond(f"{a} coverage, corrected", c["cor"], ">=", L["K4_cov"], base=c["base"]),
                    cond(f"{a} early MAE change", m["cor"] - m["base"], "<=", L["K4_mae"], cor=m["cor"], base=m["base"])]
    if rule != "flat":
        for a, lim in (("B5", L["K5_B5"]), ("B3", L["K5_B3"])):
            g = p(a, "gain")
            K["K5"].append(cond(f"{a} revisit gain flat - rule, corrected", g["cor"], ">=", lim, base=g["base"]))
        for a in ("B3", "B5", "B7"):
            r = p(a, "ratio")
            K["K6"].append(cond(f"{a} first ratio change", r["d"], "<=", L["K6"], cor=r["cor"], base=r["base"]))
    for a in ("B3", "B5"):
        for lv in LEVELS:
            m = p(a, "mae", lv)
            K["K7"].append(cond(f"{a} {lv} min early MAE change", m["cor"] - m["base"], "<=", L["K7_mae"], cor=m["cor"],
                                base=m["base"]))
        for lv in LEVELS:
            if lv != Z.EDGE:
                c = p(a, "cov", lv)
                K["K7"].append(cond(f"{a} {lv} min coverage change", c["cor"] - c["base"], ">=", L["K7_cov"], cor=c["cor"],
                                    base=c["base"]))
    return {k: dict(conditions=v, met=bool(v) and all(c["met"] for c in v)) for k, v in K.items()}


def decide(K: dict, P: dict, rule: str = PRIMARY) -> dict:
    """keep / ask / drop from the readings K and B3's coverage change (module text)."""
    c = P["B3"][rule]["all"]["cov"]
    rise = cond("B3 coverage rise, corrected - baseline", c["cor"] - c["base"], ">=", LIMITS["ask_cov"], cor=c["cor"],
                base=c["base"])
    allk = all(x["met"] for x in K.values())
    k1 = not K["K1"]["met"] and all(x["met"] for k, x in K.items() if k != "K1")
    verdict = KEEP if allk else ASK if k1 and rise["met"] else DROPPED
    return dict(verdict=verdict, keep=verdict == KEEP, ask_data=verdict in (KEEP, ASK), drop=verdict == DROPPED, rise=rise)


def readings(P: dict, P2: dict = None) -> dict:
    """The verdict from K1-K7 of the primary rule on the primary assembly; the rules beside and the secondary assembly (no role)."""
    k = kread(P, PRIMARY)
    out = dict(rule=PRIMARY, K=k, **decide(k, P), beside={r: kread(P, r) for r in BESIDE})
    if P2 is not None:
        k2 = kread(P2, PRIMARY)
        out["secondary"] = dict(K=k2, **decide(k2, P2))
    return out


# ------------------------------------------------------------------------------------------------------------ output
def dl(d: dict) -> str:
    """A paired Delta: mean [95% t interval] p (mean alone with one seed)."""
    if not d["n"]:
        return "-"
    return Z.sg(d["mean"]) + (f" [{Z.sg(d['lo'])}, {Z.sg(d['hi'])}] p={f2(d['p'])}" if math.isfinite(d["lo"]) else "")


def tag(a: str) -> str:
    return a + " [SYNTHETIC RESPONSE]" * (ARMS[a][2] == "emu")


def title(a: str) -> str:
    p, b, resp = ARMS[a]
    return f"{tag(a)}: {p}{' [SEMI-SYNTHETIC]' * (p != 'plant1')}, {b} rows, v5.5 rows, {resp}"


def tables(P: dict, P2: dict, RD: dict, A: dict, BC: dict, dev: str = "") -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.5: cross-fitted theta-dependent emulator correction (PlantSim)", ""]
    if dev:
        md += [f"**DEVELOPMENT SET, not the study's runs: {dev}.**", ""]
    md += [f"Arms {', '.join(ARMS)}, six versions each ({', '.join(VERSIONS)}); corrected = V15, V20, V25, V30 at their held-out level "
           "and Vall at 5 and 10 min (leave one level out); baseline = V0; secondary = Vall at every level (descriptive). "
           "Specification docs/notes/v55_spec.md; definitions calib/recall/summarize_v55.py. Screening evidence: rows of one data "
           "set that informed the shape of d, 3 seeds (smallest sign-flip p 0.25).", "",
           f"## Readings (primary rule {PRIMARY}; every limit with tolerance {TOL:.0e})".replace("e-0", "e-"), "",
           f"- **{RD['verdict']}**: " + ", ".join(f"{k} {yn[x['met']]}" for k, x in RD["K"].items()) + "."]
    for k, x in RD["K"].items():
        md.append(f"- {k}: " + "; ".join(
            f"{c['name']} {f4(c['value'])} {c['op']} {f4(c['limit'])} ({', '.join(f'{u} {f4(v)}' for u, v in c['used'].items())}): "
            f"{yn[c['met']]}" for c in x["conditions"]) + ".")
    c = RD["rise"]
    md.append(f"- Ask for data with K1 failing: {c['name']} {f4(c['value'])} {c['op']} {f4(c['limit'])}: {yn[c['met']]} (read only "
              "if K1 alone fails).")
    if "secondary" in RD:
        s = RD["secondary"]
        md.append(f"- Secondary assembly (Vall at every level; descriptive, cannot rescue a failure): would read "
                  f"\"{s['verdict']}\": " + ", ".join(f"{k} {yn[x['met']]}" for k, x in s["K"].items()) + ".")
    rows = []
    for k, x in RD["K"].items():
        for i, cc in enumerate(x["conditions"]):
            rows.append([k, cc["name"], f"{cc['op']} {f4(cc['limit'])}", f"{f4(cc['value'])} {yn[cc['met']]}"]
                        + [(f4(RD["beside"][r][k]["conditions"][i]["value"]) + f" (limit {f4(RD['beside'][r][k]['conditions'][i]['limit'])})")
                           if i < len(RD["beside"][r][k]["conditions"]) else "-"
                           for r in BESIDE]
                        + [f4(RD["secondary"]["K"][k]["conditions"][i]["value"]) if "secondary" in RD else "-"])
    md.append("PIT values are recorded to 6 decimals: a K2 margin within 7.5e-7 of its limit is not decided by these numbers (recompute).")
    md += table(["K", "condition", f"limit ({PRIMARY})", PRIMARY] + [f"{r} (no role)" for r in BESIDE] + [f"{PRIMARY}, secondary (no role)"], rows)
    md += ["## The correction: a per run (standardised y units)", "",
           "a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0) from the calibration rows of the version's levels; the same for B3, B5, "
           "B7 (real responses) and for B4, B6 [SYNTHETIC RESPONSE] (checked). d(theta) = a clip((theta - 12) / 3, 0, 1)."]
    for resp, x in A.items():
        md += [f"### {'Real responses (B3, B5, B7)' if resp == 'real' else 'Synthetic responses (B4, B6) [SYNTHETIC RESPONSE]'}"]
        md += table(["", *VERSIONS], [["mean / sd"] + [f"{Z.sg(x['stats'][v]['mean'])} / {f4(x['stats'][v]['sd'])}" for v in VERSIONS],
                                      ["min / max"] + [f"{Z.sg(x['stats'][v]['min'])} / {Z.sg(x['stats'][v]['max'])}"
                                                       for v in VERSIONS],
                                      ["share a = 0"] + [f2(x["stats"][v]["zero"]) for v in VERSIONS]])
        md += table(["seed_K", *VERSIONS], [[k] + [f"{u[v]:+.6f}" for v in VERSIONS] for k, u in x["runs"].items()])
    md += ["## Bias change per level: predicted (local projection) and realised (minutes)", "",
           "d = d(theta*) of the version assembled at the level (mean over the runs, y units); b = g'r / g'g of the run's screened "
           "rows, b_d with r - d; predicted = b_d - b; realised = Delta of the mean bias (law mean - theta*) of the posteriors of "
           f"{PRIMARY} and of the entrance laws (corrected - baseline, paired)."]
    for a, x in BC.items():
        md += [f"### {title(a)}"] + table(
            ["level", "d", "b (uncorrected)", "predicted change", f"{PRIMARY} bias base / cor", f"realised {PRIMARY}",
             "realised entrance laws"],
            [[f"{L} min", Z.sg(v["d"]), Z.sg(v["b"]), Z.sg(v["predicted"]), f"{Z.sg(v['realised_base'])} / {Z.sg(v['realised_cor'])}",
              Z.sg(v["realised"]), Z.sg(v["entrance"])] for L, v in x.items()])
    md += ["## Errors (early, n <= 3): baseline / corrected and Delta = corrected - baseline", "",
           "Delta: mean over the seeds [95% t interval] sign-flip p of the seed means of the paired differences. gain = flat - rule "
           "at revisits; first ratio = MAE(rule) / MAE(flat) at first visits."]
    head = ["scope", "rule", "MAE base", "MAE cor", "Delta MAE", "gain base", "gain cor", "Delta gain", "first ratio base / cor"]
    for a in P:
        rows = []
        for s in map(str, SCOPES):
            for r in RULES:
                e = P[a][r][s]
                g, q = e.get("gain"), e.get("ratio")
                rows.append([s if s == "all" else f"{s} min", r + "*" * (r == "oracle-switch"), f4(e["mae"]["base"]),
                             f4(e["mae"]["cor"]), dl(e["mae"]["d"])]
                            + ([Z.sg(g["base"]), Z.sg(g["cor"]), dl(g["d"]), f"{f4(q['base'])} / {f4(q['cor'])}"] if g else ["-"] * 4))
        md += ["", f"### {title(a)} (* ORACLE)"] + table(head, rows)
    md += ["## Calibration: posteriors after batch t (all n, both visits) and entrance laws", "",
           "scope all = theta* < 30 min (30 min, the edge of the prior box, by itself in its own row). bias = law mean - theta* "
           "(minutes)."]
    head = ["scope", "law", "coverage base", "coverage cor", "Delta coverage", "PIT base", "PIT cor", "bias base", "bias cor",
            "Delta bias", "sd base / cor"]
    for a in P:
        rows = []
        for s in map(str, SCOPES):
            for r in [r for r in RULES if r in B.CALIB_RULES] + ["entrance"]:
                e = P[a][r][s]
                rows.append([s if s == "all" else f"{s} min", r + " laws" * (r == "entrance"), f4(e["cov"]["base"]),
                             f4(e["cov"]["cor"]), dl(e["cov"]["d"]), f4(e["pit"]["base"]), f4(e["pit"]["cor"]),
                             Z.sg(e["bias"]["base"]), Z.sg(e["bias"]["cor"]), dl(e["bias"]["d"]),
                             f"{f4(e['sd']['base'])} / {f4(e['sd']['cor'])}"])
        md += ["", f"### {title(a)}"] + table(head, rows)
    md += ["## Secondary (within-level holdout, Vall at every level; descriptive only)", "",
           f"{PRIMARY}: early MAE, coverage and bias of the posteriors, baseline / Vall and Delta."]
    head = ["scope", "MAE base / Vall", "Delta MAE", "coverage base / Vall", "Delta coverage", "bias base / Vall", "Delta bias"]
    for a in P2:
        rows = []
        for s in map(str, SCOPES):
            e = P2[a][PRIMARY][s]
            rows.append([s if s == "all" else f"{s} min", f"{f4(e['mae']['base'])} / {f4(e['mae']['cor'])}", dl(e["mae"]["d"]),
                         f"{f4(e['cov']['base'])} / {f4(e['cov']['cor'])}", dl(e["cov"]["d"]),
                         f"{Z.sg(e['bias']['base'])} / {Z.sg(e['bias']['cor'])}", dl(e["bias"]["d"])])
        md += ["", f"### {title(a)}"] + table(head, rows)
    return "\n".join(md).rstrip() + "\n"


def summarize(X: dict) -> tuple:
    """(measures primary, measures secondary, readings, a table, bias change) of the loaded runs X."""
    W = assembled(X)
    P, P2 = measures(W["primary"], W["baseline"]), measures(W["secondary"], W["baseline"])
    RD = readings(P, P2)
    A = a_table(X)
    BC = bias_change(X, W["primary"], P)
    return P, P2, RD, A, BC


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 900 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="development set only: these stream seeds ...")
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="... each with these split ids (default: the study's)")
    a = ap.parse_args(argv)
    if (a.seeds is None) != (a.ids is None):
        raise SystemExit("summarize_v55: --seeds and --ids go together (a development set)")
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None else f"seeds {' '.join(map(str, seeds))}, split ids {' '.join(map(str, a.ids))}"
    X = load(a.dir, seeds, a.ids)
    P, P2, RD, A, BC = summarize(X)
    md, out = tables(P, P2, RD, A, BC, dev), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, arms={k: title(k) for k in ARMS},
                                                        seeds=seeds, limits=LIMITS, tol=TOL, readings=RD, measures=P,
                                                        secondary=P2, a=A, bias_change=BC))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
