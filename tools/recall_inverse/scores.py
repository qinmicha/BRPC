"""From the estimates of v5.26 to its numbers (docs/notes/v526_spec.md, its amendment wins): functions of numbers, no files.  Descriptive, nothing passes or fails.

A RUN is one arm on PAPER with one particle seed, or on one R4 stream.  Its scores: the RMSE over all batches (the paper's measure), at each level, over 10-25 min, and by batch since the change
(1, 2, 3, 4 and later; the stream's first segment is not after a change).  An arm without random numbers (alone, NAIVE, the grid) has the single run ONE on PAPER, which stands beside every particle seed.
A law on the grid besides: the central 90 % interval and the log score, log of 0.99 x its density per minute at the truth + 0.01 / 29.  SUBSETS: coverage is judged at 5-25 min without the first
batch after a change; at 30 min, the edge of the box, a central interval never holds the truth, so that level stands apart.

BOOK of a stream type: {(model, how): {draw: {run: scores}}}, how "alone", "free", "free grid"; the draw of A is 0.

A READING compares two arms: D = RMSE of the second - RMSE of the first, paired by training draw and run, averaged over the runs of a draw: D_1 .. D_5.  THE LIMITS (judge):
    clear     |mean D| >= 0.05 min and at least four of the five D_j have its sign
    level     |mean D| <= 0.02 min
    unclear   anything else
Beside it the SD over the draws (of the D_j) and the SD over the runs (of the means over the draws), apart, both with n - 1: no standard error is made of the two.
MISSED (second amendment): where the RMSE of an arm's particle filter over all batches, mean over the runs, is more than 0.02 min from that of its grid filter in a draw (v5.22's limit), the comparisons of that
arm in that draw are read on the grid filter for BOTH arms, with the words "grid, not read with particles"; all else is read on the particles.  On PAPER such a draw has one D for all particle seeds."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import numpy as np

from tools.recall_grid import exact as E

from .laws import ENDS, FWD10
from .networks import FWD, HIGH, INV0, INV10, INVERSE, LOW, NAIVE, fail

LEVELS = (5, 10, 15, 20, 25, 30)
MIDDLE, JUDGED, EDGE = (10, 25), (5, 25), 30             # minutes
SINCE = ("1", "2", "3", "4+")
UNIFORM = 0.01                                           # share of the uniform law in the log score
RULE = dict(clear=0.05, draws=4, of=5, level=0.02)
LIMIT = 0.02                                             # particles against the grid, minutes
HONEST = (0.85, 0.95)
ONE = "one"
CLEAR, LEVEL, UNCLEAR = "clear", "level", "unclear"
TINY = 1e-12                                             # a value at a limit is on its side, whatever its last bit
RMSE = ("rmse", "rmse 10-25", *(f"rmse {v}" for v in LEVELS), *(f"rmse n {v}" for v in SINCE))
SUBSETS = ("judged", "all", "after first", "5", "10-25", "30")


# ------------------------------------------------------------------------------------------------------------ one law, one run
def log_score(g, a, x: float, unit: float) -> float:
    """Module text.  a: log masses at the points of g; x: the truth in g's unit, of `unit` minutes.  The density is linear between the points, as in exact.ends."""
    f = np.exp(a - a.max()) / g.w
    total = (g.x[1] - g.x[0]) * float(f.sum() - 0.5 * (f[0] + f[-1]))
    return math.log((1.0 - UNIFORM) * float(np.interp(x, g.x, f)) / total / unit + UNIFORM / (HIGH - LOW))


def describe(g, laws, truth, zero: float, unit: float) -> Dict[str, list]:
    """mean, low, high in minutes and log score of every batch's law; truth in minutes = zero + unit x g's unit."""
    out = dict(mean=[], low=[], high=[], log=[])
    for a, th in zip(laws, truth):
        lo, hi = E.ends(g, a, ENDS)
        for k, v in zip(out, (zero + unit * E.stats(g, a)[0], zero + unit * lo, zero + unit * hi, log_score(g, a, (th - zero) / unit, unit))):
            out[k].append(float(v))
    return out


def since(segments) -> np.ndarray:
    """The number of every batch since the last change, 0 in the stream's first segment."""
    return np.concatenate([np.zeros(n, int) if i == 0 else np.arange(1, n + 1) for i, (_, n) in enumerate(segments)])


def score(theta, truth) -> Dict[str, float]:
    """The RMSE of a run (module text).  truth: streams.make's."""
    e, n, lv = np.asarray(theta, float) - truth.theta, since(truth.segments), np.asarray(truth.level)
    of = lambda on: float(np.sqrt((e[on] ** 2).mean())) if on.any() else math.nan
    on = [np.ones(len(e), bool), (lv >= MIDDLE[0]) & (lv <= MIDDLE[1]), *(lv == v for v in LEVELS), *(n == i for i in (1, 2, 3)), n >= 4]
    return dict(zip(RMSE, map(of, on)))


def subsets(truth) -> Dict[str, np.ndarray]:
    """The batches of SUBSETS."""
    n, lv = since(truth.segments), np.asarray(truth.level)
    later = n != 1
    return dict(zip(SUBSETS, (later & (lv >= JUDGED[0]) & (lv <= JUDGED[1]), np.ones(len(lv), bool), later, lv == 5, (lv >= MIDDLE[0]) & (lv <= MIDDLE[1]), lv == EDGE)))


def uncertainty(d: dict, truth) -> Dict[str, Dict[str, float]]:
    """{subset: coverage, width, mean and median log score} of one run's intervals and, where there are any, log scores."""
    lo, hi, th = np.asarray(d["low"], float), np.asarray(d["high"], float), truth.theta
    inside, out = (lo <= th) & (th <= hi), {}
    for k, on in subsets(truth).items():
        some = on.any()
        out[k] = dict(cover=float(inside[on].mean()) if some else math.nan, width=float((hi - lo)[on].mean()) if some else math.nan)
        if "log" in d:
            v = np.asarray(d["log"], float)[on]
            out[k].update(log=float(v.mean()) if some else math.nan, median=float(np.median(v)) if some else math.nan)
    return out


def honest(cover: float) -> bool:
    return HONEST[0] - TINY <= cover <= HONEST[1] + TINY


# ------------------------------------------------------------------------------------------------------------ over the runs
def at(runs: Dict[str, float], names: Sequence[str]) -> np.ndarray:
    """The values of an arm on these runs; ONE stands beside every run."""
    if set(runs) != {ONE} and set(runs) != set(names):
        fail("two arms are not on the same runs")
    return np.array([runs[ONE] if set(runs) == {ONE} else runs[n] for n in names], float)


def average(book: dict, arm: tuple, key: str = "rmse") -> float:
    """The mean over the runs, then over the draws."""
    return float(np.mean([np.mean([v[key] for v in runs.values()]) for runs in book[arm].values()]))


def own(runs_of: dict, d: int) -> int:
    """The arm's own number of draw d: an arm with the draw 0 alone (A) stands beside every draw."""
    return 0 if set(runs_of) == {0} else d


def gridded(book: dict, first: tuple, second: tuple, miss: Sequence[tuple]) -> List[int]:
    """The draws in which this comparison is read on the grid: the particle filter of one of the two arms missed it there.  miss: missed's list."""
    bad = {(m, d) for m, d, _ in miss}
    draws = sorted({*book[first], *book[second]} - {0} or {0})
    return [d for d in draws if any(how == "free" and (m, own(book[m, how], d)) in bad for m, how in (first, second))]


def differences(book: dict, first: tuple, second: tuple, key: str = "rmse", grid: Sequence[int] = ()) -> np.ndarray:
    """[draws, runs]: RMSE of the second arm - RMSE of the first: above 0 the first has the smaller error.  In the draws `grid` a filter arm is read on its grid, both arms alike."""
    a, b = book[first], book[second]
    draws = sorted(a if set(b) == {0} else b)
    if any(set(v) not in ({0}, set(draws)) for v in (a, b)):
        fail("two arms do not have the same training draws")
    names = sorted({n for v in (a, b) for runs in v.values() for n in runs if n != ONE}) or [ONE]

    def of(arm: tuple, d: int) -> np.ndarray:
        runs_of = book[(arm[0], "free grid") if d in grid and arm[1] == "free" else arm]
        return at({n: v[key] for n, v in runs_of[own(runs_of, d)].items()}, names)
    return np.array([of(second, d) - of(first, d) for d in draws])


def judge(D: np.ndarray, first: str, second: str) -> dict:
    """The limits on D [draws, runs] (module text): the word, whose it is, the D_j and the two SDs."""
    D = np.asarray(D, float)
    if not np.isfinite(D).all():
        fail(f"{first} against {second}: a number is not finite: a defect, not a result")
    each, runs = D.mean(1), D.mean(0)
    m = float(each.mean())
    same, word = int((np.sign(each) == np.sign(m)).sum()) if m else 0, UNCLEAR
    if abs(m) >= RULE["clear"] - TINY and same >= RULE["draws"]:
        word = CLEAR
    elif abs(m) <= RULE["level"] + TINY:
        word = LEVEL
    sd = lambda v: float(v.std(ddof=1)) if len(v) > 1 else math.nan
    return dict(word=word, who=(first if m > 0 else second) if word == CLEAR else None, D=m, each=each.tolist(), same=same, sd_draws=sd(each), sd_runs=sd(runs), runs=len(runs))


def missed(book: dict) -> List[tuple]:
    """[(model, draw, RMSE - the grid's)] of the particle filters that miss their grid (module text)."""
    bad = []
    for (m, how), draws in book.items():
        if how != "free":
            continue
        for d, runs in draws.items():
            far = float(np.mean(at({n: v["rmse"] for n, v in runs.items()}, sorted(runs)) - at({n: v["rmse"] for n, v in book[m, "free grid"][d].items()}, sorted(runs))))
            if not abs(far) <= LIMIT + TINY:
                bad.append((m, d, far))
    return bad


def filled(book: dict, miss: Sequence[tuple]) -> dict:
    """The book for the main table: the grid's numbers in the place of the particles' in the draws that missed it."""
    out = {k: dict(v) for k, v in book.items()}
    for m, d, _ in miss:
        grid = book[m, "free grid"][d]
        out[m, "free"][d] = {n: grid[ONE] if set(grid) == {ONE} else grid[n] for n in book[m, "free"][d]}
    return out


# ------------------------------------------------------------------------------------------------------------ the readings
label = lambda arm: " ".join(arm)
READINGS = {                                             # number: (question, the pairs that are the reading, pairs printed beside it), in the order of the report; above 0: the first arm is better
    3: ("one batch alone with the inverse model against the forward model with the filter: can the filter be dispensed with?",
        [((m, "alone"), (FWD, "free")) for m in INVERSE], [((NAIVE, "alone"), (FWD, "free"))]),
    1: ("inverse against forward, both in the filter", [((m, "free"), (FWD, "free")) for m in INVERSE], [((INV10, "free"), (FWD10, "free"))]),
    2: ("inverse against forward, each batch alone", [((m, "alone"), (FWD, "alone")) for m in INVERSE], [((INV10, "alone"), (FWD10, "alone"))]),
    4: ("with against without the filter, inside each model", [((m, "free"), (m, "alone")) for m in (*INVERSE, FWD, FWD10)], [])}


def readings(book: dict, key: str = "rmse", miss: Sequence[tuple] = ()) -> Dict[int, dict]:
    """{number: {"main", "beside": [judge's result with first, second and grid, the draws read on the grid]}} of one stream type; key "rmse 10-25": the second printing; miss: missed(book)."""
    def one(a: tuple, b: tuple) -> dict:
        grid = gridded(book, a, b, miss)
        return dict(judge(differences(book, a, b, key, grid), label(a), label(b)), first=label(a), second=label(b), grid=grid)
    return {k: dict(main=[one(*p) for p in main], beside=[one(*p) for p in more]) for k, (_, main, more) in READINGS.items()}


def on_grid(q: dict) -> str:
    """The words for the draws of a comparison that were read on the grid; none: nothing."""
    return f"draw{'s' * (len(q['grid']) > 1)} {', '.join(map(str, q['grid']))}: grid, not read with particles" if q["grid"] else ""


def verdict(k: int, main: Sequence[dict]) -> str:
    """The sentence of a reading on one stream type from its comparisons, INV0's and INV10's (reading 4: one per model), and which draws were read on the grid.  "The forward model is better" without
    qualification only if it is clear against both; "the inverse model is better" names the variant.  Reading 3 compares without and with the filter, so its sentences name both sides in full."""
    names, notes = [q["first"] for q in main], [f"{q['first']} against {q['second']}, {on_grid(q)}" for q in main if q["grid"]]
    note = f" ({'; '.join(notes)})" if notes else ""
    if k == 4:
        side = {True: "the filter helps {}", False: "the filter harms {}"}
        return "; ".join(side[q["who"] == q["first"]].format(q["first"].split()[0]) if q["word"] == CLEAR else f"{q['first'].split()[0]}: {q['word']}" for q in main) + "." + note
    if len(main) != 2 or [n.split()[0] for n in names] != [INV0, INV10]:
        fail("a verdict needs the comparisons of INV0 and of INV10")
    inverse, forward = ("one batch alone with the inverse model", "the forward model with the filter") if k == 3 else ("the inverse model", "the forward model")
    big, other, behind = (lambda v: v[0].upper() + v[1:]), main[0]["second"], [q for q in main if q["who"] == q["second"]]
    if len(behind) == 2:
        return f"{big(forward)} is better" + f" than {inverse}" * (k == 3) + f": {other} is clear against both {names[0]} and {names[1]}.{note}"
    if all(q["word"] != CLEAR for q in main):
        return "No clear difference" + f" between {inverse} and {forward}" * (k == 3) + f" against {other}: " + ", ".join(f"{q['first']} {q['word']}" for q in main) + f".{note}"

    def say(q: dict) -> str:
        variant, pair = q["first"].split()[0], f"{q['first']} against {other}"
        if q["word"] != CLEAR:
            return f"{big(inverse)} {variant} against {forward} ({pair}): {q['word']}." if k == 3 else f"{pair}: {q['word']}."
        if q["who"] == q["first"]:
            return f"{big(inverse)} {variant} is better" + f" than {forward}" * (k == 3) + f": {pair}."
        return (f"{big(forward)} is better than {inverse} {variant} ({other} against {q['first']})" if k == 3 else f"{other} is better than {q['first']}") + ", but not than both inverse models."
    return " ".join(map(say, main)) + note


def reference(book: dict, trajectories: dict, model: str) -> List[dict]:
    """Per draw v5.22's three measures of the particles against the grid: the differences of the RMSE and of the RMSE of the first batch after a change, means over the runs, and the root mean square
    distance of the trajectories.  trajectories {(model, how): {draw: {run: [batches]}}}"""
    out = []
    for d, runs in book[model, "free"].items():
        names, grid = sorted(runs), book[model, "free grid"][d]
        diff = lambda k: float(np.mean(at({n: v[k] for n, v in runs.items()}, names) - at({n: v[k] for n, v in grid.items()}, names)))
        a, b = trajectories[model, "free"][d], trajectories[model, "free grid"][d]
        far = [float(np.sqrt(np.mean((np.asarray(a[n]) - np.asarray(b[ONE if set(b) == {ONE} else n])) ** 2))) for n in names]
        out.append(dict(draw=d, rmse=diff("rmse"), first=diff("rmse n 1"), distance=float(np.mean(far))))
    return out


def pooled(per_run: Dict[int, Dict[str, dict]], subset: str, what: str) -> Optional[float]:
    """The mean over the runs, then over the draws, of uncertainty's numbers {draw: {run: ..}}; None where they have none."""
    v = [[r[subset].get(what) for r in runs.values()] for runs in per_run.values()]
    return None if any(x is None for runs in v for x in runs) else float(np.mean([np.mean(runs) for runs in v]))
