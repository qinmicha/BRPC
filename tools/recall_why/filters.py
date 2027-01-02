"""POP of v5.52 with parts of it taken from Entrance's side, by its own loop (tools/recall_matched/filters.py: run, tools/recall_forecast/filters.py: POP).

    last    a label remembers its last visit alone: when a visit is over, the batches of the label's earlier visits are dropped and its law is computed again from its prior at birth and the batches of the visit that is left, before the population law is fitted.
            A visit is a run of neighbouring batches that a history gave to the label, so it is POP's own, not the true one
    rule    the residual variance of a batch is Entrance's: max(0.04, least SSE over theta / rows), fixed, batch by batch; nothing about it is learned or remembered
    changes the chance of a change is 1 at the batches given and 0 elsewhere (v5.52's `told`)
Without them the run is v5.52's POP to the last bit (test_v555.py).  Motion, resets and a flat part have no counterpart: a label's theta is constant, and its clouds have no place for a walk."""
from __future__ import annotations

import inspect
from typing import Optional, Sequence

import numpy as np
from scipy.special import gammaln

from tools.recall_fast import filters as Q
from tools.recall_fast import kernels as K
from tools.recall_fast.filters import own
from tools.recall_forecast import filters as F47
from tools.recall_matched import filters as F52
from tools.recall_multi.model import systematic
from tools.recall_noise.filters import Learned
from tools.recall_pop import pop
from tools.recall_several.filters import BOX, Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import fail

PLACES = 8192                                             # of a trimmed law, in strata of the box
LINES = (                                                 # (a line of pop.run, what stands in its place).  A label's batches carry its birth, so that a law of fewer batches keeps the prior that it was born with
    ("            p[:, :, MOST] -= p[:, :, MOST + 1]\n", "            p[:, :, MOST] -= p[:, :, MOST + 1]\n        watch(t, p, H, clouds, laws[t], s, w, a1, b1)\n"),        # v5.47's line
    ("        laws[t] = fit(known())\n", "        clouds = trimmed(world, clouds, t, size, z, tilt)\n        laws[t] = fit(known())\n"),
    ("        return gammaln(a) + K.log_lower(a, b / floor) - a * np.log(b)\n", "        return level(a, b, floor)\n"),
    ("Cloud((t,), x[i]", "Cloud(Batches((t,), t, a0, b0), x[i]"), ("Cloud((*c.of, t), ", "Cloud(c.of.more(t), "),
    ("tilt(c.of[0], ", "tilt(c.of.birth, "), ("{c.of[0] for c in clouds}", "{c.of.birth for c in clouds}"))


class Batches(tuple):
    """A label's batches; birth: the batch before which its prior of theta was fixed; a0, b0: the law of its variance when it was born, draws of equal weight that know nothing of its batches"""
    def __new__(cls, of, birth: int, a0, b0):
        out = super().__new__(cls, of)
        out.birth, out.a0, out.b0 = birth, a0, b0
        return out

    def more(self, t: int):
        return Batches((*self, t), self.birth, self.a0, self.b0)


def learned(a, b, floor: float):
    """POP's: log Z of a variance's law"""
    return gammaln(a) + K.log_lower(a, b / floor) - a * np.log(b)


def fixed(a, b, floor: float):
    """Of a known variance, when the squared errors are already over it: what a batch adds is -SSE / (2 s^2) and nothing else, whatever came before"""
    return -np.asarray(b, float)


def _loop():
    text = inspect.getsource(pop.run)
    for old, new in LINES:
        if text.count(old) != 1:
            fail(f"pop.run: {text.count(old)} times {old!r}")
        text = text.replace(old, new)
    names = dict(pop.run.__globals__, Batches=Batches)
    exec(compile(text, f"{inspect.getsourcefile(pop.run)}, v5.55", "exec"), names)
    return names["run"]


LOOP = _loop()


def last_visit(of: Sequence[int]) -> tuple:
    at = np.flatnonzero(np.diff(of) != 1)
    return tuple(of[at[-1] + 1:]) if len(at) else tuple(of)


def trimmed(world, clouds: list, t: int, size, z, tilt) -> list:
    """Every cloud whose visit ended before batch t - 1 and which holds more than one visit, on its last visit alone: its own prior of theta and law of the variance, both from its birth, times the likelihood of the batches left."""
    out = []
    for c in clouds:
        of = last_visit(c.of)
        if c.of[-1] >= t - 1 or len(of) == len(c.of):
            out.append(c)
            continue
        g = np.random.default_rng([*world.gen(t, 105).integers(2 ** 31, size=2), len(out)])
        x = (BOX * (np.arange(PLACES) + g.random(PLACES)) / PLACES)[:, None]
        i = g.integers(len(c.of.a0), size=PLACES)
        a0, b0, lt = c.of.a0[i], c.of.b0[i], None if c.lt is None else tilt(c.of.birth, x)
        S = pop.sum_of(world, np.array(of), x, np.ones(world.T))
        z1 = z(a0 + 0.5 * world.rows * len(of), b0 + 0.5 * S)
        lw = z1 - z(a0, b0) + (0.0 if lt is None else lt)
        q = np.exp(lw - lw.max())
        j, q = pop.optimal(q / q.sum(), size.points, g.random())
        out.append(pop.Cloud(Batches(of, c.of.birth, c.of.a0, c.of.b0), x[j], np.log(q / q.sum()), a0[j], b0[j], S[j], z1[j], None if lt is None else lt[j]))
    return out


def ruled(world, s2: np.ndarray):
    """(world, law): every batch's squared errors over its own variance, for `fixed`, and the plug of the proposals left at the rule's number.  The forecast of Y means nothing then and is not read."""
    finished = world.sse
    world.sse = lambda b, t, x, v: finished(b, t, x, v / s2)

    class Still(Learned):
        def start(self, t, w, a, b):
            pass
    return world, Still


def restarts(began: Sequence[int]) -> list:
    """The batches at which POP comes to believe in a visit that began after the last of them: where a method restarts that is told what POP knows, when POP knows it."""
    out = []
    for t, s in enumerate(began):
        if s > (out[-1] if out else 0):
            out.append(t)
    return out


def run(st, last: bool = False, rule: bool = False, changes: Optional[Sequence[int]] = None) -> dict:
    """began [batches]: where the present visit began, by the heaviest history after the batch; most: labels of the history that has most, at most pop.MOST, and then it can open no other"""
    z, ahead, floor = SIZE["A"]["ordinary"], F47.Forecaster(st, [st.seed, 0, 0]), NOISE ** 2
    world, more = Q.world(st, "A", Settings()._replace(start=z.start), 0, exact=False), {}
    began, most = [], [1]

    def watch(t, p, H, *rest):
        path = H.path[int(np.argmax(H.w)), :t]            # the histories after batch t - 1
        began.append(int(np.flatnonzero(np.append(True, path[1:] != path[:-1]))[-1]))
        most[0] = max(most[0], int(H.k.max()))
        ahead.pop(t, p, H, *rest)
    names = dict(watch=watch, level=fixed if rule else learned, Flagged=pop.Flagged if changes is None else F52.told(pop.Flagged, changes), trimmed=trimmed if last else lambda world, clouds, *a: clouds)
    if rule:
        world, more["law"] = ruled(world, st.s2)
    r = own(LOOP, **names)(world, F47.GOES, F47.STICKS, z, floor, fit=F47.student, **more)
    path = np.array(r.best)
    began.append(int(np.flatnonzero(np.append(True, path[1:] != path[:-1]))[-1]))
    return dict(theta=r.mean[:, 0].tolist(), se=[v["se"] for v in ahead.rows], change=r.change.tolist(), labels=r.labels.tolist(), began=began, most=max(most[0], len({*r.best})), seconds=r.seconds)
