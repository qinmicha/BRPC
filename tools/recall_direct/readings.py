"""The readings of v5.43 (docs/notes/v543_spec.md, Readings, binding): functions of numbers, no files.  Ratio and words are v5.36's: two arms are compared by the ratio of their RMSE, paired by stream, geometric mean,
95 % interval of Student's t on the logarithms; below 1 favours the first.  In the cells of the claims the large runs have to give the same word, else WITHHELD; the other cells have ordinary runs alone."""
from __future__ import annotations

from typing import Dict

from tools.recall_noise.readings import BETTER, NOTHING, OPEN, WITHHELD, WORSE, judged, ratio, word          # noqa: F401

STEPS = tuple((rival, cells) for cells in (("A10", "B10"), ("A4", "B4"), ("A0", "B0")) for rival in ("BRPC", "reset learned"))          # the fixed order, the surer steps first; a step holds if SW is BETTER in both families
SHARE = dict(A10="10/14", A4="4/14", A0="0")
KINDS = ("ordinary", "large")
WHY = {OPEN: "not shown, which is no proof that there is none", WORSE: "SW's error is LARGER", WITHHELD: "ordinary and large runs disagree", NOTHING: "no interval"}


def compare(e: dict, a: str, b: str) -> dict:
    """a / b.  e {kind of run: {arm: {stream: RMSE}}}, `large` may be missing."""
    g = {k: ratio([v[a][s] for s in v[a]], [v[b][s] for s in v[a]]) for k, v in e.items() if a in v and b in v}
    return dict(g, word=judged(g["ordinary"], g["large"]) if "large" in g else word(g["ordinary"]))


def claims(words: Dict[tuple, str]) -> tuple:
    """(the steps claimed, the step that ended the order or None, text).  words {(cell, rival): word of SW / rival on ALL}.  The steps after a failed one are not claimed, whatever they show."""
    name, got = lambda s: f"SW better than {s[0]} at {SHARE[s[1][0]]} returns", []
    for s in STEPS:
        w = {c: words.get((c, s[0]), NOTHING) for c in s[1]}
        if any(v != BETTER for v in w.values()):
            bad = "; ".join(f"{c}: {WHY[v]}" for c, v in w.items() if v != BETTER)
            rest = [f"{name(x)}: " + ", ".join(f"{c} {words.get((c, x[0]), NOTHING)}" for c in x[1]) for x in STEPS[len(got) + 1:]]
            return got, s, f"{len(got)} of {len(STEPS)} claims hold" + (": " + "; ".join(map(name, got)) if got else "") + f".  The order ends at \"{name(s)}\" ({bad})." + (f"  Not claimed after that: {'; '.join(rest)}." if rest else "")
        got.append(s)
    return got, None, f"ALL {len(STEPS)} CLAIMS HOLD, on ALL, in both families, by ordinary and large runs: " + "; ".join(map(name, got)) + "."


def breaks(attacked: Dict[str, dict], calm: Dict[str, dict]) -> tuple:
    """(does SW break in a cell?, why).  Nominal, no claim.  attacked, calm {rival: compare of SW / rival on ALL}, in the cell and in the one without the attack, both on the seeds that the two have and by ordinary runs.
    It breaks if against a rival it is WORSE, or not BETTER where it was BETTER without the attack."""
    why = [f"{r}: {p['word']}, {calm[r]['word']} without the attack" for r, p in attacked.items() if p["word"] == WORSE or calm[r]["word"] == BETTER != p["word"]]
    return bool(why), "; ".join(why)


def harm(pairs: Dict[tuple, dict]) -> tuple:
    """(line on ALL, line on the other scores).  pairs {(cell, score, rival): compare of SW / rival}: every place where SW is WORSE, by name, and how many BETTER, UNDECIDED .. beside them."""
    def line(keep, what):
        v = {k: p for k, p in pairs.items() if keep(k[1])}
        of = lambda w: [k for k, p in v.items() if p["word"] == w]
        show = lambda ks: "; ".join(f"{c}{'' if s == 'ALL' else ' ' + s} / {r} {v[c, s, r]['ordinary']['ratio']:.2f}" for c, s, r in ks)
        bad = of(WORSE)
        return (f"{'HARM: SW IS WORSE at ' + str(len(bad)) if bad else 'NO HARM SHOWN at any'} of {len(v)} places {what}" + (f": {show(bad)}" if bad else "") + f".  BETTER at {len(of(BETTER))}, UNDECIDED at {len(of(OPEN))}"
                + (f", WITHHELD: {show(of(WITHHELD))}" if of(WITHHELD) else "") + (f", no interval at {len(of(NOTHING))}" if of(NOTHING) else "") + ".")
    return line(lambda s: s == "ALL", "on ALL"), line(lambda s: s != "ALL", "on RET, LATE and FIRST")
