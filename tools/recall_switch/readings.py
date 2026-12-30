"""The readings of v5.42 (docs/notes/v542_spec.md, Readings, binding): functions of numbers, no files.  Ratio, words and W (the large runs have to say the same, else WITHHELD) are v5.36's: two arms are compared by
the ratio of their RMSE, paired by stream, geometric mean, 95 % interval of Student's t on the logarithms; below 1 favours the first."""
from __future__ import annotations

from typing import Dict

from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WITHHELD, WORSE, judged, ratio, word          # noqa: F401
from tools.recall_noise.scores import change as change_scores                    # noqa: F401

CLEAR, LOSS = 0.95, 1.10                                  # the upper ends that the rule asks for: of `mix` / SW at 10/14; of `mix` / `reset` where nothing returns
KINDS = ("ordinary", "large")
FAMILIES = dict(A=("A10", "A4", "A0"), B=("B10", "B4", "B0"))
OURS = "OUR BORROWING IS BETTER THAN THE ORDINARY SWITCHING MODEL"
THEIRS = "THE ORDINARY SWITCHING MODEL IS BETTER THAN OUR FILTER"
ONE = "THE ORDINARY SWITCHING MODEL IS BETTER THAN OUR FILTER IN ONE FAMILY"
FAILED = "NOT SHOWN THAT OUR BORROWING IS BETTER THAN THE ORDINARY SWITCHING MODEL"
SPLIT = "THE FAMILIES DISAGREE: THE ORDINARY SWITCHING MODEL IS BETTER IN ONE, OUR FILTER IN THE OTHER"
CONSEQUENCE = "For exact returns of constant regimes, and with a setting chosen per cell, the paper's method should then become the switching model or a mixture of both; see A10n for near returns"
LEAD = 0.85                                               # v5.40's "by at least 15 %": both upper ends below it


def under(pair: dict, limit: float) -> bool:
    """The upper end is below the limit, in both kinds of runs."""
    return all(pair[k]["high"] < limit for k in KINDS)


def verdict(top: Dict[str, dict], none: Dict[str, dict], learned: Dict[str, dict] = {}) -> tuple:
    """(word, why) of the rule.  top {family: `mix` / SW on ALL at 10/14}, none {family: `mix` / `reset` on ALL where nothing returns}.  learned: `mix` / SW with the better `hdp` setting,
    in the families where another one was chosen: our claim needs it too.  A win of SW, the chosen one, goes first, whatever else holds."""
    lost, won = [f for f, p in top.items() if p["word"] == WORSE], [f for f, p in top.items() if p["word"] == BETTER]
    gain, cost = [f for f, p in top.items() if under(p, CLEAR) and (f not in learned or under(learned[f], CLEAR))], [f for f, p in none.items() if under(p, LOSS)]
    say = lambda v: ", ".join(v) or "neither family"
    words = lambda q: ", ".join(f"{f} {p['word']}" for f, p in q.items())
    both, more = (", against the chosen setting and the better `hdp` one,", f"  Against `hdp`: {words(learned)}.") if learned else ("", "")
    why = f"`mix` / SW at 10/14: {words(top)}; below {CLEAR} with both intervals{both} in {say(gain)}.{more}  Where nothing returns a loss of 10 % against `reset` is excluded in {say(cost)}."
    if len(lost) == len(top):
        return THEIRS, f"{why}  {CONSEQUENCE}."
    if lost:
        return (SPLIT if won else ONE), f"{why}  It is {', '.join(lost)}.  The claim fails."
    if len(gain) == len(top) and len(cost) == len(none):
        return OURS, why
    return FAILED, f"{why}  \"Not shown\" is not \"as good\"."


def harm(places: Dict[str, dict]) -> tuple:
    """Every place where `mix` is WORSE than SW, and by name those that are withheld or have no interval."""
    of = lambda w: [k for k, v in places.items() if v["word"] == w]
    bad, good, held, dumb = of(WORSE), of(BETTER), of(WITHHELD), of(NOTHING)
    text = lambda name, v: [f"{name}: " + "; ".join(f"{k} {places[k]['ordinary']['ratio']:.2f}" for k in v) + "."] if v else []
    return f"`mix` WORSE at {len(bad)}, BETTER at {len(good)} of {len(places)} places, {len(held)} WITHHELD, {len(dumb)} without an interval", "  ".join([*text("Worse", bad), *text("Better", good), *text("Withheld", held), *text("No interval", dumb)])


def robust(new: dict, old: dict) -> str:
    """Does what v5.40 said against BRPC stand with the wider list?  Its word, and apart from it its "by at least 15 %".  A check on streams that have been seen."""
    if NOTHING in (new["word"], old["word"]):
        return "NO READING"
    if new["word"] == old["word"]:
        if old["word"] == BETTER and under(old, LEAD) != under(new, LEAD):
            return "BETTER, BUT NO LONGER BY AT LEAST 15 %" if under(old, LEAD) else "STANDS, and now by at least 15 %"
        return "STANDS"
    return f"CHANGES from {old['word']} to {new['word']}"


def sign(predicted: float, observed: float) -> str:
    return "the signs agree" if (predicted > 0) == (observed > 0) else "THE SIGNS DIFFER"
