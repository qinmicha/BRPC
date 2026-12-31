"""BRPC's two choices in v5.44, by v5.43's walk (tools/recall_direct/walk.py): `tuned` over hazard, sigma and motion, `held` with sigma at the noise for good, over hazard and motion alone.  In a cell of S.FREE both are
made from ONE table, so `tuned` can never be worse than `held` on the choice streams; in the others `tuned` is v5.43's and `held` alone walks."""
from __future__ import annotations

from typing import Dict, List

from tools.recall_direct import arms as A43
from tools.recall_direct import walk as W
from tools.recall_fast.filters import own
from tools.recall_several.streams import NOISE

from . import streams as S

FULL, ROUNDS, BY_NAME, LADDERS = W.FULL, W.ROUNDS, W.BY_NAME, W.LADDERS
HELD = tuple(BY_NAME[f"B-BRPC-F 16384 h {h:.2f} noise {NOISE}"].name for h in (0.05, 0.1, 0.2)) + (BY_NAME[f"C-BRPC-F 16384 noise {NOISE}"].name,)
_steps = own(W.neighbours, LADDERS={k: v for k, v in LADDERS.items() if k != "noise"})
RULES = dict(tuned=(W.inside, W.due), held=(own(W.inside, neighbours=_steps), None))
RULES["held"] = RULES["held"][0], own(W.due, inside=RULES["held"][0], _due=own(W._due, neighbours=_steps))


def kinds(cell: str) -> tuple:
    return ("tuned", "held") if cell in S.FREE else ("held",)


def start(cell: str) -> List[str]:
    return [*(A43.START if cell in S.FREE else ()), *HELD]


def part(kind: str, table: dict) -> dict:
    return {c: v for c, v in table.items() if kind == "tuned" or BY_NAME[c].noise == NOISE}


def due(cell: str, table: Dict[str, dict], k: int) -> List[str]:
    """What round k runs in a cell, for both choices."""
    return [c for c in dict.fromkeys(c for kind in kinds(cell) for c in RULES[kind][1](part(kind, table), k)) if c not in table]


def picked(kind: str, table: dict) -> dict:
    return W.picked(part(kind, table))


def inside(kind: str, winner: str, table: dict) -> List[str]:
    return RULES[kind][0](winner.rsplit(", ", 1)[0], part(kind, table))
