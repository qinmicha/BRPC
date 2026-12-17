"""Checks of the v4.4 screen (workdoc section "v4.4 screen"; calib/recall/quick_theta_screen.py, theta_fuse_pf.py,
multiregime.py, summarize_v44.py).
    python -m calib.recall.test_screen_v44          (about two minutes)

1. defaults: MRConfig with the v4.4 fields at their default values (given explicitly) gives the same stream, and no
   sid_extra; the fuser with s2_mode="floor" stores, smooths and filters exactly as without it; the screen with
   --s2 floor alone writes exactly the file of a run without it;
2. coverage by length: cov-len:4 reproduces kappa = 4 bit for bit in design H with the quarter-aligned windows (every
   query's numbers, the stored alphas), cov-len:0 reproduces kappa = 0; c_t and alpha_t of cov-len / cov-range /
   cov-range-adj by hand (full window with few points below 1 for cov-range; N = 1: c = 0 for -adj); labels round-trip;
   invalid values refused; not an oracle, ungated stream number;
3. likelihood scale: nofloor / nofloor-df store min SSE / N and min SSE / (N - 1) (by hand), the guard binds on an
   exact fit and is counted, N = 1 refused for nofloor-df, invalid modes refused; the screen refuses the v4.3 rules
   with --s2 other than floor, --sigma_eps or v4.4 stream options, and nofloor-df with batches of one point;
4. generator: partial_start uniform (starts off the quarter grid, width 0.5), partial_width_range (widths in range),
   a1 range (equal values: every regime has that a1; also no_reuse), noise_sd (same inputs and noise draws, residuals
   scale exactly), refusals of unsupported combinations, sid_extra set by every option that changes the stream;
5. trend: stairs (a2 equal steps per segment, constant inside, theta* non-decreasing, no revisit), ramp (a2 linear in
   the global batch index, no jump at segment boundaries, theta* non-decreasing), the realised theta* range; refusals;
6. cycle [2, 2, 5] with 80 segments: 10 regimes, counts first 10 / short 40 / long 30, segment lengths those of the
   base stream, the visit kinds agree with the lags; works with drift; refusals;
7. query fields (--v44): seg, lag (by hand), visit kind, matched = (k_grid > 0), true-curve distances (dtrue_all <=
   dtrue_ret <= dtrue_top), s_t^2 report; --sigma_eps true sets the fuser's and the mean curve's sigma to the noise sd,
   --sigma_eps 0.2 gives the numbers of the tuned default;
8. summarize_v44 on short runs (3 seeds, two variants): MAE and differences by hand, seeds.csv, --compare (a renamed
   copy: every difference 0; other stream options named; a changed theta* refused), Holm and the families (a copied
   variant counts once as "identical to", a zero test leaves the family, family sizes), the cov alphas of the expected
   seeds only, the seed count of cells with fewer seeds, the jobs check (missing JSONs named, refused without
   --allow_missing), the sim / nosim split of a no_reuse condition and the short_late / long_late split and short - long
   table of a cycle condition (by hand), the t intervals by hand (2 df; paired for differences, between seeds for
   levels: a normal or an unpaired interval in their place fails), the query counts (matched first visits for the
   matched-only false-match numbers, paired seeds for variant - reference), refusals (missing seed, incompatible
   configurations under one condition name, run settings that differ between runs of a summary: particles, gate,
   horizon, tuned settings; a seed twice);
9. the launcher has LF line endings and parses (bash -n).
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

from . import quick_theta_screen as Q
from . import summarize_v44 as SV
from .multiregime import GRID_H, MRConfig, make_stream, theta_star
from .theta_fuse_pf import S2_GUARD, ParticleThetaFuser

S = Q.load_settings()
CFG = dict(K=5, n_segments=12)
M = 32
ROOT = Path(__file__).resolve().parents[2]
BASE = ["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "10"]


def _main(args) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert Q.main(args) == 0
    return buf.getvalue()


def _refused(args, word=None) -> None:
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            Q.main(args)
    except SystemExit as e:
        assert word is None or word in str(e), (args, str(e))
        return
    raise AssertionError(f"{args} accepted")


def _load(path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d.pop("argv")
    for r in d.get("grid", {}).get("runs", [d]):
        for s in r["streams"]:
            s.pop("seconds")
    return d


def _stream_bytes(st) -> bytes:
    out = [repr(st.segments).encode(), repr(st.sid_extra).encode(), np.asarray(st.f_grid).tobytes()]
    for b in st.batches:
        out += [np.asarray(b[k]).tobytes() for k in ("x", "y", "f")]
        out.append(repr((b["th"], b["phi"], b["lo"], b["hi"], b["N"], b["reg"])).encode())
    return b"".join(out)


def _batches():
    rng = np.random.default_rng(3)
    out = []
    for t in range(10):
        N = 6 if t % 2 else 20
        x = rng.uniform(0, 0.5 if t in (3, 7) else 1.0, N)
        out.append((x, np.sin(5 * 1.4 * x) + 5 * x + 0.3 * x * (1 - x) + 0.2 * rng.standard_normal(N)))
    return out


def _fuser_outputs(**kw):
    pf = ParticleThetaFuser(0.2, q=0.05, hazard=0.02, M=64, seed=(2, 7), **kw)
    for x, y in _batches():
        pf.add_batch(x, y)
    pf.close_segment(0, 4)
    pf.close_segment(5, 9)
    r = np.random.default_rng([5, 1])
    th0, _ = pf.prior_sample([0, 2], [0.6, 0.4], 0.02, False, 64, r)
    th, w, _ = pf.filter_from(th0, 5, 8, r)
    data = [np.concatenate([d[0], d[1], [d[2]]]).tobytes() for d in pf.data]
    return data + [pf.smo[b][j].tobytes() for b in range(10) for j in (0, 1)] + [th.tobytes(), w.tobytes()], pf


# ---------------------------------------------------------------------------------------------------------------- tests
def test_defaults():
    for seed, kw in ((3, {}), (4, dict(design="S", batch_size=6)), (5, dict(partial_width=0.75)), (6, dict(drift=2.5))):
        a = make_stream(seed, MRConfig(**kw))
        b = make_stream(seed, MRConfig(partial_start="grid", a1_lo=1.5, a1_hi=3.0, noise_sd=0.2, **kw))
        assert _stream_bytes(a) == _stream_bytes(b), kw
        assert a.sid_extra == b.sid_extra and (a.sid_extra is None or "v44" not in a.sid_extra)
    o1, _ = _fuser_outputs()
    o2, pf = _fuser_outputs(s2_mode="floor")
    assert o1 == o2 and pf.s2_guard_hits == 0
    tmp = Path(tempfile.mkdtemp())
    _main(BASE + ["--kappa", "4", "--steps", "--json", str(tmp / "a.json")])
    _main(BASE + ["--kappa", "4", "--s2", "floor", "--steps", "--json", str(tmp / "b.json")])
    assert _load(tmp / "a.json") == _load(tmp / "b.json")
    assert _load(tmp / "a.json")["version"] == "v4.2 screen"
    return dict(streams=4)


def _steps_numbers(r):
    out = []
    for s in r["steps"]:
        row = [s["est_local"], s["err_local"], s.get("lo_local"), s.get("hi_local")]
        for p in ("distance", "all", "flat", "pop-fallback"):
            d = s[p]
            row += [d["fired"], d["est"], d["err"], d["k"], d.get("lo"), d.get("hi")]
        out.append(row)
    return json.dumps(Q._clean(out))


def test_cov_len():
    pr = ["distance", "all", "flat", "pop-fallback"]
    n_q = 0
    for seed, phase in ((3, "reset"), (4, "random")):
        st = make_stream(seed, Q.make_cfg(dict(CFG, phase_mode=phase)))
        for k_num, k_cov in ((4.0, ("cov", "cov-len", 4.0)), (0.0, ("cov", "cov-len", 0.0))):
            a = Q.screen_stream(seed, st.cfg, False, M, 3, S, pr, stream=st, kappa=k_num)
            b = Q.screen_stream(seed, st.cfg, False, M, 3, S, pr, stream=st, kappa=k_cov)
            assert a["sid"] == b["sid"]
            assert _steps_numbers(a) == _steps_numbers(b), (seed, k_num)
            n_q += len(a["steps"])
    st = make_stream(3, Q.make_cfg(dict(CFG, phase_mode="reset")))
    al4 = np.array([Q.cov_alpha(Q.cov_c(b, "cov-len"), 4.0) for b in st.batches])
    from .theta_fuse_pf import coverage_alpha
    assert np.array_equal(al4, np.array([coverage_alpha(b["x"], 4.0) for b in st.batches]))
    # c_t by hand
    b6 = dict(x=np.array([0.05, 0.2, 0.35, 0.5, 0.65, 0.95]), lo=0.0, hi=1.0)
    assert Q.cov_c(b6, "cov-len") == 1.0 and Q.cov_alpha(1.0, 4) == 1.0
    assert abs(Q.cov_c(b6, "cov-range") - 0.9) < 1e-12
    assert abs(Q.cov_alpha(Q.cov_c(b6, "cov-range"), 4) - 0.9 ** 4) < 1e-12        # full window, few points: below 1
    assert Q.cov_c(b6, "cov-range-adj") == 1.0                                     # 0.9 * 6 / 5 > 1
    b1 = dict(x=np.array([0.3]), lo=0.0, hi=1.0)
    assert Q.cov_c(b1, "cov-range-adj") == 0.0 and Q.cov_alpha(0.0, 4) == 0.0 and Q.cov_alpha(0.0, 0.0) == 1.0
    bp = dict(x=np.array([0.3, 0.4, 0.5]), lo=0.25, hi=0.6)
    assert abs(Q.cov_c(bp, "cov-len") - 0.35) < 1e-12 and abs(Q.cov_c(bp, "cov-range-adj") - 0.3) < 1e-12
    assert Q.cov_alpha(0.5, float("inf")) == 0.0
    # labels, refusals, flags
    for v in ("cov-len:4", "cov-range:0.5", "cov-range-adj:inf", "COV-LEN:2"):
        k = Q.kappa_value(v)
        assert Q.kappa_value(Q.kappa_label(k)) == k and not Q.kappa_oracle(k) and not Q.kappa_gate(k)
        assert Q.kappa_rule(k) is None and Q.kappa_cov(k)
    assert Q.kappa_label(Q.kappa_value("cov-range-adj:4")) == "cov-range-adj:4"
    for v in ("cov-len", "cov-len:-1", "cov-len:nan", "cov-width:4", "cov-len:x"):
        try:
            Q.kappa_value(v)
        except SystemExit:
            continue
        raise AssertionError(v)
    _, vals = Q.parse_grid("kappa=4,cov-len:4,cov-range:4,cov-range-adj:4")
    assert vals == ["4", "cov-len:4", "cov-range:4", "cov-range-adj:4"]
    return dict(queries_equal=n_q)


def test_s2():
    bt = _batches()
    for mode in ("nofloor", "nofloor-df"):
        _, pf = _fuser_outputs(s2_mode=mode)
        for (x, y), d in zip(bt, pf.data):
            ys = np.sin(5.0 * pf.grid[:, None] * x[None, :]) + 5.0 * x[None, :]
            smin = float(((y[None, :] - ys) ** 2).sum(1).min())
            want = smin / (len(x) if mode == "nofloor" else len(x) - 1)
            assert d[2] == max(want, S2_GUARD), mode
            assert pf.batch_scale(x, y) == d[2]
    _, pf = _fuser_outputs()
    assert all(d[2] >= 0.04 for d in pf.data)
    pf = ParticleThetaFuser(0.2, M=16, s2_mode="nofloor")
    x = np.linspace(0.05, 0.95, 6)
    pf.add_batch(x, np.sin(5.0 * pf.grid[700] * x) + 5.0 * x)             # an exact fit on the grid: SSE 0
    assert pf.data[0][2] == S2_GUARD and pf.s2_guard_hits == 1
    pf = ParticleThetaFuser(0.2, M=16, s2_mode="nofloor-df", kappa=4.0)
    try:
        pf.add_batch(np.array([0.3]), np.array([1.5]))
        raise AssertionError("N = 1 accepted")
    except ValueError:
        pass
    try:
        ParticleThetaFuser(0.2, s2_mode="none")
        raise AssertionError("mode accepted")
    except ValueError:
        pass
    _refused(BASE + ["--kappa", "alpha-pop-exact-rob", "--s2", "nofloor"], "v4.3")
    _refused(BASE + ["--kappa", "alpha-pop", "--sigma_eps", "0.1"], "v4.3")
    _refused(BASE + ["--kappa", "alpha-bias-oracle", "--cfg", "noise_sd=0.4"], "v4.3")
    _refused(BASE + ["--kappa", "alpha-opt", "--cfg", "partial_start=uniform"], "v4.3")
    _refused(BASE + ["--design", "S", "--batch_size", "1", "--s2", "nofloor-df"], "nofloor-df")
    _refused(BASE + ["--sigma_eps", "-1"], "sigma_eps")
    _refused(BASE + ["--grid", "s2=floor,nope"], "s2")
    # the v4.3 rules still run with the defaults (and with --s2 floor)
    _main(BASE + ["--kappa", "alpha-pop", "--s2", "floor", "--priors", "distance"])
    return dict(guard=S2_GUARD)


def test_generator():
    st = make_stream(3, MRConfig(partial_start="uniform"))
    part = [b for b in st.batches if (b["lo"], b["hi"]) != (0.0, 1.0)]
    assert part and all(abs((b["hi"] - b["lo"]) - 0.5) < 1e-12 and 0.0 <= b["lo"] and b["hi"] <= 1.0 for b in part)
    assert any(b["lo"] not in (0.0, 0.25, 0.5) for b in part)
    assert all(b["lo"] <= x.min() and x.max() <= b["hi"] for b in part for x in [b["x"]])
    assert "partial_start=uniform" in st.sid_extra
    st = make_stream(3, MRConfig(partial_width_range=(0.2, 0.9), partial_share=1.0))
    w = np.array([b["hi"] - b["lo"] for b in st.batches])
    assert w.min() >= 0.2 - 1e-12 and w.max() <= 0.9 + 1e-12 and w.std() > 0.1
    assert all(b["hi"] <= 1.0 for b in st.batches) and "pw_range=0.2,0.9" in st.sid_extra
    assert "partial_share=1.0" in st.sid_extra
    st = make_stream(3, MRConfig(a1_lo=5.0, a1_hi=5.0))
    assert all(r.a1 == 5.0 for r in st.regimes) and "a1=5.0,5.0" in st.sid_extra
    st = make_stream(3, MRConfig(a1_lo=2.0, a1_hi=2.5, no_reuse=0.45, n_segments=6))
    assert all(2.0 <= r.a1 <= 2.5 for r in st.regimes)
    a = make_stream(5, MRConfig())
    b = make_stream(5, MRConfig(noise_sd=0.4))
    assert all(np.array_equal(p["x"], q["x"]) and np.array_equal(p["f"], q["f"]) for p, q in zip(a.batches, b.batches))
    r = np.concatenate([(q["y"] - q["f"]) / 0.4 - (p["y"] - p["f"]) / 0.2 for p, q in zip(a.batches, b.batches)])
    assert np.abs(r).max() < 1e-12 and a.sid_extra is None and b.sid_extra == "v44:noise_sd=0.4"
    bad = [dict(design="S", partial_start="uniform"), dict(partial_start="middle"),
           dict(partial_width_range=(0.5, 0.2)), dict(partial_width_range=(0.0, 0.5)),
           dict(partial_width=0.5, partial_width_range=(0.2, 0.9)),
           dict(partial_start="grid", partial_width_range=(0.2, 0.9)), dict(design="S", partial_width_range=(0.2, 0.9)),
           dict(a1_lo=3.0, a1_hi=2.0), dict(noise_sd=0.0), dict(noise_sd=float("nan"))]
    for kw in bad:
        try:
            make_stream(3, MRConfig(**kw))
        except ValueError:
            continue
        raise AssertionError(kw)
    return dict(refused=len(bad))


def test_trend():
    out = {}
    for kind, nseg in (("stairs", 10), ("ramp", 12), ("stairs", 80)):
        for ph in ("reset", "random"):
            st = make_stream(1020, MRConfig(trend=kind, n_segments=nseg, phase_mode=ph))
            th = np.array([b["th"] for b in st.batches])
            assert np.all(np.diff(th) >= 0.0) and not any(s["revisit"] for s in st.segments)
            assert len(st.regimes) == nseg and len({r.a1 for r in st.regimes}) == 1
            a2 = np.array([b["phi"][1] for b in st.batches])
            if kind == "stairs":
                for k, s in enumerate(st.segments):
                    seg = a2[s["tau"]:s["tau"] + s["len"]]
                    assert np.all(seg == seg[0]) and abs(seg[0] - (5.0 + 4.5 * k / (nseg - 1))) < 1e-12
            else:
                T = len(st.batches)
                assert np.allclose(a2, 5.0 + 4.5 * np.arange(T) / (T - 1), atol=1e-12, rtol=0)
                assert np.allclose(np.diff(a2), 4.5 / (T - 1), atol=1e-12, rtol=0)
            # theta* of the batch = the projection of its curve
            b = st.batches[len(st.batches) // 2]
            assert b["th"] == theta_star(b["phi"])
            inf = st.info["trend"]
            assert inf["theta_min"] == th.min() and inf["theta_max"] == th.max() and inf["monotone"]
            assert f"trend={kind}" in st.sid_extra
            out[f"{kind}{nseg}"] = (round(inf["theta_min"], 3), round(inf["theta_max"], 3))
    base = make_stream(1020, MRConfig())
    st = make_stream(1020, MRConfig(trend="stairs"))
    assert [s["len"] for s in st.segments] == [s["len"] for s in base.segments]
    for kw in (dict(trend="stairs", drift=2.5), dict(trend="ramp", no_reuse=0.45), dict(trend="ramp", recur=0.5),
               dict(trend="up"), dict(trend="stairs", cycle=(2, 2, 5))):
        try:
            make_stream(3, MRConfig(**kw))
        except ValueError:
            continue
        raise AssertionError(kw)
    return out


def test_cycle():
    for drift in (0.0, 2.5):
        st = make_stream(1021, MRConfig(cycle=(2, 2, 5), drift=drift))
        base = make_stream(1021, MRConfig(drift=drift))
        assert len(st.regimes) == 10 and len(st.segments) == 80
        assert [s["len"] for s in st.segments] == [s["len"] for s in base.segments]
        kinds = [s["visit_kind"] for s in st.segments]
        assert (kinds.count("first"), kinds.count("short"), kinds.count("long")) == (10, 40, 30)
        assert st.info["cycle"]["counts"] == dict(first=10, short=40, long=30)
        seq = [s["reg"] for s in st.segments]
        assert seq[:20] == [0, 1, 0, 1, 2, 3, 2, 3, 4, 5, 4, 5, 6, 7, 6, 7, 8, 9, 8, 9] and seq[20:40] == seq[:20]
        last = {}
        for k, (r, kd) in enumerate(zip(seq, kinds)):
            lag = k - last[r] if r in last else None
            assert (kd == "first") == (lag is None) and (kd != "short" or lag == 2) and (kd != "long" or lag == 18)
            last[r] = k
        assert all(s["revisit"] == (kd != "first") for s, kd in zip(st.segments, kinds))
        if drift:
            assert any(b.get("shift", 0.0) != 0.0 for b in st.batches)
        assert "cycle=2,2,5" in st.sid_extra
    for kw in (dict(cycle=(1, 2, 3)), dict(cycle=(2, 2)), dict(cycle=(2, 0, 5)), dict(cycle=(1, 1, 1)),
               dict(cycle=(2, 2, 5), no_reuse=0.45), dict(cycle=(1, 1, 3))):
        try:
            make_stream(3, MRConfig(**kw))
        except ValueError:
            continue
        raise AssertionError(kw)
    st = make_stream(3, MRConfig(cycle=(3, 1, 4), n_segments=30))
    assert len(st.regimes) == 12
    return dict(counts=(10, 40, 30))


def test_fields():
    tmp = Path(tempfile.mkdtemp())
    js = tmp / "c.json"
    _main(["--seeds", "1021", "--phase", "reset", "--particles", "16", "--n_segments", "24", "--cfg", "cycle=[2,2,5]",
           "--kappa", "cov-len:4", "--s2", "nofloor", "--v44", "--steps", "--priors", "distance", "all", "flat",
           "--json", str(js)])
    d = json.loads(js.read_text(encoding="utf-8"))
    assert d["version"] == "v4.4 screen" and d["config"]["v44"]["s2"] == "nofloor"
    st = make_stream(1021, Q.make_cfg(dict(n_segments=24, cycle=[2, 2, 5], phase_mode="reset")))
    seq = [s["reg"] for s in st.segments]
    sr = d["streams"][0]
    assert sr["sid"] == Q._sid(st, False)
    kinds = set()
    for s in sr["steps"]:
        k = s["seg"]
        assert st.segments[k]["tau"] == s["tau"] and s["vkind"] == st.segments[k]["visit_kind"]
        prev = [j for j in range(k) if seq[j] == seq[k]]
        assert s["lag"] == (k - prev[-1] if prev else None)
        assert s["matched"] == (s["k_grid"] > 0)
        if s["matched"]:
            assert s["dtrue_all"] <= s["dtrue_ret"] + 1e-12 <= s["dtrue_top"] + 2e-12
        assert s["N_t"] == len(st.batches[s["t"]]["x"]) and s["reg"] == seq[k]
        kinds.add(s["vkind"])
    assert kinds == {"first", "short", "long"}
    # the true-curve distance of one query by hand
    s = next(q for q in sr["steps"] if q["n"] == 2)
    F = np.asarray(st.f_grid)
    ents = []
    for j in range(s["seg"]):
        a, e = st.segments[j]["tau"], st.segments[j]["tau"] + st.segments[j]["len"] - 1
        ents += list(range(a, e - S["m"] + 2))
    D = [math.sqrt(np.mean([((F[a + r] - F[s["tau"] + r]) ** 2) @ GRID_H for r in range(2)])) for a in ents]
    assert abs(min(D) - s["dtrue_all"]) < 1e-12
    rep = sr["v44"]["s2"]
    assert rep["mode"] == "nofloor" and set(rep["by_N"]) >= {"all"} and rep["guard_hits"] == 0
    assert "cov" in sr["alpha"] and sr["alpha"]["cov"]["mode"] == "cov-len"
    # sigma_eps
    _main(BASE + ["--cfg", "noise_sd=0.4", "--sigma_eps", "true", "--kappa", "4", "--json", str(tmp / "s.json")])
    v = json.loads((tmp / "s.json").read_text(encoding="utf-8"))
    assert v["settings"]["sigma_eps"] == 0.4 and v["settings"]["fp_sigma"] == 0.4
    assert v["config"]["v44"]["sigma_eps_src"] == "true" and v["config"]["v44"]["noise_sd"] == 0.4
    assert v["streams"][0]["v44"]["s2"]["sigma_eps2_over_noise"] == 1.0
    _main(BASE + ["--kappa", "4", "--v44", "--steps", "--json", str(tmp / "t.json")])
    _main(BASE + ["--kappa", "4", "--sigma_eps", "0.2", "--steps", "--json", str(tmp / "u.json")])
    a, b = _load(tmp / "t.json"), _load(tmp / "u.json")
    assert json.dumps(a["streams"][0]["steps"]) == json.dumps(b["streams"][0]["steps"])
    assert a["config"]["v44"]["sigma_eps_src"] == "tuned" and b["config"]["v44"]["sigma_eps_src"] == "given"
    # --grid over s2 and sigma_eps
    out = _main(BASE + ["--kappa", "cov-len:4", "--grid", "s2=floor,nofloor,nofloor-df", "--priors", "distance"])
    assert out.count("s2 nofloor-df") >= 1
    return dict(queries=len(sr["steps"]))


def _variant_runs(tmp: Path, cond: str, cfg: list, seeds=(1020, 1021, 1022), nseg: int = 10):
    for v, opts in (("k4_floor", ["--kappa", "4", "--s2", "floor"]), ("covrange4_nofloor", ["--kappa", "cov-range:4",
                                                                                          "--s2", "nofloor"])):
        for s in seeds:
            _main(["--seeds", str(s), "--phase", "reset", "--particles", "16", "--n_segments", str(nseg), "--v44",
                   "--steps", "--priors", "distance", "all", "flat"] + cfg + opts
                  + ["--json", str(tmp / f"{cond}__{v}__s{s}.json")])


def _sv(args):
    with contextlib.redirect_stdout(io.StringIO()):
        return SV.main(args)


def _sv_fails(args, word):
    try:
        _sv(args)
    except SystemExit as e:
        assert word in str(e), (word, str(e))
        return str(e)
    raise AssertionError(f"accepted: {args}")


def _by_hand(d: Path, cond: str, fn: str, seeds, mask):
    """Per seed: (MAE distance, MAE flat, number of queries) on the queries q with mask(q) true."""
    out = {}
    for s in seeds:
        j = json.loads((d / f"{cond}__{fn}__s{s}.json").read_text(encoding="utf-8"))
        st = [q for x in j["streams"] for q in x["steps"] if mask(q)]
        e = [q["distance"]["err"] if q["distance"]["fired"] else q["err_local"] for q in st]
        out[s] = (float(np.mean(e)) if e else math.nan, float(np.mean([q["err_local"] for q in st])) if st else math.nan,
                  len(st))
    return out


def test_summary():
    tmp = Path(tempfile.mkdtemp())
    d = tmp / "runs"
    d.mkdir()
    _variant_runs(d, "H", [])
    with contextlib.redirect_stdout(io.StringIO()):
        assert SV.main(["--dir", str(d), "--seeds", "1020", "1021", "1022", "--out", str(tmp / "o")]) == 0
    rows = list(csv.DictReader(open(tmp / "o" / "summary.csv", encoding="utf-8")))
    md = (tmp / "o" / "tables.md").read_text(encoding="utf-8")
    assert "## H" in md and "(reference)" in md

    def row(var, src, split, metric):
        r = [x for x in rows if x["variant"] == var and x["source"] == src and x["split"] == split and x["metric"] == metric]
        assert len(r) == 1, (var, src, split, metric)
        return r[0]

    # MAE by hand: per seed, then mean
    per = {}
    for v in ("4/floor", "cov-range:4/nofloor"):
        fn = "k4_floor" if v == "4/floor" else "covrange4_nofloor"
        for s in (1020, 1021, 1022):
            j = json.loads((d / f"H__{fn}__s{s}.json").read_text(encoding="utf-8"))
            st = j["streams"][0]["steps"]
            e = [q["distance"]["err"] if q["distance"]["fired"] else q["err_local"] for q in st]
            per[(v, s)] = (float(np.mean(e)), float(np.mean([q["err_local"] for q in st])))
    for v in ("4/floor", "cov-range:4/nofloor"):
        m = np.mean([per[(v, s)][0] for s in (1020, 1021, 1022)])
        assert abs(float(row(v, "distance", "all", "mae")["mean"]) - m) < 6e-5
        dfl = np.mean([per[(v, s)][0] - per[(v, s)][1] for s in (1020, 1021, 1022)])
        assert abs(float(row(v, "distance-flat", "all", "diff_flat")["mean"]) - dfl) < 6e-5
    dr = np.mean([per[("cov-range:4/nofloor", s)][0] - per[("4/floor", s)][0] for s in (1020, 1021, 1022)])
    assert abs(float(row("cov-range:4/nofloor", "distance", "all", "diff_ref")["mean"]) - dr) < 6e-5
    assert row("cov-range:4/nofloor", "distance", "all", "diff_ref")["ref"] == "4/floor"
    # intervals by hand: the difference's t interval (2 df) of the per-seed differences (paired); the level's t interval
    # of the per-seed MAEs (between seeds); a normal interval or an unpaired one in their place is told apart
    from scipy.stats import t as tdist
    t2 = float(tdist.ppf(0.975, 2))
    dd = np.array([per[("cov-range:4/nofloor", s)][0] - per[("4/floor", s)][0] for s in (1020, 1021, 1022)])
    se = float(dd.std(ddof=1)) / math.sqrt(3)
    r_ = row("cov-range:4/nofloor", "distance", "all", "diff_ref")
    lo, hi, pv = float(r_["lo"]), float(r_["hi"]), float(r_["p"])
    assert abs(lo - (dd.mean() - t2 * se)) < 6e-5 and abs(hi - (dd.mean() + t2 * se)) < 6e-5
    assert abs(pv - 2.0 * float(tdist.sf(abs(dd.mean()) / se, 2))) < 6e-5
    assert (t2 - 1.959964) * se > 2e-4, "the per-seed differences do not tell a normal interval from the t interval"
    assert abs(hi - (dd.mean() + 1.959964 * se)) > 1e-4                       # a normal interval would fail above
    xa = np.array([per[("cov-range:4/nofloor", s)][0] for s in (1020, 1021, 1022)])
    xb = np.array([per[("4/floor", s)][0] for s in (1020, 1021, 1022)])
    se_u = math.sqrt(xa.var(ddof=1) / 3 + xb.var(ddof=1) / 3)                 # unpaired (Welch) standard error
    assert abs(se_u - se) * t2 > 2e-4 and abs(hi - (dd.mean() + t2 * se_u)) > 1e-4
    r_ = row("4/floor", "distance", "all", "mae")
    se_l = float(xb.std(ddof=1)) / math.sqrt(3)
    assert abs(float(r_["hi"]) - (xb.mean() + t2 * se_l)) < 6e-5 and abs(float(r_["lo"]) - (xb.mean() - t2 * se_l)) < 6e-5
    assert abs(float(r_["hi"]) - (xb.mean() + 1.959964 * se_l)) > 1e-4
    # query counts: the share of first visits matched counts first visits; the matched-only numbers count matched ones
    nf = nm = 0
    for s in (1020, 1021, 1022):
        st = json.loads((d / f"H__k4_floor__s{s}.json").read_text(encoding="utf-8"))["streams"][0]["steps"]
        nf += sum(q["visit"] == "first" for q in st)
        nm += sum(q["visit"] == "first" and q["matched"] for q in st)
    assert 0 < nm < nf
    assert row("4/floor", "distance", "first", "false_share")["n_queries"] == str(nf)
    for k in ("err_dist", "err_local", "diff", "dtrue_top"):
        assert row("4/floor", "distance", "first", f"false_{k}")["n_queries"] == str(nm)
    # seeds.csv; --compare between two conditions (a copy of H under another name: every difference 0)
    sr = list(csv.DictReader(open(tmp / "o" / "seeds.csv", encoding="utf-8")))
    x = [r for r in sr if r["variant"] == "4/floor" and r["seed"] == "1021" and r["split"] == "all"][0]
    assert abs(float(x["mae_distance"]) - per[("4/floor", 1021)][0]) < 2e-6
    dc = tmp / "cmp"
    shutil.copytree(d, dc)
    for p in list(dc.glob("H__*.json")):
        p.rename(dc / p.name.replace("H__", "G__", 1))
    with contextlib.redirect_stdout(io.StringIO()):
        SV.main(["--dir", str(d), str(dc), "--compare", "H:G", "--out", str(tmp / "oc")])
    rc = [r for r in csv.DictReader(open(tmp / "oc" / "summary.csv", encoding="utf-8")) if r["metric"] == "diff_cond"]
    assert rc and all(float(r["mean"]) == 0.0 for r in rc if r["mean"] != "")
    assert all(r["holm_note"] == "zero" and r["p_holm"] == "" for r in rc)          # zero tests leave the family
    assert "## H - G" in (tmp / "oc" / "tables.md").read_text(encoding="utf-8")
    # --compare: other stream options with the same queries are named; a changed theta* is refused
    for p in dc.glob("G__*.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        j["config"]["cfg"]["noise_sd"] = 0.3
        p.write_text(json.dumps(j), encoding="utf-8")
    _sv(["--dir", str(d), str(dc), "--compare", "H:G", "--out", str(tmp / "oc2")])
    assert "Stream options differ" in (tmp / "oc2" / "tables.md").read_text(encoding="utf-8")
    p = dc / "G__covrange4_nofloor__s1021.json"
    j = json.loads(p.read_text(encoding="utf-8"))
    j["streams"][0]["steps"][5]["theta_star"] += 1e-9
    p.write_text(json.dumps(j), encoding="utf-8")
    _sv_fails(["--dir", str(d), str(dc), "--compare", "H:G", "--out", str(tmp / "oc3")], "not the same streams")
    # Holm and the families: a zero test leaves, a bit-identical test counts once
    h = SV.holm([0.01, 0.04, 0.03, float("nan")])
    assert abs(h[0] - 0.03) < 1e-12 and abs(h[2] - 0.06) < 1e-12 and abs(h[1] - 0.06) < 1e-12 and math.isnan(h[3])
    st = dict(a=dict(p=0.01), b=dict(p=0.01), c=dict(p=1.0, zero=True), d=dict(p=0.04), e=dict(p=float("nan")))
    res, m, text = SV.family(list(st), st, dict(a="x", b="x", c="c", d="d", e="e"))
    assert m == 2 and abs(res["a"][0] - 0.02) < 1e-12 and res["b"] == (res["a"][0], "identical to a")
    assert math.isnan(res["c"][0]) and res["c"][1] == "zero" and abs(res["d"][0] - 0.04) < 1e-12
    assert math.isnan(res["e"][0]) and "zero (left out): c" in text and "b identical to a" in text
    # a copied variant (bit-identical per-query results, other label) counts once in every family
    di = tmp / "ident"
    shutil.copytree(d, di)
    for s in (1020, 1021, 1022):
        j = json.loads((d / f"H__k4_floor__s{s}.json").read_text(encoding="utf-8"))
        j["config"]["v44"]["s2"] = "nofloor-df"
        (di / f"H__k4copy__s{s}.json").write_text(json.dumps(j), encoding="utf-8")
    _sv(["--dir", str(di), "--out", str(tmp / "oi")])
    ri = list(csv.DictReader(open(tmp / "oi" / "summary.csv", encoding="utf-8")))
    mdi = (tmp / "oi" / "tables.md").read_text(encoding="utf-8")
    assert "4/nofloor-df identical to 4/floor" in mdi and "m = " in mdi

    def rowi(var, src, split, metric):
        r = [x for x in ri if x["variant"] == var and x["source"] == src and x["split"] == split and x["metric"] == metric]
        assert len(r) == 1, (var, src, split, metric)
        return r[0]

    a_, c_ = rowi("4/floor", "distance-flat", "all", "diff_flat"), rowi("4/nofloor-df", "distance-flat", "all", "diff_flat")
    assert c_["holm_note"] == "identical to 4/floor" and c_["p_holm"] == a_["p_holm"]
    assert a_["holm_m"] == row("4/floor", "distance-flat", "all", "diff_flat")["holm_m"]    # the copy does not count
    z = rowi("4/nofloor-df", "distance", "all", "diff_ref")
    assert z["holm_note"] == "zero" and z["p_holm"] == "" and float(z["mean"]) == 0.0
    # cov alphas of the expected seeds only; cells with fewer seeds say so (below, --allow_missing)
    _sv(["--dir", str(d), "--seeds", "1020", "1021", "--out", str(tmp / "os")])
    rs = list(csv.DictReader(open(tmp / "os" / "summary.csv", encoding="utf-8")))
    fw = []
    for s in (1020, 1021):
        j = json.loads((d / f"H__covrange4_nofloor__s{s}.json").read_text(encoding="utf-8"))
        fw += [x["alpha"]["cov"]["full_window"]["alpha_mean"] for x in j["streams"]
               if x["alpha"]["cov"]["full_window"]["alpha_mean"] is not None]
    r = [x for x in rs if x["variant"] == "cov-range:4/nofloor" and x["metric"] == "cov_alpha_full"]
    assert len(r) == 1 and r[0]["n_queries"] == str(len(fw)) and r[0]["n_seeds"] == "2"
    assert (r[0]["mean"] == "") if not fw else abs(float(r[0]["mean"]) - float(np.mean(fw))) < 6e-5
    # jobs check: every job x seed of <dir>/jobs.txt has its JSON (a .part is in progress)
    dj = tmp / "jobs"
    shutil.copytree(d, dj)
    (dj / "jobs.txt").write_text("# header\nH__k4_floor|--kappa 4\nH__covrange4_nofloor|--kappa cov-range:4\n\n"
                                 "H__gone|--kappa 0\n", encoding="utf-8")
    (dj / "H__gone__s1021.json.part").write_text("", encoding="utf-8")
    e = _sv_fails(["--dir", str(dj), "--seeds", "1020", "1021", "1022", "--out", str(tmp / "oj")], "missing")
    assert "H__gone__s1020.json" in e and "H__gone__s1022.json" in e and "H__k4_floor" not in e
    _sv(["--dir", str(dj), "--seeds", "1020", "1021", "1022", "--allow_missing", "--out", str(tmp / "oj")])
    mj = (tmp / "oj" / "tables.md").read_text(encoding="utf-8")
    assert "9 JSONs expected; MISSING 3" in mj and "in progress, .part: H__gone__s1021.json" in mj
    # no revisit (no_reuse): split sim / nosim by dtrue_all <= 0.45, by hand
    dn = tmp / "nr"
    dn.mkdir()
    _variant_runs(dn, "N", ["--cfg", "no_reuse=0.45"], seeds=(1020, 1021))
    _sv(["--dir", str(dn), "--out", str(tmp / "on")])
    rn = list(csv.DictReader(open(tmp / "on" / "summary.csv", encoding="utf-8")))
    mdn = (tmp / "on" / "tables.md").read_text(encoding="utf-8")
    assert "### N: split sim" in mdn and "### N: split nosim" in mdn and "short_late" not in mdn
    for sp, f in (("sim", lambda q: q["dtrue_all"] <= SV.DSIM), ("nosim", lambda q: q["dtrue_all"] > SV.DSIM)):
        bh = _by_hand(dn, "N", "k4_floor", (1020, 1021), f)
        x = [r for r in rn if r["variant"] == "4/floor" and r["split"] == sp and r["metric"] == "mae"
             and r["source"] == "distance"][0]
        assert int(x["n_queries"]) == sum(v[2] for v in bh.values()) > 0
        assert abs(float(x["mean"]) - np.mean([v[0] for v in bh.values()])) < 6e-5
        y = [r for r in rn if r["variant"] == "4/floor" and r["split"] == sp and r["metric"] == "diff_flat"
             and r["source"] == "distance-flat"][0]
        assert abs(float(y["mean"]) - np.mean([v[0] - v[1] for v in bh.values()])) < 6e-5
    # cycle [2, 2, 2] with 12 segments (super-cycle 8): short_late / long_late and short - long, by hand
    dy = tmp / "cyc"
    dy.mkdir()
    _variant_runs(dy, "C", ["--cfg", "cycle=[2,2,2]"], seeds=(1020, 1021), nseg=12)
    _sv(["--dir", str(dy), "--out", str(tmp / "oy")])
    ry = list(csv.DictReader(open(tmp / "oy" / "summary.csv", encoding="utf-8")))
    mdy = (tmp / "oy" / "tables.md").read_text(encoding="utf-8")
    assert "### C: split short_late" in mdy and "short-lag - long-lag" in mdy and "split sim" not in mdy
    bs = _by_hand(dy, "C", "k4_floor", (1020, 1021), lambda q: q["vkind"] == "short" and q["seg"] >= 8)
    bl = _by_hand(dy, "C", "k4_floor", (1020, 1021), lambda q: q["vkind"] == "long" and q["seg"] >= 8)
    assert all(bs[s][2] > 0 and bl[s][2] > 0 for s in (1020, 1021))
    x = [r for r in ry if r["variant"] == "4/floor" and r["split"] == "short_late-long_late"
         and r["metric"] == "diff_short_long" and r["source"] == "distance"][0]
    assert abs(float(x["mean"]) - np.mean([bs[s][0] - bl[s][0] for s in (1020, 1021)])) < 6e-5
    x = [r for r in ry if r["variant"] == "4/floor" and r["split"] == "short_late" and r["metric"] == "mae"
         and r["source"] == "flat"][0]
    assert int(x["n_queries"]) == sum(bs[s][2] for s in (1020, 1021))
    # refusals: missing seed, incompatible configuration, a seed twice
    (d / "H__k4_floor__s1022.json").rename(tmp / "moved.json")
    for args, word in ((["--dir", str(d), "--seeds", "1020", "1021", "1022"], "missing"),):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                SV.main(args + ["--out", str(tmp / "o2")])
            raise AssertionError("missing seed accepted")
        except SystemExit as e:
            assert word in str(e)
    with contextlib.redirect_stdout(io.StringIO()):
        SV.main(["--dir", str(d), "--seeds", "1020", "1021", "1022", "--allow_missing", "--out", str(tmp / "o3")])
    m3 = (tmp / "o3" / "tables.md").read_text(encoding="utf-8")
    assert "MISSING" in m3 and "(2/3 seeds)" in m3
    # with a seed missing on the reference side, variant - reference counts the queries of the paired seeds only
    r3 = [x for x in csv.DictReader(open(tmp / "o3" / "summary.csv", encoding="utf-8"))
          if x["variant"] == "cov-range:4/nofloor" and x["split"] == "all" and x["source"] == "distance"]
    nall = [x for x in r3 if x["metric"] == "mae"][0]["n_queries"]
    xr = [x for x in r3 if x["metric"] == "diff_ref"][0]
    npair = sum(len(json.loads((d / f"H__covrange4_nofloor__s{s}.json").read_text(encoding="utf-8"))["streams"][0]["steps"])
                for s in (1020, 1021))
    assert xr["n_seeds"] == "2" and xr["n_queries"] == str(npair) and int(nall) > npair
    shutil.move(str(tmp / "moved.json"), str(d / "H__k4_floor__s1022.json"))
    d2 = tmp / "bad"
    d2.mkdir()
    _variant_runs(d2, "H", ["--cfg", "noise_sd=0.4"], seeds=(1020,))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            SV.main(["--dir", str(d), str(d2), "--out", str(tmp / "o4")])
        raise AssertionError("incompatible configurations accepted")
    except SystemExit as e:
        assert "another configuration" in str(e)
    # run settings shared by every seed, variant and condition: particles, gate, horizon, tuned settings
    for name, edit in (("S__k4_floor__s1020.json", lambda j: j["config"].update(particles=32)),
                       ("H__k4_floor__s1023.json", lambda j: j["config"].update(particles=32)),
                       ("S__k4_floor__s1021.json", lambda j: j["config"].update(gate=True)),
                       ("S__k4_floor__s1022.json", lambda j: j["config"].update(horizon=2)),
                       ("S__covrange4_nofloor__s1020.json", lambda j: j["settings"].update(eps=0.5)),
                       ("S__covrange4_nofloor__s1021.json", lambda j: j["settings"].update(tuned="other.json"))):
        dx = tmp / f"set_{name}"
        dx.mkdir()
        j = json.loads((d / "H__k4_floor__s1020.json").read_text(encoding="utf-8"))
        edit(j)
        (dx / name).write_text(json.dumps(j), encoding="utf-8")
        _sv_fails(["--dir", str(d), str(dx), "--out", str(tmp / "o6")], "run settings differ")
    d3 = tmp / "dup"
    d3.mkdir()
    shutil.copy(d / "H__k4_floor__s1020.json", d3 / "H__k4_floor__s1020.json")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            SV.main(["--dir", str(d), str(d3), "--out", str(tmp / "o5")])
        raise AssertionError("seed twice accepted")
    except SystemExit as e:
        assert "twice" in str(e)
    return dict(rows=len(rows))


def test_launcher():
    p = ROOT / "figs" / "recall" / "logs" / "s02_v44_run.sh"
    b = p.read_bytes()
    assert b"\r" not in b, "CRLF in the launcher"
    bash = shutil.which("bash")
    if bash:
        assert subprocess.run([bash, "-n", str(p)]).returncode == 0
    n = {}
    for j in ("batch1", "batch2_noise", "batch2_noncyclic", "batch2_cycle"):
        f = ROOT / "figs" / "recall" / "logs" / f"s02_v44_{j}.jobs"
        lines = [x for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        names = [x.split("|")[0] for x in lines]
        assert len(set(names)) == len(names) and all("__" in x for x in names)
        n[j] = len(lines)
    return n


if __name__ == "__main__":
    for f in (test_defaults, test_cov_len, test_s2, test_generator, test_trend, test_cycle, test_fields, test_summary,
              test_launcher):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
