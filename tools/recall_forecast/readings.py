"""The readings of v5.47 (docs/notes/v547_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by the ratio of their scores (CRPS, or the RMSE or width), paired by stream: geometric mean, 95 %
interval of Student's t on the logarithms; below 1 favours POP.  The claims are asked of the mean over D and E, each family with the same weight (tools/recall_pop/readings.py: pooled)."""
from __future__ import annotations

import math
from typing import Dict, List, Tuple

from tools.recall_noise.readings import WORSE, ratio, word                      # noqa: F401
from tools.recall_pop.readings import LOSS, NAN, Need, lost, pooled, show

RET, NEW = ("Dret", "Eret"), ("Dnew", "Enew")
STEPS: Tuple[tuple, ...] = (("where products return POP forecasts the response better than BRPC", Need("BRPC", RET, mean=True)),
                            ("where every product is new a loss above 3 % against SW is excluded", Need("SW", NEW, upper=1.03, mean=True)),
                            ("where every product is new POP forecasts the response better than BRPC", Need("BRPC", NEW, mean=True)))


def missed(k: int, table: Dict[tuple, dict], means: Dict[tuple, dict]) -> List[str]:
    """What keeps claim k from holding.  table {(cell, rival): ratio of POP / rival, CRPS, ALL}; means {(cells, rival): pooled}"""
    n = STEPS[k][1]
    g = means.get((n.cells, n.rival), NAN)
    return ([] if n.holds(g) else [f"mean of {', '.join(n.cells)} / {n.rival} {show(g)}, needed: {n.limit()}"]) + lost(n, table, LOSS)


def claims(table: Dict[tuple, dict], means: Dict[tuple, dict]) -> tuple:
    """(how many hold in the fixed order, text)"""
    bad = [missed(k, table, means) for k in range(len(STEPS))]
    k = next((i for i, v in enumerate(bad) if v), len(STEPS))
    name = lambda i: f"({i + 1}) {STEPS[i][0]}"
    if k == len(STEPS):
        return k, f"ALL {k} CLAIMS HOLD: " + "; ".join(map(name, range(k))) + "."
    rest = [f"({i + 1}) {'would hold' if not bad[i] else 'would fail'}" for i in range(k + 1, len(STEPS))]
    return k, f"{k} OF {len(STEPS)} CLAIMS HOLD" + (": " + "; ".join(map(name, range(k))) if k else "") + f".  The order ends at {name(k)}: {'; '.join(bad[k])}." + (f"  Not claimed after that: {', '.join(rest)}." if rest else "")


def kill(table: Dict[tuple, dict], means: Dict[tuple, dict]) -> tuple:
    """(is the claim of better forecasts withdrawn, text); None: a cell is missing"""
    if any(not math.isfinite(means.get((n.cells, n.rival), NAN)["high"]) for _, n in STEPS[:2]):
        return None, "KILL RULE: NO READING, a cell is missing."
    bad = [str(k + 1) for k in (0, 1) if missed(k, table, means)]
    return bool(bad), "KILL RULE, claims 1 and 2 must both hold: " + (f"claim {' and claim '.join(bad)} fails.  DECISION: the paper claims no better forecasts." if bad else "they do.  POP forecasts better than BRPC where products return, and a loss above 3 % against SW is excluded where all are new.")


def harm(table: Dict[tuple, dict]) -> str:
    """Every cell and group of batches where the interval of POP over another arm lies above 1.  table {(cell, place, rival): ratio}"""
    bad = [f"{c} {p} / {b} {g['ratio']:.2f}" for (c, p, b), g in table.items() if word(g) == WORSE]
    return f"HARM, CRPS: POP IS WORSE at {len(bad)} of {len(table)} places" + (f": {'; '.join(bad)}" if bad else "") + ".  Single intervals, not adjusted for their number."
