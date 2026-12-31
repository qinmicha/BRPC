"""`SW pop`: SW (tools/recall_switch/switch.py) with one thing changed, the law that theta of a NEW label comes from.

    SW        uniform on the box
    SW pop    (1 - SHARE) x uniform + SHARE x T, T one broad law fitted to the thetas of the labels known so far: `Broad` of tools/recall_prior/laws.py, the law that `mix` uses for the same end, a Student t cut to
              the box, with one pseudo-label at the centre that has the box's own variance.  Before the first label is known it is all uniform
The labels are those of the heaviest history that own at least LEAST batches, the current one too: one law for a new label in all histories, an approximation like the one that SW makes for the variance.
The loop is SW's own function.  It asks the world for the density of the places it has drawn, to take it out of the weights; the world here answers so that the law above is left in the place of the uniform one.
What a label is, is known from outside: a cloud is made with the set of batches that it owns, and the heaviest history's path says which sets are its labels."""
from __future__ import annotations

from typing import NamedTuple

import numpy as np

from tools.recall_fast import filters as Q
from tools.recall_fast import kernels as K
from tools.recall_prior.laws import Broad
from tools.recall_several.filters import BOX
from tools.recall_switch import switch as W

SHARE, LEAST = 0.5, 2                                     # the weight of T is that of `mix`: half of what names no regime


class Label(NamedTuple):
    mean: np.ndarray
    cov: np.ndarray


class Known:
    """What the loop has made so far: its histories and, by the set of batches, its clouds."""

    def __init__(self):
        self.histories, self.clouds = None, {}

    def cloud(self, of, *rest) -> W.Cloud:
        self.clouds[of] = out = W.Cloud(of, *rest)        # a moved cloud takes the place of the one before the move
        return out

    def start(self, T: int) -> W.Histories:
        self.histories = W.Histories(T)
        return self.histories

    def labels(self, t: int) -> list:
        """Before batch t."""
        H = self.histories
        sets = [[tuple(np.flatnonzero(p == k).tolist()) for k in range(n)] for p, n in zip(H.path[:, :t], H.k)]
        self.clouds = {of: self.clouds[of] for v in sets for of in v}                                 # the others are gone for good
        out = [self.clouds[of] for of in sets[int(np.argmax(H.w))] if len(of) >= LEAST]
        means = [(np.exp(c.lw) @ c.x, c) for c in out]
        return [Label(m, ((c.x - m) * np.exp(c.lw)[:, None]).T @ (c.x - m)) for m, c in means]


def switching(world, goes: str, sticks: str, size: W.Size, floor: float, share: float = SHARE) -> W.Run:
    """tools/recall_fast/filters.py: switching, with the law above.  world is this run's own and is changed."""
    known, plain, d = Known(), world.log, world.d

    def log(t: int, x: np.ndarray) -> np.ndarray:
        labels = known.labels(t) if t else []
        return plain(t, x) - (np.log((1.0 - share) + share * BOX ** d * Broad(labels).density(x)) if labels else 0.0)
    world.log = log
    return Q.own(W.run, log_lower=K.log_lower, Cloud=known.cloud, Histories=known.start)(world, goes, sticks, size, floor, Q.Learned)
