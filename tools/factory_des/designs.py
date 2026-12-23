"""The designs of v5.18, stage 1 (specification docs/notes/v518_spec.md, sections Emulator and Numerical gate).  Rows are integers
(W, R, M1, M2, Q, theta).  Random numbers: default_rng([seed, design_id, rep, 0]) of factory.py, tag 0 = design generation:

    training    [seed, 0, 0, 0]    the whole hypercube, design_id = its row
    gate        [seed, i, 0, 0]    design i alone, so that the designs are independent draws"""
from __future__ import annotations

import numpy as np

from .factory import Design, generator

BOX = dict(W=(10, 15), R=(50, 100), M1=(1, 3), M2=(1, 3), Q=(50, 100))       # the physical box; training uses the same one
THETA = (1, 30)
LEVELS = (5, 10, 15, 20, 25, 30)
N_TRAIN, REPS_TRAIN = 2000, 4
N_GATE, REPS_GATE = 100, 30


def hypercube(seed: int, n: int = N_TRAIN) -> np.ndarray:
    """An integer Latin hypercube of n distinct designs: in every column every value of the range occurs floor(n / L) or ceil(n / L) times (L
    values), in random order.  A hypercube with a repeated row is thrown away and the next one is drawn from the same generator."""
    g = generator(seed, 0, 0, "design")
    while True:
        X = np.column_stack([lo + g.permutation(np.arange(n) * (hi - lo + 1) // n) for lo, hi in (*BOX.values(), THETA)])
        if len(np.unique(X, axis=0)) == n:
            return X


def gate_designs(seed: int, used, n: int = N_GATE) -> np.ndarray:
    """n independent designs, each input uniform over its integers, theta = 5, 10, .., 30, 5, ..  A combination of the training set (used) is
    drawn again from the same generator."""
    used, rows = {tuple(int(v) for v in u) for u in used}, []
    for i in range(n):
        g = generator(seed, i, 0, "design")
        while True:
            x = Design(*(int(g.integers(lo, hi + 1)) for lo, hi in BOX.values()), LEVELS[i % len(LEVELS)])
            if x not in used:
                break
        rows.append(x)
    return np.array(rows)
