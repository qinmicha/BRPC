"""The score of v5.28 and the choice of the rival (docs/notes/v528_spec.md, binding): functions of numbers, no files.  In the key of the runs, because the choice decides which runs are made.

A SCORE belongs to one run: rmse over all batches against the nominal theta; besides, over the first two batches of a regime, revisit (its level was there before) and first (it was not;
without the stream's first regime), late (from the third batch on), and at 30 min.
A TABLE is {stream: {arm: score}} of one kind of stream under one emulator; what E gets is, per stream, the mean over the five ensembles (mean_of).
THE CHOICE: under A, and under E for the five ensembles together, the configuration with the lowest mean RMSE over the FIRST R4 redraws, on which all of them ran.  It is made once, by the
same score as the verdict; the winner alone runs on the later redraws, and nothing is chosen again there."""
from __future__ import annotations

from typing import Dict, Optional, Sequence

import numpy as np

EARLY = 2                                                # batches
KEYS = ("rmse", "revisit", "first", "late", "at 30")


def score(theta: Sequence[float], truth: Sequence[float], segments: Sequence[dict]) -> Dict[str, Optional[float]]:
    e, truth = np.asarray(theta, float) - np.asarray(truth, float), np.asarray(truth, float)
    n, back = np.full(len(e), 99), np.zeros(len(e), bool)
    for s in segments:
        n[s["tau"]:s["tau"] + s["len"]], back[s["tau"]:s["tau"] + s["len"]] = np.arange(1, s["len"] + 1), s["revisit"]
    start = np.arange(len(e)) < (segments[0]["len"] if segments else 0)
    r = lambda k: float(np.sqrt((e[k] ** 2).mean())) if k.any() else None
    every = np.ones(len(e), bool)
    if not segments:                                     # MODE0 drifts: no regimes
        return dict(rmse=r(every), **{k: None for k in KEYS[1:]})
    return {"rmse": r(every), "revisit": r((n <= EARLY) & back), "first": r((n <= EARLY) & ~back & ~start), "late": r(n > EARLY), "at 30": r(truth > 29.0)}


def mean_of(tables: Sequence[dict]) -> dict:
    """Stream by stream the mean over ensembles of the same arms' scores."""
    (one, *_), out = tables, {}
    for s in one:
        arms = [a for a in one[s] if all(a in t[s] for t in tables)]
        out[s] = {a: {k: None if one[s][a][k] is None else float(np.mean([t[s][a][k] for t in tables])) for k in KEYS} for a in arms}
    return out


def part(table: dict, streams: Sequence[str]) -> dict:
    return {s: table[s] for s in streams}


def column(table: dict, arm: str, key: str = "rmse") -> np.ndarray:
    return np.array([np.nan if table[s][arm][key] is None else table[s][arm][key] for s in table], float)


def best(table: dict, rivals: Sequence[str]) -> str:
    return min(rivals, key=lambda a: float(column(table, a).mean()))


def choose(tables: Dict[str, dict], first: Sequence[str]) -> dict:
    """tables {emulator: table} of the rivals: one for A, five for E.  The winner, every configuration's mean RMSE and its RMSE per stream."""
    t = part(mean_of(list(tables.values())), first)
    rivals = list(next(iter(t.values())))
    if any({*v} != {*rivals} for e in tables.values() for v in part(e, first).values()):
        raise ValueError("not every configuration ran on every first stream")
    return dict(winner=best(t, rivals), streams=list(first), emulators=list(tables), means={a: float(column(t, a).mean()) for a in rivals}, scores={a: column(t, a).tolist() for a in rivals})
