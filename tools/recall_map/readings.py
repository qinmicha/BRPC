"""The readings of v5.49 (docs/notes/v549_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by the ratio of their RMSE of theta, paired by stream; the three families have the same weight
(tools/recall_pop/readings.py: pooled, which tells the families by the first letter of a cell)."""
from __future__ import annotations

import math
from typing import Dict, NamedTuple

import numpy as np

from tools.recall_noise.readings import WORSE, ratio, word                      # noqa: F401
from tools.recall_pop.readings import LOSS, NAN, pooled, show

from .streams import CELLS, RHO

ALIKE, APART = max(RHO), min(RHO)                         # the two extremes, where the claims are
GAIN = 0.95
AGE = {"1-3": range(1, 4), "4-7": range(4, 8), "8-14": range(8, 15)}            # how many regimes came before
at = lambda rho: tuple(c for c, v in CELLS.items() if v.rho == rho)
MEAN = "on the mean over the three families"


class Claim(NamedTuple):
    key: object                                          # the rho, or "between"
    limit: float
    text: str
    lost: str                                            # the decision if it is not shown


CLAIMS = (Claim(ALIKE, GAIN, f"where the products are most alike (rho {ALIKE:g}), births from the population law lower the error by more than 5 %, though every product alone (in D the physical one) follows the uniform law", "the paper does not claim a gain of 5 % at that rho"),
          Claim(APART, LOSS, f"where the products have nothing to do with each other (rho {APART:g}), a loss above 3 % is excluded, for the mean and not for every cell", "the paper does not claim non-inferiority, even on the mean, for unrelated products"),
          Claim("between", 1.0, f"the gain is larger at rho {ALIKE:g} than at rho {APART:g}", "the paper does not say that the gain differs between the two extremes"))


FAMILIES = tuple(dict.fromkeys(v.family for v in CELLS.values()))
TOP, BESIDE = 0.85, (0.97, 0.5)                           # the hump: is the gain at TOP larger than at both beside it?


def between(logs: Dict[str, Dict[str, float]], one: float = ALIKE, other: float = APART) -> Dict[str, Dict[str, float]]:
    """{family: {stream: log ratio at rho `one` - log ratio at rho `other`}}; the cells of a seed are paired.  logs {cell: {stream: log(arm / rival)}}"""
    both = {CELLS[a].family: (a, b) for a, b in zip(at(one), at(other)) if a in logs and b in logs and {*logs[a]} == {*logs[b]}}
    return {f: {s: v - logs[b][s] for s, v in logs[a].items()} for f, (a, b) in both.items()}


def means(logs) -> dict:
    """{rho or "between": pooled}"""
    return {**{r: pooled(logs, at(r)) for r in RHO}, "between": pooled(between(logs), FAMILIES)}


def contrasts(logs, pairs=tuple((TOP, r) for r in BESIDE)) -> dict:
    """{(rho, rho): {"mean": pooled, family: ratio}}, the gain at the first over the gain at the second, paired by stream"""
    out = {}
    for p in pairs:
        v = between(logs, *p)
        out[p] = dict(mean=pooled(v, FAMILIES), **{f: ratio(np.exp([*v[f].values()]), np.ones(len(v[f]))) if f in v else NAN for f in FAMILIES})
    return out


def shape(m: dict, c: dict) -> tuple:
    """(is the gain shown to be largest in between?, text).  m: means(); c: contrasts()"""
    two = [c[TOP, r]["mean"] for r in BESIDE]
    if any(not math.isfinite(g["high"]) for g in (*two, *(m[r] for r in RHO))):
        return None, "SHAPE: NO READING, a cell is missing."
    best, yes = min(RHO, key=lambda r: m[r]["ratio"]), all(g["high"] < 1.0 for g in two)
    return yes, (f"SHAPE, CRP + T / CRP, {MEAN}, paired by stream: " + "; ".join(f"rho {TOP:g} over rho {r:g} {show(g)}" for r, g in zip(BESIDE, two)) + ".  "
                 + ("The gain is largest in between" if yes else f"That it is largest in between is NOT SHOWN: the largest estimated gain among four similarities was at rho {best:g}") + ".  No optimum is located and no cause is shown.")


def unmet(c: Claim, table: Dict[str, dict], m: dict) -> list:
    """What keeps a claim from being shown.  table {cell: ratio of CRP + T / CRP}; m: means of the same.  A claim at one rho falls too if a cell's whole interval lies above LOSS."""
    g = m.get(c.key, NAN)
    return ([] if g["high"] < c.limit else [f"{show(g)}, needed: upper end below {c.limit:g}"]) + [f"{k} {show(table[k])}, needed: not all of it above {LOSS:g}" for k in (at(c.key) if c.key in RHO else ()) if k in table and table[k]["low"] > LOSS]


def claims(table, m) -> tuple:
    """([shown?], text); None: no reading.  Each stands for itself: none is a gate for another."""
    if any(not math.isfinite(m.get(c.key, NAN)["high"]) for c in CLAIMS):
        return [None] * len(CLAIMS), "CLAIMS: NO READING, a cell is missing."
    bad = [unmet(c, table, m) for c in CLAIMS]
    return [not b for b in bad], f"{sum(not b for b in bad)} OF {len(CLAIMS)} CLAIMS SHOWN, CRP + T / CRP, {MEAN}.  " + ".  ".join(f"({i + 1}) {'SHOWN' if not b else 'NOT SHOWN'}: {c.text}: {'; '.join(b) or show(m[c.key])}" for i, (c, b) in enumerate(zip(CLAIMS, bad))) + "."


def kill(table, m) -> str:
    shown, _ = claims(table, m)
    if None in shown:
        return "KILL RULES: NO READING, a cell is missing."
    return "KILL RULES.  " + ".  ".join(f"K{i + 1}, claim {i + 1} not shown: {'no' if ok else 'YES.  DECISION: ' + c.lost}" for i, (c, ok) in enumerate(zip(CLAIMS, shown))) + ".  Not shown is not shown to be absent."


def harm(table) -> str:
    """Every cell where the interval of CRP + T over another arm lies above 1.  table {(cell, rival): ratio}"""
    bad = [f"{c} / {b} {g['ratio']:.2f}" for (c, b), g in table.items() if word(g) == WORSE]
    return f"HARM on ALL: CRP + T IS WORSE at {len(bad)} of {len(table)} places" + (f": {'; '.join(bad)}" if bad else "") + ".  Single intervals, not adjusted for their number."
