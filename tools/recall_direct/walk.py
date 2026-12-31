"""BRPC's choice in v5.43: v5.42's walk (tools/recall_switch/wide.py) on the same ladders, motion's with two steps more at the top, that goes on after round FULL only in the cells whose best configuration does not lie
inside the list yet.  wide.py stays as it is; its functions run here with these ladders."""
from __future__ import annotations

from typing import Dict, List

from tools.recall_fast.filters import own
from tools.recall_switch import wide

LADDERS = dict(wide.LADDERS, scale=(*wide.LADDERS["scale"], 1.28, 2.56))
FULL, ROUNDS = 2, 4                                       # rounds that every cell runs; rounds at most
BY_NAME = own(wide.named, LADDERS=LADDERS)()
neighbours = own(wide.neighbours, LADDERS=LADDERS, BY_NAME=BY_NAME)
inside = own(wide.inside, neighbours=neighbours, BY_NAME=BY_NAME)
_due = own(wide.due, centres=own(wide.centres, BY_NAME=BY_NAME), neighbours=neighbours)
picked = wide.picked


def due(table: Dict[str, Dict[str, Dict[int, float]]], k: int) -> List[str]:
    """What round k runs in a cell, table: its rounds before.  From round FULL + 1 on nothing if the best one is inside."""
    if k > FULL and not inside(picked(table)["winner"].rsplit(", ", 1)[0], table):
        return []
    return _due({"ALL": table})
