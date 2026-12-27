"""The readings of v5.36 (docs/notes/v536_spec.md, Readings, binding): functions of numbers, no files.

Two arms are compared by the ratio of their RMSE, paired by stream: geometric mean, 95 % interval of Student's t on the logarithms.  Below 1 favours the first.
TWO NOISE LAWS, `learned` and `running`, get the same questions and the same evidence, each by itself.  A cell is claimed only if all three priors show it, so nothing is adjusted for three; the cells of a question are asked
in a fixed order and the claim ends at the first that fails, so nothing is adjusted for the cells either.  HARM is looked for everywhere, one interval at a time, unadjusted.
W: where both arms have large runs a word needs the same from them, else WITHHELD, which says nothing in either direction; where one has none the word is marked ALONE."""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np
from scipy.stats import t as student

LEVEL, LIMIT, SHARE = 0.05, 1.10, 0.5                     # LIMIT: of the upper 95 % end, for "loss above 10 % excluded"; SHARE of the told gain, on logarithms
FEW, MANY, BORROW = ("R4", "V4", "C4"), "R20", ("R20", "R4", "C4", "V4")                                # the cells of Q1 and Q4 in their order; Q2's
CONTEST = ("R4", "V4")                                    # where `learned` has to beat `running`
NEW, LAWS, SCORES = ("learned", "running"), ("theta", "mix"), ("RET", "LATE", "FIRST", "ALL")
PLACES = (len(FEW) + 1) * len(SCORES) * (3 + len(LAWS))       # comparisons of HARM for one noise law: three priors against `rule`, two against `reset`
ALONE = "*"                                               # ordinary runs alone; the report explains it once
BETTER, WORSE, OPEN, WITHHELD, NOTHING = "BETTER", "WORSE", "UNDECIDED", "WITHHELD", "no reading"
WHERE = dict(R4="4 rows, 5 parameters", V4="4 rows, 5 parameters, residual variance that differs between regimes", C4="4 rows, 1 parameter", R20="20 rows, 5 parameters")


def ratio(ours: Sequence[float], theirs: Sequence[float]) -> dict:
    v = np.log(np.asarray(ours, float) / np.asarray(theirs, float))
    n = len(v)
    if n < 2 or not np.isfinite(v).all():
        return dict(n=n, ratio=math.nan, low=math.nan, high=math.nan, below=0, sd=math.nan)
    m, sd = float(v.mean()), float(v.std(ddof=1))
    half = float(student.ppf(1.0 - LEVEL / 2.0, n - 1)) * sd / math.sqrt(n)
    return dict(n=n, ratio=math.exp(m), low=math.exp(m - half), high=math.exp(m + half), below=int((v < 0).sum()), sd=sd)


def word(g: dict) -> str:
    return NOTHING if not math.isfinite(g["low"]) else BETTER if g["high"] < 1.0 else WORSE if g["low"] > 1.0 else OPEN


def judged(ordinary: dict, large: dict = None) -> str:
    """The word of a comparison under W."""
    a = word(ordinary)
    return a if large is None or a == word(large) else WITHHELD


def within(ordinary: dict, large: dict = None):
    """Is a loss above LIMIT excluded, by the large runs too?  Asks only for the upper ends, not for a word.  None: no interval."""
    return None if NOTHING in (word(ordinary), word(large or ordinary)) else all(g["high"] <= LIMIT for g in (ordinary, large or ordinary))


def together(words: Sequence[str]) -> str:
    """One word for the three priors: theirs if all agree; NOTHING and WITHHELD go first."""
    return next((w for w in (NOTHING, WITHHELD) if w in words), words[0] if len({*words}) == 1 else OPEN)


def chain(words: Dict[str, str], cells: Sequence[str]) -> tuple:
    """(the claimed cells, the one that ended the claim or None)"""
    out = []
    for c in cells:
        if words[c] != BETTER:
            return out, c
        out.append(c)
    return out, None


def recommended(fit: Dict[str, bool], rival: Dict[tuple, str]) -> tuple:
    """(the law or None, why).  fit {law: eligible}; rival {(prior, cell): word of learned / running on ALL}.  Both eligible: `learned` if BETTER for every prior in one of CONTEST and WORSE for no single prior in
    any cell; BETTER so, but WORSE somewhere: the results conflict, no recommendation; else `running`, the simpler one."""
    if not all(fit.values()):
        one = next((q for q in NEW if fit[q]), None)
        return one, f"Only `{one}` is eligible." if one else "Neither law is eligible."
    good = [c for c in CONTEST if all(w == BETTER for (_, k), w in rival.items() if k == c)]
    bad = [f"`{p}` {c}" for (p, c), w in rival.items() if w == WORSE]
    if good and bad:
        return None, f"CONFLICT: both laws are eligible; `learned` is BETTER than `running` for all three priors in {', '.join(good)}, but WORSE for {', '.join(bad)}."
    if good:
        return "learned", f"Both are eligible; `learned` is BETTER than `running` for all three priors in {', '.join(good)} and WORSE for no prior in any cell."
    return "running", "Both are eligible; `learned` is not shown to be better, and `running` is simpler."


def answers(gain: Dict[tuple, str], share: Dict[tuple, str], borrow: Dict[tuple, str], safe: Dict[tuple, bool], plenty: Dict[tuple, str], harm: Dict[str, List[str]], dumb: Dict[str, List[str]], rival: Dict[tuple, str],
            bare: Dict[str, tuple]) -> Dict[str, tuple]:
    """{question: (word, text)}.  For every noise law q of NEW: gain {(q, cell of FEW): the three priors' common word against `rule` on ALL}; share {q: word, `told` {"told": word of its gain}}; borrow {(q, law, cell):
    word against `reset` on RET}; safe {(q, prior): the bound holds in MANY, None without intervals} and plenty {(q, prior): the word there}; harm, dumb {q: the places, as text}; rival {(prior, cell): word of
    learned / running on ALL}; bare {q: cells where q or `rule` has no large runs}."""
    out, kept = {}, {}
    why = {OPEN: "not shown, which is no proof that there is none", WORSE: "the error is larger", WITHHELD: "ordinary and large runs disagree, nothing is said", NOTHING: "no reading"}
    for q in NEW:
        m = lambda c: ALONE * (c in bare[q])
        got, stop = chain({c: gain[q, c] for c in FEW}, FEW)
        out[f"Q1 `{q}`: smaller error than `rule` at 4 rows, all batches, all three priors?"] = "YES in " + ", ".join(c + m(c) for c in got) if got else "NOT SHOWN", (
            f"Ends at {stop}{m(stop)}: {why[gain[q, stop]]}." if stop else "")
        held = {p: v for (k, p), v in safe.items() if k == q}
        kept[q] = None if None in held.values() else all(held.values())
        apart = [f"`{p}` {plenty[q, p]}" + (" although within the bound" if held[p] and plenty[q, p] == WORSE else " (bound not kept)" if held[p] is False else "") for p in held]
        out[f"Q2 `{q}`: is a loss above 10 % excluded at 20 rows, all batches, all three priors?"] = (
            NOTHING if kept[q] is None else ("LOSS ABOVE 10 % EXCLUDED" if kept[q] else "NOT EXCLUDED") + m(MANY)), f"Which is smaller is another question: {', '.join(apart)}."
        s = share[q]
        out[f"Q3 `{q}`: more than half of what `told` gains, R4?"] = ({BETTER: "YES", WORSE: "LESS THAN HALF"}.get(s, "NOT SHOWN" if s == OPEN else s) if share["told"] == BETTER else "NOT ASKED") + ALONE * (share["told"] == BETTER), (
            "" if share["told"] == BETTER else "`told` itself has no gain here for all three priors.")
        for law in LAWS:
            got, stop = chain({c: borrow[q, law, c] for c in BORROW}, BORROW)
            out[f"Q4 `{q}`: does `{law}` still beat `reset` in the first two batches of returns?"] = "YES in " + ", ".join(c + m(c) for c in got) if got else "NOT SHOWN", (f"Ends at {stop}{m(stop)}: {why[borrow[q, law, stop]]}." if stop else "")
        out[f"HARM `{q}`"] = "HARM at the places listed" if harm[q] else NOTHING if len(dumb[q]) == PLACES else "HARM NOT SHOWN" if not dumb[q] else "HARM NOT SHOWN where there is a word", "  ".join(
            (["; ".join(harm[q]) + "."] if harm[q] else []) + ([f"Nothing is said about: {'; '.join(dumb[q])}."] if 0 < len(dumb[q]) <= 12 else [f"Nothing is said about {len(dumb[q])} places."] if dumb[q] else []))
    cells = [*dict.fromkeys(c for _, c in rival)]
    each = {c: {p: w for (p, k), w in rival.items() if k == c} for c in cells}
    out["Q5 `learned` against `running`, all batches (BETTER favours `learned`)"] = "; ".join(
        f"{c}{ALONE * any(c in bare[q] for q in NEW)} " + (next(iter(v.values())) if len({*v.values()}) == 1 else ", ".join(f"`{p}` {w}" for p, w in v.items())) for c, v in each.items()), "Read cell by cell and prior by prior: no simultaneous guarantee."
    best, because = recommended({q: gain[q, "R4"] == BETTER and kept[q] is True for q in NEW}, rival)
    loss = [f"`{p}`" for (q, p), w in plenty.items() if q == best and w == WORSE]
    out["Fixed rule: which noise law is recommended"] = f"`{best}`" if best else "NONE", " ".join([because] + (
        [f"At 20 rows it is WORSE than `rule` for {', '.join(loss)}, within 10 %."] if loss else []) + ([f"It has {len(harm[best])} HARM places{f' and {len(dumb[best])} without a word' if dumb[best] else ''}, of {PLACES}."] if best else []) + ["Whether it enters the main method is the owner's decision."])
    return out
