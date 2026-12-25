"""report.md of v5.24, stage 1: the outcome in the specification's words, every condition with its number and limit, the ratios with their intervals, the raw errors, the
costs.  Text from the numbers of readings.py; no reading is decided here."""
from __future__ import annotations

import math
from typing import Dict, List

import numpy as np

from . import arms as A
from .model import Likelihood
from .readings import POINTS, budgets, of
from .scores import WINDOWS, Cell, rmse

TITLES = dict(G="G. Gate: exact comparisons at d = 3 and in the factorised family, jump integrals at d = 5", S="S. Stop rule: first visits against a restart that is given the change points", M="M. Memory as prior at returns",
              N="N. Near-returns", U="U. No recurrence", P="P. Headline: the paper's code")
yn = lambda b: "yes" if b else "NO"
num = lambda v: f"{v:.0f}" if float(v).is_integer() and abs(v) >= 1 else f"{v:.3f}"


def table(head: List[str], rows: List[list]) -> List[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(v) for v in r) + " |" for r in rows), ""]


def conditions(r: dict) -> List[str]:
    return table(["condition", "value", "limit", "holds"], [[c["what"], num(c["value"]), c["limit"], yn(c["holds"])] for c in r["conditions"]])


HEAD = ["cell", "stay / jump points", "window", "ratio", "RMSE ratio [95 %]", "per-stream median", "better / worse of n", "worst stream", "note"]


def row(r: dict) -> list:
    return [r["cell"], r["points"], r["window"], f"{r['a']} / {r['b']}", f"{r['ratio']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]", f"{r['median']:.3f}", f"{r['better']} / {r['worse']} of {r['n']}",
            f"{r['worst']:.2f} ({r['worst_stream']})", r.get("what", "")]


def beside(items: List[dict]) -> List[str]:
    """Ratios as a table, sentences as a list."""
    ratios, words = [r for r in items if "ratio" in r], [r["what"] for r in items if "ratio" not in r]
    return (["Beside it, without a role:", ""] + table(HEAD, [row(r) for r in ratios]) if ratios else []) + [f"- {w}" for w in words] + [""] * bool(words)


def changes(items: List[dict]) -> List[str]:
    if not items:
        return []
    rows = [[v["cell"], v["window"], f"{v['a']} / {v['b']}", f"{v['change']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}]", v["n"]] for v in items]
    return ["Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):", ""] + table(
        ["cell", "window", "ratio", "change [95 %]", "streams"], rows)


def names(cell: str, arms) -> List[tuple]:
    """(shown, record) of the arms of a cell, an arm with two budgets at the larger one first."""
    out = []
    for a in arms:
        two = a in A.TWO and cell[1] == "5"
        out += [(f"{a} {POINTS[k]}" if two else a, of(a, k)) for k in (budgets(cell) if two else ("",))]
    return out


def noise(items: List[dict]) -> List[str]:
    """Amendment 2: the Monte Carlo share and the ratio without it."""
    share = lambda v: f"{v:.2f}"
    rows = [[v["cell"], v["points"], v["window"], *(share(v["share"][a]) for a in ("G0", "GM", "R2")), f"{v['ratio']:.3f}", f"{v['corrected']:.3f}"] for v in items]
    return ["## Monte Carlo share of the RMSE", "", "r = RMS difference of the two repetitions / sqrt 2 / RMSE; it adds r^2 of the squared error. Last column: GM / G0 x sqrt((1 - r_GM^2) / "
            "(1 - r_G0^2)), the ratio without it. This removes no systematic particle error; the readings use the scores of single runs.", ""] + table(
        ["cell", "stay / jump points", "window", "r G0", "r GM", "r R2", "GM / G0", "GM / G0 without it"], rows)


def errors(cells: Dict[str, Cell]) -> List[str]:
    """RMSE of every arm in every window."""
    out = ["## Raw errors: RMSE against the target", "", "W0 segment 1; W1 later first visits, W2 returns (first two batches); W3, W4 their batches 3 to 10; W5 all batches after segment 1. "
           "E: exact filter without change points, E restarts: with a restart at every change. At d = 5 the main budget, 16,384/2,048 stay/jump points, comes first. Family D: prior mean = "
           "the constant guess 1.5; family mean = the constant mean target of the family, estimated on seeds 9700-9711, knowledge no arm has.", ""]
    for name, c in cells.items():
        rows = []
        for shown, a in [x for x in names(name, (*c.constants, "E", *A.EVERY, *A.EXTRA)) if c.has(x[1])]:
            for what in ("mean", "restarts") if a == "E" else ("mean",):
                m = [c.mse(a, w, c.seeds, what) for w in WINDOWS]
                rows.append([shown + " restarts" * (what == "restarts"), *("-" if np.isnan(v).any() else f"{rmse(v):.4f}" for v in m)])
        out += [f"### {name}, {len(c.seeds)} streams", ""] + table(["arm", *WINDOWS], rows)
    return out


def storing(cells: Dict[str, Cell]) -> List[str]:
    out = ["## Storing diagnostics of GM", "", "Per stream, mean of the repetitions: clouds stored at the first batch of a segment / stored elsewhere / changes without a store at their first batch.", ""]
    rows = []
    for name, c in cells.items():
        for k0 in budgets(name) if c.has("GM") else ():
            per = {s: [np.mean([v[k] for v in c.rec[s][of("GM", k0)]["storing"]]) for k in ("at_changes", "elsewhere", "missed")] for s in c.seeds}
            rows.append([name, POINTS[k0], " / ".join(f"{v:.1f}" for v in np.mean(list(per.values()), 0)), "; ".join(f"{s}: " + "/".join(f"{v:g}" for v in q) for s, q in per.items())])
    return out + table(["cell", "stay / jump points", "mean", "streams"], rows)


def costs(cells: Dict[str, Cell]) -> List[str]:
    """C: calls per batch over the batches after segment 1, processor time per batch over the stream."""
    out = ["## C. Cost per arm and batch, counted apart", "",
           "Calls: means over the batches after segment 1. forward: simulator calls (one parameter vector, all rows); jacobian: calls that also return derivatives; rows and centres: the "
           "profile tables, possible because this simulator is additive; general: the forward calls that another simulator would need in their place; search: searches of the noise rule. "
           "Every arm is charged the whole jump sample it uses. Processor time is this machine's, the noise rule's search included and given apart.", ""]
    for name, c in cells.items():
        rows = []
        for shown, a in names(name, ("E", *A.EVERY, *A.EXTRA, *A.PAPER)):
            seeds = c.seeds_of(a)
            if not seeds:
                continue
            r = [c.rec[s][a] for s in seeds]
            batches = len(c.target[seeds[0]])
            ms = 1000 * np.mean([np.mean(v["seconds"]) for v in r]) / batches
            if a in A.PAPER:
                calls = ["-"] * len(Likelihood.COSTS)
                calls[0], calls[-1] = f"{np.mean([v['calls'] for v in r]):.0f}", f"{np.mean([v['search'] for v in r]):.0f}"
                own = np.nan
            elif a == "E":
                calls, own = ["-"] * len(Likelihood.COSTS), np.nan
            else:
                calls, own = [f"{v:.0f}" for v in np.mean([np.mean(v["cost"], 0) for v in r], 0)], 1000 * np.mean([v["search_seconds"] for v in r]) / batches
            rows.append([shown, *calls, f"{ms:.1f}", "-" if math.isnan(own) else f"{own:.1f}"])
        out += [f"### {name}", ""] + table(["arm", *Likelihood.COSTS, "ms", "of it search"], rows)
    return out


ABOUT_THE_PAPER = (
    "P1: noise 0.2; P2: our s_t of every batch; both with the published 1,024 particles. P3: P2 with 8,192 particles (Amendment 1). P4: P2 with "
    "16,384 particles (Amendment 2). PT, PT3, PT4: given the true changes, matched noise, 1,024, 8,192 and 16,384 particles. PH: matched noise, constant hazard 0.02.",
    "P3 is equal to X and B in particles, not in simulator evaluations: the paper's code asks for 24,576 parameter vectors per batch at 8,192 particles, repeats included, and in the B- arms for "
    "about 93,000; twice that in P4. This favours the paper. The evaluations counted in this run are in the tables below.",
    "Two readings of every configuration: theta as the paper's runner reports it, and the same clipped to the prior box, coordinate by coordinate (the published random walk is not bounded; our "
    "particles stay inside, so clipping would change nothing in our arms). P* is the lowest W5 RMSE over configurations 1 to 4, the constant hazard (PH) and both readings, chosen once per cell: a choice after the "
    "run, in the paper's favour. Because of it, \"clearly better\" also needs GM's interval below 1 against every one of them. "
    "The ratio against the best configuration with 1,024 particles is not to be quoted without the ratio against P*.",
    "In the runner's number a dropped expert's mass is missing until the next batch; the normalised mean stands beside it.",
    "Plain BRPC-E was not run: without a detector it gives BRPC-F's theta number for number at the same seed, and its rows are BRPC-F's.",
    "The arms with given boundaries are NOT an upper bound for the paper's detectors: after a restart from 1,024 prior points the effective sample size of the restart batch has median 1.02 and "
    "the cloud stays near one point; B- does better (0.536 against 0.705, S, 16 development streams) because it restarts repeatedly.",
    "The B- arms keep partial restart and refresh on; the paper's own synthetic suite switches them off (development: 0.532 off, 0.525 on in S; 0.601 and 0.583 in D: no difference beyond stream "
    "noise). A refresh rebuilds the discrepancy with the current batch's noise. The constants that differ between the paper and its code (random walk 0.08 or 0.1, kernel) moved the result within "
    "stream noise.",
    "The fixed support of the -F methods is 128 as asked for; the code caps it by the rows of an expert's first batch. The -E methods keep every row of their expert. Median and largest support in "
    "use are given.")


def headline(p: dict, cells: Dict[str, Cell]) -> List[str]:
    out = [f"- {v}" for v in ABOUT_THE_PAPER] + [""]
    say = lambda r: f"{r['ratio']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]"
    for name, v in p["cells"].items():
        star, pub, runs, seeds = v["star"], v["published"], A.paper_runs(name), cells[name].seeds[:A.PAPER_STREAMS]
        calls = lambda k: f"{np.mean([cells[name].rec[s][runs[k]]['calls'] for s in seeds]):,.0f}"
        out += [f"### {name}", ""]
        for k, b in zip(budgets(name), v["budgets"]):
            own, gm = next(r for r in b["borrowing"] if r["window"] == "W5"), np.mean([np.mean(cells[name].rec[s][of("GM", k)]["cost"], 0) for s in seeds], 0)
            out += [f"GM at {b['points']}: P* = {star['name']}, W5 RMSE {star['rmse']:.3f}. GM / P* {say(b['against_star'])}; beside it, GM / {pub['name']}, the best configuration with 1,024 "
                    f"particles ({pub['rmse']:.3f}): {say(b['against_published'])}. GM / P* {b['against_star']['ratio']:.3f} = tracking G0 / P* {b['tracking']['ratio']:.3f} x borrowing GM / G0 "
                    f"{own['ratio']:.3f}.", "", f"Simulator evaluations counted per batch after segment 1: P* {calls(star['configuration'])}, {pub['name']} {calls(pub['configuration'])}; GM "
                    f"{gm[0]:,.0f} forward calls and {gm[1]:,.0f} with derivatives, the other counters in section C.", ""]
        rows = [[k, "constant guess", *(f"{e[w]:.3f}" for w in ("W5", "W1", "W2") for _ in A.READINGS), *["-"] * 5] for k, e in v["constants"].items()]
        for k in A.PAPER:
            r = [cells[name].rec[s][runs[k]] for s in seeds]
            e = lambda f, w: f"{v['rmse'][f][k][w]:.3f}"
            rows.append([k + " (*)" * (k == star["configuration"]), "own run" if runs[k] == k else f"is {runs[k]}", *(e(f, w) for w in ("W5", "W1", "W2") for f in A.READINGS), e("normalised", "W5"),
                         f"{np.mean([np.mean(x['outside']) for x in r]):.3f}", f"{np.median(np.concatenate([x['support'] for x in r])):.0f} / {np.max([np.max(x['support']) for x in r]):.0f}",
                         f"{np.mean([np.sum(x['restarted']) for x in r]):.1f}", calls(k)])
        out += table(["configuration", "run", *(f"{w}{f}" for w in ("RMSE W5", "W1", "W2") for f in ("", " clipped")), "W5 normalised", "mass outside the box", "support, median / largest",
                      "restarts per stream", "evaluations per batch"], rows)
        out += ["Ratios against the clipped reading, which is never the worse one, of every configuration with a run of its own (report.json has both readings):", ""]
        shown = [r for b in v["budgets"] for r in [*(q for q in b["ratios"] if q["b"].endswith(" clipped") and runs[q["b"][:-8]] == q["b"][:-8]), *b["borrowing"], *b["constants"], b["normalised"]]]
        out += table(HEAD, [row(r) for r in shown])
    return out


def write(r: dict, cells: Dict[str, Cell], outcome: List[str], notes: List[str]) -> str:
    out = ["# v5.24, stage 1: particle filter with a guided jump part and stored regimes, several calibration parameters", "", *notes, "", "## Outcome", "", *(f"- {v}" for v in outcome), ""]
    out += table(["reading", "holds"], [[TITLES[k], "not read" if r[k] is None else yn(r[k]["holds"])] for k in TITLES])
    for k in TITLES:
        out += [f"## {TITLES[k]}", ""]
        if r[k] is None:
            out += ["Not read: the gate does not hold.", ""]
            continue
        if k in "SMNUP":
            out += ["At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.", ""]
        out += conditions(r[k]) + beside(r[k]["beside"]) + changes(r[k]["changes"])
        if k == "M":
            out += ["The three comparisons together, by cell: " + ", ".join(f"{c} {yn(v)}" for c, v in r[k]["cells"].items()) + ".", "",
                    "Control GS (at every batch the archive that GM had on another stream), returns; GM / GS separates true recurrence from shrinkage to the family's typical values:", ""]
            out += table(HEAD, [row(v) for c in r["GS"].values() for b in c["budgets"] for v in (b["own"], b["ratio"])]) + changes([v for c in r["GS"].values() for v in c["changes"]])
        if k == "P":
            out += headline(r[k], cells)
    if r["S"] is not None:
        out += noise(r["noise"]) + errors(cells) + storing(cells)
    return "\n".join(out + costs(cells)) + "\n"
