"""Summary of v5.12, the joint PlantSim evaluation of the emulator correction and the veto on the fresh panels (specification
docs/notes/v512_spec.md, binding; design in consultation 22 of the consultation log in docs/notes; the readings are K1-K7 of
docs/notes/v55_spec.md and readings 1-4 of docs/notes/v58_spec.md, unchanged).  Run from the repository root:

    python -m calib.recall.summarize_v512 [--dir figs/recall/s12/v5.12] [--out FOLDER, default --dir]       # the study
    python -m calib.recall.summarize_v512 --dir <runs> --seeds 1190 1191 1192 --ids 950 --panels <development csv>
        [--particles 64]                                                         (a development set, marked as such)

The study reads only the delivered panels data/plantsim_v512/panels.csv, verified against their frozen manifest
(calib/recall/panels_v512.py), and only with the frozen code (panels_v512.frozen_check: the manifest's tag recall-v5.12-frozen
and commit, code and emulator artifacts equal to the tag's); a development set never the study's seeds 1090-1092 or split ids 500-529, only development
panels, and its --dir and --out never the study folder figs/recall/s12/v5.12 or data/plantsim_v512 or inside them (real paths
without case, and by identity: inside).  Input: the JSONs of figs/recall/logs/s12_v512_run.sh, <arm>_s<seed>_k<K, three digits>_<version>.json:
  arms      R4 R20 (plant1-replay, 4 / 20 rows, real responses), P4 P20 (plant1, the monotone stream, 4 / 20 rows, real),
            E4 E20 (plant1-replay, SYNTHETIC RESPONSE: the emulator-response controls), --row_split v512 (the panel of the seed;
            dim_real.make_panel_stream: v5.5's chunks, P20 all 180 screened rows of a level in 9 batches);
  panels    stream seeds 1090-1092, one panel each; split ids K = 500 + 10 (seed - 1090) + j, j = 0..9 (calibration block
            j = K mod 10: 20 rotating labelled rows per upper level, 180 screened rows per level);
  versions  V0 (no correction), V15 V20 V25 V30 Vall of --emu_corr with --emu_corr_form v57 (v5.7's estimator);
  rules     one configuration, v5.8's: --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02
            mix:log:0 sgate:8 pmix:1, settings of v5.3 (s2 floor, --cov none, scaled mean curves, M = M_query = 1024, horizon
            6, --sources flat, --calib).
6 arms x 3 panels x 10 splits x 6 versions = 1,080 runs (njobs), the specification's count.  Retrieval (fixed or veto) is
not a run of its own: both are read from the same run (common random numbers), so the 2 x 2 of correction (off = V0, on = the
assembled versions) and retrieval needs no more runs.
Validation (stops, naming the run, at the first problem):
  settings     the run of its name: stream, rows per batch, response, row split v512, split id, seed, label, rules, the
               calibration record (original, flat, sgate:8), lambda_0, particles, horizon, variant, sources, the settings block
               of the W = 0.25 tuned file, real_info with emu_corr and v512 and without v55 or the intercept, the prior box
               [1, 30] min (prior_min) and both noise settings 0.10 (sigma of the mean curve, sigma_floor of s_t^2);
  contents     summarize_v58.contents_plant with this stream's design (labels from the replay order, the v5.12 chunks);
  identities   summarize_v58.identities, calib_identity and errors_plant (firing, history masses, lam, mixture estimates,
               errors = |estimate - theta*|, saved means on the minutes line);
  coverage     every coverage flag (original, flat, sgate:8 at the queries; the entrance laws; the no-history queries,
               truth = the first segment's level) against its saved 95% interval and the truth, checked where the truth is
               more than 1e-6 (the six-decimal rounding of the quantiles) inside or outside the interval;
  layout       real_info v512: the panel (file sha256, kind, panel id, seed) of the panels read here, the block K mod 10,
               the chunks, per level the calibration ids and the screening ids in screening order, the row ids of the batches,
               recomputed from the specification (geometry, stream_rows: default_rng([56, s, l]) of the level's 200 ids, block
               j, default_rng([53, K, l]) of the sorted screening ids); no calibration row and no row twice in a batch;
  correction   version, form v57, shape, levels, response, block, panel, panels sha256, rng (emu), rows = the calibration ids
               of the version's levels, N, and a, b, tau, S, per level n, s, h recomputed (summarize_v57.estimate on the
               panel's residuals dim_real.panel_residuals; TOL);
  versions     summarize_v55.versions (where the correction cannot act the six versions agree; a = 0 is V0 number for number;
               a != 0 changes flat's errors), a equal between the arms of the same responses (real, emu), no stream twice.
Per run and version the veto is composed from that version's own records (summarize_v58.read_plant: original's value where it
fires and lam of mix:log:0 > 1/3, else flat's): its evidence is recomputed under each correction.
Assembly (summarize_v55): corrected (primary) = V15, V20, V25, V30 at their held-out level and Vall at 5 and 10 min; baseline =
V0; secondary = Vall at every level (descriptive).  The veto's choices, lam, firing and history weights are assembled with the
errors (the same version per level).  Cells: flat; (0.45, 0.02) = wflat:0.02 (the W 0.02 reference); fixed = (0.45, 0.25) =
original (fixed retrieval eps 0.45, W 0.25); veto (the primary); mix:log:0, sgate:8, pmix:1 descriptive.
Decision (all must pass; limits and tolerance TOL = 1e-9 of the specifications, nan fails):
  K1-K7        summarize_v55.kread of the veto, corrected against uncorrected (primary assembly against V0), with v5.5's arm
               names B3 = R20, B4 = E20, B5 = R4, B6 = E4, B7 = P4 (the names in the tables say both); fixed and flat beside
               (no role); the secondary assembly beside (no role); no "ask" branch (the data are these).
  readings 1-4 summarize_v58's, on the corrected (primary) assembly: 1 first ratio of the veto <= 1.02 in R4 R20 P4 P20 (P20
               the cross-fitted monotone stream); 2 gain >= (2/3) max(0, gain of (0.45, 0.02)) in R4 R20; 3 mean first ratio over
               R4 and P4 <= that of fixed - 0.01 and lower in at least two panels; 4 coverage (theta* < 30, n <= 6) >= fixed's -
               0.02 in R4 R20.  The same on the baseline beside (no role).
  K2 precision v5.7's flag (summarize_v57.BORDER): where |K2's value - limit| <= 7.5e-7 the six-decimal PITs do not decide
               K2: "K2 borderline: recompute at full precision", with the verdict K2 the other way (primary and secondary).
  Pass: the correction with the veto is confirmed on the three panels (limited replication: unanimous improvement gives at
  best an exact sign-flip p = 0.25; the ten splits add precision within a panel only).  A development set has its own
  wording (PASS_DEV, FAIL_DEV, CLAIM_DEV: code validation, no confirmation, no claim) and states its own panels and splits.
Boundary (prior box [1, 30] kept): every level counts in the operational MAE (K3-K7, readings 1-3); calibration (K1, K2, K4,
reading 4) on theta* < 30, i.e. 5-25 min, with levelwise reporting; a broad first-visit protection claim needs, besides the pass,
reading 3 without 30 min (summarize_v58.reading3_levels: every first MAE over theta* < 30; margin >= 0.01 and the veto's lower in
at least two panels).
Reported beside, without a role:
  interaction  per arm and visit (early MAE, n <= 3): per run (cor veto - cor fixed) - (base veto - base fixed), paired over the
               runs, seed (panel) means, mean over the panels, 95 % t interval, sign-flip p; with the four cell means.
  excess       absolute first-visit excess MAE_first(cell) - MAE_first(flat) (minutes) of (0.45, 0.02), fixed, veto, baseline and
               corrected, with the first ratio beside, and its paired change (corrected - baseline).
  levelwise    per level 5-25 min: coverage of the 95 % interval, mean PIT, PIT tails, width, sd of the posteriors (n <= 6, both
               visits) of flat, fixed and veto, baseline / corrected, the paired coverage change of the veto, and the mean over
               5-25 of |level mean PIT - 0.5|.
  correction   b, tau, a per run and version (real and synthetic responses; summarize_v57.est_table).
  v5.8 tables  summarize_v58.measures of the corrected and of the baseline assembly (cells, paired differences, NTR, firing,
               veto counts by n and level, lost / avoided, history weights, calibration).
Prints and writes <out>/tables.md; <out>/summary.json has every number.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np

from . import borrow_rules as BR
from . import dim_real as R
from . import dim_screen as D
from . import panels_v512 as PV
from . import summarize_v53 as Z
from . import summarize_v54 as S4
from . import summarize_v55 as S5
from . import summarize_v56 as S6
from . import summarize_v57 as S57
from . import summarize_v58 as S58
from .dim_real import replay_order
from .summarize_v52 import agg, dcell, f4, table, untie

VERSION = "v5.12 summary"
DIR = "figs/recall/s12/v5.12"
ARMS = S6.ARMS                                   # R4 R20 P4 P20 (real), E4 E20 (emu): (stream, rows per batch, response)
CHUNKS = {a: [tuple(c) for c in R.V512_CHUNKS[(p, b)]] for a, (p, b, _) in ARMS.items()}
K_ARMS = {"B3": "R20", "B4": "E20", "B5": "R4", "B6": "E4", "B7": "P4"}      # v5.5's arm names in K1-K7
VERSIONS, FIT, PLAN, LEVELS, UPPER, SCOPES = S5.VERSIONS, S5.FIT, S5.PLAN, S5.LEVELS, S5.UPPER, S5.SCOPES
SEEDS, K0, SPLITS = PV.STUDY_SEEDS, PV.STUDY_K0, PV.SPLITS
RULES, CALIB, TUNED, CFG = S58.RULES, S58.CALIB, S58.TUNED, S58.CFG
CELLS, CAL_CELLS = S58.CELLS, S58.CAL_CELLS
VETO, REF, ORIGINAL = S58.VETO, S58.REF, S58.ORIGINAL
FIXED = REF                                      # fixed retrieval: eps 0.45, W 0.25 (original of the W = 0.25 tuned file)
KCELLS = ("flat", ORIGINAL, FIXED, VETO)          # the cells of the K measures
KBESIDE = (FIXED, "flat")
EXCESS_CELLS = (ORIGINAL, FIXED, VETO)
LCAL_CELLS = ("flat", FIXED, VETO)
CAL_LEVELS = (5, 10, 15, 20, 25)
VIS = S6.VIS
M_RUN = 1024
FORM, SHAPE = "v57", R.CORR_SHAPE_V57
TOL = Z.TOL
LIMITS = dict(K=S5.LIMITS, readings=S58.LIMITS)
V = Z.V
PASS = ("pass: the correction (v5.7's estimator) with the veto is confirmed on the three fresh panels (limited replication: "
        "unanimous improvement gives at best an exact sign-flip p = 0.25)")
FAIL = "fail: the joint candidate (correction with the veto) is not confirmed"
PASS_DEV = ("development check: every decision condition holds on these development panels (code validation only: no "
            "confirmation, no expectation for the study)")
FAIL_DEV = ("development check: a decision condition fails on these development panels (code validation only: no "
            "expectation for the study)")
CLAIM_DEV = "development panels: no claim is read from them (reading 3 without 30 min: {})"
PRIOR, NOISE = [1.0, 30.0], (0.10, 0.10)          # prior box [1, 30] min; sigma of the mean curve and the floor of s_t^2
COV_TOL = 1e-6                                    # saved quantiles have six decimals: a coverage flag is ambiguous within it
BROAD = "broad first-visit protection may be claimed (reading 3 also holds without 30 min)"
NARROW = "no broad first-visit protection claim (reading 3 without 30 min does not hold, or the decision fails)"
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v512: {msg}")


def precheck() -> None:
    """What the launcher checks before it starts anything: summarize_v58.precheck (the W = 0.25 tuned file, the calibration
    record, lambda_0 = 1/2, the rules), dim_real's v5.12 rows (V512_CHUNKS for every arm, the v57 form) and the study constants."""
    S58.precheck()
    if R.V512 != "v512" or any((p, b) not in R.V512_CHUNKS for p, b, _ in ARMS.values()) or "v57" not in R.CORR_FORMS:
        _fail("calib/recall/dim_real.py does not know --row_split v512 for every arm, or the v57 form")
    if (SEEDS, K0, SPLITS) != ((1090, 1091, 1092), 500, 10) or njobs() != 1080:
        _fail("the study's seeds, split ids or job count are not those of the specification")


# ------------------------------------------------------------------------------------------------------------ the runs
def split_ids(seed: int, ids=None) -> list:
    """The split ids of a stream seed: the study's K = 500 + 10 (seed - 1090) + j, j = 0..9; ids: a development set."""
    return list(ids) if ids is not None else PV.study_ids(seed)


def runs(seeds: Sequence[int] = SEEDS, ids=None) -> Dict[tuple, str]:
    """{(arm, seed, K, version): file name without .json}."""
    return {(a, s, k, v): f"{a}_s{s}_k{k:03d}_{v}" for a in ARMS for s in seeds for k in split_ids(s, ids) for v in VERSIONS}


def njobs(seeds: Sequence[int] = SEEDS, ids=None) -> int:
    """The number of runs: arms x panels (seeds) x splits x versions (the study: 6 x 3 x 10 x 6 = 1,080)."""
    return len(ARMS) * sum(len(split_ids(s, ids)) for s in seeds) * len(VERSIONS)


# ------------------------------------------------------------------------------------------------------------ the specification
def geometry(seed: int, K: int) -> dict:
    """{level (minutes): (calibration ids sorted, screening ids in screening order)} of a panel from the specification alone:
    the level's 200 ids permuted by default_rng([56, s, l]); upper levels: block j = K mod 10 (20 rows) calibration, the other
    180 screened; 5 and 10 min: the first 180 screened; screening order default_rng([53, K, l]) of the sorted screening ids."""
    j, out = int(K) % 10, {}
    for l, lv in enumerate(LEVELS):
        perm = np.random.default_rng([56, int(seed), l]).permutation(np.arange(200 * l, 200 * l + 200))
        if lv in UPPER:
            cal = sorted(int(r) for r in perm[20 * j:20 * j + 20])
            scr = [int(r) for i, r in enumerate(perm) if not 20 * j <= i < 20 * j + 20]
        else:
            cal, scr = [], [int(r) for r in perm[:180]]
        out[lv] = (cal, [int(r) for r in np.random.default_rng([53, int(K), l]).permutation(np.array(sorted(scr)))])
    return out


def plan(arm: str, seed: int) -> list:
    """[(level index, chunk)] of an arm's segments: the replay order of the seed, or the levels in order (plant1)."""
    return ([(l, 0) for l in range(len(LEVELS))] if ARMS[arm][0] == "plant1"
            else replay_order(seed, len(LEVELS), len(CHUNKS[arm])))


def stream_rows(arm: str, seed: int, K: int, geo=None) -> list:
    """The row ids of the arm's batches in stream order (the chunks of the screening order)."""
    geo = geometry(seed, K) if geo is None else geo
    return [r for l, c in plan(arm, seed) for r in geo[LEVELS[l]][1][CHUNKS[arm][c][0]:CHUNKS[arm][c][0] + CHUNKS[arm][c][1]]]


def design(arm: str, seed: int) -> SimpleNamespace:
    """The stream's labels, queries (segment, n, visit: n = 1..6 in every segment after the first) and entrance laws (segment,
    level, position: m batches left in the segment, the last segment apart), from the chunks (summarize_v55.design's rule)."""
    b = ARMS[arm][1]
    pl = [(l, CHUNKS[arm][c][1] // b) for l, c in plan(arm, seed)]
    lab = [l for l, _ in pl]
    return SimpleNamespace(labels=lab, queries=[(g, n, "rev" if r in lab[:g] else "first") for g, (r, L) in enumerate(pl) if g
                                                for n in range(1, min(Z.HORIZON, L) + 1)],
                           laws=[(g, r, i) for g, (r, L) in enumerate(pl[:-1]) for i in range(L - Z.SETTINGS["m"] + 1)],
                           T=sum(L for _, L in pl))


# ------------------------------------------------------------------------------------------------------------ validation
def check(rec: dict, arm: str, seed: int, K: int, version: str, M: int = M_RUN) -> list:
    """How a record's description differs from the run (arm, seed, K, version) of the specification."""
    p, b, resp = ARMS[arm]
    i, bo = rec.get("real_info", {}), rec.get("borrow", {})
    got = dict(stream=rec.get("case"), seed=rec.get("seed"), split=i.get("row_split"), K=i.get("split_id"),
               response=i.get("response"), synthetic=i.get("synthetic_response"), label=rec.get("label"),
               version=(rec.get("version"), bo.get("version")), rules=bo.get("rules"),
               calib=sorted(bo.get("calib", {}).get("res", {}).get(V, {})), lam0=bo.get("lam0"), horizon=rec.get("horizon"),
               M=(rec.get("M"), rec.get("M_query")), n_eval=(rec.get("eval"), rec.get("n_eval")), kappa=rec.get("kappa"),
               mc_scale=(rec.get("mc_scale") or {}).get("mode"), sources=rec.get("sources"), dsim=bo.get("dsim"),
               variants=[[v.get(k) for k in ("name", "s2", "cov", "kappa")] for v in rec.get("variants", [])],
               settings=rec.get("settings"), extra=sorted(k for k in ("emu_intercept", "emu_corr", "v55", "v512") if k in i),
               emu_corr=((i.get("emu_corr") or {}).get("version"), (i.get("emu_corr") or {}).get("form")),
               prior=i.get("prior_min"), noise=(i.get("sigma"), i.get("sigma_floor")))
    want = dict(stream=dict(problem=p, batch=b), seed=seed, split="v512", K=K, response=resp, synthetic=resp == "emu",
                label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20), version=("v4.4 dim screen", "v5.2 borrow"),
                rules=list(RULES), calib=sorted(CALIB), lam0=BR.LAM0, horizon=S6.HORIZON, M=(M, M), n_eval=("sobol", 64),
                kappa=4.0, mc_scale="auto", sources=["flat"], dsim=S6.BASE["eps"], variants=[[V, "floor", "none", 4.0]],
                settings=S6.settings_of(CFG), extra=["emu_corr", "v512"], emu_corr=(version, FORM), prior=PRIOR, noise=NOISE)
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def coverage(rec: dict) -> list:
    """What is wrong with the coverage flags of the saved posteriors: each against its saved 95% interval and the truth (the
    queries' theta for every calibration rule; the entrance laws' theta; the no-history queries: the first segment's level).
    The quantiles are saved with six decimals, so a flag is only checked where the truth is more than COV_TOL = 1e-6 inside
    or outside the interval."""
    c, lab = rec["borrow"]["calib"], rec["real_info"]["labels"]
    nh = c["no_hist"][V]
    sets = [(f"{r} (queries)", x, c["theta"]) for r, x in c["res"][V].items()]
    sets += [("entrance laws", c["entrance"][V], c["laws"]["theta"]),
             ("no-history queries", nh, [float(LEVELS[int(lab[0])])] * len(nh["cov"]))]
    bad = []
    for name, x, th in sets:
        lo, hi, cv, t = (np.asarray(v, float) for v in (x["q025"], x["q975"], x["cov"], th))
        if not len(lo) == len(hi) == len(cv) == len(t):
            bad.append(f"{name}: coverage flags, intervals and truths of different lengths")
            continue
        inside = (t > lo + COV_TOL) & (t < hi - COV_TOL)
        outside = (t < lo - COV_TOL) | (t > hi + COV_TOL)
        n = int(((inside & (cv != 1)) | (outside & (cv != 0)) | ~np.isin(cv, (0.0, 1.0))).sum())
        if n:
            bad.append(f"{name}: {n} coverage flags not those of the saved 95% interval and the truth")
    return bad


def layout(rec: dict, arm: str, seed: int, K: int, geo: dict, P: SimpleNamespace) -> list:
    """What is wrong with a record's panel and rows (real_info v512) against the panels read here and the specification."""
    v = rec.get("real_info", {}).get("v512")
    if not isinstance(v, dict):
        return ["no rows of v5.12 (real_info v512)"]
    pw = dict(sha256=P.key, kind=P.kind, panel_id=P.panel(seed), seed=int(seed))
    pg = v.get("panels") or {}
    bad = [f"panel {k} {pg.get(k)} (expected {w})" for k, w in pw.items() if pg.get(k) != w]
    bad += [f"{k} {v.get(k)} (expected {w})" for k, w in (("cal_block", int(K) % 10), ("chunks", [list(c) for c in CHUNKS[arm]]))
            if v.get(k) != w]
    lv = v.get("levels") or {}
    for L in LEVELS:
        x = lv.get(str(L)) or {}
        if x.get("cal") != geo[L][0]:
            bad.append(f"calibration ids of {L} min not those of the specification")
        if x.get("screen") != geo[L][1]:
            bad.append(f"screening ids of {L} min not those of the specification (or not in its order)")
    rows = v.get("rows")
    if rows != stream_rows(arm, seed, K, geo):
        bad.append("row ids of the batches not those of the specification")
    cal = {r for L in UPPER for r in geo[L][0]}
    if isinstance(rows, list) and (cal & set(rows) or len(set(rows)) != len(rows)):
        bad.append("a calibration row or a row twice among the screened rows")
    return bad


def correction(rec: dict, arm: str, seed: int, K: int, version: str, geo: dict, P: SimpleNamespace) -> list:
    """What is wrong with a record's correction (real_info emu_corr): its description, rows, and a, b, tau, S and the per-level
    numbers recomputed from the panel's residuals (summarize_v57.estimate; TOL)."""
    e = rec.get("real_info", {}).get("emu_corr")
    if not isinstance(e, dict):
        return ["no emulator correction (real_info emu_corr)"]
    resp, want_rows = ARMS[arm][2], sorted(r for L in FIT[version] for r in geo[L][0])
    bad = [f"{k} {e.get(k)} (expected {w})" for k, w in (
        ("version", version), ("form", FORM), ("shape", SHAPE), ("levels", list(FIT[version])), ("response", resp),
        ("cal_block", int(K) % 10), ("N", len(want_rows)), ("panel", P.panel(seed)), ("panels_sha256", P.key)) if e.get(k) != w]
    if resp == "emu" and e.get("rng") != [54, int(K)]:
        bad.append(f"rng {e.get('rng')} (expected [54, {int(K)}])")
    if e.get("rows") != want_rows:
        bad.append(f"correction rows not the calibration ids of {', '.join(map(str, FIT[version])) or 'no level'}")
        return bad
    x = S57.estimate(want_rows, resp, K, res=R.panel_residuals(P, seed, resp, K))
    bad += [f"{k} {e.get(k)} (recomputed {x[k]})" for k in ("a", "b", "tau", "S") if not S57._near(e.get(k), x[k])]
    pl = e.get("per_level")
    if not isinstance(pl, dict) or list(pl) != list(x["per_level"]):
        bad.append(f"per_level levels {list(pl) if isinstance(pl, dict) else pl} (expected {list(x['per_level'])})")
    else:
        bad += [f"per_level {L} {k} {pl[L].get(k) if isinstance(pl[L], dict) else None} (recomputed {u[k]})"
                for L, u in x["per_level"].items() for k in ("n", "s", "h")
                if not isinstance(pl[L], dict) or (pl[L].get(k) != u[k] if k == "n" else not S57._near(pl[L].get(k), u[k]))]
    used = set((rec.get("real_info", {}).get("v512") or {}).get("rows") or [])
    if used & set(want_rows):
        bad.append("a correction row is screened")
    return bad


def read(rec: dict) -> SimpleNamespace:
    """summarize_v58.read_plant (the cells with the veto composed from this record), the posteriors' bias (law mean - theta*),
    the entrance laws (summarize_v53.read's), and the correction's a, b, tau (none: nan)."""
    q = S58.read_plant(rec)
    c = rec["borrow"]["calib"]
    th = np.array(c["theta"], float)
    for x in q.cal.values():
        x["bias"] = x["mean"] - th
    e, L = {k: np.array(x, float) for k, x in c["entrance"][V].items()}, c["laws"]
    lab = np.array(LEVELS)[np.array(rec["real_info"]["labels"], int)]
    q.ent = dict(lev=lab[np.array(L["seg"], int)], pos=np.array(L["pos"], int), cov=e["cov"], pit=e["pit"], sd=e["sd"],
                 bias=e["mean"] - np.array(L["theta"], float))
    ec = rec["real_info"]["emu_corr"]
    q.a = float(ec["a"])
    q.b, q.tau = (NAN if ec[k] is None else float(ec[k]) for k in ("b", "tau"))
    return q


def load(d: str, P: SimpleNamespace, seeds: Sequence[int] = SEEDS, ids=None, M: int = M_RUN) -> Dict[str, Dict[tuple, dict]]:
    """{arm: {(seed, K): {version: read(record)}}} of all runs, checked against the panels P (module text)."""
    want = runs(seeds, ids)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out, seen, avals = {a: {} for a in ARMS}, {}, {}
    for s in seeds:
        for k in split_ids(s, ids):
            geo = geometry(s, k)
            for a in ARMS:
                w, recs = design(a, s), {}
                for v in VERSIONS:
                    n = want[a, s, k, v]
                    try:
                        rec = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
                    except ValueError as e:
                        _fail(f"{n}.json is not readable JSON: {e}")
                    bad = check(rec, a, s, k, v, M) or S58.contents_plant(rec, a, s, w)
                    if not bad:
                        bad = (S58.identities(*S58._plant_arrays(rec)) or S58.calib_identity(rec) or coverage(rec) or S58.errors_plant(rec)
                               or layout(rec, a, s, k, geo, P) or correction(rec, a, s, k, v, geo, P))
                    if bad:
                        _fail(f"{n}.json is not that run: " + "; ".join(bad))
                    recs[v] = rec
                bad = S5.versions(recs)
                if bad:
                    _fail(f"{a}_s{s}_k{k:03d}: " + "; ".join(bad))
                out[a][s, k] = q = {v: read(r) for v, r in recs.items()}
                for v in VERSIONS:
                    o = seen.setdefault((a, v, q[v].err["flat"].tobytes()), want[a, s, k, v])
                    if o != want[a, s, k, v]:
                        _fail(f"{o} and {want[a, s, k, v]} are the same stream")
                    x = avals.setdefault((ARMS[a][2], s, k, v), (a, q[v].a))
                    if abs(x[1] - q[v].a) > TOL:
                        _fail(f"{a}_s{s}_k{k:03d}_{v}: a {q[v].a} but {x[0]} (the same responses) has {x[1]}")
    return out


# ------------------------------------------------------------------------------------------------------------ assembly
def assemble(Q: Dict[str, SimpleNamespace], which: str) -> SimpleNamespace:
    """summarize_v55.assemble (errors, posteriors, entrance laws, a per level), with the veto's choices, lam, sgate:8's lambda,
    the firing of every cell and the history score taken from the same version as the errors."""
    x = S5.assemble(Q, which)
    pl, base = PLAN[which], Q["V0"]

    def pick(get, dtype):
        out = np.zeros(len(base.lev), dtype)
        for L in LEVELS:
            m = base.lev == L
            out[m] = get(Q[pl[L]])[m]
        return out
    x.fired = {c: pick(lambda q, c=c: q.fired[c], bool) for c in base.fired}
    x.lam = {r: pick(lambda q, r=r: q.lam[r], float) for r in base.lam}
    x.sgate, x.h = pick(lambda q: q.sgate, float), pick(lambda q: q.h, float)
    x.H, x.borrow = pick(lambda q: q.H, bool), pick(lambda q: q.borrow, bool)
    x.seg = base.seg
    return x


def assembled(X: dict) -> Dict[str, Dict[str, Dict[tuple, SimpleNamespace]]]:
    """{primary, secondary, baseline: {arm: {(seed, K): assembled run}}}."""
    return {w: {a: {k: assemble(Q, w) for k, Q in X[a].items()} for a in X} for w in PLAN}


# ------------------------------------------------------------------------------------------------------------ the decision
def kmeasures(X: dict, Y: dict) -> dict:
    """summarize_v55.measures (P[arm][cell][scope][measure], cor = X, base = Y) over the cells KCELLS, calibration where the cell
    has a saved posterior (CAL_CELLS), and the entrance laws."""
    P = {}
    for a in X:
        P[a] = {}
        for r in KCELLS:
            P[a][r] = {}
            for s in SCOPES:
                e = {m: S5.cell(X[a], Y[a], lambda q, m=m: S4.value(q, r, s, m)) for m in S4.ERRS}
                if r != "flat":
                    e["gain"] = S5.cell(X[a], Y[a], lambda q: S4.value(q, r, s, "gain"))
                    (rc, sc), (rb, sb) = S4.ratio(X[a], r, s), S4.ratio(Y[a], r, s)
                    e["ratio"] = dict(cor=rc, base=rb, d=rc - rb, seeds_cor=sc, seeds_base=sb)
                if r in CAL_CELLS:
                    e.update({m: S5.cell(X[a], Y[a], lambda q, m=m: S4.value(q, r, s, m)) for m in S4.CAL})
                P[a][r][str(s)] = e
        P[a]["entrance"] = {str(s): {m: S5.cell(X[a], Y[a], lambda q, m=m, s=s: S4.value(q, "entrance", s, m)) for m in S4.CAL}
                            for s in SCOPES}
    return P


def _rename(K: dict) -> dict:
    """K1-K7 with the v5.12 arm names beside v5.5's in every condition's name (B3 -> R20 (B3), ...)."""
    for x in K.values():
        for c in x["conditions"]:
            c["name"] = re.sub(r"\bB([3-7])\b", lambda m: f"{K_ARMS[m.group(0)]} ({m.group(0)})", c["name"])
    return K


def kreadings(P: dict) -> dict:
    """K1-K7 of the veto (summarize_v55.kread on the arms named as v5.5's), met = all; fixed and flat beside (no role)."""
    PK = {b: P[a] for b, a in K_ARMS.items()}
    K = _rename(S5.kread(PK, VETO))
    return dict(rule=VETO, K=K, met=all(x["met"] for x in K.values()), failed=[k for k, x in K.items() if not x["met"]],
                beside={r: _rename(S5.kread(PK, r)) for r in KBESIDE})


def vreadings(MP: dict) -> dict:
    """summarize_v58's readings 1-4 of the veto on the measures MP[arm] (summarize_v58.measures), met = all."""
    c = (S58.first_ratio_cond(MP, "1", S58.REAL) + S58.gain_cond(MP, "2", S58.REPLAY) + S58.reading3(MP)
         + S58.reading4({k: MP[k]["calib"] for k in S58.REPLAY}))
    return dict(conditions=c, met=all(x["met"] for x in c),
                failed=list(dict.fromkeys(f"{x['reading']} {x['setting']}" for x in c if not x["met"])))


def interior3(XP: Dict[str, Dict[tuple, SimpleNamespace]]) -> dict:
    """Reading 3 without 30 min (summarize_v58.reading3_levels' without_30): the mean over R4 and P4 of the first ratio over
    theta* < 30 of the veto <= that of fixed - 0.01 and the veto's lower in at least two panels; met = both."""
    L3 = S58.reading3_levels({k: XP[k] for k in S58.FOUR})
    w, L = L3["without_30"], S58.LIMITS
    c = [S6.cond("3 (theta* < 30)", "R4 + P4", "mean first ratio of the veto over theta* < 30 against that of (0.45, 0.25) - "
                 "0.01", w["mean"][VETO], "<=", w["mean"][REF] - L["margin"]),
         S6.cond("3 (theta* < 30)", "R4 + P4", "panels where that mean first ratio of the veto is lower than (0.45, 0.25)'s",
                 w["lower"], ">=", L["seeds"])]
    return dict(conditions=c, met=all(x["met"] for x in c), levels=L3)


def decide(KR: dict, VR: dict, I3: dict, dev: bool = False) -> dict:
    """Pass iff K1-K7 and readings 1-4 all hold; the broad first-visit claim needs the pass and reading 3 without 30 min.
    dev: a development set (its own wording: no confirmation, no claim)."""
    ok = KR["met"] and VR["met"]
    if dev:
        return dict(verdict=PASS_DEV if ok else FAIL_DEV, passed=ok, failed=KR["failed"] + VR["failed"], broad=False,
                    broad_statement=CLAIM_DEV.format("holds" if I3["met"] else "does not hold"), development=True)
    return dict(verdict=PASS if ok else FAIL, passed=ok, failed=KR["failed"] + VR["failed"], broad=ok and I3["met"],
                broad_statement=BROAD if ok and I3["met"] else NARROW)


def k2_precision(KR: dict, VR: dict, I3: dict, dev: bool = False) -> dict:
    """v5.7's K2 flag (summarize_v57.k2_precision's rule): the recorded PITs have six decimals, so where |value - limit| <=
    BORDER = 7.5e-7 (with TOL) the recorded numbers do not decide K2 ("K2 borderline: recompute at full precision"); with the
    verdict K2 the other way beside (the verdict itself unchanged)."""
    c = KR["K"]["K2"]["conditions"][0]
    margin = c["value"] - c["limit"]
    near = Z.le(abs(margin), S57.BORDER)
    K = {k: dict(x, met=x["met"] != (k == "K2")) for k, x in KR["K"].items()}
    other = dict(KR, K=K, met=all(x["met"] for x in K.values()), failed=[k for k, x in K.items() if not x["met"]])
    return dict(value=c["value"], limit=c["limit"], margin=margin, border=S57.BORDER, borderline=near,
                flag=S57.FLAG_K2 if near else None, verdict_if_flipped=decide(other, VR, I3, dev)["verdict"])


# ------------------------------------------------------------------------------------------------------------ beside
def interaction(W: dict) -> dict:
    """{arm: {visit: cells base / cor of fixed and veto, interaction (agg)}} (module text)."""
    out = {}
    for a in W["primary"]:
        cor, base = W["primary"][a], W["baseline"][a]
        out[a] = {}
        for vis in VIS:
            m = lambda q, c: S6.run_mae(q, c, vis)
            cells = {f"{w} {c}": S6.over(S6.per_seed({k: m(q, c) for k, q in X.items()}))
                     for w, X in (("base", base), ("cor", cor)) for c in (FIXED, VETO)}
            d = {k: float(untie((m(cor[k], VETO) - m(cor[k], FIXED)) - (m(base[k], VETO) - m(base[k], FIXED)))) for k in cor}
            out[a][vis] = dict(cells=cells, interaction=agg(S6.per_seed(d)))
    return out


def excess(W: dict) -> dict:
    """{arm: {cell: {base, cor: dict(excess, seeds, ratio, first, flat), change: agg}}}: the early first-visit excess
    MAE_first(cell) - MAE_first(flat) in minutes (seed means of split means, then over the seeds), its first ratio, and the paired
    change corrected - baseline of the per-run excess."""
    out = {}
    for a in W["primary"]:
        out[a] = {}
        for c in EXCESS_CELLS:
            x = {}
            for w, which in (("base", "baseline"), ("cor", "primary")):
                m = S6.measure(W[which][a], c)["first"]
                x[w] = dict(excess=m["mae"] - m["flat"], seeds={s: m["seeds"][s] - m["flat_seeds"][s] for s in m["seeds"]},
                            ratio=m["ratio"], first=m["mae"], flat=m["flat"])
            e = lambda q: S6.run_mae(q, c, "first") - S6.run_mae(q, "flat", "first")
            d = {k: float(untie(e(q) - e(W["baseline"][a][k]))) for k, q in W["primary"][a].items()}
            out[a][c] = dict(x, change=agg(S6.per_seed(d)))
    return out


def level_cal(X: Dict[tuple, SimpleNamespace], cell: str, L: int) -> dict:
    """Coverage, mean PIT, PIT tails, width and sd of a cell's posteriors (n <= 6, both visits) at level L: per run, seed
    means, over the seeds (summarize_v56.calibration's aggregation); n = the posteriors counted; seeds = coverage per seed."""
    v = {w: {} for w in ("cov", "pit", "pit_lo", "pit_hi", "width", "sd")}
    n = 0
    for k, q in X.items():
        m, c = q.lev == L, q.cal[cell]
        n += int(m.sum())
        for w, x in (("cov", c["cov"]), ("pit", c["pit"]), ("pit_lo", c["pit"] < 0.025), ("pit_hi", c["pit"] > 0.975),
                     ("width", c["q975"] - c["q025"]), ("sd", c["sd"])):
            v[w][k] = S6._mean(np.asarray(x, float)[m])
    return dict({w: S6.over(S6.per_seed(x)) for w, x in v.items()}, n=n, cov_runs=v["cov"])


def levelwise(W: dict) -> dict:
    """{arm: {cell: {levels: {L: {base, cor, d_cov (agg)}}, cancel: {base, cor}}}} for L in 5-25 min (module text)."""
    out = {}
    for a in W["primary"]:
        out[a] = {}
        for c in LCAL_CELLS:
            lv = {}
            for L in CAL_LEVELS:
                b, r = level_cal(W["baseline"][a], c, L), level_cal(W["primary"][a], c, L)
                d = {k: float(untie(r["cov_runs"][k] - b["cov_runs"][k])) for k in r["cov_runs"]}
                lv[str(L)] = dict(base={k: u for k, u in b.items() if k != "cov_runs"},
                                  cor={k: u for k, u in r.items() if k != "cov_runs"}, d_cov=agg(S6.per_seed(d)))
            cancel = {w: S6._mean([abs(lv[str(L)][w]["pit"] - 0.5) for L in CAL_LEVELS if math.isfinite(lv[str(L)][w]["pit"])])
                      for w in ("base", "cor")}
            out[a][c] = dict(levels=lv, cancel=cancel)
    return out


def summarize(X: dict, dev: bool = False) -> dict:
    """Every number of the runs X (module text); dev: a development set."""
    W = assembled(X)
    P, P2 = kmeasures(W["primary"], W["baseline"]), kmeasures(W["secondary"], W["baseline"])
    KR, K2 = kreadings(P), kreadings(P2)
    MP = {k: S58.measures(W["primary"][k], True) for k in ARMS}
    MB = {k: S58.measures(W["baseline"][k], True) for k in ARMS}
    VR, VB = vreadings(MP), vreadings(MB)
    I3, I3B = interior3(W["primary"]), interior3(W["baseline"])
    DC = decide(KR, VR, I3, dev)
    DC["k2_precision"] = k2_precision(KR, VR, I3, dev)
    DC["k2_precision_secondary"] = k2_precision(K2, VR, I3, dev)
    DC["flags"] = [f"{S57.FLAG_K2} ({w} assembly)" for w, x in (("primary", DC["k2_precision"]),
                                                                  ("secondary", DC["k2_precision_secondary"])) if x["borderline"]]
    E = S57.est_table({"B3": X["R20"], "B4": X["E20"]})
    return dict(decision=DC, K=KR, readings=VR, interior3=I3, secondary=dict(K=K2), baseline=dict(readings=VB, interior3=I3B),
                kmeasures=P, plantsim=MP, plantsim_baseline=MB, interaction=interaction(W), excess=excess(W),
                levelwise=levelwise(W), estimates=E)


# ------------------------------------------------------------------------------------------------------------ output
yn = {True: "yes", False: "no"}
sg = S6.sg


def title(a: str) -> str:
    p, b, r = ARMS[a]
    kb = {v: k for k, v in K_ARMS.items()}.get(a)
    return (f"{a}{f' ({kb})' if kb else ''}: {p}{' [SEMI-SYNTHETIC]' * (p != 'plant1')}, {b} rows per batch, v5.12 panel rows, "
            + ("SYNTHETIC RESPONSE (control)" if r == "emu" else "real responses"))


def cond_rows(cs: list) -> list:
    num = lambda c, x: f"{x:.0f}" if "seeds" in c["what"] or "panels" in c["what"] else f4(x)
    return [[c["reading"], c["setting"], c["what"], num(c, c["value"]), f"{c['op']} {num(c, c['limit'])}", yn[c["met"]]] for c in cs]


def tables(S: dict, dev: str, nruns: int, seeds: Sequence[int], P: SimpleNamespace) -> str:
    DC, KR = S["decision"], S["K"]
    npan = len(seeds)
    nspl = nruns // (len(ARMS) * len(VERSIONS) * npan)
    md = ["# v5.12 development check: the joint evaluation's code on development panels (not the study)" if dev else
          "# v5.12: joint PlantSim evaluation of correction x veto on the fresh panels", ""]
    if dev:
        md += [f"**{dev}**", ""]
    md += [f"{nruns} runs = {len(ARMS)} arms x {nruns // (len(ARMS) * len(VERSIONS))} (panel, split) pairs ({npan} panels x "
           f"{nspl} splits) x "
           f"{len(VERSIONS)} versions; panels {P.rel} ({P.kind}, "
           f"sha256 {P.key}; " + ", ".join(f"{P.ids[s]} = seed {s}" for s in seeds) + "). Specification docs/notes/v512_spec.md "
           "(K1-K7 of docs/notes/v55_spec.md, readings 1-4 of docs/notes/v58_spec.md, unchanged); definitions "
           "calib/recall/summarize_v512.py. Corrected = V15-V30 at their held-out level and Vall at 5 and 10 min; baseline = V0. "
           "fixed = (0.45, 0.25); veto = fixed where original fires and lam of mix:log:0 > 1/3 (recomputed under each correction), "
           f"else flat. Resolution: {npan} independent panel{'s' * (npan != 1)} (exact sign-flip p >= {2.0 ** (1 - npan):g}); the "
           f"{nspl} split{'s' * (nspl != 1)} per panel add precision within a panel only.", "",
           "## Decision", "",
           f"- **{DC['verdict']}**" + (f" (failing: {', '.join(DC['failed'])})" if DC["failed"] else "") + ".",
           f"- K1-K7 (veto, corrected against uncorrected): " + ", ".join(f"{k} {yn[x['met']]}" for k, x in KR["K"].items()) + ".",
           f"- v5.8 readings 1-4 (corrected retrieval rules): {yn[S['readings']['met']]}"
           + (f" (failing: {', '.join(S['readings']['failed'])})" if S["readings"]["failed"] else "") + ".",
           f"- Reading 3 without 30 min: {yn[S['interior3']['met']]}. Claim: **{DC['broad_statement']}**.",
           f"- K2 precision (PITs recorded to six decimals): margin {DC['k2_precision']['margin']:+.2e} (border "
           f"{S57.BORDER:.1e})" + "".join(f"; **{f}** (verdict with K2 the other way: "
                                            f"{DC['k2_precision' + ('_secondary' if 'secondary' in f else '')]['verdict_if_flipped']})"
                                            for f in DC["flags"]) + ".",
           f"- Secondary assembly (Vall at every level; no role): K1-K7 " + ", ".join(
               f"{k} {yn[x['met']]}" for k, x in S["secondary"]["K"]["K"].items()) + ".", ""]
    rows = []
    for k, x in KR["K"].items():
        for i, c in enumerate(x["conditions"]):
            bs = [KR["beside"][r][k]["conditions"] for r in KBESIDE]
            rows.append([k, c["name"], f"{c['op']} {f4(c['limit'])}", f"{f4(c['value'])} {yn[c['met']]}"]
                        + [f"{f4(b[i]['value'])} (limit {f4(b[i]['limit'])})" if i < len(b) else "-" for b in bs])
    md += ["### K1-K7 (the veto; limits of v5.5, tolerance 1e-9)"]
    md += table(["K", "condition", "limit", VETO] + [f"{r} (no role)" for r in KBESIDE], rows)
    md += ["### v5.8 readings 1-4 on the corrected assembly (P20: the cross-fitted monotone stream)"]
    md += table(["reading", "setting", "what", "value", "limit", "met"], cond_rows(S["readings"]["conditions"]))
    md += ["### Reading 3 without 30 min (needed for a broad first-visit protection claim)"]
    md += table(["reading", "setting", "what", "value", "limit", "met"], cond_rows(S["interior3"]["conditions"]))
    w = S["interior3"]["levels"]["without_30"]
    md += ["Per panel margins (fixed - veto, theta* < 30): " + ", ".join(f"{v:+.6f}" for v in w["margin_seeds"].values())
           + ". Uncorrected (baseline, no role): readings 1-4 " + yn[S["baseline"]["readings"]["met"]] + ", reading 3 without 30 min "
           + yn[S["baseline"]["interior3"]["met"]] + ".", ""]
    md += ["## Correction x veto interaction (early MAE, n <= 3, minutes; no role)", "",
           "interaction = (cor veto - cor fixed) - (base veto - base fixed) per run; panel means, mean over the panels [95% t "
           "interval] sign-flip p (panel values). Negative: the veto helps more (or harms less) under the correction."]
    md += table(["arm", "visits", "base fixed", "base veto", "cor fixed", "cor veto", "interaction"],
                [[a, vis] + [f4(x["cells"][f"{w} {c}"]) for w in ("base", "cor") for c in (FIXED, VETO)] + [dcell(x["interaction"])]
                 for a, y in S["interaction"].items() for vis, x in y.items()])
    md += ["## Absolute first-visit excess beside the ratio (early first visits, minutes; no role)", "",
           "excess = MAE_first(cell) - MAE_first(flat); change = corrected - baseline of the per-run excess (paired)."]
    md += table(["arm", "cell", "excess base (ratio)", "excess cor (ratio)", "change"],
                [[a, c, f"{sg(x['base']['excess'])} ({f4(x['base']['ratio'])})", f"{sg(x['cor']['excess'])} ({f4(x['cor']['ratio'])})",
                  dcell(x["change"])] for a, y in S["excess"].items() for c, x in y.items()])
    md += ["## Levelwise calibration, 5-25 min (posteriors after batch t, n <= 6, both visits; no role)", "",
           "coverage of the 95% interval / mean PIT / width (minutes), baseline -> corrected; d cov = paired coverage change of the "
           "cell; cancel = mean over 5-25 min of |level mean PIT - 0.5|."]
    for a, y in S["levelwise"].items():
        md += [f"### {title(a)}"]
        md += table(["cell"] + [f"{L} min" for L in CAL_LEVELS] + ["cancel base -> cor"],
                    [[c] + [f"{f4(u['base']['cov'])} / {f4(u['base']['pit'])} / {f4(u['base']['width'])} -> {f4(u['cor']['cov'])} / "
                            f"{f4(u['cor']['pit'])} / {f4(u['cor']['width'])} (d cov {sg(u['d_cov']['mean'])})"
                            for u in (x["levels"][str(L)] for L in CAL_LEVELS)]
                     + [f"{f4(x['cancel']['base'])} -> {f4(x['cancel']['cor'])}"] for c, x in y.items()])
    md += ["## The correction: b, tau and a per version (standardised y units; no role)", ""]
    for resp, x in S["estimates"].items():
        st = x["stats"]
        md += [f"### {'Real responses (R4 R20 P4 P20)' if resp == 'real' else 'Synthetic responses (E4 E20) [SYNTHETIC RESPONSE]'}"]
        md += table(["", *VERSIONS], [["a mean / sd"] + [f"{sg(st[v]['mean'])} / {f4(st[v]['sd'])}" for v in VERSIONS],
                                      ["a min / max"] + [f"{sg(st[v]['min'])} / {sg(st[v]['max'])}" for v in VERSIONS],
                                      ["share a = 0"] + [f4(st[v]["zero"]) for v in VERSIONS],
                                      ["b mean / tau mean"] + [f"{sg(st[v]['b'])} / {f4(st[v]['tau'])}" for v in VERSIONS]])
    md += ["## Early MAE by cell, baseline -> corrected (minutes)", "",
           "MAE first / rev / all: panel means; first ratio = cell / flat; gain = MAE rev (flat) - MAE rev (cell)."]
    for a in ARMS:
        rows = []
        for c in CELLS:
            mb, mc = S["plantsim_baseline"][a]["cells"][c], S["plantsim"][a]["cells"][c]
            rows.append([c] + [f"{f4(mb[v]['mae'])} -> {f4(mc[v]['mae'])}" for v in VIS]
                        + [f"{f4(mb['first']['ratio'])} -> {f4(mc['first']['ratio'])}", f"{sg(mb['gain'])} -> {sg(mc['gain'])}"])
        md += [f"### {title(a)}"] + table(["cell", "MAE first", "MAE rev", "MAE all", "first ratio", "gain"], rows)
    md += ["## Veto counts by level (early queries), corrected: borrows / blocked (lost beneficial matches)", "",
           "first visits / revisits; '-' = no such query."]
    md += table(["arm"] + [f"{lv} min" for lv in LEVELS],
                [[k] + [" / ".join(S58.cnt(S["plantsim"][k]["veto"]["by_level"][str(lv)][v]) for v in ("first", "rev")) for lv in LEVELS]
                 for k in ARMS])
    md += ["## Calibration theta* < 30 (n <= 6, all visits): coverage / mean PIT / width, baseline -> corrected", ""]
    md += table(["arm"] + list(CAL_CELLS),
                [[k] + [" -> ".join(f"{f4(x['cov'])} / {f4(x['pit'])} / {f4(x['width'])}"
                                    for x in (M[k]["calib"][c]["theta* < 30"]["all"] for M in (S["plantsim_baseline"], S["plantsim"])))
                        for c in CAL_CELLS] for k in ARMS])
    return "\n".join(md).rstrip() + "\n"


def inside(folder, target) -> bool:
    """folder is target or inside it (summarize_v59.in_study's rule): real paths compared without case (the volume may ignore
    case; a part that does not exist keeps the case it is written in), and, when target exists, folder and each of its existing
    ancestors against it by identity (os.path.samefile)."""
    t = Path(target)
    f, s = os.path.realpath(folder), os.path.realpath(t)
    if (f.lower() + os.sep).startswith(s.lower().rstrip(os.sep) + os.sep):
        return True
    if t.is_dir():
        p = Path(f)
        return any(q.exists() and os.path.samefile(q, t) for q in (p, *p.parents))
    return False


def protected(folder) -> str:
    """The protected folder (the study folder or the delivered file's) that folder is or is inside, else ""."""
    for t in (D.ROOT / DIR, PV.resolve(PV.DELIVERED).parent):
        if inside(folder, t):
            return PV.rel(t)
    return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the runs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--panels", default=PV.DELIVERED, help="the panel file the runs read (the study: the delivered file)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="development set only: these stream seeds ...")
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="... each with these split ids")
    ap.add_argument("--particles", type=int, default=M_RUN, help="development set only: the runs' particles (default 1024)")
    a = ap.parse_args(argv)
    if (a.seeds is None) != (a.ids is None):
        _fail("--seeds and --ids go together (a development set)")
    study = a.seeds is None
    if study:
        if PV.resolve(a.panels) != PV.resolve(PV.DELIVERED) or a.particles != M_RUN:
            _fail(f"the study reads the delivered panels {PV.DELIVERED} with {M_RUN} particles (a development set: --seeds, --ids)")
        PV.frozen_check(PV.verify(PV.DELIVERED, "delivered"))
        seeds = SEEDS
    else:
        seeds = tuple(a.seeds)
        if set(seeds) & set(SEEDS) or set(a.ids) & set(PV.STUDY_IDS):
            _fail(f"a development set may not use the study's seeds {' '.join(map(str, SEEDS))} or split ids "
                  f"{PV.STUDY_IDS[0]}-{PV.STUDY_IDS[-1]}")
        for w, f in (("--dir", a.dir), ("--out", a.out or a.dir)):
            t = protected(f)
            if t:
                _fail(f"a development set may not read or write {w} {f}: it is {t} or inside it")
        PV.verify(a.panels, "development")
    P = PV.load(a.panels)
    dev = "" if study else (f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}, split ids {' '.join(map(str, a.ids))}, "
                            f"{a.particles} particles, development panels): not the study's runs.")
    X = load(a.dir, P, seeds, a.ids, a.particles)
    S = summarize(X, not study)
    nr = len(runs(seeds, a.ids))
    md, out = tables(S, dev, nr, seeds, P), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds), runs=nr,
                                                        panels=dict(file=P.rel, kind=P.kind, sha256=P.key, ids=P.ids),
                                                        arms={k: title(k) for k in ARMS}, cells=dict(CELLS), limits=LIMITS,
                                                        tol=TOL, **S))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
