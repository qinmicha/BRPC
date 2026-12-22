"""v5.14 generator: a PlantSim-like synthetic for the unchanged v5.8 veto (specification docs/notes/v514_spec.md, binding).
SYNTHETIC RESPONSES of our own emulator: nothing here validates the method on the physical system.

Inputs and noise.  The 1,192 distinct input combinations (W, R, M1, M2, Q) of physical_data.csv mode 1 (sorted), permuted by
default_rng([514, seed, 0]); one standard normal per position of the permutation, default_rng([514, seed, 1]).  Batch j of a stream
(j = 0..29) owns positions 20 j .. 20 j + 19 and uses the first b of them: inputs and noise are the same for every midpoint, gap,
order and arm, and nested over b = 4, 10, 20.  A stream that needs more than the 1,192 combinations stops the generator.
  y = y_sim(x, theta*) + 0.10 e          (standardised; arm "none")
  y = the same + 0.025 h(theta*)         (arm "discrepancy", diagnostic; h of docs/notes/v57_spec.md = dim_real.h57, minutes)
Streams.  Midpoints 12.5, 17.5, 22.5 min, gaps 1, 2, 3, 5 min, levels midpoint -/+ gap / 2; order "up": A = the lower level, B = the
upper, "down": the reverse.  Stream A (batches 0-11), B (12-23), A' (24-29); B is the first visit (candidates: A's seven entrances),
A' the revisit (A's seven and B's seven).  Control A (0-11), A' (24-29): the same A, its same smoothed laws and the same A' batches
and generators, with A's seven entrances only (a stream in which B never happened; its positions 12-23 stay empty).
Queries n = 1..6 (v5.8's horizon) at B, A' and the control's A'.  Rules: flat, original (eps 0.45, W 0.25) with its evidence (the veto
is composed by the summary), reference (0.45, 0.02).  One stream number per seed: filter and smoother use the same random numbers
in every condition."""
from __future__ import annotations

import time
from typing import Dict, Sequence

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_real as R

from . import core as C

STUDY = "v514"
VERSION = "v5.14 veto on a PlantSim-like synthetic"
SPEC = "docs/notes/v514_spec.md"
DIR = "figs/recall/s14/v5.14"
GEN = "tools/recall_explore/gen_v514.py"
SEEDS = C.STUDY_SEEDS[STUDY]                     # 2400-2499
TAG = 514
N_INPUTS, BLOCK = 1192, 20
MIDS, GAPS, SIZES, ORDERS = (12.5, 17.5, 22.5), (1, 2, 3, 5), (4, 10, 20), ("up", "down")
ARMS = {"none": 0.0, "discrepancy": 0.025}
SEG = dict(A=(0, 12), B=(12, 12), A2=(24, 6))    # (first batch, batches)
NOISE = 0.10
HORIZON = 6
RULES = {"original": (C.EPS, C.W25), "reference": (C.EPS, C.W02)}
STREAMS = ("main", "control")


def runs(seeds: Sequence[int] = SEEDS) -> Dict[tuple, str]:
    """{(seed,): file name without .json}: one run per seed holds every condition."""
    return {(s,): f"s{s}" for s in seeds}


def design() -> dict:
    return dict(mids=list(MIDS), gaps=list(GAPS), sizes=list(SIZES), orders=list(ORDERS), arms=dict(ARMS), noise=NOISE,
                segments={k: list(v) for k, v in SEG.items()}, block=BLOCK, inputs=N_INPUTS, horizon=HORIZON,
                rules={k: list(v) for k, v in RULES.items()}, particles=C.M_PART, tag=TAG)


_X = None


def inputs() -> np.ndarray:
    """The distinct input combinations of mode 1, raw units, sorted."""
    global _X
    if _X is None:
        x = np.unique(R.plant_frame(1)[list(R.X_COLS)].to_numpy(float), axis=0)
        if len(x) != N_INPUTS:
            C.fail(f"{len(x)} distinct input combinations, expected {N_INPUTS}")
        _X = x
    return _X


def draw(seed: int, batches: int = SEG["A2"][0] + SEG["A2"][1]) -> tuple:
    """(standardised inputs, noise) of positions 0 .. 20 batches - 1 of the seed's permutation; stops where they run out."""
    x, need = inputs(), BLOCK * int(batches)
    if need > len(x):
        C.fail(f"v5.14: a stream of {batches} batches needs {need} input combinations, there are {len(x)}")
    p = np.random.default_rng([TAG, int(seed), 0]).permutation(len(x))
    e = np.random.default_rng([TAG, int(seed), 1]).standard_normal(len(x))
    return R.emulator().x_s(x[p[:need]]), e[:need]


def levels(mid: float, gap: float, order: str) -> tuple:
    """(A, B) in minutes."""
    lo, hi = mid - gap / 2.0, mid + gap / 2.0
    return (lo, hi) if order == "up" else (hi, lo)


def stream(xs: np.ndarray, e: np.ndarray, a: float, bb: float, b: int, amp: float) -> list:
    """The 30 batches of the stream A, B, A' of levels a, bb (minutes) with b rows per batch and discrepancy amplitude amp."""
    emu = R.emulator()
    pos = np.arange(len(xs)).reshape(-1, BLOCK)[:, :b]
    lev = np.empty(len(xs))
    for s, v in (("A", a), ("B", bb), ("A2", a)):
        t, n = SEG[s]
        lev[BLOCK * t:BLOCK * (t + n)] = v
    th = emu.theta_s(lev)
    f = emu.y_sim(xs, emu.theta_s(np.array([a, bb])))[(lev == bb).astype(int), np.arange(len(xs))]
    y = f + NOISE * e + (amp * R.h57(lev) if amp else 0.0)
    return [C.level_batches(pos[j:j + 1], xs, y, th, int(SEG["B"][0] <= j < SEG["A2"][0]))[0] for j in range(len(pos))]


COLS = ("arm", "mid", "gap", "b", "order", "stream", "visit", "n", "theta", "n_cand", "d2_same_min", "d2_diff_min", "win", "same", "k",
        "wtrue", "fired", "lam", "flat_est", "flat_err", "original_est", "original_err", "reference_est", "reference_err")


def record(seed: int, M: int = C.M_PART, conditions: Sequence[tuple] = None) -> dict:
    """Every query of a seed as columns, with the saved posteriors of flat and original (dim_borrow.CALIB_KEYS); conditions: a
    subset of (arm, midpoint, gap, b, order) (tests)."""
    t0, sid = time.perf_counter(), C.sid_of(STUDY, seed)
    xs, e = draw(seed)
    out = {c: [] for c in COLS}
    cal = {r: {k: [] for k in B.CALIB_KEYS} for r in ("flat", "original")}
    if conditions is None:
        conditions = [(arm, m, g, b, o) for arm in ARMS for m in MIDS for g in GAPS for b in SIZES for o in ORDERS]
    none = lambda v: float(v.min()) if v.size else float("nan")
    for arm, mid, gap, b, order in conditions:
        a, bb = levels(mid, gap, order)
        bank = C.Bank(stream(xs, e, a, bb, b, ARMS[arm]), list(SEG.values()), seed, sid, M)
        closed = {}
        for s, visit in (("A", None), ("B", "first"), ("A2", "rev")):
            tau, length = SEG[s]
            if visit:
                full = [x for v in closed.values() for x in v]
                sets = [("main", full)] + ([("control", closed["A"])] if visit == "rev" else [])
                for n in range(1, HORIZON + 1):
                    t, loc, cache = tau + n - 1, bank.flat(tau, n), {}
                    for name, ents in sets:
                        q = bank.query(tau, n, ents, RULES, loc, cache)
                        o, r = q["rules"]["original"], q["rules"]["reference"]
                        same = bank.reg[np.array(ents)] == bank.reg[t]
                        for c, v in zip(COLS, (arm, mid, gap, b, order, name, visit, n, a if visit == "rev" else bb, len(ents),
                                               none(q["D2"][same]), none(q["D2"][~same]), o["win"], o["same"], o["k"], o["wtrue"],
                                               o["fired"], o["lam"], float(loc["est"][0]), bank.err(loc["est"], t),
                                               float(o["run"]["est"][0]), bank.err(o["run"]["est"], t),
                                               float(r["run"]["est"][0]), bank.err(r["run"]["est"], t))):
                            out[c].append(v)
                        for c, run in (("flat", loc), ("original", o["run"])):
                            for k, v in bank.law(run, t).items():
                                cal[c][k].append(v)
            if s != "A2":
                closed[s] = bank.close(tau, tau + length - 1)
                if len(closed[s]) != length - C.M_WIN + 1:
                    raise AssertionError("v5.14: not seven entrances per closed segment")
    return dict(version=VERSION, study=STUDY, seed=int(seed), sid=int(sid), M=int(M), synthetic_response=True, queries=out, calib=cal,
                seconds=time.perf_counter() - t0)
