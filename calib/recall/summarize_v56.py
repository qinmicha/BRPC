"""Summary of v5.6, the confirmation of the tighter retrieval threshold eps = 0.20 (PlantSim and the 1-D screen; specification
docs/notes/v56_spec.md, binding; design in consultation 8 of the consultation log in docs/notes).  Run from the repository root:

    python -m calib.recall.summarize_v56 [--dir figs/recall/s06/v5.6] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v56 --dir <runs> --seeds 999 --ids 950 951        (a development set, marked as such)

Input: the 408 JSONs of figs/recall/logs/s06_v56_run.sh.  Two configurations of every stream, which differ only in tf.wflat
of the tuned file (W, the flat weight of the prior; check_tuned):
  w02  figs/recall/s02/v4o/tuned_v4o.json (W = 0.02, the method's own), --borrow flat original strict:0.20
  w25  figs/recall/s06/tuned_v56_wflat0.25.json (W = 0.25), --borrow flat original strict:0.20 strict:0.15 strict:0.25
PlantSim (calib/recall/dim_screen.py, settings of v5.3, --row_split both --calib, split ids K = 200 + 10 (seed - 1060) + j,
j = 0..9): <arm>_s<seed>_k<K, three digits>_<w02|w25>.json, arms R4 R20 (plant1-replay, 4 / 20 rows, real), P4 P20 (plant1,
real), E4 E20 (plant1-replay, SYNTHETIC RESPONSE: diagnostic).  1-D (calib/recall/quick_theta_screen.py, the eight v5.2
settings, both phases, --borrow_full): <setting>_s<seed>_<w02|w25>.json.  Stream seeds 1060-1062.
Cells (eps, W) and where they come from (labels carry both parameters):
  flat          flat of w02 (w25's flat is checked equal, number for number)
  (0.45, 0.02)  original of w02: the method ("original")
  (0.20, 0.02)  strict:0.20 of w02
  (0.45, 0.25)  original of w25 (= wflat:0.25 of a w02 run, v5.3's preferred, number for number: test_v56)
  (0.20, 0.25)  strict:0.20 of w25: the PRIMARY challenger
  (0.15, 0.25), (0.25, 0.25)  strict:0.15, strict:0.25 of w25: sensitivities, no role in a reading
Stops, naming the run, if one is missing or
  settings      is not the run of its name: stream, rows per batch, response, row split, split id, seed, label, rules, the
                calibration record (flat, original, strict:0.20: dim_borrow.CALIB_RECORD), particles, horizon, variant, sources,
                the settings block of its configuration (tuned file, W; eps 0.45, beta 1, m 6, q, h, sigma_eps); 1-D: the
                setting's stream options (summarize_v52.CFG1), cov-len:4, s2 floor, 1024 particles, both phases, horizon 6,
                full segments; no emulator intercept or correction;
  layout        (PlantSim) lacks a query, an entrance law or a value of its arm's design (labels from the replay order) or holds
                an impossible value; (1-D) the borrow records of a phase are not its batches t = 0..T-1 once each, in order,
                in segments 0, 1, ... of n = 1..len each (tau = the segment's first t; len, visit, no_hist the same within
                it; frozen exactly where n > 6; the first segment without history): a truncated phase stops;
  identities    a rule that does not fire is not the local (flat) estimate, flat fires, a history mass is not 1 - W where the
                rule fires (0 elsewhere); the two configurations of a stream differ where W cannot act: queries, stream, truth,
                retrieval (fired, k), flat (errors, estimates, posteriors), entrance laws, the queries without history;
  repeats       another run of its arm (setting) and configuration has flat's errors.
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Definitions (early = n <= 3; history-eligible queries; PlantSim minutes, 1-D theta units).  A run = one split (PlantSim) or one
seed with both phases pooled (1-D).  Every number: per run, mean over a seed's runs, then over the seeds; a ratio is formed
after that (numerator and denominator each averaged so).
  MAE first / rev / all   early MAE of a cell at first visits / revisits / all visits.
  first ratio             MAE first (cell) / MAE first (flat); ratio_seeds: the same per seed.
  gain                    MAE rev (flat) - MAE rev (cell).
  paired differences      (0.20, 0.25) minus each of flat, (0.45, 0.02), (0.45, 0.25): per run, seed means, mean over the seeds,
                          95 % t interval, exact sign-flip p (3 seeds: at least 0.25); |difference| < 1e-9 counts as 0.
  NTR_0, NTR_0.02, excess shares of early queries with Delta > 0, > 0.02, and mean max(Delta, 0); Delta = err(cell) - err(flat),
                          ties (|Delta| < 1e-9) and non-firing queries in the denominator.
  firing                  share of queries where the cell borrows, by n = 1..6 and visit.
  NTR and firing are printed to 4 decimals with (events / queries), both pooled over every run (rare events stay visible; the
  share itself is the mean of seed means, so it need not equal events / queries).
  per-level harm          (PlantSim) MAE(cell) - MAE(flat) per level (5 ... 30 min), early first visits and revisits.
  calibration             (PlantSim; cells with a calibration record) coverage of the 95 % interval, mean PIT, shares PIT < 0.025
                          and > 0.975, mean width q975 - q025 and sd of the posteriors after batch t (queries n <= 6); scope
                          "theta* < 30" (30 min is the edge of the prior box: coverage 0 by construction) and all levels.
Readings (fixed before the runs; limits LIMITS, every one with the tolerance TOL = 1e-9 of summarize_v53: "<=" is <= x + TOL,
">=" is >= x - TOL, "<" is < x - TOL; nan fails).  Keep (0.20, 0.25) for PlantSim only if all hold, else drop:
  1  first ratio <= 1.02 in each real setting (R4, R20, P4, P20);
  2  gain >= (2/3) max(0, gain of (0.45, 0.02)) in each real replay setting (R4, R20);
  3  mean first ratio over R4 and P4 <= that of (0.45, 0.25) - 0.01, and per seed (the mean of the seed's two ratios) lower
     (<) in at least 2 seeds;
  4  coverage (theta* < 30, all visits, n <= 6) >= that of (0.45, 0.25) - 0.02 in R4 and R20.
Sensitivities and the emu arms cannot rescue a failure.  1-D portability (whether 0.20 may replace 0.45 generally): reading 1 in
each of the eight 1-D settings, reading 2 in the recurring ones (H, P: the v5.2 choice of recurring settings), and a mean over the
eight settings of the early MAE ratio (all visits) below (<) that of (0.45, 0.25).  Its verdict counts only with a PlantSim keep.
Screening evidence: fresh redraws of reused rows (PlantSim), fresh seeds of one generator (1-D).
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
from . import dim_screen as D
from . import summarize_v52 as S2
from . import summarize_v53 as Z
from .dim_real import REPLAY_CHUNKS, replay_order
from .summarize_v52 import agg, dcell, f4, table, untie

VERSION = "v5.6 summary"
DIR = "figs/recall/s06/v5.6"
TUNED_W25 = "figs/recall/s06/tuned_v56_wflat0.25.json"
BASE = dict(alt="e0.45", sigma_eps=0.2, eps=0.45, beta=1.0, m=6, q=0.05, h=0.02)       # the settings block apart from tuned, W
CFGS = {"w02": dict(tuned=D.TUNED, wflat=0.02, rules=("original", "flat", "strict:0.20")),
        "w25": dict(tuned=TUNED_W25, wflat=0.25, rules=("original", "flat", "strict:0.20", "strict:0.15", "strict:0.25"))}
CALIB = ("original", "flat", "strict:0.20")      # the rules with a calibration record, both configurations
CELLS = {"flat": ("w02", "flat"), "(0.45, 0.02)": ("w02", "original"), "(0.20, 0.02)": ("w02", "strict:0.20"),
         "(0.45, 0.25)": ("w25", "original"), "(0.20, 0.25)": ("w25", "strict:0.20"), "(0.15, 0.25)": ("w25", "strict:0.15"),
         "(0.25, 0.25)": ("w25", "strict:0.25")}
CAL_CELLS = tuple(c for c, (_, r) in CELLS.items() if r in CALIB)
PRIMARY, ORIGINAL, REF = "(0.20, 0.25)", "(0.45, 0.02)", "(0.45, 0.25)"
PAIRS = ((PRIMARY, "flat"), (PRIMARY, ORIGINAL), (PRIMARY, REF))
SENS = ("(0.15, 0.25)", "(0.25, 0.25)")
ARMS = {"R4": ("plant1-replay", 4, "real"), "R20": ("plant1-replay", 20, "real"), "P4": ("plant1", 4, "real"),
        "P20": ("plant1", 20, "real"), "E4": ("plant1-replay", 4, "emu"), "E20": ("plant1-replay", 20, "emu")}
REAL, REPLAY, FOUR = ("R4", "R20", "P4", "P20"), ("R4", "R20"), ("R4", "P4")
SET1 = tuple(S2.CFG1)                            # H P H_nr10 P_nr10 H_nr18w P_nr18w H_stairs80 P_stairs80
RECUR1 = ("H", "P")
OPTS1 = {"H": "--design H",
         "P": "--design H --cfg partial_share=1.0",
         "H_nr10": "--design H --cfg no_reuse=0.45 --n_segments 10",
         "P_nr10": "--design H --cfg partial_share=1.0 no_reuse=0.45 --n_segments 10",
         "H_nr18w": "--design H --cfg no_reuse=0.45 b0_lo=3.5 b0_hi=11.5 --n_segments 18",
         "P_nr18w": "--design H --cfg partial_share=1.0 no_reuse=0.45 b0_lo=3.5 b0_hi=11.5 --n_segments 18",
         "H_stairs80": "--design H --cfg trend=stairs",
         "P_stairs80": "--design H --cfg partial_share=1.0 trend=stairs"}       # + the v5.2 options (figs/recall/logs/s02_v52.jobs)
SEEDS, SPLITS = (1060, 1061, 1062), 10
LEVELS, HORIZON, EARLY, EDGE = Z.LEVELS, 6, 3, 30
V = Z.V
LIMITS = dict(first=1.02, gain=2.0 / 3.0, margin=0.01, seeds=2, cov=0.02)
TOL = Z.TOL
DTOL = 0.02
VIS = ("first", "rev", "all")
SCOPES = {"theta* < 30": lambda lev: lev != EDGE, "all levels": lambda lev: lev > 0}
KEEP = "keep (0.20, 0.25) for PlantSim"
DROP = "drop (0.20, 0.25)"
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v56: {msg}")


# ------------------------------------------------------------------------------------------------------------ the runs
def split_ids(seed: int, ids=None) -> list:
    """The split ids of a stream seed: the study's K = 200 + 10 (seed - 1060) + j, j = 0..9; ids: a development set."""
    return list(ids) if ids is not None else [200 + SPLITS * (seed - SEEDS[0]) + j for j in range(SPLITS)]


def runs(seeds: Sequence[int] = SEEDS, ids=None) -> Dict[tuple, str]:
    """{(part, seed, K or None, configuration): file name without .json}, the PlantSim arms first."""
    out = {(a, s, k, c): f"{a}_s{s}_k{k:03d}_{c}" for a in ARMS for s in seeds for k in split_ids(s, ids) for c in CFGS}
    out.update({(x, s, None, c): f"{x}_s{s}_{c}" for x in SET1 for s in seeds for c in CFGS})
    return out


def check_tuned(root: Path = D.ROOT) -> None:
    """The W = 0.25 tuned file is the method's tuned file with tf.wflat = 0.25 and nothing else changed."""
    a, b = (json.loads((root / p).read_text(encoding="utf-8")) for p in (D.TUNED, TUNED_W25))
    w = b.get("tf", {}).get("wflat")
    if w != CFGS["w25"]["wflat"]:
        _fail(f"{TUNED_W25}: tf.wflat {w}, expected {CFGS['w25']['wflat']}")
    b["tf"]["wflat"] = a["tf"]["wflat"]
    if a != b or a["tf"]["wflat"] != CFGS["w02"]["wflat"]:
        _fail(f"{TUNED_W25} differs from {D.TUNED} in more than tf.wflat")


def settings_of(c: str) -> dict:
    """The settings block of a run of configuration c (dim_screen / quick_theta_screen load_settings, in its key order)."""
    return dict(tuned=CFGS[c]["tuned"], **{k: BASE[k] for k in ("alt", "sigma_eps", "eps", "beta", "m", "q", "h")},
                wflat=CFGS[c]["wflat"])


# ------------------------------------------------------------------------------------------------------------ PlantSim
def design(arm: str, seed: int) -> SimpleNamespace:
    """What the stream of an arm holds, from its plan alone (dim_real.make_real_stream): labels; queries (segment, n, visit),
    n = 1..HORIZON in every segment after the first; laws (segment, level, position) of each entrance batch with m batches
    left in its segment, the last segment apart (summarize_v53.design for any rows per batch)."""
    p, b = ARMS[arm][:2]
    ch = REPLAY_CHUNKS[b] if p != "plant1" else [(0, 200)]
    order = replay_order(seed, len(LEVELS), len(ch)) if p != "plant1" else [(r, 0) for r in range(len(LEVELS))]
    plan = [(r, ch[c][1] // b) for r, c in order]
    lab = [r for r, _ in plan]
    return SimpleNamespace(labels=lab, queries=[(g, n, "rev" if r in lab[:g] else "first") for g, (r, L) in enumerate(plan) if g
                                                for n in range(1, min(HORIZON, L) + 1)],
                           laws=[(g, r, i) for g, (r, L) in enumerate(plan[:-1]) for i in range(L - BASE["m"] + 1)])


def check_plant(rec: dict, arm: str, seed: int, K: int, c: str) -> list:
    """How a record's description differs from the run (arm, seed, K, configuration c) of the specification."""
    p, b, resp = ARMS[arm]
    i, bo = rec.get("real_info", {}), rec.get("borrow", {})
    got = dict(stream=rec.get("case"), seed=rec.get("seed"), split=i.get("row_split"), K=i.get("split_id"),
               response=i.get("response"), synthetic=i.get("synthetic_response"), label=rec.get("label"),
               version=(rec.get("version"), bo.get("version")), rules=bo.get("rules"),
               calib=sorted(bo.get("calib", {}).get("res", {}).get(V, {})), horizon=rec.get("horizon"),
               M=(rec.get("M"), rec.get("M_query")), n_eval=(rec.get("eval"), rec.get("n_eval")), kappa=rec.get("kappa"),
               mc_scale=(rec.get("mc_scale") or {}).get("mode"), sources=rec.get("sources"), dsim=bo.get("dsim"),
               variants=[[v.get(k) for k in ("name", "s2", "cov", "kappa")] for v in rec.get("variants", [])],
               settings=rec.get("settings"), extra=sorted(k for k in ("emu_intercept", "emu_corr", "v55") if k in i))
    want = dict(stream=dict(problem=p, batch=b), seed=seed, split="both", K=K, response=resp, synthetic=resp == "emu",
                label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20), version=("v4.4 dim screen", "v5.2 borrow"),
                rules=list(CFGS[c]["rules"]), calib=sorted(CALIB), horizon=HORIZON, M=(1024, 1024), n_eval=("sobol", 64),
                kappa=4.0, mc_scale="auto", sources=["flat"], dsim=BASE["eps"], variants=[[V, "floor", "none", 4.0]],
                settings=settings_of(c), extra=[])
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def contents_plant(rec: dict, arm: str, seed: int, c: str) -> list:
    """What a record lacks of its stream's design, and its impossible values (named without the values)."""
    w, bo, Q = design(arm, seed), rec["borrow"], rec["queries"]
    cal = bo["calib"]
    nq, nl = len(w.queries), len(w.laws)
    bad = []

    def same(name, got, want):
        n = sorted({len(x) for x in got})
        if n != [len(want)]:
            bad.append(f"{name}: {' / '.join(map(str, n))} (expected {len(want)})")
        elif list(zip(*got)) != want:
            bad.append(f"{name}: not those of the stream's design")

    def values(name, x, keys, n, law):
        x = {k: np.array(x.get(k, []), float) for k in keys}
        if any(len(v) != n for v in x.values()):
            bad.append(f"{name}: {' / '.join(str(len(v)) for v in x.values())} values (expected {n})")
        elif not all(np.isfinite(v).all() for v in x.values()):
            bad.append(f"{name}: missing or non-finite values")
        elif (not law and ((x["mae"] < 0).any() or not np.isin(x["fired"], (0, 1)).all()
                           or ((x["hmass"] < 0) | (x["hmass"] > 1)).any())) or (law and not (
                np.isin(x["cov"], (0, 1)).all() and (x["q025"] <= x["q975"]).all() and (x["sd"] >= 0).all()
                and ((x["pit"] >= 0) & (x["pit"] <= 1)).all())):
            bad.append(f"{name}: impossible values")
    th = lambda regs: [float(LEVELS[r]) for r in regs]
    same("segments", [rec["real_info"]["labels"]], [(r,) for r in w.labels])
    same("queries", [Q[k] for k in ("seg", "n", "visit")], w.queries)
    same("entrance laws", [cal["laws"][k] for k in ("seg", "reg", "pos")], w.laws)
    same("true thetas of the queries", [cal["theta"]], [(t,) for t in th(w.labels[g] for g, _, _ in w.queries)])
    same("true thetas of the entrance laws", [cal["laws"]["theta"]], [(t,) for t in th(r for _, r, _ in w.laws)])
    for r in CFGS[c]["rules"]:
        values(f"errors of {r}", bo["res"][V].get(r, {}), ("mae", "fired", "hmass"), nq, False)
    for r in CALIB:
        values(f"posteriors of {r}", cal["res"][V].get(r, {}), B.CALIB_KEYS, nq, True)
    values("entrance laws", cal["entrance"].get(V, {}), B.CALIB_KEYS, nl, True)
    return bad


def identities(err: Dict[str, np.ndarray], fired: Dict[str, np.ndarray], hmass: Dict[str, np.ndarray], W: float) -> list:
    """Within one run: flat never fires; a rule that does not fire has flat's error; history mass 1 - W where fired, else 0."""
    bad = []
    if fired["flat"].any():
        bad.append("flat fires")
    for r in err:
        f = fired[r]
        if (err[r][~f] != err["flat"][~f]).any():
            bad.append(f"{r} does not fire and is not the local estimate")
        if r != "flat" and not (np.all(np.abs(hmass[r][f] - (1.0 - W)) <= 1e-12) and np.all(hmass[r][~f] == 0.0)):
            bad.append(f"{r}: history mass not 1 - W = {1.0 - W:g} where it fires, 0 elsewhere")
    return bad


def pair_plant(a: dict, b: dict) -> list:
    """Where the configurations w02 (a) and w25 (b) of one stream must agree (W cannot act there)."""
    ba, bb, ca, cb = a["borrow"], b["borrow"], a["borrow"]["calib"], b["borrow"]["calib"]
    ra, rb = ba["res"][V], bb["res"][V]
    parts = dict(queries=(a["queries"], b["queries"]), stream=([a[k] for k in ("label", "sid", "T", "real_info", "case")],
                                                               [b[k] for k in ("label", "sid", "T", "real_info", "case")]),
                 sources=(a["res"], b["res"]), truth=(ba["truth"], bb["truth"]), no_hist=(ba["no_hist"], bb["no_hist"]),
                 N_next=(ba["N_next"], bb["N_next"]), flat=(ra["flat"], rb["flat"]),
                 posteriors_of_flat=(ca["res"][V]["flat"], cb["res"][V]["flat"]),
                 entrance_laws=([ca[k] for k in ("theta", "laws", "entrance", "no_hist")],
                                [cb[k] for k in ("theta", "laws", "entrance", "no_hist")]))
    for r in ("original", "strict:0.20"):
        parts[f"retrieval of {r}"] = ([ra[r][k] for k in ("fired", "k", "wtrue")], [rb[r][k] for k in ("fired", "k", "wtrue")])
    return [k for k, (x, y) in parts.items() if x != y]


def read_plant(r02: dict, r25: dict) -> SimpleNamespace:
    """The arrays of a checked pair of records (history-eligible queries): n, rev, lev; err, fired per cell; cal per
    calibration cell {CALIB_KEYS: array}."""
    Q = r02["queries"]
    rec = {"w02": r02, "w25": r25}
    lab = np.array(LEVELS)[np.array(r02["real_info"]["labels"], int)]
    res = lambda c, r: rec[c]["borrow"]["res"][V][r]
    return SimpleNamespace(
        n=np.array(Q["n"], int), rev=np.array(Q["visit"]) == "rev", lev=lab[np.array(Q["seg"], int)],
        err={x: np.array(res(c, r)["mae"], float) for x, (c, r) in CELLS.items()},
        fired={x: np.array(res(c, r)["fired"], bool) for x, (c, r) in CELLS.items()},
        cal={x: {k: np.array(rec[c]["borrow"]["calib"]["res"][V][r][k], float) for k in B.CALIB_KEYS}
             for x, (c, r) in CELLS.items() if x in CAL_CELLS})


def _plant_arrays(rec: dict, c: str) -> tuple:
    R = rec["borrow"]["res"][V]
    rl = CFGS[c]["rules"]
    return ({r: np.array(R[r]["mae"], float) for r in rl}, {r: np.array(R[r]["fired"], bool) for r in rl},
            {r: np.array(R[r]["hmass"], float) for r in rl})


# ------------------------------------------------------------------------------------------------------------ 1-D
def check_1d(js: dict, setting: str, seed: int, c: str) -> list:
    """How a 1-D JSON's description differs from the run (setting, seed, configuration c) of the specification."""
    cf, st = js.get("config", {}), js.get("streams", [])
    v = cf.get("v44") or {}
    v52 = v.get("v52") or {}
    got = dict(tool=js.get("tool"), grid="grid" in js, design=cf.get("design"),
               cfg={k: x for k, x in (cf.get("cfg") or {}).items() if k != "design"}, kappa=str(cf.get("kappa")),
               s2=v.get("s2"), particles=cf.get("particles"), phases=cf.get("phases"), seeds=cf.get("seeds"),
               rules=v.get("borrow"), horizon=v.get("borrow_horizon"), full=v52.get("full"), wflat=v52.get("wflat"),
               eps=v52.get("eps"), settings=js.get("settings"), streams=sorted((x.get("seed"), x.get("phase")) for x in st))
    want = dict(tool="calib.recall.quick_theta_screen", grid=False, design="H", cfg=S2.CFG1[setting], kappa="cov-len:4",
                s2="floor", particles=1024, phases=["reset", "random"], seeds=[seed], rules=list(CFGS[c]["rules"]),
                horizon=HORIZON, full=True, wflat=CFGS[c]["wflat"], eps=BASE["eps"], settings=settings_of(c),
                streams=[(seed, "random"), (seed, "reset")])
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def layout_1d(js: dict) -> list:
    """How the borrow records of each phase fall short of the full sequence of its stream (module text, "layout"): t = 0..T-1
    once each and in order, in segments 0, 1, ... each holding n = 1..len (tau its first t; len, visit and no_hist the same
    throughout; frozen exactly where n > HORIZON), the first one without history."""
    bad = []
    for st in js.get("streams", []):
        ph, T, R = st.get("phase"), st.get("T"), st.get("borrow")
        if (not isinstance(T, int) or isinstance(T, bool) or T < 1 or not isinstance(R, list)
                or not all(isinstance(r, dict) for r in R)):
            bad.append(f"phase {ph}: no number of batches T or no list of borrow records")
            continue
        if [r.get("t") for r in R] != list(range(T)):
            bad.append(f"phase {ph}: {len(R)} borrow records, t not 0..{T - 1} once each in order (truncated or out of order)")
            continue
        runs = []                                # [segment index, first record, end]: runs of equal seg
        for i, r in enumerate(R):
            if i and r.get("seg") == R[i - 1].get("seg"):
                runs[-1][2] = i + 1
            else:
                runs.append([r.get("seg"), i, i + 1])
        if [g for g, _, _ in runs] != list(range(len(runs))):
            bad.append(f"phase {ph}: segment indices not 0, 1, ... in runs")
        elif not all(r.get("n") == j + 1 and r.get("len") == b - a and r.get("tau") == a and r.get("frozen") == (j + 1 > HORIZON)
                     and r.get("visit") == R[a].get("visit") and r.get("no_hist") == R[a].get("no_hist")
                     for _, a, b in runs for j, r in enumerate(R[a:b])):
            bad.append(f"phase {ph}: a segment whose records are not n = 1..len (tau, len, visit, no_hist, frozen)")
        elif R[0].get("no_hist") is not True:
            bad.append(f"phase {ph}: the first segment has history")
    return bad


def queries_1d(js: dict) -> tuple:
    """(query fields, then err, fired, hmass per rule of the run, est of flat, original and strict:0.20, k of the last two) of
    every borrow record of both phases, in the file's order."""
    recs = [r for st in js["streams"] for r in st["borrow"]]
    rl = js["config"]["v44"]["borrow"]
    arr = lambda f: np.array([np.nan if f(r) is None else f(r) for r in recs], float)
    q = dict(n=arr(lambda r: r["n"]), t=arr(lambda r: r["t"]), theta=arr(lambda r: r["theta_star"]),
             elig=np.array([not r["no_hist"] for r in recs], bool), rev=np.array([r["visit"] == "rev" for r in recs], bool),
             visit_ok=all(r["visit"] in ("rev", "first") for r in recs), loc=arr(lambda r: r["err_local"]),
             dtrue=arr(lambda r: r["dtrue_all"]), phase=[st["phase"] for st in js["streams"] for _ in st["borrow"]])
    err = {r: arr(lambda x, r=r: x[r]["err"]) for r in rl}
    fired = {r: np.array([x[r]["fired"] for x in recs], bool) for r in rl}
    hmass = {r: arr(lambda x, r=r: x[r]["hmass"]) for r in rl}
    ests = {r: arr(lambda x, r=r: x[r]["est"]) for r in ("flat", "original", "strict:0.20")}
    ks = {r: arr(lambda x, r=r: x[r]["k"]) for r in ("original", "strict:0.20")}
    return q, err, fired, hmass, ests, ks


def contents_1d(q: dict, err: dict, fired: dict) -> list:
    bad = []
    if not q["visit_ok"]:
        bad.append("visits other than rev and first")
    if not q["elig"].any() or not np.isfinite(q["dtrue"][q["elig"]]).all():
        bad.append("no history-eligible query, or one without dtrue_all")
    if not all(np.isfinite(v).all() and len(v) == len(q["n"]) for v in list(err.values()) + [q["loc"]]):
        bad.append("missing or non-finite errors")
    elif (err["flat"] != q["loc"]).any():
        bad.append("flat is not the local estimate")
    if any(f[~q["elig"]].any() for f in fired.values()):
        bad.append("a rule fires without history")
    return bad


def pair_1d(a: tuple, b: tuple) -> list:
    """Where the configurations w02 (a) and w25 (b) of one 1-D stream must agree."""
    (qa, ea, fa, _, xa, ka), (qb, eb, fb, _, xb, kb) = a, b
    eq = lambda u, v: len(u) == len(v) and np.array_equal(u, v, equal_nan=True)
    parts = dict(queries=all(eq(qa[k], qb[k]) for k in ("n", "t", "theta", "elig", "rev", "loc", "dtrue"))
                 and qa["phase"] == qb["phase"],
                 flat=eq(ea["flat"], eb["flat"]) and eq(fa["flat"], fb["flat"]) and eq(xa["flat"], xb["flat"]))
    for r in ("original", "strict:0.20"):
        parts[f"retrieval of {r}"] = eq(fa[r], fb[r]) and eq(ka[r], kb[r])
    return [k for k, v in parts.items() if not v]


def run_1d(a: tuple, b: tuple) -> SimpleNamespace:
    """A 1-D run (one seed, both phases) on its history-eligible queries, per cell."""
    q, e = a[0], a[0]["elig"]
    by = {"w02": a, "w25": b}
    return SimpleNamespace(n=q["n"][e].astype(int), rev=q["rev"][e], lev=None,
                           err={x: by[c][1][r][e] for x, (c, r) in CELLS.items()},
                           fired={x: by[c][2][r][e] for x, (c, r) in CELLS.items()}, cal={})


# ------------------------------------------------------------------------------------------------------------ loading
def load(d: str, seeds: Sequence[int] = SEEDS, ids=None) -> Dict[str, Dict[tuple, SimpleNamespace]]:
    """{part: {(seed, K): run}} of every run, checked (module text); 1-D: K = None."""
    want = runs(seeds, ids)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out: Dict[str, Dict[tuple, SimpleNamespace]] = {}
    seen: Dict[tuple, str] = {}
    for (p, s, k, _), _n in [(x, n) for x, n in want.items() if x[3] == "w02"]:
        got = {}
        for c in CFGS:
            n = want[(p, s, k, c)]
            try:
                js = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
            except ValueError as e:              # a truncated or damaged file
                _fail(f"{n}.json is not readable JSON: {e}")
            if p in ARMS:
                bad = check_plant(js, p, s, k, c) or contents_plant(js, p, s, c) or identities(*_plant_arrays(js, c),
                                                                                                 CFGS[c]["wflat"])
                key = np.array(js["borrow"]["res"][V]["flat"]["mae"], float).tobytes()
            else:
                bad = check_1d(js, p, s, c) or layout_1d(js)
                if not bad:
                    x = queries_1d(js)
                    e = x[0]["elig"]
                    bad = contents_1d(*x[:3]) or identities(*({r: v[e] for r, v in y.items()} for y in x[1:4]),
                                                            CFGS[c]["wflat"])
                    js = x
                    key = x[1]["flat"].tobytes()
            if bad:
                _fail(f"{n}.json is not that run: " + "; ".join(bad))
            o = seen.setdefault((p, c, key), n)
            if o != n:
                _fail(f"{o} and {n} are the same stream")
            got[c] = js
        n = want[(p, s, k, "w25")]
        bad = pair_plant(got["w02"], got["w25"]) if p in ARMS else pair_1d(got["w02"], got["w25"])
        if bad:
            _fail(f"{n}.json and its w02 pair differ where W cannot act: {', '.join(bad)}")
        out.setdefault(p, {})[(s, k)] = read_plant(got["w02"], got["w25"]) if p in ARMS else run_1d(got["w02"], got["w25"])
    return out


# ------------------------------------------------------------------------------------------------------------ measures
def _mean(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else NAN


def per_seed(v: Dict[tuple, float]) -> Dict[int, float]:
    """{(seed, K): value} -> {seed: mean over its runs} (nan: no such query in any run of the seed)."""
    return {s: _mean([x for (z, _), x in v.items() if z == s]) for s in sorted({s for s, _ in v})}


def over(v: Dict[int, float]) -> float:
    return _mean(list(v.values()))


def vmask(q: SimpleNamespace, vis: str) -> np.ndarray:
    return q.rev if vis == "rev" else ~q.rev if vis == "first" else np.ones(len(q.n), bool)


def run_mae(q: SimpleNamespace, cell: str, vis: str, lev=None) -> float:
    """Early MAE of a cell in one run: first visits, revisits or all; of one level (lev) or all."""
    m = (q.n <= EARLY) & vmask(q, vis) & (True if lev is None else q.lev == lev)
    return _mean(q.err[cell][m])


def measure(X: Dict[tuple, SimpleNamespace], cell: str, lev=None) -> dict:
    """MAE, its seed values, flat's, the ratio and its seed values per visit; gain (module text)."""
    out = {}
    for vis in VIS:
        a = per_seed({k: run_mae(q, cell, vis, lev) for k, q in X.items()})
        f = per_seed({k: run_mae(q, "flat", vis, lev) for k, q in X.items()})
        out[vis] = dict(mae=over(a), flat=over(f), ratio=over(a) / over(f) if over(f) else NAN, seeds=a, flat_seeds=f,
                        ratio_seeds={s: a[s] / f[s] if f[s] else NAN for s in a})
    out["gain"] = out["rev"]["flat"] - out["rev"]["mae"]
    out["harm_first"] = out["first"]["mae"] - out["first"]["flat"]
    return out


def paired(X: Dict[tuple, SimpleNamespace], a: str, b: str) -> dict:
    """Paired differences a - b of the early MAE per visit: per run, seed means, over the seeds (agg)."""
    return {vis: agg(per_seed({k: float(untie(run_mae(q, a, vis) - run_mae(q, b, vis))) for k, q in X.items()}))
            for vis in VIS}


def ntr(X: Dict[tuple, SimpleNamespace], cell: str) -> dict:
    """NTR_0, NTR_0.02 and the positive excess of the early queries per visit (module text); NTR_0 and NTR_0.02 also with
    events (queries with Delta > 0, > 0.02) and queries (the early queries of the visit), pooled over every run."""
    out = {}
    for vis in VIS:
        v = {"ntr0": {}, "ntr02": {}, "excess": {}}
        ev, nq = {"ntr0": 0, "ntr02": 0}, 0
        for k, q in X.items():
            m = (q.n <= EARLY) & vmask(q, vis)
            d = untie(q.err[cell][m] - q.err["flat"][m])
            v["ntr0"][k], v["ntr02"][k], v["excess"][k] = (float(np.mean(x)) if m.any() else NAN
                                                           for x in (d > 0.0, d > DTOL, np.maximum(d, 0.0)))
            ev["ntr0"] += int((d > 0.0).sum())
            ev["ntr02"] += int((d > DTOL).sum())
            nq += int(m.sum())
        out[vis] = {w: dict(mean=over(per_seed(x)), seeds=per_seed(x), **(dict(events=ev[w], queries=nq) if w in ev else {}))
                    for w, x in v.items()}
    return out


def firing(X: Dict[tuple, SimpleNamespace], cell: str) -> dict:
    """Share of queries where the cell borrows, by visit and n (1..6, "early"): mean, and events (queries that borrow) and
    queries, pooled over every run."""
    ns = {**{str(i): (lambda q, i=i: q.n == i) for i in range(1, HORIZON + 1)}, "early": lambda q: q.n <= EARLY}
    out = {}
    for vis in ("first", "rev"):
        out[vis] = {}
        for n, f in ns.items():
            fx = {k: q.fired[cell][f(q) & vmask(q, vis)] for k, q in X.items()}
            out[vis][n] = dict(mean=over(per_seed({k: _mean(x.astype(float)) for k, x in fx.items()})),
                               events=int(sum(int(x.sum()) for x in fx.values())), queries=int(sum(x.size for x in fx.values())))
    return out


def rate(x: dict) -> str:
    """A share (NTR, firing) to 4 decimals with (events / queries) pooled over every run; '-' without a query."""
    return f"{f4(x['mean'])} ({x['events']}/{x['queries']})" if x["queries"] else "-"


def calibration(X: Dict[tuple, SimpleNamespace], cell: str) -> dict:
    """Coverage, mean PIT, PIT tails, width and sd of the posteriors (queries n <= 6) per scope and visit."""
    out = {}
    for sc, g in SCOPES.items():
        out[sc] = {}
        for vis in VIS:
            v = {w: {} for w in ("cov", "pit", "pit_lo", "pit_hi", "width", "sd")}
            nlaw = 0
            for k, q in X.items():
                m = g(q.lev) & vmask(q, vis)
                c = q.cal[cell]
                nlaw += int(m.sum())
                for w, x in (("cov", c["cov"]), ("pit", c["pit"]), ("pit_lo", c["pit"] < 0.025), ("pit_hi", c["pit"] > 0.975),
                             ("width", c["q975"] - c["q025"]), ("sd", c["sd"])):
                    v[w][k] = _mean(np.asarray(x, float)[m])
            out[sc][vis] = dict({w: over(per_seed(x)) for w, x in v.items()}, seeds={w: per_seed(x) for w, x in v.items()},
                                n=nlaw)
    return out


def measures(X: Dict[tuple, SimpleNamespace], plant: bool) -> dict:
    out = dict(cells={c: measure(X, c) for c in CELLS}, pairs={f"{a} - {b}": paired(X, a, b) for a, b in PAIRS},
               ntr={c: ntr(X, c) for c in CELLS if c != "flat"}, firing={c: firing(X, c) for c in CELLS if c != "flat"})
    if plant:
        out["levels"] = {str(lv): {c: measure(X, c, lv) for c in CELLS} for lv in LEVELS}
        out["calib"] = {c: calibration(X, c) for c in CAL_CELLS}
    return out


# ------------------------------------------------------------------------------------------------------------ readings
def cond(reading: str, setting: str, what: str, value, op: str, limit) -> dict:
    """One condition; op "<=", ">=" or "<" with the tolerance TOL (summarize_v53); nan fails."""
    f = {"<=": Z.le, ">=": Z.ge, "<": Z.lt}[op]
    return dict(reading=reading, setting=setting, what=what, value=float(value), op=op, limit=float(limit),
                met=bool(f(value, limit)))


def first_ratio_cond(M: dict, reading: str, settings: Sequence[str]) -> list:
    return [cond(reading, k, "first ratio of (0.20, 0.25)", M[k]["cells"][PRIMARY]["first"]["ratio"], "<=", LIMITS["first"])
            for k in settings]


def gain_cond(M: dict, reading: str, settings: Sequence[str]) -> list:
    return [cond(reading, k, "revisit gain of (0.20, 0.25) against (2/3) max(0, gain of (0.45, 0.02))",
                 M[k]["cells"][PRIMARY]["gain"], ">=", LIMITS["gain"] * max(0.0, M[k]["cells"][ORIGINAL]["gain"]))
            for k in settings]


def reading3(M: dict) -> list:
    """Mean first ratio over R4 and P4 at least 0.01 below (0.45, 0.25)'s, and lower in at least two seeds."""
    m = {c: float(np.mean([M[k]["cells"][c]["first"]["ratio"] for k in FOUR])) for c in (PRIMARY, REF)}
    seeds = sorted(M[FOUR[0]]["cells"][PRIMARY]["first"]["ratio_seeds"])
    ms = {c: {s: float(np.mean([M[k]["cells"][c]["first"]["ratio_seeds"][s] for k in FOUR])) for s in seeds}
          for c in (PRIMARY, REF)}
    lower = sum(Z.lt(ms[PRIMARY][s], ms[REF][s]) for s in seeds)
    return [dict(cond("3", "R4 + P4", "mean first ratio of (0.20, 0.25) against that of (0.45, 0.25) - 0.01", m[PRIMARY], "<=",
                      m[REF] - LIMITS["margin"]), ref=m[REF]),
            dict(cond("3", "R4 + P4", "seeds where the mean first ratio of (0.20, 0.25) is lower than that of (0.45, 0.25)",
                      lower, ">=", LIMITS["seeds"]), seeds=ms)]


def reading4(C: dict) -> list:
    """Real replay coverage (theta* < 30, all visits, n <= 6) at most 0.02 below (0.45, 0.25)'s at each batch size."""
    cv = lambda k, c: C[k][c]["theta* < 30"]["all"]["cov"]
    return [dict(cond("4", k, "coverage of (0.20, 0.25) against that of (0.45, 0.25) - 0.02", cv(k, PRIMARY), ">=",
                      cv(k, REF) - LIMITS["cov"]), ref=cv(k, REF)) for k in REPLAY]


def readings(MP: dict, M1: dict) -> dict:
    """The PlantSim readings 1-4 and the verdict; the 1-D portability reading and the general statement.
    MP[arm] and M1[setting] = measures(...)."""
    plant = (first_ratio_cond(MP, "1", REAL) + gain_cond(MP, "2", REPLAY) + reading3(MP)
             + reading4({k: MP[k]["calib"] for k in REPLAY}))
    keep = all(c["met"] for c in plant)
    r8 = {c: float(np.mean([M1[k]["cells"][c]["all"]["ratio"] for k in SET1])) for c in (PRIMARY, REF)}
    port = (first_ratio_cond(M1, "1-D 1", SET1) + gain_cond(M1, "1-D 2", RECUR1)
            + [dict(cond("1-D 3", "eight settings", "mean early MAE ratio (all visits) of (0.20, 0.25) against that of (0.45, 0.25)",
                         r8[PRIMARY], "<", r8[REF]), ref=r8[REF])])
    portable = all(c["met"] for c in port)
    general = (("eps 0.20 (W 0.25) may replace 0.45 generally" if portable else
                "eps 0.20 (W 0.25) for PlantSim only; 0.45 stays the general default") if keep else
               "eps 0.45 stays (PlantSim dropped the primary; the 1-D reading has no role)")
    failed = list(dict.fromkeys(f"{c['reading']} {c['setting']}" for c in plant if not c["met"]))      # reading 3 named once
    return dict(plant=plant, verdict=KEEP if keep else DROP, failed=failed,
                portability=port, portable=portable, general=general)


# ------------------------------------------------------------------------------------------------------------ output
def sg(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:+.4f}"


def seeds_txt(v: dict, fmt=f4) -> str:
    return ", ".join(fmt(x) for x in v.values())


def title(p: str) -> str:
    if p in ARMS:
        a, b, r = ARMS[p]
        return f"{p}: {a}{' [SEMI-SYNTHETIC]' * (a != 'plant1')}, {b} rows per batch, " + (
            "SYNTHETIC RESPONSE (diagnostic, no role)" if r == "emu" else "real responses")
    return f"1-D {p}" + (" (recurring)" if p in RECUR1 else "")


def tables(MP: dict, M1: dict, R: dict, dev: str, nruns: int, seeds: Sequence[int]) -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.6: the retrieval threshold eps = 0.20", "",
          (f"**{dev}** " if dev else "") + f"{nruns} runs, stream seeds {', '.join(map(str, seeds))}. Specification "
          "docs/notes/v56_spec.md; definitions calib/recall/summarize_v56.py. Cells (eps, W): eps = the retrieval threshold "
          "(scaled mean-curve distance), W = the flat weight of the prior (0.02 = the method's). Screening evidence: fresh redraws "
          "of reused PlantSim rows, fresh seeds of the 1-D generator.", "",
          "| cell | run | role |", "|---|---|---|"]
    role = {"flat": "reference", ORIGINAL: "reference: the method (original)", REF: "reference: v5.3's preferred (wflat:0.25)",
            PRIMARY: "PRIMARY challenger", "(0.20, 0.02)": "factorial cell", "(0.15, 0.25)": "sensitivity",
            "(0.25, 0.25)": "sensitivity"}
    md += [f"| {c} | {r} of {k} | {role[c]} |" for c, (k, r) in CELLS.items()]
    md += ["", "## Readings (PlantSim)", "",
           f"Verdict: **{R['verdict']}**" + (f" (failing: {', '.join(R['failed'])})" if R["failed"] else "") + ". "
           "Sensitivities and the synthetic-response arms cannot rescue a failure."]
    num = lambda c, x: f"{x:.0f}" if "seeds" in c else f4(x)          # the count of seeds of reading 3 as a count
    rows = [[c["reading"], c["setting"], c["what"], num(c, c["value"]), f"{c['op']} {num(c, c['limit'])}", yn[c["met"]]]
            for c in R["plant"]]
    md += table(["reading", "setting", "what", "value", "limit", "met"], rows)
    x = next(c["seeds"] for c in R["plant"] if "seeds" in c)
    md += ["Reading 3 per seed (mean first ratio over R4 and P4): (0.20, 0.25) " + ", ".join(f4(v) for v in x[PRIMARY].values())
           + "; (0.45, 0.25) " + ", ".join(f4(v) for v in x[REF].values()) + ".", "",
           "## 1-D portability (whether 0.20 may replace 0.45 generally)", "",
           f"Conditions met: **{yn[R['portable']]}**. Statement: **{R['general']}**."]
    md += table(["reading", "setting", "what", "value", "limit", "met"],
                [[c["reading"], c["setting"], c["what"], f4(c["value"]), f"{c['op']} {f4(c['limit'])}", yn[c["met"]]]
                 for c in R["portability"]])
    parts = [(k, MP[k]) for k in ARMS] + [(k, M1[k]) for k in SET1]
    md += ["## Early MAE (n <= 3) by cell", "",
           "MAE first / rev / all: seed means; ratio = cell / flat (per seed in brackets); gain = MAE rev (flat) - MAE rev (cell)."]
    for k, M in parts:
        rows = []
        for c in CELLS:
            m = M["cells"][c]
            rows.append([c, f4(m["first"]["mae"]), f"{f4(m['first']['ratio'])} ({seeds_txt(m['first']['ratio_seeds'])})",
                         f4(m["rev"]["mae"]), sg(m["gain"]), f4(m["all"]["mae"]), f4(m["all"]["ratio"])])
        md += [f"### {title(k)}"] + table(["cell", "MAE first", "first ratio (seeds)", "MAE rev", "gain", "MAE all", "all ratio"], rows)
    md += ["## Paired differences of the early MAE: (0.20, 0.25) minus flat, (0.45, 0.02), (0.45, 0.25)", "",
           "Per run, seed means, mean over the seeds [95% t interval] sign-flip p (seed values); negative = (0.20, 0.25) has the "
           "smaller error."]
    md += table(["setting", "pair", "first visits", "revisits", "all visits"],
                [[k, pr] + [dcell(M["pairs"][pr][v]) for v in VIS] for k, M in parts for pr in M["pairs"]])
    md += ["## Negative transfer: NTR_0 / NTR_0.02 / positive excess (early queries, Delta = cell - flat)", "",
           "Shares to 4 decimals (seed means) with (events/queries) pooled over every run; excess = mean max(Delta, 0) in the error's units "
           "(PlantSim minutes, 1-D theta units)."]
    md += table(["setting", "cell", "first visits", "revisits", "all visits"],
                [[k, c] + [" / ".join((rate(x["ntr0"]), rate(x["ntr02"]), f4(x["excess"]["mean"])))
                           for x in (M["ntr"][c][v] for v in VIS)] for k, M in parts for c in M["ntr"]])
    md += ["## Firing by n (share of queries that borrow)", "",
           "Shares to 4 decimals (seed means) with (queries that borrow/queries) pooled over every run."]
    ns = [str(i) for i in range(1, HORIZON + 1)] + ["early"]
    md += table(["setting", "cell", "visit"] + [f"n = {n}" if n != "early" else "n <= 3" for n in ns],
                [[k, c, v] + [rate(M["firing"][c][v][n]) for n in ns] for k, M in parts for c in M["firing"] for v in ("first", "rev")])
    md += ["## Per-level harm (PlantSim): MAE(cell) - MAE(flat), early, minutes", "",
           "first visits / revisits; '-' = no such query."]
    md += table(["arm", "cell"] + [f"{lv} min" for lv in LEVELS],
                [[k, c] + [f"{sg(L[str(lv)][c]['harm_first'])} / {sg(-L[str(lv)][c]['gain'])}" for lv in LEVELS]
                 for k, M in parts if k in ARMS for L in (M["levels"],) for c in CELLS if c != "flat"])
    for sc in SCOPES:
        md += [f"## Calibration of the posteriors after batch t (PlantSim, n <= 6): {sc}", "",
               "coverage of the 95% interval / mean PIT / share PIT < 0.025 / share PIT > 0.975 / mean width / mean sd (minutes)."
               + (" 30 min is the edge of the prior box (coverage 0 by construction there)." if sc == "all levels" else "")]
        md += table(["arm", "cell", "visits", "laws", "coverage / PIT / lo / hi / width / sd"],
                    [[k, c, v, str(x["n"]), " / ".join([f4(x["cov"]), f4(x["pit"]), f4(x["pit_lo"]), f4(x["pit_hi"]),
                                                        f4(x["width"]), f4(x["sd"])])]
                     for k, M in parts if k in ARMS for c in CAL_CELLS for v in VIS for x in (M["calib"][c][sc][v],)])
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 408 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="a development set: these stream seeds")
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="a development set: these split ids for every seed")
    a = ap.parse_args(argv)
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None and a.ids is None else (
        f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}, split ids "
        f"{' '.join(map(str, a.ids)) if a.ids else 'of the study'}): not the study's runs.")
    check_tuned()
    X = load(a.dir, seeds, a.ids)
    MP = {k: measures(X[k], True) for k in ARMS}
    M1 = {k: measures(X[k], False) for k in SET1}
    R = readings(MP, M1)
    md, out = tables(MP, M1, R, dev, len(runs(seeds, a.ids)), seeds), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds),
                                                        cells={c: list(v) for c, v in CELLS.items()}, limits=LIMITS,
                                                        readings=R, plantsim=MP, one_d=M1))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
