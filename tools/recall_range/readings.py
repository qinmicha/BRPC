"""The readings of v5.35 (docs/notes/v535_spec.md, Readings, binding): functions of numbers, no files.

Two arms are compared by the ratio of their RMSE, paired by stream: geometric mean, interval of Student's t on the logarithms.  Below 1 favours the law.
TWO LAWS, `theta` and `mix`, get the same questions, each by itself: which of them is the main prior is open, and the answers for one must stand without the other.  So nothing is adjusted for there
being two, and no word compares them.
GAIN, RET: along every factor from the base outwards, in a fixed order, and stopped at the first cell that is not BETTER.  So inside a factor nothing is adjusted; for the three factors the intervals have
1 - LEVEL / 3 each.  What is claimed is a list of tested values, nothing between them.
HARM: every cell on RET, FIRST and ALL by its plain 95 % interval, unadjusted, so that harm is found more easily than gain.
W: where a cell has large runs of both arms, a word needs the same from them, else WITHHELD, which says nothing in either direction; where it has none every sentence is marked."""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np
from scipy.stats import t as student

LEVEL, LIMIT = 0.05, 1.10                                 # LIMIT: of the pointwise upper 95 % end, for "bounded at a 10 % loss"
SEQUENCES = dict(rows=("BASE", "R10", "R4", "R2"), offset=("BASE", "K0.5", "K1", "K2", "K4", "K8"), parameters=("BASE", "P2", "P1"))
VALUES = dict(rows=("20", "10", "4", "2"), offset=("0", "0.5", "1", "2", "4", "8"), parameters=("5", "2", "1"))
WHAT = dict(rows="rows a batch", offset="local reference posterior sd of offset", parameters="parameters")
RIVALS, HARMED = ("reset", "pooled"), ("RET", "FIRST", "ALL")
FAMILY = LEVEL / len(SEQUENCES)
ALONE = " (ordinary runs alone)"
FAR = "At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams."
UNEQUAL = "`mix` puts 3/4 on borrowed laws and `pooled` 1/2, so this comparison does not isolate recognition."
BETTER, WORSE, OPEN, WITHHELD, NOTHING = "BETTER", "WORSE", "UNDECIDED", "WITHHELD", "no reading"


def ratio(ours: Sequence[float], theirs: Sequence[float]) -> dict:
    """The mean ratio with its 95 % interval (low, high) and the upper end of the family's interval (gain)."""
    v = np.log(np.asarray(ours, float) / np.asarray(theirs, float))
    n = len(v)
    if n < 2 or not np.isfinite(v).all():
        return dict(n=n, ratio=math.nan, low=math.nan, high=math.nan, gain=math.nan, median=math.nan, below=0, sd=math.nan)
    m, sd = float(v.mean()), float(v.std(ddof=1))
    half = lambda level: float(student.ppf(1.0 - level / 2.0, n - 1)) * sd / math.sqrt(n)
    return dict(n=n, ratio=math.exp(m), low=math.exp(m - half(LEVEL)), high=math.exp(m + half(LEVEL)), gain=math.exp(m + half(FAMILY)), median=float(np.exp(np.median(v))), below=int((v < 0).sum()), sd=sd)


def both(say, ordinary: dict, large: dict = None) -> str:
    a = say(ordinary)
    return a if large is None or a == say(large) else WITHHELD


def gained(g: dict) -> str:
    return NOTHING if not math.isfinite(g["gain"]) else BETTER if g["gain"] < 1.0 else OPEN


def harmed(g: dict) -> str:
    return NOTHING if not math.isfinite(g["low"]) else WORSE if g["low"] > 1.0 else OPEN


def bounded(ordinary: dict, large: dict = None) -> bool:
    """Does the pointwise interval of the geometric mean ratio end at LIMIT or below, by the large runs too?"""
    return all(g["high"] <= LIMIT for g in (ordinary, large or ordinary))


def reach(words: Dict[str, str], factor: str) -> tuple:
    """(the cells of the claimed range, the cell that stopped it or None)"""
    out = []
    for c in SEQUENCES[factor]:
        if words[c] != BETTER:
            return out, c
        out.append(c)
    return out, None


def answers(law: str, gain: Dict[tuple, str], harm: Dict[tuple, str], safe: Dict[tuple, bool], bare: Dict[str, tuple]) -> Dict[str, tuple]:
    """{question: (word, text)} of ONE law.  gain {(rival, cell): word}; harm {(rival, cell, score): word}; safe the same keys: the interval ends at LIMIT or below; bare {rival: cells without large runs}.
    A sentence is about cells with large runs or about cells without, never about both; one about 8 sd is followed by FAR."""
    out, value = {}, list(dict.fromkeys(c for cells in SEQUENCES.values() for c in cells))
    names = lambda cells, f: ", ".join(VALUES[f][SEQUENCES[f].index(c)] for c in cells)              # the base has another value in every factor
    where = lambda cells: "; ".join(["the base"] * ("BASE" in cells) + [f"{WHAT[f]} {names(v, f)}" for f in SEQUENCES for v in [[c for c in cells if c != "BASE" and c in SEQUENCES[f]]] if v])
    why = {OPEN: "no gain is shown there, which is not a proof that there is none", WITHHELD: "ordinary and large runs disagree there, so nothing is said about it", NOTHING: "there is no reading there"}

    def split(cells, rival, say) -> list:
        """say(cells, mark) for the cells with large runs, and for those without."""
        parts = [c for c in cells if c not in bare[rival]], [c for c in cells if c in bare[rival]]
        return [say(v, mark) + f"  {FAR}" * ("K8" in v) for v, mark in zip(parts, ("", ALONE)) if v]

    for i, rival in enumerate(RIVALS, 1):
        for factor, cells in SEQUENCES.items():
            got, stop = reach({c: gain[rival, c] for c in cells}, factor)
            head = f"`{law}`, Q{i}, {factor}"
            against = "borrowing nothing" if rival == "reset" else "one pooled prior from all past regimes"
            more = [UNEQUAL] * (law == "mix" and rival == "pooled")
            if not got:
                out[head] = "NO RANGE", "  ".join([*split(["BASE"], rival, lambda v, m: f"Against {against} not even the base is claimed{m}: {why[gain[rival, 'BASE']]}."), *more])
                continue
            say = split(got, rival, lambda v, m: f"In the first two batches of a return `{law}` has a smaller error than {against} at {names(v, factor)} {WHAT[factor]}{m}, the other factors as in the base; these tested values only.")
            if stop:
                say += split([stop], rival, lambda v, m: f"The claim ends before {names(v, factor)}{m}: {why[gain[rival, stop]]}.")
                say += split([c for c in cells[cells.index(stop) + 1:] if gain[rival, c] == BETTER], rival, lambda v, m: f"Beyond it nothing is claimed, although the interval at {names(v, factor)}{m} lies below 1.")
            else:
                say.append("That is every tested value of this factor: the end of the range was not found.")
            out[head] = f"{names(got, factor)} of {names(cells, factor)}", "  ".join([*say, *more])
    for rival in RIVALS:
        bad = {s: [c for c in value if harm[rival, c, s] == WORSE] for s in HARMED}
        dumb = {s: [c for c in value if harm[rival, c, s] in (WITHHELD, NOTHING)] for s in HARMED}
        say = []
        for s, what in zip(HARMED, ("the first two batches of returns", "the first two batches of new regimes", "all batches")):
            rest = [c for c in value if c not in bad[s] + dumb[s]]
            say += split(bad[s], rival, lambda v, m: f"HARM in {what} at these tested values{m}: {where(v)}.  The error of `{law}` is larger there.")
            say += split(dumb[s], rival, lambda v, m: f"In {what} nothing is said about these tested values{m}: {where(v)}.")
            say += split([c for c in rest if not safe[rival, c, s]], rival, lambda v, m: f"In {what} no harm is shown, but the geometric mean ratio is not bounded at a 10 % loss either, at these tested values{m}: {where(v)}.")
            say += split([c for c in rest if safe[rival, c, s]], rival, lambda v, m: f"In {what} the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values{m}: {where(v)}.")
        marked = lambda cells: " and, ".join(f"{m}{where(v)}" for v, m in (([c for c in cells if c not in bare[rival]], ""), ([c for c in cells if c in bare[rival]], "by ordinary runs alone, ")) if v)
        listed = "HARM at these tested values: " + ". ".join(f"{s}: {marked(v)}" for s, v in bad.items() if v)
        if any(bad.values()):
            head = listed if not dumb["RET"] else f"{listed}. RET unresolved: {where(dumb['RET'])}" if bad["RET"] else f"harm detected elsewhere, RET unresolved ({where(dumb['RET'])}). {listed}"
        else:
            head = "SOME CELLS SAY NOTHING, no harm shown in the others" if 0 < sum(map(len, dumb.values())) < len(value) * len(HARMED) else NOTHING if any(dumb.values()) else "HARM NOT SHOWN"
        out[f"`{law}`, Q3, against `{rival}`"] = head + f". {FAR}" * ("K8" in {c for v in (*bad.values(), dumb["RET"]) for c in v} and any(bad.values())), "  ".join(say)
    return out
