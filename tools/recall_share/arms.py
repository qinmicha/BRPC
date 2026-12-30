"""What a job of v5.40 computes on one stream, as plain numbers for its record.  An arm of ours is a prior and a noise law of v5.36, "mix learned" (tools/recall_noise), or v5.40's `pool`; theta is in box units.

    reset   a new regime comes from U, uniform on the box
    mix     1/4 U + 1/2 over the stored regimes + 1/4 T, T one broad law fitted to all stored regimes: the main prior
    pool    1/4 U + 3/4 T: borrows as much and names no regime.  v5.32's `pooled` has 1/2 + 1/2, so its law is served here with other masses, nothing else
The filter is v5.36's own code but for one thing.  Its places for a new regime come from v5.24's `profile` proposal, products of one-dimensional conditionals: here, where the parameters interact, that
proposal is ten times less efficient than on the first family.  v5.24's other one, `student`, Student t about the least-squares fits (tools/recall_multi/jump.py), takes its place in all arms, with fits from 256 places, not 512.  The weights
divide by the proposal's density, so the target stays.  Its draws outside the box have weight zero, but the filter puts them through the simulator all the same, where a far one overflows (exp(-t3 ..) at
t3 = -65) and makes every mean nan.  They are moved to the middle of the box here, with weight zero as before: this changes no other number."""
from __future__ import annotations

import contextlib

import numpy as np

from tools.recall_multi.filters import M_PRIOR
from tools.recall_multi.jump import UNIFORM, Sample, Student, explore, weighted_draws
from tools.recall_noise import filters as F
from tools.recall_noise.arms import of_run
from tools.recall_prior.filters import JUMPED
from tools.recall_prior.laws import Memory
from tools.recall_several.filters import BOX, LARGE, Settings
from tools.recall_several.streams import NOISE
from tools.recall_versus.arms import AGAIN, clipped                          # noqa: F401

from . import streams as S
from .motion import large, paper                         # noqa: F401

PRESENT, CANDIDATE = "mix rule", "mix learned"            # the main method, and the same with learned noise, on which the owner has not decided
NOISES = ("rule", "learned")
ARMS = tuple(f"{p} {q}" for q in NOISES for p in ("reset", "mix", "pool"))
SEARCH = (2048, 256)                                      # places looked at in a batch, and how many of the best the least-squares fits start from
BORROWED = 1.0 - (1.0 - M_PRIOR) / 2.0                    # the mass of `mix` outside U: 3/4
REPETITIONS, MORE = 2, 1                                  # ordinary runs, numbers 0 and 1; large ones, number 2


class Several(F.Several):
    def sample(self, t: int, more: int):
        g = self.gen(t, JUMPED)
        v = weighted_draws(self.like, t, Student(*explore(self.like, t, g, *SEARCH)), UNIFORM["student"], self.a.jump + more if t else self.a.start, g)
        return Sample(np.where(np.isfinite(v.logv)[:, None], v.theta, BOX / 2.0), v.logv)


class Pool(Memory):
    """v5.32's memory of the arm `pooled` with the mass BORROWED on T."""

    def serve(self, who, told=None):
        J = super().serve(who, told)
        return J._replace(new=1.0 - BORROWED, broad=BORROWED) if J.broad else J


@contextlib.contextmanager
def pooling():
    """v5.36's filter with the prior `pool`, for the time of one run; its own names are put back whatever happens."""
    own = F.Memory
    F.PRIORS["pool"], F.Memory = "pooled", Pool
    try:
        yield
    finally:
        del F.PRIORS["pool"]
        F.Memory = own


def one(st, prior: str, noise: str, a: Settings, rep: int) -> F.Run:
    with pooling() if prior == "pool" else contextlib.nullcontext():
        return F.run(Several(st, a, rep), prior, noise, NOISE ** 2)


def numbers(st, prior: str, noise: str, a: Settings, rep: int) -> dict:
    """The numbers of a run for the record; archive [batches], how many regimes are stored after each batch."""
    r = one(st, prior, noise, a, rep)
    with pooling() if prior == "pool" else contextlib.nullcontext():
        return dict(of_run(r, prior, r.mean, st.theta, st.info["segments"], BOX), archive=[len(v) for v in r.stored[1:]] + [len(r.clouds)])


def about(st, u: S.Unit) -> dict:
    return dict(unit=list(u), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in st.info["segments"]])


def ours(st, u: S.Unit, settings: Settings = Settings(), large: dict = LARGE, more: int = MORE) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and what is known of the stream."""
    return dict(about(st, u), told=st.info["told"].tolist(), rule=st.s2.tolist(), drawn=st.info["drawn"], runs={k: [numbers(st, *k.split(), settings, n) for n in range(REPETITIONS)] for k in ARMS},
                large={k: [numbers(st, *k.split(), settings._replace(**large), REPETITIONS + n) for n in range(more)] for k in ARMS})
