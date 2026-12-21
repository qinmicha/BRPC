"""Summary of v5.8, the predictive-evidence veto on borrowing (PlantSim and the 1-D screen; specification docs/notes/v58_spec.md,
binding; design in consultation 12 of the consultation log in docs/notes).  Run from the repository root:

    python -m calib.recall.summarize_v58 [--dir figs/recall/s08/v5.8] [--out FOLDER, default --dir]
    python -m calib.recall.summarize_v58 --dir <runs> --seeds 999 --ids 950 951        (a development set, marked as such)

Input: the 204 JSONs of figs/recall/logs/s08_v58_run.sh, all in one configuration: the v5.6 W = 0.25 tuned file
figs/recall/s06/tuned_v56_wflat0.25.json (the method's tuned file with tf.wflat = 0.25 only: summarize_v56.check_tuned) and
--borrow flat original wflat:0.02 mix:log:0 sgate:8 pmix:1 (RULES).  PlantSim (calib/recall/dim_screen.py, settings of v5.3,
--row_split both --calib, split ids K = 400 + 10 (seed - 1080) + j, j = 0..9): <arm>_s<seed>_k<K, three digits>.json, arms R4 R20
(plant1-replay, 4 / 20 rows, real), P4 P20 (plant1, real), E4 E20 (plant1-replay, SYNTHETIC RESPONSE: diagnostic).  1-D
(calib/recall/quick_theta_screen.py, the eight v5.2 settings, both phases, --borrow_full): <setting>_s<seed>.json.  Stream seeds
1080-1082.  No new screen code: the veto is composed here, per query, from the records.

The veto.  At the query after batch t = tau + n - 1 of a segment, H_n = the eps 0.45 selection of original (its distance-weighted
entrance laws), U = flat, R_n = (1 - W) H_n + W U with W = 0.25: original's prior in this configuration.  mix:log:0 records, where
original fires (0 elsewhere),
    lam_n = expit(logit lam_0 + sum_{s = tau..t} [log u_s(R_n) - log u_s(U)]) = Z_n(R_n) / (Z_n(R_n) + Z_n(U)),   lam_0 = 1/2,
u_s(P) = the mean over the filter's equally weighted particles (the prior draw at s = tau, the resampled and moved set after it) of
the tempered likelihood of the whole batch s: Z_n(P) = prod_s u_s(P) is the particle filter's estimate of the prefix normalising
constant under P, with the fuser's transitions, coverage tempering and floor (the factors common to both filters cancel; the two
filters share the query's random numbers and the R_n filter is original's own; in these v5.2 runs dim_borrow.lam_after and
borrow_v52.lam_at use the log-odds path borrow_rules.logit_path).  lam is not the posterior history mass: under exact filtering
R_n's posterior gives the history the mass h_n = 1 - W Z_n(U) / Z_n(R_n) = (5 lam - 1) / (4 lam) (W = 1/4), so
    h_n > 1/2  <=>  log Z_n(R_n) - log Z_n(U) > log(2 W) = log(1/2)  <=>  lam_n > 2 W / (1 + 2 W) = 1/3          (LAM_CUT)
(lam < 1/5, h < 0, is impossible under exact filtering: Monte Carlo error of the two estimates; counted).  The veto at a query with
n <= 6: original's value (error, estimate and saved posterior: interval, PIT) iff original fires and lam_n > 1/3, else flat's;
n > 6 (1-D full segments only; no measure reads them): the choice of the segment's n = 6 query (frozen), although the recorded
lam goes on accumulating there.
Cells and where they come from (one configuration, W = 0.25 in the tuned file):
  flat          flat
  (0.45, 0.02)  wflat:0.02 (= original of a W = 0.02 run, number for number: test_v58)
  (0.45, 0.25)  original
  veto          the composite above: the PRIMARY
  mix:log:0     descriptive: the veto's score used as a soft weight, (1 - lam) flat + lam original
  sgate:8       comparison row beside the specification's cells (descriptive, no role in a reading): the v5.2 soft gate; its
                prior lambda sum omega s + (1 - lambda) U does not use W, so it is the sgate:8 of a W = 0.02 run number for number
  pmix:1        comparison row (descriptive, no role in a reading): the projected mixture of flat and original's W = 0.25 filter
                (its prior is original's), so not number for number v5.2's pmix:1, which mixed the W = 0.02 filter (test_v58)
Stops, naming the run, if one is missing or
  settings      is not the run of its name: stream, rows per batch, response, row split, split id, seed, label, rules, the
                calibration record (original, flat, sgate:8: dim_borrow.CALIB_RECORD), lambda_0, particles, horizon, variant,
                sources, the settings block (tuned file, W = 0.25; eps 0.45, beta 1, m 6, q, h, sigma_eps); 1-D: the setting's
                stream options (summarize_v52.CFG1), cov-len:4, s2 floor, 1024 particles, both phases, horizon 6, full segments;
                no emulator intercept or correction;
  layout        (PlantSim) lacks a query, an entrance law or a value of its arm's design (labels from the replay order) or holds
                an impossible value; (1-D) the borrow records of a phase are not its batches t = 0..T-1 once each, in order, in
                segments 0, 1, ... of n = 1..len each (summarize_v56.layout_1d): a truncated phase stops;
  identities    flat fires; a rule that does not fire is not flat's error; a history mass is not that of the rule's prior where
                it fires (original 0.75, wflat:0.02 0.98, mix:log:0 and pmix:1 lambda_0 x 0.75 = 0.375, sgate:8 its lambda in
                (0, 1 / (1 + exp(-beta eps^2))]) or not 0 elsewhere; mix:log:0, pmix:1 or wflat:0.02 fire elsewhere than original;
                a lam of mix:log:0 or pmix:1 outside [0, 1] or not 0 where original does not fire; the estimate of mix:log:0 or
                pmix:1 is not (1 - lam) flat + lam original (1e-9: lam belongs to original's filter); (1-D) mix's est_rec is not
                original's estimate; (PlantSim) original's saved posterior where it does not fire is not flat's;
  errors        an error of a rule is not |its estimate - theta*|: (1-D) every rule and the local estimate against the record's
                theta_star, within TOL; (PlantSim) in minutes within ERR_TOL = 2e-6, where the record keeps the estimates in
                the screen's standardised unit without the map to minutes: estimate in minutes = zero + scale x estimate on the
                least-squares line through flat's (estimate, saved posterior mean) pairs of the run, and every saved posterior
                mean (original, flat, sgate:8) must lie on it (the saved means and thetas are rounded to 6 decimals, 5e-7);
                so a substituted error (flat's in place of original's where original fires, say) stops;
  repeats       another run of its arm (setting) has flat's errors.
Prints and writes <out>/tables.md; <out>/summary.json has every number, also per seed.

Definitions (early = n <= 3; history-eligible queries; PlantSim minutes, 1-D theta units).  A run = one split (PlantSim) or one
seed with both phases pooled (1-D).  Every number: per run, mean over a seed's runs, then over the seeds; a ratio is formed after
that (numerator and denominator each averaged so): the v5.6 aggregation (summarize_v56.measure, paired, ntr, firing, calibration).
  MAE first / rev / all, first ratio (ratio_seeds per seed), gain = MAE rev (flat) - MAE rev (cell): summarize_v56.
  paired differences      veto minus each of flat, (0.45, 0.02), (0.45, 0.25): per run, seed means, mean over the seeds, 95 % t
                          interval, exact sign-flip p (3 seeds: at least 0.25); |difference| < 1e-9 counts as 0.
  NTR_0, NTR_0.02, excess, firing by n and visit (with events / queries pooled over every run, 4 decimals), per-level harm,
  calibration (coverage of the 95 % interval, mean PIT, PIT tails, width, sd; theta* < 30 and all levels; cells with a saved
  posterior: flat, (0.45, 0.25), veto, sgate:8): as summarize_v56.
  veto counts             per visit and n = 1..6 (and early), per level (PlantSim, early), pooled over every run: H (original fires),
                          borrows, blocked (H and lam <= 1/3) and, of the blocked, lost (a beneficial match lost: original's error
                          below flat's by more than 1e-9), avoided (above), ties.
  lost / avoided          (early, per visit) mean over the queries of [blocked] max(err flat - err original, 0) and of [blocked]
                          max(err original - err flat, 0); lost - avoided = MAE(veto) - MAE((0.45, 0.25)) there.
  history weights         (early, per visit) of: the veto's weight on R_n's posterior (1 where it borrows, else 0); the veto's
                          score h = (5 lam - 1) / (4 lam) (0 without H; below 0 counted as 0); lam of mix:log:0 and of pmix:1
                          (the weight of original's W = 0.25 filter in their estimate); sgate:8's lambda (the history mass of
                          its prior): the mean and the share above 1/2 (per run, seed means, mean over the seeds), and the
                          quartiles q25, median, q75 of the queries pooled over every run (numpy's linear interpolation), with
                          events (above 1/2) / queries pooled.  Over every early eligible query (a rule without history there:
                          0) and over those where H exists.
Readings (fixed before the runs; limits LIMITS, every one with the tolerance TOL = 1e-9 of summarize_v53: "<=" is <= x + TOL, ">="
is >= x - TOL, "<" is < x - TOL; nan fails).  Keep the veto for PlantSim only if all hold, else drop:
  1  first ratio of the veto <= 1.02 in each real setting (R4, R20, P4, P20);
  2  gain of the veto >= (2/3) max(0, gain of (0.45, 0.02)) in each real replay setting (R4, R20);
  3  mean first ratio over R4 and P4 <= that of (0.45, 0.25) - 0.01, and per seed (the mean of the seed's two ratios) lower (<)
     in at least 2 seeds;
  4  coverage (theta* < 30, all visits, n <= 6) >= that of (0.45, 0.25) - 0.02 in R4 and R20.
The emu arms, sgate:8, pmix:1 and mix:log:0 cannot rescue a failure.  General adoption additionally (counts only with a PlantSim
keep): reading 1 in each of the eight 1-D settings, reading 2 in the applicable ones (those with revisits: H, P; checked), and a
mean over the eight settings of the early MAE ratio (all visits) below (<) that of (0.45, 0.25).  summary.json: one_d_met (these
1-D conditions, whatever PlantSim's verdict) and adopt_generally = keep and one_d_met.
Reading 3 by level (diagnostic beside reading 3, no role: the frozen all-level reading 3 decides).  Its improvement, the mean over
R4 and P4 of [first ratio of (0.45, 0.25) - first ratio of the veto], is a sum over the levels: per run, the sum over its early
first-visit queries of the level of [err (0.45, 0.25) - err veto] (not 0 only where the veto blocks: original's error - flat's),
over the run's number of early first-visit queries; seed means, over the seeds, over flat's first MAE of the arm (as in the
ratio); the mean over R4 and P4; share = that / the improvement.  Also 30 min's first batch (n = 1 at 30 min), and reading 3's
margin with 30 min left out: mean over R4 and P4 of the first ratio of (0.45, 0.25) minus the veto's, every first MAE (flat's
included) over theta* < 30, with its per seed values and the seeds where the veto's is lower (<).
Screening evidence: fresh redraws of reused rows (PlantSim), fresh seeds of one generator (1-D).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np

from . import borrow_rules as BR
from . import dim_borrow as B
from . import dim_screen as D
from . import summarize_v52 as S2
from . import summarize_v53 as Z
from . import summarize_v56 as S6
from .summarize_v52 import dcell, f4, table, untie

VERSION = "v5.8 summary"
DIR = "figs/recall/s08/v5.8"
TUNED = S6.TUNED_W25                             # figs/recall/s06/tuned_v56_wflat0.25.json
CFG = "w25"                                      # its settings block: summarize_v56.settings_of
W = 0.25                                         # the flat weight of original's prior (tf.wflat of the tuned file)
RULES = ("original", "flat", "wflat:0.02", "mix:log:0", "sgate:8", "pmix:1")      # of every run, in the record's order
LAUNCH_RULES = ("flat", "original", "wflat:0.02", "mix:log:0", "sgate:8", "pmix:1")    # --borrow of the launcher
CALIB = ("original", "flat", "sgate:8")          # the run's rules whose posteriors the calibration record holds
LAM, PMIX, SGATE = "mix:log:0", "pmix:1", "sgate:8"
LAM_CUT = 2.0 * W / (1.0 + 2.0 * W)             # 1/3: lam > LAM_CUT <=> h > 1/2 <=> log Z(R) - log Z(U) > log(2 W) (module text)
H_MASS = {"original": 1.0 - W, "wflat:0.02": 0.98, LAM: (1.0 - W) * BR.LAM0, PMIX: (1.0 - W) * BR.LAM0}
VETO, ORIGINAL, REF = "veto", "(0.45, 0.02)", "(0.45, 0.25)"
CELLS = {"flat": "flat", ORIGINAL: "wflat:0.02", REF: "original", VETO: None, LAM: LAM, SGATE: SGATE, PMIX: PMIX}
ROLE = {"flat": "reference", ORIGINAL: "reference: (eps, W) = (0.45, 0.02), the method's W",
        REF: "reference: (0.45, 0.25), v5.3's preferred W", VETO: "PRIMARY",
        LAM: "descriptive: the veto's score as a soft weight on original's W = 0.25 filter",
        SGATE: "comparison (descriptive, no role): the v5.2 soft gate; its prior does not use W",
        PMIX: "comparison (descriptive, no role): pmix:1 on original's W = 0.25 filter (not number for number v5.2's, W = 0.02)"}
NOTE = ("pmix:1 = the projected mixture on original's W = 0.25 filter (not number for number v5.2's pmix:1, which used W = 0.02); "
        "sgate:8's prior does not use W.")
CAL_CELLS = ("flat", REF, VETO, SGATE)          # the cells with a saved posterior
PAIRS = ((VETO, "flat"), (VETO, ORIGINAL), (VETO, REF))
ARMS, REAL, REPLAY, FOUR = S6.ARMS, S6.REAL, S6.REPLAY, S6.FOUR
SET1, RECUR1, OPTS1 = S6.SET1, S6.RECUR1, S6.OPTS1
SEEDS, SPLITS, K0 = (1080, 1081, 1082), 10, 400
LEVELS, HORIZON, EARLY, EDGE = S6.LEVELS, S6.HORIZON, S6.EARLY, S6.EDGE
V = S6.V
LIMITS = dict(first=1.02, gain=2.0 / 3.0, margin=0.01, seeds=2, cov=0.02)
TOL = Z.TOL
ERR_TOL = 2e-6                                   # PlantSim errors and saved means against the estimates, minutes (module text)
VIS = S6.VIS
SCOPES = S6.SCOPES
KEEP = "keep the veto for PlantSim"
DROP = "drop the veto"
NAN = float("nan")
WROWS = ("veto: weight on R_n's posterior", "veto: score h = (5 lam - 1) / (4 lam)", "mix:log:0: lam", "pmix:1: lam",
         "sgate:8: lambda")
WSCOPES = ("eligible", "H exists")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v58: {msg}")


def precheck() -> None:
    """What the launcher checks before it starts anything: the W = 0.25 tuned file (summarize_v56.check_tuned), the calibration
    record holds the rules whose posteriors v5.8 reads (dim_borrow.CALIB_RECORD), lambda_0 = 1/2 (borrow_rules.LAM0: the cut
    1/3 is derived from it), the rules parse and mix:log:0 is without share."""
    S6.check_tuned()
    if not set(CALIB) <= set(B.CALIB_RECORD):
        _fail(f"dim_borrow.CALIB_RECORD {B.CALIB_RECORD} lacks one of {CALIB}")
    if BR.LAM0 != 0.5 or abs(LAM_CUT - 1.0 / 3.0) > 1e-15:
        _fail(f"borrow_rules.LAM0 {BR.LAM0}: the veto's cut 1/3 holds for lambda_0 = 1/2 and W = 0.25 only")
    if B.expand(LAUNCH_RULES) != list(RULES) or BR.parse_rule(LAM) != dict(label=LAM, kind="mix", util="log", share=0.0):
        _fail(f"the rules {' '.join(LAUNCH_RULES)} do not expand to {' '.join(RULES)}")


# ------------------------------------------------------------------------------------------------------------ the runs
def split_ids(seed: int, ids=None) -> list:
    """The split ids of a stream seed: the study's K = 400 + 10 (seed - 1080) + j, j = 0..9; ids: a development set."""
    return list(ids) if ids is not None else [K0 + SPLITS * (seed - SEEDS[0]) + j for j in range(SPLITS)]


def runs(seeds: Sequence[int] = SEEDS, ids=None) -> Dict[tuple, str]:
    """{(part, seed, K or None): file name without .json}, the PlantSim arms first."""
    out = {(a, s, k): f"{a}_s{s}_k{k:03d}" for a in ARMS for s in seeds for k in split_ids(s, ids)}
    out.update({(x, s, None): f"{x}_s{s}" for x in SET1 for s in seeds})
    return out


def veto_choice(n, fired, lam, seg) -> np.ndarray:
    """Per query (in stream order): True where the veto takes original's value: n <= HORIZON, original fires and lam > LAM_CUT;
    n > HORIZON (1-D full segments): the choice of the query n = HORIZON of the same segment (seg: a key per segment, phases
    apart)."""
    n, fired, lam = np.asarray(n, int), np.asarray(fired, bool), np.asarray(lam, float)
    out = fired & (lam > LAM_CUT)
    at = {}
    for i in range(len(n)):
        if n[i] == HORIZON:
            at[seg[i]] = bool(out[i])
        elif n[i] > HORIZON:
            if seg[i] not in at:
                _fail("a query after n = 6 without the query n = 6 of its segment")
            out[i] = at[seg[i]]
    return out


def h_of(lam) -> np.ndarray:
    """The posterior history mass of R_n's posterior, 1 - W Z(U) / Z(R) = 1 - W (1 - lam) / lam (W = 1/4: (5 lam - 1) / (4 lam));
    -inf at lam = 0."""
    lam = np.asarray(lam, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(lam > 0.0, 1.0 - W * (1.0 - lam) / np.where(lam > 0.0, lam, 1.0), -np.inf)


def compose(q: SimpleNamespace) -> None:
    """Adds the veto to a run's arrays (q.n, q.seg, q.err, q.fired, q.lam, q.cal): q.borrow, q.H, q.h and the veto cell."""
    q.H = q.fired[REF].copy()
    q.borrow = veto_choice(q.n, q.H, q.lam[LAM], q.seg)
    q.h = np.where(q.H, h_of(q.lam[LAM]), 0.0)
    q.err[VETO] = np.where(q.borrow, q.err[REF], q.err["flat"])
    q.fired[VETO] = q.borrow.copy()
    if q.cal:
        q.cal[VETO] = {k: np.where(q.borrow, q.cal[REF][k], q.cal["flat"][k]) for k in B.CALIB_KEYS}


# ------------------------------------------------------------------------------------------------------------ PlantSim
def check_plant(rec: dict, arm: str, seed: int, K: int) -> list:
    """How a record's description differs from the run (arm, seed, K) of the specification."""
    p, b, resp = ARMS[arm]
    i, bo = rec.get("real_info", {}), rec.get("borrow", {})
    got = dict(stream=rec.get("case"), seed=rec.get("seed"), split=i.get("row_split"), K=i.get("split_id"),
               response=i.get("response"), synthetic=i.get("synthetic_response"), label=rec.get("label"),
               version=(rec.get("version"), bo.get("version")), rules=bo.get("rules"),
               calib=sorted(bo.get("calib", {}).get("res", {}).get(V, {})), lam0=bo.get("lam0"), horizon=rec.get("horizon"),
               M=(rec.get("M"), rec.get("M_query")), n_eval=(rec.get("eval"), rec.get("n_eval")), kappa=rec.get("kappa"),
               mc_scale=(rec.get("mc_scale") or {}).get("mode"), sources=rec.get("sources"), dsim=bo.get("dsim"),
               variants=[[v.get(k) for k in ("name", "s2", "cov", "kappa")] for v in rec.get("variants", [])],
               settings=rec.get("settings"), extra=sorted(k for k in ("emu_intercept", "emu_corr", "v55") if k in i))
    want = dict(stream=dict(problem=p, batch=b), seed=seed, split="both", K=K, response=resp, synthetic=resp == "emu",
                label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20), version=("v4.4 dim screen", "v5.2 borrow"),
                rules=list(RULES), calib=sorted(CALIB), lam0=BR.LAM0, horizon=HORIZON, M=(1024, 1024), n_eval=("sobol", 64),
                kappa=4.0, mc_scale="auto", sources=["flat"], dsim=S6.BASE["eps"], variants=[[V, "floor", "none", 4.0]],
                settings=S6.settings_of(CFG), extra=[])
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def contents_plant(rec: dict, arm: str, seed: int, design: SimpleNamespace = None) -> list:
    """What a record lacks of its stream's design, and its impossible values (named without the values); design: the stream's
    design (labels, queries, laws), default summarize_v56.design(arm, seed) (v5.12 passes its own chunks')."""
    w, bo, Q = S6.design(arm, seed) if design is None else design, rec["borrow"], rec["queries"]
    cal = bo["calib"]
    nq, nl = len(w.queries), len(w.laws)
    bad = []

    def same(name, got, want):
        n = sorted({len(x) for x in got})
        if n != [len(want)]:
            bad.append(f"{name}: {' / '.join(map(str, n))} (expected {len(want)})")
        elif list(zip(*got)) != want:
            bad.append(f"{name}: not those of the stream's design")

    def values(name, x, keys, n, law):
        x = {k: np.array([np.nan if v is None else v for v in x.get(k, [])], float) for k in keys}
        if any(len(v) != n for v in x.values()):
            bad.append(f"{name}: {' / '.join(str(len(v)) for v in x.values())} values (expected {n})")
        elif not all(np.isfinite(v).all() for v in x.values()):
            bad.append(f"{name}: missing or non-finite values")
        elif (not law and ((x["mae"] < 0).any() or not np.isin(x["fired"], (0, 1)).all()
                           or ((x["hmass"] < 0) | (x["hmass"] > 1)).any()
                           or ("lam" in x and ((x["lam"] < 0) | (x["lam"] > 1)).any()))) or (law and not (
                np.isin(x["cov"], (0, 1)).all() and (x["q025"] <= x["q975"]).all() and (x["sd"] >= 0).all()
                and ((x["pit"] >= 0) & (x["pit"] <= 1)).all())):
            bad.append(f"{name}: impossible values")
    th = lambda regs: [float(LEVELS[r]) for r in regs]
    same("segments", [rec["real_info"]["labels"]], [(r,) for r in w.labels])
    same("queries", [Q[k] for k in ("seg", "n", "visit")], w.queries)
    same("entrance laws", [cal["laws"][k] for k in ("seg", "reg", "pos")], w.laws)
    same("true thetas of the queries", [cal["theta"]], [(t,) for t in th(w.labels[g] for g, _, _ in w.queries)])
    same("true thetas of the entrance laws", [cal["laws"]["theta"]], [(t,) for t in th(r for _, r, _ in w.laws)])
    for r in RULES:
        x = bo["res"][V].get(r, {})
        values(f"errors of {r}", x, ("mae", "fired", "hmass") + (("lam",) if r in (LAM, PMIX) else ()), nq, False)
        e = x.get("est")
        if not (isinstance(e, list) and len(e) == nq and all(isinstance(v, list) and len(v) == 1 for v in e)
                and np.isfinite(np.array([v[0] for v in e], float)).all()):
            bad.append(f"estimates of {r}: not one finite value per query")
    for r in CALIB:
        values(f"posteriors of {r}", cal["res"][V].get(r, {}), B.CALIB_KEYS, nq, True)
    values("entrance laws", cal["entrance"].get(V, {}), B.CALIB_KEYS, nl, True)
    return bad


def identities(err: dict, fired: dict, hmass: dict, lam: dict, est: dict) -> list:
    """Within one run (history-eligible queries; module text, "identities"): firing, errors, history masses, lam and the mixture
    estimates of the rules."""
    bad = []
    if fired["flat"].any():
        bad.append("flat fires")
    f0 = fired["original"]
    for r in err:
        f = fired[r]
        if (err[r][~f] != err["flat"][~f]).any():
            bad.append(f"{r} does not fire and is not flat's error")
        if r in H_MASS and not (np.all(np.abs(hmass[r][f] - H_MASS[r]) <= 1e-12) and np.all(hmass[r][~f] == 0.0)):
            bad.append(f"{r}: history mass not {H_MASS[r]:g} where it fires, 0 elsewhere")
        if r in (LAM, PMIX, "wflat:0.02") and not np.array_equal(f, f0):
            bad.append(f"{r} fires elsewhere than original")
    cap = 1.0 / (1.0 + math.exp(-S6.BASE["beta"] * S6.BASE["eps"] ** 2))
    f = fired[SGATE]
    if not (np.all((hmass[SGATE][f] > 0.0) & (hmass[SGATE][f] <= cap + 1e-12)) and np.all(hmass[SGATE][~f] == 0.0)):
        bad.append(f"{SGATE}: history mass not its lambda in (0, {cap:.4f}] where it fires, 0 elsewhere")
    for r in (LAM, PMIX):
        x = lam[r]
        if not (np.all(np.isfinite(x)) and np.all((x >= 0.0) & (x <= 1.0)) and np.all(x[~f0] == 0.0)):
            bad.append(f"{r}: lam not in [0, 1], or not 0 where original does not fire")
        mixed = (1.0 - x) * est["flat"] + x * est["original"]
        if not np.all(np.abs(est[r] - mixed) <= 1e-9 * np.maximum(1.0, np.abs(mixed))):
            bad.append(f"{r}: estimate not (1 - lam) flat + lam original")
    return bad


def _plant_arrays(rec: dict) -> tuple:
    R = rec["borrow"]["res"][V]
    return ({r: np.array(R[r]["mae"], float) for r in RULES}, {r: np.array(R[r]["fired"], bool) for r in RULES},
            {r: np.array(R[r]["hmass"], float) for r in RULES}, {r: np.array(R[r]["lam"], float) for r in (LAM, PMIX)},
            {r: np.array([v[0] for v in R[r]["est"]], float) for r in RULES})


def calib_identity(rec: dict) -> list:
    """Original's saved posterior where it does not fire is flat's (the veto's interval there is flat's either way)."""
    c, f = rec["borrow"]["calib"]["res"][V], np.array(rec["borrow"]["res"][V]["original"]["fired"], bool)
    return [] if all((np.array(c["original"][k], float)[~f] == np.array(c["flat"][k], float)[~f]).all() for k in B.CALIB_KEYS) \
        else ["original's posterior where it does not fire is not flat's"]


def minutes_line(rec: dict) -> tuple:
    """(zero, scale): the least-squares line from flat's estimates (the screen's unit) to its saved posterior means (minutes)."""
    e = np.array([v[0] for v in rec["borrow"]["res"][V]["flat"]["est"]], float)
    m = np.array(rec["borrow"]["calib"]["res"][V]["flat"]["mean"], float)
    zero, scale = np.linalg.lstsq(np.c_[np.ones(len(e)), e], m, rcond=None)[0]
    return float(zero), float(scale)


def errors_plant(rec: dict) -> list:
    """Every rule's error is |its estimate - theta*| and every saved posterior mean (original, flat, sgate:8) is its rule's
    estimate, in minutes within ERR_TOL: estimate in minutes = zero + scale x estimate on minutes_line, the least-squares line
    through flat's (estimate, saved posterior mean) pairs of the run (module text, "errors")."""
    R, C = rec["borrow"]["res"][V], rec["borrow"]["calib"]
    th = np.array(C["theta"], float)
    est = {r: np.array([v[0] for v in R[r]["est"]], float) for r in RULES}
    mean = {r: np.array(C["res"][V][r]["mean"], float) for r in CALIB}
    if not np.ptp(est["flat"]) > 0.0:
        return ["flat's estimates do not vary (no line to minutes)"]
    zero, scale = minutes_line(rec)
    bad = [f"saved posterior means of {r} are not its estimates" for r in CALIB
           if not np.all(np.abs(mean[r] - (zero + scale * est[r])) <= ERR_TOL)]
    return bad + [f"errors of {r} are not |estimate - theta*|" for r in RULES
                  if not np.all(np.abs(np.array(R[r]["mae"], float) - np.abs(zero + scale * est[r] - th)) <= ERR_TOL)]


def read_plant(rec: dict) -> SimpleNamespace:
    """The arrays of a checked record (history-eligible queries) with the veto composed: n, rev, lev, seg; err, fired per cell;
    lam (mix:log:0, pmix:1), sgate (sgate:8's lambda); cal per calibration cell {CALIB_KEYS: array}."""
    Q = rec["queries"]
    lab = np.array(LEVELS)[np.array(rec["real_info"]["labels"], int)]
    R, C = rec["borrow"]["res"][V], rec["borrow"]["calib"]["res"][V]
    q = SimpleNamespace(
        n=np.array(Q["n"], int), rev=np.array(Q["visit"]) == "rev", lev=lab[np.array(Q["seg"], int)], seg=list(Q["seg"]),
        err={x: np.array(R[r]["mae"], float) for x, r in CELLS.items() if r},
        fired={x: np.array(R[r]["fired"], bool) for x, r in CELLS.items() if r},
        lam={r: np.array(R[r]["lam"], float) for r in (LAM, PMIX)}, sgate=np.array(R[SGATE]["hmass"], float),
        cal={x: {k: np.array(C[r][k], float) for k in B.CALIB_KEYS} for x, r in CELLS.items() if x in CAL_CELLS and r})
    compose(q)
    return q


# ------------------------------------------------------------------------------------------------------------ 1-D
def check_1d(js: dict, setting: str, seed: int) -> list:
    """How a 1-D JSON's description differs from the run (setting, seed) of the specification."""
    cf, st = js.get("config", {}), js.get("streams", [])
    v = cf.get("v44") or {}
    v52 = v.get("v52") or {}
    got = dict(tool=js.get("tool"), grid="grid" in js, design=cf.get("design"),
               cfg={k: x for k, x in (cf.get("cfg") or {}).items() if k != "design"}, kappa=str(cf.get("kappa")),
               s2=v.get("s2"), particles=cf.get("particles"), phases=cf.get("phases"), seeds=cf.get("seeds"),
               rules=v.get("borrow"), horizon=v.get("borrow_horizon"), full=v52.get("full"), wflat=v52.get("wflat"),
               lam0=v52.get("lam0"), eps=v52.get("eps"), settings=js.get("settings"),
               streams=sorted((x.get("seed"), x.get("phase")) for x in st))
    want = dict(tool="calib.recall.quick_theta_screen", grid=False, design="H", cfg=S2.CFG1[setting], kappa="cov-len:4",
                s2="floor", particles=1024, phases=["reset", "random"], seeds=[seed], rules=list(RULES), horizon=HORIZON,
                full=True, wflat=W, lam0=BR.LAM0, eps=S6.BASE["eps"], settings=S6.settings_of(CFG),
                streams=[(seed, "random"), (seed, "reset")])
    return [f"{k} {got[k]} (expected {want[k]})" for k in want if got[k] != want[k]]


def queries_1d(js: dict) -> SimpleNamespace:
    """Every borrow record of both phases, in the file's order: the query fields (th: theta_star; loc, est_loc: the local
    error and estimate), then err, fired, hmass, est per rule, lam of mix:log:0 and pmix:1, est_rec of mix:log:0 (nan where it
    does not fire)."""
    recs = [r for st in js["streams"] for r in st["borrow"]]
    arr = lambda f: np.array([np.nan if f(r) is None else f(r) for r in recs], float)
    return SimpleNamespace(
        n=arr(lambda r: r["n"]), t=arr(lambda r: r["t"]), elig=np.array([not r["no_hist"] for r in recs], bool),
        rev=np.array([r["visit"] == "rev" for r in recs], bool), visit_ok=all(r["visit"] in ("rev", "first") for r in recs),
        th=arr(lambda r: r.get("theta_star")), loc=arr(lambda r: r["err_local"]), est_loc=arr(lambda r: r.get("est_local")),
        dtrue=arr(lambda r: r["dtrue_all"]),
        seg=[(st["phase"], r["seg"]) for st in js["streams"] for r in st["borrow"]],
        err={r: arr(lambda x, r=r: x[r]["err"]) for r in RULES}, fired={r: np.array([x[r]["fired"] for x in recs], bool)
                                                                       for r in RULES},
        hmass={r: arr(lambda x, r=r: x[r]["hmass"]) for r in RULES}, est={r: arr(lambda x, r=r: x[r]["est"]) for r in RULES},
        lam={r: arr(lambda x, r=r: x[r].get("lam")) for r in (LAM, PMIX)}, est_rec=arr(lambda x: x[LAM].get("est_rec")))


def contents_1d(x: SimpleNamespace) -> list:
    bad = []
    if not x.visit_ok:
        bad.append("visits other than rev and first")
    if not x.elig.any() or not np.isfinite(x.dtrue[x.elig]).all():
        bad.append("no history-eligible query, or one without dtrue_all")
    if not all(np.isfinite(v).all() and len(v) == len(x.n)
               for v in list(x.err.values()) + list(x.est.values()) + [x.loc, x.est_loc, x.th]):
        bad.append("missing or non-finite errors, estimates or theta_star")
    elif (x.err["flat"] != x.loc).any():
        bad.append("flat is not the local estimate")
    if any(f[~x.elig].any() for f in x.fired.values()):
        bad.append("a rule fires without history")
    f = x.fired["original"]
    if not np.isfinite(x.lam[LAM]).all() or not np.isfinite(x.lam[PMIX]).all():
        bad.append("a record without lam (mix:log:0, pmix:1)")
    elif not (np.all(x.est_rec[f] == x.est["original"][f]) and np.all(np.isnan(x.est_rec[~f]))):
        bad.append("mix:log:0's est_rec is not original's estimate where it fires")
    return bad


def errors_1d(x: SimpleNamespace) -> list:
    """Every rule's error, and the local one, is |its estimate - theta*| within TOL (every record of both phases)."""
    off = lambda err, est: not np.all(np.abs(err - np.abs(est - x.th)) <= TOL)
    return [f"errors of {r} are not |estimate - theta*|" for r in RULES if off(x.err[r], x.est[r])] + (
        ["the local error is not |estimate - theta*|"] if off(x.loc, x.est_loc) else [])


def read_1d(x: SimpleNamespace) -> SimpleNamespace:
    """A 1-D run (one seed, both phases) on its history-eligible queries, per cell, with the veto composed (its frozen choice
    after n = 6 from every record of the phase)."""
    q = SimpleNamespace(n=x.n.astype(int), rev=x.rev, lev=None, seg=x.seg, err={c: x.err[r] for c, r in CELLS.items() if r},
                        fired={c: x.fired[r] for c, r in CELLS.items() if r}, lam=dict(x.lam), sgate=x.hmass[SGATE], cal={})
    compose(q)
    e = x.elig
    return SimpleNamespace(n=q.n[e], rev=q.rev[e], lev=None, seg=[s for s, z in zip(q.seg, e) if z],
                           err={c: v[e] for c, v in q.err.items()}, fired={c: v[e] for c, v in q.fired.items()},
                           lam={r: v[e] for r, v in q.lam.items()}, sgate=q.sgate[e], cal={}, H=q.H[e], borrow=q.borrow[e],
                           h=q.h[e])


# ------------------------------------------------------------------------------------------------------------ loading
def load(d: str, seeds: Sequence[int] = SEEDS, ids=None) -> Dict[str, Dict[tuple, SimpleNamespace]]:
    """{part: {(seed, K): run}} of every run, checked (module text); 1-D: K = None."""
    want = runs(seeds, ids)
    miss = [n for n in want.values() if not (Path(d) / f"{n}.json").is_file()]
    if miss:
        _fail(f"{len(miss)} of {len(want)} runs missing in {d}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out: Dict[str, Dict[tuple, SimpleNamespace]] = {}
    seen: Dict[tuple, str] = {}
    for (p, s, k), n in want.items():
        try:
            js = json.loads((Path(d) / f"{n}.json").read_text(encoding="utf-8"))
        except ValueError as e:                  # a truncated or damaged file
            _fail(f"{n}.json is not readable JSON: {e}")
        if p in ARMS:
            bad = check_plant(js, p, s, k) or contents_plant(js, p, s)
            if not bad:
                a = _plant_arrays(js)
                bad = identities(*a) or calib_identity(js) or errors_plant(js)
                key = a[0]["flat"].tobytes()
        else:
            bad = check_1d(js, p, s) or S6.layout_1d(js)
            if not bad:
                x = queries_1d(js)
                e = x.elig
                bad = contents_1d(x) or identities(*({r: v[e] for r, v in y.items()} for y in (x.err, x.fired, x.hmass,
                                                                                               x.lam, x.est))) or errors_1d(x)
                key = x.err["flat"].tobytes()
        if bad:
            _fail(f"{n}.json is not that run: " + "; ".join(bad))
        o = seen.setdefault((p, key), n)
        if o != n:
            _fail(f"{o} and {n} are the same stream")
        out.setdefault(p, {})[(s, k)] = read_plant(js) if p in ARMS else read_1d(x)
    recur = tuple(p for p in SET1 if any(q.rev.any() for q in out[p].values()))
    if recur != RECUR1:
        _fail(f"the 1-D settings with revisits are {' '.join(recur) or 'none'}, not {' '.join(RECUR1)} (reading 2's settings)")
    return out


# ------------------------------------------------------------------------------------------------------------ measures
_mean, per_seed, over, vmask = S6._mean, S6.per_seed, S6.over, S6.vmask
NS = tuple(str(i) for i in range(1, HORIZON + 1)) + ("early",)


def _nmask(q, n: str) -> np.ndarray:
    return q.n <= EARLY if n == "early" else q.n == int(n)


def counts(qs, mask) -> dict:
    """Pooled counts over the runs qs of the masked queries (module text, "veto counts"): eligible, H, borrow, blocked and, of
    the blocked, lost / avoided / tie; also lam < 1/5 (h < 0) and |lam - 1/3| < 1e-9 where H."""
    out = dict(eligible=0, H=0, borrow=0, blocked=0, lost=0, avoided=0, tie=0, h_neg=0, edge=0)
    for q in qs:
        m = mask(q)
        bl = m & q.H & ~q.borrow
        d = untie(q.err[REF] - q.err["flat"])
        lam = q.lam[LAM]
        for k, v in (("eligible", m), ("H", m & q.H), ("borrow", m & q.borrow), ("blocked", bl), ("lost", bl & (d < 0.0)),
                     ("avoided", bl & (d > 0.0)), ("tie", bl & (d == 0.0)), ("h_neg", m & q.H & (lam < 1.0 / 5.0)),
                     ("edge", m & q.H & (np.abs(lam - LAM_CUT) < 1e-9))):
            out[k] += int(v.sum())
    return out


def veto_counts(X: Dict[tuple, SimpleNamespace]) -> dict:
    """{visit: {n: counts}}, n = "1".."6" and "early", pooled over every run."""
    return {vis: {n: counts(X.values(), lambda q, n=n, vis=vis: _nmask(q, n) & vmask(q, vis)) for n in NS} for vis in ("first", "rev")}


def veto_levels(X: Dict[tuple, SimpleNamespace]) -> dict:
    """(PlantSim) {level: {visit: counts}} at early queries, pooled over every run."""
    return {str(lv): {vis: counts(X.values(), lambda q, lv=lv, vis=vis: (q.n <= EARLY) & vmask(q, vis) & (q.lev == lv))
                      for vis in ("first", "rev")} for lv in LEVELS}


def lost(X: Dict[tuple, SimpleNamespace]) -> dict:
    """(early, per visit) the mean over the queries of [blocked] max(err flat - err original, 0) (lost) and of [blocked]
    max(err original - err flat, 0) (avoided), per run, seed means, mean over the seeds; net = lost - avoided."""
    out = {}
    for vis in VIS:
        v = {"lost": {}, "avoided": {}}
        for k, q in X.items():
            m = (q.n <= EARLY) & vmask(q, vis)
            bl = (q.H & ~q.borrow)[m]
            d = untie(q.err[REF] - q.err["flat"])[m]
            v["lost"][k] = float(np.mean(bl * np.maximum(-d, 0.0))) if m.any() else NAN
            v["avoided"][k] = float(np.mean(bl * np.maximum(d, 0.0))) if m.any() else NAN
        out[vis] = {w: dict(mean=over(per_seed(x)), seeds=per_seed(x)) for w, x in v.items()}
        out[vis]["net"] = out[vis]["lost"]["mean"] - out[vis]["avoided"]["mean"]
    return out


def weight_of(q: SimpleNamespace, row: str) -> np.ndarray:
    """The history weight of a row of WROWS at every query of a run (module text, "history weights")."""
    return {WROWS[0]: q.borrow.astype(float), WROWS[1]: q.h, WROWS[2]: q.lam[LAM], WROWS[3]: q.lam[PMIX],
            WROWS[4]: q.sgate}[row]


def weights(X: Dict[tuple, SimpleNamespace]) -> dict:
    """{scope: {row: {visit: dict(mean, share, seeds, share_seeds, events, queries, q25, median, q75)}}} at early queries (a
    weight below 0, h only, as 0): mean and share above 1/2 per run, seed means, mean over the seeds; events (above 1/2),
    queries and the quartiles (numpy's linear interpolation) of the queries pooled over every run."""
    out = {}
    for sc in WSCOPES:
        out[sc] = {}
        for row in WROWS:
            out[sc][row] = {}
            for vis in ("first", "rev"):
                mv, sh, pool = {}, {}, []
                for k, q in X.items():
                    m = (q.n <= EARLY) & vmask(q, vis) & (q.H if sc == "H exists" else True)
                    x = np.maximum(weight_of(q, row)[m], 0.0)
                    mv[k] = _mean(x) if m.any() else NAN
                    sh[k] = _mean((x > 0.5).astype(float)) if m.any() else NAN
                    pool.append(x)
                x = np.concatenate(pool)
                qs = np.quantile(x, (0.25, 0.5, 0.75)) if x.size else np.full(3, NAN)
                out[sc][row][vis] = dict(mean=over(per_seed(mv)), share=over(per_seed(sh)), seeds=per_seed(mv),
                                         share_seeds=per_seed(sh), events=int((x > 0.5).sum()), queries=int(x.size),
                                         q25=float(qs[0]), median=float(qs[1]), q75=float(qs[2]))
    return out


def measures(X: Dict[tuple, SimpleNamespace], plant: bool) -> dict:
    out = dict(cells={c: S6.measure(X, c) for c in CELLS}, pairs={f"{a} - {b}": S6.paired(X, a, b) for a, b in PAIRS},
               ntr={c: S6.ntr(X, c) for c in CELLS if c != "flat"}, firing={c: S6.firing(X, c) for c in CELLS if c != "flat"},
               veto=dict(by_n=veto_counts(X), lost=lost(X), weights=weights(X)))
    if plant:
        out["levels"] = {str(lv): {c: S6.measure(X, c, lv) for c in CELLS} for lv in LEVELS}
        out["calib"] = {c: S6.calibration(X, c) for c in CAL_CELLS}
        out["veto"]["by_level"] = veto_levels(X)
    return out


# ------------------------------------------------------------------------------------------------------------ readings
cond = S6.cond


def first_ratio_cond(M: dict, reading: str, settings: Sequence[str]) -> list:
    return [cond(reading, k, "first ratio of the veto", M[k]["cells"][VETO]["first"]["ratio"], "<=", LIMITS["first"])
            for k in settings]


def gain_cond(M: dict, reading: str, settings: Sequence[str]) -> list:
    return [cond(reading, k, "revisit gain of the veto against (2/3) max(0, gain of (0.45, 0.02))",
                 M[k]["cells"][VETO]["gain"], ">=", LIMITS["gain"] * max(0.0, M[k]["cells"][ORIGINAL]["gain"]))
            for k in settings]


def reading3(M: dict) -> list:
    """Mean first ratio over R4 and P4 at least 0.01 below (0.45, 0.25)'s, and lower in at least two seeds."""
    m = {c: float(np.mean([M[k]["cells"][c]["first"]["ratio"] for k in FOUR])) for c in (VETO, REF)}
    seeds = sorted(M[FOUR[0]]["cells"][VETO]["first"]["ratio_seeds"])
    ms = {c: {s: float(np.mean([M[k]["cells"][c]["first"]["ratio_seeds"][s] for k in FOUR])) for s in seeds}
          for c in (VETO, REF)}
    low = sum(Z.lt(ms[VETO][s], ms[REF][s]) for s in seeds)
    return [dict(cond("3", "R4 + P4", "mean first ratio of the veto against that of (0.45, 0.25) - 0.01", m[VETO], "<=",
                      m[REF] - LIMITS["margin"]), ref=m[REF]),
            dict(cond("3", "R4 + P4", "seeds where the mean first ratio of the veto is lower than that of (0.45, 0.25)",
                      low, ">=", LIMITS["seeds"]), seeds=ms)]


def reading4(C: dict) -> list:
    """Real replay coverage (theta* < 30, all visits, n <= 6) at most 0.02 below (0.45, 0.25)'s at each batch size."""
    cv = lambda k, c: C[k][c]["theta* < 30"]["all"]["cov"]
    return [dict(cond("4", k, "coverage of the veto against that of (0.45, 0.25) - 0.02", cv(k, VETO), ">=",
                      cv(k, REF) - LIMITS["cov"]), ref=cv(k, REF)) for k in REPLAY]


def readings(MP: dict, M1: dict) -> dict:
    """The PlantSim readings 1-4 and the verdict; the 1-D readings of general adoption and the statement.
    MP[arm] and M1[setting] = measures(...)."""
    plant = (first_ratio_cond(MP, "1", REAL) + gain_cond(MP, "2", REPLAY) + reading3(MP)
             + reading4({k: MP[k]["calib"] for k in REPLAY}))
    keep = all(c["met"] for c in plant)
    r8 = {c: float(np.mean([M1[k]["cells"][c]["all"]["ratio"] for k in SET1])) for c in (VETO, REF)}
    port = (first_ratio_cond(M1, "1-D 1", SET1) + gain_cond(M1, "1-D 2", RECUR1)
            + [dict(cond("1-D 3", "eight settings", "mean early MAE ratio (all visits) of the veto against that of (0.45, 0.25)",
                         r8[VETO], "<", r8[REF]), ref=r8[REF])])
    one_d_met = all(c["met"] for c in port)          # the 1-D conditions, whatever PlantSim's verdict
    statement = (("the veto may be adopted generally (PlantSim and the 1-D settings)" if one_d_met else
                  "the veto for PlantSim only; elsewhere eps 0.45, W 0.25 without the veto stays") if keep else
                 "eps 0.45, W 0.25 without the veto stays (PlantSim dropped the veto; the 1-D readings have no role)")
    failed = list(dict.fromkeys(f"{c['reading']} {c['setting']}" for c in plant if not c["met"]))      # reading 3 named once
    return dict(plant=plant, verdict=KEEP if keep else DROP, failed=failed, adoption=port, one_d_met=one_d_met,
                adopt_generally=keep and one_d_met, statement=statement)


def first_mae(X: Dict[tuple, SimpleNamespace], cell: str, m=None) -> Dict[int, float]:
    """{seed: early first-visit MAE of a cell, mean over the seed's runs} on the queries m(q) (None: all)."""
    return per_seed({k: _mean(q.err[cell][(q.n <= EARLY) & ~q.rev & (True if m is None else m(q))]) for k, q in X.items()})


def reading3_levels(XP: Dict[str, Dict[tuple, SimpleNamespace]]) -> dict:
    """Reading 3 by level beside reading 3 (diagnostic, no role; module text): the improvement and its parts by level and of 30
    min's first batch (value: mean over R4 and P4, arms, share of the improvement); reading 3 with 30 min left out."""
    def part(m) -> dict:
        arms = {}
        for a in FOUR:
            v = {}
            for k, q in XP[a].items():
                e = (q.n <= EARLY) & ~q.rev
                v[k] = float(np.sum((q.err[REF] - q.err[VETO])[e & m(q)]) / e.sum()) if e.any() else NAN
            arms[a] = over(per_seed(v)) / over(first_mae(XP[a], "flat"))
        return dict(value=float(np.mean(list(arms.values()))), arms=arms)
    total = part(lambda q: np.ones(len(q.n), bool))
    rows = {f"{lv} min": part(lambda q, lv=lv: q.lev == lv) for lv in LEVELS}
    rows[f"{EDGE} min, n = 1"] = part(lambda q: (q.lev == EDGE) & (q.n == 1))
    for x in list(rows.values()) + [total]:
        x["share"] = x["value"] / total["value"] if total["value"] else NAN
    ratio, rs = {c: {} for c in (VETO, REF)}, {c: {} for c in (VETO, REF)}
    for a in FOUR:
        f = first_mae(XP[a], "flat", lambda q: q.lev != EDGE)
        for c in (VETO, REF):
            x = first_mae(XP[a], c, lambda q: q.lev != EDGE)
            ratio[c][a] = over(x) / over(f) if over(f) else NAN
            rs[c][a] = {s: x[s] / f[s] if f[s] else NAN for s in x}
    m = {c: float(np.mean(list(ratio[c].values()))) for c in (VETO, REF)}
    ss = sorted(rs[VETO][FOUR[0]])
    ms = {c: {s: float(np.mean([rs[c][a][s] for a in FOUR])) for s in ss} for c in (VETO, REF)}
    return dict(role="diagnostic, no role: the frozen all-level reading 3 decides", improvement=total, levels=rows,
                without_30=dict(ratio=ratio, mean=m, margin=m[REF] - m[VETO], seeds=ms,
                                margin_seeds={s: ms[REF][s] - ms[VETO][s] for s in ss},
                                lower=int(sum(Z.lt(ms[VETO][s], ms[REF][s]) for s in ss))))


# ------------------------------------------------------------------------------------------------------------ output
sg, seeds_txt, rate, title = S6.sg, S6.seeds_txt, S6.rate, S6.title


def cnt(x: dict) -> str:
    """borrow / blocked (lost) of a counts dict; '-' without a query."""
    return f"{x['borrow']} / {x['blocked']} ({x['lost']})" if x["eligible"] else "-"


def share(x: dict) -> str:
    """mean / share above 1/2 (events/queries) of a history weight; '-' without a query."""
    return f"{f4(x['mean'])} / {f4(x['share'])} ({x['events']}/{x['queries']})" if x["queries"] else "-"


def quart(x: dict) -> str:
    """q25 / median / q75 of a history weight (the queries counted in share); '-' without a query."""
    return f"{f4(x['q25'])} / {f4(x['median'])} / {f4(x['q75'])}" if x["queries"] else "-"


def pct(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{100.0 * v:.1f}%"


def reading3_md(L3: dict) -> list:
    """The lines of reading 3 by level (reading3_levels)."""
    d6 = lambda v: "-" if v is None or not math.isfinite(v) else f"{v:+.6f}"
    w, t = L3["without_30"], L3["improvement"]
    md = ["### Reading 3 by level (diagnostic, no role: the frozen all-level reading 3 decides)", "",
          f"The improvement of reading 3, mean over R4 and P4 of [first ratio of (0.45, 0.25) - first ratio of the veto] = "
          f"{d6(t['value'])}, as a sum over the levels: per run, the sum over the level's early first-visit queries of "
          "[err (0.45, 0.25) - err veto] (not 0 only where the veto blocks a match: original's error - flat's), over the run's "
          "number of early first-visit queries; seed means, over the seeds, over the arm's flat first MAE; the mean over R4 and "
          f"P4. {EDGE} min, n = 1: the queries after the first batch of the {EDGE} min segments (part of the {EDGE} min row)."]
    md += table(["level"] + list(FOUR) + ["mean", "share of the improvement"],
                [[k] + [d6(x["arms"][a]) for a in FOUR] + [d6(x["value"]), pct(x["share"])]
                 for k, x in list(L3["levels"].items()) + [("all levels", t)]])
    md += [f"With {EDGE} min left out (theta* < {EDGE}: every first MAE, flat's included): mean first ratio over R4 and P4 veto "
           f"{f4(w['mean'][VETO])}, (0.45, 0.25) {f4(w['mean'][REF])}; margin {d6(w['margin'])} (reading 3 asks at least "
           f"{LIMITS['margin']:g}; here no role); per seed margins " + ", ".join(d6(v) for v in w["margin_seeds"].values())
           + f"; the veto's lower in {w['lower']} of {len(w['margin_seeds'])} seeds. Per arm (veto / (0.45, 0.25)): "
           + "; ".join(f"{a} {f4(w['ratio'][VETO][a])} / {f4(w['ratio'][REF][a])}" for a in FOUR) + ".", ""]
    return md


def tables(MP: dict, M1: dict, R: dict, L3: dict, dev: str, nruns: int, seeds: Sequence[int]) -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.8: the predictive-evidence veto on borrowing", "",
          (f"**{dev}** " if dev else "") + f"{nruns} runs, stream seeds {', '.join(map(str, seeds))}. Specification "
          "docs/notes/v58_spec.md; definitions calib/recall/summarize_v58.py. One configuration: the W = 0.25 tuned file, eps = 0.45 "
          "retrieval. veto = original's value (estimate and saved posterior) where original fires and lam of mix:log:0 > 1/3, else "
          "flat's; lam = Z(R_n) / (Z(R_n) + Z(U)) (lambda_0 = 1/2), so lam > 1/3 <=> log Z(R_n) - log Z(U) > log(1/2) <=> posterior "
          "history mass h = (5 lam - 1) / (4 lam) > 1/2. Screening evidence: fresh redraws of reused PlantSim rows, fresh seeds of "
          "the 1-D generator.", "",
          "| cell | from | role |", "|---|---|---|"]
    md += [f"| {c} | {r or 'original if it fires and lam of mix:log:0 > 1/3, else flat'} | {ROLE[c]} |" for c, r in CELLS.items()]
    md += ["", "## Readings (PlantSim)", "",
           f"Verdict: **{R['verdict']}**" + (f" (failing: {', '.join(R['failed'])})" if R["failed"] else "") + ". "
           "The synthetic-response arms, mix:log:0, sgate:8 and pmix:1 cannot rescue a failure."]
    num = lambda c, x: f"{x:.0f}" if "seeds" in c else f4(x)          # the count of seeds of reading 3 as a count
    md += table(["reading", "setting", "what", "value", "limit", "met"],
                [[c["reading"], c["setting"], c["what"], num(c, c["value"]), f"{c['op']} {num(c, c['limit'])}", yn[c["met"]]]
                 for c in R["plant"]])
    x = next(c["seeds"] for c in R["plant"] if "seeds" in c)
    md += ["Reading 3 per seed (mean first ratio over R4 and P4): veto " + ", ".join(f4(v) for v in x[VETO].values())
           + "; (0.45, 0.25) " + ", ".join(f4(v) for v in x[REF].values()) + ".", ""]
    md += reading3_md(L3)
    md += ["## General adoption (1-D readings; they count only with a PlantSim keep)", "",
           f"1-D conditions met: **{yn[R['one_d_met']]}**. Adopt generally (PlantSim keeps the veto and the 1-D conditions are "
           f"met): **{yn[R['adopt_generally']]}**. Statement: **{R['statement']}**."]
    md += table(["reading", "setting", "what", "value", "limit", "met"],
                [[c["reading"], c["setting"], c["what"], f4(c["value"]), f"{c['op']} {f4(c['limit'])}", yn[c["met"]]]
                 for c in R["adoption"]])
    parts = [(k, MP[k]) for k in ARMS] + [(k, M1[k]) for k in SET1]
    md += ["## Early MAE (n <= 3) by cell", "",
           "MAE first / rev / all: seed means; ratio = cell / flat (per seed in brackets); gain = MAE rev (flat) - MAE rev (cell). "
           + NOTE]
    for k, M in parts:
        rows = []
        for c in CELLS:
            m = M["cells"][c]
            rows.append([c, f4(m["first"]["mae"]), f"{f4(m['first']['ratio'])} ({seeds_txt(m['first']['ratio_seeds'])})",
                         f4(m["rev"]["mae"]), sg(m["gain"]), f4(m["all"]["mae"]), f4(m["all"]["ratio"])])
        md += [f"### {title(k)}"] + table(["cell", "MAE first", "first ratio (seeds)", "MAE rev", "gain", "MAE all", "all ratio"], rows)
    md += ["## Paired differences of the early MAE: veto minus flat, (0.45, 0.02), (0.45, 0.25)", "",
           "Per run, seed means, mean over the seeds [95% t interval] sign-flip p (seed values); negative = the veto has the smaller "
           "error."]
    md += table(["setting", "pair", "first visits", "revisits", "all visits"],
                [[k, pr] + [dcell(M["pairs"][pr][v]) for v in VIS] for k, M in parts for pr in M["pairs"]])
    md += ["## Negative transfer: NTR_0 / NTR_0.02 / positive excess (early queries, Delta = cell - flat)", "",
           "Shares to 4 decimals (seed means) with (events/queries) pooled over every run; excess = mean max(Delta, 0) in the error's "
           "units (PlantSim minutes, 1-D theta units). " + NOTE]
    md += table(["setting", "cell", "first visits", "revisits", "all visits"],
                [[k, c] + [" / ".join((rate(x["ntr0"]), rate(x["ntr02"]), f4(x["excess"]["mean"])))
                           for x in (M["ntr"][c][v] for v in VIS)] for k, M in parts for c in M["ntr"]])
    md += ["## Firing by n (share of queries that borrow)", "",
           "Shares to 4 decimals (seed means) with (queries that borrow/queries) pooled over every run. sgate:8 borrows at every "
           "query (its weight is its lambda). " + NOTE]
    md += table(["setting", "cell", "visit"] + [f"n = {n}" if n != "early" else "n <= 3" for n in NS],
                [[k, c, v] + [rate(M["firing"][c][v][n]) for n in NS] for k, M in parts for c in M["firing"] for v in ("first", "rev")])
    md += ["## Veto counts by n: borrows / blocked (of them lost beneficial matches)", "",
           "Pooled over every run. blocked = original fires (H_n exists) and lam <= 1/3; lost = blocked where original's error is "
           "below flat's by more than 1e-9 (borrowing would have helped)."]
    md += table(["setting", "visit"] + [f"n = {n}" if n != "early" else "n <= 3" for n in NS],
                [[k, v] + [cnt(M["veto"]["by_n"][v][n]) for n in NS] for k, M in parts for v in ("first", "rev")])
    md += ["## Blocked early queries: lost beneficial matches and avoided harm", "",
           "Early queries (n <= 3), pooled counts: eligible, H_n exists, borrows, blocked = lost + avoided + ties; lam < 1/5 (h < 0: "
           "Monte Carlo error of the two evidence estimates) and |lam - 1/3| < 1e-9 among H. lost / avoided = mean over the queries "
           "of [blocked] max(err flat - err original, 0) / of [blocked] max(err original - err flat, 0) (seed means; units of the "
           "error); net = lost - avoided = MAE(veto) - MAE((0.45, 0.25))."]
    rows = []
    for k, M in parts:
        for v in ("first", "rev"):
            c, L = M["veto"]["by_n"][v]["early"], M["veto"]["lost"][v]
            rows.append([k, v, str(c["eligible"]), str(c["H"]), str(c["borrow"]), str(c["blocked"]), str(c["lost"]),
                         str(c["avoided"]), str(c["tie"]), str(c["h_neg"]), str(c["edge"]), f4(L["lost"]["mean"]),
                         f4(L["avoided"]["mean"]), sg(L["net"])])
    md += table(["setting", "visit", "queries", "H", "borrows", "blocked", "lost", "avoided", "ties", "lam < 1/5", "lam = 1/3",
                 "lost MAE", "avoided MAE", "net"], rows)
    md += ["## Veto counts by level (PlantSim, early): borrows / blocked (lost)", "", "first visits / revisits; '-' = no such query."]
    md += table(["arm"] + [f"{lv} min" for lv in LEVELS],
                [[k] + [" / ".join(cnt(M["veto"]["by_level"][str(lv)][v]) for v in ("first", "rev")) for lv in LEVELS]
                 for k, M in parts if k in ARMS])
    md += ["## History weights at early queries (n <= 3): mean / share above 1/2 (events/queries); q25 / median / q75", "",
           "veto: weight on R_n's posterior = 1 where it borrows, else 0; veto score h = 1 - W Z(U) / Z(R) = (5 lam - 1) / (4 lam) "
           "(the posterior history mass it thresholds at 1/2; 0 without H, below 0 counted as 0); mix:log:0, pmix:1: lam, the "
           "weight of original's W = 0.25 filter in their estimate; sgate:8: its lambda, the history mass of its prior (at most "
           "0.5505). Mean and share: seed means; events / queries and the quartiles (numpy's linear interpolation): the queries "
           "pooled over every run. eligible = every early history-eligible query (a rule without history there: 0); H exists = the "
           "queries where original fires. " + NOTE]
    md += table(["setting", "weight", "visit", "eligible: mean / share (events/queries)", "eligible: q25 / median / q75",
                 "H exists: mean / share (events/queries)", "H exists: q25 / median / q75"],
                [[k, w, v] + [f(M["veto"]["weights"][sc][w][v]) for sc in WSCOPES for f in (share, quart)]
                 for k, M in parts for w in WROWS for v in ("first", "rev")])
    md += ["## Per-level harm (PlantSim): MAE(cell) - MAE(flat), early, minutes", "",
           "first visits / revisits; '-' = no such query. " + NOTE]
    md += table(["arm", "cell"] + [f"{lv} min" for lv in LEVELS],
                [[k, c] + [f"{sg(L[str(lv)][c]['harm_first'])} / {sg(-L[str(lv)][c]['gain'])}" for lv in LEVELS]
                 for k, M in parts if k in ARMS for L in (M["levels"],) for c in CELLS if c != "flat"])
    for sc in SCOPES:
        md += [f"## Calibration of the posteriors after batch t (PlantSim, n <= 6): {sc}", "",
               "coverage of the 95% interval / mean PIT / share PIT < 0.025 / share PIT > 0.975 / mean width / mean sd (minutes). "
               "(0.45, 0.02), mix:log:0 and pmix:1 have no saved posterior (dim_borrow.CALIB_RECORD)."
               + (" 30 min is the edge of the prior box (coverage 0 by construction there)." if sc == "all levels" else "")]
        md += table(["arm", "cell", "visits", "laws", "coverage / PIT / lo / hi / width / sd"],
                    [[k, c, v, str(x["n"]), " / ".join([f4(x["cov"]), f4(x["pit"]), f4(x["pit_lo"]), f4(x["pit_hi"]),
                                                        f4(x["width"]), f4(x["sd"])])]
                     for k, M in parts if k in ARMS for c in CAL_CELLS for v in VIS for x in (M["calib"][c][sc][v],)])
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 204 JSONs")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="a development set: these stream seeds")
    ap.add_argument("--ids", type=int, nargs="+", default=None, help="a development set: these split ids for every seed")
    a = ap.parse_args(argv)
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    dev = "" if a.seeds is None and a.ids is None else (
        f"DEVELOPMENT SET (seeds {' '.join(map(str, seeds))}, split ids "
        f"{' '.join(map(str, a.ids)) if a.ids else 'of the study'}): not the study's runs.")
    precheck()
    X = load(a.dir, seeds, a.ids)
    MP = {k: measures(X[k], True) for k in ARMS}
    M1 = {k: measures(X[k], False) for k in SET1}
    R, L3 = readings(MP, M1), reading3_levels({k: X[k] for k in FOUR})
    md, out = tables(MP, M1, R, L3, dev, len(runs(seeds, a.ids)), seeds), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, development=dev or None, seeds=list(seeds),
                                                        cells=dict(CELLS), lam_cut=LAM_CUT, limits=LIMITS, readings=R,
                                                        reading3_levels=L3, plantsim=MP, one_d=M1))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
