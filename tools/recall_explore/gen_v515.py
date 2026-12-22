"""v5.15 records: between-visit dispersion of borrowed history (specification docs/notes/v515_spec.md, binding; the prior and its
filter: disperse.py).  Exploratory; the streams, rows and random numbers are those of the earlier studies, nothing is drawn here.

Parts (one JSON per run):
  syn    v5.14's generator (gen_v514: arm "none", 3 midpoints x 4 gaps x 3 batch sizes x 2 orders, streams A(12) B(12) A'(6), the
         control without B) on fresh seeds 2500-2559, n = 1..3.  Stream number and generators are v5.14's functions of the seed, so
         flat, original and reference on a v5.14 seed are the saved v5.14 numbers.
  near   v5.13's near-repeats (gen_v513: mode-0 responses 0.5-2 min below the nominal 10 and 15 min, n = 1, against the nominal level's
         history), its 30 redraws (seeds 2300-2302 x 10) and seven configurations (b 4, 10: K1 K1of12 K7of12; b 20: K1), eps 0.45.
  R4 P4  v5.8's 30 redraws each (plant1-replay and plant1 at 4 rows, real responses, seeds 1080-1082, split ids 400-429), n = 1..6.
Rules at every query: flat; original (0.45, 0.25) with its evidence (the summary composes the v5.8 veto); reference (0.45, 0.02); the
dispersed arms fixed and mixture, run wherever the original rule fires (flat's numbers elsewhere), with their own evidence (the veto
recomputed under dispersion is counted by the summary).  All share the closed segments' smoothed laws and the query's generators.
Per query and arm (original, fixed, mixture) also the posterior weights of the components: on U, and per tau on the entrances of the
query's own level ("right") and of other levels ("other": the neighbouring level in syn); wtrue = the selection's weight on the right
level.  In near the history is the nominal level, not theta*'s: all its weight is under "right".
Self-check at every query where the rule fires: the dispersed filter with tau = 0 alone gives the original rule's estimate and predictive
values bit for bit (it also supplies the original rule's component weights); otherwise the run stops."""
from __future__ import annotations

import time
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from calib.recall import summarize_v58 as S8

from . import core as C
from . import disperse as P
from . import gen_v513 as G3
from . import gen_v514 as G4

STUDY = "v515"
VERSION = "v5.15 between-visit dispersion of borrowed history"
SPEC = "docs/notes/v515_spec.md"
DIR = "figs/recall/s15/v5.15"
SEEDS = tuple(range(2500, 2560))
NS = 3                                           # syn: n = 1..3
REAL = {"R4": ("plant1-replay", 4), "P4": ("plant1", 4)}      # stream, rows per batch
PARTS = ("syn", "near", *REAL)
RULES = {"original": (C.EPS, C.W25), "reference": (C.EPS, C.W02)}
CONDITIONS = tuple((m, g, b, o) for m in G4.MIDS for g in G4.GAPS for b in G4.SIZES for o in G4.ORDERS)
SPLIT_DEV = 950                                  # split ids of development runs: 950, 951, ...
STUDY_REAL = {"near": tuple((s, j) for s in G3.SEEDS for j in range(G3.REDRAWS)),
              **{a: tuple((s, k) for s in S8.SEEDS for k in S8.split_ids(s)) for a in REAL}}


# ------------------------------------------------------------------------------------------------------------ runs
def name_of(part: str, seed: int, j: Optional[int]) -> str:
    return f"syn_s{seed}" if part == "syn" else f"near_s{seed}_r{j:02d}" if part == "near" else f"{part}_s{seed}_k{j:03d}"


def runs(seeds: Optional[Sequence[int]] = None, real: int = 1) -> Dict[tuple, str]:
    """{(part, seed, redraw or split id or None): file name without .json}, the long ones first: the study's (seeds None), or a
    development set: each seed once in syn and with `real` redraws in every real part."""
    if seeds is None:
        keys = [("syn", s, None) for s in SEEDS] + [(p, s, j) for p in PARTS[1:] for s, j in STUDY_REAL[p]]
    else:
        keys = [("syn", int(s), None) for s in seeds] + [(p, int(s), j if p == "near" else SPLIT_DEV + j) for p in PARTS[1:]
                                                         for s in seeds for j in range(int(real))]
    return {k: name_of(*k) for k in keys}


def design() -> dict:
    return dict(tau={a: list(t) for a, t in P.ARMS.items()}, masses="equal", W=C.W25, eps=C.EPS, tag=P.T_DISP, particles=C.M_PART,
                rules={k: list(v) for k, v in RULES.items()}, n=dict(syn=NS, near=1, R4=S8.HORIZON, P4=S8.HORIZON),
                syn=dict(mids=list(G4.MIDS), gaps=list(G4.GAPS), sizes=list(G4.SIZES), orders=list(G4.ORDERS), noise=G4.NOISE,
                         segments={k: list(v) for k, v in G4.SEG.items()}, tag=G4.TAG),
                near=dict(configs={str(b): list(c) for b, c in G3.CONFIGS.items()}, levels=list(G3.NEAR), tag=G3.TAG),
                real={a: list(v) for a, v in REAL.items()}, seeds=[SEEDS[0], SEEDS[-1]],
                redraws={p: [list(k) for k in v] for p, v in STUDY_REAL.items()})


# ------------------------------------------------------------------------------------------------------------ one query
RULE_COLS = ("est", "err", "lam")


class Rows:
    """The columns of a record: labels, the query's retrieval, per rule est, err (min), lam; calib = the posteriors (dim_borrow.CALIB_KEYS)
    of flat, original and the dispersed arms; mass = the component weights of the last two.  arms {name: taus} (tests: others, or none)."""

    def __init__(self, labels: Sequence[str], arms: Dict[str, tuple]):
        self.arms = dict(arms)
        self.q = {c: [] for c in (*labels, "n", "theta", "n_cand", "d2_same_min", "d2_diff_min", "win", "same", "k", "wtrue", "fired")}
        self.r = {r: {c: [] for c in RULE_COLS} for r in ("flat", *RULES, *self.arms)}
        self.law = {r: {c: [] for c in B.CALIB_KEYS} for r in ("flat", "original", *self.arms)}
        self.mass = {r: dict(U=[], right=[], other=[]) for r in ("original", *self.arms)}

    def ask(self, bank, tau: int, n: int, ents, labels: dict, loc: dict = None, cache: dict = None) -> None:
        """The query after batch tau + n - 1 with the candidates ents, for every rule; loc, cache as core.Bank.query (cache also holds
        the dispersed runs: equal selections are run once)."""
        ents, t = np.asarray(ents, int), int(tau) + int(n) - 1
        cache = {} if cache is None else cache
        q = bank.query(tau, n, ents, RULES, loc, cache)
        loc, o, r, g = q["loc"], q["rules"]["original"], q["rules"]["reference"], P.select(bank, q["D2"], n)
        if bool(g) != o["fired"] or (g and g["k"] != o["k"]):
            raise AssertionError("v5.15: not the original rule's selection")
        same, low = bank.reg[ents] == bank.reg[t], lambda v: float(v.min()) if v.size else float("nan")
        out, lam, mass = dict(flat=loc, original=o["run"], reference=r["run"]), dict(flat=0.0, original=o["lam"], reference=r["lam"]), {}
        for a, ts in (("original", (0.0,)), *self.arms.items()):
            if not g:                            # no window within eps: flat's numbers, all the weight on U
                out[a], lam[a], mass[a] = loc, 0.0, (1.0, [0.0] * len(ts), [0.0] * len(ts))
                continue
            a_j, w, on = ents[g["pos"]], g["w"], same[g["pos"]]
            key = ("dispersed", ts, tuple(a_j.tolist()), tuple(w.tolist()))
            if key not in cache:
                cache[key] = P.run(bank, a_j, w, tau, t, ts)
            z = cache[key]
            mass[a] = (z["mass_U"], z["mass"][on].sum(0).tolist(), z["mass"][~on].sum(0).tolist())
            if a != "original":
                out[a], lam[a] = z, P.lam(z, loc)
            elif not (z["est"] == o["run"]["est"]).all() or z["steps"] != o["run"]["steps"]:
                raise AssertionError("v5.15: tau = 0 alone is not the original rule")
        p = bank.prob
        for c, v in dict(labels, n=int(n), theta=round(float(p.err_zero + p.err_scale * bank.th[t]), 6), n_cand=len(ents),
                         d2_same_min=low(q["D2"][same]), d2_diff_min=low(q["D2"][~same]), win=o["win"], same=o["same"], k=o["k"],
                         wtrue=o["wtrue"], fired=o["fired"]).items():
            self.q[c].append(v)
        for x, d in self.r.items():
            for c, v in zip(RULE_COLS, (float(out[x]["est"][0]), bank.err(out[x]["est"], t), lam[x])):
                d[c].append(v)
        for x, d in self.law.items():
            for c, v in bank.law(out[x], t).items():
                d[c].append(v)
        for x, d in self.mass.items():
            for c, v in zip(("U", "right", "other"), mass[x]):
                d[c].append(v)

    def record(self, part: str, seed: int, j, sid: int, M: int, t0: float, **more) -> dict:
        return dict(version=VERSION, study=STUDY, part=part, seed=int(seed), draw=None if j is None else int(j), sid=int(sid), M=int(M),
                    synthetic_response=part == "syn", taus={a: list(ts) for a, ts in self.arms.items()}, queries=self.q, rules=self.r,
                    calib=self.law, mass=self.mass, seconds=time.perf_counter() - t0, **more)


# ------------------------------------------------------------------------------------------------------------ the parts
SYN_LABELS = ("mid", "gap", "b", "order", "stream", "visit")
NEAR_LABELS = ("b", "config", "level")
REAL_LABELS = ("seg", "visit")


def record_syn(seed: int, M: int = C.M_PART, conditions: Sequence[tuple] = CONDITIONS, arms: Dict[str, tuple] = P.ARMS) -> dict:
    """One seed of v5.14's generator (gen_v514.record without its discrepancy arm, n <= 3); conditions: (midpoint, gap, b, order)."""
    t0, sid, X = time.perf_counter(), C.sid_of(G4.STUDY, seed), Rows(SYN_LABELS, arms)
    xs, e = G4.draw(seed)
    for mid, gap, b, order in conditions:
        a, bb = G4.levels(mid, gap, order)
        bank = C.Bank(G4.stream(xs, e, a, bb, b, 0.0), list(G4.SEG.values()), seed, sid, M)
        A = bank.close(0, G4.SEG["A"][1] - 1)
        lab = lambda s, v: dict(mid=mid, gap=gap, b=b, order=order, stream=s, visit=v)
        for n in range(1, NS + 1):
            X.ask(bank, G4.SEG["B"][0], n, A, lab("main", "first"))
        both = A + bank.close(G4.SEG["B"][0], sum(G4.SEG["B"]) - 1)
        if (len(A), len(both)) != (7, 14):
            raise AssertionError("v5.15: not seven entrances per closed segment")
        for n in range(1, NS + 1):
            tau, cache = G4.SEG["A2"][0], {}
            loc = bank.flat(tau, n)
            for s, ents in (("main", both), ("control", A)):
                X.ask(bank, tau, n, ents, lab(s, "rev"), loc, cache)
    return X.record("syn", seed, None, sid, M, t0)


def record_near(seed: int, redraw: int, M: int = C.M_PART, arms: Dict[str, tuple] = P.ARMS, sizes: Sequence[int] = G3.SIZES) -> dict:
    """The near-repeats of one redraw of v5.13 (gen_v513.record's comparisons of kind "near"): the same histories at positions 0.., the
    same near-repeat batches at theirs."""
    t0, sid, X = time.perf_counter(), C.sid_of(G3.STUDY, seed, f"r{int(redraw)}"), Rows(NEAR_LABELS, arms)
    rw = G3.rows(seed, redraw)
    for b in sizes:
        hist, _, near = G3.batches(rw, b)
        for t, x in near.items():
            l, loc = x["reg"], None
            for H, confs in ((6, ("K1",)), (12, ("K1of12", "K7of12"))):
                confs = [c for c in confs if c in G3.CONFIGS[b]]
                if not confs:
                    continue
                bank = C.Bank(hist[l][:H] + [None] * (t - H) + [x], [(0, H), (t, 1)], seed, sid, M)
                ents, cache = bank.close(0, H - 1), {}
                loc = bank.flat(t, 1) if loc is None else loc         # one flat run per query: it reads no history
                for c in confs:
                    X.ask(bank, t, 1, ents[:G3.K_OF[c]], dict(b=b, config=c, level=C.LEVELS[l]), loc, cache)
    return X.record("near", seed, redraw, sid, M, t0,
                    rows={str(C.LEVELS[l]): dict(hist=r["hist"].tolist(), near=r["near"].tolist()) for l, r in rw.items() if r["near"] is not None})


def record_real(part: str, seed: int, split: int, M: int = C.M_PART, arms: Dict[str, tuple] = P.ARMS) -> dict:
    """One redraw of v5.8's R4 or P4: the stream of dim_real.make_real_stream (--row_split both), every segment after the first, n = 1..6."""
    t0, (name, b) = time.perf_counter(), REAL[part]
    st = R.make_real_stream(name, seed, batch=b, row_split="both", split_id=split, response="real")
    sid, X = D.stream_number(st.label, seed, "real", ""), Rows(REAL_LABELS, arms)
    bank, ents = C.Bank(st.batches, [(s["tau"], s["len"]) for s in st.segments], seed, sid, M), []
    for g, s in enumerate(st.segments):
        for n in range(1, min(S8.HORIZON, s["len"]) + 1) if ents else ():
            X.ask(bank, s["tau"], n, ents, dict(seg=g, visit="rev" if s["revisit"] else "first"))
        if s is not st.segments[-1]:
            ents = ents + bank.close(s["tau"], s["tau"] + s["len"] - 1)
    return X.record(part, seed, split, sid, M, t0, labels=[int(s["reg"]) for s in st.segments], info={
        k: st.info[k] for k in ("name", "batch", "row_split", "split_id", "response", "prior_min", "sigma", "sigma_floor")})


def record(part: str, seed: int, j: Optional[int] = None, M: int = C.M_PART, arms: Dict[str, tuple] = P.ARMS) -> dict:
    if part == "syn":
        return record_syn(seed, M, arms=arms)
    return record_near(seed, j, M, arms) if part == "near" else record_real(part, seed, j, M, arms)
