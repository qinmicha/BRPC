"""Checks of v5.16 (grid.py, arms.py, stress.py, gen_v516.py, run_v516.py, summarize_v516.py, the launcher; specification
docs/notes/v516_spec.md).  Run from the repository root:

    python -m tools.recall_const.test_v516 [t_grid ...]

Development seeds (9000 ..) and split ids (950 ..) only, except: t_particles and t_selection rebuild saved v5.8, v5.13 and v5.14 runs with the
moving dynamics alone, t_definitions reads saved runs of the existing filter, and t_diag compares the constant flat filter with
tools/diag_constant_theta.py on one R4 redraw (differences only are printed); all skipped where figs/ is not there.  BRPC_V516_SMOKE =
the folder of a development launch adds t_smoke (its numbers against loops over the raw records; none is printed)."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import math
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp
from scipy.stats import truncnorm

from calib.recall import dim_borrow as B
from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore import disperse as P
from tools.recall_explore import gen_v513 as G3
from tools.recall_explore import gen_v514 as G4
from tools.recall_explore.test_recall_explore import ok, quiet, refused, whole

from . import arms as A
from . import gen_v516 as G
from . import grid
from . import run_v516 as RUN
from . import stress as T
from . import summarize_v516 as Z

LAUNCHER = C.ROOT / RUN.LAUNCHER
DEV, SPLIT = 9000, 950
nan = float("nan")
THIRD = math.log(1.0 / 3.0)
mean = lambda v: sum(v) / len(v) if len(v) else nan
same = lambda a, b: json.dumps(D._clean(a)) == json.dumps(D._clean(b))               # nan = nan
col = lambda rows, cell, k=0: np.array([r["post"][cell][k] for r in rows])           # k: 0 mean, 1 sd, 2 and 3 the quantiles


def real_stream(arm: str, seed: int, split: int) -> tuple:
    """(stream of a redraw, its segments, its stream number)."""
    name, b = G.REAL[arm]
    st = R.make_real_stream(name, seed, batch=b, row_split="both", split_id=split, response="real")
    return st, [(s["tau"], s["len"]) for s in st.segments], D.stream_number(st.label, seed, "real", "")


def redraw(arm: str = "R4", seed: int = DEV, split: int = SPLIT, **kw) -> tuple:
    """(arms.Stream, segments, rows) of a real redraw."""
    st, segs, sid = real_stream(arm, seed, split)
    s = A.Stream(A.plant(), st.batches, segs, seed, sid, **kw)
    return s, segs, A.run_stream(s, segs)


def plant_grid(points: int = grid.POINTS, measure: str = "trapezoid") -> tuple:
    """(grid of the PlantSim box, minutes of its points, one minute in its unit)."""
    p = A.plant().prob
    g = grid.Grid(p.lo[0], p.hi[0], points, measure)
    return g, p.err_zero + p.err_scale * g.x, 1.0 / p.err_scale


# ------------------------------------------------------------------------------------------------ the grid
def t_grid():
    """Uniform law, transition and dispersion operator."""
    g, m, u = plant_grid()
    ok("grid: 1,201 points on [1, 30] min, 0.0242 min apart; U has half a share at both ends", len(m) == 1201 and np.allclose(m[[0, -1]], [1, 30])
       and np.allclose(np.diff(m), 29 / 1200) and abs(g.w.sum() - 1) < 1e-14 and np.allclose(g.w[[0, -1]] / g.w[1], 0.5))
    ok("scales: v5.15's, 1.146 min and 0, 0.5, 1, 2 min; undispersed first",
        A.TAUS == {"veto": (0.0,), "fixed": (P.TAU_FIXED,), "mixture": (0.0, 0.5, 1.0, 2.0)}
       and round(P.TAU_FIXED, 3) == 1.146 and list(A.TAUS) == ["veto", "fixed", "mixture"])
    worst, centre, clip = 0.0, 0.0, 1.0
    for v in (1.0, 1.29, 5.108, 15.016667, 28.55, 29.903333, 30.0):
        i = int(np.abs(m - v).argmin())
        for tau in (0.5, 1.0, P.TAU_FIXED, 2.0):
            a = np.full(len(m), -np.inf)
            a[i] = 0.0
            p = np.exp(g.disperse(a, tau * u))
            f = p / g.w
            F = np.concatenate([[0.0], np.cumsum(f[1:] + f[:-1])])
            law = truncnorm((1 - m[i]) / tau, (30 - m[i]) / tau, loc=m[i], scale=tau)
            worst = max(worst, np.abs(F / F[-1] - law.cdf(m)).max())
            centre = max(centre, abs(p @ m - law.mean()), abs(math.sqrt(p @ (m - p @ m) ** 2) - law.std()))
            if i in (0, len(m) - 1):
                clip = min(clip, abs(p @ m - (m[i] + (1 if i == 0 else -1) * tau / math.sqrt(2 * math.pi))))      # clipping: half the mass at the edge
    ok(f"dispersion from a point: the analytic truncated normal (scipy) for x from 1 to 30 min and every tau: distribution function within "
        f"{worst:.1e}, mean "
       f"and sd within {centre:.1e} min; a clipped normal's mean would be {clip:.2f} min or more away at the edges", worst < 2e-4 and centre < 2e-4
       and clip > 0.19)
    r = np.random.default_rng(1)
    laws = np.log(r.dirichlet(np.full(len(m), 0.05), 5))
    ok("... mass conserved for any law, one row or several (1e-12); tau = 0 is the law itself", all(
        abs(np.exp(g.disperse(laws, t * u)).sum(1) - 1).max() < 1e-12 for t in (0.5, 1.0, P.TAU_FIXED, 2.0)) and g.disperse(laws, 0.0) is laws
       and np.allclose(g.disperse(laws, 0.1)[2], g.disperse(laws[2], 0.1), atol=1e-12))
    ok("... linear: the dispersed mixture of two laws = the mixture of the dispersed ones", np.allclose(
        np.exp(g.disperse(grid.mix(laws[0], laws[1], 0.3), 0.1)), 0.3 * np.exp(g.disperse(laws[0], 0.1)) + 0.7 * np.exp(g.disperse(laws[1], 0.1)),
        atol=1e-14))
    s = A.Stream(A.plant(), [dict(x=np.zeros((1, 5)), y=np.zeros(1))], [(0, 1)], 1, 1, particles=False)
    pf, q = s.bank.pf, s.dyn["moving"].q
    ok(f"dynamics: moving = the filter's q ({q * A.plant().prob.err_scale:.4f} min) and h ({pf.h}); constant 0, 0; hazard 0 and h; one minute of the "
        f"box "
       "= one minute", q == pf.q[0] and [(d.q, d.h) for d in s.dyn.values()] == [(pf.q[0], 0.02), (0.0, 0.0), (0.0, 0.02)] and abs(s.unit - u) < 1e-15
       and [d.still for d in s.dyn.values()] == [False, True, False])
    t = pf.trans_pdf(g.x[:, None], g.x[:, None]) * g.w * (pf.hi[0] - pf.lo[0])                                      # the filter's density as grid masses
    eye = np.eye(len(m))
    with np.errstate(divide="ignore"):
        k = np.exp(s.dyn["moving"].predict(np.log(eye)))
    ok(f"moving transition = the filter's own transition density (largest difference of a row {np.abs(k - t).sum(1).max():.1e})",
        np.abs(k - t).sum(1).max() < 2e-4)
    for d, f in s.dyn.items():
        z = np.exp(f.predict(laws))
        ok(f"{d}: one step conserves mass" + ("; it changes nothing" if f.still else ""), abs(z.sum(1) - 1).max() < 1e-12
            and (not f.still or f.predict(laws) is laws))
    z = np.exp(s.dyn["hazard"].predict(laws))
    ok("hazard: 0.98 of every mass stays, 0.02 is redrawn from U", np.allclose(z, 0.98 * np.exp(laws) + 0.02 * g.w, atol=1e-15))


def t_filter():
    """run, stored and stats against direct sums."""
    small, r = grid.Grid(0.0, 3.0, 41), np.random.default_rng(2)
    L = -0.5 * ((small.x[None] - r.uniform(0.5, 2.5, (4, 1))) / 0.4) ** 2 * r.uniform(1, 6, (4, 1))
    for name, (q, h) in dict(moving=(0.2, 0.05), hazard=(0.0, 0.05), constant=(0.0, 0.0)).items():
        f = grid.Dynamics(small, q, h)
        T1 = np.exp(np.array([f.predict(np.where(np.arange(41) == i, 0.0, -np.inf)) for i in range(41)]))
        J = np.einsum("i,ij,jk,kl->ijkl", small.w * np.exp(L[0]), T1 * np.exp(L[1]), T1 * np.exp(L[2]), T1 * np.exp(L[3]))     # every path of four batches
        sm = [J.sum(tuple(k for k in range(4) if k != b)) / J.sum() for b in range(4)]
        ok(f"{name}: F_n(U), Z_n(U) and the stored law of each of four batches = sums over all 41^4 paths",
            np.allclose(np.exp(f.run(small.U, L)), J.sum((0, 1, 2)), rtol=1e-10)
           and abs(math.exp(grid.log_z(f.run(small.U, L))) / J.sum() - 1) < 1e-10 and np.allclose(np.exp(f.stored(L)), sm, atol=1e-12)
           and (np.ptp(f.stored(L), axis=0).max() == 0) == (name == "constant"))
    s, segs, _ = redraw(particles=False)
    tau, n = segs[3]
    LL, g = s.L[tau:tau + n], s.grid
    H = s.start("constant", [segs[0][0]], [1.0])
    want = lambda a: np.exp(a + LL.sum(0) - logsumexp(a + LL.sum(0)))
    ok("constant dynamics: the posterior is the start law times the product of all likelihoods", np.allclose(np.exp(
        s.dyn["constant"].run(g.U, LL) - grid.log_z(s.dyn["constant"].run(g.U, LL))), want(g.U), atol=1e-14))
    for d, f in s.dyn.items():
        h = H if d == "constant" else s.start("moving", [segs[0][0]], [1.0])
        a, b = f.run(grid.mix(g.U, h, 0.25), LL), grid.mix(f.run(g.U, LL), f.run(h, LL), 0.25)
        ok(f"{d}: filtering is linear: F_n(0.25 U + 0.75 H') = 0.25 F_n(U) + 0.75 F_n(H') for the three laws",
            np.abs(a - b)[np.exp(a - a.max(1, keepdims=True)) > 1e-12].max() < 1e-9)
    # a missed jump: twelve batches of 20 rows at 10 min, then thirty at 25 min in the same segment
    p, r = A.plant().prob, np.random.default_rng(3)
    X = r.uniform(p.box_lo, p.box_hi, (42, 20, 5))
    b = [dict(x=x, y=p.ysim(x, [[p.emu.theta_s(10.0 if i < 12 else 25.0)]])[0] + 0.1 * r.standard_normal(20)) for i, x in enumerate(X)]
    s = A.Stream(A.plant(), b, [(0, 42)], 1, 1, dynamics=("constant",), particles=False)
    lost = np.exp(s.L[:12].sum(0) - s.L[:12].sum(0).max())
    out, at = s.segment(0, 42, []), int(np.abs(s.grid.x - p.emu.theta_s(25.0)).argmin())
    direct = np.exp(s.L.sum(0) + s.grid.U - logsumexp(s.L.sum(0) + s.grid.U)) @ (p.err_zero + p.err_scale * s.grid.x)
    ok(f"... in logs: a level that has lost everything representable ({s.L[:12].sum(0)[at] - s.L[:12].sum(0).max():.0f} nats) is won back by later "
        f"data", lost[at] == 0.0
       and abs(out[-1]["post"]["constant flat"][0] - direct) < 1e-9 and direct > 20 and out[11]["post"]["constant flat"][0] < 11)
    fine = grid.Grid(0.0, 3.0)
    m, sd, lo, hi = fine.stats(np.log(np.maximum(1 - np.abs(fine.x - 1.0) / 0.5, 1e-300)) + fine.U)                 # a triangular density on [0.5, 1.5]
    q = 0.5 + 0.5 * math.sqrt(2 * 0.025)
    ok("stats: mean, sd and central 95 % interval of a triangular density",
        max(abs(m - 1), abs(sd - 0.5 / math.sqrt(6)), abs(lo - q), abs(hi - (2 - q))) < 1e-5,
       f"{m} {sd} {lo} {hi}")


def t_refine():
    """1,201 points against 3,601: every arm's numbers on development redraws at 20 rows (the narrowest posteriors) and at 4."""
    for arm, dyn in (("R20", A.DYNAMICS), ("P20", A.DYNAMICS), ("R4", ("constant", "hazard"))):
        a, b = (redraw(arm, dynamics=dyn, particles=False, points=k) for k in (1201, 3601))
        cells = [c for c in A.RAW if c.split()[0] in dyn]
        d = {k: max(np.abs(col(a[2], c, i) - col(b[2], c, i)).max() for c in cells) for i, k in enumerate(("mean", "sd", "lower", "upper"))}
        z = max([abs(x - y) for r, q in zip(a[2], b[2]) for v in r["lz"] for x, y in zip(r["lz"][v], q["lz"][v]) if y > -50], default=0.0)
        sd = min(col(b[2], c, 1).min() for c in cells)
        same = all(r["fired"] == q["fired"] and all((x > A.CUT) == (y > A.CUT) for v in r["lz"] for x, y in zip(r["lz"][v], q["lz"][v]))
            for r, q in zip(a[2], b[2]))
        ok(f"{arm}, {len(a[2])} batches, {len(cells)} filters: 1,201 points against 3,601: means within {d['mean']:.5f} min, sds {d['sd']:.5f}, "
            f"interval ends "
           f"{max(d['lower'], d['upper']):.5f}, log evidence ratios {z:.5f}; every veto the same (narrowest posterior: sd {sd:.3f} min, "
           f"{sd / (29 / 1200):.1f} steps)",
           d["mean"] < 1e-3 and d["sd"] < 1e-3 and max(d["lower"], d["upper"]) < 6e-3 and z < 5e-3 and same and sd < 0.08)


# ------------------------------------------------------------------------------------------------ against the tools and filters that exist
def t_diag():
    """tools/diag_constant_theta.py, run itself on one R4 redraw (seed 1080, split 400)."""
    f = "figs/recall/s13/brpc_compare/runs/ours_R4_s1080_k400.json"
    if not (C.ROOT / f).is_file():
        print(f"SKIP  {f} is not here (figs/ is not in the repository)")
        return
    keep, init = (list(sys.argv), list(sys.path)), D.ThetaPF.__init__
    import glob
    real = glob.glob
    with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
        try:
            sys.argv, glob.glob = ["diag", "R4",
                td], lambda pat, **k: [f] if pat == "figs/recall/s13/brpc_compare/runs/ours_R4_*.json" else real(pat, **k)
            runpy.run_path(str(C.ROOT / "tools/diag_constant_theta.py"), run_name="__main__")
        finally:
            (sys.argv, sys.path), glob.glob, D.ThetaPF.__init__ = keep, real, init          # the tool patches the filter's constructor
        (d,) = json.loads((Path(td) / "R4.json").read_text(encoding="utf-8")).values()
    truth, rmse = np.array(d["truth"]), lambda e: math.sqrt(((np.array(e) - truth) ** 2).mean())
    kw = dict(dynamics=("constant",), particles=False)
    (s, segs, a), (_, _, b) = redraw("R4", 1080, 400, measure="points", **kw), redraw("R4", 1080, 400, **kw)
    flat, study, want = col(a, "constant flat"), col(b, "constant flat"), np.array(d["est"]["cflat"])
    ok(f"constant flat = the diagnostic's flat numbers on all {len(want)} batches, with its rule (every grid point the same mass): largest "
        f"difference "
       f"{np.abs(flat - want).max():.1e} min", np.abs(flat - want).max() < 1e-9 and len(want) == 288)
    e = np.abs(study - want)
    ok(f"... with the study's trapezoid masses: at most {e.max():.4f} min away (posteriors on an edge, where the diagnostic counts the end point "
        f"twice), mean "
       f"{e.mean():.5f}; RMSE {abs(rmse(study) - rmse(want)):.5f} apart", e.max() < 0.01 and e.mean() < 1e-3 and abs(rmse(study) - rmse(want)) < 1e-3)
    st, _, _ = real_stream("R4", 1080, 400)
    est, hist = np.full(len(want), nan), {}                     # its second number: 0.25 U + 0.75 the posterior of the true level's last visit
    for (tau, n), x in zip(segs, st.segments):
        L = s.L[tau:tau + n]
        P0 = s.grid.U if x["reg"] not in hist else grid.mix(s.grid.U, s.start("constant", [hist[x["reg"]]], [1.0])[0], 0.25)
        est[tau:tau + n] = [s.summary(s.dyn["constant"].run(P0, L[:k + 1]))[0] for k in range(n)]
        hist[x["reg"]] = tau
        if tau not in s.laws["constant"]:                       # the last segment is never closed by the stream
            s.close(tau, tau + n - 1)
    ok("... and a borrowed prior from a stored segment posterior = its history number (the last visit of the true level, given by hand)",
       np.abs(est - np.array(d["est"]["clast"])).max() < 1e-9 and len(hist) == 6)


def spread(make, runs: int) -> np.ndarray:
    """Particle estimates [runs, cells, n] of a query segment with other random numbers in the smoother and the query filters."""
    return np.array([make(10 ** 6 + i) for i in range(runs)])


def t_particles():
    """The moving grid against the particle filter it stands for: saved runs, and repeats of one stream."""
    kw = dict(dynamics=("moving",))
    diff, used, total = {"flat": [], "veto": []}, 0, 0
    keys = [(a, 1080 + i, 400 + 10 * i) for a in ("R4", "R20", "P4", "P20") for i in ((0, 1) if a[0] == "R" else (0,))]
    keys += [("near", 2300, 0), ("syn", 2400, None), ("syn", 2401, None)]
    for key in keys:
        rec = json.loads(json.dumps(D._clean(G.record(*key, **kw))))
        d = Z.saved(key, rec)
        if d is None:
            print(f"SKIP  {G.name_of(*key)}: no saved run here (figs/ is not in the repository)")
            continue
        ok(f"{G.name_of(*key)}: pf flat, pf veto, firing and evidence of its {len(rec['queries']['n'])} queries = the saved run, bit for bit",
            d == [], str(d))
        fake = copy.deepcopy(rec)
        fake["post"]["pf veto"]["mean"][-1] *= 1 + 3e-16
        ok("... (a last-digit change is seen)", Z.saved(key, fake) != [])
        n, seg, fired = np.array(rec["queries"]["n"]), Z.segment_keys(rec), rec["queries"]["fired"]
        lz = np.array([-np.inf if v is None else v for v in rec["lz"]["moving"]["veto"]], float)
        use, old = A.borrows(n, fired, lz, seg), S8.veto_choice(n, fired, rec["queries"]["lam"], seg)
        post = {c: np.array(z["mean"]) for c, z in rec["post"].items()}
        e = {"flat": post["moving flat"] - post["pf flat"], "veto": np.where(use, post["moving veto"], post["moving flat"]) - np.where(old,
            post["pf veto"], post["pf flat"])}
        away = use != old
        near_cut = np.abs(A.frozen(n, lz, seg) - A.CUT)[away]
        ok(f"... veto decisions equal at {int((~away).sum())} of {len(n)}" + (f"; the others within {near_cut.max():.2f} of the cut in log evidence"
            if away.any() else ""),
           away.mean() < 0.02 and (not away.any() or near_cut.max() < 0.35))
        th = np.array(rec["queries"]["theta"])
        for c in e:
            diff[c].append((e[c][~away], th[~away]) if c == "veto" else (e[c], th))
        used, total = used + int(use.sum()), total + len(n)
    if total:
        for c, v in diff.items():
            m, x, five = np.array([y.mean() for y, _ in v]), np.concatenate([y for y, _ in v]), np.concatenate([t for _, t in v]) < 7.5
            se = m.std(ddof=1) / math.sqrt(len(m))
            ok(f"moving {c} - pf {c} over {len(x)} queries of {len(v)} saved runs: mean {x.mean():+.5f} min (runs {m.mean():+.5f} +- {se:.5f}), sd "
               f"{x[~five].std():.4f} above 5 min and {x[five].std():.4f} at 5 min, 99 % within {np.quantile(np.abs(x), 0.99):.3f}: Monte Carlo error",
               abs(m.mean()) < max(4 * se, 0.002) and 0.005 < x[~five].std() < 0.03 and x[five].std() < 0.1 and np.quantile(np.abs(x), 0.99) < 0.12)
        ok(f"... borrowed at {used} of {total} queries", used > 500)
    # repeats: a v5.14 stream (first visit and revisit) and an R20 revisit
    xs, e = G4.draw(DEV)
    a, bb = G4.levels(17.5, 2, "up")
    b4 = G4.stream(xs, e, a, bb, 4, 0.0)
    st, segs, _ = real_stream("R20", DEV, SPLIT)
    k = next(i for i, x in enumerate(st.segments) if x["revisit"])
    cases = {"syn 17.5 min, gap 2": (b4, [(0, 12), (12, 12)], (24, 6)), "R20 revisit": (st.batches, segs[:k], segs[k])}
    for what, (bs, closed, (tau, n)) in cases.items():
        def once(seed, **o):
            s = A.Stream(A.plant(), bs, [*closed, (tau, n)], seed, 7, **o)
            ents = [x for t, m in closed for x in s.close(t, t + m - 1)]
            return s.segment(tau, n, ents)
        rows = once(1, dynamics=("moving",), particles=False)
        fired = np.array([r["fired"] for r in rows])
        reps = spread(lambda i: [[r["post"][c][0] for r in x] for x in (once(i, dynamics=()),) for c in ("pf flat", "pf veto")], 50)
        g = np.array([col(rows, "moving flat"), col(rows, "moving veto")])
        # (the floor: flat at n = 1 is an even grid of particles, without noise to speak of)
        z = (reps.mean(0) - g) / np.maximum(reps.std(0, ddof=1) / math.sqrt(len(reps)), 1e-4)
        ok(f"{what}, n = 1..{n}, 50 repeats of smoother and filter: the particle means spread around the grid's numbers (largest |z| "
            f"{np.abs(z).max():.1f} of {z.size}; sd of "
           f"one run {reps.std(0).min():.3f}-{reps.std(0).max():.3f} min)", np.abs(z).max() < 4 and fired.all() and reps.std(0).max() < 0.06)
    # why decision 4 has no limit on the sd: two batches of development redraws where one run was 1.2 and 0.6 min off
    for seed, t, n, level, (lo, hi) in ((9000, 283, 8, 5, (0.3, 0.7)), (9001, 136, 5, 10, (1.2, 2.2))):
        st = real_stream("R4", seed, SPLIT + 1)[0]
        bs = st.batches[t + 1 - n:t + 1]         # a segment's first n batches: its flat filters need nothing before them
        last = lambda i, M=1024, **o: A.Stream(A.plant(), bs, [(0, n)], i, 7, M, **o).segment(0, n, [])[-1]["post"]
        g = [last(1, dynamics=("moving",), particles=False, points=p)["moving flat"][0] for p in (grid.POINTS, 4 * (grid.POINTS - 1) + 1)]
        v = {M: np.array([last(100 + i, M, dynamics=())["pf flat"][0] for i in range(k)]) for M, k in ((1024, 60), (4096, 30))}
        s = A.Stream(A.plant(), bs, [(0, n)], 1, 7, dynamics=("moving",), particles=False)
        f = s.dyn["moving"].run(s.grid.U, s.L)
        peaks = int(((f[1:-1] > f[:-2]) & (f[1:-1] >= f[2:]) & (f[1:-1] > f.max() - 4)).sum())
        rms = {M: math.sqrt(((x - g[0]) ** 2).mean()) for M, x in v.items()}
        ok(f"batch {t} of R4_s{seed}_k{SPLIT + 1} ({level} min, n = {n}), a posterior of {peaks} modes: runs of 1,024 particles scatter by "
           f"{v[1024].std(ddof=1):.2f} min, their root mean square error falls from {rms[1024]:.2f} to {rms[4096]:.2f} min with 4,096, and four times "
           f"the points move the grid by {abs(g[1] - g[0]):.0e} min: the error is the particles', not the grid's", peaks > 1
           and C.LEVELS[int(st.batches[t]["reg"])] == level and lo < v[1024].std(ddof=1) < hi and rms[4096] < 0.8 * rms[1024]
           and abs(g[1] - g[0]) < 1e-3)


def t_selection():
    """The selection is the existing one, frozen after six batches."""
    for arm, seed, split in (("R4", DEV, SPLIT), ("R20", 1080, 400)):
        s, segs, rows = redraw(arm, seed, split, dynamics=("moving",) if seed != DEV else ("constant",), particles=False)
        st, _, sid = real_stream(arm, seed, split)
        bank, ents, bad, i, n_fired = C.Bank(st.batches, segs, seed, sid, 8), [], [], 0, 0
        for g, (tau, length) in enumerate(segs):
            six = None
            for n in range(1, length + 1):
                r = rows[i]
                if n <= 6 and ents:
                    q = bank.query(tau, n, ents, {"o": (C.EPS, C.W25)})
                    sel = P.select(bank, q["D2"], n)
                    six = None if sel is None else (np.asarray(ents)[sel["pos"]].tolist(), sel["w"].tolist())
                    bad += [i] * ((r["win"], r["k"], r["fired"], r["d2"]) != (q["rules"]["o"]["win"], q["rules"]["o"]["k"], q["rules"]["o"]["fired"],
                        float(q["D2"].min())))
                got = None if r["sel"] is None else (r["sel"][0].tolist(), r["sel"][1].tolist())
                bad += [i] * (got != six or (r["n"], r["seg"], r["t"]) != (n, g, tau + n - 1))
                n_fired, i = n_fired + r["fired"], i + 1
            ents += bank.close(tau, tau + length - 1)
        ok(f"{arm}, seed {seed}: entrances, weights, windows and distances at every one of {i} batches = core.Bank.query's (dim_screen.rule, eps "
            f"0.45); from n = 7 "
           f"on those of n = 6 ({n_fired} fire)", not bad and i == len(rows) and n_fired > 20, str(bad[:4]))
        f = C.ROOT / f"figs/recall/s08/v5.8/{G.name_of(arm, seed, split)}.json"
        if seed != DEV and f.is_file():
            Q = json.loads(f.read_text(encoding="utf-8"))["queries"]
            mine = [(r["t"], r["k"], r["win"]) for r in rows if r["seg"] and r["n"] <= 6]
            ok("... and k and the windows within eps of the saved v5.8 run",
                mine == [(t, k, a + b) for t, k, a, b in zip(Q["t"], Q["k"], Q["n_same_in"], Q["n_diff_in"])])


# ------------------------------------------------------------------------------------------------ memory, veto, refresh
def t_veto():
    """Z_n(0.75 H + 0.25 U) / Z_n(U) > 1/2 iff Z_n(H) / Z_n(U) > 1/3, each side filtered on its own; one decision per dynamics."""
    s, segs, rows = redraw(particles=False)
    n, both, worst, off = 0, [0, 0], 0.0, 0
    for r in rows:
        if r["sel"] is None or r["n"] > 6:
            continue
        tau, L = r["t"] - r["n"] + 1, s.L[r["t"] - r["n"] + 1:r["t"] + 1]
        for d in A.STORED:
            f = s.dyn[d]
            H, u = s.start(d, *r["sel"]), grid.log_z(f.run(s.grid.U, L))
            for i, h in enumerate(H):
                R0 = f.run(grid.mix(s.grid.U, h, 0.25), L)               # the mixture prior itself through the filter
                half, z = grid.log_z(R0) - u, math.exp(grid.log_z(f.run(h, L)) - u)
                lam = 1 / (1 + math.exp(-half))                          # v5.8's number
                worst = max(worst, abs(math.exp(half) - (0.75 * z + 0.25)) / math.exp(half))
                off += len({half > math.log(0.5), z > 1 / 3, lam > S8.LAM_CUT, r["lz"][d][i] > A.CUT}) != 1
                off += abs(s.summary(R0)[0] - r["post"][f"{d} {list(A.TAUS)[i]}"][0]) > 1e-9
                n, both[z > 1 / 3] = n + 1, both[z > 1 / 3] + 1
    ok(f"{n} priors (both dynamics, three laws, development R4): Z(0.75 H + 0.25 U) / Z(U) = 0.75 Z(H) / Z(U) + 0.25 (1e-9), so > 1/2 iff Z(H) / "
        f"Z(U) > 1/3 iff v5.8's "
       f"lam > 1/3, as recorded ({both[0]} blocked, {both[1]} borrowed); the posterior of the mixture prior = the recorded mixture of components",
       worst < 1e-9 and off == 0 and min(both) > 30)
    x = np.array([0.2, 1 / 3 - 1e-9, 1 / 3 + 1e-9, 0.9])
    ok("... on both sides of the cut", ((0.75 * x + 0.25 > 0.5) == (x > 1 / 3)).all()
        and (A.borrows([1] * 4, [True] * 4, np.log(x), range(4)) == [False, False, True, True]).all()
       and not A.borrows([1], [False], [0.5], [0]).any() and not A.borrows([1], [True], [nan], [0]).any())
    m = [1, 2, 6, 7, 8, 1, 2, 3]
    ok("decisions are frozen after n = 6, within their segment only",
        A.borrows(m, [True] * 8, [0, -9, 0, -9, -9, -9, 0, -9], [0] * 5 + [1] * 3).tolist()
       == [True, False, True, True, True, False, True, False])


def replayed(s, rows) -> tuple:
    """(batches where a borrowing arm is not one replay of its segment's batches from the prior of the selection in force, later batches seen)."""
    bad, late = [], 0
    for r in rows:
        if r["sel"] is None:
            continue
        L = s.L[r["t"] - r["n"] + 1:r["t"] + 1]
        for d in A.STORED:
            H, u = s.dyn[d].run(s.start(d, *r["sel"]), L), s.dyn[d].run(s.grid.U, L)
            got = [r["post"][f"{d} {x}"][0] for x in A.TAUS]
            bad += [r["t"]] * int(np.abs(np.array([s.summary(grid.mix(u, h, 0.25))[0] for h in H]) - got).max() > 1e-8)
        late += r["n"] > 6
    return bad, late


def t_memory():
    """Stored laws and the refresh."""
    s, segs, rows = redraw(particles=False)
    U, share, moving = s.grid.U, [], []
    for tau, n in segs[:-1]:
        laws = {d: np.array([s.laws[d][t] for t in range(tau, tau + n)]) for d in A.STORED}
        one = U + s.L[tau:tau + n].sum(0)
        share.append(np.ptp(laws["constant"], axis=0).max() == 0 and np.allclose(np.exp(laws["constant"][0]), np.exp(one - logsumexp(one)),
            atol=1e-13))
        moving.append(np.abs(np.exp(laws["moving"][0]) - np.exp(laws["moving"][-1])).sum() > 1e-3)
    ok("constant dynamics store one law per closed segment, its flat-start posterior from all its batches (whatever was borrowed there); moving ones "
        "a law per entrance",
       all(share) and all(moving) and len(share) == 23)
    r = max((r for r in rows if r["fired"]), key=lambda r: len(r["sel"][0]))
    a, w = r["sel"]
    seg = np.searchsorted([t for t, _ in segs], a, side="right") - 1
    H = sum(w[seg == g].sum() * np.exp(s.laws["constant"][segs[g][0]]) for g in set(seg))
    ok(f"the selected weights of a segment's entrances add up ({len(a)} entrances of {len(set(seg))} segments): H_n = sum over segments of that sum "
        f"times its one posterior; nothing is "
       "multiplied", np.allclose(np.exp(s.start("constant", a, w)[0]), H, atol=1e-13) and len(set(seg)) < len(a) and abs(w.sum() - 1) < 1e-12)
    z0, sc = s.p.prob.err_zero, s.p.prob.err_scale
    m, off = z0 + sc * s.grid.x, 0.0
    for d in A.STORED:
        p = np.exp(s.start(d, a, w))
        for q, taus in zip(p, A.TAUS.values()):  # in minutes: the truncated normal's own moments averaged over the undispersed law
            law = [(m, m ** 2) if t == 0 else (x.mean(), x.var() + x.mean() ** 2) for t in taus
                for x in (truncnorm((1 - m) / (t or 1), (30 - m) / (t or 1), loc=m, scale=t or 1),)]
            off = max(off, *(abs(q @ m ** (k + 1) - np.mean([p[0] @ v[k] for v in law])) for k in (0, 1)))
    ok(f"the dispersed laws: first and second moment of theta ~ TN(x, tau^2) on [1, 30] min, x ~ the undispersed law, tau 1.146 or 0, 0.5, 1, 2 min "
        f"(scipy; within {off:.4f})", off < 5e-3)
    bad, late = replayed(s, rows)
    ok(f"every arm = one replay of the segment's batches from its prior: that of n up to 6, that of n = 6 afterwards ({late} later batches)", not bad
        and late > 50, str(bad[:4]))
    i = next(i for i, r in enumerate(rows) if r["fired"])
    f, x = rows[i], rows[0]
    ok("without a firing rule every arm is its dynamics' flat; the first segment has no history", not x["fired"] and all(
        x["post"][f"{d} {a}"] == x["post"][f"{d} flat"] for d in A.STORED for a in A.TAUS) and all(not r["fired"] for r in rows if r["seg"] == 0)
        and f["post"]["constant veto"] != f["post"]["constant flat"])


# ------------------------------------------------------------------------------------------------ what the arms see; the drifting streams
class Blind(dict):
    """A batch that remembers which of its fields were read."""
    read: set = set()

    def __getitem__(self, k):
        Blind.read.add(k)
        return super().__getitem__(k)


def t_blind():
    """No arm sees the truth, a level, or the kind of the stream."""
    st, segs, sid = real_stream("R20", DEV, SPLIT)
    r, Blind.read = np.random.default_rng(5), set()
    go = lambda bs: A.run_stream(A.Stream(A.plant(), bs, segs, DEV, sid), segs)
    a = go(st.batches)
    b = go([Blind(b, th=r.normal(size=1), reg=int(r.integers(99)), seg=0, rows=None) for b in st.batches])
    np.random.seed(12345)                        # and numpy's global generator, which the detector uses, plays no part
    c = go(st.batches)
    flat = lambda rows: json.dumps(D._clean([dict(x, sel=None if x["sel"] is None else [v.tolist() for v in x["sel"]]) for x in rows]))
    ok("inputs and responses are the only fields of a batch that are read; other truths, levels, rows and another state of numpy's global generator "
        "change no "
       "number of any filter", Blind.read == {"x", "y"} and flat(a) == flat(b) == flat(c))
    seen, S, detect = [], A.Stream, T.detect
    alarms = {k: [5, 11, 20] for k in T.SETTINGS}

    class Spy(S):
        def __init__(self, problem, xy, segments, *rest, **kw):
            super().__init__(problem, xy, segments, *rest, **kw)
            box = self.grid.x[-1] - self.grid.x[0]
            seen.append(dict(segments=segments, arms=[(d.q / box, d.h) for d in self.dyn.values()], unit=self.unit / box, W=self.W,
                S=json.dumps(self.bank.S), rest=[type(x) for x in rest]))
    try:
        A.Stream, T.detect = Spy, lambda x: alarms[x.kind]
        rec = G.record_stress(DEV, M=16)
    finally:
        A.Stream, T.detect = S, detect
    n = sum(len(v) * len(T.CONDITIONS[k]) for k, v in T.SETTINGS.items())
    same = lambda k: len({json.dumps(np.round(x[k], 12).tolist() if k in ("arms", "unit") else x[k]) for x in seen}) == 1
    ok(f"stress: one Stream, so one set of boundaries for every arm, per stream and condition ({n}); it is given batches, boundaries, a seed, a "
        f"stream number and the particle count; every "
       "kind gets the same dynamics, scales (as shares of the box), flat weight and retrieval settings", len(seen) == n == 21
       and all(same(k) for k in ("arms", "unit", "W", "S"))
       and all(x["rest"] == [int, int, int] for x in seen))
    got = [x["segments"] for x in seen]
    want = [T.segments(f["boundaries"][c], f["batches"]) for f in rec["streams"] for c in T.CONDITIONS[f["kind"]]]
    ok("... the detected boundaries are the detector's alarms, the same for every arm", got == want and all(
        f["boundaries"]["detected"] == [5, 11, 20] for f in rec["streams"])
        and Z.check(json.loads(json.dumps(D._clean(dict(rec, M=C.M_PART)))), ("stress", DEV, None)) == [])


def t_stress():
    """The drifting streams are the repository's, the truth and the changes right, the boundaries as defined, the detector causal."""
    st = {k: T.make(k, DEV, T.SETTINGS[k][-1]) for k in T.SETTINGS}
    from calib.run_synthetic_slope_deltaCmp import build_phi2_from_theta_star
    own, x = build_phi2_from_theta_star(phi2_grid=np.linspace(3.0, 12.0, 300), theta_grid=np.linspace(0.0, 3.0, 600))[0], np.linspace(1.0869, 3.0,
        3001)
    low = T.make("mixed", 9004, 0.38)
    ok("the map from theta* to the physical parameter is the runners' own from 1.087 on, bit for bit, and finite down to the mixed generator's 1.02, "
        "where theirs is -inf (seed 9004: "
       "four batches of nan)", np.array_equal(own(x), T.phi2()(x)) and np.isinf(own(1.05))
       and np.isfinite(T.phi2()(np.linspace(1.02, 1.0869, 50))).all()
       and np.abs(low.theta - T.synthetic("mixed", 9004, 0.38).theta_batches).max() < 0.01 and low.theta[0] < 1.03)
    ok("slope: 30 batches of 20, theta* = 1.5 + s t (0.02: the generator inverts theta* on a 0.005 grid), no change; mixed: theta* the generator's "
        "path, two changes at batch starts",
       [len(b["y"]) for b in st["slope"].batches] == [20] * 30 == [len(b["y"]) for b in st["mixed"].batches] and st["slope"].changes == []
       and np.abs(st["slope"].theta - (1.5 + 0.0025 * 20 * np.arange(30))).max() < 0.02
       and np.abs(st["mixed"].theta - T.synthetic("mixed", DEV, 0.38).theta_batches).max() < 0.01
       and st["mixed"].changes == T.synthetic("mixed", DEV, 0.38).cp_batches and len(st["mixed"].changes) == 2)
    d0 = R.plant_frame(0)
    ok("mode0: the 1,200 rows of mode 0 in order, 60 batches, theta the batch mean", len(st["mode0"].batches) == 60 and st["mode0"].changes == []
        and np.array_equal(
        np.concatenate([b["y"] for b in st["mode0"].batches]), A.plant().prob.emu.y_s(d0["NetRevenue"].to_numpy(float)))
        and np.allclose(st["mode0"].theta, d0["CustomerLbd_min"].to_numpy().reshape(60, 20).mean(1)))
    for seed in (DEV, DEV + 3, DEV + 10):
        x, src, i, bad = T.make("mode2", seed, 0.0), T.plantsim("mode2", seed), 0, []
        th = []
        while True:
            try:
                X, y, t = src.next(T.ROWS)
            except StopIteration:
                break
            bad += [i] * int(not np.array_equal(X, x.batches[i]["raw"][0]) or not np.array_equal(y, x.batches[i]["raw"][1])
                or abs(t.mean() - x.theta[i]) > 1e-12)
            th, i = th + t.tolist(), i + 1
        jump = np.flatnonzero(np.abs(np.diff(th)) > 4) + 1
        ok(f"mode2, seed {seed}: row by row = the runner's batches of 20 ({i}, the last of {len(y)} rows); true changes = the batches of the "
            f"{len(jump)} rows after a jump of theta",
           not bad and i == len(x.batches) and x.changes == (jump // 20).tolist() and len(jump) == src._jumps_done)
    b = lambda c, ch=(9, 22, 36, 48, 60), al=(4, 9, 27): T.boundaries(c, 76, list(ch), list(al))
    ok("boundaries: none; the alarms; every change two batches late (beyond the end: dropped); every other change, the first one missed",
        b("uninterrupted") == [] and b("detected") == [4, 9, 27]
       and b("delayed") == [11, 24, 38, 50, 62] and b("missed") == [22, 48] and T.boundaries("delayed", 62, [9, 60], []) == [11]
       and T.boundaries("missed", 30, [9], []) == []
       and T.segments([11, 24], 30) == [(0, 11), (11, 13), (24, 6)] and T.segments([], 30) == [(0, 30)])
    # the detector: its own check of the stream, and causality
    full, keep = T.detect(st["slope"]), T.TOTAL
    try:
        T.TOTAL = 300
        half = T.detect(T.make("slope", DEV, 0.0025))
    finally:
        T.TOTAL = keep
    ok(f"the detector is causal: on the first 15 batches alone it raises the alarms it raises there on the full stream ({half} of {full})",
        half == [i for i in full if i < 15] and half and len(full) > len(half))
    broken = copy.copy(st["slope"])
    broken.batches = [dict(b, y=b["y"] + (i == 7)) for i, b in enumerate(broken.batches)]
    try:
        T.detect(broken)
        ok("... a stream other than the runner's is refused", False)
    except AssertionError as e:
        ok("... a stream other than the runner's is refused", "the detector's stream" in str(e))
    x = T.make("mode2", DEV + 10, 0.0)
    al, broken = T.detect(x), copy.copy(x)
    broken.seed += 1
    try:
        T.detect(broken)
        seen = False
    except AssertionError as e:
        seen = "the detector's stream" in str(e)
    ok(f"the detector on PlantSim (mode2, seed {x.seed}): its runner saw this stream ({len(x.batches)} batches, alarms {al}, changes {x.changes}); "
        f"with another jump plan it is refused", seen and al
       and all(0 < i < len(x.batches) for i in al))
    # the arms on the 1-D problem: the screen's own code on the same stream
    x, segs = st["mixed"], T.segments([9, 17, 24], 30)
    label = "v516 toy"
    fake = SimpleNamespace(seed=DEV, fam=A.toy().prob, label=label, info={}, th_info={}, regime_dist=np.ones((2, 2)),
        segments=[dict(reg=0, s0=0, len=n, tau=t, revisit=False) for t, n in segs],
                           batches=[dict(b, th=np.array([v]), reg=0, seg=0, N=20, lo=None, hi=None, phi=(5.0, [7.0], 5.0))
                           for b, v in zip(x.batches, x.theta)])
    bo = B.Borrow(["flat", "original", "mix:log:0"], calib=True)
    rec = D.screen_stream(fake, C.context().S, M=C.M_PART, horizon=6, s2_modes=("floor",), cov_modes=("none",), seed=DEV, phase="real",
        sources=("flat",), borrow=bo)["borrow"]["res"][S8.V]
    s = A.Stream(A.toy(), x.batches, segs, DEV, D.stream_number(label, DEV, "real", ""))
    rows = A.run_stream(s, segs)
    q = [r for r in rows if r["seg"] and r["n"] <= 6]
    ok(f"the 1-D problem: pf flat, pf veto, firing and evidence = dim_screen.screen_stream's own on a mixed stream, bit for bit ({len(q)} queries, "
        f"{sum(r['fired'] for r in q)} fire)",
       [r["post"]["pf flat"][0] for r in q] == [e[0] for e in rec["flat"]["est"]]
       and [r["post"]["pf veto"][0] for r in q] == [e[0] for e in rec["original"]["est"]]
       and [r["lam"] for r in q] == rec["mix:log:0"]["lam"] and [r["fired"] for r in q] == rec["original"]["fired"] and any(r["fired"] for r in q))
    e = np.concatenate([col(rows, f"moving {c}") - col(rows, f"pf {c}") for c in ("flat", "veto")])
    ok(f"... the moving grid agrees with them (mean difference {e.mean():+.5f}, sd {e.std():.4f} in theta units on [0, 3])", abs(e.mean()) < 0.002
        and e.std() < 0.01)
    ok("... one minute of the scales = 1 / 29 of its box", abs(s.unit - 3 / 29) < 1e-15 and abs(s.dyn["moving"].q - 0.05) < 1e-15)


# ------------------------------------------------------------------------------------------------ the definitions on the saved runs of the existing filter
def as_v516(part: str, seed: int, streams, flat, borrowed, fired, lam, theta, cov=None) -> dict:
    """A record whose every dynamics is the existing particle filter: flat and borrowed estimates (minutes), its evidence as lam."""
    lab = Z.expected(part, seed, streams)
    q = {c: [x[i] for x in lab] for i, c in enumerate((*G.LABELS[part], "n"))}
    N, fired, lam = len(lab), np.array(fired, bool), np.array(lam, float)
    q.update(theta=list(theta), fired=fired.tolist(), lam=lam.tolist())
    with np.errstate(divide="ignore", invalid="ignore"):
        lz = np.log(np.maximum(lam / (1 - lam) - 0.25, 0.0) / 0.75)              # Z(H) / Z(U) from v5.8's number
    lz = [float(z) if f else None for z, f in zip(lz, fired)]
    cell = lambda c: dict(mean=list(flat if c.endswith("flat") else borrowed), sd=[0.0] * N, q025=[0.0] * N, q975=[0.0] * N,
        cov=cov[not c.endswith("flat")] if cov else [1] * N)
    return dict(part=part, queries=q, lz={d: {a: lz for a in A.TAUS} for d in A.STORED}, post={c: cell(c) for c in A.RAW})


def t_definitions():
    """The summary's measures on saved runs of the existing filter alone = the numbers on record."""
    f8, f14, to_min = C.ROOT / "figs/recall/s08/v5.8", C.ROOT / G4.DIR, lambda v: (lambda p: p.err_zero + p.err_scale * np.array(v,
        float))(A.plant().prob).tolist()
    if not ((f8 / "summary.json").is_file() and (f14 / "summary.json").is_file() and (C.ROOT / Z.SAVED["real"]).is_dir()):
        print("SKIP  t_definitions: the saved runs are not here (figs/ is not in the repository)")
        return
    read = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))
    old, got = read(f8 / "summary.json")["plantsim"], {}
    for a in Z.REAL:
        X = {}
        for s, k in G.STUDY_REAL[a]:
            o, w = read(C.ROOT / Z.SAVED["real"] / f"ours_{G.name_of(a, s, k)}.json"), read(f8 / f"{G.name_of(a, s, k)}.json")
            lab = Z.expected(a, s)
            lam, it = np.zeros(len(lab)), iter(w["borrow"]["res"][S8.V][S8.LAM]["lam"])
            for i, (g, _, n) in enumerate(lab):
                lam[i] = next(it) if g and n <= 6 else 0.0
            X[s, k] = as_v516(a, s, (), o["theta"]["flat"], o["theta"]["original"], o["fired"],
                A.frozen([x[2] for x in lab], lam, [x[0] for x in lab]), o["truth"])
        Y = Z.real(X, a)
        got[a] = {c: Y["cells"][c] for c in ("pf flat", "pf veto", "moving veto")}
        v = old[a]["cells"]["veto"]
        x = got[a]["pf veto"]
        ok(f"{a}: first-visit ratio {x['ratio']['value']:.4f}, gain and seed values of the veto on the 30 saved redraws = v5.8's summary; the veto "
            f"rebuilt from Z(H) / Z(U) is the same",
           abs(x["ratio"]["value"] - v["first"]["ratio"]) < 1e-9 and all(abs(p - q) < 1e-9
           for p, q in zip(x["ratio"]["seeds"].values(), v["first"]["ratio_seeds"].values()))
           and (a[0] == "P" or abs(x["gain"]["value"] - v["gain"]) < 1e-9) and x["rmse"] == got[a]["moving veto"]["rmse"]
           and Y["pf"]["veto"]["same"] == Y["pf"]["veto"]["fired"] > 0)
    r4 = {(c, s): round(got["R4"][f"pf {c}"]["rmse"][s]["value"], 3) for c in ("flat", "veto") for s in ("all", "10-25")}
    ok(f"R4 RMSE of the existing filter, all levels and 10-25 min: {tuple(r4.values())} = the numbers the specification and consultation 31 start "
        f"from", r4 == {
        ("flat", "all"): 0.774, ("flat", "10-25"): 0.479, ("veto", "all"): 0.732, ("veto", "10-25"): 0.482} and "0.774 / 0.732" in RUN.spec_text())
    recs, labels = [], Z.expected("syn", 0)
    for s in G4.SEEDS:
        w = read(f14 / f"s{s}.json")
        q = w["queries"]
        at = {x[1:]: i for i, x in enumerate(zip(*(q[c] for c in ("arm", *G.LABELS["syn"], "n")))) if x[0] == "none"}
        take = lambda v: [v[at[x]] for x in labels]
        recs.append(as_v516("syn", s, (), to_min(take(q["flat_est"])), to_min(take(q["original_est"])), take(q["fired"]), take(q["lam"]),
            take(q["theta"]),
                            [take(w["calib"][c]["cov"]) for c in ("flat", "original")]))
    Y, old, bad = Z.syn(recs), read(f14 / "summary.json")["measures"]["none"], []
    for m, g in Z.SETTINGS:
        z, o = Y["settings"][Z.skey(m, g)], old[f"{m:g} min, gap {g:g}, b 4"]
        pairs = dict(ratio=(z["cells"]["pf veto"]["ratio"], o["first"]["ratio"]["veto"]),
            gain=(z["cells"]["pf veto"]["rev"]["mean"], o["rev"]["gain"]["veto"]["mean"]),
                     control=(z["cells"]["pf veto"]["control"]["hi"], o["control"]["gain"]["veto"]["hi"]),
                     by_n=(z["by_n"]["rev"]["pf veto"][4], o["by_n"]["rev"]["veto"][4]),
                     coverage=((z["coverage"]["first"]["pf veto"] + z["coverage"]["rev"]["pf veto"]) / 2, o["cov"]["veto"]["both"]),
                     borrowed=(z["decisions"]["rev"]["pf"]["borrowed"] >= o["counts"]["rev"]["borrow"], True))
        bad += [f"{m} {g} {k}" for k, (x, y) in pairs.items() if abs(x - y) > 1e-9]
    ex, gain = Y["excess"]["n <= 3"]["pf veto"]["value"], Y["gain"]["rev"]["pf veto"]["value"]
    ok(f"syn: ratio, gains, error by n and coverage of the veto in the 12 settings of v5.14's 100 saved seeds = its summary; nine close gaps, n <= "
        f"3: positive excess {ex:.3f}, gain "
       f"{gain:.3f} = consultation 29's 0.141 and 0.111", not bad and (round(ex, 3), round(gain, 3)) == (0.141, 0.111), "; ".join(bad[:4]))
    recs = []
    for s, j in G.STUDY_REAL["near"]:
        w = read(C.ROOT / Z.SAVED["near"] / f"s{s}_r{j:02d}.json")
        q, z = w["queries"], w["rules"]["0.45"]
        at = {(q["b"][i], q["config"][i], q["query"][i], 1): i for i in range(len(q["n"])) if q["kind"][i] == "near"}
        take = lambda v: [v[at[x]] for x in Z.expected("near", s)]
        recs.append(as_v516("near", s, (), to_min(take(q["flat_est"])), to_min(take(z["est"])), take(z["fired"]), take(z["lam"]), take(q["theta"])))
    x = Z.near(recs)["15"]["excess"]["pf veto"]["value"]
    ok(f"near: the veto's mean positive excess at nominal 15 min on v5.13's 30 saved redraws {x:.3f} = v5.15's 0.144 (its limit there: 0.072)",
        round(x, 3) == 0.144)


# ------------------------------------------------------------------------------------------------ readings
def fake(**kw) -> dict:
    """The measures the readings read.  R4: constant flat RMSE 0.74 (0.44 at 10-25 min), moving veto 0.73 (0.48); gains 0.10 (R4), 0.03 (R20);
    moving veto's positive excess 0.4 (n = 1), 0.2 (n <= 3), 0.1 (near), gains 0.12 and 0.18; coverage 0.93.  Every candidate well inside
    every limit; kw {arm: {name: value}}."""
    base = dict(all=0.70, mid=0.42, gain_R4=0.09, gain_R20=0.025, ex1=0.1, ex3=0.05, near=0.02, near10=9.0, rev=0.11, control=0.17, stress={},
                **{f"first_{a}": 1.0 for a in Z.REAL}, **{f"cov_{a}": 0.93 for a in Z.REAL}, **{f"early_{a}": 0.1 for a in Z.REAL})
    v = {c: dict(base, **kw.get(c, {})) for c in Z.CAND}
    ref = dict(dict(all=0.73, mid=0.48, gain_R4=0.10, gain_R20=0.03, ex1=0.4, ex3=0.2, near=0.1, rev=0.12, control=0.18, cov=0.93),
        **kw.get("ref", {}))
    flat = dict(dict(all=0.74, mid=0.44), **kw.get("flat", {}))
    three, t = lambda x: dict(value=x, seeds={1: x, 2: x}), dict(mean=0.0, lo=0.0, hi=0.0)
    rm = lambda x: dict(rmse={"all": three(x["all"]), "10-25": three(x["mid"])}, pairs={k: dict(flat=t, ref=t) for k in ("all", "10-25")})
    cov = lambda x, e: dict(all=three(x), early=three(e), late=three(x))
    Y = {}
    for a in Z.REAL:
        cells = {c: dict(rm(v[c]), ratio=three(v[c][f"first_{a}"]), gain=three(v[c].get(f"gain_{a}", nan)),
            coverage=cov(v[c][f"cov_{a}"], v[c][f"early_{a}"])) for c in v}
        Y[a] = dict(cells=dict(cells, **{Z.FLAT: rm(flat), Z.REF: dict(rm(ref), gain=three(ref.get(f"gain_{a}", nan)),
            coverage=cov(ref["cov"], 0.93))}))
    e = lambda x, r: dict(value=x, ci=[x, x], lo=x, hi=x, of_ref=x / r if r else nan, of_ref_ci=[nan, nan])
    ex = lambda k, r: dict({c: e(v[c][k], r) for c in v}, **{Z.REF: e(r, r)})
    Y["syn"] = dict(excess={"n = 1": ex("ex1", ref["ex1"]), "n <= 3": ex("ex3", ref["ex3"])}, gain={p: ex(p, ref[p]) for p in ("rev", "control")})
    Y["near"] = {"15": dict(excess=ex("near", ref["near"])), "10": dict(excess=ex("near10", 0.1))}
    Y["stress"] = {Z.fkey(*f): dict(cells={c: dict(ratio=v[c]["stress"].get(Z.fkey(*f), 0.9)) for c in v}) for f in Z.FAMILIES}
    for a in (*Z.REAL, "syn"):
        Y[a]["pf"] = {c: dict(dict(batches=1000, mean=0.001, high=800, close=780, fired=200, same=199, q95=0.04, sd=0.09, sd_5=0.2, sd_all=0.1,
            largest=2.0), **kw.get("pf", {}).get(a, {})) for c in ("flat", "veto")}
    return Y


def t_readings():
    """Every reading at its limit, within and beyond the tolerance, nan; each arm by itself; preference, decision, general claim."""
    e, far, one = 5e-10, 1e-6, lambda **k: Z.readings(fake(**k))
    V = one()
    ok("every arm inside every limit: all pass, 19 conditions each; undispersed preferred; the general claim holds",
        all(z["passes"] and z["general_holds"] for z in V["arms"].values())
       and V["choice"] == "constant veto" and "general tracking claim holds" in V["decision"]
       and {len(z["conditions"]) for z in V["arms"].values()} == {19})
    edge = dict(all=("1", min(0.74, 0.98 * 0.73), 1), mid=("1", 0.44, 1), **{f"first_{a}": ("2", 1.02, 1) for a in Z.REAL},
        gain_R4=("2", 0.10 * 2 / 3, -1), gain_R20=("2", 0.02, -1),
                ex1=("3", 0.2, 1), ex3=("3", 0.1, 1), near=("3", 0.05, 1), rev=("3", 0.08, -1), control=("3", 0.12, -1),
                **{f"cov_{a}": ("4", 0.91, -1) for a in Z.REAL})
    for k, (r, lim, side) in edge.items():       # side: the side of the limit that fails; "below constant flat" is strict
        bad, strict = [], k == "mid"
        for c in Z.CAND:
            for v, met in ((lim, not strict), (lim - side * far, True), (lim + side * e, not strict), (lim + side * far, False), (nan, False)):
                V = one(**{c: {k: v}})
                x, others = V["arms"][c], [V["arms"][o]["passes"] for o in Z.CAND if o != c]
                good = (x["met"] == {y: y != r or met for y in "1234"} and x["passes"] is met and x["failed"] == [r] * (not met) and all(others)
                        and V["choice"] == next(o for o in Z.CAND if o != c or met))
                bad += [] if good else [f"{c} {v}: {x['met']}"]
        ok(f"reading {r}, {k}: limit {lim:.4f}" + (" (strictly below)" if strict
            else "") + ", tolerance 1e-9, nan fails; for each arm alone, no other reading or arm touched", not bad, "; ".join(bad))
    c = "constant veto"
    ok("reading 1 asks both: below constant flat and 2 % below moving veto, over all levels and at 10-25 min", [
        one(flat=dict(all=f), ref=dict(all=r), **{c: dict(all=x)})["arms"][c]["met"]["1"] for f, r,
        x in ((0.70, 0.9, 0.71), (0.9, 0.72, 0.71), (0.72, 0.725, 0.71), (0.71, 0.9, 0.71))]
       == [False, False, True, False] and one(ref=dict(mid=0.42))["arms"][c]["failed"] == ["1"])
    for g, lim in ((0.12, 0.08), (0.0, 0.0), (-0.05, 0.0)):
        got = [[one(ref={k: g}, **{x: dict({k: 1.0}, **({k: v} if x == c else {})) for x in Z.CAND})["arms"][c]["passes"] for v in (lim, lim - far)]
            for k in ("rev", "control", "gain_R4", "gain_R20")]
        ok(f"gains against a reference gain of {g}: limit {lim:.2f} (2/3 of the positive part)", got == [[True, False]] * 4)
    ok("reading 3: no positive excess of the reference leaves the arm no room",
        [one(ref=dict(near=0.0), **{x: dict(near=v if x == c else 0.0) for x in Z.CAND})["arms"][c]["passes"]
                                                                              for v in (0.0, far)] == [True, False])
    ok("10 min, and coverage early and late, have no role", all(z["passes"]
        for z in one(**{c: dict(near10=99.0, early_R4=0.0, early_P20=0.0)})["arms"].values()))
    bad = dict(ex1=1.0)
    V = [one(**{x: bad for x in xs}) for xs in ((), Z.CAND[:1], Z.CAND[:2], Z.CAND, Z.CAND[1:2])]
    ok("preference: undispersed, fixed, mixture; none: stop without retuning, the failing readings named",
        [v["choice"] for v in V] == [*Z.CAND, None, "constant veto"]
       and V[3]["decision"] == "stop without retuning" and "constant veto fails reading 3; constant veto + fixed fails reading 3; constant veto + "
       "mixture fails reading 3. Decision: stop" in V[3]["verdict"]
       and "constant veto + fixed (first of the passing arms" in V[1]["decision"])
    f = Z.fkey("mode2", "missed")
    V = [one(**{c: dict(stress={f: v})}) for v in (1.05, 1.05 + e, 1.05 + far, nan)]
    ok("the general claim asks every one of the twelve stress families; it changes no reading; without it: known stationary segments only, the "
        "families "
        "counted", [v["arms"][c]["general_holds"] for v in V]
       == [True, True, False, False] and all(v["arms"][c]["passes"] and v["choice"] == c for v in V) and V[2]["arms"][c]["above"] == [f]
       and "known stationary segments only: above 1.05 times moving veto in 1 of 12" in V[2]["decision"]
       and V[2]["arms"]["constant fixed"]["general_holds"])
    Y = fake()
    Y["stress"].pop(f)
    ok("... a missing family fails it", not Z.readings(Y)["arms"][c]["general_holds"])
    V = [one(pf={a: {k: v}}) for a, k, v in (("R4", "mean", 0.005), ("R4", "mean", -0.006), ("P20", "close", 759), ("syn", "same", 193),
        ("R20", "mean", nan), ("syn", "mean", 0.006))]
    ok("precondition: a moving grid away from the particle filter (mean, share of close batches, vetoes) is the first thing the verdict says, with "
       "what fails and where, and then no arm is chosen although all pass", [v["grid_agrees"] for v in V] == [True] + [False] * 5
       and [v["choice"] for v in V] == ["constant veto"] + [None] * 5 and all(all(z["passes"] for z in v["arms"].values()) for v in V)
       and all(v["verdict"].endswith("Decision: none, because no reading counts") for v in V[1:])
       and all(v["verdict"].startswith("PRECONDITION FAILS, no reading counts") and w in v["verdict"]
       for v, w in zip(V[1:], ("(R4 flat: mean -0.0060; R4 veto: mean -0.0060)",
                               "P20 flat: 759 of 800 batches at 10-30 min within 0.05 min; P20 veto: 759 of 800",
                               "(syn: 193 of 200 vetoes equal)", "R20 veto: mean", "(syn flat: mean +0.0060; syn veto: mean +0.0060)")))
       and one()["verdict"].startswith("constant veto passes"))
    got = []
    for a in (*Z.REAL, "syn"):
        for c in ("flat", "veto"):
            Y = fake()
            Y[a]["pf"][c]["close"] = 0
            got.append(Z.readings(Y)["apart"])
    ok("... the 95 % of close batches is asked of flat and of veto in each of R4, R20, P4 and P20, and not of syn", got == [
        [f"{a} {c}: 0 of 800 batches at 10-30 min within 0.05 min"] for a in Z.REAL for c in ("flat", "veto")] + [[], []])
    V = [one(pf={"P20": z}) for z in (dict(q95=9.0, sd=9.0, sd_5=9.0, sd_all=9.0, largest=99.0), dict(close=760), dict(same=194),
                                      dict(fired=0, same=0))]
    ok("... no role for the sd at 10-30 min, at 5 min and over all, the 95 % point and the largest difference; at the limits (95 % close, 97 % "
       "equal) it holds; a part without a fired query at n <= 6 is named and does not fail",
       all(v["grid_agrees"] and v["choice"] == "constant veto" for v in V)
       and [v["vetoes_not_asked"] for v in V] == [[], [], [], ["P20"]]
       and V[3]["verdict"].startswith("Equal vetoes not asked in P20: no fired query with n <= 6. constant veto passes"))
    r = np.random.default_rng(3)
    n, th = np.tile(np.arange(1, 13), 6), np.repeat([5.0, 10.0, 15.0, 20.0, 25.0, 30.0], 12)
    d, fired = np.where(th < 9, 0.4, 0.03) * r.normal(size=72), np.repeat([False, True, True, True, False, True], 12)
    use, est = r.random(72) < 0.5, dict.fromkeys(("pf flat", "pf veto"), th)
    other = np.where((n <= 6) & fired & (np.arange(72) % 12 != 2), use, ~use)     # equal at five of the six fired queries n <= 6, nowhere else
    run = SimpleNamespace(est=dict(est, **{"moving veto": th + d}), theta=th, n=n, fired=fired, use=dict(moving=use, pf=other))
    z = Z.agreement([run, run], "veto")
    k = sum(abs(x) <= 0.05 for x in d[12:])
    ok(f"the precondition's numbers: mean over all batches; the batches within 0.05 min among those at 10-30 min, not at 5 min ({k} of 60 in a run); "
       "vetoes only of fired queries with n <= 6", max(abs(z["mean"] - d.mean()), abs(z["sd"] - d[12:].std()), abs(z["sd_5"] - d[:12].std()),
           abs(z["sd_all"] - d.std()), abs(z["q95"] - np.quantile(np.abs(np.tile(d[12:], 2)), 0.95)), abs(z["largest"] - np.abs(d).max())) < 1e-15
       and (z["high"], z["close"]) == (120, 2 * k) and 45 < k < 60 and (z["batches"], z["fired"], z["same"]) == (144, 48, 40))
    est, no = {"moving flat": np.array([10.0, 15.05, 5.0, 5.0, 20.0501]), "pf flat": np.array([10.0, 15.0, 5.0, 9.0, 20.0])}, np.zeros(5, bool)
    run = SimpleNamespace(est=est, theta=np.array([10.0, 15.0, 5.0, 5.0, 20.0]), n=np.full(5, 7), fired=no, use=dict(moving=no, pf=no))
    z = Z.agreement([run], "flat")
    ok("... 10 min belongs to them, a close batch at 5 min does not count, a difference of 0.05 min is close, 0.0501 is not",
       (z["high"], z["close"], z["fired"]) == (3, 2, 0))


# ------------------------------------------------------------------------------------------------ the summary on made-up records
def made(key: tuple, mkey: str, dev: bool = True) -> dict:
    """A record with the design's labels, truths and boundaries and made-up numbers that satisfy the records' identities."""
    part, seed, j = key
    rng, more, streams = np.random.default_rng([seed, 0 if j is None else j, 16, G.PARTS.index(part)]), {}, []
    if part in ("stress", "R4bounds"):
        st = {(k, v): T.make(k, seed, v) for k, v in ([("R4", j)] if j is not None else [(k, v) for k in T.SETTINGS for v in T.SETTINGS[k]])}
        for (k, v), x in st.items():
            n = len(x.batches)
            al = [] if k == "R4" else sorted(rng.choice(np.arange(3, n), size=4, replace=False).tolist())
            own = Z.r4_sid(seed) if k == "R4" else C.sid_of("v516", seed, f"{k} {v:g}")
            streams.append(dict(kind=k, setting=v, sid=own, batches=n, changes=x.changes, alarms=al,
                                boundaries={c: T.boundaries(c, n, x.changes, al) for c in T.CONDITIONS[k]}))
        more["streams"] = streams
    lab = Z.expected(part, seed, streams)
    N, names = len(lab), (*G.LABELS[part], "n")
    q = {c: [x[i] for x in lab] for i, c in enumerate(names)}
    n, sid = np.array(q["n"]), None
    if part in ("stress", "R4bounds"):
        th, away = np.array([st[k, v].theta[t] for k, v, t in zip(q["kind"], q["setting"], q["t"])]), np.array([x == 0 for x in q["seg"]])
    elif part == "syn":
        th, away, sid = np.array([G4.levels(x[0], x[1], x[3])[int(x[5] == "first")] for x in lab]), np.zeros(N, bool), C.sid_of("v514", seed)
    elif part == "near":
        rw, d = G3.rows(seed, j), G3.data()
        th, away, sid = np.array([d["min0"][rw[C.LEVELS.index(x[2])]["near"][:x[0]]].mean() for x in lab]), np.zeros(N, bool), C.sid_of("v513", seed,
            f"r{j}")
        more["rows"] = {str(C.LEVELS[l]): dict(hist=rw[l]["hist"].tolist(), near=rw[l]["near"].tolist()) for l in (1, 2)}
    else:
        name, b = G.REAL[part]
        w = S6.design(part, seed)
        th, away = np.array([float(C.LEVELS[w.labels[x[0]]]) for x in lab]), np.array([x[0] == 0 for x in lab])
        sid = D.stream_number(name + "[SEMI-SYNTHETIC]" * (name != "plant1") + "[B20]" * (b == 20), seed, "real", "")
    if part in G.SPLIT:
        of = "R4" if part == "R4bounds" else part
        sid = Z.r4_sid(seed) if part == "R4bounds" else sid
        more.update(labels=S6.design(of, seed).labels, info=dict(zip(("name", "batch"), G.REAL[of]), row_split="both", split_id=j, response="real"))
    rec = dict(part=part, queries=q)
    seg = Z.segment_keys(rec)
    d2 = np.where(away, 9.0, rng.random(N) * 0.27)
    fired = A.frozen(n, d2 <= C.EPS ** 2, seg)
    on, lit = (n <= 6) & ~away, lambda a: [x.item() if hasattr(x, "item") else x for x in a]
    none = lambda a, keep: [float(x) if k else None for x, k in zip(a, keep)]
    lam = np.where(fired, A.frozen(n, np.where(rng.random(N) < 0.1, S8.LAM_CUT, rng.random(N)), seg), 0.0)
    q.update(theta=lit(th), fired=lit(fired), win=lit(np.where(n <= 6, d2 <= C.EPS ** 2, fired).astype(int)), k=lit(fired.astype(int)),
        d2=none(d2, on),
             wtrue=[None] * N if part in ("stress", "R4bounds") else none(rng.random(N), fired), lam=lit(lam))
    scale = 0.05 if part == "stress" else 1.0
    lz = {d: {a: none(np.where(rng.random(N) < 0.1, THIRD, rng.normal(-1, 1.5, N)), fired) for a in A.TAUS} for d in A.STORED}
    post = {}
    for c in A.RAW:
        m = th + scale * rng.normal(size=N) * rng.uniform(0.7, 1.3)
        h, flat = scale * (rng.random(N) + 0.3), post.get(c.split()[0] + " flat")
        z = dict(mean=m, sd=np.round(h, 6), q025=np.round(m - 2 * h, 6), q975=np.round(m + 2 * h, 6))
        if flat:
            z = {k: np.where(fired, v, np.array(flat[k])) for k, v in z.items()}
        z["cov"] = ((z["q025"] <= th) & (th <= z["q975"])).astype(int)
        post[c] = {k: lit(v) for k, v in z.items()}
    if part == "R4bounds":                       # before the first true change: R4's own numbers
        same = made(("R4", seed, j), mkey, dev)["post"]
        for i, t in enumerate(q["t"]):
            for c in post if t < 12 else ():
                for k in G.POST:
                    post[c][k][i] = same[c][k][t]
    return dict(version=G.VERSION, study="v516", part=part, seed=seed, draw=j, sid=sid, M=C.M_PART, synthetic_response=part == "syn", queries=q,
        lz=lz, post=post, seconds=1.0,
                manifest=mkey, development=dev, commit="", **more)


def queries(rec: dict, unit) -> list:
    """The queries of a raw record as dicts, with the arms composed by hand: each veto from its own evidence, frozen at n = 6."""
    out, six, q, part = [], {}, rec["queries"], rec["part"]
    for i in range(len(q["n"])):
        x = dict({k: v[i] for k, v in q.items()}, unit=unit)
        wrong = ("kind", "setting", "condition", "seg")
        seg = tuple(x[k] for k in dict(R4bounds=wrong, syn=("mid", "gap", "order", "stream", "visit"), near=("b", "config", "level"),
            stress=wrong).get(part, ("seg",)))
        own = dict({d: x["fired"] and rec["lz"][d]["veto"][i] > math.log(1 / 3) for d in ("moving", "constant")}, pf=x["fired"] and x["lam"] > 1 / 3)
        if x["n"] == 6:
            six[seg] = own
        x["use"] = own if x["n"] <= 6 else six[seg]
        x["e"], x["cov"], x["w"], x["raw"], x["est"] = {}, {}, {}, {}, {}
        for c in Z.CELLS:
            d, rule = c.split()
            z = rec["post"][c if rule == "flat" or x["use"][d] else d + " flat"]
            x["est"][c], x["e"][c], x["cov"][c], x["w"][c] = z["mean"][i], abs(z["mean"][i] - x["theta"]), z["cov"][i], z["q975"][i] - z["q025"][i]
            x["raw"][c] = abs(rec["post"][c]["mean"][i] - x["theta"])
        x["again"] = {(d, a): x["fired"] and rec["lz"][d][a][i] > math.log(1 / 3) for d in ("moving", "constant") for a in ("fixed", "mixture")}
        out.append(x)
    return out


class Loops:
    """The measures and readings (Y, V) against plain loops over the raw records X; bad = the differences."""

    def __init__(self, X: dict, Y: dict, V: dict):
        self.Y, self.bad, self.n = Y, [], 0
        self.X = {k: queries(r, k[1:]) for k, r in X.items()}
        self.real()
        self.syn()
        self.near()
        self.stress({k: r for k, r in X.items() if k[0] in ("stress", "R4bounds")})
        self.readings(V)

    def eq(self, what, a, b):
        self.n += 1
        if not (abs(a - b) <= 1e-9 or (math.isnan(a) and math.isnan(b))):
            self.bad.append(f"{what}: {a} {b}")

    def tq(self, what, t, v):
        """A t interval over the units."""
        self.eq(what, t["mean"], mean(v))
        if len(v) > 1:
            s = math.sqrt(sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1))
            self.eq(what + " hi", t["hi"], mean(v) + M._tq(len(v) - 1) * s / math.sqrt(len(v)))

    def decisions(self, what, z, v):
        self.eq(what + " queries", z["queries"], len(v))
        self.eq(what + " fired", z["fired"], sum(x["fired"] for x in v))
        self.eq(what + " both", z["both"], sum(x["use"]["moving"] and x["use"]["constant"] for x in v))
        for d in ("pf", "moving", "constant"):
            self.eq(f"{what} {d}", z[d]["borrowed"], sum(x["use"][d] for x in v))
        for d in ("moving", "constant"):
            for a in ("fixed", "mixture"):
                o = [x["raw"][f"{d} {a}"] - x["raw"][f"{d} flat"] for x in v if x["n"] <= 6 and x["fired"] and not x["use"][d] and x["again"][d, a]]
                for k, n in (("reopened", len(o)), ("harmful", sum(y > 1e-9 for y in o)), ("beneficial", sum(y < -1e-9 for y in o)),
                        ("tie", sum(abs(y) <= 1e-9 for y in o)),
                             ("closed", sum(x["n"] <= 6 and x["use"][d] and not x["again"][d, a] for x in v))):
                    self.eq(f"{what} {d} {a} {k}", z[d][a][k], n)

    def real(self):
        self.r = {}
        for a in Z.REAL:
            runs = {k[1:]: v for k, v in self.X.items() if k[0] == a}
            seeds = sorted({s for s, _ in runs})
            seed = lambda f, u: (lambda v: mean([x for x in v if not math.isnan(x)]))([f(v) for (s, _), v in runs.items() if s == u])

            def over(f):                         # per run, the seed's runs, the seeds
                v = [seed(f, u) for u in seeds]
                return mean(v), v
            for c in Z.CELLS:
                y, root = self.Y[a]["cells"][c], lambda on: lambda v: math.sqrt(mean([x["e"][c] ** 2 for x in v if on(x)]))
                for name, on in dict({"all": lambda x: True, "10-25": lambda x: 9 < x["theta"] < 26},
                        **{str(l): (lambda x, l=l: abs(x["theta"] - l) < 1) for l in C.LEVELS}).items():
                    got, by = over(root(on))
                    self.eq(f"{a} {c} RMSE {name}", y["rmse"][name]["value"], got)
                    self.eq(f"{a} {c} RMSE {name}, last seed", list(y["rmse"][name]["seeds"].values())[-1], by[-1])
                    self.r[a, c, "rmse", name] = got
                for vis in ("first", "rev"):
                    got = over(lambda v: mean([x["e"][c] for x in v if x["visit"] == vis and x["n"] <= 3]))[0]
                    self.eq(f"{a} {c} {vis}", y[vis]["value"], got)
                    self.r[a, c, vis] = got
                    for w, on in (("4", lambda x: x["n"] == 4), ("> 6", lambda x: x["n"] > 6)):
                        self.eq(f"{a} {c} {vis} n {w}", y["by_n"][vis][w],
                            over(lambda v: mean([x["e"][c] for x in v if x["visit"] == vis and on(x)]))[0])
                for w, on in (("all", lambda x: True), ("early", lambda x: x["n"] <= 3), ("late", lambda x: x["n"] > 3)):
                    for k, f in (("coverage", "cov"), ("width", "w")):
                        self.r[a, c, k, w] = over(lambda v: mean([x[f][c] for x in v if x["theta"] < 27 and on(x)]))[0]
                        self.eq(f"{a} {c} {k} {w}", y[k][w]["value"], self.r[a, c, k, w])
                self.eq(f"{a} {c} coverage 15", y["cov_level"]["15"], over(lambda v: mean([x["cov"][c] for x in v if abs(x["theta"] - 15) < 1]))[0])
            for c in Z.CELLS:
                f, y = c.split()[0] + " flat", self.Y[a]["cells"][c]
                self.eq(f"{a} {c} ratio", y["ratio"]["value"], self.r[a, c, "first"] / self.r[a, f, "first"])
                self.eq(f"{a} {c} gain", y["gain"]["value"], self.r[a, f, "rev"] - self.r[a, c, "rev"])
                for name, o in (("flat", f), ("ref", "moving veto")):
                    self.eq(f"{a} {c} difference to {o}", y["pairs"]["10-25"][name]["mean"],
                        self.r[a, c, "rmse", "10-25"] - self.r[a, o, "rmse", "10-25"])
            al = [x for v in runs.values() for x in v]
            for vis in ("first", "rev"):
                self.decisions(f"{a} {vis}", self.Y[a]["decisions"][vis], [x for x in al if x["visit"] == vis])
            self.eq(f"{a} largest difference to pf", self.Y[a]["pf"]["veto"]["largest"],
                max(abs(x["est"]["moving veto"] - x["est"]["pf veto"]) for x in al))
            six = [x for x in al if x["fired"] and x["n"] <= 6]
            self.eq(f"{a} fired queries, n <= 6", self.Y[a]["pf"]["veto"]["fired"], len(six))
            self.eq(f"{a} equal vetoes", self.Y[a]["pf"]["veto"]["same"], sum(x["use"]["moving"] == x["use"]["pf"] for x in six))

    def syn(self):
        T_, units, S = {}, sorted(k[1] for k in self.X if k[0] == "syn"), self.Y["syn"]
        for u in units:
            for x in self.X["syn", u, None]:
                T_.setdefault((x["mid"], x["gap"], "control" if x["stream"] == "control" else x["visit"]), []).append(dict(x, unit=u))
        per = lambda v, f: [mean([f(x) for x in v if x["unit"] == u]) for u in units]
        up = lambda c: lambda x: x["e"][c.split()[0] + " flat"] - x["e"][c]
        self.pos, self.gain, exc = {}, {}, {}
        early = lambda v, m=3: [x for x in v if x["n"] <= m]
        for c in Z.BORROWING:
            for g, G_ in (("close", (1, 2, 3)), ("all", (1, 2, 3, 5))):
                cells = [(m, x) for m in (12.5, 17.5, 22.5) for x in G_]
                for n in (1, 3):
                    exc[c, g, n] = [per(early(T_[(*s, "first")], n), lambda x: -up(c)(x)) for s in cells]
                    self.pos[c, g, n] = mean([max(0.0, mean(v)) for v in exc[c, g, n]])
                    y = (S if g == "close" else S["all_settings"])["excess"]["n = 1" if n == 1 else "n <= 3"][c]
                    self.eq(f"syn {c} excess {g} n {n}", y["value"], self.pos[c, g, n])
                for p in ("rev", "control"):
                    self.gain[c, g, p] = mean([mean([up(c)(x) for x in early(T_[(*s, p)])]) for s in cells])
                    self.eq(f"syn {c} gain {g} {p}", (S if g == "close" else S["all_settings"])["gain"][p][c]["mean"], self.gain[c, g, p])
        if len(units) > 1:                       # an interval and a share's interval, the seeds resampled by hand
            at = lambda c, w: mean([max(0.0, sum(a * b for a, b in zip(w, v)) / len(units)) for v in exc[c, "close", 1]])
            b = [(at("constant fixed", w), at("moving veto", w)) for w in M.boot_weights(len(units), 516)]
            for name, v in (("ci", [x for x, _ in b]), ("of_ref_ci", [x / y for x, y in b if y > 0])):
                for a, q in zip(S["excess"]["n = 1"]["constant fixed"][name], np.quantile(v, (0.025, 0.975))):
                    self.eq(f"syn constant fixed, {name}", a, float(q))
        for (m, g, p), v in T_.items():
            z = S["settings"][f"{m:g} min, gap {g:g}"]
            for c in Z.CELLS:
                self.eq(f"syn {m} {g} {p} {c} n 5", z["by_n"][p][c][4], mean([x["e"][c] for x in v if x["n"] == 5]))
                self.eq(f"syn {m} {g} {p} {c} coverage", z["coverage"][p][c], mean([x["cov"][c] for x in early(v)]))
                self.eq(f"syn {m} {g} {p} {c} width", z["width"][p][c], mean([x["w"][c] for x in early(v)]))
            for c in Z.BORROWING:
                if p == "first":
                    f = c.split()[0] + " flat"
                    self.eq(f"syn {m} {g} {c} ratio", z["cells"][c]["ratio"],
                        mean([x["e"][c] for x in early(v)]) / mean([x["e"][f] for x in early(v)]))
                    self.tq(f"syn {m} {g} {c} excess 1", z["cells"][c]["excess_1"], per(early(v, 1), lambda x: -up(c)(x)))
                else:
                    self.tq(f"syn {m} {g} {c} {p}", z["cells"][c][p], per(early(v), up(c)))
            self.decisions(f"syn {m} {g} {p}", z["decisions"][p], v)
        for p in Z.SYN:
            self.decisions(f"syn {p}", S["decisions"][p], [x for k, v in T_.items() if k[2] == p for x in v])

    def near(self):
        near, self.n15 = [x for k in sorted(k for k in self.X if k[0] == "near") for x in self.X[k]], {}
        names = sorted({(x["b"], x["config"]) for x in near})
        self.bad += ["near: not seven configurations"] * (len(names) != 7)
        for lv in (10, 15):
            for c in Z.BORROWING:
                d = {k: [x["e"][c] - x["e"][c.split()[0] + " flat"] for x in near if x["level"] == lv and (x["b"], x["config"]) == k] for k in names}
                for (b, w), v in d.items():
                    self.tq(f"near {lv} {b} {w} {c}", self.Y["near"][str(lv)]["configs"][f"b{b} {w}"]["excess"][c], v)
                pos = mean([max(0.0, mean(v)) for v in d.values()])
                self.eq(f"near {lv} {c}", self.Y["near"][str(lv)]["excess"][c]["value"], pos)
                if lv == 15:
                    self.n15[c] = pos
            self.decisions(f"near {lv}", self.Y["near"][str(lv)]["decisions"], [x for x in near if x["level"] == lv])

    def stress(self, recs):
        """The twelve families, unit = the seed, or R4's redraw; R4's first true change by hand: its thirteenth batch."""
        self.g = {}
        for kind, cond in Z.FAMILIES:
            z, at = self.Y["stress"][f"{kind}, {cond}"], {}
            for key, rec in recs.items():
                first = {f["setting"]: (f["changes"] or [0])[0] for f in rec["streams"] if f["kind"] == kind != "R4"}
                for x in self.X[key] if (key[0] == "R4bounds") == (kind == "R4") else ():
                    if (x["kind"], x["condition"]) == (kind, cond) and x["t"] >= first.get(x["setting"], 12):
                        at.setdefault((0 if kind == "R4" else x["setting"], key[1:]), []).append(x)
            root = lambda c, s, u: math.sqrt(mean([x["e"][c] ** 2 for x in at[s, u]]))
            sets, units = sorted({s for s, _ in at}), sorted({u for _, u in at})
            self.eq(f"{kind} {cond} streams", z["streams"], len(at))
            v = {c: {(s, u): root(c, s, u) for s, u in at} for c in Z.CELLS}
            for c in Z.CELLS:
                self.eq(f"{kind} {cond} {c}", z["cells"][c]["rmse"], mean(list(v[c].values())))
                self.g[kind, cond, c] = mean(list(v[c].values())) / mean(list(v["moving veto"].values()))
                self.eq(f"{kind} {cond} {c} ratio", z["cells"][c]["ratio"], self.g[kind, cond, c])
                self.eq(f"{kind} {cond} {c} first setting", z["cells"][c]["settings"][0], mean([v[c][sets[0], u] for u in units]))
            per = {c: [mean([v[c][s, u] for s in sets]) for u in units] for c in ("constant fixed", "moving veto")}
            self.tq(f"{kind} {cond} difference", z["cells"]["constant fixed"]["diff"], [a - b for a, b in zip(*per.values())])
            b = [np.dot(w, per["constant fixed"]) / np.dot(w, per["moving veto"]) for w in M.boot_weights(len(units), 1080 if kind == "R4" else 516)]
            for a, q in zip(z["cells"]["constant fixed"]["ci"], np.quantile(b, (0.025, 0.975))):
                self.eq(f"{kind} {cond} interval", a, float(q))
            self.decisions(f"{kind} {cond}", z["decisions"], [x for y in at.values() for x in y])

    def readings(self, V):
        r, third, ref = self.r, lambda x: 2 / 3 * max(0.0, x), "moving veto"
        for c in Z.CAND:
            want = [("1", r["R4", c, "rmse", w], lim, op) for w in ("all", "10-25")
                for lim, op in ((r["R4", "constant flat", "rmse", w], "<"), (0.98 * r["R4", ref, "rmse", w], "<="))]
            want += [("2", r[a, c, "first"] / r[a, "constant flat", "first"], 1.02, "<=") for a in Z.REAL]
            want += [("2", r[a, "constant flat", "rev"] - r[a, c, "rev"], third(r[a, "moving flat", "rev"] - r[a, ref, "rev"]), ">=")
                for a in ("R4", "R20")]
            want += [("3", self.pos[c, "close", n], 0.5 * self.pos[ref, "close", n], "<=")
                for n in (1, 3)] + [("3", self.n15[c], 0.5 * self.n15[ref], "<=")]
            want += [("3", self.gain[c, "close", p], third(self.gain[ref, "close", p]), ">=") for p in ("rev", "control")]
            want += [("4", r[a, ref, "coverage", "all"] - r[a, c, "coverage", "all"], 0.02, "<=") for a in Z.REAL]
            got, met = V["arms"][c], {k: True for k in "1234"}
            for x, (k, v, lim, op) in zip(got["conditions"], want):
                m = {"<": v < lim - 1e-9, "<=": v <= lim + 1e-9, ">=": v >= lim - 1e-9}[op]
                met[k] = met[k] and m
                self.eq(f"{c} reading {k} value", x["value"], v)
                self.eq(f"{c} reading {k} limit", x["limit"], lim)
                self.bad += [f"{c} reading {k}: {x['what']}"] * int(x["reading"] != k or x["met"] != m or x["op"] != op)
            above = [f"{a}, {b}" for a, b in Z.FAMILIES if not self.g[a, b, c] <= 1.05 + 1e-9]
            if len(got["conditions"]) != len(want) or (got["met"], got["passes"], got["above"], got["general_holds"]) != (
                    met, all(met.values()), above, not above):
                self.bad.append(f"{c}: readings")
        ps, away = [c for c in Z.CAND if V["arms"][c]["passes"]], []
        for a in (*Z.REAL, "syn"):               # the precondition by hand
            v = [x for k, xs in self.X.items() if k[0] == a for x in xs]
            six = [x["use"]["moving"] == x["use"]["pf"] for x in v if x["fired"] and x["n"] in (1, 2, 3, 4, 5, 6)]
            for c in ("flat", "veto"):
                d = [(x["est"][f"moving {c}"] - x["est"][f"pf {c}"], x["theta"] > 9) for x in v]
                sd = lambda z: math.sqrt(mean([(u - mean(z)) ** 2 for u in z])) if z else nan
                m, y, top = mean([u for u, _ in d]), self.Y[a]["pf"][c], [abs(u) for u, high in d if high]
                k = sum(u <= 0.05 + 1e-9 for u in top)
                for w, got in (("mean", m), ("high", len(top)), ("close", k), ("q95", float(np.quantile(top, 0.95))),
                               ("sd", sd([u for u, high in d if high])), ("sd_5", sd([u for u, high in d if not high])),
                               ("sd_all", sd([u for u, _ in d]))):
                    self.eq(f"{a} {c} {w} of the difference to pf", y[w], got)
                away += [f"{a} {c}: mean"] * int(abs(m) > 0.005)
                away += [f"{a} {c}: {k} of {len(top)} batches"] * int(a != "syn" and 20 * k < 19 * len(top))
            away += [f"{a}: {sum(six)} of {len(six)} vetoes equal"] * int(sum(six) < 0.97 * len(six))
        self.bad += ["precondition"] * int(len(V["apart"]) != len(away) or V["grid_agrees"] != (not away)
                                           or any(not x.startswith(y) for x, y in zip(V["apart"], away)))
        self.bad += ["decision"] * int(V["choice"] != (ps[0] if ps and not away else None))


def folder(td, seeds=None, real: int = 1) -> Path:
    """A folder with its manifest and made-up records: a development set, or the study's own 260 runs (seeds None)."""
    p, m = Path(td), RUN.manifest(seeds, real, seeds is None)
    C.write_manifest(p, m)
    for k, n in G.runs(seeds, real).items():
        D.write_json_atomic(str(p / f"{n}.json"), made(k, m["key"], seeds is not None))
    return p


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        p = folder(td, (9101, 9102, 9103), 2)
        out, go = quiet(Z.main, ["--dir", str(p), "--dev"]), lambda: Z.main(["--dir", str(p), "--dev"])
        m, X = Z.load(p, False)
        Y = Z.measures(X)
        V = Z.readings(Y)
        L = Loops(X, Y, V)
        ok(f"the summary on made-up records ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries, evidence at the cut "
            f"included): RMSE, levels, first visits, revisits, n, "
           f"coverage, widths, settings, near-repeats, stress families, vetoes, reopened and closed decisions, readings and decision = loops over "
           f"the raw records ({L.n} numbers)",
           not L.bad and L.n > 5000, f"{len(L.bad)}: " + "; ".join(L.bad[:5]))
        X2 = {k: copy.deepcopy(r) if k[0] == "R4bounds" else r for k, r in X.items()}
        for k, r in X2.items():
            for c in ("constant flat", *Z.CAND) if k[0] == "R4bounds" else ():
                r["post"][c]["mean"] = [v + 9.0 for v in r["post"][c]["mean"]]
        Y2 = Z.measures(X2)
        V2, own = Z.readings(Y2), {"R4, delayed", "R4, missed"}
        four = lambda V: [V["choice"], [[V["arms"][c][k] for k in ("conditions", "met", "passes", "failed")] for c in Z.CAND]]
        fam = lambda V, c: {g["setting"]: g["value"] for g in V["arms"][c]["general"]}
        ok("R4 under wrong boundaries enters the general claim alone: with its constant filters 9 min off, no condition of the four readings, no "
           "other measure and no other family moves, its two families do", same(four(V), four(V2))
           and all(same(Y[k], Y2[k]) for k in Y if k != "stress")
           and all({k for k, v in fam(V, c).items() if v != fam(V2, c)[k]} == own <= set(V2["arms"][c]["above"]) for c in Z.CAND))
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        at = [md.index(x) for x in (
            "**DEVELOPMENT SET (seeds 9101 9102 9103)", V["verdict"], "## Readings (all four required", "- constant veto: **",
            "- constant veto + fixed: **", "- constant veto + mixture: **",
            "## General claim", "## The aggregates of the readings", "## Real redraws: RMSE", "### R4", "### P20", "## RMSE by level",
            "## Error by n", "## Coverage of the 95 % interval",
            "## Hazard-only bridge", "## Synthetic streams by setting", "## Near-repeats", "### Nominal 15 min", "### Nominal 10 min",
            "## Stress families", "## The vetoes",
            "## Decisions a veto recomputed", "## The moving grid against the particle filter")]
        ok("tables.md: development mark and verdict first, then the readings per arm, the general claim, the tables per level, n and coverage, the "
            "hazard-only bridge, ...; every table whole; printed",
           at == sorted(at) and whole(md) and md in out and "SYNTHETIC RESPONSES" in md)
        ok("tables.md says which families compare the flat filters, and the precondition's table which columns have no role",
           "Under uninterrupted drift no arm has memory, and on slope with detected boundaries almost none is used (the rule hardly ever fires, see "
           "The vetoes): those families compare the flat filters." in md and "| part | filter | batches | mean difference | 10-30 min: "
           "within 0.05 min | equal vetoes, fired, n <= 6 | 95 % within, 10-30 min (no role) | sd, 10-30 min (no role) | sd, 5 min (no role) | sd, "
           "all (no role) | largest (no role) |" in md)
        ok("summary.json: the same verdict, the measures, manifest key, limits, scales", J["readings"]["verdict"] == V["verdict"]
            and len(J["measures"]["syn"]["settings"]) == 12
           and len(J["measures"]["stress"]) == 12 and J["manifest"] == m["key"] and J["taus"]["mixture"] == [0.0, 0.5, 1.0, 2.0]
           and J["limits"]["harm"] == 0.5
           and "not compared with saved runs" in J["saved"])

        def stops(name: str, change, words: str) -> bool:
            f = p / name
            old = f.read_bytes()
            rec = json.loads(old)
            change(rec)
            f.write_text(json.dumps(rec), encoding="utf-8")
            r = refused(go, words) and refused(go, name)
            f.write_bytes(old)
            return r
        hit = lambda r: r["queries"]["fired"].index(True)
        idle = lambda r: r["queries"]["fired"].index(False)

        def key_(r): r["manifest"] = "0" * 64
        def seed_(r): r["seed"] = 9102
        def particles_(r): r["M"] = 512
        def label_(r): r["queries"]["n"][0] = 2
        def truth_(r): r["queries"]["theta"][0] += 1
        def fire_(r): r["queries"]["win"][hit(r)] = 0
        def distance_(r): r["queries"]["d2"][hit(r)] = 0.3
        def evidence_(r): r["lz"]["constant"]["veto"][hit(r)] = None
        def ghost_(r): r["lz"]["moving"]["fixed"][idle(r)] = 0.1
        def lam_(r): r["queries"]["lam"][hit(r)] = 1.5
        def gone_(r): r["post"]["hazard flat"]["mean"][3] = None
        def flat_(r): r["post"]["constant fixed"]["mean"][idle(r)] += 0.01
        def cover_(r): r["post"]["constant flat"]["cov"][5] ^= 1
        def filter_(r): r["post"].pop("hazard flat")
        def sid_(r): r["sid"] += 1
        def mark_(r): r["synthetic_response"] = False
        for f, w in ((key_, "manifest not of this run"), (seed_, "seed not of this run"), (particles_, "M not of this run"),
                (label_, "queries not those"), (truth_, "theta* is not the design's"),
                     (fire_, "does not fire exactly"), (distance_, "does not fire exactly"), (evidence_, "evidence missing"),
                     (ghost_, "evidence missing"), (lam_, "lam outside"),
                     (gone_, "hazard flat: missing values"), (flat_, "constant fixed: does not borrow and is not flat"),
                     (cover_, "constant flat: coverage flags"),
                     (filter_, "filters not those"), (sid_, "stream number"), (mark_, "synthetic mark")):
            ok(f"... a record with a changed {f.__name__.strip('_')} stops the summary, named", stops("syn_s9101.json", f, w), w)

        def late_(r):                            # a decision that changes after n = 6
            q = r["queries"]
            i = next(i for i, n in enumerate(q["n"]) if n == 8 and q["fired"][i])
            q["fired"][i] = False
        def rows_(r): r["rows"]["10"]["hist"][0][0] += 1
        def split_(r): r["info"]["split_id"] = 951
        def alarm_(r): r["streams"][0]["alarms"][0] = 1
        def change_(r): r["streams"][5]["changes"][0] += 1
        def early_(r): r["post"]["hazard flat"]["mean"][3] += 1e-9              # the first condition, late
        def early2_(r): r["post"]["hazard flat"]["sd"][288 + 11] += 1e-9        # the second, missed
        def bound_(r): r["streams"][0]["boundaries"]["missed"][0] = 12
        def number_(r): r["sid"] += 1
        ok("... firing that changes after n = 6; other rows of a near-repeat; another stream of R4",
            stops("R4_s9102_k950.json", late_, "does not fire exactly")
           and stops("near_s9101_r01.json", rows_, "rows not those") and stops("R4_s9102_k950.json", split_, "not the stream of its name"))
        ok("... boundaries that are not those of the alarms; other true changes", stops("stress_s9101.json", alarm_, "boundaries not those")
            and stops("stress_s9101.json", change_, "boundaries not those"))
        ok("... R4 under wrong boundaries: a number before the first true change that is not part R4's, a true boundary among them, another redraw, "
            "another stream number",
           stops("R4bounds_s9101_k950.json", early_, "R4_s9101_k950.json differ before the first true change: hazard flat")
           and stops("R4bounds_s9101_k950.json", early2_, "R4_s9101_k950.json differ before the first true change: hazard flat")
           and stops("R4bounds_s9101_k950.json", bound_, "boundaries not those")
           and stops("R4bounds_s9101_k950.json", split_, "not the stream of its name")
           and stops("R4bounds_s9101_k950.json", number_, "stream number"))
        keep, Z.saved = Z.saved, lambda key, rec: ["original"]
        try:
            ok("... a real redraw whose particle filters are not the saved ones", refused(go, "the particle filters are not the saved ones"))
        finally:
            Z.saved = keep
        f = p / "P4_s9103_k951.json"
        f.rename(p / "away")
        ok("... a missing run", refused(go, "1 of 42 runs missing"))
        (p / "away").rename(f)
        ok("a development folder is not the study's", refused(lambda: Z.main(["--dir", str(p)]), "asked: the study set")
            or refused(lambda: Z.main(["--dir", str(p)]), "committed code"))
        for o in (G.DIR, "figs/recall/s16/V5.16/dev", str(C.ROOT / G.DIR)):
            ok(f"... a development summary into {o.replace(str(C.ROOT), 'ROOT')}: refused",
                refused(lambda: Z.main(["--dir", str(p), "--dev", "--out", o]), "study folder"))
        old = json.loads((p / "manifest.json").read_text())
        for sp in (dict(old["spec"], sha256="0" * 64), {}):
            (p / "manifest.json").write_text(json.dumps(dict(old, spec=sp)))
            ok("... a specification other than the one of the launch" + " (none in the manifest)" * (not sp),
               refused(go, f"{G.SPEC} is not the text of the launch"))
        old["design"]["tau"]["mixture"][3] = 3.0
        (p / "manifest.json").write_text(json.dumps(old))
        ok("... a manifest of another design", refused(go, "the design is not this code's"))
    make, committed, keep = T.make, RUN.check_committed, Z.saved
    with tempfile.TemporaryDirectory() as td:
        try:                                     # the study's names with the drifting streams of development seeds: no study stream is generated here
            T.make, RUN.check_committed = lambda kind, seed, setting: make(kind, seed + 7000 * (kind != "R4"), setting), lambda: None
            p = folder(td)
            there = all(Z.saved(k, json.loads((p / f"{n}.json").read_text(encoding="utf-8"))) is not None for k, n in G.runs().items()
                if k[0] in ("near", "R4"))
            ok("the study's 260 runs with made-up numbers: refused as a development set" + (
                ", and because the particle filters are not the saved ones" if there else ""),
               refused(lambda: Z.main(["--dir", str(p), "--dev"]), "asked: the development set")
               and (not there or refused(lambda: Z.main(["--dir", str(p)]), "not the saved ones")))
            Z.saved = lambda key, rec: []
            quiet(Z.main, ["--dir", str(p)])
        finally:
            T.make, RUN.check_committed, Z.saved = make, committed, keep
        md, J = (p / "tables.md").read_text(encoding="utf-8"), json.loads((p / "summary.json").read_text(encoding="utf-8"))
        ok("... with that comparison off, study mode writes the summary of all 260, not marked development, 30 of 30 redraws of each real part named",
           J["runs"] == 260 and J["development"] is None and J["measures"]["stress"]["R4, missed"]["streams"] == 30
           and "DEVELOPMENT" not in md and whole(md) and len(J["seeds"]) == 40 and J["saved"].count("30 of 30") == 5)


def t_bounds():
    """R4 with every boundary two batches late and with every other one missed: the stream, what an arm gets and does, what is stored."""
    st, _, sid = real_stream("R4", DEV, SPLIT)
    x, box = T.make("R4", DEV, SPLIT), A.plant()
    ok("R4 here is the stream of part R4: the same inputs, responses and truths, 23 true changes, one every 12 batches",
       x.changes == [12 * k for k in range(1, 24)] and len(x.batches) == len(st.batches) == 288
       and all(np.array_equal(a[k], b[k]) for a, b in zip(x.batches, st.batches) for k in ("x", "y"))
       and x.theta.tolist() == [T.minutes(st.fam, b["th"]) for b in st.batches])
    cut = {c: T.segments(T.boundaries(c, 288, x.changes, []), 288) for c in T.CONDITIONS["R4"]}
    ok("late: boundaries 14, 26, .., 278; missed: 24, 48, .., 264 (the changes 12, 36, .., 276, the first included, are not told)",
       T.CONDITIONS["R4"] == ("delayed", "missed") and cut["missed"] == [(24 * k, 24) for k in range(12)]
       and cut["delayed"] == [(0, 14), *((12 * k + 2, 12) for k in range(1, 23)), (278, 10)])
    # ---- what the arms get: every argument of Stream and run_stream
    seen, S, go = [], A.Stream, A.run_stream

    class Spy(S):
        def __init__(self, problem, xy, segments, *rest, **kw):
            seen.append(dict(segments=segments, fields={k for b in xy for k in b}, rest=(*rest, kw), problem=problem))
            super().__init__(problem, xy, segments, *rest, **kw)
    try:
        A.Stream, A.run_stream = Spy, lambda s, segments: (seen[-1].update(run=segments), go(s, segments))[1]
        rec = G.record_bounds(DEV, SPLIT, M=64)
    finally:
        A.Stream, A.run_stream = S, go
    ok("no arm sees the true boundaries: all arms of a condition run in one Stream, given x and y of the batches, the wrong boundaries, the seed, "
       "R4's stream number and the particle count, and nothing else",
       [z["segments"] for z in seen] == [z["run"] for z in seen] == [cut["delayed"], cut["missed"]]
       and all(z["fields"] == {"x", "y"} and z["rest"] == (DEV, sid, 64, {}) and z["problem"] is box for z in seen))
    other, bounds, X = copy.copy(x), T.boundaries, G.Rows("R4bounds")
    other.theta, other.changes = x.theta[::-1].copy(), [5, 77, 200]
    try:
        T.boundaries = lambda c, *_: [t for t, _ in cut[c][1:]]
        G.under(X, other, [], sid, 64)
    finally:
        T.boundaries = bounds
    num = lambda post: {c: {k: z[k] for k in ("mean", "sd", "q025", "q975")} for c, z in post.items()}
    ok("... other true changes and truths under the same wrong boundaries: no filter, evidence or retrieval changes in any number",
       num(X.post) == num(rec["post"]) and same(X.lz, rec["lz"]) and X.q["theta"] != rec["queries"]["theta"]
       and all(same(X.q[k], rec["queries"][k]) for k in ("fired", "win", "k", "d2", "lam")))
    # ---- part R4's filters up to the first true change, then the old segment goes on
    own, q = G.record_real("R4", DEV, SPLIT, M=64), rec["queries"]
    at = {(c, t): i for i, (c, t) in enumerate(zip(q["condition"], q["t"]))}
    ok("before the first true change every filter has part R4's numbers", Z.apart(rec, own) == [])
    X, bounds, told = G.Rows("R4bounds"), T.boundaries, T.CONDITIONS["R4"]
    try:
        T.boundaries, T.CONDITIONS["R4"] = lambda c, n, changes, alarms: changes, ("true",)
        G.under(X, x, [], sid, 64)
    finally:
        T.boundaries, T.CONDITIONS["R4"] = bounds, told
    ok("the same code path told the true boundaries gives part R4 in every number of all 288 batches: filters, evidence, retrieval; so only the "
       "boundaries differ", same(X.post, own["post"]) and same(X.lz, own["lz"]) and len(X.q["n"]) == 288 and max(X.q["n"]) == 12
       and all(same(X.q[k], own["queries"][k]) for k in ("seg", "n", "theta", "fired", "win", "k", "d2", "lam")))
    row = lambda c, t: (q["seg"][at[c, t]], q["n"][at[c, t]], q["scored"][at[c, t]])
    ok("from there on the old segment goes on.  Late: batches 12, 13 are n = 13, 14 of segment 0, batch 14 is n = 1 of the next; missed: batches "
       "12-23 are n = 13-24.  Scored from batch 12",
       [row("delayed", t) for t in (11, 12, 13, 14)] == [(0, 12, 0), (0, 13, 1), (0, 14, 1), (1, 1, 1)]
       and [row("missed", t) for t in (11, 12, 23, 24)] == [(0, 12, 0), (0, 13, 1), (0, 24, 1), (1, 1, 1)] and sum(q["scored"]) == 2 * 276
       and all(rec["post"][c]["mean"][at[w, 12]] != own["post"][c]["mean"][12] for c in ("pf flat", "moving flat", "constant flat") for w in cut))
    # ---- a missed change into a revisit
    s = A.Stream(box, x.batches, cut["missed"], DEV, sid, particles=False)
    rows = A.run_stream(s, cut["missed"])
    lev = [z["reg"] for z in st.segments]
    back = [g for g in range(1, 24, 2) if lev[g] in lev[:g]]                      # the true segments after a missed change that are revisits
    sel = lambda r: None if r["sel"] is None else (r["sel"][0].tolist(), r["sel"][1].tolist())
    kept = all(sel(rows[24 * g + n]) == sel(rows[24 * g + 5]) and (rows[24 * g + n]["seg"], rows[24 * g + n]["n"]) == (g, n + 1)
               for g in range(12) for n in range(6, 24))
    bad, late = replayed(s, rows)
    asked = sum(any(own["queries"]["fired"][12 * g + n] for n in range(6)) for g in back)
    ok(f"a missed change into a revisit ({len(back)} of 12 here) starts no query: n runs on, selection and veto stay those of the merged segment's "
       f"first six batches, every arm is the plain continuation of its filter ({late} later batches); with the true boundary the rule fires at "
       f"{asked} of them", kept and not bad and late > 100 and len(back) > 5 and asked > 5, str(bad[:4]))
    # ---- memory
    one = lambda a, b: (lambda v: np.exp(v - logsumexp(v)))(s.grid.U + s.L[a:b].sum(0))
    law = {d: np.exp(np.array([s.laws[d][a] for a in range(19)])) for d in A.STORED}
    ok("memory of a merged segment, constant dynamics: one law for all 19 entrances, the flat-start posterior of its 24 batches of two levels, which "
       "is neither level's own", s.close(0, 23) == [*range(19)] and np.ptp(law["constant"], axis=0).max() == 0
       and np.allclose(law["constant"][0], one(0, 24), atol=1e-13)
       and min(np.abs(law["constant"][0] - one(*w)).sum() for w in ((0, 12), (12, 24))) > 1e-3)
    pos = law["moving"] @ (box.prob.err_zero + box.prob.err_scale * s.grid.x)
    off = [abs(pos[a] - C.LEVELS[lev[a // 12]]) for a in (0, 1, 2, 3, 15, 16, 17, 18)]
    ok("... moving dynamics: a smoothed law per entrance, which follows the unmarked change (from three batches after it, and in the first four, "
       "each within 2.5 min of its own batch's level)", len({v.tobytes() for v in law["moving"]}) == 19 and max(off) < 2.5 and lev[0] != lev[1])
    z = A.Stream(box, x.batches, cut["delayed"], DEV, sid, particles=False)
    ents = [a for t, n in cut["delayed"][:2] for a in z.close(t, t + n - 1)]
    ok("late: a stored segment holds the last ten batches of its level and the first two of the next (the first one: twelve and two), 7 entrances "
       "(9), under constant dynamics with the posterior of exactly those batches", ents == [*range(9), *range(14, 21)]
       and np.allclose(np.exp(z.laws["constant"][0]), one(0, 14), atol=1e-13)
       and np.allclose(np.exp(z.laws["constant"][20]), one(14, 26), atol=1e-13))


def t_records():
    """The generators: truths, labels, levels; what one filter's numbers may depend on."""
    cond = [(17.5, 2, 4, "up"), (22.5, 5, 4, "down")]
    a, b = G.record_syn(DEV, conditions=cond), G.record_syn(DEV, conditions=cond[::-1], dynamics=("constant",), particles=False)
    n, q = len(a["queries"]["n"]) // 2, a["queries"]
    turn = lambda v: v[n:] + v[:n]
    ok("syn: a filter's numbers do not depend on the other filters run or on the order of the conditions",
        set(b["post"]) == {c for c in A.RAW if c.startswith("constant")} and all(
        turn(b["post"][c][k]) == a["post"][c][k] for c in b["post"] for k in G.POST)
        and turn(b["lz"]["constant"]["fixed"]) == a["lz"]["constant"]["fixed"] and turn(b["queries"]["d2"]) == q["d2"])
    at = lambda **k: [i for i in range(2 * n) if all(q[c][i] == v for c, v in k.items())]
    main_, control = at(visit="rev", stream="main"), at(visit="rev", stream="control")
    ok("syn: first = B, rev = A' at A's level, n = 1..6; the control keeps the main stream's flat filters and only right-level windows",
        [q["theta"][i] for i in at(visit="first")] == [18.5] * 6 + [20.0] * 6
       and [q["theta"][i] for i in main_] == [16.5] * 6 + [25.0] * 6 and len(main_) == len(control) == 12 and all(
           a["post"][c]["mean"][i] == a["post"][c]["mean"][j] for c in Z.FLATS for i, j in zip(main_, control))
           and all(abs(q["wtrue"][i] - 1.0) < 1e-12 for i in control if q["fired"][i]) and any(q["fired"][i] for i in control)
       and all(q["wtrue"][i] == 0.0 for i in at(visit="first") if q["fired"][i]) and any(0 < q["wtrue"][i] < 1 for i in main_))
    r = G.record_near(DEV, 0, sizes=(4, 10))
    q, lab = r["queries"], list(zip(r["queries"]["b"], r["queries"]["level"], r["queries"]["config"]))
    one = lambda c: [r["post"][c]["mean"][lab.index((b, l, "K1of12"))] - r["post"][c]["mean"][lab.index((b, l, "K7of12"))] for b in (4, 10)
        for l in (10, 15)]
    both = [q["fired"][lab.index((b, l, "K1of12"))] and q["fired"][lab.index((b, l, "K7of12"))] for b in (4, 10) for l in (10, 15)]
    ok("near: one entrance or all seven of the same twelve batches are one law under constant dynamics (the same numbers), several under moving ones",
       any(both) and all(
        abs(x) < 1e-9 for x, f in zip(one("constant fixed"), both) if f) and any(abs(x) > 1e-4 for x, f in zip(one("moving veto"), both) if f))
    ok("near: scored against the batch mean of the mode-0 theta, 0.5-2 min below the nominal level",
        all(0.5 <= l - t <= 2.0 for l, t in zip(q["level"], q["theta"])))
    st, segs, _ = real_stream("R20", DEV, SPLIT)
    r = G.record_real("R20", DEV, SPLIT, particles=False, dynamics=("constant",))
    q, seen = r["queries"], []
    want = []
    for g, x in enumerate(st.segments):
        want += [("start" if g == 0 else "rev" if x["reg"] in seen else "first", g, i + 1, 5.0 * (x["reg"] + 1)) for i in range(x["len"])]
        seen.append(x["reg"])
    ok("real parts: every batch of the redraw with its segment, visit, n and level",
        all(w[:3] == g[:3] and abs(w[3] - g[3]) < 1e-9 for w, g in zip(want, zip(q["visit"], q["seg"], q["n"], q["theta"])))
       and len(want) == len(q["n"]) == 60 and want == [(v, g, n, l) for (g, v, n), l in zip(Z.expected("R20", DEV), [w[3] for w in want])])
    e, z = np.array(r["post"]["constant flat"]["mean"]) - np.array(q["theta"]), r["post"]["constant flat"]
    ok("coverage flags: the truth inside the saved interval", z["cov"] == [int(lo <= t <= hi) for lo, t,
        hi in zip(z["q025"], np.round(q["theta"], 6), z["q975"])] and np.isfinite(e).all())


# ------------------------------------------------------------------------------------------------ manifest, seeds, committed code, launcher
def t_manifest():
    st, a, part = RUN.manifest(is_study=True), RUN.manifest((DEV, 9001), 2), lambda r: RUN.parse(r)[0]
    ok("the study: 260 runs, seeds 2600-2639 in syn and stress, the 30 redraws each of v5.13 (near) and v5.8 (R4, R20, P4, P20, and R4 again under "
        "wrong "
       "boundaries); the key does not depend on the seeds",
       {p: sum(part(r) == p for r in st["runs"]) for p in G.PARTS} == dict(syn=40, stress=40, near=30, R4=30, R20=30, P4=30, P20=30, R4bounds=30)
       and {k[1:] for k in G.runs() if k[0] == "R4bounds"} == {k[1:] for k in G.runs() if k[0] == "R4"}
       and st["key"] == a["key"]
       and {"syn_s2600", "stress_s2639", "near_s2300_r00", "near_s2302_r09", "R4_s1080_k400", "P20_s1082_k429"} <= set(st["runs"])
       and all({k[1:] for k in G.runs() if k[0] == p} == {k[1:] for k in S8.runs() if k[0] == p} for p in Z.REAL)
       and {k[1:] for k in G.runs() if k[0] == "near"} == set(G3.runs()) and not st["development"] and a["development"])
    used = {p for p in RUN.CODE}
    ok("... digests of the code a record depends on: this package without summary and tests, the shared core, scales and generators, calib's five, "
        "the detector's modules and wrapper",
       used == {f"tools/recall_const/{f}.py" for f in ("arms", "gen_v516", "grid", "run_v516", "stress")} | {f"tools/recall_explore/{f}.py"
       for f in ("core", "disperse", "gen_v513", "gen_v514")} | {
           f"calib/recall/{f}.py" for f in ("dim_screen", "dim_real", "dim_borrow", "borrow_rules",
           "summarize_v58")} | {"tools/compare_brpc_plantsim.py"}
       and set(st["code"]) == used | {"calib/*.py"} and set(st["data"]) == set(C.DATA) and st["spec"]["file"] == G.SPEC)
    ok("... launch order: the long runs first",
        [part(x) for x in RUN.ordered(a["runs"])] == ["stress"] * 2 + ["P4"] * 4 + ["R4bounds"] * 4 + ["syn"] * 2
           + ["R4"] * 4 + ["R20"] * 4 + ["P20"] * 4 + ["near"] * 4)
    ok("the constants and the readings' limits are the specification's (precheck)", Z.precheck() is None and RUN.spec_numbers() == dict(
        points=1201, h=0.02, eps=0.45, cut=[1.0, 3.0], seeds=[2600.0, 2639.0, 12.0, 4.0]))
    w = A.Stream(A.plant(), [], [], DEV, 1, particles=False).grid.w
    ok("... the manifest's design names the masses that the arms' grid has by default: trapezoid, half a share at both ends",
       st["design"]["masses"] == a["design"]["masses"] == "trapezoid" and np.allclose(w[[0, -1]] * 2, w[1], rtol=1e-12)
       and np.ptp(w[1:-1]) < 1e-18)
    for mod, name, v in ((grid, "POINTS", 1200), (G, "ROWS_B", 10), (A, "TAUS", dict(A.TAUS, mixture=(0.0, 0.5, 1.0, 2.5))),
                         (Z, "AGREE", dict(Z.AGREE, within=0.06)), (Z, "AGREE", dict(Z.AGREE, share=0.9)), (Z, "LOW", 5),
                         (grid, "MEASURE", "points")):
        keep = getattr(mod, name)
        try:
            setattr(mod, name, v)
            ok(f"... another {name}{' (' + str(v) + ')' if name == 'AGREE' else ''}: refused", refused(Z.precheck, "are not"))
        finally:
            setattr(mod, name, keep)
    with tempfile.TemporaryDirectory() as td:
        d, x = str(Path(td) / "dev"), str(Path(td) / "devx")
        go, rec, com = lambda *v: RUN.main(list(v)), G.record, RUN.uncommitted

        def never(*a, **k):
            raise AssertionError("a filter run was started")
        G.record = never
        try:
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            quiet(go, "manifest", "--out", d, "--seeds", "9000")
            ok("a resumed launch with the same code, design and runs passes; other runs are refused", quiet(go, "jobs", "--out", d).split() == [
                "stress_s9000", "P4_s9000_k950", "R4bounds_s9000_k950", "syn_s9000", "R4_s9000_k950", "R20_s9000_k950", "P20_s9000_k950",
                "near_s9000_r00"]
               and refused(lambda: go("manifest", "--out", d, "--seeds", "9000", "9001"), "different: runs"))
            new = lambda *v: ("manifest", "--out", x, *v)
            run = lambda n, o=d: ("run", n, "--out", o)
            for v, w in ((new("--seeds", "9000", "2639"), "study seed of v5.16"), (new("--seeds", "2500"), "study seed of v5.15"),
                    (new("--seeds", "2400"), "study seed of v5.14"),
                         (new("--seeds", "2301"), "study seed of v5.13"), (new("--seeds", "1081"), "study seed of v5.8"),
                         (new("--seeds", "1091"), "frozen v5.12"), (new(), "needs --seeds"),
                         (new("--seeds", "9", "--real", "0"), "at least 1"),
                         (("manifest", "--out", G.DIR, "--seeds", "9000"), "may not write to the study folder"),
                         (("manifest", "--out", G.DIR + "/dev", "--seeds", "9000"), "may not write to the study folder"),
                         (run("syn_s2600"), "study seed of v5.16"),
                         (run("stress_s2600"), "study seed of v5.16"), (run("near_s2300_r00"), "study seed of v5.13"),
                         (run("P20_s1080_k400"), "study seed of v5.8"),
                         (run("R20_s9000_k400"), "split id 400 is the study's"), (run("P4_s9000_k529"), "frozen v5.12"),
                         (run("R4bounds_s9000_k400"), "split id 400 is the study's"), (run("R4bounds_s1080_k400"), "study seed of v5.8"),
                         (run("R4bounds_s9000_k515"), "frozen v5.12"),
                         (run("stress_s1090"), "frozen v5.12"),
                         (run("syn_s9001"), "is not a run of"), (run("syn_s09000"), "not the name of"), (run("E4_s9000_k950"), "not the name of"),
                         (run("near_s9000"), "not the name of"),
                         (run("syn_s9000", x), "manifest.json is missing")):
                ok(f"{' '.join(v).replace(td, 'DIR')}: refused ({w})", refused(lambda: go(*v), w) and not Path(x).exists())
            RUN.uncommitted = lambda root=None: []
            ok("--study: only the study's runs, no --seeds, no --real", all(refused(lambda: go(*v, "--study"), w) for v, w in (
                (run("syn_s9000"), "not a run of the study"), (run("near_s2300_r10"), "not a run of the study"),
                (run("stress_s2600"), "is not a run of"),
                (new("--seeds", "2600"), "takes no --seeds"), (new("--real", "3"), "takes no --real"))))
            G.record = lambda part, seed, j=None: dict(version=G.VERSION, queries=dict(n=[1]), seconds=0.0, ran=[part, seed, j])
            quiet(go, "manifest", "--out", x, "--study")
            quiet(go, *run("stress_s2600", x), "--study")
            quiet(go, *run("R20_s1082_k429", x), "--study")
            z = [json.loads((Path(x) / f"{n}.json").read_text()) for n in ("stress_s2600", "R20_s1082_k429")]
            ok("... from committed code (a stand-in for the filters): the study's manifest and runs go ahead; the JSON has the manifest's key, "
                "development false; a development run into that "
               "folder is refused", len(quiet(go, "jobs", "--out", x).split()) == 260
               and [r["ran"] for r in z] == [["stress", 2600, None], ["R20", 1082, 429]]
               and all(r["manifest"] == st["key"] and r["development"] is False for r in z)
               and refused(lambda: go(*run("syn_s9000", x)), "is not a run of"))
            G.record = never
            shutil.rmtree(x)
            for name in ("tools/recall_const/grid.py", G.SPEC):
                RUN.uncommitted = lambda root=None: [f" M {name}"]
                ok(f"--study with an uncommitted {name}: refused at the launch and at a run, naming the file; the summary in study mode too", all(
                    refused(lambda: go(*v, "--study"), f"equal to HEAD):  M {name}") for v in (new(), run("syn_s2600", x))) and not Path(x).exists()
                    and refused(lambda: Z.main(["--dir", d]), f"equal to HEAD):  M {name}"))
            RUN.uncommitted = com
            f = Path(d) / "manifest.json"
            m = json.loads(f.read_text())
            f.write_text(json.dumps(dict(m, key="0" * 64)))
            ok("an edit of the code during a launch stops the runs that have not started",
                refused(lambda: go(*run("syn_s9000")), "changed since the launch"))
            m["code"]["tools/recall_const/grid.py"] = "0" * 64
            f.write_text(json.dumps(m))
            ok("... and a later launch into the folder", refused(lambda: go("manifest", "--out", d, "--seeds", "9000"),
                "code tools/recall_const/grid.py"))
        finally:
            G.record, RUN.uncommitted = rec, com


def sandbox(root: Path, add: bool = True):
    """A repository with the guarded paths (small stand-ins) and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
        *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\njobs\n"), ("calib/a.py", "a"),
            ("tools/recall_explore/core.py", "c"), ("tools/recall_const/grid.py", "g"),
                       (RUN.WRAPPER, "w"), ("docs/notes/v516_spec.md", "s")):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER) if LAUNCHER.is_file() else (root / RUN.LAUNCHER).write_text("x")
    git("init", "-q")
    git("add", "-A")
    if add:
        git("add", "-f", RUN.LAUNCHER)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", RUN.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("the launcher not added (figs/ is ignored, git status alone is empty): named as not in HEAD", git("status", "--porcelain").stdout == ""
           and RUN.uncommitted(root) == [f"not in HEAD: {RUN.LAUNCHER}"])
        git("add", "-f", RUN.LAUNCHER)
        git("commit", "-q", "-m", "launcher")
        (root / "docs/notes/other.md").write_text("x")
        ok("everything guarded committed: nothing, whatever else is new", RUN.uncommitted(root) == [])
        for name in ("calib/a.py", "tools/recall_explore/core.py", "tools/recall_const/grid.py", RUN.WRAPPER, RUN.LAUNCHER,
                     "docs/notes/v516_spec.md"):
            f = root / name
            old, seen = f.read_text(), []
            f.write_text(old + "# x")
            seen.append(RUN.uncommitted(root))
            f.unlink()
            seen.append(RUN.uncommitted(root))
            f.write_text(old)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen)
                and RUN.uncommitted(root) == [])
        (root / "tools/recall_const/new.py").write_text("x")
        ok("... a new file in tools/recall_const: named", RUN.uncommitted(root) == ["?? tools/recall_const/new.py"])


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$3" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; exit 0 ;;
  jobs) cat "$STUB_JOBS"; exit 0 ;;
esac
[ "$4" = "$STUB_FAIL" ] && exit 3
echo x > "$out/$4.json"
'''


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher is not here (figs/ is not in the repository)")
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        names, slog, jobs = RUN.ordered(G.runs().values()), root / "calls", root / "jobs"
        jobs.write_text("\n".join(names) + "\n")

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(slog),
                STUB_JOBS=str(jobs))
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **env))
        head, out, log = git("rev-parse", "HEAD").stdout.strip(), root / G.DIR, root / "figs/recall/logs/s16_v516_run.log"
        r = go(fail=names[7], BRPC_V516_WORKERS="2")
        ok("a failed run is logged and MISSING, exit code 1; the others are there", r.returncode == 1
            and set(names) - {p.stem for p in out.glob("*.json")} == {names[7]}
           and f"DONE {names[7]} rc=3" in log.read_text() and log.read_text().count("MISSING") == 1, r.stderr)
        t = (out / f"{names[0]}.json").stat().st_mtime_ns
        r = go()
        T_, calls, mod = log.read_text(), slog.read_text().splitlines(), "-m tools.recall_const.run_v516"
        run = lambda n, k=" --study", o=G.DIR: f"{mod} run {n} --out {o}{k}"
        ok("... again: only the missing one runs, exit code 0; START with commit, 0 uncommitted files, 260 runs, 6 workers by default",
            r.returncode == 0
           and (out / f"{names[0]}.json").stat().st_mtime_ns == t and T_.count("ALLDONE") == 2 and "DEVELOPMENT" not in T_
           and all(f"commit {head} dirty 0 runs 260 workers {w}" in T_ for w in (2, 6)))
        ok("... the manifest of the study first, then its jobs, each with --study",
            [c for c in calls if " run " not in c] == [f"{mod} manifest --out {G.DIR} --study", f"{mod} jobs --out {G.DIR}"] * 2
           and sorted(c for c in calls if " run " in c) == sorted([run(n) for n in names] + [run(names[7])])
           and calls[2] in [run(n) for n in names[:2]])
        dev, few = root / "dev", ["stress_s9000", "R4_s9000_k950"]
        jobs.write_text("\n".join(few) + "\n")
        (root / "tools/recall_const/new.py").write_text("x")
        (root / "docs/notes/v516_spec.md").write_text("another text")
        (root / "docs/notes/other.md").write_text("not guarded")
        r = go(BRPC_V516_SEEDS="9000 9001", BRPC_V516_OUT=str(dev), BRPC_V516_REAL="2")
        dl, new = (dev / "s16_v516_run.log").read_text(), slog.read_text().splitlines()[len(calls):]
        ok("a development set: its seeds, folder and log, no --study, marked DEVELOPMENT, uncommitted files counted, the specification too",
            r.returncode == 0
            and {p.stem for p in dev.glob("*.json")} == set(few)
           and "DEVELOPMENT seeds 9000 9001 real 2" in dl and " dirty 2 runs 2" in dl and log.read_text() == T_
           and new[0] == f"{mod} manifest --out {dev} --seeds 9000 9001 --real 2"
           and sorted(new[2:]) == sorted(run(n, "", dev) for n in few))
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), len([c for c in slog.read_text().splitlines() if " run " in c]))
        s = state()
        for env, w in ((dict(BRPC_V516_SEEDS="9000"), "together"), (dict(BRPC_V516_OUT=str(root / "dev2")), "together"),
                (dict(BRPC_V516_REAL="2"), "development runs only"),
                       (dict(BRPC_V516_WORKERS="0"), "WORKERS 0"), (dict(BRPC_V516_WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(td, '.')}: refused, nothing started", r.returncode == 1 and w in r.stderr
                and "Nothing started" in r.stderr and state() == s)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed code, precheck, other code): its words shown, nothing started",
            r.returncode == 1 and "manifest said no" in r.stderr
           and "Nothing started" in r.stderr and state() == s)
        jobs.write_text("")
        r = go()
        ok("... no list of runs: nothing started", r.returncode == 1 and "lists no runs" in r.stderr and state() == s)


def t_smoke():
    d = os.environ.get("BRPC_V516_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V516_SMOKE to the folder of a development launch")
        return
    m, X = Z.load(d, False)
    Y = Z.measures(X)
    L = Loops(X, Y, Z.readings(Y))
    ok(f"the smoke of the launcher ({len(X)} runs, {sum(len(r['queries']['n']) for r in X.values())} queries): every check of a record passed; the "
        f"measures and readings = loops over the raw "
       f"records ({L.n} numbers; none printed)", not L.bad, f"{len(L.bad)} differences")
    ok("... its tables are whole", whole((Path(d) / "tables.md").read_text(encoding="utf-8")) if (Path(d) / "tables.md").is_file() else True)


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in (t_grid, t_filter, t_refine, t_diag, t_particles, t_selection, t_veto, t_memory, t_blind, t_stress, t_bounds, t_records, t_definitions,
            t_readings,
               t_summary, t_manifest, t_committed, t_launcher, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
