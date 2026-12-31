"""What a job of v5.44 computes on one stream (docs/notes/v544_spec.md, Arms).  SW's loop is the finished one (tools/recall_switch/switch.py, by tools/recall_fast); the arms differ in the law of the residual variance alone.

    SW          a variance for every label, learned (v5.36's law), as in v5.43
    SW noise    every label has the noise's variance: the law is a point (`held` at NOISE^2)
    SW one      ONE variance for the whole stream, learned: a grid of values, each a run of its own with every label held there; the runs are weighed by the prior and by their evidence of all batches so far, which is
                Bayes' rule for one unknown constant, exact up to the grid and the runs' Monte Carlo error.  Prior: the law that SW's first label starts from, on the grid
    BRPC, BRPC noise   the paper's code with its tuned configuration, and with the one chosen under sigma = noise"""
from __future__ import annotations

import types

import numpy as np
from scipy.special import logsumexp

from tools.recall_direct import arms as A43
from tools.recall_direct.arms import GOES, RIVAL, STICKS, SW, about, split          # noqa: F401
from tools.recall_fast import filters as Q
from tools.recall_fast import kernels as K
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_share import arms as A40
from tools.recall_switch import switch as W
from tools.recall_switch.arms import SIZE

from . import streams as S
from . import walk

FIXED, ONE, HELD = "SW noise", "SW one", "BRPC noise"
ARMS = (SW, ONE, FIXED, RIVAL, HELD)
GRID = tuple(NOISE ** 2 * 2.0 ** (k / 2.0) for k in range(10))        # 1 to 22.6 times the noise variance, by sqrt 2; the largest regimes have 15 to 18
MOST = 150                                               # labels a history can have, in every arm: one a batch, so there is no cap
SURE = 1e7                                               # the shape of a law that is a point: 600 rows move it by 3e-5
START = None                                             # of the walk: by cell, walk.start


class Histories(W.Histories):
    """v5.42's with MOST labels; whole runs that need fewer than its 48 are the same up to rounding."""


for _k, _v in vars(W.Histories).items():
    if isinstance(_v, types.FunctionType):
        setattr(Histories, _k, Q.own(_v, MOST=MOST))


class Point(Q.Learned):
    """The variance's law of every label is the point that the first label has."""

    def passed(self, a, b) -> tuple:
        return np.full_like(a, SURE), np.full_like(b, SURE * self.floor)


def plain(r) -> dict:
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], lz=r.lz.tolist(), seconds=r.seconds)


def world(st, family: str):
    return Q.world(st, family, Settings()._replace(start=SIZE[family]["ordinary"].start), 0, exact=False)


def learned(st, family: str) -> dict:
    return plain(Q.own(W.run, MOST=MOST, Histories=Histories, log_lower=K.log_lower)(world(st, family), GOES, STICKS, SIZE[family]["ordinary"], NOISE ** 2, Q.Learned))


def held(st, family: str, s2: float) -> dict:
    """SW with every label's variance at s2: no cut from below (log_lower 0), a normal density."""
    return plain(Q.own(W.run, MOST=MOST, Histories=Histories, SHAPE=SURE, log_lower=lambda a, x: 0.0)(world(st, family), GOES, STICKS, SIZE[family]["ordinary"], s2, Point))


def prior() -> np.ndarray:
    """[GRID] log weights: IG(1, NOISE^2), per step of log s^2."""
    g = np.array(GRID)
    return -np.log(g) - NOISE ** 2 / g - logsumexp(-np.log(g) - NOISE ** 2 / g)


def mixed(runs: list) -> dict:
    """The runs of GRID as one filter: after batch t each weighs prior x density of the batches 0 .. t.  best: the heaviest one's at the end; variance [batches]: the mean of s^2."""
    lw = prior()[:, None] + np.cumsum([r["lz"] for r in runs], 1)
    w = np.exp(lw - logsumexp(lw, axis=0))               # [GRID, batches]
    before = np.exp(prior())[:, None] * np.ones_like(w)
    before[:, 1:] = w[:, :-1]
    lz = logsumexp(np.log(np.maximum(before, 1e-300)) + np.array([r["lz"] for r in runs]), axis=0)
    mean = lambda k: np.einsum("gt,gt...->t...", w, np.array([r[k] for r in runs]))
    return dict(theta=mean("theta").tolist(), change=mean("change").tolist(), labels=mean("labels").tolist(), best=runs[int(w[:, -1].argmax())]["best"], lz=lz.tolist(), seconds=float(sum(r["seconds"] for r in runs)),
                variance=(np.array(GRID) @ w).tolist(), last=w[:, -1].tolist())


def tried(st, u: S.Unit, names) -> dict:
    """One run of every configuration on a choice stream; names None: the first list."""
    return A43.tried(st, u, walk.start(u.cell) if names is None else names)


def test(st, u: S.Unit, configs: dict) -> dict:
    """{arm: [its one run]}; configs {RIVAL, HELD: BRPC's configuration without its reading}."""
    f = S.CELLS[u.cell].family
    grid = [held(st, f, s2) for s2 in GRID]               # the first value is the noise's
    paper = A43.tried(st, u, list(dict.fromkeys(configs.values())))["rivals"]
    runs = {SW: [learned(st, f)], ONE: [mixed(grid)], FIXED: grid[:1], **{a: paper[c] for a, c in configs.items()}}
    return dict(about(st, u), configs=configs, told=st.info["told"].tolist(), sizes=st.info["sizes"], drawn=st.info["drawn"], runs=runs)
