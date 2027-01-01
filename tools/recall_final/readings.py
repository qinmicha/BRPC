"""The readings of v5.50 (docs/notes/v550_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by the ratio of a score, RMSE of theta, CRPS or processor seconds, paired by stream: geometric mean,
95 % interval of Student's t on the logarithms.  A group of cells is read by its mean, families with equal weight (tools/recall_pop/readings.py: pooled)."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Tuple

from tools.recall_noise.readings import BETTER, WORSE, ratio, word                      # noqa: F401
from tools.recall_pop.readings import LOSS, NAN, pooled, show

from .arms import GUARD, MINE, NEITHER, POP, RIVAL, SINGLE, SW

THETA, CRPS, TIME = "theta", "crps", "seconds"
OLD, NEW, SPREAD, HARD = ("Ac10", "Bc10", "Dc10"), ("Ac0", "Bc0", "Dc0"), ("Au0", "Bu0", "Du0", "Au10", "Bu10", "Du10"), ("Ah0", "Bh0")
FIXED, SHUFFLED = tuple(f"{f}r30" for f in "ABD"), tuple(f"{f}s30" for f in "ABD")
RET, FRESH, NEAR, ALSO = ("Dret", "Eret"), ("Dnew", "Enew"), ("Enear",), ("Ac10", "Bc10")
GROUPS: Dict[str, tuple] = {"alike, ten returns": (THETA, OLD), "alike, no returns": (THETA, NEW), "spread": (THETA, SPREAD), "two groups": (THETA, HARD), "fixed order": (THETA, FIXED), "shuffled order": (THETA, SHUFFLED),
                            "forecasts, products return": (CRPS, RET), "forecasts, all products new": (CRPS, FRESH), "forecasts, products close together": (CRPS, NEAR), "forecasts, A and B, ten returns": (CRPS, ALSO)}
SAME = 1.03                                               # the largest loss that is let pass against POP


class Need(NamedTuple):
    """Of MINE / rival in a score: of the mean of cells, or, each: of every cell, the ratio at most `most`, the upper end at most `upper` (None: below 1); of a mean, no cell's whole interval above LOSS."""
    score: str
    rival: str
    cells: tuple
    upper: float = None
    most: float = math.inf
    each: bool = False

    def holds(self, g: dict) -> bool:
        return math.isfinite(g["high"]) and g["ratio"] <= self.most and (g["high"] < 1.0 if self.upper is None else g["high"] <= self.upper)

    def limit(self) -> str:
        return (f"ratio at most {self.most:g}, " if math.isfinite(self.most) else "") + ("interval below 1" if self.upper is None else f"upper end at most {self.upper:g}")


CLAIMS: Tuple[tuple, ...] = ((f"a loss above 3 % against {POP} is excluded on the mean of each of the {len(GROUPS)} groups, in theta and in the forecasts", tuple(Need(s, POP, g, upper=SAME) for s, g in GROUPS.values())),
                             (f"it takes less processor time than {POP} on the mean of each group", tuple(Need(TIME, POP, g) for g in dict.fromkeys(g for _, g in GROUPS.values()))),
                             (f"the learned law does no harm where products are not alike: against {GUARD} a loss above 3 % is excluded on the mean where they are spread, and one above 5 % in each cell with two groups", (Need(THETA, GUARD, SPREAD, upper=1.03), Need(THETA, GUARD, HARD, upper=1.05, each=True))),
                             (f"the forecasts of the standard queue schedules: better than {RIVAL} with four products four times each and with 16 products once each, and in the latter a loss above 3 % against {SW} is excluded", (Need(CRPS, RIVAL, RET), Need(CRPS, RIVAL, FRESH), Need(CRPS, SW, FRESH, upper=1.03))),
                             (f"reuse: with ten returns it is better than {SINGLE}, by an estimated 5 % or more, and without returns a loss above 3 % is excluded", (Need(THETA, SINGLE, OLD, most=0.95), Need(THETA, SINGLE, NEW, upper=1.03))))
PAIRS = tuple(dict.fromkeys([(n.score, n.rival, n.cells) for _, needs in CLAIMS for n in needs] + [(CRPS, RIVAL, NEAR), (CRPS, RIVAL, ALSO), (THETA, GUARD, HARD)]))          # (score, rival, cells) whose means are read
CONTRASTS = ((NEITHER, POP), (MINE, NEITHER), (MINE, POP))          # the ratios whose fixed order is set against the shuffled one: the passages, the present label, both
called = lambda score, cells: next((k for k, v in GROUPS.items() if v == (score, cells)), ", ".join(cells))


def unmet(n: Need, table: Dict[tuple, dict], means: Dict[tuple, dict]) -> List[str]:
    """What keeps a need from being met.  table {(score, rival, cell): ratio}; means {(score, rival, cells): pooled}"""
    who, one = f"{MINE} / {n.rival}{'' if n.score == THETA else ', ' + n.score}", lambda c: table.get((n.score, n.rival, c), NAN)
    if n.each:
        return [f"{c}, {who} {show(one(c))}, needed: {n.limit()}" for c in n.cells if not n.holds(one(c))]
    g = means.get((n.score, n.rival, n.cells), NAN)
    return ([] if n.holds(g) else [f"mean of {', '.join(n.cells)}, {who} {show(g)}, needed: {n.limit()}"]) + [f"{c}, {who} {show(one(c))}, needed: not all of it above {LOSS:g}" for c in n.cells if not one(c)["low"] <= LOSS]


def claims(table, means) -> tuple:
    """([does each hold], text).  Each stands for itself."""
    bad = [[v for n in needs for v in unmet(n, table, means)] for _, needs in CLAIMS]
    held = [not v for v in bad]
    return held, f"{sum(held)} OF {len(CLAIMS)} CLAIMS SHOWN.  " + "  ".join(f"({i + 1}) {'SHOWN' if h else 'NOT SHOWN'}: {name}{'' if h else ' [' + '; '.join(b) + ']'}." for i, (h, b, (name, _)) in enumerate(zip(held, bad, CLAIMS)))


def order(logs: Dict[tuple, dict]) -> dict:
    """{(arm, rival): dict(between, fixed, shuffled)}.  between: the ratio in the fixed order over that in the shuffled one, paired by stream.  logs {(arm, rival): {cell: {stream: log ratio of the RMSE of theta}}}"""
    out = {}
    for p in CONTRASTS:
        v = logs.get(p, {})
        both = {a: {s: x - v[b][s] for s, x in v[a].items()} for a, b in zip(FIXED, SHUFFLED) if a in v and b in v and {*v[a]} == {*v[b]}}
        out[p] = dict(between=pooled(both, FIXED), fixed=pooled(v, FIXED), shuffled=pooled(v, SHUFFLED))
    return out


def depends(o: dict) -> tuple:
    """(are the passages shown to matter, is the present label; text).  By the contrast alone: lower end above 1."""
    a, b = (o[p]["between"] for p in CONTRASTS[:2])
    if not math.isfinite(a["low"]) or not math.isfinite(b["low"]):
        return None, None, "ORDER: NO READING, a cell is missing."
    shown = a["low"] > 1.0, b["low"] > 1.0
    line = lambda p, g: f"{p[0]} / {p[1]} {show(g)}"
    say = lambda yes, what: f"{'SHOWN' if yes else 'NOT SHOWN'}: {what}"
    return *shown, (f"ORDER, the ratio in the fixed order over that in the shuffled one.  {say(shown[0], 'the value of remembering passages, with the counts that go with them, depends on the order')}, {line(CONTRASTS[0], a)}.  "
                    f"{say(shown[1], 'the value of leaving the present label out of a change depends on the order')}, {line(CONTRASTS[1], b)}.  Both together, {line(CONTRASTS[2], o[CONTRASTS[2]]['between'])}.")


def kill(table, means, passages=None) -> tuple:
    """(may the method take the CRP's transitions, text); None: no reading.  passages: depends()[0]"""
    get = lambda s, g, rival=POP: means.get((s, rival, g), NAN)
    if any(not math.isfinite(get(n.score, n.cells, n.rival)["high"]) for _, needs in CLAIMS for n in needs if not n.each) or any(not math.isfinite(table.get((n.score, n.rival, c), NAN)["high"]) for _, needs in CLAIMS for n in needs for c in n.cells):
        return None, "KILL RULE: NO READING, a cell is missing."
    bad = [k for k, n in zip(GROUPS, CLAIMS[0][1]) if unmet(n, table, means)]
    lost = [k for k, (s, g) in GROUPS.items() if get(s, g)["low"] > 1.0]
    held, cells = claims(table, means)[0], []
    alone = []
    for k, n in zip(GROUPS, CLAIMS[0][1]):
        over = [c for c in n.cells if table[n.score, POP, c]["low"] > LOSS]
        if over and n.holds(get(n.score, n.cells)):
            cells += over
            alone += [f"{c} {show(table[n.score, POP, c])} ({k})" for c in over]
    out = f"KILL RULE, a loss above 3 % against {POP} not excluded in some group: "
    if bad:
        out += f"YES, in: {'; '.join(bad)}.  DECISION: the method stays {POP}.  " + (f"SW's transitions are better there: {'; '.join(k for k in bad if k in lost)}" + (", and their memory of passages is shown to matter in the fixed order" if passages and "fixed order" in bad and "fixed order" in lost else "") + ".  " if {*bad} & {*lost} else "")
        out += f"Shown worse in a single cell, while the mean of its group is within the limit: {'; '.join(alone)}.  " if alone else ""
        rest = [k for k in bad if k not in lost and not any(c in GROUPS[k][1] for c in cells)]
        out += f"Not shown worse, only not excluded: {'; '.join(rest)}." if rest else ""
    elif not held[1]:
        out += f"no.  But less time is not shown in every group.  DECISION: no reason to change, the method stays {POP}."
    else:
        out += f"no.  DECISION: the method may take the published transitions, {MINE}; SW's stay as an ablation."
    some = [k for k in lost if k not in bad]
    out += f"  Within the 3 % {POP} is better in: {'; '.join(f'{k} {show(get(*GROUPS[k]))}' for k in some)}; the paper says so." if some else ""
    rest = [str(i + 1) for i in (2, 3, 4) if not held[i]]
    return not bad and held[1], out.rstrip() + (f"  Not carried over to {MINE}: claim {', '.join(rest)}; shown for {POP} in earlier studies, not for it." if rest else "")


def weak(means) -> str:
    """v5.47's known loss, whatever its sign here."""
    g = means.get((CRPS, RIVAL, NEAR), NAN)
    return f"CLOSE PRODUCTS, no claim: in Enear, where products return too and BRPC forecast better than {POP} in v5.47, CRPS of {MINE} / {RIVAL} is {show(g)}: {word(g) if math.isfinite(g['high']) else 'NO READING'}."


def harm(table) -> str:
    """Every cell and score where the interval of MINE over another arm lies above 1; not the time."""
    mine = {k: g for k, g in table.items() if k[0] != TIME}
    bad = [f"{c} {s} / {b} {g['ratio']:.2f}" for (s, b, c), g in mine.items() if word(g) == WORSE]
    return f"HARM on ALL: {MINE} IS WORSE at {len(bad)} of {len(mine)} places" + (f": {'; '.join(bad)}" if bad else "") + ".  Single intervals, not adjusted for their number."
