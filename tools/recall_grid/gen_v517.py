"""v5.17 streams and records: numerical audit of the moving grid filter (specification docs/notes/v517_spec.md, binding; the arms: arms.py).

Parts (one JSON per run):
  four     fresh, SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2), four rows: seeds 2700-2723.  The 1,192 distinct input combinations of
           mode 1 (gen_v514.inputs), 384 of them without replacement; eight segments of 12 batches, a random permutation of 7, 14, 16, 24 min
           and then the same one again (visits: start, first x 3, rev x 4).  Boundaries: true; delayed = every one two batches late;
           missed = every other one missed, the first included (stress.boundaries of v5.16).
  drift    fresh, the same seeds and responses, 50 uninterrupted batches of 20 rows: theta_t = 11.5 + 8.5 sin(2 pi t / 20 + phi), t = 0 .. 49,
           phi uniform on [0, 2 pi).  No boundary, so no memory: veto = flat.
           Generators default_rng([517, seed, k]): four k = 0 inputs, 1 noise, 2 order; drift 3 inputs, 4 noise, 5 phase.
  R4 R20 P4 P20    historical rows, descriptive: v5.8's streams (stress.replay) at seeds 2800-2805 paired with split ids 600-605; true
           boundaries, R4 also delayed and missed.
  mode0    historical, descriptive: the 1,200 rows of PlantSim mode 0, 60 batches of 20, uninterrupted.  One data set: the seed only moves
           the particles.
Arms: the grid at 1,201 and 4,801 points; the particle filter ARMS (pf1024 = the standard); existing = the code of v5.8-v5.16 at 1,024.
Four repetitions of every particle arm: stream numbers sids(), all other settings equal.  A repetition's arms start from the same generators;
the three boundary conditions of a stream share them too, so all agree up to the first true change.
A record: queries = one column per label and n, theta (truth, minutes), scored (from the first true change on, v5.16's rule; drift, mode0 and the
true boundaries: every batch), lag (batches since the last true change; none before the first), told (that change has a boundary, on time or
late), fired, win, k, d2, wtrue (weight of the selected entrances whose own batch has the query's level; evaluation only).
grid[points][law], law = flat | borrow: mean, sd, q025, q975, cov, and ev = log Z(H) / Z(U);  pf[arm][repetition][law]: the same, ev = lam, ess
(effective sample size / M after the batch), and of flat's last transition redraws (their number) and near (those within half a minute of
the truth).  Borrowing laws as if every veto let them, flat's numbers where the rule does not fire; the summary composes the vetoes."""
from __future__ import annotations

import math
import time
from types import SimpleNamespace
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from tools.recall_const import stress as T
from tools.recall_explore import core as C
from tools.recall_explore import gen_v514 as G4

from . import arms as A
from . import exact as E

STUDY = "v517"
VERSION = "v5.17 moving grid against particle filter"
SPEC = "docs/notes/v517_spec.md"
DIR = "figs/recall/s17/v5.17"
TAG = 517
SEEDS, SEEDS_H, SPLITS_H = tuple(range(2700, 2724)), tuple(range(2800, 2806)), tuple(range(600, 606))
LEVELS, LENGTH, ROWS4 = (7, 14, 16, 24), 12, 4                                  # four: minutes, batches per segment, rows per batch
DRIFT, ROWSD = 50, 20                                                           # drift: batches, rows per batch
MID, AMP, PERIOD = 11.5, 8.5, 20                                                # theta_t, minutes and batches
NOISE = G4.NOISE
REPS = 4
ARMS = {"pf512": (512, "systematic"), "pf1024": (1024, "systematic"), "pf1201": (1201, "systematic"), "pf4096": (4096, "systematic"),
        "pf1024 ancestors": (1024, "ancestors"), "pf1024 redraws": (1024, "redraws")}
STANDARD, EXISTING = "pf1024", "existing"
REAL = {"R4": ("plant1-replay", 4), "R20": ("plant1-replay", 20), "P4": ("plant1", 4), "P20": ("plant1", 20)}
PARTS = ("R4", "P4", "four", "R20", "P20", "mode0", "drift")                    # the long runs first
CONDITIONS = {"four": ("true", "delayed", "missed"), "R4": ("true", "delayed", "missed"), "drift": ("uninterrupted",), "mode0": ("uninterrupted",),
              "R20": ("true",), "P4": ("true",), "P20": ("true",)}
SPLIT_DEV = 950                                  # split ids of development runs: 950, 951, ...
NEAR = 0.5                                       # minutes
STATS = ("mean", "sd", "q025", "q975", "cov")
COLS = ("condition", "seg", "visit", "t", "n", "theta", "scored", "lag", "told", "fired", "win", "k", "d2", "wtrue")
COV_TOL = 1e-9


# ------------------------------------------------------------------------------------------------------------ runs
def name_of(part: str, seed: int, split: Optional[int] = None) -> str:
    return f"{part}_s{seed}" + ("" if split is None else f"_k{split:03d}")


def runs(seeds: Optional[Sequence[int]] = None) -> Dict[tuple, str]:
    """{(part, seed, split id or None): file name without .json}: the study's (seeds None), or a development set (the i-th seed once in every
    part, with split id 950 + i in the real ones)."""
    out = []
    for p in PARTS:
        pairs = zip(SEEDS_H, SPLITS_H) if seeds is None else ((int(s), SPLIT_DEV + i) for i, s in enumerate(seeds))
        if p in REAL:
            out += [(p, s, k) for s, k in pairs]
        else:
            out += [(p, int(s), None) for s in ((SEEDS_H if p == "mode0" else SEEDS) if seeds is None else seeds)]
    return {k: name_of(*k) for k in out}


def design() -> dict:
    return dict(points=list(E.POINTS), arms={a: list(v) for a, v in ARMS.items()}, standard=STANDARD, existing=C.M_PART, reps=REPS, W=C.W25,
                eps=C.EPS, refresh=C.M_WIN, noise=NOISE, tag=TAG, seeds=[SEEDS[0], SEEDS[-1]],
                four=dict(levels=list(LEVELS), segments=2 * len(LEVELS), length=LENGTH, rows=ROWS4),
                drift=dict(batches=DRIFT, rows=ROWSD, mid=MID, amplitude=AMP, period=PERIOD),
                historical=[list(k) for k in zip(SEEDS_H, SPLITS_H)], real={a: list(v) for a, v in REAL.items()},
                conditions={k: list(v) for k, v in CONDITIONS.items()}, delay=T.DELAY, near=NEAR)


# ------------------------------------------------------------------------------------------------------------ streams
def _fresh(seed: int, k: int, batches: int, rows: int, theta: np.ndarray) -> list:
    """Batches of `rows` distinct inputs with the responses y_sim(x, theta of the batch) + 0.10 e; generators [517, seed, k] and k + 1."""
    x, need = G4.inputs(), batches * rows
    if need > len(x):
        C.fail(f"v5.17: a stream of {need} rows, there are {len(x)} distinct input combinations")
    emu = R.emulator()
    xs = emu.x_s(x[np.random.default_rng([TAG, int(seed), k]).permutation(len(x))[:need]])
    e = np.random.default_rng([TAG, int(seed), k + 1]).standard_normal(need)
    th = np.repeat(emu.theta_s(theta), rows)
    values, at = np.unique(th, return_inverse=True)
    y = emu.y_sim(xs, values)[at, np.arange(need)] + NOISE * e
    return C.level_batches(np.arange(need).reshape(batches, rows), xs, y, th, 0)


def four(seed: int) -> SimpleNamespace:
    """batches, theta (minutes per batch), changes (first batches of the segments after the first), visits (per segment)."""
    order = np.random.default_rng([TAG, int(seed), 2]).permutation(len(LEVELS))
    levels = np.tile(np.array(LEVELS, float)[order], 2)
    th, n = np.repeat(levels, LENGTH), len(levels)
    return SimpleNamespace(batches=_fresh(seed, 0, len(th), ROWS4, th), theta=th, changes=[LENGTH * i for i in range(1, n)],
                           visits=["start"] + ["first"] * (n // 2 - 1) + ["rev"] * (n // 2), facts=dict(levels=levels.tolist()))


def drift(seed: int) -> SimpleNamespace:
    phi = float(np.random.default_rng([TAG, int(seed), 5]).uniform(0.0, 2.0 * math.pi))
    th = MID + AMP * np.sin(2.0 * math.pi * np.arange(DRIFT) / PERIOD + phi)
    return SimpleNamespace(batches=_fresh(seed, 3, DRIFT, ROWSD, th), theta=th, changes=[], visits=["start"], facts=dict(phase=phi))


def real(part: str, seed: int, split: int) -> SimpleNamespace:
    """A redraw of a v5.8 stream (stress.replay)."""
    st = T.replay(seed, split, *REAL[part])
    vis = ["start"] + ["rev" if s["revisit"] else "first" for s in st.segments[1:]]
    return SimpleNamespace(batches=st.batches, theta=np.array([T.minutes(st.fam, b["th"]) for b in st.batches]), label=st.label, visits=vis,
                           changes=[int(s["tau"]) for s in st.segments[1:]],
                           facts=dict(levels=[C.LEVELS[s["reg"]] for s in st.segments], **{k: st.info[k] for k in ("name", "batch", "row_split",
                                                                                                                   "split_id", "response")}))


def make(part: str, seed: int, split: Optional[int] = None) -> SimpleNamespace:
    if part in REAL:
        return real(part, seed, split)
    if part == "mode0":
        st = T.make("mode0", seed, 0.0)
        return SimpleNamespace(batches=st.batches, theta=st.theta, changes=[], visits=["start"], facts={})
    return (four if part == "four" else drift)(seed)


def sids(part: str, seed: int, label: Optional[str] = None) -> list:
    """The stream numbers of the repetitions; the real parts' first one is the existing screen's own (so v5.16's of the same redraw)."""
    if part in REAL:
        return [D.stream_number(label, int(seed), "real", f"r{r}" if r else "") for r in range(REPS)]
    return [C.sid_of(STUDY, seed, f"{part} r{r}") for r in range(REPS)]


def boundaries(condition: str, T_: int, changes: Sequence[int]) -> list:
    """The first batches of the later segments: the true changes, none, or stress.boundaries (delayed, missed)."""
    return [int(c) for c in changes] if condition == "true" else T.boundaries(condition, T_, changes, [])


# ------------------------------------------------------------------------------------------------------------ one record
def labels(st: SimpleNamespace, condition: str) -> tuple:
    """(segments, [the evaluation labels of every batch, in stream order]) of a condition: seg, visit (true boundaries only), t, n, theta, scored,
    lag, told."""
    n = len(st.theta)
    segs = T.segments(boundaries(condition, n, st.changes), n)
    told = set(st.changes[1::2] if condition == "missed" else st.changes)
    start = st.changes[0] if condition in ("delayed", "missed") else 0
    out = []
    for g, (tau, length) in enumerate(segs):
        for i in range(length):
            t = tau + i
            last = max((c for c in st.changes if c <= t), default=None)
            out.append(dict(condition=condition, seg=g, visit=st.visits[g] if condition == "true" else "", t=t, n=i + 1, theta=float(st.theta[t]),
                            scored=int(t >= start), lag=None if last is None else t - last, told=None if last is None else int(last in told)))
    return segs, out


class Law:
    """The columns of one law (flat or borrow) of one arm."""

    def __init__(self, extra: Sequence[str]):
        self.c = {k: [] for k in (*STATS, *extra)}

    def add(self, s: tuple, theta: float, **extra) -> None:
        m, sd, lo, hi = s
        for k, v in dict(zip(STATS, (m, round(sd, 6), round(lo, 6), round(hi, 6), int(lo - COV_TOL <= theta <= hi + COV_TOL))), **extra).items():
            self.c[k].append(v)


def record(part: str, seed: int, split: Optional[int] = None, reps: int = REPS, arms: Optional[Sequence[str]] = None,
           points: Sequence[int] = E.POINTS, conditions: Optional[Sequence[str]] = None) -> dict:
    """One run.  reps, arms (of ARMS and existing), points, conditions: a part of it (tests, noise of development seeds)."""
    t0, st = time.perf_counter(), make(part, seed, split)
    arms = (*ARMS, EXISTING) if arms is None else tuple(arms)
    sid, sh, L = sids(part, seed, getattr(st, "label", None)), A.Shared(st.batches), {p: {} for p in points}
    keep = lambda a: dict(flat=Law(("ess",) if a == EXISTING else ("ess", "redraws", "near")), borrow=Law(("ev", "ess")))
    grid = {p: dict(flat=Law(()), borrow=Law(("ev",))) for p in points}
    pf = {(a, r): keep(a) for a in arms for r in range(reps)}
    q, cut, busy, hist = {c: [] for c in COLS}, {}, {a: np.zeros(2) for a in (*points, *arms)}, {k: [] for k in pf if k[0] != EXISTING}
    for cond in CONDITIONS[part] if conditions is None else conditions:
        segs, lab = labels(st, cond)
        cut[cond] = [tau for tau, _ in segs[1:]]
        go = {p: A.GridArm(sh, p, L[p]) for p in points}
        for a, r in pf:
            go[a, r] = A.Existing(sh, segs, seed, sid[r]) if a == EXISTING else A.ParticleArm(sh, *ARMS[a], seed, sid[r])
        rows, sec = A.run(sh, segs, go)
        for x, row in zip(lab, rows):
            if (x["seg"], x["t"], x["n"]) != (row["seg"], row["t"], row["n"]):
                raise AssertionError("v5.17: the queries are not in stream order")
            th, sel = x["theta"], row["sel"]
            own = None if sel is None else float(sel[1] @ (st.theta[sel[0]] == st.theta[row["t"]]))
            for c, v in dict(x, fired=sel is not None, win=row["win"], k=row["k"], d2=row["d2"] if row["n"] <= sh.m else None, wtrue=own).items():
                q[c].append(v)
            for p in points:
                o = row["out"][p]
                grid[p]["flat"].add(o["flat"], th)
                grid[p]["borrow"].add(o["borrow"] or o["flat"], th, ev=o["ev"])
            for k, z in pf.items():
                o, more = row["out"][k], {}
                if k[0] != EXISTING:
                    at = o["redrawn"]                                            # none at n = 1: no transition
                    near = None if at is None else int((np.abs(sh.prob.err_zero + sh.prob.err_scale * at - th) <= NEAR).sum())
                    more = dict(redraws=None if at is None else len(at), near=near)
                z["flat"].add(o["flat"], th, ess=o["ess"], **more)
                z["borrow"].add(o["borrow"] or o["flat"], th, ev=o["ev"], ess=o.get("ess_b"))
        for a in go:
            busy[a if a in L else a[0]] += [sum(sec["query"][a]), sum(sec["close"][a])]
        for k, v in hist.items():
            v += go[k].pf.hist_ess
    cols = lambda z: {law: v.c for law, v in z.items()}
    return dict(version=VERSION, study=STUDY, part=part, seed=int(seed), split=None if split is None else int(split), sids=sid[:reps],
                reps=int(reps), synthetic_response=part in ("four", "drift"), facts=st.facts, changes=list(st.changes), boundaries=cut, queries=q,
                grid={str(p): cols(z) for p, z in grid.items()}, pf={a: [cols(pf[a, r]) for r in range(reps)] for a in arms},
                history_ess={a: [[float(np.mean(hist[a, r])), float(np.min(hist[a, r]))] if hist[a, r] else None for r in range(reps)]
                             for a in arms if a != EXISTING},
                busy={str(a): [round(float(x), 3) for x in v] for a, v in busy.items()}, seconds=time.perf_counter() - t0)
