"""The readings of v5.37 (docs/notes/v537_spec.md, Readings, binding): functions of numbers, no files.  Ratio, words, W and the claims in a fixed order are v5.36's (tools/recall_noise/readings.py).

A score is an RMSE of theta of one stream; two arms are compared by the ratio, paired by stream: geometric mean, 95 % interval of Student's t on the logarithms; below 1 favours the first.  W: the large
runs must give the same word, else WITHHELD, which says nothing.  The paper's code has large
runs too: ours meet its ordinary runs with ordinary ones and its large ones with large ones."""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np

from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WITHHELD, WORSE, chain, judged, ratio, word      # noqa: F401
from tools.recall_noise.scores import change as change_scores, variance          # noqa: F401
from tools.recall_several.readings import choose          # noqa: F401

CLEAR, LOSS, SMALL, SURE = 0.85, 1.10, 1.05, 0.80         # upper ends for "by at least 15 %", "loss above 10 % excluded" and "loss above 5 % excluded"; coverage of a 90 % interval under which it is TOO SURE
RETURNS, NEW = (("R20", "RET"), ("R20", "ALL"), ("R4", "RET"), ("R4", "ALL")), (("N20", "ALL"), ("N4", "ALL"))
CLUSTERED = (("S4", "R4", ("ALL",)), ("S1", "C1", ("RET", "ALL")))      # a cell with clustered inputs, its control with independent ones, and the scores that Q4's word rests on
MUTE = (("S4", "RET"),)                                   # shown without a word: none of our arms beat the middle of the box there in development, so a ratio cannot show a loss
WHERE = dict(R20="20 rows, returns", R4="4 rows, returns", N20="20 rows, nothing returns", N4="4 rows, nothing returns", S4="4 rows, clustered inputs, returns", C1="1 parameter, 4 rows, returns", S1="1 parameter, 4 rows, clustered inputs, returns")


def under(pair: dict, limit: float) -> bool:
    """Is the upper end below the limit, for the ordinary and the large runs?"""
    return all(g is not None and g["high"] < limit for g in (pair["ordinary"], pair["large"]))


def said(pair: dict) -> str:
    return pair["word"] + (" BY AT LEAST 15 %" if pair["word"] == BETTER and under(pair, CLEAR) else "")


WHY = {OPEN: "not shown, which is no proof that there is none", WORSE: "the error is larger", WITHHELD: "ordinary and large runs disagree, nothing is said", NOTHING: "no reading"}


def claims(pairs: Dict[tuple, dict], order: Sequence[tuple]) -> tuple:
    """(word, text) of a claim made cell by cell until one fails."""
    got, stop = chain({k: pairs[k]["word"] for k in order}, order)
    at = lambda k: " ".join(k)
    return "YES, everywhere asked" if stop is None else f"YES in {', '.join(map(at, got))}" if got else WORSE if pairs[stop]["word"] == WORSE else "NOT SHOWN", "  ".join(
        ([f"By at least 15 %: {', '.join(at(k) for k in got if under(pairs[k], CLEAR)) or 'nowhere'}."] if got else []) + ([f"Ends at {at(stop)}: {WHY[pairs[stop]['word']]}."] if stop else []))


def cost(pairs: Dict[tuple, dict]) -> tuple:
    """Borrowing where nothing returns: every cell gets its word and the bound."""
    return "; ".join(f"{' '.join(k)} {v['word']}" for k, v in pairs.items()), "; ".join(f"{k[0]}: a loss above 10 % {'excluded' if under(v, LOSS) else 'NOT excluded'}" for k, v in pairs.items()) + "."


def guess(pairs: Dict[str, dict], shift: Dict[str, dict]) -> tuple:
    """Does `learned` lose to `rule` where inputs are clustered?  pairs {score of CLUSTERED: candidate / present there}; shift {score: the same divided by the ratio in the control}."""
    lost = [s for s, v in pairs.items() if v["word"] == WORSE]
    none = all(under(v, SMALL) for v in pairs.values())
    return (f"IT LOSES on {', '.join(lost)}" if lost else f"REFUTED HERE: a loss above 5 % is excluded on {' and '.join(pairs)}" if none else "OPEN"), (
        "Against independent inputs: " + ", ".join(f"{s} {dict([(WORSE, 'less favourable'), (BETTER, 'more favourable')]).get(v['word'], v['word'])}" for s, v in shift.items()) + ".")


def sure(share: Sequence[float]) -> tuple:
    """share: of every stream, how often the 90 % interval of `learned` has the true variance in the later batches."""
    v = np.asarray(share, float)
    if len(v) < 2:
        return NOTHING, math.nan, math.nan, math.nan
    from scipy.stats import t as student
    half = float(student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v)))
    m = float(v.mean())
    return ("TOO SURE" if m + half < SURE else "NOT TOO SURE" if m - half > SURE else OPEN), m, m - half, m + half


def harm(places: Dict[str, dict]) -> tuple:
    """places {place: pair}: all that are WORSE, and those without a word."""
    bad = [f"{k} {v['ordinary']['ratio']:.2f}" for k, v in places.items() if v["word"] == WORSE]
    dumb = [k for k, v in places.items() if v["word"] in (WITHHELD, NOTHING)]
    return f"HARM at {len(bad)} of {len(places)} places" if bad else NOTHING if len(dumb) == len(places) else f"HARM NOT SHOWN at {len(places) - len(dumb)} places", "  ".join(
        (["; ".join(bad) + "."] if bad else []) + ([f"Nothing is said about: {'; '.join(dumb)}."] if dumb else []))


def change(beats: bool, direct: Dict[tuple, dict], against: Dict[str, dict]) -> tuple:
    """Fixed rule: is the change from the present main method to the candidate supported?  beats: the candidate has all claims of RETURNS; direct {(cell, score): candidate / present}; against {place: candidate / BRPC}, whose harm stands in the same line."""
    good = [c for c in ("R20", "R4") if direct[c, "ALL"]["word"] == BETTER]
    bad: List[str] = [" ".join(k) for k, v in direct.items() if k[1] in ("RET", "ALL") and v["word"] == WORSE]
    text = "Whether the main method changes is the owner's decision."
    if beats and len(good) == 2:
        text = f"Against BRPC the candidate has {'.  '.join(v.rstrip('.') for v in harm(against) if v)}.  {text}"
        return ("CONFLICT", f"The candidate beats BRPC and the present method, but is WORSE than the present one in {', '.join(bad)}.  {text}") if bad else ("SUPPORTED", text)
    return "NOT SUPPORTED", (("" if beats else "The candidate does not have all claims against BRPC.  ") + ("" if len(good) == 2 else "It is not BETTER than the present method on ALL in both R20 and R4.  ") + (f"WORSE than it in {', '.join(bad)}.  " if bad else "") + text)
