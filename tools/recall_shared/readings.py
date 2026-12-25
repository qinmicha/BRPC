"""The readings of v5.27, evaluated as written (docs/notes/v527_spec.md, "Stage 1", "Stage 2").  Every condition keeps its number beside its limit.

A reading is dict(holds, conditions, beside) as in tools/recall_multi/readings.py: conditions = [dict(what, value, limit, holds)], every one has to hold; beside = numbers without a role.
At d = 5 every condition on our arms is there twice, 16,384/2,048 stay/jump points first, then 4,096/512; at d = 3 there is one budget, 4,096/512.  C is the candidate, GM or G0 (decisions.py);
"both filters" are G0 and GM whichever it is.

N has the same conditions and limits for both filters and a verdict for each (`met`).  The candidate's alone can end the study.  A filter that misses N may not be said to do no harm, and
`marked` puts that behind every place where the outcome or the report names its correction.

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
from .scores import FAMILY_MEAN, LAST, PRIOR_MEAN, CLIPPED, Cell, compare, logs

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
    con, own = [], {f: [] for f in filters}
    for name in names:
        c, known = cells[name], name[0] == "S"
        for k in budgets(name):
            for f in filters:
                asked = []
                for m in ("theta", "response"):
                    asked += no_harm(pair(c, sj(f, rule), f, k, measure=m), LIMITS["known" if known else "nothing"], k)
                for w in ("W1", "W3"):
                    asked += no_harm(pair(c, sj(f, rule), f, k, w), LIMITS["known_early" if known else "nothing_early"], k)
                con += asked
                own[f] += asked
    return dict(reading(con), met={f: all(q["holds"] for q in v) for f, v in own.items()})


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


def choice(cells: Dict[str, Cell], cand: str, spared: dict) -> dict:
    """SH takes SJ's place in later work only if it is better by 5 % in the main cell and does no harm (`spared`: harmless(.., rule="SH"))."""
    c, con = cells[A.MAIN], []
    for k in budgets(A.MAIN):
        con += lower(pair(c, sj(cand, "SH"), sj(cand), k), k, LIMITS["choice"], share=False)
    con.append(dict(what=f"{cand}+SH meets every condition of N that is put to {cand}+SJ", value=float(sum(not q["holds"] for q in spared["conditions"])), limit="0 missed", holds=spared["holds"]))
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
    pb = ranking(c, size[""])[0]["arm"].removesuffix(CLIPPED)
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
    c, con, beside = cells[name], [], []
    for k in budgets(name):
        for f in FILTERS:
            for w in ("W5", *BREAK.get(name, ())):
                con += no_harm(pair(c, sj(f), f, k, w), LIMITS["harm"], k)
            beside += [pair(c, sj(f), f, k, measure=m) for m in ("generating", "response")]
    rs = {k: pair(c, sj(cand), cand, k) for k in budgets(name)}
    return dict(harmless=reading(con, beside), gain=dict(reading([q for k, r in rs.items() for q in lowered(r, k)], list(rs.values())), size={cand: size(list(rs.values()))}))


def little(cells: Dict[str, Cell], name: str = "V5_25") -> dict:
    """A quarter shared: W5 as in the break cells, first visits by their own limits."""
    c, con = cells[name], []
    for k in budgets(name):
        for f in FILTERS:
            con += no_harm(pair(c, sj(f), f, k), LIMITS["harm"], k)
            for w in ("W1", "W3"):
                con += no_harm(pair(c, sj(f), f, k, w), LIMITS["little"], k)
    return reading(con)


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
    cand = A.candidate(d)
    nothing = ["S5", "V5_00"]
    out = dict(G=gate(cells, ["V3_55"]), N=harmless(cells, nothing), C=gain(cells, A.MAIN, cand), Y=answers(cells, A.MAIN, cand), T=generating(cells, A.MAIN), F=first_visits(cells, A.MAIN),
               H=choice(cells, cand, harmless(cells, nothing, (cand,), "SH")), P=against_paper(cells, A.MAIN, d, [(PRIOR_MEAN, "W5")]), A=attribution(cells, A.MAIN, d),
               U=gain(cells, "V5U", cand), UY=answers(cells, "V5U", cand), UF=first_visits(cells, "V5U"), W=gain(cells, "V5W", cand), WY=answers(cells, "V5W", cand),
               WT=generating(cells, "V5W"))
    return dict(readings=out, stop=stop(cells, out, cand), missed=missing({"5": out["N"]["met"]}), candidate=cand, beside=common(cells, d))


def stop(cells: Dict[str, Cell], r: dict, cand: str) -> dict:
    """The study ends after stage 1: the gate failed, the candidate failed N (the other filter's miss ends nothing), or the correction does not lower theta's error."""
    why = [] if r["G"]["holds"] else ["the gate failed"]
    if not r["N"]["met"][cand]:
        why.append(f"the candidate {sj(cand)} fails N, it does harm where nothing is shared")
    for k in budgets(A.MAIN):
        q = pair(cells[A.MAIN], sj(cand), cand, k)
        if q["ratio"] > LIMITS["stop"] or not q["hi"] < 1.0:
            why.append(f"{words(q, k)} is {q['ratio']:.3f} [{q['lo']:.3f}, {q['hi']:.3f}]")
    return dict(ends=bool(why), why=why)


def stage2(cells: Dict[str, Cell], main: Cell, zero: Cell, d: dict, met: Dict[str, bool]) -> dict:
    """main, zero: stage 1's V5_55 and V5_00, for the table of shares only; met: stage 1's verdicts on N, which stay what they are.  N at d = 3 ends nothing."""
    cand = A.candidate(d)
    known = [(PRIOR_MEAN, "W2"), (PRIOR_MEAN, "W5"), (FAMILY_MEAN, "W2"), (FAMILY_MEAN, "W5")]
    out = dict(G=gate(cells, ["S3", "V3_00", "V3_90", "D3"]), N=harmless(cells, ["S3", "V3_00"]), DC=gain(cells, "D5", cand), DY=answers(cells, "D5", cand), DP=against_paper(cells, "D5", d, known[:2]),
               DA=attribution(cells, "D5", d), S25=little(cells), **{f"B {n}": broken(cells, n, cand) for n in BREAK})
    out["DP"]["beside"] += [pair(cells["D5"], sj(cand), g, k, w) for g, w in known for k in budgets("D5")]
    return dict(readings=out, shares=table_of_shares({**cells, A.MAIN: main, "V5_00": zero}, cand), missed=missing({"5": met, "3": out["N"]["met"]}), met={"5": dict(met), "3": out["N"]["met"]},
                candidate=cand, beside=common(cells, d))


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
def by_filter(met: Dict[str, bool], cand: str) -> str:
    """N in stage 1, both verdicts, and for whom "no harm" may be written."""
    rest, free = other(cand), "no harm without a discrepancy or where nothing is shared"
    if all(met.values()):
        return f"N holds for both filters: {free}."
    if met[cand]:
        return (f"N holds for {sj(cand)}, the candidate: {free}. {sj(rest)} did not meet N: the study goes by the candidate, that sentence may be written for {sj(cand)} only, and beside every number of "
                f"{sj(rest)}, the split of reading A through it included, stands that it missed N.")
    return (f"N fails for {sj(cand)}, the candidate: the correction does harm where it has nothing to learn; it is not adopted. "
            + (f"{sj(rest)} meets N, which decides nothing." if met[rest] else f"{sj(rest)} did not meet N either."))


def outcome1(r: dict) -> List[str]:
    q, ok, cand = r["readings"], lambda k: r["readings"][k]["holds"], r["candidate"]
    if not ok("G"):
        return ["G fails: nothing else is read, the filter is repaired first."]
    first = [f"The study {'ENDS after stage 1: ' + '; '.join(r['stop']['why']) if r['stop']['ends'] else 'goes on to stage 2'}.", by_filter(q["N"]["met"], cand)]
    out, sized = [], lambda k: sizes(q[k], r["missed"])
    out.append(f"C holds: the correction learned over regimes lowers the error of the projected theta after segment 1, {sized('C')}." if ok("C") else
               f"C fails, {unmet(q['C'])}. No statement that the correction lowers the error of theta.")
    if ok("C"):
        out.append(BORROWED[ok("U"), ok("F")])
    out.append("Y holds: it lowers the error of the one-batch-ahead response." if ok("Y") else "Y fails: no statement on the response.")
    out.append("T holds: the same direction against the generating theta." if ok("T") else "T fails: the claim is about the projection only.")
    out.append("F holds: the gain is there at first visits." if ok("F") else "F fails: no statement that the gain exists at first visits.")
    out.append(("P holds: clearly better than every configuration of the paper's code, best " if ok("P") else "P fails: not clearly better than the paper's code, best ") + q["P"]["best"] + "; " + named(q["P"]))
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
    q, five, three = r["readings"], r["met"]["5"], r["met"]["3"]
    free = [f"{sj(f)} (d = {'5 and 3' if three[f] and q['G']['holds'] else '5 only'})" for f in FILTERS if five[f]]
    n = ("N at d = 3, which ends nothing: " + ", ".join(f"{sj(f)} {'meets' if three[f] else 'misses'} it" for f in FILTERS) + ". With stage 1's verdicts, no harm where nothing is shared may be written for "
         + (" and ".join(free) or "no filter") + ".")
    out = ["G holds in the four cells at d = 3." if q["G"]["holds"] else "G fails at d = 3: see the cell; the sentences on d = 3 are dropped.", n,
           "Family D: C " + ("holds" if q["DC"]["holds"] else "fails") + ", Y " + ("holds" if q["DY"]["holds"] else "fails") + ", P " + ("holds" if q["DP"]["holds"] else "fails") + f" (best {q['DP']['best']}; {named(q['DP'])[:-1]}).",
           "A quarter shared: " + ("no harm." if q["S25"]["holds"] else "harm cannot be excluded.")]
    cells = {k[2:]: v for k, v in q.items() if k.startswith("B ")}
    harm, kept = [n for n, v in cells.items() if not v["harmless"]["holds"]], [n for n, v in cells.items() if v["gain"]["holds"]]
    out.append("Break cells in which harm cannot be excluded: " + (", ".join(harm) or "none") + ".")
    out.append("Break cells in which the gain survives, C's rule: " + (", ".join(kept) or "none") + ".")
    return [v if v is n else marked(v, r["missed"]) for v in out]
