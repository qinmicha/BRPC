"""The measure, the choice and the outer check of v5.19, stage 1 (specification docs/notes/v519_spec.md): functions of arrays, no files, no fits.

One SET = predictions of rows by fits that have not seen them, every row once.  At each theta level L = 1 .. 30, on the common response scale,

    d_L = argmin over t in [1, 30] of  sum over the rows i with theta_i = L of  w_i [y_i - f_-i(x_i, t)]^2,  minus L      (w = 4 in the box, else 1)

t runs over a grid of 1 / 50 min; the first of equal minima.  d is kept as a WHOLE NUMBER of grid steps, so sums of its squares are exact, ties are
ties, and a limit that is met exactly is met.  Response RMSE: every row counts once (the weights belong to d only), residual at the row's own theta.

Several sets (the repeats behind a choice, the seeds behind the outer check) are pooled: the sums of squares of d over sets and levels, and the
squared residuals over sets and rows, before the root is taken.  So d is the displacement of one fit, as the frozen emulator is one fit; averaging the
curves over the sets first would hide how much single fits scatter.  With one set the formulas are the specification's as they stand.

    upper  RMS of d over L = 15 .. 29        lower  RMS of d over L = 1 .. 14        response RMSE at theta 1-7, 8-14, 15-30 and in the physical box

SAFEGUARDS of f against the refitted network: lower and each of the four RMSE at most 1.05 times the network's.  CHOICE: of the candidates that keep
them all, the one with the smallest upper; ties by candidate order.  Candidate 1 is the network itself and always keeps them, so it is chosen when no
other does.  OUTER CHECK: what the choosing procedure predicts for rows it has never seen against the refitted network there: every safeguard, and
upper at most 0.8 times the network's.  If the procedure chose candidate 1 everywhere the two are the same numbers, and the check fails."""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np

from .data import LEVELS, in_box

STEPS = 50                                               # grid points per minute
UPPER, LOWER = (15, 29), (1, 14)                         # theta levels, both ends included
REGIONS = {"theta 1-7": (1, 7), "theta 8-14": (8, 14), "theta 15-30": (15, 30), "physical box": None}
SAFE, GAIN = (105, 100), (80, 100)                       # limits as fractions: at most 1.05 times, at most 0.8 times the network's


def minutes() -> np.ndarray:
    """The theta grid of the measure: 1, 1.02, .., 30."""
    return LEVELS[0] + np.arange((LEVELS[-1] - LEVELS[0]) * STEPS + 1) / STEPS


def displacement(sse) -> np.ndarray:
    """d in grid steps [.., 30] from the levels' weighted squared errors [.., 30, T]."""
    return np.argmin(sse, axis=-1) - (LEVELS - LEVELS[0]) * STEPS


def measures(X, theta, y, pred, sse) -> dict:
    """One set.  y [n] and pred [C, n] on the common scale, sse [C, 30, T]; C = whatever is compared.  Whole numbers and sums, ready to be pooled."""
    theta, e2, box = np.asarray(theta), (np.asarray(y) - np.asarray(pred)) ** 2, in_box(X)
    on = [box if v is None else (theta >= v[0]) & (theta <= v[1]) for v in REGIONS.values()]
    return dict(d=displacement(sse), rows=np.array([int(v.sum()) for v in on]), squares=np.array([[float(e[v].sum()) for v in on] for e in e2]))


def pool(sets: Sequence[dict]) -> dict:
    """The pooled measures: upper and lower as sums of squared grid steps [C] over so many levels, mse [C, regions]."""
    d = np.array([s["d"] for s in sets], dtype=np.int64)                                                    # [sets, C, 30]
    part = lambda ends: d[:, :, (LEVELS >= ends[0]) & (LEVELS <= ends[1])]
    square = lambda v: (v ** 2).sum((0, 2))
    return dict(upper=square(part(UPPER)), upper_levels=part(UPPER)[:, 0].size, lower=square(part(LOWER)), lower_levels=part(LOWER)[:, 0].size,
                mse=sum(s["squares"] for s in sets) / sum(s["rows"] for s in sets)[None])


def part(p: dict, which) -> dict:
    """The pooled measures of some of the compared numbers only."""
    which = list(which)
    return dict(p, upper=p["upper"][which], lower=p["lower"][which], mse=p["mse"][which])


def rms(squares: int, levels: int) -> float:
    """Minutes."""
    return math.sqrt(squares / levels) / STEPS


def within(new: int, old: int, limit: tuple) -> bool:
    """RMS new <= limit x RMS old for sums of squares of whole numbers over the same levels, exactly."""
    return bool(int(new) * limit[1] ** 2 <= int(old) * limit[0] ** 2)


def safeguards(p: dict, new: int, old: int) -> List[dict]:
    """One row per safeguard of the compared number `new` against `old` (positions in the pooled arrays): what, value, reference, limit, ok."""
    f, rows = SAFE[0] / SAFE[1], []
    for k, name in enumerate(REGIONS):
        a, b = (math.sqrt(p["mse"][c][k]) for c in (new, old))
        rows.append(dict(what=f"response RMSE, {name}", value=a, reference=b, limit=f, ok=a <= f * b))
    a, b = p["lower"][new], p["lower"][old]
    rows.append(dict(what=f"RMS of d over {LOWER[0]}-{LOWER[1]} min", value=rms(a, p["lower_levels"]), reference=rms(b, p["lower_levels"]), limit=f,
                     ok=within(a, b, SAFE)))
    return rows


def choose(p: dict) -> dict:
    """The choice from pooled measures of all candidates (position 0 = candidate 1): chosen, and per candidate upper and its safeguards."""
    rows = [dict(candidate=c + 1, upper=rms(p["upper"][c], p["upper_levels"]), safeguards=safeguards(p, c, 0)) for c in range(len(p["upper"]))]
    kept = [r["candidate"] for r in rows if all(s["ok"] for s in r["safeguards"])]
    return dict(chosen=min(kept, key=lambda c: (int(p["upper"][c - 1]), c)), kept=kept, candidates=rows)


def outer_check(p: dict) -> dict:
    """The outer check from pooled measures of (the procedure, the refitted network)."""
    a, b = p["upper"]
    rows = [dict(what=f"RMS of d over {UPPER[0]}-{UPPER[1]} min", value=rms(a, p["upper_levels"]), reference=rms(b, p["upper_levels"]),
                 limit=GAIN[0] / GAIN[1], ok=int(b) > 0 and within(a, b, GAIN)), *safeguards(p, 0, 1)]
    return dict(conditions=rows, passed=all(r["ok"] for r in rows))


def by_level(theta, r, d) -> List[Dict]:
    """Without a role: per theta level of one compared number the rows, the mean signed residual (r [sets, n]), the mean d in minutes ([sets, 30])."""
    theta = np.asarray(theta)
    return [dict(theta=int(v), rows=int((theta == v).sum()), residual=float(r[:, theta == v].mean()), d=float(d[:, k].mean()) / STEPS)
            for k, v in enumerate(LEVELS)]
