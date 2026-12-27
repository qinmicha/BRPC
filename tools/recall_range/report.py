"""The report of v5.35 (docs/notes/v535_spec.md, binding): from the records of the jobs to report.json, curves.png and report.md.  Not in the key of the runs: after a correction delete them and give
the same command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v535 as V
from . import scores as C
from . import streams as S

ORDER = tuple(dict.fromkeys(c for v in X.SEQUENCES.values() for c in v)) + ("N4", "C4")
PAIRS = tuple((law, rival) for law in A.LAWS for rival in X.RIVALS)
BESIDE = dict(N4="4 rows, residual variance told", C4="1 parameter, 4 rows")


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
    """{cell: dict(theta {way: {arm: {stream: {score: RMSE}}}}, curve {arm: {stream: [..]}}, runs {arm: [..]}, facts [..])}, and the whole's numbers"""
    cells, digests, seconds = {}, [], 0.0
    for name, u in V.jobs("ours", m["plan"]).items():
        r = V.record(out, name, m)
        many = list(A.MANY.get(u.cell, ())) if m["plan"]["large"] else []
        if r["unit"] != list(u) or list(r["runs"]) != list(A.ARMS) or list(r["large"]) != many or any(len(v) != A.REPETITIONS for w in ("runs", "large") for v in r[w].values()):
            V.fail(f"{name}: not the runs of this job")
        digests.append(r["digest"])
        seconds += r["job_seconds"]
        q = cells.setdefault(u.cell, dict(theta=dict(ordinary={}, large={}), curve={}, runs={}, facts=[]))
        for way, key in (("ordinary", "runs"), ("large", "large")):
            for arm, v in r[key].items():
                thetas = [w["theta"] for w in v]
                if not np.isfinite(np.array(thetas, float)).all():
                    V.fail(f"{name}: an estimate of {arm} is not a number")
                q["theta"][way].setdefault(arm, {})[str(u.seed)] = C.errors(thetas, r["truth"], r["segments"])
                if way == "ordinary":
                    q["curve"].setdefault(arm, {})[str(u.seed)] = C.curve(thetas, r["truth"], r["segments"])
                    q["runs"].setdefault(arm, []).extend(v)
        q["facts"].append(r["facts"])
    if len({*digests}) != len(digests):
        V.fail("two units are the same stream")
    return dict(cells=cells, whole=dict(streams=len(digests), hours=seconds / 3600))


def compared(q: dict, law: str, rival: str, score: str, way: str):
    """law / rival over the streams of a cell; None: no such runs."""
    a, b = (q["theta"][way].get(k) for k in (law, rival))
    return X.ratio([a[s][score] for s in a], [b[s][score] for s in a]) if a and b else None


def judged(cells: dict) -> tuple:
    """({(law, rival, cell, score): both ratios, and the words that the specification gives them}, the answers of either law); without a cell of the question there is no answer and no word.
    `gain` on RET along every sequence up to the cell that ends it, `harm` and `bounded` on X.HARMED in the cells of the question; what is `diagnostic` has numbers and no word."""
    rows, asked = {}, list(dict.fromkeys(c for v in X.SEQUENCES.values() for c in v))
    for c in (c for c in ORDER if c in cells):
        for law, rival in PAIRS:
            for s in C.THETA:
                rows[law, rival, c, s] = dict({w: compared(cells[c], law, rival, s, w) for w in ("ordinary", "large")}, diagnostic=True)
    if any(c not in cells for c in asked):
        return rows, {}
    out = {}
    for law in A.LAWS:
        both = lambda r, c, s: (rows[law, r, c, s]["ordinary"], rows[law, r, c, s]["large"])
        gain = {(r, c): X.both(X.gained, *both(r, c, "RET")) for r in X.RIVALS for c in asked}
        harm, safe = ({(r, c, s): f(*both(r, c, s)) for r in X.RIVALS for c in asked for s in X.HARMED} for f in (lambda *g: X.both(X.harmed, *g), X.bounded))
        for (r, c, s), word in harm.items():
            rows[law, r, c, s].update(harm=word, bounded=safe[r, c, s], diagnostic=False)
        for r in X.RIVALS:
            for factor in X.SEQUENCES:
                got, stop = X.reach({c: gain[r, c] for c in X.SEQUENCES[factor]}, factor)
                for c in (*got, *([stop] if stop else [])):
                    rows[law, r, c, "RET"]["gain"] = gain[r, c]
        out.update(X.answers(law, gain, harm, safe, {r: tuple(c for c in asked if rows[law, r, c, "RET"]["large"] is None) for r in X.RIVALS}))
    return rows, out


def against_base(cells: dict, law: str, rival: str, c: str) -> dict:
    """How the ratio on RET changes from the base to c: paired by stream where the two share their streams, else by the difference of two means (Welch)."""
    log = lambda q: {k: math.log(v["RET"] / q["theta"]["ordinary"][rival][k]["RET"]) for k, v in q["theta"]["ordinary"][law].items()}
    a, b = log(cells[c]), log(cells["BASE"])
    if S.CELLS[c].d == S.CELLS["BASE"].d:
        return X.ratio([math.exp(a[k]) for k in a], [math.exp(b[k]) for k in a])
    a, b = (np.array(list(v.values())) for v in (a, b))
    if min(len(a), len(b)) < 2:
        return X.ratio([], [])
    p, q = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    m, se, df = a.mean() - b.mean(), math.sqrt(p + q), (p + q) ** 2 / (p ** 2 / (len(a) - 1) + q ** 2 / (len(b) - 1))
    half = float(X.student.ppf(1 - X.LEVEL / 2, df)) * se
    return dict(ratio=math.exp(m), low=math.exp(m - half), high=math.exp(m + half))


def told(runs: list) -> dict:
    """What a law says at the true changes: mean P(right level) after the first and the second batch of a return, P(new) of a first visit, false returns [how many, of how many]."""
    row = lambda kind, j: [float(np.mean([v[1 + i][j] for r in runs for v in r["changes"] if v[0] == kind and len(v) == 3])) if any(v[0] == kind and len(v) == 3 for r in runs for v in r["changes"]) else math.nan for i in (0, 1)]
    hit = [h for r in runs for _, h in r["label"]]
    return dict(right=row("return", 0), wrong=row("return", 1), new=row("first", 2), false=[int(sum(hit)), len(hit)])


def mean(q: dict, way: str, arm: str, score: str) -> float:
    v = [k[score] for k in q["theta"][way].get(arm, {}).values()]
    return float(np.mean(v)) if v else math.nan


# ------------------------------------------------------------------------------------------------------------ figure and text
def draw(cells: dict, rows: dict, to) -> None:
    """A row of panels for each law: its ratios over the factors; below them the errors of all arms."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import NullFormatter
    n = len(A.LAWS)
    f, ax = plt.subplots(n + 1, 3, figsize=(13, 3.6 * (n + 1)), sharey="row")
    for i, (factor, seq) in enumerate(X.SEQUENCES.items()):
        at = [(k, c) for k, c in enumerate(seq) if c in cells]
        for a, law in zip(ax[:n, i], A.LAWS):
            for rival, colour, move in (("reset", "#1f5fa8", -0.06), ("pooled", "#c4661f", 0.06)):
                for score, line, face in (("RET", "-", colour), ("ALL", ":", "white")):
                    g = [rows[law, rival, c, score]["ordinary"] for _, c in at]
                    y = np.array([v["ratio"] for v in g])
                    a.errorbar([k + move for k, _ in at], y, np.abs(np.array([[v["low"], v["high"]] for v in g]).T - y), color=colour, ls=line, marker="o", mfc=face, capsize=2, label=f"{law} / {rival}, {score}")
            a.axhline(1.0, color="grey", lw=0.8)
            a.set_yscale("log")
            a.set_yticks((0.25, 0.5, 1.0, 2.0), ("0.25", "0.5", "1", "2"))
            a.yaxis.set_minor_formatter(NullFormatter())
        for arm, colour in zip(A.ARMS, ("#1f5fa8", "#c4661f", "#222222", "#2a8f5b")):
            ax[n, i].plot([k for k, _ in at], [mean(cells[c], "ordinary", arm, "RET") for _, c in at], color=colour, marker="o", label=arm)
        for a in ax[:, i]:
            a.set_xticks(range(len(seq)), X.VALUES[factor])
            a.set_xlabel(X.WHAT[factor])
    for a, law in zip(ax[:n, 0], A.LAWS):
        a.set_ylabel(f"ratio of RMSE, 95 % intervals\n(below 1 favours {law})")
    ax[n, 0].set_ylabel("RMSE, first two batches of returns")
    for a in ax[:, 0]:
        a.legend(fontsize=8)
    f.tight_layout()
    f.savefig(to, dpi=130)
    plt.close(f)


def of_factor(cells: dict, rows: dict, factor: str, seq, values) -> list:
    out = []
    for law, rival in PAIRS:
        line = lambda c, v: [v, *(f"{span(rows[law, rival, c, s]['ordinary'])}; {span(rows[law, rival, c, s]['large'])}" for s in C.THETA), "; ".join(num(g["gain"]) if g else "none" for g in (rows[law, rival, c, "RET"]["ordinary"], rows[law, rival, c, "RET"]["large"])), f"{rows[law, rival, c, 'RET']['ordinary']['below']} of {rows[law, rival, c, 'RET']['ordinary']['n']}",
                             "1" if c == "BASE" else span(against_base(cells, law, rival, c))]
        out += [f"`{law}` / `{rival}`, geometric mean and 95 %: ordinary runs; large runs", "", *table([factor, *C.THETA, f"RET: upper end that decides Q1 and Q2, 1 - {X.LEVEL:.2f} / {len(X.SEQUENCES)}", "RET: streams below 1", "RET: this ratio / the base's, 95 %, no word"], [line(c, v) for c, v in zip(seq, values) if c in cells])]
    return out


def of_errors(cells: dict) -> list:
    at = lambda c: BESIDE.get(c) or "; ".join(f"{v} {X.WHAT[f]}" for f, seq in X.SEQUENCES.items() for k, v in zip(seq, X.VALUES[f]) if k == c)
    rows = [[c, at(c), f"`{a}`", *(f"{num(mean(cells[c], 'ordinary', a, s))}; {num(mean(cells[c], 'large', a, s))}" for s in C.THETA), num(float(np.mean([r["recorded"] for r in cells[c]["runs"][a]])), 1)] for c in ORDER if c in cells for a in A.ARMS]
    return table(["cell", "", "arm", *C.THETA, "recorded changes a run, 14 true"], rows)


def of_curves(cells: dict) -> list:
    rows = []
    for c in (c for c in ORDER if c in cells):
        v = {a: np.array(list(cells[c]["curve"][a].values())) for a in A.ARMS}
        for law, rival in PAIRS:
            rows.append([c, f"`{law}` / `{rival}`", *(num(float(np.exp(np.log(v[law][:, i] / v[rival][:, i]).mean())), 2) for i in range(v["theta"].shape[1]))])
    return table(["cell", "ratio", *(f"batch {i + 1}" for i in range(max(len(r) - 2 for r in rows)))], rows)


def of_words(cells: dict) -> list:
    rows, pair = [], lambda v: " / ".join(num(x, 2) for x in v)
    for c, law in ((c, law) for c in ORDER if c in cells for law in A.LAWS):
        t = told(cells[c]["runs"][law])
        rows.append([c, f"`{law}`", pair(t["right"]), pair(t["wrong"]), pair(t["new"]), f"{t['false'][0]} of {t['false'][1]}"])
    return table(["cell", "law", "at a return: P(the right level), first / second batch", "P(a wrong level)", "at a new regime: P(new)", "false returns"], rows)


def of_laws(cells: dict) -> list:
    both = lambda c, s: "; ".join(span(compared(cells[c], "mix", "theta", s, w)) for w in ("ordinary", "large"))
    return table(["cell", *C.THETA], [[c, *(both(c, s) for s in C.THETA)] for c in ORDER if c in cells])


def of_streams(cells: dict) -> list:
    rows = []
    for c in (c for c in ORDER if c in cells):
        f = cells[c]["facts"]
        audit = [v["audit"] for v in f if v["audit"]]
        steps = [s for v in f for s in v["steps"]]
        rows.append([c, num(float(np.mean([v["s2"] for v in f]))), num(float(np.mean([v["variance"] for v in f]))),
                     f"{sum(v >= S.S5.APART for v in steps)} of {len(steps)}" if steps else "-", f"{sum(v['drawn']['again'] for v in f)}, in {sum(v['drawn']['again'] > 0 for v in f)} of {len(f)} streams",
                     f"{num(min(steps), 2)}, {num(float(np.median(steps)), 2)}, {num(max(steps), 2)}" if steps else "-", f"{sum(v['drawn']['refused'] for v in f)} of {sum(v['drawn']['levels'] for v in f)}",
                     f"{sum(v['drawn']['directions'] for v in f)} for {len(steps)}" if steps else "-", f"{100 * np.mean([a['ambiguous'] for a in audit]):.2f} %" if audit else "the base's"])
    return table(["cell", "s_t^2 used, mean", "residual variance, truth", f"returns that move a coordinate by {S.S5.APART} or more", f"levels drawn anew after {S.TRIES} directions", "offset, largest coordinate, box units: min, median, max",
                  "levels refused", "directions drawn, for returns", "batches where another basin fits better"], rows)


def text(m: dict, cells: dict, rows: dict, answers: dict, whole: dict, edited: dict) -> str:
    out = [f"# {V.VERSION}: over which range does borrowing help a returning theta, and where does it start to do harm?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {whole['streams']} streams under conditions, {whole['hours']:.1f} processor hours.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    if answers:
        gone = sum(len(X.RIVALS) * len(X.HARMED) for c in ORDER if c not in BESIDE)
        out += ["## The answers", "", "The same questions for the two priors that name a regime, `theta` (1/2 uniform, 1/2 stored) and `mix` (1/4 uniform, 1/4 pooled, 1/2 stored).  Each law's answers stand by themselves: read those of the prior that is chosen.  "
                "No word compares the two.", "", *table(["question", "word", "what the text says"], [[q, *v] for q, v in answers.items()]),
                f"Q1 (against borrowing nothing) and Q2 (against one pooled prior): inside a factor the tested values are asked in a fixed order from the base outwards and the claim ends at the first that is not {X.BETTER}; for the three factors the interval has 1 - {X.LEVEL:.2f} / {len(X.SEQUENCES)}. "
                f"Q1 and Q2 are two families, and the laws are not adjusted for each other.  Q3 takes the plain 95 % interval everywhere, {gone} comparisons for each law, unadjusted on purpose: with no difference anywhere about {gone * X.LEVEL / 2:.1f} would be called HARM by chance for each law, at most: where there are large runs they have to agree.  A sentence about cells without large runs is marked.  The bounds at a 10 % loss are pointwise, on geometric mean ratios, and are no statement about all values at once or about single streams.", ""]
    else:
        out += ["No answers: not every cell of the question is here.", ""]
    out += ["Every other sentence must name the condition it was seen under.  The curves are the result: curves.png and the tables.", ""]
    for factor, seq in X.SEQUENCES.items():
        if any(c in cells for c in seq[1:]):
            out += [f"## {X.WHAT[factor].capitalize()}", "", *of_factor(cells, rows, X.WHAT[factor], seq, X.VALUES[factor]), *([X.FAR, ""] if "K8" in seq else [])]
    if any(c in cells for c in BESIDE):
        out += ["## Two cells beside the question, no word", "", *of_factor({**cells, "BASE": cells["BASE"]}, rows, "cell", tuple(BESIDE), tuple(BESIDE.values()))] if "BASE" in cells else []
    out += ["RET: the first two batches of returns; LATE: the other eight; FIRST: the first two of new regimes without the opening one; ALL: all batches.  Two batches are 40 rows in the base and 4 with 2 rows a batch.", "",
            "## Theta, mean RMSE over the streams, box units (0 to 3): ordinary; large runs", "", *of_errors(cells), "## Batch by batch after a return, ordinary runs, no word", "", *of_curves(cells),
            "## `mix` / `theta`, no word: ordinary; large runs, geometric mean and 95 %", "", *of_laws(cells),
            "## What the laws recognise", "", *of_words(cells), "## The streams", "", *of_streams(cells),
            "A stream whose levels were drawn anew has other thetas than the base's stream of that seed.", "",
            "The noise rule's s_t^2 lies below the residual variance with 20 rows already and further below with fewer (table above), so the filter is too sure of every batch.  Factor \"rows\" therefore changes two things, the number of rows and the quality of s_t^2.  "
            "N4 is R4 with the rule replaced by the true residual variance: it measures that replacement at 4 rows and nothing else.", "",
            "## What may not be said", "", "Nothing about values between or beyond the tested ones, about two factors at once (C4 is one such cell, without a word), other lengths or numbers of regimes, clustered levels, errors that change (v5.33), drift, or a real plant.  An offset in local reference posterior sd is no "
            "offset in the unit of a parameter, and the sd is another one for other rows.  Where no gain is found with one parameter: not that nothing is left to gain.  Not that `mix` against `pooled` shows what recognition is worth.  \"No harm shown\" is not \"no harm\".  Not one number for the whole range.  Scores are against the generating theta, which passed the stated screens.  Not that one law holds over a wider range than the other: nobody asked that here (v5.34 did, about other things).  Which law becomes the main method is the owner's decision.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    g = gather(Path(out), m)
    rows, answers = judged(g["cells"])
    draw(g["cells"], rows, Path(out) / "curves.png")
    keep = {c: dict(theta=q["theta"], curve=q["curve"], recognised={law: told(q["runs"][law]) for law in A.LAWS}, facts=q["facts"]) for c, q in g["cells"].items()}
    return dict(plain(dict(answers=answers, comparisons=rows, cells=keep, whole=g["whole"], edited=edited)), markdown=text(m, g["cells"], rows, answers, g["whole"], edited))
