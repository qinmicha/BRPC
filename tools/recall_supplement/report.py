"""The report of v5.51 (docs/notes/v551_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md names the
files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table
from tools.recall_forecast import scores as C

from . import arms as A
from . import readings as X
from . import run_v551 as V
from . import streams as S

ORACLE, ARMS = "oracle", (*A.OURS, A.RIVAL, "oracle")
WHAT = dict(Dret="four products four times each", Eret="four products four times each", Dnew="16 products once each", Enew="16 products once each", Enear="four products close together, four times each", Ac10="five products, ten returns", Bc10="five products, ten returns",
            Eown="Eret, every product its own error", Bown="Bc10, every product its own error")
NAME = lambda score, place: score if place == "ALL" else f"{score} {place}"


def mean(v) -> float:
    v = [x for x in v if math.isfinite(x)]
    return float(np.mean(v)) if v else math.nan


def gather(out, m: dict) -> tuple:
    """({cell: dict(scores {score: {arm: {stream: value}}}, theta, ratio, factor, added, share [streams], config, broke)}, processor hours)"""
    cells, seen, hours, choice = {}, set(), 0.0, A.chosen()
    for name, u in V.jobs("test", m["plan"]).items():
        r, own = V.record(out, name, m), u.cell in S.OWN
        if r["unit"] != list(u) or len(r["runs"]) != A.times(u.cell) or len(r["rival"]) != (0 if own else A.times(u.cell)) or any({*w["ahead"]} != {*A.OURS} for w in r["runs"]):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != (None if own else list(choice[u.cell])):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(scores={}, config=r["config"], broke=[], **{k: [] for k in ("theta", "ratio", "factor", "added")}))
        rows = {**{a: [w["ahead"][a] for w in r["runs"]] for a in A.OURS}, ORACLE: [r["oracle"]], **({} if own else {A.RIVAL: [w["ahead"] for w in r["rival"]]})}
        at = C.places(r["segments"])
        for a, v in rows.items():
            if any(len(w[s]) != len(r["truth"]) - 1 for w in v for s in C.KEYS):
                V.fail(f"{name}: {a} has not forecast every batch")
            for s, e in C.means(v, r["segments"]).items():
                for p, x in e.items():
                    if at[p].any() and not math.isfinite(x):
                        V.fail(f"{name}: a score of {a} is not a number")
                    q["scores"].setdefault(NAME(s, p), {}).setdefault(a, {})[str(u.seed)] = x
        q["theta"].append(math.sqrt(np.mean([((np.array(w["theta"]) - np.array(r["truth"])) ** 2).mean() for w in r["runs"]])))
        q["ratio"].append(mean(w["ratio"][-1] for w in r["runs"]))
        q["factor"].append(mean(w["factor"][-1] for w in r["runs"]))
        q["added"].append(mean(w["added"] for w in r["runs"]))
        q["broke"] += [f"{name} run {i} from batch {w['broke'][0]}" for i, w in enumerate(r["rival"]) if w["broke"]]
    return cells, hours


def logs(cells: dict, a: str, b: str, score: str = "crps") -> dict:
    """{cell: {stream: log(a / b)}} where both are there"""
    v = {c: q["scores"].get(score, {}) for c, q in cells.items()}
    return {c: {s: math.log(x / e[b][s]) for s, x in e[a].items()} for c, e in v.items() if a in e and b in e and all(math.isfinite(x) for k in (a, b) for x in e[k].values())}


one = lambda v: X.ratio(np.exp([*v.values()]), np.ones(len(v)))


def compared(cells: dict) -> tuple:
    """({(a, b, cell): ratio}, {(a, b, cells): pooled}) of CRPS on ALL forecast batches"""
    t = {p: logs(cells, *p) for p in X.PAIRS}
    return {(*p, c): one(v) for p, e in t.items() for c, v in e.items()}, {(*p, g): X.pooled(t[p], g) for p in X.PAIRS for g in X.GROUPS.values()}


said = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}" if math.isfinite(g["high"]) else "-"


def text(m: dict, cells: dict, hours: float, tab: dict, means: dict, edited: dict) -> str:
    out = [f"**{X.claims(tab, means)[1]}**", "", f"**{X.kill(tab, means)[1]}**", "", f"**{X.harm(tab)}**", "", f"# {V.VERSION}: a supplement to the forecasts", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  `{A.MEAN}`: POP's forecast with the ridge mean of POP's past residuals added; `{A.NARROW}`: with a smaller variance too, no claim.  "
           "**Theta, labels and evidence are POP's in all three, by construction: nothing here is about theta.**  The supplement is an old idea, no novelty is claimed.  Ratios of CRPS, every batch but the first; below 1 favours the first arm.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    at = lambda c, s, a: num(mean(cells[c]["scores"][s].get(a, {}).values()))
    tick = lambda a, b: f"`{a}` / `{b}`"
    get = lambda p, c, place: (lambda v: said(one(v[c])) if c in v else "-")(logs(cells, *p, NAME("crps", place)))
    shown = X.PAIRS[:4]
    out += ["## Groups", "", "Mean of the group, families with equal weight.", "", *table(["group", "cells", *(tick(*p) for p in X.PAIRS)], [[k, ", ".join(g), *(said(means.get((*p, g), X.NAN)) for p in X.PAIRS)] for k, g in X.GROUPS.items()]),
            "## Cells", "", *table(["cell", "what", "streams", *(tick(*p) for p in X.PAIRS), *(f"`{a}`" for a in ARMS)], [[c, WHAT[c], len(q["scores"]["crps"][A.POP]), *(said(tab.get((*p, c), X.NAN)) for p in X.PAIRS), *(at(c, "crps", a) for a in ARMS)] for c, q in cells.items()]),
            "`oracle` is told the projection of theta and the residual variance about f there, not the simulator's error; in Eown the variance is that with the error put in.  A reference, no bound.", "",
            "## Where in a regime", "", "FIRST: the first batch of a regime, before which no data tell of the change; NEXT: its second and third; LATE: the others.", "", *table(["cell", "batches", *(tick(*p) for p in shown)], [[c, p, *(get(q, c, p) for q in shown)] for c in cells for p in C.PLACES[1:]]),
            "## Spread", "", *table(["cell", *(f"`{a}`: {k}" for k in ("coverage of 90 %", "width", "minus the log density") for a in ARMS)], [[c, *(num(mean(cells[c]["scores"][s].get(a, {}).values()), 3 if s == "hit" else 2) for s in ("hit", "width", "log") for a in ARMS)] for c in cells]),
            "## The supplement itself", "", "Means over streams.  Prior variance over noise and the factor of the variance, before the last batch; added: root mean square of what was added to the mean, every batch but the first.  Theta: RMSE of POP, the same for all three arms.", "",
            *table(["cell", "ratio", "factor", "added", "theta"], [[c, num(mean(q["ratio"])), num(mean(q["factor"])), num(math.sqrt(mean(q["added"]))), num(mean(q["theta"]))] for c, q in cells.items()]),
            f"BRPC has v5.47's configurations, chosen there for CRPS on other streams; the one of Enear stood at the edge of what was tried around it, its next lower hazard and motion were not run, so a better BRPC is not excluded; none was chosen for Eown and Bown, so it is left out there.  Numerical breakdowns: {sum(len(q['broke']) for q in cells.values())}{': ' * any(q['broke'] for q in cells.values())}{'; '.join(b for q in cells.values() for b in q['broke'])}.", "",
            *table(["cell", "configuration, form"], [[c, ", ".join(q["config"])] for c, q in cells.items() if q["config"]]),
            "## What may not be said", "", "That the supplement is new: it is a linear regression of residuals, a discrepancy term kept outside the calibration.  That it improves theta: it cannot.  That it never harms: two cells without a shared error were tried, with errors of about one size, and four or five products that return.  That a claim not shown is false.  "
            "Anything about BRPC beyond v5.47's configuration.  That POP with it is better than BRPC in general, or that claim 1 makes it better in Enear: it excludes a loss above 3 %.  The idea came from Enear itself, on other streams.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, hours = gather(Path(out), m)
    tab, means = compared(cells)
    return dict(plain(dict(claims=list(X.claims(tab, means)), kill=list(X.kill(tab, means)), harm=X.harm(tab), comparisons={" | ".join(k): v for k, v in tab.items()}, means={f"{a} | {b} | {'+'.join(g)}": v for (a, b, g), v in means.items()}, cells=cells, hours=hours, edited=edited)),
                markdown=text(m, cells, hours, tab, means, edited))
