"""The filter of v5.28 (docs/notes/v528_spec.md, binding): theta is constant inside a regime, a change comes with probability h per batch, and the law of the new theta remembers
closed regimes.  Nobody is told a change point.

    MODEL     before batch t the regime goes on with probability 1 - h, theta unchanged; otherwise theta ~ J_t = (1 - m) U + m mean_k S_k, S_k = the stored cloud k moved once by
              v5.24's kernel K (sd 0.4833 min, truncated to the box).  m = 0 while nothing is stored.  Batch likelihood and noise scale are v5.22's
    PARTICLE  (theta, b): b = the batch its regime began with.  Target after batch t: J_b(theta) L_b(theta) .. L_t(theta), times the hazard's weight of b
    BATCH     1. stay: systematic ancestors from the weights; if fewer than half of them (DISTINCT) have a theta of their own, one Metropolis step for each that leaves
                 J_b L_b .. L_{t-1} as it is: it repairs the copies that resampling makes, which the old filter's random walk did by changing the model; weights (1 - h) L_t / N
              2. new regime, uniform part: v5.24's guided sample for U L_t (Profile on 128 cells + 5 % uniform), weights h (1 - m) v
              3. new regime, memory part: every atom of every cloud moved once by K, weights h m L_t / (clouds x atoms)
              the sum of all weights estimates the batch's evidence: an approximate pseudo-evidence, since proposal scales and clouds come from the particles
    STORE     the current regime began with batch a.  When the particles with b > a hold more than half of the mass, the new regime begins with the b > a of most mass; the closed one,
              if it has SHORTEST batches or more, leaves the filter's posterior after its last batch as 256 atoms, which serve from the NEXT batch on.  v5.24's `store`: a new cloud
              takes the place of those with a mean within 0.15 box units (1.45 min), at most 24

FROM tools/recall_multi, BY IMPORT: Profile, weighted_draws, UNIFORM (jump.py); move, systematic, stratified's use inside, normalised (model.py); store, ATOMS, TAKES, M_PRIOR
(filters.py).  All of it works in v5.24's box units, 3 for the whole range of theta, so 0.05 is 0.4833 min.  What v5.24's `run` does otherwise, and why it is not called: theta walks by
K in every batch (Q is a constant of its model) and the store asks for a jump inside ONE batch, which four rows seldom show.  In one dimension the profile does not depend on
v5.24's search for modes, so that search is left out: the same proposal density.

grid(): the same model on 1,201 points without random numbers, state = mass by (b, theta point).  A numerical reference, no arm.
Neither gets a truth, a level, a boundary or a later batch: they read the batches one after the other."""
from __future__ import annotations

import math
from typing import NamedTuple, Optional

import numpy as np
from scipy.special import logsumexp, ndtr

from tools.recall_compare import particles as PF
from tools.recall_grid import arms as A
from tools.recall_multi.filters import ATOMS, CLOUDS, M_PRIOR, SAME_REGIME, TAKES, store
from tools.recall_multi.jump import UNIFORM, Profile, weighted_draws
from tools.recall_multi.model import Q, move, normalised, systematic

BOX = 3.0                                                 # v5.24's units: the range of theta
H, SHORTEST = 0.05, 4                                     # hazard per batch; batches of the shortest regime that is stored
STAY, JUMP, DISTINCT = 1024, 512, 0.5                     # stay particles, points of a jump sample, share of different thetas below which the stay particles are moved
TAG = 528
STEP, LEAST = 2.38, 1e-3                                  # of a Metropolis proposal: factor on the regime's own sd (one parameter), and its smallest sd in box units
START, ANCESTORS, METROPOLIS, JUMPED, MEMORY, STORED = range(6)          # purposes of a generator


class Settings(NamedTuple):
    memory: float = M_PRIOR                               # m; 0: nothing is remembered
    h: float = H
    stay: int = STAY
    jump: int = JUMP
    distinct: float = DISTINCT
    shortest: int = SHORTEST


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches], minutes, after the batch
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past (module text)
    stored: list                                          # [(batch that stored, first batch of the closed regime, first batch of the new one)]
    clouds: list                                          # mean of every cloud at the end, minutes
    accepted: float                                       # share of the Metropolis steps


class Plant:
    """The batches of recall_refit.filters.Shared under one emulator, in the form that v5.24's jump sample asks for.  theta in box units, [M, 1]."""

    def __init__(self, sh, name: str, net):
        self.pf = PF.Filter(sh, name, net, (0,))           # v5.22's likelihood; its particles are not used
        self.sh, self.d, self.lo, self.hi, self.log_volume = sh, 1, np.zeros(1), np.full(1, BOX), math.log(BOX)
        self.a, self.b = float(sh.prob.lo[0]), float(sh.prob.hi[0] - sh.prob.lo[0]) / BOX

    def own(self, th: np.ndarray) -> np.ndarray:
        """Box units -> the emulators' standardised theta, inside the box to the last bit."""
        return np.clip(self.a + self.b * th, self.sh.prob.lo, self.sh.prob.hi)

    def minutes(self, th):
        return self.sh.prob.err_zero + self.sh.prob.err_scale * (self.a + self.b * np.asarray(th))

    def log(self, t: int, th: np.ndarray) -> np.ndarray:
        return self.pf.loglik(t, self.own(th))

    def since(self, b: int, t: int, th: np.ndarray) -> np.ndarray:
        """log L_b + .. + log L_t."""
        xy = [self.sh.xy[s] for s in range(b, t + 1)]
        r = np.concatenate([y for _, y in xy])[None, :] - self.pf.curves(np.concatenate([x for x, _ in xy]), self.own(th))
        return -0.5 * (r * r) @ np.repeat([1.0 / self.pf.s2[s] for s in range(b, t + 1)], [len(y) for _, y in xy])

    def profiles(self, t: int, centres: np.ndarray, cells: int) -> np.ndarray:
        l = self.log(t, (BOX * (np.arange(cells) + 0.5) / cells)[:, None])
        return np.broadcast_to(l, (len(centres), 1, cells))


def log_jump(th: np.ndarray, clouds: list, m: float) -> np.ndarray:
    """log density of J in box units at th [M, 1] (module text)."""
    if not clouds or m == 0.0:
        return np.full(len(th), -math.log(BOX))
    q, atoms = Q * BOX, np.concatenate(clouds)[:, 0]
    z = (th - atoms[None, :]) / q
    k = np.exp(-0.5 * z * z) @ (1.0 / (ndtr((BOX - atoms) / q) - ndtr(-atoms / q))) / (len(atoms) * q * math.sqrt(2.0 * math.pi))
    return np.log((1.0 - m) / BOX + m * k)


class Regimes:
    """Which regime is the current one and what the closed ones leave (module text, STORE).  start: its first batch; mass [t + 1]: posterior mass by b after batch t."""

    def __init__(self, shortest: int):
        self.shortest, self.start, self.log = shortest, 0, []

    def closed(self, t: int, mass: np.ndarray) -> Optional[int]:
        """The last batch of a regime that is to be stored now, or None."""
        a = self.start
        if not mass[a + 1:].sum() > TAKES:
            return None
        self.start = a + 1 + int(np.argmax(mass[a + 1:]))
        if self.start - a < self.shortest:
            return None
        self.log.append((t, a, self.start))
        return self.start - 1


def run(like: Plant, batches: int, key: tuple, a: Settings = Settings()) -> Run:
    """One run over the whole stream.  key: of the stream's random numbers (recall_compare.particles.key)."""
    gen = lambda t, purpose: np.random.default_rng([*key, TAG, t, purpose])
    lo, hi, reg, clouds = like.lo, like.hi, Regimes(a.shortest), []
    mean, lz, laws, served, tried, taken = [], [], [], [], 0, 0

    def jump(t: int, n: int, purpose: int):
        s = weighted_draws(like, t, Profile(like, t, np.full((1, 1), BOX / 2), np.ones(1)), UNIFORM["profile"], n, gen(t, purpose))
        return s.theta, s.logv

    for t in range(batches):
        m = a.memory if clouds else 0.0
        served.append(clouds)
        if t == 0:
            new, v = jump(t, a.stay, START)
            parts = [(new, v, np.zeros(len(new), int))]
        else:
            i, sd = systematic(w, a.stay, gen(t, ANCESTORS)), np.zeros(t)
            for b in np.unique(born):                    # the regimes' own spread before the resampling
                p = w[born == b]
                if p.sum() > 0:
                    x = th[born == b, 0]
                    sd[b] = math.sqrt(max(float(p @ (x - p @ x / p.sum()) ** 2) / p.sum(), 0.0))
            th, born, past, g = th[i], born[i], past[i], gen(t, METROPOLIS)
            if len(np.unique(th)) < a.distinct * a.stay:
                new = th + STEP * np.maximum(sd[born], LEAST)[:, None] * g.standard_normal(th.shape)
                u, inside = np.log(g.random(len(th))), ((new >= lo) & (new <= hi))[:, 0]
                there = np.full(len(th), -np.inf)
                for b in np.unique(born[inside]):
                    k = np.flatnonzero(inside & (born == b))
                    there[k] = like.since(b, t - 1, new[k]) + log_jump(new[k], served[b], a.memory)
                ok = u < there - past
                th, past, tried, taken = np.where(ok[:, None], new, th), np.where(ok, there, past), tried + len(ok), taken + int(ok.sum())
            parts = [(th, like.log(t, th) + math.log((1.0 - a.h) / a.stay), born)]
            new, v = jump(t, a.jump, JUMPED)
            parts.append((new, v + math.log(a.h * (1.0 - m)), np.full(len(new), t)))
            if m:
                old = move(np.concatenate(clouds), lo, hi, gen(t, MEMORY))
                parts.append((old, like.log(t, old) + math.log(a.h * m / len(old)), np.full(len(old), t)))
        n = len(parts[0][0]) if t else 0
        th, lw, born = (np.concatenate(v) for v in zip(*parts))
        w, z = normalised(lw)
        fresh = like.log(t, th[n:]) + log_jump(th[n:], clouds, m)
        past = np.concatenate([past + like.log(t, th[:n]), fresh]) if t else fresh          # log of J_b L_b .. L_t: the target of the next Metropolis step
        mean.append(float(like.minutes(w @ th[:, 0])))
        lz.append(z)
        laws.append((th, w))
        end = reg.closed(t, np.bincount(born, w, t + 1))
        if end is not None and a.memory:
            x, p = laws[end]
            clouds = store(clouds, x[systematic(p, ATOMS, gen(t, STORED))])
        for s in range(reg.start - 1 if reg.start else 0):
            laws[s] = None                               # no closed regime needs it any more
    return Run(np.array(mean), np.array(lz), reg.log, [float(like.minutes(c.mean())) for c in clouds], taken / max(tried, 1))


def grid(sh, name: str, batches: int, a: Settings = Settings(), points: int = 1201) -> Run:
    """The same model on the grid (module text)."""
    g, L, reg, clouds = A.grid_of(sh.prob, points), sh.L[name], Regimes(a.shortest), []
    unit = float(sh.prob.hi[0] - sh.prob.lo[0]) / BOX
    W, mean, lz, laws = np.full((batches, len(g.x)), -np.inf), [], [], []
    minutes = lambda x: float(sh.prob.err_zero + sh.prob.err_scale * x)
    for t in range(batches):
        J = g.U
        if clouds and a.memory:
            J = np.logaddexp(math.log1p(-a.memory) + g.U, math.log(a.memory / len(clouds)) + logsumexp([s for _, s in clouds], axis=0))
        if t:
            W[:t] += math.log1p(-a.h)
        W[t] = J + (math.log(a.h) if t else 0.0)
        W[:t + 1] += L[t]
        lz.append(float(logsumexp(W[:t + 1])))
        W[:t + 1] -= lz[-1]
        laws.append(logsumexp(W[:t + 1], axis=0))
        mean.append(minutes(np.exp(laws[-1]) @ g.x))
        end = reg.closed(t, np.exp(logsumexp(W[:t + 1], axis=1)))
        if end is not None and a.memory:
            at = float(np.exp(laws[end]) @ g.x)
            clouds = ([c for c in clouds if abs(c[0] - at) > SAME_REGIME * unit] + [(at, g.disperse(laws[end], Q * BOX * unit))])[-CLOUDS:]
    return Run(np.array(mean), np.array(lz), reg.log, [minutes(x) for x, _ in clouds], math.nan)
