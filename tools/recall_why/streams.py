"""The streams of v5.55: v5.52's maker with this study's seeds, and for the map with more row counts and more drift.

Part A, causes    v5.52's scenes exact, near, start, middle at 4 and 20 rows, by its own constants
Part B, map       rows 4, 7, 10, 20, 40 times four amounts of drift: `exact` for none, and `middle` with a2 moving along a path by 0.8 to 1.6, 2 to 4 (v5.52's) and 5 to 6.5.  The last needs wider limits for a2, 3 to 12, and its
                  regimes begin nearer the ends of the range.  Four of the 20 cells are cells of part A and run once."""
from __future__ import annotations

import os
from typing import Dict, List, NamedTuple, Optional

from tools.recall_fast.filters import own
from tools.recall_matched import streams as S

from . import fail

Unit, SCENES = S.Unit, ("exact", "near", "start", "middle")
ROWS, MAP_ROWS = S.ROWS, (4, 7, 10, 20, 40)


class Drift(NamedTuple):
    scene: str
    moves: tuple = S.MOVES
    paths: tuple = S.PATHS


DRIFTS: Dict[str, Drift] = {"none": Drift("exact"), "small": Drift("middle", (0.8, 1.6)), "v5.52": Drift("middle"), "large": Drift("middle", (5.0, 6.5), (3.0, 12.0))}
PREFIX = {"none": "exact", "small": "small", "v5.52": "middle", "large": "large"}
CAUSES = {f"{s}{n}": S.Cell(s, n) for n in ROWS for s in SCENES}
MAP = {f"{PREFIX[d]}{n}": (d, n) for n in MAP_ROWS for d in DRIFTS}
CELLS = [*CAUSES, *(c for c in MAP if c not in CAUSES)]
BLOCK, TRIAL = (60000, 60399), range(60900, 60950)
CHECKS = "V555_CHECKS"                                    # set by test_v555.py: no stream of the study while the checks run


class Stuck(Exception):
    pass


def _stuck(text: str):
    raise Stuck(text)


def drawn(d: Drift, **more):
    """v5.52's draw of the regimes with this drift.  Where it gives up, after 100000 tries without room for a sixth regime, the set is thrown away and the same generator goes on; elsewhere nothing changes."""
    once = own(S.drawn, MOVES=d.moves, PATHS=d.paths, fail=_stuck, **more)

    def until(scene: str, r) -> list:
        while True:
            try:
                return once(scene, r)
            except Stuck:
                pass
    return until


def _maker(cell: str, real: bool):
    d, rows = (DRIFTS[MAP[cell][0]], MAP[cell][1]) if cell in MAP else (Drift(CAUSES[cell].scene), CAUSES[cell].rows)
    cells = {cell: S.Cell(d.scene, rows)}

    def guard(_, seed: int) -> None:
        if (BLOCK[0] <= seed <= BLOCK[1]) != real or not real and seed not in TRIAL:
            fail(f"{cell}_{seed}: not a stream of {'the study' if real else 'a trial'}")
        if real and os.environ.get(CHECKS):
            fail("no stream of the study while the checks run")
    plan = own(S.plan, drawn=drawn(d))
    return own(S.make.__wrapped__, CELLS=cells, guard=guard, units=lambda _: [Unit(cell, s) for s in range(BLOCK[0], BLOCK[1] + 1)], TRIAL=TRIAL, source=own(S.source, CELLS=cells, plan=plan))


def make(cell: str, seed: int, real: bool, batches: int = 0):
    if cell not in CELLS:
        fail(f"{cell}: no cell")
    return _maker(cell, real)(Unit(cell, int(seed)), real, batches)
