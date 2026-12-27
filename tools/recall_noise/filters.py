"""The filter of v5.36 (docs/notes/v536_spec.md, binding): v5.32's loop (tools/recall_prior/filters.py) with v5.33's tries and with the residual variance as a law of its own.

    NOISE     Given     log L_t = -SSE_t / (2 s_t^2) with s_t^2 given: `rule`, max(0.04, least SSE / rows) of the batch itself; `told`, the generator's number; `running`, this filter's own mean over the
                        batches before t of the SSE that its particles leave (Running)
              Learned   s^2 ~ IG(a, b) cut to s^2 >= floor in every particle, integrated out.  With Z(a, b) = Gamma(a) P(a, b / floor) / b^a, P the regularised incomplete gamma function, a batch of n rows has
                        the density Z(a + n/2, b + SSE/2) / Z(a, b) (2 pi)^-(n/2), and then a += n/2, b += SSE/2
              CHANGE    a regime after one with (a, b) starts with (phi a, phi b), phi = min(1, KEEP / a): b / a stays, the certainty is at most KEEP, worth 2 KEEP rows.  A new particle takes (a, b)
                        from an ancestor drawn from the weights before the batch
    PARTICLE  (theta, b, q), log J_b(theta), the origin of its regime, (a, b) at birth, and S, the SSE since birth (Given: each batch divided by its s_t^2).  Everything about the noise is in these three numbers
    PROPOSALS are v5.31's and need one number for s_t^2: Given's own, or Learned's `plug`.  The weights divide by the density of the proposal and use NOISE, so the plug changes the scatter and not the target
`rule` and `told` give the numbers of v5.35's arms.  Nobody is told a change, a level or a variance, except `told`.  All numbers are in box units."""
from __future__ import annotations

import copy
import math
import time
from dataclasses import replace
from typing import NamedTuple

import numpy as np
from scipy.special import gammainc, gammaincinv, gammaln

from tools.recall_apart.filters import tries
from tools.recall_learn.filters import Counts, share
from tools.recall_multi.filters import ATOMS
from tools.recall_multi.model import move, normalised, systematic
from tools.recall_prior import filters as F2
from tools.recall_prior.laws import Memory
from tools.recall_several.filters import BOX, LARGE, Settings, vectors                  # noqa: F401
from tools.recall_static.filters import Regimes

from . import fail

PRIORS = dict(reset="reset", theta="ours", mix="both")    # this study's arms -> v5.32's laws
NOISES = ("rule", "learned", "running", "told")
SHAPE, KEEP = 1.0, 5.0                                    # a before the first batch, whose b is SHAPE x the known noise variance; the largest a that a new regime starts with
VARIANCE, LOOK = 21, 22                                   # purposes of a generator, beside those of recall_prior.filters
DRAWS, LEVELS = 512, (0.05, 0.5, 0.95)                    # of the variance's law after a batch, for the record


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past; Given leaves out the constant of the normal law
    hazard: np.ndarray                                    # [batches]
    now: np.ndarray                                       # [batches, columns], as in recall_prior.filters.Run
    before: np.ndarray
    present: np.ndarray
    stored: list
    closures: list
    changes: int
    clouds: list
    noise: np.ndarray                                     # [batches, 3], quantiles LEVELS of the residual variance's law after the batch; Given: its s_t^2 three times
    seconds: float


# ------------------------------------------------------------------------------------------------------------ worlds: where SSE and proposals come from
class Several(F2.Several):
    """The streams with d parameters.  s2 is this run's own copy, for the proposals alone."""

    def __init__(self, st, a: Settings, rep: int):
        super().__init__(replace(st, s2=np.array(st.s2, float)), a, rep)
        self.s2, self.rows = self.st.s2, st.X.shape[1]

    def sse(self, b: int, t: int, x: np.ndarray, v: np.ndarray) -> np.ndarray:
        """sum of v_s SSE_s(x) over the batches s = b .. t"""
        st, own = self.st, slice(b, t + 1)
        r = st.Y[own].reshape(-1).astype(np.float32)[None] - st.fam.ysim32(st.X[own].reshape(-1, st.X.shape[2]), x)
        return (r * r).astype(np.float64) @ np.repeat(v[own], self.rows)


class Plant(F2.One):
    """The replay of the real plant: one parameter, an emulator in place of the simulator."""

    def __init__(self, like, batches: int, key: tuple, a, rep: int = 0):
        like = copy.copy(like)
        like.pf = copy.copy(like.pf)
        like.pf.s2 = np.array(like.pf.s2, float)
        super().__init__(like, batches, key if not rep else (*key, rep), a)
        self.s2, sizes = like.pf.s2, {len(like.sh.xy[t][1]) for t in range(batches)}
        if len(sizes) > 1:
            fail("batches of different sizes")
        self.rows = sizes.pop()

    def sse(self, b: int, t: int, x: np.ndarray, v: np.ndarray) -> np.ndarray:
        """`since` is -1/2 sum SSE_s / s2_s"""
        s2, self.like.pf.s2 = self.like.pf.s2, 1.0 / v
        try:
            return -2.0 * self.like.since(b, t, x)
        finally:
            self.like.pf.s2 = s2


# ------------------------------------------------------------------------------------------------------------ the residual variance
class Given:
    """s2 [batches]: one number a batch, fixed before the batch's theta are weighted."""
    draws = False

    def __init__(self, world, floor: float):
        self.world, self.v = world, 1.0 / world.s2

    def start(self, t: int, w, a, b) -> None:
        pass

    def log(self, a, b, n, S):
        """log density of all batches since birth, S = their sum of SSE_s / s_s^2, without the normal law's constant."""
        return -0.5 * S

    def after(self, t: int, w, sse, a, b) -> np.ndarray:
        return np.full(len(LEVELS), 1.0 / self.v[t])


class Running(Given):
    """s_t^2 = (2 SHAPE floor + sum_{s < t} E_s) / (2 SHAPE + rows before t), E_s = mean over the particles after batch s of SSE_s, no less than floor.  With n rows, p of them used up by theta, and a
    right s^2 the mean of E is (n - p) s^2 from the least SSE + p s^2 from the particles' scatter: the degrees of freedom are paid for, and a batch that says nothing about s^2 leaves it as it is."""

    def __init__(self, world, floor: float):
        super().__init__(world, floor)
        self.floor, self.total, self.n = floor, 2.0 * SHAPE * floor, 2.0 * SHAPE

    def start(self, t: int, w, a, b) -> None:
        self.world.s2[t] = max(self.total / self.n, self.floor)
        self.v[t] = 1.0 / self.world.s2[t]

    def after(self, t: int, w, sse, a, b) -> np.ndarray:
        self.total, self.n = self.total + float(w @ sse), self.n + self.world.rows
        return super().after(t, w, sse, a, b)


def log_lower(a, x) -> np.ndarray:
    """log P(a, x), the regularised lower incomplete gamma function, where P itself is too small for a number too: P = x^a e^-x / Gamma(a + 1) (1 + x / (a + 1) + x^2 / ((a + 1) (a + 2)) + ..)."""
    a, x = np.broadcast_arrays(np.asarray(a, float), np.asarray(x, float))
    p = gammainc(a, x)
    low = p < 1e-200                                      # there x is far below a and the series is short
    out = np.log(np.where(low, 1.0, p))
    if low.any():
        c, y = a[low], x[low]
        term, total = np.ones(len(c)), np.ones(len(c))
        for k in range(1, 2000):
            term = term * y / (c + k)
            total = total + term
            if (term < 1e-14 * total).all():
                break
        out[low] = c * np.log(y) - y - gammaln(c + 1.0) + np.log(total)
    return out


class Learned:
    """Module text, NOISE.  rule: least SSE / rows of a batch, used for the plug alone."""
    draws = True

    def __init__(self, world, floor: float, keep: float = KEEP):
        self.world, self.floor, self.keep, self.v, self.rule = world, floor, keep, np.ones(len(world.s2)), world.s2.copy()

    def start(self, t: int, w, a, b) -> None:
        """The plug: mean of the law that a new regime would have after this batch, if it fitted best."""
        n, (shape, ratio) = 0.5 * self.world.rows, (SHAPE, self.floor) if w is None else (min(self.keep, float(w @ a)), 1.0 / float(w @ (a / b)))
        self.world.s2[t] = max((shape * ratio + n * self.rule[t]) / (shape + n), self.floor)

    def log(self, a, b, n, S):
        """log density of n rows since birth with SSE S."""
        z = lambda a, b: gammaln(a) + log_lower(a, b / self.floor) - a * np.log(b)
        return z(a + 0.5 * n, b + 0.5 * S) - z(a, b) - 0.5 * n * math.log(2.0 * math.pi)

    def after(self, t: int, w, sse, a, b) -> np.ndarray:
        g = self.world.gen(t, LOOK)
        i = systematic(w, DRAWS, g)
        a, b, u = a[i], b[i], g.random(DRAWS)
        x, p = b / self.floor, gammainc(a, b / self.floor)
        low = p < 1e-200                                  # all of the law is at the floor
        return np.quantile(np.where(low, self.floor * u ** (-1.0 / np.maximum(a - x, 1.0)), b / gammaincinv(a, np.where(low, 0.5, u * p))), LEVELS)

    def passed(self, a, b) -> tuple:
        """(a, b) of a regime that follows one with (a, b)."""
        phi = np.minimum(1.0, self.keep / a)
        return phi * a, phi * b


LAWS = dict(rule=Given, told=Given, running=Running, learned=Learned)


# ------------------------------------------------------------------------------------------------------------ the filter
def run(world, prior: str, noise: str, floor: float) -> Run:
    """One run over the whole stream.  world.s2: the noise rule's numbers, or the told ones for `told`.  floor: the known noise variance, as in the rule."""
    if prior not in PRIORS or noise not in LAWS:
        fail(f"no arm {prior}, {noise}")
    began, a, T, d, n = time.process_time(), world.a, world.T, world.d, world.rows
    s, memory, counts, reg, K, columns = LAWS[noise](world, floor), Memory(PRIORS[prior]), Counts(a), Regimes(a.shortest), len(a.scales), 2 + T // a.shortest
    served, laws, who, w = [], {}, np.eye(columns)[0], None
    mean, lz, hazard, scale, now, before, present, seen = np.zeros((T, d)), np.zeros(T), np.zeros(T), np.zeros((T, K)), *np.zeros((3, T, columns)), np.zeros((T, len(LEVELS)))
    a1 = b1 = None                                        # (a, b) of every particle after the last batch
    for t in range(T):
        h, p, parts, J = counts.hazard(t), counts.law(), [], memory.serve(who)
        hazard[t] = h
        served.append(J)
        s.start(t, w, a1, b1)

        def born_now(x: np.ndarray, lw: np.ndarray, g) -> None:
            """New points; lw: their weights without the batch's likelihood, if there were one q.  One particle for every q."""
            m, (lj, o), e = len(x), J.density(x, columns), world.sse(t, t, x, s.v)
            if t and s.draws:
                i = g.permutation(systematic(w, m, g))
                a0, b0 = s.passed(a1[i], b1[i])
            else:
                a0, b0 = np.full(m, SHAPE), np.full(m, SHAPE * floor)
            lw = lw + s.log(a0, b0, n, e)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(m * K, t), np.repeat(np.arange(K), m), np.tile(lj, K), np.tile(e, K), np.tile(a0, K), np.tile(b0, K),
                          np.tile(e, K), np.tile(o, (K, 1))))

        if t:
            still, g, mass, i, lw, new = k == 0, world.gen(t, F2.ANCESTORS), np.bincount(k, w, K), [], [], []
            cov = F2.spreads(w[still], th[still], born[still])                                          # the constant regimes' own, before the resampling
            for j, m in enumerate(share(mass, a.stay, a.floor)):
                if mass[j] <= 0:
                    continue
                of = np.flatnonzero(k == j)
                at, l = of[systematic(w[of], m, g)], np.zeros(m)
                x = th[at]
                if j:
                    x, l, q = world.stepped(t, x, a.scales[j] * BOX, g)
                    at = at[q]
                i.append(at), lw.append(math.log(mass[j] / m) + l), new.append(x)
            i, lw, th = (np.concatenate(v) for v in (i, lw, new))
            born, k, prior0, S, a0, b0, origin = (v[i] for v in (born, k, prior0, S, a0, b0, origin))
            z = np.flatnonzero(k == 0)
            if len(z) and vectors(th[z]) < a.distinct * len(z):
                g, bz, new, there, S2, lj2 = world.gen(t, F2.METROPOLIS), born[z], th[z].copy(), np.full(len(z), -np.inf), np.zeros(len(z)), np.zeros(len(z))
                e = g.standard_normal(new.shape)
                for b in np.unique(bz):
                    new[bz == b] = world.proposed(new[bz == b], cov.get(b, np.zeros((d, d))), e[bz == b])
                inside, u, again = ((new >= 0.0) & (new <= BOX)).all(1), np.log(g.random(len(z))), origin[z].copy()
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    lj2[of], again[of] = served[b].density(new[of], columns)
                    S2[of] = world.sse(b, t - 1, new[of], s.v)
                    there[of] = lj2[of] + s.log(a0[z[of]], b0[z[of]], n * (t - b), S2[of])
                ok = u < there - prior0[z] - s.log(a0[z], b0[z], n * (t - bz), S[z])
                to = z[ok]
                th[to], prior0[to], S[to], origin[to] = new[ok], lj2[ok], S2[ok], again[ok]
            e, rows = world.sse(t, t, th, s.v), n * (t - born)
            l = s.log(a0, b0, rows + n, S + e) - s.log(a0, b0, rows, S)
            parts.append((th, lw + math.log(1.0 - h) + l, born, k, prior0, S + e, a0, b0, e, origin))
        g = world.gen(t, VARIANCE) if s.draws else None
        v = world.sample(t, tries(a, t) - a.jump - ATOMS * len(J.used) if t else 0)
        inside = np.isfinite(v.logv)
        born_now(v.theta, np.where(inside, v.logv - np.where(inside, world.log(t, v.theta), 0.0), -np.inf) + np.log(h * (J.new if not J.broad else J.fresh(v.theta) * BOX ** d)), g)
        if J.used:
            x = move(np.concatenate([J.clouds[c].law for c in J.used]), 0.0, BOX, world.gen(t, F2.MEMORY))
            born_now(x, np.log(h * np.repeat(J.each[J.used], ATOMS) / ATOMS), g)
        th, lw, born, k, prior0, S, a0, b0, e, origin = (np.concatenate(v) for v in zip(*parts))
        w, lz[t] = normalised(lw)
        a1, b1 = a0 + 0.5 * n * (t - born + 1), b0 + 0.5 * S
        seen[t] = s.after(t, w, e / s.v[t], a1, b1)
        mean[t], scale[t], laws[t], present[t] = w @ th, np.bincount(k, w, K), (th, w), w @ origin
        who = present[t]
        now[t], before[t] = w[born == t] @ origin[born == t], w[born == t - 1] @ origin[born == t - 1]
        first, end = reg.start, reg.closed(t, np.bincount(born, w, t + 1))
        counts.n += reg.start != first
        if end is not None:
            counts.c = counts.c + scale[end]
            x, v = laws[end]
            x = x[systematic(v, ATOMS, world.gen(t, F2.STORED))]
            memory.close(t, first, end, x.mean(0), np.cov(x.T).reshape(d, d), x)
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b]                                  # no closed regime needs it any more
    return Run(mean, lz, hazard, now, before, present, [[c.state for c in J.clouds] for J in served], memory.closures, counts.n, [c.mean for c in memory.clouds], seen, time.process_time() - began)
