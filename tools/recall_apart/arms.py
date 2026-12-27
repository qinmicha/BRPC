"""What a job of v5.33 computes on one stream, as plain numbers for its record.  Theta is in box units, 0 to 3."""
from __future__ import annotations

import numpy as np

from tools.recall_prior import filters as F2
from tools.recall_several.filters import BOX, LARGE, Settings

from . import filters, scores
from . import streams as S
from .evidence import MIX, RULES
from .forecast import Apart

REFERENCES = ("reset", "pooled")                          # v5.32's arms
NAMING = (MIX, *RULES)                                    # arms that say which regime it is; the reference `mix` is v5.32's law `both`, with the tries of the others
ARMS = (*REFERENCES, *NAMING)
REPETITIONS = 2                                           # of the ordinary runs and of the large ones, which have the random numbers of the repetitions after them
MANY = ("reset", *RULES)                                  # arms with large runs
FORECASTS = 1                                             # ordinary repetitions of the three rules with a forecast, the first ones
KEPT = ("simulator", "own", "recall")


def of_run(r, arm: str, st) -> dict:
    i = st.info
    out = dict(theta=r.mean.tolist(), evidence=float(r.lz.sum()), recorded=int(r.changes), closures=[list(c) for c in r.closures], clouds=len(r.clouds), seconds=r.seconds,
               **scores.probabilities(r, r.mean, st.theta, i["segments"], i["masked"], i["versions"], BOX, arm in NAMING, RULES.get(arm, 0.0) > 0.0))
    if arm in RULES and r.pred:                           # mean square per batch against the noiseless responses
        out["response"] = {k: [None, *((r.pred[k] - i["clean"]) ** 2).mean(1)[1:].tolist()] for k in KEPT}
    return out


def one(st, arm: str, a: Settings, rep: int, forecast: bool = False):
    if arm in REFERENCES:
        return F2.run(filters.Fixed(st, a, rep), arm)
    if arm == MIX:
        return filters.run(st, 0.0, a, rep, broad=True)
    return filters.run(st, RULES[arm], a, rep, Apart() if forecast else None)


def several(st, unit, settings: Settings = Settings(), large: dict = LARGE, arms=ARMS, many=MANY) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and the audit of a stream."""
    i = st.info
    ordinary = {k: [of_run(one(st, k, settings, n, n < FORECASTS), k, st) for n in range(REPETITIONS)] for k in arms}
    more = {k: [of_run(one(st, k, settings._replace(**large), REPETITIONS + n), k, st) for n in range(REPETITIONS)] for k in many if k in arms}
    return dict(unit=list(unit), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in i["segments"]], masked=list(i["masked"]), versions=list(i["versions"]), runs=ordinary, large=more, audit=S.audit(st))
