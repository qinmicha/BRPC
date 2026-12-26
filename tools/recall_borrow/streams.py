"""The streams of v5.29 (docs/notes/v529_spec.md, binding), built by v5.22's code (recall_compare.streams), all with the plant's responses.

    R4      main.  24 new redraws of the 1,200 rows, 4 rows per batch, 288 batches, 24 segments of 12: stream seeds = split ids 4300-4323
    R20     second, never pooled with R4.  12 new redraws, 20 rows per batch, 60 batches, 12 segments of 6 or 4: 4330-4341
Every configuration of the paper's code runs on the first FULL of a kind, where the two rivals are chosen; the winners alone on the others.  The particle seed of a redraw is its split id.
A NEW redraw is built by a job of the study alone; while checks run (CHECKS in the environment) make refuses them to everybody.  OLD: the three redraws of v5.22; development runs on them."""
from __future__ import annotations

import os
from typing import List

from tools.recall_compare import streams as S
from tools.recall_compare.streams import Unit, about, seen                                # noqa: F401

from . import fail

NEW = {"R4": tuple(range(4300, 4324)), "R20": tuple(range(4330, 4342))}
FULL = {"R4": 12, "R20": 6}
OLD = tuple((1080 + i, 400 + 10 * i) for i in range(3))
KINDS = tuple(NEW)
CHECKS = "V529_CHECKS"                                   # set by test_v529.py for itself and for the launches it starts


def units(real: bool, streams: int = 3) -> List[Unit]:
    """All units of the study, or those of a development launch: the first `streams` of the old redraws, in both kinds."""
    return [Unit(k, s, s, s) for k, seeds in NEW.items() for s in seeds] if real else [Unit(k, s, c, c) for k in NEW for s, c in OLD[:streams]]


def make(u: Unit, real: bool):
    """The stream of a unit.  real: asked for by a job of the study."""
    new = {s for v in NEW.values() for s in v}
    if not real and new & {u.seed, u.split, u.particle}:
        fail(f"{u.name}: a new redraw is built by the study alone")
    if os.environ.get(CHECKS) and new & {u.seed, u.split, u.particle}:
        fail(f"{u.name}: no new redraw while the checks run")
    if real and u not in units(True):
        fail(f"{u.name}: not a stream of the study")
    if not real and (u.seed, u.split) not in OLD:
        fail(f"{u.name}: development has the old redraws alone")
    return S.make(u, True)
