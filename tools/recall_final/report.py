"""The report of v5.50 (docs/notes/v550_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md names the
files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table
from tools.recall_forecast import scores as C
from tools.recall_switch.switch import MOST

from . import arms as A
from . import readings as X
from . import run_v550 as V
from . import streams as S

OURS, ORACLE = (A.MINE, A.POP, A.GUARD, A.SINGLE, A.SW, A.NEITHER), "oracle"
MORE = ("RET", "LATE", "FIRST")
WHAT = dict(c0="alike, all new", c10="alike, 10 of 14 changes are returns", u0="spread, all new", u10="spread, 10 of 14 changes are returns", h0="two groups, all new", r30="alike, A B C D E A .., 30 regimes", s30="alike, the rounds shuffled, 30 regimes", ret="four products four times each", new="16 products once each", near="four products close together")


def mean(v) -> float:
    v = [x for x in v if math.isfinite(x)]
    return float(np.mean(v)) if v else math.nan


def gather(out, m: dict) -> tuple:
    """({cell: dict(scores {score: {arm: {stream: value}}}, physical, evidence, labels, kept, share, expected {arm: [..]}, broke)}, processor hours).  Scores: theta, its parts RET, LATE, FIRST, crps and its places, seconds."""
    cells, seen, hours, choice = {}, set(), 0.0, A.chosen()
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or {*r["runs"]} != {*A.arms(u.cell)} or any(len(v) != A.times(u.cell) for v in r["runs"].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != (list(choice[u.cell]) if u.cell in A.FORECAST else None):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(scores={}, seconds={}, expected={}, broke=[], config=r["config"], **{k: {} for k in ("evidence", "labels", "kept", "share", "most", "full")}))
        put = lambda s, arm, v: q["scores"].setdefault(s, {}).setdefault(arm, {}).__setitem__(str(u.seed), v)
        at = C.places(r["segments"])
        for arm, runs in (*r["runs"].items(), *([(ORACLE, None)] if r.get("oracle") else [])):
            if u.cell in A.FORECAST:
                rows = [r["oracle"]] if arm == ORACLE else [w["ahead"][r["config"][1]] if arm == A.RIVAL else w["ahead"] for w in runs]
                if any(len(w[s]) != len(r["truth"]) - 1 for w in rows for s in C.KEYS):
                    V.fail(f"{name}: {arm} has not forecast every batch")
                e = C.means(rows, r["segments"])
                for s in C.KEYS:
                    for p, v in e[s].items():
                        if at[p].any() and not math.isfinite(v):
                            V.fail(f"{name}: a score of {arm} is not a number")
                        put(s if p == "ALL" else f"{s} {p}", arm, v)
            if arm == ORACLE:
                continue
            put(X.TIME, arm, mean(w["seconds"] for w in runs))
            if arm == A.RIVAL:
                q["broke"] += [f"{name} run {i} from batch {w['broke'][0]}" for i, w in enumerate(runs) if w["broke"]]
                continue
            e = V.errors([w["theta"] for w in runs], r["truth"], r["segments"])
            if not math.isfinite(e["ALL"]):
                V.fail(f"{name}: an error of {arm} is not a number")
            put(X.THETA, arm, e["ALL"])
            for s in MORE:
                put(s, arm, e.get(s, math.nan))
            if r["physical"]:
                put("physical", arm, V.errors([w["theta"] for w in runs], r["physical"], r["segments"])["ALL"])
            for k in ("evidence", "kept", "share"):
                q[k].setdefault(arm, []).append(mean(w[k] for w in runs))
            for k in ("most", "full"):
                q[k].setdefault(arm, []).extend(w[k] for w in runs)
            q["labels"].setdefault(arm, []).extend(A.merged(w, r["segments"]) for w in runs)
            if u.cell in A.FORECAST:
                h = np.mean([w["expected"] for w in runs], 0)
                q["expected"].setdefault(arm, []).append([mean(h[at["FIRST"]]), mean(h[~at["FIRST"]])])
    return cells, hours


def logs(cells: dict, score: str, rival: str, mine: str = A.MINE) -> dict:
    """{cell: {stream: log(mine / rival)}} where both are there"""
    out = {}
    for c, q in cells.items():
        v = q["scores"].get(score, {})
        if mine in v and rival in v and all(math.isfinite(x) for a in (mine, rival) for x in v[a].values()):
            out[c] = {s: math.log(x / v[rival][s]) for s, x in v[mine].items()}
    return out


one = lambda v: X.ratio(np.exp([*v.values()]), np.ones(len(v)))


def compared(cells: dict) -> tuple:
    """({(score, rival, cell): ratio}, {(score, rival, cells): pooled}), of theta, CRPS and the time"""
    t = {(s, b): logs(cells, s, b) for s in (X.THETA, X.CRPS, X.TIME) for b in (A.POP, A.GUARD, A.SINGLE, A.SW, A.NEITHER, A.RIVAL)}
    return {(s, b, c): one(v) for (s, b), e in t.items() for c, v in e.items()}, {(s, b, g): X.pooled(t[s, b], g) for s, b, g in X.PAIRS}


ordered = lambda cells: X.order({(a, b): logs(cells, X.THETA, b, a) for a, b in X.CONTRASTS})


def said(g: dict) -> str:
    return f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}"


def text(m: dict, cells: dict, hours: float, tab: dict, means: dict, edited: dict) -> str:
    o = ordered(cells)
    out = [f"**{X.claims(tab, means)[1]}**", "", f"**{X.kill(tab, means, X.depends(o)[0])[1]}**", "", f"**{X.depends(o)[2]}**", "", f"**{X.weak(means)}**", "", f"**{X.harm(tab)}**", "", f"# {V.VERSION}: may the method take the published transitions?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  `{A.MINE}`: the transitions of Stimberg, Ruttor and Opper (2012) with births from the learned law too; `{A.POP}`: the same filter with SW's "
           f"transitions, which remember passages; `{A.GUARD}`: without the learned law; `{A.SINGLE}`: no return; `{A.NEITHER}`: SW's restaurant alone, with the learned law: no passages, the present label left out; `{A.SW}`: POP without the learned law.  Ratios are `{A.MINE}` over the other arm; below 1 favours it.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    nan, kind = X.NAN, lambda c: WHAT[S.CELLS[c].kind]
    ours = lambda c: [a for a in OURS if a in A.arms(c)]
    at = lambda c, s, a: num(mean(cells[c]["scores"].get(s, {}).get(a, {}).values()))
    pool = lambda s, b, g: X.pooled(logs(cells, s, b), g)
    out += [f"## Against `{A.POP}`, the main reading", "", "Mean of the group, families with equal weight.  Theta: RMSE on ALL batches; forecasts: CRPS of every batch but the first.", "",
            *table(["group", "score", "ratio", "processor time"], [[k, s, said(means.get((s, A.POP, g), nan)), X.show(means.get((X.TIME, A.POP, g), nan))] for k, (s, g) in X.GROUPS.items()]),
            "## Against the other arms", "", *table(["group", "score", "other arm", "ratio"], [[X.called(s, g), s, f"`{b}`", said(means.get((s, b, g), nan))] for s, b, g in X.PAIRS if b != A.POP]),
            "## The order of the products", "", "Five alike products, six rounds; the first round, products, inputs and noise are the same in both orders.  RMSE of theta.  Last column: the first ratio over the second, paired by stream; above 1: the second arm gains more in the fixed order.", "",
            *table(["compared", "what differs", "fixed order", "shuffled", "fixed over shuffled"], [[f"`{a}` / `{b}`", w, *(said(o[a, b][k]) for k in ("fixed", "shuffled", "between"))] for (a, b), w in zip(X.CONTRASTS, ("the passages, and the counts that go with them", "the present label among the targets of a change", "both"))]),
            "## RMSE of theta by cell", "", *table(["cell", "what", "streams", f"/ `{A.POP}`", "/ other", *(f"`{a}`" for a in OURS)],
                                                    [[c, kind(c), len(q["scores"][X.THETA][A.POP]), said(tab[X.THETA, A.POP, c]), "; ".join(f"`{b}` {said(tab[X.THETA, b, c])}" for b in ours(c)[2:]) or "-", *(at(c, X.THETA, a) for a in OURS)] for c, q in cells.items()]),
            "## Where the passages could matter", "", "RET: the first two batches of a return; LATE: its other six; FIRST: the first two of a new product, without the opening one.  Evidence: log density of the stream, nats.  No claim.", "",
            *table(["cells", *MORE], [[k, *(said(pool(s, A.POP, g)) for s in MORE)] for k, (s0, g) in X.GROUPS.items() if s0 == X.THETA]),
            *table(["cell", f"evidence above `{A.POP}`", *(f"`{a}`: {k}" for k in ("merged", "found", "labels") for a in (A.MINE, A.POP))], [[c, num(mean(np.subtract(q["evidence"][A.MINE], q["evidence"][A.POP])), 1), *(num(mean(v[k] for v in q["labels"][a]), 2) for k in ("merged", "found", "labels") for a in (A.MINE, A.POP))] for c, q in cells.items()]),
            "`merged`: new products that got the label of another one; `found`: returns that found theirs; by the heaviest history at the end.", ""]
    ahead = [c for c in cells if c in A.FORECAST]
    if ahead:
        every, seen = (A.MINE, A.POP, A.RIVAL, ORACLE), (A.MINE, A.POP, A.SINGLE, A.SW)
        out += ["## The forecasts", "", "FIRST: the first batch of a regime, before which no data tell of the change; NEXT: its second and third; LATE: the others.", "",
                *table(["cell", "what", "batches", f"/ `{A.POP}`", f"/ `{A.RIVAL}`", *(f"`{a}`" for a in every)], [[c, kind(c), p, *(said(one(v[c])) if c in v else "-" for b in (A.POP, A.RIVAL) for v in [logs(cells, s, b)]), *(at(c, s, a) for a in every)] for c in ahead for p in C.PLACES for s in ["crps" if p == "ALL" else f"crps {p}"]]),
                "`oracle` is told the projection of theta and the residual variance about f there.  A reference, no bound.", "",
                *table(["cell", *(f"`{a}`: {k}" for k in ("coverage of 90 %", "width", "minus the log density") for a in every)], [[c, *(num(mean(cells[c]["scores"][s][a].values()), 2) for s in ("hit", "width", "log") for a in every)] for c in ahead]),
                "The chance of a change that a filter expects before the first batch of a regime, and before the others.  For `CRP + T` a change can be a jump to the label it has.", "",
                *table(["cell", *(f"`{a}`" for a in seen)], [[c, *(", ".join(num(v, 2) for v in np.mean(cells[c]["expected"][a], 0)) if a in cells[c]["expected"] else "-" for a in seen)] for c in ahead]),
                f"BRPC has v5.47's configurations, chosen there for CRPS on other streams.  Numerical breakdowns: {sum(len(cells[c]['broke']) for c in ahead)}{': ' * any(cells[c]['broke'] for c in ahead)}{'; '.join(b for c in ahead for b in cells[c]['broke'])}.", "",
                *table(["cell", "configuration, form"], [[c, ", ".join(cells[c]["config"])] for c in ahead])]
    out += ["## Time and budget", "", f"Processor seconds of a run, without the forecaster's; effective number of histories; the most labels of any history, of {MOST}; batches, over all runs, before which histories at that cap weighed 1 % or more.", "",
            *table(["cell", f"time / `{A.POP}`", *(f"`{a}`, s" for a in (*OURS, A.RIVAL)), *(f"`{a}`: {k}" for k in ("histories", "most labels", "batches at the cap") for a in (A.MINE, A.POP))],
                   [[c, X.show(tab[X.TIME, A.POP, c]), *(num(mean(q["scores"][X.TIME][a].values()), 0) if a in q["scores"][X.TIME] else "-" for a in (*OURS, A.RIVAL)), *(num(mean(q["kept"][a]), 0) for a in (A.MINE, A.POP)), *(str(max(q["most"][a])) for a in (A.MINE, A.POP)), *(str(sum(v >= 0.01 for r in q["full"][a] for v in r)) for a in (A.MINE, A.POP))] for c, q in cells.items()]),
            "## The queue against the physical products, no claim", "", *table(["cell", f"/ `{A.POP}`", *(f"`{a}`" for a in (A.MINE, A.POP))], [[c, said(one(v[c])), *(at(c, "physical", a) for a in (A.MINE, A.POP))] for v in [logs(cells, "physical", A.POP)] for c in v]),
            "## What may not be said", "", "That the two transition models are the same: a loss above 3 % is excluded, or it is not.  That passages never matter: one fixed order was tried, with five alike products.  That the passages alone make a difference: the counts of the restaurant change with them.  That the transitions are ours: they are published; only the filter, the calibration and the learned births are not theirs.  "
            "That the runs are the authors' program.  That a claim not shown is false.  That it forecasts better than BRPC wherever products return: claim 4 is about two standard schedules of the queue, and in Enear products return too.  The times are this computer's, both arms in the same job.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, hours = gather(Path(out), m)
    tab, means = compared(cells)
    o = ordered(cells)
    k = X.kill(tab, means, X.depends(o)[0])
    return dict(plain(dict(claims=list(X.claims(tab, means)), kill=list(k), order=dict(shown=list(X.depends(o)), **{f"{a} | {b}": v for (a, b), v in o.items()}), weak=X.weak(means), comparisons={" | ".join(key): v for key, v in tab.items()}, means={f"{s} | {b} | {'+'.join(g)}": v for (s, b, g), v in means.items()}, cells=cells, hours=hours, edited=edited)), markdown=text(m, cells, hours, tab, means, edited))
