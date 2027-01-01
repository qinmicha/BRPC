"""The supplement (docs/notes/v551_spec.md, binding): a ridge regression of POP's past residuals on the inputs, over all regimes, added to the mean of its forecast.  It reads what the filter has given out and gives nothing
back, so theta, the labels and the evidence are the filter's, by construction.

    RESIDUAL   of a row of batch s: y - f(x, theta_s), theta_s the filter's mean of theta AFTER batch s, never changed later
    FEATURES   the queue: 1, z, z^2 for each of the four outputs, z the arrival rate on [-1, 1]; else 1, and z, z^2 of every input
    LAW        residual = features @ w + e, e ~ N(0, v), w ~ N(0, a v I); all weights alike, all past rows alike.  a is the value of RATIOS with the largest marginal likelihood of the rows before the batch, v integrated out under
               an inverse gamma law worth START rows of the filters' variance floor; a = 0 is among them: no supplement
    FIRST      no supplement before WAIT batches have been seen
    NARROWED   the second form, no claim: every component's s^2 is multiplied by (B + sum (r - m)^2) / (B + sum r^2), never above 1 nor to less than that floor, over the past rows that had a supplement; m is what
               was added to them BEFORE their batch, B = START rows of the floor.  The floor is the noise variance of the synthetic families, and for the queue what its filters assume as the least"""
from __future__ import annotations

import numpy as np

from tools.recall_several.streams import NOISE

RATIOS = np.append(0.0, np.exp(np.linspace(np.log(1e-3), np.log(30.0), 16)))
WAIT, START, FLOOR = 4, 2.0, NOISE ** 2


def features(X: np.ndarray, queue: bool) -> np.ndarray:
    """[rows, features] from [rows, inputs]"""
    if queue:
        z = 2.0 * X[:, 0] - 1.0
        return (np.stack([np.ones(len(z)), z, z * z], 1)[:, :, None] * X[:, None, 1:]).reshape(len(X), -1)
    z = 2.0 * X - 1.0
    return np.concatenate([np.ones((len(X), 1)), z, z * z], 1)


def fitted(P: np.ndarray, r: np.ndarray) -> tuple:
    """(weights, a): the posterior mean of w under the best a."""
    d, U = np.linalg.eigh(P.T @ P)
    d, b, n = np.maximum(d, 0.0), U.T @ (P.T @ r), len(r)
    left = float(r @ r) - (RATIOS[:, None] * b ** 2 / (1.0 + RATIOS[:, None] * d)).sum(1)                                  # r' (I + a P P')^-1 r
    ml = -0.5 * (n + START) * np.log(START * FLOOR + left) - 0.5 * np.log1p(RATIOS[:, None] * d).sum(1)
    a = RATIOS[int(np.argmax(ml))]
    return U @ (a * b / (1.0 + a * d)), float(a)


def means(X: np.ndarray, r: np.ndarray, queue: bool) -> tuple:
    """([batches, rows], what is added to the forecast of every batch, from the batches before it; [batches], a).  X [batches, rows, inputs]; r [batches, rows], the residuals"""
    T, n = r.shape
    P, out, chosen = features(X.reshape(T * n, -1), queue), np.zeros((T, n)), np.zeros(T)
    for t in range(WAIT, T):
        w, chosen[t] = fitted(P[:t * n], r[:t].ravel())
        out[t] = P[t * n:(t + 1) * n] @ w
    return out, chosen


def narrowing(r: np.ndarray, m: np.ndarray) -> np.ndarray:
    """[batches], the factor of s^2"""
    before = lambda e: START * FLOOR + np.append(0.0, np.cumsum((e[WAIT:] ** 2).sum(1)))[:-1]
    return np.append(np.ones(WAIT), np.minimum(before(r - m) / before(r), 1.0))
