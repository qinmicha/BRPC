"""The scores and the readings of v5.25 (docs/notes/v525_spec.md with its amendment, binding).

A forecast row carries its batch, n = the number of that batch in its true segment, and the kind of the segment.  STRATA
    N1     n = 1, the first batch after a change             REV    revisits, n >= 2          FIRST   first visits, n >= 2, the stream's first segment included
    PRED   REV and FIRST together                            ALL    N1 and PRED: the whole stream
MEASURES on the rows of a stratum, for one stream and one method
    a   RMSE over the rows (the primary one)     b   the mean over the batches of the batch RMSE (what the paper's runner writes as y_rmse)
    c   a divided by the root mean square of the responses of these rows (the runner's y_rel_rmse)
in raw NetRevenue; a on the standardised scale beside it.  ROWS LEFT OUT, for every method alike: the two copies of the repeated observation; sensitivities: none, and all 16 rows that share their
inputs with another row.  "Best" = for a stream type, a measure and a column, the paper's configuration with the lowest mean over the streams: chosen on the scored rows, in the paper's favour.
RATIOS are paired per stream: mean, range, number below 1, mean per stream seed.  The streams are redraws of the same rows: no interval and no test is made of them.

THE READINGS are computed by code as the specification has them (LIMITS), each on R4 and on R20, from measure a in raw NetRevenue.  1, 2, 3: one missed on either type ends the direction; 4, 5, 6: one missed,
no claim until the gate is repaired, on other splits."""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, List, Sequence

import numpy as np

from . import memory as M
from . import paper as P
from .streams import ARMS, COPIES, LEVELS, alike, fail

STRATA = ("PRED", "REV", "FIRST", "N1", "ALL")
MEASURES = {"a": "RMSE over the rows", "b": "mean of the batch RMSEs (the runner's y_rmse)", "c": "RMSE over the rows / root mean square of the responses (the runner's y_rel_rmse)"}
LEFT_OUT = {"main": "without the two copies of the repeated observation", "copies in": "with the two copies", "16 out": "without the 16 rows that share their inputs with another row"}
LATE = "from the second batch of the second segment on"  # where 1k and 3k exist and know no more than the others: when they forecast the first batch after segment 0, their kernel is
                                                         # already fitted, so they know that the segment has ended; the copies are out here too
OURS = tuple(M.MAIN) + tuple(M.REFERENCES)
METHODS = OURS + P.CONFIGURATIONS
BINS = {"1": (1, 1), "2": (2, 2), "3": (3, 3), "4": (4, 4), "5-8": (5, 8), "9-12": (9, 12)}
HALVES = {"5-10 min": (5, 10), "15-30 min": (15, 30)}
LIMITS = dict(best={"R4": 0.85, "R20": 0.90}, revisit=0.80, history=0.80, first={"3": 1.02, "4": 1.05}, whole=1.00, one=(0.98, 1.02), wrong_share=0.005, wrong=1.03)
READINGS = {"1": "from the second batch on, arm 4 against the best of the paper's configurations", "2": "at revisits, arm 4 against the best of the paper's configurations",
            "3": "at revisits, arm 4 against arm 1: the gain is the history's", "4": "at first visits no price", "5": "over the whole stream and at n = 1 no price",
            "6": "a wrong level is refused"}
ENDS, REPAIR = ("1", "2", "3"), ("4", "5", "6")


# ------------------------------------------------------------------------------------------------------------ one stream
def masks(q) -> Dict[str, np.ndarray]:
    """q: n [rows], revisit [rows]."""
    first, on = q.n == 1, q.n >= 2
    return {"PRED": on, "REV": on & q.revisit, "FIRST": on & ~q.revisit, "N1": first, "ALL": first | on}


def kept(q, how: str) -> np.ndarray:
    """The rows that are scored (module text)."""
    out = {"main": COPIES, LATE: COPIES, "copies in": (), "16 out": alike()}[how]
    return ~np.isin(q.row, out) & ((q.segment > 1) | ((q.segment == 1) & (q.n >= 2)) if how == LATE else True)


def measure(e: np.ndarray, y: np.ndarray, batch: np.ndarray, on: np.ndarray) -> Dict[str, float]:
    """{measure: value} of the errors e on the rows `on`, nan without rows."""
    if not on.any():
        return dict.fromkeys(MEASURES, math.nan)
    s, b = e[on] ** 2, batch[on]
    _, at = np.unique(b, return_inverse=True)
    a = float(np.sqrt(s.mean()))
    return {"a": a, "b": float(np.sqrt(np.bincount(at, s) / np.bincount(at)).mean()), "c": a / float(np.sqrt((y[on] ** 2).mean()))}


def one(q, methods: Sequence[str], how: str, scale: str = "raw") -> dict:
    """{measure: {stratum: {method: value}}} of one stream."""
    keep, strata, y = kept(q, how), masks(q), q.y if scale == "raw" else q.y_s
    got = {m: {s: measure(getattr(q, scale)[m][0] - y, y, q.batch, on & keep) for s, on in strata.items()} for m in methods}
    return {k: {s: {m: got[m][s][k] for m in methods} for s in STRATA} for k in MEASURES}


# ------------------------------------------------------------------------------------------------------------ thirty streams
def collect(parts: Sequence[dict]) -> dict:
    """[{..: {..: value}}] of the streams -> {..: {..: array over the streams}}."""
    return {k: collect([p[k] for p in parts]) for k in parts[0]} if isinstance(parts[0], dict) else np.array(parts, float)


def best(v: Dict[str, np.ndarray]) -> str:
    """The paper's configuration with the lowest mean over the streams."""
    return min(P.CONFIGURATIONS, key=lambda m: float(np.mean(v[m])))


def paired(a: np.ndarray, b: np.ndarray, seeds: Sequence[int]) -> dict:
    """The ratios a / b, stream by stream (module text)."""
    r, seeds = np.asarray(a, float) / np.asarray(b, float), np.asarray(seeds)
    return dict(mean=float(r.mean()), low=float(r.min()), high=float(r.max()), below=int((r < 1).sum()), streams=len(r), seeds={int(s): float(r[seeds == s].mean()) for s in np.unique(seeds)})


def spread(v: np.ndarray) -> dict:
    return dict(mean=float(np.mean(v)), low=float(np.min(v)), high=float(np.max(v)))


def inside(n: np.ndarray, b: str) -> np.ndarray:
    return (n >= BINS[b][0]) & (n <= BINS[b][1])


def by_n(qs) -> dict:
    """{kind: {bin: {method: mean of the RMSE (a, raw) over the streams that have such a batch, nan where none has}}}"""
    out: dict = {}
    for kind, revisit in (("revisits", True), ("first visits", False)):
        for b in BINS:
            v = {m: [measure(q.raw[m][0] - q.y, q.y, q.batch, inside(q.n, b) & (q.revisit == revisit) & kept(q, "main"))["a"] for q in qs] for m in METHODS}
            out.setdefault(kind, {})[b] = {m: float(np.nanmean(x)) if np.isfinite(x).any() else math.nan for m, x in v.items()}
    return out


def coverage(qs) -> dict:
    """{stratum or range of levels (n >= 2): {method: (coverage, mean standardised width) of the 90 % intervals, means over the streams that have such rows}}"""
    def of(q, m, on):
        lo, hi = q.std[m][1][on], q.std[m][2][on]
        return float(((q.y_s[on] >= lo) & (q.y_s[on] <= hi)).mean()), float((hi - lo).mean())
    out = {}
    for name in (*STRATA, *HALVES):
        on = [kept(q, "main") & (masks(q)[name] if name in STRATA else (q.n >= 2) & (q.level >= HALVES[name][0]) & (q.level <= HALVES[name][1])) for q in qs]
        out[name] = {m: tuple(np.mean([of(q, m, o) for q, o in zip(qs, on) if o.any()] or [(math.nan, math.nan)], 0).tolist()) for m in METHODS}
    return out


def gates(qs) -> dict:
    """The facts of the gates over all batches of the streams, the last one included: "by n" {kind: {bin: counts}}, and the totals; dropped: batches whose candidate rows lost the
    repeated observation."""
    g = [dict(x, revisit=q.kinds[x["segment"]]) for q in qs for x in q.gates]
    count = lambda rows, k: int(sum(bool(x[k]) for x in rows))
    facts = lambda rows: dict(batches=len(rows), fired=count(rows, "fired"), candidate_true=count(rows, "candidate_true"), pure=count(rows, "pure"), check=count(rows, "check"), veto=count(rows, "veto"),
                              own_check=count(rows, "own_check"), wrong_offered=count(rows, "wrong_offered"), wrong=count(rows, "wrong"))
    kinds = {"revisits": [x for x in g if x["revisit"]], "first visits": [x for x in g if not x["revisit"] and x["segment"] > 0]}
    taken = [x for x in kinds["revisits"] if x["check"]]
    out = {"by n": {k: {b: facts([x for x in rows if BINS[b][0] <= x["n"] <= BINS[b][1]]) for b in BINS} for k, rows in kinds.items()}, **{k: facts(rows) for k, rows in kinds.items()}, "all": facts(g)}
    out["borrowed rows"] = float(np.mean([x["offered"] for x in taken])) if taken else math.nan
    out["rows of the true level"] = float(np.mean([x["true_rows"] for x in taken])) if taken else math.nan
    out["dropped"] = count(g, "dropped")
    out["wrong share"] = out["all"]["wrong"] / out["all"]["wrong_offered"] if out["all"]["wrong_offered"] else math.nan
    for who in ("check", "veto", "own kernel"):
        n, mixed = [], 0
        for q in (q for q in qs if q.labels[who] is not None):                 # none where 3k has failed
            level = {}
            for label, v in zip(q.labels[who], q.levels):
                level.setdefault(label, set()).add(v)
            n.append(len(level))
            mixed += sum(len(v) > 1 for v in level.values())
        out[f"labels, {who}"] = dict(low=min(n), mean=float(np.mean(n)), high=max(n), mixed=mixed) if n else None
    out["levels"] = float(np.mean([len(set(q.levels)) for q in qs]))
    return out


def tables(qs) -> SimpleNamespace:
    """Everything the report shows of one stream type.  qs: per stream row, batch, segment, n, revisit, level, y, y_s [rows]; raw, std {method: [3, rows]}; gates, labels, kinds, levels, fit; unit; failed
    {sensitivity arm: reason}.  late (arms 1, 3, 1k, 3k on the rows LATE, all three measures), late_seeds, fits: the streams on which neither 1k nor 3k has failed, so that all its columns are of the same streams; late None if there is none."""
    seeds = [q.unit.seed for q in qs]
    v = {how: collect([one(q, METHODS, how) for q in qs]) for how in LEFT_OUT}
    whole = [q for q in qs if not q.failed]
    late = collect([one(q, ("1", "3", *M.OWN_KERNEL), LATE) for q in whole]) if whole else None
    named = {how: {k: {s: best(v[how][k][s]) for s in STRATA} for k in MEASURES} for how in LEFT_OUT}
    share = {m: spread([float((x := (q.raw[m][0] - q.y) ** 2 * kept(q, "main"))[q.n == 1].sum() / x.sum()) for q in qs]) for m in METHODS}
    return SimpleNamespace(units=[q.unit for q in qs], seeds=seeds, values=v, std=collect([one(q, METHODS, "main", "std") for q in qs])["a"], late=late, best=named, share=share, by_n=by_n(qs),
                           coverage=coverage(qs), gates=gates(qs), fits=[q.fit for q in whole], late_seeds=[q.unit.seed for q in whole], failed=[(q.unit.name, a, why) for q in qs for a, why in q.failed.items()])


def ratio(t, a: str, b: str, stratum: str, k: str = "a", how: str = "main") -> dict:
    """Arm a against arm b, or against "Best" of that measure, column and set of rows."""
    v = t.values[how][k][stratum]
    return paired(v[a], v[t.best[how][k][stratum] if b == "Best" else b], t.seeds)


# ------------------------------------------------------------------------------------------------------------ the readings
def conditions(types: Dict[str, SimpleNamespace]) -> List[dict]:
    """Every condition of the six readings with its number, its limit and whether it holds."""
    if tuple(types) != tuple(ARMS):
        fail("the readings need R4 and R20")
    rows = []

    def add(reading, part, what, value, low, high, r=None):
        if not math.isfinite(value):
            fail(f"reading {reading}, {part}: {what} is no number, so nothing is read")
        rows.append(dict(reading=reading, part=part, what=what, value=float(value), low=low, high=high, met=bool((low is None or value >= low) and value <= high), ratio=r))
    for part, t in types.items():
        for reading, a, b, stratum, low, high in (("1", "4", "Best", "PRED", None, LIMITS["best"][part]), ("2", "4", "Best", "REV", None, LIMITS["revisit"]), ("3", "4", "1", "REV", None, LIMITS["history"]),
                                                  ("4", "3", "1", "FIRST", None, LIMITS["first"]["3"]), ("4", "4", "1", "FIRST", None, LIMITS["first"]["4"]), ("5", "4", "1", "ALL", None, LIMITS["whole"]),
                                                  ("5", "4", "1", "N1", *LIMITS["one"]), ("6", "W", "1", "PRED", None, LIMITS["wrong"])):
            r = ratio(t, a, b, stratum)
            against = f"Best ({t.best['main']['a'][stratum]})" if b == "Best" else f"arm {b}"
            add(reading, part, f"{stratum}: {'W' if a == 'W' else f'arm {a}'} / {against}", r["mean"], low, high, r)
        add("6", part, "share of its batches in which W is accepted", t.gates["wrong share"], None, LIMITS["wrong_share"])
    return sorted(rows, key=lambda c: c["reading"])


def verdict(rows: List[dict]) -> dict:
    """met {reading: on both types}; ended: 1, 2 or 3 missed on either; repair: 4, 5 or 6 missed."""
    met = {k: all(c["met"] for c in rows if c["reading"] == k) for k in READINGS}
    return dict(met=met, ended=[k for k in ENDS if not met[k]], repair=[k for k in REPAIR if not met[k]], all=all(met.values()))
