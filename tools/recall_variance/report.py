"""The report of v5.44 (docs/notes/v544_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, said, table

from . import arms as A
from . import readings as X
from . import run_v544 as V
from . import streams as S

mean = lambda v: float(np.mean(list(v)))


def error(v) -> float:
    """standard error of the mean"""
    v = list(v)
    return float(np.std(v, ddof=1) / len(v) ** 0.5) if len(v) > 1 else float("nan")


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {arm: {stream: RMSE on ALL}}, split {arm: {stream: arms.split}}, seconds {arm: [..]}, told, variance: SW one's at the end, edges: its weights on the lowest and the highest value of the grid then, broke)}, choice, hours)"""
    cells, seen, hours, choice = {}, set(), 0.0, V.fixed(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        r, k = V.record(out, name, m), str(u.seed)
        if r["unit"] != list(u) or tuple(r["runs"]) != A.ARMS or any(len(v) != 1 for v in r["runs"].values()) or r["configs"] != V.configs(choice, u.cell) or r["pick"] != V.sha256(Path(out) / "pick.json"):
            V.fail(f"{name}: not the runs of this job, or made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={}, split={}, seconds={}, told=[], variance=[], edges=[], broke=[]))
        for arm, v in r["runs"].items():
            kind = choice["cells"][u.cell][{A.RIVAL: "tuned", A.HELD: "held"}[arm]]["winner"].rsplit(", ", 1)[1] if arm in (A.RIVAL, A.HELD) else None
            q["errors"].setdefault(arm, {})[k] = e = (V.V40.rival_errors(v, r["truth"], r["segments"])[kind] if kind else V.errors([v[0]["theta"]], r["truth"], r["segments"]))["ALL"]
            if not np.isfinite(e):
                V.fail(f"{name}: an error of {arm} is not a number")
            if not kind:
                q["split"].setdefault(arm, {})[k] = A.split(v[0], r["segments"])
            elif v[0]["broke"]:
                q["broke"].append(f"{name} {arm}")
            q["seconds"].setdefault(arm, []).append(v[0]["seconds"])
        q["told"] += r["told"][::S.LENGTH]
        q["variance"].append(r["runs"][A.ONE][0]["variance"][-1])
        q["edges"].append([r["runs"][A.ONE][0]["last"][k] for k in (0, -1)])
    return cells, choice, hours


def pairs(cells: dict) -> dict:
    """{(cell, arm): SW / arm on ALL}"""
    return {(c, a): X.compare(dict(ordinary=q["errors"]), A.SW, a) for c, q in cells.items() for a in A.ARMS if a != A.SW}


def ones(cells: dict) -> dict:
    """{cell: SW one / SW on ALL}, of the kill rule"""
    return {c: X.compare(dict(ordinary=q["errors"]), A.ONE, A.SW)["ordinary"] for c, q in cells.items()}


def text(m: dict, cells: dict, choice: dict, hours: float, rows: dict, one: dict, labels: dict, edited: dict) -> str:
    out = [f"**{X.killed(one)[1]}**", "", f"**{X.claims({c: rows[c, A.FIXED]['ordinary'] for c in cells}, labels)[1]}**", "", f"**{X.harm(rows)}**", "", f"# {V.VERSION}: the residual variance decides how many regimes the filter sees", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  Synthetic streams, theta alone.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    get = lambda c, a, k: mean(v[k] for v in cells[c]["split"][a].values())
    own = {c: X.compare(dict(ordinary=q["errors"]), A.HELD, A.RIVAL) for c, q in cells.items()}
    three = (A.SW, A.ONE, A.FIXED)
    out += ["## Theta on ALL", "", "Ratios of RMSE, paired by stream; below 1 is better for the arm on top.  BRPC: a reading, no claim.", "",
            *table(["cell", "streams", "SW / `SW noise`", "`SW one` / SW", "SW / `BRPC`", "SW / `BRPC noise`", "`BRPC noise` / `BRPC`"], [[c, len(q["errors"][A.SW]), said(rows[c, A.FIXED]), f"{X.span(one[c]) if X.known(one[c]) else num(one[c]['ratio'])}", said(rows[c, A.RIVAL]), said(rows[c, A.HELD]), said(own[c])] for c, q in cells.items()]),
            *table(["RMSE, box units 0 to 3", *(f"`{a}`" for a in A.ARMS)], [[c, *(num(mean(q["errors"][a].values())) for a in A.ARMS)] for c, q in cells.items()]),
            "## How many regimes the filter sees", "", "Labels: the filter's mean number at the end of the stream, averaged over the streams, +- its standard error.  No cap is reached: a history may have a label for every batch.  P(change): mean probability of a change in the batches without one; beside it, at the true changes.  Too many labels in one stream and too few in another cancel in the claim's average, not in the distance.", "",
            *table(["cell", "true", *(f"labels `{a}`" for a in three), "mean distance from the truth, SW", *(f"P(change) away from changes `{a}`" for a in three), *(f"at changes `{a}`" for a in three)],
                   [[c, labels[c][0], *(f"{num(get(c, a, 'labels'), 2)} +- {num(error(v['labels'] for v in cells[c]['split'][a].values()), 2)}" for a in three), num(mean(abs(v["labels"] - labels[c][0]) for v in cells[c]["split"][A.SW].values()), 2), *(num(get(c, a, "inside")) for a in three), *(num(get(c, a, "at"), 2) for a in three)] for c in cells]),
            "## The variance, in units of the noise's", "", *table(["cell", "true residual variance of a regime, mean (smallest to largest)", "`SW one` at the end", "its weight on the lowest value of the grid, mean; largest", "on the highest", "`BRPC`: sigma^2"],
                   [[c, f"{num(mean(q['told']) / A.NOISE ** 2, 1)} ({num(min(q['told']) / A.NOISE ** 2, 1)} to {num(max(q['told']) / A.NOISE ** 2, 1)})", num(mean(q["variance"]) / A.NOISE ** 2, 1), *(f"{num(mean(v[k] for v in q['edges']))}; {num(max(v[k] for v in q['edges']))}" for k in (0, 1)),
                     (lambda s: num(s ** 2 / A.NOISE ** 2, 1) if isinstance(s, float) else s)(V.walk.BY_NAME[V.V40.config_of(choice["cells"][c]["tuned"]["winner"])].noise)] for c, q in cells.items()]),
            "## BRPC's configurations and the times", "", *table(["cell", "", "chosen for ALL", "where", "inside its list?"], [[c, k, choice["cells"][c][k]["winner"], choice["source"][c][k], "inside" if not choice["ends"][c][k] else "NOT INSIDE: " + "; ".join(choice["ends"][c][k])] for c in cells for k in ("tuned", "held")]),
            "\"Tuned\" means tuned within its list.  At the usual error it is v5.43's choice, made on streams whose levels passed the screen at the usual error alone.", "",
            *table(["processor seconds of a run", *(f"`{a}`" for a in A.ARMS)], [[c, *(num(mean(q["seconds"][a]), 0) for a in A.ARMS)] for c, q in cells.items()]),
            f"Numerical breakdowns of BRPC, theta held at its last valid value: {'; '.join(b for q in cells.values() for b in q['broke']) or 'none'}.", "",
            "## What may not be said", "", "Scores are against the generating theta, a checked local least-squares minimum; that no better fit exists is not proved.  That the variance sets the number of labels is a heuristic; this study is the evidence.  Nothing about real plants, the forecast of the response, batches of other sizes, errors of another shape, or levels that the screen refuses at four times the error, which in family A are nearly all.  `SW noise` is this study's device, not a rival's code.  One ordinary run an arm, no large ones.  "
            "The cells of a family share their streams' levels and noise, so they are not independent.  Not that two methods are equal where neither is better.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, hours = gather(Path(out), m)
    rows = pairs(cells)
    one = ones(cells)
    labels = {c: (S.CHANGES + 1 - S.CELLS[c].returns, *(mean(v["labels"] for v in q["split"][a].values()) for a in (A.SW, A.FIXED))) for c, q in cells.items()}
    return dict(plain(dict(kill=X.killed(one), claims=X.claims({c: rows[c, A.FIXED]["ordinary"] for c in cells}, labels), harm=X.harm(rows), one=one, labels=labels, comparisons=rows, cells=cells, choice=choice["cells"], hours=hours, edited=edited)),
                markdown=text(m, cells, choice, hours, rows, one, labels, edited))
