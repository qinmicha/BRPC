"""Checks of v5.8, the predictive-evidence veto on borrowing (specification docs/notes/v58_spec.md): what mix:log:0's lam is and
the cut 1/3 (exact filtering by loops, and the screens' own outputs recomputed from their particles), common random numbers of
the added rules, the launcher figs/recall/logs/s08_v58_run.sh and summarize_v58.py.  Run from the repository root:

    python -m calib.recall.test_v58                  # or the named ones: ... t_lambda_math t_readings

One line per check; exits 1 on the first failure.  Runs use seed 999 and split ids 950 and up with 64 particles (not the
study's); the summary checks use records made up here from the streams of seeds 997-999 (no screen of the study's seeds is
run)."""
from __future__ import annotations

import copy
import io
import itertools
import json
import math
import os
import re
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
from scipy.special import expit, logit, logsumexp

from . import borrow_rules as BR
from . import borrow_v52 as BV
from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import quick_theta_screen as QS
from . import summarize_v52 as S2
from . import summarize_v56 as S6
from . import summarize_v58 as S
from . import test_v53 as T3
from .test_dim_borrow import ok
from .test_dim_borrow_v52 import strip
from .test_v53 import cli, refused

V = S.V
LAUNCHER = D.ROOT / "figs/recall/logs/s08_v58_run.sh"
LEV = S.LEVELS
W25 = "--tuned " + S.TUNED
RULES0 = "flat original wflat:0.02 mix:log:0"                      # the specification's rules
RULES1 = RULES0 + " sgate:8 pmix:1"                                 # with the two comparison rules (the launcher's)
SMALL = ("--real plant1-replay --real_batch 4 --row_split both --split_id 950 --response real --seeds 999 --s2 floor "
         "--particles 64 --M_query 64 --mc_scale auto --horizon 6 --sources flat --calib")
SMALL1 = ("--seeds 999 --design H --cfg partial_share=1.0 --kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full "
          "--n_segments 14 --particles 64 --horizon 3 --steps --priors distance all flat --by_n --v44")
CUT = 1.0 / 3.0


def run1(args: str) -> dict:
    """The JSON of a 1-D screen command line (in this process)."""
    with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
        QS.main(args.split() + ["--json", f"{td}/r.json"])
        return json.loads(Path(td, "r.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ lam, exactly
def grid_filter(prior: np.ndarray, K: np.ndarray, lls: list) -> np.ndarray:
    """Exact filtering on a grid: the log predictive value log sum_theta pred(theta) exp(ll_s(theta)) of every batch s (pred
    = prior at the first batch, then the posterior moved by the transition matrix K)."""
    pred, out = prior.copy(), []
    for ll in lls:
        a = pred * np.exp(ll)
        out.append(math.log(a.sum()))
        pred = (a / a.sum()) @ K
    return np.array(out)


def exact(H: np.ndarray, U: np.ndarray, K: np.ndarray, KK: np.ndarray, lls: list, Wf: float) -> dict:
    """Exact filtering of the batches lls from R = (1 - Wf) H + Wf U, U and H, and the joint filter of (component, theta)
    started at R with the component kept by the transition: lam (logit_path from lambda_0 = 1/2 over the log predictive
    values of the filters of R and U), L = log Z(R) - log Z(U), Z(R), Z(U), Z(H), the joint filter's Z and its posterior mass
    of the history component after the last batch (KK: the transition K on each component)."""
    G = len(H)
    lr, lu, lh = (grid_filter(p, K, lls) for p in ((1.0 - Wf) * H + Wf * U, U, H))
    pj, Zj = np.concatenate([(1.0 - Wf) * H, Wf * U]), 1.0
    for ll in lls:
        a = pj * np.exp(np.concatenate([ll, ll]))
        Zj *= a.sum()
        pj = a / a.sum()
        hj = float(pj[:G].sum())
        pj = pj @ KK
    return dict(lam=float(BR.logit_path(lr, lu, BR.LAM0)[0][-1]), L=float(lr.sum() - lu.sum()), ZR=math.exp(lr.sum()),
                ZU=math.exp(lu.sum()), ZH=math.exp(lh.sum()), Zj=Zj, hj=hj)


def t_lambda_math():
    """lam of mix:log:0 (borrow_rules.logit_path from lambda_0 = 1/2 over the two filters' log predictive values) with exact
    filtering on a grid, against the joint filter of (component, theta): lam = Z(R) / (Z(R) + Z(U)); the posterior history mass
    of R = (1 - W) H + W U is 1 - W Z(U) / Z(R) = (5 lam - 1) / (4 lam), not lam; h > 1/2 <=> log Z(R) - log Z(U) > log(1/2)
    <=> lam > 1/3 (W = 1/4; generally lam > 2 W / (1 + 2 W)); at the cut: the evidence scaled so that lam = 1/3 -+ 1e-7."""
    G = 241
    th = np.linspace(0.0, 3.0, G)
    q, hz = 0.05, 0.02                                   # the fuser's random walk and reset hazard ([0, 3] box)
    K = np.exp(-0.5 * ((th[None, :] - th[:, None]) / q) ** 2)
    K = (1.0 - hz) * K / K.sum(1, keepdims=True) + hz / G
    U = np.full(G, 1.0 / G)
    KK = np.block([[K, np.zeros_like(K)], [np.zeros_like(K), K]])
    rng = np.random.default_rng(58)
    bad, near, gap, lo = [], 0, 0.0, 1.0
    for trial in range(300):
        c = rng.uniform(0.2, 2.8, 3)
        H = sum(np.exp(-0.5 * ((th - x) / rng.uniform(0.05, 0.3)) ** 2) for x in c)
        H /= H.sum()
        star = rng.uniform(0.2, 2.8)
        lls = []
        for s in range(int(rng.integers(1, 7))):
            x = rng.random(int(rng.integers(2, 12)))
            y = BV.ysim(x, [star])[0] + rng.normal(0, 0.2, len(x))
            a = rng.uniform(0.05, 1.0) * (0.02 if trial % 3 == 0 else 1.0)     # weak evidence too
            lls.append(a * (-0.5 * ((y[None, :] - BV.ysim(x, th)) ** 2).sum(1) / 0.04))
        for Wf in (0.25, 0.02, 0.1, 0.5):
            e = exact(H, U, K, KK, lls, Wf)
            lam, L, ZR, ZU, ZH, hj = (e[k] for k in ("lam", "L", "ZR", "ZU", "ZH", "hj"))
            hform = 1.0 - Wf * ZU / ZR
            if not (abs(ZR - ((1.0 - Wf) * ZH + Wf * ZU)) <= 1e-9 * ZR and abs(e["Zj"] - ZR) <= 1e-9 * ZR
                    and abs(hj - hform) <= 1e-9 and abs(lam - ZR / (ZR + ZU)) <= 1e-12 and lam >= Wf / (1.0 + Wf) - 1e-12
                    and (hj > 0.5) == (L > math.log(2.0 * Wf)) == (lam > 2.0 * Wf / (1.0 + 2.0 * Wf))):
                bad.append(f"trial {trial} W {Wf}: Z {ZR} / {(1 - Wf) * ZH + Wf * ZU} / {e['Zj']}, h {hj} / {hform}, lam {lam}")
            if Wf == 0.25:
                if not (abs(float(S.h_of(lam)) - hj) <= 1e-9 and (hj > 0.5) == (lam > S.LAM_CUT)
                        and (L > math.log(0.5)) == (lam > CUT)):
                    bad.append(f"trial {trial}: h_of {float(S.h_of(lam))} / {hj}, lam {lam}, L {L}")
                gap, lo = max(gap, abs(lam - hj)), min(lo, lam)
                if lam < CUT - 1e-6:                     # lam = 1/2 without evidence: scale the evidence to the cut
                    for tgt in (CUT - 1e-7, CUT + 1e-7):
                        a, b = 0.0, 1.0
                        for _ in range(60):
                            m = 0.5 * (a + b)
                            a, b = (m, b) if exact(H, U, K, KK, [m * v for v in lls], Wf)["lam"] > tgt else (a, m)
                        z = exact(H, U, K, KK, [b * v for v in lls], Wf)
                        if not (abs(z["lam"] - tgt) < 5e-8 and (z["hj"] > 0.5) == (z["L"] > math.log(0.5)) == (z["lam"] > CUT)
                                == (tgt > CUT) and abs(float(S.h_of(z["lam"])) - z["hj"]) <= 1e-9):
                            bad.append(f"trial {trial} at the cut {tgt}: lam {z['lam']}, h {z['hj']}, L {z['L']}")
                        near += 1
    ok("exact filtering (300 random laws, batches, tempering; W 0.25, 0.02, 0.1, 0.5): Z(R) = (1 - W) Z(H) + W Z(U) = the joint "
       "filter's; lam = Z(R) / (Z(R) + Z(U)) >= W / (1 + W); the joint filter's history mass = 1 - W Z(U) / Z(R); h > 1/2 <=> "
       "log Z(R) - log Z(U) > log(2 W) <=> lam > 2 W / (1 + 2 W)", not bad, "; ".join(bad[:2]))
    ok(f"... W = 1/4: summarize_v58.h_of = (5 lam - 1) / (4 lam) = the history mass and the cut 1/3 (LAM_CUT), also at the cut "
       f"({near} cases with the evidence scaled to lam = 1/3 -+ 1e-7: below blocks, h < 1/2; above borrows, h > 1/2); the lowest "
       f"lam {lo:.4f} >= 1/5", S.LAM_CUT == CUT and near >= 20 and lo >= 0.2 - 1e-12)
    ok(f"... lam is not the posterior history mass (they differ by up to {gap:.3f}); they meet at 1/3 <-> 1/2 and at 1",
       gap > 0.1 and abs(float(S.h_of(CUT)) - 0.5) < 1e-15 and float(S.h_of(1.0)) == 1.0 and abs(float(S.h_of(0.2))) < 1e-15)


# ------------------------------------------------------------------------------------------------ lam in the screens' outputs
def capture_plant(args: str) -> tuple:
    """(record, queries) of a dim_screen run whose filters keep their particle sets: per query (order of the record) n, tau,
    t, the selection g and ents, and every filter run (flat only?, wf, history batches, weights, pf, output)."""
    qs, runs_ = [], []
    run0, query0, nh0 = B.Borrow.run, B.Borrow.query, B.Borrow.no_history

    def run(self, cache, pf, a, w, flat_only, tau, t, wf=None):
        self.trace = True
        out = run0(self, cache, pf, a, w, flat_only, tau, t, wf=wf)
        runs_.append((bool(flat_only or len(a) == 0), wf, np.asarray(a, int).copy(), np.asarray(w, float).copy(), pf, tau, t, out))
        return out

    def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
        start = len(runs_)
        r = query0(self, fusers, ents, n, tau, t, D2, g, same, th_star_t)
        qs.append(dict(n=n, tau=tau, t=t, g=g, ents=np.asarray(ents, int).copy(), runs=runs_[start:]))
        return r

    def no_history(self, *a, **k):
        start = len(runs_)
        r = nh0(self, *a, **k)
        del runs_[start:]
        return r
    B.Borrow.run, B.Borrow.query, B.Borrow.no_history = run, query, no_history
    try:
        rec, _ = cli(args)
    finally:
        B.Borrow.run, B.Borrow.query, B.Borrow.no_history = run0, query0, nh0
    return rec, qs


def log_z(pf, tau: int, trace: list) -> float:
    """sum_s log mean_i exp(ll_s(theta_i)) over a filter's particle sets (s = tau, tau + 1, ...), recomputed with the fuser's
    log likelihood (a batch without data: 0)."""
    return float(sum(0.0 if pf.data[tau + j] is None else logsumexp(pf.loglik(tau + j, th)) - math.log(len(th))
                     for j, th in enumerate(trace)))


def t_lambda_real():
    """The screens' own lam of mix:log:0, recomputed from the particles of the two filters (PlantSim: dim_borrow; 1-D:
    borrow_v52): lam = expit(log Z(R_n) - log Z(U)) at every query, R_n's filter = original's, the cut equivalent on every
    query; the summary's veto on those records = the veto by loops (errors, intervals, PIT; 1-D: frozen after n = 6)."""
    rec, qs = capture_plant(f"{SMALL} {W25} --borrow {RULES1}")
    Rr, C = rec["borrow"]["res"][V], rec["borrow"]["calib"]["res"][V]
    bad, kinds = [], set()
    for i, x in enumerate(qs):
        loc = [r for r in x["runs"] if r[0]]
        lam = Rr[S.LAM]["lam"][i]
        if not x["g"]:
            kinds.add("no H")
            if lam != 0.0 or Rr["original"]["fired"][i]:
                bad.append(f"query {i}: lam {lam} without a selection")
            continue
        a, w = x["ents"][x["g"]["pos"]], np.asarray(x["g"]["w"], float)
        rec_ = [r for r in x["runs"] if not r[0] and r[1] is None and np.array_equal(r[2], a) and np.array_equal(r[3], w)]
        pf, tau = rec_[0][4], x["tau"]
        L = log_z(pf, tau, rec_[0][7]["trace"]) - log_z(pf, tau, loc[0][7]["trace"])
        h = 1.0 - 0.25 * math.exp(min(-L, 700.0))
        kinds.add("borrow" if lam > CUT else "blocked")
        if not (len(rec_[0][7]["trace"]) == x["n"] and abs(lam - float(expit(L))) <= 1e-12
                and (not 1e-6 < lam < 1 - 1e-6 or abs(float(logit(lam)) - L) <= 1e-7)
                and (lam > CUT) == (L > math.log(0.5)) == (h > 0.5) and abs(float(S.h_of(lam)) - h) <= 1e-9 * max(1.0, abs(h))
                and Rr["original"]["est"][i] == list(rec_[0][7]["est"])):
            bad.append(f"query {i}: lam {lam} recomputed {float(expit(L))} (L {L}), h {h}")
    ok(f"PlantSim (R4, 64 particles, {len(qs)} queries): lam of mix:log:0 = expit(sum_s log mean exp ll of original's filter - "
       "the same of flat's), from the particles of each step (n steps at the query n); original's estimate is that filter's; "
       "lam > 1/3 <=> log Z(R) - log Z(U) > log(1/2) <=> h > 1/2 at every query", not bad and kinds == {"borrow", "blocked", "no H"}
       and len(qs) == len(Rr[S.LAM]["lam"]), "; ".join(bad[:3]) + f" {sorted(kinds)}")
    bad = S.contents_plant(rec, "R4", 999) + S.identities(*S._plant_arrays(rec)) + S.calib_identity(rec)
    q = S.read_plant(rec)
    for i in range(len(qs)):
        b = Rr["original"]["fired"][i] and Rr[S.LAM]["lam"][i] > CUT
        src = "original" if b else "flat"
        if not (q.borrow[i] == b and q.err[S.VETO][i] == Rr[src]["mae"][i]
                and all(q.cal[S.VETO][k][i] == C[src][k][i] for k in B.CALIB_KEYS)):
            bad.append(f"query {i}")
    ok("... the record passes the summary's contents and identities; its veto (error, interval, PIT, coverage) = original's "
       "where it fires and lam > 1/3, else flat's, by loops", not bad and q.borrow.any() and (q.H & ~q.borrow).any(),
       "; ".join(bad[:3]))
    # 1-D
    calls, fl = [], []
    lam0, asm0 = BV.lam_at, BV.Filt._assimilate

    def lam_at(q_, u, j):
        r = lam0(q_, u, j)
        if u.mix[0] == "log":
            calls.append((u.f, q_.runs.local(), j, r[0]))
        return r

    def assimilate(self, th):
        self.__dict__.setdefault("trace_", []).append(np.array(th, float).copy())
        return asm0(self, th)
    BV.lam_at, BV.Filt._assimilate = lam_at, assimilate
    try:
        js = run1(f"{SMALL1} {W25} --borrow {RULES1}")
    finally:
        BV.lam_at, BV.Filt._assimilate = lam0, asm0
    recs = [r for st in js["streams"] for r in st["borrow"]]
    fired = [r[S.LAM]["lam"] for r in recs if r[S.LAM]["fired"]]
    bad = []
    for f, loc, j, lam in calls:
        pf, tau = f.c.pf, f.s - len(f.trace_) + 1
        L = log_z(pf, tau, f.trace_[:j + 1]) - log_z(pf, tau, loc.trace_[:j + 1])
        if not (abs(lam - float(expit(L))) <= 1e-12 and (lam > CUT) == (L > math.log(0.5))):
            bad.append(f"lam {lam} recomputed {float(expit(L))}")
    ok(f"1-D (P, 64 particles, {len(recs)} records, {len(calls)} with history in R_n's prior): every lam of mix:log:0 = expit("
       "log Z(R_n) - log Z(U)) recomputed from the particles of both filters (after n = 6 too: R_6's filter going on), in the "
       "order of the records; the cut equivalent", not bad and [c[3] for c in calls] == fired and len(calls) > 50,
       "; ".join(bad[:3]))
    x = S.queries_1d(js)
    e = x.elig
    bad = S6.layout_1d(js) + S.contents_1d(x) + S.identities(*({r: v[e] for r, v in y.items()}
                                                                for y in (x.err, x.fired, x.hmass, x.lam, x.est)))
    q = S.read_1d(x)
    want, cross = [], 0
    for st in js["streams"]:
        at6 = {}
        for r in st["borrow"]:
            b = r["original"]["fired"] and r[S.LAM]["lam"] > CUT
            if r["n"] == 6:
                at6[r["seg"]] = b
            elif r["n"] > 6:
                cross += b != at6[r["seg"]]
                b = at6[r["seg"]]
            if not r["no_hist"]:
                want.append((b, r["original" if b else "flat"]["err"]))
    ok(f"... the record passes the summary's layout, contents and identities; its veto = original's where it fires and lam > "
       f"1/3 at n <= 6, after n = 6 the choice of n = 6 (where lam has crossed 1/3 since: {cross} records), by loops",
       not bad and [(bool(b), v) for b, v in zip(q.borrow, q.err[S.VETO])] == want and q.borrow.any() and (q.H & ~q.borrow).any(),
       "; ".join(bad[:3]))


# ------------------------------------------------------------------------------------------------ common random numbers
def without(rec: dict, extra=("sgate:8", "pmix:1")) -> dict:
    """A record without the run times, argv, the rule list and the entries of the rules extra (PlantSim: their errors,
    posteriors and pmix_diag; 1-D: their entries in every borrow record)."""
    r = copy.deepcopy(rec)
    r.pop("argv", None)
    if "borrow" in r and isinstance(r["borrow"], dict):            # PlantSim
        b = r["borrow"]
        b.pop("rules"), b.pop("pmix_diag", None)
        for x in [b["res"][V], b["calib"]["res"][V]]:
            for k in extra:
                x.pop(k, None)
    else:                                                           # 1-D
        r["config"]["v44"].pop("borrow")
        for st in r["streams"]:
            for x in st["borrow"]:
                for k in extra:
                    x.pop(k, None)
    return strip(r)


def same(a, b) -> bool:
    """Equal as JSON (nan apart: the screens write it as null)."""
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def t_crn():
    """Adding sgate:8 and pmix:1 changes no other number of a run (common random numbers: each prior's filter has its own
    generator from the query's seed); wflat:0.02 of a W = 0.25 run = original of a W = 0.02 run, number for number; sgate:8 of
    the two runs the same (its prior does not use W); pmix:1 not (here it mixes flat with original's W = 0.25 filter, so it is not
    number for number v5.2's pmix:1, which mixed the W = 0.02 filter)."""
    a, _ = cli(f"{SMALL} {W25} --borrow {RULES0}")
    b, _ = cli(f"{SMALL} {W25} --borrow {RULES1}")
    c, _ = cli(f"{SMALL} --borrow flat original sgate:8 pmix:1")
    ok("PlantSim: with sgate:8 and pmix:1 every other number of the record unchanged (errors, estimates, lam, posteriors, "
       "entrance laws, queries, truth); they are there", same(without(a), without(b))
       and set(b["borrow"]["res"][V]) - set(a["borrow"]["res"][V]) == {"sgate:8", "pmix:1"} and "sgate:8" in b["borrow"]["calib"]["res"][V]
       and b["borrow"]["rules"] == list(S.RULES))
    ra, rc = b["borrow"]["res"][V], c["borrow"]["res"][V]
    ok("... wflat:0.02 of the W = 0.25 run = original of the W = 0.02 run (every field), and differs from W = 0.25's original",
       same(ra["wflat:0.02"], rc["original"]) and not same(ra["original"], rc["original"]) and any(ra["original"]["fired"]))
    f = np.array(ra["original"]["fired"], bool)
    est = lambda R_, r: np.array([v[0] for v in R_[r]["est"]], float)
    lp = np.array(rc["pmix:1"]["lam"], float)
    ok("... sgate:8 of the W = 0.25 run = sgate:8 of the W = 0.02 run (errors, estimates, lambda, posteriors: its prior does not "
       "use W); pmix:1 is not: here it mixes flat with original's W = 0.25 filter (history mass 0.375), in the W = 0.02 run with "
       "the W = 0.02 filter (0.49), so it is not number for number v5.2's pmix:1",
       same(ra["sgate:8"], rc["sgate:8"]) and same(b["borrow"]["calib"]["res"][V]["sgate:8"], c["borrow"]["calib"]["res"][V]["sgate:8"])
       and not same(ra["pmix:1"], rc["pmix:1"]) and np.array_equal(np.array(rc["pmix:1"]["fired"], bool), f) and f.any()
       and np.allclose(np.array(ra["pmix:1"]["hmass"], float)[f], 0.375, rtol=0, atol=1e-12)
       and np.allclose(np.array(rc["pmix:1"]["hmass"], float)[f], 0.49, rtol=0, atol=1e-12)
       and np.allclose(est(rc, "pmix:1"), (1.0 - lp) * est(rc, "flat") + lp * est(rc, "original"), rtol=0, atol=1e-9)
       and not np.allclose(est(ra, "pmix:1"), est(rc, "pmix:1"), rtol=0, atol=1e-9))
    x = run1(f"{SMALL1} {W25} --borrow {RULES0}")
    y = run1(f"{SMALL1} {W25} --borrow {RULES1}")
    z = run1(f"{SMALL1} --borrow flat original sgate:8 pmix:1")
    ok("1-D: with sgate:8 and pmix:1 every other number of every borrow record unchanged; they are there",
       same(without(x), without(y)) and all("sgate:8" in r and "pmix:1" in r for st in y["streams"] for r in st["borrow"])
       and y["config"]["v44"]["borrow"] == list(S.RULES))
    ry = [r for st in y["streams"] for r in st["borrow"]]
    rz = [r for st in z["streams"] for r in st["borrow"]]
    drop = lambda e: {k: v for k, v in e.items() if k != "acc_bins"}
    ok("... wflat:0.02 of the W = 0.25 run = original of the W = 0.02 run at every record (acc_bins apart: original's own field)",
       len(ry) == len(rz) and all(same(drop(p["wflat:0.02"]), drop(q["original"])) for p, q in zip(ry, rz))
       and any(p["original"]["fired"] for p in ry))
    mixed = lambda e, r: (1.0 - e[r]["lam"]) * e["flat"]["est"] + e[r]["lam"] * e["original"]["est"]
    ok("... 1-D: sgate:8 the same in the W = 0.02 run at every record; pmix:1 not (history mass 0.375 here, 0.49 there; each "
       "mixes flat with its own run's original)", all(same(p["sgate:8"], q["sgate:8"]) for p, q in zip(ry, rz))
       and not all(same(p["pmix:1"], q["pmix:1"]) for p, q in zip(ry, rz))
       and all(abs(p["pmix:1"]["hmass"] - 0.375) < 1e-12 and abs(q["pmix:1"]["hmass"] - 0.49) < 1e-12
               for p, q in zip(ry, rz) if p["pmix:1"]["fired"])
       and all(abs(e["pmix:1"]["est"] - mixed(e, "pmix:1")) <= 1e-9 for e in ry + rz) and any(p["pmix:1"]["fired"] for p in ry))
    emu, (z0, s0) = R.emulator(), S.minutes_line(b)
    bb, yy = copy.deepcopy(b), copy.deepcopy(y)
    rb_, fo = bb["borrow"]["res"][V], [i for i, h in enumerate(b["borrow"]["res"][V]["original"]["fired"]) if h]
    i = max(fo, key=lambda i: abs(rb_["original"]["mae"][i] - rb_["flat"]["mae"][i]))
    gap = abs(rb_["original"]["mae"][i] - rb_["flat"]["mae"][i])
    rb_["original"]["mae"][i] = rb_["flat"]["mae"][i]
    e1 = max((e for st in yy["streams"] for e in st["borrow"] if e["original"]["fired"]),
             key=lambda e: abs(e["original"]["err"] - e["flat"]["err"]))
    e1["original"]["err"] = e1["flat"]["err"]
    ok("the summary's error checks on the screens' own records: PlantSim every rule's error = |estimate - theta*| in minutes "
       "and every saved mean on minutes_line (flat's estimates to its saved means: the emulator's theta_mu + theta_sd x theta) "
       "within 2e-6; 1-D every rule's and the local error within 1e-9; flat's error in place of original's where it fires stops "
       "both", S.errors_plant(b) == [] and S.errors_1d(S.queries_1d(y)) == []
       and abs(z0 - emu.theta_mu) < 1e-5 and abs(s0 - emu.theta_sd) < 1e-5
       and S.errors_plant(bb) == ["errors of original are not |estimate - theta*|"]
       and S.errors_1d(S.queries_1d(yy)) == ["errors of original are not |estimate - theta*|"],
       f"line {z0:.7f} + {s0:.7f} theta; emulator {emu.theta_mu:.7f} + {emu.theta_sd:.7f} theta; replaced error off by "
       f"{gap:.4f} min")


# ------------------------------------------------------------------------------------------------ precheck
def t_precheck():
    ok("precheck: the tuned file, the calibration record, lambda_0 and the rules of this tree pass", refused(S.precheck) is False)
    keep = (BR.LAM0, B.CALIB_RECORD, S6.check_tuned)
    try:
        BR.LAM0 = 0.4
        ok("... refuses lambda_0 = 0.4 (the cut 1/3 needs 1/2)", refused(S.precheck, "LAM0"))
        BR.LAM0, B.CALIB_RECORD = keep[0], tuple(r for r in keep[1] if r != "sgate:8")
        ok("... refuses a calibration record without sgate:8", refused(S.precheck, "CALIB_RECORD"))
        B.CALIB_RECORD = keep[1]

        def bad_tuned():
            raise SystemExit("summarize_v56: the tuned file differs")
        S6.check_tuned = bad_tuned
        ok("... refuses a W = 0.25 tuned file that check_tuned refuses", refused(S.precheck, "tuned file differs"))
    finally:
        BR.LAM0, B.CALIB_RECORD, S6.check_tuned = keep
    ok("... restored", refused(S.precheck) is False)


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, p: str, s: int, k, out: str) -> str:
    """The command line of one run, written out from the specification (v5.3's PlantSim settings, v5.2's 1-D jobs)."""
    cfg = f"{W25} --borrow {RULES1}"
    if p in S.ARMS:
        a, b, r = S.ARMS[p]
        return (f"-m calib.recall.dim_screen --real {a} --real_batch {b} --response {r} --row_split both --split_id {k} --seeds {s} "
                f"--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib {cfg} "
                f"--json {out}/{n}.json")
    return (f"-m calib.recall.quick_theta_screen --seeds {s} {S.OPTS1[p]} --kappa cov-len:4 --s2 floor --borrow_horizon 6 "
            f"--borrow_full --particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44 {cfg} --json {out}/{n}.json.part")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s08_v58_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    jobs52 = {}
    for line in (D.ROOT / "figs/recall/logs/s02_v52.jobs").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#") and "covlen4" in line:
            nm, o = line.split("|")
            jobs52[nm.split("__")[0]] = o.replace(" --borrow v52", "")
    common = re.search(r'COMMON="([^"$]*)', (D.ROOT / "figs/recall/logs/s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    ok("1-D options = the eight v5.2 jobs (s02_v52.jobs without --borrow v52) and s02_v44_run.sh's common options",
       set(jobs52) == set(S.SET1) and all(sorted((S.OPTS1[k] + " --kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full")
                                                 .split()) == sorted(jobs52[k].split()) for k in S.SET1)
       and common == "--particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44".split())
    ok("defaults: 5 workers, the study's seeds, all fourteen parts, the study folder", "WORKERS=${BRPC_V58_WORKERS:-5}" in text
       and "SEEDS=${BRPC_V58_SEEDS:-1080 1081 1082}" in text and 'PARTS=${BRPC_V58_PARTS:-$PLANT_PARTS $ONED_PARTS}' in text
       and f"STUDY={S.DIR}" in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        out, log = root / S.DIR, root / "figs/recall/logs/s08_v58_run.log"
        names = S.runs()
        rc = go(fail="P20_s1081_k417.json", BRPC_V58_PARTS="P20 H_nr10", BRPC_V58_WORKERS="2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (p, _, _), n in names.items() if p in ("P20", "H_nr10")}
        ok("BRPC_V58_PARTS: the runs of those parts (33); a failed run is logged MISSING and gives exit code 1", rc == 1
           and want - got == {"P20_s1081_k417"} and got < want and len(want) == 33
           and "DONE P20_s1081_k417 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "H_nr10_s1080.json").stat().st_mtime_ns
        rc = go(BRPC_V58_WORKERS="2").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all parts: the 204 runs of the specification, finished ones skipped, exit code 0, no .part left", rc == 0
           and set(got) == set(names.values()) and len(got) == 204 and (out / "H_nr10_s1080.json").stat().st_mtime_ns == keep
           and L.count("DONE P20_s1081_k417") == 2 and "runs 204 " in L and "workers 2" in L and not list(out.glob("*.part"))
           and "DEVELOPMENT" not in L and "ALLDONE" in L)
        bad = [n for (p, s, k), n in names.items() if got[n].strip() != expected(n, p, s, k, S.DIR)]
        ok("... each with its part, seed, split id K = 400 + 10 (seed - 1080) + j, the W = 0.25 tuned file, the rules and the "
           "settings (v5.3 PlantSim, v5.2 1-D)", not bad and sorted({k for _, _, k in names if k is not None}) == list(range(400, 430)),
           " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V58_SEEDS="999", BRPC_V58_IDS="950 951", BRPC_V58_OUT=str(dev), BRPC_V58_PARTS="R4 H",
                BRPC_V58_WORKERS="2").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,), (950, 951))
        want = {n for (p, _, _), n in dn.items() if p in ("R4", "H")}
        ok("development set: BRPC_V58_SEEDS, _IDS, _OUT; its log in the folder, marked DEVELOPMENT", rc == 0 and set(got) == want
           and all(got[n].strip() == expected(n, p, s, k, str(dev)) for (p, s, k), n in dn.items() if n in want)
           and "DEVELOPMENT seeds 999 ids 950 951" in (dev / "s08_v58_run.log").read_text() and log.read_text().count("START") == 2)
        dv = dict(BRPC_V58_SEEDS="999", BRPC_V58_IDS="950", BRPC_V58_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V58_PARTS="R4"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and (dev / "s08_v58_run.log").read_text().count("START") == 1 and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V58_PARTS="R4 A3"), "A3"), (dict(dv, BRPC_V58_SEEDS="99x"), "99x"),
                       (dict(dv, BRPC_V58_IDS="950 9a"), "9a")):
            ok(f"an unknown part, or (with all three development overrides) a seed or split id that is not a number ({w}): "
               "nothing started", nothing(env, w, "Nothing started"))
        for keys in [c for i in (1, 2) for c in itertools.combinations(dv, i)]:
            ok(f"development overrides incomplete ({' '.join(keys)} only): refused, nothing started",
               nothing({k: dv[k] for k in keys}, "BRPC_V58_SEEDS, BRPC_V58_IDS and BRPC_V58_OUT together"))
        for sd in ("1080", "999 1081", "01082"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V58_SEEDS=sd), "may not use the study seeds"))
        for ids in ("400", "950 429", "0415", "00429", "951 0400"):
            ok(f"development run with a study split id ({ids}): refused, nothing started",
               nothing(dict(dv, BRPC_V58_IDS=ids), "may not use the study split ids 400-429"))
        r = go(**dict(dv, BRPC_V58_IDS="399 430", BRPC_V58_OUT=str(root / "dev3"), BRPC_V58_PARTS="R4"))
        ok("... 399 and 430 are not study split ids: that development run goes ahead",
           r.returncode == 0 and sorted(p.stem for p in (root / "dev3").glob("*.json")) == ["R4_s999_k399", "R4_s999_k430"])
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s08/../s08//v5.8", str(root / S.DIR), S.DIR + "/dev"):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V58_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V58_OUT="figs/recall/s08/v5.8-dev", BRPC_V58_PARTS="R4"))
        ok("... a folder beside it (figs/recall/s08/v5.8-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and len(list((root / "figs/recall/s08/v5.8-dev").glob("*.json"))) == 1)
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (summarize_v58.precheck): its stderr shown, nothing started",
           nothing({}, "precheck said no", "the precheck failed", "Nothing started"))


# ------------------------------------------------------------------------------------------------ made-up records
DEV_SEEDS, DEV_IDS = (997, 998, 999), (950, 951)
_ST: dict = {}
CAP = 1.0 / (1.0 + math.exp(-0.45 ** 2))


def stream_of(arm: str, s: int, k: int) -> tuple:
    if (arm, s, k) not in _ST:
        p, b, resp = S.ARMS[arm]
        st = R.make_real_stream(p, s, b, row_split="both", split_id=k, response=resp)
        _ST[arm, s, k] = (st.label, json.loads(json.dumps(st.info)), len(st.batches), [g["len"] for g in st.segments])
    return _ST[arm, s, k]


ZERO, SCALE = 15.5875, 8.39            # made-up PlantSim records: theta in minutes = ZERO + SCALE x the screen's theta


def law(rng, theta, mean=None) -> dict:
    """A made-up saved posterior against the truths theta (minutes) with the given means (the estimates in minutes; None: made
    up), rounded to 6 decimals as dim_borrow.law_stats rounds."""
    n = len(theta)
    mean = np.round(np.asarray(theta) + rng.normal(0, 2.0, n) if mean is None else np.asarray(mean, float), 6)
    sd = np.round(0.5 + 2.0 * rng.random(n), 6)
    lo, hi = np.round(mean - 1.96 * sd, 6), np.round(mean + 1.96 * sd, 6)
    pit = np.round(rng.random(n) ** 2, 6)
    return dict(mean=mean.tolist(), sd=sd.tolist(), q025=lo.tolist(), q975=hi.tolist(), pit=pit.tolist(),
                cov=[int(a <= t <= b) for a, t, b in zip(lo, theta, hi)])


def entries(rng, n: int, H: np.ndarray, th: np.ndarray, ef: np.ndarray, unit: float, edge: bool = True) -> dict:
    """Made-up estimates, firing, history masses and lam of the rules at n queries (H: original fires; th: the truth, ef: flat's
    estimates, both in the screen's unit; error = unit x |estimate - truth|), with the identities of the summary: a rule that
    does not fire has flat's estimate (so its error); mix:log:0 and pmix:1 = (1 - lam) flat + lam original; lam of mix:log:0 on
    both sides of 1/3 (some exactly 1/3, which blocks); original's estimate sometimes flat's (a tie)."""
    eo = np.where(H, th + rng.normal(0.0, 0.3, n), ef)
    tie = H & (rng.random(n) < 0.1)
    eo[tie] = ef[tie]
    lam = np.where(H, rng.random(n), 0.0)
    lam[np.flatnonzero(H)[:int(edge)]] = 1.0 / 3.0
    lp = np.where(H, rng.random(n), 0.0)
    est = {"flat": ef, "original": eo, "wflat:0.02": np.where(H, th + rng.normal(0.0, 0.3, n), ef),
           "mix:log:0": (1.0 - lam) * ef + lam * eo, "pmix:1": (1.0 - lp) * ef + lp * eo}
    hm = {"flat": 0.0, "original": 0.75, "wflat:0.02": 0.98, "mix:log:0": 0.375, "pmix:1": 0.375}
    out = {r: dict(err=unit * np.abs(e - th), fired=H if r != "flat" else np.zeros(n, bool),
                   hmass=np.where(H, hm[r], 0.0), est=e) for r, e in est.items()}
    out["mix:log:0"]["lam"], out["pmix:1"]["lam"] = lam, lp
    return out


def fake_plant(arm: str, s: int, k: int) -> dict:
    """A record with the fields the summary reads: the stream's info, the queries and laws of the design, the rules' numbers
    made up (entries; estimates in the screen's unit, errors and saved posteriors in minutes), sgate:8 firing everywhere with
    its lambda, posteriors of original = flat's where it does not fire."""
    label, info, T, _ = stream_of(arm, s, k)
    w = S6.design(arm, s)
    rng = np.random.default_rng([list(S.ARMS).index(arm), s, k, 58])
    nq = len(w.queries)
    th = [float(LEV[w.labels[g]]) for g, _, _ in w.queries]
    laws = dict(zip(("seg", "reg", "pos"), map(list, zip(*w.laws))), theta=[float(LEV[r]) for _, r, _ in w.laws])
    ti = (np.array(th) - ZERO) / SCALE
    H = rng.random(nq) < 0.6
    E = entries(rng, nq, H, ti, ti + rng.normal(0.0, 0.3, nq), SCALE)
    es = ti + rng.normal(0.0, 0.3, nq)
    E["sgate:8"] = dict(err=SCALE * np.abs(es - ti), fired=np.ones(nq, bool), hmass=0.05 + (CAP - 0.05) * rng.random(nq), est=es)
    res = {}
    for r in S.RULES:
        e = E[r]
        res[r] = dict(mae=e["err"].tolist(), fired=e["fired"].tolist(), hmass=e["hmass"].tolist(), est=[[v] for v in e["est"]],
                      lam=(e["lam"].tolist() if "lam" in e else [None] * nq), k=(e["fired"] * 3).astype(int).tolist(),
                      wtrue=[0.5 if f else None for f in e["fired"]])
    fl, og = (law(rng, th, ZERO + SCALE * E[r]["est"]) for r in ("flat", "original"))
    cal = {"flat": fl, "original": {x: [a if h else b for a, b, h in zip(og[x], fl[x], H)] for x in B.CALIB_KEYS},
           "sgate:8": law(rng, th, ZERO + SCALE * es)}
    return dict(version="v4.4 dim screen", label=label, seed=s, sid=7 * s + k, T=T, horizon=6, M=1024, M_query=1024,
                kappa=4.0, eval="sobol", n_eval=64, case=dict(problem=S.ARMS[arm][0], batch=S.ARMS[arm][1]),
                mc_scale=dict(mode="auto"), sources=["flat"], settings=S6.settings_of(S.CFG),
                variants=[dict(name=V, s2="floor", cov="none", kappa=4.0)], real_info=info,
                queries=dict(seg=[g for g, _, _ in w.queries], n=[n for _, n, _ in w.queries], visit=[x for _, _, x in w.queries]),
                res={V: {"flat": dict(mae=E["flat"]["err"].tolist())}},
                borrow=dict(version="v5.2 borrow", rules=list(S.RULES), dsim=0.45, lam0=0.5, res={V: res},
                            truth=dict(dtrue_all=rng.random(nq).tolist()), N_next=[4.0] * nq,
                            no_hist=dict(queries=dict(n=[1, 2]), res={V: dict(mae=[0.1, 0.2])}),
                            calib=dict(theta=th, laws=laws, res={V: cal}, entrance={V: law(rng, laws["theta"])}, no_hist={V: {}})))


def fake_1d(setting: str, s: int) -> dict:
    """A 1-D JSON: two phases of made-up borrow records (segments of 5-9 queries, the first without history, revisits only in
    the recurring settings; every batch t = 0..T-1 once; after n = 6 frozen: original's firing that of n = 6, lam going on)."""
    out = dict(tool="calib.recall.quick_theta_screen", version="v4.4 screen", settings=S6.settings_of(S.CFG), streams=[],
               config=dict(design="H", cfg=dict(design="H", **S2.CFG1[setting]), kappa="cov-len:4", particles=1024,
                           phases=["reset", "random"], seeds=[s],
                           v44=dict(s2="floor", borrow=list(S.RULES), borrow_horizon=6,
                                    v52=dict(full=True, wflat=0.25, eps=0.45, lam0=0.5))))
    for ip, ph in enumerate(("reset", "random")):
        rng = np.random.default_rng([S.SET1.index(setting), s, ip, 58])
        recs, t = [], 0
        for g in range(7):
            L = int(rng.integers(5, 10))
            visit = "rev" if g and setting in S.RECUR1 and rng.random() < 0.6 else "first"
            nh, h6 = g == 0, False
            for n in range(1, L + 1):
                Hq = (not nh) and (rng.random() < 0.6 if n <= 6 else h6)
                h6 = Hq if n == 6 else h6
                th = float(1 + rng.random())
                el = float(th + rng.normal(0.0, 0.3))
                E = entries(rng, 1, np.array([Hq]), np.array([th]), np.array([el]), 1.0, edge=bool(rng.random() < 0.05))
                r = dict(seg=g, visit=visit, n=n, len=L, tau=t - n + 1, t=t, theta_star=th, no_hist=nh, frozen=n > 6,
                         est_local=el, err_local=abs(el - th), dtrue_all=None if nh else float(rng.random()))
                for rl in E:
                    e = E[rl]
                    r[rl] = dict(err=float(e["err"][0]), est=float(e["est"][0]), fired=bool(e["fired"][0]),
                                 hmass=float(e["hmass"][0]), k=3 * int(e["fired"][0]))
                    if "lam" in e:
                        r[rl]["lam"] = float(e["lam"][0])
                if Hq:
                    r[S.LAM]["est_rec"] = r["original"]["est"]
                es = el if nh else float(th + rng.normal(0.0, 0.3))
                r["sgate:8"] = dict(err=abs(es - th), est=es, fired=not nh,
                                    hmass=float(0.05 + (CAP - 0.05) * rng.random()) if not nh else 0.0, k=0 if nh else 8)
                recs.append(r)
                t += 1
        out["streams"].append(dict(seed=s, phase=ph, T=t, borrow=recs))
    return out


def write_fakes(d: Path) -> dict:
    """Every made-up run of the development set in d; returns {(part, seed, K): record}."""
    J = {}
    for arm in S.ARMS:
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                J[arm, s, k] = fake_plant(arm, s, k)
    for x in S.SET1:
        for s in DEV_SEEDS:
            J[x, s, None] = fake_1d(x, s)
    names = S.runs(DEV_SEEDS, DEV_IDS)
    for key, r in J.items():
        (d / f"{names[key]}.json").write_text(json.dumps(r), encoding="utf-8")
    return J


# ------------------------------------------------------------------------------------------------ the summary by loops
TQ2 = 4.302652729911275                 # 0.975 quantile of t with 2 degrees of freedom


def flip(x) -> float:
    tot = abs(sum(x))
    pats = list(itertools.product((1, -1), repeat=len(x)))
    return sum(abs(sum(a * v for a, v in zip(p, x))) >= tot - 1e-9 * sum(abs(v) for v in x) for p in pats) / len(pats)


def mean(u) -> float:
    u = [v for v in u if v == v]
    return sum(u) / len(u) if u else math.nan


def hmass_of(lam: float) -> float:
    return 1.0 - 0.25 * (1.0 - lam) / lam if lam > 0 else -math.inf


def queries(J: dict, p: str, s: int, k) -> list:
    """[(n, visit, level or None, {cell: (err, fired)}, {cell: law values}, extra)] of the history-eligible queries of one
    run, the veto by loops (1-D: after n = 6 the choice of n = 6); extra: H, borrow, lam, pmix's lam, sgate's lambda, h."""
    out = []
    if p in S.ARMS:
        a = J[p, s, k]
        Q, lab, Rr, C = a["queries"], a["real_info"]["labels"], a["borrow"]["res"][V], a["borrow"]["calib"]["res"][V]
        for i in range(len(Q["n"])):
            Hq, lam = Rr["original"]["fired"][i], Rr[S.LAM]["lam"][i]
            b = Hq and lam > CUT
            cells = {x: (Rr[r]["mae"][i], Rr[r]["fired"][i]) for x, r in S.CELLS.items() if r}
            cells[S.VETO] = (Rr["original" if b else "flat"]["mae"][i], b)
            laws = {x: {w: C[r][w][i] for w in B.CALIB_KEYS} for x, r in (("flat", "flat"), (S.REF, "original"),
                                                                          ("sgate:8", "sgate:8"))}
            laws[S.VETO] = laws[S.REF if b else "flat"]
            out.append((Q["n"][i], Q["visit"][i], LEV[lab[Q["seg"][i]]], cells, laws,
                        dict(H=Hq, b=b, lam=lam, lamp=Rr["pmix:1"]["lam"][i], sg=Rr["sgate:8"]["hmass"][i],
                             h=hmass_of(lam) if Hq else 0.0)))
        return out
    for st in J[p, s, None]["streams"]:
        at6 = {}
        for r in st["borrow"]:
            Hq, lam = r["original"]["fired"], r[S.LAM]["lam"]
            b = Hq and lam > CUT
            if r["n"] == 6:
                at6[r["seg"]] = b
            elif r["n"] > 6:
                b = at6[r["seg"]]
            if r["no_hist"]:
                continue
            cells = {x: (r[rl]["err"], r[rl]["fired"]) for x, rl in S.CELLS.items() if rl}
            cells[S.VETO] = (r["original" if b else "flat"]["err"], b)
            out.append((r["n"], r["visit"], None, cells, {}, dict(H=Hq, b=b, lam=lam, lamp=r["pmix:1"]["lam"],
                                                                  sg=r["sgate:8"]["hmass"], h=hmass_of(lam) if Hq else 0.0)))
    return out


def ids_of(p):
    return DEV_IDS if p in S.ARMS else (None,)


def by_loop(J: dict, p: str, what: str, cell: str, vis: str = "all", lev=None, n=None, sc=None):
    """{seed: [value of each run]} of a measure (module text of summarize_v58), by loops; lev: a level or a test of the level."""
    out = {}
    for s in DEV_SEEDS:
        for k in ids_of(p):
            q = [x for x in queries(J, p, s, k) if vis in ("all", x[1]) and (lev is None or (lev(x[2]) if callable(lev)
                                                                                             else x[2] == lev))]
            early = [x for x in q if x[0] <= 3]
            if what == "mae":
                v = mean([x[3][cell][0] for x in early])
            elif what in ("ntr0", "ntr02", "excess"):
                d = [x[3][cell][0] - x[3]["flat"][0] for x in early]
                d = [0.0 if abs(z) < 1e-9 else z for z in d]
                v = mean([float(z > 0) if what == "ntr0" else float(z > 0.02) if what == "ntr02" else max(z, 0.0) for z in d])
            elif what == "fired":
                v = mean([float(x[3][cell][1]) for x in q if (x[0] <= 3 if n == "early" else x[0] == int(n))])
            elif what in ("lost", "avoided"):
                d = [x[3][S.REF][0] - x[3]["flat"][0] for x in early]
                d = [0.0 if abs(z) < 1e-9 else z for z in d]
                bl = [x[5]["H"] and not x[5]["b"] for x in early]
                v = mean([float(b_) * max(-z if what == "lost" else z, 0.0) for b_, z in zip(bl, d)])
            elif what in ("wmean", "wshare"):           # cell: the row of WROWS, sc: the scope
                key = {S.WROWS[0]: lambda e: float(e["b"]), S.WROWS[1]: lambda e: e["h"], S.WROWS[2]: lambda e: e["lam"],
                       S.WROWS[3]: lambda e: e["lamp"], S.WROWS[4]: lambda e: e["sg"]}[cell]
                u = [key(x[5]) for x in early if sc == "eligible" or x[5]["H"]]
                v = mean([max(z, 0.0) if what == "wmean" else float(z > 0.5) for z in u])
            else:                                  # calibration, n <= 6
                u = [x[4][cell] for x in q if (sc == "all levels" or x[2] != 30)]
                v = mean([{"pit_lo": float(z["pit"] < 0.025), "pit_hi": float(z["pit"] > 0.975),
                           "width": z["q975"] - z["q025"]}.get(what, z.get(what)) for z in u])
            out.setdefault(s, []).append(v)
    return out


def seedmean(v: dict) -> dict:
    return {s: mean(x) for s, x in v.items()}


def pooled(J: dict, p: str, row: str, vis: str, sc: str) -> list:
    """The history weights (a row of WROWS, below 0 as 0) of the early queries of a visit and scope, pooled over every run."""
    key = {S.WROWS[0]: lambda e: float(e["b"]), S.WROWS[1]: lambda e: e["h"], S.WROWS[2]: lambda e: e["lam"],
           S.WROWS[3]: lambda e: e["lamp"], S.WROWS[4]: lambda e: e["sg"]}[row]
    return [max(key(x[5]), 0.0) for s in DEV_SEEDS for k in ids_of(p) for x in queries(J, p, s, k)
            if x[0] <= 3 and x[1] == vis and (sc == "eligible" or x[5]["H"])]


def quartiles(u: list) -> list:
    """q25, median, q75 by linear interpolation between order statistics (position (n - 1) p), by hand."""
    u, out = sorted(u), []
    for p in (0.25, 0.5, 0.75):
        if not u:
            out.append(math.nan)
            continue
        h = (len(u) - 1) * p
        lo = int(math.floor(h))
        out.append(u[lo] + (h - lo) * (u[min(lo + 1, len(u) - 1)] - u[lo]))
    return out


def counts(J: dict, p: str, what: str, cell: str, vis: str, n=None) -> tuple:
    """(events, queries) of NTR_0 / NTR_0.02 (early queries) or firing (n, "early") pooled over every run, by loops."""
    ev = nq = 0
    for s in DEV_SEEDS:
        for k in ids_of(p):
            for x in queries(J, p, s, k):
                if vis not in ("all", x[1]) or not (x[0] <= 3 if n in (None, "early") else x[0] == int(n)):
                    continue
                if what == "fired":
                    ev += bool(x[3][cell][1])
                else:
                    z = x[3][cell][0] - x[3]["flat"][0]
                    ev += (0.0 if abs(z) < 1e-9 else z) > (0.0 if what == "ntr0" else 0.02)
                nq += 1
    return ev, nq


def veto_counts(J: dict, p: str, vis: str, n: str, lev=None) -> dict:
    """The veto counts of summarize_v58 (eligible, H, borrow, blocked, lost, avoided, tie, h_neg, edge), by loops."""
    c = dict(eligible=0, H=0, borrow=0, blocked=0, lost=0, avoided=0, tie=0, h_neg=0, edge=0)
    for s in DEV_SEEDS:
        for k in ids_of(p):
            for x in queries(J, p, s, k):
                if x[1] != vis or not (x[0] <= 3 if n == "early" else x[0] == int(n)) or (lev is not None and x[2] != lev):
                    continue
                e = x[5]
                d = x[3][S.REF][0] - x[3]["flat"][0]
                d = 0.0 if abs(d) < 1e-9 else d
                bl = e["H"] and not e["b"]
                c["eligible"] += 1
                c["H"] += e["H"]
                c["borrow"] += e["b"]
                c["blocked"] += bl
                c["lost"] += bl and d < 0
                c["avoided"] += bl and d > 0
                c["tie"] += bl and d == 0
                c["h_neg"] += e["H"] and e["lam"] < 0.2
                c["edge"] += e["H"] and abs(e["lam"] - CUT) < 1e-9
    return c


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        J = write_fakes(d)
        args = ["--dir", td, "--seeds", *map(str, DEV_SEEDS), "--ids", *map(str, DEV_IDS)]
        with redirect_stdout(io.StringIO()) as o:
            S.main(args)
        X = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        ok("the made-up development set passes every check; marked DEVELOPMENT SET", "DEVELOPMENT SET" in o.getvalue()
           and X["development"] and X["seeds"] == list(DEV_SEEDS) and X["lam_cut"] == CUT)
        bad = []

        def close(name, a, b, tol=1e-12):
            a = math.nan if a is None else a                # summary.json writes nan as null
            if not (a == b or (isinstance(a, (int, float)) and isinstance(b, (int, float))
                               and (abs(a - b) <= tol * max(1.0, abs(a)) or (a != a and b != b)))):
                bad.append(f"{name}: {a} / {b}")

        def fam(p):
            return X["plantsim"][p] if p in S.ARMS else X["one_d"][p]
        for p in list(S.ARMS) + list(S.SET1):
            for c in S.CELLS:
                for vis in S.VIS:
                    a, f = seedmean(by_loop(J, p, "mae", c, vis)), seedmean(by_loop(J, p, "mae", "flat", vis))
                    m = fam(p)["cells"][c][vis]
                    close(f"{p} {c} {vis} MAE", m["mae"], mean(list(a.values())))
                    close(f"{p} {c} {vis} ratio", m["ratio"], mean(list(a.values())) / mean(list(f.values()))
                          if mean(list(f.values())) == mean(list(f.values())) else math.nan)
                    for s in DEV_SEEDS:
                        close(f"{p} {c} {vis} ratio seed {s}", m["ratio_seeds"][str(s)], a[s] / f[s] if f[s] == f[s] else math.nan)
                a, f = seedmean(by_loop(J, p, "mae", c, "rev")), seedmean(by_loop(J, p, "mae", "flat", "rev"))
                close(f"{p} {c} gain", fam(p)["cells"][c]["gain"], mean(list(f.values())) - mean(list(a.values())))
            for a_, b_ in S.PAIRS:
                for vis in S.VIS:
                    x, y = by_loop(J, p, "mae", a_, vis), by_loop(J, p, "mae", b_, vis)
                    dd = [mean([0.0 if abs(u - v) < 1e-9 else u - v for u, v in zip(x[s], y[s])]) for s in DEV_SEEDS]
                    g = fam(p)["pairs"][f"{a_} - {b_}"][vis]
                    if all(z == z for z in dd):
                        m_, sd = mean(dd), math.sqrt(sum((z - mean(dd)) ** 2 for z in dd) / 2)
                        for i, z in enumerate((g["mean"], g["lo"], g["hi"], g["p"])):
                            close(f"{p} pair {a_} - {b_} {vis} [{i}]", z, (m_, m_ - TQ2 * sd / math.sqrt(3),
                                                                            m_ + TQ2 * sd / math.sqrt(3), flip(dd))[i], 1e-9)
                    else:
                        close(f"{p} pair {a_} - {b_} {vis} (none)", g["n"], 0)
            for c in [c for c in S.CELLS if c != "flat"]:
                for vis in S.VIS:
                    for w in ("ntr0", "ntr02", "excess"):
                        close(f"{p} {c} {vis} {w}", fam(p)["ntr"][c][vis][w]["mean"],
                              mean(list(seedmean(by_loop(J, p, w, c, vis)).values())))
                    for w in ("ntr0", "ntr02"):
                        x = fam(p)["ntr"][c][vis][w]
                        if (x["events"], x["queries"]) != counts(J, p, w, c, vis):
                            bad.append(f"{p} {c} {vis} {w} events / queries {x['events']}/{x['queries']}")
                for vis in ("first", "rev"):
                    for n in S.NS:
                        x = fam(p)["firing"][c][vis][n]
                        close(f"{p} {c} fired {vis} {n}", x["mean"], mean(list(seedmean(by_loop(J, p, "fired", c, vis, n=n)).values())))
                        if (x["events"], x["queries"]) != counts(J, p, "fired", c, vis, n):
                            bad.append(f"{p} {c} fired {vis} {n} events / queries {x['events']}/{x['queries']}")
            V8 = fam(p)["veto"]
            for vis in ("first", "rev"):
                for n in S.NS:
                    if V8["by_n"][vis][n] != veto_counts(J, p, vis, n):
                        bad.append(f"{p} veto counts {vis} n {n}: {V8['by_n'][vis][n]} / {veto_counts(J, p, vis, n)}")
                for w in ("lost", "avoided"):
                    close(f"{p} {w} {vis}", V8["lost"][vis][w]["mean"], mean(list(seedmean(by_loop(J, p, w, "", vis)).values())))
                mv, mr = (math.nan if v is None else v for v in (fam(p)["cells"][c][vis]["mae"] for c in (S.VETO, S.REF)))
                close(f"{p} net = MAE(veto) - MAE((0.45, 0.25)) {vis}", V8["lost"][vis]["net"], mv - mr, 1e-9)
                for sc in S.WSCOPES:
                    for row in S.WROWS:
                        x = V8["weights"][sc][row][vis]
                        close(f"{p} weight {row} {sc} {vis} mean", x["mean"], mean(list(seedmean(by_loop(J, p, "wmean", row, vis, sc=sc)).values())))
                        close(f"{p} weight {row} {sc} {vis} share", x["share"], mean(list(seedmean(by_loop(J, p, "wshare", row, vis, sc=sc)).values())))
                        u = pooled(J, p, row, vis, sc)
                        for w, v in zip(("q25", "median", "q75"), quartiles(u)):
                            close(f"{p} weight {row} {sc} {vis} {w}", x[w], v)
                        if (x["events"], x["queries"]) != (sum(z > 0.5 for z in u), len(u)):
                            bad.append(f"{p} weight {row} {sc} {vis}: events / queries {x['events']}/{x['queries']}")
                    a, b = V8["weights"][sc][S.WROWS[0]][vis], V8["weights"][sc][S.WROWS[1]][vis]
                    if (a["events"], a["queries"]) != (b["events"], b["queries"]) or a["events"] != V8["by_n"][vis]["early"]["borrow"]:
                        bad.append(f"{p} {sc} {vis}: h > 1/2 is not where the veto borrows")
            if p in S.ARMS:
                for lv in LEV:
                    for c in S.CELLS:
                        a = mean(list(seedmean(by_loop(J, p, "mae", c, "first", lev=lv)).values()))
                        f = mean(list(seedmean(by_loop(J, p, "mae", "flat", "first", lev=lv)).values()))
                        close(f"{p} {lv} {c} harm", fam(p)["levels"][str(lv)][c]["harm_first"], a - f)
                    for vis in ("first", "rev"):
                        if V8["by_level"][str(lv)][vis] != veto_counts(J, p, vis, "early", lev=lv):
                            bad.append(f"{p} veto counts level {lv} {vis}")
                for c in S.CAL_CELLS:
                    for sc in S.SCOPES:
                        for vis in S.VIS:
                            for w in ("cov", "pit", "pit_lo", "pit_hi", "width", "sd"):
                                close(f"{p} {c} {sc} {vis} {w}", fam(p)["calib"][c][sc][vis][w],
                                      mean(list(seedmean(by_loop(J, p, w, c, vis, sc=sc)).values())))
        ok("every measure by loops over the records, the veto composed by loops (1-D: frozen after n = 6): MAE, ratios (also "
           "per seed), gain, the three paired differences with t interval and sign-flip p, NTR_0, NTR_0.02 (and their events / "
           "queries), excess, firing by n (and its events / queries), the veto counts by n and level, lost and avoided (net = "
           "MAE(veto) - MAE((0.45, 0.25))), the history weights (mean, share above 1/2, events / queries and the pooled quartiles; "
           "h > 1/2 exactly where the veto borrows), per-level harm, "
           "coverage, PIT, tails, width, sd (the veto's from original's or flat's posterior)", not bad, "; ".join(bad[:4]))
        x = X["plantsim"]["R4"]["veto"]["by_n"]["first"]["early"]
        y = {k: sum(X[f][p]["veto"]["by_n"][v]["early"][k] for f in ("plantsim", "one_d") for p in X[f] for v in ("first", "rev"))
             for k in ("blocked", "lost", "avoided", "tie", "edge", "borrow")}
        ok(f"... the made-up set has every kind of query: borrows {y['borrow']}, blocked {y['blocked']} (lost {y['lost']}, avoided "
           f"{y['avoided']}, ties {y['tie']}), lam = 1/3 exactly {y['edge']} (blocks)", all(v > 0 for v in y.values())
           and x["blocked"] == x["lost"] + x["avoided"] + x["tie"] and x["H"] == x["borrow"] + x["blocked"])
        md = o.getvalue()

        def cells(head, skip):          # the cells of a table's rows after the first skip columns
            sec = md.split(head)[1].split("\n## ")[0]
            return [z for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| setting")
                    and not ln.startswith("| arm") for z in ln.strip(" |").split(" | ")[skip:]]
        pat = r"(-|\d\.\d{4} \(\d+/\d+\))"
        nt, fi = cells("## Negative transfer", 2), cells("## Firing by n", 3)
        wt = cells("## History weights", 3)
        x = X["plantsim"]["R4"]["firing"][S.VETO]["rev"]
        ok("tables: NTR_0 / NTR_0.02 and firing to 4 decimals with (events/queries), the excess to 4 decimals; history weights "
           "mean / share (events/queries) and q25 / median / q75 per visit", len(nt) == 14 * 6 * 3 and len(fi) == 14 * 6 * 2 * 7
           and len(wt) == 14 * 5 * 2 * 4
           and all(re.fullmatch(f"{pat} / {pat} / (-|\\d\\.\\d{{4}})", z) for z in nt) and all(re.fullmatch(pat, z) for z in fi)
           and all(re.fullmatch(r"(-|\d\.\d{4} / \d\.\d{4} \(\d+/\d+\))", z) for z in wt[0::2])
           and all(re.fullmatch(r"(-|\d\.\d{4} / \d\.\d{4} / \d\.\d{4})", z) for z in wt[1::2])
           and "pmix:1 on original's W = 0.25 filter (not number for number v5.2's" in md
           and f"| R4 | {S.VETO} | rev | " + " | ".join(f"{x[n]['mean']:.4f} ({x[n]['events']}/{x[n]['queries']})"
                                                        for n in S.NS) + " |" in md,
           f"{len(nt)} NTR cells, {len(fi)} firing cells, {len(wt)} weight cells")
        # the readings from the numbers by loops
        P, cm = X["plantsim"], lambda p, c: P[p]["calib"][c]["theta* < 30"]["all"]["cov"]
        fr = lambda F, p, c: F[p]["cells"][c]["first"]["ratio"]
        conds = [fr(P, k, S.VETO) <= 1.02 + 1e-9 for k in S.REAL]
        conds += [P[k]["cells"][S.VETO]["gain"] >= 2 / 3 * max(0.0, P[k]["cells"][S.ORIGINAL]["gain"]) - 1e-9 for k in S.REPLAY]
        m = {c: (fr(P, "R4", c) + fr(P, "P4", c)) / 2 for c in (S.VETO, S.REF)}
        ms = {c: [(P["R4"]["cells"][c]["first"]["ratio_seeds"][str(s)] + P["P4"]["cells"][c]["first"]["ratio_seeds"][str(s)]) / 2
                  for s in DEV_SEEDS] for c in (S.VETO, S.REF)}
        conds += [m[S.VETO] <= m[S.REF] - 0.01 + 1e-9, sum(a < b - 1e-9 for a, b in zip(ms[S.VETO], ms[S.REF])) >= 2]
        conds += [cm(k, S.VETO) >= cm(k, S.REF) - 0.02 - 1e-9 for k in S.REPLAY]
        RR = X["readings"]
        ok("PlantSim readings 1-4 by hand from the summary's numbers: the same ten conditions and the verdict",
           [c["met"] for c in RR["plant"]] == conds and RR["verdict"] == (S.KEEP if all(conds) else S.DROP)
           and [(c["reading"], c["setting"]) for c in RR["plant"]] == [("1", k) for k in S.REAL] + [("2", k) for k in S.REPLAY]
           + [("3", "R4 + P4")] * 2 + [("4", k) for k in S.REPLAY], f"{conds}")
        O = X["one_d"]
        pc = [fr(O, k, S.VETO) <= 1.02 + 1e-9 for k in S.SET1]
        pc += [O[k]["cells"][S.VETO]["gain"] >= 2 / 3 * max(0.0, O[k]["cells"][S.ORIGINAL]["gain"]) - 1e-9 for k in ("H", "P")]
        r8 = {c: sum(O[k]["cells"][c]["all"]["ratio"] for k in S.SET1) / 8 for c in (S.VETO, S.REF)}
        pc += [r8[S.VETO] < r8[S.REF] - 1e-9]
        st = (("the veto may be adopted generally (PlantSim and the 1-D settings)" if all(pc) else
               "the veto for PlantSim only; elsewhere eps 0.45, W 0.25 without the veto stays") if all(conds) else
              "eps 0.45, W 0.25 without the veto stays (PlantSim dropped the veto; the 1-D readings have no role)")
        ok("1-D readings of general adoption by hand: eleven conditions, one_d_met, adopt_generally = keep and one_d_met, the "
           "statement", [c["met"] for c in RR["adoption"]] == pc and RR["one_d_met"] == all(pc) and "general" not in RR
           and RR["adopt_generally"] == (all(conds) and all(pc)) and RR["statement"] == st, f"{pc} {RR['statement']}")
        # reading 3 by level (diagnostic), by loops
        L3, bad = X["reading3_levels"], []

        def part(p, keep):               # an arm's part of the improvement: early first-visit queries keep(x)
            per = {}
            for s in DEV_SEEDS:
                for k in DEV_IDS:
                    q = [x for x in queries(J, p, s, k) if x[1] == "first" and x[0] <= 3]
                    per.setdefault(s, []).append(sum(x[3][S.REF][0] - x[3][S.VETO][0] for x in q if keep(x)) / len(q)
                                                 if q else math.nan)
            return mean(list(seedmean(per).values())) / mean(list(seedmean(by_loop(J, p, "mae", "flat", "first")).values()))
        want = {f"{lv} min": (lambda x, lv=lv: x[2] == lv) for lv in LEV}
        want["30 min, n = 1"] = lambda x: x[2] == 30 and x[0] == 1
        tot = {p: part(p, lambda x: True) for p in S.FOUR}
        T3_ = mean(list(tot.values()))
        close("reading 3: improvement = mean ratio (0.45, 0.25) - mean ratio veto", L3["improvement"]["value"], m[S.REF] - m[S.VETO])
        close("reading 3: improvement by loops", L3["improvement"]["value"], T3_)
        for key, keep in want.items():
            arms = {p: part(p, keep) for p in S.FOUR}
            x = L3["levels"][key]
            for p in S.FOUR:
                close(f"reading 3 part {key} {p}", x["arms"][p], arms[p])
            close(f"reading 3 part {key}", x["value"], mean(list(arms.values())))
            close(f"reading 3 share {key}", x["share"], mean(list(arms.values())) / T3_)
        close("reading 3: the levels sum to the improvement", sum(L3["levels"][f"{lv} min"]["value"] for lv in LEV),
              L3["improvement"]["value"], 1e-12)
        r30 = {c: {p: (seedmean(by_loop(J, p, "mae", c, "first", lev=lambda L: L != 30)),
                       seedmean(by_loop(J, p, "mae", "flat", "first", lev=lambda L: L != 30))) for p in S.FOUR}
               for c in (S.VETO, S.REF)}
        rat = {c: {p: mean(list(a.values())) / mean(list(f.values())) for p, (a, f) in r30[c].items()} for c in r30}
        rs = {c: {s: mean([r30[c][p][0][s] / r30[c][p][1][s] for p in S.FOUR]) for s in DEV_SEEDS} for c in r30}
        w30 = L3["without_30"]
        for c in r30:
            for p in S.FOUR:
                close(f"without 30: ratio {c} {p}", w30["ratio"][c][p], rat[c][p])
            close(f"without 30: mean ratio {c}", w30["mean"][c], mean(list(rat[c].values())))
        close("without 30: margin", w30["margin"], mean(list(rat[S.REF].values())) - mean(list(rat[S.VETO].values())))
        for s in DEV_SEEDS:
            close(f"without 30: margin seed {s}", w30["margin_seeds"][str(s)], rs[S.REF][s] - rs[S.VETO][s])
        if w30["lower"] != sum(rs[S.VETO][s] < rs[S.REF][s] - 1e-9 for s in DEV_SEEDS):
            bad.append(f"without 30: lower in {w30['lower']} seeds")
        sec = md.split("### Reading 3 by level")[1].split("\n## ")[0]
        rows = [ln.strip(" |").split(" | ") for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| level")]
        fmt = r"(-|[+-]\d\.\d{6})"
        ok("reading 3 by level by loops (diagnostic, no role): each level's and 30 min n = 1's part of the improvement per arm, "
           "mean and share; the levels sum to the improvement = mean ratio of (0.45, 0.25) - the veto's; without 30 min: ratios, "
           "margin, per seed margins, seeds lower; the table beside reading 3 and the 1-D adoption flags in tables.md",
           not bad and [r[0] for r in rows] == [f"{lv} min" for lv in LEV] + ["30 min, n = 1", "all levels"]
           and all(re.fullmatch(fmt, z) for r in rows for z in r[1:4]) and all(re.fullmatch(r"(-|-?\d+\.\d%)", r[4]) for r in rows)
           and "With 30 min left out" in sec and md.index("### Reading 3 by level") < md.index("## General adoption")
           and re.search(r"1-D conditions met: \*\*(yes|no)\*\*\. Adopt generally .*: \*\*(yes|no)\*\*", md) is not None,
           "; ".join(bad[:4]) or f"{len(rows)} rows")
        # the composite's frozen choice after n = 6
        n = [1, 2, 6, 7, 8, 1, 6, 7]
        seg = [("a", 0)] * 5 + [("a", 1)] * 3
        got = S.veto_choice(n, [True, True, True, True, True, True, False, False], [0.9, 0.2, 0.3, 0.9, 0.1, 0.5, 0.0, 0.0], seg)
        ok("veto_choice: lam > 1/3 where original fires at n <= 6; after n = 6 the segment's n = 6 choice (lam there ignored)",
           got.tolist() == [True, False, False, False, False, True, False, False]
           and refused(lambda: S.veto_choice([7], [True], [0.9], [("a", 0)]), "without the query n = 6"))
        # the checks stop the summary
        names = S.runs(DEV_SEEDS, DEV_IDS)

        def tamper(key, f, *words):
            p = d / f"{names[key]}.json"
            keep = p.read_text(encoding="utf-8")
            r = json.loads(keep)
            f(r)
            p.write_text(json.dumps(r), encoding="utf-8")
            res = refused(lambda: S.main(args), *words)
            p.write_text(keep, encoding="utf-8")
            return res

        def put(path, v):
            def f(r):
                x = r
                for k in path[:-1]:
                    x = x[k]
                x[path[-1]] = v(x[path[-1]])
            return f
        res = lambda r, rl: r["borrow"]["res"][V][rl]
        nf = lambda r, rl: next(i for i, f in enumerate(res(r, rl)["fired"]) if not f)
        fi_ = lambda r, rl: next(i for i, f in enumerate(res(r, rl)["fired"]) if f)
        far = lambda r: max((i for i, f in enumerate(res(r, "original")["fired"]) if f),        # original's estimate far from flat's
                            key=lambda i: abs(res(r, "original")["est"][i][0] - res(r, "flat")["est"][i][0]))

        def at(r, rl, key, i, v):
            res(r, rl)[key][i] = v
        cases = [
            (("R4", 998, 950), put(["settings", "wflat"], lambda v: 0.02), "settings"),
            (("E20", 997, 951), put(["borrow", "rules"], lambda v: v + ["strict:0.20"]), "rules"),
            (("P4", 999, 950), lambda r: r["real_info"].__setitem__("emu_corr", {}), "extra"),
            (("R20", 998, 951), put(["borrow", "lam0"], lambda v: 0.4), "lam0"),
            (("P20", 997, 950), put(["M"], lambda v: 512), "M"),
            (("R20", 997, 950), lambda r: [r["queries"][k].pop() for k in r["queries"]], "queries"),
            (("P20", 998, 951), lambda r: at(r, "wflat:0.02", "mae", nf(r, "wflat:0.02"), 9.0), "wflat:0.02 does not fire"),
            (("R4", 997, 951), lambda r: at(r, "original", "hmass", fi_(r, "original"), 0.98), "original: history mass"),
            (("R4", 999, 951), lambda r: at(r, "mix:log:0", "hmass", fi_(r, "mix:log:0"), 0.75), "mix:log:0: history mass"),
            (("P4", 997, 951), lambda r: at(r, "mix:log:0", "fired", nf(r, "original"), True), "mix:log:0 fires elsewhere"),
            (("E4", 998, 950), lambda r: at(r, "pmix:1", "lam", fi_(r, "pmix:1"), 1.2), "impossible values"),
            (("E4", 999, 951), lambda r: at(r, "mix:log:0", "lam", nf(r, "original"), 0.5), "not 0 where original does not fire"),
            (("R20", 999, 950), lambda r: at(r, "mix:log:0", "lam", far(r), (lambda v: v + 0.01 if v < 0.5 else v - 0.01)(
                res(r, "mix:log:0")["lam"][far(r)])),
             "mix:log:0: estimate not (1 - lam) flat + lam original"),
            (("P20", 999, 951), lambda r: at(r, "sgate:8", "hmass", 0, 0.6), "sgate:8: history mass"),
            (("R4", 998, 951), lambda r: r["borrow"]["calib"]["res"][V]["original"]["pit"].__setitem__(nf(r, "original"), 0.123),
             "original's posterior where it does not fire"),
            (("E20", 998, 950), lambda r: r["borrow"]["calib"]["res"][V]["sgate:8"]["cov"].__setitem__(0, 2),
             "posteriors of sgate:8"),
            (("R4", 997, 950), lambda r: at(r, "flat", "fired", 0, True), "flat fires"),
        ]
        bad = [f"{key} {words}" for key, f, words in cases if not tamper(key, f, names[key], words)]
        ok("stops (PlantSim), naming the run: the W of another tuned file, other rules, an emulator correction, lambda_0, the "
           "particles, a query missing, a non-firing rule not flat's, history masses, mix firing elsewhere than original, lam "
           "outside [0, 1] or not 0 without H, lam not mixing original's estimate, sgate's lambda above its cap, original's "
           "posterior not flat's where it does not fire, an impossible coverage, flat firing", not bad, "; ".join(bad[:3]))

        def sub_err(r, rl):              # flat's error in place of rl's where original fires (at the largest difference)
            x, f = res(r, rl), res(r, "flat")
            i = max((i for i, h in enumerate(res(r, "original")["fired"]) if h), key=lambda i: abs(x["mae"][i] - f["mae"][i]))
            x["mae"][i] = f["mae"][i]

        def shift(r, rl, key, d):        # a saved posterior mean (key "mean") or an estimate (key "est") of rl moved by d
            i = fi_(r, "original")
            if key == "mean":
                r["borrow"]["calib"]["res"][V][rl]["mean"][i] += d
            else:
                res(r, rl)["est"][i][0] += d
        cases = [
            (("P4", 998, 950), lambda r: sub_err(r, "original"), "errors of original are not |estimate - theta*|"),
            (("R20", 997, 951), lambda r: sub_err(r, "wflat:0.02"), "errors of wflat:0.02 are not"),
            (("E4", 997, 950), lambda r: sub_err(r, "pmix:1"), "errors of pmix:1 are not"),
            (("R4", 999, 950), lambda r: shift(r, "original", "mean", 0.01), "saved posterior means of original are not"),
            (("E20", 999, 951), lambda r: shift(r, "sgate:8", "est", 0.05), "saved posterior means of sgate:8 are not"),
            (("E20", 999, 951), lambda r: shift(r, "sgate:8", "est", 0.05), "errors of sgate:8 are not"),
        ]
        bad = [f"{key} {words}" for key, f, words in cases if not tamper(key, f, names[key], words)]
        dt = lambda d: lambda r: at(r, "original", "mae", fi_(r, "original"), res(r, "original")["mae"][fi_(r, "original")] + d)
        ok("stops (PlantSim) where an error is not |estimate - theta*| in minutes: flat's error in place of original's, "
           "wflat:0.02's or pmix:1's where original fires; a saved posterior mean that is not its rule's estimate; an estimate "
           "moved (its saved mean and error then disagree); an error off by 1e-5 minutes stops, by 1e-7 (within the rounding "
           "allowance 2e-6) passes", not bad and tamper(("P20", 997, 951), dt(1e-5), "errors of original are not")
           and not tamper(("P20", 997, 951), dt(1e-7)) and S.ERR_TOL == 2e-6, "; ".join(bad[:3]))

        def same(r):
            o = json.loads((d / f"{names['R4', 997, 950]}.json").read_text(encoding="utf-8"))
            r["queries"], r["real_info"]["labels"] = o["queries"], o["real_info"]["labels"]
            r["borrow"] = o["borrow"]
        ok("stops: a stream twice (both runs named)", tamper(("R4", 997, 951), same, "R4_s997_k950", "R4_s997_k951",
                                                              "same stream"))
        rb = lambda r, p_: next(st for st in r["streams"] if st["phase"] == p_)["borrow"]
        fr1 = lambda r, rl, v: next(x for x in rb(r, "reset") if x[rl]["fired"] == v and not x["no_hist"])
        cases = [
            (("H_nr10", 998, None), put(["config", "cfg", "n_segments"], lambda v: 12), "cfg"),
            (("P", 997, None), put(["config", "v44", "v52", "wflat"], lambda v: 0.02), "wflat"),
            (("H", 999, None), put(["config", "v44", "v52", "lam0"], lambda v: 0.25), "lam0"),
            (("P_nr18w", 999, None), lambda r: rb(r, "random").pop(), "phase random"),
            (("H_stairs80", 998, None), lambda r: fr1(r, S.LAM, False)[S.LAM].__setitem__("est_rec", 1.0), "est_rec"),
            (("P_stairs80", 997, None), lambda r: fr1(r, S.LAM, True)[S.LAM].__setitem__("est_rec", 9.0), "est_rec"),
            (("H", 998, None), lambda r: fr1(r, "pmix:1", True)["pmix:1"].pop("lam"), "without lam"),
            (("P", 998, None), lambda r: fr1(r, "original", False)["original"].__setitem__("err", 9.0), "original does not fire"),
            (("H_nr18w", 997, None), lambda r: next(x for x in rb(r, "reset") if x["no_hist"])["sgate:8"].__setitem__("fired", True),
             "fires without history"),
        ]
        bad = [f"{key} {words}" for key, f, words in cases if not tamper(key, f, names[key], words)]
        ok("stops (1-D), naming the run: another setting, the W of another tuned file, lambda_0, a truncated phase, mix's est_rec "
           "not original's estimate, a record without lam, a non-firing rule not flat's, firing without history", not bad,
           "; ".join(bad[:3]))

        def sub1(r):                     # flat's error in place of original's where it fires (at the largest difference)
            x = max((x for x in rb(r, "reset") if x["original"]["fired"]), key=lambda x: abs(x["original"]["err"] - x["flat"]["err"]))
            x["original"]["err"] = x["flat"]["err"]

        def add(key, d):                 # a field of the fourth record of phase random moved by d
            return lambda r: rb(r, "random")[3].__setitem__(key, rb(r, "random")[3][key] + d)

        def de(d):                       # original's error moved by d where it fires
            return lambda r: (lambda x: x["original"].__setitem__("err", x["original"]["err"] + d))(fr1(r, "original", True))
        cases = [
            (("P", 999, None), sub1, "errors of original are not |estimate - theta*|"),
            (("H_nr10", 999, None), add("est_local", 0.1), "the local error is not"),
            (("P_nr10", 998, None), add("theta_star", 0.05), "errors of flat are not"),
            (("H_nr18w", 998, None), lambda r: rb(r, "reset")[2].pop("theta_star"), "theta_star"),
        ]
        bad = [f"{key} {words}" for key, f, words in cases if not tamper(key, f, names[key], words)]
        ok("stops (1-D) where an error is not |estimate - theta*|: flat's error in place of original's where it fires, the local "
           "estimate moved, theta* moved, theta* missing; an error off by 1e-8 stops, by 1e-10 (within TOL) passes", not bad
           and tamper(("P_stairs80", 999, None), de(1e-8), "errors of original are not")
           and not tamper(("P_stairs80", 999, None), de(1e-10)), "; ".join(bad[:3]))

        def revisit(r):
            for st in r["streams"]:
                for x in st["borrow"]:
                    if x["seg"] == 3:
                        x["visit"] = "rev"
        ok("stops: a revisit in a non-recurring setting (reading 2's settings would change)",
           tamper(("H_nr10", 997, None), revisit, "settings with revisits"))
        p_ = d / f"{names['E4', 999, 950]}.json"
        keep = p_.read_text(encoding="utf-8")
        p_.write_text(keep[: len(keep) // 2], encoding="utf-8")
        ok("stops: a truncated file (not readable JSON), named", refused(lambda: S.main(args), "E4_s999_k950", "not readable JSON"))
        p_.write_text(keep, encoding="utf-8")
        ok("... every file restored: the summary passes again", refused(lambda: S.main(args)) is False)
        (d / f"{names['H_stairs80', 997, None]}.json").unlink()
        ok("stops: a run missing", refused(lambda: S.main(args), "1 of 60 runs missing", "H_stairs80_s997"))


# ------------------------------------------------------------------------------------------------ readings at their limits
def comfortable() -> tuple:
    """(MP, M1) with every condition comfortably met (the fields readings() reads)."""
    cell = lambda fr, gain, allr, seeds=(0.95, 0.95, 0.95): dict(first=dict(ratio=fr, ratio_seeds=dict(zip(S.SEEDS, seeds))),
                                                                 gain=gain, all=dict(ratio=allr))
    MP = {}
    for k in S.ARMS:
        cells = {c: cell(1.0, 0.0, 1.0, (1.0, 1.0, 1.0)) for c in S.CELLS}
        cells[S.VETO], cells[S.REF], cells[S.ORIGINAL] = cell(0.95, 0.10, 0.9), cell(1.10, 0.10, 0.9, (1.1, 1.1, 1.1)), \
            cell(1.20, 0.12, 0.9)
        MP[k] = dict(cells=cells, calib={c: {"theta* < 30": {"all": dict(cov=0.9)}} for c in S.CAL_CELLS})
    M1 = {}
    for k in S.SET1:
        cells = {c: cell(1.0, 0.0, 1.0) for c in S.CELLS}
        cells[S.VETO], cells[S.REF], cells[S.ORIGINAL] = cell(0.95, 0.10, 0.80), cell(1.0, 0.1, 0.85), cell(1.0, 0.12, 0.9)
        M1[k] = dict(cells=cells)
    return MP, M1


def t_readings():
    MP, M1 = comfortable()
    r = S.readings(MP, M1)
    ok("comfortable numbers: keep, the 1-D conditions met, adopt generally", r["verdict"] == S.KEEP and r["one_d_met"]
       and r["adopt_generally"] and "general" not in r and r["statement"].startswith("the veto may be adopted generally")
       and len(r["plant"]) == 10 and len(r["adoption"]) == 11)

    def run(edit, port=False):
        mp, m1 = copy.deepcopy(MP), copy.deepcopy(M1)
        edit(mp, m1)
        x = S.readings(mp, m1)
        return x["one_d_met"] if port else x["verdict"] == S.KEEP, x

    def cellset(F, k, c, path, v):
        x = F[k]["cells"][c]
        for p in path[:-1]:
            x = x[p]
        x[path[-1]] = v
    eps = (0.0, 1e-10, 1e-6)                        # at the limit, within TOL, beyond it
    for k in S.REAL:
        res = [run(lambda mp, m1, e=e: cellset(mp, k, S.VETO, ["first", "ratio"], 1.02 + e))[0] for e in eps]
        ok(f"reading 1, {k}: first ratio 1.02 keeps, 1.02 + 1e-10 keeps, 1.02 + 1e-6 drops", res == [True, True, False])
    for k in ("E4", "E20"):
        ok(f"reading 1 not read in the synthetic arm {k}", run(lambda mp, m1: cellset(mp, k, S.VETO, ["first", "ratio"], 3.0))[0])
    for k in S.REPLAY:
        res = [run(lambda mp, m1, e=e: cellset(mp, k, S.VETO, ["gain"], 2 / 3 * 0.12 - e))[0] for e in eps]
        ok(f"reading 2, {k}: gain (2/3) x 0.12 keeps, - 1e-10 keeps, - 1e-6 drops", res == [True, True, False])
        res = [run(lambda mp, m1, e=e: (cellset(mp, k, S.ORIGINAL, ["gain"], -0.3), cellset(mp, k, S.VETO, ["gain"], -e)))[0]
               for e in eps]
        ok(f"reading 2, {k}: (0.45, 0.02)'s gain negative -> the limit is 0 (0 and -1e-10 keep, -1e-6 drops)",
           res == [True, True, False])
        ok(f"reading 2, {k}: the limit is (0.45, 0.02)'s gain, not (0.45, 0.25)'s",
           run(lambda mp, m1: cellset(mp, k, S.REF, ["gain"], 5.0))[0]
           and not run(lambda mp, m1: cellset(mp, k, S.ORIGINAL, ["gain"], 5.0))[0])
    ok("reading 2 not read in plant1 (no revisits)", run(lambda mp, m1: cellset(mp, "P4", S.VETO, ["gain"], math.nan))[0])
    for e in eps:
        k3 = run(lambda mp, m1, e=e: [cellset(mp, k, S.REF, ["first", "ratio"], 0.95 + 0.01 - e) for k in S.FOUR])
        ok(f"reading 3: mean ratio = (0.45, 0.25)'s - 0.01 + {e:g}: " + ("keep" if e < 1e-9 else "drop"), k3[0] == (e < 1e-9))
    ok("reading 3: the margin is read on the mean of the two settings (R20, P20 have no role)",
       run(lambda mp, m1: [cellset(mp, k, S.REF, ["first", "ratio"], 0.5) for k in ("R20", "P20")])[0]
       and not run(lambda mp, m1: (cellset(mp, "R4", S.REF, ["first", "ratio"], 0.90), cellset(mp, "P4", S.REF, ["first", "ratio"], 0.99)))[0])
    for seeds, want in (((0.95, 0.95, 1.2), True), ((0.95, 1.2, 1.2), False), ((0.95, 1.1, 1.1 - 1e-10), False),
                        ((0.95, 1.1 - 2e-9, 1.2), True)):
        x = run(lambda mp, m1, seeds=seeds: [cellset(mp, k, S.VETO, ["first", "ratio_seeds"], dict(zip(S.SEEDS, seeds)))
                                             for k in S.FOUR])
        ok(f"reading 3, seeds: the veto {seeds} against 1.1 in every seed -> lower in "
           f"{x[1]['plant'][7]['value']:.0f} -> {'keep' if want else 'drop'}", x[0] == want)
    ok("reading 3, seeds: the mean of the seed's two ratios (R4 lower, P4 higher, mean lower)",
       run(lambda mp, m1: (cellset(mp, "R4", S.VETO, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (0.9, 0.9, 0.9)))),
                           cellset(mp, "P4", S.VETO, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (1.25, 1.25, 1.25))))))[0])
    for k in S.REPLAY:
        res = [run(lambda mp, m1, e=e: mp[k]["calib"][S.VETO]["theta* < 30"]["all"].__setitem__("cov", 0.88 - e))[0] for e in eps]
        ok(f"reading 4, {k}: coverage = (0.45, 0.25)'s - 0.02 keeps, - 1e-10 keeps, - 1e-6 drops", res == [True, True, False])
    ok("reading 4 not read in P4, E4 (coverage there has no role)",
       run(lambda mp, m1: [mp[k]["calib"][S.VETO]["theta* < 30"]["all"].__setitem__("cov", 0.1) for k in ("P4", "E4")])[0])
    x = run(lambda mp, m1: (cellset(mp, "R4", S.VETO, ["first", "ratio"], math.nan),
                            mp["R20"]["calib"][S.VETO]["theta* < 30"]["all"].__setitem__("cov", math.nan)))
    ok("nan fails (reading 1 R4, reading 4 R20 named; reading 3 fails with the nan mean)", not x[0]
       and x[1]["failed"] == ["1 R4", "3 R4 + P4", "4 R20"])
    desc = (S.LAM, "sgate:8", "pmix:1")
    ok("mix:log:0, sgate:8 and pmix:1 have no role (cannot rescue, cannot fail)",
       run(lambda mp, m1: [cellset(mp, k, c, ["first", "ratio"], 5.0) for k in S.REAL for c in desc])[0]
       and not run(lambda mp, m1: (cellset(mp, "R4", S.VETO, ["first", "ratio"], 1.5),
                                   [cellset(mp, "R4", c, ["first", "ratio"], 0.5) for c in desc]))[0])
    for k in S.SET1:
        res = [run(lambda mp, m1, e=e: cellset(m1, k, S.VETO, ["first", "ratio"], 1.02 + e), True)[0] for e in eps]
        ok(f"general adoption, reading 1 in {k}: 1.02 / + 1e-10 met, + 1e-6 not", res == [True, True, False])
    for k in S.RECUR1:
        res = [run(lambda mp, m1, e=e: cellset(m1, k, S.VETO, ["gain"], 0.08 - e), True)[0] for e in eps]
        ok(f"general adoption, reading 2 in {k}: (2/3) x 0.12 limit", res == [True, True, False])
        res = [run(lambda mp, m1, e=e: (cellset(m1, k, S.ORIGINAL, ["gain"], -0.2), cellset(m1, k, S.VETO, ["gain"], -e)), True)[0]
               for e in eps]
        ok(f"general adoption, reading 2 in {k}: (0.45, 0.02)'s gain negative -> limit 0", res == [True, True, False])
    ok("general adoption, reading 2 not read in the non-recurring settings",
       run(lambda mp, m1: [cellset(m1, k, S.VETO, ["gain"], -1.0) for k in S.SET1 if k not in S.RECUR1], True)[0])
    res = [run(lambda mp, m1, e=e: [cellset(m1, k, S.VETO, ["all", "ratio"], 0.85 - e) for k in S.SET1], True)[0]
           for e in (2e-9, 0.0, 1e-10)]
    ok("general adoption, reading 3: strictly lower eight-setting mean ratio (0.85 - 2e-9 met; equal, or lower by 1e-10, not)",
       res == [True, False, False])
    x = run(lambda mp, m1: cellset(m1, "H", S.VETO, ["first", "ratio"], 1.5))[1]
    ok("keep, 1-D not met: the veto for PlantSim only (one_d_met and adopt_generally false)", x["verdict"] == S.KEEP
       and not x["one_d_met"] and not x["adopt_generally"]
       and x["statement"] == "the veto for PlantSim only; elsewhere eps 0.45, W 0.25 without the veto stays")
    x = run(lambda mp, m1: cellset(mp, "P20", S.VETO, ["first", "ratio"], 1.5))[1]
    ok("drop (P20 named), 1-D met: the veto dropped, the 1-D readings have no role (one_d_met true, adopt_generally false)",
       x["verdict"] == S.DROP and x["one_d_met"] is True and x["adopt_generally"] is False and "general" not in x
       and x["failed"] == ["1 P20"] and x["statement"].startswith("eps 0.45, W 0.25 without the veto stays"))
    x = run(lambda mp, m1: (cellset(mp, "P20", S.VETO, ["first", "ratio"], 1.5), cellset(m1, "H", S.VETO, ["first", "ratio"], 1.5)))[1]
    ok("drop, 1-D not met: one_d_met and adopt_generally false, the same statement", x["verdict"] == S.DROP
       and x["one_d_met"] is False and x["adopt_generally"] is False
       and x["statement"].startswith("eps 0.45, W 0.25 without the veto stays"))
    x = run(lambda mp, m1: [cellset(mp, k, S.VETO, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (1.2, 1.2, 1.2))))
                            or cellset(mp, k, S.REF, ["first", "ratio"], 1.0) or cellset(mp, k, S.VETO, ["first", "ratio"], 1.01)
                            for k in S.FOUR])[1]
    ok("both conditions of reading 3 fail: named once", x["failed"] == ["3 R4 + P4"]
       and [c["met"] for c in x["plant"] if c["reading"] == "3"] == [False, False])
    ok("the limits, cells and settings of the specification", S.LIMITS == dict(first=1.02, gain=2 / 3, margin=0.01, seeds=2, cov=0.02)
       and S.TOL == 1e-9 and S.CELLS[S.REF] == "original" and S.CELLS[S.ORIGINAL] == "wflat:0.02" and S.CELLS[S.VETO] is None
       and S.REAL == ("R4", "R20", "P4", "P20") and S.FOUR == ("R4", "P4") and S.REPLAY == ("R4", "R20") and S.RECUR1 == ("H", "P")
       and len(S.SET1) == 8 and len(S.runs()) == 204 and S.SEEDS == (1080, 1081, 1082) and S.LAM_CUT == CUT and S.W == 0.25
       and sorted({k for _, _, k in S.runs() if k is not None}) == list(range(400, 430)))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_lambda_math, t_precheck, t_readings, t_summary, t_launcher, t_crn, t_lambda_real):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
