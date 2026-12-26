"""The readings of v5.30 (docs/notes/v530_spec.md, binding): functions of numbers, no files.  Not in the key of the runs.  Scores, tables and the choice of the rival are v5.28's
(recall_static.choice), and so is the interval: paired by stream, Student's t, 95 %.

R comes first: every reading rests on particles, so each arm it uses, and the paired difference it is about, has to be the grid's within GRID.  Where one is not, the reading's word is
WITHHELD: the numbers stay.  The rival has no grid: for P the arm `learn` alone is checked."""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence

import numpy as np

from tools.recall_static.choice import EARLY, KEYS, best, choose, column, mean_of, part, score      # noqa: F401
from tools.recall_static.readings import gain, interval                                             # noqa: F401

KEEP, FOLLOW, FEW = 0.02, 0.05, 0.05                      # minutes: margins of K (R4), F (SWING), N (P20)
CLEAR, ENSEMBLES, GRID = 0.05, 4, 0.02                    # G's floor for a clear gain; of the five ensembles; particles against grid
WITHHELD = "WITHHELD: particles and grid differ"
GOOD = ("BETTER", "CLEARLY BETTER")


def tolerance(g: dict, limit: float) -> str:
    """The word for a loss against a margin."""
    if not math.isfinite(g["low"]):
        return "no reading"
    return "NO LOSS WITHIN THE TOLERANCE" if g["high"] < limit else "LOSS ABOVE THE TOLERANCE" if g["low"] > limit else "INCONCLUSIVE"


def verdict(g: dict, side: Optional[int] = None) -> str:
    """G's words.  side: how many of the five ensembles have a positive mean gain, None under A."""
    if not math.isfinite(g["low"]):
        return "no reading"
    if g["low"] > 0:
        return "CLEARLY BETTER" if g["mean"] >= CLEAR and (side is None or side >= ENSEMBLES) else "BETTER"
    return "WORSE" if g["high"] < 0 else "UNDECIDED"


def agreement(table: dict, *arms: str) -> dict:
    """R: particles minus grid, mean over the streams, for these arms and, of two, for their difference."""
    d = {a: float(np.mean(column(table, a) - column(table, f"{a} grid"))) for a in arms}
    if len(arms) == 2:
        d[f"{arms[0]} minus {arms[1]}"] = d[arms[0]] - d[arms[1]]
    return dict(difference=d, agree=all(abs(v) <= GRID for v in d.values()))


def word(said: str, r: dict) -> str:
    return said if r["agree"] or said == "no reading" else WITHHELD


def loss(tables: Dict[str, dict], against: str, limit: float) -> dict:
    """K, F and N: the loss of `learn` against another arm of ours.  tables {emulator: table}: one for A, five for E."""
    t = mean_of(list(tables.values()))
    g, r = gain(t, "learn", against), agreement(t, "learn", against)
    return dict(against=against, limit=limit, gain=g, r=r, each={e: gain(v, "learn", against)["mean"] for e, v in tables.items()}, word=word(tolerance(g, limit), r))


def better(tables: Dict[str, dict], other: str, streams: Optional[Sequence[str]] = None) -> dict:
    """G, H and P: another arm, or the rival, minus `learn`, on these streams or all."""
    some = {e: t if streams is None else part(t, streams) for e, t in tables.items()}
    t = mean_of(list(some.values()))
    g, each = gain(t, other, "learn"), {e: gain(v, other, "learn")["mean"] for e, v in some.items()}
    r = agreement(t, *((other, "learn") if t and f"{other} grid" in next(iter(t.values())) else ("learn",)))
    side = sum(v > 0 for v in each.values())
    mean = lambda a: float(column(t, a).mean()) if t else math.nan
    return dict(other=other, theirs=mean(other), ours=mean("learn"), gain=g, r=r, each=each, side=side, word=word(verdict(g, None if len(tables) == 1 else side), r))


def answer(words: Dict[str, str]) -> dict:
    """words {"K", "F", "G"} under E.  YES if all three hold; NO if one of those with a word does not; otherwise no answer."""
    silent = [k for k, w in words.items() if w in (WITHHELD, "no reading", "INCOMPLETE")]
    bad = [k for k, w in words.items() if k not in silent and w not in (GOOD if k == "G" else ("NO LOSS WITHIN THE TOLERANCE",))]
    return dict(answer="NO" if bad else "NO ANSWER" if silent else "YES", failed=bad, silent=silent)
