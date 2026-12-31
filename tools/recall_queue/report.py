"""The report of v5.45 (docs/notes/v545_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tools.recall_direct.report import num, plain, said, table

from . import arms as A
from . import readings as X
from . import run_v545 as V
from . import streams as S

PHYSICAL, RIVALS = "PHYSICAL", (A.RIVAL, A.RESET, A.MIX, A.POP)  # the score ALL against the physical theta
mean = lambda v: float(np.mean(list(v)))
what = lambda c: dict(ret=f"four published products, {S.CHANGES - S.PRODUCTS + 1}/{S.CHANGES} returns", new="16 different products, no returns", near="four products close together")[S.CELLS[c].kind]


def errors(arm: str, runs: list, r: dict, kind: str, scores) -> dict:
    """{score: RMSE against the projection, PHYSICAL: ALL against the physical theta}"""
    get = lambda truth: V.V40.rival_errors(runs, truth, r["segments"])[kind] if arm == A.RIVAL else V.errors([w["theta"] for w in runs], truth, r["segments"])
    e = get(r["truth"])
    return {**{s: e[s] for s in scores}, PHYSICAL: get(r["physical"])["ALL"]}


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {score: {kind of run: {arm: {stream: RMSE}}}}, seconds {kind: {arm: [..]}}, split [arms.split of every run of SW], shift: RMS of projection - physical, by stream, told, share: QNA's part of
    the residual variance, rival: the least of simulator.py's, apart: between the products' projections, escaped: BRPC's mass outside the box, broke)}, the choice, processor hours of the tests)"""
    cells, seen, hours, choice = {}, set(), 0.0, V.fixed(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        config, kind = choice["cells"][u.cell]["winner"].rsplit(", ", 1)
        if r["unit"] != list(u) or (tuple(r["runs"]), tuple(r["large"])) != (A.ARMS, A.large(u.cell)) or any(len(v) != n for k, n in (("runs", A.REPETITIONS), ("large", A.MORE)) for v in r[k].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != config or r["pick"] != V.sha256(Path(out) / "pick.json"):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        scores = (*S.scores(u.cell), PHYSICAL)
        q = cells.setdefault(u.cell, dict(errors={s: {} for s in scores}, seconds={}, split=[], shift=[], told=[], share=[], rival=[], apart=[], escaped=[], broke=[]))
        for way, key in V.KINDS.items():
            for arm, v in r[key].items():
                e = errors(arm, v, r, kind, S.scores(u.cell))
                if not np.isfinite([v for s, v in e.items() if s in ("ALL", PHYSICAL) or not m["plan"]["batches"]]).all():          # a shortened stream may have no return
                    V.fail(f"{name}: an error of {arm} is not a number")
                for s in scores:
                    q["errors"][s].setdefault(way, {}).setdefault(arm, {})[str(u.seed)] = e[s]
                q["seconds"].setdefault(way, {}).setdefault(arm, []).append(mean(w["seconds"] for w in v))
                if arm == A.RIVAL and any(w["broke"] for w in v):
                    q["broke"].append(f"{name} {way}")
        q["split"] += [A.split(v, r["segments"]) for v in r["runs"][A.SW]]
        q["shift"].append(math.sqrt(np.mean((np.array(r["truth"]) - np.array(r["physical"])) ** 2)))
        q["told"] += [r["told"][a] for a, *_ in r["segments"]]
        q["share"] += [r["error"][o] / r["told"][a] for a, _, o in r["segments"]]
        q["apart"] += r["apart"]
        q["escaped"].append(A.escaped(r["runs"][A.RIVAL]))
        q["rival"].append(min(v if v is not None else math.inf for v in r["rival"]))
    return cells, choice, hours


def pairs(cells: dict) -> dict:
    """{(cell, score, rival): SW / rival}"""
    return {(c, s, b): X.compare(q["errors"][s], A.SW, b) for c, q in cells.items() for s in (*S.scores(c), PHYSICAL) for b in RIVALS}


def text(m: dict, cells: dict, choice: dict, hours: float, rows: dict, edited: dict) -> str:
    said_ = X.claims({(c, b): p["word"] for (c, s, b), p in rows.items() if s == "ALL"})[2] if all(c in cells for c in S.CLAIMS) else "NO VERDICT: not every cell of the claims is here."
    bad, rest = X.harm({k: p for k, p in rows.items() if k[1] != PHYSICAL})
    out = [f"**{said_}**", "", f"**{X.physical({(c, b): p for (c, s, b), p in rows.items() if s == PHYSICAL})}**", "", f"**{bad}**  {rest}  Single intervals, not adjusted for their number.", "", f"**{X.wider({c: X.compare(q['errors']['ALL'], A.POP, A.SW) for c, q in cells.items()})}**", "", f"# {V.VERSION}: a queueing network and its published approximation, the first test bed that is not ours", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  Truth: event simulation; simulator: QNA; theta: three mean service times in box units, 0 to 3.  Claims, harm and scores are against the projection.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    head = [f"SW / `{b}`" for b in RIVALS]
    line = lambda c, s: [said(rows[c, s, b]) for b in RIVALS]
    names = (A.SW, *RIVALS)
    out += ["## SW over each rival on ALL", "", "Below 1 is better for SW.  Cells of the claims: ordinary; large runs, both have to agree (`mix learned` and `SW pop`: ordinary alone).  No comparison is adjusted for the number of them.  The close products: ordinary runs alone, no claim.", "",
            *table(["cell", "what", "streams", "against", *head], [[c, what(c), len(q["errors"]["ALL"]["ordinary"][A.SW]), t, *line(c, s)] for c, q in cells.items() for t, s in (("projection", "ALL"), ("physical", PHYSICAL))]),
            "## RMSE of theta in box units, ordinary runs", "", "Every method here estimates the projection from many rows.  The physical error therefore holds the distance between the two (last column, RMS), which comes from QNA.  It often brings the ratios nearer to 1 but need not: a method's own error can point towards the physical theta or away from it, and the order of two methods can turn round.", "",
            *table(["cell", "against", *(f"`{a}`" for a in names), "projection - physical"], [[c, t, *(num(mean(q["errors"][s]["ordinary"][a].values())) for a in names), num(mean(q["shift"])) if s == PHYSICAL else ""] for c, q in cells.items() for t, s in (("projection", "ALL"), ("physical", PHYSICAL))]),
            "## The other scores, against the projection", "", "RET: first two batches of returns; LATE: their other six; FIRST: first two of new products, without the opening one.  No claim.", "",
            *table(["cell", "score", *head], [[c, s, *line(c, s)] for c in cells for s in S.scores(c) if s != "ALL"]),
            "## The test bed as it was", "", *table(["cell", "residual variance of a product, mean (smallest to largest); 0.04 is told", "QNA's share of it", "least cost of another minimum over the best", "projections of two products apart, posterior sds of a visit: mean (least)", "SW's labels at the end", "true", "extra labels a regime", "P(change) inside a regime", "at a change"],
                   [[c, f"{num(mean(q['told']))} ({num(min(q['told']))} to {num(max(q['told']))})", f"{num(mean(q['share']), 2)} ({num(min(q['share']), 2)} to {num(max(q['share']), 2)})", num(min(q["rival"]), 2) if math.isfinite(min(q["rival"])) else "no other found", f"{num(mean(q['apart']), 1)} ({num(min(q['apart']), 1)})", num(mean(v["labels"] for v in q["split"]), 1), S.REGIMES if S.CELLS[c].kind == "new" else S.PRODUCTS,
                     *(num(mean(v[k] for v in q["split"])) for k in ("extra", "inside", "at"))] for c, q in cells.items()]),
            "## BRPC's configurations and the times", "", "\"Tuned\" means tuned within that list, on streams whose truth is known.  Mass outside: of its posterior, outside the box, where f is not the network's; ordinary runs.", "", *table(["cell", "chosen for ALL", "inside the list?", "tried", "mass outside the box, mean over batches; largest", "processor seconds of an ordinary run: " + ", ".join(names)],
                [[c, choice["cells"][c]["winner"], "inside" if not choice["ends"][c] else "NOT INSIDE: " + "; ".join(choice["ends"][c]), choice["tried"][c], f"{num(mean(v['mean'] for v in q['escaped']))}; {num(max(v['most'] for v in q['escaped']))}", ", ".join(num(mean(q["seconds"]["ordinary"][a]), 0) for a in names)] for c, q in cells.items()]),
            f"Numerical breakdowns of BRPC, theta held at its last valid value: {'; '.join(b for q in cells.values() for b in q['broke']) or 'none'}.", "",
            "## What may not be said", "", "One network and one approximation, published for other ends; the schedule, the arrival rates and the length of a run are ours.  In the `ret` cells the four products are the same in every stream: the intervals hold for these products, not for products in general.  Three of them differ from each other in one service time only, so SW over `reset learned` there also measures the keeping of what did not change.  \"No returns\" means new products out of a narrow range (3 % of the box), which can be learned.  The physical theta is not what any method here estimates.  "
            "Nothing about the forecast of the response, real plants, or other batch sizes.  SW against `reset learned` compares two filters, not memory alone.  The cells of a letter share arrival rates and seeds of runs, so they are not independent.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, hours = gather(Path(out), m)
    rows = pairs(cells)
    return dict(plain(dict(claims=X.claims({(c, b): p["word"] for (c, s, b), p in rows.items() if s == "ALL"}), comparisons=rows, cells=cells, choice=choice["cells"], hours=hours, edited=edited)), markdown=text(m, cells, choice, hours, rows, edited))
