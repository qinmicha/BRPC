"""Scores of v5.54 in minutes, from one job's record.  Places as in v5.52, from the TRUE changes: ALL; EARLY and LATE, the first two batches after a return and its others; FIRST, the first two batches of a level never seen, but for the stream's start.
Every place a second time without the batches at 30 min, the edge of the prior's box."""
from __future__ import annotations

import math

import numpy as np

from tools.recall_matched import scores as S52

EDGE = 30.0
PLACES = ("ALL", "EARLY", "LATE", "FIRST")
inner = lambda p: f"{p} < 30"


def places(r: dict) -> dict:
    seg, truth = r["segments"], np.array(r["truth"])
    at = S52.places([(s["tau"], s["len"], s["reg"]) for s in seg], ["return" if s["revisit"] else "first" for s in seg])
    return {**{p: at[p] for p in PLACES}, **{inner(p): at[p] & (truth < EDGE - 1e-6) for p in PLACES}}


def errors(r: dict, reading: str) -> dict:
    """{arm: {"mae" or "rmse": {place: minutes, None where the stream has none}, "level": {minutes: {place: MAE}}}}"""
    truth, at, out = np.array(r["truth"]), places(r), {}
    mean = lambda v, q: float(v[q].mean()) if q.any() else None
    for a, theta in r["runs"][reading].items():
        e = np.array(theta) - truth
        square = {p: mean(e * e, q) for p, q in at.items()}
        out[a] = dict(mae={p: mean(np.abs(e), q) for p, q in at.items()}, rmse={p: None if v is None else math.sqrt(v) for p, v in square.items()},
                      level={f"{v:g}": {p: mean(np.abs(e), at[p] & (np.abs(truth - v) < 1e-6)) for p in PLACES} for v in np.unique(truth.round(6))})
    return out


def matches(r: dict, reading: str) -> list:
    """Every search of Entrance with the truth beside it: place (EARLY, LATE, FIRST, or "other": the later batches of a first visit and the stream's start), level, matched, wrong: weight on entrances of another level, top: the heaviest entrance is of another level, far: weighted |difference| in minutes."""
    truth, at, out = np.array(r["truth"]), places(r), []
    for q in r["searches"][reading]:
        t, old, w = q["t"], truth[q["kept"]], np.array(q["weights"])
        other = np.abs(old - truth[t]) > 1e-6
        v = dict(t=t, n=q["n"], level=f"{truth[t]:g}", place=next((p for p in PLACES[1:] if at[p][t]), "other"), matched=bool(len(old)))
        if len(old):
            w = w / w.sum()
            v.update(wrong=float(w[other].sum()), top=bool(other[np.argmax(w)]), far=float(w @ np.abs(old - truth[t])))
        out.append(v)
    return out


ALARMS = ("immediate full", "one batch late", "delta-only", "neither batch")


def alarms(r: dict) -> list:
    """Every return with what BRPC B-E's detector did in its first two batches: [(name of ALARMS, first batch)].  Full in the first batch; full in the second and nothing before; the first alarm keeps theta; no alarm."""
    modes, out = {int(t): m for t, m in r["modes"]["BRPC B-E"].items()}, []
    for s in r["segments"]:
        if s["revisit"]:
            first = next((d for d in range(S52.HEAD) if s["tau"] + d in modes), None)
            out.append((ALARMS[3] if first is None else ALARMS[2] if modes[s["tau"] + first] == "delta_only" else ALARMS[first], s["tau"]))
    return out


def head(r: dict, reading: str, arm: str, tau: int) -> float:
    """MAE of an arm in the first two batches from tau"""
    at = slice(tau, tau + S52.HEAD)
    return float(np.abs(np.array(r["runs"][reading][arm][at]) - np.array(r["truth"][at])).mean())


def met(r: dict, mine: list) -> list:
    """[restarts, true changes, those with one of the restarts `mine` in their first two batches]"""
    true = [s["tau"] for s in r["segments"]][1:]
    return [len(mine), len(true), sum(any(c <= b < c + S52.HEAD for b in mine) for c in true)]
