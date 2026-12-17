"""Fused theta with a particle representation (opt-in, ``HeadSpec.tf_rep = "particle"``; side experiment).

The same estimator as calib/recall/theta_fuse.py (``ThetaFuser``, the method) with every density on the grid replaced
by a set of M weighted particles (M = ``HeadSpec.tf_M``, 0 = the learner's particle count, 1024):

* batch likelihood  L_t(theta) = exp(-SSE_t(theta) / (2 s_t^2)),  SSE_t(theta) = sum_i (y_i - y_sim(x_i, theta))^2,
      s_t^2 = max(sigma_eps^2, min_g SSE_t(g) / N_t),
  the minimum over the same 1201-point grid on [0, 3] as ThetaFuser: s_t^2 is a property of the batch (the same
  number in both versions); L_t itself is evaluated at the particles.  With ``gate`` a batch whose inputs do not reach
  all four quarters of [0, 1] has L_t = 1 (as ThetaFuser).
* transition T: with probability 1 - h a Gaussian step with sd q truncated to [lo, hi] (the grid kernel K is a
  Gaussian renormalised over the grid), with probability h a fresh draw from U[lo, hi] (the grid's flat part):
      T(theta, theta') = (1 - h) phi((theta' - theta) / q) / (q Z(theta)) + h / (hi - lo),
      Z(theta) = Phi((hi - theta) / q) - Phi((lo - theta) / q),      theta, theta' in [lo, hi].
  ``move`` draws from it (inverse CDF of the truncated Gaussian), ``trans_pdf`` evaluates it.
* filter (bootstrap particle filter with systematic resampling at every batch): the first batch of a run reweights
  the starting particles without a move (as ``ThetaFuser._filter``); every later batch resamples, moves by T and
  reweights by L_t.  E[theta | batches] = sum_i w_i theta_i with the weights before the resampling.
* history (``close_segment``): bootstrap filter over the segment from M stratified draws of U[lo, hi] (the grid's flat
  prior), then the marginal smoother of forward filtering / backward smoothing (FFBSm), which reweights the filter
  particles of every batch b with the closed-form density of T:
      w_i^{b|e} = w_i^b sum_j w_j^{b+1|e} T(theta_i^b, theta_j^{b+1}) / sum_k w_k^b T(theta_k^b, theta_j^{b+1})
  (O(M^2) per batch).  The weighted set (theta^b, w^{b|e}) is the particle version of ThetaFuser.smo[b].
* search step (``prior_sample`` + ``filter_from``): prior = (1 - w_flat) sum_a q_a s_a + w_flat U[lo, hi] (flat
  control: U alone); M particles by one systematic draw over the mixture (stratified over its components and within
  each component; the U part through its quantile function), then the filter over the batches tau..t.

Head side (``search_build``, ``step_update``, ``forecast_move``; driver.head_step calls them for a head with
tf_rep = "particle", in the places where a grid head samples its grid posterior):
  search step with a match: prior sample, filter over tau..t, E[theta | batches up to t] from the weights, systematic
      resampling to M equally weighted particles, the recalled learner built from them with the discrepancy borrowed
      as for the grid head (``RecalledLearner.from_fused``: entrance labels independent of theta, the discrepancy mean
      of the checkpoint particle with the nearest theta); the learner step then adds B_t to every particle's
      discrepancy at its theta;
  every later batch: the learner's particles (a sample of the forecast distribution q_{t|t-1}) are reweighted by L_t,
      resampled (systematic); each particle's discrepancy (entrance label and its column of the per-entrance
      means) follows it (PooledDelta.resample), and the learner step adds B_t to it at the resampled theta;
  forecast (tf_fc = "pred"): after the step every particle is moved by T and keeps its discrepancy, also when it
      jumps (the grid head's rank assignment instead hands each new draw the discrepancy of the particle of the same
      rank); the forecast of the next batch uses the moved particles, theta_filt (``theta_post_mean``) is the
      weighted mean before the resampling.
No rank swap: the particles carry their discrepancy themselves.

Random numbers: numpy generators of their own, seeded from (pass seed, tag, stream, settings, replicate ``tf_pseed``)
for a fuser and from (head seed, tag, stream, tf_pseed) for a head (driver; stream = ``stream_id``, so the streams of
one seed get different draws); the entrance labels of the borrowed discrepancy use the head's torch stream as for the
grid head (seeded by pass seed and head position, the repository's rule).  No other stream is touched.

Version "v4.2 screen" (opt-in, ``ParticleThetaFuser(kappa=...)``; default None = the gate argument decides, as above):
tempered coverage gate.  Batch t enters theta with the tempered likelihood
    L_t(theta)^alpha_t,   alpha_t = c_t ** kappa,   c_t = (number of quarters of [0, 1] its inputs reach) / 4,
c_t in {0.25, 0.5, 0.75, 1} (the gate's rule, ``quarters``), so a batch that reaches all four quarters always has
alpha_t = 1; kappa = 0 gives alpha_t = 1 for every batch (gate off), kappa = inf gives alpha_t = 0 for every batch that
misses a quarter (the binary gate).  alpha_t depends on the batch's inputs only.  kappa = "given": alpha_t comes with the
batch (``add_batch(x, y, alpha)``; the screen's alpha-oracle).  Storage: a batch with alpha_t = 0 is stored as None,
exactly as a gated batch (log L_t = 0); every other batch as (x, y, s_t^2) as without the gate, with alpha_t in
``self.alpha`` when 0 < alpha_t < 1; ``loglik`` returns alpha_t log L_t.  Every place where a batch's theta likelihood
enters reads ``loglik``: the forward filter of ``close_segment`` and hence its FFBSm smoother (which reweights the
filter particles through the transition only), ``filter_from``, and on the head side ``search_build`` / ``step_update``;
the move (transition T) reads no likelihood.  So kappa = 0 reproduces gate=False and kappa = inf reproduces gate=True
bit for bit (same data, histories, smoothed laws and filters).  The driver did not expose kappa before v4.2 full (below).

Version "v4.2 full" (opt-in, ``HeadSpec.tf_kappa``; default None = the fuser keyed and built as above): the gate set
per head.  A particle fused head with tf_kappa = K reads its own fuser, ParticleThetaFuser(kappa=K, gate=False), keyed
(q, h, M, tf_pseed, K) (``fuser_key``; the key without K for every other head), with the seed of the fuser without K
(the driver leaves K out of the seed), so the fusers of one pass that differ only in K draw the same random numbers
(close_segment draws M + (e - s)(1 + 3 M) uniforms for a segment s..e whatever the weights).  Everything the head
computes from the likelihood (its history prior, the search-step filter, the reweighting after the search) is then the
tempered one; its random streams (pf_rng and torch, seeded by its position) are those of a head without K on the same
position.  The grid fuser of the pass (diagnostics only: pfdiag mean_g, sd_g, w1) holds the pass's gate; a head or
history row is compared with it only when its K gives the same likelihood (``grid_matches``: K = 0 without the gate,
K = inf with it), else those columns are empty; history rows of a fuser with K carry it in the column kappa.

Version "v4.4 screen" (opt-in, ``ParticleThetaFuser(s2_mode=...)``; default "floor" = the arithmetic above, bit for bit;
only the fast screen passes another value, the driver never does): the likelihood scale s_t^2 of a stored batch is
    floor       max(sigma_eps^2, min_g SSE_t(g) / N_t)
    nofloor     max(min_g SSE_t(g) / N_t, S2_GUARD)
    nofloor-df  max(min_g SSE_t(g) / (N_t - 1), S2_GUARD)        (a batch of one point is refused)
with S2_GUARD = 1e-10 a numerical guard against division by zero only (``s2_guard_hits`` counts the batches where it
binds).  Without the floor a batch of few points can get a scale below the noise variance and an over-sharp likelihood
(min SSE / N is biased low: the minimum over theta, N points); the screen reports the distribution of s_t^2 / noise
variance by batch size.  ``batch_scale(x, y)`` returns the number add_batch stores (any mode).
"""
from __future__ import annotations

import math
import time
import zlib
from typing import Dict, Optional, Sequence, Tuple

import numpy as np
import torch
from scipy.special import ndtr, ndtri

TAG = 0x5046            # seed component of the random streams of this module
SQRT2PI = math.sqrt(2.0 * math.pi)
S2_MODES = ("floor", "nofloor", "nofloor-df")     # v4.4: ParticleThetaFuser(s2_mode); "floor" is the default
S2_GUARD = 1e-10        # v4.4: lower bound of s_t^2 without the floor (only against division by zero; counted)


def norm_w(lw: np.ndarray) -> np.ndarray:
    """Normalised weights from log weights; all -inf (every particle impossible) gives equal weights instead of nan
    (finite inputs: the same arithmetic as before)."""
    m = lw.max()
    if m == -np.inf:
        return np.full(len(lw), 1.0 / len(lw))
    w = np.exp(lw - m)
    return w / w.sum()


_U_MAX = np.nextafter(1.0, 0.0)     # largest float below 1: a systematic position never reaches 1 by rounding


def ess(w: np.ndarray) -> float:
    return float(1.0 / np.dot(w, w))


def systematic(w: np.ndarray, M: int, u0: float) -> np.ndarray:
    """M systematic draws (indices) from the weights w with offset u0 in [0, 1); an index with zero weight is never
    drawn (side="right")."""
    c = np.cumsum(w)
    c = c / c[-1]
    u = np.minimum((u0 + np.arange(M)) / M, _U_MAX)    # (u0 + M - 1) / M can round to 1 when u0 is close to 1
    return np.minimum(np.searchsorted(c, u, side="right"), len(w) - 1)


def quarters(x) -> int:
    """Number of quarters of [0, 1] that the inputs x reach: the rule of the gate (add_batch) and of the v4.2 tempering."""
    return int(len(np.unique(np.clip(np.floor(4.0 * np.asarray(x, float).reshape(-1)).astype(int), 0, 3))))


def parse_kappa(kappa):
    """v4.2: the tempering exponent of ParticleThetaFuser: None (off), a number >= 0 or inf (also the strings "inf",
    "0.5", ...), or "given" (alpha_t supplied with every batch).  Anything else is refused."""
    if kappa is None or (isinstance(kappa, str) and kappa.strip().lower() == "given"):
        return None if kappa is None else "given"
    if isinstance(kappa, (bool, np.bool_)):
        raise ValueError(f"kappa={kappa!r}: a number >= 0, inf or 'given'")
    try:
        k = float(kappa)
    except (TypeError, ValueError):
        raise ValueError(f"kappa={kappa!r}: a number >= 0, inf or 'given'") from None
    if math.isnan(k) or k < 0.0:
        raise ValueError(f"kappa={kappa!r}: a number >= 0, inf or 'given'")
    return k


def coverage_alpha(x, kappa: float) -> float:
    """v4.2: alpha_t = c_t ** kappa with c_t = quarters(x) / 4; 1 for a batch that reaches all four quarters (any kappa),
    0 for every other batch when kappa = inf, 1 for every batch when kappa = 0."""
    c = quarters(x) / 4.0
    if c >= 1.0:
        return 1.0
    return float(c ** float(kappa))


def moments(th: np.ndarray, w: np.ndarray) -> Tuple[float, float]:
    m = float(w @ th)
    return m, float(math.sqrt(max(float(w @ (th - m) ** 2), 0.0)))


def w1(xa: np.ndarray, wa: np.ndarray, xb: np.ndarray, wb: np.ndarray) -> float:
    """Wasserstein-1 distance between the discrete measures sum_i wa_i delta(xa_i) and sum_j wb_j delta(xb_j) (both
    normalised): the integral of |F_a - F_b|."""
    x = np.concatenate([xa, xb])
    d = np.concatenate([wa / wa.sum(), -wb / wb.sum()])
    o = np.argsort(x, kind="stable")
    c = np.cumsum(d[o])
    return float(np.sum(np.abs(c[:-1]) * np.diff(x[o])))


class ParticleThetaFuser:
    """Particle version of ThetaFuser (same arguments, plus the particle count M and the seed of its own stream).

    kappa (opt-in, v4.2; None = off, the gate argument decides as before): tempered coverage gate, alpha_t = c_t ** kappa
    (module text); a number >= 0, inf ("inf") or "given" (alpha_t passed to add_batch).  Needs gate=False: kappa = inf
    is the binary gate."""

    def __init__(self, sigma_eps: float, q: float = 0.02, gate: bool = False, hazard: float = 0.1, M: int = 1024,
                 seed: Sequence[int] = (0,), lo: float = 0.0, hi: float = 3.0, G: int = 1201, kappa=None,
                 s2_mode: str = "floor"):
        self.h = float(hazard)
        self.q = float(q)
        self.s2 = float(sigma_eps) ** 2
        self.gate = bool(gate)
        self.lo, self.hi = float(lo), float(hi)
        self.M = int(M)
        self.grid = np.linspace(lo, hi, G)          # only for s_t^2, the same grid as ThetaFuser
        self.rng = np.random.default_rng([int(v) for v in seed])
        self.data: list = []                        # per batch: (x, y, s_t^2), or None for a gated batch (L_t = 1)
        self.smo: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}    # batch -> (particles, smoothed weights)
        self.seconds = 0.0                          # time spent in add_batch and close_segment
        # v4.2 (opt-in): tempered coverage gate; None = off (nothing below reads it, the earlier arithmetic exactly)
        self.kappa = parse_kappa(kappa)
        if self.kappa is not None and self.gate:
            raise ValueError("kappa replaces the binary gate (kappa = inf is the gate): use gate=False with kappa")
        self.alpha: Dict[int, float] = {}           # v4.2: batch -> alpha_t of the batches with 0 < alpha_t < 1
        self.alphas: list = []                      # v4.2: alpha_t of every batch (tempered fusers only)
        # v4.4 (opt-in): likelihood scale s_t^2; "floor" (default) = the arithmetic above, nothing below reads the rest
        if s2_mode not in S2_MODES:
            raise ValueError(f"s2_mode={s2_mode!r}: one of {', '.join(S2_MODES)}")
        self.s2_mode = s2_mode
        self.s2_guard_hits = 0                      # v4.4: batches whose s_t^2 was raised to S2_GUARD

    # ------------------------------------------------------------------ model
    def add_batch(self, x, y, alpha=None) -> None:
        """Stores batch t = len(data).  alpha (v4.2, a tempered fuser only): its alpha_t in [0, 1] instead of
        c_t ** kappa (required with kappa = "given")."""
        s0 = time.time()
        x = np.asarray(x, float).reshape(-1)
        y = np.asarray(y, float).reshape(-1)
        if self.kappa is not None:                  # v4.2 (opt-in): tempered coverage gate
            self._add_tempered(x, y, alpha)
        elif alpha is not None:
            raise ValueError("add_batch(alpha=...) needs a tempered fuser (kappa)")
        elif self.gate and len(np.unique(np.clip(np.floor(4.0 * x).astype(int), 0, 3))) < 4:
            self.data.append(None)
        elif self.s2_mode != "floor":               # v4.4 (opt-in): s_t^2 without the floor
            self.data.append((x, y, self.batch_scale(x, y, count=True)))
        else:
            ys = np.sin(5.0 * self.grid[:, None] * x[None, :]) + 5.0 * x[None, :]
            sse = ((y[None, :] - ys) ** 2).sum(1)
            self.data.append((x, y, max(self.s2, float(sse.min()) / len(x))))
        self.seconds += time.time() - s0

    def batch_scale(self, x, y, count: bool = False) -> float:
        """v4.4: the likelihood scale s_t^2 of a batch under self.s2_mode (the number add_batch stores):
            floor       max(sigma_eps^2, min_g SSE_t(g) / N_t)         (the default, as always)
            nofloor     max(min_g SSE_t(g) / N_t, S2_GUARD)
            nofloor-df  max(min_g SSE_t(g) / (N_t - 1), S2_GUARD)       (N_t >= 2 required)
        min over the 1201-point grid on [0, 3]; S2_GUARD only keeps 1 / s_t^2 finite (count: add the batch to
        s2_guard_hits when the guard binds)."""
        x = np.asarray(x, float).reshape(-1)
        y = np.asarray(y, float).reshape(-1)
        ys = np.sin(5.0 * self.grid[:, None] * x[None, :]) + 5.0 * x[None, :]
        smin = float((((y[None, :] - ys) ** 2).sum(1)).min())
        if self.s2_mode == "floor":
            return max(self.s2, smin / len(x))
        if self.s2_mode == "nofloor-df":
            if len(x) < 2:
                raise ValueError("s2_mode='nofloor-df' needs batches of at least 2 points (N - 1 degrees of freedom)")
            v = smin / (len(x) - 1)
        else:
            v = smin / len(x)
        if v < S2_GUARD:
            if count:
                self.s2_guard_hits += 1
            return S2_GUARD
        return v

    def _add_tempered(self, x: np.ndarray, y: np.ndarray, alpha) -> None:
        """v4.2: alpha_t = 0 -> None (the gated batch exactly); else (x, y, s_t^2) as without the gate, alpha_t in
        self.alpha when it is not 1."""
        if alpha is None:
            if self.kappa == "given":
                raise ValueError("kappa='given': add_batch needs alpha")
            a = coverage_alpha(x, self.kappa)
        else:
            a = float(alpha)
            if not 0.0 <= a <= 1.0:                 # also refuses nan
                raise ValueError(f"alpha={alpha!r}: a number in [0, 1]")
        t = len(self.data)
        self.alphas.append(a)
        if a == 0.0:
            self.data.append(None)
            return
        if self.s2_mode != "floor":                 # v4.4 (opt-in): s_t^2 without the floor
            self.data.append((x, y, self.batch_scale(x, y, count=True)))
        else:
            ys = np.sin(5.0 * self.grid[:, None] * x[None, :]) + 5.0 * x[None, :]      # the arithmetic of the ungated branch
            sse = ((y[None, :] - ys) ** 2).sum(1)
            self.data.append((x, y, max(self.s2, float(sse.min()) / len(x))))
        if a != 1.0:
            self.alpha[t] = a

    def alpha_of(self, t: int) -> float:
        """Weight of batch t's log likelihood in theta: 0 for a gated batch (data None), alpha_t for a tempered one, else 1."""
        return 0.0 if self.data[t] is None else float(self.alpha.get(t, 1.0))

    def loglik(self, t: int, th: np.ndarray) -> np.ndarray:
        """log L_t at the particles th (0 for a gated batch; alpha_t log L_t for a tempered batch, v4.2)."""
        d = self.data[t]
        if d is None:
            return np.zeros(len(th))
        x, y, s2 = d
        r = y[None, :] - (np.sin(5.0 * th[:, None] * x[None, :]) + 5.0 * x[None, :])
        if t in self.alpha:                         # v4.2 tempered batch (empty unless kappa is set)
            return self.alpha[t] * (-0.5 * (r * r).sum(1) / s2)
        return -0.5 * (r * r).sum(1) / s2

    def move(self, th: np.ndarray, rng: np.random.Generator) -> Tuple[np.ndarray, np.ndarray]:
        """One draw from T(theta_i, .) for every particle; returns (new particles, uniform-jump flags).  Draws 3 M
        uniforms whatever the outcome, so the stream advances by the same amount every time."""
        M = len(th)
        u = rng.random(M)
        jump = rng.random(M) < self.h
        v = rng.random(M)
        a = ndtr((self.lo - th) / self.q)
        b = ndtr((self.hi - th) / self.q)
        new = np.clip(th + self.q * ndtri(a + u * (b - a)), self.lo, self.hi)
        return np.where(jump, self.lo + (self.hi - self.lo) * v, new), jump

    def trans_pdf(self, th_from: np.ndarray, th_to: np.ndarray) -> np.ndarray:
        """T(th_from[i], th_to[j]) as a matrix [len(th_from), len(th_to)] (both inside [lo, hi])."""
        q = self.q
        Z = ndtr((self.hi - th_from) / q) - ndtr((self.lo - th_from) / q)
        d = (th_to[None, :] - th_from[:, None]) / q
        g = np.exp(-0.5 * d * d)
        g *= ((1.0 - self.h) / (q * SQRT2PI) / Z)[:, None]
        g += self.h / (self.hi - self.lo)
        return g

    # ------------------------------------------------------------------ history
    def close_segment(self, s: int, e: int) -> None:
        """Filter over the batches s..e from M stratified draws of U[lo, hi], then the FFBSm reweighting; stores the
        smoothed marginal of every batch in self.smo."""
        s0 = time.time()
        rng, M = self.rng, self.M
        th = self.lo + (self.hi - self.lo) * (np.arange(M) + rng.random(M)) / M
        F = [(th, norm_w(self.loglik(s, th)))]
        for b in range(s + 1, e + 1):
            th_p, w_p = F[-1]
            th, _ = self.move(th_p[systematic(w_p, M, rng.random())], rng)
            F.append((th, norm_w(self.loglik(b, th))))
        ws = F[-1][1]
        self.smo[e] = (F[-1][0], ws)
        for b in range(e - 1, s - 1, -1):
            th_b, w_b = F[b - s]
            Tm = self.trans_pdf(th_b, F[b + 1 - s][0])
            den = w_b @ Tm                          # predictive density of b + 1 at its particles (>= h / (hi - lo))
            ws = w_b * (Tm @ (ws / den))
            ws = ws / ws.sum()
            self.smo[b] = (th_b, ws)
        self.seconds += time.time() - s0

    # ------------------------------------------------------------------ current segment
    def prior_sample(self, ents: Sequence[int], qs: Sequence[float], w_flat: float, flat_only: bool, M: int,
                     rng: np.random.Generator) -> Tuple[np.ndarray, np.ndarray]:
        """M particles from (1 - w_flat) sum_a q_a s_a + w_flat U[lo, hi] (flat_only: U alone) by one systematic draw
        over the mixture; returns (particles, component index of each: position in ents, len(ents) = U)."""
        comps = [] if flat_only else [((1.0 - float(w_flat)) * float(qa), k, self.smo[int(a)]) for k, (a, qa) in enumerate(zip(ents, qs))]
        comps.append((1.0 if flat_only else float(w_flat), len(ents), None))
        comps = [c for c in comps if c[0] > 0.0]            # a component with weight 0 gets no particle
        cw = np.cumsum([c[0] for c in comps])
        cw = cw / cw[-1]
        u = (rng.random() + np.arange(M)) / M
        out = np.empty(M)
        src = np.full(M, -1)
        lo_c = 0.0
        for j, ((_, k, sm), hi_c) in enumerate(zip(comps, cw)):
            sel = (u >= lo_c) & (u < hi_c) if j < len(comps) - 1 else (u >= lo_c)     # the last one takes the rest
            if sel.any():
                v = (u[sel] - lo_c) / (hi_c - lo_c)        # systematic positions inside the component, in [0, 1)
                if sm is None:
                    out[sel] = self.lo + (self.hi - self.lo) * v
                else:
                    out[sel] = sm[0][systematic_pos(sm[1], v)]
                src[sel] = k
            lo_c = hi_c
        return out, src

    def filter_from(self, th0: np.ndarray, tau: int, t: int, rng: np.random.Generator) -> Tuple[np.ndarray, np.ndarray, dict]:
        """Filter over the batches tau..t from the equally weighted particles th0 (no move before batch tau).  Returns
        the particles and normalised weights after batch t (before any resampling) and diagnostics."""
        th = th0
        w = norm_w(self.loglik(tau, th))
        e_min, jf = ess(w), []
        for s in range(tau + 1, t + 1):
            th, jump = self.move(th[systematic(w, len(th), rng.random())], rng)
            w = norm_w(self.loglik(s, th))
            e_min = min(e_min, ess(w))
            jf.append(float(jump.mean()))
        return th, w, dict(ess_min=e_min, jump_frac_mean=float(np.mean(jf)) if jf else float("nan"))


def systematic_pos(w: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Indices of the atoms of the normalised weights w at the positions v in [0, 1) (inverse CDF, side="right": an atom
    with zero weight is never drawn)."""
    c = np.cumsum(w)
    c = c / c[-1]
    return np.minimum(np.searchsorted(c, np.minimum(v, _U_MAX), side="right"), len(w) - 1)


# ---------------------------------------------------------------------- head side (called from driver.head_step)
def stream_id(st, pc) -> int:
    """Deterministic 32-bit number of a stream of a pass (stream configuration and seed, local learner, tau source):
    enters the seeds of the particle draws, so that the streams of one seed do not share them."""
    s = repr((getattr(st, "cfg", None), int(getattr(st, "seed", -1)), pc.local_method, pc.tau_source))
    # opt-in additions (absent on every earlier stream, whose number is then unchanged): the controlled recurrence
    # rate (MRConfig.recur is not in the configuration's text) and the stream's own extra key (Stream attribute
    # sid_extra, set by the runner when a job asks for it, e.g. the settings a yx stream's configuration omits)
    r = getattr(getattr(st, "cfg", None), "recur", None)
    if r is not None:
        s += f"|recur={float(r)!r}"
    extra = getattr(st, "sid_extra", None)
    if extra:
        s += "|" + str(extra)
    return zlib.crc32(s.encode())


def fuser_key(sp, num_particles: int) -> tuple:
    key = (sp.tf_q, sp.tf_h, int(num_particles if sp.tf_M <= 0 else sp.tf_M), int(sp.tf_pseed))
    kap = getattr(sp, "tf_kappa", None)
    return key if kap is None else key + (float(kap),)      # v4.2 full (opt-in): one fuser per tempering exponent


def grid_matches(kappa, tr) -> bool:
    """v4.2 full: whether the pass's grid fuser of the same (q, h) (gated when the pass is, tr.gate) has the likelihood of
    a particle fuser with tempering exponent kappa: always for kappa None (the fuser follows the pass's gate), for 0 in
    a pass without the gate and inf in a pass with it, never otherwise (no grid counterpart: no grid diagnostics)."""
    if kappa is None:
        return True
    g = getattr(tr, "gate", None)
    if g is None:
        return False
    k = float(kappa)
    return (k == 0.0 and not g) or (math.isinf(k) and bool(g))


def kappa_tag(kappa) -> str:
    """v4.2 full: the exact text of a tempering exponent in head names and table labels: "k" + the %g form when it
    reads back as the same number (k0, k2, k4, k0.5), else repr (k1.000001); kinf for inf."""
    k = float(kappa)
    if math.isinf(k):
        return "kinf"
    s = f"{k:g}"
    return "k" + (s if float(s) == k else repr(k))


def _diag(h, tr, t: int, kind: str, th: np.ndarray, w: np.ndarray, pg: Optional[np.ndarray], **kw) -> None:
    """One row of the per-batch diagnostics of a particle head: ESS of the weights before the resampling, the grid
    posterior of the same batches and decisions (pg, when a grid fuser with the same (q, h) is in the pass) against the
    particle posterior: means, standard deviations and the W1 distance."""
    s0 = time.time()
    m, sd = moments(th, w)
    row = dict(head=h.spec.name, kind=kind, t=t, tau=tr.tau, n=t - tr.tau + 1, ess=ess(w), mean_p=m, sd_p=sd,
               theta_star=float(tr.th_star[t]), **kw)
    if pg is not None:
        fu = tr.fusers[(h.spec.tf_q, h.spec.tf_h)]
        mg, sg = moments(fu.grid, pg)
        row.update(mean_g=mg, sd_g=sg, w1=w1(th, w, fu.grid, pg))
    tr.pfdiag.append(row)
    tr.pf_seconds[h.spec.name]["diag"] += time.time() - s0


def window_end_batches(tr, ents, n: int) -> Tuple[np.ndarray, int]:
    """v4o window-end prior: the historical batch aligned with the current batch t = tau + n - 1 for every entrance a,
    a + n - 1, or the last batch of a's segment when a + n - 1 runs past it (returns the batches and the number of such
    clipped entrances; 0 under the entrance rule of Tracker.entrances, a + max(m, n) - 1 <= segment end, n <= m)."""
    a = np.asarray(ents, int)
    starts = np.array([s for s, _ in tr.completed])
    ends = np.array([e for _, e in tr.completed])
    e_of = ends[np.searchsorted(starts, a, side="right") - 1]
    b = a + int(n) - 1
    return np.minimum(b, e_of), int((b > e_of).sum())


def search_build(h, tr, t: int, cks, ents, qs, cal, emu, kw, pc, dsel=None, **fresh) -> None:
    """Search step with a match (inside the head's torch stream, which the borrowed discrepancy uses): the particle
    posterior after the batches tau..t, resampled to M equally weighted particles, and the recalled learner built from
    them; sets h.learner, h.tf_p and the retrieval row's tf_err.  fresh (opt-in, HeadSpec.tf_delta = "fresh"): the
    arguments delta, local_ck, seg of RecalledLearner.from_fused (no discrepancy borrowed); empty = the method.

    Opt-in (v4o; calib/recall/oracle.py): dsel = (entrances, weights) of the borrowed discrepancy when they differ from
    those of the theta prior (ents, qs; cks = the checkpoints of dsel's entrances); None = the same (the method).
    HeadSpec.tf_prior = "end" (window-end prior control): the prior mixes the smoothed laws at the batches aligned with
    t (window_end_batches) instead of tau, absorbs only batch t (no move) and skips the draws the filter over tau..t
    makes (common random numbers: every later draw of the head is the reference's)."""
    from .learner import RecalledLearner
    sp = h.spec
    pfu = tr.pfusers[fuser_key(sp, pc.num_particles)]
    M, rng = pfu.M, h.pf_rng
    flat = sp.th_fuse == "flat"
    wend = getattr(sp, "tf_prior", "start") == "end"
    if wend:
        n = t - tr.tau + 1
        pe, nclip = window_end_batches(tr, ents, n)
        th0, src = pfu.prior_sample(pe, qs, sp.tf_wflat, flat, M, rng)
        if n > 1:
            rng.random((n - 1) * (1 + 3 * M))      # the draws of filter_from over tau + 1..t (systematic 1, move 3 M)
        th, w = th0, norm_w(pfu.loglik(t, th0))
        d = dict(ess_min=ess(w), jump_frac_mean=float("nan"))
        h.retrieval_rows[-1].update(wend_clip=nclip, wend_skip=n - 1)
    else:
        th0, src = pfu.prior_sample(ents, qs, sp.tf_wflat, flat, M, rng)
        th, w, d = pfu.filter_from(th0, tr.tau, t, rng)
    mean = float(w @ th)
    idx = systematic(w, M, rng.random())
    de, dq = (ents, qs) if dsel is None else dsel
    h.learner = RecalledLearner.from_fused(cks, [int(a) for a in de], [float(v) for v in dq],
                                           torch.tensor(th[idx], dtype=torch.float64), cal.cfg.pf, emu, kw, **fresh)
    pg = None
    if (sp.tf_q, sp.tf_h) in tr.fusers and grid_matches(getattr(sp, "tf_kappa", None), tr):
        s0 = time.time()
        fu = tr.fusers[(sp.tf_q, sp.tf_h)]
        if wend:
            from .theta_fuse import _norm
            prior = (1.0 - sp.tf_wflat) * sum(float(v) * fu.smo[int(b)] for b, v in zip(pe, qs)) + sp.tf_wflat * fu.flat
            pg = _norm(prior * fu.lik[t])
        else:
            pg = fu.posterior(tr.tau, t, ents, qs, flat_only=flat, w_flat=sp.tf_wflat)
        tr.pf_seconds[sp.name]["diag"] += time.time() - s0
    h.tf_p = dict(rep="particle", mean=mean, pg=pg, jump=None, th=th, w=w)    # th, w: the filtered posterior
    h.retrieval_rows[-1]["tf_err"] = float(abs(mean - tr.th_star[t]))
    _diag(h, tr, t, "search", th, w, pg, ess_min=d["ess_min"], prior_unique=int(np.unique(th0).size),
          prior_flat=float((src == len(ents)).mean()), jump_frac=d["jump_frac_mean"], jump_w=float("nan"),
          n_unique=int(np.unique(th[idx]).size))


def step_update(h, tr, t: int, pc) -> None:
    """After the search phase, before the learner step: reweight the learner's particles by L_t, keep the weighted mean
    as the filtered estimate, resample (systematic); every particle's discrepancy follows it; the step then only adds
    B_t to the discrepancy."""
    sp = h.spec
    pfu = tr.pfusers[fuser_key(sp, pc.num_particles)]
    L = h.learner
    ps = L.pf.particles
    th = ps.theta[:, 0].detach().to(torch.float64).numpy().copy()
    w = norm_w(ps.logw.detach().to(torch.float64).numpy() + pfu.loglik(t, th))
    mean = float(w @ th)
    pg = None
    prev = h.tf_p or {}
    if prev.get("pg") is not None:
        s0 = time.time()
        pg = tr.fusers[(sp.tf_q, sp.tf_h)].advance(prev["pg"], t)
        tr.pf_seconds[sp.name]["diag"] += time.time() - s0
    jump = prev.get("jump")
    _diag(h, tr, t, "step", th, w, pg, ess_min=float("nan"), prior_unique=-1, prior_flat=float("nan"),
          jump_frac=float(jump.mean()) if jump is not None else float("nan"),
          jump_w=float(w[jump].sum()) if jump is not None else float("nan"), n_unique=-1)
    idx = systematic(w, len(th), h.pf_rng.random())
    anc = torch.as_tensor(idx, dtype=torch.long)
    L.delta_state.resample(anc)
    ps.theta = ps.theta[anc].clone()
    ps.logw = torch.full_like(ps.logw, -math.log(len(th)))
    L.skip_pf_once = True
    h.tf_p = dict(rep="particle", mean=mean, pg=pg, jump=None, th=th, w=w)


def forecast_move(h, tr, pc) -> None:
    """After the learner step (tf_fc = "pred"): every particle moves by T and keeps its discrepancy; theta_post_mean =
    the filtered estimate of this batch (reported as theta_filt)."""
    sp = h.spec
    pfu = tr.pfusers[fuser_key(sp, pc.num_particles)]
    L = h.learner
    ps = L.pf.particles
    new, jump = pfu.move(ps.theta[:, 0].detach().to(torch.float64).numpy(), h.pf_rng)
    ps.theta = torch.tensor(new, dtype=ps.theta.dtype)[:, None]
    L.theta_post_mean = float(h.tf_p["mean"])
    L.th_dist = (h.tf_p["th"], h.tf_p["w"])     # the filtered posterior, for the opt-in theta interval
    h.tf_p["jump"] = jump


def smooth_diag(tr, key: tuple, s: int, e: int) -> None:
    """Rows of the history diagnostics: for every batch of the completed segment s..e, the particle smoothed marginal
    (ESS of its weights) against the grid one (ThetaFuser.smo) of the same (q, h)."""
    pfu = tr.pfusers[key]
    kap = key[4] if len(key) > 4 else None          # v4.2 full: the fuser's tempering exponent (None: the pass's gate)
    fu = tr.fusers.get((key[0], key[1])) if grid_matches(kap, tr) else None
    t0 = time.time()
    for b in range(s, e + 1):
        th, w = pfu.smo[b]
        m, sd = moments(th, w)
        row = dict(head="", kind="smooth", t=b, tau=s, n=b - s + 1, seg_end=e, pseed=key[3], ess=ess(w), mean_p=m, sd_p=sd,
                   theta_star=float(tr.th_star[b]))
        if kap is not None:
            row["kappa"] = kap
        if fu is not None and b in fu.smo:
            mg, sg = moments(fu.grid, fu.smo[b])
            row.update(mean_g=mg, sd_g=sg, w1=w1(th, w, fu.grid, fu.smo[b]))
        tr.pfdiag.append(row)
    tr.pf_seconds["_smooth_diag"]["diag"] += time.time() - t0
