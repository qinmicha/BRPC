"""The readings of v5.31 (docs/notes/v531_spec.md, binding): functions of numbers, no files.  In the key of the runs: the choice of the rivals is made here.

A score is an RMSE of one stream; two are compared by the ratio, paired by stream: geometric mean with a 95 % interval of Student's t on the logarithms.  Below 1 favours `learn`, or borrowing.
    P   theta, learn / rival T, held-out streams          H   theta, learn / learn m=0, all streams
    Y   response PRED, recall / rival Y, held-out         B   response REV, recall / own, all streams
R: a contrast has a word only if the filter agrees with the grid at d = 2, if the mean RMSE of the large runs is within MANY of that of the ordinary ones,
for theta and for the contrast's own scores on its own streams, and if the contrast made with the large
runs in place of the ordinary ones says the same: BETTER, UNDECIDED or WORSE.  "By at least" needs both to say it.
Two answers, RETURNING and DRIFT, each a conjunction of contrasts; Holm between the two, a contrast's p being the larger of the two budgets'.  A NO rests on contrasts that nothing adjusts."""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np
from scipy.stats import t as student

LEVEL = 0.05
MARGIN = dict(P=0.85, Y=0.90)                             # "by at least 15 %, 10 %": the interval's upper end
MANY = (0.93, 1.07)                                       # mean RMSE, large runs / ordinary ones
GRID = (0.95, 1.05)                                       # mean RMSE, particles / grid, d = 2
SAME = 0.15                                               # two posterior means farther apart than this in a coordinate: another basin
BETTER, WORSE, UNDECIDED, NOTHING = "BETTER", "WORSE", "UNDECIDED", "no reading"
WITHHELD = "WITHHELD"
RETURNING = (("P", "C5"), ("P", "M5"), ("Y", "C5"), ("Y", "M5"), ("Y", "I5"), ("H", "C5"), ("B", "C5"), ("B", "M5"), ("B", "I5"))
DRIFT = (("P", "D5"), ("Y", "D5"))
ANSWERS = dict(RETURNING=RETURNING, DRIFT=DRIFT)


# ------------------------------------------------------------------------------------------------------------ scores
def theta_rmse(theta, truth, only=None) -> float:
    e = ((np.asarray(theta, float) - np.asarray(truth, float)) ** 2).mean(1)
    return math.sqrt(float((e if only is None else e[only]).mean()))


def response_rmse(errors: Sequence, only: np.ndarray) -> float:
    """nan where the stream has no such batch."""
    return math.sqrt(float(np.array(errors, float)[only].mean())) if only.any() else math.nan


def pooled(values: Sequence[float]) -> float:
    """One score of several repetitions: the root of the mean square."""
    return math.sqrt(float(np.mean(np.square(values))))


# ------------------------------------------------------------------------------------------------------------ ratios
def ratio(ours: Sequence[float], theirs: Sequence[float]) -> dict:
    v = np.log(np.asarray(ours, float) / np.asarray(theirs, float))
    v = v[~np.isnan(v)]
    n = len(v)
    if n < 2:
        return dict(n=n, ratio=float(np.exp(v[0])) if n else math.nan, low=math.nan, high=math.nan, median=math.nan, below=int((v < 0).sum()), sd=math.nan, p=1.0)
    m, sd = float(v.mean()), float(v.std(ddof=1))
    half = float(student.ppf(1.0 - LEVEL / 2.0, n - 1)) * sd / math.sqrt(n)
    p = 2.0 * float(student.sf(abs(m) / (sd / math.sqrt(n)), n - 1)) if sd > 0 else float(m == 0)
    return dict(n=n, ratio=math.exp(m), low=math.exp(m - half), high=math.exp(m + half), median=float(np.exp(np.median(v))), below=int((v < 0).sum()), sd=sd, p=p)


def direction(g: dict) -> str:
    if not math.isfinite(g["high"]):
        return NOTHING
    return BETTER if g["high"] < 1.0 else WORSE if g["low"] > 1.0 else UNDECIDED


def word(kind: str, g: dict, large: dict = None) -> str:
    """The direction, and for P and Y whether the interval lies below the margin; with the large runs, only if they do too."""
    said, limit = direction(g), MARGIN.get(kind)
    if said == BETTER and limit and all(v["high"] < limit for v in (g, large or g)):
        return f"{BETTER} BY AT LEAST {round(100 * (1 - limit))} %"
    return said


# ------------------------------------------------------------------------------------------------------------ R
def within(value: float, limits: tuple) -> bool:
    return math.isfinite(value) and limits[0] <= value <= limits[1]


def stable(base: dict, large: dict, means: Dict[str, float], grid: float) -> list:
    """Why a contrast has no word; empty: it has one.  means {score: its mean over the contrast's streams, large runs / ordinary ones} of the scores it rests on; grid: particles / grid at d = 2."""
    why = [] if within(grid, GRID) else ["particles and grid differ at d = 2"]
    why += [f"{a}: the mean RMSE moves with the number of particles" for a, v in means.items() if not within(v, MANY)]
    if direction(base) != direction(large):
        why.append(f"with more particles the word is {direction(large)}")
    return why


def switches(a, b) -> dict:
    """Two runs on one stream: RMS distance of the posterior means, and the share of batches in which they lie in different basins."""
    d = np.asarray(a, float) - np.asarray(b, float)
    return dict(distance=math.sqrt(float((d ** 2).mean())), basins=float((np.abs(d).max(1) > SAME).mean()))


# ------------------------------------------------------------------------------------------------------------ the choice of the rival and the answers
def choose(table: Dict[str, Dict[str, float]]) -> dict:
    """table {candidate: {stream: RMSE}}; the lowest geometric mean, the first of equals.  A candidate that broke down on a stream (nan) is out;
    gone: the streams on which it broke down, its geometric mean on the rest, and the winner's on the same streams."""
    means = {k: float(np.exp(np.mean(np.log(list(v.values()))))) for k, v in table.items()}
    can = {k: m for k, m in means.items() if math.isfinite(m)}
    if not can:
        raise ValueError("no candidate has a run on every stream")
    winner, gone = min(can, key=can.get), {}
    for k in (k for k in means if k not in can):
        rest = [s for s, v in table[k].items() if math.isfinite(v)]
        geo = lambda c: float(np.exp(np.mean(np.log([table[c][s] for s in rest])))) if rest else None
        gone[k] = dict(broke=[s for s in table[k] if s not in rest], rest=geo(k), winner=geo(winner))
    return dict(winner=winner, means={k: can.get(k) for k in means}, gone=gone)


def answers(contrasts: dict) -> dict:
    """contrasts {(kind, cell): {"word", "gain", "large"}}.  An answer is YES when all its contrasts are BETTER and Holm's step for its largest p passes: LEVEL / 2 for the smaller of the two answers, LEVEL
    for the other, only after the first.  NO when one of them is WORSE; NO ANSWER when one has no word; else NOT SHOWN."""
    out = {}
    for name, parts in ANSWERS.items():
        of = {q: contrasts.get(q, dict(word=NOTHING, gain=dict(p=1.0), large=dict(p=1.0))) for q in parts}
        said = {f"{k} {c}": v["word"] for (k, c), v in of.items()}
        good = all(w.startswith(BETTER) for w in said.values())
        out[name] = dict(words=said, p=max(v[size]["p"] for v in of.values() for size in ("gain", "large")) if good else 1.0)
    first, second = sorted(out, key=lambda k: out[k]["p"])
    passed = {first: out[first]["p"] <= LEVEL / 2.0}
    passed[second] = passed[first] and out[second]["p"] <= LEVEL
    for name, v in out.items():
        w = v["words"]
        v["bad"] = [k for k, s in w.items() if s == WORSE]
        v["silent"] = [k for k, s in w.items() if s.startswith((WITHHELD, NOTHING))]
        v["open"] = [k for k, s in w.items() if s == UNDECIDED]
        v["answer"] = "YES" if passed[name] else "NO" if v["bad"] else "NO ANSWER" if v["silent"] else "NOT SHOWN"
    return out
