"""What a job of v5.49 computes on one stream, as plain numbers for its record (docs/notes/v549_spec.md, The arms).  The filter is v5.48's (tools/recall_rivals/models.py) with the transitions of the CRP; only the law of a new
label differs between the three arms of the map.  CONTROLS, at the two largest rho alone: births from either law when no label can be used again (v5.48's `change-point`), and when the filter is TOLD the true changes and opens a
new label at each and nowhere else."""
from __future__ import annotations

from typing import Dict, Optional

import numpy as np

from tools.recall_direct.arms import about
from tools.recall_fast.filters import own
from tools.recall_fast import filters as Q
from tools.recall_pop.arms import merged                                        # noqa: F401
from tools.recall_rivals import models
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import streams as S

PLAIN, HALF, LEARNED = "CRP", "CRP + T half", "CRP + T"
ARMS: Dict[str, tuple] = {PLAIN: ("CRP", None), HALF: ("CRP + T", 0.5), LEARNED: ("CRP + T", None)}            # v5.48's arm; the chance that a new label comes from T, None: learned
CONTROLS: Dict[str, tuple] = {"change-point": ("change-point", None), "change-point + T": ("change-point + T", None), "told": ("told", None), "told + T": ("told + T", None)}
WHERE = (0.85, 0.97)                                      # the rho that have the controls
REPETITIONS = 2
arms = lambda cell: (*ARMS, *(CONTROLS if S.CELLS[cell].rho in WHERE else ()))


def told(firsts) -> type:
    """Histories that change at the batches `firsts` and only there, always to a new label: one segmentation, the true one."""
    class Told(models.Renewal):
        def chance(self, sticks: str, t: int) -> np.ndarray:
            return np.full(len(self.cur), float(t in firsts))
    return Told
family = lambda cell: "B" if S.CELLS[cell].family == "D" else "A"                # the finished worlds: A has the additive simulator's proposals, B asks a simulator for values and derivatives alone


def one(st, f: str, arm: str, rep: int, size: Optional[tuple] = None) -> dict:
    z, seen, (model, share) = size or SIZE[f]["ordinary"], [], {**ARMS, **CONTROLS}[arm]
    go = own(models.run, MODELS={**models.MODELS, "told": told({a for a, *_ in st.info["segments"]})}, ARMS={**models.ARMS, "told": models.Arm("told", False), "told + T": models.Arm("told", True)})
    r = go(Q.world(st, f, Settings()._replace(start=z.start), rep, exact=False), model, z, NOISE ** 2, seen=seen, **({} if share is None else dict(share=share)))
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), born=r.born.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], share=r.share.tolist(), kept=float(r.kept.mean()), most=max(k for k, _ in seen), full=[v for _, v in seen],
                evidence=float(r.lz.sum()), seconds=r.seconds)


def test(st, u: S.Unit) -> dict:
    """{arm: [runs]}"""
    return dict(about(st, u), told=st.info["told"].tolist(), physical=st.info["physical"].tolist(), runs={a: [one(st, family(u.cell), a, n) for n in range(REPETITIONS)] for a in arms(u.cell)})
