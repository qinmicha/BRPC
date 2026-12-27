"""The reading of v5.34 (docs/notes/v534_spec.md, Reading, binding): functions of numbers, no files.

`both` / `ours`: ratio of the RMSE, paired by stream (recall_several.readings.ratio: geometric mean, two-sided 95 % interval of Student's t on the logarithms); below 1 favours `both`.
A part holds if its interval's upper end keeps the limit with the ordinary AND with the large runs (W); if only one of them keeps it, the part is WITHHELD, which counts as not held."""
from __future__ import annotations

import math
from typing import Dict

from tools.recall_several.readings import ratio           # noqa: F401

PAIR = ("both", "ours")
MARGIN = 1.05
PARTS = (("N", "ALL"), ("C", "RET"), ("K", "RET"))        # the first: (a), wholly below 1; the others: (b), the upper end at most MARGIN
HELD, FAILED, WITHHELD, NOTHING = "HELD", "FAILED", "WITHHELD", "no reading"
SWITCH, KEEP = "RECOMMENDED: switch to the mixed prior", "RECOMMENDED: keep the present prior"


def keeps(part: tuple, g: dict) -> bool:
    return g["high"] < 1.0 if part == PARTS[0] else g["high"] <= MARGIN


def word(part: tuple, ordinary: dict, large: dict) -> str:
    if not (math.isfinite(ordinary["high"]) and math.isfinite(large["high"])):
        return NOTHING
    a, b = keeps(part, ordinary), keeps(part, large)
    return HELD if a and b else WITHHELD if a or b else FAILED


def answer(words: Dict[tuple, str]) -> tuple:
    """(the recommendation, what the text says) from {(cell, score): word}."""
    bad = [f"{s} in {c} ({words[c, s]})" for c, s in PARTS if words[c, s] != HELD]
    if bad:
        return KEEP, f"Not shown for: {', '.join(bad)}."
    return SWITCH, (f"As geometric means over streams, `both` has a smaller error than `ours` over all batches where nothing returns and the levels are clustered (N), and one at most {round(100 * (MARGIN - 1))} % larger in the "
                    "first two batches of exact returns, in C and in K.  This says nothing about keeping the gain over `pooled`, which is printed below.")
