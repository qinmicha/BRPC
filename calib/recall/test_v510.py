"""Checks of v5.10, the explanatory audit of the 1-D filter's over-coverage and one-sided misses (specification
docs/notes/v510_spec.md): what the arms' options do in the screen (real 64-particle runs), the window classes (by hand, the design
rebuilt from the seeds against the records, and on v5.9's records against consultation 18's table), the summary
calib/recall/summarize_v510.py by loops on made-up records, every reading at its limits, and the launcher
figs/recall/logs/s10_v510_run.sh.  Run from the repository root:

    python -m calib.recall.test_v510                  # or the named ones: ... t_classes t_readings
    BRPC_V510_SMOKE=<folder of seed 999 runs> python -m calib.recall.test_v510 t_smoke

One line per check; exits 1 on the first failure.  Real runs use seed 999 with 64 particles (not the study's); the summary checks
use records made up here (seeds 997-999); no screen of the study's seeds 1110-1112 is run.  t_v59 (when figs/recall/s09/v5.9 is
here) only reads v5.9's records.  t_smoke (only with BRPC_V510_SMOKE) reads the launcher's development runs of seed 999 (full size)
and checks every interval, window class and measure of them by loops."""
from __future__ import annotations

import copy
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import dim_screen as D
from . import quick_theta_screen as QS
from . import summarize_v52 as S2
from . import summarize_v56 as S6
from . import summarize_v59 as S9
from . import summarize_v510 as S
from . import test_v53 as T3
from . import test_v59 as T9
from .multiregime import make_stream
from .summarize_v52 import f4
from .test_dim_borrow import ok
from .test_v53 import refused

LAUNCHER = D.ROOT / "figs/recall/logs/s10_v510_run.sh"
L59 = D.ROOT / "figs/recall/logs/s09_v59_run.sh"
F_, B_ = S.FLAT, S.W25
DEV = (997, 998, 999)
PH = ("reset", "random")
FULL, MID, SIDE0, SIDE1 = (0.0, 1.0), (0.25, 0.75), (0.0, 0.5), (0.5, 1.0)
ARMOPTS = {"l1k4": "--lam 1 --kappa cov-len:4 --s2 floor", "l1k0": "--lam 1 --kappa cov-len:0 --s2 floor",
           "l0k4": "--lam 0 --kappa cov-len:4 --s2 floor", "l0k0": "--lam 0 --kappa cov-len:0 --s2 floor",
           "l1k4nf": "--lam 1 --kappa cov-len:4 --s2 nofloor"}            # the specification's arms
TUNED25 = "figs/recall/s06/tuned_v56_wflat0.25.json"
SMALL = ("--seeds 999 --design H --borrow_horizon 6 --borrow_full --n_segments 8 --particles 64 --horizon 6 --steps --priors "
         f"distance all flat --by_n --v44 --tuned {TUNED25} --borrow flat original")
WG = {"all": lambda q: True, "full": lambda q: q["wc"] == "full", "partial": lambda q: q["wc"] != "full",
      "partial-mid": lambda q: q["wc"] == "partial-mid", "partial-side": lambda q: q["wc"] == "partial-side",
      **{sd: (lambda q, sd=sd: q["ws"] == sd) for sd in ("left-only", "right-only", "mixed-side")}}     # by hand


class patched:
    """S.design replaced by f inside the block."""
    def __init__(self, f):
        self.f = f

    def __enter__(self):
        self.keep, S.design = S.design, self.f

    def __exit__(self, *a):
        S.design = self.keep


def wclass(wins) -> str:
    """The window class of the windows of a query's batches tau..t, by hand."""
    return "full" if FULL in wins else "partial-mid" if MID in wins else "partial-side"


def wside(wins) -> str:
    """The side of a partial-side query's windows, by hand ('' for the others)."""
    if wclass(wins) != "partial-side":
        return ""
    return "mixed-side" if SIDE0 in wins and SIDE1 in wins else "left-only" if SIDE0 in wins else "right-only"


def small_design(setting, seed, phase):
    """The design of the small runs (design H, eight segments)."""
    return S.design_of(make_stream(int(seed), QS.make_cfg(dict(design="H", n_segments=8, phase_mode=phase))))


# ------------------------------------------------------------------------------------------------ by loops
def queries(js: dict, setting: str, seed: int) -> list:
    """The queries of a run from its raw interval records, by loops: n, visit, fired, window class (the windows of the design's
    batches tau..t, tau from the record), truth and {cell: (L, U)}."""
    out = []
    for st in js["streams"]:
        d = S.design(setting, seed, st["phase"])
        for q in st["steps"]:
            f = q["distance"]["fired"]
            loc = (q["lo_local"], q["hi_local"])
            iv = {F_: loc, B_: (q["distance"]["lo"], q["distance"]["hi"]) if f else loc}
            wins = [(float(d.lo[t]), float(d.hi[t])) for t in range(q["tau"], q["t"] + 1)]
            out.append(dict(n=q["n"], visit=q["visit"], fired=f, wc=wclass(wins), ws=wside(wins), x=q["theta_star"], iv=iv))
    return out


def pick(q: dict, ng: str, vis: str, wg: str) -> bool:
    return q["n"] in T9.NSET[ng] and vis in ("all", q["visit"]) and WG[wg](q)


def seedv(Q: dict, k: str, cell: str, what: str, ng: str, vis: str = "all", wg: str = "all") -> dict:
    """{seed: mean over the seed's picked queries} (diff: below - above)."""
    if what == "diff":
        b, a = (seedv(Q, k, cell, w, ng, vis, wg) for w in ("below", "above"))
        return {s: b[s] - a[s] for s in b}
    return {s: T9.mean([T9.mq(q, cell, what) for q in Q[k, s] if pick(q, ng, vis, wg)]) for s in sorted({s for _, s in Q})}


def setv(Q, k, cell, what, ng, vis="all", wg="all") -> float:
    if what == "diff":
        return setv(Q, k, cell, "below", ng, vis, wg) - setv(Q, k, cell, "above", ng, vis, wg)
    return T9.mean(list(seedv(Q, k, cell, what, ng, vis, wg).values()))


def aggv(Q, cell, what, ng, vis="all", wg="all") -> tuple:
    """(value, {seed: value}) of the aggregate over the eight settings, by loops."""
    if what == "diff":
        (b, bs), (a, as_) = (aggv(Q, cell, w, ng, vis, wg) for w in ("below", "above"))
        return b - a, {s: bs[s] - as_[s] for s in bs}
    ks = sorted({k for k, _ in Q})
    sv = {k: seedv(Q, k, cell, what, ng, vis, wg) for k in ks}
    seeds = sorted({s for _, s in Q})
    return T9.mean([T9.mean(list(sv[k].values())) for k in ks]), {s: T9.mean([sv[k][s] for k in ks]) for s in seeds}


def counts(Q, k, cell, ng, vis="all", wg="all") -> dict:
    qs = [q for s in sorted({s for _, s in Q}) for q in Q[k, s] if pick(q, ng, vis, wg)]
    return dict(queries=len(qs), fired=sum(q["fired"] for q in qs), miss_below=int(sum(T9.mq(q, cell, "below") for q in qs)),
                miss_above=int(sum(T9.mq(q, cell, "above") for q in qs)))


def close(bad: list, name: str, a, b, tol=1e-12) -> None:
    a = math.nan if a is None else a
    if not (a == b or (abs(a - b) <= tol * max(1.0, abs(b)) if a == a and b == b else (a != a and b != b))):
        bad.append(f"{name}: {a} / {b}")


def same_measures(M: dict, Q: dict, seeds, arms=None, ngs=None) -> list:
    """Every block of the measures M[arm] against the loops over Q[arm] (values, seed values, counts, settings of the aggregate)."""
    bad = []
    for a in arms or S.ARMS:
        for wg in S.WGROUPS:
            for ng in ngs or S.NGS:
                for c in S.CELLS:
                    for k in S.SET1:
                        for v in S9.visits(k):
                            got = M[a][wg]["sv"][k][v][ng][c]
                            for m in S9.PMEAS:
                                close(bad, f"{a} {wg} {k} {v} {ng} {c} {m}", got[m], setv(Q[a], k, c, m, ng, v, wg))
                                sv = seedv(Q[a], k, c, m, ng, v, wg)
                                for s in seeds:
                                    close(bad, f"{a} {wg} {k} {v} {ng} {c} {m} seed {s}", got["seeds"][m][str(s)]
                                          if str(s) in got["seeds"][m] else got["seeds"][m][s], sv[s])
                            cn = counts(Q[a], k, c, ng, v, wg)
                            if any(got[w] != cn[w] for w in S9.COUNTS):
                                bad.append(f"{a} {wg} {k} {v} {ng} {c} counts")
                    for v in S9.VIS:
                        got = M[a][wg]["agg"][v][ng][c]
                        for m in S9.PMEAS:
                            x, xs = aggv(Q[a], c, m, ng, v, wg)
                            close(bad, f"{a} {wg} aggregate {v} {ng} {c} {m}", got[m], x)
                            for s in seeds:
                                close(bad, f"{a} {wg} aggregate {v} {ng} {c} {m} seed {s}", got["seeds"][m][str(s)]
                                      if str(s) in got["seeds"][m] else got["seeds"][m][s], xs[s])
                        cn = {w: sum(counts(Q[a], k, c, ng, v, wg)[w] for k in S.SET1) for w in S9.COUNTS}
                        if any(got[w] != cn[w] for w in S9.COUNTS):
                            bad.append(f"{a} {wg} aggregate {v} {ng} {c} counts")
                        if got["settings"] != [k for k in S.SET1 if counts(Q[a], k, c, ng, v, wg)["queries"]]:
                            bad.append(f"{a} {wg} aggregate {v} {ng} {c} settings")
    return bad


def same_sides(PS: dict, Q: dict, seeds) -> list:
    """The partial-side split PS[arm][side][n group][cell] against the loops over Q[arm] (all visits)."""
    bad = []
    for a in S.ARMS:
        for sd in S.SIDES:
            for ng in S.NGS:
                for c in S.CELLS:
                    got = PS[a][sd][ng][c]
                    for m in S9.PMEAS:
                        x, xs = aggv(Q[a], c, m, ng, "all", sd)
                        close(bad, f"{a} {sd} {ng} {c} {m}", got[m], x)
                        for s in seeds:
                            close(bad, f"{a} {sd} {ng} {c} {m} seed {s}", got["seeds"][m][str(s)]
                                  if str(s) in got["seeds"][m] else got["seeds"][m][s], xs[s])
                    cn = {w: sum(counts(Q[a], k, c, ng, "all", sd)[w] for k in S.SET1) for w in S9.COUNTS}
                    if any(got[w] != cn[w] for w in S9.COUNTS) or got["settings"] != [
                            k for k in S.SET1 if counts(Q[a], k, c, ng, "all", sd)["queries"]]:
                        bad.append(f"{a} {sd} {ng} {c} counts or settings")
    return bad


def same_by_setting(C2: dict, Q: dict, seeds, value: float) -> list:
    """Reading 2 by setting against the loops: per setting with full-window n = 1 queries, l1k0's and l0k0's flat coverage, the
    reduction, the contribution (over the number of such settings), per seed; the contributions add up to value."""
    bad = []
    ks = [k for k in S.SET1 if counts(Q["l1k0"], k, F_, "1", "all", "full")["queries"]]
    if list(C2["settings"]) != ks or C2["n_settings"] != len(ks):
        return [f"settings {list(C2['settings'])} / {ks}"]
    sv = {k: [seedv(Q[a], k, F_, "cov", "1", "all", "full") for a in ("l1k0", "l0k0")] for k in ks}
    for k in ks:
        z = C2["settings"][k]
        A, B = (setv(Q[a], k, F_, "cov", "1", "all", "full") for a in ("l1k0", "l0k0"))
        for name, got, want in (("A", z["A"], A), ("B", z["B"], B), ("reduction", z["reduction"], A - B),
                                ("contribution", z["contribution"], (A - B) / len(ks))):
            close(bad, f"{k} {name}", got, want)
        if z["queries"] != counts(Q["l1k0"], k, F_, "1", "all", "full")["queries"]:
            bad.append(f"{k} queries")
        for s in seeds:
            y = z["seeds"][str(s)] if str(s) in z["seeds"] else z["seeds"][s]
            n = sum(not math.isnan(sv[j][0][s]) for j in ks)
            close(bad, f"{k} seed {s} reduction", y["reduction"], sv[k][0][s] - sv[k][1][s])
            close(bad, f"{k} seed {s} contribution", y["contribution"], (sv[k][0][s] - sv[k][1][s]) / n)
    close(bad, "the contributions add up to reading 2's value", sum(z["contribution"] for z in C2["settings"].values()), value)
    close(bad, "the aggregate reduction is reading 2's value", C2["reduction"], value)
    return bad


def md_rows(md: str) -> list:
    """The markdown tables whose rows have another number of unescaped '|' than their header (the first rows shown)."""
    bad, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        n = [len(re.findall(r"(?<!\\)\|", z)) for z in lines[i:j]]
        if len(set(n)) > 1:
            bad.append(lines[i + next(m for m, v in enumerate(n) if v != n[0])][:80])
        i = max(j, i + 1)
    return bad


# ------------------------------------------------------------------------------------------------ s_t^2 reports
def fratios(setting: str, s: int, arm: str, ph: str, T: int) -> np.ndarray:
    """Made-up s_t^2 / noise variance of a stream's T batches: a share of them (random per stream, 0-90 %) at the floor (1),
    the others above it; in the nofloor arm those batches under 1 (where the floor would bind).  The same draws in the arms
    of one lam."""
    lam = int(S.ARMS[arm]["lam"])
    rng = np.random.default_rng([S.SET1.index(setting), s, PH.index(ph), 511, lam])
    at = rng.random(T) < rng.uniform(0.0, 0.9)
    r = np.where(at, 1.0, 1.0 + rng.gamma(2.0, 2.0 if lam else 0.2, T))
    return np.where(at, rng.uniform(0.2, 0.999, T), r) if S.ARMS[arm]["s2"] == "nofloor" else r


def freport(r: np.ndarray, mode: str, hits: int = 0) -> dict:
    """An s_t^2 report (quick_theta_screen.s2_report's fields) of the ratios r, over all batches only."""
    return dict(mode=mode, noise_var=0.04, sigma_eps2_over_noise=1.0, guard_hits=hits,
                by_N={"all": dict(n=int(r.size), mean=float(r.mean()), **{f"q{int(round(100 * q)):02d}": float(np.quantile(r, q))
                                                                         for q in QS.S2_Q}, below=float((r < 0.25).mean()))})


# ------------------------------------------------------------------------------------------------ window classes
def t_classes():
    d = {"reset": dict(w=[MID, SIDE0, FULL, SIDE1, SIDE0, SIDE1, MID, FULL, FULL, MID], tau=[0, 4, 8], len=[4, 4, 2]),
         "random": dict(w=[SIDE1, SIDE1, SIDE0, MID, SIDE0], tau=[0, 3], len=[3, 2])}
    want = {"reset": ["partial-mid", "partial-mid", "full", "full", "partial-side", "partial-side", "partial-mid", "full",
                      "full", "full"],
            "random": ["partial-side"] * 3 + ["partial-mid"] * 2}

    def fake(setting, seed, phase):
        z = d[phase]
        return SimpleNamespace(lo=np.array([w[0] for w in z["w"]]), hi=np.array([w[1] for w in z["w"]]), tau=np.array(z["tau"]),
                               len=np.array(z["len"]))
    rows = [(ph, t, t - z["tau"][g] + 1) for ph, z in d.items() for g in range(len(z["tau"]))
            for t in range(z["tau"][g], z["tau"][g] + z["len"][g])]
    rows = rows[1::2] + rows[::2]                    # phases interleaved, out of order
    x = SimpleNamespace(phase=[r[0] for r in rows], t=np.array([r[1] for r in rows], float), n=np.array([r[2] for r in rows], float))
    with patched(fake):
        got = S.classes("H", 999, x).tolist()
        gs = S.sides("H", 999, x).tolist()
    ok("window classes by hand: any [0, 1] among the segment's batches tau..t -> full; else any [0.25, 0.75] -> partial-mid; else "
       "partial-side (the history so far, not the batch alone; phases apart; any order of the records)",
       got == [want[ph][t] for ph, t, _ in rows], str(got))
    ws = {"reset": ["", "", "", "", "left-only", "mixed-side", "", "", "", ""],
          "random": ["right-only", "right-only", "mixed-side", "", ""]}
    ok("sides by hand: a partial-side query with [0, 0.5] only among tau..t -> left-only, [0.5, 1] only -> right-only, both -> "
       "mixed-side; '' for the other classes", gs == [ws[ph][t] for ph, t, _ in rows]
       and all((g == "") == (c != "partial-side") for g, c in zip(gs, got)), str(gs))
    bad = []
    for s in (997, 998, 999):
        for ph in PH:
            st = {k: make_stream(s, QS.make_cfg(dict(design="H", **S2.CFG1[k], phase_mode=ph)))
                  for k in ("H", "H_nr10", "H_nr18w", "H_stairs80")}
            for k, z in st.items():
                B = list(zip(z.batches, st["H"].batches))
                same = all(np.array_equal(a["x"], b["x"]) and (a["lo"], a["hi"], a["N"]) == (b["lo"], b["hi"], b["N"])
                           and np.allclose(a["y"] - a["f"], b["y"] - b["f"], rtol=0.0, atol=1e-12) for a, b in B)
                theta = all(a["th"] == b["th"] for a, b in B)
                segs = [(g["tau"], g["len"]) for g in z.segments] == [(g["tau"], g["len"]) for g in st["H"].segments]
                if not same or (k != "H" and theta) or segs != (k in ("H", "H_stairs80")) or (
                        len(z.batches) != len(st["H"].batches)) != (k in ("H_nr10", "H_nr18w")):
                    bad.append(f"{s} {ph} {k}")
    ok("summarize_v510.SHARED (seeds 997-999, both phases): H_stairs80 has H's inputs, windows, sizes, noise draws and segments, "
       "H_nr10 and H_nr18w those of H's first batches (shorter streams, other segments); theta* other in each",
       not bad and S.SHARED.startswith("H and H_stairs80 share every batch's input, window, size and noise draw"), str(bad))
    for k in ("H", "P_stairs80"):
        for ph in PH:
            cfg = dict(design="H", **S2.CFG1[k], phase_mode=ph)
            a, b = (make_stream(999, QS.make_cfg(dict(cfg, **x_))) for x_ in ({}, dict(lam=0.0)))
            same = (all(np.array_equal(u[f], v[f]) for u, v in zip(a.batches, b.batches) for f in ("x", "lo", "hi", "N", "th"))
                    and a.segments == b.segments and len(a.batches) == len(b.batches))
            ok(f"the design does not depend on lam ({k}, {ph}): windows, sizes, inputs, theta*, segments the same at lam 0 and 1; "
               "the curves and data differ", same and not any(np.array_equal(u["y"], v["y"]) for u, v in zip(a.batches, b.batches))
               and not np.array_equal(a.f_grid, b.f_grid))
            dz = S.design(k, 999, ph)
            ok(f"... summarize_v510.design is that stream's ({k}, {ph}): lo, hi, N, theta* per batch, tau and length per segment; "
               f"{'no full windows (P)' if k.startswith('P') else 'all four windows of design H'}",
               np.array_equal(dz.lo, [b_["lo"] for b_ in a.batches]) and np.array_equal(dz.hi, [b_["hi"] for b_ in a.batches])
               and np.array_equal(dz.N, [b_["N"] for b_ in a.batches]) and np.array_equal(dz.th, [b_["th"] for b_ in a.batches])
               and dz.tau.tolist() == [g["tau"] for g in a.segments] and dz.len.tolist() == [g["len"] for g in a.segments]
               and set(zip(dz.lo, dz.hi)) == (set(S.WINDOWS_H) - ({FULL} if k.startswith("P") else set())))


def t_v59():
    """Consultation 18's window-class table from v5.9's records (flat, n <= 3, pooled): the classes are the ones it used."""
    d = D.ROOT / "figs/recall/s09/v5.9"
    if not d.is_dir():
        print("SKIP  t_v59: figs/recall/s09/v5.9 is not here")
        return
    tot = {w: [0, 0, 0, 0.0] for w in S.WCLASSES}
    late = {w: [0, 0] for w in S.WCLASSES}
    bad = []
    for k in S.SET1:
        for s in (1100, 1101, 1102):
            js = json.loads((d / f"{k}_s{s}_w02.json").read_text(encoding="utf-8"))
            bad += S.design_checks(js, k, s, "l1k4")
            x = S9.steps_1d(js)
            wc = S.classes(k, s, x)
            below, above = x.x < x.lo_loc, x.x > x.hi_loc
            for w in S.WCLASSES:
                m = (wc == w) & (x.n <= 3)
                tot[w][0] += int(m.sum())
                tot[w][1] += int(below[m].sum())
                tot[w][2] += int(above[m].sum())
                tot[w][3] += float((x.hi_loc - x.lo_loc)[m].sum())
                m = (wc == w) & (x.n >= 4)
                late[w][0] += int(below[m].sum())
                late[w][1] += int(above[m].sum())
    got = {w: (v[0], v[1], v[2], round(v[3] / v[0], 3)) for w, v in tot.items()}
    ok("v5.9's 24 records (w02) agree with the rebuilt design (batches, segments, N_t, c_t, theta*, alpha_t of cov-len:4)", not bad,
       "; ".join(bad[:3]))
    ok("consultation 18's table from v5.9's records: early flat queries / misses below / above / mean width per class: full "
       "2302 10/16 0.389, partial-mid 2214 99/4 1.270, partial-side 2108 2/6 2.133; at n = 4..6 partial-mid 191/4 and partial-side 2/1",
       got == {"full": (2302, 10, 16, 0.389), "partial-mid": (2214, 99, 4, 1.27), "partial-side": (2108, 2, 6, 2.133)}
       and late["partial-mid"] == [191, 4] and late["partial-side"] == [2, 1], str(got))


# ------------------------------------------------------------------------------------------------ real runs
def t_real():
    """Real 64-particle runs of the screen (seed 999, design H, eight segments): what the arms' options do, the records the summary
    reads, the design against them, the window classes."""
    t0 = time.perf_counter()
    r = {a: T9.run1(f"{SMALL} {ARMOPTS[a]}") for a in S.ARMS}
    r0 = T9.run1(f"{SMALL} --kappa cov-len:4 --s2 floor")
    strip = lambda js: [{k: v for k, v in st.items() if k != "seconds"} for st in js["streams"]]
    c0, c1 = dict(r0["config"]), dict(r["l1k4"]["config"])
    ok("--lam 1 computes exactly what no --lam does (the default MRConfig.lam = 1): every stream record (borrow, steps, s_t^2, "
       "alphas, stream number), the aggregate and per seed tables identical; config.cfg only gains lam = 1.0",
       strip(r0) == strip(r["l1k4"]) and r0["aggregate"] == r["l1k4"]["aggregate"] and r0["seeds"] == r["l1k4"]["seeds"]
       and c1.pop("cfg") == dict(c0.pop("cfg"), lam=1.0) and c0 == c1)
    bad = {a: S.check_run(r[a], "H", 999, a) for a in S.ARMS}
    ok("their descriptions are the specification's arms apart from the small runs' own options (eight segments, 64 particles)",
       all(sorted(z.split(" ")[0] for z in bad[a]) == ["cfg", "particles"] for a in S.ARMS), str(bad))
    wrong = {("l1k0", "l1k4"): ["kappa"], ("l0k4", "l1k4"): ["lam"], ("l1k4nf", "l1k4"): ["s2", "s2_streams"],
             ("l1k4", "l0k0"): ["kappa", "lam"]}
    ok("... a run read as another arm: the difference named (kappa, lam, s2 in config and in the streams' reports)",
       all(sorted(z.split(" ")[0] for z in S.check_run(r[a], "H", 999, b)) == sorted(["cfg", "particles"] + w)
           for (a, b), w in wrong.items()))
    x = {a: S9.steps_1d(r[a]) for a in S.ARMS}
    b = {a: S9.borrow_1d(r[a]) for a in S.ARMS}
    ok("... v5.9's record checks pass in every arm (layout, borrow records, interval records, matching)",
       all(S6.layout_1d(r[a]) == [] and S9.borrow_checks(b[a], 0.25) == [] and S9.steps_checks(x[a]) == []
           and S9.match(x[a], b[a]) == [] for a in S.ARMS))
    with patched(small_design):
        dc = {a: S.design_checks(r[a], "H", 999, a) for a in S.ARMS}
        swap = S.design_checks(r["l1k0"], "H", 999, "l1k4")
        wc = S.classes("H", 999, x["l1k4"])
        ws = S.sides("H", 999, x["l1k4"])
        Q = queries(r["l1k4"], "H", 999)
    ok("the design rebuilt from the seeds agrees with every arm's records (batches, segments, N_t, c_t, theta*, alpha_t = c_t ** K)",
       all(v == [] for v in dc.values()), str(dc))
    ok("... alpha_t of cov-len:0 read as cov-len:4: refused", swap and all("alpha_t" in z for z in swap), str(swap))
    al = {a: np.array([z["alpha_t"] for st in r[a]["streams"] for z in st["borrow"]]) for a in S.ARMS}
    c = np.array([z["c_t"] for st in r["l1k4"]["streams"] for z in st["borrow"]])
    ok(f"cov-len:4: alpha 1 on the full windows ({int((c == 1).sum())}), 1/16 on the half windows ({int((c == 0.5).sum())}); "
       "cov-len:0: alpha 1 on every batch",
       all(np.array_equal(al[a], np.where(c == 1.0, 1.0, 0.0625)) for a in ("l1k4", "l0k4", "l1k4nf"))
       and all((al[a] == 1.0).all() for a in ("l1k0", "l0k0")) and (c == 1).any() and (c == 0.5).any())
    sid = {a: [st["sid"] for st in r[a]["streams"]] for a in S.ARMS}
    mode = {a: {st["v44"]["s2"]["mode"] for st in r[a]["streams"]} for a in S.ARMS}
    ok("stream numbers (the particle seeds): the same in the arms of one lam (kappa and s2 do not enter), other at lam 0 (the "
       "MRConfig's text holds lam); s2 modes floor / nofloor as the arms",
       sid["l1k4"] == sid["l1k0"] == sid["l1k4nf"] and sid["l0k4"] == sid["l0k0"] and sid["l1k4"] != sid["l0k4"]
       and all(mode[a] == {S.ARMS[a]["s2"]} for a in S.ARMS))
    ok("arms_pair: the five arms agree on the queries and the truth, and the arms of one lam on the retrieval and the true-curve "
       "distances", S.arms_pair({a: (x[a], b[a]) for a in S.ARMS}) == [])
    bad_pair = S.arms_pair(dict({a: (x[a], b[a]) for a in S.ARMS}, l1k0=(x["l0k0"], b["l0k0"])))
    ok("... a lam 0 run in a lam 1 arm: its retrieval differs (refused)", bad_pair == ["retrieval (l1k0 against l1k4)"], str(bad_pair))
    est = {a: x[a].est_loc for a in S.ARMS}
    dif = lambda a, b_: float(np.mean(est[a] != est[b_]))
    ok(f"each option acts: local estimates differ from l1k4's at lam 0 ({dif('l0k4', 'l1k4'):.2f} of the queries), without "
       f"tempering ({dif('l1k0', 'l1k4'):.2f}) and without the floor ({dif('l1k4nf', 'l1k4'):.2f}: the floor binds at some batch)",
       dif("l0k4", "l1k4") > 0.9 and dif("l1k0", "l1k4") > 0.5 and dif("l1k4nf", "l1k4") > 0.0)
    ok(f"window classes of the real queries by loops (design batches tau..t): full {int((wc == 'full').sum())}, partial-mid "
       f"{int((wc == 'partial-mid').sum())}, partial-side {int((wc == 'partial-side').sum())}",
       wc.tolist() == [q["wc"] for q in Q] and all((wc == w).any() for w in S.WCLASSES))
    ok(f"... their sides by loops: " + ", ".join(f"{sd} {int((ws == sd).sum())}" for sd in S.SIDES),
       ws.tolist() == [q["ws"] for q in Q] and int(sum((ws == sd).sum() for sd in S.SIDES)) == int((wc == "partial-side").sum()))
    fl = {a: [S.bracket(st["v44"]["s2"]) for st in r[a]["streams"]] for a in S.ARMS}
    ok("the s_t^2 reports of every arm are complete and over the stream's batches; floor medians (lam 1 "
       + ", ".join(f"{z['median']:.2f}" for z in fl["l1k4"]) + "; lam 0 " + ", ".join(f"{z['median']:.2f}" for z in fl["l0k4"])
       + "), brackets inside [0, 1]; the nofloor arm's reports in mode nofloor",
       all(S.s2_checks(r[a]) == [] for a in S.ARMS) and all(0.0 <= z["lower"] <= z["upper"] <= 1.0 for v in fl.values() for z in v)
       and all(z["mode"] == S.ARMS[a]["s2"] for a in S.ARMS for z in fl[a]))
    q = S.run_10(x["l0k0"], wc)
    with patched(small_design):
        Q0 = queries(r["l0k0"], "H", 999)
    badq = [f"{i} {cl}" for i, z in enumerate(Q0) for cl in S.CELLS if (q.lo[cl][i], q.hi[cl][i]) != z["iv"][cl]]
    badq += [f"{i} {cl} {m}" for i, z in enumerate(Q0) for cl in S.CELLS for m in S9.MEAS
             if abs(q.v[cl][m][i] - T9.mq(z, cl, m)) > 1e-12]
    ok(f"run_10: every interval and per-query measure of the {len(Q0)} queries by loops (l0k0)", not badq and len(Q0) == len(q.n),
       "; ".join(badq[:3]) + f" {time.perf_counter() - t0:.0f} s")


# ------------------------------------------------------------------------------------------------ made-up records
def fdesign(setting: str, seed: int, phase: str) -> SimpleNamespace:
    """A made-up design: six segments (the first 1-3 batches, then 2-9); windows of design H (no full window in P), sizes 6-40."""
    rng = np.random.default_rng([S.SET1.index(setting), seed, PH.index(phase), 510])
    lens = [int(rng.integers(1, 4))] + [int(rng.integers(2, 10)) for _ in range(5)]
    T = sum(lens)
    wins = S.WINDOWS_H if setting.startswith("H") else S.WINDOWS_H[1:]
    w = [wins[i] for i in rng.integers(0, len(wins), T)]
    return SimpleNamespace(lo=np.array([v[0] for v in w]), hi=np.array([v[1] for v in w]), N=rng.choice([6, 10, 20, 40], T),
                           th=np.round(1.0 + 1.5 * rng.random(T), 6), tau=np.cumsum([0] + lens[:-1]), len=np.array(lens))


def wrap(setting: str, s: int, arm: str, streams: list) -> dict:
    """A 1-D JSON around its streams, with the description of the run (setting, seed s, arm)."""
    x = S.ARMS[arm]
    return dict(tool="calib.recall.quick_theta_screen", version="v4.4 screen", settings=S6.settings_of("w25"), streams=streams,
                config=dict(seeds=[s], phases=["reset", "random"], cfg=dict(design="H", lam=x["lam"], **S2.CFG1[setting]),
                            design="H", gate=False, particles=1024, horizon=6, priors=list(S9.PRIORS), v42=True, kappa=x["kappa"],
                            v44=dict(s2=x["s2"], borrow=list(S9.RULES), borrow_horizon=6,
                                     v52=dict(full=True, wflat=0.25, eps=0.45, lam0=0.5))))


def fake(setting: str, s: int, arm: str) -> dict:
    """A made-up run of an arm on the made-up design: visits the same in every arm (revisits only in H and P), retrieval (firing at
    65 % of the queries with history, true-curve distances) the same in the arms of one lam, the local and distance estimates
    and intervals the arm's; truth on an interval's end at about 5 % of the queries each."""
    K = QS.kappa_value(S.ARMS[arm]["kappa"])[2]
    lam = int(S.ARMS[arm]["lam"])
    streams = []
    for ip, ph in enumerate(PH):
        d = fdesign(setting, s, ph)
        key = [S.SET1.index(setting), s, ip, 510]
        rv, rl, ra = (np.random.default_rng(key + z) for z in ([1], [2, lam], [3, list(S.ARMS).index(arm)]))
        B, St = [], []
        for g, (tau, L) in enumerate(zip(d.tau.tolist(), d.len.tolist())):
            vis = "rev" if g and setting in S.RECUR1 and rv.random() < 0.5 else "first"
            nh = g == 0
            for n in range(1, L + 1):
                t = tau + n - 1
                x, c = float(d.th[t]), float(d.hi[t] - d.lo[t])
                f = bool(rl.random() < 0.65) and not nh
                dt = round(float(rl.random()), 6)
                el = round(x + float(ra.normal(0.0, 0.3)), 6)
                lo, hi = round(el - float(ra.uniform(0.1, 0.8)), 6), round(el + float(ra.uniform(0.1, 0.8)), 6)
                u = ra.random()
                lo, hi = (x, max(hi, x)) if u < 0.05 else (min(lo, x), x) if u < 0.10 else (lo, hi)
                e = round(x + float(ra.normal(0.0, 0.25)), 6)
                dlo, dhi = round(e - float(ra.uniform(0.02, 0.5)), 6), round(e + float(ra.uniform(0.02, 0.5)), 6)
                v = ra.random()
                dlo, dhi = (x, max(dhi, x)) if v < 0.05 else (min(dlo, x), x) if v < 0.10 else (dlo, dhi)
                z = T9.brec(g, vis, n, L, tau, t, x, el, nh, f, e, 0.25, c, None if nh else dt)
                z.update(N_t=int(d.N[t]), alpha_t=QS.cov_alpha(c, K))
                B.append(z)
                if not nh and n <= 6:
                    St.append(T9.srec(g, vis, n, tau, t, x, el, lo, hi, f, (e, dlo, dhi), c))
        T = int(d.len.sum())
        streams.append(dict(seed=s, phase=ph, T=T, borrow=B, steps=St,
                            v44=dict(s2=freport(fratios(setting, s, arm, ph, T), S.ARMS[arm]["s2"], ip + s % 3))))
    return wrap(setting, s, arm, streams)


def t_summary():
    with tempfile.TemporaryDirectory() as td, patched(fdesign):
        d = Path(td)
        names = S.runs(DEV)
        J = {key: fake(*key) for key in names}
        for key, js in J.items():
            (d / f"{names[key]}.json").write_text(json.dumps(js), encoding="utf-8")
        args = ["--dir", td, "--seeds", *map(str, DEV)]
        with redirect_stdout(io.StringIO()) as o:
            S.main(args)
        X = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        md = o.getvalue()
        ok("the made-up development set (120 runs) passes every check; marked DEVELOPMENT SET", "DEVELOPMENT SET" in md
           and X["development"] and X["seeds"] == list(DEV) and X["version"] == S.VERSION and "120 runs" in md)
        Q = {a: {(k, s): queries(J[k, s, a], k, s) for k in S.SET1 for s in DEV} for a in S.ARMS}
        allq = [q for z in Q["l1k4"].values() for q in z]
        ok(f"... it has every kind of query: {len(allq)} queries per arm, fired {sum(q['fired'] for q in allq)}, revisits "
           f"{sum(q['visit'] == 'rev' for q in allq)}, classes " + ", ".join(f"{w} {sum(q['wc'] == w for q in allq)}"
                                                                           for w in S.WCLASSES)
           + "; misses below and above in every cell",
           all(sum(q["wc"] == w for q in allq) > 50 for w in S.WCLASSES) and 0 < sum(q["fired"] for q in allq) < len(allq)
           and all(any(T9.mq(q, c, w) for q in allq) for c in S.CELLS for w in ("below", "above")))
        t1 = time.perf_counter()
        bad = same_measures(X["measures"], Q, DEV)
        ok("every measure by loops over the raw records and the design: coverage, below, above, below - above, width, score (seed "
           "values, setting means, the aggregate with settings weighted equally and its seed values), counts and the settings of "
           "the aggregate, by arm x window group (all, full, partial, partial-mid, partial-side) x visit x n (1..6, 1-3, 4-6) x "
           "cell", not bad, "; ".join(bad[:4]) + f" ({time.perf_counter() - t1:.0f} s)")
        cn = {ng: {w: sum(pick(q, ng, "all", w) for q in allq) for w in S.WCLASSES} for ng in S.NGS}
        ok("window counts (the design) by loops", X["window_counts"] == cn)
        # the readings from the numbers by loops
        A = lambda a, m, wg, ng, c=F_: aggv(Q[a], c, m, ng, "all", wg)
        rel = lambda a, b: (a - b) / a
        want, dirs = [], {"1": [], "2": [], "3": []}        # dirs: per condition {seed: in its direction}
        for lam in "10":
            (w4, w4s), (w0, w0s) = A(f"l{lam}k4", "width", "partial", "1-3"), A(f"l{lam}k0", "width", "partial", "1-3")
            (c4, c4s), (c0, c0s) = A(f"l{lam}k4", "cov", "partial", "1-3"), A(f"l{lam}k0", "cov", "partial", "1-3")
            dirs["1"] += [{s: rel(w4s[s], w0s[s]) > 1e-9 for s in DEV}, {s: c4s[s] - c0s[s] > 1e-9 for s in DEV}]
            want += [(rel(w4, w0), rel(w4, w0) >= 0.2 - 1e-9),
                     (sum(rel(w4s[s], w0s[s]) > 1e-9 for s in DEV), sum(rel(w4s[s], w0s[s]) > 1e-9 for s in DEV) >= 2),
                     (c4 - c0, c4 - c0 >= 0.02 - 1e-9), (sum(c4s[s] - c0s[s] > 1e-9 for s in DEV),
                                                        sum(c4s[s] - c0s[s] > 1e-9 for s in DEV) >= 2)]
        (e1, e1s), (e0, e0s) = A("l1k0", "cov", "full", "1"), A("l0k0", "cov", "full", "1")
        (i1, i1s), (i0, i0s) = A("l1k0", "diff", "partial-mid", "1"), A("l0k0", "diff", "partial-mid", "1")
        for v, vs in ((e1 - e0, {s: e1s[s] - e0s[s] for s in DEV}), (i1 - i0, {s: i1s[s] - i0s[s] for s in DEV})):
            want += [(v, v >= 0.03 - 1e-9), (sum(z > 1e-9 for z in vs.values()), sum(z > 1e-9 for z in vs.values()) >= 2)]
            dirs["2"].append({s: z > 1e-9 for s, z in vs.items()})
        for c in S.CELLS:
            (ca, cas), (cb, cbs) = A("l1k4", "cov", "all", "1-3", c), A("l1k4nf", "cov", "all", "1-3", c)
            (wa, was), (wb, wbs) = A("l1k4", "width", "all", "1-3", c), A("l1k4nf", "width", "all", "1-3", c)
            for v, vs, lim in ((abs(cb - ca), {s: abs(cbs[s] - cas[s]) for s in DEV}, 0.01),
                               (abs(wb - wa) / wa, {s: abs(wbs[s] - was[s]) / was[s] for s in DEV}, 0.05)):
                want += [(v, v < lim - 1e-9), (sum(z < lim - 1e-9 for z in vs.values()), sum(z < lim - 1e-9 for z in vs.values()) >= 2)]
                dirs["3"].append({s: z < lim - 1e-9 for s, z in vs.items()})
        R = X["readings"]
        got = [(c["value"], c["met"]) for c in R["conditions"]]
        ok(f"readings 1-3 from the numbers by loops: {len(want)} conditions (values and met; per seed the direction or the limit), "
           f"passed {R['passed']}", len(got) == len(want) == 20 and all(abs(g[0] - w[0]) <= 1e-12 and g[1] == w[1]
                                                                       for g, w in zip(got, want))
           and R["passed"] == {r: all(w[1] for w, c in zip(want, R["conditions"]) if c["reading"] == r) for r in "123"},
           str([(g, w) for g, w in zip(got, want) if not (abs(g[0] - w[0]) <= 1e-12 and g[1] == w[1])][:3]))
        ok("... the statements say met / not met per reading", all((f"reading {r} met" in R["statements"][r]) == R["passed"][r]
                                                                  and (f"reading {r} not met" in R["statements"][r]) != R["passed"][r]
                                                                  for r in "123"))
        inr = lambda v, a, b: a - 1e-9 <= v <= b + 1e-9
        four = lambda c, b, a: inr(c, 0.87, 0.93) and inr(b, 0.02, 0.08) and inr(a, 0.02, 0.08) and abs(b - a) <= 0.03 + 1e-9
        bad = []
        for a in S.ARMS:
            G = {m: aggv(Q[a], B_, m, "1-3") for m in S9.MEAS}
            Fl = {m: aggv(Q[a], F_, m, "1-3") for m in S9.MEAS}
            c1 = four(G["cov"][0], G["below"][0], G["above"][0]) and sum(
                four(G["cov"][1][s], G["below"][1][s], G["above"][1][s]) for s in DEV) >= 2
            c2 = all(inr(setv(Q[a], k, B_, "cov", "1-3", v), 0.84, 0.96) and abs(setv(Q[a], k, B_, "diff", "1-3", v)) <= 0.06 + 1e-9
                     for k in S.SET1 for v in (("first", "rev") if k in S.RECUR1 else ("first",)))
            c2 = c2 and all(inr(aggv(Q[a], B_, "cov", str(n))[0], 0.84, 0.96) and abs(aggv(Q[a], B_, "diff", str(n))[0]) <= 0.06 + 1e-9
                            for n in (1, 2, 3))
            c3 = (G["width"][0] <= Fl["width"][0] + 1e-9 and G["score"][0] <= 0.95 * Fl["score"][0] + 1e-9
                  and sum(G["score"][1][s] < Fl["score"][1][s] - 1e-9 for s in DEV) >= 2)
            if X["readings_v59"][a]["passed"] != {"1": c1, "2": c2, "3": c3}:
                bad.append(f"{a}: {X['readings_v59'][a]['passed']} / {c1, c2, c3}")
        ok("v5.9's readings per arm from the numbers by loops (reading 1 jointly in two seeds, reading 2 its 26 conditions, reading "
           "3 two seeds); no role", not bad and all(X["readings_v59"][a]["role"].startswith("none") for a in S.ARMS), "; ".join(bad))
        det = R["details"]["1"][0]
        ok("... the paired seed differences of a comparison are summarize_v52.agg of the per-seed values (mean, t interval, "
           "sign-flip p)", abs(det["paired"]["mean"] - T9.mean([det["seeds"][str(s)]["value"] for s in DEV])) < 1e-12
           and abs(det["paired"]["p"] - T9.flip([det["seeds"][str(s)]["value"] for s in DEV])) < 1e-12)
        joint = {r: [s for s in DEV if all(d[s] for d in dirs[r])] for r in "123"}
        ok(f"joint seeds by loops (the seeds in the direction of every condition of a reading; no role): {joint}; each seed's "
           "direction in the details as in the counts of the seed conditions", R["joint"]["seeds"] == joint and R["joint"]["of"] == 3
           and R["joint"]["role"].startswith("none")
           and [d for r in "123" for d in dirs[r]] == [{s: x["seeds"][str(s)]["ok"] for s in DEV} for r in "123"
                                                       for x in R["details"][r]]
           and all(sum(x["seeds"][str(s)]["ok"] for s in DEV) == c["value"] for r in "123"
                   for x, c in zip(R["details"][r], [c for c in R["conditions"] if c["reading"] == r and c["scope"] == "seeds"])))
        ok("... the paired seed statistic named per comparison: reading 1 width (A - B) / A and coverage A - B, reading 2 A - B, "
           "reading 3 B - A", [x["paired_stat"] for r in "123" for x in R["details"][r]]
           == ["(A - B) / A", "A - B"] * 2 + ["A - B"] * 2 + ["B - A"] * 4)
        sd = R["details"]["3"][1]
        ok("... reading 3's width: the per-seed signed change B - A (theta units) as mean, its value |B - A| / A",
           abs(sd["paired"]["mean"] - T9.mean([sd["seeds"][str(s)]["B"] - sd["seeds"][str(s)]["A"] for s in DEV])) < 1e-12
           and all(abs(sd["seeds"][str(s)]["value"] - abs(sd["seeds"][str(s)]["B"] - sd["seeds"][str(s)]["A"])
                       / sd["seeds"][str(s)]["A"]) < 1e-12 for s in DEV))
        bad = same_by_setting(X["reading2_by_setting"], Q, DEV, R["details"]["2"][0]["value"])
        ok(f"reading 2 by setting by loops ({', '.join(X['reading2_by_setting']['settings'])}): coverage in l1k0 and l0k0, "
           "reduction, contribution = reduction / settings (per seed: over the settings with a value), adding up to reading 2's "
           "value", not bad and X["reading2_by_setting"]["shared"] == S.SHARED, "; ".join(bad[:3]))
        sq = {sd: sum(q["ws"] == sd for q in allq) for sd in S.SIDES}
        bad = same_sides(X["partial_side"], Q, DEV)
        ok(f"partial-side split by loops ({sq}): every measure, seed value, count and the settings by arm x side x n x cell; "
           "the sides partition partial-side", not bad and all(v > 20 for v in sq.values())
           and sum(sq.values()) == sum(q["wc"] == "partial-side" for q in allq), "; ".join(bad[:3]))
        bad, inside = [], 0
        for a in S.ARMS:
            st = X["floor_activity"][a]["streams"]
            want_st = [(k, s, ph) for k in S.SET1 for s in DEV for ph in PH]
            if [(z["setting"], z["seed"], z["phase"]) for z in st] != want_st:
                bad.append(f"{a} streams")
                continue
            for z in st:
                T = next(w["T"] for w in J[z["setting"], z["seed"], a]["streams"] if w["phase"] == z["phase"])
                r = fratios(z["setting"], z["seed"], a, z["phase"], T)
                share = float(np.mean(r <= 1.0 + 1e-9) if S.ARMS[a]["s2"] == "floor" else np.mean(r < 1.0 - 1e-9))
                inside += z["lower"] - 1e-12 <= share <= z["upper"] + 1e-12
                if not (z["lower"] - 1e-12 <= share <= z["upper"] + 1e-12 and z["median"] == float(np.quantile(r, 0.5))
                        and z["T"] == T and z["half"] == bool(np.quantile(r, 0.5) <= 1.0 + 1e-9 if S.ARMS[a]["s2"] == "floor"
                                                              else np.quantile(r, 0.5) < 1.0 - 1e-9)
                        and z["guard_hits"] == PH.index(z["phase"]) + z["seed"] % 3):
                    bad.append(f"{a} {z['setting']} {z['seed']} {z['phase']}: share {share} {z}")
            for k, zz in [("all", X["floor_activity"][a]["all"])] + list(X["floor_activity"][a]["settings"].items()):
                y = [z for z in st if k == "all" or z["setting"] == k]
                med = [z["median"] for z in y]
                if not (zz["streams"] == len(y) and zz["median"] == float(np.median(med)) and zz["min"] == min(med)
                        and zz["max"] == max(med) and abs(zz["lower"] - T9.mean([z["lower"] for z in y])) < 1e-12
                        and abs(zz["upper"] - T9.mean([z["upper"] for z in y])) < 1e-12
                        and zz["half"] == sum(z["half"] for z in y) and zz["guard_hits"] == sum(z["guard_hits"] for z in y)):
                    bad.append(f"{a} {k} summary")
        ok(f"floor activity on made-up s_t^2 reports: every stream's true share at (under) the floor ({inside} streams) inside its "
           "bracket, its median the records' q50, T, guard hits; per arm and setting: medians' median, min, max, mean bracket, "
           "streams at it on half, guard hits", not bad and inside == 5 * 48, "; ".join(bad[:3]))
        ok("tables: readings, per-seed details, reading 2 by setting, floor activity, partial-side split, v5.9's readings per "
           "arm, window counts, arms side by side, every arm's aggregate and per setting tables",
           all(h in md for h in ("## Readings (explanatory", "Per reading: the two arms", "The two-seed rule is per condition",
                                 "## Reading 2 by setting (descriptive; no role)", "not separately identified",
                                 "## Floor activity (descriptive; no role)", "## Partial-side split (descriptive; no role)",
                                 "## v5.9's readings per arm (no role here)", "## Window classes",
                                 "## Arms side by side", *(f"## {a}: aggregate by window" for a in S.ARMS),
                                 *(f"## {a}: by setting, window and visit" for a in S.ARMS))))
        ok("... every markdown table row has its header's number of '|' (reading 3's absolute values escaped: "
           "\\|nofloor - floor\\|)", not md_rows(md) and md.count("\\|nofloor - floor\\|") == 8 + 4
           and md_rows("| a | b |\n|---|---|\n| x |y| | z |") == ["| x |y| | z |"], str(md_rows(md)[:2]))

        # the checks stop the summary
        def tamper(keys, f, *words, fd=None):
            keep = {}
            for key in keys:
                p = d / f"{names[key]}.json"
                keep[p] = p.read_text(encoding="utf-8")
                r = json.loads(keep[p])
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            try:
                if fd is None:
                    res = refused(lambda: S.main(args), *words)
                else:
                    with patched(fd):
                        res = refused(lambda: S.main(args), *words)
            finally:
                for p, t in keep.items():
                    p.write_text(t, encoding="utf-8")
            return res
        bo = lambda r, ph: next(z for z in r["streams"] if z["phase"] == ph)["borrow"]
        st = lambda r, ph: next(z for z in r["streams"] if z["phase"] == ph)["steps"]
        one = [("P", 998, "l1k0")]
        for edit, w in ((lambda r: r["config"].__setitem__("kappa", "cov-len:4"), "kappa cov-len:4 (expected cov-len:0)"),
                        (lambda r: r["config"]["cfg"].pop("lam"), "lam None (expected 1.0)"),
                        (lambda r: r["config"]["cfg"].__setitem__("lam", 0.0), "lam 0.0 (expected 1.0)"),
                        (lambda r: r["config"]["v44"].__setitem__("s2", "nofloor"), "s2 nofloor (expected floor)"),
                        (lambda r: r["streams"][1]["v44"]["s2"].__setitem__("mode", "nofloor"), "s2_streams"),
                        (lambda r: r["config"].__setitem__("particles", 512), "particles 512")):
            ok(f"stops: a run that is not its arm or the specification's ({w})", tamper(one, edit, "P_s998_l1k0.json is not that run", w))
        rep = lambda r: r["streams"][1]["v44"]["s2"]
        for edit, w in ((lambda r: rep(r)["by_N"]["all"].pop("q50"), "phase random: the s_t^2 report is incomplete"),
                        (lambda r: rep(r).pop("sigma_eps2_over_noise"), "phase random: the s_t^2 report is incomplete"),
                        (lambda r: rep(r).__setitem__("guard_hits", True), "phase random: the s_t^2 report is incomplete"),
                        (lambda r: rep(r)["by_N"]["all"].__setitem__("n", rep(r)["by_N"]["all"]["n"] - 1),
                         "phase random: the s_t^2 report is over")):
            ok(f"stops: an s_t^2 report incomplete or not over the stream's batches ({w.split(': ')[1]})",
               tamper(one, edit, "P_s998_l1k0.json is not that run", w))

        def put(f):              # one borrow record of reset (t = 3) edited, and its interval record alike
            def g(r):
                f(next(z for z in bo(r, "reset") if z["t"] == 3), next((z for z in st(r, "reset") if z["t"] == 3), None))
            return g
        for name, f, w in (("N_t", lambda z, y: z.__setitem__("N_t", z["N_t"] + 1), "N_t is not the design's"),
                           ("alpha_t", lambda z, y: z.__setitem__("alpha_t", 0.5), "alpha_t is not the design's"),
                           ("c_t (and width_t)", lambda z, y: (z.__setitem__("c_t", 0.75), y and y.__setitem__("width_t", 0.75)),
                            "c_t is not the design's")):
            ok(f"stops: the records disagree with the design ({name})", tamper(one, put(f), "is not that run", w))

        def theta(z, y):         # theta* moved in both records, errors with it: the run's own checks pass, the design's not
            for v in (z, y) if y else (z,):
                v["theta_star"] += 0.01
                v["err_local"] = abs(v["est_local"] - v["theta_star"])
            for rl in ("original", "flat"):
                z[rl]["err"] = abs(z[rl]["est"] - z["theta_star"])
            if y and y["distance"]["fired"]:
                y["distance"]["err"] = abs(y["distance"]["est"] - y["theta_star"])
                y["flat"]["err"] = abs(y["flat"]["est"] - y["theta_star"])
        ok("stops: theta* of the records not the design's (moved consistently in both records)",
           tamper(one, put(theta), "is not that run", "theta* is not the design's"))

        def more(setting, seed, phase):     # one batch more in the design
            z = fdesign(setting, seed, phase)
            return SimpleNamespace(**dict(vars(z), lo=np.append(z.lo, 0.0), hi=np.append(z.hi, 1.0), N=np.append(z.N, 6),
                                          th=np.append(z.th, 1.5), len=np.append(z.len[:-1], z.len[-1] + 1)))

        def odd(setting, seed, phase):      # a window that design H has not
            z = fdesign(setting, seed, phase)
            lo = z.lo.copy()
            lo[0] = 0.1
            return SimpleNamespace(**dict(vars(z), lo=lo))
        ok("stops: a design with another number of batches", tamper([], None, "batches, the design", fd=more))
        ok("stops: a design window that is not design H's", tamper([], None, "are not design H's", fd=odd))

        def kk(r):               # the retrieval set size of a fired query in both records of one arm (its own checks pass)
            y = next(z for z in st(r, "reset") if z["distance"]["fired"])
            z = next(v for v in bo(r, "reset") if v["t"] == y["t"])
            y["k_grid"] = z["k_grid"] = z["original"]["k"] = 7
        ok("stops: the retrieval differs between two arms of one lam (k_grid of l1k4nf)",
           tamper([("H", 997, "l1k4nf")], kk, "the arms of H_s997 differ where an arm cannot act", "retrieval (l1k4nf against l1k4)"))
        g = {a: (S9.steps_1d(J["H", 997, a]), S9.borrow_1d(J["H", 997, a])) for a in S.ARMS}
        ok("arms_pair on the made-up records: none differs", S.arms_pair(g) == [])
        for name, part, edit in (("queries: n", "queries (l0k0)", lambda x, b: x.n.__setitem__(0, 9)),
                                 ("truth", "truth (l0k4)", lambda x, b: x.x.__setitem__(0, 2.99)),
                                 ("firing", "retrieval (l0k0 against l0k4)", lambda x, b: x.fired.__setitem__(0, ~x.fired[0])),
                                 ("true-curve distance", "retrieval (l1k0 against l1k4)", lambda x, b: b.dtrue.__setitem__(-1, 9.0))):
            a = part.split("(")[1].split(" ")[0].rstrip(")")
            h = {k: (copy.deepcopy(v[0]), copy.deepcopy(v[1])) for k, v in g.items()}
            edit(*h[a])
            ok(f"arms_pair: {name} differs in {a} -> {part}", S.arms_pair(h) == [part], str(S.arms_pair(h)))
        h = dict(g, l1k0=g["l0k0"])
        ok("arms_pair: other lams may differ in retrieval and true-curve distances (made-up lam 0 retrieval differs from lam 1)",
           S.arms_pair({a: g[a] for a in S.ARMS}) == [] and not np.array_equal(g["l0k0"][0].fired, g["l1k0"][0].fired)
           and S.arms_pair(h) == ["retrieval (l1k0 against l1k4)"])
        keep_dir = S.DIR
        try:
            S.DIR = td
            ok("a development summary into the study folder (or inside it) is refused, nothing written",
               refused(lambda: S.main(args), "may not write to the study folder")
               and refused(lambda: S.main(args + ["--out", str(d / "sub")]), "may not write to the study folder")
               and not (d / "sub").exists())
        finally:
            S.DIR = keep_dir
        (d / f"{names['H_stairs80', 997, 'l0k4']}.json").unlink()
        ok("stops: a run missing", refused(lambda: S.main(args), "1 of 120 runs missing", "H_stairs80_s997_l0k4"))


# ------------------------------------------------------------------------------------------------ readings at their limits
def blk(cov=0.92, below=0.04, above=0.04, width=0.6, score=0.7) -> dict:
    """A block with the same value in every study seed."""
    v = dict(cov=cov, below=below, above=above, width=width, score=score)
    return dict(v, diff=below - above, seeds=dict({m: {s: x for s in S.SEEDS} for m, x in v.items()},
                                                  diff={s: below - above for s in S.SEEDS}),
                queries=100, fired=60, miss_below=4, miss_above=4, settings=list(S.SET1))


def comfortable() -> dict:
    """The blocks readings() reads, every condition comfortably met; the others nan (they must not matter)."""
    nan = math.nan
    M = {a: {wg: {"agg": {"all": {ng: {c: blk(nan, nan, nan, nan, nan) for c in S.CELLS} for ng in S.NGS}}} for wg in S.WGROUPS}
         for a in S.ARMS}
    put = lambda a, wg, ng, c, b: M[a][wg]["agg"]["all"][ng].__setitem__(c, b)
    for lam in "10":
        put(f"l{lam}k4", "partial", "1-3", F_, blk(0.99, 0.008, 0.002, 2.0, 2.1))
        put(f"l{lam}k0", "partial", "1-3", F_, blk(0.95, 0.03, 0.02, 1.0, 1.2))
    put("l1k0", "full", "1", F_, blk(0.98, 0.01, 0.01))
    put("l0k0", "full", "1", F_, blk(0.90, 0.05, 0.05))
    put("l1k0", "partial-mid", "1", F_, blk(0.86, 0.12, 0.02))
    put("l0k0", "partial-mid", "1", F_, blk(0.90, 0.05, 0.05))
    for a in (S.V59, S.NOFLOOR):
        for c in S.CELLS:
            put(a, "all", "1-3", c, blk(0.95, 0.04, 0.01, 1.0, 1.1))
    return M


def t_floor():
    """The floor bracket of an s_t^2 report (summarize_v510.bracket) by hand and against made-up streams' true shares."""
    q = lambda *v: dict(zip(("q05", "q25", "q50", "q75", "q95"), v))
    rep = lambda mode, qs, T=170: dict(mode=mode, sigma_eps2_over_noise=1.0, guard_hits=0, by_N={"all": dict(n=T, mean=2.0, **qs)})
    cases = [("floor", q(1.0, 1.0, 1.0, 1.05, 1.6), (85 / 170, 127 / 170), "q05-q50 at the floor"),
             ("floor", q(1.2, 2.0, 3.0, 4.0, 5.0), (0.0, 9 / 170), "none at it"),
             ("floor", q(1.0, 1.0, 1.0, 1.0, 1.0), (161 / 170, 1.0), "all at it"),
             ("floor", q(1.0 + 5e-10, 1.0 + 2e-9, 2.0, 3.0, 4.0), (9 / 170, 43 / 170), "q05 within the tolerance, q25 not"),
             ("nofloor", q(0.8, 0.99999, 1.0, 1.5, 2.0), (43 / 170, 85 / 170), "under it: q05, q25 (q50 = 1 is not under)"),
             ("nofloor", q(1.0, 1.1, 1.2, 1.5, 2.0), (0.0, 9 / 170), "none under it")]
    for mode, qs, want, what in cases:
        z = S.bracket(rep(mode, qs))
        ok(f"floor bracket by hand ({mode}, T = 170, {what}): [{z['lower']:.4f}, {z['upper']:.4f}]",
           abs(z["lower"] - want[0]) < 1e-12 and abs(z["upper"] - want[1]) < 1e-12 and z["median"] == qs["q50"]
           and z["half"] == (want[0] >= 0.5))
    rng, bad = np.random.default_rng(510), []
    for i in range(3000):
        T = int(rng.integers(1, 400))
        mode = ("floor", "nofloor")[i % 2]
        at = rng.random(T) < rng.choice([0.0, 0.03, 0.25, 0.5, 0.74, 0.76, 0.96, 1.0, rng.random()])
        r = np.where(at, 1.0 if mode == "floor" else rng.uniform(0.0, 0.999, T), 1.001 + rng.gamma(1.0, 1.0, T))
        z = S.bracket(freport(r, mode))
        share = float(np.mean(at))
        if not (z["lower"] - 1e-12 <= share <= z["upper"] + 1e-12 and 0.0 <= z["lower"] <= z["upper"] <= 1.0):
            bad.append(f"T {T} {mode} share {share} [{z['lower']}, {z['upper']}]")
    ok("floor bracket on 3000 made-up streams (T 1-399, shares 0-1, both modes): the true share at (under) the floor always "
       "inside [lower, upper]", not bad, "; ".join(bad[:3]))


def t_readings():
    M0 = comfortable()
    r = S.readings(M0)
    ok("comfortable numbers (every block a reading does not read nan): readings 1-3 met; 8 + 4 + 8 conditions",
       r["passed"] == {"1": True, "2": True, "3": True} and len(r["conditions"]) == 20 and not r["failed"]
       and [sum(c["reading"] == x for c in r["conditions"]) for x in "123"] == [8, 4, 8])
    ok("... joint seeds (no role): every seed in the direction of every condition of each reading",
       r["joint"]["seeds"] == {x: list(S.SEEDS) for x in "123"} and r["joint"]["of"] == 3)
    M = copy.deepcopy(M0)
    for lam in "10":
        b = M[f"l{lam}k0"]["partial"]["agg"]["all"]["1-3"][F_]
        b["seeds"]["width"] = dict(zip(S.SEEDS, (1.0, 1.0, 2.0)))          # 1112 not narrower (K4 2.0)
        b["seeds"]["cov"] = dict(zip(S.SEEDS, (0.99, 0.95, 0.95)))         # 1110 not lower (K4 0.99)
    r1 = S.readings(M)
    ok("the seed rule is per condition: width reduced in 1110 and 1111, coverage in 1111 and 1112 -> reading 1 met, joint seeds "
       "1111 only (different seeds may qualify)", r1["passed"]["1"] and r1["joint"]["seeds"]["1"] == [1111]
       and r1["joint"]["seeds"]["2"] == list(S.SEEDS))
    b = M[S.NOFLOOR]["all"]["agg"]["all"]["1-3"][B_]
    b["seeds"]["cov"] = dict(zip(S.SEEDS, (0.95, 0.97, 0.95)))
    b["seeds"]["width"] = dict(zip(S.SEEDS, (1.0, 1.0, 1.2)))
    r3 = S.readings(M)
    ok("... reading 3: coverage within in 1110 and 1112, width in 1110 and 1111 -> met, joint 1110",
       r3["passed"]["3"] and r3["joint"]["seeds"]["3"] == [1110])

    def met(edit, reading):
        M = copy.deepcopy(M0)
        edit(M)
        return S.readings(M)["passed"][reading]

    def setb(b, **kv):               # a block's values, the seeds' with them unless given as seeds=dict(measure=(3 values))
        for k, v in kv.items():
            if k == "seeds":
                for m, sv in v.items():
                    b["seeds"][m] = dict(zip(S.SEEDS, sv))
            else:
                b[k] = v
                b["seeds"][k] = {s: v for s in S.SEEDS}
        b["diff"] = b["below"] - b["above"]
        b["seeds"]["diff"] = {s: b["seeds"]["below"][s] - b["seeds"]["above"][s] for s in S.SEEDS}
    G = lambda a, wg, ng, c=F_: (lambda M: M[a][wg]["agg"]["all"][ng][c])
    at, within, beyond = 0.0, 1e-10, 1e-6
    for lam in "10":
        k4, k0 = G(f"l{lam}k4", "partial", "1-3"), G(f"l{lam}k0", "partial", "1-3")
        res = [met(lambda M, e=e: (setb(k4(M), width=1.0), setb(k0(M), width=0.8 + e)), "1") for e in (at, within, beyond)]
        ok(f"reading 1, lam {lam}: width reduction 20 % at the limit met, 1e-10 short met, 1e-6 short not", res == [True, True, False])
        res = [met(lambda M, e=e: (setb(k4(M), cov=0.97), setb(k0(M), cov=0.95 + e)), "1") for e in (at, within, beyond)]
        ok(f"reading 1, lam {lam}: coverage reduction 0.02 at the limit met, 1e-10 short met, 1e-6 short not", res == [True, True, False])
        for sv, want, what in (((1.0, 1.0, 2.0), True, "two seeds"), ((1.0, 2.0, 2.0), False, "one seed"),
                               ((1.0, 2.0 - 2e-10, 2.0), False, "one seed and one by 1e-10 (a tie)"),
                               ((1.0, 2.0 - 2e-6, 2.0), True, "one seed and one by 1e-6")):
            ok(f"reading 1, lam {lam}, width per seed (K4 2.0, K0 {sv}): reduced in {what} -> {'met' if want else 'not met'}",
               met(lambda M, sv=sv: setb(k0(M), seeds=dict(width=sv)), "1") == want)
        for sv, want in (((0.95, 0.95, 0.99), True), ((0.95, 0.99, 0.99), False), ((0.95, 0.99 - 1e-10, 0.99), False)):
            ok(f"reading 1, lam {lam}, coverage per seed (K4 0.99, K0 {sv}) -> {'met' if want else 'not met'}",
               met(lambda M, sv=sv: setb(k0(M), seeds=dict(cov=sv)), "1") == want)
        ok(f"reading 1, lam {lam}: reduced in every seed but not enough in the aggregate -> not met",
           not met(lambda M: setb(k0(M), width=1.9, seeds=dict(width=(1.0, 1.0, 1.0))), "1"))
        ok(f"reading 1, lam {lam}: nan width, or K4's width 0, fails", not met(lambda M: setb(k0(M), width=math.nan), "1")
           and not met(lambda M: setb(k4(M), width=0.0), "1"))
    ok("reading 1 reads the partial group n = 1..3 only (partial-mid, partial-side, all, n = 1, rev: not read)",
       met(lambda M: [setb(M[a][wg]["agg"]["all"][ng][c], cov=0.0, width=9.0) for a in S.ARMS for wg in ("partial-mid", "partial-side")
                      for ng in ("1", "1-3") for c in S.CELLS], "1"))
    e1, e0 = G("l1k0", "full", "1"), G("l0k0", "full", "1")
    m1, m0 = G("l1k0", "partial-mid", "1"), G("l0k0", "partial-mid", "1")
    res = [met(lambda M, e=e: (setb(e1(M), cov=0.93), setb(e0(M), cov=0.90 + e)), "2") for e in (at, within, beyond)]
    ok("reading 2: full-window n = 1 excess coverage reduction 0.03 at the limit met, 1e-10 short met, 1e-6 short not",
       res == [True, True, False])
    res = [met(lambda M, e=e: (setb(m1(M), below=0.05, above=0.02), setb(m0(M), below=0.03 + e, above=0.03)), "2")
           for e in (at, within, beyond)]
    ok("reading 2: partial-mid n = 1 below - above reduction 0.03 at the limit met, 1e-10 short met, 1e-6 short not",
       res == [True, True, False])
    ok("reading 2: the imbalance is signed (lam 1: +0.01, lam 0: -0.05 is a reduction of 0.06: met; lam 0 +0.05: not)",
       met(lambda M: (setb(m1(M), below=0.03, above=0.02), setb(m0(M), below=0.02, above=0.07)), "2")
       and not met(lambda M: (setb(m1(M), below=0.03, above=0.02), setb(m0(M), below=0.07, above=0.02)), "2"))
    for name, b, sv, want in (("excess, coverage", e0, dict(cov=(0.90, 0.90, 0.98)), True),
                              ("excess, coverage", e0, dict(cov=(0.90, 0.98, 0.98)), False),
                              ("imbalance, below", m0, dict(below=(0.05, 0.05, 0.16)), True),
                              ("imbalance, below", m0, dict(below=(0.05, 0.16, 0.16)), False)):
        ok(f"reading 2, {name} per seed of lam 0 {list(sv.values())[0]} -> {'met' if want else 'not met'} (two seeds needed)",
           met(lambda M, b=b, sv=sv: setb(b(M), seeds=sv), "2") == want)
    ok("reading 2 reads the cov-len:0 arms only (the cov-len:4 arms' full and partial-mid blocks not read)",
       met(lambda M: [setb(M[a][wg]["agg"]["all"]["1"][F_], cov=0.0, below=1.0, above=0.0) for a in ("l1k4", "l0k4")
                      for wg in ("full", "partial-mid")], "2"))
    ok("reading 2: nan fails", not met(lambda M: setb(e0(M), cov=math.nan), "2"))
    for c in S.CELLS:
        fa, fb = G(S.V59, "all", "1-3", c), G(S.NOFLOOR, "all", "1-3", c)
        for sign in (1, -1):
            res = [met(lambda M, e=e: setb(fb(M), cov=0.95 + sign * (0.01 - e)), "3") for e in (at, within, beyond)]
            ok(f"reading 3, {c}: |coverage change| < 0.01 ({'+' if sign > 0 else '-'}): at the limit not met, 1e-10 inside not "
               "(within the tolerance), 1e-6 inside met", res == [False, False, True])
            res = [met(lambda M, e=e: setb(fb(M), width=1.0 + sign * (0.05 - e)), "3") for e in (at, within, beyond)]
            ok(f"reading 3, {c}: |width change| / floor's < 5 % ({'+' if sign > 0 else '-'}): at not, 1e-10 inside not, 1e-6 "
               "inside met", res == [False, False, True])
        for sv, want in (((0.95, 0.95, 0.97), True), ((0.95, 0.97, 0.97), False)):
            ok(f"reading 3, {c}: nofloor coverage per seed {sv} against 0.95 -> {'met' if want else 'not met'} (two seeds within)",
               met(lambda M, sv=sv: setb(fb(M), seeds=dict(cov=sv)), "3") == want)
        ok(f"reading 3, {c}: nan fails", not met(lambda M: setb(fb(M), width=math.nan), "3"))
    r = S.readings(M0)
    ok("statements: each reading's text with 'met', or 'not met' with the failed conditions named",
       all(r["statements"][k].endswith(f"reading {k} met") for k in "123")
       and "reading 1 not met (tempering; failed: lam 0" in S.readings(
           (lambda M: (setb(M["l0k0"]["partial"]["agg"]["all"]["1-3"][F_], width=1.9), M)[1])(copy.deepcopy(M0)))["statements"]["1"])


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, p: str, s: int, a: str, out: str) -> str:
    """The command line of one run, written out from the specification (v5.9's 1-D jobs, W = 0.25, the arm's options)."""
    return (f"-m calib.recall.quick_theta_screen --seeds {s} {S6.OPTS1[p]} {ARMOPTS[a]} --borrow_horizon 6 --borrow_full "
            f"--particles 1024 --horizon 6 --steps --priors distance all flat --by_n --v44 --tuned {TUNED25} --borrow flat original "
            f"--json {out}/{n}.json.part")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s10_v510_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    if L59.is_file():
        t9 = L59.read_text(encoding="utf-8")
        fn = lambda t, name: re.search(rf"\n{name}\(\) \{{.*?\n\}}\n", t, re.S).group(0)
        ok("oned(), canon(), lower() and in_study() verbatim from s09_v59_run.sh (the guards as s09's)",
           all(fn(t9, f) == fn(text, f) for f in ("oned", "canon", "in_study")) and "\nlower() {" in text
           and re.search(r"\nlower\(\).*\n", t9).group(0) == re.search(r"\nlower\(\).*\n", text).group(0))
        w25 = T9.expected("X", "H", 1110, "w25", "o").split()
        ok("l1k4's command = s09's W = 0.25 command with --lam 1 (the same tokens otherwise)",
           sorted(w25 + ["--lam", "1"]) == sorted(expected("X", "H", 1110, "l1k4", "o").split()))
    ok("defaults: 5 workers, the study's seeds 1110-1112, all eight settings, the five arms, the study folder, the W = 0.25 tuned file",
       "WORKERS=${BRPC_V510_WORKERS:-5}" in text and "SEEDS=${BRPC_V510_SEEDS:-1110 1111 1112}" in text
       and "PARTS=${BRPC_V510_PARTS:-$ONED_PARTS}" in text and f"STUDY={S.DIR}" in text and f"TUNED25={TUNED25}" in text
       and f'ARMS="{" ".join(S.ARMS)}"' in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        g = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                       "-c", "commit.gpgsign=false", *a], capture_output=True, text=True)
        g("init", "-q")
        g("commit", "-q", "--allow-empty", "-m", "sandbox")
        head = g("rev-parse", "HEAD").stdout.strip()
        out, log = root / S.DIR, root / "figs/recall/logs/s10_v510_run.log"
        names = S.runs()
        rc = go(fail="P_s1111_l0k0.json", BRPC_V510_PARTS="P H_nr10", BRPC_V510_WORKERS="2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (p, _, _), n in names.items() if p in ("P", "H_nr10")}
        ok("BRPC_V510_PARTS: the runs of those parts (30); a failed run is logged MISSING and gives exit code 1", rc == 1
           and want - got == {"P_s1111_l0k0"} and got < want and len(want) == 30
           and "DONE P_s1111_l0k0 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "H_nr10_s1110_l1k4.json").stat().st_mtime_ns
        rc = go(BRPC_V510_WORKERS="3").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all parts: the 120 runs of the specification, finished ones skipped, exit code 0, no .part left; the START line with "
           "the commit and the arms", rc == 0 and set(got) == set(names.values()) and len(got) == 120
           and (out / "H_nr10_s1110_l1k4.json").stat().st_mtime_ns == keep and L.count("DONE P_s1111_l0k0") == 2
           and "runs 120 " in L and "workers 3" in L and f"arms {' '.join(S.ARMS)}" in L and not list(out.glob("*.part"))
           and "DEVELOPMENT" not in L and "ALLDONE" in L and len(head) == 40 and L.count(f"commit {head} dirty 0 runs") == 2, head)
        bad = [n for (p, s, a), n in names.items() if got[n].strip() != expected(n, p, s, a, S.DIR)]
        ok("... each with its setting, seed and arm (lam, kappa, s2), the W = 0.25 tuned file, the rules flat original, horizon 6 "
           "and the v5.2 options", not bad, " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V510_SEEDS="999", BRPC_V510_OUT=str(dev), BRPC_V510_PARTS="H_nr10 H", BRPC_V510_WORKERS="1").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,))
        want = {n for (p, _, _), n in dn.items() if p in ("H_nr10", "H")}
        dl = (dev / "s10_v510_run.log").read_text()
        ok("development set: BRPC_V510_SEEDS and _OUT; its log in the folder, marked DEVELOPMENT; the longest settings first, "
           "then seeds, then arms", rc == 0 and set(got) == want
           and all(got[n].strip() == expected(n, p, s, a, str(dev)) for (p, s, a), n in dn.items() if n in want)
           and f"DEVELOPMENT seeds 999 out {dev}" in dl and log.read_text().count("START") == 2
           and re.findall(r"^DONE (\S+) rc=0", dl, re.M) == [f"{p}_s999_{a}" for p in ("H", "H_nr10") for a in S.ARMS])
        dv = dict(BRPC_V510_SEEDS="999", BRPC_V510_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V510_PARTS="H"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and dl == (dev / "s10_v510_run.log").read_text() and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V510_PARTS="H A3"), "A3"), (dict(dv, BRPC_V510_SEEDS="99x"), "99x"),
                       (dict(BRPC_V510_WORKERS="x"), "BRPC_V510_WORKERS x"), (dict(BRPC_V510_WORKERS="0"), "BRPC_V510_WORKERS 0")):
            ok(f"an unknown part, a seed that is not a number (development) or workers not >= 1 ({w}): nothing started",
               nothing(env, w, "Nothing started"))
        for k in dv:
            ok(f"development overrides incomplete ({k} only): refused, nothing started",
               nothing({k: dv[k]}, "BRPC_V510_SEEDS and BRPC_V510_OUT together"))
        for sd in ("1110", "999 1111", "01112"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V510_SEEDS=sd), "may not use the study seeds"))
        r = go(**dict(dv, BRPC_V510_SEEDS="1109 1113", BRPC_V510_OUT=str(root / "dev3"), BRPC_V510_PARTS="H"))
        ok("... 1109 and 1113 are not study seeds: that development run goes ahead",
           r.returncode == 0 and len(list((root / "dev3").glob("*.json"))) == 10)
        (root / "lnk").symlink_to(root / "figs/recall/s10")
        fl = "/System/Volumes/Data" + os.path.realpath(root / S.DIR)
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s10/../s10//v5.10", str(root / S.DIR), S.DIR + "/dev", "lnk/v5.10",
                  "figs/recall/s10/V5.10", "FIGS/recall/s10/v5.10", "figs/Recall/S10/v5.10/Dev", "LNK/V5.10",
                  *((fl,) if os.path.isdir(fl) else ())):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V510_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V510_OUT="figs/recall/s10/v5.10-dev", BRPC_V510_PARTS="H"))
        ok("... a folder beside it (figs/recall/s10/v5.10-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and len(list((root / "figs/recall/s10/v5.10-dev").glob("*.json"))) == 5)
        with tempfile.TemporaryDirectory() as td2:     # a fresh copy: the study folder (and figs/recall/s10) not there yet
            r2 = Path(td2)
            go2 = T3.sandbox(r2, LAUNCHER)
            for o in ("figs/recall/s10/V5.10", "FIGS/RECALL/S10/V5.10/dev", "figs/recall/S10/v5.10"):
                r = go2(**dict(dv, BRPC_V510_OUT=o, BRPC_V510_PARTS="H"))
                ok(f"no study folder yet: a development run into {o} (the same folder on a volume that ignores case) refused, "
                   "nothing started", r.returncode == 1 and "may not write to the study folder" in r.stderr
                   and not (r2 / "figs/recall/s10").exists() and not (root / "dev2").exists())
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (summarize_v510.precheck): its stderr shown, nothing started",
           nothing({}, "precheck said no", "the precheck failed", "Nothing started"))
    ok("summarize_v510.precheck passes here (tuned file, rules, every arm's kappa, s2 and lam taken by the screen)",
       S.precheck() is None)
    keep = dict(S.ARMS)
    try:
        r1 = []
        for k in ("cov-len:x", "cov-len:04", "0.5"):         # refused by the screen; another label; not a cov-len rule
            S.ARMS["l1k4"] = dict(keep["l1k4"], kappa=k)
            r1.append(refused(S.precheck, f"{k}"))
        S.ARMS["l1k4"] = dict(keep["l1k4"], s2="none")
        r2 = refused(S.precheck, "s2 none")
    finally:
        S.ARMS.clear()
        S.ARMS.update(keep)
    ok("... and refuses an arm whose kappa (cov-len:x, cov-len:04, 0.5) or s2 mode the screen does not take as written",
       all(r1) and r2, str(r1))


# ------------------------------------------------------------------------------------------------ the smoke
def t_smoke():
    """The launcher's development runs of seed 999 (folder BRPC_V510_SMOKE): they pass the summary's checks, and every interval,
    window class and measure of the summary over them is the one by loops over the raw records and the rebuilt design."""
    d = os.environ.get("BRPC_V510_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V510_SMOKE to a folder of the launcher's runs of seed 999")
        return
    t0 = time.perf_counter()
    X = S.load(d, (999,))
    names = S.runs((999,))
    Q, bad = {a: {} for a in S.ARMS}, []
    for a in S.ARMS:
        for k in S.SET1:
            js = json.loads((Path(d) / f"{names[k, 999, a]}.json").read_text(encoding="utf-8"))
            Q[a][k, 999] = queries(js, k, 999)
            q = X[a][k][999]
            bad += [f"{a} {k} {i} {c}" for i, z in enumerate(Q[a][k, 999]) for c in S.CELLS if (q.lo[c][i], q.hi[c][i]) != z["iv"][c]]
            bad += [f"{a} {k} window classes" for _ in [0] if q.wc.tolist() != [z["wc"] for z in Q[a][k, 999]]]
            bad += [f"{a} {k} sides" for _ in [0] if q.ws.tolist() != [z["ws"] for z in Q[a][k, 999]]]
            bad += [f"{a} {k} s_t^2 reports" for _ in [0] if q.s2 != [dict(st["v44"]["s2"], phase=st["phase"]) for st in js["streams"]]]
    M = {a: S.measures(X[a]) for a in S.ARMS}
    bad += same_measures(M, Q, (999,))
    n = sum(len(z) for z in Q["l1k4"].values())
    ok(f"smoke runs ({d}): pass every check (records, design, arms); their {n} queries per arm: intervals, window classes, sides "
       "and every measure (arm x window group x setting x visit x n x cell, aggregate) by loops", not bad,
       "; ".join(bad[:3]) + f" ({time.perf_counter() - t0:.0f} s)")
    R = S.readings(M)
    C2, PS, FA = S.by_setting(M), {a: S.side_measures(X[a]) for a in S.ARMS}, S.floor_activity(X)
    bad = same_by_setting(C2, Q, (999,), R["details"]["2"][0]["value"]) + same_sides(PS, Q, (999,))
    for a in S.ARMS:
        for z in FA[a]["streams"]:
            js = json.loads((Path(d) / f"{names[z['setting'], 999, a]}.json").read_text(encoding="utf-8"))
            rep = next(st["v44"]["s2"] for st in js["streams"] if st["phase"] == z["phase"])
            if z["median"] != rep["by_N"]["all"]["q50"] or z["T"] != rep["by_N"]["all"]["n"]:
                bad.append(f"{a} {z['setting']} {z['phase']} floor")
    md = S.tables(M, R, {a: S.readings59(M[a]["all"]) for a in S.ARMS}, S.design_counts(X[S.V59]), "smoke", 40, (999,), C2, PS, FA)
    ok("... reading 2 by setting (" + ", ".join(f"{k} {f4(z['contribution'])}" for k, z in C2["settings"].items())
       + f"), the partial-side split (flat n = 1 coverage l1k0: left-only {f4(PS['l1k0']['left-only']['1'][F_]['cov'])}, right-only "
       f"{f4(PS['l1k0']['right-only']['1'][F_]['cov'])}) and the floor medians (l1k4 {f4(FA['l1k4']['all']['min'])}-"
       f"{f4(FA['l1k4']['all']['max'])}, l0k4 {f4(FA['l0k4']['all']['median'])}) by loops and from the records; tables whole",
       not bad and not md_rows(md), "; ".join(bad[:3] + md_rows(md)[:2]))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_classes, t_floor, t_readings, t_summary, t_launcher, t_real, t_v59, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
