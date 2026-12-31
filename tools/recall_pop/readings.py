"""The readings of v5.46 (docs/notes/v546_spec.md, Readings, binding): functions of numbers, no files.  Two arms are compared by v5.36's ratio of their RMSE, paired by stream: geometric mean, 95 % interval of Student's t on the
logarithms; below 1 favours POP.
Claims 1 and 5 are asked of every cell.  Claims 2, 3, 4 are asked of the mean over their cells, families weighted equally (`pooled`), and a cell whose whole interval lies above LOSS makes them fail."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Tuple

import numpy as np
from scipy.stats import t as student

from tools.recall_noise.readings import BETTER, LEVEL, NOTHING, OPEN, WORSE, ratio, word          # noqa: F401


class Need(NamedTuple):
    """Of POP / rival: the ratio at most `most`, the upper end of its interval at most `upper` (None: below 1); in every one of cells, or, mean: of their mean, and no cell's whole interval above LOSS."""
    rival: str
    cells: tuple
    upper: float = None
    most: float = math.inf
    mean: bool = False

    def holds(self, g: dict) -> bool:
        return math.isfinite(g["high"]) and g["ratio"] <= self.most and (g["high"] < 1.0 if self.upper is None else g["high"] <= self.upper)

    def limit(self) -> str:
        return (f"ratio at most {self.most:g}, " if math.isfinite(self.most) else "") + ("interval below 1" if self.upper is None else f"upper end at most {self.upper:g}")


LOSS = 1.03                                               # a cell of claims 2 to 4 whose whole interval lies above it: a loss that the mean hides
NEW, OLD, UNIFORM, HARD = ("Ac0", "Bc0", "Dc0"), ("Ac10", "Bc10", "Dc10"), ("Au0", "Bu0", "Du0", "Au10", "Bu10", "Du10"), ("Ah0", "Bh0")
CHEAP = "`mix learned`, which takes 2 to 5 times less processor time"
STEPS: Tuple[tuple, ...] = (("where products are alike and nothing returns POP's RMSE is at least 7 % below SW's, its interval below 1, in every cell", (Need("SW", NEW, most=0.93),)),
                            ("where products are spread a loss above 3 % against SW is excluded on the mean", (Need("SW", UNIFORM, upper=1.03, mean=True),)),
                            (f"where alike products return a loss above 2 % against SW is excluded on the mean, and POP is better on the mean than {CHEAP}", (Need("SW", OLD, upper=1.02, mean=True), Need("mix learned", OLD, mean=True))),
                            (f"where products are alike and nothing returns a loss above 3 % against {CHEAP}, is excluded on the mean", (Need("mix learned", NEW, upper=1.03, mean=True),)),
                            ("where products form two groups a loss above 5 % against SW is excluded in every cell", (Need("SW", HARD, upper=1.05),)))
NAN = dict(ratio=math.nan, low=math.nan, high=math.nan, n=0, below=0, sd=math.nan)


def pooled(logs: Dict[str, Dict[str, float]], cells) -> dict:
    """The mean over cells, families weighted equally.  logs {cell: {stream: log(POP / rival)}}.  The cells of a family share their streams: a stream's mean over them is one value; the families are independent, so the variances of their
    means add up, with Welch's degrees of freedom."""
    if any(c not in logs for c in cells):
        return NAN
    means, parts, below, n = [], [], 0, 0
    for f in dict.fromkeys(c[0] for c in cells):
        mine = [logs[c] for c in cells if c[0] == f]
        if any(set(v) != set(mine[0]) for v in mine) or len(mine[0]) < 2:
            return NAN
        v = np.array([np.mean([m[s] for m in mine]) for s in mine[0]])
        if not np.isfinite(v).all():
            return NAN
        means.append(v.mean())
        parts.append((v.var(ddof=1) / len(v) / len({c[0] for c in cells}) ** 2, len(v) - 1))
        below, n = below + int((v < 0).sum()), n + len(v)
    m, total = float(np.mean(means)), sum(p for p, _ in parts)
    free = total ** 2 / sum(p ** 2 / d for p, d in parts) if total > 0 else sum(d for _, d in parts)
    half = float(student.ppf(1.0 - LEVEL / 2.0, free)) * math.sqrt(total)
    return dict(n=n, ratio=math.exp(m), low=math.exp(m - half), high=math.exp(m + half), below=below, sd=math.sqrt(total))


show = lambda g: f"{g['ratio']:.3f} [{g['low']:.3f}, {g['high']:.3f}]"


def lost(n: Need, table: Dict[tuple, dict], limit: float) -> List[str]:
    """The cells whose whole interval lies above limit, and those without an interval."""
    return [f"{c} / {n.rival} {show(g)}, needed: {'an interval' if not math.isfinite(g['low']) else f'not all of it above {limit:g}'}" for c in n.cells for g in [table.get((c, n.rival), NAN)] if not g["low"] <= limit]


def missed(step: int, table: Dict[tuple, dict], means: Dict[tuple, dict]) -> List[str]:
    """What keeps a claim from holding.  table {(cell, rival): ratio of POP / rival on ALL}; means {(step, rival): pooled}"""
    out = []
    for n in STEPS[step][1]:
        at = [("mean of " + ", ".join(n.cells), means.get((step, n.rival), NAN))] if n.mean else [(c, table.get((c, n.rival), NAN)) for c in n.cells]
        out += [f"{c} / {n.rival} {show(g)}, needed: {n.limit()}" for c, g in at if not n.holds(g)] + (lost(n, table, LOSS) if n.mean else [])
    return out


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
    """(K2, K3, text); None: a cell is missing or has no interval.  They do not wait for the order.  K3 asks for the mean of claim 5's cells, which claim 5 itself does not."""
    has = lambda k: all(math.isfinite(table.get((c, n.rival), NAN)["high"]) for n in STEPS[k][1] for c in n.cells)
    first = STEPS[0][1][0]
    k2 = all(not first.holds(table[c, first.rival]) for c in ("Ac0", "Bc0")) if has(0) else None
    why = [v for k, limit in ((1, LOSS), (4, STEPS[4][1][0].upper)) for n in STEPS[k][1] for g in [means.get((k, n.rival), NAN)]
           for v in ([] if n.holds(g) else [f"mean of {', '.join(n.cells)} / {n.rival} {show(g)}, needed: {n.limit()}"]) + lost(n, table, limit)]
    k3 = bool(why) if has(1) and has(4) and all(math.isfinite(means.get((k, "SW"), NAN)["high"]) for k in (1, 4)) else None
    say = lambda k: "NO READING" if k is None else "YES" if k else "no"
    return k2, k3, (f"KILL RULES.  K2, claim 1 fails in both A and B: {say(k2)}" + (".  DECISION: POP stays an option in the code and is not the paper's method" if k2 else "")
                    + f".  K3, a loss above 3 % (spread products) or 5 % (two groups) against SW is not excluded on the mean, or is shown in a cell: {say(k3)}" + (f".  DECISION: POP is dropped.  {'; '.join(why)}" if k3 else "") + ".")


def harm(table: Dict[tuple, dict]) -> str:
    """Every place where the interval of POP over another arm lies above 1; single intervals.  Our filters and the two of the paper's code are counted apart."""
    out = []
    for name, mine in (("SW and `mix learned`", {k: g for k, g in table.items() if not k[1].startswith("BRPC")}), ("BRPC and BRPC-pool", {k: g for k, g in table.items() if k[1].startswith("BRPC")})):
        w = {k: word(g) for k, g in mine.items()}
        count = lambda v: sum(x == v for x in w.values())
        where = "; ".join(f"{c} / {b} {mine[c, b]['ratio']:.2f}" for (c, b), x in w.items() if x == WORSE)
        out.append(f"against {name} " + (f"POP IS WORSE at {count(WORSE)} of {len(w)} places: {where}" if where else f"NO HARM IS SHOWN at any of {len(w)} places") + f" (better at {count(BETTER)}, undecided at {count(OPEN)}" + (f", no interval at {count(NOTHING)}" if count(NOTHING) else "") + ")")
    return f"HARM on ALL: {'; '.join(out)}.  Single intervals, not adjusted for their number."
