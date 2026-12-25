"""The readings of v5.28 (docs/notes/v528_spec.md, binding): functions of numbers, no files.  Not in the key of the runs.  Scores, tables and the choice of the rival: choice.py.

A GAIN is paired by stream; its interval is Student's t over the streams, 95 %.
P, the frozen rival against `memory`: on ALL redraws, those of the choice included, which favours the rival: a descriptive reading; and on the LAST ones, which had no part in the choice.
Where a cell's particles and grid differ (R fails) its P, M and N are not used: the numbers stay, no verdict does (withheld)."""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence

import numpy as np
from scipy.stats import t as student

from .choice import EARLY, KEYS, best, choose, column, mean_of, part, score               # noqa: F401

CLEAR, HARM, FIRST, GRID = 0.05, 0.05, 0.15, 0.02         # minutes
ENSEMBLES = 4                                             # of the five that must be on the side of the mean
UNUSED = "NOT USED: particles and grid differ"


def interval(d) -> dict:
    """mean, lower and upper end of the 95 % interval, SD, median, number of streams and how many are positive."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]
    n, m = len(d), float(d.mean()) if len(d) else math.nan
    sd = float(d.std(ddof=1)) if n > 1 else math.nan
    half = float(student.ppf(0.975, n - 1)) * sd / math.sqrt(n) if n > 1 else math.nan
    return dict(mean=m, low=m - half, high=m + half, sd=sd, median=float(np.median(d)) if n else math.nan, n=n, positive=int((d > 0).sum()))


def gain(table: dict, theirs: str, ours: str, key: str = "rmse") -> dict:
    """RMSE of theirs minus RMSE of ours, per stream."""
    return interval(column(table, theirs, key) - column(table, ours, key))


def verdict(g: dict, side: Optional[int] = None) -> str:
    """The word for the gain on all redraws.  side: how many of the five ensembles have a positive mean gain, None under A."""
    if not math.isfinite(g["low"]):
        return "no reading"
    if g["high"] < 0:
        return "WORSE"
    if not g["low"] > 0:
        return "UNDECIDED"
    return "CLEARLY BETTER" if g["mean"] >= CLEAR and (side is None or side >= ENSEMBLES) else "BETTER, NOT CLEARLY"


def alone(g: dict) -> str:
    """The word for the last redraws, which had no part in the choice."""
    return "no reading" if not math.isfinite(g["low"]) else "BETTER" if g["low"] > 0 else "WORSE" if g["high"] < 0 else "NOT DECIDED"


def together(every: str, last: str, n: int, k: int) -> str:
    """Reading P in words: a lead, of either side, stands without a qualification only if the last redraws show it too."""
    if last == ("BETTER" if "BETTER" in every else every) or every not in ("CLEARLY BETTER", "BETTER, NOT CLEARLY", "WORSE"):
        return every
    return f"{every} ON ALL {n} (descriptive); " + (f"THE LAST {k} ALONE: {last}" if k else "NO REDRAWS AFTER THE CHOICE")


def reading_p(tables: Dict[str, dict], first: Sequence[str], winner: str, ours: str = "memory") -> dict:
    """tables {emulator: table} of R4: one for A, five for E.  first: the streams of the choice, where every configuration ran; winner: the one chosen there and frozen."""
    t = mean_of(list(tables.values()))
    begin, end = part(t, first), part(t, [s for s in t if s not in first])
    g, last = gain(t, winner, ours), gain(end, winner, ours)
    each = {e: gain(v, winner, ours) for e, v in tables.items()}
    side, lows = sum(v["mean"] > 0 for v in each.values()), {}
    rivals = [a for a in next(iter(begin.values())) if a.split()[0] in ("B-E", "C-E", "RRA")]
    for m in dict.fromkeys(a.split()[0] for a in rivals):                               # every method's lowest on the first streams
        a = best(begin, [r for r in rivals if r.split()[0] == m])
        lows[m] = dict(best=a, theirs=float(column(begin, a).mean()), gain=gain(begin, a, ours))
    mean = lambda v, a: float(column(v, a).mean()) if v else math.nan
    every, word = verdict(g, None if len(tables) == 1 else side), alone(last)
    return dict(winner=winner, theirs=mean(t, winner), ours=mean(t, ours), gain=g, last=last, theirs_last=mean(end, winner), ours_last=mean(end, ours), each=each, side=side, methods=lows,
                first=len(begin), ours_first=mean(begin, ours), all_word=every, last_word=word, verdict=together(every, word, len(t), len(end)))


def reading_m(table: dict) -> dict:
    """Memory against no memory on R4: gain on all batches and at the first two of a revisit; harm (the negative gain) at the first two of a first visit."""
    out = {k: gain(table, "static", "memory", k) for k in KEYS}
    h = gain(table, "memory", "static", "first")
    word = lambda g: "no reading" if not math.isfinite(g["low"]) else "HELPS" if g["low"] > 0 else "HARMS" if g["high"] < 0 else "UNDECIDED"
    return dict(gains=out, harm=h, all=word(out["rmse"]), revisits=word(out["revisit"]), first=loss_word(h, FIRST))


def loss_word(g: dict, limit: float, top: Optional[float] = None, better: bool = True) -> str:
    """The word for a loss of memory against a limit.  top: what has to stay below it, the upper end of the interval unless given.  better: whether a gain has a word of its own (M, not N)."""
    top = g["high"] if top is None else top
    if not math.isfinite(top):
        return "no reading"
    if better and math.isfinite(g["high"]) and g["high"] < 0:
        return "MEMORY IS BETTER"
    if top < limit:
        return f"LOSS, WITHIN THE TOLERANCE OF {limit:.2f} MIN" if g["low"] > 0 else f"NO HARM WITHIN THE TOLERANCE OF {limit:.2f} MIN"
    return "HARM" if g["mean"] >= limit else "HARM NOT EXCLUDED"


def reading_n(table: dict) -> dict:
    """Memory against `free`.  Several streams: the upper end of the interval of the loss below HARM.  The one stream PAPER with its particle seeds: the mean loss alone."""
    g = gain(table, "memory", "free")
    top = g["mean"] if len({s.split("_")[0] for s in table}) == 1 and all(s.startswith("PAPER") for s in table) else g["high"]
    return dict(loss=g, bound=top, verdict=loss_word(g, HARM, top, better=False))


def reading_r(table: dict, arms: Sequence[str] = ("memory", "static")) -> dict:
    """Particles against the grid: difference of the mean RMSE per arm."""
    d = {a: float(np.mean(column(table, a) - column(table, f"{a} grid"))) for a in arms}
    return dict(difference=d, agree=all(abs(v) <= GRID for v in d.values()))


def withheld(v: dict) -> dict:
    """The readings of a cell whose R fails: every word is replaced."""
    out = dict(v)
    for k, words in (("p", ("verdict", "all_word", "last_word")), ("m", ("all", "revisits", "first")), ("n", ("verdict",))):
        if k in v:
            out[k] = dict(v[k], **{w: UNUSED for w in words})
    return out
