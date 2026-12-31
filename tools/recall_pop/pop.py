"""POP: SW (tools/recall_switch/switch.py, module text) in which a new label is born in one of two ways, from the uniform law U or from a population law T (docs/notes/borrow_method6.md, section 2).

    ORIGIN    U-born: theta uniform on the box, as in SW.  T-born: theta ~ T_b, b the batch of the birth, a law fixed by the batches before b.  The origin is a flag of the label in its history, never forgotten
    SHARE     given a new label, T-born with chance (1 + T-born ones so far) / (2 + births so far), a Beta(1, 1) law counted in every history as the changes are; births that had a T to come from are counted
    T_b       `Broad` of tools/recall_prior/laws.py, the law of `mix`: a normal law of the labels' thetas with one pseudo-label at the centre that has the box's variance, integrated out, a Student t cut to the box.
              Fitted before batch b to the labels of the heaviest history that own at least LEAST batches, each with its cloud's mean and covariance: one law for all histories.  None: births are U-born, uncounted
    CLOUDS    one for every set of batches AND origin.  A U-born label's is SW's.  A T-born label's has the prior T_b, b the first batch of the set: its weights at the birth carry log(V T_b), V the box's volume, at the same
              places, and its moves accept by the likelihood times T_b.  Everything SW takes from a cloud, evidence, theta and the variance's law, is taken from the label's own
    WHY TWO   T_b could be left to weights V T_b on SW's cloud, evaluated when they are needed: the same model, and no simulator run more.  On two development streams of five parameters those weights left an
              effective 22 (A) and 302 (B) of the points in the median, and once about 1: the uniform posterior after a batch of 4 rows is wide, T_b is narrow, and SW's moves do not know T_b
Without a population (`fit` gives None) every number is SW's, to the last bit.  The loop is SW's, written again because births, readings and flags reach into all of it; what did not change is imported."""
from __future__ import annotations

import math
import time
from typing import Callable, List, NamedTuple, Optional

import numpy as np
from scipy.special import gammaln, logsumexp

from tools.recall_fast import kernels as K
from tools.recall_fast.filters import Learned
from tools.recall_multi.model import systematic
from tools.recall_noise.filters import SHAPE
from tools.recall_prior.laws import Broad
from tools.recall_several.filters import BOX
from tools.recall_switch.switch import GOES, LARGE, MOST, PURPOSE, REACH, STEPS, STICKS, Histories, Size, optimal, sum_of          # noqa: F401

from . import fail

LEAST = 2                                                 # batches that a label needs to be counted in T
U, T_ = 0, 1                                              # the origins


class Cloud(NamedTuple):
    of: tuple                                             # the batches
    x: np.ndarray                                         # [points, d]
    lw: np.ndarray                                        # [points], log weights under the uniform prior, normalised
    a0: np.ndarray
    b0: np.ndarray
    S: np.ndarray
    z: np.ndarray
    lt: Optional[np.ndarray]                              # [points], log(V T_b); None: a U-born label's


class Label(NamedTuple):
    mean: np.ndarray
    cov: np.ndarray


class Run(NamedTuple):
    mean: np.ndarray                                      # as in switch.Run, down to `best`
    lz: np.ndarray
    change: np.ndarray
    new: np.ndarray                                       # [batches], both origins
    labels: np.ndarray
    kept: np.ndarray
    best: list
    places: np.ndarray
    seconds: float
    born: np.ndarray                                      # [batches], P(z_t is new and T-born)
    share: np.ndarray                                     # [batches], mean chance that the next birth is T-born, after the batch
    origins: list                                         # of the labels of the heaviest history at the end


class Flagged(Histories):
    """flag [H, MOST], the origins; births, popular [H]: births that had a T, and T-born ones.  `take` copies them with everything else."""

    def __init__(self, T: int, fixed: Optional[float] = None):
        super().__init__(T)
        self.fixed = np.full(1, np.nan if fixed is None else fixed)          # [H], the chance if it is not learned
        self.flag, self.births, self.popular = np.zeros((1, MOST), int), np.zeros(1), np.zeros(1)

    def share(self) -> np.ndarray:
        return np.where(np.isnan(self.fixed), (1.0 + self.popular) / (2.0 + self.births), self.fixed)


def student(labels: List[Label]) -> Optional[Callable]:
    """The law T from the labels known, as its log density [points] -> [points] on the box; None: no label yet."""
    if not labels:
        return None
    law = Broad(labels)
    return lambda x: np.log(np.maximum(law.density(x), 1e-300))


def nobody(labels) -> None:
    """No population: SW."""
    return None


def run(world, goes: str, sticks: str, size: Size, floor: float, law=Learned, fit: Callable = student, share: Optional[float] = None) -> Run:
    """One run over the whole stream.  fit(labels) -> the log density of T, or None; it is asked before every batch but the first.
    share: a fixed chance that a birth is T-born, in the place of the learned one."""
    if goes not in GOES or sticks not in STICKS:
        fail(f"no setting {goes}, {sticks}")
    fixed = share
    began, T, d, n = time.process_time(), world.T, world.d, world.rows
    s, H, clouds, one, volume = law(world, floor), None, [], np.ones(world.T), d * math.log(BOX)
    mean, lz, change, new, labels, kept, born_t, share = np.zeros((T, d)), *np.zeros((7, T))
    places, laws = np.zeros(T, int), {}
    constant = 0.5 * n * math.log(2.0 * math.pi)

    def z(a, b):
        return gammaln(a) + K.log_lower(a, b / floor) - a * np.log(b)

    def tilt(b: int, x: np.ndarray) -> np.ndarray:
        """log(V T_b)"""
        return volume + laws[b](x)

    def born(t: int, w, a1, b1) -> list:
        """[(log evidence, cloud)] of batch t under a new label, U-born and, if there is a T_t, T-born, from the same places.  w, a1, b1: the variance's law just before it."""
        s.start(t, w, a1, b1)
        v = world.sample(t, size.tries - world.a.jump if t else size.start - world.a.start)
        places[t] = len(v.logv)
        if places[t] != (size.tries if t else size.start):
            fail(f"batch {t}: {places[t]} places drawn, not those of {size}")
        ok = np.isfinite(v.logv)
        x, m = v.theta[ok], int(ok.sum())
        lw = v.logv[ok] - world.log(t, x)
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
        out = []
        for lt in (None, tilt(t, x)) if laws.get(t) else (None,):
            l = lw if lt is None else lw + lt
            e = float(logsumexp(l))
            i, q = optimal(np.exp(l - e), 4 * size.points, world.gen(t, PURPOSE["pick"]).random())       # most of the points weigh nothing
            out.append((e, Cloud((t,), x[i], np.log(q / q.sum()), a0[i], b0[i], S[i], z1[i], None if lt is None else lt[i])))
        return out

    def moved(c: Cloud, g) -> Cloud:
        """switch.py: moved, for the cloud's own prior."""
        w, m, of = np.exp(c.lw), size.points, np.array(c.of)
        at = w @ c.x
        r = (c.x - at) * np.sqrt(w)[:, None]
        chol = 2.38 / math.sqrt(d) * np.linalg.cholesky(r.T @ r + 1e-10 * np.eye(d))
        i = systematic(w, m, g)
        x, a0, b0, S, z0, k = c.x[i].copy(), c.a0[i], c.b0[i], c.S[i].copy(), c.z[i].copy(), 0.5 * n * len(of)
        lt = None if c.lt is None else c.lt[i].copy()
        for reach in REACH[:STEPS]:
            y = x + reach * g.standard_normal(x.shape) @ chol.T
            ok = np.flatnonzero(((y >= 0.0) & (y <= BOX)).all(1))
            u = np.log(g.random(m))[ok]
            if not len(ok):
                continue
            S2 = sum_of(world, of, y[ok], one)
            z2 = z(a0[ok] + k, b0[ok] + 0.5 * S2)
            more = 0.0 if lt is None else tilt(c.of[0], y[ok])
            to = u < z2 - z0[ok] + (0.0 if lt is None else more - lt[ok])
            j = ok[to]
            x[j], S[j], z0[j] = y[j], S2[to], z2[to]
            if lt is not None:
                lt[j] = more[to]
        return Cloud(c.of, x, np.full(m, -math.log(m)), a0, b0, S, z0, lt)

    def known() -> List[Label]:
        """The labels of the heaviest history that own LEAST batches, each by its own cloud."""
        h, out = int(np.argmax(H.w)), []
        for k in range(H.k[h]):
            c = clouds[H.cloud[h, k]]
            if len(c.of) >= LEAST:
                w = np.exp(c.lw)
                m = w @ c.x
                out.append(Label(m, ((c.x - m) * w[:, None]).T @ (c.x - m)))
        return out

    for t in range(T):
        if not t:
            (lz[0], c), = born(0, None, None, None)
            H, clouds = Flagged(T, fixed), [c]
            mean[0], new[0], change[0], labels[0], kept[0], share[0] = np.exp(c.lw) @ c.x, 1.0, 1.0, 1.0, 1.0, 0.5
            continue
        laws[t] = fit(known())
        there = laws[t] is not None
        # ---- the variance's law before the batch, from the current labels of all histories
        g = world.gen(t, PURPOSE["pick"] + 10)
        now = np.bincount(H.cloud[np.arange(len(H.w)), H.cur], H.w, len(clouds))
        parts = [(c, now[i] * np.exp(c.lw)) for i, c in enumerate(clouds) if now[i] > 0]
        w = np.concatenate([p for _, p in parts])
        a1, b1 = np.concatenate([c.a0 + 0.5 * n * len(c.of) for c, _ in parts]), np.concatenate([c.b0 + 0.5 * c.S for c, _ in parts])
        births = born(t, w / w.sum(), a1, b1)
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
        evidence = np.append(top + np.log(whole), [e for e, _ in births])
        middle = np.concatenate([np.add.reduceat(q[:, None] * x, cut[:-1], axis=0), [np.exp(c.lw) @ c.x for _, c in births]])
        # ---- every continuation of every history: [H, 3, MOST + 2], kinds as in Histories.go; the last columns: a new label, U-born and T-born
        i, h = np.arange(len(H.w)), H.chance(sticks, t)
        after, by = H.where(goes)
        p = np.zeros((len(i), 3, MOST + 1 + there))     # without a T the shapes, and so the rounding of the sums, are SW's
        p[i, 0, H.cur] = 1.0 - h
        p[:, 1:, :MOST + 1] = h[:, None, None] * after
        if there:
            p[:, :, MOST + 1] = p[:, :, MOST] * H.share()[:, None]
            p[:, :, MOST] -= p[:, :, MOST + 1]
        to = np.concatenate([H.cloud, np.tile(len(clouds) + np.arange(1 + there), (len(i), 1))], 1)              # the cloud of every label; the new ones' are the last
        best = evidence.max()
        weight = H.w[:, None, None] * p * np.where(to >= 0, np.exp(evidence[to] - best), 0.0)[:, None]
        total = weight.sum()
        weight /= total
        lz[t] = best + math.log(total)
        change[t], new[t], born_t[t] = weight[:, 1:].sum(), weight[:, :, MOST:].sum(), weight[:, :, MOST + 1:].sum()
        mean[t] = np.bincount(np.broadcast_to(to[:, None], weight.shape).ravel() + 1, weight.ravel(), len(clouds) + len(births) + 1)[1:] @ middle
        # ---- at most `histories` of them, and the clouds that they need
        at, v = optimal(weight.ravel(), size.histories, g.random())
        i, kind, label = np.unravel_index(at, weight.shape)
        old, popular, first = H.cloud[i, np.minimum(label, MOST - 1)], label == MOST + 1, label >= MOST
        H.go(i, kind, np.minimum(label, MOST), v, t, by, len(clouds))
        h, grown = np.arange(len(i)), {}
        H.flag[h[first], H.cur[first]] = popular[first]
        H.cloud[h[popular], H.cur[popular]] = len(clouds) + 1
        clouds = [*clouds, *(c for _, c in births)]
        H.births, H.popular = H.births + (first & there), H.popular + popular
        for r in np.unique(old[~first]):                  # these sets now own batch t too
            c, part = clouds[r], slice(cut[r], cut[r + 1])
            u = q[part]
            v = u > 0.0
            u = Cloud((*c.of, t), c.x[v], np.log(u[v]), c.a0[v], c.b0[v], S[part][v], z1[part][v], None if c.lt is None else c.lt[v])
            if 1.0 / float((np.exp(2.0 * u.lw)).sum()) < 0.5 * size.points or len(u.x) > size.points and len(u.of) > 2:
                u = moved(u, np.random.default_rng([*world.gen(t, PURPOSE["move"]).integers(2 ** 31, size=2), int(r)]))
            grown[r] = len(clouds)
            clouds.append(u)
        H.cloud[h[~first], H.cur[~first]] = [grown[r] for r in old[~first]]
        use, back = np.unique(H.cloud[H.cloud >= 0], return_inverse=True)
        H.cloud[H.cloud >= 0] = back
        clouds = [clouds[r] for r in use]
        laws = {b: laws[b] for b in {c.of[0] for c in clouds} if b in laws}
        labels[t], kept[t], share[t] = H.w @ H.k, 1.0 / float((H.w ** 2).sum()), H.w @ H.share()
    h = int(np.argmax(H.w))
    return Run(mean, lz, change, new, labels, kept, H.path[h].tolist(), places, time.process_time() - began, born_t, share, H.flag[h, :H.k[h]].tolist())
