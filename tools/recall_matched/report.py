"""The report of v5.52 (docs/notes/v552_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md names the
files that changed since the launch."""
from __future__ import annotations

import math

import numpy as np

from tools.recall_direct.report import num, plain, table

from . import arms as A
from . import readings as X
from . import run_v552 as V
from . import streams as S
from .filters import FORGETS, POP

D, G, MAIN, BRPC = A.DETECTED, A.GIVEN, A.MAIN, A.BRPC
STEPS = ((MAIN, POP), (MAIN, "Flat"), ("Flat", FORGETS), (FORGETS, POP))      # the first is the product of the other three
LEVELS = (("mae", "EARLY"), ("mae", "ALL"), ("mae", "LATE"), ("mae", "FIRST"), ("mae", "VISIT"), ("mae", "ALIKE"), ("rmse", "EARLY"), ("rmse", "ALL"), ("forecast", "ALL"), ("forecast", "EARLY"))
WHAT = dict(mae="theta MAE", rmse="theta RMSE", forecast="forecast RMSE")


def seeds(out, m: dict) -> dict:
    """{seed: its jobs in dropped.txt}: left out of every cell and reading"""
    given_up, plan = V.dropped(out), V.jobs("test", m["plan"])
    return {s: [n for n in given_up if plan[n].seed == s] for s in sorted({plan[n].seed for n in given_up})}


def gather(out, m: dict) -> tuple:
    """({reading: {arm: {(score, place): {cell: {seed: value}}}}}, {reading: {cell: {"last": {kind: ..}, "early": {"1", "2": ..}}}} sums of scores.summed, {reading: {cell: [restarts, true changes, true changes met within two batches]}}, processor hours)"""
    e, found, starts, seen, hours = {}, {}, {}, set(), 0.0
    out_of = seeds(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        if u.seed in out_of:
            continue
        r = V.record(out, name, m)
        want = {D: {*A.ARMS}, G: {*A.ARMS}} if S.full(u) else {D: {*A.ARMS} - {FORGETS}}
        if r["unit"] != list(u) or r["setting"] != [A.DETECTOR, A.FORM, *A.SETTING] or {k: {*v} for k, v in r["errors"].items()} != want:
            V.fail(f"{name}: not the runs of this job")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        for k, arms in r["errors"].items():
            for a, v in arms.items():
                for s, p in LEVELS:
                    if v[s][p] is not None:
                        e.setdefault(k, {}).setdefault(a, {}).setdefault((s, p), {}).setdefault(u.cell, {})[str(u.seed)] = v[s][p]
            f = r["family"][k]
            for part, v in (("last", f["matches"]), ("early", f["early"])):
                for kind, q in v.items():
                    t = found.setdefault(k, {}).setdefault(u.cell, {}).setdefault(part, {}).setdefault(kind, {})
                    for n, x in q.items():
                        t[n] = t.get(n, 0) + x if isinstance(x, int) else [a + b for a, b in zip(t.get(n, [0, 0.0]), x)]
            true = [a for a, *_ in r["segments"]][1:]
            t = starts.setdefault(k, {}).setdefault(u.cell, [0, 0, 0])
            for i, x in enumerate((len(f["restarts"]), len(true), sum(any(c <= b < c + S.EARLY for b in f["restarts"]) for c in true))):
                t[i] += x
    return e, found, starts, hours


def logs(e: dict, reading: str, a: str, b: str, key: tuple) -> dict:
    """{cell: {seed: log(a / b)}} on the streams that have both"""
    x, y = (e.get(reading, {}).get(k, {}).get(key, {}) for k in (a, b))
    return {c: {s: math.log(v / y[c][s]) for s, v in q.items() if s in y[c]} for c, q in x.items() if c in y}


def text(m: dict, e: dict, found: dict, starts: dict, hours: float, prime: dict, edited: dict, gone: dict) -> str:
    key, cells = ("mae", "EARLY"), [c for c in S.CELLS if c in e[D][POP][("mae", "ALL")]]
    R = lambda reading, a, b, k, group: X.show(X.pooled(logs(e, reading, a, b, k), group))
    far = lambda v: num(float(np.mean([*v.values()]))) if v else "-"
    said = lambda cls, g: f"{X.show(g)} {X.WORDS[cls](g)}" if cls in X.WORDS else X.show(g)
    where = [("dynamic, all four", X.GROUPS[S.DYNAMIC], S.DYNAMIC), ("static, all four", X.GROUPS[S.STATIC], S.STATIC), *((f"{k}, {n} rows", tuple(c for c in g if S.CELLS[c].rows == n), k) for k, g in X.GROUPS.items() for n in S.ROWS),
             *((c, (c,), S.SCENES[S.CELLS[c].scene]) for c in cells)]
    told = {c: {*v} for c, v in e.get(G, {}).get(POP, {}).get(("mae", "ALL"), {}).items()}        # the streams that have `given`
    same = lambda reading, a, b, k, group: X.show(X.pooled({c: {s: x for s, x in v.items() if s in told.get(c, ())} for c, v in logs(e, reading, a, b, k).items()}, group))
    parts = {**dict(zip((S.DYNAMIC, S.STATIC), ((k, prime[k]) for k in (S.DYNAMIC, S.STATIC)))), **{n: (k, X.pooled(logs(e, D, MAIN, POP, key), g)) for n, g, k in where[2:] if k in X.WORDS}}
    out = [f"**{X.verdict(prime[S.DYNAMIC], prime[S.STATIC])[1]}**", "", f"**{X.conflicts(parts)}**", "", f"# {V.VERSION}: entrance recall against POP", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}; criteria: {V.CRITERIA}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours.  Entrance: {A.SETTING.name}, detector {A.DETECTOR}, form {A.FORM}.  "
           f"R: theta MAE of the first arm over the second in the first two batches of a return, counted from the true change; geometric mean over streams, cells with equal weight, 95 % interval.  Single intervals, not adjusted for their number.  Synthetic, one parameter.", ""]
    if gone:
        out += [f"Seeds left out of every cell because a job failed for good: {'; '.join(f'{s} ({chr(44).join(v)})' for s, v in gone.items())}.  " + (f"More than {X.MOST}: NO VERDICT." if len(gone) > X.MOST else ""), ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    rows = []
    for name, g, cls in where:
        a, b = (X.pooled(logs(e, r, MAIN, POP, key), g) for r in (D, G))
        rows.append([name, a["n"], said(cls, a), b["n"], same(D, MAIN, POP, key, g), X.show(b), R(D, MAIN, BRPC, key, g), R(D, POP, BRPC, key, g)])
    out += ["## Entrance / POP in the early revisit", "", "The verdict is the first two lines under `detected`; every other word describes a part and decides nothing.  `given` is to be compared with `detected` on the same streams, the column before it.  Under `given` POP knows the change before it forecasts the batch, "
            "Entrance restarts after it; and POP may not open a label where theta moves inside a segment.", "",
            *table(["where", "streams", "detected", "streams with both", "detected, these", "given, these", "detected: Entrance / BRPC", "detected: POP / BRPC"], rows)]
    pairs = (("mae", "ALL"), ("mae", "LATE"), ("mae", "FIRST"), ("mae", "VISIT"), ("forecast", "ALL"), ("rmse", "EARLY"), ("rmse", "ALL"))
    out += ["## Entrance / POP beside the main score, detected", "", "FIRST: the first two batches of a regime never seen; VISIT: all of such a visit.  POP's forecast has no discrepancy, so its RMSE against Y says nothing about theta.", "",
            *table(["where", *(f"{WHAT[s]} {p}" for s, p in pairs)], [[n, *(R(D, MAIN, POP, k, g) for k in pairs)] for n, g, _ in where])]
    out += ["## Where the ratio comes from", "", f"On the streams with every arm.  Entrance / POP = (what the history brings to Entrance) x (the two estimators without a history) x (POP without its memory / POP).  A description, no separation of causes: the arms differ in more than one thing.", ""]
    for reading in (D, G):
        out += [f"{reading}:", "", *table(["where", *(f"{a} / {b}" for a, b in STEPS)], [[n, *(same(reading, a, b, key, g) for a, b in STEPS)] for n, g, _ in where])]
    out += ["## Entrance against the arms of its own family", "", "Early revisit.", ""]
    others = [a for a in A.FAMILY if a != MAIN]
    for reading in (D, G):
        out += [f"{reading}:", "", *table(["where", *(f"/ {a}" for a in others)], [[n, *(R(reading, MAIN, a, key, g) for a in others)] for n, g, _ in where])]
    for s, p in LEVELS:
        for reading in (D, G):
            at = e.get(reading, {})
            here = [c for c in cells if c in at.get(POP, {}).get((s, p), {})]
            if here:
                out += [f"## {WHAT[s]}, {p}, {reading}", "", *table(["cell", *A.ARMS], [[c, *(far(at.get(a, {}).get((s, p), {}).get(c, {})) for a in A.ARMS)] for c in here])]
    share = lambda a, b: f"{a / b:.2f}" if b else "-"
    mean = lambda q, x: num(q[x][1] / q[x][0]) if q[x][0] else "-"
    columns = ("wrong", "inside", "place", "theta", "loan", "true")
    out += ["## Matches of Entrance", "", "matched: share of the searches that kept an entrance; wrong: weight on entrances of another regime; inside: weight on entrances after a segment's first batch; place: batches between the matched and the true phase, among entrances of the right regime; "
            "theta: weighted distance between the thetas; loan: distance of the weighted theta; true: weighted distance of the true curves.  after: the batch after the true change; searched: share of these batches in which Entrance searched at all, it does so in the first m batches after a restart.", ""]
    for reading in (D, G):
        out += [f"In the early revisit, {reading}:", "", *table(["cell", "after", "batches", "searched", "matched", *columns],
                                                                [[c, k, q["batches"], share(q["searches"], q["batches"]), share(q["matched"], q["searches"]), *(mean(q, x) for x in columns)] for c, v in found.get(reading, {}).items() for k, q in v["early"].items() if q["batches"]])]
    for reading in (D, G):
        out += [f"The last search of every segment of its own, {reading}:", "", *table(["cell", "restarts / true changes", "changes met within two batches", "the segment is a", "searches", "matched", *columns],
                                         [[c, share(starts[reading][c][0], starts[reading][c][1]), share(starts[reading][c][2], starts[reading][c][1]), k, q["searches"], share(q["matched"], q["searches"]), *(mean(q, x) for x in columns)]
                                          for c, v in found.get(reading, {}).items() for k, q in v.get("last", {}).items()])]
    return "\n".join(out) + "\n"


def make(out, m: dict, edited: dict) -> dict:
    e, found, starts, hours = gather(out, m)
    gone = seeds(out, m)
    prime = {k: dict(X.NAN) if len(gone) > X.MOST else X.pooled(logs(e, D, MAIN, POP, ("mae", "EARLY")), g) for k, g in X.GROUPS.items()}
    levels = {k: {a: {f"{s} {p}": q for (s, p), q in v.items()} for a, v in arms.items()} for k, arms in e.items()}
    return plain(dict(outcome=X.verdict(prime[S.DYNAMIC], prime[S.STATIC])[0], primary=prime, levels=levels, matches=found, restarts=starts, hours=hours, markdown=text(m, e, found, starts, hours, prime, edited, gone), dropped=gone))
