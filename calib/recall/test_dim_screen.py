"""Checks of the v4.4 dim screen (calib/recall/dim_screen.py, dim_real.py, dim_summarize.py).  Run from the repository
root:  python -m calib.recall.test_dim_screen  [--quick]  (--quick skips the statistical comparison with
quick_theta_screen and the PlantSim checks).  Prints one line per check; exits 1 on the first failure."""
from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from . import dim_screen as D

QUICK = "--quick" in sys.argv


def ok(name: str, cond: bool, detail: str = "") -> None:
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)
    if not cond:
        sys.exit(1)


def t_stream_equals_multiregime():
    from .multiregime import MRConfig, make_stream
    for seed in (1020, 7):
        for ph in ("reset", "random"):
            ref = make_stream(seed, MRConfig(design="H", batch_sizes_H=(20,), n_segments=25, phase_mode=ph))
            st = D.make_dim_stream(seed, D.DimCfg(dx=1, dth=1, n_segments=25, phase_mode=ph))
            same = len(ref.batches) == len(st.batches) and all(
                np.array_equal(a["x"], b["x"][:, 0]) and np.array_equal(a["y"], b["y"]) and a["th"] == b["th"][0]
                and a["reg"] == b["reg"] and a["seg"] == b["seg"] and a["lo"] == b["lo"][0] and a["hi"] == b["hi"][0]
                for a, b in zip(ref.batches, st.batches))
            same &= [s["revisit"] for s in ref.segments] == [s["revisit"] for s in st.segments]
            ok(f"(1,1) stream = make_stream(design H, batch 20) bit for bit, seed {seed} {ph}", same)


def t_theta_star():
    from .multiregime import theta_star
    fam2 = D.AddSinFamily(2, 1)
    st = D.make_dim_stream(1020, D.DimCfg(dx=2, dth=1, n_segments=10), fam2)
    good = all(b["th"][0] == theta_star((b["phi"][0], float(b["phi"][1][0]), b["phi"][2])) for b in st.batches)
    ok("(2,1) theta* = 1-D theta_star of the same regime", good)
    fam = D.AddSinFamily(2, 2)
    st = D.make_dim_stream(1021, D.DimCfg(dx=2, dth=2, n_segments=6), fam)
    worst = 0.0
    for (r, s), (th, info) in list(st.th_info.items())[:25]:
        th2, i2 = fam.theta_star(st.regimes[r].phi(s), brute=True)
        worst = max(worst, float(np.abs(np.array(i2["brute"]) - th).max()))
    ok("(2,2) theta* = brute force on the 3001^2 grid", worst == 0.0, f"max |diff| {worst}")


def t_normalisation():
    rng = np.random.default_rng(5)
    for dx, dth in ((5, 2), (2, 2), (5, 1)):
        fam = D.AddSinFamily(dx, dth)
        phi = (2.2, rng.uniform(5, 9.5, dth), 5.0)
        th = rng.uniform(0.5, 2.5, dth)
        X = rng.random((400000, dx))
        r = fam.truth(X, phi) - fam.ysim(X, th[None, :])[0]
        mc = float((r * r).mean())
        se = float((r * r).std() / math.sqrt(len(r)))
        a1, a2, _ = phi
        m = sum(fam.w_k[k] * (a1 * D.XG * np.cos(a2[k] * D.XG) - np.sin(5 * th[k] * D.XG)).mean() for k in range(dth))
        v = sum(fam.w_k[k] * (a1 * D.XG * np.cos(a2[k] * D.XG) - np.sin(5 * th[k] * D.XG)).var() for k in range(dth))
        J = m * m + v
        ok(f"({dx},{dth}) ||f - y_sim||^2: Monte Carlo {mc:.4f} vs (sum w m)^2 + sum w V = {J:.4f}",
           abs(mc - J) < 4 * se + 2e-3, f"se {se:.4f}")
        ys = fam.ysim(X[:200000], th[None, :])[0]
        e1 = sum(fam.w_k[k] * np.var(np.sin(5 * th[k] * D.XG) + 5 * D.XG) for k in range(dth))
        ok(f"({dx},{dth}) Var_x y_sim = sum_k w_k Var(sin(5 theta_k x) + 5x)", abs(ys.var() - e1) < 0.02,
           f"{ys.var():.4f} vs {e1:.4f}")


def t_mean_curves():
    from .fingerprint import fingerprints
    st = D.make_dim_stream(1020, D.DimCfg(dx=1, dth=1, n_segments=4))
    fam = st.fam
    mc = D.MeanCurves(fam, D.eval_points(fam, "mid", 50))
    mine = np.array([mc.mean(b["x"], b["y"]) for b in st.batches])
    ref = fingerprints([dict(x=b["x"][:, 0], y=b["y"]) for b in st.batches])
    err = float(np.abs(mine - ref).max())
    ok("(1,1) mean curves on the 50 midpoints = fingerprints()", err < 1e-9, f"max |diff| {err:.2e}")


def t_pf_exact():
    from .theta_fuse_pf import ParticleThetaFuser
    st = D.make_dim_stream(1022, D.DimCfg(dx=1, dth=1, n_segments=3))
    fam = st.fam
    ref = ParticleThetaFuser(0.2, q=0.05, gate=False, hazard=0.02, M=256, seed=(1, 2, 3))
    me = D.ThetaPF(fam, 0.2, "floor", q=0.05, hazard=0.02, M=256, seed=(1, 2, 3))
    seg = st.segments[0]
    s, e = seg["tau"], seg["tau"] + seg["len"] - 1
    for b in st.batches[s:e + 1]:
        ref.add_batch(b["x"][:, 0], b["y"])
        me.add_batch(b["x"], b["y"], D.min_sse(fam, b["x"], b["y"]), 1.0)
    ok("dtheta = 1: s_t^2 (floor) = ParticleThetaFuser's", all(r[2] == m[2] for r, m in zip(ref.data, me.data)))
    ref.close_segment(s, e)
    me.close_segment(s, e)
    eq = all(np.array_equal(ref.smo[b][0], me.smo[b][0][:, 0]) and np.allclose(ref.smo[b][1], me.smo[b][1], rtol=0, atol=1e-13)
             for b in range(s, e + 1))
    ok("dtheta = 1: close_segment (filter + FFBSm) = ParticleThetaFuser's draw for draw", eq)
    r1, r2 = np.random.default_rng(9), np.random.default_rng(9)
    a = [s, s + 1]
    p1, _ = ref.prior_sample(a, [0.3, 0.7], 0.02, False, 256, r1)
    p2 = me.prior_sample(a, [0.3, 0.7], 0.02, False, 256, r2)
    ok("dtheta = 1: prior_sample = ParticleThetaFuser's", np.array_equal(p1, p2[:, 0]))
    th1, w1, _ = ref.filter_from(p1, s, s + 2, r1)
    th2, w2, _ = me.filter_from(p2, s, s + 2, r2)
    ok("dtheta = 1: filter_from = ParticleThetaFuser's", np.array_equal(th1, th2[:, 0]) and np.allclose(w1, w2, atol=1e-13))


def t_crn_and_keys():
    """dtheta > 1: the query generator draws the same number of values for every source (the flat component's
    coordinates k >= 1 come from their own generator), and the first likelihood evaluated once per distinct particle
    (keys) gives the same filter as evaluating every particle."""
    for dx, dth in ((2, 2), (5, 5)):
        fam = D.AddSinFamily(dx, dth)
        st = D.make_dim_stream(1020, D.DimCfg(dx=dx, dth=dth, n_segments=3), fam)
        pf = D.ThetaPF(fam, 0.2, "nofloor", M=128, seed=(5,))
        seg = st.segments[0]
        s, e = seg["tau"], seg["tau"] + seg["len"] - 1
        for b in st.batches[: st.segments[1]["tau"] + 3]:
            pf.add_batch(b["x"], b["y"], D.min_sse(fam, b["x"], b["y"]), 1.0)
        pf.close_segment(s, e)
        tau = st.segments[1]["tau"]
        nxt = []
        for ents, qs, fo in (([s, s + 1], [0.4, 0.6], False), ([], [], True), ([s + 2], [1.0], False)):
            r, rf = np.random.default_rng([1, 2, 3]), np.random.default_rng([1, 2, 4])
            th0, keys = pf.prior_sample(ents, qs, 0.02, fo, 4096, r, rng_flat=rf, return_keys=True)
            r2 = np.random.default_rng()
            r2.bit_generator.state = r.bit_generator.state
            th_a, w_a, _ = pf.filter_from(th0, tau, tau + 2, r, keys=keys)
            th_b, w_b, _ = pf.filter_from(th0, tau, tau + 2, r2)
            ok(f"({dx},{dth}) filter_from: likelihood once per distinct particle = every particle",
               np.array_equal(th_a, th_b) and np.allclose(w_a, w_b, rtol=0, atol=1e-15),
               f"{len(np.unique(keys))} distinct of 4096")
            nxt.append(r.random())
        ok(f"({dx},{dth}) common random numbers: the query generator's state after a query is source-independent",
           nxt[0] == nxt[1] == nxt[2])
        TH = 3 * np.random.default_rng(8).random((2000, dth))
        dmax = float(np.abs(fam.ysim32(st.batches[0]["x"], TH) - fam.ysim(st.batches[0]["x"], TH)).max())
        ok(f"({dx},{dth}) float32 simulator of the particle likelihood = ysim to 1e-5", dmax < 1e-5, f"{dmax:.1e}")


def t_scale_and_carry():
    S1 = D.s_1d()
    ok("S_1D (1-D problem, 64 Sobol points, 301-point theta grid) = 0.6135", abs(S1 - 0.6135) < 5e-4, f"{S1:.4f}")
    fam = D.AddSinFamily(2, 2)
    c, Sp, _ = D.mc_scale_for(fam, D.eval_points(fam, "sobol", 64), "auto")
    ok("synthetic family: scale auto = 1", c == 1.0, f"S {Sp:.4f}")
    st = D.make_dim_stream(1020, D.DimCfg(dx=2, dth=2, n_segments=6), fam)
    rec = D.screen_stream(st, D.load_settings(), M=64, M_query=256, horizon=3, s2_modes=("nofloor",), cov_modes=("mean",),
                          seed=1020, phase="reset", sources=("distance", "flat", "carry"))
    r = rec["res"]["nofloor|mean"]["carry"]
    ok("carry source: an estimate and ESS at every query; M_query recorded",
       len(r["mae"]) == len(rec["queries"]["n"]) and np.isfinite(r["mae"]).all() and rec["M_query"] == 256
       and all(0 < v <= 1 for v in r["ess_end"]))


def t_transition():
    fam = D.AddSinFamily(2, 2)
    pf = D.ThetaPF(fam, 0.2, "floor", M=64, seed=(1,))
    g = np.linspace(0, 3, 601)
    G = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)
    A = np.array([[0.02, 1.5], [2.99, 0.7], [1.0, 1.0]])
    T = pf.trans_pdf(A, G)
    h = g[1] - g[0]
    # 2-D trapezoid on the grid
    wts = np.full(601, h); wts[[0, -1]] = h / 2
    W = np.outer(wts, wts).reshape(-1)
    integ = T @ W
    ok("product transition density integrates to 1 over [0, 3]^2", np.allclose(integ, 1.0, atol=2e-3), str(np.round(integ, 4)))
    rng = np.random.default_rng(3)
    th = np.repeat(A[:1], 200000, 0)
    mv = pf.move(th, rng)
    jump_any = float(np.mean(np.abs(mv - th).max(1) > 0.5))
    ok("move: share with a far coordinate ~ 1 - (1 - h)^2 times P(far | jump)", 0.02 < jump_any < 0.045, f"{jump_any:.4f}")


def t_min_sse():
    fam = D.AddSinFamily(2, 2)
    st = D.make_dim_stream(1020, D.DimCfg(dx=2, dth=2, n_segments=2), fam)
    g = np.linspace(0, 3, 301)
    G = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)
    worst = -np.inf
    for b in st.batches[:20]:
        mine = D.min_sse(fam, b["x"], b["y"])
        brute = float(((b["y"][None, :] - fam.ysim(b["x"], G)) ** 2).sum(1).min())
        worst = max(worst, mine - brute)
    ok("(2,2) min SSE (coordinate descent, 1201 grid) <= brute force on the 301^2 subgrid", worst <= 1e-9, f"max excess {worst:.2e}")


def t_coverage():
    b = dict(lo=np.array([0.25, 0.0]), hi=np.array([0.75, 1.0]))
    ok("coverage vol / mean", D.coverage(b, "vol") == 0.5 and D.coverage(b, "mean") == 0.75)
    b1 = dict(lo=np.array([0.5]), hi=np.array([1.0]))
    ok("coverage dx = 1: vol = mean = window length", D.coverage(b1, "vol") == D.coverage(b1, "mean") == 0.5)


def t_screen_vs_quick():
    """(1,1): the screen and quick_theta_screen on the same stream (design H, batch 20, kappa 4, floor): identical
    selections with the midpoint set; mean errors agree within Monte Carlo error."""
    from . import quick_theta_screen as QS
    from .multiregime import MRConfig
    S = D.load_settings()
    seed, M, nseg = 1020, 512, 40
    t0 = time.perf_counter()
    q = QS.screen_stream(seed, MRConfig(design="H", batch_sizes_H=(20,), n_segments=nseg), False, M, 3, S,
                         ["distance", "all", "flat"], kappa=4.0)
    tq = time.perf_counter() - t0
    st = D.make_dim_stream(seed, D.DimCfg(dx=1, dth=1, n_segments=nseg))
    t0 = time.perf_counter()
    r = D.screen_stream(st, S, M=M, horizon=3, s2_modes=("floor",), cov_modes=("mean",), kappa=4.0, eval_kind="mid",
                        seed=seed, phase="reset")
    tm = time.perf_counter() - t0
    steps = q["steps"]
    kq = np.array([s["k_grid"] for s in steps])
    km = np.array(r["queries"]["k"])
    ok("(1,1) same queries and identical retained-set sizes as quick_theta_screen (midpoint set)",
       len(kq) == len(km) and np.array_equal(kq, km), f"{len(km)} queries; seconds quick {tq:.1f}, dim {tm:.1f}")
    res = r["res"]["floor|mean"]
    for p in ("distance", "all", "flat"):
        eq = np.array([s[p]["err"] if s[p]["fired"] else s["err_local"] for s in steps])
        em = np.array(res[p]["mae"], float)
        em = np.where(np.isfinite(em), em, np.array(res["flat"]["mae"]))
        d = em - eq
        se = d.std(ddof=1) / math.sqrt(len(d))
        ok(f"(1,1) MAE {p}: dim {em.mean():.4f} vs quick {eq.mean():.4f}", abs(d.mean()) < 3 * se + 0.002,
           f"diff {d.mean():+.4f}, se {se:.4f}")
    r2 = D.screen_stream(st, S, M=M, horizon=3, s2_modes=("floor",), cov_modes=("mean",), kappa=4.0, eval_kind="sobol",
                         seed=seed, phase="reset")
    km2 = np.array(r2["queries"]["k"])
    print(f"info  (1,1) Sobol 64-point set: match rate {np.mean(km2 > 0):.3f} vs midpoints {np.mean(km > 0):.3f}; "
          f"MAE distance {np.nanmean(np.where(np.isfinite(np.array(r2['res']['floor|mean']['distance']['mae'], float)), r2['res']['floor|mean']['distance']['mae'], r2['res']['floor|mean']['flat']['mae'])):.4f}",
          flush=True)


def _case_record(seed, S, **kw):
    """A record as dim_screen.main writes it for --dx 2 --dtheta 2 --batch fixed --n_segments 8 --particles 64
    --M_query 64."""
    st = D.make_dim_stream(seed, D.DimCfg(dx=2, dth=2, n_segments=8))
    st.label = "addsin2x2_fixed20"
    rec = D.screen_stream(st, S, M=64, horizon=3, seed=seed, phase="reset", **kw)
    rec.update(case=dict(problem="addsin", dx=2, dth=2, batch="fixed", N=20, n_segments=8), argv=[])
    return rec


def _primary_rows(txt):
    sect = txt.split("## primary and secondary comparisons")[1].split("## DESCRIPTIVE")[0]
    return [l for l in sect.splitlines() if l.startswith("| addsin2x2_fixed20 |")]


def t_json_and_summary():
    from . import dim_summarize as SM
    S = D.load_settings()
    job = "t{s}|--dx 2 --dtheta 2 --batch fixed --seeds {s} --phase reset --n_segments 8 --particles 64 --M_query 64\n"
    with tempfile.TemporaryDirectory() as td:
        for seed in (1020, 1021):
            rec = _case_record(seed, S, s2_modes=("floor", "nofloor-df"), cov_modes=("vol", "mean"))
            D.write_json_atomic(str(Path(td) / f"t{seed}.json"), rec)
        back = json.loads((Path(td) / "t1020.json").read_text(encoding="utf-8"))
        ok("JSON written atomically and readable", back["version"] == D.VERSION and not list(Path(td).glob("*.tmp*")))
        (Path(td) / "jobs.txt").write_text("".join(job.format(s=s) for s in (1020, 1021, 1022)), encoding="utf-8")
        # complete case: seeds 1020 and 1021 only
        txt = SM.summarize(SM.load([td]), [1020, 1021], [td])
        prim = _primary_rows(txt)
        ok("summary, complete case: per seed and interval tables, primary table with interval, p and Holm",
           "### per seed" in txt and "paired 95% t interval over 2 seeds" in txt and "2 jobs complete (all)" in txt
           and "### primary: distance - flat" in txt and "consistent" in txt and len(prim) == 2
           and all("[" in l and not l.endswith("| - | - |") for l in prim) and "INCOMPLETE addsin" not in txt)
        ok("summary: '|' of variant names escaped in table cells",
           "| addsin2x2_fixed20 | floor\\|vol |" in txt and "| addsin2x2_fixed20 | floor|vol |" not in txt)
        # incomplete case: seed 1022 expected (missing job)
        txt = SM.summarize(SM.load([td]), [1020, 1021, 1022], [td])
        prim = _primary_rows(txt)
        ok("summary, incomplete case: missing job and seed listed, no interval, p value or Holm entry",
           "MISSING t1022" in txt and "MISSING seeds 1022" in txt and "INCOMPLETE addsin2x2_fixed20" in txt
           and "paired 95% t interval over 2 seeds" not in txt and "(INCOMPLETE case: no interval)" in txt
           and len(prim) == 2 and all("INCOMPLETE" in l and "[" not in l and l.endswith("| - | - |") for l in prim))
        # a stale record for the job of seed 1022: other version and other problem, right seed, phase and M
        bad = dict(back, seed=1022, version="v4.3 old", dx=5, dth=5, label="addsin5x5_fixed20",
                   case=dict(back["case"], dx=5, dth=5))
        D.write_json_atomic(str(Path(td) / "t1022.json"), bad)
        txt = SM.summarize(SM.load([td]), [1020, 1021, 1022], [td])
        ok("summary: a record of another version / problem does not complete its job; load()'s discards listed",
           "NOT THE JOB'S RECORD t1022" in txt and "version 'v4.3 old'" in txt and "problem (family" in txt
           and "load() DISCARDS 1 record" in txt and "3 jobs complete" not in txt and "INCOMPLETE addsin2x2_fixed20" in txt)
    with tempfile.TemporaryDirectory() as td2:
        D.write_json_atomic(str(Path(td2) / "r1020.json"), _case_record(1020, S, s2_modes=(), cov_modes=("mean",)))
        try:
            txt = SM.summarize(SM.load([td2]), [1020], [td2])
            good = "retrieval only (no variants)" in txt and "| addsin2x2_fixed20 | rev | all |" in txt
        except Exception as e:                      # noqa: BLE001
            good, txt = False, repr(e)
        ok("summary: a retrieval-only record gives the retrieval table (no crash)", good, txt[:80] if not good else "")
    ok("summary: Holm adjustment", np.allclose(SM.holm([0.01, 0.04, 0.03, float("nan")])[:3], [0.03, 0.06, 0.06]))


def t_real():
    from . import dim_real as R
    st = R.make_real_stream("plant1-replay", 1020)
    rows = [r for b in st.batches for r in b["rows"]]
    ok("plant1-replay: no row used twice, every level visited 4 times",
       len(rows) == len(set(rows)) and all(st.info["labels"].count(l) == 4 for l in range(6)))
    st1 = R.make_real_stream("plant1", 1020)
    ok("plant1: no revisit", not any(s["revisit"] for s in st1.segments))
    h = R.heldout_rms()["in_box"]
    ok("PlantSim sigma 0.10 = held-out emulator error inside the physical x box",
       h["n"] == 24 and abs(h["rms"] - 0.103) < 0.001 and st.fam.sigma == st.fam.sigma_floor == 0.10,
       f"{h['n']} rows, RMS {h['rms']:.4f}")
    for name, S_ref in (("plant0", 0.352), ("plant1", 0.408)):
        s_ = R.make_real_stream(name, 1020)
        c, Sp, S1 = D.mc_scale_for(s_.fam, s_.fam.eval_points(64), "auto")
        ok(f"{name}: response scale S = {S_ref} (review), c = S_1D / S", abs(Sp - S_ref) < 0.001 and abs(c - S1 / Sp) < 1e-12,
           f"S {Sp:.4f}, c {c:.4f}")
    ok("plant0 labelled a drift example", "drift" in R.make_real_stream("plant0", 1020).info["role"])
    try:
        R.make_real_stream("rcam", 1020)
        ok("rcam refused", False)
    except SystemExit as e:
        ok("rcam refused with the reason", "not suitable" in str(e))


def main() -> int:
    t0 = time.perf_counter()
    for f in (t_stream_equals_multiregime, t_theta_star, t_normalisation, t_mean_curves, t_pf_exact, t_crn_and_keys,
              t_scale_and_carry, t_transition, t_min_sse, t_coverage, t_json_and_summary):
        f()
    if not QUICK:
        t_screen_vs_quick()
        t_real()
    print(f"all checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
