"""The readings of v5.44 (docs/notes/v544_spec.md, Readings, binding): functions of numbers, no files.  Ratios of RMSE paired by stream, geometric mean, 95 % interval of Student's t on the logarithms, as in v5.43."""
from __future__ import annotations

import math
from typing import Dict

from tools.recall_direct.readings import compare                                # noqa: F401
from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WORSE            # noqa: F401

USUAL, UNEQUAL, FOUR = ("A10", "B10"), ("A10u", "B10u"), ("A10x4", "B10x4", "A0x4", "B0x4")
EVERY = (*USUAL, *UNEQUAL, *FOUR)
BOUND, NEAR, WITHIN = 0.80, 1.03, 1.0                    # of SW / SW noise; of the kill rule; labels from the truth
STEPS = tuple(f"{what} at {size}" for what in ("SW / SW noise below 0.80 on ALL", "SW's labels within one of the truth on average in every cell, SW noise's in none,") for size in ("four times the error's variance", "the usual error"))          # the surer steps first
span = lambda g: f"{g['ratio']:.3f} [{g['low']:.3f}, {g['high']:.3f}]"
known = lambda g: g is not None and all(g[k] is not None and math.isfinite(g[k]) for k in ("ratio", "low", "high"))


def below(ratios: Dict[str, dict], cells) -> list:
    """The cells that keep the step from holding: the whole interval has to lie below BOUND."""
    return [f"{c} {span(ratios[c]) if known(ratios.get(c)) else 'no interval'}" for c in cells if not (known(ratios.get(c)) and ratios[c]["high"] < BOUND)]


def counted(labels: Dict[str, tuple], cells) -> list:
    """labels {cell: (truth, SW's mean, SW noise's mean)}"""
    return [f"{c} has none" for c in cells if c not in labels] + [w for c, (n, a, b) in labels.items() if c in cells for w in ([f"{c}: SW {a:.2f}, true {n}"] if abs(a - n) > WITHIN else []) + ([f"{c}: SW noise {b:.2f}, true {n}"] if abs(b - n) <= WITHIN else [])]


def claims(ratios: Dict[str, dict], labels: Dict[str, tuple]) -> tuple:
    """(how many steps are claimed, text).  A step after one that failed is not claimed, whatever it shows."""
    bad = [*(below(ratios, cells) for cells in (FOUR, USUAL)), *(counted(labels, cells) for cells in (FOUR, USUAL))]
    n = next((i for i, v in enumerate(bad) if v), len(STEPS))
    out = f"{n} of {len(STEPS)} claims hold" + (": " + "; ".join(STEPS[:n]) if n else "") + "."
    if n < len(STEPS):
        out += f"  The order ends at \"{STEPS[n]}\" ({'; '.join(bad[n])})."
        rest = [f"\"{STEPS[i]}\" " + (f"fails too ({'; '.join(bad[i])})" if bad[i] else "would hold") for i in range(n + 1, len(STEPS))]
        out += f"  Not claimed after that: {'; '.join(rest)}." if rest else ""
    return n, out


def killed(ratios: Dict[str, dict]) -> tuple:
    """(does the kill rule fire?, text).  ratios {cell: SW one / SW}.  A decision about the observed error of theta: it fires if the geometric mean is at most NEAR in every cell."""
    if any(c not in ratios or not known(ratios[c]) for c in EVERY):
        return None, "KILL RULE: no reading, a cell has no ratio with an interval."
    show = lambda cells: ", ".join(f"{c} {span(ratios[c])}" for c in cells)
    far, worse, better = ([c for c in EVERY if f(ratios[c])] for f in (lambda g: g["ratio"] > NEAR, lambda g: g["low"] > 1.0, lambda g: g["high"] < 1.0))
    sides = (f"  Over all cells, SW one is worse with an interval above 1 in {show(worse)}." if worse else "  In no cell is SW one worse with an interval above 1: that \"by label\" helps is NOT SHOWN.") + (f"  SW one is BETTER with an interval below 1 in {show(better)}." if better else "")
    if far:
        only = "  It falls behind ONLY where the regimes of a stream have errors of different sizes." if {*far} <= {*UNEQUAL} else ""
        return False, f"KILL RULE NOT TRIGGERED: by the mean, theta's error with one variance for the stream is more than 3 % larger than with one by label in {show(far)}.{only}{sides}"
    loose = [c for c in EVERY if ratios[c]["high"] > NEAR]
    return True, "KILL RULE TRIGGERED: by the mean, theta's error with one variance for the stream is at most 3 % larger than with one by label in every cell: \"BY LABEL\" IS NOT NEEDED for it." + (f"  The intervals do not settle it: they reach beyond 3 % in {show(loose)}." if loose else "  Every interval ends at 3 % or below.") + sides


def harm(pairs: Dict[tuple, dict]) -> str:
    """pairs {(cell, arm): compare of SW / arm on ALL}"""
    bad = [k for k, p in pairs.items() if p["word"] == WORSE]
    n = lambda w: sum(p["word"] == w for p in pairs.values())
    return (f"HARM: SW IS WORSE at {len(bad)} of {len(pairs)} places on ALL: " + "; ".join(f"{c} / {a} {pairs[c, a]['ordinary']['ratio']:.2f}" for c, a in bad) if bad else f"NO HARM SHOWN at any of {len(pairs)} places on ALL") + f".  BETTER at {n(BETTER)}, UNDECIDED at {n(OPEN)}, no interval at {n(NOTHING)}."
