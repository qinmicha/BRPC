"""BRPC with a wider list, part B of v5.42 (docs/notes/v542_spec.md): v5.40's streams, its records and its way of running the paper's code (tools/recall_share/motion.py), and a search that walks on from the best
of its 33 configurations until the choice lies inside the list.

    LADDERS   hazard, sigma and motion scale, wider than v5.40's lists at both ends and finer where its choice sat at an end
    ROUND     for every score of a cell: CENTRES, on the 12 choice streams by the first repetition and the best of the four readings: the two best configurations so far, the best one whose sigma is a number, and
              the best one of the other detector if its mean is within CLOSE of the best; every neighbour of a centre, one rung up or down on one ladder, that has not run yet runs on all 12.  A round without a
              new one ends the walk; there are ROUNDS at most
    END       per score the best FINAL configurations and v5.40's own choice get the second repetition; the lowest geometric mean over both wins, a configuration with its reading, as in v5.40
v5.40's records of the first repetition are read, not made again.  Everything here is a function of records: any job makes the same list from them."""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from tools.recall_several.readings import choose
from tools.recall_share.motion import Config
from tools.recall_versus import rivals

LADDERS = dict(hazard=(0.01, 0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8), noise=(0.15, 0.2, 0.25, 0.3, 0.35, 0.5, 0.7, 1.0, 1.4), scale=(0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64))
ROUNDS, CENTRES, CLOSE, FINAL = 3, 3, 1.02, 3
SETTING = dict(hazard="hazard", noise="sigma", scale="motion")


def named() -> Dict[str, Config]:
    """Every configuration that the walk can reach, by its name."""
    B, C = "B-BRPC-F", "C-BRPC-F"
    noises = (*LADDERS["noise"], "rule", "running")
    many = [Config(B, rivals.MANY, h, q, s) for h in LADDERS["hazard"] for q in noises for s in LADDERS["scale"]]
    few = [Config(m, n, None, q, s) for m, n in ((B, rivals.PUBLISHED), (C, rivals.PUBLISHED), (C, rivals.MANY)) for q in noises for s in LADDERS["scale"]]
    out = {c.name: c for c in (*many, *few)}
    if len(out) != len(many) + len(few):
        raise ValueError("two configurations with one name")
    return out


BY_NAME = named()


def neighbours(name: str) -> List[tuple]:
    """[(ladder, -1 or 1, name of the configuration one rung down or up, or None: the ladder ends)].  A noise law that is no number and the published hazard are on no ladder."""
    c, out = BY_NAME[name], []
    for k, steps in LADDERS.items():
        v = getattr(c, k)
        if isinstance(v, float):
            i = steps.index(v)
            out += [(k, by, c._replace(**{k: steps[i + by]}).name if 0 <= i + by < len(steps) else None) for by in (-1, 1)]
    return out


def means(table: Dict[str, Dict[str, Dict[int, float]]]) -> Dict[str, float]:
    """{configuration: geometric mean over the streams of its best reading}, best first; table {configuration: {reading: {stream: RMSE}}}.  One that broke down somewhere is not in it."""
    out = {}
    for c, kinds in table.items():
        v = [float(np.exp(np.mean(np.log(list(x.values()))))) for x in kinds.values()]
        v = [x for x in v if np.isfinite(x)]
        if v:
            out[c] = min(v)
    return dict(sorted(out.items(), key=lambda kv: kv[1]))


def centres(mean: Dict[str, float]) -> List[str]:
    """The CENTRES best, the best one whose sigma is a number (the others have no neighbour on that ladder), and the best one of the other detector if it is CLOSE."""
    names = list(mean)
    best = names[0]
    fixed = next((c for c in names if isinstance(BY_NAME[c].noise, float)), None)
    other = next((c for c in names if BY_NAME[c].method != BY_NAME[best].method and mean[c] <= CLOSE * mean[best]), None)
    return list(dict.fromkeys(c for c in (*names[:CENTRES], fixed, other) if c))


def due(tables: Dict[str, dict], old: List[str] = ()) -> List[str]:
    """What the next round runs: tables {score: table} of all rounds before.  v5.40's choices are centres too: so every finalist is one, and the neighbours of whatever wins have run."""
    out = []
    for t in tables.values():
        out += [n for c in (*centres(means(t)), *old) for *_, n in neighbours(c) if n and n not in t]
    return list(dict.fromkeys(out))


def finalists(tables: Dict[str, dict], old: List[str]) -> List[str]:
    """The configurations with a second repetition: the best of every score and v5.40's choices."""
    return list(dict.fromkeys([*(c for t in tables.values() for c in list(means(t))[:FINAL]), *old]))


def picked(table: Dict[str, Dict[str, Dict[int, float]]]) -> dict:
    """The winner of one score over both repetitions, "configuration, reading"."""
    return choose({f"{c}, {kind}": v for c, kinds in table.items() for kind, v in kinds.items()})


def inside(name: str, table: dict) -> List[str]:
    """What keeps a choice from lying inside the list: a ladder that ends at it, or a neighbour that never ran.  Empty: inside."""
    out = []
    for k, by, n in neighbours(name):
        where = f"{SETTING[k]} {getattr(BY_NAME[name], k):g}"
        if n is None:
            out.append(f"{where} is the {'lowest' if by < 0 else 'highest'}")
        elif n not in table:
            out.append(f"{where}: the {'lower' if by < 0 else 'higher'} neighbour did not run")
    return out
