"""MultiRegime environment: recurring regimes with a controllable transition structure.

Model family as in the BRPC paper: y_sim(x, theta) = sin(5 theta x) + 5x, theta in [0, 3],
eta(x; phi) = a1 x cos(a2 x) + a3 x, noise sd 0.2, x ~ U[0, 1].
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


def _mean_curve(r: Regime) -> np.ndarray:
    return np.mean([eta(GRID, r.phi(s)) for s in range(L_FULL)], axis=0)


def _l2(c1, c2) -> float:
    return float(np.sqrt(((c1 - c2) ** 2) @ GRID_H))


def sample_regimes(cfg: MRConfig, rng: np.random.Generator) -> List[Regime]:
    n_base = cfg.K - cfg.n_confusable
    regs: List[Regime] = []
    curves = []
    tries = 0
    while len(regs) < n_base:
        tries += 1
        if tries > 200000:
            raise RuntimeError("could not sample separated regimes; lower min_sep")
        b0 = rng.uniform(5.0, 9.5)
        r = Regime(a1=rng.uniform(1.5, 3.0), b0=b0, b1=b0 + rng.uniform(-1.0, 1.0))
        c = _mean_curve(r)
        if all(_l2(c, c2) >= cfg.min_sep for c2 in curves):
            regs.append(r)
            curves.append(c)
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
    (a1 ~ U[1.5, 3], b0 ~ U[5, 9.5], b1 = b0 + U[-1, 1]) until its mean curve is at distance >= min_sep from the
    regime of the segment before it and >= NEW_SEP_FRAC * min_sep from every earlier regime.  The base rule (min_sep
    between all regimes) cannot be kept with up to 80 regimes: 38 mutually separated regimes (K = 40) could not be
    drawn in 200000 tries, and at 0.2 only about 50 of 80 in 300000; NEW_SEP_FRAC = 1/2 (0.125 with the default
    min_sep) was fixed a priori (80 regimes take a few hundred draws).  The driver reports the realised distance to
    the nearest earlier regime (PassConfig.seg_diag, column dmin_prev).  No confusable partners and no transition
    structure (pred_type "uniform").  Own random stream (seed, 53); returns (regimes, sequence)."""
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
            b0 = rng.uniform(5.0, 9.5)
            r = Regime(a1=rng.uniform(1.5, 3.0), b0=b0, b1=b0 + rng.uniform(-1.0, 1.0))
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


def make_stream(seed: int, cfg: MRConfig) -> Stream:
    # structure (regimes, transitions, segment order, lengths) does not depend on phase mode/design
    rng_s = np.random.default_rng([seed, 11])
    regs = sample_regimes(cfg, rng_s)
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
        seen.add(reg)
        for j in range(int(L)):
            s = s0 + j
            phi = regs[reg].phi(s)
            key = (reg, s)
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
                N = int(rng_d.choice(list(cfg.batch_sizes_H)))
                if rng_d.random() < 0.5:
                    lo, hi = 0.0, 1.0
                else:
                    c = float(rng_d.choice([0.0, 0.25, 0.5]))
                    lo, hi = c, c + 0.5
            x = lo + (hi - lo) * (np.arange(N) + rng_d.random(N)) / N
            rng_d.shuffle(x)
            f = truth(x, phi, th_cache[key], cfg.lam)
            y = f + SIGMA * rng_d.standard_normal(N)
            batches.append(dict(x=x, y=y, f=f, seg=k, reg=reg, phase=s, phi=phi, th=th_cache[key],
                                N=N, lo=lo, hi=hi, n_in_seg=j + 1))
            if cfg.drift:
                batches[-1]["shift"] = shift
            t += 1
    mc = [_mean_curve(r) for r in regs]
    D = np.array([[_l2(a, b) for b in mc] for a in mc])
    f_grid = np.array([truth(GRID, b["phi"], b["th"], cfg.lam) for b in batches])
    return Stream(cfg=cfg, seed=seed, regimes=regs, structured=structured, successor=successor,
                  segments=segments, batches=batches, regime_dist=D, f_grid=f_grid)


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
