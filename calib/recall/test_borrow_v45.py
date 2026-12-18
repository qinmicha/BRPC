"""Checks of the v4.5 borrow rules in the fast theta screen (workdoc section "v4.5 borrow rules (screen)";
calib/recall/quick_theta_screen.py --borrow, calib/recall/borrow_rules.py, calib/recall/summarize_v45.py).
    python -m calib.recall.test_borrow_v45          (about a minute)

1. defaults: without --borrow the JSON and the printed tables of a v4.4 run are those pinned before the option
   (test_track_v44's digests; skipped with other numpy / scipy versions); a run with --borrow equals it apart from the
   borrow records, the config's borrow keys, the stream line's note and the borrow tables;
2. original and local are the distance and local sources of the steps (n <= 3) and of a --horizon 6 run (n <= 6),
   number for number; strict at the method's eps is original; accum:3 is local for n < 3 and original after;
3. filter_trace = filter_from (particles and weights, bit for bit) and its predictive values recomputed;
4. mix: lambda and the estimate of every mix rule recomputed from the two filters' traces with the update written
   out; a wrong match that mix recovers from (lambda below 0.15 from the first batch on, the mixture's error
   close to the local one) and a right one it keeps (lambda above 0.5); the w_flat = 0.51 equivalence in numbers;
5. pred: fit_post = Fingerprinter.fit; log p_r(a) and the reference against a brute-force density for some
   candidates; the retained set S < S0 recomputed; at one query inside a run, every candidate's S_n(a), S_n(0), the
   retained set and weights (through the estimate of the filter they start), the pred+mix lambda and estimate, and
   pred-chi and pred-chi:0.9:sig (S_n and S_n(0) with sigma_fit^2 for the latter; z2 from brute-force
   responsibilities, the chi-square threshold, the accepted, the estimate) recomputed; the size of the sig variant's
   test under its own model (batches drawn from real candidates' predictive mixtures: about 10% rejected);
6. ugate: the acceptance probability recomputed from the cached curve draws, the draws reproducible, the selection
   = the method's softmax over the accepted;
7. no rule reads the truth: theta*, regimes and true curves scrambled leave every rule's estimate, firing, set and
   lambda unchanged;
8. refusals; the jobs file figs/recall/logs/s02_v45_borrow.jobs (LF, six conditions, each line runs with the
   launcher's COMMON options on tiny streams); the launcher refuses V44_JOBS without V44_OUT;
9. summarize_v45 on hand-made records: per-seed MAE, differences, intervals, mismatch and match rates, lambda, the
   pop-fallback comparator from the steps, the beats-local count, lambda with a right / wrong retained set, the
   accepted share by true distance.
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import math
import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.special import logsumexp
from scipy.stats import chi2, norm

from . import borrow_rules as BR
from . import quick_theta_screen as Q
from .test_track_v44 import BASE, PIN, PINNED_WITH, _digest, _main, _refused, _run
from .theta_fuse_pf import ParticleThetaFuser

S = Q.load_settings()
S_SET = S
ROOT = Path(__file__).resolve().parents[2]
RULES = list(BR.RULES_V45) + ["strict:0.45"]


def _stream(seed=1020, nseg=12):
    return Q.make_stream(seed, Q.make_cfg(dict(n_segments=nseg, phase_mode="reset")))


def _screen(st, rules=RULES, H=6, horizon=3, M=32):
    return Q.screen_stream(1020, st.cfg, False, M, horizon, S, ["distance", "all", "flat"], stream=st,
                           kappa=Q.kappa_value("cov-len:4"), v42=True, s2="floor", v44=True,
                           borrow=(BR.parse_rules(rules), H))


# ------------------------------------------------------------------------------------------------------------ tests
def test_defaults():
    d0, p0 = _run([])
    d1, p1 = _run(["--borrow"] + list(BR.RULES_V45))
    assert all("borrow" not in s for s in d0["streams"]) and "borrow" not in d0["config"]["v44"]
    assert d1["config"]["v44"].pop("borrow") == list(BR.RULES_V45) and d1["config"]["v44"].pop("borrow_horizon") == 6
    assert d1["config"]["v44"].pop("borrow_dtrue_bins") == list(Q.DTRUE_BINS)
    assert all(s.pop("borrow") for s in d1["streams"])
    assert d0 == d1, "a run with --borrow changed the other output"
    p1 = re.sub(r"; borrow: \d+ records \(%d rules, n <= 6\)" % len(BR.RULES_V45), "", p1)
    assert p1.startswith(p0) and "v4.5 borrow rules, n = 1..3" in p1[len(p0):]
    got = dict(json=_digest(d0), stdout=_digest(p0))
    if (np.__version__, scipy.__version__) != PINNED_WITH:
        return f"SKIPPED the pinned digests (pinned with numpy {PINNED_WITH[0]}, scipy {PINNED_WITH[1]})"
    bad = [k for k in PIN if got[k] != PIN[k]]
    assert not bad, f"default outputs changed: {bad} {got}"
    return dict(pinned=len(PIN))


def _same(a: dict, b: dict) -> bool:
    """Equal records (nan equals nan)."""
    return a.keys() == b.keys() and all(a[k] == b[k] or (isinstance(a[k], float) and isinstance(b[k], float)
                                                         and math.isnan(a[k]) and math.isnan(b[k])) for k in a)


def _eff(q, p="distance"):
    return q[p]["err"] if q[p]["fired"] else q["err_local"]


def test_original():
    st = _stream()
    r3 = _screen(st)
    st6 = Q.screen_stream(1020, st.cfg, False, 32, 6, S, ["distance", "all", "flat"], stream=st,
                          kappa=Q.kappa_value("cov-len:4"), v42=True, s2="floor", v44=True)
    s3 = {(q["seg"], q["n"]): q for q in r3["steps"]}
    s6 = {(q["seg"], q["n"]): q for q in st6["steps"]}
    k3 = 0
    for b in r3["borrow"]:
        o = b["original"]
        for ref in ([s3[(b["seg"], b["n"])]] if b["n"] <= 3 else []) + [s6[(b["seg"], b["n"])]]:
            d = ref["distance"]
            assert o["fired"] == d["fired"] and o["err"] == _eff(ref) and b["est_local"] == ref["est_local"]
            if d["fired"]:
                assert o["est"] == d["est"] and o["k"] == d["k"] and o["wtrue"] == d["wtrue"]
            k3 += 1
        assert _same(b["strict:0.45"], o), "strict at the method's eps differs from original"
        a = b["accum:3"]
        if b["n"] < 3:
            assert not a["fired"] and a["est"] == b["est_local"]
        else:                           # accum has no acc_bins (its accepted set is original's from n = K on)
            assert "acc_bins" not in a and _same(a, {k: v for k, v in o.items() if k != "acc_bins"})
    return dict(compared=k3, records=len(r3["borrow"]))


def test_filter_trace():
    st = _stream()
    k = Q.kappa_value("cov-len:4")
    pf = Q._fuser(1020, Q._sid(st, Q.kappa_gate(k)), S, 32, False, k, "floor")
    Q._add_batches(pf, st.batches, Q.given_alphas(st, k, pf))
    n_ok = 0
    starts = [b for b in range(len(st.batches) - 6) if pf.data[b] is not None]
    for tau, t in ((starts[0], starts[0] + 5), (starts[40], starts[40] + 3), (starts[100], starts[100])):
        th0 = np.random.default_rng(tau).uniform(0, 3, 32)
        a = pf.filter_from(th0, tau, t, np.random.default_rng([1, tau]))
        th, w, lu, lq, N = Q.filter_trace(pf, th0, tau, t, np.random.default_rng([1, tau]), st.batches)
        assert np.array_equal(a[0], th) and np.array_equal(a[1], w)
        assert len(lu) == t - tau + 1 and lu[0] == BR.log_value(pf.loglik(tau, th0))
        x, y, s2 = pf.data[tau]
        yh = (np.sin(5 * th0[:, None] * x[None, :]) + 5 * x[None, :]).mean(0)
        assert math.isclose(lq[0], -np.mean((y - yh) ** 2) / (2 * s2), rel_tol=1e-12)
        assert list(N) == [len(st.batches[s]["x"]) for s in range(tau, t + 1)]
        n_ok += 1
    return dict(windows=n_ok)


def _lam_by_hand(lr, lo, A):
    lam = 0.5
    for a, b in zip(lr, lo):
        ur, ul = math.exp(a - max(a, b)), math.exp(b - max(a, b))
        lam = lam * ur / (lam * ur + (1 - lam) * ul)
        lam = (1 - A) * lam + A * 0.5
    return lam


def test_mix():
    st = _stream()
    seen = {}
    orig = Q._borrow_query

    def spy(c, tau, n, ents, visit, length, cache):
        rec = orig(c, tau, n, ents, visit, length, cache)
        if rec["original"]["fired"] and len(seen) < 6:
            t = tau + n - 1
            tr = {}
            for name, sel in (("loc", None), ("rec", rec)):
                rng = np.random.default_rng([c.seed, c.sid, int(t), Q.T_FILTER])
                if sel is None:
                    th0, _ = c.pf.prior_sample([], [], S["wflat"], True, c.M, rng)
                else:
                    r = np.arange(n)
                    ia = (ents[:, None] + r[None, :]).reshape(-1)
                    ic = np.repeat((tau + r)[None, :], len(ents), 0).reshape(-1)
                    g = Q._rule(c.spg, Q.pair_e(c.spg, c.tr, c.mu, ia, ic).reshape(len(ents), n).mean(1), n)
                    th0, _ = c.pf.prior_sample(ents[g["pos"]], np.asarray(g["w"], float), S["wflat"], False, c.M, rng)
                tr[name] = Q.filter_trace(c.pf, th0, tau, t, rng, c.batches)
            seen[(tau, n)] = (rec, tr)
        return rec

    Q._borrow_query = spy
    try:
        _screen(st)
    finally:
        Q._borrow_query = orig
    assert seen
    for (tau, n), (rec, tr) in seen.items():
        (thl, wl, lul, lql, Nl), (thr, wr, lur, lqr, Nr) = tr["loc"], tr["rec"]
        assert float(wr @ thr) == rec["mix:log:0"]["est_rec"] and float(wl @ thl) == rec["est_local"]
        for lab, (lr, lo), A in (("mix:log:0", (lur, lul), 0.0), ("mix:log:0.1", (lur, lul), 0.1),
                                 ("mix:logpt:0.1", (lur / Nr, lul / Nl), 0.1), ("mix:sq:0", (lqr, lql), 0.0),
                                 ("mix:sq:0.1", (lqr, lql), 0.1)):
            lam = _lam_by_hand(lr, lo, A)
            m = rec[lab]
            assert math.isclose(m["lam"], lam, rel_tol=1e-9, abs_tol=1e-12), (lab, m["lam"], lam)
            assert math.isclose(m["est"], (1 - lam) * rec["est_local"] + lam * m["est_rec"], rel_tol=1e-12)
    # a wrong match that mix recovers from, a right one it keeps (fuser of the screen, one closed history segment)
    rng = np.random.default_rng(5)
    pf = ParticleThetaFuser(S["sigma_eps"], q=S["q"], hazard=S["h"], M=512, seed=(9,))
    th_hist, th_now = 2.5, 1.0
    batches = []
    for b in range(16):
        th = th_hist if b < 10 else th_now
        x = rng.uniform(0, 1, 20)
        y = np.sin(5 * th * x) + 5 * x + rng.normal(0, 0.2, 20)
        pf.add_batch(x, y)
        batches.append(dict(x=x, y=y))
    pf.close_segment(0, 9)
    res = {}
    for name, ent in (("wrong", 0), ("right", None)):
        r0 = np.random.default_rng(11)
        if ent is None:                   # a right match: a law at theta = 1 (a closed copy of the current regime)
            pf2 = ParticleThetaFuser(S["sigma_eps"], q=S["q"], hazard=S["h"], M=512, seed=(9,))
            for b in range(10):
                pf2.add_batch(batches[10 + b % 6]["x"], batches[10 + b % 6]["y"])
            pf2.close_segment(0, 9)
            pf.smo[99] = pf2.smo[0]
            ent = 99
        th0, _ = pf.prior_sample([ent], [1.0], S["wflat"], False, 512, r0)
        thr, wr, lur, _, _ = Q.filter_trace(pf, th0, 10, 15, r0, batches)
        r1 = np.random.default_rng(11)
        th0l, _ = pf.prior_sample([], [], S["wflat"], True, 512, r1)
        thl, wl, lul, _, _ = Q.filter_trace(pf, th0l, 10, 15, r1, batches)
        lam = BR.lambda_path(lur, lul)
        mix = BR.mix_estimate(wl @ thl, wr @ thr, lam[-1])
        res[name] = (lam, abs(mix - th_now), abs(wl @ thl - th_now), abs(wr @ thr - th_now))
    lam, e_mix, e_loc, e_rec = res["wrong"]
    # rec holds w_flat = 0.02 of U[0, 3]: its filter recovers through those particles, so lambda falls to the share
    # they earn and stays (both filters then predict alike)
    assert np.all(lam < 0.15) and abs(e_mix - e_loc) < 0.01, res["wrong"]
    assert res["right"][0][-1] > 0.5, res["right"]
    return dict(queries=len(seen), wrong_lambda=[float(f"{v:.3g}") for v in lam],
                right_lambda=float(f"{res['right'][0][-1]:.3g}"))


def test_mix_wflat():
    """mix:log:0 against the single filter of the distance prior with w_flat = 0.51 (= 0.5 rec + 0.5 loc, rec holding
    0.02 flat): equal in expectation; the mean absolute difference over the queries where original fires is reported,
    with that of mix:log:0 against original (w_flat = 0.02)."""
    st = _stream(nseg=16)
    out = dict(mix_w51=[], mix_orig=[], w51_orig=[])
    orig = Q._borrow_query

    def spy(c, tau, n, ents, visit, length, cache):
        rec = orig(c, tau, n, ents, visit, length, cache)
        if rec["original"]["fired"]:
            t = tau + n - 1
            r = np.arange(n)
            ia = (ents[:, None] + r[None, :]).reshape(-1)
            ic = np.repeat((tau + r)[None, :], len(ents), 0).reshape(-1)
            g = Q._rule(c.spg, Q.pair_e(c.spg, c.tr, c.mu, ia, ic).reshape(len(ents), n).mean(1), n)
            rng = np.random.default_rng([c.seed, c.sid, int(t), Q.T_FILTER])
            th0, _ = c.pf.prior_sample(ents[g["pos"]], np.asarray(g["w"], float), 0.51, False, c.M, rng)
            th, w, _ = c.pf.filter_from(th0, tau, t, rng)
            e51 = float(w @ th)
            out["mix_w51"].append(abs(rec["mix:log:0"]["est"] - e51))
            out["mix_orig"].append(abs(rec["mix:log:0"]["est"] - rec["original"]["est"]))
            out["w51_orig"].append(abs(e51 - rec["original"]["est"]))
        return rec

    Q._borrow_query = spy
    try:
        Q.screen_stream(1020, st.cfg, False, 512, 3, S, ["distance", "all", "flat"], stream=st,
                        kappa=Q.kappa_value("cov-len:4"), v42=True, s2="floor", v44=True,
                        borrow=(BR.parse_rules(["mix:log:0"]), 6))
    finally:
        Q._borrow_query = orig
    m = {k: float(np.mean(v)) for k, v in out.items()}
    assert m["mix_w51"] < m["w51_orig"], m
    return dict(n=len(out["mix_w51"]), **{k: round(v, 5) for k, v in m.items()})


def test_pred():
    st = _stream()
    holder = {}
    orig = Q.borrow_segment

    def spy(c, tau, length, ents, visit):
        holder.setdefault("c", c)
        if len(ents) >= 6 and "q" not in holder:
            holder["q"] = (tau, ents.copy())
        return orig(c, tau, length, ents, visit)

    Q.borrow_segment = spy
    try:
        r = _screen(st, rules=["pred", "pred:nodelta"], H=3)
    finally:
        Q.borrow_segment = orig
    c = holder["c"]
    fp = c.fpr
    for b in (3, 50, 100):
        x, y = np.asarray(st.batches[b]["x"]), np.asarray(st.batches[b]["y"])
        w, m, C = Q.fit_post(fp, x, y)
        w0, m0 = fp.fit(x, y)
        assert np.array_equal(w, w0) and np.array_equal(m, m0) and np.allclose(C, C.T)
    tau, ents = holder["q"]
    for delta in (True, False):
        for rr in (0, 2):
            pb = Q._pred_batch(c, tau, rr, ents, (delta,))[delta]
            bc = tau + rr
            x, y = np.asarray(st.batches[bc]["x"]), np.asarray(st.batches[bc]["y"])
            s2 = c.pf.data[bc][2] if c.pf.data[bc] is not None else c.pf.batch_scale(x, y)
            for k in (0, len(ents) // 2, len(ents) - 1):
                ba = int(ents[k]) + rr
                th, wt = c.pf.smo[ba]
                if delta:
                    xa, ya = np.asarray(st.batches[ba]["x"]), np.asarray(st.batches[ba]["y"])
                    w, m, C = Q.fit_post(fp, xa, ya)
                    YS, g = fp.design(x)
                    dk = m @ g                                   # [n_theta, N] discrepancy mean at x per grid theta
                    d = w @ dk
                    kx = fp.k(x, fp.Z)
                    cond = fp.cfg.k_var - np.einsum("nj,jn->n", kx, g)
                    v = np.einsum("in,ij,jn->n", g, C, g) + cond + w @ (dk - d) ** 2
                else:
                    d, v = np.zeros(len(x)), np.zeros(len(x))
                mu = np.sin(5 * th[:, None] * x[None, :]) + 5 * x[None, :] + d[None, :]
                dens = np.prod(norm.pdf(y[None, :], mu, np.sqrt(s2 + v)[None, :]), axis=1)
                assert math.isclose(pb["lp"][k], math.log(wt @ dens), rel_tol=1e-9), (delta, rr, k)
            gr = c.pf.grid
            v0 = fp.cfg.k_var if delta else 0.0
            dens0 = np.prod(norm.pdf(y[None, :], np.sin(5 * gr[:, None] * x[None, :]) + 5 * x[None, :],
                                     math.sqrt(s2 + v0)), axis=1)
            assert math.isclose(pb["lp0"], math.log(dens0.mean()), rel_tol=1e-9)
    nb = nf = 0
    for b in r["borrow"]:
        for lab in ("pred", "pred:nodelta"):
            p = b[lab]
            assert p["fired"] == (p["n_below"] > 0) == (p["S_min"] < p["S0"])
            assert p["k"] == min(p["n_below"], BR.PRED_MAX)
            nf += p["fired"]
            nb += 1
    return dict(records=nb, fired=nf)


def _cand(c, tau, r, a):
    """The candidate's predictive model for the current batch tau + r, written out: x, y, s2 (the fuser's), the
    smoothed law (th, wt) of batch a + r and the theta-marginal discrepancy d, v of its mean-curve fit."""
    fp, bc = c.fpr, tau + r
    x, y = np.asarray(c.batches[bc]["x"]), np.asarray(c.batches[bc]["y"])
    s2 = c.pf.data[bc][2] if c.pf.data[bc] is not None else c.pf.batch_scale(x, y)
    th, wt = c.pf.smo[int(a) + r]
    xa, ya = np.asarray(c.batches[int(a) + r]["x"]), np.asarray(c.batches[int(a) + r]["y"])
    w, m, C = Q.fit_post(fp, xa, ya)
    YS, g = fp.design(x)
    dk = m @ g
    d = w @ dk
    cond = np.maximum(fp.cfg.k_var - np.einsum("nj,jn->n", fp.k(x, fp.Z), g), 0.0)
    v = np.einsum("in,ij,jn->n", g, C, g) + cond + w @ (dk - d) ** 2
    return x, y, s2, th, wt, d, v


def _brute(c, tau, r, a, sig=False):
    """log p_r(a), the pred-chi Q_r(a) and the reference log p_r(0) by brute force (normal log densities,
    responsibilities written out); sig: sigma_fit^2 in place of the fuser's s2."""
    fp, bc = c.fpr, tau + r
    x, y = np.asarray(c.batches[bc]["x"]), np.asarray(c.batches[bc]["y"])
    s2 = c.pf.data[bc][2] if c.pf.data[bc] is not None else c.pf.batch_scale(x, y)
    if sig:
        s2 = fp.cfg.sigma ** 2
    th, wt = c.pf.smo[int(a) + r]
    xa, ya = np.asarray(c.batches[int(a) + r]["x"]), np.asarray(c.batches[int(a) + r]["y"])
    w, m, C = Q.fit_post(fp, xa, ya)
    YS, g = fp.design(x)
    dk = m @ g
    d = w @ dk
    cond = np.maximum(fp.cfg.k_var - np.einsum("nj,jn->n", fp.k(x, fp.Z), g), 0.0)
    v = np.einsum("in,ij,jn->n", g, C, g) + cond + w @ (dk - d) ** 2
    mu = np.sin(5 * th[:, None] * x[None, :]) + 5 * x[None, :] + d[None, :]
    lf = norm.logpdf(y[None, :], mu, np.sqrt(s2 + v)[None, :]).sum(1)
    with np.errstate(divide="ignore"):
        lj = np.log(wt) + lf
    rho = np.exp(lj - logsumexp(lj))
    z = ((y[None, :] - mu) ** 2 / (s2 + v)[None, :]).sum(1)
    gr = c.pf.grid
    l0 = norm.logpdf(y[None, :], np.sin(5 * gr[:, None] * x[None, :]) + 5 * x[None, :], math.sqrt(s2 + fp.cfg.k_var))
    return float(logsumexp(lj)), float(rho @ z), len(x), float(logsumexp(l0.sum(1)) - math.log(len(gr)))


def test_pred_screen():
    """One query inside a run: pred's S, S0, retained set and weights, the pred+mix lambda and pred-chi recomputed."""
    st = _stream()
    holder = {}
    orig = Q._borrow_query

    def spy(c, tau, n, ents, visit, length, cache):
        rec = orig(c, tau, n, ents, visit, length, cache)
        if (n == 3 and "q" not in holder and len(ents) >= 4 and rec["pred"]["fired"]
                and 0 < rec["pred-chi:0.9"]["n_acc"] < len(ents) and 0 < rec["pred-chi:0.9:sig"]["n_acc"] < len(ents)):
            holder["q"] = (c, tau, n, ents.copy(), rec)
        return rec

    Q._borrow_query = spy
    try:
        _screen(st, rules=["pred", "pred+mix", "pred-chi:0.9", "pred-chi:0.9:sig"], H=3)
    finally:
        Q._borrow_query = orig
    c, tau, n, ents, rec = holder["q"]
    t = tau + n - 1
    B = np.array([[_brute(c, tau, r, a) for r in range(n)] for a in ents])        # [K, n, 4]
    Nn = B[0, :, 2]
    S = -B[:, :, 0].sum(1) / Nn.sum()
    S0 = -B[0, :, 3].sum() / Nn.sum()
    p = rec["pred"]
    assert math.isclose(p["S0"], S0, rel_tol=1e-9) and math.isclose(p["S_min"], S.min(), rel_tol=1e-9)
    assert p["n_below"] == int((S < S0).sum()) and p["k"] == min(p["n_below"], BR.PRED_MAX)

    def filt(pos, w):
        rng = np.random.default_rng([c.seed, c.sid, int(t), Q.T_FILTER])
        if pos is None:
            th0, _ = c.pf.prior_sample([], [], S_["wflat"], True, c.M, rng)
        else:
            th0, _ = c.pf.prior_sample(ents[pos], w, S_["wflat"], False, c.M, rng)
        return Q.filter_trace(c.pf, th0, tau, t, rng, c.batches)

    S_ = S_SET
    pos, w = BR.pred_select(S, S0)
    thr_, wr, lur, _, Nr = filt(pos, w)
    est_rec = float(wr @ thr_)
    assert math.isclose(p["est"], est_rec, rel_tol=1e-9), (p["est"], est_rec)
    thl, wl, lul, _, Nl = filt(None, None)
    assert float(wl @ thl) == rec["est_local"]
    lam = _lam_by_hand(lur / Nr, lul / Nl, 0.1)
    pm = rec["pred+mix"]
    assert math.isclose(pm["lam"], lam, rel_tol=1e-9) and math.isclose(pm["est_rec"], est_rec, rel_tol=1e-9)
    assert math.isclose(pm["est"], (1 - lam) * rec["est_local"] + lam * est_rec, rel_tol=1e-9)
    # pred-chi
    pc = rec["pred-chi:0.9"]
    Qs = B[:, :, 1].sum(1)
    thr = chi2.ppf(0.9, int(Nn.sum()))
    acc = Qs <= thr
    top = int(np.argmin(S))
    assert pc["n_acc"] == int(acc.sum()) and sum(pc["acc_bins"]) == pc["n_acc"] and pc["fired"] == bool(acc.any())
    assert math.isclose(pc["z2_top"], Qs[top] / Nn.sum(), rel_tol=1e-9) and math.isclose(pc["thr_pt"], thr / Nn.sum())
    pos, w = BR.pred_select_ok(S, acc)
    th, wc, _, _, _ = filt(pos, w)
    assert pc["k"] == len(pos) and math.isclose(pc["est"], float(wc @ th), rel_tol=1e-9)
    # pred-chi:0.9:sig: S, its reference and Q with sigma_fit^2; the chi-square test; the selection by its own S
    ps = rec["pred-chi:0.9:sig"]
    Bs = np.array([[_brute(c, tau, r, a, sig=True) for r in range(n)] for a in ents])
    Ss = -Bs[:, :, 0].sum(1) / Nn.sum()
    S0s = -Bs[0, :, 3].sum() / Nn.sum()
    Qss = Bs[:, :, 1].sum(1)
    accs = Qss <= thr
    tops = int(np.argmin(Ss))
    assert math.isclose(ps["S0"], S0s, rel_tol=1e-9) and math.isclose(ps["S_min"], Ss.min(), rel_tol=1e-9)
    assert ps["n_below"] == int((Ss < S0s).sum()) and ps["n_acc"] == int(accs.sum()) == sum(ps["acc_bins"])
    assert math.isclose(ps["z2_top"], Qss[tops] / Nn.sum(), rel_tol=1e-9) and ps["fired"] == bool(accs.any())
    pos, w = BR.pred_select_ok(Ss, accs)
    th, wc, _, _, _ = filt(pos, w)
    assert ps["k"] == len(pos) and math.isclose(ps["est"], float(wc @ th), rel_tol=1e-9)
    # size of the sig test under its own model: batches drawn from the predictive mixtures of three real candidates
    # (component i ~ w, y = y_sim(x, theta_i) + d_a(x) + N(0, sigma_fit^2 + v_a(x)) at the current batch's points)
    rng = np.random.default_rng(12)
    rej = []
    for a in ents[:3]:
        x, _, _, th_a, wt, d, v = _cand(c, tau, 0, a)
        var = c.fpr.cfg.sigma ** 2 + v
        I = rng.choice(len(th_a), size=1500, p=wt)
        mu = np.sin(5 * th_a[:, None] * x[None, :]) + 5 * x[None, :] + d[None, :]
        ysim = mu[I] + np.sqrt(var)[None, :] * rng.standard_normal((1500, len(x)))
        Qd = np.array([BR.pred_chi((yy[None, :] - mu)[None], var[None], wt[None])[0] for yy in ysim])
        rej.append(float((Qd > chi2.ppf(0.9, len(x))).mean()))
    assert all(0.07 <= r <= 0.125 for r in rej), rej
    return dict(n=n, n_cand=len(ents), pred_k=p["k"], chi_acc=pc["n_acc"], sig_acc=ps["n_acc"], lam=round(lam, 4),
                z2_top=round(pc["z2_top"], 3), z2_top_sig=round(ps["z2_top"], 3), thr_pt=round(pc["thr_pt"], 3),
                sig_size=[round(r, 3) for r in rej])


def test_ugate():
    st = _stream()
    holder = {}
    orig = Q._borrow_query

    def spy(c, tau, n, ents, visit, length, cache):
        rec = orig(c, tau, n, ents, visit, length, cache)
        if n == 2 and "q" not in holder and len(ents) >= 5 and rec["ugate:0.1"]["n_acc"] > 0:
            holder["q"] = (c, tau, ents.copy(), rec)
        return rec

    Q._borrow_query = spy
    try:
        _screen(st, rules=["ugate:0.9", "ugate:0.1"], H=2)
    finally:
        Q._borrow_query = orig
    c, tau, ents, rec = holder["q"]
    n = 2
    D2 = np.zeros((len(ents), BR.UGATE_DRAWS))
    for j in range(n):
        fc = Q._post(c, tau + j)["draws"]
        for k, a in enumerate(ents):
            D2[k] += ((Q._post(c, int(a) + j)["draws"] - fc) ** 2) @ Q.GRID_H / n
    p = BR.accept_prob(D2, c.spg.eps)
    r = np.arange(n)
    ia = (ents[:, None] + r[None, :]).reshape(-1)
    ic = np.repeat((tau + r)[None, :], len(ents), 0).reshape(-1)
    D2g = Q.pair_e(c.spg, c.tr, c.mu, ia, ic).reshape(len(ents), n).mean(1)
    for lab, lv in (("ugate:0.9", 0.9), ("ugate:0.1", 0.1)):
        u = rec[lab]
        acc = p >= lv
        assert u["n_acc"] == int(acc.sum()) and u["p_top"] == float(p[int(np.argmin(D2g))])
        assert u["fired"] == bool(acc.any())
        if acc.any():
            _, keep, qsel = Q.select_q(c.spg, -c.spg.beta * n * D2g, acc)
            assert u["k"] == len(keep)
    # the draws: reproducible from their generator, their mean near the mean curve
    b = int(ents[0])
    d1 = Q._post(c, b)["draws"]
    c2 = copy.copy(c)
    c2.post = {}
    assert np.array_equal(Q._post(c2, b)["draws"], d1)
    return dict(n_acc_09=rec["ugate:0.9"]["n_acc"], n_acc_01=rec["ugate:0.1"]["n_acc"], n_cand=len(ents))


def test_truth_blind():
    st = _stream()
    r0 = _screen(st)
    st2 = copy.deepcopy(st)
    rng = np.random.default_rng(3)
    for b in st2.batches:
        b["th"] = float(rng.uniform(0, 3))
        b["reg"] = int(rng.integers(0, 9))
    st2.f_grid = np.asarray(st2.f_grid) + rng.normal(0, 1, np.shape(st2.f_grid))
    r1 = _screen(st2)
    keys = ("fired", "est", "k", "lam", "est_rec", "n_acc", "S0", "S_min", "n_below", "p_top", "z2_top", "z2_min",
            "thr_pt")
    n = 0
    for a, b in zip(r0["borrow"], r1["borrow"]):
        assert a["est_local"] == b["est_local"]
        for lab in RULES:
            for k in keys:
                if k in a[lab]:
                    x, y = a[lab][k], b[lab][k]
                    assert x == y or (isinstance(x, float) and math.isnan(x) and math.isnan(y)), (lab, k)
                    n += 1
    return dict(values=n)


def test_refusals():
    b = ["--seeds", "1020", "--phase", "reset", "--particles", "16", "--n_segments", "6"]
    _refused(b + ["--borrow", "mix:log:0"], "v4.4 run")
    _refused(b + ["--v44", "--borrow_horizon", "4"], "needs --borrow")
    _refused(b + ["--v44", "--borrow", "mix:log:2"], "borrow rule")
    _refused(b + ["--v44", "--borrow", "pred", "pred"], "twice")
    _refused(b + ["--v44", "--borrow", "pred", "--borrow_horizon", "7"], "1..m")
    _refused(b + ["--v44", "--borrow", "accum:5", "--borrow_horizon", "4"], "never borrows")
    _refused(b + ["--v44", "--borrow", "pred", "--kappa", "alpha-pop"], "v4.3")
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            Q.main(b + ["--v44", "--borrow", "pred", "--grid", "s2=floor,nofloor"])
    except SystemExit:
        pass
    else:
        raise AssertionError("--borrow with --grid accepted")
    return dict(refused=8)


def test_jobs():
    root = ROOT / "figs" / "recall" / "logs"
    raw = (root / "s02_v45_borrow.jobs").read_bytes()
    assert b"\r" not in raw, "CRLF in the jobs file"
    lines = [x for x in raw.decode("utf-8").splitlines() if x.strip() and not x.startswith("#")]
    names = [x.split("|")[0] for x in lines]
    assert names == ["H__covlen4_floor", "P__covlen4_floor", "H_nr10__covlen4_floor", "P_nr10__covlen4_floor",
                     "H_nr18w__covlen4_floor", "P_nr18w__covlen4_floor"], names
    v44 = {x.split("|")[0]: x.split("|")[1] for x in
           (ROOT / "figs" / "recall" / "logs" / "s02_v44_batch2_noncyclic.jobs").read_text(encoding="utf-8").splitlines()
           + (ROOT / "figs" / "recall" / "logs" / "s02_v44_batch1.jobs").read_text(encoding="utf-8").splitlines()
           if "|" in x and not x.startswith("#")}
    common = re.search(r'COMMON="([^$"]*)', (root / "s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    for x in lines:
        name, opts = x.split("|")
        o = opts.split()
        i = o.index("--borrow_horizon")
        assert " ".join(o[:i]) == v44[name], (name, "the v4.4 job's options")
        assert o[i:i + 3] == ["--borrow_horizon", "6", "--borrow"] and o[i + 3:] == list(BR.RULES_V45), name
        js = Path(tempfile.mkdtemp()) / "j.json"
        _main(["--seeds", "1020"] + o + common + ["--particles", "8", "--n_segments", "4", "--phase", "reset",
                                                  "--json", str(js)])
        d = json.loads(js.read_text(encoding="utf-8"))
        assert d["config"]["v44"]["borrow"] == list(BR.RULES_V45) and d["config"]["horizon"] == 3
    # the launcher: V44_JOBS without V44_OUT is refused before anything runs
    env = dict(__import__("os").environ, V44_JOBS="figs/recall/logs/s02_v45_borrow.jobs")
    env.pop("V44_OUT", None)
    pr = subprocess.run(["bash", str(root / "s02_v44_run.sh"), "borrow"], env=env, capture_output=True, text=True,
                        timeout=60)
    assert pr.returncode != 0 and "V44_OUT" in pr.stdout + pr.stderr, (pr.returncode, pr.stdout, pr.stderr)
    return dict(jobs=len(lines))


def test_summary():
    from . import summarize_v45 as SV
    tmp = Path(tempfile.mkdtemp())
    d = tmp / "runs"
    d.mkdir()
    rules = ["original", "mix:log:0"]

    def rec(n, visit, dt, e_loc, e_o, f_o, e_m, lam, e_pop, f_pop, wt):
        wt = wt if f_o else float("nan")
        return dict(seg=0, visit=visit, vkind=None, n=n, len=8, tau=0, t=n - 1, theta_star=1.0, reg=0, n_cand=3,
                    n_same=1, dtrue_all=dt, dtrue_same=dt, dtrue_bins=[1, 1, 0, 0, 1], k_grid=int(f_o), N_t=20,
                    alpha_t=1.0, est_local=1.0 + e_loc, err_local=e_loc,
                    original=dict(fired=f_o, est=0.0, err=e_o, k=1, wtrue=wt, has=1.0, acc_bins=[1, 0, 0, 0, int(f_o)]),
                    **{"mix:log:0": dict(fired=f_o, est=0.0, err=e_m, k=1, wtrue=wt, has=1.0, lam=lam, est_rec=0.0)})

    def step(n, visit, dt, e_loc, e_o, f_o, e_m, lam, e_pop, f_pop, wt):
        return dict(seg=0, n=n, err_local=e_loc, **{"pop-fallback": dict(fired=f_pop, err=e_pop if f_pop else None)})
    # (n, visit, dtrue_all, err local, err original, fired, err mix, lambda, err pop-fallback, pop fired, wtrue) per
    # seed (two phases for 1020); steps (pop-fallback) for n <= 3 only
    R = {1020: {"reset": [(1, "rev", 0.1, 0.4, 0.1, True, 0.2, 0.9, 0.3, True, 1.0),
                          (2, "first", 0.9, 0.2, 0.5, True, 0.3, 0.1, 0.15, True, 0.0)],
                "random": [(1, "rev", 0.2, 0.3, 0.1, True, 0.1, 0.8, 0.2, False, 1.0),
                           (4, "rev", 0.2, 0.3, 0.3, True, 0.3, 0.5, None, None, 1.0)]},
         1021: {"reset": [(1, "rev", 0.1, 0.5, 0.2, True, 0.2, 0.7, 0.4, True, 1.0),
                          (3, "first", 0.8, 0.1, 0.1, False, 0.1, 0.0, 0.05, True, 1.0)]},
         1022: {"reset": [(2, "rev", 0.3, 0.2, 0.2, True, 0.25, 0.6, 0.1, True, 0.0),
                          (1, "first", 0.7, 0.3, 0.6, True, 0.4, 0.2, 0.35, True, 0.2)]}}
    for s, ph in R.items():
        streams = [dict(seed=s, phase=p, borrow=[rec(*x) for x in xs], steps=[step(*x) for x in xs if x[0] <= 3])
                   for p, xs in ph.items()]
        js = dict(version="v4.4 screen", settings=dict(eps=0.45), config=dict(kappa="cov-len:4", particles=8,
                  horizon=3, v44=dict(s2="floor", borrow=rules, borrow_horizon=6)), streams=streams)
        (d / f"X__k__s{s}.json").write_text(json.dumps(js), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        assert SV.main(["--dir", str(d), "--seeds", "1020", "1021", "1022", "--out", str(tmp / "o")]) == 0
    import csv
    rows = list(csv.DictReader(open(tmp / "o" / "summary.csv", encoding="utf-8")))

    def cell(**kw):
        r = [x for x in rows if all(x[k] == str(v) for k, v in kw.items())]
        assert len(r) == 1, kw
        return r[0]

    # n <= 3: seed 1020 rev queries: reset n1 and random n1 (n = 4 left out)
    mae = {1020: (0.1 + 0.1) / 2, 1021: 0.2, 1022: 0.2}
    c = cell(condition="X", rule="original", split="rev", quantity="mae")
    assert abs(float(c["mean"]) - np.mean(list(mae.values()))) < 1e-6 and c["n_queries"] == "4"
    dif = {1020: ((0.2 + 0.1) / 2) - 0.1, 1021: 0.0, 1022: 0.05}           # mix - original, rev
    c = cell(condition="X", rule="mix:log:0", split="rev", quantity="minus_original")
    x = np.array(list(dif.values()))
    from scipy.stats import t as tdist
    se = x.std(ddof=1) / math.sqrt(3)
    assert abs(float(c["mean"]) - x.mean()) < 1e-6 and abs(float(c["hi"]) - (x.mean() + tdist.ppf(0.975, 2) * se)) < 1e-6
    c = cell(condition="X", rule="original", split="nosim", quantity="minus_flat")   # nosim = the three first visits
    assert abs(float(c["mean"]) - np.mean([0.5 - 0.2, 0.1 - 0.1, 0.6 - 0.3])) < 1e-6
    c = cell(condition="X", rule="original", split="nosim", quantity="fired")         # mismatch rate
    assert abs(float(c["mean"]) - np.mean([1.0, 0.0, 1.0])) < 1e-6
    c = cell(condition="X", rule="mix:log:0", split="all", quantity="lam_n4")        # lambda at n = 4 (seed 1020)
    assert abs(float(c["mean"]) - 0.5) < 1e-6 and c["n_seeds"] == "1"
    c = cell(condition="X", rule="mix:log:0", split="nosim", quantity="lam")         # every nosim query, 0 unfired
    assert abs(float(c["mean"]) - np.mean([0.1, 0.0, 0.2])) < 1e-6
    # pop-fallback: rev MAE of seed 1020 = (0.3 + err_local 0.3 (not fired)) / 2; original - pop at nosim
    c = cell(condition="X", rule="pop-fallback", split="rev", quantity="mae")
    assert abs(float(c["mean"]) - np.mean([0.3, 0.4, 0.1])) < 1e-6
    c = cell(condition="X", rule="original", split="nosim", quantity="minus_pop")
    assert abs(float(c["mean"]) - np.mean([0.5 - 0.15, 0.1 - 0.05, 0.6 - 0.35])) < 1e-6
    assert not [x for x in rows if x["rule"] == "pop-fallback" and x["quantity"].endswith("_n4")]
    # lambda where rec fires with a right (wtrue >= 0.5) / wrong set: 1020 (0.9 + 0.8) / 2 | 0.1, 1021 0.7 | -,
    # 1022 - | (0.6 + 0.2) / 2
    c = cell(condition="X", rule="mix:log:0", split="all", quantity="lam_right")
    assert abs(float(c["mean"]) - np.mean([0.85, 0.7])) < 1e-6 and c["n_seeds"] == "2" and c["n_queries"] == "3"
    c = cell(condition="X", rule="mix:log:0", split="all", quantity="lam_wrong")
    assert abs(float(c["mean"]) - np.mean([0.1, 0.4])) < 1e-6 and c["n_seeds"] == "2"
    # accepted share by true distance: bin 0 always, bin 4 where original fires (1021: 1 of 2)
    c = cell(condition="X", rule="original", split="all", quantity="acc_b4")
    assert abs(float(c["mean"]) - np.mean([1.0, 0.5, 1.0])) < 1e-6
    assert cell(condition="X", rule="original", split="all", quantity="acc_b2")["mean"] == ""
    md = (tmp / "o" / "tables.md").read_text(encoding="utf-8")
    assert "Primary" in md and "mix:log:0" in md and "First visits" in md and "- pop" in md
    # beats local at nosim: original 0 of 3 (1021 equal), pop-fallback 2 of 3
    assert "original 0 of 3" in md and "pop-fallback 2 of 3" in md, md
    return dict(rows=len(rows))


if __name__ == "__main__":
    for f in (test_defaults, test_original, test_filter_trace, test_mix, test_mix_wflat, test_pred, test_pred_screen,
              test_ugate, test_truth_blind, test_refusals, test_jobs, test_summary):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
