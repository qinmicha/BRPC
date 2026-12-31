"""The report of v5.46 (docs/notes/v546_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, table

from . import arms as A
from . import readings as X
from . import run_v546 as V
from . import streams as S

RIVALS = tuple(a for a in A.ARMS if a != A.POP)


def mean(v) -> float:
    v = list(v)
    return float(np.mean(v)) if v else math.nan


what = lambda c: dict(c="products alike", u="products anywhere", h="two groups of products", m="alike, but the group changes half way; no claim")[S.CELLS[c].law] + f", {S.CELLS[c].returns}/{S.CHANGES} returns"


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {score: {arm: {stream: RMSE}}}, visit {arm: [streams, batches of a visit], mean squares in new regimes but the first}, evidence {arm: [..]}, labels {arm: [arms.merged of every run]}, share, kept, told, wrong,
    outside {arm: [..]}, seconds {arm: [..]}, broke)}, the choice, processor hours of the tests)"""
    cells, seen, hours, choice = {}, set(), 0.0, V.fixed(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        config, kind = choice["cells"][u.cell]["winner"].rsplit(", ", 1)
        if r["unit"] != list(u) or tuple(r["runs"]) != A.arms(u.cell) or any(len(v) != A.times(a) for a, v in r["runs"].items()):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != config or r["pick"] != V.sha256(Path(out) / "pick.json"):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={s: {} for s in S.scores(u.cell)}, visit={}, evidence={}, labels={}, share=[], kept=[], half={}, spread=[], groups=[], physical=[], told=[], wrong=[], outside={}, seconds={}, broke=[]))
        first = {o: a for a, _, o in reversed(r["segments"])}
        starts = [a for a, n, o in r["segments"] if a and first[o] == a and n == S.LENGTH]
        for arm, runs in r["runs"].items():
            theirs = arm in (A.RIVAL, A.POOL)
            e = V.V40.rival_errors(runs, r["truth"], r["segments"])[kind] if theirs else V.errors([w["theta"] for w in runs], r["truth"], r["segments"])
            if not np.isfinite([v for s, v in e.items() if s == "ALL" or not m["plan"]["batches"] and s in S.scores(u.cell)]).all():
                V.fail(f"{name}: an error of {arm} is not a number")
            for s in S.scores(u.cell):
                q["errors"][s].setdefault(arm, {})[str(u.seed)] = e[s]
            if arm == A.HALF:
                q["half"][str(u.seed)] = math.log(V.errors([r["runs"][A.POP][0]["theta"]], r["truth"], r["segments"])["ALL"] / e["ALL"])
            q["seconds"].setdefault(arm, []).append(mean(w["seconds"] for w in runs))
            if theirs:
                q["outside"].setdefault(arm, []).append(mean(x for w in runs for x in w["outside"]))
                q["broke"] += [f"{name} {arm}"] * any(w["broke"] for w in runs)
                continue
            at = [np.mean([((np.array(w["theta"])[a:a + S.LENGTH] - np.array(r["truth"])[a:a + S.LENGTH]) ** 2).mean(1) for a in starts], 0) for w in runs if starts]
            if at:
                q["visit"].setdefault(arm, []).append(np.mean(at, 0).tolist())
            q["evidence"].setdefault(arm, []).append(mean(w["evidence"] for w in runs))
            if arm != A.MIX:
                q["labels"].setdefault(arm, []).extend(A.merged(w, r["segments"]) for w in runs)
        at, seen_ = np.array(r["truth"]), {o: a for a, _, o in reversed(r["segments"])}
        rows, group = [seen_[o] for o in sorted(seen_)], np.array(r["groups"])[sorted(seen_)]
        sd = lambda x: math.sqrt(sum(((x[group == g] - x[group == g].mean(0)) ** 2).sum() for g in {*group.tolist()}) / max(len(group) - len({*group.tolist()}), 1) / x.shape[1])
        q["spread"].append(sd(at[rows]))
        q["physical"] += [sd(np.array(r["physical"])[rows])] if r["physical"] else []
        q["groups"].append(int(min(group.sum(), len(group) - group.sum())))
        q["share"] += [w["share"] for w in r["runs"][A.POP]]
        q["kept"] += [w["kept"] for w in r["runs"][A.POP]]
        q["told"] += [r["told"][a] for a, *_ in r["segments"]]
        q["wrong"] += [r["wrong"][a] / r["told"][a] for a, *_ in r["segments"]]
    return cells, choice, hours


def compared(cells: dict, score: str) -> dict:
    """{(cell, rival): ratio of POP / rival}"""
    return {(c, b): X.ratio([q["errors"][score][A.POP][s] for s in q["errors"][score][A.POP]], [q["errors"][score][b][s] for s in q["errors"][score][A.POP]]) for c, q in cells.items() if score in q["errors"] for b in RIVALS if b in q["errors"][score]}


def means(cells: dict) -> dict:
    """{(step, rival): the mean over the cells of a claim, on ALL}; claim 5's for K3 alone."""
    logs = lambda b: {c: {s: math.log(v / e[b][s]) for s, v in e[A.POP].items()} for c, q in cells.items() for e in [q["errors"]["ALL"]] if b in e}
    return {(k, n.rival): X.pooled(logs(n.rival), n.cells) for k, (_, needs) in enumerate(X.STEPS) if k for n in needs}


def said(g: dict) -> str:
    return f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}] {X.word(g)}"


def text(m: dict, cells: dict, choice: dict, hours: float, tables: dict, pool: dict, edited: dict) -> str:
    rows, head = tables["ALL"], [f"POP / `{b}`" for b in RIVALS]
    out = [f"**{X.claims(rows, pool)[1]}**", "", f"**{X.kill(rows, pool)[2]}**", "", f"**{X.harm(rows)}**", "", f"# {V.VERSION}: does a population of thetas, learned on the way, help the switching filter with new products?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  A, B: v5.43's families; D: v5.45's queue, theta its projection.  Below 1 favours POP.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    nats = lambda q: [a - b for a, b in zip(q["evidence"][A.POP], q["evidence"][A.SW])]
    bound = lambda q: [math.log(1.0 + mean(v["labels"] for v in q["labels"][A.SW][i:i + A.REPETITIONS])) for i in range(0, len(q["labels"][A.SW]), A.REPETITIONS)]
    at = lambda t, c, b: said(t[c, b]) if (c, b) in t else "not run"
    theirs = lambda q: A.RIVAL in q["outside"]
    label = lambda q, a, k: num(mean(v[k] for v in q["labels"][a] if math.isfinite(v[k])), 2)
    out += ["## RMSE of theta on ALL", "", *table(["cell", "what", "streams", *head], [[c, what(c), len(q["errors"]["ALL"][A.POP]), *(at(rows, c, b) for b in RIVALS)] for c, q in cells.items()]),
            *table(["cell", *(f"`{a}`" for a in A.ARMS)], [[c, *(num(mean(q["errors"]["ALL"].get(a, {}).values())) for a in A.ARMS)] for c, q in cells.items()]),
            "The means that claims 2, 3, 4 and K3 ask for: families weighted equally, a stream's mean over the cells of its family as one value.  A mean can hide a loss in one cell; see the table above and the harm line.", "",
            *table(["claim", "cells", "POP / rival"], [[k + 1, ", ".join(n.cells), f"`{n.rival}` {said(pool[k, n.rival])}"] for k, (_, needs) in enumerate(X.STEPS) if k for n in needs]),
            "## The other scores", "", "RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  No claim.", "",
            *table(["cell", "score", *head], [[c, s, *(at(tables[s], c, b) for b in RIVALS)] for c in cells for s in S.scores(c) if s != "ALL"]),
            "## Does the learned share matter?", "", f"A reading without a claim: the first run of POP over the one run of `{A.HALF}`, POP with the chance of a population-born label fixed at 1/2, on ALL.", "",
            *table(["cell", f"POP / `{A.HALF}`"], [[c, said(X.ratio([math.exp(v) for v in q["half"].values()], [1.0] * len(q["half"])))] for c, q in cells.items() if q["half"]]),
            "## Where the gain comes from", "", "Mean squared error of new products in each batch of a visit, POP / SW; how many of them got the label of another product; how many returns found theirs.  Evidence: log density of the whole stream, POP - SW, in nats.  log(1 + labels) is the most that exact filters let POP lose; "
            "both filters here are particle filters with clouds of their own, so it is a diagnostic, not a guarantee.", "",
            *table(["cell", "batch 1 to 8 of a visit", "merged: SW, POP", "found: SW, POP", "labels: SW, POP", "true", "evidence, mean (least)", "streams that lose more than log(1 + labels)", "chance of a T-born label at the end", "effective number of histories in POP"],
                   [[c, " ".join(num(a / b, 2) for a, b in zip(np.mean(q["visit"][A.POP], 0), np.mean(q["visit"][A.SW], 0))) if A.POP in q["visit"] else "-", f"{label(q, A.SW, 'merged')}, {label(q, A.POP, 'merged')}", f"{label(q, A.SW, 'found')}, {label(q, A.POP, 'found')}" if S.CELLS[c].returns else "-",
                     f"{label(q, A.SW, 'labels')}, {label(q, A.POP, 'labels')}", S.LEVELS if S.CELLS[c].returns else S.REGIMES, f"{num(mean(nats(q)), 1)} ({num(min(nats(q)), 1)})", sum(a < -b for a, b in zip(nats(q), bound(q))), num(mean(q["share"]), 2), num(mean(q["kept"]), 0)] for c, q in cells.items()]),
            "## The streams, BRPC's configurations, the times", "", "\"Tuned\" means tuned within the list.  BRPC-pool has BRPC's configuration.  Uniform thetas (u) are drawn on 0.2 to 2.8 of the box 0 to 3; in every cell a theta is drawn again if its largest coordinate distance to an earlier one is below 0.15, or, in A and B, if it is not "
            "identified.  So the spread that came out is not the nominal 0.15 of the c, h and m cells: the sd of a stream's products in a coordinate, within their group.", "",
            *table(["cell", "sd within a group, mean (smallest to largest)", "of the queue's products themselves", "products in the smaller group, by stream"],
                   [[c, f"{num(mean(q['spread']))} ({num(min(q['spread']))} to {num(max(q['spread']))})", num(mean(q["physical"])) if q["physical"] else "-", " ".join(map(str, q["groups"])) if S.CELLS[c].law in "hm" else "-"] for c, q in cells.items()]),
            *table(["cell", "residual variance, mean (smallest to largest); 0.04 is told", "the simulator's share", "BRPC's configuration", "chosen", "inside the list?", "mass outside the box: BRPC, BRPC-pool", "processor seconds: " + ", ".join(A.ARMS), "time of POP / `mix learned`"],
                   [[c, f"{num(mean(q['told']))} ({num(min(q['told']))} to {num(max(q['told']))})", num(mean(q["wrong"]), 2), *((choice["cells"][c]["winner"], choice["source"][c], "inside" if not choice["ends"][c] else "NOT INSIDE: " + "; ".join(choice["ends"][c]), ", ".join(num(mean(q["outside"].get(a, []))) for a in (A.RIVAL, A.POOL))) if theirs(q) else ("not run", "-", "-", "-")),
                     ", ".join(num(mean(q["seconds"].get(a, [])), 0) for a in A.ARMS), num(mean(q["seconds"][A.POP]) / mean(q["seconds"][A.MIX]), 1)] for c, q in cells.items()]),
            f"Numerical breakdowns of BRPC, theta held at its last valid value: {'; '.join(b for q in cells.values() for b in q['broke']) or 'none'}.", "",
            "## What may not be said", "", "A population that is a new model: it is a sticky infinite HMM whose base law is half learned.  That the thetas of real products are alike.  In A and B theta is where the wrong simulator fits best by construction.  BRPC in the cells where its configuration was not tuned (column `chosen`) may be better than here.  "
            "BRPC-pool is our addition to the paper's code, not the authors'; where it is no better than BRPC that does not show that pooling cannot help BRPC.  The cells of a family share the simulator's error, inputs and noise draws, so they are not independent.  That POP costs nothing: a loss of up to the limit can pass a claim.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, hours = gather(Path(out), m)
    tables = {s: compared(cells, s) for s in ("ALL", "RET", "LATE", "FIRST")}
    pool = means(cells)
    n, words = X.claims(tables["ALL"], pool)
    k2, k3, kill = X.kill(tables["ALL"], pool)
    return dict(plain(dict(claims=[n, words], kill=[k2, k3, kill], harm=X.harm(tables["ALL"]), comparisons=tables, means={f"claim {k + 1} | {b}": g for (k, b), g in pool.items()}, cells=cells, choice=choice["cells"], hours=hours, edited=edited)), markdown=text(m, cells, choice, hours, tables, pool, edited))
