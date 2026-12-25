"""tables.md of v5.22: text from the numbers of scores.results; nothing is computed here but means that are shown.  Descriptive.  stage_report writes stages 1 and 2, report the full
design (stage 3, development alone).

THE WORDING RULES of the specification are built in: a table or a sentence about methods stays inside one emulator, one about emulators inside one method; the headline
streams stand side by side and are never averaged; the published numbers of the paper's Table 1 stand beside A alone; every sentence on an outcome names its stream and
component; the caveats that have to stay visible come before the tables.  What the second and third amendment allow to be said is in RULES: on PAPER and P20 the published
settings stand against ours, on R20, R4 and P4 the lowest configuration alone; MODE0 is "the paper's drifting mode" and nothing more; and no text says that the paper's methods have
to wait a batch before they restart.
THE FOURTH AMENDMENT.  An arm that is given the change points says so in its name, in every table (names, short: TOLD).  On R20, R4 and P4 only the lowest configuration with its own
detector stands beside ours (low); the others are in one table at the end (others).  In stages 1 and 2 the column Ac - A comes before any sentence (clipping), the verdicts are the rule's
(scores.judge, scores.overall), an overall one comes only with stage 2, and the text has no word on borrowing from the past: neither filter that ran there uses it.
A number of our particle filter that is not to be used (scores.withheld), and all that depends on it, is "-"; the section of the stream says so."""
from __future__ import annotations

import math
from typing import Optional, Sequence

import tools.compare_brpc_plantsim as C

from . import methods as M
from . import particles as PF
from . import scores as X
from . import streams as S
from .emulators import A, AC

table = C.md                                             # a Markdown table as one string
f = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:.3f}"
g = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:+.3f}"
SHOWN = {"rmse": "RMSE", "mae": "MAE", "first": "early MAE, first visits", "rev": "early MAE, revisits", "rmse 10-25": "RMSE at 10-25 min", "mae 10-25": "MAE at 10-25 min"}
TOLD = "told the change points"
CELL = {"published": "as published: detector, prior [3, 21], noise 0.05", "prior": "detector, prior [1, 30], noise 0.05", "prior fixed": "detector, prior [1, 30], noise 0.10",
        "prior matched": "detector, prior [1, 30], adaptive noise", "boundaries": f"{TOLD}, prior [3, 21], noise 0.05", "both": f"{TOLD}, prior [1, 30], noise 0.05",
        "fixed": f"{TOLD}, prior [1, 30], noise 0.10", "matched": f"matched: {TOLD}, prior [1, 30], adaptive noise"}
LAW = {"flat": f"ours, flat (no recall), {TOLD}", "veto": f"ours, veto (recall), {TOLD}", "constant": f"constant theta per segment (no recall), {TOLD}", "free": "ours, free",
       "free-q": "ours, free-q (three step sizes)"}
WHAT = {"PAPER": "the paper's own stream, 20 rows per batch, original order: one physical stream", "P20": "20 rows per batch, every level once", "R4": "4 rows per batch, levels come back",
        "R20": "secondary: 20 rows per batch, levels come back", "P4": "secondary: 4 rows per batch, every level once", "MODE0": "the paper's drifting mode, 20 rows per batch, original order: one physical stream"}
PART = {"whole": "whole gap, {M} - veto, both " + TOLD, "filter": "filter part, {M} - flat, both " + TOLD, "recall": "recall part, flat - veto, both " + TOLD}


def spread(s: dict, sign: bool = False) -> str:
    """mean (SD; smallest to largest) over ensembles."""
    h = g if sign else f
    return "-" if s is None or not math.isfinite(s["mean"]) else f"{h(s['mean'])} (SD {f(s['sd'])}; {h(s['min'])} to {h(s['max'])})"


def many(s, k: str = "mean", h=f) -> str:
    """One statistic over ensembles, "-" without ensembles."""
    return "-" if s is None else h(s[k])


def span(s, h=f) -> str:
    return "-" if s is None or not math.isfinite(s["mean"]) else f"{h(s['min'])} to {h(s['max'])}"


def ahead(s, k: str = "above") -> str:
    """In how many of the ensembles a difference is above (below) 0."""
    return "-" if s is None or not math.isfinite(s["mean"]) else f"{s[k]} of {s['n']}"


def has(arm: str, key: str) -> bool:
    return key != "rev" or arm in ("R4", "R20")


def names(law: str) -> str:
    m, _, c = law.partition(" ")
    if c in M.SETTINGS.get(m, {}):
        return f"{m}, detector, prior [1, 30]: {c}" + ", noise 0.05" * ("noise" not in c)
    return f"{m}, {CELL[c]}" if c in CELL else LAW.get(law) or law.replace(" @", ", alarms of ")


def short(law: str) -> str:
    """For the head of a column."""
    return (law if law in X.OURS or law in X.FREE else law.replace(" ", ", ", 1)) + f", {TOLD}" * X.told(law)


def pair(x: dict, e: bool, h=f) -> str:
    """A / mean of E; A alone where nothing ran with E."""
    return h(x["each"][A]) + f" / {many(x['E'], h=h)}" * e


def head(five: Sequence[str]) -> list:
    return ["A", "Ac", *([f"E, mean of {len(five)}", "E, SD", "E, range"] if five else [])]


def values(x: dict, five: Sequence[str], h=f) -> list:
    """A contrast in the columns of head; "-" where it did not run."""
    e = x["E"]
    return [h(x["each"].get(A)), h(x["each"].get(AC)), *([many(e, h=h), many(e, "sd"), span(e, h)] if five else [])]


# ------------------------------------------------------------------------------------------------------------ before the tables
def warning(dev: bool) -> list:
    return ["**DEVELOPMENT RUN: networks and responses, or the responses alone, are artificial. Nothing here is about the plant or about v5.21's ensembles.**", ""] * dev


def caveats(book: dict, ens: Sequence[str], five: Sequence[str], counted: int, dev: bool, stage: int) -> list:
    """What has to stay visible (module text), with A's own numbers on the paper's stream."""
    t, full, runs = C.PAPER_TABLE1["Sudden(5)"], stage == 3, max((len(w["free"][A]) for a, w in book.items() if a in S.ONCE), default=0)
    L = ["Descriptive, no pass or fail. The question is how emulator and filter act together on historical observations: the rows were used many times" + " and E was chosen after "
         "looking at them" * bool(ens) + ", so every number is optimistic and nothing here is a confirmation.", "",
         "- Read methods against each other only inside one emulator, emulators only inside one method." + " Ours with E is not to be set against published numbers as a comparison of "
         "methods." * bool(ens)]
    if ens:
        L.append(f"- E is {len(ens)} emulators, each the mean of five networks, scored one by one; E's columns give mean, SD and range over them." + (
            f" Cells other than the endpoints have {len(five)} of them ({', '.join(five)}); contrasts between an endpoint and such a cell are made on these." if full else
            f" They are {', '.join(five)} of v5.21's twenty."))
    L += ["- Ac is A with theta clipped to [1, 30] min as E does it (sensitivity). For our filters, which stay inside, it is A.",
          f"- Ours, {'flat, veto, free and free-q' if full else 'free and free-q'}, is a particle filter: {PF.M:,} particles, of which every step redraws {100 * PF.SHARE:.0f} % with importance "
          f"weights; {runs} particle seeds on PAPER and MODE0, paired with those of the paper's methods, one on every redraw, the same under every emulator. The same model on a grid of 1,201 "
          f"points stands in a table of its own, a numerical reference that no {'gap, step or outcome' if full else 'difference or verdict'} uses. Where the two RMSE differ by more than "
          f"{X.LIMIT} min, the particle filter's number is not used (\"-\").",
          "- RMSE is that of a run, then the mean over runs, everywhere.",
          "- B-E, C-E and RRA are the authors' published code. Its runner takes the mass of a new expert from the existing experts' predictive likelihoods, the paper's Eq. 30 from the new "
          "expert's own: the results hold for that code.",
          f"- {'P20, R4, R20 and P4' if full else 'P20 and R4'} are redraws of the 1,200 rows of PAPER, not new data; PAPER is one stream, whatever the number of particle seeds."]
    if S.PAPER in book:
        import numpy as np
        for m in M.METHODS:
            v = [x["rmse"] for x in book[S.PAPER][f"{m} published"][A].values()]
            L.append(f"- {m} as published on PAPER, with A: RMSE mean {f(float(np.mean(v)))}, median {f(float(np.median(v)))} over {len(v)} particle seeds; Table 1 of the paper: {f(t[m])}."
                     + ({"RRA": " **RRA's Table 1 mean is not reproduced.**", "B-E": " B-E's is reproduced only in the median."}.get(m, "")
                        + " (Over ten seeds, stage 1.)" * (stage == 2 and m in ("RRA", "B-E"))) * (not dev))
    L += [f"- {C.MASSNOTE}", f"- Values of A's runs that s13 holds too and that were compared one by one, all equal: {counted:,}.", ""]
    return L


RULES = [
    "Nobody is told a change here. free: one particle filter over the whole stream, no segment, no history. free-q: three of them with q = 0.05, 0.4833 and 2.0 min per batch, averaged with "
    "weights from all their past one-step evidences; the noise scale is set from the responses, so that evidence is a pseudo-likelihood score and free-q an adaptive weighting by it.",
    "These arms were chosen after an independent review had looked at the historical rows, with their approximate result known: they describe, they do not confirm.",
    "The paper's methods run with their own detectors. They can restart in the batch that raises the alarm, and then estimate it from the prior and this batch alone; the tables of the change "
    "batches show when they did. The code's hazard is 1 / (lambda + run length in rows), lambda = 200 as published; \"constant hazard 0.02\" is 0.02 for every batch.",
    "\"Lowest\" is the configuration with the lowest RMSE of ALL that ran on the stream with their own detector, of B-E, C-E and RRA together. It is chosen on the scored rows, so it favours the "
    "paper's methods.",
    "On PAPER and P20 the published settings are the paper's own design and the comparison is direct. On R20, R4 and P4 the published detector is outside its design: there only the lowest "
    "configuration is set against ours, and the others are in one table at the end."]
NO_EVIDENCE = "No number of this part is evidence for recall: free and free-q use no history."


# ------------------------------------------------------------------------------------------------------------ no change point given
def column(v: dict, who: str):
    """A contrast under A or Ac, or its mean over the ensembles; nan where it did not run."""
    return (v["E"] or {}).get("mean", math.nan) if who == "E" else v["each"].get(who, math.nan)


def unusable(q: dict, arm: str) -> list:
    return [f"**{arm}: our particle filter is more than {X.LIMIT} min from the grid and is not used: " + "; ".join(f"{names(w)} under {e} ({g(d)})" for w, e, d in q["withheld"]) + ".**", ""] if q["withheld"] else []


def low(q: dict) -> list:
    """The configurations that are the lowest of theirs under A, Ac or E."""
    return list(dict.fromkeys(v["all"] for v in q["nobody"]["best"].values()))


def beside(q: dict, arm: str) -> list:
    """The laws with their own detectors that stand beside ours (module text)."""
    return [w for w in X.unaided() if w in q["nobody"]["values"] and (arm in X.DIRECT or w in low(q))]


def lowest(q: dict) -> str:
    b = q["nobody"]["best"]
    return f"Lowest under A: {names(b[A]['all'])}; under Ac: {names(b[AC]['all'])}" + (f"; under E: {names(b['E']['all'])}" if "E" in b else "") + "."


def emulator(who: str, five: Sequence[str]) -> str:
    return f"E, mean of the {len(five)} ensembles" if who == "E" else f"emulator {who}"


def said(q: dict, arm: str, five: Sequence[str]) -> list:
    """Two sentences per stream, for A and for E (module text)."""
    n, L = q["nobody"], []
    for who in (A, "E"):
        val = lambda law: column(n["values"][law]["rmse"], who)
        top = n["best"][who]["all"]
        L.append(f"- {arm}, {emulator(who, five)}: ours, free {f(val('free'))}, free-q {f(val('free-q'))}. " + (
            "The paper's methods " + ", ".join(f"{t} " + ", ".join(f"{m} {f(val(f'{m} {c}'))}" for m in M.METHODS) for t, c in (("as published:", "published"), ("with prior [1, 30]:", "prior"))) + ". "
            if arm in X.DIRECT else "") + f"Lowest of their {n['best'][who]['of']} configurations: {names(top)}, {f(val(top))}, that is {g(column(n['against']['free'][top]['rmse'], who))} against free and "
            f"{g(column(n['against']['free-q'][top]['rmse'], who))} against free-q.")
    return L


def minus_table(n: dict, lines: Sequence[tuple], five: Sequence[str]) -> str:
    """Theirs minus ours, from scores.nobody.  lines: (what the row is called, ours, {"A", "Ac", "E": the law of theirs in that column})."""
    rows = []
    for name, ours, law in lines:
        x, one = {who: n["against"][ours][w]["rmse"] for who, w in law.items()}, n["paired"][ours][law[A]][A]
        rows.append([name, ours, g(x[A]["each"].get(A)), f(one["errors"]), f"{one['side']} of {one['runs']}" if math.isfinite(one["D"]) else "-", g(x[AC]["each"].get(AC)),
                     *([spread(x["E"]["E"], True), ahead(x["E"]["E"])] if five else [])])
    return table(["configuration", "minus", "A", "A: two standard errors", "A: runs on that side", "Ac", *(["E, mean (SD; range)", "ensembles above 0"] if five else [])], rows)


def free_tables(q: dict, arm: str, five: Sequence[str], more: dict) -> list:
    n, L, own, direct = q["nobody"], [], beside(q, arm), arm in X.DIRECT
    v, true, both = n["values"], more["true"][arm], " / mean of E" * bool(five)
    L += [f"### {arm}, no change point given: RMSE inside one emulator (minutes; read down a column)", "", *unusable(q, arm)]
    L += [table(["method", *head(five)], [[names(w), *values(v[w]["rmse"], five)] for w in (*X.FREE, *own)]), ""]
    who = [A, AC, *(["E"] if five else [])]
    lines = [row for ours in X.FREE for row in [*((names(w), ours, dict.fromkeys(who, w)) for w in own if direct and w in X.laws(M.OWN)),
                                                ("**lowest configuration of each column**", ours, {k: n["best"][k]["all"] for k in who})]]
    L += [f"### {arm}, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)", "", f"Paired by stream and particle seed. {lowest(q)}"
          + " The published detector is outside its design on this stream, so nothing but the lowest is set against ours." * (not direct), "",
          minus_table(n, lines, five), ""]
    if n["known"]:
        t = {"free - flat": f"free - flat, the latter {TOLD}: what these are worth to ours", "free-q - free": "free-q - free"}
        L += [table(["ours minus ours", *head(five), *(["ensembles above 0"] if five else [])], [[t[k], *values(x["rmse"], five, g), *([ahead(x["rmse"]["E"])] if five else [])] for k, x in n["known"].items()]), ""]
    top = n["best"][A]
    L += [f"### {arm}, {'every configuration' if direct else 'the lowest configuration'} with its own detector, under A", "",
          f"Alarms that renew theta, per run after the first batch; there are {true} true changes. * the lowest of the method, ** the lowest of all.", "",
          table(["configuration", "RMSE", "MAE", "RMSE against the projected target", "alarms per run"], [
              [names(w) + (" **" if w == top["all"] else " *" if w in [top[m] for m in M.METHODS] else ""), *(f(v[w][k]["each"][A]) for k in ("rmse", "mae", "projected rmse")), f"{more['alarms'][arm][w][A]:.1f}"]
              for w in own if A in more["alarms"][arm][w]]), ""]
    L += [f"### {arm}, by batch since the change, no change point given (RMSE, A{both})", "", "Start: the stream's first segment, before any change.", "",
          table(["method", "start", "first", "second", "third", "fourth and later"], [[names(w), *(pair(v[w][f"rmse n {s}"], bool(five)) for s in X.SINCE)] for w in (*X.FREE, *own)]), ""]
    rows = [[names(w), e, *(c for k in M.CASES for x in [z[k]] for c in (f"{100 * x['share']:.0f}", f(x["rmse"])))] for w in own for e, z in more["cases"][arm][w].items() if e != AC]
    one = v["free"]["rmse n 1"]
    L += [f"### {arm}, the change batch: did the method restart theta in it, later in the segment, or never?", "",
          "Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs" + ", E over all its ensembles" * bool(five) + ". A renewal of the discrepancy alone is no "
          f"restart of theta. For comparison, RMSE of the change batch of free: {f(one['each'][A])} under A" + f", {many(one['E'])} under E" * bool(five) + ".", "",
          table(["configuration", "emulator", *(c for k in M.CASES for c in (f"{k}, %", f"{k}, RMSE"))], rows), ""]
    return L


def drift_tables(q: dict, five: Sequence[str], more: dict) -> list:
    arm, t, own = S.DRIFT, C.PAPER_TABLE1["Drifting"], X.laws(M.DRIFTING)
    v, L = q["values"], [f"## {S.DRIFT}: {WHAT[S.DRIFT]}", "", "Theta moves with every row; the truth of a batch is the mean theta of its rows, as in the paper's runner. It has no segments and no visits, and "
                         "enters no verdict.", ""]
    for who in X.whose(five):
        val = lambda law: column(v[law]["rmse"], who)
        L += [f"- {arm}, {emulator(who, five)}: ours, free {f(val('free'))}, free-q {f(val('free-q'))}. The paper's methods " + ", ".join(
            f"{s} " + ", ".join(f"{m} {f(val(f'{m} {c}'))}" for m in M.METHODS) for s, c in (("as published:", "published"), ("with prior [1, 30]:", "prior"))) + "."
            + (f" Table 1 of the paper, Drifting: {', '.join(f'{m} {f(t[m])}' for m in M.METHODS)}." if who == A else "")] * (who != AC)
    L += ["", *unusable(q, arm)]
    for k in ("rmse", "mae", "bias"):
        L += [f"**{arm}, {dict(SHOWN, bias='bias (estimate - truth)')[k]}**", "", table(["method", *head(five)], [
            [names(w), *values(v[w][k], five, g if k == "bias" else f)] for w in (*X.FREE, *own)]), ""]
    rows = [[names(w), ours, *values(x, five, g), *([ahead(x["E"])] if five else [])] for ours in X.FREE for w in own for x in [q["against"][ours][w]["rmse"]]]
    rows += [["free-q - free", "ours", *values(x, five, g), *([ahead(x["E"])] if five else [])] for x in [q["known"]["free-q - free"]["rmse"]]]
    L += [f"### {arm}, theirs minus ours (RMSE; above 0: ours has the smaller error)", "", "Paired by particle seed.", "",
          table(["configuration", "minus", *head(five), *(["ensembles above 0"] if five else [])], rows), ""]
    return L + against_grid(q, arm, more) + outside(arm, own, more["mass"])


def against_grid(q: dict, arm: str, more: dict) -> list:
    """The numerical reference, and what free-q weighted."""
    rows, e = [], False
    for w, t in q["reference"].items():
        x, one = t["rmse"], t.get("rmse n 1")
        rows.append([names(w), A, f(x["grid"]["each"][A] + x["difference"]["each"][A]), f(x["grid"]["each"][A]), g(x["difference"]["each"][A]), f(t["distance"]["each"][A]), g(one["difference"]["each"][A]) if one else "-"])
        if x["grid"]["E"]:
            e = True
            rows.append([names(w), "E", f(x["grid"]["E"]["mean"] + x["difference"]["E"]["mean"]), f(x["grid"]["E"]["mean"]), *(f"{h(z['mean'])} ({h(z['min'])} to {h(z['max'])})" if z else "-" for z, h in (
                (x["difference"]["E"], g), (t["distance"]["E"], f), (one["difference"]["E"] if one else None, g)))])
    L = [f"### {arm}, numerical reference: our particle filter against the grid", "",
         f"The same model, segments, emulator and noise. RMSE of both and their difference (limit {X.LIMIT} min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the "
         "RMSE of the first batch after a change." + " E: mean (range) over its ensembles." * e + " The grid is one-dimensional and no arm of the study.", "",
         table(["ours", "emulator", "particles", "grid", "difference", "distance of the trajectories", "first batch after a change: difference"], rows), ""]
    s = more["shares"][arm]
    return L + ["Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: " + "; ".join(
        f"{e} " + ", ".join(f"{a:.2f} / {b:.2f}" for a, b in zip(s["weights"][e], s["weights grid"][e])) for e in s["weights"]) + ".", ""]


def projected(v: dict, laws: Sequence[str], arm: str, ens: Sequence[str], targets: dict) -> list:
    """Every estimate against the projected target of the emulator under test.  v {law: {key: contrast}}."""
    es, keys = [targets[e] for e in ens], [k for k in ("rmse", "mae", "first", "rev") if has(arm, k)]
    rows = [["A, Ac", *(f"{targets[A][str(L)]:.2f}" for L in X.LEVELS)]]
    if es:
        rows.append([f"E, mean of {len(ens)} (range)", *(f"{sum(x) / len(x):.2f} ({min(x):.2f} to {max(x):.2f})" for L in X.LEVELS for x in [[e[str(L)] for e in es]])])
    return [f"### {arm}, against the projected target of the emulator (A{' / mean of E' * bool(es)})", "",
            "Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the "
            "difference to the error above is no share of the error that belongs to the emulator." + " E: all the ensembles a method has." * bool(es), "",
            table(["method", *(SHOWN[k] for k in keys)], [[names(w), *(pair(v[w][f"projected {k}"], bool(es)) for k in keys)] for w in laws]), "",
            table(["projected target of", *(f"{L} min" for L in X.LEVELS)], rows), ""]


def by_level(v: dict, laws: Sequence[str], arm: str, e: bool) -> list:
    t = " / mean of E" * e
    return [f"### {arm}, by level", "", f"RMSE at a level under A{t}.", "", table(["method", *(f"{x} min" for x in X.LEVELS)], [[names(w), *(pair(v[w][f"rmse {x}"], e) for x in X.LEVELS)] for w in laws]), "",
            f"Bias (estimate - truth) under A{t}.", "", table(["method", *(f"{x} min" for x in X.LEVELS)], [[names(w), *(pair(v[w][f"bias {x}"], e, g) for x in X.LEVELS)] for w in laws]), ""]


def outside(arm: str, laws: Sequence[str], mass: dict) -> list:
    rows = [[names(w), e, f"{100 * v['mean']:.2f}", f"{100 * v['worst']:.1f}", f"{100 * v['share']:.1f}", f"{v['low']:.1f} to {v['high']:.1f}", *(f"{100 * v['level'][k]:.2f}" if v["level"] else "-" for k in ("5", "30"))]
            for w in laws for e, v in mass[arm][w].items()]
    return [f"### {arm}, posterior mass outside [1, 30] min (%)", "",
            "After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.", "",
            table(["method", "emulator", "mean", "worst batch", "batches above 1 %", "particles, min", "mean at 5 min", "mean at 30 min"], rows), ""]


def others(r: dict, five: Sequence[str], more: dict) -> list:
    """The one table with the configurations that do not stand beside ours (module text)."""
    rows = [[arm, names(w), *values(v[w]["rmse"], five), g(clip(v[w]["rmse"])), f(v[w]["mae"]["each"][A]), f(v[w]["rmse n 1"]["each"][A]), f"{more['alarms'][arm][w][A]:.1f}"]
            for arm in S.ARMS if arm in r and arm not in X.DIRECT for v in [r[arm]["nobody"]["values"]] for w in X.unaided() if w in v and w not in low(r[arm])]
    return ["## The other configurations with their own detectors", "", "Streams where the published detector is outside its design. RMSE unless the column says otherwise.", "",
            table(["stream", "configuration", *head(five), "Ac - A", "A: MAE", "A: first batch after a change", "A: alarms per run"], rows), ""] if rows else []


def clip(x: dict) -> float:
    return x["each"].get(AC, math.nan) - x["each"].get(A, math.nan)


# ------------------------------------------------------------------------------------------------------------ stages 1 and 2
def clipping(r: dict) -> list:
    """The table that comes before any sentence (module text)."""
    rows = [[arm, names(w), f(v[w]["rmse"]["each"].get(A)), f(v[w]["rmse"]["each"].get(AC)), g(clip(v[w]["rmse"]))] for arm, q in r.items()
            for v, laws in [(q["values"], X.laws(M.DRIFTING)) if arm == S.DRIFT else (q["nobody"]["values"], beside(q, arm))] for w in laws]
    return ["## The paper's methods with theta clipped to [1, 30] min: Ac - A (RMSE, minutes; below 0: clipping helps)", "", table(["stream", "configuration", "A", "Ac", "Ac - A"], rows), ""]


def verdict_rows(r: dict, five: Sequence[str], early: Optional[dict]) -> list:
    """[(stream, what the emulator is called, the verdict)]"""
    out = []
    for arm in (a for a in S.HEADLINE if a in r):
        out += [(arm, "A, stage 1", early[arm]["verdicts"][A])] if early else []
        out += [(arm, {A: "A, these runs" if early else "A", AC: "Ac", "E": f"E, mean of {len(five)}"}[who], q) for who, q in r[arm]["verdicts"].items()]
    return out


def judged(q: dict, n: dict, arm: str, what: str, who: str) -> str:
    """The sentence on one stream and emulator, q = its verdict, n = its nobody."""
    if not math.isfinite(q["D"]):
        return f"- **{arm}, {what}: {q['word']}.** Free is more than {X.LIMIT} min from the grid and is not used."
    noise = " (particle noise only: one physical stream)" * (arm == S.PAPER)
    L = f"- **{arm}, {what}: {q['word']}{' on these rows' * (q['word'] in (X.OURS_CLEAR, X.THEIRS_CLEAR))}.** Lowest of their {q['among']} configurations: {names(q['law'])}, RMSE {f(q['theirs'])}; free " \
        f"{f(q['ours'])}; D {g(q['D'])} min, two standard errors {f(q['errors'])}{noise}, {q['side']} of {q['runs']} runs on that side" + f", {q['on']} of {q['of']} ensembles" * (who == "E") + "."
    if arm in X.DIRECT:
        L += " D of the others: " + "; ".join(f"{t} " + ", ".join(f"{m} {g(n['paired']['free'][f'{m} {c}'][who]['D'])}" for m in M.METHODS) for t, c in (
            ("as published", "published"), ("with prior [1, 30]", "prior"))) + "."
    return L


def verdicts(r: dict, five: Sequence[str], early: Optional[dict], verdict: Optional[dict]) -> list:
    k, arms = X.RULE, [a for a in S.HEADLINE if a in r]
    L = ["## Verdicts", "", "D = RMSE of theirs - RMSE of free, paired by run; theirs is the lowest of their configurations on the stream, chosen on the scored runs. The rule was fixed before any run of the study.", "",
         f"- Clear for one side on a stream: |D| at least {k['least']} min, every run on that side, and |D| at least {k['errors']} standard errors over the runs. Level: |D| at most {k['level']} min and "
         f"{k['errors']} standard errors at most {k['narrow']} min. Otherwise unclear.",
         f"- Clear overall: {', '.join(S.HEADLINE[:-1])} and {S.HEADLINE[-1]} give the same verdict under A; under E the mean of the five ensembles gives it too, with at least {X.SC.needed(5)} of the five on that side; "
         f"free is within {X.LIMIT} min of the grid.",
         "- PAPER is one physical stream: its standard error is particle noise only. The three streams are rows of the same factory: \"clear\" means clear on these rows. Ac is shown and decides nothing."]
    L += ["- Under A the verdict is that of stage 1, which has more particle seeds and all configurations; A and Ac on the runs of this stage stand beside E."] * bool(early)
    L += ["", table(["stream", "emulator", "theirs: the lowest", "of", "theirs", "free", "D", "two standard errors", "runs on that side", "ensembles on that side", "verdict"], [
        [arm, what, names(q["law"]), q["among"], f(q["theirs"]), f(q["ours"]), g(q["D"]), f(q["errors"]), f"{q['side']} of {q['runs']}", f"{q['on']} of {q['of']}" if what[0] == "E" else "-", q["word"]]
        for arm, what, q in verdict_rows(r, five, early)]), ""]
    for arm in arms:
        q = (early or r)[arm]
        L.append(judged(q["verdicts"][A], q["nobody"], arm, "emulator A" + ", stage 1" * bool(early), A))
        if "E" in r[arm]["verdicts"]:
            L.append(judged(r[arm]["verdicts"]["E"], r[arm]["nobody"], arm, emulator("E", five), "E"))
    if verdict is None:
        return L + ["", "**Overall: open.** The rule asks for the five ensembles too. Stage 2 has them, and it runs whatever the numbers above are.", ""]
    weak = [f"{arm} ({names(q['verdicts'][A]['law'])})" for arm, q in (early or {}).items() if arm != S.DRIFT and arm in r and q["verdicts"][A]["law"] not in r[arm]["nobody"]["values"]]
    if weak:                             # the specification's reading of the two choices
        L += ["", f"In our favour: their lowest configuration under A is a detector setting that did not run with the ensembles, on {', '.join(weak)}. There E is judged against a weaker candidate."]
    if verdict["word"] != X.UNCLEAR:
        return L + ["", f"**Overall: {verdict['word']} on these rows.**", ""]
    level = all(q["verdicts"][w]["word"] == X.LEVEL for t, w in ((early, A), (r, "E")) for a, q in t.items() if a != S.DRIFT)
    return L + ["", f"**Overall: {X.UNCLEAR}.** {'; '.join(verdict['why'])}." + " Level everywhere is no clear result for one side, and the rule has no other word for it." * level
                + " Stage 3 would need a new amendment of the specification that names the cells.", ""]


def stage_report(book: dict, r: dict, stage: int, five: Sequence[str], more: dict, counted: int, facts: dict, dev: bool, early: Optional[dict] = None, verdict: Optional[dict] = None) -> str:
    """The text of stage 1 or 2 (module text).  more: scores.beside; early: scores.results of stage 1, verdict: scores.overall, both for stage 2."""
    arms = [a for a in S.HEADLINE if a in r]
    L = [f"# v5.22, stage {stage}: our filter and the paper's methods, nobody told a change point", "", *warning(dev), *clipping(r), "## What this is", "", *caveats(book, five, five, counted, dev, stage),
         *(f"- {v}" for v in RULES), f"- {seconds(more)}", "", *verdicts(r, five, early, verdict)]
    for arm in arms:
        q, own = r[arm], beside(r[arm], arm)
        v = q["nobody"]["values"]
        L += [f"## {arm}: {WHAT[arm]}", "", *free_tables(q, arm, five, more), *against_grid(q, arm, more), *projected(v, [*X.FREE, *own], arm, five, more["targets"][arm]),
              *by_level(v, [*X.FREE, *own], arm, bool(five)), *outside(arm, own, more["mass"])]
    if S.DRIFT in r:
        L += drift_tables(r[S.DRIFT], five, more)
    L += (each_free(r, five) if five else []) + others(r, five, more)
    return "\n".join(L + ["## Run", "", table(["what", "value"], [[k, str(v)] for k, v in facts.items()]), ""])


# ------------------------------------------------------------------------------------------------------------ the true change points given
def outcome(r: dict, arm: str) -> list:
    """The sentences of the outcomes, one per stream and method (scores.sentence), with the components beside them."""
    L = []
    for m in M.METHODS:
        q = {p: r[arm]["gaps"][m][p]["rmse"] for p in X.PARTS}
        i = q["whole"]["interaction"]["E"]
        if q["whole"]["label"] == X.UNDECIDED:
            L.append(f"- {arm}, {m} against veto, matched, both {TOLD}: **not decided, because a number of our particle filter is not used.**")
            continue
        gap = q["whole"]["gap"]
        L.append(f"- {arm}, {m} against veto, matched, both {TOLD}: **{q['whole']['label'].capitalize()}: {X.sentence(q['whole'])}** Gap {g(gap['each'][A])} min under A and "
                 f"{g(gap['E']['mean'])} under E (above 0: ours has the smaller error). Interaction {spread(i, True)} min, below 0 in "
                 f"{i['below']} of {i['n']} ensembles; filter part {g(q['filter']['interaction']['E']['mean'])} ({q['filter']['label']}), recall part "
                 f"{g(q['recall']['interaction']['E']['mean'])} ({q['recall']['label']}).")
    return L


# ------------------------------------------------------------------------------------------------------------ the tables of one stream
def arm_tables(r: dict, arm: str, ens: Sequence[str], five: Sequence[str], more: dict) -> list:
    q, L, alarms = r[arm], [], more["alarms"][arm]
    keys = [k for k in SHOWN if has(arm, k)]
    ours = [w for w in X.laws(M.ENDPOINTS) if arm in X.DIRECT or X.told(w) or w in low(q)] + [*X.OURS]
    L += [f"## {arm}: {WHAT[arm]}", "", *unusable(q, arm), f"### {arm}, methods inside one emulator (minutes; read down a column)", ""]
    for k in keys:
        L += [f"**{SHOWN[k]}**", "", table(["method", "A", "Ac", f"E, mean of {len(ens)}", "E, SD", "E, range"], [
            [names(w), f(v["each"][A]), f(v["each"][AC]), f(v["E"]["mean"]), f(v["E"]["sd"]), f"{f(v['E']['min'])} to {f(v['E']['max'])}"]
            for w in ours for v in [q["values"][w][k]]]), ""]
    run = "particle seeds" if arm == S.PAPER else "splits"
    L += [f"### {arm}, emulators inside one method: RMSE under A minus RMSE under the other (above 0: the other is better; read a row)", "",
          "Paired by stream and particle seed. " + f"Last column: SD of the paired differences between {run} inside an ensemble, no part of the ensembles' SD.", "",
          table(["method", "Ac", "E, mean", "E, SD", "E, range", "ensembles above 0", f"SD between {run}"], [
              [names(w), g(v["each"][AC]), g(v["E"]["mean"]), f(v["E"]["sd"]), span(v['E'], g), ahead(v['E']), f(v["inside"])]
              for w in ours for v in [q["gains"][w]["rmse"]]]), ""]
    L += [f"### {arm}, the gap between them and us at matched information, and how the emulator changes it (RMSE)", "", f"Both sides are {TOLD}.", "",
          table(["method", "component", "A", "Ac", "E, mean (SD; range)", "E - A: interaction, mean (SD; range)", "ensembles below 0", "Ac - A", "outcome"], [
              [m if p != "recall" else "ours", PART[p].format(M=m), g(v["gap"]["each"][A]), g(v["gap"]["each"][AC]), spread(v["gap"]["E"], True), spread(v["interaction"]["E"], True),
               ahead(v['interaction']['E'], 'below'), g(v["interaction"]["each"][AC]), v["label"]]
              for m in M.METHODS for p in X.PARTS if p != "recall" or m == M.METHODS[-1] for v in [q["gaps"][m][p]["rmse"]]]), ""]
    for k in (k for k in ("first", "rev") if has(arm, k)):
        L += [f"The same for {SHOWN[k]}: " + "; ".join(f"{m} {g(v['gap']['each'][A])} under A, {spread(v['gap']['E'], True)} under E, interaction {spread(v['interaction']['E'], True)}"
                                                      for m in M.METHODS for v in [q["gaps"][m]["whole"][k]]) + " (whole gap).", ""]
    L += [f"### {arm}, from published to matched to ours (RMSE before minus after each step; above 0: the step helps)", "",
          f"Fixed, matched, flat and veto are {TOLD}. E: mean (range) of the {len(five)} ensembles with all cells. Boundaries and prior act together; the part that depends on their order (crossed) belongs to neither.", ""]
    rows = []
    for m in M.METHODS:
        c = q["chains"][m]["rmse"]
        for order in X.ORDERS:
            rows += [[m, order, contrast(s["step"]), g(s["each"][A]), g(s["each"][AC]), f"{g(s['E']['mean'])} ({g(s['E']['min'])} to {g(s['E']['max'])})"]
                     for s in (c[order] if order == "boundaries first" else c[order][:2])]
        rows.append([m, "both", "crossed: boundaries second minus first", g(c["crossed"]["each"][A]), g(c["crossed"]["each"][AC]),
                     f"{g(c['crossed']['E']['mean'])} ({g(c['crossed']['E']['min'])} to {g(c['crossed']['E']['max'])})"])
    L += [table(["method", "order", "step", "A", "Ac", "E"], rows), "", "Steps after both changes are the same in the two orders and are listed once.", "",
          table(["method", "contrast between endpoints", "A", "Ac", f"E, all {len(ens)}: mean (SD; range)", f"E, the {len(five)}: mean"], [
              [m, contrast(w), g(v["each"][A]), g(v["each"][AC]), spread(v["E"], True), g(q["ends"]["five"][m]["rmse"][w]["E"]["mean"])]
              for m in M.METHODS for w, v in q["ends"]["all"][m]["rmse"].items() if m == M.METHODS[0] or w not in ("flat -> veto", "constant -> flat")]), ""]
    L += [f"### {arm}, {'all configurations of the paper' if arm in X.DIRECT else 'the paper'}'s methods, one step after the other (RMSE)", "",
          table(["method", "A", "Ac", f"E, the {len(five)} with all cells: mean", "E, all it has: mean (range)", "ensembles"], [
              [names(w), f(v["each"][A]), f(v["each"][AC]), f(sum(v["each"][e] for e in five) / len(five)), f"{f(v['E']['mean'])} ({f(v['E']['min'])} to {f(v['E']['max'])})", v["E"]["n"]]
                                                                        for m in M.METHODS for c in M.CELLS for w in [f"{m} {c}"] if arm in X.DIRECT or X.told(w) or w in low(q) for v in [q["values"][w]["rmse"]]]), ""]
    rows = []
    for m in M.METHODS:
        for e in (A, AC, "E"):
            get = lambda w: (lambda v: v["E"]["mean"] if e == "E" else v["each"][e])(q["detected"][m]["rmse"][w])
            rows.append([m, e, f"{alarms[f'{m} prior'][e]:.1f}", *(f(get(w)) for w in (f"{m} prior", f"flat @{m}", f"veto @{m}", "flat", "veto")), g(get(f"{m} - veto")), g(get("veto: alarms - known"))])
    L += [f"### {arm}, secondary: ours with the alarms of the paper's methods (RMSE, against the true visits)", "",
          f"Alarms that renew theta, of the method's own run with prior [1, 30] and noise 0.05, per particle seed; there are {more['true'][arm]} true changes. E: mean of the {len(five)} ensembles. "
          "The one place that asks whether borrowing helps when the changes are found imperfectly. Known boundaries stay the primary comparison of filters.", "",
          table(["alarms of", "emulator", "alarms per run", "the method itself", "flat, its alarms", "veto, its alarms", f"flat, {TOLD}", f"veto, {TOLD}", "method - veto, same alarms",
                 f"veto: its alarms - {TOLD}"], rows), ""]
    every = {**q["nobody"]["values"], **q["values"]}
    theirs = [w for w in X.laws() if X.told(w)] + beside(q, arm)
    L += against_grid(q, arm, more) + projected(every, [*X.FREE, *X.OURS, *theirs], arm, ens, more["targets"][arm]) + by_level(q["values"], ours, arm, True)
    return L + outside(arm, theirs, more["mass"])


def contrast(step: str) -> str:
    """A step of the decomposition, with the arms of it that are told the change points marked."""
    a, arrow, b = step.partition(" -> ")
    return " -> ".join(f"{v} ({TOLD})" if v in ("matched", *X.OURS) else v for v in (a, b)) if arrow and {a, b} <= {"published", "matched", *X.OURS} else \
        step.replace("(-> flat)", f"(matched -> flat, both {TOLD})").replace("(flat -> veto)", f"(flat -> veto, both {TOLD})")


def each_free(r: dict, five: Sequence[str]) -> list:
    L = ["## Every ensemble, no change point given", ""]
    for arm, q in r.items():
        v, laws = (q["values"], X.laws(M.DRIFTING)) if arm == S.DRIFT else (q["nobody"]["values"], [w for w in beside(q, arm) if w in X.laws(M.OWN)])
        laws = [*X.FREE, *laws]
        L += [f"**{arm}, RMSE, no change point given**", "", table(["emulator", *map(short, laws)], [[e, *(f(v[w]["rmse"]["each"].get(e)) for w in laws)] for e in (A, AC, *five)]), ""]
    return L


def per_ensemble(r: dict, arms: Sequence[str], ens: Sequence[str], five: Sequence[str]) -> list:
    L = ["## Every ensemble", ""]
    for arm in arms:
        q = r[arm]
        ours = [w for w in X.laws(M.ENDPOINTS) if arm in X.DIRECT or X.told(w) or w in low(q)] + [*X.OURS]
        L += [f"**{arm}, RMSE; interaction = change of the gap to veto against A, both sides {TOLD}**", "",
              table(["emulator", *map(short, ours), *(f"interaction, {m}" for m in M.METHODS)], [
                  [e, *(f(q["values"][w]["rmse"]["each"][e]) for w in ours), *(g(q["gaps"][m]["whole"]["rmse"]["interaction"]["each"].get(e)) for m in M.METHODS)] for e in (A, AC, *ens)]), ""]
    return L + each_free(r, five)


def seconds(more: dict) -> str:
    """What free-q costs against free, from the runs' own clocks: medians over runs, streams with changes and MODE0 together."""
    import numpy as np
    t = {(w, e): [x for (m, _, law, k), v in more["cost"].items() if m == "ours" and (law, k) == (w, e) for x in v] for w in X.FREE for e in (A, "E")}
    return "free-q costs three times what free does, one filter for every step size; measured, median seconds of a run: " + "; ".join(
        f"{e} {np.median(t['free', e]):.1f} and {np.median(t['free-q', e]):.1f}" for e in (A, "E") if t["free", e]) + "."


def report(book: dict, r: dict, ens: Sequence[str], five: Sequence[str], more: dict, counted: int, facts: dict, dev: bool) -> str:
    """The text of the full design.  more: scores.beside."""
    first, second = [a for a in S.HEADLINE if a in r], [a for a in S.SECONDARY if a in r]
    L = ["# v5.22: the paper's methods and ours with two emulators", "", *warning(dev), *caveats(book, ens, five, counted, dev, 3), "## No change point is given to anybody", "",
         *(f"- {v}" for v in RULES), f"- {NO_EVIDENCE}", f"- {seconds(more)}", "", "RMSE:", ""]
    for arm in (*first, *second):
        L += said(r[arm], arm, five)
    L += [""]
    for arm in (*first, *second):
        L += free_tables(r[arm], arm, five, more)
    if S.DRIFT in r:
        L += drift_tables(r[S.DRIFT], five, more)
    L += ["## What the outcome allows us to say", "", f"The matched comparison: everybody is {TOLD}, has prior [1, 30] and the same noise. It isolates the filters and recall.", "",
         f"Which sentence applies is decided by a rule of the code, because the specification gives no number: a direction if the mean interaction and at "
         f"least {X.SC.needed(len(ens))} of the {len(ens)} ensembles have it, otherwise \"gains alike\". The rule says nothing about size or chance. The whole gap holds the filter and recall; "
         "\"narrows\" and \"widens our advantage\" are said only where ours has the smaller error under A and under E.", ""]
    for arm in (*first, *second):
        L += outcome(r, arm)
    L += [""]
    for arm in (*first, *second):
        L += arm_tables(r, arm, ens, five, more)
    L += per_ensemble(r, (*first, *second), ens, five) + others(r, five, more)
    L += ["## Run", "", table(["what", "value"], [[k, str(v)] for k, v in facts.items()]), ""]
    return "\n".join(L)
