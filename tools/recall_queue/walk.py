"""BRPC's choice in v5.45: v5.43's walk (tools/recall_direct/walk.py) with two more steps at the low ends of hazard and motion, where the choices of development ended.  Neither wide.py nor v5.43's module changes; their
functions run here with these ladders."""
from __future__ import annotations

from tools.recall_direct import walk as W
from tools.recall_fast.filters import own
from tools.recall_share.motion import Config
from tools.recall_switch import wide

LOW = dict(hazard=(0.0025, 0.005), scale=(0.0025, 0.005))
LADDERS = {k: (*LOW.get(k, ()), *v) for k, v in W.LADDERS.items()}
FULL, ROUNDS, picked = W.FULL, W.ROUNDS, W.picked


class Fine(Config):
    """Config whose name shows a hazard below 0.01, where two decimals would give two configurations one name."""

    @property
    def name(self) -> str:
        n = Config.name.fget(self)
        return n if not self.hazard or self.hazard >= 0.01 else n.replace(f" h {self.hazard:.2f}", f" h {self.hazard:g}", 1)


BY_NAME = own(wide.named, LADDERS=LADDERS, Config=Fine)()
neighbours = own(wide.neighbours, LADDERS=LADDERS, BY_NAME=BY_NAME)
inside = own(wide.inside, neighbours=neighbours, BY_NAME=BY_NAME)
due = own(W.due, inside=inside, _due=own(wide.due, centres=own(wide.centres, BY_NAME=BY_NAME), neighbours=neighbours))
