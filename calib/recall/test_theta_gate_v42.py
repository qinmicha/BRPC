"""Checks of the v4.2 screen (opt-in): the tempered coverage gate of the particle fuser (theta_fuse_pf,
ParticleThetaFuser(kappa)) and the three-layer prior sources, intervals and reports of the fast screen
(quick_theta_screen; workdoc section "v4.2 screen").
    python -m calib.recall.test_theta_gate_v42          (about a minute)

1. defaults unchanged: digests of the fuser with kappa None (gate on / off: stored batches, smoothed laws, search-step
   priors and filters of a synthetic stream), of the screen's JSON (short real stream: gate auto, gate off, horizon 6)
   and of its printed tables (one seed; three seeds with --by_n --per_seed; a --grid), all pinned before the v4.2
   change (with numpy 2.4.6 and scipy 1.17.1; skipped with a note under other versions);
2. alpha_t on batches reaching 1 / 2 / 3 / 4 quarters for kappa 0, 0.5, 1, 2, 4, inf (a full batch always 1); the stored
   batch and log L_t (alpha_t log L_t exactly; alpha_t = 0: stored as a gated batch); invalid kappa / alpha refused;
3. kappa = 0 is the gate off and kappa = inf the gate on, bit for bit: fuser (stored batches, smoothed laws, search-step
   priors and filters; also alpha passed with every batch) and every query of the screen (stream number, history,
   estimates, intervals, the independent stream);
4. tempering is exact everywhere: a fuser whose log likelihood is alpha_t times the ungated one (an independent route)
   gives the tempered fuser's smoothed laws and search-step filters to the last digit; a one-batch filter has the
   weights of L_t^alpha_t;
5. three-layer weights (w_rec + w_pop + w_0 = 1; match / no match; the vh formula), mix_layers, and the particle count
   of every layer: floor or ceil of M times its weight (one systematic draw);
6. real stream with the tempered gate: pop-fallback = distance where the grid rule matches and = all-always (all
   history at every query) where it does not, to the last digit (estimate and interval); three-layer:0 = pop-fallback;
   three-layer:<w> and three-layer-vh layer weights and set sizes; vh = pop-fallback where V = 0; pop-only =
   all-always at every query;
7. truth isolation: another truth (theta*, regime labels, true curves, phi, phases) changes no estimate or interval of
   a non-oracle source (tempered gate, also the gate on), and does change the alpha-oracle's (flagged oracle);
   alpha-oracle weights = 1{b_I < thr} on the batches whose interval is not [0, 1];
8. coverage statistic: wquantile on synthetic weighted particles (also a normal law), cov90 / width over all queries
   (local interval where a source does not fire) and where it fires, pop-fallback - P and its t interval over seeds;
9. command line: --kappa values and refusals (negative, nan, given, --gate with --kappa, unknown or out-of-range
   three-layer names), --grid kappa=0,inf equals --gate off / on for every v4.1 number, --kappa with --horizon 6 and
   --by_n, the "all queries" block, the alpha-oracle flags every source, JSON version and config;
10. exact labels: the documented labels unchanged; every label reads back as its value (no %g rounding), so
   --grid kappa=1.000001,1.000002 runs two distinct values, three-layer:0.9800001 is refused against 1 - w_flat = 0.98
   and kappa 1.000001 runs apart from 1; a value given twice in --grid kappa is refused;
11. the alpha-oracle in --grid: every series table title carries the note, every oracle row is marked [ORACLE] (only
   the oracle rows of a mixed grid), the headers and rows of its per-run blocks are flagged, the grid JSON has one
   oracle flag per value (none in a v4.1 grid);
12. three-layer weights against the tuned w_flat before any run (a tuned file with w_flat = 0.8 or 1.2): the default
   list (three-layer:0.3 would have w_rec = -0.1), listed sources and --grid_cols refused before the first stream,
   valid ones and v4.1 runs accepted; layer_weights refuses a negative weight.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import math
import re
import tempfile
import time
from pathlib import Path

import numpy as np
import scipy

from . import quick_theta_screen as Q
from .multiregime import make_stream, projection_bias
from .oracle import select_all
from .predictive import wquantile
from .theta_fuse_pf import ParticleThetaFuser, coverage_alpha, norm_w, parse_kappa, quarters

S = Q.load_settings()
W0 = S["wflat"]
CFG = dict(K=5, n_segments=16)
M = 32
INF = float("inf")
PINNED_WITH = ("2.4.6", "1.17.1")          # numpy, scipy of the pinned digests
PIN = dict(
    fuser_gate_on="4f3d0673e6442abfd046500418b08eca37129ece2f27fd8b82c9546c16467331",
    fuser_gate_off="534d29f654ef7ad8483748a4c328800e5d5e8dd3288aba4cf3bf9fd703b5a846",
    screen_auto="d2c5ec2e01d866288148a75c2698c37677fad2fbe767d65d2799f90be15d1125",
    screen_off="04e3306dfef6ee9011c3af860bcaad4cfc01e804e1310fe650da5650e6b00c38",
    screen_h6="7cf05193b636cf20c54d697d3d9e8c4d9b20e394f734522cd162be4b26186126",
    print_one="38614e8e373a883e4fd32883c96ca32c816c3de609b3e5502a3b8516b84b064f",
    print_seeds="b9e5fc5606507c49025b61baa89096589d3a61df5dc3724e8d918950b1981b9e",
    print_grid="c8ab52e06c75e97bf59dd89ecd8c8a6361f09395bd7f7bcf681a2d207d9608c8")
V41 = ["distance", "top1", "random-k", "all", "all-always", "flat", "flat-informed", "oracle-k", "obs", "ind-all"]
V42 = list(Q.V42_SOURCES)
BASE = ["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "12"]     # short CLI runs
_STREAMS = {}


def _stream(seed=3, **kw):
    key = (seed, tuple(sorted(kw.items())))
    if key not in _STREAMS:
        _STREAMS[key] = make_stream(seed, Q.make_cfg(dict(CFG, phase_mode="reset", **kw)))
    return _STREAMS[key]


def _js(x) -> str:
    return json.dumps(Q._clean(x), sort_keys=True)


def _main(args) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert Q.main(args) == 0
    return buf.getvalue()


def _refused(args, word=None) -> str:
    """Q.main(args) must stop with SystemExit (word in its message); returns what it printed before."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            Q.main(args)
    except SystemExit as e:
        assert word is None or word in str(e), (args, str(e))
        return out.getvalue()
    raise AssertionError(f"{args} accepted")


def _load(path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d.pop("argv")
    for r in d.get("grid", {}).get("runs", [d]):
        for s in r["streams"]:
            s.pop("seconds")
    return d


# ------------------------------------------------------------------------------------------------ synthetic fuser
def _batches():
    """14 batches (theta 1.2.. then 2.1); partial inputs at t = 3, 10 ([0, 0.5]), 5 ([0, 0.25]), 12 ([0.25, 1])."""
    rng = np.random.default_rng(3)
    out = []
    for t in range(14):
        th = 1.2 + 0.015 * t if t < 8 else 2.1
        if t in (3, 10):
            x = rng.uniform(0, 0.5, 6)
        elif t == 5:
            x = rng.uniform(0, 0.25, 5)
        elif t == 12:
            x = rng.uniform(0.25, 1.0, 7)
        else:
            x = (np.arange(10) + rng.uniform(0, 1, 10)) / 10
        out.append((x, np.sin(5 * th * x) + 5 * x + 0.3 * x * (1 - x) + 0.2 * rng.standard_normal(len(x))))
    return out


CASES = ((8, 8, [0, 2], [0.7, 0.3], False), (8, 13, [0, 2, 4], [0.5, 0.3, 0.2], False), (8, 11, [1], [1.0], True),
         (0, 5, [9, 10], [0.4, 0.6], False))


def _outputs(cls=ParticleThetaFuser, alphas=None, **kw) -> dict:
    """Bytes of every output of a fuser on the synthetic stream: stored batches, smoothed laws (two segments) and the
    search-step prior and filter of four queries (generators of their own)."""
    pf = cls(0.2, q=0.05, hazard=0.02, M=64, seed=(2, 7), **kw)
    for t, (x, y) in enumerate(_batches()):
        if alphas is None:
            pf.add_batch(x, y)
        else:
            pf.add_batch(x, y, alpha=alphas[t])
    data = [b"None" if d is None else np.concatenate([d[0], d[1], [d[2]]]).tobytes() for d in pf.data]
    pf.close_segment(0, 7)
    pf.close_segment(8, 13)
    smo = [pf.smo[b][j].tobytes() for b in range(14) for j in (0, 1)]
    qry = []
    for (tau, t, ents, qs, flat) in CASES:
        r = np.random.default_rng([5, tau, t])
        th0, src = pf.prior_sample(ents, qs, 0.02, flat, 64, r)
        th, w, d = pf.filter_from(th0, tau, t, r)
        qry += [np.asarray(a, float).tobytes() for a in (th0, src.astype(float), th, w, [d["ess_min"], d["jump_frac_mean"]])]
    return dict(data=data, smo=smo, query=qry, pf=pf)


def _digest(o: dict) -> str:
    h = hashlib.sha256()
    for b in o["data"] + o["smo"] + o["query"]:
        h.update(b)
    return h.hexdigest()


def _same(a: dict, b: dict, keys=("data", "smo", "query")) -> bool:
    return all(a[k] == b[k] for k in keys)


def _pinned() -> bool:
    return (np.__version__, scipy.__version__) == PINNED_WITH


def _screen_digest(extra) -> str:
    js = Path(tempfile.mkdtemp()) / "pin.json"
    _main(["--seeds", "3", "--phase", "reset", "--particles", "32", "--K", "5", "--n_segments", "16", "--steps",
           "--json", str(js)] + list(extra))
    d = json.loads(js.read_text(encoding="utf-8"))
    d.pop("argv")
    for s in d["streams"]:
        s.pop("seconds")
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def _print_digest(args: str) -> str:
    return hashlib.sha256(re.sub(r"\d+\.\d s", "X s", _main(args.split())).encode()).hexdigest()


# ------------------------------------------------------------------------------------------------------------ tests
def test_defaults():
    got = dict(fuser_gate_on=_digest(_outputs(gate=True)), fuser_gate_off=_digest(_outputs(gate=False)),
               screen_auto=_screen_digest([]), screen_off=_screen_digest(["--gate", "off"]),
               screen_h6=_screen_digest(["--horizon", "6", "--priors", "random-k", "top1"]),
               print_one=_print_digest("--seeds 3 --phase reset --particles 32 --K 5 --n_segments 16"),
               print_seeds=_print_digest("--seeds 3 4 5 --phase reset --particles 16 --K 4 --n_segments 10 --by_n "
                                         "--per_seed --priors random-k top1 obs"),
               print_grid=_print_digest("--seeds 3 4 5 --phase reset --particles 16 --K 4 --n_segments 10 "
                                        "--grid lam=0,0.5 --priors random-k top1"))
    # kappa=None explicitly is the default constructor
    assert _same(_outputs(gate=True, kappa=None), _outputs(gate=True))
    if not _pinned():
        return f"SKIPPED the pinned digests (pinned with numpy {PINNED_WITH[0]}, scipy {PINNED_WITH[1]}; here " \
               f"{np.__version__}, {scipy.__version__})"
    bad = [k for k in PIN if got[k] != PIN[k]]
    assert not bad, f"default outputs changed: {bad}"
    return dict(pinned=len(PIN))


def test_alpha():
    xs = {1: np.array([0.1, 0.2, 0.05]), 2: np.array([0.1, 0.3, 0.4]), 3: np.array([0.3, 0.6, 0.7, 0.99]),
          4: np.array([0.0, 0.3, 0.6, 0.99, 1.0])}
    for nq, x in xs.items():
        assert quarters(x) == nq, (nq, x)
    assert quarters(np.array([1.0, 0.8])) == 1                 # 1.0 is in the last quarter (the gate's clip)
    for k in (0, 0.5, 1, 2, 4, INF):
        for nq, x in xs.items():
            want = 1.0 if nq == 4 else (0.0 if k == INF else (nq / 4.0) ** k)
            assert coverage_alpha(x, k) == want, (k, nq)
    assert coverage_alpha(xs[1], 0.5) == 0.5 and coverage_alpha(xs[2], 2) == 0.25 and coverage_alpha(xs[3], INF) == 0.0
    assert coverage_alpha(xs[3], 0) == 1.0 and coverage_alpha(xs[4], INF) == 1.0
    # the stored batch and log L_t of a tempered fuser against the ungated one
    off = _outputs(gate=False)["pf"]
    th = np.linspace(0.0, 3.0, 41)
    n_part = 0
    for k in (0.5, 2.0, INF):
        pf = _outputs(kappa=k)["pf"]
        for t, (x, _) in enumerate(_batches()):
            a = coverage_alpha(x, k)
            assert pf.alphas[t] == a and pf.alpha_of(t) == a
            if a == 0.0:
                assert pf.data[t] is None and np.all(pf.loglik(t, th) == 0.0)
                continue
            assert all(np.array_equal(u, v) for u, v in zip(pf.data[t], off.data[t]))
            want = off.loglik(t, th) if a == 1.0 else a * off.loglik(t, th)
            assert np.array_equal(pf.loglik(t, th), want), (k, t)
            n_part += a < 1.0
    assert n_part == 8                                          # 4 partial batches, kappa 0.5 and 2
    # refusals
    for bad in (-1, -0.5, float("nan"), True, "x", [1]):
        try:
            ParticleThetaFuser(0.2, kappa=bad)
        except ValueError:
            continue
        raise AssertionError(f"kappa={bad!r} accepted")
    assert parse_kappa("inf") == INF and parse_kappa("0.5") == 0.5 and parse_kappa("given") == "given"
    for f in (lambda: ParticleThetaFuser(0.2, gate=True, kappa=1.0),
              lambda: ParticleThetaFuser(0.2).add_batch(xs[4], xs[4], alpha=0.5),
              lambda: ParticleThetaFuser(0.2, kappa="given").add_batch(xs[4], xs[4]),
              lambda: ParticleThetaFuser(0.2, kappa="given").add_batch(xs[4], xs[4], alpha=1.5),
              lambda: ParticleThetaFuser(0.2, kappa="given").add_batch(xs[4], xs[4], alpha=float("nan"))):
        try:
            f()
        except ValueError:
            continue
        raise AssertionError("accepted")


def test_kappa_ends():
    on, off = _outputs(gate=True), _outputs(gate=False)
    assert _same(_outputs(kappa=0), off) and _same(_outputs(kappa=0.0), off)
    assert _same(_outputs(kappa=INF), on) and _same(_outputs(kappa="inf"), on)
    full = [float(quarters(x) == 4) for x, _ in _batches()]
    assert _same(_outputs(kappa="given", alphas=[1.0] * 14), off)
    assert _same(_outputs(kappa="given", alphas=full), on)
    assert not _same(_outputs(kappa=1.0), off) and not _same(_outputs(kappa=1.0), on)
    # the screen: every query (stream number, history, estimates, intervals; also the independent stream)
    st = _stream()
    pr = V41 + V42
    out = {}
    for g, k in ((False, 0.0), (True, INF)):
        a = Q.screen_stream(3, st.cfg, g, M, 3, S, pr, stream=st, v42=True)
        b = Q.screen_stream(3, st.cfg, not g, M, 3, S, pr, stream=st, kappa=k)   # gate is not read with kappa
        assert a["sid"] == b["sid"] and _js(a["steps"]) == _js(b["steps"]), f"kappa={k} differs from gate={g}"
        assert b["alpha"]["min_full"] == 1.0 and b["alpha"]["mean_partial"] == (1.0 if k == 0 else 0.0)
        out[k] = a
    assert out[0.0]["sid"] != out[INF]["sid"]
    return dict(queries=len(out[0.0]["steps"]))


class _Ref(ParticleThetaFuser):
    """Gate off; log likelihood = A[t] times the ungated one (an independent route to the tempered likelihood)."""
    A = None

    def loglik(self, t, th):
        return self.A[t] * super().loglik(t, th)


def test_exact():
    for k in (0.5, 1.0, 3.0):
        _Ref.A = [coverage_alpha(x, k) for x, _ in _batches()]
        assert _same(_outputs(cls=_Ref), _outputs(kappa=k), ("smo", "query")), k
    pf, off = _outputs(kappa=0.5)["pf"], _outputs(gate=False)["pf"]
    th0 = np.linspace(0.0, 3.0, 64)
    for t in (3, 5, 12):
        _, w, _ = pf.filter_from(th0, t, t, np.random.default_rng(0))
        a = coverage_alpha(_batches()[t][0], 0.5)
        assert 0.0 < a < 1.0 and np.array_equal(w, norm_w(a * off.loglik(t, th0)))
        _, w1, _ = off.filter_from(th0, t, t, np.random.default_rng(0))
        assert ess(w) > ess(w1)                                 # a flatter likelihood


def ess(w):
    return 1.0 / float(np.dot(w, w))


def test_layers():
    for kind, w, v0 in (("tl", 0.0, None), ("tl", 0.1, None), ("tl", 0.3, None), ("vh", 0.0, 0.01), ("vh", 0.2, 0.01)):
        for V in (0.0, 0.004, 0.01, 0.3):
            assert Q.layer_weights(kind, w, v0, False, W0, V) == (0.0, 1.0 - W0)
            wr, wp = Q.layer_weights(kind, w, v0, True, W0, V)
            assert wr >= 0.0 and wp >= 0.0 and abs(wr + wp + W0 - 1.0) < 1e-15
            if kind == "tl":
                assert (wr, wp) == (1.0 - W0 - w, w)
            else:
                assert wr == (1.0 - W0 - w) / (1.0 + V / v0)
                if V == 0.0:
                    assert wr == 1.0 - W0 - w and abs(wp - w) < 1e-15 and (wp == 0.0) == (w == 0.0)
                if V == v0:
                    assert abs(wr - (1.0 - W0 - w) / 2.0) < 1e-15
    rec = (np.array([3, 5]), np.array([0.6, 0.4]))
    pop = select_all(6, np.arange(6))
    assert Q.mix_layers(rec, pop, 0.98, 0.0) is rec and Q.mix_layers(rec, pop, 0.0, 0.98) is pop
    pos, w = Q.mix_layers(rec, pop, 0.68, 0.3)
    assert list(pos) == [3, 5, 0, 1, 2, 3, 4, 5] and abs(w.sum() - 1.0) < 1e-15
    assert abs(w[:2].sum() - 0.68 / 0.98) < 1e-15 and np.allclose(w[2:], 0.3 / 0.98 / 6)
    # particle counts per layer: floor or ceil of M times the layer weight
    pf = _outputs(gate=False)["pf"]
    ents = np.arange(14)
    rp, rq = np.array([2, 5, 9]), np.array([0.5, 0.3, 0.2])
    n = 0
    for name in ("three-layer:0.1", "three-layer:0.3", "three-layer:0.55"):
        kind, wl, v0 = Q.layer_params(name)
        wr, wp = Q.layer_weights(kind, wl, v0, True, W0)
        pos, w = Q.mix_layers((rp, rq), select_all(14, np.arange(14)), wr, wp)
        for MM in (37, 64, 1000):
            for s in range(40):
                _, src = pf.prior_sample(ents[pos], w, W0, False, MM, np.random.default_rng([9, s]))
                cnt = (int((src < 3).sum()), int(((src >= 3) & (src < 17)).sum()), int((src == 17).sum()))
                for c, lw in zip(cnt, (wr, wp, W0)):
                    assert math.floor(MM * lw - 1e-9) <= c <= math.ceil(MM * lw + 1e-9), (name, MM, cnt)
                n += 1
    return dict(draws=n)


def test_sources():
    st = _stream()
    pr = ["distance", "all", "all-always", "flat", "pop-fallback", "three-layer:0.1", "three-layer:0.3", "pop-only",
          "three-layer-vh:0.01", "three-layer-vh:0.01:0.1", "three-layer:0"]
    r = Q.screen_stream(3, st.cfg, False, M, 3, S, pr, stream=st, kappa=1.0)
    key = ("fired", "est", "lo", "hi", "k")
    n_m = n_u = n_v0 = 0
    for q in r["steps"]:
        matched, nc, kg = q["k_grid"] > 0, q["n_cand"], q["k_grid"]
        pf = q["pop-fallback"]
        ref = q["distance"] if matched else q["all-always"]
        assert _js([pf[k] for k in key]) == _js([ref[k] for k in key]), q["t"]
        assert (pf["w_rec"], pf["w_pop"]) == ((1.0 - W0, 0.0) if matched else (0.0, 1.0 - W0))
        assert _js([q["three-layer:0"][k] for k in key]) == _js([pf[k] for k in key])
        assert _js([q["pop-only"][k] for k in key]) == _js([q["all-always"][k] for k in key])
        for w in (0.1, 0.3):
            d = q[f"three-layer:{w:g}"]
            assert d["fired"] and (d["w_rec"], d["w_pop"]) == ((1.0 - W0 - w, w) if matched else (0.0, 1.0 - W0))
            assert d["k"] == (kg + nc if matched else nc)
        for name, w in (("three-layer-vh:0.01", 0.0), ("three-layer-vh:0.01:0.1", 0.1)):
            d = q[name]
            if not matched:
                assert (d["w_rec"], d["w_pop"]) == (0.0, 1.0 - W0) and math.isnan(d["V"])
                continue
            assert d["V"] >= 0.0 and d["w_rec"] == (1.0 - W0 - w) / (1.0 + d["V"] / 0.01)
            assert abs(d["w_rec"] + d["w_pop"] + W0 - 1.0) < 1e-15
            if kg == 1:
                assert d["V"] == 0.0
            if d["V"] == 0.0 and w == 0.0:
                assert _js([d[k] for k in key]) == _js([pf[k] for k in key])
                n_v0 += 1
        for p in pr:
            assert not q[p]["fired"] or 0.0 <= q[p]["lo"] <= q[p]["hi"] <= 3.0, (p, q["t"])
        n_m += matched
        n_u += not matched
    assert n_m and n_u and n_v0, (n_m, n_u, n_v0)
    return dict(matched=n_m, unmatched=n_u, vh_equal=n_v0)


def _other_truth(st):
    sp = copy.deepcopy(st)
    K = max(b["reg"] for b in sp.batches) + 1
    for i, b in enumerate(sp.batches):          # data (x, y), input intervals and segments unchanged
        b["th"] = float(b["th"]) + 0.2 * math.sin(0.7 * i)
        b["reg"] = (int(b["reg"]) + 1 + i % 2) % K
        b["phi"] = tuple(1.05 * float(v) for v in b["phi"])
        b["f"] = np.asarray(b["f"]) + 0.3
        b["phase"] = int(b["phase"]) + 1
    sp.f_grid = np.asarray(sp.f_grid) + 0.3
    for s in sp.segments:
        s["reg"] = (int(s["reg"]) + 1) % K
    return sp


def test_isolation():
    st = _stream()
    sp = _other_truth(st)
    pr = V41 + V42 + ["oracle-1", "random-k-x"]
    orc = {p for p in pr if Q.src_info(p)[1]}
    keys = ("fired", "est", "lo", "hi", "k", "w_rec", "w_pop", "V")
    changed = set()
    for k in (1.0, INF):
        a = Q.screen_stream(3, st.cfg, False, M, 3, S, pr, stream=st, kappa=k)
        b = Q.screen_stream(3, st.cfg, False, M, 3, S, pr, stream=sp, kappa=k)
        for qa, qb in zip(a["steps"], b["steps"]):
            assert _js([qa[x] for x in ("est_local", "lo_local", "hi_local", "skipped", "k_grid", "k_obs")]) == \
                _js([qb[x] for x in ("est_local", "lo_local", "hi_local", "skipped", "k_grid", "k_obs")])
            for p in pr:
                if _js([qa[p].get(x) for x in keys]) != _js([qb[p].get(x) for x in keys]):
                    assert p in orc, f"{p} reads the truth (kappa={k})"
                    changed.add(p)
    assert changed
    # the alpha-oracle reads the truth: its weights, and with them the estimates of every source, change
    oa = Q.oracle_alphas(st, 0.05)
    pb = projection_bias(st)
    assert len(pb["t"]) and np.array_equal(oa[pb["t"]], (pb["b_I"] < 0.05).astype(float))
    rest = np.setdiff1d(np.arange(len(st.batches)), pb["t"])
    assert np.all(oa[rest] == 1.0) and 0.0 < oa[pb["t"]].mean() < 1.0
    a = Q.screen_stream(3, st.cfg, False, M, 3, S, ["distance", "all", "flat"], stream=st, kappa=("alpha-oracle", 0.05))
    b = Q.screen_stream(3, st.cfg, False, M, 3, S, ["distance", "all", "flat"], stream=sp, kappa=("alpha-oracle", 0.05))
    assert _js([q["distance"]["est"] for q in a["steps"]]) != _js([q["distance"]["est"] for q in b["steps"]])
    assert a["alpha"]["zero_partial"] > 0.0
    return dict(oracle_changed=sorted(changed))


def _q42(n, theta, loc, src):
    """A synthetic query: loc = (err, lo, hi) of the local estimate, src = {source: (fired, err, lo, hi)}."""
    q = dict(visit="rev", n=n, skipped=False, k_grid=1, theta_star=theta, err_local=loc[0], lo_local=loc[1], hi_local=loc[2])
    for p, (f, e, lo, hi) in src.items():
        q[p] = dict(fired=f, err=e if f else float("nan"), k=1.0 if f else float("nan"), dth=0.0, wtrue=1.0, has=1.0,
                    lo=lo if f else float("nan"), hi=hi if f else float("nan"), w_rec=1.0 - W0, w_pop=0.0)
    return q


def test_coverage():
    th = np.array([3.0, 1.0, 2.0, 0.0])
    w = np.array([0.5, 0.25, 0.125, 0.125])
    assert [wquantile(th, w, p) for p in (0.05, 0.125, 0.13, 0.4, 0.5, 0.95)] == [0.0, 0.0, 1.0, 2.0, 2.0, 3.0]
    g = np.linspace(-6.0, 6.0, 24001)
    wn = np.exp(-0.5 * g * g)
    assert abs(wquantile(g, wn, 0.05) + 1.6449) < 1e-3 and abs(wquantile(g, wn, 0.95) - 1.6449) < 1e-3
    # four queries, theta* = 1: distance fires at 1, 2, 4; pop-fallback at every query; all at none
    loc = [(0.1, 0.5, 1.5), (0.2, 1.1, 1.3), (0.3, 0.0, 2.0), (0.4, 1.2, 1.25)]
    dist = [(True, 0.05, 0.9, 1.1), (True, 0.06, 1.05, 1.2), (False,) + (0.0,) * 3, (True, 0.07, 0.95, 1.0)]
    popf = [(True, 0.2, 1.2, 1.4), (True, 0.01, 0.8, 1.2), (True, 0.02, 0.9, 1.3), (True, 0.03, 1.0, 1.1)]
    none = [(False,) + (0.0,) * 3] * 4
    steps = [_q42(1 + i % 3, 1.0, loc[i], {"distance": dist[i], "all": none[i], "pop-fallback": popf[i]}) for i in range(4)]
    s = Q.summarize_steps(steps, ["distance", "all", "pop-fallback"], "rev", 3, v42=True)["priors"]
    d, p, a = s["distance"], s["pop-fallback"], s["all"]
    assert d["cov90"] == 0.75 and abs(d["width"] - (0.2 + 0.15 + 2.0 + 0.05) / 4) < 1e-12        # query 3: local
    assert abs(d["cov90_m"] - 2 / 3) < 1e-12 and abs(d["width_m"] - 0.4 / 3) < 1e-12
    assert p["cov90"] == 0.75 and p["cov90_m"] == 0.75 and abs(p["width"] - 1.1 / 4) < 1e-12
    assert a["cov90"] == 0.5 and math.isnan(a["cov90_m"])                                    # local intervals
    assert abs(d["mae_all"] - (0.05 + 0.06 + 0.3 + 0.07) / 4) < 1e-12 and math.isnan(a["mae"])
    assert abs(d["popfb_minus"] - ((0.2 - 0.05) + (0.01 - 0.06) + (0.02 - 0.3) + (0.03 - 0.07)) / 4) < 1e-12
    assert p["popfb_minus"] == 0.0 and p["w_rec"] == 1.0 - W0 and p["w_pop"] == 0.0 and "w_rec" not in d
    assert (d["cov90_n"][1], d["cov90_n"][2], d["cov90_n"][3]) == (1.0, 0.0, 1.0)          # n = 1, 2, 3, 1
    # t interval of pop-fallback - P over seeds
    per = []
    for sh in (0.0, 0.05, -0.02):
        st2 = copy.deepcopy(steps)
        for q in st2:
            q["pop-fallback"]["err"] += sh
        per.append(Q.summarize_steps(st2, ["distance", "all", "pop-fallback"], "rev", 3, v42=True))
    c = Q.combine(per)["priors"]["distance"]
    assert c["popfb_minus_seeds"] == [x["priors"]["distance"]["popfb_minus"] for x in per]
    assert c["popfb_minus_ci"] == list(Q.tint(c["popfb_minus_seeds"]))
    assert set(c["popfb_minus_n_ci"]) == {1, 2, 3}
    buf = io.StringIO()
    Q.print_table("t", Q.combine(per), by_n=True, file=buf, v42=True)
    lo, hi = c["popfb_minus_ci"]
    assert f"[{lo:+.4f}, {hi:+.4f}]" in buf.getvalue() and "v4.2 by n" in buf.getvalue()


def test_cli():
    tmp = Path(tempfile.mkdtemp())
    assert Q.kappa_value("0") == 0.0 and Q.kappa_value(2) == 2.0 and Q.kappa_value("inf") == INF
    assert Q.kappa_value("alpha-oracle") == ("alpha-oracle", 0.05) and Q.kappa_value("alpha-oracle:0.1") == ("alpha-oracle", 0.1)
    for bad in ("-1", "nan", "given", "abc", "alpha-oracle:0", "alpha-oracle:x", True):
        try:
            Q.kappa_value(bad)
        except SystemExit:
            continue
        raise AssertionError(f"kappa {bad!r} accepted")
    assert Q.parse_grid("kappa=0,0.5,Infinity,alpha-oracle") == ("kappa", ["0", "0.5", "inf", "alpha-oracle:0.05"])
    assert Q.canon_source("three-layer:0.10") == "three-layer:0.1" and Q.canon_source("three-layer-vh") == "three-layer-vh:0.01"
    assert Q.canon_source("three-layer-vh:0.02:0.1") == "three-layer-vh:0.02:0.1"
    base = BASE
    _refused(base + ["--kappa", "1", "--gate", "on"], "--kappa")
    _refused(base + ["--grid", "kappa=0,inf", "--gate", "off"], "--kappa")
    _refused(base + ["--kappa", "-1"], "kappa")
    _refused(base + ["--grid", "kappa=0,null"], "kappa")
    for p in ("three-layer:0.99", "three-layer:abc", "three-layer-vh:0", "pop-fallbacks", "three-layer"):
        _refused(base + ["--priors", p])
    # --grid kappa = 0, inf: every v4.1 number of the gate off / on runs
    _main(base + ["--grid", "kappa=0,inf", "--json", str(tmp / "k.json")])
    runs = _load(tmp / "k.json")["grid"]["runs"]
    assert _load(tmp / "k.json")["version"] == "v4.2 screen" and [r["config"]["kappa"] for r in runs] == ["0", "inf"]
    n = 0
    for gate, r42 in zip(("off", "on"), runs):
        _main(base + ["--gate", gate, "--json", str(tmp / f"{gate}.json")])
        r41 = _load(tmp / f"{gate}.json")
        assert r41["version"] == "v4.1 fast screen" and "kappa" not in r41["config"]
        assert r41["config"]["gate"] == r42["config"]["gate"]
        for s41, s42 in zip(r41["streams"], r42["streams"]):
            assert s41["sid"] == s42["sid"]
        for blk in ("seeds", "aggregate"):
            a41 = r41[blk]["3"] if blk == "seeds" else r41[blk]
            a42 = r42[blk]["3"] if blk == "seeds" else r42[blk]
            for v in ("rev", "first"):
                for p, d in a41[v]["priors"].items():
                    for k, x in d.items():
                        assert a42[v]["priors"][p][k] == x, (gate, blk, v, p, k)
                        n += 1
    # a v4.2 run with the horizon m = 6, --by_n, the "all queries" block; the alpha-oracle flags every source
    out = _main(base + ["--kappa", "1", "--horizon", "6", "--by_n", "--json", str(tmp / "h6.json")])
    d = _load(tmp / "h6.json")
    assert d["config"]["kappa"] == "1" and d["config"]["v42"] is True and d["config"]["oracle_gate"] is False
    assert "all queries (n = 1..6)" in out and "v4.2 by n" in out and "kappa=1" in out
    assert d["config"]["priors"] == ["distance", "top1", "random-k", "random-1", "random-k-x", "random-1-x", "all",
                                     "all-always", "oracle-k", "oracle-1", "ind-all", "ind-random-k", "flat",
                                     "flat-informed", "obs", "obs-rank", "grid-rank"] + V42
    assert set(d["aggregate"]["all"]["priors"]["distance"]["mae_all_n"]) == {str(k) for k in range(1, 7)}
    assert 0.0 <= d["streams"][0]["alpha"]["mean_partial"] <= 1.0
    out = _main(base + ["--kappa", "alpha-oracle", "--priors", "distance"])
    row = [x for x in out.splitlines() if x.strip().startswith("distance") and "grid" in x][0]
    assert "oracle" in row and "ORACLE" in out
    return dict(v41_numbers_equal=n)


def test_labels():
    assert W0 == 0.02                                           # the tuned w_flat (1 - w_flat = 0.98 below)
    # the documented labels are unchanged
    assert [Q.kappa_label(Q.kappa_value(v)) for v in ("0", "0.5", "1", "2", "4", "8", "inf", "alpha-oracle")] == \
        ["0", "0.5", "1", "2", "4", "8", "inf", "alpha-oracle:0.05"]
    assert all(Q.canon_source(p) == p for p in V42) and Q.canon_source("three-layer-vh") == "three-layer-vh:0.01"
    assert Q.canon_source("three-layer:0") == "three-layer:0" == Q.canon_source("three-layer:-0.0")
    # every label reads back as its value: the %g form only when exact, else repr
    rng = np.random.default_rng(1)
    vals = [1.000001, 1.000002, 0.9800001, 0.1 + 0.2, 1.0 / 3.0, 1e-320, 5e-324, 123456789.0, 1e22, 2.0 ** 60, math.pi,
            0.98, 1.0 - W0, INF] + [float(v) for v in rng.random(300)] + [float(v) for v in 10.0 ** rng.uniform(-9, 9, 300)]
    for v in vals:
        assert float(Q.num_label(v)) == v and float(Q.kappa_label(v)) == v, v
    assert len({Q.num_label(v) for v in vals}) == len(set(vals))
    assert (Q.num_label(1.000001), Q.num_label(0.9800001), Q.num_label(-0.0), Q.num_label(0.1 + 0.2)) == \
        ("1.000001", "0.9800001", "0", "0.30000000000000004")
    # --grid kappa: distinct values stay distinct runs at their exact values; a value given twice is refused
    assert Q.parse_grid("kappa=1.000001,1.000002,alpha-oracle:0.0500001") == \
        ("kappa", ["1.000001", "1.000002", "alpha-oracle:0.0500001"])
    assert [Q.kappa_value(v) for v in ("1.000001", "1.000002", "alpha-oracle:0.0500001")] == \
        [1.000001, 1.000002, ("alpha-oracle", 0.0500001)]
    for spec in ("kappa=1,1.0", "kappa=inf,Infinity,2", "kappa=alpha-oracle,alpha-oracle:0.05"):
        try:
            Q.parse_grid(spec)
        except SystemExit as e:
            assert "more than once" in str(e), str(e)
            continue
        raise AssertionError(f"{spec} accepted")
    # three-layer names: exact, and the weight limit w <= 1 - w_flat checked at full precision
    assert Q.canon_source("three-layer:0.9800001") == "three-layer:0.9800001"
    assert Q.layer_params("three-layer:0.9800001") == ("tl", 0.9800001, None)
    assert Q.canon_source("three-layer-vh:0.0100000001:0.1") == "three-layer-vh:0.0100000001:0.1"
    assert Q.layer_params("three-layer-vh:0.0100000001:0.1") == ("vh", 0.1, 0.0100000001)
    ok = ["three-layer:0.98", "three-layer-vh:0.01:0.98"]
    assert Q.canon_sources(ok, S) == ok and Q.layer_weights("tl", 0.98, None, True, W0) == (0.0, 0.98)
    for p in ("three-layer:0.9800001", "three-layer-vh:0.01:0.98000001", "three-layer:1"):
        try:
            Q.canon_sources([p], S)
        except SystemExit as e:
            assert "1 - w_flat" in str(e) and p in str(e), str(e)
        else:
            raise AssertionError(f"{p} accepted")
        assert "seed=" not in _refused(BASE + ["--priors", p], "1 - w_flat")
    # the value that runs is the exact one: kappa 1.000001 is not kappa 1 (fuser and command line)
    assert not _same(_outputs(kappa=1.000001), _outputs(kappa=1.0))
    tmp = Path(tempfile.mkdtemp())
    out = _main(BASE + ["--grid", "kappa=1,1.000001", "--priors", "distance", "--json", str(tmp / "k.json")])
    runs = _load(tmp / "k.json")["grid"]["runs"]
    assert [r["config"]["kappa"] for r in runs] == ["1", "1.000001"] and "kappa=1.000001" in out
    assert runs[0]["streams"][0]["alpha"]["mean_partial"] != runs[1]["streams"][0]["alpha"]["mean_partial"]
    assert _js(runs[0]["aggregate"]) != _js(runs[1]["aggregate"])
    return dict(values=len(vals))


def _series_tables(out: str) -> list:
    """(title, rows) of every --grid series table of a printed output."""
    tabs = []
    for blk in out.split("\n\n"):
        ls = blk.strip("\n").splitlines()
        if ls and (ls[0].startswith("grid ") or ls[0].startswith("v4.2 grid ")):
            tabs.append((ls[0], ls[2:]))
    return tabs


def test_grid_oracle():
    tmp = Path(tempfile.mkdtemp())
    # every value with the alpha-oracle gate: every series table says so in its title and marks every row
    out = _main(BASE + ["--kappa", "alpha-oracle", "--grid", "horizon=1,2", "--priors", "distance", "--by_n",
                        "--json", str(tmp / "o.json")])
    tabs = _series_tables(out)
    assert len(tabs) == 9, len(tabs)            # 3 visit blocks x (distance - P, popfb - P, MAE / cov90 / width)
    for title, rows in tabs:
        assert Q.ORACLE_NOTE in title and len(rows) == 2 and all(Q.ORACLE_ROW in r for r in rows), (title, rows)
    d = _load(tmp / "o.json")
    assert d["grid"]["oracle"] == [True, True] and all(r["config"]["oracle_gate"] for r in d["grid"]["runs"])
    assert out.count(f"=== horizon = 1 {Q.ORACLE_ROW}") == 2 and out.count(f"=== horizon = 2 {Q.ORACLE_ROW}") == 2
    # its per-run tables: every title, block header and source row flagged
    lines = out.splitlines()
    titles = [x for x in lines if re.match(r"(revisits|first visits|all queries) \(n = ", x)]
    heads = [x for x in lines if x.startswith(("  matched MAE by n", "  v4.2: source", "  v4.2 by n"))]
    rows = [x for x in lines if re.match(r"  (distance|all|flat|pop-fallback) ", x)]
    assert len(titles) == 6 and all("ORACLE gate" in x for x in titles)
    assert heads and all(Q.ORACLE_HDR in x for x in heads) and rows and all("oracle" in x for x in rows)
    # a grid with one oracle value: only its row is marked, every title has the note
    out = _main(BASE + ["--grid", "kappa=1,alpha-oracle", "--priors", "distance", "--json", str(tmp / "m.json")])
    tabs = _series_tables(out)
    assert len(tabs) == 9, len(tabs)
    for title, rows in tabs:
        assert Q.ORACLE_NOTE in title and len(rows) == 2, (title, rows)
        assert Q.ORACLE_ROW not in rows[0] and rows[1].startswith(f"  alpha-oracle:0.05 {Q.ORACLE_ROW}"), rows
    assert _load(tmp / "m.json")["grid"]["oracle"] == [False, True]
    # no oracle value: no flag anywhere; a v4.1 grid writes no oracle entry
    out = _main(BASE + ["--grid", "kappa=0,1", "--priors", "distance", "--json", str(tmp / "n.json")])
    assert "ORACLE" not in out and _load(tmp / "n.json")["grid"]["oracle"] == [False, False]
    out = _main(BASE + ["--grid", "lam=0,0.5", "--priors", "distance", "--json", str(tmp / "v41.json")])
    d = _load(tmp / "v41.json")
    assert "ORACLE" not in out and "oracle" not in d["grid"] and d["version"] == "v4.1 fast screen"
    return dict(series_tables=len(tabs))


def _tuned(tmp: Path, wflat: float) -> str:
    """A copy of the tuned file with another w_flat."""
    d = json.loads((Q.ROOT / Q.TUNED).read_text(encoding="utf-8"))
    d["tf"]["wflat"] = wflat
    p = tmp / f"tuned_wflat_{wflat}.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return str(p)


def test_weight_check():
    tmp = Path(tempfile.mkdtemp())
    t8, t12 = _tuned(tmp, 0.8), _tuned(tmp, 1.2)
    assert Q.load_settings(t8)["wflat"] == 0.8
    # the default list with w_flat = 0.8: three-layer:0.3 (w_rec = 1 - 0.8 - 0.3 < 0) refused before the first stream
    assert "seed=" not in _refused(BASE + ["--tuned", t8, "--kappa", "1"], "three-layer:0.3")
    out = _refused(BASE + ["--tuned", t8, "--grid", "kappa=0,1"], "three-layer:0.3")
    assert "===" not in out and "seed=" not in out
    # listed sources: w > 1 - w_flat refused (0.2 > 1 - 0.8 in floating point too), w_flat outside [0, 1] refuses the
    # reference pop-fallback of every v4.2 run
    _refused(BASE + ["--tuned", t8, "--kappa", "1", "--priors", "distance", "three-layer:0.3"], "three-layer:0.3")
    _refused(BASE + ["--tuned", t8, "--kappa", "1", "--priors", "three-layer:0.2"], "three-layer:0.2")
    _refused(BASE + ["--tuned", t12, "--kappa", "1", "--priors", "distance"], "pop-fallback")
    # valid sources run; v4.1 runs are not checked (unchanged)
    out = _main(BASE + ["--tuned", t8, "--kappa", "1", "--priors", "distance", "three-layer:0.1", "three-layer-vh",
                        "three-layer:0.19"])
    assert "seed=3" in out
    _main(BASE + ["--tuned", t12, "--priors", "distance", "top1"])
    # --grid_cols: checked before any run (also without --grid), the weights against the tuned w_flat
    out = _refused(BASE + ["--grid", "kappa=0,1", "--priors", "distance", "--grid_cols", "three-layer:0.99"], "--grid_cols")
    assert "===" not in out and "seed=" not in out
    _refused(BASE + ["--grid_cols", "three-layer:0.99"], "--grid_cols")
    out = _refused(BASE + ["--tuned", t8, "--grid", "kappa=0,1", "--priors", "distance", "three-layer:0.1",
                           "--grid_cols", "three-layer:0.3"], "--grid_cols")
    assert "===" not in out and "seed=" not in out
    # layer weights: valid ones are >= 0 and sum to 1 with w_0; a negative weight raises (a caller without the check)
    for w0, w in ((0.8, 0.19), (0.8, 0.0), (0.0, 1.0), (1.0, 0.0), (W0, 1.0 - W0)):
        for kind, v0, V in (("tl", None, float("nan")), ("vh", 0.01, 0.0), ("vh", 0.01, 0.03)):
            for m in (True, False):
                wr, wp = Q.layer_weights(kind, w, v0, m, w0, V)
                assert wr >= 0.0 and wp >= 0.0 and abs(wr + wp + w0 - 1.0) < 1e-15
    for args in (("tl", 0.3, None, True, 0.8), ("vh", 0.3, 0.01, True, 0.8, 0.0), ("tl", 0.0, None, False, 1.2)):
        try:
            Q.layer_weights(*args)
        except ValueError:
            continue
        raise AssertionError(f"layer_weights{args} accepted")


if __name__ == "__main__":
    for f in (test_defaults, test_alpha, test_kappa_ends, test_exact, test_layers, test_sources, test_isolation,
              test_coverage, test_cli, test_labels, test_grid_oracle, test_weight_check):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
