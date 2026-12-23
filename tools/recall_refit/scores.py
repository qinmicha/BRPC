"""From the filters' records to the readings of v5.20 (specification docs/notes/v520_spec.md, binding): functions of arrays, no files.

LAWS of an emulator: flat; veto = the borrowing filter where the rule fires and the emulator's own evidence lets it, Z(H) / Z(U) > 1/3, decided at
n = 1 .. 6 and then kept (tools/recall_const/arms.borrows), else flat.  B is put together level by level as in v5.7: the batches at 5 and 10 min from
the version fitted to all upper levels, those at 15, 20, 25, 30 min from the version that has not seen the level (streams.PLAN); each version is a
whole run with its own veto.

SCORES of one run (minutes; e = posterior mean - truth, over the batches named; early = n <= 3, late = n > 3; [lo, hi] = the central 95 % interval):
    rmse, rmse L, bias L    root mean square of e over all batches, over those at level L;  mean of e at level L
    coverage, .. early, .. late, .. L       share of the batches at 5-25 min with lo <= truth <= hi (to 1e-9); of the early, the late ones; at level L
    width, score            mean of hi - lo and of the interval score (hi - lo) + (2 / 0.05) [(lo - truth)+ + (truth - hi)+], both at 5-25 min;
                            score all: over all batches
    pit, pit low, pit high  mean of the PIT at 5-25 min (0.5 if calibrated), its shares below 0.1 and above 0.9 (0.1 each)
    first, rev              mean |e| of the early batches of segments whose level is new, the stream's first segment left out / was seen before

AGGREGATION, in this order: every run scored; the splits of a stream seed averaged, then the stream seeds; for C then the training seeds, all with
equal weight; differences, gains and ratios last (value).  A table is {(emulator, part, law, score): [stream seeds, splits]}.

READINGS (conditions): C against A, every one with its value, limit and yes or no; tolerance 1e-9, a value that is no number fails.  They are the same
function for all networks of C, for one of them, and for all but one.  "At least 16 of the 20": the smallest whole number that is at least 80 % of the
networks asked, so 16 of 19 when one is left out and the network itself when it stands alone."""
from __future__ import annotations

import math
from typing import Dict, Sequence, Union

import numpy as np

from tools.recall_const import arms as A16
from tools.recall_explore import common as M

from . import streams as S
from .filters import STATS

LAWS = ("flat", "veto")
EARLY = 3
INSIDE = (5, 25)                                         # minutes: coverage, width, interval score and PIT
PENALTY = 2.0 / 0.05
TOL = 1e-9
LEVELS_IN = tuple(L for L in S.LEVELS if INSIDE[0] <= L <= INSIDE[1])
LIMITS = dict(rmse=0.95, low=0.05, mode0=1.05, networks=16 / 20, coverage=0.90, lost=0.02, lost_level=0.05, score=0.0, first=1.02, gain=2 / 3)
LOW = (5, 10)                                            # the levels of reading 1's second limit
REPLAY = ("R4", "R20")                                   # reading 4: the streams with revisits
READINGS = {"1": "theta error", "2": "honest intervals", "3": "first visits not harmed by the memory", "4": "the memory's gain at revisits kept"}
Arm = Union[str, Sequence[int]]                          # an emulator's name, or C as the training seeds that are averaged


# ------------------------------------------------------------------------------------------------------------ one run
def laws(names: Sequence[str], a: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    """{emulator: [LAWS, batches, STATS]} of a record's arrays (module text); the versions of B become one."""
    out, seg = {}, a["seg"].tolist()
    for name, (flat, borrow), ev in zip(names, a["stat"], a["ev"]):
        use = A16.borrows(a["n"], a["fired"], ev, seg)
        out[name] = np.array([flat, np.where(use[:, None], borrow, flat)])
    versions = {v: out.pop(f"B {v}") for v in S.VERSIONS if f"B {v}" in out}
    if versions:
        out["B"] = np.full(out["A"].shape, np.nan)
        for L, v in S.PLAN.items():
            on = a["level"] == L
            out["B"][:, on] = versions[v][:, on]
    return out


def score(a: Dict[str, np.ndarray], z: np.ndarray, keep) -> Dict[str, float]:
    """The scores of one law z [batches, STATS] of one run over the batches keep (module text); nan where no batch is asked."""
    est, lo, hi, pit = (z[:, STATS.index(k)] for k in ("mean", "lo", "hi", "pit"))
    th, n, level, visit = a["theta"], a["n"], a["level"], a["visit"]
    e, hit = est - th, (lo - TOL <= th) & (th <= hi + TOL)
    miss = np.maximum(lo - th, 0.0) + np.maximum(th - hi, 0.0)
    inside, early = keep & (th >= INSIDE[0] - TOL) & (th <= INSIDE[1] + TOL), n <= EARLY
    mean = lambda v, on: float(np.mean(v[on])) if on.any() else math.nan
    interval = hi - lo + PENALTY * miss
    out = dict(rmse=math.sqrt(mean(e ** 2, keep)), coverage=mean(hit, inside), width=mean(hi - lo, inside), score=mean(interval, inside), pit=mean(pit, inside),
               first=mean(np.abs(e), keep & early & (visit == S.FIRST)), rev=mean(np.abs(e), keep & early & (visit == S.REVISIT)))
    out.update({"coverage early": mean(hit, inside & early), "coverage late": mean(hit, inside & ~early), "score all": mean(interval, keep),
                "pit low": mean(pit < 0.1, inside), "pit high": mean(pit > 0.9, inside)})
    for L in S.LEVELS:
        on = keep & (level == L)
        out.update({f"rmse {L}": math.sqrt(mean(e ** 2, on)), f"bias {L}": mean(e, on), f"coverage {L}": mean(hit, on)})
    return out


def table(runs: Dict[tuple, tuple], without: Sequence[int] = ()) -> Dict[tuple, np.ndarray]:
    """{(emulator, part, law, score): [stream seeds, splits]} from {(part, seed, split): (names, arrays)}; without: levels that do not count."""
    out = {}
    for part in sorted({k[0] for k in runs}):
        keys = sorted((k for k in runs if k[0] == part), key=lambda k: (k[1], -1 if k[2] is None else k[2]))
        seeds = sorted({k[1] for k in keys})
        rows = [[k for k in keys if k[1] == s] for s in seeds]
        if len({len(r) for r in rows}) != 1:
            raise SystemExit(f"recall_refit: {part}: the stream seeds do not have equally many splits")
        for i, r in enumerate(rows):
            for j, k in enumerate(r):
                names, a = runs[k]
                keep = ~np.isin(a["level"], without)
                for name, z in laws(names, a).items():
                    for law, v in zip(LAWS, z):
                        for what, x in score(a, v, keep).items():
                            out.setdefault((name, part, law, what), np.full((len(rows), len(r)), np.nan))[i, j] = x
    return out


# ------------------------------------------------------------------------------------------------------------ aggregation
def average(x) -> float:
    """[stream seeds, splits]: the splits of each seed first, then the seeds."""
    return float(np.mean([np.mean(v) for v in x]))


def value(T: dict, arm: Arm, part: str, law: str, what: str) -> float:
    if isinstance(arm, str):
        return average(T[arm, part, law, what]) if (arm, part, law, what) in T else math.nan
    return float(np.mean([average(T[f"C {s}", part, law, what]) for s in arm]))


def over_eight(T: dict, arm: Arm) -> float:
    """RMSE averaged over the eight stream-rule combinations."""
    return float(np.mean([value(T, arm, p, law, "rmse") for p in S.STREAMS for law in LAWS]))


def gain(T: dict, arm: Arm, part: str) -> float:
    """Early revisit gain: flat minus veto MAE."""
    return value(T, arm, part, "flat", "rev") - value(T, arm, part, "veto", "rev")


ASKED = {"1": 26, "2": 64, "3": 4, "4": 2}               # conditions per reading


def needed(networks: int) -> int:
    return math.ceil(LIMITS["networks"] * networks - TOL)


def better(T: dict, seeds: Sequence[int]) -> Dict[int, dict]:
    """Per network: is its RMSE lower than A's averaged over the eight combinations, and in how many of the eight separately."""
    a = {(p, law): value(T, "A", p, law, "rmse") for p in S.STREAMS for law in LAWS}
    return {s: dict(average=over_eight(T, [s]) < over_eight(T, "A"), separately=sum(value(T, [s], *k, "rmse") < v for k, v in a.items())) for s in seeds}


# ------------------------------------------------------------------------------------------------------------ readings
def conditions(T: dict, seeds: Sequence[int]) -> list:
    """Every condition of the four readings for C = the networks of these training seeds, in order (module text)."""
    out, L, seeds = [], LIMITS, list(seeds)
    add = lambda r, setting, what, v, op, limit: out.append(M.cond(r, setting, what, v, op, limit))
    pair = lambda part, law, what: (value(T, seeds, part, law, what), value(T, "A", part, law, what))
    for part in S.STREAMS:
        for law in LAWS:
            c, a = pair(part, law, "rmse")
            add("1", f"{part} {law}", "RMSE, C / A", c / a, "<=", L["rmse"])
            for v in LOW:
                c, a = pair(part, law, f"rmse {v}")
                add("1", f"{part} {law}", f"RMSE at {v} min, C - A", c - a, "<=", L["low"])
    c, a = pair(S.MODE0, "flat", "rmse")
    add("1", "mode 0", "RMSE, C / A", c / a, "<=", L["mode0"])
    add("1", "all eight", f"networks (of {len(seeds)}) with a lower RMSE than A, averaged over the eight", sum(v["average"] for v in better(T, seeds).values()),
        ">=", needed(len(seeds)))
    for part in S.STREAMS:
        for law in LAWS:
            c, a = pair(part, law, "coverage")
            add("2", f"{part} {law}", "coverage at 5-25 min, C", c, ">=", L["coverage"])
            add("2", f"{part} {law}", "coverage at 5-25 min, A - C", a - c, "<=", L["lost"])
            for v in LEVELS_IN:
                c, a = pair(part, law, f"coverage {v}")
                add("2", f"{part} {law}", f"coverage at {v} min, A - C", a - c, "<=", L["lost_level"])
            c, a = pair(part, law, "score")
            add("2", f"{part} {law}", "interval score at 5-25 min, C - A", c - a, "<=", L["score"])
    for part in S.STREAMS:
        add("3", part, "early first-visit MAE of C, veto / flat", value(T, seeds, part, "veto", "first") / value(T, seeds, part, "flat", "first"), "<=", L["first"])
    for part in REPLAY:
        add("4", part, "early revisit gain of C, flat - veto MAE", gain(T, seeds, part), ">=", M.gain_limit(gain(T, "A", part), L["gain"]))
    return out


def verdict(rows: Sequence[dict]) -> dict:
    """PASS = every condition of every reading holds."""
    met = {r: all(c["met"] for c in rows if c["reading"] == r) for r in READINGS}
    return dict(passed=all(met.values()), met=met, failed=[r for r in met if not met[r]], missed=sum(not c["met"] for c in rows), asked=len(rows))


def readings(T: dict, seeds: Sequence[int]) -> dict:
    rows = conditions(T, seeds)
    return dict(verdict(rows), conditions=rows)


def spread(T: dict, seeds: Sequence[int]) -> dict:
    """The readings of every training seed alone; per condition their mean, sd (n - 1), smallest and largest value, and how many meet it; the
    verdict with every training seed left out."""
    alone = {s: readings(T, [s]) for s in seeds}
    v = np.array([[c["value"] for c in r["conditions"]] for r in alone.values()])
    sd = v.std(0, ddof=1) if len(v) > 1 else np.full(v.shape[1], np.nan)
    each = [dict(mean=float(v[:, i].mean()), sd=float(sd[i]), low=float(v[:, i].min()), high=float(v[:, i].max()),
                 met=sum(r["conditions"][i]["met"] for r in alone.values())) for i in range(v.shape[1])]
    out = {s: readings(T, [x for x in seeds if x != s]) for s in seeds} if len(seeds) > 1 else {}
    return dict(alone=alone, each=each, left_out=out)
