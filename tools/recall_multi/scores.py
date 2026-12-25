"""Scores of v5.24 (docs/notes/v524_spec.md, "Scoring").  Every number is a mean squared error PER STREAM (over the window's batches, the coordinates and the
repetitions); RMSE = the root of its mean over streams, ratios are paired by stream."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import streams as S

RESAMPLES, SEED = 2000, (524, 2000)
WINDOWS = ("W0", "W1", "W2", "W3", "W4", "W5")
EARLY = "W1+W2"
PRIOR_MEAN, FAMILY_MEAN = "prior mean", "family mean"     # the constant guesses of family D


class Cell:
    """The records of one cell: streams[seed] (order, length, target) and rec[seed][arm] (arms.record and its relatives, arrays as they come from the file)."""

    def __init__(self, name: str, streams: Dict[int, dict], rec: Dict[int, Dict[str, dict]]):
        self.name, self.rec, self.seeds = name, rec, sorted(streams)
        self.target = {s: np.asarray(v["theta"], float) for s, v in streams.items()}
        d = next(iter(self.target.values())).shape[1]
        self.constants = {PRIOR_MEAN: np.full(d, 1.5), FAMILY_MEAN: np.array(S.FAMILY_MEAN[d])} if name[0] == "D" else {}        # guesses that no batch changes, as arms
        self.windows = {}
        for s, v in streams.items():
            w = S.windows(np.asarray(v["order"], int), int(v["length"]))
            self.windows[s] = {**w, EARLY: w["W1"] | w["W2"]}

    def has(self, arm: str, seeds: Optional[Sequence[int]] = None) -> bool:
        return arm in self.constants or all(arm in self.rec[s] for s in seeds or self.seeds)

    def seeds_of(self, arm: str) -> List[int]:
        return [s for s in self.seeds if arm in self.rec[s]]

    def runs(self, arm: str, s: int, what: str = "mean") -> np.ndarray:
        """[runs, batches, d]"""
        if arm in self.constants:
            return np.broadcast_to(self.constants[arm], (1, *self.target[s].shape))
        a = np.asarray(self.rec[s][arm][what], float)
        if a.ndim != 3 or a.shape[1:] != self.target[s].shape or not np.isfinite(a).all():
            raise ValueError(f"{self.name}_{s} {arm}: {what} is not [runs, batches, d] with a number everywhere")
        return a

    def mse(self, arm: str, window: str, seeds: Sequence[int], what: str = "mean", ref: Optional[tuple] = None) -> np.ndarray:
        """[streams]: against the target, or against the single run ref = (arm, field) of a reference."""
        out = []
        for s in seeds:
            k = self.windows[s][window]
            to = self.target[s] if ref is None else self.runs(ref[0], s, ref[1])[0]
            out.append(((self.runs(arm, s, what) - to)[:, k] ** 2).mean() if k.any() else math.nan)
        return np.array(out)

    def noise(self, arm: str, window: str, seeds: Optional[Sequence[int]] = None) -> float:
        """The Monte Carlo share r of the RMSE: RMS difference of two repetitions / sqrt 2 / RMSE."""
        seeds, v = seeds or self.seeds, []
        for s in seeds:
            x = self.runs(arm, s)[:, self.windows[s][window]]
            v.append(x.var(0, ddof=1).mean())
        return math.sqrt(float(np.mean(v)) / float(np.mean(self.mse(arm, window, seeds))))


def rmse(m: np.ndarray) -> float:
    return math.sqrt(float(np.mean(m)))


def resampled(n: int) -> np.ndarray:
    """[RESAMPLES, n]: the same resamples of the streams for every ratio of n streams."""
    return np.random.default_rng([*SEED, n]).integers(n, size=(RESAMPLES, n))


def interval(values: np.ndarray) -> tuple:
    return tuple(float(v) for v in np.percentile(values, [2.5, 97.5]))


def ratio(a: np.ndarray, b: np.ndarray, seeds: Sequence[int]) -> dict:
    """RMSE(a) / RMSE(b), a and b mean squared errors per stream: the paired 95 % bootstrap interval over streams, the median of the per-stream ratios, in how many
    streams a is better and worse, the worst stream."""
    if not len(a) == len(b) == len(seeds):
        raise ValueError("one number per stream on both sides")
    i, each = resampled(len(a)), np.sqrt(a / b)
    lo, hi = interval(np.sqrt(a[i].mean(1) / b[i].mean(1)))
    w = int(np.argmax(each))
    return dict(ratio=rmse(a) / rmse(b), lo=lo, hi=hi, median=float(np.median(each)), better=int((a < b).sum()), worse=int((a > b).sum()), n=len(a),
                worst=float(each[w]), worst_stream=int(seeds[w]))


def difference(a: np.ndarray, b: np.ndarray) -> dict:
    """RMS(a) - RMS(b) with the paired bootstrap interval."""
    i = resampled(len(a))
    lo, hi = interval(np.sqrt(a[i].mean(1)) - np.sqrt(b[i].mean(1)))
    return dict(difference=rmse(a) - rmse(b), lo=lo, hi=hi, n=len(a))


def without_noise(r: float, share_a: float, share_b: float) -> float:
    """The ratio of the two RMSEs with the repetitions' share of the squared error taken out of both (the shares differ, or it is the ratio itself)."""
    return r * math.sqrt((1.0 - share_a ** 2) / (1.0 - share_b ** 2))


def change(new: tuple, old: tuple) -> dict:
    """RMSE(a) / RMSE(b) of new = (a, b) minus that of old, mean squared errors per stream: the paired bootstrap interval over streams."""
    i = resampled(len(new[0]))
    f = lambda a, b, k=None: np.sqrt(a.mean() / b.mean()) if k is None else np.sqrt(a[k].mean(1) / b[k].mean(1))
    lo, hi = interval(f(*new, i) - f(*old, i))
    return dict(change=float(f(*new) - f(*old)), lo=lo, hi=hi, n=len(new[0]))


def compare(cell: Cell, a: str, b: str, window: str, seeds: Optional[Sequence[int]] = None, fields: tuple = ("mean", "mean")) -> dict:
    seeds = list(seeds or cell.seeds)
    return dict(cell=cell.name, a=a, b=b, window=window, **ratio(cell.mse(a, window, seeds, fields[0]), cell.mse(b, window, seeds, fields[1]), seeds))
