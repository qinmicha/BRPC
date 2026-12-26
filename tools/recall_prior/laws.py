"""The laws J_t that v5.32 compares (docs/notes/v532_spec.md, binding), everything in box units: theta in [0, BOX]^d.

    J_t = a_0 U + sum_k a_k S_k + b T        U uniform, S_k = stored cloud k moved once by v5.24's kernel, T = one broad law fitted to all clouds (Broad); all of it U while nothing is stored
    reset (1, 0, 0)   pooled (1/2, 0, 1/2)   last (1/2, all 1/2 on the newest cloud, 0)   ours (1/2, 1/(2C) each, 0)   both (1/4, 1/(2C) each, 1/4)
    ihmm    a_0 and a_k learned from the passages between the states (States)
    oracle  as `ours`, except in the first batch of a true regime (Teller)

Memory is what a filter owns of it: the archive, the states and the closures.  It gets clouds and the filter's own probabilities.  A true level reaches a filter through Teller alone, and only the
arm `oracle` has one."""
from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Optional

import numpy as np
from scipy.special import gammaln

from tools.recall_multi.filters import CLOUDS, M_PRIOR, SAME_REGIME
from tools.recall_several.filters import BOX, cloud_density

from . import fail

ARMS = ("reset", "pooled", "last", "ours", "ihmm", "oracle", "both")
NAMING = ("last", "ours", "ihmm", "oracle", "both")       # arms that say which regime it is
CONCENTRATIONS = tuple((a, g) for a in (0.25, 1.0, 4.0, 16.0, 64.0) for g in (0.25, 1.0, 4.0, 16.0))
SURE = 0.95                                               # weight of the cloud that the oracle is told
NEW = -1                                                  # the oracle is told that the level is new
START = -1                                                # the state before the first regime
TAG, DRAWS = 532, 40000                                   # of Broad's truncation constant
TINY = 1e-12


class Cloud(NamedTuple):
    state: int
    mean: np.ndarray                                      # [d]
    cov: np.ndarray                                       # [d, d]
    law: np.ndarray                                       # particles: atoms [ATOMS, d]; grid: S_k as masses [points]


class Closure(NamedTuple):
    batch: int                                            # after which it was recorded; its cloud serves from the next one on
    first: int
    last: int
    state: int


class Broad:
    """T: the predictive law of the next regime if the regimes' means are draws from one normal law (normal-inverse-Wishart, one pseudo-regime at the centre with the box's own variance),
    Student t cut to the box.  The mass inside the box is a mean over DRAWS fixed draws."""

    def __init__(self, clouds: List[Cloud]):
        M = np.array([c.mean for c in clouds])
        (C, d), mean = M.shape, M.mean(0)
        centre, own = np.full(d, BOX / 2.0), M - mean
        psi = np.eye(d) * BOX ** 2 / 12.0 + sum(c.cov for c in clouds) + own.T @ own + C / (C + 1.0) * np.outer(mean - centre, mean - centre)
        self.d, self.freedom, self.at = d, C + 3, (centre + M.sum(0)) / (C + 1.0)
        self.scale = psi * (C + 2.0) / ((C + 1.0) * self.freedom)
        chol = np.linalg.cholesky(self.scale)
        self.inverse, g = np.linalg.inv(chol), np.random.default_rng([TAG, 0])
        x = self.at + g.standard_normal((DRAWS, d)) @ chol.T / np.sqrt(g.chisquare(self.freedom, DRAWS) / self.freedom)[:, None]
        self.inside = float(((x >= 0.0) & (x <= BOX)).all(1).mean())
        self.log0 = (gammaln(0.5 * (self.freedom + d)) - gammaln(0.5 * self.freedom) - 0.5 * d * math.log(self.freedom * math.pi) - float(np.log(np.diag(chol)).sum()) - math.log(self.inside))

    def density(self, x: np.ndarray) -> np.ndarray:
        """At points of the box [n, d]."""
        return np.exp(self.log0 - 0.5 * (self.freedom + self.d) * np.log1p((((x - self.at) @ self.inverse.T) ** 2).sum(1) / self.freedom))


class States:
    """The rule of `ihmm`.  n[j][k] = recorded passages from state j to k.  Out of j the weight of k is n_jk + a beta_k, 0 for k = j, that of a new state a beta_new, with beta_k = m_k / (sum m + g),
    beta_new = g / (sum m + g), m_k = the number of j with n_jk > 0.  A passage from a state to itself, recorded as such or made by a merger, is no passage: it counts neither in n nor in m.  An
    HDP-inspired plug-in, no sampler.
    The pairs (a, g) are weighted by RETROSPECTIVE evidence on the sequence of closed states: when a regime of state k is closed after one of state j, a pair gets the weight that its rule, with the
    counts of that moment, gives to k out of j.  j is the hard label of the regime closed before.  These are not the probabilities that were served at the birth of the regime: those were averaged
    over the filter's uncertainty about j, with the counts of that time."""

    def __init__(self):
        self.n: Dict[int, Dict[int, int]] = {}
        self.now, self.logs = START, np.zeros(len(CONCENTRATIONS))

    def merge(self, old: int, k: int) -> None:
        """State `old` is one with k from now on."""
        for row in self.n.values():
            if old in row:
                row[k] = row.get(k, 0) + row.pop(old)
        for i, v in self.n.pop(old, {}).items():
            row = self.n.setdefault(k, {})
            row[i] = row.get(i, 0) + v
        self.n.get(k, {}).pop(k, None)
        self.now = k if self.now == old else self.now

    def out_of(self, j: Optional[int], states: List[int], a: float, g: float) -> np.ndarray:
        """[new, *states] out of state j; None: a state without passages of its own."""
        tables = np.array([sum(row.get(k, 0) > 0 for row in self.n.values()) for k in states], float)
        whole, row = tables.sum() + g, self.n.get(j, {}) if j is not None else {}
        w = np.array([a * g / whole, *(row.get(k, 0) + a * m / whole for k, m in zip(states, tables))])
        if j in states:
            w[1 + states.index(j)] = 0.0
        return w / w.sum()

    def weights(self, states: List[int], who: np.ndarray) -> np.ndarray:
        """[new, *states], averaged over who = P(the present regime is none of them, each of them) and over the pairs."""
        q = np.exp(self.logs - self.logs.max())
        return sum(v * sum(p * self.out_of(j, states, a, g) for p, j in zip(who, (None, *states)) if p > 0.0) for v, (a, g) in zip(q / q.sum(), CONCENTRATIONS))

    def passage(self, k: int, states: List[int], known: bool) -> None:
        """A regime of state k has been closed.  states: those of the archive it met; known: k is one of them."""
        if states and self.now not in (START, k):
            j = self.now if self.now in states else None
            self.logs += [math.log(max(self.out_of(j, states, a, g)[1 + states.index(k) if known else 0], TINY)) for a, g in CONCENTRATIONS]
        if self.now != k:
            row = self.n.setdefault(self.now, {})
            row[k] = row.get(k, 0) + 1
        self.now = k


class Served(NamedTuple):
    """The jump law of one batch."""
    clouds: List[Cloud]
    new: float                                            # a_0
    each: np.ndarray                                      # [clouds], a_k
    broad: float                                          # b
    T: Optional[Broad]

    @property
    def used(self) -> List[int]:
        return [i for i, v in enumerate(self.each) if v > 0.0]

    def fresh(self, x: np.ndarray) -> np.ndarray:
        """The density a_0 U + b T: the part that names no regime."""
        return self.new * BOX ** -x.shape[1] + (self.broad * self.T.density(x) if self.broad else 0.0)

    def density(self, x: np.ndarray, columns: int) -> tuple:
        """(log J(x) [n], the probability [n, columns] that a regime born at x is fresh, column 0, or comes from state k, column 1 + k)."""
        parts = np.zeros((len(x), columns))
        parts[:, 0] = self.fresh(x)
        if self.used:
            S = cloud_density(x, [self.clouds[i].law for i in self.used])
            for c, i in enumerate(self.used):
                parts[:, 1 + self.clouds[i].state] = self.each[i] * S[:, c]
        J = np.maximum(parts.sum(1), 1e-300)
        return np.log(J), parts / J[:, None]


class Memory:
    def __init__(self, arm: str):
        if arm not in ARMS:
            fail(f"no arm {arm}")
        self.arm, self.clouds, self.closures, self.states, self.T, self.next = arm, [], [], States(), None, 0
        self.alias = {}                                   # {a merged state: the one it is part of now}

    def root(self, k: int) -> int:
        while k in self.alias:
            k = self.alias[k]
        return k

    def serve(self, who: np.ndarray, told: Optional[int] = None) -> Served:
        """who [columns]: the filter's probability that the present regime is fresh or of state k; told: the oracle's news of this batch."""
        C, m = len(self.clouds), M_PRIOR
        new, each, broad = 1.0, np.zeros(C), 0.0
        if C and self.arm == "pooled":
            new, broad = 1.0 - m, m
        elif C and self.arm == "last":
            new, each[-1] = 1.0 - m, m
        elif C and self.arm == "both":
            new, each, broad = (1.0 - m) / 2.0, np.full(C, m / C), (1.0 - m) / 2.0
        elif C and self.arm == "ihmm":
            states = [c.state for c in self.clouds]
            of = np.array([self.root(k) for k in range(len(who) - 1)])           # a regime born from a merged state is one of the surviving state
            p = np.array([who[1:][of == k].sum() for k in states])
            w = self.states.weights(states, np.array([max(1.0 - p.sum(), 0.0), *p]))
            new, each = float(w[0]), w[1:]
        elif C and self.arm == "oracle" and told is not None:
            if told != NEW:
                new, each = 1.0 - SURE, np.array([SURE * (c.state == told) for c in self.clouds])
        elif C and self.arm in ("ours", "oracle"):
            new, each = 1.0 - m, np.full(C, m / C)
        return Served(self.clouds, new, each, broad, self.T if broad else None)

    def close(self, batch: int, first: int, last: int, mean: np.ndarray, cov: np.ndarray, law: np.ndarray) -> None:
        """A regime of these batches is stored.  Clouds with a mean within SAME_REGIME in every coordinate are replaced; the nearest one's state is the regime's."""
        far = [float(np.abs(c.mean - mean).max()) for c in self.clouds]
        hit = sorted((v, c.state) for v, c in zip(far, self.clouds) if v <= SAME_REGIME)
        k = hit[0][1] if hit else self.next
        self.next += not hit
        for _, old in hit[1:]:
            self.states.merge(old, k)
            self.alias[old] = k
        self.states.passage(k, [c.state for c in self.clouds], bool(hit))
        self.clouds = ([c for v, c in zip(far, self.clouds) if v > SAME_REGIME] + [Cloud(k, mean, cov, law)])[-CLOUDS:]
        self.closures.append(Closure(batch, first, last, k))
        self.T = Broad(self.clouds) if self.arm in ("pooled", "both") else None


def levels_of(closures: List[Closure], truth: np.ndarray, t: int) -> Dict[int, int]:
    """{state: true level}, as known before batch t: the level of most batches of the last regime that left the state's cloud.  truth [batches]: levels >= 0."""
    return {c.state: int(np.bincount(truth[c.first:c.last + 1]).argmax()) for c in closures if c.batch < t}


class Teller:
    """What the oracle is told: in the first batch of a true regime, the opening one excluded, whether its level is new (NEW), else the state of the cloud nearest to the truth among those that this
    level left; None, no news, if there is none, and in every other batch.  News comes at the true boundary, so it tells the time of the change too, although it forces no jump."""

    def __init__(self, theta: np.ndarray, segments):
        self.theta, self.first, self.truth = theta, {a: o for a, _, o in segments}, np.concatenate([np.full(n, o) for _, n, o in segments])

    def __call__(self, t: int, memory: Memory) -> Optional[int]:
        if not t or t not in self.first:
            return None
        level = self.first[t]
        if level not in self.truth[:t]:
            return NEW
        known = levels_of(memory.closures, self.truth, t)
        of = [(float(np.abs(c.mean - self.theta[t]).max()), c.state) for c in memory.clouds if known[c.state] == level]
        return min(of)[1] if of else None
