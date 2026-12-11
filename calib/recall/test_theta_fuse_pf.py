"""Checks of the particle version of the fused theta (calib/recall/theta_fuse_pf.py).
    python -m calib.recall.test_theta_fuse_pf [--slow]

1. the transition density T(theta, .) integrates to 1 on [0, 3] from any theta (the ends included), and ``move`` draws
   from it (Kolmogorov distance of 400000 draws to the CDF of T, jump share = h);
2. systematic draws never pick a particle with zero weight; the prior mixture is drawn stratified (the number of
   particles of a component is floor or ceil of M times its weight) and the U part at evenly spaced quantiles;
3. with many particles the particle filter, the particle smoother (history) and the search-step posterior (history
   prior mixture with the flat part, filtered over the current batches) agree with the grid version (ThetaFuser) on a
   synthetic stream with a gated batch, within Monte Carlo error: means, standard deviations, 5/50/95% quantiles, W1;
4. a particle head's batch update (``step_update``): every particle's discrepancy (entrance label and its column of
   the per-entrance means) follows it through the resampling; ``forecast_move`` changes theta and keeps every
   particle's discrepancy; the filtered estimate is the weighted mean before the resampling;
5. (--slow) on a short real stream, a pass with the particle heads gives the shared heads exactly the rows of a pass
   without them, and the particle heads write diagnostics rows.
"""
from __future__ import annotations

import math
import sys
from types import SimpleNamespace

import numpy as np
import torch
from scipy.special import ndtr

from calib.recall.theta_fuse import ThetaFuser
from calib.recall.theta_fuse_pf import ParticleThetaFuser, ess, forecast_move, moments, step_update, systematic, w1


def _cdf_T(fu: ParticleThetaFuser, th: float, x: np.ndarray) -> np.ndarray:
    """CDF of T(th, .) on [lo, hi] in closed form."""
    a, b = ndtr((fu.lo - th) / fu.q), ndtr((fu.hi - th) / fu.q)
    g = (ndtr((np.clip(x, fu.lo, fu.hi) - th) / fu.q) - a) / (b - a)
    return (1.0 - fu.h) * g + fu.h * (np.clip(x, fu.lo, fu.hi) - fu.lo) / (fu.hi - fu.lo)


def test_transition():
    fu = ParticleThetaFuser(0.2, q=0.05, hazard=0.02, M=16, seed=(0,))
    xs = np.linspace(0.0, 3.0, 300001)
    out = []
    for th in (0.0, 0.01, 0.1, 1.5, 2.95, 3.0):
        dens = fu.trans_pdf(np.array([th]), xs)[0]
        integral = float(np.sum(0.5 * (dens[1:] + dens[:-1]) * np.diff(xs)))
        assert abs(integral - 1.0) < 1e-6, (th, integral)
        r = np.random.default_rng(int(th * 100) + 1)
        new, jump = fu.move(np.full(400000, th), r)
        assert new.min() >= 0.0 and new.max() <= 3.0
        srt = np.sort(new)
        F = _cdf_T(fu, th, srt)
        n = len(srt)
        ks = max(float(np.max(np.arange(1, n + 1) / n - F)), float(np.max(F - np.arange(n) / n)))
        assert ks < 0.004, (th, ks)                                 # 99.9% critical value about 0.0031
        assert abs(jump.mean() - fu.h) < 0.002, (th, jump.mean())
        out.append((th, integral, ks))
    return out


def test_systematic_and_prior():
    w = np.array([0.0, 0.3, 0.0, 0.0, 0.7, 0.0])
    for u0 in (0.0, 0.123, 0.5, 0.999999):
        idx = systematic(w, 1000, u0)
        assert set(np.unique(idx)) <= {1, 4}, idx
        assert abs((idx == 1).sum() - 300) <= 1
    fu = ParticleThetaFuser(0.2, q=0.05, hazard=0.02, M=7, seed=(0,))
    fu.smo[10] = (np.array([0.5, 0.6, 0.7]), np.array([0.2, 0.5, 0.3]))
    fu.smo[20] = (np.array([2.0, 2.1]), np.array([0.0, 1.0]))
    M, wf = 997, 0.02
    th, src = fu.prior_sample([10, 20], [0.75, 0.25], wf, False, M, np.random.default_rng(5))
    for k, wk in enumerate([(1 - wf) * 0.75, (1 - wf) * 0.25, wf]):
        c = int((src == k).sum())
        assert math.floor(M * wk) <= c <= math.ceil(M * wk), (k, c, M * wk)
    assert np.all(np.isin(th[src == 0], [0.5, 0.6, 0.7])) and np.all(th[src == 1] == 2.1)      # zero-weight atom 2.0 never drawn
    for v, wv in zip([0.5, 0.6, 0.7], [0.2, 0.5, 0.3]):
        assert abs((th[src == 0] == v).sum() - (src == 0).sum() * wv) <= 1
    flat = np.sort(th[src == 2])
    assert np.allclose(np.diff(flat), np.diff(flat).mean(), atol=1e-9) and abs(np.diff(flat).mean() - 3.0 / (M * wf)) < 1e-9
    th, src = fu.prior_sample([10, 20], [0.75, 0.25], wf, True, M, np.random.default_rng(6))     # flat control: U alone
    assert np.all(src == 2) and np.allclose(np.diff(np.sort(th)), 3.0 / M)


def _stream(gate: bool):
    rng = np.random.default_rng(3)
    fu = ThetaFuser(0.2, q=0.05, hazard=0.02, gate=gate)
    pf = ParticleThetaFuser(0.2, q=0.05, hazard=0.02, gate=gate, M=3000, seed=(2,))
    for t in range(14):
        th = 1.2 + 0.015 * t if t < 8 else 2.1
        x = rng.uniform(0, 0.5, 6) if t in (3, 10) else (np.arange(10) + rng.uniform(0, 1, 10)) / 10     # stratified: passes the gate
        y = np.sin(5 * th * x) + 5 * x + 0.3 * x * (1 - x) + 0.2 * rng.standard_normal(len(x))
        fu.add_batch(x, y)
        pf.add_batch(x, y)
    return fu, pf


def _quant(x: np.ndarray, w: np.ndarray, p: float) -> float:
    o = np.argsort(x)
    c = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(np.searchsorted(c, p), len(x) - 1)])


def _agree(fu, p_g, th, w, tol_m, tol_s, tol_q, tol_w1, what):
    m, s = moments(th, w)
    mg, sg = moments(fu.grid, p_g)
    d = dict(dmean=m - mg, dsd=s - sg, w1=w1(th, w, fu.grid, p_g),
             dq=max(abs(_quant(th, w, p) - _quant(fu.grid, p_g, p)) for p in (0.05, 0.5, 0.95)))
    # sd: absolute tolerance plus 3% (a batch with L = 1 leaves the uniform part of the transition in the posterior,
    # whose particle count is binomial); W1 between point masses on the grid and particles is at least about a quarter
    # of the grid step (0.0025 / 4) even for identical distributions
    assert abs(d["dmean"]) < tol_m and abs(d["dsd"]) < tol_s + 0.03 * sg and d["dq"] < tol_q and d["w1"] < tol_w1, (what, d)
    return d


def test_against_grid():
    fu, pf = _stream(gate=True)
    assert pf.data[3] is None and pf.data[10] is None and np.all(pf.loglik(3, np.linspace(0, 3, 5)) == 0.0)
    for t in (0, 1, 2, 4, 5):                       # s_t^2 is the number of the grid version
        x, y, s2 = pf.data[t]
        ll = pf.loglik(t, fu.grid)
        assert np.allclose(np.exp(ll - ll.max()), fu.lik[t], rtol=1e-10, atol=1e-300)
    worst = {}
    # (a) filter from the flat prior over batches 0..t, M = 20000
    pg = fu._filter(fu.flat, 0, 13)
    for t in (0, 3, 7, 9, 13):
        r = np.random.default_rng(10 + t)
        th0, _ = pf.prior_sample([], [], 0.0, True, 20000, r)
        th, w, _ = pf.filter_from(th0, 0, t, r)
        worst[f"filter {t}"] = _agree(fu, pg[t], th, w, 0.004, 0.003, 0.008, 0.004, ("filter", t))
    # (b) smoother of the segment 0..7 (M = 3000) against ThetaFuser.close_segment
    fu.close_segment(0, 7)
    pf.close_segment(0, 7)
    for b in range(8):
        th, w = pf.smo[b]
        assert abs(w.sum() - 1.0) < 1e-12
        worst[f"smooth {b}"] = _agree(fu, fu.smo[b], th, w, 0.004, 0.004, 0.01, 0.004, ("smooth", b))
    # (c) search-step posterior: history prior from the smoothed batches 0 and 2 (weights 0.7 / 0.3) and the flat part,
    #     filtered over the batches 8..t (tau = 8), against ThetaFuser.posterior; and the flat control
    for flat in (False, True):
        for t in (8, 9, 11, 13):
            p_g = fu.posterior(8, t, [0, 2], [0.7, 0.3], flat_only=flat, w_flat=0.02)
            r = np.random.default_rng(100 + t + 50 * flat)
            th0, _ = pf.prior_sample([0, 2], [0.7, 0.3], 0.02, flat, 20000, r)
            th, w, _ = pf.filter_from(th0, 8, t, r)
            worst[f"search {'flat' if flat else 'hist'} {t}"] = _agree(fu, p_g, th, w, 0.006, 0.006, 0.015, 0.006, ("search", flat, t))
    return worst


class _Ck:
    def __init__(self, P: int, J: int, seed: int):
        g = torch.Generator().manual_seed(seed)
        self.theta = torch.linspace(0.05, 2.95, P, dtype=torch.float32)
        self.logw = torch.full((P,), -math.log(P), dtype=torch.float32)
        self.means = torch.randn(J, P, generator=g, dtype=torch.float32)
        self.cov = (0.5 * torch.eye(J)).float()
        self.Z = torch.linspace(0, 1, J, dtype=torch.float32)[:, None]
        self.ls = torch.tensor([0.3], dtype=torch.float32)
        self.var, self.noise = 1.0, 1e-4


def _delta_of(L, i: int):
    ds = L.delta_state
    c = int(ds.labels[i])
    comp = ds.components[c]
    return c, (None if comp is None else comp.mean_particles[:, int(ds.cols[i])].clone())


def test_delta_follows():
    from calib.configs import PFConfig
    from calib.recall.learner import DeltaKw, RecalledLearner
    from calib.recall.predictive import VecSimulator
    torch.manual_seed(0)
    M = 64
    cks = [_Ck(50, 6, 1), _Ck(40, 6, 2)]
    cks[1].means = None                               # a source without a discrepancy stays one
    theta0 = torch.linspace(0.3, 2.7, M, dtype=torch.float64)      # distinct values: the ancestor of a particle is found by theta
    L = RecalledLearner.from_fused(cks, [10, 20], [0.6, 0.4], theta0, PFConfig(), VecSimulator(), DeltaKw(rho=1.0))
    before = {round(float(theta0[i]), 12): _delta_of(L, i) for i in range(M)}
    pfu = ParticleThetaFuser(0.2, q=0.05, hazard=0.02, M=M, seed=(0,))
    x = np.linspace(0.02, 0.98, 10)
    pfu.add_batch(x, np.sin(5 * 1.4 * x) + 5 * x)
    sp = SimpleNamespace(name="h", tf_q=0.05, tf_h=0.02, tf_M=M, tf_pseed=0)
    tr = SimpleNamespace(pfusers={(0.05, 0.02, M, 0): pfu}, fusers={}, pf_seconds={"h": dict(diag=0.0)}, pfdiag=[],
                         th_star=np.array([1.4]), tau=0)
    h = SimpleNamespace(spec=sp, learner=L, tf_p=dict(rep="particle", mean=0.0, pg=None, jump=None),
                        pf_rng=np.random.default_rng(1))
    pc = SimpleNamespace(num_particles=M)
    w_expect = np.exp(pfu.loglik(0, theta0.numpy()) - pfu.loglik(0, theta0.numpy()).max())
    w_expect /= w_expect.sum()
    step_update(h, tr, 0, pc)
    th1 = L.pf.particles.theta[:, 0]
    assert abs(h.tf_p["mean"] - float(w_expect @ theta0.numpy())) < 1e-12           # filtered estimate before resampling
    assert len(np.unique(th1.numpy())) < M                                          # the weights are uneven: duplicates
    assert bool(L.skip_pf_once) and torch.allclose(L.pf.particles.logw, torch.full((M,), -math.log(M), dtype=torch.float64))
    for i in range(M):
        c0, d0 = before[round(float(th1[i]), 12)]
        c1, d1 = _delta_of(L, i)
        assert c1 == c0 and ((d0 is None and d1 is None) or torch.equal(d0, d1)), i
    snap = [_delta_of(L, i) for i in range(M)]
    forecast_move(h, tr, pc)
    th2 = L.pf.particles.theta[:, 0]
    assert float((th2 - th1).abs().max()) > 0 and float(th2.min()) >= 0.0 and float(th2.max()) <= 3.0
    assert abs(L.theta_post_mean - h.tf_p["mean"]) == 0.0 and h.tf_p["jump"].shape == (M,)
    for i in range(M):
        c, d = _delta_of(L, i)
        assert c == snap[i][0] and ((d is None and snap[i][1] is None) or torch.equal(d, snap[i][1]))
    assert tr.pfdiag and abs(tr.pfdiag[0]["ess"] - ess(w_expect)) < 1e-9


def test_pass_identity():
    """A short real stream: shared heads identical with and without the particle heads; particle rows and diagnostics."""
    import pandas as pd
    from calib.recall.driver import HeadSpec, PassConfig, run_pass
    from calib.recall.multiregime import MRConfig, make_stream
    from calib.recall import fastfit
    fastfit.install()
    st = make_stream(5, MRConfig(K=10, rho_s=0.25, phase_mode="reset", design="S", n_segments=80, batch_size=6))
    tk = dict(tf_q=0.05, tf_h=0.02, tf_wflat=0.02, tf_fc="pred", eps=0.45, beta=1.0, m=6)
    mk = dict(mix="M1", alpha=0.2, pi_start="dist")
    base = [HeadSpec("off", disabled=True), HeadSpec("tf", rng_index=40, th_fuse="hist", **tk),
            HeadSpec("tf:M1", rng_index=41, th_fuse="hist", **tk, **mk)]
    extra = [HeadSpec("tfp", rng_index=60, th_fuse="hist", tf_rep="particle", **tk),
             HeadSpec("tfp:M1", rng_index=61, th_fuse="hist", tf_rep="particle", **tk, **mk)]
    pc = PassConfig(local_method="PS-Oracle-BRPC-F", sigma_eps=0.2, max_batches=300, intervals=True)
    import contextlib
    import os
    torch.set_num_threads(1)
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):       # repository code prints a lot
        r0, q0, _, m0 = run_pass(st, pc, base, seed=5)
        r1, q1, _, m1 = run_pass(st, pc, base + extra, seed=5)
    a = pd.DataFrame(r0)
    b = pd.DataFrame(r1)
    b = b[b.method.isin(set(a.method))].reset_index(drop=True)
    assert list(a.columns) == list(b.columns) and a.equals(b), "shared heads differ"
    qa, qb = pd.DataFrame(q0), pd.DataFrame(q1)
    qb = qb[qb["head"].isin(set(qa["head"]))].reset_index(drop=True)
    assert qa.equals(qb[qa.columns]), "retrieval rows of the shared heads differ"
    assert "pfdiag" in m1 and "pfdiag" not in m0 and len(m1["pfdiag"]) > 0
    d = pd.DataFrame(m1["pfdiag"])
    p = pd.DataFrame(r1)
    p = p[p.method == "tfp"]
    on = p[p.recall_on == 1]
    assert len(on) > 0 and (on.theta_filt != on.theta_hat).all()
    return dict(rows=len(a), tfp_on=len(on), diag_rows=len(d), kinds=d.kind.value_counts().to_dict(),
                w1_step_median=float(d[d.kind != "smooth"].w1.median()), w1_smooth_median=float(d[d.kind == "smooth"].w1.median()))


if __name__ == "__main__":
    for th, integral, ks in test_transition():
        print(f"transition from {th:g}: integral {integral:.8f}, Kolmogorov distance of the draws {ks:.4f}")
    test_systematic_and_prior()
    print("systematic draws skip zero weights; prior mixture drawn stratified, U part at evenly spaced quantiles")
    worst = test_against_grid()
    print("particle against grid (filter M = 20000, smoother M = 3000, search posterior M = 20000): max |dmean| "
          f"{max(abs(v['dmean']) for v in worst.values()):.4f}, max |dsd| {max(abs(v['dsd']) for v in worst.values()):.4f}, "
          f"max |dquantile| {max(v['dq'] for v in worst.values()):.4f}, max W1 {max(v['w1'] for v in worst.values()):.4f}")
    test_delta_follows()
    print("step_update: the discrepancy follows each particle through the resampling; forecast_move keeps it")
    if "--slow" in sys.argv:
        print("pass identity:", test_pass_identity())
