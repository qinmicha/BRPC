"""Learner-free batch mean curves mu_hat_b on a common grid (Section 1.2(a)).

The mean curve uses a fixed restart prior (uniform theta grid), the tempered projected
likelihood and a fixed SE kernel on a fixed support. It never reads a stored learner, so
recall cannot feed back into later distances.

Naming: mu_hat_b is called the "mean curve" everywhere (reports, workdoc, the .tex note).
The identifiers in this module keep their first names so that existing imports and
stored outputs stay valid: module ``fingerprint``, ``FPConfig``, ``Fingerprinter``,
``fingerprints`` and the ``fp`` timing key in ``profile.json`` all refer to the mean
curve.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.special import logsumexp

from .multiregime import GRID, GRID_H


@dataclass
class FPConfig:
    sigma: float = 0.2        # noise sd used inside the mean-curve likelihood
    eta_theta: float = 0.1    # tempering of the projected likelihood
    eta_delta: float = 1.0
    k_var: float = 0.5
    k_ls: float = 0.15
    n_support: int = 12
    n_theta: int = 301


class Fingerprinter:
    def __init__(self, cfg: FPConfig = FPConfig()):
        self.cfg = cfg
        self.Z = np.linspace(0.0, 1.0, cfg.n_support)
        self.KZZ = self.k(self.Z, self.Z) + 1e-8 * np.eye(cfg.n_support)
        self.KZZc = cho_factor(self.KZZ)
        self.KZZinv = cho_solve(self.KZZc, np.eye(cfg.n_support))
        self.TH = np.linspace(0.0, 3.0, cfg.n_theta)
        self.Gg = cho_solve(self.KZZc, self.k(self.Z, GRID)).T
        self.YSg = self.ysim(GRID, self.TH)

    def k(self, a, b):
        return self.cfg.k_var * np.exp(-0.5 * (a[:, None] - b[None, :]) ** 2 / self.cfg.k_ls ** 2)

    @staticmethod
    def ysim(x, th):
        return np.sin(5.0 * np.outer(th, x)) + 5.0 * x[None, :]

    def fit(self, x: np.ndarray, y: np.ndarray):
        """The fit behind the mean curve: weights w on the theta grid TH and the discrepancy means m [n_theta,
        n_support] on the support Z (one row per grid theta)."""
        c = self.cfg
        nv = c.sigma ** 2
        Ys = self.ysim(x, self.TH)
        lw = -c.eta_theta * ((y[None, :] - Ys) ** 2).sum(1) / (2 * nv)
        w = np.exp(lw - logsumexp(lw))
        Kxz = self.k(x, self.Z)
        G = cho_solve(self.KZZc, Kxz.T).T
        R = self.k(x, x) - G @ Kxz.T + nv * np.eye(len(x))
        Rc = cho_factor(0.5 * (R + R.T))
        Cinv = self.KZZinv + c.eta_delta * G.T @ cho_solve(Rc, G)
        C = np.linalg.inv(0.5 * (Cinv + Cinv.T))
        m = (C @ (c.eta_delta * G.T @ cho_solve(Rc, (y[None, :] - Ys).T))).T
        return w, m

    def mean(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        w, m = self.fit(x, y)
        return w @ (self.YSg + m @ self.Gg.T)

    def design(self, x: np.ndarray):
        """(YS, G) at the inputs x: the mean curve of a fit (w, m) at x is  w @ YS + (w @ m) @ G
        (= sum_k w_k [y_sim(x, TH_k) + k(x, Z) K_ZZ^{-1} m_k], the expression mean() evaluates on GRID)."""
        x = np.asarray(x, float).reshape(-1)
        return self.ysim(x, self.TH), cho_solve(self.KZZc, self.k(self.Z, x))


def fingerprints(batches, cfg: FPConfig = FPConfig()) -> np.ndarray:
    """Mean curves mu_hat_b of all batches on GRID, shape [T, J]."""
    fp = Fingerprinter(cfg)
    return np.array([fp.mean(b["x"], b["y"]) for b in batches])


def fingerprints_and_states(batches, cfg: FPConfig = FPConfig()):
    """Opt-in (HeadSpec.dist = "obs"): the mean curves of fingerprints() (the same numbers) and, per batch, the
    state that evaluates its mean curve at any input: W [T, n_theta] (= w) and MB [T, n_support] (= w @ m).
    Returns (mu, Fingerprinter, W, MB)."""
    fp = Fingerprinter(cfg)
    mu, W, MB = [], [], []
    for b in batches:
        w, m = fp.fit(b["x"], b["y"])
        mu.append(w @ (fp.YSg + m @ fp.Gg.T))
        W.append(w)
        MB.append(w @ m)
    return np.array(mu), fp, np.array(W), np.array(MB)


def pair_sqdist(mu: np.ndarray, i: np.ndarray, j: np.ndarray) -> np.ndarray:
    """e(i, j) = sum_k h_k (mu_i(g_k) - mu_j(g_k))^2, vectorised over index arrays."""
    d = mu[i] - mu[j]
    return (d * d) @ GRID_H
