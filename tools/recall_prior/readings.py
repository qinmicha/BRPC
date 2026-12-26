"""The readings of v5.32 (docs/notes/v532_spec.md, Readings, binding): functions of numbers, no files.

Two arms are compared by the ratio of their RMSE, paired by stream (recall_several.readings.ratio: geometric mean, Student's t on the logarithms, 95 %).  Below 1 favours the arm named FIRST.
A ratio has a word only if the large runs give the same one (W).  WITHHELD never supports anything: it is not BETTER, and it does not count as `not WORSE` either."""
from __future__ import annotations

from typing import Dict

from tools.recall_several.readings import BETTER, NOTHING, UNDECIDED, WORSE, direction, ratio             # noqa: F401

WITHHELD = "WITHHELD"
NOISY = 1.10                                              # mean RMSE on ALL, large runs / ordinary ones
GRID = 0.02                                               # minutes, R4: particles minus grid
QUESTIONS = dict(Q1=(("ours", "pooled"), (("C", "RET"), ("K", "RET"))), Q2=(("ours", "pooled"), (("C", "ALL"), ("K", "ALL"))), Q3=(("ours", "pooled"), (("K", "FIRST"), ("N", "ALL"))),
                 Q4=(("ihmm", "ours"), (("C", "ALL"), ("K", "ALL"), ("N", "ALL"))))
BESIDE = (("ours", "reset"), ("ours", "last"), ("both", "pooled"), ("both", "ours"), ("oracle", "ours"))                                                  # no word


def word(ordinary: dict, large: dict) -> str:
    a, b = direction(ordinary), direction(large)
    return a if a == b else WITHHELD


def answers(words: Dict[str, Dict[tuple, str]]) -> Dict[str, tuple]:
    """{question: (its word, what the text says)} from {question: {(cell, score): word}}."""
    q1, q2, q3, q4, out = *(words[k] for k in QUESTIONS), {}
    yes = all(v == BETTER for v in q1.values())
    say = ("Recognising the regime helps in the first two batches of exact returns, in both cells" if yes else "The text may NOT claim that recognising the regime helps at a return, whatever else is found"
           if q1["K", "RET"] != BETTER else "Not shown in C: the claim about returns needs both cells, so the text may not make it")
    out["Q1"] = "SUPPORTED" if yes else "NOT SUPPORTED", say + ("." if q2["K", "ALL"] == BETTER else "; over all batches no gain over the pooled prior was shown when levels are clustered.")
    held = [c for (c, _), v in q2.items() if v == BETTER]
    out["Q2"] = f"SUPPORTED in {' and '.join(held)}" if held else "NOT SUPPORTED", f"Over all batches a gain over the pooled prior is shown in: {', '.join(held) or 'no cell'}."
    windows = {("K", "FIRST"): "in the first two batches of new regimes in K", ("N", "ALL"): "over all batches in N, where nothing returns"}
    harm, off = ([windows[k] for k, v in q3.items() if v == w] for w in (WORSE, WITHHELD))
    disagree = "ordinary and large runs disagree: nothing is said about harm"
    out["Q3"] = "HARM" if harm else WITHHELD if off else "NO HARM SHOWN", " ".join(
        [f"The pooled prior is better {' and '.join(harm)}."] * bool(harm) + [f"{v[0].upper()}{v[1:]}, {disagree}." for v in off] + ["No harm shown in either window; that is not a proof that there is none."] * (not harm and not off))
    by = ", ".join(f"{v} in {c}" for (c, _), v in q4.items())
    v = list(q4.values())
    better, worse = BETTER in (q4["C", "ALL"], q4["K", "ALL"]), WORSE in v
    if better and not worse and WITHHELD not in v:
        out["Q4"] = "RECOMMENDED: the learned weights", f"We recommend the learned weights (`ihmm`): {by}."
    elif worse and BETTER not in v:
        out["Q4"] = "RECOMMENDED: 1/(2C)", f"The learned weights are worse: we recommend to keep 1/(2C) ({by})."
    elif worse:
        out["Q4"] = "OPPOSITE WORDS", f"The cells contradict each other: {by}. No general recommendation for the learned weights; we keep the simpler law, 1/(2C)."
    else:
        out["Q4"] = WITHHELD if WITHHELD in v else "NO GAIN SHOWN", f"No gain of the learned weights that the rule counts ({by}): we recommend the simpler law, 1/(2C)."
    out["Q4"] = out["Q4"][0], out["Q4"][1] + " This is about all batches, not about returns." + " Q1 is not supported: for a next study we recommend the pooled law or `both`." * (not yes)
    return out
