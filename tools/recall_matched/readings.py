"""The readings of v5.52 (docs/notes/v552_spec.md and docs/notes/v552_criteria.md, binding): functions of numbers, no files.  Two arms are compared by the ratio of an error, paired by stream: the mean over streams of the logarithm,
95 % interval of Student's t.  A class is read by the mean of its cells within a stream, every cell with equal weight."""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np

from tools.recall_noise.readings import ratio
from tools.recall_pop.readings import NAN

from .streams import CELLS, DYNAMIC, SCENES, STATIC

MOST = 3                                                  # seeds that may be dropped; with more there is no verdict
GAIN, LOSS = 0.95, 1.05                                   # the owner's
HOLDS, FAILS, OPEN, NONE = "HOLDS", "FAILS", "UNDECIDED", "NO READING"
GROUPS = {k: tuple(c for c, v in CELLS.items() if SCENES[v.scene] == k) for k in (DYNAMIC, STATIC)}
MEANING = {(HOLDS, HOLDS): "entrance recall is the main method", (FAILS, HOLDS): "no evidence of an advantage of entrance recall; look further", (HOLDS, FAILS): "keep entrance recall, state its range, analyse the cost",
           (FAILS, FAILS): "reconsider the main method"}


def pooled(logs: Dict[str, Dict[str, float]], cells: Sequence[str]) -> dict:
    """logs {cell: {stream: log ratio}}.  The mean of the cells within every stream, then over streams; no reading unless every cell has the same streams"""
    have = [logs.get(c, {}) for c in cells]
    if not have or not have[0] or any({*v} != {*have[0]} for v in have):
        return dict(NAN)
    return ratio(np.exp([np.mean([v[s] for v in have]) for s in have[0]]), np.ones(len(have[0])))


def dynamic(g: dict) -> str:
    """Holds: estimate <= GAIN and upper end < 1.  Fails: the interval excludes GAIN.  Else undecided."""
    return NONE if not math.isfinite(g["high"]) else HOLDS if g["ratio"] <= GAIN and g["high"] < 1.0 else FAILS if g["low"] > GAIN else OPEN


def static(g: dict) -> str:
    """Holds: upper end <= LOSS.  Fails: the interval excludes LOSS.  Else undecided."""
    return NONE if not math.isfinite(g["high"]) else HOLDS if g["high"] <= LOSS else FAILS if g["low"] > LOSS else OPEN


WORDS = {DYNAMIC: dynamic, STATIC: static}
show = lambda g: f"{g['ratio']:.3f} [{g['low']:.3f}, {g['high']:.3f}]" if math.isfinite(g["high"]) else "-"


def verdict(d: dict, s: dict) -> tuple:
    """(outcome, text) from the primary R of the two classes"""
    a, b = dynamic(d), static(s)
    what = "no reading" if NONE in (a, b) else MEANING.get((a, b), "still undecided")
    return what, f"dynamic R {show(d)}: {a} (R <= {GAIN:g}).  static R {show(s)}: {b} (R <= {LOSS:g}).  OUTCOME: {what}."


def conflicts(parts: Dict[str, tuple]) -> str:
    """parts {name: (class, pooled R)}, rows and cells of the two classes.  Those whose word is not their class's own, whole class under the key of its name"""
    own = {k: WORDS[k](parts[k][1]) for k in WORDS}
    bad = [f"{n} {show(g)} {WORDS[k](g)}" for n, (k, g) in parts.items() if WORDS[k](g) != own[k]]
    return "Parts whose word is not that of their class: " + ("; ".join(bad) if bad else "none") + ".  They decide nothing."
