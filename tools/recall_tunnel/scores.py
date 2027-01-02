"""Scores of v5.53 (docs/notes/v553_spec.md, Scores).  Errors are absolute errors of theta in units of r.  Places, counted from the TRUE changes as in v5.52:

    EARLY   the first two batches of a return, the main score's place      LATE   the other batches of a return      FIRST   the first two batches of a regime never seen, but for the stream's start      ALL   every batch
The unit of a comparison is the SEGMENT: the errors of a place are averaged over the batches of a segment and over the draws of rows, then R = sum over segments of one arm / sum of the other.  A segment without the place is without it for every arm and in every
cell of a scene; anything else is refused (`ratio`).  The interval resamples segments, so it does not shrink with the number of draws.  It is an interval over the segments of these recordings, of one device."""
from __future__ import annotations

from typing import Dict, Sequence

import numpy as np

from . import fail
from .model import BOX, RANGE, UNIT

PLACES, HEAD = ("EARLY", "LATE", "FIRST", "ALL"), 2
RESAMPLES, SEED, LEAST = 4000, 553, 4                     # LEAST: fewer segments give no interval
SCALE = (RANGE[1] - RANGE[0]) / BOX                       # r for a unit of theta


def by_segment(values, kinds: Sequence[str], segments: Sequence) -> Dict[str, np.ndarray]:
    """{place: [segments] the mean of values [batches], nan where the segment has no such batch}"""
    v, out = np.asarray(values, float), {p: np.full(len(segments), np.nan) for p in PLACES}
    for k, ((a, n, _), kind) in enumerate(zip(segments, kinds)):
        out["ALL"][k] = v[a:a + n].mean()
        if kind == "return":
            out["EARLY"][k] = v[a:a + HEAD].mean()
            out["LATE"][k] = v[a + HEAD:a + n].mean()
        elif k:
            out["FIRST"][k] = v[a:a + HEAD].mean()
    return out


def errors(theta, truth) -> np.ndarray:
    return np.abs(np.asarray(theta, float) - np.asarray(truth, float)) * SCALE


def forecast(runs: Sequence[tuple], head: bool) -> float:
    """RMSE in Pa of the method's own forecast of a batch, batches with equal weight; runs [(se [batches - 1], kinds, segments)]; head: the first two batches of returns alone."""
    v = [x for se, kinds, seg in runs for (a, n, _), kind in zip(seg, kinds) if kind == "return" or not head for x in se[max(a - 1, 0):a - 1 + (HEAD if head else n)]]
    return float(np.sqrt(np.mean(v))) * UNIT


def met(restarts: Sequence[int], segments: Sequence) -> tuple:
    """(true changes with a restart in the same batch or the next, true changes, restarts)"""
    at = [a for a, *_ in segments][1:]
    return sum(any(a <= r < a + HEAD for r in restarts) for a in at), len(at), len(restarts)


def mean(draws: Sequence[np.ndarray]) -> float:
    """One number of an arm at a place: over segments and draws."""
    v = np.mean(draws, 0)
    return float(np.nanmean(v)) if np.isfinite(v).any() else float("nan")


def ratio(pairs: Sequence[tuple], seed: int = SEED) -> dict:
    """pairs, one for each cell: (errors of an arm [segments], of the other one, the scene); the geometric mean of the cells' R.  Cells of one scene have the same segments and are resampled together."""
    use, which = [], {}
    for a, b, scene in pairs:
        ok = np.isfinite(a)
        if not np.array_equal(ok, np.isfinite(b)) or not np.array_equal(ok, which.setdefault(scene, ok)):
            fail(f"{scene}: two arms or two cells without the same segments")
        use.append((a[ok], b[ok], scene))
    sizes = {s: int(ok.sum()) for s, ok in which.items()}
    nan = dict(ratio=float("nan"), low=float("nan"), high=float("nan"), segments=sizes)
    if not use or min(sizes.values()) < 1:
        return nan
    value = float(np.exp(np.mean([np.log(a.sum() / b.sum()) for a, b, _ in use])))
    if min(sizes.values()) < LEAST:
        return dict(nan, ratio=value)
    g, logs = np.random.default_rng(seed), []
    for _ in range(RESAMPLES):
        i = {s: g.integers(n, size=n) for s, n in sizes.items()}
        logs.append(np.mean([np.log(a[i[s]].sum() / b[i[s]].sum()) for a, b, s in use]))
    low, high = np.exp(np.quantile(logs, (0.025, 0.975)))
    return dict(ratio=value, low=float(low), high=float(high), segments=sizes)


show = lambda g: "-" if not np.isfinite(g["ratio"]) else f"{g['ratio']:.2f}" + (f" [{g['low']:.2f}, {g['high']:.2f}]" if np.isfinite(g["high"]) else " [-]")
