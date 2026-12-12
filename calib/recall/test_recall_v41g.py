"""Checks of the v4.1 stream options of calib/recall/multiregime.py (workdoc section "v4.1 stream options").

    python -m calib.recall.test_recall_v41g

1. existing streams unchanged: hashes of the generated streams (regimes, segments, every batch's inputs, outputs, truth,
   theta*, interval, phase, the distance matrix and the truth on the grid) and the particle stream numbers of twelve
   earlier configurations (designs S, S with batch 6, H, both phase modes, recurrence, lam, drift, min_sep, small K),
   pinned with the code before the options existed (numpy 2.4.6); the configuration text (repr) has no new field;
2. special values: partial_width = 0.5 and partial_share = 0.5 (design H), lam = 1, min_sep = 0.25, b0 range 5 / 9.5
   given explicitly reproduce the default streams bit for bit, with the same particle stream number;
3. input coverage: widths and start points of the partial batches, inputs inside the interval, quarters reached (the
   gate's rule: every partial batch misses a quarter for c <= 0.75), share of partial batches, every batch partial
   with partial_share = 1, common random numbers across the widths (batch sizes, full / partial pattern, noise draws),
   refused values;
4. no reusable history: every pair of regimes farther apart than d, no revisit, the stated feasible number of segments
   (10 with the base range on the test seeds), a RuntimeError naming the number placed when n_segments is too large,
   the wide-theta* variant spreads theta* wider; min_sep = 0.5 feasible on the test seeds, 0.75 refused;
5. discrepancy strength lam in 0, 0.25, 0.5, 1 with designs S and H: the same regimes, theta*, inputs and noise, the
   truth f_lam of the formula; partial-projection bias: theta*_I = theta* on I = [0, 1] (for lam = 1 bit for bit the
   arithmetic of theta_star), b_I = 0 for lam = 0, b_I grows with lam, no partial batch in design S;
6. stream_facts on known streams;
7. noise-free search distance at the segment starts (window_match) against a brute-force evaluation, and the example
   of a no_reuse stream whose regimes are separated while the true windows of its segment starts are not;
8. validation: partial options only with design "H", partial_width exactly one of 0.25, 0.5, 0.75, 1 (1e-14 refused),
   no_reuse a distance >= 0, finite b0 range, another b0 range together with drift refused (the default range with
   drift is the earlier stream bit for bit);
9. share of visited regimes with a visited neighbour within eps: query and neighbours restricted to visited regimes.
"""
from __future__ import annotations

import hashlib
import sys
import time
from types import SimpleNamespace

import numpy as np

# hash, particle stream number, number of batches; computed with the code before the v4.1 options (commit 67e6029)
PINNED = {
    "S_s10": ("0d7ea5208fde5c1f8173", 23737618, 1134),
    "S6_s11_random": ("c828a540a3bf0716d8f4", 632562764, 1113),
    "H_s12": ("198693ccaeaa99d87210", 1621240572, 1099),
    "H_s13_random": ("b1ca076a1a3ac17ee648", 2356394227, 1103),
    "S6r0_s14": ("9185e7b420bfcc414d88", 3391198627, 1031),
    "Hr25_s10": ("e2f2942d959bdc24db1c", 2996562483, 1134),
    "H_lam0.5_s11": ("5281f483ad9d54824eac", 160917578, 1113),
    "S6_lam0_s12": ("9223941d049bc5a8736d", 514188874, 1099),
    "H_drift2.5_s13": ("697af5d6c2018cdcb317", 2585666526, 1103),
    "H_s1000": ("df957ee2be41ddf887d9", 1764220610, 1133),
    "S_sep0.5_s0": ("6b3baf991f44ddf41477", 2701254609, 1081),
    "H_K6_n30_s3": ("1ac8900ed966287d2937", 1663799263, 415),
}
CASES = {
    "S_s10": (10, dict(design="S")),
    "S6_s11_random": (11, dict(design="S", batch_size=6, phase_mode="random")),
    "H_s12": (12, dict(design="H")),
    "H_s13_random": (13, dict(design="H", phase_mode="random")),
    "S6r0_s14": (14, dict(design="S", batch_size=6, recur=0.0)),
    "Hr25_s10": (10, dict(design="H", recur=0.25)),
    "H_lam0.5_s11": (11, dict(design="H", lam=0.5)),
    "S6_lam0_s12": (12, dict(design="S", batch_size=6, lam=0.0)),
    "H_drift2.5_s13": (13, dict(design="H", drift=2.5)),
    "H_s1000": (1000, dict(design="H")),
    "S_sep0.5_s0": (0, dict(design="S", min_sep=0.5)),
    "H_K6_n30_s3": (3, dict(design="H", K=6, n_segments=30, rho_s=0.5)),
}
PC = SimpleNamespace(local_method="PS-Oracle-BRPC-F", tau_source="oracle")
SEEDS = (10, 11, 12, 13, 14)
VISITED_SEED = 0       # design S, 4 segments: 4 of 10 regimes visited; visited-neighbour share 0 (neighbours among all: 0.75)


def stream_hash(st) -> str:
    h = hashlib.sha256()

    def put(a):
        a = np.ascontiguousarray(np.asarray(a, dtype=float))
        h.update(str(a.shape).encode())
        h.update(a.tobytes())
    for r in st.regimes:
        put([r.a1, r.b0, r.b1, r.a3, r.confusable_with])
    put(st.structured)
    put(st.successor)
    for s in st.segments:
        put([s["reg"], s["s0"], s["len"], s["tau"], s["prev_reg"], s["revisit"], s["struct_hit"]])
        h.update(s["pred_type"].encode())
    for b in st.batches:
        put(b["x"])
        put(b["y"])
        put(b["f"])
        put([b["N"], b["lo"], b["hi"], b["th"], b["seg"], b["reg"], b["phase"], b["n_in_seg"], *b["phi"], b.get("shift", 0.0)])
    put(st.regime_dist)
    put(st.f_grid)
    return h.hexdigest()[:20]


def _mk(seed, **kw):
    from calib.recall.multiregime import MRConfig, make_stream
    return make_stream(seed, MRConfig(**kw))


def _sid(st) -> int:
    from calib.recall.theta_fuse_pf import stream_id
    return int(stream_id(st, PC))


def _refused(fn, exc, *words) -> None:
    try:
        fn()
    except exc as e:
        assert all(w in str(e) for w in words), (str(e), words)
    else:
        raise AssertionError(f"not refused: {words}")


# ---------------------------------------------------------------------------------------------------- 1. existing streams
def test_existing_unchanged():
    from calib.recall.multiregime import MRConfig
    for k in ("partial_width", "partial_share", "no_reuse", "b0_lo", "b0_hi"):
        assert k not in repr(MRConfig()), k
    for name, (seed, kw) in CASES.items():
        st = _mk(seed, **kw)
        got = (stream_hash(st), _sid(st), len(st.batches))
        assert got == PINNED[name], (name, got, PINNED[name], f"numpy {np.__version__} (pinned with 2.4.6)")
        assert st.sid_extra is None, name
    return dict(cases=len(CASES))


# ---------------------------------------------------------------------------------------------------- 2. special values
def test_special_values():
    for name, extra in (("H_s12", dict(partial_width=0.5)), ("H_s12", dict(partial_share=0.5)),
                        ("H_s12", dict(partial_width=0.5, partial_share=0.5, b0_lo=5.0, b0_hi=9.5)),
                        ("H_s13_random", dict(partial_width=0.5, partial_share=0.5)), ("S_s10", dict(lam=1.0, min_sep=0.25)),
                        ("S6_s11_random", dict(lam=1.0, b0_lo=5.0, b0_hi=9.5)), ("H_s1000", dict(lam=1.0, min_sep=0.25))):
        seed, kw = CASES[name]
        st = _mk(seed, **dict(kw, **extra))
        assert (stream_hash(st), _sid(st), len(st.batches)) == PINNED[name], (name, extra)
        assert st.sid_extra is None
    return dict(checked=7)


# ---------------------------------------------------------------------------------------------------- 3. input coverage
def test_coverage():
    from calib.recall.multiregime import quarters_reached
    seed = 12
    ref = None
    for w in (0.25, 0.5, 0.75, 1.0):
        st = _mk(seed, design="H", partial_width=w)
        B = st.batches
        starts = [0.25 * i for i in range(int(round((1 - w) / 0.25)) + 1)]
        part = [b for b in B if not (b["lo"] == 0.0 and b["hi"] == 1.0)]
        if w < 1.0:
            assert {b["lo"] for b in part} == set(starts), (w, sorted({b["lo"] for b in part}))
            assert all(b["hi"] - b["lo"] == w for b in part)
            assert all(quarters_reached(b["x"]) == int(round(4 * w)) for b in part)          # gate: every one skipped
            assert 0.44 < len(part) / len(B) < 0.56, len(part) / len(B)
        else:
            assert not part
        assert all(np.all(b["x"] >= b["lo"]) and np.all(b["x"] < b["hi"]) for b in B)
        assert all(quarters_reached(b["x"]) == 4 for b in B if (b["lo"], b["hi"]) == (0.0, 1.0))
        # common random numbers across the widths: batch sizes, full / partial pattern, noise draws, regimes, theta*
        sig = (np.array([b["N"] for b in B]), np.array([b["lo"] == 0.0 and b["hi"] == 1.0 for b in B]),
               np.concatenate([b["y"] - b["f"] for b in B]), np.array([b["th"] for b in B]))
        if ref is None:
            ref = sig
        else:
            assert np.array_equal(sig[0], ref[0]) and np.array_equal(sig[3], ref[3])
            assert np.array_equal(sig[1], ref[1]) if w < 1.0 else True
            assert np.allclose(sig[2], ref[2], rtol=0, atol=1e-12)          # y - f: the same noise draws (rounding)
        if w != 0.5:
            assert st.sid_extra == f"v41:partial_width={w!r}" and _sid(st) != PINNED["H_s12"][1]
    for w in (0.25, 0.5, 0.75):
        st = _mk(seed, design="H", partial_width=w, partial_share=1.0)
        assert all(b["hi"] - b["lo"] == w for b in st.batches)
        assert all(quarters_reached(b["x"]) < 4 for b in st.batches)
    st = _mk(seed, design="H", partial_share=0.0)
    assert all((b["lo"], b["hi"]) == (0.0, 1.0) for b in st.batches)
    _refused(lambda: _mk(seed, design="S", partial_width=0.25), ValueError, "design 'H'")
    _refused(lambda: _mk(seed, design="S", partial_share=1.0), ValueError, "design 'H'")
    _refused(lambda: _mk(seed, design="H", partial_width=0.3), ValueError, "partial_width")
    _refused(lambda: _mk(seed, design="H", partial_width=0.0), ValueError, "partial_width")
    _refused(lambda: _mk(seed, design="H", partial_share=1.5), ValueError, "partial_share")
    return dict(widths=4)


# ---------------------------------------------------------------------------------------------------- 4. separation, no reuse
def test_separation_and_no_reuse():
    from calib.recall.multiregime import MRConfig, noreuse_plan, sample_regimes
    th_sd = {}
    for lo, hi in ((5.0, 9.5), (3.5, 11.5)):
        TH = []
        for seed in SEEDS:
            st = _mk(seed, design="S", batch_size=6, no_reuse=0.45, n_segments=10, b0_lo=lo, b0_hi=hi)
            D = st.regime_dist
            assert len(st.regimes) == len(st.segments) == 10
            assert D[~np.eye(10, dtype=bool)].min() > 0.45
            assert [s["reg"] for s in st.segments] == list(range(10)) and not any(s["revisit"] for s in st.segments)
            assert {s["pred_type"] for s in st.segments[1:]} == {"uniform"} and not st.structured.any()
            assert all(r.confusable_with == -1 for r in st.regimes)
            assert len(st.info["noreuse_plan"]["tries"]) == 10 and "no_reuse=0.45" in st.sid_extra
            TH.append([b["th"] for b in st.batches])
        th = np.concatenate(TH)
        th_sd[(lo, hi)] = float(th.std())
        if (lo, hi) == (3.5, 11.5):
            assert th.min() < 1.25 and th.max() > 2.6, (th.min(), th.max())
    assert th_sd[(3.5, 11.5)] > 1.3 * th_sd[(5.0, 9.5)], th_sd
    # the feasible number is limited (seed 10: 10 regimes with the base range)
    _refused(lambda: noreuse_plan(10, MRConfig(no_reuse=0.45), 11), RuntimeError, "10 new regimes placed")
    _refused(lambda: _mk(10, design="S", recur=0.0, no_reuse=0.45, n_segments=10), ValueError, "exclude")
    # min_sep: 0.5 feasible on the test seeds; 0.75 not (K = 10)
    for seed in SEEDS:
        stt = {}
        sample_regimes(MRConfig(min_sep=0.5), np.random.default_rng([seed, 11]), stats=stt)
        assert stt["tries"] < 2000, stt
    _refused(lambda: sample_regimes(MRConfig(min_sep=0.75), np.random.default_rng([10, 11])), RuntimeError, "of 8 placed")
    return dict(theta_sd={f"{k[0]}-{k[1]}": round(v, 3) for k, v in th_sd.items()})


# ---------------------------------------------------------------------------------------------------- 5. lam, projection bias
def test_lam_and_projection_bias():
    from calib.recall.multiregime import (GRID, THG, XG, _YSIM_G, eta, projection_bias, theta_star, theta_star_interval,
                                          truth)
    base = {}
    for design, kw in (("S", dict(batch_size=6)), ("H", {})):
        for lam in (1.0, 0.5, 0.25, 0.0):
            st = _mk(11, design=design, lam=lam, **kw)
            B = st.batches
            sig = (stream_hash(SimpleNamespace(regimes=st.regimes, structured=st.structured, successor=st.successor,
                                               segments=st.segments, batches=[], regime_dist=st.regime_dist, f_grid=[])),
                   np.array([b["th"] for b in B]), np.concatenate([b["x"] for b in B]),
                   np.concatenate([b["y"] - b["f"] for b in B]))
            if lam == 1.0:
                base[design] = sig
            else:
                assert sig[0] == base[design][0] and np.array_equal(sig[1], base[design][1]) and np.array_equal(sig[2], base[design][2])
                assert np.allclose(sig[3], base[design][3], rtol=0, atol=1e-12)    # y - f: the same noise draws (rounding)
            for b in B[::50]:
                ys = np.sin(5.0 * b["th"] * b["x"]) + 5.0 * b["x"]
                assert np.allclose(b["f"], ys + lam * (eta(b["x"], b["phi"]) - ys), rtol=0, atol=1e-12)
            assert np.array_equal(st.f_grid[7], truth(GRID, B[7]["phi"], B[7]["th"], lam))
    # theta*_I on [0, 1] = theta*: lam = 1 the arithmetic of theta_star; other lam the same grid point
    st = _mk(10, design="S", batch_size=6)
    keys = {(tuple(b["phi"]), b["th"]) for b in st.batches}
    cache = {}
    for phi, th in sorted(keys)[::3]:
        assert theta_star_interval(phi, th, 1.0, 0.0, 1.0, cache) == theta_star(phi) == th
        for lam in (0.0, 0.25, 0.5):
            assert theta_star_interval(phi, th, lam, 0.0, 1.0, cache) == th, (phi, lam)
    assert np.array_equal(cache[(0.0, 1.0)], _YSIM_G) and np.array_equal(0.0 + 1.0 * XG, XG)
    assert len(projection_bias(st)["b_I"]) == 0                                   # design S: no partial batch
    pb = projection_bias(st, partial_only=False)
    assert len(pb["b_I"]) == len(st.batches) and np.all(pb["b_I"] == 0)
    means = []
    for lam in (0.0, 0.5, 1.0):
        sh = _mk(13, design="H", lam=lam, n_segments=20)
        pb = projection_bias(sh)
        n_part = sum((b["lo"], b["hi"]) != (0.0, 1.0) for b in sh.batches)
        assert len(pb["b_I"]) == n_part > 0 and np.all(pb["hi"] - pb["lo"] == 0.5)
        assert np.all((pb["theta_star_I"] >= THG[0]) & (pb["theta_star_I"] <= THG[-1]))
        if lam == 0.0:
            assert np.all(pb["b_I"] == 0), pb["b_I"].max()
        means.append(float(pb["b_I"].mean()))
    assert means[0] == 0 < means[1] < means[2], means
    return dict(mean_b_I={lam: round(m, 4) for lam, m in zip((0.0, 0.5, 1.0), means)})


# ---------------------------------------------------------------------------------------------------- 6. stream facts
def test_stream_facts():
    from calib.recall.multiregime import stream_facts
    st = _mk(12, design="H")
    f = stream_facts(st)
    D = st.regime_dist
    assert f["K"] == 10 and len(f["conf_dist"]) == 2 and f["pair_min"] == D[~np.eye(10, dtype=bool)].min()
    assert abs(f["partial_share"] - f["quarter_miss_share"]) < 1e-12 and f["widths"] == [0.5]
    assert f["quarter_miss_share_partial"] == 1.0 and f["sampler_tries"] >= 8
    assert f["theta_min"] == min(b["th"] for b in st.batches) and f["theta_range"] > 0
    g = stream_facts(_mk(12, design="S", batch_size=6, no_reuse=0.45, n_segments=10))
    assert g["share_nn_within_eps"] == 0 and g["pair_min"] > 0.45 and g["revisit_share"] == 0 and g["first_within_eps"] == 0
    assert g["conf_dist"] == [] and g["partial_share"] == 0 and len(g["noreuse_tries"]) == 10
    return dict(base_share_nn_within_eps=f["share_nn_within_eps"])


# ---------------------------------------------------------------------------------------------------- 7. window match
def test_window_match():
    from calib.recall.multiregime import stream_facts, window_match
    st = _mk(10, design="S", batch_size=6, no_reuse=0.45, n_segments=10)
    D, F, segs = st.regime_dist, st.f_grid, st.segments
    assert D[~np.eye(10, dtype=bool)].min() > 0.45
    wm = window_match(st)
    # brute force: entrances = batches a of earlier segments with a + 5 <= the segment's last batch (m = 6)
    for k in range(1, len(segs)):
        tau = segs[k]["tau"]
        for n in (1, 2, 3):
            best = min(np.mean([np.sum((F[a + r] - F[tau + r]) ** 2) / F.shape[1] for r in range(n)])
                       for s in segs[:k] for a in range(s["tau"], s["tau"] + s["len"] - 5))
            assert abs(wm[f"dmin_n{n}"][k - 1] - np.sqrt(best)) < 1e-12, (k, n)
    # the example: the regimes of segments 2 and 0 are separated, the true windows of segment 2 are not
    assert abs(D[segs[2]["reg"], segs[0]["reg"]] - 0.521) < 5e-4 and wm["dmin_n3"][1] < 0.1
    assert wm["first"].all() and 0 < wm["share_n1"] == np.mean(wm["dmin_n1"] <= 0.45)
    assert wm["share_first_n2"] == wm["share_n2"] == wm["share_other_n2"]          # every entrance of another regime
    f = stream_facts(st)
    assert f["match_share_n1"] == wm["share_n1"] and len(f["match_dmin_n3"]) == 9
    # base design: an entrance of the same regime can match, so the other-regime minimum is not smaller
    wb = window_match(_mk(11, design="S", batch_size=6))
    for n in (1, 2, 3):
        ok = ~np.isnan(wb[f"dmin_other_n{n}"])
        assert np.all(wb[f"dmin_n{n}"][ok] <= wb[f"dmin_other_n{n}"][ok]) and wb[f"share_other_n{n}"] <= wb[f"share_n{n}"]
    _refused(lambda: window_match(st, ns=(7,)), ValueError, "outside")
    return dict(share_n1=round(wm["share_n1"], 3), base_share_n1=round(wb["share_n1"], 3),
                base_share_other_n1=round(wb["share_other_n1"], 3))


# ---------------------------------------------------------------------------------------------------- 8. validation
def test_validation():
    _refused(lambda: _mk(12, design="H", partial_width=1e-14), ValueError, "partial_width")
    _refused(lambda: _mk(12, design="H", partial_width=0.25 + 1e-13), ValueError, "partial_width")
    _refused(lambda: _mk(12, design="H", partial_width=float("nan")), ValueError, "partial_width")
    _refused(lambda: _mk(12, design="h", partial_width=0.25), ValueError, "design 'H'")
    _refused(lambda: _mk(12, design="h", partial_share=1.0), ValueError, "design 'H'")
    _refused(lambda: _mk(12, design="S", batch_size=6, no_reuse=-0.1, n_segments=10), ValueError, "no_reuse")
    _refused(lambda: _mk(12, design="S", batch_size=6, no_reuse=float("nan"), n_segments=10), ValueError, "no_reuse")
    _refused(lambda: _mk(12, design="H", b0_lo=3.5, b0_hi=float("inf")), ValueError, "b0_lo")
    _refused(lambda: _mk(13, design="H", drift=2.5, b0_lo=3.5, b0_hi=11.5), ValueError, "drift")
    _refused(lambda: _mk(13, design="H", drift=2.5, b0_lo=5.0, b0_hi=9.6), ValueError, "drift")
    _refused(lambda: _mk(13, design="S", batch_size=6, drift=2.5, no_reuse=0.45, n_segments=10, b0_lo=3.5, b0_hi=11.5),
             ValueError, "drift")
    seed, kw = CASES["H_drift2.5_s13"]
    st = _mk(seed, **dict(kw, b0_lo=5.0, b0_hi=9.5))                # the default range with drift: the earlier stream
    assert (stream_hash(st), _sid(st), len(st.batches)) == PINNED["H_drift2.5_s13"]
    assert len(_mk(12, design="S", batch_size=6, no_reuse=0.0, n_segments=5).segments) == 5
    return dict(refused=11)


# ---------------------------------------------------------------------------------------------------- 9. visited neighbours
def test_visited_neighbours():
    from calib.recall.multiregime import _nn_share, stream_facts
    D = np.array([[0.0, 1.0, 0.1], [1.0, 0.0, 1.0], [0.1, 1.0, 0.0]])
    assert _nn_share(D, 0.45) == 2 / 3 and _nn_share(D[np.ix_([0, 1], [0, 1])], 0.45) == 0.0
    assert np.isnan(_nn_share(D[:1, :1], 0.45))
    st = _mk(VISITED_SEED, design="S", batch_size=6, n_segments=4)
    f = stream_facts(st)
    vis = sorted({s["reg"] for s in st.segments})
    Dv = st.regime_dist[np.ix_(vis, vis)]
    new = np.mean(np.where(np.eye(len(vis), dtype=bool), np.inf, Dv).min(1) <= 0.45)
    old = np.mean(np.where(np.eye(10, dtype=bool), np.inf, st.regime_dist).min(1)[vis] <= 0.45)
    assert f["visited"] == len(vis) < 10 and f["share_nn_within_eps_visited"] == new != old
    return dict(visited=len(vis), share_visited=round(float(new), 3), earlier_definition=round(float(old), 3))


if __name__ == "__main__":
    t00 = time.time()
    for fn in (test_existing_unchanged, test_special_values, test_coverage, test_separation_and_no_reuse,
               test_lam_and_projection_bias, test_stream_facts, test_window_match, test_validation,
               test_visited_neighbours):
        t0 = time.time()
        r = fn()
        print(f"{fn.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
    print(f"all ok ({time.time() - t00:.0f}s)")
    sys.exit(0)
