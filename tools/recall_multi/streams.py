"""The streams of v5.24, stage 1 (docs/notes/v524_spec.md, "Streams").  20 rows per batch, eight inputs, noise sd 0.2, box [0, 3]^d.

    S  sharp           5 regimes x 3 visits x 10 batches in random order, none twice in a row; responses from the simulator; s_t = 0.2
    N  near-returns    S of the same seed, number for number, with theta shifted by 0.10 in every coordinate at every return, sign at random, reversed where the shift
                       would leave the box
    U  unseen only     15 regimes, one visit each; else as S
    D  discrepant      the design of S; responses from the family's truth f(x; phi), target theta* = its L2 projection, s_t^2 = max(0.2^2, min SSE_t / rows)
    F  factorised      as S with the factorised family (d inputs); it checks the filter against an exact one at d = 5

A stream is a function of (family, d, seed) and of the design; every purpose has a generator of its own."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field

import numpy as np

from calib.recall.dim_screen import min_sse

from .model import Factorised, Family

LETTERS = "SDNUF"
TAG = 524


@dataclass(frozen=True)
class Design:
    regimes: int = 5
    visits: int = 3
    unseen: int = 15                                     # regimes of family U
    length: int = 10                                     # batches per visit
    rows: int = 20
    inputs: int = 8
    noise: float = 0.2
    apart: float = 0.15                                  # largest coordinate difference of two regimes, at least
    near: float = 0.10


@dataclass
class Stream:
    family: str
    seed: int
    fam: Family
    X: np.ndarray                                        # [batches, rows, inputs]
    Y: np.ndarray                                        # [batches, rows]
    theta: np.ndarray                                    # [batches, d], the target
    s2: np.ndarray                                       # [batches], the noise variance of every filter's likelihood
    order: np.ndarray                                    # [segments], the regime's name
    length: int
    searched: int = 0                                    # 1: s2 needs a search in every batch
    search_seconds: float = 0.0
    info: dict = field(default_factory=dict)

    @property
    def d(self) -> int:
        return self.fam.dth

    @property
    def cell(self) -> str:
        return f"{self.family}{self.d}"

    @property
    def name(self) -> str:
        return f"{self.cell}_{self.seed}"

    @property
    def change(self) -> np.ndarray:
        """True at the first batch of every segment but the first."""
        t = np.arange(len(self.X))
        return (t % self.length == 0) & (t > 0)

    @property
    def digest(self) -> str:
        h = hashlib.sha256(f"{self.name} {self.length} {self.fam.letter}".encode())
        for a in (self.X, self.Y, self.theta, self.s2, self.order):
            h.update(np.ascontiguousarray(a).tobytes())
        return h.hexdigest()


def generator(family: str, d: int, seed: int, *purpose: int) -> np.random.Generator:
    return np.random.default_rng([TAG, LETTERS.index(family), int(d), int(seed), *purpose])


def visit_order(regimes: int, visits: int, rng) -> np.ndarray:
    while True:
        order = rng.permutation(np.repeat(np.arange(regimes), visits))
        if (np.diff(order) != 0).all():
            return order


def far(th: np.ndarray, others, apart: float) -> bool:
    return all(np.abs(th - o).max() >= apart for o in others)


def sharp_regimes(k: int, d: int, ds: Design, rng) -> np.ndarray:
    """k regimes uniform on the whole box, redrawn while closer than ds.apart to an earlier one."""
    out = []
    while len(out) < k:
        th = rng.uniform(0.0, 3.0, d)
        if far(th, out, ds.apart):
            out.append(th)
    return np.array(out)


def discrepant_regimes(k: int, fam: Family, ds: Design, rng) -> tuple:
    """(phi, theta*, squared norm of the discrepancy) of k regimes: phi as in the independent review, ambiguous or extreme projections redrawn."""
    phis, ths, gaps = [], [], []
    while len(phis) < k:
        phi = (float(rng.uniform(1.5, 3.0)), rng.uniform(5.0, 9.5, fam.dth), 5.0)
        th, info = fam.theta_star(phi)
        if info["gap_rel"] >= 0.2 and (th >= 0.2).all() and (th <= 2.8).all() and far(th, ths, ds.apart):
            phis.append(phi)
            ths.append(th)
            gaps.append(float(info["J1"]))
    return phis, np.array(ths), gaps


MEAN_SEEDS = range(9700, 9712)
FAMILY_MEAN = {3: (1.8975, 1.8548, 1.8632), 5: (1.8651, 1.8142, 1.8221, 1.8436, 1.9318)}         # family_mean(d), sixty regimes, standard errors 0.03 to 0.04


def family_mean(d: int) -> np.ndarray:
    """The mean target theta* of family D over the regimes of twelve development streams: a constant guess that needs knowledge no arm has (Amendment 2)."""
    ds = Design()
    return np.concatenate([discrepant_regimes(ds.regimes, Family(max(ds.inputs, d), d), ds, generator("D", d, s, 0))[1] for s in MEAN_SEEDS]).mean(0)


def shifted(th: np.ndarray, sign: np.ndarray, near: float) -> np.ndarray:
    """theta + near x sign, the sign reversed where that would leave the box."""
    new = th + near * sign
    return np.where((new < 0.0) | (new > 3.0), th - near * sign, new)


def noise_rule(fam: Family, X: np.ndarray, y: np.ndarray, noise: float) -> float:
    """The project's rule: s_t^2 = max(noise^2, min SSE_t / rows)."""
    return max(noise ** 2, min_sse(fam, X, y) / len(y))


def make(family: str, d: int, seed: int, ds: Design = Design()) -> Stream:
    fam = Factorised(d) if family == "F" else Family(max(ds.inputs, d), d)
    base = "S" if family == "N" else family              # a near-return stream is the sharp one of the same seed, shifted at the returns
    r_theta, r_order, r_x, r_eps, r_sign = (generator(base, d, seed, k) for k in range(5))
    phis, info = None, {}
    if family == "U":
        regimes, order = sharp_regimes(ds.unseen, d, ds, r_theta), np.arange(ds.unseen)
    else:
        if family == "D":
            phis, regimes, gaps = discrepant_regimes(ds.regimes, fam, ds, r_theta)
            info = dict(discrepancy=gaps)
        else:
            regimes = sharp_regimes(ds.regimes, d, ds, r_theta)
        order = visit_order(ds.regimes, ds.visits, r_order)
    level = regimes[order].copy()
    if family == "N":
        for i in np.flatnonzero(returns(order)):
            level[i] = shifted(level[i], r_sign.choice([-1.0, 1.0], d), ds.near)
    T, theta = len(order) * ds.length, np.repeat(level, ds.length, 0)
    X = np.array([fam.draw_x(ds.rows, r_x) for _ in range(T)])
    clean = np.array([fam.truth(X[t], phis[order[t // ds.length]]) if phis else fam.ysim(X[t], theta[t])[0] for t in range(T)])
    Y = clean + ds.noise * r_eps.standard_normal(clean.shape)
    t0 = time.process_time()
    s2 = np.array([noise_rule(fam, X[t], Y[t], ds.noise) for t in range(T)]) if phis else np.full(T, ds.noise ** 2)
    return Stream(family, int(seed), fam, X, Y, theta, s2, order, ds.length, int(bool(phis)), time.process_time() - t0 if phis else 0.0, info)


# ------------------------------------------------------------------------------------------------------------ windows
def returns(order: np.ndarray) -> np.ndarray:
    """True for the segments whose regime has been visited before."""
    return np.array([o in order[:i] for i, o in enumerate(order)])


def windows(order: np.ndarray, length: int, early: int = 2) -> dict:
    """The batches of every window (specification, "Scoring"): masks over the stream."""
    seg, lag = np.repeat(np.arange(len(order)), length), np.tile(np.arange(length), len(order))
    back, later = returns(order)[seg], seg > 0
    first = later & ~back
    return dict(W0=seg == 0, W1=first & (lag < early), W2=back & (lag < early), W3=first & (lag >= early), W4=back & (lag >= early), W5=later)
