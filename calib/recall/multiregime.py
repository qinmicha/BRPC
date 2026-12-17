"""MultiRegime environment: recurring regimes with a controllable transition structure.

Model family as in the BRPC paper: y_sim(x, theta) = sin(5 theta x) + 5x, theta in [0, 3],
eta(x; phi) = a1 x cos(a2 x) + a3 x, noise sd 0.2 (MRConfig.noise_sd, v4.4), x ~ U[0, 1].
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

L_FULL = 30
SIGMA = 0.2
XG = np.linspace(0.0, 1.0, 401)
THG = np.linspace(0.0, 3.0, 3001)
_YSIM_G = np.sin(5.0 * np.outer(THG, XG)) + 5.0 * XG[None, :]
GRID_J = 50
GRID = (np.arange(GRID_J) + 0.5) / GRID_J          # quantiles of U[0,1]
GRID_H = np.full(GRID_J, 1.0 / GRID_J)


def eta(x: np.ndarray, phi) -> np.ndarray:
    a1, a2, a3 = phi
    return a1 * x * np.cos(a2 * x) + a3 * x


def truth(x: np.ndarray, phi, th: float, lam: float = 1.0) -> np.ndarray:
    """Noiseless curve of a batch: eta(x; phi), or its lam-scaled discrepancy version (see MRConfig.lam)."""
    f = eta(x, phi)
    if lam == 1.0:
        return f
    ys = np.sin(5.0 * th * x) + 5.0 * x
    return ys + lam * (f - ys)


def theta_star(phi) -> float:
    f = eta(XG, phi)
    return float(THG[((_YSIM_G - f[None, :]) ** 2).mean(1).argmin()])


@dataclass
class MRConfig:
    K: int = 10
    rho_s: float = 0.25
    p_struct: float = 0.9
    n_segments: int = 80
    len_min: int = 8
    len_max: int = 20
    phase_mode: str = "reset"        # reset | random
    design: str = "H"                # H | S
    min_sep: float = 0.25            # min pairwise L2(F_X) distance between noiseless regime curves
    n_confusable: int = 2
    confusable_shift: float = 0.3    # a2 shift of the confusable partner
    batch_size: int = 20             # design S
    batch_sizes_H: tuple = (6, 10, 20, 40)
    # opt-in slow drift of every regime with global time (0 = off, the stream is then unchanged):
    # a2 of regime k at global batch index t is shifted by reflect(b0_k + sign_k * drift * t / 1000) - b0_k,
    # reflected into [drift_lo, drift_hi] (the range b0 is sampled from, confusable partners included)
    drift: float = 0.0
    drift_lo: float = 4.7
    drift_hi: float = 9.8
    # opt-in discrepancy strength (1 = off, the stream is then unchanged): the noiseless curve of every batch becomes
    #   f_lam(x) = y_sim(x, theta*) + lam * (eta(x; phi) - y_sim(x, theta*)),
    # with theta* the batch's own full-interval L2 projection.  lam = 0: the simulator is correct at theta*.
    # For 0 <= lam <= 1 theta* stays the L2 projection of f_lam.  Regime order, lengths, designs and noise
    # draws do not depend on lam.
    lam: float = 1.0
    # opt-in controlled recurrence (None = off, the stream is then unchanged).  recur = r: the regime sequence comes from
    # recurrence_plan instead of the transition structure: exactly R = round(r (n_segments - 1)) of the segments after
    # the first revisit a regime seen before (recurrence rate R / (n_segments - 1)), every other segment opens a regime
    # never seen before.  Segment lengths, phases, batch sizes, input windows, inputs and noise draws are those of the
    # stream with recur = None (same seed).  Not in repr: the text of the configuration seeds the random streams of the
    # particle heads (theta_fuse_pf.stream_id), which adds recur itself when it is set.
    recur: Optional[float] = field(default=None, repr=False)
    # ---- v4.1 stream options (opt-in; with the defaults every stream, and its particle stream number, is bit for bit the
    # earlier one; workdoc section "v4.1 stream options").  Not in repr (the configuration's text seeds the particle
    # heads' random streams): make_stream writes the options whose values change the stream into Stream.sid_extra,
    # which theta_fuse_pf.stream_id adds.
    #   partial_width = c  design "H" only: width of the input interval of a partial batch, which starts at a point
    #                      drawn uniformly from {0, 0.25, ..., 1 - c} (c one of 0.25, 0.5, 0.75, 1).  None: 0.5, starts
    #                      0, 0.25, 0.5 (design H; c = 0.5 is design H bit for bit).
    #   partial_share = p  design "H" only: share of the partial batches (a batch is full when U < 1 - p), p in [0, 1].
    #                      None: 1/2 (design H; p = 1/2 is design H bit for bit); p = 1: every batch partial.
    #   no_reuse = d       non-recurring, separated regimes: every segment opens a new regime whose mean curve (over the
    #                      phases, Stream.regime_dist) is at distance > d >= 0 from that of every earlier regime
    #                      (noreuse_plan; n_segments must be feasible, else RuntimeError).  None: off.  It does not rule
    #                      out retrieval matches: the search compares aligned windows of batch curves, which can be
    #                      closer than the regimes' mean curves; measure the realised match rate (window_match).
    #   b0_lo, b0_hi       range of the a2 start b0 ~ U[b0_lo, b0_hi] of a new regime (sample_regimes, recurrence_plan,
    #                      noreuse_plan); 5, 9.5 = the base design; 3.5, 11.5 = the wide-theta* variant.  Another range
    #                      together with drift != 0 is refused (the drift reflects a2 into [drift_lo, drift_hi], which
    #                      belongs to the base range).
    partial_width: Optional[float] = field(default=None, repr=False)
    partial_share: Optional[float] = field(default=None, repr=False)
    no_reuse: Optional[float] = field(default=None, repr=False)
    b0_lo: float = field(default=5.0, repr=False)
    b0_hi: float = field(default=9.5, repr=False)
    # ---- v4.4 stream options (opt-in; with the defaults every stream and its particle stream number are bit for bit the
    # earlier ones; workdoc section "v4.4 screen").  Not in repr; the options that change the stream go into
    # Stream.sid_extra (_v44_key), as the v4.1 options.
    #   partial_start = "uniform"   design "H" only: the start c of a partial window ~ U[0, 1 - width] instead of the
    #                               quarter grid {0, 0.25, ..., 1 - width}; None or "grid": the grid (as before).
    #   partial_width_range = [lo, hi]  design "H" only, 0 < lo <= hi <= 1: the width of every partial window ~
    #                               U[lo, hi], then its start ~ U[0, 1 - width] (excludes partial_width and
    #                               partial_start = "grid").
    #   a1_lo, a1_hi              range of the amplitude a1 ~ U[a1_lo, a1_hi] in every regime sampler (sample_regimes,
    #                               recurrence_plan, noreuse_plan, trend_plan, cycle_plan); equal values allowed (5, 5 =
    #                               the fixed amplitude of the BRPC paper); one draw per regime whatever the range.
    #   noise_sd                  sd of the data noise (default 0.2 = SIGMA); the noise draws z are the same at every
    #                               noise_sd (y = f + noise_sd z), so streams at different noise are paired.
    #   trend = "stairs" | "ramp" non-cyclic stream whose theta* never decreases (trend_plan): one a1 per stream,
    #                               every segment a regime of its own (never a revisit); stairs: a2 constant in a segment,
    #                               b0_lo + (b0_hi - b0_lo) k / (n_segments - 1) in segment k; ramp: a2 = b0_lo +
    #                               (b0_hi - b0_lo) t / (T - 1) at global batch t (no jump at segment boundaries).
    #   cycle = [P, R, G]         long / short-term recurrence (cycle_plan): G groups of P regimes (K = P G regimes from
    #                               sample_regimes); a block plays one group's regimes in order R times, the blocks go
    #                               through the groups in order, the super-cycle repeats until n_segments.
    partial_start: Optional[str] = field(default=None, repr=False)
    partial_width_range: Optional[tuple] = field(default=None, repr=False)
    a1_lo: float = field(default=1.5, repr=False)
    a1_hi: float = field(default=3.0, repr=False)
    noise_sd: float = field(default=0.2, repr=False)
    trend: Optional[str] = field(default=None, repr=False)
    cycle: Optional[tuple] = field(default=None, repr=False)


@dataclass
class Regime:
    a1: float
    b0: float
    b1: float
    a3: float = 5.0
    confusable_with: int = -1

    def phi(self, s: float):
        return (self.a1, self.b0 + (self.b1 - self.b0) * s / (L_FULL - 1), self.a3)


@dataclass
class Stream:
    cfg: MRConfig
    seed: int
    regimes: List[Regime]
    structured: np.ndarray            # bool [K]
    successor: np.ndarray             # int [K]
    segments: List[Dict]              # reg, s0, len, tau, pred_type, revisit
    batches: List[Dict]               # x, y, f, seg, reg, phase, phi, th, N, lo, hi
    regime_dist: np.ndarray           # [K, K] L2 distance between noiseless regime curves
    f_grid: np.ndarray = field(default=None)   # [T, J] noiseless curve on the grid
    # v4.1 (opt-in): the stream's own extra key of the particle stream number (theta_fuse_pf.stream_id; None = none, as
    # before), and facts of the generators (draws needed per regime), never read by a learner or head
    sid_extra: Optional[str] = None
    info: Dict = field(default_factory=dict)


def _mean_curve(r: Regime) -> np.ndarray:
    return np.mean([eta(GRID, r.phi(s)) for s in range(L_FULL)], axis=0)


def _l2(c1, c2) -> float:
    return float(np.sqrt(((c1 - c2) ** 2) @ GRID_H))


SAMPLE_TRIES = 200000      # sample_regimes: draws in all before it gives up


def sample_regimes(cfg: MRConfig, rng: np.random.Generator, stats: Optional[Dict] = None) -> List[Regime]:
    """K - n_confusable regimes at pairwise mean-curve distance >= min_sep (rejection: a draw is kept when it keeps the
    distance to all kept ones; at most SAMPLE_TRIES draws in all), then the confusable partners.  stats (opt-in, v4.1):
    a dict that receives the number of draws ("tries")."""
    n_base = cfg.K - cfg.n_confusable
    regs: List[Regime] = []
    curves = []
    tries = 0
    while len(regs) < n_base:
        tries += 1
        if tries > SAMPLE_TRIES:
            raise RuntimeError(f"could not sample separated regimes (min_sep={cfg.min_sep}: {len(regs)} of {n_base} placed "
                               f"in {SAMPLE_TRIES} draws); lower min_sep")
        b0 = rng.uniform(cfg.b0_lo, cfg.b0_hi)
        r = Regime(a1=rng.uniform(cfg.a1_lo, cfg.a1_hi), b0=b0, b1=b0 + rng.uniform(-1.0, 1.0))
        c = _mean_curve(r)
        if all(_l2(c, c2) >= cfg.min_sep for c2 in curves):
            regs.append(r)
            curves.append(c)
    if stats is not None:
        stats["tries"] = tries
    partners = rng.choice(n_base, size=cfg.n_confusable, replace=False)
    for p in partners:
        base = regs[int(p)]
        sh = cfg.confusable_shift * (1.0 if rng.random() < 0.5 else -1.0)
        new = Regime(a1=base.a1, b0=base.b0 + sh, b1=base.b1 + sh, confusable_with=int(p))
        base.confusable_with = len(regs)
        regs.append(new)
    return regs


def _reflect(v: float, lo: float, hi: float) -> float:
    L = hi - lo
    u = (v - lo) % (2.0 * L)
    return lo + (L - abs(u - L))


def drift_signs(seed: int, regs: List[Regime]) -> np.ndarray:
    """Drift direction (+1 / -1) per regime, from a random stream of its own; a confusable partner
    moves with its base regime, so the pair keeps its separation."""
    rng_m = np.random.default_rng([seed, 41])
    sign = np.where(rng_m.random(len(regs)) < 0.5, 1.0, -1.0)
    for i, r in enumerate(regs):
        if 0 <= r.confusable_with < i:
            sign[i] = sign[r.confusable_with]
    return sign


def drift_shift(cfg: MRConfig, reg: Regime, sign: float, t: int) -> float:
    """a2 shift of a regime at global batch index t (0 when cfg.drift == 0)."""
    if not cfg.drift:
        return 0.0
    return _reflect(reg.b0 + sign * cfg.drift * t / 1000.0, cfg.drift_lo, cfg.drift_hi) - reg.b0


NEW_SEP_FRAC = 0.5      # recurrence_plan: a new regime keeps >= NEW_SEP_FRAC * min_sep from every earlier regime (a priori)


def recurrence_plan(seed: int, cfg: MRConfig, n_seg: int):
    """Regimes and regime sequence of a stream with controlled recurrence (opt-in, MRConfig.recur = r).

    Recurrence rate := share of the segments after the first whose regime appeared in an earlier segment.  Exactly
    R = round(r (n_seg - 1)) segments recur; their positions are drawn uniformly without replacement from the segments
    3, ..., n_seg (index 2 onward: the second segment cannot revisit, the first regime is the one it follows).  A
    recurring segment takes a regime seen before, uniformly among those at mean-curve distance >= min_sep from the
    regime of the segment before it (any earlier regime other than that one if none is), so that consecutive segments
    differ as in the base design.  Every other segment opens a new regime, drawn from the base design's distribution
    (a1 ~ U[1.5, 3] = U[a1_lo, a1_hi] (v4.4), b0 ~ U[5, 9.5], b1 = b0 + U[-1, 1]) until its mean curve is at distance >= min_sep from the
    regime of the segment before it and >= NEW_SEP_FRAC * min_sep from every earlier regime.  The base rule (min_sep
    between all regimes) cannot be kept with up to 80 regimes: 38 mutually separated regimes (K = 40) could not be
    drawn in 200000 tries, and at 0.2 only about 50 of 80 in 300000; NEW_SEP_FRAC = 1/2 (0.125 with the default
    min_sep) was fixed a priori (80 regimes take a few hundred draws).  The driver reports the realised distance to
    the nearest earlier regime (PassConfig.seg_diag, column dmin_prev).  No confusable partners and no transition
    structure (pred_type "uniform").  Own random stream (seed, 53); returns (regimes, sequence).  The range of b0 is
    MRConfig.b0_lo / b0_hi (v4.1 option; default 5, 9.5)."""
    rng = np.random.default_rng([seed, 53])
    R = int(round(float(cfg.recur) * (n_seg - 1)))
    if not 0 <= R <= max(n_seg - 2, 0):
        raise ValueError(f"recur={cfg.recur}: {R} recurring segments do not fit into {n_seg} segments")
    rec = np.zeros(n_seg, bool)
    if R:
        rec[rng.choice(np.arange(2, n_seg), size=R, replace=False)] = True
    regs: List[Regime] = []
    curves: List[np.ndarray] = []
    seq: List[int] = []
    for k in range(n_seg):
        prev = seq[-1] if seq else None
        if rec[k]:
            seen = sorted(set(seq) - {prev})
            cand = [j for j in seen if _l2(curves[j], curves[prev]) >= cfg.min_sep] or seen
            seq.append(int(cand[int(rng.integers(len(cand)))]))
            continue
        for _ in range(200000):
            b0 = rng.uniform(cfg.b0_lo, cfg.b0_hi)
            r = Regime(a1=rng.uniform(cfg.a1_lo, cfg.a1_hi), b0=b0, b1=b0 + rng.uniform(-1.0, 1.0))
            c = _mean_curve(r)
            if (prev is None or _l2(c, curves[prev]) >= cfg.min_sep) and \
                    all(_l2(c, c2) >= NEW_SEP_FRAC * cfg.min_sep for c2 in curves):
                break
        else:
            raise RuntimeError("could not draw a new regime separated from the earlier ones; lower min_sep")
        regs.append(r)
        curves.append(c)
        seq.append(len(regs) - 1)
    return regs, seq


# ---------------------------------------------------------------------------------------------------- v4.1 stream options
NO_REUSE_TRIES = 200000     # noreuse_plan: candidates per new regime before it gives up (as the other regime samplers)
NO_REUSE_BLOCK = 4096       # noreuse_plan: candidates drawn per block
_S_PH = np.arange(L_FULL) / (L_FULL - 1)
QUARTER_STARTS = (0.0, 0.25, 0.5, 0.75)
PARTIAL_WIDTHS = (0.25, 0.5, 0.75, 1.0)     # MRConfig.partial_width: the widths whose partial batches start on the quarter grid


def _mean_curves(a1: np.ndarray, b0: np.ndarray, b1: np.ndarray) -> np.ndarray:
    """_mean_curve of many candidate regimes at once (prefilter of noreuse_plan; the decision uses _mean_curve)."""
    a2 = b0[:, None] + (b1 - b0)[:, None] * _S_PH[None, :]
    return a1[:, None] * GRID[None, :] * np.cos(a2[:, :, None] * GRID[None, None, :]).mean(1) + 5.0 * GRID[None, :]


def noreuse_plan(seed: int, cfg: MRConfig, n_seg: int, stats: Optional[Dict] = None):
    """Regimes and regime sequence of a stream with non-recurring, separated regimes (opt-in, MRConfig.no_reuse = d).

    No regime recurs: segment k opens regime k, whose mean curve is at distance > d from the mean curves of all earlier
    regimes (the distance of Stream.regime_dist, curves averaged over the phases).  This does not rule out matches of
    the search, which compares aligned windows of batch curves at the phases visited: these can be much closer than the
    regimes' mean curves (seed 10, design S, 10 segments: regimes of segments 2 and 0 at distance 0.521; true curves of
    the first 4 batches of segment 2 at window distance 0.059 from segment 0 at its best entrance; 5 of the 9 segment
    starts have a true window within 0.45).  The realised match rate must be measured (window_match).

    Candidates come from the base design's distribution (a1 ~ U[a1_lo, a1_hi] (v4.4; default 1.5, 3), b0 ~ U[b0_lo,
    b0_hi], b1 = b0 + U[-1, 1]) on a
    random stream of its own (seed, 59), in blocks of NO_REUSE_BLOCK (per block the b0, the a1 and the b1 - b0 of all
    its candidates, in this order); the first candidate of the block that keeps the distance is taken (vectorised
    prefilter, then the exact distance) and the rest of the block is discarded.  At most NO_REUSE_TRIES candidates per
    regime, else RuntimeError naming the number placed: the feasible number of segments is limited (d = 0.45, seeds 0-29
    and 1000-1009: 10 with the base range, 18 with b0 in [3.5, 11.5]; workdoc section "v4.1 stream options").  No
    confusable partners, no transition structure (pred_type "uniform").  stats (optional dict) receives the candidates
    used per regime ("tries").  Returns (regimes, sequence)."""
    d = float(cfg.no_reuse)
    rng = np.random.default_rng([seed, 59])
    regs: List[Regime] = []
    curves: List[np.ndarray] = []
    tries: List[int] = []
    for k in range(n_seg):
        used, new = 0, None
        while new is None and used < NO_REUSE_TRIES:
            n = min(NO_REUSE_BLOCK, NO_REUSE_TRIES - used)
            b0 = rng.uniform(cfg.b0_lo, cfg.b0_hi, n)
            a1 = rng.uniform(cfg.a1_lo, cfg.a1_hi, n)
            b1 = b0 + rng.uniform(-1.0, 1.0, n)
            if curves:
                C = np.array(curves)
                dd = np.sqrt((((_mean_curves(a1, b0, b1)[:, None, :] - C[None, :, :]) ** 2) @ GRID_H).min(1))
                cand = np.flatnonzero(dd > d - 1e-9)
            else:
                cand = np.arange(1)
            for i in cand:
                r = Regime(a1=float(a1[i]), b0=float(b0[i]), b1=float(b1[i]))
                c = _mean_curve(r)
                if all(_l2(c, c2) > d for c2 in curves):
                    new = (int(i), r, c)
                    break
            used += n if new is None else new[0] + 1
        if new is None:
            raise RuntimeError(f"no_reuse={d}: {k} new regimes placed, the next one not within {NO_REUSE_TRIES} draws; "
                               f"lower n_segments to at most {k}")
        regs.append(new[1])
        curves.append(new[2])
        tries.append(used)
    if stats is not None:
        stats["tries"] = tries
    return regs, list(range(n_seg))


def _partial_design(cfg: MRConfig):
    """(width c, probability 1 - p of a full batch, start points) of the partial batches of design H (MRConfig
    partial_width / partial_share; the defaults give 0.5, 0.5, [0, 0.25, 0.5]: design H)."""
    if (cfg.partial_width is not None or cfg.partial_share is not None) and cfg.design != "H":
        raise ValueError(f"partial_width / partial_share are options of design 'H' (design={cfg.design!r})")
    w = 0.5 if cfg.partial_width is None else float(cfg.partial_width)
    p = 0.5 if cfg.partial_share is None else float(cfg.partial_share)
    if w not in PARTIAL_WIDTHS:
        raise ValueError(f"partial_width={cfg.partial_width!r}: one of 0.25, 0.5, 0.75, 1")
    if not 0.0 <= p <= 1.0:
        raise ValueError(f"partial_share={cfg.partial_share!r}: a share in [0, 1]")
    return w, 1.0 - p, [QUARTER_STARTS[i] for i in range(int(round((1.0 - w) / 0.25)) + 1)]


def _v41_key(cfg: MRConfig) -> Optional[str]:
    """Text of the v4.1 options whose values change the stream (Stream.sid_extra); None when there is none (the
    defaults, partial_width = 0.5 and partial_share = 0.5 are design H)."""
    parts = []
    if cfg.partial_width is not None and float(cfg.partial_width) != 0.5:
        parts.append(f"partial_width={float(cfg.partial_width)!r}")
    if cfg.partial_share is not None and float(cfg.partial_share) != 0.5:
        parts.append(f"partial_share={float(cfg.partial_share)!r}")
    if cfg.no_reuse is not None:
        parts.append(f"no_reuse={float(cfg.no_reuse)!r}")
    if (float(cfg.b0_lo), float(cfg.b0_hi)) != (5.0, 9.5):
        parts.append(f"b0={float(cfg.b0_lo)!r},{float(cfg.b0_hi)!r}")
    return "v41:" + ";".join(parts) if parts else None


# ---------------------------------------------------------------------------------------------------- v4.4 stream options
TRENDS = ("stairs", "ramp")
TREND_TAG = 61              # trend_plan: own random stream (seed, 61) for the stream's a1
CYCLE_TAG = 67              # cycle_plan: own random stream (seed, 67) for the regimes


def _f(v) -> float:
    return float(v)


def v44_check(cfg: MRConfig) -> None:
    """Refuses invalid values and unsupported combinations of the v4.4 options (ValueError); the defaults pass."""
    ps = cfg.partial_start
    if ps not in (None, "grid", "uniform"):
        raise ValueError(f"partial_start={ps!r}: 'grid' (default) or 'uniform'")
    pr = cfg.partial_width_range
    if pr is not None:
        if not (isinstance(pr, (list, tuple)) and len(pr) == 2):
            raise ValueError(f"partial_width_range={pr!r}: [lo, hi]")
        lo, hi = _f(pr[0]), _f(pr[1])
        if not (np.isfinite(lo) and np.isfinite(hi) and 0.0 < lo <= hi <= 1.0):
            raise ValueError(f"partial_width_range={pr!r}: need 0 < lo <= hi <= 1")
        if cfg.partial_width is not None:
            raise ValueError("partial_width_range excludes partial_width")
        if ps == "grid":
            raise ValueError("partial_width_range draws the start uniformly; partial_start='grid' is not supported with it")
    if (ps == "uniform" or pr is not None) and cfg.design != "H":
        raise ValueError(f"partial_start / partial_width_range are options of design 'H' (design={cfg.design!r})")
    a1lo, a1hi = _f(cfg.a1_lo), _f(cfg.a1_hi)
    if not (np.isfinite(a1lo) and np.isfinite(a1hi) and a1lo <= a1hi):
        raise ValueError(f"a1_lo={cfg.a1_lo}, a1_hi={cfg.a1_hi}: need finite a1_lo <= a1_hi")
    ns = _f(cfg.noise_sd)
    if not (np.isfinite(ns) and ns > 0.0):
        raise ValueError(f"noise_sd={cfg.noise_sd!r}: a number > 0")
    if cfg.trend is not None:
        if cfg.trend not in TRENDS:
            raise ValueError(f"trend={cfg.trend!r}: one of {', '.join(TRENDS)}")
        for name in ("recur", "no_reuse", "cycle"):
            if getattr(cfg, name) is not None:
                raise ValueError(f"trend excludes {name}")
        if cfg.drift:
            raise ValueError("trend excludes drift (the trend is the drift)")
    if cfg.cycle is not None:
        c = cfg.cycle
        if not (isinstance(c, (list, tuple)) and len(c) == 3
                and all(isinstance(v, (int, np.integer)) and not isinstance(v, bool) and v >= 1 for v in c)):
            raise ValueError(f"cycle={c!r}: [P, R, G], positive integers")
        for name in ("recur", "no_reuse"):
            if getattr(cfg, name) is not None:
                raise ValueError(f"cycle excludes {name}")
        P, R, G = (int(v) for v in c)
        if P * G - cfg.n_confusable < cfg.n_confusable:
            raise ValueError(f"cycle={list(c)}: K = P G = {P * G} regimes cannot hold n_confusable = {cfg.n_confusable} "
                             f"partners (need P G >= 2 n_confusable; set n_confusable lower)")
        if P == 1 and (R > 1 or G == 1):
            raise ValueError(f"cycle={list(c)}: P = 1 repeats a regime in consecutive segments")


def _v44_key(cfg: MRConfig) -> Optional[str]:
    """Text of the v4.4 options whose values change the stream (part of Stream.sid_extra); None for the defaults."""
    parts = []
    if cfg.partial_start == "uniform":
        parts.append("partial_start=uniform")
    if cfg.partial_width_range is not None:
        parts.append(f"pw_range={_f(cfg.partial_width_range[0])!r},{_f(cfg.partial_width_range[1])!r}")
    if (_f(cfg.a1_lo), _f(cfg.a1_hi)) != (1.5, 3.0):
        parts.append(f"a1={_f(cfg.a1_lo)!r},{_f(cfg.a1_hi)!r}")
    if _f(cfg.noise_sd) != SIGMA:
        parts.append(f"noise_sd={_f(cfg.noise_sd)!r}")
    if cfg.trend is not None:
        parts.append(f"trend={cfg.trend}")
    if cfg.cycle is not None:
        parts.append("cycle=" + ",".join(str(int(v)) for v in cfg.cycle))
    return "v44:" + ";".join(parts) if parts else None


def trend_plan(seed: int, cfg: MRConfig, n_seg: int, lens):
    """Regimes, sequence and a2 of a trend stream (opt-in, MRConfig.trend): a1 ~ U[a1_lo, a1_hi] once per stream from a
    random stream of its own (seed, 61); a3 = 5; segment k is regime k (never a revisit).  stairs: a2_k = b0_lo +
    (b0_hi - b0_lo) k / (n_seg - 1), constant inside the segment (Regime b0 = b1 = a2_k); ramp: a2(t) = b0_lo +
    (b0_hi - b0_lo) t / (T - 1) at global batch t, T = sum(lens); the Regime of segment k has b0 = a2(tau_k) and the
    slope of the ramp (used for regime_dist only; the batches read a2(t) itself, so the phase mode does not change the
    curves, only the design and noise draws, whose stream depends on it).  Returns (regimes, sequence, a2 function of
    the global batch index or None for stairs)."""
    rng = np.random.default_rng([seed, TREND_TAG])
    a1 = float(rng.uniform(cfg.a1_lo, cfg.a1_hi))
    lo, hi = float(cfg.b0_lo), float(cfg.b0_hi)
    if cfg.trend == "stairs":
        a2s = [lo + (hi - lo) * k / max(n_seg - 1, 1) for k in range(n_seg)]
        return [Regime(a1=a1, b0=v, b1=v) for v in a2s], list(range(n_seg)), None
    T = int(np.sum(lens))
    slope = (hi - lo) / max(T - 1, 1)

    def a2_of(t: int) -> float:
        return lo + (hi - lo) * t / max(T - 1, 1)

    taus = np.concatenate([[0], np.cumsum(lens)[:-1]]).astype(int)
    regs = [Regime(a1=a1, b0=a2_of(int(t)), b1=a2_of(int(t)) + slope * (L_FULL - 1)) for t in taus]
    return regs, list(range(n_seg)), a2_of


def cycle_plan(seed: int, cfg: MRConfig, n_seg: int):
    """Regimes, sequence and visit kinds of a stream with long / short-term recurrence (opt-in, MRConfig.cycle =
    [P, R, G]).  K = P G regimes from sample_regimes (with K = P G, the other settings of cfg: min_sep, the confusable
    partners, a1 / b0 ranges) on a random stream of its own (seed, 67); regime g P + p is member p of group g.  A block
    plays group g's regimes in order R times (P R segments); the blocks go through g = 0..G-1; the super-cycle (G P R
    segments) repeats until n_seg.  Visit kinds: "first" (regime not seen before), "short" (its previous visit is in the
    same block), "long" (previous visit in an earlier block: the first return in a new super-cycle).  With [2, 2, 5] and
    80 segments: 10 regimes, 4 super-cycles, first 10, short 40, long 30.  Returns (regimes, sequence, kinds, block
    index of every segment)."""
    import dataclasses
    P, R, G = (int(v) for v in cfg.cycle)
    regs = sample_regimes(dataclasses.replace(cfg, K=P * G), np.random.default_rng([seed, CYCLE_TAG]))
    seq, blk = [], []
    b = 0
    while len(seq) < n_seg:
        g = b % G
        for _ in range(R):
            for p in range(P):
                seq.append(g * P + p)
                blk.append(b)
        b += 1
    seq, blk = seq[:n_seg], blk[:n_seg]
    last: Dict[int, int] = {}
    kinds = []
    for k, (r, bb) in enumerate(zip(seq, blk)):
        kinds.append("first" if r not in last else ("short" if blk[last[r]] == bb else "long"))
        last[r] = k
    if any(a == c for a, c in zip(seq[:-1], seq[1:])):
        raise ValueError(f"cycle={list(cfg.cycle)}: consecutive segments share a regime")
    return regs, seq, kinds, blk


def make_stream(seed: int, cfg: MRConfig) -> Stream:
    # structure (regimes, transitions, segment order, lengths) does not depend on phase mode/design
    if cfg.recur is not None and cfg.no_reuse is not None:
        raise ValueError("recur and no_reuse exclude each other")
    if cfg.no_reuse is not None and not (np.isfinite(float(cfg.no_reuse)) and float(cfg.no_reuse) >= 0.0):
        raise ValueError(f"no_reuse={cfg.no_reuse!r}: a distance >= 0")
    lo0, hi0 = float(cfg.b0_lo), float(cfg.b0_hi)
    if not (np.isfinite(lo0) and np.isfinite(hi0) and lo0 < hi0):
        raise ValueError(f"b0_lo={cfg.b0_lo}, b0_hi={cfg.b0_hi}: need finite b0_lo < b0_hi")
    if cfg.drift and (lo0, hi0) != (5.0, 9.5):
        raise ValueError(f"b0_lo={cfg.b0_lo}, b0_hi={cfg.b0_hi} with drift={cfg.drift}: the drift reflects a2 into "
                         f"[drift_lo, drift_hi] = [{cfg.drift_lo}, {cfg.drift_hi}], which belongs to the base range 5, 9.5; "
                         f"another b0 range with drift is not supported")
    v44_check(cfg)                                          # v4.4 options: the defaults pass
    width, p_full, starts = _partial_design(cfg)          # design H: (0.5, 0.5, [0, 0.25, 0.5]) unless v4.1 options
    pw_range = None if cfg.partial_width_range is None else (float(cfg.partial_width_range[0]),
                                                             float(cfg.partial_width_range[1]))
    u_start = cfg.partial_start == "uniform"
    noise_sd = float(cfg.noise_sd)                          # 0.2 = SIGMA by default: y = f + 0.2 z as before
    info: Dict = {}
    rng_s = np.random.default_rng([seed, 11])
    regs = sample_regimes(cfg, rng_s, stats=info.setdefault("sample_regimes", {}))
    K = len(regs)
    n_struct = int(round(cfg.rho_s * K))
    structured = np.zeros(K, bool)
    structured[rng_s.choice(K, size=n_struct, replace=False)] = True
    successor = np.array([int(rng_s.choice([j for j in range(K) if j != k])) for k in range(K)])
    seq = [int(rng_s.integers(K))]
    for _ in range(cfg.n_segments - 1):
        k = seq[-1]
        others = [j for j in range(K) if j != k]
        if structured[k] and rng_s.random() < cfg.p_struct:
            seq.append(int(successor[k]))
        else:
            seq.append(int(rng_s.choice(others)))
    lens = rng_s.integers(cfg.len_min, cfg.len_max + 1, size=cfg.n_segments)
    if cfg.recur is not None:
        # opt-in: the draws above are kept (segment lengths come from the same stream), the regimes and their order
        # are replaced by the controlled-recurrence plan
        regs, seq = recurrence_plan(seed, cfg, cfg.n_segments)
        K = len(regs)
        structured = np.zeros(K, bool)
        successor = np.zeros(K, int)
    if cfg.no_reuse is not None:
        # opt-in (v4.1): as with recur, the draws above are kept; regimes and order from the no-reuse plan
        regs, seq = noreuse_plan(seed, cfg, cfg.n_segments, stats=info.setdefault("noreuse_plan", {}))
        K = len(regs)
        structured = np.zeros(K, bool)
        successor = np.zeros(K, int)
    a2_of, vkinds = None, None
    if cfg.trend is not None:
        # opt-in (v4.4): as with recur, the draws above are kept; regimes, order and a2 from the trend plan
        regs, seq, a2_of = trend_plan(seed, cfg, cfg.n_segments, lens)
        K = len(regs)
        structured = np.zeros(K, bool)
        successor = np.zeros(K, int)
    if cfg.cycle is not None:
        # opt-in (v4.4): the draws above are kept (segment lengths); regimes and order from the cycle plan
        regs, seq, vkinds, blocks = cycle_plan(seed, cfg, cfg.n_segments)
        K = len(regs)
        structured = np.zeros(K, bool)
        successor = np.zeros(K, int)
        info["cycle"] = dict(P=int(cfg.cycle[0]), R=int(cfg.cycle[1]), G=int(cfg.cycle[2]), K=K,
                             counts={v: int(vkinds.count(v)) for v in ("first", "short", "long")})
    rng_p = np.random.default_rng([seed, 23])
    s0s = [int(rng_p.integers(0, L_FULL - int(L) + 1)) for L in lens]
    if cfg.phase_mode == "reset":
        s0s = [0] * cfg.n_segments
    elif cfg.phase_mode != "random":
        raise ValueError(cfg.phase_mode)

    signs = drift_signs(seed, regs) if cfg.drift else None     # no draw from the other random streams
    rng_d = np.random.default_rng([seed, 37, 0 if cfg.design == "S" else 1, 0 if cfg.phase_mode == "reset" else 1])
    segments, batches, seen = [], [], set()
    t = 0
    th_cache: Dict = {}
    for k, (reg, L, s0) in enumerate(zip(seq, lens, s0s)):
        pred_type = "none" if k == 0 else ("structured" if structured[seq[k - 1]] else "uniform")
        segments.append(dict(reg=reg, s0=s0, len=int(L), tau=t, pred_type=pred_type,
                             prev_reg=(seq[k - 1] if k > 0 else -1), revisit=reg in seen,
                             struct_hit=bool(k > 0 and structured[seq[k - 1]] and successor[seq[k - 1]] == reg)))
        if vkinds is not None:                  # v4.4 cycle: first / short / long (only on cycle streams)
            segments[-1]["visit_kind"] = vkinds[k]
            segments[-1]["block"] = int(blocks[k])
        seen.add(reg)
        for j in range(int(L)):
            s = s0 + j
            phi = regs[reg].phi(s)
            key = (reg, s)
            if a2_of is not None:               # v4.4 ramp: a2 of the global batch index
                phi = (phi[0], a2_of(t), phi[2])
                key = ("ramp", t)
            shift = 0.0
            if cfg.drift:
                shift = drift_shift(cfg, regs[reg], float(signs[reg]), t)
                phi = (phi[0], phi[1] + shift, phi[2])
                key = (reg, s, t)
            if key not in th_cache:
                th_cache[key] = theta_star(phi)
            if cfg.design == "S":
                N, lo, hi = cfg.batch_size, 0.0, 1.0
            else:
                # design H: full with probability 1 - p, else a partial batch [c, c + width] with c drawn uniformly from
                # the start points (defaults: 1/2, width 1/2, c in 0, 0.25, 0.5 = the original draws)
                N = int(rng_d.choice(list(cfg.batch_sizes_H)))
                if rng_d.random() < p_full:
                    lo, hi = 0.0, 1.0
                elif pw_range is not None:      # v4.4: width ~ U[lo, hi], start ~ U[0, 1 - width]
                    wb = float(rng_d.uniform(pw_range[0], pw_range[1]))
                    c = float(rng_d.uniform(0.0, 1.0 - wb))
                    lo, hi = c, min(c + wb, 1.0)
                elif u_start:                   # v4.4: start ~ U[0, 1 - width]
                    c = float(rng_d.uniform(0.0, 1.0 - width))
                    lo, hi = c, min(c + width, 1.0)
                else:
                    if len(starts) > 1:
                        c = float(rng_d.choice(starts))
                    else:
                        # partial_width = 1: one start point; the draw is still taken (a bounded integer, the same kind
                        # of draw as the choice among 2-4 start points), so batch sizes, full / partial pattern, inputs
                        # and noise draws are those of every other width
                        rng_d.integers(0, 2)
                        c = starts[0]
                    lo, hi = c, c + width
            x = lo + (hi - lo) * (np.arange(N) + rng_d.random(N)) / N
            rng_d.shuffle(x)
            f = truth(x, phi, th_cache[key], cfg.lam)
            y = f + noise_sd * rng_d.standard_normal(N)
            batches.append(dict(x=x, y=y, f=f, seg=k, reg=reg, phase=s, phi=phi, th=th_cache[key],
                                N=N, lo=lo, hi=hi, n_in_seg=j + 1))
            if cfg.drift:
                batches[-1]["shift"] = shift
            t += 1
    if cfg.trend is not None:                   # v4.4: theta* must never decrease (refused otherwise)
        th_t = np.array([b["th"] for b in batches], float)
        bad = np.flatnonzero(np.diff(th_t) < 0.0)
        if len(bad):
            raise ValueError(f"trend={cfg.trend}: theta* decreases at batch {int(bad[0]) + 1} (a1 = "
                             f"{regs[0].a1:.4f}, a2 range [{cfg.b0_lo}, {cfg.b0_hi}]); restrict b0_lo / b0_hi")
        info["trend"] = dict(kind=cfg.trend, a1=float(regs[0].a1), a2_lo=float(cfg.b0_lo), a2_hi=float(cfg.b0_hi),
                             theta_min=float(th_t.min()), theta_max=float(th_t.max()), monotone=True)
    mc = [_mean_curve(r) for r in regs]
    D = np.array([[_l2(a, b) for b in mc] for a in mc])
    f_grid = np.array([truth(GRID, b["phi"], b["th"], cfg.lam) for b in batches])
    k41, k44 = _v41_key(cfg), _v44_key(cfg)     # v4.4 options extend the v4.1 key; neither: None as before
    sid_extra = k41 if k44 is None else (k44 if k41 is None else k41 + "|" + k44)
    return Stream(cfg=cfg, seed=seed, regimes=regs, structured=structured, successor=successor,
                  segments=segments, batches=batches, regime_dist=D, f_grid=f_grid, sid_extra=sid_extra, info=info)


def stream_summary(st: Stream) -> Dict:
    K = len(st.regimes)
    trans = np.zeros((K, K), int)
    for a, b in zip(st.segments[:-1], st.segments[1:]):
        trans[a["reg"], b["reg"]] += 1
    struct_hits = [int(trans[k, st.successor[k]]) for k in range(K) if st.structured[k]]
    off = st.regime_dist[~np.eye(K, dtype=bool)]
    conf = [st.regime_dist[i, r.confusable_with] for i, r in enumerate(st.regimes) if r.confusable_with >= 0]
    return dict(T=len(st.batches), n_seg=len(st.segments), visits=np.bincount([s["reg"] for s in st.segments], minlength=K).tolist(),
                struct_transition_counts=struct_hits, min_regime_dist=float(off.min()),
                confusable_dist=float(np.min(conf)) if conf else float("nan"))


# ---------------------------------------------------------------------------------------------------- v4.1: evaluation only
# Pure functions of a stream; no learner or head reads them (workdoc section "v4.1 stream options").
def theta_star_interval(phi, th: float, lam: float, lo: float, hi: float, cache: Optional[Dict] = None) -> float:
    """Calibration target of the input interval I = [lo, hi]: theta*_I = argmin over the theta grid THG of the mean over
    X_I = lo + (hi - lo) XG (401 points) of (f_lam(x) - y_sim(x, theta))^2, f_lam = truth(., phi, th, lam).  For
    I = [0, 1] this is the arithmetic of theta_star (X_I = XG exactly), so theta*_I = theta* there for every lam in [0, 1]
    (with lam = 1 bit for bit).  cache: optional dict (lo, hi) -> y_sim on THG x X_I."""
    lo, hi = float(lo), float(hi)
    ys = cache.get((lo, hi)) if cache is not None else None
    xi = lo + (hi - lo) * XG
    if ys is None:
        ys = np.sin(5.0 * np.outer(THG, xi)) + 5.0 * xi[None, :]
        if cache is not None:
            cache[(lo, hi)] = ys
    f = truth(xi, phi, th, lam)
    return float(THG[((ys - f[None, :]) ** 2).mean(1).argmin()])


def projection_bias(st: Stream, partial_only: bool = True) -> Dict[str, np.ndarray]:
    """Partial-projection bias per batch: for every batch whose input interval [lo, hi] is not [0, 1] (partial_only;
    else every batch) theta*_I of its interval (theta_star_interval, the stream's lam) and b_I = |theta*_I - theta*|
    with theta* the batch's own full-interval projection (batch field th).  Arrays t, seg, reg, N, lo, hi, theta_star,
    theta_star_I, b_I (empty when the stream has no partial batch, e.g. design S)."""
    lam = float(getattr(st.cfg, "lam", 1.0))
    cache: Dict = {}
    memo: Dict = {}
    cols = ("t", "seg", "reg", "N", "lo", "hi", "theta_star", "theta_star_I", "b_I")
    out = {c: [] for c in cols}
    for t, b in enumerate(st.batches):
        lo, hi = float(b["lo"]), float(b["hi"])
        if partial_only and (lo, hi) == (0.0, 1.0):
            continue
        key = (lo, hi, tuple(float(v) for v in b["phi"]), float(b["th"]))
        if key not in memo:
            memo[key] = theta_star_interval(b["phi"], b["th"], lam, lo, hi, cache)
        ti = memo[key]
        for c, v in zip(cols, (t, b["seg"], b["reg"], b["N"], lo, hi, float(b["th"]), ti, abs(ti - float(b["th"])))):
            out[c].append(v)
    return {c: np.asarray(v, float if c not in ("t", "seg", "reg", "N") else int) for c, v in out.items()}


def quarters_reached(x) -> int:
    """Number of quarters of [0, 1] that the inputs x reach (the gate's rule: a gated learner leaves theta as it is for
    a batch with fewer than 4; calib/pf.py _x_gate_skip, theta_fuse(_pf))."""
    x = np.asarray(x, float).reshape(-1)
    return int(len(np.unique(np.clip(np.floor(4.0 * x), 0, 3))))


def window_match(st: Stream, eps: float = 0.45, m: int = 6, ns=(1, 2, 3)) -> Dict:
    """Noise-free search distance at every segment start (evaluation only; no learner or head reads it).

    The search of the grid-distance heads (HeadSpec.dist = "grid", the method; window W0) compares, at step n of a
    segment that starts at batch tau, the aligned window of every entrance a: D_n^2(a) = (1 / n) sum_{r < n}
    e(tau + r, a + r), e(i, j) = sum_g h_g (mu_i(g) - mu_j(g))^2 on the recall grid GRID (J = 50 points, h = GRID_H =
    1 / J), and a is in Q_t when D_n^2(a) <= eps^2.  Here mu is replaced by the true curves of the batches on that grid
    (Stream.f_grid; the arithmetic of the driver's true-curve retrieval diagnostic Dtrue) and the segments are the true
    ones: the entrances of segment k are the batches a of the earlier segments with a + m - 1 <= that segment's last
    batch (driver.Tracker.entrances; m = 6 = the search length of the e0.45 heads).  The observed-input distance of
    the ":dobs" heads (partial batches) is not covered; for a batch that reaches all four quarters (every batch of
    design S) it is the grid value.

    Returns for every n in ns (1 <= n <= m), over the segments k = 1, 2, ...: dmin_n<n> (array: min over the entrances
    of D_n; nan when the segment has fewer than n batches or no entrance exists), dmin_other_n<n> (the same over the
    entrances of other regimes), share_n<n> (share of those segment starts with D_n^2 <= eps^2 for some entrance: a
    match at step n if the curves were known), share_other_n<n> (the same with an entrance of another regime),
    share_first_n<n> (share_n among the first visits of a regime; with no_reuse every segment is one); and first
    (bool array: segment k opens a regime not seen before)."""
    F = np.asarray(st.f_grid, float)
    bounds = [(int(s["tau"]), int(s["tau"]) + int(s["len"]) - 1) for s in st.segments]
    regs = [int(s["reg"]) for s in st.segments]
    reg_b = np.array([b["reg"] for b in st.batches], int)
    first = np.array([regs[k] not in regs[:k] for k in range(1, len(regs))], bool)
    out: Dict = {"first": first}
    nan = float("nan")
    for n in ns:
        n = int(n)
        if not 1 <= n <= m:
            raise ValueError(f"window_match: n={n} outside 1..m={m}")
        d2min = np.full(len(regs) - 1, np.nan)
        d2oth = np.full(len(regs) - 1, np.nan)
        for k in range(1, len(regs)):
            tau, end = bounds[k]
            ents = [np.arange(s0, e0 - m + 2) for s0, e0 in bounds[:k] if e0 - m + 1 >= s0]
            if end - tau + 1 < n or not ents:
                continue
            a = np.concatenate(ents)
            e = np.stack([((F[a + r] - F[tau + r][None, :]) ** 2) @ GRID_H for r in range(n)], 1)
            D2 = e.mean(1)
            d2min[k - 1] = D2.min()
            oth = reg_b[a] != regs[k]
            if oth.any():
                d2oth[k - 1] = D2[oth].min()
        ok, oko = ~np.isnan(d2min), ~np.isnan(d2oth)
        okf = ok & first
        out[f"dmin_n{n}"] = np.sqrt(d2min)
        out[f"dmin_other_n{n}"] = np.sqrt(d2oth)
        out[f"share_n{n}"] = float(np.mean(d2min[ok] <= eps ** 2)) if ok.any() else nan
        out[f"share_other_n{n}"] = float(np.mean(d2oth[oko] <= eps ** 2)) if oko.any() else nan
        out[f"share_first_n{n}"] = float(np.mean(d2min[okf] <= eps ** 2)) if okf.any() else nan
    return out


def _nn_share(D: np.ndarray, eps: float) -> float:
    """Share of the regimes of the distance matrix D whose nearest other regime (in D) is within eps."""
    if len(D) < 2:
        return float("nan")
    return float(np.mean(np.where(np.eye(len(D), dtype=bool), np.inf, D).min(1) <= eps))


def stream_facts(st: Stream, eps: float = 0.45, m: int = 6, ns=(1, 2, 3)) -> Dict:
    """Facts of a stream (v4.1 screening and tables; evaluation only):
    regimes: number, pairwise mean-curve distances D (min, median; min without the confusable pairs), distance of each
      confusable pair, share of the regimes with another regime within eps (nearest neighbour among all regimes), the
      same among the visited regimes (neighbours among the visited regimes too); first visits (segments after the
      first whose regime did not appear before): distance to the nearest earlier regime (dmin_prev: min, median,
      share <= eps);
    search (window_match, true curves on the recall grid): for every segment start the minimum over the earlier
      entrances of the aligned window distance over its first n batches (match_dmin_n<n>, n in ns) and the shares of
      the segment starts with a value <= eps: all (match_share_n<n>), with an entrance of another regime
      (match_share_other_n<n>), first visits (match_share_first_n<n>);
    theta*: over the batches min, 5% / 50% / 95% quantiles, max, sd, range;
    inputs: share of partial batches ([lo, hi] != [0, 1]), interval widths, share of batches whose inputs miss a
      quarter of [0, 1] (the batches a gated learner skips for theta);
    generator: draws of the regime samplers (Stream.info) and the realised separation of the no-reuse plan."""
    D = np.asarray(st.regime_dist, float)
    K = len(D)
    iu = np.triu_indices(K, 1)
    conf = {tuple(sorted((i, int(r.confusable_with)))) for i, r in enumerate(st.regimes) if r.confusable_with >= 0}
    pair = D[iu]
    nonconf = np.array([D[i, j] for i, j in zip(*iu) if (i, j) not in conf])
    vis = sorted({s["reg"] for s in st.segments})
    seen, dprev = [], []
    for k, s in enumerate(st.segments):
        if k > 0 and s["reg"] not in seen:
            dprev.append(float(min(D[s["reg"], j] for j in seen)))
        if s["reg"] not in seen:
            seen.append(s["reg"])
    dprev = np.asarray(dprev, float)
    th = np.array([b["th"] for b in st.batches], float)
    wid = np.array([float(b["hi"]) - float(b["lo"]) for b in st.batches])
    part = np.array([(float(b["lo"]), float(b["hi"])) != (0.0, 1.0) for b in st.batches])
    miss = np.array([quarters_reached(b["x"]) < 4 for b in st.batches])
    q = np.quantile(th, [0.05, 0.5, 0.95])
    nan = float("nan")
    out = dict(K=K, n_segments=len(st.segments), T=len(st.batches), visited=len(vis),
               revisit_share=float(np.mean([s["revisit"] for s in st.segments[1:]])) if len(st.segments) > 1 else nan,
               pair_min=float(pair.min()) if len(pair) else nan, pair_median=float(np.median(pair)) if len(pair) else nan,
               pair_min_nonconf=float(nonconf.min()) if len(nonconf) else nan,
               conf_dist=[float(D[i, j]) for i, j in sorted(conf)],
               share_nn_within_eps=_nn_share(D, eps),
               share_nn_within_eps_visited=_nn_share(D[np.ix_(vis, vis)], eps),
               first_visits=int(len(dprev)), dmin_prev_min=float(dprev.min()) if len(dprev) else nan,
               dmin_prev_median=float(np.median(dprev)) if len(dprev) else nan,
               first_within_eps=float(np.mean(dprev <= eps)) if len(dprev) else nan)
    wm = window_match(st, eps=eps, m=m, ns=ns)
    for n in ns:
        out[f"match_dmin_n{n}"] = [float(v) for v in wm[f"dmin_n{n}"]]
        out[f"match_share_n{n}"] = wm[f"share_n{n}"]
        out[f"match_share_other_n{n}"] = wm[f"share_other_n{n}"]
        out[f"match_share_first_n{n}"] = wm[f"share_first_n{n}"]
    out.update(theta_min=float(th.min()), theta_q05=float(q[0]), theta_q50=float(q[1]), theta_q95=float(q[2]),
               theta_max=float(th.max()), theta_sd=float(th.std()), theta_range=float(th.max() - th.min()),
               partial_share=float(part.mean()), widths=sorted({round(float(w), 6) for w in wid[part]}),
               quarter_miss_share=float(miss.mean()),
               quarter_miss_share_partial=float(miss[part].mean()) if part.any() else nan,
               sampler_tries=st.info.get("sample_regimes", {}).get("tries"),
               noreuse_tries=st.info.get("noreuse_plan", {}).get("tries"))
    return out
