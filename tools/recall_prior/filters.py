"""The filter of v5.32 (docs/notes/v532_spec.md, binding), one loop for all arms.  It is v5.30's with one parameter (tools/recall_learn/filters.py: class One) and v5.31's with several
(tools/recall_several/filters.py: class Several), without a forecast; hazard, scales, storing rule, likelihood, samples and random numbers are theirs, so that `reset` and `ours` give the numbers of
`learn m=0` (with equal=False) and `learn`.  Only the law served in a batch differs between arms (laws.Memory).

    PARTICLE  (theta, b, q), log J_b L_b .. L_t, and the probabilities that its regime was born fresh (from U or T) or from state k.  They are a function of theta and of the law served at b, and
              a Metropolis step, whose target has J_b, makes them again
    NEW       fresh part: the guided sample for U L_t, weight h p(q) v (a_0 + b T / U); it costs no call of the simulator for T
              stored part: every atom of every cloud with a_k > 0 moved once by K, weight h p(q) a_k L_t / ATOMS
    BUDGET    with C clouds in its archive every arm tries jump + ATOMS C places for a new regime: for every stored cloud that its law does not draw from, ATOMS more guided ones.
              equal=False leaves these out

grid(): one parameter on 601 points without random numbers, state = mass by (birth, origin, q, theta); births before the current regime's are pooled.  A numerical reference, no arm.
`teller` is laws.Teller for the arm `oracle` and None for the others: nothing else here has seen a truth.  All numbers are in box units."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from tools.recall_grid.arms import grid_of
from tools.recall_learn import filters as F1
from tools.recall_learn.filters import Counts, share
from tools.recall_multi.filters import ATOMS
from tools.recall_multi.jump import UNIFORM, Profile, guided, weighted_draws
from tools.recall_multi.model import Q, Likelihood, move, normalised, systematic
from tools.recall_several import filters as F5
from tools.recall_several.filters import BOX, vectors
from tools.recall_static.filters import LEAST, STEP, Regimes

from .laws import ARMS, Memory                            # noqa: F401
from . import fail

ANCESTORS, METROPOLIS, JUMPED, MEMORY, STORED = 1, 2, 3, 4, 5              # the purposes of a generator that both filters share


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past
    hazard: np.ndarray                                    # [batches], h_t
    stored: list                                          # [batches] of the states in the archive, those that the batch's law could have named
    now: np.ndarray                                       # [batches, columns], after batch t: mass of the births at t, by origin: column 0 fresh, 1 + k from state k
    before: np.ndarray                                    # the same of the births at t - 1
    present: np.ndarray                                   # the same of all births: where the present regime came from
    closures: list                                        # laws.Closure
    changes: int                                          # recorded ones, short regimes too
    clouds: list                                          # means of the archive at the end
    pairs: np.ndarray                                     # log weights of ihmm's concentrations at the end
    seconds: float


class Several:
    """v5.31's likelihood, samples and random numbers."""

    def __init__(self, st, a: F5.Settings, rep: int):
        self.st, self.a, self.T, self.d, self.like = st, a, len(st.X), st.d, Likelihood(st)
        self.gen = lambda t, purpose: np.random.default_rng([F5.TAG, st.d, st.seed, rep, t, purpose])

    def log(self, t: int, x: np.ndarray) -> np.ndarray:
        return self.since(t, t, x)

    def since(self, b: int, t: int, x: np.ndarray) -> np.ndarray:
        """log L_b + .. + log L_t"""
        st, own = self.st, slice(b, t + 1)
        r = st.Y[own].reshape(-1).astype(np.float32)[None] - st.fam.ysim32(st.X[own].reshape(-1, st.X.shape[2]), x)
        return -0.5 * (r * r).astype(np.float64) @ np.repeat(1.0 / st.s2[own], st.X.shape[1])

    def sample(self, t: int, more: int):
        return guided(self.like, t, self.a.jump + more if t else self.a.start, self.gen(t, JUMPED))

    def stepped(self, t: int, x: np.ndarray, q: float, g) -> tuple:
        """(theta, log weight, which ancestor)"""
        return F5.guided_move(self.st, t, x, q, g)

    def proposed(self, x: np.ndarray, cov: np.ndarray, e: np.ndarray) -> np.ndarray:
        return x + STEP / math.sqrt(self.d) * e @ np.linalg.cholesky(cov + LEAST ** 2 * np.eye(self.d)).T


class One:
    """v5.30's: like = recall_static.filters.Plant; key: recall_compare.particles.key."""

    def __init__(self, like, batches: int, key: tuple, a: F1.Settings):
        self.like, self.a, self.T, self.d = like, a, batches, 1
        self.gen = lambda t, purpose: np.random.default_rng([*key, F1.TAG, t, purpose])
        self.moves = {}

    def log(self, t: int, x: np.ndarray) -> np.ndarray:
        return self.like.log(t, x)

    def since(self, b: int, t: int, x: np.ndarray) -> np.ndarray:
        return self.like.since(b, t, x)

    def sample(self, t: int, more: int):
        centre = Profile(self.like, t, np.full((1, 1), BOX / 2), np.ones(1))
        return weighted_draws(self.like, t, centre, UNIFORM["profile"], self.a.jump + more if t else self.a.stay, self.gen(t, JUMPED if t else F1.START))

    def stepped(self, t: int, x: np.ndarray, q: float, g) -> tuple:
        if t not in self.moves:                           # one generator for the steps of a batch, not the ancestors'
            self.moves = {t: self.gen(t, F1.MOVED)}
        return F1.walk(x, q, self.moves[t]), np.zeros(len(x)), np.arange(len(x))

    def proposed(self, x: np.ndarray, cov: np.ndarray, e: np.ndarray) -> np.ndarray:
        return x + STEP * max(math.sqrt(max(cov[0, 0], 0.0)), LEAST) * e


def spreads(w: np.ndarray, th: np.ndarray, born: np.ndarray) -> dict:
    """{birth: covariance of its particles}"""
    out = {}
    for b in np.unique(born):
        v, x = w[born == b], th[born == b]
        if v.sum() > 0:
            v = v / v.sum()
            c = x - v @ x
            out[b] = (c * v[:, None]).T @ c
    return out


def run(world, arm: str, teller=None, equal: bool = True) -> Run:
    """One run over the whole stream.  equal: the same number of tried places for every arm (module text, BUDGET)."""
    if (teller is not None) != (arm == "oracle"):
        fail("the oracle alone is told something")
    began, a, T, d = time.process_time(), world.a, world.T, world.d
    memory, counts, reg, K, columns = Memory(arm), Counts(a), Regimes(a.shortest), len(a.scales), 2 + T // a.shortest
    served, laws, who = [], {}, np.eye(columns)[0]
    mean, lz, hazard, scale, now, before, present = np.zeros((T, d)), np.zeros(T), np.zeros(T), np.zeros((T, K)), *np.zeros((3, T, columns))
    for t in range(T):
        h, p = counts.hazard(t), counts.law()
        J = memory.serve(who, teller(t, memory) if teller else None)
        hazard[t], parts = h, []
        served.append(J)

        def born_now(x: np.ndarray, lw: np.ndarray, l: np.ndarray) -> None:
            """New points with the weights they would have if there were one q: one particle for every q."""
            n, (lj, origin) = len(x), J.density(x, columns)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(n * K, t), np.repeat(np.arange(K), n), np.tile(l + lj, K), np.tile(origin, (K, 1))))

        if t:
            still, g, mass, i, lw, new = k == 0, world.gen(t, ANCESTORS), np.bincount(k, w, K), [], [], []
            cov = spreads(w[still], th[still], born[still])                                             # the constant regimes' own, before the resampling
            for j, n in enumerate(share(mass, a.stay, a.floor)):
                if mass[j] <= 0:
                    continue
                of = np.flatnonzero(k == j)
                at, l = of[systematic(w[of], n, g)], np.zeros(n)
                x = th[at]
                if j:
                    x, l, q = world.stepped(t, x, a.scales[j] * BOX, g)
                    at = at[q]
                i.append(at), lw.append(math.log(mass[j] / n) + l), new.append(x)
            i, lw, th = (np.concatenate(v) for v in (i, lw, new))
            born, past, k, origin = born[i], past[i], k[i], origin[i]
            z = np.flatnonzero(k == 0)
            if len(z) and vectors(th[z]) < a.distinct * len(z):
                g, bz, new, there = world.gen(t, METROPOLIS), born[z], th[z].copy(), np.full(len(z), -np.inf)
                e = g.standard_normal(new.shape)
                for b in np.unique(bz):
                    new[bz == b] = world.proposed(new[bz == b], cov.get(b, np.zeros((d, d))), e[bz == b])
                inside, u, again = ((new >= 0.0) & (new <= BOX)).all(1), np.log(g.random(len(z))), origin[z].copy()
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    lj, again[of] = served[b].density(new[of], columns)
                    there[of] = world.since(b, t - 1, new[of]) + lj
                ok = u < there - past[z]
                th[z[ok]], past[z[ok]], origin[z[ok]] = new[ok], there[ok], again[ok]
            l = world.log(t, th)
            parts.append((th, lw + math.log(1.0 - h) + l, born, k, past + l, origin))
        s = world.sample(t, ATOMS * (len(J.clouds) - len(J.used)) * equal)
        fresh = J.new if not J.broad else J.fresh(s.theta) * BOX ** d
        if J.new + J.broad > 0.0:
            born_now(s.theta, s.logv + np.log(h * fresh), world.log(t, s.theta))
        if J.used:
            x = move(np.concatenate([J.clouds[c].law for c in J.used]), 0.0, BOX, world.gen(t, MEMORY))
            l = world.log(t, x)
            born_now(x, l + np.log(h * np.repeat(J.each[J.used], ATOMS) / ATOMS), l)
        th, lw, born, k, past, origin = (np.concatenate(v) for v in zip(*parts))
        w, lz[t] = normalised(lw)
        mean[t], scale[t], laws[t], present[t] = w @ th, np.bincount(k, w, K), (th, w), w @ origin
        who = present[t]
        now[t], before[t] = w[born == t] @ origin[born == t], w[born == t - 1] @ origin[born == t - 1]
        first, end = reg.start, reg.closed(t, np.bincount(born, w, t + 1))
        counts.n += reg.start != first
        if end is not None:
            counts.c = counts.c + scale[end]
            x, v = laws[end]
            x = x[systematic(v, ATOMS, world.gen(t, STORED))]
            memory.close(t, first, end, x.mean(0), np.cov(x.T).reshape(d, d), x)
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b]                                  # no closed regime needs it any more
    return Run(mean, lz, hazard, [[c.state for c in J.clouds] for J in served], now, before, present, memory.closures, counts.n, [c.mean for c in memory.clouds], memory.states.logs, time.process_time() - began)


def grid(sh, name: str, batches: int, arm: str, teller=None, a: F1.Settings = F1.Settings(), points: int = F1.POINTS) -> Run:
    """The same model with one parameter on a grid (module text).  sh: recall_refit.filters.Shared."""
    if (teller is not None) != (arm == "oracle"):
        fail("the oracle alone is told something")
    began, T, g, skip = time.process_time(), batches, grid_of(sh.prob, points), 1200 // (points - 1)
    lo, span, U, K, columns = float(sh.prob.lo[0]), float(sh.prob.hi[0] - sh.prob.lo[0]), np.exp(g.U), len(a.scales), 2 + T // a.shortest
    x = (g.x - lo) / span * BOX
    memory, counts, reg, stored = Memory(arm), Counts(a), Regimes(a.shortest), []
    W, born, origin, laws, who = np.zeros((0, K, points)), np.zeros(0, int), np.zeros(0, int), {}, np.eye(columns)[0]
    mean, lz, hazard, scale, now, before, present = np.zeros((T, 1)), np.zeros(T), np.zeros(T), np.zeros((T, K)), *np.zeros((3, T, columns))
    for t in range(T):
        h, p, J = counts.hazard(t), counts.law(), memory.serve(who, teller(t, memory) if teller else None)
        hazard[t], fresh = h, J.new * U
        stored.append([c.state for c in J.clouds])
        if J.broad:
            v = J.T.density(x[:, None]) * U
            fresh = fresh + J.broad * v / v.sum()
        for j in range(1, K if t else 0):
            W[:, j] = W[:, j] @ g.kernel(a.scales[j] * span)
        new = np.array([fresh, *(J.each[c] * J.clouds[c].law for c in J.used)])
        W = np.concatenate([W * (1.0 - h), h * p[None, :, None] * new[:, None, :]])
        born, origin = np.concatenate([born, np.full(len(new), t)]), np.concatenate([origin, [0, *(1 + J.clouds[c].state for c in J.used)]])
        l = np.asarray(sh.L[name][t], float).ravel()[::skip]
        W *= np.exp(l - l.max())
        z = W.sum()
        W /= z
        mass = W.sum((1, 2))
        lz[t], laws[t], scale[t], present[t] = np.log(z) + l.max(), W.sum((0, 1)), W.sum((0, 2)), np.bincount(origin, mass, columns)
        who = present[t]
        mean[t] = laws[t] @ x
        now[t], before[t] = (np.bincount(origin[born == b], mass[born == b], columns) for b in (t, t - 1))
        first, end = reg.start, reg.closed(t, np.bincount(born, mass, t + 1))
        if reg.start != first:
            counts.n += 1
            old = born < reg.start                       # the older births, pooled by origin
            of = np.unique(origin[old])
            W = np.concatenate([np.array([W[old & (origin == o)].sum(0) for o in of]), W[~old]])
            born, origin = np.concatenate([np.full(len(of), reg.start), born[~old]]), np.concatenate([of, origin[~old]])
        if end is not None:
            counts.c = counts.c + scale[end]
            m = laws[end] @ x
            memory.close(t, first, end, np.array([m]), np.array([[laws[end] @ (x - m) ** 2]]), laws[end] @ g.kernel(Q * span))
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b]
    return Run(mean, lz, hazard, stored, now, before, present, memory.closures, counts.n, [c.mean for c in memory.clouds], memory.states.logs, time.process_time() - began)
