"""Forecasts as mixtures of normal laws, and their scores, for every row of a batch by itself (docs/notes/v547_spec.md, Scores).

    mixture   components with a mean for every row, an sd and a weight, in two sets that were drawn independently of each other, or that are both the whole mixture.  The log score and the mean are the two sets' together.
              CRPS comes from one draw of every component: E|X - y| from both sets, E|X - X'| with X from one and X' from the other, so it has no bias however the components were drawn; the 90 % interval from all
    normal    one normal law a row, in closed form
A batch's scores are means over its rows."""
from __future__ import annotations

import math

import numpy as np
from scipy.special import logsumexp, ndtr

KEYS = ("crps", "log", "se", "hit", "width")             # log: minus the log density; se: squared error of the mean; hit, width: of the central 90 % interval, closed
TAIL, Z = 0.05, 1.6448536269514722
ROOT = math.sqrt(2.0 * math.pi)


def between(a: np.ndarray, u: np.ndarray, b: np.ndarray, v: np.ndarray) -> float:
    """The mean of |A - B|, A one of a with weights u, B one of b with weights v; b sorted; u and v sum to 1."""
    k = np.searchsorted(b, a)
    c, m = np.append(0.0, np.cumsum(v)), np.append(0.0, np.cumsum(v * b))
    return float(u @ (a * (2.0 * c[k] - c[-1]) + m[-1] - 2.0 * m[k]))


def logs(mean: np.ndarray, sd: np.ndarray, w: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Log density of every row under a mixture; w sums to 1."""
    return logsumexp(-0.5 * ((y - mean) / sd) ** 2 - np.log(sd), b=w[:, None], axis=0) - math.log(ROOT)


def mixture(sets, y: np.ndarray, g, log: np.ndarray = None) -> dict:
    """sets: two of (mean [components, rows], sd [components, rows] or [components, 1], w [components]).  log [rows]: the log density if it is known from more components than these."""
    sets = [(m, np.broadcast_to(s, m.shape), w / w.sum()) for m, s, w in sets]
    if log is None:
        log = logs(*(np.concatenate([v[k] for v in sets]) for k in (0, 1)), np.concatenate([v[2] for v in sets]) / 2.0, y)
    out = dict(crps=[], hit=[], width=[])
    drawn = [m + s * g.standard_normal(m.shape) for m, s, _ in sets]
    for i in range(len(y)):
        (a, u), (b, v) = ((x[at, i], q[2][at]) for x, q in zip(drawn, sets) for at in [np.argsort(x[:, i])])
        x, w = np.concatenate([a, b]), np.concatenate([u, v]) / 2.0
        at = np.argsort(x, kind="stable")
        lo, hi = x[at[np.minimum(np.searchsorted(np.cumsum(w[at]), (TAIL, 1.0 - TAIL)), len(x) - 1)]]
        for k, q in zip(out, (float(w @ np.abs(x - y[i])) - 0.5 * between(a, u, b, v), float(lo <= y[i] <= hi), hi - lo)):
            out[k].append(q)
    return dict({k: float(np.mean(q)) for k, q in out.items()}, log=float(-np.mean(log)), se=float((((sets[0][2] @ sets[0][0] + sets[1][2] @ sets[1][0]) / 2.0 - y) ** 2).mean()))


def normal(mean: np.ndarray, sd: np.ndarray, y: np.ndarray) -> dict:
    """mean, sd [rows]"""
    z = (y - mean) / sd
    phi = np.exp(-0.5 * z * z) / ROOT
    return dict(crps=float((sd * (z * (2.0 * ndtr(z) - 1.0) + 2.0 * phi - 1.0 / math.sqrt(math.pi))).mean()), log=float((0.5 * z * z + np.log(sd * ROOT)).mean()), se=float(((y - mean) ** 2).mean()),
                hit=float((np.abs(z) <= Z).mean()), width=float((2.0 * Z * sd).mean()))


def columns(rows: list) -> dict:
    """{score: [batches]}"""
    return {k: [r[k] for r in rows] for k in KEYS}


# ------------------------------------------------------------------------------------------------------------ which batches
PLACES = ("ALL", "FIRST", "NEXT", "LATE")


def places(segments) -> dict:
    """{place: [batches with a forecast] bool}.  The opening batch has no forecast: entry 0 is batch 1.  FIRST: the first batch of a regime, before which nothing has told of the change; NEXT: its second and third; LATE: the
    rest; ALL."""
    k = np.concatenate([np.arange(n) for _, n, _ in segments])[1:]
    return dict(ALL=np.ones(len(k), bool), FIRST=k == 0, NEXT=(k == 1) | (k == 2), LATE=k > 2)


def means(runs: list, segments) -> dict:
    """{score: {place: mean over batches and runs}}; runs: dicts of columns()."""
    at = places(segments)
    return {s: {p: float(np.mean([np.asarray(r[s], float)[q] for r in runs])) if q.any() else math.nan for p, q in at.items()} for s in KEYS}
