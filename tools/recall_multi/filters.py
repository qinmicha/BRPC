"""The particle filter under test (docs/notes/v524_spec.md, "The filter under test"; docs/notes/v524_derivation.md, sections 4 and 10).

One batch:   stay    systematic ancestors, moved by K, weights (1 - h) L_t / M
             jump    the batch's jump sample (jump.py), weights h v_j, times 1 - m where memory is a prior and there are stored clouds
             memory  as PRIOR only: every atom of every cloud moved once by K, weights h m L_t / (clouds x atoms)
The sum of all weights is the batch's evidence.  A flat start is the jump sample itself.  A cloud, 256 systematic atoms of the posterior BEFORE a batch whose jump part
(uniform and memory) takes more than half of the posterior mass, serves from the next batch on.

Random numbers: every batch and every purpose has a generator of its own, indexed by stream, repetition, size of the run, batch and purpose.  So filters with the same
proposal have the same jump sample in every batch, two filters differ only from the batch on in which their models or budgets do, and nothing depends on later batches."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import List, Optional, Sequence

import numpy as np

from .jump import blind, guided
from .model import H, Likelihood, move, normalised, systematic
from .streams import LETTERS, TAG

ATOMS, SAME_REGIME, CLOUDS, TAKES = 256, 0.15, 24, 0.5    # atoms per cloud; clouds this near are one; most clouds; the jump part's share that stores
M_PRIOR = 0.5                                             # m
STAY, JUMP_PROFILE, JUMP_STUDENT, JUMP_MEMORY, JUMP_BLIND, START, MEMORY, STORE = range(8)      # purposes of a generator


@dataclass(frozen=True)
class Settings:
    stay: int = 4096
    jump: int = 512
    start: int = 4096                                    # points of a start from the prior
    proposal: str = "profile"                            # profile | student | blind
    memory: Optional[str] = None                         # None | "proposal" | "prior"
    restart: Optional[str] = None                        # None | "prior": from the prior at every given change | "identity": from the regime's own last posterior
    size: int = 1                                        # of the run: indexes its random numbers

    def larger(self, stay: int = 16, points: int = 8) -> "Settings":
        """The same arm with more stay particles and more points in every jump sample; the clouds are part of the model and keep their atoms."""
        return replace(self, stay=stay * self.stay, jump=points * self.jump, start=points * self.start, size=self.size * stay)


@dataclass
class Run:
    mean: np.ndarray                                     # [batches, d], posterior means after the batch
    lz: np.ndarray                                       # [batches], log evidence of the batch given the past
    jump_mass: np.ndarray                                # [batches], share of the jump part (nan at a start)
    stored: np.ndarray                                   # [batches], True where a cloud was stored
    n: np.ndarray                                        # [batches, costs] (model.Likelihood)
    seconds: float
    archives: List[list]                                 # the clouds that served in every batch


def generator(st, rep: int, size: int, t: int, purpose: int) -> np.random.Generator:
    return np.random.default_rng([TAG + 1, LETTERS.index(st.family), st.d, st.seed, rep, size, t, purpose])


def store(archive: Sequence[np.ndarray], cloud: np.ndarray) -> list:
    """The archive with the new cloud in place of those whose mean is within SAME_REGIME of its own; at most CLOUDS, the oldest go first."""
    m = cloud.mean(0)
    return ([c for c in archive if np.abs(c.mean(0) - m).max() > SAME_REGIME] + [cloud])[-CLOUDS:]


def run(st, a: Settings, rep: int = 0, archives: Optional[Sequence[list]] = None) -> Run:
    """One run of an arm.  archives [batches]: clouds that are given instead of the run's own; then nothing is stored."""
    like, lo, hi, T, change = Likelihood(st), st.fam.lo, st.fam.hi, len(st.X), st.change
    gen = lambda t, purpose: generator(st, rep, a.size, t, purpose)
    means, lz, taken, stored, served = np.empty((T, st.d)), np.empty(T), np.full(T, np.nan), np.zeros(T, bool), []
    own, ends, th, w = [], {}, None, None

    def sample(t: int, n: int, start: bool, clouds=()):
        if a.proposal == "blind":
            return blind(like, t, n, gen(t, START if start else JUMP_BLIND))
        if clouds:
            return guided(like, t, n, gen(t, JUMP_MEMORY), clouds=clouds)
        return guided(like, t, n, gen(t, START if start else JUMP_STUDENT if a.proposal == "student" else JUMP_PROFILE), a.proposal)

    for t in range(T):
        clouds = [] if a.memory is None else own if archives is None else archives[t]
        served.append(list(clouds))
        regime = int(st.order[t // st.length])
        if t == 0 or (a.restart and change[t]):
            if a.restart == "identity" and regime in ends:
                g = gen(t, STAY)
                th = move(ends[regime][systematic(np.full(ATOMS, 1.0 / ATOMS), a.start, g)], lo, hi, g)
                lw = like.log(t, th) - math.log(a.start)
            else:
                s = sample(t, a.start, True)
                th, lw = s.theta, s.logv
            w, lz[t] = normalised(lw)
        else:
            before, g = (th, w), gen(t, STAY)
            th = move(th[systematic(w, a.stay, g)], lo, hi, g)
            parts = [(th, like.log(t, th) + math.log((1.0 - H) / a.stay))]
            m = M_PRIOR if a.memory == "prior" and clouds else 0.0
            s = sample(t, a.jump, False, clouds if a.memory == "proposal" else ())
            parts.append((s.theta, s.logv + math.log(H * (1.0 - m))))
            if m:
                old = move(np.concatenate(clouds), lo, hi, gen(t, MEMORY))
                parts.append((old, like.log(t, old) + math.log(H * m / len(old))))
            th = np.concatenate([p for p, _ in parts])
            w, lz[t] = normalised(np.concatenate([v for _, v in parts]))
            taken[t] = w[a.stay:].sum()
            if a.memory and archives is None and taken[t] > TAKES:
                own, stored[t] = store(own, before[0][systematic(before[1], ATOMS, gen(t, STORE))]), True
        means[t] = w @ th
        if a.restart == "identity" and (t + 1) % st.length == 0:
            ends[regime] = th[systematic(w, ATOMS, gen(t, STORE))]
    return Run(means, lz, taken, stored, like.n, like.seconds(), served)
