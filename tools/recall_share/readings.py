"""The readings of v5.40 (docs/notes/v540_spec.md, Readings, binding): functions of numbers, no files.  Ratio, words and W (the large runs have to say the same, else WITHHELD) are v5.36's: two arms are
compared by the ratio of their RMSE, paired by stream, geometric mean, 95 % interval of Student's t on the logarithms; below 1 favours the first.
Every answer is one of the outcomes listed here; nothing is read from the beginning of a text."""
from __future__ import annotations

from typing import Dict, Sequence

from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WITHHELD, WORSE, chain, judged, ratio, word          # noqa: F401
from tools.recall_noise.scores import change as change_scores, variance          # noqa: F401
from tools.recall_several.readings import choose          # noqa: F401
from tools.recall_versus.readings import CLEAR, LOSS, said, under                # noqa: F401

SAME = 0.95                                               # lower end above which the pooled prior is as good within 5 %
ALL = ("S10", "S7", "S4", "S0")                           # the order of every claim, on the score ALL
SHARES = dict(S10="10/14", S7="7/14", S4="4/14", S0="0", T4="4/14 at 20 rows")
KINDS = ("ordinary", "large")

EVERY, DOWN, NOWHERE = "AT EVERY SHARE ASKED", "DOWN TO", "NO MINIMUM SHARE ESTABLISHED"          # how far a claim holds; the last one: it failed at 10/14 already, which does not say that no share would do
WHY = {OPEN: "not shown, which is no proof that there is none", WORSE: "the error is LARGER", WITHHELD: "ordinary and large runs disagree, nothing is said", NOTHING: "no interval"}
MIX, POOL, AS_GOOD = "`mix` BEATS `pool`", "`pool` BEATS `mix`", "`pool` IS AS GOOD, a gain of `mix` above 5 % excluded"      # mix / pool at one share, beside OPEN, WITHHELD, NOTHING
HOLDS, REVERSED, AT_RETURNS, NO_LEAD = "THE LEAD IS THERE", "REVERSED: BRPC IS BETTER", "GAIN AT RETURNS SHOWN, ALL BATCHES UNRESOLVED", "NO LEAD SHOWN"                    # Q4
LOWER, HIGHER, NO_TREND = "THE RATIO IS LOWER AT 10/14 THAN AT 0", "THE RATIO IS HIGHER AT 10/14 THAN AT 0", "NOT SHOWN TO DIFFER BETWEEN 10/14 AND 0"


def claims(pairs: Dict[str, dict], order: Sequence[str]) -> tuple:
    """(outcome, the lowest share claimed or None, text) of a claim made from the highest share down until one is not BETTER."""
    got, stop = chain({c: pairs[c]["word"] for c in order}, order)
    clear = [SHARES[c] for c in got if under(pairs[c], CLEAR)]
    text = ([f"By at least 15 % at {', '.join(clear) or 'none'}."] if got else []) + ([f"Ends at {SHARES[stop]}: {WHY[pairs[stop]['word']]}."] if stop else [])
    after = [f"{SHARES[c]} {pairs[c]['word']}" for c in order[len(got) + 1:]]
    return EVERY if stop is None else DOWN if got else NOWHERE, got[-1] if got else None, "  ".join(text + ([f"Below that, no claim: {', '.join(after)}."] if after else []))


def cost(pair: dict) -> tuple:
    return pair["word"], NOTHING if pair["word"] == NOTHING else f"a loss above 10 % {'excluded' if under(pair, LOSS) else 'NOT excluded'}"


def recognised(pair: dict) -> str:
    """mix / pool at one share."""
    if pair["word"] == OPEN and all(pair[k]["low"] > SAME for k in KINDS):
        return AS_GOOD
    return {BETTER: MIX, WORSE: POOL}.get(pair["word"], pair["word"])


def lead(whole: dict, returns: dict) -> str:
    """Against BRPC at the highest share: on ALL, and on RET.  A loss on ALL goes first, whatever RET says; UNDECIDED and WITHHELD on ALL are both unresolved."""
    if whole["word"] == BETTER:
        return HOLDS
    if whole["word"] == WORSE:
        return REVERSED
    return AT_RETURNS if returns["word"] == BETTER else NO_LEAD


def trend(shift: dict) -> str:
    """shift: the ratio at 10/14 divided by that at 0."""
    return {BETTER: LOWER, WORSE: HIGHER, OPEN: NO_TREND}.get(shift["word"], shift["word"])


def harm(places: Dict[str, dict]) -> tuple:
    """Every place that is WORSE, and by name those that are withheld or have no interval."""
    of = lambda w: [k for k, v in places.items() if v["word"] == w]
    bad, held, dumb = of(WORSE), of(WITHHELD), of(NOTHING)
    word = f"{'HARM at ' + str(len(bad)) if bad else 'HARM NOT SHOWN at any'} of {len(places)} places; {len(held)} WITHHELD, {len(dumb)} without an interval"
    return word, "  ".join(([f"{'; '.join(f'''{k} {places[k]['ordinary']['ratio']:.2f}''' for k in bad)}."] if bad else []) + ([f"Withheld: {'; '.join(held)}."] if held else []) + ([f"No interval: {'; '.join(dumb)}."] if dumb else []))
