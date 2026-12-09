"""Checks of the grid filter in calib/recall/theta_fuse.py.   python -m calib.recall.test_theta_fuse

1. the transition preserves probability mass from any grid point, the ends of the grid included;
2. on a 7-point grid and 3 batches the filtered and smoothed posteriors equal the ones obtained by enumerating all
   7^3 state paths;
3. a pooled learner's source without a discrepancy keeps its particles in the predictive density.
"""
from __future__ import annotations

import itertools

import numpy as np
import torch

from calib.recall.theta_fuse import ThetaFuser


def test_mass():
    fu = ThetaFuser(0.2, q=0.05, hazard=0.02)
    for i in (0, 1, len(fu.grid) // 2, len(fu.grid) - 1):
        p = np.zeros(len(fu.grid)); p[i] = 1.0
        assert abs(fu.predict(p).sum() - 1.0) < 1e-12, (i, fu.predict(p).sum())


def test_bruteforce():
    rng = np.random.default_rng(0)
    fu = ThetaFuser(0.2, q=0.6, hazard=0.1, G=7)
    for _ in range(3):
        x = rng.uniform(0, 1, 6)
        fu.add_batch(x, np.sin(5 * 1.2 * x) + 5 * x + 0.2 * rng.standard_normal(6))
    G = 7
    T = (1 - fu.h) * fu.K + fu.h * fu.flat[None, :]            # T[i, j] = P(next = j | now = i)
    joint = np.zeros((G, G, G))
    for a, b, c in itertools.product(range(G), repeat=3):
        joint[a, b, c] = fu.flat[a] * fu.lik[0][a] * T[a, b] * fu.lik[1][b] * T[b, c] * fu.lik[2][c]
    joint /= joint.sum()
    fu.close_segment(0, 2)
    exact = [joint.sum((1, 2)), joint.sum((0, 2)), joint.sum((0, 1))]
    err_s = max(np.abs(fu.smo[t] - exact[t]).max() for t in range(3))
    f = fu._filter(fu.flat, 0, 2)
    j2 = np.einsum("a,a,ab,b->ab", fu.flat, fu.lik[0], T, fu.lik[1])
    err_f = max(np.abs(f[1] - j2.sum(0) / j2.sum()).max(), np.abs(f[2] - exact[2]).max())
    assert err_s < 1e-12 and err_f < 1e-12, (err_s, err_f)
    return err_s, err_f


def test_predictive_none():
    from calib.recall.predictive import freeze_expert

    class Emu:
        def predict(self, X, theta):
            return torch.sin(5.0 * X[:, :1] * theta[:, 0][None, :]) + 5.0 * X[:, :1], None

    class DS:
        components = [None, None]
        labels = torch.tensor([0, 1])
        cols = torch.tensor([0, 0])
    X = torch.linspace(0, 1, 4, dtype=torch.float64)[:, None]
    c = freeze_expert(torch.tensor([[1.0], [1.4]], dtype=torch.float64), torch.log(torch.tensor([0.5, 0.5], dtype=torch.float64)),
                      DS(), X, Emu(), 1.0, 0.2)
    covered = sorted(int(i) for sel, _, _ in c.groups for i in sel)
    assert covered == [0, 1], covered


if __name__ == "__main__":
    test_mass()
    print("mass preserved")
    print("brute force: max abs error smoothed %.1e, filtered %.1e" % test_bruteforce())
    test_predictive_none()
    print("sources without a discrepancy stay in the predictive density")
