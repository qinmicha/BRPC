"""The readings of v5.33 (docs/notes/v533_spec.md, Readings, binding): functions of numbers, no files.

Two arms are compared by the ratio of their RMSE, paired by stream (recall_several.readings.ratio: geometric mean, Student's t on the logarithms, 95 %).  Below 1 favours the arm named FIRST.
W: a contrast of theta has a word only if the large runs give the same one; of a limit, only if both upper ends lie on the same side of it.  WITHHELD supports nothing, in either direction: it is
never put as "no harm" or "no difference".  The forecasts of Q4 have no large runs, so W does not reach them, and Q4 says so."""
from __future__ import annotations

import math
from typing import Dict

from tools.recall_several.readings import BETTER, NOTHING, UNDECIDED, WORSE, direction, ratio             # noqa: F401

WITHHELD, WITHIN, BEYOND = "WITHHELD", "WITHIN", "NOT WITHIN"
RETURNS, TIGHT = 1.10, 1.05                               # limits for the upper end of an interval
#   name: (question, (arm, arm), cell, score, limit or None)
CONTRASTS = {
    "Q1": ("Q1", ("theta", "reset"), "B", "RET", None), "Q1 all": ("Q1", ("theta", "reset"), "B", "ALL", None),
    "Q2a": ("Q2(a)", ("response", "theta"), "B", "RET", None), "Q2a limit": ("Q2(a)", ("response", "theta"), "B", "RET", RETURNS), "Q2a A": ("Q2(a)", ("response", "theta"), "A", "RET", None),
    "Q2b": ("Q2(b)", ("both", "theta"), "A", "RET", None), "Q2b RET B": ("Q2(b)", ("both", "theta"), "B", "RET", RETURNS), "Q2b MASK D": ("Q2(b)", ("both", "theta"), "D", "MASK", TIGHT),
    **{f"Q2b ALL {c}": ("Q2(b)", ("both", "theta"), c, "ALL", TIGHT) for c in "ABD"},
    **{f"Q3 {a} {s}": ("Q3", (a, "reset"), "D", s, None) for a in ("theta", "both") for s in ("MASK", "MASK10")}, **{f"Q3 protects {s}": ("Q3", ("both", "theta"), "D", s, None) for s in ("MASK", "MASK10")}}
#   name: (cell, score, (rule, forecast), (rule, forecast), limit or None)
RESPONSES = {"theta B": ("B", "REV", ("theta", "recall"), ("theta", "own"), None), "both B": ("B", "REV", ("both", "recall"), ("both", "own"), TIGHT),
             "both A": ("A", "REV", ("both", "recall"), ("theta", "recall"), TIGHT)}
WINDOWS = dict(MASK="the first two batches of masked regimes", MASK10="the average over the ten batches of masked regimes")
HUSH = "ordinary and large runs disagree, so nothing is said, in either direction"


def side(g: dict, limit: float) -> str:
    return NOTHING if not math.isfinite(g["high"]) else WITHIN if g["high"] <= limit else BEYOND


def word(ordinary: dict, large: dict = None, limit: float = None) -> str:
    """large None: there are no large runs (Q4)."""
    say = direction if limit is None else lambda g: side(g, limit)
    a = say(ordinary)
    return a if large is None or a == say(large) else WITHHELD


def answers(w: Dict[str, str], r: Dict[str, str]) -> Dict[str, tuple]:
    """{question: (its word, what the text says)} from the words of CONTRASTS and of RESPONSES."""
    out, dumb = {}, lambda v: v in (WITHHELD, NOTHING)
    # ---- Q1
    all_b = {BETTER: "over all batches of B it is better too", WORSE: "over all batches of B it is WORSE", UNDECIDED: "over all batches of B the comparison is undecided", WITHHELD: f"over all batches of B {HUSH}"}.get(w["Q1 all"], "over all batches of B there is no reading")
    if w["Q1"] == BETTER:
        out["Q1"] = "SUPPORTED", f"A benefit of borrowing in theta: with theta's evidence, theta is estimated better than with nothing borrowed in the first two batches of a return although the simulator's error has changed; {all_b}."
    else:
        why = {WORSE: "it is WORSE than borrowing nothing", UNDECIDED: "the comparison is undecided", WITHHELD: HUSH}.get(w["Q1"], "there is no reading")
        out["Q1"] = (w["Q1"] if dumb(w["Q1"]) else "NOT SUPPORTED",
                     f"In the first two batches of a return whose error has changed {why}; {all_b}.  The text may NOT claim that borrowing by theta's evidence helps theta for an imperfect simulator whose error moves; the sentences of v5.31 and v5.32 get \"when the error returns too\".")
    # ---- Q2(a)
    a, b, near = w["Q2a A"], w["Q2a"], w["Q2a limit"]
    if b == WORSE:
        out["Q2(a)"] = "THE RESPONSE ALONE IS THE WRONG EVIDENCE", "When the error can change, the response alone is the wrong evidence for WHICH regime is back."
    elif dumb(b) or dumb(near):
        out["Q2(a)"] = (v := WITHHELD if WITHHELD in (b, near) else NOTHING), f"Response against theta as evidence, returns in B: {HUSH if v == WITHHELD else 'no reading'}."
    elif near == BEYOND:
        out["Q2(a)"] = "B UNDECIDED", f"B undecided: not shown that the response alone is the wrong evidence when the error can change, nor that it is within {RETURNS:.2f} of theta's."
    elif a == BETTER:
        out["Q2(a)"] = "ENOUGH FOR WHICH, IN OUR RULE", f"For saying WHICH regime is back the response alone was enough: better than theta's evidence in A and within {RETURNS:.2f} of it in B."
    else:
        out["Q2(a)"] = "NO GAIN SHOWN", f"In B the response alone is within {RETURNS:.2f} of theta's evidence, but it is not shown to be better in A."
    out["Q2(a)"] = out["Q2(a)"][0], out["Q2(a)"][1] + "  `response` is our modular rule with the cut: theta still says WHETHER a regime is born; this is no statement about an iHMM."
    # ---- Q2(b)
    limits = {"Q2b RET B": f"returns in B (limit {RETURNS:.2f})", "Q2b MASK D": f"masked regimes in D (limit {TIGHT:.2f})", **{f"Q2b ALL {c}": f"all batches in {c} (limit {TIGHT:.2f})" for c in "ABD"}}
    beyond, off = [v for k, v in limits.items() if w[k] == BEYOND], [v for k, v in limits.items() if dumb(w[k])]
    if w["Q2b"] == BETTER and not beyond and not off:
        out["Q2(b)"] = "RECOMMENDED: both", "We recommend `both` over `theta`: better in the first two batches of returns in A, and within every limit elsewhere."
    else:
        why = [] if w["Q2b"] == BETTER else [f"returns in A: {HUSH if w['Q2b'] == WITHHELD else w['Q2b'] if w['Q2b'] != NOTHING else 'no reading'}"]
        why += [f"beyond the limit: {', '.join(beyond)}"] * bool(beyond) + [f"no word: {', '.join(off)}"] * bool(off)
        out["Q2(b)"] = "RECOMMENDED: theta", f"`both` is not recommended; we recommend the simpler `theta`.  What is missing for `both`: {'; '.join(why)}."
    # ---- Q3
    say, harm, quiet = [], False, []
    silent = lambda v: [f"in {WINDOWS[s]} {HUSH if x == WITHHELD else 'there is no reading'}" for s, x in v.items() if dumb(x)]
    for arm in ("theta", "both"):
        v = {s: w[f"Q3 {arm} {s}"] for s in WINDOWS}
        bad, rest = ([WINDOWS[s] for s in v if v[s] in of] for of in ((WORSE,), (BETTER, UNDECIDED)))
        harm, quiet = harm or bool(bad), quiet + [x for x in v.values() if dumb(x)]
        say += [f"`{arm}` HARMS theta in {' and in '.join(bad)}."] * bool(bad) + [f"`{arm}`: {'; '.join(silent(v))}."] * bool(silent(v))
        say += [f"`{arm}` in {' and in '.join(rest)}: harm is not shown, which is not a proof that there is none."] * bool(rest)
    guards = {s: w[f"Q3 protects {s}"] for s in WINDOWS}
    good = [WINDOWS[s] for s, v in guards.items() if v == BETTER]
    if good:
        say.append(f"The error's evidence PROTECTS in {' and in '.join(good)}.")
    if silent(guards):
        say.append(f"Whether the error's evidence protects: {'; '.join(silent(guards))}.")
    elif not good:
        say.append("Protection by the error's evidence is not shown.")
    out["Q3"] = ("HARM" if harm else WITHHELD if WITHHELD in quiet else "A PART HAS NO READING" if quiet else "HARM NOT SHOWN") + (", PROTECTS" if good else ""), " ".join(say)
    # ---- Q4
    need = {"theta B": WORSE, "both B": WITHIN, "both A": WITHIN}
    names = {"theta B": "`recall` / `own` of `theta` in B", "both B": f"`recall` / `own` of `both` in B, limit {TIGHT:.2f}", "both A": f"`recall` of `both` / `recall` of `theta` in A, limit {TIGHT:.2f}"}
    miss = [f"{names[k]}: {r[k]}" for k, v in need.items() if r[k] != v]
    out["Q4"] = ("SUPPORTED", "Lend the error only with evidence of its own.") if not miss else ("NOT SUPPORTED", f"The sentence \"lend the error only with evidence of its own\" is not supported ({'; '.join(miss)}).")
    out["Q4"] = out["Q4"][0], out["Q4"][1] + "  The ratios `recall` / `own` are inside each arm; the absolute errors stand beside them.  Recognising theta by theta alone together with a separate probability for the error was not run as an arm of its own.  A supplement: one repetition, no large runs behind it."
    return out
