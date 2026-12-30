"""The filter of v5.36 (tools/recall_noise/filters.py: run) copied, with ONE addition: births of the kind "partial change".  Nothing in the repository is changed; with pc=None
this run gives the repository's numbers to the last bit (pc_check.py).

    PARTIAL   before batch t the regime of a present particle ends and a new one begins whose theta is the particle's, except in ONE coordinate (single) or TWO (pair), which are redrawn from the
              coordinate's law G_k = (1 - share) uniform + share x the values coordinate k has in the stored clouds (atoms moved once by the kernel), on CELLS cells.
    KINDS     a change is full (today's births: fresh sample and stored clouds), single or pair with probabilities (1/2 + count) / (3/2 + sum); the coordinate of a single has weight
              rho_k = (1/2 + count_k) / sum, a pair rho_k rho_l / sum.  Counts: when the filter records a new regime, the masses of its particles by kind and by moved coordinate.
    POINTS    centres = systematic draws of the particles before the batch.  A single draws (k, cell) with probability rho_k G_k(cell) L_t(centre with coordinate k at the cell's middle) and a
              place inside the cell; a pair draws (k < l, two coarse cells) with probability rho_k rho_l G_k G_l L_t(centre with k and l at the cells' middles) from a joint table on
              COARSE x COARSE cells, computed for one centre in REP, then fine cells by G and places inside them.  Weight = h kind (prior density / proposal density) x the batch's density at the point itself, as for every other birth; the noise law is the centre's own, passed on.
    MOVES     a Metropolis step of a partial particle changes its redrawn coordinates alone; its target has G_k of the batch of its birth.
    BUDGET    the partial points are taken out of the fresh sample: the same number of tried places as without them.
    GUARD     (pc_filter2 only, pc["guard"]) when the births that would begin a new regime are mostly partial ones and their mean lies within MOVED x max(sd, SPREAD) of the law one batch
              before them in every coordinate, the regime is NOT recorded as changed (no closure, no count): the redraw refined the running regime.
"""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np
from scipy.special import ndtr

from tools.recall_apart.filters import tries
from tools.recall_learn.filters import Counts, share
from tools.recall_multi.filters import ATOMS, TAKES
from tools.recall_multi.jump import CELLS
from tools.recall_multi.model import Q, move, normalised, systematic
from tools.recall_noise.filters import LAWS, LEVELS, LOOK, PRIORS, SHAPE, VARIANCE, Several   # noqa: F401
from tools.recall_prior import filters as F2
from tools.recall_prior.laws import Memory
from tools.recall_several.filters import BOX, vectors
from tools.recall_static.filters import Regimes

PART = 43                                                 # purpose of the generator of the partial points
COARSE, REP = 32, 8                                       # cells per coordinate of a pair's joint table; points per centre of a pair
MOVED, SPREAD = 2.0, 0.05                                 # of the guard: a move below MOVED x max(sd of the law before, SPREAD) in every coordinate is no change


class Run(NamedTuple):
    mean: np.ndarray
    lz: np.ndarray
    hazard: np.ndarray
    changes: int
    clouds: list
    noise: np.ndarray
    seconds: float
    kinds: np.ndarray                                     # counts at the end: full, single, pair
    coords: np.ndarray                                    # counts of the moved coordinates at the end
    born: np.ndarray                                      # [batches, 3] mass after the batch of the births at that batch, by kind
    held: int = 0                                         # batches in which the guard held a recording back


def cell_laws(clouds, part: float, d: int) -> np.ndarray:
    """[d, CELLS], rows sum to 1: the law of a redrawn coordinate on the cells."""
    G = np.full((d, CELLS), 1.0 / CELLS)
    if part > 0.0 and clouds:
        atoms, q, edges = np.concatenate([c.law for c in clouds]), Q * BOX, np.linspace(0.0, BOX, CELLS + 1)
        for k in range(d):
            z = ndtr((edges[None] - atoms[:, k, None]) / q)
            G[k] = (1.0 - part) / CELLS + part * (np.diff(z, axis=1) / (z[:, -1:] - z[:, :1])).mean(0)
    return G


def partial_points(like, t: int, cen: np.ndarray, G: np.ndarray, rho: np.ndarray, n1: int, g, rep: int = 8) -> tuple:
    """Points born from the centres cen [n, d]: the first n1 with one coordinate redrawn, the others with two.
    (x [n, d]; log of prior density over proposal density [n], without the kind's weight and the batch's density; mask [n]; log prior density of the redrawn coordinates [n])"""
    n, d = cen.shape
    width, rows = BOX / CELLS, np.arange(n)
    P = like.profiles(t, cen, CELLS)                      # [n, d, CELLS]
    W = np.exp(P - P.max((1, 2))[:, None, None]) * G[None]
    E = W.sum(2)
    x, lr, mask, lp = cen.copy(), np.zeros(n), np.zeros(n, np.int64), np.zeros(n)

    def draw(p: np.ndarray) -> np.ndarray:
        c = np.cumsum(p, 1)
        return np.minimum((c < (g.random(len(p)) * c[:, -1])[:, None]).sum(1), p.shape[1] - 1)

    s = rows[:n1]
    if n1:
        q1 = rho[None] * E[s]
        k = draw(q1)
        c = draw(W[s, k])
        x[s, k] = width * (c + g.random(n1))
        lr[s] = np.log(q1.sum(1)) - np.log(W[s, k, c]) + np.log(G[k, c])
        mask[s], lp[s] = 1 << k, np.log(G[k, c] / width)
    s, m = rows[n1:], n - n1
    if m:                                                 # pairs: the centres come in blocks of `rep` equal ones; a joint table of the batch's likelihood on COARSE x COARSE cells
        f, own = CELLS // COARSE, np.repeat(np.arange(m // rep), rep)
        base, mid = cen[s][::rep], BOX / COARSE * (np.arange(COARSE) + 0.5)
        A, B = np.array([(a, b) for a in range(d) for b in range(a + 1, d)]).T
        pts = np.broadcast_to(base[:, None, None, None, :], (len(base), len(A), COARSE, COARSE, d)).copy()
        for q, (a, b) in enumerate(zip(A, B)):
            pts[:, q, :, :, a], pts[:, q, :, :, b] = mid[:, None], mid[None, :]
        T2 = like.log(t, pts.reshape(-1, d)).reshape(len(base), len(A), COARSE, COARSE)
        top = T2.max((1, 2, 3))
        prior, Gc = rho[A] * rho[B], G.reshape(d, COARSE, f).sum(2)
        W2 = (prior / prior.sum())[None, :, None, None] * Gc[A][None, :, :, None] * Gc[B][None, :, None, :] * np.exp(T2 - top[:, None, None, None])
        W2 = W2.reshape(len(base), -1)
        flat = draw(W2[own])
        pi, ia, ib = flat // COARSE ** 2, flat // COARSE % COARSE, flat % COARSE
        ka, kb, each = A[pi], B[pi], np.arange(m)
        ca = ia * f + draw(G[ka].reshape(m, COARSE, f)[each, ia])
        cb = ib * f + draw(G[kb].reshape(m, COARSE, f)[each, ib])
        x[s, ka], x[s, kb] = width * (ca + g.random(m)), width * (cb + g.random(m))
        lr[s] = np.log(W2.sum(1))[own] - (T2[own, pi, ia, ib] - top[own])
        mask[s], lp[s] = (1 << ka) | (1 << kb), np.log(G[ka, ca] / width) + np.log(G[kb, cb] / width)
    return x, lr, mask, lp


def bits(mask: np.ndarray, d: int) -> np.ndarray:
    return ((mask[:, None] >> np.arange(d)[None]) & 1).astype(bool)


def run(world, prior: str, noise: str, floor: float, pc: dict = None) -> Run:
    """pc: None, or dict(points=most partial points a batch, pairs=True or False, values=share of the stored values in a redrawn coordinate's law)."""
    began, a, T, d, n = time.process_time(), world.a, world.T, world.d, world.rows
    s, memory, counts, reg, K, columns = LAWS[noise](world, floor), Memory(PRIORS[prior]), Counts(a), Regimes(a.shortest), len(a.scales), 2 + T // a.shortest
    served, laws, who, w = [], {}, np.eye(columns)[0], None
    mean, lz, hazard, scale, now, before, present, seen = np.zeros((T, d)), np.zeros(T), np.zeros(T), np.zeros((T, K)), *np.zeros((3, T, columns)), np.zeros((T, len(LEVELS)))
    a1 = b1 = None
    kinds, coords, by_kind, servedG, cache, held = np.zeros(3), np.zeros(d), np.zeros((T, 3)), {}, (None, None), 0
    for t in range(T):
        h, p, parts, J = counts.hazard(t), counts.law(), [], memory.serve(who)
        hazard[t] = h
        served.append(J)
        s.start(t, w, a1, b1)
        pk = (0.5 + kinds) / (1.5 + kinds.sum()) if pc and t else np.array([1.0, 0.0, 0.0])
        npart = 0

        def born_now(x: np.ndarray, lw: np.ndarray, g) -> None:
            m, (lj, o), e = len(x), J.density(x, columns), world.sse(t, t, x, s.v)
            if t and s.draws:
                i = g.permutation(systematic(w, m, g))
                a0, b0 = s.passed(a1[i], b1[i])
            else:
                a0, b0 = np.full(m, SHAPE), np.full(m, SHAPE * floor)
            lw = lw + s.log(a0, b0, n, e)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(m * K, t), np.repeat(np.arange(K), m), np.tile(lj, K), np.tile(e, K), np.tile(a0, K), np.tile(b0, K),
                          np.tile(e, K), np.tile(o, (K, 1)), np.zeros(m * K, np.int64)))

        if pc and t:                                      # the partial births, from the particles as they are before the batch
            npart = min(pc["points"], tries(a, t) // 2)
            if cache[0] != len(memory.closures):
                cache = (len(memory.closures), cell_laws(memory.clouds, pc["values"], d))
            G, rho, gp = cache[1], (0.5 + coords) / (0.5 * d + coords.sum()), world.gen(t, PART)
            servedG[t] = G
            n1 = npart // 2 if pc["pairs"] else npart
            ci = np.concatenate([systematic(w, n1, gp), np.repeat(systematic(w, (npart - n1) // REP, gp), REP)]) if npart > n1 else systematic(w, n1, gp)
            px, lr, msk, lp = partial_points(world.like, t, th[ci], G, rho, n1, gp, REP)
            pe = world.sse(t, t, px, s.v)
            pa, pb = s.passed(a1[ci], b1[ci]) if s.draws else (np.full(npart, SHAPE), np.full(npart, SHAPE * floor))
            kind = np.where(np.arange(npart) < n1, pk[1] / max(n1, 1), pk[2] / max(npart - n1, 1))
            plw = np.log(h * kind) + lr + s.log(pa, pb, n, pe)
            po = np.zeros((npart, columns))
            po[:, 0] = 1.0
            parts.append((np.tile(px, (K, 1)), (plw + np.log(p)[:, None]).ravel(), np.full(npart * K, t), np.repeat(np.arange(K), npart), np.tile(lp, K), np.tile(pe, K), np.tile(pa, K), np.tile(pb, K),
                          np.tile(pe, K), np.tile(po, (K, 1)), np.tile(msk, K)))

        if t:
            still, g, mass, i, lw, new = k == 0, world.gen(t, F2.ANCESTORS), np.bincount(k, w, K), [], [], []
            cov = F2.spreads(w[still], th[still], born[still])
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
            born, k, prior0, S, a0, b0, origin, mask = (v[i] for v in (born, k, prior0, S, a0, b0, origin, mask))
            z = np.flatnonzero(k == 0)
            if len(z) and vectors(th[z]) < a.distinct * len(z):
                g, bz, new, there, S2, lj2 = world.gen(t, F2.METROPOLIS), born[z], th[z].copy(), np.full(len(z), -np.inf), np.zeros(len(z)), np.zeros(len(z))
                e = g.standard_normal(new.shape)
                for b in np.unique(bz):
                    new[bz == b] = world.proposed(new[bz == b], cov.get(b, np.zeros((d, d))), e[bz == b])
                some = mask[z] != 0                       # a partial particle moves in its redrawn coordinates alone
                if some.any():
                    new[some] = np.where(bits(mask[z][some], d), new[some], th[z][some])
                inside, u, again = ((new >= 0.0) & (new <= BOX)).all(1), np.log(g.random(len(z))), origin[z].copy()
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    lj2[of], again[of] = served[b].density(new[of], columns)
                    part = of[some[of]]
                    if len(part):
                        cell = np.clip((new[part] / (BOX / CELLS)).astype(int), 0, CELLS - 1)
                        lj2[part] = (np.log(servedG[b][np.arange(d)[None], cell] / (BOX / CELLS)) * bits(mask[z][part], d)).sum(1)
                        again[part] = origin[z][part]
                    S2[of] = world.sse(b, t - 1, new[of], s.v)
                    there[of] = lj2[of] + s.log(a0[z[of]], b0[z[of]], n * (t - b), S2[of])
                ok = u < there - prior0[z] - s.log(a0[z], b0[z], n * (t - bz), S[z])
                to = z[ok]
                th[to], prior0[to], S[to], origin[to] = new[ok], lj2[ok], S2[ok], again[ok]
            e, rows = world.sse(t, t, th, s.v), n * (t - born)
            l = s.log(a0, b0, rows + n, S + e) - s.log(a0, b0, rows, S)
            parts.append((th, lw + math.log(1.0 - h) + l, born, k, prior0, S + e, a0, b0, e, origin, mask))
        g = world.gen(t, VARIANCE) if s.draws else None
        v = world.sample(t, tries(a, t) - a.jump - ATOMS * len(J.used) - npart if t else 0)
        inside = np.isfinite(v.logv)
        born_now(v.theta, np.where(inside, v.logv - np.where(inside, world.log(t, v.theta), 0.0), -np.inf) + np.log(h * pk[0] * (J.new if not J.broad else J.fresh(v.theta) * BOX ** d)), g)
        if J.used:
            x = move(np.concatenate([J.clouds[c].law for c in J.used]), 0.0, BOX, world.gen(t, F2.MEMORY))
            born_now(x, np.log(h * pk[0] * np.repeat(J.each[J.used], ATOMS) / ATOMS), g)
        th, lw, born, k, prior0, S, a0, b0, e, origin, mask = (np.concatenate(v) for v in zip(*parts))
        w, lz[t] = normalised(lw)
        a1, b1 = a0 + 0.5 * n * (t - born + 1), b0 + 0.5 * S
        seen[t] = s.after(t, w, e / s.v[t], a1, b1)
        mean[t], scale[t], laws[t], present[t] = w @ th, np.bincount(k, w, K), (th, w), w @ origin
        who = present[t]
        now[t], before[t] = w[born == t] @ origin[born == t], w[born == t - 1] @ origin[born == t - 1]
        pop = bits(mask, d).sum(1)
        by_kind[t] = [w[(born == t) & (pop == j)].sum() for j in range(3)]
        massb, hold = np.bincount(born, w, t + 1), False
        if pc and pc.get("guard") and massb[reg.start + 1:].sum() > TAKES:                   # GUARD: a partial "change" that moves nothing beyond what was uncertain is refinement: not recorded
            b = reg.start + 1 + int(np.argmax(massb[reg.start + 1:]))
            of = born == b
            m = w[of] / w[of].sum()
            if m[pop[of] > 0].sum() > 0.5 and b - 1 in laws:
                xo, wo = laws[b - 1]
                mo = wo @ xo
                so = np.sqrt(wo @ (xo - mo) ** 2)
                hold = bool((np.abs(m @ th[of] - mo) / np.maximum(so, SPREAD)).max() < MOVED)
        first, end = reg.start, (None if hold else reg.closed(t, massb))
        held += hold
        counts.n += reg.start != first
        if reg.start != first:                            # a new regime is recorded: what kind of change began it, by the filter's own masses
            of = born == reg.start
            m = w[of] / max(w[of].sum(), 1e-300)
            kinds += [m[pop[of] == j].sum() for j in range(3)]
            coords += m @ bits(mask[of], d)
        if end is not None:
            counts.c = counts.c + scale[end]
            x, v = laws[end]
            x = x[systematic(v, ATOMS, world.gen(t, F2.STORED))]
            memory.close(t, first, end, x.mean(0), np.cov(x.T).reshape(d, d), x)
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b]
    return Run(mean, lz, hazard, counts.n, [c.mean for c in memory.clouds], seen, time.process_time() - began, kinds, coords, by_kind, held)
