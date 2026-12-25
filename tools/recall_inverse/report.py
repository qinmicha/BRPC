"""tables.md of v5.26 (docs/notes/v526_spec.md, its amendment wins): the readings first, the owner's question at the top, then the tables.  Text from the numbers of scores.py; nothing is decided here."""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import cross as CR
from . import scores as X
from .laws import FILE, FWD10, MODELS
from .networks import FWD, INV0, INV10, INVERSE, NAIVE
from .streams import PAPER, R4

NAMES = {INV0: "INV0 (trained without noise)", INV10: "INV10 (trained with noise 0.10)", FWD: "FWD (forward, adaptive noise)", FWD10: "FWD10 (forward, noise fixed at 0.10)", FILE: "A (the emulator in use)",
         NAIVE: "NAIVE (theta from one row, averaged)"}
ORDER = (*((m, how) for m in MODELS for how in ("alone", "free", "free grid")), (NAIVE, "alone"))
HOW = {"alone": "alone", "free": "free", "free grid": "free, on the grid"}
KEYS = {"rmse": "all batches", "rmse 10-25": "10-25 min"}
SUBSETS = {"judged": "5-25 min, not the first batch after a change", "all": "all batches", "after first": "not the first batch after a change", "5": "5 min", "10-25": "10-25 min", "30": "30 min"}
f3 = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:.3f}"
s3 = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:+.3f}"


def table(head: Sequence[str], rows: List[Sequence[str]]) -> List[str]:
    return ["", "| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows), ""]


def comparisons(res: Dict[str, dict], k: int) -> List[str]:
    """The table of a reading: PAPER, then R4; all batches, then 10-25 min; the comparisons that are the reading, then those beside it."""
    rows = []
    for part, r in res.items():
        for key, words in KEYS.items():
            for role in ("main", "beside"):
                for q in r["readings"][key][k][role]:
                    rows.append([part, words, f"{q['first']} against {q['second']}" + " (beside)" * (role == "beside"), s3(q["D"]), " ".join(map(s3, q["each"])), f3(q["sd_draws"]), f3(q["sd_runs"]) + f" ({q['runs']})",
                                 q["word"] + (f": {q['who']}" if q["who"] else "") + (f"; {X.on_grid(q)}" if q["grid"] else "")])
    return table(["stream", "batches", "comparison", "mean D, min", "D_1 .. D_5", "SD over the training draws", "SD over the runs (how many)", "word"], rows)


def of_reading(res: Dict[str, dict], k: int) -> List[str]:
    out = [f"### Reading {k}: {X.READINGS[k][0]}", ""]
    for part, r in res.items():
        role = "decides" if part == PAPER else "printed, decides nothing"
        out.append(f"- {part} ({role}): **{X.verdict(k, r['readings']['rmse'][k]['main'])}** Over 10-25 min only: {X.verdict(k, r['readings']['rmse 10-25'][k]['main'])}")
    if k == 3:
        out += ["- One batch alone with NAIVE, one number per row and their mean, against the forward model with the filter (NAIVE alone against FWD free): " + "; ".join(f"{part} {q['word']}" + f" ({q['who']} has the smaller error)" * bool(q["who"])
                                                                                                    for part, r in res.items() for q in r["readings"]["rmse"][3]["beside"]) + "."]
    return [*out, *comparisons(res, k)]


def main_table(part: str, r: dict, old: Optional[dict]) -> List[str]:
    cols = ("rmse", "rmse 5", "rmse 10-25", "rmse 30", *(f"rmse n {v}" for v in X.SINCE))
    bad = {m for m, _, _ in r["missed"]}
    rows = [[f"{NAMES[m]}, {HOW[how]}" + " *" * (how == "free" and m in bad), *(f3(r["values"][X.label((m, how))][c]) for c in cols)] for m, how in ORDER]
    out = [f"### {part}: RMSE of theta, minutes", "", "Mean over the runs, then over the training draws.", *table(["arm", "all batches", "5 min", "10-25 min", "30 min", *(f"batch {v} after a change" for v in X.SINCE)], rows)]
    if bad:
        out += [f"\\* grid, not read with particles, in the draws whose particles miss the grid's mean RMSE by more than {X.LIMIT} min: " + ", ".join(f"{m} draw {d} ({far:+.3f})" for m, d, far in r["missed"])
                + ". The grid's numbers of these draws are in the arm's mean.", ""]
    if old is None:
        return [*out, "The paper's methods: not looked for in a development run.", ""]
    found = old["rows"].get(part, {})
    if not found:
        return [*out, "The paper's methods: v5.22's stage 1 has no records on this stream yet.", ""]
    rows = [[f"{law}, with emulator A", len(runs), *(f3(float(np.mean([v[c] for v in runs.values()]))) for c in cols)] for law, runs in sorted(found.items(), key=lambda q: np.mean([v["rmse"] for v in q[1].values()]))]
    return [*out, "The paper's methods in v5.22's stage 1, all of them with emulator A and none of them a reading here:",
            *table(["method, configuration", "runs", "all batches", "5 min", "10-25 min", "30 min", *(f"batch {v} after a change" for v in X.SINCE)], rows)]


def uncertainty_table(part: str, r: dict) -> List[str]:
    u, out = r["uncertainty"], [f"### {part}: the central 90 % intervals", ""]
    arms = [(m, how) for m in MODELS for how in ("alone", "free grid", "free")]
    word = lambda v: "honest" if X.honest(v) else "too narrow" if v < X.HONEST[0] else "too wide"
    off = lambda m: [str(d) for b, d, _ in r["missed"] if b == m]
    rows = [[X.label(a) + (" (particles" + f"; off the grid in draw {', '.join(off(a[0]))}" * bool(off(a[0])) + ")") * (a[1] == "free"), f"{f3(u[X.label(a)]['judged']['cover'])} {word(u[X.label(a)]['judged']['cover'])}", *(f3(u[X.label(a)][s]["cover"]) for s in X.SUBSETS[1:]),
             f3(u[X.label(a)]["judged"]["width"]), f3(u[X.label(a)]["all"]["width"])] for a in arms]
    out += [f"Share of the batches whose interval holds the truth. Judged at 5-25 min without the first batch after a change: honest between {X.HONEST[0]} and {X.HONEST[1]}. At 30 min, the edge of the box, a central "
            "interval never holds the truth.", *table(["arm", *(SUBSETS[s] for s in X.SUBSETS), "width, judged batches, min", "width, all, min"], rows)]
    rows = [[X.label(a), *(f"{f3(u[X.label(a)][s]['log'])} ({f3(u[X.label(a)][s]['median'])})" for s in X.SUBSETS)] for a in arms if a[1] != "free"]
    return [*out, f"{part}, log score: mean (median) of the log density per minute at the truth, 1 % of it uniform; larger is better.", *table(["arm", *(SUBSETS[s] for s in X.SUBSETS)], rows)]


def grid_table(res: Dict[str, dict]) -> List[str]:
    rows = [[part, m, "-" if q["draw"] == 0 else q["draw"], s3(q["rmse"]), s3(q["first"]), f3(q["distance"]), "grid" if any((m, q["draw"]) == (a, d) for a, d, _ in r["missed"]) else "particles"]
            for part, r in res.items() for m in MODELS for q in r["reference"][m]]
    return table(["stream", "arm, free", "draw", "RMSE - the grid's (limit 0.02)", "the same, first batch after a change", "RMS distance of the trajectories", "read on"], rows)


def agreement(types: Dict[str, SimpleNamespace], cross: dict) -> List[str]:
    of = lambda v: " / ".join(f3(x) for x in v)
    rows = [[f"{m}, {part}", len(t.agree[m]), of(np.quantile(t.agree[m], (0.01, 0.05, 0.5)))] for part, t in types.items() for m in INVERSE]
    rows += [[f"{m}, simulator batches of {n} rows, out of fold", q["batches"], of(q["agree"][m]) if q["batches"] else "no fold has them"] for n, q in cross.items() for m in INVERSE]
    return table(["largest mean log ratio of a batch", "batches", "1 % / 5 % / 50 % points"], rows)


def cross_table(cross: dict) -> List[str]:
    out = []
    for n, q in cross.items():
        if not q["batches"]:
            out += [f"Batches of {n} rows of one level from one fold: none exists.", ""]
            continue
        rows = [[NAMES[m], *(f3(q["models"][m][k]) for k in (*map(str, X.LEVELS), "six", "10-25", "all 30", "cover", "log"))] if m != NAIVE else
                [NAMES[m], *(f3(q["models"][m][k]) for k in (*map(str, X.LEVELS), "six", "10-25", "all 30")), "-", "-"] for m in CR.MODELS]
        out += [f"Batches of {n} rows of one level, all from one fold ({q['batches']} batches over {CR.PARTITIONS} partitions), each batch alone: RMSE in minutes.",
                *table(["model", *(f"{v} min" for v in X.LEVELS), "these six", "10-25 min", "all 30 levels", "coverage at 5-25 min", "mean log score, the six"], rows)]
    return out


def noise(types: Dict[str, SimpleNamespace]) -> str:
    say = lambda v: f"mean s_t {np.sqrt(v).mean():.3f}, at its floor of 0.10 in {100 * np.mean(np.asarray(v) <= 0.01 + X.TINY):.0f} % of the batches"
    return "The noise scale that FWD and A read from each batch: " + "; ".join(f"{part}, {m}: {say(np.asarray(t.s2[m], float))}" for part, t in types.items() for m in (FWD, FILE)) + "."


def report(res: Dict[str, dict], types: Dict[str, SimpleNamespace], cross: dict, old: Optional[dict], info: Dict[str, object], times: Dict[str, float], development: bool) -> str:
    out = ["# v5.26: a network that returns theta directly, beside the emulator", ""]
    if development:
        out += ["**DEVELOPMENT RUN on artificial responses (A's own curve + 0.10 e): a check of the code, not the study. A is the true model here.**", ""]
    out += ["Exploratory and descriptive: nothing passes or fails, limits fixed before the run. The comparison is one of complete procedures: only FWD and A read their noise scale from the current batch; INV10 against FWD10 "
            "differs only in form. INV0 assumes that the plant is the simulator without noise, INV10 the noise 0.10, which is the old emulator's error on held-out simulator rows and not a noise measured at the plant. "
            "A historical exploratory evaluation with frozen models: no response of the plant trained a network, but the plant's inputs and levels were known to the designer and the pilots. Nobody is given a change point.", "",
            "An inverse network's ratio is trained at whole minutes; between them it is an interpolation learned by the network. Dividing a batch's sum by T_N is empirical tempering: rho is no estimate of a correlation. The plant's levels "
            "are whole minutes too, the values at which every network here was trained. Possible stronger inverse models, named and not built: Deep Sets on resampled batches of simulator rows; a mixture density integrated over "
            "whole-minute bins.", "",
            f"D = RMSE of the second arm minus RMSE of the first, paired by training draw and run: above 0 the first arm has the smaller error. Clear: |mean D| >= {X.RULE['clear']} min and at least four of the five training "
            f"draws of its sign; level: |mean D| <= {X.RULE['level']} min; otherwise unclear. {PAPER} is one physical stream in its order (runs = particle seeds), {R4} a redraw of the same rows (runs = streams). "
            f"Where the particles of an arm miss its grid filter by more than {X.LIMIT} min (mean RMSE) in a training draw, the comparisons of that arm in that draw are read on the grid filter for both arms and carry the words "
            "\"grid, not read with particles\".", "",
            "## The readings", ""]
    for k in X.READINGS:
        out += of_reading(res, k)
    out += ["## The arms", "", "alone: each batch by itself. free: our particle filter, told no change point; on the grid: the same model on 1,201 points, beside it for the limit, no arm of a reading.", ""]
    for part, r in res.items():
        out += main_table(part, r, old)
    out += ["## Uncertainty", ""]
    for part, r in res.items():
        out += uncertainty_table(part, r)
    out += ["## The particles against the grid", *grid_table(res), "## Reported without a role", "", noise(types), "", "How well the rows of a batch agree on one theta under an inverse network (a low value: on none):",
            *agreement(types, cross), "## Out of fold on the simulator's rows, made before any network met a stream", "", "rho (INV0 0.15, INV10 0) and the noise 0.10 are constants of the pilot; this table changes neither.", "",
            *cross_table(cross), "## Seconds", *table(list(times), [[f"{v:.0f}" for v in times.values()]]), "## Where this comes from", "", *(f"- {k}: {v}" for k, v in info.items()), ""]
    text = "\n".join(out)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text
