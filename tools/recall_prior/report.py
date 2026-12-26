"""The report of v5.32 (docs/notes/v532_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the same
command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import laws, scores
from . import readings as X
from . import run_v532 as V
from . import streams as S

SCORES = ("RET", "FIRST", "ALL")
SILENT = "does not say"
OLD = ("Everything on R4 is EXPLORATORY and never evidence for the paper's final claim: about fifteen earlier versions (v5.8, v5.15 to v5.23, v5.25, v5.26, v5.28 to v5.30) used its 1,200 rows, the form "
       "of the filter and of the jump law was developed on them, and E was chosen on them.")
KINDS = dict(hazard_bins="forecast h_t, before the batch", change_bins="probability of a change, after the batch", return_bins="probability of a return to state k, after the batch, one entry per state in the archive")


def plain(x):
    if isinstance(x, dict):
        return {" ".join(map(str, k)) if isinstance(k, tuple) else str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


# ------------------------------------------------------------------------------------------------------------ from the records
def together(runs: list) -> dict:
    """The probability scores of some runs of one arm: mean scores, bins added up, false returns as [how many, visits]."""
    share = lambda v: [int(sum(v)), len(v)]
    add = lambda k: None if runs[0][k] is None else np.sum([r[k] for r in runs], 0).tolist()
    mean = lambda k: None if runs[0][k] is None else float(np.mean([r[k] for r in runs]))
    return dict(brier=mean("brier"), which=mean("which"), label=None if runs[0]["label"] is None else share([v for r in runs for v in r["label"]]),
                at_first=share([v for r in runs for v in r["estimate"][scores.FIRST]]), at_return=share([v for r in runs for v in r["estimate"][scores.RETURN]]), **{k: add(k) for k in KINDS})


def gather(out, m: dict) -> tuple:
    """(theta {cell: {way: {arm: {stream: {score: RMSE}}}}}, probability {cell: {arm: together}}, facts).  Cells: C, K, N, "R4 E", "R4 A"; ways: ordinary, large; on R4 particles, grid.  A stream of
    "R4 E" is one redraw under one ensemble."""
    theta, runs, digests, pairs, seconds = {}, {}, {}, {}, 0.0
    for name, (u, e) in V.jobs("ours", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or r.get("emulator") != e or list(r["runs"]) != list(laws.ARMS):
            V.fail(f"{name}: not the runs of this job")
        digests.setdefault(u.name, set()).add(r["digest"])
        cell = u.cell if e is None else f"{u.cell} {e[0]}"
        for way, key in (("ordinary", "runs"), ("large", "large")) if e is None else (("particles", "runs"), ("grid", "grid")):
            for arm, v in r[key].items():
                theta.setdefault(cell, {}).setdefault(way, {}).setdefault(arm, {})[u.name if e is None else (u.name, e)] = scores.errors([q["theta"] for q in v], r["truth"], r["segments"])
        for arm, v in r["runs"].items():
            runs.setdefault(cell, {}).setdefault(arm, []).extend(v)
        seconds += r["job_seconds"]
    every = [d for v in digests.values() for d in v]
    if any(len(v) != 1 for v in digests.values()) or len({*every}) != len(every):
        V.fail("two units are the same stream, or a redraw is not the same under every emulator")
    logs = np.log([a for a, _ in laws.CONCENTRATIONS])
    for cell, v in runs.items():
        w = [np.exp(np.array(r["pairs"]) - max(r["pairs"])) for r in v["ihmm"]]
        pairs[cell] = float(np.exp(np.mean([q @ logs / q.sum() for q in w])))
    return theta, {c: {a: together(r) for a, r in v.items()} for c, v in runs.items()}, dict(streams=len(every), concentration=pairs, hours=seconds / 3600)


def column(of: dict, score: str) -> dict:
    """{stream: RMSE}; on R4 E {redraw: geometric mean over the ensembles}."""
    out = {}
    for k, v in of.items():
        out.setdefault(k[0] if isinstance(k, tuple) else k, []).append(math.log(v[score]))
    return {k: math.exp(np.mean(v)) for k, v in out.items()}


def contrast(theta: dict, cell: str, way: str, pair: tuple, score: str) -> dict:
    a, b = (column(theta.get(cell, {}).get(way, {}).get(arm, {}), score) for arm in pair)
    both = [k for k in a if k in b]
    return X.ratio([a[k] for k in both], [b[k] for k in both])


def mean(theta: dict, cell: str, way: str, arm: str, score: str) -> float:
    v = [q[score] for q in theta.get(cell, {}).get(way, {}).get(arm, {}).values()]
    return float(np.mean(v)) if v else math.nan


def judged(theta: dict) -> tuple:
    """(the contrasts of Q1 to Q4 with their words, the answers)"""
    rows, words = [], {}
    for q, (pair, places) in X.QUESTIONS.items():
        for cell, score in places:
            a, b = (contrast(theta, cell, way, pair, score) for way in ("ordinary", "large"))
            more = {arm: {s: mean(theta, cell, "large", arm, s) / mean(theta, cell, "ordinary", arm, s) for s in {score, "ALL"}} for arm in pair}
            words.setdefault(q, {})[cell, score] = w = X.word(a, b)
            rows.append(dict(question=q, pair=pair, cell=cell, score=score, ordinary=a, large=b, word=w, more=more, noisy=any(v["ALL"] > X.NOISY for v in more.values())))
    return rows, X.answers(words)


# ------------------------------------------------------------------------------------------------------------ text
def of_theta(theta: dict, cells: list, ways: tuple, mark: str = "", d: int = 3) -> list:
    rows = []
    for c in cells:
        for arm in laws.ARMS:
            rows.append([f"{c}{mark}", f"`{arm}`", *(num(mean(theta, c, w, arm, s), d) for s in SCORES for w in ways)])
    return table(["cell", "arm", *(f"{s}, {w}" for s in SCORES for w in ways)], rows)


def of_pairs(theta: dict, cells: list, pairs, way: str, mark: str = "") -> list:
    rows = []
    for c in cells:
        for p in pairs:
            g = [contrast(theta, c, way, p, s) for s in SCORES]
            rows.append([f"{c}{mark}", f"`{p[0]}` / `{p[1]}`", *(f"{span(v)}, median {num(v['median'])}, {v['below']} of {v['n']} below 1" if v["n"] else "-" for v in g)])
    return table(["cell", "ratio", *SCORES], rows)


def of_probabilities(prob: dict, cells: list, mark: str = "") -> list:
    rate = lambda v: SILENT if v is None else "-" if not v[1] else f"{100 * v[0] / v[1]:.1f} % ({v[0]} of {v[1]})"
    rows = [[f"{c}{mark}", f"`{a}`", num(v["brier"]), SILENT if v["which"] is None else num(v["which"]), rate(v["label"]), rate(v["at_first"]), rate(v["at_return"])] for c in cells for a, v in prob[c].items()]
    out = table(["cell", "arm", "Brier, change or same, per true change", "Brier, which regime, per true change", "false return by label, first visits", "false return by estimate, first visits", "wrong level by estimate, returns"], rows)
    for k, what in KINDS.items():
        out += [f"Observed share (entries) in ten bins of the {what}{mark}:", ""]
        out += table(["cell", "arm", *(f"{i / scores.BINS:.1f} to {(i + 1) / scores.BINS:.1f}" for i in range(scores.BINS))],
                     [[f"{c}{mark}", f"`{a}`", *([SILENT] + ["-"] * (scores.BINS - 1) if v[k] is None else [f"{num(q[2] / q[0], 2)} ({int(q[0])})" if q[0] else "-" for q in v[k]])] for c in cells for a, v in prob[c].items()])
    return out


def of_questions(rows: list) -> list:
    out = []
    for r in rows:
        a, b = r["pair"]
        ratio = lambda s: ", ".join(f"`{x}` {num(r['more'][x][s], 2)}" for x in (a, b))
        out.append([r["question"], f"`{a}` / `{b}`", f"{r['score']} in {r['cell']}", span(r["ordinary"]), f"{num(r['ordinary']['median'])}; {r['ordinary']['below']} of {r['ordinary']['n']}", span(r["large"]), r["word"], ratio(r["score"]),
                    "ALL is noisy" if r["noisy"] else ""])
    return table(["", "arms", "score", "ratio, 95 %", "median; below 1", "with large runs", "word", "mean RMSE, large / ordinary runs", "note"], out)


def text(m: dict, theta: dict, prob: dict, facts: dict, rows: list, answers: dict, edited: dict) -> str:
    cells, plant = [c for c in S.CELLS if c in theta], [c for c in ("R4 E", "R4 A") if c in theta]
    out = [f"# {V.VERSION}: does it help to recognise which regime returns, or is a prior learned from all of them enough?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {facts['streams']} different streams, {facts['hours']:.1f} processor hours.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += ["All returns are exact, so every sentence here is about exact returns.  K is a clustered exact-return test against this one regularised pooled prior.  Ratios below 1 favour the arm named first; cells are never pooled.  What the rules give is what the result supports, "
            "forbids and what we recommend; which law becomes the main method is the owner's decision.", "", "## The answers", ""]
    out += table(["question", "word", "what the text says"], [[q, *v] for q, v in answers.items()])
    out += of_questions(rows)
    out += [f"A word stands only where the large runs give the same one, else {X.WITHHELD}.  \"ALL is noisy\": the mean RMSE over all batches of one of the two arms is more than {X.NOISY:.2f} times as large with large runs as with "
            "ordinary ones, from single jumps into another basin.  Q1 needs all its parts, so nothing is adjusted; Q2 to Q4 are unadjusted.", ""]
    if cells:
        out += ["## Theta, mean RMSE over the streams, box units (0 to 3)", "", *of_theta(theta, cells, ("ordinary", "large")), 
                "RET: the first two batches of returns.  FIRST: of first visits, without the opening regime.  ALL: all batches.  `oracle`: its note comes at the true boundary, so it carries the time of "
                "the change as well as the level; a reference, not a bound.", "",
                "## Beside them, no word", "", *of_pairs(theta, cells, X.BESIDE, "ordinary"), "## Probabilities, ordinary runs", "", *of_probabilities(prob, cells)]
    if plant:
        mark, gap = " (exploratory)", {}
        for c in plant:
            for a in laws.ARMS:
                gap[c, a] = [mean(theta, c, "particles", a, s) - mean(theta, c, "grid", a, s) for s in SCORES]
        out += ["## R4, exploratory", "", OLD, "", "Mean RMSE in minutes; E: five ensembles, averaged; ratios of E: per redraw the geometric mean over the ensembles.", "", *of_theta(theta, plant, ("particles", "grid"), mark)]
        off = [f"{c} `{a}` {s} {num(v)}" for (c, a), g in gap.items() for s, v in zip(SCORES, g) if abs(v) > X.GRID]
        out += [f"Particles against the grid{mark}: " + (f"more than {X.GRID} min apart, so these numbers may not be used: {'; '.join(off)}." if off else f"all within {X.GRID} min."), ""]
        out += [*of_pairs(theta, plant, (X.QUESTIONS["Q1"][0], X.QUESTIONS["Q4"][0], *X.BESIDE), "particles", mark), *of_probabilities(prob, plant, mark)]
    out += ["## The learned concentration of `ihmm`", "", "Geometric mean of a (its prior reaches from 0.25 to 64), weighted by retrospective evidence on the sequence of closed states; a large value does not prove that the order teaches nothing: " +
            ", ".join(f"{c}{' (exploratory)' * c.startswith('R4')} {num(v, 1)}" for c, v in facts["concentration"].items()) + ".", "",
            "## What may not be said", "", "Not that recognition is new.  Nothing about approximate returns, responses, other numbers of rows or parameters, real plants, or the best possible pooled prior.  Not that `ihmm` is the published method: "
            "it is an HDP-inspired plug-in weighting inside our filter.  Not \"calibrated\" from a Brier score alone.  No R4 number as evidence.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    theta, prob, facts = gather(Path(out), m)
    rows, answers = judged(theta)
    return dict(plain(dict(answers=answers, questions=rows, theta=theta, probabilities=prob, facts=facts, edited=edited, exploratory=[c for c in theta if c.startswith("R4")])), markdown=text(m, theta, prob, facts, rows, answers, edited))
