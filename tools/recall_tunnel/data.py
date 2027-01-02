"""The recordings.  Train files are read from ../wind_tunnel/train; a test file can only come through gate.py."""
from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import fail
from . import model as M

ROOT = Path(__file__).resolve().parents[2]
SPLIT, TRAIN = "tools/recall_tunnel/split.json", ROOT.parent / "wind_tunnel" / "train"
COLUMNS = ("timestamp", "hatch", "load_in", "load_out", "pressure_downwind", "pressure_ambient")


class Unfit(RuntimeError):
    """A recording that fails a check: a test file like this is left out, for every method, and named (run_v553.py: stream)."""


class Recording(NamedTuple):
    name: str
    seconds: np.ndarray
    hatch: np.ndarray                                     # degrees; no method sees it
    x: np.ndarray
    pressure: np.ndarray                                  # downwind minus ambient, Pa


def split() -> dict:
    return json.loads((ROOT / SPLIT).read_text())


def read(path, name: str) -> Recording:
    try:
        d = pd.read_csv(path, usecols=list(COLUMNS))
        v = {c: d[c].to_numpy(float) for c in COLUMNS}
    except ValueError as e:
        raise Unfit(f"{name}: a column lacks or is not numeric: {e}")
    if not all(np.isfinite(q).all() for q in v.values()) or (np.diff(v["timestamp"]) < 0).any():
        raise Unfit(f"{name}: values that are not finite, or time runs backwards")
    g = M.lagged(v["load_in"], v["timestamp"]) ** 2 - M.lagged(v["load_out"], v["timestamp"]) ** 2
    return Recording(name, v["timestamp"], v["hatch"], (g + 1.0) / 2.0, v["pressure_downwind"] - v["pressure_ambient"])


@functools.lru_cache(None)
def train(name: str) -> Recording:
    """A train recording.  Any other name is refused before a path is made from it."""
    if name not in split()["train"]:
        fail(f"{name} is no train file")
    return read(TRAIN / f"{name}.csv", name)
