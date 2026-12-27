"""What v5.36 scores (docs/notes/v536_spec.md, Scores): functions of runs and of the truth.  They run after the filter; no filter imports this file.

    theta     recall_range.scores.errors: RMSE per stream on RET, LATE, FIRST and ALL
    variance  the filter's law of the residual variance against the true one, in the first two batches of regimes and later
    change    what the filter says at a true change and elsewhere"""
from __future__ import annotations

from typing import Dict

import numpy as np

from tools.recall_range.scores import THETA, errors          # noqa: F401
from tools.recall_prior.scores import EARLY


def starts(segments, batches: int) -> tuple:
    """(the batch's number in its regime from 0, is it the first batch of a regime after the opening one)"""
    n = np.concatenate([np.arange(k) for _, k, _ in segments])[:batches]
    return n, (n == 0) & (np.arange(batches) > 0)


def variance(runs: list, told, segments) -> Dict[str, list]:
    """{when: [geometric mean of median / truth, share of the batches in which the law's 5 % to 95 % has the truth]}, without the opening regime.  `Given` laws are points: their share means nothing."""
    q, v = np.array([r["noise"] for r in runs]), np.asarray(told, float)[None]
    n, _ = starts(segments, v.shape[1])
    later = np.arange(v.shape[1]) >= segments[0][1]
    hit, off = (q[:, :, 0] <= v) & (v <= q[:, :, 2]), np.log(q[:, :, 1] / v)
    return {k: [float(np.exp(off[:, w].mean())), float(hit[:, w].mean())] for k, w in dict(early=later & (n < EARLY), late=later & (n >= EARLY)).items() if w.any()}


def change(runs: list, segments) -> Dict[str, float]:
    """Mean probability of a birth in the batch: at a true change, one batch after it, elsewhere; and the recorded changes a run."""
    p = np.array([r["change"] for r in runs])
    _, at = starts(segments, p.shape[1])
    after = np.r_[False, at[:-1]]
    rest = ~at & ~after & (np.arange(len(at)) > 0)
    return dict(true=float(p[:, at].mean()) if at.any() else float("nan"), after=float(p[:, after].mean()) if after.any() else float("nan"), elsewhere=float(p[:, rest].mean()), recorded=float(np.mean([r["recorded"] for r in runs])))


def bins(runs: list) -> np.ndarray:
    """[[how many, sum of the forecasts, how many came true] of every tenth] of P(a birth in the batch), added over the runs."""
    return np.sum([r["change_bins"] for r in runs], 0)
