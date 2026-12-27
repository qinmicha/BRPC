"""The filter of v5.33 (docs/notes/v533_spec.md, binding): v5.31's (tools/recall_several/filters.py: samples, likelihood, moves, paths, random numbers), with the evidence of evidence.py about which
stored regime is back.  One loop for the three rules and the reference `mix`; the references `reset` and `pooled` are v5.32's (tools/recall_prior/filters.py).

    NEW       guided places, weight h p(q) a_0 v c_t;   every atom of every cloud moved once, weight h p(q) a_k G_k L_t / ATOMS c_t
    CUT       c_t = (mass of these births with every G_k = 1) / (their mass): the evidence about the error says WHICH regime was born, never WHETHER one was.  cut=False leaves it out, for the check
    BUDGET    tries(a, t) places for a new regime, a function of the batch number alone, the same in every arm, reference and archive: the ATOMS C atoms count, the rest are guided places.
              `reset` and `pooled` have no atoms (Fixed).  extra=False: jump guided places and the atoms, as v5.31's `learn`
    PARTICLE  v5.31's, and the probabilities that its regime was new or came from state k (origin), and has the error of closure j (back).  Both are functions of theta at birth and of the law served
              then; a Metropolis step, whose target has the bracket of the batch of birth, makes them again
A theta is judged by the error's evidence at its birth alone.  Nobody is told a change, a level or an error."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from tools.recall_learn.filters import Counts, share
from tools.recall_multi.filters import ATOMS, CLOUDS, SAME_REGIME
from tools.recall_multi.jump import guided
from tools.recall_multi.model import Likelihood, move, normalised, systematic
from tools.recall_prior.filters import Several, spreads
from tools.recall_prior.laws import Closure
from tools.recall_several import filters as F5
from tools.recall_several.filters import BOX, LARGE, WINDOW, Settings, vectors          # noqa: F401
from tools.recall_static.filters import LEAST, STEP, Regimes

from .evidence import Entry, Errors, Kept, Served

ANCESTORS, METROPOLIS, JUMPED, MEMORY, STORED, FORECAST = F5.ANCESTORS, F5.METROPOLIS, F5.JUMPED, F5.MEMORY, F5.STORED, F5.FORECAST


class Run(NamedTuple):
    mean: np.ndarray                                      # [batches, d]
    lz: np.ndarray                                        # [batches], log pseudo-evidence of the batch given the past
    hazard: np.ndarray                                    # [batches], h_t
    stored: list                                          # [batches] of the states in the archive that the batch's law could name
    now: np.ndarray                                       # [batches, columns], after batch t: mass of the births at t, column 0 new, 1 + k from state k
    before: np.ndarray                                    # the same of the births at t - 1
    present: np.ndarray                                   # the same of all births
    error: np.ndarray                                     # [batches, 2], after batch t: mass of the births at t, at t - 1, that have the error of a stored regime
    closures: list                                        # recall_prior.laws.Closure
    changes: int                                          # recorded ones, short regimes too
    clouds: list                                          # means of the archive at the end
    pred: dict                                            # {name: [batches, rows]}, nan in batch 0
    seconds: float


class State(NamedTuple):
    """recall_several.filters.State, what the forecast of batch t sees, and the errors that may be back."""
    theta: np.ndarray
    birth: np.ndarray
    w: np.ndarray
    born: np.ndarray
    k: np.ndarray
    F: np.ndarray
    now: np.ndarray
    scales: tuple
    memory: float
    served: list
    closed: list
    rng: object
    back: np.ndarray                                      # [particles, closures ..]
    rho: float


def tries(a: Settings, t: int) -> int:
    """All places tried for a new regime in batch t > 0: jump + 2 ATOMS for every cloud that an archive CAN hold by then, since a stored regime has `shortest` batches at least and they do not overlap.
    So no arm has fewer than jump + ATOMS C guided places."""
    return a.jump + 2 * ATOMS * min(CLOUDS, t // a.shortest)


class Fixed(Several):
    """v5.32's world of an arm that draws no atoms, with this budget in place of its own."""

    def sample(self, t: int, more: int):
        return super().sample(t, tries(self.a, t) - self.a.jump if t else 0)


def archived(entries: list, state: int, mean: np.ndarray, atoms: np.ndarray, kept: Kept) -> tuple:
    """(the archive with the new cloud, the next unused state).  v5.24's store: clouds with a mean within SAME_REGIME are replaced; the new one takes the nearest one's state and all their closures."""
    far = [float(np.abs(e.mean - mean).max()) for e in entries]
    hit = sorted((v, e.state) for v, e in zip(far, entries) if v <= SAME_REGIME)
    mine = tuple(k for v, e in zip(far, entries) if v <= SAME_REGIME for k in e.kept) + (kept,)
    return ([e for v, e in zip(far, entries) if v > SAME_REGIME] + [Entry(hit[0][1] if hit else state, mean, atoms, mine)])[-CLOUDS:], state + (not hit)


def run(st, rho: float, a: Settings = Settings(), rep: int = 0, forecast=None, extra: bool = True, cut: bool = True, errors: tuple = None, broad: bool = False) -> Run:
    """One run over the whole stream.  forecast: forecast.Apart(), or None.  errors: a fixed (kernel, tau^2), for the check against the grid.
    broad: `mix` (evidence.py), with rho = 0."""
    began, X, (T, rows, _), d, K = time.process_time(), st.X, st.X.shape, st.d, len(a.scales)
    like, counts, reg, law, columns = Likelihood(st), Counts(a), Regimes(a.shortest), Errors(errors), 2 + T // a.shortest
    gen = lambda t, purpose: np.random.default_rng([F5.TAG, d, st.seed, rep, t, purpose])
    entries, unused, closed, closures, served, laws, kept = [], 0, [], [], [], {}, {}
    mean, lz, hazard, scale, pred, error = np.zeros((T, d)), np.zeros(T), np.zeros(T), np.zeros((T, K)), {}, np.zeros((T, 2))
    now, before, present = np.zeros((3, T, columns))

    def look(t: int, x: np.ndarray) -> tuple:
        """(log L_t, responses)"""
        f = st.fam.ysim32(X[t], x)
        r = st.Y[t].astype(np.float32)[None] - f
        return -0.5 * (r * r).sum(1, dtype=np.float64) / st.s2[t], f

    for t in range(T):
        if t and forecast is not None:
            seen = [([e.atoms for e in J.entries], [[k.closure for k in e.kept] for e in J.entries]) for J in served]
            for name, f in forecast(st, t, State(th, birth, w, born, k, F, resp, a.scales, a.memory, seen, closed, gen(t, FORECAST), back, rho)).items():
                pred.setdefault(name, np.full(st.Y.shape, np.nan))[t] = f
        h, p, parts = counts.hazard(t), counts.law(), []
        J = Served(st, t, entries, closed, a.memory, rho, law, broad)
        hazard[t] = h
        served.append(J)
        F = np.zeros((0, WINDOW - 1, rows), np.float32)

        def born_now(x: np.ndarray, lw: np.ndarray, l: np.ndarray, f: np.ndarray) -> None:
            """New points with the weights they would have if there were one q: one particle for every q."""
            n, (lj, o, e) = len(x), J.density(x, columns)
            parts.append((np.tile(x, (K, 1)), (lw + np.log(p)[:, None]).ravel(), np.full(n * K, t), np.repeat(np.arange(K), n), np.tile(l + lj, K), np.tile(f, (K, 1)), np.tile(x, (K, 1)),
                          np.tile(o, (K, 1)), np.tile(e, (K, 1))))

        if t:
            g, mass, still = gen(t, ANCESTORS), np.bincount(k, w, K), k == 0
            spread = spreads(w[still], th[still], born[still])                                          # the constant regimes' own, before the resampling
            i, lw, new = [], [], []
            for j, n in enumerate(share(mass, a.stay, a.floor)):
                if mass[j] <= 0:
                    continue
                of = np.flatnonzero(k == j)
                at, l = of[systematic(w[of], n, g)], np.zeros(n)
                x = th[at]
                if j:
                    x, l, q = F5.guided_move(st, t, x, a.scales[j] * BOX, g)
                    at = at[q]
                i.append(at), lw.append(math.log(mass[j] / n) + l), new.append(x)
            i, lw, x = (np.concatenate(v) for v in (i, lw, new))
            longer, old = np.zeros((len(i), WINDOW, rows), np.float32), i < len(kept["F"])
            longer[old, :-1], longer[:, -1] = kept["F"][i[old]], resp[i]
            F, th, born, past, k, birth, origin, back = longer[:, 1:], x, born[i], past[i], k[i], birth[i], origin[i], back[i]
            z = np.flatnonzero(k == 0)
            if len(z) and vectors(th[z]) < a.distinct * len(z):
                g, bz, new, ready, again = gen(t, METROPOLIS), born[z], th[z].copy(), {}, (origin[z].copy(), back[z].copy())
                e = g.standard_normal(new.shape)
                for b in np.unique(bz):
                    of = bz == b
                    new[of] += STEP / math.sqrt(d) * e[of] @ np.linalg.cholesky(spread.get(b, np.zeros((d, d))) + LEAST ** 2 * np.eye(d)).T
                inside, there, u = ((new >= 0.0) & (new <= BOX)).all(1), np.full(len(z), -np.inf), np.log(g.random(len(z)))
                for b in np.unique(bz[inside]):
                    of = np.flatnonzero(inside & (bz == b))
                    f = st.fam.ysim32(X[b:t].reshape(-1, X.shape[2]), new[of])
                    r = st.Y[b:t].reshape(-1).astype(np.float32)[None] - f
                    lj, again[0][of], again[1][of] = served[b].density(new[of], columns)
                    there[of] = -0.5 * (r * r).astype(np.float64) @ np.repeat(1.0 / st.s2[b:t], rows) + lj
                    ready[b] = of, f.reshape(len(of), t - b, rows)
                ok = u < there - past[z]
                for b, (of, f) in ready.items():         # an accepted theta has the past responses of its own path
                    n = min(t - b, WINDOW - 1)
                    F[z[of[ok[of]]], WINDOW - 1 - n:] = f[ok[of], t - b - n:]
                th[z[ok]] = birth[z[ok]] = new[ok]
                past[z[ok]], origin[z[ok]], back[z[ok]] = there[ok], again[0][ok], again[1][ok]
            l, f = look(t, th)
            parts.append((th, lw + math.log(1.0 - h) + l, born, k, past + l, f, birth, origin, back))
        s = guided(like, t, (tries(a, t) - ATOMS * len(entries) if extra else a.jump) if t else a.start, gen(t, JUMPED))
        l, f = look(t, s.theta)
        fresh = s.logv + np.log(h * J.fresh(s.theta) * BOX ** d)
        if entries:
            x = move(np.concatenate([e.atoms for e in entries]), like.lo, like.hi, gen(t, MEMORY))
            lx, fx = look(t, x)
            whole = lx + math.log(h * J.each / ATOMS)
            seen = whole + np.concatenate([J.gain(i, x[i * ATOMS:(i + 1) * ATOMS]) for i in range(len(entries))])
            c = normalised(np.concatenate([fresh, whole]))[1] - normalised(np.concatenate([fresh, seen]))[1] if cut and rho else 0.0
            born_now(s.theta, fresh + c, l, f)
            born_now(x, seen + c, lx, fx)
        else:
            born_now(s.theta, fresh, l, f)
        th, lw, born, k, past, resp, birth, origin, back = (np.concatenate(v) for v in zip(*parts))
        w, lz[t] = normalised(lw)
        mean[t], scale[t], laws[t], present[t] = w @ th, np.bincount(k, w, K), (th, w), w @ origin
        for i, (into, b) in enumerate(((now, t), (before, t - 1))):
            of = born == b
            into[t], error[t, i] = w[of] @ origin[of], w[of] @ back[of].sum(1)
        kept = dict(kept, F=F)
        kept[t] = F5.paths(w, born, k, F, resp, t)
        first, end = reg.start, reg.closed(t, np.bincount(born, w, t + 1))
        counts.n += reg.start != first
        if end is not None:
            counts.c = counts.c + scale[end]
            n, (x, v) = min(end - first + 1, WINDOW), laws[end]
            atoms, c = x[systematic(v, ATOMS, gen(t, STORED))], F5.Closure(first, end, (end - n + 1, end), F5.Paths(kept[end].f[:, -n:], kept[end].mass[:, -n:]))
            entries, unused = archived(entries, unused, atoms.mean(0), atoms, Kept(len(closed), c))
            closed = [*closed, c]
            closures.append(Closure(t, first, end, entries[-1].state))
        for b in [b for b in laws if b < reg.start - 1]:
            del laws[b], kept[b]                         # no closure needs it any more
    return Run(mean, lz, hazard, [[e.state for e in J.entries] for J in served], now, before, present, error, closures, counts.n, [e.mean for e in entries], pred, time.process_time() - began)
