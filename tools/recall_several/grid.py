"""The model of filters.py on a grid, the reference of the particles: d = 1 by v5.30's own code, d = 2 written out here on POINTS x POINTS.  No arm."""
from __future__ import annotations

import math
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np

from tools.recall_learn import filters as F30
from tools.recall_multi.model import Q
from tools.recall_static.filters import Regimes

from . import fail
from .filters import BOX, CLOUDS, SAME_REGIME, Settings

POINTS = 201


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray
    scale: np.ndarray
    changes: list


def log_likelihood(st, t: int, x: np.ndarray) -> np.ndarray:
    """log L_t on the points x of every coordinate, [points] or [points, points]."""
    P, trend = st.fam.parts(st.X[t], x)
    r = st.Y[t] - trend
    one = [(p * p).sum(1) - 2.0 * p @ r for p in P]
    s = r @ r + one[0] if st.d == 1 else r @ r + one[0][:, None] + one[1][None] + 2.0 * P[0] @ P[1].T
    return -0.5 * s / st.s2[t]


def run(st, a: Settings = Settings(), points: int = POINTS) -> Run:
    if st.d == 1:
        x = np.linspace(0.0, BOX, 1201)
        prob = SimpleNamespace(lo=np.zeros(1), hi=np.full(1, BOX), err_zero=0.0, err_scale=1.0)
        sh = SimpleNamespace(prob=prob, L=dict(z=[log_likelihood(st, t, x) for t in range(len(st.X))]))
        r = F30.grid(sh, "z", len(st.X), F30.Settings(scales=a.scales, memory=a.memory, hazard=a.hazard, shortest=a.shortest))
        return Run(r.mean[:, None], r.lz, r.scale, r.changes)
    if st.d != 2:
        fail("the grid is for one or two parameters")
    x, c = np.linspace(0.0, BOX, points), np.ones(points)
    c[[0, -1]] = 0.5

    def kernel(q: float) -> np.ndarray:                   # [from, to]
        K = np.exp(-0.5 * ((x[:, None] - x[None]) / q) ** 2) * c
        return K / K.sum(1, keepdims=True)

    walks, disperse, U = [kernel(q * BOX) for q in a.scales[1:]], kernel(Q * BOX), np.outer(c, c) / c.sum() ** 2
    counts, reg, clouds, laws, W, mean, lz, scale, changes = F30.Counts(a), Regimes(a.shortest), [], {}, {}, [], [], [], []
    centre = lambda law: np.array([law.sum(1) @ x, law.sum(0) @ x])
    for t in range(len(st.X)):                            # W {birth batch: [scales, points, points]}
        h, p, J, s = counts.hazard(t), counts.law(), U, reg.start
        if clouds and a.memory:
            J = (1.0 - a.memory) * U + a.memory * np.mean([v for _, v in clouds], 0)
        for v in W.values():
            for j, K in enumerate(walks, 1):
                v[j] = K.T @ v[j] @ K
            v *= 1.0 - h
        W[t] = h * p[:, None, None] * J
        l = log_likelihood(st, t, x)
        e = np.exp(l - l.max())
        for v in W.values():
            v *= e
        z = sum(v.sum() for v in W.values())
        for v in W.values():
            v /= z
        lz.append(math.log(z) + l.max())
        laws[t] = sum(v.sum(0) for v in W.values())
        scale.append(sum(v.sum((1, 2)) for v in W.values()))
        mean.append(centre(laws[t]))
        mass = np.zeros(t + 1)
        for b, v in W.items():
            mass[b] = v.sum()
        end = reg.closed(t, mass)
        if reg.start != s:
            changes.append((t, s, reg.start))
            counts.n += 1
            for b in [b for b in W if b < reg.start]:    # the older births, pooled
                W[reg.start] = W[reg.start] + W.pop(b)
        if end is not None:
            counts.c = counts.c + scale[end]
            if a.memory:
                at = centre(laws[end])
                clouds = ([o for o in clouds if np.abs(o[0] - at).max() > SAME_REGIME] + [(at, disperse.T @ laws[end] @ disperse)])[-CLOUDS:]
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b]
    return Run(np.array(mean), np.array(lz), np.array(scale), changes)
