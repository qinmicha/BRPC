"""Particle side experiment: the fused-theta filter alone, grid against particles (opt-in diagnostic).

For every stream of a design (seeds x phase modes; the true segments, as with the oracle tau source), every segment is
filtered from the flat prior, the estimator of the flat control without recall decisions or history: the grid filter
(``ThetaFuser``, the method) and the bootstrap particle filter of ``theta_fuse_pf`` (systematic resampling and a move
by T at every batch, no move before the first batch) with M particles and several random seeds.  Error of batch b:
|E[theta | batches s..b] - theta*_b|; mean over the batches of all streams, split by the input window of the batch
(design H: full [0, 1] or a half window [c, c + 0.5], the batches the gate neutralises).  With --gate those batches
have L_t = 1 (the gated cell).  Prints a markdown table (progress on stderr).

    python -m calib.recall.pf_filter_only --design H --seeds 5 6 7 8 9 --M 256 1024 4096 16384 --reps 3 > figs/recall/pf/filter_only/H_nogate.md
    python -m calib.recall.pf_filter_only --design H --gate --seeds 5 6 7 8 9 --M 256 1024 4096 16384 --reps 3 > figs/recall/pf/filter_only/H_gate.md
"""
import argparse
import sys
import time

import numpy as np

from calib.recall.multiregime import MRConfig, make_stream
from calib.recall.theta_fuse import ThetaFuser
from calib.recall.theta_fuse_pf import ParticleThetaFuser, norm_w, systematic


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", default="H")
    ap.add_argument("--phases", nargs="+", default=["reset", "random"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[5, 6, 7, 8, 9])
    ap.add_argument("--M", nargs="+", type=int, default=[256, 1024, 4096, 16384])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--q", type=float, default=0.05, help="random-walk sd per batch (official tuned value)")
    ap.add_argument("--h", type=float, default=0.02, help="uniform-jump probability per batch (official tuned value)")
    ap.add_argument("--sigma_eps", type=float, default=0.2)
    ap.add_argument("--gate", action="store_true", help="neutralise batches that miss a quarter of [0, 1] (the gated cell)")
    a = ap.parse_args(argv)

    err = {}                     # filter name -> list over (stream, replicate) of the errors per batch
    halves = []
    t0 = time.time()
    for seed in a.seeds:
        for ph in a.phases:
            st = make_stream(seed, MRConfig(K=10, rho_s=0.25, n_segments=80, phase_mode=ph, design=a.design))
            B = st.batches
            T = len(B)
            th_star = np.array([float(b["th"]) for b in B])
            seg = np.array([b["seg"] for b in B])
            bounds = [(int(np.flatnonzero(seg == k)[0]), int(np.flatnonzero(seg == k)[-1])) for k in np.unique(seg)]
            fu = ThetaFuser(a.sigma_eps, q=a.q, hazard=a.h, gate=a.gate)
            for b in B:
                fu.add_batch(b["x"], b["y"])
            m = np.empty(T)
            for s, e in bounds:
                for i, p in enumerate(fu._filter(fu.flat, s, e)):
                    m[s + i] = fu.mean(p)
            err.setdefault("grid", []).append(np.abs(m - th_star))
            for M in a.M:
                for r in range(a.reps):
                    pf = ParticleThetaFuser(a.sigma_eps, q=a.q, hazard=a.h, gate=a.gate, M=M,
                                            seed=(seed, 7, M, r, 0 if ph == "reset" else 1))
                    for b in B:
                        pf.add_batch(b["x"], b["y"])
                    rng = pf.rng
                    mp = np.empty(T)
                    for s, e in bounds:
                        th = pf.lo + (pf.hi - pf.lo) * (np.arange(M) + rng.random(M)) / M     # stratified flat prior
                        w = norm_w(pf.loglik(s, th))
                        mp[s] = w @ th
                        for b in range(s + 1, e + 1):
                            th, _ = pf.move(th[systematic(w, M, rng.random())], rng)
                            w = norm_w(pf.loglik(b, th))
                            mp[b] = w @ th
                    err.setdefault(f"M={M}", []).append(np.abs(mp - th_star))
            halves.append(np.array([not (b["lo"] == 0.0 and b["hi"] == 1.0) for b in B]))
            print(f"seed {seed} {ph}: T {T}, {len(bounds)} segments, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    H = np.concatenate(halves)
    print(f"Flat-prior filter over the true segments, design {a.design}{' with the gate' if a.gate else ' without the gate'}, "
          f"seeds {' '.join(map(str, a.seeds))}, phase modes {' '.join(a.phases)}: {len(halves)} streams, {len(H)} batches "
          f"({H.mean():.3f} with a half window); q {a.q}, h {a.h}.  Mean |E[theta | batches s..b] - theta*_b|; particle "
          f"rows: mean over {a.reps} random seeds, in brackets the range over the seeds.\n")
    print("| filter | all | full window | half window |")
    print("|---|---|---|---|")
    g = np.concatenate(err["grid"])
    sets = (np.ones(len(H), bool), ~H, H)                                  # all, full window, half window

    def cell(vals) -> str:                                                 # mean over the replicates [range]
        if not np.isfinite(vals).all():
            return "n/a"
        return f"{np.mean(vals):.4f}" + (f" [{min(vals):.4f}, {max(vals):.4f}]" if len(vals) > 1 else "")

    print("| grid (G = 1201) | " + " | ".join(cell([g[s].mean()]) if s.any() else "n/a" for s in sets) + " |")
    for M in a.M:
        E = err[f"M={M}"]
        per = [np.concatenate(E[r::a.reps]) for r in range(a.reps)]       # per replicate, streams in order
        print(f"| particles M = {M} | " + " | ".join(cell([p[s].mean() for p in per]) if s.any() else "n/a" for s in sets) + " |")


if __name__ == "__main__":
    main()
