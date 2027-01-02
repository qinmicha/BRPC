"""The report of v5.55: tables and the words that docs/notes/v555_spec.md fixed before the runs.  Every ratio is of theta MAE, paired by stream: geometric mean over streams of the mean of log ratios over the cells named, with a 95 % t interval."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import numpy as np

from tools.recall_matched import scores
from tools.recall_noise.readings import ratio
from tools.recall_pop.pop import MOST

from . import arms as A
from . import brpc as B
from . import fail
from . import streams as S

ENT, POP, LIMIT = "-|own|mixed", "POP", 0.90
MATTERS, SMALL, NONE, HARMS, OPEN = "MATTERS", "SMALL", "NO GAIN OF 10 %", "WORSE", "open"
F = "vrft"
# what a row compares: (the arm with the better part, the arm without it); below 1 the part matters
FIRST = {"variance told": ("v|own", "-|own"), "no motion": ("m|own", "-|own"), "no reset": ("r|own", "-|own"), "no flat part": ("f|own", "-|own"), "true theta lent": ("t|own", "-|own"), "POP's restarts": ("-|POP", "-|route"), "handed in": ("-|route", "-|own")}
LAST = {"variance told": (F + "|POP", "rft|POP"), "no motion": ("vmrft|POP", F + "|POP"), "no reset": (F + "|POP", "vft|POP"), "no flat part": (F + "|POP", "vrt|POP"), "true theta lent": (F + "|POP", "vrf|POP"), "POP's restarts": (F + "|POP", F + "|route"), "handed in": (F + "|route", F + "|own")}
SIDE = {"all visits, not the last": "POP, last visit", "a learned variance, not the rule": "POP, rule", "its own changes, not BOCPD's": "POP, BOCPD"}
CAUSES = {"H1a, error of what is stored": ("true theta lent", None), "H1b, one visit against all": (None, "all visits, not the last"), "H2v, the variance rule": ("variance told", "a learned variance, not the rule"), "H2m, the motion": ("no motion", None), "H2r, the reset": ("no reset", None),
          "H2f, the flat part": ("no flat part", None), "H3, late or wrong restarts": ("POP's restarts", "its own changes, not BOCPD's"), "H3w, the way a restart comes": ("handed in", None)}
GROUPS = {f"{w}{n} rows": [f"{s}{n}" for s in v] for n in S.ROWS for w, v in {"": S.SCENES, "static, ": S.SCENES[:2], "dynamic, ": S.SCENES[2:]}.items()}


def read(out: Path, jobs: Iterable[str]) -> List[dict]:
    """Every record without its runs, with their errors."""
    got = []
    for n in jobs:
        r = json.loads((Path(out) / f"{n}.json").read_text())
        r["errors"], truth = A.errors(r), np.array(r["truth"])
        at = scores.places(r["segments"], r["kinds"])["EARLY"]
        r["lent"] = {k: [float(np.mean([v[i] for v in d if v[0] < len(at) and at[v[0]]] or [math.nan])) for i in (1, 2)] for k, d in r["family"]["own"]["lent"].items()}
        ends = [a + n - 1 for a, n, _ in r["segments"]]
        e = np.abs(np.array(r["runs"][POP]["theta"]) - truth)
        r["pop_ends"] = dict(end_mae=float(e[ends].mean()), end_mse=float((e[ends] ** 2).mean()), end_far=float((e[ends] > 0.3).mean()))
        r["found"] = {k: len(v["restarts"]) / max(len(r["segments"]) - 1, 1) for k, v in r["family"].items()}
        del r["runs"]
        got.append(r)
    if len({r["key"] for r in got}) != 1:
        fail("records of different code")
    return got


def logs(records: List[dict], a: str, b: str, cells: Sequence[str], place: str = "EARLY") -> np.ndarray:
    """[streams], the mean over the cells of log MAE(a) / MAE(b), for the streams that have both arms in all of them"""
    by: Dict[int, dict] = {}
    for r in records:
        if r["cell"] in cells and a in r["errors"] and b in r["errors"]:
            by.setdefault(r["seed"], {})[r["cell"]] = math.log(r["errors"][a][place] / r["errors"][b][place])
    return np.array([np.mean([*v.values()]) for v in by.values() if len(v) == len(cells)])


def over(v: np.ndarray) -> dict:
    """readings.ratio; one stream alone, in a trial, has an estimate and no interval"""
    g = ratio(np.exp(v), np.ones(len(v)))
    return dict(g, ratio=math.exp(v[0])) if len(v) == 1 else g


def shown(g: dict) -> str:
    return "-" if not g["n"] else f"{g['ratio']:.2f}" if g["n"] == 1 else f"{g['ratio']:.2f} [{g['low']:.2f}, {g['high']:.2f}]"


def word(g: dict) -> str:
    if g["n"] < 2:
        return OPEN
    return HARMS if g["low"] > 1.0 else (SMALL if g["high"] < 1.0 / LIMIT else NONE) if g["low"] > LIMIT else MATTERS if g["high"] < 1.0 and g["ratio"] <= LIMIT else OPEN


def verdict(readings: Sequence[tuple]) -> str:
    """The specification's rule for one hypothesis, [(which, interval, word)]"""
    yes, unsure = ([k for k, _, w in readings if w == v] for v in (MATTERS, OPEN))
    if yes and len(yes) == len(readings) and yes != ["from POP"]:
        return "SUPPORTED"
    if yes:
        return f"IN PART ({', '.join(yes)}{' only' if yes == ['from POP'] else ''}" + (f"; open: {', '.join(unsure)})" if unsure else ")")
    return "OPEN" if unsure else "REFUTED"


def form(pair: tuple, f: str = "mixed") -> tuple:
    return tuple(f"{a}|{f}" for a in pair)


def table(head: Sequence[str], rows: Iterable[Sequence[str]]) -> str:
    return "\n".join(["| " + " | ".join(r) + " |" for r in (head, ["---"] * len(head), *rows)])


def effects(records, cells) -> dict:
    """{hypothesis: [(which, interval, word)]}"""
    out = {}
    for h, (ours, theirs) in CAUSES.items():
        v = []
        if ours:
            v += [("first", over(logs(records, *form(FIRST[ours]), cells))), ("last", over(logs(records, *form(LAST[ours]), cells)))]
        if theirs:
            v.append(("from POP", over(logs(records, POP, SIDE[theirs], cells))))
        out[h] = [(k, g, word(g)) for k, g in v]
    return out


def text(records: List[dict]) -> str:
    why = [r for r in records if r["why"]]
    R = lambda a, b, cells, place="EARLY", of=None: over(logs(why if of is None else of, a, b, cells, place))
    out = ["# v5.55: why Entrance loses to POP, and where the order flips", "",
           f"Specification: docs/notes/v555_spec.md.  Key {records[0]['key'][:12]}, {sum(r['seconds'] for r in records) / 3600:.1f} processor hours." + ("  A TRIAL, no evidence." if records[0]["trial"] else ""),
           f"Ratios of theta MAE in the early revisit (first two batches of a return) unless said otherwise, paired by stream, 95 % intervals, one at a time and not adjusted for their number.  Part A: {len({r['seed'] for r in why})} streams a cell; the cells that only the map has: {len({r['seed'] for r in records if not r['why']})}.  No arm is a candidate method; v5.52's verdict stands.", ""]
    # ---- the hypotheses
    out += ["## The hypotheses", "", f"A number is the error with the better part over the error without it: below 1 the part matters.  {MATTERS}: interval below 1, estimate at most {LIMIT:.2f}.  {SMALL}: the whole interval between {LIMIT:.2f} and {1 / LIMIT:.2f}; a small gain may be there.  {NONE}: a gain of 10 % excluded, a loss is not.  {HARMS}: interval above 1, the switch makes it worse.  REFUTED: a gain of 10 % is excluded in every reading, no more.  First: switched alone in v5.52's Entrance; last: "
            "switched after all the others (told variance, no reset, no flat part, true theta, POP's restarts); from POP: taken away from POP.", "", "These words say what a switch changes.  At 20 rows v5.52 left Entrance / POP undecided, so there they do not explain an established loss.", ""]
    for group in GROUPS:
        gap = R(ENT, POP, GROUPS[group])
        rows = []
        for h, v in effects(why, GROUPS[group]).items():
            by = {k: f"{shown(g)} {w}" for k, g, w in v}
            rows.append([h, *(by.get(k, "no counterpart") for k in ("first", "last", "from POP")), verdict(v)])
        out += [f"**{group}**, Entrance / POP {shown(gap)}" + ("" if "," not in group else "  (beside, decides nothing)"), "", table(["cause", "first", "last", "from POP", "word"], rows), ""]
    # ---- how far it goes together
    chain = {"Entrance (v5.52)": ENT, "its own restarts, handed in": "-|route|mixed", "variance told": "v|own|mixed", "true theta lent": "t|own|mixed", "both": "vt|own|mixed", "both, no reset, no flat part": F + "|own|mixed", "POP's restarts": "-|POP|mixed", "POP's restarts, variance told": "v|POP|mixed",
             "its own restarts, handed in, variance told": "v|route|mixed", "its own restarts, handed in, all": F + "|route|mixed", "all but the true theta": "vrf|POP|mixed", "all": F + "|POP|mixed", "true changes": "-|true|mixed", "true changes, all": F + "|true|mixed", **{a: a for a in SIDE.values()}, "BRPC of v5.52, not tuned": "BRPC|own", B.TUNED: B.TUNED}
    G = ["4 rows", "static, 4 rows", "dynamic, 4 rows", "20 rows", "static, 20 rows", "dynamic, 20 rows"]
    out += ["## Every arm over POP", "", table(["arm", *G], [[k, *(shown(R(a, POP, GROUPS[g])) for g in G)] for k, a in chain.items()]), ""]
    out += ["The same by cell.", "", table(["arm", *S.CAUSES], [[k, *(f"{R(a, POP, [c])['ratio']:.2f}" for c in S.CAUSES)] for k, a in chain.items()]), ""]
    out += ["All batches, not the early revisit alone.", "", table(["arm", *G], [[k, *(shown(R(a, POP, GROUPS[g], "ALL")) for g in G)] for k, a in chain.items()]), "", "POP told BOCPD's restarts must leave its label at every one of them, the needless ones too; that is in its rows, most of all here.  A history can hold " + str(MOST) + " labels, and then opens no other.  Streams with such a history, `POP` and `POP, BOCPD`: "
            + "; ".join(f"{c} " + " and ".join(f"{sum(r['filters'][a]['most'] >= MOST for r in why if r['cell'] == c)}" for a in (POP, "POP, BOCPD")) + f" of {sum(r['cell'] == c for r in why)}" for c in S.CAUSES) + ".", ""]
    # ---- interactions
    o = lambda a: f"{a}|mixed"
    pairs = {"variance and true theta": (o("vt|own"), o("v|own"), o("t|own"), ENT), "variance and POP's restarts": (o("v|POP"), o("v|route"), o("-|POP"), o("-|route")), "true theta and the rest (told variance, no reset, no flat part)": (o(F + "|POP"), o("vrf|POP"), o("t|own"), ENT)}

    def inter(ab, a, b, base, cells):
        u, v = logs(why, ab, a, cells), logs(why, b, base, cells)
        return shown(over(u - v)) if len(u) == len(v) else "-"
    out += ["## Interactions", "", "Effect of the second switch once the first is on, over its effect alone: below 1 they help each other, above 1 they overlap.  Shares are not added up.  In the second line both effects start from Entrance's own restarts handed in.  In the third the first switch stands for POP's restarts and their handing in too.", "", table(["pair", *G[:1], *G[3:4]], [[k, *(inter(*v, GROUPS[g]) for g in (G[0], G[3]))] for k, v in pairs.items()]), ""]
    # ---- where the variance acts; the partner
    out += ["## Where the told variance acts, and the mixture's partner", "", table(["over Entrance", *G], [[k, *(shown(R(a, ENT, GROUPS[g])) for g in G)] for k, a in {"told where history is stored": "[store v, now -]|own|mixed", "told where the present segment is filtered": "[store -, now v]|own|mixed", "told in both": "v|own|mixed"}.items()]
                                                                                       + [[f"{k}: mixed over hard", *(shown(R(a + "|mixed", a + "|hard", GROUPS[g])) for g in G)] for k, a in {"Entrance": "-|own", "told variance": "v|own", "all": F + "|POP"}.items()]), ""]
    # ---- what is stored
    mean = lambda cell, f: float(np.nanmean([f(r) for r in why if r["cell"] == cell]))
    st = lambda where, k, x: lambda r: r["family"][where]["stored"][k][x]
    rows = []
    for name, where, k in (("Entrance", "own", ""), ("Entrance, true changes", "true", ""), ("variance told", "own", "v"), ("no motion", "own", "m"), ("no reset", "own", "r"), ("variance told, no reset", "own", "vr"), ("variance told, no reset, no motion, POP's restarts", "POP", "vmr")):
        rows += [[name, x, *(f"{mean(c, st(where, k, y)):.4f}" for c in S.CAUSES)] for x, y in (("MAE, every batch", "mae"), ("MAE, last batch", "end_mae"), ("mean square, last batch", "end_mse"), ("off by more than 0.3, last batch", "end_far"))]
    rows += [["POP's estimate at a true visit's end", x, *(f"{mean(c, lambda r: r['pop_ends'][y]):.4f}" for c in S.CAUSES)] for x, y in (("MAE", "end_mae"), ("mean square", "end_mse"), ("off by more than 0.3", "end_far"))]
    rows += [[f"lent in the early revisit, {n}", x, *(f"{mean(c, lambda r: r['lent'][k][i]):.4f}" for c in S.CAUSES)] for n, k in (("Entrance", "-"), ("variance told", "v"), ("true theta", "t")) for i, x in enumerate(("error of each theta lent, weighted", "distance of the mean loan from the present theta"))]
    out += ["## Error of what is stored, when it is stored", "", "Against the true theta of the batch that it is the estimate of.  Entrance stores the smoothed theta of every batch of a segment that ended; its rows are about its own segments, which BOCPD or POP ended, so they include batches after a true change that was met late or never; `true changes` is free of that.  POP stores no single number: its rows are its estimate, a mean over its histories, at the last batch of every true segment, which can be nearer to the truth than each label in it.", "", table(["what", "score", *S.CAUSES], rows), ""]
    out += ["Restarts per true change: " + ", ".join(f"{c} {mean(c, lambda r: r['found']['own']):.2f} (BOCPD) {mean(c, lambda r: r['found']['POP']):.2f} (POP)" for c in S.CAUSES) + ".", ""]
    # ---- against BRPC
    have = [r for r in records if B.TUNED in r["errors"]]
    plain = "BRPC|own"
    out += ["## Against BRPC, tuned and not tuned", "", "TUNED: `BRPC, tuned` alone, the paper's code with 16384 particles and a configuration chosen for each cell on other streams whose truth was used, for the early revisit.  NOT TUNED for a cell: `BRPC of v5.52` (1024 particles, fixed settings, the learner inside the entrance family), Entrance (v5.52's setting, one for all "
            "cells, chosen on its development streams), POP (v5.46's constants).  So the comparison with the tuned BRPC leans to BRPC, and that with v5.52's BRPC leans to the others.", ""]
    for place, name in (("EARLY", "Early revisit, what BRPC was tuned for"), ("ALL", "All batches, what it was not tuned for")):
        out += [f"{name}; {len({r['seed'] for r in have})} streams a cell.", "", table(["ratio", *G], [[k, *(shown(R(a, b, GROUPS[g], place, have)) for g in G)] for k, a, b in (("Entrance / BRPC, tuned", ENT, B.TUNED), ("Entrance / BRPC of v5.52", ENT, plain), ("POP / BRPC, tuned", POP, B.TUNED), ("POP / BRPC of v5.52", POP, plain), ("BRPC, tuned / BRPC of v5.52", B.TUNED, plain))]), "",
                table(["ratio", *S.CAUSES], [[k, *(shown(R(a, B.TUNED, [c], place, have)) for c in S.CAUSES)] for k, a in (("Entrance / BRPC, tuned", ENT), ("POP / BRPC, tuned", POP))]), ""]
    g = [R(ENT, b, GROUPS[f"{w}{n} rows"], "EARLY", have) for b in (B.TUNED,) for w in ("static, ", "dynamic, ") for n in S.ROWS]
    out += ["Entrance against the tuned BRPC in the early revisit: " + "; ".join(f"{w} {n} rows {'better' if v['high'] < 1.0 else 'worse' if v['low'] > 1.0 else 'undecided'}" for v, (w, n) in zip(g, [(w, n) for w in ("static", "dynamic") for n in S.ROWS])) + ".", ""]
    lost = [f"{r['cell']}_{r['seed']}" for r in have if r["filters"][B.TUNED]["broke"]]
    out += ["Configurations: " + ("; ".join(f"{c} {v}" for c, v in B.frozen().items()) if B.FROZEN.is_file() else "not frozen") + ".  Numerical breakdowns, scored with the last valid theta: " + (", ".join(lost) or "none") + ".", ""]
    # ---- the map
    out += ["## The map of the order", "", "Drift: how far a2 moves along a path; none, 0.8 to 1.6, 2 to 4 (v5.52), 5 to 6.5.  The word in a cell: whose interval is on its side of 1."]
    cell = {(d, n): c for c, (d, n) in S.MAP.items()}
    order = lambda g: "Entrance" if g["high"] < 1.0 else "POP" if g["low"] > 1.0 else "undecided"
    for place, name in (("EARLY", "early revisit, the main score"), ("ALL", "all batches")):
        out += ["", f"Entrance / POP, {name}.", "", table(["rows", *S.DRIFTS], [[str(n), *(f"{shown(g)} {order(g)}" for d in S.DRIFTS for g in [R(ENT, POP, [cell[d, n]], place, records)])] for n in S.MAP_ROWS])]
        won = {(n, d): order(R(ENT, POP, [cell[d, n]], place, records)) for n in S.MAP_ROWS for d in S.DRIFTS}
        at, rows, drifts = lambda k: f"{k[0]} rows, {k[1]}", list(S.MAP_ROWS), list(S.DRIFTS)
        near = lambda a, b: abs(rows.index(a[0]) - rows.index(b[0])) + abs(drifts.index(a[1]) - drifts.index(b[1])) == 1
        ours, theirs = ([k for k, w in won.items() if w == x] for x in ("Entrance", "POP"))
        flips = [(a, b) for a in ours for b in theirs if near(a, b)]
        alone = [a for a in ours if not any(a in f for f in flips)]
        out += ["", "The order flips between neighbours: " + ("; ".join(f"{at(a)} (Entrance) and {at(b)} (POP)" for a, b in flips) or "nowhere shown") + ".  Entrance's cells without a neighbour of POP's, no flip: " + ("; ".join(map(at, alone)) or "none") + f".  POP has {len(theirs)} of {len(won)} cells, {len(won) - len(ours) - len(theirs)} are undecided.  "
                f"Streams: {len({r['seed'] for r in why})} in the cells of part A, {len({r['seed'] for r in records if not r['why']})} in the others."]
        for a, label in ((ENT, "Entrance"), (POP, "POP")):
            out += ["", f"{label} / BRPC, {name}.", "", table(["rows", *S.DRIFTS], [[str(n), *(shown(R(a, "BRPC|own", [cell[d, n]], place, records)) for d in S.DRIFTS)] for n in S.MAP_ROWS])]
    out += ["", "BRPC in this section is v5.52's, not tuned."]
    return "\n".join(out) + "\n"
