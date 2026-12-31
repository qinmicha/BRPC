"""BRPC and BRPC-pool.

    BRPC        the paper's code as in v5.45 (tools/recall_queue/arms.py: watched): in the queue f outside the box keeps its value at the nearest point
    BRPC-pool   the same code and configuration, but half of the particles of every new expert come from a law of BRPC's OWN earlier estimates instead of the box: `Broad`, the law of `mix` and POP, fitted to one
                (mean, covariance) a stretch between two of its restarts: its last estimate before the restart; and to the running one.  Stretches shorter than LEAST batches are left out.  The population
                without labels: a product that comes back is counted again.  Its mean is the posterior's (theta / mass), cut to the box; its covariance is `spread`'s, not
                the one the paper's code reports
Both draw from torch's generator, seeded by the run."""
from __future__ import annotations

from types import SimpleNamespace
from typing import List, Optional

import numpy as np
import torch

from tools.recall_fast.filters import own
from tools.recall_prior.laws import Broad
from tools.recall_share.motion import by_scale
from tools.recall_several.filters import BOX
from tools.recall_versus import arms as A37
from tools.recall_versus import rivals

from .pop import LEAST, Label

P = rivals.P


class Prior:
    """In the place of P.box_prior: called by the paper's code for the particles of every new expert.  law: None, then all of them come from the box, by the same draws as without it."""

    def __init__(self, lo, hi):
        self.box, self.law = P.box_prior(lo, hi), None

    def __call__(self, n: int) -> torch.Tensor:
        x = self.box(n)
        if self.law is not None:
            x[:n // 2] = drawn(self.law, n // 2)
        return x


def drawn(law: Broad, n: int) -> torch.Tensor:
    """n draws of the Student t, those outside the box again."""
    out, chol, at = [], torch.from_numpy(np.linalg.cholesky(law.scale)), torch.from_numpy(np.asarray(law.at, float))
    while sum(map(len, out)) < n:
        c = torch.distributions.Chi2(torch.tensor(float(law.freedom), dtype=torch.float64)).sample((2 * n,)) / law.freedom
        x = at + (torch.randn(2 * n, law.d, dtype=torch.float64) @ chol.T) / torch.sqrt(c)[:, None]
        out.append(x[((x >= 0.0) & (x <= BOX)).all(1)])
    return torch.cat(out)[:n]


def spread(calib) -> np.ndarray:
    """The posterior's covariance from the particles, their weights and the experts' masses, all normalised, around the final mean.  The code's own (calib/online_calibrator.py: _aggregate_particles) takes each expert's
    distance to the sum of the experts before it: two equal point masses at one place get a variance."""
    top = max(e.log_mass for e in calib.bocpd.experts)
    w, x = [], []
    for e in calib.bocpd.experts:
        lw = e.pf.particles.logw.numpy().astype(float)
        v = np.exp(lw - lw.max())
        w.append(np.exp(e.log_mass - top) * v / v.sum())
        x.append(e.pf.particles.theta.numpy().astype(float))
    w, x = np.concatenate(w), np.concatenate(x)
    w /= w.sum()
    x = x - w @ x
    return (x * w[:, None]).T @ x


class Stretches:
    """What BRPC has estimated: ended, one Label a stretch; now, n: the running one and its batches."""

    def __init__(self):
        self.ended: List[Label] = []
        self.now: Optional[Label] = None
        self.n = 0

    def labels(self) -> List[Label]:
        return self.ended + ([self.now] if self.n >= LEAST else [])

    def after(self, label: Label, restarted: bool) -> None:
        if restarted:
            self.ended, self.n = self.labels(), 0
        self.now, self.n = label, self.n + 1


def run(st, c, seed: int, pool: bool) -> dict:
    """tools/recall_versus/rivals.py: run, with `outside` [batches up to a breakdown], the posterior mass outside the box, and `stretches`, those at the end."""
    seen, told, kept = [], Stretches(), []

    def state(*a):
        seen.append(P.state(*a))
        return seen[-1]

    def prior(lo, hi):
        kept.append(Prior(lo, hi))
        return kept[-1]
    names = SimpleNamespace(**{**vars(P), "state": state, "box_prior": prior})
    plain = own(rivals.step, P=names)

    def step(calib, st_, t):
        labels = told.labels() if pool else []
        kept[-1].law = Broad(labels) if labels else None
        theta, mass, word = plain(calib, st_, t)
        if pool:
            told.after(Label(np.clip(theta / mass, 0.0, BOX), spread(calib)), word in P.THETA_RESTARTS)
        return theta, mass, word
    r = own(rivals.run, step=step, P=names)(st, c, seed)
    return dict(r, outside=[float(s["outside"]) for s in seen], stretches=len(told.labels()))


def runs(st, configs, seeds, pool: bool = False) -> dict:
    """{configuration: [a run for every seed]}, as plain numbers."""
    def one(st_, cs, seeds_):
        kept = []

        def inner(*a):
            kept.append(run(*a, pool))
            return kept[-1]
        out = own(A37.paper, rivals=SimpleNamespace(run=inner))(st_, cs, seeds_)
        for c in cs:
            for r in out[c.name]:
                k = kept.pop(0)
                r.update(outside=k["outside"], stretches=k["stretches"])
        return out
    return by_scale(one, st, configs, seeds)
