"""The streams of v5.28 (docs/notes/v528_spec.md, binding), built by v5.22's code (recall_compare.streams), all with the plant's responses.

    R4      primary.  24 new redraws of the 1,200 rows, 4 rows per batch, 288 batches, 24 segments of 12: stream seeds and split ids 4100-4123.  Our arms run on all of them,
            every configuration of the paper's code on the first FULL, 4100-4111, where the rival is chosen; the winner alone on the others
    P20     6 new redraws, 20 rows per batch, 60 batches, 6 levels in rising order, no level twice: 4130-4135
    PAPER   the paper's own stream and MODE0, its drifting mode: known since long, particle seeds 0-2, the runs of v5.22's stage 2
The particle seed of a redraw is its split id, as in v5.22.
A NEW redraw is built by a job of the study alone (make): neither a development launch nor a check gets one; while the checks run (CHECKS in the environment) make refuses them to everybody.  OLD: the three redraws of v5.22 on which the idea was found; development
runs on these."""
from __future__ import annotations

import os
from typing import List

from tools.recall_compare import streams as S
from tools.recall_compare.streams import Unit, about, seen                                # noqa: F401

from . import fail

NEW = {"R4": tuple(range(4100, 4124)), "P20": tuple(range(4130, 4136))}
FULL = 12                                                # R4 redraws on which every configuration of the paper's code runs and the rival is chosen
OLD = tuple((1080 + i, 400 + 10 * i) for i in range(3))
KNOWN, SEEDS = ("PAPER", "MODE0"), (0, 1, 2)             # particle seeds of v5.22's stage 2
KINDS = ("R4", "P20", *KNOWN)
CHECKS = "V528_CHECKS"                                   # set by test_v528.py for itself and for the launches it starts


def units(real: bool, streams: int = 3) -> List[Unit]:
    """All units of the study, or those of a development launch: the first `streams` of the old redraws and particle seeds."""
    if real:
        out = [Unit(k, s, s, s) for k, seeds in NEW.items() for s in seeds]
    else:
        out = [Unit(k, s, c, c) for k in NEW for s, c in OLD[:streams]]
    return out + [Unit(k, None, None, p) for k in KNOWN for p in (SEEDS if real else SEEDS[:streams])]


def make(u: Unit, real: bool):
    """The stream of a unit.  real: asked for by a job of the study."""
    new = {s for v in NEW.values() for s in v}
    if not real and new & {u.seed, u.split, u.particle}:
        fail(f"{u.name}: a new redraw is built by the study alone")
    if real and u not in units(True):
        fail(f"{u.name}: not a stream of the study")
    if os.environ.get(CHECKS) and new & {u.seed, u.split, u.particle}:
        fail(f"{u.name}: no new redraw while the checks run")
    return S.make(u, True)
