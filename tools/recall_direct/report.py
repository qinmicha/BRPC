"""The report of v5.43 (docs/notes/v543_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command; report.md
names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v543 as V
from . import streams as S

num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
said = lambda p: "; ".join(span(p[k]) for k in X.KINDS if k in p) + f" {p['word']}"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


def what(c: str) -> str:
    v = S.CELLS[c]
    return f"family {v.family}, {v.returns}/{S.CHANGES} returns" + (f", drift {v.drift:g} sd" if v.drift else "") + (f", near by {v.near:g} sd" if v.near else "") + (f", {v.rows} rows" if v.rows != 4 else "")


def plain(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, tuple) else " | ".join(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def gather(out, m: dict) -> tuple:
    """({cell: dict(errors {score: {kind: {arm: {stream: RMSE}}}}, seconds {kind: {arm: [..]}}, split {stream: [arms.split of every run]}, moves, broke)}, the choice, processor hours of the tests)"""
    cells, seen, hours, choice = {}, set(), 0.0, V.fixed(out, m)
    for name, u in V.jobs("test", m["plan"]).items():
        r, win = V.record(out, name, m), choice["cells"][u.cell]["winner"]
        config, kind = win.rsplit(", ", 1)
        if r["unit"] != list(u) or (tuple(r["runs"]), tuple(r["large"])) != (A.arms(u.cell), A.large(u.cell)) or any(len(v) != n for k, n in (("runs", A.REPETITIONS), ("large", A.MORE)) for v in r[k].values()):
            V.fail(f"{name}: not the runs of this job")
        if r["config"] != config or r["pick"] != V.sha256(Path(out) / "pick.json"):
            V.fail(f"{name}: made with another choice")
        if r["digest"] in seen:
            V.fail(f"{name}: two units are the same stream")
        seen.add(r["digest"])
        hours += r["job_seconds"] / 3600
        q = cells.setdefault(u.cell, dict(errors={s: {} for s in S.scores(u.cell)}, seconds={}, split={}, moves=[], broke=[]))
        for way, key in V.KINDS.items():
            for arm, v in r[key].items():
                e = V.V40.rival_errors(v, r["truth"], r["segments"])[kind] if arm == A.RIVAL else V.errors([w["theta"] for w in v], r["truth"], r["segments"])
                if not np.isfinite([e[s] for s in S.scores(u.cell)]).all():
                    V.fail(f"{name}: an error of {arm} is not a number")
                for s in S.scores(u.cell):
                    q["errors"][s].setdefault(way, {}).setdefault(arm, {})[str(u.seed)] = e[s]
                q["seconds"].setdefault(way, {}).setdefault(arm, []).append(float(np.mean([w["seconds"] for w in v])))
                if arm == A.RIVAL and any(w["broke"] for w in v):
                    q["broke"].append(f"{name} {way}")
        q["split"][str(u.seed)] = [A.split(v, r["segments"]) for v in r["runs"][A.SW]]
        q["moves"] += r["moves"]
    return cells, choice, hours


def pairs(cells: dict) -> dict:
    """{(cell, score, rival): SW / rival}"""
    return {(c, s, b): X.compare(q["errors"][s], A.SW, b) for c, q in cells.items() for s in S.scores(c) for b in A.arms(c) if b != A.SW}


def attacks(cells: dict) -> dict:
    """{attacked cell: dict(breaks, why, seeds, words, own: SW there over SW without the attack, extra and labels: the mean differences)} on the seeds that the cell has in common with its family's cell with 10 returns."""
    out = {}
    for c in (c for c in S.ATTACK if c in cells and S.CELLS[c].family + "10" in cells):
        base = S.CELLS[c].family + "10"
        a, b = (cells[k]["errors"]["ALL"]["ordinary"] for k in (c, base))
        seeds = [s for s in a[A.SW] if s in b[A.SW]]
        words = [{r: X.compare(dict(ordinary={k: {s: v[k][s] for s in seeds} for k in (A.SW, r)}), A.SW, r) for r in (A.RIVAL, A.RESET)} for v in (a, b)]
        mean = lambda k, key: float(np.mean([v[key] for s in seeds for v in cells[k]["split"][s]]))
        broke, why = X.breaks(*words)
        out[c] = dict(base=base, breaks=broke, why=why, seeds=len(seeds), attacked=words[0], calm=words[1], own=X.compare(dict(ordinary=dict(x={s: a[A.SW][s] for s in seeds}, y={s: b[A.SW][s] for s in seeds})), "x", "y"),
                      **{k: [mean(c, k), mean(base, k)] for k in ("extra", "labels")})
    return out


def text(m: dict, cells: dict, choice: dict, hours: float, rows: dict, hit: dict, edited: dict) -> str:
    whole = all(c in cells for c in S.CLAIMS)
    bad, rest = X.harm(rows)
    said_ = X.claims({(c, b): p["word"] for (c, s, b), p in rows.items() if s == "ALL"})[2] if whole else "NO VERDICT: not every cell of the claims is here."
    broke = [f"{c} ({v['why']})" for c, v in hit.items() if v["breaks"]]
    none = [c for c, v in hit.items() if v["seeds"] < 2]
    line = (f"DOES SW BREAK: no reading, one stream in {', '.join(none)}" if none else f"SW BREAKS in {len(broke)} of {len(hit)} attacking cells: " + "; ".join(broke) if broke else f"SW DOES NOT BREAK in any of {len(hit)} attacking cells, by the definition below") + "."
    out = [f"**{said_}**", "", f"**{bad}**  {rest}", "", f"**{line}**  Nominal, no claim.", "", f"# {V.VERSION}: the switching filter SW directly against BRPC, and where its assumptions break", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {hours:.1f} processor hours of test jobs.  Synthetic streams, theta alone.  SW has one setting, `{A.GOES} {A.STICKS}`, for all cells; BRPC's configuration is chosen per cell.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    n = lambda c: len(cells[c]["errors"]["ALL"]["ordinary"][A.SW])
    rivals = (A.RIVAL, A.RESET, A.MIX)
    one = lambda c, s: [said(rows[c, s, b]) if (c, s, b) in rows else "-" for b in rivals]
    head = [f"SW / `{b}`" for b in rivals]
    out += ["## SW over each rival on ALL", "", "Below 1 is better for SW.  Cells of the claims: ordinary; large runs, both have to agree.  The others, which attack SW or have 20 rows: ordinary runs alone, no claim, single unadjusted intervals.", "",
            *table(["cell", "what", "streams", *head], [[c, what(c), n(c), *one(c, "ALL")] for c in cells]),
            "Where BRPC's choice ended outside its list (last table), \"tuned\" means tuned within that list.  In Bn1 and Bn3 it runs with the configuration transferred from B10.  SW against `reset learned` compares two filters, not memory alone: `reset` also learns a motion of theta and has another "
            "law of changes and another budget.  With 16 streams and ordinary runs alone, no harm shown excludes a loss of about 4 to 5 % at best.", "",
            "## Does SW break under attack?", "", "It breaks in a cell if on ALL, against `reset learned` or BRPC, it is WORSE, or not BETTER where it was BETTER in the cell without the attack; both cells on the seeds that they share, ordinary runs.  Nominal, no claim.", "",
            *table(["cell", "against", "seeds", "breaks?", "SW / `BRPC`, attacked; not", "SW / `reset learned`, attacked; not", "SW attacked / SW not attacked", "extra labels a regime, attacked - not", "labels at the end, attacked - not"],
                   [[c, v["base"], v["seeds"], "-" if v["seeds"] < 2 else "BREAKS" if v["breaks"] else "no", *(f"{said(v['attacked'][r])}; {said(v['calm'][r])}" for r in (A.RIVAL, A.RESET)), span(v["own"]["ordinary"]), *(f"{v[k][0] - v[k][1]:+.2f}" for k in ("extra", "labels"))] for c, v in hit.items()]),
            "## The other scores", "", "RET: first two batches of returns; LATE: their other eight; FIRST: first two of new regimes, without the opening one.  No claim.", "",
            *table(["cell", "score", *head], [[c, s, *one(c, s)] for c in cells for s in S.scores(c) if s != "ALL"]),
            "## RMSE of theta in box units (0 to 3), ordinary runs", "", *table(["cell", "score", *(f"`{a}`" for a in (A.SW, *rivals))], [[c, s, *(num(float(np.mean(list(q["errors"][s]["ordinary"][a].values())))) if a in q["errors"][s]["ordinary"] else "-" for a in (A.SW, *rivals))] for c, q in cells.items() for s in S.scores(c)]),
            "## Do SW's labels split?", "", "Extra labels: how many labels beyond one the heaviest history gives to the batches of one true regime, mean.  Under drift compare with the same family's cell without it.  No word.", "",
            *table(["cell", "extra labels a regime", "P(change) inside a regime", "at a true change", "labels at the end", "true levels", "largest coordinate of a drift, or of a near return from the level's last theta, mean; maximum"],
                   [[c, *(num(float(np.mean([v[k] for x in q["split"].values() for v in x]))) for k in ("extra", "inside", "at")), num(float(np.mean([v["labels"] for x in q["split"].values() for v in x])), 1), S.CHANGES + 1 - S.CELLS[c].returns, f"{num(float(np.mean(q['moves'])))}; {num(max(q['moves']))}" if q["moves"] else "-"] for c, q in cells.items()]),
            "## BRPC's configurations and the times", "", *table(["cell", "chosen for ALL", "where", "inside the list?", "processor seconds of a run, ordinary: " + ", ".join((A.SW, *rivals))],
                [[c, choice["cells"][c]["winner"], choice["source"][c], "inside" if not choice["ends"][c] else "NOT INSIDE: " + "; ".join(choice["ends"][c]), ", ".join(num(float(np.mean(q["seconds"]["ordinary"][a])), 0) if a in q["seconds"]["ordinary"] else "-" for a in (A.SW, *rivals))] for c, q in cells.items()]),
            f"Numerical breakdowns of BRPC, theta held at its last valid value: {'; '.join(b for q in cells.values() for b in q['broke']) or 'none'}.", "",
            "## What may not be said", "", "Nothing about real plants, the forecast of the response, other numbers of parameters, near returns in family A, or drift of another shape than a straight line that starts again at every visit.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed, "
            "whatever it shows.  The cells of a family share their streams' levels and noise, so they are not independent.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, hours = gather(Path(out), m)
    rows, hit = pairs(cells), attacks(cells)
    return dict(plain(dict(claims=X.claims({(c, b): p["word"] for (c, s, b), p in rows.items() if s == "ALL"}), harm=X.harm(rows), attacks=hit, comparisons=rows, cells=cells, choice=choice["cells"], hours=hours, edited=edited)), markdown=text(m, cells, choice, hours, rows, hit, edited))
