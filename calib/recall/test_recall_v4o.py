"""Checks of the v4o options (retrieval diagnostics of the particle fused head; docs/notes/recall_versions.md, workdoc
section "v4o").
    python -m calib.recall.test_recall_v4o

1. true distances (oracle.OracleTruth, step_distances) against a direct evaluation on a real stream (theta* of the
   batches; the discrepancy built from eta and y_sim and integrated by adaptive quadrature), lam = 1 and lam = 0.5;
2. selection rules (oracle.response_rank, select_oracle / select_random / select_all): count k_t, weights (the response
   weights in oracle order; top1; equal), candidates outside Q_t, ties, the response order of the lists; an oracle
   distance that ranks like the response rule returns the response rule's (entrances, weights) exactly;
3. head options and runner: validation (allowed combinations, oracle flag), retrieval keys and job signatures (every
   earlier head unchanged), the base heads and jobs of the v4o profiles = those of the v4 profiles;
4. short real stream (design S, batch 6, 120 batches, 64 particles):
   - options off: adding the v4o heads and oracle_diag leaves the base heads unchanged (rows, retrieval rows, labels,
     particle diagnostics); without them no new column and the truth is never built;
   - every v4o head searches as the reference (k_t at every step), its entrance sets have the matched count, a hard
     row whose governing step had identical sets equals the reference's row, the hard oracle-dl heads have the
     reference's theta in every row, the M1 start weights are the reference's, every head's generators end in the
     reference's state (draws in step), the window-end prior never clips, the d_delta of the theta-prior set
     (o_th_ddl) matches the sets it can be checked against;
   - an oracle distance that ranks like the response rule makes every "match" oracle head (M0 and M1) equal to the
     reference in every row;
   - window-end prior with m = 1 (n = 1 only) = the reference in every row;
   - switching :rnd on does not change any other head; perturbing the truth changes only the oracle heads;
   - a head that is not an oracle may not read an oracle head (vague_head, leader): the pass stops;
5. summarize_v4o on a synthetic input: labels, decision calls, the split by identical / different sets, checks,
   markdown tables (escaped pipes), strictness about versions and missing files; the hard oracle-dl check on the theta
   estimates themselves, a stream without retrieval rows, the runtime table, the first-visit share of steps with a
   candidate of the current regime, d_delta of the random set, o_same missing or not on exactly the recall rows.
"""
from __future__ import annotations

import contextlib
import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch

TK = dict(tf_q=0.05, tf_h=0.02, tf_wflat=0.02, tf_fc="pred", tf_rep="particle", eps=0.45, beta=1.0, m=6, th_fuse="hist")
MK = dict(mix="M1", alpha=0.2, pi_start="dist")
TUNED = {"alpha": 0.2, "pi_start": "dist", "sigma_eps": 0.2, "eps": 1.5, "beta": 0.3, "m": 6,
         "alt": [{"name": "e0.45", "m": 6, "eps": 0.45, "beta": 1.0}],
         "tf": {"fc": "pred", "q": 0.05, "h": 0.02, "wflat": 0.02, "particle": {"M": 0, "rng_index": 60}}}


def _stream(design="S", seed=5, **kw):
    from calib.recall.multiregime import MRConfig, make_stream
    if design == "S":
        kw.setdefault("batch_size", 6)
    return make_stream(seed, MRConfig(design=design, phase_mode="reset", **kw))


# ---------------------------------------------------------------------------------------------------- 1. distances
def test_distances():
    from scipy.integrate import quad
    from types import SimpleNamespace
    from calib.recall.multiregime import eta
    from calib.recall.oracle import OracleTruth, step_distances
    worst = 0.0
    for lam in (1.0, 0.5):
        st = _stream("S", lam=lam)
        T = 200
        ot = OracleTruth(st, T)
        B = st.batches

        def dlt(b, x):
            th = float(B[b]["th"])
            return lam * (eta(x, B[b]["phi"]) - (np.sin(5.0 * th * x) + 5.0 * x))
        for (a, c) in ((3, 50), (10, 11), (40, 170), (0, 199)):
            ht = (float(B[a]["th"]) - float(B[c]["th"])) ** 2
            hd = quad(lambda x: (dlt(a, np.array([x]))[0] - dlt(c, np.array([x]))[0]) ** 2, 0.0, 1.0, limit=200, epsabs=1e-13)[0]
            gt = float(ot.pair_d2_theta(np.array([a]), np.array([c]))[0])
            gd = float(ot.pair_d2_delta(np.array([a]), np.array([c]))[0])
            assert gt == ht, (a, c, gt, ht)
            assert abs(gd - hd) <= 1e-4 * max(hd, 1e-3), (lam, a, c, gd, hd)   # midpoint rule, 400 points
            worst = max(worst, abs(gd - hd) / max(hd, 1e-12))
        # step distances: mean over the aligned pairs (tau + r, a + r) of the window
        tr = SimpleNamespace(oracle=ot, tau=150)
        ents = np.array([5, 40, 90])
        R = [0, 1, 2]
        d2t, d2d = step_distances(tr, 152, ents, R)
        for i, a in enumerate(ents):
            ht = np.mean([(float(B[a + r]["th"]) - float(B[150 + r]["th"])) ** 2 for r in R])
            hd = np.mean([quad(lambda x: (dlt(a + r, np.array([x]))[0] - dlt(150 + r, np.array([x]))[0]) ** 2, 0, 1,
                               limit=200, epsabs=1e-13)[0] for r in R])
            assert abs(d2t[i] - ht) <= 1e-15 and abs(d2d[i] - hd) <= 1e-4 * max(hd, 1e-3), (i, d2t[i], ht, d2d[i], hd)
        assert step_distances(tr, 152, ents, R)[0] is d2t                    # cached for the step
        assert step_distances(tr, 152, ents[:2], R)[0] is not d2t
    return dict(max_rel_err_delta=float(worst))


# ---------------------------------------------------------------------------------------------------- 2. selections
def test_selection():
    from calib.recall.driver import HeadSpec, select_q
    from calib.recall import oracle as O
    rng = np.random.default_rng(0)
    sp = HeadSpec("x", eps=0.45, beta=1.0, m=6)
    n_eq = 0
    for trial in range(300):
        nc = int(rng.integers(1, 40))
        D2 = rng.uniform(0, 0.4, nc)
        if trial % 3 == 0:
            D2 = np.round(D2, 2)                                   # ties
        inQ = D2 <= sp.eps ** 2
        if not inQ.any():
            continue
        s = -sp.beta * 3 * D2
        q, keep, qsel = select_q(sp, s, inQ)
        sel_pos = np.flatnonzero(inQ)[keep]
        rank = O.response_rank(D2, inQ, q)
        assert np.array_equal(np.argsort(rank)[: len(sel_pos)], sel_pos), "response order must start with the retained set"
        # an oracle distance that ranks like the response rule returns the response rule's sets exactly
        pos, w = O.select_oracle(D2.copy(), rank, qsel, "match")
        assert np.array_equal(pos, sel_pos) and np.array_equal(w, qsel)
        n_eq += 1
        # any oracle distance: k_t entrances, the response weights in oracle order, listed in the response order
        d2 = rng.uniform(0, 1, nc)
        if trial % 2:
            d2 = np.round(d2, 1)
        pos, w = O.select_oracle(d2, rank, qsel, "match")
        o = np.lexsort((rank, d2))[: len(qsel)]
        assert len(pos) == len(qsel) and set(pos) == set(o)
        assert np.all(np.diff(rank[pos]) > 0), "listed in the response order"
        byd = {int(p): float(x) for p, x in zip(o, -np.sort(-qsel))}
        assert all(byd[int(p)] == float(x) for p, x in zip(pos, w)), "j-th nearest gets the j-th largest weight"
        assert abs(w.sum() - 1.0) < 1e-12
        p1, w1 = O.select_oracle(d2, rank, qsel, "top1")
        assert len(p1) == 1 and p1[0] == o[0] and w1[0] == 1.0
        pr, wr = O.select_random(np.random.default_rng(trial), nc, len(qsel), rank)
        assert len(set(pr)) == len(qsel) and np.all(np.diff(rank[pr]) > 0) and np.allclose(wr, 1.0 / len(qsel))
        pa, wa = O.select_all(nc, rank)
        assert np.array_equal(np.sort(pa), np.arange(nc)) and np.allclose(wa, 1.0 / nc)
    # candidates outside Q_t: the oracle may take them (only the count is matched)
    D2 = np.array([0.01, 0.30, 0.02, 0.5, 0.25])
    inQ = D2 <= 0.2025
    q, keep, qsel = select_q(sp, -3 * D2, inQ)
    rank = O.response_rank(D2, inQ, q)
    pos, w = O.select_oracle(np.array([5.0, 0.0, 4.0, 1.0, 3.0]), rank, qsel, "match")
    assert set(pos) == {1, 3} and len(qsel) == 2
    assert dict(zip(pos.tolist(), w.tolist()))[1] == max(qsel), "the nearest (outside Q_t) gets the largest weight"
    assert list(pos) == sorted(pos, key=lambda p: rank[p])
    # no retained entrance: nothing selected (none -> none)
    assert len(O.select_oracle(D2, rank, np.zeros(0), "match")[0]) == 0
    assert len(O.select_random(np.random.default_rng(1), 5, 0, rank)[0]) == 0
    return dict(trials_identity=n_eq)


# ---------------------------------------------------------------------------------------------------- 3. options, runner
def test_options_and_runner():
    from calib.recall.driver import HeadSpec, retrieval_key, validate_v4o, src_default
    import calib.run_recall_multiregime as R
    ok = [dict(oracle=True, ret_theta="otheta"), dict(oracle=True, ret_delta="odelta"),
          dict(oracle=True, ret_theta="otheta", ret_delta="odelta", ret_sel="top1"), dict(ret_theta="random"),
          dict(ret_theta="all"), dict(tf_prior="end")]
    bad = [dict(ret_theta="otheta"), dict(oracle=True), dict(oracle=True, ret_theta="random"), dict(ret_delta="odelta"),
           dict(ret_theta="random", ret_sel="top1"), dict(tf_prior="end", ret_theta="random"), dict(ret_theta="x"),
           dict(oracle=True, ret_theta="otheta", ret_sel="best"), dict(tf_prior="middle")]
    for kw in ok:
        validate_v4o(HeadSpec("h", **dict(TK, **kw)))
    for kw in bad:
        try:
            validate_v4o(HeadSpec("h", **dict(TK, **kw)))
        except ValueError:
            continue
        raise AssertionError(f"accepted {kw}")
    for kw in (dict(tf_rep="grid"), dict(th_fuse="flat"), dict(qw="uniform"), dict(tf_delta="fresh"), dict(disabled=True),
               dict(pool_w="seg"), dict(pick="random"), dict(mix="M2")):
        try:
            validate_v4o(HeadSpec("h", **dict(TK, ret_theta="random", **kw)))
        except ValueError:
            continue
        raise AssertionError(f"accepted ret_theta='random' with {kw}")
    # every head of the earlier profiles: options at their defaults, retrieval key and job signature unchanged
    for prof in ("p4S6", "p4H", "p4Hn"):
        for ts in ("oracle", "bocpd"):
            loc = R.PS_LOCAL[ts] + ("-Gate" if prof == "p4H" else "")
            for h in R.heads_for(prof, ts, dict(TUNED, tf=dict(TUNED["tf"], v4={"groups": ["base", "abl", "qw", "obs", "grid"]})), loc):
                assert src_default(h) and not any(isinstance(x, str) and x == "v4o" for x in retrieval_key(h))
                assert not {"oracle", "ret_theta", "ret_delta", "ret_sel", "tf_prior"} & set(R._head_sig(h))
    # v4o profiles: base heads and jobs = those of the v4 profile of the cell
    for c in R.P4O_CELLS:
        for ts in ("oracle", "wcusum", "bocpd"):
            loc = R.PS_LOCAL[ts] + R.P4_CELLS[c][1]
            H4 = {h.name: h for h in R.heads_for("p4" + c, ts, TUNED, loc)}
            HO = R.heads_for("p4o" + c, ts, TUNED, loc)
            names = [h.name for h in HO]
            assert len(set(names)) == len(names)
            base = [h for h in HO if src_default(h)]
            sfx = (":e0.45:tfp", ":e0.45:tfp:M1", ":e0.45:tfpflat", ":e0.45:tfpflat:M1")
            assert [h.name for h in base] == [n for n in H4 if n.endswith(":off") or n.endswith(sfx)]
            for h in base:
                assert asdict(h) == asdict(H4[h.name]), h.name
            refs = {h.mix: h for h in H4.values() if h.name.endswith((":e0.45:tfp", ":e0.45:tfp:M1"))}
            keys = {}
            for h in HO:
                if not src_default(h):
                    validate_v4o(h)
                    da, db = asdict(h), asdict(refs[h.mix])
                    for k in ("name", "oracle", "ret_theta", "ret_delta", "ret_sel", "tf_prior"):
                        da.pop(k), db.pop(k)
                    assert da == db, h.name                       # the reference's settings and random positions
                    assert ("v4o" in retrieval_key(h)) and retrieval_key(h) != retrieval_key(refs["M0"])
                    keys.setdefault(retrieval_key(h), []).append(h.mix)
            assert all(sorted(v) == ["M0", "M1"] for v in keys.values()), "every v4o head: one leader and its M1 twin"
        J4, JO = R.build_jobs("p4" + c, TUNED), R.build_jobs("p4o" + c, TUNED)
        assert [R.job_key(j) for j in J4] == [R.job_key(j) for j in JO]
        for a, b in zip(J4, JO):
            assert {k: v for k, v in a.items() if k not in ("profile", "version")} == \
                   {k: v for k, v in b.items() if k not in ("profile", "version", "oracle_diag")}
            assert b["version"] == "v4o" and b["oracle_diag"] is True
    return dict(cells=list(R.P4O_CELLS))


# ---------------------------------------------------------------------------------------------------- 4. real stream
_CACHE = {}


def _heads(m=6, skip=()):
    from calib.recall.driver import HeadSpec
    tk = dict(TK, m=m)
    H = [HeadSpec("off", disabled=True)]

    def pair(name, ri, **kw):
        if name in skip:
            return
        H.append(HeadSpec(name, rng_index=ri, **kw))
        H.append(HeadSpec(name + ":M1", rng_index=ri + 1, **kw, **MK))
    pair("tfp", 60, **tk)
    pair("flat", 62, **dict(tk, th_fuse="flat"))
    return H, pair, tk


def _all_heads(skip=(), m=6):
    H, pair, tk = _heads(m, skip)
    pair("oth", 60, oracle=True, ret_theta="otheta", **tk)
    pair("odl", 60, oracle=True, ret_delta="odelta", **tk)
    pair("oth:odl", 60, oracle=True, ret_theta="otheta", ret_delta="odelta", **tk)
    pair("oth:top1", 60, oracle=True, ret_theta="otheta", ret_sel="top1", **tk)
    pair("odl:top1", 60, oracle=True, ret_delta="odelta", ret_sel="top1", **tk)
    pair("rnd", 60, ret_theta="random", **tk)
    pair("hall", 60, ret_theta="all", **tk)
    pair("wend", 60, tf_prior="end", **tk)
    return H


def _run(name, heads, diag, T=120, P=64, patch=None):
    """One pass (cached by name); returns raw rows, retrieval rows, label rows, particle diagnostics and the Head objects."""
    if name in _CACHE:
        return _CACHE[name]
    from calib.recall import driver as D
    from calib.recall import fastfit
    fastfit.install()
    torch.set_num_threads(1)
    made, orig = [], D.Head.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        made.append(self)
    pc = D.PassConfig(local_method="PS-Oracle-BRPC-F", sigma_eps=0.2, max_batches=T, num_particles=P, intervals=True,
                      theta_ci=True, seg_diag=True, oracle_diag=diag)
    undo = patch() if patch else None
    try:
        D.Head.__init__ = init
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            rows, retr, labs, meta = D.run_pass(_stream(), pc, heads, seed=5)
    finally:
        D.Head.__init__ = orig
        if undo:
            undo()
    out = (pd.DataFrame(rows), pd.DataFrame(retr), pd.DataFrame(labs), pd.DataFrame(meta.get("pfdiag") or []),
           {h.spec.name: h for h in made})
    _CACHE[name] = out
    return out


def _same(a: pd.DataFrame, b: pd.DataFrame, cols=None) -> bool:
    cols = [c for c in (cols if cols is not None else a.columns) if c in a.columns]
    a, b = a[cols].reset_index(drop=True), b[cols].reset_index(drop=True)
    if a.shape != b.shape:
        return False
    for c in cols:
        x, y = a[c], b[c]
        if x.dtype.kind in "fc" or y.dtype.kind in "fc":
            xa, ya = x.to_numpy(float), y.to_numpy(float)
            if not np.array_equal(xa, ya, equal_nan=True):
                return False
        elif not (x.astype(str).to_numpy() == y.astype(str).to_numpy()).all():
            return False
    return True


def _rows_of(df, key, name):
    return df[df[key] == name]


def test_off_unchanged():
    """The base heads are unchanged by the v4o heads and oracle_diag; without them nothing new appears and no truth is
    built."""
    from calib.recall import oracle as O
    H0, _, _ = _heads()

    def forbid():
        old = O.OracleTruth.__init__

        def boom(self, *a, **k):
            raise AssertionError("the truth was built")
        O.OracleTruth.__init__ = boom
        return lambda: setattr(O.OracleTruth, "__init__", old)
    r0, q0, l0, p0, _ = _run("base", H0, False, patch=forbid)
    r1, q1, l1, p1, _ = _run("all", _all_heads(), True)
    assert not [c for c in q0.columns if c.startswith("o_") or c in ("n_true", "wend_clip", "wend_skip")]
    assert "o_same" not in r0.columns and "o_gov_t" not in r0.columns
    for nm in [h.name for h in H0]:
        assert _same(_rows_of(r0, "method", nm), _rows_of(r1, "method", nm), r0.columns), nm
        if len(_rows_of(q0, "head", nm)):
            assert _same(_rows_of(q0, "head", nm), _rows_of(q1, "head", nm), q0.columns), nm
        if len(l0) and "head" in l0.columns:
            assert _same(_rows_of(l0, "head", nm), _rows_of(l1, "head", nm), l0.columns), nm
        if len(p0):
            assert _same(_rows_of(p0, "head", nm), _rows_of(p1, "head", nm), p0.columns), nm
    local = [m for m in r0.method.unique() if m.startswith("PS-")]
    for nm in local:
        assert _same(_rows_of(r0, "method", nm), _rows_of(r1, "method", nm), r0.columns)
    # controls without truth: the truth is not built when no head is an oracle and oracle_diag is off
    H, pair, tk = _heads(m=6)
    pair("rnd", 60, ret_theta="random", **tk)
    pair("hall", 60, ret_theta="all", **tk)
    pair("wend", 60, tf_prior="end", **tk)
    _run("ctrl_notruth", H, False, patch=forbid)
    return dict(base_heads=len(H0), rows=len(r0))


def test_counts_identity_crn():
    r, q, _, pf, heads = _run("all", _all_heads(), True)
    ref = _rows_of(q, "head", "tfp").set_index("t")
    out = {}
    for nm, col, kind in (("oth", "o_th_n", "k"), ("odl", "o_dl_n", "k"), ("oth:odl", "o_th_n", "k"), ("oth:odl", "o_dl_n", "k"),
                          ("oth:top1", "o_th_n", "1"), ("odl:top1", "o_dl_n", "1"), ("rnd", "o_th_n", "k"), ("hall", "o_th_n", "all"),
                          ("oth:top1", "o_dl_n", "k"), ("odl:top1", "o_th_n", "k"), ("rnd", "o_dl_n", "k"), ("hall", "o_dl_n", "k")):
        x = _rows_of(q, "head", nm).set_index("t")
        assert x.index.equals(ref.index), nm
        for c in ("n", "n_ent", "Qsize", "n_sel"):
            assert (x[c] == ref[c]).all(), (nm, c)                        # the same search (k_t at every step)
        m = x.n_sel > 0
        want = {"k": x.n_sel, "1": 1, "all": x.n_ent}[kind]
        assert (x.loc[m, col] == (want[m] if kind != "1" else 1)).all(), (nm, col)
        assert x.loc[~m, col].isna().all() if col in x.columns else True
    # hard rows whose governing step had identical sets = the reference's rows; oracle-dl hard theta = reference theta
    num = [c for c in r.columns if r[c].dtype.kind in "fi" and c not in ("o_same", "o_gov_t", "t")]
    R0 = _rows_of(r, "method", "tfp").set_index("t")
    for nm in ("oth", "odl", "oth:odl", "oth:top1", "odl:top1", "rnd", "hall"):
        x = _rows_of(r, "method", nm).set_index("t")
        assert (x.recall_on == R0.recall_on).all() and x.o_same.notna().eq(x.recall_on == 1).all(), nm
        s1 = x.o_same == 1
        assert _same(x.loc[s1, num], R0.loc[s1[s1].index, num]), nm
        out[f"identical_rows_{nm}"] = int(s1.sum())
    for nm in ("odl", "odl:top1"):
        x = _rows_of(r, "method", nm).set_index("t")
        assert _same(x[["theta_filt", "theta_hat", "th_lo90", "th_hi90"]], R0[["theta_filt", "theta_hat", "th_lo90", "th_hi90"]]), nm
    assert out["identical_rows_oth"] > 0 and out["identical_rows_odl"] > 0
    # M1 start weight = the reference's (response distance): the row after the first matched search step of every
    # segment of the tracker holds the start weight
    M1 = _rows_of(r, "method", "tfp:M1").set_index("t")
    hit = ref[ref.n_sel > 0].reset_index().groupby("tau").t.min() + 1
    st = [t for t in hit if t in M1.index]
    assert st and (M1.loc[st, "recall_on"] == 1).all()
    for nm in ("oth", "odl", "oth:odl", "oth:top1", "odl:top1", "rnd", "hall", "wend"):
        x = _rows_of(r, "method", nm + ":M1").set_index("t")
        assert (x.recall_on == M1.recall_on).all(), nm
        assert np.array_equal(x.loc[st, "pi_rec"].to_numpy(float), M1.loc[st, "pi_rec"].to_numpy(float)), nm
    out["m1_starts"] = int(len(st))
    # draws in step: every generator of a v4o leader ends in the reference's state; :rnd's selection generator is its own
    g0 = heads["tfp"]
    for nm in ("oth", "odl", "oth:odl", "oth:top1", "odl:top1", "rnd", "hall", "wend"):
        h = heads[nm]
        assert h.pf_rng.bit_generator.state == g0.pf_rng.bit_generator.state, nm
        assert torch.equal(h.rng.state, g0.rng.state), nm
    assert hasattr(heads["rnd"], "sel_rng") and not hasattr(heads["tfp"], "sel_rng")
    w = _rows_of(q, "head", "wend")
    assert (w.loc[w.n_sel > 0, "wend_clip"] == 0).all() and (w.loc[w.n_sel > 0, "wend_skip"] == w.loc[w.n_sel > 0, "n"] - 1).all()
    # oracle diagnostics columns: every candidate step of every searching head, evaluation only
    for c in ("n_true", "o_ne_th", "o_dth_best", "o_ddl_best"):
        assert ref.loc[ref.n_ent > 0, c].notna().all()
    assert (ref.o_dth_best <= ref.o_dth_resp1 + 1e-15).all() and (ref.o_ddl_best <= ref.o_ddl_resp1 + 1e-15).all()
    m = ref.n_sel > 0
    assert (ref.loc[m, "o_dth_oq"] <= ref.loc[m, "o_dth_respq"] + 1e-12).all()
    assert (ref.loc[m, "o_ddl_oq"] <= ref.loc[m, "o_ddl_respq"] + 1e-12).all()
    # o_th_ddl (evaluation only): d_delta of the theta-prior set, at the matched steps of every head with sets of its own;
    # hall = the mean over all candidates, a head with the response theta prior = the q-weighted response set, rnd (equal
    # weights on random candidates) not below the best candidate
    for nm in ("oth", "odl", "oth:odl", "oth:top1", "odl:top1", "rnd", "hall"):
        x = _rows_of(q, "head", nm).set_index("t")
        assert x.loc[m, "o_th_ddl"].notna().all() and x.loc[~m, "o_th_ddl"].isna().all(), nm
        assert (x.o_th_ddl[m] >= ref.o_ddl_best[m] - 1e-15).all(), nm
    x = _rows_of(q, "head", "hall").set_index("t")
    assert np.allclose(x.o_th_ddl[m], ref.o_ddl_all[m], rtol=1e-12, atol=0)
    for nm in ("odl", "odl:top1"):
        x = _rows_of(q, "head", nm).set_index("t")
        assert np.allclose(x.o_th_ddl[m], ref.o_ddl_respq[m], rtol=1e-13, atol=0), nm
    x = _rows_of(q, "head", "rnd").set_index("t")
    assert (x.o_th_ddl[m] != ref.o_ddl_respq[m]).any(), "rnd's random set = the response set at every step?"
    out["search_steps"] = int((ref.n_ent > 0).sum())
    out["matched_steps"] = int(m.sum())
    return out


def test_identity_when_oracle_ranks_like_response():
    """With the oracle distance replaced by the response distance D^2, the "match" oracle heads retain the response
    rule's sets and weights at every step and equal the reference (M0 and M1) in every row."""
    from calib.recall import driver as D
    from calib.recall import oracle as O
    keep = {}

    def patch():
        o_src, o_dist = D._v4o_sources, O.step_distances

        def src(h, tr, t, ents, R, D2, *a, **k):
            keep["D2"] = D2
            return o_src(h, tr, t, ents, R, D2, *a, **k)

        def dist(tr, t, ents, R):
            return keep["D2"].copy(), keep["D2"].copy()
        D._v4o_sources, O.step_distances = src, dist

        def undo():
            D._v4o_sources, O.step_distances = o_src, o_dist
        return undo
    H, pair, tk = _heads()
    pair("oth", 60, oracle=True, ret_theta="otheta", **tk)
    pair("odl", 60, oracle=True, ret_delta="odelta", **tk)
    pair("oth:odl", 60, oracle=True, ret_theta="otheta", ret_delta="odelta", **tk)
    r, q, _, pf, _ = _run("rank_like_response", H, True, patch=patch)
    cols = [c for c in r.columns if c not in ("method", "o_same", "o_gov_t")]
    qcols = [c for c in q.columns if c != "head" and not c.startswith("o_th_") and not c.startswith("o_dl_")]
    pcols = [c for c in pf.columns if c != "head"]
    for nm in ("oth", "odl", "oth:odl"):
        x = _rows_of(r, "method", nm)
        assert (x.o_same.dropna() == 1).all() and x.o_same.notna().any(), nm
        for sfx in ("", ":M1"):
            assert _same(_rows_of(r, "method", nm + sfx), _rows_of(r, "method", "tfp" + sfx), cols), nm + sfx
        assert _same(_rows_of(q, "head", nm), _rows_of(q, "head", "tfp"), qcols), nm
        assert _same(_rows_of(pf, "head", nm), _rows_of(pf, "head", "tfp"), pcols), nm
    return dict(rows=int(len(_rows_of(r, "method", "tfp"))))


def test_wend_n1():
    """Window-end prior with m = 1 (only n = 1: the batch aligned with t is the entrance itself) = the reference."""
    H, pair, tk = _heads(m=1)
    pair("wend", 60, tf_prior="end", **tk)
    r, q, _, pf, heads = _run("wend_m1", H, False)
    cols = [c for c in r.columns if c != "method"]
    assert len(_rows_of(q, "head", "tfp").query("n_sel > 0")) > 0
    for sfx in ("", ":M1"):
        assert _same(_rows_of(r, "method", "wend" + sfx), _rows_of(r, "method", "tfp" + sfx), cols), sfx
    assert _same(_rows_of(q, "head", "wend"), _rows_of(q, "head", "tfp"), [c for c in q.columns if c not in ("head", "wend_clip", "wend_skip")])
    assert _same(_rows_of(pf, "head", "wend"), _rows_of(pf, "head", "tfp"), [c for c in pf.columns if c != "head"])
    return dict(matched_steps=int((_rows_of(q, "head", "tfp").n_sel > 0).sum()))


def test_rnd_and_truth_isolation():
    """Switching :rnd on does not change any other head; perturbing the truth changes only the oracle heads."""
    from calib.recall import oracle as O
    r1, q1, _, p1, _ = _run("all", _all_heads(), True)
    r2, q2, _, p2, _ = _run("no_rnd", _all_heads(skip=("rnd",)), True)
    for nm in [m for m in r2.method.unique()]:
        assert _same(_rows_of(r1, "method", nm), _rows_of(r2, "method", nm), r2.columns), nm
    for nm in q2["head"].unique():
        assert _same(_rows_of(q1, "head", nm), _rows_of(q2, "head", nm), q2.columns), nm
    for nm in p2["head"].unique():
        assert _same(_rows_of(p1, "head", nm), _rows_of(p2, "head", nm), p2.columns), nm

    def perturb():
        old = O.OracleTruth.__init__

        def init(self, *a, **k):
            old(self, *a, **k)
            g = np.random.default_rng(99)
            self.th = self.th + g.normal(0, 0.3, self.th.shape)
            self.delta = self.delta + g.normal(0, 0.5, self.delta.shape)
        O.OracleTruth.__init__ = init
        return lambda: setattr(O.OracleTruth, "__init__", old)
    r3, _, _, _, _ = _run("perturbed", _all_heads(), True, patch=perturb)
    changed = []
    for nm in r1.method.unique():
        same = _same(_rows_of(r1, "method", nm), _rows_of(r3, "method", nm), r1.columns)
        oracle = nm.split(":M1")[0] in ("oth", "odl", "oth:odl", "oth:top1", "odl:top1")
        assert same or oracle, f"{nm} changed with the truth"
        if not same:
            changed.append(nm)
    assert changed, "no oracle head reads the truth?"
    return dict(oracle_heads_changed=len(changed))


def test_reader_isolation():
    """A head that is not a diagnostic oracle never reads an oracle head's state: vague="pool" with an oracle head (or
    its M1 twin) as vague_head, and an oracle leader (forced here by one retrieval key for every head), stop the pass
    before the first batch; a vague_head that is not an oracle is accepted as before."""
    from calib.recall import driver as D
    from calib.recall.driver import HeadSpec
    H, pair, tk = _heads()
    pair("oth", 60, oracle=True, ret_theta="otheta", **tk)
    pc = D.PassConfig(local_method="PS-Oracle-BRPC-F", sigma_eps=0.2, max_batches=8, num_particles=16)
    vk = dict(MK, eps=0.45, beta=1.0, m=6)

    def run(heads):
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            D.run_pass(_stream(), pc, heads, seed=5)

    def refused(heads, *words):
        try:
            run(heads)
        except ValueError as e:
            assert all(w in str(e) for w in words), e
            return 1
        raise AssertionError(f"accepted: {[h.name for h in heads]}")
    n = 0
    for vh in ("oth", "oth:M1"):
        n += refused(H + [HeadSpec("vp", vague="pool", vague_head=vh, **vk)], "'vp'", "diagnostic oracle head")
    run(H + [HeadSpec("vp", vague="pool", vague_head="tfp", **vk)])           # not an oracle: accepted
    old = D.retrieval_key
    D.retrieval_key = lambda sp: ("one",)
    try:
        n += refused([HeadSpec("oth", oracle=True, ret_theta="otheta", rng_index=60, **tk), HeadSpec("tfp", rng_index=60, **tk)],
                     "'tfp'", "leader", "diagnostic oracle head 'oth'")
    finally:
        D.retrieval_key = old
    return dict(refused=n)


# ---------------------------------------------------------------------------------------------------- 5. summary
KEEP = {"off", "ref", "ref:M1", "flat", "oracle-th", "oracle-th:M1", "oracle-dl", "rnd", "hall", "wend"}


def _write_cell(d: Path, seeds, version="v4o", T=40, keep=KEEP):
    """A synthetic v4o folder (heads of p4oS6 with the labels ``keep``; known effects, see test_summary)."""
    import calib.run_recall_multiregime as R
    from calib.recall.summarize_v4o import head_label
    d.mkdir(parents=True)
    H = [h for h in R.heads_for("p4oS6", "oracle", TUNED, "PS-Oracle-BRPC-F") if head_label(asdict(h)) in keep]
    lab = {h.name: head_label(asdict(h)) for h in H}
    keys = []
    for seed in seeds:
        key = f"s{seed}_reset_S_x"
        keys.append(key)
        g = np.random.default_rng(seed)
        t = np.arange(1, T + 1)
        seg = (t >= 20).astype(int)
        rev = seg
        n_true = np.where(seg == 0, t, t - 19)
        th = 1.0 + 0.01 * t
        o_same = np.where((seg == 1) & (n_true >= 6), 1.0, 0.0)
        rows = []
        base_err = 0.1 + 0.02 * g.standard_normal(T)
        base_rm = 0.5 + 0.02 * g.standard_normal(T)
        for m in ["PS-Oracle-BRPC-F"] + [h.name for h in H]:
            L = lab.get(m) or "PS"
            core = L.replace(":M1", "")
            eff_th = {"oracle-th": -0.05, "oracle-th+dl": -0.05, "oracle-th-top1": -0.03, "rnd": 0.04, "hall": 0.02,
                      "wend": 0.01, "flat": 0.03, "PS": 0.08, "off": 0.08}.get(core, 0.0)
            eff_rm = {"oracle-dl": -0.05, "oracle-th+dl": -0.06, "oracle-dl-top1": -0.02, "rnd": 0.03, "hall": 0.03,
                      "flat": 0.02, "PS": 0.1, "off": 0.1}.get(core, 0.0)
            if ":M1" in L:
                eff_th, eff_rm = eff_th + 0.001 * (seed % 3), eff_rm + 0.001 * (seed % 3)
            src = core in ("oracle-th", "oracle-dl", "oracle-th+dl", "oracle-th-top1", "oracle-dl-top1", "rnd", "hall")
            diff = (o_same == 0) if src else np.ones(T, bool)
            e_th = base_err + np.where(diff, eff_th, 0.0) * (rev == 1) + 0.002 * g.standard_normal(T) * (diff & (core not in ("ref",)))
            if core.startswith("oracle-dl"):
                e_th = base_err.copy()                                   # hard oracle-dl: the reference's theta
            e_rm = base_rm + np.where(diff, eff_rm, 0.0)
            prev = np.r_[np.nan, th[:-1]]
            filt = prev + e_th
            rec = np.where(core in ("PS", "off"), 0.0, (n_true >= 2).astype(float))
            for i in range(T):
                rows.append(dict(method=m, t=t[i], seg=seg[i], n_true=n_true[i], revisit=rev[i], theta_star=th[i],
                                 theta_filt=filt[i], theta_hat=filt[i], rmse_f=e_rm[i], ls_joint=-e_rm[i], cov90=0.9,
                                 recall_on=rec[i], th_lo90=filt[i] - 0.1, th_hi90=filt[i] + 0.1, dmin_prev=0.0 if seg[i] else np.nan,
                                 pi_rec=np.nan, pi_rec_filt=np.nan, local="PS-Oracle-BRPC-F", seed=seed, tau_source="oracle",
                                 o_same=(o_same[i] if rec[i] else np.nan) if src else np.nan))
        (d / "raw").mkdir(exist_ok=True)
        pd.DataFrame(rows).to_csv(d / "raw" / f"{key}.csv.gz", index=False)
        q = []
        inv = {v: k for k, v in lab.items()}
        for i in range(T):
            if n_true[i] > 6:
                continue
            ne = 0 if seg[i] == 0 else 5
            k = 0 if ne == 0 else 2
            for L in [x for x in ("ref", "oracle-th", "oracle-dl", "oracle-th+dl", "oracle-th-top1", "oracle-dl-top1", "rnd", "hall",
                                  "wend", "flat") if x in inv]:
                r = dict(head=inv[L], t=t[i], n=n_true[i], n_ent=ne, Qsize=k, n_sel=k, revisit=rev[i], seg_true_start=19 * seg[i],
                         n_true=n_true[i], o_ne_th=int(i % 2), o_ne_th_reg=0, o_ne_dl=int(i % 3 == 0), o_ne_dl_reg=0,
                         o_dth_resp1=0.1, o_dth_best=0.05, o_dth_respq=0.08 if k else np.nan, o_dth_oq=0.06 if k else np.nan,
                         o_dth_all=0.2, o_ddl_resp1=0.3, o_ddl_best=0.2, o_ddl_respq=0.25 if k else np.nan,
                         o_ddl_oq=0.22 if k else np.nan, o_ddl_all=0.5, any_reg=int(n_true[i] >= 3))
                if L in ("oracle-th", "oracle-th+dl", "oracle-th-top1", "oracle-dl", "oracle-dl-top1", "rnd", "hall") and k:
                    r.update(o_th_n=(1 if L == "oracle-th-top1" else (ne if L == "hall" else k)), o_th_same=float(n_true[i] >= 6),
                             o_dl_n=(1 if L == "oracle-dl-top1" else k), o_dl_same=float(n_true[i] >= 6), o_th_dq=0.15, o_th_ddl=0.35)
                if L == "wend" and k:
                    r.update(wend_clip=0, wend_skip=n_true[i] - 1)
                q.append(r)
        (d / "retr").mkdir(exist_ok=True)
        pd.DataFrame(q).to_csv(d / "retr" / f"{key}.csv.gz", index=False)
        (d / "meta").mkdir(exist_ok=True)
        (d / "meta" / f"{key}.json").write_text(json.dumps(dict(job=dict(version=version, oracle_diag=True, seed=seed),
                                                                 heads=[asdict(h) for h in H], wall=10.0, timing=dict(local=5.0),
                                                                 timing_heads={h.name: [0.1, 0.1] for h in H}), default=str))
    (d / "profile.json").write_text(json.dumps(dict(profile="p4oS6", job_keys=keys, launches=[])))


def test_summary():
    from calib.recall import summarize_v4o as SO
    import calib.run_recall_multiregime as R
    labs = sorted(SO.head_label(asdict(h)) for h in R.heads_for("p4oS6", "oracle", TUNED, "PS-Oracle-BRPC-F"))
    want = ["flat", "hall", "off", "oracle-dl", "oracle-dl-top1", "oracle-th", "oracle-th+dl", "oracle-th-top1", "ref", "rnd", "wend"]
    assert labs == sorted(want + [w + ":M1" for w in want if w != "off"]), labs
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _write_cell(tmp / "A", (10, 11, 12))
        _write_cell(tmp / "B", (10, 11, 12))
        SO.main(["--cells", f"A={tmp / 'A'}", f"B={tmp / 'B'}", "--out", str(tmp / "out"), "--workers", "1"])
        Dt = pd.read_csv(tmp / "out" / "decision.csv")
        get = lambda pair, met, sub, cell: Dt[(Dt.pair == pair) & (Dt.metric == met) & (Dt.subset == sub) & (Dt.cell == cell)].iloc[0]
        assert get("oracle-th - ref", "theta_err", "rev3", "A").call == "gain"
        assert get("oracle-dl - ref", "theta_err", "rev3", "A").call.startswith("no gain (identical")
        assert get("oracle-dl - ref", "rmse_f", "rev3", "pooled(A+B)").call == "gain"
        assert get("oracle-th:M1 - ref:M1", "theta_err", "rev3", "B").call == "gain"
        assert get("ref - rnd", "theta_err", "rev3", "A").call == "gain"
        r = get("ref - hall", "rmse_f", "rev3", "B")
        assert r.call == "gain" and r.hi < 0
        A = pd.read_csv(tmp / "out" / "v4o_tables.csv")
        on = A[(A.kind == "diffon") & (A.name == "oracle-th - ref") & (A.metric == "theta_err") & (A.cell == "A")]
        sh = on.set_index("subset").share
        assert abs(sh[[s for s in sh.index if s.startswith("all|")]].sum() - 1) < 1e-12
        idl = on[on.subset == "rev|identical"].iloc[0]
        assert idl["mean"] == 0 and idl.share > 0
        C = pd.read_csv(tmp / "out" / "checks.csv")
        hard = C[~C.pair.astype(str).str.contains(":M1")]
        assert (hard.max_abs == 0).all(), hard[hard.max_abs != 0]
        for f in ("levels.md", "differences.md", "retrieval.md", "decision.md", "checks.md", "runtime.md"):
            for block in (tmp / "out" / f).read_text(encoding="utf-8").split("\n\n"):
                L = [x for x in block.split("\n") if x.startswith("|")]
                if L:
                    n = {len(x.replace("\\|", "")) - len(x.replace("\\|", "").replace("|", "")) for x in L}
                    assert len(n) == 1, (f, L[:3])
        # strictness: a missing retrieval file and a folder of another version stop the script
        (tmp / "A" / "retr" / "s11_reset_S_x.csv.gz").unlink()
        for argv in ([f"A={tmp / 'A'}"], ):
            try:
                SO.main(["--cells", *argv, "--out", str(tmp / "o2"), "--workers", "1"])
            except SystemExit as e:
                assert "not finished" in str(e)
            else:
                raise AssertionError("missing retr file accepted")
        SO.main(["--cells", f"A={tmp / 'A'}", "--out", str(tmp / "o3"), "--workers", "1", "--allow_incomplete"])
        assert "not finished" in (tmp / "o3" / "levels.md").read_text(encoding="utf-8")
        assert "\n| A | 2 | 10 | 5 | " in (tmp / "o3" / "runtime.md").read_text(encoding="utf-8")   # the job left out: not timed
        _write_cell(tmp / "V4", (10, 11), version="v4")
        try:
            SO.main(["--cells", f"X={tmp / 'V4'}", "--out", str(tmp / "o4"), "--workers", "1"])
        except SystemExit as e:
            assert "version" in str(e)
        else:
            raise AssertionError("a v4 folder accepted")
    return dict(decision_lines=int(len(Dt)))


def test_summary_strict():
    """summarize_v4o: the hard oracle-dl check compares the theta estimates themselves; a stream without retrieval rows
    has zero search steps; the runtime table times only the jobs the tables use; the share of first-visit search steps
    with a candidate of the current regime; d_delta of the random set; o_same required for the heads with sets of their
    own and written on exactly their recall rows (else the script stops; --allow_incomplete: noted, stream left out of
    the split)."""
    from calib.recall import summarize_v4o as SO
    key = lambda s: f"s{s}_reset_S_x"
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        A = tmp / "A"
        _write_cell(A, (10, 11, 12))
        meta = json.loads((A / "meta" / f"{key(10)}.json").read_text())
        inv = {}
        for h in meta["heads"]:
            if SO.head_label(h):
                inv[SO.head_label(h)] = h["name"]
        run = lambda d, o, *x: SO.main(["--cells", f"A={d}", "--out", str(tmp / o), "--workers", "1", *x])
        # (1) oracle-dl's theta mirrored at theta* in one stream: errors, coverage and widths unchanged, estimates not
        f = A / "raw" / f"{key(11)}.csv.gz"
        df = pd.read_csv(f)
        prev = df.groupby("method").theta_star.shift(1)
        m = df.method == inv["oracle-dl"]
        df.loc[m, "theta_filt"] = 2 * prev[m] - df.loc[m, "theta_filt"]
        df.loc[m, "theta_hat"] = df.loc[m, "theta_filt"]
        df.loc[m, "th_lo90"], df.loc[m, "th_hi90"] = df.loc[m, "theta_filt"] - 0.1, df.loc[m, "theta_filt"] + 0.1
        df.to_csv(f, index=False)
        # (2) a stream without retrieval rows (as the runner writes it: the job columns, no row)
        e = pd.DataFrame([])
        for k, v in dict(seed=12, sigma_eps=0.2, tau_source="oracle", local="PS-Oracle-BRPC-F").items():
            e[k] = v
        e.to_csv(A / "retr" / f"{key(12)}.csv.gz", index=False)
        # (3) a meta file outside the job list (an old job): never read
        (A / "meta" / f"{key(99)}.json").write_text(json.dumps(dict(meta, wall=9999.0)))
        # (4) first-visit search steps (every other step of s10), any_reg = 1 from n_true 3
        g = A / "retr" / f"{key(10)}.csv.gz"
        Q = pd.read_csv(g)
        Q.loc[Q.t % 2 == 0, "revisit"] = 0
        Q.to_csv(g, index=False)
        r = Q[(Q["head"] == inv["ref"]) & (Q.n_ent > 0) & (Q.revisit == 0) & (Q.seg_true_start > 0)]
        want_first = float(r.any_reg.mean())
        run(A, "o1")                                                     # strict: valid
        C = pd.read_csv(tmp / "o1" / "checks.csv")
        h = C[(C.check == "hard oracle-dl theta = ref theta (all rows)") & (C.pair == "oracle-dl - ref")]
        assert set(h.metric) == {"theta_filt", "theta_hat", "th_lo90", "th_hi90"}
        assert (h[h.key == key(11)].max_abs >= 0.1).all() and (h[h.key != key(11)].max_abs == 0).all(), h
        Rr = pd.read_csv(tmp / "o1" / "v4o_streams.csv.gz")
        d = Rr[(Rr.kind == "diff") & (Rr.name == "oracle-dl - ref") & (Rr.key == key(11)) & (Rr.subset == "all")].set_index("metric")
        assert abs(d.loc["theta_err", "sum"]) < 1e-9 and abs(d.loc["th_cov90", "sum"]) == 0 and abs(d.loc["th_w90", "sum"]) < 1e-9
        assert not len(Rr[(Rr.kind == "rstat") & (Rr.key == key(12))]) and len(Rr[(Rr.kind == "rstat") & (Rr.key == key(11))])
        L = (tmp / "o1" / "levels.md").read_text(encoding="utf-8")
        assert "\n| A | 3 | " in L and L.split("## Streams", 1)[1].split("\n")[4].endswith("| 1 |"), "streams without search steps"
        assert "\n| A | 3 | 10 | 5 | " in (tmp / "o1" / "runtime.md").read_text(encoding="utf-8")
        x = Rr[(Rr.kind == "rstat") & (Rr.name == "any_reg") & (Rr.metric == "cand") & (Rr.subset == "first") & (Rr.key == key(10))].iloc[0]
        assert x.n == len(r) > 0 and abs(x["sum"] / x.n - want_first) < 1e-12
        x = Rr[(Rr.kind == "rstat") & (Rr.name == "ddl_rnd") & (Rr.metric == "matched") & (Rr.subset == "all") & (Rr.key == key(10))].iloc[0]
        assert x.n > 0 and abs(x["sum"] / x.n - 0.35) < 1e-12
        assert "a candidate of the current regime exists" in (tmp / "o1" / "retrieval.md").read_text(encoding="utf-8")
        oc = C[C.check == "o_same on exactly the recall rows"]
        assert len(oc) and (oc.max_abs == 0).all()
        out["first_share"] = want_first
        # (5) o_same missing in one stream; (6) o_same not written on a recall row of oracle-th in one stream
        for tag, word in (("missing", "o_same missing"), ("gap", "disagree")):
            B = tmp / tag
            _write_cell(B, (10, 11))
            f = B / "raw" / f"{key(10)}.csv.gz"
            df = pd.read_csv(f)
            if tag == "missing":
                df = df.drop(columns="o_same")
            else:
                i = df.index[(df.method == inv["oracle-th"]) & (df.recall_on == 1) & df.o_same.notna()][0]
                df.loc[i, "o_same"] = np.nan
            df.to_csv(f, index=False)
            try:
                run(B, tag + "_s")
            except SystemExit as e:
                assert word in str(e), e
            else:
                raise AssertionError(f"o_same {tag}: not stopped")
            run(B, tag + "_a", "--allow_incomplete")
            assert word in (tmp / (tag + "_a") / "levels.md").read_text(encoding="utf-8")
            Rr = pd.read_csv(tmp / (tag + "_a") / "v4o_streams.csv.gz")
            on = Rr[Rr.kind == "diffon"]
            assert not len(on[on.key == key(10)]) and len(on[on.key == key(11)]), tag
            if tag == "gap":
                C = pd.read_csv(tmp / (tag + "_a") / "checks.csv")
                c = C[(C.check == "o_same on exactly the recall rows") & (C.key == key(10))].set_index("pair").max_abs
                assert c["oracle-th"] == 1 and (c.drop("oracle-th") == 0).all(), c
    return out


if __name__ == "__main__":
    import time
    for f in (test_distances, test_selection, test_options_and_runner, test_off_unchanged, test_counts_identity_crn,
              test_identity_when_oracle_ranks_like_response, test_wend_n1, test_rnd_and_truth_isolation, test_reader_isolation,
              test_summary, test_summary_strict):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
