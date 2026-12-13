"""Checks of version v4.2 full (the coverage gate of the particle fused head's theta likelihood set per head,
HeadSpec.tf_kappa, and in the local learner, method suffix -Gk<K>; runner profiles p42H, p42Hg, p42Hk, p42P, p42Pg, p42Pk;
docs/notes/recall_versions.md, workdoc section "v4.2 full").
    conda run -n BRPC python -m calib.recall.test_recall_v42f          (a few minutes)

1. options and runner: validate_v42f (accepted and refused values and heads; run_pass refuses a bad head), retrieval keys,
   fuser keys, grid_matches, kappa_tag; the local learner's suffix -Gk<K>: tgate_suffix and split_tgate are inverse
   (K written as the shortest decimal form without an exponent: 4, 0.5, 0.3333333333333333, inf; random values and
   random suffix texts), a value without a suffix refused (negative, nan, bool, text; numbers that need an exponent), a
   malformed suffix, a K that reads back as another number (a very long integer, extra digits), a suffix after -Gk<K>, a
   second -Gk and -Gk<K> with -Gate refused by split_tgate and method_meta with a ValueError that names the problem;
   configs.check_theta_gate_kappa and build_cfg (None or a number >= 0 or inf; bool, text, nan and negative values
   refused); every earlier method name keeps its meta and config; validate_v42f_local (run_pass with a
   tempered local learner refuses a head without tf_kappa); every head of the earlier profiles has tf_kappa None, no
   "v42f" in its retrieval key and no tf_kappa in its job signature; the heads of the six p42 profiles (per gate setting
   the spec of the p41a head of its type with tf_kappa: that of p41aH in the cells Hg and Pg, of p41aHn in the others;
   the local learner's suffix in the head names; ref and its M1 twin also at kappa 2 and 8; share keys) and jobs (H, P:
   the p41aHn jobs; Hg, Pg: the p41aH jobs; Hk, Pk: the p41aHn jobs with the local learner -Gk4; P*: partial_share 1 and
   the key suffix _ps1; profile, version and oracle_diag apart); a local learner of another gate refused in every cell;
2. defaults bit-identical: digests of short runs (run_job, 100 batches, 64 particles) of one job each of p41aH, p41aS6
   and p41aHn (raw, retrieval, label and particle diagnostic rows, and the meta file but its run-time fields timing,
   timing_heads, timing_tf, wall, peak_rss_mb and finished, in its key order: job, signature, stream, detected change
   points, heads with every field and no tf_kappa, ...) and of the job signatures of every job of the v4, v4o and v4.1a
   profiles, pinned with the code before v4.2 full (numpy 2.4.6, scipy 1.17.1, torch 2.13.0+cpu, pandas 3.0.3; the run
   digests are skipped with a note under other versions); the heads of those meta files are asdict of the heads without
   tf_kappa, in field order (any versions);
3. the tempered local learner: one particle filter step (calib/pf.py) with a fixed log-likelihood on batches reaching 2,
   3 and 4 quarters: kappa inf = the binary gate and kappa 0 = no gate in every output and the state (weights, particles,
   random numbers); kappa 4 on 2 quarters: the weights get alpha * loglik with alpha = (2 / 4) ** 4, the evidence returned
   is that of the untempered step (as with the gate); alpha per batch; 4 quarters: the full step at every kappa; a kappa
   without theta_gate_x refused; a negative, nan, bool or text kappa refused; a kappa whose alpha underflows to 0 (2
   quarters: 1075, 1e6, 1e300) = the binary gate bit for bit, 1074 still tempered; log-likelihoods with -inf entries (2,
   3 and 4 quarters, every kappa): no nan in the weights, the particles, the evidence or the ESS, the -inf entries get
   weight 0 under kappa 4, a huge kappa = the binary gate and kappa 0 = no gate; passes without heads (design H, 100
   batches, 64 particles) with the local learners
   PS-Oracle, PS-C and PS-B: -Gkinf = -Gate and -Gk0 = the learner without suffix in every column and the detected change
   points, -Gk4 differs from both;
4. short real stream (design H, K 5, 120 batches, 64 particles), the head types of the p42 profiles (ref, its M1 twin,
   flat, hall, loc):
   - adding heads with tf_kappa leaves every head without it unchanged (every table, the local learner);
   - tf_kappa = 0 in a pass without the gate = the head without tf_kappa, every column of every table (history rows of
     its fuser too); tf_kappa = inf in a pass with the gate = the head without tf_kappa (the pass's binary gate) likewise;
   - common random numbers, in the pass without the gate and in the pass with it (heads with kappa 0, 4 and inf next to
     the head without tf_kappa): per head type the generators of every kappa end in the same state, the same search
     steps (t, n, n_ent, Qsize, n_sel) and recall on the same rows at every kappa; kappa 4 and inf differ from 0 on recall
     rows, the hard heads are equal at every kappa on the rows without recall; grid diagnostics only where the
     likelihoods match (pass without the gate: kappa 0; pass with it: kappa inf);
   - across passes, with the stream number of the pass without the gate (patched; oracle change points): the fuser
     histories of kappa 0, 4 and inf and the theta columns of the hard heads with kappa 0, 4 and inf on every recall row
     are those of the pass without the gate, and tf_kappa = inf there = the head without tf_kappa with the gate;
     unpatched they differ (other random numbers);
5. profile identities (run_job, 100 batches, 64 particles, seed 10): the heads with kappa 0 of p42H (reset, wcusum) =
   the heads of p41aHn, the heads with kappa inf of p42Hg (random, oracle) = the heads of p41aH, every column both runs
   fill (the p41a jobs also write oracle diagnostics), with the fuser histories, the local learner's rows and the
   detected change points;
6. design S with batch 6 (S6): every batch of the p41aS6 streams of seeds 10-12 reaches the four quarters, and the heads
   with kappa 0, 4, inf are identical in every column but the grid diagnostics (kept for kappa 0 only in a pass without
   the gate); design H: every partial batch reaches exactly two quarters (alpha_t = 0.5 ** kappa), partial_share = 1:
   every batch partial;
7. runner: main on one p42Pk job (seed 10, --limit 1, 40 batches, 64 particles): files, meta (version, partial_share, the
   local learner -Gk4, heads with tf_kappa and the suffix, a particle fuser per kappa), every batch partial, profile.json;
   a second launch skips the job;
8. summarize_v42 on synthetic folders (six cells, the jobs of the six profiles; known effects of the head's gate, the head
   type and the cell's local learner): method level per family (each method from the cell whose local learner has its
   gate, rows paired by stream and batch across the cells), fuser gate only per cell (labelled with the cell's local
   gate; rmse_f, coverage and M1 lines marked not method-level), no line pools two cells or the two families, the
   prior-only notes per cell and method level (cells P and Pk: the kinf heads "fuser prior-only"; cell Pg: the kinf
   heads "prior-only floor", the other heads and PS "local learner prior-only"; method level P: kinf "prior-only floor",
   PS@kinf "local learner prior-only") in the CSV files, the tables, the answers and the detection lines, detection of
   the local learners (n_detected, det_within2, false_alarm; true change points before T), coverage against its nominal
   value, seed-weighted pooling over the tau sources (the streams of one seed have different effects and every seed the
   same mean: an interval of width 0), rows, streams and seeds per line (the first batch without theta_err dropped),
   checks (one that is not 0: a gate check), runtime per kappa, escaped markdown, one seed; checks before any table:
   stream_config is the configuration run_job builds (p42H, p42P and a job with lam, captured at make_stream), the jobs
   of the six profiles pass the within-cell and cross-cell checks, and the script stops with nothing written for cells of
   one family with another lam, K or sigma_eps, another truth (theta_star) in one stream of one cell, another truth for
   one method of a job, and jobs of one cell with another lam; unmatched rows (nan and inf values on one side), a head
   without values for one seed (flagged: !seeds, SEEDS DIFFER, checks.md; n seeds per column), an undefined detection
   metric (a stream without detections: dropped, unmatched at method level), every count by hand; refusals (no
   profile.json, missing file, another version, a missing head, raw rows with a gap, two cells of one family with the
   same local gate, a stream missing in a cell of the family, a malformed local suffix) and what --allow_incomplete lets
   through.
"""
from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import json
import math
import os
import re
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from calib.recall.test_recall_v4o import MK, TK, TUNED, _rows_of, _same

INF = float("inf")
LOC = "PS-Oracle-BRPC-F"
CTRL = ("PS-Oracle-BRPC-F", "PS-C-BRPC-F", "PS-B-BRPC-F")
THC = ["theta_filt", "theta_hat", "th_lo90", "th_hi90"]
SEARCH = ["t", "n", "n_ent", "Qsize", "n_sel"]
PINNED_WITH = ("2.4.6", "1.17.1", "2.13.0+cpu", "3.0.3")        # numpy, scipy, torch, pandas of the pinned run digests
PIN_JOBS = (("p41aH", "random", "oracle"), ("p41aS6", "reset", "bocpd"), ("p41aHn", "reset", "wcusum"))
PIN = dict(               # computed with the tree before v4.2 full (and equal with it)
    signatures="2438670dbafb4e6846c21a4fd584bd1b29e17f4680966287bc6f9c47c84becf7",
    p41aH="8b8ca03bec15e0883ff4109c56ced77777d8347e0903f39b8c41c5e9b0f9d791",
    p41aS6="b98fac17f77073c3f9fc5d3a9f230191348055c19bd4b3ccef880dc42c2d9328",
    p41aHn="bc6584a775040084b816edaf56b6f391a552ed982b8223e6c491f06559b1765d")


# ---------------------------------------------------------------------------------------------------- helpers
def _refused(fn, *a, word=None, **k):
    try:
        fn(*a, **k)
    except (ValueError, SystemExit) as e:
        assert word is None or word in str(e), str(e)
        return str(e)
    raise AssertionError(f"accepted: {a} {k}")


def _types():
    """(type, random position, spec) of the four head types of the p42 profiles (runner heads_v42) and the M1 twin."""
    return [("tfp", 60, dict(TK)), ("tfp:M1", 61, dict(TK, **MK)), ("flat", 62, dict(TK, th_fuse="flat")),
            ("hall", 60, dict(TK, ret_theta="all")),
            ("loc", 84, dict(TK, th_fuse="flat", tf_delta="fresh", tf_on="always"))]


def _tag(k) -> str:
    from calib.recall.theta_fuse_pf import kappa_tag
    return "none" if k is None else kappa_tag(k)


def _heads(kappas, types=None):
    """Heads <type>@<tag> for every kappa (None: the head without tf_kappa), in this order."""
    from calib.recall.driver import HeadSpec
    H = []
    for k in kappas:
        for nm, ri, kw in _types():
            if types is None or nm in types:
                H.append(HeadSpec(f"{nm}@{_tag(k)}", rng_index=ri, **kw, **({} if k is None else dict(tf_kappa=float(k)))))
    return H


def _stream(design="H", seed=4, **kw):
    from calib.recall.multiregime import MRConfig, make_stream
    if design == "S":
        kw.setdefault("batch_size", 6)
    return make_stream(seed, MRConfig(design=design, phase_mode="reset", K=5, **kw))


_CACHE = {}


def _pass(name, heads, local=LOC, design="H", T=120, P=64, patch=None):
    """One pass (cached by name): raw rows, retrieval rows, label rows, particle diagnostics, Head objects, meta."""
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
    pc = D.PassConfig(local_method=local, sigma_eps=0.2, max_batches=T, num_particles=P, intervals=True, theta_ci=True,
                      seg_diag=True)
    undo = patch() if patch else None
    try:
        D.Head.__init__ = init
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            rows, retr, labs, meta = D.run_pass(_stream(design), pc, heads, seed=5)
    finally:
        D.Head.__init__ = orig
        if undo:
            undo()
    out = (pd.DataFrame(rows), pd.DataFrame(retr), pd.DataFrame(labs), pd.DataFrame(meta.get("pfdiag") or []),
           {h.spec.name: h for h in made}, meta)
    _CACHE[name] = out
    return out


GRID = ("mean_g", "sd_g", "w1")     # pfdiag: the grid filter's diagnostics (only where the likelihoods match)


def _cols(df, drop=("method", "head", "kappa")):
    return [c for c in df.columns if c not in drop]


def _same_head(P1, a, P2, b, grid=True) -> list:
    """Every table of head a in pass P1 against head b in pass P2 (all columns but the head's name; grid=False: also
    without the grid diagnostics); returns the tables that differ."""
    bad = []
    for i, (sub, key) in enumerate((("raw", "method"), ("retr", "head"), ("labels", "head"), ("pfdiag", "head"))):
        x, y = P1[i], P2[i]
        if not len(x) or key not in x.columns:
            continue
        u, v = _rows_of(x, key, a), _rows_of(y, key, b)
        if not len(u) and not len(v):
            continue
        cols = sorted((set(_cols(u)) & set(_cols(v))) - (set() if grid else set(GRID)))
        if not _same(u, v, cols):
            bad.append(sub)
    return bad


def _smooth(pf, kappa):
    """History rows (pfdiag kind 'smooth') of the fuser with this kappa (None: the fuser without kappa)."""
    s = pf[pf.kind == "smooth"]
    if "kappa" not in s.columns:
        return s if kappa is None else s.iloc[:0]
    return s[s.kappa.isna()] if kappa is None else s[s.kappa == kappa]


def _gen_state(h):
    return (json.dumps(h.pf_rng.bit_generator.state, sort_keys=True, default=str), h.rng.state.numpy().tobytes(),
            hasattr(h, "sel_rng"), hasattr(h, "sub_rng"))


# ---------------------------------------------------------------------------------------------------- 1. options, runner
def test_options_and_runner():
    from calib.recall.driver import HeadSpec, retrieval_key, validate_v42f, validate_v42f_local
    from calib.recall import driver as D
    from calib.recall import local as L
    from calib.recall import theta_fuse_pf as TP
    from types import SimpleNamespace
    import calib.run_recall_multiregime as R
    flat, loc = dict(TK, th_fuse="flat"), dict(TK, th_fuse="flat", tf_delta="fresh", tf_on="always")
    for k in (None, 0, 0.0, 2, 4.0, 2.5, INF, np.float64(4.0), np.int64(8), 1e-9):
        for kw in (TK, flat, loc, dict(TK, ret_theta="all"), dict(TK, **MK)):
            validate_v42f(HeadSpec("h", tf_kappa=k, **kw))
    for k in (-1, -0.5, -INF, float("nan"), True, False, np.bool_(True), "4", [4]):
        _refused(validate_v42f, HeadSpec("h", tf_kappa=k, **TK), word="tf_kappa")
    for kw in (dict(), dict(TK, tf_rep="grid"), dict(TK, th_fuse="none"), dict(TK, cont="R2"), dict(TK, ctrl="ctl")):
        _refused(validate_v42f, HeadSpec("h", tf_kappa=4.0, **kw), word="tf_kappa")
    # run_pass validates every head before the stream
    pc = D.PassConfig(local_method=LOC, sigma_eps=0.2, max_batches=5, num_particles=16)
    _refused(D.run_pass, _stream(), pc, [HeadSpec("bad", tf_kappa=-1.0, **TK)], 5, word="tf_kappa")
    # keys: no "v42f" group without tf_kappa; one per kappa value with it
    k0 = retrieval_key(HeadSpec("h", **TK))
    assert "v42f" not in k0
    ks = {k: retrieval_key(HeadSpec("h", tf_kappa=k, **TK)) for k in (0.0, 4.0, INF)}
    assert all(v[:-2] == k0 and v[-2:] == ("v42f", k) for k, v in ks.items()) and len(set(ks.values())) == 3
    assert retrieval_key(HeadSpec("h", tf_kappa=4, **TK)) == ks[4.0]                      # int 4 = 4.0
    assert TP.fuser_key(HeadSpec("h", **TK), 64) == (0.05, 0.02, 64, 0)
    assert TP.fuser_key(HeadSpec("h", tf_kappa=4, **TK), 64) == (0.05, 0.02, 64, 0, 4.0)
    assert TP.fuser_key(HeadSpec("h", tf_kappa=INF, tf_M=128, **dict(TK, tf_pseed=2)), 64) == (0.05, 0.02, 128, 2, INF)
    on, off = SimpleNamespace(gate=True), SimpleNamespace(gate=False)
    for kap, want_on, want_off in ((None, True, True), (0.0, False, True), (INF, True, False), (4.0, False, False),
                                   (2.0, False, False)):
        assert (TP.grid_matches(kap, on), TP.grid_matches(kap, off)) == (want_on, want_off), kap
    assert TP.grid_matches(None, SimpleNamespace()) and not TP.grid_matches(0.0, SimpleNamespace())
    for k, want in ((0, "k0"), (0.0, "k0"), (4, "k4"), (INF, "kinf"), (2.5, "k2.5"), (1.000001, "k1.000001"),
                    (1 / 3, "k" + repr(1 / 3)), (1e-9, "k1e-09"), (8.0, "k8")):
        assert TP.kappa_tag(k) == want, (k, TP.kappa_tag(k))
    # the local learner's tempered gate: suffix -Gk<K>, parsing, meta and config; every earlier name unchanged
    for k, s in ((4, "-Gk4"), (4.0, "-Gk4"), (0, "-Gk0"), (-0.0, "-Gk0"), (INF, "-Gkinf"), (0.5, "-Gk0.5"), (2.25, "-Gk2.25"),
                 (16, "-Gk16"), (1 / 3, "-Gk0.3333333333333333"), (np.float64(4.0), "-Gk4"), (np.int64(8), "-Gk8"),
                 (2.0 ** 53, "-Gk9007199254740992")):
        assert L.tgate_suffix(k) == s and L.split_tgate("PS-B-BRPC-F" + s) == ("PS-B-BRPC-F", float(k)), (k, s)
    for k in (-1, float("nan"), -INF, "4", True, np.bool_(True), None, [4]):
        _refused(L.tgate_suffix, k, word="a number >= 0 or inf")
    for k in (1e-9, 1e20, 5e-324):
        _refused(L.tgate_suffix, k, word="needs an exponent")
    for n in ("PS-B-BRPC-F", "PS-B-BRPC-F-Gate", "PS-B-BRPC-F-Refl", "PS-B-BRPC-F-Refl-Gate"):
        assert L.split_tgate(n) == (n, None), n
    assert L.split_tgate("PS-B-BRPC-F-Refl-Gk4") == ("PS-B-BRPC-F-Refl", 4.0)
    for sfx, word in (("-Gk", "malformed"), ("-Gk04", "malformed"), ("-Gk4.50", "malformed"), ("-Gk4.0", "malformed"),
                      ("-Gk-1", "malformed"), ("-Gknan", "malformed"), ("-Gk1e-09", "malformed"), ("-Gk4-Refl", "malformed"),
                      ("-Gk4 ", "malformed"), ("-Gk4-Gate", "not combined"), ("-Gk4-Gk2", "two tempered"),
                      ("-Gk" + "9" * 400, "reads as K = inf, written -Gkinf"),
                      ("-Gk12345678901234567890", "reads as K = 1.2345678901234567e+19, which has no suffix"),
                      ("-Gk0.33333333333333333", "written -Gk0.3333333333333333"), ("-Gk4.000000000000000001", "written -Gk4")):
        _refused(L.split_tgate, LOC + sfx, word=word)
        _refused(L.method_meta, LOC + sfx, word=word)
    _refused(L.method_meta, LOC + R.GATE + "-Gk4", word="not combined")
    # parse = format, on random values and random suffix texts: every K with a suffix reads back, every suffix that
    # split_tgate accepts is tgate_suffix of its K
    g = np.random.default_rng(3)
    vals = list(g.exponential(4.0, 300)) + list(g.integers(0, 10 ** 6, 100).astype(float)) + [x / 7 for x in range(50)]
    n_sfx = 0
    for k in vals + [float(x) for x in g.exponential(1e-5, 50)]:
        try:
            s = L.tgate_suffix(k)
        except ValueError as e:
            assert "needs an exponent" in str(e), (k, str(e))
            continue
        assert L.split_tgate(LOC + s) == (LOC, k), (k, s)
        n_sfx += 1
    n_txt = 0
    for _ in range(3000):
        txt = "".join(g.choice(list("0123456789.inf-"), size=int(g.integers(0, 7))))
        try:
            b, k = L.split_tgate(LOC + "-Gk" + txt)
        except ValueError:
            continue
        assert b == LOC and L.tgate_suffix(k) == "-Gk" + txt, txt
        n_txt += 1
    assert n_sfx > 400 and n_txt > 50, (n_sfx, n_txt)
    # the local learner's kappa: None or a number >= 0 or inf (configs.check_theta_gate_kappa; build_cfg)
    from calib.configs import check_theta_gate_kappa
    for k, want in ((None, None), (0, 0.0), (4, 4.0), (np.float64(2.5), 2.5), (np.int64(8), 8.0), (INF, INF), (-0.0, 0.0)):
        got = check_theta_gate_kappa(k)
        assert got == want and (got is None or type(got) is float), (k, got)
    assert math.copysign(1.0, check_theta_gate_kappa(-0.0)) == 1.0
    mk4 = L.method_meta(LOC + "-Gk4")
    for k in (-1, -INF, float("nan"), "4", True, np.bool_(False), [4]):
        _refused(check_theta_gate_kappa, k, word="theta_gate_kappa")
        _refused(L.build_cfg, dict(mk4, pf_theta_gate_kappa=k), 0.2, word="theta_gate_kappa")
    for lo in R.PS_LOCAL.values():
        for sfx in ("", R.GATE, R.REFL):
            m = L.method_meta(lo + sfx)
            assert "pf_theta_gate_kappa" not in m and L.build_cfg(m, 0.2).pf.theta_gate_kappa is None, lo + sfx
        mg, mk = L.method_meta(lo + R.GATE), L.method_meta(lo + "-Gk4")
        cg, ck = asdict(L.build_cfg(mg, 0.2)), asdict(L.build_cfg(mk, 0.2))
        assert mk.pop("pf_theta_gate_kappa") == 4.0 and mk == mg, lo
        assert ck["pf"].pop("theta_gate_kappa") == 4.0 and cg["pf"].pop("theta_gate_kappa") is None and ck == cg, lo
    # a pass with a tempered local learner takes particle fused heads with tf_kappa only
    validate_v42f_local(_heads([0.0, 4.0, INF]))
    for sp in (HeadSpec("h", **TK), HeadSpec("h"), HeadSpec("h", tf_kappa=4.0, **dict(TK, tf_rep="grid")),
               HeadSpec("h", tf_kappa=4.0, **dict(TK, cont="R2")), HeadSpec("h", tf_kappa=4.0, **dict(TK, ctrl="ctl"))):
        _refused(validate_v42f_local, [sp], word="tempered gate")
    pc = D.PassConfig(local_method=LOC + "-Gk4", sigma_eps=0.2, max_batches=5, num_particles=16)
    _refused(D.run_pass, _stream(), pc, [HeadSpec("h", **TK)], 5, word="tempered gate")
    # every head of the earlier profiles: tf_kappa None, key and job signature without it
    n_old = 0
    for fam, path in ((R.P4_PROFILES, R.P4_TUNED), (R.P4O_PROFILES, R.P4O_TUNED), (R.P41A_PROFILES, R.P41A_TUNED)):
        tuned = json.loads(Path(path).read_text())
        for prof in fam:
            for ts in ("oracle", "wcusum", "bocpd"):
                lo = R.PS_LOCAL[ts] + R.P4_CELLS[fam[prof]][1]
                for h in R.heads_for(prof, ts, tuned, lo):
                    assert h.tf_kappa is None and "v42f" not in retrieval_key(h)
                    assert "tf_kappa" not in R._head_sig(h), h.name
                    n_old += 1
    # the six p42 profiles: per gate setting the p41a head of its type with tf_kappa (cells Hg, Pg: those of p41aH, with the
    # gated local learner; the others: those of p41aHn); the local learner's suffix in the head names
    tuned = json.loads(Path(R.P42_TUNED).read_text())
    assert R.P42_PROFILES == {f"p42{c}": c for c in ("H", "Hg", "Hk", "P", "Pg", "Pk")}
    assert L.tgate_suffix(R.P42_LOCAL_KAPPA) == R.P42_CELLS["Hk"][1] == R.P42_CELLS["Pk"][1] == "-Gk4"
    assert {c: v for c, v in R.P42_CELLS.items()} == {"H": (None, ""), "Hg": (None, R.GATE), "Hk": (None, "-Gk4"),
                                                      "P": (1.0, ""), "Pg": (1.0, R.GATE), "Pk": (1.0, "-Gk4")}
    like = {"": "p41aHn", R.GATE: "p41aH", "-Gk4": "p41aHn"}     # the p41a profile whose heads and jobs a cell repeats
    for prof, cell in R.P42_PROFILES.items():
        ps, lsfx = R.P42_CELLS[cell]
        asfx = R.GATE if lsfx == R.GATE else ""
        for ts in ("oracle", "wcusum", "bocpd"):
            HA = {h.name: h for h in R.heads_for(like[lsfx], ts, tuned, R.PS_LOCAL[ts] + asfx)}
            H = R.heads_for(prof, ts, tuned, R.PS_LOCAL[ts] + lsfx)
            names = [h.name for h in H]
            assert len(set(names)) == len(names) == 5 * len(R.P42_GATES) + 2 * len(R.P42_REF_KAPPAS)
            base, baseA = R._sr_name(ts) + lsfx, R._sr_name(ts) + asfx
            assert all(n.startswith(base + ":") for n in names), names[:2]
            want = {"tfploc": f"{baseA}:tfploc", "tfpflat": f"{baseA}:e0.45:tfpflat", "ref": f"{baseA}:e0.45:tfp",
                    "ref:M1": f"{baseA}:e0.45:tfp:M1", "hall": f"{baseA}:e0.45:tfp:hall"}
            got, keys = {}, {}
            for h in H:
                tag = TP.kappa_tag(h.tf_kappa)
                if h.name.endswith(f":tfploc:{tag}"):
                    t = "tfploc"
                elif h.name.endswith(f":e0.45:tfpflat:{tag}"):
                    t = "tfpflat"
                elif h.name.endswith(f":e0.45:tfp:hall:{tag}"):
                    t = "hall"
                elif h.name.endswith(f":e0.45:tfp:{tag}:M1"):
                    t = "ref:M1"
                else:
                    assert h.name.endswith(f":e0.45:tfp:{tag}"), h.name
                    t = "ref"
                da, db = asdict(h), asdict(HA[want[t]])
                assert da.pop("tf_kappa") == h.tf_kappa and db.pop("tf_kappa") is None
                da.pop("name"), db.pop("name")
                assert da == db, (h.name, {k: (da[k], db[k]) for k in da if da[k] != db[k]})
                got.setdefault(t, []).append(h.tf_kappa)
                D.validate_v42f(h)
                keys.setdefault(retrieval_key(h), []).append(h.mix)
            for t in ("tfploc", "tfpflat", "hall"):
                assert got[t] == list(R.P42_GATES), (t, got[t])
            assert got["ref"] == got["ref:M1"] == list(R.P42_GATES) + list(R.P42_REF_KAPPAS)
            assert sorted(map(sorted, keys.values())) == sorted([["M0"]] * 9 + [["M0", "M1"]] * 5)
            if lsfx == "-Gk4":
                validate_v42f_local(H)
        for sfx in ("", R.GATE, "-Gk4", "-Gk2", "-Gk0", "-Gkinf"):
            if sfx != lsfx:
                _refused(R.heads_for, prof, "oracle", tuned, R.PS_LOCAL["oracle"] + sfx, word="gate")
        JA = {}
        for j in R.build_jobs(like[lsfx], tuned, list(R.P42_SEEDS)):          # p41a runs seeds 10-14 by default
            j = dict(j, local=j["local"] + lsfx) if lsfx == "-Gk4" else j
            ka = R.job_key(j)
            JA[ka if ps is None else ka.replace("_d0_", f"_d0_ps{ps:g}_")] = j
        J = {R.job_key(j): j for j in R.build_jobs(prof, tuned)}
        assert R.P42_SEEDS == (10, 11, 12) and len(R.build_jobs(prof, tuned, [10])) == 6
        assert len(J) == len(JA) == 18 and sorted(J) == sorted(JA), sorted(set(J) ^ set(JA))[:4]
        for ka in sorted(J):
            a, b = JA[ka], J[ka]
            da = {k: v for k, v in a.items() if k not in ("profile", "version", "oracle_diag")}
            db = {k: v for k, v in b.items() if k not in ("profile", "version", "partial_share")}
            assert da == db, (ka, da, db)
            assert a["oracle_diag"] is True and a["version"] == "v4.1a"
            assert b["version"] == "v4.2 full" and "oracle_diag" not in b and b.get("partial_share") == ps
            assert b["local"] == R.PS_LOCAL[b["tau_source"]] + lsfx and ka.endswith(b["local"])
    return dict(old_heads=n_old)


# ---------------------------------------------------------------------------------------------------- 2. defaults pinned
_JOBS, _TMP = {}, []


def _job_dir(profile, phase, tau, T=100, P=64):
    """A short run of one job (seed 10) through run_job, cached: (folder, job key)."""
    if (profile, phase, tau) in _JOBS:
        return _JOBS[(profile, phase, tau)]
    import calib.run_recall_multiregime as R
    from calib.recall import driver as D
    tuned = json.loads(Path(R.P41A_TUNED).read_text())
    J = [j for j in R.build_jobs(profile, tuned, [10]) if j["phase"] == phase and j["tau_source"] == tau]
    assert len(J) == 1, (profile, phase, tau)
    j = dict(J[0], fast_fit=True, share_learners=True)
    orig = D.run_pass

    def rp(st, pc, heads, seed, verbose=False):
        pc.max_batches, pc.num_particles = T, P
        return orig(st, pc, heads, seed, verbose)
    tmp = tempfile.TemporaryDirectory()
    _TMP.append(tmp)
    D.run_pass = rp
    try:
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            R.run_job(j, tmp.name, tuned)
    finally:
        D.run_pass = orig
    _JOBS[(profile, phase, tau)] = out = (Path(tmp.name), R.job_key(j))
    return out


VOLATILE = ("timing", "timing_heads", "timing_tf", "wall", "peak_rss_mb", "finished")      # run-time fields of a meta file


def _job_digest(profile, phase, tau) -> str:
    """Digest of a short run of one job of an earlier profile through run_job (the code of the tree on the path): the raw,
    retrieval, label and particle diagnostic files, and the meta file but its run-time fields (VOLATILE) in its key order
    (job, signature, stream, detected change points, heads with every field, ...)."""
    d, key = _job_dir(profile, phase, tau)
    h = hashlib.sha256()
    for sub in ("raw", "retr", "labels", "pfdiag"):
        f = d / sub / f"{key}.csv.gz"
        h.update(sub.encode())
        h.update(gzip.decompress(f.read_bytes()) if f.exists() else b"-")
    m = json.loads((d / "meta" / f"{key}.json").read_text())
    h.update(json.dumps({k: v for k, v in m.items() if k not in VOLATILE}, default=str, indent=1).encode())
    return h.hexdigest()


def _signature_digest() -> str:
    """Digest of the job key and signature of every job of the v4, v4o and v4.1a profiles (default tuned files)."""
    import calib.run_recall_multiregime as R
    out = []
    for fam, path in ((R.P4_PROFILES, R.P4_TUNED), (R.P4O_PROFILES, R.P4O_TUNED), (R.P41A_PROFILES, R.P41A_TUNED)):
        tuned = json.loads(Path(path).read_text())
        for prof in sorted(fam):
            for j in R.build_jobs(prof, tuned):
                j = dict(j, fast_fit=True, share_learners=True)
                heads = R.heads_for(j["profile"], j["tau_source"], tuned, j["local"]) if j["heads"] else []
                out.append([prof, R.job_key(j), R._job_signature(j, heads)])
    return hashlib.sha256(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest()


def _pinned() -> bool:
    import scipy
    return (np.__version__, scipy.__version__, torch.__version__, pd.__version__) == PINNED_WITH


def pin_digests() -> dict:
    """The digests of section 2 under the code on the path (run once with the tree before v4.2 full to pin them)."""
    out = dict(signatures=_signature_digest())
    for prof, phase, tau in PIN_JOBS:
        out[prof] = _job_digest(prof, phase, tau)
    return out


def test_defaults_pinned():
    import calib.run_recall_multiregime as R
    sig = _signature_digest()
    assert sig == PIN["signatures"], "the job signatures of the earlier profiles changed"
    # the heads in the meta files of the earlier profiles: every field of the head but tf_kappa, in field order (the meta
    # file written before the field existed)
    tuned = json.loads(Path(R.P41A_TUNED).read_text())
    for prof, phase, tau in PIN_JOBS:
        d, key = _job_dir(prof, phase, tau)
        txt = (d / "meta" / f"{key}.json").read_text()
        m = json.loads(txt)
        H = R.heads_for(prof, tau, tuned, m["job"]["local"])
        want = [{k: v for k, v in asdict(h).items() if k != "tf_kappa"} for h in H]
        assert all(h.tf_kappa is None for h in H) and '"tf_kappa"' not in txt, prof
        assert json.dumps(m["heads"]) == json.dumps(json.loads(json.dumps(want, default=str))), prof
    if not _pinned():
        import scipy
        return f"SKIPPED the pinned run digests (pinned with numpy, scipy, torch, pandas {PINNED_WITH}; here " \
               f"{(np.__version__, scipy.__version__, torch.__version__, pd.__version__)}); job signatures checked"
    bad = [p for p, phase, tau in PIN_JOBS if _job_digest(p, phase, tau) != PIN[p]]
    assert not bad, f"outputs of earlier profiles changed: {bad}"
    return dict(pinned=len(PIN))


# ---------------------------------------------------------------------------------------------------- 3. tempered local
def _pf_step(cfg, X, N=256, ninf=False):
    """One ParticleFilter.step_batch under PFConfig(**cfg) with a fixed log-likelihood (that of the full step resamples,
    that of the step tempered by (2 / 4) ** 4 does not; ninf: -inf for every seventh particle): (diag, weights, particles,
    torch generator state after the step, log-likelihood, weights before, the filter)."""
    from calib import pf as PF
    from calib.configs import PFConfig
    from calib.particles import ParticleSet
    g = torch.Generator().manual_seed(1)
    theta = torch.rand(N, 1, generator=g, dtype=torch.float64) * 3.0
    logw = torch.full((N,), -math.log(N), dtype=torch.float64)
    ll = -2.0 * ((theta[:, 0] - 1.2) / 0.3) ** 2
    if ninf:
        ll[::7] = -INF
    orig = PF.loglik_and_grads
    PF.loglik_and_grads = lambda *a, **k: {"loglik": ll.clone()}
    try:
        f = PF.ParticleFilter(ParticleSet(theta=theta.clone(), logw=logw.clone()), PFConfig(num_particles=N, **cfg))
        torch.manual_seed(7)
        d = f.step_batch(X, torch.zeros(X.shape[0], dtype=torch.float64), None, None, 1.0, 0.1)
        rs = torch.get_rng_state()
    finally:
        PF.loglik_and_grads = orig
    return d, f.particles.logw.clone(), f.particles.theta.clone(), rs, ll, logw, f


def _same_step(a, b) -> bool:
    if set(a[0]) != set(b[0]):
        return False
    for k in a[0]:
        u, v = a[0][k], b[0][k]
        if isinstance(u, torch.Tensor) or isinstance(v, torch.Tensor):
            if not (isinstance(u, torch.Tensor) and isinstance(v, torch.Tensor) and torch.equal(u, v)):
                return False
        elif u != v:
            return False
    return all(torch.equal(a[i], b[i]) for i in (1, 2, 3))


def test_local_tempered_gate():
    out = {}
    X2 = torch.tensor([[0.02], [0.1], [0.2], [0.3], [0.4], [0.45], [0.05], [0.15]], dtype=torch.float64)   # 2 quarters
    X3 = X2 * 1.5                                                                                         # 3 quarters
    X4 = torch.tensor([[0.1], [0.3], [0.6], [0.9], [0.2], [0.8]], dtype=torch.float64)                     # 4 quarters
    G = dict(theta_gate_x=(0.0, 1.0))
    cfgs = {"none": {}, "gate": G, "k0": dict(G, theta_gate_kappa=0.0), "k4": dict(G, theta_gate_kappa=4.0),
            "k2": dict(G, theta_gate_kappa=2.0), "kinf": dict(G, theta_gate_kappa=INF)}
    S = {(x, c): _pf_step(cfg, X) for x, X in (("X2", X2), ("X4", X4)) for c, cfg in cfgs.items()}
    a = S[("X2", "none")][6]
    for X, k, want in ((X2, 4.0, 0.0625), (X3, 4.0, 0.31640625), (X2, 2.0, 0.25), (X3, 2.0, 0.5625), (X2, INF, 0.0),
                       (X3, INF, 0.0), (X2, 0.0, 1.0), (X4, 4.0, 1.0), (X4, INF, 1.0)):
        a.config.theta_gate_x, a.config.theta_gate_kappa = (0.0, 1.0), k
        assert a._x_gate_alpha(X) == want, (k, want)
    a.config.theta_gate_kappa = None
    assert a._x_gate_alpha(X2) is None
    # 2 quarters: kappa inf = the binary gate (no reweighting, no resampling, no move), kappa 0 = no gate (the full step)
    g_, n_ = S[("X2", "gate")], S[("X2", "none")]
    assert _same_step(S[("X2", "kinf")], g_) and g_[0]["theta_step_skipped"] is True
    assert g_[0]["resampled"] is False and torch.allclose(g_[1], g_[5], rtol=0, atol=1e-12)
    assert _same_step(S[("X2", "k0")], n_) and n_[0]["resampled"] is True and "theta_step_skipped" not in n_[0]
    assert not _same_step(g_, n_)
    # kappa 4: the weights get alpha * loglik (no resampling here), the evidence is that of the untempered step
    k4 = S[("X2", "k4")]
    w = k4[5] + 0.0625 * k4[4]
    assert k4[0]["resampled"] is False and torch.equal(k4[2], g_[2])
    assert torch.allclose(k4[1], w - torch.logsumexp(w, dim=0), rtol=0, atol=1e-12)
    ev = float(torch.logsumexp(k4[5] + k4[4], dim=0))
    assert k4[0]["log_evidence"] == n_[0]["log_evidence"] == g_[0]["log_evidence"] == ev
    assert "theta_step_skipped" not in k4[0] and not _same_step(k4, g_) and not _same_step(k4, n_)
    out["ess_k4"] = round(k4[0]["ess"], 1)
    # 4 quarters: the full step at every kappa (and with the binary gate)
    for c in cfgs:
        assert _same_step(S[("X4", c)], S[("X4", "none")]), c
    _refused(_pf_step, dict(theta_gate_kappa=4.0), X2, word="theta_gate_x")
    # kappa validated; alpha that underflows to 0 takes the binary gate's path (bit for bit); -inf log-likelihoods
    for k in (-1.0, -INF, float("nan"), "4", True, np.bool_(True), [4]):
        _refused(_pf_step, dict(G, theta_gate_kappa=k), X2, word="theta_gate_kappa")
    for k in (1075.0, 1e6, 1e300):
        a.config.theta_gate_x, a.config.theta_gate_kappa = (0.0, 1.0), k
        assert a._x_gate_alpha(X2) == 0.0 and a._x_gate_alpha(X4) == 1.0, k
        assert (a._x_gate_alpha(X3) == 0.0) == (k > 1075), k              # 3 quarters: 0.75 ** 1075 is still > 0
        assert _same_step(_pf_step(dict(G, theta_gate_kappa=k), X2), g_), k
    a.config.theta_gate_kappa = 1074.0
    assert a._x_gate_alpha(X2) == 5e-324                  # the smallest float: still a tempered step
    a.config.theta_gate_kappa = None
    huge = dict(G, theta_gate_kappa=1e6)
    for xn, X in (("X2", X2), ("X3", X3), ("X4", X4)):
        Z = {c: _pf_step(cfg, X, ninf=True) for c, cfg in dict(cfgs, huge=huge).items()}
        for c, z in Z.items():
            assert not torch.isnan(z[1]).any() and not torch.isnan(z[2]).any(), (xn, c)
            assert math.isfinite(z[0]["log_evidence"]) and math.isfinite(z[0]["ess"]), (xn, c)
            assert z[0]["log_evidence"] == float(torch.logsumexp(z[5] + z[4], dim=0)), (xn, c)
        assert _same_step(Z["k0"], Z["none"]), xn
        if xn != "X4":
            assert _same_step(Z["huge"], Z["gate"]) and _same_step(Z["kinf"], Z["gate"]), xn
            assert Z["gate"][0]["theta_step_skipped"] is True and torch.equal(Z["gate"][1], Z["gate"][5]), xn
        else:
            assert all(_same_step(z, Z["none"]) for z in Z.values())
        z = Z["k4"]
        if not z[0]["resampled"]:
            al = 0.0625 if xn == "X2" else 0.31640625
            w = z[5] + al * z[4]
            w = w - torch.logsumexp(w, dim=0)
            inf = torch.isinf(z[4])
            assert inf.sum() == 37 and torch.equal(torch.isneginf(z[1]), inf), xn
            assert torch.allclose(z[1][~inf], w[~inf], rtol=0, atol=1e-12), xn
            out[f"ninf_{xn}_k4_ess"] = round(z[0]["ess"], 1)
    # passes without heads: -Gkinf = -Gate and -Gk0 = the learner without suffix, every column and the change points
    for ctrl in CTRL:
        P = {s: _pass(f"L{ctrl}{s}", [], local=ctrl + s, T=100) for s in ("", "-Gate", "-Gkinf", "-Gk0", "-Gk4")}
        rows = {s: _rows_of(P[s][0], "method", ctrl + s).reset_index(drop=True) for s in P}
        cols = [c for c in rows[""].columns if c not in ("method", "local")]
        taus = {s: list(P[s][5]["detected_taus"]) for s in P}
        assert len(rows[""]) == 99 and all(len(r) == 99 for r in rows.values())
        assert _same(rows["-Gkinf"], rows["-Gate"], cols) and taus["-Gkinf"] == taus["-Gate"], ctrl
        assert _same(rows["-Gk0"], rows[""], cols) and taus["-Gk0"] == taus[""], ctrl
        assert not _same(rows["-Gate"], rows[""], cols), ctrl
        th = {s: rows[s].theta_filt.to_numpy() for s in rows}
        n4 = (int((th["-Gk4"] != th["-Gate"]).sum()), int((th["-Gk4"] != th[""]).sum()))
        assert min(n4) > 50, (ctrl, n4)
        out[ctrl] = dict(detected={s or "plain": len(t) for s, t in taus.items()}, k4_rows_differ=n4)
    return out


# ---------------------------------------------------------------------------------------------------- 4. real stream
KAPPAS = (None, 0.0, 4.0, INF)
TYPES = [t[0] for t in _types()]


def _crn(P_, types, kappas, out=None):
    """Within one pass: per head type the generators of every kappa end in the state of the head without tf_kappa, the
    same search steps and recall on the same rows."""
    heads, raw, retr = P_[4], P_[0], P_[1]
    for t in types:
        st0 = _gen_state(heads[f"{t}@none"])
        for k in kappas:
            assert _gen_state(heads[f"{t}@{k}"]) == st0, (t, k)
            r0, rk = _rows_of(raw, "method", f"{t}@none"), _rows_of(raw, "method", f"{t}@{k}")
            assert np.array_equal(r0.recall_on.to_numpy(), rk.recall_on.to_numpy()), (t, k)
            if not t.endswith(":M1"):
                q0, qk = _rows_of(retr, "head", f"{t}@none"), _rows_of(retr, "head", f"{t}@{k}")
                assert len(q0) and _same(q0, qk, SEARCH), (t, k)


def test_kappa_equivalences():
    from calib.recall import theta_fuse_pf as TP
    base = _pass("U0", _heads([None]))
    U = _pass("U", _heads(KAPPAS) + _heads([2.0], types=("tfp", "tfp:M1")))
    G = _pass("G", _heads(KAPPAS), local=LOC + "-Gate")
    out = {}
    # adding heads with tf_kappa leaves the heads without it (and the local learner) unchanged
    for t in TYPES:
        assert not _same_head(base, f"{t}@none", U, f"{t}@none"), t
    assert _same(_rows_of(base[0], "method", LOC), _rows_of(U[0], "method", LOC), _cols(base[0]))
    assert _same(_smooth(base[3], None), _smooth(U[3], None), _cols(base[3]))
    # kappa 0 without the gate = no kappa; kappa inf with the gate = no kappa (the pass's binary gate); every table
    for t in TYPES:
        assert not _same_head(U, f"{t}@k0", U, f"{t}@none"), (t, _same_head(U, f"{t}@k0", U, f"{t}@none"))
        assert not _same_head(G, f"{t}@kinf", G, f"{t}@none"), (t, _same_head(G, f"{t}@kinf", G, f"{t}@none"))
    for P_, k in ((U, 0.0), (G, INF)):
        s0, sk = _smooth(P_[3], None), _smooth(P_[3], k)
        assert len(s0) and _same(sk, s0, _cols(s0)), k
        assert s0.mean_g.notna().all() and sk.mean_g.notna().all()
    # the other fusers: their history rows carry kappa, no grid diagnostics (no grid filter with their likelihood)
    for P_, ks in ((U, (4.0, INF, 2.0)), (G, (0.0, 4.0))):
        for k in ks:
            sk = _smooth(P_[3], k)
            assert len(sk) == len(_smooth(P_[3], None)) and sk.mean_g.isna().all(), k
    for P_, grid in ((U, ("none", "k0")), (G, ("none", "kinf"))):
        pf = P_[3][P_[3].kind != "smooth"]
        for t in TYPES:
            for k in ("none", "k0", "k4", "kinf"):
                x = _rows_of(pf, "head", f"{t}@{k}")
                if len(x):
                    assert x.mean_g.notna().any() == (k in grid), (t, k)
    # common random numbers in both passes: generators in the same end state; the same search steps and recall rows
    _crn(U, TYPES, ("k0", "k4", "kinf"))
    _crn(U, ("tfp", "tfp:M1"), ("k2",))
    _crn(G, TYPES, ("k0", "k4", "kinf"))
    # kappa 4 and inf change the recall rows; the hard heads have the local learner's rows where they do not recall
    raw = U[0]
    for t in TYPES:
        r0 = _rows_of(raw, "method", f"{t}@k0").reset_index(drop=True)
        on = r0.recall_on.to_numpy() == 1
        assert on.any()
        for k in ("k4", "kinf"):
            rk = _rows_of(raw, "method", f"{t}@{k}").reset_index(drop=True)
            d = np.abs(rk.theta_filt.to_numpy() - r0.theta_filt.to_numpy())
            assert (d[on] > 0).any(), (t, k)
            if not t.endswith(":M1") and (~on).any():
                assert _same(rk[~on], r0[~on], _cols(r0)), (t, k)
        out[f"recall_rows_{t}"] = int(on.sum())
    r4, ri = _rows_of(raw, "method", "tfp@k4"), _rows_of(raw, "method", "tfp@kinf")
    assert (r4.theta_filt.to_numpy() != ri.theta_filt.to_numpy()).any()
    # across passes, the stream number of the pass without the gate (patched; oracle change points): the fuser histories
    # and the hard heads' theta on every recall row of kappa 0, 4 and inf are those of the pass without the gate, and
    # kappa inf there = the head without kappa with the gate
    from types import SimpleNamespace

    def same_sid():
        old = TP.stream_id
        TP.stream_id = lambda st, pc: old(st, SimpleNamespace(local_method=pc.local_method.replace("-Gate", ""),
                                                              tau_source=pc.tau_source))
        return lambda: setattr(TP, "stream_id", old)
    Gp = _pass("Gp", _heads(KAPPAS), local=LOC + "-Gate", patch=same_sid)
    nogrid = [c for c in _cols(U[3]) if c not in GRID]
    for k in (0.0, 4.0, INF):
        a, b = _smooth(U[3], k), _smooth(Gp[3], k)
        assert len(a) and _same(a, b, nogrid), k
    assert _same(_smooth(U[3], INF), _smooth(Gp[3], None), nogrid)
    for t in TYPES:
        if t.endswith(":M1"):
            continue
        for kU, kG in (("k0", "k0"), ("k4", "k4"), ("kinf", "kinf"), ("kinf", "none")):
            a = _rows_of(U[0], "method", f"{t}@{kU}").reset_index(drop=True)
            b = _rows_of(Gp[0], "method", f"{t}@{kG}").reset_index(drop=True)
            on = a.recall_on.to_numpy() == 1
            assert np.array_equal(on, b.recall_on.to_numpy() == 1) and on.any(), (t, kU, kG)
            assert _same(a[on], b[on], THC), (t, kU, kG)
        a = _rows_of(U[0], "method", f"{t}@kinf").reset_index(drop=True)
        c = _rows_of(G[0], "method", f"{t}@none").reset_index(drop=True)
        on = a.recall_on.to_numpy() == 1
        assert not _same(a[on], c[on], THC), t                     # unpatched: other random numbers
        out[f"across_passes_rows_{t}"] = int(on.sum())
    return out


# ---------------------------------------------------------------------------------------------------- 5. profile identities
ORACLE_ONLY = ("n_true",)            # retrieval columns that the p41a jobs (oracle_diag) fill besides the o_* columns


def _read(d, sub, key):
    f = d / sub / f"{key}.csv.gz"
    return pd.read_csv(f, float_precision="round_trip", low_memory=False) if f.exists() else pd.DataFrame()


def _same_filled(x, y, only: set) -> bool:
    """x and y equal in every column both fill (names apart); the columns that only one fills go to only."""
    drop = {"method", "head", "local", "version", "kappa"}
    fx, fy = {c for c in x.columns if x[c].notna().any()}, {c for c in y.columns if y[c].notna().any()}
    one = (fx ^ fy) - drop
    only.update(one)
    return _same(x, y, sorted((set(x.columns) & set(y.columns)) - drop - one))


def test_profile_identities():
    from calib.recall.theta_fuse_pf import kappa_tag
    out = {}
    for pa, pb, phase, tau, kap in (("p41aHn", "p42H", "reset", "wcusum", 0.0), ("p41aH", "p42Hg", "random", "oracle", INF)):
        tag = kappa_tag(kap)
        (dA, kA), (dB, kB) = _job_dir(pa, phase, tau), _job_dir(pb, phase, tau)
        assert kA == kB, (kA, kB)
        mA = json.loads((dA / "meta" / f"{kA}.json").read_text())
        mB = json.loads((dB / "meta" / f"{kB}.json").read_text())
        assert mA["job"]["local"] == mB["job"]["local"] and mA["T"] == mB["T"]
        assert mA["detected_taus"] == mB["detected_taus"] and mA["true_taus"] == mB["true_taus"]
        names = [h["name"] for h in mB["heads"] if h.get("tf_kappa") == kap]
        assert all("tf_kappa" not in h for h in mA["heads"]) and all("tf_kappa" in h for h in mB["heads"])
        pairs = [(re.sub(rf":{tag}(?=:M1$|$)", "", n), n) for n in names]
        assert len(pairs) == 5 and {a for a, _ in pairs} <= {h["name"] for h in mA["heads"]}, pairs
        only, n = set(), 0
        for sub, key in (("raw", "method"), ("retr", "head"), ("labels", "head"), ("pfdiag", "head")):
            A, B = _read(dA, sub, kA), _read(dB, sub, kB)
            if not len(A) or key not in A.columns:
                continue
            for a, b in pairs + ([(mA["job"]["local"], mB["job"]["local"])] if sub == "raw" else []):
                x, y = A[A[key] == a].reset_index(drop=True), B[B[key] == b].reset_index(drop=True)
                assert len(x) == len(y), (pb, sub, a, len(x), len(y))
                if len(x):
                    assert _same_filled(x, y, only), (pb, sub, a)
                    n += 1
        sA, sB = _smooth(_read(dA, "pfdiag", kA), None), _smooth(_read(dB, "pfdiag", kB), kap)
        assert len(sA) and _same_filled(sA.reset_index(drop=True), sB.reset_index(drop=True), only), pb
        assert all(c.startswith("o_") or c in ORACLE_ONLY for c in only), sorted(only)
        out[pb] = dict(tables=n, oracle_columns_left_out=len(only), detected=len(mB["detected_taus"]))
    return out


# ---------------------------------------------------------------------------------------------------- 6. S6, quarters
def test_s6_and_quarters():
    from calib.recall.multiregime import MRConfig, make_stream
    from calib.recall.theta_fuse_pf import coverage_alpha, quarters
    import calib.run_recall_multiregime as R
    tuned = json.loads(Path(R.P41A_TUNED).read_text())
    n = {}
    for prof in ("p41aS6", "p42H", "p42P"):
        for j in R.build_jobs(prof, tuned):
            if j["tau_source"] != "oracle":
                continue
            st = make_stream(j["seed"], MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=j["phase"], design=j["design"],
                                                 n_segments=j["n_segments"], drift=float(j.get("drift", 0.0)), lam=1.0,
                                                 **({"batch_size": int(j["sbs"])} if j.get("sbs") else {}),
                                                 **({"partial_share": float(j["partial_share"])} if j.get("partial_share") is not None else {})))
            q = np.array([quarters(b["x"]) for b in st.batches])
            if prof == "p41aS6":
                assert (q == 4).all(), (prof, j["seed"])
            else:
                assert set(q) <= {2, 4} and (q == 2).any(), (prof, j["seed"])
                if prof == "p42P":
                    assert (q == 2).all(), j["seed"]
                for b in st.batches[:50]:
                    for k in (0.0, 2.0, 4.0, 8.0, INF):
                        want = 1.0 if quarters(b["x"]) == 4 else 0.5 ** k
                        assert coverage_alpha(b["x"], k) == want
            n[prof] = n.get(prof, 0) + len(q)
    # S6: the tempered heads are the head without the gate in every column
    S = _pass("S6", _heads([0.0, 4.0, INF], types=("tfp", "tfp:M1", "loc")), design="S")
    for t in ("tfp", "tfp:M1", "loc"):
        for k in ("k4", "kinf"):
            assert not _same_head(S, f"{t}@{k}", S, f"{t}@k0", grid=False), (t, k, _same_head(S, f"{t}@{k}", S, f"{t}@k0", grid=False))
    s0 = _smooth(S[3], 0.0)
    for k in (4.0, INF):
        assert len(s0) and _same(_smooth(S[3], k), s0, [c for c in _cols(S[3]) if c not in GRID]), k
    n["S6_pass_recall_rows"] = int((_rows_of(S[0], "method", "tfp@k0").recall_on == 1).sum())
    return n


# ---------------------------------------------------------------------------------------------------- 7. runner
def test_runner():
    import calib.run_recall_multiregime as R
    from calib.recall import driver as D
    from calib.recall.theta_fuse_pf import quarters
    seen = []
    orig = D.run_pass

    def rp(st, pc, heads, seed, verbose=False):
        pc.max_batches, pc.num_particles = 40, 64
        seen.append([quarters(b["x"]) for b in st.batches])
        return orig(st, pc, heads, seed, verbose)
    with tempfile.TemporaryDirectory() as tmp:
        tun = Path(tmp) / "tuned.json"
        tun.write_text(json.dumps(TUNED))
        D.run_pass = rp
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                for _ in range(2):
                    assert R.main(["--profile", "p42Pk", "--seeds", "10", "--limit", "1", "--workers", "1", "--out_dir",
                                   tmp + "/P", "--tuned", str(tun)]) == 0
        finally:
            D.run_pass = orig
        txt = buf.getvalue()
        man = json.loads((Path(tmp) / "P" / "profile.json").read_text())
        key = man["job_keys"][0]
        assert len(man["job_keys"]) == 1 and "_ps1_" in key and key.startswith("s10_") and key.endswith("-Gk4"), key
        assert f"skip {key}" in txt and len(man["launches"]) == 2, txt
        assert len(seen) == 1 and all(q == 2 for q in seen[0])
        m = json.loads((Path(tmp) / "P" / "meta" / f"{key}.json").read_text())
        tau = m["job"]["tau_source"]
        loc = R.PS_LOCAL[tau] + "-Gk4"
        assert m["job"]["version"] == "v4.2 full" and m["job"]["partial_share"] == 1.0 and m["T"] == 40
        assert m["job"]["local"] == loc and key.endswith(loc)
        H = R.heads_for("p42Pk", tau, TUNED, loc)
        assert m["heads"] == json.loads(json.dumps([asdict(h) for h in H]))
        assert all(h["name"].startswith(R._sr_name(tau) + "-Gk4:") for h in m["heads"])
        assert sorted({h["tf_kappa"] for h in m["heads"]}) == [0.0, 2.0, 4.0, 8.0, INF]
        raw = pd.read_csv(Path(tmp) / "P" / "raw" / f"{key}.csv.gz")
        assert set(raw.method) == {loc} | {h.name for h in H}
        assert (raw.groupby("method").t.nunique() == 39).all()
        fus = m["timing_tf"]["particle_fuser"]
        assert sorted(fus) == sorted(str((0.05, 0.02, 64, 0, k)) for k in (0.0, 2.0, 4.0, 8.0, INF)), sorted(fus)
    return dict(key=key)


# ---------------------------------------------------------------------------------------------------- 8. summary
CEFF = {"k0": 0.03, "k4": 0.0, "kinf": 0.01}         # theta_err and rmse_f added on every row by the cell's local learner
GEFF = {"k0": 0.02, "k2": 0.006, "k4": 0.0, "k8": 0.0, "kinf": 0.01}       # added on recall rows, by the head's gate
TEFF = {"ref": 0.0, "ref:M1": 0.004, "flat": 0.03, "hall": 0.02, "loc": 0.05}
TRUE = [10, 20, 30, 45]                              # true change points (45 >= T: not counted)
DETECT = {"k0": [10, 21, 25, 30], "k4": [11, 20, 33], "kinf": [10, 20, 30]}     # detected (wcusum and bocpd)
LSFX = {"k0": "", "k4": "-Gk4", "kinf": "-Gate"}
PCELL = {"k0": "", "k4": "k", "kinf": "g"}


def _write_cell(d: Path, seeds, gate="k0", ps=None, version="v4.2 full", T=40, taus=("oracle", "wcusum", "bocpd"),
                drop=None, sfac=None, jit=True, jobkw=None):
    """A synthetic v4.2 full folder of the cell p42<H|P><gate> (the profile's jobs of phase reset, with the fields jobkw;
    its heads and local learner; theta_err and rmse_f with known effects: CEFF of the cell's local learner on every row of
    every method, TEFF + GEFF of the head on its recall rows, times a seed factor (jit) and a stream factor sfac[tau];
    drop = (key, label): that head left out of that job)."""
    import calib.run_recall_multiregime as R
    from calib.recall.summarize_v42 import head_label, split
    d.mkdir(parents=True)
    prof = "p42" + ("P" if ps else "H") + PCELL[gate]
    keys = []
    for seed in seeds:
        for tau in taus:
            local = R.PS_LOCAL[tau] + LSFX[gate]
            H = R.heads_for(prof, tau, TUNED, local)
            lab = {h.name: head_label(asdict(h)) for h in H}
            key = f"s{seed}_reset_H_{tau}" + ("_ps1" if ps else "") + LSFX[gate]
            keys.append(key)
            g = np.random.default_rng(seed * 10 + len(tau))
            t = np.arange(1, T + 1)
            seg = (t >= 20).astype(int)
            n_true = np.where(seg == 0, t, t - 19)
            th = 1.0 + 0.01 * t
            base_err = 0.1 + 0.02 * g.standard_normal(T)
            base_rm = 0.5 + 0.02 * g.standard_normal(T)
            jt = 1.0 + 0.1 * (seed % 3) if jit else 1.0
            sf = 1.0 if sfac is None else sfac[tau]
            rows, Hk = [], [h for h in H if not (drop and drop[0] == key and lab[h.name] == drop[1])]
            for m in [local] + [h.name for h in Hk]:
                L = lab.get(m) or "PS"
                typ, hg = split(L)
                rec = np.zeros(T) if L == "PS" else ((seg == 1) & (n_true >= 2)).astype(float)
                if typ == "loc":
                    rec = np.ones(T)
                eff = (rec * (0.0 if L == "PS" else (TEFF[typ] + GEFF[hg]) * jt) + CEFF[gate]) * sf
                e_th, e_rm = base_err + eff, base_rm + eff
                filt = np.r_[np.nan, th[:-1]] + e_th
                for i in range(T):
                    rows.append(dict(method=m, t=t[i], seg=seg[i], n_true=n_true[i], revisit=seg[i], theta_star=th[i],
                                     theta_filt=filt[i], theta_hat=filt[i], rmse_f=e_rm[i], ls_joint=-e_rm[i], cov90=0.9,
                                     recall_on=rec[i], th_lo90=filt[i] - 0.1, th_hi90=filt[i] + 0.1,
                                     dmin_prev=0.0 if seg[i] else np.nan, pi_rec=np.nan, pi_rec_filt=np.nan, local=local,
                                     seed=seed, tau_source=tau))
            for sub in ("raw", "retr", "meta"):
                (d / sub).mkdir(exist_ok=True)
            pd.DataFrame(rows).to_csv(d / "raw" / f"{key}.csv.gz", index=False)
            q = []
            for h in Hk:
                if lab[h.name].split("@")[0].endswith(":M1"):
                    continue
                for i in range(T):
                    if seg[i] == 1 and n_true[i] <= 6:
                        q.append(dict(head=h.name, t=t[i], n=n_true[i], n_ent=5, Qsize=2, n_sel=2, revisit=1, tf_err=0.1))
            pd.DataFrame(q).to_csv(d / "retr" / f"{key}.csv.gz", index=False)
            fus = {str((0.05, 0.02, 1024, 0, k)): 10.0 + k if np.isfinite(k) else 9.0 for k in (0.0, 2.0, 4.0, 8.0, INF)}
            job = [j for j in R.build_jobs(prof, TUNED, [seed]) if j["phase"] == "reset" and j["tau_source"] == tau]
            assert len(job) == 1 and job[0]["local"] == local and job[0].get("partial_share") == ps, job
            job = dict(job[0], version=version, **(jobkw or {}))
            det =[x for x in TRUE if x < T + 1] if tau == "oracle" else DETECT[gate]
            (d / "meta" / f"{key}.json").write_text(json.dumps(dict(
                job=job, heads=[asdict(h) for h in Hk], wall=100.0, T=T + 1, timing=dict(local=5.0),
                timing_heads={h.name: [1.0, 0.5] for h in Hk}, timing_tf=dict(particle_fuser=fus), true_taus=TRUE,
                detected_taus=det), default=str))
    (d / "profile.json").write_text(json.dumps(dict(profile=prof, job_keys=keys, launches=[])))
    return keys


def _md_ok(folder: Path):
    for f in ("method.md", "levels.md", "differences.md", "answers.md", "gate.md", "checks.md", "runtime.md"):
        for block in (folder / f).read_text(encoding="utf-8").split("\n\n"):
            L = [x for x in block.split("\n") if x.startswith("|")]
            if L:
                n = {len(x.replace("\\|", "")) - len(x.replace("\\|", "").replace("|", "")) for x in L}
                assert len(n) == 1, (f, L[:3])


SEED_COLS = {"seeds": str, "seeds_missing": str}         # text columns of the summary CSV files


def _edit_raw(f: Path, fn):
    """Change the raw file f in place: fn(DataFrame)."""
    df = pd.read_csv(f)
    fn(df)
    df.to_csv(f, index=False)


def _hname(prof, tau, lab, sfx=""):
    """The name of the head with label lab of profile prof, tau source tau (local learner suffix sfx)."""
    import calib.run_recall_multiregime as R
    from calib.recall.summarize_v42 import head_label
    return [h.name for h in R.heads_for(prof, tau, TUNED, R.PS_LOCAL[tau] + sfx) if head_label(asdict(h)) == lab][0]


def test_summary():
    from calib.recall import summarize_v42 as SV
    from calib.recall import multiregime as MR
    import calib.run_recall_multiregime as R
    labs = sorted(SV.head_label(asdict(h)) for h in R.heads_for("p42H", "oracle", TUNED, LOC))
    want = [f"{t}@{g}" for t in ("ref", "ref:M1", "flat", "hall", "loc") for g in ("k0", "k4", "kinf")] + \
        [f"{t}@{g}" for t in ("ref", "ref:M1") for g in ("k2", "k8")]
    assert labs == sorted(want), labs
    for prof, sfx in (("p42Hg", R.GATE), ("p42Pk", "-Gk4")):
        assert sorted(SV.head_label(asdict(h)) for h in R.heads_for(prof, "bocpd", TUNED, R.PS_LOCAL["bocpd"] + sfx)) == labs
    assert all(SV.head_label(asdict(h)) is None for h in R.heads_for("p41aHn", "oracle", TUNED, LOC))
    assert [SV.local_gate(LOC + s) for s in ("", R.GATE, "-Gk4", "-Gk0.5", "-Gkinf")] == ["k0", "kinf", "k4", "k0.5", "kinf"]
    _refused(SV.local_gate, LOC + "-Gk04", word="malformed")
    assert SV.detection(dict(T=41, true_taus=TRUE, detected_taus=DETECT["k4"])) == dict(n_detected=3.0, det_within2=2 / 3,
                                                                                        false_alarm=1 / 3)
    d0 = SV.detection(dict(T=41, true_taus=TRUE, detected_taus=[]))
    assert d0["n_detected"] == 0 and d0["det_within2"] == 0 and math.isnan(d0["false_alarm"])
    d1 = SV.detection(dict(T=5, true_taus=TRUE, detected_taus=[3]))
    assert math.isnan(d1["det_within2"]) and d1["false_alarm"] == 1.0
    # stream_config = the configuration run_job builds (captured at make_stream; p42H, p42P and a job with lam)
    class _Stop(BaseException):
        pass
    seen, orig = [], MR.make_stream

    def ms(seed, cfg):
        seen.append(dict(seed=int(seed), **json.loads(json.dumps(asdict(cfg), default=str))))
        raise _Stop
    J = [R.build_jobs("p42H", TUNED, [10])[0], R.build_jobs("p42P", TUNED, [11])[1],
         dict(R.build_jobs("p42Hk", TUNED, [12])[2], lam=0.25)]
    MR.make_stream = ms
    try:
        for j in J:
            with tempfile.TemporaryDirectory() as tmp:
                try:
                    R.run_job(j, tmp, TUNED)
                except _Stop:
                    pass
    finally:
        MR.make_stream = orig
    assert len(seen) == 3 and [SV.stream_config(j) for j in J] == seen, seen
    assert seen[0]["lam"] == 1.0 and seen[0]["partial_share"] is None and seen[1]["partial_share"] == 1.0 and seen[2]["lam"] == 0.25
    # the jobs of the six profiles: within a cell the same settings but seed, phase and tau source; per family the same
    # stream settings and other job fields in every cell
    fam = {}
    for prof, cell in R.P42_PROFILES.items():
        F = {}
        for j in R.build_jobs(prof, TUNED):
            f = SV.stream_facts(dict(job=j, T=None, true_taus=None, stream=None))
            F[(j["seed"], j["phase"], j["tau_source"])] = f
            fam.setdefault(cell[0], {}).setdefault((j["seed"], j["phase"], j["tau_source"]), []).append(f)
        c = [dict(stream={k: v for k, v in f["stream"].items() if k not in ("seed", "phase_mode")},
                  job={k: v for k, v in f["job"].items() if k not in ("seed", "phase", "tau_source")}) for f in F.values()]
        assert len(c) == 18 and all(SV.facts_diff(c[0], x) == [] for x in c[1:]), prof
    for fm, S in fam.items():
        assert len(S) == 18 and all(len(x) == 3 and all(SV.facts_diff(x[0], y) == [] for y in x[1:]) for x in S.values()), fm
    assert SV.facts_diff(*[SV.stream_facts(dict(job=j, T=None, true_taus=None, stream=None)) for j in
                           (R.build_jobs("p42H", TUNED, [10])[0], dict(R.build_jobs("p42Hk", TUNED, [10])[0], lam=0.0))]) == \
        ["job.lam (\"<absent>\" against 0.0)", "stream.lam (1.0 against 0.0)"]
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for fm, ps in (("H", None), ("P", 1.0)):
            for gate in ("k0", "k4", "kinf"):
                _write_cell(tmp / f"{fm}{PCELL[gate]}", (10, 11), gate=gate, ps=ps)
        run = lambda cells, o, *x: SV.main(["--cells", *cells, "--out", str(tmp / o), "--workers", "1", *x])
        with contextlib.redirect_stdout(io.StringIO()):
            run([f"{c}={tmp / c}" for c in ("H", "Hg", "Hk", "P", "Pg", "Pk")], "out")
        o = tmp / "out"
        _md_ok(o)
        A = pd.read_csv(o / "v42_tables.csv", dtype=SEED_COLS).fillna({"note": "", "seeds_missing": "", "seeds": ""})
        Ans = pd.read_csv(o / "answers.csv", dtype=SEED_COLS).fillna({"note": "", "seeds_missing": ""})
        # no line pools two cells or the two families
        assert set(A.cell) == {"H", "Hg", "Hk", "P", "Pg", "Pk", "H: method level", "P: method level"}, set(A.cell)
        assert (A.family == A.cell.str[0]).all() and set(Ans.family) == {"H", "P"}
        assert not Ans.cells.str.contains("pooled").any() and not A.cell.str.contains("pooled").any()

        def get(section, fm, pair, met, sub):
            x = Ans[(Ans.section == section) & (Ans.family == fm) & (Ans.pair == pair) & (Ans.metric == met) & (Ans.subset == sub)]
            assert len(x) == 1, (section, fm, pair, met, sub, len(x))
            return x.iloc[0]
        # method level: each method from the cell whose local learner has its gate (the cell's effect included)
        r = get("method level", "H", "ref@k4 - ref@kinf", "theta_err", "rev3")
        assert r.cells == "Hk vs Hg" and r.call == "ref@k4 better" and r.n_seeds == 2 and r.note == "", r
        assert abs(r["mean"] - (-0.01 * 1.15 - 0.01)) < 1e-12, r
        assert (r.n_rows, r.n_rows_dropped, r.n_unmatched, r.n_streams, r.n_streams_dropped) == (18, 0, 0, 6, 0), r
        r = get("method level", "H", "ref@k4 - ref@k0", "theta_err", "all")
        assert r.cells == "Hk vs H" and r.call == "ref@k4 better"
        assert (r.n_rows, r.n_rows_dropped, r.n_unmatched) == (234, 6, 0), r       # the first batch: no theta_err
        r = get("method level", "H", "PS@k4 - PS@kinf", "theta_err", "all")
        assert abs(r["mean"] + 0.01) < 1e-12 and r.call == "PS@k4 better", r
        assert get("method level", "H", "ref:M1@kinf - ref:M1@k0", "rmse_f", "all").call == "ref:M1@kinf better"
        for g in ("k0", "k4", "kinf"):
            for x in ("loc", "flat", "hall"):
                r = get("method level", "H", f"ref@{g} - {x}@{g}", "theta_err", "rev3")
                assert r.call == f"ref@{g} better" and abs(r["mean"] + TEFF[x] * 1.15) < 1e-12, (g, x, r)
        r = get("method level", "P", "ref@k4 - ref@kinf", "theta_err", "rev3")
        assert r.note == "ref@kinf: prior-only floor" and abs(r["mean"] - (-0.01 * 1.15 - 0.01)) < 1e-12, r
        assert get("method level", "P", "ref@k4 - ref@k0", "theta_err", "rev3").note == ""
        r = get("method level", "H", "ref@k4 - ref@kinf", "cov90", "all")
        assert r.call.startswith("nominal 0.9: ref@k4 ") and r["mean"] == 0
        # fuser gate only: within the cell (the cell's effect cancels), labelled with the cell's local gate
        r = get("fuser gate only (local learner: k4)", "H", "ref@k4 - ref@kinf", "theta_err", "rev3")
        assert r.cells == "Hk" and abs(r["mean"] + 0.0115) < 1e-12 and r.note == "", r
        for c, g in (("H", "k0"), ("Hg", "kinf"), ("P", "k0"), ("Pk", "k4")):
            x = Ans[(Ans.section == f"fuser gate only (local learner: {g})") & (Ans.cells == c) &
                    (Ans.pair == "ref@k4 - ref@kinf") & (Ans.metric == "theta_err") & (Ans.subset == "rev3")]
            assert len(x) == 1 and x.iloc[0].family == c[0] and abs(x.iloc[0]["mean"] + 0.0115) < 1e-12, (c, x)
        assert get("fuser gate only (local learner: k4)", "H", "ref@k4 - ref@kinf", "rmse_f", "all").note == "not method-level"
        assert get("fuser gate only (local learner: k4)", "H", "ref:M1@k4 - ref:M1@kinf", "theta_err", "all").note == "not method-level"
        assert get("fuser gate only (local learner: k0)", "H", "ref@k8 - ref@k4", "theta_err", "all").call == "identical (0 in every seed)"
        # prior-only notes (family P): cells P and Pk the fuser's kinf, cell Pg the local learner (and both for its kinf heads)
        F_, U_, L_ = SV.NOTE_FLOOR, SV.NOTE_FUSER, SV.NOTE_LOCAL

        def note(cell, name, met="theta_err", sub="all", tau="all"):
            x = A[(A.cell == cell) & (A.name == name) & (A.metric == met) & (A.subset == sub) & (A.tau == tau)]
            assert len(x) == 1, (cell, name, met, sub, tau, len(x))
            return x.iloc[0].note
        assert (A[A.family == "H"].note == "").all() and (A[A.cell == "P"].name.map(lambda n: "kinf" in n) ==
                                                         (A[A.cell == "P"].note != "")).all()
        for c in ("P", "Pk"):
            assert note(c, "ref@kinf") == note(c, "loc@kinf") == note(c, "ref:M1@kinf") == U_, c
            assert note(c, "ref@k4") == note(c, "PS") == note(c, "PS", "false_alarm", "all", "bocpd") == "", c
            assert note(c, "ref@k4 - ref@kinf") == f"ref@kinf: {U_}" and note(c, "ref@k4 - ref@k0") == "", c
        assert note("Pg", "ref@kinf") == note("Pg", "ref:M1@kinf") == note("Pg", "hall@kinf") == F_
        assert note("Pg", "ref@k4") == note("Pg", "flat@k0") == note("Pg", "PS") == L_
        assert note("Pg", "PS", "false_alarm", "all", "bocpd") == L_
        assert note("Pg", "ref@k4 - ref@kinf") == f"ref@k4: {L_}; ref@kinf: {F_}"
        PM = "P: method level"
        assert note(PM, "ref@kinf") == note(PM, "hall@kinf") == note(PM, "ref:M1@kinf") == F_ and note(PM, "PS@kinf") == L_
        assert note(PM, "ref@k4") == note(PM, "PS@k4") == note(PM, "ref@k0") == note(PM, "loc@k0") == ""
        assert note(PM, "ref@k4 - ref@kinf") == f"ref@kinf: {F_}" and note(PM, "ref@k4 - ref@k0") == ""
        assert note(PM, "PS@k4 - PS@kinf", "n_detected", "all", "wcusum") == f"PS@kinf: {L_}"
        assert note(PM, "PS@kinf", "det_within2", "all", "bocpd") == L_
        r = get("fuser gate only (local learner: kinf)", "P", "ref@k4 - ref@kinf", "rmse_f", "all")
        assert r.note == f"not method-level; ref@k4: {L_}; ref@kinf: {F_}", r
        r = get("fuser gate only (local learner: k4)", "P", "ref@k4 - ref@kinf", "rmse_f", "all")
        assert r.note == f"not method-level; ref@kinf: {U_}", r
        assert get("fuser gate only (local learner: k0)", "P", "ref@k4 - ref@k0", "theta_err", "rev3").note == ""
        assert get("method level", "P", "PS@kinf - PS@k0", "theta_err", "all").note == f"PS@kinf: {L_}"
        # detection of the local learners: per cell and method level (true change points before T)
        def tab(cell, name, met, tau, sub="all"):
            x = A[(A.cell == cell) & (A.name == name) & (A.metric == met) & (A.tau == tau) & (A.subset == sub)]
            assert len(x) == 1, (cell, name, met, tau, len(x))
            return x.iloc[0]
        for tau in ("wcusum", "bocpd"):
            assert tab("Hk", "PS", "det_within2", tau)["mean"] == 2 / 3 and tab("H", "PS", "false_alarm", tau)["mean"] == 0.25
            assert tab("H: method level", "PS@k4 - PS@k0", "n_detected", tau)["mean"] == -1
            assert abs(tab("P: method level", "PS@k4 - PS@k0", "det_within2", tau)["mean"] + 1 / 3) < 1e-12
            assert abs(tab("H: method level", "PS@k4 - PS@k0", "false_alarm", tau)["mean"] - (1 / 3 - 0.25)) < 1e-12
            assert tab("H: method level", "PS@kinf", "n_detected", tau)["mean"] == 3
        assert tab("Hg", "PS", "det_within2", "oracle")["mean"] == 1.0
        # rows, streams and seeds of a line (the first batch of a stream has no theta_err; rev3: batches 21-23)
        x = tab("H", "ref@k4", "theta_err", "all", "all")
        assert (x.n_rows, x.n_rows_dropped, x.n_unmatched, x.n_streams, x.n_streams_dropped, x.n_seeds) == (234, 6, 0, 6, 0, 2)
        assert x.seeds == "10,11" and x.seeds_missing == "" and x.dropped == "rows 6, streams 0", x
        x = tab("H", "ref@k4", "theta_err", "all", "rev3")
        assert (x.n_rows, x.n_rows_dropped, x.n_streams) == (18, 0, 6) and (A.seeds_missing[A.n_seeds > 0] == "").all()
        # checks, markdown
        C = pd.read_csv(o / "checks.csv")
        assert len(C) and (C.max_abs == 0).all()
        assert set(C.check) == {"recall on the same rows at every gate setting", "the same search steps at every gate setting",
                                "the same data stream in every cell of the family (settings and truth; checked before the tables)"}
        mm = (o / "method.md").read_text(encoding="utf-8")
        assert "### Family H: k0 = cell H, k4 = cell Hk, kinf = cell Hg" in mm and "### Family P: k0 = cell P" in mm
        assert "| head | k0 | k4 | kinf | n seeds | rows dropped (unmatched) | streams dropped |" in mm
        assert "[prior-only floor]" in mm and "[local learner prior-only]" in mm and "[fuser prior-only]" not in mm
        assert "no common random numbers" in mm and "| PS@k4 - PS@k0 | det_within2 |" in mm
        assert "Checked before the tables" in mm and "stream(s) compared across cells" in mm
        gm = (o / "gate.md").read_text(encoding="utf-8")
        assert "### Hk (fuser gate only, local learner: k4): theta_err, subset rev3" in gm
        assert "### Pg (fuser gate only, local learner: kinf): rmse_f, subset all (not method-level)" in gm
        assert "| head | k0 | k2 | k4 | k8 | kinf | n seeds | rows dropped (unmatched) | streams dropped |" in gm
        assert "[prior-only floor]" in gm and "[fuser prior-only]" in gm and "[local learner prior-only]" in gm
        assert "| PS (local learner k4) |  |  | " in gm and "| ref:M1 (not method-level) |" in gm
        rt = (o / "runtime.md").read_text(encoding="utf-8")
        assert "fuser k0 | fuser k2 | fuser k4 | fuser k8 | fuser kinf" in rt and "| 10.0 | 12.0 | 14.0 | 18.0 | 9.0 |" in rt, rt
        lv = (o / "levels.md").read_text(encoding="utf-8")
        assert "partial_share 1.0" in lv and "partial_share design H" in lv and "+0.900 [+0.900, +0.900] [prior-only floor]" in lv
        assert "+0.900 [+0.900, +0.900] [fuser prior-only]" in lv
        df = (o / "differences.md").read_text(encoding="utf-8")
        assert "### rmse_f, subset all, tau source all (not method-level)" in df and "| ref:M1@k4 - ref:M1@kinf (not method-level) |" in df
        am = (o / "answers.md").read_text(encoding="utf-8")
        assert f"PS@kinf: {L_}" in am and "| ref@k4 - ref@kinf | theta_err | rev3 |" in am
        out["answers"] = int(len(Ans))
        # seed-weighted pooling: the streams of one seed have different effects, every seed the same mean
        for c, gate in (("H", "k0"), ("Hk", "k4")):
            _write_cell(tmp / f"pool{c}", (10, 11, 12), gate=gate, sfac={"oracle": 0.5, "wcusum": 1.5, "bocpd": 1.0}, jit=False)
        with contextlib.redirect_stdout(io.StringIO()):
            run([f"H={tmp / 'poolH'}", f"Hk={tmp / 'poolHk'}"], "pool")
        A2 = pd.read_csv(tmp / "pool" / "v42_tables.csv")
        for cell, eff in (("H: method level", -0.05), ("Hk", -0.02)):
            x = A2[(A2.cell == cell) & (A2.kind == "diff") & (A2.name == "ref@k4 - ref@k0") & (A2.metric == "theta_err") &
                   (A2.subset == "rev3")].set_index("tau")
            assert abs(x.loc["all", "mean"] - eff) < 1e-12 and x.loc["all", "hi"] - x.loc["all", "lo"] < 1e-12, x
            assert x.loc["all", "n_seeds"] == 3 and x.loc["all", "n_streams"] == 9
            for tau, f in (("oracle", 0.5), ("wcusum", 1.5), ("bocpd", 1.0)):
                assert abs(x.loc[tau, "mean"] - eff * f) < 1e-12 and x.loc[tau, "hi"] - x.loc[tau, "lo"] < 1e-12, (cell, tau)
        # one seed: means only
        _write_cell(tmp / "H1", (10,))
        with contextlib.redirect_stdout(io.StringIO()):
            run([f"H={tmp / 'H1'}"], "one")
        _md_ok(tmp / "one")
        assert "(1 seed, no interval)" in (tmp / "one" / "levels.md").read_text(encoding="utf-8")
        A1 = pd.read_csv(tmp / "one" / "answers.csv")
        assert set(A1.call[~A1.metric.isin(SV.COVER)]) <= {"1 seed, no interval", "identical (0 in every seed)"}
        assert "no method-level lines" in (tmp / "one" / "method.md").read_text(encoding="utf-8")
        out.update(_summary_rows(tmp, run))
        out.update(_summary_refusals(tmp, run))
    return out


def _summary_rows(tmp: Path, run) -> dict:
    """Unmatched rows, missing seeds and undefined detection metrics, every count by hand: cells U (local k0) and Uk
    (local k4), seeds 10 and 11, 40 batches.  U, stream s10 oracle: rmse_f of ref@k4 nan at batches 25-27 and of ref@kinf
    inf at batch 30; Uk, s10 oracle: rmse_f of ref@k4 nan at batches 22-23; U, seed 11: rmse_f of hall@k0 nan everywhere;
    U, s10 wcusum: no detection (false_alarm undefined)."""
    _write_cell(tmp / "U", (10, 11))
    _write_cell(tmp / "Uk", (10, 11), gate="k4")
    r4, ri = _hname("p42H", "oracle", "ref@k4"), _hname("p42H", "oracle", "ref@kinf")
    r4k = _hname("p42Hk", "oracle", "ref@k4", "-Gk4")

    def u(df):
        df.loc[(df.method == r4) & df.t.isin([25, 26, 27]), "rmse_f"] = np.nan
        df.loc[(df.method == ri) & (df.t == 30), "rmse_f"] = INF
    _edit_raw(tmp / "U" / "raw" / "s10_reset_H_oracle.csv.gz", u)
    _edit_raw(tmp / "Uk" / "raw" / "s10_reset_H_oracle-Gk4.csv.gz",
              lambda df: df.__setitem__("rmse_f", df.rmse_f.where(~((df.method == r4k) & df.t.isin([22, 23])))))
    for tau in ("oracle", "wcusum", "bocpd"):
        hn = _hname("p42H", tau, "hall@k0")
        _edit_raw(tmp / "U" / "raw" / f"s11_reset_H_{tau}.csv.gz",
                  lambda df: df.__setitem__("rmse_f", df.rmse_f.where(df.method != hn)))
    mf = tmp / "U" / "meta" / "s10_reset_H_wcusum.json"
    m = json.loads(mf.read_text())
    mf.write_text(json.dumps(dict(m, detected_taus=[])))
    with contextlib.redirect_stdout(io.StringIO()):
        run([f"U={tmp / 'U'}", f"Uk={tmp / 'Uk'}"], "rows")
    o = tmp / "rows"
    _md_ok(o)
    A = pd.read_csv(o / "v42_tables.csv", dtype=SEED_COLS).fillna({"note": "", "seeds_missing": "", "seeds": ""})

    def line(cell, kind, name, met, tau, sub="all"):
        x = A[(A.cell == cell) & (A.kind == kind) & (A.name == name) & (A.metric == met) & (A.tau == tau) & (A.subset == sub)]
        assert len(x) == 1, (cell, name, met, tau, len(x))
        return x.iloc[0]

    def counts(x):
        return (int(x.n_rows), int(x.n_rows_dropped), int(x.n_unmatched), int(x.n_streams), int(x.n_streams_dropped),
                int(x.n_seeds), x.seeds, x.seeds_missing)
    # within U: ref@k4 - ref@kinf on the batches where both are finite (36 in s10: 3 nan, 1 inf, unmatched)
    x = line("U", "diff", "ref@k4 - ref@kinf", "rmse_f", "oracle")
    assert counts(x) == (76, 4, 4, 2, 0, 2, "10,11", ""), counts(x)
    assert abs(x["mean"] - (16 * -0.011 / 36 + 20 * -0.012 / 40) / 2) < 1e-12, x
    assert counts(line("U", "level", "ref@k4", "rmse_f", "oracle")) == (77, 3, 0, 2, 0, 2, "10,11", "")
    assert counts(line("U", "level", "ref@kinf", "rmse_f", "oracle")) == (79, 1, 0, 2, 0, 2, "10,11", "")
    assert np.isfinite(A["mean"][A.n_seeds > 0]).all()
    # method level: ref@k4 (cell Uk, nan at 22-23 in s10) - ref@k0 (cell U)
    x = line("H: method level", "diff", "ref@k4 - ref@k0", "rmse_f", "oracle")
    assert counts(x) == (78, 2, 2, 2, 0, 2, "10,11", ""), counts(x)
    assert abs(x["mean"] - (-(18 * 0.02 * 1.1 + 38 * 0.03) / 38 - (20 * 0.02 * 1.2 + 40 * 0.03) / 40) / 2) < 1e-12, x
    # a head without values for seed 11: its lines have one seed, flagged
    x = line("U", "level", "hall@k0", "rmse_f", "all")
    assert counts(x) == (120, 120, 0, 3, 3, 1, "10", "11"), counts(x)
    x = line("H: method level", "diff", "ref@k0 - hall@k0", "rmse_f", "all")
    assert counts(x) == (120, 120, 120, 3, 3, 1, "10", "11"), counts(x)
    Ans = pd.read_csv(o / "answers.csv", dtype=SEED_COLS).fillna({"note": "", "seeds_missing": ""})
    a = Ans[(Ans.section == "method level") & (Ans.pair == "ref@k0 - hall@k0") & (Ans.metric == "rmse_f") & (Ans.subset == "all")]
    assert len(a) == 1 and a.iloc[0].note == "SEEDS DIFFER (missing 11)" and a.iloc[0].call == "1 seed, no interval", a
    assert a.iloc[0].n_streams_dropped == 3 and a.iloc[0].seeds_missing == "11"
    mm = (o / "method.md").read_text(encoding="utf-8")
    blk = mm.split("#### Levels: rmse_f, subset all, tau sources pooled", 1)[1].split("####", 1)[0]
    hall = [l for l in blk.split("\n") if l.startswith("| hall |")]
    assert len(hall) == 1 and "!seeds (missing 11)" in hall[0] and hall[0].endswith("| 1, 2 | 120, 0 | 3, 0 |"), hall
    ck = (o / "checks.md").read_text(encoding="utf-8")
    assert "| H: method level | all | diff | ref@k0 - hall@k0 | rmse_f | all | 10 | 11 |" in ck
    # an undefined detection metric (no detection in U, s10 wcusum): the stream is dropped, unmatched at method level
    x = line("U", "level", "PS", "false_alarm", "wcusum")
    assert counts(x) == (1, 1, 0, 1, 1, 1, "11", "10") and x["mean"] == 0.25, counts(x)
    x = line("H: method level", "diff", "PS@k4 - PS@k0", "false_alarm", "wcusum")
    assert counts(x) == (1, 1, 1, 1, 1, 1, "11", "10") and abs(x["mean"] - (1 / 3 - 0.25)) < 1e-12, counts(x)
    x = line("H: method level", "diff", "PS@k4 - PS@k0", "n_detected", "wcusum")
    assert counts(x) == (2, 0, 0, 2, 0, 2, "10,11", "") and x["mean"] == 1.0, counts(x)
    assert "!seeds (missing 10)" in (o / "answers.md").read_text(encoding="utf-8")
    flagged = A[(A.seeds_missing != "") & (A.n_seeds > 0)]
    return dict(rows_flagged=int(len(flagged)), rows_unmatched=int((A.n_unmatched > 0).sum()))


def _summary_refusals(tmp: Path, run) -> dict:
    """Checks before any table and the other refusals; --allow_incomplete."""
    import calib.run_recall_multiregime as R
    from calib.recall import summarize_v42 as SV
    # a gate check that is not 0 (recall on another row for ref@k4 in one stream): reported, the tables written
    _write_cell(tmp / "X", (10, 11))
    _write_cell(tmp / "Xk", (10, 11), gate="k4")
    nm = _hname("p42H", "oracle", "ref@k4")
    _edit_raw(tmp / "X" / "raw" / "s10_reset_H_oracle.csv.gz",
              lambda df: df.__setitem__("recall_on", df.recall_on.where(~((df.method == nm) & (df.t == 5)), 1.0)))
    with contextlib.redirect_stdout(io.StringIO()):
        run([f"X={tmp / 'X'}", f"Xk={tmp / 'Xk'}"], "chk")
    C = pd.read_csv(tmp / "chk" / "checks.csv")
    bad = C[C.max_abs > 0]
    assert len(bad) == 1 and list(bad.pair) == ["ref@k4 vs ref@k0"] and list(bad.key) == ["s10_reset_H_oracle"], bad
    assert "1 line(s) not 0" in (tmp / "chk" / "checks.md").read_text(encoding="utf-8")
    # stream settings of the cells of a family: refused before any file is written
    n = 0
    for kw, word in ((dict(lam=0.0), "stream.lam (1.0 against 0.0)"), (dict(K=12), "stream.K (10 against 12)"),
                     (dict(sigma_eps=0.3), "job.sigma_eps (0.2 against 0.3)"), (dict(n_segments=40), "stream.n_segments")):
        n += 1
        _write_cell(tmp / f"S{n}", (10,), gate="k4", jobkw=kw)
        e = _refused(run, [f"X={tmp / 'X'}", f"S{n}={tmp / f'S{n}'}"], f"rs{n}", word=word)
        assert "REFUSED, nothing written: 3 data stream(s)" in e and not (tmp / f"rs{n}").exists(), e
    # within a cell: one job with another lam
    _write_cell(tmp / "W", (10, 11))
    mf = tmp / "W" / "meta" / "s11_reset_H_bocpd.json"
    m = json.loads(mf.read_text())
    mf.write_text(json.dumps(dict(m, job=dict(m["job"], lam=0.0))))
    e = _refused(run, [f"W={tmp / 'W'}"], "rw", word="the jobs of a cell differ only in seed, phase and tau source")
    assert "stream.lam" in e and not (tmp / "rw").exists()
    # the truth: another theta_star in one stream of one cell (every method of the job), then for one method only
    pk = tmp / "Xk" / "raw" / "s11_reset_H_wcusum-Gk4.csv.gz"
    keep = pk.read_bytes()
    _edit_raw(pk, lambda df: df.__setitem__("theta_star", df.theta_star.where(df.t != 7, df.theta_star + 0.5)))
    e = _refused(run, [f"X={tmp / 'X'}", f"Xk={tmp / 'Xk'}"], "rt1", word="another truth")
    assert "REFUSED, nothing written" in e and "s11_reset_wcusum" in e and "first t = 7 (theta_star" in e, e
    assert not (tmp / "rt1").exists()
    pk.write_bytes(keep)
    _edit_raw(pk, lambda df: df.__setitem__("theta_star", df.theta_star.where(~((df.method == "PS-C-BRPC-F-Gk4") &
                                                                                 (df.t == 7)), 9.0)))
    e = _refused(run, [f"X={tmp / 'X'}", f"Xk={tmp / 'Xk'}"], "rt2", word="is not that of the local learner")
    assert not (tmp / "rt2").exists(), e
    pk.write_bytes(keep)
    # refusals and --allow_incomplete
    (tmp / "nofolder").mkdir()
    _refused(run, [f"N={tmp / 'nofolder'}"], "r0", word="no profile.json")
    _write_cell(tmp / "M", (10, 11))
    (tmp / "M" / "retr" / "s11_reset_H_wcusum.csv.gz").unlink()
    _refused(run, [f"M={tmp / 'M'}"], "r1", word="not finished")
    with contextlib.redirect_stdout(io.StringIO()):
        run([f"M={tmp / 'M'}"], "a1", "--allow_incomplete")
    assert "not finished" in (tmp / "a1" / "levels.md").read_text(encoding="utf-8")
    _write_cell(tmp / "V", (10,), version="v4.1a")
    _refused(run, [f"V={tmp / 'V'}"], "r2", word="version")
    _write_cell(tmp / "D", (10, 11), drop=("s11_reset_H_bocpd", "hall@k4"))
    _refused(run, [f"D={tmp / 'D'}"], "r3", word="heads missing")
    _write_cell(tmp / "Gp", (10, 11))
    nb = _hname("p42H", "bocpd", "ref@k4")
    _edit_raw(tmp / "Gp" / "raw" / "s10_reset_H_bocpd.csv.gz", lambda df: df.drop(df.index[(df.method == nb) & (df.t == 7)],
                                                                                   inplace=True))
    _refused(run, [f"Gp={tmp / 'Gp'}"], "r4", word="do not cover")
    with contextlib.redirect_stdout(io.StringIO()):
        run([f"Gp={tmp / 'Gp'}"], "a4", "--allow_incomplete")
    S = pd.read_csv(tmp / "a4" / "v42_streams.csv.gz")
    assert "s10_reset_H_bocpd" not in set(S.key) and "s11_reset_H_bocpd" in set(S.key)
    assert "left out of every table" in (tmp / "a4" / "levels.md").read_text(encoding="utf-8")
    _refused(run, [f"H={tmp / 'H'}", f"X={tmp / 'X'}"], "r5", word="the same local gate")
    _write_cell(tmp / "K1", (10,), gate="k4")
    _refused(run, [f"H={tmp / 'H'}", f"K1={tmp / 'K1'}"], "r6", word="not in every cell of the family")
    with contextlib.redirect_stdout(io.StringIO()):
        run([f"H={tmp / 'H'}", f"K1={tmp / 'K1'}"], "a6", "--allow_incomplete")
    A6 = pd.read_csv(tmp / "a6" / "v42_tables.csv")
    x = A6[(A6.kind == "diff") & (A6.metric == "theta_err") & (A6.subset == "all") & (A6.tau == "all")]
    assert set(x[x.cell == "H: method level"].n_seeds) == {1} and set(x[x.cell == "H"].n_seeds) == {2}
    assert "not in every cell of the family" in (tmp / "a6" / "method.md").read_text(encoding="utf-8")
    _write_cell(tmp / "Q", (10,), gate="k4")
    mf = tmp / "Q" / "meta" / "s10_reset_H_oracle-Gk4.json"
    m = json.loads(mf.read_text())
    mf.write_text(json.dumps(dict(m, job=dict(m["job"], local=m["job"]["local"] + ".0"))))
    _refused(run, [f"Q={tmp / 'Q'}"], "r7", word="malformed tempered gate suffix -Gk4.0")
    return dict(refusals=n + 12)


if __name__ == "__main__":
    import sys
    import time
    if sys.argv[1:] == ["--pin"]:                  # print the digests of section 2 under the code on the path
        print(json.dumps(pin_digests(), indent=1))
        sys.exit(0)
    for f in (test_options_and_runner, test_defaults_pinned, test_local_tempered_gate, test_kappa_equivalences,
              test_profile_identities, test_s6_and_quarters, test_runner, test_summary):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
