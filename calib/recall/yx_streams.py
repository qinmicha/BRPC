"""The repository's own synthetic environments as recall streams (no regime recurs in them).

``make_yx_stream`` draws a stream with the repository's generator classes, unchanged, and wraps the batches in the
``Stream`` container the recall driver reads:

  sudden : ``run_synthetic_suddenCmp.SuddenChangeDataStream`` with ``build_phi_segments_centered(mag)``:
           4 segments of ``L`` observations, a1 = a3 = 5, a2 = 7.5 + (-1.5, -0.5, 0.5, 1.5) * mag (strictly increasing),
           fixed batch size ``bs``, every batch stratified on the whole of [0, 1], noise sd 0.2.
  mixed  : ``run_synthetic_mixed_thetaCmp.MixedThetaDataStream``: ``total_T`` observations in 3 segments, theta* drifts
           inside a segment (``drift``) and jumps at the two changepoints (``jump``); a2 is set from theta* by
           ``build_phi2_from_theta_star``; same inputs and noise as sudden.

Every segment is its own "regime" (label = segment index, ``revisit`` False), so the revisit subsets of the
summaries are empty here.  ``theta_star`` of a batch is the full-interval L2 projection (``multiregime.theta_star``).
"""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from .multiregime import GRID, GRID_H, MRConfig, Regime, Stream, eta, theta_star

NOISE_SD = 0.2
_PHI2 = {}


def _phi2_of_theta():
    if "f" not in _PHI2:
        from calib.run_synthetic_slope_deltaCmp import build_phi2_from_theta_star
        _PHI2["f"], _ = build_phi2_from_theta_star(phi2_grid=np.linspace(3.0, 12.0, 300), theta_grid=np.linspace(0.0, 3.0, 600))
    return _PHI2["f"]


def make_yx_stream(env: str, seed: int, bs: int = 20, L: int = 120, mag: float = 2.0,
                   total_T: int = 600, drift: float = 0.009, jump: float = 0.28, theta_noise_sd: float = 0.015,
                   cycles: int = 5) -> Stream:
    if env == "sudden_cyc":
        # the four regimes of the sudden grid, recurring in the order 1, 2, 3, 4, 1, ... (same generator class)
        from calib.run_synthetic_suddenCmp import SuddenChangeDataStream, build_phi_segments_centered
        if L % bs:
            raise ValueError("L must be divisible by bs")
        nseg = 4 * int(cycles)
        base = build_phi_segments_centered(delta=mag, center=7.5)
        src = SuddenChangeDataStream(total_T=nseg * L, batch_size=bs, noise_sd=NOISE_SD, cp_times=[k * L for k in range(1, nseg)],
                                     phi_segments=[base[k % 4] for k in range(nseg)], seed=seed)
    elif env == "sudden":
        from calib.run_synthetic_suddenCmp import SuddenChangeDataStream, build_phi_segments_centered
        if L % bs:
            raise ValueError("L must be divisible by bs")
        src = SuddenChangeDataStream(total_T=4 * L, batch_size=bs, noise_sd=NOISE_SD, cp_times=[L, 2 * L, 3 * L],
                                     phi_segments=build_phi_segments_centered(delta=mag, center=7.5), seed=seed)
    elif env == "mixed":
        from calib.run_synthetic_mixed_thetaCmp import MixedThetaDataStream
        src = MixedThetaDataStream(total_T=total_T, batch_size=bs, noise_sd=NOISE_SD, phi2_of_theta=_phi2_of_theta(),
                                   drift_scale=drift, jump_scale=jump, theta_noise_sd=theta_noise_sd, seed=seed)
    else:
        raise ValueError(env)
    batches: List[Dict] = []
    th_cache: Dict = {}
    while True:
        try:
            X, Y = src.next()
        except StopIteration:
            break
        phi = tuple(float(v) for v in src.phi_history[-1])
        if phi not in th_cache:
            th_cache[phi] = theta_star(phi)
        x = X.numpy().astype(np.float64).reshape(-1)
        batches.append(dict(x=x, y=Y.numpy().astype(np.float64).reshape(-1), f=eta(x, phi), seg=int(src.seg_history[-1]),
                            reg=int(src.seg_history[-1]) % (4 if env == "sudden_cyc" else 10 ** 9), phase=0, phi=phi, th=th_cache[phi], N=len(x), lo=0.0, hi=1.0))
    segments, regs = [], []
    n_seg = batches[-1]["seg"] + 1
    for k in range(n_seg):
        idx = [t for t, b in enumerate(batches) if b["seg"] == k]
        for j, t in enumerate(idx):
            batches[t]["n_in_seg"] = j + 1
        rk = batches[idx[0]]["reg"]
        segments.append(dict(reg=rk, s0=0, len=len(idx), tau=idx[0], pred_type="none" if k == 0 else "uniform",
                             prev_reg=batches[idx[0] - 1]["reg"] if k else -1, revisit=bool(k > rk), struct_hit=False))
        a2 = float(np.mean([batches[t]["phi"][1] for t in idx]))
        regs.append(Regime(a1=batches[idx[0]]["phi"][0], b0=a2, b1=a2, a3=batches[idx[0]]["phi"][2]))
    mc = [np.mean([eta(GRID, b["phi"]) for b in batches if b["seg"] == k], axis=0) for k in range(n_seg)]
    D = np.array([[float(np.sqrt(((a - b) ** 2) @ GRID_H)) for b in mc] for a in mc])
    f_grid = np.array([eta(GRID, b["phi"]) for b in batches])
    return Stream(cfg=MRConfig(K=n_seg, n_segments=n_seg, design="YX"), seed=seed, regimes=regs,
                  structured=np.zeros(n_seg, bool), successor=np.zeros(n_seg, int), segments=segments, batches=batches,
                  regime_dist=D, f_grid=f_grid)
