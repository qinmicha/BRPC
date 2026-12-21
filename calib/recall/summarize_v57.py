"""Summary of v5.7, the rising theta-dependent emulator correction with noise-based shrinkage (PlantSim; specification
docs/notes/v57_spec.md, binding; what it does not change is docs/notes/v55_spec.md, and so summarize_v55.py).  Run from the
repository root:

    python -m calib.recall.summarize_v57 [--dir figs/recall/s07/v5.7] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v57 --dir <runs> --seeds 999 --ids 950 951        (a development set, marked as such)

Input: the 900 JSONs of figs/recall/logs/s07_v57_run.sh, <arm>_s<seed>_k<K>_<version>.json: arms B3-B7 of v5.5 (ARMS), stream
seeds 1070-1072 with the split ids K = 300 + 10 (seed - 1070) + j, j = 0..9 (calibration block j = K mod 10), versions V0 V15 V20
V25 V30 Vall of --emu_corr, each with --emu_corr_form v57.  Validation as summarize_v55 (settings, layout, disjointness,
versions, repeats, a equal between arms of the same responses), with v5.7's correction and one more content check:
  correction    holds another version, form (v57) or shape, other levels, response or block, other rows than the calibration
                ids of the version's levels, N other than their number, or a, b, tau, S, or per level n, s, h other than
                recomputed here from those rows (estimate; to TOL): h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1) at the
                row's level (minutes), r = y_s - y_sim(x, theta*) (dim_real.cal_residuals of the arm's responses), S = sum h^2,
                b = sum h r / S, s_L = the sample sd (ddof 1) of the residuals of level L, n_L their number, tau = sqrt(sum_L
                n_L h(L)^2 s_L^2) / S, a = sign(b) max(|b| - tau, 0); V0: no rows, a = 0, b and tau none, S = 0, no level;
  contents      also the firing record of every rule: one value per query, true or false.
Stops, naming the run, at the first of these.  Prints and writes <out>/tables.md; <out>/summary.json has every number.

Unchanged from summarize_v55 (its functions): the assembly (primary: V15 ... V30 at their held-out level, Vall at 5 and 10 min;
baseline V0; secondary Vall at every level, descriptive), the measures (early = n <= 3; split means, seed means, mean over the
seeds; calibration on theta* < 30; paired Delta), the readings K1-K7 with LIMITS and the tolerance TOL = 1e-9, and the verdict:
keep the correction and ask for new PlantSim output if K1-K7 all hold; ask for new PlantSim output (correction not kept) if K1
alone fails while B3's coverage rises by >= 0.04; otherwise drop.  v5.7's consequence (CONSEQUENCE): a pass asks for new PlantSim
output to confirm this frozen design independently; a drop closes the correction programme on the existing PlantSim rows.
Reported beside, without a role (docs/notes/v57_spec.md, "Readings"):
  b, tau, a      per run and version, of the real (B3, B5, B7) and synthetic (B4, B6) responses.
  level PIT      mean PIT of the posteriors (each rule of dim_borrow.CALIB_RULES, all n, both visits) and of the entrance laws per
                 level, baseline and corrected (the measures' values), and the mean over the levels 5-25 min of |level mean PIT -
                 0.5| (cancellation: K2 reads the mean PIT over theta* < 30 only); levels without a law (B7 has no query at 5 min)
                 are left out of that mean and counted.
  NTR, firing    of every rule but flat on the early queries of the baseline and corrected assemblies, per visit: NTR_0 and
                 NTR_0.02 = shares with Delta = err(rule) - err(flat) > 0, > 0.02 (|Delta| < 1e-9 counts as 0), the positive excess
                 mean max(Delta, 0) (minutes), firing = share where the rule borrows; shares as run means, seed means, mean over
                 the seeds, printed to 4 decimals with (events / queries) pooled over every run.
  bias change    as summarize_v55 with d(theta*) = a h(theta*) of the version assembled at the level.
  K2 precision   PIT is recorded to 6 decimals (dim_borrow.law_stats), so rounding can move K2's value |mean PIT - 0.5| by up to
                 0.5e-6 and its limit (half the baseline's) by up to 0.25e-6: where |value - limit| <= BORDER = 7.5e-7 (with TOL)
                 the recorded numbers do not decide K2, and summary.json (flags, readings k2_precision) and tables.md say "K2
                 borderline: recompute at full precision", for the primary and the secondary assembly, with the verdict K2 the
                 other way would give.  The verdict itself stays the frozen rule's on the recorded numbers.
  K6 first visits  beside K6, for B3, B5, B7, baseline and corrected: flat's early first-visit MAE F and the signed first-visit
                 excess E = MAE(wflat:0.25) - MAE(flat) (minutes; seed means as the first ratio, which is F + E over F); the ratio
                 change split into the denominator part E_base (1 / F_cor - 1 / F_base) (the excess held at its baseline value)
                 and the excess part (E_cor - E_base) / F_cor, which add up to it, and share = denominator part / ratio change.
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
from . import summarize_v55 as S5
from .summarize_v52 import DTOL, EARLY, f2, f4, table, untie

VERSION = "v5.7 summary"
DIR = "figs/recall/s07/v5.7"
ARMS, CHUNKS, VERSIONS, FIT, LEVELS = S5.ARMS, S5.CHUNKS, S5.VERSIONS, S5.FIT, S5.LEVELS
PLAN, UPPER, DROP, SCOPES, RULES = S5.PLAN, S5.UPPER, S5.DROP, S5.SCOPES, S5.RULES
PRIMARY, BESIDE, LIMITS, TOL = S5.PRIMARY, S5.BESIDE, S5.LIMITS, S5.TOL
KEEP, ASK, DROPPED = S5.KEEP, S5.ASK, S5.DROPPED
SEEDS, SPLITS, K0 = (1070, 1071, 1072), 10, 300
FORM = "v57"
SHAPE = R.CORR_SHAPE_V57
CANCEL = (5, 10, 15, 20, 25)                             # the levels of the mean |level mean PIT - 0.5|
LAWS = (PRIMARY,) + tuple(r for r in B.CALIB_RULES if r != PRIMARY) + ("entrance",)
NTR_RULES = tuple(r for r in RULES if r != "flat")
VIS = ("first", "rev", "all")
BORDER = 7.5e-7                  # (1 + LIMITS K2) * 0.5e-6: the most 6-decimal PITs (half a unit each) move K2's value - limit
FLAG_K2 = "K2 borderline: recompute at full precision"
K6_ARMS = ("B3", "B5", "B7")
CONSEQUENCE = {KEEP: "v5.7 passes: request new PlantSim output for an independent confirmation of this frozen design (three "
                     "200-row panels at each of 5, 10, ..., 30 min, 3,600 rows, x random in the existing physical box with "
                     "balanced R)",
               ASK: "K1 alone fails with B3's coverage risen: request the new PlantSim output above; the correction is not kept",
               DROPPED: "v5.7 fails: the correction programme on the existing PlantSim rows closes (no further shape, slope, knot "
                        "or rescue analysis on these rows)"}
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v57: {msg}")


# ------------------------------------------------------------------------------------------------------------ the runs
def split_ids(seed: int, ids=None) -> list:
    """The split ids of a stream seed: the study's K = 300 + 10 (seed - 1070) + j, j = 0..9; ids: a development set."""
    return list(ids) if ids is not None else [K0 + SPLITS * (seed - SEEDS[0]) + j for j in range(SPLITS)]


def runs(seeds: Sequence[int] = SEEDS, ids=None) -> Dict[tuple, str]:
    """{(arm, seed, K, version): file name without .json}."""
    return {(a, s, k, v): f"{a}_s{s}_k{k:03d}_{v}" for a in ARMS for s in seeds for k in split_ids(s, ids) for v in VERSIONS}


# ------------------------------------------------------------------------------------------------------------ the correction
def h(L: float) -> float:
    """h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1) at theta in minutes (the specification's shape, written out here)."""
    return L / 20.0 * min(max((L - 12.0) / 3.0, 0.0), 1.0)


def estimate(rows, response: str, K: int, res=None) -> dict:
    """The correction of calibration rows (ids of mode 1) recomputed from the specification (module text): a, b, tau, S, N and
    per level (minutes, as strings) n, s, h; no rows: a = 0, b and tau none, S = 0.  res: the residuals of every row (index =
    row id, 200 rows per level), default dim_real.cal_residuals(response, K) (v5.12 passes a panel's)."""
    rows = [int(x) for x in rows]
    if not rows:
        return dict(a=0.0, b=None, tau=None, S=0.0, N=0, per_level={})
    r = (R.cal_residuals(response, K) if res is None else np.asarray(res, float))[np.asarray(rows, int)]
    lev = np.array([LEVELS[x // 200] for x in rows], float)          # theta* of a row: its level (200 rows per level)
    hs = np.array([h(L) for L in lev])
    S = float(np.sum(hs * hs))
    b = float(np.sum(hs * r)) / S
    per = {}
    for L in sorted(set(lev.tolist())):
        x = r[lev == L]
        per[f"{L:g}"] = dict(n=int(x.size), s=float(np.std(x, ddof=1)), h=h(L))
    tau = math.sqrt(sum(p["n"] * p["h"] ** 2 * p["s"] ** 2 for p in per.values())) / S
    m = abs(b) - tau
    return dict(a=math.copysign(m, b) if m > 0.0 else 0.0, b=b, tau=tau, S=S, N=len(rows), per_level=per)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _near(got, want) -> bool:
    """got = want to TOL (relative above 1); none = none."""
    if want is None:
        return got is None
    return _num(got) and abs(got - want) <= TOL * max(1.0, abs(want))


# ------------------------------------------------------------------------------------------------------------ validation
def check(rec: dict, arm: str, seed: int, K: int, version: str) -> list:
    """summarize_v55.check, and the form v57 of the correction."""
    e = rec.get("real_info", {}).get("emu_corr") or {}
    return S5.check(rec, arm, seed, K, version) + ([f"emu_corr form {e.get('form')} (expected {FORM})"] if e.get("form") != FORM
                                                   else [])


def contents(rec: dict, w: SimpleNamespace) -> list:
    """summarize_v55.contents, and the firing record of every rule (one value per query, true or false)."""
    bad = S5.contents(rec, w)
    if bad:
        return bad
    nq = len(w.queries)
    for r in RULES:
        f = rec["borrow"]["res"][Z.V][r].get("fired")
        if not isinstance(f, list) or len(f) != nq:
            bad.append(f"firing of {r}: {len(f) if isinstance(f, list) else 'no'} values (expected {nq})")
        elif not all(isinstance(x, bool) for x in f):
            bad.append(f"firing of {r}: a value other than true / false")
    return bad


def correction(rec: dict, arm: str, K: int, version: str, geo: dict) -> list:
    """What is wrong with a record's correction (real_info emu_corr): its description, rows, and a, b, tau, S and the per-level
    numbers recomputed (module text)."""
    e = rec.get("real_info", {}).get("emu_corr")
    if not isinstance(e, dict):
        return ["no emulator correction (real_info emu_corr)"]
    resp, want_rows = ARMS[arm][2], sorted(r for L in FIT[version] for r in geo[L][0])
    bad = [f"{k} {e.get(k)} (expected {w})" for k, w in (
        ("version", version), ("form", FORM), ("shape", SHAPE), ("levels", list(FIT[version])), ("response", resp),
        ("cal_block", int(K) % 10), ("N", len(want_rows))) if e.get(k) != w]
    if resp == "emu" and e.get("rng") != [54, int(K)]:
        bad.append(f"rng {e.get('rng')} (expected [54, {int(K)}])")
    if e.get("rows") != want_rows:
        bad.append(f"correction rows not the calibration ids of {', '.join(map(str, FIT[version])) or 'no level'}")
        return bad
    x = estimate(want_rows, resp, K)
    bad += [f"{k} {e.get(k)} (recomputed {x[k]})" for k in ("a", "b", "tau", "S") if not _near(e.get(k), x[k])]
    pl = e.get("per_level")
    if not isinstance(pl, dict) or list(pl) != list(x["per_level"]):
        bad.append(f"per_level levels {list(pl) if isinstance(pl, dict) else pl} (expected {list(x['per_level'])})")
    else:
        bad += [f"per_level {L} {k} {pl[L].get(k) if isinstance(pl[L], dict) else None} (recomputed {v[k]})"
                for L, v in x["per_level"].items() for k in ("n", "s", "h")
                if not isinstance(pl[L], dict) or (pl[L].get(k) != v[k] if k == "n" else not _near(pl[L].get(k), v[k]))]
    used = set((rec.get("real_info", {}).get("v55") or {}).get("rows") or [])
    if used & set(want_rows):
        bad.append("a correction row is screened")
    return bad


def read(rec: dict) -> SimpleNamespace:
    """summarize_v55.read (errors, posteriors, entrance laws, a), the firing of every rule, and b, tau (none: nan)."""
    q = S5.read(rec)
    q.fired = {r: np.array(rec["borrow"]["res"][Z.V][r]["fired"], bool) for r in RULES}
    e = rec["real_info"]["emu_corr"]
    q.b, q.tau = (NAN if e[k] is None else float(e[k]) for k in ("b", "tau"))
    return q


def load(d: str, seeds: Sequence[int] = SEEDS, ids=None) -> Dict[str, Dict[tuple, Dict[str, SimpleNamespace]]]:
    """{arm: {(seed, K): {version: read(record)}}} of all runs, checked (module text; the loop of summarize_v55.load)."""
    want = runs(seeds, ids)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out, seen, avals = {a: {} for a in ARMS}, {}, {}
    for s in seeds:
        for k in split_ids(s, ids):
            geo = S5.geometry(s, k)
            for a in ARMS:
                w, recs = S5.design(a, s), {}
                for v in VERSIONS:
                    n = want[a, s, k, v]
                    rec = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                    bad = (check(rec, a, s, k, v) or contents(rec, w) or S5.layout(rec, a, s, k, geo)
                           or correction(rec, a, k, v, geo))
                    if bad:
                        _fail(f"{n}.json is not that run: " + "; ".join(bad))
                    recs[v] = rec
                bad = S5.versions(recs)
                if bad:
                    _fail(f"{a}_s{s}_k{k:03d}: " + "; ".join(bad))
                out[a][s, k] = q = {v: read(r) for v, r in recs.items()}
                for v in VERSIONS:
                    o = seen.setdefault((a, v, q[v].err["flat"].tobytes()), want[a, s, k, v])
                    if o != want[a, s, k, v]:
                        _fail(f"{o} and {want[a, s, k, v]} are the same stream")
                    x = avals.setdefault((ARMS[a][2], s, k, v), (a, q[v].a))
                    if abs(x[1] - q[v].a) > TOL:
                        _fail(f"{a}_s{s}_k{k:03d}_{v}: a {q[v].a} but {x[0]} (the same responses) has {x[1]}")
    return out


# ------------------------------------------------------------------------------------------------------------ assembly
def assemble(Q: Dict[str, SimpleNamespace], which: str) -> SimpleNamespace:
    """summarize_v55.assemble, with the firing of every rule taken from the same version as the errors."""
    x = S5.assemble(Q, which)
    pl, base = PLAN[which], Q["V0"]
    x.fired = {}
    for r in base.fired:
        f = np.zeros(len(base.lev), bool)
        for L in LEVELS:
            m = base.lev == L
            f[m] = Q[pl[L]].fired[r][m]
        x.fired[r] = f
    return x


def assembled(X: dict) -> Dict[str, Dict[str, Dict[tuple, SimpleNamespace]]]:
    """{primary, secondary, baseline: {arm: {(seed, K): assembled run}}}."""
    return {w: {a: {k: assemble(Q, w) for k, Q in X[a].items()} for a in X} for w in PLAN}


def readings(P: dict, P2: dict = None) -> dict:
    """summarize_v55.readings (K1-K7, verdict, the rules beside, the secondary assembly), v5.7's consequence and K2's precision
    (k2_precision, of the secondary assembly too; the verdict unchanged)."""
    RD = S5.readings(P, P2)
    RD["consequence"] = CONSEQUENCE[RD["verdict"]]
    RD["k2_precision"] = k2_precision(RD, P)
    if P2 is not None:
        RD["secondary"]["k2_precision"] = k2_precision(RD["secondary"], P2)
    return RD


def k2_precision(RD: dict, P: dict) -> dict:
    """K2 against the rounding of the recorded PIT (module text): its value, limit, margin = value - limit, borderline = |margin|
    <= BORDER (with TOL), the flag (none if not borderline) and the verdict with K2 the other way (summarize_v55.decide)."""
    c = RD["K"]["K2"]["conditions"][0]
    margin = c["value"] - c["limit"]
    near = Z.le(abs(margin), BORDER)
    other = {k: dict(x, met=x["met"] != (k == "K2")) for k, x in RD["K"].items()}
    return dict(value=c["value"], limit=c["limit"], margin=margin, border=BORDER, borderline=near, flag=FLAG_K2 if near else None,
                verdict_if_flipped=S5.decide(other, P)["verdict"])


def flags(RD: dict) -> list:
    """The flags of the readings: FLAG_K2 with the assembly (primary, secondary) where K2 is borderline."""
    return [f"{FLAG_K2} ({w} assembly)" for w, x in (("primary", RD), ("secondary", RD.get("secondary")))
            if x is not None and x["k2_precision"]["borderline"]]


def _div(x: float, y: float) -> float:
    return x / y if y != 0.0 and math.isfinite(y) else NAN


def k6_first(W: dict) -> dict:
    """{arm: {base, cor: {flat, rule, excess, ratio}, change, denominator, excess_part, share}} beside K6 for B3, B5, B7 (module
    text), of the baseline and the primary (corrected) assembly: the early first-visit MAE of flat and of the primary rule
    (every level; seed means as summarize_v54.ratio, whose quotient is the first ratio), excess = rule - flat (minutes)."""
    out = {}
    for a in K6_ARMS:
        x = {}
        for w, which in (("base", "baseline"), ("cor", "primary")):
            f, r = (Z._mean(list(Z.per_seed({k: Z.split_mae(q, u, "all", False) for k, q in W[which][a].items()}).values()))
                    for u in ("flat", PRIMARY))
            x[w] = dict(flat=f, rule=r, excess=r - f, ratio=_div(r, f))
        b, c = x["base"], x["cor"]
        change = c["ratio"] - b["ratio"]
        den = b["excess"] * (_div(1.0, c["flat"]) - _div(1.0, b["flat"]))
        out[a] = dict(x, change=change, denominator=den, excess_part=_div(c["excess"] - b["excess"], c["flat"]),
                      share=den / change if abs(change) > TOL else NAN)
    return out


# ------------------------------------------------------------------------------------------------------------ beside
def over(v: Dict[tuple, float]) -> float:
    """{(seed, K): value} -> mean over the seeds of the seed means (summarize_v53)."""
    return Z._mean(list(Z.per_seed(v).values()))


def vmask(q: SimpleNamespace, vis: str) -> np.ndarray:
    return q.rev if vis == "rev" else ~q.rev if vis == "first" else np.ones(len(q.n), bool)


def ntr(X: Dict[tuple, SimpleNamespace], rule: str) -> dict:
    """NTR_0, NTR_0.02 and the positive excess of a rule on the early queries of the runs X per visit (module text); NTR_0 and
    NTR_0.02 also with events and queries pooled over every run."""
    out = {}
    for vis in VIS:
        v = {"ntr0": {}, "ntr02": {}, "excess": {}}
        ev, nq = {"ntr0": 0, "ntr02": 0}, 0
        for k, q in X.items():
            m = (q.n <= EARLY) & vmask(q, vis)
            d = untie(q.err[rule][m] - q.err["flat"][m])
            v["ntr0"][k], v["ntr02"][k], v["excess"][k] = (float(np.mean(x)) if m.any() else NAN
                                                           for x in (d > 0.0, d > DTOL, np.maximum(d, 0.0)))
            ev["ntr0"] += int((d > 0.0).sum())
            ev["ntr02"] += int((d > DTOL).sum())
            nq += int(m.sum())
        out[vis] = {w: dict(mean=over(x), **(dict(events=ev[w], queries=nq) if w in ev else {})) for w, x in v.items()}
    return out


def firing(X: Dict[tuple, SimpleNamespace], rule: str) -> dict:
    """Share of the early queries where a rule borrows, per visit: the mean (module text), events and queries pooled."""
    out = {}
    for vis in VIS:
        fx = {k: q.fired[rule][(q.n <= EARLY) & vmask(q, vis)] for k, q in X.items()}
        out[vis] = dict(mean=over({k: Z._mean(x.astype(float)) for k, x in fx.items()}),
                        events=int(sum(int(x.sum()) for x in fx.values())), queries=int(sum(x.size for x in fx.values())))
    return out


def transfer(W: dict) -> dict:
    """{arm: {rule: {base, cor: {ntr, firing}}}} of the baseline and the primary (corrected) assembly."""
    return {a: {r: {w: dict(ntr=ntr(W[which][a], r), firing=firing(W[which][a], r))
                    for w, which in (("base", "baseline"), ("cor", "primary"))} for r in NTR_RULES} for a in W["primary"]}


def level_pit(P: dict) -> dict:
    """{arm: {law: per level PIT base / cor, the mean over CANCEL of |PIT - 0.5| base / cor / change with the levels used, the PIT
    over theta* < 30}} from the measures P (module text)."""
    out = {}
    for a in P:
        out[a] = {}
        for law in LAWS:
            x = P[a][law]
            lv = {str(L): dict(base=x[str(L)]["pit"]["base"], cor=x[str(L)]["pit"]["cor"]) for L in LEVELS}
            dev = {w: [abs(lv[str(L)][w] - 0.5) for L in CANCEL if math.isfinite(lv[str(L)][w])] for w in ("base", "cor")}
            m = {w: float(np.mean(u)) if u else NAN for w, u in dev.items()}
            out[a][law] = dict(levels=lv, cancel=dict(m, change=m["cor"] - m["base"], n_levels={w: len(u) for w, u in dev.items()}),
                               all=dict(base=x["all"]["pit"]["base"], cor=x["all"]["pit"]["cor"]))
    return out


def est_table(X: dict) -> dict:
    """b, tau, a per run and version, of the real responses (B3) and the synthetic ones (B4), with per version the mean, sd, min,
    max of a, the share of a = 0, the means of b and tau and the number of runs."""
    out = {}
    for resp, a in (("real", "B3"), ("emu", "B4")):
        if a not in X:
            continue
        rr = {f"{s}_{k}": {v: dict(b=Q[v].b, tau=Q[v].tau, a=Q[v].a) for v in VERSIONS} for (s, k), Q in sorted(X[a].items())}
        stats = {}
        for v in VERSIONS:
            x = np.array([r[v]["a"] for r in rr.values()])
            stats[v] = dict(mean=float(x.mean()), sd=float(x.std(ddof=1)) if x.size > 1 else NAN, min=float(x.min()),
                            max=float(x.max()), zero=float((x == 0.0).mean()), n=int(x.size),
                            b=Z._mean([r[v]["b"] for r in rr.values()]), tau=Z._mean([r[v]["tau"] for r in rr.values()]))
        out[resp] = dict(runs=rr, stats=stats)
    return out


def dval(a: float, L: float) -> float:
    """d(theta*) = a h(theta*) of the correction with amplitude a at the level L (minutes)."""
    return a * h(L)


def bias_change(X: dict, A: dict, P: dict) -> dict:
    """summarize_v55.bias_change with v5.7's d: per arm and level d(theta*) of the version assembled there, the local projection
    bias b of the screened rows without and with d, the predicted and the realised change (module text of summarize_v55)."""
    g, out = S5.slope(), {}
    for a in X:
        resp = ARMS[a][2]
        rows = {}
        for (s, k), q in X[a].items():
            sr = np.array(S5.stream_rows(a, s, k), int)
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
            m = lambda j: over({k: x[j] for k, x in v.items()})
            e, p = P[a][PRIMARY][str(L)]["bias"], P[a]["entrance"][str(L)]["bias"]
            out[a][str(L)] = dict(d=m(0), b=m(1), b_d=m(2), predicted=m(2) - m(1), realised=e["d"]["mean"],
                                  realised_base=e["base"], realised_cor=e["cor"], entrance=p["d"]["mean"])
    return out


# ------------------------------------------------------------------------------------------------------------ output
def rate(x: dict) -> str:
    """A share to 4 decimals with (events / queries) pooled over every run; '-' without a query."""
    return f"{f4(x['mean'])} ({x['events']}/{x['queries']})" if x["queries"] else "-"


def title(a: str) -> str:
    p, b, resp = ARMS[a]
    return f"{S5.tag(a)}: {p}{' [SEMI-SYNTHETIC]' * (p != 'plant1')}, {b} rows, v5.5 rows, {resp}"


def k2_lines(RD: dict) -> list:
    """Markdown: K2 against the rounding of the recorded PIT, primary and secondary assembly (module text)."""
    out = []
    for w, x in (("primary", RD), ("secondary", RD.get("secondary"))):
        if x is None:
            continue
        k = x["k2_precision"]
        if k["borderline"]:
            out.append(f"- **{FLAG_K2}** ({w} assembly): K2 value - limit {k['margin']:+.2e}, within {k['border']:.1e} of the limit "
                       f"(PIT recorded to 6 decimals); with K2 the other way the verdict would read \"{k['verdict_if_flipped']}\".")
        else:
            out.append(f"- K2 decided by the recorded PIT ({w} assembly): value - limit {k['margin']:+.2e}, beyond {k['border']:.1e} "
                       "(the most rounding PIT to 6 decimals can move it).")
    return out


def s5(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:+.5f}"


def k6_lines(K6: dict) -> list:
    """Markdown: the first-visit decomposition beside K6 (module text)."""
    md = ["", f"K6 beside (no role): early first visits (n <= 3), {PRIMARY} and flat, minutes. First ratio = (flat + excess) / flat; "
          "ratio change = denominator part + excess part, denominator part = excess_base (1 / flat_cor - 1 / flat_base) (the excess "
          "held at its baseline value), excess part = (excess_cor - excess_base) / flat_cor; share = denominator part / ratio change."]
    return md + table(["arm", "flat first MAE base / cor", f"excess {PRIMARY} - flat base / cor", "first ratio base / cor",
                       "ratio change (K6)", "denominator part", "excess part", "share from the denominator"],
                      [[a, f"{f4(x['base']['flat'])} / {f4(x['cor']['flat'])}", f"{s5(x['base']['excess'])} / {s5(x['cor']['excess'])}",
                        f"{f4(x['base']['ratio'])} / {f4(x['cor']['ratio'])}", s5(x["change"]), s5(x["denominator"]),
                        s5(x["excess_part"]), f2(x["share"])] for a, x in K6.items()])


def tables(P: dict, P2: dict, RD: dict, E: dict, LP: dict, TR: dict, BC: dict, K6: dict, dev: str = "") -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.7: rising theta-dependent emulator correction with noise-based shrinkage (PlantSim)", ""]
    if dev:
        md += [f"**DEVELOPMENT SET, not the study's runs: {dev}.**", ""]
    md += [f"Arms {', '.join(ARMS)}, six versions each ({', '.join(VERSIONS)}), --emu_corr_form v57: d(theta) = a h(theta), h(theta) = "
           "(theta / 20) clip((theta - 12) / 3, 0, 1); a = sign(b) max(|b| - tau, 0). Corrected = V15, V20, V25, V30 at their held-out "
           "level and Vall at 5 and 10 min (leave one level out); baseline = V0; secondary = Vall at every level (descriptive). "
           "Specification docs/notes/v57_spec.md (and docs/notes/v55_spec.md); definitions calib/recall/summarize_v57.py. "
           "Exploratory screen: the shape was chosen after seeing v5.5's held-out results; rows of one data set, 3 seeds "
           "(smallest sign-flip p 0.25).", "",
           f"## Readings (primary rule {PRIMARY}; K1-K7 and limits of v5.5; every limit with tolerance {TOL:.0e})".replace("e-0", "e-"),
           "", f"- **{RD['verdict']}**: " + ", ".join(f"{k} {yn[x['met']]}" for k, x in RD["K"].items()) + ".",
           f"- Consequence (v5.7 specification): {RD['consequence']}."] + k2_lines(RD)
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
                           if i < len(RD["beside"][r][k]["conditions"]) else "-" for r in BESIDE]
                        + [f4(RD["secondary"]["K"][k]["conditions"][i]["value"]) if "secondary" in RD else "-"])
    md += table(["K", "condition", f"limit ({PRIMARY})", PRIMARY] + [f"{r} (no role)" for r in BESIDE] + [f"{PRIMARY}, secondary (no role)"],
                rows)
    md += k6_lines(K6)
    md += ["## Per-level PIT and cancellation (no role)", "",
           "Mean PIT per level (posteriors after batch t, all n, both visits; entrance laws), baseline / corrected; cancel = the mean over "
           "5-25 min of |level mean PIT - 0.5| (the levels with a law, counted), beside the mean PIT over theta* < 30 that K2 reads."]
    for a, x in LP.items():
        md += ["", f"### {title(a)}"] + table(
            ["law"] + [f"{L} min" for L in LEVELS] + ["cancel base / cor (levels)", "change", "PIT theta* < 30 base / cor"],
            [[law + " laws" * (law == "entrance")] + [f"{f4(v['levels'][str(L)]['base'])} / {f4(v['levels'][str(L)]['cor'])}" for L in LEVELS]
             + [f"{f4(v['cancel']['base'])} / {f4(v['cancel']['cor'])} ({v['cancel']['n_levels']['cor']})", Z.sg(v["cancel"]["change"]),
                f"{f4(v['all']['base'])} / {f4(v['all']['cor'])}"] for law, v in x.items()])
    md += ["## The correction: b, tau and a per run (standardised y units; no role)", "",
           "b = sum h r / S, tau = sqrt(sum_L n_L h(L)^2 s_L^2) / S, a = sign(b) max(|b| - tau, 0) from the calibration rows of the "
           "version's levels (recomputed from the rows, checked); the same for B3, B5, B7 (real responses) and for B4, B6 "
           "[SYNTHETIC RESPONSE] (checked)."]
    for resp, x in E.items():
        md += ["", f"### {'Real responses (B3, B5, B7)' if resp == 'real' else 'Synthetic responses (B4, B6) [SYNTHETIC RESPONSE]'}"]
        st = x["stats"]
        md += table(["", *VERSIONS], [["a mean / sd"] + [f"{Z.sg(st[v]['mean'])} / {f4(st[v]['sd'])}" for v in VERSIONS],
                                      ["a min / max"] + [f"{Z.sg(st[v]['min'])} / {Z.sg(st[v]['max'])}" for v in VERSIONS],
                                      ["share a = 0"] + [f2(st[v]["zero"]) for v in VERSIONS],
                                      ["b mean / tau mean"] + [f"{Z.sg(st[v]['b'])} / {f4(st[v]['tau'])}" for v in VERSIONS]])
        md += table(["seed_K (b / tau / a)", *VERSIONS],
                    [[k] + ["-" if not math.isfinite(u[v]["b"]) else f"{u[v]['b']:+.5f} / {u[v]['tau']:.5f} / {u[v]['a']:+.5f}"
                            for v in VERSIONS] for k, u in x["runs"].items()])
    md += ["## Negative transfer and firing, baseline / corrected (early queries, n <= 3; no role)", "",
           "NTR_0 / NTR_0.02: shares of early queries with Delta = err(rule) - err(flat) > 0 / > 0.02 (|Delta| < 1e-9 counts as 0); "
           "excess = mean max(Delta, 0) (minutes); firing = share where the rule borrows. Shares to 4 decimals (seed means) with "
           "(events/queries) pooled over every run; corrected = the primary assembly."]
    md += table(["arm", "rule", "visits", "NTR_0 base", "NTR_0 cor", "NTR_0.02 base", "NTR_0.02 cor", "excess base / cor", "firing base",
                 "firing cor"],
                [[a, r, vis, rate(x["base"]["ntr"][vis]["ntr0"]), rate(x["cor"]["ntr"][vis]["ntr0"]), rate(x["base"]["ntr"][vis]["ntr02"]),
                  rate(x["cor"]["ntr"][vis]["ntr02"]),
                  f"{f4(x['base']['ntr'][vis]['excess']['mean'])} / {f4(x['cor']['ntr'][vis]['excess']['mean'])}",
                  rate(x["base"]["firing"][vis]), rate(x["cor"]["firing"][vis])]
                 for a, y in TR.items() for r, x in y.items() for vis in VIS])
    md += ["## Bias change per level: predicted (local projection) and realised (minutes)", "",
           "d = a h(theta*) of the version assembled at the level (mean over the runs, y units); b = g'r / g'g of the run's screened "
           "rows, b_d with r - d; predicted = b_d - b; realised = Delta of the mean bias (law mean - theta*) of the posteriors of "
           f"{PRIMARY} and of the entrance laws (corrected - baseline, paired)."]
    for a, x in BC.items():
        md += ["", f"### {title(a)}"] + table(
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
                             f4(e["mae"]["cor"]), S5.dl(e["mae"]["d"])]
                            + ([Z.sg(g["base"]), Z.sg(g["cor"]), S5.dl(g["d"]), f"{f4(q['base'])} / {f4(q['cor'])}"] if g else ["-"] * 4))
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
                             f4(e["cov"]["cor"]), S5.dl(e["cov"]["d"]), f4(e["pit"]["base"]), f4(e["pit"]["cor"]),
                             Z.sg(e["bias"]["base"]), Z.sg(e["bias"]["cor"]), S5.dl(e["bias"]["d"]),
                             f"{f4(e['sd']['base'])} / {f4(e['sd']['cor'])}"])
        md += ["", f"### {title(a)}"] + table(head, rows)
    md += ["## Secondary (within-level holdout, Vall at every level; descriptive only)", "",
           f"{PRIMARY}: early MAE, coverage and bias of the posteriors, baseline / Vall and Delta."]
    head = ["scope", "MAE base / Vall", "Delta MAE", "coverage base / Vall", "Delta coverage", "bias base / Vall", "Delta bias"]
    for a in P2:
        rows = []
        for s in map(str, SCOPES):
            e = P2[a][PRIMARY][s]
            rows.append([s if s == "all" else f"{s} min", f"{f4(e['mae']['base'])} / {f4(e['mae']['cor'])}", S5.dl(e["mae"]["d"]),
                         f"{f4(e['cov']['base'])} / {f4(e['cov']['cor'])}", S5.dl(e["cov"]["d"]),
                         f"{Z.sg(e['bias']['base'])} / {Z.sg(e['bias']['cor'])}", S5.dl(e["bias"]["d"])])
        md += ["", f"### {title(a)}"] + table(head, rows)
    return "\n".join(md).rstrip() + "\n"


def summarize(X: dict) -> tuple:
    """(measures primary, measures secondary, readings, b / tau / a, level PIT, NTR and firing, bias change, K6's first visits) of
    the runs X."""
    W = assembled(X)
    P, P2 = S5.measures(W["primary"], W["baseline"]), S5.measures(W["secondary"], W["baseline"])
    RD = readings(P, P2)
    return P, P2, RD, est_table(X), level_pit(P), transfer(W), bias_change(X, W["primary"], P), k6_first(W)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 900 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="development set only: these stream seeds ...")
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="... each with these split ids (default: the study's)")
    a = ap.parse_args(argv)
    if (a.seeds is None) != (a.ids is None):
        raise SystemExit("summarize_v57: --seeds and --ids go together (a development set)")
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None else f"seeds {' '.join(map(str, seeds))}, split ids {' '.join(map(str, a.ids))}"
    X = load(a.dir, seeds, a.ids)
    P, P2, RD, E, LP, TR, BC, K6 = summarize(X)
    md, out = tables(P, P2, RD, E, LP, TR, BC, K6, dev), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, flags=flags(RD),
                                                        arms={k: title(k) for k in ARMS}, seeds=seeds, limits=LIMITS, tol=TOL,
                                                        readings=RD, measures=P, secondary=P2, estimates=E, level_pit=LP,
                                                        transfer=TR, bias_change=BC, k6_first=K6))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
