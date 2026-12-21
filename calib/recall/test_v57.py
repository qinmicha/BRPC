"""Checks of v5.7, the rising theta-dependent emulator correction with noise-based shrinkage (specification docs/notes/v57_spec.md):
dim_screen --emu_corr_form v57 (dim_real.h57, v57_estimate, emu_corr_v57, PlantProblem.corr; dim_screen.lik_sim), the launcher
figs/recall/logs/s07_v57_run.sh and summarize_v57.py.  Run from the repository root:

    python -m calib.recall.test_v57                  # or the named ones: ... t_estimator t_paths

One line per check; exits 1 on the first failure.  t_defaults runs the code before v5.7 (commit 65fd3c3) beside this one: a copy
made with git archive, or the folder BRPC_V57_BEFORE_DIR.  Runs use seed 999 and split ids 950 and up (not the study's); the
summary checks use records made up here from the streams of seeds 997-999 (no screen of the study's seeds is run)."""
from __future__ import annotations

import copy
import inspect
import io
import itertools
import json
import math
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from . import summarize_v55 as S5
from . import summarize_v57 as S
from . import test_v53 as T3
from . import test_v54 as T4
from . import test_v55 as T5
from .test_dim_borrow import ok
from .test_dim_borrow_v52 import strip
from .test_v53 import cli, refused

BEFORE = "65fd3c3"                    # the last commit before v5.7's code (its specification: 49e11f7)
V = Z.V
RP = "plant1-replay"
LAUNCHER = D.ROOT / "figs/recall/logs/s07_v57_run.sh"
RULES = " ".join(Z.RULES)
SMALL = T5.SMALL                      # 64 particles, horizon 6, flat, --calib, the rules of v5.5
ARGS = T5.ARGS
LEV = (5, 10, 15, 20, 25, 30)
F57 = "--emu_corr_form v57"
HEAD0 = ", emulator correction V0 (form v57): none (a = 0)"


def h_hand(t: float) -> float:
    """h(theta) by hand: 0 up to 12 min, (theta / 20)(theta - 12) / 3 from 12 to 15 min, theta / 20 from 15 min."""
    return 0.0 if t <= 12.0 else t / 20.0 if t >= 15.0 else t / 20.0 * (t - 12.0) / 3.0


def est_hand(r: list, th: list) -> dict:
    """v5.7's estimator by loops (the specification): residuals r of rows at theta* th (minutes)."""
    S_ = sum(h_hand(t) ** 2 for t in th)
    b = sum(h_hand(t) * x for t, x in zip(th, r)) / S_
    per, v = {}, 0.0
    for L in sorted(set(th)):
        u = [x for t, x in zip(th, r) if t == L]
        mu = sum(u) / len(u)
        s = math.sqrt(sum((x - mu) ** 2 for x in u) / (len(u) - 1))
        per[f"{L:g}"] = dict(n=len(u), s=s, h=h_hand(L))
        v += len(u) * h_hand(L) ** 2 * s ** 2
    tau = math.sqrt(v) / S_
    a = (abs(b) - tau) * (1.0 if b > 0 else -1.0) if abs(b) > tau else 0.0
    return dict(a=a, b=b, tau=tau, S=S_, N=len(r), per_level=per)


def same_est(x: dict, y: dict, tol: float = 1e-12) -> bool:
    """Two estimates equal: a, b, tau, S to tol, N, and per level n, s, h (the same levels in the same order)."""
    return (all(abs(x[k] - y[k]) <= tol * max(1.0, abs(y[k])) for k in ("a", "b", "tau", "S")) and x["N"] == y["N"]
            and list(x["per_level"]) == list(y["per_level"])
            and all(x["per_level"][L]["n"] == v["n"] and abs(x["per_level"][L]["s"] - v["s"]) <= tol
                    and abs(x["per_level"][L]["h"] - v["h"]) <= tol for L, v in y["per_level"].items()))


# ------------------------------------------------------------------------------------------------ old runs unchanged
def t_defaults():
    """Without --emu_corr_form v57: the v5.5 correction runs (each arm kind, real and synthetic), v5.4's intercept, a default
    PlantSim run and the 2-D family: streams, JSON and printed text of the code at BEFORE, bit for bit (run times apart)."""
    T3.against(BEFORE, [f"{ARGS['B3']} --split_id 950 --seeds 999 --emu_corr V15 " + SMALL.replace("64", "96"),
                        f"{ARGS['B6']} --split_id 955 --seeds 999 --emu_corr Vall {SMALL}",
                        f"{ARGS['B7']} --split_id 951 --seeds 999 --emu_corr V25 {SMALL}",
                        "--real plant1-replay --real_batch 4 --row_split both --split_id 951 --response emu --seeds 999 --s2 floor "
                        "--particles 64 --M_query 64 --horizon 6 --sources flat --borrow v52 --calib --emu_intercept",
                        "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 64 --M_query 64 --horizon 6 --borrow all",
                        "--dx 2 --dtheta 2 --n_segments 5 --seeds 999 --s2 floor --particles 96 --M_query 256 --horizon 4 "
                        "--borrow original flat wflat:0.25 pmix:1"],
               "BRPC_V57_BEFORE_DIR")


# ------------------------------------------------------------------------------------------------ the shape
def t_shape():
    mins = [1.0, 3.0, 11.99, 12.0, 12.5, 13.5, 14.999, 15.0, 15.01, 20.0, 25.0, 29.7, 30.0]
    ok("h(theta) = (theta / 20) clip((theta - 12) / 3, 0, 1) by hand: 0 up to 12 min, rising to theta / 20 at 15 min and after (0.75, 1, "
       "1.25, 1.5 at 15, 20, 25, 30); the summary's h the same", np.allclose(R.h57(mins), [h_hand(m) for m in mins], rtol=0, atol=1e-15)
       and [float(R.h57(L)) for L in LEV] == [0.0, 0.0, 0.75, 1.0, 1.25, 1.5] and [S.h(L) for L in LEV] == [h_hand(L) for L in LEV]
       and R.h57(12.0) == 0.0 and abs(float(R.h57(13.5)) - 13.5 / 20 * 0.5) < 1e-15)
    st = R.make_real_stream(RP, 999, 20, row_split="v55", split_id=953, response="real", corr="V20", corr_form="v57")
    p = st.fam
    a = R.emu_corr("V20", 999, 953, "real", form="v57")[0]
    TH = (np.array(mins) - p.err_zero) / p.err_scale
    p5 = copy.copy(p)
    p5.corr_form = "v55"
    ok("PlantProblem.corr in the v57 form: a h(theta) at each standardised theta (one per particle, any shape of TH), by hand; the "
       "v55 form of the same a: a clip((theta - 12) / 3, 0, 1)", p.corr_form == "v57" and p.corr_a == a != 0.0
       and np.allclose(p.corr(TH[:, None]), [a * h_hand(m) for m in mins], rtol=0, atol=1e-14)
       and np.array_equal(p.corr(TH), p.corr(TH[:, None])) and p.corr(TH)[0] == 0.0
       and np.allclose(p5.corr(TH), [a * min(max((m - 12) / 3, 0), 1) for m in mins], rtol=0, atol=1e-14))
    s5 = R.make_real_stream(RP, 999, 20, row_split="v55", split_id=953, response="real", corr="V20")
    ok("without the form (v5.5): the v55 shape and v5.5's a; the class default v55; the same stream, label and info but emu_corr",
       R.PlantProblem.corr_form == "v55" and s5.fam.corr_form == "v55" and s5.fam.corr_a == R.emu_corr("V20", 999, 953, "real")[0]
       and s5.label == st.label and s5.segments == st.segments and all(np.array_equal(x[k], y[k]) for x, y in zip(s5.batches, st.batches)
                                                                      for k in ("x", "y", "th"))
       and {k: v for k, v in s5.info.items() if k != "emu_corr"} == {k: v for k, v in st.info.items() if k != "emu_corr"}
       and "form" not in s5.info["emu_corr"] and st.info["emu_corr"]["form"] == "v57")


# ------------------------------------------------------------------------------------------------ the estimator
def t_estimator():
    emu, d = R.emulator(), R.plant_frame(1)
    X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
    TH = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
    yr = emu.y_s(d["NetRevenue"].to_numpy(float))
    f = {}
    for l in range(6):                                    # y_sim per level (the rows of a level at its theta*)
        f.update({200 * l + i: float(v) for i, v in enumerate(emu.y_sim(X[200 * l:200 * l + 200], [float(TH[200 * l])])[0])})
    good, seen = True, []
    for s, K in ((999, 950), (999, 953), (998, 959), (999, 955), (999, 960)):
        rows = T5.hand_rows(s, K)
        for resp in ("real", "emu"):
            if resp == "real":
                y = {r: float(yr[r]) for r in f}
            else:
                e = np.random.default_rng([54, K]).standard_normal(1200)
                y = {r: f[r] + 0.10 * float(e[r]) for r in f}
            for v, levels in (("V0", ()), ("V15", (20, 25, 30)), ("V20", (15, 25, 30)), ("V25", (15, 20, 30)),
                              ("V30", (15, 20, 25)), ("Vall", (15, 20, 25, 30))):
                ids = sorted(r for L in levels for r in rows[L // 5 - 1][0])
                a, rec = R.emu_corr(v, s, K, resp, form="v57")
                head = dict(version=v, form="v57", shape=R.CORR_SHAPE_V57, response=resp, levels=list(levels), cal_block=K % 10)
                good &= all(rec[k] == w for k, w in head.items()) and rec.get("rng") == ([54, K] if resp == "emu" else None)
                if not ids:
                    good &= a == 0.0 and rec["b"] is None and rec["tau"] is None and rec["S"] == 0.0 and rec["N"] == 0
                    good &= rec["rows"] == [] and rec["per_level"] == {} and S.estimate([], resp, K)["a"] == 0.0
                    continue
                want = est_hand([y[r] - f[r] for r in ids], [5.0 * (r // 200 + 1) for r in ids])
                good &= same_est(rec, want) and abs(a - want["a"]) < 1e-12 and rec["a"] == a and rec["rows"] == ids
                good &= rec["N"] == len(ids) == 20 * len(levels) and list(rec["per_level"]) == [str(L) for L in levels]
                good &= all(rec["per_level"][str(L)]["n"] == 20 for L in levels) and same_est(S.estimate(ids, resp, K), want)
                good &= list(rec) == list(head) + (["rng"] if resp == "emu" else []) + ["a", "b", "tau", "S", "N", "per_level", "rows"]
                seen.append((resp, v, a, want["b"], want["tau"]))
    ok("b = sum h r / S, tau = sqrt(sum_L n_L h(L)^2 s_L^2) / S (s_L sample sd, ddof 1), a = sign(b) max(|b| - tau, 0) over the "
       "calibration rows of the version's levels, by loops for every version, real and synthetic responses (y_sim per level), several "
       "seeds and splits; = dim_real.emu_corr(form v57) and the summary's estimate; V0: none; the record's keys and order", good)
    real = [x for x in seen if x[0] == "real"]
    emu_ = [x for x in seen if x[0] == "emu"]
    shrunk = [x for x in emu_ if x[2] == 0.0]
    ok("... the real a all positive (the emulator low at 15-30 min), tau about the level sds' share (real < 0.005); synthetic tau "
       "about 0.10 sqrt(sum n h^2) / S (within 0.007-0.017)", all(x[2] > 0 and x[3] > x[4] for x in real) and all(x[4] < 0.005 for x in real)
       and all(0.007 < x[4] < 0.017 for x in emu_), f"real a {min(x[2] for x in real):+.4f} .. {max(x[2] for x in real):+.4f}")
    ok("... the shrinkage branch a = 0 (|b| <= tau, b not 0) and both signs of a occur among the synthetic ones; a = b - tau "
       "where b > tau, b + tau where b < -tau", shrunk and all(abs(x[3]) <= x[4] and x[3] != 0.0 for x in shrunk)
       and any(x[2] < 0 for x in emu_) and any(x[2] > 0 for x in emu_)
       and all(abs(x[2] - (x[3] - x[4] if x[3] > 0 else x[3] + x[4])) < 1e-12 for x in emu_ if x[2] != 0.0)
       and all(math.copysign(1.0, x[2]) == 1.0 for x in shrunk), f"{len(shrunk)} of {len(emu_)} synthetic a = 0")
    th = [15.0] * 4 + [20.0] * 3 + [30.0] * 5
    noise = [0.01, -0.02, 0.015, -0.005, 0.0, 0.012, -0.012, 0.004, -0.004, 0.008, -0.008, 0.0]
    cases = {"rising, positive": [0.03 * h_hand(t) + z for t, z in zip(th, noise)],
             "rising, negative": [-0.03 * h_hand(t) + z for t, z in zip(th, noise)],
             "no slope (shrunk)": [z + 0.001 * (i % 2) for i, z in enumerate(noise)],
             "b just inside tau": None}
    e0 = est_hand(cases["no slope (shrunk)"], th)
    cases["b just inside tau"] = [x + 0.99 * (e0["tau"] - e0["b"]) for x in cases["no slope (shrunk)"]]
    res = {k: (R.v57_estimate(r, th), est_hand(r, th)) for k, r in cases.items()}
    ok("v57_estimate on made-up residuals = the loops: a > 0 and a = b - tau for a positive slope, a < 0 and a = b + tau for a "
       "negative one, a = 0 where |b| <= tau (also b 0.99 of the way to tau); levels of 4, 3, 5 rows",
       all(same_est(x, y) for x, y in res.values()) and res["rising, positive"][0]["a"] > 0 and res["rising, negative"][0]["a"] < 0
       and abs(res["rising, negative"][0]["a"] - (res["rising, negative"][0]["b"] + res["rising, negative"][0]["tau"])) < 1e-15
       and res["no slope (shrunk)"][0]["a"] == 0.0 == res["b just inside tau"][0]["a"]
       and 0 < res["b just inside tau"][0]["b"] < res["b just inside tau"][0]["tau"]
       and [v["n"] for v in res["rising, positive"][0]["per_level"].values()] == [4, 3, 5],
       ", ".join(f"{k}: a {x['a']:+.5f} (b {x['b']:+.5f}, tau {x['tau']:.5f})" for k, (x, _) in res.items()))
    ok("v57_estimate refuses S = 0 (every row at or below 12 min) and a level with one row; emu_corr an unknown form, version, "
       "response or no split id", T5._raises(lambda: R.v57_estimate([0.1, 0.2], [10.0, 12.0]), ValueError)
       and T5._raises(lambda: R.v57_estimate([0.1, 0.2, 0.3], [15.0, 15.0, 20.0]), ValueError)
       and refused(lambda: R.emu_corr("V15", 999, 950, "real", form="v99"), "v55, v57")
       and refused(lambda: R.emu_corr("V35", 999, 950, "real", form="v57"), "V0, V15")
       and refused(lambda: R.emu_corr("V15", 999, 950, "fake", form="v57"), "real, emu")
       and refused(lambda: R.emu_corr("V15", 999, None, form="v57"), "--split_id"))
    good = all(R.emu_corr("V25", 999, K, "real", form="v57")[0] == R.emu_corr("V25", 999, 950, "real", form="v57")[0] for K in (960, 970))
    good &= R.emu_corr("V25", 999, 951, "real", form="v57")[0] != R.emu_corr("V25", 999, 950, "real", form="v57")[0]
    good &= R.emu_corr("V25", 999, 950, "emu", form="v57")[1]["b"] != R.emu_corr("V25", 999, 960, "emu", form="v57")[1]["b"]
    ok("real a: a function of the seed and the block (K and K + 10 alike, another block not); synthetic b: of K", good)


# ------------------------------------------------------------------------------------------------ where d acts
def offset(prob, a: float, corr: float, form: str = "v57"):
    """The problem whose simulator is y_sim - a h(theta) at the theta of each row of TH (a known theta-dependent offset of v5.7's
    shape, written here), with the correction amplitude corr in the given form; inner = the unshifted problem."""
    s = copy.copy(prob)
    s.inner, s.corr_a, s.corr_form = prob, float(corr), form
    s.ysim = lambda X, TH: prob.ysim(X, TH) - a * np.array([[h_hand(t)] for t in T5.minutes(prob, TH)[:, 0]])
    return s


def t_paths():
    st = R.make_real_stream(RP, 999, 20, row_split="v55", split_id=954, response="emu")
    p0 = st.fam
    pa = copy.copy(p0)
    pa.corr_a, pa.corr_form = 0.07, "v57"
    bt = st.batches[7]
    x, y = bt["x"], bt["y"]
    TH = ((np.array([3.0, 8.0, 12.0, 12.6, 13.2, 13.8, 14.4, 15.0, 18.0, 21.0, 25.0, 30.0]) - p0.err_zero) / p0.err_scale)[:, None]
    t_min = T5.minutes(p0, TH)[:, 0]
    ys, ls = p0.ysim(x, TH), D.lik_sim(pa, x, TH)
    ok("lik_sim = y_sim(x, theta) + a h(theta) at each particle's theta (rows) for every observation (columns), by loops; rising "
       "beyond 15 min (unlike v5.5's clip); without a the simulator's own array",
       all(abs(ls[j][i] - ys[j][i] - 0.07 * h_hand(t_min[j])) < 1e-12 for j in range(len(TH)) for i in range(len(y)))
       and len({round(0.07 * h_hand(t), 9) for t in t_min}) == 10 and D.lik_sim(p0, x, TH).tobytes() == ys.tobytes()
       and float(ls[-1][0] - ys[-1][0]) > float(ls[-3][0] - ys[-3][0]) > 0.0)
    good = True
    grid = np.linspace(p0.lo[0], p0.hi[0], 1201)
    yg, gm = p0.ysim(x, grid[:, None]), T5.minutes(p0, grid[:, None])[:, 0]
    for prob, a in ((p0, 0.0), (pa, 0.07)):
        mse = min(sum((y[i] - yg[g][i] - a * h_hand(gm[g])) ** 2 for i in range(len(y))) for g in range(len(grid)))
        good &= abs(D.min_sse(prob, x, y) - mse) < 1e-12 * max(1.0, mse)
        pf = D.ThetaPF(prob, prob.sigma_floor, "floor", M=8, seed=(1,))
        pf.add_batch(x, y, D.min_sse(prob, x, y), 1.0)
        s2 = max(prob.sigma_floor ** 2, mse / len(y))
        hand = [-0.5 * sum((y[i] - ys[j][i] - a * h_hand(t_min[j])) ** 2 for i in range(len(y))) / s2 for j in range(len(TH))]
        good &= np.allclose(pf.loglik(0, TH), hand, rtol=1e-12, atol=1e-12)
        ll, sv = B.Borrow._ll(pf, 0, TH)
        good &= np.array_equal(ll, pf.loglik(0, TH)) and np.allclose(sv, ys + np.array([[a * h_hand(t)] for t in t_min]), rtol=0,
                                                                       atol=1e-12)
    ok("min SSE (grid of 1201 thetas, hence s_t^2), the fuser's log likelihood and the borrow filters' likelihood with y_sim + "
       "a h(theta of the particle), by loops", good)
    P = p0.eval_points(64)
    cm = D.mc_scale_for(p0, P, "auto")[0]
    m0, m1 = D.MeanCurves(p0, P, scale=cm), D.MeanCurves(pa, P, scale=cm)
    ok("retrieval without d: response scale, mean curves and their GP bit for bit with and without the v5.7 correction",
       D.mc_scale_for(pa, P, "auto") == D.mc_scale_for(p0, P, "auto") and all(
           m0.mean(c["x"], c["y"]).tobytes() == m1.mean(c["x"], c["y"]).tobytes() for c in st.batches[:12])
       and all(np.array_equal(B.gp_fit(m0, b["x"], b["y"])[k], B.gp_fit(m1, b["x"], b["y"])[k]) for b in st.batches[:3]
               for k in ("mu", "C", "mbar")))
    calls = T4.sim_calls()
    ok("the simulator is called outside lik_sim only by the mean curves (and their scale and GP), the true-curve distances and "
       "dim_real's printed facts (as v5.5); d only through lik_sim (PlantProblem.corr); h57 only by PlantProblem.corr and the "
       "estimator", calls == {"dim_screen": ["MeanCurves.__init__", "MeanCurves.mean", "lik_sim", "response_S"],
                              "dim_borrow": ["Borrow.setup", "gp_fit"], "dim_real": ["facts"]}
       and T5._corr_calls() == {"dim_screen": ["lik_sim"]} and _h57_calls() == ["PlantProblem.corr", "v57_estimate"], str(calls))
    u = T4.screen(st, p0)
    with T4.inner_curves():
        cor, bia = T4.screen(st, offset(p0, 0.1, 0.1)), T4.screen(st, offset(p0, 0.1, 0.0))
        old = T4.screen(st, offset(p0, 0.1, 0.1, "v55"))
    js = lambda z: json.dumps(D._clean(z))
    nt = lambda r: dict(r, borrow={k: x for k, x in r["borrow"].items() if k != "truth"})
    ok("a simulator y_sim - 0.1 h(theta) with the v5.7 d of a = 0.1 (retrieval on the unbiased curves) = the unbiased simulator: "
       "every estimate, posterior, entrance law, no_hist, pred, pmix, mix and fc_se number of the record (to 1e-9), all rules of "
       "v5.4's path check; the true-curve distances (the offset simulator's own, no d) those of the uncorrected run, bit for bit",
       T4.close(nt(u), nt(cor)) and set(u["borrow"]["rules"]) == set(T4.PATH_RULES)
       and len(u["borrow"]["calib"]["entrance"][V]["mean"]) > 0 and js(cor["borrow"]["truth"]) == js(bia["borrow"]["truth"])
       and js(cor["borrow"]["truth"]) != js(u["borrow"]["truth"]))
    bias = lambda r, lv: np.mean([m - t for m, t in zip(r["borrow"]["calib"]["res"][V]["flat"]["mean"], r["borrow"]["calib"]["theta"])
                                  if t == lv])
    ok("... the same offset uncorrected biases the posteriors at 15-30 min (flat's mean moves by more than 0.3 min at 20 min); "
       "corrected with v5.5's shape (the same a) it does not come back at 25 min (shape matters)",
       abs(bias(bia, 20.0) - bias(u, 20.0)) > 0.3 and abs(bias(cor, 20.0) - bias(u, 20.0)) < 1e-9
       and abs(bias(cor, 25.0) - bias(u, 25.0)) < 1e-9 and abs(bias(old, 25.0) - bias(u, 25.0)) > 0.05,
       f"20 min {bias(u, 20.0):+.3f} -> {bias(bia, 20.0):+.3f} min; 25 min with v5.5's shape {bias(old, 25.0) - bias(u, 25.0):+.3f}")
    r1 = T4.screen(st, pa)
    rs = r1["borrow"]["res"][V]
    ok("d only (no offset): queries, true-curve distances and ugate's draws as without it; the selections of original, wflat, "
       "sgate, pooled, accum-pool and the acceptance sets of original, ugate, accum-pool too; the estimates not",
       js(u["queries"]) == js(r1["queries"]) and all(js(u["borrow"][k]) == js(r1["borrow"][k]) for k in ("truth", "ugate_diag"))
       and all(js(u["borrow"]["acc_bins"][n][r]) == js(r1["borrow"]["acc_bins"][n][r]) for n in u["borrow"]["acc_bins"]
               for r in ("original", "ugate:0.5", "accum-pool:2"))
       and all(js(u["borrow"]["res"][V][r][k]) == js(rs[r][k])
               for r in ("original", "wflat:0.25", "sgate:8", "pooled", "accum-pool:2") for k in ("k", "wtrue", "fired"))
       and u["res"][V]["flat"]["mae"] != r1["res"][V]["flat"]["mae"])


def _h57_calls() -> list:
    """Functions of dim_real, dim_screen, dim_borrow that call h57 (AST)."""
    import ast
    names = set()
    for mod in (D, B, R):
        tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))

        def walk(node, where):
            for ch in ast.iter_child_nodes(node):
                w = f"{where}.{ch.name}".strip(".") if isinstance(ch, (ast.FunctionDef, ast.ClassDef)) else where
                if isinstance(ch, ast.Call) and getattr(ch.func, "id", getattr(ch.func, "attr", None)) == "h57":
                    names.add(where)
                walk(ch, w)
        walk(tree, "")
    return sorted(names)


# ------------------------------------------------------------------------------------------------ V0 and the command line
def t_v0():
    base = "--seeds 999 --split_id 955 " + ARGS["B3"] + " " + SMALL.replace("64", "96")
    (a, ta), (b, tb) = cli(base), cli(base + f" --emu_corr V0 {F57}")
    e = b["real_info"].pop("emu_corr")
    av = [a.pop("argv"), b.pop("argv")]
    ok("--emu_corr V0 --emu_corr_form v57 = the stream without --emu_corr: the record (key order included, run times and command "
       "line apart) and the printed text apart from the header's correction", json.dumps(strip(a)) == json.dumps(strip(b))
       and e["a"] == 0.0 and e["N"] == 0 and e["form"] == "v57" and av[1][:-2] == av[0][:-2] + ["--emu_corr", "V0", "--emu_corr_form", "v57"]
       and T5._mask(ta) == T5._mask(tb).replace(HEAD0, "") and HEAD0 in tb.splitlines()[0])
    (c, tc), (d, td) = cli(base + " --emu_corr V25"), cli(base + " --emu_corr V25 --emu_corr_form v55")
    avc, avd = c.pop("argv"), d.pop("argv")
    ok("--emu_corr_form v55 (the default, written out) = the v5.5 run: record and text", json.dumps(strip(c)) == json.dumps(strip(d))
       and T5._mask(tc) == T5._mask(td) and "form" not in c["real_info"]["emu_corr"] and avd[:-2] == avc[:-2] + ["--emu_corr_form", "v55"])
    k0 = next(K for K in range(950, 1000) if R.emu_corr("V25", 999, K, "emu", form="v57")[0] == 0.0
              and R.emu_corr("V15", 999, K, "emu", form="v57")[0])
    base = f"--seeds 999 --split_id {k0} " + ARGS["B4"] + " " + SMALL
    (c, _), (z, _), (n, _) = (cli(base + f" --emu_corr {v} {F57}") for v in ("V0", "V25", "V15"))
    ok(f"a version whose v5.7 a is 0 (V25 of B4 at K {k0}): every number of V0; a version with a not 0 (V15): flat's errors not, "
       "the queries (retrieval), true-curve distances, stream number and label still; summarize_v55.versions accepts them",
       json.dumps(strip(T5._no_corr(c))) == json.dumps(strip(T5._no_corr(z))) and z["real_info"]["emu_corr"]["a"] == 0.0
       and z["real_info"]["emu_corr"]["N"] == 60 and z["real_info"]["emu_corr"]["b"] != 0.0
       and n["borrow"]["res"][V]["flat"]["mae"] != c["borrow"]["res"][V]["flat"]["mae"]
       and (n["queries"], n["borrow"]["truth"], n["sid"], n["label"]) == (c["queries"], c["borrow"]["truth"], c["sid"], c["label"])
       and S5.versions({"V0": c, "V25": z, "V15": n}) == [])


def t_cli():
    good, notes = True, []
    for i, arm in enumerate(S.ARMS):
        K = 961 + i
        v = ("V15", "V20", "V25", "V30", "Vall")[i]
        r, t = cli(f"--seeds 999 --split_id {K} {ARGS[arm]} {SMALL} --emu_corr {v} {F57}")
        a, e = R.emu_corr(v, 999, K, S.ARMS[arm][2], form="v57")
        geo = S5.geometry(999, K)
        good &= S.check(r, arm, 999, K, v) == ["M (64, 64) (expected (1024, 1024))"] and S.contents(r, S5.design(arm, 999)) == []
        good &= S5.layout(r, arm, 999, K, geo) == [] and S.correction(r, arm, K, v, geo) == [] and r["real_info"]["emu_corr"] == e
        h = t.splitlines()[0]
        good &= f"calibration block {K % 10}" in h and f"emulator correction {v} (form v57): a {a:+.6f} (b {e['b']:+.6f}, tau" in h
        good &= ("[SYNTHETIC RESPONSE]" in h) == (S.ARMS[arm][2] == "emu") and "--emu_corr_form" in " ".join(r["argv"])
        notes.append(f"{arm} {v} a {a:+.4f}")
    ok("each arm (B3-B7, small runs): the summary's checks accept the record (settings apart from M, queries and laws of the "
       "design, firing, rows, the correction recomputed); real_info and header name the block, a, b and tau", good, "; ".join(notes))
    ok("refused: --emu_corr_form v57 without --emu_corr (also without --real), an unknown form; make_real_stream likewise",
       all(refused(lambda: D.main(x.split()), *w) for x, w in (
           (ARGS["B3"] + f" --split_id 950 {F57}", ("--emu_corr_form v57 needs --emu_corr",)),
           (f"--dx 2 --dtheta 2 {F57}", ("--emu_corr_form v57 needs --emu_corr",)),
           (ARGS["B3"] + " --split_id 950 --emu_corr V15 --emu_corr_form v56", ("--emu_corr_form 'v56'", "v55, v57"))))
       and refused(lambda: R.make_real_stream(RP, 999, 20, row_split="v55", split_id=950, corr_form="v57"), "needs --emu_corr")
       and refused(lambda: R.make_real_stream(RP, 999, 20, row_split="v55", split_id=950, corr="V15", corr_form="x"), "v55, v57"))


# ------------------------------------------------------------------------------------------------ launcher
def expected(n: str, a: str, s: int, k: int, v: str, out: str) -> str:
    """The command line of one run, written out from the specification (v5.5's arms and settings, v5.7's form)."""
    return (f"-m calib.recall.dim_screen {ARGS[a]} --split_id {k} --seeds {s} --emu_corr {v} --emu_corr_form v57 --s2 floor "
            f"--particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow {RULES} --calib --json {out}/{n}.json")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s07_v57_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    ok("defaults: 5 workers, arms B3-B7, versions V0 V15 V20 V25 V30 Vall, the study's seeds", "WORKERS=${BRPC_V57_WORKERS:-5}" in text
       and "ARMS=${BRPC_V57_ARMS:-B3 B4 B5 B6 B7}" in text and "VERSIONS=${BRPC_V57_VERSIONS:-V0 V15 V20 V25 V30 Vall}" in text
       and "SEEDS=${BRPC_V57_SEEDS:-1070 1071 1072}" in text and "STUDY=figs/recall/s07/v5.7" in text and S.DIR == "figs/recall/s07/v5.7")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        git = lambda *x: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *x], check=True,
                                        capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "sandbox")
        head = git("rev-parse", "HEAD")
        out, log = root / S.DIR, root / "figs/recall/logs/s07_v57_run.log"
        names = S.runs()
        rc = go(fail="B6_s1071_k317_Vall.json", BRPC_V57_ARMS="B3 B6", BRPC_V57_VERSIONS="V0 Vall", BRPC_V57_WORKERS="4").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (a, _, _, v), n in names.items() if a in ("B3", "B6") and v in ("V0", "Vall")}
        L = log.read_text()
        ok("BRPC_V57_ARMS, BRPC_V57_VERSIONS: the runs of those arms and versions (120); a failed run is logged MISSING and gives exit "
           "code 1; the START line names the commit", rc == 1 and want - got == {"B6_s1071_k317_Vall"} and got < want
           and len(want) == 120 and "DONE B6_s1071_k317_Vall rc=3" in L and L.count("MISSING") == 1
           and f"commit {head} dirty " in L and len(head) == 40 and "runs 120 " in L)
        keep = (out / "B3_s1070_k300_V0.json").stat().st_mtime_ns
        rc = go(BRPC_V57_WORKERS="3").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all arms and versions: the 900 runs of the specification, finished ones skipped, exit code 0, not marked DEVELOPMENT",
           rc == 0 and set(got) == set(names.values()) and len(got) == 900 and (out / "B3_s1070_k300_V0.json").stat().st_mtime_ns == keep
           and L.count("DONE B6_s1071_k317_Vall") == 2 and "workers 3" in L and "runs 900 " in L and "DEVELOPMENT" not in L
           and L.count("ALLDONE") == 2)
        bad = [n for (a, s, k, v), n in names.items() if got[n].strip() != expected(n, a, s, k, v, S.DIR)]
        ok("... each with its arm, seed, split id K = 300 + 10 (seed - 1070) + j, version, --emu_corr_form v57 and the settings of "
           "v5.5 (no --emu_intercept)", not bad and sorted({k for _, _, k, _ in names}) == list(range(300, 330))
           and {s for _, s, _, _ in names} == {1070, 1071, 1072}, " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V57_SEEDS="999", BRPC_V57_IDS="950 951", BRPC_V57_OUT=str(dev), BRPC_V57_ARMS="B3 B7",
                BRPC_V57_VERSIONS="V0 V25", BRPC_V57_WORKERS="2").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,), (950, 951))
        want = {n for (a, _, _, v), n in dn.items() if a in ("B3", "B7") and v in ("V0", "V25")}
        ok("development set: BRPC_V57_SEEDS, _IDS, _OUT; its log in the folder, marked DEVELOPMENT; the study's log untouched",
           rc == 0 and set(got) == want and len(want) == 8
           and all(got[n].strip() == expected(n, a, s, k, v, str(dev)) for (a, s, k, v), n in dn.items() if n in want)
           and "DEVELOPMENT seeds 999 ids 950 951" in (dev / "s07_v57_run.log").read_text()
           and log.read_text().count("START") == 2)
        dv = dict(BRPC_V57_SEEDS="999", BRPC_V57_IDS="950", BRPC_V57_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V57_ARMS="B3"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and (dev / "s07_v57_run.log").read_text().count("START") == 1 and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V57_ARMS="B3 A3"), "A3"), (dict(BRPC_V57_VERSIONS="V0 V35"), "V35"),
                       (dict(BRPC_V57_WORKERS="0"), "BRPC_V57_WORKERS 0"), (dict(BRPC_V57_WORKERS="4x"), "BRPC_V57_WORKERS 4x"),
                       (dict(dv, BRPC_V57_SEEDS="99x"), "99x"), (dict(dv, BRPC_V57_IDS="950 9a"), "9a")):
            ok(f"an unknown arm or version, workers not a positive number, or (with all three development overrides) a seed or split "
               f"id that is not a number ({w}): nothing started", nothing(env, w, "Nothing started"))
        for keys in [c for i in (1, 2) for c in itertools.combinations(dv, i)]:
            ok(f"development overrides incomplete ({' '.join(keys)} only): refused, nothing started",
               nothing({k: dv[k] for k in keys}, "BRPC_V57_SEEDS, BRPC_V57_IDS and BRPC_V57_OUT together"))
        for sd in ("1070", "999 1071", "01072"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V57_SEEDS=sd), "may not use the study seeds"))
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s07/../s07//v5.7", str(root / S.DIR), S.DIR + "/dev"):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V57_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V57_OUT="figs/recall/s07/v5.7-dev", BRPC_V57_ARMS="B3", BRPC_V57_VERSIONS="V0"))
        ok("... a folder beside it (figs/recall/s07/v5.7-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and [p.name for p in (root / "figs/recall/s07/v5.7-dev").glob("*.json")] == ["B3_s999_k950_V0.json"])
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (no v5.7 correction in dim_real): its stderr shown, nothing started",
           nothing({}, "precheck said no", "does not know the v5.7 correction", "Nothing started"))


# ------------------------------------------------------------------------------------------------ summary
DEV_SEEDS, DEV_IDS = T5.DEV_SEEDS, T5.DEV_IDS        # (997, 998, 999), (950, 951): those of test_v55.by_loop


def fake(arm: str, s: int, k: int, v: str) -> dict:
    """A record with the fields the summary reads (test_v55.fake with v5.7's correction and a firing record): the stream's info
    (dim_real) with its correction (dim_real.emu_corr, form v57), the queries and laws of the design; values from the stream's
    numbers (the same in every version), moved by the version where its a is not 0 (by version and level); firing the same in
    every version but for oracle-switch, whose firing also moves with such a version."""
    p, b, resp = S.ARMS[arm]
    label, info, T = T5.stream_of(arm, s, k)
    a, ec = R.emu_corr(v, s, k, resp, form="v57")
    w = S5.design(arm, s)
    iv = S.VERSIONS.index(v) if a != 0.0 else 0
    rng = np.random.default_rng([ord(arm[1]), s, k])
    lab, nq = w.labels, len(w.queries)
    qlev = [LEV[lab[g]] for g, _, _ in w.queries]
    base = 0.3 + 0.4 * rng.random(nq)
    eff = [1.0 - 0.01 * iv - 0.03 * iv * (L >= 15) for L in qlev]
    err = {r: [float(x * (1.0 + 0.1 * j + 0.02 * (g % 3)) * e) for g, (x, e) in enumerate(zip(base, eff))]
           for j, r in enumerate(Z.RULES)}
    f0 = rng.random((len(Z.RULES), nq)) < 0.5
    fired = {r: [bool(x) and r != "flat" for x in f0[j]] for j, r in enumerate(Z.RULES)}
    fired["oracle-switch"] = [x != (iv % 2 == 1 and i % 5 == 0) for i, x in enumerate(fired["oracle-switch"])]

    def law(theta):
        n = len(theta)
        b0, sd0, u = rng.normal(0, 0.6, n), 0.4 + 0.4 * rng.random(n), rng.random(n)
        mean = [t + x - 0.08 * iv * (t >= 15) - 0.01 * iv * (u_ < 0.3) for t, x, u_ in zip(theta, b0, u)]
        sd = [x * (1 + 0.02 * iv) for x in sd0]
        lo, hi = [m - 1.96 * x for m, x in zip(mean, sd)], [m + 1.96 * x for m, x in zip(mean, sd)]
        return dict(mean=mean, sd=sd, q025=lo, q975=hi, cov=[int(l_ <= t <= h and t < 30) for l_, t, h in zip(lo, theta, hi)],
                    pit=[1.0 if t >= 30 else 0.5 * (1 + math.erf((t - m) / (x * math.sqrt(2)))) for t, m, x in zip(theta, mean, sd)])
    th = [float(L) for L in qlev]
    laws = dict(zip(("seg", "reg", "pos"), map(list, zip(*w.laws))), theta=[float(LEV[r]) for _, r, _ in w.laws])
    cal = {r: law(th) for r in B.CALIB_RULES}
    ent = law(laws["theta"])
    Q = dict(n=[n for _, n, _ in w.queries], visit=[x for _, _, x in w.queries], seg=[g for g, _, _ in w.queries],
             k=[(i * 7 + k) % 5 for i in range(nq)])
    return dict(version="v4.4 dim screen", label=label, seed=s, sid=7 * s + k, T=T, horizon=6, M=1024, M_query=1024, kappa=4.0,
                eval="sobol", n_eval=64, case=dict(problem=p, batch=b), mc_scale=dict(mode="auto"), settings=D.load_settings(),
                variants=[dict(name=V, s2="floor", cov="none", kappa=4.0)], real_info=dict(copy.deepcopy(info), emu_corr=ec),
                queries=Q, res={V: {"flat": dict(mae=err["flat"])}},
                borrow=dict(version="v5.2 borrow", rules=list(Z.RULES),
                            res={V: {r: dict(mae=e, fired=fired[r]) for r, e in err.items()}},
                            truth=dict(dtrue_all=[0.01 * i for i in range(nq)]),
                            calib=dict(theta=th, laws=laws, res={V: cal}, entrance={V: ent})))


def io_main(args) -> str:
    """The printed text of summarize_v57.main(args)."""
    with redirect_stdout(io.StringIO()) as out:
        S.main(args)
    return out.getvalue()


def mean(u) -> float:
    u = [x for x in u if x == x]
    return sum(u) / len(u) if u else math.nan


def tr_loop(J: dict, arm: str, rule: str, which: str) -> dict:
    """{visit: (NTR_0, NTR_0.02, excess, firing: each {seed: [per run]}; events NTR_0, NTR_0.02, firing; queries)} of the early
    queries of the assembly which, by loops over the records."""
    out = {}
    for vis in S.VIS:
        sh, ev, nq = {w: {} for w in ("ntr0", "ntr02", "excess", "fired")}, dict(ntr0=0, ntr02=0, fired=0), 0
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                r0 = J[arm, s, k, "V0"]
                Q, lab = r0["queries"], r0["real_info"]["labels"]
                d, f = [], []
                for i in range(len(Q["n"])):
                    if Q["n"][i] > 3 or vis not in ("all", Q["visit"][i]):
                        continue
                    res = J[arm, s, k, S.PLAN[which][5 * lab[Q["seg"][i]] + 5]]["borrow"]["res"][V]
                    z = res[rule]["mae"][i] - res["flat"]["mae"][i]
                    d.append(0.0 if abs(z) < 1e-9 else z)
                    f.append(res[rule]["fired"][i])
                for w, x in (("ntr0", [float(z > 0) for z in d]), ("ntr02", [float(z > 0.02) for z in d]),
                             ("excess", [max(z, 0.0) for z in d]), ("fired", [float(z) for z in f])):
                    sh[w].setdefault(s, []).append(mean(x))
                ev["ntr0"] += sum(z > 0 for z in d)
                ev["ntr02"] += sum(z > 0.02 for z in d)
                ev["fired"] += sum(f)
                nq += len(d)
        out[vis] = (sh, ev, nq)
    return out


def seeds_mean(v: dict) -> float:
    return mean([mean(x) for x in v.values()])


def t_summary():
    near = lambda x, y: (x is None and not math.isfinite(y)) or (x is not None and math.isfinite(y) and abs(x - y) < 1e-9)
    ok("the study's names: 900 runs, <arm>_s<seed>_k<K>_<version> with K = 300 + 10 (seed - 1070) + j",
       len(S.runs()) == 900 and S.runs()["B6", 1071, 317, "V25"] == "B6_s1071_k317_V25"
       and {k for _, s, k, _ in S.runs() if s == 1072} == set(range(320, 330)) and S.SEEDS == (1070, 1071, 1072))
    with tempfile.TemporaryDirectory() as td:
        ok("the study's set is checked complete first (here: none there): no seed of the study is read or run",
           refused(lambda: S.main(["--dir", td, "--out", f"{td}/o"]), "900 of 900 runs missing", "B3_s1070_k300_V0")
           and refused(lambda: S.main(["--dir", td, "--seeds", "999"]), "--seeds and --ids go together"))
        d = Path(td, "runs")
        d.mkdir()
        J = {}
        for (a, s, k, v), n in S.runs(DEV_SEEDS, DEV_IDS).items():
            J[a, s, k, v] = fake(a, s, k, v)
            Path(d, f"{n}.json").write_text(json.dumps(J[a, s, k, v]), encoding="utf-8")
        args = ["--dir", str(d), "--out", f"{td}/out", "--seeds", *map(str, DEV_SEEDS), "--ids", *map(str, DEV_IDS)]

        def stops(n, f, *w) -> bool:
            """The summary with the JSON n changed by f (None: away) stops with the words w; then as before."""
            p = Path(d, f"{n}.json")
            t = p.read_text(encoding="utf-8")
            if f is None:
                p.unlink()
            else:
                r = json.loads(t)
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            got = refused(lambda: S.main(args), *w)
            p.write_text(t, encoding="utf-8")
            return got
        ok("a missing run stops the summary and is named; nothing written", stops("B5_s998_k951_V20", None, "1 of 180 runs missing",
           "B5_s998_k951_V20") and not Path(td, "out").exists())
        ec = lambda **kw: (lambda r: r["real_info"]["emu_corr"].update(kw))
        pl = lambda L, **kw: (lambda r: r["real_info"]["emu_corr"]["per_level"][L].update(kw))
        n0 = "B3_s997_k950_V25"
        e0 = J["B3", 997, 950, "V25"]["real_info"]["emu_corr"]
        rows20 = J["B3", 997, 950, "V15"]["real_info"]["emu_corr"]["rows"]
        ok("settings as v5.5: another version, the intercept on, the row split, response, particles, rules; the v5.5 form of the "
           "correction", all(stops(n0, f, f"{n0}.json is not that run", w) for f, w in (
               (ec(version="V20"), "emu_corr V20 (expected V25)"),
               (lambda r: r["real_info"].update(emu_intercept=dict(c=0.02)), "emu_intercept True"),
               (lambda r: r["real_info"].update(row_split="both"), "split both"),
               (lambda r: r["real_info"].update(response="emu"), "response emu"),
               (lambda r: r.update(M=512), "M (512, 1024)"), (lambda r: r["borrow"]["rules"].pop(), "rules"),
               (lambda r: r["real_info"]["emu_corr"].pop("form"), "emu_corr form None (expected v57)"))))
        cal15 = J["B3", 997, 950, "V25"]["real_info"]["v55"]["levels"]["15"]["cal"]
        v5 = lambda **kw: (lambda r: r["real_info"]["v55"].update(kw))
        ok("layout as v5.5: calibration ids, the batches' rows, the block; a calibration row screened",
           all(stops(n0, f, w) for f, w in (
               (lambda r: r["real_info"]["v55"]["levels"]["15"].update(cal=cal15[:-1] + [cal15[-1] + 1]), "calibration ids of 15 min"),
               (lambda r: r["real_info"]["v55"].update(rows=r["real_info"]["v55"]["rows"][::-1]), "row ids of the batches"),
               (v5(cal_block=1), "cal_block 1"),
               (lambda r: r["real_info"]["v55"].update(rows=r["real_info"]["v55"]["rows"][:-1] + [cal15[0]]),
                "a calibration row, the discarded duplicate"))))
        ok("correction: a, b, tau or S off by 1e-6; a with the other sign; per level s, h off by 1e-6, n off, a level missing; the "
           "rows of other levels, N, the levels, the response, the shape, the block, the synthetic generator; V0 with rows, a or b; "
           "none", all(stops(n, f, n, w) for n, f, w in (
               (n0, ec(a=e0["a"] + 1e-6), f"a {e0['a'] + 1e-6} (recomputed {e0['a']})"),
               (n0, ec(a=-e0["a"]), f"a {-e0['a']} (recomputed {e0['a']})"),
               (n0, ec(b=e0["b"] + 1e-6), f"b {e0['b'] + 1e-6} (recomputed"),
               (n0, ec(tau=e0["tau"] + 1e-6), f"tau {e0['tau'] + 1e-6} (recomputed"),
               (n0, ec(S=e0["S"] + 1e-6), f"S {e0['S'] + 1e-6} (recomputed {e0['S']})"),
               (n0, pl("20", s=e0["per_level"]["20"]["s"] + 1e-6), "per_level 20 s"), (n0, pl("30", h=1.25), "per_level 30 h"),
               (n0, pl("15", n=19), "per_level 15 n 19 (recomputed 20)"),
               (n0, lambda r: r["real_info"]["emu_corr"]["per_level"].pop("30"), "per_level levels"),
               (n0, ec(rows=rows20), "correction rows"), (n0, ec(N=80), "N 80 (expected 60)"), (n0, ec(levels=[15, 20]), "levels"),
               (n0, ec(shape=R.CORR_SHAPE), "shape"), (n0, ec(cal_block=3), "cal_block 3"),
               ("B5_s999_k951_Vall", ec(response="emu"), "response emu"), ("B4_s998_k951_V20", ec(rng=[54, 1]), "rng [54, 1]"),
               ("B4_s998_k950_V0", ec(rows=rows20), "correction rows"), ("B4_s998_k950_V0", ec(a=0.01), "a 0.01 (recomputed 0.0)"),
               ("B4_s998_k950_V0", ec(b=0.01), "b 0.01 (recomputed None)"),
               ("B7_s999_k950_V30", lambda r: r["real_info"].pop("emu_corr"), "emu_corr None (expected V30)"))))
        ok("... a and b off by 1e-12: accepted (tolerance 1e-9)", not stops(n0, ec(a=e0["a"] + 1e-12, b=e0["b"] - 1e-12), "summarize_v57")
           and Path(td, "out/tables.md").is_file())
        nm = lambda key: f"{key[0]}_s{key[1]}_k{key[2]:03d}_{key[3]}"
        z0 = next(key for key, r in J.items() if key[3] != "V0" and r["real_info"]["emu_corr"]["a"] == 0.0)
        n1 = next(key for key, r in J.items() if key[3] != "V0" and r["real_info"]["emu_corr"]["a"] != 0.0)
        flat0 = J[n1[:3] + ("V0",)]["borrow"]["res"][V]["flat"]["mae"]
        ok("versions as v5.5: the stream number, queries (retrieval), true-curve distances other than V0's; a = 0 with other numbers "
           "(also another firing); a not 0 with V0's flat errors; the same stream twice", all(stops(n, f, w) for n, f, w in (
               ("B3_s998_k950_V20", lambda r: r.update(sid=1), "V20: stream number differs from V0"),
               ("B3_s998_k950_V20", lambda r: r["queries"]["k"].__setitem__(3, 9), "queries (retrieval)"),
               ("B3_s998_k950_V20", lambda r: r["borrow"]["truth"]["dtrue_all"].__setitem__(0, 9.0), "true-curve distances"),
               (nm(z0), lambda r: r["borrow"]["res"][V]["wflat:0.25"]["mae"].__setitem__(0, 0.123), "a = 0 but its numbers"),
               (nm(z0), lambda r: r["borrow"]["res"][V]["sgate:8"]["fired"].__setitem__(0, not r["borrow"]["res"][V]["sgate:8"]["fired"][0]),
                "a = 0 but its numbers"),
               (nm(n1), lambda r: r["borrow"]["res"][V]["flat"].update(mae=flat0), "no correction applied"),
               ("B3_s998_k951_V0", lambda r: r["borrow"]["res"][V].update(J["B3", 998, 950, "V0"]["borrow"]["res"][V]),
                "B3_s998_k950_V0 and B3_s998_k951_V0 are the same stream"))), f"a = 0: {nm(z0)}")
        ok("contents: a firing record of another length or with a value other than true / false; a null PIT; the batch count",
           all(stops("B6_s999_k951_Vall", f, w) for f, w in (
               (lambda r: r["borrow"]["res"][V]["original"]["fired"].pop(), "firing of original"),
               (lambda r: r["borrow"]["res"][V]["sgate:8"]["fired"].__setitem__(1, 1), "firing of sgate:8: a value other than"),
               (lambda r: r["borrow"]["res"][V]["flat"].pop("fired"), "firing of flat: no values"),
               (lambda r: r["borrow"]["calib"]["res"][V]["wflat:0.25"]["pit"].__setitem__(2, None), "missing or non-finite"),
               (lambda r: r.update(T=r["T"] + 1), "batches"))))
        keep = S.correction
        try:
            S.correction = lambda *x: []
            p = Path(d, "B5_s999_k950_V20.json")
            t = p.read_text(encoding="utf-8")
            r = json.loads(t)
            r["real_info"]["emu_corr"]["a"] += 1e-3
            p.write_text(json.dumps(r), encoding="utf-8")
            good = refused(lambda: S.main(args), "B5_s999_k950_V20: a ", "but B3 (the same responses) has")
            p.write_text(t, encoding="utf-8")
        finally:
            S.correction = keep
        ok("... a of a real arm other than another real arm's of the same split and version (the recomputation set aside)", good)
        keep = S.BORDER
        try:
            S.BORDER = 1.0                                # every K2 borderline: the flag's way into summary.json and tables.md
            io_main(args)
            jb = json.loads(Path(td, "out/summary.json").read_text(encoding="utf-8"))
            mb = Path(td, "out/tables.md").read_text(encoding="utf-8")
        finally:
            S.BORDER = keep
        rb = jb["readings"]
        ok("a borderline K2 (here: the border set to 1): summary.json flags it for both assemblies and tables.md says it under the "
           "verdict, with the verdict K2 the other way would give; the verdict itself the same",
           jb["flags"] == [f"{S.FLAG_K2} (primary assembly)", f"{S.FLAG_K2} (secondary assembly)"]
           and rb["k2_precision"]["flag"] == S.FLAG_K2 == rb["secondary"]["k2_precision"]["flag"]
           and f"- **{S.FLAG_K2}** (primary assembly): K2 value - limit" in mb and f"- **{S.FLAG_K2}** (secondary assembly)" in mb
           and mb.index(S.FLAG_K2) < mb.index("- K1:") and f"the verdict would read \"{rb['k2_precision']['verdict_if_flipped']}\"" in mb
           and rb["k2_precision"]["verdict_if_flipped"] in (S.KEEP, S.ASK, S.DROPPED))
        out = io_main(args)
        js = json.loads(Path(td, "out/summary.json").read_text(encoding="utf-8"))
        md = Path(td, "out/tables.md").read_text(encoding="utf-8")
    ok("tables.md is printed and written, marked as a development set; B4 and B6 flagged; the verdict and its v5.7 consequence",
       md in out and md.startswith("# v5.7") and "DEVELOPMENT SET" in md and js["development"]
       and all(f"### {a} [SYNTHETIC RESPONSE]" in md for a in ("B4", "B6")) and f"**{js['readings']['verdict']}**" in md
       and js["readings"]["consequence"] == S.CONSEQUENCE[js["readings"]["verdict"]] and js["readings"]["consequence"] in md)
    bad, P, P2 = [], js["measures"], js["secondary"]
    for which, PP in (("primary", P), ("secondary", P2)):
        for a in S.ARMS:
            for rule in (("wflat:0.25", "flat", "original", "entrance") if which == "primary" else ("wflat:0.25", "entrance")):
                for scope in ("all", 5, 10, 15, 25, 30):
                    for what in (("cov", "pit", "bias", "sd") if rule == "entrance" else ("mae", "rev", "first", "gain", "cov", "pit",
                                                                                          "bias") if rule != "flat" else ("mae", "rev", "pit")):
                        m = PP[a][rule][str(scope)][what]
                        x, y = T5.by_loop(J, a, rule, scope, what, which), T5.by_loop(J, a, rule, scope, what, "baseline")
                        dd = {s: [u - w for u, w in zip(x[s], y[s]) if math.isfinite(u - w)] for s in x}
                        sm = [np.mean(v) for v in dd.values() if v]
                        good = near(m["cor"], seeds_mean(x)) and near(m["base"], seeds_mean(y)) and m["d"]["n"] == len(sm)
                        good &= not sm or (near(m["d"]["mean"], np.mean(sm)) and all(
                            near(m["d"]["v"][str(s)], np.mean(v)) for s, v in dd.items() if v)
                            and (len(sm) < 2 or near(m["d"]["hi"], np.mean(sm) + T5.TQ[len(sm) - 1] * np.std(sm, ddof=1)
                                                     / math.sqrt(len(sm))) and near(m["d"]["p"], T5.flip(sm))))
                        bad += [] if good else [(which, a, rule, scope, what)]
    ok("assembled by loops (corrected: V15 ... V30 at their level, Vall at 5 and 10 min; secondary: Vall; baseline V0): MAE, "
       "revisits, first visits, gain, coverage, PIT, bias, sd, the entrance laws, the paired Delta with its seed means, interval "
       "and p (summarize_v55's measures on v5.7's records)", not bad, str(bad[:4]) if bad else "5 arms, 6 scopes")
    good = True
    for resp, arm in (("real", "B5"), ("emu", "B6")):
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                for v in S.VERSIONS:
                    x, e = js["estimates"][resp]["runs"][f"{s}_{k}"][v], R.emu_corr(v, s, k, resp, form="v57")[1]
                    good &= x["a"] == e["a"] == J[arm, s, k, v]["real_info"]["emu_corr"]["a"]
                    good &= (x["b"] is None and e["b"] is None) if v == "V0" else (x["b"] == e["b"] and x["tau"] == e["tau"])
        st = js["estimates"][resp]["stats"]["V15"]
        av = [R.emu_corr("V15", s, k, resp, form="v57")[0] for s in DEV_SEEDS for k in DEV_IDS]
        good &= near(st["mean"], np.mean(av)) and near(st["zero"], np.mean([x == 0.0 for x in av])) and st["n"] == 6
        good &= near(st["tau"], np.mean([R.emu_corr("V15", s, k, resp, form="v57")[1]["tau"] for s in DEV_SEEDS for k in DEV_IDS]))
    ok("b, tau and a per run and version, real (B3, B5, B7) and synthetic (B4, B6), with their means", good)
    bad = []
    for a in S.ARMS:
        for law in S.LAWS:
            x = js["level_pit"][a][law]
            lv = {L: (seeds_mean(T5.by_loop(J, a, law, L, "pit", "baseline")), seeds_mean(T5.by_loop(J, a, law, L, "pit", "primary")))
                  for L in LEV}
            dev = [[abs(lv[L][i] - 0.5) for L in (5, 10, 15, 20, 25) if math.isfinite(lv[L][i])] for i in (0, 1)]
            good = all(near(x["levels"][str(L)]["base"], lv[L][0]) and near(x["levels"][str(L)]["cor"], lv[L][1]) for L in LEV)
            good &= near(x["cancel"]["base"], mean(dev[0])) and near(x["cancel"]["cor"], mean(dev[1]))
            good &= near(x["cancel"]["change"], mean(dev[1]) - mean(dev[0])) and x["cancel"]["n_levels"]["cor"] == len(dev[1])
            good &= near(x["all"]["cor"], seeds_mean(T5.by_loop(J, a, law, "all", "pit", "primary")))
            bad += [] if good else [(a, law)]
    n7 = js["level_pit"]["B7"][S.PRIMARY]["cancel"]["n_levels"]["cor"]
    ok("per-level PIT (posteriors of every calibration rule, entrance laws) by loops, baseline and corrected; the mean over 5-25 min "
       "of |level mean PIT - 0.5| over the levels with laws (B7: no query at 5 min, 4 levels); the PIT over theta* < 30 beside",
       not bad and n7 == 4 and js["level_pit"]["B3"][S.PRIMARY]["cancel"]["n_levels"]["cor"] == 5, str(bad[:4]))
    bad, notes = [], []
    for a in S.ARMS:
        for rule in S.NTR_RULES:
            for w, which in (("base", "baseline"), ("cor", "primary")):
                x = js["transfer"][a][rule][w]
                for vis, (sh, ev, nq) in tr_loop(J, a, rule, which).items():
                    n_, f_ = x["ntr"][vis], x["firing"][vis]
                    good = all(near(n_[m]["mean"], seeds_mean(sh[m])) for m in ("ntr0", "ntr02", "excess"))
                    good &= (n_["ntr0"]["events"], n_["ntr02"]["events"], n_["ntr0"]["queries"], n_["ntr02"]["queries"]) == (
                        ev["ntr0"], ev["ntr02"], nq, nq)
                    good &= near(f_["mean"], seeds_mean(sh["fired"])) and (f_["events"], f_["queries"]) == (ev["fired"], nq)
                    bad += [] if good else [(a, rule, w, vis)]
    os_ = js["transfer"]["B3"]["oracle-switch"]
    ok("NTR_0, NTR_0.02, excess and firing of every rule but flat, baseline and corrected, per visit, by loops (the version of each "
       "query's level; ties under 1e-9 at 0), with events and queries pooled over every run; oracle-switch's firing differs between "
       "the assemblies (made-up), wflat:0.25's not", not bad and os_["base"]["firing"]["all"]["events"] != os_["cor"]["firing"]["all"]["events"]
       and js["transfer"]["B3"]["wflat:0.25"]["base"]["firing"] == js["transfer"]["B3"]["wflat:0.25"]["cor"]["firing"], str(bad[:4]))
    emu, fr = R.emulator(), R.plant_frame(1)
    X = emu.x_s(fr[list(R.X_COLS)].to_numpy(float))
    TH = emu.theta_s(fr["CustomerLbd_min"].to_numpy(float))
    hh, bad = 0.01 / emu.theta_sd, []
    for arm, L in (("B3", 15), ("B6", 25), ("B7", 10), ("B5", 30)):
        resp, l0 = S.ARMS[arm][2], 200 * (L // 5 - 1)
        t = float(TH[l0])
        f0, up, dn = (emu.y_sim(X[l0:l0 + 200], [t + e])[0] for e in (0.0, hh, -hh))
        vals = {}
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                y = emu.y_s(fr["NetRevenue"].to_numpy(float)) if resp == "real" else R.emu_response(k, X, TH)
                rows = [r for r in J[arm, s, k, "V0"]["real_info"]["v55"]["rows"] if l0 <= r < l0 + 200]
                g = {r: (float(up[r - l0]) - float(dn[r - l0])) / 0.02 for r in rows}
                res = {r: float(y[r]) - float(f0[r - l0]) for r in rows}
                dd = J[arm, s, k, S.PLAN["primary"][L]]["real_info"]["emu_corr"]["a"] * h_hand(L)
                gg = sum(g[r] ** 2 for r in rows)
                vals[s, k] = (dd, sum(g[r] * res[r] for r in rows) / gg, sum(g[r] * (res[r] - dd) for r in rows) / gg)
        m = [np.mean([np.mean([vals[s, k][i] for k in DEV_IDS]) for s in DEV_SEEDS]) for i in range(3)]
        x = js["bias_change"][arm][str(L)]
        if not (abs(x["d"] - m[0]) < 1e-12 and abs(x["b"] - m[1]) < 1e-9 and abs(x["b_d"] - m[2]) < 1e-9
                and abs(x["predicted"] - (m[2] - m[1])) < 1e-9 and near(x["realised"], P[arm]["wflat:0.25"][str(L)]["bias"]["d"]["mean"])
                and near(x["entrance"], P[arm]["entrance"][str(L)]["bias"]["d"]["mean"]) and (L > 12 or m[0] == 0.0)):
            bad.append((arm, L))
    ok("bias change per level by loops with v5.7's d: a h(theta*) of the assembled version, b = g'r / g'g of the run's screened rows "
       "(g by a central difference of 0.01 min), with r - d, the predicted change, the realised Delta of the posteriors and laws",
       not bad, str(bad) if bad else "")
    K = js["readings"]["K"]
    pr = P["B3"]["wflat:0.25"]
    bad, K6 = [], js["k6_first"]
    for i, a in enumerate(S.K6_ARMS):
        x, v = K6[a], {}
        for w, which in (("base", "baseline"), ("cor", "primary")):
            f = seeds_mean(T5.by_loop(J, a, "flat", "all", "first", which))
            r = seeds_mean(T5.by_loop(J, a, S.PRIMARY, "all", "first", which))
            v[w] = (f, r, r - f)
            if not (near(x[w]["flat"], f) and near(x[w]["rule"], r) and near(x[w]["excess"], r - f) and near(x[w]["ratio"], r / f)
                    and near(x[w]["ratio"], P[a][S.PRIMARY]["all"]["ratio"][w])):
                bad.append((a, w))
        (fb, _, eb), (fc, _, ec) = v["base"], v["cor"]
        ch = (fc + ec) / fc - (fb + eb) / fb
        den = eb / fc - eb / fb
        if not (near(x["change"], ch) and near(x["change"], K["K6"]["conditions"][i]["value"]) and near(x["denominator"], den)
                and near(x["excess_part"], (ec - eb) / fc) and abs(x["share"] - den / ch) <= 1e-6 * abs(den / ch)
                and abs(x["denominator"] + x["excess_part"] - x["change"]) < 1e-12 and math.isfinite(x["share"])):
            bad.append((a, "parts"))
        if f"| {a} | {S.f4(fb)} / {S.f4(fc)} | {S.s5(eb)} / {S.s5(ec)} |" not in md:
            bad.append((a, "tables.md"))
    ok("beside K6, by loops for B3, B5, B7, baseline and corrected: flat's early first-visit MAE, wflat:0.25's, the signed excess "
       "(minutes) and the first ratio (= K6's); the ratio change, its denominator part (excess held at the baseline's) and excess "
       "part (adding up to it) and the share from the denominator (relative 1e-6: the made-up ratios barely change); in tables.md", not bad and list(K6) == ["B3", "B5", "B7"],
       str(bad[:4]) if bad else ", ".join(f"{a} share {K6[a]['share']:.2f}" for a in K6))
    k2 = js["readings"]["k2_precision"]
    ok("K2 not near its limit here: not flagged (flags empty, no flag in tables.md); its margin = value - limit in summary.json and "
       "tables.md, primary and secondary", js["flags"] == [] and k2["flag"] is None and not k2["borderline"]
       and abs(k2["margin"]) > S.BORDER and S.FLAG_K2 not in md and near(k2["margin"], K["K2"]["conditions"][0]["value"]
                                                                         - K["K2"]["conditions"][0]["limit"])
       and not js["readings"]["secondary"]["k2_precision"]["borderline"]
       and f"K2 decided by the recorded PIT (primary assembly): value - limit {k2['margin']:+.2e}" in md
       and "K2 decided by the recorded PIT (secondary assembly)" in md and k2["border"] == 7.5e-7
       and jb["readings"]["verdict"] == js["readings"]["verdict"] and jb["measures"] == js["measures"], f"margin {k2['margin']:+.2e}")
    ok("the readings use these numbers: K1 coverage of B3, K2 its PIT, K3 its MAE, K5 the gain of B5, K6 the ratio of B7, K7 B3 at "
       "25 min", near(K["K1"]["conditions"][0]["value"], pr["all"]["cov"]["cor"])
       and near(K["K2"]["conditions"][0]["value"], abs(pr["all"]["pit"]["cor"] - 0.5))
       and near(K["K2"]["conditions"][0]["limit"], 0.5 * abs(pr["all"]["pit"]["base"] - 0.5))
       and near(K["K3"]["conditions"][0]["value"], 1 - pr["all"]["mae"]["cor"] / pr["all"]["mae"]["base"])
       and near(K["K5"]["conditions"][0]["value"], P["B5"]["wflat:0.25"]["all"]["gain"]["cor"])
       and near(K["K6"]["conditions"][2]["value"], P["B7"]["wflat:0.25"]["all"]["ratio"]["d"])
       and near(K["K7"]["conditions"][4]["value"], pr["25"]["mae"]["cor"] - pr["25"]["mae"]["base"]) and len(K["K7"]["conditions"]) == 22)


# ------------------------------------------------------------------------------------------------ readings
def verdict(X: dict, Y: dict, tol=None, P2=None) -> tuple:
    """(verdict, {K: met}, readings) through summarize_v57's readings on summarize_v55's measures (those summarize_v57 uses);
    tol: summarize_v53.TOL for the call."""
    t = Z.TOL
    try:
        Z.TOL = Z.TOL if tol is None else tol
        RD = S.readings(S5.measures(X, Y), P2)
    finally:
        Z.TOL = t
    return RD["verdict"], {k: x["met"] for k, x in RD["K"].items()}, RD


def t_readings():
    X0, Y0 = T5.comfortable()
    fresh = lambda: (copy.deepcopy(X0), copy.deepcopy(Y0))
    v, m, RD = verdict(X0, Y0)
    ok("every K with room: keep the correction (and ask for data); the consequence: new PlantSim output for an independent "
       "confirmation", v == S.KEEP and all(m.values()) and RD["keep"] and RD["ask_data"] and not RD["drop"]
       and RD["consequence"] == S.CONSEQUENCE[S.KEEP] and "3,600 rows" in RD["consequence"])
    cases = ("K1", "K2", "K3", "K4 coverage", "K4 MAE", "K5 B5", "K5 B3", "K6", "K7 MAE", "K7 coverage")
    res = {}
    for c in cases:
        out = []
        for eps, tol in ((0.0, None), (0.0, 0.0), (1e-6, None), (-1e-6, 0.0)):
            X, Y = fresh()
            T5.setting(X, Y, c, eps)
            out.append(verdict(X, Y, tol)[:2])
        res[c] = out
    kk = lambda c: c.split()[0]
    ok("each condition at its limit, through the aggregation over runs, splits and seeds: holds (keep) with the tolerance",
       all(r[0][0] == S.KEEP and all(r[0][1].values()) for r in res.values()))
    ok("... where rounding of the aggregation alone decides it without the tolerance (that K alone fails: drop, or ask for K1 "
       "with B3's coverage risen)", all([k for k, x in r[1][1].items() if not x] == [kk(c)]
                                        and r[1][0] == (S.DROPPED if c != "K1" else S.ASK) for c, r in res.items()))
    ok("... fails 1e-6 beyond its limit (drop or, K1 alone with B3's coverage risen, ask; that K alone), holds 1e-6 inside it "
       "without the tolerance", all([k for k, x in r[2][1].items() if not x] == [kk(c)] and r[3][0] == S.KEEP
                                    and r[2][0] == (S.DROPPED if c != "K1" else S.ASK) for c, r in res.items()),
       str({c: r[2][0][:4] for c, r in res.items()}))
    out = []
    for eps, tol in ((0.0, None), (0.0, 0.0), (1e-6, None), (-1e-6, 0.0)):
        X, Y = fresh()
        T5.setting(X, Y, "ask", eps)
        out.append(verdict(X, Y, tol))
    ok("K1 alone fails (B3 coverage 0.86) while it rises by 0.04 through the aggregation: ask for data with the tolerance, drop "
       "where rounding alone decides it without; 1e-6 short of 0.04: drop; 1e-6 over without the tolerance: ask; the consequences",
       out[0][0] == S.ASK and out[0][2]["ask_data"] and not out[0][2]["keep"] and not out[0][2]["drop"]
       and [k for k, x in out[0][1].items() if not x] == ["K1"] and out[1][0] == S.DROPPED and out[2][0] == S.DROPPED
       and out[3][0] == S.ASK and out[0][2]["consequence"] == S.CONSEQUENCE[S.ASK]
       and out[1][2]["consequence"] == S.CONSEQUENCE[S.DROPPED] and "closes" in S.CONSEQUENCE[S.DROPPED])
    X, Y = fresh()
    T5.setting(X, Y, "ask", 0.0)
    T5.setting(X, Y, "K3", 1e-3)
    v1 = verdict(X, Y)
    X, Y = fresh()
    T5.setting(X, Y, "ask", 0.02)
    v2 = verdict(X, Y)
    ok("K1 and K3 fail, B3 coverage risen: drop; K1 alone fails with a rise of 0.02: drop", v1[0] == S.DROPPED and not v1[1]["K1"]
       and not v1[1]["K3"] and v2[0] == S.DROPPED and [k for k, x in v2[1].items() if not x] == ["K1"] and not v2[2]["rise"]["met"])
    X, Y = fresh()
    for q in X["B5"].values():
        q.err[S.PRIMARY] = np.where(q.rev, np.nan, q.err[S.PRIMARY])
    v, m, _ = verdict(X, Y)
    ok("a number that cannot be computed (no revisit error in B5) fails its K: drop", v == S.DROPPED and not m["K5"]
       and sum(m.values()) == 6)
    X, Y = fresh()
    for A, e, p in ((X, 9.0, 0.9), (Y, 8.0, 0.6)):
        for runs in A.values():
            for q in runs.values():
                q.err["original"], q.cal["original"]["cov"] = np.full(len(q.n), e), np.zeros(len(q.n))
                q.cal["original"]["pit"] = np.full(len(q.n), p)
    RD = S.readings(S5.measures(X, Y))
    ok("the rules beside have no role: original failing every K changes nothing", RD["verdict"] == S.KEEP
       and not any(x["met"] for x in RD["beside"]["original"].values()) and list(RD["beside"]) == list(S.BESIDE))
    Xf, Yf = fresh()
    T5.setting(Xf, Yf, "K3", 1e-3)
    Pp, Pf = S5.measures(X0, Y0), S5.measures(Xf, Yf)
    a, b = S.readings(Pf, Pp), S.readings(Pp, Pf)
    ok("the secondary assembly has no role: passing, it does not rescue a failure; failing, it does not stop a keep",
       a["verdict"] == S.DROPPED and a["secondary"]["verdict"] == S.KEEP and b["verdict"] == S.KEEP
       and b["secondary"]["verdict"] == S.DROPPED)
    BD = S.BORDER
    res = {}
    for eps in (0.0, BD, -BD, BD + 3e-9, -BD - 3e-9):
        X, Y = fresh()
        T5.setting(X, Y, "K2", eps)
        res[eps] = verdict(X, Y)
    kp = {e: r[2]["k2_precision"] for e, r in res.items()}
    good = all(abs(k["margin"] - e) < 1e-12 and k["border"] == BD for e, k in kp.items())
    good &= all(kp[e]["borderline"] and kp[e]["flag"] == S.FLAG_K2 and S.flags(res[e][2]) == [f"{S.FLAG_K2} (primary assembly)"]
                for e in (0.0, BD, -BD))
    good &= all(not kp[e]["borderline"] and kp[e]["flag"] is None and S.flags(res[e][2]) == [] for e in (BD + 3e-9, -BD - 3e-9))
    good &= [res[e][0] for e in res] == [S.KEEP, S.DROPPED, S.KEEP, S.DROPPED, S.KEEP]
    good &= [kp[e]["verdict_if_flipped"] for e in res] == [S.DROPPED, S.KEEP, S.DROPPED, S.KEEP, S.DROPPED]
    good &= all(f"- **{S.FLAG_K2}** (primary assembly)" in "\n".join(S.k2_lines(res[e][2])) for e in (0.0, BD, -BD))
    good &= all(S.FLAG_K2 not in "\n".join(S.k2_lines(res[e][2])) for e in (BD + 3e-9, -BD - 3e-9))
    good &= not verdict(X0, Y0)[2]["k2_precision"]["borderline"] and S.flags(verdict(X0, Y0)[2]) == []
    ok("K2 at the limit, through the aggregation: |value - limit| <= 7.5e-7 flagged \"K2 borderline: recompute at full precision\" "
       "(0, 7.5e-7 over and under: keep or drop as the frozen rule reads them, the verdict K2 the other way beside); 7.5e-7 + 3e-9 "
       "away not flagged (tolerance 1e-9); the comfortable set not", good, ", ".join(f"{e:+.3e}: {k['margin']:+.3e}" for e, k in kp.items()))
    Xb, Yb = fresh()
    T5.setting(Xb, Yb, "K2", BD)
    RD = S.readings(S5.measures(X0, Y0), S5.measures(Xb, Yb))
    ok("... in the secondary assembly alone: flagged there (its own verdict K2 the other way), not in the primary; the verdict the "
       "primary's", not RD["k2_precision"]["borderline"] and RD["secondary"]["k2_precision"]["borderline"] and RD["verdict"] == S.KEEP
       and S.flags(RD) == [f"{S.FLAG_K2} (secondary assembly)"] and RD["secondary"]["k2_precision"]["verdict_if_flipped"] == S.KEEP
       and "K2 decided by the recorded PIT (primary assembly)" in "\n".join(S.k2_lines(RD)))
    src = inspect.getsource(B.law_stats)
    X, Y = fresh()
    up, dn = 0.61 + 0.5e-6 - 1e-9, 0.72 - 0.5e-6 + 1e-9         # the PITs one would record as 0.610000 and 0.720000
    for A, p in ((X, up), (Y, dn)):
        for q in A["B3"].values():
            q.cal[S.PRIMARY]["pit"] = np.full(len(q.n), p)
    full = verdict(X, Y)[2]
    for A, p in ((X, up), (Y, dn)):
        for q in A["B3"].values():
            q.cal[S.PRIMARY]["pit"] = np.full(len(q.n), round(p, 6))
    rec = verdict(X, Y)[2]
    mv = full["k2_precision"]["margin"] - rec["k2_precision"]["margin"]
    ok("the border is how far 6-decimal PITs move K2's margin (dim_borrow.law_stats rounds to 6): PITs half a unit (less 1e-9) "
       "from the recorded 0.610000 / 0.720000 move it by 7.5e-7 less 1.5e-9; recorded, K2 holds (keep) and is flagged; at full "
       "precision it fails (drop), the verdict the flag names", "round(float(z), 6)" in src and abs(mv - (BD - 1.5e-9)) < 1e-12
       and rec["verdict"] == S.KEEP and rec["k2_precision"]["borderline"] and rec["k2_precision"]["verdict_if_flipped"] == S.DROPPED
       and full["verdict"] == S.DROPPED and abs(BD - (1.0 + S.LIMITS["K2"]) * 0.5e-6) < 1e-21, f"moved {mv:.4e}")
    cases = {"both change": ((0.6, 0.615), (0.4, 0.4175), 0.0125, 0.00625, 2.0 / 3.0),
             "excess unchanged": ((0.6, 0.615), (0.4, 0.415), 0.0125, 0.0, 1.0),
             "flat unchanged": ((0.6, 0.615), (0.6, 0.63), 0.0, 0.025, 0.0)}
    good, notes = True, []
    for c, ((fb, rb), (fc, rc), den, ex, share) in cases.items():
        X, Y = fresh()
        for A, f, r in ((Y, fb, rb), (X, fc, rc)):
            for q in A["B7"].values():
                q.err["flat"], q.err[S.PRIMARY] = np.where(q.rev, 0.6, f), np.where(q.rev, 0.55, r)
        x = S.k6_first({"baseline": Y, "primary": X})["B7"]
        K6 = verdict(X, Y)[2]["K"]["K6"]["conditions"][2]
        ch = rc / fc - rb / fb
        good &= all(abs(x[w]["flat"] - f) < 1e-12 and abs(x[w]["excess"] - (r - f)) < 1e-12 and abs(x[w]["ratio"] - r / f) < 1e-12
                    for w, f, r in (("base", fb, rb), ("cor", fc, rc)))
        good &= abs(x["change"] - ch) < 1e-12 and abs(K6["value"] - ch) < 1e-12 and abs(x["denominator"] - den) < 1e-12
        good &= abs(x["excess_part"] - ex) < 1e-12 and abs(x["share"] - share) < 1e-9
        notes.append(f"{c}: change {ch:+.5f}, share {x['share']:.3f}")
    ok("beside K6 by hand (B7, first visits): flat 0.6 -> 0.4 with the excess 0.015 -> 0.0175: change 0.01875 of which the shrinking "
       "denominator 0.0125 (share 2/3); the excess unchanged: share 1; flat unchanged: share 0; the change = K6's value", good,
       "; ".join(notes))
    ok("the limits, tolerance, rule, assembly, versions and arms are v5.5's (unchanged by the specification)", S.LIMITS == dict(
        K1=0.90, K2=0.5, K3=0.10, K4_cov=0.93, K4_mae=0.02, K5_B5=0.078, K5_B3=0.0, K6=0.02, K7_mae=0.02, K7_cov=-0.05, ask_cov=0.04)
       and S.LIMITS is S5.LIMITS and S.PRIMARY == "wflat:0.25" and Z.TOL == 1e-9 == S.TOL and S.PLAN is S5.PLAN
       and S.PLAN["primary"] == {5: "Vall", 10: "Vall", 15: "V15", 20: "V20", 25: "V25", 30: "V30"} and S.FIT == R.EMU_CORR
       and S.VERSIONS == tuple(R.EMU_CORR) and S.ARMS == S5.ARMS and S.CHUNKS == S5.CHUNKS and S.BESIDE == S5.BESIDE)


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_shape, t_estimator, t_paths, t_v0, t_cli, t_readings, t_summary, t_launcher, t_defaults):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
