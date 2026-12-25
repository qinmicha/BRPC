"""Our particle filter of v5.22 (docs/notes/v522_spec.md with its amendments of 2026-12-24, binding): the filter of the arms flat, veto, free and free-q.

THE MODEL is the one of v5.17 to v5.21 and of the grid: theta_s | theta_{s-1} ~ T(theta_{s-1}, .) = (1 - h) N(theta_{s-1}, q^2) truncated to the box + h U(box), the batch
likelihoods L_s with the adaptive noise of the emulator under test, the smoothed laws of the closed segments, the prior 0.25 U + 0.75 history of a segment.

WHAT IS DRAWN OTHERWISE.  A step has 1,024 particles.  Ancestors: systematic, from the normalised weights W.  Then a fixed share p = 0.25 of the particles, a random subset of
K = 256, is redrawn from U(box), one in each of K equal strata, handed out in random order; the others take the Gaussian step.  So theta_i has the law
T_p = (1 - p) N + p U instead of T, and carries the importance weight dT/dT_p of the component it was drawn from:

    v_i = h / p if it was redrawn, (1 - h) / (1 - p) otherwise                 (K = M p, so the v_i add up to M)
    evidence of batch s   (1/M) sum_i v_i L_s(theta_i)                         unbiased: E[(1/M) sum_i v_i f(theta_i) | past] = sum_j W_j (T f)(theta_j)
    weights               W_i proportional to v_i L_s(theta_i)
    smoother              FFBSm with these W and the density of T, h and not p: the proposal is gone once the weights hold it

The weight is that of the component and not T(theta_i)/T_p(theta_i) of the point: both are exact, the first needs no density.  With p = h every v_i is 1 and all of it, draw for
draw, is v5.17's particle arm with its scheme "redraws" (K = floor(M p + V), V uniform: 256 whatever V is for p = 0.25, M = 1,024).
Why: h M = 20 redrawn particles leave none near most new levels; 256 strata of 29 min are 0.11 min wide.  In several dimensions this does not work and is not meant to.

THE REST is v5.17's arm (recall_grid.arms.ParticleArm), unchanged: start and draw from a borrowed prior; at n = 1 .. 6 both filters are replayed from their priors with the
generator (seed, stream number, batch, 712), afterwards they go on; the evidence of the veto lam = Z(R) / (Z(R) + Z(U)), kept from n = 6 on.
WITHOUT BOUNDARIES (Whole): one filter from U(box) at the stream's first batch to its last batch, never replayed, no history; its step sd q may be another than the model's.
RANDOM NUMBERS (key): one pair (seed, stream number) per stream and repetition, the same for all emulators, for true, detected and no boundaries.  The repetition is the particle
seed 0-9 on PAPER and MODE0, where a run of ours belongs to the paper's methods' run of the same particle seed, and 0 on every redraw.  The replays use (*key, batch, 712), Whole
(*key, 522, number of the filter).
THE EMULATOR: evaluated at the particles, never between grid points; E through emulators.Ensemble, whose numbers are recall_nine.networks.Emulators.at's bit for bit.  The particles
stay in [1, 30] min, so Ac = A here too."""
from __future__ import annotations

import math
from typing import Optional

import numpy as np

from calib.recall import borrow_rules as BR
from calib.recall import dim_screen as D
from tools.recall_explore import core
from tools.recall_grid import arms as A
from tools.recall_grid import particles as P

from .emulators import fail

M, SHARE = 1024, 0.25                                    # particles of the history and of the query filters; the share p that is redrawn
TAG = 522


def key(part: str, seed: Optional[int], split: Optional[int], repetition: int = 0) -> tuple:
    """(seed, stream number) of a stream's generators in one repetition (module text)."""
    return int(seed or 0), core.sid_of("v522", int(seed or 0), f"{part} {split} particles {repetition}")


class Filter(P.Filter):
    """History filter, smoother and transition (module text).  sh: recall_refit.filters.Shared with every batch arrived; name, net: the emulator (net None: A).
    q: the step sd in minutes, None = the model's."""

    def __init__(self, sh, name: str, net, seed, particles: int = M, share: float = SHARE, q: Optional[float] = None):
        super().__init__(sh.prob, sh.S, particles, "redraws", seed, data=[])
        if q is not None:
            self.q = np.full(1, q / sh.prob.err_scale)
        if (net is None) != (name == "A") or (net is not None and net.name != name) or not self.h <= share < 1:
            fail(f"{name}: not that emulator, or no share")
        self.sh, self.net, self.s2, self.p = sh, net, sh.s2[name], float(share)
        self.v = np.log((1.0 - self.h) / (1.0 - self.p)), np.log(self.h / self.p)          # of a particle that moved, of one that was redrawn

    def curves(self, x: np.ndarray, th: np.ndarray) -> np.ndarray:
        """The emulator at the inputs x [N, 5] and the particles th [M, 1], standardised: [M, N]."""
        if self.net is None:
            return self.prob.ysim(x, th)
        return self.net.predict_y_s_from_Xfull_s(np.column_stack([np.tile(x, (len(th), 1)), np.repeat(th[:, 0], len(x))])).reshape(len(th), len(x))

    def loglik(self, t: int, th: np.ndarray) -> np.ndarray:
        x, y = self.sh.xy[t]
        r = y[None, :] - self.curves(x, th)
        return -0.5 * (r * r).sum(1) / self.s2[t]

    def step(self, th: np.ndarray, w: np.ndarray, rng) -> tuple:
        """Ancestors and one transition: (particles, log v)."""
        th = th[self.ancestors(w, rng)]
        n, lo, hi, q = len(th), self.lo[None, :], self.hi[None, :], self.q[None, :]
        u = rng.random((n, 1))                           # the order of the draws is v5.17's
        k = int(math.floor(n * self.p + rng.random()))
        who, at = rng.permutation(n)[:k], (np.arange(k) + rng.random(k)) / max(k, 1)
        a, b = P.ndtr((lo - th) / q), P.ndtr((hi - th) / q)
        new, v = np.clip(th + q * P.ndtri(a + u * (b - a)), lo, hi), np.full(n, self.v[0])
        new[who], v[who] = lo + (hi - lo) * at[:, None], self.v[1]
        self.redrawn = np.sort(who)
        return new, v

    def move(self, *_):
        fail("a transition without its weights")

    def close_segment(self, s: int, e: int) -> None:
        """Filters and smooths the closed segment s .. e: smo[t] = (particles, weights)."""
        th = self._start(self.rng, self.M)
        F = [(th, D.norm_w(self.loglik(s, th)))]
        for b in range(s + 1, e + 1):
            th, v = self.step(*F[-1], self.rng)
            F.append((th, D.norm_w(self.loglik(b, th) + v)))
        self.smo[e] = F[-1]
        for b in range(e - 1, s - 1, -1):
            (th, w), ws = F[b - s], self.smo[b + 1][1]
            T = self._transition(th, F[b + 1 - s][0])    # of the model: h, not p
            ws = w * (T @ (ws / (w @ T)))
            self.smo[b] = th, ws / ws.sum()


class Run(P.Run):
    """One query filter: v5.17's with the weighted transition."""

    def next(self, s: int) -> "Run":
        self.th, v = self.pf.step(self.th, self.w, self.rng)
        self.redrawn = self.pf.redrawn
        ll = self.pf.loglik(s, self.th) + v
        self.steps.append((BR.log_value(ll),))
        self.w = D.norm_w(ll)
        return self


class Whole:
    """One filter over a whole stream (module text).  number: which of the arm's filters.  mean [batches] in minutes; z [batches]: the log one-step evidence of every batch,
    log (1/M) sum_i v_i L_s(theta_i), the first one from the prior."""

    def __init__(self, sh, name: str, net, stream: tuple, batches: int, number: int, q: Optional[float] = None, particles: int = M, share: float = SHARE):
        pf, self.mean = Filter(sh, name, net, (*stream, TAG, number), particles, share, q), []
        run = Run(pf, [*stream, TAG, number]).first(0, None, A.W)
        for t in range(batches):
            if t:
                run.next(t)
            self.mean.append(sh.minutes(run.stats())[0])
        self.z = [z for z, in run.steps]


class Arm(A.ParticleArm):
    """An arm of recall_grid.arms.run (module text)."""

    def __init__(self, sh, name: str, net, stream: tuple, particles: int = M, share: float = SHARE):
        self.sh, self.once, self.key = sh, False, stream
        self.pf = Filter(sh, name, net, (stream[0], D.TAG, stream[1], int(particles)), particles, share)

    def replay(self, tau: int, t: int, sel) -> Run:
        return Run(self.pf, [*self.key, t, D.T_FILTER]).upto(int(tau), t, sel, A.W)
