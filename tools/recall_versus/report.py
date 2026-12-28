"""The report of v5.37 (docs/notes/v537_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete them and give the same
command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v537 as V
from . import streams as S
from .readings import change_scores, variance

FIELDS, RIVAL, MIDDLE = ("ordinary", "large"), "BRPC", "middle of the box"
NAMED = {A.PRESENT: "present", A.CANDIDATE: "candidate"}
filter_alone = lambda arm: "reset " + arm.split()[1]
num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


def plain(x):
    if isinstance(x, dict):
        return {str(k) if not isinstance(k, tuple) else " | ".join(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


# ------------------------------------------------------------------------------------------------------------ from the records
def gather(out, m: dict) -> tuple:
    """({cell: dict(ordinary, large {arm: {score: {stream: RMSE}}} (MIDDLE: theta always 1.5; the arm RIVAL: the one chosen for RET on RET, else the one chosen for ALL), runs {arm: [(runs, told, segments) ..]}, share, seconds, broke [words], stopped {score: the streams on which BRPC's configuration for that score broke down})}, the choice or None, about the whole)"""
    cells, digests, seconds, choice = {}, {}, 0.0, V.fixed(out, m, "selection") if m["plan"]["choice"] else None
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        rival = choice["cells"].get(u.cell) if choice else None
        want = [c.name for c in V.wanted(choice, u.cell)] if rival else []
        if r["unit"] != list(u) or list(r["runs"]) != list(A.ARMS) or list(r["large"]) != list(A.ARMS) or list(r.get("rivals", {})) != want or list(r.get("rivals_large", {})) != want or any(len(v) != n for k, n in (("runs", A.REPETITIONS), ("large", A.MORE), ("rivals", A.REPETITIONS), ("rivals_large", A.MORE)) for v in r.get(k, {}).values()):
            V.fail(f"{name}: not the runs of this job")
        if want and r["selection"] != V.sha256(Path(out) / "selection.json"):
            V.fail(f"{name}: made with another choice")
        if digests.setdefault(r["digest"], u) != u or list(digests.values()).count(u) != 1:
            V.fail("two units are the same stream")
        seconds += r["job_seconds"]
        q, seed = cells.setdefault(u.cell, dict(ordinary={}, large={}, runs={}, share=[], broke=[], stopped={}, seconds={})), str(u.seed)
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
        q["broke"] += [f"{seed} {c}, {way} run {k + 1}, batch {w['broke'][0] + 1} ({w['broke'][1]})" for way, key in zip(FIELDS, ("rivals", "rivals_large")) for c, v in r.get(key, {}).items() for k, w in enumerate(v) if w["broke"]]
        for c, v in r.get("rivals", {}).items():
            q["seconds"].setdefault(RIVAL, []).append(float(np.mean([w["seconds"] for w in v])))
        q["share"].append(r["share"])
    return cells, choice, dict(streams=len(digests), hours=seconds / 3600)


def pair(cells: dict, c: str, s: str, a: str, b: str, without=()) -> dict:
    """a / b over the streams of a cell, but for those of `without`: ordinary, large, word."""
    keys = [k for k in cells[c]["ordinary"][a][s] if k not in without]
    g = {w: X.ratio([cells[c][w][a][s][k] for k in keys], [cells[c][w][b][s][k] for k in keys]) for w in FIELDS}
    return dict(g, word=X.judged(g["ordinary"], g["large"]))


def shift(cells: dict, c: str, control: str, s: str, a: str, b: str) -> dict:
    """(a / b in c) / (a / b in its control), paired by stream."""
    def one(w):
        of = lambda cell: {k: v / cells[cell][w][b][s][k] for k, v in cells[cell][w][a][s].items()}
        p, q = of(c), of(control)
        return X.ratio([p[k] for k in p], [q[k] for k in p])
    g = {w: one(w) for w in FIELDS}
    return dict(g, word=X.judged(g["ordinary"], g["large"]))


def coverage(sets: list) -> list:
    """Of every stream, how often the 90 % interval of `learned` has the true variance in the later batches of regimes."""
    return [variance(v, told, seg)["late"][1] for v, told, seg in sets]


Q1, ALONE, HISTORY, NEW, PRICE, HARM, RULE = ("Q1: smaller error than BRPC where regimes return?", "Q2, the filter alone: does the same filter without history (`reset`) beat BRPC there?",
                                              "Q2, borrowing: does history lower the error of the same filter there?", "Q3: smaller error than BRPC where nothing returns, all batches?",
                                              "Q3, the price of borrowing where nothing returns, against the same filter without history, all batches", "HARM: every place where the error is larger",
                                              "Fixed rule: is a change of the main method from the present to the candidate supported?")


def asked(rows: dict) -> dict:
    """{question: {column: (word, text)}}, the questions that comparisons answer."""
    of = lambda order, a, b: {k: rows[(*k, a, b)] for k in order}
    both = lambda f: {a: f(a) for a in NAMED}
    places = lambda a, others: {f"{c} {s} against {'BRPC' if b == RIVAL else f'`{b}`'}": rows[c, s, a, b] for c in S.CELLS for s in S.scores(c) for b in others if (c, s, a, b) in rows and (c, s) not in X.MUTE}
    out = {Q1: both(lambda a: X.claims(of(X.RETURNS, a, RIVAL), X.RETURNS)), ALONE: both(lambda a: X.claims(of(X.RETURNS, filter_alone(a), RIVAL), X.RETURNS)), HISTORY: both(lambda a: X.claims(of(X.RETURNS, a, filter_alone(a)), X.RETURNS)),
           NEW: both(lambda a: X.claims(of(X.NEW, a, RIVAL), X.NEW)), PRICE: both(lambda a: X.cost(of(X.NEW, a, filter_alone(a)))),
           HARM: both(lambda a: X.harm(places(a, (RIVAL, filter_alone(a), *((A.PRESENT,) if a == A.CANDIDATE else ())))))}
    beats = out[Q1][A.CANDIDATE][0].startswith("YES, everywhere")
    direct = {(c, s): rows[c, s, A.CANDIDATE, A.PRESENT] for c in S.CELLS for s in S.scores(c) if (c, s) not in X.MUTE}
    out[RULE] = {"both": X.change(beats, direct, places(A.CANDIDATE, (RIVAL,)))}
    for a, (w, t) in out[HISTORY].items():
        if "Ends at" in t and not w.startswith("YES, everywhere"):
            out[HISTORY][a] = (w, f"{t}  Where it is not shown, borrowing is unresolved, not absent.")
    return out


def judged(cells: dict) -> tuple:
    """({(cell, score, first, second): pair}, the same for comparisons with BRPC over the streams on which it did not break down, where there are others, the answers); without a cell of the study no answers."""
    rows, whole = {}, {}
    for c in cells:
        pairs = [(a, RIVAL) for a in A.ARMS if RIVAL in cells[c]["ordinary"]] + [(a, filter_alone(a)) for a in NAMED]
        for a, b in (*pairs, (A.CANDIDATE, A.PRESENT)):
            for s in S.scores(c):
                rows[c, s, a, b] = pair(cells, c, s, a, b)
                if b == RIVAL and cells[c]["stopped"].get(s):
                    whole[c, s, a, b] = pair(cells, c, s, a, b, cells[c]["stopped"][s])
    if any(c not in cells or (c in S.RIVALS and RIVAL not in cells[c]["ordinary"]) for c in S.CELLS):
        return rows, whole, {}
    out = asked(rows)
    middle = {k: pair(cells, *k, RIVAL, MIDDLE) for k in X.RETURNS}
    low = [f"{' '.join(k)} {span(v['ordinary'])}; {span(v['large'])}, " + ("BRPC is WORSE than it" if v["word"] == X.WORSE else "BRPC is better than it" if v["word"] == X.BETTER else "BRPC is not shown to be better than it")
           for k, v in middle.items() if k == ("R4", "RET") or v["word"] != X.BETTER]
    out["Q1, BRPC / middle of the box: is the rival itself better than a constant there?"] = {"both": (";  ".join(low), "Where it is not, a smaller error than BRPC's says little.")}
    size = lambda c, s: len(cells[c]["ordinary"][RIVAL][s])
    if whole:                                            # the same questions over the streams on which BRPC did not break down
        again = asked({**rows, **whole})
        for q, on in ((Q1, X.RETURNS), (ALONE, X.RETURNS), (NEW, X.NEW), (HARM, None), (RULE, None)):
            hit = {k[:2]: len(cells[k[0]]["stopped"][k[1]]) for k in whole if (not on or k[:2] in on) and k[:2] not in X.MUTE}
            for a in out[q] if hit else ():
                w, t = out[q][a]
                w2, t2 = again[q][a]
                out[q][a] = (w, f"{t}  BRPC broke down in {', '.join(f'{c} {s} ({n} of {size(c, s)} streams)' for (c, s), n in hit.items())}; over complete streams alone: {w2}" + (f".  {t2}" if t2 else ""))
    for c, control, scores in X.CLUSTERED:
        f, g = (lambda s: rows[c, s, A.CANDIDATE, A.PRESENT]), (lambda s: shift(cells, c, control, s, A.CANDIDATE, A.PRESENT))
        w, t = X.guess({s: f(s) for s in scores}, {s: g(s) for s in scores})
        mute = "".join(f"  {s}, shown without a word: {span(f(s)['ordinary'])}; {span(f(s)['large'])}." for s in ("RET", "ALL") if (c, s) in X.MUTE)
        out[f"Q4 {c}: does learned noise lose to the rule when the inputs of a batch are clustered?"] = {"both": (w, t + mute)}
        w, m, lo, hi = X.sure(coverage(cells[c]["runs"][A.CANDIDATE]))
        w0, m0, *_ = X.sure(coverage(cells[control]["runs"][A.CANDIDATE]))
        out[f"Q4 {c}: is `{A.CANDIDATE}` too sure of the variance there (its 90 % interval has the truth in fewer than {100 * X.SURE:.0f} % of the later batches, ordinary runs alone)?"] = {
            "both": (w, f"In {100 * m:.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]; with independent inputs ({control}) in {100 * m0:.0f} %, {w0}.")}
    return rows, whole, out


# ------------------------------------------------------------------------------------------------------------ text
def of_answers(answers: dict) -> list:
    say = lambda v: v[0] + (f".  {v[1]}" if v[1] else "")
    return table(["question", *(f"{w}, `{a}`" for a, w in NAMED.items())], [[q, *(say(v[a]) for a in NAMED)] for q, v in answers.items() if "both" not in v]) + [line for q, v in answers.items() if "both" in v for line in (f"**{q}** {say(v['both'])}", "")]


def of_cell(c: str, q: dict, rows: dict, whole: dict) -> list:
    scores, order = S.scores(c), [*q["ordinary"]]
    mean = lambda w, a, s: float(np.mean(list(q[w][a][s].values())))
    both = lambda s, r: f"{span(r['ordinary'])}; {span(r['large'])}" + (f" {X.said(r)}" if (c, s) not in X.MUTE else "")
    names = {RIVAL: "BRPC, best of its configurations", MIDDLE: "middle of the box, for reference"}
    lines = [[f"`{a}` / " + (RIVAL if b == RIVAL else f"`{b}`"), *(both(s, rows[c, s, a, b]) for s in scores)] for a, b in dict.fromkeys((a, b) for (k, _, a, b) in rows if k == c)]
    lines += [[f"`{a}` / BRPC, complete streams alone", *(both(s, whole[c, s, a, b]) if (c, s, a, b) in whole else "all complete" for s in scores)] for a, b in dict.fromkeys((a, b) for (k, _, a, b) in whole if k == c)]
    return [f"### {c}: {X.WHERE[c]}", "", *table(["arm", *scores], [[names.get(a, f"`{a}`"), *(f"{num(mean('ordinary', a, s))}; {num(mean('large', a, s))}" for s in scores)] for a in order]),
            *table(["ratio", *scores], lines)]


def of_history(rows: dict) -> list:
    """log(arm / same filter without history) / log(arm / BRPC): how much of the lead is history's."""
    def share(a, c, s):
        whole, own = math.log(rows[c, s, a, RIVAL]["ordinary"]["ratio"]), math.log(rows[c, s, a, filter_alone(a)]["ordinary"]["ratio"])
        return f"{100 * own / whole:.0f} %" if whole < 0 else "no lead"
    keys = [k for k in X.RETURNS + X.NEW if (*k, A.PRESENT, RIVAL) in rows]
    return table(["arm", *(" ".join(k) for k in keys)], [[f"`{a}`", *(share(a, *k) for k in keys)] for a in NAMED]) if keys else []


def of_acts(cells: dict) -> list:
    out = []
    for c, q in cells.items():
        for a in NAMED:
            late, ch = [variance(*v)["late"] for v in q["runs"][a]], [change_scores(v, seg) for v, _, seg in q["runs"][a]]
            out.append([c, f"`{a}`", num(float(np.exp(np.mean([np.log(v[0]) for v in late]))), 2) + (f", {100 * np.mean([v[1] for v in late]):.0f} %" if a.endswith("learned") else ""), *(num(float(np.mean([v[k] for v in ch])), 3) for k in ("true", "elsewhere")), num(float(np.mean([v["recorded"] for v in ch])), 1),
                        num(float(np.mean(q["share"])), 2)])
    return table(["cell", "arm", "s^2 / truth in later batches; `learned`: how often its 90 % interval has it", "P(birth) at a true change", "elsewhere", "recorded changes, 14 true", "correlation of the simulator's errors in a batch"], out)


def of_choice(choice: dict, short: dict, cells: dict, early: list) -> list:
    rows = []
    for c, v in choice["cells"].items():
        for s, t in v.items():
            k = sorted((k for k in t["means"] if t["means"][k] is not None), key=lambda k: t["means"][k])
            second = next((x for x in k if V.config_of(x) != V.config_of(t["winner"])), None)
            first = {k: x for k, x in short["cells"][c][s]["means"].items() if x is not None}
            rows.append([c, s, f"{t['winner']} ({num(t['means'][t['winner']])})", f"{second} ({num(t['means'][second])})" if second else "-", len({V.config_of(x) for x in k}), f"{max(first, key=first.get)} ({num(max(first.values()))})"])
    broke = [f"{c} {b}" for c, q in cells.items() for b in q["broke"]]
    return [*table(["cell", "score", "chosen (geometric mean RMSE, two repetitions)", "next other configuration", "in the second round", "worst of the first round"], rows),
            f"Numerical breakdowns in the choice, which put a configuration out for that cell: {'; '.join(early) or 'none'}.", "", f"Numerical breakdowns on test streams, theta held at its last valid value: {'; '.join(broke) or 'none'}.", ""]


def of_early(out, m: dict) -> list:
    """The breakdowns in both rounds of the choice."""
    return [f"{u.name} {c}, repetition {k + 1}, batch {w['broke'][0] + 1} ({w['broke'][1]})" for k, part in enumerate(("choice", "again")) for name, u in V.jobs(part, m["plan"]).items() for c, v in V.record(out, name, m)["rivals"].items() for w in v if w["broke"]]


def text(m: dict, cells: dict, picked: list, about: dict, rows: dict, whole: dict, answers: dict, edited: dict) -> str:
    out = [f"# {V.VERSION}: our filter against BRPC, with learned noise and borrowed history", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {about['streams']} test streams, {about['hours']:.1f} processor hours.  Synthetic streams, theta alone.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += ["## The answers", "", *(of_answers(answers) if answers else ["None: not every cell of the questions is here.", ""]),
            "Claims are made in the order R20 RET, R20 ALL, R4 RET, R4 ALL (Q3: N20, N4) and end at the first that fails.  The 5 % holds for each such sequence of claims of a smaller error, per column and question, and for nothing else: the margins (15 %, 10 %, 5 %), Q4, HARM and the intervals in the tables are nominal, "
            "unadjusted 95 %.  Of the places of HARM about one in 40 is expected to be called harm where there is no difference, fewer where the large runs must agree.  \"Not shown\" is not \"none\".  `mix` joins the pooled law of theta and the stored regimes: their shares in the gain are not separable here.", "",
            "The truth of the variance is that of the regime over uniform inputs; a regime's own rows scatter around it.  S4 RET has no word anywhere, HARM and the fixed rule included: in development none of our arms was better than the middle of the box there, and BRPC hardly, so a ratio cannot show a loss.", "",
            "BRPC is the best of its configurations for that cell and for RET or ALL, chosen on 12 other streams of the same cell; on LATE and FIRST the one chosen for ALL.  Our constants come from earlier studies on the same generator.  Computing effort is not equal: seconds are below, particles and tries in the specification.", "",
            "## Numbers", "", "RMSE of theta, box units (0 to 3), and ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two batches of new regimes; ALL: all batches.  " + "; ".join(f"{c}: {w}" for c, w in X.WHERE.items() if c in cells) + ".", ""]
    if picked:
        out += ["### The share of the lead over BRPC that is history's, on logarithms, no word (where the lead is small a share means little)", "", *of_history(rows)]
    for c, q in cells.items():
        out += of_cell(c, q, rows, whole)
    out += ["### The noise and the changes, ordinary runs, no word", "", *of_acts(cells)]
    if picked:
        out += ["## The rival's configurations", "", *picked]
    out += ["Processor seconds of a run: " + "; ".join(f"{c} " + ", ".join(f"{a} {np.mean(v):.0f}" for a, v in q["seconds"].items() if a in (*NAMED, RIVAL)) for c, q in cells.items()) + ".", "",
            "## What may not be said", "", "Nothing about real plants, drift, approximate returns, other simulators or numbers of rows, or the forecast of the response.  Not \"history beats BRPC\" from Q1 alone: only Q2's second line measures history.  Not that BRPC could not do better with settings outside the list.  "
            "Not that S4 and S1 are a plant: they test one property of its rows.  Not why something happens there: clustered inputs make the simulator's errors of a batch alike and the rows' information on theta too, and the two are not told apart.  "
            "Not that learned noise is safe with clustered inputs where Q4 is OPEN.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    cells, choice, about = gather(Path(out), m)
    rows, whole, answers = judged(cells)
    keep = {c: dict({k: v for k, v in q.items() if k not in ("runs", "stopped")}, stopped={s: sorted(v) for s, v in q["stopped"].items()}) for c, q in cells.items()}
    picked = of_choice(choice, V.record(out, "shortlist", m), cells, of_early(out, m)) if choice else []
    return dict(plain(dict(answers=answers, comparisons=rows, complete=whole, cells=keep, choice=choice["cells"] if choice else None, whole=about, edited=edited)), markdown=text(m, cells, picked, about, rows, whole, answers, edited))
