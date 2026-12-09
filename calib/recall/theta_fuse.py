"""Fused theta for a recalled learner (opt-in, ``HeadSpec.th_fuse``): history as a prior that is combined with the
current segment's batches instead of being overwritten by them.

Everything lives on a grid of theta values (theta is one-dimensional here), next to the particle filter:

* batch likelihood  l_t(theta) = exp(-SSE_t(theta) / (2 s_t^2)),  SSE_t(theta) = sum_i (y_i - y_sim(x_i, theta))^2,
  the particle filter's discrepancy-free likelihood, but with the misfit-aware scale
      s_t^2 = max(sigma_eps^2, min_theta SSE_t(theta) / N_t)
  (the residual left at the batch's best theta is discrepancy, not noise; with sigma_eps alone the likelihood of one
  batch is far too sharp and overrides any prior).  With ``gate`` a batch whose inputs do not reach all four quarters
  of [0, 1] has l_t = 1.
* transition: with probability 1 - h a Gaussian random walk with sd ``q`` per batch (q = 0.02; the particle filter's
  move uses 0.1), with probability h (``hazard``, 0.1) a fresh draw from the flat prior.  The second part lets the
  posterior leave a regime that changed without a restart of the local learner (undetected or late-detected change).
* when a segment of the local learner is complete: forward filter from a flat prior and backward pass give the
  hindsight (smoothed) posterior  s_b(theta)  of every batch b of that segment (it uses the whole segment).
* at a search step with pooled entrances a (weights q_a), current segment tau..t:
      prior(theta) = (1 - w_flat) * sum_a q_a s_a(theta) + w_flat * flat      (entrance a is aligned with batch tau)
      p_t(theta)   = filter of the batches tau..t started from that prior.
  ``flat_only`` (control): the same estimator with the flat prior alone, that is without any history.
* after the search phase the posterior is advanced by one filter step per batch (``advance``).
* ``predict`` is the transition applied to a posterior: the distribution of the next batch's theta, used for the
  forecast with ``HeadSpec.tf_fc = "pred"``.

The transition matrix K is row-stochastic, so a probability vector moves forward with K^T and the backward message
with K.  (Until commit d26b39d the two were swapped, which lost mass at the ends of the grid before the
normalisation; all results in figs/recall/s02/theta and figs/recall/s02/tf_* were produced with that error, the
folders figs/recall/s02/v2/tf_* with the corrected filter.)

The recalled learner's theta particles are drawn from p_t (``sample``); its discrepancy is borrowed from the pooled
checkpoints as for ``borrow="delta"``.
"""
from __future__ import annotations

from typing import Dict, Sequence

import numpy as np
import torch


def _norm(p: np.ndarray) -> np.ndarray:
    s = p.sum()
    return p / s if s > 0 and np.isfinite(s) else np.full_like(p, 1.0 / len(p))


class ThetaFuser:
    def __init__(self, sigma_eps: float, q: float = 0.02, gate: bool = False, hazard: float = 0.1,
                 lo: float = 0.0, hi: float = 3.0, G: int = 1201):
        self.h = float(hazard)
        self.s2 = float(sigma_eps) ** 2
        self.gate = bool(gate)
        self.grid = np.linspace(lo, hi, G)
        self.dth = float(self.grid[1] - self.grid[0])
        d = self.grid[:, None] - self.grid[None, :]
        K = np.exp(-0.5 * (d / float(q)) ** 2)
        self.K = K / K.sum(1, keepdims=True)        # K[i, j] = P(theta_{t+1} = grid[j] | theta_t = grid[i]), rows sum to 1
        self.flat = np.full(G, 1.0 / G)
        self.lik: list = []
        self.smo: Dict[int, np.ndarray] = {}

    def add_batch(self, x, y) -> None:
        x = np.asarray(x, float).reshape(-1)
        y = np.asarray(y, float).reshape(-1)
        if self.gate and len(np.unique(np.clip(np.floor(4.0 * x).astype(int), 0, 3))) < 4:
            self.lik.append(np.ones(len(self.grid)))
            return
        ys = np.sin(5.0 * self.grid[:, None] * x[None, :]) + 5.0 * x[None, :]
        sse = ((y[None, :] - ys) ** 2).sum(1)
        ll = -0.5 * sse / max(self.s2, float(sse.min()) / len(x))
        self.lik.append(np.exp(ll - ll.max()))

    def _pred(self, p: np.ndarray) -> np.ndarray:
        """One step of the transition: p_{t+1|t}(j) = (1 - h) sum_i p_t(i) K[i, j] + h flat(j)."""
        return (1.0 - self.h) * (self.K.T @ p) + self.h * self.flat

    def predict(self, p: np.ndarray) -> np.ndarray:
        """The forecast distribution of the next batch's theta given the posterior p after the current batch."""
        return self._pred(p)

    def _filter(self, prior: np.ndarray, s: int, e: int) -> list:
        out, p = [], prior
        for t in range(s, e + 1):
            p = _norm((self._pred(p) if t > s else p) * self.lik[t])
            out.append(p)
        return out

    def close_segment(self, s: int, e: int) -> None:
        f = self._filter(self.flat, s, e)
        b = np.ones(len(self.grid))
        for t in range(e, s - 1, -1):
            self.smo[t] = _norm(f[t - s] * b)
            lb = self.lik[t] * b
            b = (1.0 - self.h) * (self.K @ lb) + self.h * float(self.flat @ lb)     # b_{t-1}(i) = sum_j T[i, j] l_t(j) b_t(j)
            b = b / b.max()

    def posterior(self, tau: int, t: int, ents: Sequence[int], qs: Sequence[float], flat_only: bool = False,
                  w_flat: float = 0.1) -> np.ndarray:
        prior = self.flat
        if not flat_only:
            prior = (1.0 - w_flat) * sum(float(w) * self.smo[int(a)] for a, w in zip(ents, qs)) + w_flat * self.flat
        return self._filter(prior, tau, t)[-1]

    def advance(self, p: np.ndarray, t: int) -> np.ndarray:
        return _norm(self._pred(p) * self.lik[t])

    def mean(self, p: np.ndarray) -> float:
        return float(self.grid @ p)

    def log_density(self, p: np.ndarray, th: torch.Tensor) -> torch.Tensor:
        v = np.interp(th.detach().double().reshape(-1).numpy(), self.grid, p, left=0.0, right=0.0)
        return torch.log(torch.tensor(np.maximum(v, 1e-300), dtype=torch.float64))

    def sample(self, p: np.ndarray, M: int) -> torch.Tensor:
        """M systematic draws from p (uniform inside a grid cell); uses the current torch random stream."""
        c = np.cumsum(p)
        c[-1] = 1.0
        u = ((torch.rand(1, dtype=torch.float64) + torch.arange(M, dtype=torch.float64)) / M).numpy()
        i = np.minimum(np.searchsorted(c, u), len(p) - 1)
        jit = (torch.rand(M, dtype=torch.float64).numpy() - 0.5) * self.dth
        th = np.clip(self.grid[i] + jit, self.grid[0], self.grid[-1])
        return torch.tensor(th, dtype=torch.float64)
