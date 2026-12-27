"""What v5.35 scores (docs/notes/v535_spec.md, Scores): functions of runs and of the truth.  They run after the filter; no filter imports this file.

    RET   the first two batches of returns        LATE   the other batches of returns        FIRST   the first two of first visits, without the opening one        ALL   all batches
    curve mean square error of theta in batch 1, 2 .. of a return"""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from tools.recall_prior.scores import EARLY, FIRST, RETURN, batches, rmse, visits

THETA = ("RET", "LATE", "FIRST", "ALL")


def errors(thetas, truth, segments) -> Dict[str, float]:
    """RMSE of theta of one stream; the squared errors of the repetitions are averaged."""
    late = [t for v in visits(segments) if v.kind == RETURN for t in range(v.first + EARLY, v.first + v.batches)]
    return dict(RET=rmse(thetas, truth, batches(segments, RETURN)), LATE=rmse(thetas, truth, late), FIRST=rmse(thetas, truth, batches(segments, FIRST)), ALL=rmse(thetas, truth))


def curve(thetas, truth, segments) -> List[float]:
    """RMSE of one stream in batch 1, 2 .. of its returns."""
    V = [v for v in visits(segments) if v.kind == RETURN]
    return [rmse(thetas, truth, [v.first + i for v in V if i < v.batches]) for i in range(max((v.batches for v in V), default=0))]
