"""Checks of calib/recall/borrow_rules.py (v4.5; workdoc section "v4.5 borrow rules (screen)").
    python -m calib.recall.test_borrow_rules          (seconds)

1. rules: parsing, labels, refusals, original first;
2. lambda: the hand-computable sequence (lambda_0 = 0.5, u_rec / u_loc = 0.2 / 0.8, 0.1 / 0.5, 0.2 / 0.6 gives 1/5,
   1/21, 1/61), fixed share, lambda_0 = 0, both u = 0, logpt and sq, the mixture estimate;
3. log_value against the direct sum;
4. pred: pred_logp against a brute-force product of normal densities, its split into fit and log-variance terms,
   pred_score (also with unequal batch sizes), pred_select (reference, cap, weights);
5. ugate: accept_prob and ugate_accept on hand-made draws; spearman;
6. pred-chi: pred_chi / pred_chi_quad against brute-force responsibilities, a point-mass law (Q = z), the threshold
   (chi-square quantile) and the acceptance, pred_select_ok (pred_select = pred_select_ok with S < S0), and the size
   under the candidate's own model (simulated: the 0.9 test rejects about 10% of the model's own batches, a
   mixture-mean residual over the total variance more).
"""
from __future__ import annotations

import math
import time

import numpy as np
from scipy.stats import chi2, norm

from . import borrow_rules as B


def test_rules():
    r = B.parse_rules(["mix:log:0.1", "strict:0.30,pred+mix", "ugate:0.9"])
    assert [x["label"] for x in r] == ["original", "mix:log:0.1", "strict:0.30", "pred+mix", "ugate:0.9"]
    assert r[1] == dict(label="mix:log:0.1", kind="mix", util="log", share=0.1)
    assert r[2]["eps"] == 0.3 and r[3] == dict(label="pred+mix", kind="pred", delta=True, mix=("logpt", 0.1))
    assert B.parse_rule("pred:nodelta")["delta"] is False and B.parse_rule("accum:3")["K"] == 3
    assert B.parse_rule("pred-chi:0.9") == dict(label="pred-chi:0.9", kind="pred-chi", level=0.9, sig=False, delta=True,
                                                mix=None)
    assert B.parse_rule("pred-chi:0.9:sig") == dict(label="pred-chi:0.9:sig", kind="pred-chi", level=0.9, sig=True,
                                                    delta=True, mix=None)
    assert [x["label"] for x in B.parse_rules(B.RULES_V45)] == list(B.RULES_V45)
    bad = ["mix:log", "mix:abs:0.1", "mix:log:1", "strict:0", "strict:-1", "accum:0", "accum:2.5", "ugate:0", "ugate:1.5",
           "pred:delta", "xyz", "", "pred-chi", "pred-chi:0", "pred-chi:1", "pred-chi:0.9:nodelta", "pred-chi:x",
           "pred-chi:0.9:sigma", "pred-chi:0.9:sig:x", "pred-chi:1:sig"]
    for s in bad:
        try:
            B.parse_rule(s)
        except ValueError:
            continue
        raise AssertionError(f"accepted {s!r}")
    try:
        B.parse_rules(["pred", "pred"])
    except ValueError:
        pass
    else:
        raise AssertionError("a rule twice")
    return dict(rules=len(B.RULES_V45))


def test_lambda():
    lr, lo = np.log([0.2, 0.1, 0.2]), np.log([0.8, 0.5, 0.6])
    lam = B.lambda_path(lr, lo)
    assert np.allclose(lam, [1 / 5, 1 / 21, 1 / 61], rtol=0, atol=1e-15), lam
    # fixed share A = 0.1: one step by hand
    l1 = 0.9 * 0.2 + 0.05
    l2 = 0.9 * (l1 * 0.1 / (l1 * 0.1 + (1 - l1) * 0.5)) + 0.05
    assert np.allclose(B.lambda_path(lr, lo, share=0.1)[:2], [l1, l2], rtol=0, atol=1e-15)
    assert np.all(B.lambda_path(lr, lo, lam0=0.0) == 0.0) and np.all(B.lambda_path(lr, lo, lam0=0.0, share=0.1) == 0.0)
    # both predictive values 0: no information
    assert B.lambda_path([-np.inf], [-np.inf])[0] == 0.5
    # equal values: lambda stays; shift invariance of the update (a common factor of u cancels)
    assert np.allclose(B.lambda_path([3.0, -700.0], [3.0, -700.0]), 0.5)
    assert np.allclose(B.lambda_path(lr - 800.0, lo - 800.0), lam, rtol=1e-12)
    # logpt and sq
    assert np.allclose(B.per_point([math.log(0.25)], [2]), [math.log(0.5)])
    assert np.allclose(B.sq_log_value([0.08], [0.04]), [-1.0])
    assert np.allclose(B.mix_estimate(1.0, 2.0, 0.25), 1.25)
    return dict(lambda_seq=[round(float(x), 6) for x in lam])


def test_log_value():
    rng = np.random.default_rng(1)
    ll = rng.normal(-5, 3, 50)
    w = rng.random(50)
    w /= w.sum()
    assert math.isclose(B.log_value(ll), math.log(np.exp(ll).mean()), rel_tol=1e-12)
    assert math.isclose(B.log_value(ll, w), math.log(w @ np.exp(ll)), rel_tol=1e-12)
    w2 = w.copy()
    w2[:10] = 0.0
    assert math.isclose(B.log_value(ll, w2), math.log(w2 @ np.exp(ll)), rel_tol=1e-12)
    return None


def test_pred():
    rng = np.random.default_rng(2)
    K, P, N = 3, 7, 4
    R = rng.normal(0, 0.5, (K, P, N))
    var = 0.04 + rng.random((K, N))
    w = rng.random((K, P))
    w /= w.sum(1, keepdims=True)
    lp, lv = B.pred_logp(R, var, w)
    for k in range(K):
        brute = math.log(sum(w[k, i] * np.prod(norm.pdf(R[k, i], 0, np.sqrt(var[k]))) for i in range(P)))
        assert math.isclose(lp[k], brute, rel_tol=1e-10), (lp[k], brute)
        assert math.isclose(lv[k], -0.5 * np.log(2 * math.pi * var[k]).sum(), rel_tol=1e-12)
    S = B.pred_score(np.array([[-1.0, -3.0], [-2.0, -2.0], [-9.0, 0.0]]), [2, 2])
    assert np.allclose(S, [1.0, 1.0, 2.25])
    # unequal batch sizes: the sum of the log densities over the total number of points (not a mean of batch means)
    S = B.pred_score(np.array([[-10.0, -30.0, -5.0], [-1.0, -50.0, -0.5]]), [10, 25, 7])
    assert np.allclose(S, [45.0 / 42.0, 51.5 / 42.0], rtol=0, atol=1e-15), S
    pos, wt = B.pred_select(np.array([0.5, 0.2, 0.9, 0.2, 1.5]), 1.0, cap=3, beta=20.0)
    assert list(pos) == [1, 3, 0]
    e = np.exp(-20.0 * np.array([0.0, 0.0, 0.3]))
    assert np.allclose(wt, e / e.sum())
    pos, wt = B.pred_select(np.array([2.0, 3.0]), 1.0)
    assert pos.size == 0 and wt.size == 0
    try:
        B.pred_logp(R, np.zeros((K, N)), w)
    except ValueError:
        pass
    else:
        raise AssertionError("zero variance accepted")
    return None


def test_ugate():
    eps = 0.5                                   # eps^2 = 0.25 exactly; D^2 = eps^2 counts as within
    D2 = np.array([[0.1, 0.2, 0.3, 0.24], [0.25, 0.26, 0.0, 0.1], [0.3, 0.3, 0.3, 0.0], [0.0, 0.0, 0.0, 0.0]])
    p = B.accept_prob(D2, eps)
    assert np.allclose(p, [0.75, 0.75, 0.25, 1.0])
    assert list(B.ugate_accept(D2, eps, 0.75)) == [True, True, False, True]
    assert list(B.ugate_accept(D2, eps, 0.9)) == [False, False, False, True]
    assert math.isclose(B.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
    assert math.isclose(B.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
    assert math.isnan(B.spearman([1, 2], [1, 2]))
    return None


def test_pred_chi():
    rng = np.random.default_rng(4)
    K, P, N = 3, 9, 5
    R = rng.normal(0, 0.4, (K, P, N))
    var = 0.04 + rng.random((K, N))
    w = rng.random((K, P))
    w[1, :3] = 0.0
    w /= w.sum(1, keepdims=True)
    Q = B.pred_chi(R, var, w)
    for k in range(K):
        f = np.array([w[k, i] * np.prod(norm.pdf(R[k, i], 0, np.sqrt(var[k]))) for i in range(P)])
        rho = f / f.sum()
        z = (R[k] ** 2 / var[k][None, :]).sum(1)
        assert math.isclose(Q[k], rho @ z, rel_tol=1e-10), (Q[k], rho @ z)
    assert np.allclose(B.pred_chi_quad((R * R / var[:, None, :]).sum(-1), w), Q, rtol=1e-14)
    # a point-mass law (one component, or all particles alike): Q = z
    z1 = (R[:, 0] ** 2 / var).sum(-1)
    assert np.allclose(B.pred_chi(R[:, :1], var, np.ones((K, 1))), z1, rtol=1e-14)
    assert np.allclose(B.pred_chi(np.repeat(R[:, :1], 4, 1), var, np.full((K, 4), 0.25)), z1, rtol=1e-14)
    # acceptance: sum over the aligned batches against the chi-square quantile with N_tot degrees of freedom
    Qr = np.array([[10.0, 20.0, 5.0], [30.0, 25.0, 9.0], [1.0, 1.0, 1.0]])
    z2, thr, acc = B.pred_chi_accept(Qr, [12, 20, 8], 0.9)
    assert thr == chi2.ppf(0.9, 40) and np.allclose(z2, [35 / 40, 64 / 40, 3 / 40])
    assert list(acc) == [True, False, True] and 35.0 <= thr < 64.0
    z2b, thr2, acc2 = B.pred_chi_accept(np.array([[thr]]), [40], 0.9)
    assert acc2[0] and thr2 == thr                                 # N_tot z2 = the quantile: accepted
    for lv in (0.0, 1.0):
        try:
            B.pred_chi_accept(Qr, [12, 20, 8], lv)
        except ValueError:
            continue
        raise AssertionError(f"level {lv} accepted")
    # pred_select_ok: the accepted, then cap and weights as pred_select; pred_select = pred_select_ok(S < S0)
    S = np.array([0.5, 0.2, 0.9, 0.2, 1.5])
    pos, wt = B.pred_select_ok(S, np.array([True, False, True, True, True]), cap=3)
    e = np.exp(-20.0 * (S[[3, 0, 2]] - 0.2))
    assert list(pos) == [3, 0, 2] and np.allclose(wt, e / e.sum())
    for S0 in (0.1, 0.2, 0.6, 2.0):
        a, b = B.pred_select(S, S0, cap=3), B.pred_select_ok(S, S < S0, cap=3)
        assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert B.pred_select_ok(S, np.zeros(5, bool))[0].size == 0
    # size under the candidate's own model: component I ~ w, y | I ~ N(mu_I, s2) (N points, the screen's simulator
    # at a spread theta law); the 0.9 test should reject about 10% of such batches
    rng = np.random.default_rng(7)
    M, P, N, s2 = 3000, 64, 20, 0.04
    th = 1.2 + 0.1 * rng.standard_normal((M, P))
    x = rng.uniform(0, 1, (M, N))
    mu = np.sin(5 * th[:, :, None] * x[:, None, :]) + 5 * x[:, None, :]
    I = rng.integers(0, P, M)
    y = mu[np.arange(M), I] + math.sqrt(s2) * rng.standard_normal((M, N))
    w = np.full((M, P), 1.0 / P)
    Qs = B.pred_chi(y[:, None, :] - mu, np.full((M, N), s2), w)
    _, thr, acc = B.pred_chi_accept(Qs[:, None], [N], 0.9)
    rej = 1.0 - acc.mean()
    mb = (w[:, :, None] * mu).sum(1)
    vt = s2 + (w[:, :, None] * (mu - mb[:, None, :]) ** 2).sum(1)
    rej_mm = float(((((y - mb) ** 2) / vt).sum(1) > thr).mean())
    assert 0.075 <= rej <= 0.115 and rej_mm > rej + 0.02, (rej, rej_mm)
    return dict(size_resp=round(float(rej), 3), size_mixmean=round(rej_mm, 3))


if __name__ == "__main__":
    for f in (test_rules, test_lambda, test_log_value, test_pred, test_ugate, test_pred_chi):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
