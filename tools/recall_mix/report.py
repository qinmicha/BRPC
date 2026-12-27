"""The report of v5.34 (docs/notes/v534_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the same
command; report.md names the files that changed since the launch.  Tables and ratios are v5.32's functions."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from tools.recall_prior import report as T
from tools.recall_prior import scores

from . import arms as A
from . import readings as X
from . import run_v534 as V
from . import streams as S

num, span = T.num, T.span


def complete(name: str, r: dict) -> None:
    """Two repetitions of each kind for every arm, each with a finite estimate for every batch and coordinate; else no reading."""
    shape = np.shape(r["truth"])
    for v in (*r["runs"].values(), *r["large"].values()):
        if len(v) != A.REPETITIONS or any(np.shape(q["theta"]) != shape or not np.isfinite(np.array(q["theta"], float)).all() for q in v):
            V.fail(f"{name}: not {A.REPETITIONS} repetitions with finite estimates, no reading")


def gather(out, m: dict) -> tuple:
    """(theta {cell: {way: {arm: {stream: {score: RMSE}}}}}, probability {cell: {arm: scores}}, facts); ways: ordinary, large."""
    theta, runs, digests, seconds = {}, {}, set(), 0.0
    for name, u in V.jobs("ours", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or list(r["runs"]) != list(A.ARMS) or list(r["large"]) != list(A.MANY):
            V.fail(f"{name}: not the runs of this job")
        complete(name, r)
        digests.add(r["digest"])
        for way, key in (("ordinary", "runs"), ("large", "large")):
            for arm, v in r[key].items():
                theta.setdefault(u.cell, {}).setdefault(way, {}).setdefault(arm, {})[u.name] = scores.errors([q["theta"] for q in v], r["truth"], r["segments"])
        for arm, v in r["runs"].items():
            runs.setdefault(u.cell, {}).setdefault(arm, []).extend(v)
        seconds += r["job_seconds"]
    n = len(V.jobs("ours", m["plan"]))
    if len(digests) != n:
        V.fail("two units are the same stream")
    return theta, {c: {a: T.together(r) for a, r in v.items()} for c, v in runs.items()}, dict(streams=n, hours=seconds / 3600)


def judged(theta: dict, planned: dict) -> tuple:
    """planned {cell: number of streams}: a decisive contrast with another number stops the report."""
    rows = [dict(cell=c, score=s, ordinary=T.contrast(theta, c, "ordinary", X.PAIR, s), large=T.contrast(theta, c, "large", X.PAIR, s)) for c, s in X.PARTS]
    for r in rows:
        if any(r[w]["n"] != planned.get(r["cell"], 0) for w in ("ordinary", "large")):
            V.fail(f"{r['score']} in {r['cell']}: not the planned number of streams, no reading")
        r["word"] = X.word((r["cell"], r["score"]), r["ordinary"], r["large"])
    return rows, X.answer({(r["cell"], r["score"]): r["word"] for r in rows})


def text(m: dict, theta: dict, prob: dict, facts: dict, rows: list, answer: tuple, edited: dict) -> str:
    cells = list(theta)
    out = [f"# {V.VERSION}: is the mixed prior (`both`) better than the present one (`ours`)?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {facts['streams']} different streams, {facts['hours']:.1f} processor hours.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += [f"**{answer[0]}.** {answer[1]}  Which law becomes the main method is the owner's decision.", ""]
    out += T.table(["part", "`both` / `ours`", "limit of the upper end", "ordinary runs, 95 %", "median; below 1", "large runs, 95 %", "word"],
                   [["a" if (r["cell"], r["score"]) == X.PARTS[0] else "b", f"{r['score']} in {r['cell']}", "below 1" if (r["cell"], r["score"]) == X.PARTS[0] else f"at most {X.MARGIN:.2f}", span(r["ordinary"]),
                     f"{num(r['ordinary']['median'])}; {r['ordinary']['below']} of {r['ordinary']['n']}", span(r["large"]), r["word"]] for r in rows])
    out += [f"{X.HELD}: ordinary and large runs both keep the limit.  {X.WITHHELD}: only one of them does; that counts as not held.  All parts are needed, so nothing is adjusted.  Holding (b) means \"at most "
            f"{round(100 * (X.MARGIN - 1))} % worse\", not \"as good\".", "", "## Theta, mean RMSE over the streams, box units (0 to 3)", ""]
    out += T.table(["cell", "arm", *(f"{s}, {w}" for s in T.SCORES for w in ("ordinary", "large"))], [[c, f"`{a}`", *(num(T.mean(theta, c, w, a, s)) for s in T.SCORES for w in ("ordinary", "large"))] for c in cells for a in A.ARMS])
    out += ["RET: the first two batches of returns.  FIRST: of first visits, without the opening regime.  ALL: all batches.", "", "## Beside it, no word", "", "Ordinary runs:", "",
            *T.of_pairs(theta, cells, (X.PAIR, ("both", "pooled"), ("both", "reset"), ("ours", "pooled"), ("ours", "reset")), "ordinary"), "Large runs:", "", *T.of_pairs(theta, cells, (X.PAIR,), "large"),
            "## Probabilities, ordinary runs", "", *T.of_probabilities(prob, cells), "## What stays untested", "",
            "Masked regimes (v5.33), approximate returns, plants, responses, other numbers of rows or parameters, other weights than 1/4, 1/4, 1/2.  Not that recognition or mixing is new.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    units = [S.Unit(*u) for u in m["plan"]["units"]]
    if not m["development"] and (units != S.units(True) or m["plan"]["batches"]):
        V.fail("not the streams of the specification, no reading")
    theta, prob, facts = gather(Path(out), m)
    rows, answer = judged(theta, {c: sum(u.cell == c for u in units) for c in S.CELLS})
    return dict(T.plain(dict(answer=answer, parts=rows, theta=theta, probabilities=prob, facts=facts, edited=edited)), markdown=text(m, theta, prob, facts, rows, answer, edited))
