"""The filter of v5.31 (docs/notes/v531_spec.md, binding): v5.30's (tools/recall_learn/filters.py) for theta in [0, 3]^d.  Nobody is told a change point or whether theta drifts.

    MODEL     v5.30's.  One scale of movement q for all coordinates of a regime; hazard, scales and stores by its Counts, share, Regimes and store
    PARTICLE  (theta, b, q), log J_b L_b .. L_t, theta at birth, and the simulator's responses along its own path in the last WINDOW batches
    BATCH     1. stay, q = 0: systematic ancestors inside the class; a Metropolis step when fewer than a share a.distinct of its theta VECTORS are different ones; proposal covariance
                 2.38^2 / d (the birth's own covariance before the resampling + LEAST^2 I)
              2. stay, q > 0: guided_move
              3. new regime: v5.24's guided sample for the uniform part, every atom of every cloud moved once by K for the memory part; each point once for every q
    PATHS     after every batch the mean responses over the window, apart for the particles with q = 0 and with q > 0, each over the particles that were there in that batch, with their mass:
              a batch that no particle of a group covers has mass 0 there, and nobody reads a response for it
    CLOSURE   (first, last batch) of a regime that is long enough.  `closed` has all of them in both arms, with paths: the kernel of the forecast is learned from it.  `stores` has those that a
              cloud in the archive stands for, and is empty with m = 0

Random numbers: a generator for every batch and purpose, indexed by d, the stream's seed and the repetition."""
from __future__ import annotations

import math
import time
from typing import NamedTuple, Optional

import numpy as np
from scipy.special import gammaln, ndtr, ndtri

from tools.recall_learn.filters import SCALES, Counts, share
from tools.recall_multi.filters import ATOMS, CLOUDS, M_PRIOR, SAME_REGIME, store
from tools.recall_multi.jump import guided
from tools.recall_multi.model import Q, Likelihood, move, normalised, systematic
from tools.recall_static.filters import LEAST, SHORTEST, STEP, Regimes

BOX, WINDOW = 3.0, 20                                     # width of the box; batches of responses kept per particle, per closure and per own segment
BLIND, NEWTON, FARTHEST, FREEDOM, WIDEN = 0.2, 2, 0.5, 5, 1.2          # of the guided move: blind share, steps, longest step per coordinate, Student's degrees, factor on the spread
TAG = 531
ANCESTORS, METROPOLIS, JUMPED, MEMORY, STORED, FORECAST = 1, 2, 3, 4, 5, 9


class Settings(NamedTuple):
    scales: tuple = SCALES
    memory: float = M_PRIOR                               # m; 0: nothing is remembered
    hazard: Optional[float] = None                        # None: learned
    stay: int = 4096
    jump: int = 512
    start: int = 4096
    floor: int = 256                                      # fewest stay particles of a class
    distinct: float = 0.5
    shortest: int = SHORTEST
    blind: bool = False                                   # q > 0: one draw from K_q instead of the guided move; for the checks


LARGE = dict(stay=16384, jump=2048, start=16384, floor=1024)


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past
    scale: np.ndarray                                     # [batches, scales], posterior of q after the batch
    hazard: np.ndarray                                    # [batches]
    changes: list                                         # [(batch that recorded it, first batch of the closed regime, of the new one)], short regimes too
    closed: list                                          # [(first, last)] of the closures
    clouds: list                                          # mean of every cloud at the end
    stores: int                                           # closures that the forecast could borrow at the end
    pred: dict                                            # {name: [batches, rows]}, nan in batch 0
    kernels: list                                         # [(batch, closure or None, kernel)] of every choice
    accepted: float
    share: np.ndarray                                     # [batches, scales], effective share of the stay particles of a class
    seconds: float


def log_kernel(x: np.ndarray, at: np.ndarray, q: float) -> np.ndarray:
    """log K_q(at, x): normal in every coordinate, truncated to the box."""
    z = ndtr((BOX - at) / q) - ndtr(-at / q)
    return (-0.5 * ((x - at) / q) ** 2 - np.log(q * math.sqrt(2.0 * math.pi) * z)).sum(1)


def walk(at: np.ndarray, q: float, rng) -> np.ndarray:
    a, b = ndtr(-at / q), ndtr((BOX - at) / q)
    return np.clip(at + q * ndtri(a + rng.random(at.shape) * (b - a)), 0.0, BOX)


def cloud_density(th: np.ndarray, clouds) -> np.ndarray:
    """S_k(theta) [n, clouds]: the atoms' mean density after one move by K."""
    q, out = Q * BOX, np.empty((len(th), len(clouds)))
    for c, at in enumerate(clouds):
        z = np.log(ndtr((BOX - at) / q) - ndtr(-at / q)).sum(1)
        for i in range(0, len(th), 4096):
            x = th[i:i + 4096]
            out[i:i + 4096, c] = np.exp(-0.5 * ((x * x).sum(1)[:, None] + (at * at).sum(1)[None] - 2.0 * x @ at.T) / q ** 2 - z).sum(1)
    return out / (ATOMS * (q * math.sqrt(2.0 * math.pi)) ** th.shape[1])


def log_jump(th: np.ndarray, clouds, m: float) -> np.ndarray:
    """log J."""
    flat = BOX ** -th.shape[1]
    return np.log((1.0 - m) * flat + m * cloud_density(th, clouds).mean(1)) if clouds and m else np.full(len(th), math.log(flat))


def vectors(th: np.ndarray) -> int:
    """How many different theta vectors."""
    return len(np.unique(np.ascontiguousarray(th).view(np.dtype((np.void, th.dtype.itemsize * th.shape[1])))))


def guided_move(st, t: int, x: np.ndarray, q: float, rng) -> tuple:
    """x [n, d]: equally weighted ancestors.  (theta [n, d], log weight, ancestor of each): the mean of weight x f(theta) x L_t(theta) over the draws is that of mean_i int K_q(x_i, u) L_t(u) f(u) du,
    whatever the search finds; weight <= n / (n BLIND^2)."""
    n, d = x.shape
    X, y, s2, precision = st.X[t], st.Y[t], st.s2[t], np.eye(d) / q ** 2
    look = lambda u: (y[None] - st.fam.ysim(X, u), st.fam.jacobian(X, u))
    height = lambda r, u: -0.5 * (r * r).sum(1) / s2 - 0.5 * ((u - x) ** 2).sum(1) / q ** 2
    m = x.copy()
    r, J = look(m)
    top = height(r, m)
    for _ in range(NEWTON):
        A, g = np.einsum("mnk,mnl->mkl", J, J) / s2 + precision, np.einsum("mnk,mn->mk", J, r) / s2 - (m - x) / q ** 2
        step = np.linalg.solve(A, g[:, :, None])[:, :, 0]
        new = np.clip(m + step / np.maximum(np.abs(step).max(1) / FARTHEST, 1.0)[:, None], 0.0, BOX)
        r2, J2 = look(new)
        there = height(r2, new)
        ok = there > top
        m[ok], r[ok], J[ok], top[ok] = new[ok], r2[ok], J2[ok], there[ok]
    C = np.linalg.cholesky(np.linalg.inv(np.einsum("mnk,mnl->mkl", J, J) / s2 + precision))
    size = np.log(np.diagonal(C, axis1=1, axis2=2)).sum(1)
    a = np.exp(top + size - (top + size).max())
    a = (1.0 - BLIND) * a / a.sum() + BLIND / n
    i = systematic(a, n, rng)
    z = rng.standard_normal((n, d)) / np.sqrt(rng.chisquare(FREEDOM, n) / FREEDOM)[:, None]
    th, plain = m[i] + WIDEN * np.einsum("nij,nj->ni", C[i], z), rng.random(n) < BLIND
    if plain.any():
        th[plain] = walk(x[i[plain]], q, rng)
    inside = ((th >= 0.0) & (th <= BOX)).all(1)
    prior = np.where(inside, log_kernel(th, x[i], q), -np.inf)
    u = np.einsum("nij,nj->ni", np.linalg.inv(C[i]), th - m[i]) / WIDEN
    student = (-0.5 * (FREEDOM + d) * np.log1p((u * u).sum(1) / FREEDOM) + gammaln(0.5 * (FREEDOM + d)) - gammaln(0.5 * FREEDOM) - 0.5 * d * math.log(FREEDOM * math.pi) - size[i] - d * math.log(WIDEN))
    return np.clip(th, 0.0, BOX), prior - np.logaddexp(math.log(1.0 - BLIND) + student, math.log(BLIND) + prior) - np.log(n * a[i]), i


class Paths(NamedTuple):
    """Mean responses along the particles' own paths [2, window, rows], [0] of q = 0 and [1] of q > 0, and the mass [2, window] of the particles they are means over."""
    f: np.ndarray
    mass: np.ndarray

    @property
    def total(self) -> tuple:
        """(responses, mass) of both groups together; a batch with mass 0 has responses nan."""
        s = self.mass.sum(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(s[:, None] > 0, (self.f * self.mass[:, :, None]).sum(0) / s[:, None], np.nan), s


def paths(w: np.ndarray, born: np.ndarray, k: np.ndarray, F: np.ndarray, now: np.ndarray, t: int) -> Paths:
    """After batch t.  F [stay particles, WINDOW - 1, rows]: their responses in the batches t - WINDOW + 1 .. t - 1; now [particles, rows]: everybody's in batch t."""
    n0, rows = len(F), now.shape[1]
    f, mass = np.zeros((2, WINDOW, rows)), np.zeros((2, WINDOW))
    for g, of in enumerate((k == 0, k > 0)):
        for u in range(max(WINDOW - 1 - t, 0), WINDOW):
            there = np.flatnonzero(of & (born <= t - (WINDOW - 1 - u)))
            v = w[there]
            mass[g, u] = v.sum()
            if mass[g, u] > 0:
                f[g, u] = v @ (now[there] if u == WINDOW - 1 else F[there, u]) / mass[g, u]
    return Paths(f, mass)


class Closure(NamedTuple):
    first: int
    last: int
    rows: tuple                                           # the last batches of it that are kept: (first, last)
    paths: Paths                                          # over these batches, by the law after the last one


class State(NamedTuple):
    """What the forecast of batch t sees: everything after batch t - 1."""
    theta: np.ndarray
    birth: np.ndarray                                     # theta at the birth of the regime
    w: np.ndarray
    born: np.ndarray
    k: np.ndarray
    F: np.ndarray
    now: np.ndarray
    scales: tuple
    memory: float
    served: list                                          # served[b]: (clouds, their stores) that J_b was made of
    closed: list
    rng: object


def run(st, a: Settings = Settings(), rep: int = 0, forecast=None) -> Run:
    """One run over the whole stream.  forecast: forecast.Forecaster(), or None."""
    began, X, (T, rows, _), d, K = time.process_time(), st.X, st.X.shape, st.d, len(a.scales)
    like, counts, reg = Likelihood(st), Counts(a), Regimes(a.shortest)
    gen = lambda t, purpose: np.random.default_rng([TAG, d, st.seed, rep, t, purpose])
    clouds, stores, closed, served, laws, kept, changes = [], [], [], [], {}, {}, []
    mean, lz, scale, hazard, effective, pred, tried, taken = np.zeros((T, d)), np.zeros(T), np.zeros((T, K)), np.zeros(T), np.full((T, K), np.nan), {}, 0, 0

    def look(t: int, x: np.ndarray) -> tuple:
        """(log L_t, responses)"""
        f = st.fam.ysim32(X[t], x)
        r = st.Y[t].astype(np.float32)[None] - f
        return -0.5 * (r * r).sum(1, dtype=np.float64) / st.s2[t], f

    for t in range(T):
        if t and forecast is not None:
            for name, f in forecast(st, t, State(th, birth, w, born, k, F, now, a.scales, a.memory, served, closed, gen(t, FORECAST))).items():
                pred.setdefault(name, np.full(st.Y.shape, np.nan))[t] = f
        h, p, m, parts = counts.hazard(t), counts.law(), a.memory if clouds else 0.0, []
        hazard[t] = h
        served.append((clouds, stores))
        F = np.zeros((0, WINDOW - 1, rows), np.float32)

        def born_now(x: np.ndarray, lw: np.ndarray, past: np.ndarray, f: np.ndarray) -> None:
            n = len(x)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(n * K, t), np.repeat(np.arange(K), n), np.tile(past, K), np.tile(f, (K, 1)), np.tile(x, (K, 1))))

        if t:
            g, mass, spread = gen(t, ANCESTORS), np.bincount(k, w, K), {}
            for b in np.unique(born[k == 0]):            # the constant regimes' own spread before the resampling
                of = (k == 0) & (born == b)
                v = w[of]
                if v.sum() > 0:
                    v, x = v / v.sum(), th[of]
                    c = x - v @ x
                    spread[b] = (c * v[:, None]).T @ c
            i, lw, new = [], [], []
            for j, n in enumerate(share(mass, a.stay, a.floor)):
                if mass[j] <= 0:
                    continue
                of = np.flatnonzero(k == j)
                at, l = of[systematic(w[of], n, g)], np.zeros(n)
                x = th[at]
                if j and a.blind:
                    x = walk(x, a.scales[j] * BOX, g)
                elif j:
                    x, l, q = guided_move(st, t, x, a.scales[j] * BOX, g)
                    at = at[q]
                i.append(at), lw.append(math.log(mass[j] / n) + l), new.append(x)
            i, lw, x = (np.concatenate(v) for v in (i, lw, new))
            longer, old = np.zeros((len(i), WINDOW, rows), np.float32), i < len(kept["F"])
            longer[old, :-1], longer[:, -1] = kept["F"][i[old]], now[i]
            F, th, born, past, k, birth = longer[:, 1:], x, born[i], past[i], k[i], birth[i]
            z = np.flatnonzero(k == 0)
            if len(z) and vectors(th[z]) < a.distinct * len(z):
                g, bz, new, ready = gen(t, METROPOLIS), born[z], th[z].copy(), {}
                e = g.standard_normal(new.shape)
                for b in np.unique(bz):
                    of = bz == b
                    new[of] += STEP / math.sqrt(d) * e[of] @ np.linalg.cholesky(spread.get(b, np.zeros((d, d))) + LEAST ** 2 * np.eye(d)).T
                inside, there, u = ((new >= 0.0) & (new <= BOX)).all(1), np.full(len(z), -np.inf), np.log(g.random(len(z)))
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    f = st.fam.ysim32(X[b:t].reshape(-1, X.shape[2]), new[of])
                    r = st.Y[b:t].reshape(-1).astype(np.float32)[None] - f
                    there[of] = -0.5 * (r * r).astype(np.float64) @ np.repeat(1.0 / st.s2[b:t], rows) + log_jump(new[of], served[b][0], a.memory)
                    ready[b] = of, f.reshape(len(of), t - b, rows)
                ok = u < there - past[z]
                tried, taken = tried + len(ok), taken + int(ok.sum())
                for b, (of, f) in ready.items():         # an accepted theta has the past responses of its own path
                    n = min(t - b, WINDOW - 1)
                    F[z[of[ok[of]]], WINDOW - 1 - n:] = f[ok[of], t - b - n:]
                th[z[ok]] = birth[z[ok]] = new[ok]
                past[z[ok]] = there[ok]
            l, f = look(t, th)
            lw = lw + math.log(1.0 - h) + l
            for j in np.unique(k):
                e = np.exp(lw[k == j] - lw[k == j].max())
                effective[t, j] = e.sum() ** 2 / (e * e).sum() / len(e)
            parts.append((th, lw, born, k, past + l, f, birth))
        s = guided(like, t, a.jump if t else a.start, gen(t, JUMPED))
        l, f = look(t, s.theta)
        born_now(s.theta, s.logv + math.log(h * (1.0 - m)), l + log_jump(s.theta, clouds, m), f)
        if m:
            x = move(np.concatenate(clouds), like.lo, like.hi, gen(t, MEMORY))
            l, f = look(t, x)
            born_now(x, l + math.log(h * m / len(x)), l + log_jump(x, clouds, m), f)
        th, lw, born, k, past, now, birth = (np.concatenate(v) for v in zip(*parts))
        w, lz[t] = normalised(lw)
        mean[t], scale[t], laws[t] = w @ th, np.bincount(k, w, K), (th, w)
        kept = dict(kept, F=F)
        kept[t] = paths(w, born, k, F, now, t)
        before, end = reg.start, reg.closed(t, np.bincount(born, w, t + 1))
        if reg.start != before:
            changes.append((t, before, reg.start))
            counts.n += 1
        if end is not None:
            counts.c = counts.c + scale[end]
            n = min(end - before + 1, WINDOW)
            c = Closure(before, end, (end - n + 1, end), Paths(kept[end].f[:, -n:], kept[end].mass[:, -n:]))
            closed = [*closed, c]
            if a.memory:
                x, v = laws[end]
                cloud = x[systematic(v, ATOMS, gen(t, STORED))]
                near = [np.abs(o.mean(0) - cloud.mean(0)).max() <= SAME_REGIME for o in clouds]
                joined = [*(v for o, s in zip(near, stores) if o for v in s), c]          # the rows of the closures whose cloud this one replaces
                clouds, stores = store(clouds, cloud), [*(s for o, s in zip(near, stores) if not o), joined][-CLOUDS:]
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b], kept[b]                         # no closure needs it any more
    return Run(mean, lz, scale, hazard, changes, [(c.first, c.last) for c in closed], [c.mean(0) for c in clouds], sum(map(len, stores)), pred,
               [] if forecast is None else forecast.log, taken / max(tried, 1), effective, time.process_time() - began)
