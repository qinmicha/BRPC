"""The cross-fit of v5.26 on the 1,600 simulator rows (docs/notes/v526_spec.md, its amendment wins).  Printed before any network meets the plant; no constant is chosen here: rho and the noise stay.

Five folds (data.folds: rows with one input vector together, balanced over the levels); per fold and model the five networks of the fold's training seeds, trained on the other folds' rows.
A BATCH has 4 or 20 rows of ONE level and ONE fold, so one fitted ensemble answers for all its rows, as on the plant: its shared error is in the numbers, which the pilot's batches, mixed over the
five folds' networks, did not show.  20 random partitions of every level's rows of a fold; what is left over in a partition is left out.  A fold holds 5-13 rows per level: no batch of 20 rows
exists, and the table says so.
The laws are those of the arms alone (uniform on [1, 30] x L), FWD with the adaptive noise, FWD10 with 0.10."""
from __future__ import annotations

import math
from typing import Dict, List

import numpy as np

from calib.recall import dim_real as D
from calib.recall import dim_screen as DS
from tools.recall_emulator import data as DA
from tools.recall_grid import arms as A
from tools.recall_nine import networks as N9
from tools.recall_refit import filters as F

from . import networks as NW
from . import scores as X
from .laws import FLOOR, FWD10
from .networks import FWD, INV0, INV10, INVERSE, KINDS, NAIVE, name_of, seeds

SIZES, PARTITIONS, TAG = (4, 20), 20, 5261
MODELS = (INV0, INV10, FWD, FWD10, NAIVE)
FIELDS = ("mean", "low", "high", "log")


def folds(r: DA.Rows) -> np.ndarray:
    return DA.folds(r.X, r.theta, NW.FOLDS, np.random.default_rng(NW.FOLD_SEED))


def first_seed(k: int) -> int:
    """The first of the five training seeds of fold k."""
    return NW.CROSS + NW.MEMBERS * int(k)


def batches(theta, n: int, k: int) -> List[np.ndarray]:
    """The batches of n rows of one level (positions in the fold's rows, whose thetas are given), over all partitions (module text)."""
    out = []
    for p in range(PARTITIONS):
        rng = np.random.default_rng([TAG, n, p, int(k)])
        for level in np.unique(theta):
            i = rng.permutation(np.flatnonzero(theta == level))
            out += [i[s:s + n] for s in range(0, len(i) - n + 1, n)]
    return out


def answers(nets: Dict[str, list], r: DA.Rows, y) -> dict:
    """What the ensembles {kind: five networks} say of every row of r (standardised responses y) at the grid's points: log r [rows, points], squared residuals of FWD, NAIVE's minutes."""
    e, prob = D.emulator(), A.C.context().prob
    g = A.grid_of(prob, F.POINTS)
    minutes = np.clip(prob.err_zero + prob.err_scale * g.x, NW.LOW, NW.HIGH)
    out = {m: NW.Inverse(m, nets[m]).log_ratio(r.X, y, minutes) for m in INVERSE}
    emu = N9.Emulators(nets[FWD])
    (name,) = emu.sets
    return dict(out, **{FWD: (np.asarray(y)[None, :] - emu.at(e.x_s(r.X), g.x)[name]).T ** 2, NAIVE: NW.Naive(nets[NAIVE]).rows(r.X, y)})


def of_batch(a: dict, i: np.ndarray) -> dict:
    """The laws alone of the batch with the rows i: {model: log masses}, NAIVE's estimate, and under "agree" the largest mean log ratio of INV0 and INV10."""
    U, n = A.grid_of(A.C.context().prob, F.POINTS).U, len(i)
    total = {m: a[m][i].sum(0) for m in INVERSE}
    sse = a[FWD][i].sum(0)
    laws = {m: U + total[m] / NW.temper(NW.RHO[m], n) for m in INVERSE}
    laws.update({FWD: U - 0.5 * sse / DS.s2_value("floor", sse.min(), n, 1, FLOOR ** 2), FWD10: U - 0.5 * sse / FLOOR ** 2})
    return dict(laws=laws, naive=float(np.clip(a[NAIVE][i].mean(), NW.LOW, NW.HIGH)), agree={m: float(total[m].max()) / n for m in INVERSE})


def fold(k: int, r: DA.Rows, u, epochs=None) -> dict:
    """The record of fold k: per batch the level, the estimates, interval ends and log scores of every model; the trainings."""
    of, first = folds(r), first_seed(k)
    inside, out = np.flatnonzero(of == k), np.flatnonzero(of != k)
    nets, fits = {}, {}
    for kind in KINDS:
        got = [NW.fit(kind, s, r.take(out), np.asarray(u)[out], epochs) for s in seeds(first)]
        nets[kind] = [n for n, _ in got]
        fits.update({name_of(kind, s): rec for s, (_, rec) in zip(seeds(first), got)})
    test, prob = r.take(inside), A.C.context().prob
    a, g, res = answers(nets, test, np.asarray(u)[inside]), A.grid_of(prob, F.POINTS), {}
    for n in SIZES:
        found = batches(test.theta, n, k)
        level = [float(test.theta[i[0]]) for i in found]
        rows = [of_batch(a, i) for i in found]
        d = {m: X.describe(g, [q["laws"][m] for q in rows], level, prob.err_zero, prob.err_scale) for m in MODELS if m != NAIVE}
        d[NAIVE] = dict(mean=[q["naive"] for q in rows])
        res[str(n)] = dict(level=level, models=d, agree={m: [q["agree"][m] for q in rows] for m in INVERSE})
    return dict(fold=int(k), trained=len(out), held=len(inside), rows=inside.tolist(), batches=res, trainings=fits)


def table(records: List[dict]) -> dict:
    """{size: {"batches": how many, "models": {model: RMSE by level of the plant, over these six, over 10-25 and over all 30 levels; coverage at 5-25 min; mean log score}, "agree": quantiles}}"""
    out = {}
    for n in map(str, SIZES):
        level = np.concatenate([np.asarray(r["batches"][n]["level"], float) for r in records])
        out[n] = dict(batches=len(level), models={}, agree={})
        if not len(level):
            continue
        plant = np.isin(level, X.LEVELS)
        on = {**{str(v): level == v for v in X.LEVELS}, "six": plant, "10-25": plant & (level >= X.MIDDLE[0]) & (level <= X.MIDDLE[1]), "all 30": np.ones(len(level), bool)}
        judged = plant & (level <= X.JUDGED[1])
        for m in MODELS:
            v = {f: np.concatenate([np.asarray(r["batches"][n]["models"][m][f], float) for r in records]) for f in records[0]["batches"][n]["models"][m]}
            e = v["mean"] - level
            q = {k: float(np.sqrt((e[s] ** 2).mean())) if s.any() else math.nan for k, s in on.items()}
            if m != NAIVE:
                q.update(cover=float(((v["low"] <= level) & (level <= v["high"]))[judged].mean()), log=float(v["log"][plant].mean()))
            out[n]["models"][m] = q
        out[n]["agree"] = {m: np.quantile(np.concatenate([r["batches"][n]["agree"][m] for r in records]), (0.01, 0.05, 0.5)).tolist() for m in INVERSE}
    return out
