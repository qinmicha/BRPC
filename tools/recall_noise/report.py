"""The report of v5.36 (docs/notes/v536_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same
command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v536 as V
from . import scores as C
from . import streams as S

FIELDS = ("ordinary", "runs"), ("large", "large")


def plain(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, tuple) else " | ".join(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]" if g else "none"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


# ------------------------------------------------------------------------------------------------------------ from the records
def gather(out, m: dict) -> dict:
    """dict(cells {cell: dict(theta {way: {arm: {stream: {score: RMSE}}}}, runs {arm: [(runs, told, segments) ..]}, drawn [..])}, plant {emulator: {arm: {redraw: {score: RMSE}}}}, plant_runs, whole)"""
    cells, plant, plant_runs, digests, seconds = {}, {}, {}, {}, 0.0
    for name, (u, emulator) in V.jobs("ours", m["plan"]).items():
        r = V.record(out, name, m)
        noises, many = (A.NOISES[:3], ()) if emulator else (A.NOISES, A.MANY.get(u.cell, ()) if m["plan"]["large"] else ())
        arms = lambda v: [A.name(p, q) for q in v for p in A.PRIORS]
        if r["unit"] != list(u) or list(r["runs"]) != arms(noises) or list(r.get("large", {})) != arms(many) or any(len(v) != (1 if emulator else A.REPETITIONS) for w in ("runs", "large") for v in r.get(w, {}).values()):
            V.fail(f"{name}: not the runs of this job")
        if digests.setdefault(r["digest"], u) != u or (emulator is None and list(digests.values()).count(u) != 1):
            V.fail("two units are the same stream, or a unit is not the same stream twice")
        seconds += r["job_seconds"]
        for way, key in FIELDS:
            for arm, v in r.get(key, {}).items():
                thetas = [w["theta"] for w in v]
                if not np.isfinite(np.array(thetas, float)).all():
                    V.fail(f"{name}: an estimate of {arm} is not a number")
                e = C.errors(thetas, r["truth"], r["segments"])
                if emulator:
                    plant.setdefault(emulator, {}).setdefault(arm, {})[str(u.seed)] = e
                    plant_runs.setdefault(emulator, {}).setdefault(arm, []).append((v, None, r["segments"]))
                else:
                    q = cells.setdefault(u.cell, dict(theta=dict(ordinary={}, large={}), runs={}, rule=[], told=[], drawn=[]))
                    q["theta"][way].setdefault(arm, {})[str(u.seed)] = e
                    if way == "ordinary":
                        q["runs"].setdefault(arm, []).append((v, r["told"], r["segments"]))
        if not emulator:
            q["rule"].append(float(np.mean(r["rule"]))), q["told"].append(sorted({*r["told"]})), q["drawn"].append(r["drawn"])
    return dict(cells=cells, plant=plant, plant_runs=plant_runs, whole=dict(streams=len(digests), hours=seconds / 3600))


def compared(q: dict, ours: str, theirs: str, score: str, way: str = "ordinary"):
    """ours / theirs over the streams of a cell; None: no such runs."""
    a, b = (q["theta"][way].get(k) for k in (ours, theirs))
    return X.ratio([a[s][score] for s in a], [b[s][score] for s in a]) if a and b else None


def halfway(q: dict, prior: str, noise: str, score: str) -> dict:
    """noise / (rule^(1 - SHARE) told^SHARE): below 1, more than SHARE of the told gain is recovered."""
    a, b, c = (q["theta"]["ordinary"][A.name(prior, k)] for k in (noise, "rule", "told"))
    return X.ratio([a[s][score] for s in a], [b[s][score] ** (1 - X.SHARE) * c[s][score] ** X.SHARE for s in a])


def judged(cells: dict) -> tuple:
    """({(first arm, second arm, cell, score): dict(ordinary, large, word)}, {(noise, prior, cell): share test}, the answers); without a cell of the question no answer.  A word in `rows` is that of one
    interval; the answers use the words that the three priors have in common."""
    rows, halves = {}, {}
    pairs = [(A.name(p, q), A.name(p, "rule")) for q in ("learned", "running", "told") for p in A.PRIORS] + [(A.name(p, q), A.name("reset", q)) for q in A.NOISES for p in X.LAWS] + [(A.name(p, "learned"), A.name(p, "running")) for p in A.PRIORS]
    for c in cells:
        for a, b in pairs:
            for s in C.THETA:
                g, l = compared(cells[c], a, b, s), compared(cells[c], a, b, s, "large")
                rows[a, b, c, s] = dict(ordinary=g, large=l, word=X.judged(g, l))
        halves.update({(q, p, c): halfway(cells[c], p, q, "ALL") for q in X.NEW for p in A.PRIORS})
    if any(c not in cells for c in S.CELLS):
        return rows, halves, {}
    get = lambda q, p, c, s="ALL": rows[A.name(p, q), A.name(p, "rule"), c, s]
    borrowed = lambda q, p, c, s: rows[A.name(p, q), A.name("reset", q), c, s]
    share = {q: X.together([X.word(halves[q, p, "R4"]) for p in A.PRIORS]) for q in X.NEW}
    size = lambda r: f" {r['ordinary']['ratio']:.2f}"
    places = {q: [(f"`{p}` {c} {s} against `rule`" + size(get(q, p, c, s)), get(q, p, c, s)["word"]) for c in S.CELLS for p in A.PRIORS for s in X.SCORES] + [(f"`{p}` {c} {s} against `reset`" + size(borrowed(q, p, c, s)), borrowed(q, p, c, s)["word"]) for c in S.CELLS for p in X.LAWS for s in X.SCORES] for q in X.NEW}
    return rows, halves, X.answers(
        {(q, c): X.together([get(q, p, c)["word"] for p in A.PRIORS]) for q in X.NEW for c in X.FEW}, dict(share, told=X.together([get("told", p, "R4")["word"] for p in A.PRIORS])),
        {(q, l, c): borrowed(q, l, c, "RET")["word"] for q in X.NEW for l in X.LAWS for c in S.CELLS},
        {(q, p): X.within(get(q, p, X.MANY)["ordinary"], get(q, p, X.MANY)["large"]) for q in X.NEW for p in A.PRIORS}, {(q, p): get(q, p, X.MANY)["word"] for q in X.NEW for p in A.PRIORS},
        {q: [k for k, w in v if w == X.WORSE] for q, v in places.items()}, {q: [k for k, w in v if w in (X.WITHHELD, X.NOTHING)] for q, v in places.items()},
        {(p, c): rows[A.name(p, "learned"), A.name(p, "running"), c, "ALL"]["word"] for c in S.CELLS for p in A.PRIORS}, {q: tuple(c for c in S.CELLS if get(q, "reset", c)["large"] is None) for q in X.NEW})


def behaviour(sets: list) -> dict:
    """Of an arm over the streams: the variance's law, the changes, the bins of the change forecasts."""
    c = [C.change(v, seg) for v, _, seg in sets]
    out = dict(change={k: float(np.nanmean([v[k] for v in c])) for k in c[0]}, bins=np.sum([C.bins(v) for v, _, _ in sets], 0).tolist())
    if sets[0][1] is not None:
        w = [C.variance(v, told, seg) for v, told, seg in sets]
        out["variance"] = {k: [float(np.exp(np.mean([np.log(v[k][0]) for v in w if k in v]))), float(np.mean([v[k][1] for v in w if k in v]))] for k in ("early", "late") if any(k in v for v in w)}
    return out


def mean(e: dict, score: str) -> float:
    return float(np.mean([v[score] for v in e.values()])) if e else math.nan


def pooled(plant: dict) -> dict:
    """{"A": .., "E": ..}: the errors under E are the geometric mean over its ensembles, redraw by redraw."""
    out, E = {k: v for k, v in plant.items() if k == "A"}, [k for k in plant if k != "A"]
    if E:
        out["E"] = {arm: {s: {k: float(np.exp(np.mean([np.log(plant[e][arm][s][k]) for e in E]))) for k in C.THETA} for s in plant[E[0]][arm]} for arm in plant[E[0]]}
    return out


# ------------------------------------------------------------------------------------------------------------ text
def of_answers(answers: dict) -> list:
    """The two noise laws side by side."""
    say = lambda v: v[0] + (f".  {v[1]}" if v[1] else "")
    twin = {q: q.replace("`learned`", "`running`") for q in answers if "`learned`" in q and q.replace("`learned`", "`running`") in answers}
    return table(["question", *(f"`{q}`" for q in X.NEW)], [[q.replace(" `learned`", ""), say(answers[q]), say(answers[r])] for q, r in twin.items()]) + [line for q, v in answers.items() if q not in twin and q not in twin.values() for line in (f"**{q}:** {say(v)}", "")]


def of_cell(c: str, q: dict, rows: dict, acts: dict) -> list:
    both = lambda a, b, s: "; ".join(span(rows[a, b, c, s][w]) for w, _ in FIELDS if rows[a, b, c, s][w])
    n = A.name
    return [f"### {c}: {X.WHERE[c]}", "", *table(["arm", *C.THETA, "recorded changes, 14 true"], [[f"`{a}`", *("; ".join(num(mean(q["theta"][w].get(a, {}), s)) for w, _ in FIELDS if q["theta"][w].get(a)) for s in C.THETA), num(acts[a]["change"]["recorded"], 1)] for a in q["theta"]["ordinary"]]),
            *table(["ratio", *(f"{k}, `{p}`" for k in ("ALL", "RET") for p in A.PRIORS)], [[f"`{x}` / `{y}`", *(both(n(p, x), n(p, y), s) for s in ("ALL", "RET") for p in A.PRIORS)] for x, y in (("learned", "rule"), ("running", "rule"), ("told", "rule"), ("learned", "running"))]),
            *table(["ratio on RET", *(f"`{k}`" for k in A.NOISES)], [[f"`{p}` / `reset`", *(both(n(p, k), n("reset", k), "RET") for k in A.NOISES)] for p in X.LAWS])]


def of_share(cells: dict, rows: dict, halves: dict) -> list:
    log = lambda q, p, c: math.log(rows[A.name(p, q), A.name(p, "rule"), c, "ALL"]["ordinary"]["ratio"])
    part = lambda q, p, c: num(log(q, p, c) / log("told", p, c), 2) if log("told", p, c) else "-"
    return table(["cell", "prior", "`told` / `rule`", *(f"`{q}`: share; ratio to the half-way point" for q in X.NEW)], [[c, p, num(math.exp(log("told", p, c))), *(f"{part(q, p, c)}; {span(halves[q, p, c])}" for q in X.NEW)] for c in cells for p in A.PRIORS])


def of_acts(acts: dict) -> list:
    rows = []
    for c, v in ((c, v) for c, v in acts.items() if c in S.CELLS):
        for a, b in ((a, b) for a, b in v.items() if a.startswith("theta")):
            w, sure = b.get("variance", {}), b["bins"][-1]
            f = lambda k: f"{num(w[k][0], 2)}{', ' + num(100 * w[k][1], 0) + ' %' if a.endswith('learned') else ''}" if k in w else "-"
            rows.append([c, f"`{a}`", f("early"), f("late"), *(num(b["change"][k], 2 if k != "elsewhere" else 3) for k in ("true", "after", "elsewhere")), f"{int(sure[2])} of {int(sure[0])}"])
    return table(["cell", "arm", "s^2 / truth in batches 1-2 of a regime; `learned`: how often its 90 % interval has it", "later batches", "P(birth) at a true change", "one batch later", "elsewhere", "P(birth) above 0.9: how many were true"], rows)


def text(m: dict, g: dict, rows: dict, halves: dict, answers: dict, acts: dict, edited: dict) -> str:
    cells, whole = g["cells"], g["whole"]
    out = [f"# {V.VERSION}: does learning the residual variance online repair the filter at few rows?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {whole['streams']} streams, {whole['hours']:.1f} processor hours.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    n = len(S.CELLS) * len(X.SCORES) * (len(A.PRIORS) + len(X.LAWS))
    out += ["## The answers", "", *([*of_answers(answers), f"`{X.ALONE}` ordinary runs alone: no large runs of both arms.  " + "; ".join(f"{c}: {w}" for c, w in X.WHERE.items()) + ".", ""] if answers else ["None: not every cell of the question is here.", ""])]
    out += [f"HARM: {n} plain 95 % intervals for each noise law, unadjusted; with no difference anywhere about {n * X.LEVEL / 2:.0f} would be called harm by chance on average, an expected count and no ceiling (fewer where large runs must agree).  Loss bounds are about geometric mean ratios.  Q4 gives a word for `learned` and `running`; the same ratios under `rule` and `told` are in the tables without one.  \"Not shown\" is not \"none\".", "",
            "## Numbers", "", "Mean RMSE of theta, box units (0 to 3), and paired ratios with 95 % intervals: ordinary runs; large runs where there are any.  LATE and FIRST as ratios are in report.json.  RET: the first two batches of returns; LATE: their other eight; FIRST: the first two of new regimes; ALL: all batches.", ""]
    for c in cells:
        out += of_cell(c, cells[c], rows, acts[c])
    if cells:
        out += ["### Share of the told gain on ALL, on logarithms", "", "`told` has here the residual variance of each regime's own level; v5.35's benchmark had one number for a stream.  They differ, and the shares are of the stronger one.  Where `told` / `rule` is near 1 a share means little.", "", *of_share(cells, rows, halves)]
    out += ["### The noise and the changes with the prior `theta`, ordinary runs, no word (the others are in report.json)", "", *of_acts(acts)]
    if g["plant"]:
        v = pooled(g["plant"])
        out += ["## The old plant rows, 4 rows a batch: EXPLORATORY, no word", "", "The 1,200 rows were used by many earlier versions and by their design; these numbers support no claim.  They cannot test the floor of `learned` either: it was added after redraw 1080 of these same rows had been seen.  Ratios are geometric means without intervals: redraws of the same rows are not independent.  One run an arm; E: per redraw the geometric mean over its ensembles.  Minutes.", "",
                *table(["emulator", "arm", *C.THETA, "recorded changes"], [[e, f"`{a}`", *(num(mean(r, s), 3) for s in C.THETA), num(float(np.mean([acts[f"PLANT {k}"][a]["change"]["recorded"] for k in g["plant"] if (k == "A") == (e == "A")])), 1)] for e, w in v.items() for a, r in w.items()]),
                *table(["emulator", "ratio", *C.THETA], [[e, f"`{p} {q}` / `{p} rule`", *(num(X.ratio([w[A.name(p, q)][s][k] for s in w[A.name(p, q)]], [w[A.name(p, "rule")][s][k] for s in w[A.name(p, q)]])["ratio"]) for k in C.THETA)] for e, w in v.items() for q in X.NEW for p in A.PRIORS])]
    if cells:
        out += ["## The streams", "", *table(["cell", "`rule`'s s^2, mean", "true residual variance, mean of the levels", "largest / smallest level of a stream, mean", "levels refused"], [[c, num(float(np.mean(q["rule"]))), num(float(np.mean([np.mean(v) for v in q["told"]]))), num(float(np.mean([v[-1] / v[0] for v in q["told"]])), 2),
                                                                                                                                        f"{sum(v['refused'] for v in q['drawn'])} of {sum(v['levels'] for v in q['drawn'])}"] for c, q in cells.items()])]
    out += ["## What may not be said", "", "Nothing about drift, other numbers of rows, approximate returns, rows whose errors depend on each other, or a real plant.  Not that `told` is a bound: it is the filter with the true number, no optimum.  Not that the intervals of the variance are calibrated outside these cells.  "
            "Not that one noise law is as good as the other where Q5 says UNDECIDED.  Not that the plant rows confirm the floor of `learned`: they led to it.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    g = gather(Path(out), m)
    rows, halves, answers = judged(g["cells"])
    acts = {**{c: {a: behaviour(v) for a, v in q["runs"].items()} for c, q in g["cells"].items()}, **{f"PLANT {e}": {a: behaviour(v) for a, v in w.items()} for e, w in g["plant_runs"].items()}}
    keep = {c: {k: v for k, v in q.items() if k != "runs"} for c, q in g["cells"].items()}
    return dict(plain(dict(answers=answers, comparisons=rows, halfway=halves, cells=keep, plant=g["plant"], behaviour=acts, whole=g["whole"], edited=edited)), markdown=text(m, g, rows, halves, answers, acts, edited))
