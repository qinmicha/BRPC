"""POP, the strong baseline, and its bridge to the other arms, by finished code: v5.47's forecasting loop around v5.46's filter (tools/recall_forecast/filters.py).

    POP              a label for every regime, theta constant under a label and uniform or from a population law when the label is new, the residual variance of a label learned, changes and returns inferred
    POP, no memory   the same loop, particles, variance and motion, but every change opens a new label with theta uniform (v5.48's `change-point`, with room for a label a batch): POP's estimator without its history

found: the filters infer the changes themselves.  given: the chance of a change is 1 at the true changes and 0 elsewhere; where the change goes is inferred still."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Optional, Sequence

import numpy as np

from tools.recall_fast import filters as Q
from tools.recall_fast.filters import own
from tools.recall_forecast import filters as F47
from tools.recall_pop import pop
from tools.recall_rivals.models import Renewal
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch import switch
from tools.recall_switch.arms import SIZE

from . import fail

POP, FORGETS = "POP", "POP, no memory"


def told(kind, changes: Sequence[int]):
    at = {*map(int, changes)}

    class Told(kind):
        def chance(self, sticks: str, t: int) -> np.ndarray:
            return np.full(len(self.cur), float(t in at))
    return Told


class Unread:
    """In the place of an array that Renewal counts in and never reads: [labels, labels] for every history would not fit."""
    copy = lambda self: self
    __getitem__ = lambda self, at: self
    __iadd__ = lambda self, more: self
    __setitem__ = lambda self, at, value: None


def roomy(most: int):
    """Renewal for `most` labels.  The finished one stops at 48: such a history can change no more, and where theta moves at 20 rows that is reached."""
    class Roomy(Renewal):
        where = own(Renewal.where, MOST=most)
        go = own(switch.Histories.go, MOST=most)

        def __init__(self, *a):
            super().__init__(*a)
            wide = lambda v: np.concatenate([v, np.zeros((1, most - v.shape[1]), v.dtype)], 1)
            self.cloud = np.where(np.arange(most)[None] < 1, 0, -1)
            self.m, self.out, self.at, self.flag, self.n = wide(self.m), wide(self.out), wide(self.at), wide(self.flag), Unread()
    return Roomy


def run(st, arm: str, changes: Optional[Sequence[int]] = None, rep: int = 0) -> dict:
    """{theta [batches], se [batches - 1]: mean square of the forecast's error, change, labels, best, seconds}.  changes: None, or the first batches of the segments but the first."""
    z, ahead = SIZE["A"]["ordinary"], F47.Forecaster(st, [st.seed, rep, 0])
    if arm == POP:
        kind, fit, loop, watch = pop.Flagged, F47.student, F47.POP, ahead.pop
    elif arm == FORGETS:                                  # room for a label a batch
        most = max(len(st.X) + 1, pop.MOST)
        kind, fit, loop, watch = roomy(most), pop.nobody, own(F47.POP, MOST=most), own(F47.Forecaster.pop, pop=SimpleNamespace(MOST=most)).__get__(ahead)
    else:
        fail(f"no arm {arm}")
    r = own(loop, watch=watch, Flagged=kind if changes is None else told(kind, changes))(Q.world(st, "A", Settings()._replace(start=z.start), rep, exact=False), F47.GOES, F47.STICKS, z, NOISE ** 2, fit=fit)
    return dict(theta=r.mean[:, 0].tolist(), se=[v["se"] for v in ahead.rows], change=r.change.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], seconds=r.seconds)
