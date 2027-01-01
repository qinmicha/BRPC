"""What our filters forecast for a batch before it is seen: theta's predictive law and the residual variance that goes with it.

The finished loops are run, not copied: `watched` takes a loop's source, puts ONE statement in, which hands the state before the batch to `watch`, and compiles it again.  It only reads, and draws from a generator of its
own, so the run is the finished one but for rounding (test_v547.py).

A component is (theta, s^2, weight): y ~ N(f(x, theta), s^2) for a row; s^2 is drawn from the law of the label's variance, an inverse gamma law cut at the floor.  Before batch t
    POP, SW   every history goes on with its label, returns to another or starts a new one, by its own probabilities before the batch; a known label gives its cloud and its variance's law, a new one the uniform law or T_t
              and the variance's law that it would start with.  SW is POP without a population, which is SW to the last bit (v5.46)
    mix       with 1 - h the present regime, its theta moved by the walk of its motion class; with h a new one from the jump law: uniform, the stored clouds, their broad law
The chance of a change before the batch is in both."""
from __future__ import annotations

import inspect
from types import SimpleNamespace

import numpy as np
from scipy.special import gammainc, gammaincinv

from tools.recall_fast import filters as Q
from tools.recall_fast.filters import own
from tools.recall_learn.filters import walk
from tools.recall_multi.model import move, systematic
from tools.recall_noise import filters as F
from tools.recall_pop import pop
from tools.recall_prior.laws import Broad
from tools.recall_several.filters import BOX, Settings
from tools.recall_several.streams import NOISE
from tools.recall_switch.arms import SIZE

from . import fail, scores

KNOWN, NEW, CLOUD, PURPOSE = 2000, 1000, 500, 547         # components in each of two sets: of the known labels; of each law of a new one; of each stored cloud in `mix`; of the generator
GOES, STICKS = "hdp", "shared"


def watched(f, after: str, more: str):
    """f with `more` behind the line `after` of its source."""
    text = inspect.getsource(f)
    if text.count(after) != 1:
        fail(f"{f.__name__}: {text.count(after)} lines {after!r}")
    names = dict(f.__globals__)
    exec(compile(text.replace(after, after + more), f"{inspect.getsourcefile(f)}, watched", "exec"), names)
    return names[f.__name__]


POP = watched(pop.run, "            p[:, :, MOST] -= p[:, :, MOST + 1]\n", "        watch(t, p, H, clouds, laws[t], s, w, a1, b1)\n")
MIX = watched(F.run, "        s.start(t, w, a1, b1)\n", "        if t:\n            watch(t, h, J, s, th, w, k, a1, b1, a)\n")


def variance(a: np.ndarray, b: np.ndarray, floor: float, g) -> np.ndarray:
    """A draw of s^2 ~ IG(a, b) cut to s^2 >= floor for every pair, as in recall_noise.filters: Learned.after."""
    u, x = g.random(len(a)), b / floor
    p = gammainc(a, x)
    low = p < 1e-200
    return np.where(low, floor * u ** (-1.0 / np.maximum(a - x, 1.0)), b / gammaincinv(a, np.where(low, 0.5, np.maximum(u * p, 1e-300))))


def drawn(law: Broad, n: int, g) -> np.ndarray:
    """n draws of the Student t, those outside the box again."""
    out, chol = [], np.linalg.cholesky(law.scale)
    while sum(map(len, out)) < n:
        x = law.at + g.standard_normal((2 * n, law.d)) @ chol.T / np.sqrt(g.chisquare(law.freedom, 2 * n) / law.freedom)[:, None]
        out.append(x[((x >= 0.0) & (x <= BOX)).all(1)])
    return np.concatenate(out)[:n]


class Forecaster:
    """Takes the components of batch t and keeps its scores; rows: one dict a batch from batch 1 on; change [batches]: the chance of a change before the batch."""

    def __init__(self, st, key):
        self.st, self.key, self.rows, self.change = st, key, [], []

    def score(self, t: int, parts, floor: float, g) -> None:
        """parts() draws [(theta, a, b, mass)], equal weights within one; asked twice, for two independent sets."""
        sets = []
        for _ in range(2):
            some = [v for v in parts() if v[3] > 0.0]
            x, a, b = (np.concatenate([v[i] for v in some]) for i in range(3))
            w = np.concatenate([np.full(len(v[0]), v[3] / len(v[0])) for v in some])
            if t != len(self.rows) + 1 or abs(w.sum() - 1.0) > 1e-6:
                fail(f"batch {t}: forecast number {len(self.rows) + 1}, whole mass {w.sum()}")
            sets.append((self.st.fam.ysim(self.st.X[t], x), np.sqrt(variance(a, b, floor, g))[:, None], w))
        self.rows.append(scores.mixture(sets, self.st.Y[t], g))

    def started(self, n: int, s, w, a1, b1, g) -> tuple:
        """(a, b) of n regimes that begin after the last batch, as the filters start them."""
        i = g.permutation(systematic(w / w.sum(), n, g))
        return s.passed(a1[i], b1[i])

    def pop(self, t, p, H, clouds, law, s, w, a1, b1) -> None:
        g, d, n = np.random.default_rng([*self.key, PURPOSE, t]), self.st.fam.dth, self.st.X.shape[1]
        q = H.w[:, None] * p.sum(1)                       # [histories, labels and the new ones]
        known = H.cloud >= 0
        mass = np.bincount(H.cloud[known], q[:, :pop.MOST][known], len(clouds))
        self.change.append(float(H.w @ p[:, 1:].sum((1, 2))))
        lw = np.concatenate([m * np.exp(c.lw) for m, c in zip(mass, clouds)])
        lw /= lw.sum()
        x, a, b = (np.concatenate([f(c) for c in clouds]) for f in (lambda c: c.x, lambda c: c.a0 + 0.5 * n * len(c.of), lambda c: c.b0 + 0.5 * c.S))

        def parts() -> list:
            i = systematic(lw, KNOWN, g)
            out = [(x[i], a[i], b[i], mass.sum()), (g.uniform(0.0, BOX, (NEW, d)), *self.started(NEW, s, w, a1, b1, g), q[:, pop.MOST].sum())]
            return out if law is None else [*out, (drawn(law.broad, NEW, g), *self.started(NEW, s, w, a1, b1, g), q[:, pop.MOST + 1].sum())]
        self.score(t, parts, s.floor, g)

    def mix(self, t, h, J, s, th, w, k, a1, b1, a) -> None:
        g, d = np.random.default_rng([*self.key, PURPOSE, t]), self.st.fam.dth
        self.change.append(float(h))

        def parts() -> list:
            i = systematic(w, KNOWN, g)
            x = th[i].copy()
            for j in np.unique(k[i]):
                if j:
                    x[k[i] == j] = walk(x[k[i] == j], a.scales[j] * BOX, g)
            out = [(x, a1[i], b1[i], 1.0 - h), (g.uniform(0.0, BOX, (NEW, d)), *self.started(NEW, s, w, a1, b1, g), h * J.new)]
            if J.broad:
                out.append((drawn(J.T, NEW, g), *self.started(NEW, s, w, a1, b1, g), h * J.broad))
            for law, q in ((J.clouds[c].law, float(J.each[c])) for c in J.used):
                out.append((move(law[g.integers(len(law), size=CLOUD)], 0.0, BOX, g), *self.started(CLOUD, s, w, a1, b1, g), h * q))
            return out
        self.score(t, parts, s.floor, g)


def student(labels):
    """pop.student, with the law itself for the draws."""
    f = pop.student(labels)
    if f is not None:
        f.broad = Broad(labels)
    return f


def run(st, family: str, arm: str, rep: int) -> dict:
    """arm: POP, SW, `mix learned`; family: the world, as in v5.46."""
    ahead = Forecaster(st, [st.seed, rep, "ABDE".index(st.cell[0])])
    if arm in ("POP", "SW"):
        z = SIZE[family]["ordinary"]
        r = own(POP, watch=ahead.pop)(Q.world(st, family, Settings()._replace(start=z.start), rep, exact=False), GOES, STICKS, z, NOISE ** 2, fit=student if arm == "POP" else pop.nobody)
    elif arm == "mix learned":
        loop = own(Q.run, F=SimpleNamespace(**{**vars(F), "run": own(MIX, watch=ahead.mix)}))
        r = loop(Q.world(st, family, Settings(), rep), "mix", "learned", NOISE ** 2)
    else:
        fail(f"no arm {arm}")
    return dict(scores.columns(ahead.rows), theta=r.mean.tolist(), change=ahead.change, evidence=float(r.lz.sum()), seconds=r.seconds)
