"""Three transition models in one filter (docs/notes/v548_spec.md, The arms).  The loop is that of POP, tools/recall_pop/pop.py, as it is: likelihood, a label's variance, clouds, their moves, places for a new label, number of
histories, the population law and its learned share are the same code for all.  What differs is one method, `where`: the probability of every continuation of a history, GIVEN a change.

    change-point   Wilson, Nassar and Gold 2010, two levels: a change always opens a new label, no regime returns; the hazard is constant, unknown, and learned by counting changes in every history
    CRP            Stimberg, Ruttor and Opper 2012, equation 8: a change takes a known label k with probability m_k / (M + gamma), m_k the SEGMENTS that had it so far, M their number, or a new one with gamma / (M + gamma).  The
                   present label is among the known ones, as in the paper: a change can leave the label as it is.  gamma is learned on SW's grid; the paper fixes it in a run
    SW             ours, tools/recall_switch/switch.py: first the passages seen from the present label, then such a restaurant, in which the present label is left out.  Without the passages (v5.42's setting `popular`) it is
                   CRP but for the present label.  With them its restaurant counts only the draws that came from it, CRP every segment
Each with births from the uniform law or, `+ T`, also from the population law; SW + T is POP."""
from __future__ import annotations

from typing import NamedTuple

import numpy as np

from tools.recall_fast.filters import own
from tools.recall_pop import pop
from tools.recall_switch.switch import GRID, MOST

GAMMAS = np.array([g for _, g in GRID])                   # every value of gamma as often as alpha has values: SW's law for it


class Renewal(pop.Flagged):
    """Change-point: every change opens a new label."""

    def where(self, goes: str) -> tuple:
        p = np.zeros((len(self.cur), 2, MOST + 1))
        p[:, 1, MOST] = self.k < MOST                     # a history with MOST labels can change no more and loses the mass
        return p, None


class Restaurant(pop.Flagged):
    """CRP over segments, the present label among them."""

    def where(self, goes: str) -> tuple:
        m = self.m * (np.arange(MOST)[None] < self.k[:, None])
        whole = m.sum(1)[:, None] + GAMMAS[None]
        q = np.zeros((len(self.cur), len(GAMMAS), 2, MOST + 1))
        q[:, :, 1, :MOST] = m[:, None] / whole[:, :, None]
        q[:, :, 1, MOST] = GAMMAS[None] / whole * (self.k < MOST)[:, None]
        q /= q.sum((2, 3), keepdims=True)
        return np.einsum("hg,hgrk->hrk", np.exp(self.lg), q), q


MODELS = {"change-point": Renewal, "CRP": Restaurant, "SW": pop.Flagged}


class Arm(NamedTuple):
    model: str
    births: bool                                          # from the population law too


ARMS = {"change-point": Arm("change-point", False), "change-point + T": Arm("change-point", True), "CRP": Arm("CRP", False), "CRP + T": Arm("CRP", True), "SW": Arm("SW", False), "POP": Arm("SW", True)}


def run(world, arm: str, size, floor: float, fit=pop.student, seen: list = None, **more):
    """tools/recall_pop/pop.py: run, with the arm's histories.  fit: the population law of the arms that have one.  seen: gets, before every batch but the first, (the most labels of a history, the weight of the histories that
    have MOST and can open no other)."""
    a = ARMS[arm]

    class Watched(MODELS[a.model]):
        def where(self, goes: str) -> tuple:
            if seen is not None:
                seen.append((int(self.k.max()), float(self.w[self.k >= MOST].sum() / self.w.sum())))
            return super().where(goes)

    return own(pop.run, Flagged=Watched)(world, "hdp", "shared", size, floor, fit=fit if a.births else pop.nobody, **more)
