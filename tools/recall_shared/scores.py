"""Scores of v5.27 (docs/notes/v527_spec.md, "Scoring").  Every number is a mean squared error PER STREAM, over the window's batches, the coordinates (theta) and the repetitions; RMSE = the
root of its mean over streams; ratios are paired by stream.  Resampling and ratios are tools/recall_multi/scores.py's.

    theta        posterior mean against the regime's projection
    generating   posterior mean against the theta that generated the data (all cells but D)
    response     the forecast made before the batch against the NOISELESS responses"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import numpy as np

from tools.recall_multi import scores as M
from tools.recall_multi import streams as S

MEASURES = ("theta", "generating", "response")
RESPONSE, LAST = "batches 2-10", "last five segments"
PRIOR_MEAN, FAMILY_MEAN, CLIPPED = M.PRIOR_MEAN, M.FAMILY_MEAN, " clipped"


class Cell(M.Cell):
    """streams[seed]: arms.stream_record;  rec[seed][arm]: arms.record / exact_records / paper_record.  An arm's name with " clipped" is its other reading."""

    def __init__(self, name: str, streams: Dict[int, dict], rec: Dict[int, Dict[str, dict]]):
        super().__init__(name, streams, rec)
        d = next(iter(self.target.values())).shape[1]
        self.constants = {PRIOR_MEAN: np.full(d, 1.5), **({FAMILY_MEAN: np.array(S.FAMILY_MEAN[d])} if name[0] == "D" else {})}
        self.generating = {s: np.asarray(v["generating"], float) for s, v in streams.items() if v.get("generating") is not None}
        self.info = streams
        for s, v in streams.items():
            n, T = int(v["length"]), len(self.target[s])
            t = np.arange(T)
            self.windows[s][RESPONSE] = (t >= n) & (t % n > 0)                     # the first batch of a segment is forecast from the regime before
            self.windows[s][LAST] = t >= T - 5 * n

    def error(self, arm: str, window: str, seeds: Optional[Sequence[int]] = None, measure: str = "theta") -> np.ndarray:
        """[streams]"""
        seeds, name, field = list(seeds or self.seeds), arm.removesuffix(CLIPPED), "clipped" if arm.endswith(CLIPPED) else "mean"
        if measure == "theta":
            out = self.mse(name, window, seeds, field)
        elif measure == "generating":
            out = np.array([((self.runs(name, s, field) - self.generating[s])[:, self.windows[s][window]] ** 2).mean() for s in seeds])
        elif measure == "response":
            out = np.array([np.asarray(self.rec[s][name]["response"], float)[:, self.windows[s][window]].mean() for s in seeds])
        else:
            raise ValueError(f"unknown measure {measure}")
        if not np.isfinite(out).all():
            raise ValueError(f"{self.name} {arm}, {window}, {measure}: not a number in every stream")
        return out


def window_of(measure: str) -> str:
    return RESPONSE if measure == "response" else "W5"


def compare(c: Cell, a: str, b: str, window: Optional[str] = None, seeds: Optional[Sequence[int]] = None, measure: str = "theta") -> dict:
    """RMSE(a) / RMSE(b)."""
    seeds, window = list(seeds or c.seeds), window or window_of(measure)
    return dict(cell=c.name, a=a, b=b, window=window, measure=measure, **M.ratio(c.error(a, window, seeds, measure), c.error(b, window, seeds, measure), seeds))


def logs(c: Cell, chain: Sequence[str], seeds: Sequence[int], measure: str) -> List[dict]:
    """ln RMSE(chain[0]) / RMSE(chain[-1]) step by step, each step with its share of the whole and the bootstrap interval of the share's numerator."""
    e = [c.error(a, window_of(measure), seeds, measure) for a in chain]
    i = M.resampled(len(seeds))
    step = lambda x, y: 0.5 * math.log(x.mean() / y.mean())
    whole, out = step(e[0], e[-1]), []
    for a, b, x, y in zip(chain, chain[1:], e, e[1:]):
        lo, hi = M.interval(0.5 * np.log(x[i].mean(1) / y[i].mean(1)))
        out.append(dict(a=a, b=b, log=step(x, y), lo=lo, hi=hi, share=step(x, y) / whole if whole else math.nan))
    return out
