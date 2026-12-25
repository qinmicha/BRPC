"""The laws of theta of v5.26 on one stream (docs/notes/v526_spec.md, its amendment wins).  Nobody is given a change point, and no arm is given a true theta: Arms gets streams.make's `seen`.

    alone       the law of batch t is uniform on [1, 30] min x L_t, on recall_grid's 1,201 points; its mean is the estimate.  It reads batch t and nothing else
    free        v5.22's particle filter without boundaries (tools.recall_compare.particles: 1,024 particles, redraw share 0.25, q 0.4833 min, h 0.02, uniform start, the run's key), with another L_t
                and nothing else changed
    free grid   the same model on the 1,201 points: beside every free arm, for v5.22's limit and for the intervals
L_t of a batch of N rows:
    INV0, INV10   networks.Inverse.log_lik, evaluated at the points and at the particles
    FWD, A        the filter's own, exp(-SSE_t / (2 s_t^2)), s_t^2 = max(0.10^2, smallest SSE_t / N): it reads its noise scale from the batch (recall_refit.filters.Shared)
    FWD10         the same with s_t = 0.10 for every batch: against INV10, which was trained with that noise, the form alone differs
NAIVE is alone only: the mean over the batch's rows, no law.

free_run repeats the few lines of particles.Whole, because Whole keeps no interval: for A and FWD its means are Whole's bit for bit (tested; Arms.run compares A's first run once more)."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Optional

import numpy as np

from calib.recall import dim_borrow as B
from tools.recall_compare import particles as PF
from tools.recall_compare.emulators import Ensemble
from tools.recall_grid import arms as A
from tools.recall_refit import filters as F

from . import networks as NW
from . import streams as S
from .networks import FWD, HIGH, INVERSE, LOW, fail

FWD10, FILE = "FWD10", "A"
MODELS = (*INVERSE, FWD, FWD10, FILE)                    # with a law
FLOOR = 0.10                                             # FWD10's noise
ENDS = (0.05, 0.95)                                      # the central 90 % interval
NUMBER = 1                                               # free is the second of v5.22's three filters (recall_compare.ours.STEPS): part of the key of its random numbers


class Ratio(PF.Filter):
    """v5.22's filter with the likelihood of an inverse ensemble."""

    def __init__(self, arms: "Arms", ensemble: NW.Inverse, seed):
        super().__init__(arms.sh, FILE, None, seed)
        self.arms, self.ensemble = arms, ensemble

    def loglik(self, t: int, th: np.ndarray) -> np.ndarray:
        return self.ensemble.log_lik(self.arms.X[t], self.arms.sh.xy[t][1], self.arms.to_minutes(th[:, 0]))


class Fixed(PF.Filter):
    """v5.22's filter with the noise of every batch at 0.10."""

    def __init__(self, arms: "Arms", name: str, net: Ensemble, seed):
        super().__init__(arms.sh, name, net, seed)
        self.s2 = [FLOOR ** 2] * len(arms.sh.xy)


def alone(g, L) -> np.ndarray:
    """log masses [batches, points] of every batch by itself."""
    return g.U + np.asarray(L)


def free_grid(g, dyn, L) -> np.ndarray:
    """log masses [batches, points] after every batch, the filter on the grid."""
    out = []
    for t, l in enumerate(L):
        a = (dyn.predict(out[-1]) if t else g.U) + l
        out.append(a - A.G.log_z(a))
    return np.array(out)


def free_run(pf, sh, stream: tuple) -> np.ndarray:
    """[batches, (mean, 5 %, 95 % point)] in minutes of one run of the particle filter (module text)."""
    run, out = PF.Run(pf, [*stream, PF.TAG, NUMBER]).first(0, None, A.W), []
    for t in range(len(sh.xy)):
        if t:
            run.next(t)
        m, _, lo, hi = sh.minutes((run.stats()[0], 0.0, *B.wquantile(run.th[:, 0], run.w, ENDS)))
        out.append((m, lo, hi))
    return np.array(out)


class Arms:
    """All arms on one stream.  seen: streams.make's; models: networks.Models; freeze: the study's record, without which no network of ours meets the plant's responses."""

    def __init__(self, seen: SimpleNamespace, models: NW.Models, freeze: Optional[dict] = None):
        if seen.real and not NW.frozen_in(freeze, models):
            fail("a network meets the plant's responses only if this study's freeze record names it by the digest of its file")
        self.seen, self.models = seen, models
        self.sh = F.Shared([dict(x=x, y=y) for x, y in seen.xy], models.forward)
        self.sh.arrive(len(seen.xy) - 1)                 # a batch's likelihood reads that batch alone, so taking all at once changes no number (tested)
        self.g = A.grid_of(self.sh.prob, F.POINTS)
        self.dyn = A.G.Dynamics(self.g, self.sh.lik.q[0], self.sh.lik.h)
        self.X = [NW.raw(x) for x, _ in seen.xy]
        self.names = [(m, d) for m in MODELS for d in (models.draws if m != FILE else (0,))]

    def to_minutes(self, th) -> np.ndarray:
        return np.clip(self.sh.prob.err_zero + self.sh.prob.err_scale * np.asarray(th, float), LOW, HIGH)

    def table(self, model: str, d: int) -> np.ndarray:
        """log L_t at the points [batches, points]."""
        if model in INVERSE:
            return np.array([self.models.inverse[model, d].log_lik(X, y, self.to_minutes(self.g.x)) for X, (_, y) in zip(self.X, self.sh.xy)])
        name = FILE if model == FILE else self.models.emulator(d)
        L = np.array([self.sh.L[name][t] for t in range(len(self.sh.xy))])
        return L * (np.array(self.sh.s2[name]) / FLOOR ** 2)[:, None] if model == FWD10 else L

    def filter(self, model: str, d: int, stream: tuple):
        """A new particle filter of the arm for the run with this key."""
        seed = (*stream, PF.TAG, NUMBER)
        if model in INVERSE:
            return Ratio(self, self.models.inverse[model, d], seed)
        if model == FILE:
            return PF.Filter(self.sh, FILE, None, seed)
        name = self.models.emulator(d)
        return (Fixed if model == FWD10 else plain)(self, name, Ensemble(name, self.models.forward.sets[name]), seed)

    def run(self, only=None) -> SimpleNamespace:
        """{(model, draw): ..}: alone, grid: log masses [batches, points]; particles {repetition: [batches, 3]}; naive {draw: [batches]}, minutes; s2 {draw: [batches]} of FWD, 0: A; agree {(model,
        draw): [batches]}, the largest mean log ratio of a batch, max over theta of (1 / N) sum_i log r (reported, no role)."""
        out = SimpleNamespace(alone={}, grid={}, particles={}, naive={}, s2={}, agree={})
        T = len(self.sh.xy)
        for m, d in self.names if only is None else only:
            L = self.table(m, d)
            out.alone[m, d], out.grid[m, d] = alone(self.g, L), free_grid(self.g, self.dyn, L)
            out.particles[m, d] = {p: free_run(self.filter(m, d, S.key(self.seen, p)), self.sh, S.key(self.seen, p)) for p in self.seen.repetitions}
            if m in INVERSE:
                out.agree[m, d] = [float(l.max()) * NW.temper(NW.RHO[m], len(y)) / len(y) for l, (_, y) in zip(L, self.sh.xy)]
            if m in (FWD, FILE):
                out.s2[d] = [float(v) for v in self.sh.s2[FILE if m == FILE else self.models.emulator(d)]]
            if m == FILE:
                p = self.seen.repetitions[0]
                if PF.Whole(self.sh, FILE, None, S.key(self.seen, p), T, NUMBER).mean != out.particles[m, d][p][:, 0].tolist():
                    fail("the particle filter with A is not v5.22's")
            if not (np.isfinite(L).all() and all(np.isfinite(v).all() for v in out.particles[m, d].values())):
                fail(f"{m}, draw {d}: a number is not finite: a defect, not a result")
        out.naive = {d: [n.batch(X, y) for X, (_, y) in zip(self.X, self.sh.xy)] for d, n in self.models.naive.items()}
        return out


def plain(arms: Arms, name: str, net: Ensemble, seed) -> PF.Filter:
    """FWD: v5.22's filter as it is."""
    return PF.Filter(arms.sh, name, net, seed)
