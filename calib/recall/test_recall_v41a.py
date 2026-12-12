"""Checks of the v4.1a options (controls of the particle fused head that replace more than the theta prior's source;
docs/notes/recall_versions.md, workdoc section "v4.1a").
    python -m calib.recall.test_recall_v41a

1. head options and runner: validation (allowed and refused combinations), retrieval keys and job signatures of every
   earlier head unchanged, the p41a heads (base heads = those of p4o / p4, new heads = ref but for their v4.1a fields,
   each leading its share key with its M1 twin following) and jobs (= the p4o jobs but for profile and version);
2. short real stream (design S, batch 6, 120 batches, 64 particles; summarize helpers of test_recall_v4o):
   - options off: adding the new heads leaves every other head unchanged (raw, retrieval rows, labels, particle
     diagnostics); without oracle_diag the truth is never built; perturbing the truth changes no head (none is an
     oracle);
   - donor sets passed to the particle fuser: rnd2 theta set = discrepancy set = rnd's random set (k_t, equal weights);
     hall2 / hallA theta set = all candidates, discrepancy set = all or (more than dl_cap candidates) a uniform subset of
     dl_cap of them; top1th theta set = the response-nearest entrance alone (weight 1), discrepancy set = ref's retained
     set with its weights; hallA recalls at every search step with candidates (also where ref does not), the others
     exactly where ref does;
   - common random numbers: rnd2, hall2, top1th end in ref's generator states; hard rnd2 theta = rnd theta, hard hall2
     theta = hall theta, hard top1th theta = the theta of a qw="top1" head (v4) in every row; M1 start weights (ref's rule;
     1/2 for hallA); k_t = ref's at every search step;
   - hallA reads no response distance: its sets in the order of the entrance index, and every hallA output unchanged
     when the window distances of every search are reversed over the candidates or multiplied by 100 (hall2 and ref
     change);
3. summarize_v41a on synthetic folders with 1 seed and with 3 seeds (levels, differences per tau source and pooled,
   answers, checks, escaped markdown, single-seed marking), and its refusals (missing file, another version, raw rows
   that miss a head or batches of the meta file, cells without a common seed, a hallA written before the fix).
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from calib.recall.test_recall_v4o import MK, TK, TUNED, _heads, _rows_of, _run, _same

THC = ["theta_filt", "theta_hat", "th_lo90", "th_hi90"]
CAP = 24                # a small discrepancy cap in the stream tests: steps with candidates above and below it occur
                        # for :hall2 and :hallA (checked)


# ---------------------------------------------------------------------------------------------------- 1. options, runner
def test_options_and_runner():
    from calib.recall.driver import HeadSpec, retrieval_key, src_default, validate_v4o
    import calib.run_recall_multiregime as R
    ok = [dict(ret_theta="random", ret_delta="same"), dict(ret_theta="all", ret_delta="same"),
          dict(ret_theta="all", ret_delta="same", dl_cap=32), dict(ret_theta="all", ret_delta="same", ret_on="cand"),
          dict(ret_theta="all", ret_delta="same", dl_cap=32, ret_on="cand", **dict(MK, pi_start="half")),
          dict(ret_theta="top1"), dict(ret_theta="top1", **MK)]
    bad = [dict(ret_delta="same"), dict(ret_theta="top1", ret_delta="same"), dict(ret_theta="top1", ret_delta="odelta", oracle=True),
           dict(oracle=True, ret_theta="otheta", ret_delta="same"), dict(ret_theta="random", ret_delta="same", dl_cap=8),
           dict(ret_theta="all", dl_cap=8), dict(ret_theta="all", ret_delta="same", dl_cap=-1),
           dict(ret_theta="all", ret_delta="same", dl_cap=8.0), dict(ret_theta="all", ret_on="cand"),
           dict(ret_theta="random", ret_delta="same", ret_on="cand"), dict(ret_theta="all", ret_delta="same", ret_on="cand", **MK),
           dict(ret_theta="all", ret_delta="same", ret_on="x"), dict(ret_on="cand"), dict(dl_cap=4),
           dict(ret_theta="top1", ret_sel="top1"), dict(ret_theta="top1", tf_prior="end"),
           dict(dl_cap=0.5), dict(dl_cap=0.0), dict(dl_cap=True), dict(dl_cap="1"), dict(dl_cap=-1),
           dict(ret_theta="all", ret_delta="same", dl_cap=32.0)]          # dl_cap: a non-negative int (0.5 is not 0)
    for kw in ok:
        validate_v4o(HeadSpec("h", **dict(TK, **kw)))
    for kw in bad:
        try:
            validate_v4o(HeadSpec("h", **dict(TK, **kw)))
        except ValueError:
            continue
        raise AssertionError(f"accepted {kw}")
    for kw in (dict(dl_cap=0.5), dict(dl_cap=False)):
        try:
            validate_v4o(HeadSpec("x", **kw))                       # a head without any other option
        except ValueError:
            continue
        raise AssertionError(f"accepted {kw}")
    for kw in (dict(tf_rep="grid"), dict(th_fuse="flat"), dict(qw="top1"), dict(tf_delta="fresh"), dict(pick="random")):
        try:
            validate_v4o(HeadSpec("h", **dict(TK, ret_theta="all", ret_delta="same", **kw)))
        except ValueError:
            continue
        raise AssertionError(f"accepted ret_delta='same' with {kw}")
    # every head of the earlier profiles: options at their defaults, retrieval key and job signature unchanged
    tun4 = dict(TUNED, tf=dict(TUNED["tf"], v4={"groups": ["base", "abl", "qw", "obs", "grid"]}))
    n_old = 0
    for prof in ("p4S6", "p4H", "p4Hn", "p4oS6", "p4oH"):
        for ts in ("oracle", "bocpd"):
            loc = R.PS_LOCAL[ts] + ("-Gate" if prof.endswith("H") else "")
            for h in R.heads_for(prof, ts, tun4, loc):
                assert (h.ret_on, h.dl_cap) == ("match", 0) and "v41a" not in retrieval_key(h)
                assert not {"ret_on", "dl_cap"} & set(R._head_sig(h)), h.name
                n_old += 1
    assert R.P41A_DL_CAP == HeadSpec("x").max_ent
    # v4.1a profiles: base heads and jobs = those of the v4o / v4 profiles of the cell
    for c in R.P41A_CELLS:
        for ts in ("oracle", "wcusum", "bocpd"):
            loc = R.PS_LOCAL[ts] + R.P4_CELLS[c][1]
            HO = {h.name: h for h in R.heads_for("p4o" + c, ts, TUNED, loc)}
            H4 = {h.name: h for h in R.heads_for("p4" + c, ts, tun4, loc)}
            HA = R.heads_for("p41a" + c, ts, TUNED, loc)
            names = [h.name for h in HA]
            assert len(set(names)) == len(names)
            sfx_new = (":rnd2", ":hall2", ":hallA", ":top1th")
            base = [h for h in HA if not h.name.replace(":M1", "").endswith(sfx_new)]
            want = [n for n in HO if n.endswith((":off", ":e0.45:tfp", ":e0.45:tfp:M1", ":e0.45:tfpflat", ":e0.45:tfpflat:M1",
                                                  ":rnd", ":rnd:M1", ":hall", ":hall:M1"))]
            want += [n for n in H4 if n.endswith((":tfploc", ":tfploc:M1"))]
            assert sorted(h.name for h in base) == sorted(want), (c, ts)
            for h in base:
                assert asdict(h) == asdict(HO.get(h.name) or H4[h.name]), h.name
            refs = {h.mix: h for h in HO.values() if h.name.endswith((":e0.45:tfp", ":e0.45:tfp:M1"))}
            keys = {}
            for h in HA:
                if h.name.replace(":M1", "").endswith(sfx_new):
                    validate_v4o(h)
                    assert not src_default(h)
                    da, db = asdict(h), asdict(refs[h.mix])
                    for k in ("name", "ret_theta", "ret_delta", "ret_on", "dl_cap", "pi_start"):
                        da.pop(k), db.pop(k)
                    if ":hallA" in h.name:                        # hallA: random positions of its own (64 / 65)
                        assert da.pop("rng_index") == db.pop("rng_index") + R.P41A_HALLA_RI, h.name
                    assert da == db, h.name                       # the reference's settings (and random positions)
                    want_ps = "half" if (":hallA" in h.name or h.mix == "M0") else refs["M1"].pi_start
                    assert h.pi_start == want_ps, h.name
                    keys.setdefault(retrieval_key(h), []).append(h.mix)
            assert len(keys) == 4 and all(sorted(v) == ["M0", "M1"] for v in keys.values())
            ra = sorted(h.rng_index for h in HA if ":hallA" in h.name)
            assert ra == [refs["M0"].rng_index + 4, refs["M0"].rng_index + 5] == [64, 65], ra
            assert not set(ra) & {h.rng_index for h in HA if ":hallA" not in h.name}
        JO, JA = R.build_jobs("p4o" + c, TUNED), R.build_jobs("p41a" + c, TUNED)
        assert [R.job_key(j) for j in JO] == [R.job_key(j) for j in JA]
        for a, b in zip(JO, JA):
            assert {k: v for k, v in a.items() if k not in ("profile", "version")} == \
                   {k: v for k, v in b.items() if k not in ("profile", "version")}
            assert b["version"] == "v4.1a" and b["oracle_diag"] is True
        assert len(R.build_jobs("p41a" + c, TUNED, [10])) == 6
    return dict(old_heads=n_old, cells=list(R.P41A_CELLS))


# ---------------------------------------------------------------------------------------------------- 2. real stream
def _base_heads():
    from calib.recall.driver import HeadSpec
    H, pair, tk = _heads()
    pair("rnd", 60, ret_theta="random", **tk)
    pair("hall", 60, ret_theta="all", **tk)
    lk = dict(tk, th_fuse="flat", tf_delta="fresh", tf_on="always")
    H.append(HeadSpec("loc", rng_index=84, **lk))
    H.append(HeadSpec("loc:M1", rng_index=85, **lk, **dict(MK, pi_start="half")))
    return H, pair, tk


def _new_heads():
    from calib.recall.driver import HeadSpec
    H, pair, tk = _base_heads()
    pair("rnd2", 60, ret_theta="random", ret_delta="same", **tk)
    pair("hall2", 60, ret_theta="all", ret_delta="same", dl_cap=CAP, **tk)
    H.append(HeadSpec("hallA", rng_index=64, ret_theta="all", ret_delta="same", dl_cap=CAP, ret_on="cand", **tk))
    H.append(HeadSpec("hallA:M1", rng_index=65, ret_theta="all", ret_delta="same", dl_cap=CAP, ret_on="cand", **tk,
                      **dict(MK, pi_start="half")))         # positions of its own, as in the runner
    pair("top1th", 60, ret_theta="top1", **tk)
    pair("qtop1", 60, qw="top1", **tk)                       # v4: top 1 for theta and discrepancy (theta check)
    return H


REC = []


def _record():
    """Record the sets every particle head passes to the fuser (search_build) and the step's candidates."""
    from calib.recall import theta_fuse_pf as TP
    from calib.recall.driver import window_offsets
    orig = TP.search_build

    def wrap(h, tr, t, cks, ents, qs, *a, dsel=None, **k):
        n = t - tr.tau + 1
        cand = tr.entrances(h.spec.m, tr.tau, min(window_offsets(h.spec.window, n, h.spec.m)), n) \
            if h.spec.tf_on != "always" else np.zeros(0, int)
        de, dq = (ents, qs) if dsel is None else dsel
        REC.append(dict(head=h.spec.name, t=int(t), th=np.asarray(ents, int).copy(), qth=np.asarray(qs, float).copy(),
                        dl=np.asarray(de, int).copy(), qdl=np.asarray(dq, float).copy(), cand=cand,
                        ncks=len(cks)))
        return orig(h, tr, t, cks, ents, qs, *a, dsel=dsel, **k)
    REC.clear()
    TP.search_build = wrap
    return lambda: setattr(TP, "search_build", orig)


def test_off_unchanged_and_truth():
    """Adding the new heads leaves every other head unchanged; no truth is read by them."""
    from calib.recall import oracle as O
    H0, _, _ = _base_heads()
    r0, q0, l0, p0, _ = _run("v41a_base", H0, True)
    r1, q1, l1, p1, _ = _run("v41a_all", _new_heads(), True, patch=_record)
    for nm in [h.name for h in H0] + [m for m in r0.method.unique() if m.startswith("PS-")]:
        assert _same(_rows_of(r0, "method", nm), _rows_of(r1, "method", nm), r0.columns), nm
        if len(_rows_of(q0, "head", nm)):
            x1 = _rows_of(q1, "head", nm)
            assert _same(_rows_of(q0, "head", nm), x1, q0.columns), nm
            assert all(x1[c].isna().all() for c in q1.columns if c not in q0.columns), nm      # no new column filled
        if len(l0) and "head" in l0.columns:
            assert _same(_rows_of(l0, "head", nm), _rows_of(l1, "head", nm), l0.columns), nm
        if len(p0):
            assert _same(_rows_of(p0, "head", nm), _rows_of(p1, "head", nm), p0.columns), nm
    # without oracle_diag the truth is never built with the new heads in the pass
    def forbid():
        old = O.OracleTruth.__init__

        def boom(self, *a, **k):
            raise AssertionError("the truth was built")
        O.OracleTruth.__init__ = boom
        return lambda: setattr(O.OracleTruth, "__init__", old)
    _run("v41a_notruth", _new_heads(), False, patch=forbid)

    # perturbing the truth (oracle_diag on) changes no head of the pass
    def perturb():
        old = O.OracleTruth.__init__

        def init(self, *a, **k):
            old(self, *a, **k)
            g = np.random.default_rng(99)
            self.th = self.th + g.normal(0, 0.3, self.th.shape)
            self.delta = self.delta + g.normal(0, 0.5, self.delta.shape)
        O.OracleTruth.__init__ = init
        return lambda: setattr(O.OracleTruth, "__init__", old)
    r3, q3, _, _, _ = _run("v41a_perturbed", _new_heads(), True, patch=perturb)
    for nm in r1.method.unique():
        assert _same(_rows_of(r1, "method", nm), _rows_of(r3, "method", nm), r1.columns), f"{nm} changed with the truth"
    ocols = [c for c in q1.columns if not (c.startswith("o_") or c == "n_true")]
    for nm in q1["head"].unique():
        assert _same(_rows_of(q1, "head", nm), _rows_of(q3, "head", nm), ocols), nm
    return dict(base_heads=len(H0), rows=int(len(r0)))


def test_sets_and_crn():
    r, q, _, pf, heads = _run("v41a_all", _new_heads(), True, patch=_record)
    rec = pd.DataFrame(REC)
    assert len(rec), "no search step recorded (the cached pass must run with the recorder)"
    by = {k: g.set_index("t") for k, g in rec.groupby("head")}
    ref = by["tfp"]
    qref = _rows_of(q, "head", "tfp").set_index("t")
    out = {}
    for nm in ("rnd2", "hall2", "hallA", "top1th"):
        x = _rows_of(q, "head", nm).set_index("t")
        assert x.index.equals(qref.index), nm
        for c in ("n", "n_ent", "Qsize", "n_sel"):
            assert (x[c] == qref[c]).all(), (nm, c)              # the response rule evaluated identically (k_t)
    # trigger: rnd2, hall2, top1th build exactly where ref does; hallA at every search step with candidates
    for nm in ("rnd2", "hall2", "top1th"):
        assert list(by[nm].index) == list(ref.index), nm
    steps_cand = list(qref.index[qref.n_ent > 0])
    assert list(by["hallA"].index) == steps_cand
    extra = sorted(set(steps_cand) - set(ref.index))
    assert extra, "no search step with candidates but without a response match in the test stream"
    out["hallA_extra_steps"] = len(extra)
    # rnd2: theta set = discrepancy set = rnd's random set, k_t entrances, equal weights
    for t, x in by["rnd2"].iterrows():
        k = len(ref.loc[t, "th"])
        assert len(x.th) == k and len(set(x.th)) == k and np.allclose(x.qth, 1.0 / k)
        assert np.array_equal(x.th, x.dl) and np.array_equal(x.qth, x.qdl)
        assert np.array_equal(x.th, by["rnd"].loc[t, "th"]) and np.array_equal(x.qth, by["rnd"].loc[t, "qth"])
        assert np.array_equal(by["rnd"].loc[t, "dl"], ref.loc[t, "dl"])          # rnd: discrepancy from the response set
        assert x.ncks == k
    # hall2 / hallA: theta set = all candidates; discrepancy = all, or a uniform subset of CAP when there are more
    n_sub = 0
    for nm in ("hall2", "hallA"):
        for t, x in by[nm].iterrows():
            nc = len(x.cand)
            assert np.array_equal(np.sort(x.th), np.sort(x.cand)) and np.allclose(x.qth, 1.0 / nc)
            if nc <= CAP:
                assert np.array_equal(x.dl, x.th) and np.array_equal(x.qdl, x.qth)
            else:
                n_sub += 1
                assert len(x.dl) == CAP and len(set(x.dl)) == CAP and set(x.dl) <= set(x.cand) and np.allclose(x.qdl, 1.0 / CAP)
            assert x.ncks == len(x.dl)
    for nm in ("hall2", "hallA"):
        nc = [len(x.cand) for _, x in by[nm].iterrows()]
        assert min(nc) <= CAP < max(nc), (nm, "both sides of the cap", sorted(set(nc)))
    for t, x in by["hallA"].iterrows():                      # no response distance: the order of the entrance index
        assert np.array_equal(x.th, np.sort(x.th)) and np.array_equal(x.dl, np.sort(x.dl)), t
    assert any(not np.array_equal(x.th, np.sort(x.th)) for _, x in by["hall2"].iterrows())    # hall2: the response order
    out["capped_steps"] = n_sub
    h2 = _rows_of(q, "head", "hall2").set_index("t")
    m = h2.n_sel > 0
    assert (h2.loc[m, "o_th_n"] == h2.loc[m, "n_ent"]).all() and (h2.loc[m, "o_dl_n"] == np.minimum(h2.loc[m, "n_ent"], CAP)).all()
    # top1th: the response-nearest entrance alone for theta, ref's retained set and weights for the discrepancy
    for t, x in by["top1th"].iterrows():
        assert np.array_equal(x.th, ref.loc[t, "th"][:1]) and np.array_equal(x.qth, [1.0])
        assert np.array_equal(x.dl, ref.loc[t, "th"]) and np.array_equal(x.qdl, ref.loc[t, "qth"])
        assert np.array_equal(x.th, by["qtop1"].loc[t, "th"])                    # = v4's qw="top1" entrance
    # o_same and the evaluation columns of the new heads
    for nm in ("rnd2", "hall2", "hallA", "top1th"):
        x = _rows_of(r, "method", nm).set_index("t")
        assert x.o_same.notna().eq(x.recall_on == 1).all(), nm
        y = _rows_of(q, "head", nm)
        assert y.loc[y.tf_err.notna(), "o_dl_dth"].notna().all(), nm
    for nm in ("rnd", "hall"):
        assert _rows_of(q, "head", nm)["o_dl_dth"].isna().all(), nm               # the v4o heads keep their columns
    # common random numbers: generators in step with ref (rnd2, hall2, top1th); rnd2's selection generator = rnd's
    g0 = heads["tfp"]
    for nm in ("rnd2", "hall2", "top1th"):
        assert heads[nm].pf_rng.bit_generator.state == g0.pf_rng.bit_generator.state, nm
        assert torch.equal(heads[nm].rng.state, g0.rng.state), nm
    assert heads["rnd2"].sel_rng.bit_generator.state == heads["rnd"].sel_rng.bit_generator.state
    assert hasattr(heads["hall2"], "sub_rng") and not hasattr(heads["hall2"], "sel_rng") and not hasattr(heads["hall"], "sub_rng")
    # hard theta: rnd2 = rnd, hall2 = hall, top1th = qtop1 (the theta of a hard particle head never reads its discrepancy)
    for a, b in (("rnd2", "rnd"), ("hall2", "hall"), ("top1th", "qtop1")):
        x, y = _rows_of(r, "method", a), _rows_of(r, "method", b)
        assert _same(x[THC + ["recall_on"]], y[THC + ["recall_on"]]), (a, b)
        out[f"rows_{a}"] = int(len(x))
    assert not _same(_rows_of(r, "method", "rnd2")[["rmse_f"]], _rows_of(r, "method", "rnd")[["rmse_f"]]), "discrepancy source without effect?"
    # M1 start weights (the row after the first recall step of every segment of the tracker holds the start weight):
    # ref's rule (response distance) for rnd2, hall2, top1th; 1/2 for hallA
    M1 = _rows_of(r, "method", "tfp:M1").set_index("t")
    hit = qref[qref.n_sel > 0].reset_index().groupby("tau").t.min() + 1
    st = [t for t in hit if t in M1.index]
    assert st and (M1.loc[st, "recall_on"] == 1).all()
    for nm in ("rnd2", "hall2", "top1th"):
        x = _rows_of(r, "method", nm + ":M1").set_index("t")
        assert (x.recall_on == M1.recall_on).all(), nm
        assert np.array_equal(x.loc[st, "pi_rec"].to_numpy(float), M1.loc[st, "pi_rec"].to_numpy(float)), nm
    qa = _rows_of(q, "head", "hallA")
    hitA = qa[qa.n_ent > 0].groupby("tau").t.min() + 1
    hA = _rows_of(r, "method", "hallA:M1").set_index("t")
    sa = [t for t in hitA if t in hA.index]
    assert sa and (hA.loc[sa, "recall_on"] == 1).all() and (hA.loc[sa, "pi_rec"] == 0.5).all(), hA.loc[sa, "pi_rec"]
    assert not np.array_equal(M1.loc[st, "pi_rec"].to_numpy(float), np.full(len(st), 0.5)), "ref's start weights all 1/2?"
    out["m1_starts"] = len(st)
    # hallA recalls in rows where ref holds no recalled learner
    rA, rR = _rows_of(r, "method", "hallA").set_index("t"), _rows_of(r, "method", "tfp").set_index("t")
    out["hallA_rows_ref_off"] = int(((rA.recall_on == 1) & (rR.recall_on != 1)).sum())
    assert out["hallA_rows_ref_off"] > 0 and not ((rA.recall_on != 1) & (rR.recall_on == 1)).any()
    return out


# response-rule columns of a retrieval row (the step's search and its evaluation; not a head's estimate)
RESP_COLS = ("Qsize", "qmax", "auc", "top1_", "corr_label_w", "sel_", "n_sel", "th_sel", "o_th_same", "o_dl_same", "o_resp1",
             "o_th1", "o_dl1", "o_ne_", "o_dth_", "o_ddl_")


def _inv_heads():
    from calib.recall.driver import HeadSpec
    H, pair, tk = _heads(skip=("flat",))
    pair("hall2", 60, ret_theta="all", ret_delta="same", dl_cap=CAP, **tk)
    H.append(HeadSpec("hallA", rng_index=64, ret_theta="all", ret_delta="same", dl_cap=CAP, ret_on="cand", **tk))
    H.append(HeadSpec("hallA:M1", rng_index=65, ret_theta="all", ret_delta="same", dl_cap=CAP, ret_on="cand", **tk,
                      **dict(MK, pi_start="half")))
    return H


def _distances(kind: str):
    """Patch of the window distance of every search (driver.pair_e): "rev" reverses the distances over the candidates
    (a permutation), "far" multiplies them by 100 (no candidate within eps: the response rule retains none)."""
    from calib.recall import driver as D

    def patch():
        orig = D.pair_e

        def pe(sp, tr, mu, ia, ic):
            E = np.asarray(orig(sp, tr, mu, ia, ic), float).reshape(-1, len(np.unique(ic)))   # candidates x offsets
            return (E[::-1] if kind == "rev" else 100.0 * E).reshape(-1)
        D.pair_e = pe
        return lambda: setattr(D, "pair_e", orig)
    return patch


def test_cand_distance_invariance():
    """hallA (ret_on="cand") reads no response distance: with the window distances of every search reversed over the
    candidates, or multiplied by 100, every output of hallA and hallA:M1 is unchanged (raw rows but o_same, which compares
    its sets with the response rule's; its retrieval rows but the response rule's columns; labels; particle
    diagnostics), while hall2 (its sets in the response order) and ref change."""
    base = _run("v41a_inv_base", _inv_heads(), True)
    out = {}
    for kind in ("rev", "far"):
        x = _run(f"v41a_inv_{kind}", _inv_heads(), True, patch=_distances(kind))
        for nm in ("hallA", "hallA:M1"):
            a, b = _rows_of(base[0], "method", nm), _rows_of(x[0], "method", nm)
            assert len(a) and (a.recall_on == 1).any() and _same(a, b, [c for c in base[0].columns if c != "o_same"]), (kind, nm)
        qa, qb = _rows_of(base[1], "head", "hallA"), _rows_of(x[1], "head", "hallA")
        assert len(qa) and len(qa) == len(qb) and qa.tf_err.notna().any(), kind
        own = [c for c in qa.columns if not c.startswith(RESP_COLS)]
        assert {"tf_err", "o_th_n", "o_dl_n", "o_th_dq", "o_dl_dq", "o_dl_dth"} <= set(own)
        bad = [c for c in own if not _same(qa, qb, [c])]
        assert not bad, (kind, bad)
        if len(base[2]) and "head" in base[2].columns:
            assert _same(_rows_of(base[2], "head", "hallA"), _rows_of(x[2], "head", "hallA"), base[2].columns), kind
        pa = _rows_of(base[3], "head", "hallA")
        assert len(pa) and _same(pa, _rows_of(x[3], "head", "hallA"), base[3].columns), kind
        # the patch does change what reads the response distance
        assert not _same(_rows_of(base[1], "head", "tfp"), _rows_of(x[1], "head", "tfp"), ["Qsize", "top1_Dtrue"]), kind
        for nm in ("hall2", "tfp"):
            assert not _same(_rows_of(base[0], "method", nm), _rows_of(x[0], "method", nm), ["theta_filt"]), (kind, nm)
        out[f"hallA_rows_{kind}"] = int(len(qa))
    return out


# ---------------------------------------------------------------------------------------------------- 3. summary
EFF_TH = {"rnd2": 0.04, "rnd": 0.04, "hall2": 0.02, "hall": 0.02, "hallA": 0.03, "top1th": 0.0, "flat": 0.03, "loc": 0.05,
          "PS": 0.08, "off": 0.08}
EFF_RM = {"rnd2": 0.05, "rnd": 0.03, "hall2": 0.04, "hall": 0.03, "hallA": 0.06, "top1th": 0.01, "flat": 0.02, "loc": 0.04,
          "PS": 0.1, "off": 0.1}


def _write_cell(d: Path, seeds, version="v4.1a", T=40):
    """A synthetic v4.1a folder (heads of p41aS6; known effects on the revisit rows, tau sources oracle / wcusum / bocpd)."""
    import calib.run_recall_multiregime as R
    from calib.recall.summarize_v41a import head_label
    d.mkdir(parents=True)
    keys = []
    for seed in seeds:
        for ts in ("oracle", "wcusum", "bocpd"):
            H = R.heads_for("p41aS6", ts, TUNED, R.PS_LOCAL[ts])
            lab = {h.name: head_label(asdict(h)) for h in H}
            key = f"s{seed}_reset_S_x_{ts}"
            keys.append(key)
            g = np.random.default_rng([seed, len(ts)])
            t = np.arange(1, T + 1)
            seg = (t >= 20).astype(int)
            n_true = np.where(seg == 0, t, t - 19)
            th = 1.0 + 0.01 * t
            base_err = 0.1 + 0.02 * g.standard_normal(T)
            base_rm = 0.5 + 0.02 * g.standard_normal(T)
            noise = {L: 0.002 * g.standard_normal(T) for L in sorted(set(EFF_TH) | {"ref"})}
            rows = []
            for m in [R.PS_LOCAL[ts]] + [h.name for h in H]:
                L = lab.get(m) or "PS"
                core = L.replace(":M1", "")
                m1 = 0.001 * (seed % 3) if ":M1" in L else 0.0
                tcore = {"rnd2": "rnd", "hall2": "hall"}.get(core, core)        # hard rnd2 / hall2 theta = rnd / hall theta
                e_th = base_err + (EFF_TH.get(tcore, 0.0) + m1) * seg + (noise[tcore] if tcore in noise and tcore != "ref" else 0.0)
                e_rm = base_rm + (EFF_RM.get(core, 0.0) + m1) * seg
                filt = np.r_[np.nan, th[:-1]] + e_th
                rec = np.where(core in ("PS", "off"), 0.0, (n_true >= 2).astype(float))
                own = core in ("rnd", "hall", "rnd2", "hall2", "hallA", "top1th")
                for i in range(T):
                    rows.append(dict(method=m, t=t[i], seg=seg[i], n_true=n_true[i], revisit=seg[i], theta_star=th[i],
                                     theta_filt=filt[i], theta_hat=filt[i], rmse_f=e_rm[i], ls_joint=-e_rm[i], cov90=0.9,
                                     recall_on=rec[i], th_lo90=filt[i] - 0.1, th_hi90=filt[i] + 0.1,
                                     dmin_prev=0.0 if seg[i] else np.nan, pi_rec=np.nan, pi_rec_filt=np.nan, local=R.PS_LOCAL[ts],
                                     seed=seed, tau_source=ts, o_same=(0.0 if rec[i] else np.nan) if own else np.nan))
            (d / "raw").mkdir(exist_ok=True)
            pd.DataFrame(rows).to_csv(d / "raw" / f"{key}.csv.gz", index=False)
            inv = {v: k for k, v in lab.items() if v}
            q = []
            for i in range(T):
                if n_true[i] > 6:
                    continue
                ne = 0 if seg[i] == 0 else 40
                k = 0 if ne == 0 else 3
                for L in ("ref", "flat", "rnd", "hall", "rnd2", "hall2", "hallA", "top1th"):
                    if ne == 0:
                        continue
                    r = dict(head=inv[L], t=t[i], n=n_true[i], n_ent=ne, Qsize=k, n_sel=k, revisit=seg[i], seg_true_start=19 * seg[i],
                             n_true=n_true[i], o_ne_th=int(i % 2), o_ne_th_reg=0, o_ne_dl=0, o_ne_dl_reg=0, o_dth_resp1=0.1,
                             o_dth_best=0.05, o_dth_respq=0.08, o_dth_oq=0.06, o_dth_all=0.2, o_ddl_resp1=0.3, o_ddl_best=0.2,
                             o_ddl_respq=0.25, o_ddl_oq=0.22, o_ddl_all=0.5, any_reg=1, tf_err=0.1)
                    if L in ("rnd", "hall", "rnd2", "hall2", "hallA", "top1th"):
                        nth = {"rnd": k, "rnd2": k, "hall": ne, "hall2": ne, "hallA": ne, "top1th": 1}[L]
                        ndl = {"rnd": k, "rnd2": k, "hall": k, "hall2": 32, "hallA": 32, "top1th": k}[L]
                        r.update(o_th_n=nth, o_dl_n=ndl, o_th_same=0, o_dl_same=int(L in ("rnd", "hall", "top1th")),
                                 o_th_dq=0.15, o_th_ddl=0.35, o_th_corr_w=0.5)
                    q.append(r)
            (d / "retr").mkdir(exist_ok=True)
            pd.DataFrame(q).to_csv(d / "retr" / f"{key}.csv.gz", index=False)
            (d / "meta").mkdir(exist_ok=True)
            (d / "meta" / f"{key}.json").write_text(json.dumps(dict(
                job=dict(version=version, oracle_diag=True, seed=seed, tau_source=ts, local=R.PS_LOCAL[ts]),
                heads=[asdict(h) for h in H], T=T + 1, wall=10.0,          # raw rows: batches t = 1..T (= 1..meta T - 1)
                timing=dict(local=5.0), timing_heads={h.name: [0.1, 0.1] for h in H}), default=str))
    (d / "profile.json").write_text(json.dumps(dict(profile="p41aS6", job_keys=keys, launches=[])))


def _md_ok(folder: Path):
    """Every markdown table has the same number of unescaped pipes in each of its lines."""
    for f in ("levels.md", "differences.md", "answers.md", "checks.md", "runtime.md"):
        for block in (folder / f).read_text(encoding="utf-8").split("\n\n"):
            L = [x for x in block.split("\n") if x.startswith("|")]
            if L:
                n = {len(x.replace("\\|", "")) - len(x.replace("\\|", "").replace("|", "")) for x in L}
                assert len(n) == 1, (f, L[:3])


def test_summary():
    from calib.recall import summarize_v41a as SA
    import calib.run_recall_multiregime as R
    labs = sorted(SA.head_label(asdict(h)) for h in R.heads_for("p41aS6", "oracle", TUNED, "PS-Oracle-BRPC-F"))
    want = ["flat", "hall", "hall2", "hallA", "loc", "off", "ref", "rnd", "rnd2", "top1th"]
    assert labs == sorted(want + [w + ":M1" for w in want if w != "off"]), labs
    # the v4o labels are unchanged for the v4o heads, and no v4.1a head gets one of them
    from calib.recall import summarize_v4o as SO
    for h in R.heads_for("p4oS6", "oracle", TUNED, "PS-Oracle-BRPC-F"):
        assert SA.head_label(asdict(h)) == SO.head_label(asdict(h))
    for h in R.heads_for("p41aS6", "oracle", TUNED, "PS-Oracle-BRPC-F"):
        if SA.head_label(asdict(h)).replace(":M1", "") in SA.NEW:
            assert SO.head_label(asdict(h)) in (None, "ref", "ref:M1") or h.ret_theta == "top1"
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _write_cell(tmp / "A", (10, 11, 12))
        _write_cell(tmp / "B", (10, 11, 12))
        SA.main(["--cells", f"A={tmp / 'A'}", f"B={tmp / 'B'}", "--out", str(tmp / "o3"), "--workers", "1"])
        A = pd.read_csv(tmp / "o3" / "v41a_tables.csv")
        assert set(A.tau) == {"all", "oracle", "wcusum", "bocpd"}
        get = lambda name, met, sub, cell, tau="all": A[(A.kind == "diff") & (A.name == name) & (A.metric == met) &
                                                        (A.subset == sub) & (A.cell == cell) & (A.tau == tau)].iloc[0]
        for tau in ("all", "oracle", "bocpd"):
            r = get("rnd2 - ref", "rmse_f", "rev", "pooled(A+B)", tau)
            assert abs(r["mean"] - 0.05) < 1e-9 and r.lo > 0 and r.n_seeds == 3, r
        r = get("rnd2 - rnd", "theta_err", "all", "A")
        assert r["mean"] == 0 and r.lo == 0 and r.hi == 0
        assert abs(get("hallA - hall2", "rmse_f", "rev", "B")["mean"] - 0.02) < 1e-9
        assert abs(get("ref - loc", "theta_err", "rev", "A", "wcusum")["mean"] + 0.05) < 2e-3
        Ans = pd.read_csv(tmp / "o3" / "answers.csv")
        x = Ans[(Ans.pair == "rnd2 - ref") & (Ans.metric == "rmse_f")].iloc[0]
        assert x.call == "ref better" and x.cell == "pooled(A+B)"
        x = Ans[(Ans.pair == "rnd2:M1 - rnd:M1") & (Ans.metric == "theta_err") & (Ans.subset == "all")].iloc[0]
        assert x.call.startswith("identical")
        C = pd.read_csv(tmp / "o3" / "checks.csv")
        new = C[C.check.isin(["hard theta = counterpart theta (all rows)", "k_t = ref's k_t at every search step",
                              "o_same on exactly the recall rows", "entrance count o_th_n", "entrance count o_dl_n",
                              "recall exactly at its trigger steps (tf_err written)", "rnd2 theta set = rnd theta set (same columns)"])]
        assert len(new) and (new.max_abs == 0).all(), new[new.max_abs != 0]
        _md_ok(tmp / "o3")
        out["lines_3seeds"] = int(len(A))
        # one seed: means only, marked
        _write_cell(tmp / "S1", (10,))
        SA.main(["--cells", f"A={tmp / 'S1'}", "--out", str(tmp / "o1"), "--workers", "1"])
        A1 = pd.read_csv(tmp / "o1" / "v41a_tables.csv")
        assert (A1.n_seeds == 1).all() and A1.lo.isna().all()
        D = (tmp / "o1" / "differences.md").read_text(encoding="utf-8")
        assert "1 seed, no interval" in D and "1 seed, no interval" in (tmp / "o1" / "levels.md").read_text(encoding="utf-8")
        Ans1 = pd.read_csv(tmp / "o1" / "answers.csv")
        assert len(Ans1) and set(Ans1.call) <= {"1 seed, no interval", "identical (0 in every seed)"} and (Ans1.cell == "A").all()
        same1, rr1 = Ans1[(Ans1.pair == "rnd2 - rnd") & (Ans1.metric == "theta_err")], Ans1[Ans1.pair == "rnd2 - ref"]
        assert len(same1) and (same1.call == "identical (0 in every seed)").all()  # exact 0 with one seed
        assert len(rr1) and (rr1.call == "1 seed, no interval").all()
        _md_ok(tmp / "o1")
        # a hard theta that is not the counterpart's is caught
        f = tmp / "S1" / "raw" / "s10_reset_S_x_oracle.csv.gz"
        df = pd.read_csv(f)
        mth = df.method.str.endswith(":rnd2")
        df.loc[mth, "theta_filt"] += 0.01
        df.to_csv(f, index=False)
        SA.main(["--cells", f"A={tmp / 'S1'}", "--out", str(tmp / "o1b"), "--workers", "1"])
        C1 = pd.read_csv(tmp / "o1b" / "checks.csv")
        h = C1[(C1.check == "hard theta = counterpart theta (all rows)") & (C1.metric == "theta_filt") & (C1.pair == "rnd2 - rnd")]
        assert (h.max_abs.max() > 0.009) and "line(s) not 0" in (tmp / "o1b" / "checks.md").read_text(encoding="utf-8")
        # strictness: a missing retrieval file and a folder of another version stop the script
        (tmp / "A" / "retr" / "s11_reset_S_x_bocpd.csv.gz").unlink()
        try:
            SA.main(["--cells", f"A={tmp / 'A'}", "--out", str(tmp / "o4"), "--workers", "1"])
        except SystemExit as e:
            assert "not finished" in str(e)
        else:
            raise AssertionError("missing retr file accepted")
        SA.main(["--cells", f"A={tmp / 'A'}", "--out", str(tmp / "o5"), "--workers", "1", "--allow_incomplete"])
        assert "not finished" in (tmp / "o5" / "levels.md").read_text(encoding="utf-8")
        _write_cell(tmp / "V4o", (10,), version="v4o")
        try:
            SA.main(["--cells", f"X={tmp / 'V4o'}", "--out", str(tmp / "o6"), "--workers", "1"])
        except SystemExit as e:
            assert "version" in str(e)
        else:
            raise AssertionError("a v4o folder accepted")
        # raw rows against the meta file: a head without rows, or a head with missing batches, stops the script;
        # --allow_incomplete leaves that stream out of every table (listed under NOTES)
        for nm, cut in (("Cov1", lambda df: df.method.str.endswith(":top1th")),
                        ("Cov2", lambda df: df.method.str.endswith(":hallA") & df.t.isin([5, 6]))):
            _write_cell(tmp / nm, (10, 11))
            f = tmp / nm / "raw" / "s10_reset_S_x_oracle.csv.gz"
            df = pd.read_csv(f)
            df[~cut(df)].to_csv(f, index=False)
            want = ":top1th: no row" if nm == "Cov1" else ":hallA: 38 of 40 batches"
            try:
                SA.main(["--cells", f"A={tmp / nm}", "--out", str(tmp / f"o_{nm}"), "--workers", "1"])
            except SystemExit as e:
                assert "do not cover" in str(e) and want in str(e), str(e)
            else:
                raise AssertionError(f"{nm}: raw rows without {want!r} accepted")
            SA.main(["--cells", f"A={tmp / nm}", "--out", str(tmp / f"o_{nm}b"), "--workers", "1", "--allow_incomplete"])
            assert want in (tmp / f"o_{nm}b" / "levels.md").read_text(encoding="utf-8")
            keys = set(pd.read_csv(tmp / f"o_{nm}b" / "v41a_streams.csv.gz").key)
            assert "s10_reset_S_x_oracle" not in keys and {"s10_reset_S_x_bocpd", "s11_reset_S_x_oracle"} <= keys, nm
        # pooled lines need seeds common to every cell: none stops the script; --allow_incomplete says so on every line
        _write_cell(tmp / "SA", (10,))
        _write_cell(tmp / "SB", (11,))
        try:
            SA.main(["--cells", f"A={tmp / 'SA'}", f"B={tmp / 'SB'}", "--out", str(tmp / "o9"), "--workers", "1"])
        except SystemExit as e:
            assert "no common seeds" in str(e), str(e)
        else:
            raise AssertionError("cells without a common seed accepted")
        SA.main(["--cells", f"A={tmp / 'SA'}", f"B={tmp / 'SB'}", "--out", str(tmp / "o9b"), "--workers", "1", "--allow_incomplete"])
        A9 = pd.read_csv(tmp / "o9b" / "v41a_tables.csv")
        P9 = A9[A9.cell == "pooled(A+B)"]
        assert len(P9) and (P9.n_seeds == 0).all() and (A9[A9.cell != "pooled(A+B)"].n_seeds == 1).all()
        Ans9 = pd.read_csv(tmp / "o9b" / "answers.csv")
        assert len(Ans9) and (Ans9.cell == "pooled(A+B)").all() and (Ans9.call == "no common seeds").all() and \
            (Ans9.value == "no common seeds").all()
        assert "no common seeds" in (tmp / "o9b" / "differences.md").read_text(encoding="utf-8")
        _md_ok(tmp / "o9b")
        # a hallA on the reference's random positions was written before the v4.1a fix: it stops the script;
        # --allow_incomplete leaves hallA out of those jobs (here seed 10), never mixing the two definitions
        _write_cell(tmp / "Old", (10, 11))
        for f in sorted((tmp / "Old" / "meta").glob("s10_*.json")):
            m = json.loads(f.read_text())
            ri = {SA.head_label(h): h["rng_index"] for h in m["heads"]}
            for h in m["heads"]:
                if SA.head_label(h) in ("hallA", "hallA:M1"):
                    h["rng_index"] = ri[SA.head_label(h).replace("hallA", "ref")]
            f.write_text(json.dumps(m))
        try:
            SA.main(["--cells", f"A={tmp / 'Old'}", "--out", str(tmp / "o10"), "--workers", "1"])
        except SystemExit as e:
            assert "before the v4.1a fix" in str(e), str(e)
        else:
            raise AssertionError("a hallA written before the fix accepted")
        SA.main(["--cells", f"A={tmp / 'Old'}", "--out", str(tmp / "o10b"), "--workers", "1", "--allow_incomplete"])
        assert "before the v4.1a fix" in (tmp / "o10b" / "levels.md").read_text(encoding="utf-8")
        A10 = pd.read_csv(tmp / "o10b" / "v41a_tables.csv")
        lv = A10[(A10.kind == "level") & (A10.tau == "all") & (A10.metric == "theta_err") & (A10.subset == "all")]
        assert set(lv[lv.name.isin(["hallA", "hallA:M1"])].n_seeds) == {1} and set(lv[lv.name == "ref"].n_seeds) == {2}, lv
        _md_ok(tmp / "o10b")
    return out


if __name__ == "__main__":
    import time
    for f in (test_options_and_runner, test_off_unchanged_and_truth, test_sets_and_crn, test_cand_distance_invariance,
              test_summary):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
