"""What v5.33 scores (docs/notes/v533_spec.md, Scores): functions of a run and of the truth.  They run after the filter; no filter imports this file.

    sets        the batches of a score.  RET: the first two of a return; MASK: the first two of a masked regime, MASK10: averaged over all ten; MASK3: batches 3 to 10, without a word; FIRST: the first two of any other new regime, not the opening one;
                ALL; REV and MREV: from the second batch on of a return, of a masked regime
    origins     v5.32's (tools/recall_prior/scores.py): the quadratic score over the fixed categories same, new, return to level l; the table of "return to state k", states with probability 0
                too; the false returns.  A masked regime is a new level.  Beside them, for every true change, the probabilities of the right level, a wrong one and new, after its first batch and
                after its second
    error       the probability that the regime born in a batch has the error of a stored regime.  It comes true at a true return whose level was there with the same version of the error"""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from tools.recall_prior import scores as C
from tools.recall_prior.laws import levels_of
from tools.recall_prior.scores import BINS, EARLY, OPENING, RETURN, binned, rmse, visits             # noqa: F401

FIRST, MASKED = C.FIRST, "masked"
THETA, RESPONSE = ("RET", "MASK", "MASK10", "MASK3", "FIRST", "ALL"), ("REV", "MREV", "ALL")


def kinds(segments, masked) -> List[str]:
    """opening, first, return or masked, of every segment."""
    return [MASKED if v.level in masked and v.kind == FIRST else v.kind for v in visits(segments)]


def sets(segments, masked) -> Dict[str, List[int]]:
    k, T = kinds(segments, masked), sum(n for _, n, _ in segments)
    pick = lambda kind, a, b: [t for (first, n, _), v in zip(segments, k) if v == kind for t in range(first + a, first + min(b, n))]
    return dict(RET=pick(RETURN, 0, EARLY), MASK=pick(MASKED, 0, EARLY), MASK10=pick(MASKED, 0, T), MASK3=pick(MASKED, EARLY, T), FIRST=pick(FIRST, 0, EARLY), REV=pick(RETURN, 1, T), MREV=pick(MASKED, 1, T), ALL=list(range(T)))


def errors(thetas, truth, segments, masked) -> Dict[str, float]:
    """RMSE of theta of one stream; the squared errors of the repetitions are averaged."""
    s = sets(segments, masked)
    return {k: rmse(thetas, truth, None if k == "ALL" else s[k]) for k in THETA}


def responses(square: list, segments, masked) -> Dict[str, float]:
    """RMSE against the noiseless responses from the mean square of every batch; batch 0 has no forecast."""
    s, e = sets(segments, masked), np.array([np.nan if v is None else v for v in square], float)
    return {k: float(np.sqrt(e[of].mean())) if (of := [t for t in s[k] if t]) else float("nan") for k in RESPONSE}


def came_back(segments, versions) -> List[bool]:
    """Of every segment: was its level there before with the same version of the error?"""
    seen, out = set(), []
    for (_, _, level), v in zip(segments, versions):
        out.append((level, v) in seen)
        seen.add((level, v))
    return out


def probabilities(run, theta, truth, segments, masked, versions, width: float, names: bool, says: bool) -> dict:
    """The scores of one run.  names: the arm says which regime it is; says: it also says whether the error is back."""
    p, k, V = C.probabilities(run, "ours" if names else "reset", theta, truth, segments, width), kinds(segments, masked), visits(segments)
    out = dict(brier=p["brier"], which=p["which"], return_bins=p["return_bins"], label=None, changes=None, error_bins=None)
    level = np.concatenate([np.full(v.batches, v.level) for v in V])
    if names:
        asked = [of for of, v in zip(k, V) if v.kind == FIRST and v.batches >= EARLY]                 # the order in which v5.32 lists its false returns
        out["label"] = [[of, bool(v)] for of, v in zip(asked, p["label"])]
        out["changes"] = []
        for of, v in zip(k, V):
            if of == OPENING:
                continue
            row = [of]
            for i in range(min(EARLY, v.batches)):       # after batch i of the regime: the births of it and of the batch before, not of batches before the change
                t = v.first + i
                mass, right = run.now[t] + (run.before[t] if i else 0.0), 0.0
                for births, at in ((run.now, t), (run.before, t - 1))[:1 + i]:                          # a state means the level it had when the regime was born: a closure in between may change it
                    right += sum(births[t][1 + s] for s, o in levels_of(run.closures, level, at).items() if o == v.level)
                row.append([float(right), float(mass[1:].sum() - right), float(mass[0]), float(run.error[t, 0] + (run.error[t, 1] if i else 0.0)) if says else None])
            out["changes"].append(row)
    if says:
        true = {v.first for v, b in zip(V, came_back(segments, versions)) if b}
        T = len(run.now)
        out["error_bins"] = binned(np.minimum(run.error[1:, 0], 1.0), [t in true for t in range(1, T)])
    return out
