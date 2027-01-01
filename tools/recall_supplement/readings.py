"""The readings of v5.51 (docs/notes/v551_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by the ratio of their CRPS, paired by stream: geometric mean, 95 % interval of Student's t on the
logarithms.  A group of cells is read by its mean, families with equal weight (tools/recall_pop/readings.py: pooled)."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Tuple

from tools.recall_noise.readings import BETTER, WORSE, ratio, word                      # noqa: F401
from tools.recall_pop.readings import LOSS, NAN, pooled, show

from .arms import MEAN, NARROW, POP, RIVAL

GROUPS: Dict[str, tuple] = {"products close together": ("Enear",), "products return": ("Dret", "Eret"), "all products new": ("Dnew", "Enew"), "A and B, ten returns": ("Ac10", "Bc10"), "no shared error": ("Eown", "Bown")}
CLOSE, RET, NEW, AB, OWN = GROUPS.values()
PAIRS = ((MEAN, POP), (MEAN, RIVAL), (POP, RIVAL), (NARROW, MEAN), (NARROW, RIVAL))


class Need(NamedTuple):
    """Of MEAN / rival in CRPS: of the mean of cells, or, each: of every cell, the upper end at most `upper` (None: below 1); of a mean, no cell's whole interval above LOSS."""
    rival: str
    cells: tuple
    upper: float = None
    each: bool = False

    def holds(self, g: dict) -> bool:
        return math.isfinite(g["high"]) and (g["high"] < 1.0 if self.upper is None else g["high"] <= self.upper)

    def limit(self) -> str:
        return "interval below 1" if self.upper is None else f"upper end at most {self.upper:g}"


CLAIMS: Tuple[tuple, ...] = ((f"with products close together (Enear) a loss above 3 % against {RIVAL} with v5.47's configuration is excluded", (Need(RIVAL, CLOSE, 1.03),)),
                             (f"on the standard queue schedules it forecasts better than {POP}, on the mean where products return and on the mean where all are new", (Need(POP, RET), Need(POP, NEW))),
                             (f"where products share no error a loss above 3 % against {POP} is excluded in each cell", (Need(POP, OWN, 1.03, True),)))


def unmet(n: Need, table: Dict[tuple, dict], means: Dict[tuple, dict]) -> List[str]:
    """What keeps a need from being met.  table {(a, b, cell): ratio}; means {(a, b, cells): pooled}"""
    who, one = f"{MEAN} / {n.rival}", lambda c: table.get((MEAN, n.rival, c), NAN)
    if n.each:
        return [f"{c}, {who} {show(one(c))}, needed: {n.limit()}" for c in n.cells if not n.holds(one(c))]
    g = means.get((MEAN, n.rival, n.cells), NAN)
    return ([] if n.holds(g) else [f"mean of {', '.join(n.cells)}, {who} {show(g)}, needed: {n.limit()}"]) + [f"{c}, {who} {show(one(c))}, needed: not all of it above {LOSS:g}" for c in n.cells if not one(c)["low"] <= LOSS]


def claims(table, means) -> tuple:
    """([does each hold], text).  Each stands for itself."""
    bad = [[v for n in needs for v in unmet(n, table, means)] for _, needs in CLAIMS]
    held = [not v for v in bad]
    return held, f"{sum(held)} OF {len(CLAIMS)} CLAIMS SHOWN.  " + "  ".join(f"({i + 1}) {'SHOWN' if h else 'NOT SHOWN'}: {name}{'' if h else ' [' + '; '.join(b) + ']'}." for i, (h, b, (name, _)) in enumerate(zip(held, bad, CLAIMS)))


def kill(table, means) -> tuple:
    """(may the paper have the supplement, text); None: no reading"""
    if any(not math.isfinite(table.get((MEAN, n.rival, c), NAN)["high"]) for _, needs in CLAIMS for n in needs for c in n.cells):
        return None, "KILL RULE: NO READING, a cell is missing."
    held = claims(table, means)[0]
    if not held[0] or not held[2]:
        return False, f"KILL RULE, claim 1 or 3 not shown: YES, claim {' and '.join(str(i + 1) for i in (0, 2) if not held[i])}.  DECISION: no supplement in the paper."
    return True, "KILL RULE, claim 1 or 3 not shown: no.  DECISION: the paper may name the supplement, for forecasts alone" + ("." if held[1] else "; a gain over POP on the standard queue schedules is not shown and may not be claimed.")


def harm(table) -> str:
    """Every cell where the interval of MEAN over POP or BRPC lies above 1."""
    mine = {k: g for k, g in table.items() if k[0] == MEAN}
    bad = [f"{c} / {b} {show(g)}" for (_, b, c), g in mine.items() if word(g) == WORSE]
    return f"HARM on ALL batches: {MEAN} IS WORSE at {len(bad)} of {len(mine)} places" + (f": {'; '.join(bad)}" if bad else "") + ".  Single intervals, not adjusted for their number."
