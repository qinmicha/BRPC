"""The report of v5.47 (docs/notes/v547_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table

from . import arms as A
from . import readings as X
from . import rival
from . import run_v547 as V
from . import scores as C
from . import streams as S

TARGETS, BOX = dict(projection="truth", physical="physical"), 3.0              # of theta: where f fits best, and what the queue was built with; A and B have no physical theta
RIVALS, ORACLE = tuple(a for a in A.ARMS if a != A.POP), "oracle"
GROUPS = (X.RET, X.NEW, ("Enear",), ("Ac10", "Bc10"))
WHAT = dict(ret="four products, four times each", new="16 products, once each", near="four products close together, four times each", c10="products alike, 10 of 14 changes are returns")


def mean(v) -> float:
    v = list(v)
    return float(np.mean(v)) if v else math.nan


def gather(out, m: dict) -> tuple:
    """({cell: dict(scores {arm: {stream: scores.means}}, first {arm: {returns, new: [CRPS of FIRST to NEXT]}}, change {arm: [at the first batch of a regime, elsewhere]}, seconds {arm: [..]}, broke)}, the choice, processor hours)"""
    cells, seen, hours, choice = {}, set(), 0.0, V.fixed(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        config, kind = choice["cells"][u.cell]["winner"].rsplit(", ", 1)
        if r["unit"] != list(u) or tuple(r["runs"]) != A.ARMS or any(len(v) != A.times(u.cell) for v in r["runs"].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != config or r["pick"] != V.sha256(Path(out) / "pick.json"):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(scores={}, change={}, seconds={}, broke=[], told=[], forms={k: {s: [] for s in ('crps', 'log')} for k in rival.KINDS}, theta={k: {} for k in TARGETS}))
        q["told"].append(mean(r["told"]))
        at = C.places(r["segments"])
        for arm in (*A.ARMS, ORACLE):
            runs = [r["oracle"]] if arm == ORACLE else [w["ahead"][kind] for w in r["runs"][arm]] if arm == A.RIVAL else r["runs"][arm]
            if any(len(w[s]) != len(r["truth"]) - 1 for w in runs for s in C.KEYS):
                V.fail(f"{name}: {arm} has not forecast every batch")
            e = C.means(runs, r["segments"])
            if not np.isfinite([v for w in e.values() for p, v in w.items() if at[p].any()]).all():
                V.fail(f"{name}: a score of {arm} is not a number")
            q["scores"].setdefault(arm, {})[str(u.seed)] = e
            if arm == ORACLE:
                continue
            at_ = [np.clip(np.array(w["theta"]) / np.array(w["mass"])[:, None], 0.0, BOX) if arm == A.RIVAL else np.array(w["theta"]) for w in r["runs"][arm]]
            for k, v in TARGETS.items():
                if r[v]:
                    q["theta"][k].setdefault(arm, {})[str(u.seed)] = float(np.sqrt(np.mean([((x - np.array(r[v])) ** 2).mean() for x in at_])))
            q["seconds"].setdefault(arm, []).append(mean(w["seconds"] for w in r["runs"][arm]))
            if arm == A.RIVAL:
                for k in rival.KINDS:
                    e = C.means([w["ahead"][k] for w in r["runs"][arm]], r["segments"])
                    for s, v in q["forms"][k].items():
                        v.append([e[s][p] for p in C.PLACES])
                q["broke"] += [f"{name} run {i} from batch {w['broke'][0]}" for i, w in enumerate(r["runs"][arm]) if w["broke"]]
            else:
                h = np.mean([w["change"] for w in r["runs"][arm]], 0)
                q["change"].setdefault(arm, []).append([mean(h[at["FIRST"]]), mean(h[~at["FIRST"]])])
    return cells, choice, hours


def logs(cells: dict, rival: str, score: str = "crps", place: str = "ALL") -> dict:
    """{cell: {stream: log(POP / rival)}}"""
    half = 0.5 if score == "se" else 1.0
    return {c: {s: half * math.log(v[score][place] / q["scores"][rival][s][score][place]) for s, v in q["scores"][A.POP].items()} for c, q in cells.items() if math.isfinite(next(iter(q["scores"][A.POP].values()))[score][place])}


def single(cells: dict, place: str, score: str = "crps") -> dict:
    """{(cell, rival): ratio of POP / rival}"""
    return {(c, b): X.ratio(np.exp([*v.values()]), np.ones(len(v))) for b in RIVALS for c, v in logs(cells, b, score, place).items()}


def means(cells: dict, place: str, score: str = "crps") -> dict:
    """{(cells, rival): pooled}"""
    return {(g, b): X.pooled(logs(cells, b, score, place), g) for g in GROUPS for b in RIVALS}


def thetas(cells: dict, target: str) -> tuple:
    """({(cell, rival): ratio of the RMSE of theta, POP / rival}, {(cells, rival): pooled})"""
    v = {b: {c: {s: math.log(e / q["theta"][target][b][s]) for s, e in q["theta"][target][A.POP].items()} for c, q in cells.items() if q["theta"][target]} for b in RIVALS}
    return {(c, b): X.ratio(np.exp([*e.values()]), np.ones(len(e))) for b in RIVALS for c, e in v[b].items()}, {(g, b): X.pooled(v[b], g) for g in GROUPS for b in RIVALS}


def said(g: dict) -> str:
    return f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}"


def text(m: dict, cells: dict, choice: dict, hours: float, tables: dict, pool: dict, edited: dict) -> str:
    wide = {(c, p, b): g for p, t in tables.items() for (c, b), g in t.items()}
    out = [f"**{X.claims(tables['ALL'], pool['ALL'])[1]}**", "", f"**{X.kill(tables['ALL'], pool['ALL'])[1]}**", "", f"**{X.harm(wide)}**", "", f"# {V.VERSION}: who forecasts the response of the next batch better?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  Every forecast is made before the batch, for its inputs, row by row.  Ratios below 1 favour POP.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    head, every = [f"POP / `{b}`" for b in RIVALS], (*A.ARMS, ORACLE)
    at = lambda q, a, s, p: mean(v[s][p] for v in q["scores"][a].values())
    by = [(c, p) for c in cells for p in C.PLACES]
    rmse = {p: (single(cells, p, "se"), means(cells, p, "se")) for p in ("ALL",)}["ALL"]
    out += ["ALL: every batch but the opening one.  FIRST: the first batch of a regime, before which no data tell of the change; NEXT: its second and third; LATE: the others.", "",
            "## CRPS, means over cells", "", "D and E have the same weight, and so have A and B.  The claims are about the first two lines of ALL.", "",
            *table(["batches", "cells", *head], [[p, ", ".join(g), *(said(pool[p][g, b]) for b in RIVALS)] for p in C.PLACES for g in GROUPS if g[0] in cells]),
            "## CRPS by cell", "", *table(["cell", "what", "batches", *head], [[c, WHAT[S.CELLS[c].kind], p, *(said(tables[p][c, b]) for b in RIVALS)] for c, p in by if (c, A.SW) in tables[p]]),
            *table(["cell", "batches", *(f"`{a}`" for a in every)], [[c, p, *(num(at(cells[c], a, "crps", p)) for a in every)] for c, p in by]),
            "`oracle` is told the projection of theta and the residual variance about f there, and forecasts a normal law.  It is a reference, no bound: who learns the simulator's error can do better.", "",
            "BRPC's own forecast has no mass on a regime that begins with the batch: its youngest expert has seen the batch before.  Our filters' have.  The form `change`, our addition, gives BRPC that mass too; the choice by CRPS decides, see the configurations.  This matters in the rows FIRST.", "",
            "## RMSE of theta in the same runs", "", "No claim.  **BRPC is tuned for the forecast here, so this is not its best theta.**  Projection: where the simulator fits best; physical: what the queue was built with.  Every batch, BRPC normalised and clipped.", "",
            *table(["cells", "target", *head], [[c if isinstance(c, str) else "mean of " + ", ".join(c), k, *(said(t[c, b]) for b in RIVALS)] for k in TARGETS for one, two in [thetas(cells, k)] for t, names in ((one, [c for c in cells if (c, A.SW) in one]), (two, [g for g in GROUPS if math.isfinite(two[g, A.SW]["ratio"]) and len(g) > 1])) for c in names]),
            "## RMSE of the forecast mean", "", *table(["cell", *head], [[c, *(said(rmse[0][c, b]) for b in RIVALS)] for c in cells]),
            *table(["cells", *head], [[", ".join(g), *(said(rmse[1][g, b]) for b in RIVALS)] for g in GROUPS if g[0] in cells]),
            "## The central 90 % interval: coverage, mean width", "", *table(["cell", "batches", *(f"`{a}`" for a in every)], [[c, p, *(f"{num(at(cells[c], a, 'hit', p), 2)}, {num(at(cells[c], a, 'width', p), 2)}" for a in every)] for c, p in by]),
            "## Minus the log density of a row, in nats", "", "Means; less is better.  One row far from every forecast weighs much here, so FIRST decides, where BRPC's forms `mixture` and `normal` have no mass on a new regime.", "", *table(["cell", "batches", *(f"`{a}`" for a in every)], [[c, p, *(num(at(cells[c], a, "log", p), 2) for a in every)] for c, p in by]),
            "BRPC in each form of its forecast, same runs, ALL and FIRST.  The choice goes by CRPS, which hardly sees a small mass far away; the log density does.", "",
            *table(["cell", *(f"`{k}`: {s}" for s in ("CRPS", "minus the log density") for k in rival.KINDS)], [[c, *(", ".join(num(np.mean(q["forms"][k][s], 0)[i], 3 if s == "crps" else 2) for i in (0, 1)) for s in ("crps", "log") for k in rival.KINDS)] for c, q in cells.items()]),
            "## The chance of a change that our filters expect", "", "Before the first batch of a regime, and before the others.  BRPC's mass on a regime that begins with the batch: none in the forms `mixture` and `normal`; the hazard of its configuration in the form `change`.", "",
            *table(["cell", *(f"`{a}`" for a in A.ARMS[:3])], [[c, *(", ".join(num(v, 2) for v in np.mean(q["change"][a], 0)) for a in A.ARMS[:3])] for c, q in cells.items()]),
            "## BRPC's configurations, chosen for CRPS, and the times", "", "\"Tuned\" means tuned within the list, which has the form of the forecast too: `mixture`, `normal` (the code's own mean and variance), or `change`, our addition.", "",
            *table(["cell", "residual variance, told", "configuration, form", "inside the list?", "processor seconds: " + ", ".join(A.ARMS)],
                   [[c, num(mean(q["told"])), choice["cells"][c]["winner"], "inside" if not choice["ends"][c] else "NOT INSIDE: " + "; ".join(choice["ends"][c]), ", ".join(num(mean(q["seconds"][a]), 0) for a in A.ARMS)] for c, q in cells.items()]),
            f"Numerical breakdowns of BRPC, forecast from its last estimate after them: {sum(len(q['broke']) for q in cells.values())} of {sum(len(q['told']) * A.times(c) for c, q in cells.items())} runs{': ' * any(q['broke'] for q in cells.values())}{'; '.join(b for q in cells.values() for b in q['broke'])}.", "",
            "## What may not be said", "", "A forecast of a whole batch: the rows are scored one by one, their dependence is not.  That theta is right because the forecast is good, or the other way round: BRPC also learns the simulator's error, our filters put it into the variance.  BRPC here is tuned for the forecast, so its theta here is not its best.  "
            "That the same holds in plants: the queue is a simulation, A and B are ours.  The cells of a family share inputs and noise.  Not that two methods are equal where neither is better.  A claim after the one where the order ends is not made.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, hours = gather(Path(out), m)
    tables, pool = {p: single(cells, p) for p in C.PLACES}, {p: means(cells, p) for p in C.PLACES}
    n, words = X.claims(tables["ALL"], pool["ALL"])
    return dict(plain(dict(claims=[n, words], kill=list(X.kill(tables["ALL"], pool["ALL"])), comparisons=tables, theta={k: thetas(cells, k)[0] for k in TARGETS}, means={f"{p} | {'+'.join(g)} | {b}": v for p, t in pool.items() for (g, b), v in t.items()}, cells=cells, choice=choice["cells"], hours=hours, edited=edited)),
                markdown=text(m, cells, choice, hours, tables, pool, edited))
