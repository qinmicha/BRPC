"""Checks of tools/compare_brpc_plantsim.py.  Run from the repository root (a few minutes, one process):

    python tools/test_compare_brpc_plantsim.py [--quick]        (--quick: without the full reproduction of saved records)

metric      the metrics of a small stream computed by hand; rmse equal to the runner's summarize_metrics
stream      the runner receives our stream element by element (inputs, responses, theta, order) and its own mode 1 stream is our
            plant1 stream; a changed row, a changed order and a wrong batch size stop
prior       the prior wrapper changes the particles the runner draws ([3, 21] / [1, 30]) and is undone afterwards
oracle      oracle restarts: a fresh prior draw exactly at the true segment starts, the detector never fires; on the same batches
            (the first 30 of the paper's stream) the detector of the unwrapped runner does fire
wrapper     without options the wrapped runner gives the unwrapped runner's numbers; fast gives the same thetas as the full path
one expert  with one expert and no detector, theta does not depend on the discrepancy variant (exact BPC, refit)
ours        flat, original and lam for n <= 6 equal the saved v5.8 records exactly; the veto at n <= 6 follows lam > 1/3 and after
            n = 6 it keeps the choice of n = 6; a changed saved value stops
later       every estimate after n = 6 of an R4 split (flat, original, veto) recomputed with the screen's own functions
            (MeanCurves, rule, ThetaPF.prior_sample, filter_from) and no Borrow object
summary     made-up runs with known errors: arm_summary (cells, seed means, common runs, steps), paired, load (the matched-noise runs
            join their run or stop), splits_note, and the numbers and marks printed by headline
guard       seeds 1090-1092 and split ids 500-529 are refused
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_brpc_plantsim as C  # noqa: E402


def stops(f, *a, exc=(AssertionError,), **k) -> bool:
    try:
        f(*a, **k)
    except exc:
        return True
    return False


def short(st, segs):
    """The first segments of a stream as a stream."""
    from types import SimpleNamespace
    s = st.segments[:segs]
    n = s[-1]["tau"] + s[-1]["len"]
    return SimpleNamespace(**dict(vars(st), batches=st.batches[:n], segments=s))


def t_metric():
    segs = [dict(tau=0, len=2, reg=0, revisit=False), dict(tau=2, len=5, reg=1, revisit=False), dict(tau=7, len=4, reg=0, revisit=True)]
    truth = [5.0] * 2 + [10.0] * 5 + [5.0] * 4
    err = [1.0, -1.0, 2.0, 0.0, -1.0, 0.5, 0.5, 3.0, -3.0, 0.0, 1.0]
    m = C.metrics(np.array(truth) + err, truth, segs)
    want = dict(rmse=math.sqrt((1 + 1 + 4 + 0 + 1 + .25 + .25 + 9 + 9 + 0 + 1) / 11), mae=13.0 / 11, first=(2 + 0 + 1) / 3,
                first0=(1 + 1 + 2 + 0 + 1) / 5, rev=(3 + 3 + 0) / 3, late=(.5 + .5 + 1) / 3, mae_first=4.0 / 5, mae_rev=7.0 / 4,
                rmse_first=math.sqrt(5.5 / 5), rmse_rev=math.sqrt(19.0 / 4))
    for k, v in want.items():
        assert abs(m[k] - v) < 1e-12, (k, m[k], v)
    a, b = m["level"]["5"], m["level"]["10"]
    assert abs(a["mae"] - 9.0 / 6) < 1e-12 and abs(a["bias"] - 1.0 / 6) < 1e-12 and abs(a["n1"] - 2.0) < 1e-12
    assert abs(b["early"] - 1.0) < 1e-12 and abs(b["late"] - 0.5) < 1e-12
    assert stops(C.metrics, truth[:-1], truth[:-1], segs, exc=(ValueError,))
    R = C.runner()
    r = R.summarize_metrics(dict(theta_hist=list(np.array(truth) + err), theta_var_hist=[1.0] * 11, gt_theta_hist=truth))
    assert abs(r["theta_rmse"] - m["rmse"]) < 1e-12
    seg2 = [dict(tau=0, len=3, reg=4, revisit=False), dict(tau=3, len=4, reg=5, revisit=False), dict(tau=7, len=3, reg=4, revisit=True)]
    f = C.range_facts(dict(theta=[24.0, 25.0, 25.0, 21.0, 25.0, 28.0, 29.0, 29.0, 26.0, 25.0], truth=[25.0] * 3 + [30.0] * 4 + [25.0] * 3,
                           pmin=[3.0] * 9 + [2.5], pmax=[27.0] * 3 + [22.0, 26.0, 29.0, 31.0] + [31.0, 27.0, 28.0],
                           out_mass=[0.0, 0.9, 0.4] + [0.2, 0.6, 0.9, 1.0] + [1.0, 1.0, 1.0],
                           restarts=[[1, "full"], [5, "delta_only"], [8, "full"]]), seg2)
    want = dict(pmin=2.5, pmax=31.0, restarts=3.0, redraws=2.0, hit=0.5, hit_any=1.0, pmax25=31.0, pmax30=31.0, out25=4.0 / 6, out30=0.75,
                e25_n1=2.5, e25_n2=0.5, e25_n3=0.0, e25_last=0.0, e30_n1=9.0, e30_n2=5.0, e30_n3=2.0, e30_last=1.0)
    assert set(f) == set(want) and all(abs(f[k] - v) < 1e-12 for k, v in want.items()), f
    s = C.seed_means([(1, dict(m, rmse=1.0)), (1, dict(m, rmse=3.0)), (2, dict(m, rmse=7.0))])
    assert s[1]["rmse"] == 2.0 and s[2]["rmse"] == 7.0
    z = C.factors({("paper", "detect"): 10.0, ("ours", "detect"): 7.0, ("paper", "oracle"): 9.0, ("ours", "oracle"): 2.0})
    assert z == dict(prior_first=-3.0, restart_last=-5.0, restart_first=-1.0, prior_last=-7.0, total=-8.0)


def t_stream():
    R = C.runner()
    for arm in C.ARMS:
        st = C.rebuilt(arm, 1081, 410)
        B = C.ARMS[arm][1]
        f, rows = C.FedStream(st, R), 0
        for b in st.batches:
            X, y, th = f.next(B)
            assert np.array_equal(R.batch_X_base_to_s(R.gt, X).numpy(), b["x"]) and np.array_equal(R.batch_y_to_s(R.gt, y).numpy(), b["y"])
            assert abs(th.mean() - (st.fam.err_zero + st.fam.err_scale * b["th"][0])) < 1e-9
            rows += len(y)
        assert stops(f.next, B, exc=(StopIteration,)) and rows == sum(b["N"] for b in st.batches)
        b = st.batches[3]
        f = C.FedStream(st, R)
        r = np.asarray(b["rows"])
        args = (f.X[r], f.y[r], f.th[r])
        f.check(b, *args, B, 3)
        assert stops(f.check, b, args[0][::-1], args[1][::-1], args[2], B, 3)              # order
        assert stops(f.check, b, args[0], args[1] * 1.001, args[2], B, 3)                  # response
        assert stops(f.check, b, args[0], args[1], args[2] + 0.01, B, 3)                   # theta
        assert stops(f.check, b, *args, B + 1, 3)
        s2 = C.rebuilt(arm, 1081, 411)
        assert C.digest(st) == C.digest(C.rebuilt(arm, 1081, 410)) != C.digest(s2)
    st = C.rebuilt("PAPER", 0)                       # the runner's own reader of mode 1 = our plant1 stream
    s = R.StreamClass(1, csv_path=str(C.ROOT / "physical_data.csv"))
    f = C.FedStream(st, R)
    for i, b in enumerate(st.batches):
        X, y, th = s.next(20)
        f.check(b, X, y, th, 20, i)
    assert stops(s.next, 20, exc=(StopIteration,))


def t_prior():
    import torch
    R = C.runner()
    a0, b0, cls, cal = R.a_s, R.b_s, R.StreamClass, R.OnlineBayesCalibrator
    for p, (lo, hi) in C.PRIORS.items():
        with C.patched(R, prior=p):
            torch.manual_seed(0)
            th = R.gt.theta_mu + R.gt.theta_sd * R.prior_sampler(200000).numpy()[:, 0]
            assert lo <= th.min() < lo + 0.01 and hi - 0.01 < th.max() <= hi and abs(th.mean() - (lo + hi) / 2) < 0.05, (p, th.min(), th.max())
    assert (R.a_s, R.b_s, R.StreamClass, R.OnlineBayesCalibrator) == (a0, b0, cls, cal)
    with C.patched(R, prior="paper"):
        assert abs(R.a_s - a0) < 1e-12 and abs(R.b_s - b0) < 1e-12


def t_oracle():
    st = short(C.rebuilt("P20", 1080, 400), 3)
    tau = [s["tau"] for s in st.segments]
    R = C.runner()
    draws, orig = [], R.prior_sampler
    for m in C.MAIN:
        c = C.run_brpc(m, 400, st, "ours", "oracle")
        assert [r for r in c["restarts"]] == [[t, "oracle"] for t in tau[1:]], (m, c["restarts"])
        assert len(c["theta"]) == len(st.batches)
        n1 = [c["n_experts"][t] for t in tau]
        assert n1 == ([1] * 3 if m == "C-E" else [2] * 3), (m, n1)          # C-E: one fresh expert; BOCPD: fresh + its new one
    assert all(k == 1 for k in C.run_brpc("C-E", 400, st, "ours", "oracle")["n_experts"])
    own = short(C.rebuilt("PAPER", 0), 3)                                   # the same 30 batches with and without the wrapper
    with contextlib.redirect_stdout(io.StringIO()):                         # nothing patched: the runner, its stream, its prior
        d = R.run_plantSim(1, C.method_meta(R, "C-E"), 20, csv_path=str(C.ROOT / "physical_data.csv"), seed=0, max_batches=30)
    fired = [i for i, k in enumerate(d["C-BRPC-E"]["restart_mode_hist"]) if k == "wcusum"]
    assert fired and len(d["C-BRPC-E"]["theta_hist"]) == 30
    assert C.run_brpc("C-E", 0, own, "paper", "oracle")["restarts"] == [[10, "oracle"], [20, "oracle"]]
    try:                                                                    # prior draws only at the segment starts (C-E)
        R.prior_sampler = lambda N: (draws.append(int(N)), orig(N))[1]
        C.run_brpc("C-E", 400, st, "ours", "oracle")
    finally:
        R.prior_sampler = orig
    assert draws == [1024] * 3, draws
    assert stops(C.run_brpc, "C-E", 0, None, "ours", "oracle", exc=(ValueError,))


def t_wrapper():
    R = C.runner()
    st = short(C.rebuilt("P20", 1080, 401), 2)
    for m in C.MAIN:
        a, b = (C.run_brpc(m, 401, st, "paper", "detect", fast=f) for f in (True, False))
        assert a["theta"] == b["theta"] and a["restarts"] == b["restarts"] and a["sd"] == b["sd"], m
    old = R.StreamClass                                                     # the unwrapped runner on the paper's stream, 12 batches
    with contextlib.redirect_stdout(io.StringIO()):
        r = R.run_plantSim(1, C.method_meta(R, "C-E"), 20, csv_path=str(C.ROOT / "physical_data.csv"), seed=3, max_batches=12)
    assert R.StreamClass is old
    c = C.run_brpc("C-E", 3, None, "paper", "detect", fast=False)
    assert c["theta"][:12] == [float(v) for v in r["C-BRPC-E"]["theta_hist"]]


def t_one_expert():
    st = short(C.rebuilt("P20", 1081, 412), 3)
    R = C.runner()
    ref = C.run_brpc("C-E", 412, st, "ours", "oracle")["theta"]
    old = C.method_meta
    try:
        for extra in (dict(delta_update_mode="refit"), dict(delta_update_mode="online_bpc_proxy_stablemean")):
            C.method_meta = lambda R, m, extra=extra: {k: dict(v, **extra) for k, v in old(R, m).items()}
            assert C.run_brpc("C-E", 412, st, "ours", "oracle")["theta"] == ref, extra
    finally:
        C.method_meta = old


def t_ours(quick: bool):
    from calib.recall.summarize_v58 import LAM_CUT
    runs = [("R20", 1080, 403)] if quick else [("P20", 1080, 405), ("R20", 1081, 413), ("P4", 1082, 427), ("R4", 1080, 402)]
    for arm, s, k in runs:
        o = C.run_ours(arm, s, k)
        saved = json.loads((C.ROOT / C.SAVED / f"{arm}_s{s}_k{k:03d}.json").read_text())
        assert o["checked_values"] > 100
        r, cal = saved["borrow"]["res"]["floor|none"], saved["borrow"]["calib"]["res"]["floor|none"]
        th = {q: np.array(v) for q, v in o["theta"].items()}
        for i, t in enumerate(saved["queries"]["t"]):                       # against the saved posterior means (6 decimals)
            for q in ("flat", "original"):
                assert abs(th[q][t] - cal[q]["mean"][i]) < 1e-6 and abs(abs(th[q][t] - o["truth"][t]) - r[q]["mae"][i]) < 1e-9
            take = bool(r["original"]["fired"][i]) and r["mix:log:0"]["lam"][i] > LAM_CUT
            assert o["veto_takes"][t] == take and th["veto"][t] == th["original" if take else "flat"][t]
        n, seen = np.array(o["n"]), 0
        for sg in o["segments"]:
            a, b = sg["tau"], sg["tau"] + sg["len"]
            assert n[a:b].tolist() == list(range(1, sg["len"] + 1))
            for t in range(a + 6, b):
                assert o["veto_takes"][t] == o["veto_takes"][a + 5]
                seen += 1
        assert seen == int((n > 6).sum()) and (arm == "R20") == (seen == 0)
    from calib.recall import dim_screen as D
    rec = json.loads(json.dumps(D._clean(dict(saved))))
    assert C.same_as_saved(rec, saved) > 0
    rec["borrow"]["res"]["floor|none"]["flat"]["est"][2][0] += 1e-12
    assert stops(C.same_as_saved, rec, saved)


def t_later():
    from calib.recall import dim_screen as D
    from calib.recall.summarize_v58 import LAM_CUT
    seed, K, M = 1081, 413, 1024
    st, o, S = C.rebuilt("R4", seed, K), C.run_ours("R4", seed, K), D.load_settings(C.TUNED25)
    prob, P = st.fam, st.fam.eval_points(64)
    mc = D.MeanCurves(prob, P, scale=D.mc_scale_for(prob, P, "auto")[0])
    mu = np.array([mc.mean(b["x"], b["y"]) for b in st.batches])
    sid = D.stream_number(st.label, seed, "real", "")
    pf = D.ThetaPF(prob, prob.sigma_floor, "floor", q=S["q"], hazard=S["h"], M=M, seed=(seed, D.TAG, sid, M))
    saved = json.loads((C.ROOT / C.SAVED / f"R4_s{seed}_k{K:03d}.json").read_text())
    q = saved["queries"]
    lam = {t: (f, v) for t, f, v in zip(q["t"], saved["borrow"]["res"]["floor|none"]["original"]["fired"],
                                        saved["borrow"]["res"]["floor|none"]["mix:log:0"]["lam"])}
    ents, seen, differ, blocked = [], 0, 0, 0
    for sg in st.segments:
        tau, end = sg["tau"], sg["tau"] + sg["len"] - 1
        for b in st.batches[tau:end + 1]:
            pf.add_batch(b["x"], b["y"], D.min_sse(prob, b["x"], b["y"]))
        g = None
        if ents:
            a, r = np.array(ents), np.arange(6)
            g = D.rule(((mu[a[:, None] + r] - mu[tau + r][None]) ** 2).mean(2).mean(1), 6, S)[0]
        f, v = lam.get(tau + 5, (False, 0.0))
        assert bool(g) == bool(f)
        take = bool(f) and v > LAM_CUT                                      # the choice of n = 6, kept to the end of the segment
        for t in range(tau + 6, end + 1):
            est = {}
            for k in ("flat", "original"):
                sel = ([], [], True) if k == "flat" or not g else (a[g["pos"]], g["w"], False)
                rng, rf = (np.random.default_rng([seed, sid, t, x]) for x in (D.T_FILTER, D.T_FLAT))
                th, keys = pf.prior_sample(sel[0], sel[1], S["wflat"], sel[2], M, rng, rng_flat=rf, return_keys=True)
                th, w, _ = pf.filter_from(th, tau, t, rng, keys=keys)
                est[k] = prob.err_zero + prob.err_scale * float((w @ th)[0])
                assert abs(est[k] - o["theta"][k][t]) < 1e-9, (t, k, est[k], o["theta"][k][t])
            assert abs(o["theta"]["veto"][t] - est["original" if take else "flat"]) < 1e-9 and o["veto_takes"][t] == take
            seen, differ, blocked = seen + 1, differ + (est["flat"] != est["original"]), blocked + (bool(g) and not take)
        pf.close_segment(tau, end)
        ents.extend(range(tau, end - S["m"] + 2))
    assert seen == int((np.array(o["n"]) > 6).sum()) == 144 and differ > 50 and blocked > 0, (seen, differ, blocked)


def t_summary():
    import copy
    import tempfile

    def segs(visits, n):
        return [dict(tau=n * i, len=n, reg=i % 6, revisit=i >= 6) for i in range(6 * visits)]

    def fake(arm, visits, n, seeds, js, err):
        """Runs whose estimates miss the truth by a constant: err(method or config key, seed index, split index)."""
        ours, brpc, sg = {}, {}, segs(visits, n)
        truth = [5.0 * (s["reg"] + 1) for s in sg for _ in range(s["len"])]
        for i, s in enumerate(seeds):
            for j in js:
                k = None if arm == "PAPER" else C.split_ids(s)[j]
                base = dict(version="t", arm=arm, seed=s, split_id=k, digest=f"{arm}{s}{k}", segments=sg, truth=truth)
                ours[(arm, s, k)] = dict(base, part="ours", checked_values=0,
                                         theta={m: [t + err(m, i, j) for t in truth] for m in C.OURS})
                for m in C.MAIN:
                    cf = [dict(method=m, prior=p, restart=q, sigma_eps_s=z, seed=7, restarts=[], pmin=[3.0] * len(truth),
                               pmax=[21.0] * len(truth), out_mass=[0.0] * len(truth), truth=truth,
                               theta=[t + err((m, p, q, z), i, j) for t in truth])
                          for p, q, z in [(*x, None) for x in C.GRID] + [("ours", "oracle", C.SIG)]]
                    brpc[(arm, s, k, m)] = dict(base, part="brpc", method=m, configs=cf)
        return ours, brpc
    size = {"flat": 0.5, "original": 0.45, "veto": 0.4, ("paper", "detect", None): 2.0, ("paper", "oracle", None): 3.0,
            ("ours", "detect", None): 1.5, ("ours", "oracle", None): 0.8, ("ours", "oracle", C.SIG): 0.6}

    def err(key, i, j):
        e = size[key] if key in size else size[key[1:]] + 0.01 * C.MAIN.index(key[0])
        return -(e + 0.1 * i * (key == "flat") + 0.02 * j)
    ours, brpc = fake("R4", 4, 5, C.SEEDS, (0, 1), err)
    v = C.arm_summary("R4", ours, brpc)
    assert v["runs"] == 6 and v["runs_ours"] == 6 and v["seeds"] == list(C.SEEDS)
    close = lambda a, b: abs(a - b) < 1e-9
    for c, want in (("flat", 0.61), ("veto", 0.41), (C.cname("C-E", "paper", "detect"), 2.02), (C.cname("RRA", "ours", "oracle", C.SIG), 0.63)):
        x = v["cells"][c]                                                   # constant errors: every metric is the error's size
        assert all(close(x[q], want) for q in C.SCALARS) and close(x["level"]["30"]["bias"], -want), (c, x)
    p = v["pairs"]["veto - (flat)"]["rmse"]
    assert close(p["mean"], -0.2) and [round(x, 9) for x in p["seeds"].values()] == [-0.1, -0.2, -0.3]
    z = v["factors"]["B-E"]["rmse"]
    want = dict(prior_first=-0.5, restart_last=-0.7, noise=-0.2, rest=0.0, recall=-0.2, restart_first=1.0, prior_last=-2.2, total=-1.2)
    assert all(close(z[k], w) for k, w in want.items()) and [round(x, 9) for x in z["rest_seeds"].values()] == [-0.1, 0.0, 0.1]
    assert close(2.01 + sum(z[k] for k in ("prior_first", "restart_last", "noise", "rest", "recall")), v["cells"]["veto"]["rmse"])
    sm = {1: dict(a=1.0), 2: dict(a=5.0), 3: dict(a=0.0)}
    assert C.paired(sm, {1: dict(a=0.5), 2: dict(a=1.0)}, "a") == dict(mean=2.25, seeds={"1": 0.5, "2": 4.0})
    b2 = copy.deepcopy(brpc)                                                # a run without its matched-noise configuration: out for all
    b2[("R4", 1080, 401, "RRA")]["configs"].pop()
    w = C.arm_summary("R4", ours, b2)
    assert w["runs"] == 5 and [1080, 401] not in w["common"] and close(w["cells"]["flat"]["seeds"]["1080"]["rmse"], 0.5)
    assert stops(C.splits_note, "R4", w)
    assert C.arm_summary("R4", ours, {k: r for k, r in brpc.items() if k[3] != "B-E"}) == {}
    assert C.splits_note("R4", v) == "R4: 6 of 30 splits, the first 2 of every seed [INCOMPLETE: 18 planned]"
    with tempfile.TemporaryDirectory() as d:                                # load: the matched-noise runs come as their own files
        (Path(d) / "runs").mkdir()
        put = lambda n, r: (Path(d) / "runs" / f"{n}.json").write_text(json.dumps(r))
        o, r = ours[("R4", 1080, 400)], brpc[("R4", 1080, 400, "RRA")]
        put("o", o)
        put("b", dict(r, configs=r["configs"][:4]))
        put("s", dict(r, part="sigma", configs=r["configs"][4:]))
        got = C.load(d)[1][("R4", 1080, 400, "RRA")]
        assert C.complete(got) and [c["sigma_eps_s"] for c in got["configs"]] == [None] * 4 + [C.SIG]
        put("s", dict(r, part="sigma", configs=r["configs"][4:], digest="another stream"))
        assert stops(C.load, d)
        put("s", dict(r, part="sigma", configs=[dict(r["configs"][4], seed=8)]))
        assert stops(C.load, d)
    arms = {"R4": v}
    for a, nv, n, sd, js in (("P20", 1, 5, C.SEEDS, (0,)), ("PAPER", 1, 5, C.REPRO_SEEDS, (0,)), ("R20", 2, 5, C.SEEDS, (0,)), ("P4", 1, 5, C.SEEDS, (0,))):
        arms[a] = C.arm_summary(a, *fake(a, nv, n, sd, js, lambda key, i, j, a=a: err(key, 0, 0) - (a == "P20") * 0.001))
    rp = {(m, s): dict(seed=s, segments=segs(1, 10), configs=[dict(theta=[5.0 * (i // 10 + 1) + (1.0 if s else 3.0) for i in range(60)], truth=[
        5.0 * (i // 10 + 1) for i in range(60)], restarts=[[50, "full"]] if s == 0 else [[50, "delta_only"]], rmse_runner=1.0 if s else 3.0,
        precision_at2=1.0, recall_at2=1.0)]) for m in C.MAIN for s in C.REPRO_SEEDS}
    rep = C.do_repro_table(rp)[0]
    assert rep["RRA"]["redraw30"] == 1 and close(rep["RRA"]["rmse_redraw30"], 3.0) and close(rep["RRA"]["rmse"][0], 1.2) and rep["B-E"]["median"] == 1.0
    assert "seed 0 is 3.000" in C.repro_note(rep) and "1 of our 10 runs" in C.repro_note(rep)
    text = "\n".join(C.headline(arms, rep))
    A, B = text.split("## Headline table B")[0], text.split("## Headline table B")[1].split("## Secondary")[0]
    rows = {k: next(x for x in t.splitlines() if x.startswith(f"| {n} |")).split(" | ") for k, t, n in (
        ("A veto", A, "veto"), ("A C-E", A, "C-E, as published"), ("A sig", A, "**RRA, matched noise**"), ("B veto", B, "veto"),
        ("B C-E", B, "C-E, as published (x)"), ("B sig", B, "**B-E, matched noise**"))}
    assert rows["A veto"][1:9] == ["given", "[1, 30]", ">= 0.10", "yes", "", "0.400", "0.401", "0.401"], rows["A veto"]
    assert rows["A C-E"][1:8] == ["found by its detector", "[3, 21]", "0.05", "no", "1.056", "2.010", "2.011"], rows["A C-E"]
    assert rows["A sig"][1:8] == ["given", "[1, 30]", "0.10", "no", "", "0.620", "0.621"]
    assert rows["B veto"][5:9] == ["0.410", "0.410", "0.410 / 0.410", "0.410 / 0.410"] and rows["B C-E"][5] == "2.020"
    assert rows["B sig"][3] == "0.10" and rows["B sig"][5] == "0.610" and rows["B sig"][11].strip(" |") == "-0.200 / -0.200 / -0.200"
    assert "(x)" not in A and "5th batch after its last restart" in B and "like-for-like" in A and "like-for-like" in B
    assert "Table 1 column, not our reruns" in A and "0.557 (B-E), 0.656 (C-E), 0.648 (RRA) below it" in A
    assert "INCOMPLETE" in A and "[INCOMPLETE: 18 planned]" in B
    assert next(x for x in text.splitlines() if x.startswith("| R4 | C-E |")) == (
        "| R4 | C-E | 2.020 | -0.500 | -0.700 | -0.200 | -0.010 (-0.110 / -0.010 / +0.090) | -0.200 | 0.410 |")


def t_guard():
    for s, k in ((1090, None), (1092, 400), (1080, 500), (1080, 529)):
        assert stops(C.guard, s, k, exc=(SystemExit,))
        assert stops(C.rebuilt, "P20", s, k, exc=(SystemExit,)) or k is None
    C.guard(1080, 400)
    ids = [k for s in C.SEEDS for k in C.split_ids(s)]
    assert ids == list(range(400, 430))
    for ln in C.job_lines(["repro", "PAPER", *C.ARMS], 10):
        _, _, _, s, k, _ = ln.split("|")
        C.guard(int(s), int(k) if k else None)


if __name__ == "__main__":
    q = "--quick" in sys.argv
    for f in (t_metric, t_stream, t_prior, t_oracle, t_wrapper, t_one_expert, lambda: t_ours(q), t_later, t_summary, t_guard):
        f()
        print("ok", getattr(f, "__name__", "").replace("<lambda>", "t_ours"), flush=True)
    print("all passed")
