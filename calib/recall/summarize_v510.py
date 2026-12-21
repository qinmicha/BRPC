"""Summary of v5.10, the explanatory audit of the 1-D filter's over-coverage and one-sided misses (specification
docs/notes/v510_spec.md, binding; design in consultation 18 of the consultation log in docs/notes).  Explanatory only: no winner
selection, global narrowing or boundary correction; v5.9's calibration and usefulness readings are reported for every arm, without
a role.  Run from the repository root:

    python -m calib.recall.summarize_v510 [--dir figs/recall/s10/v5.10] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v510 --dir <runs> --seeds 999         (a development set, marked as such; never written
                                                                            to the study folder or inside it)

Input: the 120 JSONs of figs/recall/logs/s10_v510_run.sh: the eight 1-D settings of v5.9 (calib/recall/quick_theta_screen.py with
the options of s09: 1024 particles, both phases, --borrow_horizon 6 --borrow_full --horizon 6 --steps --priors distance all flat
--by_n --v44, the W = 0.25 tuned file figs/recall/s06/tuned_v56_wflat0.25.json, --borrow flat original), stream seeds 1110-1112,
in five arms (ARMS):
  l1k4    --lam 1 --kappa cov-len:4 --s2 floor      the v5.9 configuration: discrepant simulator, tempering, floor
  l1k0    --lam 1 --kappa cov-len:0 --s2 floor      without tempering
  l0k4    --lam 0 --kappa cov-len:4 --s2 floor      correct simulator
  l0k0    --lam 0 --kappa cov-len:0 --s2 floor      correct simulator, without tempering
  l1k4nf  --lam 1 --kappa cov-len:4 --s2 nofloor    the v5.9 configuration without the s2 floor
File names <setting>_s<seed>_<arm>.json.  No new screen code.  What the options do (multiregime.py, quick_theta_screen.py,
theta_fuse_pf.py; test_v510 t_real):
  --lam L         MRConfig.lam: the noiseless curve f_L(x) = y_sim(x, theta*) + L (eta(x; phi) - y_sim(x, theta*)).  L = 1 is the
                  default (eta itself: a discrepant simulator), and --lam 1 computes exactly what no --lam does (config.cfg then
                  holds lam); L = 0: the simulator is correct at theta*.  theta* (the full-window L2 projection), regimes,
                  segments, windows, batch sizes, inputs and noise draws do not depend on L; the stream number (it includes the
                  MRConfig's text) does, so the two lam values have other particle draws (no common random numbers across lam).
  --kappa cov-len:K   alpha_t = c_t ** K, c_t = hi - lo of the batch's design window (alpha 1 on [0, 1]): K = 4 gives the half
                  windows alpha 1/16, K = 0 gives every batch alpha 1 (no tempering), in the history and in every query filter;
                  the same stream number for both K.
  --s2 floor | nofloor   the likelihood scale s_t^2 = max(sigma_eps^2 = 0.04, min_g SSE_t(g) / N_t) | max(min_g SSE_t(g) / N_t,
                  1e-10) (theta_fuse_pf, v4.4); the seed does not depend on it.
Intervals (as v5.9, summarize_v59: the central 90 % filtered theta interval of every query, streams[].steps):
  flat          lo_local / hi_local
  (0.45, 0.25)  distance.lo / hi where the query fires, else lo_local / hi_local
Window classes, per query, from the design (the records hold each batch's window width c_t and size N_t, not where the window
lies): the stream of each setting, seed and phase is rebuilt from its design seeds (multiregime.make_stream with the setting's
MRConfig; DESIGN) and checked against every run's records (number of batches; each segment's tau and length; each batch's N_t,
c_t = hi - lo, theta* exactly, alpha_t = c_t ** K of the arm; every window one of design H's [0, 1], [0, 0.5], [0.25, 0.75],
[0.5, 1]).  The class of the query at batch t = tau + n - 1 is that of the windows of its segment's batches tau..t (the batches
its interval has seen):
  full          any full window [0, 1]
  partial-mid   partial windows only, at least one including [0.25, 0.75] (in design H: [0.25, 0.75] itself)
  partial-side  partial windows only, none including [0.25, 0.75] ([0, 0.5] and [0.5, 1] only)
Window groups: those three, partial (= partial-mid and partial-side: "partial only") and all (every query).
Stops, naming the run, if one is missing or
  settings      is not the run of its name: v5.9's description (summarize_v59.check_1d: tool, setting, no gate, 1024 particles,
                both phases, the seed, horizon 6, the priors, v4.2 intervals, the rules original flat, borrow horizon 6, full
                segments, W 0.25 and eps 0.45, the settings block) with the arm's lam in config.cfg, its kappa and s2 (config
                and the streams' s2 reports);
  records       summarize_v59's checks fail: layout (summarize_v56.layout_1d), borrow records, interval records, matching;
  design        the rebuilt design disagrees with the records (above);
  arms          the five arms of a stream differ where an arm cannot act: the queries (phase, t, n, segment, visit, window
                width) and truth in every arm; the retrieval (distance's and original's firing, k, k_grid) and the true-curve
                distances in the arms of the same lam (the data are the same there);
  repeats       another run of its setting and arm has flat's errors;
  revisits      the settings with revisits are not H and P;
  s_t^2         a stream's s_t^2 report (quick_theta_screen.s2_report, over all batches: n, mean, q05..q95; sigma_eps^2 / noise
                variance; guard hits) is incomplete or not over its batches.
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Measures: v5.9's (summarize_v59 module text) for flat and (0.45, 0.25) in every arm, by window group x visit x n (1..6 one by one,
1-3, 4-6), per setting (visits: first, and rev and all in H and P) and in the aggregate (settings weighted equally): coverage,
below-tail (x < L), above-tail (x > U), below - above, mean width, interval score; counts (queries, fired, misses below / above).
A run = one seed of one setting, both phases pooled; a setting's value = the mean over the seeds; the aggregate = the mean over the
settings with such a query; a seed's aggregate = the mean over the settings of their values in that seed.
Readings (fixed before the runs; explanatory; flat; early = n = 1..3; all visits; LIMITS, tolerance TOL = 1e-9 of summarize_v53:
">=" is >= x - TOL, "<" is < x - TOL, ">" is > x + TOL; nan fails).  Each needs its aggregate condition and, per condition, the
same direction in at least two seeds' aggregates (a reduction: the seed's reduction > 0; reading 3, two-sided: the seed's change
within the limit too); the seed rule is per condition, so different conditions may be met by different seeds (the seeds in the
direction of every condition of a reading are reported, "joint", without a role):
  1  tempering: in both lam arms (l1k4 -> l1k0 and l0k4 -> l0k0) removing tempering reduces the partial-only early flat mean width
     by >= 20 % ((width K4 - width K0) / width K4 >= 0.20) and the partial-only early flat coverage by >= 0.02 (cov K4 - cov
     K0 >= 0.02);
  2  discrepancy: at cov-len:0 (l1k0 -> l0k0) removing discrepancy reduces the full-window n = 1 flat excess coverage (coverage
     - 0.90) by >= 0.03 and the partial-mid n = 1 flat signed tail imbalance (below - above) by >= 0.03;
  3  floor: negligible if l1k4nf against l1k4 changes the aggregate early coverage by < 0.01 (|difference|) and the mean width
     by < 5 % (|difference| / l1k4's) for both rules (flat and (0.45, 0.25)).  It tests the floor in the original configuration
     (lam 1, cov-len:4) only; at lam 0 the floor binds far more often (floor activity below) and no arm removes it there.
Each arm also gets v5.9's readings 1-3 on (0.45, 0.25) (summarize_v59.reading1, 2, 3; no role here) and the paired seed statistic
of each of the readings' comparisons (summarize_v52.agg of its per-seed values: mean, 95 % t interval, sign-flip p; descriptive):
reading 1's width the relative reduction (A - B) / A, reading 1's coverage and reading 2 the difference A - B, reading 3 the signed
change B - A (width in theta units).
Descriptive, no role in a reading (reporting added after the code review, before the study's results):
  reading 2 by setting  the full-window n = 1 flat coverage reduction l1k0 -> l0k0 of each setting with such queries (the four H
                settings; P has no full window), and its contribution to the aggregate (its reduction over the number of those
                settings: the contributions add up to the aggregate's reduction), also per seed.  lam 1 -> 0 removes the
                discrepancy's projection bias and its dispersion together: their parts are not separately identified.  SHARED:
                H and H_stairs80 share every batch's input, window, size and noise draw and the segments (theta* differs), H_nr10
                and H_nr18w those of H's first batches (test_v510 t_classes): the four contributions are not independent.
  partial-side split  the partial-side queries by side: left-only (only [0, 0.5] among the batches tau..t), right-only (only
                [0.5, 1]), mixed-side (both); v5.9's measures by arm x n x cell, all visits, in the aggregate (settings with such a
                query weighted equally), with counts.
  floor activity  per stream, from its s_t^2 report (s_t^2 / noise variance over all T batches: mean, quantiles q05..q95 by numpy's
                linear interpolation; the records hold no per-batch value, so binding is bracketed, not counted): the median, and
                the share of batches at the floor (floor arms: s_t^2 = sigma_eps^2, the ratio sigma_eps^2 / noise variance = 1) or
                under it (nofloor: where the floor would bind), bracketed by the quantiles: a quantile at level l at (under) the
                floor puts at least floor((T - 1) l) + 1 batches there, one above it at most ceil((T - 1) l); per arm and setting,
                streams weighted equally.  The report's "below" is the share under 0.25 (quick_theta_screen.S2_LOW), not the floor.
  joint seeds   the seeds in the direction of every condition of a reading (above).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np

from . import dim_screen as D
from . import quick_theta_screen as QS
from . import summarize_v52 as S2
from . import summarize_v53 as Z
from . import summarize_v56 as S6
from . import summarize_v59 as S9
from .multiregime import make_stream
from .summarize_v52 import agg, dcell, f4, table, untie
from .theta_fuse_pf import S2_MODES

VERSION = "v5.10 summary"
DIR = "figs/recall/s10/v5.10"
SEEDS = (1110, 1111, 1112)
CONF = "w25"                                     # every run: the W = 0.25 tuned file, --borrow flat original (eps 0.45)
ARMS = {"l1k4": dict(lam=1.0, kappa="cov-len:4", s2="floor"),
        "l1k0": dict(lam=1.0, kappa="cov-len:0", s2="floor"),
        "l0k4": dict(lam=0.0, kappa="cov-len:4", s2="floor"),
        "l0k0": dict(lam=0.0, kappa="cov-len:0", s2="floor"),
        "l1k4nf": dict(lam=1.0, kappa="cov-len:4", s2="nofloor")}
LABEL = {"l1k4": "lam 1, cov-len:4, floor (the v5.9 configuration)", "l1k0": "lam 1, cov-len:0, floor (no tempering)",
         "l0k4": "lam 0, cov-len:4, floor (correct simulator)", "l0k0": "lam 0, cov-len:0, floor (correct simulator, no tempering)",
         "l1k4nf": "lam 1, cov-len:4, nofloor (the v5.9 configuration without the floor)"}
V59, NOFLOOR = "l1k4", "l1k4nf"
FLAT, W25 = S9.FLAT, S9.W25
CELLS = (FLAT, W25)
PRIMARY, SECONDARY, NGS, VIS = S9.PRIMARY, S9.SECONDARY, S9.NGS, S9.VIS
SET1, RECUR1 = S9.SET1, S9.RECUR1
WCLASSES = ("full", "partial-mid", "partial-side")
WGROUPS = {"all": WCLASSES, "full": ("full",), "partial": ("partial-mid", "partial-side"), "partial-mid": ("partial-mid",),
           "partial-side": ("partial-side",)}
WINDOWS_H = ((0.0, 1.0), (0.0, 0.5), (0.25, 0.75), (0.5, 1.0))      # design H's windows (multiregime.make_stream)
MID = (0.25, 0.75)
SIDES = ("left-only", "right-only", "mixed-side")    # partial-side by side: [0, 0.5] only, [0.5, 1] only, both (descriptive)
SHARED = ("H and H_stairs80 share every batch's input, window, size and noise draw and the segments (theta* differs); H_nr10 "
          "and H_nr18w share those of H's first batches (as many as they have; their segments and theta* differ)")   # t_classes
NOMINAL = 0.90
LIMITS = dict(temper_width=0.20, temper_cov=0.02, disc_excess=0.03, disc_imb=0.03, floor_cov=0.01, floor_width=0.05, seeds=2)
TOL = Z.TOL
NAN = float("nan")
TEXT = {"1": ("tempering: removing it (cov-len:4 -> 0) narrows the partial-only early flat intervals by >= 20 % and lowers their "
              "coverage by >= 0.02 in both lam arms (aggregate, and per condition two seeds)"),
        "2": ("discrepancy: removing it (lam 1 -> 0, at cov-len:0) lowers the full-window n = 1 flat excess coverage by >= 0.03 "
              "and the partial-mid n = 1 flat below - above by >= 0.03 (aggregate, and per condition two seeds)"),
        "3": ("floor: in the original configuration (l1k4: lam 1, cov-len:4) removing it changes the aggregate early coverage by "
              "< 0.01 and the mean width by < 5 % for flat and (0.45, 0.25) (aggregate, and per condition two seeds): negligible")}


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v510: {msg}")


def precheck() -> None:
    """What the launcher checks before it starts anything: v5.9's precheck (the W = 0.25 tuned file, the rules flat original),
    and that the screen takes every arm's options: kappa cov-len:K (its label the arm's), the s2 mode, lam an MRConfig field."""
    S9.precheck()
    for a, x in ARMS.items():
        k = QS.kappa_value(x["kappa"])
        if not QS.kappa_cov(k) or QS.kappa_label(k) != x["kappa"]:
            _fail(f"arm {a}: kappa {x['kappa']} is not a cov-len rule of the screen")
        if x["s2"] not in S2_MODES:
            _fail(f"arm {a}: s2 {x['s2']} is not a mode of the screen ({', '.join(S2_MODES)})")
        if QS.make_cfg(dict(lam=x["lam"])).lam != x["lam"]:
            _fail(f"arm {a}: lam {x['lam']} is not taken by the stream configuration")


def runs(seeds: Sequence[int] = SEEDS) -> Dict[tuple, str]:
    """{(setting, seed, arm): file name without .json}."""
    return {(x, s, a): f"{x}_s{s}_{a}" for x in SET1 for s in seeds for a in ARMS}


# ------------------------------------------------------------------------------------------------------------ one record
def check_run(js: dict, setting: str, seed: int, arm: str) -> list:
    """How a JSON's description differs from the run (setting, seed, arm): v5.9's description of the W = 0.25 configuration
    (summarize_v59.check_1d) with the arm's lam (config.cfg), kappa and s2 (config and every stream's s2 report)."""
    x = ARMS[arm]
    cf = js.get("config", {})
    cfg = dict(cf.get("cfg") or {})
    lam = cfg.pop("lam", None)
    v59 = dict(js, config=dict(cf, cfg=cfg, kappa="cov-len:4", v44=dict(cf.get("v44") or {}, s2="floor")))
    bad = S9.check_1d(v59, setting, seed, CONF)
    got = dict(lam=lam, kappa=str(cf.get("kappa")), s2=(cf.get("v44") or {}).get("s2"),
               s2_streams=sorted({str(((st.get("v44") or {}).get("s2") or {}).get("mode")) for st in js.get("streams", [])}))
    want = dict(lam=x["lam"], kappa=x["kappa"], s2=x["s2"], s2_streams=[x["s2"]])
    return bad + [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def design_of(st) -> SimpleNamespace:
    """The design of a stream (multiregime.Stream): per batch lo, hi, N, theta*; per segment tau, len."""
    B = st.batches
    return SimpleNamespace(lo=np.array([b["lo"] for b in B], float), hi=np.array([b["hi"] for b in B], float),
                           N=np.array([b["N"] for b in B], int), th=np.array([b["th"] for b in B], float),
                           tau=np.array([g["tau"] for g in st.segments], int), len=np.array([g["len"] for g in st.segments], int))


@lru_cache(maxsize=None)
def design(setting: str, seed: int, phase: str) -> SimpleNamespace:
    """The design of a run's stream rebuilt from its seeds (multiregime.make_stream with the setting's MRConfig, lam at its
    default: the design does not depend on it; design_of)."""
    return design_of(make_stream(int(seed), QS.make_cfg(dict(design="H", **S2.CFG1[setting], phase_mode=phase))))


def design_checks(js: dict, setting: str, seed: int, arm: str) -> list:
    """How the records of a run (layout already checked: borrow records t = 0..T-1 in order) disagree with the rebuilt design
    (module text, "design")."""
    K = QS.kappa_value(ARMS[arm]["kappa"])[2]
    bad = []
    for st in js["streams"]:
        ph, R = st["phase"], st["borrow"]
        d = design(setting, seed, ph)
        if st["T"] != len(d.lo):
            bad.append(f"phase {ph}: {st['T']} batches, the design {len(d.lo)}")
            continue
        win = set(zip(d.lo.tolist(), d.hi.tolist()))
        if not win <= set(WINDOWS_H):
            bad.append(f"phase {ph}: design windows {sorted(win - set(WINDOWS_H))} are not design H's")
        seg = np.array([r["seg"] for r in R], int)
        if seg.max() + 1 != len(d.tau) or not (np.array_equal(d.tau[seg], [r["tau"] for r in R])
                                               and np.array_equal(d.len[seg], [r["len"] for r in R])):
            bad.append(f"phase {ph}: segments (tau, length) are not the design's")
        c = d.hi - d.lo
        for name, got, want in (("N_t", [r["N_t"] for r in R], d.N), ("c_t", [r["c_t"] for r in R], c),
                                ("theta*", [r["theta_star"] for r in R], d.th),
                                ("alpha_t", [r["alpha_t"] for r in R], [QS.cov_alpha(v, K) for v in c])):
            if not np.array_equal(np.array(got, float), np.array(want, float)):
                bad.append(f"phase {ph}: {name} is not the design's")
    return bad


def history(setting: str, seed: int, x: SimpleNamespace) -> Dict[str, np.ndarray]:
    """Per interval record x (steps_1d) of a run, the number of its segment's batches tau..t (tau = t - n + 1) with a full
    window, a partial one including [0.25, 0.75] (mid), and the other partial ones within [0, 0.5] (left) and within [0.5, 1]
    (right)."""
    out = {w: np.zeros(len(x.t), int) for w in ("full", "mid", "left", "right")}
    for ph in set(x.phase):
        d = design(setting, seed, ph)
        full = (d.lo <= 0.0) & (d.hi >= 1.0)
        mid = ~full & (d.lo <= MID[0]) & (d.hi >= MID[1])
        flags = dict(full=full, mid=mid, left=~full & ~mid & (d.hi <= 0.5), right=~full & ~mid & (d.lo >= 0.5))
        i = np.array([p == ph for p in x.phase], bool)
        t, tau = x.t[i].astype(int), (x.t[i] - x.n[i] + 1).astype(int)
        for w, v in flags.items():
            c = np.concatenate([[0], np.cumsum(v)])
            out[w][i] = c[t + 1] - c[tau]
    return out


def classes(setting: str, seed: int, x: SimpleNamespace) -> np.ndarray:
    """The window class (WCLASSES) of every interval record x (steps_1d) of a run: its segment's batches tau..t, tau = t - n + 1."""
    h = history(setting, seed, x)
    return np.where(h["full"] > 0, "full", np.where(h["mid"] > 0, "partial-mid", "partial-side")).astype(object)


def sides(setting: str, seed: int, x: SimpleNamespace) -> np.ndarray:
    """The side (SIDES) of every partial-side interval record x of a run ('' for the others): left-only, right-only, mixed-side."""
    h = history(setting, seed, x)
    side = (h["full"] == 0) & (h["mid"] == 0)
    return np.where(~side, "", np.where((h["left"] > 0) & (h["right"] > 0), "mixed-side",
                                        np.where(h["left"] > 0, "left-only", "right-only"))).astype(object)


def arms_pair(got: Dict[str, tuple]) -> list:
    """Where the five arms (x, b) of one stream must agree (module text, "arms"): the names of the parts that do not."""
    eq = lambda u, v: len(u) == len(v) and np.array_equal(u, v, equal_nan=True)
    same = lambda a, b, ks: all(eq(getattr(a, k), getattr(b, k)) for k in ks)
    (x0, b0), bad = got[V59], []
    for a, (x, b) in got.items():
        if not (x.phase == x0.phase and same(x, x0, ("t", "n", "seg", "rev", "width")) and b.phase == b0.phase
                and same(b, b0, ("n", "t", "seg", "elig", "rev", "c"))):
            bad.append(f"queries ({a})")
        if not (eq(x.x, x0.x) and eq(b.theta, b0.theta)):
            bad.append(f"truth ({a})")
    for lam in sorted({x["lam"] for x in ARMS.values()}):
        arms = [a for a in ARMS if ARMS[a]["lam"] == lam]
        (x1, b1) = got[arms[0]]
        for a in arms[1:]:
            x, b = got[a]
            if not (same(x, x1, ("fired", "k")) and eq(b.fired["original"], b1.fired["original"])
                    and eq(b.k["original"], b1.k["original"]) and eq(b.kg, b1.kg) and eq(b.dtrue, b1.dtrue)):
                bad.append(f"retrieval ({a} against {arms[0]})")
    return bad


def qkey(q: float) -> str:
    """The key of quantile level q in an s_t^2 report (quick_theta_screen._qs): q05, q25, ..."""
    return f"q{int(round(100 * q)):02d}"


def s2_checks(js: dict) -> list:
    """How a run's s_t^2 reports (module text, "s_t^2") are incomplete: per stream, by_N.all with n, mean and the quantiles
    q05..q95 (numbers), sigma_eps^2 / noise variance and the guard count; n the stream's batches."""
    bad = []
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for st in js["streams"]:
        r = (st.get("v44") or {}).get("s2") or {}
        a = (r.get("by_N") or {}).get("all") or {}
        if not (all(num(a.get(k)) for k in ["n", "mean"] + [qkey(q) for q in QS.S2_Q])
                and num(r.get("sigma_eps2_over_noise")) and num(r.get("guard_hits"))):
            bad.append(f"phase {st.get('phase')}: the s_t^2 report is incomplete")
        elif a["n"] != st["T"]:
            bad.append(f"phase {st.get('phase')}: the s_t^2 report is over {a['n']} batches, the stream has {st['T']}")
    return bad


def run_10(x: SimpleNamespace, wc: np.ndarray, ws=None, s2=()) -> SimpleNamespace:
    """A run (one seed of one setting, both phases) of one arm from its interval records x: n, rev, fired, x, window class wc,
    side ws (partial-side; '' else), lo / hi per cell, the per-query measures v[cell] (summarize_v59.per_query) and the streams'
    s_t^2 reports s2 (phase added)."""
    lo = {FLAT: x.lo_loc, W25: np.where(x.fired, x.lo, x.lo_loc)}
    hi = {FLAT: x.hi_loc, W25: np.where(x.fired, x.hi, x.hi_loc)}
    return SimpleNamespace(n=x.n.astype(int), rev=x.rev.copy(), fired=x.fired.copy(), x=x.x.copy(), wc=wc,
                           ws=np.full(len(wc), "", object) if ws is None else ws, lo=lo, hi=hi,
                           v={c: S9.per_query(x.x, lo[c], hi[c]) for c in CELLS}, s2=list(s2))


# ------------------------------------------------------------------------------------------------------------ loading
def load(d: str, seeds: Sequence[int] = SEEDS) -> Dict[str, Dict[str, Dict[int, SimpleNamespace]]]:
    """{arm: {setting: {seed: run}}} of every run, checked (module text)."""
    want = runs(seeds)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out: Dict[str, Dict[str, Dict[int, SimpleNamespace]]] = {a: {} for a in ARMS}
    seen: Dict[tuple, str] = {}
    W = S9.CFGS[CONF]["wflat"]
    for p in SET1:
        for s in seeds:
            got = {}
            for a in ARMS:
                n = want[(p, s, a)]
                try:
                    js = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                except ValueError as e:          # a truncated or damaged file
                    _fail(f"{n}.json is not readable JSON: {e}")
                bad = check_run(js, p, s, a) or S6.layout_1d(js)
                if not bad:
                    try:
                        b, x = S9.borrow_1d(js), S9.steps_1d(js)
                    except (KeyError, TypeError, AttributeError, ValueError) as e:
                        bad = [f"a borrow or interval record without a field ({e!r})"]
                if not bad:
                    bad = S9.borrow_checks(b, W) or S9.steps_checks(x) or S9.match(x, b)
                if not bad:
                    try:
                        bad = design_checks(js, p, s, a)
                    except (KeyError, TypeError, ValueError, IndexError) as e:
                        bad = [f"a borrow record without a design field ({e!r})"]
                if not bad:
                    bad = s2_checks(js)
                if bad:
                    _fail(f"{n}.json is not that run: " + "; ".join(bad))
                o = seen.setdefault((p, a, b.err["flat"].tobytes()), n)
                if o != n:
                    _fail(f"{o} and {n} are the same stream")
                got[a] = (x, b, [dict(st["v44"]["s2"], phase=st["phase"]) for st in js["streams"]])
            bad = arms_pair({a: v[:2] for a, v in got.items()})
            if bad:
                _fail(f"the arms of {p}_s{s} differ where an arm cannot act: {', '.join(bad)}")
            wc, ws = classes(p, s, got[V59][0]), sides(p, s, got[V59][0])
            for a in ARMS:
                out[a].setdefault(p, {})[s] = run_10(got[a][0], wc, ws, got[a][2])
    for a in ARMS:
        recur = tuple(p for p in SET1 if any(q.rev.any() for q in out[a][p].values()))
        if recur != RECUR1:
            _fail(f"arm {a}: the settings with revisits are {' '.join(recur) or 'none'}, not {' '.join(RECUR1)}")
    return out


# ------------------------------------------------------------------------------------------------------------ measures
def restrict(R: Dict[int, SimpleNamespace], wg: str) -> Dict[int, SimpleNamespace]:
    """The runs R with the queries outside window group wg set to n = 0, which no n group holds: summarize_v59.block over them
    is the block of the window group."""
    return keep(R, lambda q: np.isin(q.wc, WGROUPS[wg]))


def keep(R: Dict[int, SimpleNamespace], m) -> Dict[int, SimpleNamespace]:
    """The runs R with the queries outside the mask m(run) set to n = 0."""
    return {s: SimpleNamespace(**dict(vars(q), n=np.where(m(q), q.n, 0))) for s, q in R.items()}


def measures(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """One arm: {window group: dict(sv=[setting][visit][n group][cell], agg=[visit][n group][cell])} (summarize_v59.block and
    combine); a setting's visits: first, and rev and all in H and P (the aggregate over all visits uses every setting)."""
    out = {}
    for wg in WGROUPS:
        R = {k: restrict(X[k], wg) for k in SET1}
        sv = {k: {v: {ng: {c: S9.block(R[k], c, ng, v) for c in CELLS} for ng in NGS} for v in VIS} for k in SET1}
        ag = {v: {ng: {c: S9.combine({k: sv[k][v][ng][c] for k in SET1}) for c in CELLS} for ng in NGS} for v in VIS}
        out[wg] = dict(sv={k: {v: sv[k][v] for v in S9.visits(k)} for k in SET1}, agg=ag)
    return out


def design_counts(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """Queries per window class and n (1..6, 1-3, 4-6), pooled over the settings, seeds and phases (the design: every arm's)."""
    return {ng: {w: int(sum(np.sum(np.isin(q.n, S9.NG[ng]) & (q.wc == w)) for R in X.values() for q in R.values()))
                 for w in WCLASSES} for ng in NGS}


def side_measures(X: Dict[str, Dict[int, SimpleNamespace]]) -> dict:
    """One arm, descriptive (module text, "partial-side split"): {side: {n group: {cell: aggregate}}} over all visits
    (summarize_v59.block per setting, combine over the settings with such a query)."""
    out = {}
    for sd in SIDES:
        R = {k: keep(X[k], lambda q, sd=sd: q.ws == sd) for k in SET1}
        out[sd] = {ng: {c: S9.combine({k: S9.block(R[k], c, ng, "all") for k in SET1}) for c in CELLS} for ng in NGS}
    return out


def by_setting(M: Dict[str, dict]) -> dict:
    """Reading 2's full-window n = 1 flat coverage reduction l1k0 -> l0k0 by setting (module text, "reading 2 by setting"):
    per setting of the aggregate its coverage in both arms (seed means), queries, reduction and contribution (the reduction over
    the number of settings), per seed alike (a seed's contribution: over the settings with a value in that seed)."""
    A, B = M["l1k0"]["full"], M["l0k0"]["full"]
    a0, b0 = A["agg"]["all"]["1"][FLAT], B["agg"]["all"]["1"][FLAT]
    ks = list(a0["settings"])
    blk = lambda X, k: X["sv"][k].get("all", X["sv"][k]["first"])["1"][FLAT]      # no revisits: all = first
    sv = {k: (blk(A, k), blk(B, k)) for k in ks}
    seeds = sorted(a0["seeds"]["cov"])
    ns = {s: sum(bool(np.isfinite(a["seeds"]["cov"].get(s, NAN))) for a, _ in sv.values()) for s in seeds}
    rows = {}
    for k, (a, b) in sv.items():
        r = a["cov"] - b["cov"]
        ps = {}
        for s in seeds:
            x, y = a["seeds"]["cov"].get(s, NAN), b["seeds"]["cov"].get(s, NAN)
            ps[s] = dict(A=x, B=y, reduction=x - y, contribution=(x - y) / ns[s] if ns[s] and np.isfinite(x - y) else NAN)
        rows[k] = dict(queries=a["queries"], A=a["cov"], B=b["cov"], reduction=r, contribution=r / len(ks), seeds=ps)
    return dict(what="full-window n = 1 flat coverage, reduction lam 1 -> 0 (cov-len:0)", A_arm="l1k0", B_arm="l0k0",
                n_settings=len(ks), A=a0["cov"], B=b0["cov"], reduction=a0["cov"] - b0["cov"], seeds={s: a0["seeds"]["cov"][s] - b0["seeds"]["cov"][s]
                                                                            for s in seeds}, settings=rows, shared=SHARED)


# ------------------------------------------------------------------------------------------------------------ floor activity
def bracket(rep: dict) -> dict:
    """One stream's s_t^2 report (module text, "floor activity"): T, the median and mean of s_t^2 / noise variance, the floor
    level (sigma_eps^2 / noise variance), and [lower, upper] of the share of batches at the floor (mode floor: ratio <= level)
    or under it (nofloor: ratio < level) from the quantiles; the guard count."""
    a, f, T = rep["by_N"]["all"], float(rep["sigma_eps2_over_noise"]), int(rep["by_N"]["all"]["n"])
    at = (lambda v: Z.le(v, f)) if rep["mode"] == "floor" else (lambda v: Z.lt(v, f))
    lo, hi = 0.0, 1.0
    for q in QS.S2_Q:
        h = round((T - 1) * q, 9)
        if at(a[qkey(q)]):
            lo = max(lo, (math.floor(h) + 1) / T)
        else:
            hi = min(hi, math.ceil(h) / T)
    return dict(T=T, median=float(a[qkey(0.5)]), mean=float(a["mean"]), level=f, lower=lo, upper=hi,
                half=bool(at(a[qkey(0.5)])), guard_hits=int(rep["guard_hits"]), mode=rep["mode"])


def floor_summary(st: list) -> dict:
    """Streams weighted equally: their number, the median, min and max of their medians, the mean of their lower and upper
    bounds (bounds on the mean share), the streams at (under) the floor on at least half their batches, guard hits."""
    med = [z["median"] for z in st]
    return dict(streams=len(st), median=float(np.median(med)), min=float(min(med)), max=float(max(med)),
                lower=float(np.mean([z["lower"] for z in st])), upper=float(np.mean([z["upper"] for z in st])),
                half=sum(z["half"] for z in st), guard_hits=sum(z["guard_hits"] for z in st))


def floor_activity(X: Dict[str, Dict[str, Dict[int, SimpleNamespace]]]) -> dict:
    """{arm: dict(streams=[setting, seed, phase, bracket], settings={setting: floor_summary}, all=floor_summary)}."""
    out = {}
    for a in ARMS:
        st = [dict(setting=k, seed=s, phase=r["phase"], **bracket(r)) for k in SET1 for s in sorted(X[a][k])
              for r in X[a][k][s].s2]
        out[a] = dict(streams=st, settings={k: floor_summary([z for z in st if z["setting"] == k]) for k in SET1},
                      all=floor_summary(st))
    return out


# ------------------------------------------------------------------------------------------------------------ readings
def _rel(a: float, b: float) -> float:
    """(a - b) / a: the relative reduction from a to b (nan when a is 0 or nan)."""
    return (a - b) / a if a and a == a else NAN


def _diff(a: float, b: float) -> float:
    return a - b


def compare(A: dict, B: dict, m: str, f=_diff) -> tuple:
    """(f(A, B) of measure m in the aggregate, {seed: f of the seeds' aggregates}) of two blocks (combine)."""
    return f(A[m], B[m]), {s: f(A["seeds"][m][s], B["seeds"][m][s]) for s in A["seeds"][m]}


def reduction(r: str, what: str, A: dict, B: dict, m: str, limit: float, f=_diff, shift: float = 0.0) -> tuple:
    """A reduction condition: the aggregate f(A, B) >= limit, and the seeds whose f(A, B) > 0 at least LIMITS["seeds"] (the
    same direction).  shift: subtracted from both values (excess coverage), reported with them."""
    v, vs = compare(A, B, m, f)
    cs = [S9.cond(r, "aggregate", what, v, ">=", limit),
          S9.cond(r, "seeds", f"{what}: seeds with a reduction > 0", sum(Z.gt(x, 0.0) for x in vs.values()), ">=", LIMITS["seeds"])]
    det = dict(what=what, A=A[m] - shift, B=B[m] - shift, value=v, seeds={s: dict(A=A["seeds"][m][s] - shift,
                                                                                    B=B["seeds"][m][s] - shift, value=x,
                                                                                    ok=Z.gt(x, 0.0))
                                                                         for s, x in vs.items()},
               paired=agg({s: float(untie(x)) for s, x in vs.items()}), paired_stat="(A - B) / A" if f is _rel else "A - B")
    return cs, det


def negligible(r: str, what: str, A: dict, B: dict, m: str, limit: float, f) -> tuple:
    """A two-sided condition: the aggregate f(A, B) < limit, and the seeds whose f(A, B) < limit too at least LIMITS["seeds"]."""
    v, vs = compare(A, B, m, f)
    cs = [S9.cond(r, "aggregate", what, v, "<", limit),
          S9.cond(r, "seeds", f"{what}: seeds within the limit", sum(Z.lt(x, limit) for x in vs.values()), ">=", LIMITS["seeds"])]
    sd = {s: B["seeds"][m][s] - A["seeds"][m][s] for s in vs}
    det = dict(what=what, A=A[m], B=B[m], value=v, seeds={s: dict(A=A["seeds"][m][s], B=B["seeds"][m][s], value=x,
                                                                  ok=Z.lt(x, limit))
                                                       for s, x in vs.items()},
               paired=agg({s: float(untie(x)) for s, x in sd.items()}), paired_stat="B - A")
    return cs, det


def readings(M: Dict[str, dict]) -> dict:
    """Readings 1-3 of v5.10 (module text) on the measures M[arm][window group] of every arm, with their details."""
    L, cs, det = LIMITS, [], {"1": [], "2": [], "3": []}
    early = lambda a, wg, ng, c=FLAT: M[a][wg]["agg"]["all"][ng][c]
    for lam in ("1", "0"):
        A, B = early(f"l{lam}k4", "partial", PRIMARY), early(f"l{lam}k0", "partial", PRIMARY)
        for what, m, lim, f in ((f"lam {lam}: partial-only n <= 3 flat mean width, relative reduction cov-len:4 -> 0", "width",
                                 L["temper_width"], _rel),
                                (f"lam {lam}: partial-only n <= 3 flat coverage, reduction cov-len:4 -> 0", "cov", L["temper_cov"],
                                 _diff)):
            c, x = reduction("1", what, A, B, m, lim, f)
            cs += c
            det["1"].append(dict(x, A_arm=f"l{lam}k4", B_arm=f"l{lam}k0", measure=m))
    A, B = early("l1k0", "full", "1"), early("l0k0", "full", "1")
    c, x = reduction("2", "full-window n = 1 flat excess coverage (coverage - 0.90), reduction lam 1 -> 0 (cov-len:0)", A, B,
                     "cov", L["disc_excess"], shift=NOMINAL)
    cs += c
    det["2"].append(dict(x, A_arm="l1k0", B_arm="l0k0", measure="cov - 0.90"))
    A, B = early("l1k0", "partial-mid", "1"), early("l0k0", "partial-mid", "1")
    c, x = reduction("2", "partial-mid n = 1 flat below - above, reduction lam 1 -> 0 (cov-len:0)", A, B, "diff", L["disc_imb"])
    cs += c
    det["2"].append(dict(x, A_arm="l1k0", B_arm="l0k0", measure="below - above"))
    for cell in CELLS:
        A, B = early(V59, "all", PRIMARY, cell), early(NOFLOOR, "all", PRIMARY, cell)
        for what, m, lim, f in ((f"{cell}: early coverage, |nofloor - floor|", "cov", L["floor_cov"], lambda a, b: abs(b - a)),
                                (f"{cell}: early mean width, |nofloor - floor| / floor", "width", L["floor_width"],
                                 lambda a, b: abs(b - a) / a if a and a == a else NAN)):
            c, x = negligible("3", what, A, B, m, lim, f)
            cs += c
            det["3"].append(dict(x, A_arm=V59, B_arm=NOFLOOR, measure=m, cell=cell))
    passed = {r: all(c["met"] for c in cs if c["reading"] == r) for r in ("1", "2", "3")}
    statements = {r: (TEXT[r] + f": reading {r} met") if passed[r] else f"reading {r} not met ({TEXT[r].split(':')[0]}; "
                  f"failed: {'; '.join(c['what'] + ' (' + c['scope'] + ')' for c in cs if c['reading'] == r and not c['met'])})"
                  for r in passed}
    seeds = sorted({s for r in det for x in det[r] for s in x["seeds"]})
    joint = {r: [s for s in seeds if all(x["seeds"][s]["ok"] for x in det[r])] for r in det}
    return dict(conditions=cs, passed=passed, statements=statements, details=det,
                failed=[f"{c['reading']} {c['scope']}: {c['what']}" for c in cs if not c["met"]],
                joint=dict(seeds=joint, of=len(seeds), role="none (descriptive; the seed rule is per condition)"))


def readings59(Ma: dict) -> dict:
    """v5.9's readings 1-3 (summarize_v59) on one arm's measures over all windows (no role here)."""
    A, F = Ma["agg"]["all"][PRIMARY][W25], Ma["agg"]["all"][PRIMARY][FLAT]
    r1, s1 = S9.reading1(A)
    r2 = S9.reading2(Ma)
    r3, s3 = S9.reading3(A, F)
    passed = {k: all(c["met"] for c in x) for k, x in (("1", r1), ("2", r2), ("3", r3))}
    off = [k for k, v in passed.items() if not v]
    statement = S9.CLAIM if not off else f"{S9.NOCLAIM}: reading{'s' * (len(off) > 1)} {', '.join(off)} not met"
    return dict(role="none (v5.10 is explanatory)", conditions=r1 + r2 + r3, passed=passed, all=not off, statement=statement,
                seeds1=s1, seeds3=s3, r2_met=sum(c["met"] for c in r2), r2_n=len(r2))


# ------------------------------------------------------------------------------------------------------------ output
def esc(v) -> str:
    """A markdown table cell: '|' escaped (the absolute values in reading 3's texts)."""
    return str(v).replace("|", "\\|")


def mdtable(head: Sequence[str], rows) -> list:
    """summarize_v52.table with every cell escaped (esc)."""
    return table([esc(h) for h in head], [[esc(c) for c in r] for r in rows])


def btxt(z: dict) -> str:
    """[lower, upper] of a floor bracket."""
    return f"[{z['lower']:.3f}, {z['upper']:.3f}]"


def tables(M: dict, R: dict, R59: dict, cnt: dict, dev: str, nruns: int, seeds: Sequence[int], C2: dict, PS: dict,
           FA: dict) -> str:
    yn = {True: "yes", False: "no"}
    note = (" Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both "
            "phases pooled within a seed), settings weighted equally; '-' = no such query.")
    md = ["# v5.10: explanatory audit of the 1-D filter's over-coverage and one-sided misses", "",
          (f"**{dev}** " if dev else "") + f"{nruns} runs: eight settings x {len(seeds)} stream seeds "
          f"({', '.join(map(str, seeds))}) x five arms, W = 0.25, eps 0.45. Specification docs/notes/v510_spec.md; definitions "
          "calib/recall/summarize_v510.py. Explanatory only: no winner selection, global narrowing or boundary correction; v5.9's "
          "readings are reported per arm without a role. Interval [L, U] = the central 90 % filtered theta interval after batch t; "
          "x = theta* at batch t. Every history-eligible query, fired or not. Seeds: phases pooled; settings weighted equally. "
          "Score S = (U - L) + 20 [(L - x)+ + (x - U)+]. Screening evidence: three seeds of one generator.", ""]
    md += mdtable(["arm", "lam", "kappa", "s2", "what"], [[a, f"{x['lam']:g}", x["kappa"], x["s2"], LABEL[a]] for a, x in ARMS.items()])
    md += ["Window class of a query (from the design, rebuilt from its seeds and checked against the records): the windows of its "
           "segment's batches tau..t. full = any [0, 1]; partial-mid = partial only, at least one [0.25, 0.75]; partial-side = "
           "partial only, [0, 0.5] and [0.5, 1] only (by side, descriptive: left-only, right-only, mixed-side); partial = "
           "partial-mid and partial-side. Cells: flat = lo_local / hi_local; (0.45, 0.25) = distance's interval where it fires, "
           "else local.", ""]
    md += ["## Readings (explanatory; flat; all visits)", ""]
    md += [f"- **{R['statements'][r]}**" for r in ("1", "2", "3")] + [""]
    jt = R["joint"]
    md += ["The two-seed rule is per condition: each condition needs its direction (a reduction > 0; reading 3: within the "
           "limit) in at least two seeds' aggregates, and different conditions may be met by different seeds. Joint (descriptive, "
           "no role), the seeds in the direction of every condition of the reading: "
           + "; ".join(f"reading {r} {len(jt['seeds'][r])} of {jt['of']}" + (f" ({', '.join(map(str, jt['seeds'][r]))})"
                                                                            if jt["seeds"][r] else "") for r in ("1", "2", "3"))
           + ". Reading 3 tests the floor in the original configuration only (l1k4: lam 1, cov-len:4; floor activity below)."]
    md += mdtable(["reading", "scope", "what", "value", "limit", "met"],
                  [[c["reading"], c["scope"], c["what"], S9.val(c), S9.lim(c), yn[c["met"]]] for c in R["conditions"]])
    rows = []
    for r in ("1", "2", "3"):
        for x in R["details"][r]:
            rows.append([r, x["what"], f"{x['A_arm']} {f4(x['A'])}", f"{x['B_arm']} {f4(x['B'])}", f4(x["value"]),
                         "; ".join(f"{s}: {f4(y['A'])} / {f4(y['B'])} -> {f4(y['value'])}" for s, y in x["seeds"].items()),
                         x["paired_stat"], dcell(x["paired"])])
    md += ["Per reading: the two arms' aggregate values, the reading's value, per seed (A / B -> value), and the paired seed "
           "statistic, summarize_v52.agg of its per-seed values: mean [95 % t interval] sign-flip p (seed values). The statistic: "
           "reading 1's width the relative reduction (A - B) / A (the reading's value per seed), reading 1's coverage and reading "
           "2 the difference A - B (reading 2's excess: the 0.90 cancels), reading 3 the signed change B - A (width in theta "
           "units, not relative):"]
    md += mdtable(["reading", "what", "A", "B", "value", "per seed", "paired statistic", "paired seed values"], rows)
    md += ["## Reading 2 by setting (descriptive; no role)", "",
           f"{C2['what']}, all visits: each setting with such queries (P has no full window), its coverage in {C2['A_arm']} and "
           f"{C2['B_arm']} (seed means), its reduction and its contribution to the aggregate reduction (the reduction / "
           f"{C2['n_settings']} settings: the contributions add up to the aggregate's, reading 2's first value); per seed: "
           "reduction -> contribution (over the settings with a value in that seed). lam 1 -> 0 removes the discrepancy's "
           "projection bias and its dispersion together: their parts are not separately identified. " + SHARED + ": the "
           "contributions are not independent."]
    rows = [[k, str(z["queries"]), f4(z["A"]), f4(z["B"]), f4(z["reduction"]), f4(z["contribution"]),
             "; ".join(f"{s}: {f4(y['reduction'])} -> {f4(y['contribution'])}" for s, y in z["seeds"].items())]
            for k, z in C2["settings"].items()]
    rows.append(["aggregate", str(sum(z["queries"] for z in C2["settings"].values())), f4(C2["A"]), f4(C2["B"]),
                 f4(C2["reduction"]), f4(sum(z["contribution"] for z in C2["settings"].values())),
                 "; ".join(f"{s}: {f4(v)}" for s, v in C2["seeds"].items())])
    md += mdtable(["setting", "queries", f"{C2['A_arm']} coverage", f"{C2['B_arm']} coverage", "reduction", "contribution",
                   "per seed"], rows)
    md += ["## Floor activity (descriptive; no role)", "",
           "Per stream, from its s_t^2 report (s_t^2 / noise variance 0.04 over all its batches; the floor sigma_eps^2 / noise "
           "variance = 1): the median, and the share of batches at the floor (floor arms) or under it (nofloor: where the floor "
           "would bind), bracketed [lower, upper] by the saved quantiles q05..q95: the records hold no per-batch s_t^2, so "
           "binding is bracketed, not counted. Streams weighted equally: the median of their medians [min, max], the mean "
           "bracket, the streams at (under) the floor on at least half their batches (median at it), guard hits. The report's "
           "'below' is the share under 0.25, not the floor. Reading 3 removes the floor at lam 1 and cov-len:4 only."]
    md += mdtable(["arm", "lam", "kappa", "s2", "streams", "median s_t^2 / 0.04 [min, max]", "share at (under) the floor",
                   "streams at it on >= half", "guard hits"],
                  [[a, f"{ARMS[a]['lam']:g}", ARMS[a]["kappa"], ARMS[a]["s2"], str(z["streams"]),
                    f"{f4(z['median'])} [{f4(z['min'])}, {f4(z['max'])}]", btxt(z), str(z["half"]), str(z["guard_hits"])]
                   for a, z in ((a, FA[a]["all"]) for a in ARMS)])
    md += ["By setting: the median of the streams' medians, the share at (under) the floor [lower, upper] (mean over streams)."]
    md += mdtable(["setting"] + list(ARMS), [[k] + [f"{f4(FA[a]['settings'][k]['median'])} {btxt(FA[a]['settings'][k])}"
                                                    for a in ARMS] for k in SET1])
    md += ["## Partial-side split (descriptive; no role)", "",
           "The partial-side queries by side: left-only (only [0, 0.5] among the batches tau..t), right-only (only [0.5, 1]), "
           "mixed-side (both). All visits; settings with such a query; queries (fired) of the design (every arm's)." + note]
    md += mdtable(["side", "n", "cell", "settings", "queries (fired)"] + list(ARMS),
                  [[sd, ng, c, str(len(PS[V59][sd][ng][c]["settings"])),
                    f"{PS[V59][sd][ng][c]['queries']} ({PS[V59][sd][ng][c]['fired']})"] + [S9.cs5(PS[a][sd][ng][c]) for a in ARMS]
                   for sd in SIDES for ng in NGS for c in CELLS])
    md += ["Below - above by side (n = 1, 1..3, 4..6):"]
    md += mdtable(["side", "n", "cell"] + list(ARMS), [[sd, ng, c] + [S9.sd4(PS[a][sd][ng][c]["diff"]) for a in ARMS]
                                                      for sd in SIDES for ng in ("1", PRIMARY, SECONDARY) for c in CELLS])
    md += ["## v5.9's readings per arm (no role here)", "",
           "(0.45, 0.25), n = 1..3, all visits, all windows (summarize_v59 readings 1-3: 1 marginal calibration, 2 heterogeneity, "
           "3 usefulness against flat)."]
    rows = []
    for a in ARMS:
        x, A, F = R59[a], M[a]["all"]["agg"]["all"][PRIMARY][W25], M[a]["all"]["agg"]["all"][PRIMARY][FLAT]
        rows.append([a, yn[x["passed"]["1"]], f"{yn[x['passed']['2']]} ({x['r2_met']}/{x['r2_n']})", yn[x["passed"]["3"]],
                     " / ".join(f4(A[m]) for m in ("cov", "below", "above", "width", "score")),
                     " / ".join(f4(F[m]) for m in ("cov", "below", "above", "width", "score")), x["statement"]])
    md += mdtable(["arm", "1", "2 (conditions met)", "3", "(0.45, 0.25) cov / below / above / width / score",
                   "flat cov / below / above / width / score", "statement"], rows)
    md += ["## Window classes (the design; every arm)", "", "Queries pooled over settings, seeds and phases."]
    md += mdtable(["n"] + list(WCLASSES) + ["all"], [[ng] + [str(cnt[ng][w]) for w in WCLASSES] + [str(sum(cnt[ng].values()))]
                                                     for ng in NGS])
    md += ["## Arms side by side (aggregate, all visits)", "", "n = 1, 1..3 and 4..6." + note]
    md += mdtable(["window", "n", "cell"] + list(ARMS),
                  [[wg, ng, c] + [S9.cs5(M[a][wg]["agg"]["all"][ng][c]) for a in ARMS]
                   for wg in WGROUPS for ng in ("1", PRIMARY, SECONDARY) for c in CELLS])
    for a in ARMS:
        md += [f"## {a}: aggregate by window, visit and n", "", LABEL[a] + ". Settings with such queries, queries (fired) pooled."
               + note]
        rows = []
        for wg in WGROUPS:
            for v in VIS:
                for ng in NGS:
                    x = M[a][wg]["agg"][v][ng]
                    rows.append([wg, v, ng, str(len(x[FLAT]["settings"])), f"{x[FLAT]['queries']} ({x[FLAT]['fired']})"]
                                + [S9.cs5(x[c]) for c in CELLS] + [S9.sd4(x[c]["diff"]) for c in CELLS])
        md += mdtable(["window", "visit", "n", "settings", "queries (fired)", FLAT, W25, f"{FLAT} below - above",
                       f"{W25} below - above"], rows)
        md += [f"## {a}: by setting, window and visit", "", LABEL[a] + ". n = 1..3 and 4..6; rev and all in H and P." + note]
        md += mdtable(["setting", "window", "visit", "n", "queries (fired)"] + list(CELLS),
                      [[k, wg, v, ng, f"{M[a][wg]['sv'][k][v][ng][FLAT]['queries']} ({M[a][wg]['sv'][k][v][ng][FLAT]['fired']})"]
                       + [S9.cs5(M[a][wg]["sv"][k][v][ng][c]) for c in CELLS]
                       for k in SET1 for wg in WGROUPS for v in S9.visits(k) for ng in (PRIMARY, SECONDARY)])
    return "\n".join(md).rstrip() + "\n"


def in_study(folder) -> bool:
    """folder is the study folder DIR (from the repository root) or inside it: real paths compared without case (the volume may
    ignore case; a part that does not exist keeps the case it is written in), and, when the study folder exists, folder and
    each of its existing ancestors against it by identity (os.path.samefile)."""
    study = D.ROOT / DIR
    f, s = os.path.realpath(folder), os.path.realpath(study)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    if study.is_dir():
        p = Path(f)
        return any(q.exists() and os.path.samefile(q, study) for q in (p, *p.parents))
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 120 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="a development set: these stream seeds")
    a = ap.parse_args(argv)
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None else f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}): not the study's runs."
    if dev and in_study(a.out or a.dir):
        raise SystemExit(f"summarize_v510: a development summary (--seeds) may not write to the study folder {DIR} or inside it "
                         f"({a.out or a.dir}); give --out.  Nothing written.")
    precheck()
    X = load(a.dir, seeds)
    M = {arm: measures(X[arm]) for arm in ARMS}
    R, R59, cnt = readings(M), {arm: readings59(M[arm]["all"]) for arm in ARMS}, design_counts(X[V59])
    C2, PS, FA = by_setting(M), {arm: side_measures(X[arm]) for arm in ARMS}, floor_activity(X)
    md, out = tables(M, R, R59, cnt, dev, len(runs(seeds)), seeds, C2, PS, FA), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds),
                                                        arms=ARMS, cells=list(CELLS), window_groups=WGROUPS, limits=LIMITS,
                                                        tol=TOL, readings=R, readings_v59=R59, window_counts=cnt, measures=M,
                                                        sides=list(SIDES), reading2_by_setting=C2, partial_side=PS,
                                                        floor_activity=FA))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
