"""The readings of v5.29 (docs/notes/v529_spec.md, binding): functions of numbers, no files.  Not in the key of the runs.  Scores, tables and the choice of the rivals: choice.py.

A RATIO is paired: ours / theirs per stream; a LOSS in theta is ours minus theirs per stream, minutes.  Intervals: Student's t over the streams, 95 % (recall_static.readings.interval).
Every comparison with a rival stands twice: on ALL streams, those of the choice included, which favours the rival (descriptive), and on the LATER half, which had no part in the choice.  A word stands without a
qualification only if the later half has it too (together).  Where the controls fail (C) no word of the cell is used (withheld)."""
from __future__ import annotations

import math
from typing import Dict, Optional, Sequence

import numpy as np

from tools.recall_static.readings import GRID, interval

from .choice import column, mean_of, part

CLEAR = {"R4": 0.85, "R20": 0.90}                        # Y, mean ratio on PRED: v5.25's
HISTORY, FIRST, THETA, CONTROL = 0.80, 1.02, 0.05, 1.5   # B on REV (v5.25's); F on FIRST; T, minutes; the control
ENSEMBLES = 4                                            # of the five that must be on the side of the mean
ANSWER = "R4 E"                                          # the cell that answers the question of the study
NO_PRICE = f"NO PRICE WITHIN THE TOLERANCE OF {FIRST:.2f}"
UNUSED = "NOT USED: a control failed"
LEAD = ("CLEARLY BETTER", "BETTER, NOT CLEARLY")
HELP = ("THE HISTORY HELPS CLEARLY", "THE HISTORY HELPS")
NO_LOSS = f"NO LOSS WITHIN THE TOLERANCE OF {THETA:.2f} MIN"


def ratio(table: dict, ours: str, theirs: str, key: str) -> dict:
    """interval of ours / theirs per stream; "below": the streams with a ratio below 1."""
    r = column(table, ours, key) / column(table, theirs, key)
    return dict(interval(r), below=int((r < 1).sum()), smallest=float(r.min()) if len(r) else math.nan, largest=float(r.max()) if len(r) else math.nan)


def loss(table: dict, theirs: str, ours: str = "recall") -> dict:
    return interval(column(table, ours, "theta") - column(table, theirs, "theta"))


def word_y(g: dict, kind: str, side: Optional[int]) -> str:
    """side: how many of the five ensembles have a mean ratio below 1, None under A."""
    if not math.isfinite(g["low"]):
        return "no reading"
    if g["low"] > 1:
        return "WORSE"
    if not g["high"] < 1:
        return "UNDECIDED"
    return LEAD[0] if g["mean"] <= CLEAR[kind] and (side is None or side >= ENSEMBLES) else LEAD[1]


def alone(g: dict) -> str:
    """The word for a ratio on the later half."""
    return "no reading" if not math.isfinite(g["low"]) else "BETTER" if g["high"] < 1 else "WORSE" if g["low"] > 1 else "NOT DECIDED"


def word_t(g: dict) -> str:
    if not math.isfinite(g["high"]):
        return "no reading"
    return NO_LOSS if g["high"] < THETA else "LOSS NOT EXCLUDED" if g["mean"] < THETA else "LOSS"


def word_b(g: dict, limit: Optional[float]) -> str:
    """limit None: the ratio on PRED, for which v5.25 had none."""
    if not math.isfinite(g["low"]):
        return "no reading"
    if g["high"] < 1:
        return HELP[0] if limit is not None and g["mean"] <= limit else HELP[1]
    return "THE HISTORY HARMS" if g["low"] > 1 else "UNDECIDED"


def word_f(g: dict) -> str:
    top = g["high"] if math.isfinite(g["high"]) else g["mean"]
    return "no reading" if not math.isfinite(top) else NO_PRICE if top <= FIRST else "PRICE NOT EXCLUDED" if g["mean"] <= FIRST else "PRICE"


def together(every: str, later: str, agrees: bool, n: int, k: int) -> str:
    """A word on all n streams, with the later k (module text)."""
    if agrees or every == "no reading" or (every in ("UNDECIDED", "LOSS NOT EXCLUDED") and later in ("NOT DECIDED", "LOSS NOT EXCLUDED", "no reading")):
        return every                                     # an open word stands, but not over a later half that is decided
    return f"{every} ON ALL {n} (descriptive); " + (f"THE LATER {k} ALONE: {later}" if k else "NO STREAMS AFTER THE CHOICE")


def against(kind: str, tables: Dict[str, dict], first: Sequence[str], winners: Dict[str, str]) -> dict:
    """Y and T: tables {emulator: table} of one kind; first: the streams of the choice; winners {"Y", "T"}: the frozen rivals."""
    t = mean_of(list(tables.values()))
    end = part(t, [s for s in t if s not in first])
    y, z, n, k = winners["Y"], winners["T"], len(t), len(end)
    each = {e: ratio(v, "recall", y, "PRED") for e, v in tables.items()}
    side = sum(v["mean"] < 1 for v in each.values())
    pred, late = ratio(t, "recall", y, "PRED"), ratio(end, "recall", y, "PRED")
    all_y, later_y = word_y(pred, kind, None if len(tables) == 1 else side), alone(late)
    agrees = later_y == ("BETTER" if all_y in LEAD else all_y)
    out = dict(y=dict(rival=y, all=pred, later=late, each=each, side=side, all_word=all_y, later_word=later_y, verdict=together(all_y, later_y, agrees, n, k)),
               whole=ratio(t, "recall", y, "ALL"), whole_later=ratio(end, "recall", y, "ALL"), one=ratio(t, "recall", y, "N1"), revisits=ratio(t, "recall", y, "REV"), firsts=ratio(t, "recall", y, "FIRST"),
               means={a: {q: float(column(t, a, q).mean()) for q in ("PRED", "ALL", "N1", "share")} for a in ("recall", "own", y)})
    g, h = loss(t, z), loss(end, z)
    all_t, later_t = word_t(g), word_t(h)
    out["t"] = dict(rival=z, all=g, later=h, all_word=all_t, later_word=later_t, verdict=together(all_t, later_t, all_t == later_t, n, k), against_y=loss(t, y),
                    ours=float(column(t, "recall", "theta").mean()), theirs=float(column(t, z, "theta").mean()))
    batch = {f"{a}{w}": ratio(s, "recall", b, "BATCH") for a, b in (("rival", y), ("own", "own")) for w, s in (("", t), (" later", end))}
    return dict(out, first=n - k, batch=batch)           # the secondary endpoint: no word, no limit, no part in the answer


def history(t: dict) -> dict:
    """B and F, recall against own, all streams: no choice is in them."""
    b = {k: ratio(t, "recall", "own", k) for k in ("PRED", "REV", "FIRST", "N1", "ALL")}
    return dict(ratios=b, pred=word_b(b["PRED"], None), revisits=word_b(b["REV"], HISTORY), firsts=word_f(b["FIRST"]), static=ratio(t, "recall", "static own", "PRED"), told=ratio(t, "told", "own", "REV"))


def controls(t: dict) -> dict:
    """C: the control with the wrong store's rows, and particles against the grid (mean RMSE of theta)."""
    shifted = float(np.mean(column(t, "shifted", "REV") / column(t, "own", "REV")))
    d = {a: float(np.mean(column(t, own, "theta") - column(t, f"{a} grid", "theta"))) for a, own in (("memory", "recall"), ("static", "static own"))}
    return dict(shifted=shifted, difference=d, agree=shifted > CONTROL and all(abs(v) <= GRID for v in d.values()))


def withheld(v: dict) -> dict:
    """The readings of a cell whose controls fail: every word is replaced, the numbers stay."""
    out = dict(v)
    for k, words in (("y", ("verdict", "all_word", "later_word")), ("t", ("verdict", "all_word", "later_word")), ("h", ("pred", "revisits", "firsts"))):
        if k in v:
            out[k] = dict(v[k], **{w: UNUSED for w in words})
    return out


def but(h: dict) -> str:
    """What stands in the line of a YES if borrowing harms somewhere: h of history."""
    p, f = h["ratios"]["PRED"], h["ratios"]["FIRST"]
    said = [f"FROM THE SECOND BATCH ON (ratio {p['mean']:.3f})"] * (p["low"] > 1) + [f"AT FIRST VISITS (ratio {f['mean']:.3f})"] * (h["firsts"] == "PRICE" or (f["low"] > 1 and h["firsts"] != NO_PRICE))
    within = f"; AT FIRST VISITS BORROWING IS WORSE, WITHIN THE TOLERANCE OF {FIRST:.2f} (ratio {f['mean']:.3f})" * (f["low"] > 1 and h["firsts"] == NO_PRICE)
    return ("; BUT BORROWING HARMS " + " AND ".join(said) if said else "") + within


def answer(v: dict) -> str:
    """The question of the study, asked of ANSWER alone: YES needs a lead in Y, help in B at returns and no loss in T, each without a qualification; it names what borrowing harms (but)."""
    if not v["c"]["agree"]:
        return UNUSED
    if "y" not in v:
        return "no reading"
    if v["y"]["verdict"] in LEAD and v["h"]["revisits"] in HELP and v["t"]["verdict"] == NO_LOSS:
        return "YES" + but(v["h"])
    if v["y"]["all_word"] in LEAD and v["h"]["revisits"] in HELP and v["t"]["all_word"] == NO_LOSS:
        return "ON ALL STREAMS ONLY (descriptive), NOT ON THE LATER HALF" + but(v["h"])
    return "NOT SHOWN"
