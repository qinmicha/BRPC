"""Fast theta-only screen of retrieval priors (version "v4.1 fast screen"; docs/notes/recall_versions.md and the workdoc
section of the same name).  Run from the repository root with the project's interpreter:

    python -m calib.recall.quick_theta_screen                                   # design H with the gate, seed 10, both phases
    python -m calib.recall.quick_theta_screen --seeds 10 11 12 --particles 1024
    python -m calib.recall.quick_theta_screen --design S --batch_size 6 --seeds 10 11 12
    python -m calib.recall.quick_theta_screen --cfg lam=0.5 min_sep=0.5 --json screen.json
    python -m calib.recall.quick_theta_screen --grid lam=0,0.25,0.5,1 --seeds 10 11 12

What it computes.  One MultiRegime stream per (seed, phase) (multiregime.make_stream with the MRConfig of the options)
with KNOWN segment boundaries (the true ones), and only the particle theta fuser of the particle fused head
(theta_fuse_pf.ParticleThetaFuser; q, h, w_flat and the search eps, beta, m of the tuned file):
  * history: when a segment ends, the fuser's filter and smoother over it (close_segment); the candidate entrances of a
    later query are the batches a of CLOSED segments with a + m - 1 <= segment end (the search-phase entrances of
    driver.Tracker); the current segment never enters its own history;
  * query (search step) at batch t = tau + n - 1, n = 1..horizon: the response rule of the method on the mean curves
    (driver.pair_e on the J-grid, window W0: D^2(a) = mean_r e(tau + r, a + r) over r < n; Q_t = {D^2 <= eps^2}; the
    softmax of -beta n D^2 on Q_t, top max_ent with q >= q_floor: driver.select_q), then one theta prior per screened
    source (PRIORS), each filtered over the batches tau..t (prior_sample + filter_from); estimate = the weighted mean after
    batch t, error = |estimate - theta*_t| (the estimator behind the theta_err of a full run's row of batch t + 1, whose
    theta_filt is the posterior after batch t; revisits n = 1..3 are the rows of "rev3"); an empty selection is U[0, 3]
    alone (prior_sample's flat_only path; also with w_flat = 0);
  * common random numbers: at a query every prior draws its particles and filter moves from ONE generator (seed, stream
    number, t), so two priors differ only through their entrance sets and weights; every random selection has a
    generator of its own (seed, stream number, t, tag).  The stream number is the one of a full run's oracle job
    (theta_fuse_pf.stream_id with the local learner PS-Oracle-BRPC-F[-Gate]) and the fuser has that job's fuser seed:
    with --particles 1024 the history (the smoothed laws) is exactly that job's.
  * the screen draws the prior and filter of every query afresh from that per-query generator, whereas a head of a full
    run carries persistent generators through the whole stream (one for its prior and filter draws, one for its random
    selections): same history, same estimator, other draws.  Agreement with a full run is statistical (in the mean over
    queries and seeds), never bit-exact.
A source triggers ("fires") at a query when its rule retains at least one entrance: "grid" sources when the grid rule's
Q_t is not empty (the method's search), "obs" sources when the observed-input rule's Q_t is not empty, "always" at every
query.  A source that does not fire keeps the local estimate = the flat prior U[0, 3] filtered over tau..t (the "local"
learner of the screen; it IS the flat source, so "local" is not listed separately).  Hard decisions: one source at a
time, no mixture.

Sources (PRIORS; "oracle" = its selection reads the true regime labels or the true theta, a diagnostic, not a method):
  distance        the grid rule's retained entrances and weights (the method)
  top1            its response-nearest entrance alone, weight 1
  random-k        k_t entrances (k_t = the grid rule's count) uniformly without replacement, equal weights
  random-1        one entrance uniformly (a draw of its own)
  random-k-x      oracle: k_t uniformly among the candidates whose regime differs from the current true regime (fewer if
                  fewer exist; none left: U[0, 3] alone, as for every empty selection)
  random-1-x      oracle: one such
  all             every candidate entrance, equal weights (all history); fires with the grid rule
  all-always      the same at every query with candidates, no distance, no trigger
  oracle-k        oracle: the k_t candidates nearest in the true-theta distance d_theta, the grid weights in that order
  oracle-1        oracle: the d_theta-nearest candidate alone
  ind-all         every entrance of an independent stream (seed + 100000, same configuration; its own fuser, all of its
                  segments closed: the full history of that stream), equal weights
  ind-random-k    k_t of those uniformly
  flat            U[0, 3] (= local; fires with the grid rule, so its matched MAE is over the grid rule's steps)
  flat-informed   U[lo, hi], [lo, hi] = range of the smoothed theta means of every batch of the closed segments so far
  obs             the observed-input rule (HeadSpec.dist = "obs" of v4, driver.pair_e): its own trigger, count, weights
  obs-rank        ranking by the observed-input distance, trigger, count k_t and weights of the grid rule
  grid-rank       ranking by the grid distance, trigger, count and weights of the observed-input rule
  random-1-of-k   only when listed in --priors: the random-1 of the first screening script, a uniform member of the
                  random-k set drawn after it from the random-k generator (same law as random-1, other draws)
The observed-input distance differs from the grid distance only at current batches whose inputs miss a quarter of
[0, 1].  When EVERY batch of every stream of a run reaches all four quarters (with the stratified inputs of
multiregime: design S with batch_size 4 or >= 6), the obs sources equal distance and are left out unless listed in
--priors; otherwise (design H; design S with batch_size 5 or <= 3) they are computed.  The run's line "obs sources"
says which.
d_theta(a)^2 = mean_r (theta*_{tau+r} - theta*_{a+r})^2 over r < n (for the independent stream with its theta*).

Reported per visit type (revisits; first visits = segments of a regime not seen before, queries with candidates):
match rate, mean k, matched MAE, matched MAE split by "no theta update yet" (every batch tau..t gated: no input reached all
four quarters) / "at least one update", d_theta of the set (weighted), weight on the current true regime, share of sets
holding the current true regime, and the paired differences "distance - P" and "all - P" over ALL queries (a source
that does not fire counts with the local estimate, so two sources with the same trigger differ by 0 there; negative =
the reference has the smaller error).  Seeds: the queries of a seed's streams (phases) are pooled; with >= 2 seeds the
table holds the means over seeds, with >= 3 seeds also the paired 95% t interval over seeds of every difference (also
of distance - P by n with --by_n).  Distinct seeds and phases only (a repeated seed is the same stream).
--grid KEY=V1,V2,...: one run per value (values split at the top-level commas, so --grid batch_sizes_H=[6,10],[20,40]
gives two values; KEY = an MRConfig field or particles, gate, horizon, phase; phase_mode = phase); every value is
checked and every stream built before the first run; the JSON is written before the tables are printed; the series
table has a column for every source of any run (blank where a run has none).

What the screen cannot show: no change detection (known boundaries only: the oracle tau source; no wCUSUM / BOCPD), no
discrepancy, no forecast and no M1 mixture (theta of a hard head only), hard decisions only; first visits only where a
candidate exists; no query-by-query match with a full run (other draws, above).  Small --particles (the default 256) under-samples the uniform-jump part of the fuser's transition
(h = 0.02: about 5 of 256 particles per batch), which matters most where a few partial batches leave theta poorly
identified (the mixed-coverage cell without the gate); confirm a trend with --particles 1024 before a full run.

Checks: python -m calib.recall.test_quick_theta_screen
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional, Sequence

import numpy as np

from .driver import HeadSpec, ObsDist, pair_e, quarter_mask, select_q
from .fingerprint import FPConfig, fingerprints, fingerprints_and_states
from .multiregime import MRConfig, make_stream
from .oracle import response_rank, select_all, select_oracle, select_random
from .theta_fuse_pf import TAG, ParticleThetaFuser, stream_id

ROOT = Path(__file__).resolve().parents[2]
TUNED = "figs/recall/s02/v4o/tuned_v4o.json"
LOCAL = "PS-Oracle-BRPC-F"     # local learner of a full run's oracle job: its name (with "-Gate") enters the stream number
IND_OFFSET = 100000            # seed offset of the independent stream
T_FILTER = 712                 # tag of the generator of every prior's particles and filter moves at a query
T_SEL = {"random-k": 711, "random-1": 713, "random-k-x": 714, "random-1-x": 715, "ind-random-k": 716}   # selection tags

# name -> (trigger, oracle?)
PRIORS: Dict[str, tuple] = {
    "distance": ("grid", False), "top1": ("grid", False), "random-k": ("grid", False), "random-1": ("grid", False),
    "random-k-x": ("grid", True), "random-1-x": ("grid", True), "all": ("grid", False), "all-always": ("always", False),
    "oracle-k": ("grid", True), "oracle-1": ("grid", True), "ind-all": ("grid", False), "ind-random-k": ("grid", False),
    "flat": ("grid", False), "flat-informed": ("grid", False),
    "obs": ("obs", False), "obs-rank": ("grid", False), "grid-rank": ("obs", False),
    "random-1-of-k": ("grid", False)}
OBS_PRIORS = ("obs", "obs-rank", "grid-rank")
EXTRA = ("random-1-of-k",)     # computed only when listed in --priors
REFS = ("distance", "all", "flat")          # always computed (references of the differences; flat = local)
GRID_COLS = ("top1", "random-k", "random-1", "all", "flat", "oracle-k", "obs")


# ------------------------------------------------------------------------------------------------ settings and streams
def load_settings(path: str = TUNED, alt: str = "e0.45") -> dict:
    p = Path(path)
    if not p.is_file() and not p.is_absolute():
        p = ROOT / path
    d = json.loads(p.read_text(encoding="utf-8"))
    a = next(x for x in d["alt"] if x["name"] == alt)
    tf = d["tf"]
    return dict(tuned=str(path), alt=alt, sigma_eps=float(d["sigma_eps"]), eps=float(a["eps"]), beta=float(a["beta"]),
                m=int(a["m"]), q=float(tf["q"]), h=float(tf["h"]), wflat=float(tf["wflat"]))


def parse_value(s: str):
    """A value of --cfg / --grid: JSON when it parses (numbers, true / false, null, lists), else the string."""
    try:
        return json.loads(s)
    except (TypeError, ValueError):
        return s


def make_cfg(kw: dict) -> MRConfig:
    """MRConfig from field = value pairs; any field of MRConfig is accepted (also fields added later), others refused."""
    fields = {f.name: f for f in dataclasses.fields(MRConfig)}
    out = {}
    for k, v in kw.items():
        if k not in fields:
            raise SystemExit(f"{k!r} is not a field of MRConfig (fields: {', '.join(fields)})")
        d = fields[k].default
        if isinstance(d, bool):
            v = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "on")
        elif isinstance(d, tuple) and isinstance(v, list):
            v = tuple(v)
        elif isinstance(d, float) and isinstance(v, int) and not isinstance(v, bool):
            v = float(v)
        elif isinstance(d, int) and not isinstance(d, bool) and isinstance(v, float) and v.is_integer():
            v = int(v)
        out[k] = v
    return MRConfig(**out)


def _fuser(seed: int, sid: int, S: dict, M: int, gate: bool) -> ParticleThetaFuser:
    """The particle fuser with the seed of a full run's fuser of the same stream (tf_pseed 0)."""
    return ParticleThetaFuser(S["sigma_eps"], q=S["q"], hazard=S["h"], gate=gate, M=M,
                              seed=(int(seed), TAG, 1, int(sid), int(round(S["q"] * 1e6)), int(round(S["h"] * 1e6)), int(M), 0))


def _sid(st, gate: bool) -> int:
    return stream_id(st, SimpleNamespace(local_method=LOCAL + ("-Gate" if gate else ""), tau_source="oracle"))


def independent_history(seed: int, cfg: MRConfig, gate: bool, M: int, S: dict) -> SimpleNamespace:
    """The independent stream (seed + IND_OFFSET, same configuration) with every segment closed in its own fuser: its
    entrances (a + m - 1 <= segment end) and true theta (evaluation only)."""
    st = make_stream(int(seed) + IND_OFFSET, cfg)
    pf = _fuser(int(seed) + IND_OFFSET, _sid(st, gate), S, M, gate)
    for b in st.batches:
        pf.add_batch(b["x"], b["y"])
    ents = []
    for seg in st.segments:
        s, e = seg["tau"], seg["tau"] + seg["len"] - 1
        pf.close_segment(s, e)
        ents.extend(range(s, e - S["m"] + 2))
    return SimpleNamespace(pf=pf, ents=np.asarray(ents, int), th=np.array([float(b["th"]) for b in st.batches]))


# ------------------------------------------------------------------------------------------------------------ one query
def _rule(sp: HeadSpec, D2: np.ndarray, n: int) -> Optional[dict]:
    """The search rule of the method on the window distances D2 (driver.head_step): None without a match."""
    inQ = D2 <= sp.eps ** 2
    if not inQ.any():
        return None
    q, keep, qsel = select_q(sp, -sp.beta * n * D2, inQ)
    return dict(pos=np.flatnonzero(inQ)[keep], w=qsel, rank=response_rank(D2, inQ, q), k=len(qsel))


def _query(c: SimpleNamespace, tau: int, n: int, ents: np.ndarray, visit: str) -> dict:
    t = tau + n - 1
    S, M = c.S, c.M
    r = np.arange(n)
    ia = (ents[:, None] + r[None, :]).reshape(-1)
    ic = np.repeat((tau + r)[None, :], len(ents), 0).reshape(-1)
    D2g = pair_e(c.spg, c.tr, c.mu, ia, ic).reshape(len(ents), n).mean(1)
    g = _rule(c.spg, D2g, n)
    D2o = o = None
    if c.obs:
        D2o = pair_e(c.spo, c.tr, c.mu, ia, ic).reshape(len(ents), n).mean(1)
        o = _rule(c.spo, D2o, n)
    d2t = ((c.th[ia] - c.th[ic]) ** 2).reshape(len(ents), n).mean(1)      # true-theta distance (evaluation, oracles)
    cur = c.reg[t]
    ereg = c.reg[ents]
    grank = g["rank"] if g is not None else response_rank(D2g, np.zeros(len(ents), bool), None)

    def sel_rng(p: str):
        return np.random.default_rng([c.seed, c.sid, int(t), T_SEL[p]])

    def estimate(fu, a, w, flat_only=False, rng_flat=None) -> float:
        rng = np.random.default_rng([c.seed, c.sid, int(t), T_FILTER])      # common to every prior of this query
        if rng_flat is not None:                       # U[lo, hi] by the systematic draw prior_sample makes for U[0, 3]
            lo, hi = rng_flat
            th0 = lo + (hi - lo) * ((rng.random() + np.arange(M)) / M)
        else:
            # an empty selection is U[0, 3] alone (flat_only): the same particles as the mixture with only its flat part
            # when w_flat > 0, and no mixture without components when w_flat = 0
            th0, _ = fu.prior_sample(a, w, S["wflat"], flat_only or len(a) == 0, M, rng)
        th, wt, _ = c.pf.filter_from(th0, tau, t, rng)
        return float(wt @ th)

    rec = dict(visit=visit, n=n, t=int(t), tau=int(tau), n_cand=int(len(ents)), theta_star=float(c.th[t]),
               skipped=bool(all(c.pf.data[b] is None for b in range(tau, t + 1))),
               k_grid=int(g["k"]) if g is not None else 0, k_obs=(int(o["k"]) if o is not None else 0) if c.obs else -1)
    est_loc = estimate(c.pf, [], [], flat_only=True)
    rec["est_local"] = est_loc
    rec["err_local"] = abs(est_loc - c.th[t])
    lo_hi = (min(c.means), max(c.means))
    rec["flat_lo"], rec["flat_hi"] = lo_hi
    for p in c.priors:
        trig = PRIORS[p][0]
        rule = g if trig == "grid" else o if trig == "obs" else dict(k=len(ents))
        out = dict(fired=rule is not None, est=float("nan"), err=float("nan"), k=float("nan"), dth=float("nan"),
                   wtrue=float("nan"), has=float("nan"))           # k: set size (nan for the flat sources)
        rec[p] = out
        if rule is None:
            continue
        fu, pos, w, ind = c.pf, None, None, False
        if p == "distance":
            pos, w = g["pos"], g["w"]
        elif p == "top1":
            pos, w = g["pos"][:1], np.ones(1)
        elif p in ("random-k", "random-1"):
            pos, w = select_random(sel_rng(p), len(ents), g["k"] if p == "random-k" else 1, g["rank"])
        elif p == "random-1-of-k":          # the first screening script's random-1: a uniform member of the random-k set
            rng = sel_rng("random-k")
            pk, _ = select_random(rng, len(ents), g["k"], g["rank"])
            pos, w = pk[[int(rng.integers(g["k"]))]], np.ones(1)
        elif p in ("random-k-x", "random-1-x"):
            other = np.flatnonzero(ereg != cur)
            kk = min(g["k"] if p == "random-k-x" else 1, len(other))
            pp, w = select_random(sel_rng(p), len(other), kk, g["rank"][other])
            pos = other[pp]
        elif p in ("all", "all-always"):
            pos, w = select_all(len(ents), grank)
        elif p in ("oracle-k", "oracle-1"):
            pos, w = select_oracle(d2t, g["rank"], g["w"], "match" if p == "oracle-k" else "top1")
        elif p in ("ind-all", "ind-random-k"):
            fu, ind = c.ind.pf, True
            ni = len(c.ind.ents)
            if p == "ind-all":
                pos, w = select_all(ni, np.arange(ni)) if ni else (np.zeros(0, int), np.zeros(0))
            else:
                pos, w = select_random(sel_rng(p), ni, min(g["k"], ni), np.arange(ni))
        elif p == "obs":
            pos, w = o["pos"], o["w"]
        elif p == "obs-rank":
            pos, w = select_oracle(D2o, g["rank"], g["w"], "match")
        elif p == "grid-rank":
            pos, w = select_oracle(D2g, o["rank"], o["w"], "match")
        elif p == "flat":
            out.update(est=est_loc, err=rec["err_local"])
            continue
        elif p == "flat-informed":
            e = estimate(c.pf, [], [], rng_flat=lo_hi)
            out.update(est=e, err=abs(e - c.th[t]))
            continue
        else:
            raise ValueError(p)
        w = np.asarray(w, float)
        if ind:
            a = c.ind.ents[pos]
            d2 = ((c.th[tau + r][None, :] - c.ind.th[a[:, None] + r[None, :]]) ** 2).mean(1) if len(a) else np.zeros(0)
        else:
            a = ents[pos]
            d2 = d2t[pos]
            out.update(wtrue=float(w @ (ereg[pos] == cur)) if len(pos) else 0.0,
                       has=float((ereg[pos] == cur).any()) if len(pos) else 0.0)
        e = estimate(fu, a, w)
        out.update(est=e, err=abs(e - c.th[t]), k=int(len(pos)), dth=float(w @ np.sqrt(d2)) if len(pos) else float("nan"))
    return rec


def screen_stream(seed: int, cfg: MRConfig, gate: bool, M: int, horizon: int, S: dict, priors: Sequence[str],
                  stream=None) -> dict:
    """Every query of one stream (stream: a prebuilt Stream instead of make_stream(seed, cfg), for checks)."""
    t0 = time.perf_counter()
    st = make_stream(int(seed), cfg) if stream is None else stream
    sid = _sid(st, gate)
    obs = any(p in OBS_PRIORS for p in priors)
    tr = SimpleNamespace()
    if obs:
        mu, fpo, W, MB = fingerprints_and_states(st.batches, FPConfig())
        tr.obsd = ObsDist(fpo, W, MB, st.batches)
    else:
        mu = fingerprints(st.batches, FPConfig())
    spg = HeadSpec("screen", eps=S["eps"], beta=S["beta"], m=S["m"])         # grid rule (the method)
    c = SimpleNamespace(S=S, M=int(M), seed=int(seed), sid=int(sid), pf=_fuser(seed, sid, S, M, gate), mu=mu, tr=tr,
                        spg=spg, spo=dataclasses.replace(spg, dist="obs"), obs=obs, priors=list(priors),
                        th=np.array([float(b["th"]) for b in st.batches]), reg=np.array([int(b["reg"]) for b in st.batches]),
                        means=[], ind=None)
    if any(p.startswith("ind-") for p in priors):
        c.ind = independent_history(seed, st.cfg, gate, M, S)
    eligible, steps, T = [], [], len(st.batches)
    for seg in st.segments:
        tau, end = seg["tau"], seg["tau"] + seg["len"] - 1
        for b in st.batches[tau:end + 1]:
            c.pf.add_batch(b["x"], b["y"])
        if eligible:
            ents = np.asarray(eligible, int)
            for n in range(1, min(horizon, seg["len"]) + 1):
                steps.append(_query(c, tau, n, ents, "rev" if seg["revisit"] else "first"))
        if end + 1 < T:                                  # only closed segments enter the history of later queries
            c.pf.close_segment(tau, end)
            eligible.extend(range(tau, end - S["m"] + 2))
            c.means.extend(float(c.pf.smo[b][1] @ c.pf.smo[b][0]) for b in range(tau, end + 1))
    return dict(seed=int(seed), phase=st.cfg.phase_mode, sid=int(sid), T=T, n_segments=len(st.segments), steps=steps,
                seconds=time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------------------------ summaries
def _m(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def summarize_steps(steps: Sequence[dict], priors: Sequence[str], visit: str, horizon: int) -> dict:
    """Metrics of the queries of one visit type (see the module text); err of a source that does not fire = local."""
    R = [s for s in steps if s["visit"] == visit]
    out = dict(n_steps=len(R), n_noupd=int(sum(s["skipped"] for s in R)),
               match_grid=_m([s["k_grid"] > 0 for s in R]), priors={})
    if not R:
        return out
    sk = np.array([s["skipped"] for s in R], bool)
    nn = np.array([s["n"] for s in R])
    loc = np.array([s["err_local"] for s in R])

    def eff(p):
        f = np.array([s[p]["fired"] for s in R], bool)
        return f, np.where(f, np.array([s[p]["err"] for s in R]), loc)

    ref = {k: eff(k)[1] for k in ("distance", "all")}
    for p in priors:
        f, e = eff(p)
        d = dict(match=float(f.mean()), k=_m([s[p]["k"] for s, x in zip(R, f) if x]), mae=_m(e[f]),
                 mae_noupd=_m(e[f & sk]), mae_upd=_m(e[f & ~sk]),
                 dth=_m([s[p]["dth"] for s, x in zip(R, f) if x]), wtrue=_m([s[p]["wtrue"] for s, x in zip(R, f) if x]),
                 has=_m([s[p]["has"] for s, x in zip(R, f) if x]),
                 dist_minus=_m(ref["distance"] - e), all_minus=_m(ref["all"] - e),
                 dist_minus_noupd=_m((ref["distance"] - e)[sk]), dist_minus_upd=_m((ref["distance"] - e)[~sk]),
                 mae_n={int(k): _m(e[f & (nn == k)]) for k in range(1, horizon + 1)},
                 dist_minus_n={int(k): _m((ref["distance"] - e)[nn == k]) for k in range(1, horizon + 1)})
        if p == "flat-informed":
            lo = np.array([s["flat_lo"] for s in R]); hi = np.array([s["flat_hi"] for s in R])
            th = np.array([s["theta_star"] for s in R])
            d.update(range_width=_m((hi - lo)[f]), range_covers=_m(((lo <= th) & (th <= hi))[f]))
        out["priors"][p] = d
    return out


DIFFS = ("dist_minus", "all_minus", "dist_minus_noupd", "dist_minus_upd")
DIFFS_N = ("dist_minus_n",)                 # differences by n (dict n -> value)


def tint(x: Sequence[float]) -> tuple:
    """Paired 95% t interval of the mean of per-seed values (nan with fewer than 3 finite values)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size < 3:
        return float("nan"), float("nan")
    from scipy.stats import t as tdist
    h = float(tdist.ppf(0.975, x.size - 1) * x.std(ddof=1) / math.sqrt(x.size))
    return float(x.mean() - h), float(x.mean() + h)


def combine(per_seed: Sequence[dict]) -> dict:
    """Mean over seeds of every metric of a visit type; the t interval of every difference (>= 3 seeds), also by n."""
    out = dict(n_seeds=len(per_seed), n_steps=int(sum(s["n_steps"] for s in per_seed)),
               n_noupd=int(sum(s["n_noupd"] for s in per_seed)), match_grid=_m([s["match_grid"] for s in per_seed]), priors={})
    names = [p for p in PRIORS if any(p in s["priors"] for s in per_seed)]
    for p in names:
        vals = [s["priors"][p] for s in per_seed if p in s["priors"]]
        d = {}
        for k, v in vals[0].items():
            if isinstance(v, dict):
                d[k] = {j: _m([x[k][j] for x in vals]) for j in v}
            else:
                d[k] = _m([x[k] for x in vals])
        for k in DIFFS:
            d[k + "_seeds"] = [x[k] for x in vals]
            d[k + "_ci"] = list(tint(d[k + "_seeds"]))
        for k in DIFFS_N:
            d[k + "_seeds"] = {j: [x[k][j] for x in vals] for j in vals[0][k]}
            d[k + "_ci"] = {j: list(tint(v)) for j, v in d[k + "_seeds"].items()}
        out["priors"][p] = d
    return out


# ------------------------------------------------------------------------------------------------------------- printing
def _f(v, w=7, p=4) -> str:
    return f"{v:{w}.{p}f}" if isinstance(v, (int, float)) and math.isfinite(v) else f"{'-':>{w}}"


def _ci(d: dict, k: str) -> str:
    lo, hi = d.get(k + "_ci", (float("nan"), float("nan")))
    return _f(d[k]) + (f" [{lo:+.4f}, {hi:+.4f}]" if math.isfinite(lo) else "")


def _ci_n(d: dict, n: int) -> str:
    lo, hi = d.get("dist_minus_n_ci", {}).get(n, (float("nan"), float("nan")))
    return _f(d["dist_minus_n"][n]) + (f" [{lo:+.4f}, {hi:+.4f}]" if math.isfinite(lo) else "")


def print_table(title: str, agg: dict, by_n: bool = False, file=None) -> None:
    print(f"\n{title}: {agg['n_steps']} queries, {agg['n_noupd']} without a theta update yet; grid rule match rate "
          f"{_f(agg['match_grid'], 5, 3)}", file=file)
    if not agg["priors"]:
        return
    ci = agg.get("n_seeds", 1) >= 3
    w = 24 if ci else 8
    print(f"  {'source':<14}{'flag':<7}{'trig':<7}{'match':>6}{'k':>7}{'MAE':>8}{'no-upd':>8}{'upd':>8}{'d_theta':>8}"
          f"{'w_true':>7}{'has':>6}  {'dist - P':<{w}}  {'all - P':<{w}}", file=file)
    for p, d in agg["priors"].items():
        trig, orc = PRIORS[p]
        print(f"  {p:<14}{'oracle' if orc else '':<7}{trig:<7}{_f(d['match'], 6, 3)}{_f(d['k'], 7, 1)}{_f(d['mae'], 8)}"
              f"{_f(d['mae_noupd'], 8)}{_f(d['mae_upd'], 8)}{_f(d['dth'], 8)}{_f(d['wtrue'], 7, 3)}{_f(d['has'], 6, 2)}  "
              f"{(_ci(d, 'dist_minus') if ci else _f(d['dist_minus'], 8)):<{w}}  {(_ci(d, 'all_minus') if ci else _f(d['all_minus'], 8)):<{w}}",
              file=file)
    fi = agg["priors"].get("flat-informed")
    if fi is not None and "range_width" in fi:
        print(f"  flat-informed: mean range width {_f(fi['range_width'], 0, 3)}, share of queries with theta* inside "
              f"{_f(fi['range_covers'], 0, 3)}", file=file)
    if by_n:
        ns = sorted(next(iter(agg["priors"].values()))["mae_n"])
        wd = 26 if ci else 8
        print("  matched MAE by n:  " + "  ".join(f"n={k:<6}" for k in ns) + "   distance - P by n"
              + (" [paired 95% t interval]" if ci else "") + ": " + "  ".join(f"n={k:<{wd - 2}}" for k in ns), file=file)
        pad = 19 + (24 if ci else 0)
        for p, d in agg["priors"].items():
            print(f"  {p:<18}" + "  ".join(_f(d["mae_n"][k], 8) for k in ns) + "   " + " " * pad
                  + "  ".join(f"{(_ci_n(d, k) if ci else _f(d['dist_minus_n'][k], 8)):<{wd}}" for k in ns), file=file)


VISITS = (("rev", "revisits"), ("first", "first visits"))
LEGEND = ("\n  dist - P = error(distance) - error(P) over all queries (a source that does not fire keeps the local = flat "
          "estimate); negative: distance has the smaller error.  all - P: the same against all history.  MAE: queries "
          "where P fires; no-upd / upd: no theta update yet (every batch of the segment so far gated) / at least one.")


def gate_flag(gate, design: str) -> bool:
    """A --gate / --grid gate value as a bool: auto (or None) = on for design H (the H + gate cell of the full runs),
    off otherwise; on / off, true / false, 1 / 0; anything else is refused."""
    if gate is None or gate == "auto":
        return design == "H"
    if isinstance(gate, bool):
        return gate
    if isinstance(gate, int) and gate in (0, 1):
        return bool(gate)
    s = str(gate).strip().lower()
    if s in ("on", "true"):
        return True
    if s in ("off", "false"):
        return False
    raise SystemExit(f"gate {gate!r}: auto, on or off")


def _int(v) -> bool:
    return isinstance(v, (int, np.integer)) and not isinstance(v, bool)


def plan_screen(seeds, phases, cfg_kw: dict, gate, M: int, horizon: int, S: dict, priors=None) -> dict:
    """Checks the settings of one run and builds its streams, so that an invalid value stops before anything runs (with
    --grid: before the first run).  Sources: the listed ones and the references; by default every source except EXTRA,
    and the obs sources only when some batch of some stream misses a quarter of [0, 1] (with full coverage the
    observed-input distance is the grid distance, the obs sources equal distance)."""
    seeds, phases = [int(s) for s in seeds], [str(p) for p in phases]
    if not seeds or not phases:
        raise SystemExit("at least one seed and one phase")
    if len(set(seeds)) != len(seeds):
        raise SystemExit(f"--seeds {seeds}: a seed is repeated (the same stream again: no further evidence)")
    if len(set(phases)) != len(phases):
        raise SystemExit(f"--phase {phases}: a phase is repeated")
    if "phase_mode" in cfg_kw:
        raise SystemExit("set the phase with --phase (or --grid phase=...)")
    design = make_cfg(cfg_kw).design
    g = gate_flag(gate, design)
    if not _int(horizon) or not 1 <= horizon <= S["m"]:
        raise SystemExit(f"horizon {horizon!r}: an integer in 1..m = {S['m']} (the search phase)")
    if not _int(M) or M < 2:
        raise SystemExit(f"particles {M!r}: an integer >= 2")
    bad = [p for p in (priors or []) if p not in PRIORS]
    if bad:
        raise SystemExit(f"--priors: unknown {bad}")
    streams = []
    for seed in seeds:
        for ph in phases:
            try:
                streams.append((seed, ph, make_stream(seed, make_cfg(dict(cfg_kw, phase_mode=ph)))))
            except (ValueError, RuntimeError) as e:
                raise SystemExit(f"stream seed={seed} phase={ph} {cfg_kw}: {e}")
    n_b = sum(len(st.batches) for _, _, st in streams)
    n_part = int(sum(quarter_mask(b["x"]) != 15 for _, _, st in streams for b in st.batches))
    if priors:          # the listed sources and the references
        pr = [p for p in PRIORS if p in priors or p in REFS]
    else:               # every source (the observed-input ones only where they can differ from distance)
        pr = [p for p in PRIORS if p not in EXTRA and not (n_part == 0 and p in OBS_PRIORS)]
    return dict(seeds=seeds, phases=phases, cfg_kw=dict(cfg_kw), design=design, gate=g, M=int(M), horizon=int(horizon),
                priors=pr, listed=bool(priors), n_batches=int(n_b), n_partial=n_part, streams=streams)


def _obs_note(plan: dict) -> str:
    part = f"{plan['n_partial']} of {plan['n_batches']} batches miss a quarter of [0, 1]"
    if plan["listed"]:
        return f"obs sources: {'as listed' if any(p in OBS_PRIORS for p in plan['priors']) else 'not listed'} ({part})"
    if plan["n_partial"]:
        return f"obs sources: computed ({part})"
    return f"obs sources: left out ({part}: they equal distance; list them in --priors to compute them)"


def run_plan(plan: dict, S: dict, quiet: bool = False, keep_steps: bool = False) -> dict:
    """The screen of a planned run: a line per stream; returns everything (JSON-ready; tables: print_screen)."""
    g, M, horizon, pr, design = plan["gate"], plan["M"], plan["horizon"], plan["priors"], plan["design"]
    if not quiet:
        print(f"sources: {', '.join(pr)}; {_obs_note(plan)}", flush=True)
    streams, pooled = [], {}
    for seed, ph, st in plan["streams"]:
        r = screen_stream(seed, st.cfg, g, M, horizon, S, pr, stream=st)
        summ = {v: summarize_steps(r["steps"], pr, v, horizon) for v, _ in VISITS}
        if not quiet:
            print(f"seed={seed} phase={ph} design={design} gate={'on' if g else 'off'} M={M}: T={r['T']}, "
                  f"{r['n_segments']} segments, revisit queries {summ['rev']['n_steps']} (grid match "
                  f"{_f(summ['rev']['match_grid'], 0, 3)}), first-visit queries {summ['first']['n_steps']} (grid match "
                  f"{_f(summ['first']['match_grid'], 0, 3)}), {r['seconds']:.1f} s", flush=True)
        streams.append(dict(seed=int(seed), phase=ph, sid=r["sid"], T=r["T"], seconds=r["seconds"], summary=summ,
                            **(dict(steps=r["steps"]) if keep_steps else {})))
        pooled.setdefault(seed, []).extend(r["steps"])       # a seed's queries: its streams (phases) pooled
    seeds_out = {str(s): {v: summarize_steps(pooled[s], pr, v, horizon) for v, _ in VISITS} for s in plan["seeds"]}
    agg = {v: combine([seeds_out[str(s)][v] for s in plan["seeds"]]) for v, _ in VISITS}
    return dict(config=dict(seeds=plan["seeds"], phases=plan["phases"], cfg=plan["cfg_kw"], design=design, gate=bool(g),
                            particles=int(M), horizon=int(horizon), priors=pr,
                            obs=dict(n_batches=plan["n_batches"], n_partial=plan["n_partial"],
                                     computed=any(p in OBS_PRIORS for p in pr))),
                settings=S, streams=streams, seeds=seeds_out, aggregate=agg)


def print_screen(res: dict, by_n: bool = False, per_seed: bool = False, file=None) -> None:
    """The tables of a run: every seed's (per_seed, with >= 2 seeds), then the aggregate."""
    c = res["config"]
    seeds, horizon = c["seeds"], c["horizon"]
    if per_seed and len(seeds) > 1:
        for s in seeds:
            for v, name in VISITS:
                print_table(f"seed {s}, {name} (n = 1..{horizon})", dict(res["seeds"][str(s)][v], n_seeds=1), by_n, file)
    for v, name in VISITS:
        print_table(f"{name} (n = 1..{horizon}), " + (f"mean over {len(seeds)} seeds" if len(seeds) > 1 else f"seed {seeds[0]}")
                    + (" [paired 95% t interval over seeds]" if len(seeds) >= 3 else ""), res["aggregate"][v], by_n, file)
    print(LEGEND, file=file)


def run_screen(seeds, phases, cfg_kw: dict, gate, M: int, horizon: int, S: dict, priors, quiet=False, keep_steps=False,
               by_n=False, per_seed=False) -> dict:
    """plan_screen + run_plan (+ print_screen unless quiet)."""
    res = run_plan(plan_screen(seeds, phases, cfg_kw, gate, M, horizon, S, priors), S, quiet, keep_steps)
    if not quiet:
        print_screen(res, by_n, per_seed)
    return res


def _clean(x):
    """JSON without NaN: non-finite floats become null."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return float(x) if math.isfinite(float(x)) else None
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


TOOL_KEYS = ("particles", "gate", "horizon", "phase")


def split_top(s: str) -> List[str]:
    """Split at the commas outside brackets and double quotes: "[6,10],[20,40]" -> ["[6,10]", "[20,40]"]."""
    out, cur, depth, quote, esc = [], [], 0, False, False
    for ch in s:
        if quote:
            esc, quote = (False, quote) if esc else (ch == "\\", ch != '"')
        elif ch == '"':
            quote = True
        elif ch in "[({":
            depth += 1
        elif ch in "])}":
            depth -= 1
            if depth < 0:
                raise ValueError(f"unbalanced brackets in {s!r}")
        elif ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if quote or depth:
        raise ValueError(f"unbalanced brackets or quotes in {s!r}")
    out.append("".join(cur).strip())
    if any(v == "" for v in out):
        raise ValueError(f"empty value in {s!r}")
    return out


def parse_grid(spec: str) -> tuple:
    """--grid KEY=V1,V2,...: (key, values); phase_mode is an alias of phase (the phase is never an MRConfig value here)."""
    if "=" not in spec:
        raise SystemExit("--grid KEY=V1,V2,...")
    key, vals = spec.split("=", 1)
    key = key.strip()
    key = "phase" if key == "phase_mode" else key
    try:
        return key, [parse_value(v) for v in split_top(vals)]
    except ValueError as e:
        raise SystemExit(f"--grid: {e}")


def print_grid(key: str, rows: List[tuple], cols: Sequence[str], horizon: int, file=None) -> None:
    """Series table of distance - P per grid value; a column for every source of any run, blank where a run has none."""
    hz = "the horizon" if key == "horizon" else horizon
    for v, name in VISITS:
        aggs = [res["aggregate"][v] for _, res in rows]
        ci = max(a.get("n_seeds", 1) for a in aggs) >= 3
        print(f"\ngrid {key}: {name} (n = 1..{hz}); distance - P, mean over seeds"
              + (" [paired 95% t interval]" if ci else ""), file=file)
        cs = [p for p in cols if any(p in a["priors"] for a in aggs)]
        wc = {p: max(28 if ci else 9, len(p) + 2) for p in cs}
        wk = max([12, len(key) + 1] + [len(str(val)) + 1 for val, _ in rows])
        print(f"  {key:<{wk}}{'queries':>8}{'match':>7}{'MAE dist':>9}  " + "".join(f"{p:<{wc[p]}}" for p in cs), file=file)
        for (val, _), a in zip(rows, aggs):
            pd_ = a["priors"]
            cell = {p: ((_ci(pd_[p], "dist_minus") if ci else _f(pd_[p]["dist_minus"], 8)) if p in pd_ else "") for p in cs}
            dist = _f(pd_["distance"]["mae"], 9) if "distance" in pd_ else " " * 9
            print(f"  {str(val):<{wk}}{a['n_steps']:>8}{_f(a['match_grid'], 7, 3)}{dist}  "
                  + "".join(f"{cell[p]:<{wc[p]}}" for p in cs), file=file)


def write_json(path: str, argv, res: dict) -> None:
    out = dict(tool="calib.recall.quick_theta_screen", version="v4.1 fast screen", argv=list(argv), **res)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(_clean(out), indent=1), encoding="utf-8")
    print(f"\nwrote {path}", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, nargs="+", default=[10], help="distinct seeds")
    ap.add_argument("--phase", nargs="+", default=["reset", "random"], help="phase modes (MRConfig.phase_mode), distinct")
    ap.add_argument("--design", default=None, help="MRConfig.design (H or S; default H)")
    ap.add_argument("--batch_size", type=int, default=None, help="MRConfig.batch_size (design S)")
    ap.add_argument("--gate", choices=("auto", "on", "off"), default="auto", help="gated theta step (auto: on for design H)")
    for k, ty in (("lam", float), ("recur", float), ("min_sep", float), ("K", int), ("n_segments", int)):
        ap.add_argument(f"--{k}", type=ty, default=None, help=f"MRConfig.{k}")
    ap.add_argument("--cfg", nargs="*", default=[], metavar="KEY=VALUE", help="any other MRConfig field (JSON values)")
    ap.add_argument("--particles", type=int, default=256)
    ap.add_argument("--horizon", type=int, default=3, help="queries n = 1..horizon of every segment (<= m)")
    ap.add_argument("--priors", nargs="*", default=None, help=f"sources (default: all applicable); {', '.join(PRIORS)}")
    ap.add_argument("--tuned", default=TUNED)
    ap.add_argument("--alt", default="e0.45", help="search settings: the entry of tuned['alt'] with this name")
    ap.add_argument("--json", default=None, help="write everything to this file (before the tables are printed)")
    ap.add_argument("--steps", action="store_true", help="with --json: also every query")
    ap.add_argument("--by_n", action="store_true", help="also the matched MAE and distance - P by n")
    ap.add_argument("--per_seed", action="store_true", help="also the table of every seed")
    ap.add_argument("--grid", default=None, metavar="KEY=V1,V2,...",
                    help=f"sweep one option ({', '.join(TOOL_KEYS)} or an MRConfig field; values split at top-level "
                         f"commas) and print a series table")
    ap.add_argument("--grid_cols", nargs="*", default=list(GRID_COLS), help="sources of the series table")
    a = ap.parse_args(argv)
    argv = list(argv if argv is not None else sys.argv[1:])
    S = load_settings(a.tuned, a.alt)
    cfg_kw = {}
    for k in ("design", "batch_size", "lam", "recur", "min_sep", "K", "n_segments"):
        if getattr(a, k) is not None:
            cfg_kw[k] = getattr(a, k)
    for kv in a.cfg:
        if "=" not in kv:
            ap.error(f"--cfg {kv!r}: KEY=VALUE")
        k, v = kv.split("=", 1)
        cfg_kw[k] = parse_value(v)
    if "phase_mode" in cfg_kw:
        ap.error("set the phase with --phase")
    bad = [p for p in (a.priors or []) if p not in PRIORS] + [p for p in a.grid_cols if p not in PRIORS]
    if bad:
        ap.error(f"--priors / --grid_cols: unknown {bad}")
    priors = list(a.priors) if a.priors else None
    make_cfg(cfg_kw)                                        # refuses unknown fields before anything runs
    print(f"quick theta screen: {S['tuned']} ({S['alt']}: eps={S['eps']}, beta={S['beta']}, m={S['m']}; q={S['q']}, "
          f"h={S['h']}, w_flat={S['wflat']}), seeds {a.seeds}, phases {a.phase}, MRConfig {cfg_kw or 'defaults'}", flush=True)
    if a.grid is None:
        res = run_plan(plan_screen(a.seeds, a.phase, cfg_kw, a.gate, a.particles, a.horizon, S, priors), S,
                       keep_steps=a.steps)
        if a.json:
            write_json(a.json, argv, res)
        print_screen(res, a.by_n, a.per_seed)
        return 0
    key, vals = parse_grid(a.grid)
    plans = []                                              # every value checked, every stream built, before any run
    for v in vals:
        kw = dict(seeds=a.seeds, phases=a.phase, cfg_kw=dict(cfg_kw), gate=a.gate, M=a.particles, horizon=a.horizon)
        if key == "particles":
            kw["M"] = v
        elif key == "gate":
            kw["gate"] = v
        elif key == "horizon":
            kw["horizon"] = v
        elif key == "phase":
            if not isinstance(v, str):
                ap.error(f"--grid phase: {v!r} is not a phase mode")
            kw["phases"] = [v]
        else:
            kw["cfg_kw"][key] = v
        plans.append((v, plan_screen(S=S, priors=priors, **kw)))
    rows = []
    for v, plan in plans:
        print(f"\n=== {key} = {v}", flush=True)
        rows.append((v, run_plan(plan, S, keep_steps=a.steps)))
    if a.json:
        write_json(a.json, argv, dict(grid=dict(key=key, values=vals, runs=[r for _, r in rows])))
    for v, r in rows:
        print(f"\n=== {key} = {v}")
        print_screen(r, a.by_n, a.per_seed)
    print_grid(key, rows, a.grid_cols, a.horizon)
    return 0


if __name__ == "__main__":
    sys.exit(main())
