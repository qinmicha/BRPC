"""What a job of v5.39 computes on one stream, as plain numbers.  The arms are v5.36's filters, by its code: a prior and a noise law, "mix learned".  Theta is recorded in minutes.

boxed(top): the same filter for the box 1 to `top` min.  Its files know one box, 3 units wide, by the constants BOX, and two widths as shares of it: Q, the archive's kernel, and Settings.scales.  While a run
of a wide cell lasts, BOX in the four modules that the run reads is the wider box and the shares are smaller, so that every motion has the same width IN MINUTES.  All other widths (radius of one regime 0.15 units,
smallest Metropolis step, longest guided step, end points that count as one) are in units and a unit is 29/3 min in every cell.  What the box itself defines follows it: the uniform law, the broad law
of `mix`, the truncations.  No file of v5.36 is changed; for 30 min nothing is set to another value."""
from __future__ import annotations

import contextlib
import hashlib

from tools.recall_multi import model
from tools.recall_noise import filters as F36
from tools.recall_noise.arms import one
from tools.recall_prior import filters as F32
from tools.recall_prior import laws
from tools.recall_several import filters as F31
from tools.recall_several.filters import BOX, LARGE, Settings

from . import streams as S

ARMS = ("reset rule", "mix rule", "reset learned", "mix learned")
KNOW = ((F31, "BOX"), (F32, "BOX"), (F36, "BOX"), (laws, "BOX"), (F31, "Q"), (model, "Q"))


@contextlib.contextmanager
def boxed(top: float):
    """Yields the factor on Settings.scales."""
    old, less = [(m, k, getattr(m, k)) for m, k in KNOW], (S.HIGH - S.LOW) / (top - S.LOW)
    try:
        for m, k, v in old:
            setattr(m, k, v / less if k == "BOX" else v * less)
        yield less
    finally:
        for m, k, v in old:
            setattr(m, k, v)


def of_run(r) -> dict:
    return dict(theta=(S.LOW + S.MINUTES * r.mean[:, 0]).tolist(), noise=r.noise.tolist(), change=[float(v) for v in r.now.sum(1)], recorded=int(r.changes), seconds=r.seconds)


def run(st, arm: str, a: Settings, rep: int, top: float):
    with boxed(top) as less:
        return one(st, *arm.split(), a._replace(scales=tuple(v * less for v in a.scales)), rep)


def ours(st, u: S.Unit, settings: Settings = Settings(), large: dict = LARGE) -> dict:
    """An ordinary run of every arm, number 0, and a large one, number 1."""
    top, minutes = S.TOP[u.cell[0]], lambda th: (S.LOW + S.MINUTES * th).tolist()
    go = lambda arm, a, n: of_run(run(st, arm, a, n, top))
    return dict(unit=list(u), digest=st.digest, observed=hashlib.sha256(st.X.tobytes() + st.Y.tobytes()).hexdigest(), truth=minutes(st.theta[:, 0]), best=minutes(st.info["best"]), segments=[list(v) for v in st.info["segments"]], told=st.info["told"].tolist(), rule=st.s2.tolist(),
                sign=st.info["sign"].tolist(), ordinary={k: go(k, settings, 0) for k in ARMS}, large={k: go(k, settings._replace(**large), 1) for k in ARMS})
