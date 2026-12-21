"""Checks of v5.5, the cross-fitted theta-dependent emulator correction (specification docs/notes/v55_spec.md): dim_screen
--row_split v55 and --emu_corr (dim_real.py, dim_screen.lik_sim, dim_borrow.py), the launcher figs/recall/logs/s05_v55_run.sh and
summarize_v55.py.  Run from the repository root:

    python -m calib.recall.test_v55                  # or the named ones: ... t_geometry t_paths

One line per check; exits 1 on the first failure.  t_defaults runs the code before v5.5 (commit 040827c) beside this one: a copy
made with git archive, or the folder BRPC_V54_DIR.  Runs use seed 999 and split ids 950 and up (not the study's); the summary
checks use records made up here from the streams of seeds 997-999 (no screen of the study's seeds is run)."""
from __future__ import annotations

import copy
import io
import json
import math
import re
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from . import summarize_v55 as S
from . import test_v53 as T3
from . import test_v54 as T4
from .test_dim_borrow import ok
from .test_dim_borrow_v52 import strip
from .test_v53 import cli, refused

BEFORE = "040827c"                    # the last commit before v5.5's code (its specification)
V = Z.V
RP = "plant1-replay"
LAUNCHER = D.ROOT / "figs/recall/logs/s05_v55_run.sh"
RULES = " ".join(Z.RULES)
SMALL = "--s2 floor --particles 64 --M_query 64 --horizon 6 --sources flat --calib --borrow " + RULES
ARGS = {"B3": "--real plant1-replay --real_batch 20 --row_split v55 --response real",
        "B4": "--real plant1-replay --real_batch 20 --row_split v55 --response emu",
        "B5": "--real plant1-replay --real_batch 4 --row_split v55 --response real",
        "B6": "--real plant1-replay --real_batch 4 --row_split v55 --response emu",
        "B7": "--real plant1 --real_batch 4 --row_split v55 --response real"}
LEV = (5, 10, 15, 20, 25, 30)


def minutes(prob, TH) -> np.ndarray:
    """theta in minutes of standardised thetas (a column)."""
    return prob.err_zero + prob.err_scale * np.asarray(TH, float).reshape(-1, 1)


def d_hand(a: float, t_min: float) -> float:
    """d at theta (minutes) by hand: a clip((theta - 12) / 3, 0, 1)."""
    return a * min(max((t_min - 12.0) / 3.0, 0.0), 1.0)


# ------------------------------------------------------------------------------------------------ old runs unchanged
def t_defaults():
    """Without --row_split v55 and --emu_corr: streams, JSON and printed text of the code at BEFORE (the arms of v5.3, v5.4's
    intercept, a default PlantSim run and the 2-D family with its float32 likelihood)."""
    T3.against(BEFORE, ["--real plant1-replay --real_batch 20 --seeds 999 --s2 floor --particles 96 --M_query 96 --horizon 6 "
                        f"--row_split both --split_id 950 --response real --sources flat --borrow {RULES} --calib",
                        "--real plant1-replay --real_batch 4 --row_split both --split_id 951 --response emu --seeds 999 --s2 floor "
                        "--particles 64 --M_query 64 --horizon 6 --sources flat --borrow v52 --calib --emu_intercept",
                        "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 64 --M_query 64 --horizon 6 --borrow all",
                        "--dx 2 --dtheta 2 --n_segments 5 --seeds 999 --s2 floor --particles 96 --M_query 256 --horizon 4 "
                        "--borrow original flat wflat:0.25 pmix:1"],
               "BRPC_V54_DIR")


# ------------------------------------------------------------------------------------------------ rows
def hand_rows(seed: int, K: int) -> dict:
    """{level index: (calibration ids sorted, screening ids in screening order)} by loops over the specification."""
    j, out = K % 10, {}
    for l in range(6):
        elig = [r for r in range(200 * l, 200 * l + 200) if r != 179]
        p = np.random.default_rng([56, seed, l]).permutation(len(elig)).tolist()
        perm = [elig[i] for i in p]
        if l >= 2:
            cal = sorted(perm[20 * j:20 * j + 20])
            scr = perm[:20 * j] + perm[20 * j + 20:]
        else:
            cal, scr = [], perm[:180]
        srt = sorted(scr)
        q = np.random.default_rng([53, K, l]).permutation(180).tolist()
        out[l] = (cal, [srt[i] for i in q])
    return out


def t_geometry():
    d = R.plant_frame(1)
    groups = {}
    for i, row in enumerate(map(tuple, d[[c for c in d.columns if c != "t"]].to_numpy(float).tolist())):
        groups.setdefault(row, []).append(i)
    dup = [g for g in groups.values() if len(g) > 1]
    ok("mode 1: 1200 rows, t = 1..1200, 200 per level; the only exact duplicate pair is t = 47 and t = 180 (5 min)",
       len(d) == 1200 and d["t"].tolist() == list(range(1, 1201)) and dup == [[46, 179]]
       and d["CustomerLbd_min"].iloc[179] == 5.0 and (R.V55_TWIN, R.V55_DROP) == (46, 179)
       and d["CustomerLbd_min"].tolist() == [5.0 * (i // 200 + 1) for i in range(1200)])
    good, cover = True, {}
    for s, K in ((999, 950), (999, 953), (999, 959), (998, 967), (999, 960)):
        got, want = R.v55_rows(s, K), hand_rows(s, K)
        good &= all(got[l][0].tolist() == want[l][0] and got[l][1].tolist() == want[l][1] for l in range(6))
        good &= all(len(want[l][1]) == 180 and len(set(want[l][1])) == 180 and not set(want[l][0]) & set(want[l][1])
                    and len(want[l][0]) == (20 if l >= 2 else 0) and 179 not in want[l][0] + want[l][1]
                    and all(200 * l <= r < 200 * l + 200 for r in want[l][0] + want[l][1]) for l in range(6))
        good &= all(S.geometry(s, K)[LEV[l]] == want[l] for l in range(6))
    ok("v55_rows (and summarize_v55.geometry) = the specification by loops: default_rng([56, s, l]) of the eligible ids, block "
       "j = K mod 10 of the upper levels, the first 180 at 5 and 10 min, the sorted screening ids permuted by default_rng([53, K, "
       "l]); 180 screened per level, 20 calibration ids per upper level, disjoint, id 179 nowhere", good)
    blocks = {l: [R.v55_rows(999, 950 + j)[l][0].tolist() for j in range(10)] for l in range(2, 6)}
    ok("the ten blocks j = 0..9 of a seed partition each upper level's 200 ids; the screened ids are the other 180 of each",
       all(sorted(sum(b, [])) == list(range(200 * l, 200 * l + 200)) for l, b in blocks.items())
       and all(sorted(R.v55_rows(999, 950 + j)[l][1].tolist() + blocks[l][j]) == list(range(200 * l, 200 * l + 200))
               for l in range(2, 6) for j in (0, 4, 9)))
    a, b, c = R.v55_rows(999, 950), R.v55_rows(999, 960), R.v55_rows(999, 951)
    ok("5 and 10 min: the same 180 rows in every split of a seed (199 eligible at 5 min), their order by K; K and K + 10: the "
       "same block, other orders", all(sorted(a[l][1].tolist()) == sorted(c[l][1].tolist()) for l in (0, 1))
       and all(a[l][1].tolist() != b[l][1].tolist() and sorted(a[l][1].tolist()) == sorted(b[l][1].tolist()) for l in range(6))
       and all(a[l][0].tolist() == b[l][0].tolist() for l in range(2, 6)) and a[2][0].tolist() != c[2][0].tolist()
       and sorted(set(range(200)) - set(a[0][1].tolist()))[-1] != 179 and 179 not in a[0][1])
    emu = R.emulator()
    X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
    TH = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
    Yr = emu.y_s(d["NetRevenue"].to_numpy(float))
    good, notes = True, []
    for arm, (p, b, resp) in S.ARMS.items():
        for s, K in ((999, 952), (998, 963)):
            st = R.make_real_stream(p, s, b, row_split="v55", split_id=K, response=resp)
            rows, ch = hand_rows(s, K), S.CHUNKS[arm]
            plan = [(l, 0) for l in range(6)] if p == "plant1" else R.replay_order(s, 6, len(ch))
            want = [[rows[l][1][ch[c][0] + i:ch[c][0] + i + b] for i in range(0, ch[c][1], b)] for l, c in plan]
            got = [[bt["rows"] for bt in st.batches[sg["tau"]:sg["tau"] + sg["len"]]] for sg in st.segments]
            Y = Yr if resp == "real" else R.emu_response(K, X, TH)
            good &= got == want and [sg["reg"] for sg in st.segments] == [l for l, _ in plan]
            good &= [sg["revisit"] for sg in st.segments] == [l in [m for m, _ in plan[:i]] for i, (l, _) in enumerate(plan)]
            good &= all(np.array_equal(bt["x"], X[bt["rows"]]) and np.array_equal(bt["y"], Y[bt["rows"]])
                        and len(set(TH[bt["rows"]].tolist())) == 1 and abs(bt["th"][0] - TH[bt["rows"][0]]) < 1e-12
                        and set((np.array(bt["rows"]) // 200).tolist()) == {bt["reg"]}
                        for bt in st.batches)
            v = st.info["v55"]
            cal = {r for l in range(2, 6) for r in rows[l][0]}
            good &= v["rows"] == sum(sum(want, []), []) and not cal & set(v["rows"]) and 179 not in v["rows"]
            good &= v["cal_block"] == K % 10 and v["dropped"] == [179] and v["chunks"] == [list(x) for x in ch]
            good &= all(v["levels"][str(LEV[l])] == dict(cal=rows[l][0], screen=rows[l][1]) for l in range(6))
            good &= st.label == p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20) and "emu_corr" not in st.info
            good &= (st.info["row_split"], st.info["split_id"], st.info["response"]) == ("v55", K, resp)
            good &= v["rows"] == S.stream_rows(arm, s, K) and S.design(arm, s).labels == [sg["reg"] for sg in st.segments]
            good &= S.design(arm, s).T == len(st.batches)
            notes.append(f"{arm} {len(st.segments)} x {sorted({sg['len'] for sg in st.segments})}")
    ok("the streams by loops: batches of the screening order in the chunks of the specification (B3/B4 120 + 60 rows, B5/B6 the "
       "first 44 of each 45, B7 all 180, levels in order), replay_order(seed); x, theta*, responses (emu: default_rng([54, K]) "
       "by row id) of those rows; info v55; no calibration row or id 179 in a batch", good, ", ".join(sorted(set(notes))))
    lens = {arm: sorted({sg["len"] for sg in R.make_real_stream(p, 999, b, row_split="v55", split_id=950,
                                                                 response=resp).segments}) for arm, (p, b, resp) in S.ARMS.items()}
    ok("... segments of 6 + 3 batches (20 rows), 11 (4 rows, replay), 45 (plant1)", lens == dict(B3=[3, 6], B4=[3, 6], B5=[11], B6=[11],
                                                                                              B7=[45]), str(lens))
    st0 = R.make_real_stream(RP, 999, 4, row_split="v55", split_id=957, response="emu")
    good = True
    for v in R.EMU_CORR:
        st = R.make_real_stream(RP, 999, 4, row_split="v55", split_id=957, response="emu", corr=v)
        good &= st.label == st0.label and st.segments == st0.segments and st.fam.corr_a == R.emu_corr(v, 999, 957, "emu")[0]
        good &= {k: x for k, x in st.info.items() if k != "emu_corr"} == st0.info and all(
            np.array_equal(p[k], q[k]) for p, q in zip(st.batches, st0.batches) for k in ("x", "y", "th")) and all(
            p["rows"] == q["rows"] for p, q in zip(st.batches, st0.batches))
    ok("every version: the same rows, responses, label and info (apart from emu_corr); only a differs", good)
    bad = lambda f, *w: refused(f, *w)
    ok("refused: v55 for plant0, plant1 at 20 rows, plant1-replay at 10 rows; without its split id; the frame without its "
       "duplicate pair", bad(lambda: R.make_real_stream("plant0", 999, 4, row_split="v55", split_id=950), "plant1 and plant1-replay")
       and bad(lambda: R.make_real_stream("plant1", 999, 20, row_split="v55", split_id=950), "v55 is for", "plant1 at 20")
       and bad(lambda: R.make_real_stream(RP, 999, 10, row_split="v55", split_id=950), "not plant1-replay at 10")
       and bad(lambda: R.make_real_stream(RP, 999, 20, row_split="v55"), "needs --split_id")
       and bad(lambda: R.make_real_stream(RP, 999, 20, row_split="v56", split_id=950), "orig, hist, rev, both, v55")
       and _raises(lambda: R.v55_check_frame(d.drop(index=179).reset_index(drop=True)), AssertionError))


def _raises(f, exc) -> bool:
    try:
        f()
    except exc:
        return True
    return False


# ------------------------------------------------------------------------------------------------ the value of a
def t_value():
    emu, d = R.emulator(), R.plant_frame(1)
    X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
    TH = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
    yr = emu.y_s(d["NetRevenue"].to_numpy(float))
    f = {}
    for l in range(6):                                    # y_sim per level (the rows of a level at its theta*)
        f.update({200 * l + i: float(v) for i, v in enumerate(emu.y_sim(X[200 * l:200 * l + 200], [float(TH[200 * l])])[0])})
    good, seen = True, []
    for s, K in ((999, 950), (999, 953), (998, 959), (999, 960)):
        rows = hand_rows(s, K)
        for resp in ("real", "emu"):
            if resp == "real":
                y = {r: float(yr[r]) for r in f}
            else:
                e = np.random.default_rng([54, K]).standard_normal(1200)
                y = {r: f[r] + 0.10 * float(e[r]) for r in f}
            for v, levels in (("V0", ()), ("V15", (20, 25, 30)), ("V20", (15, 25, 30)), ("V25", (15, 20, 30)),
                              ("V30", (15, 20, 25)), ("Vall", (15, 20, 25, 30))):
                ids = sorted(r for L in levels for r in rows[L // 5 - 1][0])
                a, rec = R.emu_corr(v, s, K, resp)
                if not ids:
                    good &= a == 0.0 and rec["rbar"] is None and rec["N"] == 0 and rec["rows"] == [] and rec["levels"] == []
                    continue
                rbar = sum(y[r] - f[r] for r in ids) / len(ids)
                m = abs(rbar) - 0.10 / math.sqrt(len(ids))
                want = (m if rbar > 0 else -m) if m > 0 else 0.0
                good &= abs(a - want) < 1e-12 and abs(rec["rbar"] - rbar) < 1e-12 and rec["N"] == len(ids) == 20 * len(levels)
                good &= rec["rows"] == ids and rec["levels"] == list(levels) and rec["a"] == a and rec["response"] == resp
                good &= abs(rec["thr"] - 0.10 / math.sqrt(len(ids))) < 1e-15 and rec["cal_block"] == K % 10
                good &= rec.get("rng") == ([54, K] if resp == "emu" else None)
                good &= S.a_of(ids, resp, K)[0] == a
                seen.append((resp, v, a))
    ok("a = sign(rbar) max(|rbar| - 0.10 / sqrt(N), 0), rbar over the calibration rows of the version's levels (N = 60 or 80), "
       "by loops for every version, real and synthetic responses (y_sim per level), several seeds and splits; V0: none", good)
    real = [a for r, v, a in seen if r == "real" and v != "V0"]
    emu_ = [a for r, v, a in seen if r == "emu" and v != "V0"]
    ok("... the real a all positive (the emulator low at 15-30 min), the synthetic ones small, many 0",
       all(a > 0 for a in real) and max(abs(a) for a in emu_) < 0.03 and sum(a == 0.0 for a in emu_) >= 3,
       f"real {min(real):+.4f} .. {max(real):+.4f}; synthetic zero {sum(a == 0.0 for a in emu_)} of {len(emu_)}")
    good = True
    for K in (950, 960):                                  # the same block (j = 0): the same real a, another synthetic one
        good &= R.emu_corr("V25", 999, K, "real")[0] == R.emu_corr("V25", 999, 950, "real")[0]
    good &= R.emu_corr("V25", 999, 950, "emu")[0] != R.emu_corr("V25", 999, 960, "emu")[0] or R.emu_corr(
        "V25", 999, 950, "emu")[0] == 0.0
    good &= R.emu_corr("V25", 999, 951, "real")[0] != R.emu_corr("V25", 999, 950, "real")[0]
    ok("real a: a function of the seed and the block (K and K + 10 alike, another block not); synthetic: of K", good)
    p = R.make_real_stream(RP, 999, 20, row_split="v55", split_id=953, response="real", corr="V20").fam
    a = R.emu_corr("V20", 999, 953, "real")[0]
    mins = [3.0, 11.99, 12.0, 12.5, 13.5, 14.999, 15.0, 15.01, 20.0, 21.0]
    TH = (np.array(mins) - p.err_zero) / p.err_scale
    ok("d(theta) at theta = 3 ... 21 min: a clip((theta - 12) / 3, 0, 1) by hand (0 up to 12 min, a from 15 min)", np.allclose(
        p.corr(TH[:, None]), [d_hand(a, m) for m in mins], rtol=0, atol=1e-15) and p.corr(TH)[0] == 0.0 and p.corr(TH)[-1] == a)
    ok("refused: an unknown version, a response that is not one, no split id", refused(lambda: R.emu_corr("V35", 999, 950), "V0, V15")
       and refused(lambda: R.emu_corr("V15", 999, 950, "fake"), "real, emu") and refused(lambda: R.emu_corr("V15", 999, None),
                                                                                      "--split_id"))


# ------------------------------------------------------------------------------------------------ where d acts
def offset(prob, a: float, corr: float):
    """The problem whose simulator is y_sim - a clip((theta - 12) / 3, 0, 1) at the theta of each row of TH (a known
    theta-dependent offset, written here), with the correction amplitude corr; inner = the unshifted problem."""
    s = copy.copy(prob)
    s.inner, s.corr_a = prob, float(corr)
    s.ysim = lambda X, TH: prob.ysim(X, TH) - a * np.clip((minutes(prob, TH) - 12.0) / 3.0, 0.0, 1.0)
    return s


def t_paths():
    st = R.make_real_stream(RP, 999, 20, row_split="v55", split_id=954, response="emu")
    p0 = st.fam
    pa = copy.copy(p0)
    pa.corr_a = 0.07
    bt = st.batches[7]
    x, y = bt["x"], bt["y"]
    TH = ((np.array([3.0, 8.0, 12.0, 12.6, 13.2, 13.8, 14.4, 15.0, 18.0, 21.0]) - p0.err_zero) / p0.err_scale)[:, None]
    t_min = minutes(p0, TH)[:, 0]
    ys, ls = p0.ysim(x, TH), D.lik_sim(pa, x, TH)
    ok("lik_sim = y_sim(x, theta) + d(theta) at each particle's theta (rows) for every observation (columns), by loops; "
       "without a the simulator's own array", all(abs(ls[j][i] - ys[j][i] - d_hand(0.07, t_min[j])) < 1e-12
                                                   for j in range(len(TH)) for i in range(len(y)))
       and len({round(d_hand(0.07, t), 9) for t in t_min}) == 6 and D.lik_sim(p0, x, TH).tobytes() == ys.tobytes()
       and float(np.max(np.abs(ls - ys))) > 0.06)
    good = True
    grid = np.linspace(p0.lo[0], p0.hi[0], 1201)
    yg, gm = p0.ysim(x, grid[:, None]), minutes(p0, grid[:, None])[:, 0]
    for prob, a in ((p0, 0.0), (pa, 0.07)):
        mse = min(sum((y[i] - yg[g][i] - d_hand(a, gm[g])) ** 2 for i in range(len(y))) for g in range(len(grid)))
        good &= abs(D.min_sse(prob, x, y) - mse) < 1e-12 * max(1.0, mse)
        pf = D.ThetaPF(prob, prob.sigma_floor, "floor", M=8, seed=(1,))
        pf.add_batch(x, y, D.min_sse(prob, x, y), 1.0)
        s2 = max(prob.sigma_floor ** 2, mse / len(y))
        hand = [-0.5 * sum((y[i] - ys[j][i] - d_hand(a, t_min[j])) ** 2 for i in range(len(y))) / s2 for j in range(len(TH))]
        good &= np.allclose(pf.loglik(0, TH), hand, rtol=1e-12, atol=1e-12)
        ll, sv = B.Borrow._ll(pf, 0, TH)
        good &= np.array_equal(ll, pf.loglik(0, TH)) and np.allclose(sv, ys + np.array([[d_hand(a, t)] for t in t_min]), rtol=0,
                                                                       atol=1e-12)
    ok("min SSE (grid of 1201 thetas, hence s_t^2), the fuser's log likelihood and the borrow filters' likelihood with y_sim + "
       "d(theta of the particle), by loops", good)
    P = p0.eval_points(64)
    cm = D.mc_scale_for(p0, P, "auto")[0]
    m0, m1 = D.MeanCurves(p0, P, scale=cm), D.MeanCurves(pa, P, scale=cm)
    ok("retrieval without d: response scale, mean curves and their GP bit for bit with and without the correction",
       D.mc_scale_for(pa, P, "auto") == D.mc_scale_for(p0, P, "auto") and all(
           m0.mean(c["x"], c["y"]).tobytes() == m1.mean(c["x"], c["y"]).tobytes() for c in st.batches[:12])
       and all(np.array_equal(B.gp_fit(m0, b["x"], b["y"])[k], B.gp_fit(m1, b["x"], b["y"])[k]) for b in st.batches[:3]
               for k in ("mu", "C", "mbar")))
    calls = T4.sim_calls()
    ok("the simulator is called outside lik_sim only by the mean curves (and their scale and GP), the true-curve distances "
       "and dim_real's printed facts (as v5.4); d only through lik_sim (PlantProblem.corr)", calls == {
           "dim_screen": ["MeanCurves.__init__", "MeanCurves.mean", "lik_sim", "response_S"],
           "dim_borrow": ["Borrow.setup", "gp_fit"], "dim_real": ["facts"]} and _corr_calls() == {"dim_screen": ["lik_sim"]},
       str(calls))
    u = T4.screen(st, p0)
    with T4.inner_curves():
        cor, bia = T4.screen(st, offset(p0, 0.1, 0.1)), T4.screen(st, offset(p0, 0.1, 0.0))
    js = lambda z: json.dumps(D._clean(z))
    nt = lambda r: dict(r, borrow={k: x for k, x in r["borrow"].items() if k != "truth"})
    ok("a simulator y_sim - 0.1 clip((theta - 12) / 3, 0, 1) with --emu_corr's d of a = 0.1 (retrieval on the unbiased curves) = "
       "the unbiased simulator: every estimate, posterior, entrance law, no_hist, pred, pmix, mix and fc_se number of the record "
       "(to 1e-9), all rules of v5.4's path check; the true-curve distances (the offset simulator's own, no d) those of the "
       "uncorrected run, bit for bit", T4.close(nt(u), nt(cor)) and set(u["borrow"]["rules"]) == set(T4.PATH_RULES)
       and len(u["borrow"]["calib"]["entrance"][V]["mean"]) > 0 and js(cor["borrow"]["truth"]) == js(bia["borrow"]["truth"])
       and js(cor["borrow"]["truth"]) != js(u["borrow"]["truth"]))
    bias = lambda r, lv: np.mean([m - t for m, t in zip(r["borrow"]["calib"]["res"][V]["flat"]["mean"], r["borrow"]["calib"]["theta"])
                                  if t == lv])
    ok("... the same offset uncorrected biases the posteriors at 15-30 min (flat's mean moves by more than 0.3 min at 20 min)",
       abs(bias(bia, 20.0) - bias(u, 20.0)) > 0.3 and abs(bias(cor, 20.0) - bias(u, 20.0)) < 1e-9,
       f"{bias(u, 20.0):+.3f} -> {bias(bia, 20.0):+.3f} min")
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
    two = SimpleNamespace(dth=2, lo=np.zeros(2), hi=np.ones(2), corr_a=0.1)
    ok("min SSE of a 2-D theta refuses d (the correction is for the 1-D PlantSim theta)",
       _raises(lambda: D.min_sse(two, np.zeros((3, 2)), np.zeros(3)), ValueError))


def _corr_calls() -> dict:
    """{module: functions that call .corr(...)} of dim_screen, dim_borrow, dim_real (AST)."""
    import ast
    out = {}
    for mod in (D, B, R):
        tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
        names = set()

        def walk(node, where):
            for ch in ast.iter_child_nodes(node):
                w = f"{where}.{ch.name}".strip(".") if isinstance(ch, (ast.FunctionDef, ast.ClassDef)) else where
                if isinstance(ch, ast.Call) and isinstance(ch.func, ast.Attribute) and ch.func.attr == "corr":
                    names.add(where)
                walk(ch, w)
        walk(tree, "")
        if names:
            out[mod.__name__.split(".")[-1]] = sorted(names)
    return out


# ------------------------------------------------------------------------------------------------ V0 and the command line
def t_v0():
    base = "--seeds 999 --split_id 955 " + ARGS["B3"] + " " + SMALL.replace("64", "96")
    (a, ta), (b, tb) = cli(base), cli(base + " --emu_corr V0")
    e = b["real_info"].pop("emu_corr")
    av = [a.pop("argv"), b.pop("argv")]
    ok("--emu_corr V0 = the stream without --emu_corr: the record (key order included, run times and command line apart) and "
       "the printed text apart from the header's correction", json.dumps(strip(a)) == json.dumps(strip(b)) and e["a"] == 0.0
       and e["N"] == 0 and av[1][:-2] == av[0][:-2] + ["--emu_corr", "V0"]
       and _mask(ta) == _mask(tb).replace(", emulator correction V0: none (a = 0)", "")
       and ", emulator correction V0: none (a = 0)" in tb.splitlines()[0])
    k0 = next(K for K in range(950, 1000) if R.emu_corr("V30", 999, K, "emu")[0] == 0.0 and R.emu_corr("V15", 999, K, "emu")[0])
    base = f"--seeds 999 --split_id {k0} " + ARGS["B4"] + " " + SMALL
    (c, _), (z, _), (n, _) = cli(base + " --emu_corr V0"), cli(base + " --emu_corr V30"), cli(base + " --emu_corr V15")
    ok(f"a version whose a is 0 (V30 of B4 at K {k0}): every number of V0; a version with a not 0 (V15): flat's errors not, "
       "the queries (retrieval), true-curve distances, stream number and label still", json.dumps(strip(_no_corr(c)))
       == json.dumps(strip(_no_corr(z))) and z["real_info"]["emu_corr"]["a"] == 0.0 and z["real_info"]["emu_corr"]["N"] == 60
       and n["borrow"]["res"][V]["flat"]["mae"] != c["borrow"]["res"][V]["flat"]["mae"]
       and (n["queries"], n["borrow"]["truth"], n["sid"], n["label"]) == (c["queries"], c["borrow"]["truth"], c["sid"], c["label"])
       and S.versions({"V0": c, "V30": z, "V15": n}) == [])


def _no_corr(r: dict) -> dict:
    """The record without its correction and command line."""
    r = copy.deepcopy(r)
    r["real_info"].pop("emu_corr"), r.pop("argv")
    return r


def _mask(t: str) -> str:
    return re.sub(r"(seconds |; )[\d.]+( s\))?", r"\1T\2", t)


def t_cli():
    good, notes = True, []
    for i, arm in enumerate(S.ARMS):
        K = 961 + i
        v = ("V15", "V20", "V25", "V30", "Vall")[i]
        r, t = cli(f"--seeds 999 --split_id {K} {ARGS[arm]} {SMALL} --emu_corr {v}")
        a, e = R.emu_corr(v, 999, K, S.ARMS[arm][2])
        geo = S.geometry(999, K)
        chk = S.check(r, arm, 999, K, v)
        good &= chk == ["M (64, 64) (expected (1024, 1024))"] and S.contents(r, S.design(arm, 999)) == []
        good &= S.layout(r, arm, 999, K, geo) == [] and S.correction(r, arm, K, v, geo) == [] and r["real_info"]["emu_corr"] == e
        h = t.splitlines()[0]
        good &= f"calibration block {K % 10}" in h and f"emulator correction {v}: a {a:+.6f}" in h
        good &= ("[SYNTHETIC RESPONSE]" in h) == (S.ARMS[arm][2] == "emu")
        notes.append(f"{arm} {v} a {a:+.4f}")
    ok("each arm (B3-B7, small runs): the summary's checks accept the record (settings apart from M, queries and laws of the "
       "design, rows, correction recomputed); real_info and header name the block and a", good, "; ".join(notes))
    ok("refused: --emu_corr without --real, without --row_split v55, with --emu_intercept, with --retrieval_only, an unknown "
       "version; --row_split v55 without --split_id", all(refused(lambda: D.main(x.split()), *w) for x, w in (
           ("--emu_corr V15", ("PlantSim",)), ("--dx 2 --dtheta 2 --emu_corr V15", ("PlantSim",)),
           ("--real plant1-replay --real_batch 20 --row_split both --split_id 950 --emu_corr V15", ("--row_split v55",)),
           ("--real plant1-replay --real_batch 20 --split_id 950 --emu_corr V15", ("--row_split v55",)),
           (ARGS["B3"] + " --split_id 950 --emu_corr V15 --emu_intercept", ("--emu_intercept",)),
           (ARGS["B3"] + " --split_id 950 --emu_corr V15 --retrieval_only", ("--retrieval_only",)),
           (ARGS["B3"] + " --split_id 950 --emu_corr V35", ("V0, V15, V20, V25, V30, Vall",)),
           (ARGS["B3"] + " --emu_corr V15", ("--split_id",)))))


# ------------------------------------------------------------------------------------------------ launcher
def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s05_v55_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    ok("defaults: 5 workers, arms B3-B7, versions V0 V15 V20 V25 V30 Vall", "WORKERS=${BRPC_V55_WORKERS:-5}" in text
       and "ARMS=${BRPC_V55_ARMS:-B3 B4 B5 B6 B7}" in text and "VERSIONS=${BRPC_V55_VERSIONS:-V0 V15 V20 V25 V30 Vall}" in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        out, log = root / S.DIR, root / "figs/recall/logs/s05_v55_run.log"
        rc = go(fail="B6_s1051_k117_Vall.json", BRPC_V55_ARMS="B3 B6", BRPC_V55_VERSIONS="V0 Vall", BRPC_V55_WORKERS="4").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (a, _, _, v), n in S.runs().items() if a in ("B3", "B6") and v in ("V0", "Vall")}
        ok("BRPC_V55_ARMS, BRPC_V55_VERSIONS: the runs of those arms and versions (120); a failed run is logged MISSING and gives "
           "exit code 1", rc == 1 and want - got == {"B6_s1051_k117_Vall"} and got < want and len(want) == 120
           and "DONE B6_s1051_k117_Vall rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "B3_s1050_k100_V0.json").stat().st_mtime_ns
        rc = go(BRPC_V55_WORKERS="4").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        ok("all arms and versions: the 900 runs of the specification, finished ones skipped, exit code 0",
           rc == 0 and set(got) == set(S.runs().values()) and len(got) == 900
           and (out / "B3_s1050_k100_V0.json").stat().st_mtime_ns == keep and log.read_text().count("DONE B6_s1051_k117_Vall") == 2
           and "workers 4" in log.read_text() and "runs 900 " in log.read_text())
        bad = []
        for (a, s, k, v), n in S.runs().items():
            w = (f"-m calib.recall.dim_screen {ARGS[a]} --split_id {k} --seeds {s} --emu_corr {v} --s2 floor --particles 1024 "
                 f"--M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow {RULES} --calib --json {S.DIR}/{n}.json")
            bad += [n] if got[n].strip() != w else []
        ok("... each with its arm, seed, split id K = 100 + 10 (seed - 1050) + j, version and the settings of v5.3 (no "
           "--emu_intercept)", not bad and sorted({k for _, _, k, _ in S.runs()}) == list(range(100, 130)), " ".join(bad[:3]))
        for env, w in ((dict(BRPC_V55_ARMS="B3 A3"), "A3"), (dict(BRPC_V55_VERSIONS="V0 V35"), "V35")):
            r = go(**env)
            ok(f"an arm or version that is not one of v5.5 ({w}): nothing started", r.returncode == 1 and w in r.stderr
               and log.read_text().count("START") == 2)


# ------------------------------------------------------------------------------------------------ summary
DEV_SEEDS, DEV_IDS = (997, 998, 999), (950, 951)
_ST: dict = {}


def stream_of(arm: str, s: int, k: int) -> tuple:
    """(label, info, batches) of the arm's stream (dim_real)."""
    if (arm, s, k) not in _ST:
        p, b, resp = S.ARMS[arm]
        st = R.make_real_stream(p, s, b, row_split="v55", split_id=k, response=resp)
        _ST[arm, s, k] = (st.label, st.info, len(st.batches))
    return _ST[arm, s, k]


def fake(arm: str, s: int, k: int, v: str) -> dict:
    """A record with the fields the summary reads: the stream's info (dim_real) with its correction (dim_real.emu_corr), the
    queries and laws of the design; values from the stream's numbers (the same in every version), moved by the version where
    its a is not 0 (by version and level)."""
    p, b, resp = S.ARMS[arm]
    label, info, T = stream_of(arm, s, k)
    a, ec = R.emu_corr(v, s, k, resp)
    w = S.design(arm, s)
    iv = S.VERSIONS.index(v) if a != 0.0 else 0
    rng = np.random.default_rng([ord(arm[1]), s, k])
    lab, nq = w.labels, len(w.queries)
    qlev = [LEV[lab[g]] for g, _, _ in w.queries]
    base = 0.3 + 0.4 * rng.random(nq)
    eff = [1.0 - 0.01 * iv - 0.03 * iv * (L >= 15) for L in qlev]
    err = {r: [float(x * (1.0 + 0.1 * j + 0.02 * (g % 3)) * e) for g, (x, e) in enumerate(zip(base, eff))]
           for j, r in enumerate(Z.RULES)}

    def law(theta, j):
        n = len(theta)
        b0, sd0, u = rng.normal(0, 0.6, n), 0.4 + 0.4 * rng.random(n), rng.random(n)
        mean = [t + x - 0.08 * iv * (t >= 15) - 0.01 * iv * (u_ < 0.3) for t, x, u_ in zip(theta, b0, u)]
        sd = [x * (1 + 0.02 * iv) for x in sd0]
        lo, hi = [m - 1.96 * x for m, x in zip(mean, sd)], [m + 1.96 * x for m, x in zip(mean, sd)]
        return dict(mean=mean, sd=sd, q025=lo, q975=hi, cov=[int(l_ <= t <= h and t < 30) for l_, t, h in zip(lo, theta, hi)],
                    pit=[1.0 if t >= 30 else 0.5 * (1 + math.erf((t - m) / (x * math.sqrt(2)))) for t, m, x in zip(theta, mean, sd)])
    th = [float(L) for L in qlev]
    laws = dict(zip(("seg", "reg", "pos"), map(list, zip(*w.laws))), theta=[float(LEV[r]) for _, r, _ in w.laws])
    cal = {r: law(th, j) for j, r in enumerate(B.CALIB_RULES)}
    ent = law(laws["theta"], 9)
    Q = dict(n=[n for _, n, _ in w.queries], visit=[x for _, _, x in w.queries], seg=[g for g, _, _ in w.queries],
             k=[(i * 7 + k) % 5 for i in range(nq)])
    return dict(version="v4.4 dim screen", label=label, seed=s, sid=7 * s + k, T=T, horizon=6, M=1024, M_query=1024, kappa=4.0,
                eval="sobol", n_eval=64, case=dict(problem=p, batch=b), mc_scale=dict(mode="auto"), settings=D.load_settings(),
                variants=[dict(name=V, s2="floor", cov="none", kappa=4.0)], real_info=dict(copy.deepcopy(info), emu_corr=ec),
                queries=Q, res={V: {"flat": dict(mae=err["flat"])}},
                borrow=dict(version="v5.2 borrow", rules=list(Z.RULES), res={V: {r: dict(mae=e) for r, e in err.items()}},
                            truth=dict(dtrue_all=[0.01 * i for i in range(nq)]),
                            calib=dict(theta=th, laws=laws, res={V: cal}, entrance={V: ent})))


def by_loop(J: dict, arm: str, rule: str, scope, what: str, which: str) -> dict:
    """{seed: [the run's value]} of the assembly which (summarize_v55.PLAN: the version of each query's level) by loops over the
    records J {(arm, seed, K, version): record}."""
    out = {}
    for s in DEV_SEEDS:
        for k in DEV_IDS:
            r0 = J[arm, s, k, "V0"]
            Q, lab, c0 = r0["queries"], r0["real_info"]["labels"], r0["borrow"]["calib"]
            lev = [5 * lab[g] + 5 for g in Q["seg"]]
            rec = lambda L: J[arm, s, k, S.PLAN[which][L]]
            inn = lambda L: L != 30 if scope == "all" else L == scope
            mean = lambda u: sum(u) / len(u) if u else math.nan
            if what in ("mae", "rev", "first", "gain"):
                def m(rl, vis):
                    return mean([rec(lev[i])["borrow"]["res"][V][rl]["mae"][i] for i in range(len(lev)) if Q["n"][i] <= 3
                                 and (scope == "all" or lev[i] == scope) and vis in ("all", Q["visit"][i])])
                v = m("flat", "rev") - m(rule, "rev") if what == "gain" else m(rule, {"mae": "all", "rev": "rev",
                                                                                      "first": "first"}[what])
            elif rule == "entrance":
                L = c0["laws"]
                u = []
                for i in range(len(L["seg"])):
                    lv = 5 * L["reg"][i] + 5
                    if inn(lv):
                        x = rec(lv)["borrow"]["calib"]["entrance"][V]
                        u.append(x["mean"][i] - L["theta"][i] if what == "bias" else x[what][i])
                v = mean(u)
            else:
                u = []
                for i in range(len(lev)):
                    if inn(lev[i]):
                        x = rec(lev[i])["borrow"]["calib"]["res"][V][rule]
                        u.append(x["mean"][i] - c0["theta"][i] if what == "bias" else x[what][i])
                v = mean(u)
            out.setdefault(s, []).append(v)
    return out


TQ = {1: 12.706204736174698, 2: 4.302652729911275}       # 0.975 quantiles of t with 1 and 2 degrees of freedom


def flip(x) -> float:
    """The exact two-sided sign-flip p of mean 0, by enumerating the sign patterns."""
    import itertools
    tot = abs(sum(x))
    pats = list(itertools.product((1, -1), repeat=len(x)))
    return sum(abs(sum(s * v for s, v in zip(p, x))) >= tot - 1e-9 * sum(abs(v) for v in x) for p in pats) / len(pats)


def io_main(args) -> str:
    """The printed text of summarize_v55.main(args)."""
    with redirect_stdout(io.StringIO()) as out:
        S.main(args)
    return out.getvalue()


def t_summary():
    near = lambda x, y: (x is None and not math.isfinite(y)) or (x is not None and math.isfinite(y) and abs(x - y) < 1e-9)
    ok("the study's names: 900 runs, <arm>_s<seed>_k<K>_<version> with K = 100 + 10 (seed - 1050) + j",
       len(S.runs()) == 900 and S.runs()["B6", 1051, 117, "V25"] == "B6_s1051_k117_V25"
       and {k for _, s, k, _ in S.runs() if s == 1052} == set(range(120, 130)))
    with tempfile.TemporaryDirectory() as td:
        ok("the study's set is checked complete first (here: none there): no seed of the study is read or run",
           refused(lambda: S.main(["--dir", td, "--out", f"{td}/o"]), "900 of 900 runs missing", "B3_s1050_k100_V0")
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
        v5 = lambda **kw: (lambda r: r["real_info"]["v55"].update(kw))
        J0 = J["B3", 997, 950, "V25"]
        a0 = J0["real_info"]["emu_corr"]["a"]
        lv = lambda L, key, f: (lambda r: r["real_info"]["v55"]["levels"][L].update({key: f(r["real_info"]["v55"]["levels"][L][key])}))
        swap = lambda x: [x[1], x[0]] + x[2:]
        cal15 = J0["real_info"]["v55"]["levels"]["15"]["cal"]
        ok("settings: another version, the intercept on, another row split, split id, response, particles, rules, settings block",
           all(stops("B3_s997_k950_V25", f, "B3_s997_k950_V25.json is not that run", w) for f, w in (
               (ec(version="V20"), "emu_corr V20 (expected V25)"),
               (lambda r: r["real_info"].update(emu_intercept=dict(c=0.02)), "emu_intercept True"),
               (lambda r: r["real_info"].update(row_split="both"), "split both"),
               (lambda r: r["real_info"].update(split_id=951), "K 951"),
               (lambda r: r["real_info"].update(response="emu"), "response emu"),
               (lambda r: r.update(M=512), "M (512, 1024)"), (lambda r: r["borrow"]["rules"].pop(), "rules"),
               (lambda r: r["settings"].update(wflat=0.1), "settings"))))
        ok("layout: calibration ids, screening ids or their order, the batches' rows, the block, the chunks, the discarded "
           "duplicate; a calibration row or id 179 screened", all(stops("B3_s997_k950_V25", f, w) for f, w in (
               (lv("15", "cal", lambda x: x[:-1] + [x[-1] + 1]), "calibration ids of 15 min"),
               (lv("25", "screen", swap), "screening ids of 25 min"), (lv("5", "screen", lambda x: x[:-1] + [179]), "screening ids of 5 min"),
               (lambda r: r["real_info"]["v55"].update(rows=swap(r["real_info"]["v55"]["rows"])), "row ids of the batches"),
               (v5(cal_block=1), "cal_block 1"), (v5(chunks=[[0, 120], [120, 80]]), "chunks"), (v5(dropped=[]), "dropped"),
               (lambda r: r["real_info"]["v55"].update(rows=r["real_info"]["v55"]["rows"][:-1] + [cal15[0]]),
                "a calibration row, the discarded duplicate"),
               (lambda r: r["real_info"]["v55"].update(rows=r["real_info"]["v55"]["rows"][:-1] + [179]),
                "a calibration row, the discarded duplicate"))))
        rows20 = J["B3", 997, 950, "V15"]["real_info"]["emu_corr"]["rows"]
        ok("correction: a off by 1e-6, rbar off, the rows of other levels, N, the levels, the response; V0 with rows or a; none",
           all(stops(n, f, n, w) for n, f, w in (
               ("B3_s997_k950_V25", ec(a=a0 + 1e-6), "(recomputed"), ("B3_s997_k950_V25", ec(a=-a0), "(recomputed"),
               ("B3_s997_k950_V25", ec(rbar=0.5), "rbar 0.5"), ("B3_s997_k950_V25", ec(rows=rows20), "correction rows"),
               ("B3_s997_k950_V25", ec(N=80), "N 80 (expected 60)"), ("B3_s997_k950_V25", ec(levels=[15, 20]), "levels"),
               ("B5_s999_k951_Vall", ec(response="emu"), "response emu"), ("B4_s998_k950_V0", ec(rows=rows20), "correction rows"),
               ("B4_s998_k950_V0", ec(a=0.01), "a 0.01 (recomputed 0.0)"),
               ("B7_s999_k950_V30", lambda r: r["real_info"].pop("emu_corr"), "emu_corr None (expected V30)"))))
        ok("... a off by 1e-12: accepted (tolerance 1e-9)", not stops("B3_s997_k950_V25", ec(a=a0 + 1e-12), "summarize_v55")
           and Path(td, "out/tables.md").is_file())
        nm = lambda key: f"{key[0]}_s{key[1]}_k{key[2]:03d}_{key[3]}"
        z0 = next(key for key, r in J.items() if key[3] != "V0" and r["real_info"]["emu_corr"]["a"] == 0.0)
        n0 = next(key for key, r in J.items() if key[3] != "V0" and r["real_info"]["emu_corr"]["a"] != 0.0)
        flat0 = J[n0[:3] + ("V0",)]["borrow"]["res"][V]["flat"]["mae"]
        ok("versions: the stream number, real_info, queries (retrieval), true-curve distances other than V0's; a = 0 with "
           "other numbers; a not 0 with V0's flat errors; the same stream twice", all(stops(n, f, w) for n, f, w in (
               ("B3_s998_k950_V20", lambda r: r.update(sid=1), "V20: stream number differs from V0"),
               ("B3_s998_k950_V20", lambda r: r["real_info"].update(extra=1), "real_info apart from emu_corr"),
               ("B3_s998_k950_V20", lambda r: r["queries"]["k"].__setitem__(3, 9), "queries (retrieval)"),
               ("B3_s998_k950_V20", lambda r: r["borrow"]["truth"]["dtrue_all"].__setitem__(0, 9.0), "true-curve distances"),
               (nm(z0), lambda r: r["borrow"]["res"][V]["wflat:0.25"]["mae"].__setitem__(0, 0.123), "a = 0 but its numbers"),
               (nm(n0), lambda r: r["borrow"]["res"][V]["flat"].update(mae=flat0), "no correction applied"),
               ("B3_s998_k951_V0", lambda r: r["borrow"]["res"][V].update(J["B3", 998, 950, "V0"]["borrow"]["res"][V]),
                "B3_s998_k950_V0 and B3_s998_k951_V0 are the same stream"))), f"a = 0: {nm(z0)}")
        ok("... a of a real arm other than another real arm's of the same split and version (the recomputation set aside)",
           _a_differs(d, args, "B5_s999_k950_V20"))
        ok("contents: a null or impossible value, a query gone, a law gone, the batch count", all(
            stops("B6_s999_k951_Vall", f, w) for f, w in (
                (lambda r: r["borrow"]["calib"]["res"][V]["wflat:0.25"]["pit"].__setitem__(2, None), "missing or non-finite"),
                (lambda r: r["borrow"]["calib"]["entrance"][V]["cov"].__setitem__(1, 0.5), "impossible"),
                (lambda r: [x.pop() for x in r["queries"].values()], "queries"),
                (lambda r: [x.pop() for x in r["borrow"]["calib"]["laws"].values()], "entrance laws"),
                (lambda r: r.update(T=r["T"] + 1), "batches"))))
        out = io_main(args)
        js = json.loads(Path(td, "out/summary.json").read_text(encoding="utf-8"))
        md = Path(td, "out/tables.md").read_text(encoding="utf-8")
    ok("tables.md is printed and written, marked as a development set; B4 and B6 flagged", md in out and md.startswith("# v5.5")
       and "DEVELOPMENT SET" in md and js["development"] and all(f"### {a} [SYNTHETIC RESPONSE]" in md for a in ("B4", "B6")))
    bad, P, P2 = [], js["measures"], js["secondary"]
    for which, PP in (("primary", P), ("secondary", P2)):
        for a in S.ARMS:
            for rule in (("wflat:0.25", "flat", "original", "entrance") if which == "primary" else ("wflat:0.25", "entrance")):
                for scope in ("all", 5, 10, 15, 25, 30):
                    for what in (("cov", "pit", "bias", "sd") if rule == "entrance" else ("mae", "rev", "first", "gain", "cov", "pit",
                                                                                          "bias") if rule != "flat" else ("mae", "rev", "pit")):
                        m = PP[a][rule][str(scope)][what]
                        x, y = by_loop(J, a, rule, scope, what, which), by_loop(J, a, rule, scope, what, "baseline")
                        dd = {s: [u - w for u, w in zip(x[s], y[s]) if math.isfinite(u - w)] for s in x}
                        sm = [np.mean(v) for v in dd.values() if v]
                        mean = lambda o: np.mean([np.mean([u for u in v if math.isfinite(u)]) for v in o.values()
                                                  if any(math.isfinite(u) for u in v)] or [math.nan])
                        good = near(m["cor"], mean(x)) and near(m["base"], mean(y)) and m["d"]["n"] == len(sm)
                        good &= not sm or (near(m["d"]["mean"], np.mean(sm)) and all(
                            near(m["d"]["v"][str(s)], np.mean(v)) for s, v in dd.items() if v)
                            and (len(sm) < 2 or near(m["d"]["hi"], np.mean(sm) + TQ[len(sm) - 1] * np.std(sm, ddof=1)
                                                     / math.sqrt(len(sm))) and near(m["d"]["p"], flip(sm))))
                        bad += [] if good else [(which, a, rule, scope, what)]
                if rule not in ("flat", "entrance"):
                    for scope in ("all", 20):
                        r = PP[a][rule][str(scope)]["ratio"]
                        q = [[np.mean([u for u in v if math.isfinite(u)]) for v in by_loop(J, a, x, scope, "first", wh).values()
                              if any(math.isfinite(u) for u in v)] for wh in (which, "baseline") for x in (rule, "flat")]
                        w = [np.mean(v) for v in q]
                        if not (near(r["cor"], w[0] / w[1]) and near(r["base"], w[2] / w[3]) and near(r["d"], w[0] / w[1] - w[2] / w[3])):
                            bad.append((which, a, rule, scope, "ratio"))
    ok("assembled by loops (corrected: V15 ... V30 at their level, Vall at 5 and 10 min; secondary: Vall; baseline V0): MAE, "
       "revisits, first visits, gain, ratio, coverage, PIT, bias, sd, the entrance laws, the paired Delta with its seed means, "
       "interval and p, per scope (all = theta* < 30 for the laws)", not bad, str(bad[:4]) if bad else "5 arms, 6 scopes")
    good = True
    for resp, arm in (("real", "B5"), ("emu", "B6")):
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                good &= js["a"][resp]["runs"][f"{s}_{k}"] == {v: J[arm, s, k, v]["real_info"]["emu_corr"]["a"] for v in S.VERSIONS}
                good &= js["a"][resp]["runs"][f"{s}_{k}"] == {v: R.emu_corr(v, s, k, resp)[0] for v in S.VERSIONS}
    ok("a per run and version, real (B3, B5, B7) and synthetic (B4, B6)", good)
    emu, fr = R.emulator(), R.plant_frame(1)
    X = emu.x_s(fr[list(R.X_COLS)].to_numpy(float))
    TH = emu.theta_s(fr["CustomerLbd_min"].to_numpy(float))
    h, bad = 0.01 / emu.theta_sd, []
    for arm, L in (("B3", 15), ("B6", 25), ("B7", 10), ("B5", 30)):
        resp, l0 = S.ARMS[arm][2], 200 * (L // 5 - 1)
        t = float(TH[l0])
        f0, up, dn = (emu.y_sim(X[l0:l0 + 200], [t + e])[0] for e in (0.0, h, -h))
        vals = {}
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                y = emu.y_s(fr["NetRevenue"].to_numpy(float)) if resp == "real" else R.emu_response(k, X, TH)
                rows = [r for r in J[arm, s, k, "V0"]["real_info"]["v55"]["rows"] if l0 <= r < l0 + 200]
                g = {r: (float(up[r - l0]) - float(dn[r - l0])) / 0.02 for r in rows}
                res = {r: float(y[r]) - float(f0[r - l0]) for r in rows}
                dd = d_hand(J[arm, s, k, S.PLAN["primary"][L]]["real_info"]["emu_corr"]["a"], L)
                gg = sum(g[r] ** 2 for r in rows)
                vals[s, k] = (dd, sum(g[r] * res[r] for r in rows) / gg, sum(g[r] * (res[r] - dd) for r in rows) / gg)
        m = [np.mean([np.mean([vals[s, k][i] for k in DEV_IDS]) for s in DEV_SEEDS]) for i in range(3)]
        x = js["bias_change"][arm][str(L)]
        if not (abs(x["d"] - m[0]) < 1e-12 and abs(x["b"] - m[1]) < 1e-9 and abs(x["b_d"] - m[2]) < 1e-9
                and abs(x["predicted"] - (m[2] - m[1])) < 1e-9 and near(x["realised"], P[arm]["wflat:0.25"][str(L)]["bias"]["d"]["mean"])
                and near(x["entrance"], P[arm]["entrance"][str(L)]["bias"]["d"]["mean"]) and (L > 12 or m[0] == 0.0)):
            bad.append((arm, L))
    ok("bias change per level by loops: d(theta*) of the assembled version, b = g'r / g'g of the run's screened rows (g by a "
       "central difference of 0.01 min), with r - d, the predicted change, the realised Delta of the posteriors and laws",
       not bad, str(bad) if bad else "")
    K = js["readings"]["K"]
    pr = P["B3"]["wflat:0.25"]
    ok("the readings use these numbers: K1 coverage of B3, K3 its MAE, K5 the gain of B5, K6 the ratio of B7, K7 B3 at 25 min",
       near(K["K1"]["conditions"][0]["value"], pr["all"]["cov"]["cor"])
       and near(K["K3"]["conditions"][0]["value"], 1 - pr["all"]["mae"]["cor"] / pr["all"]["mae"]["base"])
       and near(K["K5"]["conditions"][0]["value"], P["B5"]["wflat:0.25"]["all"]["gain"]["cor"])
       and near(K["K6"]["conditions"][2]["value"], P["B7"]["wflat:0.25"]["all"]["ratio"]["d"])
       and near(K["K7"]["conditions"][4]["value"], pr["25"]["mae"]["cor"] - pr["25"]["mae"]["base"])
       and f"**{js['readings']['verdict']}**" in md and len(K["K7"]["conditions"]) == 22)


def _a_differs(d: Path, args: list, n: str) -> bool:
    """The summary stops when a real arm's a differs from that of another real arm (B3) of the same split and version, with
    summarize_v55.correction (the recomputation of a, which alone would stop it) set aside."""
    p = Path(d, f"{n}.json")
    t = p.read_text(encoding="utf-8")
    r = json.loads(t)
    r["real_info"]["emu_corr"]["a"] += 1e-3
    p.write_text(json.dumps(r), encoding="utf-8")
    keep = S.correction
    try:
        S.correction = lambda *x: []
        return refused(lambda: S.main(args), f"{n}: a ", "but B3 (the same responses) has")
    finally:
        S.correction = keep
        p.write_text(t, encoding="utf-8")


# ------------------------------------------------------------------------------------------------ readings
T10 = [.1, .2, -.3, .1, .2, -.3, .1, .2, -.3, 0.]       # over a seed's splits: 0 in exact arithmetic
PR = "wflat:0.25"
RD_SEEDS, RD_IDS = (997, 998, 999), tuple(range(950, 960))


def ns(arm: str, s: int, k: int) -> SimpleNamespace:
    """A read run (summarize_v55.read) of the arm's design: flat 0.6 at revisits, 0.5 at first visits; every other rule as
    flat; posteriors covering 0.9 with mean PIT 0.5."""
    w = S.design(arm, s)
    lab = np.array(LEV)[w.labels]
    n, rev = np.array([q[1] for q in w.queries]), np.array([q[2] == "rev" for q in w.queries])
    lev, el = lab[[q[0] for q in w.queries]], lab[[x[0] for x in w.laws]]
    m, e = len(n), len(el)
    full = lambda x, z=m: np.full(z, float(x))
    return SimpleNamespace(n=n, rev=rev, lev=lev, a={L: 0.0 for L in LEV}, err={r: np.where(rev, 0.6, 0.5) for r in Z.RULES},
                           cal={r: dict(cov=full(0.9), pit=full(0.5), bias=full(0.0), sd=full(0.5)) for r in B.CALIB_RULES},
                           ent=dict(lev=el, pos=np.array([x[2] for x in w.laws]), cov=full(0.9, e), pit=full(0.5, e), sd=full(0.5, e),
                                    bias=full(0.0, e)))


def comfortable() -> tuple:
    """(corrected X, baseline Y), every K with room: wflat:0.25 at 0.55 / 0.52 (revisits / first visits) in the baseline,
    0.45 / 0.46 corrected; its posteriors cover 0.8 / 0.96, mean PIT 0.8 / 0.55 (baseline / corrected)."""
    X, Y = ({a: {(s, k): ns(a, s, k) for s in RD_SEEDS for k in RD_IDS} for a in S.ARMS} for _ in range(2))
    for A, cor in ((X, True), (Y, False)):
        for runs in A.values():
            for q in runs.values():
                q.err[PR] = np.where(q.rev, 0.45, 0.46) if cor else np.where(q.rev, 0.55, 0.52)
                q.cal[PR]["cov"] = np.full(len(q.n), 0.96 if cor else 0.8)
                q.cal[PR]["pit"] = np.full(len(q.n), 0.55 if cor else 0.8)
    return X, Y


def setting(X: dict, Y: dict, case: str, eps: float = 0.0) -> None:
    """One condition moved to its limit (eps = 0: values whose aggregation lands on it up to rounding), or eps beyond it
    (eps > 0: on the failing side, eps < 0: inside)."""
    off = dict(zip(RD_SEEDS, (.05, .01, -.06)))
    t10 = lambda k: T10[k % 10]
    at = lambda q, L, x, y: np.where(q.lev == L, x, y)
    sets = {
        "K1": [(X, "B3", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.9 + 0.07 * t10(k) - eps)))],
        "K2": [(X, "B3", lambda q, s, k: q.cal[PR].__setitem__("pit", np.full(len(q.n), 0.65 + 0.07 * t10(k) + eps))),
               (Y, "B3", lambda q, s, k: q.cal[PR].__setitem__("pit", np.full(len(q.n), 0.8)))],
        "K3": [(X, "B3", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.45 + eps))),
               (Y, "B3", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.5)))],
        "K4 coverage": [(X, "B4", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.93 + off[s] - eps)))],
        "K4 MAE": [(X, "B6", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.52 + eps))),
                   (Y, "B6", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.5)))],
        "K5 B5": [(X, "B5", lambda q, s, k: (q.err.__setitem__("flat", np.full(len(q.n), 0.5)),
                                             q.err.__setitem__(PR, np.where(q.rev, 0.422 + eps, 0.46))))],
        "K5 B3": [(X, "B3", lambda q, s, k: q.err.__setitem__(PR, np.where(q.rev, 0.6 + 0.07 * t10(k) + eps, 0.3))),
                  (Y, "B3", lambda q, s, k: q.err.__setitem__(PR, np.where(q.rev, 0.6, 0.52)))],
        "K6": [(X, "B7", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.56 + 0.5 * eps))),
               (Y, "B7", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.55)))],
        "K7 MAE": [(X, "B3", lambda q, s, k: q.err.__setitem__(PR, at(q, 25, 0.37 + eps, q.err[PR]))),
                   (Y, "B3", lambda q, s, k: q.err.__setitem__(PR, at(q, 25, 0.35, q.err[PR])))],
        "K7 coverage": [(X, "B5", lambda q, s, k: q.cal[PR].__setitem__("cov", at(q, 15, 0.75 - eps, q.cal[PR]["cov"])))],
        "ask": [(X, "B3", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.86))),
                (Y, "B3", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.82 + 0.07 * t10(k) + eps)))]}
    for A, a, f in sets[case]:
        for (s, k), q in A[a].items():
            f(q, s, k)


def verdict(X: dict, Y: dict, tol=None, P2=None) -> tuple:
    """(verdict, {K: met}, readings) through the summary's aggregation; tol: summarize_v53.TOL for the call."""
    t = Z.TOL
    try:
        Z.TOL = Z.TOL if tol is None else tol
        RD = S.readings(S.measures(X, Y), P2)
    finally:
        Z.TOL = t
    return RD["verdict"], {k: x["met"] for k, x in RD["K"].items()}, RD


def t_readings():
    X0, Y0 = comfortable()
    fresh = lambda: (copy.deepcopy(X0), copy.deepcopy(Y0))
    v, m, RD = verdict(X0, Y0)
    ok("every K with room: keep the correction (and ask for data)", v == S.KEEP and all(m.values()) and RD["keep"] and RD["ask_data"]
       and not RD["drop"])
    cases = ("K1", "K2", "K3", "K4 coverage", "K4 MAE", "K5 B5", "K5 B3", "K6", "K7 MAE", "K7 coverage")
    res = {}
    for c in cases:
        out = []
        for eps, tol in ((0.0, None), (0.0, 0.0), (1e-6, None), (-1e-6, 0.0)):
            X, Y = fresh()
            setting(X, Y, c, eps)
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
        setting(X, Y, "ask", eps)
        out.append(verdict(X, Y, tol))
    ok("K1 alone fails (B3 coverage 0.86) while it rises by 0.04 through the aggregation: ask for data with the tolerance, "
       "drop where rounding alone decides it without; 1e-6 short of 0.04: drop; 1e-6 over without the tolerance: ask",
       out[0][0] == S.ASK and out[0][2]["ask_data"] and not out[0][2]["keep"] and not out[0][2]["drop"]
       and [k for k, x in out[0][1].items() if not x] == ["K1"] and out[1][0] == S.DROPPED and out[2][0] == S.DROPPED
       and out[3][0] == S.ASK)
    X, Y = fresh()
    setting(X, Y, "ask", 0.0)
    setting(X, Y, "K3", 1e-3)
    v1 = verdict(X, Y)
    X, Y = fresh()
    setting(X, Y, "ask", 0.02)
    v2 = verdict(X, Y)
    ok("K1 and K3 fail, B3 coverage risen: drop; K1 alone fails with a rise of 0.02: drop", v1[0] == S.DROPPED and not v1[1]["K1"]
       and not v1[1]["K3"] and v2[0] == S.DROPPED and [k for k, x in v2[1].items() if not x] == ["K1"] and not v2[2]["rise"]["met"])
    X, Y = fresh()
    for q in X["B5"].values():
        q.err[PR] = np.where(q.rev, np.nan, q.err[PR])
    v, m, _ = verdict(X, Y)
    ok("a number that cannot be computed (no revisit error in B5) fails its K: drop", v == S.DROPPED and not m["K5"]
       and sum(m.values()) == 6)
    X, Y = fresh()
    for A, e, p in ((X, 9.0, 0.9), (Y, 8.0, 0.6)):
        for runs in A.values():
            for q in runs.values():
                q.err["original"], q.cal["original"]["cov"] = np.full(len(q.n), e), np.zeros(len(q.n))
                q.cal["original"]["pit"] = np.full(len(q.n), p)
    RD = S.readings(S.measures(X, Y))
    ok("the rules beside have no role: original failing every K changes nothing", RD["verdict"] == S.KEEP
       and not any(x["met"] for x in RD["beside"]["original"].values()) and list(RD["beside"]) == list(S.BESIDE))
    Xf, Yf = fresh()
    setting(Xf, Yf, "K3", 1e-3)
    Pp, Pf = S.measures(X0, Y0), S.measures(Xf, Yf)
    a, b = S.readings(Pf, Pp), S.readings(Pp, Pf)
    ok("the secondary assembly has no role: passing, it does not rescue a failure; failing, it does not stop a keep",
       a["verdict"] == S.DROPPED and a["secondary"]["verdict"] == S.KEEP and b["verdict"] == S.KEEP
       and b["secondary"]["verdict"] == S.DROPPED)
    ok("the limits: >= x - 1e-9 and <= x + 1e-9; nan fails both", S.cond("x", 1.0, ">=", 1.0 + 1e-12)["met"]
       and S.cond("x", 1.0, "<=", 1.0 - 1e-12)["met"] and not S.cond("x", 1.0, ">=", 1.0 + 1e-6)["met"]
       and not any(S.cond("x", math.nan, o, 0.0)["met"] for o in (">=", "<=")))
    ok("the limits, rule, assembly and versions of the specification", S.LIMITS == dict(
        K1=0.90, K2=0.5, K3=0.10, K4_cov=0.93, K4_mae=0.02, K5_B5=0.078, K5_B3=0.0, K6=0.02, K7_mae=0.02, K7_cov=-0.05, ask_cov=0.04)
       and S.PRIMARY == "wflat:0.25" and Z.TOL == 1e-9 and S.PLAN["primary"] == {5: "Vall", 10: "Vall", 15: "V15", 20: "V20",
                                                                                 25: "V25", 30: "V30"}
       and set(S.PLAN["secondary"].values()) == {"Vall"} and set(S.PLAN["baseline"].values()) == {"V0"}
       and S.FIT == R.EMU_CORR and S.VERSIONS == tuple(R.EMU_CORR)
       and all(S.CHUNKS[a] == [tuple(c) for c in R.V55_CHUNKS[S.ARMS[a][:2]]] for a in S.ARMS))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_geometry, t_value, t_paths, t_v0, t_cli, t_readings, t_summary, t_launcher, t_defaults):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
