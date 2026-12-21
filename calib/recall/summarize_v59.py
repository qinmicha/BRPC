"""Summary of v5.9, the calibration audit of the 1-D recall prior (eps, W) = (0.45, 0.25) (specification docs/notes/v59_spec.md,
binding; design in consultation 16 of the consultation log in docs/notes).  An audit: no method selection, veto, threshold search
or recalibration.  Run from the repository root:

    python -m calib.recall.summarize_v59 [--dir figs/recall/s09/v5.9] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v59 --dir <runs> --seeds 999          (a development set, marked as such; never written
                                                                            to the study folder or inside it)

Input: the 48 JSONs of figs/recall/logs/s09_v59_run.sh: the eight 1-D settings of v5.2 (calib/recall/quick_theta_screen.py with
the options of s06 / s08: cov-len:4, s2 floor, 1024 particles, both phases, --borrow_horizon 6 --borrow_full --steps --priors
distance all flat --by_n --v44, here with --horizon 6), stream seeds 1100-1102, each in two configurations that differ only in
tf.wflat of the tuned file (summarize_v56.check_tuned), both --borrow flat original (eps 0.45):
  w02  the method's tuned file figs/recall/s02/v4o/tuned_v4o.json (W = 0.02)
  w25  figs/recall/s06/tuned_v56_wflat0.25.json (W = 0.25)
File names <setting>_s<seed>_<w02|w25>.json.  No new screen code.
Intervals.  The 1-D screen records one interval per query: the central 90 % filtered theta interval [L, U] after batch
t = tau + n - 1 (weighted Q05 / Q95 of the filter's particles, predictive.wquantile), in streams[].steps, one record per query
n = 1..min(6, segment length) of every segment with history (the query's distance block: the eps 0.45 retrieval with the run's
W).  Cells (eps, W):
  flat          lo_local / hi_local (w02's; w25's checked identical)
  (0.45, 0.02)  distance.lo / hi of w02 where the query fires, else lo_local / hi_local
  (0.45, 0.25)  distance.lo / hi of w25 where the query fires, else lo_local / hi_local: the AUDITED prior
No PIT: neither particles nor other levels are recorded and none is reconstructed; the two tail frequencies are the PIT
diagnostic.
Stops, naming the run, if one is missing or
  settings      is not the run of its name: tool, setting (summarize_v52.CFG1), cov-len:4, no gate, s2 floor, 1024 particles,
                both phases, the seed, horizon 6, the priors distance all flat (pop-fallback added by the screen), v4.2 intervals,
                the rules original flat, borrow horizon 6, full segments, W and eps 0.45 of its configuration, the settings block;
  layout        the borrow records of a phase are not its batches t = 0..T-1 once each, in segments 0, 1, ... of n = 1..len
                each (summarize_v56.layout_1d): a truncated phase stops;
  borrow        a record without a field, visits other than first / rev, flat fires, a rule fires without history, a rule
                that does not fire (flat: every record) has not the local estimate (its error, and the estimate itself: TOL),
                original's history mass is not 1 - W where it fires (0 elsewhere), an error is not |estimate - theta*| (TOL);
  intervals     an interval record without a field or with a missing value; visits other than first / rev; n outside 1..6;
                L > U; distance fires without its estimate and interval, or has an interval where it does not fire; the
                flat source (trigger: the grid rule) does not fire exactly where distance does, or is not there the local
                estimate and interval (exactly), or has numbers where it does not fire;
  matching      the interval records are not the history-eligible borrow records with n <= 6 of the run, once each, matched
                by phase and t: same n, segment and visit, the same truth (exactly), local estimate (TOL), firing (distance
                against original, exactly), estimate where it fires (distance against original, TOL), retrieval set size
                (k_grid) and window (width_t against c_t);
  pair          the two configurations of a stream differ where W cannot act: the queries (phase, t, n, segment, visit,
                window), the truth, flat's endpoints and estimate (exactly), flat's borrow record, the retrieval (firing, k);
  repeats       another run of its setting and configuration has flat's errors;
  revisits      the settings with revisits are not H and P (the visits of reading 2).
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Definitions (theta units; the interval of a cell at a query with truth x = theta* at batch t).  Every history-eligible query,
fired or not; primary n = 1..3, secondary n = 4..6, and n = 1..6 one by one.
  coverage      L <= x <= U;   below-tail  x < L;   above-tail  x > U   (they sum to 1);   tail difference = below - above;
  width         U - L;         interval score  S = (U - L) + 20 [(L - x)+ + (x - U)+]   (2 / alpha, alpha = 0.10; lower is
                better).
  A run = one seed of one setting with both phases pooled: each measure is the mean over its masked queries.  A setting's value =
  the mean over the seeds (seeds without such a query left out); the aggregate = the mean over the settings (equally weighted;
  settings without such a query left out), and a seed's aggregate = the mean over the settings of their values in that seed; the
  tail difference of a mean = the difference of the means.  Visits: first, rev (H and P only), all; counts (queries, fired,
  misses below / above) pooled over seeds and phases.  Fired-only (not fired) = the queries where original fires (does not):
  the retrieval is the same in both configurations; where it does not fire every cell's interval is flat's.  Full / partial
  window = the input window of the query's batch t is [0, 1] (width_t = 1) or narrower (P settings: always partial).
  Paired seed differences (0.45, 0.25) minus flat and minus (0.45, 0.02): per seed, then mean, 95 % t interval and exact sign-flip
  p (summarize_v52.agg; |difference| < 1e-9 counts as 0).
Readings (fixed before the runs; (0.45, 0.25), primary queries; LIMITS, tolerance TOL = 1e-9 of summarize_v53: "<=" is <= x + TOL,
">=" is >= x - TOL, "<" is < x - TOL, "in [a, b]" is >= a - TOL and <= b + TOL; nan fails):
  1  marginal calibration: coverage in [0.87, 0.93], below-tail and above-tail each in [0.02, 0.08], |below - above| <= 0.03;
     jointly in the aggregate (all visits) and in at least two seeds (a seed's aggregate meeting all four);
  2  heterogeneity: every setting x visit (first in the eight settings, rev in H and P; n = 1..3 pooled) and every marginal
     n = 1, 2, 3 (the aggregate over the settings, all visits): coverage in [0.84, 0.96] and |below - above| <= 0.06;
  3  usefulness: aggregate mean width <= flat's, mean score <= 0.95 x flat's, and the score below (<) flat's in at least two
     seeds' aggregates.  The score against (0.45, 0.02) is reported, without a role.
All pass: approximate early 90 % calibration on this generator (screening, 3 seeds).  Interpretation of failures (consultation
16; the aids are descriptive): excess coverage with balanced tails = too wide; a persistent below-tail excess = location / shape
error; failures shared by flat = the common likelihood / tempering; failures only where it fires = borrowing.  Avoid global
narrowing when conditional undercoverage coexists; a score failure limits usefulness even if coverage passes.
  Aids (aggregate, all visits, n = 1..3): a failure of reading 1's aggregate conditions has a direction (DIRS: under- or
  over-coverage, a tail's excess above 0.08 or deficit below 0.02, an imbalance below > above or above > below beyond 0.03).
  Shared by flat = the same direction failed by flat on all queries.  Where it fires = the same direction failed by (0.45, 0.25)
  on the fired queries and not by flat on the same fired queries (paired: where nothing fires the two intervals are the same).
  Also the paired fired-only differences (0.45, 0.25) minus flat of below, above and the signed tail difference below - above
  (per seed, then mean, t interval, sign-flip p).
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

from . import borrow_rules as BR
from . import dim_screen as D
from . import summarize_v52 as S2
from . import summarize_v53 as Z
from . import summarize_v56 as S6
from .summarize_v52 import agg, dcell, f4, table, untie

VERSION = "v5.9 summary"
DIR = "figs/recall/s09/v5.9"
SEEDS = (1100, 1101, 1102)
CFGS = {c: dict(tuned=S6.CFGS[c]["tuned"], wflat=S6.CFGS[c]["wflat"]) for c in ("w02", "w25")}
RULES = ("original", "flat")                     # the borrow rules of every run, in the record's order
LAUNCH_RULES = ("flat", "original")              # --borrow of the launcher
PRIORS = ["distance", "all", "flat", "pop-fallback"]     # --priors distance all flat; the screen adds pop-fallback (v4.2)
HORIZON = 6                                      # interval records n = 1..6 (--horizon 6), borrow horizon 6
SET1, RECUR1 = S6.SET1, S6.RECUR1                # the eight settings; those with revisits (H, P)
FLAT, W02, W25 = "flat", "(0.45, 0.02)", "(0.45, 0.25)"
CELLS = {FLAT: ("w02", "local"), W02: ("w02", "distance"), W25: ("w25", "distance")}
ROLE = {FLAT: "reference: the local filter (no history)", W02: "reference: the method's W (no role in a reading)",
        W25: "AUDITED: the recall prior of v5.3 (W = 0.25)"}
PRIMARY, SECONDARY = "1-3", "4-6"
NG = dict({str(i): (i,) for i in range(1, HORIZON + 1)}, **{PRIMARY: (1, 2, 3), SECONDARY: (4, 5, 6)})
NGS = (PRIMARY, SECONDARY) + tuple(str(i) for i in range(1, HORIZON + 1))
VIS = ("first", "rev", "all")
WINDOWS = ("full", "partial")
FIRED = ("fired", "not fired")
ALPHA = 0.10
PEN = 2.0 / ALPHA                                # 20: the interval score's penalty per unit miss
MEAS = ("cov", "below", "above", "width", "score")
PMEAS = ("cov", "below", "above", "diff", "width", "score")
COUNTS = ("queries", "fired", "miss_below", "miss_above")      # pooled counts
PAIRS = ((W25, FLAT), (W25, W02))
LIMITS = dict(cov=(0.87, 0.93), tail=(0.02, 0.08), diff=0.03, seeds=2, het_cov=(0.84, 0.96), het_diff=0.06, score=0.95)
TOL = Z.TOL
NAN = float("nan")
DIRS = ("under-coverage", "over-coverage", "below-tail excess", "below-tail deficit", "above-tail excess", "above-tail deficit",
        "imbalance below > above", "imbalance above > below")    # the directions of reading 1's failures (aids)
CLAIM = "approximate early 90 % calibration of the recall prior (eps 0.45, W 0.25) on this generator (screening evidence: 3 seeds)"
NOCLAIM = "no calibration claim for the recall prior (eps 0.45, W 0.25)"
KEY = ("excess coverage with balanced tails = too wide (dispersion)",
       "a persistent below-tail excess (or above-tail) = location or posterior-shape error",
       "failures shared by flat = the common likelihood / tempering",
       "failures only where it fires = borrowing",
       "avoid global narrowing when conditional undercoverage coexists; a score failure limits usefulness even if coverage passes")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v59: {msg}")


def precheck() -> None:
    """What the launcher checks before it starts anything: the W = 0.25 tuned file is the method's with tf.wflat = 0.25 only
    (summarize_v56.check_tuned) and the rules flat original parse to original, flat (borrow_rules.parse_rules)."""
    S6.check_tuned()
    got = [r["label"] for r in BR.parse_rules(LAUNCH_RULES)]
    if got != list(RULES):
        _fail(f"the rules {' '.join(LAUNCH_RULES)} parse to {got}, not {list(RULES)}")


def runs(seeds: Sequence[int] = SEEDS) -> Dict[tuple, str]:
    """{(setting, seed, configuration): file name without .json}."""
    return {(x, s, c): f"{x}_s{s}_{c}" for x in SET1 for s in seeds for c in CFGS}


# ------------------------------------------------------------------------------------------------------------ one record
def check_1d(js: dict, setting: str, seed: int, c: str) -> list:
    """How a JSON's description differs from the run (setting, seed, configuration c) of the specification."""
    cf, st = js.get("config", {}), js.get("streams", [])
    v = cf.get("v44") or {}
    v52 = v.get("v52") or {}
    got = dict(tool=js.get("tool"), grid="grid" in js, design=cf.get("design"),
               cfg={k: x for k, x in (cf.get("cfg") or {}).items() if k != "design"}, kappa=str(cf.get("kappa")),
               gate=cf.get("gate"), s2=v.get("s2"), particles=cf.get("particles"), phases=cf.get("phases"),
               seeds=cf.get("seeds"), horizon=cf.get("horizon"), priors=cf.get("priors"), v42=cf.get("v42"),
               rules=v.get("borrow"), borrow_horizon=v.get("borrow_horizon"), full=v52.get("full"), wflat=v52.get("wflat"),
               eps=v52.get("eps"), settings=js.get("settings"),
               streams=sorted(((x.get("seed"), x.get("phase")) for x in st), key=repr),
               steps=bool(st) and all(isinstance(x.get("steps"), list) for x in st))
    want = dict(tool="calib.recall.quick_theta_screen", grid=False, design="H", cfg=S2.CFG1[setting], kappa="cov-len:4",
                gate=False, s2="floor", particles=1024, phases=["reset", "random"], seeds=[seed], horizon=HORIZON,
                priors=PRIORS, v42=True, rules=list(RULES), borrow_horizon=HORIZON, full=True, wflat=CFGS[c]["wflat"],
                eps=S6.BASE["eps"], settings=S6.settings_of(c), streams=[(seed, "random"), (seed, "reset")], steps=True)
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def _num(rows: list, f) -> np.ndarray:
    return np.array([np.nan if f(r) is None else f(r) for r in rows], float)


def borrow_1d(js: dict) -> SimpleNamespace:
    """Every borrow record of both phases, in the file's order: the query fields, then err, fired, hmass, est, k per rule."""
    R = [r for st in js["streams"] for r in st["borrow"]]
    num = lambda f: _num(R, f)
    return SimpleNamespace(
        phase=[st["phase"] for st in js["streams"] for _ in st["borrow"]], n=num(lambda r: r["n"]), t=num(lambda r: r["t"]),
        seg=num(lambda r: r["seg"]), theta=num(lambda r: r["theta_star"]), elig=np.array([not r["no_hist"] for r in R], bool),
        rev=np.array([r["visit"] == "rev" for r in R], bool), visit_ok=all(r["visit"] in ("rev", "first") for r in R),
        loc=num(lambda r: r["err_local"]), est_loc=num(lambda r: r["est_local"]), dtrue=num(lambda r: r["dtrue_all"]),
        c=num(lambda r: r["c_t"]), kg=num(lambda r: r["k_grid"]),
        err={rl: num(lambda r, rl=rl: r[rl]["err"]) for rl in RULES},
        fired={rl: np.array([r[rl]["fired"] is True for r in R], bool) for rl in RULES},
        hmass={rl: num(lambda r, rl=rl: r[rl]["hmass"]) for rl in RULES},
        est={rl: num(lambda r, rl=rl: r[rl]["est"]) for rl in RULES}, k={rl: num(lambda r, rl=rl: r[rl]["k"]) for rl in RULES})


def borrow_checks(b: SimpleNamespace, W: float) -> list:
    """The borrow records (module text, "borrow")."""
    bad = S6.contents_1d(dict(visit_ok=b.visit_ok, elig=b.elig, dtrue=b.dtrue, n=b.n, loc=b.loc), b.err, b.fired)
    if bad:
        return bad
    e = b.elig
    bad = S6.identities(*({r: v[e] for r, v in y.items()} for y in (b.err, b.fired, b.hmass)), W)
    off = lambda err, est: not np.all(np.abs(err - np.abs(est - b.theta)) <= TOL)
    # the estimates themselves (an error alone would pass an estimate reflected across theta*)
    loc = [f"{r} does not fire and its estimate is not the local estimate" for r in RULES
           if not np.all(np.abs(b.est[r] - b.est_loc)[~b.fired[r]] <= TOL)]
    return bad + loc + [f"errors of {r} are not |estimate - theta*|" for r in RULES if off(b.err[r], b.est[r])] + (
        ["the local error is not |estimate - theta*|"] if off(b.loc, b.est_loc) else [])


def steps_1d(js: dict) -> SimpleNamespace:
    """Every interval record (streams[].steps) of both phases, in the file's order: phase, t, n, seg, visit, rev, x = theta*,
    the local estimate and interval (est_loc, lo_loc, hi_loc), width_t, k_grid; distance's fired, est, lo, hi; the flat
    source's fired, est, lo, hi (in the screen it fires where the grid rule does, as distance, with the local numbers)."""
    S = [s for st in js["streams"] for s in st["steps"]]
    num = lambda f: _num(S, f)
    fired = [s["distance"]["fired"] for s in S]
    return SimpleNamespace(
        phase=[st["phase"] for st in js["streams"] for _ in st["steps"]], t=num(lambda s: s["t"]), n=num(lambda s: s["n"]),
        seg=num(lambda s: s["seg"]), visit=[s["visit"] for s in S], rev=np.array([s["visit"] == "rev" for s in S], bool),
        x=num(lambda s: s["theta_star"]), est_loc=num(lambda s: s["est_local"]), lo_loc=num(lambda s: s["lo_local"]),
        hi_loc=num(lambda s: s["hi_local"]), width=num(lambda s: s["width_t"]), k=num(lambda s: s["k_grid"]),
        fired_raw=fired, fired=np.array([f is True for f in fired], bool), est=num(lambda s: s["distance"]["est"]),
        lo=num(lambda s: s["distance"]["lo"]), hi=num(lambda s: s["distance"]["hi"]),
        flat_fired=[s["flat"]["fired"] for s in S], flat_est=num(lambda s: s["flat"]["est"]),
        flat_lo=num(lambda s: s["flat"]["lo"]), flat_hi=num(lambda s: s["flat"]["hi"]))


def steps_checks(x: SimpleNamespace) -> list:
    """The interval records of one run (module text, "intervals")."""
    if not len(x.t):
        return ["no interval records (streams[].steps)"]
    bad = []
    if not all(v in ("first", "rev") for v in x.visit):
        bad.append("interval records: visits other than rev and first")
    if not all(isinstance(f, bool) for f in x.fired_raw):
        bad.append("interval records: distance's fired is not true or false")
    if not all(np.isfinite(v).all() for v in (x.t, x.n, x.seg, x.x, x.est_loc, x.lo_loc, x.hi_loc, x.width, x.k)):
        bad.append("interval records: a missing or non-finite position, truth, local estimate, local interval, window or k")
        return bad
    if not (np.isin(x.n, np.arange(1, HORIZON + 1)).all()):
        bad.append(f"interval records: n outside 1..{HORIZON}")
    if (x.lo_loc > x.hi_loc).any():
        bad.append("interval records: a local interval with L > U")
    f = x.fired
    if not (np.isfinite(x.est[f]).all() and np.isfinite(x.lo[f]).all() and np.isfinite(x.hi[f]).all()):
        bad.append("interval records: distance fires without its estimate or interval")
    elif (x.lo[f] > x.hi[f]).any():
        bad.append("interval records: distance's interval with L > U")
    if not (np.isnan(x.lo[~f]).all() and np.isnan(x.hi[~f]).all()):
        bad.append("interval records: distance has an interval where it does not fire")
    if [g is True for g in x.flat_fired] != x.fired.tolist() or not all(isinstance(g, bool) for g in x.flat_fired):
        bad.append("interval records: the flat source does not fire where distance does")
    elif not (np.array_equal(x.flat_est[f], x.est_loc[f]) and np.array_equal(x.flat_lo[f], x.lo_loc[f])
              and np.array_equal(x.flat_hi[f], x.hi_loc[f])
              and all(np.isnan(v[~f]).all() for v in (x.flat_est, x.flat_lo, x.flat_hi))):
        bad.append("interval records: the flat source's estimate or interval is not the local one where it fires (or not "
                   "empty elsewhere)")
    return bad


def match(x: SimpleNamespace, b: SimpleNamespace) -> list:
    """How the interval records x of one run fall short of its borrow records b (module text, "matching")."""
    where = {(p, t): i for i, (p, t) in enumerate(zip(b.phase, b.t))}
    want = {(p, t) for p, t, e, n in zip(b.phase, b.t, b.elig, b.n) if e and n <= HORIZON}
    got = list(zip(x.phase, x.t))
    if len(set(got)) != len(got):
        return ["an interval record twice (phase, t)"]
    if set(got) != want:
        return [f"the interval records are not the history-eligible borrow records with n <= {HORIZON} ({len(want - set(got))} "
                f"without an interval record, {len(set(got) - want)} interval records without one)"]
    i = np.array([where[k] for k in got], int)
    bad = []
    if not (np.array_equal(x.n, b.n[i]) and np.array_equal(x.seg, b.seg[i]) and np.array_equal(x.rev, b.rev[i])):
        bad.append("position (n, segment, visit)")
    if not np.array_equal(x.x, b.theta[i]):
        bad.append("truth")
    if not np.all(np.abs(x.est_loc - b.est_loc[i]) <= TOL):
        bad.append("local estimate")
    if not np.array_equal(x.fired, b.fired["original"][i]):
        bad.append("firing (distance against original)")
    elif not np.all(np.abs(x.est - b.est["original"][i])[x.fired] <= TOL):
        bad.append("estimate where it fires (distance against original)")
    if not np.array_equal(x.k, b.kg[i]):
        bad.append("retrieval set size (k_grid)")
    if not np.array_equal(x.width, b.c[i]):
        bad.append("window (width_t against c_t)")
    return [f"the interval records do not match the borrow records: {', '.join(bad)}"] if bad else []


def pair(xa: SimpleNamespace, ba: SimpleNamespace, xb: SimpleNamespace, bb: SimpleNamespace) -> list:
    """Where the configurations w02 (xa, ba) and w25 (xb, bb) of one stream must agree (module text, "pair")."""
    eq = lambda u, v: len(u) == len(v) and np.array_equal(u, v, equal_nan=True)
    same = lambda a, b, ks: all(eq(getattr(a, k), getattr(b, k)) for k in ks)
    parts = dict(queries=xa.phase == xb.phase and same(xa, xb, ("t", "n", "seg", "rev", "width")) and ba.phase == bb.phase
                 and same(ba, bb, ("n", "t", "seg", "elig", "rev", "dtrue", "c")),
                 truth=eq(xa.x, xb.x) and eq(ba.theta, bb.theta),
                 flat_endpoints=same(xa, xb, ("lo_loc", "hi_loc", "est_loc")),
                 flat=eq(ba.err["flat"], bb.err["flat"]) and eq(ba.fired["flat"], bb.fired["flat"])
                 and eq(ba.est["flat"], bb.est["flat"]) and eq(ba.loc, bb.loc) and eq(ba.est_loc, bb.est_loc),
                 retrieval=same(xa, xb, ("fired", "k")) and eq(ba.fired["original"], bb.fired["original"])
                 and eq(ba.k["original"], bb.k["original"]) and eq(ba.kg, bb.kg))
    return [k for k, v in parts.items() if not v]


def per_query(x, lo, hi) -> dict:
    """Per query: coverage, below-tail, above-tail (0 / 1), width and the interval score of [lo, hi] for the truth x."""
    below, above = x < lo, x > hi
    return dict(cov=(~below & ~above).astype(float), below=below.astype(float), above=above.astype(float), width=hi - lo,
                score=(hi - lo) + PEN * (np.maximum(lo - x, 0.0) + np.maximum(x - hi, 0.0)))


def run_1d(xa: SimpleNamespace, xb: SimpleNamespace) -> SimpleNamespace:
    """A run (one seed of one setting, both phases) from the interval records of its w02 (xa) and w25 (xb) configurations: n,
    rev, full (window), fired, x, lo / hi per cell and the per-query measures v[cell]."""
    lo = {FLAT: xa.lo_loc, W02: np.where(xa.fired, xa.lo, xa.lo_loc), W25: np.where(xb.fired, xb.lo, xb.lo_loc)}
    hi = {FLAT: xa.hi_loc, W02: np.where(xa.fired, xa.hi, xa.hi_loc), W25: np.where(xb.fired, xb.hi, xb.hi_loc)}
    return SimpleNamespace(n=xa.n.astype(int), rev=xa.rev.copy(), full=xa.width == 1.0, fired=xa.fired.copy(), x=xa.x.copy(),
                           lo=lo, hi=hi, v={c: per_query(xa.x, lo[c], hi[c]) for c in CELLS})


# ------------------------------------------------------------------------------------------------------------ loading
def load(d: str, seeds: Sequence[int] = SEEDS) -> Dict[str, Dict[int, SimpleNamespace]]:
    """{setting: {seed: run}} of every run, checked (module text)."""
    want = runs(seeds)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out: Dict[str, Dict[int, SimpleNamespace]] = {}
    seen: Dict[tuple, str] = {}
    for p in SET1:
        for s in seeds:
            got = {}
            for c in CFGS:
                n = want[(p, s, c)]
                try:
                    js = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                except ValueError as e:          # a truncated or damaged file
                    _fail(f"{n}.json is not readable JSON: {e}")
                bad = check_1d(js, p, s, c) or S6.layout_1d(js)
                if not bad:
                    try:
                        b, x = borrow_1d(js), steps_1d(js)
                    except (KeyError, TypeError, AttributeError, ValueError) as e:
                        bad = [f"a borrow or interval record without a field ({e!r})"]
                if not bad:
                    bad = borrow_checks(b, CFGS[c]["wflat"]) or steps_checks(x) or match(x, b)
                if bad:
                    _fail(f"{n}.json is not that run: " + "; ".join(bad))
                o = seen.setdefault((p, c, b.err["flat"].tobytes()), n)
                if o != n:
                    _fail(f"{o} and {n} are the same stream")
                got[c] = (x, b)
            bad = pair(*got["w02"], *got["w25"])
            if bad:
                _fail(f"{want[(p, s, 'w25')]}.json and its w02 pair differ where W cannot act: {', '.join(bad)}")
            out.setdefault(p, {})[s] = run_1d(got["w02"][0], got["w25"][0])
    recur = tuple(p for p in SET1 if any(q.rev.any() for q in out[p].values()))
    if recur != RECUR1:
        _fail(f"the settings with revisits are {' '.join(recur) or 'none'}, not {' '.join(RECUR1)} (reading 2's visits)")
    return out


# ------------------------------------------------------------------------------------------------------------ measures
_mean, over = S6._mean, S6.over


def qmask(q: SimpleNamespace, ng: str, vis: str = "all", fired=None, window=None) -> np.ndarray:
    """The queries of an n group, a visit, fired or not (None: both) and a window (None: both)."""
    m = np.isin(q.n, NG[ng]) & S6.vmask(q, vis)
    if fired is not None:
        m = m & (q.fired == (fired == "fired"))
    if window is not None:
        m = m & (q.full == (window == "full"))
    return m


def finish(out: dict, vals: dict, cnt: dict) -> dict:
    """Adds the tail difference (below - above of the means, also per seed), the seed values and the counts."""
    vals["diff"] = {s: vals["below"][s] - vals["above"][s] for s in vals["below"]}
    out["diff"] = out["below"] - out["above"]
    return dict(out, seeds=vals, **cnt)


def block(R: Dict[int, SimpleNamespace], cell: str, ng: str, vis: str = "all", fired=None, window=None) -> dict:
    """One setting: per seed (both phases pooled) the mean of each measure over the masked queries; over the seeds the mean
    (module text); counts pooled over the seeds."""
    vals = {k: {} for k in MEAS}
    cnt = dict.fromkeys(COUNTS, 0)
    for s in sorted(R):
        q = R[s]
        m = qmask(q, ng, vis, fired, window)
        v = q.v[cell]
        for k in MEAS:
            vals[k][s] = float(np.mean(v[k][m])) if m.any() else NAN
        cnt["queries"] += int(m.sum())
        cnt["fired"] += int((q.fired & m).sum())
        cnt["miss_below"] += int(v["below"][m].sum())
        cnt["miss_above"] += int(v["above"][m].sum())
    return finish({k: over(vals[k]) for k in MEAS}, vals, cnt)


def combine(blocks: Dict[str, dict]) -> dict:
    """Settings weighted equally: the mean over the settings of their values (seed means) and, per seed, of their seed values;
    settings without such a query left out (settings: those with one)."""
    seeds = sorted({s for b in blocks.values() for s in b["seeds"]["cov"]})
    vals = {k: {s: _mean([b["seeds"][k].get(s, NAN) for b in blocks.values()]) for s in seeds} for k in MEAS}
    out = finish({k: _mean([b[k] for b in blocks.values()]) for k in MEAS}, vals,
                 {k: sum(b[k] for b in blocks.values()) for k in COUNTS})
    out["settings"] = [k for k, b in blocks.items() if b["queries"]]
    return out


def visits(k: str) -> tuple:
    """The visits of a setting's rows: rev and all only where it has revisits (H, P)."""
    return VIS if k in RECUR1 else ("first",)


def paired_seeds(a: dict, b: dict) -> dict:
    """{measure: agg of the per-seed differences a - b (ties |d| < 1e-9 at 0)}."""
    return {k: agg({s: float(untie(a["seeds"][k][s] - b["seeds"][k][s])) for s in a["seeds"][k]}) for k in PMEAS}


def measures(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """Every measure (module text): sv[setting][visit][n group][cell], agg[visit][n group][cell]; fired[fired / not fired] and
    window[full / partial] with their aggregates (n = 1..3, 4..6); pairs."""
    sv = {k: {v: {ng: {c: block(X[k], c, ng, v) for c in CELLS} for ng in NGS} for v in VIS} for k in SET1}
    ag = {v: {ng: {c: combine({k: sv[k][v][ng][c] for k in SET1}) for c in CELLS} for ng in NGS} for v in VIS}
    fs = {f: {k: {v: {ng: {c: block(X[k], c, ng, v, fired=f) for c in CELLS} for ng in (PRIMARY, SECONDARY)} for v in VIS}
              for k in SET1} for f in FIRED}
    fa = {f: {v: {ng: {c: combine({k: fs[f][k][v][ng][c] for k in SET1}) for c in CELLS} for ng in (PRIMARY, SECONDARY)}
              for v in VIS} for f in FIRED}
    ws = {w: {k: {ng: {c: block(X[k], c, ng, "all", window=w) for c in CELLS} for ng in (PRIMARY, SECONDARY)} for k in SET1}
          for w in WINDOWS}
    wa = {w: {ng: {c: combine({k: ws[w][k][ng][c] for k in SET1}) for c in CELLS} for ng in (PRIMARY, SECONDARY)}
          for w in WINDOWS}
    pairs = {f"{a} - {b}": dict(aggregate={v: {ng: paired_seeds(ag[v][ng][a], ag[v][ng][b]) for ng in (PRIMARY, SECONDARY)}
                                           for v in VIS},
                                settings={k: {v: {ng: paired_seeds(sv[k][v][ng][a], sv[k][v][ng][b]) for ng in (PRIMARY, SECONDARY)}
                                              for v in visits(k)} for k in SET1})
             for a, b in PAIRS}
    return dict(sv=sv, agg=ag, fired=fs, fired_agg=fa, window=ws, window_agg=wa, pairs=pairs)


# ------------------------------------------------------------------------------------------------------------ readings
def cond(reading: str, scope: str, what: str, value, op: str, limit) -> dict:
    """One condition; op "in" (limit (a, b)), "<=", ">=" or "<" with the tolerance TOL (summarize_v53); nan fails."""
    if op == "in":
        met, limit = Z.ge(value, limit[0]) and Z.le(value, limit[1]), [float(limit[0]), float(limit[1])]
    else:
        met, limit = {"<=": Z.le, ">=": Z.ge, "<": Z.lt}[op](value, limit), float(limit)
    return dict(reading=reading, scope=scope, what=what, value=float(value), op=op, limit=limit, met=bool(met))


def marginal_ok(c: float, b: float, a: float) -> bool:
    """Reading 1's four conditions on one (coverage, below, above)."""
    return bool(Z.ge(c, LIMITS["cov"][0]) and Z.le(c, LIMITS["cov"][1]) and Z.ge(b, LIMITS["tail"][0])
                and Z.le(b, LIMITS["tail"][1]) and Z.ge(a, LIMITS["tail"][0]) and Z.le(a, LIMITS["tail"][1])
                and Z.le(abs(b - a), LIMITS["diff"]))


def reading1(A: dict, r: str = "1") -> tuple:
    """Marginal calibration on an aggregate A (combine): the four conditions, and the seeds whose aggregate meets all four."""
    L = LIMITS
    cs = [cond(r, "aggregate", "coverage", A["cov"], "in", L["cov"]),
          cond(r, "aggregate", "below-tail (x < L)", A["below"], "in", L["tail"]),
          cond(r, "aggregate", "above-tail (x > U)", A["above"], "in", L["tail"]),
          cond(r, "aggregate", "abs(below - above)", abs(A["below"] - A["above"]), "<=", L["diff"])]
    per = {s: dict(cov=A["seeds"]["cov"][s], below=A["seeds"]["below"][s], above=A["seeds"]["above"][s],
                   diff=A["seeds"]["below"][s] - A["seeds"]["above"][s],
                   met=marginal_ok(A["seeds"]["cov"][s], A["seeds"]["below"][s], A["seeds"]["above"][s]))
           for s in A["seeds"]["cov"]}
    cs.append(cond(r, "seeds", "seeds whose aggregate meets all four", sum(x["met"] for x in per.values()), ">=", L["seeds"]))
    return cs, per


def reading2(M: dict, cell: str = W25, r: str = "2") -> list:
    """Heterogeneity: every setting x visit (first; rev in H and P; n = 1..3) and every marginal n = 1, 2, 3."""
    cs = []
    rows = [(f"{k} {v}", M["sv"][k][v][PRIMARY][cell]) for k in SET1 for v in ("first",) + (("rev",) if k in RECUR1 else ())]
    rows += [(f"n = {n}", M["agg"]["all"][str(n)][cell]) for n in NG[PRIMARY]]
    for scope, x in rows:
        cs += [cond(r, scope, "coverage", x["cov"], "in", LIMITS["het_cov"]),
               cond(r, scope, "abs(below - above)", abs(x["below"] - x["above"]), "<=", LIMITS["het_diff"])]
    return cs


def reading3(A: dict, F: dict) -> tuple:
    """Usefulness of the aggregate A against flat's F: width, score (0.95 x flat's), seeds with a lower score than flat's."""
    cs = [cond("3", "aggregate", "mean width against flat's", A["width"], "<=", F["width"]),
          cond("3", "aggregate", "mean interval score against 0.95 x flat's", A["score"], "<=", LIMITS["score"] * F["score"])]
    per = {s: dict(score=A["seeds"]["score"][s], flat=F["seeds"]["score"][s],
                   lower=Z.lt(A["seeds"]["score"][s], F["seeds"]["score"][s])) for s in A["seeds"]["score"]}
    cs.append(cond("3", "seeds", "seeds whose aggregate score is below flat's", sum(x["lower"] for x in per.values()), ">=",
                   LIMITS["seeds"]))
    return cs, per


def readings(M: dict) -> dict:
    """Readings 1-3 on (0.45, 0.25), primary queries, and the statement; the score against (0.45, 0.02) without a role."""
    A, F, B = (M["agg"]["all"][PRIMARY][c] for c in (W25, FLAT, W02))
    r1, s1 = reading1(A)
    r2 = reading2(M)
    r3, s3 = reading3(A, F)
    passed = {k: all(c["met"] for c in x) for k, x in (("1", r1), ("2", r2), ("3", r3))}
    every = all(passed.values())
    failed = [f"{c['reading']} {c['scope']}: {c['what']}" for c in r1 + r2 + r3 if not c["met"]]
    off = [k for k, v in passed.items() if not v]
    statement = CLAIM if every else f"{NOCLAIM}: reading{'s' * (len(off) > 1)} {', '.join(off)} not met"
    w02 = dict(role="reported, no role", score=A["score"], w02=B["score"], ratio=A["score"] / B["score"] if B["score"] else NAN,
               seeds={s: A["seeds"]["score"][s] / B["seeds"]["score"][s] if B["seeds"]["score"][s] else NAN
                      for s in A["seeds"]["score"]})
    return dict(conditions=r1 + r2 + r3, passed=passed, all=every, failed=failed, statement=statement, seeds1=s1, seeds3=s3,
                against_w02=w02)


def directions(b: dict) -> list:
    """The directions (DIRS, in that order) in which a block fails reading 1's four aggregate conditions (TOL; a nan value
    fails without a direction: "<measure> nan")."""
    L, d = LIMITS, b["below"] - b["above"]
    tests = ((b["cov"], Z.lt(b["cov"], L["cov"][0]), Z.gt(b["cov"], L["cov"][1]), "coverage"),
             (b["below"], Z.gt(b["below"], L["tail"][1]), Z.lt(b["below"], L["tail"][0]), "below-tail"),
             (b["above"], Z.gt(b["above"], L["tail"][1]), Z.lt(b["above"], L["tail"][0]), "above-tail"),
             (d, Z.gt(d, L["diff"]), Z.lt(d, -L["diff"]), "below - above"))
    out = []
    for i, (v, one, two, name) in enumerate(tests):
        out += [DIRS[2 * i]] if one else []
        out += [DIRS[2 * i + 1]] if two else []
        out += [f"{name} nan"] if v != v else []
    return out


def aids(M: dict) -> dict:
    """Interpretation aids (descriptive, no role; consultation 16; aggregate, all visits, n = 1..3): readings 1 and 2's
    conditions on flat and (0.45, 0.02); reading 1's on the fired and not-fired queries of (0.45, 0.25) and of flat (not
    fired: the same intervals); the failure directions of each (directions); pattern flags of (0.45, 0.25): too wide =
    coverage above 0.93 with |below - above| <= 0.03; below (above) excess = below - above above 0.03 (below -0.03) in the
    aggregate and in at least two seeds; shared by flat = its failure directions that flat has too (all queries); where it
    fires (paired) = its failure directions that it has on the fired queries and flat on the same fired queries has not;
    fired_paired = the paired fired-only differences (0.45, 0.25) minus flat of below, above and below - above (agg of the
    per-seed differences, with both cells' values)."""
    out = {"cells": {}, "fired": {}, "directions": {}}
    for c in (FLAT, W02, W25):
        r1, s1 = reading1(M["agg"]["all"][PRIMARY][c])
        r2 = reading2(M, c)
        out["cells"][c] = dict(r1=r1, r2=r2, r2_met=sum(x["met"] for x in r2), r2_n=len(r2))
        out["directions"][c] = directions(M["agg"]["all"][PRIMARY][c])
    for f in FIRED:
        for c in (W25, FLAT):
            out["fired"][f"{c}, {f}"] = reading1(M["fired_agg"][f]["all"][PRIMARY][c])[0]
            out["directions"][f"{c}, {f}"] = directions(M["fired_agg"][f]["all"][PRIMARY][c])
    A = M["agg"]["all"][PRIMARY][W25]
    d = A["below"] - A["above"]
    ds = {s: A["seeds"]["below"][s] - A["seeds"]["above"][s] for s in A["seeds"]["below"]}
    mine, dr = out["directions"][W25], out["directions"]
    out["flags"] = {
        "too wide (coverage above 0.93, balanced tails)": bool(Z.gt(A["cov"], LIMITS["cov"][1]) and Z.le(abs(d), LIMITS["diff"])),
        "below-tail excess (aggregate and >= 2 seeds)": bool(Z.gt(d, LIMITS["diff"])
                                                             and sum(Z.gt(v, LIMITS["diff"]) for v in ds.values()) >= 2),
        "above-tail excess (aggregate and >= 2 seeds)": bool(Z.lt(d, -LIMITS["diff"])
                                                             and sum(Z.lt(v, -LIMITS["diff"]) for v in ds.values()) >= 2),
        "reading 1 failures shared by flat (same direction)": [x for x in mine if x in dr[FLAT]],
        "reading 1 failures where it fires (paired: flat on the same fired queries does not fail so)":
            [x for x in mine if x in dr[f"{W25}, fired"] and x not in dr[f"{FLAT}, fired"]]}
    R, F = (M["fired_agg"]["fired"]["all"][PRIMARY][c] for c in (W25, FLAT))
    sv = lambda b, k: ({s: b["seeds"]["below"][s] - b["seeds"]["above"][s] for s in b["seeds"]["below"]} if k == "diff"
                       else b["seeds"][k])
    out["fired_paired"] = {}
    for k in ("below", "above", "diff"):
        r, f = sv(R, k), sv(F, k)
        out["fired_paired"][k] = dict(agg({s: float(untie(r[s] - f[s])) for s in r}), rule=R["below"] - R["above"] if k == "diff"
                                      else R[k], flat=F["below"] - F["above"] if k == "diff" else F[k])
    return out


# ------------------------------------------------------------------------------------------------------------ output
def cs5(b: dict) -> str:
    """coverage / below / above / width / score [misses below/above] of a block; '-' without a query."""
    if not b["queries"]:
        return "-"
    return " / ".join(f4(b[k]) for k in MEAS) + f" [{b['miss_below']}/{b['miss_above']}]"


def sd4(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:+.4f}"


def lim(c: dict) -> str:
    return f"in [{c['limit'][0]:g}, {c['limit'][1]:g}]" if c["op"] == "in" else (
        f"{c['op']} {c['limit']:g}" if "seeds" in c["scope"] else f"{c['op']} {f4(c['limit'])}")


def val(c: dict) -> str:
    return f"{c['value']:.0f}" if c["scope"] == "seeds" else f4(c["value"])


def seedtxt(d: dict, fmt=f4) -> str:
    return ", ".join(fmt(v) for v in d.values())


def tables(M: dict, R: dict, AI: dict, dev: str, nruns: int, seeds: Sequence[int]) -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.9: calibration audit of the 1-D recall prior (eps 0.45, W 0.25)", "",
          (f"**{dev}** " if dev else "") + f"{nruns} runs: eight settings x {len(seeds)} stream seeds "
          f"({', '.join(map(str, seeds))}) x two configurations (W = 0.02, 0.25; eps 0.45). Specification docs/notes/v59_spec.md; "
          "definitions calib/recall/summarize_v59.py. An audit: no method selection, veto, threshold search or recalibration. "
          "Interval [L, U] = the central 90 % filtered theta interval after batch t (weighted Q05 / Q95; the only interval the "
          "1-D screen records); x = theta* at batch t. Every history-eligible query, fired or not; primary n = 1..3, secondary "
          "4..6. Seeds: phases pooled; settings weighted equally. Score S = (U - L) + 20 [(L - x)+ + (x - U)+]. No PIT: the "
          "two tails are the PIT diagnostic. Screening evidence: three seeds of one generator.", "",
          "| cell | interval | role |", "|---|---|---|",
          f"| {FLAT} | lo_local / hi_local (both configurations, identical) | {ROLE[FLAT]} |",
          f"| {W02} | distance.lo / hi of w02 where it fires, else local | {ROLE[W02]} |",
          f"| {W25} | distance.lo / hi of w25 where it fires, else local | {ROLE[W25]} |",
          "", "## Readings ((0.45, 0.25), n = 1..3)", "",
          f"Statement: **{R['statement']}**. Readings met: " + ", ".join(f"{k} {yn[v]}" for k, v in R["passed"].items()) + "."]
    md += table(["reading", "scope", "what", "value", "limit", "met"],
                [[c["reading"], c["scope"], c["what"], val(c), lim(c), yn[c["met"]]] for c in R["conditions"]])
    md += ["Reading 1 per seed (the seed's aggregate):"]
    md += table(["seed", "coverage", "below", "above", "below - above", "all four met"],
                [[str(s), f4(x["cov"]), f4(x["below"]), f4(x["above"]), sd4(x["diff"]), yn[x["met"]]] for s, x in R["seeds1"].items()])
    md += ["Reading 3 per seed (the seed's aggregate score):"]
    md += table(["seed", "score (0.45, 0.25)", "score flat", "below flat's"],
                [[str(s), f4(x["score"]), f4(x["flat"]), yn[x["lower"]]] for s, x in R["seeds3"].items()])
    w = R["against_w02"]
    md += [f"Score against W = 0.02 (reported, no role): (0.45, 0.25) {f4(w['score'])}, (0.45, 0.02) {f4(w['w02'])}, ratio "
           f"{f4(w['ratio'])} (per seed {seedtxt(w['seeds'])}).", ""]
    md += ["## Interpretation aids (descriptive, no role)", "", "Consultation 16: " + "; ".join(KEY) + ".", ""]
    md += table(["pattern of (0.45, 0.25) (module text, aids)", "value"],
                [[k, (", ".join(v) or "none") if isinstance(v, list) else yn[v]] for k, v in AI["flags"].items()])
    fp = AI["fired_paired"]
    md += ["Paired on the fired queries (aggregate, all visits, n = 1..3), (0.45, 0.25) minus flat: "
           + "; ".join(f"{w} {sd4(fp[k]['mean'])} ((0.45, 0.25) {sd4(fp[k]['rule'])}, flat {sd4(fp[k]['flat'])}; 95 % t "
                       f"[{sd4(fp[k]['lo'])}, {sd4(fp[k]['hi'])}], sign-flip p {f4(fp[k]['p'])})"
                       for k, w in (("diff", "below - above"), ("below", "below"), ("above", "above"))) + ".", ""]
    rows = []
    for c, x in AI["cells"].items():
        rows.append([c, "all queries"] + [f"{val(z)} ({yn[z['met']]})" for z in x["r1"]] + [f"{x['r2_met']}/{x['r2_n']}",
                                                                                            ", ".join(AI["directions"][c]) or "none"])
    for f, cs in AI["fired"].items():
        c, q = f.rsplit(", ", 1)
        rows.append([c, f"{q} only"] + [f"{val(z)} ({yn[z['met']]})" for z in cs]
                    + ["-", ", ".join(AI["directions"][f]) or "none"])
    md += ["Readings 1 and 2's conditions on other cells and on the fired / not fired queries (aggregate, n = 1..3; not fired: "
           "(0.45, 0.25)'s intervals are flat's), with the directions of reading 1's failures:"]
    md += table(["cell", "queries", "coverage", "below", "above", "abs(below - above)", "seeds (all four)",
                 "reading 2 conditions met", "failure directions"], rows)
    md += ["## Aggregate: eight settings weighted equally", "",
           "Per cell: settings with such queries, queries (fired) pooled, the measures (seed means of the settings, then their "
           "mean), coverage and score per seed. rev: H and P only."]
    rows = []
    for ng in NGS:
        for v in VIS:
            for c in CELLS:
                x = M["agg"][v][ng][c]
                rows.append([ng, v, c, str(len(x["settings"])), f"{x['queries']} ({x['fired']})", f4(x["cov"]), f4(x["below"]),
                             f4(x["above"]), sd4(x["diff"]), f4(x["width"]), f4(x["score"]), seedtxt(x["seeds"]["cov"]),
                             seedtxt(x["seeds"]["score"])])
    md += table(["n", "visit", "cell", "settings", "queries (fired)", "coverage", "below", "above", "below - above", "width",
                 "score", "coverage per seed", "score per seed"], rows)
    head = ["setting", "visit", "n", "queries (fired)"] + list(CELLS)
    note = (" Each cell: coverage / below / above / width / score [misses below/above], seed means (both phases pooled within a "
            "seed); '-' = no such query.")
    md += ["## By setting and visit", "", "n = 1..3 (primary) and 4..6 (secondary)." + note]
    md += table(head, [[k, v, ng, f"{M['sv'][k][v][ng][FLAT]['queries']} ({M['sv'][k][v][ng][FLAT]['fired']})"]
                       + [cs5(M["sv"][k][v][ng][c]) for c in CELLS] for k in SET1 for v in visits(k) for ng in (PRIMARY, SECONDARY)])
    md += ["## By setting, visit and n", "", "n = 1..6 one by one." + note]
    md += table(head, [[k, v, ng, f"{M['sv'][k][v][ng][FLAT]['queries']} ({M['sv'][k][v][ng][FLAT]['fired']})"]
                       + [cs5(M["sv"][k][v][ng][c]) for c in CELLS] for k in SET1 for v in visits(k) for ng in NGS[2:]])
    md += ["## Fired-only and not fired", "",
           "Queries where original fires (fired) or not (the retrieval is the same in both configurations; where it does not "
           "fire every cell's interval is flat's)." + note]
    md += table(["setting", "visit", "n", "queries fired / not fired", "fired: flat", f"fired: {W02}", f"fired: {W25}", f"not fired: {W25}"],
                [["aggregate", v, ng, f"{M['fired_agg']['fired'][v][ng][FLAT]['queries']} / "
                                      f"{M['fired_agg']['not fired'][v][ng][FLAT]['queries']}"]
                 + [cs5(M["fired_agg"]["fired"][v][ng][c]) for c in CELLS] + [cs5(M["fired_agg"]["not fired"][v][ng][W25])]
                 for v in VIS for ng in (PRIMARY, SECONDARY)]
                + [[k, v, ng, f"{M['fired']['fired'][k][v][ng][FLAT]['queries']} / "
                              f"{M['fired']['not fired'][k][v][ng][FLAT]['queries']}"]
                   + [cs5(M["fired"]["fired"][k][v][ng][c]) for c in CELLS] + [cs5(M["fired"]["not fired"][k][v][ng][W25])]
                   for k in SET1 for v in visits(k) for ng in (PRIMARY, SECONDARY)])
    md += ["## Full / partial window of the query's batch", "",
           "Full = the input window of batch t is [0, 1]; partial = narrower (P settings: every batch). All visits." + note]
    md += table(["setting", "window", "n", "queries (fired)"] + list(CELLS),
                [["aggregate", w_, ng, f"{M['window_agg'][w_][ng][FLAT]['queries']} ({M['window_agg'][w_][ng][FLAT]['fired']})"]
                 + [cs5(M["window_agg"][w_][ng][c]) for c in CELLS] for w_ in WINDOWS for ng in (PRIMARY, SECONDARY)]
                + [[k, w_, ng, f"{M['window'][w_][k][ng][FLAT]['queries']} ({M['window'][w_][k][ng][FLAT]['fired']})"]
                   + [cs5(M["window"][w_][k][ng][c]) for c in CELLS] for k in SET1 for w_ in WINDOWS for ng in (PRIMARY, SECONDARY)])
    md += ["## Paired seed differences", "",
           "Per seed (the seed's value: of the setting, or of the aggregate over the settings), (0.45, 0.25) minus flat and minus "
           "(0.45, 0.02): mean [95% t interval] sign-flip p (seed values); |difference| < 1e-9 counts as 0."]
    rows = []
    for pr, P in M["pairs"].items():
        for v in VIS:
            for ng in (PRIMARY, SECONDARY):
                rows.append(["aggregate", v, ng, pr] + [dcell(P["aggregate"][v][ng][k]) for k in PMEAS])
        for k in SET1:
            for v in visits(k):
                for ng in (PRIMARY, SECONDARY):
                    rows.append([k, v, ng, pr] + [dcell(P["settings"][k][v][ng][m]) for m in PMEAS])
    md += table(["setting", "visit", "n", "pair", "coverage", "below", "above", "below - above", "width", "score"], rows)
    return "\n".join(md).rstrip() + "\n"


def in_study(folder) -> bool:
    """folder is the study folder DIR (from the repository root) or inside it: real paths compared without case (the volume may
    ignore case; a part that does not exist keeps the case it is written in), and, when the study folder exists, folder and
    each of its existing ancestors against it by identity (os.path.samefile)."""
    study = D.ROOT / DIR
    f, s = os.path.realpath(folder), os.path.realpath(study)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    if study.is_dir():
        p = Path(f)
        return any(q.exists() and os.path.samefile(q, study) for q in (p, *p.parents))
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 48 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="a development set: these stream seeds")
    a = ap.parse_args(argv)
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None else f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}): not the study's runs."
    if dev and in_study(a.out or a.dir):
        raise SystemExit(f"summarize_v59: a development summary (--seeds) may not write to the study folder {DIR} or inside it "
                         f"({a.out or a.dir}); give --out.  Nothing written.")
    precheck()
    X = load(a.dir, seeds)
    M = measures(X)
    R, AI = readings(M), aids(M)
    md, out = tables(M, R, AI, dev, len(runs(seeds)), seeds), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds),
                                                        cells={c: list(v) for c, v in CELLS.items()}, limits=LIMITS, tol=TOL,
                                                        readings=R, aids=AI, measures=M))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
