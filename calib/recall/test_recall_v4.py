"""Checks of the v4 options (Phase 1 diagnostics; docs/notes/recall_versions.md, workdoc section "v4").
    python -m calib.recall.test_recall_v4 [--slow]

1. observed-input distance (HeadSpec.dist = "obs"): the stored fit of every batch reproduces its mean curve on the grid;
   e(i, j) of a partial batch equals a brute-force evaluation (explicit sums over the theta grid, inverse instead of
   Cholesky); a batch that covers [0, 1] keeps exactly the grid value; the error of a linear interpolation of the grid
   mean curve at the batch inputs is reported (the exact evaluation is used);
2. retrieval weights (HeadSpec.qw): softmax is the earlier arithmetic exactly; uniform keeps the same retained set with
   equal weights; top1 keeps only the best entrance;
3. controlled recurrence (MRConfig.recur): exact recurrence rate, lengths / inputs / noise draws / designs of the base
   stream, first-visit flags, separation rules; recur = None leaves the stream and its particle stream number unchanged;
4. theta interval (PassConfig.theta_ci): weighted quantiles, mixtures of atom sets, coverage flags on synthetic
   posteriors; nothing is added when the option is off;
5. small fixes: norm_w with all weights -inf, systematic positions that round to 1; summarize_v4 on a synthetic
   input: recall-state shares, pooled lines, the "identical" call, empty retrieval files; input checks: a head in two
   folders compared on every column and row, missing raw / retrieval files (strict stop, or the job skipped and
   listed), escaped "|" in table headers, header-only pfdiag files in summarize_pf;
6. (--slow) 2 x 2 wiring on a short real stream (design S): which heads read the history (archive checkpoints, smoothed
   history of the fuser, the mean curves), the fresh discrepancy, the heads without history active from the first batch;
   with theta_ci the existing columns are unchanged; common random numbers (thonly = both, neither = donly in theta);
7. (--slow) observed-input distance on design H (used, and only for partial batches) and design S (the obs head equals
   the grid head in every row and retrieval row).
"""
from __future__ import annotations

import math
import sys
from types import SimpleNamespace

import numpy as np
import torch


def _stream(design="H", seed=5, **kw):
    from calib.recall.multiregime import MRConfig, make_stream
    return make_stream(seed, MRConfig(design=design, **kw))


def test_obs_distance():
    from calib.recall.driver import HeadSpec, ObsDist, pair_e, quarter_mask
    from calib.recall.fingerprint import FPConfig, Fingerprinter, fingerprints, fingerprints_and_states
    from calib.recall.multiregime import GRID
    st = _stream("H")
    B = st.batches[:80]
    mu0 = fingerprints(B)
    mu, fp, W, MB = fingerprints_and_states(B)
    assert np.array_equal(mu, mu0), "mean curves changed"
    YS, G = fp.design(GRID)
    assert np.allclose(W @ YS + MB @ G, mu, rtol=0, atol=1e-10), "stored fit does not reproduce the grid mean curve"
    tr = SimpleNamespace(obsd=ObsDist(fp, W, MB, st.batches))
    part = [c for c in range(len(B)) if quarter_mask(B[c]["x"]) != 15]
    full = [c for c in range(len(B)) if quarter_mask(B[c]["x"]) == 15]
    assert part and full
    Kinv = np.linalg.inv(fp.KZZ)

    def mu_at(b, x):                                    # brute force: explicit sum over the theta grid
        w, m = fp.fit(b["x"], b["y"])
        kxz = fp.k(x, fp.Z)
        out = np.zeros(len(x))
        for k in range(len(w)):
            out += w[k] * (np.sin(5.0 * fp.TH[k] * x) + 5.0 * x + kxz @ (Kinv @ m[k]))
        return out
    obs, grid = HeadSpec("o", dist="obs"), HeadSpec("g")
    worst, interp = 0.0, []
    for c in part[:6]:
        js = np.array([j for j in range(len(B)) if j != c][:25])
        ic = np.full(len(js), c)
        e_obs = pair_e(obs, tr, mu, js, ic)
        x = np.asarray(B[c]["x"], float)
        mc = mu_at(B[c], x)
        for j, e in zip(js, e_obs):
            mj = mu_at(B[j], x)
            e_bf = float(np.mean((mc - mj) ** 2))
            worst = max(worst, abs(e - e_bf) / max(e_bf, 1e-12))
            # linear interpolation of the grid mean curves at the batch inputs (not used; reported)
            e_li = float(np.mean((np.interp(x, GRID, mu[c]) - np.interp(x, GRID, mu[j])) ** 2))
            interp.append((float(np.max(np.abs(np.interp(x, GRID, mu[j]) - mj))), abs(e_li - e_bf) / max(e_bf, 1e-12)))
    assert worst < 1e-6, f"obs distance differs from brute force (rel {worst:.2e})"
    for c in full[:6]:
        js = np.array([j for j in range(len(B)) if j != c][:25])
        ic = np.full(len(js), c)
        assert np.array_equal(pair_e(obs, tr, mu, js, ic), pair_e(grid, tr, mu, js, ic)), "full batch must keep the grid value"
    ia = np.array([3, 4, 5, 9]); ic = np.array([part[0], part[0], full[0], full[0]])
    d = mu[ia] - mu[ic]
    from calib.recall.multiregime import GRID_H
    assert np.array_equal(pair_e(grid, None, mu, ia, ic), (d * d) @ GRID_H), "grid distance must be the earlier arithmetic"
    interp = np.array(interp)
    return dict(rel_err_vs_bruteforce=worst, n_partial=len(part), interp_mu_abs_err_max=float(interp[:, 0].max()),
                interp_mu_abs_err_median=float(np.median(interp[:, 0])), interp_e_rel_err_median=float(np.median(interp[:, 1])),
                interp_e_rel_err_max=float(interp[:, 1].max()))


def test_select_q():
    from calib.recall.driver import HeadSpec, select_q
    rng = np.random.default_rng(3)
    for trial in range(50):
        n = int(rng.integers(1, 80))
        D2 = rng.random(n) * 0.5
        s = -1.0 * 6 * D2
        inQ = D2 <= 0.45 ** 2
        if not inQ.any():
            continue
        sp = HeadSpec("x")
        q, keep, qsel = select_q(sp, s, inQ)
        # the earlier inline arithmetic of head_step
        sq = s[inQ] - s[inQ].max()
        q0 = np.exp(sq); q0 /= q0.sum()
        order = np.argsort(-q0)[: sp.max_ent]
        keep0 = order[q0[order] >= sp.q_floor]
        if keep0.size == 0:
            keep0 = order[:1]
        assert np.array_equal(q, q0) and np.array_equal(keep, keep0) and np.array_equal(qsel, q0[keep0] / q0[keep0].sum())
        _, ku, qu = select_q(HeadSpec("u", qw="uniform"), s, inQ)
        assert np.array_equal(ku, keep0) and np.allclose(qu, 1.0 / len(keep0)) and abs(qu.sum() - 1) < 1e-12
        _, k1, q1 = select_q(HeadSpec("t", qw="top1"), s, inQ)
        assert len(k1) == 1 and q1.tolist() == [1.0] and D2[inQ][k1[0]] == D2[inQ].min()
    return True


def test_recurrence():
    from calib.recall.multiregime import MRConfig, NEW_SEP_FRAC, _l2, _mean_curve, make_stream
    from calib.recall.theta_fuse_pf import stream_id
    import zlib
    pc = SimpleNamespace(local_method="PS-B-BRPC-F", tau_source="bocpd")
    out = {}
    for design, kw in (("S", dict(batch_size=6)), ("H", {})):
        base = make_stream(7, MRConfig(design=design, phase_mode="random", **kw))
        same = make_stream(7, MRConfig(design=design, phase_mode="random", recur=None, **kw))
        assert stream_id(base, pc) == stream_id(same, pc) == zlib.crc32(repr((base.cfg, 7, pc.local_method, pc.tau_source)).encode())
        for r in (0.0, 0.25, 0.5):
            st = make_stream(7, MRConfig(design=design, phase_mode="random", recur=r, **kw))
            n = len(st.segments)
            rev = [s["revisit"] for s in st.segments]
            R = int(round(r * (n - 1)))
            assert sum(rev[1:]) == R and not rev[0] and not rev[1], (design, r, sum(rev))
            assert [s["len"] for s in st.segments] == [s["len"] for s in base.segments]
            assert [s["s0"] for s in st.segments] == [s["s0"] for s in base.segments]
            assert len(st.batches) == len(base.batches)
            for b, b0 in zip(st.batches, base.batches):
                assert b["N"] == b0["N"] and b["lo"] == b0["lo"] and b["hi"] == b0["hi"] and np.array_equal(b["x"], b0["x"])
                assert np.allclose(b["y"] - b["f"], b0["y"] - b0["f"], rtol=0, atol=1e-12)
            mc = [_mean_curve(g) for g in st.regimes]
            seen = []
            for k, sg in enumerate(st.segments):
                if k:
                    assert sg["reg"] != st.segments[k - 1]["reg"]
                if not sg["revisit"]:
                    assert all(_l2(mc[sg["reg"]], mc[j]) >= NEW_SEP_FRAC * st.cfg.min_sep - 1e-12 for j in seen)
                    if k:
                        assert _l2(mc[sg["reg"]], mc[st.segments[k - 1]["reg"]]) >= st.cfg.min_sep - 1e-12
                else:
                    assert sg["reg"] in seen
                seen.append(sg["reg"])
            assert len(st.regimes) == n - R
            assert stream_id(st, pc) != stream_id(base, pc)
            out[(design, r)] = dict(segments=n, recurring=R, regimes=len(st.regimes))
    return out


def test_theta_interval():
    from calib.recall import predictive as P
    rng = np.random.default_rng(0)
    a = rng.standard_normal(200000)
    w = np.ones_like(a)
    lo, hi = P.wquantile(a, w, 0.05), P.wquantile(a, w, 0.95)
    assert abs(lo + 1.6449) < 0.02 and abs(hi - 1.6449) < 0.02
    # grid density: N(1, 0.1^2) on a grid
    g = np.linspace(0, 3, 1201)
    p = np.exp(-0.5 * ((g - 1.0) / 0.1) ** 2); p /= p.sum()
    assert abs(P.wquantile(g, p, 0.05) - (1 - 0.16449)) < 0.003 and abs(P.wquantile(g, p, 0.95) - (1 + 0.16449)) < 0.003
    # mixture of two atom sets with weights 0.3 / 0.7
    m = P.mix_atoms([(0.3, (np.array([0.0, 1.0]), np.array([1.0, 1.0]))), (0.7, (np.array([2.0]), np.array([5.0])))])
    assert np.allclose(m[1], [0.15, 0.15, 0.7]) and np.array_equal(m[0], [0.0, 1.0, 2.0])
    # a frozen forecast: two components; the second carries a filtered posterior of its own
    c1 = P.Component(log_we=math.log(0.25), logw=torch.log(torch.tensor([0.5, 0.5], dtype=torch.float64)), mu=None, groups=[],
                     diag=[], theta_mean=0.5, theta=torch.tensor([0.0, 1.0], dtype=torch.float64))
    c2 = P.Component(log_we=math.log(0.75), logw=torch.zeros(1, dtype=torch.float64), mu=None, groups=[], diag=[],
                     theta_mean=9.0, theta=torch.tensor([9.0], dtype=torch.float64), th_dist=(np.array([2.0, 3.0]), np.array([1.0, 3.0])))
    A = P.theta_atoms(P.Frozen(comps=[c1, c2]))
    assert np.array_equal(A[0], [0.0, 1.0, 2.0, 3.0]) and np.allclose(A[1], [0.125, 0.125, 0.1875, 0.5625])
    # coverage flag of a synthetic posterior: theta* inside [Q05, Q95]
    st = dict(lp=0.0, m1=torch.zeros(2, dtype=torch.float64), m2=torch.ones(2, dtype=torch.float64), theta=0.0, thq=(a, w))
    f = P.finish(st, torch.zeros(2, dtype=torch.float64))
    assert f["th_lo90"] <= 0.0 <= f["th_hi90"] and not (f["th_lo90"] <= 2.0 <= f["th_hi90"])
    st.pop("thq")
    assert "th_lo90" not in P.finish(st, torch.zeros(2, dtype=torch.float64))
    return dict(lo=lo, hi=hi)


def test_small_fixes():
    from calib.recall.theta_fuse_pf import norm_w, systematic, systematic_pos
    w = norm_w(np.full(5, -np.inf))
    assert np.allclose(w, 0.2)
    lw = np.array([-1.0, -2.0, -np.inf, 0.5])
    e = np.exp(lw - lw.max())
    assert np.array_equal(norm_w(lw), e / e.sum())
    ww = np.array([0.5, 0.5, 0.0])
    assert systematic(ww, 4, np.nextafter(1.0, 0.0)).max() <= 1          # the last position used to round to 1
    assert systematic_pos(ww, np.array([0.0, 0.999999, 1.0])).max() <= 1
    rng = np.random.default_rng(1)
    for _ in range(200):
        w2 = rng.random(7); w2[rng.integers(7)] = 0.0
        u0 = float(rng.random())
        c = np.cumsum(w2); c = c / c[-1]
        u = (u0 + np.arange(16)) / 16
        assert np.array_equal(systematic(w2, 16, u0), np.minimum(np.searchsorted(c, u, side="right"), 6))
    return True


def test_summary_states():
    """summarize_v4 on a synthetic input (2 cells, 3 seeds, one stream each; seed 12 has no rows in cell B, the state
    "other on only" has rows in cell A only): the four recall-state shares of every line (cells and pooled) sum to 1,
    the pooled state lines use the cells and seeds of the difference (seed 12 dropped and named), a state without rows
    has share 0 and no mean; a difference of exactly 0 in every seed is called identical; retrieval files without rows
    or without columns are skipped, a missing one stops the script."""
    import gzip
    import tempfile
    from pathlib import Path
    import pandas as pd
    from calib.recall import summarize_v4 as S4
    rows = []
    states = [c for c, _ in S4.STATES]
    for cell in ("A", "B"):
        for seed in (10, 11, 12):
            if cell == "B" and seed == 12:
                continue
            n = {"both_on": 6, "ref_on_only": 2, "other_on_only": 2 if cell == "A" else 0, "both_off": 2 + seed - 10}
            tot = sum(n.values())
            key = f"s{seed}_x"
            rows.append(dict(kind="diff", name="a - b", metric="rmse_f", subset="all", sum=0.1 * tot, n=tot, n_ref=np.nan,
                             cell=cell, key=key, seed=seed))
            rows.append(dict(kind="diff", name="c - d", metric="rmse_f", subset="all", sum=0.0, n=tot, n_ref=np.nan,
                             cell=cell, key=key, seed=seed))
            for st in states:
                rows.append(dict(kind="diffon", name="a - b", metric="rmse_f", subset=f"all|{st}", sum=0.1 * n[st], n=n[st],
                                 n_ref=tot, cell=cell, key=key, seed=seed))
    A = S4.aggregate(pd.DataFrame(rows), ["A", "B"])
    on = A[A.kind == "diffon"]
    for cell, g in on.groupby("cell"):
        assert len(g) == 4 and abs(g.share.sum() - 1) < 1e-12, (cell, g.share.tolist())
    P = on[on.cell == "pooled(A+B)"].set_index("subset")
    assert set(P.dropped) == {"12"} and set(P.seeds_diff) == {2}
    oo = P.loc["all|other_on_only"]
    assert abs(oo.share - np.mean([0.5 * 2 / 12 + 0.5 * 0, 0.5 * 2 / 13 + 0.5 * 0])) < 1e-12 and oo.n_seeds == 2
    b = on[(on.cell == "B") & (on.subset == "all|other_on_only")].iloc[0]
    assert b.share == 0 and b.n_rows == 0 and not np.isfinite(b["mean"])
    d = A[(A.kind == "diff") & (A.name == "c - d") & (A.cell == "pooled(A+B)")].iloc[0]
    assert S4.call(d.lo, d.hi, "c", "d", d["mean"]).startswith("identical")
    assert S4.call(-0.1, 0.1, "c", "d", 0.0).startswith("too wide")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "retr").mkdir()
        with gzip.open(Path(tmp) / "retr" / "j1.csv.gz", "wt") as f:
            f.write("\n")
        with gzip.open(Path(tmp) / "retr" / "j2.csv.gz", "wt") as f:
            f.write("head,t,n,n_ent,Qsize,n_sel,sel_corr_w,revisit\n")
        for j in ("j1", "j2"):
            q = S4._retr([str(Path(tmp) / "raw" / f"{j}.csv.gz")])
            assert len(q) == 0 and S4.RETR_COLS <= set(q.columns)
        try:                                       # a missing retrieval file is an error, never skipped silently
            S4._retr([str(Path(tmp) / "raw" / "j3.csv.gz")])
        except SystemExit:
            pass
        else:
            raise AssertionError("missing retrieval file not reported")
    return dict(pooled_shares={k[4:]: round(v, 4) for k, v in P.share.items()})


def test_summary_inputs():
    """summarize_v4 / summarize_pf input checks on synthetic folders: (1) a method present in two folders must have the
    same rows and every column of the union equal (a change of th_hi90 alone stops the script, in either folder order,
    the message gives the largest absolute difference; so do a missing row, a change in the last bit of a float, and an
    extra column with a value; an extra column that is NaN everywhere does not stop it); its retrieval rows likewise
    (a changed Qsize or a missing row stops it, equal rows are kept once); a (method, t) key in two rows of one file
    stops it; (2) a job without its raw or retrieval file stops the script in strict mode and names the file (at most
    10 paths and a count), with allow_incomplete it is skipped in every folder of the cell and listed; (3) a "|" in a
    column name is escaped in the Markdown header; (4) summarize_pf.one_diag returns an empty frame for a header-only v4
    pfdiag file (column names, no mean_g, no rows) and for a file without columns, and reads rows without the grid
    columns (mean_g, sd_g, w1 = NaN)."""
    import gzip
    import json
    import re
    import tempfile
    from pathlib import Path
    import pandas as pd
    from calib.recall import summarize_pf as SP
    from calib.recall import summarize_v4 as S4
    T = 6
    base = dict(t=np.arange(1, T + 1), theta_hat=np.linspace(1, 2, T), theta_filt=np.linspace(1, 2, T), theta_star=1.5,
                pi_rec_filt=np.nan, rmse_f=0.1, ls_joint=-1.0, cov90=1.0, recall_on=0, revisit=0, n_true=1, seg=0,
                th_lo90=1.0, th_hi90=2.0, dmin_prev=np.nan)
    raw = pd.concat([pd.DataFrame(dict(base, method=m)) for m in ("PS-B-BRPC-F", "SR-B-BRPC-F:off")], ignore_index=True)
    lab = {"SR-B-BRPC-F:off": "off"}
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def folder(name, df, retr=True, rawfile=True, retr_rows=None):
            d = tmp / name
            for sub in ("meta", "raw", "retr"):
                (d / sub).mkdir(parents=True, exist_ok=True)
            (d / "profile.json").write_text(json.dumps(dict(profile="p4S6", job_keys=["s10_x"])))
            (d / "meta" / "s10_x.json").write_text(json.dumps(dict(job=dict(version="v4", seed=10),
                                                                    heads=[dict(name="SR-B-BRPC-F:off", disabled=True)])))
            if rawfile:
                df.to_csv(d / "raw" / "s10_x.csv.gz", index=False)
            if retr and retr_rows is not None:
                retr_rows.to_csv(d / "retr" / "s10_x.csv.gz", index=False)
            elif retr:
                with gzip.open(d / "retr" / "s10_x.csv.gz", "wt") as f:
                    f.write("head,t,n,n_ent,Qsize,n_sel,sel_corr_w,revisit\n")
            return d
        a = folder("A", raw)
        bad = raw.copy()
        bad.loc[3, "th_hi90"] = 1.2
        b = folder("B", bad)
        c = folder("C", raw.drop(index=4))
        e = folder("E", raw)
        fa, fb, fc, fe = (str(x / "raw" / "s10_x.csv.gz") for x in (a, b, c, e))
        assert len(S4.stream_frame([fa, fe], lab)) == len(S4.stream_frame([fa], lab))
        ulp = raw.copy()
        ulp.loc[2, "th_hi90"] = np.nextafter(2.0, 3.0)
        fu = str(folder("U", ulp) / "raw" / "s10_x.csv.gz")
        fn = str(folder("N", raw.assign(extra=np.nan)) / "raw" / "s10_x.csv.gz")
        fv = str(folder("V", raw.assign(extra=np.where(raw.t == 2, 5.0, np.nan))) / "raw" / "s10_x.csv.gz")
        fd = str(folder("D", pd.concat([raw, raw.iloc[[0]]], ignore_index=True)) / "raw" / "s10_x.csv.gz")
        assert len(S4.stream_frame([fa, fn], lab)) == len(S4.stream_frame([fn, fa], lab)) == len(S4.stream_frame([fa], lab))
        for fs, what in (([fa, fb], "th_hi90"), ([fb, fa], "th_hi90"), ([fa, fb], "largest absolute difference 0.8"),
                         ([fa, fc], "other rows"), ([fc, fa], "other rows"), ([fa, fu], "th_hi90"), ([fu, fa], "th_hi90"),
                         ([fa, fv], "extra"), ([fv, fa], "extra"), ([fd], "share their key"), ([fa, fd], "share their key")):
            try:
                S4.stream_frame(fs, lab)
            except SystemExit as x:
                assert what in str(x), (what, str(x))
            else:
                raise AssertionError(f"no stop for {what}")
        # retrieval rows of a head present in both folders
        rr = pd.DataFrame(dict(head="SR-B-BRPC-F:off", t=[2, 3, 3], n=1, n_ent=2, Qsize=[1, 0, 1], n_sel=1, sel_corr_w=0.5,
                               revisit=0, event=[np.nan, np.nan, "r2"]))
        r1 = str(folder("R1", raw, retr_rows=rr) / "raw" / "s10_x.csv.gz")
        r2 = str(folder("R2", raw, retr_rows=rr) / "raw" / "s10_x.csv.gz")
        r3 = str(folder("R3", raw, retr_rows=rr.assign(Qsize=[1, 1, 1])) / "raw" / "s10_x.csv.gz")
        r4 = str(folder("R4", raw, retr_rows=rr.iloc[:2]) / "raw" / "s10_x.csv.gz")
        assert len(S4._retr([r1, r2])) == 2                                  # search steps of the first folder, once
        for fs, what in (([r1, r3], "Qsize"), ([r3, r1], "Qsize"), ([r1, r4], "other rows"), ([r1, fa], "other rows")):
            try:
                S4._retr(fs)
            except SystemExit as x:
                assert what in str(x), (what, str(x))
            else:
                raise AssertionError(f"no stop for retrieval {what}")
        out["duplicate heads"] = "raw and retrieval rows checked on every column (union) and row, both folder orders"
        # (2) missing files
        g = folder("G", raw, retr=False)
        h = folder("H", raw, rawfile=False)
        for dirs, miss in (([str(a), str(g)], g / "retr" / "s10_x.csv.gz"), ([str(h)], h / "raw" / "s10_x.csv.gz")):
            try:
                S4.load_cell("X", dirs, False, [])
            except SystemExit as x:
                assert str(miss) in str(x), str(x)
            else:
                raise AssertionError("strict mode did not stop")
            notes = []
            keys, labmaps, files, info = S4.load_cell("X", dirs, True, notes)
            assert keys == ["s10_x"] and not labmaps and not files and len(notes) == 1 and str(miss) in notes[0]
        many = tmp / "M"
        many.mkdir()
        (many / "profile.json").write_text(json.dumps(dict(profile="p4S6", job_keys=[f"s10_j{i}" for i in range(12)])))
        try:
            S4.load_cell("X", [str(many)], False, [])
        except SystemExit as x:
            assert "and 26 more files" in str(x) and str(x).count(".csv.gz") + str(x).count(".json") <= 10, str(x)
        else:
            raise AssertionError("strict mode did not stop")
        out["missing files"] = "strict: stop naming the file; allow_incomplete: job skipped in every folder and listed"
    # (3) Markdown header
    hd = S4.md_head(["head", "cell"] + [t for _, t in S4.RDIAG])
    n = len(S4.RDIAG) + 2
    assert len(re.split(r"(?<!\\)\|", hd[0])) == n + 2 and hd[1].count("|") == n + 1
    out["markdown"] = f"{n} header columns"
    # (4) summarize_pf: header-only and column-less pfdiag files
    with tempfile.TemporaryDirectory() as tmp:
        f1 = Path(tmp) / "h.csv.gz"
        pd.DataFrame(columns=["head", "kind", "t", "tau", "n", "ess", "mean_p", "sd_p", "theta_star", "seed"]).to_csv(f1, index=False)
        f2 = Path(tmp) / "e.csv.gz"
        with gzip.open(f2, "wt") as f:
            f.write("\n")
        for f in (f1, f2):
            assert SP.one_diag((str(f), "X")).empty
        f3 = Path(tmp) / "r.csv.gz"
        pd.DataFrame(dict(head=["SR-B-BRPC-F:e0.45:tfp"], kind=["search"], t=[3], tau=[2], n=[1], ess=[50.0], mean_p=[1.2],
                          sd_p=[0.1], theta_star=[1.0], seed=[10])).to_csv(f3, index=False)
        d3 = SP.one_diag((str(f3), "X"))
        assert len(d3) == 1 and d3[["mean_g", "sd_g", "w1", "dmean", "err_g"]].isna().all().all() and d3.err_p.iloc[0] > 0
    out["pfdiag"] = "header-only and empty files give no rows (listed by load as empty); rows without grid columns read"
    return out


def test_wiring(T=160):
    """Short real stream (design S, batch 6, 160 batches): which data each head of the 2 x 2 reads, identity of the
    shared heads, and common random numbers: on the random-stream positions of their reference (as in the runner's
    heads_v4) the hard heads thonly / both and neither / donly have the same theta in every row (theta_filt,
    theta_hat, th_lo90, th_hi90, recall_on) and differ only in the forecast (the discrepancy)."""
    import contextlib
    import os
    import pandas as pd
    from calib.recall import driver as D
    from calib.recall import fastfit
    from calib.recall import learner as Lm
    from calib.recall import theta_fuse_pf as PF
    from calib.recall.driver import HeadSpec, PassConfig, run_pass
    fastfit.install()
    torch.set_num_threads(1)
    st = _stream("S", seed=5, batch_size=6, phase_mode="reset")
    tk = dict(tf_q=0.05, tf_h=0.02, tf_wflat=0.02, tf_fc="pred", tf_rep="particle", eps=0.45, beta=1.0, m=6)
    mk = dict(mix="M1", alpha=0.2, pi_start="dist")
    base = [HeadSpec("off", disabled=True), HeadSpec("both", rng_index=60, th_fuse="hist", **tk),
            HeadSpec("both:M1", rng_index=61, th_fuse="hist", **tk, **mk),
            HeadSpec("donly", rng_index=62, th_fuse="flat", **tk)]
    new = [HeadSpec("thonly", rng_index=60, th_fuse="hist", tf_delta="fresh", **tk),
           HeadSpec("neither", rng_index=62, th_fuse="flat", tf_delta="fresh", **tk),
           HeadSpec("loc", rng_index=84, th_fuse="flat", tf_delta="fresh", tf_on="always", **tk),
           HeadSpec("loc:M1", rng_index=85, th_fuse="flat", tf_delta="fresh", tf_on="always", **tk, **dict(mk, pi_start="half")),
           HeadSpec("uni", rng_index=60, th_fuse="hist", qw="uniform", **tk),
           HeadSpec("top1", rng_index=60, th_fuse="hist", qw="top1", **tk)]
    log = dict(cur=None, cks={}, smo={}, dist={}, fresh={})
    orig = dict(head_step=D.head_step, pair_e=D.pair_e, from_fused=Lm.RecalledLearner.from_fused.__func__, init=PF.ParticleThetaFuser.__init__)

    class Smo(dict):
        def __getitem__(self, k):
            if log["cur"] is not None:
                log["smo"][log["cur"]] = log["smo"].get(log["cur"], 0) + 1
            return dict.__getitem__(self, k)

    def head_step(h, *a, **k):
        log["cur"] = h.spec.name
        try:
            return orig["head_step"](h, *a, **k)
        finally:
            log["cur"] = None

    def pair_e(sp, *a, **k):
        log["dist"][sp.name] = log["dist"].get(sp.name, 0) + 1
        return orig["pair_e"](sp, *a, **k)

    def from_fused(cls, cks, entrances, q, theta, pf_cfg, emulator, kw, **fk):
        nm = log["cur"]
        log["cks"][nm] = log["cks"].get(nm, 0) + len(cks)
        if fk.get("delta") == "fresh":
            log["fresh"][nm] = log["fresh"].get(nm, 0) + 1
        return orig["from_fused"](cls, cks, entrances, q, theta, pf_cfg, emulator, kw, **fk)

    def init(self, *a, **k):
        orig["init"](self, *a, **k)
        self.smo = Smo()
    pc = PassConfig(local_method="PS-B-BRPC-F", sigma_eps=0.2, max_batches=T, intervals=True)
    pc1 = PassConfig(local_method="PS-B-BRPC-F", sigma_eps=0.2, max_batches=T, intervals=True, theta_ci=True)
    try:
        D.head_step, D.pair_e = head_step, pair_e
        Lm.RecalledLearner.from_fused = classmethod(from_fused)
        PF.ParticleThetaFuser.__init__ = init
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            r1, q1, _, m1 = run_pass(st, pc1, base + new, seed=5)
    finally:
        D.head_step, D.pair_e = orig["head_step"], orig["pair_e"]
        Lm.RecalledLearner.from_fused = classmethod(orig["from_fused"])
        PF.ParticleThetaFuser.__init__ = orig["init"]
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
        r0, q0, _, _ = run_pass(st, pc, base, seed=5)
        pc2 = PassConfig(local_method="PS-B-BRPC-F", sigma_eps=0.2, max_batches=T, intervals=True, theta_ci=True)
        r2, _, _, _ = run_pass(st, pc2, base, seed=5)
    a, b, c = pd.DataFrame(r0), pd.DataFrame(r1), pd.DataFrame(r2)
    b = b[b.method.isin(set(a.method))].reset_index(drop=True)
    assert list(b.columns) == list(c.columns) and b.equals(c), "shared heads changed by the new heads"
    assert a.equals(c[a.columns]) and {"th_lo90", "th_hi90"} <= set(c.columns) and "th_lo90" not in a.columns
    # common random numbers: theta of a hard particle head does not read its discrepancy
    Rr = pd.DataFrame(r1)
    g = lambda n: Rr[Rr.method == n].set_index("t")
    crn = {}
    for x, y in (("thonly", "both"), ("neither", "donly")):
        X, Y = g(x), g(y)
        assert (X.recall_on == 1).sum() > 0
        for col in ("recall_on", "theta_filt", "theta_hat", "th_lo90", "th_hi90"):
            assert X[col].equals(Y[col]), (x, y, col)
        dif = (X.rmse_f != Y.rmse_f)
        assert dif.any() and not dif[X.recall_on == 0].any(), (x, y)    # forecasts differ only while recalled
        crn[f"{x}={y}"] = f"theta identical in {len(X)} rows; forecast differs in {int(dif.sum())} of {int((X.recall_on == 1).sum())} recalled rows"
    # who reads what
    assert log["cks"].get("both", 0) > 0 and log["cks"].get("donly", 0) > 0            # delta borrowed: checkpoints
    for h in ("thonly", "neither", "loc"):
        assert log["cks"].get(h, 0) == 0 and log["fresh"].get(h, 0) > 0, h              # no checkpoint of history
    assert log["smo"].get("both", 0) > 0 and log["smo"].get("thonly", 0) > 0            # theta prior from history
    for h in ("donly", "neither", "loc"):
        assert log["smo"].get(h, 0) == 0, h                                              # flat prior: no history
    assert log["dist"].get("loc", 0) == 0 and log["dist"].get("neither", 0) > 0         # no search for loc
    R = pd.DataFrame(r1)
    loc = R[R.method == "loc"]
    assert (loc.recall_on == 1).all(), "the head without history is active from the first batch"
    lm1 = R[R.method == "loc:M1"]
    assert (lm1.pi_rec.iloc[0] == 0.5)
    Q = pd.DataFrame(q1)
    assert (Q[Q["head"] == "loc"].n_ent == 0).all() and Q[Q["head"] == "loc"].tf_err.notna().all()
    for h in ("thonly", "uni", "top1"):
        assert (R[R.method == h].recall_on == 1).sum() > 0, h
    top = Q[(Q["head"] == "top1") & Q.n_sel.notna()]
    assert (top.n_sel[top.Qsize > 0] == 1).all()
    return dict(rows=len(R), reads={k: dict(log[k]) for k in ("cks", "smo", "dist", "fresh")},
                loc_on=int(len(loc)), thonly_on=int((R[R.method == "thonly"].recall_on == 1).sum()), crn=crn)


def test_wiring_obs(T_h=120, T_s=100):
    """Observed-input distance on real streams (heads both and both:obs on the same random-stream position):
    design H + gate (120 batches): the observed-input evaluation is used, and only for current batches that miss a
    quarter of [0, 1]; design S (100 batches, every batch covers [0, 1]): the obs head equals the grid-distance head in
    every row and every retrieval row (Qsize, selections, decisions, forecasts), and the observed-input evaluation is
    never used."""
    import contextlib
    import os
    import pandas as pd
    from calib.recall import driver as D
    from calib.recall import fastfit
    from calib.recall.driver import HeadSpec, PassConfig, quarter_mask, run_pass
    fastfit.install()
    torch.set_num_threads(1)
    tk = dict(tf_q=0.05, tf_h=0.02, tf_wflat=0.02, tf_fc="pred", tf_rep="particle", eps=0.45, beta=1.0, m=6)
    seen = []
    orig = D.ObsDist.e

    def e(self, js, c):
        seen.append((int(c), quarter_mask(np.asarray(self.batches[int(c)]["x"], float).reshape(-1))))
        return orig(self, js, c)
    out = {}
    try:
        D.ObsDist.e = e
        for design, T, gate in (("H", T_h, "-Gate"), ("S", T_s, "")):
            seen.clear()
            st = _stream(design, seed=5, phase_mode="reset")
            heads = [HeadSpec("both", rng_index=60, th_fuse="hist", **tk), HeadSpec("obs", rng_index=60, th_fuse="hist", dist="obs", **tk)]
            pc = PassConfig(local_method="PS-B-BRPC-F" + gate, sigma_eps=0.2, max_batches=T, intervals=True, theta_ci=True)
            with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
                rows, retr, _, _ = run_pass(st, pc, heads, seed=5)
            R, Q = pd.DataFrame(rows), pd.DataFrame(retr)
            A = R[R.method == "both"].drop(columns="method").reset_index(drop=True)
            B = R[R.method == "obs"].drop(columns="method").reset_index(drop=True)
            QA = Q[Q["head"] == "both"].drop(columns="head").reset_index(drop=True)
            QB = Q[Q["head"] == "obs"].drop(columns="head").reset_index(drop=True)
            part = sum(quarter_mask(np.asarray(b["x"], float).reshape(-1)) != 15 for b in st.batches[:T])
            if design == "H":
                assert part > 0 and len(seen) > 0, "the observed-input distance was not used on design H"
                assert all(m != 15 for _, m in seen), "observed-input distance evaluated for a batch that covers [0, 1]"
                same_q = len(QA) == len(QB) and QA.Qsize.equals(QB.Qsize)
                out["H"] = dict(partial_batches=int(part), obs_evaluations=len(seen), current_batches=len({c for c, _ in seen}),
                                retrieval_rows=len(QA), Qsize_identical=bool(same_q))
            else:
                assert part == 0 and not seen, "design S has a partial batch or used the observed-input distance"
                assert A.equals(B), "obs head differs from the grid head on a full-coverage stream"
                assert QA.equals(QB), "retrieval rows (Qsize, selections, decisions) differ on a full-coverage stream"
                out["S"] = dict(rows=len(A), retrieval_rows=len(QA), identical=True)
    finally:
        D.ObsDist.e = orig
    return out


if __name__ == "__main__":
    r = test_obs_distance()
    print("obs distance:", {k: (f"{v:.3g}" if isinstance(v, float) else v) for k, v in r.items()})
    test_select_q()
    print("retrieval weights: softmax = earlier arithmetic; uniform / top1 as defined")
    print("recurrence:", test_recurrence())
    print("theta interval:", test_theta_interval())
    test_small_fixes()
    print("norm_w / systematic fixes: finite inputs unchanged")
    print("summary (synthetic):", test_summary_states())
    print("summary inputs (synthetic):", test_summary_inputs())
    if "--slow" in sys.argv:
        print("2 x 2 wiring:", test_wiring())
        print("observed-input distance wiring:", test_wiring_obs())
