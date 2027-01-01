"""The report of v5.48 (docs/notes/v548_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table
from tools.recall_switch.switch import MOST

from . import arms as A
from . import readings as X
from . import run_v548 as V
from . import streams as S

TARGET = ("The thetas are screened: one (in D a product) outside 0.2 to 2.8, within 0.15 of another in every coordinate, or not identified is drawn again, so they are not quite normal.  In D the law draws the PRODUCT, and theta is its projection, where the simulator fits it best.")
SCORES = ("ALL", "RET", "LATE", "FIRST")
has = lambda cell, score: bool(S.CELLS[cell].returns) or score in ("ALL", "FIRST")


def mean(v) -> float:
    v = [x for x in v if math.isfinite(x)]
    return float(np.mean(v)) if v else math.nan


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {score: {arm: {stream: RMSE}}}, physical {arm: {stream: RMSE on ALL}}, evidence, labels, kept, share, seconds {arm: [..]})}, processor hours)"""
    cells, seen, hours = {}, set(), 0.0
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or tuple(r["runs"]) != A.ARMS or any(len(v) != A.REPETITIONS for v in r["runs"].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={s: {} for s in SCORES if has(u.cell, s)}, physical={}, **{k: {} for k in ("evidence", "labels", "kept", "share", "seconds", "most", "full")}))
        for arm, runs in r["runs"].items():
            e = V.errors([w["theta"] for w in runs], r["truth"], r["segments"])
            if not math.isfinite(e["ALL"]):
                V.fail(f"{name}: an error of {arm} is not a number")
            for s in q["errors"]:
                q["errors"][s].setdefault(arm, {})[str(u.seed)] = e[s]
            if r["physical"]:
                q["physical"].setdefault(arm, {})[str(u.seed)] = V.errors([w["theta"] for w in runs], r["physical"], r["segments"])["ALL"]
            for k in ("evidence", "kept", "share", "seconds"):
                q[k].setdefault(arm, []).append(mean(w[k] for w in runs))
            q["most"].setdefault(arm, []).extend(w["most"] for w in runs)
            q["full"].setdefault(arm, []).extend(w["full"] for w in runs)
            q["labels"].setdefault(arm, []).extend(A.merged(w, r["segments"]) for w in runs)
    return cells, hours


def logs(errors: dict, a: str, b: str) -> dict:
    """{stream: log(a / b)}"""
    return {s: math.log(v / errors[b][s]) for s, v in errors[a].items()}


def compared(cells: dict, score: str, pairs) -> tuple:
    """({(cell, arm, rival): ratio}, {(cells, arm, rival): pooled})"""
    v = {(a, b): {c: logs(q["errors"][score], a, b) for c, q in cells.items() if score in q["errors"] and all(map(math.isfinite, q["errors"][score][a].values()))} for a, b in pairs}
    return ({(c, a, b): X.ratio(np.exp([*e.values()]), np.ones(len(e))) for (a, b), t in v.items() for c, e in t.items()}, {(g, a, b): X.pooled(t, g) for (a, b), t in v.items() for g in (X.NEW, X.OLD)})


def said(g: dict) -> str:
    return f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}"


def text(m: dict, cells: dict, hours: float, one: dict, two: dict, edited: dict) -> str:
    rivals = [a for a in A.ARMS if a != "POP"]
    mine = compared(cells, "ALL", [("POP", b) for b in rivals])[0]
    out = [f"**{X.claims(one, two)[1]}**", "", f"**{X.kill(one, two)[1]}**", "", f"**{X.transitions(one, two)[2]}**", "", f"**{X.harm({(c, b): g for (c, _, b), g in mine.items()})}**", "", f"# {V.VERSION}: published transition models times birth laws", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  One filter, one likelihood, one budget; `+ T`: births from the population law too; POP is SW + T.  Ratios below 1 favour the first arm.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    label = lambda q, a, k: num(mean(v[k] for v in q["labels"][a]), 2)
    group = lambda g: ", ".join(g)
    out += ["## RMSE of theta on ALL", "", "The families have the same weight.  The first lines of each group are those that the claims ask for.", "",
            *table(["compared", *(f"mean of {group(g)}" for g in (X.NEW, X.OLD))], [[f"`{a}` / `{b}`", *(said(two[g, a, b]) for g in (X.NEW, X.OLD))] for a, b in X.PAIRS]),
            *table(["cell", *(f"`{a}` / `{b}`" for a, b in X.PAIRS)], [[c, *(said(one[c, a, b]) for a, b in X.PAIRS)] for c in cells]),
            *table(["cell", "streams", *(f"`{a}`" for a in A.ARMS)], [[c, len(q["errors"]["ALL"]["POP"]), *(num(mean(q["errors"]["ALL"][a].values())) for a in A.ARMS)] for c, q in cells.items()]),
            "## The other scores, and the physical theta of the queue", "", "RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  Mean RMSE, no claim.", "",
            *table(["cell", "score", *(f"`{a}`" for a in A.ARMS)], [[c, s, *(num(mean(t[a].values())) for a in A.ARMS)] for c, q in cells.items() for s, t in (*((s, q["errors"][s]) for s in q["errors"] if s != "ALL"), *([("physical, ALL", q["physical"])] if q["physical"] else []))]),
            "## Evidence and labels, no claim", "", "Log density of the whole stream, in nats, above `change-point`.  `merged`: new products that got the label of another one; `found`: returns that found theirs; by the heaviest history at the end.  "
            "`CRP` can jump to the label it has: that is a change of its model without a change of theta.", "",
            *table(["cell", *(f"`{a}`" for a in A.ARMS)], [[c, *(num(mean(np.subtract(q["evidence"][a], q["evidence"]["change-point"])), 1) for a in A.ARMS)] for c, q in cells.items()]),
            *table(["cell", "what", *(f"`{a}`" for a in A.ARMS)], [[c, k, *(label(q, a, k) for a in A.ARMS)] for c, q in cells.items() for k in ("merged", "found", "labels")]),
            "## Budget", "", "The same particles for all: histories, points of a cloud, places for a new label.  Effective number of histories, mean; processor seconds of a run.", "",
            *table(["cell", "what", *(f"`{a}`" for a in A.ARMS)], [[c, w, *(num(mean(q[k][a]), 0) for a in A.ARMS)] for c, q in cells.items() for w, k in (("histories", "kept"), ("seconds", "seconds"))]),
            "## The cap, and what theta is", "", TARGET, "",
            f"**The cap of {MOST} labels.** A history that has them can open no other, and `change-point` loses the mass of its change there.  The most labels of any history; runs in which a history had {MOST} before some batch; batches, over all runs, before which such histories weighed 1 % or more.", "",
            *table(["cell", "what", *(f"`{a}`" for a in A.ARMS)], [[c, w, *(str(f(q, a)) for a in A.ARMS)] for c, q in cells.items() for w, f in (("most", lambda q, a: max(q["most"][a])), ("runs at the cap", lambda q, a: f"{sum(v >= MOST for v in q['most'][a])} of {len(q['most'][a])}"), ("batches", lambda q, a: sum(v >= 0.01 for r in q["full"][a] for v in r)))]),
            "## What may not be said", "", "That these are the authors' programs: both models were put into our filter, with our likelihood, variance and births; the specification lists every change.  That the births from the population law are part of the published models.  "
            "That products are alike in real plants: every cell here has products alike.  The two cells of a family share inputs, noise and the simulator's error.  Two of three families are ours.  Not that two arms are equal where neither is better, unless the interval lies within 3 %.  A claim after the one where the order ends is not made.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, hours = gather(Path(out), m)
    one, two = compared(cells, "ALL", X.PAIRS)
    say = X.transitions(one, two)
    return dict(plain(dict(claims=list(X.claims(one, two)), kill=X.kill(one, two)[0], transitions=dict(groups=say[0], free=say[1]), comparisons=one, means={f"{'+'.join(g)} | {a} | {b}": v for (g, a, b), v in two.items()}, cells=cells, hours=hours, edited=edited)), markdown=text(m, cells, hours, one, two, edited))
