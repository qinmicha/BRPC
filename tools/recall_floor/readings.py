"""The readings of v5.39 (docs/notes/v539_spec.md, Readings, binding): functions of numbers, no files.  Ratio, words and W (the large runs have to say the same, else WITHHELD) are v5.36's.
Every answer of Q2, Q3 and Q4 is one of the outcomes listed here, the first whose condition holds; nothing is read from the beginning of a text."""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np
from scipy.stats import t as student

from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WITHHELD, WORSE, judged, ratio                     # noqa: F401

LOSS, GAIN, SLOW = 1.05, 0.95, 0.05                       # a loss above 5 % excluded; a gain above 5 % excluded; a lower probability by more than 0.05 excluded
KINDS = ("ordinary", "large")
LOWER, HIGHER = "LOWER", "HIGHER"

# Q2
BOTH = "A LOSS WITHOUT THE BOUND, LARGER AT IT"
FLATNESS = "A LOSS WITHOUT THE BOUND, NOT SHOWN TO BE LARGER AT IT"
SMALL = "A SMALL LOSS AT THE BOUND: above 5 % excluded"
BOUND = "THE BOUND: a loss there, larger than without it, and without it a loss above 5 % excluded"
CAUSE = "A LOSS AT THE BOUND, ITS CAUSE NOT SETTLED"
NONE = "NO LOSS ABOVE 5 % AT THE BOUND"
Q2 = (BOTH, FLATNESS, SMALL, BOUND, CAUSE, NONE, OPEN)
# Q3
MORE = "SLOWED, AND MORE THAN `mix rule`"
SLOWED = "SLOWED, NOT SHOWN TO BE MORE THAN `mix rule`"
RELATIVE = "NOT SHOWN TO BE SLOWED ITSELF, ONLY AGAINST `mix rule`"
FREE = "NO SLOWING FOUND, and more than 0.05 excluded"
NOT_FOUND = "NO SLOWING FOUND, more than 0.05 not excluded"
Q3 = (OPEN, MORE, SLOWED, RELATIVE, FREE, NOT_FOUND)
# Q4
COSTS = "BORROWING LOSES AT THE BOUND"
NO_GAIN = "NO GAIN SHOWN AT THE BOUND"
ONLY = "A GAIN AT THE BOUND, LARGER THAN WITHOUT IT, and without it a gain above 5 % excluded"
LARGER = "A GAIN AT THE BOUND, LARGER THAN WITHOUT IT"
SMALLER = "A GAIN AT THE BOUND, SMALLER THAN WITHOUT IT (nominal)"
ALIKE = "A GAIN AT THE BOUND, NOT SHOWN TO DIFFER FROM THAT WITHOUT IT"
Q4 = (COSTS, NO_GAIN, ONLY, LARGER, SMALLER, ALIKE)


def paired(ours: Dict[str, Sequence[float]], theirs: Dict[str, Sequence[float]]) -> dict:
    """ours, theirs {ordinary, large: [a number per stream]}"""
    g = {k: ratio(ours[k], theirs[k]) for k in KINDS}
    return dict(g, word=judged(g["ordinary"], g["large"]))


def mean(values: Dict[str, Sequence[float]]) -> dict:
    """Mean and 95 % interval of differences, for both kinds of runs.  word: LOWER, HIGHER, UNDECIDED, WITHHELD."""
    out = {}
    for k in KINDS:
        v = np.asarray(values[k], float)
        half = float(student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else math.nan
        out[k] = dict(n=len(v), mean=float(v.mean()), low=float(v.mean()) - half, high=float(v.mean()) + half)
    say = [NOTHING if not math.isfinite(g["low"]) else LOWER if g["high"] < 0 else HIGHER if g["low"] > 0 else OPEN for g in out.values()]
    return dict(out, word=say[0] if say[0] == say[1] else WITHHELD)


def under(pair: dict, limit: float) -> bool:
    return all(pair[k]["high"] < limit for k in KINDS)


def over(pair: dict, limit: float) -> bool:
    return all(pair[k]["low"] > limit for k in KINDS)


def q1(places: Dict[str, dict]) -> tuple:
    """learned / rule at every place of one noise state."""
    bad, good, held = ([k for k, v in places.items() if v["word"] in w] for w in ((WORSE,), (BETTER,), (WITHHELD, NOTHING)))
    out = [k for k, v in places.items() if not under(v, LOSS)]
    word = f"IT LOSES at {len(bad)} of {len(places)} places" if bad else "NO LOSS ABOVE 5 % ANYWHERE" if not out else OPEN
    return word, "  ".join([f"{t}: {', '.join(v) or 'nowhere'}." for t, v in (("Larger error", bad), ("Smaller error", good), ("Withheld", held), ("A loss above 5 % not excluded", out))])


def q2(bound: dict, contrast: dict, wide: dict) -> str:
    """learned / rule at returns to a flat 30 min: box to 30; that divided by the next; the same observations, box to 36.  A loss shown without the bound comes first, whatever the bound says."""
    if wide["word"] == WORSE:
        return BOTH if contrast["word"] == WORSE else FLATNESS
    if bound["word"] == WORSE:
        if under(bound, LOSS):
            return SMALL
        return BOUND if contrast["word"] == WORSE and under(wide, LOSS) else CAUSE
    return NONE if under(bound, LOSS) else OPEN


def q3(own: dict, against: dict) -> str:
    """Changes of P(found at once) from the quiet to the noisy level before the step: `mix learned`'s own, and minus `mix rule`'s."""
    if {own["word"], against["word"]} & {WITHHELD, NOTHING}:
        return OPEN
    if own["word"] == LOWER:
        return MORE if against["word"] == LOWER else SLOWED
    if against["word"] == LOWER:
        return RELATIVE
    return FREE if over(own, -SLOW) and over(against, -SLOW) else NOT_FOUND


def q4(bound: dict, contrast: dict, wide: dict) -> str:
    """mix / reset at returns to a flat 30 min, as in q2.  The second and third step are read only behind a gain at the bound."""
    if bound["word"] != BETTER:
        return COSTS if bound["word"] == WORSE else NO_GAIN
    if contrast["word"] == BETTER:
        return ONLY if over(wide, GAIN) else LARGER
    return SMALLER if contrast["word"] == WORSE else ALIKE


def harm(places: Dict[str, dict]) -> tuple:
    of = lambda *w: [k for k, v in places.items() if v["word"] in w]
    bad, held, dumb = of(WORSE), of(WITHHELD), of(NOTHING)
    word = f"{'HARM at ' + str(len(bad)) if bad else 'HARM NOT SHOWN at any'} of {len(places)} places; {len(held)} WITHHELD, {len(dumb)} without an interval"
    return word, "  ".join(([f"{'; '.join(f'''{k} {places[k]['ordinary']['ratio']:.2f}''' for k in bad)}."] if bad else []) + ([f"Withheld: {'; '.join(held)}."] if held else []) + ([f"No interval: {'; '.join(dumb)}."] if dumb else []))


def cost(places: Dict[tuple, dict]) -> tuple:
    """places {(cell, score): learned / rule}, prior `mix`: (the place of the largest loss or None, cells where a loss above 5 % on ALL is excluded, the other cells).  Largest: the largest ratio of the
    ordinary runs among the places that say WORSE."""
    bad = [k for k, v in places.items() if v["word"] == WORSE]
    cells = [k[0] for k in places if k[1] == "ALL"]
    safe = [c for c in cells if under(places[c, "ALL"], LOSS)]
    return max(bad, key=lambda k: places[k]["ordinary"]["ratio"]) if bad else None, safe, [c for c in cells if c not in safe]
