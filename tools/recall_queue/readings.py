"""The readings of v5.45 (docs/notes/v545_spec.md, Readings, binding): v5.43's (tools/recall_direct/readings.py) with this study's order of claims.  Every reading is made against both truths; the claims, against the
projection."""
from __future__ import annotations

from typing import Dict

from tools.recall_direct import readings as X43
from tools.recall_direct.readings import BETTER, KINDS, NOTHING, OPEN, WITHHELD, WORSE, compare          # noqa: F401
from tools.recall_fast.filters import own

RETURNS, NONE = ("Dret", "Eret"), ("Dnew", "Enew")
STEPS = (("BRPC", RETURNS), ("reset learned", RETURNS), ("BRPC", NONE))         # the fixed order; a step holds if SW is BETTER at both variabilities, by ordinary and by large runs
claims = own(X43.claims, STEPS=STEPS, SHARE=dict(Dret="12/15", Dnew="0"))
harm = X43.harm


def physical(pairs: Dict[tuple, dict]) -> str:
    """pairs {(cell, rival): compare of SW / rival on ALL against the physical theta}"""
    say = lambda w: "; ".join(f"{c} / {r} {p['ordinary']['ratio']:.2f}" for (c, r), p in pairs.items() if p["word"] == w) or "none"
    return f"AGAINST THE PHYSICAL THETA, on ALL, no claim: SW is BETTER at {sum(p['word'] == BETTER for p in pairs.values())} of {len(pairs)} places ({say(BETTER)}), WORSE: {say(WORSE)}, UNDECIDED: {say(OPEN)}" + (f", WITHHELD: {say(WITHHELD)}" if any(p["word"] == WITHHELD for p in pairs.values()) else "") + "."


def wider(pairs: Dict[str, dict]) -> str:
    """pairs {cell: compare of SW pop / SW on ALL}: a reading by a rule fixed beforehand, no claim and no part of the order."""
    if any(c not in pairs or pairs[c]["word"] == NOTHING for c in (*RETURNS, *NONE)):
        return "SW pop: no reading, a cell is missing or has one stream."
    show = ", ".join(f"{c} {p['ordinary']['ratio']:.2f} [{p['ordinary']['low']:.2f}, {p['ordinary']['high']:.2f}]" for c, p in pairs.items())
    good, bad = all(pairs[c]["word"] == BETTER for c in NONE), [c for c, p in pairs.items() if p["word"] == WORSE]
    return f"A LAW FOR NEW LABELS THAT IS LEARNED FROM THE OLD ONES {'HELPS' if good and not bad else 'IS NOT SHOWN TO HELP'} here (it helps if SW pop / SW is BETTER in Dnew and Enew and WORSE in no cell" + (f"; WORSE in {', '.join(bad)}" if bad else "") + f"): {show}.  A reading, no claim; ordinary runs alone."
