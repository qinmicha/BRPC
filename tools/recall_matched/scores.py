"""Scores of v5.52 from estimates and truth.  Places, all counted from the TRUE changes (docs/notes/v552_spec.md):

    ALL      every batch
    EARLY    the first two batches after a return, the main score's place      LATE     the other batches of a return
    FIRST    the first two batches of a regime never seen, but for the stream's start        VISIT    every batch of such a visit, the start's too
    ALIKE    the first two batches of a new regime that looks like an old one"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np

from .streams import EARLY as HEAD

PLACES = ("ALL", "EARLY", "LATE", "FIRST", "VISIT", "ALIKE")


def places(segments: Sequence, kinds: Sequence[str]) -> Dict[str, np.ndarray]:
    """{place: [batches] bool}"""
    T = segments[-1][0] + segments[-1][1]
    out = {p: np.zeros(T, bool) for p in PLACES}
    out["ALL"][:] = True
    for (a, n, _), k in zip(segments, kinds):
        head, whole = slice(a, a + min(HEAD, n)), slice(a, a + n)
        if k == "return":
            out["EARLY"][head], out["LATE"][a + HEAD:a + n] = True, True
        elif k == "alike":
            out["ALIKE"][head] = True
        else:
            out["VISIT"][whole] = True
            out["FIRST"][head] = a > 0
    return out


def errors(run: dict, truth: np.ndarray, at: Dict[str, np.ndarray]) -> dict:
    """{mae, rmse, forecast: {place: value, None where the stream has none}}; forecast: RMSE of Y given the past, from batch 1 on"""
    e, s = np.array(run["theta"]) - truth, np.append(np.nan, run["se"])
    if not (len(e) == len(s) == len(at["ALL"]) and np.isfinite(e).all() and np.isfinite(s[1:]).all()):
        raise RuntimeError("a run without an estimate and a forecast for every batch")
    mean = lambda v, q: float(v[q].mean()) if q.any() else None
    root = lambda v: None if v is None else math.sqrt(v)
    late = np.arange(len(e)) > 0
    return dict(mae={p: mean(np.abs(e), q) for p, q in at.items()}, rmse={p: root(mean(e * e, q)) for p, q in at.items()}, forecast={p: root(mean(s, q & late)) for p, q in at.items()})


def related(found: List[dict], mr, kinds: Sequence[str]) -> List[dict]:
    """Every search of entrance.matches with the truth beside it.  t: the batch of the search, since: batches from the true change to t, kind: of its true segment; of every kept entrance a: same: batch a, whose smoothed theta is borrowed, is of the regime of t; same_end: so is the batch a + n - 1 that it puts
    beside t; of that batch: theta: theta* there minus theta* at t, place: its phase minus the phase at t, empty where theta does not move, inside: a is not the first batch of its segment; true: distance of the true curves over the window.
    of: the weighted means of wrong regime, |theta|, |place| among the same regime, inside, true; loan: |weighted mean of theta|."""
    out, moving = [], any(g.b0 != g.b1 for g in mr.regimes)
    for q in found:
        r, t = np.arange(q["n"]), q["tau"] + q["n"] - 1
        b, w = mr.batches[t], np.array(q["weights"])
        old = [mr.batches[a + q["n"] - 1] for a in q["kept"]]
        same, end = (np.array([v["reg"] == b["reg"] for v in u], bool) for u in ([mr.batches[a] for a in q["kept"]], old))
        theta, place = np.array([v["th"] - b["th"] for v in old]), np.array([v["phase"] - b["phase"] for v in old], int)
        inside = np.array([mr.batches[a]["n_in_seg"] > 1 for a in q["kept"]], bool)
        true = np.array([math.sqrt(((mr.f_grid[a + r] - mr.f_grid[q["tau"] + r]) ** 2).mean()) for a in q["kept"]])
        of = None
        if len(old):
            w = w / w.sum()
            of = dict(wrong=float(w[~same].sum()), theta=float(w @ np.abs(theta)), loan=float(abs(w @ theta)), place=float((w * np.abs(place))[same].sum() / w[same].sum()) if moving and same.any() else None, inside=float(w[inside].sum()), true=float(w @ true))
        out.append(dict(q, t=t, since=b["n_in_seg"] - 1, kind=kinds[b["seg"]], same=same.astype(int).tolist(), same_end=end.astype(int).tolist(), theta=theta.round(5).tolist(), place=place.tolist() if moving else [], inside=inside.astype(int).tolist(), true=true.round(5).tolist(), of=of))
    return out


MEANS = ("wrong", "inside", "place", "theta", "loan", "true")


def summed(searches: Sequence[dict]) -> dict:
    """{searches, matched: how many kept an entrance, and of `related`'s weighted means [how many, sum]}"""
    v = dict(searches=len(searches), matched=sum(bool(q["kept"]) for q in searches))
    for k in MEANS:
        x = [q["of"][k] for q in searches if q["of"] and q["of"][k] is not None]
        v[k] = [len(x), float(sum(x))]
    return v


def matched(searches: List[dict]) -> dict:
    """The last search of every segment of the method's own, by the kind of the true segment in which it ends: {kind: summed}"""
    last = [*{q["tau"]: q for q in searches}.values()]
    return {k: summed([q for q in last if q["kind"] == k]) for k in dict.fromkeys(q["kind"] for q in last)}


def early(searches: List[dict], segments: Sequence, kinds: Sequence[str]) -> dict:
    """The searches in the batches of EARLY: {"1", "2": the batch after the true change: summed and batches: how many batches there are}"""
    return {str(j + 1): dict(batches=sum(k == "return" and n > j for (_, n, _), k in zip(segments, kinds)), **summed([q for q in searches if q["kind"] == "return" and q["since"] == j])) for j in range(HEAD)}
