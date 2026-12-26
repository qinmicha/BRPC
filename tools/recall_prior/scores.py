"""What v5.32 scores (docs/notes/v532_spec.md, Scores): functions of a run, the true theta and the true segments.  They run after the filter; no filter imports this file.

    visits      every segment [first batch, batches, level] with its kind: OPENING, FIRST visit or RETURN, and the levels that came earlier
    which       the filter's probabilities after a batch over fixed categories: same regime | new | return to level l, for every true level l that has been there.  States of the same level are added
                up, a level without a state has 0.  The categories do not depend on what came true, so the quadratic score is proper"""
from __future__ import annotations

from typing import Dict, List, NamedTuple

import numpy as np

from .laws import NAMING, levels_of

OPENING, FIRST, RETURN = "opening", "first", "return"
EARLY, NEAR, BINS = 2, 0.05, 10                           # batches of RET and FIRST; share of the range; bins of a forecast


class Visit(NamedTuple):
    first: int
    batches: int
    level: int
    kind: str
    earlier: tuple                                        # the other levels that came before


def visits(segments) -> List[Visit]:
    out, seen = [], []
    for a, n, level in segments:
        out.append(Visit(a, n, level, OPENING if not seen else RETURN if level in seen else FIRST, tuple(dict.fromkeys(o for o in seen if o != level))))
        seen.append(level)
    return out


def batches(segments, kind: str) -> List[int]:
    """The first EARLY batches of every visit of this kind."""
    return [t for v in visits(segments) if v.kind == kind for t in range(v.first, v.first + min(EARLY, v.batches))]


def rmse(thetas, truth, only=None) -> float:
    """Of one stream; the squared errors of several repetitions are averaged.  nan without such a batch."""
    e = np.mean([((np.asarray(v, float) - np.asarray(truth, float)) ** 2).mean(1) for v in thetas], 0)
    e = e if only is None else e[only]
    return float(np.sqrt(e.mean())) if len(e) else float("nan")


def errors(thetas, truth, segments) -> Dict[str, float]:
    return dict(RET=rmse(thetas, truth, batches(segments, RETURN)), FIRST=rmse(thetas, truth, batches(segments, FIRST)), ALL=rmse(thetas, truth))


# ------------------------------------------------------------------------------------------------------------ probabilities
def binned(p, hit) -> list:
    """[[how many, sum of the forecasts, how many came true] of every bin]"""
    p, hit = np.asarray(p, float), np.asarray(hit, float)
    i = np.minimum((p * BINS).astype(int), BINS - 1)
    return np.stack([np.bincount(i, v, BINS) for v in (np.ones(len(p)), p, hit)], 1).tolist()


def false_estimates(theta, truth, segments, width: float, kind: str) -> list:
    """For every visit of this kind with an earlier other level: after its second batch, is the estimate within NEAR of the range of such a level, in every coordinate?"""
    theta, truth, start = np.asarray(theta, float), np.asarray(truth, float), {v.level: v.first for v in visits(segments)}
    return [any(np.abs(theta[v.first + EARLY - 1] - truth[start[o]]).max() <= NEAR * width for o in v.earlier) for v in visits(segments) if v.kind == kind and v.earlier and v.batches >= EARLY]


def probabilities(run, arm: str, theta, truth, segments, width: float) -> dict:
    """The scores of one run.  theta, truth [batches, d] in the same unit, width: the range of theta in it.  An arm that names no regime gets None where one is asked for."""
    T, V = len(run.now), visits(segments)
    level = np.concatenate([np.full(v.batches, v.level) for v in V])
    start = {v.first: v for v in V if v.kind != OPENING}
    change, two, which, back = run.now.sum(1), [], [], ([], [])
    for t in range(1, T):
        v, of, earlier = start.get(t), levels_of(run.closures, level, t), sorted({*level[:t].tolist()})
        after = np.array([1.0 - change[t], run.now[t, 0], *(sum(run.now[t, 1 + k] for k, o in of.items() if o == l) for l in earlier)])
        came = np.array([v is None, v is not None and v.kind == FIRST, *(v is not None and v.kind == RETURN and l == v.level for l in earlier)], float)
        two.append((change[t] - (v is not None)) ** 2)
        which.append(float(((after - came) ** 2).sum()))
        for k in run.stored[t]:                          # every state in the archive, those with probability 0 too
            back[0].append(min(float(run.now[t, 1 + k]), 1.0)), back[1].append(v is not None and of[k] == v.level)
    n, truly, names = max(len(start), 1), [t in start for t in range(1, T)], arm in NAMING
    stored = [bool(run.now[t, 1:].sum() + run.before[t, 1:].sum() > 0.5) for v in V if v.kind == FIRST and v.batches >= EARLY for t in [v.first + EARLY - 1]]
    return dict(brier=float(sum(two)) / n, which=float(sum(which)) / n if names else None, hazard_bins=binned(run.hazard[1:], truly), change_bins=binned(np.minimum(change[1:], 1.0), truly),
                return_bins=binned(*back) if names else None, label=stored if names else None,
                estimate={k: false_estimates(theta, truth, segments, width, k) for k in (FIRST, RETURN)})
