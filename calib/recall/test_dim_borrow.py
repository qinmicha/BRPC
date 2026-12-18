"""Checks of the v4.5 borrow rules in the dim screen (calib/recall/dim_borrow.py, the --borrow hooks of dim_screen.py,
the 20-row PlantSim streams of dim_real.py, dim_borrow_summarize.py).  Run from the repository root:

    python -m calib.recall.test_dim_borrow

One line per check; exits 1 on the first failure.  The formulas of calib/recall/borrow_rules.py have their own checks
(python -m calib.recall.test_borrow_rules); here the glue: the screen's filters and generators, the smoothed laws, the
mean-curve GP, the draws, and the end-to-end behaviour on short PlantSim streams.  The default-output digest is pinned
on this machine's float arithmetic (like the other pinned tests, it can differ on another platform)."""
from __future__ import annotations

import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from scipy.special import logsumexp
from scipy.stats import norm

from . import borrow_rules as BR
from . import dim_borrow as B
from . import dim_screen as D

DEFAULT_DIGEST = "f5b2535928717ce443c716dd4ae821d2a0625d3e24bff627be31723c951e28ce"   # HEAD of v4.4, before --borrow


def ok(name: str, cond: bool, detail: str = "") -> None:
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)
    if not cond:
        sys.exit(1)


def short(name, seed, B_rows, nseg):
    from . import dim_real as R
    st = R.make_real_stream(name, seed, B_rows)
    st.segments = st.segments[:nseg]
    st.batches = st.batches[:st.segments[-1]["tau"] + st.segments[-1]["len"]]
    return st


def run(st, seed, rules=None, M=256, horizon=6, sources=D.ALL_SOURCES):
    S = D.load_settings()
    bw = B.Borrow(rules) if rules else None
    return D.screen_stream(st, S, M=M, horizon=horizon, s2_modes=("floor",), cov_modes=("none",), seed=seed,
                           phase="real", sources=sources, M_query=M, borrow=bw), bw


def t_rules():
    r = B.expand(["all"])
    ok("rule list: all = the shared module's 15 rules (13 of the specification, pred-chi:0.9, pred-chi:0.9:sig) + "
       "accum-pool:3, original first", r[0] == "original" and set(BR.RULES_V45) <= set(r) and "accum-pool:3" in r
       and len(BR.RULES_V45) == 15 and len(r) == len(set(r)) == 16)
    pc, pcs = B.parse_rule("pred-chi:0.9"), B.parse_rule("pred-chi:0.9:sig")
    ok("pred-chi:0.9 / pred-chi:0.9:sig parse to level 0.9, sig False / True",
       pc["kind"] == pcs["kind"] == "pred-chi" and pc["level"] == pcs["level"] == 0.9 and not pc["sig"] and pcs["sig"])
    bw = B.Borrow(["all"])
    ok("one pass serves the pred family: modes delta, nodelta, sig", bw.pred_modes == ("delta", "nodelta", "sig")
       and [lab for lab, _, _ in bw.chi_rules] == ["pred-chi:0.9", "pred-chi:0.9:sig"])
    bad = 0
    for s in ("accum-pool:0", "accum-pool:x", "mix:abs:0.1", "nonsense"):
        try:
            B.parse_rule(s)
        except ValueError:
            bad += 1
    ok("unknown rules refused", bad == 4)
    ok("rules with lambda: mix:* and pred+mix only",
       [x for x in r if B.has_lambda(x)] == ["mix:log:0", "mix:log:0.1", "mix:logpt:0.1", "mix:sq:0", "mix:sq:0.1", "pred+mix"])


def t_lambda_glue():
    """The hand-computable sequence through the screen's glue (lam_after on per-batch predictive values)."""
    # columns (log u, log u / N, log u of sq): different values in every column
    rec = [(math.log(0.2), -1.0, -3.0), (math.log(0.1), -2.0, -0.5), (math.log(0.2), -0.7, -2.0)]
    loc = [(math.log(0.8), -0.5, -1.0), (math.log(0.5), -1.5, -1.5), (math.log(0.6), -0.2, -0.1)]
    lams = [B.lam_after(rec[:k], loc[:k], "log", 0.0) for k in (1, 2, 3)]
    ok("lambda_0 = 0.5, u_rec / u_loc = 0.2/0.8, 0.1/0.5, 0.2/0.6 -> 1/5, 1/21, 1/61 (spec's 0.0159 is 1/61 = 0.0164)",
       np.allclose(lams, [1 / 5, 1 / 21, 1 / 61], rtol=0, atol=1e-14), " ".join(f"{v:.6f}" for v in lams))
    l1 = 0.9 * 0.2 + 0.05
    ok("fixed share A = 0.1 after the Bayes step (target 0.5)", abs(B.lam_after(rec[:1], loc[:1], "log", 0.1) - l1) < 1e-14)

    def hand(col, A):
        lam = 0.5
        for a, b in zip(rec, loc):
            ur, ul = math.exp(a[col]), math.exp(b[col])
            lam = lam * ur / (lam * ur + (1 - lam) * ul)
            lam = (1 - A) * lam + A * 0.5
        return lam
    got = {u: B.lam_after(rec, loc, u, 0.0) for u in ("log", "logpt", "sq")}
    got.update({u + ":0.1": B.lam_after(rec, loc, u, 0.1) for u in ("logpt", "sq")})
    want = {"log": hand(0, 0.0), "logpt": hand(1, 0.0), "sq": hand(2, 0.0), "logpt:0.1": hand(1, 0.1), "sq:0.1": hand(2, 0.1)}
    ok("each utility reads its own column (log / logpt / sq differ here), with and without the share",
       all(abs(got[k] - want[k]) < 1e-14 for k in want) and len({round(want[k], 9) for k in ("log", "logpt", "sq")}) == 3,
       " ".join(f"{k} {v:.4f}" for k, v in want.items()))


def t_filter_glue(st):
    """_ll = ThetaPF.loglik bit for bit; predictive values against direct sums; gp_fit = MeanCurves.mean."""
    S = D.load_settings()
    prob = st.fam
    pf = D.ThetaPF(prob, prob.sigma_floor, "floor", q=S["q"], hazard=S["h"], M=256, seed=(1, 2, 3))
    mse = [D.min_sse(prob, b["x"], b["y"]) for b in st.batches[:3]]
    for b, m in zip(st.batches[:3], mse):
        pf.add_batch(b["x"], b["y"], m, 1.0)
    th = pf._start(np.random.default_rng(0), 256)
    ll, ys = B.Borrow._ll(pf, 1, th)
    ok("_ll = ThetaPF.loglik bit for bit (and returns y_sim)", np.array_equal(ll, pf.loglik(1, th)) and ys.shape == (256, 4))
    lu, lpt, lsq = B.Borrow._step(pf, 1, ll, ys)
    x, y, s2, a = pf.data[1]
    e = float(((y - ys.mean(0)) ** 2).mean())
    ok("predictive values: log mean exp(ll), / N, -e / (2 s^2)",
       abs(lu - (logsumexp(ll) - math.log(256))) < 1e-12 and abs(lpt - lu / 4) < 1e-12 and abs(lsq + e / (2 * s2)) < 1e-12)
    w = np.random.default_rng(1).dirichlet(np.ones(256))
    lu_w = B.Borrow._step(pf, 1, ll, ys, w=w)[0]
    ok("predictive value with weights (the first batch: counts of distinct particles)",
       abs(lu_w - float(logsumexp(ll, b=w))) < 1e-12)
    P = D.eval_points(prob, "sobol", 64)
    mc = D.MeanCurves(prob, P, scale=1.5)
    b = st.batches[5]
    g = B.gp_fit(mc, b["x"], b["y"])
    ok("gp_fit mean curve = MeanCurves.mean bit for bit", np.array_equal(g["mu"], mc.mean(b["x"], b["y"])))
    ok("mbar = A (y - Ys w) (the map used by the draws)", np.allclose(g["A"] @ (g["yc"] - g["w"] @ g["Ys"]), g["mbar"],
                                                                     rtol=1e-9, atol=1e-10))


def t_draws(st):
    """The posterior curve draws are centred on the mean curve."""
    S = D.load_settings()
    bw = B.Borrow(["ugate:0.9"], n_draws=20000)
    P = D.eval_points(st.fam, "sobol", 64)
    mc = D.MeanCurves(st.fam, P, scale=1.5)
    bw.setup(st=st, S=S, mc=mc, mse=np.zeros(len(st.batches)), seed=1, sid=2, Mq=64, fusers={})
    dr = bw.draws(3)
    sd = dr.std(0)
    z = np.abs(dr.mean(0) - bw.gp(3)["mu"]) / (sd / math.sqrt(len(dr)))
    ok("mean of 20000 curve draws = the mean curve (max |z| over the 64 points)", z.max() < 4.5, f"max z {z.max():.2f}")
    ok("draws vary (theta-weight and GP uncertainty): sd of a draw at a point > 0", float(sd.min()) > 0)


def t_default_unchanged():
    st = short("plant1-replay", 1020, 4, 3)
    rec, _ = run(st, 1020, None, M=256, horizon=3)
    dig = hashlib.sha256(json.dumps(D._clean(dict(queries=rec["queries"], res=rec["res"])), sort_keys=True).encode()).hexdigest()
    ok("default record (no --borrow) = the v4.4 code's (pinned digest)", dig == DEFAULT_DIGEST and "borrow" not in rec, dig[:16])
    try:
        run(st, 1020, None, M=64, horizon=7)
        raised = False
    except ValueError:
        raised = True
    ok("--horizon > m = 6 refused", raised)


def t_end_to_end():
    st = short("plant1-replay", 1021, 4, 5)
    r0, _ = run(st, 1021, None, M=256)
    r1, bw = run(st, 1021, ["all"], M=256)
    strip = lambda r: json.dumps(D._clean(dict(queries=r["queries"], res=r["res"])), sort_keys=True)
    ok("--borrow leaves every existing output unchanged (same generators)", strip(r0) == strip(r1))
    b = r1["borrow"]["res"]["floor|none"]
    res = r1["res"]["floor|none"]
    flat = np.array(res["flat"]["mae"], float)
    dist = np.array(res["distance"]["mae"], float)
    n = np.array(r1["queries"]["n"])
    ok("original = the distance source (flat where it does not fire), fired alike",
       np.array_equal(np.array(b["original"]["mae"]), np.where(np.isfinite(dist), dist, flat))
       and np.array_equal(np.array(b["original"]["fired"]), np.isfinite(dist)))
    ok("accum:3 = flat for n < 3 and = original from n = 3",
       np.array_equal(np.array(b["accum:3"]["mae"])[n < 3], flat[n < 3])
       and np.array_equal(np.array(b["accum:3"]["mae"])[n >= 3], np.array(b["original"]["mae"])[n >= 3]))
    f_o, f2, f3 = (np.array(b[r]["fired"]) for r in ("original", "strict:0.20", "strict:0.30"))
    ok("strict: a smaller eps fires only where the larger fires", bool(np.all(f2 <= f3) and np.all(f3 <= f_o)))
    for rl in ("mix:log:0", "mix:sq:0.1", "pred+mix"):
        lam = np.array(b[rl]["lam"], float)
        fired = np.array(b[rl]["fired"])
        ok(f"{rl}: lambda in [0, 1], 0 where rec does not fire",
           bool(np.all((lam >= 0) & (lam <= 1)) and np.all(lam[~fired] == 0.0)))
    ok("mix:*:0.1 keeps lambda in [0.05, 0.95] where rec fires",
       all(np.all((np.array(b[r]["lam"])[np.array(b[r]["fired"])] >= 0.05 - 1e-12)
                  & (np.array(b[r]["lam"])[np.array(b[r]["fired"])] <= 0.95 + 1e-12)) for r in ("mix:log:0.1", "mix:sq:0.1")))
    u = r1["borrow"]["ugate_diag"]["floor|none"]
    ok("ugate fires iff a candidate has Pr(D <= eps) >= 0.9", np.array_equal(np.array(b["ugate:0.9"]["fired"]),
                                                                              np.array(u["n_acc"]) > 0))
    pdg = r1["borrow"]["pred_diag"]["floor|none"]
    ok("pred fires iff a candidate beats the reference (S < S0)",
       np.array_equal(np.array(b["pred"]["fired"]), np.array(pdg["Smin"]) < np.array(pdg["S0"])))
    ok("pred+mix uses pred's selection", np.array_equal(np.array(b["pred+mix"]["k"]), np.array(b["pred"]["k"])))
    cd = r1["borrow"]["chi_diag"]["floor|none"]
    for rl in ("pred-chi:0.9", "pred-chi:0.9:sig"):
        ok(f"{rl} fires iff a candidate passes the chi-square test; k <= min(32, accepted)",
           np.array_equal(np.array(b[rl]["fired"]), np.array(cd[rl]["n_acc"]) > 0)
           and bool(np.all(np.array(b[rl]["k"]) <= np.minimum(32, cd[rl]["n_acc"]))))
    eq = np.array(cd["pred-chi:0.9"]["s2_is_sig"]) == 1.0
    same_d = (np.array(b["pred-chi:0.9"]["fired"]) == np.array(b["pred-chi:0.9:sig"]["fired"])) & np.all(
        np.array(b["pred-chi:0.9"]["est"]) == np.array(b["pred-chi:0.9:sig"]["est"]), axis=1)
    ok("pred-chi:0.9 = pred-chi:0.9:sig wherever every aligned batch has s2 = sigma_fit^2 (the floor binds)",
       bool(np.all(same_d[eq])) and np.array_equal(np.array(cd["pred-chi:0.9"]["S0"])[eq], np.array(cd["pred-chi:0.9:sig"]["S0"])[eq]),
       f"{int(eq.sum())} of {len(eq)} queries with the floor binding at every aligned batch; decisions differ at "
       f"{int((~same_d).sum())}")
    Q = r1["queries"]
    tr = r1["borrow"]["truth"]
    ab = r1["borrow"]["acc_bins"]["floor|none"]
    vis = np.array(Q["visit"])
    ok("truth counts: every candidate in one distance bin; revisits have a window at true distance 0 (same level)",
       [sum(x) for x in tr["dtrue_bins"]] == Q["n_cand"] and bool(np.all(np.array(tr["dtrue_all"])[vis == "rev"] == 0.0)))
    ok("acceptance counts: original = the screen's Q (n_same_in + n_diff_in), pred-chi and ugate = their n_acc, "
       "accum-pool:3 none for n < 3",
       [sum(x) for x in ab["original"]] == [a + c for a, c in zip(Q["n_same_in"], Q["n_diff_in"])]
       and [sum(x) for x in ab["pred-chi:0.9"]] == cd["pred-chi:0.9"]["n_acc"]
       and [sum(x) for x in ab["ugate:0.9"]] == u["n_acc"]
       and all((x is None) == (k < 3) for x, k in zip(ab["accum-pool:3"], Q["n"])))
    return r1, bw, st


def t_pred_direct():
    """pred, pred:nodelta, pred-chi:0.9 and pred-chi:0.9:sig at one query inside a run, against brute force over the
    particles and points (scipy normal densities, responsibilities by hand, the chi-square quantile)."""
    from scipy.stats import chi2
    st = short("plant1-replay", 1021, 4, 5)
    S = D.load_settings()
    captured = {}

    class Cap(B.Borrow):
        def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
            super().query(fusers, ents, n, tau, t, D2, g, same, th_star_t)
            if n == 2 and same.any() and "pf" not in captured:          # a revisit (test-side choice of the query)
                name, (pf, _) = next(iter(fusers.items()))
                captured.update(pf=pf, ents=ents.copy(), tau=tau, name=name, self=self,
                                prs=self.pred_scores(name, pf, ents, n, tau, ("delta", "nodelta", "sig")),
                                k=len(self.res[name]["original"]["est"]) - 1)
    bw = Cap(["pred", "pred:nodelta", "pred-chi:0.9", "pred-chi:0.9:sig"])
    D.screen_stream(st, S, M=64, horizon=2, s2_modes=("floor",), cov_modes=("none",), seed=1021, phase="real",
                    sources=("distance", "flat"), M_query=64, borrow=bw)
    pf, ents, tau, me, prs = captured["pf"], captured["ents"], captured["tau"], captured["self"], captured["prs"]
    prob = st.fam
    c_mc = me.mc.c
    sig2 = prob.sigma ** 2
    P0 = np.linalg.inv(me.mc.P0inv)

    def brute(mode):
        Sd, Qd = [], []
        for a in ents:
            lp, NN, Qa = 0.0, 0, 0.0
            for r in range(2):
                c, b = tau + r, int(a) + r
                bb = st.batches[c]
                s2 = sig2 if mode == "sig" else pf.data[c][2]
                th, ws = pf.smo[b]
                ysim = prob.ysim(bb["x"], th)
                if mode != "nodelta":
                    g = me.gp(b)
                    Gc = me.mc.G(prob.to_unit(bb["x"]))
                    d = Gc @ g["mbar"] / c_mc
                    v = np.array([Gc[j] @ g["C"] @ Gc[j] for j in range(len(bb["y"]))]) / c_mc ** 2
                else:
                    d = v = np.zeros(len(bb["y"]))
                idx = [i for i in range(len(th)) if ws[i] > 0]
                terms = np.array([math.log(ws[i]) + norm.logpdf(bb["y"], ysim[i] + d, np.sqrt(s2 + v)).sum() for i in idx])
                z = np.array([(((bb["y"] - ysim[i] - d) ** 2) / (s2 + v)).sum() for i in idx])
                rho = np.exp(terms - logsumexp(terms))
                lp += logsumexp(terms)
                Qa += float(rho @ z)
                NN += len(bb["y"])
            Sd.append(-lp / NN)
            Qd.append(Qa)
        lp0 = 0.0
        for r in range(2):
            c = tau + r
            bb = st.batches[c]
            s2 = sig2 if mode == "sig" else pf.data[c][2]
            Gc = me.mc.G(prob.to_unit(bb["x"]))
            v0 = (np.array([Gc[j] @ P0 @ Gc[j] for j in range(len(bb["y"]))]) / c_mc ** 2 if mode != "nodelta"
                  else np.zeros(len(bb["y"])))
            ys0 = prob.ysim(bb["x"], me.mc.TH)
            lp0 += logsumexp([norm.logpdf(bb["y"], ys0[i], np.sqrt(s2 + v0)).sum() for i in range(len(ys0))]) \
                - math.log(len(ys0))
        return np.array(Sd), np.array(Qd), -lp0 / NN, NN

    for mode, lab in (("delta", "pred"), ("nodelta", "pred:nodelta"), ("sig", "pred-chi:0.9:sig (density)")):
        Sd, Qd, S0d, NN = brute(mode)
        pr = prs[mode]
        ok(f"{lab}: S_n(a) of all {len(ents)} candidates and S_n(0) = brute force (n = 2)",
           np.allclose(Sd, pr["S"], rtol=1e-10, atol=1e-10) and abs(S0d - pr["S0"]) < 1e-9,
           f"max diff {np.abs(Sd - pr['S']).max():.1e}")
        if mode == "delta":
            sel = pr["sel"]
            acc = np.flatnonzero(Sd < S0d)
            pos = acc[np.argsort(Sd[acc], kind="stable")][:32]
            w = np.exp(-20.0 * (Sd[pos] - Sd[pos].min())) if len(pos) else np.zeros(0)
            ok("pred retains the candidates with S < S0 (the 32 smallest), weights proportional to exp(-20 (S - min S))",
               (sel is None and len(pos) == 0) or (sel is not None and np.array_equal(sel["pos"], pos)
                                                   and np.allclose(sel["w"], w / w.sum())), f"{len(acc)} of {len(Sd)}")
        if mode in ("delta", "sig"):
            thr = chi2.ppf(0.9, NN)
            acc = np.flatnonzero(Qd <= thr)
            pos = acc[np.argsort(Sd[acc], kind="stable")][:32]
            w = np.exp(-20.0 * (Sd[pos] - Sd[pos].min())) if len(pos) else np.zeros(0)
            sel, okm, dg = me.chi_sel(pr, 0.9)
            rl = "pred-chi:0.9" + (":sig" if mode == "sig" else "")
            ok(f"{rl}: responsibility-weighted statistic, chi-square 0.9 quantile with N_tot = {NN}, acceptance, "
               "selection = brute force",
               np.allclose(pr["Q"].sum(1), Qd, rtol=1e-9, atol=1e-9) and np.array_equal(np.flatnonzero(okm), acc)
               and abs(dg["thr_pt"] - thr / NN) < 1e-12
               and ((sel is None and len(pos) == 0) or (sel is not None and np.array_equal(sel["pos"], pos)
                                                        and np.allclose(sel["w"], w / w.sum()))),
               f"{len(acc)} of {len(Qd)} accepted; z2 min {Qd.min() / NN:.3f}, threshold per point {thr / NN:.3f}")
            rec_k = me.res[captured["name"]][rl]["k"][captured["k"]]
            ok(f"{rl}: the screen used this selection at the query (retained k)", rec_k == len(pos))


class SelCap(B.Borrow):
    """Borrow that also keeps every rule's selection (positions and weights) and, with trace, the filters of a query."""

    def __init__(self, rules, **kw):
        super().__init__(rules, **kw)
        self.sels = []
        self._runs = {}
        self.snap = {}

    def _record(self, name, rl, sel, est, lam, ess_end, same, th_star_t):
        self.sels.append((name, rl, None if not sel else (tuple(int(v) for v in sel["pos"]), tuple(float(v) for v in sel["w"]))))
        super()._record(name, rl, sel, est, lam, ess_end, same, th_star_t)

    def run(self, cache, pf, a, w, flat_only, tau, t):
        out = super().run(cache, pf, a, w, flat_only, tau, t)
        fo = bool(flat_only or len(a) == 0)
        self._runs[(fo,) if fo else (tuple(int(v) for v in a), tuple(float(v) for v in w))] = out
        return out

    def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
        self._runs = {}
        super().query(fusers, ents, n, tau, t, D2, g, same, th_star_t)
        if self.want is not None and self.want(self, n, g, ents) and not self.snap:
            name, (pf, _) = next(iter(fusers.items()))
            self.snap = dict(q=len(self.truth["dtrue_all"]) - 1, runs=dict(self._runs), ents=ents.copy(), g=g, pf=pf,
                             tau=tau, t=t, n=n, D2=D2.copy(), name=name)

    want = None


def run_cap(st, seed, rules, M=128, horizon=6, sources=("distance", "flat"), want=None, trace=False):
    S = D.load_settings()
    bw = SelCap(rules)
    bw.want, bw.trace = want, trace
    rec = D.screen_stream(st, S, M=M, horizon=horizon, s2_modes=("floor",), cov_modes=("none",), seed=seed,
                          phase="real", sources=sources, M_query=M, borrow=bw)
    return rec, bw


def t_truth_scramble():
    """Truth permuted (true thetas across batches, regime labels, revisit flags): every rule's estimate, firing,
    retained set and weights, and lambda unchanged; only errors and match diagnostics move."""
    st = short("plant1-replay", 1021, 4, 4)
    st2 = short("plant1-replay", 1021, 4, 4)
    rng = np.random.default_rng(7)
    ths = [b["th"] for b in st2.batches]
    for b, k in zip(st2.batches, rng.permutation(len(ths))):
        b["th"] = ths[k]
        b["reg"] = int(rng.integers(0, 9))
    for sg in st2.segments:
        sg["reg"] = int(rng.integers(0, 9))
        sg["revisit"] = bool(rng.integers(0, 2))
    r1, b1 = run_cap(st, 1021, ["all"], M=128, horizon=4)
    r2, b2 = run_cap(st2, 1021, ["all"], M=128, horizon=4)
    x1, x2 = r1["borrow"]["res"]["floor|none"], r2["borrow"]["res"]["floor|none"]
    same = all(np.array_equal(np.array(x1[rl][k], float), np.array(x2[rl][k], float), equal_nan=True)
               for rl in b1.rules for k in ("est", "fired", "k", "lam"))
    moved = (r1["borrow"]["truth"]["dtrue_all"] != r2["borrow"]["truth"]["dtrue_all"]
             and any(x1[rl]["mae"] != x2[rl]["mae"] for rl in b1.rules))
    ok("truth scrambled: estimates, firing, retained sets and weights, lambda of all 16 rules unchanged",
       same and b1.sels == b2.sels and moved, f"{len(b1.sels)} rule decisions compared; errors and true distances moved")


def t_inscreen_lambda():
    """One query inside a run: the two filters against the screen's own prior_sample + filter_from, their per-batch
    predictive values against pf.loglik on the kept particle sets, lambda by a plain loop and the mix estimate."""
    from . import dim_real as R
    st = R.make_real_stream("plant1-replay", 1020, 20)
    rules = ["mix:log:0", "mix:log:0.1", "mix:logpt:0.1", "mix:sq:0", "mix:sq:0.1", "pred+mix"]
    rec, bw = run_cap(st, 1020, rules, M=256, want=lambda me, n, g, ents: bool(g) and n >= 3, trace=True)
    sn = bw.snap
    pf, tau, t, q, ents, g = sn["pf"], sn["tau"], sn["t"], sn["q"], sn["ents"], sn["g"]
    S = D.load_settings()
    b = rec["borrow"]["res"]["floor|none"]

    def filt(a, w, fo):
        rng = np.random.default_rng([1020, rec["sid"], int(t), D.T_FILTER])
        rf = np.random.default_rng([1020, rec["sid"], int(t), D.T_FLAT])
        th0, keys = pf.prior_sample(a, w, S["wflat"], fo, bw.Mq, rng, rng_flat=rf, return_keys=True)
        th, wt, _ = pf.filter_from(th0, tau, t, rng, keys=keys)
        return wt @ th

    def steps(trace):
        out = []
        for s_, th in zip(range(tau, t + 1), trace):
            x, y, s2, a = pf.data[s_]
            ll = pf.loglik(s_, th)
            lu = float(logsumexp(ll) - math.log(len(th)))
            e = float(((y - st.fam.ysim(x, th).mean(0)) ** 2).mean())
            out.append((lu, lu / len(y), -e / (2 * s2)))
        return out

    def lam_hand(sr, sl, col, A):
        lam = 0.5
        for a, c in zip(sr, sl):
            m = max(a[col], c[col])
            ur, ul = math.exp(a[col] - m), math.exp(c[col] - m)
            lam = (1 - A) * (lam * ur / (lam * ur + (1 - lam) * ul)) + A * 0.5
        return lam
    loc = sn["runs"][(True,)]
    rec_o = sn["runs"][(tuple(int(v) for v in ents[g["pos"]]), tuple(float(v) for v in g["w"]))]
    ok("the two filters of the query = the screen's prior_sample + filter_from (local and the existing selection)",
       np.array_equal(loc["est"], filt([], [], True)) and np.array_equal(rec_o["est"], filt(ents[g["pos"]], g["w"], False)))
    sl, sr = steps(loc["trace"]), steps(rec_o["trace"])
    ok(f"predictive values of batches {tau}..{t} recomputed from the particle sets (log, logpt, sq)",
       np.allclose(sl, loc["steps"], rtol=1e-10, atol=1e-10) and np.allclose(sr, rec_o["steps"], rtol=1e-10, atol=1e-10))
    good, det = True, []
    for rl in rules:
        sp = B.parse_rule(rl)
        util, A = (sp["util"], sp["share"]) if sp["kind"] == "mix" else sp["mix"]
        rr = rec_o
        if sp["kind"] == "pred":
            sel = bw.pred_scores(sn["name"], pf, ents, sn["n"], tau, ("delta",))["delta"]["sel"]
            if sel is None:                   # pred does not fire here: local, lambda 0
                good &= b[rl]["lam"][q] == 0.0 and np.array_equal(b[rl]["est"][q], loc["est"])
                det.append(f"{rl} (not fired)")
                continue
            rr = sn["runs"][(tuple(int(v) for v in ents[sel["pos"]]), tuple(float(v) for v in sel["w"]))]
            sr_ = steps(rr["trace"])
        else:
            sr_ = sr
        lam = lam_hand(sr_, sl, B.UTILS.index(util), A)
        est = (1 - lam) * loc["est"] + lam * rr["est"]
        good &= abs(b[rl]["lam"][q] - lam) < 1e-12 and np.allclose(b[rl]["est"][q], est, rtol=0, atol=1e-12)
        det.append(f"{rl} {lam:.3f}")
    ok("lambda (plain loop) and the mix estimate of every rule with lambda at that query", good, "; ".join(det))


def t_accum_pool():
    """accum-pool:3: no borrowing for n < 3; from n = 3 one mean curve on the pooled points against every candidate's
    pooled window, the rule recomputed by hand (eps, softmax of -beta n D^2, top 32, floor 1e-4)."""
    st = short("plant1-replay", 1020, 4, 5)
    S = D.load_settings()
    snaps = []

    class Cap(SelCap):
        def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
            k0 = len(self.sels)
            super().query(fusers, ents, n, tau, t, D2, g, same, th_star_t)
            snaps.append((n, tau, ents.copy(), [x for x in self.sels[k0:] if x[1] == "accum-pool:3"][0][2]))
    bw = Cap(["accum-pool:3"])
    rec = D.screen_stream(st, S, M=64, horizon=6, s2_modes=("floor",), cov_modes=("none",), seed=1020, phase="real",
                          sources=("distance", "flat"), M_query=64, borrow=bw)
    mc = bw.mc
    good, fired = True, 0
    for n, tau, ents, sel in snaps:
        if n < 3:
            good &= sel is None
            continue
        pool = lambda b0: mc.mean(np.concatenate([st.batches[b0 + r]["x"] for r in range(n)]),
                                  np.concatenate([st.batches[b0 + r]["y"] for r in range(n)]))
        cur = pool(tau)
        D2 = np.array([np.mean((pool(int(a)) - cur) ** 2) for a in ents])
        inQ = np.flatnonzero(D2 <= S["eps"] ** 2)
        if len(inQ) == 0:
            good &= sel is None
            continue
        sc = -S["beta"] * n * D2[inQ]
        q = np.exp(sc - sc.max())
        q /= q.sum()
        order = np.argsort(-q)[:32]
        keep = order[q[order] >= 1e-4]
        keep = keep if len(keep) else order[:1]
        good &= sel is not None and sel[0] == tuple(int(v) for v in inQ[keep]) and np.allclose(sel[1], q[keep] / q[keep].sum())
        fired += 1
    ok("accum-pool:3 = flat for n < 3, and the pooled rule recomputed by hand from n = 3",
       good and fired > 0, f"{fired} of {sum(1 for x in snaps if x[0] >= 3)} queries with n >= 3 fired")


def t_ugate_recompute():
    """ugate: the acceptance probability recomputed from the stored draws by loops (every candidate, every draw); the
    selection on a constructed case where it accepts."""
    from . import dim_real as R
    st = R.make_real_stream("plant1-replay", 1020, 20)
    rec, bw = run_cap(st, 1020, ["ugate:0.9"], M=64, want=lambda me, n, g, ents: n == 2 and len(ents) >= 4)
    sn = bw.snap
    ents, tau, n, q = sn["ents"], sn["tau"], sn["n"], sn["q"]
    eps2 = bw.S["eps"] ** 2
    pr = []
    for a in ents:
        hits = 0
        for j in range(bw.n_draws):
            d2 = np.mean([np.mean((bw.draws(int(a) + r)[j] - bw.draws(tau + r)[j]) ** 2) for r in range(n)])
            hits += d2 <= eps2
        pr.append(hits / bw.n_draws)
    u = rec["borrow"]["ugate_diag"]["floor|none"]
    fired = rec["borrow"]["res"]["floor|none"]["ugate:0.9"]["fired"][q]
    ok("ugate: Pr(D <= eps) from the stored draws by loops = the screen's (largest probability, accepted, fired)",
       abs(max(pr) - u["pr_max"][q]) < 1e-12 and u["n_acc"][q] == sum(p >= 0.9 for p in pr) and fired == (max(pr) >= 0.9),
       f"{len(ents)} candidates, {bw.n_draws} draws, max Pr {max(pr):.3f}")
    d2 = np.full((5, 200), 1.0)
    d2[1, :190] = 0.0          # Pr 0.95: accepted
    d2[3, :] = 0.0             # Pr 1.00: accepted
    d2[4, :170] = 0.0          # Pr 0.85: refused
    D2 = np.array([0.05, 0.10, 0.02, 0.15, 0.01])
    sel = bw.ugate_sel(d2, 2, D2, 0.9)
    w = np.exp(-bw.S["beta"] * 2 * D2[[1, 3]])
    ok("ugate selection: the accepted candidates (Pr >= 0.9) with the existing softmax of the plug-in distance",
       sel is not None and list(sel["pos"]) == [1, 3] and np.allclose(sel["w"], w / w.sum()))


def t_dtrue():
    """The evaluation flag 'a truly similar window exists': true-curve distances by brute force at one query, and the
    PlantSim level pairs the review named (plant1: 0.39 and 0.31 in scaled units, every other pair >= 0.55)."""
    from . import dim_real as R
    st = R.make_real_stream("plant1", 1020, 20)
    rec, bw = run_cap(st, 1020, ["original"], M=64, horizon=3, want=lambda me, n, g, ents: n == 2 and len(ents) >= 10)
    sn = bw.snap
    prob, mc = st.fam, bw.mc
    dt = []
    for a in sn["ents"]:
        dd = [np.mean((mc.c * prob.ysim(mc.P, np.atleast_2d(st.batches[int(a) + r]["th"]))
                       - mc.c * prob.ysim(mc.P, np.atleast_2d(st.batches[sn["tau"] + r]["th"]))) ** 2) for r in range(2)]
        dt.append(math.sqrt(np.mean(dd)))
    tr = rec["borrow"]["truth"]
    bins = np.bincount(np.searchsorted([0.45, 0.7, 1.0, 1.5], dt, side="left"), minlength=5).tolist()
    ok("true-curve distance of the nearest candidate window and the bin counts = brute force (one query)",
       abs(tr["dtrue_all"][sn["q"]] - min(dt)) < 1e-12 and tr["dtrue_bins"][sn["q"]] == bins, f"min {min(dt):.3f}")
    th = np.unique(np.array([np.asarray(b["th"], float).reshape(-1) for b in st.batches]), axis=0)
    F = mc.c * prob.ysim(mc.P, th)
    dl = np.sort([math.sqrt(np.mean((F[i] - F[j]) ** 2)) for i in range(len(th)) for j in range(i)])
    ok("plant1 levels: two pairs within eps (0.31, 0.39), the others >= 0.55 (search points and scale)",
       abs(dl[0] - 0.31) < 0.006 and abs(dl[1] - 0.39) < 0.006 and dl[2] >= 0.545, " ".join(f"{v:.3f}" for v in dl[:4]))
    vis = np.array(rec["queries"]["visit"])
    nosim = np.array(tr["dtrue_all"]) > bw.S["eps"]
    ok("plant1 [B20]: every query is a first visit, and some first visits have a truly similar window",
       bool(np.all(vis == "first")) and 0 < int((~nosim).sum()) < len(nosim), f"{int((~nosim).sum())} of {len(nosim)}")


def t_mix_recovers():
    """A match to another level's history at first visits (no same level exists yet; plant1-replay [B20]): mix:log:0
    moves to the local learner.  Those windows are truly similar (true-curve distance <= eps: plant1 levels 4-5 and 5-6
    are 0.39 and 0.31 apart), so they are a regime-label mismatch, not a mismatch by the truth flag."""
    from . import dim_real as R
    st = R.make_real_stream("plant1-replay", 1020, 20)
    rec, _ = run(st, 1020, ["mix:log:0"], M=1024, sources=("distance", "flat"))
    b = rec["borrow"]["res"]["floor|none"]
    Q = rec["queries"]
    vis, n = np.array(Q["visit"]), np.array(Q["n"])
    fo, fm = np.array(b["original"]["fired"]), np.array(b["mix:log:0"]["fired"])
    wrong = (vis == "first") & fo
    wt = np.array(b["original"]["wtrue"], float)
    lam = np.array(b["mix:log:0"]["lam"], float)
    mae_o, mae_m = np.array(b["original"]["mae"]), np.array(b["mix:log:0"]["mae"])
    flat = np.array(rec["res"]["floor|none"]["flat"]["mae"], float)
    late = wrong & (n >= 3)
    dsim = np.array(rec["borrow"]["truth"]["dtrue_all"]) <= rec["borrow"]["dsim"]
    ok("plant1-replay [B20] seed 1020: original fires at first visits on another level (weight 0 on the true level), "
       "each with a truly similar window",
       wrong.sum() >= 4 and np.all(wt[wrong] == 0.0) and bool(np.all(dsim[wrong])), f"{int(wrong.sum())} queries")
    ok("mix:log:0 recovers: lambda < 0.05 from n = 3 on at those queries, MAE closer to flat than original's",
       bool(np.all(lam[late] < 0.05)) and float(np.abs(mae_m[wrong] - flat[wrong]).mean()) < float(np.abs(mae_o[wrong] - flat[wrong]).mean()),
       f"lambda max {lam[late].max():.4f}; MAE original {mae_o[wrong].mean():.4f}, mix {mae_m[wrong].mean():.4f}, flat {flat[wrong].mean():.4f}")
    rev = (vis == "rev") & fm
    ok("... and keeps the history at revisits (mean lambda > 0.5)", float(lam[rev].mean()) > 0.5, f"{lam[rev].mean():.3f}")


def t_real20():
    from . import dim_real as R
    for seed in (1020, 1021, 1022):
        st = R.make_real_stream("plant1-replay", seed, 20)
        rows = [r for b in st.batches for r in b["rows"]]
        lens = [s["len"] for s in st.segments]
        per_level = {}
        for s in st.segments:
            per_level.setdefault(s["reg"], []).append(s)
        good = (len(rows) == len(set(rows)) == 1200 and len(st.segments) == 12 and all(b["N"] == 20 for b in st.batches)
                and all(len(v) == 2 and v[0]["len"] == 6 and v[1]["len"] == 4 and v[1]["revisit"] for v in per_level.values())
                and all(st.batches[v[0]["tau"]]["rows"][0] == 200 * k and st.batches[v[1]["tau"]]["rows"][0] == 200 * k + 120
                        for k, v in per_level.items())
                and all(a["reg"] != b["reg"] for a, b in zip(st.segments, st.segments[1:]))
                and st.label == "plant1-replay[SEMI-SYNTHETIC][B20]")
        ok(f"plant1-replay [B20] seed {seed}: 12 segments, per level 6 + 4 batches in order, no row twice, label", good,
           f"lengths {lens}")
    st = R.make_real_stream("plant1", 1020, 20)
    ok("plant1 [B20]: 6 segments of 10 batches, no revisit", [s["len"] for s in st.segments] == [10] * 6
       and not any(s["revisit"] for s in st.segments) and st.label == "plant1[B20]")
    st4 = R.make_real_stream("plant1-replay", 1020, 4)
    order = R.replay_order(1020)
    ok("plant1-replay (4 rows): the v4.4 design (24 chunks of 48 rows at 50-row offsets, label unchanged)",
       [st4.batches[s["tau"]]["rows"][0] for s in st4.segments] == [200 * l + 50 * c for l, c in order]
       and st4.label == "plant1-replay[SEMI-SYNTHETIC]")


def t_summary():
    from . import dim_borrow_summarize as BS
    ok("dim_summarize.job_label knows the [B20] label of dim_real",
       BS.DS.job_label({"real": ["plant1-replay"], "real_batch": ["20"]}) == "plant1-replay[SEMI-SYNTHETIC][B20]"
       and BS.DS.job_label({"real": ["plant1"], "real_batch": ["4"], "mc_scale": ["1"]}) == "plant1[unscaled]")
    with tempfile.TemporaryDirectory() as td:
        recs = []
        for seed in (1020, 1021):
            st_s = short("plant1-replay", seed, 4, 4)
            rec, _ = run(st_s, seed, ["original", "mix:log:0", "pred", "pred-chi:0.9", "pred-chi:0.9:sig"], M=64,
                         horizon=4, sources=D.ALL_SOURCES)
            rec.update(case=dict(problem="plant1-replay", batch=4), argv=[])
            D.write_json_atomic(str(Path(td) / f"r{seed}.json"), rec)
            recs.append(rec)
        job = ("r{s}|--real plant1-replay --real_batch 4 --seeds {s} --s2 floor --particles 64 --horizon 4 "
               "--borrow original mix:log:0 pred pred-chi:0.9 pred-chi:0.9:sig\n")
        (Path(td) / "jobs.txt").write_text("".join(job.format(s=s) for s in (1020, 1021)), encoding="utf-8")
        txt = BS.summarize(BS.DS.load([td]), [1020, 1021], [td])
        tab = txt.split("n<=3: theta MAE")[1].split("###")[0]
        conds = ["every stream complete" in txt, "2 jobs complete (all)" in txt, " [" in tab, "floor\\|none" in txt,
                 "lambda after batch t by n" in txt, "pred diagnostic" in txt, "(mismatch rate)" in txt,
                 "Queries without a truly similar window" in txt, "accepted share of the candidates by true-curve" in txt,
                 "| pred-chi:0.9:sig | nosim |" in txt, "pred-chi diagnostic" in txt, "decisions or estimates differ" in txt,
                 "lambda where rec fires, by the retained set" in txt, "median v / mean s2" in txt]
        ok("summary: complete replay stream, interval over replay orders, | escaped, lambda, pred, pred-chi, mismatch "
           "rate and acceptance-by-true-distance tables", all(conds), str(conds))
        (Path(td) / "jobs.txt").write_text("".join(job.format(s=s).replace("mix:log:0 pred", "mix:log:0.1 pred")
                                                   for s in (1020, 1021)), encoding="utf-8")
        txt2 = BS.summarize(BS.DS.load([td]), [1020, 1021, 1022], [td])
        ok("summary: a rule list that is not the job's and a missing seed make the stream INCOMPLETE (no interval)",
           "BORROW r1020" in txt2 and "INCOMPLETE plant1-replay[SEMI-SYNTHETIC]" in txt2 and "missing seeds 1022" in txt2
           and " [" not in txt2.split("n<=3: theta MAE")[1].split("###")[0])


def main(argv=None) -> int:
    """All checks, or the named ones (python -m calib.recall.test_dim_borrow t_summary t_real20)."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    st = short("plant1-replay", 1020, 4, 3)
    tests = [("t_rules", t_rules), ("t_lambda_glue", t_lambda_glue), ("t_filter_glue", lambda: t_filter_glue(st)),
             ("t_draws", lambda: t_draws(st)), ("t_default_unchanged", t_default_unchanged),
             ("t_end_to_end", t_end_to_end), ("t_pred_direct", t_pred_direct), ("t_truth_scramble", t_truth_scramble),
             ("t_inscreen_lambda", t_inscreen_lambda), ("t_accum_pool", t_accum_pool),
             ("t_ugate_recompute", t_ugate_recompute), ("t_dtrue", t_dtrue), ("t_real20", t_real20),
             ("t_mix_recovers", t_mix_recovers), ("t_summary", t_summary)]
    for nm, fn in tests:
        if not names or nm in names:
            fn()
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
