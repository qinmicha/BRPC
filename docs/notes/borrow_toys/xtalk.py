"""Toy 1: when ONE physical coordinate moves and the simulator's error is not projected again, how far does the projected theta of the OTHER coordinates shift?

No stream, no filter.  Seeds 43000-43007 index the error functions only.  Both simulator families of the project:
    first    tools.recall_several.streams.Truth("C", 5, seed): additive sines, error F(x)'(beta + g(phi)), g smooth in phi (length 1.0, 45 % of the mean square)
    second   tools.recall_share.simulator.Truth: interacting waves, error a Gaussian process in x and phi together (length 2.0 in phi)
The process is f(x, phi) + e(x, phi) with e the UNPROJECTED error.  theta*(phi) is the least-squares fit next to phi on the family's 3,000 reference rows (Levenberg-Marquardt from phi).
Two errors: `depends` e(x, phi) as the generators have it; `fixed` e(x, phi_0), the same function of x before and after the move.
For each of CASES draws: phi uniform in [0.2, 2.8]^5, one coordinate j redrawn at least 0.3 away.  Printed, in box units: the offset theta* - phi; the shift of the four unmoved coordinates
theta*_B(phi') - theta*_B(phi); the same over the posterior sd of a visit of 40 and of 200 rows (Gauss-Newton, residual variance 0.04 + the mean square left after the fit).
Usage: python xtalk.py"""
import math

import numpy as np

from tools.recall_several import streams as S5
from tools.recall_share import simulator as S2

CASES, SEEDS = 30, range(43000, 43008)


def first(seed):
    t = S5.Truth("C", 5, seed)
    return t, lambda X, phi, at: t.fam.ysim(X, phi[None])[0] + t.features(X) @ (t.beta + t.A @ np.cos(t.omega @ at + t.phase))


def second(seed):
    t = S2.Truth((4301, seed))
    return t, lambda X, phi, at: t.fam.ysim(X, phi[None])[0] + t.raw(X, at)


def project(t, z, start):
    th, sse = t.search.locally(t.X, z, start)
    J = t.fam.jacobian(t.X, th[None])[0]
    v = 0.04 + sse / len(z)
    return th, np.sqrt(v * np.diag(np.linalg.inv(J.T @ J / len(z))))          # theta*, and sd x sqrt(rows) of a visit


def main():
    for name, make in (("first family (additive sines)", first), ("second family (interacting waves)", second)):
        out = {k: dict(shift=[], rel40=[], rel200=[], offset=[], own=[]) for k in ("depends", "fixed")}
        for seed in SEEDS:
            t, resp = make(seed)
            g = np.random.default_rng([4302, seed])
            for _ in range(CASES):
                phi = g.uniform(0.2, 2.8, 5)
                j = int(g.integers(5))
                new = phi.copy()
                while abs(new[j] - phi[j]) < 0.3:
                    new[j] = g.uniform(0.2, 2.8)
                keep = np.arange(5) != j
                for kind in out:
                    a, sd = project(t, resp(t.X, phi, phi), phi)
                    b, _ = project(t, resp(t.X, new, new if kind == "depends" else phi), new)
                    if np.abs(a - phi).max() > 0.5 or np.abs(b - new).max() > 0.5:
                        continue                         # the fit left the basin: not a small shift, counted apart
                    o = out[kind]
                    o["shift"].extend((b - a)[keep]), o["rel40"].extend((b - a)[keep] / (sd[keep] / math.sqrt(40))), o["rel200"].extend((b - a)[keep] / (sd[keep] / math.sqrt(200)))
                    o["offset"].extend(a - phi), o["own"].append((b - a)[j] - (new[j] - phi[j]))
        print(name)
        for kind, o in out.items():
            s, r40, r200 = (np.array(o[k]) for k in ("shift", "rel40", "rel200"))
            rms = lambda v: float(np.sqrt(np.mean(v ** 2)))
            print(f"  error {kind:8s} cases kept {len(o['own']):3d} of {CASES * len(SEEDS)}: offset theta* - phi rms {rms(np.array(o['offset'])):.3f}; "
                  f"shift of an unmoved coordinate rms {rms(s):.4f}, median |.| {np.median(np.abs(s)):.4f}, 90 % {np.quantile(np.abs(s), 0.9):.4f}; "
                  f"over the sd of a 40-row visit rms {rms(r40):.2f} (median {np.median(np.abs(r40)):.2f}), of a 200-row visit rms {rms(r200):.2f}; "
                  f"moved coordinate: extra shift rms {rms(np.array(o['own'])):.3f}")


if __name__ == "__main__":
    main()
