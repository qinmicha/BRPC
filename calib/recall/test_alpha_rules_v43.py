"""Checks of the v4.3 screen (opt-in): per-batch likelihood weights from the partial-projection bias
(calib/recall/alpha_rules.py, quick_theta_screen --kappa <rule>; workdoc section "v4.3 screen").
    conda run -n BRPC python -m calib.recall.test_alpha_rules_v43          (about 2 to 3 minutes)

1. outputs without a rule unchanged: digests of the screen's JSON for --grid kappa=0,4,inf (and with --steps and the
   alpha-oracle) pinned with the code before v4.3 (numpy 2.4.6, scipy 1.17.1; skipped with a note under other versions);
   the numbers of every rule of the first round (stored alphas, query alphas, every estimate and interval) on two
   streams pinned with the first round's code;
2. formulas: alpha = 1 / (1 + J tau^2) (b = 0 -> 1, J b^2 = 1 -> 1 / 2, tau^2 < 0 -> 1) minimises the mean squared error
   of the tempered posterior mean when the likelihood's scale is the noise variance; with a mis-scaled likelihood (scale
   s^2 != sigma^2) the minimum is at alpha* = min(1, s^2 / (sigma^2 + G b^2)) (alpha_opt): closed form over a grid of
   alpha for every prior precision, and a simulation of the linear model (posterior means of sampled priors and noise);
   the linearised bias is the Gauss-Newton step of the batch's least-squares fit and is orthogonal to g after the
   re-projection (b_[0,1] = 0); the pooled bias of intervals covering [0, 1] with weights J_I proportional to
   <g, g>_I is 0; the fallback is kappa 4; batch_s2 is the scale the fuser stores; the oracle-lin bias is within 10% of
   the exact one (median) at lam 0.1; the exact rules' bias equals a brute-force argmin of the SSE on XQ and on XF (rows
   added in two steps) and is 0 for simulator curves;
3. quadrature (regression case): the true curve of batch 31 of the five-segment stream of seed 3 on [0.75, 1]:
   theta_I - theta* = +1.400 on XQ (25 points per quarter), -0.043 on XF (alpha-pop-exact-fine), 2000 points and in
   theta_star_interval;
4. lam = 0 (no discrepancy): every online rule's alphas are near 1 (the minimum is returned; the -rob rules' a little
   less), the raw control is not; the oracle rules give 1 exactly (the optimal form: min(1, s_t^2 / 0.2^2) = 1);
   (test_formula: alpha-bias-oracle-lin-s2 has the bias of alpha-bias-oracle-lin and J on the fuser's batch scale;
   alpha-opt-oracle has alpha-bias-oracle's bias and min(1, s_t^2 / (0.2^2 + G b^2)));
5. ORACLE flags: the rules that read the truth are flagged in the stream line, every --grid row and the grid JSON; the
   online rules are not; alpha_rules.depends() of every rule;
6. isolation: another truth (theta*, regime labels, true curves, phi, phases), another cfg.lam (stream number held),
   other interval labels lo / hi, other segment flags and another regime list change no stored alpha, no query alpha
   and no estimate or interval of any source under the online rules; the oracle rules change exactly where depends()
   says (truth_t: truth, lam, lo / hi; truth_all: truth, lam);
7. causality: other responses or inputs after batch t0 change no stored alpha, query alpha or query of batches <= t0
   (every rule); the responses of one batch t1 change, per depends(): the stored alpha of t1 exactly for the rules that
   read y_t (s_t^2), the later alphas of the segment for the -s0 rules (theta_cur), a query alpha of an earlier window
   batch at a query >= t1 for alpha-match / alpha-cum (retrospective), and nothing before t1;
8. the engine's pieces on a real stream: the discrepancy estimates of a and a + 1 come from disjoint batches (parity),
   a full batch uses its own residual; alpha-match / alpha-cum query alphas equal the formulas recomputed by hand and
   the count of changed window weights is the count of query alphas that differ from the stored ones; the query fuser
   (view) is the fuser with those alphas: its log likelihoods are alpha log L_t, the fuser itself is unchanged, and its
   filter equals that of a fuser built from scratch with the same alphas (an independent route); the first segment (no
   history) has the alphas of kappa = 4 and the stream number of every finite kappa; alpha-opt's alpha is
   min(1, s_t^2 / (sigma_eps^2 + G tau^2)) recomputed; the -rob rules' tau^2 = max(pair, m2 - nu) recomputed, the
   bootstrap curves are refits of the mean curve plus noise from their own generator, and only the bootstrap rows
   depend on them; the pair estimate's clip count;
9. command line: rule labels read back, an unknown rule and a rule given twice are refused, --gate with a rule is
   refused, JSON version "v4.3 screen" with config v43 / alpha_rule only when a rule runs, the independent-stream
   sources run under an engine rule, the clip share in the stream line;
10. summarize_v43 on synthetic sweep files: oracle rules and oracle sources flagged, means and paired differences over
   the finite values with their counts, no NaN in the JSON, an --add folder with another stream configuration
   (particles, seeds) or a duplicate kappa row with other values stops the summary, an identical duplicate is accepted.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import math
import tempfile
import time
from pathlib import Path

import numpy as np
import scipy

from . import alpha_rules as AR
from . import quick_theta_screen as Q
from .multiregime import THG, make_stream, theta_star_interval, truth
from .test_theta_gate_v42 import _js, _main, _other_truth, _refused
from .theta_fuse_pf import coverage_alpha

S = Q.load_settings()
M = 32
CFG = dict(K=5, n_segments=16)
PINNED_WITH = ("2.4.6", "1.17.1")
PIN = dict(        # computed with the code before v4.3 (version field "v4.2 screen")
    grid_k04inf=("--seeds 3 --phase reset --particles 32 --K 5 --n_segments 16 --priors distance all flat "
                 "--grid kappa=0,4,inf", "6bc153eefa5da903a1c40707c87080e424a0d9bebef22b00a49833e624990f17"),
    grid_k04inf_steps=("--seeds 3 --phase reset --particles 16 --K 5 --n_segments 12 --steps "
                       "--grid kappa=0,4,inf,alpha-oracle",
                       "2e6846727ddb0a0de6c2f59a612cf43fb249e37f7fe007a97a72d5d7e079d1eb"))
# the numbers (_numbers) of the first round's rules, computed with the first round's code: stream A = _stream(), stream
# B = seed 3, K 5, 10 segments, partial_width 0.25, phase random
PIN43 = {
    "A:alpha-bias-oracle": "ef1acdb81f7302a90b82bc9446f818c7fa28c928366ac1f6edde988b6aeb1069",
    "A:alpha-bias-oracle-lin": "95996d9549d72dd955b878b20a1d4d4b7e279f27ca7df4a00ef93316f0d6bcf5",
    "A:alpha-bias-oracle-lin-s2": "45b78de0a75a26e5773733594c41ce9fe05ee893c347947ae302f949e20c378e",
    "A:alpha-pop": "4426ca725fbe07d7748497f999b83e307d2dab79967c55b510b2509abfa6053a",
    "A:alpha-pop-raw": "7266423b4807875f283ca6cbed2af9cd447ac8d4f0406b2867491223309923fd",
    "A:alpha-pop-exact": "cdd64713183b87009199a55a9b52e326697b61ff8ea0481eadd4777bfec6cb03",
    "A:alpha-pop-exact-s0": "8219265c7f79c811067d2d4df4e8ef0b0f34bda8254e5ac8adbe371a544d49ae",
    "A:alpha-match": "5f1465a7f50bd910c16efa09bf79832f812b4cc7cd5b7d7f0e52811082e04103",
    "A:alpha-cum": "94b53bad38d1bc41f5ced73eca44fda038d3617ae39b8bd38a7036273a651c4c",
    "A:alpha-pop-s0": "399aa4322d1637f0c6da9b13e2ea92f73e9f82861706068693b131cb779ea866",
    "A:alpha-match-s0": "67d09e8338cc0bd25e4fa41b3d72ed9824d28dd55fd9212e34c100b3c8db0b5b",
    "A:alpha-pop-oracle-tau": "add5e12a4d147647a710c10eb2b07b0e0d0b7b6935cd0cae485e73d71e6e58ad",
    "A:alpha-pop-oracle-tau-exact": "7e15a45799013d7778b331480f493329a56f7d97388c9ea49c67884a0b1783d2",
    "B:alpha-pop": "333e36534e4e19b69581d294d2711fd9eab1af1f2d01b7fac42b952a936cae4f",
    "B:alpha-pop-exact": "0c4097571bbd2aebaa11dc1854ac677e15e1e0c32e362e70e3395164587f1ce4",
    "B:alpha-match": "785591e05406225b8d313abb6b53cf559201e53d34659c34d22a3d8495880d37",
    "B:alpha-cum": "e2dcfc8bbe578da82c54768cc8cfc867fdd2644ce55b9a1fc44d63532c98f4c3",
    "B:alpha-bias-oracle": "467efd8dccd21842f5931c33f667607d033aceadcf9bec2bb3be955338522c5d"}
SRC = ["distance", "all", "flat"]
ORACLES = [r for r, d in AR.RULES.items() if d["oracle"]]
_ST = {}
_RUNS = {}


def _stream(seed=3, phase="reset", **kw):
    key = (seed, phase, tuple(sorted(kw.items())))
    if key not in _ST:
        _ST[key] = make_stream(seed, Q.make_cfg(dict(dict(CFG, **kw), phase_mode=phase)))
    return _ST[key]


def _run(st, rule, priors=SRC, seed=3):
    return Q.screen_stream(seed, st.cfg, False, M, 3, S, priors, stream=st, kappa=Q.kappa_value(rule))


def _base(rule):
    """The run of a rule on _stream() (cached)."""
    if rule not in _RUNS:
        _RUNS[rule] = _run(_stream(), rule)
    return _RUNS[rule]


def _run_sid(st, rule, sid_of):
    """_run with the stream number of the stream sid_of (another cfg.lam changes the configuration's text, which seeds
    the particle streams)."""
    orig = Q._sid
    Q._sid = lambda s, gate: orig(sid_of, gate)
    try:
        return _run(st, rule)
    finally:
        Q._sid = orig


def _np(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def _steps(r, keep=lambda t: True) -> list:
    out = []
    for q in r["steps"]:
        if keep(q["t"]):
            out.append([q["t"], q["n"], q["est_local"], q.get("lo_local"), q.get("hi_local")]
                       + [[q[p].get(x) for x in ("fired", "est", "lo", "hi", "k")] for p in SRC])
    return out


def _numbers(r) -> str:
    """Digest of a rule's numbers: stored alphas, query alphas (alpha_q) and every estimate and interval of SRC."""
    blob = dict(alpha_t=[float(a) for a in r["alpha_t"]], alpha_q=[list(x) for x in r.get("alpha_q", [])],
                steps=_steps(r))
    return hashlib.sha256(json.dumps(blob, default=_np).encode()).hexdigest()


def _json_digest(args: str) -> tuple:
    js = Path(tempfile.mkdtemp()) / "pin.json"
    _main(args.split() + ["--json", str(js)])
    d = json.loads(js.read_text(encoding="utf-8"))
    d.pop("argv")
    for r in d.get("grid", {}).get("runs", [d]):
        for s in r["streams"]:
            s.pop("seconds")
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest(), d


def _drive(st, rule, check=None, seed=3):
    """The engine of a rule driven by hand as the screen drives it: every segment added, check(eng, pf, ents, seg) on
    the segments with history (before the segment is closed), then closed.  Returns (engine, fuser, stream number)."""
    k = Q.kappa_value(rule)
    sid = Q._sid(st, False)
    pf = Q._fuser(seed, sid, S, M, False, k)
    eng = Q._engine(rule, st, pf, S, M, seed, sid)
    ents = []
    for seg in st.segments:
        s, e = seg["tau"], seg["tau"] + seg["len"] - 1
        eng.add_segment(s, e, ents)
        if ents and check is not None:
            check(eng, pf, np.asarray(ents, int), seg)
        pf.close_segment(s, e)
        eng.close_segment(s, e)
        ents.extend(range(s, e - S["m"] + 2))
    return eng, pf, sid


# ------------------------------------------------------------------------------------------------------------ tests
def test_pinned():
    got = {k: _json_digest(a)[0] for k, (a, _) in PIN.items()}
    streams = dict(A=_stream(), B=make_stream(3, Q.make_cfg(dict(K=5, n_segments=10, partial_width=0.25,
                                                                  phase_mode="random"))))
    got43 = {k: _numbers(_run(streams[k[0]], k[2:])) for k in PIN43}
    if (np.__version__, scipy.__version__) != PINNED_WITH:
        return f"SKIPPED the pinned digests (pinned with numpy {PINNED_WITH[0]}, scipy {PINNED_WITH[1]})"
    bad = [k for k in PIN if got[k] != PIN[k][1]]
    assert not bad, f"outputs without a rule changed: {bad}"
    bad = [k for k in PIN43 if got43[k] != PIN43[k]]
    assert not bad, f"numbers of the first round's rules changed: {bad}"
    return dict(pinned=len(PIN), pinned_rules=len(PIN43))


def _mse_closed(al, G, s2, sig2, b, P0):
    """Mean squared error of the tempered posterior mean, prior N(theta* + e0, 1 / P0) (calibrated), likelihood of scale
    s2 raised to alpha (precision lambda = alpha G / s2), estimate theta* + b + e, e ~ N(0, sig2 / G)."""
    lam = al * G / s2
    return (P0 + lam ** 2 * (b * b + sig2 / G)) / (P0 + lam) ** 2


def test_formula():
    assert AR.alpha_formula(37.0, 0.0) == 1.0 and AR.alpha_formula(0.0, 5.0) == 1.0
    assert AR.alpha_formula(4.0, 0.25) == 0.5 and AR.alpha_formula(10.0, -0.3) == 1.0
    assert AR.alpha_opt(50.0, 0.16, 0.04, 0.0) == 1.0 and AR.alpha_opt(50.0, 0.16, 0.04, -1.0) == 1.0
    assert AR.alpha_opt(50.0, 0.04, 0.04, 0.01) == AR.alpha_formula(50.0 / 0.04, 0.01)
    assert abs(AR.alpha_opt(50.0, 0.16, 0.04, 0.0025) - 0.16 / 0.165) < 1e-15
    # closed form: with s^2 = sigma^2 the minimum over alpha is 1 / (1 + J b^2) (J = G / sigma^2); with s^2 != sigma^2
    # it is alpha_opt, for every prior precision; the old formula with J on s^2 is not the minimum then
    al = np.linspace(1e-4, 1.0, 200001)
    for G, sig2, s2, b in ((2.0, 0.04, 0.04, 0.1), (16.0, 0.04, 0.04, 0.03), (0.12, 0.04, 0.04, 0.5),
                           (3.2, 0.04, 0.04, 0.0), (2.0, 0.04, 0.16, 0.1), (16.0, 0.04, 0.09, 0.03),
                           (0.12, 0.04, 0.5, 0.5), (3.2, 0.04, 0.16, 0.0), (8.0, 0.04, 0.2, 0.08)):
        for P0 in (0.5, 10.0, 300.0):
            got = al[np.argmin(_mse_closed(al, G, s2, sig2, b, P0))]
            want = AR.alpha_opt(G, s2, sig2, b * b)
            assert abs(got - want) < 2e-5, (G, s2, b, P0, got, want)
            if s2 == sig2:
                assert abs(want - AR.alpha_formula(G / sig2, b * b)) < 1e-12
    # simulation of the linear model: theta* = 0, n = 20 inputs on [0.05, 0.5], delta = b g (bias b), noise sd 0.2,
    # prior mean e0 ~ N(0, 1 / P0); the posterior mean of the tempered likelihood of scale s^2 for every alpha of a grid
    rng = np.random.default_rng(11)
    x = np.linspace(0.05, 0.5, 20)
    g = AR.gsim(x, 1.3)
    G = float(g @ g)
    sim, n_worse = {}, 0
    for s2, b, P0 in ((0.16, 0.05, 100.0), (0.09, 0.08, 20.0), (0.04, 0.05, 100.0), (0.16, 0.0, 50.0),
                      (0.25, 0.03, 50.0)):
        n = 40000
        e0 = rng.standard_normal(n) / math.sqrt(P0)
        y = b * g[None, :] + 0.2 * rng.standard_normal((n, len(x)))
        th_ls = (y @ g) / G
        grid = np.linspace(0.005, 1.0, 200)
        lam = grid[:, None] * G / s2
        mse = (((P0 * e0[None, :] + lam * th_ls[None, :]) / (P0 + lam)) ** 2).mean(1)
        cf = _mse_closed(grid, G, s2, 0.04, b, P0)
        assert np.max(np.abs(mse / cf - 1.0)) < 0.03, (s2, b, P0)
        want = AR.alpha_opt(G, s2, 0.04, b * b)
        i_opt = int(np.argmin(np.abs(grid - want)))
        assert mse[i_opt] <= mse.min() * 1.005, (s2, b, P0)
        old = AR.alpha_formula(G / s2, b * b)             # 1 / (1 + J b^2) with J on the likelihood's scale s^2
        i_old = int(np.argmin(np.abs(grid - old)))
        if cf[i_old] > cf[i_opt] * 1.02:                  # clearly worse in closed form: also in the simulation
            assert mse[i_old] > mse[i_opt], (s2, b, P0)
            n_worse += 1
        sim[f"s2={s2},b={b}"] = dict(alpha_opt=round(want, 3), alpha_old=round(old, 3),
                                     mse_ratio_old=round(float(mse[i_old] / mse[i_opt]), 3))
    assert n_worse >= 2, sim
    # linearised bias = Gauss-Newton step of the least-squares fit on I; re-projected: orthogonal on [0, 1]
    th = 1.3
    d = 0.4 * AR.XQ * np.cos(4.0 * AR.XQ) - 0.2 * AR.XQ
    g = AR.gsim(AR.XQ, th)
    for m in (3, 6, 12, 1, 15):
        inI = AR.mask_in(m)
        dd = d - (d @ g) / (g @ g) * g                        # the re-projected discrepancy
        step = np.linalg.lstsq(g[inI, None], dd[inI], rcond=None)[0][0]
        assert abs(AR.lin_bias(g, d, inI) - step) < 1e-12, m
    assert abs(AR.lin_bias(g, d, AR.mask_in(15))) < 1e-12
    # pooled bias with J_I proportional to <g, g>_I: intervals covering [0, 1] cancel
    b1, b2 = AR.lin_bias(g, d, AR.mask_in(3)), AR.lin_bias(g, d, AR.mask_in(12))
    J1, J2 = float(g[AR.mask_in(3)] @ g[AR.mask_in(3)]), float(g[AR.mask_in(12)] @ g[AR.mask_in(12)])
    assert abs(J1 * b1 + J2 * b2) / (J1 + J2) < 1e-12 and abs(b1) > 1e-3 and abs(b2) > 1e-3
    for m, want in ((1, 1 / 256), (3, 1 / 16), (7, 81 / 256), (15, 1.0), (5, 1 / 16)):
        assert AR.fallback_alpha(m) == want, m
    assert [AR.mask_label(m) for m in (3, 6, 12, 15, 5, 1)] == \
        ["[0,0.5]", "[0.25,0.75]", "[0.5,1]", "[0,1]", "q0+q2", "[0,0.25]"]
    # batch_s2 = the stored s_t^2 of the fuser
    st = _stream()
    pf = Q._fuser(3, Q._sid(st, False), S, M, False, Q.kappa_value("alpha-pop"))
    for b in st.batches:
        pf.add_batch(b["x"], b["y"], alpha=1.0)
    assert all(AR.batch_s2(pf, b["x"], b["y"]) == pf.data[t][2] for t, b in enumerate(st.batches))
    # alpha-bias-oracle-lin-s2: the same bias with J on the fuser's batch scale s_t^2 >= 0.2^2; alpha-opt-oracle:
    # alpha-bias-oracle's bias, min(1, s_t^2 / (0.2^2 + G b^2)), at least alpha-bias-oracle's weight
    pf = Q._fuser(3, Q._sid(st, False), S, M, False, Q.kappa_value("alpha-bias-oracle-lin-s2"))
    l1, l2 = AR.bias_oracle_alphas(st, True), AR.bias_oracle_alphas(st, True, pf)
    part = np.isfinite(l1["b"])
    s2 = np.array([AR.batch_s2(pf, b["x"], b["y"]) for b in st.batches])
    assert np.array_equal(l1["b"][part], l2["b"][part]) and np.allclose(l2["J"][part] * s2[part], l1["J"][part] * 0.04)
    assert np.all(l2["alpha"] >= l1["alpha"]) and np.array_equal(Q.given_alphas(st, Q.kappa_value(
        "alpha-bias-oracle-lin-s2"), pf), l2["alpha"])
    e1, eo = AR.bias_oracle_alphas(st, False), AR.bias_oracle_alphas(st, False, pf, form="opt")
    assert np.array_equal(e1["b"][part], eo["b"][part]) and np.all(eo["alpha"] >= e1["alpha"])
    Gt = eo["J"] * s2
    want = np.where(part, np.minimum(1.0, s2 / (0.04 + Gt * np.nan_to_num(eo["b"]) ** 2)), 1.0)
    assert np.allclose(eo["alpha"], want, rtol=1e-12, atol=0.0)
    assert np.array_equal(Q.given_alphas(st, Q.kappa_value("alpha-opt-oracle"), pf), eo["alpha"])
    # the oracle-lin bias against the exact projection bias for a small discrepancy (lam 0.1): same size
    st = _stream(lam=0.1)
    ex, li = AR.bias_oracle_alphas(st, False), AR.bias_oracle_alphas(st, True)
    ok = np.isfinite(ex["b"]) & (ex["b"] > 0.01)
    assert ok.sum() > 10
    rel = np.abs(np.abs(li["b"][ok]) - ex["b"][ok]) / ex["b"][ok]
    assert np.median(rel) < 0.1, float(np.median(rel))
    # the exact rules' bias: argmin over THG of the SSE on the mask's points of XQ (alpha-pop-exact-fine: of XF), minus
    # the same on [0, 1] (brute force with the plain SSE; rows added in two steps, as when segments close); 0 for
    # simulator curves on the grid
    nz = 0
    for X, QXg in ((AR.XQ, AR.QX), (AR.XF, AR.QF)):
        eng = AR.AlphaEngine.__new__(AR.AlphaEngine)
        eng.X, eng.QXg, eng._YQ = X, QXg, None
        eng.frows, eng._thI, eng.frows_b, eng._thI_b = [AR.ysim(X, th0) for th0 in (0.7, 1.3, 2.25)], {}, [], {}
        rng = np.random.default_rng(5)
        first = {m: eng.exact_bias(m) for m in (1, 3, 6, 12, 8, 5)}
        for _ in range(5):
            eng.frows.append(AR.ysim(X, rng.uniform(0.3, 2.7)) + 0.3 * X * np.cos(rng.uniform(2.0, 9.0) * X))
        for m in (1, 3, 6, 12, 8, 5):
            b = eng.exact_bias(m)
            assert np.all(first[m] == 0.0) and np.array_equal(b[:3], first[m]), m
            inI = AR.mask_in(m, QXg)
            for i, f in enumerate(eng.frows):
                want = AR.theta_interval(f, X, inI) - AR.theta_interval(f, X, np.ones(len(X), bool))
                assert abs(b[i] - want) < 1e-12, (m, i)
            nz += int(np.sum(np.abs(b[3:]) > 0.005))
    assert nz > 20
    return dict(lin_vs_exact_median_rel=round(float(np.median(rel)), 3), exact_rows_nonzero=nz, simulation=sim)


def test_quadrature():
    """Regression case of the exact projection's quadrature (module text, "Quadrature")."""
    st = make_stream(3, Q.make_cfg(dict(K=5, n_segments=5, phase_mode="reset")))
    b = st.batches[31]
    th, lam = float(b["th"]), float(st.cfg.lam)
    out = {}
    for name, X in (("XQ", AR.XQ), ("XF", AR.XF), ("fine2000", (np.arange(8000) + 0.5) / 8000)):
        inI = X >= 0.75
        out[name] = round(AR.theta_interval(truth(X, b["phi"], th, lam), X, inI) - th, 3)
    out["theta_star_interval"] = round(theta_star_interval(b["phi"], th, lam, 0.75, 1.0) - th, 3)
    assert out["XQ"] == 1.4 and out["XF"] == out["fine2000"] == out["theta_star_interval"] == -0.043, out
    return out


def test_lam0():
    st = _stream(lam=0.0)
    out = {}
    for rule in AR.ONLINE:
        r = _run(st, rule)
        part = np.array([AR.quarter_mask(b["x"]) != AR.FULL for b in st.batches])
        fb = np.array([r["alpha_t"][t] == AR.fallback_alpha(AR.quarter_mask(b["x"])) and part[t]
                       for t, b in enumerate(st.batches)])
        a = r["alpha_t"][part & ~fb]
        q = np.array([x[2] for x in r.get("alpha_q", [])]) if r.get("alpha_q") else np.ones(1)
        out[rule] = dict(min=round(float(a.min()), 3), mean=round(float(a.mean()), 3), fallback=r["alpha"]["fallback"],
                         **(dict(query_min=round(float(q.min()), 3)) if r.get("alpha_q") else {}))
        if rule == "alpha-pop-raw":                    # the raw second moment holds the curves' estimation noise
            assert a.mean() < 0.9, out[rule]
        elif AR.RULES[rule]["est"] == "rob-exact":     # max(pair, m2 - nu): the larger of two noisy estimates
            assert a.mean() > 0.85 and np.median(a) > 0.9, out[rule]
        else:
            assert a.mean() > 0.95 and np.median(a) > 0.99 and a.min() > 0.4 and q.min() > 0.4, out[rule]
    for rule in ORACLES:
        assert np.all(_run(st, rule)["alpha_t"] == 1.0), rule
    return out


def test_flags():
    assert set(ORACLES) == {
        "alpha-bias-oracle", "alpha-bias-oracle-lin", "alpha-bias-oracle-lin-s2", "alpha-pop-oracle-tau",
        "alpha-pop-oracle-tau-exact", "alpha-opt-oracle", "alpha-opt-oracle-tau"}
    assert set(AR.ONLINE) == {"alpha-pop", "alpha-pop-raw", "alpha-match", "alpha-cum", "alpha-pop-s0",
                              "alpha-match-s0", "alpha-pop-exact", "alpha-pop-exact-s0", "alpha-opt",
                              "alpha-opt-exact", "alpha-opt-exact-rob", "alpha-pop-exact-rob", "alpha-pop-exact-fine"}
    for r in AR.RULES:
        assert Q.kappa_oracle(Q.kappa_value(r)) == AR.RULES[r]["oracle"]
        dep = AR.depends(r)
        assert bool(dep & {"truth_t", "truth_all"}) == AR.RULES[r]["oracle"], r
        assert ("y_t" in dep) == (AR.RULES[r].get("scale") == "fuser" or AR.RULES[r].get("form") == "opt"
                                  or (AR.RULES[r]["kind"] != "bias" and AR.RULES[r].get("scale") != "sigma")), r
        assert ("window" in dep) == (AR.RULES[r]["kind"] in ("match", "cum")), r
    assert Q.kappa_oracle(Q.kappa_value("alpha-oracle")) and not Q.kappa_oracle(Q.kappa_value("4"))
    js = Path(tempfile.mkdtemp()) / "g.json"
    out = _main(["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "12", "--priors",
                 "distance", "--grid", "kappa=4,alpha-pop,alpha-bias-oracle,alpha-match,alpha-pop-oracle-tau,"
                 "alpha-opt-oracle,alpha-opt", "--json", str(js)])
    heads = [ln for ln in out.splitlines() if ln.startswith("=== kappa")]
    assert heads[:7] == ["=== kappa = 4", "=== kappa = alpha-pop", "=== kappa = alpha-bias-oracle [ORACLE]",
                         "=== kappa = alpha-match", "=== kappa = alpha-pop-oracle-tau [ORACLE]",
                         "=== kappa = alpha-opt-oracle [ORACLE]", "=== kappa = alpha-opt"], heads
    flags = [False, False, True, False, True, True, False]
    lines = [ln for ln in out.splitlines() if ln.startswith("seed=3")]
    assert ["ORACLE alphas" in ln for ln in lines] == flags
    d = json.loads(js.read_text(encoding="utf-8"))
    assert d["grid"]["oracle"] == flags and d["version"] == "v4.3 screen"
    runs = d["grid"]["runs"]
    assert [r["config"].get("alpha_rule") for r in runs] == [None, "alpha-pop", "alpha-bias-oracle", "alpha-match",
                                                             "alpha-pop-oracle-tau", "alpha-opt-oracle", "alpha-opt"]
    assert [r["streams"][0]["alpha"].get("oracle") for r in runs] == [None, False, True, False, True, True, False]
    rows = [ln for ln in out.splitlines() if ln.lstrip().startswith(("alpha-", "4 "))]
    assert any("alpha-bias-oracle [ORACLE]" in ln for ln in rows) and not any("alpha-pop [ORACLE]" in ln for ln in rows)
    assert any("alpha-opt-oracle [ORACLE]" in ln for ln in rows) and not any("alpha-opt [ORACLE]" in ln for ln in rows)
    assert Q.ORACLE_NOTE43 in out and Q.ORACLE_NOTE not in out and Q.ORACLE_HDR43 in out
    return dict(rows=len(rows))


def _perturbed() -> dict:
    """The isolation perturbations of _stream(): name -> (stream, stream number source)."""
    st = _stream()
    out = dict(truth=(_other_truth(st), None))
    sp = copy.deepcopy(st)
    sp.cfg = dataclasses.replace(st.cfg, lam=0.5)           # the data stay; only the label of the discrepancy strength
    out["lam"] = (sp, st)
    sp = copy.deepcopy(st)
    for b in sp.batches:                         # every partial batch labelled [0, 1], every full one [0, 0.5]
        b["lo"], b["hi"] = (0.0, 0.5) if (float(b["lo"]), float(b["hi"])) == (0.0, 1.0) else (0.0, 1.0)
    out["lohi"] = (sp, None)
    sp = copy.deepcopy(st)
    for s in sp.segments:
        s["revisit"], s["struct_hit"] = not s["revisit"], not s.get("struct_hit", False)
        s["pred_type"], s["prev_reg"] = "other", -7
    out["segflags"] = (sp, None)
    sp = copy.deepcopy(st)
    sp.regimes = list(reversed(sp.regimes))
    sp.structured = ~np.asarray(sp.structured, bool)
    sp.successor = np.roll(np.asarray(sp.successor), 1)
    sp.regime_dist = np.asarray(sp.regime_dist) + 1.0
    out["regimes"] = (sp, None)
    return out


def test_isolation():
    changed = {}
    for name, (sp, sid_of) in _perturbed().items():
        for rule in AR.RULES:
            a = _base(rule)
            b = _run_sid(sp, rule, sid_of) if sid_of is not None else _run(sp, rule)
            dep = AR.depends(rule)
            if not AR.RULES[rule]["oracle"]:
                assert _numbers(a) == _numbers(b), (name, rule)
                continue
            want = bool(("truth_t" in dep and name in ("truth", "lam", "lohi"))
                        or ("truth_all" in dep and name in ("truth", "lam")))
            got = not np.array_equal(a["alpha_t"], b["alpha_t"])
            assert got == want, (name, rule, got)
            if not want:
                assert _numbers(a) == _numbers(b), (name, rule)
            else:
                changed[name] = changed.get(name, 0) + 1
    return dict(online=len(AR.ONLINE), oracle_changed=changed)


def _first_part(r, lo, hi):
    return [x for x in r.get("alpha_q", []) if lo <= x[0] < hi]


def _pick_t1(st, rule, a):
    """A batch t1 for the one-batch check of a rule: in a segment with history, at position 1 or 2 (queries n <= 3 read
    it), missing a quarter, with an earlier batch of the window missing a quarter and a later one in the segment; the
    rule's stored alpha of t1 below 1 where it reads y_t (else its change cannot show), a later stored alpha of the
    segment below 1 for the -s0 rules, and a query alpha of an earlier window batch at a query >= t1 for
    alpha-match / alpha-cum."""
    dep = AR.depends(rule)
    masks = [AR.quarter_mask(b["x"]) for b in st.batches]
    for seg in st.segments[3:]:
        tau, end = seg["tau"], seg["tau"] + seg["len"] - 1
        for t1 in (tau + 1, tau + 2):
            if t1 + 1 > end or masks[t1] == AR.FULL or masks[t1 - 1] == AR.FULL:
                continue
            if "y_t" in dep and not a["alpha_t"][t1] < 1.0:
                continue
            if "current" in dep and "y_t" not in dep and not np.any(a["alpha_t"][t1 + 1:end + 1] < 1.0):
                continue
            if "window" in dep and not any(x[4] and x[1] < t1 for x in _first_part(a, t1, tau + 3)):
                continue
            return t1, end
    raise AssertionError(f"no batch for the one-batch check of {rule}")


def test_causality():
    st = _stream()
    seg = st.segments[9]
    t0 = seg["tau"] + 1                                  # queries n = 1, 2 of this segment read batches <= t0
    later_y, later_x = copy.deepcopy(st), copy.deepcopy(st)
    for t in range(t0 + 1, len(st.batches)):
        b = later_y.batches[t]
        b["y"] = np.asarray(b["y"]) + 0.4 * np.sin(9.0 * np.asarray(b["x"]) + t)
        later_x.batches[t]["x"] = 1.0 - np.asarray(later_x.batches[t]["x"])      # other inputs (and quarters)
    n_q, one = 0, {}
    for rule in AR.RULES:
        a = _base(rule)
        for sp, what in ((later_y, "y"), (later_x, "x")):
            b = _run(sp, rule)
            assert np.array_equal(a["alpha_t"][:t0 + 1], b["alpha_t"][:t0 + 1]), (rule, what)
            assert _js(_first_part(a, 0, t0 + 1)) == _js(_first_part(b, 0, t0 + 1)), (rule, what)
            sa, sb = _steps(a, lambda t: t <= t0), _steps(b, lambda t: t <= t0)
            assert len(sa) == len(sb) > 0 and _js(sa) == _js(sb), (rule, what)
            assert _js(_steps(a, lambda t: t > t0)) != _js(_steps(b, lambda t: t > t0)), (rule, what)
            n_q += len(sa)
        # the responses of one batch t1: what changes is what depends() lists
        dep = AR.depends(rule)
        t1, end = _pick_t1(st, rule, a)
        sp = copy.deepcopy(st)
        sp.batches[t1]["y"] = np.asarray(sp.batches[t1]["y"]) + 1.0
        b = _run(sp, rule)
        assert np.array_equal(a["alpha_t"][:t1], b["alpha_t"][:t1]), rule
        assert _js(_first_part(a, 0, t1)) == _js(_first_part(b, 0, t1)), rule
        assert _js(_steps(a, lambda t: t < t1)) == _js(_steps(b, lambda t: t < t1)), rule
        assert (a["alpha_t"][t1] != b["alpha_t"][t1]) == ("y_t" in dep), (rule, t1)
        if "current" in dep and "y_t" not in dep:          # -s0: theta_cur of the later batches reads y_t1
            assert not np.array_equal(a["alpha_t"][t1 + 1:end + 1], b["alpha_t"][t1 + 1:end + 1]), rule
        if "current" not in dep and "y_t" not in dep:      # alpha-bias-oracle(-lin): the truth and x only
            assert np.array_equal(a["alpha_t"], b["alpha_t"]), rule
        if "window" in dep:                                # retrospective: an earlier window batch at a query >= t1
            qa = {(x[0], x[1]): x[2] for x in _first_part(a, t1, len(st.batches)) if x[1] < t1}
            qb = {(x[0], x[1]): x[2] for x in _first_part(b, t1, len(st.batches)) if x[1] < t1}
            assert qa.keys() == qb.keys() and any(qa[k] != qb[k] for k in qa), rule
        one[rule] = t1
    return dict(t0=t0, queries_checked=n_q, one_batch=len(one))


def test_engine():
    st = _stream()
    eng, pf, sid = _drive(st, "alpha-pop")
    # parity: perturbing the mean curves of the odd positions of a closed segment changes only the odd positions' rows
    n_rows = 0
    for s0 in st.segments[2:8]:
        s, e = s0["tau"], s0["tau"] + s0["len"] - 1
        e1 = AR.AlphaEngine("alpha-pop", st, pf, S, M, 3, sid, *_states(st))
        e2 = AR.AlphaEngine("alpha-pop", st, pf, S, M, 3, sid, *_states(st))
        e2.muq[s + 1:e + 1:2] += 0.7
        e1.close_segment(s, e)
        e2.close_segment(s, e)
        assert e1.row_batch == e2.row_batch
        for i, bt in enumerate(e1.row_batch):
            assert np.array_equal(e1.rows[i], e2.rows[i]) == ((bt - s) % 2 == 0), bt
            if e1.row_own[i]:                       # a full batch: its own residual
                thh = float(pf.smo[bt][1] @ pf.smo[bt][0])
                assert np.array_equal(e1.rows[i], e1.muq[bt] - AR.ysim(AR.XQ, thh))
        for i, j in e1.pairs:
            assert e1.row_batch[j] == e1.row_batch[i] + 1
        n_rows += len(e1.rows)
    assert n_rows >= 20
    # alpha-match / alpha-cum: the query alphas of every window (n = 1..3) by hand; the view of one of them
    cnt = dict(match=0, cum=0, view=0, opt=0, rob=0)

    def check_match(eng, pf, ents, seg):
        tau = seg["tau"]
        k = min(5, len(ents))
        g = dict(pos=np.arange(len(ents))[-k:], w=np.linspace(1.0, 2.0, k) / np.linspace(1.0, 2.0, k).sum())
        for t in range(tau, tau + min(3, seg["len"])):
            qa = eng.query_alphas(tau, t, ents, g) or {}
            for x in range(tau, t + 1):
                if eng.masks[x] == AR.FULL:
                    assert x not in qa
                    continue
                num = den = 0.0
                for a_, q in zip(ents[g["pos"]], g["w"]):
                    i = eng.row_of.get(int(a_) + x - tau)
                    j = eng.partner.get(i) if i is not None else None
                    if j is not None:
                        num += q * eng.u[x][i] * eng.u[x][j]
                        den += q
                if den > 0:
                    assert qa[x] == 1.0 / (1.0 + eng.J[x] * max(num / den, 0.0))
                    cnt["match"] += 1
                else:
                    assert x not in qa
            if len(qa) >= 2 and not cnt["view"]:
                _check_view(st, eng, pf, qa, tau, t)
                cnt["view"] += 1

    def check_cum(eng, pf, ents, seg):
        tau = seg["tau"]
        for t in range(tau, tau + min(3, seg["len"])):
            qc = eng.query_alphas(tau, t, ents, None) or {}
            P = [x for x in range(tau, t + 1) if eng.masks[x] != AR.FULL]
            if not P:
                assert not qc
                continue
            Js = np.array([eng.J[x] for x in P])
            U = sum(j * eng.u[x] for j, x in zip(Js, P)) / Js.sum()
            want = 1.0 / (1.0 + Js.sum() * max(float(np.mean(U[eng._pi] * U[eng._pj])), 0.0))
            assert sorted(qc) == P and all(qc[x] == want for x in P)
            cnt["cum"] += len(P)

    def check_opt(eng, pf, ents, seg):      # alpha-opt: min(1, s_t^2 / (sigma_eps^2 + G tau^2)) by hand
        for t in range(seg["tau"], seg["tau"] + seg["len"]):
            if eng.masks[t] == AR.FULL or eng.fallback[t]:
                continue
            x, y = st.batches[t]["x"], st.batches[t]["y"]
            gx = AR.gsim(x, eng.theta_cur[t])
            u = AR.lin_bias(AR.gsim(AR.XQ, eng.theta_cur[t]), eng._arrays(), AR.mask_in(eng.masks[t]))
            tau2 = float(np.mean(u[eng._pi] * u[eng._pj]))
            s2 = AR.batch_s2(pf, x, y)
            assert eng.alpha[t] == min(1.0, s2 / (pf.s2 + float(gx @ gx) * max(tau2, 0.0))) and eng.tau2[t] == tau2
            assert eng.alpha[t] >= 1.0 / (1.0 + float(gx @ gx) / s2 * max(tau2, 0.0))
            cnt["opt"] += 1

    def check_rob(eng, pf, ents, seg):      # -rob: tau^2 = max(pair, m2 - nu) by hand
        for t in range(seg["tau"], seg["tau"] + seg["len"]):
            if eng.masks[t] == AR.FULL or eng.fallback[t]:
                continue
            u, ub = eng.exact_bias(eng.masks[t]), eng.exact_bias(eng.masks[t], boot=True)
            pair = float(np.mean(u[eng._pi] * u[eng._pj]))
            m2c = float(np.mean(u * u)) - float(np.mean((ub - u) ** 2))
            assert eng.tau2_pair[t] == pair and eng.m2c[t] == m2c and eng.tau2[t] == max(pair, m2c)
            assert eng.alpha[t] == AR.alpha_formula(eng.J[t], max(pair, m2c))
            cnt["rob"] += 1

    _drive(st, "alpha-match", check_match)
    e_cum, _, _ = _drive(st, "alpha-cum", check_cum)
    _drive(st, "alpha-opt", check_opt)
    e_rob, pf_rob, sid_rob = _drive(st, "alpha-pop-exact-rob", check_rob)
    assert cnt["match"] >= 20 and cnt["cum"] >= 20 and cnt["view"] == 1 and cnt["opt"] >= 20 and cnt["rob"] >= 20, cnt
    # the count of changed window weights: query alphas that differ from the stored ones (of the overridden ones)
    sq = e_cum.stats()["query"]
    ch = sum(1 for r in e_cum.qrec if r[2] != r[3])
    assert sq["changed"] == ch <= sq["overridden"] == sum(1 for r in e_cum.qrec if r[4])
    assert sq["pairs"] == len(e_cum.qrec) and sq["share_changed"] == ch / len(e_cum.qrec)
    # the bootstrap curves: a refit of the mean curve at the batch's inputs plus noise from (seed, sid, T_BOOT, b); the
    # bootstrap rows depend on them only
    W, MB, fp = _states(st)
    for bt in (0, 17, len(st.batches) - 1):
        x = np.asarray(st.batches[bt]["x"], float)
        ysx, gx = fp.design(x)
        z = np.random.default_rng([3, sid_rob, AR.T_BOOT, bt]).standard_normal(len(x))
        w, m = fp.fit(x, W[bt] @ ysx + MB[bt] @ gx + 0.2 * z)
        YS, G = fp.design(AR.XQ)
        assert np.allclose(e_rob.muq_b[bt], w @ YS + (w @ m) @ G, rtol=0, atol=1e-12)
    s0 = st.segments[4]
    s, e = s0["tau"], s0["tau"] + s0["len"] - 1
    e1 = AR.AlphaEngine("alpha-pop-exact-rob", st, pf_rob, S, M, 3, sid_rob, W, MB, fp)
    e2 = AR.AlphaEngine("alpha-pop-exact-rob", st, pf_rob, S, M, 3, sid_rob, W, MB, fp)
    e2.muq_b[s:e + 1] += 0.5
    e1.close_segment(s, e)
    e2.close_segment(s, e)
    assert all(np.array_equal(p, q) for p, q in zip(e1.frows, e2.frows))
    assert not any(np.array_equal(p, q) for p, q in zip(e1.frows_b, e2.frows_b)) and len(e1.frows_b) == len(e1.frows)
    st_ = e_rob.stats()
    assert st_["clip"]["n"] == int(np.isfinite(e_rob.tau2_pair).sum()) and \
        st_["clip"]["neg"] == int((e_rob.tau2_pair[np.isfinite(e_rob.tau2_pair)] < 0).sum())
    # the first segment (no history) has kappa = 4's alphas; the stream number is the finite kappa's
    r4, rp = Q.screen_stream(3, st.cfg, False, M, 3, S, SRC, stream=st, kappa=4.0), _run(st, "alpha-pop")
    n1 = st.segments[0]["len"]
    a4 = np.array([coverage_alpha(st.batches[x]["x"], 4.0) for x in range(n1)])
    assert np.array_equal(rp["alpha_t"][:n1], a4) and np.any(a4 < 1.0) and r4["sid"] == rp["sid"]
    return dict(rows=n_rows, clip_rob=st_["clip"], **cnt)


def _check_view(st, eng, pf, qa, tau, t):
    """The query fuser: alpha log L_t on the window, the fuser itself unchanged, and the filter of a fuser built from
    scratch with the stored alphas and the query's ones (an independent route)."""
    stored = dict(pf.alpha)
    v = eng.view(qa)
    assert pf.alpha == stored and v.data is pf.data
    thp = np.linspace(0.05, 2.95, 57)
    for x in range(tau, t + 1):
        xx, yy, s2 = pf.data[x]
        r = yy[None, :] - (np.sin(5.0 * thp[:, None] * xx[None, :]) + 5.0 * xx[None, :])
        base = -0.5 * (r * r).sum(1) / s2
        a = qa.get(x, pf.alpha_of(x))
        assert np.array_equal(v.loglik(x, thp), base if a == 1.0 else a * base)
    fresh = Q._fuser(3, eng.sid, S, M, False, Q.kappa_value("alpha-match"))
    for x in range(len(pf.data)):
        fresh.add_batch(st.batches[x]["x"], st.batches[x]["y"], alpha=qa.get(x, eng.alpha[x]))
    th0 = np.random.default_rng(5).uniform(0.0, 3.0, M)
    f1 = v.filter_from(th0, tau, t, np.random.default_rng([3, t]))
    f2 = fresh.filter_from(th0, tau, t, np.random.default_rng([3, t]))
    assert np.array_equal(f1[0], f2[0]) and np.array_equal(f1[1], f2[1])
    f0 = pf.filter_from(th0, tau, t, np.random.default_rng([3, t]))
    assert not np.array_equal(f0[1], f1[1])           # the query alphas matter


def _states(st):
    _, fp, W, MB = Q.fingerprints_and_states(st.batches, Q.FPConfig())
    return W, MB, fp


def test_cli():
    for r in AR.RULES:
        assert Q.kappa_label(Q.kappa_value(r)) == r and Q.kappa_rule(Q.kappa_value(r)) == r
    base = ["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "12", "--priors",
            "distance"]
    _refused(base + ["--kappa", "alpha-foo"], "alpha-pop")
    _refused(base + ["--grid", "kappa=alpha-pop,4,alpha-pop"], "more than once")
    _refused(base + ["--kappa", "alpha-cum", "--gate", "on"], "--kappa replaces --gate")
    js = Path(tempfile.mkdtemp()) / "k.json"
    out = _main(base + ["--kappa", "alpha-cum", "--json", str(js)])
    d = json.loads(js.read_text(encoding="utf-8"))
    assert d["version"] == "v4.3 screen" and d["config"]["v43"] and d["config"]["alpha_rule"] == "alpha-cum"
    assert "query filters" in out and "by type" in out and "of window weights changed" in out
    assert "pair estimate < 0 (clipped)" in out
    A = d["streams"][0]["alpha"]
    assert A["rule"] == "alpha-cum" and not A["oracle"] and "query" in A and "partial" in A and "by_type" in A
    assert "clip" in A and A["query"]["changed"] <= A["query"]["overridden"]
    assert "alpha_t" not in d["streams"][0] and "alpha_q" not in d["streams"][0]
    _, d4 = _json_digest(" ".join(base + ["--kappa", "4"]))
    assert d4["version"] == "v4.2 screen" and "v43" not in d4["config"] and "alpha_rule" not in d4["config"]
    # independent-stream sources under an engine rule: the independent stream's alphas from its own history
    st = _stream()
    r = _run(st, "alpha-pop", priors=["distance", "ind-all"])
    ind = Q.independent_history(3, st.cfg, False, M, S, Q.kappa_value("alpha-pop"))
    al = np.array([ind.pf.alpha_of(x) for x in range(len(ind.pf.data))])
    assert len(r["steps"]) > 0 and np.all(al > 0.0) and np.any(al < 1.0)
    return dict(ind_alpha_mean=round(float(al.mean()), 3))


def _sweep_file(path: Path, labs, conf=None, vals=None, src=("distance", "oracle-k")) -> None:
    """A synthetic sweep file of summarize_v43 (the fields it reads): one run per kappa label, per-seed MAE
    vals[lab]."""
    conf = dict(dict(seeds=[1, 2, 3], phases=["reset"], cfg={"design": "H"}, design="H", particles=16, horizon=3),
                **(conf or {}))
    runs = []
    for lab in labs:
        seeds = {}
        for i, s in enumerate(conf["seeds"]):
            v = (vals or {}).get(lab, [0.1 + 0.01 * i + 0.001 * len(lab)] * 3)[i]
            pri = {p: dict(mae_all=v, cov90=0.9, width=0.3) for p in src}
            seeds[str(s)] = {vis: dict(priors=pri) for vis in ("all", "first", "rev")}
        runs.append(dict(config=dict(conf, kappa=lab, oracle_gate=AR.RULES.get(lab, {}).get("oracle", False),
                                     priors=list(src)),
                         settings=dict(tuned="t.json", q=0.05), seeds=seeds,
                         streams=[dict(seed=s, alpha=dict(mean_partial=0.5, zero_partial=0.0)) for s in conf["seeds"]]))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(argv=[], grid=dict(runs=runs))), encoding="utf-8")


def _no_nan(s: str):
    def bad(c):
        raise ValueError(c)
    return json.loads(s, parse_constant=bad)


def test_summarize():
    import contextlib
    import io

    from . import summarize_v43 as SV
    root = Path(tempfile.mkdtemp())
    (root / "a").mkdir()
    (root / "a" / "jobs.txt").write_text("c1|\n", encoding="utf-8")
    _sweep_file(root / "a" / "c1.json", ["4", "alpha-pop", "alpha-bias-oracle"],
                vals={"alpha-pop": [0.12, None, 0.13]})
    _sweep_file(root / "b" / "c1.json", ["4", "alpha-opt"])                       # same configuration, same kappa 4
    _sweep_file(root / "c" / "c1.json", ["4"], vals={"4": [0.1, 0.2, 0.3]})      # kappa 4 with other values
    _sweep_file(root / "d" / "c1.json", ["alpha-opt"], conf=dict(particles=32))  # another stream configuration
    _sweep_file(root / "e" / "c1.json", ["alpha-opt"], conf=dict(seeds=[1, 2, 4]))

    def run(*args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            SV.main([str(root / "a")] + list(args) + ["--out", str(root)])
        return buf.getvalue()

    out = run("--add", str(root / "b"))
    rows = {}
    for ln in out.splitlines():                  # the first table's rows (the alpha table repeats the labels)
        if ln.startswith("  ") and ln.split()[0] in ("4", "alpha-pop", "alpha-bias-oracle", "alpha-opt"):
            rows.setdefault(ln.split()[0], ln)
    assert len(rows) == 4 and "[ORACLE]" in rows["alpha-bias-oracle"] and "[ORACLE]" not in rows["alpha-pop"]
    assert "(n=2/2/2/3/3)" in rows["alpha-pop"] and "(n=2)" in rows["alpha-pop"] and "identical to" in out
    js = _no_nan((root / "summary.json").read_text(encoding="utf-8"))
    r = js["conditions"]["c1"]["rows"]["alpha-pop"]
    assert r["diff_vs_ref"]["MAE all"]["n"] == 2 and r["diff_vs_ref"]["MAE all"]["lo"] is None
    assert abs(r["means"]["MAE all"] - 0.125) < 1e-12 and r["n_finite"]["MAE all"] == 2
    assert abs(r["diff_vs_ref"]["MAE all"]["mean"] - np.mean([0.12 - 0.101, 0.13 - 0.121])) < 1e-12
    out = run("--source", "oracle-k")                       # an oracle source: every row reads the truth
    assert all("[ORACLE]" in ln for ln in out.splitlines() if ln.startswith(("  4 ", "  alpha-pop ")))
    for bad, msg in (("c", "differs from the row"), ("d", "another stream configuration"),
                     ("e", "another stream configuration")):
        try:
            run("--add", str(root / bad))
        except SystemExit as e:
            assert msg in str(e), (bad, e)
        else:
            raise AssertionError(f"--add {bad} accepted")
    return dict(checked=5)


if __name__ == "__main__":
    for f in (test_pinned, test_formula, test_quadrature, test_lam0, test_flags, test_isolation, test_causality,
              test_engine, test_cli, test_summarize):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
