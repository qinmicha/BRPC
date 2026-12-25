"""Our filters in v5.22 (docs/notes/v522_spec.md with its amendments, binding), on one stream under several emulators.

    flat, veto             the particle filter of particles.py, told the change points; particle seeds 0-9 on PAPER and MODE0, one on every redraw (particles.key)
    flat grid, veto grid   v5.21's moving model on the 1,201-point grid (recall_refit.filters over recall_grid.arms), without random numbers: a numerical reference, no arm
    free                   told no change point: one pass of the particle filter over the whole stream, uniform start on [1, 30] min, no segment, no history, no veto
    free-q                 three such filters with q = 0.05, 0.4833 and 2.0 min per batch, the second one being free; the estimate after batch t is sum_q w_q(t) mean_q(t) with
                           w_q(t) proportional to exp(sum of filter q's log one-step evidences of the batches up to and with t), equal prior weights, nothing forgotten.  The noise
                           scale is s_t for all three; it is set from the responses, so the evidence is a pseudo-likelihood score and w a weighting by it
    free grid, free-q grid the same on the grid
    constant               theta constant inside a segment, uniform prior on [1, 30] min at its first batch, updated after every batch, no recall, on the grid:
                           log mass = log U + sum of the segment's log L_s(theta) up to the batch, U = the grid's uniform law, the prior of flat; so constant = flat grid at n = 1

One model: fingerprints and selection from A, once for all; history, evidence and noise s_t (the grid's smallest SSE) from the emulator.  The veto lets the history in where the
filter's own evidence says Z(H) / Z(U) > 1/3: on the grid that ratio, with particles v5.8's form of it, lam > 1/3 (summarize_v58.veto_choice); the choice of n = 6 stays.
MODE0 has no segments: free and free-q alone run there.

SEGMENTS: the true ones (known), or those that begin with a paper method's alarms (detected): the filters are told of a new segment at the batch where the alarm was raised,
nothing earlier is touched, and a segment shorter than the window of six leaves no entrance (v5.17's rule).  The first segment begins with the stream; an alarm at batch 0 is
the start itself.  The estimates are scored against the TRUE visits, whatever the segments.
Ac.  Grid and particles lie in [1, 30], so its clipping changes no number: Ac = A for all of these (same_grid checks the points and the box)."""
from __future__ import annotations

import math
import time
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import summarize_v58 as S8
from tools.recall_grid import arms as A
from tools.recall_grid import exact as E
from tools.recall_nine import networks as N
from tools.recall_refit import filters as F
from tools.recall_refit import scores as SC

from . import emulators as EM
from . import particles as PF
from .emulators import fail

FILTERS = {"particles": "", "grid": " grid"}             # {filter: what its laws are called after "flat" and "veto"}
LAWS = ("flat", "veto", "constant", "flat grid", "veto grid")
FREE = ("free", "free-q", "free grid", "free-q grid")
STEPS = (0.05, None, 2.0)                                # minutes per batch; None: the model's own, 0.4833
MEAN = F.STATS.index("mean")


class Constant:
    """An arm of recall_grid.arms.run (module text)."""

    def __init__(self, sh: F.Shared, name: str):
        self.sh, self.g, self.L = sh, A.grid_of(sh.prob, F.POINTS), sh.L[name]

    def query(self, tau: int, n: int, sel, fresh: bool) -> dict:
        self.a = (self.g.U if n == 1 else self.a) + self.L[int(tau) + n - 1]
        return dict(flat=self.sh.minutes(E.stats(self.g, self.a)))

    def close(self, tau: int, end: int) -> None:
        pass


def same_grid() -> None:
    e, prob = EM.D.emulator(), A.C.context().prob
    x = A.grid_of(prob, F.POINTS).x
    if len(x) != 1201 or not all(np.array_equal(EM.clip_s(v, e.theta_mu, e.theta_sd), np.ravel(v)) for v in (x, prob.lo, prob.hi)):
        fail("the grid is not inside [1, 30] min, so Ac is not A on it")


def segments_from(alarms: Sequence[int], batches: int) -> list:
    """[(first batch, length)] of the segments that begin with the stream and with every alarm (module text)."""
    at = sorted({0, *map(int, alarms)})
    if at[-1] >= batches or at[0] < 0:
        fail("an alarm outside the stream")
    return [(a, b - a) for a, b in zip(at, [*at[1:], batches])]


def weights(z) -> np.ndarray:
    """[filters, batches]: the weights of the filters after every batch from their log one-step evidences z [filters, batches] (module text)."""
    a = np.cumsum(np.asarray(z, float), 1)
    w = np.exp(a - a.max(0))
    return w / w.sum(0)


class Ours:
    """Our filters on one stream under several emulators; what does not depend on the segments is computed once.  v: streams.seen; emu: recall_nine's Emulators; seconds: per
    (emulator, filter), of all runs."""

    def __init__(self, v, emu: N.Emulators, freeze: Optional[dict] = None):
        if v.real and emu.refitted and not F.frozen_in(freeze, emu):
            fail("no network of E meets the plant's responses without the freeze record of the study it comes from")
        same_grid()
        self.v, self.names, self.sh = v, emu.names, F.Shared(v.batches, emu)
        self.sh.arrive(len(v.batches) - 1)               # a filter reads a batch only when it has come; this changes no number (tested)
        self.nets, self.seconds = {EM.A: None, **EM.ensembles(list(emu.networks.values()))}, {}

    @property
    def s2(self) -> Dict[str, list]:
        return {k: [float(x) for x in s] for k, s in self.sh.s2.items()}

    def whole(self, k: str, q: Optional[float]) -> tuple:
        """The grid's filter without boundaries: (means [batches] in minutes, log one-step evidences [batches])."""
        g, sh = A.grid_of(self.sh.prob, F.POINTS), self.sh
        dyn = A.G.Dynamics(g, sh.lik.q[0] if q is None else q / sh.prob.err_scale, sh.lik.h)
        a, mean, z = g.U, [], []
        for t in range(len(self.v.batches)):
            a = (dyn.predict(a) if t else a) + sh.L[k][t]
            z.append(float(A.G.log_z(a)))
            a = a - z[-1]                                # a law again: the next evidence is one step's
            mean.append(sh.minutes(E.stats(g, a))[0])
        return mean, z

    def free(self, only: Optional[Sequence[str]] = None, repetition: Optional[int] = None, grid: bool = True) -> Dict[str, dict]:
        """{emulator: {law of FREE: posterior means [batches], minutes; "weights", "weights grid": [filters, batches]}}; grid: with the grid's."""
        v, sh, out = self.v, self.sh, {}
        stream = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition)
        for k in self.names if only is None else only:
            out[k] = {}
            for how, tail in FILTERS.items() if grid else [("particles", "")]:
                runs, sec = [], []
                for i, q in enumerate(STEPS):
                    t0 = time.perf_counter()
                    p = PF.Whole(sh, k, self.nets[k], stream, len(v.batches), i, q) if how == "particles" else None
                    runs.append((p.mean, p.z) if p else self.whole(k, q))
                    sec.append(time.perf_counter() - t0)
                m, z = (np.array(x) for x in zip(*runs))
                w = weights(z)
                out[k].update({f"free{tail}": m[STEPS.index(None)].tolist(), f"free-q{tail}": (w * m).sum(0).tolist(), f"weights{tail}": w.tolist()})
                for law, s in ((f"free{tail}", sec[STEPS.index(None)]), (f"free-q{tail}", sum(sec))):
                    self.seconds[k, law] = self.seconds.get((k, law), 0.0) + s
            if not all(np.isfinite(x).all() for x in out[k].values()):
                fail(f"{k}: an estimate without boundaries is not finite")
        return out

    def run(self, segments, constant: bool, only: Optional[Sequence[str]] = None, repetition: Optional[int] = None) -> Dict[str, dict]:
        """{emulator: {law: posterior means [batches], minutes}, with "fired": where the rule fired, "used", "used grid": where the veto let the history in}.  only: these
        emulators.  repetition: particles.key, None = the stream's own."""
        v, names = self.v, self.names if only is None else list(only)
        stream, arms = PF.key(v.part, v.seed, v.split, v.repetition if repetition is None else repetition), {}
        for k in names:
            arms.update({(k, "particles"): PF.Arm(self.sh, k, self.nets[k], stream), (k, "grid"): F.Arm(self.sh, k, v.theta)})
            if constant:
                arms[k, "constant"] = Constant(self.sh, k)
        rows, sec = A.run(self.sh, segments, arms)
        for a in arms:
            self.seconds[a] = self.seconds.get(a, 0.0) + sum(sec["query"][a]) + sum(sec["close"][a])
        if [r["t"] for r in rows] != list(range(len(v.batches))):
            fail("the segments do not cover the stream")
        fired, n, seg = np.array([r["sel"] is not None for r in rows]), np.array([r["n"] for r in rows]), [r["seg"] for r in rows]
        out = {}
        for k in names:
            out[k] = dict(fired=fired.tolist())
            for how, tail in FILTERS.items():
                q = [r["out"][k, how] for r in rows]
                flat, borrow = (np.array([(o[w] or o["flat"])[MEAN] for o in q]) for w in ("flat", "borrow"))
                if how == "grid":
                    use = SC.A16.borrows(n, fired, [-math.inf if o["ev"] is None else o["ev"] for o in q], seg)
                else:
                    use = S8.veto_choice(n, fired, [0.0 if o["ev"] is None else o["ev"] for o in q], seg)
                out[k].update({f"flat{tail}": flat.tolist(), f"veto{tail}": np.where(use, borrow, flat).tolist(), f"used{tail}": use.tolist()})
            if constant:
                out[k]["constant"] = [r["out"][k, "constant"]["flat"][MEAN] for r in rows]
            if not all(np.isfinite(out[k][w]).all() for w in LAWS if w in out[k]):
                fail(f"{k}: an estimate is not finite")
        return out
