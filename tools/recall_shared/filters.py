"""The particle filter of v5.24 with the shared error taken out of the responses (docs/notes/v527_spec.md, "The method under test").

The filter itself is tools/recall_multi/filters.run for the arms G0, GM and R2, batch for batch and random number for random number (test_v527 t_same).  Added:
    births      every particle carries the batch in which its regime was born (a jump); a segment ends when more than half of the posterior mass was born after its start, and the next one
                starts in the batch in which most of that mass was born.  An arm that is told the change points uses them.
    archive     every closed segment goes to shared.Archive with its RAW responses
    likelihood  batch t is weighted with y_t - b^(X_t) and s_t^2 = max(noise^2 + v, min SSE of the corrected rows / rows); where the stream's noise is given: noise^2 + v
    forecast    of batch t from the state after t - 1, for EVERY arm: mean of f over 128 particles + b^ + a ridge fit of the open segment's own residuals
b^ and v used at batch t come from segments closed before t."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Callable, List, Optional

import numpy as np

from tools.recall_multi import streams as S
from tools.recall_multi.filters import ATOMS, JUMP_PROFILE, M_PRIOR, MEMORY, START, STAY, STORE, TAKES, Settings, generator, store
from tools.recall_multi.jump import guided
from tools.recall_multi.model import H, Likelihood, move, normalised, systematic

from .shared import Archive, Basis, ridge, size_of

FORECAST, THIN, OWN = 8, 128, 10                          # purpose of a generator beyond v5.24's eight; particles of a forecast; cosines per input of the open segment's fit


@dataclass
class Run:
    mean: np.ndarray                                     # [batches, d], posterior mean after the batch
    forecast: np.ndarray                                 # [batches, rows], made before the batch (nan: batch 0)
    shown: np.ndarray                                    # [batches, rows], b^ on the batch's rows
    s2: np.ndarray                                       # [batches], the noise variance of the likelihood
    v: np.ndarray                                        # [batches]
    rho: np.ndarray                                      # [batches]
    starts: np.ndarray                                   # [batches], first batch of the open segment
    jump_mass: np.ndarray
    n: np.ndarray                                        # model.Likelihood's counts
    archive: Optional[Archive]
    seconds: float


def forecast_of(basis: Basis, st, t: int, start: int, th: np.ndarray, cloud: np.ndarray, b: Callable, noise: float) -> np.ndarray:
    """th: the mean, whose residuals over the open segment are fitted; cloud: the particles whose mean response is the simulator's part."""
    X, y = st.X[start:t].reshape(-1, st.fam.dx), st.Y[start:t].reshape(-1)
    r, Phi = y - st.fam.ysim(X, th)[0] - b(X), basis(X, OWN)
    u = ridge(Phi.T @ Phi, Phi.T @ r, size_of(float(np.mean(r * r)), noise ** 2), noise ** 2)
    return st.fam.ysim(st.X[t], cloud).mean(0) + b(st.X[t]) + basis(st.X[t], OWN) @ u


def corrected(st, t: int, b: np.ndarray, v: float, noise: float) -> tuple:
    """(responses, s_t^2) of batch t with b^ taken out."""
    y, floor = st.Y[t] - b, noise ** 2 + v
    return y, S.noise_rule(st.fam, st.X[t], y, math.sqrt(floor)) if st.searched else floor


def segment_end(born: np.ndarray, w: np.ndarray, start: int) -> Optional[int]:
    """First batch of the next segment, or None while the open one goes on.  It ends when MORE than half of the posterior mass was born after `start`; the next one begins in the batch in which
    most of that mass was born."""
    later = born > start
    return int(np.argmax(np.bincount(born[later], weights=w[later]))) if w[later].sum() > 0.5 else None


def run(st, a: Settings, rep: int = 0, archive: Optional[Archive] = None, given: Optional[Callable] = None, noise: float = 0.2) -> Run:
    """archive: an empty shared.Archive for an arm with the correction.  given(X, t): the true b, for the reference arm that is told it."""
    if a.proposal != "profile" or a.memory not in (None, "prior") or a.restart not in (None, "prior"):
        raise ValueError("only v5.24's G0, GM and R2 are carried over")
    fam, lo, hi, T, change = st.fam, st.fam.lo, st.fam.hi, len(st.X), st.change
    view = replace(st, Y=st.Y.copy(), s2=st.s2.copy())    # what the likelihood sees; batch t is written before it is read
    like, basis = Likelihood(view), Basis(fam.dx, OWN)
    gen = lambda t, purpose: generator(st, rep, a.size, t, purpose)
    out = Run(np.empty((T, st.d)), np.full(st.Y.shape, np.nan), np.zeros(st.Y.shape), view.s2, np.zeros(T), np.zeros(T), np.zeros(T, int), np.full(T, np.nan), like.n, archive, 0.0)
    clouds: List[np.ndarray] = []
    start, th, w, born = 0, None, None, None

    def b_of(X, t: int) -> np.ndarray:
        return given(X, t) if given else archive.b(X) if archive is not None and archive.active else np.zeros(len(X))

    def close(end: int) -> None:
        nonlocal start
        if archive is not None:
            archive.close(st.X[start:end].reshape(-1, fam.dx), st.Y[start:end].reshape(-1), out.mean[end - 1], (start, end))
        start = end

    for t in range(T):
        if t:
            cloud = th[systematic(w, THIN, gen(t, FORECAST))]
            out.forecast[t] = forecast_of(basis, st, t, start, out.mean[t - 1], cloud, lambda X: b_of(X, t), noise)
        told = bool(a.restart and change[t])
        if told:
            close(t)
        if given or (archive is not None and archive.active):
            out.shown[t] = b_of(st.X[t], t)
            if archive is not None:
                out.v[t], out.rho[t] = archive.v, archive.rho
            view.Y[t], view.s2[t] = corrected(st, t, out.shown[t], out.v[t], noise)
        if t == 0 or told:
            s = guided(like, t, a.start, gen(t, START))
            th, (w, _), born = s.theta, normalised(s.logv), np.full(a.start, t)
        else:
            before, g = (th, w), gen(t, STAY)
            of = systematic(w, a.stay, g)
            th = move(th[of], lo, hi, g)
            parts, births = [(th, like.log(t, th) + math.log((1.0 - H) / a.stay))], [born[of]]
            m = M_PRIOR if a.memory and clouds else 0.0
            s = guided(like, t, a.jump, gen(t, JUMP_PROFILE))
            parts.append((s.theta, s.logv + math.log(H * (1.0 - m))))
            if m:
                old = move(np.concatenate(clouds), lo, hi, gen(t, MEMORY))
                parts.append((old, like.log(t, old) + math.log(H * m / len(old))))
            births.append(np.full(sum(len(p) for p, _ in parts[1:]), t))
            th, born = np.concatenate([p for p, _ in parts]), np.concatenate(births)
            w, _ = normalised(np.concatenate([l for _, l in parts]))
            out.jump_mass[t] = w[a.stay:].sum()
            if a.memory and out.jump_mass[t] > TAKES:
                clouds = store(clouds, before[0][systematic(before[1], ATOMS, gen(t, STORE))])
        out.mean[t] = w @ th
        end = None if a.restart else segment_end(born, w, start)
        if end is not None:
            close(end)
        out.starts[t] = start
    out.seconds = like.seconds()
    return out
