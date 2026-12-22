"""v5.16 records: constant theta inside a segment (specification docs/notes/v516_spec.md, binding; the arms: arms.py, the filter: grid.py, the
stress streams and their boundaries: stress.py).  Exploratory; no correction anywhere.

Parts (one JSON per run):
  R4 R20 P4 P20   v5.8's 30 redraws each (plant1-replay and plant1 at 4 and 20 rows, real responses, seeds 1080-1082, split ids 400-429), every
           batch of every segment, the first one included (visit "start": no history there).
  near     v5.13's near-repeats (gen_v513: mode-0 responses 0.5-2 min below nominal 10 and 15 min, n = 1, against the nominal level's history), its 30
           redraws (seeds 2300-2302 x 10) and seven configurations.
  syn      v5.14's generator (gen_v514, no discrepancy) on seeds 2600-2639: 12 settings (3 midpoints x 4 gaps) at b = 4, both orders, streams
           A(12) B(12) A'(6), the control without B; n = 1..6 (its horizon).
  stress   stress.py's drifting streams under every boundary condition, seeds 2600-2639.
  R4bounds the 30 redraws of R4 with every boundary two batches late, and with every other one missed (stress.py, kind R4).
Random numbers (the particle references only) are those of the earlier studies: v5.8's, v5.13's and v5.14's stream numbers, so pf flat and
pf veto on their seeds are their saved runs; R4bounds has R4's, so both parts agree in every number up to the first true change.
A record: queries = one column per label (LABELS) and n, theta (truth, saved unit: minutes, or theta units on slope and mixed), fired, win, k,
d2 (smallest squared distance; none after n = 6), wtrue (the selection's weight on the query's own level; near: the nominal level; none in
stress and R4bounds), lam (the particle filter's evidence; from n = 7 on that of n = 6);  lz[dynamics][law] = log Z_n(law) / Z_n(U) (none
where the rule does not fire);  post[filter] = mean, sd, 2.5 % and 97.5 % quantiles and coverage of every filter of arms.RAW, borrowing
ones as if every veto let them.  The vetoes and so the arms are composed by the summary from fired and lz (arms.borrows)."""
from __future__ import annotations

import time
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_screen as D
from calib.recall import summarize_v58 as S8
from tools.recall_explore import core as C
from tools.recall_explore import gen_v513 as G3
from tools.recall_explore import gen_v514 as G4

from . import arms as A
from . import grid as G
from . import stress as T

STUDY = "v516"
VERSION = "v5.16 constant theta inside a segment"
SPEC = "docs/notes/v516_spec.md"
DIR = "figs/recall/s16/v5.16"
SEEDS = tuple(range(2600, 2640))
ROWS_B = 4                                       # syn: rows per batch
REAL = {"R4": ("plant1-replay", 4), "R20": ("plant1-replay", 20), "P4": ("plant1", 4), "P20": ("plant1", 20)}      # stream, rows per batch
PARTS = ("stress", "P4", "R4bounds", "syn", "R4", "R20", "P20", "near")      # the long runs first
SPLIT = (*REAL, "R4bounds")                      # the parts named by seed and split id
CONDITIONS = tuple((m, g, ROWS_B, o) for m in G4.MIDS for g in G4.GAPS for o in G4.ORDERS)
SPLIT_DEV = 950                                  # split ids of development runs: 950, 951, ...
STUDY_REAL = {"near": tuple((s, j) for s in G3.SEEDS for j in range(G3.REDRAWS)),
              **{a: tuple((s, k) for s in S8.SEEDS for k in S8.split_ids(s)) for a in SPLIT}}
POST = ("mean", "sd", "q025", "q975", "cov")
COV_TOL = 1e-9
STRESSED = ("kind", "setting", "condition", "seg", "t", "scored")
LABELS = {"syn": ("mid", "gap", "b", "order", "stream", "visit"), "near": ("b", "config", "level"), "stress": STRESSED, "R4bounds": STRESSED,
          **{a: ("seg", "visit") for a in REAL}}


# ------------------------------------------------------------------------------------------------------------ runs
def name_of(part: str, seed: int, j: Optional[int]) -> str:
    return f"{part}_s{seed}" + ("" if j is None else f"_r{j:02d}" if part == "near" else f"_k{j:03d}")


def runs(seeds: Optional[Sequence[int]] = None, real: int = 1) -> Dict[tuple, str]:
    """{(part, seed, redraw or split id or None): file name without .json}: the study's (seeds None), or a development set: each seed once in
    stress and syn and with `real` redraws in every real part."""
    out = []
    for p in PARTS:
        if p in STUDY_REAL:
            out += [(p, s, j) for s, j in STUDY_REAL[p]] if seeds is None else [
                (p, int(s), j + SPLIT_DEV * (p != "near")) for s in seeds for j in range(int(real))]
        else:
            out += [(p, int(s), None) for s in (SEEDS if seeds is None else seeds)]
    return {k: name_of(*k) for k in out}


def design() -> dict:
    return dict(points=G.POINTS, dynamics=dict(moving="q, h of the filter", constant=[0, 0], hazard="q = 0, h of the filter"),
                tau={a: list(t) for a, t in A.TAUS.items()}, masses=G.MEASURE, W=C.W25, eps=C.EPS, refresh=C.M_WIN, cut="1/3", particles=C.M_PART,
                syn=dict(mids=list(G4.MIDS), gaps=list(G4.GAPS), b=ROWS_B, orders=list(G4.ORDERS), noise=G4.NOISE,
                         segments={k: list(v) for k, v in G4.SEG.items()}, n=G4.HORIZON, tag=G4.TAG),
                near=dict(configs={str(b): list(c) for b, c in G3.CONFIGS.items()}, levels=list(G3.NEAR), tag=G3.TAG),
                stress=dict(settings={k: list(v) for k, v in T.SETTINGS.items()}, conditions={k: list(v) for k, v in T.CONDITIONS.items()},
                            replay=list(T.REPLAY),
                            rows=T.ROWS, total=T.TOTAL, theta0=T.THETA0, drift=T.DRIFT, wiggle=T.WIGGLE, plan=dict(T.PLAN), delay=T.DELAY,
                            detector=T.DETECTOR), real={a: list(v) for a, v in REAL.items()}, seeds=[SEEDS[0], SEEDS[-1]],
                redraws={p: [list(k) for k in v] for p, v in STUDY_REAL.items()})


# ------------------------------------------------------------------------------------------------------------ one record
class Rows:
    """The columns of a record (module text)."""

    def __init__(self, part: str, raw: Sequence[str] = A.RAW, stored: Sequence[str] = A.STORED):
        self.part = part
        self.q = {c: [] for c in (*LABELS[part], "n", "theta", "fired", "win", "k", "d2", "wtrue", "lam")}
        self.lz = {d: {a: [] for a in A.TAUS} for d in stored}
        self.post = {c: {k: [] for k in POST} for c in raw}

    def add(self, r: dict, theta: float, own=None, **labels) -> None:
        """A row of arms.Stream.segment with its truth theta and labels; own: the batches of the query's own level (evaluation only)."""
        w = None if own is None or not r["fired"] else float(r["sel"][1] @ np.isin(r["sel"][0], own))
        d2 = r["d2"] if r["n"] <= C.M_WIN else None
        for c, v in dict(labels, n=r["n"], theta=float(theta), fired=r["fired"], win=r["win"], k=r["k"], d2=d2, wtrue=w, lam=r["lam"]).items():
            self.q[c].append(v)
        for d, z in self.lz.items():
            for i, a in enumerate(z):
                z[a].append(r["lz"][d][i] if r["fired"] else None)
        for c, z in self.post.items():
            m, sd, lo, hi = r["post"][c]
            for k, v in zip(POST, (m, round(sd, 6), round(lo, 6), round(hi, 6), int(lo - COV_TOL <= theta <= hi + COV_TOL))):
                z[k].append(v)

    def record(self, seed: int, j, sid, M: int, t0: float, **more) -> dict:
        return dict(version=VERSION, study=STUDY, part=self.part, seed=int(seed), draw=None if j is None else int(j), sid=sid, M=int(M),
                    synthetic_response=self.part == "syn", queries=self.q, lz=self.lz, post=self.post, seconds=time.perf_counter() - t0, **more)


minutes = T.minutes
FACTS = ("name", "batch", "row_split", "split_id", "response", "prior_min", "sigma", "sigma_floor")          # of a redraw's own record


def raw_of(kw: dict) -> dict:
    """What Rows holds for Stream's options (tests run part of the filters)."""
    dyn, pf = kw.get("dynamics", A.DYNAMICS), kw.get("particles", True)
    return dict(raw=[c for c in A.RAW if c.split()[0] in dyn or (pf and c.startswith("pf"))], stored=[d for d in A.STORED if d in dyn])


# ------------------------------------------------------------------------------------------------------------ the parts
def record_real(part: str, seed: int, split: int, M: int = C.M_PART, **kw) -> dict:
    """One redraw of a v5.8 stream (dim_real.make_real_stream, --row_split both): every batch.  kw: options of arms.Stream (tests)."""
    t0, (name, b) = time.perf_counter(), REAL[part]
    st = T.replay(seed, split, name, b)
    sid, segs, X = D.stream_number(st.label, seed, "real", ""), [(s["tau"], s["len"]) for s in st.segments], Rows(part, **raw_of(kw))
    reg = np.array([x["reg"] for x in st.batches])
    for r in A.run_stream(A.Stream(A.plant(), st.batches, segs, seed, sid, M, **kw), segs):
        g, t = r["seg"], r["t"]
        X.add(r, minutes(st.fam, st.batches[t]["th"]), np.flatnonzero(reg == reg[t]), seg=g,
              visit="start" if not g else "rev" if st.segments[g]["revisit"] else "first")
    return X.record(seed, split, sid, M, t0, labels=[int(s["reg"]) for s in st.segments], info={k: st.info[k] for k in FACTS})


def record_near(seed: int, redraw: int, M: int = C.M_PART, sizes: Sequence[int] = G3.SIZES, **kw) -> dict:
    """The near-repeats of one redraw of v5.13, its histories and positions (gen_v515.record_near)."""
    t0, sid, X = time.perf_counter(), C.sid_of(G3.STUDY, seed, f"r{int(redraw)}"), Rows("near", **raw_of(kw))
    rw, p = G3.rows(seed, redraw), A.plant()
    for b in sizes:
        hist, _, near = G3.batches(rw, b)
        for t, x in near.items():
            l = x["reg"]
            for H, confs in ((6, ("K1",)), (12, ("K1of12", "K7of12"))):
                confs = [c for c in confs if c in G3.CONFIGS[b]]
                if not confs:
                    continue
                s = A.Stream(p, hist[l][:H] + [None] * (t - H) + [x], [(0, H), (t, 1)], seed, sid, M, **kw)
                ents = s.close(0, H - 1)
                for c in confs:
                    X.add(s.segment(t, 1, ents[:G3.K_OF[c]])[0], minutes(p.prob, x["th"]), ents, b=b, config=c, level=C.LEVELS[l])
    return X.record(seed, redraw, sid, M, t0, rows={
        str(C.LEVELS[l]): dict(hist=r["hist"].tolist(), near=r["near"].tolist()) for l, r in rw.items() if r["near"] is not None})


def record_syn(seed: int, M: int = C.M_PART, conditions: Sequence[tuple] = CONDITIONS, n_max: int = G4.HORIZON, **kw) -> dict:
    """One seed of v5.14's generator; conditions: (midpoint, gap, b, order)."""
    t0, sid, X = time.perf_counter(), C.sid_of(G4.STUDY, seed), Rows("syn", **raw_of(kw))
    xs, e = G4.draw(seed)
    (_, nA), (tB, nB), (tR, _) = (G4.SEG[k] for k in ("A", "B", "A2"))
    for mid, gap, b, order in conditions:
        a, bb = G4.levels(mid, gap, order)
        s = A.Stream(A.plant(), G4.stream(xs, e, a, bb, b, 0.0), list(G4.SEG.values()), seed, sid, M, **kw)
        first = s.close(0, nA - 1)
        lab = dict(mid=mid, gap=gap, b=b, order=order)
        for r in s.segment(tB, n_max, first):
            X.add(r, bb, (), stream="main", visit="first", **lab)
        both = first + s.close(tB, tB + nB - 1)
        if (len(first), len(both)) != (7, 14):
            raise AssertionError("v5.16: not seven entrances per closed segment")
        for name, ents in (("main", both), ("control", first)):
            for r in s.segment(tR, n_max, ents):
                X.add(r, a, first, stream=name, visit="rev", **lab)
    return X.record(seed, None, sid, M, t0)


def under(X: Rows, st, alarms: list, sid: int, M: int, **kw) -> dict:
    """Adds the rows of a stress.make stream under every boundary condition of its kind; returns its facts.  The arms get the batches and the
    boundaries of the condition, nothing else."""
    n, start = len(st.batches), st.changes[0] if st.changes else 0
    cut = {c: T.boundaries(c, n, st.changes, alarms) for c in T.CONDITIONS[st.kind]}
    for c, b in cut.items():
        segs = T.segments(b, n)
        for r in A.run_stream(A.Stream(st.problem, st.batches, segs, st.seed, sid, M, **kw), segs):
            X.add(r, st.theta[r["t"]], kind=st.kind, setting=st.setting, condition=c, seg=r["seg"], t=r["t"], scored=int(r["t"] >= start))
    return dict(kind=st.kind, setting=st.setting, sid=sid, batches=n, changes=st.changes, alarms=alarms, boundaries=cut)


def record_stress(seed: int, M: int = C.M_PART, kinds: Sequence[str] = tuple(T.SETTINGS), **kw) -> dict:
    """One seed of every drifting stream under every boundary condition."""
    t0, X, facts = time.perf_counter(), Rows("stress", **raw_of(kw)), []
    for kind in kinds:
        for setting in T.SETTINGS[kind]:
            st = T.make(kind, seed, setting)
            facts.append(under(X, st, T.detect(st), C.sid_of(STUDY, seed, f"{kind} {setting:g}"), M, **kw))
    return X.record(seed, None, None, M, t0, streams=facts)


def record_bounds(seed: int, split: int, M: int = C.M_PART, **kw) -> dict:
    """One redraw of R4 under late and under missed boundaries, with R4's stream number (no detector: none of the two needs one)."""
    t0, X, st = time.perf_counter(), Rows("R4bounds", **raw_of(kw)), T.make("R4", seed, split)
    own = st.source
    sid = D.stream_number(own.label, seed, "real", "")
    facts = under(X, st, [], sid, M, **kw)
    return X.record(seed, split, sid, M, t0, streams=[facts], labels=[int(s["reg"]) for s in own.segments], info={k: own.info[k] for k in FACTS})


def record(part: str, seed: int, j: Optional[int] = None, M: int = C.M_PART, **kw) -> dict:
    if part in ("syn", "stress"):
        return (record_syn if part == "syn" else record_stress)(seed, M, **kw)
    if part in ("near", "R4bounds"):
        return (record_near if part == "near" else record_bounds)(seed, j, M, **kw)
    return record_real(part, seed, j, M, **kw)
