"""The readings of v5.48 (docs/notes/v548_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by the ratio of their RMSE of theta on ALL, paired by stream: geometric mean, 95 % interval of Student's
t on the logarithms.  Every claim is asked of a mean over the three families with equal weight (tools/recall_pop/readings.py: pooled), and fails too if a cell's whole interval lies above LOSS."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Tuple

from tools.recall_noise.readings import BETTER, WORSE, ratio, word                      # noqa: F401
from tools.recall_pop.readings import LOSS, NAN, pooled, show

NEW, OLD = ("Ac0", "Bc0", "Dc0"), ("Ac10", "Bc10", "Dc10")


class Need(NamedTuple):
    """Of arm / rival on the mean of cells: the ratio at most `most`, the upper end of its interval at most `upper` (None: below 1)."""
    arm: str
    rival: str
    cells: tuple
    upper: float = None
    most: float = math.inf

    def holds(self, g: dict) -> bool:
        return math.isfinite(g["high"]) and g["ratio"] <= self.most and (g["high"] < 1.0 if self.upper is None else g["high"] <= self.upper)

    def limit(self) -> str:
        return (f"ratio at most {self.most:g}, " if math.isfinite(self.most) else "") + ("interval below 1" if self.upper is None else f"upper end at most {self.upper:g}")


PLAIN, BORN = ("change-point", "CRP", "SW"), ("change-point + T", "CRP + T", "POP")
STEPS: Tuple[tuple, ...] = (("where nothing returns, births from the population law help in each of the three transition models", tuple(Need(b, a, NEW) for a, b in zip(PLAIN, BORN))),
                            ("with ten returns POP is better than change-point detection with the same births, by an estimated 5 % or more, and without returns a loss above 3 % against it is excluded", (Need("POP", "change-point + T", OLD, most=0.95), Need("POP", "change-point + T", NEW, upper=1.03))),
                            ("a loss above 3 % against the CRP with the same births is excluded, with and without returns", (Need("POP", "CRP + T", OLD, upper=1.03), Need("POP", "CRP + T", NEW, upper=1.03))))
MEAN = "on the mean over the three families"
PAIRS = tuple(dict.fromkeys([(n.arm, n.rival) for _, needs in STEPS for n in needs] + [("CRP + T", "change-point + T"), ("SW", "change-point"), ("CRP", "change-point"), ("SW", "CRP")]))
SAME = 0.97, 1.03                                         # an interval inside: the two are the same but for 3 %


def unmet(n: Need, table: Dict[tuple, dict], means: Dict[tuple, dict]) -> List[str]:
    """What keeps a need from being met.  table {(cell, arm, rival): ratio}; means {(cells, arm, rival): pooled}"""
    g, who = means.get((n.cells, n.arm, n.rival), NAN), f"{n.arm} / {n.rival}"
    return ([] if n.holds(g) else [f"mean of {', '.join(n.cells)}, {who} {show(g)}, needed: {n.limit()}"]) + [f"{c}, {who} {show(v)}, needed: not all of it above {LOSS:g}" for c in n.cells for v in [table.get((c, n.arm, n.rival), NAN)] if not v["low"] <= LOSS]


def size(means) -> str:
    """Claim 2 asks for an ESTIMATE of 5 %; the size itself is shown only by the whole interval."""
    n = STEPS[1][1][0]
    g = means.get((n.cells, n.arm, n.rival), NAN)
    return f"the gain of 5 % itself is {'shown' if g['high'] <= n.most else 'not shown, it is an estimate'}: {show(g)}"


def claims(table, means) -> tuple:
    """(how many hold in the fixed order, text)"""
    bad = [[v for n in needs for v in unmet(n, table, means)] for _, needs in STEPS]
    k = next((i for i, v in enumerate(bad) if v), len(STEPS))
    name = lambda i: f"({i + 1}) {STEPS[i][0]}" + (f" ({size(means)})" if i == 1 and k > 1 else "")
    if k == len(STEPS):
        return k, f"ALL {k} CLAIMS HOLD, {MEAN}: " + "; ".join(map(name, range(k))) + "."
    rest = [f"({i + 1}) {'would hold' if not bad[i] else 'is not shown either'}" for i in range(k + 1, len(STEPS))]
    return k, f"{k} OF {len(STEPS)} CLAIMS HOLD, {MEAN}" + (": " + "; ".join(map(name, range(k))) if k else "") + f".  The order ends, NOT SHOWN: {name(k)}: {'; '.join(bad[k])}." + (f"  Not claimed after that: {', '.join(rest)}." if rest else "")


def kill(table, means) -> tuple:
    """([K1, K2, K3], text); None: no reading.  They do not wait for the order.  A claim that fails is not shown; that the effect is absent does not follow."""
    get = lambda n: means.get((n.cells, n.arm, n.rival), NAN)
    if any(not math.isfinite(get(n)["high"]) for _, needs in STEPS for n in needs):
        return [None] * 3, "KILL RULES: NO READING, a cell is missing."
    helped = [n.arm for n in STEPS[0][1] if not unmet(n, table, means)]
    k1, k2, k3 = len(helped) < len(BORN), *(any(unmet(n, table, means) for n in STEPS[i][1]) for i in (1, 2))
    worse = any(get(n)["low"] > 1.0 for n in STEPS[2][1])
    third = ("the population law is dropped by K1, so nothing is chosen between two arms that have it" if not helped else "the CRP with population births takes the place of POP as the method.  What was shown of POP in claim 2 is not carried over to it: that needs a test of its own" if worse and "CRP + T" in helped
             else "POP is worse, but the population law is not shown to help in the CRP: the paper shows both and prefers neither" if worse else "the paper shows both and prefers neither")
    out = [f"K1, population births not shown to help in every transition model: {'YES, not shown in ' + ', '.join(a for a in BORN if a not in helped) + '.  DECISION: ' + ('the paper names the models in which it is shown, ' + ', '.join(helped) if helped else 'the population law is dropped') if k1 else 'no'}",
           f"K2, not shown that reuse adds to population births and costs at most 3 % without returns: {'YES.  DECISION: the paper does not claim that reuse adds to population births; that it adds nothing is not shown either' if k2 else 'no'}",
           f"K3, a loss above 3 % against the CRP with the same births not excluded: {'YES.  DECISION: ' + third if k3 else 'no'}"]
    return [k1, k2, k3], "KILL RULES.  " + ".  ".join(out) + "."


def transitions(table, means) -> tuple:
    """({group: (word, is the interval inside SAME)}, may it be said that the choice does not matter, text): POP against the CRP with the same births.  Better and the same within 3 % are two questions, both are always answered."""
    groups, rows = (("ten returns", OLD), ("no returns", NEW)), {}
    for name, g in groups:
        v = means.get((g, "POP", "CRP + T"), NAN)
        if not math.isfinite(v["high"]):
            return {}, None, "TRANSITIONS: NO READING, a cell is missing."
        rows[name] = word(v), SAME[0] <= v["low"] and v["high"] <= SAME[1], v
    apart = [f"{c} {show(v)}" for c in (*NEW, *OLD) for v in [table.get((c, "POP", "CRP + T"), NAN)] if not (v["low"] <= SAME[1] and v["high"] >= SAME[0])]
    free = all(r[1] for r in rows.values()) and not apart
    say = ("the choice among reusable transition models does not matter here, within 3 %" if free else "it may not be said that the choice among reusable transition models does not matter")
    return {k: r[:2] for k, r in rows.items()}, free, (f"TRANSITIONS, POP / CRP + T, {MEAN}.  " + ".  ".join(f"With {k}: {r[0]}, {'inside' if r[1] else 'not inside'} {SAME[0]:g} to {SAME[1]:g}, {show(r[2])}" for k, r in rows.items())
                                                       + (f".  Single cells with the whole interval outside that range: {'; '.join(apart)}" if apart else ".  No single cell lies wholly outside that range") + f".  So {say}" + ("" if rows["ten returns"][0] == BETTER else ", and no claim of a gain rests on SW's own transitions") + ".")


def harm(table) -> str:
    """Every cell where the interval of POP over another arm lies above 1.  table {(cell, rival): ratio}"""
    bad = [f"{c} / {b} {g['ratio']:.2f}" for (c, b), g in table.items() if word(g) == WORSE]
    return f"HARM on ALL: POP IS WORSE at {len(bad)} of {len(table)} places" + (f": {'; '.join(bad)}" if bad else "") + ".  Single intervals, not adjusted for their number."
