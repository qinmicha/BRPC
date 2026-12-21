"""Summary of v5.11, the v5.8 veto under sharp 1-D likelihoods, the final 1-D screen (specification docs/notes/v511_spec.md,
binding; design in consultation 20 of the consultation log in docs/notes).  No threshold search, no rescue variants, no reversal of
the l1k4 verdict.  Run from the repository root:

    python -m calib.recall.summarize_v511 [--dir figs/recall/s11/v5.11] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v511 --dir <runs> --seeds 999         (a development set, marked as such; never written
                                                                            to the study folder or inside it)

Input: the 48 JSONs of figs/recall/logs/s11_v511_run.sh: the eight 1-D settings of v5.9 / v5.10 (calib/recall/quick_theta_screen.py
with the options of s10: 1024 particles, both phases, --borrow_horizon 6 --borrow_full --horizon 6 --steps --priors distance all
flat --by_n --v44, the W = 0.25 tuned file figs/recall/s06/tuned_v56_wflat0.25.json), --borrow flat original wflat:0.02
mix:log:0, stream seeds 1120-1122, in two arms (v5.10's of these names; summarize_v510 module text for what the options do):
  l0k0    --lam 0 --kappa cov-len:0 --s2 floor      correct simulator, no tempering: PRIMARY
  l1k0    --lam 1 --kappa cov-len:0 --s2 floor      discrepant simulator, no tempering: diagnostic
File names <setting>_s<seed>_<arm>.json.  No new screen code.  W = 0.25 and the W = 0.02 reference come from the same runs: the
screen evaluates the four rules per run (wflat:0.02 = original of a W = 0.02 run number for number: test_v58); its intervals
(streams[].steps) are of the run's own W only (distance = original's), so (0.45, 0.02) is an MAE reference without an interval.
Cells:
  flat          lo_local / hi_local; error and estimate of flat
  (0.45, 0.25)  the fixed rule = original: distance.lo / hi where original fires, else local
  veto          the unchanged v5.8 veto (summarize_v58.veto_choice / compose, imported, not copied): original's value (error,
                estimate, and here its saved 90 % interval = distance's) iff original fires and lam of mix:log:0 > 1/3
                (= log Z_n(R_n) - log Z_n(U) > log(1/2) = posterior history mass h > 1/2: summarize_v58, Amendment 2 of
                docs/notes/v58_spec.md); else flat's.  Queries n > 6 (MAE only): the segment's n = 6 choice.  The choice is made on
                the borrow records (all of a phase) and read at the interval record of the same phase and t.
  (0.45, 0.02)  wflat:0.02: MAE only (reading 4's reference).
Stops, naming the run, if one is missing or
  settings      is not the run of its name: v5.10's description of its arm (summarize_v510.check_run: v5.9's description with the
                arm's lam, kappa and s2) with the rules original flat wflat:0.02 mix:log:0 and lambda_0 = 1/2;
  records       summarize_v59's checks fail (layout, borrow records of original and flat, interval records, matching), or the
                records of wflat:0.02 and mix:log:0 (identities as summarize_v58: they fire exactly where original does, nowhere
                without history; where they do not fire they are flat's error and the local estimate; history mass 0.98 and
                0.375 where they fire, 0 elsewhere; lam in [0, 1], finite, 0 where original does not fire; mix's estimate (1 -
                lam) flat + lam original (1e-9); est_rec original's estimate where it fires (exactly), none elsewhere; every
                error |estimate - theta*| within TOL); an interval record's N_t is not its borrow record's;
  design        the rebuilt design disagrees with the records (summarize_v510.design_checks) or an s_t^2 report is incomplete
                (summarize_v510.s2_checks);
  arms          the two arms of a stream differ in the queries (phase, t, n, segment, visit, window width, N_t) or the truth (the
                retrieval may differ: no common random numbers across lam);
  repeats       another run of its setting and arm has flat's errors;
  revisits      the settings with revisits are not H and P.
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Measures (interval cells flat, (0.45, 0.25), veto; theta units): v5.9's (summarize_v59 module text: per query coverage, below,
above, width, interval score S = (U - L) + 20 [(L - x)+ + (x - U)+]; a run = one seed of one setting, both phases pooled; a
setting's value = the mean over the seeds; the aggregate = the mean over the settings with such a query, settings weighted equally;
a seed's aggregate = the mean over the settings of their values in that seed), by visit (first, rev in H and P, all) x n (1..6,
1-3, 4-6), per setting and aggregate.  MAE (reading 4): v5.8's 1-D measures (summarize_v56.measure: early n <= 3, every borrow
record with history).
Readings (fixed before the runs; tolerance TOL = 1e-9 of summarize_v53: "<=" is <= x + TOL, ">=" is >= x - TOL, "<" is < x -
TOL, ">" is > x + TOL, "in [a, b]" both; nan fails).  Readings 1 and 2 on l0k0 (primary) decide; on l1k0 reported, no role:
  1  mitigation, first visits n = 1, the aggregate over all eight settings (v5.9 aggregation), 90 % interval score:
     premise  S_fixed > S_flat + 1e-9 (a positive excess to mitigate; without it reading 1 is not met: nothing to mitigate,
              and no share removed is reported: Amendment 1);
     a  (S_fixed - S_veto) >= 0.5 (S_fixed - S_flat);
     b  the veto's score below (<) the fixed rule's in at least two seeds' aggregates;
     c  the veto's coverage >= 0.84.
  2  revisit retention, H and P combined (the mean of the two settings' values: v5.9 aggregation), early n <= 3, revisits:
     gain = S_flat - S_cell; gain(veto) >= (2/3) max(0, gain(fixed)) (the fixed rule's gain positive: two thirds of it; else
     the veto's gain >= 0).  The number of blocked revisits in this scope is reported: where the veto blocks none, its decisions
     there are the fixed rule's, the two gains are identical, and reading 2 reduces to a nonnegative fixed gain (equal negative
     gains are not met); a pass there is preservation by identical decisions, not an improvement by the veto (Amendment 1).
  3  calibration and usefulness: v5.9's readings 1-3 (summarize_v59.reading1 / reading2 / reading3, unchanged: n = 1..3, all
     visits) on the veto and on the fixed rule, against flat, in both arms.  v5.9's "score against (0.45, 0.02)" is not
     available (no W = 0.02 interval: above).
  4  v5.8's 1-D MAE adoption checks (summarize_v58.first_ratio_cond, gain_cond and its eight-setting condition), reported, in
     both arms: first ratio of the veto <= 1.02 in each setting; revisit gain of the veto >= (2/3) max(0, gain of (0.45, 0.02))
     in H and P; mean over the eight settings of the early MAE ratio (all visits) of the veto below (<) that of (0.45, 0.25).
Claims (decided in l0k0, the primary configuration; Amendment 1): readings 1 and 2 met = a narrow negative-transfer
mitigation claim under sharp likelihoods.  Readings 1 and 2 and v5.9's readings 1-3 of the veto, all in l0k0, support a
calibration-and-usefulness claim for the veto limited to the correct simulator (l0k0).  A claim spanning both configurations
also needs v5.9's readings 1-3 of the veto in l1k0 (calibration_both; l1k0's readings 1 and 2 have no role).  The fixed rule is
a comparator only.
Reported, no role:
  veto counts     per arm, setting (and pooled), visit and n = 1..6 / early (summarize_v58.counts): eligible, H (original
                  fires), borrows, blocked (H and lam <= 1/3) and of the blocked lost (beneficial match blocked: original's error
                  below flat's by more than 1e-9) / avoided (harmful match blocked) / ties; lam < 1/5, |lam - 1/3| < 1e-9; and
                  summarize_v58.lost (early MAE given up / avoided by blocking).
  blocked by score  the same on the interval queries (n <= 6) by the interval score: of the blocked, harmful (S_fixed > S_flat
                  by more than 1e-9: blocking helped), beneficial (S_fixed < S_flat: blocking hurt), ties; of the borrowed alike;
                  and the score changes of the veto against the fixed rule they carry (mean over the queries, pooled).
                  Pooled over seeds and settings, so descriptive only (Amendment 1): beside each row the equally weighted veto -
                  fixed (v5.9 aggregation), and the equally weighted decomposition of veto - fixed per visit and n (by setting,
                  by the veto's state); the claims use the equally weighted aggregates.
  decomposition   the aggregate differences veto - fixed, veto - flat and fixed - flat of the score in a scope (first visits n =
                  1; revisits n <= 3 in H and P; all visits n <= 3), split additively by setting (its difference / the number of
                  settings with such queries), by batch size N_t of the query's batch, by visit, by borrow state (veto borrows /
                  blocked / original does not fire), and the score into width + 20 x below-miss + 20 x above-miss: per run the sum
                  over the part's queries over the run's number of queries in the scope, the seed mean, the setting mean (the
                  parts add up to the aggregate difference).
  oracle          (consultation 20) per first-visit n = 1 query the lower-scoring of the two saved intervals (fixed, flat),
                  the fixed rule's elsewhere: its aggregate score over n = 1..3, all visits, over flat's.
Screening evidence: three seeds of one generator.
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
from . import summarize_v53 as Z
from . import summarize_v56 as S6
from . import summarize_v58 as S8
from . import summarize_v59 as S9
from . import summarize_v510 as S10
from .summarize_v52 import agg, dcell, f4, untie

VERSION = "v5.11 summary"
DIR = "figs/recall/s11/v5.11"
SEEDS = (1120, 1121, 1122)
ARMS = {a: dict(S10.ARMS[a]) for a in ("l0k0", "l1k0")}
LABEL = {"l0k0": "lam 0, cov-len:0, floor (correct simulator, no tempering): PRIMARY",
         "l1k0": "lam 1, cov-len:0, floor (discrepant simulator, no tempering): diagnostic"}
PRIM, DIAG = "l0k0", "l1k0"
RULES = ("original", "flat", "wflat:0.02", "mix:log:0")             # of every run, in the record's order
LAUNCH_RULES = ("flat", "original", "wflat:0.02", "mix:log:0")      # --borrow of the launcher
LAM, W = S8.LAM, S8.W                            # mix:log:0; W = 0.25 (tf.wflat of the tuned file)
LAM_CUT = S8.LAM_CUT                             # 1/3
FLAT, FIXED, VETO, W02 = "flat", S8.REF, S8.VETO, S8.ORIGINAL        # "flat", "(0.45, 0.25)", "veto", "(0.45, 0.02)"
CELLS = (FLAT, FIXED, VETO)                      # the interval cells
MCELLS = {FLAT: "flat", W02: "wflat:0.02", FIXED: "original"}       # MAE cells from the borrow records (the veto composed)
ORACLE = "oracle (first n = 1)"                  # descriptive (consultation 20)
ROLE = {FLAT: "reference: the local filter (no history)", FIXED: "the fixed rule (eps 0.45, W 0.25) = original",
        VETO: "PRIMARY: the v5.8 veto (original iff it fires and lam of mix:log:0 > 1/3, else flat)",
        W02: "MAE reference (eps 0.45, W 0.02) = wflat:0.02; no interval"}
PRIMARY, SECONDARY, NGS, VIS = S9.PRIMARY, S9.SECONDARY, S9.NGS, S9.VIS
SET1, RECUR1, HORIZON, EARLY = S9.SET1, S9.RECUR1, S9.HORIZON, S6.EARLY
LIMITS = dict(share=0.5, seeds=2, cov=0.84, gain=2.0 / 3.0)
TOL = Z.TOL
NAN = float("nan")
COMP = ("score", "width", "below", "above")      # the score and its parts: width + 20 below-miss + 20 above-miss
PAIRS = ((VETO, FIXED), (VETO, FLAT), (FIXED, FLAT))
SCOPES = {"first, n = 1": dict(vis="first", ns=(1,), settings=SET1),
          "rev, n <= 3 (H, P)": dict(vis="rev", ns=(1, 2, 3), settings=RECUR1),
          "all, n <= 3": dict(vis="all", ns=(1, 2, 3), settings=SET1)}
STATES = ("borrows", "blocked", "not fired")     # the veto's state at a query: borrows; original fires, lam <= 1/3; no H
NS = S8.NS                                       # "1".."6", "early"
CLAIM1 = "a narrow negative-transfer mitigation claim under sharp likelihoods (l0k0: the veto at first visits, retention at revisits)"
CLAIM2 = "the calibration-and-usefulness claim for the veto, limited to the correct simulator (l0k0)"
IDENT = ("the veto blocks none of the {q} early revisits in H and P: there its decisions are the fixed rule's and the two gains "
         "identical, so reading 2 reduces to a nonnegative fixed gain; a pass is preservation by identical decisions, not an "
         "improvement by the veto")
NWORD = {1: "one seed", 2: "two seeds", 3: "three seeds"}


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v511: {msg}")


def precheck() -> None:
    """What the launcher checks before it starts anything: v5.10's precheck (the W = 0.25 tuned file, v5.9's rules, and the screen
    takes every v5.10 arm's kappa, s2 and lam, these two arms among them), the arms are v5.10's, lambda_0 = 1/2 and W = 0.25 (the
    veto's cut 1/3), and the rules flat original wflat:0.02 mix:log:0 parse to RULES with mix:log:0 without share."""
    S10.precheck()
    if any(S10.ARMS.get(a) != x for a, x in ARMS.items()):
        _fail(f"the arms {' '.join(ARMS)} are not v5.10's of these names")
    if BR.LAM0 != 0.5 or abs(LAM_CUT - 1.0 / 3.0) > 1e-15 or W != S6.CFGS["w25"]["wflat"]:
        _fail(f"borrow_rules.LAM0 {BR.LAM0}, W {W}: the veto's cut 1/3 holds for lambda_0 = 1/2 and W = 0.25 only")
    got = [r["label"] for r in BR.parse_rules(LAUNCH_RULES)]
    if got != list(RULES) or BR.parse_rule(LAM) != dict(label=LAM, kind="mix", util="log", share=0.0):
        _fail(f"the rules {' '.join(LAUNCH_RULES)} parse to {got}, not {list(RULES)} (or mix:log:0 has a share)")


def runs(seeds: Sequence[int] = SEEDS) -> Dict[tuple, str]:
    """{(setting, seed, arm): file name without .json}."""
    return {(x, s, a): f"{x}_s{s}_{a}" for x in SET1 for s in seeds for a in ARMS}


# ------------------------------------------------------------------------------------------------------------ one record
def check_run(js: dict, setting: str, seed: int, arm: str) -> list:
    """How a JSON's description differs from the run (setting, seed, arm): v5.10's description of the arm
    (summarize_v510.check_run, read with v5.9's rules in place of the run's) with the rules RULES and lambda_0 = 1/2."""
    cf = js.get("config", {})
    v = cf.get("v44") or {}
    view = dict(js, config=dict(cf, v44=dict(v, borrow=list(S9.RULES))))
    got = dict(rules=v.get("borrow"), lam0=(v.get("v52") or {}).get("lam0"))
    want = dict(rules=list(RULES), lam0=BR.LAM0)
    return S10.check_run(view, setting, seed, arm) + [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def extra_1d(js: dict) -> SimpleNamespace:
    """The records of wflat:0.02 and mix:log:0 and every borrow record's N_t, both phases in the file's order (summarize_v59.borrow_1d
    has original and flat): err, fired (raw), hmass, est per rule; lam and est_rec of mix:log:0 (nan where none)."""
    R = [r for st in js["streams"] for r in st["borrow"]]
    num = lambda f: S9._num(R, f)
    X = ("wflat:0.02", LAM)
    return SimpleNamespace(err={r: num(lambda z, r=r: z[r]["err"]) for r in X}, fired_raw={r: [z[r]["fired"] for z in R] for r in X},
                           fired={r: np.array([z[r]["fired"] is True for z in R], bool) for r in X},
                           hmass={r: num(lambda z, r=r: z[r]["hmass"]) for r in X}, est={r: num(lambda z, r=r: z[r]["est"]) for r in X},
                           lam=num(lambda z: z[LAM].get("lam")), est_rec=num(lambda z: z[LAM].get("est_rec")),
                           N=num(lambda z: z["N_t"]))


def extra_checks(b: SimpleNamespace, e: SimpleNamespace) -> list:
    """The records of wflat:0.02 and mix:log:0 against those of original and flat b (module text, "records"; the identities of
    summarize_v58 on the history-eligible queries, the rest on every record)."""
    bad = []
    f0, el = b.fired["original"], b.elig
    if not all(isinstance(v, bool) for x in e.fired_raw.values() for v in x):
        return ["wflat:0.02 or mix:log:0: fired is not true or false"]
    if not all(np.isfinite(v).all() for v in list(e.err.values()) + list(e.est.values()) + [e.lam, e.N]):
        return ["wflat:0.02 or mix:log:0: a missing or non-finite error, estimate or lam, or a record without N_t"]
    for r in e.err:
        f = e.fired[r]
        if not np.array_equal(f, f0):
            bad.append(f"{r} fires elsewhere than original")
        if (e.err[r][~f] != b.err["flat"][~f]).any() or not np.all(np.abs(e.est[r] - b.est_loc)[~f] <= TOL):
            bad.append(f"{r} does not fire and is not flat's error and the local estimate")
        h = e.hmass[r][el]
        if not (np.all(np.abs(h[f[el]] - S8.H_MASS[r]) <= 1e-12) and np.all(h[~f[el]] == 0.0)):
            bad.append(f"{r}: history mass not {S8.H_MASS[r]:g} where it fires, 0 elsewhere")
        if not np.all(np.abs(e.err[r] - np.abs(e.est[r] - b.theta)) <= TOL):
            bad.append(f"errors of {r} are not |estimate - theta*|")
    lam = e.lam
    if not (np.all((lam >= 0.0) & (lam <= 1.0)) and np.all(lam[el & ~f0] == 0.0)):
        bad.append("mix:log:0: lam not in [0, 1], or not 0 where original does not fire")
    mixed = (1.0 - lam) * b.est["flat"] + lam * b.est["original"]
    if not np.all((np.abs(e.est[LAM] - mixed) <= 1e-9 * np.maximum(1.0, np.abs(mixed)))[el]):
        bad.append("mix:log:0: estimate not (1 - lam) flat + lam original")
    if not (np.array_equal(e.est_rec[f0], b.est["original"][f0]) and np.isnan(e.est_rec[~f0]).all()):
        bad.append("mix:log:0's est_rec is not original's estimate where it fires (or not empty elsewhere)")
    return bad


def step_N(js: dict) -> np.ndarray:
    """The batch size N_t of every interval record (streams[].steps), both phases in the file's order."""
    return S9._num([s for st in js["streams"] for s in st["steps"]], lambda s: s["N_t"])


def step_index(x: SimpleNamespace, b: SimpleNamespace) -> np.ndarray:
    """The index of the borrow record (phase, t) of every interval record (after summarize_v59.match)."""
    where = {(p, t): i for i, (p, t) in enumerate(zip(b.phase, b.t))}
    return np.array([where[k] for k in zip(x.phase, x.t)], int)


def n_checks(x: SimpleNamespace, b: SimpleNamespace, e: SimpleNamespace, N: np.ndarray) -> list:
    """An interval record's N_t is its borrow record's (positive integers)."""
    if len(N) != len(x.t) or not np.isfinite(N).all() or not np.array_equal(N, e.N[step_index(x, b)]) or (N < 1).any() \
            or not np.array_equal(N, np.round(N)):
        return ["interval records: N_t is not the borrow record's"]
    return []


def arms_pair(got: Dict[str, tuple]) -> list:
    """Where the two arms (x, b, e, N) of one stream must agree (module text, "arms"): the names of the parts that do not."""
    eq = lambda u, v: len(u) == len(v) and np.array_equal(u, v, equal_nan=True)
    same = lambda a, b, ks: all(eq(getattr(a, k), getattr(b, k)) for k in ks)
    (x0, b0, e0, N0), bad = got[PRIM], []
    for a, (x, b, e, N) in got.items():
        if not (x.phase == x0.phase and same(x, x0, ("t", "n", "seg", "rev", "width")) and eq(N, N0) and b.phase == b0.phase
                and same(b, b0, ("n", "t", "seg", "elig", "rev", "c")) and eq(e.N, e0.N)):
            bad.append(f"queries ({a})")
        if not (eq(x.x, x0.x) and eq(b.theta, b0.theta)):
            bad.append(f"truth ({a})")
    return bad


def compose_veto(b: SimpleNamespace, e: SimpleNamespace) -> SimpleNamespace:
    """v5.8's own composition (summarize_v58.compose, veto_choice) on every borrow record of a run, both phases (segments keyed by
    (phase, seg)): n, rev, seg, err and fired per MAE cell, lam; compose adds H (original fires), borrow (the veto borrows), h
    and the veto's error and firing."""
    q = SimpleNamespace(n=b.n.astype(int), rev=b.rev.copy(), lev=None, seg=[(p, int(g)) for p, g in zip(b.phase, b.seg)],
                        err={c: (e.err[r] if r in e.err else b.err[r]) for c, r in MCELLS.items()},
                        fired={c: (e.fired[r] if r in e.fired else b.fired[r]) for c, r in MCELLS.items()},
                        lam={LAM: e.lam}, cal={})
    S8.compose(q)
    return q


def mae_run(q: SimpleNamespace, elig: np.ndarray) -> SimpleNamespace:
    """The composed run on its history-eligible queries (as summarize_v58.read_1d)."""
    e = elig
    return SimpleNamespace(n=q.n[e], rev=q.rev[e], lev=None, seg=[s for s, z in zip(q.seg, e) if z],
                           err={c: v[e] for c, v in q.err.items()}, fired={c: v[e] for c, v in q.fired.items()},
                           lam={r: v[e] for r, v in q.lam.items()}, cal={}, H=q.H[e], borrow=q.borrow[e], h=q.h[e])


def run_11(x: SimpleNamespace, q: SimpleNamespace, idx: np.ndarray, N: np.ndarray) -> SimpleNamespace:
    """A run (one seed of one setting, both phases) of one arm from its interval records x, the composed borrow records q and the
    index idx of each interval record's borrow record: n, rev, full, fired (original), borrow (the veto), state (STATES), N, x,
    lam, lo / hi per cell (and the oracle), the per-query measures v[cell] (summarize_v59.per_query)."""
    bor = q.borrow[idx]
    if not np.array_equal(q.H[idx], x.fired) or (bor & ~x.fired).any():
        _fail("the veto borrows where the interval record's distance does not fire")
    lo = {FLAT: x.lo_loc, FIXED: np.where(x.fired, x.lo, x.lo_loc), VETO: np.where(bor, x.lo, x.lo_loc)}
    hi = {FLAT: x.hi_loc, FIXED: np.where(x.fired, x.hi, x.hi_loc), VETO: np.where(bor, x.hi, x.hi_loc)}
    sc = {c: S9.per_query(x.x, lo[c], hi[c])["score"] for c in (FLAT, FIXED)}
    pick_flat = (x.n == 1) & ~x.rev & (sc[FLAT] < sc[FIXED])         # the oracle (consultation 20): flat where it scores lower
    lo[ORACLE], hi[ORACLE] = np.where(pick_flat, lo[FLAT], lo[FIXED]), np.where(pick_flat, hi[FLAT], hi[FIXED])
    state = np.where(bor, STATES[0], np.where(x.fired, STATES[1], STATES[2])).astype(object)
    return SimpleNamespace(n=x.n.astype(int), rev=x.rev.copy(), full=x.width == 1.0, fired=x.fired.copy(), borrow=bor, state=state,
                           N=N.astype(int), x=x.x.copy(), lam=q.lam[LAM][idx], lo=lo, hi=hi,
                           v={c: S9.per_query(x.x, lo[c], hi[c]) for c in lo})


# ------------------------------------------------------------------------------------------------------------ loading
def load(d: str, seeds: Sequence[int] = SEEDS) -> tuple:
    """({arm: {setting: {seed: interval run}}}, {arm: {setting: {(seed, None): MAE run}}}) of every run, checked (module text)."""
    want = runs(seeds)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out = {a: {} for a in ARMS}
    mae = {a: {} for a in ARMS}
    seen: Dict[tuple, str] = {}
    for p in SET1:
        for s in seeds:
            got = {}
            for a in ARMS:
                n = want[(p, s, a)]
                try:
                    js = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                except ValueError as ex:         # a truncated or damaged file
                    _fail(f"{n}.json is not readable JSON: {ex}")
                bad = check_run(js, p, s, a) or S6.layout_1d(js)
                if not bad:
                    try:
                        b, x, e, N = S9.borrow_1d(js), S9.steps_1d(js), extra_1d(js), step_N(js)
                    except (KeyError, TypeError, AttributeError, ValueError) as ex:
                        bad = [f"a borrow or interval record without a field ({ex!r})"]
                if not bad:
                    bad = (S9.borrow_checks(b, W) or extra_checks(b, e) or S9.steps_checks(x) or S9.match(x, b)
                           or n_checks(x, b, e, N))
                if not bad:
                    try:
                        bad = S10.design_checks(js, p, s, a)
                    except (KeyError, TypeError, ValueError, IndexError) as ex:
                        bad = [f"a borrow record without a design field ({ex!r})"]
                if not bad:
                    bad = S10.s2_checks(js)
                if bad:
                    _fail(f"{n}.json is not that run: " + "; ".join(bad))
                o = seen.setdefault((p, a, b.err["flat"].tobytes()), n)
                if o != n:
                    _fail(f"{o} and {n} are the same stream")
                got[a] = (x, b, e, N)
            bad = arms_pair(got)
            if bad:
                _fail(f"the arms of {p}_s{s} differ where an arm cannot act: {', '.join(bad)}")
            for a in ARMS:
                x, b, e, N = got[a]
                q = compose_veto(b, e)
                out[a].setdefault(p, {})[s] = run_11(x, q, step_index(x, b), N)
                mae[a].setdefault(p, {})[(s, None)] = mae_run(q, b.elig)
    for a in ARMS:
        recur = tuple(p for p in SET1 if any(q.rev.any() for q in out[a][p].values()))
        if recur != RECUR1:
            _fail(f"arm {a}: the settings with revisits are {' '.join(recur) or 'none'}, not {' '.join(RECUR1)}")
    return out, mae


# ------------------------------------------------------------------------------------------------------------ measures
def measures(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """One arm: sv[setting][visit][n group][cell] (visits: first, and rev and all in H and P), agg[visit][n group][cell] over
    the eight settings and rev_hp[n group][cell] over H and P (summarize_v59.block and combine); cells: CELLS and the oracle."""
    cells = CELLS + (ORACLE,)
    sv = {k: {v: {ng: {c: S9.block(X[k], c, ng, v) for c in cells} for ng in NGS} for v in VIS} for k in SET1}
    ag = {v: {ng: {c: S9.combine({k: sv[k][v][ng][c] for k in SET1}) for c in cells} for ng in NGS} for v in VIS}
    hp = {ng: {c: S9.combine({k: sv[k]["rev"][ng][c] for k in RECUR1}) for c in cells} for ng in NGS}
    pairs = {f"{a} - {b}": {sc: S9.paired_seeds(blk_of(sv, ag, hp, sc, a), blk_of(sv, ag, hp, sc, b)) for sc in SCOPES}
             for a, b in PAIRS}
    return dict(sv={k: {v: sv[k][v] for v in S9.visits(k)} for k in SET1}, agg=ag, rev_hp=hp, pairs=pairs,
                rev_hp_blocked=rev_blocked(X))


def rev_blocked(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """Reading 2's scope (revisits n <= 3 in H and P), pooled over the seeds: queries, H (original fires) and the queries the
    veto blocks (original fires, lam <= 1/3)."""
    m = [(q, (q.n <= EARLY) & q.rev) for k in RECUR1 for q in X[k].values()]
    return dict(queries=sum(int(z.sum()) for _, z in m), H=sum(int((z & q.fired).sum()) for q, z in m),
                blocked=sum(int((z & (q.state == STATES[1])).sum()) for q, z in m))


def blk_of(sv, ag, hp, scope: str, c: str) -> dict:
    """The aggregate block of a cell in a scope of SCOPES."""
    return {"first, n = 1": lambda: ag["first"]["1"][c], "rev, n <= 3 (H, P)": lambda: hp[PRIMARY][c],
            "all, n <= 3": lambda: ag["all"][PRIMARY][c]}[scope]()


def mae_measures(Xm: Dict[str, Dict[tuple, SimpleNamespace]]) -> dict:
    """One arm, per setting: v5.8's 1-D MAE measures (summarize_v56.measure) of flat, (0.45, 0.02), (0.45, 0.25) and the veto."""
    return {k: dict(cells={c: S6.measure(Xm[k], c) for c in (FLAT, W02, FIXED, VETO)}) for k in SET1}


def veto_report(Xm: Dict[str, Dict[tuple, SimpleNamespace]]) -> dict:
    """One arm (module text, "veto counts"): per setting and pooled ("all") summarize_v58.veto_counts; per setting
    summarize_v58.lost, and its mean over the settings."""
    pooled = {(k, key): q for k in SET1 for key, q in Xm[k].items()}
    counts = dict({k: S8.veto_counts(Xm[k]) for k in SET1}, all=S8.veto_counts(pooled))
    lost = {k: S8.lost(Xm[k]) for k in SET1}
    lost["mean over settings"] = {v: {w: dict(mean=S6._mean([lost[k][v][w]["mean"] for k in SET1])) for w in ("lost", "avoided")}
                                  for v in S6.VIS}
    for v in S6.VIS:
        lost["mean over settings"][v]["net"] = lost["mean over settings"][v]["lost"]["mean"] - lost["mean over settings"][v]["avoided"]["mean"]
    return dict(counts=counts, lost=lost)


def _nmask(q: SimpleNamespace, n: str) -> np.ndarray:
    return q.n <= EARLY if n == "early" else q.n == int(n)


def score_blocks(X: Dict[str, Dict[int, SimpleNamespace]], M: dict) -> dict:
    """One arm (module text, "blocked by score"): {setting or "all": {visit: {n: counts}}} pooled over the seeds (and settings):
    queries, H, borrows, blocked; of the blocked harmful / beneficial / ties by the interval score (d = S_fixed - S_flat, ties
    |d| < 1e-9), of the borrowed alike; mean over the queries of [blocked] max(d, 0) (avoided), of [blocked] max(-d, 0) (lost);
    net = lost - avoided = mean S_veto - mean S_fixed over the queries (pooled: descriptive).  Beside it ew = the equally
    weighted S_veto - S_fixed of the same queries from the arm's measures M (a setting: its seed mean; all: settings weighted
    equally); the decomposition of ew by setting and state per visit and n: "ew_decomposition" (decompose)."""
    keys = ("queries", "H", "borrows", "blocked", "blocked_harmful", "blocked_beneficial", "blocked_tie", "borrow_harmful",
            "borrow_beneficial", "borrow_tie")
    out = {}
    for k in list(SET1) + ["all"]:
        out[k] = {}
        for vis in ("first", "rev"):
            out[k][vis] = {}
            for n in NS:
                c, av, ls = dict.fromkeys(keys, 0), 0.0, 0.0
                for kk in (SET1 if k == "all" else (k,)):
                    for q in X[kk].values():
                        m = _nmask(q, n) & S6.vmask(q, vis)
                        d = untie(q.v[FIXED]["score"] - q.v[FLAT]["score"])
                        bl, bo = m & (q.state == STATES[1]), m & q.borrow
                        for name, z in (("queries", m), ("H", m & q.fired), ("borrows", bo), ("blocked", bl),
                                        ("blocked_harmful", bl & (d > 0)), ("blocked_beneficial", bl & (d < 0)),
                                        ("blocked_tie", bl & (d == 0)), ("borrow_harmful", bo & (d > 0)),
                                        ("borrow_beneficial", bo & (d < 0)), ("borrow_tie", bo & (d == 0))):
                            c[name] += int(z.sum())
                        av += float(np.sum(np.maximum(d, 0.0)[bl]))
                        ls += float(np.sum(np.maximum(-d, 0.0)[bl]))
                nq = c["queries"]
                ng = PRIMARY if n == "early" else n
                B = M["agg"][vis][ng] if k == "all" else M["sv"][k].get(vis, {}).get(ng)
                out[k][vis][n] = dict(c, avoided=av / nq if nq else NAN, lost=ls / nq if nq else NAN,
                                      net=(ls - av) / nq if nq else NAN,
                                      ew=B[VETO]["score"] - B[FIXED]["score"] if B and nq else NAN)
    out["ew_decomposition"] = {vis: {n: decompose(X, f"{vis}, n {n}", VETO, FIXED, sc=bscope(vis, n)) for n in NS}
                               for vis in ("first", "rev")}
    return out


def bscope(vis: str, n: str) -> dict:
    """The scope of a row of the blocked-by-score table pooled over the settings (decompose's sc)."""
    return dict(vis=vis, ns=tuple(range(1, EARLY + 1)) if n == "early" else (int(n),), settings=SET1 if vis == "first" else RECUR1)


def components(q: SimpleNamespace, c: str) -> dict:
    """The score of a cell per query and its parts: width + 20 (L - x)+ (below) + 20 (x - U)+ (above)."""
    lo, hi, x = q.lo[c], q.hi[c], q.x
    return dict(score=q.v[c]["score"], width=hi - lo, below=S9.PEN * np.maximum(lo - x, 0.0), above=S9.PEN * np.maximum(x - hi, 0.0))


def decompose(X: Dict[str, Dict[int, SimpleNamespace]], scope: str, a: str, b: str, sc: dict = None) -> dict:
    """One arm (module text, "decomposition"): the aggregate difference a - b of the score and its parts (COMP) in a scope of
    SCOPES, and its additive split by setting, batch size N_t, visit and the veto's state: per run the sum over the part's
    queries over the run's number of queries in the scope (nan without one), the mean over the seeds with such queries, the mean
    over the settings with such queries; by setting: the setting's value over the number of those settings.  Queries pooled.
    sc: the scope itself (vis, ns, settings) instead of SCOPES[scope] (scope is then its name)."""
    sc = sc or SCOPES[scope]
    Ns = sorted({int(v) for k in sc["settings"] for q in X[k].values() for v in q.N[np.isin(q.n, sc["ns"]) & S6.vmask(q, sc["vis"])]})
    groups = dict(N=[str(v) for v in Ns], visit=["first", "rev"], state=list(STATES))
    gkey = dict(N=lambda q: q.N.astype(str), visit=lambda q: np.where(q.rev, "rev", "first"), state=lambda q: q.state)
    tot = {m: {} for m in COMP}                  # {comp: {setting: {seed: value}}}
    part = {g: {v: {m: {} for m in COMP} for v in vs} for g, vs in groups.items()}
    cnt = {g: {v: 0 for v in vs} for g, vs in groups.items()}
    nq = {}
    for k in sc["settings"]:
        for m in COMP:
            tot[m][k] = {}
            for g, vs in groups.items():
                for v in vs:
                    part[g][v][m][k] = {}
        nq[k] = 0
        for s, q in X[k].items():
            msk = np.isin(q.n, sc["ns"]) & S6.vmask(q, sc["vis"])
            n = int(msk.sum())
            nq[k] += n
            ca, cb = components(q, a), components(q, b)
            for m in COMP:
                d = ca[m] - cb[m]
                tot[m][k][s] = float(np.sum(d[msk]) / n) if n else NAN
                for g, vs in groups.items():
                    lab = gkey[g](q)
                    for v in vs:
                        z = msk & (lab == v)
                        part[g][v][m][k][s] = float(np.sum(d[z]) / n) if n else NAN
                        if m == "score":
                            cnt[g][v] += int(z.sum())
    sval = lambda y: {k: S6.over(v) for k, v in y.items()}             # setting values (mean over the seeds)
    out = dict(scope=scope, pair=f"{a} - {b}", total={m: S6._mean(list(sval(tot[m]).values())) for m in COMP},
               total_seeds={m: {s: S6._mean([tot[m][k].get(s, NAN) for k in tot[m]]) for s in sorted({s for k in tot[m] for s in tot[m][k]})}
                            for m in COMP})
    ks = [k for k in sc["settings"] if math.isfinite(sval(tot["score"])[k])]
    out["settings"] = {k: dict(queries=nq[k], value={m: sval(tot[m])[k] for m in COMP},
                               contribution={m: sval(tot[m])[k] / len(ks) if k in ks else NAN for m in COMP}) for k in sc["settings"]}
    for g, vs in groups.items():
        out[g] = {v: dict(queries=cnt[g][v], value={m: S6._mean(list(sval(part[g][v][m]).values())) for m in COMP}) for v in vs}
    return out


def decompositions(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    return {sc: {f"{a} - {b}": decompose(X, sc, a, b) for a, b in PAIRS} for sc in SCOPES}


# ------------------------------------------------------------------------------------------------------------ readings
def cond(reading: str, scope: str, what: str, value, op: str, limit) -> dict:
    """One condition (summarize_v59.cond) with ">" too (summarize_v53.gt: > limit + TOL); nan fails."""
    if op == ">":
        return dict(reading=reading, scope=scope, what=what, value=float(value), op=op, limit=float(limit),
                    met=bool(Z.gt(value, limit)))
    return S9.cond(reading, scope, what, value, op, limit)


def reading1(M: dict, r: str = "1") -> tuple:
    """Mitigation at first visits n = 1 (module text): the premise and conditions a-c, and the seeds' values."""
    A = M["agg"]["first"]["1"]
    sf, sv, sl = A[FIXED]["score"], A[VETO]["score"], A[FLAT]["score"]
    per = {s: dict(fixed=A[FIXED]["seeds"]["score"][s], veto=A[VETO]["seeds"]["score"][s], flat=A[FLAT]["seeds"]["score"][s],
                   lower=Z.lt(A[VETO]["seeds"]["score"][s], A[FIXED]["seeds"]["score"][s])) for s in A[VETO]["seeds"]["score"]}
    cs = [cond(r, "aggregate", "premise: score of (0.45, 0.25) above flat's by more than 1e-9 (a positive excess to mitigate)",
               sf, ">", sl),
          cond(r, "aggregate", "a: score removed by the veto, S_fixed - S_veto, against half the excess, 0.5 (S_fixed - S_flat)",
               sf - sv, ">=", LIMITS["share"] * (sf - sl)),
          cond(r, "seeds", "b: seeds whose veto score is below (<) the fixed rule's", sum(x["lower"] for x in per.values()), ">=",
               LIMITS["seeds"]),
          cond(r, "aggregate", "c: coverage of the veto", A[VETO]["cov"], ">=", LIMITS["cov"])]
    pre = cs[0]["met"]                           # S_fixed > S_flat + 1e-9; else no share (Amendment 1)
    det = dict(S_fixed=sf, S_veto=sv, S_flat=sl, excess=sf - sl, removed=sf - sv, premise=pre,
               share=(sf - sv) / (sf - sl) if pre else NAN, cov={c: A[c]["cov"] for c in CELLS}, seeds=per)
    return cs, det


def reading2(M: dict, r: str = "2") -> tuple:
    """Revisit retention in H and P combined (module text): the veto's gain against (2/3) max(0, the fixed rule's gain)."""
    B = M["rev_hp"][PRIMARY]
    g = {c: B[FLAT]["score"] - B[c]["score"] for c in (FIXED, VETO)}
    gs = {c: {s: B[FLAT]["seeds"]["score"][s] - B[c]["seeds"]["score"][s] for s in B[c]["seeds"]["score"]} for c in (FIXED, VETO)}
    lim = LIMITS["gain"] * max(0.0, g[FIXED]) if math.isfinite(g[FIXED]) else NAN
    cs = [cond(r, "H and P", "revisit gain of the veto (S_flat - S_veto) against (2/3) max(0, gain of (0.45, 0.25))", g[VETO],
               ">=", lim)]
    bl = M["rev_hp_blocked"]
    same = bl["blocked"] == 0
    return cs, dict(gain=g, seeds=gs, branch="fixed gain positive: 2/3 of it" if Z.gt(g[FIXED], 0.0) else
                    "fixed gain not positive: the veto's gain >= 0", queries={c: B[c]["queries"] for c in CELLS},
                    score={c: B[c]["score"] for c in CELLS}, blocked=bl["blocked"], rev_queries=bl["queries"], rev_H=bl["H"],
                    identical=same, note=IDENT.format(q=bl["queries"]) if same else "")


def readings59(M: dict, cell: str) -> dict:
    """v5.9's readings 1-3 (summarize_v59.reading1 / reading2 / reading3, unchanged) on a cell of one arm, against flat."""
    A, F = M["agg"]["all"][PRIMARY][cell], M["agg"]["all"][PRIMARY][FLAT]
    r1, s1 = S9.reading1(A)
    r2 = S9.reading2(M, cell)
    r3, s3 = S9.reading3(A, F)
    passed = {k: all(c["met"] for c in x) for k, x in (("1", r1), ("2", r2), ("3", r3))}
    off = [k for k, v in passed.items() if not v]
    return dict(conditions=r1 + r2 + r3, passed=passed, all=not off, seeds1=s1, seeds3=s3, r2_met=sum(c["met"] for c in r2),
                r2_n=len(r2), statement=(f"{cell}: v5.9's readings 1-3 met" if not off else
                                         f"{cell}: v5.9's reading{'s' * (len(off) > 1)} {', '.join(off)} not met"),
                against_w02="not available: no (0.45, 0.02) interval (W = 0.02 is the MAE reference only)")


def reading4(M1: dict) -> dict:
    """v5.8's 1-D MAE adoption checks (summarize_v58: first_ratio_cond, gain_cond and the eight-setting condition) on one arm."""
    r8 = {c: float(np.mean([M1[k]["cells"][c]["all"]["ratio"] for k in SET1])) for c in (VETO, FIXED)}
    cs = (S8.first_ratio_cond(M1, "4 (1-D 1)", SET1) + S8.gain_cond(M1, "4 (1-D 2)", RECUR1)
          + [dict(S6.cond("4 (1-D 3)", "eight settings", "mean early MAE ratio (all visits) of the veto against that of (0.45, 0.25)",
                          r8[VETO], "<", r8[FIXED]), ref=r8[FIXED])])
    return dict(conditions=cs, met=all(c["met"] for c in cs), role="reported, no role in the claims")


def readings(M: Dict[str, dict], M1: Dict[str, dict]) -> dict:
    """Readings 1-4 of both arms (1 and 2 decide on l0k0) and the claims."""
    out = {}
    for a in ARMS:
        r1, d1 = reading1(M[a])
        r2, d2 = reading2(M[a])
        out[a] = dict(r1=r1, d1=d1, r2=r2, d2=d2, met1=all(c["met"] for c in r1), met2=all(c["met"] for c in r2),
                      v59={c: readings59(M[a], c) for c in (VETO, FIXED)}, r4=reading4(M1[a]),
                      role="decides" if a == PRIM else "reported, no role (diagnostic configuration)")
    P, Dg = out[PRIM], out[DIAG]
    mit = P["met1"] and P["met2"]
    cal = mit and P["v59"][VETO]["all"]
    off = [r for r, m in (("1", P["met1"]), ("2", P["met2"])) if not m]
    s1 = CLAIM1 if mit else f"no mitigation claim: reading{'s' * (len(off) > 1)} {', '.join(off)} not met in {PRIM}"
    if mit and P["d2"]["identical"]:
        s1 += f" (reading 2: {P['d2']['note']})"
    if cal:
        off9 = [k for k, v in Dg["v59"][VETO]["passed"].items() if not v]
        s2 = CLAIM2 + ("; a claim spanning both configurations is supported too: the veto also meets v5.9's readings 1-3 in "
                       f"{DIAG}" if not off9 else
                       f"; not a claim spanning both configurations: in {DIAG}, the diagnostic configuration, the veto does not "
                       f"meet v5.9's reading{'s' * (len(off9) > 1)} {', '.join(off9)}")
    else:
        why = (["the mitigation readings"] if not mit else []) + (
            [f"v5.9's reading{'s' * (sum(not v for v in P['v59'][VETO]['passed'].values()) > 1)} "
             + ", ".join(k for k, v in P["v59"][VETO]["passed"].items() if not v) + " of the veto"]
            if not P["v59"][VETO]["all"] else [])
        s2 = f"no calibration-and-usefulness claim for the veto: {' and '.join(why)} not met in {PRIM}"
    return dict(arms=out, mitigation=mit, calibration=cal, calibration_both=cal and Dg["v59"][VETO]["all"],
                v59_diag=Dg["v59"][VETO]["all"], statements=[s1, s2],
                failed=[f"{a} {c['reading']} {c['scope']}: {c['what']}" for a in ARMS for c in out[a]["r1"] + out[a]["r2"]
                        if not c["met"]])


# ------------------------------------------------------------------------------------------------------------ output
mdtable, cs5, sd4, lim, val = S10.mdtable, S9.cs5, S9.sd4, S9.lim, S9.val
YN = {True: "yes", False: "no"}


def lim4(c: dict) -> str:
    """The limit of a condition of readings 1, 2 (a count of seeds as a count)."""
    return f"{c['op']} {c['limit']:g}" if c["scope"] == "seeds" else f"{c['op']} {f4(c['limit'])}"


def comp_txt(x: dict) -> str:
    """score (width / below / above) of a decomposition value; '-' when nan."""
    return "-" if not math.isfinite(x["score"]) else (f"{x['score']:+.4f} ({x['width']:+.4f} / {x['below']:+.4f} / "
                                                      f"{x['above']:+.4f})")


def cnt5(x: dict) -> str:
    """borrows / blocked (lost / avoided) of summarize_v58.counts; '-' without a query."""
    return f"{x['borrow']} / {x['blocked']} ({x['lost']} / {x['avoided']})" if x["eligible"] else "-"


def tables(M: dict, M1: dict, R: dict, VR: dict, SB: dict, DC: dict, dev: str, nruns: int, seeds: Sequence[int]) -> str:
    note = (" Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both "
            "phases pooled within a seed); '-' = no such query.")
    md = ["# v5.11: the v5.8 veto under sharp 1-D likelihoods (final 1-D screen)", "",
          (f"**{dev}** " if dev else "") + f"{nruns} runs: eight settings x {len(seeds)} stream seeds "
          f"({', '.join(map(str, seeds))}) x two arms (l0k0 primary, l1k0 diagnostic), the W = 0.25 tuned file, --borrow flat "
          "original wflat:0.02 mix:log:0. Specification docs/notes/v511_spec.md; definitions calib/recall/summarize_v511.py. No "
          "threshold search, no rescue variants, no reversal of the l1k4 verdict. Interval [L, U] = the central 90 % filtered theta "
          "interval after batch t; x = theta* at batch t. Every history-eligible query; n = 1..6 (intervals), early n <= 3. Seeds: "
          "phases pooled; settings weighted equally (v5.9 aggregation). Score S = (U - L) + 20 [(L - x)+ + (x - U)+]. W = 0.02 is "
          "the MAE reference only (same runs; the screen records intervals of the run's W only). Screening evidence: "
          f"{NWORD.get(len(seeds), f'{len(seeds)} seeds')} of one generator.", ""]
    md += mdtable(["cell", "interval / value", "role"],
                  [[FLAT, "lo_local / hi_local; flat", ROLE[FLAT]],
                   [FIXED, "distance.lo / hi where original fires, else local; original", ROLE[FIXED]],
                   [VETO, "original's (distance's) where original fires and lam of mix:log:0 > 1/3, else flat's", ROLE[VETO]],
                   [W02, "wflat:0.02 (MAE only)", ROLE[W02]]])
    md += mdtable(["arm", "lam", "kappa", "s2", "what"], [[a, f"{x['lam']:g}", x["kappa"], x["s2"], LABEL[a]] for a, x in ARMS.items()])
    md += ["## Claims (l0k0)", ""] + [f"- **{s}**" for s in R["statements"]] + [
        "", f"Mitigation (readings 1 and 2, l0k0): {YN[R['mitigation']]}. Calibration and usefulness, limited to the correct "
        f"simulator (readings 1 and 2 and v5.9's readings 1-3 of the veto, all in l0k0): {YN[R['calibration']]}. v5.9's readings "
        f"1-3 of the veto in l1k0 (those readings alone; l1k0's readings 1 and 2 have no role): {YN[R['v59_diag']]}. A claim "
        f"spanning both configurations (the l0k0 claim and those readings in l1k0): {YN[R['calibration_both']]}. The fixed rule is "
        "a comparator only. Reading 4 is reported without a role (Amendment 1).", ""]
    md += ["## Readings 1 and 2 (l0k0 decides; l1k0 reported, no role)", ""]
    rows = []
    for a in ARMS:
        for c in R["arms"][a]["r1"] + R["arms"][a]["r2"]:
            rows.append([a, c["reading"], c["scope"], c["what"], val(c), lim4(c), YN[c["met"]]])
    md += mdtable(["arm", "reading", "scope", "what", "value", "limit", "met"], rows)
    rows = []
    for a in ARMS:
        d = R["arms"][a]["d1"]
        rows.append([a, f4(d["S_flat"]), f4(d["S_fixed"]), f4(d["S_veto"]), sd4(d["excess"]), sd4(d["removed"]), f4(d["share"]),
                     " / ".join(f4(d["cov"][c]) for c in CELLS),
                     "; ".join(f"{s}: {f4(x['flat'])} / {f4(x['fixed'])} / {f4(x['veto'])} ({'yes' if x['lower'] else 'no'})"
                               for s, x in d["seeds"].items())])
    md += ["Reading 1 (first visits, n = 1, eight settings): scores, the excess S_fixed - S_flat, the part removed S_fixed - S_veto "
           "and its share of the excess ('-' where the premise S_fixed > S_flat + 1e-9 is not met: no excess to share), coverage, "
           "and per seed flat / fixed / veto (veto below fixed?):"]
    md += mdtable(["arm", "S_flat", "S_fixed", "S_veto", "excess", "removed", "share removed", "coverage flat / fixed / veto",
                   "per seed"], rows)
    rows = []
    for a in ARMS:
        d = R["arms"][a]["d2"]
        rows.append([a, " / ".join(f4(d["score"][c]) for c in CELLS), sd4(d["gain"][FIXED]), sd4(d["gain"][VETO]), d["branch"],
                     "; ".join(f"{s}: {sd4(d['seeds'][FIXED][s])} / {sd4(d['seeds'][VETO][s])}" for s in d["seeds"][VETO]),
                     str(d["queries"][FLAT]), f"{d['blocked']} of {d['rev_queries']} ({d['rev_H']} H)"])
    md += ["Reading 2 (revisits, n <= 3, H and P combined): scores flat / fixed / veto, gains over flat, per seed fixed / veto "
           "gains, and the revisits the veto blocks (of the queries; H = original fires):"]
    md += mdtable(["arm", "score flat / fixed / veto", "gain fixed", "gain veto", "branch", "per seed (fixed / veto)", "queries",
                   "blocked revisits"], rows)
    md += [f"- {a}: {R['arms'][a]['d2']['note']}." for a in ARMS if R["arms"][a]["d2"]["identical"]]
    md += [""] if any(R["arms"][a]["d2"]["identical"] for a in ARMS) else []
    md += ["## Reading 3: v5.9's readings 1-3 on the veto and the fixed rule (both arms)", "",
           "n = 1..3, all visits, all eight settings (summarize_v59.reading1, reading2, reading3 unchanged: 1 marginal calibration, "
           "2 heterogeneity, 3 usefulness against flat). v5.9's score against (0.45, 0.02): not available (no W = 0.02 interval)."]
    rows = []
    for a in ARMS:
        F = M[a]["agg"]["all"][PRIMARY][FLAT]
        for c in (VETO, FIXED):
            x, A = R["arms"][a]["v59"][c], M[a]["agg"]["all"][PRIMARY][c]
            rows.append([a, c, YN[x["passed"]["1"]], f"{YN[x['passed']['2']]} ({x['r2_met']}/{x['r2_n']})", YN[x["passed"]["3"]],
                         " / ".join(f4(A[m]) for m in S9.MEAS), " / ".join(f4(F[m]) for m in S9.MEAS), x["statement"]])
    md += mdtable(["arm", "cell", "1", "2 (conditions met)", "3", "cov / below / above / width / score",
                   "flat cov / below / above / width / score", "statement"], rows)
    rows = [[a, c, z["reading"], z["scope"], z["what"], val(z), lim(z), YN[z["met"]]]
            for a in ARMS for c in (VETO, FIXED) for z in R["arms"][a]["v59"][c]["conditions"]]
    md += ["Every condition (v5.9's numbering):"]
    md += mdtable(["arm", "cell", "v5.9 reading", "scope", "what", "value", "limit", "met"], rows)
    md += ["## Reading 4: v5.8's 1-D MAE adoption checks (reported, no role)", ""]
    rows = [[a, c["reading"], c["setting"], c["what"], f4(c["value"]), f"{c['op']} {f4(c['limit'])}", YN[c["met"]]]
            for a in ARMS for c in R["arms"][a]["r4"]["conditions"]]
    md += [", ".join(f"{a}: {'met' if R['arms'][a]['r4']['met'] else 'not met'}" for a in ARMS) + "."]
    md += mdtable(["arm", "reading", "setting", "what", "value", "limit", "met"], rows)
    md += ["Early MAE (n <= 3) by cell: first / ratio to flat (per seed) / rev / gain / all / all ratio (seed means)."]
    rows = []
    for a in ARMS:
        for k in SET1:
            for c in (FLAT, W02, FIXED, VETO):
                m = M1[a][k]["cells"][c]
                rows.append([a, k, c, f4(m["first"]["mae"]), f"{f4(m['first']['ratio'])} ({S6.seeds_txt(m['first']['ratio_seeds'])})",
                             f4(m["rev"]["mae"]), S6.sg(m["gain"]), f4(m["all"]["mae"]), f4(m["all"]["ratio"])])
    md += mdtable(["arm", "setting", "cell", "MAE first", "first ratio (seeds)", "MAE rev", "gain", "MAE all", "all ratio"], rows)
    md += ["## Veto counts (borrow records, MAE)", "",
           "Pooled over the seeds (and settings: all): borrows / blocked (of the blocked lost = a beneficial match blocked: "
           "original's error below flat's by more than 1e-9 / avoided = a harmful match blocked), by visit and n "
           "(summarize_v58.counts)."]
    rows = [[a, k, v] + [cnt5(VR[a]["counts"][k][v][n]) for n in NS] for a in ARMS for k in list(SET1) + ["all"] for v in ("first", "rev")
            if VR[a]["counts"][k][v]["early"]["eligible"]]
    md += mdtable(["arm", "setting", "visit"] + [f"n = {n}" if n != "early" else "n <= 3" for n in NS], rows)
    rows = []
    for a in ARMS:
        for k in SET1:
            for v in ("first", "rev"):
                c = VR[a]["counts"][k][v]["early"]
                if not c["eligible"]:
                    continue
                L = VR[a]["lost"][k][v]
                rows.append([a, k, v, str(c["eligible"]), str(c["H"]), str(c["borrow"]), str(c["blocked"]), str(c["lost"]),
                             str(c["avoided"]), str(c["tie"]), str(c["h_neg"]), str(c["edge"]), f4(L["lost"]["mean"]),
                             f4(L["avoided"]["mean"]), S6.sg(L["net"])])
    md += ["Early (n <= 3): queries, H, borrows, blocked = lost + avoided + ties; lam < 1/5 and |lam - 1/3| < 1e-9 among H; lost / "
           "avoided early MAE (summarize_v58.lost: seed means; net = MAE(veto) - MAE((0.45, 0.25)))."]
    md += mdtable(["arm", "setting", "visit", "queries", "H", "borrows", "blocked", "lost", "avoided", "ties", "lam < 1/5",
                   "lam = 1/3", "lost MAE", "avoided MAE", "net"], rows)
    md += ["## Harmful and beneficial matches blocked, by the interval score (interval queries, n <= 6; pooled, descriptive)", "",
           "Descriptive only (Amendment 1): the counts and the net pool the queries over the seeds and settings, so settings with "
           "many queries weigh more; the claims use the equally weighted aggregates (v5.9 aggregation), shown beside the net and "
           "decomposed below; the two can differ in sign. d = S_fixed - S_flat per query (|d| < 1e-9 a tie). Blocked (original "
           "fires, lam <= 1/3): harmful (d > 0: blocking helped) / beneficial (d < 0: blocking hurt) / ties; borrowed alike. "
           "avoided / lost = the sums of d+ / d- over the blocked over the queries (pooled); net (pooled) = lost - avoided = mean "
           "S_veto - mean S_fixed over the pooled queries; veto - fixed (equally weighted) = S_veto - S_fixed of the same queries "
           "per run, seed mean, settings weighted equally (a setting: its seed mean)."]
    rows = []
    for a in ARMS:
        for k in list(SET1) + ["all"]:
            for v in ("first", "rev"):
                for n in NS:
                    x = SB[a][k][v][n]
                    if not x["queries"] or (k != "all" and n not in ("1", "early")):
                        continue
                    rows.append([a, k, v, n, str(x["queries"]), str(x["H"]), str(x["borrows"]),
                                 f"{x['blocked']} ({x['blocked_harmful']} / {x['blocked_beneficial']} / {x['blocked_tie']})",
                                 f"{x['borrow_harmful']} / {x['borrow_beneficial']} / {x['borrow_tie']}", f4(x["avoided"]),
                                 f4(x["lost"]), sd4(x["net"]), sd4(x["ew"])])
    md += mdtable(["arm", "setting", "visit", "n", "queries", "H", "borrows", "blocked (harmful / beneficial / ties)",
                   "borrowed harmful / beneficial / ties", "avoided", "lost", "net (pooled)", "veto - fixed (equally weighted)"], rows)
    md += ["Equally weighted veto - (0.45, 0.25) beside the pooled net (summarize_v511.decompose over all settings with such "
           "queries; first visits: eight settings, revisits: H and P): total score (width / below / above), its contribution by "
           "setting and by the veto's state (veto and fixed differ only where the veto blocks)."]
    rows = []
    for a in ARMS:
        for v in ("first", "rev"):
            for n in NS:
                x, y = SB[a]["ew_decomposition"][v][n], SB[a]["all"][v][n]
                if not y["queries"]:
                    continue
                rows.append([a, v, n, sd4(y["net"]), comp_txt(x["total"]),
                             "; ".join(f"{k} {sd4(z['contribution']['score'])}" for k, z in x["settings"].items()
                                       if math.isfinite(z["contribution"]["score"])),
                             " / ".join(sd4(x["state"][s]["value"]["score"]) for s in STATES)])
    md += mdtable(["arm", "visit", "n", "net (pooled)", "veto - fixed, equally weighted: score (width / below / above)",
                   "by setting (contribution)", "by state: borrows / blocked / not fired"], rows)
    md += ["## Score decomposition", "",
           "The aggregate difference of the score in a scope, split additively (module text): by setting (contribution = the "
           "setting's difference / the settings with such queries), by batch size N_t of the query's batch, by visit, by the "
           "veto's state (borrows / blocked / original does not fire). Each value: score (width / 20 x below-miss / 20 x "
           "above-miss)."]
    for a in ARMS:
        for sc in SCOPES:
            for pr, x in DC[a][sc].items():
                rows = [["total", "-", comp_txt(x["total"])]]
                rows += [[f"setting {k}", str(z["queries"]), f"{comp_txt(z['contribution'])} (setting {f4(z['value']['score'])})"]
                         for k, z in x["settings"].items()]
                rows += [[f"{g} {v}", str(z["queries"]), comp_txt(z["value"])] for g in ("N", "visit", "state")
                         for v, z in x[g].items() if z["queries"]]
                md += [f"### {a}, {sc}: {pr}"] + mdtable(["part", "queries", "score (width / below / above)"], rows)
    md += ["## Oracle (consultation 20; descriptive)", "",
           "Per first-visit n = 1 query the lower-scoring of the fixed rule's and flat's intervals, the fixed rule's elsewhere: its "
           "aggregate score over n = 1..3, all visits, against flat's."]
    md += mdtable(["arm", "oracle score", "flat score", "ratio", "fixed / flat", "veto / flat"],
                  [[a, f4(o), f4(f), f4(o / f if f else NAN), f4(x / f if f else NAN), f4(v / f if f else NAN)]
                   for a in ARMS for o, f, x, v in [tuple(M[a]["agg"]["all"][PRIMARY][c]["score"] for c in (ORACLE, FLAT, FIXED, VETO))]])
    md += ["## Paired seed differences (score scopes of readings 1-3)", "",
           "Per seed (the seed's aggregate), a minus b: mean [95% t interval] sign-flip p (seed values); |difference| < 1e-9 counts "
           "as 0."]
    md += mdtable(["arm", "scope", "pair", "coverage", "below", "above", "below - above", "width", "score"],
                  [[a, sc, pr, *(dcell(M[a]["pairs"][pr][sc][m]) for m in S9.PMEAS)] for a in ARMS for pr in M[a]["pairs"]
                   for sc in SCOPES])
    for a in ARMS:
        md += [f"## {a}: aggregate by visit and n", "", LABEL[a] + ". Settings with such queries; queries (H, original fires) "
               "pooled; rev: H and P." + note]
        rows = []
        for v in VIS:
            for ng in NGS:
                x = M[a]["agg"][v][ng]
                rows.append([v, ng, str(len(x[FLAT]["settings"])), f"{x[FLAT]['queries']} ({x[FLAT]['fired']})"]
                            + [cs5(x[c]) for c in CELLS + (ORACLE,)])
        md += mdtable(["visit", "n", "settings", "queries (H)", *CELLS, ORACLE], rows)
        md += [f"## {a}: by setting and visit", "", LABEL[a] + ". n = 1, 1..3 and 4..6." + note]
        md += mdtable(["setting", "visit", "n", "queries (H)", *CELLS],
                      [[k, v, ng, f"{M[a]['sv'][k][v][ng][FLAT]['queries']} ({M[a]['sv'][k][v][ng][FLAT]['fired']})"]
                       + [cs5(M[a]["sv"][k][v][ng][c]) for c in CELLS]
                       for k in SET1 for v in S9.visits(k) for ng in ("1", PRIMARY, SECONDARY)])
    return "\n".join(md).rstrip() + "\n"


def in_study(folder) -> bool:
    """folder is the study folder DIR (from the repository root) or inside it: real paths compared without case (the volume may
    ignore case; a part that does not exist keeps the case it is written in), and, when the study folder exists, folder and
    each of its existing ancestors against it by identity (os.path.samefile).  (summarize_v510.in_study with this DIR.)"""
    study = D.ROOT / DIR
    f, s = os.path.realpath(folder), os.path.realpath(study)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    if study.is_dir():
        p = Path(f)
        return any(q.exists() and os.path.samefile(q, study) for q in (p, *p.parents))
    return False


def summarize(X: dict, Xm: dict) -> tuple:
    """(M, M1, R, VR, SB, DC) of the loaded runs (load)."""
    M = {a: measures(X[a]) for a in ARMS}
    M1 = {a: mae_measures(Xm[a]) for a in ARMS}
    R = readings(M, M1)
    VR = {a: veto_report(Xm[a]) for a in ARMS}
    SB = {a: score_blocks(X[a], M[a]) for a in ARMS}
    DC = {a: decompositions(X[a]) for a in ARMS}
    return M, M1, R, VR, SB, DC


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 48 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="a development set: these stream seeds")
    a = ap.parse_args(argv)
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None else f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}): not the study's runs."
    if dev and in_study(a.out or a.dir):
        raise SystemExit(f"summarize_v511: a development summary (--seeds) may not write to the study folder {DIR} or inside it "
                         f"({a.out or a.dir}); give --out.  Nothing written.")
    precheck()
    X, Xm = load(a.dir, seeds)
    M, M1, R, VR, SB, DC = summarize(X, Xm)
    md, out = tables(M, M1, R, VR, SB, DC, dev, len(runs(seeds)), seeds), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds), arms=ARMS,
                                                        cells=list(CELLS), mae_cells=dict(MCELLS, veto=None), lam_cut=LAM_CUT,
                                                        limits=LIMITS, tol=TOL, readings=R, measures=M, mae=M1, veto=VR,
                                                        blocked_by_score=SB, decomposition=DC))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
