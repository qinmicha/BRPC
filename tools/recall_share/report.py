"""The report of v5.40 (docs/notes/v540_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same command;
report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import motion
from . import readings as X
from . import run_v540 as V
from . import streams as S
from .readings import change_scores, variance

FIELDS, RIVAL, MIDDLE = X.KINDS, "BRPC", "middle of the box"
SETTLED = 2                                               # batches of a regime before the settled ones
NAMED = {A.PRESENT: "main method", A.CANDIDATE: "with learned noise"}
of_noise = lambda prior, arm: f"{prior} {arm.split()[1]}"
num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]
BEFORE = {A.PRESENT: "the lead at returns alone: 0.858; 0.837 BETTER on RET, 0.959; 0.949 WITHHELD on ALL", A.CANDIDATE: "0.752; 0.722 BETTER on ALL, 0.758; 0.728 BETTER on RET"}      # v5.37, R4, 24 streams of the first family
APART = "This family differs from v5.37's in three things at once: the parameters interact, the simulator's error has another form, our filter has another proposal.  NO LEAD SHOWN could not be put down to one of them"


def plain(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, tuple) else " | ".join(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


# ------------------------------------------------------------------------------------------------------------ from the records
def gather(out, m: dict) -> tuple:
    """({cell: dict(ordinary, large {arm: {score: {stream: RMSE}}} (MIDDLE: theta always 1.5; RIVAL: the configuration chosen for RET on RET, else the one chosen for ALL), runs {arm: [(runs, told,
    segments) ..]}, seconds {arm, or RIVAL for a score: [..]}, parts {arm: [squared errors by coordinate, (all batches, settled ones) of a stream ..]}, broke [words], stopped {score: the streams on which the configuration for that score broke down})}, the choice or None, about the whole)"""
    cells, digests, seconds, choice = {}, {}, 0.0, V.fixed(out, m, "selection") if m["plan"]["choice"] else None
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        rival = choice["cells"].get(u.cell) if choice else None
        want, own = [c.name for c in V.wanted(choice, u.cell)] if rival else [], list(A.ARMS)
        if r["unit"] != list(u) or [list(r.get(k, {})) for k in ("runs", "large", "rivals", "rivals_large")] != [own, own, want, want] or any(
                len(v) != n for k, n in (("runs", A.REPETITIONS), ("large", A.MORE), ("rivals", A.REPETITIONS), ("rivals_large", A.MORE)) for v in r.get(k, {}).values()):
            V.fail(f"{name}: not the runs of this job")
        if want and r["selection"] != V.sha256(Path(out) / "selection.json"):
            V.fail(f"{name}: made with another choice")
        if digests.setdefault(r["digest"], u) != u or list(digests.values()).count(u) != 1:
            V.fail("two units are the same stream")
        seconds += r["job_seconds"]
        q, seed = cells.setdefault(u.cell, dict(ordinary={}, large={}, runs={}, parts={}, broke=[], stopped={}, seconds={})), str(u.seed)
        put = lambda way, arm, s, v: q[way].setdefault(arm, {}).setdefault(s, {}).__setitem__(seed, v)
        for way, key in zip(FIELDS, ("runs", "large")):
            for arm, v in r[key].items():
                if not np.isfinite(np.array([w["theta"] for w in v], float)).all():
                    V.fail(f"{name}: an estimate of {arm} is not a number")
                e = V.errors([w["theta"] for w in v], r["truth"], r["segments"])
                for s in S.scores(u.cell):
                    put(way, arm, s, e[s])
                if way == "ordinary":
                    q["runs"].setdefault(arm, []).append((v, r["told"], r["segments"]))
                    q["seconds"].setdefault(arm, []).append(float(np.mean([w["seconds"] for w in v])))
                    q["parts"].setdefault(arm, []).append(by_coordinate([w["theta"] for w in v], r["truth"], r["segments"]))
        e = V.errors([np.full(np.shape(r["truth"]), A.BOX / 2)], r["truth"], r["segments"])
        for s in S.scores(u.cell):
            for way in FIELDS:
                put(way, MIDDLE, s, e[s])
        for s in S.scores(u.cell) if rival else ():
            c, kind = rival[s if s in rival else "ALL"]["winner"].rsplit(", ", 1)
            if any(w["broke"] for key in ("rivals", "rivals_large") for w in r[key][c]):
                q["stopped"].setdefault(s, set()).add(seed)
            for way, key in zip(FIELDS, ("rivals", "rivals_large")):
                put(way, RIVAL, s, V.rival_errors(r[key][c], r["truth"], r["segments"])[kind][s])
            if s in rival:
                q["seconds"].setdefault(f"{RIVAL} as chosen for {s}", []).append(float(np.mean([w["seconds"] for w in r["rivals"][c]])))
            if s == "ALL":
                q["parts"].setdefault(RIVAL, []).append(by_coordinate([V.read_theta(w)[kind] for w in r["rivals"][c]], r["truth"], r["segments"]))
        q["broke"] += [f"{seed} {c}, {way} run {k + 1}, batch {w['broke'][0] + 1} ({w['broke'][1]})" for way, key in zip(FIELDS, ("rivals", "rivals_large")) for c, v in r.get(key, {}).items() for k, w in enumerate(v) if w["broke"]]
    return cells, choice, dict(streams=len(digests), seeds=len({u.seed for u in digests.values()}), hours=seconds / 3600)


def by_coordinate(thetas, truth, segments) -> np.ndarray:
    """[2, d]: mean square error of every coordinate of theta over all batches, and over the settled ones, a regime's third batch and later."""
    e = np.mean([(np.asarray(v, float) - np.asarray(truth, float)) ** 2 for v in thetas], 0)
    late = [t for first, n, _ in segments for t in range(first + SETTLED, first + n)]
    return np.array([e.mean(0), e[late].mean(0)])


def pair(cells: dict, c: str, s: str, a: str, b: str, without=()) -> dict:
    """a / b over the streams of a cell, but for those of `without`: ordinary, large, word."""
    keys = [k for k in cells[c]["ordinary"][a][s] if k not in without]
    g = {w: X.ratio([cells[c][w][a][s][k] for k in keys], [cells[c][w][b][s][k] for k in keys]) for w in FIELDS}
    return dict(g, word=X.judged(g["ordinary"], g["large"]))


def shift(cells: dict, a: str, b: str) -> dict:
    """(a / b at the highest share) / (a / b at 0) on ALL, paired by stream."""
    def one(w):
        of = lambda c: {k: v / cells[c][w][b]["ALL"][k] for k, v in cells[c][w][a]["ALL"].items()}
        p, q = of(X.ALL[0]), of(X.ALL[-1])
        return X.ratio([p[k] for k in p], [q[k] for k in p])
    g = {w: one(w) for w in FIELDS}
    return dict(g, word=X.judged(g["ordinary"], g["large"]))


Q1, Q2, PRICE, Q3, Q4, HARM = ("Q1. Smaller error than BRPC on all batches, 4 rows", "Q2. Borrowing against the same filter without it (`reset`), all batches, 4 rows", "Q2. What borrowing costs where nothing returns, against `reset`",
                               "Q3. `mix` against `pool`, the broad prior that borrows as much and names no regime, all batches, 4 rows", "Q4. Is v5.37's lead over BRPC there on the second family, at 10/14 and 4 rows?", "HARM: every place where the error is larger")
ALONE, TREND, TWENTY, POOLED = "The filter without borrowing (`reset`) against BRPC, all batches, 4 rows", "The ratio on all batches at 10/14 against that at 0", "20 rows, share 4/14, all batches", "`pool` beside it, all batches, 4 rows, nominal"


def asked(cells: dict, rows: dict) -> dict:
    """{question: {named arm: (word, text)}}"""
    said = lambda p: f"{span(p['ordinary'])} {p['word']}"

    def claimed(a, b):
        w, low, text = X.claims({c: rows[c, "ALL", a, b] for c in X.ALL}, X.ALL)
        return f"{w}{f' {X.SHARES[low]}' if w == X.DOWN else ''}", text
    out = {k: {} for k in (Q4, Q1, ALONE, Q2, PRICE, Q3, POOLED, TREND, TWENTY, HARM)}
    for a in NAMED:
        own, pool = of_noise("reset", a), of_noise("pool", a)
        top = [rows["S10", s, a, RIVAL] for s in ("ALL", "RET")]
        out[Q4][a] = X.lead(*top), f"ALL {X.said(top[0])}, RET {X.said(top[1])}.  First family (v5.37, other streams, no test between the two): {BEFORE[a]}.  {APART}."
        out[Q1][a], out[ALONE][a], out[Q2][a] = claimed(a, RIVAL), claimed(own, RIVAL), claimed(a, own)
        out[PRICE][a] = X.cost(rows["S0", "ALL", a, own])
        w, text = claimed(a, pool)
        out[Q3][a] = f"`mix` BEATS `pool`: {w}", f"{text}  Share by share, nominal: " + "; ".join(f"{X.SHARES[c]} {X.recognised(rows[c, 'ALL', a, pool])}" for c in X.ALL) + f".  {UNLIKE}."
        out[POOLED][a] = "against `reset`: " + "; ".join(f"{X.SHARES[c]} {rows[c, 'ALL', pool, own]['word']}" for c in X.ALL), "Against BRPC: " + "; ".join(f"{X.SHARES[c]} {rows[c, 'ALL', pool, RIVAL]['word']}" for c in X.ALL) + "."
        move = {b: shift(cells, a, b) for b in (RIVAL, own)}
        out[TREND][a] = f"against BRPC: {X.trend(move[RIVAL])}; against `reset`: {X.trend(move[own])}", f"Ratio at 10/14 over ratio at 0: {span(move[RIVAL]['ordinary'])} and {span(move[own]['ordinary'])}.  Nominal."
        out[TWENTY][a] = "; ".join(f"against {'BRPC' if b == RIVAL else f'`{b}`'}: {said(rows['T4', 'ALL', a, b])}" for b in (RIVAL, own, pool)), "Three nominal words."
        places = {f"{X.SHARES[c]} {s} against {'BRPC' if b == RIVAL else f'`{b}`'}": rows[c, s, a, b] for c in S.CELLS for s in S.scores(c) for b in (RIVAL, own, pool, *((A.PRESENT,) if a == A.CANDIDATE else ()))}
        out[HARM][a] = X.harm(places)
    return out


UNLIKE = "The two differ in more than recognition: `mix` puts less mass on new levels (1/2 against 1), the prior has another shape, and what is stored later differs too"
ON_RIVAL = (Q4, Q1, ALONE, POOLED, TREND, TWENTY, HARM)      # the questions that BRPC's numbers enter


def judged(cells: dict) -> tuple:
    """({(cell, score, first, second): pair}, the same for comparisons with BRPC over the streams on which it did not break down, where there are others, the answers); without a cell of the study no answers."""
    rows, whole = {}, {}
    for c in cells:
        pairs = [(a, RIVAL) for a in A.ARMS if RIVAL in cells[c]["ordinary"]] + [(f"{p} {q}", f"{r} {q}") for q in A.NOISES for p, r in (("mix", "reset"), ("mix", "pool"), ("pool", "reset"))]
        for a, b in (*pairs, (A.CANDIDATE, A.PRESENT)):
            for s in S.scores(c):
                rows[c, s, a, b] = pair(cells, c, s, a, b)
                if b == RIVAL and cells[c]["stopped"].get(s):
                    whole[c, s, a, b] = pair(cells, c, s, a, b, cells[c]["stopped"][s])
    if any(c not in cells or RIVAL not in cells[c]["ordinary"] for c in S.CELLS):
        return rows, whole, {}
    out = asked(cells, rows)
    middle = {(c, s): pair(cells, c, s, RIVAL, MIDDLE) for c in S.CELLS for s in S.claimed(c)}
    weak = [f"{X.SHARES[c]} {s} {span(v['ordinary'])} {v['word']}" for (c, s), v in middle.items() if v["word"] != X.BETTER]
    out["Is BRPC itself better than a constant, the middle of the box?"] = {"both": ("NOT EVERYWHERE" if weak else "YES, on ALL and RET in every cell", f"Not shown at {'; '.join(weak)}.  A smaller error than BRPC's says little there." if weak else "")}
    if whole:                                            # the same questions over the streams on which BRPC did not break down
        again = asked(cells, {**rows, **whole})
        hit = "; ".join(f"{X.SHARES[c]} {s} ({len(v)} streams)" for c, q in cells.items() for s, v in q["stopped"].items())
        for q in ON_RIVAL:
            for a, (w, t) in out[q].items():
                out[q][a] = w, f"{t}  BRPC broke down at {hit}; " + ("the ratios of ratios keep these streams." if q == TREND else f"over complete streams alone: {again[q][a][0]}.")
    return rows, whole, out


# ------------------------------------------------------------------------------------------------------------ text
def of_answers(answers: dict) -> list:
    say = lambda v: f"**{v[0]}**" + (f"  {v[1]}" if v[1] else "")
    return table(["question", *(f"`{a}`, {w}" for a, w in NAMED.items())], [[q, *(say(v[a]) for a in NAMED)] for q, v in answers.items() if "both" not in v]) + [line for q, v in answers.items() if "both" in v for line in (f"{q}  {say(v['both'])}", "")]


def of_curve(rows: dict) -> list:
    """The answer as a curve: the ratio on ALL at every share."""
    pairs = [(a, b) for a in NAMED for b in (RIVAL, of_noise("reset", a), of_noise("pool", a))] + [(of_noise("reset", a), RIVAL) for a in NAMED]
    there = [c for c in S.CELLS if any(k[0] == c for k in rows)]
    text = lambda k: f"{span(rows[k]['ordinary'])} {rows[k]['word']}" if k in rows else "-"
    return table(["ALL, ordinary runs", *(X.SHARES[c] for c in there)], [[f"`{a}` / {b if b == RIVAL else f'`{b}`'}", *(text((c, "ALL", a, b)) for c in there)] for a, b in pairs])


def of_cell(c: str, q: dict, rows: dict, whole: dict) -> list:
    scores, order = S.scores(c), [*q["ordinary"]]
    mean = lambda w, a, s: float(np.mean(list(q[w][a][s].values())))
    both = lambda r: f"{span(r['ordinary'])}; {span(r['large'])} {X.said(r)}"
    names = {RIVAL: "BRPC, best of its configurations", MIDDLE: "middle of the box, for reference"}
    lines = [[f"`{a}` / " + (RIVAL if b == RIVAL else f"`{b}`"), *(both(rows[c, s, a, b]) for s in scores)] for a, b in dict.fromkeys((a, b) for (k, _, a, b) in rows if k == c)]
    lines += [[f"`{a}` / BRPC, complete streams alone", *(both(whole[c, s, a, b]) if (c, s, a, b) in whole else "all complete" for s in scores)] for a, b in dict.fromkeys((a, b) for (k, _, a, b) in whole if k == c)]
    return [f"### {c}: {S.CELLS[c].returns} of {S.CHANGES} changes are returns, {S.CELLS[c].rows} rows, {len(next(iter(q['ordinary'].values()))['ALL'])} streams", "",
            *table(["arm", *scores], [[names.get(a, f"`{a}`"), *(f"{num(mean('ordinary', a, s))}; {num(mean('large', a, s))}" for s in scores)] for a in order]), *table(["ratio", *scores], lines)]


def of_acts(cells: dict) -> list:
    out = []
    for c, q in cells.items():
        for a in A.ARMS:
            late, ch = [variance(*v)["late"] for v in q["runs"][a]], [change_scores(v, seg) for v, _, seg in q["runs"][a]]
            out.append([c, f"`{a}`", num(float(np.exp(np.mean([np.log(v[0]) for v in late]))), 2) + (f", {100 * np.mean([v[1] for v in late]):.0f} %" if a.endswith("learned") else ""), *(num(float(np.mean([v[k] for v in ch])), 3) for k in ("true", "elsewhere")), num(float(np.mean([v["recorded"] for v in ch])), 1), S.CHANGES + 1 - S.CELLS[c].returns,
                        "{:.1f}, {:.1f}".format(*np.mean([(w["archive"][-1], np.mean(w["archive"])) for v, *_ in q["runs"][a] for w in v], 0))])
    return table(["cell", "arm", "s^2 / truth in later batches; `learned`: how often its 90 % interval has it", "P(birth) at a true change", "elsewhere", "recorded changes, 14 true", "levels", "regimes stored at the end, mean over the batches"], out)


def of_parts(cells: dict) -> list:
    out = []
    for c, q in cells.items():
        for a in [*A.ARMS, *([RIVAL] if RIVAL in q["parts"] else [])]:
            every, late = np.mean(q["parts"][a], 0)
            out.append([c, a if a == RIVAL else f"`{a}`", *(" ".join(num(math.sqrt(v), 2) for v in x) for x in (every, late)), " ".join(f"{100 * v:.0f}" for v in late / max(late.sum(), 1e-300))])
    return table(["cell", "arm", "RMSE of t1 .. t5, all batches", "from a regime's third batch on", "shares of the squared error there, %"], out)


def of_choice(choice: dict, short: dict, cells: dict, early: list) -> list:
    rows = []
    for c, v in choice["cells"].items():
        for s, t in v.items():
            k = sorted((k for k in t["means"] if t["means"][k] is not None), key=lambda k: t["means"][k])
            second = next((x for x in k if V.config_of(x) != V.config_of(t["winner"])), None)
            own = next((x for x in k if motion.BY_NAME[V.config_of(x)].scale == motion.OWN), None)
            first = {k: x for k, x in short["cells"][c][s]["means"].items() if x is not None}
            rows.append([c, s, f"{t['winner']} ({num(t['means'][t['winner']])})", motion.ends(V.config_of(t["winner"])), f"{own} ({num(t['means'][own])})" if own else "-", f"{second} ({num(t['means'][second])})" if second else "-", len({V.config_of(x) for x in k}), f"{max(first, key=first.get)} ({num(max(first.values()))})"])
    broke = [f"{c} {b}" for c, q in cells.items() for b in q["broke"]]
    return [*table(["cell", "score", "chosen (geometric mean RMSE, two repetitions)", "at an end of its list", "best with the paper's motion scale, 0.08", "next other configuration", "in the second round", "worst of the first round"], rows),
            f"Numerical breakdowns in the choice, which put a configuration out for that cell: {'; '.join(early) or 'none'}.", "", f"Numerical breakdowns on test streams, theta held at its last valid value: {'; '.join(broke) or 'none'}.", ""]


def of_early(out, m: dict) -> list:
    """The breakdowns in both rounds of the choice."""
    return [f"{u.name} {c}, repetition {(n if len(v) > 1 else k) + 1}, batch {w['broke'][0] + 1} ({w['broke'][1]})" for k, part in enumerate(("choice", "again")) for name, u in V.jobs(part, m["plan"]).items() for c, v in V.record(out, name, m)["rivals"].items() for n, w in enumerate(v) if w["broke"]]


def text(m: dict, cells: dict, picked: list, about: dict, rows: dict, whole: dict, answers: dict, edited: dict) -> str:
    out = [f"# {V.VERSION}: how often must regimes return before borrowing pays, on a second simulator family", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {about['streams']} test streams of {about['seeds']} seeds, {about['hours']:.1f} processor hours.  Synthetic streams, theta alone.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += ["## The answers", "", *(of_answers(answers) if answers else ["None: not every cell of the questions is here.", ""]), "## The curve", "", *of_curve(rows),
            "Shares are those of returns among the 14 changes: 10/14, 7/14, 4/14, 0.  A claim goes from the highest share down and ends at the first that is not BETTER.  \"DOWN TO\" names the lowest share TESTED; where between it and the next one the claim ends was not asked.  "
            f"\"{X.NOWHERE}\": the claim failed at 10/14 already; that does not say that no share would do.  The words at 10/14 and 0 say nothing about the order of the shares between them.  "
            "The 5 % holds for each such sequence, per arm and question (Q1, `reset` against BRPC, Q2, Q3); everything marked nominal, Q4, the limits, HARM and the intervals are single, unadjusted 95 %.  In HARM about one place in 40 is expected by chance where nothing differs, fewer where the large runs must agree.  \"Not shown\" is not \"none\".", "",
            "The cells of a seed are one stream under several conditions, so the points of the curve are not independent.  The share goes with the number of different levels, 5, 8, 11 and 15 from 10/14 to 0; levels and regimes really stored are in the table of the changes.", "",
            "BRPC is this tuned implementation: the paper's code with the best of our list of configurations for that cell and for RET or ALL, chosen on 12 other streams of the same cell; on LATE and FIRST the one chosen for ALL.  Our constants come from earlier studies on the FIRST family and were not touched; how the filter proposes places for a new regime was changed for this family (specification, Arms).  Computing effort is not equal.", "",
            "## Numbers", "", "RMSE of theta, box units (0 to 3), and ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two batches of new regimes, without the opening one; ALL: all batches.", ""]
    for c, q in cells.items():
        out += of_cell(c, q, rows, whole)
    out += ["### The noise and the changes, ordinary runs, no word", "", *of_acts(cells), "### The error by coordinate of theta, ordinary runs, no word", "", *of_parts(cells)]
    if picked:
        out += ["## The rival's configurations", "", *picked]
    out += ["Processor seconds of a run: " + "; ".join(f"{c} " + ", ".join(f"{a} {np.mean(v):.0f}" for a, v in q["seconds"].items()) for c, q in cells.items()) + ".", "",
            "## What may not be said", "", "No threshold between the shares tested.  Nothing about real plants, drift, approximate returns, other numbers of changes, regime lengths, rows or parameters, other simulators, or the forecast of the response.  Two families are two families, not all.  Not \"history beats BRPC\" from Q1 alone: only Q2 measures borrowing, and Q3 compares two priors "
            "that differ in more than recognition.  Not that BRPC could not do better with settings outside the list.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, about = gather(Path(out), m)
    rows, whole, answers = judged(cells)
    keep = {c: dict({k: v for k, v in q.items() if k not in ("runs", "stopped", "parts")}, stopped={s: sorted(v) for s, v in q["stopped"].items()}, parts={a: np.mean(v, 0).tolist() for a, v in q["parts"].items()}) for c, q in cells.items()}
    picked = of_choice(choice, V.record(out, "shortlist", m), cells, of_early(out, m)) if choice else []
    return dict(plain(dict(answers=answers, comparisons=rows, complete=whole, cells=keep, choice=choice["cells"] if choice else None, whole=about, edited=edited)), markdown=text(m, cells, picked, about, rows, whole, answers, edited))
