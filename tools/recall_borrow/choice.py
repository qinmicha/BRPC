"""The scores of v5.29 and the choice of the two rivals (docs/notes/v529_spec.md, binding): functions of numbers, no files.  In the key of the runs, because the choice decides which runs are made.

A SCORE belongs to one run of one arm on one stream under one emulator.  Response, one batch ahead, raw NetRevenue, RMSE over the rows; n = the number of the row's batch in its TRUE segment:
    PRED n >= 2     REV, FIRST its rows in returns and in first visits (the stream's first segment too)     N1 n = 1     ALL N1 and PRED     share: that of N1 in ALL's sum of squared errors
    BATCH the mean over all forecast batches of the RMSE inside the batch, the paper runner's own y_rmse, with every row and without any label
The two copies of the repeated observation are in no score but BATCH.  theta: RMSE over all batches against the nominal theta, minutes.
A TABLE is {stream: {arm: score}} of one kind of stream under one emulator; what E gets is, per stream, the mean over the five ensembles (mean_of).
THE CHOICE, by v5.28's function (recall_static.choice.choose: the lowest mean over the FIRST streams, mean over the ensembles first), twice: Y by PRED, T by theta, among all configurations."""
from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np

from tools.recall_memory.streams import COPIES, plant
from tools.recall_static import choice as C28

RESPONSE = ("PRED", "REV", "FIRST", "N1", "ALL")
KEYS = (*RESPONSE, "share", "BATCH", "theta")
BY = {"Y": "PRED", "T": "theta"}                         # {rival: the score it is chosen by}


def strata(rows: Sequence[Sequence[int]], segments: Sequence[dict]) -> Dict[str, np.ndarray]:
    """{stratum: which of the forecast rows (batches 1 .. T - 1) are in it}, without the copies (module text)."""
    n = np.concatenate([np.arange(1, s["len"] + 1) for s in segments])
    back = np.concatenate([[bool(s["revisit"])] * s["len"] for s in segments])
    if len(n) != len(rows):
        raise ValueError("the segments do not cover the stream")
    size = [len(r) for r in rows[1:]]
    n, back, keep = np.repeat(n[1:], size), np.repeat(back[1:], size), ~np.isin(np.concatenate(rows[1:]), COPIES)
    return {k: v & keep for k, v in dict(PRED=n >= 2, REV=(n >= 2) & back, FIRST=(n >= 2) & ~back, N1=n == 1, ALL=n >= 1).items()}


def response(forecast: Sequence[float], rows: Sequence[Sequence[int]], segments: Sequence[dict]) -> Dict[str, float]:
    e2 = (np.asarray(forecast, float) - plant().raw[np.concatenate(rows[1:])]) ** 2
    on, ends = strata(rows, segments), np.cumsum([len(r) for r in rows[1:]])[:-1]
    return {**{k: float(np.sqrt(e2[on[k]].mean())) for k in RESPONSE}, "share": float(e2[on["N1"]].sum() / e2[on["ALL"]].sum()), "BATCH": float(np.mean([math.sqrt(v.mean()) for v in np.split(e2, ends)]))}


def error(theta: Sequence[float], truth: Sequence[float]) -> float:
    return float(np.sqrt(((np.asarray(theta, float) - np.asarray(truth, float)) ** 2).mean()))


def mean_of(tables: List[dict]) -> dict:
    """Stream by stream the mean over ensembles of the same arms' scores; None where an arm has no such score."""
    one, out = tables[0], {}
    for s in one:
        arms = [a for a in one[s] if all(a in t[s] for t in tables)]
        out[s] = {a: {k: None if one[s][a].get(k) is None else float(np.mean([t[s][a][k] for t in tables])) for k in KEYS} for a in arms}
    return out


def part(table: dict, streams: Sequence[str]) -> dict:
    return {s: table[s] for s in streams}


def column(table: dict, arm: str, key: str) -> np.ndarray:
    return np.array([np.nan if table[s][arm].get(key) is None else table[s][arm][key] for s in table], float)


def as_v528(table: dict, key: str) -> dict:
    """The table with `key` in the place that v5.28's choice reads."""
    return {s: {a: {**dict.fromkeys(C28.KEYS), "rmse": v[key]} for a, v in t.items()} for s, t in table.items()}


def choose(tables: Dict[str, dict], first: Sequence[str]) -> Dict[str, dict]:
    """{"Y", "T": v5.28's choose}.  tables {emulator: table} of the rivals alone: one for A, five for E."""
    return {r: C28.choose({e: as_v528(t, key) for e, t in tables.items()}, first) for r, key in BY.items()}
