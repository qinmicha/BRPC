"""Checks of the grid filter in calib/recall/theta_fuse.py.   python -m calib.recall.test_theta_fuse

1. the transition preserves probability mass from any grid point, the ends of the grid included;
2. on a 7-point grid and 3 batches the filtered and smoothed posteriors equal the ones obtained by enumerating all
   7^3 state paths;
3. a pooled learner's source without a discrepancy keeps its particles in the predictive density (simulator mean,
   observation noise);
4. posterior / advance / predict agree with each other, the history prior is the stated mixture, a gated batch has
   likelihood 1;
5. the rank move of the theta particles keeps tied particles in their order.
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
    mu_sim, _ = Emu().predict(X, torch.tensor([[1.0], [1.4]], dtype=torch.float64))
    assert torch.allclose(c.mu, mu_sim)                                   # simulator mean, no discrepancy added
    for d in c.diag:
        assert torch.allclose(d, torch.full((4,), 0.04, dtype=torch.float64))      # observation noise alone
    assert abs(float(torch.exp(c.logw).sum()) - 1.0) < 1e-12


def test_posterior_advance():
    """posterior(tau, t) = advance(posterior(tau, t - 1), t); predict leaves the posterior untouched; a gated batch
    has likelihood 1; the flat control ignores the history."""
    rng = np.random.default_rng(1)
    fu = ThetaFuser(0.2, q=0.05, hazard=0.02, gate=True, G=301)
    for t in range(8):
        x = rng.uniform(0, 0.5, 6) if t in (2, 5) else np.linspace(0.02, 0.98, 6)
        fu.add_batch(x, np.sin(5 * 1.1 * x) + 5 * x + 0.2 * rng.standard_normal(6))
    assert np.all(fu.lik[2] == 1.0) and np.all(fu.lik[5] == 1.0) and fu.lik[3].min() < 1.0
    fu.close_segment(0, 3)
    ents, qs = [0, 1], [0.7, 0.3]
    p4 = fu.posterior(4, 4, ents, qs, w_flat=0.02)
    p5 = fu.posterior(4, 5, ents, qs, w_flat=0.02)
    keep = p4.copy()
    fu.predict(p4)
    assert np.array_equal(p4, keep)
    assert np.abs(fu.advance(p4, 5) - p5).max() < 1e-14
    assert np.abs(fu.advance(p4, 5) - fu.predict(p4)).max() < 1e-14       # batch 5 is gated: update = transition only
    p6 = fu.posterior(4, 6, ents, qs, w_flat=0.02)
    assert np.abs(fu.advance(p5, 6) - p6).max() < 1e-14                   # ungated step: transition and likelihood
    assert np.abs(fu.predict(p5) - p6).max() > 1e-3
    prior = (1 - 0.02) * (0.7 * fu.smo[0] + 0.3 * fu.smo[1]) + 0.02 * fu.flat
    want = prior * fu.lik[4]
    assert np.abs(p4 - want / want.sum()).max() < 1e-14                   # the history prior, entrance by entrance
    f = fu.posterior(4, 4, ents, qs, flat_only=True)
    assert np.abs(f - fu.lik[4] / fu.lik[4].sum()).max() < 1e-14
    assert np.abs(f - p4).max() > 1e-3


def test_rank_move():
    """fuse_move / fuse_forecast: sorted draws go to the particles in rank order; tied particles (64 at 0, 64 at 3,
    as produced by the clip in ThetaFuser.sample) receive increasing draws in index order."""
    import math

    from calib.particles import ParticleSet
    from calib.recall.learner import RecalledLearner

    for name in ("fuse_forecast", "fuse_move"):
        g = torch.Generator().manual_seed(0)
        th = torch.cat([torch.zeros(64), torch.full((64,), 3.0), torch.rand(72, generator=g) * 2.9 + 0.05]).double()
        th = th[torch.randperm(200, generator=g)]

        class PF:
            particles = ParticleSet(theta=th[:, None].clone(), logw=torch.full((200,), -math.log(200.0), dtype=torch.float64))
        obj = RecalledLearner.__new__(RecalledLearner)
        obj.pf = PF()
        post_mean = float(th.mean())
        draws = torch.rand(200, generator=g, dtype=torch.float64)
        getattr(obj, name)(draws)
        new = obj.pf.particles.theta[:, 0]
        srt = torch.sort(draws).values
        lo, hi = torch.nonzero(th == 0.0).reshape(-1), torch.nonzero(th == 3.0).reshape(-1)
        assert torch.equal(new[lo], srt[:64]) and torch.equal(new[hi], srt[-64:]), name     # ties: index order
        mid = torch.nonzero((th > 0) & (th < 3)).reshape(-1)
        assert torch.equal(new[mid][torch.argsort(th[mid])], srt[64:136]), name
        assert bool(getattr(obj, "skip_pf_once", False)) == (name == "fuse_move")
        if name == "fuse_forecast":                    # the posterior mean is kept for the report (theta_filt)
            assert abs(obj.theta_post_mean - post_mean) < 1e-12 and abs(float(new.mean()) - post_mean) > 1e-3


if __name__ == "__main__":
    test_mass()
    print("mass preserved")
    print("brute force: max abs error smoothed %.1e, filtered %.1e" % test_bruteforce())
    test_predictive_none()
    print("sources without a discrepancy stay in the predictive density")
    test_posterior_advance()
    print("posterior / advance / predict / gate consistent")
    test_rank_move()
    print("rank move keeps ties in order")
