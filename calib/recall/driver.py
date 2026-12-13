"""One pass over a MultiRegime stream: one repository (local) learner + several SR heads.

Per batch t (all methods see the same stream):
  1. freeze every forecasting state on X_t only (local calibrator, each head's recalled learner);
  2. score the frozen forecasts on Y_t;
  3. step the local learner (repository code); a restart (detected or oracle) opens a new
     segment at tau = t; snapshot the anchor expert into the archive as checkpoint t;
  4. step each head: search phase (n <= m) retrieves, re-initialises the recalled learner
     from checkpoints and assimilates B_t; after the decision the recalled learner continues.

The local learner never sees anything a head does (private torch RNG stream per head), so
each SR head with recall switched off reproduces the local baseline exactly.

Opt-in head options added for P2 (defaults leave every earlier head unchanged):
  cont="R2"   continued recall: after n = m a full search over the sliding window of the last m
              batches runs at every batch; a new match starts one more recalled expert in the M1
              mixture (at most k_e recalled experts; an existing expert is never re-initialised);
  ctrl=...    control head: the M1 mixture of the local learner and a second, independent
              restart learner (no recall), to separate the effect of averaging from recall.
Both kinds of head follow an R1 head with the same retrieval settings (their leader) and share
its search phase, so they differ from that head's M1 mixture only through the added part.

Opt-in options added for P2 step 2:
  pool_w="seg"  at every rebuild in the search phase the pooled particles are weighted by the likelihood
                of all batches of the current segment so far (default "last": the newest batch only);
  a local method name ending in "-Refl" (see calib/recall/local.py) runs the whole pass with the theta
  random walk reflected into [0, 3]: the local learner, every recalled learner and the control learner.
  pick="random" control head: the search runs as for the head with the same retrieval settings (same batches
                with a match, same number of entrances, same weights q, same start weight in the mixture),
                but the entrances are drawn at random from all entrances available at that batch;
  rng_index     gives a head the random stream of a fixed position, so that a head keeps its numbers
                when it is listed in another profile;
  PassConfig.intervals=True adds interval diagnostics to every forecast row (see predictive.finish).

Opt-in option of the particle side experiment (default: every head unchanged):
  tf_rep="particle"  a fused-theta head (th_fuse "hist" or "flat", tf_fc "pred") whose theta posterior is a set of
                weighted particles instead of the grid (calib/recall/theta_fuse_pf.py): same likelihood, transition,
                history prior and discrepancy borrowing; the particles carry their own discrepancy (no rank swap).
                tf_M = number of particles (0 = num_particles), tf_pseed = replicate index of its random draws.  The
                grid fuser of the same (q, h) is kept in the pass and gives the grid posterior of the same batches and
                decisions for the diagnostics rows (meta "pfdiag", written by the runner to pfdiag/<job>.csv.gz).

Opt-in option of version v4.2 full (default None: every head unchanged):
  tf_kappa      the coverage gate of a particle fused head's own theta likelihood, set per head: the head reads a
                particle fuser tempered with kappa = tf_kappa (theta_fuse_pf; one fuser per kappa value, with the random
                stream of the fuser without kappa), so that heads with different gate settings run in one pass on one
                stream with one local learner.  Nothing else in the pass reads it (HeadSpec.tf_kappa).  A local learner
                with the tempered gate (method suffix -Gk<K>, calib/recall/local.py) takes such heads only
                (validate_v42f_local).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Sequence

import numpy as np
import torch
from scipy.stats import rankdata

from .fingerprint import FPConfig, fingerprints
from .learner import Checkpoint, DeltaKw, RecalledLearner, TorchRNG, snapshot
from .local import GATE, REFL, anchor_index, build_calibrator, split_gate, split_variant
from .multiregime import GRID_H, Stream
from . import predictive as _pred
from .predictive import Frozen, VecSimulator, finish, freeze_calibrator, freeze_expert, mix, mix_stats, score, stats, widen


@dataclass
class HeadSpec:
    name: str
    eps: float = 0.2
    beta: float = 30.0
    m: int = 4
    window: str = "W0"          # W0 | W1 | W2
    prior: str = "none"         # none | oracle | est   (W3 transition-count prior)
    gamma: float = 1.0
    kappa: float = 1.0
    mix: str = "M0"             # M0 | M1 | M1T | M2
    alpha: float = 0.05
    eta: float = 1.0            # tempering of p_pre in the M1T weight update
    pi_start: str = "half"      # half | dist
    init: str = "PART"
    max_ent: int = 32           # keep at most this many top-weight entrances in the pool
    q_floor: float = 1e-4       # drop entrances with q below this (then renormalise)
    disabled: bool = False      # sanity check: Q_t always empty
    cont: str = "R1"            # R1: retrieval only for n <= m | R2: full search at every batch after n = m as well
    spawn: str = "label"        # R2 only: which match after n = m starts a new recalled expert
                                #   label  its top estimated regime label is carried by no live recalled expert
                                #   oracle same test with the true regime labels (diagnostic upper bound)
                                #   each   every batch with a nonempty Q_t
    k_e: int = 3                # R2 only: at most this many recalled experts in the mixture
    ctrl: str = "none"          # none | matched | always: control head (second restart learner, no recall)
                                #   matched  the second learner enters when, and with the weight with which, the
                                #            leader's recalled learner enters the M1 mixture
                                #   always   it is in the mixture from every restart on, starting at (1/2, 1/2)
    pool_w: str = "last"        # last | seg: which current-segment batches weight the pool at a rebuild (n <= m)
                                #   last  only the newest batch B_t (through the learner's ordinary step)
                                #   seg   all batches B_tau..B_t: the pooled particles get the weight
                                #         q_a w_i prod_{b<t} p(Y_b | X_b, theta_i) before the M particles are
                                #         drawn, and the ordinary step then assimilates B_t
    pick: str = "dist"          # dist | random: which entrances are pooled when the search finds a match
                                #   dist    the entrances selected by the mean-curve distance (the method)
                                #   random  control: as many entrances as the method selected at this batch, with the
                                #           method's weights q, drawn without replacement from all entrances available
                                #           at this batch; no match for the method means no recall for the control
    rng_index: Optional[int] = None   # position whose random stream the head uses (default: its place in the list)
    widen: float = 1.0          # factor c of the "wide" forecast: the local learner's forecast with every particle's
                                # conditional covariance multiplied by c^2 (predictive.widen).  With vague="none" and
                                # c != 1 the head IS that forecast (widened baseline; needs disabled=True)
    vague: str = "none"         # none | wide | pool: a broad extra component in the M1-type mixture
                                #   wide  the local learner's forecast widened by ``widen`` (no history involved)
                                #   pool  the recalled learner of the head named ``vague_head`` (for example the
                                #         equal-weight history pool)
                                # the mixture is then over [local, the head's own recalled learner (when there is
                                # one), vague component (when there is one)], see vague_forecast
    vague_head: str = ""        # vague="pool": name of an earlier head whose recalled learner is the vague component
    pi_vague: float = 0.5       # weight with which the vague component enters the mixture
    borrow: str = "both"        # both | theta | delta: what the recalled learner takes from the selected checkpoints
                                #   both   theta particles and their discrepancy (the method)
                                #   theta  only the theta particles; discrepancy from the current segment alone
                                #   delta  only the discrepancy; theta particles are the local learner's
                                # (RecalledLearner.from_checkpoints; the search and the mixture are unchanged)
    pf_gate: str = "none"       # none | cover | batch: when the recalled learner may reweight its theta particles on
                                # the newest batch B_t (ParticleFilter.step_batch, discrepancy-free likelihood)
                                #   none   always (the method so far)
                                #   cover  only when the inputs of the current segment's batches B_tau..B_t reach all
                                #          four quarters of [0, 1]
                                #   batch  only when the inputs of B_t itself reach all four quarters of [0, 1]
                                # otherwise the step only adds B_t to the discrepancy of every particle (theta
                                # particles and weights stay as pooled).  Uses the observed inputs only.
    th_fuse: str = "none"       # none | hist | flat: theta of the recalled learner from the fused grid posterior
                                # (calib/recall/theta_fuse.py) instead of pooled particles + particle-filter step
                                #   hist  prior = hindsight-smoothed theta posterior of the pooled entrances, combined
                                #         with the batches of the current segment (misfit-aware likelihood scale,
                                #         random walk tf_q); discrepancy borrowed as for borrow="delta"
                                #   flat  control: the same estimator and the same borrowed discrepancy, flat prior
                                #         (no theta from history)
    tf_q: float = 0.02          # th_fuse: random-walk sd per batch of the grid filter
    tf_wflat: float = 0.1       # th_fuse="hist": weight of the flat component in the prior
    tf_h: float = 0.1           # th_fuse: reset hazard of the grid filter's transition
    tf_fc: str = "post"         # th_fuse: theta used for the next forecast: post = posterior after the current batch |
                                # pred = that posterior moved one step by the transition (the model's forecast)
    tf_rep: str = "grid"        # th_fuse: representation of the fused theta posterior: grid (theta_fuse.py, the method) |
                                # particle (theta_fuse_pf.py, opt-in side experiment; needs tf_fc="pred")
    tf_M: int = 0               # tf_rep="particle": number of theta particles (0 = PassConfig.num_particles)
    tf_pseed: int = 0           # tf_rep="particle": replicate index; enters only the seeds of the particle draws
    # ---- Phase 1 diagnostics (opt-in; the defaults leave every head unchanged)
    dist: str = "grid"          # grid | obs: pair distance e(i, j) of the search (pair_e).  obs: for a current batch i
                                # whose inputs do not reach all four quarters of [0, 1], the mean over its own inputs of
                                # (mu_i(x) - mu_j(x))^2 (mean curves evaluated exactly from their stored fit, ObsDist);
                                # a batch that covers [0, 1] keeps the J-grid value
    qw: str = "softmax"         # softmax | uniform | top1: weights on the retained entrances (select_q).  The retained
                                # set is the one of softmax (eps cut, top max_ent, q_floor); uniform = equal weights on
                                # it; top1 = all weight on the entrance with the smallest window distance in Q_t
    tf_delta: str = "borrow"    # th_fuse heads: borrow | fresh.  fresh: no discrepancy from history; one block with
                                # the local learner's support and kernel hyperparameters at batch t, started from the GP
                                # prior and updated at the head's theta particles with the batches tau..t-1 of the current
                                # segment (RecalledLearner.from_fused(delta="fresh"))
    tf_on: str = "match"        # th_fuse heads: match | always.  always (needs th_fuse="flat", tf_delta="fresh"): no
                                # search; the fused learner is built at the first batch of every segment of the local
                                # learner (stream start included) and continued like a recalled learner after the
                                # decision (the fused estimator without any history, "improved local")
    # ---- v4o: retrieval sources of the particle fused head (opt-in; calib/recall/oracle.py; the defaults leave every
    # head unchanged).  The search (Q_t, decisions, M1 start weight) is always the response (mean-curve) rule; these
    # options only change WHICH entrances (and weights) feed the theta prior and the borrowed discrepancy, at the steps
    # where the response rule retains k_t >= 1 entrances.  "otheta" / "odelta" are DIAGNOSTIC ORACLES: they read the
    # simulation's true regime quantities at run time and need oracle=True; no other head reads them.
    oracle: bool = False        # marks a diagnostic oracle head (required with, and only allowed with, otheta / odelta);
                                # a head without it may not use an oracle head as its leader or vague_head (_run_pass)
    ret_theta: str = "resp"     # resp | otheta | random | all: entrances and weights of the theta prior (th_fuse="hist")
                                #   resp    the response retrieval (the method)
                                #   otheta  ORACLE: among all candidate entrances of the step, the nearest in the true-theta
                                #           distance over the response rule's aligned pairs (count and weights: ret_sel)
                                #   random  control: k_t entrances drawn uniformly without replacement from all candidate
                                #           entrances of the step (a generator of its own), equal weights
                                #   all     control: every candidate entrance of the step, equal weights (history pooled)
    ret_delta: str = "resp"     # resp | odelta: entrances and weights of the borrowed discrepancy; odelta = ORACLE, nearest
                                #           in the true-discrepancy L2 distance (count and weights: ret_sel)
    ret_sel: str = "match"      # oracle retrievals: match | top1.  match: k_t entrances (k_t = the number the response rule
                                # retains), weighted by the response rule's own retained weights in oracle-rank order (the
                                # nearest gets the largest); top1: the single oracle-nearest entrance, weight 1
    tf_prior: str = "start"     # v4o control (particle fused head, th_fuse="hist"): start | end.  At a search step with n
                                # batches tau..t:  start  prior = mixture of the smoothed laws at the entrance batches a
                                # (aligned with tau), filtered over tau..t (the method);  end  ("window-end prior") mixture
                                # (same entrances, weights, w_flat) of the smoothed laws at a + n - 1 (aligned with t),
                                # no move, only batch t absorbed (batches tau..t-1 are not used for theta at that step)
    # ---- v4.1a: controls that replace more than the theta prior's source (opt-in; the defaults leave every head
    # unchanged; no truth read).  New values of the v4o fields:  ret_theta = "top1": the theta prior from the response
    # rule's nearest retained entrance alone (the first of the retained set, weight 1);  ret_delta = "same" (with ret_theta
    # "random" or "all"): the borrowed discrepancy from the theta-prior set itself (the same entrances and weights).
    ret_on: str = "match"       # match | cand: when the head recalls.  match: at the search steps where the response rule
                                # retains k_t >= 1 entrances (every earlier head).  cand ("always, no distance"; needs
                                # ret_theta="all", ret_delta="same", pi_start="half"): at every search step with candidate
                                # entrances; the response distance is read for no decision (trigger, sets, weights, M1 start)
                                # and not for the order of its sets (entrance index ascending: oracle.canonical_rank)
    dl_cap: int = 0             # ret_theta="all" with ret_delta="same": 0 = every candidate lends its discrepancy; n > 0 = when
                                # a step has more than n candidates, the discrepancy from a uniform random subset of n of them
                                # (without replacement, a generator of the head's own: Head.sub_rng), equal weights 1 / n; the
                                # theta prior keeps every candidate
    # ---- v4.2 full: the coverage gate set per head (opt-in; None leaves every head unchanged; validate_v42f)
    tf_kappa: Optional[float] = None    # particle fused heads (th_fuse "hist" / "flat", tf_rep "particle"): None = the pass
                                # decides, as before (the binary gate when the local method has the suffix "-Gate", else no
                                # gate); a number >= 0 or inf = the head's theta likelihood is tempered,
                                #   batch t enters theta with L_t^alpha_t,  alpha_t = (q_t / 4) ** tf_kappa,
                                #   q_t = the number of quarters of [0, 1] the batch's inputs reach (theta_fuse_pf.quarters),
                                # 0 = no gate, inf = the binary gate, whatever the pass's gate.  The head reads its own particle
                                # fuser with kappa = tf_kappa (theta_fuse_pf.fuser_key; same seed as the fuser without kappa);
                                # the local learner, the search, the archive and every other head are unchanged


def window_offsets(window: str, n: int, m: int) -> List[int]:
    if window == "W0":
        return list(range(0, n))
    if window == "W1":
        return list(range(-n, n))
    if window == "W2":
        return list(range(n - m, n)) if n < m else list(range(0, n))
    raise ValueError(window)


class Tracker:
    """Segments as seen by the local learner's controller (oracle or detected)."""

    def __init__(self, st: Stream):
        self.st = st
        self.reg_of_batch = np.array([b["reg"] for b in st.batches])
        self.th_star = np.array([b["th"] for b in st.batches])     # evaluation only
        self.thbar: List[float] = []         # posterior mean theta of every archived checkpoint (evaluation only)
        self.completed: List[tuple] = []     # (start, end) inclusive
        self.tau = 0

    def true_label(self, s: int, e: int) -> int:
        return int(np.bincount(self.reg_of_batch[s:e + 1]).argmax())

    def entrances(self, m: int, tau: int, min_r: int, n: int) -> np.ndarray:
        out = []
        for (s, e) in self.completed:
            hi = min(e - m + 1, tau + min_r - max(m, n))   # a + max(m, n) - 1 < tau + min_r
            lo = max(s, -min_r)
            if hi >= lo:
                out.append(np.arange(lo, hi + 1))
        return np.concatenate(out) if out else np.zeros(0, int)

    def seg_index_of(self, a: np.ndarray) -> np.ndarray:
        starts = np.array([s for s, _ in self.completed])
        return np.searchsorted(starts, a, side="right") - 1


def retrieval_key(sp: HeadSpec) -> tuple:
    """Everything that determines the search and the recalled learner (not the mixing rule)."""
    return (sp.eps, sp.beta, sp.m, sp.window, sp.prior, sp.gamma, sp.kappa, sp.init, sp.max_ent, sp.q_floor, sp.disabled,
            sp.pool_w, sp.pick) + ((sp.borrow,) if sp.borrow != "both" else ()) + \
        (("th_fuse", sp.th_fuse, sp.tf_q, sp.tf_wflat) + ((sp.tf_h,) if sp.tf_h != 0.1 else ()) + ((sp.tf_fc,) if sp.tf_fc != "post" else ()) if sp.th_fuse != "none" else ()) +         (("pf_gate", sp.pf_gate) if sp.pf_gate != "none" else ()) + \
        (("tf_rep", sp.tf_rep, sp.tf_M, sp.tf_pseed) if sp.th_fuse != "none" and sp.tf_rep != "grid" else ()) + \
        (("p1", sp.dist, sp.qw, sp.tf_delta, sp.tf_on) if (sp.dist, sp.qw, sp.tf_delta, sp.tf_on) != P1_DEFAULTS else ()) + \
        (("v4o", sp.ret_theta, sp.ret_delta, sp.ret_sel, bool(sp.oracle), sp.tf_prior) if not src_default(sp) else ()) + \
        (("v41a", sp.ret_on, int(sp.dl_cap)) if (sp.ret_on, int(sp.dl_cap)) != V41A_DEFAULTS else ()) + \
        (("v42f", float(sp.tf_kappa)) if sp.tf_kappa is not None else ())


P1_DEFAULTS = ("grid", "softmax", "borrow", "match")     # HeadSpec (dist, qw, tf_delta, tf_on) of every earlier head
SRC_DEFAULTS = ("resp", "resp", "match", False, "start")  # HeadSpec (ret_theta, ret_delta, ret_sel, oracle, tf_prior) of every
                                                          # earlier head (v4o options off)
V41A_DEFAULTS = ("match", 0)                              # HeadSpec (ret_on, dl_cap) of every earlier head (v4.1a options off)


def src_default(sp: HeadSpec) -> bool:
    """True when the v4o options (retrieval sources, oracle flag, window-end prior) and the v4.1a options (trigger,
    discrepancy cap) of a head are all off."""
    return (sp.ret_theta, sp.ret_delta, sp.ret_sel, bool(sp.oracle), sp.tf_prior) == SRC_DEFAULTS and \
        (sp.ret_on, int(sp.dl_cap)) == V41A_DEFAULTS


def is_oracle_spec(sp: HeadSpec) -> bool:
    """A diagnostic oracle head: its decisions read the simulation's true regime quantities (calib/recall/oracle.py)."""
    return sp.ret_theta == "otheta" or sp.ret_delta == "odelta"


def has_src(sp: HeadSpec) -> bool:
    """A head whose theta prior or borrowed discrepancy comes from another retrieval than the response rule (v4o)."""
    return (sp.ret_theta, sp.ret_delta) != ("resp", "resp")


def reads_truth(sp: HeadSpec) -> bool:
    """A head flagged as, or built as, a diagnostic oracle (v4o): its recalled learner, forecasts and labels may come
    from the simulation's true regime quantities, so no other head may read them (_run_pass refuses that)."""
    return bool(sp.oracle) or is_oracle_spec(sp)


def validate_v4o(sp: HeadSpec) -> None:
    """The v4o options of a head (ret_theta, ret_delta, ret_sel, oracle, tf_prior) and the v4.1a options (ret_theta "top1",
    ret_delta "same", ret_on, dl_cap): allowed values and combinations."""
    if not isinstance(sp.dl_cap, int) or isinstance(sp.dl_cap, bool) or sp.dl_cap < 0:
        # checked before the default test below, which reads int(dl_cap) (0.5 would pass as the default 0)
        raise ValueError(f"head {sp.name!r}: dl_cap={sp.dl_cap!r} (a non-negative int)")
    if src_default(sp):
        return
    if sp.ret_theta not in ("resp", "otheta", "random", "all", "top1") or sp.ret_delta not in ("resp", "odelta", "same") or \
            sp.ret_sel not in ("match", "top1") or sp.tf_prior not in ("start", "end") or sp.ret_on not in ("match", "cand") \
            or not isinstance(sp.dl_cap, int) or isinstance(sp.dl_cap, bool) or sp.dl_cap < 0:
        raise ValueError(f"head {sp.name!r}: ret_theta={sp.ret_theta!r}, ret_delta={sp.ret_delta!r}, ret_sel={sp.ret_sel!r}, "
                         f"tf_prior={sp.tf_prior!r}, ret_on={sp.ret_on!r}, dl_cap={sp.dl_cap!r}")
    # v4.1a combinations
    if sp.ret_delta == "same" and sp.ret_theta not in ("random", "all"):
        raise ValueError(f"head {sp.name!r}: ret_delta='same' (discrepancy from the theta-prior set) is defined with "
                         f"ret_theta 'random' or 'all'")
    if sp.ret_theta == "top1" and sp.ret_delta != "resp":
        raise ValueError(f"head {sp.name!r}: ret_theta='top1' (theta prior from the response-nearest entrance) is defined "
                         f"with the response rule's discrepancy (ret_delta='resp')")
    if sp.dl_cap and (sp.ret_theta, sp.ret_delta) != ("all", "same"):
        raise ValueError(f"head {sp.name!r}: dl_cap is defined for ret_theta='all' with ret_delta='same'")
    if sp.ret_on == "cand" and ((sp.ret_theta, sp.ret_delta) != ("all", "same") or sp.pi_start != "half"):
        raise ValueError(f"head {sp.name!r}: ret_on='cand' (recall at every search step, no distance) needs ret_theta='all', "
                         f"ret_delta='same' and pi_start='half'")
    if bool(sp.oracle) != is_oracle_spec(sp):
        raise ValueError(f"head {sp.name!r}: oracle=True is required with, and only allowed with, ret_theta='otheta' or "
                         f"ret_delta='odelta' (diagnostic oracle heads)")
    if sp.ret_sel != "match" and not is_oracle_spec(sp):
        raise ValueError(f"head {sp.name!r}: ret_sel applies to the oracle retrievals only")
    if sp.tf_prior != "start" and (sp.ret_theta, sp.ret_delta) != ("resp", "resp"):
        raise ValueError(f"head {sp.name!r}: tf_prior='end' is defined with the response retrieval only")
    if sp.th_fuse not in ("hist", "flat") or sp.tf_rep != "particle" or sp.tf_fc != "pred" or sp.tf_delta != "borrow" \
            or sp.tf_on != "match" or (sp.dist, sp.qw) != ("grid", "softmax"):
        raise ValueError(f"head {sp.name!r}: the v4o options are defined for the particle fused head (tf_rep='particle', "
                         f"tf_fc='pred', tf_delta='borrow', tf_on='match', dist='grid', qw='softmax')")
    if (sp.ret_theta != "resp" or sp.tf_prior != "start") and sp.th_fuse != "hist":
        raise ValueError(f"head {sp.name!r}: a theta-prior option needs the prior from history (th_fuse='hist')")
    if sp.disabled or is_dependent(sp) or sp.pool_w != "last" or sp.pick != "dist" or sp.borrow != "both" or sp.prior != "none" \
            or sp.vague != "none" or sp.widen != 1.0 or sp.pf_gate != "none" or sp.mix not in ("M0", "M1"):
        raise ValueError(f"head {sp.name!r}: the v4o options are defined for R1 heads (M0 or M1) without a control learner, "
                         f"vague component or label prior, pool_w='last', pick='dist', borrow='both', pf_gate='none'")


def validate_p1(sp: HeadSpec) -> None:
    """The Phase 1 options of a head (dist, qw, tf_delta, tf_on): allowed values and combinations."""
    if sp.dist not in ("grid", "obs") or sp.qw not in ("softmax", "uniform", "top1") or \
            sp.tf_delta not in ("borrow", "fresh") or sp.tf_on not in ("match", "always"):
        raise ValueError(f"head {sp.name!r}: dist={sp.dist!r}, qw={sp.qw!r}, tf_delta={sp.tf_delta!r}, tf_on={sp.tf_on!r}")
    if (sp.tf_delta, sp.tf_on) != ("borrow", "match") and sp.th_fuse == "none":
        raise ValueError(f"head {sp.name!r}: tf_delta / tf_on are options of the fused heads (th_fuse 'hist' or 'flat')")
    if (sp.dist, sp.qw, sp.tf_delta, sp.tf_on) != P1_DEFAULTS and (sp.cont != "R1" or sp.ctrl != "none" or sp.pool_w != "last"
                                                                  or sp.vague != "none" or sp.widen != 1.0):
        raise ValueError(f"head {sp.name!r}: the Phase 1 options are defined for R1 heads without a control learner or "
                         f"vague component, pool_w='last'")
    if sp.tf_on == "always":
        if sp.th_fuse != "flat" or sp.tf_delta != "fresh":
            raise ValueError(f"head {sp.name!r}: tf_on='always' takes nothing from history: needs th_fuse='flat', tf_delta='fresh'")
        if sp.disabled or is_dependent(sp) or sp.vague != "none" or sp.widen != 1.0 or sp.mix not in ("M0", "M1") \
                or (sp.mix == "M1" and sp.pi_start != "half") or (sp.dist, sp.qw) != ("grid", "softmax"):
            raise ValueError(f"head {sp.name!r}: tf_on='always' is an R1 head without search options, M0 or M1 with pi_start='half'")


def validate_v42f(sp: HeadSpec) -> None:
    """v4.2 full: HeadSpec.tf_kappa is None, or a number >= 0 or inf (an int or float; not a bool, a string or nan) on a
    particle fused head (th_fuse 'hist' or 'flat', tf_rep 'particle') without a control learner or continued recall."""
    k = sp.tf_kappa
    if k is None:
        return
    if isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, float, np.integer, np.floating)) or math.isnan(float(k)) \
            or float(k) < 0.0:
        raise ValueError(f"head {sp.name!r}: tf_kappa={k!r} (None, or a number >= 0 or inf)")
    if sp.th_fuse not in ("hist", "flat") or sp.tf_rep != "particle":
        raise ValueError(f"head {sp.name!r}: tf_kappa is an option of the particle fused heads (th_fuse 'hist' or 'flat', "
                         f"tf_rep 'particle')")
    if is_dependent(sp):
        raise ValueError(f"head {sp.name!r}: tf_kappa is defined for R1 heads without a control learner")


def validate_v42f_local(heads_spec: Sequence[HeadSpec]) -> None:
    """v4.2 full: a pass whose local learner has the tempered gate (method suffix -Gk<K>, PFConfig.theta_gate_kappa) takes
    particle fused heads with tf_kappa (R1, no control learner) only: the pass-level gate that every other head reads (the
    fusers of the heads without tf_kappa, a recalled learner's own particle filter, the control learner) is defined for
    the binary gate or none."""
    for sp in heads_spec:
        if sp.tf_kappa is None or sp.th_fuse not in ("hist", "flat") or sp.tf_rep != "particle" or is_dependent(sp):
            raise ValueError(f"head {sp.name!r}: a pass whose local learner has the tempered gate takes particle fused "
                             f"heads with tf_kappa only")


class ObsDist:
    """Mean curves at arbitrary inputs for HeadSpec.dist = "obs".  The mean curve of batch b is
        mu_b(x) = sum_k w_bk y_sim(x, theta_k) + k(x, Z) K_ZZ^{-1} mbar_b,   mbar_b = sum_k w_bk m_bk
    (fingerprint.Fingerprinter: weights w_bk on the theta grid, discrepancy means m_bk on the support Z), so the
    pair (w_b, mbar_b) of every batch (n_theta + n_support numbers) is stored and mu_b is evaluated exactly at any x.
    Per current batch c: None when its inputs reach all four quarters of [0, 1], else the evaluation matrices at its
    inputs and mu_c there (cached)."""

    def __init__(self, fp, W: np.ndarray, MB: np.ndarray, batches):
        self.fp, self.W, self.MB, self.batches = fp, W, MB, batches
        self.cache: Dict[int, object] = {}

    def info(self, c: int):
        c = int(c)
        if c not in self.cache:
            x = np.asarray(self.batches[c]["x"], float).reshape(-1)
            if quarter_mask(x) == 15:
                self.cache[c] = None
            else:
                YS, G = self.fp.design(x)
                self.cache[c] = (YS, G, self.W[c] @ YS + self.MB[c] @ G)
        return self.cache[c]

    def e(self, js: np.ndarray, c: int) -> np.ndarray:
        """mean over the inputs x of batch c of (mu_c(x) - mu_j(x))^2, for every j in js (batch c must be partial)."""
        YS, G, mc = self.info(c)
        mj = self.W[js] @ YS + self.MB[js] @ G
        return ((mj - mc[None, :]) ** 2).mean(1)


def pair_e(sp: HeadSpec, tr, mu: np.ndarray, ia: np.ndarray, ic: np.ndarray) -> np.ndarray:
    """Squared distance e(i, j) of every aligned pair (current batch i = ic[k], historical batch j = ia[k]).
    dist="grid" (the method): sum_k h_k (mu_i(g_k) - mu_j(g_k))^2 on the J-grid, the earlier arithmetic exactly.
    dist="obs": a current batch whose inputs X_i do not reach all four quarters of [0, 1] (the gate's rule) gets
    (1 / N_i) sum_{x in X_i} (mu_i(x) - mu_j(x))^2; a batch that covers [0, 1] keeps the grid value."""
    d = mu[ia] - mu[ic]
    e = (d * d) @ GRID_H
    if sp.dist == "grid":
        return e
    od = tr.obsd
    for c in np.unique(ic):
        if od.info(c) is not None:
            k = ic == c
            e[k] = od.e(ia[k], c)
    return e


def select_q(sp: HeadSpec, s: np.ndarray, inQ: np.ndarray):
    """Retained entrances and their weights (the arithmetic of the method, factored out).  q = softmax of the
    scores s over Q_t (positions inQ); retained set = the top max_ent by q with q >= q_floor (at least the best
    one).  Returns (q, keep, qsel): keep = positions in the subset inQ, qsel = their weights:
      softmax  q renormalised on the retained set (the method);
      uniform  1 / |retained| on the same set;
      top1     weight 1 on the first entrance of that order, the one with the largest q (= the smallest window
               distance D^2 when the head has no label prior)."""
    sq = s[inQ] - s[inQ].max()
    q = np.exp(sq); q /= q.sum()
    order = np.argsort(-q)[: sp.max_ent]
    keep = order[q[order] >= sp.q_floor]
    if keep.size == 0:
        keep = order[:1]
    if sp.qw == "softmax":
        qsel = q[keep] / q[keep].sum()
    elif sp.qw == "uniform":
        qsel = np.full(len(keep), 1.0 / len(keep))
    elif sp.qw == "top1":
        keep = order[:1]
        qsel = np.ones(1)
    else:
        raise ValueError(sp.qw)
    return q, keep, qsel


def quarter_mask(x) -> int:
    """bit q is set when some input of the batch lies in the quarter [q/4, (q+1)/4] of [0, 1]"""
    q = np.clip(np.floor(4.0 * np.asarray(x, float).reshape(-1)).astype(int), 0, 3)
    return int(sum(1 << int(v) for v in np.unique(q)))


def pf_gate_skip(sp: HeadSpec, tr, t: int, X) -> bool:
    """HeadSpec.pf_gate: True when the recalled learner must not reweight theta on batch t (inputs X)."""
    if sp.pf_gate == "none":
        return False
    if sp.pf_gate == "batch":
        return quarter_mask(X) != 15
    if sp.pf_gate == "cover":
        u = 0
        for r in range(tr.tau, t + 1):
            u |= quarter_mask(tr.st.batches[r]["x"])
        return u != 15
    raise ValueError(sp.pf_gate)


class Head:
    """One SR variant.  Heads with the same retrieval_key share one search and one recalled learner:
    the first such head (the leader) owns them, the others (followers) only keep their own mixture
    weights.  The recalled learner does not depend on the mixing rule, so this is the same computation
    done once, and M0/M1/M1T/M2 are then compared on the same recalled learner."""

    def __init__(self, spec: HeadSpec, rng_seed: int, leader: Optional["Head"] = None):
        self.spec = spec
        self.leader = leader
        self.rng = TorchRNG(rng_seed)
        self.est_labels: List[int] = []
        self.identity: Dict[int, int] = {}
        self.n_labels = 0
        self.learner: Optional[RecalledLearner] = None
        self.reset_segment()
        self.retrieval_rows: List[dict] = []
        self.label_rows: List[dict] = []

    def reset_segment(self):
        self.learner = None
        self.decided = False
        self.use_recall = False
        self.cur_label = None
        self.last_q = None          # (entrances, q) at the last retrieval
        self.pi = None
        self.pi_filt = None         # M1: weights after the last update and before the fixed share (filtered weights of the
                                    # mixture indicator); None until the first update of the segment, when the start
                                    # weights are both the filtered and the forecast weights
        self.hist_scores = {"local": [], "rec": []}
        self.fr_rec = None
        self.tf_p = None            # th_fuse: the fused grid posterior of the recalled learner
        self._fc = None             # per-batch forecast cache of the recalled learner (leaders only)
        self.search_hit_t = -1      # last batch at which the search phase produced a recalled learner
        self.last_dmin = float("nan")
        self.extra = []             # R2: recalled experts started after n = m (dicts: learner, label, born)
        self.pi_all = None          # R2: weights over [local, leader's recalled learner (if used), extra...]
        self.rec0_dropped = False   # R2: the leader's recalled learner was dropped from this head's mixture
        self.pi3 = None             # vague heads: weights by component name ("loc", "rec", "vague")
        self.o_gov = None           # v4o heads: (batch, 1 if the theta-prior and discrepancy entrance sets and weights equal the
                                    # response rule's) of the search step that built the current recalled learner

    # ------------------------------------------------------------- labels / prior
    def seg_labels(self, tr: Tracker) -> List[int]:
        if self.spec.prior == "oracle":
            return [tr.true_label(s, e) for s, e in tr.completed]
        return list(self.est_labels)

    def log_prior(self, labs_seq: List[int], ents_lab: np.ndarray) -> np.ndarray:
        if not labs_seq:
            return np.zeros(len(ents_lab))
        prev = labs_seq[-1]
        L = len(set(labs_seq))
        g = self.spec.gamma
        cnt: Dict[int, int] = {}
        for a, b in zip(labs_seq[:-1], labs_seq[1:]):
            if a == prev and b != a:
                cnt[b] = cnt.get(b, 0) + 1
        tot = sum(cnt.values())
        den = tot + max(L - 1, 1) * g
        p = np.array([(cnt.get(int(j), 0) + g) / den for j in ents_lab])
        return np.log(p)

    def close_segment(self, tr: Tracker, s: int, e: int):
        """Called when the segment [s, e] completes; assigns its estimated label."""
        if self.leader is not None:      # labels and retrieval live in the leader
            self.reset_segment()
            return
        lab = None
        if self.decided and self.use_recall and self.cur_label is not None:
            lab = self.cur_label
        elif not self.decided and self.last_q is not None and len(self.last_q[0]) > 0:
            lab = self._label_from_q(tr, *self.last_q)
        if lab is None:
            lab = self.n_labels
            self.n_labels += 1
            self.identity[lab] = tr.true_label(s, e)
        self.est_labels.append(int(lab))
        self.label_rows.append(dict(head=self.spec.name, seg_start=s, seg_end=e, est_label=int(lab),
                                    true_reg=tr.true_label(s, e), correct=int(self.identity.get(lab, -1) == tr.true_label(s, e))))
        self.reset_segment()

    def _label_from_q(self, tr: Tracker, ents, q) -> int:
        labs = np.array(self.est_labels)[tr.seg_index_of(ents)]
        acc: Dict[int, float] = {}
        for l, w in zip(labs, q):
            acc[int(l)] = acc.get(int(l), 0.0) + float(w)
        return max(sorted(acc), key=lambda k: acc[k])


def is_dependent(sp: HeadSpec) -> bool:
    """Heads that are defined relative to an R1 leader (continued recall, control heads)."""
    return sp.cont != "R1" or sp.ctrl != "none"


class ControlLearner:
    """A second restart learner, independent of the local one (opt-in; used by control heads only).

    It is the repository's particle-specific restart learner (the ``PS-Oracle-BRPC-F`` construction)
    restarted from the prior at exactly the batches at which the local learner restarts, whatever
    the local learner's tau source is.  It runs on its own torch RNG stream, so the local learner
    and every other head are unchanged by its presence."""

    def __init__(self, emu, sigma_eps: float, num_particles: int, rng_seed: int, method: str = "PS-Oracle-BRPC-F"):
        self.emu, self.sigma_eps, self.num_particles = emu, float(sigma_eps), int(num_particles)
        self.method = method         # "PS-Oracle-BRPC-F", or its "-Refl" variant when the local learner is one
        self.rng = TorchRNG(rng_seed)
        self.cal = None
        self._fc = None

    def step(self, X, Y, restart: bool) -> None:
        with self.rng:
            if self.cal is None:
                if not restart:          # nothing to mix before the local learner's first restart
                    return
                self.cal, _ = build_calibrator(self.method, self.emu, self.sigma_eps, self.num_particles, ())
            elif restart:
                self.cal.bocpd.restart_batches.add(int(self.cal.bocpd._batch_idx))
            self.cal.step_batch(X, Y)

    def forecast(self, cal, fr_loc: Frozen, ai: int, X, Y, F, rho: float) -> dict:
        fc = self._fc
        if fc is None or fc["key"] is not fr_loc:
            e = self.cal.bocpd.experts[0]
            with self.rng:
                comp = freeze_expert(e.pf.particles.theta, e.pf.particles.logw, e.delta_state, X, self.emu, rho, self.sigma_eps)
            fr = freeze_calibrator(cal, X, self.emu, rho, self.sigma_eps, substitute=(ai, comp), base=fr_loc)
            st = stats(fr, Y)
            fc = dict(key=fr_loc, stats=st)
            self._fc = fc
        return fc


@dataclass
class PassConfig:
    local_method: str = "PS-Oracle-BRPC-F"
    sigma_eps: float = 0.05
    num_particles: int = 1024
    tau_source: str = "oracle"     # oracle | detected | delayedK
    delay: int = 0
    max_batches: Optional[int] = None
    match_tol: float = 0.05
    fp: FPConfig = field(default_factory=FPConfig)
    share_learners: bool = True    # heads with the same retrieval_key share one recalled learner
    intervals: bool = False        # opt-in: interval diagnostics (sd_pred, cov90, cov50, cov90_g, cov50_g) in every row
    theta_ci: bool = False         # opt-in: central 90% interval of the filtered theta posterior in every row (th_lo90,
                                   # th_hi90; predictive.theta_atoms / finish)
    seg_diag: bool = False         # opt-in: column dmin_prev in every row = mean-curve distance (Stream.regime_dist) of
                                   # the row's regime to the nearest regime of an earlier segment (0 on a revisit, nan in
                                   # the first segment)
    oracle_diag: bool = False      # opt-in (v4o): evaluation-only columns in the retrieval row of every search step of every
                                   # head that searches (n_true, o_resp1 ... o_ddl_oq; oracle.diag_columns) and the true
                                   # distances of the entrance sets a v4o head uses (o_th_dq, o_dl_dq, ...).  Reads the true
                                   # regime quantities for evaluation only: no decision of any head depends on it


def run_pass(st: Stream, pc: PassConfig, heads_spec: Sequence[HeadSpec], seed: int, verbose: bool = False):
    old_pit, old_ci = _pred.OPTS["pit"], _pred.OPTS.get("thci", False)
    _pred.OPTS["pit"] = bool(pc.intervals)
    _pred.OPTS["thci"] = bool(pc.theta_ci)
    try:
        return _run_pass(st, pc, heads_spec, seed, verbose)
    finally:
        _pred.OPTS["pit"] = old_pit
        _pred.OPTS["thci"] = old_ci


def _run_pass(st: Stream, pc: PassConfig, heads_spec: Sequence[HeadSpec], seed: int, verbose: bool = False):
    torch.manual_seed(int(seed))
    np.random.seed(int(seed))
    emu = VecSimulator()
    T = len(st.batches) if pc.max_batches is None else min(pc.max_batches, len(st.batches))
    true_taus = [s["tau"] for s in st.segments if s["tau"] > 0]
    restart_batches = [min(t + pc.delay, T) for t in true_taus] if "Oracle" in pc.local_method else None
    cal, cfg = build_calibrator(pc.local_method, emu, pc.sigma_eps, pc.num_particles, restart_batches)
    rho = cfg.model.rho
    kw = DeltaKw(rho=rho, num_support=cfg.model.delta_inducing_num_points, lambda_delta=cfg.model.delta_bpc_lambda,
                 obs_noise_var=pc.sigma_eps ** 2, markov_enabled=cfg.model.delta_bpc_markov_enabled,
                 markov_rho=cfg.model.delta_bpc_markov_rho,
                 markov_process_noise_scale=cfg.model.delta_bpc_markov_process_noise_scale,
                 markov_process_noise_type=cfg.model.delta_bpc_markov_process_noise_type)
    for sp in heads_spec:
        validate_p1(sp)
        validate_v4o(sp)
        validate_v42f(sp)
    if getattr(cfg.pf, "theta_gate_kappa", None) is not None:      # v4.2 full: the local learner's tempered gate (opt-in)
        validate_v42f_local(heads_spec)
    t0 = time.time()
    tr = Tracker(st)
    tr.oracle = None
    tr.gate = getattr(cfg.pf, "theta_gate_x", None) is not None     # the gate of the pass's grid fusers (read by theta_fuse_pf)
    if pc.oracle_diag or any(is_oracle_spec(sp) for sp in heads_spec):
        # opt-in (v4o): the true per-batch theta* and discrepancy, read by the diagnostic oracle heads (decisions) and by
        # the evaluation-only columns of PassConfig.oracle_diag; built only then
        from .oracle import OracleTruth
        tr.oracle = OracleTruth(st, T)
    if any(sp.dist == "obs" for sp in heads_spec):
        # opt-in: the same mean curves (identical numbers) and the stored fit of every batch for ObsDist
        from .fingerprint import fingerprints_and_states
        mu, fpo, Wfp, MBfp = fingerprints_and_states(st.batches[:T], pc.fp)
        tr.obsd = ObsDist(fpo, Wfp, MBfp, st.batches)
    else:
        mu = fingerprints(st.batches[:T], pc.fp)
    t_fp = time.time() - t0
    fgrid = st.f_grid[:T]
    dmin_prev = None
    if pc.seg_diag:
        dmin_prev, seen = [], []
        for sgm in st.segments:
            dmin_prev.append(float(min(st.regime_dist[sgm["reg"], j] for j in seen)) if seen else float("nan"))
            seen.append(sgm["reg"])
    tf_specs = [sp for sp in heads_spec if sp.th_fuse != "none"]
    tr.fusers = {}                  # th_fuse heads: one grid filter per random-walk sd (reads the observed batches only)
    if tf_specs:
        from .theta_fuse import ThetaFuser
        for sp in tf_specs:
            if (sp.tf_q, sp.tf_h) not in tr.fusers:
                tr.fusers[(sp.tf_q, sp.tf_h)] = ThetaFuser(pc.sigma_eps, q=sp.tf_q, hazard=sp.tf_h,
                                                           gate=getattr(cfg.pf, "theta_gate_x", None) is not None)
    # opt-in (HeadSpec.tf_rep = "particle"): one particle fuser per (q, h, particle count, replicate) on a random stream
    # of its own; the grid fuser of the same (q, h) above also exists then and serves the diagnostics.  v4.2 full
    # (HeadSpec.tf_kappa set): one more fuser per kappa value, tempered with it (no binary gate), with the seed of the fuser
    # without kappa (the kappa is not part of the seed: fusers of different kappa share their random numbers)
    tr.pfusers, tr.pfdiag, tr.pf_seconds = {}, [], {}
    for sp in tf_specs:
        if sp.tf_rep == "grid":
            continue
        if sp.tf_rep != "particle" or sp.tf_fc != "pred" or sp.th_fuse not in ("hist", "flat"):
            raise ValueError(f"head {sp.name!r}: tf_rep={sp.tf_rep!r} needs tf_rep='particle', th_fuse 'hist' or 'flat' and tf_fc='pred'")
        from .theta_fuse_pf import TAG, ParticleThetaFuser, fuser_key, stream_id
        key = fuser_key(sp, pc.num_particles)
        if key not in tr.pfusers:
            kap = {} if sp.tf_kappa is None else dict(kappa=float(sp.tf_kappa))      # v4.2 full (opt-in)
            tr.pfusers[key] = ParticleThetaFuser(pc.sigma_eps, q=sp.tf_q, hazard=sp.tf_h, M=key[2],
                                                 gate=getattr(cfg.pf, "theta_gate_x", None) is not None and not kap,
                                                 seed=(int(seed), TAG, 1, stream_id(st, pc), int(round(sp.tf_q * 1e6)),
                                                       int(round(sp.tf_h * 1e6)), key[2], key[3]), **kap)
        tr.pf_seconds[sp.name] = dict(diag=0.0)
    if tr.pfusers:
        tr.pf_seconds["_smooth_diag"] = dict(diag=0.0)
    archive: List[Checkpoint] = []
    heads: List[Head] = []
    leaders: Dict[tuple, Head] = {}
    ctrl = None
    if any(hs.ctrl != "none" for hs in heads_spec):
        ctrl = ControlLearner(emu, pc.sigma_eps, pc.num_particles, rng_seed=seed * 1000 + 7,
                              method="PS-Oracle-BRPC-F" + (REFL if split_variant(split_gate(pc.local_method)[0])[1] else "")
                              + (GATE if split_gate(pc.local_method)[1] else ""))
    for i, hs in enumerate(heads_spec):
        k = retrieval_key(hs)
        if hs.pick not in ("dist", "random"):
            raise ValueError(f"head {hs.name!r}: pick={hs.pick!r}")
        if hs.rng_index is not None:
            i = int(hs.rng_index)        # the head's random stream; the list position by default
        vsrc = None
        vhead = None
        if hs.vague != "none" or hs.widen != 1.0:
            if hs.vague not in ("none", "wide", "pool"):
                raise ValueError(f"head {hs.name!r}: vague={hs.vague!r}")
            if is_dependent(hs):
                raise ValueError(f"head {hs.name!r}: widen / vague are defined for R1 heads without a control learner")
            if hs.vague == "none" and not hs.disabled:
                raise ValueError(f"head {hs.name!r}: widen without a vague component is the widened baseline (disabled=True)")
            if hs.vague != "none" and hs.mix != "M1":
                raise ValueError(f"head {hs.name!r}: a vague component needs the M1 mixture")
            if hs.vague == "pool":
                cand = [x for x in heads if x.spec.name == hs.vague_head]
                if not cand:
                    raise ValueError(f"head {hs.name!r}: vague_head={hs.vague_head!r} must be listed before it")
                vhead = cand[-1]
                vsrc = cand[-1].leader if cand[-1].leader is not None else cand[-1]
        if is_dependent(hs):
            # continued-recall and control heads always follow the latest R1 head with the same retrieval settings
            lead = leaders.get(k)
            if lead is None:
                raise ValueError(f"head {hs.name!r} needs an R1 head with the same retrieval settings listed before it")
            if hs.cont == "R2" and (hs.mix != "M1" or hs.ctrl != "none"):
                raise ValueError(f"head {hs.name!r}: cont='R2' is defined for the M1 mixture only")
            if hs.ctrl != "none" and hs.mix != "M1":
                raise ValueError(f"head {hs.name!r}: control heads use the M1 mixture")
            if hs.cont == "R2" and hs.pool_w != "last":
                raise ValueError(f"head {hs.name!r}: pool_w={hs.pool_w!r} is defined for the search phase (R1) only")
            hd = Head(hs, rng_seed=seed * 1000 + 17 + i, leader=lead)
            hd.ctrl_learner = ctrl
        else:
            lead = leaders.get(k) if pc.share_learners else None
            hd = Head(hs, rng_seed=seed * 1000 + 17 + i, leader=lead)
            if lead is None:
                leaders[k] = hd
        hd.vague_src = vsrc
        if not reads_truth(hs):
            # truth isolation (v4o): a head that is not a diagnostic oracle never reads a learner, forecast, label or
            # retrieval built from the true regime quantities, neither through its leader (shared learner, labels and
            # retrieval; R2 / control heads follow a leader too) nor through its vague component (vague="pool": the
            # named head and the head whose learner it uses).  No other path lets a head read another head's state.
            for what, other in (("leader", hd.leader), (f"vague_head {hs.vague_head!r}", vhead),
                                (f"vague source (leader of vague_head {hs.vague_head!r})", vsrc)):
                if other is not None and reads_truth(other.spec):
                    raise ValueError(f"head {hs.name!r}: its {what} is the diagnostic oracle head {other.spec.name!r}, which "
                                     f"reads the true regime quantities; only a diagnostic oracle head (oracle=True) may read it")
        if hs.th_fuse != "none" and hs.tf_rep != "grid":
            from .theta_fuse_pf import TAG, stream_id
            hd.pf_rng = np.random.default_rng([seed * 1000 + 17 + i, TAG, stream_id(st, pc), int(hs.tf_pseed)])
        if hs.ret_theta == "random":
            # opt-in (v4o random-retrieval control): a generator of its own for the selection only, so that the head's
            # other draws (pf_rng, torch) stay those of the head on the same position (common random numbers)
            from .oracle import SEL_TAG
            from .theta_fuse_pf import stream_id
            hd.sel_rng = np.random.default_rng([seed * 1000 + 17 + i, SEL_TAG, stream_id(st, pc)])
        if hs.dl_cap:
            # opt-in (v4.1a discrepancy cap): the uniform subset of the discrepancy donors from a generator of its own
            # (pf_rng, torch and sel_rng untouched)
            from .oracle import SUB_TAG
            from .theta_fuse_pf import stream_id
            hd.sub_rng = np.random.default_rng([seed * 1000 + 17 + i, SUB_TAG, stream_id(st, pc)])
        heads.append(hd)
    rows: List[dict] = []
    audit = dict(n_scored=0, tag_changed=0)
    timing = dict(fp=t_fp, local=0.0, freeze=0.0, heads=0.0)   # fp = time spent on the mean curves
    if ctrl is not None:
        timing["ctrl"] = 0.0
    seg_of_batch = [b["seg"] for b in st.batches]
    head_sec = {h.spec.name: [0.0, 0.0] for h in heads}      # seconds per head: [head_step, head_forecast]
    t_grid = 0.0                                             # seconds in the grid fusers (add_batch, close_segment)

    for t in range(T):
        b = st.batches[t]
        X = torch.tensor(b["x"], dtype=torch.float64)[:, None]
        Y = torch.tensor(b["y"], dtype=torch.float64)
        F = torch.tensor(b["f"], dtype=torch.float64)
        seg = st.segments[b["seg"]]
        base = dict(seed=seed, t=t, seg=b["seg"], n_true=b["n_in_seg"], seg_len=seg["len"], reg=b["reg"],
                    prev_reg=seg["prev_reg"], pred_type=seg["pred_type"], revisit=int(seg["revisit"]),
                    confusable=int(st.regimes[b["reg"]].confusable_with >= 0), struct_hit=int(seg["struct_hit"]),
                    N=b["N"], theta_star=b["th"], n_det=t - tr.tau + 1, tau_source=pc.tau_source,
                    local=pc.local_method, sigma_eps=pc.sigma_eps)
        if dmin_prev is not None:
            base["dmin_prev"] = dmin_prev[b["seg"]]
        # ---------------- 1-2. freeze on X_t, then score on Y_t
        if t > 0:
            s0 = time.time()
            fr_loc = freeze_calibrator(cal, X, emu, rho, pc.sigma_eps)
            ai = anchor_index(cal)
            fr_loc._stats = stats(fr_loc, Y)          # shared by every head at this batch
            sc = finish(fr_loc._stats, Y, F)
            rows.append(dict(base, method=pc.local_method, recall_on=0, **sc))
            timing["freeze"] += time.time() - s0
            s0 = time.time()
            for h in heads:
                s1 = time.time()
                rows.append(dict(base, method=h.spec.name, **head_forecast(h, cal, fr_loc, ai, X, Y, F, emu, rho, pc.sigma_eps, sc)))
                head_sec[h.spec.name][1] += time.time() - s1
            timing["heads"] += time.time() - s0
            audit["n_scored"] += 1
        # ---------------- 3. local step
        s0 = time.time()
        tag_before = sum(float(e.pf.particles.theta.sum()) + float(e.pf.particles.logw.sum()) for e in cal.bocpd.experts) if t > 0 else None
        info = cal.step_batch(X, Y)
        tag_after = sum(float(e.pf.particles.theta.sum()) + float(e.pf.particles.logw.sum()) for e in cal.bocpd.experts)
        if tag_before is not None and tag_before != tag_after:
            audit["tag_changed"] += 1
        restart = bool(info.get("did_restart", False)) and t > 0
        archive.append(snapshot(cal.bocpd.experts[anchor_index(cal)]))
        tr.thbar.append(float((torch.exp(archive[-1].logw.double()) * archive[-1].theta.double()).sum()))
        timing["local"] += time.time() - s0
        s1 = time.time()
        for fu in tr.fusers.values():
            fu.add_batch(b["x"], b["y"])
        t_grid += time.time() - s1
        for pfu in tr.pfusers.values():
            pfu.add_batch(b["x"], b["y"])
        if restart:
            s, e = tr.tau, t - 1
            tr.completed.append((s, e))
            s1 = time.time()
            for fu in tr.fusers.values():
                fu.close_segment(s, e)
            t_grid += time.time() - s1
            if tr.pfusers:
                from .theta_fuse_pf import smooth_diag
                for key, pfu in tr.pfusers.items():
                    pfu.close_segment(s, e)
                    smooth_diag(tr, key, s, e)
            for h in heads:
                h.close_segment(tr, s, e)
            tr.tau = t
        if ctrl is not None:
            s0 = time.time()
            ctrl.step(X, Y, restart)
            timing["ctrl"] += time.time() - s0
        # ---------------- 4. heads
        s0 = time.time()
        n = t - tr.tau + 1
        for h in heads:
            s1 = time.time()
            head_step(h, tr, t, n, X, Y, mu, fgrid, archive, cal, emu, rho, pc, kw, seg_of_batch)
            head_sec[h.spec.name][0] += time.time() - s1
        timing["heads"] += time.time() - s0
        if verbose and t % 100 == 0:
            print(f"  t={t} segs={len(tr.completed)} local={timing['local']:.0f}s heads={timing['heads']:.0f}s", flush=True)

    mem = sum(c.nbytes() for c in archive)
    retr = [r for h in heads for r in h.retrieval_rows]
    labs = [r for h in heads for r in h.label_rows]
    det = [s for s, _ in tr.completed[1:]] + ([tr.tau] if tr.tau > 0 else [])
    meta = dict(timing=timing, archive_bytes=mem, audit=audit, detected_taus=det, true_taus=true_taus, T=T)
    if tr.pfusers:
        # particle heads in the pass: seconds per head [head_step, head_forecast] (the particle heads' head_step seconds
        # include their diagnostics, given separately), of the fusers, and the diagnostics rows
        meta.update(timing_heads=head_sec, timing_tf=dict(grid_fuser=t_grid, particle_fuser={str(k): f.seconds for k, f in tr.pfusers.items()},
                                                          diag={k: v["diag"] for k, v in tr.pf_seconds.items()}),
                    pfdiag=tr.pfdiag)
    return rows, retr, labs, meta


# ----------------------------------------------------------------------------- heads
def head_forecast(h: Head, cal, fr_loc: Frozen, ai: int, X, Y, F, emu, rho, sigma_eps, sc_loc: Optional[dict] = None) -> dict:
    """Forecast of one head for the batch (X, Y, F).  Everything is frozen on X before Y is used.

    sc_loc: the local learner's score on this batch (already computed by the caller); reused when the
    head forecasts with the local learner.  Recalled-learner quantities are cached on the leader, so
    heads that share a recalled learner compute them once."""
    sp = h.spec
    src = h.leader if h.leader is not None else h
    out = dict(recall_on=0, Qsize=len(src.last_q[0]) if src.last_q is not None else 0,
               qmax=float(max(src.last_q[1])) if src.last_q is not None and len(src.last_q[1]) else float("nan"),
               pi_rec=float("nan"), pi_rec_filt=float("nan"))
    if has_src(src.spec):
        # v4o heads: the search step that built the recalled learner of this forecast (o_gov_t) and whether its entrance
        # sets and weights were the response rule's (o_same = 1: the learner is the reference's); nan without recall
        g = src.o_gov if src.learner is not None else None
        out.update(o_same=float(g[1]) if g is not None else float("nan"), o_gov_t=float(g[0]) if g is not None else float("nan"))
    st_l = getattr(fr_loc, "_stats", None)
    if st_l is None:
        st_l = stats(fr_loc, Y)
        fr_loc._stats = st_l
    if sc_loc is None:
        sc_loc = finish(st_l, Y, F)
    if sp.vague != "none" or sp.widen != 1.0:
        return vague_forecast(h, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps, st_l, out)
    if sp.ctrl != "none":
        return ctrl_forecast(h, cal, fr_loc, ai, X, Y, F, rho, sc_loc, st_l, out)
    if sp.cont == "R2" and h.extra:
        return r2_forecast(h, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps, st_l, out)
    if src.learner is None:
        out.update(sc_loc)
        return out
    fc = leader_fc(src, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps)
    st_r = fc["stats"]
    out["recall_on"] = 1
    if sp.mix == "M0":
        out.update(fc["full"])
        return out
    N = Y.numel()
    lp_l = (st_l["lp"] / N) * N
    lp_r = (st_r["lp"] / N) * N
    if sp.mix in ("M1", "M1T"):
        pi = h.pi
        pf = h.pi_filt if h.pi_filt is not None else pi     # filtered weights of the state that makes this forecast
        ms = mix_stats([(float(pi[0]), st_l), (float(pi[1]), st_r)])
        # theta_filt = E[theta | batches before this one]: the parts' filtered means under the filtered weights of the
        # mixture indicator.  pi already holds the fixed share, which is the indicator's transition to this batch, so it
        # weights the forecast and theta_hat (as before) but not the filtered estimate
        ms["theta_filt"] = float(pf[0] * st_l["theta_filt"] + pf[1] * st_r["theta_filt"])
        if "thq" in ms:
            # opt-in theta interval: the filtered theta posterior is the parts' filtered posteriors under the same
            # filtered weights as theta_filt
            ms["thq"] = _pred.mix_atoms([(float(pf[0]), st_l["thq"]), (float(pf[1]), st_r["thq"])])
        out.update(finish(ms, Y, F))
        out["pi_rec"] = float(pi[1])
        out["pi_rec_filt"] = float(pf[1])
        eta = sp.eta if sp.mix == "M1T" else 1.0
        lw = np.log(np.maximum(pi, 1e-300)) + eta * np.array([lp_l, lp_r])
        lw -= lw.max()
        p = np.exp(lw); p /= p.sum()
        h.pi_filt = p.copy()        # the normalised update, before the fixed share
        h.pi = (1 - sp.alpha) * p + sp.alpha / 2.0
    elif sp.mix == "M2":
        hl, hr = h.hist_scores["local"][-3:], h.hist_scores["rec"][-3:]
        use_rec = (not hl) or (sum(hr) >= sum(hl))
        out.update(fc["full"] if use_rec else sc_loc)
        out["pi_rec"] = float(use_rec)
    h.hist_scores["local"].append(lp_l)
    h.hist_scores["rec"].append(lp_r)
    return out


def leader_fc(src: Head, cal, fr_loc: Frozen, ai: int, X, Y, F, emu, rho, sigma_eps) -> dict:
    """Forecast of a leader's recalled learner for this batch, computed once and cached on the leader."""
    fc = src._fc
    if fc is None or fc["key"] is not fr_loc:
        with src.rng:
            comp = freeze_expert(src.learner.pf.particles.theta, src.learner.pf.particles.logw, src.learner.delta_state, X, emu, rho, sigma_eps,
                                 theta_filt=getattr(src.learner, "theta_post_mean", None),
                                 th_dist=getattr(src.learner, "th_dist", None))
        fr_rec = freeze_calibrator(cal, X, emu, rho, sigma_eps, substitute=(ai, comp), base=fr_loc)
        st_r = stats(fr_rec, Y)
        fc = dict(key=fr_loc, stats=st_r, full=finish(st_r, Y, F))
        src._fc = fc
    return fc


def _share_update(pi: np.ndarray, lps: Sequence[float], alpha: float) -> np.ndarray:
    """pi_e <- pi_e p_e(Y_t | X_t), normalised, followed by the fixed share (1 - alpha) pi + alpha / E."""
    lw = np.log(np.maximum(pi, 1e-300)) + np.asarray(lps, float)
    lw -= lw.max()
    p = np.exp(lw); p /= p.sum()
    return (1 - alpha) * p + alpha / len(p)


def _wide_stats(fr_loc: Frozen, c: float, Y) -> dict:
    """Quantities of the local forecast widened by c, computed once per batch and c (cached on fr_loc)."""
    cache = fr_loc.__dict__.setdefault("_wide", {})
    if c not in cache:
        cache[c] = stats(widen(fr_loc, c), Y)
    return cache[c]


def vague_forecast(h: Head, cal, fr_loc: Frozen, ai: int, X, Y, F, emu, rho, sigma_eps, st_l: dict, out: dict) -> dict:
    """Widened baseline (vague="none", widen=c) or the mixture with a vague component.

    Mixture: components "loc" (local learner), "rec" (the head's recalled learner, while there is one) and
    "vague" (widened local forecast, or the recalled learner of ``vague_head`` while there is one).  The weights
    restart at every restart of the local learner from loc = 1.  A component that appears enters with weight p
    and the others are scaled by 1 - p (p = pi_vague for "vague"; for "rec" the head's M1 start weight, that
    is the distance rule or 1/2); when both appear at the same batch "vague" enters first.  A component that
    disappears is dropped and the rest renormalised.  After the forecast the weights of the components present
    get the fixed-share update of the M1 mixture (_share_update with alpha)."""
    sp = h.spec
    if sp.vague == "none":
        out.update(finish(_wide_stats(fr_loc, sp.widen, Y), Y, F))
        return out
    src = h.leader if h.leader is not None else h
    parts = {"loc": st_l}
    if src.learner is not None:
        parts["rec"] = leader_fc(src, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps)["stats"]
    if sp.vague == "wide":
        parts["vague"] = _wide_stats(fr_loc, sp.widen, Y)
    elif h.vague_src.learner is not None:
        parts["vague"] = leader_fc(h.vague_src, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps)["stats"]
    w = {k: v for k, v in (h.pi3 or {"loc": 1.0}).items() if k in parts}
    tot = sum(w.values())
    w = {k: v / tot for k, v in w.items()}
    for k in ("vague", "rec"):
        if k in parts and k not in w:
            p = float(sp.pi_vague) if k == "vague" else (float(h.pi[1]) if h.pi is not None else 0.5)
            w = {j: v * (1.0 - p) for j, v in w.items()}
            w[k] = p
    keys = [k for k in ("loc", "rec", "vague") if k in parts]
    pi = np.array([w[k] for k in keys])
    # theta_filt of this row is still mixed with the forecast weights (head not used with the fused-theta profiles)
    out.update(finish(mix_stats([(float(p), parts[k]) for p, k in zip(pi, keys)]), Y, F))
    out.update(recall_on=int("rec" in parts), pi_rec=float(w["rec"]) if "rec" in w else float("nan"),
               vague_on=int("vague" in parts), pi_vague=float(w["vague"]) if "vague" in w else float("nan"))
    if len(keys) > 1:
        pi = _share_update(pi, [parts[k]["lp"] for k in keys], sp.alpha)
    h.pi3 = dict(zip(keys, (float(p) for p in pi)))
    return out


def ctrl_forecast(h: Head, cal, fr_loc: Frozen, ai: int, X, Y, F, rho, sc_loc: dict, st_l: dict, out: dict) -> dict:
    """Control head: M1 mixture of the local learner and the second restart learner (no recall)."""
    sp, L, C = h.spec, h.leader, h.ctrl_learner
    out.update(Qsize=0, qmax=float("nan"), ctrl_on=0)
    on = C.cal is not None and h.pi is not None and (sp.ctrl == "always" or L.learner is not None)
    if not on:
        out.update(sc_loc)
        return out
    st_c = C.forecast(cal, fr_loc, ai, X, Y, F, rho)["stats"]
    pi = h.pi
    # theta_filt of this row is still mixed with the forecast weights (head not used with the fused-theta profiles)
    out.update(finish(mix_stats([(float(pi[0]), st_l), (float(pi[1]), st_c)]), Y, F))
    out.update(pi_rec=float(pi[1]), ctrl_on=1)
    h.pi = _share_update(pi, [st_l["lp"], st_c["lp"]], sp.alpha)
    return out


def r2_forecast(h: Head, cal, fr_loc: Frozen, ai: int, X, Y, F, emu, rho, sigma_eps, st_l: dict, out: dict) -> dict:
    """Continued recall with at least one expert started after n = m: M1 mixture over the local learner,
    the leader's recalled learner (unless dropped) and the extra recalled experts."""
    sp, L = h.spec, h.leader
    parts = [st_l]
    if L.learner is not None and not h.rec0_dropped:
        parts.append(leader_fc(L, cal, fr_loc, ai, X, Y, F, emu, rho, sigma_eps)["stats"])
    for ex in h.extra:
        with h.rng:
            comp = freeze_expert(ex["learner"].pf.particles.theta, ex["learner"].pf.particles.logw, ex["learner"].delta_state, X, emu, rho, sigma_eps,
                                 theta_filt=getattr(ex["learner"], "theta_post_mean", None))
        parts.append(stats(freeze_calibrator(cal, X, emu, rho, sigma_eps, substitute=(ai, comp), base=fr_loc), Y))
    pi = h.pi_all
    assert len(pi) == len(parts), (len(pi), len(parts))
    # theta_filt of this row is still mixed with the forecast weights (head not used with the fused-theta profiles)
    out.update(finish(mix_stats([(float(w), st) for w, st in zip(pi, parts)]), Y, F))
    out.update(recall_on=1, pi_rec=float(pi[1:].sum()), n_rec=len(parts) - 1, pi_extra=float(pi[len(pi) - len(h.extra):].sum()))
    h.pi_all = _share_update(pi, [st["lp"] for st in parts], sp.alpha)
    return out


def fast_auc(match: np.ndarray, s: np.ndarray) -> float:
    """Area under the ROC curve (ties count one half); same value as sklearn.metrics.roc_auc_score."""
    r = rankdata(s)
    n1 = int(match.sum())
    n0 = int(len(match) - n1)
    return float((r[match].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def _v4o_sources(h: Head, tr: Tracker, t: int, ents, R, D2, inQ, q, sel_pos, qsel, pc: PassConfig):
    """Opt-in (v4o) part of a search step with candidates (calib/recall/oracle.py).  PassConfig.oracle_diag: the
    evaluation-only oracle columns of the retrieval row.  A head with other retrieval sources (has_src) at a step where
    the response rule retains k_t >= 1 entrances: returns the entrance sets {"th": (entrances, weights) of the theta
    prior, "dl": those of the borrowed discrepancy}, writes the row columns o_th_* / o_dl_* (count, equal to the response
    set, weight on the current true regime, and with the truth available the weighted true distance; o_th_ddl: the
    weighted true-discrepancy distance of the theta-prior set) and h.o_gov; None otherwise (the reference's build).
    Only oracle heads (oracle=True) take a decision from the truth.

    v4.1a (opt-in): ret_theta "top1" = the response rule's nearest retained entrance, weight 1; ret_delta "same" = the
    discrepancy from the theta-prior set (with dl_cap > 0 and more candidates than dl_cap: a uniform subset of dl_cap of
    them from Head.sub_rng, equal weights); ret_on "cand" = sets at every step with candidates, also without a response
    match (k_t = 0), its sets in the canonical order (entrance index ascending) instead of the response rank, so that no
    response distance enters its subset draw or the fuser's particle allocation; the column o_dl_dth (evaluation only) =
    the weighted true-theta distance of the discrepancy set."""
    from . import oracle as O
    sp = h.spec
    rank = O.response_rank(D2, inQ, q)
    dist = O.step_distances(tr, t, ents, R) if (pc.oracle_diag or is_oracle_spec(sp)) else None
    row = h.retrieval_rows[-1]
    if pc.oracle_diag:
        row.update(O.diag_columns(tr, t, ents, rank, dist, sel_pos, qsel))
    if not has_src(sp) or not (len(qsel) or sp.ret_on == "cand"):
        return None
    resp = (np.asarray(sel_pos, int), np.asarray(qsel, float))
    # order of the sets (it decides the subset draw and the particle allocation): the response rank; ret_on="cand" (no
    # distance, v4.1a): the entrance index; the response rank stays for the evaluation columns
    rk = O.canonical_rank(ents) if sp.ret_on == "cand" else rank
    if sp.ret_theta == "otheta":
        th = O.select_oracle(dist[0], rank, qsel, sp.ret_sel)
    elif sp.ret_theta == "random":
        th = O.select_random(h.sel_rng, len(ents), len(qsel), rank)
    elif sp.ret_theta == "all":
        th = O.select_all(len(ents), rk)
    elif sp.ret_theta == "top1":
        th = O.select_resp_top1(resp[0])
    else:
        th = resp
    if sp.ret_delta == "odelta":
        dl = O.select_oracle(dist[1], rank, qsel, sp.ret_sel)
    elif sp.ret_delta == "same":
        dl = O.select_subset(h.sub_rng, th[0], sp.dl_cap, rk) if sp.dl_cap and len(th[0]) > sp.dl_cap else th
    else:
        dl = resp

    def same(a) -> bool:
        return bool(np.array_equal(a[0], resp[0]) and np.array_equal(a[1], resp[1]))

    cur = tr.reg_of_batch[t]
    for tag, (pos, w), j in (("th", th, 0), ("dl", dl, 1)):
        row[f"o_{tag}_n"] = int(len(pos))
        row[f"o_{tag}_same"] = int(same((pos, w)))
        row[f"o_{tag}_corr_w"] = float(w[tr.reg_of_batch[ents[pos]] == cur].sum())        # evaluation only
        row[f"o_{tag}_dq"] = float(w @ np.sqrt(dist[j][pos])) if dist is not None else float("nan")   # evaluation only
    # evaluation only: the true-discrepancy distance of the theta-prior set (for :rnd the d_delta of its random entrances,
    # next to the response, oracle and all-candidate sets of the oracle_diag columns); no draw, no decision
    row["o_th_ddl"] = float(th[1] @ np.sqrt(dist[1][th[0]])) if dist is not None else float("nan")
    if not (sp.ret_theta in ("resp", "otheta", "random", "all") and sp.ret_delta in ("resp", "odelta") and sp.ret_on == "match"):
        # v4.1a heads only (the v4o heads keep their columns): the true-theta distance of the discrepancy set; evaluation only
        row["o_dl_dth"] = float(dl[1] @ np.sqrt(dist[0][dl[0]])) if dist is not None else float("nan")
    h.o_gov = (int(t), int(same(th) and same(dl)))
    return dict(th=(ents[th[0]], th[1]), dl=(ents[dl[0]], dl[1]))


def head_step(h: Head, tr: Tracker, t: int, n: int, X, Y, mu, fgrid, archive, cal, emu, rho, pc: PassConfig, kw, seg_of_batch):
    sp = h.spec
    if not tr.completed and sp.tf_on != "always":
        return
    if sp.tf_on == "always" and h.leader is None:
        always_step(h, tr, t, n, X, Y, archive, cal, emu, rho, pc, kw)
        return
    if h.leader is not None:
        # follower: the leader (earlier in the list) has already done this batch's search and learner step
        L = h.leader
        if L.search_hit_t == t and h.pi is None:
            if sp.pi_start == "dist":
                pr = float(np.clip(1.0 - L.last_dmin / sp.eps, 0.05, 0.95))
                h.pi = np.array([1 - pr, pr])
            else:
                h.pi = np.array([0.5, 0.5])
        if sp.ctrl == "always" and h.pi is None and h.ctrl_learner.cal is not None:
            h.pi = np.array([0.5, 0.5])
        if sp.cont == "R2":
            r2_step(h, tr, t, n, X, Y, mu, archive, cal, emu, rho, pc, kw, seg_of_batch)
        return
    if n <= sp.m and not h.decided:
        R = window_offsets(sp.window, n, sp.m)
        min_r = min(R)
        ents = tr.entrances(sp.m, tr.tau, min_r, n)
        if sp.disabled:
            ents = ents[:0]
        vsrc = None                 # v4o heads: entrance sets of the theta prior and of the discrepancy (_v4o_sources)
        if ents.size:
            Ra = np.array(R)
            ia = (ents[:, None] + Ra[None, :]).reshape(-1)
            ic = np.repeat((tr.tau + Ra)[None, :], len(ents), 0).reshape(-1)
            D2 = pair_e(sp, tr, mu, ia, ic).reshape(len(ents), len(R)).mean(1)
            s = -sp.beta * len(R) * D2
            if sp.prior != "none":
                labs_seq = h.seg_labels(tr)
                ent_lab = np.array(labs_seq)[tr.seg_index_of(ents)]
                s = s + sp.kappa * h.log_prior(labs_seq, ent_lab)
            inQ = D2 <= sp.eps ** 2
            # retrieval diagnostics (ground truth: aligned true curves over r = 0..n-1)
            r0 = np.arange(n)
            ia0 = (ents[:, None] + r0[None, :]).reshape(-1)
            ic0 = np.repeat((tr.tau + r0)[None, :], len(ents), 0).reshape(-1)
            dt = fgrid[ia0] - fgrid[ic0]
            Dtrue = np.sqrt(((dt * dt) @ GRID_H).reshape(len(ents), n).mean(1))
            match = Dtrue <= pc.match_tol
            cur_reg = tr.reg_of_batch[t]
            ent_true_reg = tr.reg_of_batch[ents]
            if inQ.any():
                q, keep, qsel = select_q(sp, s, inQ)             # HeadSpec.qw (softmax = the method)
                sel_pos = np.flatnonzero(inQ)[keep]              # positions of the pooled entrances in ents
                ents_sel = ents[inQ][keep]
                corr_w = float(q[ent_true_reg[inQ] == cur_reg].sum())
                if sp.pick == "random":
                    # control: the same number of entrances and the same weights, entrances drawn at random
                    # from all entrances available at this batch (the head's private random stream)
                    with h.rng:
                        perm = torch.randperm(len(ents))[: len(ents_sel)].numpy()
                    ents_sel = ents[perm]
                    sel_pos = perm
            else:
                ents_sel, qsel, corr_w = ents[:0], np.zeros(0), 0.0
                sel_pos = np.zeros(0, int)
            auc = float("nan")
            if 0 < match.sum() < len(match):
                auc = fast_auc(match, s)
            seg = tr.st.segments[seg_of_batch[t]]
            h.retrieval_rows.append(dict(head=sp.name, t=t, tau=tr.tau, n=n, n_ent=int(len(ents)), Qsize=int(inQ.sum()),
                                         qmax=float(qsel.max()) if qsel.size else float("nan"),
                                         auc=auc, top1_match=int(match[np.argmax(s)]), any_match=int(match.any()),
                                         top1_Dtrue=float(Dtrue[np.argmax(s)]), corr_label_w=corr_w,
                                         # evaluation only (true regime labels): weight of the pooled entrances that
                                         # belong to the current true regime, whether the best-scored entrance does,
                                         # whether any available entrance does, and how many entrances are pooled
                                         sel_corr_w=float(qsel[tr.reg_of_batch[ents_sel] == cur_reg].sum()) if ents_sel.size else 0.0,
                                         top1_reg_ok=int(ent_true_reg[np.argmax(s)] == cur_reg),
                                         any_reg=int((ent_true_reg == cur_reg).any()), n_sel=int(ents_sel.size),
                                         # evaluation only (true noiseless curves): distance of the pooled entrances to
                                         # the current segment (weighted by q), of the closest and of the average
                                         # available entrance, and the weighted age of the pooled entrances in batches
                                         sel_Dtrue=float(qsel @ Dtrue[sel_pos]) if ents_sel.size else float("nan"),
                                         min_Dtrue=float(Dtrue.min()), mean_Dtrue=float(Dtrue.mean()),
                                         sel_age=float(qsel @ (tr.tau - ents_sel)) if ents_sel.size else float("nan"),
                                         reg=int(cur_reg), pred_type=seg["pred_type"],
                                         seg_true_start=int(seg["tau"]), revisit=int(seg["revisit"])))
            # evaluation only (true theta*): how good is the theta held by the archive?  err(a) = |posterior mean theta
            # of the checkpoint that entrance a would contribute (after n batches of its segment) - theta* of batch t|
            thb = np.asarray(tr.thbar)
            ck_err = np.abs(thb[ents + n - 1] - tr.th_star[t])
            same = ent_true_reg == cur_reg
            loc_err = float(abs(thb[t] - tr.th_star[t]))
            ends = np.array([abs(thb[e] - tr.th_star[t]) for (s, e) in tr.completed if tr.true_label(s, e) == cur_reg])
            nan = float("nan")
            h.retrieval_rows[-1].update(
                th_loc_err=loc_err,                                           # local learner after batch t
                th_sel_err=float(qsel @ ck_err[sel_pos]) if ents_sel.size else nan,      # pooled checkpoints, q-weighted
                th_selmean_err=float(abs(qsel @ thb[ents_sel + n - 1] - tr.th_star[t])) if ents_sel.size else nan,
                th_sel_best=float(ck_err[sel_pos].min()) if ents_sel.size else nan,
                th_all_err=float(ck_err.mean()), th_best_err=float(ck_err.min()),        # all available entrances
                th_better=float((ck_err < loc_err).mean()),                   # share of them better than local
                th_reg_err=float(ck_err[same].mean()) if same.any() else nan,            # entrances of the true regime
                th_reg_best=float(ck_err[same].min()) if same.any() else nan,
                th_reg_better=float((ck_err[same] < loc_err).mean()) if same.any() else nan,
                th_regend_err=float(ends.mean()) if ends.size else nan,       # last checkpoint of earlier visits
                th_regend_best=float(ends.min()) if ends.size else nan)
            h.last_q = (ents_sel, qsel)
            if pc.oracle_diag or not src_default(sp):
                # opt-in (v4o): oracle diagnostics of this step; entrance sets of a head with other retrieval sources
                vsrc = _v4o_sources(h, tr, t, ents, R, D2, inQ, q if inQ.any() else None, sel_pos, qsel, pc)
                if sp.ret_on == "cand" and vsrc is not None:
                    h.last_q = vsrc["th"]       # v4.1a ret_on="cand": the head's own pool (labels, raw Qsize / qmax)
        else:
            ents_sel, qsel = ents[:0], np.zeros(0)
            h.last_q = (ents_sel, qsel)
        if ents_sel.size or (sp.ret_on == "cand" and vsrc is not None):     # v4.1a ret_on="cand": every step with candidates
            # tf_delta="fresh": no checkpoint of history is read (the fused theta prior reads the fuser's smoothed
            # history only); the discrepancy starts from the local learner's checkpoint of this batch
            cks = [] if sp.tf_delta == "fresh" else [archive[int(a) + n - 1] for a in ents_sel]
            fkw = dict(delta="fresh", local_ck=archive[t], seg=_seg_batches(tr, t)) if sp.tf_delta == "fresh" else {}
            pre = None
            if sp.pool_w == "seg":
                # earlier batches of the current segment, tau..t-1 (the step below assimilates B_t)
                pre = [(torch.tensor(tr.st.batches[r]["x"], dtype=torch.float64)[:, None],
                        torch.tensor(tr.st.batches[r]["y"], dtype=torch.float64)) for r in range(tr.tau, t)]
            elif sp.pool_w != "last":
                raise ValueError(sp.pool_w)
            bkw = {}
            if sp.borrow != "both":
                if sp.pool_w != "last":
                    raise ValueError(f"head {sp.name!r}: borrow={sp.borrow!r} is defined for pool_w='last'")
                bkw = dict(borrow=sp.borrow, local_ck=archive[t])
                if sp.borrow == "theta":
                    bkw["seg"] = [(torch.tensor(tr.st.batches[r]["x"], dtype=torch.float64)[:, None],
                                   torch.tensor(tr.st.batches[r]["y"], dtype=torch.float64)) for r in range(tr.tau, t)]
            with h.rng:
                first = h.learner is None
                if sp.th_fuse != "none" and sp.tf_rep != "grid":
                    # opt-in: the fused posterior held by weighted particles (calib/recall/theta_fuse_pf.py)
                    from .theta_fuse_pf import search_build
                    if vsrc is not None:
                        # v4o: the theta prior and the borrowed discrepancy from their own entrance sets (oracle.py);
                        # the checkpoints are those of the discrepancy's entrances
                        (e_th, q_th), (e_dl, q_dl) = vsrc["th"], vsrc["dl"]
                        search_build(h, tr, t, [archive[int(a) + n - 1] for a in e_dl], e_th, q_th, cal, emu, kw, pc,
                                     dsel=(e_dl, q_dl), **fkw)
                    else:
                        search_build(h, tr, t, cks, ents_sel, qsel, cal, emu, kw, pc, **fkw)
                elif sp.th_fuse != "none":
                    if sp.th_fuse not in ("hist", "flat") or sp.tf_fc not in ("post", "pred"):
                        raise ValueError(f"head {sp.name!r}: th_fuse={sp.th_fuse!r}, tf_fc={sp.tf_fc!r}")
                    fu = tr.fusers[(sp.tf_q, sp.tf_h)]
                    h.tf_p = fu.posterior(tr.tau, t, ents_sel, qsel, flat_only=(sp.th_fuse == "flat"), w_flat=sp.tf_wflat)
                    h.learner = RecalledLearner.from_fused(cks, [int(a) for a in ents_sel], qsel.tolist(),
                                                           fu.sample(h.tf_p, pc.num_particles), cal.cfg.pf, emu, kw, **fkw)
                    h.retrieval_rows[-1]["tf_err"] = float(abs(fu.mean(h.tf_p) - tr.th_star[t]))
                else:
                  h.learner = RecalledLearner.from_checkpoints(cks, [int(a) for a in ents_sel], qsel.tolist(),
                                                             pc.num_particles, cal.cfg.pf, emu, kw,
                                                             pre=pre, sigma_eps=pc.sigma_eps, **bkw)
                h.retrieval_rows[-1].update(getattr(h.learner, "build_diag", {}))   # this batch's retrieval row
                if pf_gate_skip(sp, tr, t, X):
                    h.learner.skip_pf_once = True          # theta stays as pooled; B_t only enters the discrepancy
                    h.retrieval_rows[-1]["pf_skipped"] = 1
                h.learner.step(X, Y, emu, rho, pc.sigma_eps)
                if sp.th_fuse != "none" and sp.tf_rep != "grid":
                    from .theta_fuse_pf import forecast_move
                    forecast_move(h, tr, pc)
                elif sp.th_fuse != "none" and sp.tf_fc == "pred":
                    h.learner.fuse_forecast(fu.sample(fu.predict(h.tf_p), pc.num_particles))
                    if _pred.OPTS.get("thci"):
                        h.learner.th_dist = (fu.grid, h.tf_p)      # opt-in theta interval: the grid posterior
            h.search_hit_t = t
            h.last_dmin = float(np.sqrt(np.min(D2[inQ]))) if sp.ret_on != "cand" else float("nan")   # cand: no distance read
            if h.pi is None:
                if sp.pi_start == "dist":
                    Dmin = h.last_dmin
                    pr = float(np.clip(1.0 - Dmin / sp.eps, 0.05, 0.95))
                    h.pi = np.array([1 - pr, pr])
                else:
                    h.pi = np.array([0.5, 0.5])
        else:
            h.learner = None
            h.tf_p = None
        if n == sp.m:
            h.decided = True
            h.use_recall = h.learner is not None
            h.cur_label = h._label_from_q(tr, *h.last_q) if h.use_recall else None
        return
    if h.learner is not None:
        _after_search(h, tr, t, X, Y, archive, emu, rho, pc, kw)


def _after_search(h: Head, tr: Tracker, t: int, X, Y, archive, emu, rho, pc: PassConfig, kw) -> None:
    """One batch of a recalled learner after the search phase (the earlier inline code of head_step, unchanged), plus
    the opt-in tf_delta="fresh" refresh and theta-interval bookkeeping."""
    sp = h.spec
    with h.rng:
        if sp.th_fuse != "none" and h.tf_p is not None and sp.tf_rep != "grid":
            from .theta_fuse_pf import step_update
            step_update(h, tr, t, pc)       # opt-in particle posterior: reweight, resample (discrepancy follows)
        elif sp.th_fuse != "none" and h.tf_p is not None:
            fu = tr.fusers[(sp.tf_q, sp.tf_h)]
            p_new = fu.advance(h.tf_p, t)
            h.learner.fuse_move(fu.sample(p_new, pc.num_particles))
            h.tf_p = p_new
        if sp.tf_delta == "fresh":
            refresh_fresh(h, tr, t, archive, emu, kw)
        if pf_gate_skip(sp, tr, t, X):
            h.learner.skip_pf_once = True
        h.learner.step(X, Y, emu, rho, pc.sigma_eps)
        if sp.th_fuse != "none" and h.tf_p is not None and sp.tf_rep != "grid":
            from .theta_fuse_pf import forecast_move
            forecast_move(h, tr, pc)
        elif sp.th_fuse != "none" and h.tf_p is not None and sp.tf_fc == "pred":
            h.learner.fuse_forecast(tr.fusers[(sp.tf_q, sp.tf_h)].sample(tr.fusers[(sp.tf_q, sp.tf_h)].predict(h.tf_p), pc.num_particles))
            if _pred.OPTS.get("thci"):
                h.learner.th_dist = (tr.fusers[(sp.tf_q, sp.tf_h)].grid, h.tf_p)


def _seg_batches(tr: Tracker, t: int) -> list:
    """The batches tau..t-1 of the current segment as (X, Y) tensors."""
    return [(torch.tensor(tr.st.batches[r]["x"], dtype=torch.float64)[:, None],
             torch.tensor(tr.st.batches[r]["y"], dtype=torch.float64)) for r in range(tr.tau, t)]


def refresh_fresh(h: Head, tr: Tracker, t: int, archive, emu, kw) -> None:
    """tf_delta="fresh": while the head's discrepancy block is missing (the local discrepancy was not initialised
    when the learner was built), build it as soon as the local learner's checkpoint of this batch has one: support
    and hyperparameters of archive[t], prior mean 0 and covariance K_ZZ, updated with the batches tau..t-1 at the
    current theta particles (the step then adds B_t)."""
    ds = h.learner.delta_state
    if ds.components[0] is not None or archive[t].means is None:
        return
    from .learner import fresh_component
    th = h.learner.pf.particles.theta[:, 0].to(torch.float64)
    ds.components[0] = fresh_component(archive[t], th[:, None], emu, kw, _seg_batches(tr, t))
    ds.labels = torch.zeros(th.numel(), dtype=torch.long)
    ds.cols = torch.arange(th.numel())


def always_step(h: Head, tr: Tracker, t: int, n: int, X, Y, archive, cal, emu, rho, pc: PassConfig, kw) -> None:
    """HeadSpec.tf_on="always" (with th_fuse="flat", tf_delta="fresh"; leader): the fused estimator without any
    history ("improved local").  At the first batch of every segment of the local learner (n = 1, the stream start
    included): theta prior U[lo, hi], filtered over the batch (particle: ParticleThetaFuser.prior_sample +
    filter_from; grid: ThetaFuser.posterior with flat_only), the learner built with a fresh discrepancy
    (RecalledLearner.from_fused(delta="fresh")), stepped and moved as after a search hit.  Every later batch of the
    segment: the after-search update (_after_search).  No search, no mean curve and no checkpoint other than
    archive[t] is read; a minimal retrieval row (n_ent = 0) carries tf_err and the build diagnostics."""
    sp = h.spec
    if n > 1 and h.learner is not None:
        _after_search(h, tr, t, X, Y, archive, emu, rho, pc, kw)
        return
    seg = tr.st.segments[tr.st.batches[t]["seg"]]
    nan = float("nan")
    h.retrieval_rows.append(dict(head=sp.name, t=t, tau=tr.tau, n=n, n_ent=0, Qsize=0, qmax=nan, n_sel=0,
                                 reg=int(tr.reg_of_batch[t]), pred_type=seg["pred_type"],
                                 seg_true_start=int(seg["tau"]), revisit=int(seg["revisit"])))
    no = np.zeros(0, int)
    fkw = dict(delta="fresh", local_ck=archive[t], seg=_seg_batches(tr, t))
    with h.rng:
        if sp.tf_rep != "grid":
            from .theta_fuse_pf import search_build
            search_build(h, tr, t, [], no, np.zeros(0), cal, emu, kw, pc, **fkw)
        else:
            fu = tr.fusers[(sp.tf_q, sp.tf_h)]
            h.tf_p = fu.posterior(tr.tau, t, no, np.zeros(0), flat_only=True, w_flat=sp.tf_wflat)
            h.learner = RecalledLearner.from_fused([], [], [], fu.sample(h.tf_p, pc.num_particles), cal.cfg.pf, emu, kw, **fkw)
            h.retrieval_rows[-1]["tf_err"] = float(abs(fu.mean(h.tf_p) - tr.th_star[t]))
        h.retrieval_rows[-1].update(getattr(h.learner, "build_diag", {}))
        if pf_gate_skip(sp, tr, t, X):
            h.learner.skip_pf_once = True
            h.retrieval_rows[-1]["pf_skipped"] = 1
        h.learner.step(X, Y, emu, rho, pc.sigma_eps)
        if sp.tf_rep != "grid":
            from .theta_fuse_pf import forecast_move
            forecast_move(h, tr, pc)
        elif sp.tf_fc == "pred":
            h.learner.fuse_forecast(fu.sample(fu.predict(h.tf_p), pc.num_particles))
            if _pred.OPTS.get("thci"):
                h.learner.th_dist = (fu.grid, h.tf_p)
    h.search_hit_t = t
    h.last_q = (no, np.zeros(0))
    h.decided = True
    h.use_recall = True
    h.cur_label = None
    if h.pi is None:
        h.pi = np.array([0.5, 0.5])


def _top_label(labels: Sequence[int], q: np.ndarray) -> int:
    acc: Dict[int, float] = {}
    for l, w in zip(labels, q):
        acc[int(l)] = acc.get(int(l), 0.0) + float(w)
    return max(sorted(acc), key=lambda k: acc[k])


def r2_step(h: Head, tr: Tracker, t: int, n: int, X, Y, mu, archive, cal, emu, rho, pc: PassConfig, kw, seg_of_batch):
    """Continued recall (R2) for a follower head, after its leader has done batch t.

    For n > m the current window is the last m batches t-m+1..t; entrance a (window a..a+m-1 inside
    one completed segment) is aligned with it and its checkpoint is a+m-1.  Q_t and q_t are formed as
    in the search phase.  A new match (rule ``spawn``) starts one more recalled expert, pooled from
    Q_t exactly as in the search phase and stepped on B_t.  It enters the mixture with the fixed-share
    weight alpha / E; when k_e recalled experts are already there, the one with the lowest weight is
    dropped first.  Existing experts are only stepped, never re-initialised."""
    sp, L = h.spec, h.leader
    for ex in h.extra:
        with h.rng:
            ex["learner"].step(X, Y, emu, rho, pc.sigma_eps)
    if n <= sp.m:
        return
    m = sp.m
    ents = tr.entrances(m, tr.tau, 0, m)
    if not ents.size:
        return
    Ra = np.arange(m)
    ia = (ents[:, None] + Ra[None, :]).reshape(-1)
    ic = np.repeat((t - m + 1 + Ra)[None, :], len(ents), 0).reshape(-1)
    d = mu[ia] - mu[ic]
    D2 = ((d * d) @ GRID_H).reshape(len(ents), m).mean(1)
    inQ = D2 <= sp.eps ** 2
    seg = tr.st.segments[seg_of_batch[t]]
    cur_reg = int(tr.reg_of_batch[t])
    row = dict(head=sp.name, event="r2", t=t, tau=tr.tau, n=n, n_ent=int(len(ents)), Qsize=int(inQ.sum()), qmax=float("nan"),
               corr_label_w=float("nan"), top1_reg_ok=float("nan"), spawned=0, dropped=-1, rep_true=float("nan"),
               n_rec=int(L.learner is not None and not h.rec0_dropped) + len(h.extra),
               reg=cur_reg, pred_type=seg["pred_type"], seg_true_start=int(seg["tau"]), revisit=int(seg["revisit"]))
    if not inQ.any():
        h.retrieval_rows.append(row)
        return
    sq = -sp.beta * m * D2[inQ]
    sq = sq - sq.max()
    q = np.exp(sq); q /= q.sum()
    order = np.argsort(-q)[: sp.max_ent]
    keep = order[q[order] >= sp.q_floor]
    if keep.size == 0:
        keep = order[:1]
    ents_sel = ents[inQ][keep]
    qsel = q[keep] / q[keep].sum()
    ent_reg = tr.reg_of_batch[ents[inQ]]
    use0 = L.learner is not None and not h.rec0_dropped
    seg_true = [tr.true_label(*tr.completed[i]) for i in tr.seg_index_of(ents_sel)]
    true_lab = _top_label(seg_true, qsel)
    # is the current true regime already carried by a live recalled expert (diagnostic only)
    live_true = [ex["true_label"] for ex in h.extra]
    if use0 and L.last_q is not None and len(L.last_q[0]):
        live_true.append(_top_label([tr.true_label(*tr.completed[i]) for i in tr.seg_index_of(L.last_q[0])], L.last_q[1]))
    row.update(qmax=float(qsel.max()), corr_label_w=float(q[ent_reg == cur_reg].sum()),
               top1_reg_ok=float(int(tr.reg_of_batch[ents_sel[0]]) == cur_reg), rep_true=float(cur_reg in live_true))
    if sp.spawn == "each":
        lab, new = None, True
    elif sp.spawn == "label":
        lab = L._label_from_q(tr, ents_sel, qsel)
        live = [ex["label"] for ex in h.extra]
        if use0 and L.cur_label is not None:
            live.append(L.cur_label)
        new = lab not in live
    elif sp.spawn == "oracle":
        lab = true_lab
        new = lab not in live_true
    else:
        raise ValueError(sp.spawn)
    if new and sp.k_e > 0:
        cks = [archive[int(a) + m - 1] for a in ents_sel]
        with h.rng:
            lr = RecalledLearner.from_checkpoints(cks, [int(a) for a in ents_sel], qsel.tolist(), pc.num_particles, cal.cfg.pf, emu, kw)
            lr.step(X, Y, emu, rho, pc.sigma_eps)
        if h.pi_all is None:
            h.pi_all = np.array(h.pi, float).copy() if use0 else np.array([1.0])
        if int(use0) + len(h.extra) >= sp.k_e:
            j = 1 + int(np.argmin(h.pi_all[1:]))            # recalled expert with the lowest weight
            if use0 and j == 1:
                h.rec0_dropped = True
                row["dropped"] = 0
            else:
                k = j - 1 - int(use0)
                row["dropped"] = k + 1
                del h.extra[k]
            h.pi_all = np.delete(h.pi_all, j)
            h.pi_all = h.pi_all / h.pi_all.sum()
        w0 = sp.alpha / (len(h.pi_all) + 1)
        h.pi_all = np.append((1.0 - w0) * h.pi_all, w0)
        h.extra.append(dict(learner=lr, label=lab, true_label=true_lab, born=t))
        row["spawned"] = 1
    h.retrieval_rows.append(row)
