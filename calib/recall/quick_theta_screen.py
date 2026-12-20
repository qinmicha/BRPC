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

Version "v4.2 screen" (opt-in; a run without --kappa and without a v4.2 source computes, prints and writes exactly what
the v4.1 screen did, version field "v4.1 fast screen"; workdoc section "v4.2 screen"):
  --kappa K       tempered coverage gate of the fuser (theta_fuse_pf, ParticleThetaFuser(kappa)): batch t enters theta
                  with alpha_t log L_t, alpha_t = c_t ** K, c_t = (quarters of [0, 1] its inputs reach) / 4; K = 0 is the
                  gate off and K = inf the gate on, bit for bit (K replaces --gate: leave --gate at auto, an explicit
                  --gate on / off with K is refused; the stream number is the gated job's for K = inf and the ungated
                  job's otherwise, so K = 0 / inf reproduce --gate off / on exactly and every finite K shares the random
                  numbers of the gate off).  K = alpha-oracle[:thr] (ORACLE, evaluation only): alpha_t = 1 if the
                  batch's partial-projection bias b_I = |theta*_I - theta*| (multiregime.projection_bias) is below thr
                  (default 0.05) else 0, for every batch whose input interval is not [0, 1] (whatever its quarters);
                  batches on [0, 1] 1; an oracle diagnostic, not a bound (its fixed threshold does not minimise the
                  error).  Also --grid kappa=0,0.5,inf,... (a value given twice is refused).
  numbers of the v4.2 labels (kappa, the alpha-oracle threshold, three-layer w and v0) are written exactly: the %g form
  only when it reads back as the same number (0.5, 0.01, inf), else repr (1.000001); checks and runs use the full value.
  three-layer prior sources (trigger "always": every query, all of them have candidates):
      pi_t = w_rec sum_{a in R_t} q_a s_a + w_pop pi_pop + w_0 U[0, 3],   w_0 = w_flat (0.02),
      R_t, q_a = the retained set and weights of the grid rule (as distance), pi_pop = (1 / N_t) sum_{a in C_t} s_a over
      every candidate entrance C_t (the set of all / all-always, in their order);
    pop-fallback       match: (w_rec, w_pop) = (1 - w_0, 0) = distance; no match: (0, 1 - w_0) = all-always
    three-layer:<w>    match: (1 - w_0 - w, w); no match: (0, 1 - w_0)  (w = 0.1, 0.3 predefined; any 0 <= w <= 1 - w_0)
    three-layer-vh[:<v0>[:<w>]]  match: w_rec = (1 - w_0 - w) / (1 + V / v0), w_pop = 1 - w_0 - w_rec, V = sum_a q_a
                       (m_a - sum_b q_b m_b)^2, m_a = mean of s_a (between-entrance disagreement); no match: (0, 1 - w_0);
                       default v0 = 0.01, w = 0 (a control)
    pop-only           w_rec = 0 at every query: (1 - w_0) pi_pop + w_0 U[0, 3] IS all-always (same prior, same code;
                       identical numbers): an alias kept for the tables
    The mixture goes through prior_sample: the components of the two layers (weights w_rec q_a and w_pop / N_t, divided by
    1 - w_0) and the flat part w_0 in one systematic draw from the query's common generator, so every layer and the flat
    part get floor or ceil of M times their weight in particles; a layer of weight 0 is left out, so pop-fallback is
    distance / all-always to the last digit.  No new random selection (no new generator tag).
    Weights: every three-layer source of a run (listed, the reference pop-fallback, the default list, --grid_cols) is
    checked against the w_flat of the tuned file before anything runs: 0 <= w_0 <= 1 and 0 <= w <= 1 - w_0 (then
    w_rec, w_pop >= 0 at every query, so the sampled prior has the reported weights); otherwise the run is refused.
  reports (v4.2 runs): per source MAE over all queries (local where P does not fire), the central 90% interval of theta
  after batch t ([Q(0.05), Q(0.95)], lower weighted quantiles of the filtered particles, predictive.wquantile: the rule of
  th_lo90 / th_hi90 of a full run): coverage of theta*_t and mean width over all queries (local interval where P does
  not fire) and over the queries where P fires; the paired differences pop-fallback - P next to distance - P (t intervals
  over seeds with >= 3 seeds); an "all queries" block next to revisits and first visits; --by_n also MAE, coverage and
  pop-fallback - P by n (--horizon up to m = 6); --grid adds series tables of pop-fallback - P and of MAE / coverage /
  width.  pop-fallback is a reference (always computed) in a v4.2 run; the default source list adds the v4.2 sources.
  The alpha-oracle (ORACLE) is flagged everywhere: the titles and block headers of its run's tables, every row
  ("oracle"), its row in every --grid series table ("[ORACLE]", with a note in the title) and the grid JSON ("oracle":
  one flag per value, next to the config's oracle_gate).

Version "v4.3 screen" (opt-in; only a --kappa value naming a rule of calib/recall/alpha_rules.py changes anything: every
other run computes, prints and writes exactly what v4.2 did; workdoc section "v4.3 screen"):
  --kappa <rule>  per-batch likelihood weight alpha_t from the partial-projection bias of the batch's input interval,
                  passed to the fuser with each batch (ParticleThetaFuser(kappa="given")):
                  alpha_t = 1 / (1 + J_I tau_I^2) (the alpha-pop family and the alpha-bias oracles) or
                  alpha_t = min(1, s_t^2 / (sigma_eps^2 + G_I tau_I^2)) (the alpha-opt family: the optimum for the
                  fuser's likelihood, whose scale is s_t^2), tau_I^2 from the linearised or the exact interval
                  projection (formulas, the exact definition of every rule and what each weight reads: the
                  alpha_rules module text); the stream number is the ungated one (the random numbers of every
                  finite K).  Rules: alpha-pop, alpha-match, alpha-cum, alpha-opt (online: data,
                  inputs and closed segments only), alpha-pop-s0, alpha-match-s0 (online variants: J on the fuser's
                  noise floor), alpha-pop-exact, alpha-pop-exact-s0, alpha-opt-exact (online variants: the exact
                  interval projection of the historical curves instead of the linearised bias), alpha-pop-exact-rob,
                  alpha-opt-exact-rob (tau^2 also from a bootstrap noise estimate), alpha-pop-exact-fine (the exact
                  projection on 100 points per quarter), alpha-pop-raw (online control), alpha-bias-oracle,
                  alpha-bias-oracle-lin, alpha-bias-oracle-lin-s2, alpha-opt-oracle, alpha-pop-oracle-tau,
                  alpha-pop-oracle-tau-exact, alpha-opt-oracle-tau (ORACLE: flagged wherever their numbers appear).
                  alpha-match / alpha-cum also give the window's batches query-specific alphas in every filter of a
                  query (AlphaEngine.view: the fuser with those alphas; history keeps the stored ones).  Also in --grid
                  kappa=...  Reports: the stream line and the JSON's "alpha" add the alpha distribution of the batches
                  that miss a quarter (quartiles, by interval type), and for the engine rules fallback count, history
                  size, tau^2, J, the running theta estimate's error (evaluation), the share of batches whose pair
                  estimate of tau^2 is negative (clipped at 0: "clip"), and the query-filter alphas (with the
                  number of window weights that differ from the stored ones).
  version field "v4.3 screen" when a run uses a rule; config v43 / alpha_rule.

Version "v4.4 screen" (opt-in; a run without the options below computes, prints and writes exactly what it did before;
workdoc section "v4.4 screen"):
  --kappa cov-len:K | cov-range:K | cov-range-adj:K   coverage by length, alpha_t = c_t ** K (1 for c_t >= 1):
                  c_t = hi - lo of the batch's design window (cov-len), max(x) - min(x) of its inputs (cov-range),
                  min(1, (max(x) - min(x)) N / (N - 1)) (cov-range-adj; N = 1: 0); passed to the fuser with every batch
                  (kappa "given") on the stream number of every finite K; not oracles.  In design H with quarter-aligned
                  windows cov-len:K = kappa K bit for bit.  Also --grid kappa=...
  --s2 floor | nofloor | nofloor-df   the fuser's likelihood scale s_t^2 = max(sigma_eps^2, min SSE / N) (default) |
                  max(min SSE / N, 1e-10) | max(min SSE / (N - 1), 1e-10) (theta_fuse_pf, s2_mode); also --grid s2=...
  --sigma_eps X | true   the noise sd the method assumes: the fuser's sigma_eps and FPConfig.sigma of the mean-curve
                  fit (true: the stream's noise_sd); default the tuned file; also --grid sigma_eps=...
  --v44           query fields seg, lag, vkind, reg, matched, N_t, width_t, alpha_t, dtrue_top / _ret / _all / _same
                  (true-curve window distances of the top retained, the nearest retained, the nearest candidate and the
                  nearest candidate of the current regime), stream reports "v44" (s_t^2 / noise variance by batch size,
                  guard count, sid_extra, trend / cycle facts) and "alpha"/"cov"; set by every v4.4 option.
  MRConfig v4.4 options (--cfg): partial_start, partial_width_range, a1_lo / a1_hi, noise_sd, trend, cycle
                  (multiregime.MRConfig).  The v4.3 rules are refused with --s2 other than floor, --sigma_eps or a v4.4
                  stream option.  JSON version "v4.4 screen", config v44.

Version "v4.4 track" (opt-in, only in a v4.4 run; without --track every number, line and file is the one before;
workdoc section "v4.4 track"):
  --track N_MAX [--track_freeze F]   the theta estimate and |error| of the sources distance, all and flat after every
                  batch n = 1..min(segment length, N_MAX) of every segment with candidates (the segments of the queries).
                  n <= n_F = min(F, segment length): the query at n as above (retrieval refreshed at every batch, as in
                  the method's search phase; for n <= horizon the query of the steps, number for number); n > n_F:
                  retrieval frozen at the query n_F, and the particles that query filtered (the source's prior, or the
                  local one where the source did not fire) filtered on over the later batches with the usual transition
                  (resample, move, reweight: the loop of filter_from) and that query's generator, so the value at n
                  equals filter_from of the query-n_F prior over tau..t, with common random numbers across the sources.
                  F defaults to m (the method decides at n = m, theta_fuse_pf.step_update after it); 1 <= F <= m <=
                  N_MAX.  A source that does not fire at its query keeps the local estimate, as everywhere.  JSON:
                  stream "track" (one record per segment and n: seg, visit, vkind, n, len, tau, t, theta_star, frozen,
                  n_freeze, matched (at the query that gave the value), matched_F (at the query n_F), and per source
                  fired / est / err); config v44 track, track_freeze.  Not with a v4.3 rule (their query alphas are
                  defined at a query only).  Plot: calib/recall/plot_stage_gain.py.

Version "v4.5 borrow" (opt-in, only in a v4.4 run; without --borrow every number, line and file is the one before;
workdoc section "v4.5 borrow rules (screen)"; the rule arithmetic: calib/recall/borrow_rules.py):
  --borrow RULE [RULE ...] [--borrow_horizon H]   when, what and how much history to borrow: every rule evaluated on
                  the same queries n = 1..min(segment length, H) (H default m = 6, independent of --horizon) of every
                  segment with candidates, with common random numbers (each rule's prior filtered from tau with the
                  query's generator, as every source); "original" (the present method = the distance source) always.
                  Rules: original, strict:E, accum:K, mix:U:A (U = log, logpt, sq), pred, pred:nodelta, pred+mix,
                  pred-chi:L[:sig], ugate:L (borrow_rules.RULES_V45: the specification's list, pred-chi:0.9 and
                  pred-chi:0.9:sig).  JSON:
                  stream "borrow" (one record per segment and n: seg, visit, vkind, n, len, tau, t, theta_star, reg,
                  n_cand, n_same, dtrue_all, dtrue_same, dtrue_bins, k_grid, N_t, alpha_t, est_local, err_local and
                  per rule fired, est, err, k, wtrue, has; lam and est_rec for the mix rules; S0, S_min, n_below and
                  the variance diagnostic for pred; S0, S_min, n_below, n_acc, thr_pt, z2_top, z2_min for pred-chi
                  (with :sig those of its own S_n, computed with sigma_fit^2);
                  n_acc, p_top for ugate; acc_bins for original, strict, pred, pred-chi and ugate); config v44 borrow,
                  borrow_horizon, borrow_dtrue_bins.  dtrue_bins / acc_bins (evaluation only): the candidates / the
                  candidates the rule accepts (before the cap of 32) by true-curve distance in (0, 0.45], (0.45, 0.7],
                  (0.7, 1.0], (1.0, 1.5], above 1.5.  No rule reads the truth.  Not with a v4.3 rule or --grid.
                  Summary: calib/recall/summarize_v45.py.

Version "v5.2 borrow" (opt-in: a v5.2 rule in --borrow, or --borrow_full; every other run computes, prints and writes
exactly what it did before; specification docs/notes/v52_spec.md; workdoc section "v5.2 negative transfer (1-D
screen)"; rules and formulas: the module text of calib/recall/borrow_rules.py; the code: calib/recall/borrow_v52.py):
  --borrow v52    the rules of borrow_rules.RULES_V52: original, flat (= local), pooled (= all-always), last (the last
                  batch of the previous segment), wflat:W (original's retained set with flat weight W), mix:log:0,
                  mix:log:0.1, mix:logpt:0.1, pmix:C (rec and local weighted by their projected errors), sgate:K /
                  sgate:all (soft gate with local as a candidate), oracle-switch and oracle-cand (ORACLE: they read the
                  truth); each also alone, and together with v4.5 rules (which keep their numbers, but for rounding in
                  mix:U:0, whose lambda then comes from accumulated log odds).  Not with --kappa alpha-oracle.
  --borrow_full   the records go on after n = m to the segment end: retrieval, weights and sgate's lambda frozen at
                  n = m, the filters of that query (particles, weights, generator) and the adaptive lambdas going on
                  (needs --borrow_horizon m, the default).
  JSON: the records of --borrow with, per query, no_hist (a segment without candidates: recorded too, every rule
                  local), frozen (n > m), c_t, N_next, fc_se_local, dL, de and, per rule, hmass, fc_se (and logit for
                  pmix); config v44 v52.  After the tables, one pooled table of these rules (a reading aid).

Checks: python -m calib.recall.test_quick_theta_screen; python -m calib.recall.test_theta_gate_v42;
python -m calib.recall.test_alpha_rules_v43; python -m calib.recall.test_screen_v44;
python -m calib.recall.test_borrow_rules; python -m calib.recall.test_borrow_v45;
python -m calib.recall.test_borrow_v52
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
from scipy.linalg import cho_factor, cho_solve
from scipy.special import logsumexp

from . import alpha_rules as AR
from . import borrow_rules as BR
from . import borrow_v52 as BV
from .driver import HeadSpec, ObsDist, pair_e, quarter_mask, select_q
from .fingerprint import FPConfig, Fingerprinter, fingerprints, fingerprints_and_states
from .multiregime import GRID_H, MRConfig, _v44_key, make_stream, projection_bias
from .oracle import response_rank, select_all, select_oracle, select_random
from .predictive import wquantile
from .theta_fuse_pf import S2_MODES, TAG, ParticleThetaFuser, norm_w, parse_kappa, quarters, stream_id, systematic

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
    "random-1-of-k": ("grid", False),
    # v4.2 (computed only in a v4.2 run): three-layer priors and the alias pop-only (= all-always); other values of the
    # parametrised names (three-layer:<w>, three-layer-vh:<v0>[:<w>]) are accepted too (src_info)
    "pop-fallback": ("always", False), "three-layer:0.1": ("always", False), "three-layer:0.3": ("always", False),
    "pop-only": ("always", False), "three-layer-vh:0.01": ("always", False)}
OBS_PRIORS = ("obs", "obs-rank", "grid-rank")
EXTRA = ("random-1-of-k",)     # computed only when listed in --priors
REFS = ("distance", "all", "flat")          # always computed (references of the differences; flat = local)
GRID_COLS = ("top1", "random-k", "random-1", "all", "flat", "oracle-k", "obs")
# ---- v4.2 screen (opt-in)
V42_SOURCES = ("pop-fallback", "three-layer:0.1", "three-layer:0.3", "pop-only", "three-layer-vh:0.01")
REF42 = "pop-fallback"         # reference of the v4.2 differences (computed in every v4.2 run)
VH_V0 = 0.01                   # three-layer-vh: default v0
ORACLE_THR = 0.05              # alpha-oracle: default threshold of the partial-projection bias b_I
# ---- v4.4 screen (opt-in)
COV_MODES = ("cov-range-adj", "cov-range", "cov-len")     # coverage by length (prefix order: the longest name first)
S2_Q = (0.05, 0.25, 0.5, 0.75, 0.95)                      # quantiles of s_t^2 / noise variance in the JSON
S2_LOW = 0.25                                             # share of batches with s_t^2 / noise variance below this
# ---- v4.4 track (opt-in)
TRACK_SOURCES = REFS                                      # sources followed through the whole segment (--track)
# ---- v4.5 borrow rules (opt-in)
T_UGATE = 717                                             # tag of the generator of a batch's ugate curve draws
DTRUE_BINS = (0.45, 0.7, 1.0, 1.5)                        # true-curve distance bins of acc_bins (evaluation only)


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


# ------------------------------------------------------------------------------------------------ v4.2 (opt-in)
def num_label(v) -> str:
    """A number of a v4.2 label (kappa, the alpha-oracle threshold, three-layer w and v0) written exactly: the %g form
    when it reads back as the same float (0, 0.5, 0.01, inf: the documented labels), else repr (1.000001, 0.9800001).
    Distinct values never share a label and every label parses back to the value that runs (no rounding anywhere)."""
    v = float(v) + 0.0                  # -0.0 -> 0.0
    s = f"{v:g}"
    return s if float(s) == v else repr(v)


def canon_source(p: str) -> str:
    """A source name as listed (fixed names), or the canonical form of a parametrised v4.2 name: "three-layer:<w>",
    "three-layer-vh[:<v0>[:<w>]]" (numbers written exactly, num_label; vh without numbers: v0 = 0.01, w = 0).  ValueError
    for an unknown or malformed name (the range w <= 1 - w_flat of the tuned w_flat: layer_check)."""
    if p in PRIORS:
        return p
    for base in ("three-layer-vh", "three-layer"):
        if p != base and not p.startswith(base + ":"):
            continue
        try:
            nums = [float(v) for v in p[len(base) + 1:].split(":")] if p != base else []
        except ValueError:
            raise ValueError(f"source {p!r}: {base}{':<w>' if base == 'three-layer' else '[:<v0>[:<w>]]'}") from None
        if base == "three-layer":
            if len(nums) != 1 or not (math.isfinite(nums[0]) and 0.0 <= nums[0] <= 1.0):
                raise ValueError(f"source {p!r}: three-layer:<w> with 0 <= w <= 1 - w_flat")
            return f"three-layer:{num_label(nums[0])}"
        if len(nums) > 2:
            raise ValueError(f"source {p!r}: three-layer-vh[:<v0>[:<w>]]")
        v0 = nums[0] if nums else VH_V0
        w = nums[1] if len(nums) > 1 else 0.0
        if not (math.isfinite(v0) and v0 > 0.0 and math.isfinite(w) and 0.0 <= w <= 1.0):
            raise ValueError(f"source {p!r}: v0 > 0 and 0 <= w <= 1 - w_flat")
        return f"three-layer-vh:{num_label(v0)}" + (f":{num_label(w)}" if w else "")
    raise ValueError(f"unknown source {p!r}")


def layer_params(p: str):
    """(kind, w, v0) of a canonical three-layer name ("tl": three-layer / pop-fallback = three-layer:0, "vh"), else None."""
    if p == "pop-fallback":
        return ("tl", 0.0, None)
    if p.startswith("three-layer-vh:"):
        v = p.split(":")[1:]
        return ("vh", float(v[1]) if len(v) > 1 else 0.0, float(v[0]))
    if p.startswith("three-layer:"):
        return ("tl", float(p.split(":")[1]), None)
    return None


def src_info(p: str) -> tuple:
    """(trigger, oracle?) of a source (PRIORS, or a parametrised v4.2 name: trigger "always", no oracle)."""
    if p in PRIORS:
        return PRIORS[p]
    if layer_params(p) is not None:
        return ("always", False)
    raise KeyError(p)


def is_v42_source(p: str) -> bool:
    return p in V42_SOURCES or layer_params(p) is not None


def layer_check(sources, S: dict) -> List[str]:
    """v4.2: a message for every three-layer source among sources (canonical names) whose layer weights would leave
    [0, 1] with the tuned w_flat = w_0; valid: 0 <= w_0 <= 1 and 0 <= w <= 1 - w_0, compared at full precision (then
    w_rec = 1 - w_0 - w, divided by 1 + V / v0 for vh, and w_pop are >= 0 at every query, so the sampled prior has the
    reported weights).  Empty: every source valid."""
    w0 = float(S["wflat"])
    bad = []
    for p in sources:
        lp = layer_params(p)
        if lp is None:
            continue
        if not (0.0 <= w0 <= 1.0):
            bad.append(f"source {p!r}: w_flat = {num_label(w0)} of the tuned file is not in [0, 1]")
        elif not (0.0 <= lp[1] <= 1.0 - w0):
            bad.append(f"source {p!r}: w = {num_label(lp[1])} is not in [0, 1 - w_flat] = [0, {num_label(1.0 - w0)}] "
                       f"(w_flat = {num_label(w0)} of the tuned file)")
    return bad


def kappa_value(v):
    """--kappa / --grid kappa: None (off), a number >= 0 or inf (tempered gate), "alpha-oracle[:thr]" (ORACLE) ->
    None | float | ("alpha-oracle", thr); v4.3: a rule of alpha_rules.RULES -> ("alpha-rule", name)."""
    if v is None:
        return None
    if isinstance(v, str) and v.strip().lower() in AR.RULES:          # v4.3 (opt-in)
        return ("alpha-rule", v.strip().lower())
    if isinstance(v, str) and v.strip().lower().startswith("cov-"):   # v4.4 (opt-in): coverage by length
        return cov_value(v)
    if isinstance(v, str) and v.strip().lower().startswith("alpha-oracle"):
        s = v.strip().lower()
        if s == "alpha-oracle":
            return ("alpha-oracle", ORACLE_THR)
        try:
            thr = float(s.split(":", 1)[1]) if s.startswith("alpha-oracle:") else float("nan")
        except ValueError:
            thr = float("nan")
        if not (math.isfinite(thr) and thr > 0.0):
            raise SystemExit(f"kappa {v!r}: alpha-oracle or alpha-oracle:<threshold > 0>")
        return ("alpha-oracle", thr)
    if isinstance(v, str) and v.strip().lower() == "given":
        raise SystemExit("kappa 'given' is internal to the fuser; use alpha-oracle")
    try:
        return parse_kappa(v)
    except ValueError:
        raise SystemExit(f"kappa {v!r}: a number >= 0, inf, alpha-oracle[:threshold], cov-len:K, cov-range:K, "
                         f"cov-range-adj:K or one of the v4.3 rules {', '.join(AR.RULES)}") from None


def kappa_label(k) -> Optional[str]:
    """The label of a kappa_value: the number ("inf" included) or "alpha-oracle:<thr>", written exactly (num_label), so
    that kappa_value(label) is the value itself; a v4.3 rule: its name."""
    if k is None:
        return None
    if isinstance(k, tuple):
        if k[0] == "alpha-rule":
            return k[1]
        if k[0] == "cov":                   # v4.4
            return f"{k[1]}:{num_label(k[2])}"
        return f"alpha-oracle:{num_label(k[1])}"
    return num_label(k)


def kappa_rule(k) -> Optional[str]:
    """v4.3: the rule name of a kappa_value, else None."""
    return k[1] if isinstance(k, tuple) and k[0] == "alpha-rule" else None


def kappa_oracle(k) -> bool:
    """True when the kappa_value reads the truth: the alpha-oracle and the v4.3 oracle rules."""
    if not isinstance(k, tuple):
        return False
    if k[0] == "cov":                       # v4.4: the design window or the observed inputs, never the truth
        return False
    return AR.RULES[k[1]]["oracle"] if k[0] == "alpha-rule" else True


def kappa_gate(k) -> bool:
    """With --kappa: the gate flag of the stream number (the gated job's for kappa = inf, else the ungated job's)."""
    return (not isinstance(k, tuple)) and math.isinf(k)


def oracle_alphas(st, thr: float) -> np.ndarray:
    """alpha-oracle (ORACLE, evaluation only): alpha_t = 1 if b_I(t) < thr else 0 for every batch whose input interval is
    not [0, 1] (multiregime.projection_bias: b_I = |theta*_I - theta*|; reads the truth), 1 for every other batch
    (theta*_[0,1] = theta*)."""
    a = np.ones(len(st.batches))
    pb = projection_bias(st)
    if len(pb["t"]):
        a[pb["t"]] = (pb["b_I"] < float(thr)).astype(float)
    return a


# ------------------------------------------------------------------------------------------------ v4.4 (opt-in)
def cov_value(v) -> tuple:
    """v4.4: "cov-len:K", "cov-range:K", "cov-range-adj:K" -> ("cov", mode, K), K a number >= 0 or inf."""
    s = str(v).strip().lower()
    for mode in COV_MODES:
        if s.startswith(mode + ":"):
            try:
                K = float(s[len(mode) + 1:])
            except ValueError:
                break
            if math.isnan(K) or K < 0.0:
                break
            return ("cov", mode, K)
    raise SystemExit(f"kappa {v!r}: cov-len:K, cov-range:K or cov-range-adj:K with K >= 0 or inf")


def cov_c(b: dict, mode: str) -> float:
    """v4.4: coverage c_t of a batch.  cov-len: hi - lo of its design window (known to the experimenter); cov-range:
    max(x) - min(x) of its inputs; cov-range-adj: min(1, (max(x) - min(x)) N / (N - 1)) (one input per stratum of the
    window: E[range] = width (1 - 1/N)), 0 for N = 1."""
    if mode == "cov-len":
        return float(b["hi"]) - float(b["lo"])
    x = np.asarray(b["x"], float).reshape(-1)
    r = float(x.max() - x.min())
    if mode == "cov-range":
        return r
    N = len(x)
    return 0.0 if N <= 1 else min(1.0, r * N / (N - 1))


def cov_alpha(c: float, K: float) -> float:
    """v4.4: alpha_t = c_t ** K, 1 for c_t >= 1 (any K; the arithmetic of theta_fuse_pf.coverage_alpha)."""
    if c >= 1.0:
        return 1.0
    return float(c ** float(K))


def cov_alphas(st, mode: str, K: float) -> np.ndarray:
    """v4.4: alpha_t of every batch of the stream (coverage by length; not an oracle)."""
    return np.array([cov_alpha(cov_c(b, mode), K) for b in st.batches], float)


def kappa_cov(k) -> bool:
    return isinstance(k, tuple) and k[0] == "cov"


def _qs(v: np.ndarray, qs=S2_Q) -> dict:
    v = np.asarray(v, float)
    if not v.size:
        return dict(n=0)
    return dict(n=int(v.size), mean=float(v.mean()), **{f"q{int(round(100 * q)):02d}": float(np.quantile(v, q))
                                                        for q in qs})


def s2_report(pf: ParticleThetaFuser, st) -> dict:
    """v4.4: s_t^2 / noise variance (noise_sd^2 of the stream) of every batch (the number the fuser stores; for a batch
    stored as None, alpha_t = 0, the number it would store), by batch size N and over all: quantiles S2_Q, mean and the
    share below S2_LOW; the fuser's mode, sigma_eps^2 / noise variance and the guard count."""
    nv = float(st.cfg.noise_sd) ** 2
    r = np.array([(pf.data[t][2] if pf.data[t] is not None else pf.batch_scale(b["x"], b["y"])) / nv
                  for t, b in enumerate(st.batches)])
    N = np.array([len(b["x"]) for b in st.batches])
    out = dict(mode=pf.s2_mode, noise_var=nv, sigma_eps2_over_noise=float(pf.s2 / nv), guard_hits=int(pf.s2_guard_hits),
               by_N={})
    for n in sorted(set(N.tolist())) + ["all"]:
        v = r if n == "all" else r[N == n]
        out["by_N"][str(n)] = dict(_qs(v), below=float((v < S2_LOW).mean()) if v.size else None)
    return out


def cov_report(st, mode: str, K: float, al: np.ndarray) -> dict:
    """v4.4: c_t and alpha_t of the batches on the full window [0, 1] and of the partial windows (cov-range gives full
    batches with few points an alpha below 1)."""
    c = np.array([cov_c(b, mode) for b in st.batches])
    full = np.array([(float(b["lo"]), float(b["hi"])) == (0.0, 1.0) for b in st.batches])
    out = dict(mode=mode, K=num_label(K))
    for lab, m in (("full_window", full), ("partial_window", ~full)):
        out[lab] = dict(n=int(m.sum()), alpha_mean=float(al[m].mean()) if m.any() else None,
                        alpha_below1=float((al[m] < 1.0).mean()) if m.any() else None,
                        c=_qs(c[m], (0.05, 0.5, 0.95)))
    return out


def layer_weights(kind: str, w: float, v0, matched: bool, w0: float, V: float = float("nan")) -> tuple:
    """(w_rec, w_pop) of the three-layer prior pi_t = w_rec sum_{a in R_t} q_a s_a + w_pop pi_pop + w_0 U[0, 3]: no match
    (0, 1 - w_0); match (1 - w_0 - w, w); kind "vh": w_rec = (1 - w_0 - w) / (1 + V / v0), w_pop = 1 - w_0 - w_rec.
    A negative weight (w > 1 - w_0, refused before any run by layer_check) raises ValueError: prior_sample would drop
    the component and renormalise, so the sampled prior would not have the reported weights."""
    if not matched:
        out = (0.0, 1.0 - w0)
    elif kind == "vh":
        w_rec = (1.0 - w0 - w) / (1.0 + V / v0)
        out = (w_rec, 1.0 - w0 - w_rec)
    else:
        out = (1.0 - w0 - w, w)
    if not (out[0] >= 0.0 and out[1] >= 0.0):
        raise ValueError(f"three-layer weights (w_rec, w_pop) = {out} with w_0 = {w0}, w = {w}: negative")
    return out


def mix_layers(rec: tuple, pop: tuple, w_rec: float, w_pop: float) -> tuple:
    """(positions, weights) of the three-layer prior for prior_sample(..., w_flat = w_0): the retained set with
    w_rec q_a and every candidate with w_pop / N_t, both divided by w_rec + w_pop (= 1 - w_0), so that prior_sample's
    factor 1 - w_0 gives every component its layer weight; one layer alone is returned unchanged (exactly the
    distance or the all prior)."""
    if w_pop == 0.0:
        return rec
    if w_rec == 0.0:
        return pop
    s = w_rec + w_pop
    return (np.concatenate([np.asarray(rec[0], int), np.asarray(pop[0], int)]),
            np.concatenate([(w_rec / s) * np.asarray(rec[1], float), (w_pop / s) * np.asarray(pop[1], float)]))


def _fuser(seed: int, sid: int, S: dict, M: int, gate: bool, kappa=None, s2=None) -> ParticleThetaFuser:
    """The particle fuser with the seed of a full run's fuser of the same stream (tf_pseed 0).  kappa (v4.2): the
    tempered gate (a number or inf) or the alpha-oracle (the fuser then takes alpha_t with every batch).  s2 (v4.4):
    the likelihood scale mode (None = the fuser's default "floor"; the seed does not depend on it)."""
    x44 = {} if s2 is None else dict(s2_mode=s2)
    if kappa is not None:
        return ParticleThetaFuser(S["sigma_eps"], q=S["q"], hazard=S["h"], gate=False, M=M,
                                  seed=(int(seed), TAG, 1, int(sid), int(round(S["q"] * 1e6)), int(round(S["h"] * 1e6)),
                                        int(M), 0),
                                  kappa="given" if isinstance(kappa, tuple) else kappa, **x44)
    return ParticleThetaFuser(S["sigma_eps"], q=S["q"], hazard=S["h"], gate=gate, M=M,
                              seed=(int(seed), TAG, 1, int(sid), int(round(S["q"] * 1e6)), int(round(S["h"] * 1e6)), int(M), 0),
                              **x44)


def fp_config(S: dict) -> FPConfig:
    """The mean-curve settings: FPConfig() (sigma 0.2) unless --sigma_eps set the noise the method assumes (v4.4:
    S["fp_sigma"])."""
    return FPConfig() if "fp_sigma" not in S else FPConfig(sigma=float(S["fp_sigma"]))


def _sid(st, gate: bool) -> int:
    return stream_id(st, SimpleNamespace(local_method=LOCAL + ("-Gate" if gate else ""), tau_source="oracle"))


def _add_batches(pf: ParticleThetaFuser, batches, oa) -> None:
    """add_batch for every batch in order; oa (alpha-oracle): alpha_t of every batch of the stream."""
    for b in batches:
        if oa is None:
            pf.add_batch(b["x"], b["y"])
        else:
            pf.add_batch(b["x"], b["y"], alpha=float(oa[len(pf.data)]))


def given_alphas(st, kappa, pf=None) -> Optional[np.ndarray]:
    """alpha_t of every batch for the kappa values that fix them in advance: the alpha-oracle and the v4.3 bias oracles
    (both read the truth); None otherwise (a number: the fuser's own rule; a v4.3 engine rule: alpha_rules.AlphaEngine).
    pf: the stream's fuser (its batch scale for alpha-bias-oracle-lin-s2 and alpha-opt-oracle)."""
    if not isinstance(kappa, tuple):
        return None
    if kappa[0] == "cov":                   # v4.4 (opt-in): coverage by length, not an oracle
        return cov_alphas(st, kappa[1], kappa[2])
    if kappa[0] != "alpha-rule":
        return oracle_alphas(st, kappa[1])
    info = AR.RULES[kappa[1]]
    if info["kind"] == "bias":
        if info.get("form") == "opt":       # alpha-opt-oracle: the fuser's batch scale in the numerator
            return AR.bias_oracle_alphas(st, info["est"] == "lin", pf, form="opt")["alpha"]
        return AR.bias_oracle_alphas(st, info["est"] == "lin", pf if info.get("scale") == "fuser" else None)["alpha"]
    return None


def _engine(rule: Optional[str], st, pf, S: dict, M: int, seed: int, sid: int, states=None):
    """v4.3: the AlphaEngine of an engine rule (None for every other kappa); states: the mean curves and mean-curve
    states of st, computed when not given."""
    if rule is None or AR.RULES[rule]["kind"] == "bias":
        return None
    _, fp, W, MB = states if states is not None else fingerprints_and_states(st.batches, FPConfig())
    return AR.AlphaEngine(rule, st, pf, S, M, seed, sid, W, MB, fp)


def independent_history(seed: int, cfg: MRConfig, gate: bool, M: int, S: dict, kappa=None, s2=None) -> SimpleNamespace:
    """The independent stream (seed + IND_OFFSET, same configuration) with every segment closed in its own fuser: its
    entrances (a + m - 1 <= segment end) and true theta (evaluation only).  kappa (v4.2): as for the current stream;
    a v4.3 engine rule computes the alphas of each segment from the stream's earlier segments, as in the current one."""
    st = make_stream(int(seed) + IND_OFFSET, cfg)
    sid = _sid(st, gate if kappa is None else kappa_gate(kappa))
    pf = _fuser(int(seed) + IND_OFFSET, sid, S, M, gate, kappa, s2)
    eng = _engine(kappa_rule(kappa), st, pf, S, M, int(seed) + IND_OFFSET, sid)
    if eng is None:
        _add_batches(pf, st.batches, given_alphas(st, kappa, pf))
    ents = []
    for seg in st.segments:
        s, e = seg["tau"], seg["tau"] + seg["len"] - 1
        if eng is not None:
            eng.add_segment(s, e, ents)
        pf.close_segment(s, e)
        if eng is not None:
            eng.close_segment(s, e)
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


def _query(c: SimpleNamespace, tau: int, n: int, ents: np.ndarray, visit: str, keep: Optional[dict] = None) -> dict:
    # keep (v4.4 track, opt-in): filled with (particles, weights, generator, filter fuser) after batch t of the local
    # filter ("local") and of every source that filters a prior of its own (key = source); None: nothing kept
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
    # v4.3 (opt-in): alpha-match / alpha-cum give the window's batches the alphas of this query; every source's filter
    # (and the local one) of the query then uses them; otherwise the fuser itself (its stored alphas)
    fpf = c.pf
    if getattr(c, "eng", None) is not None:
        qa = c.eng.query_alphas(tau, t, ents, g)
        if qa:
            fpf = c.eng.view(qa)

    def sel_rng(p: str):
        return np.random.default_rng([c.seed, c.sid, int(t), T_SEL[p]])

    def estimate(fu, a, w, flat_only=False, rng_flat=None, key=None) -> tuple:
        """(posterior mean after batch t, Q(0.05), Q(0.95)); the quantiles only in a v4.2 run (else None)."""
        rng = np.random.default_rng([c.seed, c.sid, int(t), T_FILTER])      # common to every prior of this query
        if rng_flat is not None:                       # U[lo, hi] by the systematic draw prior_sample makes for U[0, 3]
            lo, hi = rng_flat
            th0 = lo + (hi - lo) * ((rng.random() + np.arange(M)) / M)
        else:
            # an empty selection is U[0, 3] alone (flat_only): the same particles as the mixture with only its flat part
            # when w_flat > 0, and no mixture without components when w_flat = 0
            th0, _ = fu.prior_sample(a, w, S["wflat"], flat_only or len(a) == 0, M, rng)
        th, wt, _ = fpf.filter_from(th0, tau, t, rng)
        if keep is not None and key is not None:     # v4.4 track: the particles after batch t and the generator
            keep[key] = (th, wt, rng, fpf)
        if c.v42:          # v4.2: central 90% interval, lower weighted quantiles (th_lo90 / th_hi90 of a full run)
            return float(wt @ th), wquantile(th, wt, 0.05), wquantile(th, wt, 0.95)
        return float(wt @ th), None, None

    rec = dict(visit=visit, n=n, t=int(t), tau=int(tau), n_cand=int(len(ents)), theta_star=float(c.th[t]),
               skipped=bool(all(c.pf.data[b] is None for b in range(tau, t + 1))),
               k_grid=int(g["k"]) if g is not None else 0, k_obs=(int(o["k"]) if o is not None else 0) if c.obs else -1)
    if getattr(c, "v44", False):            # v4.4 (opt-in): position, lag, match and true-curve distances (evaluation)
        nan = float("nan")
        dtr = np.sqrt((((c.F[ia] - c.F[ic]) ** 2) @ GRID_H).reshape(len(ents), n).mean(1))
        same = ereg == cur
        bt = c.batches[t]
        rec.update(seg=int(c.segk), lag=c.lag, vkind=c.vkind, reg=int(cur), matched=g is not None,
                   N_t=int(len(bt["x"])), width_t=float(bt["hi"]) - float(bt["lo"]), alpha_t=float(c.pf.alpha_of(t)),
                   dtrue_top=float(dtr[g["pos"][0]]) if g is not None else nan,
                   dtrue_ret=float(dtr[g["pos"]].min()) if g is not None else nan,
                   dtrue_all=float(dtr.min()), dtrue_same=float(dtr[same].min()) if same.any() else nan,
                   n_same=int(same.sum()))
    est_loc, lo_loc, hi_loc = estimate(c.pf, [], [], flat_only=True, key="local")
    rec["est_local"] = est_loc
    rec["err_local"] = abs(est_loc - c.th[t])
    if c.v42:
        rec["lo_local"], rec["hi_local"] = lo_loc, hi_loc
    lo_hi = (min(c.means), max(c.means))
    rec["flat_lo"], rec["flat_hi"] = lo_hi
    for p in c.priors:
        trig = src_info(p)[0]
        rule = g if trig == "grid" else o if trig == "obs" else dict(k=len(ents))
        out = dict(fired=rule is not None, est=float("nan"), err=float("nan"), k=float("nan"), dth=float("nan"),
                   wtrue=float("nan"), has=float("nan"))           # k: set size (nan for the flat sources)
        if c.v42:
            out.update(lo=float("nan"), hi=float("nan"))
        rec[p] = out
        if rule is None:
            continue
        lp = layer_params(p)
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
        elif p in ("all", "all-always", "pop-only"):        # pop-only (v4.2) = all-always: the same prior
            pos, w = select_all(len(ents), grank)
        elif lp is not None:                                # v4.2 three-layer priors (pop-fallback included)
            kind, wl, v0 = lp
            V = float("nan")
            if g is not None and kind == "vh":              # q-weighted variance of the retained laws' means
                ma = np.array([float(c.pf.smo[int(a)][1] @ c.pf.smo[int(a)][0]) for a in ents[g["pos"]]])
                V = float(g["w"] @ (ma - g["w"] @ ma) ** 2)
            w_rec, w_pop = layer_weights(kind, wl, v0, g is not None, S["wflat"], V)
            rec_l = (g["pos"], g["w"]) if g is not None else (np.zeros(0, int), np.zeros(0))
            pos, w = mix_layers(rec_l, select_all(len(ents), grank), w_rec, w_pop)
            out.update(w_rec=w_rec, w_pop=w_pop, V=V)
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
            if c.v42:
                out.update(lo=lo_loc, hi=hi_loc)
            continue
        elif p == "flat-informed":
            e, lo, hi = estimate(c.pf, [], [], rng_flat=lo_hi, key=p)
            out.update(est=e, err=abs(e - c.th[t]))
            if c.v42:
                out.update(lo=lo, hi=hi)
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
        e, lo, hi = estimate(fu, a, w, key=p)
        out.update(est=e, err=abs(e - c.th[t]), k=int(len(pos)), dth=float(w @ np.sqrt(d2)) if len(pos) else float("nan"))
        if c.v42:
            out.update(lo=lo, hi=hi)
    return rec


def track_segment(c: SimpleNamespace, tau: int, length: int, ents: np.ndarray, visit: str, recs: List[dict],
                  n_max: int, F: int, keep: dict) -> List[dict]:
    """v4.4 track (opt-in, --track): one record per batch n = 1..min(length, n_max) of a segment with candidates: the
    estimate and |error| of every source of TRACK_SOURCES.  n <= n_F = min(F, length): the query at n (recs[n - 1], the
    steps of the segment, for n <= horizon; computed here for horizon < n <= n_F); n > n_F: retrieval frozen at the
    query n_F, whose filtered particles (keep[source], or keep["local"] where the source did not fire there or keeps
    no prior of its own: flat = local) are filtered on over the batches n_F + 1..n with the loop of filter_from
    (systematic resample, transition, reweight) and that query's generator; the estimate is the weighted mean.  keep:
    filled by _query at n_F."""
    nm, nF = min(length, n_max), min(F, length)
    sub = [p for p in c.priors if p in TRACK_SOURCES]
    ct = c if list(c.priors) == sub else SimpleNamespace(**dict(vars(c), priors=sub))   # the tracked sources only
    Q = {n: recs[n - 1] if n <= len(recs) else _query(ct, tau, n, ents, visit, keep=keep if n == nF else None)
         for n in range(1, nF + 1)}
    qF = Q[nF]
    src_key = {p: p if qF[p]["fired"] and p in keep else "local" for p in TRACK_SOURCES}
    cont: Dict[str, List[float]] = {}
    for key in (sorted(set(src_key.values())) if nm > nF else []):
        th, w, rng, fpf = keep[key]
        cont[key] = []
        for s in range(tau + nF, tau + nm):                 # batches n_F + 1..nm of the segment
            th, _ = fpf.move(th[systematic(w, len(th), rng.random())], rng)
            w = norm_w(fpf.loglik(s, th))
            cont[key].append(float(w @ th))
    out = []
    for n in range(1, nm + 1):
        t = tau + n - 1
        q = Q[min(n, nF)]
        rec = dict(seg=int(getattr(c, "segk", -1)), visit=visit, vkind=getattr(c, "vkind", None), n=n, len=int(length),
                   tau=int(tau), t=int(t), theta_star=float(c.th[t]), frozen=n > nF, n_freeze=int(nF),
                   matched=bool(q["k_grid"] > 0), matched_F=bool(qF["k_grid"] > 0))
        for p in TRACK_SOURCES:
            if n <= nF:
                fired = bool(q[p]["fired"])
                est, err = (q[p]["est"], q[p]["err"]) if fired else (q["est_local"], q["err_local"])
            else:
                fired = bool(qF[p]["fired"])
                est = cont[src_key[p]][n - nF - 1]
                err = abs(est - float(c.th[t]))
            rec[p] = dict(fired=fired, est=float(est), err=float(err))
        out.append(rec)
    return out


# ------------------------------------------------------------------------------------------------------------ v4.5 borrow
def filter_trace(fpf: ParticleThetaFuser, th0: np.ndarray, tau: int, t: int, rng: np.random.Generator,
                 batches) -> tuple:
    """v4.5 (opt-in): fpf.filter_from(th0, tau, t, rng) with, for every batch s = tau..t, the log predictive values of
    the batch under the particles before the filter assimilates it (equal weights: th0 at s = tau, the resampled and
    moved particles after it):
        lu_s = log mean_i exp(ll_s(theta_i))        ll_s = fpf.loglik (the fuser's tempered log likelihood)   [log, logpt]
        lq_s = -e_s / (2 s_s^2),  e_s = mean_x (y_x - mean_i y_sim(x, theta_i))^2                             [sq]
    and N_s (points of the batch); a gated batch (alpha 0, no data) has lu_s = lq_s = 0.  The same draws in the same
    order as filter_from: the particles and weights after t are identical.  Returns (th, w, lu, lq, N)."""
    th = th0
    lu, lq, N = [], [], []

    def info(s: int, th: np.ndarray, ll: np.ndarray) -> None:
        d = fpf.data[s]
        N.append(len(batches[s]["x"]))
        if d is None:
            lu.append(0.0)
            lq.append(0.0)
            return
        x, y, s2 = d
        lu.append(BR.log_value(ll))
        yh = (np.sin(5.0 * th[:, None] * x[None, :]) + 5.0 * x[None, :]).mean(0)
        lq.append(float(BR.sq_log_value(float(np.mean((y - yh) ** 2)), s2)))

    ll = fpf.loglik(tau, th)
    info(tau, th, ll)
    w = norm_w(ll)
    for s in range(tau + 1, t + 1):
        th, _ = fpf.move(th[systematic(w, len(th), rng.random())], rng)
        ll = fpf.loglik(s, th)
        info(s, th, ll)
        w = norm_w(ll)
    return th, w, np.array(lu), np.array(lq), np.array(N, int)


def fit_post(fp: Fingerprinter, x: np.ndarray, y: np.ndarray) -> tuple:
    """v4.5: Fingerprinter.fit(x, y) (the same arithmetic: w, m) and the posterior covariance C of the discrepancy's
    support values (the same for every grid theta): delta(Z) | theta_k ~ N(m_k, C)."""
    cf = fp.cfg
    nv = cf.sigma ** 2
    Ys = fp.ysim(x, fp.TH)
    lw = -cf.eta_theta * ((y[None, :] - Ys) ** 2).sum(1) / (2 * nv)
    w = np.exp(lw - logsumexp(lw))
    Kxz = fp.k(x, fp.Z)
    G = cho_solve(fp.KZZc, Kxz.T).T
    R = fp.k(x, x) - G @ Kxz.T + nv * np.eye(len(x))
    Rc = cho_factor(0.5 * (R + R.T))
    Cinv = fp.KZZinv + cf.eta_delta * G.T @ cho_solve(Rc, G)
    C = np.linalg.inv(0.5 * (Cinv + Cinv.T))
    m = (C @ (cf.eta_delta * G.T @ cho_solve(Rc, (y[None, :] - Ys).T))).T
    return w, m, C


def _post(c: SimpleNamespace, b: int) -> dict:
    """v4.5: per batch b (cached in c.post): the theta-marginal discrepancy of its mean-curve fit on the support,
    MB = sum_k w_k m_k and V = C + sum_k w_k (m_k - MB)(m_k - MB)^T (pred), and, for ugate, UGATE_DRAWS joint draws
    of its mean curve on the grid: k ~ w (the fit's theta weights), u | k ~ N(m_k, C), curve = y_sim(GRID, TH_k) +
    k(GRID, Z) K_ZZ^-1 u (generator (seed, stream number, b, T_UGATE); the Cholesky factor of C + 1e-12 I)."""
    if b in c.post:
        return c.post[b]
    fp = c.fpr
    x, y = np.asarray(c.batches[b]["x"], float), np.asarray(c.batches[b]["y"], float)
    w, m, C = fit_post(fp, x, y)
    MB = w @ m
    dm = m - MB[None, :]
    out = dict(MB=MB, V=C + (dm * w[:, None]).T @ dm)
    if c.bor_ugate:
        rng = np.random.default_rng([c.seed, c.sid, int(b), T_UGATE])
        k = rng.choice(len(w), size=BR.UGATE_DRAWS, p=w)
        L = np.linalg.cholesky(0.5 * (C + C.T) + 1e-12 * np.eye(len(C)))
        u = m[k] + rng.standard_normal((BR.UGATE_DRAWS, len(MB))) @ L.T
        out["draws"] = fp.YSg[k] + u @ fp.Gg.T
    c.post[b] = out
    return out


def _pred_batch(c: SimpleNamespace, tau: int, r: int, ents: np.ndarray, deltas=(True, False),
                sig: bool = False) -> dict:
    """v4.5 pred: for the aligned batch r (current batch tau + r, candidate batch a + r) the log predictive density of
    the current batch under every candidate a,
        log p_r(a) = log sum_i w_i prod_x N(y_x; y_sim(x, theta_i) + d_a(x), s2 + v_a(x)),
    (theta_i, w_i) = the smoothed law of batch a + r (pf.smo), d_a(x) = g(x)^T MB, v_a(x) = g(x)^T V g(x) +
    k(x, x) - k(x, Z) K_ZZ^-1 k(Z, x) (the theta-marginal posterior of the discrepancy of the mean-curve fit of batch
    a + r and the GP's conditional variance given the support), g(x) = K_ZZ^-1 k(Z, x), s2 = the fuser's s_s^2 of the
    current batch; nodelta: d = 0, v = 0.  Reference (candidate 0): the flat theta law (the fuser's grid on [0, 3],
    equal weights) with the prior discrepancy (d = 0, v = k(x, x); nodelta v = 0).  With delta also log p_r(a) with
    v_a(x) replaced by the median of v over the candidates and points (diagnostic) and the log-variance terms.
    deltas: the variants wanted (True = with the discrepancy); returns {delta: dict(lp, lv, lpm, lp0, N, vbar)}; with
    delta also Q = the pred-chi statistic of the batch (borrow_rules.pred_chi_quad: the responsibility-weighted
    sum_x (y_x - y_sim(x, theta_i) - d_a(x))^2 / (s2 + v_a(x)) over the components i).  sig (pred-chi:L:sig): also
    out["sig"] = dict(lp, lv, Q, lp0, N), the same with the noise variance sigma_fit^2 of the mean-curve fit
    (fp.cfg.sigma^2) in place of s2 (reference: sigma_fit^2 + k(x, x)).  Arithmetic: E_ix = y_x - y_sim(x, theta_i)
    once per candidate and particle; sum_x (E_ix - d_x)^2 / var_x = sum_x E_ix^2 / var_x - 2 sum_x E_ix d_x / var_x +
    sum_x d_x^2 / var_x (borrow_rules.pred_logp_quad)."""
    fp, pf = c.fpr, c.pf
    bc = tau + r
    x, y = np.asarray(c.batches[bc]["x"], float), np.asarray(c.batches[bc]["y"], float)
    d0 = pf.data[bc]
    s2 = float(d0[2]) if d0 is not None else float(pf.batch_scale(x, y))
    K, N = len(ents), len(x)
    out = {}
    if True in deltas or sig:
        g = cho_solve(fp.KZZc, fp.k(fp.Z, x))                    # [n_support, N]
        cond = np.maximum(fp.cfg.k_var - (fp.k(x, fp.Z).T * g).sum(0), 0.0)
        P = [_post(c, int(a) + r) for a in ents]
        D = np.array([p["MB"] for p in P]) @ g                     # [K, N]
        V = np.einsum("kij,in,jn->kn", np.array([p["V"] for p in P]), g, g) + cond[None, :]
    if True in deltas:
        var = s2 + V
        vm = s2 + (float(np.median(V)) if K else 0.0)
        out[True] = dict(lp=np.empty(K), lv=np.empty(K), lpm=np.empty(K), N=N, vbar=V.mean(1), Q=np.empty(K))
    sg2 = float(fp.cfg.sigma) ** 2
    if sig:
        var_s = sg2 + V
        out["sig"] = dict(lp=np.empty(K), lv=np.empty(K), Q=np.empty(K), N=N)
    if False in deltas:
        out[False] = dict(lp=np.empty(K), lv=np.empty(K), lpm=None, N=N, vbar=np.zeros(K))
    ys = 5.0 * x
    for lo in range(0, K, 32):
        idx = np.arange(lo, min(K, lo + 32))
        TH = np.array([pf.smo[int(ents[k]) + r][0] for k in idx])
        W = np.array([pf.smo[int(ents[k]) + r][1] for k in idx])
        E = y[None, None, :] - np.sin(5.0 * TH[:, :, None] * x[None, None, :]) - ys[None, None, :]
        E2 = E * E
        if False in deltas:
            o = out[False]
            o["lp"][idx], o["lv"][idx] = BR.pred_logp_quad(E2.sum(-1) / s2, np.full((len(idx), N), s2), W)
        if True in deltas:
            o, Dk, vk = out[True], D[idx], var[idx]
            q = (np.matmul(E2, (1.0 / vk)[:, :, None])[..., 0] - 2.0 * np.matmul(E, (Dk / vk)[:, :, None])[..., 0]
                 + (Dk * Dk / vk).sum(1)[:, None])
            o["lp"][idx], o["lv"][idx] = BR.pred_logp_quad(q, vk, W)
            o["Q"][idx] = BR.pred_chi_quad(q, W)
            qm = (E2.sum(-1) - 2.0 * np.matmul(E, Dk[:, :, None])[..., 0] + (Dk * Dk).sum(1)[:, None]) / vm
            o["lpm"][idx], _ = BR.pred_logp_quad(qm, np.full((len(idx), N), vm), W)
        if sig:
            o, Dk, vk = out["sig"], D[idx], var_s[idx]
            q = (np.matmul(E2, (1.0 / vk)[:, :, None])[..., 0] - 2.0 * np.matmul(E, (Dk / vk)[:, :, None])[..., 0]
                 + (Dk * Dk / vk).sum(1)[:, None])
            o["lp"][idx], o["lv"][idx] = BR.pred_logp_quad(q, vk, W)
            o["Q"][idx] = BR.pred_chi_quad(q, W)
    gr = pf.grid
    E0 = y[None, None, :] - np.sin(5.0 * gr[None, :, None] * x[None, None, :]) - ys[None, None, :]
    for dl, o in out.items():
        v0 = (sg2 + fp.cfg.k_var) if dl == "sig" else s2 + (fp.cfg.k_var if dl else 0.0)
        lp0, _ = BR.pred_logp_quad((E0 * E0).sum(-1) / v0, np.full((1, N), v0), np.full((1, len(gr)), 1.0 / len(gr)))
        o["lp0"] = float(lp0[0])
    return out


def _sel(pos, w) -> Optional[dict]:
    pos = np.asarray(pos, int)
    return None if pos.size == 0 else dict(pos=pos, w=np.asarray(w, float))


def _borrow_query(c: SimpleNamespace, tau: int, n: int, ents: np.ndarray, visit: str, length: int, cache: dict,
                  ex: Optional[dict] = None) -> dict:
    """v4.5 (opt-in, --borrow): the query after batch t = tau + n - 1 under every borrow rule of c.borrow (module text,
    workdoc "v4.5 borrow rules (screen)").  Every rule's prior is filtered from tau with the query's generator
    (seed, stream number, t, T_FILTER), as every source of _query: common random numbers; "original" and local are
    the numbers of the distance and local sources of _query.  The truth enters only the record's errors and
    diagnostics (wtrue, has, dtrue_*, dtrue_bins, acc_bins).
    ex (v5.2, opt-in; borrow_v52): ex["run"] gives the filters in place of run below (the same draws and numbers, kept
    so that they can go on after n = m); filled with the query's D2, grid rule g and ex["sel"][rule] = its selection."""
    t = tau + n - 1
    S, M = c.S, c.M
    r = np.arange(n)
    K = len(ents)
    ia = (ents[:, None] + r[None, :]).reshape(-1)
    ic = np.repeat((tau + r)[None, :], K, 0).reshape(-1)
    D2g = pair_e(c.spg, c.tr, c.mu, ia, ic).reshape(K, n).mean(1)
    g = _rule(c.spg, D2g, n)
    cur, ereg = c.reg[t], c.reg[ents]
    dtr = np.sqrt((((c.F[ia] - c.F[ic]) ** 2) @ GRID_H).reshape(K, n).mean(1))      # evaluation only
    same = ereg == cur
    bi = np.searchsorted(np.asarray(DTRUE_BINS), dtr, side="left")                 # evaluation only
    rec = dict(seg=int(c.segk), visit=visit, vkind=c.vkind, n=n, len=int(length), tau=int(tau), t=int(t),
               theta_star=float(c.th[t]), reg=int(cur), n_cand=int(K), n_same=int(same.sum()),
               dtrue_all=float(dtr.min()), dtrue_same=float(dtr[same].min()) if same.any() else float("nan"),
               dtrue_bins=np.bincount(bi, minlength=len(DTRUE_BINS) + 1).tolist(),
               k_grid=int(g["k"]) if g is not None else 0, N_t=int(len(c.batches[t]["x"])),
               alpha_t=float(c.pf.alpha_of(t)))
    memo: Dict[object, dict] = {}

    def run(sel: Optional[dict]) -> dict:
        key = "local" if sel is None else (sel["pos"].tobytes(), sel["w"].tobytes())
        if key not in memo:
            rng = np.random.default_rng([c.seed, c.sid, int(t), T_FILTER])
            if sel is None:
                th0, _ = c.pf.prior_sample([], [], S["wflat"], True, M, rng)
            else:
                th0, _ = c.pf.prior_sample(ents[sel["pos"]], sel["w"], S["wflat"], False, M, rng)
            th, w, lu, lq, Ns = filter_trace(c.pf, th0, tau, t, rng, c.batches)
            memo[key] = dict(est=float(w @ th), lu=lu, lq=lq, N=Ns)
        return memo[key]

    if ex is not None:               # v5.2 (opt-in)
        run = ex["run"]
        ex.update(D2=D2g, g=g)
    loc = run(None)
    rec["est_local"] = loc["est"]
    rec["err_local"] = abs(loc["est"] - c.th[t])
    orig = None if g is None else dict(pos=g["pos"], w=np.asarray(g["w"], float))
    # pred (cached per segment and aligned batch r): S_n(a), reference S_n(0), retained set and weights
    pred, pS = {}, {}
    for delta in sorted({rl["delta"] for rl in c.borrow if rl["kind"] in ("pred", "pred-chi")}):
        pb = []
        for j in range(n):
            if ("pred", j) not in cache:
                cache[("pred", j)] = _pred_batch(c, tau, j, ents, c.bor_deltas, c.bor_sig)
            pb.append(cache[("pred", j)][delta])
        Nn = [p["N"] for p in pb]
        Sv = BR.pred_score(np.array([p["lp"] for p in pb]).T, Nn)
        S0 = float(BR.pred_score(np.array([[p["lp0"] for p in pb]]), Nn)[0])
        pos, w = BR.pred_select(Sv, S0)
        info = dict(S0=S0, S_min=float(Sv.min()), n_below=int((Sv < S0).sum()))
        if delta:                    # diagnostic: fit and log-variance terms, ranking with v_a at its median
            Svar = -np.array([p["lv"] for p in pb]).sum(0) / float(np.sum(Nn))
            Sm = BR.pred_score(np.array([p["lpm"] for p in pb]).T, Nn)
            pm, _ = BR.pred_select(Sm, S0)
            vbar = np.array([p["vbar"] for p in pb]).mean(0)
            top = int(np.argmin(Sv))
            un = len(set(pos) | set(pm))
            info.update(rho_vS=BR.spearman(vbar, Sv), top1_same=bool(top == int(np.argmin(Sm))),
                        jaccard=float(len(set(pos) & set(pm)) / un) if un else float("nan"),
                        k_med=int(len(pm)), v_top=float(vbar[top]), v_med=float(np.median(vbar)),
                        Svar_top=float(Svar[top]), Svar_med=float(np.median(Svar)),
                        Sfit_top=float(Sv[top] - Svar[top]), Sfit_med=float(np.median(Sv - Svar)))
        pred[delta] = (_sel(pos, w), info)
        pS[delta] = (Sv, S0, Nn, pb)
    if c.bor_sig:                    # pred-chi:L:sig: S_n, S_n(0) and Q_r with sigma_fit^2 in place of s2
        pb = [cache[("pred", j)]["sig"] for j in range(n)]
        Nn = [p["N"] for p in pb]
        pS["sig"] = (BR.pred_score(np.array([p["lp"] for p in pb]).T, Nn),
                     float(BR.pred_score(np.array([[p["lp0"] for p in pb]]), Nn)[0]), Nn, pb)
    # pred-chi: pred's S for the ranking and weights, the acceptance by the chi-square test of sum_r Q_r(a)
    chi = {}
    for lv, sg in sorted({(rl["level"], rl["sig"]) for rl in c.borrow if rl["kind"] == "pred-chi"}):
        Sv, S0, Nn, pb = pS["sig" if sg else True]
        z2, thr, acc = BR.pred_chi_accept(np.array([p["Q"] for p in pb]).T, Nn, lv)
        pos, w = BR.pred_select_ok(Sv, acc)
        top = int(np.argmin(Sv))
        chi[(lv, sg)] = (_sel(pos, w), acc, dict(S0=S0, S_min=float(Sv.min()), n_below=int((Sv < S0).sum()),
                                                 n_acc=int(acc.sum()), thr_pt=thr / float(np.sum(Nn)),
                                                 z2_top=float(z2[top]), z2_min=float(z2.min())))
    # ugate: the share of the joint draws with D^2 <= eps^2, per candidate (cached per segment and r)
    pacc = None
    if c.bor_ugate:
        for j in range(n):
            if ("ug", j) not in cache:
                fc = _post(c, tau + j)["draws"]
                cache[("ug", j)] = np.array([((_post(c, int(a) + j)["draws"] - fc) ** 2) @ GRID_H for a in ents])
        D2d = sum(cache[("ug", j)] for j in range(n)) / n                    # [K, draws]
        pacc = BR.accept_prob(D2d, c.spg.eps)
    for rl in c.borrow:
        kind, out, am = rl["kind"], {}, None             # am: the accepted candidates before the cap (acc_bins)
        if kind == "original":
            sel = orig
            am = D2g <= c.spg.eps ** 2
        elif kind == "strict":
            gs = _rule(dataclasses.replace(c.spg, eps=rl["eps"]), D2g, n)
            sel = None if gs is None else dict(pos=gs["pos"], w=np.asarray(gs["w"], float))
            am = D2g <= rl["eps"] ** 2
        elif kind == "accum":
            sel = orig if n >= rl["K"] else None
        elif kind == "mix":
            sel = orig
        elif kind == "pred":
            sel, info = pred[rl["delta"]]
            out.update(info)
            am = pS[rl["delta"]][0] < pS[rl["delta"]][1]
        elif kind == "pred-chi":
            sel, am, info = chi[(rl["level"], rl["sig"])]
            out.update(info)
        elif kind == "ugate":
            acc = pacc >= rl["level"]
            sel = None
            if acc.any():
                _, keep, qsel = select_q(c.spg, -c.spg.beta * n * D2g, acc)
                sel = dict(pos=np.flatnonzero(acc)[keep], w=np.asarray(qsel, float))
            out.update(n_acc=int(acc.sum()), p_top=float(pacc[int(np.argmin(D2g))]))
            am = acc
        else:
            raise ValueError(kind)
        if am is not None:
            out["acc_bins"] = np.bincount(bi[am], minlength=len(DTRUE_BINS) + 1).tolist()
        mix = (rl["util"], rl["share"]) if kind == "mix" else rl.get("mix")
        if ex is not None:           # v5.2 (opt-in)
            ex["sel"][rl["label"]] = sel
        fired = sel is not None
        if not fired:
            est = loc["est"]
            out.update(k=0, wtrue=float("nan"), has=float("nan"))
            if mix is not None:
                out["lam"] = 0.0
        else:
            rr = run(sel)
            pos, w = sel["pos"], sel["w"]
            out.update(k=int(len(pos)), wtrue=float(w @ same[pos]), has=float(same[pos].any()))
            if mix is None:
                est = rr["est"]
            else:
                util, A = mix
                if util == "sq":
                    a_r, a_l = rr["lq"], loc["lq"]
                elif util == "logpt":
                    a_r, a_l = BR.per_point(rr["lu"], rr["N"]), BR.per_point(loc["lu"], loc["N"])
                else:
                    a_r, a_l = rr["lu"], loc["lu"]
                lam = float(BR.lambda_path(a_r, a_l, BR.LAM0, A)[-1])
                est = float(BR.mix_estimate(loc["est"], rr["est"], lam))
                out.update(lam=lam, est_rec=rr["est"])
        out.update(fired=fired, est=float(est), err=abs(float(est) - c.th[t]))
        rec[rl["label"]] = out
    return rec


def borrow_segment(c: SimpleNamespace, tau: int, length: int, ents: np.ndarray, visit: str) -> List[dict]:
    """v4.5 (opt-in, --borrow): the queries n = 1..min(length, c.bor_H) of a segment with candidates under every rule
    of c.borrow (_borrow_query); the pred and ugate terms of an aligned batch are computed once per segment.  In a v5.2
    run (opt-in) the records of borrow_v52.segment."""
    if getattr(c, "v52", None) is not None:
        return BV.segment(c, tau, length, ents, visit)
    cache: dict = {}
    return [_borrow_query(c, tau, n, ents, visit, length, cache) for n in range(1, min(length, c.bor_H) + 1)]


def screen_stream(seed: int, cfg: MRConfig, gate: bool, M: int, horizon: int, S: dict, priors: Sequence[str],
                  stream=None, kappa=None, v42: bool = False, s2=None, v44: bool = False, track=None,
                  borrow=None) -> dict:
    """Every query of one stream (stream: a prebuilt Stream instead of make_stream(seed, cfg), for checks).
    v4.2 (opt-in): kappa = the tempered gate (a number >= 0 or inf) or ("alpha-oracle", thr) (kappa_value); with kappa
    the gate argument is not used (the stream number is the gated job's for kappa = inf, else the ungated job's).  v42:
    also the 90% intervals of every source (forced by kappa or a v4.2 source).  v4.4 (opt-in): s2 = the fuser's
    likelihood scale mode (None: its default "floor"); v44: the extra fields of every query and the stream's s_t^2 /
    coverage reports (the mean-curve noise of S["fp_sigma"] when --sigma_eps set it).  v4.4 track (opt-in): track =
    (N_MAX, F): out["track"], the records of track_segment for every segment with candidates.  v4.5 borrow (opt-in,
    needs v44): borrow = (rules of borrow_rules.parse_rules, H): out["borrow"], the records of borrow_segment.  v5.2
    (opt-in): a v5.2 rule among them, or a third element True (--borrow_full): the records of borrow_v52.segment, also
    for the segments without candidates."""
    t0 = time.perf_counter()
    st = make_stream(int(seed), cfg) if stream is None else stream
    v42 = bool(v42 or kappa is not None or any(is_v42_source(p) for p in priors))
    sid = _sid(st, gate if kappa is None else kappa_gate(kappa))
    pf = _fuser(seed, sid, S, M, gate, kappa, s2)
    oa = given_alphas(st, kappa, pf)        # alpha-oracle and the v4.3 bias oracles: read the truth; v4.4 cov rules
    rule = kappa_rule(kappa)                # v4.3 (opt-in)
    use_eng = rule is not None and AR.RULES[rule]["kind"] != "bias"
    obs = any(p in OBS_PRIORS for p in priors)
    tr = SimpleNamespace()
    states = None
    if obs or use_eng:      # the same mean curves (identical numbers) and the states that evaluate them at any input
        states = fingerprints_and_states(st.batches, fp_config(S))
        mu, fpo, W, MB = states
        if obs:
            tr.obsd = ObsDist(fpo, W, MB, st.batches)
    else:
        mu = fingerprints(st.batches, fp_config(S))
    spg = HeadSpec("screen", eps=S["eps"], beta=S["beta"], m=S["m"])         # grid rule (the method)
    c = SimpleNamespace(S=S, M=int(M), seed=int(seed), sid=int(sid), pf=pf, mu=mu, tr=tr,
                        spg=spg, spo=dataclasses.replace(spg, dist="obs"), obs=obs, priors=list(priors),
                        th=np.array([float(b["th"]) for b in st.batches]), reg=np.array([int(b["reg"]) for b in st.batches]),
                        means=[], ind=None, v42=v42, eng=None)
    if v44:                 # v4.4 (opt-in): true curves and batches for the query fields
        c.v44, c.F, c.batches, c.segk, c.lag, c.vkind = True, np.asarray(st.f_grid, float), st.batches, -1, None, None
    if use_eng:
        c.eng = _engine(rule, st, c.pf, S, M, seed, sid, states)
    if borrow:              # v4.5 (opt-in): the rules, their horizon, the mean-curve fitter and the per-batch cache
        c.borrow, c.bor_H, c.fpr, c.post = list(borrow[0]), int(borrow[1]), Fingerprinter(fp_config(S)), {}
        c.bor_ugate = any(rl["kind"] == "ugate" for rl in c.borrow)
        c.bor_deltas = tuple(sorted({rl["delta"] for rl in c.borrow if rl["kind"] in ("pred", "pred-chi")},
                                    reverse=True))
        c.bor_sig = any(rl["kind"] == "pred-chi" and rl["sig"] for rl in c.borrow)
        if BV.wanted(borrow):           # v5.2 (opt-in): c.v52, and c.borrow = the v4.5 rules alone
            BV.setup(c, borrow, _borrow_query, T_FILTER)
    if any(p.startswith("ind-") for p in priors):
        c.ind = independent_history(seed, st.cfg, gate, M, S, kappa, s2)
    eligible, steps, T = [], [], len(st.batches)
    tracks: List[dict] = []                 # v4.4 track (opt-in)
    bors: List[dict] = []                   # v4.5 borrow (opt-in)
    last_seen: Dict[int, int] = {}          # v4.4: regime -> index of its last segment
    for k_seg, seg in enumerate(st.segments):
        tau, end = seg["tau"], seg["tau"] + seg["len"] - 1
        if v44:
            c.segk, c.vkind = k_seg, seg.get("visit_kind")
            c.lag = (k_seg - last_seen[seg["reg"]]) if seg["reg"] in last_seen else None
        last_seen[seg["reg"]] = k_seg
        if c.eng is None:
            _add_batches(c.pf, st.batches[tau:end + 1], oa)
        else:                  # v4.3: alpha of batch t from batches tau..t - 1, its inputs and the closed segments
            c.eng.add_segment(tau, end, eligible)
        if eligible:
            ents = np.asarray(eligible, int)
            vis = "rev" if seg["revisit"] else "first"
            keep = {} if track else None    # v4.4 track: the particles of the query n_F = min(F, length)
            nF = min(track[1], seg["len"]) if track else 0
            recs = [_query(c, tau, n, ents, vis, keep=keep if n == nF else None)
                    for n in range(1, min(horizon, seg["len"]) + 1)]
            steps.extend(recs)
            if track:
                tracks.extend(track_segment(c, tau, seg["len"], ents, vis, recs, track[0], track[1], keep))
            if borrow:
                bors.extend(borrow_segment(c, tau, seg["len"], ents, vis))
        elif getattr(c, "v52", None) is not None:        # v5.2 (opt-in): segments without candidates (no_hist records)
            bors.extend(borrow_segment(c, tau, seg["len"], np.zeros(0, int), "rev" if seg["revisit"] else "first"))
        if end + 1 < T:                                  # only closed segments enter the history of later queries
            c.pf.close_segment(tau, end)
            if c.eng is not None:
                c.eng.close_segment(tau, end)
            eligible.extend(range(tau, end - S["m"] + 2))
            c.means.extend(float(c.pf.smo[b][1] @ c.pf.smo[b][0]) for b in range(tau, end + 1))
    out = dict(seed=int(seed), phase=st.cfg.phase_mode, sid=int(sid), T=T, n_segments=len(st.segments), steps=steps,
               seconds=time.perf_counter() - t0)
    if kappa is not None:          # v4.2: the realised weights alpha_t (0 = gated) of the batches that miss a quarter
        al = np.array([c.pf.alpha_of(t) for t in range(T)])
        part = np.array([quarters(b["x"]) < 4 for b in st.batches])
        out["alpha"] = dict(partial_share=float(part.mean()), mean_partial=float(al[part].mean()) if part.any() else 1.0,
                            zero_partial=float((al[part] == 0.0).mean()) if part.any() else 0.0,
                            min_full=float(al[~part].min()) if (~part).any() else 1.0)
        if rule is not None:       # v4.3: distribution of alpha (stored; query filters of alpha-match / alpha-cum)
            masks = np.array([quarter_mask(b["x"]) for b in st.batches], int)
            out["alpha"].update(rule=rule, oracle=bool(AR.RULES[rule]["oracle"]), **AR.alpha_summary(al, masks))
            if c.eng is not None:
                out["alpha"].update(c.eng.stats())
                out["alpha_q"] = list(c.eng.qrec)
            out["alpha_t"] = al
        if kappa_cov(kappa):       # v4.4: c_t and alpha_t on full and partial windows
            out["alpha"]["cov"] = cov_report(st, kappa[1], kappa[2], al)
    if v44:                        # v4.4: s_t^2 / noise variance by batch size, generator facts
        out["v44"] = dict(s2=s2_report(c.pf, st), sid_extra=st.sid_extra,
                          facts={k: v for k, v in st.info.items() if k in ("trend", "cycle")})
    if track:                      # v4.4 track (opt-in)
        out["track"] = tracks
    if borrow:                     # v4.5 borrow (opt-in)
        out["borrow"] = bors
    return out


# ------------------------------------------------------------------------------------------------------------ summaries
def _m(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def summarize_steps(steps: Sequence[dict], priors: Sequence[str], visit: str, horizon: int, v42: bool = False) -> dict:
    """Metrics of the queries of one visit type (see the module text); err of a source that does not fire = local.
    v42 (opt-in): visit "all" (every query), and per source MAE over all queries (mae_all), the 90% interval's coverage
    of theta* and width over all queries (local interval where the source does not fire: cov90, width) and where it
    fires (cov90_m, width_m), pop-fallback - P (popfb_minus), the same by n, and the mean layer weights of the
    three-layer sources."""
    R = list(steps) if visit == "all" else [s for s in steps if s["visit"] == visit]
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
    if v42:
        th_star = np.array([s["theta_star"] for s in R])
        lo_l = np.array([s["lo_local"] for s in R])
        hi_l = np.array([s["hi_local"] for s in R])
        pfb = eff(REF42)[1] if REF42 in priors else None
        ns = range(1, horizon + 1)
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
        if v42:
            lo = np.where(f, np.array([s[p]["lo"] for s in R], float), lo_l)
            hi = np.where(f, np.array([s[p]["hi"] for s in R], float), hi_l)
            cov = ((lo <= th_star) & (th_star <= hi)).astype(float)
            wid = hi - lo
            d.update(mae_all=_m(e), cov90=_m(cov), width=_m(wid), cov90_m=_m(cov[f]), width_m=_m(wid[f]),
                     mae_all_n={int(k): _m(e[nn == k]) for k in ns}, cov90_n={int(k): _m(cov[nn == k]) for k in ns})
            if pfb is not None:
                d.update(popfb_minus=_m(pfb - e), popfb_minus_n={int(k): _m((pfb - e)[nn == k]) for k in ns})
            if layer_params(p) is not None:
                d.update(w_rec=_m([s[p]["w_rec"] for s in R]), w_pop=_m([s[p]["w_pop"] for s in R]))
        out["priors"][p] = d
    return out


DIFFS = ("dist_minus", "all_minus", "dist_minus_noupd", "dist_minus_upd")
DIFFS_N = ("dist_minus_n",)                 # differences by n (dict n -> value)
DIFFS42, DIFFS42_N = ("popfb_minus",), ("popfb_minus_n",)      # v4.2 (present only in v4.2 summaries)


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
    for s in per_seed:              # v4.2: parametrised sources (not in PRIORS), in the order of their first appearance
        names += [p for p in s["priors"] if p not in PRIORS and p not in names]
    for p in names:
        vals = [s["priors"][p] for s in per_seed if p in s["priors"]]
        d = {}
        for k, v in vals[0].items():
            if isinstance(v, dict):
                d[k] = {j: _m([x[k][j] for x in vals]) for j in v}
            else:
                d[k] = _m([x[k] for x in vals])
        for k in DIFFS + tuple(k for k in DIFFS42 if k in vals[0]):
            d[k + "_seeds"] = [x[k] for x in vals]
            d[k + "_ci"] = list(tint(d[k + "_seeds"]))
        for k in DIFFS_N + tuple(k for k in DIFFS42_N if k in vals[0]):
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


def print_table(title: str, agg: dict, by_n: bool = False, file=None, v42: bool = False, oracle_all: bool = False) -> None:
    """The table of one visit type.  v42 (opt-in): a second block with the v4.2 metrics (and by n with by_n);
    oracle_all: every source flagged oracle (the alpha-oracle gate reads the truth for every source), also on the
    header and every row of the by-n and v4.2 blocks (v4.3: a string, the header text of an oracle rule's run)."""
    print(f"\n{title}: {agg['n_steps']} queries, {agg['n_noupd']} without a theta update yet; grid rule match rate "
          f"{_f(agg['match_grid'], 5, 3)}", file=file)
    if not agg["priors"]:
        return
    ci = agg.get("n_seeds", 1) >= 3
    w = 24 if ci else 8
    ws = max([14] + [len(p) + 1 for p in agg["priors"]])         # 14 for every v4.1 source name
    print(f"  {'source':<{ws}}{'flag':<7}{'trig':<7}{'match':>6}{'k':>7}{'MAE':>8}{'no-upd':>8}{'upd':>8}{'d_theta':>8}"
          f"{'w_true':>7}{'has':>6}  {'dist - P':<{w}}  {'all - P':<{w}}", file=file)
    for p, d in agg["priors"].items():
        trig, orc = src_info(p)
        print(f"  {p:<{ws}}{'oracle' if orc or oracle_all else '':<7}{trig:<7}{_f(d['match'], 6, 3)}{_f(d['k'], 7, 1)}{_f(d['mae'], 8)}"
              f"{_f(d['mae_noupd'], 8)}{_f(d['mae_upd'], 8)}{_f(d['dth'], 8)}{_f(d['wtrue'], 7, 3)}{_f(d['has'], 6, 2)}  "
              f"{(_ci(d, 'dist_minus') if ci else _f(d['dist_minus'], 8)):<{w}}  {(_ci(d, 'all_minus') if ci else _f(d['all_minus'], 8)):<{w}}",
              file=file)
    fi = agg["priors"].get("flat-informed")
    if fi is not None and "range_width" in fi:
        print(f"  flat-informed: mean range width {_f(fi['range_width'], 0, 3)}, share of queries with theta* inside "
              f"{_f(fi['range_covers'], 0, 3)}", file=file)
    wn = max([18] + [len(p) + 1 for p in agg["priors"]])         # 18 for every v4.1 source name
    if by_n:
        ns = sorted(next(iter(agg["priors"].values()))["mae_n"])
        wd = 26 if ci else 8
        print("  matched MAE by n:  " + "  ".join(f"n={k:<6}" for k in ns) + "   distance - P by n"
              + (" [paired 95% t interval]" if ci else "") + ": " + "  ".join(f"n={k:<{wd - 2}}" for k in ns)
              + _oracle_hdr(oracle_all), file=file)
        pad = 19 + (24 if ci else 0)
        for p, d in agg["priors"].items():
            print(f"  {p:<{wn}}" + "  ".join(_f(d["mae_n"][k], 8) for k in ns) + "   " + " " * pad
                  + "  ".join(f"{(_ci_n(d, k) if ci else _f(d['dist_minus_n'][k], 8)):<{wd}}" for k in ns)
                  + ("  oracle" if oracle_all else ""), file=file)
    if v42 and "cov90" in next(iter(agg["priors"].values())):
        _print_v42(agg, by_n, ci, wn, file, oracle_all)


def _oracle_hdr(oracle_all) -> str:
    """The header mark of a run whose every source reads the truth: ORACLE_HDR (the alpha-oracle gate), or the text
    given (v4.3 oracle rules); "" otherwise."""
    return (oracle_all if isinstance(oracle_all, str) else ORACLE_HDR) if oracle_all else ""


def _ci_k(d: dict, k: str, j=None) -> str:
    """value [t interval] of the difference k (of n = j with by-n differences)."""
    v = d[k] if j is None else d[k][j]
    c = d.get(k + "_ci", {} if j is not None else (float("nan"), float("nan")))
    lo, hi = c.get(j, (float("nan"), float("nan"))) if j is not None else c
    return _f(v) + (f" [{lo:+.4f}, {hi:+.4f}]" if math.isfinite(lo) else "")


def _print_v42(agg: dict, by_n: bool, ci: bool, wn: int, file=None, oracle_all: bool = False) -> None:
    """v4.2 block: MAE over all queries, 90% interval coverage and width (all queries / where P fires), the mean layer
    weights of the three-layer sources, pop-fallback - P; with by_n MAE, coverage and pop-fallback - P by n.  A row of
    an oracle source (every row with oracle_all: the alpha-oracle gate) ends with "oracle"; oracle_all also marks the
    headers."""
    w = 24 if ci else 8
    hx = _oracle_hdr(oracle_all)
    print(f"  v4.2: {'source':<{wn - 4}}{'MAE all':>8}{'cov90':>7}{'width':>7}{'cov90 m':>8}{'width m':>8}{'w_rec':>7}"
          f"{'w_pop':>7}  {'popfb - P':<{w}}" + hx, file=file)
    for p, d in agg["priors"].items():
        pf = (_ci_k(d, "popfb_minus") if ci else _f(d["popfb_minus"], 8)) if "popfb_minus" in d else ""
        ox = "  oracle" if oracle_all or src_info(p)[1] else ""
        print(f"  {p:<{wn + 2}}{_f(d['mae_all'], 8)}{_f(d['cov90'], 7, 3)}{_f(d['width'], 7, 3)}{_f(d['cov90_m'], 8, 3)}"
              f"{_f(d['width_m'], 8, 3)}{_f(d.get('w_rec'), 7, 3)}{_f(d.get('w_pop'), 7, 3)}  {pf:<{w}}" + ox, file=file)
    if not by_n:
        return
    ns = sorted(next(iter(agg["priors"].values()))["mae_all_n"])
    wd = 26 if ci else 8
    print("  v4.2 by n (all queries): MAE | cov90 | pop-fallback - P" + (" [paired 95% t interval]" if ci else "") + hx,
          file=file)
    print(f"  {'source':<{wn}}" + " ".join(f"{'n=' + str(k):>7}" for k in ns) + " | "
          + " ".join(f"{'n=' + str(k):>6}" for k in ns) + " | " + " ".join(f"{'n=' + str(k):<{wd}}" for k in ns), file=file)
    for p, d in agg["priors"].items():
        pf = " ".join(f"{(_ci_k(d, 'popfb_minus_n', k) if ci else _f(d['popfb_minus_n'][k], 8)):<{wd}}" for k in ns) \
            if "popfb_minus_n" in d else ""
        ox = "  oracle" if oracle_all or src_info(p)[1] else ""
        print(f"  {p:<{wn}}" + " ".join(_f(d["mae_all_n"][k], 7) for k in ns) + " | "
              + " ".join(_f(d["cov90_n"][k], 6, 3) for k in ns) + " | " + pf + ox, file=file)


VISITS = (("rev", "revisits"), ("first", "first visits"))
VISITS42 = VISITS + (("all", "all queries"),)          # v4.2 runs: also every query pooled
LEGEND = ("\n  dist - P = error(distance) - error(P) over all queries (a source that does not fire keeps the local = flat "
          "estimate); negative: distance has the smaller error.  all - P: the same against all history.  MAE: queries "
          "where P fires; no-upd / upd: no theta update yet (every batch of the segment so far gated) / at least one.")
LEGEND42 = ("  v4.2: MAE all = mean error over all queries (local where P does not fire); cov90 / width: share of queries "
            "with theta*_t in the 90% interval [Q(0.05), Q(0.95)] of the filtered particles after batch t (lower weighted "
            "quantiles) and its mean width, all queries (local interval where P does not fire); cov90 m / width m: queries "
            "where P fires; w_rec / w_pop: mean layer weights (three-layer sources); popfb - P = error(pop-fallback) - "
            "error(P) over all queries, negative: pop-fallback has the smaller error.")
# v4.2: the alpha-oracle gate reads the truth for every source: the headers of the blocks of such a run, its row in a
# --grid series table, and the note in the title of every series table that has such a row
ORACLE_HDR = "  [ORACLE gate: every source reads the truth]"
ORACLE_HDR43 = "  [ORACLE alphas: every source reads the truth through the fuser's weights]"     # v4.3 oracle rules
ORACLE_ROW = "[ORACLE]"
ORACLE_NOTE = "; rows marked [ORACLE]: alpha-oracle gate, every source reads the truth (evaluation only)"
# v4.3 (a run with a rule): the oracle rows' alphas read the truth, so every source's estimate does
ORACLE_NOTE43 = ("; rows marked [ORACLE]: alphas that read the truth (the alpha-oracle gate or an alpha_rules oracle), "
                 "so every source's estimate does (evaluation only)")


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


def canon_sources(priors, S: dict, what: str = "--priors") -> List[str]:
    """--priors / --grid_cols names in canonical form (canon_source); unknown or malformed names and three-layer weights
    outside [0, 1 - w_flat] (layer_check with the tuned w_flat, full precision) are refused."""
    out, bad = [], []
    for p in priors or []:
        try:
            q = canon_source(p)
        except ValueError as e:
            bad.append(str(e))
            continue
        e = layer_check([q], S)
        if e:
            bad.extend(e)
            continue
        out.append(q)
    if bad:
        raise SystemExit(f"{what}: unknown or invalid {bad}")
    return out


def plan_screen(seeds, phases, cfg_kw: dict, gate, M: int, horizon: int, S: dict, priors=None, kappa=None, s2=None,
                sigma_eps=None, v44: bool = False, track=None, track_freeze=None, borrow=None,
                borrow_horizon=None, borrow_full: bool = False) -> dict:
    """Checks the settings of one run and builds its streams, so that an invalid value stops before anything runs (with
    --grid: before the first run).  Sources: the listed ones and the references; by default every source except EXTRA,
    and the obs sources only when some batch of some stream misses a quarter of [0, 1] (with full coverage the
    observed-input distance is the grid distance, the obs sources equal distance).
    v4.2 (opt-in): kappa (--kappa: a number >= 0, inf or alpha-oracle[:thr]; v4.3: a rule of alpha_rules.RULES; it
    replaces the gate, so gate must be auto),
    a v4.2 run when kappa is set or a v4.2 source is listed: pop-fallback joins the references and the default list
    holds the v4.2 sources too; every three-layer source of the run (listed, the reference, the default list) is
    checked against the tuned w_flat (layer_check) before any stream is built.
    v4.4 (opt-in): s2 (the fuser's likelihood scale: floor, nofloor, nofloor-df), sigma_eps (the noise the method
    assumes: a number > 0 or "true" = the stream's noise_sd; fuser and mean-curve fit; default the tuned file), v44
    (the query fields and reports); a v4.4 run when v44 is set or any v4.4 option is used (a cov-* kappa, s2 other than
    floor, sigma_eps, an MRConfig v4.4 option).  The v4.3 rules are refused with s2 other than floor, sigma_eps or a
    v4.4 stream option (their formulas and oracles assume the floor, the tuned sigma_eps, noise sd 0.2 and windows on
    the quarter grid).
    v4.4 track (opt-in): track = N_MAX, track_freeze = F (default m): every batch n = 1..min(length, N_MAX) of every
    segment with candidates (track_segment); only in a v4.4 run, not with a v4.3 rule; 1 <= F <= m and F <= N_MAX.
    v4.5 borrow (opt-in): borrow = rule strings (borrow_rules.parse_rules; "original" always), borrow_horizon = H
    (default m; 1..m; accum:K needs K <= H); only in a v4.4 run, not with a v4.3 rule.
    v5.2 (opt-in): the rules of borrow_rules.RULES_V52 ("v52" = all of them) and borrow_full (the records go on after
    n = m to the segment end; needs H = m); neither with a kappa that reads the truth."""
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
    k = kappa_value(kappa)
    # ---- v4.4 (opt-in)
    from .multiregime import v44_check
    cfg0 = make_cfg(cfg_kw)
    try:
        v44_check(cfg0)
    except ValueError as e:
        raise SystemExit(f"MRConfig {cfg_kw}: {e}")
    gen44 = _v44_key(cfg0)
    s2v = None if s2 is None else str(s2).strip().lower()
    if s2v is not None and s2v not in S2_MODES:
        raise SystemExit(f"s2 {s2!r}: one of {', '.join(S2_MODES)}")
    S_run, sig_src = S, "tuned"
    if sigma_eps is not None:
        if str(sigma_eps).strip().lower() == "true":
            sv, sig_src = float(cfg0.noise_sd), "true"
        else:
            try:
                sv, sig_src = float(sigma_eps), "given"
            except (TypeError, ValueError):
                sv = float("nan")
        if not (math.isfinite(sv) and sv > 0.0):
            raise SystemExit(f"sigma_eps {sigma_eps!r}: a number > 0 or 'true' (the stream's noise_sd)")
        S_run = dict(S, sigma_eps=sv, fp_sigma=sv)
    if kappa_rule(k) is not None and (s2v not in (None, "floor") or sigma_eps is not None or gen44 is not None):
        raise SystemExit(f"kappa {kappa_label(k)}: the v4.3 rules assume the floor s_t^2 >= sigma_eps^2, the tuned "
                         f"sigma_eps, noise sd 0.2 and windows on the quarter grid; not combined with --s2 other than "
                         f"floor, --sigma_eps or v4.4 stream options ({gen44})")
    v44 = bool(v44) or kappa_cov(k) or s2v not in (None, "floor") or sigma_eps is not None or gen44 is not None
    if k is not None and not (gate is None or gate == "auto"):
        raise SystemExit(f"--kappa replaces --gate (kappa = 0: gate off, kappa = inf: gate on); leave --gate at auto "
                         f"(got gate={gate!r})")
    g = gate_flag(gate, design) if k is None else kappa_gate(k)
    if not _int(horizon) or not 1 <= horizon <= S["m"]:
        raise SystemExit(f"horizon {horizon!r}: an integer in 1..m = {S['m']} (the search phase)")
    if not _int(M) or M < 2:
        raise SystemExit(f"particles {M!r}: an integer >= 2")
    trk = None
    if track is not None or track_freeze is not None:        # v4.4 track (opt-in)
        if track is None:
            raise SystemExit("--track_freeze needs --track N_MAX")
        if not v44:
            raise SystemExit("--track needs a v4.4 run (--v44 or another v4.4 option)")
        if kappa_rule(k) is not None:
            raise SystemExit(f"--track with kappa {kappa_label(k)}: the v4.3 rules' query alphas are defined at a query "
                             f"only; not combined")
        fz = S["m"] if track_freeze is None else track_freeze
        if not _int(fz) or not 1 <= fz <= S["m"]:
            raise SystemExit(f"--track_freeze {track_freeze!r}: an integer in 1..m = {S['m']} (the search phase)")
        if not _int(track) or track < fz:
            raise SystemExit(f"--track {track!r}: an integer >= the freeze point F = {fz}")
        trk = (int(track), int(fz))
    bor = None
    if borrow is not None or borrow_horizon is not None or borrow_full:      # v4.5 borrow (opt-in)
        if not borrow:
            raise SystemExit(f"{'--borrow_full' if borrow_full else '--borrow_horizon'} needs --borrow RULE ...")
        if not v44:
            raise SystemExit("--borrow needs a v4.4 run (--v44 or another v4.4 option)")
        if kappa_rule(k) is not None:
            raise SystemExit(f"--borrow with kappa {kappa_label(k)}: the v4.3 rules' query alphas are defined at a "
                             f"query of the distance source only; not combined")
        try:
            rules = BR.parse_rules(borrow)
        except ValueError as e:
            raise SystemExit(f"--borrow: {e}")
        bh = S["m"] if borrow_horizon is None else borrow_horizon
        if not _int(bh) or not 1 <= bh <= S["m"]:
            raise SystemExit(f"--borrow_horizon {borrow_horizon!r}: an integer in 1..m = {S['m']} (the search phase)")
        bad = [rl["label"] for rl in rules if rl["kind"] == "accum" and rl["K"] > bh]
        if bad:
            raise SystemExit(f"--borrow {bad}: K above the borrow horizon {bh} never borrows")
        bor = (rules, int(bh))
        if borrow_full:              # v5.2 (opt-in)
            if int(bh) != S["m"]:
                raise SystemExit(f"--borrow_full goes on from the query n = m = {S['m']}: not with --borrow_horizon {bh}")
            bor = (rules, int(bh), True)
        if kappa_oracle(k) and BV.wanted(bor):           # v5.2 (opt-in)
            raise SystemExit(f"--borrow with v5.2 rules or --borrow_full: not with the oracle gate --kappa {kappa_label(k)} "
                             f"(its alphas read the truth, so every rule, flat included, would be an oracle)")
    listed = canon_sources(priors, S)
    v42 = k is not None or any(is_v42_source(p) for p in listed)
    if v42:              # every three-layer source the run computes: listed, the reference, the default list
        bad = layer_check(dict.fromkeys(listed + [REF42] + ([] if priors else list(V42_SOURCES))), S)
        if bad:
            raise SystemExit(f"three-layer sources: {bad}" + ("" if priors else " (sources of the default list: list "
                                                                              "--priors without them)"))
    streams = []
    for seed in seeds:
        for ph in phases:
            try:
                streams.append((seed, ph, make_stream(seed, make_cfg(dict(cfg_kw, phase_mode=ph)))))
            except (ValueError, RuntimeError) as e:
                raise SystemExit(f"stream seed={seed} phase={ph} {cfg_kw}: {e}")
    if s2v == "nofloor-df" and any(len(b["x"]) < 2 for _, _, st in streams for b in st.batches):
        raise SystemExit("s2 nofloor-df: a batch of one point has no degree of freedom")
    n_b = sum(len(st.batches) for _, _, st in streams)
    n_part = int(sum(quarter_mask(b["x"]) != 15 for _, _, st in streams for b in st.batches))
    refs = REFS + ((REF42,) if v42 else ())
    if priors:          # the listed sources and the references
        pr = [p for p in PRIORS if p in listed or p in refs] + [p for p in dict.fromkeys(listed) if p not in PRIORS]
    else:               # every source (the observed-input ones only where they can differ from distance)
        pr = [p for p in PRIORS if p not in EXTRA and (v42 or p not in V42_SOURCES) and not (n_part == 0 and p in OBS_PRIORS)]
    out = dict(seeds=seeds, phases=phases, cfg_kw=dict(cfg_kw), design=design, gate=g, M=int(M), horizon=int(horizon),
               priors=pr, listed=bool(priors), n_batches=int(n_b), n_partial=n_part, streams=streams)
    if v42:
        out.update(v42=True, kappa=k)
    if v44:              # v4.4: the run's settings (sigma_eps, fp_sigma), the fuser's s2 mode
        out.update(v44=True, s2=s2v or "floor", S=S_run, sigma_eps_src=sig_src, noise_sd=float(cfg0.noise_sd))
    if trk is not None:  # v4.4 track (opt-in): (N_MAX, F)
        out["track"] = trk
    if bor is not None:  # v4.5 borrow (opt-in): (rules, H)
        out["borrow"] = bor
    return out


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
    v42, k = bool(plan.get("v42")), plan.get("kappa")
    v44 = bool(plan.get("v44"))              # v4.4 (opt-in): the run's own settings (sigma_eps) and the fuser's s2
    S = plan.get("S", S)
    visits = VISITS42 if v42 else VISITS
    orc = kappa_oracle(k)                # the alpha-oracle and the v4.3 oracle rules read the truth
    if not quiet:
        print(f"sources: {', '.join(pr)}; {_obs_note(plan)}", flush=True)
    streams, pooled = [], {}
    for seed, ph, st in plan["streams"]:
        r = screen_stream(seed, st.cfg, g, M, horizon, S, pr, stream=st, kappa=k, v42=v42,
                          **(dict(s2=plan["s2"], v44=True) if v44 else {}),
                          **(dict(track=plan["track"]) if plan.get("track") else {}),
                          **(dict(borrow=plan["borrow"]) if plan.get("borrow") else {}))
        summ = {v: summarize_steps(r["steps"], pr, v, horizon, v42) for v, _ in visits}
        if not quiet:
            gx = f"gate={'on' if g else 'off'}" if k is None else f"kappa={kappa_label(k)}" + (
                (" (ORACLE alphas)" if kappa_rule(k) is not None else " (ORACLE gate)") if orc else "")
            ax = "" if k is None else (f", batches missing a quarter {r['alpha']['partial_share']:.3f}: mean alpha "
                                       f"{r['alpha']['mean_partial']:.3f}, alpha 0 {r['alpha']['zero_partial']:.3f}")
            if kappa_rule(k) is not None:
                ax += alpha_line(r["alpha"])
            if v44:
                ax += v44_line(r)
            if "track" in r:           # v4.4 track (opt-in)
                ax += (f"; track: {len(r['track'])} records (n <= {plan['track'][0]}, retrieval frozen after "
                       f"n = {plan['track'][1]})")
            if "borrow" in r:          # v4.5 borrow (opt-in)
                ax += f"; borrow: {len(r['borrow'])} records ({len(plan['borrow'][0])} rules, n <= {plan['borrow'][1]})"
                if len(plan["borrow"]) > 2:         # v5.2 (opt-in)
                    ax += ", then frozen to the segment end"
            print(f"seed={seed} phase={ph} design={design} {gx} M={M}: T={r['T']}, "
                  f"{r['n_segments']} segments, revisit queries {summ['rev']['n_steps']} (grid match "
                  f"{_f(summ['rev']['match_grid'], 0, 3)}), first-visit queries {summ['first']['n_steps']} (grid match "
                  f"{_f(summ['first']['match_grid'], 0, 3)}){ax}, {r['seconds']:.1f} s", flush=True)
        streams.append(dict(seed=int(seed), phase=ph, sid=r["sid"], T=r["T"], seconds=r["seconds"], summary=summ,
                            **(dict(alpha=r["alpha"]) if "alpha" in r else {}),
                            **(dict(v44=r["v44"]) if "v44" in r else {}),
                            **(dict(steps=r["steps"]) if keep_steps else {}),
                            **(dict(track=r["track"]) if "track" in r else {}),
                            **(dict(borrow=r["borrow"]) if "borrow" in r else {})))
        pooled.setdefault(seed, []).extend(r["steps"])       # a seed's queries: its streams (phases) pooled
    seeds_out = {str(s): {v: summarize_steps(pooled[s], pr, v, horizon, v42) for v, _ in visits} for s in plan["seeds"]}
    agg = {v: combine([seeds_out[str(s)][v] for s in plan["seeds"]]) for v, _ in visits}
    config = dict(seeds=plan["seeds"], phases=plan["phases"], cfg=plan["cfg_kw"], design=design, gate=bool(g),
                  particles=int(M), horizon=int(horizon), priors=pr,
                  obs=dict(n_batches=plan["n_batches"], n_partial=plan["n_partial"],
                           computed=any(p in OBS_PRIORS for p in pr)))
    if v42:       # gate: the gate flag of the stream number (with kappa: kappa = inf)
        config.update(v42=True, kappa=kappa_label(k), oracle_gate=orc)
        if kappa_rule(k) is not None:        # v4.3 (opt-in)
            config.update(v43=True, alpha_rule=kappa_rule(k))
    if v44:       # v4.4 (opt-in)
        config.update(v44=dict(s2=plan["s2"], sigma_eps=float(S["sigma_eps"]), sigma_eps_src=plan["sigma_eps_src"],
                               fp_sigma=float(fp_config(S).sigma), noise_sd=plan["noise_sd"],
                               kappa_kind=("none" if k is None else "cov" if kappa_cov(k) else "rule"
                                           if kappa_rule(k) is not None else "oracle" if isinstance(k, tuple)
                                           else "quarters")))
        if plan.get("track"):    # v4.4 track (opt-in)
            config["v44"].update(track=plan["track"][0], track_freeze=plan["track"][1])
        if plan.get("borrow"):   # v4.5 borrow (opt-in)
            config["v44"].update(borrow=[rl["label"] for rl in plan["borrow"][0]], borrow_horizon=plan["borrow"][1],
                                 borrow_dtrue_bins=list(DTRUE_BINS))
            if BV.wanted(plan["borrow"]):        # v5.2 (opt-in)
                config["v44"]["v52"] = BV.config_info(plan["borrow"], S)
    return dict(config=config, settings=S, streams=streams, seeds=seeds_out, aggregate=agg)


def v44_line(r: dict) -> str:
    """v4.4: the s_t^2 / noise variance of a stream for its line (median over all batches and at the smallest batch
    size, share below S2_LOW, guard count) and, for a cov-* kappa, alpha on the full and partial windows."""
    s = r["v44"]["s2"]
    ns = [n for n in s["by_N"] if n != "all"]
    a, lo = s["by_N"]["all"], s["by_N"][ns[0]] if ns else {}
    out = (f"; s2 {s['mode']}: s2/noise var q50 {_f(a.get('q50'), 0, 3)} (N={ns[0] if ns else '-'}: "
           f"{_f(lo.get('q50'), 0, 3)}), below {S2_LOW:g} {_f(a.get('below'), 0, 3)}, guard {s['guard_hits']}")
    cv = (r.get("alpha") or {}).get("cov")
    if cv:
        fw, pw = cv["full_window"], cv["partial_window"]
        out += (f"; {cv['mode']}: alpha full windows {_f(fw['alpha_mean'], 0, 3)} (below 1 at "
                f"{_f(fw['alpha_below1'], 0, 3)}), partial {_f(pw['alpha_mean'], 0, 3)}")
    return out


def alpha_line(A: dict) -> str:
    """v4.3: the alpha distribution of a stream for its line: stored alphas of the batches that miss a quarter
    (quartiles, mean by interval type), fallback count and population size (engine rules), the share of batches whose
    pair estimate of tau^2 is negative (clipped at 0), the -rob rules' share of the second-moment branch, the alphas of
    the query filters (alpha-match / alpha-cum: quartiles, share of queries with query alphas, share of window weights
    that differ from the stored ones)."""
    p = A["partial"]
    s = f"; alpha q25/q50/q75 {_f(p.get('q25'), 0, 3)}/{_f(p.get('q50'), 0, 3)}/{_f(p.get('q75'), 0, 3)}, min " \
        f"{_f(p.get('min'), 0, 4)}; by type "
    s += ", ".join(f"{lab} {_f(d.get('mean'), 0, 3)}" for lab, d in A["by_type"].items())
    if "fallback" in A:
        s += f"; fallback {A['fallback']}, history rows {A['pop']['rows']} ({A['pop']['own_full']} own full curve)"
    if "clip" in A:
        s += f"; pair estimate < 0 (clipped) at {_f(A['clip']['share'], 0, 3)} of {A['clip']['n']} batches"
    if "rob" in A:
        s += f", m2 - nu above it at {_f(A['rob']['share_m2'], 0, 3)}"
    if "query" in A:
        q = A["query"]["partial"]
        s += f"; query filters: alpha q25/q50/q75 {_f(q.get('q25'), 0, 3)}/{_f(q.get('q50'), 0, 3)}/" \
             f"{_f(q.get('q75'), 0, 3)}, query alphas at {_f(A['query']['share_override'], 0, 3)} of queries, " \
             f"{_f(A['query']['share_changed'], 0, 3)} of window weights changed"
    return s


def print_screen(res: dict, by_n: bool = False, per_seed: bool = False, file=None) -> None:
    """The tables of a run: every seed's (per_seed, with >= 2 seeds), then the aggregate (v4.2 runs: also every query
    pooled, and the v4.2 block of every table)."""
    c = res["config"]
    seeds, horizon = c["seeds"], c["horizon"]
    v42 = bool(c.get("v42"))
    visits = VISITS42 if v42 else VISITS
    orc = bool(c.get("oracle_gate"))
    ox = " (ORACLE alphas: every source reads the truth through the fuser's weights)" if c.get("v43") else \
        " (ORACLE gate: every source reads the truth)"
    kx = f"; kappa = {c['kappa']}" + (ox if orc else "") if c.get("kappa") is not None else ""
    if c.get("v44"):              # v4.4: the fuser's s2 and the sigma_eps it assumes
        kx += f"; s2 = {c['v44']['s2']}, sigma_eps = {c['v44']['sigma_eps']:g} ({c['v44']['sigma_eps_src']})"
    oa = (ORACLE_HDR43 if c.get("v43") else True) if orc else False      # v4.3: the oracle rules' header text
    if per_seed and len(seeds) > 1:
        for s in seeds:
            for v, name in visits:
                print_table(f"seed {s}, {name} (n = 1..{horizon}){kx}", dict(res["seeds"][str(s)][v], n_seeds=1), by_n, file,
                            v42, oa)
    for v, name in visits:
        print_table(f"{name} (n = 1..{horizon}), " + (f"mean over {len(seeds)} seeds" if len(seeds) > 1 else f"seed {seeds[0]}")
                    + (" [paired 95% t interval over seeds]" if len(seeds) >= 3 else "") + kx, res["aggregate"][v], by_n, file,
                    v42, oa)
    print(LEGEND, file=file)
    if v42:
        print(LEGEND42, file=file)


def print_borrow(res: dict, file=None) -> None:
    """v4.5 borrow (opt-in): per rule, all seeds and phases pooled, n = 1..horizon and n = 1..H: MAE over all queries,
    first visits, revisits, queries without (nosim: dtrue_all > 0.45) and with a truly similar window, the share that
    borrows (fired) and the mean lambda of the mix rules where they borrow.  Per-seed intervals: summarize_v45."""
    recs = [q for st in res["streams"] for q in st.get("borrow", [])]
    if not recs:
        return
    c = res["config"]
    rules, H = c["v44"]["borrow"], c["v44"]["borrow_horizon"]
    for nmax in sorted({min(c["horizon"], H), H}):
        rs = [q for q in recs if q["n"] <= nmax]
        print(f"\nv4.5 borrow rules, n = 1..{nmax} ({len(rs)} queries, every seed and phase pooled; local = flat):",
              file=file)
        masks = (("all", lambda q: True), ("first", lambda q: q["visit"] == "first"),
                 ("rev", lambda q: q["visit"] == "rev"), ("nosim", lambda q: q["dtrue_all"] > 0.45),
                 ("sim", lambda q: q["dtrue_all"] <= 0.45))
        print(f"  {'rule':16s}" + "".join(f"{'MAE ' + k:>11s}" for k, _ in masks)
              + "".join(f"{'fired ' + k:>12s}" for k, _ in masks) + f"{'lambda':>9s}", file=file)
        for rl in ["local"] + list(rules):
            row = f"  {rl:16s}"
            for _, mk in masks:
                e = [q["err_local"] if rl == "local" else q[rl]["err"] for q in rs if mk(q)]
                row += f"{_f(np.mean(e) if e else float('nan'), 11, 4)}"
            for _, mk in masks:
                fz = [0.0 if rl == "local" else float(q[rl]["fired"]) for q in rs if mk(q)]
                row += f"{_f(np.mean(fz) if fz else float('nan'), 12, 3)}"
            lam = [q[rl]["lam"] for q in rs if rl != "local" and "lam" in q[rl] and q[rl]["fired"]]
            row += _f(np.mean(lam) if lam else float("nan"), 9, 3)
            print(row, file=file)


def run_screen(seeds, phases, cfg_kw: dict, gate, M: int, horizon: int, S: dict, priors, quiet=False, keep_steps=False,
               by_n=False, per_seed=False, kappa=None, s2=None, sigma_eps=None, v44=False, track=None,
               track_freeze=None) -> dict:
    """plan_screen + run_plan (+ print_screen unless quiet)."""
    res = run_plan(plan_screen(seeds, phases, cfg_kw, gate, M, horizon, S, priors, kappa, s2, sigma_eps, v44, track,
                               track_freeze), S, quiet, keep_steps)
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


TOOL_KEYS = ("particles", "gate", "horizon", "phase", "kappa", "s2", "sigma_eps")    # kappa: v4.2; s2, sigma_eps: v4.4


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
        vals = [parse_value(v) for v in split_top(vals)]
    except ValueError as e:
        raise SystemExit(f"--grid: {e}")
    if key == "kappa":        # v4.2: canonical labels ("0", "0.5", "inf", "alpha-oracle:0.05"), every value checked here
        if any(v is None for v in vals):
            raise SystemExit("--grid kappa: numbers >= 0, inf, alpha-oracle[:threshold] or v4.3 rules (kappa = 0 is "
                             "the gate off, inf the gate on)")
        vals = [kappa_label(kappa_value(v)) for v in vals]     # exact labels: equal labels = equal values
        rep = list(dict.fromkeys(v for v in vals if vals.count(v) > 1))
        if rep:
            raise SystemExit(f"--grid kappa: {rep} given more than once (the same run again)")
    if key == "s2":           # v4.4
        bad = [v for v in vals if str(v).strip().lower() not in S2_MODES]
        if bad or len(set(vals)) != len(vals):
            raise SystemExit(f"--grid s2: distinct values among {', '.join(S2_MODES)} (got {vals})")
    return key, vals


def print_grid(key: str, rows: List[tuple], cols: Sequence[str], horizon: int, file=None) -> None:
    """Series table of distance - P per grid value; a column for every source of any run, blank where a run has none.
    v4.2 runs: also every query pooled, and the series of pop-fallback - P and of MAE / cov90 / width; the row of a run
    with the alpha-oracle gate is marked [ORACLE] and the title of every series table with such a row says so."""
    hz = "the horizon" if key == "horizon" else horizon
    v42 = all(res["config"].get("v42") for _, res in rows)
    orc = [bool(res["config"].get("oracle_gate")) for _, res in rows]
    labels = [str(val) + (" " + ORACLE_ROW if o else "") for (val, _), o in zip(rows, orc)]
    v43 = any(res["config"].get("v43") for _, res in rows)       # v4.3: the note names the oracle rules too
    ox = (ORACLE_NOTE43 if v43 else ORACLE_NOTE) if any(orc) else ""
    for v, name in (VISITS42 if v42 else VISITS):
        aggs = [res["aggregate"][v] for _, res in rows]
        ci = max(a.get("n_seeds", 1) for a in aggs) >= 3
        print(f"\ngrid {key}: {name} (n = 1..{hz}); distance - P, mean over seeds"
              + (" [paired 95% t interval]" if ci else "") + ox, file=file)
        cs = [p for p in cols if any(p in a["priors"] for a in aggs)]
        wc = {p: max(28 if ci else 9, len(p) + 2) for p in cs}
        wk = max([12, len(key) + 1] + [len(lab) + 1 for lab in labels])
        print(f"  {key:<{wk}}{'queries':>8}{'match':>7}{'MAE dist':>9}  " + "".join(f"{p:<{wc[p]}}" for p in cs), file=file)
        for lab, a in zip(labels, aggs):
            pd_ = a["priors"]
            cell = {p: ((_ci(pd_[p], "dist_minus") if ci else _f(pd_[p]["dist_minus"], 8)) if p in pd_ else "") for p in cs}
            dist = _f(pd_["distance"]["mae"], 9) if "distance" in pd_ else " " * 9
            print(f"  {lab:<{wk}}{a['n_steps']:>8}{_f(a['match_grid'], 7, 3)}{dist}  "
                  + "".join(f"{cell[p]:<{wc[p]}}" for p in cs), file=file)
        if not v42:
            continue
        c42 = [p for p in dict.fromkeys(["distance"] + list(cols)) if any(p in a["priors"] for a in aggs)]
        _series(f"v4.2 grid {key}: {name} (n = 1..{hz}); pop-fallback - P, mean over seeds"
                + (" [paired 95% t interval]" if ci else "") + ox, key, labels, aggs, [p for p in c42 if p != REF42],
                lambda d: (_ci_k(d, "popfb_minus") if ci else _f(d["popfb_minus"], 8)) if "popfb_minus" in d else "",
                28 if ci else 9, file)
        _series(f"v4.2 grid {key}: {name} (n = 1..{hz}); MAE over all queries / cov90 / width of the 90% interval, mean "
                f"over seeds" + ox, key, labels, aggs, c42,
                lambda d: f"{_f(d['mae_all'], 6)} {_f(d['cov90'], 5, 3)} {_f(d['width'], 5, 3)}", 21, file)


def _series(title: str, key: str, labels: List[str], aggs: List[dict], cols: Sequence[str], cell, colw: int,
            file=None) -> None:
    """v4.2: one series table, a row per grid value (labels: the row labels, [ORACLE] included) and a column per source
    (cell(d) of the source's metrics)."""
    print("\n" + title, file=file)
    wc = {p: max(colw, len(p) + 2) for p in cols}
    wk = max([12, len(key) + 1] + [len(lab) + 1 for lab in labels])
    print(f"  {key:<{wk}}{'queries':>8}  " + "".join(f"{p:<{wc[p]}}" for p in cols), file=file)
    for lab, a in zip(labels, aggs):
        print(f"  {lab:<{wk}}{a['n_steps']:>8}  "
              + "".join(f"{(cell(a['priors'][p]) if p in a['priors'] else ''):<{wc[p]}}" for p in cols), file=file)


def write_json(path: str, argv, res: dict) -> None:
    runs = res["grid"]["runs"] if "grid" in res else [res]
    v42 = any(r["config"].get("v42") for r in runs)      # a run without v4.2 options writes exactly the v4.1 file
    v43 = any(r["config"].get("v43") for r in runs)      # v4.3 rules (opt-in); without them the v4.2 file exactly
    v44 = any(r["config"].get("v44") for r in runs)      # v4.4 (opt-in); without it the earlier file exactly
    out = dict(tool="calib.recall.quick_theta_screen",
               version="v4.4 screen" if v44 else "v4.3 screen" if v43 else "v4.2 screen" if v42 else "v4.1 fast screen",
               argv=list(argv), **res)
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
    ap.add_argument("--priors", nargs="*", default=None,
                    help=f"sources (default: all applicable); {', '.join(PRIORS)}; v4.2 also three-layer:<w>, "
                         f"three-layer-vh[:<v0>[:<w>]]")
    ap.add_argument("--kappa", default=None, metavar="K",
                    help="v4.2 tempered coverage gate: alpha_t = (quarters reached / 4) ** K (0 = gate off, inf = gate on; "
                         "replaces --gate) or alpha-oracle[:threshold] (ORACLE); v4.3: a rule of alpha_t from the "
                         f"partial-projection bias: {', '.join(AR.RULES)} (formulas: calib/recall/alpha_rules.py; the "
                         "*oracle* ones read the truth); default: --gate as in v4.1")
    ap.add_argument("--s2", default=None, choices=S2_MODES,
                    help="v4.4 likelihood scale of the fuser: floor = max(sigma_eps^2, min SSE/N) (default, as before), "
                         "nofloor = min SSE/N, nofloor-df = min SSE/(N-1)")
    ap.add_argument("--sigma_eps", default=None, metavar="X",
                    help="v4.4 noise sd the method assumes (fuser floor and mean-curve fit): a number > 0 or 'true' "
                         "(the stream's noise_sd); default: the tuned file (0.2)")
    ap.add_argument("--v44", action="store_true",
                    help="v4.4 query fields (segment, lag, visit kind, match, true-curve distances) and s_t^2 report "
                         "(set by every v4.4 option)")
    ap.add_argument("--track", type=int, default=None, metavar="N_MAX",
                    help="v4.4 track: estimate and error of distance, all, flat after every batch n = 1..min(segment "
                         "length, N_MAX) of every segment with candidates (retrieval refreshed up to n = F, then frozen "
                         "and the particles filtered on); needs a v4.4 run; default off")
    ap.add_argument("--track_freeze", type=int, default=None, metavar="F",
                    help="v4.4 track: the query whose retrieval is kept after it (1..m; default m, the end of the "
                         "method's search phase)")
    ap.add_argument("--borrow", nargs="+", action="extend", default=None, metavar="RULE",
                    help="v4.5 borrow rules evaluated on the same queries (repeatable; commas allowed): original, "
                         "strict:E, accum:K, mix:U:A (U = log, logpt, sq), pred, pred:nodelta, pred+mix, "
                         "pred-chi:L[:sig], ugate:L (calib/recall/borrow_rules.py); needs a v4.4 run; not with --grid; "
                         "default off; v5.2: flat, pooled, last, wflat:W, pmix:C, sgate:K, sgate:all, oracle-switch, "
                         "oracle-cand, or v52 = the v5.2 list")
    ap.add_argument("--borrow_horizon", type=int, default=None, metavar="H",
                    help="v4.5 borrow: queries n = 1..min(segment length, H) (1..m; default m = 6)")
    ap.add_argument("--borrow_full", action="store_true",
                    help="v5.2: the borrow records go on after n = m to the segment end (retrieval frozen at n = m, the "
                         "filters of that query and the adaptive lambdas going on; calib/recall/borrow_v52.py)")
    ap.add_argument("--tuned", default=TUNED)
    ap.add_argument("--alt", default="e0.45", help="search settings: the entry of tuned['alt'] with this name")
    ap.add_argument("--json", default=None, help="write everything to this file (before the tables are printed)")
    ap.add_argument("--steps", action="store_true", help="with --json: also every query")
    ap.add_argument("--by_n", action="store_true", help="also the matched MAE and distance - P by n")
    ap.add_argument("--per_seed", action="store_true", help="also the table of every seed")
    ap.add_argument("--grid", default=None, metavar="KEY=V1,V2,...",
                    help=f"sweep one option ({', '.join(TOOL_KEYS)} or an MRConfig field; values split at top-level "
                         f"commas) and print a series table")
    ap.add_argument("--grid_cols", nargs="*", default=None,
                    help=f"sources of the series table (default: {', '.join(GRID_COLS)}; in a v4.2 run also its v4.2 sources)")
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
    bad = []
    for p in (a.priors or []) + (a.grid_cols or []):
        try:
            canon_source(p)
        except ValueError:
            bad.append(p)
    if bad:
        ap.error(f"--priors / --grid_cols: unknown {bad}")
    priors = list(a.priors) if a.priors else None
    # --grid_cols in canonical form, three-layer weights checked against the tuned w_flat: before anything runs
    cols = canon_sources(a.grid_cols, S, "--grid_cols") if a.grid_cols is not None else None
    make_cfg(cfg_kw)                                        # refuses unknown fields before anything runs
    print(f"quick theta screen: {S['tuned']} ({S['alt']}: eps={S['eps']}, beta={S['beta']}, m={S['m']}; q={S['q']}, "
          f"h={S['h']}, w_flat={S['wflat']}), seeds {a.seeds}, phases {a.phase}, MRConfig {cfg_kw or 'defaults'}"
          + (f", kappa {a.kappa}" if a.kappa is not None else "") + (f", s2 {a.s2}" if a.s2 is not None else "")
          + (f", sigma_eps {a.sigma_eps}" if a.sigma_eps is not None else ""), flush=True)
    if a.grid is None:
        bx = {} if a.borrow is None and a.borrow_horizon is None else dict(borrow=a.borrow,
                                                                           borrow_horizon=a.borrow_horizon)
        if a.borrow_full:       # v5.2 (opt-in)
            bx = dict(borrow=a.borrow, borrow_horizon=a.borrow_horizon, borrow_full=True)
        res = run_plan(plan_screen(a.seeds, a.phase, cfg_kw, a.gate, a.particles, a.horizon, S, priors, a.kappa,
                                   a.s2, a.sigma_eps, a.v44, a.track, a.track_freeze, **bx), S, keep_steps=a.steps)
        if a.json:
            write_json(a.json, argv, res)
        print_screen(res, a.by_n, a.per_seed)
        if "v52" in res["config"].get("v44", {}):            # v5.2 (opt-in)
            BV.print_table(res)
        elif bx:                # v4.5 borrow (opt-in)
            print_borrow(res)
        return 0
    if a.borrow is not None or a.borrow_horizon is not None or a.borrow_full:
        ap.error("--borrow is not combined with --grid")
    key, vals = parse_grid(a.grid)
    plans = []                                              # every value checked, every stream built, before any run
    for v in vals:
        kw = dict(seeds=a.seeds, phases=a.phase, cfg_kw=dict(cfg_kw), gate=a.gate, M=a.particles, horizon=a.horizon,
                  kappa=a.kappa, s2=a.s2, sigma_eps=a.sigma_eps, v44=a.v44, track=a.track,
                  track_freeze=a.track_freeze)
        if key == "particles":
            kw["M"] = v
        elif key == "gate":
            kw["gate"] = v
        elif key == "horizon":
            kw["horizon"] = v
        elif key == "kappa":
            kw["kappa"] = v
        elif key in ("s2", "sigma_eps"):        # v4.4
            kw[key] = v
        elif key == "phase":
            if not isinstance(v, str):
                ap.error(f"--grid phase: {v!r} is not a phase mode")
            kw["phases"] = [v]
        else:
            kw["cfg_kw"][key] = v
        plans.append((v, plan_screen(S=S, priors=priors, **kw)))
    rows = []
    for v, plan in plans:     # v4.2: a run with the alpha-oracle gate (v4.3: an oracle rule) is marked [ORACLE]
        print(f"\n=== {key} = {v}" + (" " + ORACLE_ROW if kappa_oracle(plan.get("kappa")) else ""), flush=True)
        rows.append((v, run_plan(plan, S, keep_steps=a.steps)))
    if a.json:
        grid = dict(key=key, values=vals)
        if any(r["config"].get("v42") for _, r in rows):     # v4.2: oracle (alpha-oracle gate) per value
            grid["oracle"] = [bool(r["config"].get("oracle_gate")) for _, r in rows]
        write_json(a.json, argv, dict(grid=dict(grid, runs=[r for _, r in rows])))
    for v, r in rows:
        print(f"\n=== {key} = {v}" + (" " + ORACLE_ROW if r["config"].get("oracle_gate") else ""))
        print_screen(r, a.by_n, a.per_seed)
    if cols is None:          # v4.1 default; a v4.2 run adds its v4.2 sources
        cols = list(dict.fromkeys(list(GRID_COLS) + [p for _, r in rows for p in r["config"]["priors"] if is_v42_source(p)]))
    print_grid(key, rows, cols, a.horizon)
    return 0


if __name__ == "__main__":
    sys.exit(main())
