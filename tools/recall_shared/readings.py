"""The readings of v5.27, evaluated as written (docs/notes/v527_spec.md, "Stage 1", "Stage 2").  Every condition keeps its number beside its limit.

A reading is dict(holds, conditions, beside) as in tools/recall_multi/readings.py: conditions = [dict(what, value, limit, holds)], every one has to hold; beside = numbers without a role.
At d = 5 every condition on our arms is there twice, 16,384/2,048 stay/jump points first, then 4,096/512; at d = 3 there is one budget, 4,096/512.  C is the candidate, GM or G0 (decisions.py);
"both filters" are G0 and GM whichever it is.

Behind a failed gate nothing else is read: stage 1 has G alone, stage 2 no reading and no number at d = 3 (`shown`: the cells of which the report may print anything beside G).

N has the same conditions and limits for both filters and a verdict for each (`met`).  The candidate's alone can end the study.  A filter that misses N may not be said to do no harm, and
`marked` puts that behind every place where the outcome or the report names its correction.  A miss of a no-harm limit, in N and in every other cell, is "no harm not shown"; "harm" is said only of a
ratio that misses its limits with its whole interval above 1 (`harm`).

The correction's own reading (C, and with its limits U, W, D5 and the break cells) asks for the sign: upper end of the interval below 1 and three quarters of the streams.  Its SIZE is put into
words by the interval alone (`size`).  Against the paper's code "clearly lower" keeps the limit 0.85 on the ratio."""
from __future__ import annotations

import math
import re
from typing import Dict, List, Optional

import numpy as np

from tools.recall_multi.readings import POINTS, at_most, below, budgets, reading, share_of, title
from tools.recall_multi.scores import rmse

from . import arms as A
from .scores import CLIPPED, FAMILY_MEAN, LAST, PRIOR_MEAN, RESPONSE, Cell, compare, foreign, logs, turned

LIMITS = dict(distance=0.25, correction=0.10, known=(1.02, 1.05), known_early=(1.05, 1.10), nothing=(1.05, 1.10), nothing_early=(1.10, 1.20), little=(1.10, 1.25), clearly=0.85, size=0.85, response=0.90,
              first_early=(1.05, 1.15), first_late=0.90, choice=0.95, stop=0.95, harm=(1.05, 1.15), share=0.75)
FILTERS = ("GM", "G0")
BREAK = {"V5R": (), "V5I": (), "V5T": (LAST,), "V5M": ("W1",), "V5Q": ()}         # stage 2's break cells and the windows read beside W5
SHARES = ("V5_00", "V5_25", "V5_55", "V5_90")
UNDETECTED = "P-BRPC-F-16384"                             # no detector, never drops its discrepancy: the best paper configuration of v5.24's D5, named beside P*


def of(a: str, k: str) -> str:
    """The arm at budget k; the paper's code and the constants have one size."""
    return a + k if a.split("+")[0] in ("G0", "GM", "R2") else a


def pair(c: Cell, a: str, b: str, k: str = "", window: Optional[str] = None, measure: str = "theta", seeds=None) -> dict:
    return dict(compare(c, of(a, k), of(b, k), window, seeds, measure), points=POINTS[k])


def words(r: dict, k: str) -> str:
    return f"{title(r['cell'], k)}, {r['measure']}, {r['window']}: {r['a']} / {r['b']}"


def no_harm(r: dict, limits: tuple, k: str) -> List[dict]:
    return [at_most(words(r, k), r["ratio"], limits[0]), at_most(f"{words(r, k)}, upper end of the interval", r["hi"], limits[1])]


def harm(r: dict, limits: tuple, k: str) -> List[str]:
    """The ratio in words if it misses its limits and its whole interval lies above 1; any other miss only leaves harm open."""
    missed = not all(q["holds"] for q in no_harm(r, limits, k))
    return [f"{words(r, k)} {r['ratio']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]"] if missed and r["lo"] > 1.0 else []


def spared(asked: List[tuple], beside=()) -> dict:
    """A no-harm reading from (filter, ratio, limits, budget).  holds: every condition; met and harm: each filter's verdict by its own, and its ratios that show harm."""
    con, met, found = [], {}, {}
    for f, r, limits, k in asked:
        own = no_harm(r, limits, k)
        con += own
        met[f] = met.get(f, True) and all(q["holds"] for q in own)
        found[f] = found.get(f, []) + harm(r, limits, k)
    return dict(reading(con, list(beside)), met=met, harm=found)


def state(r: dict, f: str) -> str:
    """A no-harm reading in words, for one filter."""
    n = len(r["harm"][f])
    return "no harm" if r["met"][f] else f"harm in {n} ratio{'s' * (n > 1)}, the whole interval above 1" if n else "no harm not shown"


def lowered(r: dict, k: str, share: bool = True) -> List[dict]:
    """The upper end below 1, better in three quarters of the streams: the rule of the correction's own reading, without a limit on the ratio."""
    return [below(f"{words(r, k)}, upper end of the interval ({r['ratio']:.3f})", r["hi"], 1.0)] + ([share_of(f"{words(r, k)}: streams in which the first is better", r["better"], r["n"])] if share else [])


def lower(r: dict, k: str, limit: Optional[float] = None, share: bool = True) -> List[dict]:
    """The same with the ratio at most `limit`; with 0.85 it is "clearly lower"."""
    return [at_most(words(r, k), r["ratio"], LIMITS["clearly"] if limit is None else limit), *lowered(r, k, share)]


def size(rs: List[dict]) -> str:
    """The size of a gain in words, by the intervals of all budgets: at least or less than 15 %, or the numbers alone."""
    percent = f"{100 * (1 - LIMITS['size']):.0f} %"
    if all(r["hi"] <= LIMITS["size"] for r in rs):
        return f"by at least {percent}"
    if all(r["lo"] > LIMITS["size"] for r in rs):
        return f"by less than {percent}"
    return "to " + " and ".join(f"{r['ratio']:.2f} [{r['lo']:.2f}, {r['hi']:.2f}]" for r in rs) + " of what it is without it"


def other(cand: str) -> str:
    """The filter that is not the candidate."""
    return next(f for f in FILTERS if f != cand)


def sj(x: str, rule: str = "SJ") -> str:
    return f"{x}+{rule}"


# ------------------------------------------------------------------------------------------------------------ G and N
def gate(cells: Dict[str, Cell], names) -> dict:
    con, beside = [], []
    for name in names:
        c, r = cells[name], {}
        for own, exact in (("G0", "E"), ("G0+SJ", "E+SJ")):
            mask = {s: c.windows[s]["W5"] for s in c.seeds}
            runs = {s: c.runs(own, s) if exact == "E" else np.asarray(c.rec[s][exact]["shown_to"], float)[None] for s in c.seeds}      # E+SJ saw the responses of that one run
            to = {s: c.runs(exact, s)[0] for s in c.seeds}
            far = math.sqrt(np.mean([((runs[s] - to[s])[:, mask[s]] ** 2).mean() for s in c.seeds]))
            err = rmse(c.error(exact, "W5"))
            con.append(at_most(f"{name}, W5: RMS distance of {own} to {exact} / RMSE of {exact} ({far:.4f} / {err:.4f})", far / err, LIMITS["distance"]))
            r[exact] = err
        own, exact = pair(c, "G0+SJ", "G0"), pair(c, "E+SJ", "E")
        con.append(at_most(f"{name}, theta, W5: the correction's ratio G0+SJ / G0 ({own['ratio']:.3f}) against E+SJ / E ({exact['ratio']:.3f}), relative distance",
                           abs(own["ratio"] / exact["ratio"] - 1.0), LIMITS["correction"]))
        beside += [own, exact]
    return reading(con, beside)


def harmless(cells: Dict[str, Cell], names, filters=FILTERS, rule: str = "SJ") -> dict:
    """Cells without a discrepancy (S) and with nothing shared (V.._00).  holds: every condition; met: the verdict of each filter, by its own."""
    asked = []
    for name in names:
        c, known = cells[name], name[0] == "S"
        for k in budgets(name):
            for f in filters:
                for m in ("theta", "response"):
                    asked.append((f, pair(c, sj(f, rule), f, k, measure=m), LIMITS["known" if known else "nothing"], k))
                for w in ("W1", "W3"):
                    asked.append((f, pair(c, sj(f, rule), f, k, w), LIMITS["known_early" if known else "nothing_early"], k))
    return spared(asked)


def missing(met: Dict[str, Dict[str, bool]]) -> Dict[str, str]:
    """met: {dimension: N's verdict of each filter} -> {filter that missed N: where, in words}."""
    where = {f: [d for d, v in met.items() if not v[f]] for f in FILTERS}
    return {f: f"missed N at d = {' and '.join(v)}" for f, v in where.items() if v}


def marked(text: str, missed: Dict[str, str]) -> str:
    """The text with "(missed N at d = ..)" behind every <filter>+SJ, at either budget, of a filter that did; once, however often the text comes by."""
    for f, where in missed.items():
        text = re.sub(rf"\b{f}\+SJ(?:x4)?(?![\w+])(?! \({where}\))", rf"\g<0> ({where})", text)
    return text


# ------------------------------------------------------------------------------------------------------------ C, F and the choice of the rule
def gain(cells: Dict[str, Cell], name: str, cand: str) -> dict:
    """C's rule, theta.  missed_by: {filter: the budgets at which it missed the rule}; ours: the candidate's own ratios."""
    c, con, beside, sizes, by = cells[name], [], [], {f: [] for f in FILTERS}, {}
    for k in budgets(name):
        for f in FILTERS:
            r = pair(c, sj(f), f, k)
            asked = lowered(r, k)
            con += asked
            if not all(q["holds"] for q in asked):
                by.setdefault(f, []).append(POINTS[k])
            beside.append(r)
            sizes[f].append(r)
            if name[0] != "D":
                beside.append(pair(c, sj(f), f, k, measure="generating"))
        beside += [pair(c, sj(cand, "SH"), cand, k)]
    return dict(reading(con, beside), size={f: size(v) for f, v in sizes.items()}, missed_by=by, ours=sizes[cand])


def answers(cells: Dict[str, Cell], name: str, cand: str) -> dict:
    """Y's limits, the response."""
    c = cells[name]
    return reading([q for k in budgets(name) for q in lower(pair(c, sj(cand), cand, k, measure="response"), k, LIMITS["response"])],
                   [pair(c, sj(x, rule), x, k, measure="response") for k in budgets(name) for x, rule in ((cand, "SJ"), (other(cand), "SJ"), (cand, "SH"))])


def generating(cells: Dict[str, Cell], name: str) -> dict:
    """The same ratios against the theta that generated the data: may the claim name it beside the projection?"""
    c, con = cells[name], []
    for k in budgets(name):
        for f in FILTERS:
            r = pair(c, sj(f), f, k, measure="generating")
            con += lowered(r, k, share=False)
    return reading(con)


def first_visits(cells: Dict[str, Cell], name: str) -> dict:
    """Where nothing can be recalled: the gain from the third batch of a first visit on, no harm in its first two."""
    c, con = cells[name], []
    for k in budgets(name):
        for f in FILTERS:
            con += no_harm(pair(c, sj(f), f, k, "W1"), LIMITS["first_early"], k) + lower(pair(c, sj(f), f, k, "W3"), k, LIMITS["first_late"], share=False)
    return reading(con, [pair(c, sj(f), f, k, w) for k in budgets(name) for f in FILTERS for w in ("W2", "W4")] if name[2:] != "U" else [])


def without_own(cells: Dict[str, Cell]) -> List[dict]:
    """The ratios of U and F once more, over the batches at which the archive held no row of the running regime (scores.foreign), each with the ratio over all batches (`all`).  A sensitivity: no limit,
    no verdict; it can only take away the name of the gain (`borrowed`).  The batches are chosen by the corrected arm's own closings, so these ratios are not the reading in a better form."""
    out = []
    for name, asked in ((A.MAIN, (("W3", "theta"), ("W1", "theta"))), ("V5U", (("W5", "theta"), ("W3", "theta"), ("W1", "theta"), (RESPONSE, "response")))):
        for k in budgets(name):
            for f in FILTERS:
                out += [dict(foreign(cells[name], of(sj(f), k), of(f, k), w, m), points=POINTS[k], all=pair(cells[name], sj(f), f, k, w, m)) for w, m in asked]
    return out


def choice(cells: Dict[str, Cell], cand: str, harmed: dict) -> dict:
    """SH takes SJ's place in later work only if it is better by 5 % in the main cell and does no harm (`harmed`: harmless(.., rule="SH"))."""
    c, con = cells[A.MAIN], []
    for k in budgets(A.MAIN):
        con += lower(pair(c, sj(cand, "SH"), sj(cand), k), k, LIMITS["choice"], share=False)
    con.append(dict(what=f"{cand}+SH meets every condition of N that is put to {cand}+SJ", value=float(sum(not q["holds"] for q in harmed["conditions"])), limit="0 missed", holds=harmed["holds"]))
    r = [pair(cells[n], sj(cand, "AVG"), b) for n in A.ABLATED for b in (sj(cand), cand)]
    return reading(con, r + [pair(cells[n], sj(cand, "SH"), sj(cand), k) for n in cells if n[1] == "5" and n != A.MAIN for k in budgets(n)])


# ------------------------------------------------------------------------------------------------------------ against the paper
def paper_seeds(c: Cell) -> List[int]:
    return [s for s in c.seeds if any(a.startswith("P-") for a in c.rec[s])]


def ranking(c: Cell, names) -> List[dict]:
    """The configurations under both readings, lowest W5 error first."""
    seeds = paper_seeds(c)
    return sorted((dict(arm=n + q, rmse=rmse(c.error(n + q, "W5", seeds))) for n in names for q in ("", CLIPPED)), key=lambda r: r["rmse"])


def against_paper(cells: Dict[str, Cell], name: str, d: dict, constants=()) -> dict:
    """constants: (constant, window) that the candidate has to beat besides."""
    c, own, seeds, con, beside = cells[name], sj(A.candidate(d)), paper_seeds(cells[name]), [], []
    order = ranking(c, A.contest(d))
    best, second = order[0]["arm"], sj(other(A.candidate(d)))
    undetected = min((v for v in order if v["arm"].removesuffix(CLIPPED) == UNDETECTED), key=lambda v: v["rmse"])["arm"]
    for k in budgets(name):
        con += lower(pair(c, own, best, k, seeds=seeds), k)
        every = [pair(c, own, r["arm"], k, seeds=seeds) for r in order]
        worst = max(every, key=lambda r: r["hi"])
        con.append(below(f"{title(name, k)}, theta, W5: largest upper end of {own} against each of the {len(every)} configurations and readings ({worst['b']})", worst["hi"], 1.0))
        for g, w in constants:
            r = pair(c, own, g, k, w)
            con.append(below(words(r, k), r["ratio"], 1.0))
        beside.append(pair(c, own, best.removesuffix(CLIPPED), k, measure="response", seeds=seeds))
        beside += [pair(c, second, best, k, seeds=seeds)] + [pair(c, own, undetected, k, w, seeds=seeds) for w in ("W5", "W1", "W2")]
    if name == A.MAIN:
        beside += [pair(c, own, A.label(m, A.PUBLISHED), k, seeds=seeds) for k in budgets(name) for m in A.METHODS]
    return dict(reading(con, beside), best=best, ranking=order, undetected=pair(c, own, undetected, budgets(name)[0], seeds=seeds))


def attribution(cells: Dict[str, Cell], name: str, d: dict) -> dict:
    """Two sentences with limits, and the split of ln(PB / our arm) in both orders, theta and response, beside them: into filter, memory and correction for GM+SJ, whoever the candidate is, and
    for G0+SJ as candidate into filter and correction."""
    c, cand, seeds, splits = cells[name], A.candidate(d), paper_seeds(cells[name]), []
    module, more, beside = [], [], []
    size = {how: [A.label("B-BRPC-F", n, how) for n in A.PARTICLES] for how in ("", "own", "ours")}
    for plain, own, ours in zip(size[""], size["own"], size["ours"], strict=True):
        module += lower(compare(c, own, plain, seeds=seeds), "")
        beside += [compare(c, ours, plain, seeds=seeds), compare(c, own, plain, seeds=seeds, measure="response")]
    best = ranking(c, size["own"] + size["ours"])[0]["arm"]
    pb = min(size[""], key=lambda n: rmse(c.error(n, "W5", seeds)))             # by the raw reading, the one that the split takes
    corrected = pb + "+own"
    for k in budgets(name):
        more += lower(pair(c, sj(cand), best, k, seeds=seeds), k)
        for m, end in ((m, end) for end in dict.fromkeys((cand, "GM")) for m in ("theta", "response")):
            f = lambda chain: logs(c, [of(a, k) for a in chain], seeds, m)
            memory = end == "GM"
            one, two = f([pb, "G0", *["GM"] * memory, sj(end)]), f([pb, corrected, "G0+SJ", *["GM+SJ"] * memory])
            parts = dict(filter=(one[0], two[1]), **(dict(memory=(one[1], two[2])) if memory else {}), correction=(one[-1], two[0]))
            splits.append(dict(cell=name, points=POINTS[k], measure=m, start=pb, end=of(sj(end), k), whole=sum(v["log"] for v in one), parts=parts))
    return dict(module=reading(module, beside), more=dict(reading(more), best=best), splits=splits)


# ------------------------------------------------------------------------------------------------------------ break cells, shares, groups
def broken(cells: Dict[str, Cell], name: str, cand: str) -> dict:
    """Harm and gain of one break cell, two readings."""
    c, asked, beside = cells[name], [], []
    for k in budgets(name):
        for f in FILTERS:
            for w in ("W5", *BREAK.get(name, ())):
                asked.append((f, pair(c, sj(f), f, k, w), LIMITS["harm"], k))
            beside += [pair(c, sj(f), f, k, measure=m) for m in ("generating", "response")]
    rs = {k: pair(c, sj(cand), cand, k) for k in budgets(name)}
    return dict(harmless=spared(asked, beside), gain=dict(reading([q for k, r in rs.items() for q in lowered(r, k)], list(rs.values())), size={cand: size(list(rs.values()))}))


def little(cells: Dict[str, Cell], cand: str, name: str = "V5_25") -> dict:
    """A quarter shared, the candidate alone: W5 as in the break cells, first visits by their own limits.  The other filter's ratios stand beside it."""
    c, asked, beside = cells[name], [], []
    for k in budgets(name):
        for w, limits in (("W5", "harm"), ("W1", "little"), ("W3", "little")):
            asked.append((cand, pair(c, sj(cand), cand, k, w), LIMITS[limits], k))
            beside.append(pair(c, sj(other(cand)), other(cand), k, w))
    return spared(asked, beside)


def table_of_shares(cells: Dict[str, Cell], cand: str) -> List[dict]:
    """No limit: the ratio should fall from line to line."""
    return [dict(pair(cells[n], sj(cand), cand, k, measure=m), realised=realised(cells[n])["share"]) for n in SHARES if n in cells for k in budgets(n) for m in ("theta", "response")]


def realised(c: Cell) -> dict:
    """The convention's own shares: what of the regimes' projected discrepancies is common to them; and how often the rule drew again."""
    v = [c.info[s]["shares"] for s in c.seeds if c.info[s].get("shares") is not None]
    if not v:
        return dict(cell=c.name, share=None)
    shared, own = np.array(v, float).T
    out = dict(cell=c.name, share=float(shared.mean() / (shared + own).mean()), total=float((shared + own).mean()))
    if c.info[c.seeds[0]].get("drawn") is not None:
        out.update(drawn=float(np.mean([c.info[s]["drawn"] for s in c.seeds])), moved=float(np.median(np.concatenate([np.asarray(c.info[s]["moved"], float) for s in c.seeds]))))
    return out


def groups(c: Cell, arm: str) -> dict:
    """The archive against the regimes, mean over runs; rho, terms and the correction's simulator work at the end of the stream."""
    g = [v for s in c.seeds for v in c.rec[s][arm]["grouping"]]
    last = [h[-1] for s in c.seeds for h in c.rec[s][arm]["history"] if h]
    out = dict(cell=c.name, arm=arm, **{k: float(np.mean([v[k] for v in g])) for k in ("regimes", "groups", "split", "merged", "archived", "mixed")},
               rho=float(np.mean([h["rho"] for h in last])) if last else 0.0, size=float(np.median([h["size"] for h in last])) if last else 0.0)
    if "extra" in c.rec[c.seeds[0]][arm]:
        e = [v for s in c.seeds for v in c.rec[s][arm]["extra"]]
        out.update(points=float(np.mean([v["points"] for v in e])), general=float(np.mean([v["general"] for v in e])))
    return out


def described(cells: Dict[str, Cell], d: dict) -> List[dict]:
    """The paper's code in the cells with twelve streams: no limit."""
    own, out = sj(A.candidate(d)), []
    for c in cells.values():
        seeds = paper_seeds(c)
        if seeds and c.name not in A.PAPER_STREAMS:
            out += [pair(c, own, A.PB, k, seeds=seeds) for k in budgets(c.name)] + [compare(c, A.PB + "+own", A.PB, seeds=seeds)]
    return out


# ------------------------------------------------------------------------------------------------------------ the stages
def stage1(cells: Dict[str, Cell], d: dict) -> dict:
    cand, g = A.candidate(d), gate(cells, ["V3_55"])
    if not g["holds"]:                                    # nothing else is read, not even computed
        return dict(readings=dict(G=g), stop=dict(ends=True, why=["the gate failed"]), missed={}, candidate=cand, shown=[])
    nothing = ["S5", "V5_00"]
    out = dict(G=g, N=harmless(cells, nothing), C=gain(cells, A.MAIN, cand), Y=answers(cells, A.MAIN, cand), T=generating(cells, A.MAIN), F=first_visits(cells, A.MAIN),
               H=choice(cells, cand, harmless(cells, nothing, (cand,), "SH")), P=against_paper(cells, A.MAIN, d, [(PRIOR_MEAN, "W5")]), A=attribution(cells, A.MAIN, d),
               U=gain(cells, "V5U", cand), UY=answers(cells, "V5U", cand), UF=first_visits(cells, "V5U"), W=gain(cells, "V5W", cand), WY=answers(cells, "V5W", cand),
               WT=generating(cells, "V5W"))
    return dict(readings=out, stop=stop(cells, out, cand), missed=missing({"5": out["N"]["met"]}), candidate=cand, shown=list(cells), without_own=without_own(cells), beside=common(cells, d))


def stop(cells: Dict[str, Cell], r: dict, cand: str) -> dict:
    """The study ends after stage 1, the gate being met: the candidate missed N (the other filter's miss ends nothing), or the correction does not lower theta's error."""
    why = []
    if not r["N"]["met"][cand]:
        why.append(f"the candidate {sj(cand)} misses N where nothing is shared: {state(r['N'], cand)}")
    for k in budgets(A.MAIN):
        q = pair(cells[A.MAIN], sj(cand), cand, k)
        if q["ratio"] > LIMITS["stop"] or not q["hi"] < 1.0:
            why.append(f"{words(q, k)} is {q['ratio']:.3f} [{q['lo']:.3f}, {q['hi']:.3f}]")
    return dict(ends=bool(why), why=why)


def stage2(cells: Dict[str, Cell], main: Cell, zero: Cell, d: dict, met: Dict[str, bool]) -> dict:
    """main, zero: stage 1's V5_55 and V5_00, for the table of shares only; met: stage 1's verdicts on N, which stay what they are.  N at d = 3 ends nothing.
    G missed in any of its four cells: of d = 3 nothing but G is read, and no number of those cells is printed."""
    cand, g = A.candidate(d), gate(cells, ["S3", "V3_00", "V3_90", "D3"])
    cells = {c: v for c, v in cells.items() if g["holds"] or c[1] != "3"}
    three = dict(N=harmless(cells, ["S3", "V3_00"])) if g["holds"] else {}
    met = {"5": dict(met), **{"3": q["met"] for q in three.values()}}
    known = [(PRIOR_MEAN, "W2"), (PRIOR_MEAN, "W5"), (FAMILY_MEAN, "W2"), (FAMILY_MEAN, "W5")]
    out = dict(G=g, **three, DC=gain(cells, "D5", cand), DY=answers(cells, "D5", cand), DP=against_paper(cells, "D5", d, known[:2]),
               DA=attribution(cells, "D5", d), S25=little(cells, cand), **{f"B {n}": broken(cells, n, cand) for n in BREAK})
    out["DP"]["beside"] += [pair(cells["D5"], sj(cand), g, k, w) for g, w in known for k in budgets("D5")]
    return dict(readings=out, shares=table_of_shares({**cells, A.MAIN: main, "V5_00": zero}, cand), missed=missing(met), met=met, candidate=cand, shown=list(cells),
                turned=[turned(s, len(cells["V5T"].info[s]["order"])) for s in cells["V5T"].seeds], beside=common(cells, d))


def common(cells: Dict[str, Cell], d: dict) -> dict:
    """What is printed for every cell and decides nothing."""
    cand = A.candidate(d)
    arms = lambda c: [sj(cand) + k for k in budgets(c.name)] + [a for a in (A.PB + "+own",) if c.has(a, paper_seeds(c) or None)]
    grouped = [groups(sub(c, a), a) for c in cells.values() for a in arms(c)]
    return dict(realised=[realised(c) for c in cells.values()], groups=grouped, described=described(cells, d))


def sub(c: Cell, arm: str) -> Cell:
    """The cell with the streams that have the arm."""
    seeds = c.seeds_of(arm)
    return c if seeds == c.seeds else Cell(c.name, {s: c.info[s] for s in seeds}, {s: c.rec[s] for s in seeds})


# ------------------------------------------------------------------------------------------------------------ what may be said
def by_filter(n: dict, cand: str) -> str:
    """N in stage 1, both verdicts, and for whom "no harm" may be written."""
    met, rest, free = n["met"], other(cand), "no harm without a discrepancy or where nothing is shared"
    if all(met.values()):
        return f"N holds for both filters: {free}."
    if met[cand]:
        return (f"N holds for {sj(cand)}, the candidate: {free}. {sj(rest)} did not meet N ({state(n, rest)}): the study goes by the candidate, that sentence may be written for {sj(cand)} only, and beside "
                f"every number of {sj(rest)}, the split of reading A through it included, stands that it missed N.")
    return (f"N is missed by {sj(cand)}, the candidate, where the correction has nothing to learn: {state(n, cand)}; it is not adopted. "
            + (f"{sj(rest)} meets N, which decides nothing." if met[rest] else f"{sj(rest)} did not meet N either: {state(n, rest)}."))


def beaten(q: dict) -> str:
    """P in words.  The full rule is asked against P* alone, of the other configurations and readings nothing but the interval."""
    missed = sum(not v["holds"] for v in q["conditions"])
    return (f"holds: clearly better than the best configuration and reading of the paper's code; against each of the other {len(q['ranking']) - 1} only the interval was asked to lie below 1, and it does"
            if q["holds"] else f"fails, {missed} of {len(q['conditions'])} conditions missed: no statement that it is clearly better than the paper's code") + f"; best {q['best']}; {named(q)}"


def outcome1(r: dict) -> List[str]:
    q, ok, cand = r["readings"], lambda k: r["readings"][k]["holds"], r["candidate"]
    if not ok("G"):
        return ["The study ENDS after stage 1. G fails: nothing else is read or printed, the filter is repaired first."]
    first = [f"The study {'ENDS after stage 1: ' + '; '.join(r['stop']['why']) if r['stop']['ends'] else 'goes on to stage 2'}.", by_filter(q["N"], cand)]
    out, sized = [], lambda k: sizes(q[k], r["missed"])
    out.append(f"C holds: the correction learned over regimes lowers the error of the projected theta after segment 1, {sized('C')}." if ok("C") else
               f"C fails, {unmet(q['C'])}. No statement that the correction lowers the error of theta.")
    if ok("C"):
        out.append(borrowed(r))
    out.append("Y holds: it lowers the error of the one-batch-ahead response." if ok("Y") else "Y fails: no statement on the response.")
    out.append("T holds: the same direction against the generating theta." if ok("T") else "T fails: the claim is about the projection only.")
    out.append("F holds: the gain is there at first visits." if ok("F") else "F fails: no statement that the gain exists at first visits.")
    out.append("P " + beaten(q["P"]))
    out.append("The correction also helps the paper's code: " + ("yes, it is a module." if q["A"]["module"]["holds"] else "not shown."))
    out.append("Our advantage is more than the correction: " + ("yes" if q["A"]["more"]["holds"] else "not shown") + f" (best corrected paper arm {q['A']['more']['best']}).")
    out.append("H: SH takes SJ's place in later work; sentences on the correction then need both." if ok("H") else "H: SJ stays, the simpler rule.")
    out.append("U (never returning): " + (f"the gain is there without any return, {sized('U')}" if ok("U") else "C's rule is not met") + "; response: " + ("met." if ok("UY") else "not met."))
    out.append("W (ambiguous regimes kept): " + (f"the gain is there too, {sized('W')}." if ok("W") else "C's rule is not met: the claim says 'unambiguous regimes'.") + " Response: " + ("met." if ok("WY") else "not met."))
    return first + [marked(v, r["missed"]) for v in out]


# What C's gain may be called.  W5 also counts what b^ holds of a returning regime's OWN part (1 / G of it): (U holds, F holds) -> the sentence
BORROWED = {
    (True, True): "C, U and F hold: the gain is there where no regime returns and at first visits; it may be called the shared error's.",
    (True, False): "C and U hold, F fails: the gain is there where no regime returns, so it may be called the shared error's; at the first visits of the main cell it is not shown.",
    (False, True): "C and F hold, U fails: the gain is there at the first visits of the main cell, but not shown where no regime returns; the shared error is named with both facts.",
    (False, False): "C holds, U and F fail: the gain may be recall of the returning regimes' own part through b^; it is not called the shared error's."}


def borrowed(r: dict) -> str:
    """What C's gain may be called, limited by the ratios without the running regime's own rows: U or F counts here only if the gain is there without them too, in every filter at every budget."""
    ok, clean = lambda k: r["readings"][k]["holds"], {k: [v for v in r["without_own"] if (v["cell"], v["window"]) == w] for k, w in (("U", ("V5U", "W5")), ("F", (A.MAIN, "W3")))}
    kept = {k: ok(k) and all(v["hi"] < 1.0 for v in clean[k]) for k in clean}
    lost = "".join(f" {k} holds over all batches, but not without the running regime's own rows; it counts here as failed." for k in clean if ok(k) and not kept[k])
    part = lambda k: (f"{min(v['ratio'] for v in clean[k]):.2f} to {max(v['ratio'] for v in clean[k]):.2f}, largest upper end {max(v['hi'] for v in clean[k]):.2f}, "
                      f"{100 * (1 - min(v['kept'] for v in clean[k])):.1f} % of the batches left out at most")
    return (BORROWED[kept["U"], kept["F"]] + lost + " A segment closed too early puts rows of the running regime itself into the archive. Without the batches after such a closing the ratios are, over filters and "
            f"budgets, where no regime returns (W5) {part('U')}; at first visits (W3) {part('F')}.")


def unmet(r: dict) -> str:
    """Which filter missed C's rule, at which budget, and the candidate's own numbers: ratio, interval, streams."""
    return ("missed by " + " and by ".join(f"{sj(f)} at {' and '.join(v)}" for f, v in r["missed_by"].items()) + ". The candidate's own numbers: "
            + "; ".join(f"{q['a']} / {q['b']} {q['ratio']:.3f} [{q['lo']:.3f}, {q['hi']:.3f}], better in {q['better']} of {q['n']} streams" for q in r["ours"]))


def sizes(r: dict, missed: Dict[str, str]) -> str:
    """The size in words of every filter; one phrase if they agree and both met N."""
    v = r["size"]
    return next(iter(v.values())) if len(set(v.values())) == 1 and not missed else "; ".join(f"{sj(f)}: {x}" for f, x in v.items())


def named(r: dict) -> str:
    q = r["undetected"]
    return f"without a detector {q['b']}: {q['a']} / it {q['ratio']:.2f} [{q['lo']:.2f}, {q['hi']:.2f}]."


def outcome2(r: dict) -> List[str]:
    q, five, three, cand = r["readings"], r["met"]["5"], r["met"].get("3"), r["candidate"]
    free = [f"{sj(f)} (d = {'5 and 3' if three and three[f] else '5 only'})" for f in FILTERS if five[f]]
    n = (("N at d = 3, which ends nothing: " + ", ".join(f"{sj(f)} " + ("meets it" if three[f] else f"misses it ({state(q['N'], f)})") for f in FILTERS) if three else "N at d = 3 is not read")
         + ". With stage 1's verdicts, no harm where nothing is shared may be written for " + (" and ".join(free) or "no filter") + ".")
    out = ["G holds in the four cells at d = 3." if q["G"]["holds"] else "G fails at d = 3: nothing else is read or printed of the four cells there, and no sentence is about d = 3.", n,
           "Family D: C " + ("holds" if q["DC"]["holds"] else "fails") + ", Y " + ("holds" if q["DY"]["holds"] else "fails") + ". P " + beaten(q["DP"]),
           f"A quarter shared, {sj(cand)}: {state(q['S25'], cand)}."]
    cells = {k[2:]: v for k, v in q.items() if k.startswith("B ")}
    missed = {c: [f"{sj(f)}: {state(v['harmless'], f)}" for f in FILTERS if not v["harmless"]["met"][f]] for c, v in cells.items()}
    out.append("Break cells that miss their no-harm limits: " + ("; ".join(f"{c} ({', '.join(v)})" for c, v in missed.items() if v) or "none") + ".")
    out.append("Break cells in which the gain survives, C's rule: " + (", ".join(n for n, v in cells.items() if v["gain"]["holds"]) or "none") + ".")
    return [v if v is n else marked(v, r["missed"]) for v in out]
