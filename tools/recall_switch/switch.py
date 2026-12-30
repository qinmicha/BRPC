"""SW, the rival with a memory of v5.42 (docs/notes/v542_spec.md, The switching filter): an online particle filter for a sticky recurrent switching model, in the manner of a sticky HDP-HMM.

    MODEL     The stream is a sequence of labels z_t.  A label owns one theta, uniform on the box when it is new and CONSTANT for good, and one residual variance with v5.36's law (tools/recall_noise/filters.py:
              Learned), so a level that comes back is measured with ALL rows of all its visits.  z_t = z_{t-1} but for a change; a change goes to another known label or to a new one.
    PARTICLE  one whole history of labels, with its transition counts, its count of changes and its weight.  Given the history the labels are independent, and what theta of a label is depends on the SET of
              batches it owns alone: a CLOUD, weighted points of p(theta | those batches).  Histories that agree on a set share its cloud, so theta is integrated out in every history (Rao-Blackwell) and nothing
              known about an old label is lost while others are current.
    CHANGES   `shared`: one chance of a change for the whole stream, `own`: one for every label; each with a Beta(1, 19) law, the filter's own prior for its hazard, and learned by counting in every history.
    WHERE TO, given a change, away from label j, itself excluded:
              `hdp`      the infinite HMM's two urns: n_jk / (n_j + alpha) for a passage seen before; else, alpha / (n_j + alpha), from the franchise: a known label by m_k / (m + gamma), a new one gamma / (m + gamma);
                         the urn that was used is part of the history, and (alpha, gamma) has a law over GRID in every history, learned
              `popular`  the franchise alone (alpha without end): a Chinese restaurant over labels, gamma learned
              `share`    a new label with the learned chance (1 + new ones) / (2 + changes), else every other known one alike; only changes with a choice are counted: the first departure has nowhere else to go,
                         and a history with MOST labels cannot open another
              `half`     a new label with 1/2, else every other known one alike: the rule of our `mix`
    STEP      every history is continued in every way.  The evidence of a batch under a known label is its cloud's mean of the likelihood; under a new one that of the guided sample that our own filter would draw
              for the batch.  Theta's estimate is the mean over ALL continuations, before any is dropped.  Then `optimal` (Fearnhead and Clifford 2003) keeps at most `histories` of them, unbiased.
    VARIANCE  the law that a new label's variance starts from is passed on from the current labels of ALL histories together, by their weights, as our filter passes its particles': one law for a new label in every
              history, an approximation that pools over histories.  The check against enumeration switches this passing off, so it does not test it.
    CLOUDS    are reweighted by the batch; below half of their effective size they are resampled and moved by Metropolis steps for the whole set of batches.  Those steps are local: a cloud can lose a basin of theta, also the right one, and stay in another
              (seen in family A for a label alone; on whole development streams three times the steps lowered the RMSE on ALL by about 1 %).
Nobody is told a change, a level or a variance."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np
from scipy.special import gammaln, logsumexp

from tools.recall_learn.filters import FIRST, ONE
from tools.recall_multi.model import systematic
from tools.recall_noise.filters import SHAPE, Learned, log_lower
from tools.recall_several.filters import BOX

from . import fail

GOES, STICKS = ("hdp", "popular", "share", "half"), ("shared", "own")
GRID = tuple((a, g) for a in (0.5, 2.0, 8.0, 32.0) for g in (0.5, 2.0, 8.0, 32.0, 128.0))        # (alpha, gamma), equally likely before the first change
MOST = 48                                                 # labels a history can have
STEPS, REACH = 4, (1.0, 0.5, 0.25, 1.0)                   # Metropolis steps after a resampling, and their sizes as shares of 2.38 / sqrt(d) cloud sds
PURPOSE = dict(new=101, move=102, pick=103, noise=104)    # of a generator; none of them is one of our filter's


class Size(NamedTuple):
    histories: int = 128
    points: int = 1536                                    # of a cloud
    tries: int = 6144                                     # places tried for a new label in a batch
    start: int = 8192                                     # in the first one


LARGE = Size(128, 3072, 12288, 16384)                     # more histories change nothing; the Monte Carlo error sits in the points and the places


class Cloud(NamedTuple):
    of: tuple                                             # the batches
    x: np.ndarray                                         # [points, d]
    lw: np.ndarray                                        # [points], log weights, normalised
    a0: np.ndarray                                        # the variance's law when the label was new
    b0: np.ndarray
    S: np.ndarray                                         # SSE over the batches
    z: np.ndarray                                         # log Z(a, b) after them


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray                                        # [batches], log density of the batch given the past
    change: np.ndarray                                    # [batches], P(z_t is not z_{t-1})
    new: np.ndarray                                       # [batches], P(z_t is a new label)
    labels: np.ndarray                                    # [batches], mean number of labels
    kept: np.ndarray                                      # [batches], effective number of histories
    best: list                                            # labels of the heaviest history at the end
    places: np.ndarray                                    # [batches], places drawn for a new label
    seconds: float


def optimal(w: np.ndarray, n: int, u: float) -> tuple:
    """(indices, weights) of at most n: a weight above c is kept as it is, the others survive with probability w / c and weigh c; c solves sum min(1, w / c) = n.  Every expected weight is w."""
    w = np.asarray(w, float)
    of = np.flatnonzero(w > 0.0)
    if len(of) <= n:
        return of, w[of]
    v = np.sort(w[of])[::-1]
    rest = np.cumsum(v[::-1])[::-1]                       # v_i + v_{i+1} + ..
    for i in range(n):                                    # i weights are kept
        c = rest[i] / (n - i)
        if v[i] <= c:
            break
    big = w > c
    small = np.flatnonzero((w > 0.0) & ~big)
    m = n - int(big.sum())
    q = np.cumsum(w[small]) / c                           # ends at m
    at = np.searchsorted(q * (m / q[-1]), u + np.arange(m), side="right")
    i = np.concatenate([np.flatnonzero(big), small[np.minimum(at, len(small) - 1)]])
    return i, np.concatenate([w[big], np.full(m, c)])


# ------------------------------------------------------------------------------------------------------------ histories
class Histories:
    """w [H]; cur [H]; k [H], labels so far; cloud [H, MOST], index into the list of clouds, -1: none; n [H, MOST, MOST], passages from the first urn's row; m [H, MOST], tables; c [H], changes; free [H], those with a choice between a new and a known label; fresh [H], free ones to a new label;
    out, at [H, MOST], changes out of a label and steps made from it; lg [H, GRID]; path [H, batches]."""

    def __init__(self, T: int):
        H = 1
        self.w, self.cur, self.k, self.cloud = np.ones(H), np.zeros(H, int), np.ones(H, int), np.full((H, MOST), -1)
        self.cloud[0, 0] = 0
        self.n, self.m, self.c, self.free, self.fresh = np.zeros((H, MOST, MOST)), np.zeros((H, MOST)), np.zeros(H), np.zeros(H), np.zeros(H)
        self.m[0, 0] = 1.0
        self.out, self.at, self.lg, self.path = np.zeros((H, MOST)), np.zeros((H, MOST)), np.full((H, len(GRID)), -math.log(len(GRID))), np.zeros((H, T), int)

    def take(self, i: np.ndarray) -> None:
        for k, v in vars(self).items():
            setattr(self, k, v[i].copy())

    def chance(self, sticks: str, t: int) -> np.ndarray:
        """[H], that batch t leaves the current label."""
        if sticks == "shared":
            return (ONE + self.c) / (FIRST + t - 1)
        i = np.arange(len(self.cur))
        return (ONE + self.out[i, self.cur]) / (FIRST + self.at[i, self.cur])

    def where(self, goes: str) -> tuple:
        """([H, 2, MOST + 1], the probability of every continuation after a change: by a passage seen before, from the franchise; the last column: a new label; and [H, GRID, 2, MOST + 1], the same for every pair of
        GRID, or None)."""
        H, i = len(self.cur), np.arange(len(self.cur))
        there = np.arange(MOST)[None] < self.k[:, None]
        there[i, self.cur] = False                        # a change goes to another label
        room = self.k < MOST
        if goes in ("share", "half"):
            p, others = np.zeros((H, 2, MOST + 1)), there.sum(1)
            new = (1.0 + self.fresh) / (2.0 + self.free) if goes == "share" else np.full(H, 0.5)
            new = np.where(others == 0, 1.0, np.where(room, new, 0.0))
            p[:, 1, :MOST] = there * ((1.0 - new) / np.maximum(others, 1))[:, None]
            p[:, 1, MOST] = new
            return p, None
        a, g = np.array(GRID).T
        row, m = self.n[i, self.cur] * there, self.m * there
        q = np.zeros((H, len(GRID), 2, MOST + 1))
        whole = m.sum(1)[:, None] + g[None]
        if goes == "hdp":
            all_ = row.sum(1)[:, None] + a[None]
            q[:, :, 0, :MOST] = row[:, None] / all_[:, :, None]
            share = a[None] / all_
        else:
            share = np.ones((H, len(GRID)))
        q[:, :, 1, :MOST] = (share / whole)[:, :, None] * m[:, None]
        q[:, :, 1, MOST] = share * g[None] / whole * room[:, None]
        q /= q.sum((2, 3), keepdims=True)
        return np.einsum("hg,hgrk->hrk", np.exp(self.lg), q), q

    def go(self, i, kind, k, w, t: int, by, new: int) -> None:
        """The continuations (parent i, kind 0: stay, 1: seen passage, 2: franchise, label k, MOST: a new one) become the histories.  by: `where`'s second part; new: the new label's cloud."""
        j = self.cur[i]
        lg = self.lg[i]
        if by is not None:
            moved = kind > 0
            lg[moved] += np.log(np.maximum(by[i[moved], :, kind[moved] - 1, k[moved]], 1e-300))
            lg -= logsumexp(lg, axis=1, keepdims=True)
        self.take(i)
        h, self.lg, self.w = np.arange(len(i)), lg, w / w.sum()
        first, change = k == MOST, kind > 0
        choice = change & (self.k > 1) & (self.k < MOST)
        k = np.where(first, self.k, k)
        self.at[h, j] += 1.0
        self.out[h[change], j[change]] += 1.0
        self.n[h[change], j[change], k[change]] += 1.0
        self.m[h[kind == 2], k[kind == 2]] += 1.0
        self.c, self.free, self.fresh, self.k = self.c + change, self.free + choice, self.fresh + (choice & first), self.k + first
        self.cloud[h[first], k[first]] = new
        self.cur = k
        self.path[:, t] = k


# ------------------------------------------------------------------------------------------------------------ the filter
def run(world, goes: str, sticks: str, size: Size, floor: float, law=Learned) -> Run:
    """One run over the whole stream.  world: Several of tools/recall_noise/filters.py or of recall_share/arms.py; floor: the known noise variance."""
    if goes not in GOES or sticks not in STICKS:
        fail(f"no setting {goes}, {sticks}")
    began, T, d, n = time.process_time(), world.T, world.d, world.rows
    s, H, clouds, one = law(world, floor), None, [], np.ones(world.T)
    mean, lz, change, new, labels, kept = np.zeros((T, d)), *np.zeros((5, T))
    places = np.zeros(T, int)
    constant = 0.5 * n * math.log(2.0 * math.pi)

    def z(a, b):
        return gammaln(a) + log_lower(a, b / floor) - a * np.log(b)

    def born(t: int, w, a1, b1) -> tuple:
        """(log evidence, cloud) of batch t under a new label.  w, a1, b1: the variance's law just before it."""
        s.start(t, w, a1, b1)
        v = world.sample(t, size.tries - world.a.jump if t else size.start - world.a.start)
        places[t] = len(v.logv)
        if places[t] != (size.tries if t else size.start):
            fail(f"batch {t}: {places[t]} places drawn, not those of {size}")
        ok = np.isfinite(v.logv)
        x, m = v.theta[ok], int(ok.sum())
        lw = v.logv[ok] - world.log(t, x)                 # log U / (points x proposal)
        if t:
            i = systematic(w, m, world.gen(t, PURPOSE["noise"]))
            a0, b0 = s.passed(a1[i], b1[i])
            p = world.gen(t, PURPOSE["new"]).permutation(m)
            a0, b0 = a0[p], b0[p]
        else:
            a0, b0 = np.full(m, SHAPE), np.full(m, SHAPE * floor)
        S = world.sse(t, t, x, one)
        z1 = z(a0 + 0.5 * n, b0 + 0.5 * S)
        lw = lw + z1 - z(a0, b0) - constant
        e = float(logsumexp(lw))
        i, q = optimal(np.exp(lw - e), 4 * size.points, world.gen(t, PURPOSE["pick"]).random())       # most of the points weigh nothing
        return e, Cloud((t,), x[i], np.log(q / q.sum()), a0[i], b0[i], S[i], z1[i])

    def moved(c: Cloud, t: int, g) -> Cloud:
        """Resampled and moved by Metropolis steps for the likelihood of all its batches."""
        w, m, of = np.exp(c.lw), size.points, np.array(c.of)
        at = w @ c.x
        r = (c.x - at) * np.sqrt(w)[:, None]
        chol = 2.38 / math.sqrt(d) * np.linalg.cholesky(r.T @ r + 1e-10 * np.eye(d))
        i = systematic(w, m, g)
        x, a0, b0, S, z0, k = c.x[i].copy(), c.a0[i], c.b0[i], c.S[i].copy(), c.z[i].copy(), 0.5 * n * len(of)
        for reach in REACH[:STEPS]:
            y = x + reach * g.standard_normal(x.shape) @ chol.T
            ok = np.flatnonzero(((y >= 0.0) & (y <= BOX)).all(1))
            u = np.log(g.random(m))[ok]
            if not len(ok):
                continue
            S2 = sum_of(world, of, y[ok], one)
            z2 = z(a0[ok] + k, b0[ok] + 0.5 * S2)
            to = u < z2 - z0[ok]
            j = ok[to]
            x[j], S[j], z0[j] = y[j], S2[to], z2[to]
        return Cloud(c.of, x, np.full(m, -math.log(m)), a0, b0, S, z0)

    for t in range(T):
        if not t:
            lz[0], c = born(0, None, None, None)
            H, clouds = Histories(T), [c]
            mean[0], new[0], change[0], labels[0], kept[0] = np.exp(c.lw) @ c.x, 1.0, 1.0, 1.0, 1.0
            continue
        # ---- the variance's law before the batch, from the current labels of all histories
        g = world.gen(t, PURPOSE["pick"] + 10)
        now = np.bincount(H.cloud[np.arange(len(H.w)), H.cur], H.w, len(clouds))
        parts = [(c, now[i] * np.exp(c.lw)) for i, c in enumerate(clouds) if now[i] > 0]
        w = np.concatenate([p for _, p in parts])
        a1, b1 = np.concatenate([c.a0 + 0.5 * n * len(c.of) for c, _ in parts]), np.concatenate([c.b0 + 0.5 * c.S for c, _ in parts])
        fresh, cloud = born(t, w / w.sum(), a1, b1)
        # ---- the batch under every known label
        cut = np.cumsum([0] + [len(c.x) for c in clouds])
        x = np.concatenate([c.x for c in clouds])
        e = np.concatenate([world.sse(t, t, x[i:i + 65536], one) for i in range(0, len(x), 65536)])
        k = np.concatenate([np.full(len(c.x), 0.5 * n * (len(c.of) + 1)) for c in clouds])
        S = np.concatenate([c.S for c in clouds]) + e
        z1 = z(np.concatenate([c.a0 for c in clouds]) + k, np.concatenate([c.b0 for c in clouds]) + 0.5 * S)
        l = np.concatenate([c.lw for c in clouds]) + z1 - np.concatenate([c.z for c in clouds]) - constant
        top = np.maximum.reduceat(l, cut[:-1])
        q = np.exp(l - np.repeat(top, np.diff(cut)))
        whole = np.add.reduceat(q, cut[:-1])
        q /= np.repeat(whole, np.diff(cut))
        evidence, middle = np.append(top + np.log(whole), fresh), np.concatenate([np.add.reduceat(q[:, None] * x, cut[:-1], axis=0), (np.exp(cloud.lw) @ cloud.x)[None]])
        # ---- every continuation of every history: [H, 3, MOST + 1], kinds as in Histories.go
        i, h = np.arange(len(H.w)), H.chance(sticks, t)
        after, by = H.where(goes)
        p = np.zeros((len(i), 3, MOST + 1))
        p[i, 0, H.cur] = 1.0 - h
        p[:, 1:] = h[:, None, None] * after
        to = np.concatenate([H.cloud, np.full((len(i), 1), len(clouds))], 1)                             # the cloud of every label; the new one's is the last
        best = evidence.max()
        weight = H.w[:, None, None] * p * np.where(to >= 0, np.exp(evidence[to] - best), 0.0)[:, None]
        total = weight.sum()
        weight /= total
        lz[t] = best + math.log(total)
        change[t], new[t] = weight[:, 1:].sum(), weight[:, :, MOST].sum()
        mean[t] = np.bincount(np.broadcast_to(to[:, None], weight.shape).ravel() + 1, weight.ravel(), len(clouds) + 2)[1:] @ middle
        # ---- at most `histories` of them, and the clouds that they need
        at, v = optimal(weight.ravel(), size.histories, g.random())
        i, kind, label = np.unravel_index(at, weight.shape)
        old = H.cloud[i, np.minimum(label, MOST - 1)]
        H.go(i, kind, label, v, t, by, len(clouds))
        clouds, h, grown = [*clouds, cloud], np.arange(len(i)), {}
        for r in np.unique(old[label < MOST]):            # these sets now own batch t too
            c, part = clouds[r], slice(cut[r], cut[r + 1])
            u = q[part]
            v = u > 0.0
            u = Cloud((*c.of, t), c.x[v], np.log(u[v]), c.a0[v], c.b0[v], S[part][v], z1[part][v])
            if 1.0 / float((np.exp(2.0 * u.lw)).sum()) < 0.5 * size.points or len(u.x) > size.points and len(u.of) > 2:
                u = moved(u, t, np.random.default_rng([*world.gen(t, PURPOSE["move"]).integers(2 ** 31, size=2), int(r)]))
            grown[r] = len(clouds)
            clouds.append(u)
        known = label < MOST
        H.cloud[h[known], H.cur[known]] = [grown[r] for r in old[known]]
        use, back = np.unique(H.cloud[H.cloud >= 0], return_inverse=True)
        H.cloud[H.cloud >= 0] = back
        clouds = [clouds[r] for r in use]
        labels[t], kept[t] = H.w @ H.k, 1.0 / float((H.w ** 2).sum())
    return Run(mean, lz, change, new, labels, kept, H.path[int(np.argmax(H.w))].tolist(), places, time.process_time() - began)


def sum_of(world, of: np.ndarray, x: np.ndarray, one: np.ndarray) -> np.ndarray:
    """SSE over the batches `of`, by runs of neighbours."""
    ends = np.flatnonzero(np.diff(of) != 1)
    out = np.zeros(len(x))
    for a, b in zip(np.append(0, ends + 1), np.append(ends, len(of) - 1)):
        out += world.sse(int(of[a]), int(of[b]), x, one)
    return out
