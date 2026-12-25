"""tables.md of v5.25 (docs/notes/v525_spec.md with its amendment): the readings with their numbers first, then the tables of the specification.  Text from the numbers of scores.py; nothing that has
a role is computed here."""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Dict, List, Sequence

import numpy as np

from . import memory as M
from . import paper as P
from . import scores as X

TITLES = {"PRED": "PRED (n >= 2)", "REV": "REV (revisits, n >= 2)", "FIRST": "FIRST (first visits, n >= 2)", "N1": "N1 (n = 1)", "ALL": "ALL (whole stream)"}
NAMES = {**{a: f"arm {a}, {v}" for a, v in M.MAIN.items()}, **{a: f"{a}, {v} (reference)" for a, v in M.REFERENCES.items()}, "W": "W, wrong level offered (control)", **{c: c for c in P.CONFIGURATIONS}}
COLUMNS = ("PRED", "REV", "FIRST", "ALL", "N1")
AGAINST = (("4", "Best"), ("3", "Best"), ("2", "Best"), ("1", "Best"), ("2", "1"), ("3", "1"), ("4", "1"), ("4", "3"), ("4", "2"), ("4", "O"), ("4", "V"), ("W", "1"), ("S", "1"))
name = lambda a: a if a == "Best" or a in P.CONFIGURATIONS else f"arm {a}" if a in M.MAIN else a
k0 = lambda v: "-" if not math.isfinite(v) else f"{v / 1000:.1f}"
pct = lambda v: "-" if not math.isfinite(v) else f"{100 * v:.1f} %"
change = lambda v: f"{100 * (v - 1):+.1f} %"


def table(head: Sequence[str], rows: List[Sequence[str]]) -> List[str]:
    return ["", "| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows), ""]


def cell(r: dict) -> str:
    """A paired ratio: mean [range] number below 1; the means per stream seed."""
    return f"{r['mean']:.3f} [{r['low']:.3f}, {r['high']:.3f}] {r['below']}/{r['streams']}; {' '.join(f'{v:.3f}' for v in r['seeds'].values())}"


# ------------------------------------------------------------------------------------------------------------ the readings
def limit(c: dict) -> str:
    d = lambda v: pct(v) if "share" in c["what"] else f"{v:.2f}"
    return f"{d(c['low'])} to {d(c['high'])}" if c["low"] is not None else f"<= {d(c['high'])}"


def readings(rows: List[dict]) -> List[str]:
    out = [[c["reading"], c["part"], c["what"], f"{100 * c['value']:.3f} %" if c["ratio"] is None else f"{c['value']:.4f}", limit(c), "yes" if c["met"] else "NO",
            *(["-"] * 3 if c["ratio"] is None else [f"{c['ratio']['low']:.3f} to {c['ratio']['high']:.3f}", f"{c['ratio']['below']} of {c['ratio']['streams']}",
                                                   ", ".join(f"{s}: {v:.3f}" for s, v in c["ratio"]["seeds"].items())])] for c in rows]
    return table(["reading", "stream type", "what", "value (mean of the per-stream ratios)", "limit", "holds", "range over the streams", "streams below 1", "mean per stream seed"], out)


def sentences(types: Dict[str, SimpleNamespace], v: dict) -> List[str]:
    """What the specification lets the study say for this outcome."""
    out = []
    if v["ended"]:
        out.append(f"**Reading{'s' * (len(v['ended']) > 1)} {', '.join(v['ended'])} missed on at least one stream type: borrowing history gives no clear win in response prediction, and this direction ends until "
                   "there are new data.**")
    if v["repair"]:
        out.append(f"**Reading{'s' * (len(v['repair']) > 1)} {', '.join(v['repair'])} missed on at least one stream type: no claim until the gate is repaired, on other splits.**")
    if v["all"]:
        out.append("**All six readings hold on both stream types.** What may be said, the numbers of a line always together; the memory is credited with the step from arm 1 to arm 4 alone:")
        for part, t in types.items():
            r = {k: X.ratio(t, *q)["mean"] for k, q in dict(x=("4", "Best", "PRED"), y=("4", "Best", "REV"), z=("2", "1", "PRED"), w=("4", "Best", "ALL"), m=("4", "1", "PRED"),
                                                              m_rev=("4", "1", "REV"), d=("3", "1", "PRED"), d_rev=("3", "1", "REV")).items()}
            step = f"arm 4 against arm 1, which is the same without memory, {change(r['m'])} ({change(r['m_rev'])} at revisits)"
            alone = f"borrowing the discrepancy alone (arm 3 against arm 1) {change(r['d'])} ({change(r['d_rev'])} at revisits), borrowing theta alone (arm 2 against arm 1) {change(r['z'])}"
            out.append(f"- {part}: from the second batch of a segment on, arm 4 (our filter, kernel and noise scale, with memory) changes the one-batch-ahead response RMSE by {change(r['x'])} against the best of the "
                       f"paper's configurations ({change(r['y'])} at revisits). " + (f"What the memory of earlier visits gives is the step from arm 1: {step}; {alone}." if r["m"] < 1 else
                                                                                     f"**Memory did not help from the second batch on**: {step}; {alone}. The advantage over the paper's configurations is not the memory's.")
                       + f" Over the whole stream arm 4 changes the RMSE by {change(r['w'])} against the best of the paper's configurations, because the first batch "
                       f"after a change, not predicted by any method here, carries {pct(t.share['4']['mean'])} of the squared error.")
    return [*out, "", "Over the whole stream no win is claimed whatever the outcome, by none of the three measures; no reading is attached to measure b, which was seen before the limits were written. The intervals are "
            "described, not claimed. Nothing is retuned after this run."]


# ------------------------------------------------------------------------------------------------------------ the tables of one stream type
def main_table(t) -> List[str]:
    v, rows = t.values["main"]["a"], []
    for m in X.METHODS:
        one = lambda s: f"{k0(np.mean(v[s][m]))} [{k0(np.min(v[s][m]))}, {k0(np.max(v[s][m]))}]; {np.mean(t.std[s][m]):.3f}" + " **Best**" * (t.best["main"]["a"][s] == m)
        s = t.share[m]
        rows.append([NAMES[m], *(one(s_) for s_ in COLUMNS), f"{pct(s['mean'])} [{pct(s['low'])}, {pct(s['high'])}]"])
    return table(["method", *(TITLES[s] for s in COLUMNS), "share of the squared error at n = 1"], rows)


def ratios(t) -> List[str]:
    return table(["", *(TITLES[s] for s in COLUMNS)], [[f"{name(a)} / {name(b)}", *(cell(X.ratio(t, a, b, s)) for s in COLUMNS)] for a, b in AGAINST])


def against_all(t) -> List[str]:
    """Arms 4 and 1 against every configuration of the paper, for the reader: no reading looks at it."""
    return table(["", *(TITLES[s] for s in COLUMNS)], [[f"{name(a)} / {c}", *(cell(X.ratio(t, a, c, s)) for s in COLUMNS)] for a in ("4", "1") for c in P.CONFIGURATIONS])


def standardised(t) -> List[str]:
    """The same ratios of measure a on the standardised scale; "Best" is chosen on this scale."""
    rows = []
    for a, b in AGAINST[:1] + (("1", "Best"), ("3", "1"), ("4", "1")):
        rows.append([f"{name(a)} / {name(b)}", *(f"{X.paired(t.std[s][a], t.std[s][X.best(t.std[s]) if b == 'Best' else b], t.seeds)['mean']:.3f}" + f" ({X.best(t.std[s])})" * (b == "Best") for s in COLUMNS)])
    return table(["", *(TITLES[s] for s in COLUMNS)], rows)


def other_measures(t) -> List[str]:
    out = []
    for k in ("b", "c"):
        v, show = t.values["main"][k], k0 if k == "b" else (lambda x: f"{x:.4f}")
        rows = [[NAMES[m], *(show(np.mean(v[s][m])) + " **Best**" * (t.best["main"][k][s] == m) for s in COLUMNS)] for m in X.METHODS]
        rows += [[f"{name(a)} / {name(b)}", *(cell(X.ratio(t, a, b, s, k)) for s in COLUMNS)] for a, b in (("4", "Best"), ("3", "Best"), ("1", "Best"), ("3", "1"), ("4", "1"))]
        out += ["", f"Measure {k}, {X.MEASURES[k]}" + (", thousands." if k == "b" else "."), *table(["method", *(TITLES[s] for s in COLUMNS)], rows)]
    return out


def by_batch(t) -> List[str]:
    head = [f"{kind}, n = {b}" for kind in t.by_n for b in X.BINS]
    return table(["method", *head], [[NAMES[m], *(k0(t.by_n[kind][b][m]) for kind in t.by_n for b in X.BINS)] for m in X.METHODS])


def gate_tables(t) -> List[str]:
    g, rows = t.gates, []
    of = lambda a, b: "-" if not b else f"{a} of {b} ({100 * a / b:.1f} %)"
    line = lambda label, x, kind: [label, x["batches"], of(x["fired"], x["batches"]), of(x["candidate_true"], x["fired"]), of(x["pure"], x["fired"]), of(x["check"], x["batches"]), of(x["veto"], x["batches"]),
                                   of(x["wrong"], x["wrong_offered"])]
    for kind in ("revisits", "first visits"):
        rows += [line(f"{kind}, after batch n = {b}", x, kind) for b, x in g["by n"][kind].items() if x["batches"]] + [line(f"{kind}, all", g[kind], kind)]
    out = table(["", "batches", "rule fired", "candidate of the true level", "all segments of its label of the true level", "check accepts", "veto accepts", "W accepted, of the batches in which it is offered"], rows)
    n = lambda who: g[f"labels, {who}"]
    out += ["First visits leave the stream's first segment out: nothing is stored yet. At first visits every acceptance is a false one. "
            f"W is accepted in {of(g['all']['wrong'], g['all']['wrong_offered'])} of all batches in which it is offered.", "",
            f"Labels per stream (true levels per stream: {g['levels']:.1f}): " + "; ".join(f"{who} -" if n(who) is None else f"{who} {n(who)['mean']:.2f} [{n(who)['low']}, {n(who)['high']}], labels that mix levels {n(who)['mixed']}"
                                                                                                                   for who in ("check", "veto", "own kernel")) + ".", "",
            f"Rows borrowed at revisits when the check accepts: {g['borrowed rows']:.1f} on average, the closed segments of the true level hold {g['rows of the true level']:.1f}. Batches in which the repeated observation "
            f"was dropped from the candidate rows: {g['dropped']}.", ""]
    return out


def intervals(t) -> List[str]:
    return table(["method", *(TITLES.get(s, f"{s}, n >= 2") for s in t.coverage)], [[NAMES[m], *("-" if math.isnan(v[m][0]) else f"{v[m][0]:.3f} ({v[m][1]:.3f})" for v in t.coverage.values())] for m in X.METHODS])


def sensitivities(t) -> List[str]:
    rows = []
    for how, words in X.LEFT_OUT.items():
        for a, b in (("4", "Best"), ("3", "1"), ("4", "1")):
            rows.append([words, f"{name(a)} / {name(b)}", *(f"{X.ratio(t, a, b, s, how=how)['mean']:.4f}" + f" ({t.best[how]['a'][s]})" * (b == "Best") for s in COLUMNS)])
    out = ["Rows left out of the scores (measure a, raw NetRevenue, mean of the per-stream ratios):", *table(["scores", "", *(TITLES[s] for s in COLUMNS)], rows)]
    out += [*own_kernel(t)]
    return out


def own_kernel(t) -> List[str]:
    """The sensitivity without mode 0, and the streams on which one of its arms has failed."""
    units = sorted({u for u, _, _ in t.failed})
    out = [f"Arms 1k and 3k failed on {len(units)} of {len(t.units)} streams" + ("." if not units else ": " + "; ".join(f"{u}, {a} ({why})" for u, a, why in t.failed) + ". These streams are left out of the tables below, "
                                                                                 "for arms 1 and 3 too; the arms of the readings, the references and W are not touched by such a failure."), ""]
    if t.late is None:
        return [*out, "No stream is left for the comparison with the kernel fitted without mode 0.", ""]
    l, rho, edge = [f["l"] for f in t.fits], [f["rho"] for f in t.fits], sum(bool(f["edge"]) for f in t.fits)
    pair = (("1k", "1"), ("3k", "3"), ("3", "1"), ("3k", "1k"))
    out += [f"The kernel without mode 0: l and rho by maximum likelihood on the rows of the stream's first segment, then fixed (l {np.min(l):.2f} to {np.max(l):.2f}, median {np.median(l):.2f}; rho {np.min(rho):.1e} to "
            f"{np.max(rho):.1e}, median {np.median(rho):.1e}; {edge} of {len(l)} fits end on the edge of the search box, l 0.1-10 and rho 1e-6-1). Arms 1k and 3k use it also in the check and the labels. They exist from the "
            "end of the first segment on, and when 1k and 3k forecast the first batch after it, they know that the first segment has ended, which no other method is told before that batch's responses arrive. So the tables "
            "of this comparison leave out, for all four arms, the forecasts of the first segment and of the first batch after it; the whole stream (ALL) and n = 1 (N1) are those of the rest.", ""]
    for k, words in X.MEASURES.items():
        v, show = t.late[k], (lambda x: f"{x:.4f}") if k == "c" else k0
        out += [f"Kernel without mode 0, measure {k}, {words}" + ("." if k == "c" else ", thousands."),
                *table(["", *(TITLES[s] for s in COLUMNS)], [[a if a not in M.MAIN else f"arm {a}", *(show(np.mean(v[s][a])) for s in COLUMNS)] for a in ("1", "3", *M.OWN_KERNEL)]
                       + [[f"{name(a)} / {name(b)}", *(cell(X.paired(v[s][a], v[s][b], t.late_seeds)) for s in COLUMNS)] for a, b in pair])]
    return out


def of_type(part: str, t) -> List[str]:
    best = t.best["main"]
    return [f"## {part}: {len(t.units)} streams", "",
            "### RMSE over the rows (measure a): from the second batch on, and over the whole stream", "",
            "Raw NetRevenue in thousands, mean over the streams [range]; after the semicolon the mean on the standardised scale. **Best**: the paper's configuration with the lowest mean of the column. The first batch after "
            "a change (N1) is not predicted by any method here: its forecast comes from the old segment's state.", *main_table(t),
            f"### Paired ratios (measure a, raw), mean [range] streams below 1; mean per stream seed ({', '.join(map(str, sorted(set(t.seeds))))})", "",
            "Best is " + ", ".join(f"{best['a'][s]} on {s}" for s in COLUMNS) + ".", *ratios(t),
            "What theta and the discrepancy each give: arm 2 / arm 1 (theta alone), arm 3 / arm 1 (the discrepancy alone, the cleanest attribution to history), arm 4 / arm 3 (theta on top of it). Arm 1 / Best is not "
            "history: our filter, kernel and scale against theirs.", "",
            "Arm 4 and arm 1 against each of the paper's six configurations. NOT PART OF ANY READING: the readings compare with Best alone.", *against_all(t),
            "On the standardised scale, means of the per-stream ratios:", *standardised(t),
            "### The two other response measures", *other_measures(t),
            "### RMSE by the number n of the batch in its segment", "", "Measure a, raw NetRevenue in thousands, mean over the streams that have such a batch; - : none has.", *by_batch(t),
            "### The gates and the labels", *gate_tables(t),
            "### The 90 % intervals: coverage (mean width, standardised), means over the streams", *intervals(t),
            "### Sensitivities", "", *sensitivities(t)]


# ------------------------------------------------------------------------------------------------------------ the report
def report(types: Dict[str, SimpleNamespace], rows: List[dict], verdict: dict, info: Dict[str, str], times: Dict[str, Dict[str, float]], development: bool) -> str:
    out = ["# v5.25: a remembered discrepancy, one-batch-ahead prediction of the response", ""]
    if development:
        out += ["**DEVELOPMENT RUN on development streams: a check of the code and of the pilot's numbers, not the study.**", ""]
    out += ["Exploratory. The streams are redraws of the same 1,200 rows, and 15 of the 30 scored splits of each stream type had already been looked at before the limits were fixed: ranges over the streams and means per "
            "stream seed describe, they are no confidence statements. Specification: docs/notes/v525_spec.md with its amendment. Adaptive modular prediction: theta is filtered without the discrepancy; the check of the "
            "history uses responses of the segment that also shaped the local theta (causal, but in-sample).", "",
            "## The readings", "", *sentences(types, verdict), *readings(rows),
            "The primary result beside the whole stream (measure a, raw; mean [range] of the per-stream ratios, streams below 1; mean per stream seed):",
            *table(["stream type", "arm 4 / Best, PRED (primary)", "arm 4 / Best, ALL (whole stream)", "arm 4 / Best, ALL, mean of the batch RMSEs (b)", "arm 4 / arm 1, PRED", "arm 4 / arm 1, ALL",
                    "share of arm 4's squared error at n = 1"],
                   [[part, *(cell(X.ratio(t, "4", b, s, k)) for b, s, k in (("Best", "PRED", "a"), ("Best", "ALL", "a"), ("Best", "ALL", "b"), ("1", "PRED", "a"), ("1", "ALL", "a"))), pct(t.share["4"]["mean"])]
                    for part, t in types.items()])]
    for part, t in types.items():
        out += of_type(part, t)
    out += ["## What is compared", "",
            "Rows left out of every score, for every method alike: the two copies of the one repeated observation (t = 47 and t = 180). "
            f"Equal for all: rows and order, emulator A, the box [1, 30] min, the boundaries and the moment they are revealed, the inputs of the batch to forecast. Ours only: the memory, which is the treatment; the kernel "
            f"values l = {M.K.MODE0.l} and rho = {M.K.MODE0.rho} from mode 0 of the same plant, which arm 1 has too; a noise scale that reads the current batch's responses after their forecast is scored. Theirs only: the best "
            "of six configurations chosen on the scored rows; RRA's refit of its kernel. Not neutral: in these replays every level returns exactly, with its emulator error and without observation noise; a near-return, "
            "a noisy response and a repaired emulator are not tested.", "",
            "## Seconds per stream", *table(["", *next(iter(times.values()))], [[part, *(f"{v:.0f}" for v in row.values())] for part, row in times.items()]),
            "## Where this comes from", "", *(f"- {k}: {v}" for k, v in info.items()), ""]
    text = "\n".join(out)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text
