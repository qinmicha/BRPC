"""report.md of v5.27, one per stage: the outcome in the specification's words, every condition with its number and limit, the ratios with their intervals, the groups against the regimes, raw
errors, costs.  Text from the numbers of readings.py; nothing is decided here."""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from tools.recall_multi.model import Likelihood
from tools.recall_multi.report import conditions, table
from tools.recall_multi.scores import rmse

from .readings import marked, sj
from .scores import CLIPPED, RESPONSE, Cell

TITLES = {
    "G": "G. Gate: the particle filter against the exact one, d = 3", "N": "N. No harm where nothing is shared", "C": "C. The correction in the main cell: is theta's error lower?", "Y": "Y. The response in the main cell", "T": "T. The same as C against the generating theta",
    "F": "F. First visits of the main cell, where nothing can be recalled", "H": "H. SH instead of SJ?", "P": "P. Against the paper's code", "A module": "A. The correction also helps the paper's code",
    "A more": "A. Our advantage is more than the correction", "U": "U. Fifteen regimes that never return: C's rule", "UY": "U. The same, Y's limits for the response", "UF": "U. The same, F's limits by batch", "W": "W. Ambiguous regimes kept: C's rule",
    "WY": "W. The same, Y's limits for the response", "WT": "W. The same against the generating theta", "DC": "D. Family D: C's rule", "DY": "D. Family D: Y's limits for the response", "DP": "D. Family D: against the paper's code", "DA module": "D. The correction also helps the paper's code",
    "DA more": "D. Our advantage is more than the correction", "S25": "S. A quarter shared: no harm"}
HEAD = ["cell", "stay / jump points", "measure", "window", "ratio", "RMSE ratio [95 %]", "per-stream median", "better / worse of n", "worst stream"]
WINDOWS = ("W0", "W1", "W2", "W3", "W4", "W5")
interval = lambda r: f"{r['ratio']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]"


def row(r: dict) -> list:
    return [r["cell"], r.get("points", "-") if r["cell"][1] == "5" else "-", r["measure"], r["window"], f"{r['a']} / {r['b']}", interval(r), f"{r['median']:.3f}", f"{r['better']} / {r['worse']} of {r['n']}",
            f"{r['worst']:.2f} ({r['worst_stream']})"]


def ratios(items: List[dict]) -> List[str]:
    return ["Beside it, without a role:", ""] + table(HEAD, [row(r) for r in items]) if items else []


def one(title: str, r: dict) -> List[str]:
    verdict = lambda v: "holds" if v else "FAILS"
    head = [f"## {title}: " + (", ".join(f"{sj(f)} {verdict(v)}" for f, v in r["met"].items()) if "met" in r else verdict(r["holds"])), ""]
    order = [f"{v['arm']} {v['rmse']:.4f}" for v in r.get("ranking", [])]
    sized = [f"Size, by the intervals at both budgets: {'; '.join(f'{sj(f)} {v}' for f, v in r['size'].items())}.", ""] if r.get("size") else []
    return head + ([f"W5 RMSE of every configuration and reading: {'; '.join(order)}.", ""] if order else []) + sized + conditions(r) + ratios(r["beside"])


def splits(items: List[dict]) -> List[str]:
    """ln(PB / our arm) in both orders."""
    out = ["## Whose advantage: ln(RMSE ratio) from the paper's code to our arm, in both orders", "",
           "First order: filter, memory, correction. Second order: correction given to the paper's code first (its own restarts), then filter, then memory. A share is quoted as the range of the two. "
           "GM+SJ is split into all three whoever the candidate is; G0+SJ has no memory.", ""]
    rows = []
    for s in items:
        for k, (a, b) in s["parts"].items():
            f = lambda v: f"{v['a']} / {v['b']}: {v['log']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}]"
            rows.append([s["cell"], s["points"], s["end"], s["measure"], f"{s['whole']:.3f}", k, f(a), f(b), f"{100 * min(a['share'], b['share']):.0f}-{100 * max(a['share'], b['share']):.0f} %"])
    return out + table(["cell", "stay / jump points", "to", "measure", "whole", "part", "first order", "second order", "share"], rows)


def shares(items: List[dict]) -> List[str]:
    return ["## S. Gain against the shared part (no limit; it should fall from line to line)", ""] + table(["realised shared share", *HEAD], [[f"{r['realised']:.2f}", *row(r)] for r in items])


def grouped(items: List[dict]) -> List[str]:
    f = lambda v, form="{:.1f}": form.format(v) if v is not None else "-"
    rows = [[g["cell"], g["arm"], *(f(g[k]) for k in ("archived", "mixed", "regimes", "groups", "split", "merged")), f(g["rho"], "{:.2f}"), f(g["size"], "{:.0f}"), f(g.get("points"), "{:.2g}"),
             f(g.get("general"), "{:.2g}")] for g in items]
    return ["## The archive against the regimes", "", "Means over runs at the end of a stream (no arm sees the regimes' names): archived segments; of them with batches of two regimes; regimes seen; groups; "
            "regimes split over several groups; groups that hold several regimes; rho; cosines per input (median); the correction's own simulator work per batch in parameter vectors x rows, first with the "
            "additive tables, then for a simulator without them.", ""] + table(
        ["cell", "arm", "archived", "mixed", "regimes", "groups", "split", "merged", "rho", "cosines", "work, tables", "work, general"], rows)


def real(items: List[dict]) -> List[str]:
    f = lambda v, form: "-" if v is None else form.format(v)
    rows = [[c["cell"], f(c["share"], "{:.2f}"), f(c.get("total"), "{:.3f}"), f(c.get("drawn"), "{:.1f}"), f(c.get("moved"), "{:.2f}")] for c in items]
    return ["## The streams' own shares", "", "Of the regimes' discrepancies as the projection leaves them: the shared part of the mean square (one-way random effects), the whole; regimes drawn for one kept; "
            "median distance of a target from its generating theta (largest coordinate).", ""] + table(["cell", "shared share", "mean square", "drawn per regime", "moved"], rows)


def errors(cells: Dict[str, Cell]) -> List[str]:
    out = ["## Raw errors", "", "RMSE of theta against the projection: W0 segment 1; W1 later first visits, W2 returns (first two batches); W3, W4 their batches 3 to 10; W5 all batches after segment 1. "
           "Beside it W5 against the generating theta and the RMSE of the response forecast (batches 2-10 of a segment). x4: 16,384/2,048 stay/jump points, else 4,096/512.", ""]
    for name, c in cells.items():
        rows, seen = [], sorted({a for s in c.seeds for a in c.rec[s]}, key=lambda a: (a.startswith("P-"), a.endswith("x4"), a))
        for a in [*c.constants, *seen]:
            seeds = c.seeds if a in c.constants else c.seeds_of(a)
            for q in ("", CLIPPED) if a.startswith("P-") else ("",):
                m = ["-" if not all(c.windows[s][w].any() for s in seeds) else f"{rmse(c.error(a + q, w, seeds)):.4f}" for w in WINDOWS]
                g = f"{rmse(c.error(a + q, 'W5', seeds, 'generating')):.4f}" if c.generating else "-"
                y = f"{rmse(c.error(a, RESPONSE, seeds, 'response')):.4f}" if a not in c.constants and "response" in c.rec[seeds[0]][a] and not q else "-"
                rows.append([a + q, len(seeds), *m, g, y])
        out += [f"### {name}, {len(c.seeds)} streams", ""] + table(["arm", "streams", *WINDOWS, "W5, generating", "response"], rows)
    return out


def costs(cells: Dict[str, Cell]) -> List[str]:
    out = ["## Cost per arm and batch", "", "forward, jacobian, rows, centres, general, search: v5.24's counts, means over the batches after segment 1 (the correction's own work is in the table of the archive). "
           "The paper's code: its simulator calls. ms: processor time over the stream.", ""]
    for name, c in cells.items():
        rows = []
        for a in sorted({a for s in c.seeds for a in c.rec[s]}, key=lambda a: (a.startswith("P-"), a.endswith("x4"), a)):
            r = [c.rec[s][a] for s in c.seeds_of(a)]
            calls = ["-"] * len(Likelihood.COSTS)
            if "cost" in r[0]:
                calls = [f"{v:.0f}" for v in np.mean([np.mean(v["cost"], 0) for v in r], 0)]
            elif "calls" in r[0]:
                calls[0] = f"{np.mean([v['calls'] for v in r]):.0f}"
            rows.append([a, *calls, f"{1000 * np.mean([np.mean(v['seconds']) for v in r]) / len(c.target[c.seeds[0]]):.1f}"])
        out += [f"### {name}", ""] + table(["arm", *Likelihood.COSTS, "ms"], rows)
    return out


ABOUT = (
    "W5 counts two things that the correction lowers: the error shared by all regimes and, when a regime returns, the 1/G of its own part that b^ holds. Only V5U (no regime returns) and the first "
    "visits (F) tell the first from the second.",
    "The best paper configuration of a cell is chosen after the run, over seven configurations and both readings, in the paper's favour; therefore the interval has to lie below 1 against every one.",
    "The paper's code has no setting that carries a discrepancy over a restart of theta: a restart opens an expert with an empty one. BRPC-F, which has no detector, never drops it: P-BRPC-F-16384 is named beside the best one. The correction "
    "given to B-BRPC-F is therefore the only arm in which the paper's method borrows an error from earlier regimes.",
    "The three configurations with the published 1,024 particles are not to be quoted without the ratio against the best one.",
    "The main cell has the generator of the pilot: it can confirm the pilot, not widen it. Everything here is synthetic.")


# What development showed for N in V5_00: of studies resampled from so many streams, the parts in which each filter, and both, met it
KNOWN = dict(streams=16, G0=0.98, GM=0.46, both=0.45)
# The stream that decides it (seed 9700, smaller budget): W5 RMSE of GM+SJ and of GM in the two runs, the ratio over both; the ratio over the other fifteen streams
WORSE = dict(seed=9700, with_=(0.227, 0.224), without=(0.116, 0.187), ratio=1.45, rest=(1.01, 0.98, 1.04))
CHANGED = (
    "C, and with it U, W, D5 and the gain in the break cells: until then it also asked for a ratio <= 0.85. The variance argument expects 0.82-0.87 at first visits, so a point rule there is a coin flip "
    "(GM at one budget, 48 streams resampled from development: the old rule holds in 0.65, the new one in 0.83).",
    f"STOP: until then a miss of N by either filter ended the study; now only the candidate's does, and the other filter's verdict is read and printed beside it. N's conditions and limits are the same. "
    f"The reason: in studies resampled from {KNOWN['streams']} development streams of V5_00, G0 met N in {KNOWN['G0']:g}, GM in {KNOWN['GM']:g} and both in {KNOWN['both']:g}, because of one stream "
    f"(seed {WORSE['seed']}, smaller budget) that settles in another basin. GM alone does that there in one of two runs, but the correction is worse in both (W5 {WORSE['with_'][0]:.3f} and {WORSE['with_'][1]:.3f} "
    f"against {WORSE['without'][0]:.3f} and {WORSE['without'][1]:.3f}, ratio {WORSE['ratio']:.2f}); over the other streams GM+SJ / GM is {WORSE['rest'][0]:.2f} [{WORSE['rest'][1]:.2f}, {WORSE['rest'][2]:.2f}].")


def write(r: dict, cells: Dict[str, Cell], said: List[str], notes: List[str], stage: int) -> str:
    """The outcome comes with its marks (readings.outcome1, outcome2); everything below it gets them here."""
    head = [f"# v5.27, stage {stage}: the simulator's shared error, learned over regimes", ""] + notes + ["", "## Outcome", ""] + [f"- {s}" for s in said] + [""]
    head += ["## Changed after the development results were known and before any run of the study", ""] + [f"- {s}" for s in CHANGED] + [""]
    out, split = [], []
    for k, q in r["readings"].items():
        if "module" in q:
            out += one(TITLES[f"{k} module"], q["module"]) + one(TITLES[f"{k} more"], q["more"])
            split += q["splits"]
        elif "harmless" in q:
            out += one(f"{k}. No harm", q["harmless"]) + one(f"{k}. The gain survives", q["gain"])
        else:
            out += one(TITLES[k] + f", d = {5 if stage == 1 else 3}" * (k == "N"), q)
    out += splits(split) if split else []
    out += shares(r["shares"]) if "shares" in r else []
    b = r["beside"]
    if b["described"]:
        out += ["## The paper's code in the other cells (twelve streams, no limit)", ""] + table(HEAD, [row(v) for v in b["described"]])
    out += grouped(b["groups"]) + real(b["realised"]) + errors(cells) + costs(cells) + ["## To know", ""] + [f"- {s}" for s in ABOUT] + [""]
    return "\n".join(head + [marked(v, r["missed"]) for v in out])
