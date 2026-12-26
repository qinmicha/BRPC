"""The filter of v5.30 (docs/notes/v530_spec.md, binding): v5.28's (tools/recall_static/filters.py) with two of its constants learned.  Nobody is told a change point or whether theta drifts.

    MODEL     every regime has a scale of movement q from SCALES, shares of the range of theta.  Inside a regime theta_t ~ N(theta_{t-1}, q^2) truncated to the box; q = 0: theta is constant.
              A regime begins at batch 0 for certain, and before batch t >= 1 with probability h_t; then theta ~ J_t = (1 - m) U + m mean_k S_k, v5.28's, and q ~ p_t, independent of theta
    COUNTS    h_t = (1 + n_t) / (20 + t - 1), n_t = the changes recorded before batch t, short regimes too.  p_t(q) = (a_q + c_q) / (1 + sum c), a = 1/2 for q = 0, the other half shared
              equally.  When a closed regime is long enough to be stored, c_q grows by the posterior mass of q after its last batch, over ALL births (Counts).  They are plug-in statistics of
              the filter, empirical pseudo-counts, not of a particle: no exact posterior of a hierarchical model
    PARTICLE  (theta, b, q): b = the batch its regime began with
    BATCH     1. stay: class q gets N_q of the a.stay particles, at least a.floor (share), by systematic ancestors inside the class; weights (1 - h_t) W_q L_t / N_q, W_q = mass of the class.
                 q > 0: one draw from the truncated normal.  q = 0: v5.28's Metropolis step, when fewer than half of the class have a theta of their own; its target is
                 J_b L_b .. L_{t-1}, J_b as it was at batch b (the mixture's density: whether a particle came from U or from a cloud need not be known)
              2. new regime, uniform part: v5.24's guided sample, weights h_t (1 - m) p_t(q) v_j
              3. new regime, memory part: every atom of the C clouds moved once by v5.24's kernel, weights h_t m p_t(q) L_t / (256 C)
              A point of 2 or 3 is there once for every q: its first likelihood does not depend on q, so this costs no call of the simulator
    STORE     v5.28's Regimes and store, unchanged

grid(): the same model on 601 points without random numbers, state = mass by (b, q, theta).  Births up to the current regime's are pooled, which changes no number: nothing asks for them one
by one, and the transition is linear.  Nothing is pruned.  A numerical reference, no arm.
Neither gets a truth, a level, a boundary or a later batch."""
from __future__ import annotations

import math
from typing import NamedTuple, Optional

import numpy as np
from scipy.special import ndtr, ndtri

from tools.recall_grid import arms as A
from tools.recall_multi.filters import ATOMS, CLOUDS, M_PRIOR, SAME_REGIME, store
from tools.recall_multi.jump import UNIFORM, Profile, weighted_draws
from tools.recall_multi.model import Q, move, normalised, systematic
from tools.recall_static.filters import ANCESTORS, BOX, DISTINCT, JUMP, JUMPED, LEAST, MEMORY, METROPOLIS, SHORTEST, START, STAY, STEP, STORED, Plant, Regimes, log_jump

SCALES = (0.0, *(1.0 / 2 ** j for j in range(8, 2, -1)))  # q as shares of the range, 29 min
FIRST, ONE = 20.0, 1.0                                    # h_1 = ONE / FIRST: the mean of a Beta(1, 19)
CONSTANT = 0.5                                            # a of q = 0
FLOOR = 64                                                # fewest stay particles of a class
POINTS = 601
TAG, MOVED = 530, 6                                       # of the generators; the purpose after v5.28's six


class Settings(NamedTuple):
    scales: tuple = SCALES
    memory: float = M_PRIOR                               # m; 0: nothing is remembered
    hazard: Optional[float] = None                        # None: learned
    stay: int = STAY
    jump: int = JUMP
    floor: int = FLOOR
    distinct: float = DISTINCT
    shortest: int = SHORTEST


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches], minutes, after the batch
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past
    changes: list                                         # [(batch that recorded it, first batch of the closed regime, of the new one)], short regimes too
    stored: list                                          # those of them that left a cloud, or would have with m > 0
    clouds: list                                          # mean of every cloud at the end, minutes
    hazard: np.ndarray                                    # [batches], h_t
    law: np.ndarray                                       # [batches, scales], p_t
    scale: np.ndarray                                     # [batches, scales], posterior of q after the batch
    accepted: float                                       # share of the Metropolis steps


class Counts:
    """h_t and p_t (module text)."""

    def __init__(self, a: Settings):
        if a.scales[0] != 0.0 or min(a.scales[1:], default=1.0) <= 0.0:
            raise ValueError("the first scale is 0, the others are not")
        k = len(a.scales)
        self.fixed, self.prior = a.hazard, np.array([CONSTANT] + [(1.0 - CONSTANT) / (k - 1)] * (k - 1) if k > 1 else [1.0])
        self.n, self.c = 0, np.zeros(k)

    def hazard(self, t: int) -> float:
        if t == 0:
            return 1.0                                    # the first regime begins for certain
        return (ONE + self.n) / (FIRST + t - 1) if self.fixed is None else self.fixed

    def law(self) -> np.ndarray:
        return (self.prior + self.c) / (1.0 + self.c.sum())


def share(mass: np.ndarray, n: int, floor: int) -> np.ndarray:
    """How many of n particles every class gets: `floor`, the rest in proportion to the masses, by largest remainders."""
    out = np.full(len(mass), floor)
    x = mass / mass.sum() * (n - out.sum())
    out += np.floor(x).astype(int)
    out[np.argsort(-(x - np.floor(x)), kind="stable")[:n - out.sum()]] += 1
    return out


def walk(th: np.ndarray, q: float, rng) -> np.ndarray:
    """One draw per particle from N(theta, q^2) truncated to the box; q in box units."""
    a, b = ndtr((0.0 - th) / q), ndtr((BOX - th) / q)
    return np.clip(th + q * ndtri(a + rng.random(th.shape) * (b - a)), 0.0, BOX)


def run(like: Plant, batches: int, key: tuple, a: Settings = Settings()) -> Run:
    """One run over the whole stream.  key: of the stream's random numbers (recall_compare.particles.key)."""
    gen = lambda t, purpose: np.random.default_rng([*key, TAG, t, purpose])
    counts, reg, clouds, K = Counts(a), Regimes(a.shortest), [], len(a.scales)
    mean, lz, laws, served, changes, hazards, ps, scale, tried, taken = [], [], [], [], [], [], [], [], 0, 0

    for t in range(batches):
        h, p, m, parts = counts.hazard(t), counts.law(), a.memory if clouds else 0.0, []
        served.append(clouds)
        hazards.append(h)
        ps.append(p)

        def born_now(x: np.ndarray, lw: np.ndarray, l: np.ndarray) -> None:
            """New points [n, 1] with the weights they would have if there were one q, and their log L_t: one particle for every q."""
            n, first = len(x), l + log_jump(x, clouds, m)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(n * K, t), np.repeat(np.arange(K), n), np.tile(first, K)))

        if t:
            mass, i, lw, g = np.bincount(k, w, K), [], [], gen(t, ANCESTORS)
            for j, n in enumerate(share(mass, a.stay, a.floor)):
                if mass[j] > 0:
                    of = np.flatnonzero(k == j)
                    i.append(of[systematic(w[of], n, g)])
                    lw.append(np.full(n, math.log(mass[j] / n)))
            i, lw, sd = np.concatenate(i), np.concatenate(lw), np.zeros(t)
            for b in np.unique(born[k == 0]):            # the constant regimes' own spread before the resampling
                of = (born == b) & (k == 0)
                v, x = w[of], th[of, 0]
                if v.sum() > 0:
                    sd[b] = math.sqrt(max(float(v @ (x - v @ x / v.sum()) ** 2) / v.sum(), 0.0))
            th, born, past, k, g = th[i], born[i], past[i], k[i], gen(t, MOVED)
            for j in range(1, K):
                th[k == j] = walk(th[k == j], a.scales[j] * BOX, g)
            z, g = np.flatnonzero(k == 0), gen(t, METROPOLIS)
            if len(np.unique(th[z])) < a.distinct * len(z):
                x, bz = th[z], born[z]
                new = x + STEP * np.maximum(sd[bz], LEAST)[:, None] * g.standard_normal(x.shape)
                u, inside, there = np.log(g.random(len(z))), ((new >= 0.0) & (new <= BOX))[:, 0], np.full(len(z), -np.inf)
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    there[of] = like.since(b, t - 1, new[of]) + log_jump(new[of], served[b], a.memory)
                ok = u < there - past[z]
                th[z], past[z] = np.where(ok[:, None], new, x), np.where(ok, there, past[z])
                tried, taken = tried + len(z), taken + int(ok.sum())
            l = like.log(t, th)
            parts.append((th, lw + math.log(1.0 - h) + l, born, k, past + l))
        s = weighted_draws(like, t, Profile(like, t, np.full((1, 1), BOX / 2), np.ones(1)), UNIFORM["profile"], a.jump if t else a.stay, gen(t, JUMPED if t else START))
        born_now(s.theta, s.logv + math.log(h * (1.0 - m)), like.log(t, s.theta))
        if m:
            old = move(np.concatenate(clouds), like.lo, like.hi, gen(t, MEMORY))
            l = like.log(t, old)
            born_now(old, l + math.log(h * m / len(old)), l)
        th, lw, born, k, past = (np.concatenate(v) for v in zip(*parts))
        w, z = normalised(lw)
        mean.append(float(like.minutes(w @ th[:, 0])))
        lz.append(z)
        laws.append((th, w))
        scale.append(np.bincount(k, w, K))
        before = reg.start
        end = reg.closed(t, np.bincount(born, w, t + 1))
        if reg.start != before:
            changes.append((t, before, reg.start))
            counts.n += 1
        if end is not None:
            counts.c = counts.c + scale[end]
            if a.memory:
                x, v = laws[end]
                clouds = store(clouds, x[systematic(v, ATOMS, gen(t, STORED))])
        for b in range(reg.start - 1 if reg.start else 0):
            laws[b] = None                               # no closed regime needs it any more
    return Run(np.array(mean), np.array(lz), changes, reg.log, [float(like.minutes(c.mean())) for c in clouds], np.array(hazards), np.array(ps), np.array(scale), taken / max(tried, 1))


def grid(sh, name: str, batches: int, a: Settings = Settings(), points: int = POINTS) -> Run:
    """The same model on the grid (module text)."""
    g, skip, span = A.grid_of(sh.prob, points), 1200 // (points - 1), float(sh.prob.hi[0] - sh.prob.lo[0])
    counts, reg, clouds, U, K = Counts(a), Regimes(a.shortest), [], np.exp(g.U), len(a.scales)
    W = np.zeros((batches, K, points))
    mean, lz, laws, changes, hazards, ps, scale = [], [], [], [], [], [], []
    minutes = lambda x: float(sh.prob.err_zero + sh.prob.err_scale * x)
    for t in range(batches):
        h, p, J, s = counts.hazard(t), counts.law(), U, reg.start
        if clouds and a.memory:
            J = (1.0 - a.memory) * U + a.memory * np.mean([v for _, v in clouds], 0)
        if t:
            for j in range(1, K):
                W[s:t, j] = W[s:t, j] @ g.kernel(a.scales[j] * span)
            W[s:t] *= 1.0 - h
        W[t] = h * p[:, None] * J
        l = np.asarray(sh.L[name][t], float).ravel()[::skip]
        W[s:t + 1] *= np.exp(l - l.max())
        z = W[s:t + 1].sum()
        W[s:t + 1] /= z
        lz.append(float(np.log(z) + l.max()))
        laws.append(W[s:t + 1].sum((0, 1)))
        scale.append(W[s:t + 1].sum((0, 2)))
        mean.append(minutes(laws[-1] @ g.x))
        hazards.append(h)
        ps.append(p)
        end = reg.closed(t, np.concatenate([np.zeros(s), W[s:t + 1].sum((1, 2))]))
        if reg.start != s:
            changes.append((t, s, reg.start))
            counts.n += 1
            W[reg.start] += W[s:reg.start].sum(0)        # the older births, pooled
        if end is not None:
            counts.c = counts.c + scale[end]
            if a.memory:
                at = float(laws[end] @ g.x)
                clouds = ([c for c in clouds if abs(c[0] - at) > SAME_REGIME * span / BOX] + [(at, laws[end] @ g.kernel(Q * span))])[-CLOUDS:]
    return Run(np.array(mean), np.array(lz), changes, reg.log, [minutes(x) for x, _ in clouds], np.array(hazards), np.array(ps), np.array(scale), math.nan)
