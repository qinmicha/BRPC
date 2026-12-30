"""The paper's code of v5.40 with the scale of its random walk as a setting (docs/notes/v540_spec.md, The rival).  tools/recall_versus/rivals.py runs it and stays as it is: its scale is 0.08, the number of the
paper's own runner, absolute in box units.  The runner hands its settings over as an object, so the scale can be set there, before the calibrator is built; every particle filter and every restart reads it from there.

Two kinds of errors of the library below it are numerical breakdowns here that v5.37's list does not name: a matrix that is not positive definite (NotPSDError) and a number that is none (NanError)."""
from __future__ import annotations

import contextlib
from typing import NamedTuple, Optional, Union

from linear_operator.utils.errors import NanError, NotPSDError

from tools.recall_versus import arms as A37
from tools.recall_versus import rivals

OWN, SCALES = 0.08, (0.04, 0.16)                          # the runner's scale; half and double of it, for the leading configurations in the second round of the choice


class Config(NamedTuple):
    """rivals.Config and the scale."""
    method: str
    particles: int = rivals.MANY
    hazard: Optional[float] = None
    noise: Union[str, float] = "running"
    scale: float = OWN

    @property
    def name(self) -> str:
        return rivals.Config(*self[:4]).name + (f" motion {self.scale:g}" if self.scale != OWN else "")


CONFIGS = tuple(Config(*c) for c in rivals.CONFIGS)      # the first round
BY_NAME = {c.name: c for v in CONFIGS for c in (v, *(v._replace(scale=s) for s in SCALES))}


def moved(names) -> list:
    """The names of these configurations with half and with double the scale."""
    return [BY_NAME[n]._replace(scale=s).name for n in names for s in SCALES]


def ends(name: str) -> str:
    """Which of a configuration's settings lie at an end of the list they were chosen from.  "rule" and "running" and the published hazard are no numbers of a list."""
    c = BY_NAME[name]
    lists = dict(hazard=rivals.HAZARDS, sigma=[v.noise for v in CONFIGS if v.method == c.method and not isinstance(v.noise, str)], motion=(*SCALES, OWN))
    at = [f"{k} {v:g} is the {'lowest' if v == min(lists[k]) else 'highest'}" for k, v in (("hazard", c.hazard), ("sigma", c.noise), ("motion", c.scale)) if isinstance(v, float) and v in (min(lists[k]), max(lists[k]))]
    return "; ".join(at) or "none"


@contextlib.contextmanager
def walking(scale: float):
    """v5.37's runner with this scale and the two kinds of errors, for the time of one run; its own names are put back whatever happens."""
    settings, numerical = rivals.P.settings, rivals.numerical

    def scaled(*a, **k):
        cfg = settings(*a, **k)
        cfg.pf.random_walk_scale = scale
        return cfg
    rivals.P.settings, rivals.numerical = scaled, lambda e: numerical(e) or isinstance(e, (NotPSDError, NanError))
    try:
        yield
    finally:
        rivals.P.settings, rivals.numerical = settings, numerical


def by_scale(f, st, configs, seeds) -> dict:
    out = {}
    for s in dict.fromkeys(c.scale for c in configs):
        with walking(s):
            out.update(f(st, [c for c in configs if c.scale == s], seeds))
    return {c.name: out[c.name] for c in configs}


def paper(st, configs, seeds) -> dict:
    """{configuration: [a run for every seed]}"""
    return by_scale(A37.paper, st, configs, seeds)


def large(st, configs, seeds) -> dict:
    """The same with rivals.LARGE particles."""
    return by_scale(A37.large, st, configs, seeds)
