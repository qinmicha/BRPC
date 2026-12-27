"""The report of v5.33 (docs/notes/v533_spec.md, binding): from the records of the jobs to report.json and report.md.  Not in the key of the runs: after a correction delete both and give the same
command; report.md names the files that changed since the launch."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v533 as V
from . import scores as C
from . import streams as S
from .evidence import RULES

SILENT = "does not say"
CELL = dict(A="theta and error return", B="theta returns, error new", D="masked: theta new, response nearly old")
BESIDE = (("theta", "reset"), ("response", "reset"), ("both", "reset"), ("pooled", "reset"), ("mix", "reset"), ("mix", "theta"), ("response", "theta"), ("both", "theta"), ("theta", "pooled"), ("both", "pooled"))
SHOWN = dict(A=("RET", "FIRST", "ALL"), B=("RET", "FIRST", "ALL"), D=("RET", "MASK", "MASK10", "MASK3", "ALL"))


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
span = lambda g: f"{num(g['ratio'])} [{num(g['low'])}, {num(g['high'])}]"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]


# ------------------------------------------------------------------------------------------------------------ from the records
def gather(out, m: dict) -> tuple:
    """(theta {cell: {way: {arm: {stream: {score: RMSE}}}}}, response {cell: {rule: {forecast: {stream: {score: RMSE}}}}}, origins {cell: {arm: ..}}, facts {cell: ..}, all)"""
    theta, response, runs, facts, digests, seconds = {}, {}, {}, {}, [], 0.0
    for name, u in V.jobs("ours", m["plan"]).items():
        r = V.record(out, name, m)
        many = [k for k in A.MANY if m["plan"]["large"]]
        if r["unit"] != list(u) or list(r["runs"]) != list(A.ARMS) or list(r["large"]) != many or any(len(v) != A.REPETITIONS for w in ("runs", "large") for v in r[w].values()):
            V.fail(f"{name}: not the runs of this job")
        digests.append(r["digest"])
        for way, key in (("ordinary", "runs"), ("large", "large")):
            for arm, v in r[key].items():
                theta.setdefault(u.cell, {}).setdefault(way, {}).setdefault(arm, {})[u.name] = C.errors([q["theta"] for q in v], r["truth"], r["segments"], r["masked"])
        for arm, v in r["runs"].items():
            runs.setdefault(u.cell, {}).setdefault(arm, []).extend(v)
        for arm in RULES:
            for k, square in r["runs"][arm][0]["response"].items():
                response.setdefault(u.cell, {}).setdefault(arm, {}).setdefault(k, {})[u.name] = C.responses(square, r["segments"], r["masked"])
        facts.setdefault(u.cell, []).append(r["audit"])
        seconds += r["job_seconds"]
    if len({*digests}) != len(digests):
        V.fail("two units are the same stream")
    return theta, response, {c: {a: together(v) for a, v in q.items()} for c, q in runs.items()}, {c: known(v) for c, v in facts.items()}, dict(streams=len(digests), hours=seconds / 3600)


def together(runs: list) -> dict:
    """The probability scores of some runs of one arm: mean scores, bins added up, [how many false returns, visits] and, of every true change, mean probabilities by kind."""
    add = lambda k: None if runs[0][k] is None else np.sum([r[k] for r in runs], 0).tolist()
    mean = lambda k: None if runs[0][k] is None else float(np.mean([r[k] for r in runs]))
    out = dict(brier=mean("brier"), which=mean("which"), return_bins=add("return_bins"), error_bins=add("error_bins"), false={}, changes={}, recorded=float(np.mean([r["recorded"] for r in runs])))
    if runs[0]["changes"] is not None:
        for kind in (C.FIRST, C.MASKED):
            v = [hit for r in runs for of, hit in r["label"] if of == kind]
            out["false"][kind] = [int(sum(v)), len(v)]
        for kind in (C.RETURN, C.FIRST, C.MASKED):
            v = [row[1:] for r in runs for row in r["changes"] if row[0] == kind and len(row) == 1 + C.EARLY]
            if v:
                out["changes"][kind] = [[None if v[0][i][j] is None else float(np.mean([q[i][j] for q in v])) for j in range(4)] for i in range(C.EARLY)]
    return out


def known(audits: list) -> dict:
    copies = {k: [x for a in audits for x in a["copies"].get(k, [])] for k in ("distance", "c", "moved", "square")}
    return dict(streams=len(audits), ambiguous=float(np.mean([a["ambiguous"] for a in audits])), gain=max(a["gain"] for a in audits), square=float(np.mean([a["square"] for a in audits])),
                additive=float(np.mean([a["additive"] for a in audits])), drawn={k: int(sum(a["drawn"][k] for a in audits)) for k in S.DRAWN},
                copies={k: [min(v), float(np.median(v)), max(v)] for k, v in copies.items() if v})


def paired(a: dict, b: dict, score: str) -> dict:
    """The ratio a / b over the streams that both have."""
    both = [k for k in a if k in b]
    return X.ratio([a[k][score] for k in both], [b[k][score] for k in both])


def contrast(theta: dict, cell: str, way: str, pair: tuple, score: str) -> dict:
    return paired(*(theta.get(cell, {}).get(way, {}).get(arm, {}) for arm in pair), score)


def forecast(response: dict, cell: str, a: tuple, b: tuple, score: str) -> dict:
    """a, b: (rule, forecast)"""
    return paired(*(response.get(cell, {}).get(arm, {}).get(k, {}) for arm, k in (a, b)), score)


def mean(theta: dict, cell: str, way: str, arm: str, score: str) -> float:
    v = [q[score] for q in theta.get(cell, {}).get(way, {}).get(arm, {}).values()]
    return float(np.mean(v)) if v else math.nan


def beside(response: dict, origins: dict) -> dict:
    """What stands with the answers of Q1 and Q4: numbers, no word."""
    right = lambda arm: " and ".join(num(v[0], 2) for v in origins.get("B", {}).get(arm, {}).get("changes", {}).get(C.RETURN, [])) or "-"
    size = lambda cell, arm, k: num(float(np.mean([v["REV"] for v in response[cell][arm][k].values()]))) if cell in response else "-"
    return {"Q1": f"  Probability of the RIGHT level at these returns, after the first and after the second batch: `theta` {right('theta')}.",
            "Q4": "  RMSE against the noiseless response on REV, `recall` and `own`: " + "; ".join(f"in {c} " + ", ".join(f"`{a}` {size(c, a, 'recall')} and {size(c, a, 'own')}" for a in ("theta", "both")) for c in "BA") + "."}


def judged(theta: dict, response: dict, origins: dict) -> tuple:
    """(the contrasts of the readings with their words, the answers)"""
    rows, words, said = [], {}, {}
    for name, (q, pair, cell, score, limit) in X.CONTRASTS.items():
        a, b = (contrast(theta, cell, way, pair, score) for way in ("ordinary", "large"))
        words[name] = w = X.word(a, b, limit)
        rows.append(dict(name=name, question=q, ratio=f"`{pair[0]}` / `{pair[1]}`", cell=cell, score=score, limit=limit, ordinary=a, large=b, word=w,
                         more={arm: mean(theta, cell, "large", arm, score) / mean(theta, cell, "ordinary", arm, score) for arm in pair}))
    for name, (cell, score, a, b, limit) in X.RESPONSES.items():
        g = forecast(response, cell, a, b, score)
        said[name] = w = X.word(g, None, limit)
        rows.append(dict(name=name, question="Q4", ratio=f"`{a[1]}` of `{a[0]}` / `{b[1]}` of `{b[0]}`", cell=cell, score=score, limit=limit, ordinary=g, large=None, word=w, more={}))
    more = beside(response, origins)
    return rows, {q: (v[0], v[1] + more.get(q, "")) for q, v in X.answers(words, said).items()}


# ------------------------------------------------------------------------------------------------------------ text
def of_questions(rows: list) -> list:
    line = lambda r: [r["question"], r["ratio"], f"{r['score']} in {r['cell']}", span(r["ordinary"]), f"{num(r['ordinary']['median'])}; {r['ordinary']['below']} of {r['ordinary']['n']}", span(r["large"]) if r["large"] else "no large runs",
                      f"upper end <= {r['limit']:.2f}" if r["limit"] else "its side of 1", r["word"], ", ".join(f"`{a}` {num(v, 2)}" for a, v in r["more"].items()) or "-"]
    return table(["", "ratio", "score", "geometric mean, 95 %", "median; streams below 1", "with large runs", "asked", "word", "mean RMSE, large / ordinary runs"], [line(r) for r in rows])


def of_theta(theta: dict) -> list:
    return table(["cell", "arm", *(f"{s}, {w}" for s in C.THETA for w in ("ordinary", "large"))],
                 [[c, f"`{a}`", *(num(mean(theta, c, w, a, s)) for s in C.THETA for w in ("ordinary", "large"))] for c in theta for a in A.ARMS])


def of_pairs(theta: dict) -> list:
    out = []
    for c in theta:
        show = lambda g: f"{span(g)}, {g['below']} of {g['n']}"
        out += [f"{c}, {CELL[c]}; ordinary runs:", "", *table(["ratio", *SHOWN[c]], [[f"`{a}` / `{b}`", *(show(contrast(theta, c, "ordinary", (a, b), s)) for s in SHOWN[c])] for a, b in BESIDE])]
    return out


def of_origins(origins: dict) -> list:
    rate = lambda v: "-" if not v or not v[1] else f"{100 * v[0] / v[1]:.0f} % ({v[0]} of {v[1]})"
    rows = [[c, f"`{a}`", num(v["brier"]), SILENT if v["which"] is None else num(v["which"]), num(v["recorded"], 1), *([rate(v["false"][k]) for k in (C.FIRST, C.MASKED)] if v["false"] else [SILENT] * 2)] for c, q in origins.items() for a, v in q.items()]
    out = table(["cell", "arm", "Brier, change or same, per true change", "origin score, per true change", "recorded changes a run", "false returns, new regimes", "false returns, masked regimes"], rows)
    out += ["Mean probabilities at the true changes, after the first and after the second batch of the regime.  Right: the level that is there; at a new or masked regime right is `new`.", ""]
    rows = [[c, f"`{a}`", kind, *(" / ".join(num(v[i][j], 2) for i in range(C.EARLY)) if v[0][j] is not None else SILENT for j in range(4))] for c, q in origins.items() for a, r in q.items() for kind, v in r["changes"].items()]
    out += table(["cell", "arm", "the regime is", "the right level", "a wrong level", "new", "the error is back"], rows)
    for key, what in (("return_bins", "\"return to state k\", after the batch, one entry per state in the archive, zeros too"), ("error_bins", "\"the error of a stored regime is back\", after the batch, one entry per batch")):
        out += [f"Observed share (entries) in ten bins of the probability of {what}:", ""]
        out += table(["cell", "arm", *(f"{i / C.BINS:.1f} to {(i + 1) / C.BINS:.1f}" for i in range(C.BINS))],
                     [[c, f"`{a}`", *([SILENT] + ["-"] * (C.BINS - 1) if v[key] is None else [f"{num(q[2] / q[0], 2)} ({int(q[0])})" if q[0] else "-" for q in v[key]])] for c, w in origins.items() for a, v in w.items()])
    return out


def of_responses(response: dict) -> list:
    rows = []
    for c, q in response.items():
        for a in q:
            for s in ("REV", "MREV") if c == "D" else ("REV",):
                at = [num(float(np.mean([v[s] for v in q[a][k].values()]))) for k in A.KEPT]
                rows.append([c, f"`{a}`", s, *at, span(forecast(response, c, (a, "recall"), (a, "own"), s)), span(forecast(response, c, (a, "recall"), ("theta", "recall"), s)) if a != "theta" else "-"])
    return table(["cell", "rule", "score", *(f"RMSE, {k}" for k in A.KEPT), "`recall` / `own`", "`recall` / `recall` of `theta`"], rows)


def of_streams(facts: dict) -> list:
    out = table(["cell", "streams", "levels drawn", "batches where another basin fits better", "largest gain there", "mean square of the error", "additive share"],
                [[c, f["streams"], f["drawn"]["levels"], f"{100 * f['ambiguous']:.2f} %", num(f["gain"]), num(f["square"]), num(f["additive"], 2)] for c, f in facts.items()])
    out += ["Identified: every other basin, all five coordinates refitted, leaves at least " + f"{100 * S.S5.GAP:.0f} % more misfit.  Levels that passed the older check of one coordinate at a time, and of these refused as not identified: "
            + "; ".join(f"{c} {f['drawn']['sound']}, {f['drawn']['unidentified']}" for c, f in facts.items()) + ".", ""]
    if "D" in facts:
        f = facts["D"]
        r, c = f["drawn"], f["copies"]
        out += [f"D's levels are SELECTED: of {r['bases']} base levels that passed both checks, {r['refused']} were refused for want of a masked copy with c >= {S.LEAST} and a response distance <= {S.NEAREST}; {r['unidentified copies']} of them had only copies whose theta the response does not identify.  "
                "The kept copies (minimum, median, maximum): " + "; ".join(f"{what} {', '.join(num(v) for v in c[k])}" for k, what in (("distance", "mean square distance of the responses"), ("c", "c"), ("moved", "largest move of a coordinate of theta"),
                                                                                                                       ("square", "mean square of the error"))) + ".", ""]
    return out


def text(m: dict, theta: dict, response: dict, origins: dict, facts: dict, whole: dict, rows: list, answers: dict, edited: dict) -> str:
    out = [f"# {V.VERSION}: when theta and the simulator's error return apart, which evidence should say that a regime is back?", "",
           f"{'DEVELOPMENT, no result.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {whole['streams']} different streams, {whole['hours']:.1f} processor hours.", ""]
    if edited:
        out += ["Changed since the launch (none of them makes a record): " + ", ".join(edited) + ".", ""]
    out += ["A: theta and the error return together.  B: theta returns with an error function never seen before.  D: besides true returns, regimes whose theta is new and whose response is the closest to an old one found among the screened candidates: a WORST CASE by construction, with "
            "five such regimes in fifteen by our choice, so ALL in D depends on that number.  Ratios below 1 favour the arm named first; cells are never pooled.  The rules say what is supported, forbidden and recommended; which law becomes the main method is the owner's decision.", "",
            "## The answers", "", *table(["question", "word", "what the text says"], [[q, *v] for q, v in answers.items()]), *of_questions(rows),
            f"W: a word about theta stands only where the large runs give the same one, or the same side of the limit; else {X.WITHHELD}, which supports nothing in either direction.  Q1 and Q2(b) need all their parts; Q2(a), Q3 and Q4 are unadjusted.", "",
            "## Theta, mean RMSE over the streams, box units (0 to 3)", "", *of_theta(theta),
            "RET, MASK, FIRST: the first two batches of returns, of masked regimes, of other new regimes without the opening one.  MASK10: averaged over the ten batches of a masked regime, so it says nothing about how long a harm lasts; MASK3: batches 3 to 10 of it, no word.  ALL: all batches.", "",
            "## Beside them, no word", "", *of_pairs(theta), "## Which regime is it, ordinary runs", "", *of_origins(origins),
            "`mix`, a reference without a word: v5.32's law `both`, theta evidence alone, with half of the uniform part on one broad law fitted to all stored regimes; `new` includes that law.  `theta` and `mix` do not ask whether the error is back.  In B and at masked regimes the error never comes back.", "", "## Response against the noiseless one, a supplement: one repetition", "", *of_responses(response),
            "REV: batches 2 to 10 of a return.  MREV: of a masked regime.  These ratios compare inside one arm: read the absolute errors beside them.  `theta` lends the error whenever theta is back; `response` and `both` lend it with the probability that the error is back.", "",
            "## The streams, audited afterwards", "", *of_streams(facts),
            "## What may not be said", "", "Nothing about how often errors or masked changes occur in a plant; about partly changed errors, near returns of theta, an error that drifts inside a regime, other numbers of rows or parameters.  Not \"robust to discrepancy change\" "
            "without D in the same sentence.  Not \"Bayesian recognition of the error\" without \"modular\" and the cut.  Not that an iHMM fails, nor that one would do: `response` is our modular rule with the cut, in which theta still says whether a regime is born, not the published method.  Not that D is typical.  Scores are against the "
            "generating theta.  The errors are additive, which suits our kernel.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    theta, response, origins, facts, whole = gather(Path(out), m)
    rows, answers = judged(theta, response, origins)
    return dict(plain(dict(answers=answers, questions=rows, theta=theta, response=response, origins=origins, streams=facts, whole=whole, edited=edited)), markdown=text(m, theta, response, origins, facts, whole, rows, answers, edited))
