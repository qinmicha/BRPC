"""The simulator rows of v5.19, stage 1 (specification docs/notes/v519_spec.md): the 1,600 training rows, the physical box, the response scale, the
folds, and the artificial responses of development runs.

Rows: factory_aggregated.npz, 2,000 simulator runs (W, R, M1, M2, Q; theta = CustomerLbd in whole minutes 1 .. 30; y = NetRevenue in dollars), split
as the frozen network's training code splits them (train_test_split, test_size 0.2, random_state 0).  training() gives the 1,600; the other 400 come
only from held_out(), which the runner calls after the choice has been frozen.  No physical row: the only data file this package opens is that npz,
and the physical box is written down here from the design ranges.

Response scale: z = sign(y) log(1 + |y| / c), c = median |y| of the non-zero responses, then (z - mean) / sd with the population sd.  Every fit has
the scale of its own training rows.  Errors and theta displacements of ALL candidates are measured on one common scale, that of the 1,600 rows, which
is the frozen network's (Scale.fit(training().y)); it is a unit of measurement and no fit sees it, except the final one, whose rows are those 1,600."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple, Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NPZ = "factory_aggregated.npz"
N_ROWS, N_TRAIN, TEST_SHARE, SPLIT_STATE = 2000, 1600, 0.2, 0
BOX_LO = np.array([10.0, 50.0, 1.0, 1.0, 50.0])          # W 10-15, R 50-100, M1 and M2 1-3, Q 50-100, ends included
BOX_HI = np.array([15.0, 100.0, 3.0, 3.0, 100.0])
LEVELS = np.arange(1, 31)                                # minutes
ARTIFICIAL_TAG = 5190                                    # default_rng([seed, tag]): the artificial responses


class Rows(NamedTuple):
    """X [n, 5] = (W, R, M1, M2, Q), theta [n] in minutes, y [n] in dollars, id [n] = row numbers of the npz."""
    X: np.ndarray
    theta: np.ndarray
    y: np.ndarray
    id: np.ndarray

    def take(self, index) -> "Rows":
        return Rows(*(v[index] for v in self))


class Scale(NamedTuple):
    """The response transform (module text)."""
    c: float
    mean: float
    sd: float

    @classmethod
    def fit(cls, y) -> "Scale":
        y = np.asarray(y, float)
        c = float(np.median(np.abs(y[y != 0])))
        z = signed_log(y, c)
        return cls(c, float(z.mean()), float(z.std()))

    def of(self, y) -> np.ndarray:
        """Dollars -> standardised."""
        return (signed_log(y, self.c) - self.mean) / self.sd

    def dollars(self, u) -> np.ndarray:
        """Standardised -> dollars."""
        z = np.asarray(u, float) * self.sd + self.mean
        return np.sign(z) * self.c * np.expm1(np.abs(z))

    def to(self, other: "Scale", u) -> np.ndarray:
        """Standardised here -> standardised there, through dollars; the same numbers if the two scales are one."""
        return np.asarray(u, float) if other == self else other.of(self.dollars(u))


def signed_log(y, c: float) -> np.ndarray:
    y = np.asarray(y, float)
    return np.sign(y) * np.log1p(np.abs(y) / c)


def in_box(X) -> np.ndarray:
    X = np.asarray(X, float)
    return np.all((X >= BOX_LO) & (X <= BOX_HI), axis=1)


# ------------------------------------------------------------------------------------------------------------ rows
def _rows(held: bool, artificial_seed: Optional[int]) -> Rows:
    from sklearn.model_selection import train_test_split
    ids = train_test_split(np.arange(N_ROWS), test_size=TEST_SHARE, random_state=SPLIT_STATE, shuffle=True)[int(held)]
    with np.load(ROOT / NPZ, allow_pickle=False) as z:
        X, theta = z["X"].astype(float), z["theta"].astype(float).reshape(-1)
        y = z["y"].astype(float).reshape(-1) if artificial_seed is None else artificial(X, theta, artificial_seed)
    if X.shape != (N_ROWS, 5) or not (np.isin(theta, LEVELS).all() and np.isfinite(X).all() and np.isfinite(y).all()):
        raise SystemExit(f"recall_emulator: {NPZ} does not hold {N_ROWS} finite rows at whole minutes {LEVELS[0]}-{LEVELS[-1]}")
    return Rows(X[ids], theta[ids], y[ids], ids)


def training(artificial_seed: Optional[int] = None) -> Rows:
    """The 1,600 training rows in the order of the split.  artificial_seed: a development run's; the responses in the file are then not even read."""
    return _rows(False, artificial_seed)


def held_out(artificial_seed: Optional[int] = None) -> Rows:
    """The other 400 rows: descriptive, and only after the choice is frozen (run_v519.report_job is the only caller)."""
    return _rows(True, artificial_seed)


def artificial(X, theta, seed: int, corner: float = 8.0, noise: float = 0.01) -> np.ndarray:
    """Responses of a made-up factory for development (nothing in it is fitted to the simulator): customers come at rate a = 1 / theta, the slowest of
    three stations serves at most b = min(2 / W, 16 M1 / (17 W), M2 / W), the line serves s = (a^-p + b^-p)^(-1/p) (p = corner: how sharply it
    saturates), every lost customer costs; dollars over 14,400 min.  Then relative noise of sd `noise` on the sales."""
    W, R, M1, M2, Q = np.asarray(X, float).T
    a, b = 1.0 / np.asarray(theta, float), np.minimum(np.minimum(2.0 / W, 16.0 * M1 / (17.0 * W)), M2 / W)
    s = (a ** -corner + b ** -corner) ** (-1.0 / corner)
    e = np.random.default_rng([int(seed), ARTIFICIAL_TAG]).standard_normal(len(W))
    return 14400.0 * (200.0 * s * (1.0 + noise * e) - 20.0 * (a - s) - 50.0 * s / Q) - 4800.0 * (1.0 + M1 + M2) - 2.0 * (R + Q / 2.0)


# ------------------------------------------------------------------------------------------------------------ folds
def folds(X, theta, k: int, rng: np.random.Generator) -> np.ndarray:
    """The fold 0 .. k - 1 of every row.  Rows with the same input vector X go together (grouped).  Balanced: one row after the other, each to the
    fold that has the fewest rows of (1) its stratum = theta level x inside / outside the box, then (2) its theta level, (3) its side of the box, (4)
    all; what is still equal is drawn.  Order: input vectors with several rows first, then the strata inside the box by theta, then those outside;
    random inside a stratum.  So a stratum's and a level's
    numbers of rows differ by at most one between folds, up to repeated vectors; those of the box side and the totals by a few."""
    X, theta = np.asarray(X, float), np.asarray(theta, float)
    n, box = len(theta), in_box(X)
    group = np.unique(X, axis=0, return_inverse=True)[1].reshape(-1)
    size = np.bincount(group)[group]
    level = np.unique(theta, return_inverse=True)[1].reshape(-1)
    counts = [np.zeros((m, k), int) for m in (2 * (level.max() + 1), level.max() + 1, 2, 1)]
    of = [2 * level + box, level, box.astype(int), np.zeros(n, int)]
    fold, shuffled = np.full(n, -1), rng.permutation(n)
    order = shuffled[np.lexsort((theta[shuffled], ~box[shuffled], size[shuffled] == 1))]
    for i in order:
        if fold[i] >= 0:
            continue
        rows = np.flatnonzero(group == group[i])
        tie = rng.random(k)
        at = np.lexsort((tie, *(c[o[rows]].sum(0) for c, o in reversed(list(zip(counts, of))))))[0]
        fold[rows] = at
        for c, o in zip(counts, of):
            np.add.at(c, (o[rows], at), 1)
    return fold
